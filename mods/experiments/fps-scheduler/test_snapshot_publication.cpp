#include "snapshot_publication.h"
#include <cassert>
using namespace bfme_render;

struct Backend {
    unsigned thread, refs, retains;
    unsigned long long epoch;
    Backend():thread(1),refs(0),retains(0),epoch(11) {}
    unsigned currentThread() const { return thread; }
    unsigned long long deviceEpoch() const { return epoch; }
    void retire(unsigned,unsigned long long) { assert(refs); --refs; }
    bool retain(unsigned key,unsigned long long supplied) {
        if(thread!=1 || supplied!=epoch || key!=42) return false;
        ++refs;
        ++retains;
        return true;
    }
    void release(unsigned key,unsigned long long supplied) {
        assert(key==42 && supplied==epoch && thread==1 && refs);
        --refs;
    }
};

int main() {
    Backend backend;
    SnapshotPublication<Backend,2> snapshot(backend);
    OwnedPose pose={};
    pose.identity.id=17;
    pose.identity.incarnation=1;
    pose.resource=42;
    assert(!snapshot.begin(11,false));
    assert(snapshot.openEpoch(11));
    assert(snapshot.begin(11,false) && snapshot.append(11,pose));
    assert(snapshot.publish(11,1));
    backend.thread=2;
    assert(!snapshot.read(11,1,0,pose));
    assert(!snapshot.closeEpoch() && backend.refs==1);
    backend.thread=1;
    assert(snapshot.begin(11,true) && backend.refs==2);
    assert(snapshot.invalidate(11) && backend.refs==0);
    assert(!snapshot.publish(11,2) && !snapshot.read(11,1,0,pose));
    assert(snapshot.closeEpoch());
    assert(!snapshot.begin(11,false) && !snapshot.openEpoch(11));
    backend.epoch=12;
    assert(snapshot.openEpoch(12));
    ++pose.identity.incarnation;
    assert(snapshot.begin(12,false) && snapshot.append(12,pose));
    assert(!snapshot.publish(11,2));
    assert(snapshot.publish(12,2));
    assert(!snapshot.read(11,2,0,pose));
    assert(snapshot.read(12,2,0,pose) && pose.identity.incarnation==2);
    assert(snapshot.closeEpoch() && backend.refs==0 && backend.retains==3);
}
