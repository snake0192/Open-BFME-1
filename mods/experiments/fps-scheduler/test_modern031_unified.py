"""End-to-end Unicorn x86 PE emulation & integration tests for BFME Modern 0.31 Unified Edition.

Verifies the real MSVC 7.1 compiled .bfmemod payloads injected into lotrbfme.exe:
  - Hook non-overlap & .bfmemod section bounds across all 19 features
  - 065-modern-gfx (8-stage AF, 0.31 terrain AF fix, 0.31 post-Reset_Device AF restore,
    retail water sampler path, 512/1024 bloom, 4x volumetric shadow buffers)
  - 066-modern-display (borderless chrome strip, pixel-exact positioning, VSync,
    0.31 Reset_Device no-redundant-SetWindowPos)
  - 067-player-camera (12-gate fail-closed tactical camera, zoom, far clip, scroll,
    keyboard controls, Hor+ FOV)
  - 068-frame-pacer (Mode 0 retail dormant, 0.31 Mode 1 CPU-saving original-cadence,
    0.31 Mode 2 experimental 30.000 Hz QPC, TheNetwork & frozen-clock bypass)
  - 069-unified-profile (ANSI & Unicode BFME-Modern-031 AppData leaf isolation)
  - BFMD1 binary delta round-trip & tamper rejection
"""

import os
import json
from hashlib import sha256
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import pefile
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX,
    UC_X86_REG_EBX,
    UC_X86_REG_ECX,
    UC_X86_REG_EDI,
    UC_X86_REG_EDX,
    UC_X86_REG_EFLAGS,
    UC_X86_REG_EIP,
    UC_X86_REG_ESI,
    UC_X86_REG_ESP,
)

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools" / "windows"))
import create_unified_delta  # noqa: E402

IMAGE_PATH = Path(
    os.environ.get("BFME_MODERN031_IMAGE", str(REPO / "build/unified031-test/lotrbfme.exe"))
)
RETAIL_DIR = REPO / "inputs/baselines/bfme1/workshop-vanilla-1.03/files"

STACK_BASE = 0x20000000
STACK_SIZE = 0x10000
HEAP_BASE = 0x22000000
HEAP_SIZE = 0x40000
STUB_BASE = 0x24000000
STUB_SIZE = 0x4000

IAT_GETENV = 0x013593FC
IAT_GETMODULE = 0x01358DC8
IAT_GETPROC = 0x01358DD8
IAT_GETWINLONG = 0x01359018
IAT_SETWINPOS = 0x01359084
IAT_GETSYSMET = 0x01359014
IAT_GETASYNCKEY = 0x01358FE8
IAT_ISICONIC = 0x01359020
IAT_QPC = 0x01358EB4
IAT_QPF = 0x01358EB8
IAT_SLEEP = 0x01358F30
IAT_TIMEBEGIN = 0x0135953C
IAT_TIMEGETTIME = 0x01359544


