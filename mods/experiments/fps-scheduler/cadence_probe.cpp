// Read-only cadence observer. No scheduler commands executed in game.
// Fixed-width integer samples; offline analysis runs the tested scheduler.
// Same normal-return hook as 058, never installed together with it.
#include "identical_frame_replay.h"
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
#define browser_engine (*(unsigned volatile *)0x0134b280)
#define d3d_device (*(unsigned volatile *)0x01340534)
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
    unsigned endDevice, deviceEndState, deviceEndResult, presentDeviceMatch, captureResult;
};
struct StageSpan {
    Tick begin, end;
    unsigned stamp, status;
};
struct ViewSample {
    Tick time;
    unsigned identity, stamp, frustumValid, valid;
    unsigned pose[12], viewport[4];
};
struct ExtraSample {
    StageSpan draw, cleanup;
    ViewSample camera;
};
static ExtraSample extra[128];
static Sample samples[128];
static RenderEndSpan renderEnds[128];
static LimiterSpan waits[128], wait;
static unsigned waitState, waitSequence, waitPrevious;
static unsigned count, seq, owner, state, captureArmed;
static Tick last, frequency;
static FILE *out;
static Tick updateStarted;
static unsigned updateThread, updatePending, updateFault, renderPending;

// The counters can also be hit by a foreign thread. The sample buffer is
// still strictly owner-thread only. Counts wrap at 2^32.
enum CounterIndex {
    Pre, Post, Inactive, WrongThread, OutsideUpdate, Nested, Duplicate,
    BeginClock, UnmatchedPost, MissingPost, StampChanged, EndClock, Paired,
    Stored, Emitted, PresentPre, PresentPost, PresentRejected, PresentEmitted,
    DrawBegin, DrawEnd, DrawRejected, DrawEmitted,
    CleanupBegin, CleanupEnd, CleanupRejected, CleanupEmitted,
    CameraRejected, CameraEmitted, ResetRequests, CounterCount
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
    span.deviceEndState=span.presentDeviceMatch=span.captureResult=0;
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

// Read-only inner COM result. Both callbacks belong to the same checked
// owner-thread wrapper invocation, independent of the wrapper's return EAX.
extern "C" __declspec(dllexport) void __cdecl cadence_device_end_begin(unsigned device) {
    if(state!=1 || tid()!=owner || !updatePending || updateFault || renderPending!=1) return;
    RenderEndSpan &span=renderEnds[count];
    span.deviceEndState=span.deviceEndState || !device ? 3 : 1;
    span.endDevice=device;
}

extern "C" __declspec(dllexport) void __cdecl cadence_device_end_result(unsigned hresult) {
    if(state!=1 || tid()!=owner || !updatePending || updateFault || renderPending!=1) return;
    RenderEndSpan &span=renderEnds[count];
    span.deviceEndState=span.deviceEndState==1 ? 2 : 3;
    span.deviceEndResult=hresult;
}

// A scope-local capture uses the real pre-Present receiver. No reference
// escapes this callback and no wait-loop or additional Present is dispatched.
struct NativeCapturePlatform {
    void *receiver;
    unsigned currentThread() const { return tid(); }
    unsigned deviceEpoch() const { return 1; } // One synchronous scope.
    void *device() const { return reinterpret_cast<void *>(d3d_device); }
    bool outsideScene() const { return receiver==device(); }
    bool verifiedSwapChain() const { return receiver==device(); }
    bool verifiedNormalImage() const { return receiver==device(); }
    bool canReleaseSurfaces(Tick e) const { return e==1; }
};

struct NativeCaptureCalls : bfme_render::ReplayD3D9 {
    bool backBuffer(void *device,void *&surface) const {
        if(!ReplayD3D9::backBuffer(device,surface)) return false;
        typedef int (__stdcall *GetRenderTarget)(void *,unsigned,void **);
        void *target=0;
        const int status=reinterpret_cast<GetRenderTarget>(method(device,38))(device,0,&target);
        const bool same=status==0 && target==surface;
        if(target) release(target);
        return same;
    }
    bool create(void *device,const bfme_render::ReplaySurfaceDesc &desc,void *&surface) const {
        if(desc.width>2560u || desc.height>1440u) return false;
        return ReplayD3D9::create(device,desc,surface);
    }
};

static unsigned capture_normal_image(unsigned device,unsigned sequence) {
    NativeCapturePlatform platform={reinterpret_cast<void *>(device)};
    NativeCaptureCalls calls;
    bfme_render::IdenticalFrameReplay<NativeCapturePlatform,NativeCaptureCalls> replay(platform,calls,true);
    const bool captured=replay.prepare() && replay.capture(sequence);
    // No original Present, engine recovery routine or map work can execute
    // on this owner thread between capture and retirement.
    const bool retired=replay.close();
    return retired ? (captured ? 2u : 1u) : 3u;
}

extern "C" __declspec(dllexport) void __cdecl cadence_present_begin() {
    if(state!=1) return;
    hit(PresentPre);
    if(tid()!=owner || !updatePending || updateFault || renderPending!=1) {
        hit(PresentRejected);return;
    }
    RenderEndSpan &span=renderEnds[count];
    if(span.presentState) {
        span.presentState=3;
        hit(PresentRejected);return;
    }
    span.presentDeviceMatch=span.deviceEndState==2 && span.endDevice==d3d_device;
    if(captureArmed && span.presentDeviceMatch && !span.deviceEndResult && span.endDevice &&
       span.stamp==frame_stamp && (span.flip & 255u) && !browser_engine && seq<0x7fffffffu) {
        captureArmed=0;
        span.captureResult=capture_normal_image(span.endDevice,seq+1);
    }
    if(!qpc(&span.presentBegin) || span.presentBegin<span.begin) {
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

// Each scope records one completed normal-return path. A nested call
// invalidates the slot so an inner epilogue cannot finish an outer scope.
static bool owning_update() {
    return state==1 && tid()==owner && updatePending && !updateFault;
}

static void stage_begin(StageSpan &span, CounterIndex rejected) {
    if(span.status || !qpc(&span.begin) || span.begin<updateStarted) {
        if(span.status!=2) span.status=3;
        hit(rejected);return;
    }
    span.stamp=frame_stamp;
    span.status=1;
}

static void stage_end(StageSpan &span, CounterIndex rejected) {
    if(span.status!=1 || !qpc(&span.end) || span.end<span.begin) {
        if(span.status!=2) span.status=3;
        hit(rejected);return;
    }
    span.status=2;
}

extern "C" __declspec(dllexport) void __cdecl cadence_draw_begin() {
    if(state!=1) return;
    hit(DrawBegin);
    if(owning_update()) stage_begin(extra[count].draw,DrawRejected);
    else hit(DrawRejected);
}
extern "C" __declspec(dllexport) void __cdecl cadence_draw_end() {
    if(state!=1) return;
    hit(DrawEnd);
    if(owning_update()) stage_end(extra[count].draw,DrawRejected);
    else hit(DrawRejected);
}
extern "C" __declspec(dllexport) void __cdecl cadence_cleanup_begin() {
    if(state!=1) return;
    hit(CleanupBegin);
    if(owning_update() && renderPending==1) stage_begin(extra[count].cleanup,CleanupRejected);
    else hit(CleanupRejected);
}
extern "C" __declspec(dllexport) void __cdecl cadence_cleanup_end() {
    if(state!=1) return;
    hit(CleanupEnd);
    if(owning_update() && renderPending==1) stage_end(extra[count].cleanup,CleanupRejected);
    else hit(CleanupRejected);
}
extern "C" __declspec(dllexport) void __cdecl cadence_reset_requested(unsigned status) {
    if(owning_update() && renderPending==1 && status==0x88760869u) hit(ResetRequests);
}

extern "C" __declspec(dllexport) void __cdecl cadence_camera_pose(const unsigned char *view) {
    if(state!=1) return;
    if(!owning_update()) {hit(CameraRejected);return;}
    // The pinned Set_Transform virtual dispatch has just returned.
    // Copy values synchronously. Identity is an opaque run-local address
    // for comparison only, never retained as a live reference.
    const unsigned char *camera=*(const unsigned char *const *)(view+0x104);
    ViewSample &v=extra[count].camera;
    Tick now;
    if(!camera || *(const unsigned *)camera!=0x113c668 || !qpc(&now) || now<updateStarted) {
        hit(CameraRejected);return;
    }
    v.time=now;
    v.identity=(unsigned)camera;
    v.stamp=frame_stamp;
    v.frustumValid=camera[0x100];
    for(unsigned i=0;i<12;++i) v.pose[i]=((const unsigned *)(camera+0x18))[i];
    for(unsigned i=0;i<4;++i) v.viewport[i]=((const unsigned *)(camera+0xcc))[i];
    v.valid=1;
}

static bool write_stage(const char *kind,const StageSpan &span,unsigned sequence) {
    return print_file(out,
        "{\"ev\":\"%s\",\"seq\":%u,\"thread\":%u,\"stamp\":%u,"
        "\"begin\":\"%I64u\",\"end\":\"%I64u\"}\n",
        kind,sequence,owner,span.stamp,span.begin,span.end)>=0;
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
    extra[count].draw.status=extra[count].cleanup.status=extra[count].camera.valid=0;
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
        const char *capture=env("BFME_D3D9_CAPTURE_PROBE");
        captureArmed=capture && capture[0]=='1' && !capture[1] ? 1u : 0u;
        out=open_file(path,"a");
        if(!out) {state=2;return;}
        if(print_file(out,"{\"ev\":\"open\",\"schema\":1,\"payload\":\"Original-Plus-1.0\","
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
    ExtraSample &e=extra[count];
    if(e.draw.status==1 || (e.draw.status==2 && e.draw.end>updateEnded)) {
        e.draw.status=0;hit(DrawRejected);
    }
    const RenderEndSpan &r=renderEnds[count];
    if(e.cleanup.status==1 || (e.cleanup.status==2 &&
       (!r.valid || e.cleanup.stamp!=r.stamp || e.cleanup.begin<r.begin ||
        e.cleanup.end>r.end))) {
        e.cleanup.status=0;hit(CleanupRejected);
    }
    if(e.camera.valid && e.camera.time>updateEnded) {e.camera.valid=0;hit(CameraRejected);}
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
            if(r.deviceEndState==2 && print_file(out,
                "{\"ev\":\"device_end_scene\",\"seq\":%u,\"thread\":%u,\"stamp\":%u,"
                "\"hresult\":%u,\"matched_present\":%u}\n",
                v.seq,owner,r.stamp,r.deviceEndResult,r.presentDeviceMatch)<0) {state=2;return;}

            if(r.captureResult && print_file(out,
                "{\"ev\":\"native_replay_capture\",\"seq\":%u,\"thread\":%u,\"stamp\":%u,"
                "\"result\":%u}\n",
                v.seq,owner,r.stamp,r.captureResult)<0) {state=2;return;}
            if(r.presentState==2 && r.presentEnd<=r.end) {
                if(print_file(out,
                    "{\"ev\":\"present_span\",\"seq\":%u,\"thread\":%u,\"stamp\":%u,"
                    "\"begin\":\"%I64u\",\"end\":\"%I64u\",\"hresult\":%u}\n",
                    v.seq,owner,r.stamp,r.presentBegin,r.presentEnd,r.hresult)<0) {state=2;return;}
                hit(PresentEmitted);
            }
        }
        const ExtraSample &e=extra[i];
        if(e.draw.status==2) {
            if(!write_stage("display_draw_span",e.draw,v.seq)) {state=2;return;}
            hit(DrawEmitted);
        }
        if(e.cleanup.status==2) {
            if(!write_stage("cleanup_span",e.cleanup,v.seq)) {state=2;return;}
            hit(CleanupEmitted);
        }
        const ViewSample &c=e.camera;
        if(c.valid) {
            if(print_file(out,
                "{\"ev\":\"camera_pose\",\"seq\":%u,\"thread\":%u,\"stamp\":%u,\"q\":\"%I64u\","
                "\"identity\":%u,\"frustum_valid\":%u,\"transform_bits\":[%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u],"
                "\"viewport_bits\":[%u,%u,%u,%u]}\n",
                v.seq,owner,c.stamp,c.time,c.identity,c.frustumValid,
                c.pose[0],c.pose[1],c.pose[2],c.pose[3],c.pose[4],c.pose[5],
                c.pose[6],c.pose[7],c.pose[8],c.pose[9],c.pose[10],c.pose[11],
                c.viewport[0],c.viewport[1],c.viewport[2],c.viewport[3])<0) {state=2;return;}
            hit(CameraEmitted);
        }
    }
    if(print_file(out,
        "{\"ev\":\"render_stage_health\",\"through_seq\":%u,"
        "\"draw_pre\":%u,\"draw_post\":%u,\"draw_rejected\":%u,\"draw_emitted\":%u,"
        "\"cleanup_pre\":%u,\"cleanup_post\":%u,\"cleanup_rejected\":%u,\"cleanup_emitted\":%u,"
        "\"camera_rejected\":%u,\"camera_emitted\":%u,\"reset_requests\":%u}\n",
        seq,health[DrawBegin],health[DrawEnd],health[DrawRejected],health[DrawEmitted],
        health[CleanupBegin],health[CleanupEnd],health[CleanupRejected],health[CleanupEmitted],
        health[CameraRejected],health[CameraEmitted],health[ResetRequests])<0 ||
       !write_health() || flush_file(out)!=0) {state=2;return;}
    count=0;
}
