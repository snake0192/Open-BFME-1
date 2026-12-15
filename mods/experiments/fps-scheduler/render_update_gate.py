"""Standalone x86 gate for the verified scene-object update site.
Not installed in any game binary. The flag is owned by a future render scope.
Only exact value 1 skips the original void thiscall; all others forward.
"""
import struct

SITE = 0x71445F
ORIGINAL = bytes.fromhex("8b01ff5034")
CONTINUE = SITE + len(ORIGINAL)

def rel32(src, dst):
    return struct.pack("<i", dst - (src + 5))

def gate(stub_rva, flag_va, original=ORIGINAL):
    if original != ORIGINAL:
        raise ValueError("unexpected scene update bytes")
    if not 0 <= flag_va <= 0xffffffff:
        raise ValueError("invalid flag address")
    # pushfd; cmp byte ptr [flag],1; je skip
    # popfd; original mov eax,[ecx]; call [eax+34]; jmp continue
    # skip: popfd; jmp continue
    code = bytearray(b"\x9c\x80\x3d" + struct.pack("<I",flag_va) + b"\x01\x74\x0b")
    code += b"\x9d" + ORIGINAL
    code += b"\xe9" + rel32(stub_rva+len(code), CONTINUE)
    code += b"\x9d"
    code += b"\xe9" + rel32(stub_rva+len(code), CONTINUE)
    return bytes(code)

def entry_jump(stub_rva):
    return b"\xe9" + rel32(SITE,stub_rva)
