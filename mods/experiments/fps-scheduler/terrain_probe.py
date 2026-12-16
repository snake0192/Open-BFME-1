"""Offline interpolation experiment. No modbuild registration or runtime writer.

Both callers already pushed a RECT pointer and set the SEH state. Preserve
that setup and the original return address. Only exact marker 1 models a
callee that immediately returns with RET 4. Texture work remains reachable.
"""
import struct

# call bytes, ILT, resolved body
SITES = {
    0x71bd4e: (bytes.fromhex("e8fa8b8fff"), 0x1494d, 0x71b840),
    0x727ff7: (bytes.fromhex("e850668eff"), 0xe64c, 0x727a80),
}


def probe(site, stub, marker_va, original):
    expected, thunk, _ = SITES[site]
    if original != expected:
        raise ValueError("unexpected interpolation call")
    # pushfd / cmp byte ptr [marker],1 / je skip / popfd
    code = bytearray(b"\x9c\x80\x3d" + struct.pack("<I", marker_va) + b"\x01\x74\x06\x9d")
    # The test enters via CALL stub, so the original return PC is on stack.
    code += b"\xe9" + struct.pack("<i", thunk - (stub + len(code) + 5))
    return bytes(code) + b"\x9d\xc2\x04\x00"
