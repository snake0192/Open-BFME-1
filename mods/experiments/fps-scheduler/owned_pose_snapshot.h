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
    // A compressed binary trie indexes dense slots by 32-bit object ID.
    // Branch bits strictly decrease on a path, even for adversarial IDs.
    struct Buffer {
        typedef char ValidCapacity[(Capacity>0 && Capacity<0x80000000u &&
                                     sizeof(unsigned)==4) ? 1 : -1];
        enum { LeafBit = 0x80000000u };
        struct Branch { unsigned bit, child[2]; };
        OwnedPose items[Capacity];
        Branch branches[Capacity];
        unsigned count, root, next, free;
        Buffer():count(0),root(0),next(1),free(0) {}

        unsigned leaf(unsigned id) const {
            unsigned node=root;
            while(node && !(node&LeafBit)) {
                const Branch &branch=branches[node];
                node=branch.child[(id&branch.bit)!=0];
            }
            return node;
        }

        unsigned idAt(unsigned node) const { return items[node&~LeafBit].identity.id; }

        void insert(unsigned id,unsigned neighbor) {
            unsigned added=LeafBit|count;
            if(!neighbor) { root=added; return; }
            unsigned difference=id^idAt(neighbor);
            unsigned bit=0x80000000u;
            while(!(difference&bit)) bit>>=1;
            unsigned *link=&root;
            while(!(*link&LeafBit) && branches[*link].bit>bit) {
                Branch &branch=branches[*link];
                link=&branch.child[(id&branch.bit)!=0];
            }
            unsigned index;
            if(free) {
                index=free;
                free=branches[index].child[0];
            } else index=next++;
            Branch &branch=branches[index];
            unsigned side=(id&bit)!=0;
            branch.bit=bit;
            branch.child[side]=added;
            branch.child[1-side]=*link;
            *link=index;
        }

        void erase(unsigned id) {
            unsigned *link=&root;
            unsigned *parentLink=0;
            unsigned side=0;
            while(!(*link&LeafBit)) {
                parentLink=link;
                Branch &branch=branches[*link];
                side=(id&branch.bit)!=0;
                link=&branch.child[side];
            }
            unsigned index=*link&~LeafBit;
            if(parentLink) {
                unsigned retired=*parentLink;
                *parentLink=branches[retired].child[1-side];
                branches[retired].child[0]=free;
                free=retired;
            } else root=0;
            --count;
            if(index!=count) {
                items[index]=items[count];
                unsigned moved=items[index].identity.id;
                link=&root;
                while(!(*link&LeafBit)) {
                    Branch &branch=branches[*link];
                    link=&branch.child[(moved&branch.bit)!=0];
                }
                *link=LeafBit|index;
            }
        }

        void resetIndex() { root=free=0; next=1; }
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
        buffer.resetIndex();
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
        const unsigned neighbor=buffer.leaf(pose.identity.id);
        if(neighbor && buffer.idAt(neighbor)==pose.identity.id) { failed_=true; return false; }
        if(!resources_.pin(pose.resource)) { cancel(); return false; }
        buffer.insert(pose.identity.id,neighbor);
        buffer.items[buffer.count++]=pose;
        return true;
    }

    bool erase(PoseIdentity identity) {
        if(!pending_ || failed_) return false;
        Buffer &buffer=staging();
        const unsigned node=buffer.leaf(identity.id);
        if(node && buffer.idAt(node)==identity.id) {
            const OwnedPose &pose=buffer.items[node&~Buffer::LeafBit];
            if(pose.identity.incarnation==identity.incarnation) {
                resources_.release(pose.resource);
                buffer.erase(identity.id);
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
