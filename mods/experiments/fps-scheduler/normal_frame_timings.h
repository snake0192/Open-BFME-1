#ifndef BFME_NORMAL_FRAME_TIMINGS_H
#define BFME_NORMAL_FRAME_TIMINGS_H

namespace bfme_render {

// Receives caller timestamps only. No timer, allocation, I/O or engine hook.
class NormalFrameTimings {
public:
    typedef unsigned long long Tick;
    enum Stage { DRAW, PRESENT, CLEANUP, SNAPSHOT, STAGE_COUNT };
    struct Sample {
        Tick frame;
        Tick elapsed[STAGE_COUNT];
        unsigned present;
    };

    NormalFrameTimings():last_(0),owner_(0),open_(0),failed_(true) {
        sample_.frame=0;
    }

    bool beginFrame(unsigned thread,Tick frame,Tick now) {
        if(!thread || frame<=sample_.frame || (owner_ && owner_!=thread) ||
           (sample_.frame && now<last_) || open_) {
            failed_=true;
            open_=0;
            return false;
        }
        owner_=thread;
        sample_.frame=frame;
        sample_.present=0;
        for(unsigned i=0;i<STAGE_COUNT;++i) sample_.elapsed[i]=0;
        last_=now;
        failed_=false;
        return true;
    }

    bool begin(Stage stage,unsigned thread,Tick now) {
        if(!check(stage,thread,now)) return false;
        const unsigned bit=1u<<stage;
        if((open_|sample_.present)&bit) { failed_=true; open_=0; return false; }
        starts_[stage]=now;
        open_|=bit;
        return true;
    }

    bool end(Stage stage,unsigned thread,Tick now) {
        if(!check(stage,thread,now)) return false;
        const unsigned bit=1u<<stage;
        if(!(open_&bit)) { failed_=true; open_=0; return false; }
        sample_.elapsed[stage]=now-starts_[stage];
        sample_.present|=bit;
        open_&=~bit;
        return true;
    }

    bool finish(unsigned thread,Sample &out) {
        if(thread!=owner_) return false;
        if(failed_ || open_ || !sample_.present) { failed_=true; open_=0; return false; }
        out=sample_;
        failed_=true;
        return true;
    }

private:
    bool check(Stage stage,unsigned thread,Tick now) {
        if(failed_ || stage<0 || stage>=STAGE_COUNT || thread!=owner_ || now<last_) {
            failed_=true;
            open_=0;
            return false;
        }
        last_=now;
        return true;
    }

    Sample sample_;
    Tick starts_[STAGE_COUNT],last_;
    unsigned owner_,open_;
    bool failed_;
};
}
#endif
