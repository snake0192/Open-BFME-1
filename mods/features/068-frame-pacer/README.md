# 068-frame-pacer: Precision 30 Hz Frame Pacer & CPU Busy-Wait Eliminator (BFME Modern 0.30-Gemini)

Hooks `GameEngine::execute` at RVA `0x0006BF42` (leaving `059-cadence-probe`
sites `0x6BF4A`, `0x6BF50`, and `0x6BF6B` completely untouched).

Enabled via `BFME_MODERN_PACER=1`:

- Requests 1 ms timer resolution once via `timeBeginPeriod(1)`.
- Replaces retail's integer-truncated `33 ms` (`~30.30 Hz`) `Sleep(0)` CPU
  spin-wait with a hybrid `QueryPerformanceCounter` + `Sleep(1)` deadline pacer
  using an exact Bresenham remainder accumulator (`30.000000 Hz` long-term).
- Eliminates idle CPU core saturation during the ~25–29 ms per-frame wait while
  delivering sub-millisecond frame-time pacing stability.
- Preserves original game speed (30 Hz render / 5 Hz logic), multiplayer
  `LogicTimeScale`, `LogicFrameAdjustment`, and fast-forward/load behavior
  (never burst-catches up after stalls > 1 frame).
