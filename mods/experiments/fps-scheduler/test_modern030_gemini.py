#!/usr/bin/env python3
"""Unicorn x86 emulation tests for BFME Modern 0.30-Gemini compiled payloads.

Executes the actual MSVC 7.1 machine code injected into lotrbfme.exe (.bfmemod)
for:
  - 065-modern-gfx (16x multi-stage AF, water filter, bloom res, shadow buffers)
  - 066-modern-display (borderless fullscreen windowing, hardware VSync)
  - 067-player-camera (12-gate fail-closed safety, extended zoom/clip, scroll,
    live camera controls, clean cutscene restore, Hor+ FOV scaling)
  - 068-frame-pacer (exact 30.000 Hz QPC Bresenham pacer, Sleep(1) yield,
    stall re-anchoring, retail fallback when unset)
"""
import os
import struct
import unittest
from pathlib import Path

import pefile
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32, Uc
from unicorn.x86_const import (
    UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_EBX, UC_X86_REG_ECX,
    UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_EFLAGS, UC_X86_REG_EIP,
    UC_X86_REG_ESI, UC_X86_REG_ESP,
)

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_IMAGE = ROOT / "build/modern030-gemini/lotrbfme.exe"

STUB_BASE = 0x05000000
HEAP_BASE = 0x06000000
STACK_BASE = 0x07000000
STACK_SIZE = 0x00020000


def _read_cstr(mu, addr):
    if not addr:
        return ""
    out = bytearray()
    while len(out) < 256:
        b = mu.mem_read(addr + len(out), 1)[0]
        if b == 0:
            break
        out.append(b)
    return out.decode("ascii", errors="replace")


