#include <cassert>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <string>
#include <vector>

#include "core/bfmd1_patcher.h"
#include "core/big_archive.h"
#include "core/options_ini.h"
#include "core/rts_input.h"

namespace {

void push_le32(std::vector<uint8_t>& buf, uint32_t v) {
    buf.push_back(static_cast<uint8_t>(v & 0xFF));
    buf.push_back(static_cast<uint8_t>((v >> 8) & 0xFF));
    buf.push_back(static_cast<uint8_t>((v >> 16) & 0xFF));
    buf.push_back(static_cast<uint8_t>((v >> 24) & 0xFF));
}

void push_be32(std::vector<uint8_t>& buf, uint32_t v) {
    buf.push_back(static_cast<uint8_t>((v >> 24) & 0xFF));
    buf.push_back(static_cast<uint8_t>((v >> 16) & 0xFF));
    buf.push_back(static_cast<uint8_t>((v >> 8) & 0xFF));
    buf.push_back(static_cast<uint8_t>(v & 0xFF));
}

void test_bfmd1_patcher() {
    const std::string src = "BFME1_RETAIL_103_PAYLOAD_DATA";
    std::vector<uint8_t> patch;
    patch.insert(patch.end(), {'B', 'F', 'M', 'D', '1'});
    const std::string expected = "BFME1_MODERN_031_DATA";
    push_le32(patch, static_cast<uint32_t>(expected.size()));
    // Copy "BFME1_" (offset 0, count 6)
    patch.push_back('C');
    push_le32(patch, 0);
    push_le32(patch, 6);
    // Literal "MODERN_031_" (11 bytes)
    const std::string lit = "MODERN_031_";
    patch.push_back('L');
    push_le32(patch, static_cast<uint32_t>(lit.size()));
    patch.insert(patch.end(), lit.begin(), lit.end());
    // Copy "DATA" (offset 25, count 4)
    patch.push_back('C');
    push_le32(patch, 25);
    push_le32(patch, 4);

    auto res = bfme::core::apply_bfmd1_delta(
        reinterpret_cast<const uint8_t*>(src.data()), src.size(),
        patch.data(), patch.size());
    assert(res.ok);
    const std::string actual(res.output.begin(), res.output.end());
    assert(actual == expected);

    // Invalid header must fail cleanly
    std::vector<uint8_t> bad = {'B', 'A', 'D', '0', '0', 1, 0, 0, 0};
    auto bad_res = bfme::core::apply_bfmd1_delta(
        reinterpret_cast<const uint8_t*>(src.data()), src.size(),
        bad.data(), bad.size());
    assert(!bad_res.ok);
}

void test_big_archive() {
    std::vector<uint8_t> big;
    big.insert(big.end(), {'B', 'I', 'G', 'F'});
    push_le32(big, 128);  // archive size
    push_be32(big, 1);    // 1 entry
    push_be32(big, 48);   // first entry offset
    // Entry 0: offset 48, size 16, path "data\\ini\\gamedata.ini\0"
    push_be32(big, 48);
    push_be32(big, 16);
    const std::string name = "data\\ini\\gamedata.ini";
    big.insert(big.end(), name.begin(), name.end());
    big.push_back(0);

    auto info = bfme::core::parse_big_archive_header(big.data(), big.size());
    assert(info.valid);
    assert(info.magic == "BIGF");
    assert(info.entry_count == 1);
    assert(info.entries.size() == 1);
    assert(info.entries[0].path == name);
    assert(!bfme::core::parse_big_archive_header(big.data(), 16).valid);
    big[23] = 100;
    assert(!bfme::core::parse_big_archive_header(big.data(), big.size()).valid);
}

void test_options_ini() {
    auto opts = bfme::core::options_for_preset(bfme::core::GraphicsPreset::High, 2160, 1856);
    const std::string ini = bfme::core::serialize_options_ini(opts);
    auto parsed = bfme::core::parse_options_ini(ini);
    assert(parsed.resolution_width == 2160);
    assert(parsed.resolution_height == 1856);
    assert(parsed.fps_limit == 60);
    assert(parsed.anisotropic_level == 8);
    assert(parsed.bloom_enabled);
    assert(parsed.widescreen_hor_plus);
}

void test_rts_input() {
    bfme::core::RtsInputEngine engine(1920, 1080);
    // Deadzone filter: small stick noise must not move cursor
    const float start_x = engine.state().x;
    engine.update_gamepad(0.05f, 0.05f, 0.0f, 0.0f, 0.0f, 0.0f, 0.016f);
    assert(engine.state().x == start_x);

    // Active stick movement moves virtual cursor
    engine.update_gamepad(1.0f, 0.0f, 0.5f, 0.0f, 0.0f, 1.0f, 0.1f);
    assert(engine.state().x > start_x);
    assert(engine.state().camera_zoom_delta > 0.0f);

    // Single-finger drag triggers box select; two-finger touch cancels box select and pans
    engine.on_touch_down(100.0f, 100.0f, 1);
    engine.on_touch_move(160.0f, 160.0f, 1, 0.0f);
    assert(engine.state().box_selecting);
    engine.on_touch_move(200.0f, 200.0f, 2, 0.25f);
    assert(!engine.state().box_selecting);
    assert(engine.state().camera_zoom_delta > 0.0f);
}

}  // namespace

int main() {
    test_bfmd1_patcher();
    test_big_archive();
    test_options_ini();
    test_rts_input();
    std::cout << "ALL BFME ANDROID NATIVE CORE TESTS PASSED\n";
    return 0;
}
