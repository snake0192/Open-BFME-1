# Next steps — BFME Modern 0.18-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next Windows checkpoint

1. Update the isolated install with the [0.18-dev package](https://github.com/snake0192/Open-BFME-1/actions/runs/50148510017/artifacts/17160869074). With the default startup
   skip enabled, confirm the main menu opens without startup clips.
   Restart with the option disabled, check the clips return, then open
   a campaign cutscene. Verify that restarting the launcher retains
   the selection.
2. Run the same in-match segment under diagnosis enabled and disabled.
   In each run capture the same duration with Capture-ModernPresent.ps1.
   Keep the CSV, sidecar JSON, exact executable hash and scenario
   details. For the enabled run keep both the launcher report and
   native JSONL. Compare only like swap chains and QPC windows.
3. Check native Present count/HRESULT, nesting and coverage against
   End_Scene and ETW. Exercise Alt+Tab and display reset if available.
   Separate Draw/Cleanup and camera interpolation remain gated on the
   evidence described in RENDER_EVIDENCE.md.
4. For G-02 and G-03, gather the scene and effective asset definitions
   listed in GRAPHICS_EVIDENCE.md. Preserve the 0.11-dev comparison package.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
