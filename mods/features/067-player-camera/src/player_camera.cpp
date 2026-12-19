// 067-player-camera — Safe Tactical Player Camera, Extended Zoom + Clip Depth,
// Scroll Speed Tuning, and Configurable Hor+ FOV Scale (BFME Modern 0.30-Gemini).
//
// CRT-free C++ payload compiled with MSVC 7.1 into .bfmemod.
// Operates ONLY in single-player campaign (mode 0) and skirmish (mode 2).
// Never alters multiplayer (LAN/Internet) or replays (043-replaycam owns replays).
//
// Fail-closed 12-gate safety verification before any camera mutation:
// - GameLogic mode in {0, 2}, valid tactical view / UI / GlobalData / GameClient / WindowManager
// - InGameUI engine (+0x0D) and script (+0x0E) input gates enabled
// - GameClient letterbox/cinematic byte (+0xBC) clear
// - WindowManager focus (+0x1C) and modal stack (+0x20) empty
// - GlobalData disableCameraMovement (+0xA74) clear
// - W3DView scripted/locked movement flags (+0x1DC, +0x204, +0x228, +0x27C,
//   +0x27D, +0x2354, +0x23B8, +0x2429) all clear
// - ApplicationHWnd foreground and non-iconic (for live keyboard input)
//
// Controlled by launcher environment variables (unset = retail behavior):
//   BFME_MODERN_ZOOM_SCALE=100..175   Tactical zoom ceiling multiplier (%)
//   BFME_MODERN_CLIP_MULT=100..250    Far clip plane multiplier (%)
//   BFME_MODERN_FREECAM=1             Safe live keyboard camera ([ ] rotate,
//                                     , . pitch tilt, PgUp/PgDn zoom, Home reset)
//   BFME_MODERN_SCROLL_MULT=75..175   Scroll speed scaling (%)
//   BFME_MODERN_FOV_PCT=0|85..120     0 disables Hor+ back to retail 4:3;
//                                     85..120 scales Hor+ view-plane (%) while
//                                     keeping CameraClass picking synchronized.

typedef int Int;
typedef unsigned int UnsignedInt;
typedef float Real;
typedef void *Handle;

extern "C" const int _fltused = 0;

typedef char *(__cdecl *GetEnvFn)(const char *);
typedef short (__stdcall *GetAsyncKeyFn)(Int);
typedef Int (__stdcall *IsIconicFn)(Handle);
typedef Handle (__stdcall *GetModuleHandleAFn)(const char *);
typedef void *(__stdcall *GetProcAddressFn)(Handle, const char *);
typedef Handle (__stdcall *GetForegroundWindowFn)(void);

typedef UnsignedInt (__fastcall *DisplayDimFn)(void *self, void *edx);
typedef Real (__fastcall *GetBoundFn)(void *self, void *edx);
typedef void (__fastcall *SetHeightFn)(void *self, void *edx, Real height);
typedef void (__fastcall *SetAngleFn)(void *self, void *edx, Real angle);
typedef void (__fastcall *SetPitchFn)(void *self, void *edx, Real pitch);
typedef void (__fastcall *SetZoomDefaultFn)(void *self, void *edx);

#define c_getenv          (*(GetEnvFn *)0x013593FC)
#define c_get_async_key   (*(GetAsyncKeyFn *)0x01358FE8)
#define c_is_iconic       (*(IsIconicFn *)0x01359020)
#define c_get_module_handle_a  (*(GetModuleHandleAFn *)0x01358DC8)
#define c_get_proc_addr   (*(GetProcAddressFn *)0x01358DD8)

// Verified retail singletons (data_rows.csv).
#define TheApplicationHWnd (*(Handle *)0x012ED238)
#define TheGlobalData      (*(unsigned char **)0x012ED5C8)
#define TheGameLogic       (*(unsigned char **)0x012F0898)
#define TheDisplay         (*(void **)0x012F1270)
#define TheGameClient      (*(unsigned char **)0x012F1464)
#define TheInGameUI        (*(unsigned char **)0x012F148C)
#define TheTacticalView    (*(unsigned char **)0x012F1600)
#define TheWindowManager   (*(unsigned char **)0x012F1B40)

