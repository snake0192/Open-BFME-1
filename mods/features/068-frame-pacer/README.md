# 068 – Frame pacing

The single inline observer at RVA `0x6BF42` runs after the original x86
deadline calculation. ESI carries the computed millisecond limit. The detour
replays the displaced store and preserves the flags used by the following
conditional branch.

- Mode 0 is the default and does not wait or change timer resolution.
- Mode 1 yields with `Sleep(1)` against the native deadline and leaves the
  original loop to finish it. This keeps the original timing inputs. OS
  scheduling can overshoot and actual CPU savings require measurement.
- Mode 2 is experimental. It adds a 30 Hz QPC target only at native max FPS
  30, limit 33, unity scale and zero frame adjustment. Clock failures and
  excessive wait iterations return to the native loop.

Network and frozen-clock states bypass custom waiting. No mode issues
additional updates or renders.
