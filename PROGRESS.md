# BFME Modern — development handoff

Updated 2026-12-16. Work only on snake0192/Open-BFME-1, alex/limiter-bridge. Read AGENTS.md first; this is the explicitly assigned experimental hybrid-mod lane, not upstream reconstruction. Preserve original German campaigns, simulation speed, saves and atmosphere. Windows first; Android and BFME2 deferred.

## Handoff to ChatGPT · 2026-12-16

Windows smoke test reported 2026-12-16: all eight checklist sections OK, exit code 0. Reported source 356b951862f595f5e38ec4f23edad0847ca3b49d; EXE SHA256 d5960dc0166f04d6e296056c5f3e44cdb57cdb479d640fd51ba27b7d626dd8bf (reported, manifest comparison pending). Windows NT 10.0.26300.0. Menu/language, campaign/dialogue, camera/zoom, fog/terrain/particles, game speed, pause/resume, save/load, Alt+Tab/exit all OK. Two observations: GUI not adapted to new resolution; brief white line on map when a building finishes. Map and resolution unspecified; control comparison pending. Not a clean graphics verdict or active FPS validation. Start with NEXT_STEPS.md.

| Commit | Change |
| --- | --- |
| `140008e9bf` | Added x87, XMM and MXCSR preservation around the optional callback and emulated both terrain call boundaries. |
| `618360b630` | Made unknown scene state deny extra passes and added deadline checks and counters to the controller model. |
| `356b951862` | Consolidated push checks and verified the complete candidate against the control. This is the Windows test source. |
| `4f8fd279ec` | Added render evidence and Windows instructions. Only documentation changed. |

At handoff, local verification on `4f8fd279ec` passed again. The ledger
contained 173,472 functions, 92,376 symbols and 2,454 data rows. All 19
Python scheduler tests and all four C++03 test programs passed. The
[documentation run](https://github.com/snake0192/Open-BFME-1/actions/runs/49809651767)
was still running when checked. Use the verified build below for the test.

## Verified checkpoint

Source commit 356b951862f595f5e38ec4f23edad0847ca3b49d passed all five jobs in
[staged verification 49807716216](https://github.com/snake0192/Open-BFME-1/actions/runs/49807716216).
The pipeline covers the ledger, Linux and Windows scheduler checks, retail
inspection and Wine prototype build. Duplicate workflows remain manually
dispatchable. The combined build verifies every byte against the known
control plus the expected aligned dormant allocations and detours.
Control SHA256 63802916ef40530ce79fa6450491a0063d933c2d30afac9385d62e68dc81c803.

[Windows test package](https://github.com/snake0192/Open-BFME-1/actions/runs/49807716216/artifacts/17006166471)
has GitHub-reported ZIP SHA256 00f7ea9c1aa4327bc8cc3681fe225cb53e9d4823ce3d6b76970b4ff996637a75.
Download redirects returned HTTP 403 here. The executable hash is in the
packaged manifest. No local archive verification at Codex handoff; subsequent user runtime report above.
Follow [the bundled test plan](mods/experiments/fps-scheduler/WINDOWS_TEST.md).

Local checks passed for check_csv, three inspection scripts, 19 Python
scheduler tests, four C++03 test executables and a gates-only PE build.
The verifier accepted the gates-only image against a baseline with an
empty reserved bus and rejected five mutations. Local test_cave had 38
passes and nine native i386 execution failures (Exec format error).
The corresponding CI step passed on Ubuntu. Full Wine build ran in CI.

## Remaining limits

060 and 062 share the zero marker. 061 has a null callback. The optional
legacy FP save path was emulated with four stack alignments. No callback
is enabled and there are no extra frames. Terrain probes remain offline.
[Render evidence](mods/experiments/fps-scheduler/RENDER_EVIDENCE.md) records
the unresolved lifetime, UI, device and interpolation risks. The timed
controller and counters are models only. Earlier smoke tests used other builds; the combined dormant candidate now has the user report above. Preserve stable distribution, German campaigns and baseline.

## Handoff protocol
One writing agent at a time. Codex hands the next development session to ChatGPT. Check for an active writer before resuming. Before editing, fetch current branch, inspect latest commits and CI, read AGENTS.md and NEXT_STEPS.md. Do not overwrite newer work or push to master. Update this file with actual source SHA, CI run links, tests, limitations and next task before handing back. Never claim unrun tests. Keep stable distribution and baseline untouched. No upstream PRs, no untested release, no active extra frames until evidence supports safety.
