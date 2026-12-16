"""Reconstruct all permitted differences from a trusted control and its build log."""
from pathlib import Path
import re
import sys

import pefile
import display_update_gates as display
import limiter_bridge as limiter
import render_update_gate as scene


def verify(control, candidate, log):
    image = bytearray(Path(control).read_bytes())
    pe = pefile.PE(data=bytes(image), fast_load=True)
    section, = [s for s in pe.sections if s.Name.rstrip(b'\0') == b'.bfmemod']
    start = section.VirtualAddress
    used, = re.findall(r'cave used (\d+)/65536\)', Path(log).read_text())
    cursor = start + int(used)
    if pe.OPTIONAL_HEADER.ImageBase != display.BASE or not 64 <= int(used) < 65536:
        raise ValueError('invalid control layout')

    def replace(rva, before, after):
        offset = pe.get_offset_from_rva(rva)
        if len(before) != len(after) or image[offset:offset+len(before)] != before:
            raise ValueError(f'unexpected control bytes at {rva:#x}')
        image[offset:offset+len(after)] = after

    def append(make):
        nonlocal cursor
        addr = (cursor + 15) & ~15
        blob = make(addr)
        cursor = addr + len(blob)
        if cursor > start + section.SizeOfRawData:
            raise ValueError('payload exceeds control section')
        replace(addr, bytes(len(blob)), blob)
        return addr

    marker = display.BASE + append(lambda _: bytes(1))
    stub = append(lambda a: scene.gate(a, marker))
    replace(scene.SITE, scene.ORIGINAL, scene.entry_jump(stub))
    slot = display.BASE + append(lambda _: bytes(4))
    bridge = append(lambda a: limiter.bridge(a, slot))
    replace(limiter.SITE, limiter.ORIGINAL, limiter.entry(bridge))
    for site, original in sorted(display.REGIONS.items()):
        gate = append(lambda a: display.gate(site, a, marker, original))
        replace(site, original, display.entry(site, gate))
    if Path(candidate).read_bytes() != image:
        raise ValueError('unexpected changes outside or inside dormant allocations')
    print('PASS: full candidate matches expected control plus dormant gates')


if __name__ == '__main__':
    verify(*sys.argv[1:])
