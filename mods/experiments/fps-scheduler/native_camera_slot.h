#ifndef BFME_NATIVE_CAMERA_SLOT_H
#define BFME_NATIVE_CAMERA_SLOT_H
#include "presentation_camera.h"

namespace bfme_render {

// Callable only after the pinned x86 image contract is checked by the
// host. No call site installs these entry points into the game.
#if defined(_MSC_VER) && defined(_M_IX86)
#define BFME_CAMERA_THISCALL __thiscall
#elif defined(__GNUC__) && defined(__i386__)
#define BFME_CAMERA_THISCALL __attribute__((thiscall))
#endif
#ifdef BFME_CAMERA_THISCALL
struct NativeCameraCalls {
    explicit NativeCameraCalls(unsigned char *image):image_(image) {}
    void *clone(void *camera) const {
        typedef void *(BFME_CAMERA_THISCALL *Clone)(void *);
        return reinterpret_cast<Clone>(image_+0x932b50)(camera);
    }
    void retain(void *camera) const { refCall(0x87530,camera); }
    void release(void *camera) const { refCall(0x87540,camera); }
    void setTransform(void *camera,const float (&matrix)[12]) const {
        typedef void (BFME_CAMERA_THISCALL *Set)(void *,const float *);
        reinterpret_cast<Set>(image_+0x9312f0)(camera,matrix);
    }
private:
    unsigned char *image_;
    void refCall(unsigned rva,void *camera) const {
        typedef void (BFME_CAMERA_THISCALL *Ref)(void *);
        reinterpret_cast<Ref>(image_+rva)(camera);
    }
};
#undef BFME_CAMERA_THISCALL
#endif

// The host gates slot access on a live, quiescent renderer and validates
// native camera identity before allowing a ref operation. A release
// fence is stronger than an epoch change: no render consumer may still
// dereference the clone. All methods run serialized, on the owner thread.
template<class Host,class Calls>
class NativeCameraSlot {
    typedef unsigned long long Ticket;
    Host &host_;
    Calls &calls_;
    const unsigned owner_;
    void *clone_, *previous_;
    void **slot_;
    Ticket epoch_, identity_, projection_;
    bool fault_;

    NativeCameraSlot(const NativeCameraSlot &);
    NativeCameraSlot &operator=(const NativeCameraSlot &);

    bool owned() const { return owner_ && host_.currentThread()==owner_; }
    bool current() const { return owned() && epoch_ && host_.deviceEpoch()==epoch_; }

public:
    NativeCameraSlot(Host &host,Calls &calls)
        :host_(host),calls_(calls),owner_(host.currentThread()),clone_(0),
         previous_(0),slot_(0),epoch_(0),identity_(0),projection_(0),fault_(false) {}

    bool prepare(void *source,Ticket identity,Ticket projection,const Context &proof) {
        if(!owned() || slot_ || fault_ || !identity || !projection || !allowedExtra(proof) ||
           !host_.deviceEpoch() || !host_.liveCamera(source)) return false;
        if(clone_ && current() && identity_==identity && projection_==projection) return true;
        if(!close()) return false;
        epoch_=host_.deviceEpoch();
        identity_=identity;
        projection_=projection;
        clone_=calls_.clone(source);
        return clone_!=0;
    }

    bool setPose(const CameraPose &pose) {
        if(!current() || !clone_ || slot_ || fault_ || pose.epoch!=epoch_ ||
           pose.identity!=identity_) return false;
        CameraPose checked;
        if(!blendCamera(pose,pose,1,checked)) return false;
        const double x=checked.rotation[0], y=checked.rotation[1],
                     z=checked.rotation[2], w=checked.rotation[3];
        const float matrix[12] = {
            float(1-2*(y*y+z*z)), float(2*(x*y-z*w)), float(2*(x*z+y*w)), float(checked.position[0]),
            float(2*(x*y+z*w)), float(1-2*(x*x+z*z)), float(2*(y*z-x*w)), float(checked.position[1]),
            float(2*(x*z-y*w)), float(2*(y*z+x*w)), float(1-2*(x*x+y*y)), float(checked.position[2])
        };
        calls_.setTransform(clone_,matrix);
        return true;
    }

    bool bind(const Context &proof) {
        if(!current() || !clone_ || slot_ || fault_ || !allowedExtra(proof)) return false;
        if(!host_.rendererQuiescent()) return false;
        void **slot=host_.meshCameraSlot();
        if(!slot || *slot==clone_ || !host_.liveCamera(*slot)) return false;
        previous_=*slot;
        calls_.retain(previous_);
        slot_=slot;
        *slot_=clone_;
        return true;
    }

    bool restore() {
        if(!owned()) return false;
        if(!slot_) return true;
        // A replaced renderer or unexpected writer invalidates the slot.
        // Leave the two owning references intact until the host can drain.
        if(!current() || host_.meshCameraSlot()!=slot_) {
            fault_=true;
            return false;
        }
        // A temporary non-quiescent point may be retried at the flush fence.
        if(!host_.rendererQuiescent()) return false;
        if(*slot_!=clone_ && !host_.ownsCameraSlotWrite(slot_,clone_,*slot_,epoch_)) {
            fault_=true;
            return false;
        }
        *slot_=previous_;
        slot_=0;
        calls_.release(previous_);
        previous_=0;
        return true;
    }

    bool close() {
        if(!owned()) return false;
        if(!clone_) return true;
        if(slot_) {
            if(current() && !restore()) return false;
            if(slot_ && !host_.retiredEpoch(epoch_)) return false;
        }
        if(!host_.canRetireCamera(clone_,epoch_)) return false;
        if(previous_) calls_.release(previous_);
        calls_.release(clone_);
        clone_=previous_=0;
        slot_=0;
        epoch_=identity_=projection_=0;
        return true;
    }

    bool faulted() const { return fault_; }
    bool hasCamera() const { return clone_!=0; }
};
}
#endif
