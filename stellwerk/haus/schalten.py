"""Befehle zum Schalten eines Teils, je Art an einer Stelle. Gebaut wird nur für Teile aus dem aktuellen Stand.

Angehalten heißt überall dasselbe: aus, und auch nach einem Neustart des Geräts aus, bis jemand wieder startet.
Container halten das selbst (Neustartregel "unless-stopped"), bei systemd und launchd wird dazu der Selbststart geschaltet.
"""

from __future__ import annotations

import shlex

from ..betrieb import Schaltung
from .ordnen import HausTeil


def befehl(teil: HausTeil, schaltung: Schaltung) -> str:
    """Befehlszeile für die Shell des Geräts. Neustarten: anhalten und starten in einem."""
    verwaltung = teil.kennung.split(":")[1]
    n = shlex.quote(teil.voll)
    if verwaltung == "container":
        return {Schaltung.STARTEN: f"docker start {n}", Schaltung.ANHALTEN: f"docker stop {n}", Schaltung.NEUSTARTEN: f"docker restart {n}"}[schaltung]
    if verwaltung == "systemd":
        s = "sudo -n systemctl"
        return {Schaltung.STARTEN: f"{s} enable {n} 2>/dev/null; {s} start {n}", Schaltung.ANHALTEN: f"{s} disable {n} 2>/dev/null; {s} stop {n}",
                Schaltung.NEUSTARTEN: f"{s} restart {n}"}[schaltung]
    if verwaltung == "launchd":
        dienst = f'"gui/$(id -u)/"{n}'
        datei = f'"$(grep -l {shlex.quote(f"<string>{teil.voll}</string>")} "$HOME"/Library/LaunchAgents/*.plist | head -1)"'
        # bootout kehrt zurück, bevor der Dienst weg ist; erst dann lässt er sich wieder laden
        warten = f"for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do launchctl print {dienst} >/dev/null 2>&1 || break; sleep 0.5; done"
        an = f'launchctl enable {dienst}; launchctl bootstrap "gui/$(id -u)" {datei}'
        return {Schaltung.STARTEN: an, Schaltung.ANHALTEN: f"launchctl disable {dienst}; launchctl bootout {dienst}; {warten}; ! launchctl print {dienst} >/dev/null 2>&1",
                Schaltung.NEUSTARTEN: f"launchctl kickstart -k {dienst}"}[schaltung]
    raise ValueError(f"{teil.voll} lässt sich nicht schalten")


def reihenfolge(teile: list[HausTeil], container: dict[str, dict], schaltung: Schaltung) -> list[HausTeil]:
    """Startreihenfolge: wer gebraucht wird, zuerst (aus den Angaben der Compose-Datei), Oberflächen und Proxys zuletzt.
    Anhalten umgekehrt. `container`: Angaben der Sonde je Kennung des Teils."""
    offen, fertig = sorted(teile, key=lambda t: t.name == "Proxy"), []
    while offen:
        def wartet(t: HausTeil) -> bool:
            c = container.get(t.kennung, {})
            return any(x is not t and container.get(x.kennung, {}).get("dienst") in c.get("braucht", []) and container[x.kennung]["projekt"] == c.get("projekt")
                       for x in offen if x.kennung in container)
        naechster = next((t for t in offen if not wartet(t)), offen[0])
        fertig.append(naechster)
        offen.remove(naechster)
    return fertig[::-1] if schaltung == Schaltung.ANHALTEN else fertig
