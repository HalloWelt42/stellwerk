"""Fragt alle Geräte im Takt nach ihrem Stand und schaltet einzelne Teile. Jedes Gerät für sich: ein langsames oder
ausgeschaltetes hält die anderen nicht auf.

Der Takt ist kurz, solange jemand die Oberfläche offen hat, und lang, wenn niemand zusieht: eine Abfrage kostet den Pi
eine Sekunde Rechenzeit.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path

from dienstkern.messen import GIB, prozess_speicher
from dienstkern.verwalter import Ergebnis

from ..betrieb import Schaltung
from . import konfig
from .konfig import Geraet, Haus
from .ordnen import Antwort, HausTeil
from .schalten import befehl

log = logging.getLogger("stellwerk")
SONDE = Path(__file__).with_name("sonde.py")
ZUSCHAUER_S = 40            # so lange nach dem letzten Blick gilt der kurze Takt
ABFRAGE_S = 45              # länger braucht keine Antwort
SCHALTEN_S = 180            # Container dürfen sich beim Anhalten Zeit lassen


def auslastung(neu: dict, alt: dict, geraet: str) -> dict[str, float]:
    """Prozent eines Kerns je Teil aus der Rechenzeit zweier Abfragen; ein neu gestarteter Teil zählt ab der nächsten."""
    spanne = neu.get("zeit", 0) - alt.get("zeit", 0)
    if spanne <= 0:
        return {}
    def zeiten(d: dict) -> dict[str, float]:
        c = {f"{geraet}:container:{x['name']}": x["cpu_s"] for x in d.get("container", []) if x["cpu_s"] is not None}
        return c | {f"{geraet}:systemd:{x['name']}": x["cpu_s"] for x in d.get("dienste", []) if x.get("cpu_s") is not None}
    vorher = zeiten(alt)
    return {k: round((s - vorher[k]) / spanne * 100, 1) for k, s in zeiten(neu).items() if k in vorher and s >= vorher[k]}


def gesamtlast(neu: dict, alt: dict) -> float | None:
    """Prozent der ganzen Leistung zwischen zwei Abfragen, aus den Taktzählern des Geräts."""
    (b1, g1), (b0, g0) = (d.get("geraet", {}).get("takte") or (0, 0) for d in (neu, alt))
    return round((b1 - b0) / (g1 - g0) * 100, 1) if g0 and g1 > g0 and b1 >= b0 else None


def grund(ausgabe: str) -> str:
    """Letzte Zeile einer Fehlermeldung; Zeitangaben von ssh in Klartext."""
    zeilen = [z.strip() for z in ausgabe.splitlines() if z.strip()]
    text = zeilen[-1] if zeilen else "keine Antwort"
    return "nicht erreichbar" if re.search(r"timed out|is down|No route|refused|not resolve|unreachable", text) else text[:200]


class Erheber:
    def __init__(self, ordner: Path, vergeben: Callable[[], list[int]]) -> None:
        """`vergeben`: Prozesse der eigenen Teile, die auf diesem Rechner nicht doppelt zählen sollen."""
        self.datei = ordner / "haus.toml"
        self.ordner = ordner
        self.vergeben = vergeben
        self.haus = Haus()
        self.fehler = ""
        self._stand: float | None = -1.0
        self.antworten: dict[str, Antwort] = {}
        self.netz: dict[str, str] = {}
        self._netz_zeit = 0.0
        self._gesehen = 0.0
        self._wecken: dict[str, asyncio.Event] = {}
        self._sperren: dict[str, asyncio.Lock] = {}
        self.laden()

    def laden(self) -> None:
        """Liest haus.toml, wenn sie sich geändert hat; eine fehlerhafte ändert nichts und steht als Fehler im Stand."""
        zeit = self.datei.stat().st_mtime if self.datei.exists() else None
        if zeit == self._stand:
            return
        self._stand = zeit
        try:
            self.haus, self.fehler = konfig.lesen(self.datei), ""
        except (ValueError, OSError) as e:
            self.fehler = f"haus.toml: {str(e).splitlines()[-1].strip() if not hasattr(e, 'errors') else e.errors()[0]['msg']}"
            log.warning("%s", self.fehler)

    def zusehen(self) -> None:
        """Jemand sieht zu: nach einer Ruhezeit sofort neu fragen."""
        ruhte = time.monotonic() - self._gesehen > ZUSCHAUER_S
        self._gesehen = time.monotonic()
        if ruhte:
            for w in self._wecken.values():
                w.set()

    # ── Abfragen ─────────────────────────────────────────────────────────
    def _zugang(self, g: Geraet, befehlszeile: str) -> list[str]:
        if g.ziel is None:
            return ["/bin/sh", "-c", befehlszeile]
        # Eine Verbindung je Gerät bleibt offen, sonst kostet jede Abfrage eine neue Anmeldung
        return ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=6", "-o", "ServerAliveInterval=10", "-o", "ControlMaster=auto",
                "-o", f"ControlPath={self.ordner}/.ssh-%C", "-o", "ControlPersist=600", g.ziel, befehlszeile]

    async def _rufen(self, g: Geraet, befehlszeile: str, eingabe: str, frist: float) -> tuple[int, str, str]:
        p = await asyncio.create_subprocess_exec(*self._zugang(g, befehlszeile), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                                                 stderr=asyncio.subprocess.PIPE, start_new_session=True)
        try:
            aus, fehler = await asyncio.wait_for(p.communicate(eingabe.encode()), frist)
        except (TimeoutError, asyncio.CancelledError) as e:
            if p.returncode is None:
                p.kill()
                await p.wait()
            if isinstance(e, asyncio.CancelledError):
                raise
            return -1, "", "timed out"
        return p.returncode or 0, aus.decode(errors="replace"), fehler.decode(errors="replace")

    async def fragen(self, g: Geraet) -> Antwort:
        muster = {f"{a.kennung}/{p.name}": p.muster for a in self.haus.apps for p in a.programme if p.geraet == g.kennung}
        auftrag = json.dumps({"muster": muster, "vergeben": self.vergeben() if g.ziel is None else [], "platten": g.platten})
        python = f"'{sys.executable}' -" if g.ziel is None else "python3 -"
        code, aus, fehler = await self._rufen(g, python, f"AUFTRAG = {auftrag!r}\n" + SONDE.read_text(encoding="utf-8"), ABFRAGE_S)
        alt = self.antworten.get(g.kennung, Antwort())
        try:
            if code != 0:
                raise ValueError(grund(fehler))
            daten = json.loads(aus)
        except ValueError as e:
            return Antwort(erreichbar=False, geprueft=time.time(), meldung=str(e), daten=alt.daten)
        if g.ziel is None:
            await asyncio.to_thread(self._genau, daten)
        return Antwort(erreichbar=True, geprueft=time.time(), daten=daten, cpu=auslastung(daten, alt.daten, g.kennung), cpu_gesamt=gesamtlast(daten, alt.daten))

    @staticmethod
    def _genau(daten: dict) -> None:
        """Auf diesem Rechner ohne eingeblendete Dateien, wie bei den eigenen Teilen; ps kennt den Unterschied nicht."""
        for w in [*daten["dienste"], *daten["programme"].values()]:
            if w.get("pids"):
                fest = [prozess_speicher(p).fest for p in w["pids"]]
                w["mb"] = round(sum(f for f in fest if f is not None) / GIB * 1024, 1)

    async def erneuern(self, kennung: str) -> None:
        g = next((g for g in self.haus.geraete if g.kennung == kennung), None)
        if g is not None:
            async with self._sperren.setdefault(kennung, asyncio.Lock()):
                self.antworten[kennung] = await self.fragen(g)

    async def _geraet_schleife(self, kennung: str) -> None:
        wecker = self._wecken[kennung] = asyncio.Event()
        while any(g.kennung == kennung for g in self.haus.geraete):
            wecker.clear()
            try:
                await self.erneuern(kennung)
            except Exception:
                log.exception("Abfrage von %s gescheitert", kennung)
            takt = self.haus.takt_s if time.monotonic() - self._gesehen < ZUSCHAUER_S else self.haus.ruhetakt_s
            try:
                await asyncio.wait_for(wecker.wait(), takt)
            except TimeoutError:
                pass
        self._wecken.pop(kennung, None)
        self.antworten.pop(kennung, None)

    async def _namen(self) -> None:
        if not self.haus.netz_befehl or time.monotonic() - self._netz_zeit < self.haus.netz_takt_s and self._netz_zeit:
            return
        self._netz_zeit = time.monotonic()
        try:
            p = await asyncio.create_subprocess_exec(*(str(Path(b).expanduser()) for b in self.haus.netz_befehl), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
            aus, _ = await asyncio.wait_for(p.communicate(), 60)
            self.netz = namen_lesen(json.loads(aus))
        except (OSError, ValueError, TimeoutError) as e:
            log.warning("Namen im Heimnetz nicht lesbar: %s", e)

    async def schleife(self) -> None:
        laufend: dict[str, asyncio.Task] = {}
        try:
            while True:
                self.laden()
                for g in self.haus.geraete:
                    if g.kennung not in laufend or laufend[g.kennung].done():
                        laufend[g.kennung] = asyncio.create_task(self._geraet_schleife(g.kennung), name=f"haus-{g.kennung}")
                await self._namen()
                await asyncio.sleep(5)
        finally:
            for t in laufend.values():
                t.cancel()
            await asyncio.gather(*laufend.values(), return_exceptions=True)

    # ── Schalten ─────────────────────────────────────────────────────────
    async def schalten(self, teil: HausTeil, schaltung: Schaltung) -> Ergebnis:
        g = next(g for g in self.haus.geraete if g.kennung == teil.geraet)
        log.info("%s %s auf %s", schaltung.value, teil.voll, g.name)
        code, _, fehler = await self._rufen(g, befehl(teil, schaltung), "", SCHALTEN_S)
        if code != 0:
            log.warning("%s %s auf %s: %s", schaltung.value, teil.voll, g.name, grund(fehler))
        return Ergebnis(ziel=teil.kennung, erfolg=code == 0, meldung=grund(fehler) if code else "aus" if schaltung == Schaltung.ANHALTEN else "läuft")


def namen_lesen(daten: dict) -> dict[str, str]:
    """Namensliste des Heimnetzes: jeder Name und jede Adresse einer App zu ihrer Kennung."""
    namen: dict[str, str] = {}
    for a in daten.get("apps", []):
        for h in (a.get("hauptname"), *(a.get("weiterleitungen") or []), *(a.get("frueher") or []), a.get("adresse"), a.get("https")):
            if h:
                namen.setdefault(re.sub(r"^https?://", "", h).strip("/").lower(), a["kennung"])
    return namen
