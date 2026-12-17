"""Generate an unregistered normal-clock detour for offline x86 validation."""
import struct

SITE = 0x6f4127
RESUME = 0x6f4137
ORIGINAL = bytes.fromhex("8b0dccb12b01a164802f010fafce03c1")


def jump(start, end):
    return b"\xe9" + struct.pack("<i", end-start-5)


def detour(stub_rva, credit_va, original):
    if original != ORIGINAL:
        raise ValueError("unexpected normal clock bytes")
    address = struct.pack("<I", credit_va)
    # ECX starts with the native wrapped increment. Subtract the smaller
    # of increment and outstanding credit, preserving the original EDX.
    # The final ADD establishes flags for the effective increment.
    body = ORIGINAL[:-2] + b"\x52\x8b\x15" + address
    body += bytes.fromhex("3bd176028bd1 2bca 2915") + address
    body += bytes.fromhex("5a03c1")
    return jump(SITE, stub_rva) + b"\x90"*(len(ORIGINAL)-5), body + jump(stub_rva+len(body), RESUME)
