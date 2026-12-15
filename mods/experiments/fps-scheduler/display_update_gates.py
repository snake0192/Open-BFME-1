"""Offline code generation only. Both guarded regions have no stack arguments.
Camera region includes adjacent Rva00755C80; particle draw is not touched.
The skip paths remain experimental; downstream state safety is unproven.
"""
import struct
BASE=0x400000
CAMERA=0x6eb54e
PARTICLE=0x6eb55d
REGIONS={
 CAMERA: bytes.fromhex("8b068bceff9080000000e8436393ff"),
 PARTICLE: bytes.fromhex("8b0dbc642f018b11ff5214"),
}
def jump(src,dst):
    return b"\xe9"+struct.pack("<i",dst-src-5)
def entry(site,stub):
    return jump(site,stub)+b"\x90"*(len(REGIONS[site])-5)
def gate(site,stub,flag_va,original):
    if site not in REGIONS or original!=REGIONS[site]:
        raise ValueError("unexpected display update region")
    if not 0<=flag_va<=0xffffffff: raise ValueError("invalid flag")
    # Restore flags and replay instructions for every marker except exact 1.
    # Camera's last direct call is relocated, including its original ILT target.
    body=bytearray(original)
    if site==CAMERA:
        target=site+len(body)+struct.unpack("<i",body[-4:])[0]
        body[-4:]=struct.pack("<i",target-(stub+11+len(body)))
    normal=b"\x9d"+bytes(body)
    normal+=jump(stub+10+len(normal),site+len(original))
    skip=b"\x9d"+jump(stub+10+len(normal)+1,site+len(original))
    return b"\x9c\x80\x3d"+struct.pack("<I",flag_va)+b"\x01\x74"+bytes([len(normal)])+normal+skip
