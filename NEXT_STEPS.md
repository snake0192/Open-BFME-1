# Next steps — BFME Modern 0.31 – Unified Edition

BFME Modern 0.31 – Unified Edition combines all qualified features from
`0.30-Codex` and `0.30-Gemini` into one legally clean BFMD1 delta package
(`bfme-modern031-unified`), one 4-tab Windows Launcher (`Play-Modern031-Unified.vbs`),
an isolated ANSI/Unicode profile (`%APPDATA%\BFME-Modern-031` via `069-unified-profile`),
non-overwriting savegame import, and five audited native engine features
(`065-modern-gfx`, `066-modern-display`, `067-player-camera`, `068-frame-pacer`,
`069-unified-profile`).

Next validation on real Windows hardware:
1. Run the bundled Windows test guide (`Launcher-031-Unified.md`) across delta
   install, profile/save import, Moria (Gandalf & Aragorn), camera/zoom/FOV,
   large skirmish battle, Save/Load, Alt+Tab + Device Reset, and Pacer modes.
2. Click **G-01/02/03 Asset-Diagnose** in the Launcher (*Performance & Verwaltung*)
   against the German 1.03 install to capture the missing Moria `map.ini`,
   Gandalf FX/ParticleSystem, and Aragorn `AnimationState`/W3D/Weapon metadata
   needed for asset-exact G-02 and G-03 fixes.
3. Native 60 FPS remains a long-term goal pending a source-owned display/presentation
   slice (see `RENDER_EVIDENCE.md`); original retail timing (~30.25 Hz) is the
   safe default, with qualified CPU-saving original-cadence pacing (`Mode 1`) and
   explicitly labeled experimental 30.000 Hz QPC pacing (`Mode 2`).
