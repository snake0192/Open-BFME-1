#ifndef BFME_PROFILE_CORE_H
#define BFME_PROFILE_CORE_H
// C++03, allocation-free, single owning thread. Clock ticks supplied by caller.
// Inclusive sums overlap; exclusive sums subtract instrumented children.
// Any invalid sequence poisons the window; reset only at a known safe boundary.
namespace bfme_profile {
typedef unsigned long long Tick;
enum { ZONES=8, DEPTH=32 };
struct Stats {
    Tick calls, inclusive, exclusive, peak;
};
struct Scope { unsigned zone; Tick start, children; };
class Window {
    Stats stats_[ZONES];
    Scope stack_[DEPTH];
    unsigned depth_;
    bool valid_;
    Tick last_;
    bool seen_;
    static bool add(Tick a, Tick b, Tick &out) {
        if (b > ~Tick(0) - a) return false;
        out = a+b; return true;
    }
    bool fail() { valid_=false; return false; }
    bool clock(Tick now) {
        if (seen_ && now < last_) return fail();
        last_=now; seen_=true; return true;
    }
public:
    Window() { reset(); }
    void reset() {
        for (unsigned i=0;i<ZONES;++i) {
            stats_[i].calls=stats_[i].inclusive=stats_[i].exclusive=stats_[i].peak=0;
        }
        depth_=0; valid_=true; last_=0; seen_=false;
    }
    bool begin(unsigned zone, Tick now) {
        if (!valid_ || zone>=ZONES || depth_>=DEPTH || !clock(now)) return fail();
        Scope &s=stack_[depth_++];
        s.zone=zone; s.start=now; s.children=0;
        return true;
    }
    bool end(unsigned zone, Tick now) {
        if (!valid_ || !depth_ || zone>=ZONES || !clock(now)) return fail();
        const Scope &s=stack_[depth_-1];
        if (s.zone!=zone) return fail();
        const Tick elapsed=now-s.start;
        if (s.children>elapsed) return fail();
        Stats next=stats_[zone];
        if (!add(next.calls,1,next.calls) ||
            !add(next.inclusive,elapsed,next.inclusive) ||
            !add(next.exclusive,elapsed-s.children,next.exclusive)) return fail();
        if (elapsed>next.peak) next.peak=elapsed;
        Tick parent=0;
        if (depth_>1 && !add(stack_[depth_-2].children,elapsed,parent)) return fail();
        stats_[zone]=next;
        --depth_;
        if (depth_) stack_[depth_-1].children=parent;
        return true;
    }
    bool ready() const { return valid_ && depth_==0; }
    bool snapshot(unsigned zone, Stats &out) const {
        if (!ready() || zone>=ZONES) return false;
        out=stats_[zone]; return true;
    }
};
}
#endif
