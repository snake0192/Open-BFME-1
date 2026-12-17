// Read-only cadence observer. No scheduler commands executed in game.
// Fixed-width integer samples; offline analysis runs the tested scheduler.
// Same normal-return hook as 058, never installed together with it.
struct FILE;
typedef unsigned long long Tick;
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
#define logic (*(unsigned char **)0x012F0898)
#define client (*(unsigned char **)0x012F1464)
#define network (*(void **)0x012F7714)
#define anim (*(unsigned *)0x0133F420)
#define frame_stamp (*(unsigned *)0x0133F434)
struct Sample {
    Tick time, begin, end;
    unsigned seq, mode, f, cf, phase, animation, advance, net;
};
struct RenderEndSpan {
    Tick begin, end;
    unsigned stamp, flip, returnEax, valid;
};
static Sample samples[128];
static RenderEndSpan renderEnds[128];
static unsigned count, seq, owner, state;
static Tick last, frequency;
static FILE *out;
static Tick updateStarted;
static unsigned updateThread, updatePending, updateFault, renderPending;

extern "C" __declspec(dllexport) void __cdecl cadence_render_end_begin(unsigned flip) {
    if(state!=1 || !updatePending || updateFault || tid()!=owner) return;
    RenderEndSpan &span=renderEnds[count];
    // 2 marks a nested scope. Discard both samples until the next update.
    if(renderPending) {renderPending=2;return;}
    if(span.valid) return;
    span.stamp=frame_stamp;
    span.flip=flip;
    renderPending=qpc(&span.begin)!=0;
}

extern "C" __declspec(dllexport) void __cdecl cadence_render_end_sample(unsigned eax) {
    if(state!=1 || renderPending!=1 || tid()!=owner) return;
    renderPending=0;
    RenderEndSpan &span=renderEnds[count];
    if(span.stamp!=frame_stamp || !qpc(&span.end) || span.end<span.begin) return;
    span.returnEax=eax;
    span.valid=1;
}

extern "C" __declspec(dllexport) void __cdecl cadence_begin() {
    if(state==2 || updateFault) return;
    if(updatePending || !qpc(&updateStarted)) {updateFault=1;return;}
    updateThread=tid();
    renderPending=0;
    renderEnds[count].valid=0;
    updatePending=1;
}

extern "C" __declspec(dllexport) void __cdecl cadence_sample() {
    if(state==2 || updateFault) return;
    Tick updateEnded;
    if(!updatePending || tid()!=updateThread || !qpc(&updateEnded) ||
       updateEnded<updateStarted) {updateFault=1;return;}
    updatePending=0;
    renderPending=0;
    if(!state) {
        const char *path=env("BFME_CADENCE_PATH");
        if(!path || !*path || !qpf(&frequency) || !frequency) {state=2;return;}
        owner=tid();
        out=open_file(path,"a");
        if(!out) {state=2;return;}
        print_file(out,"{\"ev\":\"open\",\"schema\":1,\"qfreq\":\"%I64u\"}\n",frequency);
        flush_file(out);state=1;
    }
    Tick now;
    if(tid()!=owner || !qpc(&now) || (seq && now<last) || seq==0xffffffffu) {
        state=2;return;
    }
    last=now;
    Sample &s=samples[count++];
    s.begin=updateStarted;s.end=updateEnded;s.time=now;s.seq=++seq;
    unsigned char *l=logic,*c=client;
    s.mode=l?*(unsigned *)(l+0x10c):0xffffffffu;
    s.f=l?*(unsigned *)(l+0x3c):0xffffffffu;
    s.cf=c?*(unsigned *)(c+0x0c):0xffffffffu;
    s.phase=l?*(unsigned *)(l+0x168):0xffffffffu;
    s.animation=anim;
    s.advance=c?(unsigned)c[0xc4]:0xffffffffu;
    s.net=network?1u:0u;
    if(count<128) return;
    for(unsigned i=0;i<count;++i) {
        const Sample &v=samples[i];
        if(print_file(out,"{\"ev\":\"update_span\",\"begin\":\"%I64u\",\"end\":\"%I64u\",\"thread\":%u}\n",
                      v.begin,v.end,updateThread)<0) {state=2;return;}
        if(print_file(out,"{\"ev\":\"tick\",\"q\":\"%I64u\",\"seq\":%u,\"mode\":%u,\"f\":%u,\"cf\":%u,\"phase\":%u,\"anim\":%u,\"advance\":%u,\"net\":%u}\n",
            v.time,v.seq,v.mode,v.f,v.cf,v.phase,v.animation,v.advance,v.net)<0) {state=2;return;}
        const RenderEndSpan &r=renderEnds[i];
        if(r.valid && print_file(out,
            "{\"ev\":\"end_scene_span\",\"seq\":%u,\"thread\":%u,\"begin\":\"%I64u\",\"end\":\"%I64u\",\"stamp\":%u,\"flip_arg\":%u,\"return_eax\":%u}\n",
            v.seq,owner,r.begin,r.end,r.stamp,r.flip,r.returnEax)<0) {state=2;return;}
    }
    if(flush_file(out)!=0) {state=2;return;}
    count=0;
}
