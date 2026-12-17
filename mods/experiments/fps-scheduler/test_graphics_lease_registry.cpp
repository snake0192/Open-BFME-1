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
        if(reject || thread!=1 || (key<17 || key>18) || e!=epoch) return false;
        ++refs;
        return true;
    }
    bool canRelease(unsigned key,unsigned long long e) const {
        return thread==1 && (key==17 || key==18) && e==releaseEpoch;
    }
    void release(unsigned key,unsigned long long e) {
        assert(refs && canRelease(key,e));
        --refs;
    }
};

static void repeated_epoch_retirement() {
    Platform platform;
    typedef GraphicsLeaseRegistry<Platform,2> Registry;
    Registry registry(platform);
    SnapshotPublication<Registry,2> publication(registry);
    unsigned lastKey=0;
    for(unsigned long long epoch=1;epoch<=10000;++epoch) {
        const unsigned first=registry.registerToken(17);
        const unsigned second=registry.registerToken(18);
        assert(first>lastKey && second>first && !registry.registerToken(18));
        assert(!registry.forgetClosedEpoch(epoch));
        lastKey=second;
        OwnedPose pose={};
        pose.identity.incarnation=1;
        pose.resource=first;
        assert(publication.openEpoch(epoch));
        assert(publication.begin(epoch,false) && publication.append(epoch,pose));
        assert(publication.publish(epoch,epoch));
        assert(publication.begin(epoch,true));
        pose.identity.incarnation=2;
        pose.identity.id=1;
        pose.resource=second;
        assert(publication.append(epoch,pose));
        assert(platform.refs==3);
        platform.epoch=epoch+1;
        platform.releaseEpoch=0;
        assert(publication.closeEpoch());
        assert(!registry.forgetClosedEpoch(epoch) && !registry.drain());
        assert(platform.refs==3 && !registry.retain(second,epoch));
        platform.releaseEpoch=epoch;
        assert(registry.drain() && platform.refs==0);
        platform.thread=2;
        assert(!registry.forgetClosedEpoch(epoch));
        platform.thread=1;
        assert(registry.forgetClosedEpoch(epoch));
    }
}

int main() {
    repeated_epoch_retirement();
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
