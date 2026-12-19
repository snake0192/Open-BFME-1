## 0.31 independent qualification

- `0x6BEF7–0x6BF15` computes the native limit from `[EBX+8]`,
  `[0x12A72A4]` and the integer pointed to by `[0x12A7244]`. At
  `0x6BF42` ESI holds the result, the displaced instruction stores EDX,
  and the following JAE uses the existing comparison flags. Mode 1
  delays against this dynamic limit. Mode 2 bypasses nonstandard timing.
- The six installed 065 hooks cover filter initialisation, terrain, the
  successful reset tail, two glow initialisers and shadow reacquisition.
  The water site `0x7A3B28` keeps its retail instructions. The installed-PE
  fixture covers stages 0–7, cap clamping, terrain filtering, the reset
  compare and selected allocation inputs. It does not exercise a GPU.
- Shadow reacquisition reads the index capacity at `0x7B983D` and branches
  around vertex creation when VA `0x01306F1C` is non-null. Enlarging the
  global bound in that case would mismatch the live allocation. Dynamic
  mesh rollover uses the same globals. Index16 can represent the expanded
  16,384 vertices. Driver allocation and reset re-acquisition remain
  Windows checks.
- Retail highlight init reads the current CU size into the object and uses
  it for both textures. This establishes allocation dimensions, with shader
  sampling, viewport matching and complete reset coverage still open.
- 066 reset updates only PresentationInterval. Windows style/position changes
  stay in the window/device-setup hooks. 067 gates the interactive mutations
  on the game mode and the concrete UI, client, window manager and view
  fields. Pointer matching prevents writing a backup into a different object.
  Address reuse, pause behavior, culling and accurate picking need runtime
  evidence. Native ScrollFactor and optional fine scaling both contribute.
- 069 executes both ANSI and UTF-16 profile-leaf detours in the installed
  PE fixture. The launcher uses the same leaf. PowerShell verifies delta
  installation, tampering, profile import and rollback. Real Windows
  gameplay and driver behavior have separate acceptance criteria.

# BFME Modern 0.9-dev render boundaries

Reproduce from the repository root with Python 3 and tools/requirements.txt.
Run inspect_display_updates.py, inspect_render_calls.py and inspect_limiter.py
under mods/experiments/fps-scheduler. The addresses below are RVAs unless
marked VA. Evidence comes from the hash-checked 1.03 image and the matched
sources in game/GameEngineDevice/Source/W3DDevice/GameClient. The historical
CI archive redirected to a blocked download host, so the reports were
regenerated locally.

## Terrain

| Site | ILT | Body | Observable state |
| --- | --- | --- | --- |
| 71bd4e | 1494d | 71b840 | Fog timing at VA 12f9d80 and 12f9d84, cell writes at 71b950 and 71b978 |
| 727ff7 | e64c | 727a80 | Taint timing at VA 12f9d90 and 12f9d94, dirty list erasure, setShroudLevel at 727bd2 and 727d0d |

The callers at 71bbc0 and 727e00 obtain a surface before interpolation,
push a pointer into the local frame, copy EBP to ECX and write the SEH
state. Both nested functions clean one argument with RET 4. Each caller
then reloads AL from [EBP+35h], tests it, conditionally clears the field
and fills the surface. Both lock, copy and unlock afterward. See
W3DShroudRenderBfme.cpp, W3DTaint.cpp and Rva00727A80TaintInterpolation.cpp.
Keeping the wrappers still repeats draw-origin, filter and surface work.
Skipping interpolation could defer dirty entries and change timing on the
next normal frame. The offline probe checks the call boundary only. It
does not establish that repeating the surrounding work is safe.

## Display and scene

* W3DDisplayRva006EB500.cpp takes a render lock. The device check at
  6eb537 guards camera and particle updates, but terrain follows the
  join. The conditional at 6eb54c skips the camera pair including 755c80
  and still reaches particle update at 6eb565. A device failure alone
  does not prevent the rest of the display body.
* Begin_Render at 6eb60c has failure and suppressed paths. The early UI
  path ends at 6eb66a. The normal path ends at 6eb923. Both pass true.
  Reentry must account for the render lock, early return, device loss,
  couldRender, pause and freeze tests. Never call End_Render blindly.
* UI writes the window lock at offset 38h (6eb702, 6eb737, 6eb774,
  6eb7a8, 6eb7bb). Distinct receivers use slot 1Ch. The normal path
  also calls UI slot 130h conditionally, updates the video panel and
  calls the transition handler at 6eb910. A draw-only UI entry is unknown.
* RTS3DSceneCustomizedRender.cpp checks visibility in the default pass,
  iterates UpdateList, then traverses RenderList with possible deletion.
  The scene update at 71445f differs from particle queueing at 714719.
  Shadow readiness is written at 7146f3. Suppressing On_Frame_Update
  leaves those side effects intact.
* RTS3DSceneFlush.cpp changes device state, clears static sort lists and
  flushes sorting. At 715adf it loads the renderer from VA 134b0e8 and
  at 715ae5 calls 945ed0. That routine performs virtual disposal at
  945f09 and loops at 945f14. Repeating flush may change object lifetimes.
  Skipping it wholesale could leave queued work or stale device state.

## Static paths and model constraints

The display inspector uses display_paths.py to follow forward branches,
merge identical event sequences and check 112 distinct signatures. It
assumes calls return normally and explores both outcomes without proving
that all conditions can coexist. It checks lock pairing, no End_Render on
failed or suppressed entry, and the early, normal and absent UI sequences.
The independent nested sites confirm the visibility call, shadow store,
particle queue, disposal path and both clock stores in the original binary.
These are static observations. No probes write into a running game.

The model accepts only a fresh, monotonically numbered snapshot, on the
owner thread with explicit FX state support, an unlocked UI and pinned
resources. A snapshot change aborts an in-progress scope. The draw policy
excludes visibility recomputation, terrain upload, particle queueing,
scene flush and deletion even with all synthetic evidence set to SAFE.
An alternative presentation route would need to consume prepared data.

## Decision

Keep the callback null, marker zero and terrain experiment offline.
The C++ controller is a model. A normal completion reserves cleanup time.
Checkpoints supply remaining work cost separately. Both must fit strictly
before the next normal deadline. A failed checkpoint latches a fault and requires
the caller to leave scope immediately. Counters do not measure real GPU
time. Before considering a writer, establish immutable visibility and
draw inputs, resource lifetime across flush, device and UI ownership,
and an isolated presentation route. A successful dormant smoke test
cannot prove any of these conditions.

## 0.10 session integration

PresentationSession uses scheduler cadence only for presentation opportunities.
The native engine continues to own simulation. A limiter opportunity must
also satisfy the controller's snapshot and cleanup budget. Context loss
and invalid timing latch fallback and clear the local marker immediately.
The tests supply synthetic evidence. Live ownership, pinned resources and
cleanup timing require a producer before this model can authorize a callback.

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

## 0.11-dev and the Gemini report

| Proposed mechanism | Evidence in this checkout |
| --- | --- |
| Gate the entire normal update on intermediate passes | GameEngineUpdate.cpp runs two subsystems and the client subsystem path before the freeze return and before assigning the new phase and ratio. Calling it with advanceFrame cleared is insufficient. GameEngineFramePacing.cpp still invokes windows and can run radar, client update, messages, audio and network liteupdate. Phase 1 can call full network update and authoritative logic. |
| Reuse native interpolation | BfmeCalc919G.cpp checks the client FrameStamp before reading the interpolation factor. A hit returns the cached matrix. On a miss it checks object age, can rebuild inputs, lerps the matrix, sets the stamp and computes Catmull–Rom translation. A new synthetic stamp alone may therefore cause writes and a rebuild. No proof of immutable snapshot publication was found. |
| Split WW3D time into two increments | W3DDisplayDraw.cpp advances the display clock and calls WW3D::Sync. Animation and terrain tracks read synchronized time. A 16/17 split preserves 33 ms only for that particular interval. The report's 30 Hz assumption still needs measurement. Keep the clock and native ratio intact. |
| Permit scene flush | Bare drawing and presentation are required for an extra frame. The observed RTS3DScene flush also clears lists and disposes resources. Preserve that boundary until a route with independently owned draw data and a measured cleanup cost exists. |

The isolated SingleLoop dry run takes the original interval start and
deadline, uses their midpoint, and offers at most one snapshot presentation
between original updates. The fraction describes elapsed interval time.
It cannot call engine logic, network, client, render or cleanup routines.
The limiter bridge remains a reference. Its adapter now uses the native
limiter's full interval midpoint and the controller only checks completion,
snapshot and remaining budget. This fixes the reported 23 ms midpoint after
a 13 ms normal update in a 33 ms interval. Selection still requires draw
and cleanup to fit before the original deadline.

Live evidence remains pending for snapshot publication and retirement,
camera movement and script timing, UI event and lock transitions,
particle update versus draw, terrain maintenance, shroud and taint clocks,
and device and resource ownership across presentation. The display paths
above establish side effects and explain why the additional pass stays
disabled. Keep the engine ratio, stamp and synchronization clock untouched.

GameLogic.cpp rebuilds Drawable inputs on the first logic phase before its
phase-specific work. BFMERopeDrawableInterpolatedPosition.cpp writes readiness
and endpoint fields from live objects, and a forced rebuild can update model
conditions. Rva0077B3F0.cpp shifts turret endpoints when the ratio equals one.
ParticleSystemManagerUpdate.cpp can delete a system during update.
W3DViewUpdateBfme.cpp mutates zoom and derives a camera transform before
dispatching visible drawables. These call sites establish ordering and
mutation risks without proving a standalone immutable render snapshot.

## 0.12-dev phase boundaries

The supplied second Gemini report identifies the late drawable traversal
in W3DView::update. The pinned image confirms the frame-time subtraction
at 745074, zero-delta exit at 74507f and frustum dispatch at 7450cf.
A direct jump to that suffix would need the original stack and register
state, including ESI and EBP. Skipping all updateViews also skips this
dispatch. Pose synchronization, health bars and banners still require
their own side-effect audit before splitting this routine.

The pinned cache compares the client stamp at 41cee8 and branches at
41ceee. The rebuild flag is read at 41cf9c, the call through 34c3e starts
at 41cfaa, and 41cffe writes the stamp. The early age path can still copy
a transform. A guard around one rebuild alone would leave other writes.
The Win32 clock read/add/store starts at 6f4127. Unicorn checks these
instruction slices, including unsigned clock wrap, under synthetic state.
The overlay counter really decrements at 40eebb. The world-animation
store at 43f70b, draw post-effect dispatch at 73e184 and indirect UI calls
are identified as candidates. Their complete effect and register lifetimes
remain open. The inspector records their calls and does not infer a live
patch boundary from linear disassembly across jump tables.

DestroyDrawable passes the Drawable in ECX to a no-stack-argument
bfmeClearIK via 43111a → 69fb → 410b60. The callee iterates three rows and
dispatches virtual slot 20h at 410b7e. The parent takes a Drawable argument
and returns with RET 4. It notifies UI, unlinks the client Drawable, unbinds
the object and queues deferred destruction. Neither that virtual loop nor
client unlinking establishes immediate removal from every renderer list.

The early client-subsystem return is before the logic phase transition.
At phase 6 it therefore still has the old interpolation endpoints.
The later boundary may see the new phase 1 endpoints but also sees
resource changes and deferred deletes. The dry run resolves this by
requiring a new generation for the new interval and treating absent or
stale evidence as a skipped interval. A live solution needs independently
owned snapshot data or a proven lifetime mechanism across mutation. No
live hook can yet consume either boundary safely.

