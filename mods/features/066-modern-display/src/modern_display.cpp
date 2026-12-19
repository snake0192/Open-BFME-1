// 066-modern-display — Borderless Fullscreen Windowed mode & Hardware VSync
// (BFME Modern 0.31 Unified Edition).
//
// CRT-free C++ payload compiled with MSVC 7.1 into .bfmemod.
// Controlled by launcher environment variables:
//   BFME_MODERN_BORDERLESS=1   Strip window borders/caption when running with -win
//                              and position cleanly at (0,0) or centered on screen
//                              for instant Alt+Tab without D3D9 device loss.
//   BFME_MODERN_VSYNC=on|off   Set D3DPRESENT_PARAMETERS::PresentationInterval
//                              to D3DPRESENT_INTERVAL_ONE (1) or IMMEDIATE
//                              (0x80000000) before CreateDevice and Reset.
// When unset, retail behavior is completely unchanged.

typedef unsigned int UnsignedInt;
typedef int Int;
typedef long Long;
typedef void *Handle;

typedef char *(__cdecl *GetEnvFn)(const char *);
typedef Handle (__stdcall *LoadLibraryAFn)(const char *);
typedef void *(__stdcall *GetProcAddressFn)(Handle, const char *);
typedef Long (__stdcall *GetWindowLongAFn)(Handle, Int);
typedef Long (__stdcall *SetWindowLongAFn)(Handle, Int, Long);
typedef Int (__stdcall *SetWindowPosFn)(Handle, Handle, Int, Int, Int, Int, UnsignedInt);
typedef Int (__stdcall *GetSystemMetricsFn)(Int);

#define c_getenv          (*(GetEnvFn *)0x013593FC)
#define c_load_library_a  (*(LoadLibraryAFn *)0x01358E78)
#define c_get_proc_addr   (*(GetProcAddressFn *)0x01358DD8)
#define c_get_win_long_a  (*(GetWindowLongAFn *)0x01359018)
#define c_set_win_pos     (*(SetWindowPosFn *)0x01359084)
#define c_get_sys_metrics (*(GetSystemMetricsFn *)0x01359014)

// Verified DX8Wrapper globals (DX8Wrapper::Set_Render_Device / Set_Swap_Interval).
#define g_dx8_hwnd             (*(Handle *)0x01340508)
#define g_dx8_windowed         (*(unsigned char *)0x0134050D)
#define g_dx8_res_width        (*(Int *)0x012D6DB4)
#define g_dx8_res_height       (*(Int *)0x012D6DB8)
#define g_dx8_present_interval (*(UnsignedInt *)0x013400F8)

enum {
	GWL_STYLE_IDX   = -16,
	GWL_EXSTYLE_IDX = -20,

	WS_POPUP_BIT       = 0x80000000,
	WS_VISIBLE_BIT     = 0x10000000,
	WS_CHROME_MASK     = 0x00CF0000, // CAPTION | BORDER | DLGFRAME | SYSMENU | THICKFRAME | MIN/MAXBOX
	WS_EX_CHROME_MASK  = 0x00020301, // DLGMODALFRAME | WINDOWEDGE | CLIENTEDGE | STATICEDGE

	SWP_NOOWNERZORDER_BIT = 0x0200,
	SWP_FRAMECHANGED_BIT  = 0x0020,
	SWP_SHOWWINDOW_BIT    = 0x0040,
	SWP_NOMOVE_BIT        = 0x0002,
	SWP_NOSIZE_BIT        = 0x0001,

	SM_CXSCREEN_IDX = 0,
	SM_CYSCREEN_IDX = 1,

	D3DPRESENT_INTERVAL_ONE_VAL       = 1,
	D3DPRESENT_INTERVAL_IMMEDIATE_VAL = 0x80000000
};

static SetWindowLongAFn s_set_win_long_a = 0;
static int s_resolved_user32 = 0;

static SetWindowLongAFn resolve_set_window_long_a(void)
{
	if (!s_resolved_user32) {
		s_resolved_user32 = 1;
		Handle user32 = c_load_library_a("user32.dll");
		if (user32 != 0)
			s_set_win_long_a = (SetWindowLongAFn)c_get_proc_addr(user32, "SetWindowLongA");
	}
	return s_set_win_long_a;
}

static int borderless_enabled(void)
{
	const char *v = c_getenv("BFME_MODERN_BORDERLESS");
	return v != 0 && v[0] == '1' && v[1] == '\0';
}

