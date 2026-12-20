# BFME Modern Android 1.0 – Architecture & Technical Analysis

**Branch:** `alex/android-port`  
**Reference Base:** `BFME Modern 0.31 – Unified Edition` (`alex/modernization-unified` @ `b762573ac0723bf85460d847428559543e951391`)  
**Target ABI:** `arm64-v8a`  
**Minimum Android Version:** Android 8.0 (API 26, `minSdk 26`, `targetSdk 35`) — required for reliable Vulkan 1.0/1.1, AAudio, Storage Access Framework (SAF) document trees, and `DisplayManager` external display support.

---

## 1. Evaluation of Porting Approaches

### Approach A: Pure Native ARM64 C++ Engine Port
- **State of Open-BFME-1 (`b762573a`):**
  - Total retail code: `9,702,173` bytes.
  - Currently linked (even on Windows MSVC 7.1 x86): `3,427,362` bytes (~35.3%), with `87,443` unresolved symbols, `6,589` COMDAT conflicts, `371` raw x86 `gen_asm/` dump files, and `1,151,365` bytes of generated/assembly code.
  - Engine dependencies: 32-bit x86 MSVC ABI, Win32 API, Direct3D 8/9, Miles Sound System (`mss32.dll`), Bink Video (`binkw32.dll`), STLport.
- **Verdict:** **Not feasible today** as a standalone playable Android game. Compiling `game/` with Android NDK cannot link a runnable executable until the remaining ~65% of the engine is decompiled and decoupled from Win32/D3D9/Miles/Bink.

### Approach B: Pure Compatibility-Only Wrapper
- Running `lotrbfme.exe` inside a generic external emulator (e.g., manual Winlator setup) fails the requirement for a standalone, integrated Android application with RTS-grade controller/touch controls, safe SAF import, 0.31 Unified delta patching, and external display support.

### Approach C: Hybrid Android Port (Selected)
- **Native Android ARM64 Application & C++20 NDK Core (`libbfme_android.so`)**:
  - Native **BFMD1 Delta Patcher**: Byte-for-byte compatible with `BFME Modern 0.31 – Unified Edition` (`create_unified_delta.py`), applying open-source 0.31 deltas locally to the user's legally imported German 1.03 installation.
  - Native **BIG Archive Validator**: Parses `BIGF`/`BIG4` headers and entry tables to verify completeness and integrity of imported `.big` archives without shipping copyrighted assets.
  - Native **Options.ini & 0.31 Config Engine**: Manages Custom LOD, ScrollFactor, Ultrawide Hor+, Camera height/FOV, Anisotropic Filtering, Shadows, Bloom, Water, and Frame Pacer (30/60 FPS) while preserving original simulation speed.
  - Native **RTS Input Engine**: Full Gamepad/Controller mode (virtual cursor, box-select, camera pan/zoom/rotate/tilt, unit groups, customizable keymaps, deadzone/sensitivity), Touchscreen mode (tap/drag-box/pinch-zoom/pan disambiguation + virtual HUD), and external Mouse & Keyboard pass-through.
  - Native **GPU Capability Probe & Surface Renderer**: Queries real OpenGL ES 3.0 / Vulkan capabilities (Adreno, Mali, Xclipse) and selects optimal presets and fallbacks.
  - Native **External Display & RayNeo AR Glasses Manager**: Uses Android `DisplayManager` to detect secondary displays, adjust aspect ratio / Hor+ widescreen, and scale UI.
  - Native **Compatibility Runtime Orchestrator**: Prepares an isolated Wine WoW64 + Box64 + DXVK (D3D9->Vulkan) / WineD3D (D3D9->GLES) execution environment when a compatible ARM64 runtime bundle is present in app storage, mounting the user's imported BFME 1 installation and isolated 0.31 profile.

---

## 2. Target Hardware Characteristics

- **Retroid Pocket 6 (ARM64 Handheld):** Snapdragon-class Adreno GPU (Vulkan 1.1+ / Turnip-compatible), integrated XInput/Android gamepad controls, 16:9 landscape display, active cooling, USB-C DisplayPort Alt Mode for external screens / RayNeo AR glasses.
- **Samsung Galaxy Fold 8 (ARM64 Foldable):** Flagship ARM64 SoC (Adreno/Xclipse class GPU, Vulkan 1.1+), dual-aspect displays (cover screen + large inner foldable screen), high-DPI touchscreen ideal for RTS touch gestures + Bluetooth/USB mouse/keyboard/controller, DeX / external display output.
- **RayNeo AR Glasses / External Displays:** Standard Android secondary display via USB-C DP Alt Mode (typically 1920x1080 16:9 landscape), handled via Android `DisplayManager` with controller input routing.

---

## 3. Windows 0.31 Modernization Mapping

| BFME Modern 0.31 Feature | Android Status | Implementation |
|---|---|---|
| `BFMD1` Delta Distribution | **Adopted (Native C++)** | `bfmd1_patcher.cpp` in `libbfme_android.so` |
| Isolated Profile (`069-unified-profile`) | **Adapted** | App-private `files/profile/` with SAF save import/export |
| `Options.ini` (Custom LOD, ScrollFactor, Hor+, Camera) | **Adopted (Native C++)** | `options_ini.cpp` + Android Graphics/Display UI |
| `065-modern-gfx` (Aniso, Shadows, Bloom, Terrain) | **Preserved via 0.31 Delta + DXVK/Vulkan** | Applied to user's `lotrbfme.exe` + DXVK config |
| `066-modern-display` (Widescreen/Ultrawide/FOV) | **Preserved + Android DisplayManager** | Dynamic aspect ratio for Fold/Handheld/External/AR |
| `067-player-camera` | **Preserved via 0.31 Delta + Input Bridge** | Mapped to Controller right stick & Touch pinch/rotate |
| `068-frame-pacer` (30/60 FPS, intact sim speed) | **Preserved + Android Frame Pacing** | Configurable 30/60 FPS cap, simulation speed locked |
| Windows x86 Binary Hooks (direct ARM64) | **Not directly portable** | Executed only inside x86->ARM64 compatibility layer |

---

## 4. Long-Term Modularity (BFME 2 / RotWK Ready)

The Android codebase strictly separates:
1. `cpp/core/` — Platform-independent `BFMD1` patcher, `BIG` archive parser, `Options.ini` model, RTS input state machine.
2. `cpp/android/` — Android NDK JNI bridge, `ANativeWindow` / GLES3/Vulkan prober, compatibility runtime orchestrator.
3. `kotlin/ui/` — Material3 Android UI (Home, Graphics, Display, Controls, Performance, Management, Import Wizard).
4. `kotlin/platform/` — SAF file import/export, `DisplayManager` external display support, `AudioManager` focus/lifecycle, gamepad/touch/mouse input routing.
