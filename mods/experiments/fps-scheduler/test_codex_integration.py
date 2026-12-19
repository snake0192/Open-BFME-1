"""Execute the installed Codex integration graphics and display detours."""

import os
import struct
import sys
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

IMAGE_PATH = Path(
    os.environ.get("BFME_CODEX_INTEGRATION_IMAGE", str(REPO / "build/codex-native/Kombiniert/lotrbfme.exe"))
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
class TestCodexIntegration(unittest.TestCase):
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

    def test_065_modern_gfx_af_terrain_reset(self):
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



    def test_variant_and_patch_spans(self):
        gfx = {0x920ea6: 6, 0x6d47bb: 6, 0x90863f: 6}
        display = {0x5f42b: 6, 0x90b160: 6, 0x90af6e: 6, 0x908464: 5}
        with pefile.PE(str(RETAIL_DIR / "lotrbfme.exe")) as retail:
            for variant, active in (("Standard", {}), ("Grafik", gfx),
                                    ("Anzeige", display), ("Kombiniert", gfx | display)):
                with self.subTest(variant=variant):
                    with pefile.PE(str(IMAGE_PATH.parent.parent / variant / "lotrbfme.exe")) as game:
                        cave = next(s for s in game.sections if s.Name.rstrip(b"\0") == b".bfmemod")
                        for site, size in (gfx | display).items():
                            patched = game.get_data(site, size)
                            if site not in active:
                                self.assertEqual(patched, retail.get_data(site, size))
                            else:
                                self.assertEqual(patched[0], 0xe9)
                                target = site + 5 + struct.unpack("<i", patched[1:5])[0]
                                self.assertTrue(cave.VirtualAddress <= target < cave.VirtualAddress + cave.Misc_VirtualSize)
                                self.assertEqual(game.get_data(target, 3), bytes.fromhex("609cfc"))
                        # Profile scan and limiter inputs remain native.
                        self.assertEqual(game.get_data(0x85d86, 9), retail.get_data(0x85d86, 9))
                        self.assertEqual(game.get_data(0x6bef7, 0x6bf4a - 0x6bef7),
                                         retail.get_data(0x6bef7, 0x6bf4a - 0x6bef7))
