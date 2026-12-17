#define BFME_VERIFY_POSE_INDEX
#include "owned_pose_snapshot.h"
#include <cassert>
#include <cstdio>
#include <ctime>
using namespace bfme_render;

struct CountedPins {
    unsigned refs, attempts, failAt;
    CountedPins():refs(0),attempts(0),failAt(0) {}
    bool pin(unsigned key) {
        assert(key==1);
        if(++attempts==failAt) return false;
        ++refs;
        return true;
    }
    void release(unsigned key) { assert(key==1 && refs); --refs; }
};

static const unsigned Capacity=4096;

static OwnedPose pose(unsigned n) {
    OwnedPose p={};
    // Odd multiplication is bijective modulo 2^32 and includes ID zero.
    p.identity.id=n*0x9e3779b9u;
    p.identity.incarnation=1;
    p.resource=1;
    return p;
}

static void test(unsigned count) {
    CountedPins pins;
    OwnedPoseSnapshotStore<CountedPins,Capacity> store(pins);
    assert(store.begin(false));
    std::clock_t start=std::clock();
    for(unsigned i=0;i<count;++i) assert(store.append(pose(i)));
    double appendUs=1e6*(std::clock()-start)/CLOCKS_PER_SEC;
    assert(store.publish(1) && pins.refs==count && store.verifyPublishedIndex());

    start=std::clock();
    for(unsigned i=0;i<100;++i) {
        assert(store.begin(true));
        store.cancel();
    }
    double cloneUs=1e4*(std::clock()-start)/CLOCKS_PER_SEC;
    std::printf("%u objects: append total %.1f us; clone/cancel mean %.1f us\n",
                count,appendUs,cloneUs);

    pins.failAt=pins.attempts+count/2+1;
    assert(!store.begin(true));
    assert(pins.refs==count);
    OwnedPose result;
    assert(store.read(1,count-1,result) && result.identity.id==pose(count-1).identity.id);
    pins.failAt=0;
    assert(store.begin(false) && store.append(pose(0)));
    pins.failAt=pins.attempts+1;
    assert(!store.append(pose(1)) && pins.refs==count);
    assert(!store.publish(2));
    pins.failAt=0;

    assert(store.begin(true));
    assert(!store.append(pose(count/2)) && !store.publish(2));
    assert(pins.refs==count);
    assert(store.begin(true));
    if(count==Capacity) {
        assert(!store.append(pose(count)) && !store.publish(2));
        assert(pins.refs==count && store.begin(true));
    }
    // Churn dense slots and recycle retired trie branches without growing.
    for(unsigned i=0;i<count;++i) {
        OwnedPose replacement=pose(i);
        assert(store.erase(replacement.identity));
        ++replacement.identity.incarnation;
        assert(store.append(replacement));
    }
    assert(store.publish(2) && pins.refs==count && store.verifyPublishedIndex());
    assert(!store.read(1,0,result));
    for(unsigned i=0;i<count;++i) {
        assert(store.read(2,i,result) && result.identity.incarnation==2);
    }
    assert(store.begin(true));
    assert(!store.erase(pose(0).identity) && !store.publish(3));
    store.invalidate();
    assert(pins.refs==0 && !store.read(2,0,result));
}

int main() {
    const unsigned counts[]={100,500,1000,2000,Capacity};
    for(unsigned i=0;i<sizeof(counts)/sizeof(counts[0]);++i) test(counts[i]);
}
