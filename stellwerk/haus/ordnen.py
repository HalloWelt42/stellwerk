"""Aus den Antworten der Geräte und dem eigenen Stand wird ein Bild des Hauses: Bereiche, Apps, Teile, Abhängigkeiten.

Reine Funktionen ohne Zugriff nach außen, damit sie sich mit festen Antworten prüfen lassen.
"""

from __future__ import annotations

import re
from enum import Enum
from fnmatch import fnmatch

from dienstkern.zustand import Zustand
from pydantic import BaseModel

from ..konfig import App
from .konfig import OFFEN, SYSTEM, Bereich, Haus, HausApp


class TeilArt(str, Enum):
    STELLWERK = "stellwerk"        # Teil einer Webapp, die das Stellwerk führt
    CONTAINER = "container"
    SYSTEMD = "systemd"
    LAUNCHD = "launchd"
    ZEITPLAN = "zeitplan"          # läuft nur zu festen Zeiten (systemd, launchd, cron)
    STARTER = "starter"            # läuft einmal beim Hochfahren
    PROGRAMM = "programm"          # ohne Startdienst, etwa eine App mit Fenster


class HausTeil(BaseModel):
    kennung: str                   # geraet:art:name, eindeutig im Haus
    name: str                      # kurze Rolle, etwa Datenbank
    voll: str                      # Name auf dem Gerät
    geraet: str
    art: TeilArt
    an: bool | None                # None: Gerät antwortet nicht
    gestoert: bool = False
    schaltbar: bool = False
    autostart: bool = False        # startet nach einem Neustart des Geräts von selbst
    mb: float | None = None
    cpu: float | None = None       # Prozent eines Kerns
    seit: float | None = None


class HausAppAnsicht(BaseModel):
    kennung: str
    name: str
    bereich: str
    teile: list[HausTeil]
    braucht: list[str]
    gebraucht_von: list[str]
    schaltbar: bool = False        # als Ganzes; sonst höchstens je Teil
    webapp: str | None = None      # Kennung im Stellwerk, führt zur Detailansicht


class GeraetAnsicht(BaseModel):
    kennung: str
    name: str
    eigen: bool = False            # der Rechner, auf dem das Stellwerk läuft
    erreichbar: bool | None        # None: noch nicht gefragt
    geprueft: float | None = None
    meldung: str = ""
    kerne: int | None = None
    last: float | None = None
    cpu: float | None = None       # Prozent der ganzen Leistung, aus zwei Messungen
    ram_gb: float | None = None
    ram_belegt_gb: float | None = None
    platte_gb: float | None = None
    platte_belegt_gb: float | None = None


class HausStand(BaseModel):
    geraete: list[GeraetAnsicht]
    bereiche: list[Bereich]
    apps: list[HausAppAnsicht]
    fehler: str = ""               # haus.toml fehlerhaft: es gilt die letzte gültige Fassung


class Antwort(BaseModel):
    """Letzte Antwort eines Geräts; `cpu` sind Prozente je Teil, vom Erheber aus zwei Messungen gerechnet."""

    erreichbar: bool | None = None
    geprueft: float | None = None
    meldung: str = ""
    daten: dict = {}
    cpu: dict[str, float] = {}
    cpu_gesamt: float | None = None


ROLLEN = {"vorne": "Proxy", "web": "Web", "caddy": "Proxy", "db": "Datenbank", "postgres": "Datenbank", "datenbank": "Datenbank", "mariadb": "Datenbank",
          "redis": "Zwischenspeicher", "frontend": "Oberfläche", "oberflaeche": "Oberfläche", "backend": "Backend", "app": "App", "anwendung": "App", "entwuerfe": "Entwürfe"}


def rolle(name: str, app: str, projekt: str = "") -> str:
    """Kurzer Name eines Containers: ohne laufende Nummer und ohne den Namen seiner App."""
    n = re.sub(r"[-_]\d$", "", name)
    for vorn in sorted({app, projekt, projekt.split("-")[0]} - {""}, key=len, reverse=True):
        if n.startswith(vorn + "-"):
            n = n[len(vorn) + 1:]
            break
    n = "App" if n in (app, projekt) else ROLLEN.get(n, n)
    return n[:1].upper() + n[1:]


def _passt(muster: str, geraet: str, name: str) -> bool:
    ort, trenner, rest = muster.partition(":")
    return fnmatch(name, rest) and ort == geraet if trenner else fnmatch(name, muster)


