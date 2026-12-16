#ifndef BFME_PRESENTATION_SESSION_H
#define BFME_PRESENTATION_SESSION_H
#include "extra_render_scope.h"
#include "fps_scheduler.h"
#include "limiter_window.h"
namespace bfme_render {
// Offline integration model. Normal simulation remains owned by the engine.
class PresentationSession {
    bfme_schedule::Scheduler cadence_;
    Controller controller_;
    bool fallback_;
public:
    explicit PresentationSession(unsigned rate)
      :cadence_(30,rate,1),fallback_(rate!=30 && rate!=60) {}
    void normalCompleted(Time now,Time deadline,Time generation,Time cleanup) {
        controller_.normalCompleted(now,deadline,generation,cleanup);
        if(controller_.faulted()) abort();
    }
    bool opportunity(Time now,unsigned previousMs,unsigned nowMs,unsigned limitMs,
                     unsigned costMs,unsigned guardMs,Time cost,
                     const Context &context) {
        if(fallback_) return false;
        bfme_schedule::Work work=cadence_.advance(now,true);
        if(work.invalid || work.overloaded) {abort();return false;}
        if(!allowedExtra(context)) {abort();return false;}
        if(!work.draw || !waitWindow(previousMs,nowMs,limitMs,costMs,guardMs).eligible)
            return false;
        const bool entered=controller_.begin(now,cost,context);
        if(controller_.faulted()) abort();
        return entered;
    }
    bool checkpoint(Time now,Time cost,const Context &context) {
        if(fallback_) return false;
        if(!controller_.checkpoint(now,cost,context)) {abort();return false;}
        return true;
    }
    void complete() {controller_.end();}
    void abort() {controller_.invalidate();controller_.end();fallback_=true;}
    bool fallback() const {return fallback_;}
    unsigned char marker() const {return controller_.flag();}
};
}
#endif
