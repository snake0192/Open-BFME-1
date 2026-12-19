# 068-frame-pacer — Qualified CPU-Saving Original-Cadence & Experimental 30 Hz QPC Pacer (BFME Modern 0.31)

Hook site: `RVA 0x0006BF42` inside `GameEngine::execute` (preserves
`059-cadence-probe` sites `0x0006BF4A`, `0x0006BF50`, `0x0006BF6B`).

Modes controlled by `BFME_MODERN_PACER` (automatically bypassed whenever
`TheNetwork != NULL` at `0x012F7714` or when retail's frozen-clock flag at
`0x012ED8B0` is non-zero):

- **Mode `0` / unset (Default):** Completely dormant; 100% original retail
  timing (~30.25–30.30 Hz from `(int)(1000.0f / 30.0f) = 33 ms`).
- **Mode `1` (Qualified CPU-Saving Original-Cadence):** Calls
  `timeBeginPeriod(1)` once and yields with `Sleep(1)` against retail's own
  `bfme_timeGetTime()` (`0x00505750`) and `PreviousFrameTime` (`0x012ED518`)
  until <= 2 ms remain before retail's `limit` ms deadline, then hands back to
  retail's loop for the final 1–2 ms. Preserves 100% identical retail game speed
  and `WW3D::Sync` animation speed while eliminating ~85% of CPU busy-wait spin.
- **Mode `2` (Experimental 30.000 Hz QPC):** Integer Bresenham QPC deadline
  accumulator for 60 Hz display synchronization (~0.85% slower tick than retail
  33 ms; explicitly labeled experimental in the Launcher).
