"""Run compiled cadence detours through the analyzer with synthetic x86 imports."""
import json
import argparse
import re
import struct
from pathlib import Path

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBP,
                               UC_X86_REG_EBX, UC_X86_REG_EDI, UC_X86_REG_EIP,
                               UC_X86_REG_ESI, UC_X86_REG_ESP)

from cadence_analyze import analyze


def verify(executable, capture_probe=False):
    with pefile.PE(str(executable)) as image:
        base = image.OPTIONAL_HEADER.ImageBase
        size = image.OPTIONAL_HEADER.SizeOfImage
        mapped = image.get_memory_mapped_image()
    cpu = Uc(UC_ARCH_X86, UC_MODE_32)
    cpu.mem_map(base, (size+4095)&~4095)
    cpu.mem_write(base, mapped)
    cpu.mem_map(0, 4096)  # synthetic TEB, including LastErrorValue
    memory, stack, callbacks = 0x200000, 0x201000, 0x202000
    cpu.mem_map(memory, 3*4096)
    cpu.mem_write(memory, b"fixture.jsonl\0")
    path, file_handle = memory, memory+0x100
    lines = []
    time, thread = 0, 19
    skip_intro = False
    cpu.mem_write(memory+0x200, b"1\0")

    def write_word(address, word):
        cpu.mem_write(address, struct.pack("<I", word))

    def read_word(address):
        return struct.unpack("<I", cpu.mem_read(address,4))[0]

    def read_string(address):
        data = bytearray()
        for i in range(512):
            byte = cpu.mem_read(address+i,1)
            if not byte[0]:
                return data.decode("ascii")
            data.extend(byte)
        raise AssertionError("unterminated payload format")

    names = {
        0x01358eb4: ("qpc", 4), 0x01358eb8: ("qpf", 4), 0x01358d7c: ("tid", 0),
        0x013593fc: ("env", 0), 0x013593bc: ("open", 0),
        0x013593c0: ("print", 0), 0x013593a8: ("flush", 0),
    }
    mock = {}
    for i, (iat, (name, pop)) in enumerate(names.items()):
        address = callbacks+i*16
        write_word(iat, address)
        mock[address] = name
        cpu.mem_write(address, b"\xc2"+struct.pack("<H",pop) if pop else b"\xc3")

    def intercept(machine, address, *_):
        nonlocal time
        if address not in mock:
            return
        args = machine.reg_read(UC_X86_REG_ESP)+4
        name = mock[address]
        result = 1
        if name in ("qpc", "qpf"):
            time += 10
            machine.mem_write(read_word(args), struct.pack("<Q", time if name=="qpc" else 1000000))
        elif name == "tid":
            result = thread
        elif name == "env":
            name = read_string(read_word(args))
            assert name in ("BFME_CADENCE_PATH", "BFME_MODERN_SKIP_INTRO", "BFME_D3D9_CAPTURE_PROBE")
            if name == "BFME_CADENCE_PATH":
                result = path
            else:
                enabled = skip_intro if name == "BFME_MODERN_SKIP_INTRO" else capture_probe
                result = memory+0x200 if enabled else 0
        elif name == "open":
            assert read_word(args) == path
            result = file_handle
        elif name == "print":
            assert read_word(args) == file_handle
            fmt = read_string(read_word(args+4))
            values = []
            offset = args+8
            for field in re.findall(r"%I64u|%u|%s", fmt):
                width = 8 if field=="%I64u" else 4
                value = int.from_bytes(machine.mem_read(offset,width), "little")
                values.append(read_string(value) if field=="%s" else value)
                offset += width
            lines.append(fmt.replace("%I64u","%u") % tuple(values))
        elif name == "flush":
            assert read_word(args) == file_handle
            result = 0
        machine.reg_write(UC_X86_REG_EAX, result)

    cpu.hook_add(UC_HOOK_CODE, intercept, begin=callbacks, end=callbacks+4095)
    # Mock End_Scene's device-dependent body around the original Present
    # dispatch. Both installed observer pairs and Present's CALL stay live.
    entry = 0x908fe0
    prefix = bytes.fromhex("5333dba134053401")  # push ebx; xor ebx,ebx; load device
    for target in (0x909005,0x909039,0x9090ec,0x90921c):
        prefix += b"\xe8"+struct.pack("<i",target-(entry+len(prefix)+5))
    cpu.mem_write(base+entry, prefix+bytes.fromhex("5bb880400300c3"))
    cpu.mem_write(base+0x90901d, b"\x5e\xc3")  # pop esi; ret
    cpu.mem_write(base+0x9090f2, b"\xc3")
    cpu.mem_write(base+0x909221, b"\xc3")
    cpu.mem_write(base+0x90904e, b"\xc3")
    device, vtable, present = memory+0x300, memory+0x400, callbacks+0x100
    write_word(0x1340534,device)
    write_word(device,vtable)
    write_word(vtable+0x44,present)
    device_end = callbacks+0x120
    write_word(vtable+0xa8,device_end)
    cpu.mem_write(device_end, bytes.fromhex("31c0c20400"))
    failed_device_end = callbacks+0x130
    cpu.mem_write(failed_device_end, bytes.fromhex("b868087688c20400"))
    cpu.mem_write(present, bytes.fromhex("b868087688c21400"))
    # Exercise the actual compiled ABI at the installed pre-Present hook.
    # COM objects carry explicit references. The stock Present must see zero.
    back, target, chain = memory+0x900, memory+0x910, memory+0x920
    surface_table, chain_table = memory+0xa00, memory+0xb00
    references = dict.fromkeys((back,target,chain),0)
    copies = []
    calls = {}
    for obj, table in ((back,surface_table),(target,surface_table),(chain,chain_table)):
        write_word(obj,table)

    def bind(table, slot, name, words):
        address = callbacks+0x300+len(calls)*16
        calls[address] = name
        write_word(table+slot*4,address)
        cpu.mem_write(address,b"\xc2"+struct.pack("<H",words*4))

    bind(vtable,3,"cooperative",1)
    bind(vtable,14,"chain",3)
    bind(vtable,18,"back",5)
    bind(vtable,28,"create",9)
    bind(vtable,34,"copy",6)
    bind(vtable,38,"get_target",3)
    bind(surface_table,12,"desc",2)
    bind(surface_table,2,"release",1)
    bind(chain_table,9,"params",2)
    bind(chain_table,2,"release",1)

    def com(machine,address,*_):
        if address==present:
            assert not any(references.values()), references
            return
        if address not in calls:
            return
        sp=machine.reg_read(UC_X86_REG_ESP)+4
        word=lambda index: read_word(sp+4*index)
        method=calls[address]
        result=0
        if method=="release":
            obj=word(0)
            assert references[obj]>0
            references[obj]-=1
            result=references[obj]
        elif method in ("chain","back","create","get_target"):
            obj,out={
                "chain":(chain,2),"back":(back,4),"create":(target,7),"get_target":(back,2)
            }[method]
            references[obj]+=1
            write_word(word(out),obj)
        elif method=="desc":
            cpu.mem_write(word(1),struct.pack("<8I",21,1,1,0,0,0,1280,720))
        elif method=="params":
            cpu.mem_write(word(1),struct.pack("<14I",1280,720,21,1,0,0,1,0,1,0,0,0,0,0))
        elif method=="copy":
            assert word(1)==back and word(3)==target
            assert references[back] and references[target]
            copies.append((word(1),word(3)))
        machine.reg_write(UC_X86_REG_EAX,result)

    cpu.hook_add(UC_HOOK_CODE,com,begin=present,end=callbacks+0x3ff)
    alternate_device = device+4
    write_word(alternate_device,vtable)
    switch_device = False

    def change_device(machine, address, *_):
        if switch_device:
            write_word(0x1340534,alternate_device)

    cpu.hook_add(UC_HOOK_CODE, change_device, begin=base+0x909039, end=base+0x909039)
    native_clock, native_sleep = callbacks+0x200, callbacks+0x210
    clock_samples = iter((119, 120))
    sleeps = []

    def limiter_imports(machine, address, *_):
        if address == native_clock:
            machine.reg_write(UC_X86_REG_EAX, next(clock_samples))
        if address == native_sleep:
            assert read_word(machine.reg_read(UC_X86_REG_ESP)+4) == 0
            sleeps.append(address)

    cpu.hook_add(UC_HOOK_CODE, limiter_imports, begin=native_clock, end=native_sleep)
    cpu.mem_write(native_clock, b"\xc3")
    cpu.mem_write(native_sleep, b"\xc2\x04\x00")
    write_word(0x1358f30, native_sleep)
    clock_thunk = base+0x481e4
    cpu.mem_write(clock_thunk, b"\xe9"+struct.pack("<i",native_clock-clock_thunk-5))
    for address in (0x012F0898, 0x012F1464, 0x012F7714):
        write_word(address, 0)

    def run(start, stop):
        sp = stack+0xf00
        cpu.reg_write(UC_X86_REG_ESP, sp)
        cpu.reg_write(UC_X86_REG_EBP, stack+0xe00)
        cpu.reg_write(UC_X86_REG_EBX, memory)
        write_word(sp, 1)
        cpu.emu_start(base+start, base+stop, count=200000)
        assert cpu.reg_read(UC_X86_REG_EIP) == base+stop

    for enabled in (False, True):
        skip_intro = enabled
        cpu.reg_write(UC_X86_REG_EAX, 0x12345601)
        run(0x432822, 0x43292d if enabled else 0x43282a)
        assert cpu.reg_read(UC_X86_REG_EAX) == (0x12345600 if enabled else 0x12345601)

    for update in range(128):
        time += 33333
        write_word(0x0133f434, update)
        if update == 2:
            run(0x8fd893, 0x8fd8a4)  # outside the update
        run(0x6bc2b, 0x6bc36)
        if update == 4:
            run(0x6eb500, 0x6eb507)
            view, camera = memory+0x500, memory+0x700
            write_word(view+0x104,camera)
            write_word(camera,0x113c668)
            write_word(camera+0x18,0x3f800000)
            cpu.reg_write(UC_X86_REG_ESI, view)
            cpu.reg_write(UC_X86_REG_EAX, 0)
            run(0x74260e,0x742647)
        if update == 3:
            thread = 20
        write_word(0x134b280, 1 if update == 1 else 0)  # Reject browser-active capture.
        switch_device = update == 5
        write_word(vtable+0xa8, failed_device_end if update == 4 else device_end)
        run(0x8fd893, 0x8fd8a4)
        write_word(0x1340534,device)
        switch_device = False
        thread = 19
        if update == 4:
            run(0x6eb67b, 0x6eb680)
        run(0x6bc39, 0x6bd3c)
        if update == 4:
            write_word(0x012ed518, 100)
            cpu.reg_write(UC_X86_REG_EDI, 110)
            cpu.reg_write(UC_X86_REG_ESI, 20)
            run(0x6bf4a, 0x6bf71)
            assert len(sleeps) == 2 and read_word(0x012ed518) == 120
            assert cpu.reg_read(UC_X86_REG_EDI) == 120
            assert cpu.reg_read(UC_X86_REG_ESI) == 20
            assert cpu.reg_read(UC_X86_REG_ESP) == stack+0xf00
        if update == 5:
            cpu.reg_write(UC_X86_REG_EDI, 125)
            run(0x6bf6b, 0x6bf71)  # bypassed wait
            assert read_word(0x012ed518) == 125 and len(sleeps) == 2

    report = analyze(lines)
    diagnostic = report["render_diagnostic"]
    assert report["samples"] == 128 and report["update_thread"] == 19
    assert report["end_scene_span"]["samples"] == 126
    assert diagnostic["status"] == "samples_received" and diagnostic["payload"] == "Original-Plus-1.0"
    health = diagnostic["health"]
    assert diagnostic["hooks_installed"]
    assert health["pre"] == health["post"] == 129
    assert health["inactive"] == health["outside_update"] == health["wrong_thread"] == 2
    assert health["paired"] == health["stored"] == health["emitted"] == 126
    assert health["present_pre"] == health["present_post"] == 128
    assert health["present_rejected"] == 4 and health["present_emitted"] == 126
    assert report["present_span"]["samples"] == 126
    assert report["present_span"]["hresults"] == {"0x88760868": 126}
    assert report["present_span"]["durations_ms"]["p50"] == 0.01
    assert report["present_span"]["end_scene_without_present_ms"]["p50"] == 0.04
    assert health["through_seq"] == 128
    assert report["render_stages"]["display_draw_span"]["samples"] == 1
    assert report["render_stages"]["cleanup_span"]["samples"] == 126
    assert report["camera_pose"]["samples"] == 1
    assert report["render_stage_health"]["draw_pre"] == 1
    assert report["render_stage_health"]["draw_post"] == 1
    assert report["render_stage_health"]["camera_emitted"] == 1
    assert report["limiter_wait_span"] == {
        "samples":1, "durations_ms":{"p50":0.01,"p95":0.01,"p99":0.01,"max":0.01},
    }
    device_results = [json.loads(line) for line in lines if '"device_end_scene"' in line]
    assert report["device_end_scene"] == {"hresults":{"0x00000000":125, "0x88760868":1}, "matched_present":125}
    assert len(device_results) == 126
    assert sum(r["hresult"] == 0 and r["matched_present"] == 1 for r in device_results) == 124
    captures = [json.loads(line) for line in lines if '"native_replay_capture"' in line]
    assert len(copies)==len(captures)==int(capture_probe)
    if capture_probe:
        assert captures == [dict(ev="native_replay_capture",seq=3,thread=19,stamp=2,result=2)]
    assert not any(references.values())
    print("Compiled cadence payload: 126 reported End_Scene spans; context exclusions accounted for.")


