// 065-modern-gfx — BFME 1 native graphics modernization (0.31 Unified Edition).
//
// CRT-free C++ payload compiled with MSVC 7.1 and injected into .bfmemod by
// tools/modbuild.py. All upgrades are strictly opt-in via environment
// variables set by the Modern Launcher; when unset or zero, retail behavior
// is preserved bit-for-bit.
//
// Upgrades implemented against verified retail 1.03 addresses:
// 1. True 4x/8x/16x Anisotropic Texture Filtering across all 8 texture stages
//    + Trilinear mipmaps (RVA 0x00920EA6 inside TextureFilterClass::_Init_Filters).
//    Retail hardcodes D3DSAMP_MAXANISOTROPY = 2 and strips ANISOTROPIC to LINEAR
//    for stages 1..7.
// 2. Terrain Anisotropic Filter Fix (RVA 0x006D47BB inside
//    setTerrainTextureFilters). Retail hardcodes SetSamplerState(stage,
//    D3DSAMP_MAXANISOTROPY, 2) on every terrain draw when GlobalData+0x47 is
//    active, clobbering higher AF levels back to 2x. Restores the configured
//    clamped AF level whenever retail's own filter_mode (BL) is active.
// 3. Post-Device-Reset Anisotropic Restore (RVA 0x0090863F inside
//    DX8Wrapper::Reset_Device after Set_Default_Global_Render_States). Direct3D9
//    resets all sampler D3DSAMP_MAXANISOTROPY states to 1 on Reset(), and retail
//    does not call _Init_Filters again. Re-applies clamped AF across stages 0..7.
// 4. Water Trilinear + Anisotropic Filtering (RVA 0x007A3B28 inside
//    WaterRenderObjClass::drawSea). Retail forces D3DSAMP_MIPFILTER = POINT and
//    LINEAR min/mag on water stage 0.
// 5. High-Resolution Bloom/Glow Render Targets (RVAs 0x007D6BF0 and 0x007DBA15,
//    ScreenHilightFilter::init and W3DScreenSmokeGlowFilter::init). Retail
//    hardcodes g_bfmeDefaultCU/g_bfmeCurrentCU size = 256; bfmeHighlightApply
//    dynamically computes 1.0f / size.
// 6. Expanded Volumetric Shadow Dynamic Buffers (RVA 0x007B983D inside
//    W3DShadowHelperManager::ReAcquireResources). Expands SHADOW_VERTEX_SIZE
//    (4096 -> 16384) and SHADOW_INDEX_SIZE (8192 -> 32768) within D3DFMT_INDEX16
//    bounds (256 KB VRAM total; verified zero fixed-size CPU arrays).

typedef unsigned int UnsignedInt;
typedef int Int;

typedef char *(__cdecl *GetEnvFn)(const char *);
typedef long (__stdcall *SetSamplerStateFn)(void *device, UnsignedInt stage, UnsignedInt type, UnsignedInt value);

#define c_getenv (*(GetEnvFn *)0x013593FC)

// Verified DX8Wrapper globals (TextureFilterInitFilters.cpp & DX8Caps::Init_Caps).
#define g_d3d_device   (*(void **)0x01340534)
#define g_current_caps (*(unsigned char **)0x01340578)

// Verified TextureFilterClass per-stage tables (stride 0x14 = 5 ints:
// m_options[0..3], m_selected).
#define g_min_filter_slots ((UnsignedInt *)0x01346BB0)
#define g_mag_filter_slots ((UnsignedInt *)0x01346C50)
#define g_mip_filter_slots ((UnsignedInt *)0x01346CF0)

// Verified bloom/glow render-target size fields in g_bfmeDefaultCU (0x012B4FF8)
// and g_bfmeCurrentCU (0x012B501C), both at offset +0x0C (m_bfmeData[3]).
#define g_default_cu_bloom_size (*(UnsignedInt *)0x012B5004)
#define g_current_cu_bloom_size (*(UnsignedInt *)0x012B5028)

// Verified volumetric shadow dynamic buffer capacities (W3DVolumetricShadow.cpp).
#define g_shadow_vertex_size (*(Int *)0x012BBEC0)
#define g_shadow_index_size  (*(Int *)0x012BBEC4)

enum {
	// D3DCAPS9 offsets inside DX8Caps (Caps begins at DX8Caps + 0x08).
	CAPS_TEXTURE_FILTER_CAPS = 0x48,
	CAPS_MAX_TEXTURE_WIDTH   = 0x60,
	CAPS_MAX_TEXTURE_HEIGHT  = 0x64,
	CAPS_MAX_ANISOTROPY      = 0x74,