class Zuordnung:
    """Welche App ein Fund ist. Unbekanntes bekommt eine eigene App im Bereich "Nicht zugeordnet"."""

    def __init__(self, haus: Haus) -> None:
        self.haus = haus
        self.apps: dict[str, HausApp] = {a.kennung: a for a in haus.apps}

    def _neu(self, kennung: str, name: str = "") -> str:
        k = re.sub(r"[^a-z0-9_-]+", "-", kennung.lower()).strip("-_")[:64] or "unbenannt"
        self.apps.setdefault(k, HausApp(kennung=k, name=name or kennung, bereich=OFFEN))
        return k

    def projekt(self, projekt: str, container: str) -> str:
        gesucht = projekt or container
        return next((a.kennung for a in self.haus.apps if gesucht in (a.projekte or [a.kennung])), None) or self._neu(gesucht)

    def dienst(self, geraet: str, name: str, eigen: bool) -> str:
        for a in self.haus.apps:
            if any(_passt(m, geraet, name) for m in a.dienste):
                return a.kennung
        if not eigen:
            self.apps.setdefault(SYSTEM, HausApp(kennung=SYSTEM, name="Betriebssystem", bereich=OFFEN, schaltbar=False))
            return SYSTEM
        kurz = re.sub(r"\.(service|timer)$", "", name)
        return self._neu(kurz, kurz.rsplit("/", 1)[-1])

    def webapp(self, kennung: str) -> str:
        return next((a.kennung for a in self.haus.apps if any(fnmatch(kennung, m) for m in a.stellwerk or [a.kennung])), None) or self._neu(kennung)


def _container(z: Zuordnung, g: str, w: Antwort) -> list[tuple[str, HausTeil]]:
    liste = []
    for c in w.daten.get("container", []):
        app = z.projekt(c["projekt"], c["name"])
        k = f"{g}:container:{c['name']}"
        liste.append((app, HausTeil(kennung=k, name=rolle(c["name"], app, c["projekt"]), voll=c["name"], geraet=g, art=TeilArt.CONTAINER, an=c["an"],
                                    gestoert=c["krank"], schaltbar=z.apps[app].schaltbar, autostart=c["autostart"], mb=c["mb"], cpu=w.cpu.get(k), seit=c["seit"])))
    return liste


def _dienste(z: Zuordnung, g: str, w: Antwort) -> list[tuple[str, HausTeil]]:
    liste = []
    for d in w.daten.get("dienste", []):
        app = z.dienst(g, d["name"], d["eigen"])
        art = {"zeitplan": TeilArt.ZEITPLAN, "starter": TeilArt.STARTER}.get(d["art"]) or (TeilArt.SYSTEMD if d["name"].endswith(".service") else TeilArt.LAUNCHD)
        verwaltung = "systemd" if d["name"].endswith((".service", ".timer")) else "launchd"
        k = f"{g}:{verwaltung}:{d['name']}"
        # Zu einem Zeitplan gehört ein einmaliger Dienst gleichen Namens; der Zeitplan steht für beide
        if art == TeilArt.STARTER and any(x["name"] == d["name"].replace(".service", ".timer") for x in w.daten["dienste"]):
            continue
        liste.append((app, HausTeil(kennung=k, name=re.sub(r"\.(service|timer)$", "", d["name"]), voll=d["name"], geraet=g, art=art, an=d["an"], gestoert=d["krank"],
                                    schaltbar=d["eigen"] and z.apps[app].schaltbar and art != TeilArt.STARTER, autostart=d["autostart"],
                                    mb=d.get("mb"), cpu=d.get("cpu", w.cpu.get(k)), seit=d.get("seit"))))
    for i, c in enumerate(w.daten.get("cron", [])):
        kurz = c["programm"].rsplit("/", 1)[-1]
        app = z.dienst(g, c["programm"], True)
        liste.append((app, HausTeil(kennung=f"{g}:cron:{i}", name=kurz, voll=f"{c['zeit']} {c['programm']}", geraet=g, art=TeilArt.ZEITPLAN, an=True, autostart=True)))
    return liste


def _programme(z: Zuordnung, g: str, w: Antwort) -> list[tuple[str, HausTeil]]:
    liste = []
    for a in z.haus.apps:
        for p in a.programme:
            if p.geraet == g and w.daten:
                f = w.daten.get("programme", {}).get(f"{a.kennung}/{p.name}")
                liste.append((a.kennung, HausTeil(kennung=f"{g}:programm:{a.kennung}/{p.name}", name=p.name, voll=p.name, geraet=g, art=TeilArt.PROGRAMM,
                                                  an=f is not None, mb=f["mb"] if f else None, cpu=f["cpu"] if f else None)))
    return liste


