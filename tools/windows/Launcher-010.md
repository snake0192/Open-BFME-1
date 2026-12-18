# BFME Modern 0.29-dev unter Windows

Entpacke das GitHub-Testpaket in einen eigenen Ordner und öffne
`Play-Modern010.vbs`. Der Launcher verwendet Windows PowerShell und WinForms.

Wähle beim ersten Start eine geprüfte Testfassung. Der Launcher übernimmt
sie einmal in seinen verwalteten Spielordner unter
`%LOCALAPPDATA%\Open-BFME-Modern\Launcher-0.10`. Spätere Starts verwenden
diese Kopie. Für ein Update wähle den Ordner eines entpackten GitHub-Pakets
aus einer vertrauenswürdigen Quelle. Die SHA-256-Datei prüft den Inhalt
dieses Pakets. Die Herkunft ergibt sich aus dem Download.

Die Auflösung und Qualität werden vor dem Start in Options.ini eingetragen.
Der Launcher sichert die Datei und stellt sie nach Spielende wieder her.
Nach einem Launcher-Abbruch kann „Optionen retten“ die Sicherung
zurückspielen. BFME verwendet die Spielstände des aktiven Windows-Kontos.
Für isolierte Tests verwende ein separates Windows-Konto mit kopierten
Spielständen. 60 FPS bleibt gesperrt.

Der Diagnosemodus verwendet Python 3 über py.exe oder python.exe. Er speichert die
beobachteten Update-, Client- und Logikraten sowie p50, p95, p99 und Maximum
der Update-Dauer. Für eine Basisrate sind mindestens zehn Sekunden in
einem geeigneten zusammenhängenden Abschnitt nötig. Der Launcher behält bis
zu fünf Berichte mit ihren Rohprotokollen. Teile für die Baseline das JSON
und die zugehörige JSONL-Datei zusammen mit Auflösung, Anzeigemodus und
Testszenario. Für getrennt aufgenommene Frame-Messdaten unterstützt
`cadence_analyze.py LOG --paired-frames FRAMES.json` die gemeinsame Auswertung.
Der Bericht weist Update-Zeit, abgeleitete Raten und fehlende Messwerte aus.
Die Bereinigung fragt vor dem Entfernen der Rückfallsicherung nach.
Ältere Testkopien außerhalb des verwalteten Ordners bleiben zur manuellen
Prüfung erhalten, da deren Eigentümerschaft und Spielstandinhalt offen sind.

0.20-dev erfasst im Diagnosemodus zusätzlich den vollständigen nativen
`End_Scene`-Aufruf desselben Update-Threads. Der Aufruf kann Present,
Fehlerbehandlung und Cleanup enthalten. Die Messung liefert weder
GPU-Zeit noch eine Bestätigung, dass ein Frame angezeigt wurde.

Für einen Diagnoselauf muss die verwaltete EXE zum geöffneten Paket
passen. Falls der Launcher ein Update meldet, wähle unter „Update
installieren“ den entpackten Ordner dieses Pakets. Der Bericht hält
den EXE-Hash, die Payload-Version und die Zähler pro Verarbeitungsstufe
fest. Das Rohprotokoll und der Bericht gehören zusammen.

„Startvideos überspringen“ ist standardmäßig aktiv und lässt sich
für einen Vergleich ausschalten. Nach einem Update beide Starts
prüfen und anschließend eine Kampagnen-Zwischensequenz abspielen.
Die Option setzt beim Start eine Prozessvariable. Der native Pfad
der Startfilme wertet sie aus.

Für eine externe Messung zuerst das Spiel starten, dann eine eigene,
bereits heruntergeladene PresentMon-EXE angeben:

```powershell
.\Capture-ModernPresent.ps1 -PresentMon C:\Tools\PresentMon.exe -Diagnose An -Seconds 120
```

Für den zweiten Lauf dieselbe Szene und dieselben Einstellungen wählen
und `-Diagnose Aus` angeben. Bei mehreren Spielprozessen `-GamePid`
angeben. CSV und JSON bleiben unter „Diagnosen“ erhalten. Der Bericht
enthält PID, EXE-Hash, QPC-Frequenz und Zeitfenster. CPU-, GPU- und
Anzeigemetriken ohne Spalte oder gültige Werte erscheinen als unbekannt.
Present ist im nativen Bericht ein Teil von End_Scene. Beide Zeiten
dürfen nicht addiert werden.

0.20-dev erfasst zusätzlich die native Limiter-Schleife nach einem
Engine-Update. `limiter_wait_span` misst verstrichene Zeit im
`Sleep(0)`-/Uhr-Abfrage-Abschnitt. Die Zahl ist keine reingesparte
CPU-Zeit. Durchläufe ohne Eintritt in die Warteschleife erzeugen
keinen solchen Messwert. Die FPS-Auswahl bleibt gesperrt.

## 0.26-dev testen

