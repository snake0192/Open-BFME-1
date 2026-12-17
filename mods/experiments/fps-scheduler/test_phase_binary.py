"""Execute small original instruction ranges with synthetic process state."""
import struct
import unittest
from pathlib import Path
from unittest.mock import patch

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_EBP, UC_X86_REG_ESI
import inspect_phase_boundaries as evidence


def binary_slice(image, site, size):
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(site & ~4095, 4096)
    u.mem_write(site, image.get_data(site, size))
    return u


def set_word(u, address, word):
    u.mem_write(address, struct.pack("<I", word))


class PhaseBinary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(evidence, "BASE", Path(__file__).resolve().parents[3] / evidence.BASE):
            cls.image = evidence.pinned_image()
        cls.addClassCleanup(cls.image.close)

    def test_view_frame_time_join(self):
        for delta, destination in [(0, 0x7450d2), (17, 0x745081)]:
            u = binary_slice(self.image, 0x745074, 13)
            time = 0x133f420
            u.mem_map(time & ~4095, 4096)
            set_word(u, time, 30+delta)
            set_word(u, time+4, 30)
            u.emu_start(0x745074, destination, count=3)
            self.assertEqual(u.reg_read(UC_X86_REG_EIP), destination)

    def test_stamp_hit_and_rebuild_branch(self):
        for site, size, offset, current, other, destination in [
            (0x41cee8, 12, 0x23c, 12, 12, 0x41d01f),
            (0x41cee8, 12, 0x23c, 12, 13, 0x41cef4),
            (0x41cf9c, 10, 0x3b4, 0, 0, 0x41cfa6),
            (0x41cf9c, 10, 0x3b4, 1, 0, 0x41cfaf),
        ]:
            u = binary_slice(self.image, site, size)
            owner = 0x200000
            u.mem_map(owner, 4096)
            set_word(u, owner+offset, current)
            u.reg_write(UC_X86_REG_ESI, owner)
            u.reg_write(UC_X86_REG_EBP, other)
            u.emu_start(site, destination, count=3)
            self.assertEqual(u.reg_read(UC_X86_REG_EIP), destination)

    def test_original_sync_store_and_split(self):
        for length in (26, 27, 33, 34):
            for split in (0, length//2):
                u = binary_slice(self.image, 0x6f4127, 22)
                for page in (0x12bb000, 0x12f8000, 0x200000):
                    u.mem_map(page, 4096)
                from unicorn.x86_const import UC_X86_REG_ESP
                u.reg_write(UC_X86_REG_ESP, 0x200ff0)
                set_word(u, 0x12f8064, (0xfffffff0+split)&0xffffffff)
                set_word(u, 0x12bb1cc, length-split)
                u.reg_write(UC_X86_REG_ESI, 1)
                u.emu_start(0x6f4127, 0x6f413d)
                actual, = struct.unpack("<I",u.mem_read(0x12f8064,4))
                self.assertEqual(actual, (0xfffffff0+length)&0xffffffff)

    def test_native_overlay_counter_is_mutable(self):
        u = binary_slice(self.image, 0x40eeaf, 0x33)
        owner = 0x200000
        u.mem_map(owner, 4096)
        set_word(u, owner+0x10c, 12)
        u.reg_write(UC_X86_REG_ESI, owner)
        u.emu_start(0x40eeaf, 0x40eee2)
        self.assertEqual(struct.unpack("<I",u.mem_read(owner+0x10c,4))[0],11)
