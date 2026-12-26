"""haus.toml: welche Geräte es gibt, wie die Bereiche heißen und welcher Dienst zu welcher App gehört.

Die Datei ordnet nur. Was läuft, melden die Geräte selbst; was hier niemand kennt, zeigt die Oberfläche unter
"Nicht zugeordnet". Fehlt die Datei, zeigt das Stellwerk nur diesen Rechner.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

KENNUNG = r"^[a-z0-9][a-z0-9_-]{0,63}$"
SYSTEM = "system"                  # Sammelapp für Dienste des Betriebssystems
OFFEN = "nicht-zugeordnet"         # Bereich für alles, was haus.toml nicht kennt


class Streng(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Geraet(Streng):
    kennung: str = Field(pattern=KENNUNG)
    name: str
    ziel: str | None = Field(default=None, pattern=r"^[A-Za-z0-9._-]+@[A-Za-z0-9.:-]+$", description="SSH-Ziel benutzer@rechner; ohne: dieser Rechner")
    platten: list[str] = Field(default=[], description="Einhängepunkte, deren Platz zusammen zählt, etwa die Speicherpools eines NAS; ohne: die Systemplatte")


class Bereich(Streng):
    kennung: str = Field(pattern=KENNUNG)
    name: str
    symbol: str = Field(default="fa-cube", pattern=r"^fa-[a-z0-9-]+$")


class Programm(Streng):
    """Ein Programm ohne eigenen Startdienst, erkannt an seiner Befehlszeile. Nur ansehen, nicht schalten."""

    name: str
    geraet: str
    muster: str


class HausApp(Streng):
    kennung: str = Field(pattern=KENNUNG)
    name: str
    bereich: str
    projekte: list[str] = Field(default=[], description="Compose-Projekte auf den Geräten; ohne Angabe die Kennung")
    dienste: list[str] = Field(default=[], description="systemd- und launchd-Namen, * als Platzhalter; mit geraet: davor nur dort")
    stellwerk: list[str] = Field(default=[], description="Webapps des Stellwerks, * als Platzhalter; ohne Angabe die Kennung")
    programme: list[Programm] = []
    adressen: list[str] = Field(default=[], description="weitere Rechnernamen oder rechner:port, unter denen andere sie rufen")
    netz: list[str] = Field(default=[], description="Kennungen in der Namensliste des Heimnetzes; ohne Angabe die eigene")
    braucht: list[str] = Field(default=[], description="Abhängigkeiten, die sich nicht aus Adressen ergeben")
    schaltbar: bool = True
    einzeln: bool = Field(default=False, description="Sammlung: nur ihre Teile lassen sich schalten, nicht alle auf einmal")


class Haus(Streng):
    takt_s: float = Field(default=15, ge=5, description="Abstand der Abfragen, solange jemand zusieht")
    ruhetakt_s: float = Field(default=300, ge=30, description="Abstand, wenn niemand zusieht")
    netz_befehl: list[str] = Field(default=[], description="gibt die Namen im Heimnetz als JSON aus (apps mit kennung, hauptname, adresse)")
    netz_takt_s: float = Field(default=1800, ge=60)
    geraete: list[Geraet] = Field(default_factory=lambda: [Geraet(kennung="hier", name="Dieser Rechner")])
    bereiche: list[Bereich] = []
    apps: list[HausApp] = []

    @model_validator(mode="after")
    def _stimmig(self) -> Haus:
        for was, werte in (("Geräte", self.geraete), ("Bereiche", self.bereiche), ("Apps", self.apps)):
            k = [w.kennung for w in werte]
            if doppelt := sorted({x for x in k if k.count(x) > 1}):
                raise ValueError(f"{was} doppelt: {', '.join(doppelt)}")
        if sum(g.ziel is None for g in self.geraete) != 1:
            raise ValueError("genau ein Gerät ohne ziel: der Rechner, auf dem das Stellwerk läuft")
        bereiche, apps, geraete = ({w.kennung for w in l} for l in (self.bereiche, self.apps, self.geraete))
        for a in self.apps:
            if a.bereich not in bereiche:
                raise ValueError(f"{a.kennung}: Bereich {a.bereich} gibt es nicht")
            if fremd := [b for b in a.braucht if b not in apps]:
                raise ValueError(f"{a.kennung} braucht {', '.join(fremd)}, das es hier nicht gibt")
            if fremd := [p.geraet for p in a.programme if p.geraet not in geraete]:
                raise ValueError(f"{a.kennung}: Gerät {', '.join(fremd)} gibt es nicht")
        return self

    @property
    def hier(self) -> Geraet:
        return next(g for g in self.geraete if g.ziel is None)


def lesen(datei: Path) -> Haus:
    try:
        with open(datei, "rb") as f:
            return Haus.model_validate(tomllib.load(f))
    except FileNotFoundError:
        return Haus()
