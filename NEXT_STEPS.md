# Next steps — BFME Modern 0.19-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next Windows checkpoint

1. Update the isolated install with the [0.19-dev package](https://github.com/snake0192/Open-BFME-1/actions/runs/50156155825/artifacts/17163742128). Capture diagnosis on and off
   in the same 30-FPS-limited scene, including ordinary motion, a scene
   with little remaining wait and an Alt+Tab cycle. Save EXE hash,
   launcher JSON, JSONL and optional PresentMon CSV/sidecar. In the native
   run compare wait coverage and p50/p95/p99 with updates and nested
   Present. No wait sample means no accepted observation.
2. Trace the W3DView camera from 742700 to 7463f0 and through
   RenderInfo construction/destruction and 9082b0 device recovery.
   Collect owner-thread camera identity, transform and projection cache
   transitions, and confirm the same input camera through projection,
   picking, scripted moves and shake. The retire/drain proof needs an
   actual reset and map-transition trace.
3. Keep the limiter callback and extra frame route dormant. Return to
   the 60 FPS candidate only with a read-only presentation route,
   full restoration/epoch evidence and measured draw/recovery cost.
   Preserve the 0.11-dev comparison package.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
