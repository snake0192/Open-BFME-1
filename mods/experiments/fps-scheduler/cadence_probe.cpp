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
#define previous_frame_time (*(unsigned *)0x012ed518)
#define frame_stamp (*(unsigned *)0x0133F434)
struct LimiterSpan {
    Tick begin, end;
    unsigned entryElapsed, exitElapsed, limit;
};
struct Sample {
    Tick time, begin, end;
    unsigned seq, mode, f, cf, phase, animation, advance, net;
};
struct RenderEndSpan {
    Tick begin, end, presentBegin, presentEnd;
    unsigned stamp, flip, returnEax, valid, presentState, hresult;
};
static Sample samples[128];
static RenderEndSpan renderEnds[128];
static LimiterSpan waits[128], wait;
static unsigned waitState, waitSequence, waitPrevious;
static unsigned count, seq, owner, state;
static Tick last, frequency;
static FILE *out;
static Tick updateStarted;
static unsigned updateThread, updatePending, updateFault, renderPending;

// The counters can also be hit by a foreign thread. The sample buffer is
// still strictly owner-thread only. Counts wrap at 2^32.
enum CounterIndex {
    Pre, Post, Inactive, WrongThread, OutsideUpdate, Nested, Duplicate,
    BeginClock, UnmatchedPost, MissingPost, StampChanged, EndClock, Paired,
    Stored, Emitted, PresentPre, PresentPost, PresentRejected, PresentEmitted, CounterCount
};
static volatile unsigned health[CounterCount];

static void hit(CounterIndex index) {
    volatile unsigned *slot=&health[index];
    __asm {
        mov eax, slot
        lock inc dword ptr [eax]
    }
}

static bool render_context() {
    if(state!=1) {hit(Inactive);return false;}
    if(tid()!=owner) {hit(WrongThread);return false;}
    if(!updatePending || updateFault) {hit(OutsideUpdate);return false;}
    return true;
}

extern "C" __declspec(dllexport) void __cdecl cadence_render_end_begin(unsigned flip) {
    if(state==2) return;
    hit(Pre);
    if(!render_context()) return;
    RenderEndSpan &span=renderEnds[count];
    // 2 marks a nested scope. Discard both samples until the next update.
    if(renderPending) {renderPending=2;hit(Nested);return;}
    if(span.valid) {hit(Duplicate);return;}
    span.presentState=0;
    span.stamp=frame_stamp;
    span.flip=flip;
    if(!qpc(&span.begin) || span.begin<updateStarted) {hit(BeginClock);return;}
    renderPending=1;
}

extern "C" __declspec(dllexport) void __cdecl cadence_render_end_sample(unsigned eax) {
    if(state==2) return;
    hit(Post);
    if(!render_context()) return;
    if(renderPending!=1) {hit(UnmatchedPost);return;}
    renderPending=0;
    RenderEndSpan &span=renderEnds[count];
    if(span.stamp!=frame_stamp) {hit(StampChanged);return;}
    if(!qpc(&span.end) || span.end<span.begin) {hit(EndClock);return;}
    span.returnEax=eax;
    span.valid=1;
    hit(Paired);
}

extern "C" __declspec(dllexport) unsigned __cdecl modern_intro_gate(unsigned eax) {
    // At the original startup-only test of GlobalData::playIntro. AL is
    // consumed by TEST immediately. The native skip branch sets afterIntro.
    const char *skip=env("BFME_MODERN_SKIP_INTRO");
    return skip && skip[0]=='1' && !skip[1] ? eax & ~255u : eax;
}

extern "C" __declspec(dllexport) void __cdecl cadence_present_begin() {
    if(state!=1) return;
    hit(PresentPre);
    if(tid()!=owner || !updatePending || updateFault || renderPending!=1) {
        hit(PresentRejected);return;
    }
    RenderEndSpan &span=renderEnds[count];
    if(span.presentState || !qpc(&span.presentBegin) || span.presentBegin<span.begin) {
        span.presentState=3;
        hit(PresentRejected);return;
    }
    span.presentState=1;
}

extern "C" __declspec(dllexport) void __cdecl cadence_present_sample(unsigned hresult) {
    if(state!=1) return;
    hit(PresentPost);
    if(tid()!=owner || !updatePending || updateFault || renderPending!=1) {
        hit(PresentRejected);return;
    }
    RenderEndSpan &span=renderEnds[count];
    if(span.presentState!=1 || !qpc(&span.presentEnd) || span.presentEnd<span.presentBegin) {
        span.presentState=3;
        hit(PresentRejected);return;
    }
    span.hresult=hresult;
    span.presentState=2;
}

extern "C" __declspec(dllexport) void __cdecl cadence_wait_begin(unsigned now, unsigned limit) {
    if(state!=1 || tid()!=owner || updatePending || updateFault || !seq) return;
    if(waitState) {waitState=0;return;}
    waitPrevious=previous_frame_time;
    wait.entryElapsed=now-waitPrevious;
    if(!limit || wait.entryElapsed>=limit || !qpc(&wait.begin) || wait.begin<last) return;
    wait.limit=limit;
    waitSequence=seq;
    waitState=1;
}

