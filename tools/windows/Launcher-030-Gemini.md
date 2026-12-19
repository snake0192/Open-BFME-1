# BFME Modern 0.30-Gemini — Windows-Installations- und Testanleitung

## 1. Isolierte Installation (unabhängig von 0.29-dev, 0.30-Codex und Original)

1. Entpacke das Windows-Paket `bfme-modern030-gemini` in einen eigenen Ordner
   (z. B. `C:\BFME-Modern-0.30-Gemini`).
2. Starte `Play-Modern030-Gemini.vbs`.
3. Wähle beim ersten Start deine geprüfte Original-1.03-Installation (oder eine
   geprüfte Testfassung). Der Launcher kopiert sie einmalig in einen eigenen,
   völlig isolierten Profilordner:
   `%LOCALAPPDATA%\Open-BFME-Modern\Launcher-0.30-Gemini`
4. Bestehende Installationen, `0.30-Codex`, `0.29-dev` und Spielstände bleiben
   unangetastet. Deine `Options.ini` wird vor jedem Spielstart gesichert und
   nach Spielende automatisch wiederhergestellt (Notfall-Knopf: „Optionen retten“).

## 2. Neue Funktionen in 0.30-Gemini (alle im Launcher direkt schaltbar)

- **Grafik & Anzeige**:
  - **16x Anisotrope Texturfilterung (alle 8 Texturstufen + Wasser-Trilinear)**:
    Behebt das originale 2x-AF-Limit und die Stufen-1..7-Drosselung der Engine.
  - **Hochauflösende Bloom-/Glow-Render-Targets (512 px / 1024 px)**:
    Ersetzt das grobe 256×256-Bloom-Target auf modernen Full-HD-/WQHD-/4K-Displays.
  - **4x Volumetrischer Schattenpuffer (16384 Vertices / 32768 Indizes)**:
    Verhindert Schattenaussetzer und reduziert Puffer-Flushes in großen Schlachten.
  - **Erweiterte Sichtweite (Clip-Distanz 1.0x – 2.5x)** & **Grafikprofile**
    (`Modern Hoch`, `Modern Ultra`, `Modern Ausgewogen`, `Große Schlachten`,
    `Original (Klassisch)`), inkl. voller Texturauflösung, weicher Wasserkanten,
    3D/2D-Schatten und Partikellimit (zusätzlich bleibt `F11` im Spiel erhalten).
  - **Rahmenloses Vollbild (Borderless Fullscreen)** & **Hardware-VSync**:
    Sofortiges Alt+Tab ohne D3D9-Device-Reset oder Auflösungsflackern.
- **Kamera & Spielkomfort**:
  - **Erweiterter taktischer Zoom (1.25x / 1.5x / 1.75x)** per Mausrad und Taste
    mit automatischer Far-Clip-Mitführung (kein schwarzes Abschneiden).
  - **Freie Spieler-Kamera in Kampagne & Gefecht** (`[`/`]` Drehen, `,`/`.` Neigen,
    `Bild↑/↓` Zoom, `Pos1` Reset), geschützt durch 12 binärgeprüfte Sicherheits-Gates
    (Cutscenes, Letterbox, Menüs, Texteingabe und Multiplayer bleiben unangetastet).
  - **Konfigurierbares Breitbild Hor+ & FOV (Aus / 95%–115%)** und
    **Scrollgeschwindigkeits-Tuning (0.85x–1.75x)**.
- **Performance & Bildrate**:
  - **Sub-Millisekunden QPC Präzisions-Frame-Pacer (30,000 Hz)**:
    Ersetzt die 100%-CPU-Busy-Wait-Schleife (`Sleep(0)`) durch `Sleep(1)` +
    exakten QPC-Restakkumulator bei 100 % unveränderter Spielgeschwindigkeit.

## 3. Gebündelte Windows-Testanleitung (Vergleichsszenen)

Prüfe in einem Durchgang mit Profil **Modern Hoch** (und anschließend kurzem
Vergleich gegen **Original (Klassisch)**):

1. **Launcher & Grafikprofile**:
   - Launcher öffnen, Auflösung prüfen (automatisch erkannt), Profil
     `Modern Hoch` → `Modern Ultra` → `Große Schlachten` → `Original (Klassisch)`
     umschalten und wieder auf `Modern Hoch` stellen. „Speichern“ und „Dateien prüfen“ testen.
2. **Moria mit Gandalf und Aragorn (deutsche Kampagne)**:
   - Spiel starten (Startvideos werden übersprungen; Kampagnenvideos bleiben erhalten).
   - Moria-Spielstand laden. Prüfen: schärfere Steinböden/Wände/Brücken (16x AF),
     feinerer Bloom/Glow um Gandalfs Stab (512 px / 1024 px statt 256 px),
     stabile 30-Hz-Laufruhe und unveränderte Spielgeschwindigkeit/Sprachausgabe.
   - Optional für G-02/G-03-Asset-Nachweis lokal `.\Start-ModernAssetDiagnosis.ps1` ausführen.
3. **Kamerabewegungen und Zoom**:
   - Mausrad maximal herauszoomen (1.5x / 1.75x): größere Übersicht, kein schwarzer
     Clipping-Rand am Horizont.
   - Tasten `[` `]` (Drehen), `,` `.` (Neigen), `Bild↑`/`Bild↓` (Zoom) und `Pos1` (Reset) testen.
   - Einheiten per Klick und Rahmenauswahl markieren → präzise Mausprojektion prüfen.
   - Pause-/Optionen-Menü öffnen (`Esc`) → Kameratasten dürfen dort nicht reagieren.
4. **Größere Gefechtsschlacht**:
   - Gefecht mit mehreren Armeen starten (oder Profil `Große Schlachten` testen).
   - Prüfen: vollständige 3D-Schatten ohne Aussetzer, flüssiges Frame-Pacing,
     spürbar niedrigere CPU-Last im Task-Manager gegenüber `Original-Limiter`.
   - Optional für G-01-Vergleich: im Launcher `Breitbild Hor+` auf `Aus (Original 4:3)`
     gegen `Hor+ 100%` vergleichen.
5. **Speichern und Laden**:
   - Spielstand speichern, beenden/neu laden → Spielstand und Kamera funktionieren sauber.
6. **Alt+Tab**:
   - Im Modus `Rahmenlos` mehrfach mit `Alt+Tab` zum Desktop und zurück wechseln:
     sofortiger Wechsel ohne Flackern, Absturz oder Grafikverlust; danach
     Kamerarand-Scrolling und Mausauswahl prüfen.
   - Spiel normal beenden → prüfen, dass die ursprüngliche `Options.ini` sauber
     wiederhergestellt wurde.