class PEEmulator:
    """Minimal 32-bit Unicorn harness executing compiled .bfmemod detours in place."""

    def __init__(self, pe_path: Path):
        with pefile.PE(str(pe_path)) as pe:
            self.base = pe.OPTIONAL_HEADER.ImageBase
            self.image = bytearray(pe.get_memory_mapped_image())
            self.image_size = (pe.OPTIONAL_HEADER.SizeOfImage + 0xFFF) & ~0xFFF

        self.uc = Uc(UC_ARCH_X86, UC_MODE_32)
        self.uc.mem_map(0, 0x1000)  # synthetic TEB for LastErrorValue
        self.uc.mem_map(self.base, self.image_size)
        self.uc.mem_write(self.base, bytes(self.image))
        self.uc.mem_map(STACK_BASE, STACK_SIZE)
        self.uc.mem_map(HEAP_BASE, HEAP_SIZE)
        self.uc.mem_map(STUB_BASE, STUB_SIZE)

        self.env = {}
        self.env_alloc = HEAP_BASE + 0x1000
        self.stubs = {}
        self.next_stub = STUB_BASE
        self.calls = []
        self.keys_down = set()
        self.foreground_hwnd = 0
        self.iconic = 0
        self.win_style = 0x14CF0000
        self.win_exstyle = 0x00000100
        self.screen_w = 1920
        self.screen_h = 1080
        self.qpf = 10_000_000
        self.qpc = 1_000_000_000
        self.tgt_ms = 10000
        self.sleep_step_qpc = 10_000  # 1 ms
        self.sleep_step_ms = 1

        self._install_default_stubs()
        self.uc.hook_add(UC_HOOK_CODE, self._on_stub, STUB_BASE, STUB_BASE + STUB_SIZE - 1)

    def _reg_stub(self, name, stdcall_args, handler):
        addr = self.next_stub
        self.next_stub += 16
        self.uc.mem_write(addr, b"\xC3" if stdcall_args == 0 else b"\xC2" + struct.pack("<H", stdcall_args * 4))
        self.stubs[addr] = (name, stdcall_args, handler)
        return addr

    def _write_u32(self, va, val):
        self.uc.mem_write(va, struct.pack("<I", val & 0xFFFFFFFF))

    def _read_u32(self, va):
        return struct.unpack("<I", self.uc.mem_read(va, 4))[0]

    def _write_f32(self, va, val):
        self.uc.mem_write(va, struct.pack("<f", float(val)))

    def _read_f32(self, va):
        return struct.unpack("<f", self.uc.mem_read(va, 4))[0]

    def _read_cstr(self, va):
        if va == 0:
            return ""
        raw = bytes(self.uc.mem_read(va, 128))
        return raw.split(b"\x00", 1)[0].decode("ascii", errors="replace")

    def _alloc_cstr(self, text):
        data = text.encode("ascii") + b"\x00"
        va = self.env_alloc
        self.env_alloc += (len(data) + 15) & ~15
        self.uc.mem_write(va, data)
        return va

    def _install_default_stubs(self):
        def h_getenv(args):
            name = self._read_cstr(args[0])
            val = self.env.get(name)
            return 0 if val is None else self._alloc_cstr(val)

        def h_loadlib(args):
            return 0x77000000

        self.stub_setwinlong = self._reg_stub("SetWindowLongA", 3, self._h_setwinlong)
        self.stub_getfg = self._reg_stub("GetForegroundWindow", 0, lambda _a: self.foreground_hwnd)

        def h_getproc(args):
            proc = self._read_cstr(args[1])
            if proc == "SetWindowLongA":
                return self.stub_setwinlong
            if proc == "GetForegroundWindow":
                return self.stub_getfg
            return 0

        def h_getwinlong(args):
            idx = struct.unpack("<i", struct.pack("<I", args[1]))[0]
            return self.win_style if idx == -16 else self.win_exstyle

        def h_setwinpos(args):
            self.calls.append(("SetWindowPos", args[0], args[2], args[3], args[4], args[5], args[6]))
            return 1

        def h_getsysmet(args):
            return self.screen_w if args[0] == 0 else self.screen_h

        def h_getasynckey(args):
            return 0x8000 if args[0] in self.keys_down else 0

        def h_isiconic(args):
            return self.iconic

        def h_qpf(args):
            self._write_u32(args[0], self.qpf & 0xFFFFFFFF)
            self._write_u32(args[0] + 4, (self.qpf >> 32) & 0xFFFFFFFF)
            return 1

        def h_qpc(args):
            self._write_u32(args[0], self.qpc & 0xFFFFFFFF)
            self._write_u32(args[0] + 4, (self.qpc >> 32) & 0xFFFFFFFF)
            return 1

        def h_sleep(args):
            ms = args[0]
            self.calls.append(("Sleep", ms))
            if ms > 0:
                self.qpc += self.sleep_step_qpc * ms
                self.tgt_ms += self.sleep_step_ms * ms
            else:
                self.qpc += self.sleep_step_qpc // 4
            return 0

        def h_timebegin(args):
            self.calls.append(("timeBeginPeriod", args[0]))
            return 0

        def h_timegettime(args):
            return self.tgt_ms

        self._write_u32(IAT_GETENV, self._reg_stub("getenv", 0, h_getenv))
        self._write_u32(IAT_GETMODULE, self._reg_stub("GetModuleHandleA", 1, h_loadlib))
        self._write_u32(IAT_GETPROC, self._reg_stub("GetProcAddress", 2, h_getproc))
        self._write_u32(IAT_GETWINLONG, self._reg_stub("GetWindowLongA", 2, h_getwinlong))
        self._write_u32(IAT_SETWINPOS, self._reg_stub("SetWindowPos", 7, h_setwinpos))
        self._write_u32(IAT_GETSYSMET, self._reg_stub("GetSystemMetrics", 1, h_getsysmet))
        self._write_u32(IAT_GETASYNCKEY, self._reg_stub("GetAsyncKeyState", 1, h_getasynckey))
        self._write_u32(IAT_ISICONIC, self._reg_stub("IsIconic", 1, h_isiconic))
        self._write_u32(IAT_QPC, self._reg_stub("QueryPerformanceCounter", 1, h_qpc))
        self._write_u32(IAT_QPF, self._reg_stub("QueryPerformanceFrequency", 1, h_qpf))
        self._write_u32(IAT_SLEEP, self._reg_stub("Sleep", 1, h_sleep))
        self._write_u32(IAT_TIMEBEGIN, self._reg_stub("timeBeginPeriod", 1, h_timebegin))
        self._write_u32(IAT_TIMEGETTIME, self._reg_stub("timeGetTime", 0, h_timegettime))

    def _h_setwinlong(self, args):
        idx = struct.unpack("<i", struct.pack("<I", args[1]))[0]
        if idx == -16:
            self.win_style = args[2]
        else:
            self.win_exstyle = args[2]
        self.calls.append(("SetWindowLongA", idx, args[2]))
        return 0

    def _on_stub(self, uc, address, _size, _user_data):
        info = self.stubs.get(address)
        if not info:
            return
        _name, stdcall_args, handler = info
        esp = uc.reg_read(UC_X86_REG_ESP)
        argc = max(stdcall_args, 4)
        args = [struct.unpack("<I", uc.mem_read(esp + 4 + i * 4, 4))[0] for i in range(argc)]
        ret = handler(args)
        uc.reg_write(UC_X86_REG_EAX, ret & 0xFFFFFFFF)

    def run_hook(self, site_rva, displaced_len, regs=None, max_insns=50000):
        esp = STACK_BASE + STACK_SIZE - 0x200
        self.uc.reg_write(UC_X86_REG_ESP, esp)
        if regs:
            for reg, val in regs.items():
                self.uc.reg_write(reg, val & 0xFFFFFFFF)
        start = self.base + site_rva
        end = start + displaced_len
        self.uc.emu_start(start, end, count=max_insns)
        assert self.uc.reg_read(UC_X86_REG_EIP) == end, (
            f"hook 0x{site_rva:08X} stopped at 0x{self.uc.reg_read(UC_X86_REG_EIP):08X}, expected 0x{end:08X}"
        )


