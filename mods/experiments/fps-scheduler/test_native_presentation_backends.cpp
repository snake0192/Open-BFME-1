#include "native_camera_slot.h"
#include "bfme_replay_host.h"
#include <cassert>

#if defined(_MSC_VER) && defined(_M_IX86)
#define COMCALL __stdcall
#elif defined(__GNUC__) && defined(__i386__)
#define COMCALL __attribute__((stdcall))
#else
#define COMCALL
#endif

using namespace bfme_render;

static Context evidence() {
    Context c;
    c.offline=c.active=c.device=c.snapshot=c.idle=c.normalComplete=c.ownerThread=
        c.fxStateSupported=c.uiUnlocked=c.resourcesPinned=SAFE;
    c.generation=1;
    for(unsigned i=0;i<COUNT;++i) c.operation[i]=SAFE;
    return c;
}

struct Cameras {
    unsigned thread, epoch, clones, originalRefs;
    int tactical, original, cloneObject;
    void *slot;
    float x;
    bool fence, quiescent, verifiedSubpass;
    Cameras():thread(7),epoch(1),clones(0),originalRefs(1),slot(&original),x(0),fence(false),quiescent(true),verifiedSubpass(false) {}
    unsigned currentThread() const { return thread; }
    unsigned deviceEpoch() const { return epoch; }
    bool liveCamera(void *camera) const { return camera==&tactical || camera==&original; }
    void **meshCameraSlot() { return &slot; }
    bool rendererQuiescent() const { return quiescent; }
    bool ownsCameraSlotWrite(void **target,void *clone,void *value,unsigned e) const {
        return verifiedSubpass && target==&slot && clone==&cloneObject &&
               value==&tactical && e==epoch;
    }
    bool retiredEpoch(unsigned e) const { return e<epoch && fence; }
    bool canRetireCamera(void *camera,unsigned e) const {
        return camera!=slot && (epoch==e || retiredEpoch(e));
    }
    void *clone(void *source) { assert(source==&tactical); ++clones; return &cloneObject; }
    void retain(void *camera) { assert(camera==&original); ++originalRefs; }
    void release(void *camera) {
        if(camera==&original) --originalRefs;
        else { assert(camera==&cloneObject); --clones; }
    }
    void setTransform(void *camera,const float (&matrix)[12]) {
        assert(camera==&cloneObject);
        x=matrix[3];
    }
};

struct Device;
struct Surface {
    void **table;
    Device *owner;
    unsigned refs;
    ReplaySurfaceDesc desc;
};
struct Device {
    void **table;
    unsigned thread, epoch, copies, presents, creates, clock;
    bool fence, failPresent, overrun, lost, fullscreen, flipChain, unknownOverwrite, deviceLost;
    Surface back, saved, chain;
    unsigned currentThread() const { return thread; }
    unsigned deviceEpoch() const { return epoch; }
    void *device() { return this; }
    bool outsideScene() const { return true; }
    bool verifiedSwapChain() const { return true; }
    bool verifiedOverwrite() const { return !unknownOverwrite; }
    bool verifiedNormalImage() const { return true; }
    bool canReleaseSurfaces(unsigned e) const { return epoch==e || fence; }
    unsigned now() const { return clock; }
    unsigned millis() const { return clock; }
};

static unsigned COMCALL release(void *surface) {
    Surface &s=*static_cast<Surface *>(surface);
    assert(s.refs);
    return --s.refs;
}
static int COMCALL parameters(void *chain,ReplayPresentParameters *out) {
    Surface &s=*static_cast<Surface *>(chain);
    Device &d=*s.owner;
    assert(s.refs==1);
    const ReplayPresentParameters params={1280,720,21,1,0,0,d.flipChain ? 2u : 1u,
                                    0,!d.fullscreen,0,0,0,0,0};
    *out=params;
    return 0;
}
static int COMCALL cooperative(void *device) {
    return static_cast<Device *>(device)->deviceLost ? -1 : 0;
}
static int COMCALL getChain(void *device,unsigned index,void **out) {
    Device &d=*static_cast<Device *>(device);
    assert(!index);
    ++d.chain.refs;
    *out=&d.chain;
    return 0;
}
static int COMCALL describe(void *surface,ReplaySurfaceDesc *desc) {
    *desc=static_cast<Surface *>(surface)->desc;
    return 0;
}
static int COMCALL backBuffer(void *device,unsigned chain,unsigned index,unsigned type,void **out) {
    assert(!chain && !index && !type);
    Device &d=*static_cast<Device *>(device);
    ++d.back.refs;
    *out=&d.back;
    return 0;
}
static int COMCALL create(void *device,unsigned width,unsigned height,unsigned format,
                          unsigned samples,unsigned quality,int lock,void **out,void *shared) {
    Device &d=*static_cast<Device *>(device);
    assert(width==1280 && height==720 && format==21 && !samples && !quality && !lock && !shared);
    ++d.creates;
    ++d.saved.refs;
    *out=&d.saved;
    return 0;
}
static int COMCALL copy(void *device,void *source,const void *src,void *target,const void *dst,unsigned filter) {
    Device &d=*static_cast<Device *>(device);
    assert(!src && !dst && !filter);
    assert(d.copies%2==0 ? source==&d.back && target==&d.saved : source==&d.saved && target==&d.back);
    if(++d.copies==2) {
        if(d.overrun) d.clock=32;
        if(d.lost) ++d.epoch;
    }
    return 0;
}
static int COMCALL present(void *device,const void *src,const void *dst,void *window,const void *dirty) {
    Device &d=*static_cast<Device *>(device);
    assert(!src && !dst && !window && !dirty && !d.back.refs);
    ++d.presents;
    return d.failPresent ? -1 : 0;
}