static void strip_chrome_and_position(Handle hwnd, Int width, Int height, int reposition, int only_if_changed)
{
	if (hwnd == 0)
		return;
	SetWindowLongAFn set_win_long = resolve_set_window_long_a();
	if (set_win_long == 0)
		return;

	int style_changed = 0;
	Long style = c_get_win_long_a(hwnd, GWL_STYLE_IDX);
	Long new_style = (style & ~(Long)WS_CHROME_MASK) | (Long)WS_POPUP_BIT | (Long)WS_VISIBLE_BIT;
	if (new_style != style) {
		set_win_long(hwnd, GWL_STYLE_IDX, new_style);
		style_changed = 1;
	}

	Long ex_style = c_get_win_long_a(hwnd, GWL_EXSTYLE_IDX);
	Long new_ex_style = ex_style & ~(Long)WS_EX_CHROME_MASK;
	if (new_ex_style != ex_style) {
		set_win_long(hwnd, GWL_EXSTYLE_IDX, new_ex_style);
		style_changed = 1;
	}

	if (only_if_changed && !style_changed)
		return;

	if (reposition && width > 0 && height > 0) {
		Int screen_w = c_get_sys_metrics(SM_CXSCREEN_IDX);
		Int screen_h = c_get_sys_metrics(SM_CYSCREEN_IDX);
		Int pos_x = (screen_w > width) ? ((screen_w - width) / 2) : 0;
		Int pos_y = (screen_h > height) ? ((screen_h - height) / 2) : 0;
		c_set_win_pos(hwnd, (Handle)0, pos_x, pos_y, width, height,
			(UnsignedInt)(SWP_FRAMECHANGED_BIT | SWP_SHOWWINDOW_BIT | SWP_NOOWNERZORDER_BIT));
	} else {
		c_set_win_pos(hwnd, (Handle)0, 0, 0, 0, 0,
			(UnsignedInt)(SWP_FRAMECHANGED_BIT | SWP_NOMOVE_BIT | SWP_NOSIZE_BIT | SWP_NOOWNERZORDER_BIT));
	}
}

// Hook at RVA 0x0005F42B inside Rva0005F2B0InitializeAppWindows right as ESI
// holds the newly created HWND. Removes window chrome immediately so no
// bordered window flashes during startup.
extern "C" __declspec(dllexport) void __cdecl modern_display_init_window(Handle hwnd)
{
	if (!borderless_enabled())
		return;
	strip_chrome_and_position(hwnd, 0, 0, 0, 0);
}

// Hook at RVA 0x0090B160 inside DX8Wrapper::Set_Render_Device immediately after
// retail's AdjustWindowRect / SetWindowPos block. Positions the borderless
// client area pixel-exact for the active resolution.
extern "C" __declspec(dllexport) void __cdecl modern_display_apply_borderless(void)
{
	if (!borderless_enabled() || !g_dx8_windowed)
		return;
	strip_chrome_and_position(g_dx8_hwnd, g_dx8_res_width, g_dx8_res_height, 1, 0);
}

static void apply_vsync_setting(void)
{
	const char *v = c_getenv("BFME_MODERN_VSYNC");
	if (v == 0 || v[0] == '\0')
		return;
	if ((v[0] == '1' && v[1] == '\0') ||
	    ((v[0] == 'o' || v[0] == 'O') && (v[1] == 'n' || v[1] == 'N') && v[2] == '\0')) {
		g_dx8_present_interval = (UnsignedInt)D3DPRESENT_INTERVAL_ONE_VAL;
	} else if ((v[0] == '0' && v[1] == '\0') ||
	           ((v[0] == 'o' || v[0] == 'O') && (v[1] == 'f' || v[1] == 'F') &&
	            (v[2] == 'f' || v[2] == 'F') && v[3] == '\0')) {
		g_dx8_present_interval = (UnsignedInt)D3DPRESENT_INTERVAL_IMMEDIATE_VAL;
	}
}

// Hook at RVA 0x0090AF6E (DX8Wrapper::Create_Device) before CreateDevice.
extern "C" __declspec(dllexport) void __cdecl modern_display_apply_present_params(void)
{
	apply_vsync_setting();
	if (borderless_enabled() && g_dx8_windowed)
		strip_chrome_and_position(g_dx8_hwnd, g_dx8_res_width, g_dx8_res_height, 1, 0);
}

// Hook at RVA 0x00908464 (DX8Wrapper::Reset_Device) before D3D9 Reset().
// Applies VSync cleanly and avoids firing redundant SetWindowPos/WM_SIZE
// messages inside Reset_Device when the borderless style is already intact.
extern "C" __declspec(dllexport) void __cdecl modern_display_reset_present_params(void)
{
	apply_vsync_setting();
	if (borderless_enabled() && g_dx8_windowed)
		strip_chrome_and_position(g_dx8_hwnd, g_dx8_res_width, g_dx8_res_height, 1, 1);
}