def verify_overlay(executable):
    """Run the actual linked source split through the installed entry."""
    from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_EFLAGS, UC_X86_REG_EDX

    with pefile.PE(str(executable)) as pe:
        base=pe.OPTIONAL_HEADER.ImageBase
        mapped=pe.get_memory_mapped_image()
        size=pe.OPTIONAL_HEADER.SizeOfImage
        entry=0x40ee90
        target=entry+5+struct.unpack("<i",pe.get_data(entry+1,4))[0]
        gate=pe.get_data(target,10)
        assert gate[:3]==bytes.fromhex("9c803d")
        marker=struct.unpack_from("<I",gate,3)[0]
        assert pe.get_data(marker-base,1)==bytes(1)

    for mode, countdown, fade, key, expected in (
            (0,3,0x3f000000,1,None),(2,3,0x3f000000,1,None),
            (1,3,0x3f000000,1,0xffffffff),(1,0,0x3f000000,1,0x7fffffff),
            (1,0,0x7fc00000,1,None),(1,1,0x3f000000,2,None)):
        cpu=Uc(UC_ARCH_X86, UC_MODE_32)
        cpu.mem_map(base,(size+4095)&~4095)
        cpu.mem_write(base,mapped)
        cpu.mem_map(0,4096)
        owner, stack, returned=0x200000,0x201000,0x202000
        cpu.mem_map(owner,3*4096)
        cpu.mem_write(marker,bytes([mode]))
        cpu.mem_write(owner+0x10c,struct.pack("<i",countdown))
        cpu.mem_write(owner+0x11c,struct.pack("<III",fade,1,0))
        cpu.mem_write(owner+0x134,struct.pack("<I",key))
        before=bytes(cpu.mem_read(owner,0x138))
        helper=base+0x40e2f0
        cpu.mem_write(helper,bytes.fromhex("c20c00"))
        called=[]

        def draw(machine,address,*_):
            sp=machine.reg_read(UC_X86_REG_ESP)
            this=machine.reg_read(UC_X86_REG_ECX)
            args=struct.unpack("<III",machine.mem_read(sp+4,12))
            called.append((this,args))
            machine.reg_write(UC_X86_REG_EAX,0xabc00000)
            machine.mem_write(0x34,bytes.fromhex("efbeadde"))

        cpu.hook_add(UC_HOOK_CODE,draw,begin=helper,end=helper)
        sp=stack+0x800
        cpu.mem_write(sp,struct.pack("<I",returned))
        cpu.mem_write(0x34,bytes.fromhex("efcdab00"))
        regs={UC_X86_REG_ESP:sp,UC_X86_REG_ECX:owner,UC_X86_REG_EAX:11,
              UC_X86_REG_EDX:22,UC_X86_REG_EFLAGS:0x647}
        for reg,value in regs.items():
            cpu.reg_write(reg,value)
        stop=returned if mode==1 else base+entry+9
        cpu.emu_start(base+entry,stop,count=2000)
        assert cpu.reg_read(UC_X86_REG_EIP)==stop
        assert bytes(cpu.mem_read(owner,0x138))==before
        assert bytes(cpu.mem_read(0x34,4))==bytes.fromhex("efcdab00")
        assert called==([] if expected is None else [(owner+0x120,(owner,1,expected))])
        if mode==1:
            for reg,value in regs.items():
                assert cpu.reg_read(reg)==value+(4 if reg==UC_X86_REG_ESP else 0)
    print("Compiled overlay: stock continuation and read-only marked draw ABI verified.")


