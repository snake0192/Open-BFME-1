# Next steps — BFME Modern 0.9-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next development batch — Codex

User smoke test passed all eight checklist sections, exit 0, with two visual observations recorded in PROGRESS.md. Verify reported EXE digest against manifest when accessible. Do not ask for a repeat of the same test without a concrete reason.

1. Investigate brief white line on map at building completion: trace construction completion, radar/minimap and terrain/shroud render paths; compare known control and combined detours using static evidence and targeted tests. Do not assume the candidate introduced it. Identify a minimal reproducible control comparison for later Windows testing.
2. Investigate widescreen GUI separately from world projection. Inventory layout coordinate transforms, HUD, hit testing, menus and minimap; use evidence-backed changes and tests only. Preserve German UI and 4:3 behavior.
3. Continue independent read-only diagnostic design for UI locks, device loss, deferred disposal, visibility and terrain timing from RENDER_EVIDENCE.md. Keep terrain probes outside modbuild. No active extra rendering; callback null and marker zero. Require verified context, Windows CPU/OS state check and bounded cleanup cost before activation.
4. Batch verified changes, run staged CI, update both handoff files and report concrete remaining blockers. Keep graphics fixes isolated from FPS experiments. Request a targeted Windows test only when needed. No stable release.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