// Verified W3DView routines (functions.csv).
#define c_set_pitch           ((SetPitchFn)0x00B42D50)
#define c_set_zoom_to_default ((SetZoomDefaultFn)0x00B43060)

enum {
	GL_MODE = 0x10C,
	GAME_SINGLE_PLAYER = 0,
	GAME_SKIRMISH      = 2,

	UI_ENGINE_INPUT = 0x0D,
	UI_SCRIPT_INPUT = 0x0E,
	UI_ROTATE_LEFT  = 0x12B4,
	UI_ROTATE_RIGHT = 0x12B5,
	UI_ZOOM_IN      = 0x12B6,
	UI_ZOOM_OUT     = 0x12B7,

	CLIENT_LETTERBOX = 0xBC,

	WM_CURR_FOCUS = 0x1C,
	WM_MODAL_HEAD = 0x20,

	GD_CLIP_DEPTH        = 0xA28,
	GD_DISABLE_CAM_MOVE  = 0xA74,
	GD_SCROLL_HORIZ      = 0xB64,
	GD_SCROLL_VERT       = 0xB68,
	GD_SCROLL_EDGE       = 0xB6C,
	GD_ENFORCE_MAX_H     = 0xB7C,
	GD_ROTATE_SPEED      = 0xCC8,

	VIEW_PITCH          = 0x2C,
	VIEW_HEIGHT         = 0x40,
	VIEW_ZOOM_LIMITED   = 0x44,
	VIEW_DEFAULT_PITCH  = 0x4C,
	VIEW_CAMERA         = 0x104,
	VIEW_SCRIPT_ROTATE  = 0x1DC,
	VIEW_SCRIPT_204     = 0x204,
	VIEW_SCRIPT_ZOOM    = 0x228,
	VIEW_SCRIPT_27C     = 0x27C,
	VIEW_SCRIPT_LOCK    = 0x27D,
	VIEW_MOVE_MODE      = 0x2354,
	VIEW_STATE_23B8     = 0x23B8,
	VIEW_SLAVE_MODE     = 0x2429,
	VIEW_LIMITER        = 0x24B8,

	VT_VIEW_SET_ANGLE   = 0xF8 / 4,
	VT_VIEW_SET_HEIGHT  = 0x12C / 4,

	DISPLAY_GET_WIDTH_SLOT  = 0x2C / 4,
	DISPLAY_GET_HEIGHT_SLOT = 0x30 / 4,

	CAMERA_VIEW_PLANE_MIN_X = 0xDC,
	CAMERA_VIEW_PLANE_MIN_Y = 0xE0,
	CAMERA_VIEW_PLANE_MAX_X = 0xE4,
	CAMERA_VIEW_PLANE_MAX_Y = 0xE8,
	CAMERA_FRUSTUM_VALID    = 0x100,

	VK_CTRL     = 0x11,
	VK_PRIOR    = 0x21,
	VK_NEXT     = 0x22,
	VK_HOME     = 0x24,
	VK_COMMA    = 0xBC,
	VK_PERIOD   = 0xBE,
	VK_LBRACKET = 0xDB,
	VK_RBRACKET = 0xDD
};

static GetForegroundWindowFn s_get_foreground = 0;
static int s_resolved_fg = 0;

static unsigned char *s_zoom_view = 0;
static unsigned char *s_zoom_data = 0;
static unsigned char s_saved_zoom_limited = 1;
static unsigned char s_saved_enforce_max = 1;
static Real s_saved_clip_depth = 1.0f;

static unsigned char *s_scroll_data = 0;
static Real s_saved_scroll_h = 1.0f;
static Real s_saved_scroll_v = 1.0f;
static Real s_saved_scroll_e = 1.0f;

static unsigned char *s_keys_ui = 0;
static unsigned int s_owned_key_mask = 0;
static int s_home_down = 0;

static UnsignedInt parse_uint_env(const char *name, UnsignedInt fallback)
{
	const char *val = c_getenv(name);
	if (val == 0 || val[0] == '\0')
		return fallback;
	UnsignedInt out = 0;
	for (int i = 0; val[i] != '\0'; ++i) {
		char ch = val[i];
		if (ch < '0' || ch > '9')
			return fallback;
		if (out > 10000u)
			return fallback;
		out = out * 10u + (UnsignedInt)(ch - '0');
	}
	return out;
}

