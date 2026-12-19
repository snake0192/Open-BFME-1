# BFME Modern 0.31 – Unified Edition (Windows-Anleitung)

Diese Ausgabe vereint die geprüften Verbesserungen aus **0.30-Codex** und
**0.30-Gemini** in einem einzigen Launcher mit rechtlich sauberer
**Delta-Distribution** (keine urheberrechtlich geschützten Original-EXE- oder
APT-Dateien im Download-Paket) und vollständig isoliertem Spielprofil.

## Schnellstart

1. ZIP-Archiv in einen eigenen Ordner entpacken (z. B. `C:\Spiele\BFME-Modern-0.31\`).
2. Doppelklick auf `Play-Modern031-Unified.vbs` (oder Rechtsklick auf
   `ModernLauncher.ps1` → *Mit PowerShell ausführen*).
3. Im Launcher den Ordner deiner vorhandenen, unveränderten **BFME 1.03**
   Originalinstallation auswählen (diese bleibt dauerhaft unverändert).
4. Optional im Tab **Performance & Verwaltung** → **Profil / Spielstände importieren**
   ein bestehendes Profil (z. B. `%APPDATA%\Meine Die Schlacht um Mittelerde-Dateien`,
   `BFME-Codex` oder eine andere Sicherung) wählen. Vorhandene Spielstände werden
   **niemals überschrieben**.
5. Schnellprofil wählen (*Original (Klassisch)*, *Modern Ausgewogen*, *Modern Hoch*,
   *Modern Ultra* oder *Große Schlachten*) und auf **Spielen (BFME Modern 0.31)** klicken.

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
    nicht mehr auf 2x), **Wasser-Trilinear/AF** und **0.31-Post-Device-Reset-Restore**
    (AF bleibt nach Alt+Tab und Auflösungswechsel erhalten).
  - Hochauflösender Bloom & Smoke-Glow (**512 px / 1024 px** statt 256 px).
  - **4x Volumenschatten-Puffer** (`16.384` Vertices / `32.768` Indizes, 256 KB VRAM)
    gegen Schattenabbrüche in großen Schlachten.
- **Anzeige (`066-modern-display`):**
  - 16:9, **21:9 Ultrawide** (`2560x1080`, `3440x1440`, `3840x1600`) und 4K (`3840x2160`).
  - **Rahmenloses Vollbild** (sofortiges Alt+Tab ohne D3D9-Device-Loss), Vollbild
    und Fenstermodus.
  - Hardware-**VSync** (`An` / `Aus` / `Standard`) ohne unnötige Fenster-Resets.
  - Optionales Überspringen der Startvideos.
- **Kamera & Steuerung (`067-player-camera` + `040-horplus` + native `ScrollFactor`):**
  - Erweitertes taktisches Zoom-Limit (`100%–175%`) mit proportionaler Sichtweite
    (`100%–250%`), **12-Gate-geschützt** (kein Eingriff in Skripte, Letterbox,
    Zwischensequenzen, Modals, Replays oder Multiplayer).
  - Native Scroll-Profile (`Ruhig 25`, `Normal 50`, `Schnell 75`) + optionale
    Live-Feinabstimmung.
  - Konfigurierbares **Hor+ Sichtfeld** (`Original 4:3` oder `90%–120%`) bei
    synchroner Maus-Auswahl.
  - Live-Tastaturkamera (opt-in): `[`/`]` Drehen, `,`/`.` Neigen,
    `Bild↑`/`Bild↓` Zoom, `Pos1` Reset.
- **Performance & Zeitsteuerung (`068-frame-pacer`):**
  - **Original-Zeitsteuerung (Standard):** 100 % unveränderter Retail-Takt (~30,25 Hz).
  - **CPU-schonend (Original-Takt 33 ms):** Identische Retail-Spiel- und
    Animationsgeschwindigkeit (~30,25 Hz), eliminiert den ~100-%-CPU-Busy-Wait
    via `timeBeginPeriod(1)` + `Sleep(1)`. Automatische Abschaltung im Multiplayer.
  - **Experimentell: 30,000 Hz QPC:** Exakte 30,000-Hz-Deadlines für 60-Hz-Monitore
    (~0,85 % langsamer als Retail-33-ms-Takt, im Multiplayer automatisch deaktiviert).
- **G-01 / G-02 / G-03 Lokale Asset-Diagnose:**
  - Ein Klick auf **G-01/02/03 Asset-Diagnose** im Tab *Performance & Verwaltung*
    erfasst die lokalen Archiv- und INI-Hinweise aus deiner legalen Installation
    als JSON-Bericht im Diagnoseordner.
