# Next steps — BFME Modern 0.9-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next 0.11-dev measurements

Run the [verified package](https://github.com/snake0192/Open-BFME-1/actions/runs/50019185303/artifacts/17100026666) on Windows with Python 3 and diagnostics
enabled. Capture an offline match longer than ten seconds plus a pause.
Record measured update, logic and client rates and the update duration
distribution. Determine a verified snapshot publish and release boundary
before attempting render callbacks. Audit resource, device and UI lifetime
and measure cleanup on that boundary. Keep additional engine passes dormant.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
