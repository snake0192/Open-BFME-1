# Next steps — BFME Modern 0.30-Gemini

BFME Modern 0.30-Gemini delivers four new native C++ runtime features
(`065-modern-gfx`, `066-modern-display`, `067-player-camera`, `068-frame-pacer`)
and an isolated Windows Launcher (`Play-Modern030-Gemini.vbs`) with working
graphics, camera, display, and frame-pacing profiles.

Next validation on real Windows hardware:
1. Run the bundled Windows test guide (`Launcher-030-Gemini.md`) across Moria
   (Gandalf & Aragorn), camera/zoom, large skirmish battle, Save/Load, Alt+Tab,
   and Launcher profile switching.
2. Collect local `Start-ModernAssetDiagnosis.ps1` output from the German 1.03
   install to supply the missing Moria `map.ini`, Gandalf FX/ParticleSystem,
   and Aragorn `AnimationState`/W3D/Weapon metadata required for asset-exact
   G-02 and G-03 fixes.
3. Native 60 FPS remains intentionally paused pending a source-owned
   display/presentation slice (see `RENDER_EVIDENCE.md`); original-rate
   30.000 Hz precision pacing is active in 0.30-Gemini.
