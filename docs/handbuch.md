---
zweck: "Startet und stoppt die eigenen Webapps eines Rechners, nativ oder mit Docker, je Webapp mit ihren Teilen in der richtigen Reihenfolge, und zeigt ihren Zustand."
geraet: [mac]
abhaengigkeiten: [maschinenraum]
daten:
  - "Mac: `~/Stellwerk` mit `apps/` (eine Datei je Webapp mit ihren Teilen), `einstellungen.toml`, `zustand.json` (Sollzustand), `protokolle/` (je Teil ein Protokoll)"
  - "Mac: `~/Stellwerk/haus.toml`: Geräte, Bereiche und welcher Dienst zu welcher App gehört"
  - "Mac: `~/Maschinenraum/betrieb/stellwerk.toml`, der Eintrag des Stellwerks im Maschinenraum (von der Installation geschrieben)"
sicherung:
  - "kein eigenes Werkzeug (Stand 24.10.2026); `~/Stellwerk/apps` und `~/Stellwerk/haus.toml` gehören zur Sicherung des Macs (siehe Grundlage Mac). Die Einträge der Webapps liegen als `stellwerk.toml` in ihren Repos und lassen sich von dort neu kopieren"
schluessel_orte: []
einrichten: einrichten.sh
stand: 50faa2a
---

# Stellwerk

## Zweck

Das Stellwerk (Kurzzweck "App-Steuerung", so steht es im Kopf und im Titel des Reiters) ist nur dafür da, die eigenen
Webapps eines Rechners zu starten und zu stoppen, mit Docker oder ohne, je nach Art. Jede Webapp hat eine Datei in `~/Stellwerk/apps/` mit ihren Teilen (etwa Datenbank, Backend,
Oberfläche); das Stellwerk startet sie in der Reihenfolge ihrer Abhängigkeiten, prüft, ob sie antworten, startet sie
nach einem Absturz begrenzt neu und schreibt je Teil ein Protokoll. Docker Desktop startet es bei Bedarf; angehalten
wird Docker nur von Hand und nur, wenn kein Docker-Teil mehr läuft.

Dazu zeigt es alle Geräte im Haus: Es fragt Pis und Macs per SSH, was auf ihnen läuft (Container, systemd, launchd,
Zeitpläne, Programme), und ordnet es nach `~/Stellwerk/haus.toml` in Bereiche und Apps. Vier Ansichten: "Dienste" (alles
nach Bereichen), "Abhängigkeiten" (wer braucht wen, als Bild), "Geräte" (CPU, RAM, Platte und die größten Apps) und
"Hintergrund" (was läuft, ohne dass das Stellwerk es gestartet hat). Rechts steht die gewählte App mit Start, Stopp und
Neustart, auch je Teil. Stopp und Neustart lösen erst nach einer Sekunde Halten aus. Ein gelber Punkt heißt: Ein Teil, der
laufen müsste, läuft nicht.

"Protokoll & Details" führt bei den Webapps des Stellwerks zu `/apps/<kennung>`: alle Teile mit Port, Ordner, RAM,
eingeblendeten Dateien, Platte und Laufzeit, Protokollauszug, Startreihenfolge und äußere Abhängigkeiten.

Am Mac laufen darüber unter anderem der Vektorspeicher von [[Fundus]] und die Datenbank und der Browser von
[[Zusage]]. KI-Dienste gehören nicht hierher, sie laufen im [[Maschinenraum]]; Webapps nutzen KI nur über die
[[Leitstelle]].

Es läuft als launchd-Dienst `stellwerk` mit Oberfläche im Browser (nur dieser Rechner, Port {{port:stellwerk}}) und
steht im Symbol des Maschinenraums in der Menüleiste unter Betrieb.

## Was sie braucht

- Mac nach [[Grundlage Mac]]: Python ab 3.11, Node.js für die Oberfläche, Docker Desktop für die Docker-Teile.
- [[Maschinenraum]]: die Installation trägt das Stellwerk dort unter `betrieb/` ein; so steht es in dessen
  Menüleistensymbol und kann von dort gestartet und angehalten werden.

## Neu einrichten

Zwei Wege. Aus der Sicherung: `~/Stellwerk` vor der Installation zurückspielen (Webapps, Einstellungen,
Sollzustand); die Installation lässt den Ordner stehen. Frisch: die Installation legt ihn leer an, dann kommen die
Webapps einzeln hinzu, jede mit dem `stellwerk.toml` aus ihrem Repo.

### 1. Klon und Installation

```
git clone {{repo}} {{ordner}}
cd {{ordner}} && ./einrichten.sh
```

`./einrichten.sh` ruft `./installieren.sh`: Ordner `~/Stellwerk` (Modus 700), Programm in eigenem venv
(`~/Stellwerk/.venv`), Oberfläche bauen, launchd-Dienst `stellwerk` (startet mit der Anmeldung) und der Eintrag
`~/Maschinenraum/betrieb/stellwerk.toml`.

Probe: `curl -s http://127.0.0.1:{{port:stellwerk}}/api/version` meldet `{"version":"{{fassung}}"}`, und im Symbol des
Maschinenraums steht das Stellwerk unter Betrieb.

### 2. Webapps eintragen

