# Windows 11 German anthology smoke test — 2026-12-14

User-reported test, not a CI runtime test. Build from 0da12ee045f2176afe862aeba0bbad75e0ea309d, Actions run 49247697408 (67 build tests passed). Hybrid executable SHA256 9af8b6219ec8037363918f712ac66f34d1f60f3de7897d0f23571fd6ac0e1faa; hybrid apt/options.big SHA256 f4188c7361ca63ad9e4c1e284266fbd3a2f81e5422ab6380e2be2326c8a8a1b5.

German DVD anthology initially registry 65536, patched using German EA 1.03 to 65539; _patch103.big and _germanpatch103.big present. Separate test directory created by DVD assistant 0.3. Original files reported unchanged. Original launcher is 204800 bytes, game.dat 17945597 bytes; not the same executable layout as Workshop.

First launch: splash, then access violation in heap-free path after about ten seconds. User reported empty settings directory. After creating Options.ini in %APPDATA%\\Meine Die Schlacht um Mittelerde-Dateien with conservative 1024x768 defaults, launch succeeded. This is a working mitigation, not proof of the root cause.

All eight user smoke tests passed:
- Main menu
- German text
- Good campaign starts
- Evil campaign starts
- Units can be moved and commanded
- Skirmish starts and works
- Save and load
- F11 opens custom graphics within options

Not tested: complete campaigns, long sessions, multiplayer, every graphics control, other DVD variants, modern display aspect ratios. Do not equate smoke tests with a stable release.

## Next steps

Keep the tested engine and data bundle unchanged. Launcher initializes missing Options.ini only; existing preferences remain untouched. Review experimental 040-horplus separately from the distributable build (never --dist with --only). Test 4:3 and widescreen camera framing in both campaigns and skirmish, UI selection, camera transitions, minimap and save/load. Existing 043-replaycam is replay-only. The 038-fpsrender experiment is network-only, not a campaign FPS solution. No modification of game/ or reconstruction ledgers in this lane.
