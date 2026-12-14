// Experimental observer, not a camera controller.
// Preserve the original replay behavior; use the same one InGameUI hook.
#define replaycam_update replaycam_original_update
#include "../../features/043-replaycam/src/replaycam.cpp"
#undef replaycam_update
#include "player_camera_gate.h"

namespace {
typedef unsigned long DWORD32;
typedef void *(__stdcall *ModuleHandle)(const char *);
typedef void *(__stdcall *ProcAddress)(void *, const char *);
typedef DWORD32 (__stdcall *CurrentProcessId)();
typedef void *(__stdcall *ForegroundWindow)();
typedef DWORD32 (__stdcall *WindowProcessId)(void *, DWORD32 *);
struct CameraLog;
typedef CameraLog *(__cdecl *OpenLog)(const char *, const char *);
typedef int (__cdecl *PrintLog)(CameraLog *, const char *, ...);
typedef int (__cdecl *CloseLog)(CameraLog *);

#define pc_module (*(ModuleHandle *)0x01358DC8)
#define pc_proc (*(ProcAddress *)0x01358DD8)
#define pc_pid (*(CurrentProcessId *)0x01358D74)
#define pc_open (*(OpenLog *)0x013593BC)
#define pc_print (*(PrintLog *)0x013593C0)
#define pc_close (*(CloseLog *)0x013593A0)

static int initialized;
static ForegroundWindow foreground;
static WindowProcessId window_pid;
static unsigned records;
static unsigned samples;
static unsigned last_clear;
static unsigned last_blocked;
static int last_mode = -2;

static player_camera::State flag(unsigned char value, bool expected) {
    if (value > 1) return player_camera::UNKNOWN;
    return (value != 0) == expected ? player_camera::CLEAR : player_camera::BLOCKED;
}

static player_camera::State foreground_state() {
    if (!initialized) {
        initialized = 1;
        void *module = pc_module("user32.dll");
        if (module) {
            foreground = (ForegroundWindow)pc_proc(module, "GetForegroundWindow");
            window_pid = (WindowProcessId)pc_proc(module, "GetWindowThreadProcessId");
        }
    }
    if (!foreground || !window_pid) return player_camera::UNKNOWN;
    void *window = foreground();
    DWORD32 pid = 0;
    if (!window) return player_camera::BLOCKED;
    if (!window_pid(window, &pid) || !pid) return player_camera::UNKNOWN;
    return pid == pc_pid() ? player_camera::CLEAR : player_camera::BLOCKED;
}

static void observe(unsigned char *ui) {
    using namespace player_camera;
    // At most 1024 lines per process, no per-frame disk writes.
    if (records >= 1024) return;
    ++samples;
    unsigned char *gl = (unsigned char *)TheGameLogic;
    unsigned char *view = (unsigned char *)TheTacticalView;
    unsigned char *gd = (unsigned char *)TheGlobalData;
    Context c;
    c.mode = gl ? *(int *)(gl + GL_MODE) : -1;
    for (int i = 0; i < COUNT; ++i) c.gate[i] = UNKNOWN;
    // Never inspect view/UI fields in shell, network or replay modes.
    if (c.mode == 0 || c.mode == 2) {
        if (ui) {
            c.gate[UI_ENGINE_INPUT] = flag(ui[0x0d], true);
            c.gate[UI_SCRIPT_INPUT] = flag(ui[0x0e], true);
            c.gate[UI_LEGACY_INPUT] = flag(ui[0x838], true);
        }
        c.gate[WINDOW_FOREGROUND] = foreground_state();
        // Confirm this is the W3DView primary vtable installed by the
        // baseline constructor at VA 0x00b45b5d before accessing its fields.
        if (view && *(unsigned long *)view == 0x011217a0ul) {
            c.gate[ACTIVE_VIEW] = *(void **)(view + 0x104) ? CLEAR : BLOCKED;
            const int active = view[0x1dc] || view[0x204] || view[0x228] ||
                view[0x254] || view[0x27c] || view[0x27d] || view[0x23b8] ||
                *(int *)(view + 0x2354);
            c.gate[SCRIPT_MOVEMENT] = active ? BLOCKED : CLEAR;
            // Getter bodies at VA 0x0085be30 and 0x0085beb0 return +0x58/+0x5c.
            c.gate[OBJECT_LOCK] = *(unsigned long *)(view + 0x58) ? BLOCKED : CLEAR;
            c.gate[DRAWABLE_LOCK] = *(unsigned long *)(view + 0x5c) ? BLOCKED : CLEAR;
            c.gate[SLAVE_MODE] = flag(view[0x2429], false);
        }
        if (gd) c.gate[CAMERA_DISABLED] = flag(gd[0xa90], false);
        // NO_MODAL and NO_TEXT_FOCUS deliberately UNKNOWN until verified.
    }
    unsigned clear = 0, blocked = 0;
    for (int i = 0; i < COUNT; ++i) {
        if (c.gate[i] == CLEAR) clear |= 1u << i;
        if (c.gate[i] == BLOCKED) blocked |= 1u << i;
    }
    if (c.mode == last_mode && clear == last_clear && blocked == last_blocked) return;
    last_mode = c.mode;
    last_clear = clear;
    last_blocked = blocked;
    ++records;
    CameraLog *log = pc_open("PlayerCameraGate.jsonl", "a");
    if (log) {
        pc_print(log, "{\"sample\":%u,\"mode\":%d,\"clear_mask\":%u,\"blocked_mask\":%u,\"allowed\":%d}\n",
                 samples, c.mode, clear, blocked, allowed(c) ? 1 : 0);
        pc_close(log);
    }
}
}

extern "C" __declspec(dllexport) void __cdecl replaycam_update(void *ui) {
    observe((unsigned char *)ui);
    replaycam_original_update(ui);
}
