#ifndef BFME_GRAPHICS_LEASE_REGISTRY_H
#define BFME_GRAPHICS_LEASE_REGISTRY_H
#include <climits>

namespace bfme_render {

// Platform supplies an owner identity and a retirement authorization for
// each acquired opaque token. Calls must be serialized by the host. A
// token represents a real retained reference, not a borrowed engine pointer.
template<class Platform,unsigned Capacity>
class GraphicsLeaseRegistry {
    struct Entry {
        unsigned key, token, active, deferred;
        unsigned long long epoch;
        Entry():key(0),token(0),active(0),deferred(0),epoch(0) {}
    };
    Platform &platform_;
    Entry entries_[Capacity];
    const unsigned owner_;
    unsigned lastKey_;
    bool draining_;
    GraphicsLeaseRegistry(const GraphicsLeaseRegistry &);
    GraphicsLeaseRegistry &operator=(const GraphicsLeaseRegistry &);

    Entry *find(unsigned key,unsigned long long epoch) {
        if(!key) return 0;
        for(unsigned i=0;i<Capacity;++i)
            if(entries_[i].key==key && entries_[i].epoch==epoch) return &entries_[i];
        return 0;
    }
    bool onOwner() const { return owner_ && currentThread()==owner_; }
public:
    explicit GraphicsLeaseRegistry(Platform &platform)
        :platform_(platform),owner_(platform.currentThread()),lastKey_(0),draining_(false) {}
    unsigned currentThread() const { return platform_.currentThread(); }
    unsigned long long deviceEpoch() const { return platform_.deviceEpoch(); }

    unsigned registerToken(unsigned token) {
        if(!onOwner() || draining_ || !token || !deviceEpoch() || lastKey_==UINT_MAX) return 0;
        for(unsigned i=0;i<Capacity;++i)
            if(entries_[i].key && entries_[i].epoch==deviceEpoch() && entries_[i].token==token)
                return 0;
        for(unsigned i=0;i<Capacity;++i) {
            Entry &e=entries_[i];
            if(!e.key) {
                e.token=token;
                e.epoch=deviceEpoch();
                return e.key=++lastKey_;
            }
        }
        return 0;
    }

    bool retain(unsigned key,unsigned long long epoch) {
        if(!onOwner() || draining_ || epoch!=deviceEpoch()) return false;
        Entry *e=find(key,epoch);
        if(!e || e->active==UINT_MAX-e->deferred) return false;
        draining_=true;
        const bool retained=platform_.retain(e->token,epoch);
        draining_=false;
        if(!retained) return false;
        ++e->active;
        return true;
    }

    // Transfer an outstanding acquisition without touching the native token.
    void retire(unsigned key,unsigned long long epoch) {
        Entry *e=find(key,epoch);
        if(e && e->active) { --e->active; ++e->deferred; }
    }

    void release(unsigned key,unsigned long long epoch) {
        retire(key,epoch);
        drain();
    }

    bool drain() {
        if(!onOwner() || draining_) return false;
        draining_=true;
        bool complete=true;
        for(unsigned i=0;i<Capacity;++i) {
            Entry &e=entries_[i];
            while(e.deferred) {
                if(!platform_.canRelease(e.token,e.epoch)) { complete=false; break; }
                --e.deferred;
                platform_.release(e.token,e.epoch);
            }
        }
        draining_=false;
        return complete;
    }

    // Forget a closed epoch only after every acquisition has been released.
    // The host must close publication and drain while the backend still
    // authorizes release. A failed sweep leaves every entry intact.
    bool forgetClosedEpoch(unsigned long long epoch) {
        if(!onOwner() || draining_ || !epoch || epoch>=deviceEpoch()) return false;
        for(unsigned i=0;i<Capacity;++i) {
            const Entry &e=entries_[i];
            if(e.epoch==epoch && (e.active || e.deferred)) return false;
        }
        for(unsigned i=0;i<Capacity;++i)
            if(entries_[i].epoch==epoch) entries_[i]=Entry();
        return true;
    }

    bool remove(unsigned key,unsigned long long epoch) {
        if(!onOwner() || draining_) return false;
        Entry *e=find(key,epoch);
        if(!e || e->active || e->deferred) return false;
        *e=Entry();
        return true;
    }
};
}
#endif
