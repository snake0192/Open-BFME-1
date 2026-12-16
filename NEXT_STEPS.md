# Next steps — BFME Modern 0.9-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## Next development batch — Codex

A/B completed; both versions reproduce the white line. See GRAPHICS_EVIDENCE.md. Do not repeat the full smoke or A/B test. No evidence that 060–062 are necessary for the symptom.

1. Trace the Gondor farm completion path specifically, including radar event producers, PingGeneric, Palantir view box and screen-space drawing. Distinguish original behavior from shared Hor+ or other common modifications. Keep notifications intact. Design a minimal 4:3 or no-Hor+ comparison only if static evidence cannot resolve the cause. Do not assert exact pixel location from the report alone.
2. Continue GUI inventory and aspect-aware layout/hit tests independently. User reports correct hit alignment and no distortion/offset in A/B; no global scaling patch justified. Identify actual movie sizes and HUD anchors before changes.
3. Implement and test a bounded read-only normal-frame diagnostic model/observer for snapshot ownership, device status, lock transitions, visibility, disposal and terrain timing. Establish safe hook evidence before integrating. Keep marker zero, callback null and terrain probes offline; no extra rendering. Require measured CPU/OS support and cleanup bounds before activation.
4. Batch independent verified work, run staged CI, update handoff with exact source and tests. Ask for targeted Windows evidence only if necessary. No stable release.

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
