#include "rts_input.h"

#include <algorithm>
#include <cmath>

namespace bfme::core {

RtsInputEngine::RtsInputEngine(int viewport_w, int viewport_h)
    : viewport_w_(std::max(1, viewport_w)),
      viewport_h_(std::max(1, viewport_h)) {
    state_.x = viewport_w_ * 0.5f;
    state_.y = viewport_h_ * 0.5f;
}

void RtsInputEngine::set_viewport(int w, int h) {
    viewport_w_ = std::max(1, w);
    viewport_h_ = std::max(1, h);
    clamp_cursor();
}

void RtsInputEngine::set_config(const RtsInputConfig& cfg) {
    cfg_ = cfg;
}

void RtsInputEngine::set_mode(InputMode mode) {
    state_.mode = mode;
}

float RtsInputEngine::apply_deadzone(float v) const {
    const float av = std::fabs(v);
    if (av <= cfg_.stick_deadzone) return 0.0f;
    const float norm = (av - cfg_.stick_deadzone) / (1.0f - cfg_.stick_deadzone);
    return (v < 0.0f) ? -(norm * norm) : (norm * norm);
}

void RtsInputEngine::clamp_cursor() {
    state_.x = std::clamp(state_.x, 0.0f, static_cast<float>(viewport_w_ - 1));
    state_.y = std::clamp(state_.y, 0.0f, static_cast<float>(viewport_h_ - 1));
}

void RtsInputEngine::update_gamepad(
    float left_x, float left_y,
    float right_x, float right_y,
    float lt, float rt,
    float dt_sec) {
    state_.mode = InputMode::Controller;
    const float lx = apply_deadzone(left_x);
    const float ly = apply_deadzone(left_y);
    const float rx = apply_deadzone(right_x);
    const float ry = apply_deadzone(right_y);

    state_.x += lx * cfg_.cursor_speed_px_per_sec * dt_sec;
    state_.y += ly * cfg_.cursor_speed_px_per_sec * dt_sec;
    clamp_cursor();

    state_.camera_pan_x = rx * cfg_.camera_pan_speed;
    state_.camera_pan_y = ry * cfg_.camera_pan_speed;
    state_.camera_zoom_delta = (rt - lt) * cfg_.camera_zoom_speed;
}

void RtsInputEngine::begin_box_select() {
    state_.box_selecting = true;
    state_.box_start_x = state_.x;
    state_.box_start_y = state_.y;
}

void RtsInputEngine::end_box_select() {
    state_.box_selecting = false;
}

void RtsInputEngine::select_unit_group(int group_index) {
    if (group_index >= 0 && group_index <= 9) {
        state_.active_unit_group = group_index;
    }
}

void RtsInputEngine::on_touch_down(float x, float y, int pointer_count) {
    state_.mode = InputMode::Touchscreen;
    state_.x = x;
    state_.y = y;
    clamp_cursor();
    touch_down_x_ = state_.x;
    touch_down_y_ = state_.y;
    if (pointer_count >= 2) {
        state_.box_selecting = false;
    }
}

void RtsInputEngine::on_touch_move(float x, float y, int pointer_count, float pinch_delta) {
    state_.mode = InputMode::Touchscreen;
    if (pointer_count >= 2) {
        // Two-finger gesture: camera pan + pinch-to-zoom (never conflicts with box selection)
        state_.box_selecting = false;
        state_.camera_pan_x = (x - state_.x) * 0.01f * cfg_.camera_pan_speed;
        state_.camera_pan_y = (y - state_.y) * 0.01f * cfg_.camera_pan_speed;
        state_.camera_zoom_delta = pinch_delta * cfg_.camera_zoom_speed;
        state_.x = x;
        state_.y = y;
        clamp_cursor();
        return;
    }

    const float dx = x - touch_down_x_;
    const float dy = y - touch_down_y_;
    if (!state_.box_selecting &&
        std::hypot(dx, dy) >= cfg_.touch_drag_threshold_px) {
        state_.box_selecting = true;
        state_.box_start_x = touch_down_x_;
        state_.box_start_y = touch_down_y_;
    }
    state_.x = x;
    state_.y = y;
    clamp_cursor();
}

void RtsInputEngine::on_touch_up(int remaining_pointers) {
    if (remaining_pointers == 0) {
        state_.box_selecting = false;
        state_.camera_pan_x = 0.0f;
        state_.camera_pan_y = 0.0f;
        state_.camera_zoom_delta = 0.0f;
    }
}

void RtsInputEngine::on_mouse_move(float x, float y) {
    state_.mode = InputMode::MouseKeyboard;
    state_.x = x;
    state_.y = y;
    clamp_cursor();
}

}  // namespace bfme::core
