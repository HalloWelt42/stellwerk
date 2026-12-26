"""Das Haus als Ganzes: Stand aus allen Geräten und den eigenen Webapps, Schalten je App oder Teil."""

from __future__ import annotations

import asyncio

from dienstkern.verwalter import Ergebnis
from dienstkern.zustand import Soll

from ..betrieb import Schaltung, Verwalter
from ..konfig import App
from ..prozesse import Prozesse
from .erheben import Erheber
from .ordnen import HausAppAnsicht, HausStand, HausTeil, TeilArt, eigener_teil, ordnen
from .schalten import reihenfolge


class Steuerung:
    def __init__(self, verwalter: Verwalter) -> None:
        self.verwalter = verwalter
        self.erheber = Erheber(verwalter.ordner.wurzel, lambda: [p for w in verwalter.prozesse.values() for p in w.pids])

    def _eigene(self) -> list[tuple[App, list[HausTeil]]]:
        v, hier = self.verwalter, self.erheber.haus.hier.kennung
        liste = []
        for a in v.apps.values():
            teile = []
            for t in a.teile:
                if (d := v.dienste.get(a.teilkennung(t.kennung))) is not None:
                    b = d.bericht()
                    teile.append(eigener_teil(hier, a, t.kennung, t.name, b.zustand, b.soll == Soll.LAEUFT, b.gb_jetzt * 1024 if b.gb_jetzt is not None else None,
                                              b.cpu_prozent, v.prozesse.get(d.kennung, Prozesse()).seit))
            liste.append((a, teile))
        return liste

    def stand(self) -> HausStand:
        e = self.erheber
        return ordnen(e.haus, e.antworten, self._eigene(), e.netz, e.fehler)

    def app(self, kennung: str) -> HausAppAnsicht | None:
        return next((a for a in self.stand().apps if a.kennung == kennung), None)

    async def teil_schalten(self, teil: HausTeil, schaltung: Schaltung) -> Ergebnis:
        if not teil.schaltbar:
            return Ergebnis(ziel=teil.kennung, erfolg=False, meldung="lässt sich hier nicht schalten")
        e = await self._einer(teil, schaltung)
        await self._nachsehen([teil])
        return e

    async def app_schalten(self, app: HausAppAnsicht, schaltung: Schaltung) -> Ergebnis:
        """Alle schaltbaren Teile, je Gerät in der Reihenfolge ihrer Abhängigkeiten. Neu gestartet wird nur, was läuft."""
        if not app.schaltbar:
            return Ergebnis(ziel=app.kennung, erfolg=False, meldung="lässt sich nur je Teil schalten")
        teile = [t for t in app.teile if t.schaltbar and (t.an if schaltung != Schaltung.STARTEN else not t.an)]
        if not teile:
            return Ergebnis(ziel=app.kennung, erfolg=True, meldung="nichts zu tun")
        gruppen = [[t for t in teile if t.art == TeilArt.STELLWERK]] + [[t for t in teile if t.art != TeilArt.STELLWERK and t.geraet == g.kennung] for g in self.erheber.haus.geraete]
        fehler = [f for liste in await asyncio.gather(*(self._gruppe(g, schaltung) for g in gruppen)) for f in liste]
        await self._nachsehen(teile)
        return Ergebnis(ziel=app.kennung, erfolg=not fehler, meldung="; ".join(fehler) or ("aus" if schaltung == Schaltung.ANHALTEN else "läuft"))

    async def _gruppe(self, teile: list[HausTeil], schaltung: Schaltung) -> list[str]:
        angaben = {f"{g}:container:{c['name']}": c for g, w in self.erheber.antworten.items() for c in w.daten.get("container", [])}
        fehler = []
        for t in reihenfolge(teile, angaben, schaltung):
            if not (e := await self._einer(t, schaltung)).erfolg:
                fehler.append(f"{t.name}: {e.meldung}")
                if schaltung == Schaltung.STARTEN:
                    break                   # was darauf aufbaut, hätte keine Grundlage
        return fehler

    async def _einer(self, teil: HausTeil, schaltung: Schaltung) -> Ergebnis:
        if teil.art == TeilArt.STELLWERK:
            app, _, name = teil.kennung.split(":", 2)[2].partition(".")
            return await self.verwalter.teil_schalten(app, name, schaltung)
        return await self.erheber.schalten(teil, schaltung)

    async def _nachsehen(self, teile: list[HausTeil]) -> None:
        await asyncio.gather(*(self.erheber.erneuern(g) for g in {t.geraet for t in teile if t.art != TeilArt.STELLWERK}))