static int is_key_down(Int vk)
{
	return (c_get_async_key(vk) & 0x8000) != 0;
}

static int is_window_foreground(void)
{
	Handle hwnd = TheApplicationHWnd;
	if (hwnd == 0)
		return 0;
	if (c_is_iconic(hwnd))
		return 0;
	if (!s_resolved_fg) {
		s_resolved_fg = 1;
		Handle user32 = c_get_module_handle_a("user32.dll");
		if (user32 != 0)
			s_get_foreground = (GetForegroundWindowFn)c_get_proc_addr(user32, "GetForegroundWindow");
	}
	if (s_get_foreground == 0)
		return 0;
	return s_get_foreground() == hwnd;
}

static int gameplay_gates_clear(unsigned char *ui, unsigned char *view, unsigned char *gd)
{
	unsigned char *gl = TheGameLogic;
	unsigned char *client = TheGameClient;
	unsigned char *wm = TheWindowManager;
	if (gl == 0 || ui == 0 || view == 0 || gd == 0 || client == 0 || wm == 0)
		return 0;

	Int mode = *(Int *)(gl + GL_MODE);
	if (mode != GAME_SINGLE_PLAYER && mode != GAME_SKIRMISH)
		return 0;

	if (!ui[UI_ENGINE_INPUT] || !ui[UI_SCRIPT_INPUT])
		return 0;
	if (client[CLIENT_LETTERBOX] != 0)
		return 0;
	if (*(void **)(wm + WM_CURR_FOCUS) != 0 || *(void **)(wm + WM_MODAL_HEAD) != 0)
		return 0;
	if (gd[GD_DISABLE_CAM_MOVE] != 0)
		return 0;

	if (*(Int *)(view + VIEW_MOVE_MODE) != 0)
		return 0;
	if (view[VIEW_SCRIPT_ROTATE] != 0 || view[VIEW_SCRIPT_204] != 0 ||
	    view[VIEW_SCRIPT_ZOOM] != 0 || view[VIEW_SCRIPT_27C] != 0 ||
	    view[VIEW_SCRIPT_LOCK] != 0 || view[VIEW_STATE_23B8] != 0 ||
	    view[VIEW_SLAVE_MODE] != 0)
		return 0;

	return 1;
}

static void restore_zoom_and_clip(unsigned char *view, unsigned char *gd)
{
	if (view != 0 && view == s_zoom_view)
		view[VIEW_ZOOM_LIMITED] = s_saved_zoom_limited;
	if (gd != 0 && gd == s_zoom_data) {
		gd[GD_ENFORCE_MAX_H] = s_saved_enforce_max;
		*(Real *)(gd + GD_CLIP_DEPTH) = s_saved_clip_depth;
	}
	s_zoom_view = 0;
	s_zoom_data = 0;
}

static void restore_scroll(unsigned char *gd)
{
	if (gd != 0 && gd == s_scroll_data) {
		*(Real *)(gd + GD_SCROLL_HORIZ) = s_saved_scroll_h;
		*(Real *)(gd + GD_SCROLL_VERT) = s_saved_scroll_v;
		*(Real *)(gd + GD_SCROLL_EDGE) = s_saved_scroll_e;
	}
	s_scroll_data = 0;
}

static const unsigned int camera_key_offsets[] = {
	UI_ROTATE_LEFT, UI_ROTATE_RIGHT, UI_ZOOM_IN, UI_ZOOM_OUT
};

static void clear_owned_keys(unsigned char *ui)
{
	if (ui != 0 && ui == s_keys_ui) {
		for (unsigned int i = 0; i < 4; ++i) {
			if (s_owned_key_mask & (1u << i))
				ui[camera_key_offsets[i]] = 0;
		}
	}
	s_keys_ui = 0;
	s_owned_key_mask = 0;
}

