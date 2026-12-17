#ifndef BFME_PRESENTATION_SESSION_H
#define BFME_PRESENTATION_SESSION_H
#include "extra_render_scope.h"
#include "limiter_window.h"
namespace bfme_render {
// Offline integration model. Normal simulation remains owned by the engine.
class PresentationSession {
    unsigned rate_;
    const Time ticksPerSecond_;
    Time last_;
    bool sampled_;
    Controller controller_;
    bool fallback_;
public:
    explicit PresentationSession(unsigned rate,Time ticksPerSecond)
      :rate_(rate),ticksPerSecond_(ticksPerSecond),last_(0),sampled_(false),fallback_(!ticksPerSecond || (rate!=30 && rate!=60)) {}
    void normalCompleted(Time now,Time deadline,Time generation,Time cleanup) {
        controller_.normalCompleted(now,deadline,generation,cleanup,false);
        if(controller_.faulted()) abort();
    }
    bool opportunity(Time now,unsigned previousMs,unsigned nowMs,unsigned limitMs,
                     unsigned costMs,unsigned guardMs,Time cost,
                     const Context &context) {
        if(fallback_ || controller_.flag()) return false;
        if (sampled_ && now < last_) {
            abort();
            return false;
        }
        if (sampled_ && now-last_ > ticksPerSecond_) {
            controller_.end();
            last_=now;
            return false;
        }
        sampled_=true;
        last_=now;
        if(!allowedExtra(context)) {
            if(context.ownerThread==UNSAFE || controller_.flag()) abort();
            else controller_.end();
            return false;
        }
        if(rate_!=60 || !waitWindow(previousMs,nowMs,limitMs,costMs,guardMs).eligible)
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