class Modern030Harness:
    """Loads the compiled .bfmemod PE image into Unicorn with mocked IAT/COM."""

    def __init__(self, image_path):
        self.pe = pefile.PE(str(image_path), fast_load=False)
        self.base = self.pe.OPTIONAL_HEADER.ImageBase
        self.cave = next(s for s in self.pe.sections if s.Name.rstrip(b"\0") == b".bfmemod")
        self.mu = Uc(UC_ARCH_X86, UC_MODE_32)

        # Map all PE sections needed (.text, .rdata, .data, .bfmemod) cleanly.
        end_rva = max(s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData)
                      for s in self.pe.sections)
        map_size = (end_rva + 0xFFFF) & ~0xFFFF
        self.mu.mem_map(self.base, map_size)
        self.mu.mem_write(self.base, self.pe.get_memory_mapped_image()[:map_size])

        self.mu.mem_map(STUB_BASE, 0x10000)
        self.mu.mem_map(HEAP_BASE, 0x40000)
        self.mu.mem_map(STACK_BASE, STACK_SIZE)

        self.env = {}
        self.env_str_cursor = HEAP_BASE + 0x30000
        self.stub_handlers = {}
        self.stub_cursor = STUB_BASE + 0x100
        self.calls = []

        # Default IAT stubs used by 065-068.
        self.iat_getenv = self._install_iat(0x013593FC, self._on_getenv)
        self.iat_loadlib = self._install_iat(0x01358E78, self._on_loadlib)
        self.iat_getproc = self._install_iat(0x01358DD8, self._on_getproc)
        self.iat_getwinlong = self._install_iat(0x01359018, self._on_getwinlong)
        self.iat_setwinpos = self._install_iat(0x01359084, self._on_setwinpos)
        self.iat_getsysmet = self._install_iat(0x01359014, self._on_getsysmet)
        self.iat_getasynckey = self._install_iat(0x01358FE8, self._on_getasynckey)
        self.iat_isiconic = self._install_iat(0x01359020, self._on_isiconic)
        self.iat_qpc = self._install_iat(0x01358EB4, self._on_qpc)
        self.iat_qpf = self._install_iat(0x01358EB8, self._on_qpf)
        self.iat_sleep = self._install_iat(0x01358F30, self._on_sleep)
        self.iat_tbp = self._install_iat(0x0135953C, self._on_tbp)

        # Dynamic proc stubs resolved via GetProcAddress.
        self.stub_setwinlong = self.add_stub(self._on_setwinlong)
        self.stub_getfg = self.add_stub(self._on_getfg)

        # Mocked state.
        self.win_styles = {-16: 0x14CA0000, -20: 0x00000100}
        self.sys_metrics = {0: 1920, 1: 1080}
        self.keys_down = set()
        self.iconic = 0
        self.fg_hwnd = 0x11223344
        self.qpf_val = 10_000_000
        self.qpc_val = 100_000_000
        self.qpc_step_sleep1 = 10_000   # 1.0 ms per Sleep(1)
        self.qpc_step_sleep0 = 1_000    # 0.1 ms per Sleep(0)

        self.mu.hook_add(UC_HOOK_CODE, self._dispatch_stub, STUB_BASE, STUB_BASE + 0xFFFF)

    def add_stub(self, handler):
        addr = self.stub_cursor
        self.stub_cursor += 16
        # Write NOP; we intercept in UC_HOOK_CODE and perform ret/ret N ourselves.
        self.mu.mem_write(addr, b"\x90\xC3")
        self.stub_handlers[addr] = handler
        return addr

    def _install_iat(self, iat_va, handler):
        stub = self.add_stub(handler)
        self.mu.mem_write(iat_va, struct.pack("<I", stub))
        return stub

    def _dispatch_stub(self, mu, addr, size, user_data):
        fn = self.stub_handlers.get(addr)
        if fn is not None:
            fn(mu)

    def _ret(self, mu, eax=0, stdcall_bytes=0):
        esp = mu.reg_read(UC_X86_REG_ESP)
        ret_addr = struct.unpack("<I", mu.mem_read(esp, 4))[0]
        mu.reg_write(UC_X86_REG_EAX, eax & 0xFFFFFFFF)
        mu.reg_write(UC_X86_REG_ESP, esp + 4 + stdcall_bytes)
        mu.reg_write(UC_X86_REG_EIP, ret_addr)

    def _args(self, mu, n):
        esp = mu.reg_read(UC_X86_REG_ESP)
        return struct.unpack(f"<{n}I", mu.mem_read(esp + 4, 4 * n))

    def _on_getenv(self, mu):
        (name_ptr,) = self._args(mu, 1)
        name = _read_cstr(mu, name_ptr)
        val = self.env.get(name)
        if val is None:
            self._ret(mu, 0, 0)
            return
        raw = val.encode("ascii") + b"\x00"
        ptr = self.env_str_cursor
        self.env_str_cursor += (len(raw) + 15) & ~15
        mu.mem_write(ptr, raw)
        self._ret(mu, ptr, 0)

    def _on_loadlib(self, mu):
        (name_ptr,) = self._args(mu, 1)
        name = _read_cstr(mu, name_ptr)
        self.calls.append(("LoadLibraryA", name))
        self._ret(mu, 0x77000000 if name.lower() == "user32.dll" else 0, 4)

    def _on_getproc(self, mu):
        (mod, name_ptr) = self._args(mu, 2)
        name = _read_cstr(mu, name_ptr)
        self.calls.append(("GetProcAddress", name))
        if name == "SetWindowLongA":
            self._ret(mu, self.stub_setwinlong, 8)
        elif name == "GetForegroundWindow":
            self._ret(mu, self.stub_getfg, 8)
        else:
            self._ret(mu, 0, 8)

    def _on_getwinlong(self, mu):
        (hwnd, idx) = self._args(mu, 2)
        sidx = struct.unpack("<i", struct.pack("<I", idx))[0]
        self._ret(mu, self.win_styles.get(sidx, 0), 8)

    def _on_setwinlong(self, mu):
        (hwnd, idx, val) = self._args(mu, 3)
        sidx = struct.unpack("<i", struct.pack("<I", idx))[0]
        old = self.win_styles.get(sidx, 0)
        self.win_styles[sidx] = val
        self.calls.append(("SetWindowLongA", hwnd, sidx, val))
        self._ret(mu, old, 12)

    def _on_setwinpos(self, mu):
        args = self._args(mu, 7)
        self.calls.append(("SetWindowPos",) + args)
        self._ret(mu, 1, 28)

    def _on_getsysmet(self, mu):
        (idx,) = self._args(mu, 1)
        self._ret(mu, self.sys_metrics.get(idx, 0), 4)

    def _on_getasynckey(self, mu):
        (vk,) = self._args(mu, 1)
        self._ret(mu, 0x8000 if vk in self.keys_down else 0, 4)

    def _on_isiconic(self, mu):
        (hwnd,) = self._args(mu, 1)
        self._ret(mu, self.iconic, 4)

    def _on_getfg(self, mu):
        self._ret(mu, self.fg_hwnd, 0)

    def _on_qpf(self, mu):
        (ptr,) = self._args(mu, 1)
        mu.mem_write(ptr, struct.pack("<Q", self.qpf_val))
        self._ret(mu, 1, 4)

    def _on_qpc(self, mu):
        (ptr,) = self._args(mu, 1)
        mu.mem_write(ptr, struct.pack("<Q", self.qpc_val))
        self._ret(mu, 1, 4)

    def _on_sleep(self, mu):
        (ms,) = self._args(mu, 1)
        self.calls.append(("Sleep", ms))
        self.qpc_val += self.qpc_step_sleep1 if ms >= 1 else self.qpc_step_sleep0
        self._ret(mu, 0, 4)

    def _on_tbp(self, mu):
        (ms,) = self._args(mu, 1)
        self.calls.append(("timeBeginPeriod", ms))
        self._ret(mu, 0, 4)

    def detour_target(self, site_rva):
        jmp = self.pe.get_data(site_rva, 5)
        assert jmp[0] == 0xE9, f"Expected JMP at 0x{site_rva:08X}, got {jmp.hex()}"
        rel = struct.unpack("<i", jmp[1:])[0]
        target = site_rva + 5 + rel
        assert self.cave.VirtualAddress <= target < self.cave.VirtualAddress + self.cave.Misc_VirtualSize
        return self.base + target

    def run_detour(self, site_rva, resume_rva, regs=None):
        """Execute from site_rva (entering the cave shim) until resume_rva."""
        esp = STACK_BASE + STACK_SIZE - 0x1000
        self.mu.reg_write(UC_X86_REG_ESP, esp)
        self.mu.reg_write(UC_X86_REG_EBP, esp + 0x100)
        self.mu.reg_write(UC_X86_REG_EAX, 0x11111111)
        self.mu.reg_write(UC_X86_REG_EBX, 0x22222222)
        self.mu.reg_write(UC_X86_REG_ECX, 0x33333333)
        self.mu.reg_write(UC_X86_REG_EDX, 0x44444444)
        self.mu.reg_write(UC_X86_REG_ESI, 0x55555555)
        self.mu.reg_write(UC_X86_REG_EDI, 0x66666666)
        self.mu.reg_write(UC_X86_REG_EFLAGS, 0x202)
        if regs:
            for reg, val in regs.items():
                self.mu.reg_write(reg, val)
        before_esp = self.mu.reg_read(UC_X86_REG_ESP)
        before_ebp = self.mu.reg_read(UC_X86_REG_EBP)
        before_flags = self.mu.reg_read(UC_X86_REG_EFLAGS)
        self.mu.emu_start(self.base + site_rva, self.base + resume_rva, count=200000)
        assert self.mu.reg_read(UC_X86_REG_EIP) == self.base + resume_rva
        assert self.mu.reg_read(UC_X86_REG_EBP) == before_ebp
        assert self.mu.reg_read(UC_X86_REG_EFLAGS) == before_flags
        return before_esp


