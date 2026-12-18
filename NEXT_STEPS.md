# Next steps — BFME Modern 0.20-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next Windows checkpoint

1. Update the isolated install with the [0.20-dev package](https://github.com/snake0192/Open-BFME-1/actions/runs/50241807062/artifacts/17202324037). Start normally, load Moria
   and observe camera motion and combat. Include heavier rendering,
   Alt+Tab, save and load. Capture the launcher JSON, matching JSONL and
   EXE SHA-256. A brief map transition helps investigate identity and
   resource lifetime. A reset request is not a successful reset.
2. Run Start-ModernAssetDiagnosis.ps1 on the managed copy and inspect
   the local Assets JSON. Capture the active effect or attack name and
   save location. Original archives do not need to be sent.
3. Optional: capture PresentMon with diagnosis on, then repeat off in
   the same scenario. Keep both CSV/sidecar pairs. The correlator
   matches a native trace to its companion capture; the off run has no
   native event pair. See Launcher-010.md for commands.
4. Check availability and plausibility of draw, cleanup, limiter and
   camera data. The 0.20 package includes the 0.19 wait trace, so a
   separate 0.19 test is only needed for controlled comparison or a
   regression. Preserve the existing comparison artifact.
5. Next native proof: trace camera reference ownership and renderer
   pointer restoration through successful and failed reset and map
   change. Check input projection with the untouched tactical camera.
   Keep the limiter callback and extra frame route dormant.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