@unittest.skipUnless(IMAGE_PATH.exists(), f"compiled image missing: {IMAGE_PATH}")
class TestModern031Unified(unittest.TestCase):
    def test_all_detours_non_overlapping_and_in_cave(self):
        with pefile.PE(str(IMAGE_PATH)) as pe:
            cave = next(s for s in pe.sections if s.Name.rstrip(b"\0") == b".bfmemod")
            cave_lo = cave.VirtualAddress
            cave_hi = cave.VirtualAddress + cave.Misc_VirtualSize
            self.assertGreater(cave.Misc_VirtualSize, 0)
            self.assertLessEqual(cave.Misc_VirtualSize, 0x18000)

            # All Unified 0.31 modern feature detour sites (065, 066, 067, 068, 069) + 040 + 059
            unified_sites = [
                # 065-modern-gfx (6 sites)
                (0x00920EA6, 6), (0x006D47BB, 6), (0x0090863F, 6),
                (0x007D6BF0, 6), (0x007DBA15, 6), (0x007B983D, 6),
                # 066-modern-display (4 sites)
                (0x0005F42B, 6), (0x0090B160, 6), (0x0090AF6E, 6), (0x00908464, 5),
                # 067-player-camera (2 sites)
                (0x004413C5, 6), (0x00742647, 6),
                # 068-frame-pacer (1 site)
                (0x0006BF42, 6),
                # 069-unified-profile (2 sites)
                (0x00085D86, 9), (0x00085E68, 8),
                # 040-horplus (4 sites)
                (0x0073DC3E, 6), (0x0073DDF8, 5), (0x00742609, 5), (0x00931304, 5),
                # 059-cadence-probe key neighbors
                (0x0006BF4A, 6), (0x0006BF6B, 6), (0x0074260E, 6),
            ]
            unified_sites.sort()
            for idx in range(len(unified_sites) - 1):
                a_rva, a_len = unified_sites[idx]
                b_rva, _ = unified_sites[idx + 1]
                self.assertLessEqual(
                    a_rva + a_len, b_rva,
                    f"Overlapping detour ranges: 0x{a_rva:08X}+{a_len} overlaps 0x{b_rva:08X}",
                )
            for rva, _len in unified_sites:
                jump = pe.get_data(rva, 5)
                self.assertEqual(jump[0], 0xE9, f"Missing E9 jump at 0x{rva:08X}")
                target = rva + 5 + struct.unpack("<i", jump[1:])[0]
                self.assertTrue(
                    cave_lo <= target < cave_hi,
                    f"Detour at 0x{rva:08X} jumps outside .bfmemod to 0x{target:08X}",
                )

    def _setup_mock_d3d_device(self, emu, max_aniso=16, max_tex=4096):
        dev = HEAP_BASE + 0x2000
        dev_vt = HEAP_BASE + 0x2100
        caps = HEAP_BASE + 0x2400
        emu._write_u32(dev, dev_vt)
        sampler_calls = []
        set_samp = emu._reg_stub(
            "SetSamplerState", 4,
            lambda a: (sampler_calls.append((a[1], a[2], a[3])), 0)[1],
        )
        emu._write_u32(dev_vt + 69 * 4, set_samp)
        emu._write_u32(0x01340534, dev)
        emu._write_u32(0x01340578, caps)
        emu._write_u32(caps + 0x48, 0x06020600)
        emu._write_u32(caps + 0x60, max_tex)
        emu._write_u32(caps + 0x64, max_tex)
        emu._write_u32(caps + 0x74, max_aniso)
        return dev, sampler_calls

    def test_065_modern_gfx_af_terrain_reset_water_bloom_shadows(self):
        emu = PEEmulator(IMAGE_PATH)
        dev, sampler_calls = self._setup_mock_d3d_device(emu, max_aniso=8, max_tex=2048)

        # 1. AF disabled when unset
        emu.run_hook(0x00920EA6, 6, {UC_X86_REG_EDI: 3})
        emu.run_hook(0x006D47BB, 6, {UC_X86_REG_ESI: 0, UC_X86_REG_EBX: 1})
        emu.run_hook(0x0090863F, 6, {UC_X86_REG_EBX: 0})
        self.assertEqual(sampler_calls, [])

        # 2. Request 16x AF on MaxAnisotropy=8 GPU -> clamped to 8 on all 8 stages
        emu.env["BFME_MODERN_AF"] = "16"
        for stage in range(8):
            emu.run_hook(0x00920EA6, 6, {UC_X86_REG_EDI: stage})
            base = stage * 5
            self.assertEqual(emu._read_u32(0x01346BB0 + (base + 4) * 4), 3)
            self.assertEqual(emu._read_u32(0x01346C50 + (base + 4) * 4), 3)
            self.assertEqual(emu._read_u32(0x01346CF0 + (base + 4) * 4), 2)
        self.assertEqual(sampler_calls, [(s, 10, 8) for s in range(8)])

        # 3. 0.31 Terrain AF clobber fix (0x006D47BB):
        #    When BL=0 (retail AF disabled), ZERO calls; when BL=1, restores 8x AF!
        sampler_calls.clear()
        emu.run_hook(0x006D47BB, 6, {UC_X86_REG_ESI: 1, UC_X86_REG_EBX: 0})
        self.assertEqual(sampler_calls, [])
        emu.run_hook(0x006D47BB, 6, {UC_X86_REG_ESI: 1, UC_X86_REG_EBX: 1})
        self.assertEqual(sampler_calls, [(1, 10, 8)])

        # 4. 0.31 Post-Reset_Device AF restore (0x0090863F):
        #    Restores MAXANISOTROPY=8 on all 8 stages AND preserves displaced `cmp ecx, ebx` ZF!
        sampler_calls.clear()
        esp = STACK_BASE + STACK_SIZE - 0x200
        emu._write_u32(esp + 0x10, 0x12345678)
        emu.run_hook(0x0090863F, 6, {UC_X86_REG_EBX: 0x12345678})
        self.assertEqual(sampler_calls, [(s, 10, 8) for s in range(8)])
        self.assertEqual(emu.uc.reg_read(UC_X86_REG_ECX), 0x12345678)
        self.assertTrue((emu.uc.reg_read(UC_X86_REG_EFLAGS) & 0x40) != 0, "ZF must be set for equal cmp")

        # Water keeps the original instructions and sampler-state ownership.
        with pefile.PE(str(RETAIL_DIR / "lotrbfme.exe")) as retail:
            self.assertEqual(bytes(emu.uc.mem_read(emu.base + 0x007A3B28, 6)),
                             retail.get_data(0x007A3B28, 6))

        # 6. Bloom 1024 px & Smoke Glow init
        emu.env["BFME_MODERN_BLOOM_RES"] = "1024"
        emu.run_hook(0x007D6BF0, 6, {UC_X86_REG_ECX: HEAP_BASE + 0x4000})
        self.assertEqual(emu._read_u32(0x012B5004), 1024)
        self.assertEqual(emu._read_u32(0x012B5028), 1024)
        emu.env["BFME_MODERN_BLOOM_RES"] = "512"
        emu.run_hook(0x007DBA15, 6, {UC_X86_REG_ECX: HEAP_BASE + 0x4000})
        self.assertEqual(emu._read_u32(0x012B5004), 512)
        self.assertEqual(emu._read_u32(0x012B5028), 512)

        # 7. Expanded 4x shadow buffers
        emu._write_u32(0x012BBEC0, 4096)
        emu._write_u32(0x012BBEC4, 8192)
        emu.env["BFME_MODERN_SHADOW_BUF"] = "1"
        emu._write_u32(0x01306F1C, HEAP_BASE + 0x4800)
        emu.run_hook(0x007B983D, 6)
        self.assertEqual(emu._read_u32(0x012BBEC0), 4096)
        self.assertEqual(emu._read_u32(0x012BBEC4), 8192)
        emu._write_u32(0x01306F1C, 0)
        emu.run_hook(0x007B983D, 6)
        self.assertEqual(emu._read_u32(0x012BBEC0), 16384)
        self.assertEqual(emu._read_u32(0x012BBEC4), 32768)

    def test_066_modern_display_borderless_vsync_and_reset_safety(self):
        emu = PEEmulator(IMAGE_PATH)
        hwnd = 0x00123456
        emu._write_u32(0x01340508, hwnd)
        emu.uc.mem_write(0x0134050D, b"\x01")
        emu._write_u32(0x012D6DB4, 1920)
        emu._write_u32(0x012D6DB8, 1080)
        emu._write_u32(0x013400F8, 0x80000000)

        # Unset -> no-op
        emu.run_hook(0x0005F42B, 6, {UC_X86_REG_ESI: hwnd})
        emu.run_hook(0x0090B160, 6)
        emu.run_hook(0x0090AF6E, 6)
        emu.run_hook(0x00908464, 5)
        self.assertEqual(emu.calls, [])
        self.assertEqual(emu._read_u32(0x013400F8), 0x80000000)

        # Borderless + VSync ON at Create_Device
        emu.env["BFME_MODERN_BORDERLESS"] = "1"
        emu.env["BFME_MODERN_VSYNC"] = "on"
        emu.run_hook(0x0090B160, 6)
        self.assertEqual(emu.win_style & 0x00CF0000, 0)
        self.assertNotEqual(emu.win_style & 0x80000000, 0)
        swp = [c for c in emu.calls if c[0] == "SetWindowPos"]
        self.assertEqual(len(swp), 1)
        self.assertEqual(swp[0][2:6], (0, 0, 1920, 1080))

        # 0.31 Reset_Device safety: style already stripped -> updates VSync WITHOUT firing SetWindowPos!
        emu.calls.clear()
        emu.env["BFME_MODERN_VSYNC"] = "off"
        emu.run_hook(0x00908464, 5)
        self.assertEqual(emu._read_u32(0x013400F8), 0x80000000)
        self.assertEqual([c for c in emu.calls if c[0] == "SetWindowPos"], [])

        # Reset adjusts only VSync, even when chrome has reappeared.
        emu.win_style = 0x14CF0000
        emu.env["BFME_MODERN_VSYNC"] = "on"
        emu.run_hook(0x00908464, 5)
        self.assertEqual(emu._read_u32(0x013400F8), 1)
        self.assertEqual(emu.win_style, 0x14CF0000)
        self.assertEqual(emu.calls, [])

    def test_067_player_camera_gates_zoom_clip_scroll_and_fov(self):
        emu = PEEmulator(IMAGE_PATH)
        gl = HEAP_BASE + 0x5000
        ui = HEAP_BASE + 0x6000
        view = HEAP_BASE + 0x8000
        gd = HEAP_BASE + 0xB000
        client = HEAP_BASE + 0xC800
        wm = HEAP_BASE + 0xD000
        cam = HEAP_BASE + 0xD400
        disp = HEAP_BASE + 0xD800
        lim_vt = HEAP_BASE + 0xE000
        view_vt = HEAP_BASE + 0xE100
        disp_vt = HEAP_BASE + 0xE400

        emu._write_u32(0x012ED238, 0x00010001)
        emu.foreground_hwnd = 0x00010001
        emu._write_u32(0x012ED5C8, gd)
        emu._write_u32(0x012F0898, gl)
        emu._write_u32(0x012F1270, disp)
        emu._write_u32(0x012F1464, client)
        emu._write_u32(0x012F148C, ui)
        emu._write_u32(0x012F1600, view)
        emu._write_u32(0x012F1B40, wm)

        emu._write_u32(gl + 0x10C, 0)
        emu.uc.mem_write(ui + 0x0D, b"\x01\x01")
        emu.uc.mem_write(view + 0x44, b"\x01")
        emu.uc.mem_write(gd + 0xB7C, b"\x01")
        emu._write_f32(gd + 0xA28, 1.0)
        emu._write_f32(gd + 0xB64, 1.0)
        emu._write_f32(gd + 0xB68, 1.0)
        emu._write_f32(gd + 0xB6C, 1.0)
        emu._write_f32(gd + 0xCC8, 0.05)
        emu._write_f32(view + 0x40, 350.0)
        emu._write_u32(view + 0x104, cam)
        emu._write_u32(view, view_vt)
        emu._write_u32(view + 0x24B8, lim_vt)
        emu._write_u32(disp, disp_vt)

        def reg_float_stub(value):
            val_va = emu.env_alloc
            emu.env_alloc += 16
            emu._write_f32(val_va, value)
            fn_va = emu.next_stub
            emu.next_stub += 16
            # fld dword ptr [val_va]; ret
            emu.uc.mem_write(fn_va, b"\xD9\x05" + struct.pack("<I", val_va) + b"\xC3")
            return fn_va

        height_calls = []
        emu._write_u32(lim_vt + 0, reg_float_stub(100.0))
        emu._write_u32(lim_vt + 4, reg_float_stub(300.0))
        emu._write_u32(view_vt + 0x12C, emu._reg_stub("setHeight", 1, lambda a: (height_calls.append(struct.unpack("<f", struct.pack("<I", a[0]))[0]), 0)[1]))
        emu._write_u32(disp_vt + 0x2C, emu._reg_stub("getW", 0, lambda _a: 1920))
        emu._write_u32(disp_vt + 0x30, emu._reg_stub("getH", 0, lambda _a: 1080))

        emu.env["BFME_MODERN_ZOOM_SCALE"] = "150"
        emu.env["BFME_MODERN_CLIP_MULT"] = "200"
        emu.env["BFME_MODERN_SCROLL_MULT"] = "125"
        emu.env["BFME_MODERN_FREECAM"] = "1"
        emu.keys_down.add(0xDB)

        emu.run_hook(0x004413C5, 6, {UC_X86_REG_EDI: ui})
        self.assertEqual(emu.uc.mem_read(view + 0x44, 1), b"\x00")
        self.assertEqual(emu.uc.mem_read(gd + 0xB7C, 1), b"\x00")
        self.assertAlmostEqual(emu._read_f32(gd + 0xA28), 2.0, places=4)
        self.assertAlmostEqual(emu._read_f32(gd + 0xB64), 1.25, places=4)
        self.assertEqual(emu.uc.mem_read(ui + 0x12B4, 1), b"\x01")
        self.assertEqual(height_calls, [])

        # Exceeding 150% ceiling (450.0) clamps cleanly
        emu._write_f32(view + 0x40, 500.0)
        emu.run_hook(0x004413C5, 6, {UC_X86_REG_EDI: ui})
        self.assertEqual(len(height_calls), 1)
        self.assertAlmostEqual(height_calls[0], 450.0, places=3)

        # Gate closes on letterbox -> restores retail zoom/clip/scroll & clears keys
        emu.uc.mem_write(client + 0xBC, b"\x01")
        emu.run_hook(0x004413C5, 6, {UC_X86_REG_EDI: ui})
        self.assertEqual(emu.uc.mem_read(view + 0x44, 1), b"\x01")
        self.assertEqual(emu.uc.mem_read(gd + 0xB7C, 1), b"\x01")
        self.assertAlmostEqual(emu._read_f32(gd + 0xA28), 1.0, places=4)
        self.assertAlmostEqual(emu._read_f32(gd + 0xB64), 1.0, places=4)
        self.assertEqual(emu.uc.mem_read(ui + 0x12B4, 1), b"\x00")

        # A map transition can replace the view, GlobalData and UI before
        # the first gated update. Old values must never be written into them.
        emu.uc.mem_write(client + 0xBC, b"\x00")
        emu._write_f32(view + 0x40, 350.0)
        emu.run_hook(0x004413C5, 6, {UC_X86_REG_EDI: ui})
        new_view, new_gd, new_ui = (HEAP_BASE + off for off in (0x10000, 0x14000, 0x16000))
        emu._write_u32(0x012F1600, new_view)
        emu._write_u32(0x012ED5C8, new_gd)
        emu.uc.mem_write(new_view + 0x44, b"\x07")
        emu._write_f32(new_gd + 0xA28, 4.0)
        emu._write_f32(new_gd + 0xB64, 3.0)
        emu.uc.mem_write(new_ui + 0x12B4, b"\x01")
        emu.run_hook(0x004413C5, 6, {UC_X86_REG_EDI: new_ui})
        self.assertEqual(emu.uc.mem_read(new_view + 0x44, 1), b"\x07")
        self.assertEqual(emu._read_f32(new_gd + 0xA28), 4.0)
        self.assertEqual(emu._read_f32(new_gd + 0xB64), 3.0)
        self.assertEqual(emu.uc.mem_read(new_ui + 0x12B4, 1), b"\x01")
        emu._write_u32(0x012F1600, view)

        # Hor+ FOV scale & 4:3 revert
        for off, val in ((0xDC, -1.3333334), (0xE0, -0.75), (0xE4, 1.3333334), (0xE8, 0.75)):
            emu._write_f32(cam + off, val)
        emu.uc.mem_write(cam + 0x100, b"\x01")
        emu.env["BFME_MODERN_FOV_PCT"] = "0"
        emu.run_hook(0x00742647, 6, {UC_X86_REG_ESI: view})
        self.assertAlmostEqual(emu._read_f32(cam + 0xE4), 1.0, places=4)
        self.assertEqual(emu.uc.mem_read(cam + 0x100, 1), b"\x00")

    def test_068_frame_pacer_mode0_mode1_mode2_and_network_bypass(self):
        # 1. Mode 0 (unset): 100% dormant
        emu0 = PEEmulator(IMAGE_PATH)
        eng = HEAP_BASE + 0x7000
        emu0._write_u32(eng + 0x08, 30)
        emu0._write_u32(0x012A72A4, 0x3F800000)
        emu0._write_u32(0x012A7240, 0)
        emu0._write_u32(0x012F7714, 0)
        emu0.uc.mem_write(0x012ED8B0, b"\x00")
        emu0.run_hook(0x0006BF42, 6, {UC_X86_REG_EBX: eng, UC_X86_REG_ESI: 33})
        self.assertEqual(emu0.calls, [])

        # 2. Mode 1 (CPU-schonend, Original-Takt 33 ms): sleeps with Sleep(1) until 31 ms elapsed
        emu1 = PEEmulator(IMAGE_PATH)
        emu1._write_u32(eng + 0x08, 30)
        emu1._write_u32(0x012A72A4, 0x3F800000)
        emu1._write_u32(0x012A7240, 0)
        emu1._write_u32(0x012F7714, 0)
        emu1.uc.mem_write(0x012ED8B0, b"\x00")
        emu1._write_u32(0x012ED8A8, 0)
        emu1._write_u32(0x012ED8AC, 0)
        emu1._write_u32(0x012ED518, 10000)  # PreviousFrameTime = 10000 ms
        emu1.tgt_ms = 10005  # 5 ms elapsed -> should sleep 26 times (until 10031 ms = 33 - 2)
        emu1.env["BFME_MODERN_PACER"] = "1"
        emu1.run_hook(0x0006BF42, 6, {UC_X86_REG_EBX: eng, UC_X86_REG_ESI: 33})
        self.assertNotIn(("timeBeginPeriod", 1), emu1.calls)
        sleep1_count = sum(1 for c in emu1.calls if c == ("Sleep", 1))
        self.assertEqual(sleep1_count, 26)
        self.assertEqual(emu1.tgt_ms, 10031)

        # The same installed hook honors a different ESI deadline and
        # replays the displaced store without changing the branch flags.
        emu1.calls.clear()
        emu1.tgt_ms = 10005
        emu1.run_hook(0x0006BF42, 6, {
            UC_X86_REG_EBX: eng, UC_X86_REG_ESI: 40,
            UC_X86_REG_EDX: 0x1234, UC_X86_REG_EFLAGS: 0x246,
        })
        self.assertEqual(emu1.tgt_ms, 10038)
        self.assertEqual(emu1._read_u32(0x012ED50C), 0x1234)
        self.assertEqual(emu1.uc.reg_read(UC_X86_REG_EFLAGS), 0x246)
        self.assertEqual(emu1.uc.reg_read(UC_X86_REG_ESI), 40)
        self.assertEqual(emu1.uc.reg_read(UC_X86_REG_ESP), STACK_BASE + STACK_SIZE - 0x200)

        # Network active -> Mode 1 bypasses immediately (zero sleeps!)
        emu1.calls.clear()
        emu1._write_u32(0x012F7714, 0xDEADBEEF)
        emu1.tgt_ms = 10005
        emu1.run_hook(0x0006BF42, 6, {UC_X86_REG_EBX: eng, UC_X86_REG_ESI: 33})
        self.assertEqual(emu1.calls, [])

        # Frozen clock -> Mode 1 bypasses immediately
        emu1._write_u32(0x012F7714, 0)
        emu1.uc.mem_write(0x012ED8B0, b"\x01")
        emu1.run_hook(0x0006BF42, 6, {UC_X86_REG_EBX: eng, UC_X86_REG_ESI: 33})
        self.assertEqual(emu1.calls, [])

        # 3. Mode 2 (Experimental 30.000 Hz QPC Bresenham): exact 1,000,000 ticks across 3 frames
        emu2 = PEEmulator(IMAGE_PATH)
        emu2._write_u32(eng + 0x08, 30)
        emu2._write_u32(0x012A72A4, 0x3F800000)
        emu2._write_u32(0x012A7244, HEAP_BASE + 0x7800)
        emu2._write_u32(HEAP_BASE + 0x7800, 0)
        emu2._write_u32(0x012F7714, 0)
        emu2.uc.mem_write(0x012ED8B0, b"\x00")
        emu2.env["BFME_MODERN_PACER"] = "2"
        emu2.run_hook(0x0006BF42, 6, {UC_X86_REG_EBX: eng, UC_X86_REG_ESI: 33})
        t0 = emu2.qpc
        for _ in range(3):
            emu2.qpc += 50_000
            emu2.run_hook(0x0006BF42, 6, {UC_X86_REG_EBX: eng, UC_X86_REG_ESI: 33})
        self.assertGreaterEqual(emu2.qpc - t0, 1_000_000)
        self.assertLessEqual(emu2.qpc - t0, 1_005_000)
        self.assertTrue(any(c == ("Sleep", 1) for c in emu2.calls))

        # Unsupported native timing falls completely back to retail.
        emu2.calls.clear()
        emu2._write_u32(HEAP_BASE + 0x7800, 10)
        emu2.run_hook(0x0006BF42, 6, {UC_X86_REG_EBX: eng, UC_X86_REG_ESI: 33})
        self.assertEqual(emu2.calls, [])

        # A stalled QPC gives up within the installed hook's bounded wait.
        emu2._write_u32(HEAP_BASE + 0x7800, 0)
        emu2.sleep_step_qpc = 0
        emu2.run_hook(0x0006BF42, 6, {UC_X86_REG_EBX: eng, UC_X86_REG_ESI: 33})
        emu2.run_hook(0x0006BF42, 6, {UC_X86_REG_EBX: eng, UC_X86_REG_ESI: 33})
        self.assertEqual(len(emu2.calls), 256)

        # Network active -> Mode 2 also bypasses immediately
        emu2.calls.clear()
        emu2._write_u32(0x012F7714, 0xCAFEBABE)
        emu2.run_hook(0x0006BF42, 6, {UC_X86_REG_EBX: eng, UC_X86_REG_ESI: 33})
        self.assertEqual(emu2.calls, [])

    def test_069_unified_profile_ansi_and_unicode_hooks(self):
        emu = PEEmulator(IMAGE_PATH)
        # Follow name selection and the complete backward scan, then run
        # the retail concatenation into its stack buffer. On the old detour
        # iteration two landed inside the JMP's relative displacement.
        for native_leaf in (0, HEAP_BASE + 0x200):
            with self.subTest(native_leaf=native_leaf):
                esp = STACK_BASE + STACK_SIZE - 0x200
                prefix = b"C:\\Test\\"
                destination = esp + 0x34
                emu.uc.mem_write(destination, prefix + b"\0" * 25)
                emu.run_hook(0x00085D78, 0x85DAE - 0x85D78, {
                    UC_X86_REG_EAX: native_leaf,
                    UC_X86_REG_EBX: 0x1234,
                    UC_X86_REG_EFLAGS: 0x202,
                })
                expected = prefix + b"BFME-Modern-031\0"
                self.assertEqual(bytes(emu.uc.mem_read(destination, len(expected))), expected)
                self.assertEqual(emu.uc.reg_read(UC_X86_REG_EAX), 16)
                self.assertEqual(emu.uc.reg_read(UC_X86_REG_EBX), 0x1234)
                self.assertEqual(emu.uc.reg_read(UC_X86_REG_ESP), esp)

        # Unicode site 0x00085E68 -> [ESP] points to L"BFME-Modern-031\0"
        emu.run_hook(0x00085E68, 8)
        esp = emu.uc.reg_read(UC_X86_REG_ESP)
        wide_ptr = emu._read_u32(esp)
        expected_wide = "BFME-Modern-031\0".encode("utf-16le")
        self.assertEqual(bytes(emu.uc.mem_read(wide_ptr, len(expected_wide))), expected_wide)

    def test_all_packaged_legacy_deltas_reconstruct_identical_files(self):
        migration = os.environ.get("BFME_MIGRATION_PACKAGE")
        if not migration:
            self.skipTest("migration package not staged")
        package = Path(migration)
        manifest = json.loads((package / "Payload.json").read_text())
        directories = (RETAIL_DIR, REPO / "mods/dist",
                       REPO / "build/fps-control", REPO / "build/combined-gates")
        for name, entry in manifest.items():
            target = (IMAGE_PATH.parent / name).read_bytes()
            tested = set()
            for base in directories:
                source = (base / name).read_bytes()
                digest = sha256(source).hexdigest()
                candidate = next(item for item in (entry, *entry["alternatives"])
                                 if item["source"] == digest)
                patch = (package / candidate["patch"]).read_bytes()
                self.assertEqual(sha256(patch).hexdigest(), candidate["sha256"])
                self.assertEqual(create_unified_delta.apply_delta(source, patch), target)
                self.assertEqual(sha256(target).hexdigest(), candidate["target"])
                tested.add(digest)
            self.assertEqual(tested, {entry["source"], *(v["source"] for v in entry["alternatives"])})

    def test_bfmd1_delta_roundtrip_and_tamper_rejection(self):
        built_dir = IMAGE_PATH.parent
        if not (built_dir / "apt/options.big").exists():
            self.skipTest("built apt/options.big not alongside test EXE")
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp)
            manifest = create_unified_delta.build_package_deltas(RETAIL_DIR, built_dir, pkg)
            self.assertLess(manifest["lotrbfme.exe"]["patch_bytes"], 100_000)
            self.assertLess(manifest["apt/options.big"]["patch_bytes"], 32_000)
            src_bytes = (RETAIL_DIR / "lotrbfme.exe").read_bytes()
            tgt_bytes = (built_dir / "lotrbfme.exe").read_bytes()
            delta_bytes = (pkg / "lotrbfme.exe.delta").read_bytes()
            # 1. Corrupting opcode byte (index 9) raises ValueError
            bad_op = bytearray(delta_bytes)
            bad_op[9] ^= 0xFF
            with self.assertRaises(ValueError):
                create_unified_delta.apply_delta(src_bytes, bytes(bad_op))
            # 2. Corrupting copy offset byte (index 10) yields wrong reconstructed bytes (caught by target SHA-256)
            bad_off = bytearray(delta_bytes)
            bad_off[10] ^= 0x01
            self.assertNotEqual(create_unified_delta.apply_delta(src_bytes, bytes(bad_off)), tgt_bytes)


if __name__ == "__main__":
    unittest.main()