The DX8 creation path sets the multithreaded flag. Render-lock code
records GetCurrentThreadId and the movie path takes the device lock on a
background thread. Device lock, owner-thread checks and resource lifetime
remain separate requirements. Scene flush, visibility computation,
drawable pose synchronization, overlay fades, animation, trees,
shroud and taint remain outside the extra-pass allowlist.

The 1,000-cycle fixtures at each rate model a six-phase interpolant,
Catmull–Rom endpoints and integer clock conservation with deterministic
random pauses, overruns and aborted offers. They establish model behavior.
They do not measure renderer cost, the live destructor chain or Windows
device reset behavior.

The icon call at 73f437 resolves to 430330, which consumes and deallocates
one stage's icon queue and resets its links. Post-FX dispatch through
716a50 reaches a virtual per-filter postRender, so the wrapper alone
cannot identify a timer update. These paths need per-receiver checks.

## 0.13-dev binary and ownership checks

These addresses are PE RVAs and a runtime VA adds 0x400000. Binary
inspection pins the client virtual call at 6e947 and its return at
6e94d. The return still tests BL before doing phase work. A return alone
does not guarantee a completed client draw or an empty destroy queue.
The queue drain at 4302b0 starts by loading the list at client offset e0.
The clear-IK virtual targets and all renderer list retirement paths
remain unresolved. Keep the early phase 6 offer closed rather than
anticipating the generation published by phase 1.

The Reset_Device function begins at RVA 9082b0 (VA d082b0).
Report 03 also supplied 5082b0 as an RVA, but the pinned executable has
INT3 bytes there. WW3D::Sync copies the current sync time into the
previous value before storing the new timestamp. No evidence connects a
device reset to rebasing this clock. Carry sync credit across device
reset. Clear it only at a separately observed animation clock epoch.

The offline detour resumes at 6f4137 with the original push, store and
call left in place. It performs the native wrapped multiplication and
adjusts only the accumulated increment. Unicorn checks stack, scratch
registers, ADD flags, wrapping and unchanged frame-length input. That
generated code has no modbuild registration or live installation route.
The 20,000-iteration ledger test covers pauses, overflow and committed
writes followed by aborts.

WindowManager's 465b30 calls the update slot and clears the pending byte
on one path. Its APT step call at 465b4e reaches 892040, which can flush
and update arena state. 897110 advances an arena cursor and tail-jumps.
The matched source labels that address as an arena-ready thunk rather
than establishing it as the entire flush implementation. These facts
do not establish idempotence. Floating text, mouse, subtitle and post-FX
operations remain blocked.

OwnedPoseSnapshotStore stages bounded buffers and acquires leases through
an explicit adapter. It copies value data, rejects stale incarnations
and publishes only complete generations. The tests use mock lease keys.
No D3D object, Drawable, UserData, bone follower, particle or scene pointer
is imported. Native Matrix3D::Lerp uses quaternion interpolation and an
optional scale branch. The translation-only fixture covers an identity
basis, while rotations and scales remain outside the modeled subset.

The client update's slot 80h call is at 432fee. The 4302b0 drain performs
virtual slot 1ch with argument 1 at 4302cb, frees nodes at 4302eb and
reseals the list sentinel before RET at 430310. This proves draining on
that executed path, not that every early return executes it. The APT
arena target at 897050 zeroes fields in the current record. The motion
blur post-render path ends its render-to-texture pass, binds the texture,
applies state changes and sets the vertex shader. Restoring one global
would not restore that whole device state.

### Drawable retirement and publication handoff

The original 410b60 body is now executed in Unicorn with three synthetic
rows, one null row and multiple receivers. Virtual slot +20h receives the
row object in ECX, with no stack arguments. The real body returns with
ESP restored and preserves EBX, ESI, EDI and EBP. The 43111a call and RET 4
of the parent were already pinned. The fixture establishes the dispatch
contract, while concrete vtables and side effects remain unknown.

The pinned destruction inventory covers 4302b0, Drawable::~Drawable
at 419a10, W3DDefaultDraw::~W3DDefaultDraw at 7510d0 and
SimpleSceneClass::Remove_Render_Object at 9438c0. The matched base Drawable
destructor deletes modules, and the default draw module removes its
RenderObj from the scene and releases its reference in its destructor.
Thus at least one concrete removal path is a destructor operation.
Client unlinking at 431134 cannot serve as a general RenderList drain
certificate. Continue tracing the row-entry producers and their vtables,
then the slot +1ch deleting dispatch at 4302cb for concrete Drawable types.
The early 6e94d boundary remains a candidate only after a normal completed
client frame with verified draw and drain. No late phase-1 publication is
authorized by these findings.

SnapshotPublication is an offline owner-thread and device-epoch wrapper.
The backend boundary is retain(key,epoch) and release(key,epoch). A real
backend must map opaque keys to stable leases, resolve actual resource
ownership and serialize all calls on the owner thread. Close the epoch
before Reset_Device or device teardown while releases are legal, then
open a strictly newer epoch and publish a fresh generation. A destruction
event invalidates both buffers before any later reader is allowed.
No binding to Device, scene list or Drawable pointers is installed.

NormalFrameTimings accepts caller-provided ticks and owner identity for
Draw, Present, Cleanup and Snapshot. Its fixed sample supports nested
different stages and distinguishes a zero-duration span from an absent
measurement by a mask. It drops incomplete, foreign-thread and reversed
samples. A future observer can sample at the existing cadence boundary
and batch output. The timer collector itself installs no hook, runs no
timer and emits no output. Present and cleanup still need verified call
sites and measurement of instrumentation overhead.

## Performance follow-up and D3D9 comparison

The pinned image has six getter/load and publication-store pairs verified
by inspect_render_counters.py. Getter RVAs 902440, 902460, 902490, 9024a0,
9024c0 and 9024d0 read VAs 1340598, 13405a0, 13405ac, 13405b0,
13405b8 and 13405bc respectively. End_Statistics copies the current
values at RVA 9023c0 via the debug statistics tail jump at 937f5b.
WW3D::End_Render calls that path at 8fd8ad after End_Scene. Other callers
also publish statistics, so a future sample must pair with a checked
normal-frame end on the owner thread. The read-only helper performs six
loads, and Unicorn checks publication against synthetic current counters.
Counter values describe engine activity. GPU duration and overhead need
independent measurement.

The conditional Present call at 909045 uses device vtable byte offset
44h. It passes the device and four null arguments. EAX at 909048 is the
HRESULT, before recovery or retry work. Cleanup begins at 9090ec on
both flip and non-flip branches, releases engine references, clears
bindings and updates render state. Emulate the full return contract and
failure branches before registering either timing probe. Timing Present
alone excludes both subsequent device-loss recovery and cleanup.

The original is PE32 with machine 014c. At 90ad08 and 90ad1c the pinned
instructions pass D3D9.DLL and Direct3DCreate9 to LoadLibraryA and
GetProcAddress. DX8 in wrapper names reflects shared source ancestry.
The report's performance gains, render queue behavior and latency
projections remain hypotheses for this executable and driver.

### Reversible backend comparison on Windows

Use two isolated copies of the same verified candidate and identical
copied profiles. Record EXE and data hashes, GPU driver, Windows version,
resolution, refresh rate, display mode and VSync. Capture a native D3D9
run before manually staging a known, checksum-verified x86 DXVK d3d9.dll
beside the EXE in the comparison copy. Confirm which module actually
loaded. Use a GPU and driver that support the Vulkan requirements of
the chosen DXVK version. Keep default settings for the first comparison.
Restore native loading by removing the staged DLL from the test copy.
Save DXVK configuration and logs outside the original installation.

Repeat comparable replay or savegame sections at the same camera
position. Include quiet and crowded scenes, a German campaign cutscene
with post-effects, subtitles, APT HUD and minimap, plus fullscreen and
windowed Alt+Tab, resize and reset. Capture update and Present timing,
frame-time percentiles and pacing separately. Verify UI input, effects,
audio, save/reload and exit. Separate first-run shader compilation from
warm runs. Preserve the native copy when interpreting visual or timing
differences. DXVK does not change the scheduler's simulation budget.

The verified start path calls Debug_Statistics::Begin_Statistics at
RVA 6f4104, which tail-jumps at 937ee4 to 902380. That routine zeros
the six current totals before rendering. End_Scene ends with plain
RET at 909247 and restores FS:[0], EBX and its local stack frame.
A destructor or device-loss path can execute before that return, so
the inline Cleanup entry still needs per-path register and stack tests.

## 0.14-dev architecture audit

The audit is evidence to check independently. The following statuses apply
to the offline checkout. The tests exercise model behavior and mapped x86
instruction sequences. They provide no runtime authorization.

| Finding | Independent evidence and disposition |
| --- | --- |
| F-01 | Pinned PE stack reserve is 1 MiB. Two 4096-element buffers cannot safely be stack members. Fixed with one checked allocation at store construction and bounded storage thereafter. |
| F-02 | The old duplicate/capacity paths retained staging after failure. All failed append, erase, update and stale publish transactions now drop staged leases. Active data survives. |
| F-03 | The old erase released before removing its index entry. Erase removes first, clear detaches its index first, and callbacks cannot reenter an active mutation or read partially published data. The backend must not throw. |
| F-04 | begin(true) still copies and re-pins all entries in O(n) operations at fixed 32-bit key width. Kept for transactional isolation. update replaces value data with the same identity and lease without a second pin. Structural tests check decreasing branch bits and depth after construction and churn. |
| F-05 | The translation-only matrix helper intentionally rejects rotated and scaled inputs. A single lease key is insufficient for a general live pose. General deformation, ownership and rotation remain open. |
| F-06 | Previously openEpoch could release old leases after the backend advanced the epoch. It now rejects implicit replacement, and mismatched releases go through the explicit retirement contract. The integrated fixture exercises an unexpected reset. |
| F-07 | Publication now exposes erase, update, cancel, count and generation behind thread and epoch checks. |
| F-08 | The abort on wrong-thread release was confirmed. Retire transfers the lease to a durable backend retirement path. Mock accounting verifies the transfer. Real deferred release remains a live prerequisite. |
| F-09 | Concrete drawable retirement, child renderer references and D3DPOOL_DEFAULT release remain open. An owner-thread lock or refcount alone does not establish those lifetimes. |
| F-10 | The pinned image confirms both display clock writers, the six direct Sync calls in the audit and eleven additional absolute readers. The existing detour test now maps code at runtime VA. Other clock paths remain unpatched. |
| F-11 | Deadline overshoot previously compared earlier nominal start to the prior actual poll. Now nominal starts and actual observed timestamps are checked separately. The integrated fixture repeatedly polls one tick late. |
| F-12 | Ordinary deadline has precedence over recovery mode, and insufficient budget yields BUDGET_DENIED. No live caller is attached. |
| F-13 | Failed timing stages clear open spans. finish validates the owner. The next valid frame can proceed after a fault with no extra drain call. |
| F-14 | PresentationSession now receives an explicit tick frequency and blocks reentry while its marker is active. The old limiter model remains a regression reference. |
| F-15 | An explicitly unsafe operation now blocks the whole pass. Unproven operations cannot execute. The offline pipeline selects SingleLoop as its scheduler and uses the original references only in independent tests. |

### Clock and native paths

