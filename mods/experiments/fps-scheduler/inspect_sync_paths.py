"""Pin known PE32 clock paths. The executable is read and hashed, never patched."""
import struct
from inspect_phase_boundaries import pinned_image

SYNC_RVA = 0x8fd310
CALLERS = (0x6f40f4, 0x6f413d, 0x782f61, 0x782fa9, 0x78303e, 0x78304a)
DISPLAY_CLOCK_VA = 0x12f8064
READERS = (0x75b2e0, 0x75c948, 0x76b831, 0x76c2ac, 0x76caf0, 0x76eb10,
           0x76eb51, 0x76ebf8, 0x76eda0, 0x773570, 0x77b589)


def verify(image):
    def expect(rva, data):
        if image.get_data(rva,len(data))!=data:
            raise ValueError(f"clock evidence mismatch at RVA {rva:#x}")
    for site in CALLERS:
        expect(site,b"\xe8"+struct.pack("<i",SYNC_RVA-site-5))
    address=struct.pack("<I",DISPLAY_CLOCK_VA)
    for site in (0x6f40ef,0x6f4138):
        expect(site,b"\xa3"+address)
    for site in READERS:
        prefix=b"\x8b\x15" if site in READERS[-2:] else b"\xa1"
        expect(site,prefix+address)
    expect(SYNC_RVA,bytes.fromhex("a120f433018b4c2404a324f43301890d20f43301c3"))
    if image.OPTIONAL_HEADER.SizeOfStackReserve!=1048576:
        raise ValueError("unexpected stack reserve")


if __name__=="__main__":
    with pinned_image() as image:
        verify(image)
        print("Sync call RVAs:",", ".join(hex(site) for site in CALLERS))
        print("Direct display clock reader RVAs:",", ".join(hex(site) for site in READERS))
        print("Two display clock stores verified. ImageBase 0x400000, stack reserve 1 MiB.")
