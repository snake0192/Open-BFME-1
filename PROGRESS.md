# BFME Modern — development handoff

Updated 2026-12-16. Work only on snake0192/Open-BFME-1, alex/limiter-bridge. Read AGENTS.md first; this is the explicitly assigned experimental hybrid-mod lane, not upstream reconstruction. Preserve original German campaigns, simulation speed, saves and atmosphere. Windows first; Android and BFME2 deferred.

## Verified checkpoint
Source: 3ead873be028d992a46da702222a115057db1c97.
CI: https://github.com/snake0192/Open-BFME-1/actions/runs/49757062229 (success).
Other successful runs: 49757062564 (inspection), 49757062211 (policy), 49757062188 (combined binary).
67 mod tests, 4 HorPlus tests, cross-platform policy/emulation checks reported passing.
Known control SHA256: 63802916ef40530ce79fa6450491a0063d933c2d30afac9385d62e68dc81c803.
Combined experimental build includes 060 scene update gate, 061 limiter bridge, 062 camera/particle gates. Marker zero, callback null. No extra frames enabled. No runtime validation of this combined build.
Models and tests live in mods/experiments/fps-scheduler/. Build integration tools/modbuild.py. CI .github/workflows/bfme-staged-verification.yml.

## Open issues
Terrain shroud/taint wrappers mix rendering and state updates; UI, render entry safety, floating-point/SIMD state preservation and interpolation remain unresolved. Outer display draw advances animation and tracks, so is not a safe extra-pass entry. Do not equate passing CI with 60 FPS or runtime safety. Earlier user smoke tests were on earlier builds, not this candidate.

## Handoff protocol
One writing agent at a time. Scheduled ChatGPT development is paused for Codex handoff; user can resume it when Codex stops. Before editing, fetch current branch, inspect latest commits and CI, read AGENTS.md and NEXT_STEPS.md. Do not overwrite newer work or push to master. Update this file with actual source SHA, CI run links, tests, limitations and next task before handing back. Never claim unrun tests. Keep stable distribution and baseline untouched. No upstream PRs, no untested release, no active extra frames until evidence supports safety.
