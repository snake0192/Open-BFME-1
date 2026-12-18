#ifndef BFME_IDENTICAL_FRAME_REPLAY_H
#define BFME_IDENTICAL_FRAME_REPLAY_H
#include "single_loop.h"

#if defined(_MSC_VER) && defined(_M_IX86)
#define BFME_REPLAY_STDCALL __stdcall
#elif defined(__GNUC__) && defined(__i386__)
#define BFME_REPLAY_STDCALL __attribute__((stdcall))
#else
#define BFME_REPLAY_STDCALL
#endif

namespace bfme_render {

struct ReplaySurfaceDesc {
    unsigned format, type, usage, pool, multisample, quality, width, height;

    bool sameImage(const ReplaySurfaceDesc &other) const {
        return width==other.width && height==other.height && format==other.format &&
               !multisample && !other.multisample;
    }
};

// SDK layout, independent of BFME's in-process presentation settings.
struct ReplayPresentParameters {
    unsigned width, height, format, buffers, samples, quality, swap;
    void *window;
    int windowed, autoDepth;
    unsigned depthFormat, flags, refreshRate, interval;
};

// The D3D9 calls operate on COM interface pointers. For compilation and
// offline fixtures only. No BFME hook supplies a device to this backend.
struct ReplayD3D9 {
    static void *method(void *object,unsigned slot) {
        return (*static_cast<void ***>(object))[slot];
    }
    bool cooperative(void *device) const {
        typedef int (BFME_REPLAY_STDCALL *Test)(void *);
        return reinterpret_cast<Test>(method(device,3))(device)==0;
    }
    bool qualifiedSwapChain(void *device) const {
        typedef int (BFME_REPLAY_STDCALL *GetChain)(void *,unsigned,void **);
        typedef int (BFME_REPLAY_STDCALL *GetParameters)(void *,ReplayPresentParameters *);
        void *chain=0;
        const int opened=reinterpret_cast<GetChain>(method(device,14))(device,0,&chain);
        if(opened!=0 || !chain) return false;
        ReplayPresentParameters parameters;
        const int result=reinterpret_cast<GetParameters>(method(chain,9))(chain,&parameters);
        release(chain);
        return result==0 && parameters.windowed && parameters.buffers==1 &&
               parameters.swap==1 && !parameters.samples;
    }
    bool backBuffer(void *device,void *&surface) const {
        typedef int (BFME_REPLAY_STDCALL *Get)(void *,unsigned,unsigned,unsigned,void **);
        return reinterpret_cast<Get>(method(device,18))(device,0,0,0,&surface)==0 && surface;
    }
    bool describe(void *surface,ReplaySurfaceDesc &desc) const {
        typedef int (BFME_REPLAY_STDCALL *Get)(void *,ReplaySurfaceDesc *);
        return reinterpret_cast<Get>(method(surface,12))(surface,&desc)==0;
    }
    bool create(void *device,const ReplaySurfaceDesc &desc,void *&surface) const {
        typedef int (BFME_REPLAY_STDCALL *Create)(void *,unsigned,unsigned,unsigned,unsigned,
                                                 unsigned,int,void **,void *);
        return reinterpret_cast<Create>(method(device,28))(
            device,desc.width,desc.height,desc.format,0,0,0,&surface,0)==0 && surface;
    }
    bool copy(void *device,void *source,void *target) const {
        typedef int (BFME_REPLAY_STDCALL *Copy)(void *,void *,const void *,void *,const void *,unsigned);
        return reinterpret_cast<Copy>(method(device,34))(device,source,0,target,0,0)==0;
    }
    bool present(void *device) const {
        typedef int (BFME_REPLAY_STDCALL *Present)(void *,const void *,const void *,void *,const void *);
        return reinterpret_cast<Present>(method(device,17))(device,0,0,0,0)==0;
    }
    void release(void *surface) const {
        typedef unsigned (BFME_REPLAY_STDCALL *Release)(void *);
        reinterpret_cast<Release>(method(surface,2))(surface);
    }
};

// Restricted identical-image path. Preparation and the normal-frame
// capture are outside the wait loop. The wait path only copies the
// saved pixels and presents them. It never calls a scene or clock
// writer. The host must prove the whole back buffer, swap-chain mode,
// exclusive outside-scene ownership and normal-frame overwrite.
template<class Host,class Calls>
class IdenticalFrameReplay {
    typedef SingleLoop::Time Tick;
    Host &host_;
    Calls &calls_;
    SingleLoop loop_;
    const unsigned owner_;
    void *device_, *saved_, *buffer_;
    Tick epoch_, generation_;
    ReplaySurfaceDesc image_;
    bool enabled_, fault_, busy_;

