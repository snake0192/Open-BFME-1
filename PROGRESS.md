# BFME Modern — development handoff

Updated 2026-12-19. Branch `alex/modernization-unified` (integrating `alex/modernization-gemini` `e8416649` and `alex/modernization-codex` `fab7fced` from common ancestor `b8a3896a`). Preserve original German campaigns, simulation speed, saves, existing 0.30-Codex/0.30-Gemini installs, and atmosphere. Windows first.

## 0.31 – Unified Edition

Integrates the audited native engine upgrades from `0.30-Gemini` (`065-modern-gfx`, `066-modern-display`, `067-player-camera`, redesigned `068-frame-pacer`) with the legally clean **BFMD1 delta distribution**, **ANSI/Unicode isolated profile** (`069-unified-profile` -> `%APPDATA%\BFME-Modern-031`), **non-overwriting save/options import**, **native Custom LOD + ScrollFactor + Ultrawide** options, and **Windows delta/rollback verification** from `0.30-Codex`.

### Native start correction

The reported failing RVA `0x85D88` is the ANSI leaf scan inside
`GlobalData::parseGameDataDefinition` (RVA `0x85C20`). In Workshop and the
legacy Modern build it is `mov cl,[eax]`. The preceding Unified build
put it inside the rel32 operand of the hook at `0x85D86`. Its first scan
iteration returned to `0x85D8B`, where the original JNE targeted `0x85D88`
for the second character. The installed-PE tests stopped at the first return
and therefore missed this taken branch.

069 now moves the complete nine-byte ANSI scan. Its internal relative jump
continues within the trampoline and the original code resumes at `0x85D8F`.
The UTF-16 substitution remains independent. The regression executes both
ANSI leaf-selection branches and the retail append to the stack buffer.
CI also reconstructs both target files through every published BFMD1 base
and checks byte equality. Runtime exit failures write a diagnostic report
even with cadence logging disabled. Real Windows gameplay is still pending.

### Installation compatibility correction

The German retail launcher reported by Alex is 204,800 bytes (SHA256
`ae1bdd0ea74255c05f42402d2c9a415b65831cab9bfbc2277a28a77bc0088ab5`).
The Workshop base is 16,433,152 bytes (SHA256
`c1a907c44b84df129c1f18dc7365ea25ba438f9b8f39a374b86ed852936ff0a9`).
The reported `game.dat` is separate and is not patched. The legacy 0.10
preparer copied the entire source and installed a hash-checked EXE and
`apt/options.big` from its package. The hyphenated `apt-options.big.delta`
is only a distribution filename.

Unified now ships separate hash-pinned deltas for No-Hor+ distribution
`9af8b621`, the Hor+ control `63802916`, and Combined Gates `d5960dc0`.
It also recognizes the patched APT base `f4188c73` alongside Workshop APT
`3fce6075`. The installer can copy a matching APT from another local source
when it is absent from the chosen game folder. Every input and reconstructed
output is verified. Full historic game copies and profiles are preserved.
The 0.10 executable is unidentified by size alone and unsupported until its
SHA256 can be tied to a known package. No complete originals are added to
the new CI artifacts. The bundled diagnosis reports hashes and sizes only.

### Independent qualification

