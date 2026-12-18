"""Dormant adapter to the retail GameEngine::update draw tail.

The shared marker must have a qualified owner before a live scheduler
can publish it. The adapter does not publish the marker or set a limit.
"""
import struct

SITE = 0x6E910
PROLOGUE = bytes.fromhex("5153568bf1")
FROZEN_DRAW = 0x6E951
TAIL = bytes.fromhex("8b0d64142f01c681c4000000008b0d5c6e33018b115e5b83c404ffa290000000")


def jump(start, target):
    return b"\xe9" + struct.pack("<i", target - start - 5)


def dispatch(stub, marker_va):
    code = bytearray(b"\x9c")  # pushfd
    branches = []

    def normal_if(opcode):
        branches.append(len(code) + 1)
        code.extend((opcode, 0))

    code.extend(b"\x80\x3d" + struct.pack("<I", marker_va) + b"\x01")
    normal_if(0x75)  # Only an exact marker.
    for address, opcode in ((0x12F7714, 0x75), (0x12F1464, 0x74), (0x1336E5C, 0x74)):
        code.extend(b"\x83\x3d" + struct.pack("<I", address) + b"\0")
        normal_if(opcode)  # Network, missing client, missing display.
    code.extend(bytes.fromhex(
        "9d"              # popfd
        "5356"            # Save nonvolatile scratch.
        "8b1d64142f01"    # ebx = client identity.
        "0fb6b3c4000000"  # esi = old advance byte.
    ))
    call = len(code)
    code.extend(b"\xe8\0\0\0\0")
    code.extend(bytes.fromhex(
        "9c"              # Retain Draw's return flags.
        "3b1d64142f01"    # Client still the same pointer?
        "750a"            # If changed, never write through the old pointer.
        "508bc68883c400000058"  # Save EAX, restore advance byte, restore EAX.
        "9d5e5bc3"        # popfd; pop esi; pop ebx; ret.
    ))
    frozen = len(code)
    code.extend(PROLOGUE)
    code.extend(jump(stub + len(code), FROZEN_DRAW))
    struct.pack_into("<i",code,call+1,frozen-call-5)
    normal = len(code)
    code.extend(b"\x9d" + PROLOGUE)
    code.extend(jump(stub + len(code), SITE + len(PROLOGUE)))
    for offset in branches:
        code[offset] = normal - offset - 1
    return bytes(code)

# The frozen flag at [esp+17h] diverts the fast-forward writer before
# reaching 6f40b0. Pin that branch rather than rewriting the fast path.
FROZEN_TEST = 0x6F40A8
FROZEN_TEST_BYTES = bytes.fromhex("8a44241784c07554")
CLOCK = 0x6F4109
CLOCK_END = 0x6F4142
REPEAT = 0x6F43E3
REPEAT_END = 0x6F4425
DISPLAY_REGIONS = {
    CLOCK: bytes.fromhex(
        "8b15c8d52e0180bab90b000001740f8b0d989d2f0185c97405e8d6d690ff"
        "8b0dccb12b01a164802f010fafce03c150a364802f01e8ce912000"
    ),
    REPEAT: bytes.fromhex("8a44241784c0"),
}


def display_gate(site, stub, marker_va):
    """Keep Draw's stock paths verbatim except within a marked scope."""
    original = DISPLAY_REGIONS[site]
    head = b"\x9c\x80\x3d" + struct.pack("<I", marker_va) + b"\x01\x74"
    normal_start = stub + len(head) + 2
    normal = bytearray(original)
    if site == CLOCK:
        for call in (0x6F4122, 0x6F413D):
            offset = call - site
            assert normal[offset] == 0xE8
            target = call + 5 + struct.unpack_from("<i", normal, offset + 1)[0]
            struct.pack_into("<i", normal, offset + 1, target - (normal_start + offset + 5))
    normal_path = b"\x9d" + normal + jump(normal_start + len(normal), site + len(original))
    # 6f414d does the original cdecl cleanup, including on the marked
    # path. Supply a stack slot without invoking Sync or publishing time.
    marked = b"\x9d\x6a\x00" if site == CLOCK else b"\x9d"
    destination = CLOCK_END if site == CLOCK else REPEAT_END
    marked += jump(stub + len(head) + 1 + len(normal_path) + len(marked), destination)
    return head + bytes([len(normal_path)]) + normal_path + marked
