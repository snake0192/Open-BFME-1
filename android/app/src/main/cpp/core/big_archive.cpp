#include "big_archive.h"

#include <cstring>

namespace bfme::core {

namespace {
uint32_t read_be32(const uint8_t* p) {
    return (static_cast<uint32_t>(p[0]) << 24) |
           (static_cast<uint32_t>(p[1]) << 16) |
           (static_cast<uint32_t>(p[2]) << 8) |
           static_cast<uint32_t>(p[3]);
}

uint32_t read_le32(const uint8_t* p) {
    return static_cast<uint32_t>(p[0]) |
           (static_cast<uint32_t>(p[1]) << 8) |
           (static_cast<uint32_t>(p[2]) << 16) |
           (static_cast<uint32_t>(p[3]) << 24);
}
}  // namespace

BigArchiveInfo parse_big_archive_header(const uint8_t* data, size_t size, uint32_t max_entries_to_parse) {
    BigArchiveInfo info;
    if (!data || size < 16) {
        info.error = "Buffer too small for BIG header";
        return info;
    }

    if (std::memcmp(data, "BIGF", 4) != 0 && std::memcmp(data, "BIG4", 4) != 0) {
        info.error = "Invalid BIG magic (expected BIGF or BIG4)";
        return info;
    }

    info.magic.assign(reinterpret_cast<const char*>(data), 4);
    info.archive_size = read_le32(data + 4);
    info.entry_count = read_be32(data + 8);
    info.first_entry_offset = read_be32(data + 12);

    if (info.archive_size < 16 || info.first_entry_offset < 16 ||
        info.first_entry_offset > info.archive_size ||
        info.entry_count > (info.first_entry_offset - 16) / 9) {
        info.error = "Corrupt BIG archive size or header offset";
        return info;
    }

    size_t pos = 16;
    const uint32_t to_read = (info.entry_count < max_entries_to_parse) ? info.entry_count : max_entries_to_parse;
    info.entries.reserve(to_read);

    for (uint32_t i = 0; i < to_read; ++i) {
        if (pos + 9 > size) {
            info.error = "Truncated BIG index";
            return info;
        }
        BigEntry entry;
        entry.offset = read_be32(data + pos);
        entry.size = read_be32(data + pos + 4);
        pos += 8;

        const size_t name_start = pos;
        while (pos < size && data[pos] != 0) {
            ++pos;
        }
        if (pos >= size) {
            info.error = "Unterminated entry path in BIG header";
            return info;
        }
        entry.path.assign(reinterpret_cast<const char*>(data + name_start), pos - name_start);
        ++pos;  // skip null terminator
        if (pos > info.first_entry_offset || entry.offset > info.archive_size ||
            entry.size > info.archive_size - entry.offset) {
            info.error = "BIG entry outside archive";
            return info;
        }
        info.entries.push_back(std::move(entry));
    }

    info.valid = true;
    return info;
}

}  // namespace bfme::core
