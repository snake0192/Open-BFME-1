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

    def test_native_dispatch_precedes_debug_and_client_services(self):
        from native_draw_dispatch import FROZEN_DRAW, PROLOGUE, SITE, TAIL
        boundaries = {
            SITE: PROLOGUE,
            FROZEN_DRAW: TAIL,
            0x6E936: bytes.fromhex("8b0d6c072f01e8424ef9ff8ad88b068bceff908000000084db7420"),
            0x3783: bytes.fromhex("e9c8373300"),
            0x6EA70: bytes.fromhex("8bce897e30e8194bfaffeb08"),
            0x6F40E3: bytes.fromhex("a164802f010305ccb12b0150a364802f01e817922000"),
        }
        for rva, encoding in boundaries.items():
            with self.subTest(rva=hex(rva)):
                self.assertEqual(self.image.get_data(rva,len(encoding)),encoding)

    def test_replay_host_retail_event_boundaries(self):
        # EndScene's HRESULT is overwritten, so reaching Present does
        # not provide the successful EndScene proof required for capture.
        boundaries = {
            0x909000: "a134053401",
            0x909011: "ff91a80000008b3594053401",
            0x909025: "e8e6f80400",
            0x909039: "a1340534018b105353535350ff5244",
            0x909091: "e81af2ffff",
            0x908440: "a134053401",
            0x90845d: "a1340534018b0868c400340150ff5140",
            0x6bf48: "73218d9b00000000",
            0x6bf5d: "8b1518d52e018bf82bc23bc672e5",
        }
        for rva, encoding in boundaries.items():
            with self.subTest(rva=hex(rva)):
                expected = bytes.fromhex(encoding)
                self.assertEqual(self.image.get_data(rva, len(expected)), expected)

    def test_camera_clone_uses_native_copy_and_new_reference(self):
        from unicorn import UC_HOOK_CODE
        from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX,
            UC_X86_REG_ECX, UC_X86_REG_EDI, UC_X86_REG_ESP)
        entry, allocator = 0x932b50, 0x881f30
        source, clone, stack, virtual = 0x200000, 0x201000, 0x202000, 0x203000
        stop = 0x204000
        for fail in (False, True):
            with self.subTest(allocation_failed=fail):
                u = Uc(UC_ARCH_X86, UC_MODE_32)
                for page in (0x91f000,0x920000,0x931000,0x932000):
                    u.mem_map(page,4096)
                    u.mem_write(page,self.image.get_data(page,4096))
                for page in (0,source,clone,stack,virtual,allocator&~4095):
                    u.mem_map(page,4096)
                u.mem_write(virtual,b"\x31\xc0\xc3")
                set_word(u, source, virtual+0x100)
                set_word(u, virtual+0x100+0x18c, virtual)
                for offset,value in [(4,9),(0x18,0x3f800000),(0xcc,0x3f400000),
                                     (0x100,1),(0x3bc,0x41000000)]:
                    set_word(u,source+offset,value)
                set_word(u,clone+0x3c0,0xabcdef00)
                set_word(u,0,0x12345678)
                sp=stack+0xf00
                set_word(u,sp,stop)
                u.reg_write(UC_X86_REG_ESP,sp)
                u.reg_write(UC_X86_REG_ECX,source)
                u.reg_write(UC_X86_REG_EBX,0x12)
                u.reg_write(UC_X86_REG_EDI,0x34)
                u.reg_write(UC_X86_REG_ESI,0x56)
                u.mem_write(allocator,b"\xb8"+struct.pack("<I",0 if fail else clone)+b"\xc3")
                calls=[]

                def read_word(address):
                    return struct.unpack("<I",u.mem_read(address,4))[0]

                def trace(cpu,addr,*_):
                    if addr==allocator:
                        calls.append(read_word(cpu.reg_read(UC_X86_REG_ESP)+4))
                    if addr==0x932690:
                        self.assertEqual(cpu.reg_read(UC_X86_REG_ECX),clone)
                        self.assertEqual(read_word(cpu.reg_read(UC_X86_REG_ESP)+4),source)
                        calls.append("copy")

                u.hook_add(UC_HOOK_CODE,trace)
                u.emu_start(entry,stop,count=1500)
                self.assertEqual(u.reg_read(UC_X86_REG_EIP),stop)
                self.assertEqual(calls,[0x3c0] if fail else [0x3c0,"copy"])
                self.assertEqual(u.reg_read(UC_X86_REG_EAX),0 if fail else clone)
                self.assertEqual(u.reg_read(UC_X86_REG_ESP),sp+4)
                self.assertEqual(u.reg_read(UC_X86_REG_EBX),0x12)
                self.assertEqual(u.reg_read(UC_X86_REG_EDI),0x34)
                self.assertEqual(u.reg_read(UC_X86_REG_ESI),0x56)
                self.assertEqual(read_word(0),0x12345678)
                self.assertEqual(read_word(source+4),9)
                self.assertEqual(read_word(clone+0x3c0),0xabcdef00)
                if not fail:
                    self.assertEqual(read_word(clone),0x113c668)
                    self.assertEqual(read_word(clone+4),1)
                    self.assertEqual(read_word(clone+0x18),0x3f800000)
                    self.assertEqual(read_word(clone+0xcc),0x3f400000)
                    self.assertEqual(u.mem_read(clone+0x100,1),b"\0")
                    self.assertEqual(read_word(clone+0x3bc),0x41000000)
                    # Set_Transform uses thiscall with one stack argument and
                    # invalidates the clone's cache without applying a device state.
                    set_word(u,clone+0x100,1)
                    matrix=source+0x600
                    for n in range(12):
                        set_word(u,matrix+4*n,0x3f800000+n)
                    set_word(u,sp+4,matrix)
                    u.reg_write(UC_X86_REG_ECX,clone)
                    u.reg_write(UC_X86_REG_ESP,sp)
                    u.emu_start(0x9312f0,stop,count=300)
                    self.assertEqual(u.reg_read(UC_X86_REG_EIP),stop)
                    self.assertEqual(u.reg_read(UC_X86_REG_ESP),sp+8)
                    self.assertEqual(u.mem_read(clone+0x18,48),u.mem_read(matrix,48))
                    self.assertEqual(u.mem_read(clone+0x100,1),b"\0")
                    self.assertEqual(read_word(source+0x100),1)


    def test_mesh_camera_slot_and_native_reference_helpers(self):
        # Three known direct writers, two render consumers and one
        # flush consumer. These pins do not prove every indirect alias.
        for rva, raw in (
                (0x8fe6ae,"a1e8b034018b8d2cfeffff894804"),
                (0x8fe76f,"8b15e8b03401894a04"),
                (0x7b6e84,"8b15e8b03401894a04"),
                (0x948e70,"a1e8b034018b6804"),
                (0x948fa6,"a1e8b034018b6804"),
                (0x9580b0,"8b0de8b03401e8151dffff"),
                (0x908415,"8b0de8b0340157e80fc80300"),
                (0x87530,"ff4104c3"),
                (0x87540,"ff490475048b01ff20c3")):
            expected=bytes.fromhex(raw)
            self.assertEqual(self.image.get_data(rva,len(expected)),expected,hex(rva))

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

    def test_hlod_child_ownership_boundaries(self):
        from capstone import Cs, CS_ARCH_X86, CS_MODE_32
        base = self.image.OPTIONAL_HEADER.ImageBase
        for slot_rva, function_rva in (
                (0xd3ec50, 0x979de0), (0xd3ec5c, 0x979ea0), (0xd3ec60, 0x97bf20)):
            self.assertEqual(self.image.get_data(slot_rva, 4),
                             struct.pack("<I", base+function_rva))
        ranges = ((0x979de0, 0x979e64), (0x979ea0, 0x979f20), (0x97bf20, 0x97c07a))
        code = {}
        for start, end in ranges:
            decoder = Cs(CS_ARCH_X86, CS_MODE_32)
            code.update({i.address: (i.mnemonic, i.op_str) for i in
                         decoder.disasm(self.image.get_data(start, end-start), start)})
        for address, instruction in {
                0x979e29: ("call", "dword ptr [edx + 0x68]"),
                0x979e4c: ("call", "dword ptr [edx + 0x68]"),
                0x979e58: ("call", "0x91fc00"),
                0x979ee4: ("mov", "dword ptr [edx + 4], esi"),
                0x979f09: ("inc", "dword ptr [esi + 4]"),
                0x97bf84: ("call", "0x97b0f0"),
                0x97bff6: ("call", "0x97b0f0"),
                0x97c019: ("call", "dword ptr [eax + 0x4c]"),
                0x97c03d: ("call", "dword ptr [eax + 0x68]"),
                0x97c040: ("dec", "dword ptr [ebx + 4]"),
                0x97c049: ("call", "dword ptr [edx]"),
        }.items():
            self.assertEqual(code[address], instruction)

    def test_end_scene_observer_preserves_call_and_machine_state(self):
        import sys
        from unicorn import UC_HOOK_CODE
        from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBP,
            UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EFLAGS,
            UC_X86_REG_ESP, UC_X86_REG_FP0, UC_X86_REG_XMM0)
        with patch.object(sys, "path", [str(Path(__file__).resolve().parents[3] / "tools"), *sys.path]):
            from cave import PE
        with patch.object(evidence, "BASE", Path(__file__).resolve().parents[3] / evidence.BASE):
            pe = PE(evidence.BASE)
        base = pe.image_base
        cave = pe.add_cave(4096)
        start, post, stop = 0x8fd893, 0x8fd89f, 0x8fd8a4
        native, before, after = base+0x908fe0, 0x202000, 0x202010
        pe.detour_call(start, before, args=("stack_offset:0",), preserve_fp=True)
        pe.detour_call(post, after, args=("eax",), preserve_fp=True)
        self.assertEqual(pe.read(start+7,5), bytes.fromhex("e841b70000"))

        for returns in (True, False):
            with self.subTest(normal_return=returns):
                u = Uc(UC_ARCH_X86, UC_MODE_32)
                for page in (0, 0x133f000, 0x200000, 0x201000, 0x202000,
                             (base+start)&~4095, native&~4095, base+cave):
                    u.mem_map(page, 4096)
                u.mem_write(base+start, pe.read(start, stop-start))
                u.mem_write(base+cave, pe.read(cave, pe.cave_used))
                u.mem_write(before, b"\xc3")
                u.mem_write(after, b"\xc3")
                # Original native callee address and return address remain intact.
                u.mem_write(native, bytes.fromhex("b8a5a55a5ac3"))
                sp, flags, flip = 0x201f14, 0x647, 1
                set_word(u, sp, flip)
                set_word(u, 0x34, 0xabc)
                set_word(u, 0x133f434, 77)
                u.mem_write(0x133f429, b"\x01")
                registers = {UC_X86_REG_EBX: 0x222, UC_X86_REG_EBP: 0x333,
                            UC_X86_REG_ECX: 0x444, UC_X86_REG_EDX: 0x555}
                for reg, value in registers.items():
                    u.reg_write(reg,value)
                u.reg_write(UC_X86_REG_ESP, sp)
                u.reg_write(UC_X86_REG_EFLAGS, flags)
                u.reg_write(UC_X86_REG_XMM0, 0xfeedface)
                u.reg_write(UC_X86_REG_FP0, (0x8000000000000000, 0x3fff))
                seen = []

                def read_word(cpu, addr):
                    return struct.unpack("<I", cpu.mem_read(addr,4))[0]

                def trace(cpu, addr, *_):
                    if addr in (before, after):
                        seen.append(addr)
                        wanted = flip if addr == before else 0x5a5aa5a5
                        self.assertEqual(read_word(cpu, cpu.reg_read(UC_X86_REG_ESP)+4), wanted)
                        for reg in (UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX,
                                    UC_X86_REG_XMM0):
                            cpu.reg_write(reg, 0xdead)
                        cpu.reg_write(UC_X86_REG_FP0, (0, 0))
                        cpu.reg_write(UC_X86_REG_EFLAGS, 2)
                        set_word(cpu, 0x34, 0xdef)
                    if addr == native:
                        seen.append(addr)
                        self.assertEqual(cpu.reg_read(UC_X86_REG_ESP), sp-4)
                        self.assertEqual(read_word(cpu, sp-4), base+post)
                        self.assertEqual(read_word(cpu, sp), flip)
                        self.assertEqual(bytes(cpu.mem_read(0x133f429,1)), b"\x00")
                        self.assertEqual(cpu.reg_read(UC_X86_REG_EFLAGS), flags)
                        if not returns:
                            cpu.emu_stop()

                u.hook_add(UC_HOOK_CODE, trace)
                u.emu_start(base+start, base+stop, count=150)
                self.assertEqual(seen, [before, native, after] if returns else [before, native])
                self.assertEqual(u.reg_read(UC_X86_REG_ESP), sp if returns else sp-4)
                self.assertEqual(u.reg_read(UC_X86_REG_EFLAGS), flags)
                self.assertEqual(read_word(u, 0x34), 0xabc)
                self.assertEqual(u.reg_read(UC_X86_REG_XMM0), 0xfeedface)
                self.assertEqual(u.reg_read(UC_X86_REG_FP0), (0x8000000000000000, 0x3fff))
                for reg,value in registers.items():
                    self.assertEqual(u.reg_read(reg),value)
                if returns:
                    self.assertEqual(u.reg_read(UC_X86_REG_EIP), base+stop)
                    self.assertEqual(u.reg_read(UC_X86_REG_EAX), 77)

    def test_present_generic_failure_reports_original_hresult(self):
        from unicorn import UC_HOOK_CODE
        from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX,
                                       UC_X86_REG_ECX, UC_X86_REG_ESI, UC_X86_REG_ESP)
        site, cleanup = 0x909033, 0x9090ec
        stack, device, reporter, message = 0x200000, 0x201000, 0x201300, 0x201400
        vtable, present, status = 0x201100, 0x201200, 0x8876086c
        u = binary_slice(self.image, site, cleanup-site)
        for page in (stack, device, 0x1340000, 0x133f000, 0x1336000, 0x889000):
            u.mem_map(page, 4096)
        set_word(u, 0x1340534, device)
        set_word(u, device, vtable)
        set_word(u, vtable+0x44, present)
        set_word(u, 0x1336e5c, reporter)
        set_word(u, reporter, reporter+4)
        set_word(u, message, message+4)
        u.mem_write(present, b"\xb8"+struct.pack("<I", status)+b"\xc2\x14\x00")
        u.mem_write(0x8896a0, b"\xc3")
        calls = [
            (0x8896a0, None, (1,), 0),
            (0x201500, reporter, (), 0),
            (0x201510, reporter, (0, 0), message),
            (0x201520, message, (0x111d770,), message),
            (0x201530, message, (status,), message),
            (0x201540, message, (1,), 0),
        ]
        for table, offset, call in zip(
                [reporter+4]*2+[message+4]*3, [0x60, 0x6c, 0x38, 0, 0x4c], calls[1:]):
            address, _, args, result = call
            set_word(u, table+offset, address)
            u.mem_write(address, b"\xb8"+struct.pack("<I", result)+
                        b"\xc2"+struct.pack("<H", len(args)*4))
        sp = stack+0xf00
        u.reg_write(UC_X86_REG_EBX, 0)
        u.reg_write(UC_X86_REG_ESP, sp)
        seen = []

        def trace(cpu, addr, *_):
            for address, receiver, args, _ in calls:
                if addr == address:
                    seen.append(addr)
                    if receiver is not None:
                        self.assertEqual(cpu.reg_read(UC_X86_REG_ECX), receiver)
                    if args:
                        data = cpu.mem_read(cpu.reg_read(UC_X86_REG_ESP)+4, 4*len(args))
                        self.assertEqual(struct.unpack("<"+"I"*len(args), data), args)

        u.hook_add(UC_HOOK_CODE, trace)
        u.emu_start(site, cleanup, count=100)
        self.assertEqual(u.reg_read(UC_X86_REG_EIP), cleanup)
        self.assertEqual(u.reg_read(UC_X86_REG_ESP), sp)
        self.assertEqual(u.reg_read(UC_X86_REG_ESI), status)
        self.assertEqual(u.mem_read(0x133f4a0, 1), b"\x01")
        self.assertEqual(seen, [call[0] for call in calls])

    def test_cleanup_releases_only_live_slots_and_clears_state(self):
        from unicorn import UC_HOOK_CODE
        from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX,
                                       UC_X86_REG_ECX, UC_X86_REG_ESP)
        site, end = 0x9090ec, 0x202000
        for counts, cleared in [((0, 0, 0), False), ((1, 2, 1), False),
                                ((2, 1, 2), False), ((1, 1, 1), True)]:
            u = binary_slice(self.image, site, 0x909248-site)
            for page in (0, 0x133f000, 0x1340000, 0x1341000, 0x200000,
                         0x201000, 0x91d000, 0x91c000, 0x9eb000):
                u.mem_map(page, 4096)
            sp = 0x200e00
            for offset, value in [(0, 0x111), (4, 0x222), (8, 0x333), (20, end)]:
                set_word(u, sp+offset, value)
            u.reg_write(UC_X86_REG_ESP, sp)
            u.reg_write(UC_X86_REG_EBX, 0)
            slots = (0x1341120, 0x1341128, 0x1340ec4)
            before_release = (0x91d9d0, 0x91cd40)
            objects = (0x201100, 0x201200, 0x201300)
            destroy = 0x201800
            for address in (*before_release, 0x9eb7a0, destroy):
                u.mem_write(address, b"\xc3")
            set_word(u, 0x1340578, 0x201000)
            set_word(u, 0x201278, 2)
            set_word(u, 0x1340ecc, 0x201400)
            set_word(u, 0x201504, destroy)
            for slot, obj, count in zip(slots, objects, counts):
                set_word(u, slot, obj if count else 0)
                set_word(u, obj, 0x201504)
                set_word(u, obj+4, count)
            visited = []

            def trace(cpu, addr, *_):
                if addr in (*before_release, 0x9eb7a0, destroy):
                    visited.append((addr, cpu.reg_read(UC_X86_REG_ECX)))
                    if cleared and addr in before_release:
                        set_word(cpu, slots[before_release.index(addr)], 0)

            u.hook_add(UC_HOOK_CODE, trace)
            u.emu_start(site, end, count=200)
            expected = []
            for index, (obj, count) in enumerate(zip(objects, counts)):
                if index == 2:
                    expected.append((0x9eb7a0, 0x201400))
                if index < 2 and count:
                    expected.append((before_release[index], obj))
                if count == 1 and (not cleared or index == 2):
                    expected.append((destroy, obj))
                remaining = count if cleared and index < 2 else max(0, count-1)
                self.assertEqual(bytes(u.mem_read(obj+4,4)), struct.pack("<I", remaining))
            self.assertEqual(visited, expected)
            for slot in (*slots, 0x1340ecc, 0x134051c):
                self.assertEqual(bytes(u.mem_read(slot,4)), bytes(4))
            self.assertEqual(u.reg_read(UC_X86_REG_EIP), end)
            self.assertEqual(u.reg_read(UC_X86_REG_ESP), sp+24)
            self.assertEqual(u.reg_read(UC_X86_REG_EBX), 0x222)
            self.assertEqual(u.reg_read(UC_X86_REG_EAX), 0x34080)
            self.assertEqual(bytes(u.mem_read(0,4)), struct.pack("<I", 0x333))

    def test_cleanup_helpers_preserve_stack_and_conditionally_dispatch(self):
        from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_ESP
        obj, stack, stop = 0x200000, 0x201000, 0x202000
        for address, offset, initial, remaining, dispatched in (
                (0x91d9d0, 0x10, 4, 3, False),
                (0x91cd40, 8, 8, 7, False),
                (0x9eb7a0, 4, 0x1000000, 0x1000000, False),
                (0x9eb7a0, 4, 0x1000002, 0x1000001, False),
                (0x9eb7a0, 4, 1, 0, False),
                (0x9eb7a0, 4, 0x1000001, 0x1000000, True)):
            with self.subTest(address=hex(address), initial=initial):
                u = binary_slice(self.image, address, 0x24)
                for page in (obj, stack, stop):
                    u.mem_map(page, 4096)
                set_word(u, stack, stop)
                set_word(u, obj, obj+0x100)
                set_word(u, obj+0x120, stop+0x10)
                set_word(u, obj+offset, initial)
                u.mem_write(stop+0x10, bytes.fromhex("c7411801000000c3"))  # mov [ecx+0x18],1; ret
                u.reg_write(UC_X86_REG_ECX, obj)
                u.reg_write(UC_X86_REG_ESP, stack)
                u.emu_start(address, stop, count=32)
                self.assertEqual(u.reg_read(UC_X86_REG_EIP), stop)
                self.assertEqual(u.reg_read(UC_X86_REG_ESP), stack+4)
                self.assertEqual(u.reg_read(UC_X86_REG_ECX), obj)
                self.assertEqual(u.mem_read(obj+offset,4), struct.pack("<I", remaining))
                self.assertEqual(u.mem_read(obj+0x18,4), struct.pack("<I", dispatched))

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
