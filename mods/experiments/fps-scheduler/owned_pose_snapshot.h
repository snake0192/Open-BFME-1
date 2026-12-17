#ifndef BFME_OWNED_POSE_SNAPSHOT_H
#define BFME_OWNED_POSE_SNAPSHOT_H
#include <new>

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

#ifdef BFME_VERIFY_POSE_INDEX
        bool verify(unsigned node,unsigned parentBit,unsigned depth,unsigned &leaves) const {
            if(node&LeafBit) {
                ++leaves;
                return (node&~LeafBit)<count && leaf(idAt(node))==node;
            }
            if(!node || node>=next || depth>=32) return false;
            const Branch &branch=branches[node];
            return branch.bit && !(branch.bit&(branch.bit-1)) &&
                   (!parentBit || branch.bit<parentBit) &&
                   verify(branch.child[0],branch.bit,depth+1,leaves) &&
                   verify(branch.child[1],branch.bit,depth+1,leaves);
        }
#endif
        void resetIndex() { root=free=0; next=1; }
    };
    Resources &resources_;
    Buffer *const buffers_;
    unsigned active_;
    unsigned long long generation_;
    bool valid_, pending_, busy_;
    OwnedPoseSnapshotStore(const OwnedPoseSnapshotStore &);
    OwnedPoseSnapshotStore &operator=(const OwnedPoseSnapshotStore &);

    struct Busy {
        bool &flag;
        explicit Busy(bool &value):flag(value) { flag=true; }
        ~Busy() { flag=false; }
    };
    void clear(Buffer &buffer) {
        buffer.resetIndex();
        while(buffer.count) resources_.release(buffer.items[--buffer.count].resource);
    }
    Buffer &staging() { return buffers_[1-active_]; }
    void cancelInternal() { pending_=false; clear(staging()); }

    bool appendInternal(const OwnedPose &pose) {
        Buffer &buffer=staging();
        if(!pose.identity.incarnation || !pose.resource || buffer.count>=Capacity)
            return false;
        const unsigned neighbor=buffer.leaf(pose.identity.id);
        if(neighbor && buffer.idAt(neighbor)==pose.identity.id) return false;
        if(!resources_.pin(pose.resource)) return false;
        buffer.insert(pose.identity.id,neighbor);
        buffer.items[buffer.count++]=pose;
        return true;
    }

public:
    // Allocate once at initialization, never on a frame path.
    explicit OwnedPoseSnapshotStore(Resources &resources)
        :resources_(resources),buffers_(new(std::nothrow) Buffer[2]),active_(0),
         generation_(0),valid_(false),pending_(false),busy_(false) {}
    ~OwnedPoseSnapshotStore() { invalidate(); delete[] buffers_; }
#ifdef BFME_VERIFY_POSE_INDEX
    bool verifyPublishedIndex() const {
        const Buffer &buffer=buffers_[active_];
        unsigned leaves=0;
        return valid_ && (buffer.count==0 ? buffer.root==0 :
               buffer.verify(buffer.root,0,0,leaves) && leaves==buffer.count);
    }
#endif
    bool ready() const { return buffers_!=0; }
    unsigned count() const { return valid_ && !busy_ ? buffers_[active_].count : 0; }
    unsigned long long generation() const { return valid_ && !busy_ ? generation_ : 0; }

    bool begin(bool delta) {
        if(!buffers_ || busy_ || pending_ || (delta && !valid_)) return false;
        Busy lock(busy_);
        pending_=true;
        if(delta) {
            const Buffer &source=buffers_[active_];
            for(unsigned i=0;i<source.count;++i)
                if(!appendInternal(source.items[i])) { cancelInternal(); return false; }
        }
        return true;
    }

    bool append(const OwnedPose &pose) {
        if(busy_ || !pending_) return false;
        Busy lock(busy_);
        if(appendInternal(pose)) return true;
        cancelInternal();
        return false;
    }

    bool update(const OwnedPose &pose) {
        if(busy_ || !pending_) return false;
        Busy lock(busy_);
        Buffer &buffer=staging();
        const unsigned node=buffer.leaf(pose.identity.id);
        if(node && buffer.idAt(node)==pose.identity.id) {
            OwnedPose &old=buffer.items[node&~Buffer::LeafBit];
            if(old.identity.incarnation==pose.identity.incarnation && old.resource==pose.resource) {
                old=pose;
                return true;
            }
        }
        cancelInternal();
        return false;
    }

    bool erase(PoseIdentity identity) {
        if(busy_ || !pending_) return false;
        Busy lock(busy_);
        Buffer &buffer=staging();
        const unsigned node=buffer.leaf(identity.id);
        if(node && buffer.idAt(node)==identity.id) {
            const OwnedPose &pose=buffer.items[node&~Buffer::LeafBit];
            if(pose.identity.incarnation==identity.incarnation) {
                const unsigned key=pose.resource;
                buffer.erase(identity.id);
                resources_.release(key);
                return true;
            }
        }
        cancelInternal();
        return false;
    }

    bool publish(unsigned long long generation) {
        if(busy_ || !pending_) return false;
        Busy lock(busy_);
        if(generation<=generation_) { cancelInternal(); return false; }
        const unsigned old=active_;
        active_=1-active_;
        generation_=generation;
        pending_=false;
        valid_=true;
        clear(buffers_[old]);
        return true;
    }

    bool read(unsigned long long generation,unsigned index,OwnedPose &out) const {
        if(busy_ || !valid_ || generation!=generation_ || index>=buffers_[active_].count)
            return false;
        out=buffers_[active_].items[index];
        return true;
    }

    bool cancel() {
        if(busy_ || !buffers_) return false;
        Busy lock(busy_);
        cancelInternal();
        return true;
    }
    bool invalidate() {
        if(busy_ || !buffers_) return false;
        Busy lock(busy_);
        valid_=false;
        cancelInternal();
        clear(buffers_[active_]);
        return true;
    }
};
}
#endif
