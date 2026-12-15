import struct
import unittest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from render_update_gate import gate, entry_jump, SITE, CONTINUE, ORIGINAL

BASE=0x400000
STUB=0x1010000
FLAG=0x2000000
OBJ=0x2000100
VT=0x2000200
CALLEE=0x2000300
STACK=0x3000000
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,
      UC_X86_REG_EDX,UC_X86_REG_ESI,UC_X86_REG_EDI,
      UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
def run(flag, patched, flags=0x202):
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    for addr,size in ((BASE+SITE&~0xfff,0x1000),(BASE+STUB,0x1000),
                      (FLAG,0x1000),(STACK,0x2000)):
        u.mem_map(addr,size)
    u.mem_write(BASE+SITE,entry_jump(STUB) if patched else ORIGINAL)
    u.mem_write(BASE+STUB,gate(STUB,FLAG))
    u.mem_write(FLAG,bytes([flag]))
    u.mem_write(OBJ,struct.pack("<I",VT))
    u.mem_write(VT+0x34,struct.pack("<I",CALLEE))
    # Synthetic thiscall: update a counter and clobber volatile registers/flags.
    u.mem_write(CALLEE,b"\xff\x41\x04\xb8\x78\x56\x34\x12\x31\xd2\xc3")
    initial=[0x1234,0x2345,OBJ,0x4567,0x5678,0x6789,0x789a,STACK+0x1000,flags]
    for reg,val in zip(REGS,initial):u.reg_write(reg,val)
    hits=[]
    def hook(uc,addr,size,data):
        if addr==CALLEE:hits.append(addr)
    u.hook_add(UC_HOOK_CODE,hook)
    u.emu_start(BASE+SITE,BASE+CONTINUE,count=100)
    assert u.reg_read(UC_X86_REG_EIP)==BASE+CONTINUE
    return [u.reg_read(r) for r in REGS],bytes(u.mem_read(OBJ+4,4)),len(hits),initial
class Tests(unittest.TestCase):
    def test_normal(self):
        for flags in (0x202,0x247,0x602,0xad7):
            expected=run(0,False,flags)
            for mode in (0,2,255):
                self.assertEqual(run(mode,True,flags)[:3],expected[:3])
    def test_extra(self):
        for flags in (0x202,0x247,0x602,0xad7):
            regs,counter,hits,initial=run(1,True,flags)
            self.assertEqual(regs,initial)
            self.assertEqual(counter,b"\0"*4)
            self.assertEqual(hits,0)
    def test_guard(self):
        with self.assertRaises(ValueError):gate(STUB,FLAG,b"\x90"*5)
    def test_layout(self):
        self.assertEqual(len(entry_jump(STUB)),5)
        self.assertEqual(len(gate(STUB,FLAG)),27)
if __name__=="__main__":unittest.main()
