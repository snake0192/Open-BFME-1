"""Verify counter publication and D3D9 entry evidence against pinned BFME 1.03."""
import struct
import pefile

from inspect_phase_boundaries import pinned_image

# Getter RVA, current VA, published VA, publication store RVA and opcode.
COUNTERS = {
    "matrix_changes": (0x902440, 0x134054c, 0x1340598, 0x9023d1, "a3"),
    "vertex_buffer_changes": (0x902460, 0x1340554, 0x13405a0, 0x9023e7, "8915"),
    "texture_changes": (0x902490, 0x1340560, 0x13405ac, 0x902409, "8915"),
    "render_state_changes": (0x9024a0, 0x1340564, 0x13405b0, 0x902415, "a3"),
    "device_calls": (0x9024c0, 0x1340594, 0x13405b8, 0x902425, "8915"),
    "draw_calls": (0x9024d0, 0x134056c, 0x13405bc, 0x90242b, "a3"),
}
PUBLISH_BEGIN, PUBLISH_RETURN = 0x9023c0, 0x902430


def verify(image):
    def expect(rva, expected):
        if image.get_data(rva,len(expected)) != expected:
            raise ValueError(f"unexpected instructions or data at RVA {rva:#x}")

    if image.FILE_HEADER.Machine!=0x14c or image.OPTIONAL_HEADER.Magic!=0x10b:
        raise ValueError("expected x86 PE32")
    for getter, _, published, store, opcode in COUNTERS.values():
        address=struct.pack("<I",published)
        expect(getter,b"\xa1"+address+b"\xc3")
        expect(store,bytes.fromhex(opcode)+address)
    expect(0x937f5b,bytes.fromhex("e960a4fcff"))
    expect(PUBLISH_RETURN,b"\xc3")
    expect(0x8fd8ad,bytes.fromhex("e83ea60300"))
    expect(0x909039,bytes.fromhex("a1340534018b105353535350ff5244"))
    expect(0x9090ec,bytes.fromhex("8b0d201134013bcb66891d1811340166891d1a113401"))
    expect(0xd3a4d8,b"D3D9.DLL\0")
    expect(0xd3a4c8,b"Direct3DCreate9\0")
    expect(0x90ad08,bytes.fromhex("68d8a41301ff15788e3501"))
    expect(0x90ad1c,bytes.fromhex("68c8a4130150ff15d88d3501"))
    image.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
    imports = {entry.address: entry.name for dll in image.DIRECTORY_ENTRY_IMPORT for entry in dll.imports}
    if imports.get(0x1358e78)!=b"LoadLibraryA" or imports.get(0x1358dd8)!=b"GetProcAddress":
        raise ValueError("unexpected graphics loader imports")


def read_published_counters(read_u32):
    """Read on the owner thread after verified publication for this frame."""
    return {name:read_u32(fields[2]) for name,fields in COUNTERS.items()}


if __name__ == "__main__":
    with pinned_image() as image:
        verify(image)
        for name,(getter,current,published,store,_) in COUNTERS.items():
            print(f"{name}: getter RVA {getter:#x}, current VA {current:#x}, "
                  f"published VA {published:#x}, store RVA {store:#x}")
        print("Verified x86 PE32 D3D9 loader, conditional Present and cleanup entry.")
