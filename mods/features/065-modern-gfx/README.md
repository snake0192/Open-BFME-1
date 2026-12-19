# 065-modern-gfx — Native D3D9 Graphics Upgrades (BFME Modern 0.31)

Opt-in native C++ graphics upgrades compiled with MSVC 7.1 into `.bfmemod`:

- **True 4x/8x/16x Multi-Stage Anisotropic Filtering** (`RVA 0x00920EA6`,
  `TextureFilterClass::_Init_Filters`): upgrades stages `0..7` with trilinear
  mipmaps and GPU-clamped `D3DSAMP_MAXANISOTROPY` (`BFME_MODERN_AF=4|8|16`).
- **0.31 Terrain AF Clobber Fix** (`RVA 0x006D47BB`, `setTerrainTextureFilters`):
  prevents retail's hardcoded `SetSamplerState(stage, D3DSAMP_MAXANISOTROPY, 2)`
  from downgrading terrain back to 2x AF whenever `AnisotropicTextureFiltering`
  (`BL != 0`) is enabled.
- **0.31 Post-Device-Reset AF Restore** (`RVA 0x0090863F`, `DX8Wrapper::Reset_Device`):
  re-applies clamped `D3DSAMP_MAXANISOTROPY` across stages `0..7` after the successful
  reset tail reaches the hook.
- Water keeps the original sampler path. Native smooth water edges are independent.
- **Experimental High-Resolution Bloom & Smoke-Glow** (`RVAs 0x007D6BF0`, `0x007DBA15`):
  upgrades `256x256` bloom render targets to `512x512` or `1024x1024`
  (`BFME_MODERN_BLOOM_RES=512|1024`), clamped to GPU max texture size.
- **Experimental 4x Volumetric Shadow Dynamic Buffers** (`RVA 0x007B983D`,
  `W3DShadowHelperManager::ReAcquireResources`): expands `SHADOW_VERTEX_SIZE`
  (`4096 -> 16384`) and `SHADOW_INDEX_SIZE` (`8192 -> 32768`) within
  `D3DFMT_INDEX16` bounds (`BFME_MODERN_SHADOW_BUF=1`, 256 KB VRAM total;
  skips expansion when reusing an existing smaller vertex buffer).
