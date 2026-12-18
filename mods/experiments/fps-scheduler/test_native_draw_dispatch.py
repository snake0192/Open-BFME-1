"""Execute the pinned native prologue and draw tail through the adapter."""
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
