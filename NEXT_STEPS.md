# Next steps — BFME Modern 0.9-dev

Read AGENTS.md and PROGRESS.md, fetch current branch and inspect CI first. Work only on alex/limiter-bridge. Run check_csv.py before code work. If local verification is unavailable, state that and use CI without claiming local success.

1. Inspect actual terrain evidence from run 49757062564 and source inspect_display_updates.py. Trace nested calls in 0x71bbc0, 0x727e00, 0x727a80; identify writes, ABI, texture maintenance vs interpolation. Do not skip entire wrappers. Produce targeted executable tests for any proposed gate, including normal path, marker values, stack cleanup, live registers, flags and branch targets.
2. Independent task: inspect limiter_bridge.py and test_limiter_bridge.py. Design and test preservation of x87/SSE/MXCSR across a future callback, including alignment and supported CPU assumptions. Keep callback null until verified. Document return-address relocation and exception/unwind limitations.
3. Trace UI and scene render mutations, pending deletion, visibility, camera, particle draw, device state and entry/exit. Unknown evidence denies extra pass. Use narrow BFME2/Zero Hour references only as leads; verify against BFME1 bytes.
4. Integrate only proven dormant gates, verify exact patch ranges and common marker, maintain control hashes. Consolidate redundant CI only after checking staged workflow covers all existing tests; keep manual diagnostics available. Do not activate extra rendering yet.
5. Establish safe runtime context, bounded time budget, recursion guard, cleanup and telemetry. Only then consider an opt-in extra-frame prototype and interpolation. Preserve simulation cadence and original campaign behavior.
6. When automated evidence is exhausted, prepare one bundled Windows test with exact artifact, hashes, rollback and checks. No need for Alex to approve routine steps.

Continue through independent tasks when one is blocked; do not repeat unchanged status checks. Record actual test results and update PROGRESS.md and this queue at handoff. Do not change upstream reconstruction, stable release, original install or baseline. No parallel writers. Never bypass repository hooks. No upstream PRs.
