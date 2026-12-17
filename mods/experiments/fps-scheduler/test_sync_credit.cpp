#include "sync_credit.h"
#include <cassert>
using namespace bfme_render;
int main() {
    SyncCreditTracker tracker;
    unsigned expected=0xfffffff0u, actual=expected, seed=7;
    for(unsigned n=0;n<20000;++n) {
        seed=1664525u*seed+1013904223u;
        unsigned length=26+n%9, delta=(seed>>16)%7;
        unsigned extra=delta && (seed & 8)?length/2:0;
        assert(tracker.commitExtraSync(extra));
        actual+=extra;
        if(seed&16) tracker.deviceReset();
        if(seed&32) assert(tracker.consumeNormalSync(length,0)==0);
        if(seed&64 && delta) {
            assert(tracker.commitExtraSync(1));
            ++actual;
        }
        // A draw abort leaves the committed credit in place.
        actual+=tracker.consumeNormalSync(length,delta);
        expected+=length*delta;
        assert(actual-tracker.pending()==expected);
    }
    assert(tracker.pending()==0);
    assert(tracker.commitExtraSync(UINT_MAX));
    assert(!tracker.commitExtraSync(1));
    assert(tracker.consumeNormalSync(UINT_MAX,2)==0);
    assert(tracker.pending()==1);
    tracker.deviceReset();
    assert(tracker.pending()==1);
    tracker.beginClockEpoch();
    assert(tracker.pending()==0);
}
