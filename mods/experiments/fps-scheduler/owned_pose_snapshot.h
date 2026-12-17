#ifndef BFME_OWNED_POSE_SNAPSHOT_H
#define BFME_OWNED_POSE_SNAPSHOT_H

namespace bfme_render {
struct PoseIdentity {
    unsigned id;
    unsigned long long incarnation;
};
struct OwnedPose {
    PoseIdentity identity;
    unsigned resource;
    float position[4][3];
    float matrix[2][12];
};

inline float catmullRom(float a,float b,float c,float d,float t) {
    return 0.5f*((2*b)+((-a+c)+((2*a-5*b+4*c-d)+(-a+3*b-3*c+d)*t)*t)*t);
}

// Restricted native Lerp case: unchanged axis-aligned unit basis.
inline bool interpolateTranslationMatrix(const OwnedPose &pose,float t,float (&out)[12]) {
    if(!(t>=0 && t<=1)) return false;
    for(unsigned i=0;i<12;++i) {
        if(i%4==3) continue;
        const float basis=(i==0 || i==5 || i==10)?1.0f:0.0f;
        if(pose.matrix[0][i]!=basis || pose.matrix[1][i]!=basis) return false;
    }
    for(unsigned i=0;i<12;++i) {
        const float a=pose.matrix[0][i];
        out[i]=a+(pose.matrix[1][i]-a)*t;
    }
    return true;
}

// Resources supplies pin(key) and release(key) on the owner thread.
// A pin must represent an approved lifetime lease in the current device epoch.
// The store never holds or looks up retail Drawable/Object pointers.
template <class Resources,unsigned Capacity>
class OwnedPoseSnapshotStore {
    struct Buffer {
        OwnedPose items[Capacity];
        unsigned count;
        Buffer():count(0) {}
    };
    Resources &resources_;
    Buffer buffers_[2];
    unsigned active_;
    unsigned long long generation_;
    bool valid_, pending_, failed_;
    OwnedPoseSnapshotStore(const OwnedPoseSnapshotStore &);
    OwnedPoseSnapshotStore &operator=(const OwnedPoseSnapshotStore &);

    void clear(Buffer &buffer) {
        while(buffer.count) resources_.release(buffer.items[--buffer.count].resource);
    }
    Buffer &staging() { return buffers_[1-active_]; }
public:
    explicit OwnedPoseSnapshotStore(Resources &resources)
        :resources_(resources),active_(0),generation_(0),valid_(false),pending_(false),failed_(false) {}
    ~OwnedPoseSnapshotStore() { invalidate(); }

    bool begin(bool delta) {
        if(pending_ || (delta && !valid_)) return false;
        pending_=true;
        failed_=false;
        if(delta) {
            const Buffer &source=buffers_[active_];
            for(unsigned i=0;i<source.count;++i)
                if(!append(source.items[i])) { cancel(); return false; }
        }
        return true;
    }

    bool append(const OwnedPose &pose) {
        if(!pending_ || failed_) return false;
        Buffer &buffer=staging();
        if(!pose.identity.incarnation || !pose.resource || buffer.count>=Capacity)
            { failed_=true; return false; }
        for(unsigned i=0;i<buffer.count;++i)
            if(buffer.items[i].identity.id==pose.identity.id) { failed_=true; return false; }
        if(!resources_.pin(pose.resource)) { failed_=true; return false; }
        buffer.items[buffer.count++]=pose;
        return true;
    }

    bool erase(PoseIdentity identity) {
        if(!pending_ || failed_) return false;
        Buffer &buffer=staging();
        for(unsigned i=0;i<buffer.count;++i) {
            OwnedPose &pose=buffer.items[i];
            if(pose.identity.id==identity.id && pose.identity.incarnation==identity.incarnation) {
                resources_.release(pose.resource);
                pose=buffer.items[--buffer.count];
                return true;
            }
        }
        failed_=true;
        return false;
    }

    bool publish(unsigned long long generation) {
        if(!pending_ || failed_ || generation<=generation_) { cancel(); return false; }
        clear(buffers_[active_]);
        active_=1-active_;
        generation_=generation;
        pending_=false;
        valid_=true;
        return true;
    }

    // Copies value data out. A live consumer would need a separate GPU lease.
    bool read(unsigned long long generation,unsigned index,OwnedPose &out) const {
        if(!valid_ || generation!=generation_ || index>=buffers_[active_].count) return false;
        out=buffers_[active_].items[index];
        return true;
    }

    void cancel() { clear(staging()); pending_=false; }
    void invalidate() { cancel(); clear(buffers_[active_]); valid_=false; }
};
}
#endif
