"""Das ganze Haus: was auf allen Geräten läuft, nach Bereichen und Apps geordnet, mit Abhängigkeiten.

    konfig.py     haus.toml: Geräte, Bereiche und welche Dienste zu welcher App gehören
    sonde.py      läuft auf dem Gerät (per SSH, nur lesend) und meldet Container, Dienste und Zeitpläne als JSON
    erheben.py    fragt die Geräte im Takt und hält die letzte Antwort
    ordnen.py     macht aus den Antworten den Stand für die Oberfläche (reine Funktionen)
    steuern.py    Stand und Schalten je App oder Teil, eigene Webapps über den Verwalter
    schalten.py   baut die Befehle zum Starten, Anhalten und Neustarten je Art
"""
