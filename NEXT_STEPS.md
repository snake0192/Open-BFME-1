# Next steps — BFME Modern 0.9-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next 0.13-dev evidence

Use the [0.13-dev Windows diagnostic package](https://github.com/snake0192/Open-BFME-1/actions/runs/50047272465/artifacts/17114710330). Preserve the 0.11-dev package as a comparison. Import Alex's offline
Windows cadence logs when available and record measured rates and
percentiles. Prove the virtual clear-IK target chain and renderer list
lifetime across phase 1. Establish an owner-thread graphics lease adapter,
verify independent snapshot publication, and measure draw, present,
cleanup and snapshot costs. Keep the early phase 6 skip. Emulate actual candidate gates after their full
stack and register contracts are known. Additional live passes stay disabled.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
