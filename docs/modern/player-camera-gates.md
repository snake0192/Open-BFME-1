# Player camera: offline-only gate evidence (2026-12-14)

The HorPlus experimental build from 5969c36c6995c9070c76a2bf8a9dd5e46d434346 passed run 49371384123, job 151944820489: 67 tests, control executable and options archive hashes unchanged, four HorPlus detours compiled, launcher syntax passed. Artifact 16801829719. User runtime observations now recorded below.

## Evidence for a future player-camera implementation

- mods/features/043-replaycam/src/replaycam.cpp: existing camera update is gated to replay mode, reads mode at GameLogic+0x10c and directly sets four keyboard request flags at InGameUI+0x12b4..0x12b7.
- inputs/reference/shims/sweep/GameLogic/GameLogic.h: enum values single-player 0, LAN 1, skirmish 2, replay 3, shell 4, Internet 5, none 6. GameLogic.cpp also handles mode 7 in campaign logic, which is not yet approved for this experiment.
- game/GameEngine/Source/GameClient/InGameUIBodies.cpp: inputEnabled at +0x838, setInputEnabled resets the twelve mode bytes when input is re-enabled.
- game/GameEngineDevice/Source/W3DDevice/GameClient/W3DView.cpp: setAngle cancels waypoint movement, rotation, pitch, zoom and scripted lock; matched setPitch explicitly clears five bytes +0x1dc, +0x204, +0x228, +0x27c and +0x27d. These five bytes must be treated conservatively as blockers, not reset by the mod. W3DViewZoomCameraBfme.cpp confirms +0x228 is zoom active. Do not assign exact identities to other offsets without their own evidence. W3DViewPitchCameraBfme.cpp has a conflicting apparent layout requiring reconciliation before a complete gate can be claimed.
- isCameraMovementFinished alone is insufficient: it has motion-blur exceptions and does not check all camera ownership states. Slave mode, object locks, real zoom, active scripts and modal input still require verified accessors/offsets. Source names alone are not ABI proof.

## Implementation decision

Do not change the replay-only runtime hook yet. Proposed separate offline player-camera feature should allow only proven modes 0 and 2, valid active view and UI, player input enabled, no script movement/lock/slave state, no modal or background input, and explicit user key press. Fail closed if any condition is unknown. No forced clip-depth change or unlimited zoom in the first player-camera candidate; no changes to simulation, menus, multiplayer or the stable bundle. Use a single shared InGameUI::update hook rather than conflicting detours.

## Runtime acceptance gates

Compare existing tested hybrid and HorPlus in separate copies, same map, zoom and resolution. At 4:3 view should agree; at 16:9 vertical framing should remain approximately constant while horizontal world expands. Check both campaign introductions, gameplay, unit selection, minimap, save/load, skirmish and F11. 21:9 only if a suitable display is available. If UI stretches or a cinematic is clipped, record screenshot, resolution and map; do not promote. For player-camera future tests, hold a camera key during an opening scripted sequence and confirm zero interruption; repeat on a scripted transition, modal menus, then normal gameplay and focus loss.



## User runtime observations

Windows 11, German 1.03 anthology, 1920x1080 via Options.ini, two monitors independently active. HorPlus experiment ran in Moria and a skirmish. Screenshot pair at identical reported resolution shows smaller tower and more surrounding wall/terrain in HorPlus, with similar UI dimensions. Camera position and zoom were not independently logged, so this is qualitative evidence only; it does not prove fixed vertical framing or isolate the exact HorPlus contribution. No multi-monitor bug was demonstrated: the screenshot covered both displays, and the user confirmed the game fills the right monitor correctly.

## Additional gate evidence

- W3DViewUpdateBfme.cpp: slave mode +0x2429, additional movement mode +0x2354; object and drawable camera lock queried through vtable +0x17c and +0x194 in that reconstruction.
- W3DViewUpdateCameraMovementsBfme.cpp: also checks +0x254 and +0x23b8; +0x1dc labels differ from other reconstructed units. Treat the observed active fields as blockers without assigning unproven semantics. Global disable-camera-movement field +0xa90 is another lead.
- InGameUIInputState.cpp: two additional input gates at +0x0d and +0x0e. Legacy +0x838 gate is separate; all must be reconciled in the retail executable.
- GameWindowManager.cpp: modal stack and keyboard focus exist; exact retail layout and active-window state still require binary evidence. Do not treat unknown as clear.

## Implemented offline policy

mods/experiments/player-camera/player_camera_gate.h implements a pure fail-closed eligibility policy for modes 0 and 2, requiring all twelve observations to be explicitly CLEAR. No engine reads or writes are performed by this header. test_player_camera_gate.cpp exhaustively checks all 3^12 combinations (unknown, clear, blocked) for ten mode values -1 through 8. Local g++ C++03 build with -Wall -Wextra -Werror -O2 passed all 5,314,410 cases; exactly two permitted. This checks policy only, not the live offsets, camera controls or runtime behavior. The live observation adapter and user-input path remain unimplemented; no new game executable.
