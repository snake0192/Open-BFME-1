# Player camera: offline-only gate evidence (2026-12-14)

The HorPlus experimental build from 5969c36c6995c9070c76a2bf8a9dd5e46d434346 passed run 49371384123, job 151944820489: 67 tests, control executable and options archive hashes unchanged, four HorPlus detours compiled, launcher syntax passed. Artifact 16801829719. Runtime tests pending.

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

This is an evidence/acceptance document only; no new player-camera binary or runtime implementation has been produced.
