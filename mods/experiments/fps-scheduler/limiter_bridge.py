"""Generate an inactive limiter bridge, with explicit callback contract.

At 0x6bf50 EDI is the last time sample, ESI the original interval.
Callback is optional, cdecl(previous, now, limit), must not throw, change
engine timing globals, or enter another update. No callback is installed here.
The original Sleep(0) is always executed by the original instructions.
"""
import struct
SITE=0x6bf50
ORIGINAL=bytes.fromhex("6a00ff15308f3501")
RESUME=SITE+len(ORIGINAL)
PREVIOUS=0x012ed518

def jump(src,dst):
    return b"\xe9"+struct.pack("<i",dst-src-5)

def bridge(stub, callback_slot, original=ORIGINAL):
    if original!=ORIGINAL: raise ValueError("unexpected limiter bytes")
    if not 0<=callback_slot<=0xffffffff: raise ValueError("invalid slot")
    # Save flags/GPRs, load optional pointer; skip call when null.
    # cdecl arguments right-to-left: limit (ESI), now (EDI), previous.
    # Restore original registers/flags before executing original Sleep.
    code=bytearray(b"\x9c\x60\xa1"+struct.pack("<I",callback_slot)+b"\x85\xc0\x74\x0d")
    code+=b"\x56\x57\xff\x35"+struct.pack("<I",PREVIOUS)+b"\xfc\xff\xd0\x83\xc4\x0c"
    code+=b"\x61\x9d"+ORIGINAL
    code+=jump(stub+len(code),RESUME)
    return bytes(code)

def entry(stub):
    return jump(SITE,stub)+b"\x90"*(len(ORIGINAL)-5)