The audit compares the common 0.29 base `b8a3896a`, Codex `fab7fced`,
Gemini `e8416649` and Unified `650e7f79`. Codex contributed install/profile
isolation, delta distribution, save import and launcher controls. Gemini
contributed native graphics, display, camera and pacing hooks. Unified combines
these and corrects the native Custom LOD inputs. The pinned initial run
[50470592198](https://github.com/snake0192/Open-BFME-1/actions/runs/50470592198)
passed all eight jobs. It is the pre-audit reference.

- **P1 distribution:** Kept EXE/APT control builds in CI and removed their
  uploads from the Unified staging workflow. The manual combined-gate
  workflow skips its raw control upload on Unified. Historical artifacts
  remain present and require separate repository-owner review.
- **P0 profile isolation:** After first-install rollback, the launcher
  could start the retail EXE with both diagnostics and intro skipping off.
  Every launch now requires the matching Unified executable before profile
  writes. Opening the game folder also no longer creates an unmanaged copy.
- **P1 installation:** Validates an existing Basis before reuse and rejects
  a destination within the source. Update keeps the previous rollback until
  the new payload and metadata are committed. Injected metadata failure
  restores both the live payload and the previous rollback.
- **P1 native state:** 065–068 now save x87/SSE, general registers, flags and
  LastError through the existing shim. Reset/CreateDevice set VSync without
  repositioning the window. Camera restore only touches matching live object
  identities and releases only keyboard flags it acquired.
- **P1 graphics:** Shadow expansion skips a pre-existing smaller vertex
  buffer. Bloom requires known texture capabilities. Water retains the native
  sampler path since the outgoing state/cache contract of the added writes
  was unproven. Native soft-water edges remain available.
- **P2 time:** Mode 0 stays default including graphics presets. Mode 1 uses
  ESI's original per-iteration limit and the native clock. Mode 2 only
  schedules for the unscaled 30 setting, native 33 ms and zero adjustment.
  QPC failure/stall clears the deadline and returns to the original loop.
  Neither changes timer resolution. No real CPU saving or exact live cadence
  has been established.
- **P2 Windows launcher encoding:** The German scripts with non-ASCII text
  use an explicit UTF-8 BOM so Windows PowerShell 5.1 can decode them
  through the existing VBS entry point.
- **P2 G-01 collection:** The existing local helper now records Gondor farm
  definition, construction condition and W3D archive candidates alongside
  G-02/G-03. It exports metadata without copying assets.
- **Windows qualification pending:** Actual GUI, gameplay, reset and
  shader/viewport behavior need the bundled Windows play test. Additional
  native frames stay dormant. See the launcher guide and render evidence.

## 0.30-Gemini comprehensive modernization (reference)

Branched from `b8a3896a0d1946c255c7adffeaddd1f4c882338e` (0.29-dev) without modifying upstream reconstruction (`game/`, `targets/game/reverse/`, `inputs/baselines/`, `mods/dist/`). Adds four new MSVC 7.1 native features stacked in `.bfmemod` (12 verified retail detours) and an isolated 3-tab Windows Launcher (`%LOCALAPPDATA%\Open-BFME-Modern\Launcher-0.30-Gemini`, `Play-Modern030-Gemini.vbs`):

- `065-modern-gfx`: 4x/8x/16x Anisotropic Texture Filtering across all 8 texture stages (`0x00920EA6`) clamped to `D3DCAPS9::MaxAnisotropy`, Water trilinear/anisotropic filtering (`0x007A3B28`), 512/1024 px Bloom/Glow render targets (`0x007D6BF0`, `0x007DBA15`), and 4x Volumetric 3D Shadow Buffers (`16384` verts / `32768` indices, `0x007B983D`).
- `066-modern-display`: True Borderless Fullscreen Windowed mode (`0x0005F42B`, `0x0090B160`) for instant Alt+Tab without D3D9 device loss, plus hardware VSync control (`0x0090AF6E`, `0x00908464`).
- `067-player-camera`: Safe 12-gate fail-closed live tactical player camera (`0x004413C5`) for Campaign (`mode 0`) and Skirmish (`mode 2`) with extended zoom ceiling (`1.0x–1.75x`) + proportional far clip plane (`1.0x–2.5x`), scroll speed tuning (`0.85x–1.75x`), keyboard rotate/pitch/zoom/reset (`[ ]`, `, .`, `PgUp/PgDn`, `Home`), and configurable Hor+ FOV scaling (`0x00742647`, `0` / `85%–120%`).
- `068-frame-pacer`: Sub-millisecond QPC 30.000 Hz Bresenham frame pacer with `timeBeginPeriod(1)` and `Sleep(1)` bulk yield (`0x0006BF42`).
- G-01/G-02/G-03: Technical boundaries re-verified in matched engine sources; G-02/G-03 asset-bound fixes remain cleanly documented with `Start-ModernAssetDiagnosis.ps1` (no arbitrary brightness or animation-speed hacks).

## 0.29-dev source-level boundary and FPS stop decision

Reference 113e0593fa0885ceca2bef64799eb9f736730c1f passed
[CI 50390734471](https://github.com/snake0192/Open-BFME-1/actions/runs/50390734471).
The 064 C++ overlay split compiles into the real hybrid payload and
reuses the existing draw record without advancing it on the marked
path. The original path retains its retail update. The existing
marker remains zero and has no in-game writer. The full UI/APT,
scene queue, timing and camera ownership contracts leave no
qualified gameplay FPS mode. Record the comparison and stop
decision in RENDER_EVIDENCE.md. No repeat Windows baseline needed.

Local CSV, 62 Python tests, 16 C++03 programs and ASan/UBSan
passed. The compiled VC7 payload passed the cadence and overlay ABI
tests in Unicorn. All eight jobs passed in
[CI 50404268419](https://github.com/snake0192/Open-BFME-1/actions/runs/50404268419),
including i386, Windows launcher and packaged overlay tests, on
c7c235dde2c2610eac439cf22a8edab3db829cf0.
[0.29-dev Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50404268419/artifacts/17275241756).
GitHub ZIP SHA-256
`82b3629b2bb6667479d44c6e0d4c88557d6194ccd6e933a8666eab7ea67c0829`.
The workspace ZIP download returned HTTP 403. No real Windows game
session was run for this revision.

## 0.28-dev native display isolation

Reference b2f165558f261298b186af6d28c9909d601a503e passed
[CI 50381462729](https://github.com/snake0192/Open-BFME-1/actions/runs/50381462729).
Report 07 remains the native-loop architecture reference.

The 063 route now isolates the ordinary clock/Sync and terrain-track
update at 6f4109 and escapes the retail frozen repetition at 6f43e3
for the exact shared marker. The pinned fast-forward guard already
bypasses its separate writer when frozen. Native Unicorn checks cover
the original and marked clock paths and stack behavior. The marker
continues to have no in-game writer. The outer-loop, UI and scene
effects remain concrete blockers. No new FPS selector, camera motion
or ratio writes are enabled.

Local CSV, 62 Python tests, 16 C++03 programs and ASan/UBSan
passed. The compiled cadence fixture and native display-gate fixture
passed on the locally built probe. All eight jobs passed in
[CI 50388819955](https://github.com/snake0192/Open-BFME-1/actions/runs/50388819955)
on package commit 5e2674f0bc9739e15330e0c0b6671b66f6c2d320, including
Unicorn execution of the installed PE gate bytes, i386 and Windows
launcher checks.
[0.28-dev Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50388819955/artifacts/17267502987).
GitHub ZIP SHA-256
`031cc5d9f41b37394de48cf5e560c912abb4ad1e075ecf0611d7c9e951e7dd48`.
The workspace ZIP download returned HTTP 403. No real Windows game
session has been run for this revision.

## 0.27-dev native-loop dispatch

Research Report 07 redirected the branch to the native engine loop.
The reference is c47c34d324900ea27730d322185949242e2de509. Its
[staged verification](https://github.com/snake0192/Open-BFME-1/actions/runs/50358281224) passed.

The first package installs a dormant native Draw-dispatch detour with
the existing 060 and 062 gates and zero marker. The compiled candidate
was built locally and the pinned tail exercised in Unicorn. The
original debugger predicate, phase retry path, side-effect limits and
camera entry contracts are recorded in RENDER_EVIDENCE.md. The new
route has no gameplay writer, no limiter change and no launcher toggle.
The old wait-loop replay and capture path is frozen as reference.

The native fixture verifies normal-return restoration of the previous
client advance byte, which the next original update consumes. The
ratio scan confirms Draw-side reads including status-circle rendering.
Local CSV, 60 Python tests, 16 C++03 programs, ASan/UBSan and the
compiled cadence Unicorn fixture passed. All eight jobs passed in
[CI 50379199917](https://github.com/snake0192/Open-BFME-1/actions/runs/50379199917)
on package commit 4170a577bf2bc5cff2ef2dea4b52280563b46517.
[0.27-dev Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50379199917/artifacts/17263038991).
GitHub ZIP SHA-256
`8024b6046fc451c38b12921c7785b60b58ebe5e2bdcf937788ae6de42e8a1824`.
The workspace ZIP download returned HTTP 403. No real Windows game
session has been run for this revision.

## 0.26-dev scoped live capture

Alex reported a successful 0.25 D3D9 driver probe. The three cases
reported dispatched/successful/overwrite = 0/0/1, 1/1/1 and 1/0/1.
CreateDevice and Reset returned 0 and the probe reported PASS. This
qualifies the standalone fixture on that driver.

BFME now invokes the existing native replay capture backend from its
own normal pre-Present boundary when independently enabled for one
diagnostic capture. The scope releases every temporary reference
before native Present. It deliberately publishes no limiter offer
or launcher FPS switch. The remaining cross-boundary lifetime and
overwrite contracts are recorded in RENDER_EVIDENCE.md.

Local CSV validation, 58 Python tests, 16 C++03 programs and the
ASan/UBSan native presentation fixture passed. The standalone
compiled VC7 probe passed Unicorn in default and opt-in modes.
All eight jobs in
[CI 50356120152](https://github.com/snake0192/Open-BFME-1/actions/runs/50356120152)
passed on package commit 592215c5ce8ca887742909408bd2bc96ea510447.
[0.26-dev Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50356120152/artifacts/17254855771).
GitHub ZIP SHA-256
`5f427120d1b2962acfcbda8d3ab9ab563de63e91ed8ed1ca030ea2f5cca5a905`.
The workspace ZIP download returned HTTP 403. The one-shot BFME test
on Windows hardware is pending.

## 0.25-dev driver qualification

Alex's 0.24 Windows session reported 9,728 updates and 9,727 successful
EndScene/Present pairs with matching identities, 30.2566 Hz updates,
5.028–5.041 Hz logic and animation at 998–999 ms/s. Exit code 0 with
no reported faults or observed reset requests. Draw/update/Present
p95 were 3.3563/8.4295/0.071 ms and median limiter wait was 29.653 ms.
Reported raw SHA-256:
`1E48F0FB635C0E3D750D8E452446FD0E47F1FE31CE356C2ED41F3D9EB525F64C`.
The 0.26 follow-up retrieved both attachments and independently
recomputed the hash and all 9,727 EndScene/Present identity matches.
The trace covers normal presentation and carries no evidence of Reset
recovery or of complete 60-FPS frame-service time.

The replay host now requires explicit pre-transition retirement,
confirmed completion in a new epoch, cooperative device state and
overwrite evidence. The package adds a standalone D3D9 probe for a
real-driver test of image replay, overwrite and reset. The fixture
does not attach to BFME. No extra gameplay frames or launcher modes
were enabled. Research Report 06 was received in the 0.26 follow-up.

Local CSV validation, 58 Python tests, 16 C++03 programs and the
ASan/UBSan native presentation fixture passed. The first run
50349965043 built the staged package but failed at the probe build.
The standalone x86 SDK build and final assembly passed in all eight
jobs of [CI 50352085428](https://github.com/snake0192/Open-BFME-1/actions/runs/50352085428)
on package commit 604cb9325b496fbc4061548d684fece4f92c42a6, including i386,
sanitizers and Windows launcher tests. Real D3D9 execution is pending.

[0.25-dev Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50352085428/artifacts/17252531367).
GitHub ZIP SHA-256
`d6b2b6aeb421f7a705551d8858d961786dc64c07d99ed771f0515188b12a37f9`.
The workspace download returned HTTP 403. The artifact includes the
updated manifest and per-file SHA256SUMS.txt.

## 0.24-dev native evidence and renderer qualification

Reference a21b066dfc62aaf444d0193fd74994c86fcd84e5, all seven jobs
passed in [CI 50332827761](https://github.com/snake0192/Open-BFME-1/actions/runs/50332827761).
This build exposes actual D3D9 EndScene HRESULTs and same-device
correlation in the existing diagnostics. Dormant replay now checks
the COM swap-chain configuration. The camera fixture covers legitimate
and foreign slot overwrites with an explicit quiescence requirement.
See RENDER_EVIDENCE.md for the call graph and remaining live gates.

Locally, CSV validation, 58 Python tests, 16 C++03 test programs and
the ASan/UBSan native presentation fixture passed. The first package
run 50340709085 failed when Unicorn reused the translated version of a
fixture stub whose return instruction bytes were rewritten between
updates. Distinct return stubs fixed the regression. The compiled
MSVC 7.1 probe also passed the corrected Unicorn test locally using
Wibo and a GNU PE link for the standalone probe.

All seven jobs passed for package commit
cdcefb19046397774e1dc9cb2ea0684ce7b15ee3 in
[CI 50342876582](https://github.com/snake0192/Open-BFME-1/actions/runs/50342876582),
including i386, sanitizers, compiled-payload Unicorn and Windows launcher.
[0.24-dev Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50342876582/artifacts/17248121770).
GitHub ZIP SHA-256
`45faa92123130f8e74a805381f03b3f0484047158d466b5bfea9f7086ca1ab6e`.
The CI package contains its manifest and internal checksum list.
The workspace download returned HTTP 403. Alex subsequently reported
the 0.24 Windows game session summarized above.

## 0.23-dev BFME event adapter

Reference 177d7b2355629c80a8d068694b902550639fd1d9 passed all seven jobs
in [CI 50323661526](https://github.com/snake0192/Open-BFME-1/actions/runs/50323661526).
The new replay host connects normal-update identity, pre/post Present,
the stock wait and pre-retirement events to the COM backend in native
fixtures. It does not install callbacks into BFME. The Windows package
continues to expose the existing launcher and diagnosis functions.
See RENDER_EVIDENCE.md for raw binary pins and the proof still required
for safe capture, overwrite and reset retirement.
Local CSV validation, 58 Python tests, 16 C++03 programs and the
ASan/UBSan replay fixture passed. The local i386 build lacks the
multilib C++ headers. The CI job provisions and checks that toolchain.

All seven jobs passed for package commit
5d4a461044363c51438e84d35f2c6ee768c0584d in
[CI 50330691462](https://github.com/snake0192/Open-BFME-1/actions/runs/50330691462),
including the native i386 fixture, sanitizers, compiled payload and
Windows launcher tests. The
[0.23-dev Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50330691462/artifacts/17241964415)
has GitHub artifact ZIP SHA-256
`c0448574e8bb102d644c875ee191e5b4b556b7704c51c105a1410c9bec39e2c9`.
The workflow produced its internal manifest and SHA256SUMS.txt.
An independent ZIP download from the workspace returned HTTP 403.


## 0.22-dev native presentation backends

Reference 5d562294e87088c9f2e1498750fdb819a7434158. The 0.21 Windows
measurements supply the pending 0.19/0.20 diagnosis evidence.
RENDER_EVIDENCE.md records the user-reported metrics and raw-data hashes.
No independent trace replay or subjective stability result is available.

977fc00142 adds a persistent native camera-slot component with a
pinned x86 Clone/ref/transform ABI and a separate D3D9 identical-image
backend. The latter uses saved pixels instead of replaying the world
scene. Both are offline candidates. Neither has a BFME runtime host
or launcher switch. Existing diagnostics remain usable, with no
simulation or clock changes. The first live blocker is proof of safe
back-buffer copy, presentation and release/reset boundaries.

Local CSV, 57 Python tests, 16 C++03 programs and five ASan/UBSan
fixtures passed. Verification run
[50321542484](https://github.com/snake0192/Open-BFME-1/actions/runs/50321542484). All seven jobs passed, including
32-bit native, sanitizer, Wine packaging and Windows launcher checks.
[0.22-dev Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50321542484/artifacts/17239190282).
GitHub artifact ZIP SHA-256:
`a95f61f55664211abad6d3ff9510c3437b054c8357a9162fe720c2d25784211d`.
The runner created an internal SHA256SUMS.txt. The workspace received HTTP
403 when fetching the archived ZIP for independent checksum verification.

## 0.21-dev presentation camera transaction

Reference c70f80979baaaf7fa45fd20d42178ceae89b7c03. The 0.20
Windows acceptance remains open. 7a9403fb12 implements an offline
camera transaction over the existing pipeline and leases. a47a30a8e0
adds separate draw/Present deadline reserves and a native clone
setter fixture. Neither change installs a live callback. Native
fixtures verify the retail clone allocation, copy, cache behavior
and return contract. The mock backend tests camera restoration,
evidence gating, rollback and old-epoch retirement. RENDER_EVIDENCE.md
identifies the renderer binding and the remaining native proof.

The package inherits 0.20 runtime diagnostics and includes a bounded
compressed W3D header reader fix. There is no visible gameplay change.
Local checks include CSV, 56 Python tests, 15 C++03 programs and four
ASan/UBSan fixtures. All seven jobs passed for
a47a30a8e06e19230543d5fc69f3d0f8517435e5 in
[CI 50315311994](https://github.com/snake0192/Open-BFME-1/actions/runs/50315311994),
including the native x86 fixture, i386/sanitized camera transaction and
Windows launcher tests. The
[0.21-dev package](https://github.com/snake0192/Open-BFME-1/actions/runs/50315311994/artifacts/17235218392)
has archive SHA-256 129e2454212576f7bc9952c42adb89ef88ef41bcecfee91323ad188bc69bd9cf.
No live 0.21 Windows results are available.

## 0.20-dev normal-frame diagnostics checkpoint

Reference 9cc079410791a34b62f838127ab2efb12afb1a83, green
[CI 50158398387](https://github.com/snake0192/Open-BFME-1/actions/runs/50158398387).
0.18 remains the latest in-game Windows evidence. The archived 0.19
comparison remains available and does not require a separate routine
test because 0.20 inherits its limiter probe.

725a0cff9b adds normal-frame inner Display Draw and Cleanup wall
times, camera transform/viewport sampling and native reset-request
counts. The optional JSONL/launcher/PresentMon correlator checks
PID, executable hash, process start, QPC and exact capture files.
02e64281a2 moves the camera site after the existing HorPlus hook.
56aa367938 adds bounded W3D animation header reads to the local
BIG/INI asset inventory and CSV integrity checks. No extra visual
pass, live camera substitution, global clock mutation or resource
lease is enabled. The native integration decision and clock audit
are in RENDER_EVIDENCE.md. The asset scope is in GRAPHICS_EVIDENCE.md.

Local CSV validation, 55 Python tests, 14 C++03 programs, three
ASan/UBSan fixtures and PowerShell parsing passed. All seven jobs passed for
02e64281a26b7ccd8a216095138b8c8c1c39b6f7 in
[CI 50241807062](https://github.com/snake0192/Open-BFME-1/actions/runs/50241807062),
including compiled detours, native i386, Windows launcher and the
BIG/W3D and pairing fixtures. The compiled synthetic session emitted
one Draw envelope, 126 Cleanup spans and one camera pose, and
retained startup and wait-loop checks.
The [0.20-dev package](https://github.com/snake0192/Open-BFME-1/actions/runs/50241807062/artifacts/17202324037)
has archive SHA-256 92a20f95712cd9ea768c59d131fdfb1f0b708703ddf1002321f7372920cd4ab8.
No live 0.20 Windows results are available.

## 0.19-dev limiter timing checkpoint

Reference fb9667e7dc6d7088bdaa2d14dfa8bbd8b1d40900, verified by
[CI 50150696221](https://github.com/snake0192/Open-BFME-1/actions/runs/50150696221).
Alex reported all eight 0.18 Windows checks passed, including startup
video toggle, persistence and preserved campaign videos. F-01 is
closed. The native timings and PresentMon A/B summaries are recorded as
user reports in RENDER_EVIDENCE.md.

0d1f64d7d6 adds owner-thread timing for the original limiter loop at
6bf4a–6bf6b, separated from engine update and nested Present durations.
The compiled test drives two native loop iterations and an already-due
bypass. The camera and scene review identifies why the renderer cannot
yet be called safely inside the wait. No extra frame, clocks, native
camera substitution or live resource lease is enabled.

Local checks passed CSV validation, 51 Python tests, 14 C++03
executables and three ASan/UBSan fixtures. All seven jobs passed for
0d1f64d7d64fd9512706cfe4d2f0c2145f6cf756 in
[CI 50156155825](https://github.com/snake0192/Open-BFME-1/actions/runs/50156155825),
including native i386, compiled wait-loop and startup-video fixtures,
and Windows launcher tests. The
[0.19-dev Windows diagnostic package](https://github.com/snake0192/Open-BFME-1/actions/runs/50156155825/artifacts/17163742128)
has archive SHA-256 cf9be817381aa581aa4b00ef681f5d46dc8c3020d5d835f785856e82c22092be.
Real Windows wait-loop measurement remains pending.

## 0.18-dev startup and native Present diagnostics

Reference `94baa9629176d7956d00a08ab29e390a79cd52da`. Alex's Windows
run confirmed the 0.17.1 payload and 5246 accepted End_Scene spans.
RENDER_EVIDENCE.md records the user-reported timings and test results.

`9d4de23270` adds a persisted startup-video switch at the native
startup-only movie decision, a child Present observer, optional
PresentMon CSV capture and a Windows package manifest. The shared
command-line source's release quickstart retains the logo and
changes shell settings. The pinned workshop EXE has no matching
quickstart, nologo or nosizzle argument string. The gate uses the existing
skip branch so menu progression and all other video entry points
remain native. Present duration is nested under End_Scene rather
than added to it. Draw, standalone Cleanup and camera interventions
remain gated. See GRAPHICS_EVIDENCE.md for the two campaign probes.

Local validation includes 50 scheduler/diagnostic Python tests,
14 C++03 programs, three sanitized C++ fixtures and PowerShell
parser/settings checks. The build fixture exercises the compiled
startup switch and Present detours with synthetic device/OS calls.
Both native startup branches and SIMD preservation also passed in a
local Unicorn check. `4566cc10de` records PID and QPC endpoints so
the capture sidecar and native report can be matched.
All seven jobs passed for
`4566cc10dec902e7b3c1e9cb91f4d237c117f92e` in
[CI 50148510017](https://github.com/snake0192/Open-BFME-1/actions/runs/50148510017).
The compiled fixture verified both startup branches, 126 parent
spans and 126 Present child spans with a synthetic device HRESULT.
The [0.18-dev Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50148510017/artifacts/17160869074)
has archive SHA-256 `feeab7d2680214710c543235a90c25cffc6c28f25f3d4ed0db72ccbd8649a460`.
The actual Windows start, campaign movie and live PresentMon capture
still require the test in NEXT_STEPS.md.

## 0.17.1-dev diagnosis correction

Alex's 0.17 Windows test completed normally and recorded zero
End_Scene spans across 7424 update measurements. See RENDER_EVIDENCE.md
for the exact timing summary and the reproduced launcher/EXE mismatch.
`29a98d1619` adds the diagnostic EXE/package hash comparison, payload
identification and bounded observer counters. `63b25d15fb` adds a
compiled payload-to-report fixture. The real Windows failure remains
unattributed until the matching EXE and raw event counters can be
checked.

Local ledger, 49 Python tests, 14 C++03 programs and three sanitized
C++ fixtures passed. PowerShell syntax and a stale/current EXE test
passed locally. All seven jobs passed for
`63b25d15fb66a184904a7f4e685556e73968792a` in
[CI 50141986793](https://github.com/snake0192/Open-BFME-1/actions/runs/50141986793).
The compiled fixture produced 126 accepted spans in 128 synthetic
updates and accounted for off-context calls. The
[0.17.1-dev Windows diagnostic package](https://github.com/snake0192/Open-BFME-1/actions/runs/50141986793/artifacts/17157827663)
has archive SHA-256 `2c04e84e5ca9379f949ba849c7bd1d42f07a62099da4b192fb30e1c8afdefc97`.

## 0.17-dev Windows evidence checkpoint

Alex reported three successful practical Windows sessions, two on
0.11-dev and one on 0.16-dev. Observed eligible update rates range
from 30.2174 to 30.3066 Hz. Per-session values, metric definitions and
the attachment verification status are recorded in
[RENDER_EVIDENCE.md](mods/experiments/fps-scheduler/RENDER_EVIDENCE.md#017-dev-windows-cadence-observations).
The sessions provide cadence evidence without a controlled performance
comparison, measured FPS or GPU attribution. This checkpoint changes
the evidence documentation only.

The reference commit is `b7105d54f487f59a44569e6533aad46cd136cd0d`.
All seven jobs passed for it in
[CI 50077243535](https://github.com/snake0192/Open-BFME-1/actions/runs/50077243535).
Local ledger validation and 45 Python tests passed for this checkpoint.

## 0.17-dev native diagnostic implementation

`129eb2ebd15483309043176870f4054ebf64e628` adds owner-thread timing
around the existing native End_Scene call. Reports include call durations
and flip-request coverage. JSONL includes update sequence, native frame
stamp and raw return EAX. The callbacks write only bounded in-memory
records. Normal cadence batch output persists them. The diagnostic
leaves the native clock and original render instructions in place.
Unicorn tests cover original CALL/return address, flags, stack, registers,
floating-point/SSE state and LastErrorValue. `a1e394a431` tests three
original Cleanup helpers. `0b48fabf2a` validates the flip request using
the byte tested by End_Scene.

Local ledger, 48 scheduler/diagnostic Python tests, 14 C++03 programs,
and ASan/UBSan for three lifetime/pipeline fixtures passed. The local
host lacks C++ multilib headers, rejects native i386 ELF fixtures,
and has no Wine. The headless tests do not exercise a Windows game
or graphics driver. All seven jobs passed for
`0b48fabf2ae8f19991c38f23ec4da68522e053db`, including native i386,
sanitizers, build and Windows launcher in
[50135888798](https://github.com/snake0192/Open-BFME-1/actions/runs/50135888798).
The [0.17-dev Windows diagnostic package](https://github.com/snake0192/Open-BFME-1/actions/runs/50135888798/artifacts/17152674451)
has archive SHA-256 `39f879ed29c79c98f1b40c2f9080fddec419fb2df47cedf640b9d8e214db9dcb`.

The complete render tail is observable at this boundary. Individual
Draw, Present and Cleanup durations, native lease release and camera
state writes remain gated. RENDER_EVIDENCE.md documents the verified
paths, PresentMon/ETW test and the original assets needed to isolate
Aragorn's animation issue.

## 0.16-dev Windows diagnostic checkpoint

Base `f5ee68a32ccd0e8e36888777f65919a101f2abc5`. Changes
`66b811678528d62f0a6cde2f8a4118fbeba1e056` and
`694fdca9a25907a4150d2cb258e4fd994919e494` add original-byte
Present failure and Cleanup fixtures, pin HLod child ownership edges,
and support reclaiming drained epoch metadata. The 10,000-epoch
integration fixture uses a mock platform. The Windows launcher reports
cadence evidence and keeps up to five reports with their raw logs. The
analyzer can combine the cadence data with separate paired frame input.

Local checks passed CSV validation, 45 Python tests, 14 C++03
executables, ASan/UBSan for scale, pipeline and lease registry, and
PowerShell parser validation. Local i386 compilation lacks multilib
headers. The full launcher fixture requires a hash-pinned control build
from CI because the local cached control is a different executable
and the host has no Wine build runtime.

All seven jobs passed, including Windows launcher and native i386 checks, in [50074669738](https://github.com/snake0192/Open-BFME-1/actions/runs/50074669738).
The [0.16-dev Windows diagnostic package](https://github.com/snake0192/Open-BFME-1/actions/runs/50074669738/artifacts/17128116328)
has archive SHA-256 `58e27c23982f67c333397811e75ccd3b182b59c7761bcf4fec69ffa7244ca811`.

Native factory identities for specific shipped objects, real device
teardown and exception-path observer safety still need evidence. The
first Windows test remains an isolated normal-update cadence capture.
The [0.11-dev comparison package](https://github.com/snake0192/Open-BFME-1/actions/runs/50019185303/artifacts/17100026666)
is available. See RENDER_EVIDENCE.md for the decision matrix.

## 0.15-dev native boundary follow-up

Reference 333f9dcc3d88515be68c92b22e5ef2cf2832a7d5. Pinned Drawable
constructor rows and scene removal evidence. Added a bounded lease
registry exercised through SnapshotPublication with mock native references.
Present and part of Cleanup have original-byte ABI fixtures.
Windows lifetime verification and separate stage hooks are still pending.
The package includes the paired frame-budget analyzer and the existing
update timing probe. See RENDER_EVIDENCE.md for the blocked live paths.
Local checks passed CSV, 41 Python tests, fourteen C++03 programs,
and ASan/UBSan on the lease registry test.

All seven jobs in [CI 50070889028](https://github.com/snake0192/Open-BFME-1/actions/runs/50070889028)
passed for `7794464bb16dcbbdc8a0dcbf6d47331b353d7d37`, including native
32-bit and sanitizer tests. The
[0.15-dev diagnostic package](https://github.com/snake0192/Open-BFME-1/actions/runs/50070889028/artifacts/17125786985)
has ZIP SHA-256 `01b27ae41e4c6b186d06423378e9427c8fa5e041e9f414d11c5afc7bb71182f1`.
No interactive Windows measurement is available at this checkpoint.

## 0.14-dev architecture consolidation

Reference 5b9e651dfaf03d7cc229c336a053c07180784422. The audit disposition
for F-01 through F-15 is recorded in RENDER_EVIDENCE.md. Snapshot storage
uses one initialization allocation, immediate rollback and owner/epoch
retirement. NormalFramePipeline joins snapshot validity, SingleLoop,
timing records and animation credit without installing a live path.
Its 4,000-frame fixture covers reset, loss, destroyed identity, failed
pins and overshoot. Local CSV, 38 Python tests and thirteen C++03
executables passed. ASan/UBSan ran for the scale and pipeline fixtures.
Local -m32 lacks C++ multilib headers. A dedicated CI job installs them.

All seven jobs in [CI 50066700053](https://github.com/snake0192/Open-BFME-1/actions/runs/50066700053)
passed for `2db131e55d787cc6c4f4c256fb102b952b387105`, including native
32-bit and ASan/UBSan tests. The
[diagnostic package](https://github.com/snake0192/Open-BFME-1/actions/runs/50066700053/artifacts/17124097287)
has ZIP SHA-256 `b35083b6ff6e78cde467f2625103376b2bd823a325c9bb073e14281e322b22bf`.
It retains the 0.13-dev launcher label and has no new live rendering path.

On the local x86-64 compiler, sizeof the 4096-entry store changed from
1,474,624 to 40 bytes. Buffer memory moved out of the object.
The local optimized scale fixture measured 294 us mean clone/cancel
at 4096 synthetic entries. Results depend on host and mock pin costs.


## Snapshot performance and renderer counters

Report 04 prompted a bounded compressed binary trie for ID lookup.
For fixed 32-bit IDs, append and erase are worst-case O(32) index
operations, begin(true) is O(32n), and cancel is O(n). Space is O(capacity)
with at most capacity minus one reachable branches per buffer. The
index uses 12 bytes per allocated branch slot and no heap allocation.
Pin failures cancel all staged leases immediately and preserve the
published snapshot.

A local g++ -O2 benchmark with mock pins measured mean clone plus cancel
over 100 iterations. In object-count order 100, 500, 1000, 2000, 4096,
the old implementation took 2.9, 56.9, 215.2, 944.1 and 3893.7 us and the
new one took 3.5, 28.8, 62.5, 151.9 and 379.6 us. This is a local CPU
fixture with constant-cost mock pins. It gives no Windows renderer or
GPU performance estimate.

The binary inspector verifies six native statistics counters and the
x86 D3D9 loader. The reversible DXVK A/B plan and the pending live ABI
checks are in RENDER_EVIDENCE.md.

Local verification passed the CSV check, 38 Python tests and twelve
C++03 executables. The scale fixture also passed AddressSanitizer and
UndefinedBehaviorSanitizer. All six jobs passed for
`9f1e63c876e37e4641517bb346b3af92617d1a46` in
[CI 50056526409](https://github.com/snake0192/Open-BFME-1/actions/runs/50056526409).
The previous run 50054707773 was superseded and cancelled. The new
[renderer evidence artifact](https://github.com/snake0192/Open-BFME-1/actions/runs/50056526409/artifacts/17118027945)
includes the counter report. Windows runtime measurement remains pending.


## 0.13-dev engine handoff follow-up

Reference fad470ec3a46cd81cdf52b626d884a7a48f25ed6. Added an offline
owner-thread snapshot adapter with explicit close/open device epochs and
invalidation of staged and published data. Added fixed-storage timing for
Draw, Present, Cleanup and Snapshot. A Unicorn test exercises the actual
clear-IK dispatch body with synthetic receivers. The renderer lifetime
audit now includes the Drawable and default draw destructors.

Local verification passed the CSV check, original-image inspector, 37
Python tests and eleven C++03 executables. See RENDER_EVIDENCE.md for
runtime evidence still required. No live hooks were installed and the
0.11-dev comparison package remains available.

## 0.13-dev owned snapshots and sync accounting

Based on e31acf1f9e188151f0c854a24a5ace18956e8453 and Gemini report 03.
The scheduler handles a disabled limiter and requires a fresh generation
after device recovery. The early interpolation API rejects phase 6.
The owned snapshot store and sync-credit detour are offline components.
The original frame length and the native Windows game path remain intact.
See RENDER_EVIDENCE.md for pinned addresses and unresolved ABI, renderer
lifetime and interpolation cases. Windows performance data is pending.

Local verification passed the CSV check, 36 Python tests, nine C++03
executables and the PowerShell launcher fixture. All six CI jobs passed
for `104e03b5687b1490096b2a1a3bed97045f218f53` in
[run 50047272465](https://github.com/snake0192/Open-BFME-1/actions/runs/50047272465).
The [Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50047272465/artifacts/17114710330)
has ZIP SHA-256 `fd43145c136b4da0c6c38d6e8221f4cb3adedf4e5a538b6cf52f19f59e3bab5f`.
The original 0.11 comparison remains linked below. No interactive 0.13
Windows measurements were available at handoff.

## 0.12-dev scheduler and binary audit

Based on 3dd793042ddcb5d58f6090fe507e19b175c5bd3a and Gemini report 02.
The scheduler now separates missed deadlines, transient skips and
latched invariant faults. Late offers are capped at 70 percent of the
native interval. The allowlist has one source of truth and keeps retail
mutations out of extra passes. The launcher probes py.exe and python.exe
for Python 3 and captures analyzer stderr. The offline model and binary
checks do not enable a live path.

Local checks passed CSV, 36 Python tests, seven C++03 executables and
the PowerShell fixture. All six jobs passed for
`ccfc6586d12b68850eeaa83bf0f9d41fb4355859` in
[CI 50024488248](https://github.com/snake0192/Open-BFME-1/actions/runs/50024488248).
The [0.12 Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50024488248/artifacts/17102541525)
has ZIP SHA-256 `cf1ab6bcdab17d84fdf4a695dddbf185e84a8038526266385539e00a28d84ab8`.
The original 0.11 comparison is recorded below. The interactive Windows
run and measurements are still pending.


## 0.11-dev measurement and architecture

The launcher bundles the Python cadence analyzer. It pairs update spans
with ticks, validates order and thread, calculates nearest-rank p50, p95,
p99 and maximum, and derives the eligible interval-weighted update rate.
Python 3 via py.exe is required for analysis. On an analysis failure the
launcher retains the raw log beside the report. Windows runtime data still
needs collection. A synthetic 38 Hz interleaved fixture verifies the
parser without assuming a measured retail rate.

The Gemini report was checked against GameEngineUpdate, FramePacing,
BfmeCalc919G and W3DDisplayDraw. See RENDER_EVIDENCE.md for verified
dependencies and unresolved ownership. The isolated SingleLoop now
models snapshot-only presentation against the original deadline without
duplicating authoritative work. Extra engine rendering remains disabled.

Local verification passed CSV, 32 Python tests, six C++03 executables and
the PowerShell launcher fixture. All six jobs passed for
`9935b19106400754e3b85337df6ecbb00fb0f6ef` in
[CI 50019185303](https://github.com/snake0192/Open-BFME-1/actions/runs/50019185303).
The [Windows package](https://github.com/snake0192/Open-BFME-1/actions/runs/50019185303/artifacts/17100026666)
has ZIP SHA-256 `da1996341f5729c4d7222db1c9eed50820626e8bb7d288f8ca9cd1650e33b53f`.
The interactive game and launcher diagnosis flow still need Windows data.

## Graphical 0.10 launcher

Local PowerShell 7 and Windows PowerShell in CI passed the launcher fixture.
All six jobs passed for source 07d1145329 in
[run 50012372259](https://github.com/snake0192/Open-BFME-1/actions/runs/50012372259).
The [launcher package](https://github.com/snake0192/Open-BFME-1/actions/runs/50012372259/artifacts/17096302870)
has ZIP SHA-256 `05fc729dd9112d0165a2f474742e6f08ca823be13fb49880fb79fb7557b9e1f9`.
The fixture covers settings replacement, import, package install and
update, rollback retention, tamper rejection, five report retention and
symbolic link or junction rejection.

The launcher imports one verified source copy and uses it on later starts.
It installs updates from an extracted package and stores the previous two
payload files for recovery. The game still uses the active Windows profile.
External 0.9-dev folders require provenance before deletion. Interactive
WinForms and game runtime verification still require a Windows session.

## Launcher and timing follow-up

Base c784e17d2b, CI 49871013570 reported successful. Update spans now
flush in the same 128-sample batches as cadence ticks. The final partial
batch can be lost when the process exits. The Windows preparation script
verifies the package payload before copying and verifies the installed
copy again. Play-Modern010.cmd prepares, launches and summarizes a fresh
cadence log. Options selected through the resolution assistant are
restored after exit. The game still uses the active Windows profile.
Use a dedicated Windows test profile with copied saves to isolate game
writes. The launcher backs up that profile before starting the game.

Local validation passed check_csv, 31 Python tests and five C++03 programs.
The staged CI now includes a PowerShell preparation fixture for backup,
installation and tampered payload rejection. This checkout lacks PowerShell
and GitHub credentials. A new artifact and Windows behavior are unverified.

## 0.10-dev integration work

Graphics comparison C completed successfully on Gondor farm, 1920×1080,
100% scaling, exit 0 and expected EXE hash. The same camera-independent
white line persists. GUI and mouse alignment were correct. The user
explicitly deferred this graphics issue.

presentation_session.h connects the cadence scheduler, original limiter
window and render controller in an offline 30/60 presentation model.
Resource or context loss, clock faults and overload latch fallback and
clear the marker. It never dispatches the scheduler's simulation count
to the engine. Tests cover a 60 Hz opportunity, resource loss while active,
latched fallback, 30 Hz cadence, unsupported rates and a long clock gap.
Local verification passed 31 Python tests and five C++03 executables.
CI integration was added for Linux and Windows.

Remaining work includes a live sample producer with proven ABI and
resource lifetime, measured cleanup cost, and a 0.10 Windows launcher
bundle with backup and diagnostic reporting. These dependencies still
prevent activating an extra render path. The current executable remains
the previously verified dormant candidate.

## Gondor farm and renderer diagnostics

The Windows A/B result remains the latest runtime evidence. Both variants
showed the white line at 1920×1080 with aligned GUI input. The immediate
build path and dozer completion have different radar behavior. The exact
farm producer and the affected pixels remain unconfirmed. See
[GRAPHICS_EVIDENCE.md](mods/experiments/fps-scheduler/GRAPHICS_EVIDENCE.md).

The staged workflow prepares a third comparison using the existing
hash-checked distribution without Hor+. GUI fixtures now cover
edge-anchored HUD bounds at four resolutions. The offline normal-frame
observer records ownership, ordered timestamps, display events and
visibility, disposal and terrain counters. It bounds retained samples,
counts losses and records the longest sampled cleanup. A live producer
and measured cleanup budget are still required. Renderer activation
remains disabled.

Local checks passed for the reconstruction CSV, 31 Python tests and four
C++03 test executables. All five jobs in
[staged CI 49861186957](https://github.com/snake0192/Open-BFME-1/actions/runs/49861186957)
passed for commit `180f2dd120`. The no-Hor+ comparison archive was uploaded
as artifact 17030333575. Its executable matches the pinned distribution
SHA-256 `9af8b6219ec8037363918f712ac66f34d1f60f3de7897d0f23571fd6ac0e1faa`.
The comparison still needs a Windows observation.

## Graphics and renderer checkpoint · 2026-12-16

Alex reported a successful Windows 10.0.26300.0 run of the dormant 0.9-dev
candidate from `356b951862f595f5e38ec4f23edad0847ca3b49d`. All eight sections
passed with exit 0, including German campaign, save/load, timing and Alt+Tab.
A brief white line at building completion and unsuitable widescreen GUI
remain open. Subsequent A/B test: both expected EXE hashes, exit 0, Gondor farm, 1920×1080, 100% scaling, same screen-relative white line in both. Map unknown; precise region and pixel evidence unverified. Both report correct mouse alignment and no distortion/offset. See GRAPHICS_EVIDENCE.md for clip references. No rollback indicated by this comparison.

[Staged CI 49852215093](https://github.com/snake0192/Open-BFME-1/actions/runs/49852215093)
passed all five jobs for `7d864ec3efe006d6ed876157ceef6f41bc0b83c6`.
Both the rebuilt EXE and its generated manifest match the reported SHA-256
`d5960dc0166f04d6e296056c5f3e44cdb57cdb479d640fd51ba27b7d626dd8bf`.
The original archive remained inaccessible here (HTTP 403). The rebuild
checked twelve unchanged graphics ranges in retail, control and candidate
and verified the complete candidate delta. The [targeted comparison](mods/experiments/fps-scheduler/WINDOWS_GRAPHICS_AB.md)
links both artifacts. The existing matching B copy can be reused.

Commit `42363ffccdcd5ff3b436886e35d448c8cfc1f241` extends the offline
checks. Locally check_csv, 29 Python tests, three inspection scripts and
four C++03 programs passed, including a run with undefined behavior checks.
See [graphics evidence](mods/experiments/fps-scheduler/GRAPHICS_EVIDENCE.md).
One local construction path selects PingGeneric. No captured frame yet
ties it to the line. Retail APT scales axes independently. A synthetic
tall minimap exposes a Y mismatch, with no evidence yet for that widget
shape in the affected game. No live graphics fix or extra pass was enabled.

The display inspector checks 112 static path signatures. Device failure
can still reach terrain work. The controller model requires fresh snapshot
identity, thread ownership, FP support, UI and resource evidence and a
separate cleanup reserve. These remain unverified in a live renderer.

## Earlier checkpoints

| Commit | Change |
| --- | --- |
| `140008e9bf` | Added x87, XMM and MXCSR preservation around the optional callback and emulated both terrain call boundaries. |
| `618360b630` | Made unknown scene state deny extra passes and added deadline checks and counters to the controller model. |
| `356b951862` | Consolidated push checks and verified the complete candidate against the control. This is the Windows test source. |
| `4f8fd279ec` | Added render evidence and Windows instructions. Only documentation changed. |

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
One writing agent at a time. Check for an active writer before resuming. Before editing, fetch current branch, inspect latest commits and CI, read AGENTS.md and NEXT_STEPS.md. Do not overwrite newer work or push to master. Update this file with actual source SHA, CI run links, tests, limitations and next task before handing back. Never claim unrun tests. Keep stable distribution and baseline untouched. No upstream PRs, no untested release, no active extra frames until evidence supports safety.

## Live update timing preparation

The cadence probe now brackets the verified normal update call at 6bc2b
and its return at 6bc39. Both callbacks are cdecl shim callbacks. QPC and
GetCurrentThreadId come from the existing verified import table. Reentry,
thread change, counter failure or reversed time disables sampling. The
reported span includes the complete update, so render and disposal need
separate verified boundaries. The probe still writes buffered cadence
records and synchronous span records, whose logging overhead requires
measurement under Windows.

Prepare-Modern010.ps1 creates a separate installation copy and profile
backup after checking the known source hash and rejecting reparse points.
It can invoke the existing resolution assistant and writes a JSON report.
The 60 option rejects activation pending safety evidence. The CI package
contains a separate diagnostic EXE. The preparation script currently accepts
the existing verified source EXEs and does not install this diagnostic EXE
automatically. Live runtime and backup recovery require Windows validation.
