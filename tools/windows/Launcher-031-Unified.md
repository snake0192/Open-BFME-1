# BFME Modern 0.31 – Unified Edition (Windows-Anleitung)

Diese Ausgabe kombiniert den Unified Launcher, die nativen Modernisierungen
und ein isoliertes Spielprofil. Das Paket enthält BFMD1-Deltas. Die EXE und das
APT-Archiv werden lokal aus den per SHA256 geprüften 1.03-Dateien rekonstruiert.

## Schnellstart

1. ZIP-Archiv in einen eigenen Ordner entpacken (z. B. `C:\Spiele\BFME-Modern-0.31\`).
2. Doppelklick auf `Play-Modern031-Unified.vbs` (oder Rechtsklick auf
   `ModernLauncher.ps1` → *Mit PowerShell ausführen*).
3. Als Quelle zuerst die bisherige vollständige Kopie
   `%LOCALAPPDATA%\Open-BFME-Modern\0.9-Graphics-C-ecd49029` wählen. Das Paket
   unterstützt die bekannten Modern-EXE-Prüfsummen für No-Hor+, Hor+ und
   Combined Gates sowie die Workshop-1.03-Basis. Das Archiv heißt im Spielordner
   `apt\options.big`. Fehlt es, lässt sich eine passende Datei aus einer
   anderen eigenen Modern-Kopie oder einem bereits entpackten alten
   Modern-Paket auswählen. Die Auswahl wird per SHA256 geprüft.
4. Optional im Tab **Performance & Verwaltung** → **Profil / Spielstände importieren**
   ein bestehendes Profil (z. B. `%APPDATA%\Meine Die Schlacht um Mittelerde-Dateien`,
   `BFME-Codex` oder eine andere Sicherung) wählen. Vorhandene Spielstände werden
   **niemals überschrieben**.
5. Schnellprofil wählen (*Original (Klassisch)*, *Modern Ausgewogen*, *Modern Hoch*,
   *Modern Ultra* oder *Große Schlachten*) und auf **Spielen (BFME Modern 0.31)** klicken.

Nach einem Rückfall auf die 1.03-Ausgangsdateien muss vor dem nächsten
Start das passende Unified-Paket erneut installiert werden. Bei einem
Update aus einem anderen Paketordner dessen Launcher verwenden.

Die deutsche 204.800-Byte-Startdatei ist eine andere Ausgangsdatei als
die Workshop-EXE. Auch `game.dat` ist keine der unterstützten Delta-Basen.
Ein vorhandener `Launcher-0.10\Spiel` wird nur bei übereinstimmenden
Prüfsummen akzeptiert. Ein `Rueckfall`-Ordner ist keine vollständige
Spielquelle. Falls alle alten Kopien abgelehnt werden, im Paketordner
`Installationsdiagnose.ps1` per Rechtsklick mit PowerShell ausführen.
Der Bericht im Temp-Ordner enthält Pfade, Dateigrößen, Prüfsummen und
Basis-Treffer. Er kann ohne Spieldateien weitergegeben werden.

Bei einer vorhandenen Unified-Installation im neuen Launcher **Update
installieren (Delta)** wählen und den neu entpackten Paketordner auswählen.
Das Spiel danach aus dem neuen Launcher starten. Für den Starttest bis ins
Hauptmenü gehen, einen importierten Spielstand laden und regulär beenden.
Bei erneutem Absturz den neuesten `Diagnose-*.json`-Bericht teilen.
Fehlgeschlagene Starts schreiben ihn auch ohne Cadence-Aufzeichnung.

## Isolierung & Koexistenz

- **Verwaltete Spielkopie:** `%LOCALAPPDATA%\Open-BFME-Modern\Launcher-0.31-Unified\Spiel\`
- **Unveränderte 1.03-Basis:** `%LOCALAPPDATA%\Open-BFME-Modern\Launcher-0.31-Unified\Basis\`
- **Isoliertes Spielprofil (ANSI & Unicode via `069-unified-profile`):**
  `%APPDATA%\BFME-Modern-031\` (`Options.ini`, `Save\`, `Replays\`, `Maps\`)
- Deine Originalinstallation, `0.30-Codex` (`BFME-Codex`) und `0.30-Gemini`
  bleiben vollständig unberührt. Die Windows-Registry wird nicht verändert.

## Enthaltenes Funktionspaket (Unified 0.31)

- **Grafik (Native Custom + `065-modern-gfx`):**
  - Nativer `Custom`-Pfad mit verifiziert korrigierter Texturqualität
    (`TextureReduction = 100` = volle Originaltexturen) und korrigierter
    Partikelskala (`MaxParticleCount = 31/50/66/100` ≈ 1000/1550/2000/3000).
  - Unabhängige Schalter für 3D-Volumenschatten, 2D-Schatten, Terrain-Beleuchtung,
    glatte Wasserkanten, Hitzeeffekte und dynamisches LOD.
  - Echte **4x / 8x / 16x anisotrope Filterung** (GPU-geklemmt) auf allen
    8 Texturstufen **inkl. 0.31-Terrain-Fix** (`setTerrainTextureFilters` kappt
    nicht mehr auf 2x) und Wiederanwendung der AF-Stufe auf dem erfolgreichen
    Reset-Pfad. Wasser verwendet die nativen Sampler-Einstellungen. Glatte
    Wasserkanten bleiben separat verfügbar.
  - Experimenteller hochauflösender Bloom & Smoke-Glow (**512 px / 1024 px** statt 256 px).
  - **Experimentelle 4x Volumenschatten-Puffer** (`16.384` Vertices / `32.768` Indizes, 256 KB VRAM)
    gegen Schattenabbrüche in großen Schlachten.
- **Anzeige (`066-modern-display`):**
  - 16:9, **21:9 Ultrawide** (`2560x1080`, `3440x1440`, `3840x1600`) und 4K (`3840x2160`).
  - **Rahmenloses Vollbild** (Alt+Tab im Fenstermodus), Vollbild
    und Fenstermodus.
  - Hardware-**VSync** (`An` / `Aus` / `Standard`) ohne unnötige Fenster-Resets.
  - Optionales Überspringen der Startvideos.
- **Kamera & Steuerung (`067-player-camera` + `040-horplus` + native `ScrollFactor`):**
  - Erweitertes taktisches Zoom-Limit (`100%–175%`) mit proportionaler Sichtweite
    (`100%–250%`), mit Filtern für Spielmodus, Letterbox, Skriptzustand und UI.
  - Native Scroll-Profile (`Ruhig 25`, `Normal 50`, `Schnell 75`) + optionale
    Live-Feinabstimmung.
  - Konfigurierbares **Hor+ Sichtfeld** (`Original 4:3` oder `90%–120%`) (Maus-Auswahl im Spiel prüfen).
  - Live-Tastaturkamera (opt-in): `[`/`]` Drehen, `,`/`.` Neigen,
    `Bild↑`/`Bild↓` Zoom, `Pos1` Reset.
- **Performance & Zeitsteuerung (`068-frame-pacer`):**
  - **Original-Zeitsteuerung (Standard):** 100 % unveränderter Retail-Takt (~30,25 Hz).
  - **CPU-schonend:** Verwendet die native Wartefrist und gibt CPU-Zeit mit
    `Sleep(1)` ab. Windows kann beim Schlafen überziehen. Der reale CPU-Effekt
    ist offen.
  - **Experimentell: QPC-Ziel 30,000 Hz:** Nur im qualifizierten unskalierten
    Timing-Fall. Das ist ein Zielwert. Netzwerk und eingefrorene Uhr umgehen
    beide zusätzlichen Wartepfade.
- **G-01 / G-02 / G-03 Lokale Asset-Diagnose:**
  - Ein Klick auf **G-01/02/03 Asset-Diagnose** im Tab *Performance & Verwaltung*
    erfasst die lokalen Archiv- und INI-Hinweise aus deiner legalen Installation
    als JSON-Bericht im Diagnoseordner.


## Gebündelter Windows-Spieltest

1. Paketprüfsummen prüfen, Launcher öffnen und aus der unveränderten 1.03-Quelle
   installieren oder die vorhandene Unified-Kopie aktualisieren. Einen Moria-
   Spielstand importieren und den Original-Zeitmodus wählen.
2. In Moria scrollen, drehen, zoomen, Einheiten am Bildrand auswählen und eine
   Skriptkamera beobachten. Gandalf und Aragorn im Kampf kurz anschauen.
   Speichern, laden und ins Gefecht wechseln.
3. In einer größeren Schlacht im Fenster oder randlos testen. Auf Schatten,
   Wasser, Terrain und Bloom achten. Alt+Tab durchführen. Falls ein
   Auflösungswechsel möglich ist, danach die Filterung erneut ansehen.
4. Bei Auffälligkeiten die genaue Szene, Auflösung und das verwendete Profil
   notieren. Bei Grafikfehlern optional die lokale Asset-Diagnose ausführen und
   nur den geprüften Bericht teilen. CPU-schonend und QPC sind optionale
   Vergleichsläufe. Original ist der Modus für die Erstabnahme.
