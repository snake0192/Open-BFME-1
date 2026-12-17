#ifndef BFME_SNAPSHOT_PUBLICATION_H
#define BFME_SNAPSHOT_PUBLICATION_H
#include "owned_pose_snapshot.h"

namespace bfme_render {

// Backend calls must not throw. retire() transfers a lease to a durable
// owner-thread retirement path, including after device loss. It must not
// dereference a key in a different epoch or silently discard the lease.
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
        bool current() const { return epoch && epoch==backend_.deviceEpoch(); }
        bool pin(unsigned key) { return onOwner() && current() && backend_.retain(key,epoch); }
        void release(unsigned key) {
            if(onOwner() && current()) backend_.release(key,epoch);
            else backend_.retire(key,epoch);
        }
    };

    OwnerLease lease_;
    OwnedPoseSnapshotStore<OwnerLease,Capacity> store_;
    bool opened_, transitioning_;
    SnapshotPublication(const SnapshotPublication &);
    SnapshotPublication &operator=(const SnapshotPublication &);

    bool usable(unsigned long long epoch) const {
        return opened_ && !transitioning_ && lease_.onOwner() &&
               epoch==lease_.epoch && lease_.current();
    }
public:
    explicit SnapshotPublication(Backend &backend)
        :lease_(backend),store_(lease_),opened_(false),transitioning_(false) {}

    bool closeEpoch() {
        if(!lease_.onOwner() || transitioning_ || !opened_) return false;
        transitioning_=true;
        const bool closed=store_.invalidate();
        if(closed) opened_=false;
        transitioning_=false;
        return closed;
    }

    bool openEpoch(unsigned long long next) {
        if(!lease_.onOwner() || transitioning_ || opened_ || !store_.ready() ||
           next<=lease_.epoch) return false;
        const unsigned long long previous=lease_.epoch;
        lease_.epoch=next;
        if(!lease_.current()) { lease_.epoch=previous; return false; }
        opened_=true;
        return true;
    }

    bool begin(unsigned long long epoch,bool delta) { return usable(epoch) && store_.begin(delta); }
    bool append(unsigned long long epoch,const OwnedPose &pose) { return usable(epoch) && store_.append(pose); }
    bool update(unsigned long long epoch,const OwnedPose &pose) { return usable(epoch) && store_.update(pose); }
    bool erase(unsigned long long epoch,PoseIdentity id) { return usable(epoch) && store_.erase(id); }
    bool cancel(unsigned long long epoch) { return usable(epoch) && store_.cancel(); }
    bool publish(unsigned long long epoch,unsigned long long generation) {
        return usable(epoch) && store_.publish(generation);
    }
    unsigned count(unsigned long long epoch) const { return usable(epoch)?store_.count():0; }
    unsigned long long generation(unsigned long long epoch) const {
        return usable(epoch)?store_.generation():0;
    }
    bool read(unsigned long long epoch,unsigned long long generation,unsigned index,OwnedPose &out) const {
        return usable(epoch) && store_.read(generation,index,out);
    }
    bool invalidate(unsigned long long epoch) { return usable(epoch) && store_.invalidate(); }
};
}
#endif