static void replay(bool enabled,bool failPresent,bool overrun,bool lost) {
    void *deviceTable[35]={}, *surfaceTable[13]={};
    deviceTable[3]=reinterpret_cast<void *>(&cooperative);
    deviceTable[14]=reinterpret_cast<void *>(&getChain);
    surfaceTable[9]=reinterpret_cast<void *>(&parameters);
    deviceTable[17]=reinterpret_cast<void *>(&present);
    deviceTable[18]=reinterpret_cast<void *>(&backBuffer);
    deviceTable[28]=reinterpret_cast<void *>(&create);
    deviceTable[34]=reinterpret_cast<void *>(&copy);
    surfaceTable[2]=reinterpret_cast<void *>(&release);
    surfaceTable[12]=reinterpret_cast<void *>(&describe);
    Device host={};
    host.table=deviceTable;
    host.thread=7;host.epoch=1;host.clock=16;
    host.failPresent=failPresent;host.overrun=overrun;host.lost=lost;
    host.back.table=host.saved.table=host.chain.table=surfaceTable;
    host.chain.owner=&host;
    host.back.desc.format=21;host.back.desc.width=1280;host.back.desc.height=720;
    ReplayD3D9 calls;
    IdenticalFrameReplay<Device,ReplayD3D9> frame(host,calls,enabled);
    assert(frame.prepare()==enabled);
    assert(frame.capture(1)==enabled);
    assert(frame.completed(0,8,32,1)==enabled);
    assert(frame.offer(16,3,2,2,evidence())==(enabled && !failPresent && !overrun && !lost));
    assert(!frame.offer(16,3,2,2,evidence()));
    assert(host.presents==(enabled && !overrun && !lost?1u:0u));
    assert(host.creates==(enabled?1u:0u));
    if(lost && enabled) {
        assert(!frame.close() && host.back.refs && host.saved.refs);
        host.fence=true;
    }
    assert(frame.close() && !host.back.refs && !host.saved.refs);
}

enum HostCase { OK, DISABLED, WRONG_THREAD, NO_FLIP, SWAPPED, FAIL_NORMAL, FAIL_EXTRA,
                MULTISAMPLED, BAD_FORMAT, SHORT_WAIT, RESET_BEFORE_WAIT, FULLSCREEN, FLIP_CHAIN, NO_OVERWRITE, LOST_BEFORE_WAIT, CLOCK_WRAP };

