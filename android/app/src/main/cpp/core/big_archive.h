#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace bfme::core {

struct BigEntry {
    uint32_t offset = 0;
    uint32_t size = 0;
    std::string path;
};

struct BigArchiveInfo {
    bool valid = false;
    std::string magic;
    uint32_t archive_size = 0;
    uint32_t entry_count = 0;
    uint32_t first_entry_offset = 0;
    std::vector<BigEntry> entries;
    std::string error;
};

// Parses and validates a BFME 1 BIGF / BIG4 archive header and entry table.
BigArchiveInfo parse_big_archive_header(const uint8_t* data, size_t size, uint32_t max_entries_to_parse = 64);

}  // namespace bfme::core
