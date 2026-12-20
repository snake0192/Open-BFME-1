# BFME Modern – Original Plus 1.0

## Vor dem Entfernen alter Installationen

Die deutsche DVD allein reicht nicht. Zuerst eine eigene, rechtmäßig nutzbare **Workshop Vanilla 1.03** lotrbfme.exe (16.433.152 Bytes) lokal sichern. SHA256 mit PowerShell prüfen:

    Get-FileHash -LiteralPath 'D:\Eigene Basis\lotrbfme.exe' -Algorithm SHA256

Erwartet wird C1A907C44B84DF129C1F18DC7365EA25BA438F9B8F39A374B86ED852936FF0A9.
Die 204.800 Byte große deutsche Startdatei (AE1BDD0E…) und die 17.945.597 Byte große game.dat (8BBE244A…) haben ein anderes Format. Der EA-Patch erzeugt keine Workshop-EXE. Keine Datei umbenennen oder die DVD-Installation überschreiben. Ohne diese eigene Basis ist der Neuinstallationstest mit DVD blockiert. Alternativ wird ein vollständiges bereits spielbares Workshop-Vanilla-1.03-Spielverzeichnis mit passendem apt/options.big unterstützt. Alte Modern-Kopien sind für die Abnahme ausgeschlossen.

## Ein gemeinsamer Abnahmetest

1. Deutsche Anthologie in einem separaten, sauberen Windows-Testsystem installieren. Bestehende Installationen, Registrierung und Profile nicht entfernen. Für die dokumentierte DVD-Reihe vom Grundspiel (65536) direkt mit dem eigenen offiziellen deutschen EA-Update auf 1.03 (65539) aktualisieren. Bei bereits passendem Stand nicht erneut patchen. Andere Sprach- und Patchvarianten sind ungeprüft. Keine automatischen Downloads. Geprüft werden Startdatei, game.dat, ini.big, _patch103.big, _germanpatch103.big und apt/options.big (3FCE6075…).
2. ZIP-Prüfsumme mit dem bereitgestellten Wert vergleichen. In einen eigenen, beschreibbaren Ordner entpacken und behalten. Original-Plus.vbs doppelklicken oder ModernLauncher.ps1 mit Windows PowerShell 5.1 ausführen. Windows 10/11, DirectX-9-Laufzeit und Platz für eine Spielkopie erforderlich. Python 3 nur für optionale Auswertungen.
3. Erkannten Spielordner prüfen oder manuell auswählen. Unter Installation auf Installieren klicken. Bei deutscher Retail im zweiten Dialog die zuvor geprüfte Workshop-EXE auswählen. Sie wird ausschließlich in die separate Kopie übernommen. Alle Deltas werden offline verarbeitet.
4. Spielen mit Zeitsteuerung Original. Deutsches Hauptmenü, Kampagne und Gefecht prüfen. Grafikprofil wechseln, neu starten, Kamera bewegen, zoomen, Einheiten markieren und Alt+Tab testen. Keine experimentelle Zeitsteuerung für die Abnahme.
5. Unter neuem Namen speichern, laden und beenden. Im Reiter Installation Profil exportieren. Über Verwaltung importieren. Bestehende gleichnamige Spielstände werden übersprungen.
6. EXE + APT reparieren, unter Verwaltung Hashes prüfen und erneut starten. Reparatur erneuert die zwei modifizierten Dateien aus Basis, keine fehlenden Karten oder anderen Spielarchive. Beschädigte Basis erfordert eine Neuinstallation. Für Updates aus dem neuen Paket den neuen Ordner als Update wählen. Rückfall stellt das vorherige Dateipaar wieder her. Start nur mit passendem Paket.
7. Unter Installation nur scannen. Vorschau ohne Löschung. Minus eins bei Bytes bedeutet nicht lesbar. Nur eindeutig erkannte alte Startberichte sind einzeln nach Bestätigung mit Sicherung entfernbar. Sicherungen verbleiben lokal. Andere Funde behalten. Bei Fehlern Installationsdiagnose.ps1 oder den Startbericht lokal prüfen. Keine Spieldateien weitergeben.

## Verwaltung und Lizenzen

Spielkopie und Rückfall unter %LOCALAPPDATA%\Open-BFME-Modern\Launcher-Original-Plus-1.0, Profil unter %APPDATA%\BFME-Original-1. Deinstallieren verschiebt die verwaltete Kopie in Deinstalliert-… im gleichen Ordner. Das gibt keinen Speicher frei. Profil und Einstellungen bleiben erhalten. Zum Originalzustand das unveränderte Original über dessen eigenen Startweg öffnen. Der Launcher löst keine DVD-Kompatibilitätsprobleme des Originals auf Windows 11.

Quellcode laut SOURCE-COMMIT.txt unter https://github.com/snake0192/Open-BFME-1 – Lizenz siehe LICENSE (GPLv3). Rechte am Spiel verbleiben bei den jeweiligen Rechteinhabern. Spiel, Workshop-EXE und EA-Patch sind nicht enthalten. ZIP und eigene geprüfte Basis offline aufbewahren.
