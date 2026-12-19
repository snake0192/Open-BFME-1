# BFME Modern 0.9-dev graphics investigation

The reported completion line has no confirmed location, map or resolution.
The Windows report establishes that the dormant build ran. It does not
identify a regression. The tests below use the SHA-256 checked BFME 1.03
image. All addresses are RVAs except explicit VAs.

## Windows A/B result · 2026-12-16

User report: Windows 10.0.26300.0, Gondor farm, unknown map, 1920×1080, Windows scaling 100%. A SHA256 63802916ef40530ce79fa6450491a0063d933c2d30afac9385d62e68dc81c803; B SHA256 d5960dc0166f04d6e296056c5f3e44cdb57cdb479d640fd51ba27b7d626dd8bf. Both match expected hashes, both exit 0. Both show a brief white line in the same position described as 'Karte oberhalb', not moving with camera. User identifies approximately seconds 3–4 in A clip 20261216_182926.mp4 and B clip 20261216_182510.mp4. Clip pixel-level confirmation and exact screen region remain unverified. Both report no GUI distortion/offset and correct pointer hit alignment; earlier general GUI modernization concern remains distinct. Same-save identity not explicitly recorded. The symptom does not require 060–062; common Hor+, other common modifications and original behavior remain possible. No causal attribution to PingGeneric yet.

## Building completion

* DozerActionDoActionState_update.cpp clears construction state and model
  flags, reevaluates the visual condition, notifies the owner and runs build
  completion callbacks. In the local branch, 2b9706 pushes 4.0, numeric
  event 1 and the position at object offset 38h. The call at 2b9711 goes
  through 8b8e to Radar::createEvent at 108140. That function can call
  internalCreateEvent at 107d60 through 280d8.
* The table row at VA 12abc5c contains type 1 and RGBA endpoints
  (128,128,255,255) and (128,255,255,255). Neither proves a visible
  color. W3DRadarDrawEvents.cpp calls type 1 GENERIC while the producer
  calls it CONSTRUCTION. The compare at 6c3304 and the call at 6c3314
  lead to 6c1c70, which passes the string PingGeneric at VA 111d810.
  Active event processing can play sound, create a ping, position it and
  fade it. Suppressing that event could remove legitimate feedback.
* Another minimap path at 6c0fa0 projects the tactical camera into four
  view-box points and copies them into the Palantir. It is separate from
  event positioning. The Hor+ camera may affect the input to this path.
* If the line is in world space, inspect model changes, projected shadows
  and terrain. The display reaches shroud and taint before Begin_Render.
  Current evidence does not connect a specific completion to a terrain
  write or a visible pixel. The dozer path need not be the path used by
  the reported faction or structure.

## UI coordinates

| Layer | Retail behavior | Implication |
| --- | --- | --- |
| World | 040 changes the tactical camera plane, including a filtered direct transform path. | World field of view supplies no HUD layout rule. |
| APT | 7833e0 caches movie and device dimensions, computes independent axis scales and reciprocals, and scales the matrix including translation. 7831b0 transforms one point. | A 1024×768 synthetic movie on 1920×1080 uses 1.875 horizontally and 1.40625 vertically. A square would be 4/3 as wide as high under that matrix. Actual movie dimensions are unknown. |
| Menus and HUD | Main menu 51f3a0 and options 563370 construct separate APT screens. Feature 048 changes the options panel. The Palantir accepts radar and view-box data. | Verify menu, HUD and pointer separately, including German labels. A shared blanket scale risks applying the transform twice. |
| Native windows | 4795f0 sums parent offsets and includes both far edges. | Moving only the displayed pixels can leave controls outside their hit targets. |
| Minimap | 107c50 subtracts the window origin. 107ab0 uses the fitted rectangle from 106fc0. 6c0ed0 converts 128-cell positions with inverted Y. 106c60 clamps input to 0–127. | The extreme coordinate 128 before clamping is not evidence of an out-of-bounds write. |

The tests execute the retail APT scale routine with simulated dimension
queries through a resize and return to 4:3. A separate offline uniform fit
in gui_geometry.py gives 240-pixel side margins in the synthetic 16:9 case.
It pairs drawing with inverse clicks and rejects margins. It does not move
the in-game HUD.

A reproducible boundary case uses a 128×384 radar widget and 1024×2048 map.
The fitted Y interval is 64–320. Retail clicks at those edges yield 106
and 21 because the taller-map branch divides Y by the entire widget height.
The reference inverse yields 127 and 0 after clamping. Both yield 64 at
center. This synthetic tall widget is not established for the user's HUD.
Do not infer the reported widescreen issue from this case.

## Verification

Run `python3 -m unittest -v test_graphics_paths` in this directory with
tools/requirements.txt installed. The staged build compares twelve code
ranges across baseline, Hor+ control and dormant candidate. The separate
full-image verifier checks all candidate differences from control, including
the scene, limiter and display detours. Equal instructions cannot establish
identical runtime inputs, timing or device behavior.

## Gondor farm follow-up

Both tested executables include Hor+. Their shared screen-relative symptom
makes the Palantir and other screen-space drawing plausible candidates.
The available report names two clips, but their video data and the save
are unavailable in the checkout. The matched immediate-placement path
in Rva00101820BuildObjectNow.cpp calls Player completion and module
onBuildComplete callbacks without the explicit radar event seen in the
dozer producer. Completion alone therefore cannot identify PingGeneric.
The farm-specific asset and the active producer remain unresolved.

The staged run packages the hash-checked seven-feature distribution as a
comparison without Hor+. Keep the resolution and saved scene fixed when
comparing it with A. A visible difference would narrow the investigation
to Hor+ and its effects on shared screen-space paths. A shared result would
leave retail and the common modifications in scope.