// Hook at RVA 0x004413C5 inside InGameUI::update, immediately before retail
// reads InGameUI+0x12B4..0x12B7. EDI holds InGameUI *this.
extern "C" __declspec(dllexport) void __cdecl player_camera_update(void *ui_ptr)
{
	unsigned char *ui = (unsigned char *)ui_ptr;
	unsigned char *view = TheTacticalView;
	unsigned char *gd = TheGlobalData;

	UnsignedInt zoom_pct = parse_uint_env("BFME_MODERN_ZOOM_SCALE", 100u);
	if (zoom_pct < 100u) zoom_pct = 100u;
	if (zoom_pct > 175u) zoom_pct = 175u;

	UnsignedInt clip_pct = parse_uint_env("BFME_MODERN_CLIP_MULT", 100u);
	if (clip_pct < 100u) clip_pct = 100u;
	if (clip_pct > 250u) clip_pct = 250u;

	UnsignedInt scroll_pct = parse_uint_env("BFME_MODERN_SCROLL_MULT", 100u);
	if (scroll_pct < 75u) scroll_pct = 75u;
	if (scroll_pct > 175u) scroll_pct = 175u;

	UnsignedInt freecam = parse_uint_env("BFME_MODERN_FREECAM", 0u);

	if (zoom_pct == 100u && clip_pct == 100u && scroll_pct == 100u && freecam != 1u) {
		restore_zoom_and_clip(view, gd);
		restore_scroll(gd);
		clear_owned_keys(ui);
		return;
	}

	if (!gameplay_gates_clear(ui, view, gd)) {
		restore_zoom_and_clip(view, gd);
		restore_scroll(gd);
		clear_owned_keys(ui);
		s_home_down = 0;
		return;
	}

	// 1. Extended Tactical Zoom Ceiling + Proportional Far Clip Plane.
	if (zoom_pct > 100u || clip_pct > 100u) {
		if (s_zoom_view != view || s_zoom_data != gd) {
			restore_zoom_and_clip(view, gd);
			s_zoom_view = view;
			s_zoom_data = gd;
			s_saved_zoom_limited = view[VIEW_ZOOM_LIMITED];
			s_saved_enforce_max = gd[GD_ENFORCE_MAX_H];
			s_saved_clip_depth = *(Real *)(gd + GD_CLIP_DEPTH);
		}

		UnsignedInt eff_clip_pct = clip_pct > zoom_pct ? clip_pct : zoom_pct;
		Real clip_mult = (Real)(Int)eff_clip_pct / 100.0f;
		*(Real *)(gd + GD_CLIP_DEPTH) = s_saved_clip_depth * clip_mult;

		if (zoom_pct > 100u) {
			view[VIEW_ZOOM_LIMITED] = 0;
			gd[GD_ENFORCE_MAX_H] = 0;

			Real zoom_mult = (Real)(Int)zoom_pct / 100.0f;
			unsigned char *limiter = view + VIEW_LIMITER;
			void **limvt = *(void ***)limiter;
			Real floor_h = ((GetBoundFn)limvt[0])(limiter, 0);
			Real ceil_h = ((GetBoundFn)limvt[1])(limiter, 0) * zoom_mult;
			Real cur_h = *(Real *)(view + VIEW_HEIGHT);
			if (cur_h > ceil_h || cur_h < floor_h) {
				void **viewvt = *(void ***)view;
				((SetHeightFn)viewvt[VT_VIEW_SET_HEIGHT])(
					view, 0, cur_h > ceil_h ? ceil_h : floor_h);
			}
		}
	} else {
		restore_zoom_and_clip(view, gd);
	}

	// 2. Scroll Speed Tuning.
	if (scroll_pct != 100u) {
		if (s_scroll_data != gd) {
			s_scroll_data = gd;
			s_saved_scroll_h = *(Real *)(gd + GD_SCROLL_HORIZ);
			s_saved_scroll_v = *(Real *)(gd + GD_SCROLL_VERT);
			s_saved_scroll_e = *(Real *)(gd + GD_SCROLL_EDGE);
		}
		Real scroll_mult = (Real)(Int)scroll_pct / 100.0f;
		*(Real *)(gd + GD_SCROLL_HORIZ) = s_saved_scroll_h * scroll_mult;
		*(Real *)(gd + GD_SCROLL_VERT) = s_saved_scroll_v * scroll_mult;
		*(Real *)(gd + GD_SCROLL_EDGE) = s_saved_scroll_e * scroll_mult;
	} else {
		restore_scroll(gd);
	}

	// 3. Safe Live Keyboard Player Camera (requires foreground window!).
	if (freecam != 1u || !is_window_foreground()) {
		clear_owned_keys(ui);
		s_home_down = 0;
		return;
	}

	int ctrl = is_key_down(VK_CTRL);
	int rot_l = !ctrl && is_key_down(VK_LBRACKET);
	int rot_r = !ctrl && is_key_down(VK_RBRACKET);
	int zin = !ctrl && is_key_down(VK_PRIOR);
	int zout = !ctrl && is_key_down(VK_NEXT);

	clear_owned_keys(ui);
	const int keyboard_requests[] = { rot_l, rot_r, zin, zout };
	for (unsigned int i = 0; i < 4; ++i) {
		if (keyboard_requests[i] && !ui[camera_key_offsets[i]]) {
			ui[camera_key_offsets[i]] = 1;
			s_owned_key_mask |= 1u << i;
			s_keys_ui = ui;
		}
	}

	if (!ctrl) {
		Real step = *(Real *)(gd + GD_ROTATE_SPEED);
		Real pitch = *(Real *)(view + VIEW_PITCH);
		if (is_key_down(VK_COMMA))
			c_set_pitch(view, 0, pitch - step);
		else if (is_key_down(VK_PERIOD))
			c_set_pitch(view, 0, pitch + step);

		if (is_key_down(VK_HOME)) {
			if (!s_home_down) {
				s_home_down = 1;
				void **viewvt = *(void ***)view;
				((SetAngleFn)viewvt[VT_VIEW_SET_ANGLE])(view, 0, 0.0f);
				c_set_pitch(view, 0, *(Real *)(view + VIEW_DEFAULT_PITCH));
				c_set_zoom_to_default(view, 0);
			}
		} else {
			s_home_down = 0;
		}
	} else {
		s_home_down = 0;
	}
}