The inspector uses PE RVAs for code offsets and adds ImageBase 0x400000 for
runtime VAs. Absolute instruction operands and the credit slot are VAs.
Display call sites 6f40f4 and 6f413d use Sync at 8fd310. The former follows
the fast-forward display-clock store. Calls at 782f61, 782fa9, 78303e and
78304a are separate time paths with their own inputs. The eleven inspected
readers directly observe VA 12f8064. Their presence blocks an early
animation-clock write until side effects and epoch transitions are proved.
Resetting the graphics device does not itself justify discarding credit.
The client virtual disposal and Present/Cleanup sites from the earlier
audit remain the same. Their complete exception, branch and lifetime
contracts remain open.

### Integration decision

| Candidate | Decision and prerequisite |
| --- | --- |
| Offline model, clock verifier, launcher diagnostics | Go. All are independent of extra rendering. |
| Later sampled Windows diagnostics | Existing update probe remains the baseline. Add draw/present/cleanup only after execution-path, stack and return checks, with owner-thread binding and measured overhead. The read-only counters need a verified publication boundary. |
| Camera-only interpolation | Candidate for first comparison once safe pose ownership and state restoration are verified. No script-camera, input, UI, animation clock or object-frame updates in an additional pass. |
| Full extra rendering | No-go. Requires measured Windows headroom, safe resource retirement, all clock paths and complete state restoration. |

Capture Alex's native logs with build hash, replay or save, device,
display mode, pauses and reset events. Analyze the existing cadence
segments, report sample counts and p50/p95/p99/max, then compare timings
with the actual native interval. Hybrid modifications must bind only to
hash-pinned public boundaries. Native reconstruction can later expose
explicit ownership and timing APIs without replicating executable hooks.
The 0.11-dev package remains the fixed comparison.

## 0.15-dev native contracts and remaining boundaries

The pinned Drawable constructor at RVA 418da0 establishes the three
module arrays at +150h, +154h and +158h. Instructions at 4190f7,
4193e3 and 41959b address these rows. The matched constructor obtains
the draw, client-update and third module groups from the ThingTemplate
and dispatches ModuleFactory::newModule for each entry. Concrete
receivers therefore vary with configuration. The three arrays do not
identify a fixed set of vtables. Slot +20h remains a virtual call with
mutable receiver state. The parent Drawable destructor deletes all
three lists. SimpleSceneClass calls Notify_Removed at 9438ce and
touches several intrusive lists, dropping references on two paths.
Composite children and render dependencies require per-type retirement
proof. A client unlink or removal from one list cannot certify that a
snapshot outlives all consumers. Map change, exit and real device reset
still require that evidence and a normal-frame trace.

GraphicsLeaseRegistry implements a bounded transfer of acquired leases
from active to deferred state. Keys never repeat within a registry.
Owner-thread drain needs explicit platform permission for the original
token and epoch. A denied drain leaves the token represented so it can
be retried. The tested host serializes calls and retains the registry
until drained. A real Windows backend must authorize old-epoch release
or arrange a proved teardown protocol. The offline fixture has no
Direct3D pointers and does not establish that authorization.

Unicorn runs the actual conditional block at 909033 up to 9090ec.
It verifies the device and four arguments, callee-pop stack restoration,
HRESULT in EAX, and the success, no-flip, device-reset and delay paths
with mock callees. It also checks the SEH and stack restoration of the
cleanup epilogue at 90921c. In these tests the cleanup body and actual
Direct3D and failure-reporting callees are outside the emulated span.
The observing build continues to use the previous verified update
timing hook. New Draw, Present, Cleanup, Snapshot and statistics hooks
need a full path and lifetime proof and remain unregistered.

The pinned sync inspector accounts for six direct calls, both display
clock writes and eleven additional absolute readers. The display writes
on both the ordinary and fast-forward paths. The 782f61/782fa9 family
uses distinct accumulator fields and reads a wall clock. The
78303e/78304a siblings also call Sync with inputs supplied outside the
display path. Until transitions are observed, treat clock families
as separate epochs and permit no prospective animation-clock write.
Device reset by itself supplies no proof of a clock rebase.

The camera path still mixes script updates, shake, zoom, player input
and frustum-driven drawable and UI work. An independent presentation
camera could be a useful first visual experiment only after proving
frustum, hit-testing and scripted-camera isolation. No candidate hook
or renderer change is introduced.

Frame_budget.py accepts paired external frame measurements. Feed wall
service duration, CPU submission, Present and limiter wait, with
independent GPU time and optional cleanup and snapshot durations.
It reports the observed p95 and worst-case fit against exact 60, 90
and 120 Hz intervals. A fit is descriptive, not an activation rule.
Present can stall on VSync or queue depth and cannot identify the GPU
cost alone. Use the existing reversible D3D9/DXVK comparison.

One concrete child route is CompositeRenderObjClass::Notify_Removed
(RVA 983070). It obtains each subobject, forwards Notify_Removed and
releases the acquired reference before notifying the parent base.
HLodClass::Remove_Sub_Object at 97bf20 also edits the model list.
These ownership side effects exclude reuse of the native hierarchy as
an immutable snapshot without further proofs.

## 0.16-dev native boundaries and Windows gates

All unqualified binary addresses below are RVAs in the pinned workshop
image. Its preferred ImageBase is 0x400000. PE data reads use RVAs and
stored code pointers contain VAs. Unicorn maps selected code at its
RVA and uses synthetic process globals and callee state.

HLod vtable entries at d3ec50, d3ec5c and d3ec60 point to code at
979de0, 979ea0 and 97bf20. The first forwards the scene notification
to current LOD children and additional models through slot +68h,
then calls the base. The second acquires a reference from either
list before returning a child. The third removes from an LOD or the
additional-model list, clears the child container through +4Ch,
conditionally notifies removal and decrements the child count. The
zero-count dispatch is at 97c049. The static fixture pins these
instructions and the three loaded vtable pointers. Alongside the
Composite notification route, this shows why holding a reference to
a parent cannot freeze membership, scene association or child state.
HLod and Composite native hierarchies are excluded from snapshot
replay. A copied transform can be represented offline. Native render
eligibility also needs proof for the complete dependency graph.

| Representative source needed | Covered use | Current disposition |
| --- | --- | --- |
| Gondor building, such as a farm | Building, model state and scene removal | Blocked on shipped object template and W3D assets |
| Rohan mounted unit | Cavalry, rider and mounted dependencies | Blocked on shipped object template and W3D assets |
| Mordor infantry | Infantry, animation and child attachment | Blocked on shipped object template and W3D assets |
| Isengart siege unit | Siege, bone-dependent model and child lifetimes | Blocked on shipped object template and W3D assets |

The available baseline assets include the executable and apt/options.big.
They supply no per-template runtime receiver identities for +150h,
+154h or +158h. Map transition, match exit and reset still require a
host trace with factory receiver identity and creation/removal order.

The original nonzero, non-device-lost Present route now executes in
Unicorn through 9090ec, using reporting stubs. The fixture checks
ECX receivers, arguments including the original HRESULT, ESI and ESP.
Cleanup from 9090ec through return at 909247 is exercised with empty
slots, one and two references, and a helper that clears its slot.
The fixture covers virtual destruction, an occupied and empty indexed
slot, relevant dirty flags, reference counts, register and SEH return
state. Helper bodies, true exception unwinding and real device calls
remain outside that fixture. Consequently the cleanup and Present
hooks are still gated off.

The registry can reclaim metadata for a closed epoch after all
acquisitions drain. The operation checks active and deferred counts
before clearing any entry. It requires the owner, a strictly newer
device epoch and serialized calls. A 10,000-epoch fixture runs open,
publication, delta pins, unexpected epoch change, denied drain,
authorized release and metadata reuse under capacity pressure. Native
teardown still needs evidence that the old tokens remain releasable
at the chosen boundary. An epoch change alone grants no permission.

### Live decisions for the Windows baseline

| Step | Decision | Evidence needed |
| --- | --- | --- |
| Existing opt-in cadence probe on an isolated copy | Go | Hash, launch/exit report and paired JSON/JSONL capture |
| Draw, Present, Cleanup or render counters | No-go | Original-call contracts, exception edges, owner thread and overhead in Windows |
| Snapshot publication and backend attachment | No-go | Matched template/receiver identity and teardown traces through loss, reset, map change and exit |
| Additional frames at any target rate | No-go | Stage evidence, measured frame capacity, restored state and unchanged logic/animation clocks |

The first practical Windows step uses only the existing normal-update
observer. Capture the same in-match segment under 0.11-dev and
0.16-dev at matching settings, plus menu/match transitions and an
Alt+Tab or device-loss scenario when reproducible. Record scenario
details and the executable hash. Analyze each session separately.
The full update span cannot be treated as CPU submission cost or as
frame-service time. For each prospective target consider paired
complete frame service including Present and cleanup, separated from
limiter waiting. Compare its p95 and worst observed sample with
16.667, 11.111 and 8.333 ms respectively. Independent GPU timing is
needed for a GPU attribution. VSync/queue or limiter changes need
paired comparison before attributing a Present wait. The combined
report leaves unavailable metrics and bottleneck attribution open.

## 0.17-dev Windows cadence observations

Alex supplied the following summaries from practical Windows runs.
They establish observed cadence in these sessions. The scenarios,
settings and executable hashes have not been independently matched,
so a controlled comparison between builds is unavailable.

| Build and session | Updates in report | Eligible time (s) | Update rate (Hz) | Logic rate (Hz) | Update p50 (ms) | p95 (ms) | p99 (ms) | Exit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.11-dev, 1 | 4480 | 35.37 | 30.3066 | 5.0323 | 1.1577 | 3.6081 | 6.3175 | 0 |
| 0.11-dev, 2 | 9088 | 260.40 | 30.2497 | 5.0384 | 3.1308 | 5.3636 | 12.4887 | 0 |
| 0.16-dev | 6656 | 125.39 | 30.2174 | — | 2.6732 | 4.0305 | 5.3569 | 0 |

Source status: the values are transcribed from Alex's message. The three
named JSON reports and one JSONL are listed as attachments but were
unavailable in the checkout environment. The raw sample count, segment
boundaries, percentiles and session-to-file mapping remain unverified.
The screenshots provide visual context and no timing measurement.

For the current analyzer, total updates cover the session, while the
base rate divides eligible within-segment update intervals by eligible
seconds. Dividing the session update count by eligible time would mix
populations. Update-duration percentiles summarize paired update spans
across the captured session. These spans cover engine work and do not
measure displayed frames, Draw, Present, Cleanup or GPU time.

The three reported update rates span 30.2174–30.3066 Hz, and all reported
exit codes are zero. The p99 differs substantially even between the two
0.11-dev runs. The order of the percentiles across builds therefore
provides no controlled speedup estimate. No renderer bottleneck or
viable presentation target can be inferred. The native integration
decisions above still apply.

### Native End_Scene observer

The 0.17 diagnostic payload observes the complete native End_Scene
call from WW3D::End_Render. It patches only the MOV instructions at
RVAs 8fd893 and 8fd89f. The original CALL at 8fd89a targets 908fe0
and pushes the original return address. The pushed flip argument
and caller cleanup at 8fd8a4 are unchanged. The post-call probe
captures raw EAX before the next MOV overwrites it. End_Scene is
void. EAX happens to contain render-state bits on this path and has
no contractual status meaning. The internal Present HRESULT is
visible at RVA 909048.
The frame stamp is the value at VA 133f434 before the caller
increments it. It is not a displayed-frame counter.

