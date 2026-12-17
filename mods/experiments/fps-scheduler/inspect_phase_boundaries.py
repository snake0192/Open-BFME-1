"""Read-only inventory of phase-gating candidates in the pinned 1.03 image."""
import hashlib
import struct

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86_const import X86_OP_IMM
import pefile
from inspect_render_calls import BASE, EXPECTED

BODIES = {
    "engine_update": (0x6e910, 392),
    "apt_draw": (0x465b30, 41),
    "apt_step": (0x892040, 53),
    "apt_arena_advance": (0x897110, 12),
    "view_update": (0x7446a0, 2618),
    "drawable_cache": (0x41cec0, 364),
    "display_draw": (0x6f3fc0, 1184),
    "destroy_drain": (0x4302b0, 97),
    "drawable_constructor": (0x418da0, 2484),
    "drawable_destructor": (0x419a10, 747),
    "default_draw_destructor": (0x7510d0, 147),
    "simple_scene_remove": (0x9438c0, 134),
    "destroy_drawable": (0x431110, 134),
    "inner_display_ui": (0x6eb500, 1215),
    "clear_ik": (0x410b60, 48),
    "ui_rva1f8f2": (0x44a6a0, 356),
    "filter_pre": (0x716a10, 49),
    "filter_post": (0x716a50, 54),
    "device_reset": (0x9082b0, 969),
    "deferred_release": (0x90f050, 175),
    "view_draw": (0x73e050, 5126),
    "overlay_update": (0x40ee90, 282),
    "world_animations": (0x43f640, 450),
    "trees": (0x737b70, 5457),
}
SITES = {
    "client_boundary": (0x6e943, "8b068bceff908000000084db7420"),
    "destroy_queue_head": (0x4302b0, "56578bf98b87e00000008b303bf07418"),
    "apt_update_and_clear": (0x465b3f, "ff5014c686c401000000"),
    "apt_step_call": (0x465b4e, "e8edc44200"),
    "apt_arena_mutation": (0x897110, "8305d478330160e934ffffff"),
    "device_reset_seh": (0x9082b0, "64a1000000006aff"),
    "view_frame_time": (0x745074, "a120f433012b0524f433017451"),
    "view_frustum_dispatch": (0x7450cf, "ff5054"),
    "stamp_compare": (0x41cee8, "39ae3c0200000f842b010000"),
    "rebuild_check": (0x41cf9c, "8a86b403000084c07509"),
    "rebuild_call": (0x41cfaa, "e88f7cc1ff"),
    "stamp_write": (0x41cffe, "89ae3c020000"),
    "sync_delta": (0x6f4127, "8b0dccb12b01a164802f010fafce03c150a364802f01e8ce912000"),
    "drawable_row_draw": (0x4190f7, "8dae50010000"),
    "drawable_row_client": (0x4193e3, "898654010000"),
    "drawable_row_third": (0x41959b, "898658010000"),
    "scene_notify_removed": (0x9438ce, "ff5068"),
    "clear_ik_call": (0x43111a, "e8dc58bdff"),
    "destroy_ret": (0x431193, "c20400"),
    "ui_slot130": (0x6eb720, "ff9230010000"),
    "manager_slot01c": (0x6eb726, "8b0de8192f018b01ff501c"),
    "ui_direct": (0x6eb7c8, "e8254193ff"),
    "clear_ik_virtual": (0x410b7e, "ff5020"),
    "world_animation_store": (0x43f70b, "d95a1c"),
    "postfx_dispatch": (0x73e184, "e8b67d8fff"),
    "overlay_decrement": (0x40eebb, "48"),
}


def pinned_image():
    raw = BASE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("unexpected baseline")
    pe = pefile.PE(data=raw, fast_load=True)
    if pe.OPTIONAL_HEADER.ImageBase != 0x400000:
        raise ValueError("unexpected image base")
    return pe


def inspect(pe):
    cs = Cs(CS_ARCH_X86, CS_MODE_32)
    cs.detail = True
    cs.skipdata = True
    boundaries = {}
    for label, (start, size) in BODIES.items():
        body = list(cs.disasm(pe.get_data(start,size), start))
        if sum(i.size for i in body) != size:
            raise ValueError(f"incomplete {label} disassembly")
        boundaries.update((i.address,i.size) for i in body if i.id)
        print(f"{label} {start:#x} size={size}")
        for i in body:
            if i.mnemonic == "call":
                target = ""
                if i.operands[0].type == X86_OP_IMM:
                    addr = i.operands[0].imm
                    stub = pe.get_data(addr,5)
                    if len(stub)==5 and stub[:1]==b"\xe9":
                        target = f" -> {addr+5+struct.unpack('<i',stub[1:])[0]:#x}"
                print(f"  {i.address:#x} {i.bytes.hex()} {i.op_str}{target}")
    for label,(start,hex_bytes) in SITES.items():
        expected = bytes.fromhex(hex_bytes)
        end = start+len(expected)
        cursor = start
        while cursor < end and cursor in boundaries:
            cursor += boundaries[cursor]
        if cursor != end or pe.get_data(start,len(expected)) != expected:
            raise ValueError(f"boundary mismatch: {label}")
        print(f"verified {label}: {start:#x} {hex_bytes}")
    for thunk, target in ((0x69fb,0x410b60),(0x34c3e,0x41b200),(0x1f8f2,0x44a6a0)):
        if pe.get_data(thunk,5) != b"\xe9"+struct.pack("<i",target-thunk-5):
            raise ValueError(f"changed thunk {thunk:#x}")


if __name__ == "__main__":
    with pinned_image() as image:
        inspect(image)
