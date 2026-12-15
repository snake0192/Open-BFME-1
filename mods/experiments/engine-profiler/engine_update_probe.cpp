// Opt-in probe for the normal-return path of GameEngine::execute -> update.
// No CRT startup: use explicit placement-free storage and lazy reset.
// The existing mod shim preserves integer registers and flags; selected
// sites are immediately before/after a void thiscall, not inside FP code.
#include "profile_core.h"
using namespace bfme_profile;
struct FILE;
typedef int (__stdcall *Counter)(Tick *);
typedef unsigned (__stdcall *ThreadId)();
typedef char *(__cdecl *GetEnv)(const char *);
typedef FILE *(__cdecl *Open)(const char *,const char *);
typedef int (__cdecl *Print)(FILE *,const char *,...);
typedef int (__cdecl *Flush)(FILE *);
#define qpc (*(Counter *)0x01358eb4)
#define qpf (*(Counter *)0x01358eb8)
#define tid (*(ThreadId *)0x01358d7c)
#define env (*(GetEnv *)0x013593fc)
#define open_file (*(Open *)0x013593bc)
#define print_file (*(Print *)0x013593c0)
#define flush_file (*(Flush *)0x013593a8)
// Avoid static C++ constructor in the freestanding payload. A local
// Window is constructed once per measurement batch in explicitly aligned
// raw storage, without runtime allocation.
inline void *operator new(unsigned int, void *p) { return p; }
inline void operator delete(void *, void *) {}
static union { Tick align; unsigned char bytes[sizeof(Window)]; } storage;
static Window *window;
static FILE *out;
static unsigned owner;
static unsigned count;
static unsigned state; // 0 uninitialized, 1 active, 2 permanently stopped
static bool pending;
static Tick frequency;
static void stop_probe() {
    state=2;
    if(out) {
        print_file(out,"{\"ev\":\"stop\",\"why\":\"invalid thread, clock or unmatched scope\"}\n");
        flush_file(out);
    }
}
extern "C" __declspec(dllexport) void __cdecl profile_update_begin() {
    if(state==2) return;
    if(!state) {
        const char *path=env("BFME_ENGINE_PROFILE_PATH");
        if(!path || !*path) { state=2; return; }
        owner=tid();
        if(!qpf(&frequency) || !frequency) {state=2;return;}
        out=open_file(path,"a");
        if(!out) {state=2;return;}
        window=new(storage.bytes) Window;
        print_file(out,"{\"ev\":\"open\",\"zone\":\"engine_update\",\"qfreq\":\"%I64u\"}\n",frequency);
        flush_file(out);
        state=1;
    }
    if(tid()!=owner || pending) {stop_probe();return;}
    Tick now;
    if(!qpc(&now) || !window->begin(0,now)) {stop_probe();return;}
    pending=true;
}
extern "C" __declspec(dllexport) void __cdecl profile_update_end() {
    if(state!=1) return;
    Tick now;
    if(tid()!=owner || !pending || !qpc(&now) || !window->end(0,now)) {stop_probe();return;}
    pending=false;
    if(++count<128) return;
    Stats s;
    if(!window->snapshot(0,s)) {stop_probe();return;}
    print_file(out,"{\"ev\":\"batch\",\"calls\":\"%I64u\",\"inclusive\":\"%I64u\",\"exclusive\":\"%I64u\",\"peak\":\"%I64u\"}\n",
        s.calls,s.inclusive,s.exclusive,s.peak);
    flush_file(out);
    window->reset();
    count=0;
}
