# Next steps — BFME Modern 0.27-dev

Read AGENTS.md and PROGRESS.md, fetch alex/limiter-bridge and inspect CI.
Keep the replay, CameraClass clone and wait-loop experiments as references.
The pending 0.26 capture session is independent of the native loop.

1. Qualify the normal display draw under the 063 frozen dispatch, including
   the fast-forward clock writer, UI/effect state, terrain visibility and
   render queues. The 060 and 062 marker covers selected calls only.
2. Bound the first gameplay scope. Preserve the retail 6-to-1 retry path,
   client advance byte, original network timing and phase/divisor writes.
   Use native pacing plus absolute presentation deadlines with remainder
   and drop only presentation opportunities. Prove the outer-loop services
   safe at the higher iteration rate before adding a marker writer.
3. For camera smoothing distinguish interactive input from the scripted
   movement dispatcher. The first candidate should restore the gameplay
   view, picking projection and any derived culling state and leave
   waypoint/script time on its existing clock.
4. Only after these conditions are met, run a single A/B with ordinary
   Moria playback, camera movement, pause, map/menu transitions, save/load
   and Alt+Tab. Check phases and animation against the 0.24 baseline.

Run CSV, scheduler/Unicorn, native i386 and ASan/UBSan checks. The current
Windows package is a default-path smoke test of the installed dormant
dispatch. There is no experimental switch to exercise in this build.
