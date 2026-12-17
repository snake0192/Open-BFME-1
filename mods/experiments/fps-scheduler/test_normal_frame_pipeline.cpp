#include "normal_frame_pipeline.h"
#include <cassert>
using namespace bfme_render;

struct Device {
    unsigned refs, retired;
    unsigned long long epoch;
    bool reject;
    Device():refs(0),retired(0),epoch(1),reject(false) {}
    unsigned currentThread() const { return 7; }
    unsigned long long deviceEpoch() const { return epoch; }
    bool retain(unsigned key,unsigned long long e) {
        if(key!=4 || epoch!=e || reject) return false;
        ++refs;
        return true;
    }
    void release(unsigned key,unsigned long long e) { assert(key==4 && e==epoch && refs); --refs; }
    void retire(unsigned key,unsigned long long e) {
        assert(key==4 && e<epoch && refs);
        --refs;
        ++retired;
    }
};

int main() {
    Device device;
    NormalFramePipeline<Device,4> pipeline(device,10000000);
    assert(pipeline.frequency()==10000000 && pipeline.openDevice(1));
    OwnedPose pose={};
    pose.identity.id=1; pose.identity.incarnation=1; pose.resource=4;
    Context c;
    c.offline=c.active=c.device=c.snapshot=c.idle=c.normalComplete=SAFE;
    c.ownerThread=c.fxStateSupported=c.uiUnlocked=c.resourcesPinned=SAFE;
    for(int i=0;i<COUNT;++i)c.operation[i]=SAFE;
    unsigned native=0, observed=0;
    for(unsigned n=1;n<=4000;++n) {
        SingleLoop::Time start=n*330000ull;
        assert(pipeline.timings.beginFrame(7,n,start));
        assert(pipeline.timings.begin(NormalFrameTimings::SNAPSHOT,7,start+50));
        if(n==100) {
            ++device.epoch; // Unannounced reset must retire old leases without dereferencing them.
            assert(!pipeline.openDevice(device.epoch));
            assert(!pipeline.snapshots.read(1,99,0,pose));
            assert(pipeline.closeDevice() && device.retired==1);
            assert(pipeline.openDevice(device.epoch));
            ++pose.identity.incarnation;
        }
        if(n%31==0) assert(pipeline.snapshots.invalidate(device.epoch));
        if(n%29==0) {
            device.reject=true;
            assert(pipeline.snapshots.begin(device.epoch,false));
            assert(!pipeline.snapshots.append(device.epoch,pose));
            device.reject=false;
        }
        assert(pipeline.snapshots.begin(device.epoch,false));
        assert(pipeline.snapshots.append(device.epoch,pose));
        assert(pipeline.snapshots.publish(device.epoch,n));
        assert(pipeline.timings.end(NormalFrameTimings::SNAPSHOT,7,start+100));
        assert(pipeline.completed(start,start+100,start+330000,n));
        c.generation=n;
        if(n%17==0) c.device=UNSAFE;
        const SingleLoop::Time poll=start+(n%13==0?330001:165000);
        SingleLoop::Decision decision=pipeline.poll(poll,5000,1000,device.epoch,c);
        if(n%13==0) assert(decision.action==SingleLoop::DEADLINE_REACHED);
        else if(n%17==0) assert(decision.action==SingleLoop::TRANSIENT_SKIP);
        else {
            assert(decision.action==SingleLoop::PRESENT_SNAPSHOT);
            assert(pipeline.poll(poll+1,5000,1000,device.epoch,c).action==SingleLoop::TRANSIENT_SKIP);
            assert(pipeline.commitClockWrite(16));
            observed+=16;
            // Aborted draws still owe already-applied animation time.
            pipeline.endOffer();
        }
        c.device=SAFE;
        observed+=pipeline.normalClockIncrement(33,1);
        native+=33;
        assert(native==observed && device.refs==1);
        NormalFrameTimings::Sample sample;
        assert(pipeline.timings.finish(7,sample) && sample.elapsed[NormalFrameTimings::SNAPSHOT]==50);
    }
    assert(pipeline.closeDevice() && device.refs==0);
}
