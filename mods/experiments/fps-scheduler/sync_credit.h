#ifndef BFME_SYNC_CREDIT_H
#define BFME_SYNC_CREDIT_H
#include <climits>

namespace bfme_render {
class SyncCreditTracker {
    typedef char Require32BitUnsigned[UINT_MAX == 0xffffffffu ? 1 : -1];
    unsigned pending_;
public:
    SyncCreditTracker():pending_(0) {}
    unsigned pending() const { return pending_; }
    // Call when the clock write commits, even if subsequent drawing aborts.
    bool commitExtraSync(unsigned increment) {
        if (increment > UINT_MAX-pending_) return false;
        pending_+=increment;
        return true;
    }
    unsigned consumeNormalSync(unsigned frameLength,unsigned delta) {
        const unsigned native=frameLength*delta;
        const unsigned paid=native<pending_?native:pending_;
        pending_-=paid;
        return native-paid;
    }
    // A graphics device reset is independent of the animation clock epoch.
    void deviceReset() {}
    void beginClockEpoch() { pending_=0; }
};
}
#endif
