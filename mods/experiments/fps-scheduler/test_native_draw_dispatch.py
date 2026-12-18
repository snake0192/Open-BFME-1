"""Execute the pinned native prologue and draw tail through the adapter."""
import os
import struct
import unittest

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX,
                               UC_X86_REG_EDX, UC_X86_REG_EFLAGS, UC_X86_REG_EIP,
                               UC_X86_REG_ESI, UC_X86_REG_ESP)

from native_draw_dispatch import FROZEN_DRAW, PROLOGUE, SITE, TAIL, dispatch, jump


class NativeDrawDispatch(unittest.TestCase):
    def test_exact_marker_offline_and_live_receivers(self):
        for marker, network, has_client, has_display, draws, replaces in (
                (0, 0, True, True, False, False), (2, 0, True, True, False, False),
                (1, 1, True, True, False, False), (1, 0, False, True, False, False),
                (1, 0, True, False, False, False), (1, 0, True, True, True, False),
                (1, 0, True, True, True, True)):
            with self.subTest(marker=marker, network=network, client=has_client, display=has_display):
                base, cave, memory = 0x400000, 0x1400000, 0x1800000
                u = Uc(UC_ARCH_X86, UC_MODE_32)
                client, display, table, draw = (memory + offset for offset in (0x100,0x200,0x300,0x400))
                for page in ((base+SITE)&~4095, cave, memory, 0x12f7000, 0x12f1000, 0x1336000):
                    u.mem_map(page, 4096)

                def write(address, value):
                    u.mem_write(address, struct.pack("<I", value))

                write(0x12f7714, network)
                write(0x12f1464, client if has_client else 0)
                write(0x1336e5c, display if has_display else 0)
                write(display, table)
                write(table+0x90, draw)
                u.mem_write(memory, bytes([marker]))
                u.mem_write(client+0xc4, b"\x01")
                u.mem_write(base+SITE, jump(SITE,cave-base))
                u.mem_write(base+FROZEN_DRAW, TAIL)
                u.mem_write(cave, dispatch(cave-base,memory))
                stack=memory+0xf00
                returned=memory+0x500
                stop=returned if draws else base+SITE+len(PROLOGUE)
                write(stack,returned)
                u.mem_write(draw,bytes.fromhex("b8ad130000c3"))
                seen=[]

                def observe(cpu, address, *_):
                    seen.append(cpu.mem_read(client+0xc4,1)[0])
                    self.assertEqual(cpu.reg_read(UC_X86_REG_ECX),display)
                    if replaces:
                        write(0x12f1464,client+16)

                u.hook_add(UC_HOOK_CODE,observe,begin=draw,end=draw)
                for reg, value in ((UC_X86_REG_EAX, 0x1234), (UC_X86_REG_EBX, 0x5678),
                                   (UC_X86_REG_ECX, memory+0x800), (UC_X86_REG_EDX, 0x5555),
                                   (UC_X86_REG_ESI, 0x9999), (UC_X86_REG_ESP, stack),
                                   (UC_X86_REG_EFLAGS, 0x647)):
                    u.reg_write(reg,value)
                u.emu_start(base+SITE,stop,count=100)
                self.assertEqual(u.reg_read(UC_X86_REG_EIP),stop)
                self.assertEqual(u.reg_read(UC_X86_REG_EFLAGS),0x647 if not draws else 0x602)
                self.assertEqual(u.reg_read(UC_X86_REG_ESP),stack+4 if draws else stack-12)
                self.assertEqual(u.reg_read(UC_X86_REG_EBX),0x5678)
                self.assertEqual(u.reg_read(UC_X86_REG_ESI),0x9999 if draws else memory+0x800)
                self.assertEqual(u.reg_read(UC_X86_REG_ECX),display if draws else memory+0x800)
                self.assertEqual(u.reg_read(UC_X86_REG_EAX),0x13ad if draws else 0x1234)
                self.assertEqual(seen,[0] if draws else [])
                self.assertEqual(u.mem_read(client+0xc4,1),bytes([not replaces]))


