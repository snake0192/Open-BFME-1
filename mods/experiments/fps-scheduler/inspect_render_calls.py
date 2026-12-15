"""Read-only evidence: locate indirect +0x34 calls in the retail scene body.
Do not infer that every such call is On_Frame_Update (particle queue shares slot).
No executable modification.
"""
import hashlib
import json
from pathlib import Path
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86_const import X86_OP_MEM

BASE = Path("inputs/baselines/bfme1/workshop-vanilla-1.03/files/lotrbfme.exe")
EXPECTED = "c1a907c44b84df129c1f18dc7365ea25ba438f9b8f39a374b86ed852936ff0a9"
def inspect():
    raw = BASE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("unexpected baseline")
    pe = pefile.PE(data=raw)
    assert pe.OPTIONAL_HEADER.ImageBase == 0x400000
    cs = Cs(CS_ARCH_X86, CS_MODE_32)
    cs.detail = True
    start, size = 0x7143B0, 888
    body = pe.get_data(start,size)
    ins = list(cs.disasm(body,start))
    assert sum(i.size for i in ins) == size
    assert ins[-1].mnemonic == "ret"
    rows = []
    for n,i in enumerate(ins):
        if i.mnemonic != "call" or len(i.operands)!=1:
            continue
        op=i.operands[0]
        if op.type != X86_OP_MEM or op.mem.disp != 0x34:
            continue
        rows.append({"rva":hex(i.address),"bytes":i.bytes.hex(),
            "context":[f"{j.address:08x} {j.bytes.hex()} {j.mnemonic} {j.op_str}"
                       for j in ins[max(0,n-10):n+5]]})
    if not rows:
        raise ValueError("no slot candidates")
    return {"baseline_sha256":EXPECTED,"body_rva":hex(start),
            "candidate_calls":rows,"status":"unclassified; no patch authorized"}
if __name__=="__main__":
    print(json.dumps(inspect(),indent=2))
