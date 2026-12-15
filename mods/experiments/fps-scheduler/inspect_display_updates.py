"""Read-only display update inspection, no safety classification by opcode alone."""
import hashlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86_const import X86_OP_MEM, X86_OP_IMM
from inspect_render_calls import BASE, EXPECTED

raw=BASE.read_bytes()
assert hashlib.sha256(raw).hexdigest()==EXPECTED
pe=pefile.PE(data=raw)
assert pe.OPTIONAL_HEADER.ImageBase==0x400000
cs=Cs(CS_ARCH_X86,CS_MODE_32)
cs.detail=True
start,size=0x6eb500,1215
ins=list(cs.disasm(pe.get_data(start,size),start))
assert sum(i.size for i in ins)==size
print("Display body:",hex(start),size)
for i in ins:
    print(f"{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}")
# The reconstructed source places updateViews at vtable byte offset 0x80.
# Report candidates only; receiver and branch context must be checked.
hits=[i for i in ins if i.mnemonic=="call" and len(i.operands)==1
      and i.operands[0].type==X86_OP_MEM and i.operands[0].mem.disp==0x80]
print("updateViews slot candidates:",[hex(i.address) for i in hits])
assert hits
print("Direct call targets (ILT resolution is separate):")
for i in ins:
    if i.mnemonic=="call" and i.operands[0].type==X86_OP_IMM:
        target=i.operands[0].imm
        head=list(cs.disasm(pe.get_data(target,5),target))
        resolved=target
        if head and head[0].mnemonic=="jmp" and head[0].operands[0].type==X86_OP_IMM:
            resolved=head[0].operands[0].imm
        print(hex(i.address),hex(target),hex(resolved))
print("No patches emitted. Camera, adjacent update, and particle call require independent review.")
