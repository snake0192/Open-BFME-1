#ifndef BFME_PLAYER_CAMERA_GATE_H
#define BFME_PLAYER_CAMERA_GATE_H

// Pure policy; the caller must supply verified live observations.
// Unknown is deliberately distinct from clear. No engine writes here.
namespace player_camera {
enum State { UNKNOWN = 0, CLEAR = 1, BLOCKED = 2 };
enum Gate {
    ACTIVE_VIEW, UI_ENGINE_INPUT, UI_SCRIPT_INPUT, UI_LEGACY_INPUT,
    WINDOW_FOREGROUND, NO_MODAL, NO_TEXT_FOCUS, SCRIPT_MOVEMENT,
    OBJECT_LOCK, DRAWABLE_LOCK, SLAVE_MODE, CAMERA_DISABLED,
    COUNT
};
struct Context {
    int mode;
    State gate[COUNT];
};
inline bool allowed(const Context &c) {
    if (c.mode != 0 && c.mode != 2) return false;
    for (int i = 0; i < COUNT; ++i)
        if (c.gate[i] != CLEAR) return false;
    return true;
}
// All runtime observations must be explicitly classified before calling
// allowed. The default context denies everything.
}
#endif
