#ifndef BFME_SINGLE_LOOP_H
#define BFME_SINGLE_LOOP_H
#include "render_pass_policy.h"

namespace bfme_render {
// Dry run of one owner-thread loop. The engine provides the original interval.
// Decisions never dispatch or change the timing of an authoritative update.
class SingleLoop {
public:
    typedef unsigned long long Time;
    enum Action { WAIT, PRESENT_SNAPSHOT, DEADLINE_REACHED, TRANSIENT_SKIP, BUDGET_DENIED, LATCHED_FAULT };
    struct Decision { Action action; double fraction; };
    SingleLoop() : start_(0), deadline_(0), generation_(0), last_(0),
                   offered_(false), fault_(false), recovering_(false) {}

    bool completed(Time start, Time end, Time deadline, Time generation) {
        if (fault_ || !generation || generation <= generation_ ||
            (generation_ && start < start_) || end < last_ || end < start || deadline < start) {
            fault_ = true;
            return false;
        }
        start_ = start;
        last_ = end;
        deadline_ = deadline;
        generation_ = generation;
        offered_ = recovering_ || end >= deadline;
        return !offered_;
    }

    Decision poll(Time now, Time draw, Time cleanup, const Context &context) {
        Decision result = {WAIT, 0.0};
        if (now < last_) fault_ = true;
        last_ = now;
        if (context.ownerThread == UNSAFE) fault_ = true;
        if (fault_) result.action = LATCHED_FAULT;
        else if (!generation_ || deadline_ == start_) result.action = TRANSIENT_SKIP;
        else if (now >= deadline_) result.action = DEADLINE_REACHED;
        else if (recovering_) result.action = TRANSIENT_SKIP;
        else if (context.generation != generation_ || !allowedExtra(context) ||
                 now-start_ > latest(deadline_-start_)) {
            offered_ = true;
            result.action = TRANSIENT_SKIP;
        } else if (!offered_ && now-start_ >= midpoint(deadline_-start_)) {
            offered_ = true;
            if(!draw || !cleanup || cleanup>=deadline_-now ||
               draw>=deadline_-now-cleanup) result.action=BUDGET_DENIED;
            else {
                result.action = PRESENT_SNAPSHOT;
                result.fraction = double(now-start_)/double(deadline_-start_);
            }
        }
        return result;
    }

    Time deadline() const { return deadline_; }

    static Time midpoint(Time interval) { return interval/2 + interval%2; }

    // 70 percent of the whole interval, without overflowing a tick count.
    static Time latest(Time interval) { return interval/10*7 + interval%10*7/10; }

    void onDeviceReset() { recovering_ = true; offered_ = true; }
    void onDeviceRecovered() { recovering_ = false; }

    static bool phaseRatioFromCompletedPhase(unsigned completedPhase, unsigned counter,
                                             double fraction, float &ratio) {
        if (!completedPhase || completedPhase >= 6 || completedPhase >= counter) return false;
        return phaseRatioFromNextPhase(completedPhase+1,counter,fraction,ratio);
    }

    static bool phaseRatioFromNextPhase(unsigned phase, unsigned counter, double fraction, float &ratio) {
        if (phase < 1 || phase > 6 || phase > counter ||
            !(fraction > 0.0 && fraction < 1.0)) return false;
        ratio = float((phase-1+fraction)/counter);
        if (ratio >= 1.0f) ratio = 0.99999994f;
        return true;
    }

private:
    Time start_, deadline_, generation_, last_;
    bool offered_, fault_, recovering_;
};
}
#endif
