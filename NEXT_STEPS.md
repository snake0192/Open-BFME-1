# Next steps — BFME Modern 0.9-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next decision · graphics comparison

The original Windows smoke test passed. The reported executable hash was
reproduced in CI. Do not request another full smoke test.

1. Collect the [short A/B comparison](mods/experiments/fps-scheduler/WINDOWS_GRAPHICS_AB.md)
   from run 49852215093. Record clip timestamps, map, faction, structure,
   resolution, scaling and whether the line moves with the camera.
2. If only B reproduces consistently, isolate 060, 061 and 062 using the
   pinned Hor+ control. Keep 062 paired with its required 060 marker.
   If both reproduce, separate common Hor+ effects from retail using a
   4:3 reference. If neither reproduces, retain the save and avoid guessing.
3. For a minimap line examine PingGeneric and the Palantir view box. For
   a world-space line inspect the model transition, shadows and terrain
   on the affected frame. Keep normal completion notifications intact.
4. Identify the affected movie and its actual logical and device sizes
   from the GUI report. Check German text, pointer alignment, HUD anchors
   and minimap separately. Test changes with the native transform and hit
   fixtures in test_graphics_paths.py. Preserve 4:3. Do not install a
   global transform based solely on the synthetic geometry.
5. For renderer work, next establish a read-only normal-frame record of
   snapshot ownership, device status, lock transitions, visibility, disposal,
   terrain clock and cleanup timing. Compare it with the static signatures.
   Require measured Windows CPU/OS support, resource lifetime and bounded
   cleanup before considering any callback. Keep marker zero, callback null,
   terrain probes offline and extra rendering disabled. No stable release.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
