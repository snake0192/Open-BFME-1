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

# Outer draw is NOT a valid extra-pass entry: it owns tracks and W3D time.
# Record its calls and global references to distinguish it from the inner pass.
print("Outer draw evidence (tracks and animation clock):")
start,size=0x6f3fc0,1184
outer=list(cs.disasm(pe.get_data(start,size),start))
assert sum(i.size for i in outer)==size
for i in outer:
    if i.mnemonic=="call" or any(o.type==X86_OP_MEM and o.mem.disp in
        (0x12f9d98,0x12f8064,0x12baa2c,0x12bb1cc) for o in i.operands):
        print(f"{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}")
# Inner terrain calls from the previous verified disassembly.
for addr, expected, target in (
    (0x6eb5ad,"e825a295ff",0x71bbc0),
    (0x6eb5c8,"e8372095ff",0x727e00)):
    data=pe.get_data(addr,5)
    assert data==bytes.fromhex(expected)
    call=list(cs.disasm(data,addr))[0]
    thunk=list(cs.disasm(pe.get_data(call.operands[0].imm,5),call.operands[0].imm))[0]
    assert thunk.mnemonic=="jmp" and thunk.operands[0].imm==target
    print(f"PASS: terrain call {addr:#x} -> {target:#x}; safety not established")

# Terrain wrappers mix texture maintenance with interpolation. Do not skip
# entire wrappers: identify the nested state-changing calls first.
for start,size in ((0x71bbc0,572),(0x727e00,684),(0x727a80,708)):
    body=list(cs.disasm(pe.get_data(start,size),start))
    assert sum(i.size for i in body)==size
    print("Terrain body",hex(start),size)
    for i in body:
        if i.mnemonic.startswith("call") or i.mnemonic.startswith("ret"):
            resolved=""
            if i.mnemonic=="call" and i.operands[0].type==X86_OP_IMM:
                dst=i.operands[0].imm
                thunk=list(cs.disasm(pe.get_data(dst,5),dst))
                if thunk and thunk[0].mnemonic=="jmp" and thunk[0].operands[0].type==X86_OP_IMM:
                    dst=thunk[0].operands[0].imm
                resolved=f" resolved={dst:#x}"
            print(f"{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}{resolved}")
# UI calls are not assumed pure draws. Preserve complete instruction context
# in the report above; enumerate indirect calls for later receiver tracing.
print("Inner display indirect call inventory:")
for i in ins:
    if i.mnemonic=="call" and i.operands[0].type!=X86_OP_IMM:
        print(f"{i.address:08x} {i.bytes.hex()} {i.op_str}")

# Check the actual call context before relying on the offline mock ABI.
from terrain_probe import SITES
import struct
for site,(call,thunk,target) in SITES.items():
    setup=bytes.fromhex("8d542420 52 8bcd c744243c00000000")
    assert pe.get_data(site-len(setup),len(setup))==setup
    assert pe.get_data(site,5)==call
    assert site+5+struct.unpack("<i",call[1:])[0]==thunk
    assert pe.get_data(thunk,5)==b"\xe9"+struct.pack("<i",target-thunk-5)
    assert pe.get_data(site+5,5)==bytes.fromhex("8a4535 84c0")
    nested=list(cs.disasm(pe.get_data(target,708),target))
    assert sum(i.size for i in nested)==708
    returns=[i for i in nested if i.mnemonic.startswith("ret")]
    assert returns and all(i.bytes==bytes.fromhex("c20400") for i in returns)
    print(f"Interpolation {site:#x} -> {target:#x}, ECX=EBP, one stack argument, RET 4")
    from capstone import CS_AC_WRITE
    for i in nested:
        if any(o.type==X86_OP_MEM and o.access & CS_AC_WRITE for o in i.operands):
            print(f"explicit write {i.address:#x} {i.mnemonic} {i.op_str}")

from display_paths import report
report(pe, ins)
