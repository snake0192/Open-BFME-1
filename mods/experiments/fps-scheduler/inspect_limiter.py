"""Read-only inspection of the original engine wait loop."""
import hashlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86_const import X86_OP_MEM
from inspect_render_calls import BASE, EXPECTED

raw=BASE.read_bytes()
assert hashlib.sha256(raw).hexdigest()==EXPECTED
pe=pefile.PE(data=raw)
assert pe.OPTIONAL_HEADER.ImageBase==0x400000
imports={i.name.decode():i.address for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports if i.name}
sleep=imports["Sleep"]
cs=Cs(CS_ARCH_X86,CS_MODE_32)
cs.detail=True
start,size=0x6bbe0,959
ins=list(cs.disasm(pe.get_data(start,size),start))
assert sum(i.size for i in ins)==size
hits=[]
for n,i in enumerate(ins):
    if i.mnemonic=="call" and len(i.operands)==1:
        op=i.operands[0]
        if op.type==X86_OP_MEM and op.mem.base==0 and op.mem.index==0 and op.mem.disp==sleep:
            hits.append(n)
assert len(hits)==1, hits
print("Sleep IAT VA",hex(sleep))
for i in ins[max(0,hits[0]-24):hits[0]+22]:
    print(f"{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}")
print("Candidate wait-loop call identified; no modification or render safety assertion.")
