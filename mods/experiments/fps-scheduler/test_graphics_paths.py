"""Offline BFME 1.03 checks. Never load the game or change a PE on disk."""
import hashlib
from pathlib import Path
import struct
import unittest

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP)

from inspect_render_calls import BASE, EXPECTED

DATA = 0x3000000
END = DATA + 0xff0


class RetailGraphics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (Path(__file__).resolve().parents[3] / BASE).read_bytes()
        if hashlib.sha256(raw).hexdigest() != EXPECTED:
            raise ValueError("unrecognized baseline")
        cls.pe = pefile.PE(data=raw, fast_load=True)
        cls.addClassCleanup(cls.pe.close)

    def test_completion_ping(self):
        # Local dozer completion pushes duration, numeric type, position.
        self.assertEqual(self.pe.get_data(0x2b9706, 11),
                         bytes.fromhex("6800008040 6a01 83c738 57"))
        for site, thunk, target in [(0x2b9711, 0x8b8e, 0x108140),
                                    (0x10822d, 0x280d8, 0x107d60),
                                    (0x6c3314, 0x172a6, 0x6c1c70)]:
            self.assertEqual(self.pe.get_data(site, 5),
                             b"\xe8" + struct.pack("<i", thunk-site-5))
            self.assertEqual(self.pe.get_data(thunk, 5),
                             b"\xe9" + struct.pack("<i", target-thunk-5))
        self.assertEqual(self.pe.get_data(0x6c3304, 5), bytes.fromhex("83f8017545"))
        self.assertEqual(self.pe.get_data(0x6c1c76, 5), bytes.fromhex("6810d81101"))
        self.assertEqual(self.pe.get_data(0xd1d810, 12), b"PingGeneric\0")
        self.assertEqual(struct.unpack("<9I", self.pe.get_data(0xeabc38+36, 36)),
                         (1, 128, 128, 255, 255, 128, 255, 255, 255))

    def run_body(self, rva, size, args, data, eax=0, ecx=DATA, edx=0):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(rva & ~4095, 4096)
        u.mem_write(rva, self.pe.get_data(rva, size))
        u.mem_map(DATA, 4096)
        for offset, blob in data.items():
            u.mem_write(DATA+offset, blob)
        sp = DATA + 0xe00
        u.mem_write(sp, struct.pack("<I"+"i"*len(args), END, *args))
        for reg, value in [(UC_X86_REG_EAX, eax), (UC_X86_REG_ECX, ecx),
                           (UC_X86_REG_EDX, edx), (UC_X86_REG_ESP, sp)]:
            u.reg_write(reg, value)
        u.emu_start(rva, END, count=100)
        self.assertEqual(u.reg_read(UC_X86_REG_EIP), END)
        self.assertEqual(u.reg_read(UC_X86_REG_ESP), sp+4+4*len(args))
        return u

    def test_radar_event_pixels(self):
        for width, height in [(128,128), (256,144), (144,256), (301,217)]:
            for x, y in [(0,0), (127,127), (43,73), (0,127), (127,0)]:
                u = self.run_body(0x6c0ed0, 78, [DATA, DATA+8, 35, 91, width, height],
                                  {0: struct.pack("<ii", x, y)})
                self.assertEqual(struct.unpack("<ii", u.mem_read(DATA+8, 8)),
                                 (35+x*width//128, 91+(127-y)*height//128))

    def test_nested_window_hit_edges(self):
        # Inclusive native hit boundaries. Parent offset must be applied once.
        data = {0xc: struct.pack("<4i", 120, 45, 10, 15),
                0x200: struct.pack("<I", DATA+0x300),
                0x314: struct.pack("<2i", 400, 200)}
        for point in [(410,215), (530,260), (409,215), (410,214), (531,260), (530,261)]:
            u = self.run_body(0x4795f0, 84, point, data)
            x, y = point
            self.assertEqual(u.reg_read(UC_X86_REG_EAX) & 255,
                             410 <= x <= 530 and 215 <= y <= 260)

    def test_apt_point_under_synthetic_layouts(self):
        # Use a synthetic 4:3 canvas. No claim about any particular movie size.
        for w, h in [(1024,768), (1920,1080), (2560,1080), (1280,1024)]:
            scale = min(w/1024, h/768)
            left, top = (w-1024*scale)/2, (h-768*scale)/2
            for x, y in [(0,0), (512,384), (1024,768), (125,703)]:
                data = {0: struct.pack("<2f", x, y),
                        8: struct.pack("<6f", scale,0,0,scale,left,top)}
                u = self.run_body(0x7831b0, 37, [], data, eax=DATA+8, edx=DATA+32)
                px, py = struct.unpack("<2f", u.mem_read(DATA+32, 8))
                self.assertAlmostEqual((px-left)/scale, x)
                self.assertAlmostEqual((py-top)/scale, y)
                if (w,h) == (1024,768):
                    self.assertEqual((px,py), (x,y))
