#include "graphics_lease_registry.h"
#include "snapshot_publication.h"
#include <cassert>
using namespace bfme_render;
struct Platform {
    unsigned thread, refs;
    unsigned long long epoch, releaseEpoch;
    bool reject;
    Platform():thread(1),refs(0),epoch(1),releaseEpoch(1),reject(false) {}
    unsigned currentThread() const { return thread; }
    unsigned long long deviceEpoch() const { return epoch; }
    bool retain(unsigned key,unsigned long long e) {
        if(reject || thread!=1 || key!=17 || e!=epoch) return false;
        ++refs;
        return true;
    }
    bool canRelease(unsigned key,unsigned long long e) const {
        return thread==1 && key==17 && e==releaseEpoch;
    }
    void release(unsigned key,unsigned long long e) {
        assert(refs && canRelease(key,e));
        --refs;
    }
};

int main() {
    Platform platform;
    typedef GraphicsLeaseRegistry<Platform,1> Registry;
    Registry registry(platform);
    SnapshotPublication<Registry,2> publication(registry);
    assert(publication.openEpoch(1));
    OwnedPose pose={};
    pose.identity.incarnation=1;
    const unsigned first=registry.registerToken(17);
    assert(first && !registry.registerToken(17));
    pose.resource=first;
    assert(publication.begin(1,false) && publication.append(1,pose));
    assert(publication.publish(1,1) && platform.refs==1);
    platform.epoch=2;
    platform.releaseEpoch=0;
    assert(!publication.read(1,1,0,pose));
    assert(publication.closeEpoch() && platform.refs==1);
    assert(!registry.remove(first,1) && !registry.drain());
    platform.thread=2;
    platform.releaseEpoch=1;
    assert(!registry.drain() && platform.refs==1);
    platform.thread=1;
    assert(registry.drain() && platform.refs==0);
    assert(registry.remove(first,1));
    const unsigned second=registry.registerToken(17);
    assert(second && second!=first && !registry.retain(first,2));
    assert(publication.openEpoch(2));
    pose.resource=second;
    ++pose.identity.incarnation;
    platform.reject=true;
    assert(publication.begin(2,false) && !publication.append(2,pose));
    platform.reject=false;
    assert(publication.begin(2,false) && publication.append(2,pose));
    assert(publication.publish(2,2));
    platform.releaseEpoch=2;
    assert(publication.closeEpoch() && platform.refs==0);
    assert(registry.remove(second,2));
}