    IdenticalFrameReplay(const IdenticalFrameReplay &);
    IdenticalFrameReplay &operator=(const IdenticalFrameReplay &);

    bool owned() const { return owner_ && host_.currentThread()==owner_; }
    bool current() const {
        return owned() && epoch_ && host_.deviceEpoch()==epoch_ &&
               host_.device()==device_ && host_.outsideScene();
    }
    bool releaseBuffer() {
        if(!buffer_) return true;
        if(!owned() || !host_.canReleaseSurfaces(epoch_)) return false;
        calls_.release(buffer_);
        buffer_=0;
        return true;
    }
    bool acquire(ReplaySurfaceDesc &desc) {
        return current() && !buffer_ && calls_.backBuffer(device_,buffer_) && current() &&
               calls_.describe(buffer_,desc) && current() && desc.width && desc.height &&
               !desc.multisample && (desc.format == 21 || desc.format == 22);
    }

public:
    IdenticalFrameReplay(Host &host,Calls &calls,bool enabled=false)
        :host_(host),calls_(calls),owner_(host.currentThread()),device_(0),saved_(0),buffer_(0),
         epoch_(0),generation_(0),enabled_(enabled),fault_(false),busy_(false) {}

    bool prepare() {
        if(!enabled_ || fault_ || busy_ || !owned() || saved_ || buffer_ ||
           !host_.device() || !host_.verifiedSwapChain()) return false;
        epoch_=host_.deviceEpoch();
        device_=host_.device();
        busy_=true;
        const bool ok=current() && calls_.cooperative(device_) && calls_.qualifiedSwapChain(device_) && acquire(image_) && calls_.create(device_,image_,saved_) && current();
        const bool released=releaseBuffer();
        busy_=false;
        if(!ok || !released) fault_=true;
        else loop_.onDeviceRecovered();
        return !fault_;
    }

    bool capture(Tick generation) {
        if(!enabled_ || fault_ || busy_ || !saved_ || !current() ||
           !generation || generation<=generation_ || !host_.verifiedNormalImage()) return false;
        busy_=true;
        ReplaySurfaceDesc desc;
        const bool copied=calls_.cooperative(device_) && acquire(desc) && image_.sameImage(desc) &&
                          calls_.copy(device_,buffer_,saved_) && current();
        const bool released=releaseBuffer();
        busy_=false;
        if(!copied || !released) fault_=true;
        else generation_=generation;
        return !fault_;
    }

    bool completed(Tick start,Tick end,Tick deadline,Tick generation) {
        return !busy_ && !fault_ && generation==generation_ &&
               loop_.completed(start,end,deadline,generation);
    }

    bool offer(Tick now,Tick copyCost,Tick presentCost,Tick reserve,const Context &proof) {
        if(!enabled_ || busy_ || fault_ || !saved_ || !current() ||
           proof.generation!=generation_ || !host_.verifiedSwapChain() ||
           !host_.verifiedOverwrite()) return false;
        const Tick deadline=loop_.deadline();
        if(deadline<=now || !reserve || reserve>=deadline-now || !presentCost ||
           presentCost>=deadline-now-reserve || !copyCost ||
           copyCost>=deadline-now-reserve-presentCost) return false;
        if(loop_.poll(now,copyCost+presentCost,reserve,proof).action!=SingleLoop::PRESENT_SNAPSHOT)
            return false;
        busy_=true;
        ReplaySurfaceDesc desc;
        const Tick cutoff=deadline-reserve-presentCost;
        const bool compatible=calls_.cooperative(device_) && acquire(desc) && image_.sameImage(desc);
        const Tick ready=host_.now();
        const bool copied=compatible && ready>=now && ready<cutoff-copyCost &&
                          calls_.copy(device_,saved_,buffer_) && current();
        const bool released=releaseBuffer();
        const Tick copiedAt=host_.now();
        const bool presented=copied && released && current() &&
                             copiedAt>=ready && copiedAt<cutoff && calls_.present(device_);
        const Tick finished=host_.now();
        busy_=false;
        if(!presented || !current() || finished<copiedAt || finished>=loop_.deadline()) fault_=true;
        return !fault_;
    }

    bool close() {
        if(!owned() || busy_) return false;
        generation_=0;
        loop_.onDeviceReset();
        if(!releaseBuffer()) return false;
        if(saved_) {
            if(!host_.canReleaseSurfaces(epoch_)) return false;
            calls_.release(saved_);
            saved_=0;
        }
        device_=0;
        epoch_=0;
        return true;
    }

    bool faulted() const { return fault_; }
};
}
#undef BFME_REPLAY_STDCALL
#endif