	// D3DPTFILTERCAPS bits verified in TextureFilterInitFilters.cpp.
	FILTERCAP_MINFLINEAR      = 0x00000200,
	FILTERCAP_MINFANISOTROPIC = 0x00000400,
	FILTERCAP_MIPFLINEAR      = 0x00020000,
	FILTERCAP_MAGFLINEAR      = 0x02000000,
	FILTERCAP_MAGFANISOTROPIC = 0x04000000,

	// D3DSAMPLERSTATETYPE values.
	D3DSAMP_MAGFILTER     = 5,
	D3DSAMP_MINFILTER     = 6,
	D3DSAMP_MIPFILTER     = 7,
	D3DSAMP_MAXANISOTROPY = 10,

	// D3DTEXTUREFILTERTYPE values.
	D3DTEXF_LINEAR      = 2,
	D3DTEXF_ANISOTROPIC = 3,

	// IDirect3DDevice9::SetSamplerState vtable slot (0x114 / 4).
	DEV_VT_SET_SAMPLER_STATE = 69,

	// Shadow buffer upgrade targets (safe within 16-bit D3DFMT_INDEX16 indices).
	MODERN_SHADOW_VERTEX_SIZE = 16384,
	MODERN_SHADOW_INDEX_SIZE  = 32768
};

static UnsignedInt parse_uint_env(const char *name)
{
	const char *val = c_getenv(name);
	if (val == 0 || val[0] == '\0')
		return 0;
	UnsignedInt out = 0;
	for (int i = 0; val[i] != '\0'; ++i) {
		char ch = val[i];
		if (ch < '0' || ch > '9')
			return 0;
		if (out > 100000u)
			return 0;
		out = out * 10u + (UnsignedInt)(ch - '0');
	}
	return out;
}

static UnsignedInt read_u32(const unsigned char *base, UnsignedInt offset)
{
	return *(const UnsignedInt *)(base + offset);
}

static void set_sampler(void *device, UnsignedInt stage, UnsignedInt type, UnsignedInt value)
{
	void **vt = *(void ***)device;
	SetSamplerStateFn fn = (SetSamplerStateFn)vt[DEV_VT_SET_SAMPLER_STATE];
	fn(device, stage, type, value);
}

static UnsignedInt effective_anisotropy(UnsignedInt requested)
{
	if (requested < 2u)
		return 0;
	if (requested > 16u)
		requested = 16u;
	unsigned char *caps = g_current_caps;
	if (caps == 0)
		return 0;
	UnsignedInt max_aniso = read_u32(caps, CAPS_MAX_ANISOTROPY);
	if (max_aniso < 2u)
		return 0;
	if (requested > max_aniso)
		requested = max_aniso;
	return requested;
}

// Hook at RVA 0x00920EA6 inside TextureFilterClass::_Init_Filters, immediately
// after retail calls SetSamplerState(stage, D3DSAMP_MAXANISOTROPY, 2).
// EDI holds the current stage index (0..7).
extern "C" __declspec(dllexport) void __cdecl modern_gfx_init_filter_stage(UnsignedInt stage)
{
	if (stage >= 8u)
		return;
	UnsignedInt requested = parse_uint_env("BFME_MODERN_AF");
	UnsignedInt aniso = effective_anisotropy(requested);
	if (aniso == 0)
		return;

	void *device = g_d3d_device;
	unsigned char *caps = g_current_caps;
	if (device == 0 || caps == 0)
		return;

	UnsignedInt filter_caps = read_u32(caps, CAPS_TEXTURE_FILTER_CAPS);
	UnsignedInt min_filter = (filter_caps & FILTERCAP_MINFANISOTROPIC) ? D3DTEXF_ANISOTROPIC :
	                         ((filter_caps & FILTERCAP_MINFLINEAR) ? D3DTEXF_LINEAR : 1u);
	UnsignedInt mag_filter = (filter_caps & FILTERCAP_MAGFANISOTROPIC) ? D3DTEXF_ANISOTROPIC :
	                         ((filter_caps & FILTERCAP_MAGFLINEAR) ? D3DTEXF_LINEAR : 1u);
	UnsignedInt mip_filter = (filter_caps & FILTERCAP_MIPFLINEAR) ? D3DTEXF_LINEAR : 1u;

	// Upgrade the BEST slot (index 2) and active selection (index 4) for all
	// stages 0..7 so multi-texture terrain/detail/road passes stay sharp.
	UnsignedInt base = stage * 5u;
	g_min_filter_slots[base + 2u] = min_filter;
	g_min_filter_slots[base + 4u] = min_filter;
	g_mag_filter_slots[base + 2u] = mag_filter;
	g_mag_filter_slots[base + 4u] = mag_filter;
	g_mip_filter_slots[base + 2u] = mip_filter;
	g_mip_filter_slots[base + 4u] = mip_filter;

	set_sampler(device, stage, D3DSAMP_MAXANISOTROPY, aniso);
}

