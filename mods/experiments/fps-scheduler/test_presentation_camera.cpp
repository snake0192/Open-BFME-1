#include "presentation_camera.h"
#include "graphics_lease_registry.h"
#include <cassert>
#include <limits>
using namespace bfme_render;

struct Host {
    enum Failure { OK, NO_CLONE, PARTIAL_BIND, THROW_DRAW, OVERRUN, LOST, RESTORE_FAILED, LATE_PREPARE, LATE_DRAW, PRESENT_OVERRUN };
    Failure failure;
    CameraTick tick, epoch;
    unsigned thread, binding, inputCamera, refs, saved, clones, draws, presents, restores;
    double drawnX;
    bool teardown;
    Host(Failure f):failure(f),tick(16),epoch(1),thread(7),binding(10),inputCamera(11),
        refs(0),saved(0),clones(0),draws(0),presents(0),restores(0),
        drawnX(8),teardown(false) {}
    unsigned currentThread() const { return thread; }
    CameraTick deviceEpoch() const { return epoch; }
    CameraTick now() const { return tick; }
    bool retain(unsigned token,CameraTick e) {
        assert(token==20 && e==epoch && thread==7);
        ++refs;
        return true;
    }
    bool canRelease(unsigned token,CameraTick e) const { return token==20 && (e==epoch || (e<epoch && teardown)) && thread==7; }
    void release(unsigned token,CameraTick e) { assert(canRelease(token,e) && refs);--refs; }
    unsigned saveBinding() { assert(!saved && binding==10);return saved=binding; }
    unsigned cloneCamera(unsigned identity) {
        assert(identity==1 && inputCamera==11);
        if(failure==NO_CLONE) return 0;
        ++clones;
        return 12;
    }
    bool setPose(unsigned camera,const CameraPose &pose) {
        assert(camera==12 && binding==10);
        drawnX=pose.position[0];
        return true;
    }
    bool bindCamera(unsigned camera) {
        binding=camera;
        if(failure==LATE_PREPARE) tick=25;
        return failure!=PARTIAL_BIND;
    }
    template<class Snapshot>
    bool drawSnapshot(Snapshot &snapshot,CameraTick e,CameraTick generation) {
        OwnedPose pose;
        assert(binding==12 && inputCamera==11 && refs==1 && snapshot.read(e,generation,0,pose));
        ++draws;
        ++tick;
        if(failure==THROW_DRAW) throw 1;
        if(failure==LOST) ++epoch;
        if(failure==LATE_DRAW) tick=28;
        if(failure==OVERRUN) tick=34;
        return true;
    }
    bool present() { ++presents; if(failure==PRESENT_OVERRUN) tick=33; return true; }
    bool restoreBinding(unsigned original,unsigned clone) {
        assert(original==10 && clone==12 && thread==7 && epoch==1);
        ++restores;
        if(failure==RESTORE_FAILED) return false;
        binding=original;
        return true;
    }
    bool retireCamera(unsigned original,unsigned clone,CameraTick e) {
        assert(saved==original && e==1 && thread==7);
        if((epoch!=e || binding==12) && !teardown) return false;
        if(clone) { assert(clones==1 && clone==12); --clones; }
        saved=0;
        return true;
    }
};

typedef GraphicsLeaseRegistry<Host,2> Registry;
typedef NormalFramePipeline<Registry,1> Pipeline;

static void exercise(Host::Failure failure,bool enabled,bool interpolate) {
    Host host(failure);
    Registry leases(host);
    Pipeline pipeline(leases,1000);
    assert(pipeline.openDevice(1));
    OwnedPose object={};
    object.identity.id=4;object.identity.incarnation=1;
    object.resource=leases.registerToken(20);
    assert(object.resource && pipeline.snapshots.begin(1,false));
    assert(pipeline.snapshots.append(1,object) && pipeline.snapshots.publish(1,2));
    assert(pipeline.completed(0,8,32,2));
    Context context;
    context.offline=context.active=context.device=context.snapshot=context.idle=
        context.normalComplete=context.ownerThread=context.fxStateSupported=
        context.uiUnlocked=context.resourcesPinned=SAFE;
    for(unsigned i=0;i<COUNT;++i) context.operation[i]=SAFE;
    context.generation=2;

    CameraPose previous={1,1,1,{0,0,0},{0,0,0,1}};
    CameraPose current={1,1,2,{8,0,0},{0,0,0,-1}};
    PresentationCamera<Host,Pipeline> camera(host,pipeline,enabled);
    host.thread=8;
    assert(!camera.offer(16,4,2,2,context,previous,current,interpolate) && !host.saved);
    host.thread=7;
    assert(!camera.offer(16,12,2,2,context,previous,current,interpolate) && !host.saved);
    assert(camera.offer(16,4,2,2,context,previous,current,interpolate)==(enabled && failure==Host::OK));
    assert(host.inputCamera==11 && pipeline.normalClockIncrement(33,1)==33);
    assert(!camera.offer(16,4,2,2,context,previous,current,interpolate));

    if(enabled && (failure==Host::LOST || failure==Host::RESTORE_FAILED)) {
        assert(camera.hasPendingRetirement() && host.clones==1);
        assert(!camera.drainRetirement());
        host.binding=10;
        host.teardown=true;
        assert(camera.drainRetirement());
    }
    assert(host.binding==10 && !host.clones && !host.saved);
    assert(camera.faulted()==(enabled && failure!=Host::OK));
    if(!enabled) assert(!host.draws && !host.presents && !host.restores);
    if(enabled && failure==Host::OK) {
        assert(host.presents==1 && host.draws==1 && host.restores==1);
        assert(host.drawnX==(interpolate?4:8));
    }
    if(failure==Host::OVERRUN || failure==Host::LOST ||
       failure==Host::LATE_PREPARE || failure==Host::LATE_DRAW) assert(!host.presents);
    if(failure==Host::LATE_PREPARE) assert(!host.draws);
    assert(pipeline.closeDevice() && leases.drain() && !host.refs);
    if(host.epoch!=1) assert(leases.forgetClosedEpoch(1));
}

int main() {
    CameraPose a={1,1,1,{0,0,0},{0,0,0,1}},b=a,pose=a;
    b.rotation[3]=-1;
    b.position[0]=4;
    assert(blendCamera(a,b,.5,pose) && pose.position[0]==2 && pose.rotation[3]==1);
    b.epoch=2;
    assert(!blendCamera(a,b,.5,pose));
    b.epoch=1;
    b.position[1]=std::numeric_limits<double>::quiet_NaN();
    assert(!blendCamera(a,b,.5,pose));
    exercise(Host::OK,false,false);
    exercise(Host::OK,true,false);
    exercise(Host::OK,true,true);
    for(int failure=Host::NO_CLONE;failure<=Host::PRESENT_OVERRUN;++failure)
        exercise(static_cast<Host::Failure>(failure),true,true);
}