The observer uses fixed records, clocks on the established update
owner and takes the first complete scope within each sampled update.
A nested or unmatched scope supplies no record. Samples accompany
their update sequence and are flushed at the existing 128-update
boundary. The render callbacks themselves perform no allocations
or file I/O. The shim preserves stack, integer registers, EFLAGS,
x87/SSE and the x86 TEB LastErrorValue. This diagnostic build targets
x86 Windows systems with OS support for FXSAVE/FXRSTOR.

The cleanup helpers at 91d9d0 and 91cd40 decrement separate counters
at receiver offsets +10h and +08h. The routine at 9eb7a0 decrements a
packed 16-bit count and tail-dispatches +20h only on zero with bit
01000000h set. Fixtures execute those original helper bodies. The
function at 908fe0 installs an exception frame before the device
call. Its handler at c5b5c8 loads FuncInfo VA 124a620 and tails into
the __CxxFrameHandler import. The unwind-map entry points to
c5b5c0, which passes an EBP-relative address through thunk 30652.
This is static unwind evidence. Real exceptions and driver recovery
still need a Windows trace. Since the observer leaves the native
call and its return address in place, an unwind that bypasses the
normal return does not enter the post-call observer.

Separate Draw, Present and Cleanup timings remain gated.
The matched W3DDisplay render pass at 6eb500 holds the render lock
through Shroud and Taint work, view/UI dispatch and the End_Render
call, with an unwind unlock. Timing it whole would give a broader
envelope including all of those phases. The narrower Display::drawViews
at 40da30 iterates views through +178h and +23Ch. It misses other
passes and permits distinct view implementations. A dedicated draw
observer would need an identified caller and a scope label matching
that coverage. End_Scene
includes the device tail, conditional Present, recovery and cleanup.
It does not cover prior scene draw submission. The duration is a
subset of engine update time and cannot be added to it or used as
the prospective full frame service.

#### External capture on Windows

