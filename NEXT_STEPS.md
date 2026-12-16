# Next steps — BFME Modern 0.9-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next development batch — Codex

A/B completed; both versions reproduce the white line. See GRAPHICS_EVIDENCE.md. Do not repeat the full smoke or A/B test. No evidence that 060–062 are necessary for the symptom.

1. Use the existing clips if available to locate the line. Compare the
   same save and resolution against the [verified no-Hor+ artifact](https://github.com/snake0192/Open-BFME-1/actions/runs/49861186957/artifacts/17030333575). Preserve
   completion sound and radar notifications. Trace the actual farm
   producer after identifying the affected screen region.
2. Recover the active APT movie dimensions and HUD anchors from a real
   frame. Compare them with the aspect and hit fixtures. The existing
   1920×1080 report showed aligned hit targets.
3. Identify safe producer boundaries for normal_frame.py and measure their
   overhead and cleanup under Windows. The observer consumes supplied
   samples offline. Keep the limiter callback null, marker zero and
   additional rendering disabled pending runtime safety evidence.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
