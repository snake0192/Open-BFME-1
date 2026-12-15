# Mass battle performance research

Source inspection on alex/offline-fps-research, 2026-12-15. No runtime optimization or measured bottleneck claimed.

## Particles
- game/GameEngineDevice/Source/W3DDevice/GameClient/W3DParticleSys.cpp: source loops over systems and linked particles, bounds-culls, populates position/size/color/angle buffers, uses texture/shader batches, renders streaks or point groups, updates on-screen count and snow/smudge handling. Full source match status not established here.
- W3DParticleSystemManagerGetOnScreenParticleCount.cpp: source evidence retail RVA 0x006FA6D0 (7 bytes), vtable VA 0x011203C0 through ILT VA 0x0041A708, inherited counter +0x90. Verify against the exact baseline executable and singleton identity before any new sampling hook.
- W3DDisplayRva006EB500.cpp separately calls ParticleSystemManager::update before rendering. Do not equate render count with simulation work or change particle lifetime.

## Shadows
- Shadow/W3DProjectedShadowRenderShadows.cpp: traverses simple decals, shadow lists, paired projections; visibility and frustum tests, texture/type grouping and buffer flushes. Existing culling and batching mean naive additional culling may be redundant.
- Shadow/BfmeVolumetricShadowBufferOwnerRender.cpp: per-entry update/fill, alpha check, shared vertex/index lock lifecycle, 30000 capacity check. Do not increase capacities or parallelize buffer writes without auditing allocations and ownership.
- Potential distance-based shadow quality is visual-only in intent but must preserve decals, indicators and scripted visibility.

## Animation
- Drawable/Draw/Rva0076C080AdvanceAnimation.cpp: uses elapsed clock and three tracks, distance fade, transition state, opacity and callbacks. Not a pure pose evaluator. Do not skip entire routine or parallelize callbacks.
- Same file's construction animation at RVA 0x0076BF20 depends on engine phase and interpolation ratio. Keep construction progress intact.
- game/Libraries/Source/WWVegas/WW3D2/Animatable3DObjClass_Single_Anim_Progress.cpp: source evidence RVA 0x00982870, writes frame, last sync time from VA 0x0133F420, and flag +0xf8.
- Candidate: cache/interpolate render pose only after identifying pure calculation and event boundaries; no altered gameplay clock.

## First benchmark (no new binary required)
Use existing 0.6-dev timing-only build, AA off (probe limitation), native Windows not streaming, same resolution, save/map, camera position, zoom, hardware and settings. Existing advanced graphics F11 exposes 3D Shadows, 2D Shadows, Particle Cap, Show Animations, Dynamic LOD, Heat Effects, etc. Preserve settings and restore after benchmark. Compare full quality baseline with exactly one changed setting per run: 3D shadows, 2D shadows, particle cap, animations (diagnostic only). Use 60-90 seconds of settled play in a repeatable scene, separate log per run, repeat at least three times. Prefer loaded save and fixed camera; record user input and any scenario divergence. No absolute bottleneck ranking until real data. A setting that hides effects is not itself a quality-preserving optimization.

Record pre-Present cadence, sampled frame intervals, simulation/client/animation slopes, work and idle. Timing-only probe still has CRC and surface metadata overhead; burst sampling misses unsampled stalls. CPU/GPU attribution requires further profiling. Later compare identical calm scene and dense battle scene. Helms Klamm is a target, not a validated benchmark yet.

Next: validate particle counter and renderer call sites in exact PE; design low-overhead per-subsystem timings (aggregate rather than per-unit file writes), independently test aggregation and clock handling before adding hooks. Keep stable distribution unchanged.
