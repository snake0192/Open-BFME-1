# Next steps — BFME Modern 0.9-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next 0.10-dev integration tasks

Comparison C is complete. The user deferred the Gondor farm graphics issue.
Run staged CI for the new package, then start Play-Modern010.cmd from the
extracted artifact under a dedicated Windows test account. Inspect
modern-diagnostics.json and test recovery using the adjacent profile backup.
Measure the overhead of batched cadence output before increasing sample detail.
Resume work on a live normal-frame producer using the verified display
boundaries. Establish ABI, owner-thread checks, resource lifetime and
cleanup measurements before binding PresentationSession to a live callback.
Exercise fallback on device loss, stale snapshots and timing overruns.
Package the verified dormant build with the Windows launcher, resolution
selection, installation/profile backups and a diagnostic report.
The 30/60 session currently runs as an offline integration model.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
