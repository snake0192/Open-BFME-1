# 066-modern-display — Borderless Fullscreen & Hardware VSync (BFME Modern 0.31)

Opt-in native display controls compiled with MSVC 7.1 into `.bfmemod`:

- **Borderless Fullscreen Windowed Mode** (`BFME_MODERN_BORDERLESS=1` with `-win`):
  strips window chrome at creation (`RVA 0x0005F42B`, `InitializeAppWindows`) and
  positions the client area pixel-exact (`RVA 0x0090B160`,
  `DX8Wrapper::Set_Render_Device`) during device setup. Driver behavior on Alt+Tab needs gameplay verification.
- **Hardware VSync Control** (`BFME_MODERN_VSYNC=on|off`): sets
  `D3DPRESENT_PARAMETERS::PresentationInterval` before `CreateDevice`
  (`RVA 0x0090AF6E`) and `Reset` (`RVA 0x00908464`).
- **0.31 Reset_Device Hardening:** `modern_display_reset_present_params` updates only the presentation interval. Window style and position are
  handled outside the reset hook.
