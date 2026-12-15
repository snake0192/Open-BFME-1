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
def run(patched,enabled):
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    for addr in ((BASE+SITE)&~0xfff,BASE+STUB,SLOT,STACK,IAT&~0xfff,PREVIOUS&~0xfff):
        u.mem_map(addr,0x1000)
    u.mem_write(BASE+SITE,entry(STUB) if patched else ORIGINAL)
    u.mem_write(BASE+STUB,bridge(STUB,SLOT))
    u.mem_write(SLOT,struct.pack("<I",CALLBACK if enabled else 0))
    u.mem_write(IAT,struct.pack("<I",SLEEP))
    u.mem_write(PREVIOUS,struct.pack("<I",100))
    # callback clobbers volatile registers and flags; cdecl ret.
    u.mem_write(CALLBACK,bytes.fromhex("b811000000b92200000031d2c3"))
    # original Sleep mock, stdcall ret 4.
    u.mem_write(SLEEP,bytes.fromhex("b833000000c20400"))
    initial=[1,2,3,4,33,117,7,STACK+0x800,0x246]
    for r,v in zip(REGS,initial):u.reg_write(r,v)
    calls=[]
    def hook(uc,addr,size,data):
        if addr in (CALLBACK,SLEEP):
            esp=uc.reg_read(UC_X86_REG_ESP)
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
    def test_guard(self):
        with self.assertRaises(ValueError):bridge(STUB,SLOT,b"\x90"*8)
if __name__=="__main__":unittest.main()
