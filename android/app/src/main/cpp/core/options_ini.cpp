#include "options_ini.h"

#include <algorithm>
#include <sstream>

namespace bfme::core {

namespace {
std::string trim(const std::string& s) {
    const size_t start = s.find_first_not_of(" \t\r\n");
    if (start == std::string::npos) return "";
    const size_t end = s.find_last_not_of(" \t\r\n");
    return s.substr(start, end - start + 1);
}
}  // namespace

GameOptions options_for_preset(GraphicsPreset preset, int width, int height) {
    GameOptions o;
    o.resolution_width = std::max(800, width);
    o.resolution_height = std::max(600, height);
    o.preset = preset;

    switch (preset) {
        case GraphicsPreset::Original:
            o.ideal_static_game_lod = 3;
            o.texture_reduction = 0;
            o.anisotropic_level = 2;
            o.use_shadow_volumes = true;
            o.use_shadow_decals = true;
            o.heat_effects = true;
            o.bloom_enabled = false;
            o.fps_limit = 30;
            break;
        case GraphicsPreset::Balanced:
            o.ideal_static_game_lod = 3;
            o.texture_reduction = 0;
            o.anisotropic_level = 4;
            o.use_shadow_volumes = true;
            o.use_shadow_decals = true;
            o.heat_effects = true;
            o.bloom_enabled = true;
            o.fps_limit = 30;
            break;
        case GraphicsPreset::High:
            o.ideal_static_game_lod = 4;
            o.texture_reduction = 0;
            o.anisotropic_level = 8;
            o.use_shadow_volumes = true;
            o.use_shadow_decals = true;
            o.heat_effects = true;
            o.bloom_enabled = true;
            o.fps_limit = 60;
            break;
        case GraphicsPreset::Ultra:
            o.ideal_static_game_lod = 5;
            o.texture_reduction = 0;
            o.anisotropic_level = 16;
            o.use_shadow_volumes = true;
            o.use_shadow_decals = true;
            o.heat_effects = true;
            o.bloom_enabled = true;
            o.fps_limit = 60;
            break;
        case GraphicsPreset::PowerSaver:
            o.ideal_static_game_lod = 2;
            o.texture_reduction = 1;
            o.anisotropic_level = 2;
            o.use_shadow_volumes = false;
            o.use_shadow_decals = true;
            o.heat_effects = false;
            o.bloom_enabled = false;
            o.fps_limit = 30;
            break;
        case GraphicsPreset::Custom:
        default:
            break;
    }
    return o;
}

std::string serialize_options_ini(const GameOptions& o) {
    std::ostringstream ss;
    ss << "AllHealthBars = yes\n";
    ss << "AmbientVolume = " << o.sfx_volume << ".000000\n";
    ss << "AudioLOD = High\n";
    ss << "Brightness = 50\n";
    ss << "FlashTutorial = 0\n";
    ss << "GameSpyIPAddress = 0.0.0.0\n";
    ss << "HasSeenLogoMovies = yes\n";
    ss << "HeatEffects = " << (o.heat_effects ? "yes" : "no") << "\n";
    ss << "IdealStaticGameLOD = ";
    switch (o.ideal_static_game_lod) {
        case 0: ss << "VeryLow\n"; break;
        case 1: ss << "Low\n"; break;
        case 2: ss << "Medium\n"; break;
        case 3: ss << "High\n"; break;
        case 4: ss << "VeryHigh\n"; break;
        default: ss << "UltraHigh\n"; break;
    }
    ss << "IsThreaded = yes\n";
    ss << "MovieVolume = " << o.music_volume << ".000000\n";
    ss << "MusicVolume = " << o.music_volume << ".000000\n";
    ss << "Resolution = " << o.resolution_width << " " << o.resolution_height << "\n";
    ss << "SFXVolume = " << o.sfx_volume << ".000000\n";
    ss << "ScrollFactor = " << o.scroll_factor << "\n";
    ss << "SendDelay = no\n";
    ss << "StaticGameLOD = Custom\n";
    ss << "TextureReduction = " << o.texture_reduction << "\n";
    ss << "UseAlternateMouse = no\n";
    ss << "UseCloudMap = yes\n";
    ss << "UseDoubleClickAttackMove = no\n";
    ss << "UseLightMap = yes\n";
    ss << "UseShadowDecals = " << (o.use_shadow_decals ? "yes" : "no") << "\n";
    ss << "UseShadowVolumes = " << (o.use_shadow_volumes ? "yes" : "no") << "\n";
    ss << "VoiceVolume = " << o.voice_volume << ".000000\n";
    // BFME Modern 0.31 Unified / Android extensions
    ss << "; BFME Modern Android 1.0 (0.31 Unified Compatible)\n";
    ss << "ModernAnisotropicLevel = " << o.anisotropic_level << "\n";
    ss << "ModernBloom = " << (o.bloom_enabled ? "yes" : "no") << "\n";
    ss << "ModernHorPlus = " << (o.widescreen_hor_plus ? "yes" : "no") << "\n";
    ss << "ModernFpsLimit = " << o.fps_limit << "\n";
    ss << "ModernCameraFov = " << o.camera_fov_deg << "\n";
    ss << "ModernCameraHeightScale = " << o.camera_height_scale << "\n";
    return ss.str();
}

GameOptions parse_options_ini(const std::string& content) {
    GameOptions o;
    std::istringstream iss(content);
    std::string line;
    while (std::getline(iss, line)) {
        line = trim(line);
        if (line.empty() || line[0] == ';') continue;
        const size_t eq = line.find('=');
        if (eq == std::string::npos) continue;
        const std::string key = trim(line.substr(0, eq));
        const std::string val = trim(line.substr(eq + 1));
        if (key == "Resolution") {
            std::istringstream r(val);
            r >> o.resolution_width >> o.resolution_height;
        } else if (key == "ScrollFactor") {
            o.scroll_factor = std::stoi(val);
        } else if (key == "TextureReduction") {
            o.texture_reduction = std::stoi(val);
        } else if (key == "UseShadowVolumes") {
            o.use_shadow_volumes = (val == "yes");
        } else if (key == "UseShadowDecals") {
            o.use_shadow_decals = (val == "yes");
        } else if (key == "HeatEffects") {
            o.heat_effects = (val == "yes");
        } else if (key == "ModernAnisotropicLevel") {
            o.anisotropic_level = std::stoi(val);
        } else if (key == "ModernBloom") {
            o.bloom_enabled = (val == "yes");
        } else if (key == "ModernHorPlus") {
            o.widescreen_hor_plus = (val == "yes");
        } else if (key == "ModernFpsLimit") {
            o.fps_limit = std::stoi(val);
        } else if (key == "ModernCameraFov") {
            o.camera_fov_deg = std::stof(val);
        } else if (key == "ModernCameraHeightScale") {
            o.camera_height_scale = std::stof(val);
        } else if (key == "MusicVolume") {
            o.music_volume = static_cast<int>(std::stof(val));
        } else if (key == "SFXVolume") {
            o.sfx_volume = static_cast<int>(std::stof(val));
        } else if (key == "VoiceVolume") {
            o.voice_volume = static_cast<int>(std::stof(val));
        }
    }
    return o;
}

}  // namespace bfme::core