// Hook at RVA 0x006D47BB inside setTerrainTextureFilters right before return.
// ESI holds stage; BL (low byte of EBX) holds retail's caps-gated filter_mode.
// Prevents retail's hardcoded SetSamplerState(stage, MAXANISOTROPY, 2) from
// downgrading terrain textures back to 2x AF when 4x/8x/16x AF is configured.
extern "C" __declspec(dllexport) void __cdecl modern_gfx_terrain_filter(UnsignedInt stage, UnsignedInt filter_ebx)
{
	if ((filter_ebx & 0xFFu) == 0u || stage >= 8u)
		return;
	UnsignedInt aniso = effective_anisotropy(parse_uint_env("BFME_MODERN_AF"));
	if (aniso <= 2u)
		return;
	void *device = g_d3d_device;
	if (device == 0)
		return;
	set_sampler(device, stage, D3DSAMP_MAXANISOTROPY, aniso);
}

// Hook at RVA 0x0090863F inside DX8Wrapper::Reset_Device right after
// Set_Default_Global_Render_States(). Direct3D9 resets MAXANISOTROPY to 1 on
// Reset(), so restore the GPU-clamped AF level across all 8 stages.
extern "C" __declspec(dllexport) void __cdecl modern_gfx_post_reset(void)
{
	UnsignedInt aniso = effective_anisotropy(parse_uint_env("BFME_MODERN_AF"));
	if (aniso < 2u)
		return;
	void *device = g_d3d_device;
	if (device == 0)
		return;
	for (UnsignedInt stage = 0u; stage < 8u; ++stage)
		set_sampler(device, stage, D3DSAMP_MAXANISOTROPY, aniso);
}

// Hook at RVA 0x007A3B28 inside WaterRenderObjClass::drawSea, immediately after
// retail sets stage 0 MIP=POINT, MIN=LINEAR, MAG=LINEAR. ESI holds D3DDevice.
extern "C" __declspec(dllexport) void __cdecl modern_gfx_water_filter(void *device)
{
	if (device == 0)
		return;
	UnsignedInt requested = parse_uint_env("BFME_MODERN_AF");
	UnsignedInt aniso = effective_anisotropy(requested);
	if (aniso == 0)
		return;
	unsigned char *caps = g_current_caps;
	if (caps == 0)
		return;

	UnsignedInt filter_caps = read_u32(caps, CAPS_TEXTURE_FILTER_CAPS);
	if (filter_caps & FILTERCAP_MIPFLINEAR)
		set_sampler(device, 0u, D3DSAMP_MIPFILTER, D3DTEXF_LINEAR);
	if (filter_caps & FILTERCAP_MINFANISOTROPIC)
		set_sampler(device, 0u, D3DSAMP_MINFILTER, D3DTEXF_ANISOTROPIC);
	if (filter_caps & FILTERCAP_MAGFANISOTROPIC)
		set_sampler(device, 0u, D3DSAMP_MAGFILTER, D3DTEXF_ANISOTROPIC);
	set_sampler(device, 0u, D3DSAMP_MAXANISOTROPY, aniso);
}

// Hook at RVA 0x007D6BF0 (ScreenHilightFilter::init) and 0x007DBA15
// (W3DScreenSmokeGlowFilter::init) before CreateTexture reads cu->f[3].
extern "C" __declspec(dllexport) void __cdecl modern_gfx_bloom_init(void)
{
	UnsignedInt requested = parse_uint_env("BFME_MODERN_BLOOM_RES");
	if (requested != 512u && requested != 1024u)
		return;

	unsigned char *caps = g_current_caps;
	if (caps != 0) {
		UnsignedInt max_w = read_u32(caps, CAPS_MAX_TEXTURE_WIDTH);
		UnsignedInt max_h = read_u32(caps, CAPS_MAX_TEXTURE_HEIGHT);
		UnsignedInt max_dim = max_w < max_h ? max_w : max_h;
		if (max_dim < 256u)
			return;
		if (requested > max_dim)
			requested = (max_dim >= 512u) ? 512u : 256u;
	}

	g_default_cu_bloom_size = requested;
	g_current_cu_bloom_size = requested;
}

// Hook at RVA 0x007B983D inside W3DShadowHelperManager::ReAcquireResources,
// immediately before SHADOW_INDEX_SIZE / SHADOW_VERTEX_SIZE are read to create
// the dynamic volumetric shadow buffers.
extern "C" __declspec(dllexport) void __cdecl modern_gfx_shadow_buffers(void)
{
	if (parse_uint_env("BFME_MODERN_SHADOW_BUF") != 1u)
		return;
	if (g_shadow_vertex_size < MODERN_SHADOW_VERTEX_SIZE)
		g_shadow_vertex_size = MODERN_SHADOW_VERTEX_SIZE;
	if (g_shadow_index_size < MODERN_SHADOW_INDEX_SIZE)
		g_shadow_index_size = MODERN_SHADOW_INDEX_SIZE;
}