def verify_unified_profile(executable):
    """Execute the actual ANSI/wide profile leaf detours for BFME-Original-1."""
    from unicorn.x86_const import UC_X86_REG_EDX

    with pefile.PE(str(executable)) as pe:
        base = pe.OPTIONAL_HEADER.ImageBase
        mapped = pe.get_memory_mapped_image()
        size = pe.OPTIONAL_HEADER.SizeOfImage
    for site, displacement, field, leaf in (
            (0x85D86, 9, UC_X86_REG_EDX, b"BFME-Original-1\0"),
            (0x85E68, 8, None, "BFME-Original-1\0".encode("utf-16le"))):
        cpu = Uc(UC_ARCH_X86, UC_MODE_32)
        cpu.mem_map(base, (size + 4095) & ~4095)
        cpu.mem_write(base, mapped)
        stack = 0x200000
        cpu.mem_map(stack, 4096)
        cpu.reg_write(UC_X86_REG_ESP, stack + 0x800)
        cpu.emu_start(base + site, base + site + displacement, count=100)
        assert cpu.reg_read(UC_X86_REG_EIP) == base + site + displacement
        output = cpu.reg_read(field) if field else struct.unpack("<I", cpu.mem_read(stack + 0x7FC, 4))[0]
        assert bytes(cpu.mem_read(output, len(leaf))) == leaf
    print("Installed ANSI and Unicode profile hooks select the BFME-Original-1 leaf.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    executable = parser.parse_args().executable
    verify(executable)
    verify(executable, capture_probe=True)
    verify_overlay(executable)
    verify_unified_profile(executable)
