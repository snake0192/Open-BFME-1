# Next steps — BFME Modern 0.9-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

1. Await the [Windows smoke test](mods/experiments/fps-scheduler/WINDOWS_TEST.md)
   for the exact combined artifact from 49807716216. Record the observed
   EXE hash and first failing step or all results. This is the first test
   of this candidate. Keep the callback null and the marker zero.
2. On regression compare with the known control on the same save and
   settings. Isolate 060, 061 and 062 before adding any other change.
3. On success use [the evidence notes](mods/experiments/fps-scheduler/RENDER_EVIDENCE.md)
   to design read-only diagnostics for UI lock transitions, device loss,
   deferred disposal, visibility and terrain timing. Verify normal playback
   against a repeatable offline scenario before attempting interpolation.
4. Keep terrain probes outside modbuild. A mock RET 4 does not prove that
   delayed dirty-list processing or texture uploads are safe. Require a
   Windows CPU/OS state check, bounded measured cleanup cost and verified
   context before considering a real callback. No active extra rendering.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
