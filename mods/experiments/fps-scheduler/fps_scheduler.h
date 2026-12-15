#ifndef BFME_FPS_SCHEDULER_H
#define BFME_FPS_SCHEDULER_H
// Standalone policy model. Input is monotonic microseconds, not game time.
// Rates are explicit parameters, not inferred from the retail FPS setting.
// No engine writes, no sleeping, no game-clock manipulation.
namespace bfme_schedule {
typedef unsigned long long U64;
struct Work { unsigned sim; bool draw, overloaded, invalid; };
class Scheduler {
    U64 last_, sim_, render_;
    unsigned simRate_, renderRate_, maxSteps_;
    bool running_, valid_;
    enum { SECOND=1000000, MAX_GAP=1000000 };
public:
    Scheduler(unsigned simRate,unsigned renderRate,unsigned maxSteps)
      : last_(0),sim_(0),render_(0),simRate_(simRate),renderRate_(renderRate),
        maxSteps_(maxSteps),running_(false),
        valid_(simRate>0 && simRate<=1000 && renderRate>0 && renderRate<=1000 &&
               maxSteps>0 && maxSteps<=1000) {}
    Work advance(U64 now,bool enabled) {
        Work w; w.sim=0; w.draw=false; w.overloaded=false; w.invalid=!valid_;
        if(!valid_) return w;
        if(!enabled) {running_=false;sim_=render_=0;return w;}
        if(!running_) {last_=now;running_=true;return w;}
        if(now<last_) {valid_=false;w.invalid=true;return w;}
        U64 dt=now-last_;last_=now;
        if(dt>MAX_GAP) { // refuse to invent elapsed game time on suspend/long stall
            valid_=false;w.invalid=true;return w;
        }
        // Keep simulation debt rather than silently dropping authoritative steps.
        // Bound stored debt at one second: caller must fall back on overload.
        U64 added=dt*simRate_;
        if(sim_>U64(SECOND)*simRate_ || added>U64(SECOND)*simRate_-sim_) {
            valid_=false;w.invalid=true;w.overloaded=true;return w;
        }
        sim_+=added;
        U64 due=sim_/SECOND;
        w.sim=due>maxSteps_?maxSteps_:static_cast<unsigned>(due);
        sim_-=U64(w.sim)*SECOND;
        w.overloaded=sim_>=SECOND;
        // Never replay missed presentations; emit only the latest opportunity.
        render_+=dt*renderRate_;
        w.draw=render_>=SECOND && !w.overloaded;
        render_%=SECOND;
        return w;
    }
    // Fraction toward next simulation step; meaningful only with no debt.
    bool fraction(U64 &numerator) const {
        if(!valid_ || !running_ || sim_>=SECOND) return false;
        numerator=sim_;return true;
    }
};
}
#endif
