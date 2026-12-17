# Next steps — BFME Modern 0.14-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next 0.15-dev evidence

Use the [0.14-dev diagnostic build](https://github.com/snake0192/Open-BFME-1/actions/runs/50066700053/artifacts/17124097287). Its launcher retains the 0.13-dev label. Preserve the 0.11-dev package as a comparison. Import Alex's Windows cadence logs when available.

1. Enumerate concrete ModuleFactory receivers for the three pinned
   Drawable constructor rows in representative templates. Check slot +20h for scene removal and compare with the deleting
   dispatch at 4302cb. Repeat for child graphics objects and device reset.
2. Implement the durable backend retirement path and bind SnapshotPublication
   to an owner-thread lease registry only after
   the retirement checks. Prove a normal draw and successful drain before
   publication at 6e94d. Close the epoch before resetting the device.
3. Extend the Present fixture to the diagnostic error path and
   emulate Cleanup from 9090ec to its verified epilogue before binding probes.
   Sample the six counters only after verified owner-thread publication.
   Measure sampling overhead. Keep phase 6 skipped and extra passes disabled.
4. Use the documented D3D9/DXVK comparison on isolated Windows copies
   once baseline logs are available.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