class TestModern030Gemini(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        img = Path(os.environ.get("BFME_MODERN030_IMAGE", str(DEFAULT_IMAGE)))
        if not img.exists():
            raise unittest.SkipTest(f"compiled image missing: {img}")
        cls.image_path = img

    def test_065_modern_gfx_af_water_bloom_and_shadows(self):
        h = Modern030Harness(self.image_path)

        # Mock IDirect3DDevice9 vtable with SetSamplerState at slot 69 (+0x114).
        dev_va = HEAP_BASE + 0x100
        vt_va = HEAP_BASE + 0x200
        sampler_calls = []

        def on_set_sampler(mu):
            dev, stage, stype, sval = h._args(mu, 4)
            sampler_calls.append((stage, stype, sval))
            h._ret(mu, 0, 16)

        stub_sampler = h.add_stub(on_set_sampler)
        h.mu.mem_write(dev_va, struct.pack("<I", vt_va))
        h.mu.mem_write(vt_va + 69 * 4, struct.pack("<I", stub_sampler))
        h.mu.mem_write(0x01340534, struct.pack("<I", dev_va))

        # Mock DX8Caps at HEAP_BASE + 0x1000.
        caps_va = HEAP_BASE + 0x1000
        h.mu.mem_write(0x01340578, struct.pack("<I", caps_va))
        filter_caps = 0x04000000 | 0x02000000 | 0x00020000 | 0x00000400 | 0x00000200
        h.mu.mem_write(caps_va + 0x48, struct.pack("<I", filter_caps))
        h.mu.mem_write(caps_va + 0x60, struct.pack("<II", 512, 512))  # MaxTextureW/H=512
        h.mu.mem_write(caps_va + 0x74, struct.pack("<I", 8))          # MaxAnisotropy=8

        # 1. With env vars unset: zero changes to tables, bloom, or shadows.
        h.mu.mem_write(0x01346BB0 + 3 * 20 + 8, struct.pack("<I", 2))
        h.mu.mem_write(0x012B5004, struct.pack("<I", 256))
        h.mu.mem_write(0x012B5028, struct.pack("<I", 256))
        h.mu.mem_write(0x012BBEC0, struct.pack("<II", 4096, 8192))

        h.run_detour(0x00920EA6, 0x00920EAC, {UC_X86_REG_EDI: 3})
        h.run_detour(0x007A3B28, 0x007A3B2E, {UC_X86_REG_ESI: dev_va, UC_X86_REG_EBX: HEAP_BASE + 0x2000})
        h.run_detour(0x007D6BF0, 0x007D6BF6, {UC_X86_REG_ECX: HEAP_BASE + 0x3000})
        h.run_detour(0x007B983D, 0x007B9843)

        self.assertEqual(sampler_calls, [])
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x01346BB0 + 3 * 20 + 8, 4))[0], 2)
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x012B5028, 4))[0], 256)
        self.assertEqual(struct.unpack("<II", h.mu.mem_read(0x012BBEC0, 8)), (4096, 8192))

        # 2. With modern graphics enabled: AF=16 (clamped to MaxAnisotropy=8),
        #    Bloom=1024 (clamped to MaxTexture=512), ShadowBuf=1.
        h.env["BFME_MODERN_AF"] = "16"
        h.env["BFME_MODERN_BLOOM_RES"] = "1024"
        h.env["BFME_MODERN_SHADOW_BUF"] = "1"

        h.run_detour(0x00920EA6, 0x00920EAC, {UC_X86_REG_EDI: 3})
        # Stage 3 upgraded from retail linear (2) to ANISOTROPIC (3) & mip LINEAR (2).
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x01346BB0 + 3 * 20 + 8, 4))[0], 3)
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x01346C50 + 3 * 20 + 16, 4))[0], 3)
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x01346CF0 + 3 * 20 + 16, 4))[0], 2)
        self.assertIn((3, 10, 8), sampler_calls)

        # Water filter hook upgrades stage 0 MIP=LINEAR(2), MIN=ANISO(3), MAG=ANISO(3), MAXANISO=8.
        sampler_calls.clear()
        h.run_detour(0x007A3B28, 0x007A3B2E, {UC_X86_REG_ESI: dev_va, UC_X86_REG_EBX: HEAP_BASE + 0x2000})
        self.assertEqual(sampler_calls, [(0, 7, 2), (0, 6, 3), (0, 5, 3), (0, 10, 8)])

        # Bloom clamps 1024 -> 512 when GPU MaxTexture is 512, and grants 1024 when GPU >= 1024.
        h.run_detour(0x007D6BF0, 0x007D6BF6, {UC_X86_REG_ECX: HEAP_BASE + 0x3000})
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x012B5004, 4))[0], 512)
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x012B5028, 4))[0], 512)

        h.mu.mem_write(caps_va + 0x60, struct.pack("<II", 4096, 4096))
        h.run_detour(0x007DBA15, 0x007DBA1B, {UC_X86_REG_ECX: HEAP_BASE + 0x3000})
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x012B5004, 4))[0], 1024)
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x012B5028, 4))[0], 1024)

        # Volumetric shadow buffers expanded to 16384 / 32768.
        h.run_detour(0x007B983D, 0x007B9843)
        self.assertEqual(struct.unpack("<II", h.mu.mem_read(0x012BBEC0, 8)), (16384, 32768))

    def test_066_modern_display_borderless_and_vsync(self):
        h = Modern030Harness(self.image_path)
        hwnd = 0x11223344
        h.mu.mem_write(0x01340508, struct.pack("<I", hwnd))
        h.mu.mem_write(0x0134050D, b"\x01")  # IsWindowed = true
        h.mu.mem_write(0x012D6DB4, struct.pack("<II", 1920, 1080))
        h.mu.mem_write(0x013400F8, struct.pack("<I", 0))  # PresentationInterval = DEFAULT

        # Default (unset): no style changes, PresentationInterval untouched.
        h.run_detour(0x0090B160, 0x0090B166)
        h.run_detour(0x0090AF6E, 0x0090AF74)
        self.assertEqual(h.calls, [])
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x013400F8, 4))[0], 0)

        # Enable Borderless + VSync On.
        h.env["BFME_MODERN_BORDERLESS"] = "1"
        h.env["BFME_MODERN_VSYNC"] = "on"
        h.run_detour(0x0090B160, 0x0090B166)
        # Caption/borders stripped, WS_POPUP|WS_VISIBLE set.
        self.assertEqual(h.win_styles[-16] & 0x00CF0000, 0)
        self.assertEqual(h.win_styles[-16] & 0x90000000, 0x90000000)
        pos_calls = [c for c in h.calls if c[0] == "SetWindowPos"]
        self.assertTrue(any(c[1] == hwnd and c[3] == 0 and c[4] == 0 and c[5] == 1920 and c[6] == 1080
                            for c in pos_calls))

        h.run_detour(0x0090AF6E, 0x0090AF74)
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x013400F8, 4))[0], 1)

        # Switch VSync Off and verify Reset_Device hook (0x00908464).
        h.env["BFME_MODERN_VSYNC"] = "off"
        h.run_detour(0x00908464, 0x00908469)
        self.assertEqual(struct.unpack("<I", h.mu.mem_read(0x013400F8, 4))[0], 0x80000000)

    def test_067_player_camera_12_gates_and_fov(self):
        h = Modern030Harness(self.image_path)

        # Allocate mock singletons.
        gl = HEAP_BASE + 0x1000
        ui = HEAP_BASE + 0x2000
        view = HEAP_BASE + 0x4000
        gd = HEAP_BASE + 0x8000
        client = HEAP_BASE + 0xA000
        wm = HEAP_BASE + 0xB000
        disp = HEAP_BASE + 0xC000
        cam = HEAP_BASE + 0xD000

        h.mu.mem_write(0x012ED238, struct.pack("<I", 0x11223344))  # ApplicationHWnd
        h.mu.mem_write(0x012F0898, struct.pack("<I", gl))
        h.mu.mem_write(0x012F148C, struct.pack("<I", ui))
        h.mu.mem_write(0x012F1600, struct.pack("<I", view))
        h.mu.mem_write(0x012ED5C8, struct.pack("<I", gd))
        h.mu.mem_write(0x012F1464, struct.pack("<I", client))
        h.mu.mem_write(0x012F1B40, struct.pack("<I", wm))
        h.mu.mem_write(0x012F1270, struct.pack("<I", disp))

        # Mock W3DView limiter vtable at view+0x24B8 (min=100.0, max=600.0) & setHeight.
        lim_vt = HEAP_BASE + 0xE000
        view_vt = HEAP_BASE + 0xE100
        disp_vt = HEAP_BASE + 0xE400
        set_heights = []

        # Create real 32-bit x86 float-returning thunks for getMinimum (100.0f) and getMaximum (600.0f).
        f_min_va = HEAP_BASE + 0xE600
        f_max_va = HEAP_BASE + 0xE604
        h.mu.mem_write(f_min_va, struct.pack("<f", 100.0))
        h.mu.mem_write(f_max_va, struct.pack("<f", 600.0))
        # fld dword ptr [imm32]; ret
        thunk_min = HEAP_BASE + 0xE620
        thunk_max = HEAP_BASE + 0xE640
        h.mu.mem_write(thunk_min, b"\xD9\x05" + struct.pack("<I", f_min_va) + b"\xC3")
        h.mu.mem_write(thunk_max, b"\xD9\x05" + struct.pack("<I", f_max_va) + b"\xC3")
        h.mu.mem_write(lim_vt, struct.pack("<II", thunk_min, thunk_max))
        h.mu.mem_write(view + 0x24B8, struct.pack("<I", lim_vt))

        def on_set_height(mu):
            (bits,) = h._args(mu, 1)
            val = struct.unpack("<f", struct.pack("<I", bits))[0]
            set_heights.append(val)
            h.mu.mem_write(view + 0x40, struct.pack("<f", val))
            h._ret(mu, 0, 4)

        stub_set_h = h.add_stub(on_set_height)
        h.mu.mem_write(view_vt + 0x12C, struct.pack("<I", stub_set_h))
        h.mu.mem_write(view, struct.pack("<I", view_vt))
        h.mu.mem_write(view + 0x104, struct.pack("<I", cam))

        # Mock Display getWidth (1920) / getHeight (1080).
        stub_w = h.add_stub(lambda mu: h._ret(mu, 1920, 0))
        stub_h = h.add_stub(lambda mu: h._ret(mu, 1080, 0))
        h.mu.mem_write(disp_vt + 0x2C, struct.pack("<II", stub_w, stub_h))
        h.mu.mem_write(disp, struct.pack("<I", disp_vt))

        # Initialize clean single-player state (all 12 gates CLEAR).
        h.mu.mem_write(gl + 0x10C, struct.pack("<i", 0))      # Campaign
        h.mu.mem_write(ui + 0x0D, b"\x01\x01")                # engine + script input enabled
        h.mu.mem_write(client + 0xBC, b"\x00")                # not letterboxed
        h.mu.mem_write(wm + 0x1C, struct.pack("<II", 0, 0))   # no focus, no modal
        h.mu.mem_write(gd + 0xA28, struct.pack("<f", 1.0))    # retail clip depth 1.0
        h.mu.mem_write(gd + 0xA74, b"\x00")                   # camera not disabled
        h.mu.mem_write(gd + 0xB64, struct.pack("<fff", 1.0, 1.0, 1.0))
        h.mu.mem_write(gd + 0xB7C, b"\x01")                   # enforceMaxCameraHeight = 1
        h.mu.mem_write(view + 0x40, struct.pack("<f", 950.0)) # above 1.5x ceiling (900.0)
        h.mu.mem_write(view + 0x44, b"\x01")                  # zoomLimited = 1

        h.env["BFME_MODERN_ZOOM_SCALE"] = "150"
        h.env["BFME_MODERN_CLIP_MULT"] = "200"
        h.env["BFME_MODERN_SCROLL_MULT"] = "125"
        h.env["BFME_MODERN_FREECAM"] = "1"
        h.keys_down = {0xDB}  # '[' rotate left

        # Active gameplay: zoom uncaps, clamps 950 -> 900, clip -> 2.0, scroll -> 1.25, rotate flag set!
        h.run_detour(0x004413C5, 0x004413CB, {UC_X86_REG_EDI: ui})
        self.assertEqual(h.mu.mem_read(view + 0x44, 1)[0], 0)
        self.assertEqual(h.mu.mem_read(gd + 0xB7C, 1)[0], 0)
        self.assertAlmostEqual(struct.unpack("<f", h.mu.mem_read(gd + 0xA28, 4))[0], 2.0, places=4)
        self.assertAlmostEqual(struct.unpack("<f", h.mu.mem_read(gd + 0xB64, 4))[0], 1.25, places=4)
        self.assertEqual(set_heights, [900.0])
        self.assertEqual(h.mu.mem_read(ui + 0x12B4, 1)[0], 1)

        # Cutscene / letterbox starts: EVERY latched value MUST restore immediately!
        h.mu.mem_write(client + 0xBC, b"\x01")
        h.run_detour(0x004413C5, 0x004413CB, {UC_X86_REG_EDI: ui})
        self.assertEqual(h.mu.mem_read(view + 0x44, 1)[0], 1)
        self.assertEqual(h.mu.mem_read(gd + 0xB7C, 1)[0], 1)
        self.assertAlmostEqual(struct.unpack("<f", h.mu.mem_read(gd + 0xA28, 4))[0], 1.0, places=4)
        self.assertAlmostEqual(struct.unpack("<f", h.mu.mem_read(gd + 0xB64, 4))[0], 1.0, places=4)
        self.assertEqual(h.mu.mem_read(ui + 0x12B4, 1)[0], 0)

        # Modal window blocks even when letterbox clears.
        h.mu.mem_write(client + 0xBC, b"\x00")
        h.mu.mem_write(wm + 0x20, struct.pack("<I", 0xCAFEBABE))
        h.run_detour(0x004413C5, 0x004413CB, {UC_X86_REG_EDI: ui})
        self.assertEqual(h.mu.mem_read(view + 0x44, 1)[0], 1)
        self.assertEqual(h.mu.mem_read(ui + 0x12B4, 1)[0], 0)

        # Multiplayer LAN (mode 1) and Replay (mode 3) must remain completely untouched!
        h.mu.mem_write(wm + 0x20, struct.pack("<I", 0))
        for blocked_mode in (1, 3, 4, 5):
            h.mu.mem_write(gl + 0x10C, struct.pack("<i", blocked_mode))
            h.run_detour(0x004413C5, 0x004413CB, {UC_X86_REG_EDI: ui})
            self.assertEqual(h.mu.mem_read(view + 0x44, 1)[0], 1, f"mode {blocked_mode} leaked")
            self.assertEqual(h.mu.mem_read(ui + 0x12B4, 1)[0], 0, f"mode {blocked_mode} key leaked")

        # Test Hor+ FOV Scale hook (0x00742647): 110% scales view plane & invalidates frustum.
        h.mu.mem_write(cam + 0xDC, struct.pack("<ffff", -1.0, -0.75, 1.0, 0.75))
        h.mu.mem_write(cam + 0x100, b"\x01")
        h.env["BFME_MODERN_FOV_PCT"] = "110"
        h.run_detour(0x00742647, 0x0074264D, {UC_X86_REG_ESI: view})
        planes = struct.unpack("<ffff", h.mu.mem_read(cam + 0xDC, 16))
        self.assertAlmostEqual(planes[0], -1.10, places=4)
        self.assertAlmostEqual(planes[2], 1.10, places=4)
        self.assertEqual(h.mu.mem_read(cam + 0x100, 1)[0], 0)

        # FOV_PCT=0 reverts 16:9 Hor+ (4/3 scale) back to exact 4:3 framing.
        h.mu.mem_write(cam + 0xDC, struct.pack("<ffff", -1.3333334, -1.0, 1.3333334, 1.0))
        h.env["BFME_MODERN_FOV_PCT"] = "0"
        h.run_detour(0x00742647, 0x0074264D, {UC_X86_REG_ESI: view})
        planes = struct.unpack("<ffff", h.mu.mem_read(cam + 0xDC, 16))
        self.assertAlmostEqual(planes[0], -1.0, places=4)
        self.assertAlmostEqual(planes[1], -0.75, places=4)

    def test_068_frame_pacer_exact_30hz_and_sleep_yield(self):
        h = Modern030Harness(self.image_path)
        engine = HEAP_BASE + 0x5000
        adj_va = HEAP_BASE + 0x5100
        h.mu.mem_write(engine + 0x08, struct.pack("<i", 30))            # m_maxFPS = 30
        h.mu.mem_write(adj_va, struct.pack("<i", 0))                    # LogicFrameAdjustment = 0
        h.mu.mem_write(0x012A7244, struct.pack("<I", adj_va))
        h.mu.mem_write(0x012A72A4, struct.pack("<f", 1.0))              # LogicTimeScale = 1.0f

        # First: when unset, does nothing (zero Sleep, zero timeBeginPeriod).
        h.run_detour(0x0006BF42, 0x0006BF48, {UC_X86_REG_EBX: engine, UC_X86_REG_ESI: 33})
        self.assertEqual(h.calls, [])

        # Fresh harness with BFME_MODERN_PACER=1.
        h2 = Modern030Harness(self.image_path)
        h2.mu.mem_write(engine + 0x08, struct.pack("<i", 30))
        h2.mu.mem_write(adj_va, struct.pack("<i", 0))
        h2.mu.mem_write(0x012A7244, struct.pack("<I", adj_va))
        h2.mu.mem_write(0x012A72A4, struct.pack("<f", 1.0))
        h2.env["BFME_MODERN_PACER"] = "1"
        h2.qpf_val = 10_000_000
        h2.qpc_val = 50_000_000

        # Frame 0 anchors deadline.
        h2.run_detour(0x0006BF42, 0x0006BF48, {UC_X86_REG_EBX: engine, UC_X86_REG_ESI: 33})
        self.assertEqual([c for c in h2.calls if c[0] == "timeBeginPeriod"], [("timeBeginPeriod", 1)])

        # Run 3 frames with 5 ms work time each; verify Sleep(1) bulk yield AND
        # exact 100.000 ms (1,000,000 ticks @ 10 MHz) total across 3 frames!
        start_qpc = h2.qpc_val
        for _ in range(3):
            h2.qpc_val += 50_000  # 5 ms simulated game work
            h2.run_detour(0x0006BF42, 0x0006BF48, {UC_X86_REG_EBX: engine, UC_X86_REG_ESI: 33})

        elapsed_3_frames = h2.qpc_val - start_qpc
        # Within 1 Sleep(0) step (0.1 ms = 1000 ticks) of exact 100.000 ms (1,000,000 ticks)!
        self.assertGreaterEqual(elapsed_3_frames, 1_000_000)
        self.assertLessEqual(elapsed_3_frames, 1_001_000)

        sleep1_calls = [c for c in h2.calls if c == ("Sleep", 1)]
        sleep0_calls = [c for c in h2.calls if c == ("Sleep", 0)]
        self.assertGreater(len(sleep1_calls), 60, "Expected bulk wait via Sleep(1)")
        self.assertLess(len(sleep0_calls), 100, "Expected minimal Sleep(0) finish")
        # timeBeginPeriod(1) called strictly ONCE across all frames.
        self.assertEqual(len([c for c in h2.calls if c[0] == "timeBeginPeriod"]), 1)

        # Simulate a 200 ms loading stall -> must re-anchor and NOT sleep/burst!
        h2.calls.clear()
        h2.qpc_val += 2_000_000
        h2.run_detour(0x0006BF42, 0x0006BF48, {UC_X86_REG_EBX: engine, UC_X86_REG_ESI: 33})
        self.assertEqual([c for c in h2.calls if c[0] == "Sleep"], [])


if __name__ == "__main__":
    unittest.main()
