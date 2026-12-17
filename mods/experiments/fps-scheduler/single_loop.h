#ifndef BFME_SINGLE_LOOP_H
#define BFME_SINGLE_LOOP_H
#include "render_pass_policy.h"

namespace bfme_render {
// Dry run of one owner-thread loop. The engine provides the original interval.
// Decisions never dispatch or change the timing of an authoritative update.
class SingleLoop {
public:
    typedef unsigned long long Time;
    enum Action { WAIT, PRESENT_SNAPSHOT, RETAIL };
    struct Decision { Action action; double fraction; };
    SingleLoop() : start_(0), deadline_(0), generation_(0), last_(0),
                   offered_(false), fault_(false) {}

    bool completed(Time start, Time end, Time deadline, Time generation) {
        if (fault_ || !generation || generation <= generation_ ||
            start < last_ || end < start || deadline <= end) {
            fault_ = true;
            return false;
        }
        start_ = start;
        last_ = end;
        deadline_ = deadline;
        generation_ = generation;
        offered_ = false;
        return true;
    }

    Decision poll(Time now, Time draw, Time cleanup, const Context &context) {
        Decision result = {WAIT, 0.0};
        if (now < last_) fault_ = true;
        last_ = now;
        if (!generation_ || fault_ || context.generation != generation_ ||
            !allowedExtra(context)) {
            fault_ = true;
            result.action = RETAIL;
        } else if (now >= deadline_) {
            result.action = RETAIL;
        } else if (!offered_ && now-start_ >= midpoint(deadline_-start_) &&
                   draw && cleanup && cleanup < deadline_-now &&
                   draw < deadline_-now-cleanup) {
            offered_ = true;
            result.action = PRESENT_SNAPSHOT;
            result.fraction = double(now-start_)/double(deadline_-start_);
        }
        return result;
    }

    static Time midpoint(Time interval) { return interval/2 + interval%2; }

private:
    Time start_, deadline_, generation_, last_;
    bool offered_, fault_;
};
}
#endif
