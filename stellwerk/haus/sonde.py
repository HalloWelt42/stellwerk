"""Sonde: liest auf einem Gerät, was läuft, und schreibt es als JSON. Ändert nichts.

Läuft ohne Installation: das Stellwerk schickt diese Datei per SSH an `python3 -`. Darum nur Standardbibliothek und
Python ab 3.9. Aus den Umgebungen der Container gehen nur Zieladressen (Rechner und Port) hinaus, nie Werte.
"""

import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime

ADRESSE = re.compile(r"[a-z][a-z0-9+]*://(?:[^/\s\"'@]*@)?([a-z0-9][a-z0-9.-]*(?::\d+)?)", re.I)
MAC = sys.platform == "darwin"


def rufe(*befehl):
    try:
        return subprocess.run(befehl, capture_output=True, text=True, timeout=25).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def lies(pfad):
    try:
        with open(pfad) as f:
            return f.read()
    except OSError:
        return ""


def speicher_mb(pids):
    """Fest belegter Speicher der Prozesse unter Linux (ohne eingeblendete Dateien)."""
    kb = 0
    for p in pids:
        for z in lies("/proc/%s/status" % p).splitlines():
            if z.startswith(("RssAnon:", "RssShmem:")):
                kb += int(z.split()[1])
    return round(kb / 1024, 1)


def gruppe(pfad):
    """Speicher und Rechenzeit einer cgroup samt Untergruppen."""
    pids = []
    for ordner, _, dateien in os.walk("/sys/fs/cgroup" + pfad):
        if "cgroup.procs" in dateien:
            pids += lies(os.path.join(ordner, "cgroup.procs")).split()
    m = re.search(r"usage_usec (\d+)", lies("/sys/fs/cgroup%s/cpu.stat" % pfad))
    return (speicher_mb(pids) if pids else None), (int(m.group(1)) / 1e6 if m else None)


def zeitpunkt(text):
    m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)", text or "")
    if not m or text.startswith("0001"):
        return None
    return datetime.fromisoformat(m.group(1) + "+00:00").timestamp()


def container():
    if not shutil.which("docker"):
        return []
    ids = rufe("docker", "ps", "-aq").split()
    if not ids:
        return []
    liste = []
    for c in json.loads(rufe("docker", "inspect", *ids) or "[]"):
        s, k = c["State"], c["Config"]
        marken = k.get("Labels") or {}
        mb = cpu = None
        if s["Running"]:
            pfad = lies("/proc/%s/cgroup" % s["Pid"]).strip().split("::")[-1]
            mb, cpu = gruppe(pfad) if pfad else (None, None)
        text = "\n".join(w.split("=", 1)[1] for w in k.get("Env") or [] if "=" in w)
        liste.append({
            "name": c["Name"].lstrip("/"), "projekt": marken.get("com.docker.compose.project") or "",
            "dienst": marken.get("com.docker.compose.service") or "",
            "braucht": [d.split(":")[0] for d in (marken.get("com.docker.compose.depends_on") or "").split(",") if d],
            "an": bool(s["Running"]), "krank": (s.get("Health") or {}).get("Status") == "unhealthy" or bool(s.get("Restarting")),
            "abbild": k.get("Image") or "", "seit": zeitpunkt(s.get("StartedAt")) if s["Running"] else None,
            "autostart": (c["HostConfig"].get("RestartPolicy") or {}).get("Name") not in ("", "no", None),
            "mb": mb, "cpu_s": cpu, "adressen": sorted({a.lower() for a in ADRESSE.findall(text)})})
    return liste


