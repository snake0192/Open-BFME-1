# Next steps — BFME Modern 0.17-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next Windows checkpoint

1. Import Alex's three JSON reports and the available JSONL when the files
   are accessible. Match the JSONL to its report and rerun
   `cadence_analyze.py` to check eligible segments, counters and update-span
   percentiles. Keep the two report-only summaries separate.
   For a controlled comparison, capture the same scenario and settings
   with the [0.16-dev diagnosis package](https://github.com/snake0192/Open-BFME-1/actions/runs/50074669738/artifacts/17128116328)
   and the [fixed 0.11-dev package](https://github.com/snake0192/Open-BFME-1/actions/runs/50019185303/artifacts/17100026666).
   Record the executable SHA-256, resolution, mode, scenario and exit code.
2. Collect shipped object template and W3D asset evidence from an authorized
   installation for the four representative cases in RENDER_EVIDENCE.md.
   Correlate constructor receiver identities and teardown order across
   creation, deletion, map change, match end, loss and reset.
3. On Windows, compare probe-off and opt-in [0.17 runs](https://github.com/snake0192/Open-BFME-1/actions/runs/50135888798/artifacts/17152674451) and capture a
   PresentMon CSV for the same isolated client. Verify thread and frame
   association, observer overhead and behavior on device interruption.
   Separate Draw, Present and Cleanup observers still need their own
   execution-path and ABI evidence. Use the two-clock capture procedure
   in RENDER_EVIDENCE.md.
4. Bind SnapshotPublication to the native registry only after proving when
   old-epoch references can still be released. Then verify zero outstanding
   leases across an actual transition. Keep extra frames disabled.
5. Apply the external paired-frame input when stage measurements exist.
   Compare exact target intervals and use the reversible D3D9/DXVK test plan
   if needed. Cadence alone cannot qualify a target or identify a bottleneck.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