def display_fixture(site):
    """Use installed bytes when the package workflow supplies its PE."""
    from native_draw_dispatch import DISPLAY_REGIONS, display_gate

    base, cave, marker=0x400000,0x1400000,0x1800000
    original=DISPLAY_REGIONS[site]
    packaged=os.environ.get("BFME_NATIVE_GATE_IMAGE")
    if not packaged:
        return cave, marker, jump(site,cave-base), display_gate(site,cave-base,marker)

    import pefile
    with pefile.PE(packaged, fast_load=True) as image:
        entry=image.get_data(site,len(original))
        assert entry[0]==0xe9
        stub=site+5+struct.unpack_from("<i",entry,1)[0]
        head=image.get_data(stub,7)
        assert head[:3]==bytes.fromhex("9c803d")
        marker=struct.unpack_from("<I",head,3)[0]
        assert image.get_data(marker-base,1)==bytes(1)
        expected=display_gate(site,stub,marker)
        gate=image.get_data(stub,len(expected))
        assert gate==expected
        return base+stub, marker, entry, gate


class NativeDisplayIsolation(unittest.TestCase):
    def test_clock_and_tracks_keep_retail_path_and_stack(self):
        from native_draw_dispatch import CLOCK, CLOCK_END, DISPLAY_REGIONS

        base, stack = 0x400000, 0x1810000
        cave, marker, entry, gate=display_fixture(CLOCK)
        data=0x1820000
        clock, length, config, tracks = 0x12f8064, 0x12bb1cc, 0x12ed5c8, 0x12f9d98
        sync, terrain = base+0x8fd310, base+0x17fd
        for mode in (None, 0, 2, 1):
            with self.subTest(marker=mode):
                u=Uc(UC_ARCH_X86, UC_MODE_32)
                sites=(base+CLOCK,cave,cave+len(gate)-1,marker,stack,data,clock,length,config,tracks,sync,terrain)
                for page in {x & ~4095 for x in sites}:
                    u.mem_map(page,4096)
                original=DISPLAY_REGIONS[CLOCK]
                u.mem_write(base+CLOCK, original if mode is None else entry)
                u.mem_write(cave,gate)
                u.mem_write(marker,bytes([mode or 0]))
                for address,value in ((clock,100),(length,33),(config,data),(tracks,data)):
                    u.mem_write(address,struct.pack("<I",value))
                for address in (sync,terrain):
                    u.mem_write(address,b"\xc3")
                u.reg_write(UC_X86_REG_ESP,stack+0x800)
                u.reg_write(UC_X86_REG_ESI,1)
                u.reg_write(UC_X86_REG_EFLAGS,0x647)
                calls=[]
                u.hook_add(UC_HOOK_CODE,lambda cpu,addr,*_: calls.append(addr)
                           if addr in (sync,terrain) else None)
                u.emu_start(base+CLOCK,base+CLOCK_END,count=100)
                found=struct.unpack("<I",u.mem_read(clock,4))[0]
                self.assertEqual(found,100 if mode==1 else 133)
                self.assertEqual(calls,[] if mode==1 else [terrain,sync])
                self.assertEqual(u.reg_read(UC_X86_REG_ESP),stack+0x7fc)

    def test_marked_draw_cannot_repeat_frozen_loop(self):
        from native_draw_dispatch import DISPLAY_REGIONS, REPEAT, REPEAT_END

        base, stack=0x400000,0x1810000
        cave, marker, entry, gate=display_fixture(REPEAT)
        for mode in (0,1,2):
            u=Uc(UC_ARCH_X86, UC_MODE_32)
            for page in {x & ~4095 for x in (base+REPEAT,cave,cave+len(gate)-1,marker,stack)}:
                u.mem_map(page,4096)
            u.mem_write(base+REPEAT,entry)
            u.mem_write(cave,gate)
            u.mem_write(marker,bytes([mode]))
            u.reg_write(UC_X86_REG_ESP,stack+0x800)
            u.reg_write(UC_X86_REG_EFLAGS,0x647)
            stop=REPEAT_END if mode==1 else REPEAT+len(DISPLAY_REGIONS[REPEAT])
            u.emu_start(base+REPEAT,base+stop,count=50)
            self.assertEqual(u.reg_read(UC_X86_REG_EIP),base+stop)
            self.assertEqual(u.reg_read(UC_X86_REG_ESP),stack+0x800)