def systemd():
    """Laufende Dienste und alles, was auf diesem Gerät selbst eingerichtet wurde (eigene Dateien, Zeitpläne)."""
    ort = "/etc/systemd/system"
    eigene = {n for n in os.listdir(ort) if n.endswith((".service", ".timer")) and "@" not in n and not os.path.islink(os.path.join(ort, n))}
    laufend = {z.split()[0] for z in rufe("systemctl", "list-units", "--type=service", "--state=running", "--no-legend", "--plain").splitlines() if z.strip()}
    namen = sorted(eigene | laufend)
    if not namen:
        return []
    felder = "Id,ActiveState,Type,UnitFileState,ControlGroup,Result,ActiveEnterTimestampMonotonic,Description"
    bloecke = rufe("systemctl", "show", "--property=" + felder, *namen).strip().split("\n\n")
    with open("/proc/uptime") as f:
        hoch = float(f.read().split()[0])
    jetzt, liste = datetime.now().timestamp(), []
    for b in bloecke:
        w = dict(z.split("=", 1) for z in b.splitlines() if "=" in z)
        name = w.get("Id", "")
        an = w.get("ActiveState") in ("active", "activating", "reloading")
        art = "zeitplan" if name.endswith(".timer") else "starter" if w.get("Type") == "oneshot" else "dienst"
        mb, cpu = gruppe(w["ControlGroup"]) if an and art != "zeitplan" and w.get("ControlGroup") else (None, None)
        if art == "starter" and mb is not None:
            art = "dienst"                      # einmaliger Start, dessen Programme weiterlaufen
        beginn = int(w.get("ActiveEnterTimestampMonotonic") or 0) / 1e6
        liste.append({"name": name, "art": art, "an": an, "krank": w.get("ActiveState") == "failed", "eigen": name in eigene,
                      "autostart": w.get("UnitFileState") == "enabled", "seit": round(jetzt - hoch + beginn) if an and beginn else None,
                      "mb": mb, "cpu_s": cpu, "text": w.get("Description", "")})
    return liste


def cron():
    """Zeilen der eigenen crontab: Zeitplan und Programm, ohne Argumente (dort können Schlüssel stehen)."""
    liste = []
    for z in rufe("crontab", "-l").splitlines():
        m = re.match(r"\s*(@\w+|(?:\S+\s+){4}\S+)\s+(\S.*)", z)
        if m and not z.lstrip().startswith("#"):
            adresse = re.search(r"https?://([\w.-]+(?::\d+)?)", m.group(2))
            pfad = re.search(r"(?:^|\s)(/[\w./-]+)", m.group(2))
            liste.append({"zeit": m.group(1), "programm": adresse.group(1) if adresse else pfad.group(1) if pfad else m.group(2).split()[0]})
    return liste


def prozesse():
    liste = {}
    for z in rufe("ps", "-axo", "pid=,ppid=,rss=,%cpu=,command=").splitlines():
        t = z.split(None, 4)
        if len(t) == 5:
            liste[int(t[0])] = {"eltern": int(t[1]), "mb": int(t[2]) / 1024, "cpu": float(t[3].replace(",", ".")), "befehl": t[4]}
    return liste


def mit_nachfahren(wurzeln, tabelle):
    menge, wachsend = set(wurzeln), True
    while wachsend:
        neu = {p for p, w in tabelle.items() if w["eltern"] in menge} - menge
        menge |= neu
        wachsend = bool(neu)
    return sorted(p for p in menge if p in tabelle)


def summe(pids, tabelle):
    return {"pids": pids, "mb": round(sum(tabelle[p]["mb"] for p in pids), 1), "cpu": round(sum(tabelle[p]["cpu"] for p in pids), 1)}


def launchd(tabelle, ohne):
    """Eigene Startdienste des angemeldeten Benutzers; die von macOS bleiben außen vor. `ohne`: Prozesse, die schon ein
    anderer Teil zählt (ein Dienst kann Eltern eines Programms sein, das für sich steht)."""
    import plistlib
    ort = os.path.expanduser("~/Library/LaunchAgents")
    dateien = {}
    for n in os.listdir(ort) if os.path.isdir(ort) else []:
        if n.endswith(".plist"):
            try:
                with open(os.path.join(ort, n), "rb") as f:
                    d = plistlib.load(f)
                dateien[d["Label"]] = (os.path.join(ort, n), "StartInterval" in d or "StartCalendarInterval" in d or not (d.get("KeepAlive") or d.get("RunAtLoad")))
            except Exception:
                continue
    geladen = {}
    for z in rufe("launchctl", "list").splitlines()[1:]:
        pid, _, name = (z.split("\t") + ["", ""])[:3]
        geladen[name] = int(pid) if pid.isdigit() else None
    liste = []
    for name in sorted(set(dateien) | {n for n in geladen if n and not n.startswith(("com.apple.", "application."))}):
        pid = geladen.get(name)
        datei, takt = dateien.get(name, ("", False))
        w = {"name": name, "art": "zeitplan" if takt and pid is None else "dienst", "an": pid is not None or (takt and name in geladen),
             "krank": False, "eigen": bool(datei), "autostart": name in geladen, "datei": datei, "text": ""}
        if pid is not None:
            w.update(summe([p for p in mit_nachfahren([pid], tabelle) if p == pid or p not in ohne], tabelle))
        liste.append(w)
    return liste


