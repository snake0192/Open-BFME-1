# Single-player FPS decoupling: engineering plan (2026-12-15)

Scope: BFME 1 Windows, retain original campaign behavior. No Android work. No FPS patch enabled by this document.

## Existing evidence

- mods/features/038-fpsrender/src/fpsrender.cpp and README.md: current 60 FPS experiment changes only GameEngine+0x08, at RVA 0x0006E910, and only when TheNetwork is non-null. Offline remains 38. Network pacing is what allows spare render iterations; without it the same six-phase cycle runs faster.
- The previous 037 experiment doubled phases from 6 to 12 and compensated the W3D clock, but the Heal special power still ran visibly fast. Do not revive it as a generic solution.
- game/GameEngine/Source/Common/GameEngineUpdate.cpp: calls two initial update subsystems, script debug frame update and client subsystem update before checking skipClientFrame. Then advances period, clamps client ratio, calls network/logic with the next phase. At phase > 6, tries phase 1; if advanceFrame is false restores saved period and ratio. Debug finishFrame occurs on both paths. Render-only work has not yet been isolated.
- game/GameEngine/Source/Common/GameEngine_execute.cpp: update() precedes frame limiter. Script fast mode, tactical time multiplier, fastMode and saved-client-frame handling can disable limiting; network time scaling modifies the budget. A new offline timing path must preserve pause, scripted time and fast-forward semantics, not just replace m_maxFPS.
- mods/features/036-fpsprobe/src/fpsprobe.cpp: Present hook RVA 0x00909039, QPC and counter measurements, logic frame f, client frame cf, phase, animation clock, CRC, work/idle/limited. Timing-only mode excludes pixel readback, not the existing CRC calculation. Pixel hash changes alone are not smooth-motion evidence.

## Candidate design and gates

1. Establish the observed retail wall-clock phase cadence (do not assume that nominal limit 38 means exactly 38 updates/s, or that retail is exactly 30 Hz). Capture identical, unmodified offline skirmish sessions with timing-only probe and no streaming. Record resolution, settings, map, save and input procedure. Keep reference simulation/animation speeds.
2. Locate and verify the actual implementations of the client-subsystem and network/logic vtable calls and all render entry points, in particular the simulation phase gate and client-frame/animation clock increments. Determine which client work has side effects. No guessing at offsets or forcing a fake network singleton.
3. Isolate a presentation-only iteration that does not increment simulation phase, client gameplay timers or script clocks. Keep the existing six-phase cadence and authoritative input ordering. Render interpolation must use actual adjacent snapshots without feeding interpolated state back into game logic. Preserve the retail path when inactive or unverified.
4. Only then make an opt-in 60 FPS offline experiment in a separate branch. Compare both builds at identical scenario and measured wall-clock rates: f and cf slopes, phase sequence, animation clock slope, pause/resume, scripted camera, building/training duration, Heal/particle lifetime, unit movement and save/load. Test both campaigns and skirmish. Check CRC only where deterministic comparable states are established; burst sampling cannot prove equality of every logic frame.
5. Reject candidates with faster/slower game time, lost input, altered scripted behavior, desync, or merely duplicate frames advertised as smoother simulation. Inspect motion visually in addition to numeric metrics. 120 FPS follows only after 60 passes. Multicore changes are a separate project.

## Next implementation task

Find the verified bodies behind GameEngine vtable slots 31 and 32 and trace their calls through GameClient, GameLogic, W3DDisplay and animation clock updates. Identify the minimum safe render-only split or explicitly document why the current hybrid architecture cannot provide it. Do not touch the existing stable distribution or reconstruction ledger. The existing camera observer is a separate pending user test.

No new game binary or verified FPS improvement is claimed here.
