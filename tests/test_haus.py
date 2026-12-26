"""Alle Geräte: Zuordnung, Abhängigkeiten, Befehle, Auslastung und Schalten, ohne echtes Gerät (die Antworten sind fest)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from stellwerk.api import erstellen
from stellwerk.betrieb import Schaltung
from stellwerk.haus import konfig, sonde
from stellwerk.haus.erheben import SONDE, Erheber, auslastung, gesamtlast, grund, namen_lesen
from stellwerk.haus.konfig import Haus
from stellwerk.haus.ordnen import Antwort, HausTeil, TeilArt, ordnen, rolle
from stellwerk.haus.schalten import befehl, reihenfolge

from hilfen import freier_port, offen, server, stellwerk

SCHREIBEN = {"X-Stellwerk": "1"}
HAUS = """
[[geraete]]
kennung = "hier"
name = "Mac"
[[geraete]]
kennung = "pi"
name = "Pi"
ziel = "pi@pi.example"
[[bereiche]]
kennung = "wissen"
name = "Wissen"
[[apps]]
kennung = "buch"
name = "Buch"
bereich = "wissen"
projekte = ["buch-77"]
dienste = ["pi:buch-*"]
[[apps]]
kennung = "wolke"
name = "Wolke"
bereich = "wissen"
adressen = ["wolke.example:8443"]
"""


def container(name: str, projekt: str, dienst: str = "", braucht: tuple[str, ...] = (), adressen: tuple[str, ...] = (), an: bool = True, cpu_s: float | None = 1.0) -> dict:
    return {"name": name, "projekt": projekt, "dienst": dienst or name, "braucht": list(braucht), "an": an, "krank": False, "abbild": "x", "seit": 1.0,
            "autostart": True, "mb": 10.0, "cpu_s": cpu_s, "adressen": list(adressen)}


def dienst(name: str, art: str = "dienst", eigen: bool = True, an: bool = True) -> dict:
    return {"name": name, "art": art, "an": an, "krank": False, "eigen": eigen, "autostart": True, "seit": None, "mb": 5.0, "cpu_s": 2.0, "text": ""}


DATEN = {"zeit": 100.0, "geraet": {"kerne": 4, "last": 0.5, "ram_gb": 16, "ram_belegt_gb": 4, "platte_gb": 100, "platte_belegt_gb": 20},
         "container": [container("buch-77-db-1", "buch-77", "db"), container("buch-77-app-1", "buch-77", "app", ("db",), ("wolke.example:8443", "unbekannt.example")),
                       container("buch-77-vorne-1", "buch-77", "vorne", ("app",)), container("wolke", "wolke", an=False, cpu_s=None), container("fremd", "")],
         "dienste": [dienst("buch-sichern.timer", "zeitplan"), dienst("buch-sichern.service", "starter", an=False), dienst("buch-kern.service"), dienst("ssh.service", eigen=False)],
         "cron": [{"zeit": "0 3 * * *", "programm": "/opt/alt.sh"}], "programme": {}}


@pytest.fixture
def haus(tmp_path: Path) -> Haus:
    (tmp_path / "haus.toml").write_text(HAUS)
    return konfig.lesen(tmp_path / "haus.toml")


def test_ordnen_gruppiert_und_verbindet(haus: Haus):
    s = ordnen(haus, {"pi": Antwort(erreichbar=True, daten=DATEN)}, [], {})
    apps = {a.kennung: a for a in s.apps}
    assert {t.name: t.art for t in apps["buch"].teile} == {"Datenbank": "container", "App": "container", "Proxy": "container", "buch-sichern": "zeitplan", "buch-kern": "systemd"}
    assert apps["buch"].braucht == ["wolke"] and apps["wolke"].gebraucht_von == ["buch"]
    assert not apps["wolke"].teile[0].an and apps["wolke"].schaltbar
    # Unbekanntes geht nicht verloren, Betriebssystem ist gesammelt und nicht schaltbar
    assert apps["fremd"].bereich == konfig.OFFEN and any(t.name == "alt.sh" for a in s.apps if a.bereich == konfig.OFFEN for t in a.teile)
    assert [t.voll for t in apps["system"].teile] == ["ssh.service"] and not apps["system"].schaltbar
    assert [b.kennung for b in s.bereiche] == ["wissen", konfig.OFFEN]


def test_geraet_aus_heisst_unbekannt_nicht_aus(haus: Haus):
    s = ordnen(haus, {"pi": Antwort(erreichbar=False, meldung="nicht erreichbar", daten=DATEN)}, [], {})
    buch = next(a for a in s.apps if a.kennung == "buch")
    assert all(t.an is None and not t.schaltbar for t in buch.teile) and not buch.schaltbar
    assert next(g for g in s.geraete if g.kennung == "pi").ram_gb is None


def test_rollen():
    assert [rolle(*x) for x in (("wetter-prod-postgres-1", "wetter", "wetter-prod"), ("wetter", "wetter"), ("zusage-posten", "zusage"), ("pi-hole", "namen"))] == ["Datenbank", "App", "Posten", "Pi-hole"]


@pytest.mark.parametrize("text", ["[[geraete]]\nkennung='a'\nname='A'\nziel='-oProxyCommand=x'", "[[geraete]]\nkennung='a'\nname='A'\nziel='u@r'",
                                  HAUS + "bruacht = []", HAUS + 'braucht = ["gibtsnicht"]'])
def test_fehlerhafte_datei(tmp_path: Path, text: str):
    (tmp_path / "haus.toml").write_text(text)
    with pytest.raises(ValueError):
        konfig.lesen(tmp_path / "haus.toml")
    e = Erheber(tmp_path, list)
    assert e.fehler.startswith("haus.toml: ") and e.haus.hier.kennung == "hier"


def teil(kennung: str, art: TeilArt, name: str = "x") -> HausTeil:
    return HausTeil(kennung=kennung, name=name, voll=kennung.split(":", 2)[2], geraet="pi", art=art, an=True, schaltbar=True)


def test_befehle():
    c = teil("pi:container:wolke; rm -rf x", TeilArt.CONTAINER)
    assert befehl(c, Schaltung.ANHALTEN) == "docker stop 'wolke; rm -rf x'"
    t = teil("pi:systemd:buch-sichern.timer", TeilArt.ZEITPLAN)
    assert befehl(t, Schaltung.ANHALTEN).endswith("systemctl stop buch-sichern.timer")
    for s in Schaltung:                                                # gültige Shell in jeder Art
        for x in (c, t, teil("pi:launchd:de.probe.dienst", TeilArt.LAUNCHD)):
            assert subprocess.run(["sh", "-n", "-c", befehl(x, s)]).returncode == 0
    with pytest.raises(ValueError):
        befehl(teil("pi:cron:0", TeilArt.ZEITPLAN), Schaltung.STARTEN)


def test_reihenfolge(haus: Haus):
    s = ordnen(haus, {"pi": Antwort(erreichbar=True, daten=DATEN)}, [], {})
    teile = [t for a in s.apps if a.kennung == "buch" for t in a.teile if t.art == TeilArt.CONTAINER][::-1]
    angaben = {f"pi:container:{c['name']}": c for c in DATEN["container"]}
    assert [t.name for t in reihenfolge(teile, angaben, Schaltung.STARTEN)] == ["Datenbank", "App", "Proxy"]
    assert [t.name for t in reihenfolge(teile, angaben, Schaltung.ANHALTEN)] == ["Proxy", "App", "Datenbank"]


def test_auslastung_und_kleinteile():
    neu = {"zeit": 110.0, "container": [container("a", "a", cpu_s=6.0), container("neu", "a", cpu_s=3.0)], "dienste": []}
    assert auslastung(neu, {"zeit": 100.0, "container": [container("a", "a", cpu_s=1.0)]}, "pi") == {"pi:container:a": 50.0}
    assert auslastung(neu, {}, "pi") == {}
    assert gesamtlast({"geraet": {"takte": [150, 1200]}}, {"geraet": {"takte": [100, 1000]}}) == 25.0 and gesamtlast(neu, {}) is None
    assert grund("x\nssh: connect to host 1.2.3.4 port 22: Host is down") == "nicht erreichbar" and grund("Error: No such container: a") == "Error: No such container: a"
    assert namen_lesen({"apps": [{"kennung": "wolke", "hauptname": "wolke.example", "adresse": "https://1.2.3.4:5"}]}) == {"wolke.example": "wolke", "1.2.3.4:5": "wolke"}


def test_sonde_gibt_nur_adressen_heraus():
    text = "https://nutzer:geheim@wolke.example:8443/pfad?schluessel=geheim postgres://a:geheim@db:5432/x geheim"
    assert sonde.ADRESSE.findall(text) == ["wolke.example:8443", "db:5432"]


def test_sonde_laeuft_ohne_installation():
    r = subprocess.run([sys.executable, "-I", "-"], input='AUFTRAG = \'{"muster": {"a/b": "gibt-es-nirgends-xyz"}}\'\n' + SONDE.read_text(), capture_output=True, text=True, timeout=60)
    d = json.loads(r.stdout)
    assert d["geraet"]["kerne"] >= 1 and d["geraet"]["ram_belegt_gb"] > 0 and d["programme"] == {}


def test_schnittstelle_schaltet_nur_bekanntes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    port, rufe = freier_port(), []

    async def rufen(self, g, befehlszeile, eingabe, frist):
        rufe.append((g.kennung, befehlszeile))
        return (0, json.dumps(DATEN if g.kennung == "pi" else DATEN | {"container": [], "dienste": [], "cron": []}), "") if eingabe else (1 if "wolke" in befehlszeile else 0, "", "Error: kaputt")
    monkeypatch.setattr(Erheber, "_rufen", rufen)
    o = stellwerk(tmp_path, {"buch": f'name = "Buch"\n[[teile]]\nkennung = "werk"\nname = "Werk"\nordner = "{tmp_path}"\nbefehl = {server(port)}\nport = {port}\nstartzeit_s = 15\nanhaltezeit_s = 5\n'})
    (o.wurzel / "haus.toml").write_text(HAUS)
    with TestClient(erstellen(o), base_url="http://127.0.0.1") as c:
        def buch() -> dict:
            return next(a for a in c.get("/api/haus").json()["apps"] if a["kennung"] == "buch")
        for _ in range(100):
            if len(buch()["teile"]) == 6:
                break
        a = buch()
        assert a["webapp"] == "buch" and {t["geraet"] for t in a["teile"]} == {"hier", "pi"}
        assert c.post("/api/haus/buch/starten").status_code == 403
        assert c.post("/api/haus/gibtsnicht/starten", headers=SCHREIBEN).status_code == 404
        assert c.post("/api/haus/buch/teile/pi:container:anderes/anhalten", headers=SCHREIBEN).status_code == 404
        # Der eigene Teil läuft über das Stellwerk, nicht über einen Befehl auf dem Gerät
        assert c.post("/api/haus/buch/teile/hier:stellwerk:buch.werk/starten", headers=SCHREIBEN).json()["erfolg"] and offen(port)
        rufe.clear()
        assert c.post("/api/haus/buch/anhalten", headers=SCHREIBEN).json()["erfolg"] and not offen(port)
        befehle = [b for g, b in rufe if b.startswith("docker")]
        assert befehle == ["docker stop buch-77-vorne-1", "docker stop buch-77-app-1", "docker stop buch-77-db-1"]
        r = c.post("/api/haus/wolke/starten", headers=SCHREIBEN).json()
        assert not r["erfolg"] and "kaputt" in r["meldung"]
        assert not c.post("/api/haus/system/anhalten", headers=SCHREIBEN).json()["erfolg"]


def test_platten_zaehlen_zusammen(tmp_path):
    system, doppelt = sonde.geraet([]), sonde.geraet([str(tmp_path), str(tmp_path)])
    einzeln = sonde.geraet([str(tmp_path)])
    assert doppelt["platte_gb"] == pytest.approx(2 * einzeln["platte_gb"], rel=0.01)
    assert sonde.geraet(["/gibt/es/nicht"])["platte_gb"] == system["platte_gb"]
