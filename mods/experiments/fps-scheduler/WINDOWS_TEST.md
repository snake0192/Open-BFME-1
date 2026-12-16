# BFME Modern 0.9-dev unter Windows prüfen

Dieser Test prüft die inaktiven Änderungen am Renderer und am Zeitgeber.
Die Bildrate soll sich dabei nicht erhöhen. Der Test erfolgt offline.

## Paket und Prüfsummen

Verwende nur das Artefakt `bfme-combined-gates-0.9-dev` aus
[Durchlauf 49807716216](https://github.com/snake0192/Open-BFME-1/actions/runs/49807716216).
Prüfe vor dem Entpacken die ZIP-Datei mit PowerShell im Downloadordner.

```powershell
Get-FileHash -Algorithm SHA256 .\bfme-combined-gates-0.9-dev.zip
```

Erwarteter SHA-256-Wert des ZIP-Archivs ist `00f7ea9c1aa4327bc8cc3681fe225cb53e9d4823ce3d6b76970b4ff996637a75`.

Entpacke das Archiv in einen leeren Ordner. Öffne dort PowerShell und
prüfe den Quellstand und beide Nutzdateien.

```powershell
$ErrorActionPreference = 'Stop'
if ((Get-Content .\SOURCE-COMMIT.txt -Raw).Trim() -ne '356b951862f595f5e38ec4f23edad0847ca3b49d') { throw 'Falscher Quellstand' }
$m = Get-Content .\manifest.json -Raw | ConvertFrom-Json
if ($m.control_sha256 -ne '63802916ef40530ce79fa6450491a0063d933c2d30afac9385d62e68dc81c803') { throw 'Abweichender Kontrollstand' }
if ((Get-FileHash .\lotrbfme.exe -Algorithm SHA256).Hash -ne $m.experiment_sha256) { throw 'EXE stimmt nicht' }
if ((Get-FileHash .\apt\options.big -Algorithm SHA256).Hash -ne 'f4188c7361ca63ad9e4c1e284266fbd3a2f81e5422ab6380e2be2326c8a8a1b5') { throw 'Optionsdatei stimmt nicht' }
$m.experiment_sha256
```

Bei jeder Abweichung abbrechen. Die Prüfschritte laufen auf dem Windows-PC.

## Ein Testlauf

1. Spiel beenden. Den Profilordner `%APPDATA%\Meine Die Schlacht um Mittelerde-Dateien` einschließlich Spielständen und Einstellungen sichern. Eine separate vollständige Kopie des funktionierenden deutschen 1.03-Testordners anlegen. Originalinstallation und bisherige Testfassung unverändert lassen.
2. Ausschließlich in der neuen Kopie `lotrbfme.exe` und `apt\options.big` durch die geprüften Dateien ersetzen. Die EXE aus dieser Kopie starten. Der vorhandene Start-Modern.ps1 prüft die ältere stabile EXE und bleibt unverändert.
3. Im Hauptmenü Sprache, Auflösung und Maus prüfen. Eine deutsche Kampagnenmission laden, Kamerafahrt und Dialog abwarten. Bewegung und Spieltempo mit der bisherigen Fassung vergleichen.
4. Im Gefecht über Nebel und verdorbenes Gelände scrollen, zoomen, Einheiten mit Partikeleffekten beobachten, pausieren und fortsetzen. Auf Flackern, doppelte Effekte, Hänger und ungewöhnliches Tempo achten.
5. Unter neuem Namen speichern, ins Menü zurückkehren, neu laden. Einmal mit Alt+Tab wechseln und zurückkehren. Spiel normal schließen.
6. Bei Fehlern den ersten fehlerhaften Schritt, Karte, Auflösung, Meldung und gegebenenfalls Screenshot festhalten. Bei Erfolg genügen EXE-Prüfsumme und Ergebnis je Abschnitt.

Zum Zurücksetzen die Testkopie schließen und wieder die bisherige Fassung verwenden. Bei veränderten Einstellungen oder Spielständen die betroffenen Dateien aus der Profilsicherung wiederherstellen. Keine neuen Spielstände über vorhandene schreiben.
