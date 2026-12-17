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
        base = self.image.OPTIONAL_HEADER.ImageBase
        stub_rva, credit = 0x200000, 0x201000
        stub, site, resume = base+stub_rva, base+SITE, base+RESUME
        entry, body = detour(stub_rva, credit, self.image.get_data(SITE, len(ORIGINAL)))
        for length, delta, pending in [(33,0,15),(33,1,16),(33,2,70),
                                       (26,7,9),(0xffffffff,2,0xffffffff)]:
            start = 0xfffffff0
            u = Uc(UC_ARCH_X86, UC_MODE_32)
            u.mem_map(site & ~4095, 4096)
            u.mem_write(site, self.image.get_data(SITE,27))
            for page in (0x12bb000, 0x12f8000, stub, credit, 0x202000):
                u.mem_map(page, 4096)
            u.mem_write(site, entry)
            u.mem_write(stub, body)
            for address, word in [(credit,pending),(0x12f8064,start),(0x12bb1cc,length)]:
                set_word(u,address,word)
            sp = 0x202ff0
            u.reg_write(UC_X86_REG_ESP,sp)
            u.reg_write(UC_X86_REG_EDX,0x76543210)
            u.reg_write(UC_X86_REG_ESI,delta)
            u.reg_write(UC_X86_REG_EFLAGS,0x602)
            u.emu_start(site, resume, count=32)
            full = length*delta & 0xffffffff
            paid = min(full,pending)
            increment = full-paid
            result = (start+increment)&0xffffffff
            self.assertEqual(u.reg_read(UC_X86_REG_EIP),resume)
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
            u.emu_start(resume,base+0x6f413d)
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

    def test_native_clear_ik_receiver_and_stack(self):
        from unicorn import UC_HOOK_CODE
        from unicorn.x86_const import (UC_X86_REG_EBX, UC_X86_REG_ECX,
                                      UC_X86_REG_EDI, UC_X86_REG_ESP)
        site, owner, callback, end = 0x410b60, 0x200000, 0x200800, 0x200801
        u = binary_slice(self.image, site, 48)
        u.mem_map(owner, 4096)
        sp = owner+0xf00
        set_word(u,sp,end)
        # Three rows, including a null row and a two-element row.
        objects = [owner+0x400,owner+0x420,owner+0x440]
        for offset,value in [(0x150,owner+0x200),(0x154,0),(0x158,owner+0x220),
                             (0x200,objects[0]),(0x204,objects[1]),(0x220,objects[2]),
                             (0x320,callback)]:
            set_word(u,owner+offset,value)
        for obj in objects:
            set_word(u,obj,owner+0x300)
        u.mem_write(callback,b"\xc3")
        u.reg_write(UC_X86_REG_ECX,owner)
        u.reg_write(UC_X86_REG_ESP,sp)
        saved = {UC_X86_REG_EBX:10, UC_X86_REG_ESI:20, UC_X86_REG_EDI:30, UC_X86_REG_EBP:40}
        for register,value in saved.items():
            u.reg_write(register,value)
        visited = []
        u.hook_add(UC_HOOK_CODE,lambda cpu,*_:visited.append(cpu.reg_read(UC_X86_REG_ECX)),
                   begin=callback,end=callback)
        u.emu_start(site,end,count=100)
        self.assertEqual(visited,objects)
        self.assertEqual(u.reg_read(UC_X86_REG_EIP),end)
        self.assertEqual(u.reg_read(UC_X86_REG_ESP),sp+4)
        for register,value in saved.items():
            self.assertEqual(u.reg_read(register),value)

    def test_native_counter_publication(self):
        from inspect_render_counters import (COUNTERS, PUBLISH_BEGIN, PUBLISH_RETURN,
                                             read_published_counters, verify)
        verify(self.image)
        cpu = binary_slice(self.image, PUBLISH_BEGIN, PUBLISH_RETURN-PUBLISH_BEGIN)
        cpu.mem_map(0x1340000,4096)
        for n, (_, current, _, _, _) in enumerate(COUNTERS.values(),1):
            set_word(cpu,current,n*37)
        cpu.emu_start(PUBLISH_BEGIN,PUBLISH_RETURN)
        def read_word(address):
            return struct.unpack("<I",cpu.mem_read(address,4))[0]
        self.assertEqual(read_published_counters(read_word),
                         {name:n*37 for n,name in enumerate(COUNTERS,1)})
        for n, (_, current, _, _, _) in enumerate(COUNTERS.values(),1):
            self.assertEqual(read_word(current),n*37)

    def test_present_uses_stdcall_and_preserves_hresult_for_recovery(self):
        from unicorn import UC_HOOK_CODE
        from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX,
            UC_X86_REG_EFLAGS, UC_X86_REG_ESP, UC_X86_REG_ESI)
        site, cleanup = 0x909033, 0x9090ec
        stack, device, vtable = 0x200000, 0x201000, 0x201100
        present, cooperative = 0x201200, 0x201210
        for flip, status, test, expected in [
            (False,0,0,[]), (True,0,0,["present"]),
            (True,0x88760868,0x88760869,["present","test","reset"]),
            (True,0x88760868,0x88760868,["present","test","sleep"]),
        ]:
            u = binary_slice(self.image,site,cleanup-site)
            for page in (stack,device,0x1340000,0x133f000):
                u.mem_map(page,4096)
            # Map the original direct recovery destinations as cdecl mocks.
            for page in (0x908000,0x9db000):
                u.mem_map(page,4096)
            set_word(u,0x1340534,device)
            set_word(u,device,vtable)
            set_word(u,vtable+0x44,present)
            set_word(u,vtable+0xc,cooperative)
            u.mem_write(present,b"\xb8"+struct.pack("<I",status)+b"\xc2\x14\x00")
            u.mem_write(cooperative,b"\xb8"+struct.pack("<I",test)+b"\xc2\x04\x00")
            for address in (0x9082b0,0x9db560):
                u.mem_write(address,b"\xc3")
            sp=stack+0xf00
            u.reg_write(UC_X86_REG_ESP,sp)
            u.reg_write(UC_X86_REG_EFLAGS,2 if flip else 0x42)
            u.reg_write(UC_X86_REG_EBX,0)
            visited=[]
            def trace(cpu,addr,*_):
                args={present:("present",(device,0,0,0,0)),
                      cooperative:("test",(device,)),
                      0x9082b0:("reset",(1,)),0x9db560:("sleep",(200,))}
                if addr in args:
                    name, wanted=args[addr]
                    data=cpu.mem_read(cpu.reg_read(UC_X86_REG_ESP)+4,4*len(wanted))
                    self.assertEqual(struct.unpack("<"+"I"*len(wanted),data),wanted)
                    visited.append(name)
                if addr==0x909048:
                    self.assertEqual(cpu.reg_read(UC_X86_REG_EAX),status)
            u.hook_add(UC_HOOK_CODE,trace)
            u.emu_start(site,cleanup,count=100)
            self.assertEqual(u.reg_read(UC_X86_REG_EIP),cleanup)
            self.assertEqual(u.reg_read(UC_X86_REG_ESP),sp)
            self.assertEqual(visited,expected)
            self.assertEqual(u.mem_read(0x133f4a0,1),bytes([bool(status)]))
            if flip:
                self.assertEqual(u.reg_read(UC_X86_REG_ESI),status)

    def test_end_scene_epilogue_restores_stack_and_seh(self):
        from unicorn.x86_const import (UC_X86_REG_EBX, UC_X86_REG_ESP,
                                      UC_X86_REG_EAX)
        site, end = 0x90921c, 0x202000
        u=binary_slice(self.image,site,0x909248-site)
        for page in (0,0x133f000,0x1340000,0x200000):
            u.mem_map(page,4096)
        sp=0x200f00
        set_word(u,sp,0x111)
        set_word(u,sp+4,0x222)
        set_word(u,sp+8,0x333)
        set_word(u,sp+20,end)
        u.reg_write(UC_X86_REG_ESP,sp)
        u.reg_write(UC_X86_REG_EBX,0)
        u.emu_start(site,end,count=32)
        self.assertEqual(u.reg_read(UC_X86_REG_EIP),end)
        self.assertEqual(u.reg_read(UC_X86_REG_ESP),sp+24)
        self.assertEqual(u.reg_read(UC_X86_REG_EBX),0x222)
        self.assertEqual(struct.unpack("<I",u.mem_read(0,4))[0],0x333)
        self.assertEqual(u.reg_read(UC_X86_REG_EAX),0x4000)
