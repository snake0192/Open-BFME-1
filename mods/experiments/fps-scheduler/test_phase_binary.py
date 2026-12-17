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

    def test_sync_detour_preserves_contract_and_frame_length(self):
        from sync_credit_detour import SITE, RESUME, ORIGINAL, detour
        from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ECX,
            UC_X86_REG_EDX, UC_X86_REG_ESP, UC_X86_REG_EFLAGS)
        stub, credit = 0x200000, 0x201000
        entry, body = detour(stub, credit, self.image.get_data(SITE, len(ORIGINAL)))
        for length, delta, pending in [(33,0,15),(33,1,16),(33,2,70),
                                       (26,7,9),(0xffffffff,2,0xffffffff)]:
            start = 0xfffffff0
            u = binary_slice(self.image, SITE, 27)
            for page in (0x12bb000, 0x12f8000, stub, credit, 0x202000):
                u.mem_map(page, 4096)
            u.mem_write(SITE, entry)
            u.mem_write(stub, body)
            for address, word in [(credit,pending),(0x12f8064,start),(0x12bb1cc,length)]:
                set_word(u,address,word)
            sp = 0x202ff0
            u.reg_write(UC_X86_REG_ESP,sp)
            u.reg_write(UC_X86_REG_EDX,0x76543210)
            u.reg_write(UC_X86_REG_ESI,delta)
            u.reg_write(UC_X86_REG_EFLAGS,0x602)
            u.emu_start(SITE, RESUME, count=32)
            full = length*delta & 0xffffffff
            paid = min(full,pending)
            increment = full-paid
            result = (start+increment)&0xffffffff
            self.assertEqual(u.reg_read(UC_X86_REG_EIP),RESUME)
            self.assertEqual(u.reg_read(UC_X86_REG_EAX),result)
            self.assertEqual(u.reg_read(UC_X86_REG_ECX),increment)
            self.assertEqual(u.reg_read(UC_X86_REG_EDX),0x76543210)
            self.assertEqual(u.reg_read(UC_X86_REG_ESI),delta)
            self.assertEqual(u.reg_read(UC_X86_REG_ESP),sp)
            # Compare defined ADD flags against the same effective addition.
            reference = binary_slice(self.image,RESUME-2,2)
            reference.reg_write(UC_X86_REG_EFLAGS,0x602)
            reference.reg_write(UC_X86_REG_EAX,start)
            reference.reg_write(UC_X86_REG_ECX,increment)
            reference.emu_start(RESUME-2,RESUME)
            self.assertEqual(u.reg_read(UC_X86_REG_EFLAGS),reference.reg_read(UC_X86_REG_EFLAGS))
            u.emu_start(RESUME,0x6f413d)
            self.assertEqual(u.reg_read(UC_X86_REG_ESP),sp-4)
            for address, expected in [(credit,pending-paid),(0x12f8064,result),
                                      (0x12bb1cc,length),(sp-4,result)]:
                self.assertEqual(struct.unpack("<I",u.mem_read(address,4))[0],expected)

    def test_native_overlay_counter_is_mutable(self):
        u = binary_slice(self.image, 0x40eeaf, 0x33)
        owner = 0x200000
        u.mem_map(owner, 4096)
        set_word(u, owner+0x10c, 12)
        u.reg_write(UC_X86_REG_ESI, owner)
        u.emu_start(0x40eeaf, 0x40eee2)
        self.assertEqual(struct.unpack("<I",u.mem_read(owner+0x10c,4))[0],11)