1. Aktualisiere die isolierte Installation. Starte die deutsche Kampagne
   normal und lade den Moria-Spielstand. Aktiviere die Diagnose.
2. Erfasse Kamera, Kampf, eine stärker belastete Szene, Alt+Tab sowie
   Speichern und Laden. Ein Kartenwechsel ist für die Untersuchung der
   Ressourcenlebensdauer hilfreich. Sichere Launcher-JSON und JSONL.
3. Erfasse optional parallel eine PresentMon-CSV wie oben beschrieben.
   Behalte deren Begleit-JSON. Die beiden Zeitquellen lassen sich lokal
   vergleichen, während Dateien aus anderen Läufen abgewiesen werden:

```powershell
py -3 .\correlate_capture.py NATIV.jsonl LAUNCHER.json PRESENTMON.csv PRESENTMON.json > Vergleich.json
.\Start-ModernAssetDiagnosis.ps1
```

Der Asset-Helfer durchsucht die verwaltete Kopie. Alternativ gib
`-Installation 'D:\BFME'` an. Das Ergebnis ist ein lokaler JSON-Bericht
mit Quellen, möglichen INI-/W3D-Treffern und offenen Zuordnungen.
Der Helfer ändert und überträgt keine Spieldateien.

Draw bezeichnet das innere Display-Rendering, einschließlich möglicher
Kindmessungen. Cleanup reicht bis zum normalen Epilogeneintritt. Recovery
wird als Anforderung gezählt. Alle überlappenden Zeiten getrennt lesen.
Die Kamera-Stichprobe kopiert Matrix- und Viewportwerte für die Diagnose.

Der Präsentationskamera-Kandidat wird in CI mit einer simulierten
Renderer-Anbindung getestet. Im Windows-Paket bleibt das zusätzliche
Rendering deaktiviert. Für die gebündelte Laufzeitprüfung genügen
Moria mit Kamera und Kampf, eine belastete Passage, Alt+Tab,
Speichern/Laden und ein Kartenwechsel. Der Asset-Bericht kann im
selben Durchgang erstellt werden.

0.26-dev enthält weiterhin den ursprünglichen Renderpfad. Die separat
getesteten Kamera- und Bildwiederholungs-Kandidaten sind nicht mit der
Spielschleife verbunden und erscheinen nicht als FPS-Modus im Launcher.
Der erfolgreiche 0.21-Diagnoselauf muss dafür nicht wiederholt werden.

## D3D9-Treiber separat prüfen

`Test-D3D9Replay.exe` aus dem Paket in einem normalen Windows-Terminal
starten. Das Programm öffnet ein kurzes eigenes D3D9-Fenster und greift
weder auf BFME noch auf Spielstände zu. Erwartet werden drei `case`-Zeilen
mit `overwrite=1`, genau ein erfolgreicher Zusatz-Present in Fall 2,
`Reset HRESULT: 0x00000000` und `Replay probe: PASS`. Fall 3 injiziert
einen Fehler nach der tatsächlichen Bildkopie. Der Test weist Verhalten
für sein eigenes Fenster und seine Vollbildflächen-Clears nach. Er
aktiviert keinen Spielmodus und erfasst keine BFME-Bildrate.

## Einmaligen nativen BFME-Capture prüfen

In PowerShell im entpackten Paketordner starten:

```powershell
$env:BFME_D3D9_CAPTURE_PROBE = '1'
Start-Process .\Play-Modern010.vbs
Remove-Item Env:\BFME_D3D9_CAPTURE_PROBE
```

Im Launcher Fenstermodus bis 2560 × 1440 und Diagnose wählen. Kurz spielen
und normal beenden, damit ein Diagnoseblock geschrieben wird. Der
JSON-Bericht soll unter `native_replay_capture.status`
`copied_and_released` enthalten. Dieser Versuch kopiert das Bild genau
einmal in eine private Fläche und gibt sie vor dem normalen Present
frei. Es gibt keine zusätzliche Ausgabe ins Spielfenster.

## 0.27-dev nativer Loop

Der neue Draw-Einstieg ist im Paket installiert und standardmäßig
unerreichbar. Der Launcher startet den bisherigen Spielmodus. Für
einen Paketcheck die isolierte Kopie einmal bis Moria starten, kurz
spielen und normal beenden. Der 0.26-Capture-Test ist für diesen
Entwicklungszweig nicht erforderlich.

## 0.28-dev Paketcheck

Die neue Draw-Isolation ist im Spiel inaktiv. Die isolierte Kopie im
Originalmodus starten, kurz in Moria scrollen und einen Spielstand in
der Testkopie speichern und laden. Ein 60-FPS-Spieltest ist mit diesem
Paket nicht vorgesehen. Der ältere 0.26-Capture-Test ist für den nativen
Loop nicht erforderlich.

## 0.29-dev

Der Launcher bietet den Originalmodus. Der kompilierte Overlay-
Versuch ist im Spiel inaktiv. Ein wiederholter Baseline-Test ist
für diesen Stand nicht erforderlich.
