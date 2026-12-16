# Next steps — BFME Modern 0.9-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

## ChatGPT intake

Check the conversation for a test report before asking Alex to repeat a
run. Match it to `bfme-combined-gates-0.9-dev` from source `356b951862`.
The ZIP digest in [PROGRESS.md](PROGRESS.md) identifies the archive.
Compare the EXE separately with `experiment_sha256` in its manifest.
If the artifact expires, obtain a verified replacement and update the
run link, source and digest together before testing.

Record the following in PROGRESS.md when the report arrives.

| Evidence | Current status |
| --- | --- |
| Windows version, resolution, map or save, EXE SHA256 | Awaiting report |
| German menus, campaign, dialogue and simulation speed | Untested on this build |
| Fog, taint, particles, camera and pause | Untested on this build |
| Save under a new name, reload, Alt+Tab and exit | Untested on this build |

## Development order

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

## Repeatable checks

From the repository root run `python3 tools/check_csv.py`. In
`mods/experiments/fps-scheduler` run `python3 -m unittest discover` and
compile and execute each `test_*.cpp` with `g++ -std=c++03 -Wall -Wextra -Werror`.
Use the staged workflow for Wine builds and native i386 tests. Keep local
and CI outcomes separate. A passing smoke test covers only the dormant path.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
