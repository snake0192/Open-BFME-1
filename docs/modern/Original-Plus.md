# BFME Modern – Original Plus 1.0

## Deutsche DVD 1.03 – Einrichtung und Abnahme

1. Deutsche Anthologie installieren und mit dem offiziellen deutschen EA-Patch 1.03 aktualisieren. Bei bereits passendem Stand nichts neu installieren. DVD bereithalten. Unter Windows 11 kann der originale SafeDisc-Start scheitern. Die Einrichtung setzt keinen früheren Modern-Build voraus und ersetzt den Kopierschutz nicht.
2. ZIP-Prüfsumme prüfen, in einen eigenen beschreibbaren Ordner entpacken und Original-Plus.vbs öffnen. Alternativ ModernLauncher.ps1 mit Windows PowerShell 5.1 starten.
3. **DVD-Profil (ohne EXE-Patches)** aktiviert lassen. Den deutschen Spielordner auswählen. Im ersten Durchlauf 1920x1080 und Custom wählen. Im Reiter Installation auf Installieren klicken. Die sechs bekannten Dateien werden kontrolliert. Keine separate EXE auswählen. Erst nach Bestätigung werden die Anzeigeoptionen im gemeinsamen Originalprofil eingerichtet.
4. Spielen anklicken. Der Launcher ruft die unveränderte lotrbfme.exe aus dem Originalverzeichnis ohne zusätzliche Parameter auf. Ein gestarteter Prozess bestätigt keinen erfolgreichen Start der Engine. Bei fehlendem Hauptmenü den Originalstarter direkt aus demselben Verzeichnis prüfen. Falls er ebenfalls scheitert, keine Dateien ersetzen, keine alten Treiber aktivieren. Dann ist ein vom Rechteinhaber unterstützter Originalstart erforderlich.
5. Im deutschen Hauptmenü Kampagne und Gefecht prüfen. Auflösung, Scrollen, Schatten, Wasser und Beleuchtung vergleichen. Alt+Tab testen. Unter neuem Namen speichern, laden und beenden. Im Reiter Installation kann das DVD-Profil exportiert werden.
6. Bei Bedarf unter Spiel & Anzeige die DVD-Optionen wiederherstellen. Der Launcher bewahrt die erste Options.ini unter %LOCALAPPDATA%\Open-BFME-Modern\Launcher-Original-Plus-1.0\DVD-Original auf und archiviert sie beim Wiederherstellen. Der zuletzt aktive Stand bleibt als BAK im Profil. Bei ursprünglich fehlender Datei wird der Ausgangszustand ebenfalls wiederhergestellt. Spielstände bleiben im gemeinsamen DVD-Profil.

### Reichweite

Der DVD-Modus verwendet den registrierten UserDataLeafName unter AppData, bei fehlendem Eintrag den bekannten deutschen Profilnamen. Er schreibt ausschließlich reguläre Optionen für Auflösung, ScrollFactor und Grafikqualität. Bei Custom sind Texturqualität, Partikellimit, anisotrope Filterung als Ein/Aus, Schatten, Terrainlicht, weiche Wasserkanten, Hitze und dynamisches LOD einstellbar. Die tatsächliche Übernahme durch die DVD-Engine muss im Spiel geprüft werden. Keine Installation oder Änderung von Spieldateien.

Nur der separate bisherige native Modus bietet erzwungene Filterstufen, Hor+, erweiterte Kamera, randloses Fenster, VSync-Steuerung, Bloom-/Schattenpuffer, Pacing, Profilumleitung und F11-Menü. Für bereits vorhandene kompatible Installationen bleibt er erhalten. Bei einer Neuinstallation nur mit DVD ist er nicht verfügbar.

### Technische Grenze

Die bekannte deutsche Startdatei (204800 Bytes, AE1BDD0E…) lädt die geschützte game.dat (17945597 Bytes, 8BBE244A…). Sie sind keine der zwei 16433152 Byte großen Analyse- und Workshop-PE-Dateien. Der entpackte Analysebestand (1FBDC0CE…) ist keine offizielle DVD-Eingabe. Laut Workshop-Manifest enthält die andere EXE (C1A907C4…) bereits Änderungen am Kopierschutz. Deshalb gibt es keine Empfehlung zu deren Beschaffung oder Rekonstruktion aus dem geschützten Original. Die Deltas bleiben an die geprüfte Basis gebunden. Das passende apt/options.big allein genügt nicht, da der Menüknopf ohne 048-Hook keine passende Funktion hat. Die bisherige C++-Rekonstruktion liefert keine eigenständig spielbare Ersatzengine.

Die Erkennung prüft auch ini.big, apt/options.big, _patch103.big und _germanpatch103.big. Für die bekannte Installation sind keine weiteren Originaldateien zur Identifikation nötig. Bei Abweichungen Installationsdiagnose.ps1 verwenden. Keine Spielarchive übertragen.

## Bestehender nativer Modus

Bei bereits eingerichteter nativer Kopie DVD-Profil ausschalten. Für Updates aus dem neuen Paket den neuen Ordner als Update wählen. EXE und APT werden nur in der verwalteten Spielkopie aus der lokalen Basis erneuert. Reparatur und Rückfall benötigen die passenden Dateien. Profil unter %APPDATA%\BFME-Original-1. Import überschreibt keine Spielstände. Deinstallieren archiviert die verwaltete Kopie lokal. Nur scannen zeigt Altbestände ohne Löschung. Optionale Diagnoseauswertungen benötigen Python 3.

## Lizenz

Quellcode laut SOURCE-COMMIT.txt unter https://github.com/snake0192/Open-BFME-1 – Lizenz siehe LICENSE (GPLv3). Rechte am Spiel verbleiben bei den jeweiligen Rechteinhabern. Spiel, Workshop-EXE und EA-Patch sind nicht enthalten.