extern "C" __declspec(dllexport) void __cdecl cadence_wait_end(unsigned now) {
    if(state!=1 || tid()!=owner || updatePending || updateFault || waitState!=1) return;
    waitState=0;
    wait.exitElapsed=now-waitPrevious;
    if(waitSequence!=seq || waitPrevious!=previous_frame_time || wait.exitElapsed<wait.limit ||
       !qpc(&wait.end) || wait.end<wait.begin) return;
    waitState=2;
}

static bool write_health() {
    return print_file(out,
        "{\"ev\":\"end_scene_health\",\"through_seq\":%u,"
        "\"pre\":%u,\"post\":%u,\"inactive\":%u,\"wrong_thread\":%u,"
        "\"outside_update\":%u,\"nested\":%u,\"duplicate\":%u,\"begin_clock\":%u,"
        "\"unmatched_post\":%u,\"missing_post\":%u,\"stamp_changed\":%u,\"end_clock\":%u,"
        "\"paired\":%u,\"stored\":%u,\"emitted\":%u,"
        "\"present_pre\":%u,\"present_post\":%u,\"present_rejected\":%u,\"present_emitted\":%u}\n",
        seq,health[Pre],health[Post],health[Inactive],health[WrongThread],
        health[OutsideUpdate],health[Nested],health[Duplicate],health[BeginClock],
        health[UnmatchedPost],health[MissingPost],health[StampChanged],health[EndClock],
        health[Paired],health[Stored],health[Emitted],
        health[PresentPre],health[PresentPost],health[PresentRejected],health[PresentEmitted])>=0;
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
    if(renderPending==1) hit(MissingPost);
    renderPending=0;
    if(!state) {
        const char *path=env("BFME_CADENCE_PATH");
        if(!path || !*path || !qpf(&frequency) || !frequency) {state=2;return;}
        owner=tid();
        out=open_file(path,"a");
        if(!out) {state=2;return;}
        if(print_file(out,"{\"ev\":\"open\",\"schema\":1,\"payload\":\"0.19-dev\","
                         "\"end_scene_hooks\":true,\"qfreq\":\"%I64u\"}\n",frequency)<0 ||
           !write_health() || flush_file(out)!=0) {state=2;return;}
        state=1;
    }
    Tick now;
    if(tid()!=owner || !qpc(&now) || (seq && now<last) || seq==0xffffffffu) {
        state=2;return;
    }
    last=now;
    if(renderEnds[count].valid) {
        if(renderEnds[count].end>updateEnded) {
            renderEnds[count].valid=0;
            hit(EndClock);
        } else hit(Stored);
    }
    waits[count].limit=0;
    if(waitState==2 && waitSequence==seq && wait.end<=updateStarted) waits[count]=wait;
    waitState=0;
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
        const LimiterSpan &w=waits[i];
        if(w.limit && print_file(out,
            "{\"ev\":\"limiter_wait_span\",\"after_seq\":%u,\"thread\":%u,"
            "\"begin\":\"%I64u\",\"end\":\"%I64u\",\"entry_elapsed_ms\":%u,"
            "\"exit_elapsed_ms\":%u,\"limit_ms\":%u}\n",
            v.seq-1,owner,w.begin,w.end,w.entryElapsed,w.exitElapsed,w.limit)<0) {state=2;return;}
        if(print_file(out,"{\"ev\":\"update_span\",\"begin\":\"%I64u\",\"end\":\"%I64u\",\"thread\":%u}\n",
                      v.begin,v.end,updateThread)<0) {state=2;return;}
        if(print_file(out,"{\"ev\":\"tick\",\"q\":\"%I64u\",\"seq\":%u,\"mode\":%u,\"f\":%u,\"cf\":%u,\"phase\":%u,\"anim\":%u,\"advance\":%u,\"net\":%u}\n",
            v.time,v.seq,v.mode,v.f,v.cf,v.phase,v.animation,v.advance,v.net)<0) {state=2;return;}
        const RenderEndSpan &r=renderEnds[i];
        if(r.valid) {
            if(print_file(out,
            "{\"ev\":\"end_scene_span\",\"seq\":%u,\"thread\":%u,\"begin\":\"%I64u\",\"end\":\"%I64u\",\"stamp\":%u,\"flip_arg\":%u,\"return_eax\":%u}\n",
            v.seq,owner,r.begin,r.end,r.stamp,r.flip,r.returnEax)<0) {state=2;return;}
            hit(Emitted);
            if(r.presentState==2 && r.presentEnd<=r.end) {
                if(print_file(out,
                    "{\"ev\":\"present_span\",\"seq\":%u,\"thread\":%u,\"stamp\":%u,"
                    "\"begin\":\"%I64u\",\"end\":\"%I64u\",\"hresult\":%u}\n",
                    v.seq,owner,r.stamp,r.presentBegin,r.presentEnd,r.hresult)<0) {state=2;return;}
                hit(PresentEmitted);
            }
        }
    }
    if(!write_health() || flush_file(out)!=0) {state=2;return;}
    count=0;
}
