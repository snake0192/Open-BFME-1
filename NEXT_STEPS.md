# Next steps — BFME Modern 0.28-dev

The 0.28 package has a dormant native Draw route with clock and
frozen-loop isolation. The 0.26 Capture and standalone replay tests
are outside this architecture.

* A first active candidate must identify a campaign-safe boundary for
  UI/APT, shroud/Taint, and scene/particle state. Pick a narrow
  source-level split if it gives stronger ownership guarantees than
  separate binary gates at the remaining shared callsites.
* Qualify higher-rate outer-loop services before connecting a deadline
  scheduler. Preserve the native limiter inputs, six phases, client
  counter and phase-1 retry semantics. A marker writer must fall back
  before entering unqualified or stale contexts.
* For smooth camera motion, prove restoration of projection and
  culling state and leave scripted waypoint progression on its normal
  clock. The nine known ratio sites include animation consumers, so a
  global ratio write requires additional qualification.

For the current package, a short ordinary Moria launch, camera motion
and save/load can check compatibility. The launcher exposes the original
mode. There is no experimental 60-FPS test in this build.
