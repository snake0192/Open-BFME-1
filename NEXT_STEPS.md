# Next steps — BFME Modern 0.21-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next Windows checkpoint

1. Use the [0.21 package](https://github.com/snake0192/Open-BFME-1/actions/runs/50315311994/artifacts/17235218392) for the pending 0.20 runtime acceptance. Update the isolated
   copy, load Moria and capture camera, combat, a heavy scene, Alt+Tab,
   save/load and a map transition in one run. Retain the launcher JSON,
   matching JSONL and EXE hash. Optionally collect the local asset report
   and PresentMon CSV/sidecar. This package has no live extra-frame switch.
2. Trace the mesh-renderer camera slot (VA 134b0e8 object's +4h)
   from 8fe6b9 through flush, error returns and reset. Verify owner thread,
   which state survives, the restoration point and deferred retirement.
   Pair that with the normal W3DView camera identity and mouse projection.
3. Reuse the offline camera transaction only once a native identical-frame
   backend can prove the save/bind/restore/retire contract. Keep live camera
   replacement and additional frames disabled. Preserve the comparison
   packages and record any missing real Windows data.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
