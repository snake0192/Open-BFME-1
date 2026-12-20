#pragma once

#include <cstdint>
#include <string>

namespace bfme::core {

enum class GraphicsPreset : int {
    Original = 0,
    Balanced = 1,
    High = 2,
    Ultra = 3,
    PowerSaver = 4,
    Custom = 5,
};

struct GameOptions {
    int resolution_width = 1920;
    int resolution_height = 1080;
    int fps_limit = 30;  // 30 or 60; simulation speed always remains locked to original 30 Hz
    int scroll_factor = 60;
    int ideal_static_game_lod = 3;  // 0=VeryLow, 1=Low, 2=Medium, 3=High, 4=VeryHigh, 5=UltraHigh
    int texture_reduction = 0;      // 0 = full texture quality
    int anisotropic_level = 8;      // 1, 2, 4, 8, 16
    bool use_shadow_volumes = true;
    bool use_shadow_decals = true;
    bool heat_effects = true;
    bool dynamic_lod = false;
    bool bloom_enabled = true;
    bool widescreen_hor_plus = true;
    float camera_fov_deg = 50.0f;
    float camera_height_scale = 1.0f;
    int music_volume = 70;
    int sfx_volume = 80;
    int voice_volume = 90;
    bool audio_3d = true;
    GraphicsPreset preset = GraphicsPreset::High;
};

GameOptions options_for_preset(GraphicsPreset preset, int width, int height);
std::string serialize_options_ini(const GameOptions& opts);
GameOptions parse_options_ini(const std::string& content);

}  // namespace bfme::core
