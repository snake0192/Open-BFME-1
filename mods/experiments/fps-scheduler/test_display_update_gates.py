"""Exercise original and relocated regions, including real relative call target."""
import struct
import unittest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from display_update_gates import BASE, CAMERA, PARTICLE, REGIONS, entry, gate

STUB=0x1010000
FLAG=0x2000000
OBJ=FLAG+0x100
VT=FLAG+0x200
CALLEE=FLAG+0x400
DIRECT=BASE+0x218a0
GLOBAL=0x12f64bc
STACK=0x3000000
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
      UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)

def run(site, marker, patched, flags):
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    for page in {(BASE+site)&~0xfff,BASE+STUB,FLAG,GLOBAL&~0xfff,
                 DIRECT&~0xfff,STACK}:
        u.mem_map(page,0x1000)
    original=REGIONS[site]
    u.mem_write(BASE+site,entry(site,STUB) if patched else original)
    u.mem_write(BASE+STUB,gate(site,STUB,FLAG,original))
    u.mem_write(FLAG,bytes([marker]))
    u.mem_write(GLOBAL,struct.pack("<I",OBJ))
    u.mem_write(OBJ,struct.pack("<I",VT))
    for offset in (0x80,0x14):
        u.mem_write(VT+offset,struct.pack("<I",CALLEE))
    # Mock thiscall: mutate object and volatile registers, preserve stack.
    u.mem_write(CALLEE,bytes.fromhex("ff4104b81100000031d2c3"))
    # Mock adjacent direct call: distinct register and flag effects.
    u.mem_write(DIRECT,bytes.fromhex("b92200000083c001c3"))
    initial=[0x1234,2,3,4,OBJ,6,7,STACK+0x800,flags]
    for reg,val in zip(REGS,initial):
        u.reg_write(reg,val)
    calls=[]
    def hook(uc,addr,size,data):
        if addr in (CALLEE,DIRECT):
            calls.append((addr,uc.reg_read(UC_X86_REG_ECX)))
    u.hook_add(UC_HOOK_CODE,hook)
    end=BASE+site+len(original)
    u.emu_start(BASE+site,end,count=100)
    assert u.reg_read(UC_X86_REG_EIP)==end
    return ([u.reg_read(r) for r in REGS],bytes(u.mem_read(OBJ+4,4)),calls),initial

class Tests(unittest.TestCase):
    def test_normal(self):
        for site in REGIONS:
            for flags in (0x202,0x247,0x602,0xad7):
                expected,_=run(site,0,False,flags)
                self.assertEqual(expected[2][0],(CALLEE,OBJ))
                self.assertEqual([x[0] for x in expected[2]],
                                 [CALLEE,DIRECT] if site==CAMERA else [CALLEE])
                self.assertEqual(expected[1],struct.pack("<I",1))
                for marker in (0,2,255):
                    with self.subTest(site=site,flags=flags,marker=marker):
                        self.assertEqual(run(site,marker,True,flags)[0],expected)
    def test_skip(self):
        for site in REGIONS:
            for flags in (0x202,0x247,0x602,0xad7):
                actual,initial=run(site,1,True,flags)
                self.assertEqual(actual,(initial,bytes(4),[]))
    def test_guard(self):
        for site,original in REGIONS.items():
            with self.assertRaises(ValueError):
                gate(site,STUB,FLAG,bytes(len(original)))
            with self.assertRaises(ValueError):
                gate(site,STUB,-1,original)
            self.assertEqual(len(entry(site,STUB)),len(original))
        with self.assertRaises(ValueError):
            gate(0,STUB,FLAG,b"")
if __name__=="__main__":
    unittest.main()
