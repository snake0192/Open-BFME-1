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


## Call-chain evidence, follow-up 2026-12-15

The previously missing virtual calls are implemented together in
`game/GameEngine/Source/Common/GameEngineFramePacing.cpp`.

- `_bfme_updateNetworkAndLogic(phase)`: at phase 1 reads pause and network readiness; if ready calls GameLogic::update(phase), otherwise clears the client advance flag at +0xc4. Other phases still reach GameLogic::update. Therefore merely delaying phase 1 does not establish a safe independent presentation path.
- `_bfme_updateClientSubsystems()`: deletes load screen, increments GameClient frame when advanceFrame is set, updates WindowManager, may skip a network client frame, constructs desync checker, updates Radar and GameClient, propagates MessageStream, updates timed operations, input locks and mouse visibility, updates audio and auxiliary subsystem, and optionally network liteupdate. It is not a render-only function. Do not call it more frequently for extra images.
- `game/GameEngine/Source/GameClient/GameClientFrameAccessors.cpp` confirms the client frame at +0x0c. The full GameClient::update body in GameClient.cpp is explicitly present-unmatched; use its FRAME_TICK creation as a lead rather than verified ABI/behavior. W3DGameClient.cpp calls the base implementation in its source.
- `game/GameEngineDevice/Source/W3DDevice/GameClient/W3DDisplayDraw.cpp`: reconstructed retail RVA 0x006F3FC0 (1184 bytes), primary W3DDisplay vtable VA 0x0111EDD0 slot 7, ILT RVA 0x000093EF. Computes client-frame delta, updates terrain tracks, advances Rva012F8064 by frameLength*delta, calls WW3D::Sync; special fast/frozen behavior, screenshot loop, timing and cleanup. An extra draw at unchanged client frame may leave animation time unchanged, but is NOT proven side-effect-free.
- `game/GameEngineDevice/Source/W3DDevice/GameClient/W3DDisplayRva006EB500.cpp`: deeper render function updates views and Rva00755C80 when logic renderFlag permits, calls ParticleSystemManager::update, renders shroud, updates terrain taint, enters WW3D::Begin_Render, draws views and UI, handles video overlays, letterbox, transitions, debug overlay and calls WW3D::End_Render(true). It checks script freeze and pause on return. Do not use this as a second render entry without auditing stateful calls and render lock. A second Present alone would duplicate images, not interpolate moving objects.

## Revised next experiment

Choose a separate opt-in measurement branch based on the known working HorPlus build. Use existing 036-fpsprobe-timing to establish offline baseline rather than changing frame limit. The current camera observer remains separate until Windows smoke tests are available. Next trace the call sites and per-frame mutations of W3DDisplay::updateViews/drawViews, particle update and render-lock lifecycle, then locate the actual GameClient::update implementation and exact caller of W3DDisplay::draw. Record addresses and evidence from the retail binary before selecting any detour. A scheduler or interpolation model may be unit tested independently but does not prove render safety. Reject direct repeat of either full draw function until these effects are accounted for.

No runtime patch, frame rate gain or independent binary verification is claimed by this source inspection. Existing 038 stays network-only. No modifications to game/, targets/game/reverse, stable builds or the camera observer.

## Separate Windows launcher result

Display assistant commit 2ca93592858ec16b06c14efe8749b19c34048bff passed Actions run 49504487286. Ledger and Windows PowerShell 5.1 parser/self-tests passed; actual read-only enumeration on Windows runner reported DISPLAY1 1024x768 primary. Artifact 16860789724. Multi-monitor enumeration on the user's actual system, shared-profile integration and in-game resolution still require practical testing.
