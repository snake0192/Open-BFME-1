import struct,unittest
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
from limiter_bridge import *
BASE=0x400000
STUB=0x1010000
SLOT=0x2000000
CALLBACK=0x2000100
SLEEP=0x2000200
STACK=0x3000000
IAT=0x1358f30
REGS=(UC_X86_REG_EAX,UC_X86_REG_EBX,UC_X86_REG_ECX,UC_X86_REG_EDX,
      UC_X86_REG_ESI,UC_X86_REG_EDI,UC_X86_REG_EBP,UC_X86_REG_ESP,UC_X86_REG_EFLAGS)
def run(patched,enabled,offset=0):
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    for addr in ((BASE+SITE)&~0xfff,BASE+STUB,SLOT,STACK,IAT&~0xfff,PREVIOUS&~0xfff):
        u.mem_map(addr,0x1000)
    u.mem_write(BASE+SITE,entry(STUB) if patched else ORIGINAL)
    u.mem_write(BASE+STUB,bridge(STUB,SLOT))
    u.mem_write(SLOT,struct.pack("<I",CALLBACK if enabled else 0))
    u.mem_write(IAT,struct.pack("<I",SLEEP))
    u.mem_write(PREVIOUS,struct.pack("<I",100))
    # callback clobbers volatile registers and flags; cdecl ret.
    u.mem_write(CALLBACK,bytes.fromhex("d9ee b811000000b92200000031d2c3"))
    # original Sleep mock, stdcall ret 4.
    u.mem_write(SLEEP,bytes.fromhex("b833000000c20400"))
    initial=[1,2,3,4,33,117,7,STACK+0x800+offset,0x646]
    for r,v in zip(REGS,initial):u.reg_write(r,v)
    u.reg_write(UC_X86_REG_CR4,0x600)
    u.reg_write(UC_X86_REG_MXCSR,0x3f80)
    for i in range(8):
        u.reg_write(UC_X86_REG_XMM0+i,(1<<120)+i+1)
    # Seed two live x87 values and a non-default rounding mode.
    u.mem_write(SLOT+8,struct.pack("<H",0x077f))
    u.mem_write(SLOT+16,bytes.fromhex("dbe3 d92d")+struct.pack("<I",SLOT+8)+bytes.fromhex("d9e8 d9eb"))
    u.emu_start(SLOT+16,SLOT+28,count=4)
    def fp():
        return [u.reg_read(r) for r in (UC_X86_REG_FPCW,UC_X86_REG_FPSW,
                UC_X86_REG_FPTAG,UC_X86_REG_MXCSR)] + [
                u.reg_read(base+i) for base in (UC_X86_REG_ST0,UC_X86_REG_XMM0)
                for i in range(8)]
    before=fp()
    calls=[]
    def hook(uc,addr,size,data):
        if addr in (CALLBACK,SLEEP):
            esp=uc.reg_read(UC_X86_REG_ESP)
            if addr==CALLBACK:
                assert (esp+4)%16==0
                assert not uc.reg_read(UC_X86_REG_EFLAGS)&0x400
                assert fp()[:4]==[0x37f,0,0xffff,0x1f80]
                for i in range(8):
                    uc.reg_write(UC_X86_REG_XMM0+i,0)
                uc.reg_write(UC_X86_REG_MXCSR,0x5f80)
            else:
                assert fp()==before, (fp(),before)
            n=3 if addr==CALLBACK else 1
            calls.append((addr,struct.unpack("<"+"I"*n,uc.mem_read(esp+4,4*n))))
    u.hook_add(UC_HOOK_CODE,hook)
    u.emu_start(BASE+SITE,BASE+RESUME,count=100)
    assert u.reg_read(UC_X86_REG_EIP)==BASE+RESUME
    return [u.reg_read(r) for r in REGS],calls
class Tests(unittest.TestCase):
    def test_inactive(self): self.assertEqual(run(True,False),run(False,False))
    def test_callback(self):
        regs,calls=run(True,True)
        self.assertEqual(regs,run(False,False)[0])
        self.assertEqual(calls,[(CALLBACK,(100,117,33)),(SLEEP,(0,))])
    def test_stack_alignment(self):
        for offset in range(0,16,4):
            with self.subTest(offset=offset):
                reference=run(False,False,offset)
                self.assertEqual(run(True,False,offset),reference)
                self.assertEqual(run(True,True,offset)[0],reference[0])
    def test_guard(self):
        with self.assertRaises(ValueError):bridge(STUB,SLOT,b"\x90"*8)
if __name__=="__main__":unittest.main()
