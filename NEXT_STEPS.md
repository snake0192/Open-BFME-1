# Next steps — BFME Modern 0.25-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next Windows checkpoint

1. Run Test-D3D9Replay.exe from a terminal on Alex's Windows machine.
   Record the three cases and the Reset HRESULT. The 0.24 BFME baseline
   already covers normal EndScene/Present. No repeat is needed.
2. Before BFME capture, validate the actual central reset/destroy/map
   event ordering and route all transitions through the retirement gate.
   Establish same-swap-chain overwrite across all presenting branches.
   A successful standalone probe establishes only the fixture contract.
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