static void bfmeHost(HostCase scenario) {
    void *deviceTable[35]={}, *surfaceTable[13]={};
    deviceTable[3]=reinterpret_cast<void *>(&cooperative);
    deviceTable[14]=reinterpret_cast<void *>(&getChain);
    surfaceTable[9]=reinterpret_cast<void *>(&parameters);
    deviceTable[17]=reinterpret_cast<void *>(&present);
    deviceTable[18]=reinterpret_cast<void *>(&backBuffer);
    deviceTable[28]=reinterpret_cast<void *>(&create);
    deviceTable[34]=reinterpret_cast<void *>(&copy);
    surfaceTable[2]=reinterpret_cast<void *>(&release);
    surfaceTable[12]=reinterpret_cast<void *>(&describe);
    Device device={};
    device.table=deviceTable;
    device.thread=7;device.epoch=1;
    device.back.table=device.saved.table=device.chain.table=surfaceTable;
    device.chain.owner=&device;
    device.back.desc.width=1280;device.back.desc.height=720;
    device.back.desc.format=scenario==BAD_FORMAT ? 23 : 21;
    device.back.desc.multisample=scenario==MULTISAMPLED ? 2 : 0;
    device.failPresent=scenario==FAIL_EXTRA;
    device.fullscreen=scenario==FULLSCREEN;
    device.flipChain=scenario==FLIP_CHAIN;
    ReplayD3D9 calls;
    BfmeReplayHost<Device> host(device,calls,scenario!=DISABLED);
    if(scenario==WRONG_THREAD) device.thread=8;
    host.beginUpdate(1);
    const bool captures=scenario!=DISABLED && scenario!=WRONG_THREAD &&
        scenario!=NO_FLIP && scenario!=SWAPPED && scenario!=MULTISAMPLED && scenario!=BAD_FORMAT && scenario!=FULLSCREEN && scenario!=FLIP_CHAIN;
    if(scenario!=NO_FLIP)
        assert(host.beforePresent(scenario==SWAPPED ? 0 : &device)==captures);
    host.afterPresent(&device,scenario==FAIL_NORMAL ? -1 : 0);
    if(scenario==RESET_BEFORE_WAIT) {
        assert(host.beginTransition() && !device.saved.refs);
        assert(!host.finishTransition(true)); // Same device/epoch.
        ++device.epoch;
        assert(!host.finishTransition(false)); // Failed Reset stays suspended.
        assert(!host.beforePresent(&device));
        assert(host.finishTransition(true));
    }
    const unsigned start=scenario==CLOCK_WRAP ? 0xfffffff8u : 300u;
    device.clock=start+4;
    const bool waits=captures && scenario!=FAIL_NORMAL && scenario!=RESET_BEFORE_WAIT;
    assert(host.beginWait(start,32,device.clock)==waits);
    assert(!host.offer(3,2,2,evidence())); // Too early.
    device.clock=start+(scenario==SHORT_WAIT ? 32 : 16);
    device.unknownOverwrite=scenario==NO_OVERWRITE;
    device.deviceLost=scenario==LOST_BEFORE_WAIT;
    const bool outputs=waits && scenario!=SHORT_WAIT && scenario!=FAIL_EXTRA &&
                       scenario!=NO_OVERWRITE && scenario!=LOST_BEFORE_WAIT;
    assert(host.offer(3,2,2,evidence())==outputs);
    assert(!host.offer(3,2,2,evidence()));
    assert(device.presents==(outputs || scenario==FAIL_EXTRA ? 1u : 0u));
    host.endWait();
    host.beginUpdate(2);
    assert(!host.beginWait(start,32,device.clock)); // No stale replay.
    device.thread=7;
    assert(host.retire() && !device.back.refs && !device.saved.refs && !device.chain.refs);
}

int main() {
    Cameras host;
    NativeCameraSlot<Cameras,Cameras> slot(host,host);
    assert(slot.prepare(&host.tactical,1,1,evidence()));
    CameraPose pose={1,1,1,{4,0,0},{0,0,0,1}};
    assert(slot.setPose(pose) && host.x==4);
    assert(slot.bind(evidence()) && host.slot==&host.cloneObject && host.originalRefs==2);
    assert(slot.restore() && host.slot==&host.original && host.originalRefs==1);
    assert(slot.prepare(&host.tactical,1,1,evidence()) && host.clones==1);
    assert(slot.bind(evidence()));
    ++host.epoch;
    assert(!slot.restore() && slot.faulted());
    assert(!slot.close() && host.clones==1 && host.originalRefs==2);
    host.slot=&host.original;host.fence=true;
    assert(slot.close() && !slot.hasCamera() && host.originalRefs==1 && !host.clones);
    for(unsigned verified=0;verified<2;++verified) {
        Cameras render;
        NativeCameraSlot<Cameras,Cameras> transaction(render,render);
        assert(transaction.prepare(&render.tactical,1,1,evidence()));
        assert(transaction.bind(evidence()));
        render.slot=&render.tactical;
        render.verifiedSubpass=verified!=0;
        render.quiescent=false;
        assert(!transaction.restore() && !transaction.faulted());
        render.quiescent=true;
        assert(transaction.restore()==(verified!=0));
        assert(render.slot==(verified ? &render.original : &render.tactical));
        assert(render.originalRefs==(verified ? 1u : 2u));
        if(!verified) {
            ++render.epoch;
            assert(!transaction.close());
            render.fence=true;
        }
        assert(transaction.close() && !render.clones && render.originalRefs==1);
    }
    replay(false,false,false,false);
    replay(true,false,false,false);
    replay(true,true,false,false);
    replay(true,false,true,false);
    replay(true,false,false,true);
    for(int scenario=OK;scenario<=CLOCK_WRAP;++scenario)
        bfmeHost(static_cast<HostCase>(scenario));
}
#undef COMCALL
