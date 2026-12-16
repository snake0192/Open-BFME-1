"""Offline BFME 1.03 checks. Never load the game or change a PE on disk."""
import hashlib
from pathlib import Path
import struct
import unittest

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_EIP, UC_X86_REG_ESP)

from inspect_render_calls import BASE, EXPECTED
from gui_geometry import Viewport, radar_cell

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

    def radar_click(self, size, extent, point):
        # Run the retail localPixelToRadar, winGetSize, findDrawPositions,
        # both thunks and x87 conversion helper. All object data is synthetic.
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        base = self.pe.OPTIONAL_HEADER.ImageBase
        for page in (0x2a000, 0x36000, 0x106000, 0x107000, 0x478000,
                     0x9f6000, 0xc75000):
            u.mem_map(base+page, 4096)
            u.mem_write(base+page, self.pe.get_data(page, 4096))
        u.mem_map(DATA, 0x2000)
        u.mem_write(DATA+0x1438, struct.pack("<I", DATA+0x1500))
        u.mem_write(DATA+0x150c, struct.pack("<ii", *size))
        u.mem_write(DATA+0x1448, struct.pack("<ff", *extent))
        u.mem_write(DATA+0x1600, struct.pack("<ii", *point))
        sp = DATA + 0x1e00
        u.mem_write(sp, struct.pack("<III", END, DATA+0x1600, DATA+0x1610))
        u.reg_write(UC_X86_REG_ECX, DATA)
        u.reg_write(UC_X86_REG_ESP, sp)
        u.emu_start(base+0x107ab0, END, count=600)
        self.assertEqual(u.reg_read(UC_X86_REG_EIP), END)
        self.assertEqual(u.reg_read(UC_X86_REG_ESP), sp+12)
        if u.reg_read(UC_X86_REG_EAX) & 255:
            return struct.unpack("<ii", u.mem_read(DATA+0x1610, 8))
        return None

    def test_radar_input_bounds(self):
        for size in [(256,256), (512,256), (256,512)]:
            for extent in [(1024,1024), (2048,1024), (1024,2048)]:
                w, h = size
                self.assertEqual(self.radar_click(size, extent, (w//2,h//2)), (64,64))
        self.assertIsNone(self.radar_click((256,256), (2048,1024), (128,63)))
        self.assertIsNone(self.radar_click((256,256), (1024,2048), (63,128)))
        # These are observed native endpoints, not proposed corrected values.
        self.assertEqual(self.radar_click((256,256), (1024,1024), (256,0)), (128,128))
        self.assertIsNone(self.radar_click((256,256), (1024,1024), (257,0)))

    def test_tall_radar_with_top_margin(self):
        # Synthetic tall map inside an even taller widget. Retail divides Y
        # by the full window height despite rejecting the top/bottom margins.
        bounds = (0,64,128,320)
        for y, native, fitted in [(63,None,None), (64,106,127), (192,64,64),
                                  (320,21,0), (321,None,None)]:
            observed = self.radar_click((128,384), (1024,2048), (64,y))
            self.assertEqual(observed, None if native is None else (64,native))
            self.assertEqual(radar_cell(64,y,bounds), None if fitted is None else (64,fitted))
        self.assertIsNone(radar_cell(0,0,(0,0,0,128)))

    def test_margin_rejection(self):
        for size in [(0,1080), (1920,-1)]:
            with self.assertRaises(ValueError):
                Viewport(1024,768,*size)
        wide = Viewport(1024,768,1920,1080)
        self.assertEqual(wide.local(240,0), (0,0))
        self.assertEqual(wide.local(1680,1080), (1024,768))
        for x in (239,1681,float("nan")):
            self.assertIsNone(wide.local(x,500))
        self.assertIsNone(Viewport(1024,768,1280,1024).local(640,31))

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

    def test_native_apt_scale_and_resolution_change(self):
        # Only the two external dimension queries are simulated. Exercise
        # the same cached state across a resize and return to 4:3.
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        for page in (DATA, 0x783000, 0x892000, 0x8fd000, 0x1306000, 0x12bb000,
                     0x1075000, 0x1126000):
            u.mem_map(page, 4096)
        for va in (0x1075000, 0x1126000):
            u.mem_write(va, self.pe.get_data(va-0x400000, 4096))
        u.mem_write(0x7833e0, self.pe.get_data(0x7833e0, 642))
        queries = {0x892a00: (1024,768), 0x8fd200: ()}

        def write_dimensions(uc, address, size, data):
            values = queries[address]
            stack = uc.reg_read(UC_X86_REG_ESP)
            for i, value in enumerate(values):
                ptr, = struct.unpack("<I", uc.mem_read(stack+4+i*4,4))
                uc.mem_write(ptr, struct.pack("<I",value))

        for address in queries:
            u.mem_write(address, bytes([0xc3]))
            u.hook_add(UC_HOOK_CODE, write_dimensions, begin=address, end=address)
        sp = DATA + 0x800
        for w,h in [(1024,768), (1920,1080), (1920,1080), (2560,1080), (1024,768)]:
            queries[0x8fd200] = (w,h,32,0)
            u.mem_write(DATA, struct.pack("<6f",1,0,0,1,16,32))
            u.mem_write(sp, struct.pack("<II",END,DATA))
            u.reg_write(UC_X86_REG_ESP, sp)
            u.emu_start(0x7833e0, END, count=300)
            self.assertEqual(u.reg_read(UC_X86_REG_EIP), END)
            self.assertEqual(u.reg_read(UC_X86_REG_ESP), sp+4)
            sx, sy = w/1024, h/768
            self.assertEqual(struct.unpack("<6f",u.mem_read(0x130692c,24)),
                             (sx,0,0,sy,16*sx,32*sy))
            ix, iy = struct.unpack("<2f",u.mem_read(0x12bb874,8))
            self.assertAlmostEqual(ix*sx, 1, places=6)
            self.assertAlmostEqual(iy*sy, 1, places=6)

    def test_apt_point_under_synthetic_layouts(self):
        # Use a synthetic 4:3 canvas. No claim about any particular movie size.
        for w, h in [(1024,768), (1920,1080), (2560,1080), (1280,1024)]:
            viewport = Viewport(1024,768,w,h)
            for x, y in [(0,0), (512,384), (1024,768), (125,703)]:
                data = {0: struct.pack("<2f", x, y),
                        8: struct.pack("<6f", *viewport.transform)}
                u = self.run_body(0x7831b0, 37, [], data, eax=DATA+8, edx=DATA+32)
                px, py = struct.unpack("<2f", u.mem_read(DATA+32, 8))
                self.assertEqual(viewport.local(px,py), (x,y))
                if (w,h) == (1024,768):
                    self.assertEqual((px,py), (x,y))


class DisplayFlow(unittest.TestCase):
    def test_device_failure_still_reaches_terrain(self):
        from capstone import Cs, CS_ARCH_X86, CS_MODE_32
        from display_paths import signatures, verify_path
        cs = Cs(CS_ARCH_X86, CS_MODE_32)
        cs.detail = True
        raw = (Path(__file__).resolve().parents[3] / BASE).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), EXPECTED)
        with pefile.PE(data=raw, fast_load=True) as pe:
            body = pe.get_data(0x6eb500, 1215)
        paths = signatures(cs.disasm(body, 0x6eb500))
        self.assertEqual(len(paths), 112)
        for path in paths:
            verify_path(path)
        for condition in ("no-device", "device-error"):
            self.assertTrue(any(condition in p and "shroud" in p and "taint" in p
                                and "begin" in p for p in paths))
        for event in ("early-end", "end", "begin-failed", "clear-could-render"):
            self.assertTrue(any(event in p for p in paths))

    def test_reject_bad_paths(self):
        from display_paths import verify_path
        for middle in [("begin", "begin-failed", "end"), ("device-error", "particles"),
                       ("begin", "begin-ok", "ui=1", "end"), ("unlock",),
                       ("begin", "begin-ok"), ("end", "begin", "begin-ok"),
                       ("begin",), ("begin-failed",), ("begin", "begin-ok", "begin-failed"),
                       ("begin", "begin-ok", "early-end", "ui=1", "ui=-1")]:
            with self.assertRaises(ValueError):
                verify_path(("lock",) + middle + ("unlock",))


class DiagnosticModels(unittest.TestCase):
    def test_bounded_observer(self):
        from dataclasses import replace
        from normal_frame import Frame, Observer

        observer = Observer(1)
        frame = Frame(1, 7, 7, 10, 15, 20,
                      ("lock", "device-test", "device-error", "shroud", "unlock"),
                      0, 0, 1, 0)
        self.assertTrue(observer.record(frame))
        for bad in (frame, replace(frame, generation=2, thread=8),
                    replace(frame, generation=2, started=20, cleanup_started=30),
                    replace(frame, generation=2, started=20, cleanup_started=20,
                            taint_ticks=1)):
            self.assertFalse(observer.record(bad))
        later = replace(frame, generation=3, started=20, cleanup_started=22, ended=30)
        self.assertTrue(observer.record(later))
        self.assertEqual(observer.frames, (later,))
        self.assertEqual((observer.missing, observer.evicted, observer.rejected,
                          observer.max_cleanup), (1, 1, 4, 8))

    def test_bottom_right_hud(self):
        from gui_geometry import hud_region

        for w, h in ((1024, 768), (1920, 1080), (2560, 1080), (1280, 1024)):
            viewport = Viewport(1024, 768, w, h)
            bounds = hud_region(viewport, 16, 20, 128, 128, right=True, bottom=True)
            x, y, right, bottom = bounds
            self.assertEqual(right-x, bottom-y)
            self.assertEqual(right, w-16*viewport.transform[0])
            self.assertEqual(bottom, h-20*viewport.transform[0])
            self.assertEqual(radar_cell((x+right)/2, (y+bottom)/2, bounds), (64, 64))
            self.assertIsNone(radar_cell(x-1, y, bounds))