[PresentMon's console documentation](https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md)
provides live ETW and offline ETL capture. For an isolated 120-second
test of the launched client, filter on its PID if another copy of the
game may be running. Use the same Windows session for the two clocks.

```powershell
PresentMon.exe --process_name lotrbfme.exe --qpc_time --timed 120 --terminate_after_timed --output_file bfme-present.csv
```

Record version, PID, swap chain, runtime, Present mode and supported
columns. The CSV's CPUStartQPC denotes a frame CPU start, not
End_Scene entry. Match by timeline and swap chain only after checking
the clock and provider coverage. Preserve dropped and undisplayed
events. MsInPresentAPI measures Present calls. GPU and display columns
depend on ETW coverage and should be left missing when unavailable.
Run a probe-off capture and a probe-on capture for overhead assessment.
No PresentMon capture was run in the Linux workspace.

### Individual attack animation and presentation readiness

The campaign report describes fast-looking Aragorn attacks and overly
bright Gandalf lighting. The latter remains a secondary visual finding.

W3DModelDraw selects model animation states and starts clips with the
configured AnimationMode and start/transition flags. Its state parser
accepts AnimationSpeedFactorRange. The visual path can set an HLod
frame-rate multiplier for a picked animation, or normalize a clip to
a desired duration through setCurAnimDurationInMsec (RVA 75baf0).
Animatable3DObjClass uses the asset frame rate, per-animation
multiplier and elapsed WW3D sync time to advance the clip. This means
an asset or state multiplier can change the appearance while weapon
logic retains its own schedule. WeaponTemplate separately parses
PreAttackDelay, PreAttackType, DelayBetweenShots, ClipReloadTime and
related attack timing. Inspect a frame-stamped hit sequence separately
from W3D clip progression before attributing the symptom.

Needed retail inputs are the effective Aragorn Object and its ChildObject
or campaign overrides from the installed INI BIG files (including
patch overrides), the selected WeaponSet entries and their definitions
from Weapon.ini, and each AnimationName's W3D clip from the W3D BIG
archives. Include the relevant Moria map's map.ini or script overrides
if present and the particular power/stance and attack command. Resolve the
actual W3D names from the effective Object definitions before looking up
clip headers. Needed runtime evidence is one attack trace with selected
state, clip, native frame rate and frame count, multiplier, hit
timestamps and build hash. These retail entries/assets are unavailable
in the checked-in baselines. This observer makes no clock writes.
The current evidence does not establish an Aragorn-specific root cause.

Camera-only remains the narrowest presentation candidate because copied
camera values do not require a live Drawable hierarchy. Before binding
a render-only CameraClass, prove viewport/frustum ownership, script
and shake behavior, mouse hit testing and complete restoration.
Isolated presentation state still needs independent terrain, UI,
particles and resource lifetime contracts. Full extra draws also
need device recovery, GPU/CPU headroom and clock invariants. None
of those proof sets is complete. End_Scene's return and render stamp
are useful for diagnostic correlation and do not authorize retiring
resources, publishing SnapshotPublication or replaying an extra frame.

## 0.17.1-dev zero-sample investigation

The 0.17 Windows run reported 7424 update measures, 157.4482 seconds of
eligible time and 30.2766 updates/s. Update duration p50/p95/p99 was
2.7726/4.1117/5.3727 ms. Exit code was 0, analyzer stderr was empty
and reported End_Scene samples were zero. These are Alex's supplied
values. The named JSON and JSONL files were absent from the mounted
attachment and shared-file directories, so they could not be replayed.

Alex reported smooth camera movement, normal game speed, successful
Alt+Tab and save/load, and no other new symptoms. Aragorn's fast-looking
attack and Gandalf's bright FX persisted.

The 0.17 launcher version label was independent of the installed
executable. Once installation metadata existed, the start path
compared the executable with its saved installation hash. It did
not compare it with the package that supplied the launcher. A managed
older executable could therefore pass the launch check and write
a valid update-only trace consumed by the new analyzer. This is a
reproduced version-selection bug and a plausible explanation for
the reported zero. Without the launch hash and raw trace the cause
of Alex's particular session remains open.

0.17.1 checks package and installed executable SHA-256 before a
diagnostic launch and records both in the report. An older install
must be explicitly updated using the existing package updater.
At runtime the open record identifies the payload and advertises the
hook pair. Packaging verifies the original End_Scene CALL plus four
detours in the built executable. The native pre and post observers
report cumulative bounded-memory health counters at normal cadence
flushes. The analyzer verifies the stage checkpoints against the
JSONL spans. Each reject reason is a phase-specific count, so multiple
counts can refer to one call. A final incomplete 128-update batch
may be absent. Health covers the last available checkpoint and the
parsed spans remain the count actually received.

The native call still sits between the two instrumentation sites.
Normal-return sampling still requires the established update owner,
a live update context, a non-nested pair, an unchanged stamp and
monotonic timestamps inside that update. Out-of-update and wrong-thread
calls are counted but cannot modify the span buffer. The compiled
payload fixture substitutes a minimal native callee and Windows
imports, steps through actual generated detours, and parses the
resulting trace. Actual driver execution and Windows attribution
require a fresh run.

## 0.18-dev native timing and Windows baseline

Alex reported a successful 0.17.1-dev Windows run, exit code 0, with
expected and actual EXE SHA-256 both
`587520f180bc44ec3ddce01a80801ee4e05547b2c37b9be4f303b178389f841d`
and payload 0.17.1-dev. The run reported 5248 engine-update
measurements and 5246 accepted, stored and emitted End_Scene spans.
There were 6837 pre and 6837 post calls, 772 wrong-thread events,
192 inactive events, 1109 duplicates and 1109 unmatched posts.
Clock, stamp and missing-post errors were zero. There were 5246
flip requests. The counters are events at different stages, so
rejection categories are not counts of unique missing frames.

| Measurement | User report |
| --- | ---: |
| Eligible time | 65.1383535 s |
| Engine-update rate | 30.2740228 Hz |
| Logic rate | 5.0354358 Hz |
| Animation clock | 999.04275 ms/s |
| Update p50 / p95 / p99 | 2.2318 / 3.8628 / 7.4793 ms |
| End_Scene p50 / p95 / p99 | 0.0275 / 0.0879 / 0.2157 ms |
| End_Scene maximum | 16.8111 ms |

Camera and game speed felt normal. Alt+Tab and save/load succeeded.
The Gandalf and Aragorn symptoms were unchanged and no new symptoms
were reported. These values are transcribed from Alex's message
without the raw files. They describe a running build rather than a
controlled performance benchmark. Updates, End_Scene spans and
flip requests do not establish displayed frames.

### Measurement boundaries

The conditional Present branch is at RVA 909033. The probe at
909039 runs only on its flip path; its matching probe at 909048
reads EAX before the native result is copied to ESI. The device
call at 909045, original stack arguments and callee cleanup are
untouched. The detours preserve integer registers, EFLAGS,
x87/SSE and LastErrorValue. A child is accepted only during the
existing owner-thread End_Scene scope. The JSONL uses the parent
update sequence, owner and frame stamp. The analyzer rejects
duplicates, parents without flip requests, and spans outside the
parent interval. It reports Present separately and the paired
End_Scene remainder after subtracting Present. That remainder
includes device EndScene, helpers, cleanup and possible recovery.
It is not a standalone Cleanup measurement. Capture detects the
native HRESULT; it does not confirm GPU execution or scanout.

Cleanup begins at 9090ec, a join for skip, success, and error/recovery.
Its return and unwind contracts remain as described above. A post
hook on only the normal epilogue would lack an unwind completion
rule and miss abnormal paths. Draw at 6eb500 covers views and UI
but also state mutation and the entire render-lock scope, including
End_Render. The narrower drawViews loop still contains multiple
view dispatches. Distinct Draw/Cleanup hooks remain disabled while
the complete interval and ownership contracts are unavailable.

PresentMon filtering is by PID, with an EXE hash and process-start
stamp in the capture sidecar. The native report records the same PID
and the trace's QPC frequency and endpoints. PresentMon QPC endpoints
derive from CPUStartQPC when present. Compare overlapping windows,
keep each swap chain separate, and treat absent metrics as unknown.
On/off runs using the same installed EXE isolate the additional
recording work above the fixed installed-detour overhead.

### Camera and resource bounds

W3DViewUpdateBfme obtains a lazily updated frustum from the native
camera and hands it to the GameClient drawable walk. The same update
incorporates terrain-constrained zoom and active shake. Native
projection and screen-to-terrain paths use view camera state for
mouse interaction. A future narrow camera experiment would copy
the presentation pose and projection into a separate camera for a
normal draw without replacing the tactical view's input camera.
It needs validated viewport/frustum cache behavior, coverage of
all consumers of that scoped camera, and restoration across error
and reset. No retail camera pointer can be retained across an epoch
change on the current lifetime evidence. Properties of the offline
store do not establish ownership of an actual graphics resource.
No camera hook or additional render pass is introduced here.

## 0.19-dev native limiter measurement and Windows evidence

Alex reported eight successful 0.18-dev Windows checks. Startup videos
were skipped when enabled, played when disabled, and the launcher
retained the setting. Campaign videos worked, so F-01 is closed.
Camera and game speed were normal, Alt+Tab and save/load worked,
and no new issues were reported. EXE SHA-256 was
31a44531cda9a2518be1e9c7c9194fa1ef11d8aa35af26941106690d9cb251ed.

| Native metric | First Windows session | Windows session with PresentMon |
| --- | ---: | ---: |
| Engine updates | 2816 | 4608 |
| Accepted End_Scene spans | 2814 | 4606 |
| Accepted Present spans, all HRESULT 0 | 2814 | 4606 |
| Engine update rate (Hz) | 30.2738 | 30.2480 |
| Logic rate (Hz) | — | 5.0400 |
| Animation clock (ms/s) | 999.0355 | 998.4399 |
| Eligible time (s) | — | 128.9672 |
| Update p50 / p95 / p99 (ms) | — | 4.5242 / 6.8619 / 8.3685 |
| Native Present p50 / p95 / p99 (ms) | — | 0.0361 / 0.1051 / 0.1716 |
| Exit code | 0 | 0 |

Payload 0.18-dev was confirmed in the first session. PresentMon 2.6.1
x64 was used in Moria, 1920×1080 fullscreen, high graphics, original
30 FPS limiter, with a similar play sequence. The game EXE and
PresentMon hashes matched between runs, and both exited with code 0.

| PresentMon metric | A: diagnosis enabled | B: diagnosis disabled |
| --- | ---: | ---: |
| PID | 26640 | 10888 |
| Frame events | 3403 | 3569 |
| Capture duration (approx. s) | 112.42 | 117.86 |
| CPU Busy p95 (ms) | 34.024 | 34.0369 |
| GPU Busy p95 (ms) | 7.3622 | 7.9662 |
| Displayed Time p95 (ms) | 33.5257 | 33.5234 |
| Present API p95 (ms) | 0.0985 | 0.0739 |

Present frequency was approximately 30.25–30.27 Hz with no
meaningful difference apparent at the active limiter. The limiter
can hide diagnostic work. GPU Busy p95 was below the theoretical
16.667 ms interval in these runs, but it does not represent the
complete workload. CPU Busy does not establish active CPU cycles,
and Present event count does not establish display count.
No 60/90/120 FPS claim follows. These are Alex's summaries, not a
controlled benchmark. No original JSONL or PresentMon CSV for these
sessions was available for independent replay.

### Native wait boundary

The normal update at 6bc36 returns to 6bc39 before pacing decisions.
At 6bf48 already-due frames branch to 6bf6b and do not enter the loop.
The first-iteration entry is the independent LEA at 6bf4a. Repeat
iterations branch from 6bf69 to the Sleep(0) setup at 6bf50 and do
not repeat the begin observation. The exit stores EDI as the new
previous time at 6bf6b. At the two sites the 0.19 diagnostic captures
the owner-thread QPC window and the original unsigned elapsed-ms
checks using EDI, ESI and VA 12ed518. Original Sleep, time query,
unsigned deadline comparison and previous-time store are intact.
The detours use the same integer, flags, x87/SSE and LastErrorValue
preserving shim as the 0.18 render probes. The compiled fixture
exercises repeated Sleep(0), expiry and an already-due bypass.

The observer accepts at most one complete wait after a sampled
update and before the next update. Records are flushed in the
existing cadence batch. The last wait can be absent until the next
complete update and flush. This is wall time in the native yield and
polling section. It includes time descheduled and time executing
the poll loop, so it is neither useful CPU work nor a guaranteed
render budget. Pacing work before entry is excluded. End_Scene and
Present remain nested inside update when sampled. Do not add them
to update wall time.

### Integration decision

The smallest existing time opportunity is the normal post-update wait
around 6bf50. The old limiter bridge remains dormant. The stock loop
does not establish the scene lock, WW3D::IsRendering or resource
ownership for a second scene. A future adapter must reject loss, reset,
owner/thread change, stale generation and insufficient time before
native work, and needs measured upper bounds for draw and restoration.
Returning to the original limiter cannot roll back GPU submission.

The engine's update and pacing helpers advance the logic phase and
client ratio and can dispatch network and logic. The display's WW3D
sync is a separate side effect. A second call to either conflicts with
visual-only snapshot replay. The matched WW3D::Render scene overload
at 8fe3c0 calls Camera::On_Frame_Update and Apply, sets ambient and fill
state, stores a renderer camera pointer, renders and flushes queues
including pending deletions. The broader W3DDisplay path at 6eb500
holds the render lock and includes shroud, taint, views and UI. These
effects rule out those paths as-is even with a cloned camera.
Standalone Draw and Cleanup measurements remain gated for the scope
and unwind reasons recorded in 0.18.

### Camera ownership checkpoint

The W3DView camera slot at +104h is shared by the transform path and the
drawable-frustum walk. The native transform setter (7423b0) can adjust
view position and clip/view planes, update terrain center and lights,
and notify scripts. CameraClass::Set_Transform (9312f0) updates its
RenderObjClass transform and invalidates the frustum. Get/Set_Viewport
(73dbb0/73db60), Update_Frustum (931df0) and W3DView projection show
why restoring only the 3×4 matrix leaves other state unproven.
CameraClass::Clone (932b50) establishes a native allocation route.
A clone still needs a lifecycle and a release contract.

The narrow next proof is to trace camera identity and reference
ownership from W3DView::init (742700) through W3DView destruction
(7463f0), the RenderInfo constructor/destructor (923690/923880), and
Reset_Device (9082b0) including release/reacquire callbacks. Capture
only owned matrices and projection/viewport scalars before and after
the normal frame. RVA 742609 is a candidate read-only capture point:
the final transform dispatch at 742606 has returned, ESI still names
the W3DView, and terrain and script callbacks have not yet run.
Capture that boundary without writing the borrowed camera, and
publish both poses only after normal update completion. A prospective
interpolation fraction uses the measured QPC interval between valid
samples of the same view/generation/epoch. Collapse on reset, script
cuts or missing endpoints rather than extrapolating across them. Exercise a scripted camera move, shake, mouse hit
testing and device reset. Verify the tactical camera is unchanged
through projection and input, and account for the mesh-renderer
camera pointer at every exit before considering a presentation clone.
The existing SingleLoop accepts monotonic QPC intervals and
SnapshotPublication requires an explicit epoch. They still need a
verified native producer and retirement contract. No extra visual
pass or live camera substitution is available in this package.

## 0.20-dev normal-frame observers and render decision

The package retains the 0.19 owner-thread limiter measurement. The
0.19 and 0.20 in-game Windows checks are pending. The 0.18 Windows
reports above remain the runtime evidence.

| Observation | Verified native boundary | Meaning and remaining gap |
| --- | --- | --- |
| Display Draw envelope | 6eb500, normal returns through 6eb67b, 6eb984, 6eb9a8 | Inner display routine called via ILT 3e13f at 6f4334 and 6f43da. Includes lock acquisition/release, shroud, taint, views, UI and any End_Scene child. An unwind yields no normal span. |
| Cleanup | 9090ec through entry to 90921c | Existing join after Present/recovery or no-flip. Covers normal resource cleanup before final state and SEH/stack epilogue. It omits unwind-only cleanup and the final instructions. |
| Device recovery | Cooperative-status compare at 909088 before conditional call 909091 | Counts the native D3DERR_DEVICENOTRESET decision in observed End_Scene scopes. A request is neither a success nor a complete reset interval. Other reset callers and exception timing are unmeasured. |
| Camera pose | 74260e, after the final W3DView camera Set_Transform dispatch and existing HorPlus hook at 742609 | Copies only raw transform and viewport words and frustum-valid byte. Checks CameraClass vtable VA 113c668 (slot +54h points to VA d312f0). No reference or cache is updated. |

All probes are opt-in behind the cadence session, operate on the owner
during a normal update, and leave the original instructions in place.
The stage observers carry update sequence and native stamp, tolerate
the absence of a particular scope, and reject nested, incomplete or
invalid intervals. Storage is fixed and output occurs only at the
existing batch flush. A partial batch or non-returning update can
lose its pending samples. Draw and End_Scene overlap, Present and
Cleanup are End_Scene children, and the analyzer does not add their
wall times. Only normal paths are timed. Native runtime unwind handling
still needs Windows observation. Original handlers and return addresses
remain in place.

### Camera and device ownership

| Boundary | BFME1 evidence | Consequence |
| --- | --- | --- |
| W3DView::init 742700 / deleting destructor 7463f0 | Init constructs separate 3D and 2D cameras. View destructor releases the 3D camera; the deleting wrapper delegates before freeing the view. | A view slot is borrowed by the observer. Raw identity in JSONL is meaningful only within one process and can be reused. |
| W3DView::setCameraTransform 7423b0 / final setter 742606 | View +104h points at camera. CameraClass setter 9312f0 calls 9201a0 to copy 12 dwords at +18h and clears the byte at +100h. Terrain and script notifications occur after the final setter. | Observed bits describe transform intent before later terrain/script work. Projection/frustum matrices are not emitted. |
| CameraClass::Apply 933190 / Update_Frustum 931df0 | Apply invokes frustum update and reads normalized viewport +cch through +d8h. W3DView::update uses the frustum for drawable iteration. | Apply also queries 9323c0 for a transient projection value, reads clip depths at +f0h/+f4h and applies device state through 907120. Neither Apply nor cache recomputation is a read-only observation. A future clone needs correctly rebuilt projection and view state. |
| RenderInfo 923690 / 923880 | Constructor stores supplied camera pointer at offset 0. Its destructor processes other entries. No independent camera reference transfer is established here. | A borrowed camera passed to the scene and mesh renderer needs an external lifetime proof. A successful scoped call is insufficient. |
| screenToTerrain 746420 / projection and camera shake | Tactical projection/picking consumes the view's original camera state. Scripts and shake can alter its pose. | An isolated renderer camera cannot replace the authoritative view slot. Confirm input stability, script cuts and shake separately. |
| Reset_Device 9082b0 | Releases streams, dynamic buffers, textures and backend resources before reset; failed reset can return before re-acquisition. | Reset request counters do not establish device epoch or liveness. Need Windows map-change and reset trace and an owner-thread release/reacquire proof. |

The supported development order is still normal-frame observation,
a verified isolated identical-frame route, then a presentation clone.
No native extra render candidate can be safely called now. The limiter
only offers time, and the scene path mutates visibility and renderer
resources. An isolated route must prove no repeated input, logic,
scripts, clock, particles, lighting, APT or post-FX mutation and complete
restoration. A preflight budget can reject an offer but cannot guarantee
completion of an already-started draw. Overrun must prevent future offers.

### WW3D clock audit

The pinned inspector independently rechecked all six CALLs, all eleven
direct display-clock loads, both display-clock stores and the body of
8fd310. That function stores old current at VA 133f424 and its argument
at VA 133f420. Direct display clock VA 12f8064 is distinct.

| Call RVA / caller | Source clock and writes | Effects and operating context | Status for interpolation |
| --- | --- | --- | --- |
| 6f40f4 / W3DDisplay::draw | 12f8064 plus one frame length at 6f40ef, then WW3D Sync | Fast branch runs camera movements and returns before ordinary inner draw. Branch excludes client-frozen and mode conditions; external cutscene behavior remains untested. | Display and animation clocks mutate. Exclude from visual replay. |
| 6f413d / same | 12f8064 plus frame length × client delta at 6f4138, then WW3D Sync | Frozen client delta is zero; terrain tracks can update before the store and draw selection follows. No proof that reentering would skip particles, UI, effects or script-side work. | Normal producer only. Observe without calling twice. |
| 782f61 / renderer helper 782ed0 | Reads 1306968, saves WW3D pair in 130695c/1306958, then Sync; also clears 1346dd8 | Distinct renderer accumulator context; no runtime evidence for pause, cutscene or scene mapping. | Do not merge clocks. |
| 782fa9 / same | 1306960 accumulator and wall-clock-driven clamp/steps; Sync and writes 1306968 | Renderer-specific time movement. No evidence that it represents normal logic time or preserves UI/effects across repeated invocation. | Exclude until its callers and Windows transitions are classified. |
| 78303e / helper 783010 | Reads saved old clock 1306958; Sync; clears 1346dd8 and 12d7180 | Existing conditional restore route changes renderer state. Pause/cutscene meaning unproved. | Not a generic restoration primitive. |
| 78304a / same | Reads saved current 130695c; second Sync restores pair ordering | Impacts shared animation time; side effects belong to the enclosing caller. | Do not invoke for interpolation. |

Each CALL's direct write is to the shared visual pair. No direct
authoritative logic step occurs inside Sync itself. Particles, effects,
UI and logic behavior of the complete call chains cannot be inferred
from its body. In particular zero delta does not make Draw replay-safe.

| Direct reader RVA | Operation after load of 12f8064 | Proven scope |
| --- | --- | --- |
| 75b2e0 | Returns loaded value | Getter; downstream effects unknown |
| 75c948 | Stores instance +9ch and dispatches client slot +68h | Initialization/instance stamp; no global write |
| 76b831 | Compares instance +9ch, may clear +1fch | Model state selection |
| 76c2ac | Saves previous instance +9ch, then stamps | Model animation advancement |
| 76caf0 | Only calls stale dispatch when stamp differs | Conditional update; visual state may change |
| 76eb10 | Compares subobject +90h, may call 24f5f | Secondary accessor; function label not assigned from overlapping ledger row |
| 76eb51 | Same stamp check inside indexed string accessor | Query can still dispatch a stale update |
| 76ebf8 | Same check inside animation formatter | Query can still dispatch a stale update |
| 76eda0 | Same check before frame-range output | Query can still dispatch a stale update |
| 773570 | Stores inverted clock to +9ch | Explicit cache invalidation; no global write |
| 77b589 | Conditional stale dispatch before mesh/state access | Visual/model path; not a pure read of visuals |

These are static classifications. Independent pause, cutscene and
fast-forward traces are still needed before treating any consumer as
safe to replay. No clock owner or value changes in 0.20.

## 0.21-dev presentation camera candidate

### Native object and binding contract

| Boundary | BFME1 evidence | Limit |
| --- | --- | --- |
| Default camera constructor | 932560, base construction then camera initialization | Retail-owned construction, not a byte-copy contract |
| Clone | 932b50 requests 3c0h bytes through 881f30; calls 932690 with destination in ECX and source on the stack; returns EAX or zero | Native allocation is permitted only with a future verified owner-thread host and allocator lifetime |
| Copy constructor | 932690 calls base copy at 91ffe0, initializes vtables, copies through +3bch, clears +100h and returns with RET 4 | New reference count starts at one at +4h; cache invalidation means projection is rebuilt when needed |
| Set_Transform | 9312f0 calls 9201a0 to copy 12 dwords and invalidates +100h; RET 4 | Can update other object state in the base path. Tests cover a fresh, unbound clone |
| Destructor | 9312d0 installs camera vtables and tails to 91fc10 | Invocation alone does not establish when the renderer has finished borrowing the camera |
| Renderer binding | 8fe6ae reads the mesh renderer from VA 134b0e8 and 8fe6b9 writes the RenderInfo camera to its +4h field | A borrowed pointer write. The ordinary scene path is not a scoped camera swap and also mutates render state and deletion queues |

The Unicorn fixture executes the claimed Clone, copy constructor, base
copy and Set_Transform ranges with a synthetic allocator and source
virtual query. It verifies successful return and allocation failure,
separate-object size and reference initialization, cache invalidation,
source unchanged by the setter, destructor-independent stack behavior,
callee-saved registers and restored SEH predecessor. This is not a
real-driver test of camera retirement or exception unwinding.

### Offline transaction and deadline

PresentationCamera reuses NormalFramePipeline and its snapshot
generation and device epoch. It is disabled by default even in the
offline adapter. The test backend saves an owned renderer binding,
clones a distinct camera, and changes only that clone's pose. It can
attempt an identical snapshot or a quaternion/translation blend using
the existing QPC window fraction. Both endpoints must match the camera
identity and epoch and be consecutive generations. Projection and
viewport remain the authoritative values of the clone source; no
flat CameraClass copy or animation-time advances are used. Existing
OwnedPose values can supply future object transforms independently
of animation time. They do not prove native character replay safety.

The adapter checks draw, Present and restoration reserves before entry.
It rechecks after camera preparation and again before Present. A
failed bind is treated as potentially partial and must be restored.
Exceptions from the synthetic draw path, deadline overruns, loss
and restoration failure latch fallback. An overrun before Present
prevents it; a Present that overruns cannot be undone. Binding and clone
stay owned until the backend proves complete retirement. Across an
epoch change it does not write the old renderer slot. The registry
fixture refuses release before the host acknowledges teardown. It
also verifies the input-camera binding and authoritative clock
increment remain intact. Restoration and retirement callbacks must be
nonthrowing and acquisitions must fail without transferring hidden
ownership.

### Live blocker and next proof

There is no native adapter from the limiter into this transaction.
Before attempting even an identical visual frame, trace the renderer
camera slot at VA 134b0e8 +4h through the scene call, sorting/flush,
failure exits and a device epoch change. Prove what additional viewport,
projection, render target, cache, visibility and pending-delete state
must be restored and when retained references can be released. Then
bind the simplest isolated identical-frame route and test rollback
on that backend. Restoring one pointer alone is insufficient. Neither
raw Clone nor WW3D::Render is approved for the limiter on the current
evidence. The callback remains dormant. Live rendering, interpolation
and resource leases remain disabled. The 0.20 Windows package has
not yet been practically accepted.

## 0.22-dev native components and reported Windows run

Alex reported 0.21-dev exited with code 0 after 15,360 updates and
464.051 s of eligible time. The update rate was 30.2466 Hz, logic
5.02–5.04 Hz and animation time 997–999 ms/s. There were 15,358
successful Present calls and no HRESULT errors. The run logged 2,493
camera samples, zero observed identity changes and zero reset requests.
The subjective stability assessment is still pending.

| Reported wall time | p50 ms | p95 ms | p99 ms | max ms |
| --- | ---: | ---: | ---: | ---: |
| Engine update | 3.0399 | 7.2911 | 9.8917 | — |
| Display Draw envelope | 1.9944 | 3.0687 | 5.3405 | 96.7424 |
| Cleanup | — | 0.0005 | — | — |
| Present | — | 0.0697 | — | 22.852 |
| Limiter wait, 15,310 samples | 29.9668 | 31.6498 | 32.5443 | — |

Reported EXE SHA-256:
0b5819115f9a79a9c5e0d4c5085d34e249ce2556986ef18ba6ba19371f08e065.
Reported native trace SHA-256:
F3264BA66A03490D59CE02FCC1B5AFE4F397F00FA61E9D15BB23389D86012E35.
No original JSONL was available for independent validation. These timings
provide the pending 0.19/0.20 measurement evidence. They are overlapping
observations, not a complete frame-service result. Neither high wait
percentiles nor low Present p95 bound a future draw. Draw and Present
maxima are large enough to overrun a prospective extra-frame window.

### Renderer camera slot and backend

The pinned binary check covers three direct writes to the +4h camera
slot of the renderer at VA 134b0e8. The scene overload writes at
8fe6b9, the object overload at 8fe775, and a separate path at 7b6e8a.
At 948e75 and 948fab the native renderer retrieves the pointer and
dispatches through it. Static-sort rendering calls Flush from 9580b6;
the normal scene, object and scene-flush routes call Flush and/or
Clear_Pending_Delete_Lists. No normal-return restoration contract
follows from those calls. Device reset uses this renderer at 908415,
then reaches resource release at 908421. Initialization writes the
renderer global at 90ae1b; shutdown clears it at 90b7ca. This pins
direct routes, not every possible indirect reader across effects,
map turnover and error paths.

NativeCameraSlot implements the narrow shared-slot operation for a
host with a verified owner, live camera identities, renderer lifetime
and release fence. NativeCameraCalls ties its Clone, Add_Ref, Release_Ref
and Set_Transform calls to 932b50, 87530, 87540 and 9312f0 with the x86
thiscall ABI. The reference helpers increment/decrement +4h and dispatch
vtable slot zero at zero. No flat CameraClass copy is used. A clone is
cached only for a matching identity, projection revision and epoch.
A validated quaternion/translation pose can be written to that clone
before binding. The tactical source pointer is never replaced. Binding
retains the original camera. Restore checks the original slot address,
current epoch and expected clone before writing, then releases the
previous reference. On loss or an unexpected writer it refuses a stale
write and holds the references pending explicit retirement proof.

Frustum-valid zero at the sampled camera boundary is expected.
Set_Transform clears CameraClass +100h at 9312fd before the observer
at 74260e; Update_Frustum uses the byte to decide whether to recalculate.
It describes cache invalidation, not an invalid camera or a lost device.

The slot mechanism is a component for the 0.21 presentation transaction.
It does not establish renderer-wide restoration or provide a live host.
On a real reset the host must determine the release/reacquire boundary
and prove no borrow survives through scene and mesh flush. A renderer
pointer transition and one stable 0.21 play session do not prove this.
Stage B also needs a verified basis/projection conversion for measured
camera poses and a render route independent of tactical picking.

### Stage A: saved back-buffer image, no repeated scene traversal

IdenticalFrameReplay is a separate offline-verified native API backend.
It uses typed D3D9 COM calls to GetBackBuffer, CreateRenderTarget,
surface GetDesc and Release, StretchRect and Present. It allocates a
non-multisampled target outside the wait phase. The proposed producer
captures an already rendered full back buffer after EndScene and before
ordinary Present. During the original wait, the consumer can copy
that exact image to the compatible back buffer and call Present.
The candidate calls no update, script, camera, particle, lighting or
WW3D sync operation. It does not re-render objects or claim interpolation.

SingleLoop supplies the one-offer limit and deadline. The backend
rechecks dimensions, format, scene state and epoch and reserves copy,
Present and guard time. It checks again after acquisition and copy.
Loss, errors and overrun latch fallback. A failed or late Present
cannot undo submitted work. Default-pool references are kept until
the owner-thread host proves a valid release boundary. They must be
drained before D3D9 Reset when the driver requires it. A release
failure blocks further attempts. There is no live installation
or automatic renderer substitution.

The fake COM vtable test executes the actual ABI calls and checks
argument values, reference balance, single offer and fault fallback.
The remaining native proof is a real-driver capture/restore experiment
under a verified swap chain and cooperative state: full-image copy
support, non-MSAA format, capture outside BeginScene/EndScene,
post-Present/failed-copy back-buffer semantics and full overwrite
by the next ordinary frame. Verify owner, release-before-reset
and swap-chain recreation on both successful and failed recovery.
Only then attach a guarded identical-image offer to the wait.
This cannot demonstrate smooth motion. A genuine interpolated
frame remains a separate Stage B requiring a scene-less or otherwise
proved isolated draw path and complete state restoration.

## 0.23-dev BFME replay host and native integration decision

The host now sequences the existing pixel replay backend from BFME-shaped
events. The normal-update sequence invalidates pending offers. Only an
eligible pre-Present capture followed by success on the same device can
arm the original limiter wait. The host checks device identity, owner
thread and epoch, uses the native unsigned millisecond delta, and
consumes at most one scheduled offer. Unknown scene, image or swap-chain
state denies capture. The supported surface subset is non-MSAA
X8R8G8B8/A8R8G8B8 with equal extent and format. The backend still
checks both COM copy results and timing before extra Present.
A failed or late submission latches fallback and cannot undo GPU work.

The pinned image loads the same device global VA 1340534 for EndScene
(909000), Present (909039) and Reset (90845d). At 909011 EndScene calls
vtable +A8h, but its result is overwritten before Present and helper
958910 runs in between. The existing pre-Present probe cannot by itself
certify a successful EndScene or a complete, reusable image. The
ordinary Present at 909045 calls +44h with four null arguments. Failed
Present can reach Reset_Device via 909091; the actual Reset at 90846a
passes VA 13400c4 to +40h. A stable device pointer therefore does not
identify a device epoch. Before any activation, acquire independent
EndScene success, image validity and swap-chain evidence and intercept
every required reset/teardown boundary while release is legal. The
limiter reads previous time at VA 12ed518 and compares to ESI at
6bf67. The host never writes those inputs. Its caller must furnish a
fresh reading of the same native clock and captured limiter interval.

Fixture coverage includes default-off, wrong owner, missing flip,
device mismatch, normal/extra Present failure, format and MSAA
rejection, deadline, timer wrap, stale capture and release before
epoch change. COM calls are exercised with an in-process vtable
fixture. The production payload registers no host callbacks. No
launcher action calls this backend.

The remaining release contract is an actual BFME owner-thread fence
covering Reset retries and teardown, including a failed retirement
attempt. A caller must treat failed retirement as a failed integration
precondition, never as permission to release an old native pointer
or to alter the original Reset call. The actual BFME swap-chain
configuration, StretchRect support and full normal overwrite after a
denied/failed extra Present still need driver/scene evidence. No
successful extra Windows Present has been established.

At 958910 the binary reads VA 134b280 and optionally dispatches COM
slot +38h. Negative HRESULT routes through 0xafd550. The matched
DX8WrapperEndSceneHelper.cpp identifies the interface as
IFEBrowserEngine2. A candidate EndScene success sample therefore
belongs at 909017 while EAX is still live. The later pre-Present
consumer must require the same update and device, and a normal return
through the helper. It must discard the observation on no-flip and
unwind paths.

The matched device setup uses one backbuffer with DISCARD in windowed
mode and two with FLIP in fullscreen. A successful extra Present can
change which surface the next update sees. Qualify per swap chain,
using actual GetPresentParameters and fresh GetBackBuffer, and begin
with a verified windowed single-buffer device. Even DISCARD requires
proof that the next normal render overwrites the entire surface.

## 0.24-dev native qualification

The named Research Report 06 was absent from the workspace attachments.
The following results come from the requested hypotheses, the pinned
BFME1 binary and matching reconstruction sources.

* The diagnostic payload observes the actual EndScene receiver at
  909005 and its HRESULT at 909017. The original COM call at 909011
  stays in place. The existing preserving shim replays the displaced
  instructions. Pairing is scoped to the owner-thread update and the
  observed wrapper invocation. A separately reported device EndScene
  HRESULT is correlated by update/frame identity with the original
  Present entry and records whether the devices matched. This is
  observation only. A scope without a matched normal wrapper return
  is not published as a completed pair.
* The complete helper at 958910 was pinned. The null COM dispatch
  skips work. Slot +38h can raise through the error helper at afd550
  after a negative HRESULT. Present entry is downstream of normal
  helper return. Inner EndScene success by itself cannot authorize
  capture. No native capture hook is installed.
* The dormant replay backend reads GetSwapChain(0) and
  GetPresentParameters through D3D9 COM. Qualification requires one
  backbuffer, windowed DISCARD and no MSAA, plus the existing surface
  and epoch checks. Qualification does not prove complete overwrite
  or cooperative state after an extra Present.
* Camera restoration now waits for quiescence. It accepts a different
  slot content only if the host can attest the write belonged to this
  exclusive pass, in the same slot and epoch. The three pinned writes
  at 8fe6b9, 8fe775 and 7b6e8a explain why clone-pointer equality is
  too restrictive across nested passes. They do not authenticate a
  writer or provide a live fence. The fixture tests both accepted
  sub-pass writes and rejected foreign writes.
* 93a810 resolves to SortingRendererClass::Flush. Its matched body
  drains state and releases references. WW3D's scene overload calls
  the same flush sequence as helper 8fd840, inlined at 8fe6d1–8fe706.
  It flushes meshes, consumes static lists, flushes sorting, then calls
  Clear_Pending_Delete_Lists at 8fe706 as a separate operation. Skipping that last call alone does not isolate
  queue ownership. A direct repeat of this call graph is ineligible.
  No isolated scene dispatch or interpolated draw is enabled.

Remaining live requirements include legal pre-Reset/Destroy release
on every branch, confirmed reset result and requalifying the new
epoch, map invalidation and real-driver proof of full overwrite
after a failed or denied extra Present. The package can test the
EndScene result observer while leaving those rendering paths dormant.

A direct rel32 search in the pinned text found Reset_Device branches
at 8fe2bc, 908e73, 908e86, 908e99, 908ea8, 908fca, 909091,
9092ab and 90b392. Central retirement would need to precede the
release sequence at reset, regardless of which caller was involved.
The wrapper can bail out before reaching COM Reset at 90846a.
The HRESULT first survives at 90846d and moves to ESI at 90847a.
The device teardown at 907bd0 calls COM Release and clears the
global at 907bd3. It is an independent retirement boundary. This
direct search does not exhaust virtual dispatch, initialization
failure or scene teardown. A device-global clear is too late to
prove safe release.

The matched Begin_Render at 8fe280 can itself enter device recovery.
It resets dynamic vertex/index buffer access, updates capture state
and changes viewport/clear state. The default RTS3DScene path at
7143b0 resets counters, runs visibility and On_Frame_Update dispatch,
and can queue particles and change shadow readiness. RenderInfoClass
destruction at 923880 follows the drain in the scene overload.
A duplicate invocation of Begin_Render → Customized_Render → End_Render
therefore fails the isolation requirements even with a separate camera
and a frozen animation clock. Before adding an experimental 3D call,
prove isolated queue ownership and a scene path without these mutations.

## 0.24-dev Windows baseline reported by Alex

The supplied result summary attributes 9,728 updates, 9,727 successful
native EndScene results and 9,727 successful Presents to one Windows
session. Sequence, thread and stamp matched for every observed pair.
Engine update rate was 30.2566 Hz, logic 5.028–5.041 Hz, animation
998–999 ms/s. Display Draw p95 was 3.3563 ms, update p95 8.4295 ms,
median limiter wait 29.653 ms and Present p95 0.071 ms. Exit code 0,
no reported faults and no observed reset requests.

Raw SHA-256, independently confirmed per the supplied summary:
`1E48F0FB635C0E3D750D8E452446FD0E47F1FE31CE356C2ED41F3D9EB525F64C`.
The 0.26 follow-up retrieved both files, independently recomputed
the raw SHA-256 and matched all 9,727 sequence/thread/stamp tuples.
The analyzer reproduced the reported normal-path update and Present data.
The observed Present maximum was 20.1181 ms. The nominal midpoint
reserve is not a bound on a native call that has already started.
The sample confirms the ordinary observed path. It does not establish
Reset recovery, displayed FPS or total time for a second scene.

## 0.25-dev replay qualification

The adapter now drains before a reset, teardown or map transition and
stays suspended until the caller supplies successful completion and a
strictly newer epoch. A failed reset or unchanged epoch cannot rearm it.
The phase does not install a fence by itself. Replay also requires
cooperative D3D9 state and separate proof of complete normal overwrite
before executing a backbuffer write. Test coverage includes missing
overwrite proof, simulated device loss, failed reset and epoch reuse.

The separate Windows SDK fixture runs this host with real D3D9 in its
own 320x200 window. It attempts budget denial, a real successful extra
Present, and an injected failure after the copy. It compares all RGB
pixels after a full normal clear and attempts actual Reset after
releasing the saved target. No BFME runtime callbacks are installed.
On the BFME side the matched inner display draw does request a full
color/depth clear on its normal Begin_Render branch. Proof is still
needed that every post-replay branch that presents reaches an accepted
full clear/overwrite of the same swap chain, and that every reset or
destroy drains while references remain valid. No additional 3D draw or
camera substitution is admissible on the evidence available.

The matched Clear wrapper at 904250 issues zero rectangles and the
target clear flag on the normal color-clear path. It discards the
D3D9 HRESULT. Thus a successful outer Begin_Render does not establish
successful full-color overwrite. A BFME runtime gate needs evidence
from the actual Clear result, target identity, viewport and path
coverage. The standalone probe explicitly checks its own Clear result
and reads back its own full viewport instead.
The pinned call chain for this candidate is display 6eb60c to
Begin_Render, 8fe3aa to Clear, and D3D9 vtable +ACh at 904389.
The immediate result boundary is 90438f. The normal display
flip calls are 6eb66a and 6eb923. Other callers of End_Render
must still be accounted for before accepting a live path.

## 0.25 Windows driver qualification reported by Alex

The standalone D3D9 fixture on Alex's Windows machine reported:

```
case 1: dispatched=0 successful=0 overwrite=1
case 2: dispatched=1 successful=1 overwrite=1
Reset HRESULT: 0x00000000
case 3: dispatched=1 successful=0 overwrite=1
CreateDevice HRESULT: 0x00000000. Replay probe: PASS
```

This qualifies its own device, full surface clears, successful duplicate
Present and Reset, and injected failure after the copy. It does not
qualify the BFME device lifetime or future BFME overwrite paths.

## 0.26 scoped live BFME capture

The existing 909039 pre-Present detour can now run one bounded native
capture per explicitly enabled diagnostic session. It requires the
actual 909017 EndScene success, normal return through the helper, the
same device, owner thread, update and stamp, and a flip request.
The backend tests device cooperation and windowed one-buffer DISCARD
without MSAA. It compares GetRenderTarget(0) with the actual backbuffer,
limits allocations to 2560x1440, and copies to its own target. The
temporary references, including the saved surface, are released
synchronously before the original Present at 909045. This scope does
not cross a limiter, reset, map or destroy boundary. The original
Present timing begins after the optional capture. The compiled x86
fixture verifies both default-off and opt-in behavior, COM argument
passing, copy direction and zero retained references at stock Present.

Holding a saved target to the limiter would cross original Present
failure recovery and engine cleanup. The retirement hooks at reset,
destroy and map boundaries must be proven for that longer scope.
Primary-backbuffer replay also requires an accepted next overwrite:
90438f carries the actual Clear result, while Begin_Render alone
cannot establish it. An alternative presentation swap chain would
avoid writing the primary backbuffer but needs its own HWND, pacing
and reset validation. Re-entering the stock 3D draw remains higher
risk because its shared sort queues, pending-delete lists and scene
updates are destructive. No safe isolated 3D route has been proven.
Research Report 06 was retrieved via the attachment connector. Its
helper, EndScene and Present addresses match the pinned image.
Capture additionally requires the native browser COM global 134b280
to be null. The report's description of 13405c4/13405c8 as scene flags
is unproven: End_Scene copies one into the other then clears the
source, so the pair is not an authoritative outside-scene test.
The five Reset callers listed there are a subset of the nine direct
branches inventoried above. The suggested Destroy site 90b7ca
clears the renderer global. It does not replace the device Release
boundary at 907bd0. The proposed unconditional camera restoration
remains ineligible without exclusive ownership and quiescence.

## 0.27-dev native outer-loop architecture

Research Report 07 was read and checked against the pinned 1.03 image.
The proposed native direction replaces the replay experiment. Existing
replay, backbuffer capture, CameraClass cloning, SyncCreditTracker and
their tests are retained as references.

* 6bef7–6bf15 computes the retail wait using [EBX+8], the float at
  12a72a4, the numerator at 1075c68 and an additional integer term
  through [12a7244] before conversion. Replacing it with 16/17 ms
  globally would discard scheduling inputs. The retail loop also
  publishes elapsed and wait accounting at 6bf23/6bf3c/6bf42.
* 6e943 is the +80h virtual client-subsystem call. At 6e93c the
  3783 ILT resolves to 336f50, the ScriptEngine debug freeze predicate.
  The original 6e951 branch runs after the two subsystem calls,
  debug frame publication and +80h client work. It writes GameClient
  +C4=0 before the +90h Draw tail at 6e96b. The normal arm sets +C4=1
  and ends at 6ea84–6ea92. These are native Draw dispatches with
  different preceding contracts.
* The phase/divisor/ratio are at +30/+34/+38. The ordinary route
  updates and clamps ratio before invoking +7c. The >6 route resets
  the phase to 1, calls +7c, and can restore the old phase and ratio
  when client advance is refused. A fixed 200-ms counter or capped
  catch-up would miss the retail retry semantics. The frozen tail
  does not publish an intermediate ratio. The consumer scan below
  identifies some Draw-side reads without establishing general unit interpolation.
* 742920 is a scroll method receiving a Coord2D pointer and returning
  flags with ret 4. 744530 is a stateful thiscall dispatcher with
  zoom/pitch/rotate easing and logic-frame/waypoint state. Neither
  supplies an independent input sample or a pure pose evaluator.
* 060 guards a scene update range. 062 guards the camera region
  6eb54e and particle update 6eb55d. These do not cover the
  fast-forward branch at 6f40e3 which adds an unconditional frame
  length, or the ordinary Sync call at 6f413d which still executes
  on zero delta. They also do not isolate UI/script/terrain effects.
  Thus advance=0 and the tested marker cannot qualify active gameplay.

Feature 063 installs a guarded trampoline at 6e910. Exact marker 1
with no network and valid client/display pointers reaches the pinned
retail 6e951 tail before the normal update prefix. On normal Draw
return it restores the prior client advance byte only if the client
pointer still matches. This matters because the *next* ordinary
+80h client update reads the byte before the normal path sets it again.
No exception/unwind or object-reuse contract is established. Other cases restore
flags, replay all five original prologue bytes and continue at 6e915.
The Unicorn fixture proves the conditional stack paths, native client
advance write, normal-return restoration, changed-client refusal and
display receiver. The package shares the initial
zero marker with 060/062. It installs no writer, limiter bridge,
scheduler or camera mutation. Therefore the only reachable in-game
path in this build is the original one.

The remaining alternative with fewer side effects is to isolate
updates on the regular native Draw path and validate a scoped render
pose over the existing W3DView. Dispatching the unqualified debugger
tail at twice the rate would neither preserve active gameplay state
nor smooth camera input. Re-entering the limiter or duplicating
pixels offers no solution for those contracts.

### Ratio consumer follow-up

A bounded instruction scan followed direct loads from TheGameEngine
at VA 12ed524 up to their next branch, call or receiver clobber.
Nine +38 access sites were found: 29bd36, 411b57, 41cfb4, 41d0c0,
41d17a, 7265f0, 75f45c, 762ce4 and 76bf9e. In particular 7265f0
is inside W3DStatusCircle::Render, which selects a frame fraction.
41d0c0 and 41d17a are rope position helpers, 762ce4 an attachment
transform and 76bf9e an animation update. The field demonstrably
has Draw-side consumers. The scan does not enumerate indirect
receivers or establish an alternate-time contract for all consumers.
No general unit interpolation or frame-count cap was verified.

## 0.28-dev display-side isolation

The native frozen byte at [ESP+17h] is tested at 6f40a8. Its taken
branch reaches 6f4104, so the fast-forward camera/clock writer at
6f40e3 is already bypassed by the 063 frozen dispatch. The ordinary
track fade update at 6f4122 and Sync at 6f413d remain reachable
even with zero client delta. The 063 display isolation gate at
6f4109 now bypasses both, including the clock write, for exact marker
1 only. It supplies the stack slot consumed by the original cleanup
at 6f414d. The relocated normal path retains the original internal
branches and both call targets.

At 6f43e3 the retail frozen path can return to 6f41c0 depending on
tactical view, mode and pause. The new marked path exits that loop
via 6f4425. This eliminates repeated iterations through that branch.
The separate tiled screenshot iteration is outside this guarantee,
so screenshots cannot be included in any later qualification merely
by enabling the loop gate.

The matched inner display flow still reaches shroud rendering, Taint
update, overlay update, UI RenderLock sections and native scenes.
The 060 gate does not suppress the particle submission at 714719.
That submission is renderer work and cannot simply be skipped without
understanding ownership of the queue and what the next stock frame
will consume. UI draw also reaches APT/timed state beyond the gates.
Barring menus and network play does not bypass all of these paths
during a campaign. The extra path is therefore exercised with a
synthetic marker only. No writer is installed in BFME.

Prototype alternatives considered:
* Shortening the outer limiter would also retime its services and
  accounting. The 063 entry only guards GameEngine::update. Restoring
  the client advance byte does not restore the outer pacing inputs.
* Reusing the stock frozen Draw path retains native renderer lifecycle
  but requires the above isolation and a real bounded write contract
  for UI, scene and camera state. The new binary gates are a useful
  partial implementation of that approach.
* Entering the inner Draw directly bypasses the proven clock writers
  but needs explicit owner, viewport and render-lock state and retains
  shroud/Taint/UI mutations. It provides no safe shortcut.
* A source-level split between advancing state and submitting existing
  render data would let the same code own the presentation schedule,
  UI and scene lifetimes. Prefer qualification of that narrow slice in
  the reconstruction if the binary path still needs unrelated patched
  callsites for each reachable subsystem. No reconstruction baseline
  was changed in this development branch.

Concrete remaining UI source boundaries: the overlay update at 40ee90
pre-decrements its frame counter or fade value and can zero its stored
state. The APT step reached from 465b4e calls 892040, which can flush
and queue commands and move g_bfmeArenaCursor by -0x60. These must
remain coupled to their retail owner; skipping the step without
separating command consumption from drawing has not been proven safe.
In contrast, the new terrain-track bypass excludes a known release
path: the matched update can remove a track from the used list and
return it to the free list even during a frozen draw.

## 0.29-dev architecture decision and source experiment

Reviewed the matched GameEngine_execute.cpp and GameEngineUpdate.cpp
outer pacing and client phase paths, GameEngineFramePacing.cpp client
and network work, W3DDisplayDraw.cpp and W3DDisplayRva006EB500.cpp,
W3DViewUpdateCameraMovementsBfme.cpp, RTS3DSceneCustomizedRender.cpp,
WW3DRenderScene.cpp, the overlay owner and APT arena body, and the
terrain/particle/shroud/Taint calls they reach. Report 07 remains the
starting hypothesis. The 0.28 tests established clock isolation on a
marked dispatch but do not validate the full call graph.

### Binary and C++ alternatives actually tried

The binary 063 route enters the retail frozen Draw while skipping the
client/logic prefix. With 060/062 and the newer Sync and frozen-repeat
gates it avoids those updates in installed-code Unicorn tests. It
does not isolate the outer GameEngine::execute services, APT arena,
renderer queues, or view state. Entering the inner display body
would bypass the explicit Sync call and still run those shared
subsystems. Raising the outer iteration rate would change timing
inputs outside the gated function.

The separate 064 C++ experiment reconstructs the rendering half
of the overlay owner at 40ee90. The exact zero-based marker branches
to the original prologue for all values other than 1. On a marked
call it reads the existing image record and alpha at +120 and +11c,
derives its color, and invokes the original key-checked renderer
at 40e2f0 with its three arguments and RET 12. It does not decrement
the countdown or fade, zero the record, retain pointers, or change
the update path. This is a deliberately narrow current-state redraw;
it does not need to reproduce the next frame's fade decrement.
VC7.1 compiled and linked the CRT-free overlay into the hybrid cave
after adapting the native thiscall explicitly. The installed PE
test executes both branches and checks the frame state, registers,
EFLAGS, stack, LastErrorValue, and call arguments with a mocked
native draw callee. It does not qualify live resource lifetime.

The successful small boundary demonstrates that the hybrid can host
isolated C++ replacements. Moving matched large functions as-is
would preserve their coupling: APT 892040 drains and repopulates
the arena, scene dispatch queues particles and flushes release
lists, and shroud and Taint run on the inner display path. Their
state must be published or consumed with explicit ownership.
Camera movement also combines scripted progression with the
view/projection subsequently read by picking and culling. Matching
a function's bytes alone does not provide those contracts.

### Stop decision and independent improvements

Choose a source-level split for the narrow scheduling/display slice
if native 60 FPS is pursued again: GameEngine execute/client phase,
W3DDisplay/View, scene queue submission/retirement, and the relevant
APT, particle and visibility endpoints. This does not require
rebuilding game logic, campaigns, assets or D3D9. The hybrid remains
economic for self-contained rendering changes with pinned native
contracts. Continuing the global FPS target by adding independent
binary gates around shared render ownership is not economic on the
current evidence. There is no automatic follow-up 60 FPS cycle.

G-02 can proceed independently once the active Moria effect and its
asset overrides are identified. G-03 needs effective clip/rate and
hit cadence evidence before changing any visual multiplier.
Graphics-quality and UI changes can use the existing isolated
installation and compare one change at a time. Frame pacing work
can use the existing PresentMon and cadence baselines at the
original rate. Windows launcher/install compatibility remains
independently testable. No visual or gameplay fix was claimed
for these items in this package.

## 0.31 Unified Edition — pacing audit & profile isolation

- No new render-loop producer or fake 60 FPS mode is introduced; the dormant
  `060..064` stack remains unchanged and inactive (`marker == 0`).
- **Frame-pacer audit (`068-frame-pacer`, `RVA 0x0006BF42`):** Retail BFME 1
  truncates `(int)(1000.0f / 30.0f) = 33 ms` (~30.25–30.30 Hz live), and
  `W3DDisplay::draw` advances `WW3D::Sync` by `TheW3DFrameLengthInMsec = 33 ms`
  per client frame (`30.303 * 33 ms = 1000 ms/s`). Exact `30.000 Hz` QPC pacing
  therefore runs ~0.85–1.0% slower than retail's `33 ms` cadence. In `0.31`,
  `068-frame-pacer` defaults to **Mode 0 (Original retail)**, adds a qualified
  **Mode 1 (CPU-saving original 33 ms cadence via `bfme_timeGetTime` + `Sleep(1)`
  until <=2 ms remain, handing back to retail's loop for exact ~30.25 Hz speed)**,
  and labels **Mode 2 (30.000 Hz QPC Bresenham)** explicitly as *Experimental*.
  All active modes automatically bypass when `TheNetwork != NULL` (`0x012F7714`)
  or when retail's frozen-clock flag (`0x012ED8B0`) is set.
- **Profile isolation (`069-unified-profile`):** Adopted from `0.30-Codex`
  (`0x00085D86` ANSI, `0x00085E68` UTF-16LE), redirecting `%APPDATA%` user data
  to `BFME-Modern-031` without touching the registry or other editions.