The offline GUI tests cover edge-anchored HUD bounds and use the same
rectangle for display and radar input. The offsets are synthetic. Actual
APT movie dimensions and HUD anchors still require a runtime capture.

## 0.18-dev campaign follow-up

G-02 (Gandalf in Moria) is unchanged in Alex's 0.17.1 report.
W3DParticleSys selects additive sprite shaders for configured
additive point groups and streaks. The additive render path can
accumulate overlapping contributions, while RTS3DScene also
supplies dynamic lights to eligible objects and terrain. These are
independent contributors. A bright sprite core alone does not
identify a dynamic-light or material fault. The active effect could
also have a W3D material path distinct from the particle shader.
Identify the effect before changing blend state or light intensity.

For the Moria reproduction, collect the mission's `map.ini` and
the map/script bundle if the sequence is scripted, the effective
Gandalf Object/ChildObject definition and the actual effect event
(spell, weapon impact, cutscene or ambient cue). Supply the named
FXList and ParticleSystem entries referenced from that event,
their texture assets, any W3D model containing the effect material,
and any named light definitions or map-light overrides. Include
the save or replay position and graphics settings. The files can
come from effective INI BIG layers, including patch overrides,
and the W3D and texture archives. Flat screenshots alone cannot
select one asset or blend path. No global lighting adjustment was made.

G-03 (Aragorn's fast-looking attacks) is also unchanged. Resolve
the campaign Object/ChildObject and map overrides first. Supply
the effective attack AnimationState and transition blocks, including
`AnimationSpeedFactorRange`, flags, selected clip names, the W3D
clips with frame count and rate, and the WeaponSet and Weapon.ini
entries used by that test attack. The weapon definitions are for
separating clip progression from actual hit cadence. See the native
animation follow-up in RENDER_EVIDENCE.md. The required campaign assets
are absent from the repository. G-01 remains deferred.

## 0.20-dev read-only asset helper

Run Start-ModernAssetDiagnosis.ps1 from the 0.20 package. It defaults
to the managed copy and accepts -Installation for manual selection.
It exports local metadata: BIG provenance, possible Object/ChildObject,
FXList, particle and weapon definitions, candidate overrides and
supported W3D animation header frame/rate information. It rejects
unsafe archive entries and skips symbolic links/reparse points.
Loose INI paths and archive member provenance stay visible so
conflicting definitions can be compared manually.

This is a candidate inventory. Arbitrary BIG precedence, effective
inheritance and patch merge order are not inferred. Runtime spell or
cutscene choice, hit timing, exact material and light provenance can
still require the Moria save and matching trace. No game asset is
extracted or transferred. G-02 and G-03 remain unmodified.

## 0.21-dev asset review

The compressed W3D header stores FrameRate as a low 16-bit field and
Flavor as its own high 16-bit field. The reader now exports the flavor
and reports a short backing read as a malformed header instead of
allowing struct unpacking to abort the inventory. No native asset is
rewritten.

tools/ini_value.py establishes ini.big then _patch222.big for the
GameData path. That evidence is insufficient to assign global
precedence to arbitrary BIG files, map layers, or mod archives.
The G-02/G-03 helper reports candidate provenance and ChildObject
parent names; it does not compute a fully effective inheritance
graph or merge INI overrides. Moria archive and loose-path matches
remain candidates until the installed campaign definitions are
available. No change to Gandalf, Aragorn or their weapon/clock paths.

## 0.31 Unified Edition native visual & audit findings

- `BfmeConv1148.cpp` (`0x0007C8A0`) and `GameLODManagerApplyStaticLODLevel.cpp`
  (`0x0007E9B0`) confirm that `StaticGameLOD = Custom` applies `OptionPreferences`
  directly without clamping against the 2004 benchmark recommendation, maps
  `TextureReduction = 100` to reduction level `0` (full native textures), and
  maps `MaxParticleCount = 0..100` to `val * 29 + 100` (`100..3000`).
- `TerrainTextureFilters.cpp` (`0x006D4690`) sets `D3DSAMP_MAXANISOTROPY = 2` on
  every terrain pass when `AnisotropicTextureFiltering = yes` (`GlobalData+0x47`),
  and `W3DTerrainBackground.cpp` raises high-res terrain `mipNear` from `140/170`
  to `330.0f`. `065-modern-gfx` now hooks `0x006D47BB` (`modern_gfx_terrain_filter`)
  so terrain receives the full GPU-clamped `4x/8x/16x` AF level whenever `BL != 0`,
  and hooks `0x0090863F` (`modern_gfx_post_reset`) so `DX8Wrapper::Reset_Device`
  restores `MAXANISOTROPY` across all 8 stages after Alt+Tab/resolution changes.
- `W3DShadowHelperManagerReAcquireResources.cpp`, `W3DVolumetricShadow.cpp`,
  `W3DProjectedShadow.cpp`, and `W3DVolumetricShadowRenderDynamicMeshVolume.cpp`
  confirm zero hardcoded CPU arrays for `SHADOW_VERTEX_SIZE`/`SHADOW_INDEX_SIZE`,
  validating the `4096->16384` / `8192->32768` (256 KB VRAM) dynamic buffer expansion.
- G-01/G-02/G-03: Original campaign/Moria BIG archives remain outside the repo;
  no arbitrary brightness, shader, or animation-speed hacks were applied. The
  unified Launcher exposes `Start-ModernAssetDiagnosis.ps1` (`asset_diagnose.py`)
  as the single bundled local collector.