def adressbuch(haus: Haus, netz: dict[str, str]) -> dict[str, str]:
    """Adresse (rechner oder rechner:port) zu App. `netz` kommt aus der Namensliste des Heimnetzes mit deren Kennungen."""
    nach_netz = {n: a.kennung for a in haus.apps for n in (a.netz or [a.kennung])}
    buch = {h: nach_netz[k] for h, k in netz.items() if k in nach_netz}
    return buch | {h.lower(): a.kennung for a in haus.apps for h in a.adressen}


def ordnen(haus: Haus, antworten: dict[str, Antwort], eigene: list[tuple[App, list[HausTeil]]], netz: dict[str, str], fehler: str = "") -> HausStand:
    """`eigene`: die Webapps des Stellwerks mit ihren Teilen."""
    z = Zuordnung(haus)
    funde: list[tuple[str, HausTeil]] = []
    webapp: dict[str, str] = {}
    buch = adressbuch(haus, netz)
    kanten: dict[str, set[str]] = {}
    for app, teile in eigene:
        k = z.webapp(app.kennung)
        if k not in webapp or app.kennung == k:
            webapp[k] = app.kennung
        funde += [(k, t) for t in teile]
        namen = {a.name.lower(): a.kennung for a in haus.apps}
        kanten.setdefault(k, set()).update(namen[n.name.lower()] for n in app.nutzt if n.name.lower() in namen)
    for g in haus.geraete:
        w = antworten.get(g.kennung, Antwort())
        gefunden = _container(z, g.kennung, w) + _dienste(z, g.kennung, w) + _programme(z, g.kennung, w)
        if w.erreichbar is False and g.ziel is not None:
            for _, t in gefunden:
                t.an, t.gestoert, t.mb, t.cpu, t.schaltbar = None, False, None, None, False
        funde += gefunden
        orte = {c["name"].lower(): z.projekt(c["projekt"], c["name"]) for c in w.daten.get("container", [])}
        for c in w.daten.get("container", []):
            app = z.projekt(c["projekt"], c["name"])
            for adresse in c["adressen"]:
                ziel = buch.get(adresse) or buch.get(adresse.split(":")[0]) or orte.get(adresse.split(":")[0])
                if ziel:
                    kanten.setdefault(app, set()).add(ziel)
    for a in haus.apps:
        kanten.setdefault(a.kennung, set()).update(a.braucht)
    teile: dict[str, list[HausTeil]] = {}
    for k, t in funde:
        teile.setdefault(k, []).append(t)
    folge = {k: i for i, k in enumerate(z.apps)}
    da = sorted(teile, key=lambda k: folge[k])
    braucht = {k: sorted((b for b in kanten.get(k, ()) if b != k and b in teile), key=lambda b: folge[b]) for k in da}
    apps = [HausAppAnsicht(kennung=k, name=z.apps[k].name, bereich=z.apps[k].bereich, teile=teile[k], braucht=braucht[k],
                           gebraucht_von=[x for x in da if k in braucht[x]], schaltbar=not z.apps[k].einzeln and any(t.schaltbar for t in teile[k]),
                           webapp=webapp.get(k)) for k in da]
    bereiche = [*haus.bereiche, Bereich(kennung=OFFEN, name="Nicht zugeordnet", symbol="fa-circle-question")]
    genutzt = {a.bereich for a in apps}
    return HausStand(geraete=[geraet_ansicht(g.kennung, g.name, g.ziel is None, antworten.get(g.kennung, Antwort())) for g in haus.geraete],
                     bereiche=[b for b in bereiche if b.kennung in genutzt], apps=apps, fehler=fehler)


def geraet_ansicht(kennung: str, name: str, eigen: bool, w: Antwort) -> GeraetAnsicht:
    masse = {k: v for k, v in w.daten.get("geraet", {}).items() if k in GeraetAnsicht.model_fields} if w.erreichbar else {}
    return GeraetAnsicht(kennung=kennung, name=name, eigen=eigen, erreichbar=w.erreichbar, geprueft=w.geprueft, meldung=w.meldung, cpu=w.cpu_gesamt if w.erreichbar else None, **masse)


def eigener_teil(geraet: str, app: App, kennung: str, name: str, zustand: Zustand, soll_laeuft: bool, mb: float | None, cpu: float | None, seit: float | None) -> HausTeil:
    return HausTeil(kennung=f"{geraet}:stellwerk:{app.kennung}.{kennung}", name=name, voll=f"{app.name} {name}", geraet=geraet, art=TeilArt.STELLWERK,
                    an=zustand in (Zustand.LAEUFT, Zustand.STARTET, Zustand.STOPPT), gestoert=zustand == Zustand.GESTOERT, schaltbar=True,
                    autostart=soll_laeuft, mb=mb, cpu=cpu, seit=seit)
