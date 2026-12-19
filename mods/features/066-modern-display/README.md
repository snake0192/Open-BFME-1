# 066-modern-display: Borderless Fullscreen & Hardware VSync (BFME Modern 0.30-Gemini)

Opt-in native display upgrades compiled with MSVC 7.1 into `.bfmemod`:

- **True Borderless Fullscreen Windowed Mode (`BFME_MODERN_BORDERLESS=1` with `-win`)**:
  Hooks `Rva0005F2B0InitializeAppWindows` (RVA `0x0005F42B`) and
  `DX8Wrapper::Set_Render_Device` (RVA `0x0090B160`) to strip Win32 caption and
  border styles (`WS_POPUP | WS_VISIBLE`) and size/position the client window
  pixel-exact at `(0, 0, ResolutionWidth, ResolutionHeight)` (or centered when
  smaller than desktop). Eliminates exclusive-fullscreen Alt+Tab D3D9 device
  resets and mode-switch flicker while preserving full screen presentation.
- **Hardware VSync Control (`BFME_MODERN_VSYNC=on|off`)**:
  Hooks `DX8Wrapper::Create_Device` (RVA `0x0090AF6E`) and
  `DX8Wrapper::Reset_Device` (RVA `0x00908464`) to configure
  `_PresentParameters.FullScreen_PresentationInterval` (`VA 0x013400F8`) to
  `D3DPRESENT_INTERVAL_ONE` or `D3DPRESENT_INTERVAL_IMMEDIATE`.
