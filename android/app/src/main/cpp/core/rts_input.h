#pragma once

#include <cstdint>

namespace bfme::core {

enum class InputMode : int {
    Controller = 0,
    Touchscreen = 1,
    MouseKeyboard = 2,
};

struct RtsInputConfig {
    float cursor_speed_px_per_sec = 900.0f;
    float stick_deadzone = 0.14f;
    float camera_pan_speed = 1.0f;
    float camera_zoom_speed = 1.0f;
    float camera_rotate_speed = 1.0f;
    float touch_drag_threshold_px = 18.0f;
};

struct RtsCursorState {
    float x = 0.0f;
    float y = 0.0f;
    bool box_selecting = false;
    float box_start_x = 0.0f;
    float box_start_y = 0.0f;
    float camera_pan_x = 0.0f;
    float camera_pan_y = 0.0f;
    float camera_zoom_delta = 0.0f;
    float camera_rotate_delta = 0.0f;
    int active_unit_group = -1;
    InputMode mode = InputMode::Controller;
};

class RtsInputEngine {
public:
    explicit RtsInputEngine(int viewport_w = 1920, int viewport_h = 1080);

    void set_viewport(int w, int h);
    void set_config(const RtsInputConfig& cfg);
    void set_mode(InputMode mode);

    // Controller update (left stick moves virtual cursor, right stick pans camera, triggers zoom)
    void update_gamepad(
        float left_x, float left_y,
        float right_x, float right_y,
        float lt, float rt,
        float dt_sec);

    void begin_box_select();
    void end_box_select();
    void select_unit_group(int group_index);

    // Touch input (single finger tap/drag-box vs two-finger pan/pinch)
    void on_touch_down(float x, float y, int pointer_count);
    void on_touch_move(float x, float y, int pointer_count, float pinch_delta);
    void on_touch_up(int remaining_pointers);

    // External mouse
    void on_mouse_move(float x, float y);

    const RtsCursorState& state() const { return state_; }

private:
    float apply_deadzone(float v) const;
    void clamp_cursor();

    int viewport_w_ = 1920;
    int viewport_h_ = 1080;
    RtsInputConfig cfg_;
    RtsCursorState state_;
    float touch_down_x_ = 0.0f;
    float touch_down_y_ = 0.0f;
};

}  // namespace bfme::core
