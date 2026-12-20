#include "bfmd1_patcher.h"

#include <cstring>

namespace bfme::core {

namespace {
constexpr size_t kHeaderSize = 9;
constexpr uint32_t kMaxTargetSize = 32u * 1024u * 1024u;

uint32_t read_le32(const uint8_t* p) {
    return static_cast<uint32_t>(p[0]) |
           (static_cast<uint32_t>(p[1]) << 8) |
           (static_cast<uint32_t>(p[2]) << 16) |
           (static_cast<uint32_t>(p[3]) << 24);
}
}  // namespace

Bfmd1Result apply_bfmd1_delta(
    const uint8_t* source,
    size_t source_size,
    const uint8_t* patch,
    size_t patch_size) {
    Bfmd1Result res;
    if (!patch || patch_size < kHeaderSize || std::memcmp(patch, "BFMD1", 5) != 0) {
        res.error = "Invalid BFMD1 header";
        return res;
    }

    const uint32_t expected_size = read_le32(patch + 5);
    if (expected_size == 0 || expected_size > kMaxTargetSize) {
        res.error = "Invalid BFMD1 target size";
        return res;
    }

    res.output.reserve(expected_size);
    size_t pos = kHeaderSize;
    while (pos < patch_size) {
        const uint8_t op = patch[pos++];
        if (op == 'C') {
            if (pos + 8 > patch_size) {
                res.error = "Truncated BFMD1 copy op";
                res.output.clear();
                return res;
            }
            const uint32_t offset = read_le32(patch + pos);
            const uint32_t count = read_le32(patch + pos + 4);
            pos += 8;
            if (count == 0 || !source ||
                static_cast<uint64_t>(offset) + count > source_size ||
                res.output.size() + count > expected_size) {
                res.error = "BFMD1 copy range out of bounds";
                res.output.clear();
                return res;
            }
            res.output.insert(res.output.end(), source + offset, source + offset + count);
        } else if (op == 'L') {
            if (pos + 4 > patch_size) {
                res.error = "Truncated BFMD1 literal length";
                res.output.clear();
                return res;
            }
            const uint32_t count = read_le32(patch + pos);
            pos += 4;
            if (count == 0 || pos + count > patch_size ||
                res.output.size() + count > expected_size) {
                res.error = "BFMD1 literal range out of bounds";
                res.output.clear();
                return res;
            }
            res.output.insert(res.output.end(), patch + pos, patch + pos + count);
            pos += count;
        } else {
            res.error = "Unknown BFMD1 op";
            res.output.clear();
            return res;
        }
    }

    if (res.output.size() != expected_size) {
        res.error = "BFMD1 reconstructed size mismatch";
        res.output.clear();
        return res;
    }

    res.ok = true;
    return res;
}

}  // namespace bfme::core
