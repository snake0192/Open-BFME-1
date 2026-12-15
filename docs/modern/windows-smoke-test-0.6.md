# Windows smoke test — 2026-12-15

User-reported test results for the combined 0.6-dev package (separate camera observer and FPS measurement builds): no crashes, rendering errors or perceptible stutters; no perceptible change in game speed. Monitor selection screenshot shows DISPLAY1 and DISPLAY6, both 1920x1080, DISPLAY6 primary, existing Resolution=1920 1080 unchanged. Camera and FPS log exports were supplied in chat. This document records user observations, not an independent analysis of raw telemetry. No personal machine paths or raw logs committed.

Reference: 0.6-dev timing-only build, CI run 49508593180, source 6b54dbad481ead7d52203a1c7d407dc049cdabc7. Widescreen 0.3-dev remains rollback. This is a smoke-test reference, not a full campaign or long-duration stability release. No claim of increased FPS. Keep these binaries unchanged.

Next isolated experiment: 0.7-dev engine update elapsed-wall-time probe, CI run 49518809098. Do not combine with camera observer or timing-only FPS probe for first runtime test. Measure update duration before FPS limiter; CPU/GPU attribution not established. No new gameplay or graphics changes until this test is evaluated. Target: 60 FPS with unchanged simulation cadence and visual quality, not a guarantee.