Aus der Sicherung liegen sie schon in `~/Stellwerk/apps/`. Frisch je Webapp ihr Eintrag aus dem Repo:
`cp <repo>/stellwerk.toml ~/Stellwerk/apps/<kennung>.toml` (die Seite jeder App sagt, ob sie einen hat; manche
Einträge, etwa der Betrieb von Zusage, liegen nur hier). Das Stellwerk liest neue und geänderte Dateien von selbst; eine
fehlerhafte Datei hält ihre Webapp nicht an, der Fehler steht unter Ladefehler.

Jeder neue Eintrag braucht `zweck`: wofür die App da ist, ein Begriff oder wenige Wörter, höchstens 40 Zeichen (etwa
"Wissensspeicher", "Bewerbungen", "Textprüfung"). Ältere Einträge ohne Zweck laufen weiter, die Oberfläche zeigt dann
"Zweck fehlt: in der App-Datei eintragen". Eine längere Erklärung gehört in `beschreibung` (nur in der Detailansicht).
Was die App außerhalb ihrer Teile braucht, steht je Eintrag unter `nutzt` mit `name`, `zweck` und `pruefadresse` oder `port`
(mit `rechner`); Felder und Beispiel im README und in `beispiele/notizbuch.toml`. Wo ein Teil seine Daten hält, nennt
`daten` (Ordner oder Dateien, etwa `daten = ["~/Fundus/vektorspeicher/daten"]`); das Stellwerk misst ihre Größe alle
10 Minuten im Hintergrund (`[platte]` in `einstellungen.toml`) und zeigt sie als Platte. Docker-Teile brauchen das nur
für eingebundene Ordner, ihre Volumes zählen von selbst.

Probe: die Oberfläche zeigt unter Dienste jede eingetragene App mit ihren Teilen; ein Start über die Oberfläche bringt
alle Teile auf "läuft".

### 3. Geräte eintragen

`~/Stellwerk/haus.toml` aus der Sicherung zurücklegen (Modus 600) oder mit `beispiele/haus.toml` neu anfangen; Felder im
README unter "Alle Geräte". Jedes Gerät braucht einen SSH-Zugang mit Schlüssel vom Mac aus; auf den Pis muss
`sudo -n systemctl` ohne Passwort gehen, sonst lassen sich systemd-Dienste nur ansehen.

Das NAS fragt das Stellwerk als `alpha` mit dem Schlüssel des Macs ab; seine Speicherpools stehen dort unter `platten`.
`sudo` verlangt am NAS ein Passwort: Container lassen sich schalten, die Dienste des NAS-Systems nur ansehen.

Probe: im Kopf der Oberfläche steht bei jedem eingeschalteten Gerät eine Zahl statt "aus".

## Sicherung und Rückspielen

Ein eigenes Sicherungswerkzeug gibt es nicht (Stand 24.10.2026), das Werkzeug Sicherungen holt nichts vom Stellwerk.
Wichtig sind `~/Stellwerk/apps` und `~/Stellwerk/haus.toml`; sie gehören zur Sicherung des Macs (siehe [[Grundlage Mac]]). Die meisten Einträge lassen
sich aus den Repos der Apps neu kopieren. Zurückspielen: Ordner an seinen Ort legen (Modus 700), dann Schritt 1.

## Wenn etwas klemmt

- Ein Gerät steht auf "aus", obwohl es läuft: Der Grund steht beim Darüberfahren. Meist fehlt der SSH-Schlüssel, oder macOS
  hat dem Stellwerk den Zugriff auf das lokale Netzwerk entzogen (Systemeinstellungen, Datenschutz).
- Etwas steht unter "Nicht zugeordnet": in `~/Stellwerk/haus.toml` bei der passenden App unter `dienste` oder `projekte`
  eintragen. Die Änderung gilt sofort.
- Ein Teil startet nicht: in der Detailansicht der Webapp das Protokoll des Teils ansehen
  (`~/Stellwerk/protokolle/<app>.<teil>.log`); dort lässt er sich auch einzeln starten.
- Eine äußere Abhängigkeit ist "nicht erreichbar": sie läuft woanders (Pi, Maschinenraum) und wird dort gestartet, nie
  vom Stellwerk. Geprüft wird alle 30 s (`[nutzt]` in `einstellungen.toml`), die Meldung nennt den Grund.
- Platte zeigt "-" oder "fehlt: <pfad>": `daten` im Eintrag fehlt oder nennt einen Ort, den es nicht gibt; nach dem
  Ändern misst das Stellwerk im nächsten Takt neu. Volumes von Docker-Teilen misst es nur, solange Docker läuft.
- Eine Datei wird übergangen mit "zweck: ... höchstens 40": der Zweck ist zu lang, die Erklärung gehört in `beschreibung`.
- Docker-Teile hängen: Docker Desktop startet noch (bis zu vier Minuten) oder läuft nicht; das Stellwerk wartet darauf.
- Eine App meldet lauter Dienste im Heimnetz als nicht erreichbar, obwohl sie laufen: ihr Teil lief schon, als das
  Stellwerk neu startete, und hat dabei unter macOS die Freigabe "Lokales Netzwerk" verloren. Den Teil neu starten; mit
  `heimnetz = true` in seinem Eintrag macht das Stellwerk es nach jedem eigenen Neustart selbst.
- Nach einer Installation reagiert nichts: `launchctl print gui/$(id -u)/stellwerk` und `~/Stellwerk/protokolle/start.log`.
- Eine Webapp läuft doppelt: sie wurde von Hand neben dem Stellwerk gestartet; das Stellwerk übernimmt Teile, die schon
  auf ihrem Port lauschen, und hält beim Anhalten nur den lauschenden Prozess an.
