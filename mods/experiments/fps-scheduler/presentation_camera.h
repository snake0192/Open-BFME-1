#ifndef BFME_PRESENTATION_CAMERA_H
#define BFME_PRESENTATION_CAMERA_H
#include "normal_frame_pipeline.h"
#include <cfloat>
#include <cmath>

namespace bfme_render {

typedef SingleLoop::Time CameraTick;

// Value data only, with no view, renderer or resource references. The
// native producer must issue a new identity for a view replacement/cut.
struct CameraPose {
    unsigned identity;
    CameraTick epoch, generation;
    double position[3], rotation[4];
};

inline bool cameraScalar(double value) {
    return value>=-FLT_MAX && value<=FLT_MAX;
}

inline bool blendCamera(const CameraPose &previous,const CameraPose &current,
                        double fraction,CameraPose &pose) {
    if(!current.identity || previous.identity!=current.identity ||
       !current.epoch || previous.epoch!=current.epoch ||
       !(fraction>=0 && fraction<=1)) return false;
    double dot=0, previousLength=0, currentLength=0;
    for(unsigned i=0;i<4;++i) {
        const double a=previous.rotation[i], b=current.rotation[i];
        if(!cameraScalar(a) || !cameraScalar(b)) return false;
        dot+=a*b;
        previousLength+=a*a;
        currentLength+=b*b;
    }
    // Reject invalid producer pose data instead of normalizing arbitrary
    // matrices or extrapolating across a cut.
    if(std::fabs(previousLength-1)>.001 || std::fabs(currentLength-1)>.001)
        return false;
    CameraPose result=current;
    double length=0;
    for(unsigned i=0;i<4;++i) {
        const double end=dot<0?-current.rotation[i]:current.rotation[i];
        result.rotation[i]=(1-fraction)*previous.rotation[i]+fraction*end;
        length+=result.rotation[i]*result.rotation[i];
    }
    const double inverse=1/std::sqrt(length);
    for(unsigned i=0;i<4;++i) result.rotation[i]*=inverse;
    for(unsigned i=0;i<3;++i) {
        if(!cameraScalar(previous.position[i]) || !cameraScalar(current.position[i])) return false;
        result.position[i]=(1-fraction)*previous.position[i]+fraction*current.position[i];
    }
    pose=result;
    return true;
}

// Offline transaction over a deliberately narrow backend interface. The
// backend owns a saved binding (including any pinned previous camera);
// clone and binding handles remain owned until retire confirms release.
// Restore must restore *all* transient renderer state, including failure
// after partial bind. Across an epoch, retire requires proved teardown.
// No retail backend or invocation from the normal loop is installed.
template<class Backend,class Pipeline>
class PresentationCamera {
    Backend &backend_;
    Pipeline &pipeline_;
    unsigned owner_, saved_, clone_;
    CameraTick epoch_;
    bool enabled_, busy_, fault_;

    PresentationCamera(const PresentationCamera &);
    PresentationCamera &operator=(const PresentationCamera &);

    bool current(CameraTick epoch) const {
        return owner_ && backend_.currentThread()==owner_ && backend_.deviceEpoch()==epoch;
    }

    bool beforeDeadline(CameraTick &previous,CameraTick deadline) {
        const CameraTick now=backend_.now();
        if(now<previous || now>=deadline) return false;
        previous=now;
        return true;
    }

    bool drain() {
        if(!saved_) return true;
        if(!owner_ || backend_.currentThread()!=owner_ ||
           !backend_.retireCamera(saved_,clone_,epoch_)) return false;
        saved_=clone_=0;
        return true;
    }

public:
    PresentationCamera(Backend &backend,Pipeline &pipeline,bool enabled=false)
        :backend_(backend),pipeline_(pipeline),owner_(backend.currentThread()),
         saved_(0),clone_(0),epoch_(0),enabled_(enabled),busy_(false),fault_(false) {}

    bool faulted() const { return fault_; }
    bool hasPendingRetirement() const { return saved_!=0; }
    // The host must keep the transaction alive while retirement is pending.
    bool drainRetirement() {
        if(busy_) return false;
        busy_=true;
        const bool released=drain();
        busy_=false;
        return released;
    }

    bool offer(CameraTick now,CameraTick drawCost,CameraTick presentCost,CameraTick restoreCost,
               const Context &context,const CameraPose &previous,const CameraPose &currentPose,
               bool interpolate) {
        if(!enabled_ || busy_ || fault_ || saved_ || !current(currentPose.epoch)) return false;
        if(!context.generation || currentPose.generation!=context.generation ||
           (interpolate && previous.generation!=currentPose.generation-1)) return false;
        const CameraTick deadline=pipeline_.deadline();
        if(deadline<=now || !restoreCost || restoreCost>=deadline-now ||
           !presentCost || presentCost>=deadline-now-restoreCost ||
           !drawCost || drawCost>=deadline-now-restoreCost-presentCost) return false;
        const SingleLoop::Decision decision=
            pipeline_.poll(now,drawCost+presentCost,restoreCost,currentPose.epoch,context);
        if(decision.action!=SingleLoop::PRESENT_SNAPSHOT) return false;

        busy_=true;
        epoch_=currentPose.epoch;
        bool presented=false;
        bool bound=false;
        CameraTick sampled=now;
        try {
            CameraPose pose;
            const bool valid=blendCamera(interpolate?previous:currentPose,currentPose,
                                         interpolate?decision.fraction:1.0,pose);
            if(valid && current(epoch_)) saved_=backend_.saveBinding();
            if(saved_ && current(epoch_)) clone_=backend_.cloneCamera(pose.identity);
            if(clone_ && current(epoch_) && (!interpolate || backend_.setPose(clone_,pose))) {
                // Flag before calling bind, which can fail after modifying state.
                bound=true;
                if(current(epoch_) && backend_.bindCamera(clone_) && current(epoch_) &&
                   beforeDeadline(sampled,deadline-restoreCost-presentCost-drawCost) &&
                   backend_.drawSnapshot(pipeline_.snapshots,epoch_,context.generation) &&
                   current(epoch_) && beforeDeadline(sampled,deadline-restoreCost-presentCost))
                    presented=backend_.present();
            }
        } catch(...) {
            fault_=true;
        }

        // Restoration and retirement callbacks must be non-throwing.
        // An epoch change invalidates the saved slot. Keep owners until
        // the backend can prove it has torn down the old binding.
        const bool restored=!bound || (current(epoch_) && backend_.restoreBinding(saved_,clone_));
        const bool retired=drain();
        const CameraTick finished=backend_.now();
        if(!presented || !restored || !retired || !current(epoch_) ||
           finished<sampled || finished>=deadline) fault_=true;
        pipeline_.endOffer();
        busy_=false;
        return presented && !fault_;
    }
};
}
#endif
