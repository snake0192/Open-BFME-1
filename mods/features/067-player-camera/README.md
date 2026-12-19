# 067-player-camera: Safe Tactical Player Camera & FOV Tuning (BFME Modern 0.30-Gemini)

Hooks `InGameUI::update` at RVA `0x004413C5` (non-conflicting with `043-replaycam`
at `0x004410C0`) and `W3DView::setCameraTransform` at RVA `0x00742647`
(non-conflicting with `040-horplus` at `0x00742609` and `059-cadence-probe` at
`0x0074260E`).

Interactive zoom, clip, scroll and key handling checks Single-Player Campaign
and Skirmish modes, both input flags, letterbox, UI focus/modal state,
GlobalData camera restrictions and W3DView script state. Keyboard input
additionally requires a foreground, non-minimized game window. FOV runs in
the separate tactical transform hook. Campaign transitions and picking need
gameplay verification.

Launcher-controlled options:
- `BFME_MODERN_ZOOM_SCALE=100..175`: Extended tactical zoom ceiling (works for
  both mouse scroll wheel and keyboard zoom) with automatic far clip-plane
  scaling so distant terrain never clips to black.
- `BFME_MODERN_CLIP_MULT=100..250`: Explicit draw distance / far clip multiplier.
- `BFME_MODERN_FREECAM=1`: Live tactical camera keys (`[`/`]` rotate, `,`/`.`
  pitch tilt, `PgUp`/`PgDn` zoom, `Home` reset to default angle/pitch/zoom).
- `BFME_MODERN_SCROLL_MULT=75..175`: Camera scroll speed tuning.
- `BFME_MODERN_FOV_PCT=0|85..120`: Configurable Hor+ FOV scale (`0` restores
  original 4:3 framing; `85..120` scales the `CameraClass` view plane while
  keeping `W3DView::getPickRay` mouse selection pixel-accurate).
