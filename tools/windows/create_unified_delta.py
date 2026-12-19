"""Build and self-verify BFMD1 copy/literal deltas from locally owned 1.03 base assets.

No copyrighted retail EXE or APT archive bytes are shipped in the distributable
package; only copy offsets into the user's verified retail 1.03 files plus our
open-source mod payloads (.bfmemod / detour bytes / Options.apt additions).
"""
import hashlib
import json
import struct
import sys
from pathlib import Path


def make_delta(source: bytes, target: bytes) -> bytes:
    """Encode target as BFMD1 copy ('C') and literal ('L') ops referencing source."""
    block = 32
    anchors = {source[i:i + block]: i for i in range(0, len(source) - block + 1, block)}
    output = bytearray(b"BFMD1" + struct.pack("<I", len(target)))
    pending = bytearray()

    def flush():
        if pending:
            output.extend(b"L" + struct.pack("<I", len(pending)) + pending)
            pending.clear()

    position = 0
    src_len = len(source)
    tgt_len = len(target)
    while position < tgt_len:
        part = target[position:position + block]
        offset = (
            position
            if len(part) == block and source[position:position + block] == part
            else anchors.get(part)
        )
        if offset is None:
            pending.append(target[position])
            position += 1
            continue
        length = block
        while (
            position + length + 4096 <= tgt_len
            and offset + length + 4096 <= src_len
            and source[offset + length:offset + length + 4096]
            == target[position + length:position + length + 4096]
        ):
            length += 4096
        while (
            position + length < tgt_len
            and offset + length < src_len
            and source[offset + length] == target[position + length]
        ):
            length += 1
        flush()
        output.extend(b"C" + struct.pack("<II", offset, length))
        position += length
    flush()
    return bytes(output)


def apply_delta(source: bytes, patch: bytes) -> bytes:
    """Reconstruct target bytes from source and a BFMD1 delta (for verification/tests)."""
    if len(patch) < 9 or patch[:5] != b"BFMD1":
        raise ValueError("Invalid BFMD1 header")
    expected_size = struct.unpack_from("<I", patch, 5)[0]
    if expected_size == 0 or expected_size > 32 * 1024 * 1024:
        raise ValueError(f"Invalid target size: {expected_size}")
    out = bytearray()
    pos = 9
    patch_len = len(patch)
    while pos < patch_len:
        op = patch[pos]
        pos += 1
        if op == 67:  # 'C' copy
            if pos + 8 > patch_len:
                raise ValueError("Truncated copy op")
            offset, count = struct.unpack_from("<II", patch, pos)
            pos += 8
            if count == 0 or offset + count > len(source) or len(out) + count > expected_size:
                raise ValueError("Copy range out of bounds")
            out.extend(source[offset:offset + count])
        elif op == 76:  # 'L' literal
            if pos + 4 > patch_len:
                raise ValueError("Truncated literal length")
            count = struct.unpack_from("<I", patch, pos)[0]
            pos += 4
            if count == 0 or pos + count > patch_len or len(out) + count > expected_size:
                raise ValueError("Literal range out of bounds")
            out.extend(patch[pos:pos + count])
            pos += count
        else:
            raise ValueError(f"Unknown BFMD1 op: {op}")
    if len(out) != expected_size:
        raise ValueError(f"Reconstructed size mismatch: {len(out)} != {expected_size}")
    return bytes(out)


def build_package_deltas(base: Path, built: Path, package: Path) -> dict:
    package.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name in ("lotrbfme.exe", "apt/options.big"):
        source = (base / name).read_bytes()
        target = (built / name).read_bytes()
        patch = make_delta(source, target)
        reconstructed = apply_delta(source, patch)
        if reconstructed != target:
            raise RuntimeError(f"BFMD1 round-trip verification failed for {name}")
        output = name.replace("/", "-") + ".delta"
        (package / output).write_bytes(patch)
        manifest[name] = dict(
            patch=output,
            source=hashlib.sha256(source).hexdigest(),
            target=hashlib.sha256(target).hexdigest(),
            sha256=hashlib.sha256(patch).hexdigest(),
            patch_bytes=len(patch),
            target_bytes=len(target),
        )
    (package / "Payload.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main():
    if len(sys.argv) != 4:
        raise SystemExit(
            "usage: create_unified_delta.py <retail-1.03-files-dir> <built-dir> <package-dir>"
        )
    manifest = build_package_deltas(*(Path(arg) for arg in sys.argv[1:]))
    for name, info in manifest.items():
        print(
            f"delta {name}: {info['patch_bytes']:,} B -> target {info['target_bytes']:,} B "
            f"(sha256 {info['target'][:12]}...)"
        )


if __name__ == "__main__":
    main()
