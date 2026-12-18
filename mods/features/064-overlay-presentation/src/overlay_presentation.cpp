// Display-only half of the 40ee90 overlay, based on the matched
// Rva0040EE90OwnerUpdate.cpp. The stock update runs on ordinary ticks.
#ifndef OVERLAY_MARKER
#error OVERLAY_MARKER must be the checked VA of the native draw marker
#endif

struct OverlayOwner {
    unsigned char beforeCountdown[0x10c];
    int countdown;
    unsigned char beforeFade[0x11c-0x110];
    unsigned fadeBits;
    unsigned record[6];
};

typedef char ConfirmRecordOffset[sizeof(OverlayOwner)==0x138 ? 1 : -1];

static volatile unsigned markerAddress=OVERLAY_MARKER;

static unsigned alphaByte(unsigned bits) {
    // x86 IEEE binary32. Reject negatives, NaN and infinity.
    if(!bits || bits>=0x7f800000u) return 0;
    if(bits>=0x3f800000u) return 255;
    const unsigned exponent=bits>>23;
    if(exponent<119) return 0;
    // 24-bit significand times 255 fits in unsigned 32 bits.
    return (((bits & 0x7fffffu) | 0x800000u)*255u) >> (150-exponent);
}

extern "C" __declspec(dllexport) unsigned __cdecl overlay_presentation(OverlayOwner *owner) {
    if(*reinterpret_cast<volatile unsigned char *>(markerAddress)!=1) return 0;
    if(!owner || !owner->record[0] || owner->record[5]!=1) return 1;
    const unsigned fade=alphaByte(owner->fadeBits);
    if(fade || (owner->fadeBits>0 && owner->fadeBits<0x7f800000u && owner->countdown>0)) {
        const unsigned alpha=owner->countdown>0 ? 255u : fade;
        const unsigned color=(alpha<<24)|0xffffffu;
        // VC7.1 has no free-function __thiscall pointer syntax.
        // The native helper pops its three arguments (RET 12).
        __asm {
            push color
            push 1
            mov ecx, owner
            push ecx
            add ecx, 120h
            mov eax, 80e2f0h
            call eax
        }
    }
    return 1;
}
