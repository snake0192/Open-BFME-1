"""Generate an inactive limiter bridge, with explicit callback contract.

At 0x6bf50 EDI is the last time sample, ESI the original interval.
Callback is optional, cdecl(previous, now, limit), must not throw, change
engine timing globals, or enter another update. No callback is installed here.
Sleep(0) returns inside the stub, not at the original call site. Success
resumes at RESUME. No unwind metadata: SEH, exceptions and longjmp across
the bridge are unsupported. A non-null slot requires OS-enabled FXSR/SSE,
sufficient stack and a legacy x86 cdecl callback preserving EBP. No AVX
upper-state preservation. Keep the slot null until verified on Windows.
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
    # Save the pushad frame in EBP. Align the 512-byte FXSAVE image
    # independently of the caller. Start with an empty x87 stack and
    # default MXCSR. The MXCSR constant doubles as argument padding.
    callback = bytes.fromhex(
        "89 e5 83 e4 f0 81 ec 00 02 00 00 "  # frame, align, reserve
        "0f ae 04 24 db e3 "                  # fxsave [esp], fninit
        "68 80 1f 00 00 0f ae 14 24 "         # push 1f80, ldmxcsr [esp]
        "56 57 ff 35") + struct.pack("<I", PREVIOUS)
    callback += bytes.fromhex(
        "fc ff d0 83 c4 10 "                  # cld, call eax, drop args + pad
        "0f ae 0c 24 89 ec")                  # fxrstor [esp], mov esp,ebp
    code = bytearray(b"\x9c\x60\xa1" + struct.pack("<I", callback_slot))
    code += bytes.fromhex("85 c0 74") + struct.pack("b", len(callback))
    code += callback
    code+=b"\x61\x9d"+ORIGINAL
    code+=jump(stub+len(code),RESUME)
    return bytes(code)

def entry(stub):
    return jump(SITE,stub)+b"\x90"*(len(ORIGINAL)-5)
