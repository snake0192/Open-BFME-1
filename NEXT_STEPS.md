# Next steps — BFME Modern 0.9-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next 0.13-dev evidence

Use the [0.13-dev Windows diagnostic package](https://github.com/snake0192/Open-BFME-1/actions/runs/50047272465/artifacts/17114710330). Preserve the 0.11-dev package as a comparison. Import Alex's Windows cadence logs when available.

1. Trace the producers of Drawable rows +150h, +154h and +158h to concrete
   vtables. Check slot +20h for scene removal and compare with the deleting
   dispatch at 4302cb. Repeat for child graphics objects and device reset.
2. Bind SnapshotPublication to an owner-thread lease registry only after
   the retirement checks. Prove a normal draw and successful drain before
   publication at 6e94d. Close the epoch before resetting the device.
3. Identify native Present and Cleanup call boundaries and emulate their
   stack, registers and return values before selecting NormalFrameTimings
   probes. Measure sampled overhead. Keep phase 6 skipped and additional
   live passes disabled.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