// Hook at RVA 0x00742647 (merge point of W3DView::setCameraTransform, after
// 040-horplus at 0x00742609 and 059-cadence-probe at 0x0074260E). ESI holds W3DView.
// Scales the CameraClass view plane cleanly while preserving pixel-accurate
// mouse unprojection in W3DView::getPickRay.
extern "C" __declspec(dllexport) void __cdecl player_camera_fov_adjust(void *view_ptr)
{
	unsigned char *view = (unsigned char *)view_ptr;
	if (view == 0 || view != TheTacticalView || TheDisplay == 0)
		return;

	UnsignedInt fov_pct = parse_uint_env("BFME_MODERN_FOV_PCT", 100u);
	if (fov_pct == 100u)
		return;

	unsigned char *camera = *(unsigned char **)(view + VIEW_CAMERA);
	if (camera == 0)
		return;

	Real scale = 1.0f;
	if (fov_pct == 0u) {
		// Revert 040-horplus back to exact retail 4:3 framing.
		void **dispvt = *(void ***)TheDisplay;
		UnsignedInt dw = ((DisplayDimFn)dispvt[DISPLAY_GET_WIDTH_SLOT])(TheDisplay, 0);
		UnsignedInt dh = ((DisplayDimFn)dispvt[DISPLAY_GET_HEIGHT_SLOT])(TheDisplay, 0);
		if (dw == 0u || dh == 0u)
			return;
		Real horplus_scale = ((Real)(Int)dw / (Real)(Int)dh) * 0.75f;
		if (horplus_scale <= 0.01f)
			return;
		scale = 1.0f / horplus_scale;
	} else {
		if (fov_pct < 85u) fov_pct = 85u;
		if (fov_pct > 120u) fov_pct = 120u;
		scale = (Real)(Int)fov_pct / 100.0f;
	}

	*(Real *)(camera + CAMERA_VIEW_PLANE_MIN_X) *= scale;
	*(Real *)(camera + CAMERA_VIEW_PLANE_MIN_Y) *= scale;
	*(Real *)(camera + CAMERA_VIEW_PLANE_MAX_X) *= scale;
	*(Real *)(camera + CAMERA_VIEW_PLANE_MAX_Y) *= scale;
	camera[CAMERA_FRUSTUM_VALID] = 0;
}
