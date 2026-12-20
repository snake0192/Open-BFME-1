#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace bfme::core {

struct Bfmd1Result {
    bool ok = false;
    std::vector<uint8_t> output;
    std::string error;
};

// Applies a BFMD1 copy/literal binary delta (compatible with BFME Modern 0.31 Unified)
// to `source` bytes and verifies the exact reconstructed output size.
Bfmd1Result apply_bfmd1_delta(
    const uint8_t* source,
    size_t source_size,
    const uint8_t* patch,
    size_t patch_size);

}  // namespace bfme::core
