"""Build copy/literal instructions from locally owned input assets."""
import hashlib
import json
import struct
import sys
from pathlib import Path


def delta(source, target):
    block = 32
    anchors = {source[i:i + block]: i for i in range(0, len(source)-block+1, block)}
    output = bytearray(b"BFMD1" + struct.pack("<I", len(target)))
    pending = bytearray()

    def flush():
        if pending:
            output.extend(b"L" + struct.pack("<I", len(pending)) + pending)
            pending.clear()

    position = 0
    while position < len(target):
        part = target[position:position + block]
        offset = position if len(part) == block and source[position:position+block] == part else anchors.get(part)
        if offset is None:
            pending.append(target[position])
            position += 1
            continue
        length = block
        while (position + length + 4096 <= len(target) and
               source[offset+length:offset+length+4096] == target[position+length:position+length+4096]):
            length += 4096
        while (position+length < len(target) and offset+length < len(source) and
               source[offset+length] == target[position+length]):
            length += 1
        flush()
        output.extend(b"C" + struct.pack("<II", offset, length))
        position += length
    flush()
    return bytes(output)


def main(base, built, package):
    manifest = {}
    for name in ("lotrbfme.exe", "apt/options.big"):
        source, target = (base/name).read_bytes(), (built/name).read_bytes()
        patch = delta(source, target)
        output = name.replace("/", "-")+".delta"
        (package/output).write_bytes(patch)
        manifest[name] = dict(patch=output, source=hashlib.sha256(source).hexdigest(),
                              target=hashlib.sha256(target).hexdigest(),
                              sha256=hashlib.sha256(patch).hexdigest())
    (package/"Payload.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
