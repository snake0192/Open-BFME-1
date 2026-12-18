# Next steps — BFME Modern 0.26-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next Windows checkpoint

1. Run the one-shot BFME capture in windowed mode using the package
   instructions. Report native_replay_capture.status. The standalone
   driver probe already passed and need not be repeated.
2. Before retaining a capture into the limiter, verify the retirement
   fence around stock Present recovery, all reset/destroy/map paths
   and complete overwrite after a primary-target replay attempt.
3. Before Stage B, prove the mesh renderer is quiescent at camera swap
   and identify its restoration/release fence. Verify tactical projection
   and sample identity through map change and recovery. Keep native
   camera binding and additional frames disconnected meanwhile.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
