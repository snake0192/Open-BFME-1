#ifndef BFME_NORMAL_FRAME_PIPELINE_H
#define BFME_NORMAL_FRAME_PIPELINE_H
#include "single_loop.h"
#include "snapshot_publication.h"
#include "sync_credit.h"
#include "normal_frame_timings.h"

namespace bfme_render {

// Offline contract. All timestamps and budgets are ticks of one monotonic
// clock at frequency(). Native animation increments remain milliseconds.
template <class Backend,unsigned Capacity>
class NormalFramePipeline {
    typedef SingleLoop::Time Tick;
    SingleLoop loop_;
    SyncCreditTracker credit_;
    const Tick frequency_;
    bool running_;
public:
    SnapshotPublication<Backend,Capacity> snapshots;
    NormalFrameTimings timings;
    NormalFramePipeline(Backend &backend,Tick frequency)
        :frequency_(frequency),running_(false),snapshots(backend) {}
    Tick frequency() const { return frequency_; }
    Tick deadline() const { return loop_.deadline(); }

    bool completed(Tick nominalStart,Tick actualEnd,Tick deadline,Tick generation) {
        return !running_ && frequency_ && loop_.completed(nominalStart,actualEnd,deadline,generation);
    }
    SingleLoop::Decision poll(Tick now,Tick draw,Tick cleanup,Tick epoch,const Context &context) {
        if(running_) {
            SingleLoop::Decision blocked={SingleLoop::TRANSIENT_SKIP,0};
            return blocked;
        }
        Context checked=context;
        if(!frequency_ || snapshots.generation(epoch)!=context.generation ||
           !snapshots.count(epoch)) checked.snapshot=UNKNOWN;
        SingleLoop::Decision result=loop_.poll(now,draw,cleanup,checked);
        running_=result.action==SingleLoop::PRESENT_SNAPSHOT;
        return result;
    }
    bool commitClockWrite(unsigned milliseconds) {
        return running_ && credit_.commitExtraSync(milliseconds);
    }
    void endOffer() { running_=false; }
    unsigned normalClockIncrement(unsigned frameLength,unsigned delta) {
        return credit_.consumeNormalSync(frameLength,delta);
    }
    bool closeDevice() {
        loop_.onDeviceReset();
        return !running_ && snapshots.closeEpoch();
    }
    bool openDevice(Tick epoch) {
        if(running_ || !snapshots.openEpoch(epoch)) return false;
        loop_.onDeviceRecovered();
        return true;
    }
};
}
#endif
