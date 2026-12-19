# 065-modern-gfx: Native Graphics Modernization (BFME Modern 0.30-Gemini)

Opt-in native Direct3D 9 graphics upgrades compiled with MSVC 7.1 into `.bfmemod`:

- **Multi-stage Anisotropic Filtering (`BFME_MODERN_AF=4|8|16`)**:
  Hooks `TextureFilterClass::_Init_Filters` (RVA `0x00920EA6`). Retail BFME 1
  hardcodes `D3DSAMP_MAXANISOTROPY = 2` and strips anisotropic filtering from
  texture stages `1..7`. This hook clamps the requested level to
  `D3DCAPS9::MaxAnisotropy` (`CurrentCaps + 0x74`), enables anisotropic +
  trilinear filtering across all 8 texture stages, and updates the device
  sampler state.
- **Water Trilinear & Anisotropic Filtering (`BFME_MODERN_AF=4|8|16`)**:
  Hooks `WaterRenderObjClass::drawSea` (RVA `0x007A3B28`) right after retail
  sets `D3DSAMP_MIPFILTER = D3DTEXF_POINT` and linear min/mag on stage 0,
  upgrading water sampling to trilinear mipmaps and anisotropic filtering.
- **High-Resolution Bloom/Glow Render Targets (`BFME_MODERN_BLOOM_RES=512|1024`)**:
  Hooks `ScreenHilightFilter::init` (RVA `0x007D6BF0`) and
  `W3DScreenSmokeGlowFilter::init` (RVA `0x007DBA00`) to upgrade the glow
  render-target size in `g_bfmeDefaultCU`/`g_bfmeCurrentCU` from retail's
  `256x256` to `512x512` or `1024x1024`, clamped to `MaxTextureWidth/Height`.
- **Volumetric 3D Shadow Buffer Expansion (`BFME_MODERN_SHADOW_BUF=1`)**:
  Hooks `W3DShadowHelperManager::ReAcquireResources` (RVA `0x007B983D`) to expand
  `SHADOW_VERTEX_SIZE` (`4096 -> 16384`) and `SHADOW_INDEX_SIZE`
  (`8192 -> 32768`, safely within 16-bit index limits) for large battles.

When environment variables are unset or zero, retail behavior is unchanged.