def takte():
    """Taktzähler aller Kerne seit dem Hochfahren: (belegt, gesamt)."""
    if not MAC:
        w = [int(x) for x in lies("/proc/stat").splitlines()[0].split()[1:9]]
        return sum(w) - w[3] - w[4], sum(w)     # ohne Leerlauf und Warten auf die Platte
    c = ctypes.CDLL("/usr/lib/libSystem.dylib")
    w, laenge = (ctypes.c_uint32 * 4)(), ctypes.c_uint32(4)
    if c.host_statistics(c.mach_host_self(), 3, w, ctypes.byref(laenge)) != 0:      # HOST_CPU_LOAD_INFO: Nutzer, System, Leerlauf, nice
        return 0, 0
    return sum(w) - w[2], sum(w)


def geraet(platten):
    orte = [p for p in platten if os.path.isdir(p)] or ["/System/Volumes/Data" if MAC and os.path.isdir("/System/Volumes/Data") else "/"]
    platte = [shutil.disk_usage(p) for p in orte]
    g = {"kerne": os.cpu_count() or 1, "last": round(os.getloadavg()[0], 2), "platte_gb": sum(p.total for p in platte) / 1e9,
         "platte_belegt_gb": sum(p.used for p in platte) / 1e9}
    if MAC:
        text = rufe("vm_stat")
        seite = int((re.search(r"page size of (\d+)", text) or [0, 16384])[1])
        w = {k.strip(): int(v) for k, v in re.findall(r"^(.+?):\s+(\d+)\.", text, re.M)}
        belegt = w.get("Anonymous pages", 0) - w.get("Pages purgeable", 0) + w.get("Pages wired down", 0) + w.get("Pages occupied by compressor", 0)
        g.update(ram_gb=int(rufe("sysctl", "-n", "hw.memsize") or 0) / 2**30, ram_belegt_gb=belegt * seite / 2**30)
    else:
        w = {z.split(":")[0]: int(z.split()[1]) for z in lies("/proc/meminfo").splitlines() if ":" in z}
        g.update(ram_gb=w["MemTotal"] / 2**20, ram_belegt_gb=(w["MemTotal"] - w["MemAvailable"]) / 2**20)
    return dict({k: round(v, 2) for k, v in g.items()}, takte=takte())


def messen(muster, vergeben, platten=()):
    """`muster`: Kennung zu regulärem Ausdruck, für Programme ohne Startdienst (etwa eine App mit Fenster).
    `vergeben`: Prozesse, die das Stellwerk schon als eigene Teile zählt.
    `platten`: Einhängepunkte, deren Platz zählt; ohne Angabe die Systemplatte."""
    d = {"geraet": geraet(platten), "zeit": datetime.now().timestamp(), "container": [], "dienste": [], "cron": cron(), "programme": {}}
    tabelle = prozesse()
    eigene = {os.getpid(), os.getppid()}
    for k, m in muster.items():
        treffer = [p for p, w in tabelle.items() if p not in eigene and re.search(m, w["befehl"])]
        if treffer:
            d["programme"][k] = summe(mit_nachfahren(treffer, tabelle), tabelle)
    if MAC:
        d["dienste"] = launchd(tabelle, set(vergeben) | {p for w in d["programme"].values() for p in w["pids"]})
    else:
        d["container"], d["dienste"] = container(), systemd()
    return d


if __name__ == "__main__":
    auftrag = json.loads(globals().get("AUFTRAG", "{}"))
    json.dump(messen(auftrag.get("muster", {}), auftrag.get("vergeben", []), auftrag.get("platten", [])), sys.stdout)
