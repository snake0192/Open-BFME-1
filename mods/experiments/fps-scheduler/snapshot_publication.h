#ifndef BFME_SNAPSHOT_PUBLICATION_H
#define BFME_SNAPSHOT_PUBLICATION_H
#include "owned_pose_snapshot.h"
#include <cstdlib>

namespace bfme_render {

// The backend must supply currentThread(), retain(key, deviceEpoch) and
// release(key, deviceEpoch). It owns the mapping and validates every actual
// graphics reference. It must remain alive through owner-thread destruction.
template <class Backend,unsigned Capacity>
class SnapshotPublication {
    class OwnerLease {
        Backend &backend_;
    public:
        const unsigned owner;
        unsigned long long epoch;
        explicit OwnerLease(Backend &backend)
            :backend_(backend),owner(backend.currentThread()),epoch(0) {}
        bool onOwner() const { return owner && backend_.currentThread()==owner; }
        bool pin(unsigned key) { return onOwner() && epoch && backend_.retain(key,epoch); }
        void release(unsigned key) {
            if(!onOwner()) std::abort();
            backend_.release(key,epoch);
        }
    };

    OwnerLease lease_;
    OwnedPoseSnapshotStore<OwnerLease,Capacity> store_;
    SnapshotPublication(const SnapshotPublication &);
    SnapshotPublication &operator=(const SnapshotPublication &);

public:
    explicit SnapshotPublication(Backend &backend):lease_(backend),store_(lease_),opened_(false) {}
    // Close the active epoch on the owner thread before destroying this object.
    bool closeEpoch() {
        if(!lease_.onOwner()) return false;
        store_.invalidate();
        opened_=false;
        return true;
    }

    bool openEpoch(unsigned long long next) {
        if(!lease_.onOwner() || next<=lease_.epoch) return false;
        store_.invalidate();
        lease_.epoch=next;
        opened_=true;
        return true;
    }

    bool begin(unsigned long long epoch,bool delta) {
        return usable(epoch) && store_.begin(delta);
    }
    bool append(unsigned long long epoch,const OwnedPose &pose) {
        return usable(epoch) && store_.append(pose);
    }
    bool publish(unsigned long long epoch,unsigned long long generation) {
        return usable(epoch) && store_.publish(generation);
    }
    bool read(unsigned long long epoch,unsigned long long generation,unsigned index,OwnedPose &out) const {
        return usable(epoch) && store_.read(generation,index,out);
    }

    // Destruction or an unverified mutation invalidates both buffers.
    // The next publication must be assembled from fresh value data.
    bool invalidate(unsigned long long epoch) {
        if(!usable(epoch)) return false;
        store_.invalidate();
        return true;
    }
private:
    bool opened_;
    bool usable(unsigned long long epoch) const {
        return opened_ && lease_.onOwner() && epoch==lease_.epoch;
    }
};
}
#endif
