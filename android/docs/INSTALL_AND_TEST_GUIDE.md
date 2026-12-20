# BFME Modern Android – ARM64-Testbuild

## Vorbereitung

1. Das GitHub-Actions-Artefakt BFME-Modern-Android-test-arm64 entpacken. Im Ordner mit `sha256sum -c BFME-Modern-Android-test-arm64.apk.sha256` prüfen. ARM64-Gerät ab Android 8 verwenden. APK installieren. Der CI-Debugschlüssel kann wechseln. Vor einer Deinstallation Daten sichern.
2. Unter Start **Winlator laden und SHA-256 prüfen** wählen. Erwartet werden 157728899 Bytes und `5593adf02d807874fed7a734bdc90b9bbbdd85aae1f4403c38369f17799630dc`. Nur bei erfolgreicher Prüfung die Android-Installation erlauben. Die Berechtigung für unbekannte Apps danach entziehen. Vorhandene Winlator-Installationen erst sichern. Das externe Paket erhält eigenen Speicherzugriff. Nur vertrauenswürdige lokale Dateien öffnen.
3. Winlator öffnen, Einrichtung abschließen, eigenen Container für BFME anlegen. D muss auf Download zeigen. Mit 1280 × 720, WineD3D und ALSA beginnen. Den Container einmal bis zum Desktop starten und regulär schließen. C:\\windows\\system32 und syswow64 sowie %APPDATA% prüfen. Keine DLLs manuell überschreiben.

## Windows-Test ohne Spiel

1. Im BFME-Testbuild den Win32-Test in einen neuen, leeren Ordner unter Download im internen Speicher exportieren. Keine Cloud- oder SD-Karten-Ordner wählen.
2. **Letzten Export in Winlator öffnen** mit der tatsächlichen vorhandenen Container-ID verwenden. Bei unbekannter ID den Container direkt in Winlator öffnen und über D zum Ordner navigieren.
3. smoke.exe öffnen. Innerhalb von 15 Sekunden auf das blaue Feld klicken. Es muss grün werden. Zu Beginn sollte ein kurzer 400-Hz-Ton hörbar sein. Mit Touch, Maus und Controller-Mausprofil wiederholen. Bei Stille PulseAudio ausprobieren. Bei Vulkan-Unterstützung mit passendem GPU-Treiber und DXVK 2.4.1 wiederholen und D3D9-Log oder HUD sichern. Bei schwarzem Bild auf WineD3D zurückgehen.

## Lokale Installation und Spieltest

1. Vollständige eigene deutsche Installation einschließlich Spracharchiven, Videos, DLLs und Unterordnern lokal kopieren. Für Quelle, interne Kopie und Export genügend Platz vorsehen. Keine Originaldateien hochladen. Für Unified 0.31 entweder eine fertig eingerichtete eigene Spielkopie verwenden oder im Spielordner einen Unterordner Unified031 mit vertrauenswürdiger Payload.json und zugehörigen Delta-Dateien anlegen. Das Manifest selbst ist nicht signiert. Die deutsche 204800-Byte-Startdatei und game.dat sind keine Ersatzbasis für eine Workshop-EXE.
2. Über Daten den Spielordner oder dessen ZIP importieren. Die App prüft x86-PE, apt/options.big, INI.big, Textures.big und Länge sowie bis zu 16 Indexeinträge je BIG. Bei Unified031 werden Basis, Patch und beide Zielhashes geprüft. Ohne Payload findet kein Patchen statt. Der Sprachdateiname ist ein Hinweis. Vollständigkeit, DLL-Auflösung und Sprachausgabe sind im Spiel zu bestätigen.
3. Grafikprofil wählen. In einen weiteren leeren Download-Unterordner exportieren. Den Export wie beim Test öffnen und BFME-Start.exe ausführen. Der Starter verwendet das Spielverzeichnis als Arbeitsordner, erstellt %APPDATA%\\BFME-Modern-031 mit Save, Maps und Replays und kopiert BFME-Options.ini nur bei fehlender Options.ini. Danach startet er lotrbfme.exe. Die Profilumleitung erfordert die passend gepatchte EXE. Vor Profiländerungen sichern. Exporte enthalten private Spieldaten und dürfen nicht geteilt werden.
4. Hauptmenü, deutsche Stimmen und Musik, Kampagne und Gefecht, Auswahlrahmen, Rechtsklick, Zoom und Kamerabewegung testen. Spielstand erstellen, regulär beenden, neu starten und laden. Save im Container kontrollieren und sichern. Mit identischem Spielstand und PC-Referenz Bauzeiten und Bewegung über 60 Sekunden vergleichen. Das Profil setzt 30 FPS. Die Simulationsgeschwindigkeit ist noch ungemessen.
5. Für die Abnahme Gerät, Android-Version, GPU/Treiber, Container, Grafik- und Audio-Backend, Startzeit, Fehlermeldungen, Bild und Ton dokumentieren. Bei fehlenden DLLs Wine-Log prüfen. Keine fremden DLL-Downloads verwenden. Die App synchronisiert Spielstände nicht zurück.
