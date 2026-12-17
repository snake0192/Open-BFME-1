#ifndef BFME_EXTRA_RENDER_SCOPE_H
#define BFME_EXTRA_RENDER_SCOPE_H
#include "render_pass_policy.h"
namespace bfme_render {
// Single-thread controller model. Caller supplies proven context, measured
// time and a conservative render cost. No engine entry points are called.
// A completed normal update grants at most one extra pass before next update.
typedef unsigned long long Time;
struct Telemetry {
    unsigned entered, nested, budgetDenied, aborted;
    Telemetry():entered(0),nested(0),budgetDenied(0),aborted(0) {}
};
class Controller {
    Telemetry counters_;
    bool ready_, busy_, fault_;
    Time earliest_, deadline_, last_, generation_, cleanup_;
    unsigned char flag_;
    Controller(const Controller &);
    Controller &operator=(const Controller &);
public:
    Controller():ready_(false),busy_(false),fault_(false),earliest_(0),
      deadline_(0),last_(0),generation_(0),cleanup_(0),flag_(0) {}
    // Reserve cleanup separately so callers cannot accidentally spend it
    // on a later stage. A generation identifies a single completed snapshot.
    void normalCompleted(Time now,Time nextNormal,Time generation,Time cleanup,bool midpointRequired=true) {
        if(busy_ || now<last_) { fault_=true;ready_=false;return; }
        last_=now;
        ready_=false;
        if(fault_ || generation<=generation_) {invalidate();return;}
        generation_=generation;
        if(nextNormal<=now || !cleanup || cleanup>=nextNormal-now) return;
        cleanup_=cleanup;
        // Midpoint of measured remaining interval, not a new simulation clock.
        earliest_=midpointRequired ? now+(nextNormal-now)/2 : now;
        deadline_=nextNormal;
        ready_=true;
    }
    void invalidate() {ready_=false;fault_=true;}
    bool fits(Time now,Time cost) const {
        return now<deadline_ && cleanup_<deadline_-now &&
               cost && cost<deadline_-now-cleanup_;
    }
    bool begin(Time now,Time cost,const Context &c) {
        if(busy_) {++counters_.nested;return false;}
        if(now<last_) {invalidate();return false;}
        last_=now;
        if(fault_ || !ready_) return false;
        if(c.generation!=generation_ || !allowedExtra(c)) {ready_=false;return false;}
        if(now<earliest_) return false;
        if(!fits(now,cost)) {
            ++counters_.budgetDenied;ready_=false;return false;
        }
        ++counters_.entered;ready_=false;busy_=true;flag_=1;return true;
    }
    // remainingCost excludes the protected cleanup reserve.
    bool checkpoint(Time now,Time remainingCost,const Context &c) {
        if(!busy_ || fault_) return false;
        if(now<last_ || c.generation!=generation_ || !allowedExtra(c)) {
            ++counters_.aborted;invalidate();return false;
        }
        last_=now;
        if(!fits(now,remainingCost)) {
            ++counters_.budgetDenied;
            ++counters_.aborted;invalidate();return false;
        }
        return true;
    }
    const Telemetry &telemetry() const {return counters_;}
    void end() {flag_=0;busy_=false;ready_=false;}
    unsigned char flag() const {return flag_;}
    bool faulted() const {return fault_;}
};
class Scope {
    Controller &c_;
    bool entered_;
    Scope(const Scope &);
    Scope &operator=(const Scope &);
public:
    Scope(Controller &c,Time now,Time cost,const Context &ctx)
      :c_(c),entered_(c.begin(now,cost,ctx)) {}
    ~Scope() {if(entered_)c_.end();}
    bool entered() const {return entered_;}
    bool checkpoint(Time now,Time cost,const Context &ctx) {
        return entered_ && c_.checkpoint(now,cost,ctx);
    }
};
}
#endif
