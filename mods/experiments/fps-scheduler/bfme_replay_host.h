#ifndef BFME_REPLAY_HOST_H
#define BFME_REPLAY_HOST_H

#include "identical_frame_replay.h"
#include "limiter_window.h"

namespace bfme_render {

// Receives events at the BFME Present, limiter and retirement boundaries.
// Platform must supply live, independently validated render state. No
// payload registers these callbacks until the native lifetime proof exists.
template<class Platform, class Calls = ReplayD3D9>
class BfmeReplayHost {
    typedef SingleLoop::Time Tick;
    enum Phase { IDLE, IN_PRESENT, CAPTURED, READY, WAITING, RETIRING };
    Platform &platform_;
    const bool enabled_;
    const unsigned owner_;
    void *device_;
    Tick epoch_, sequence_, retiredEpoch_;
    unsigned previous_, lastMillis_;
    Phase phase_;
    bool prepared_, fault_, busy_, suspended_;
    IdenticalFrameReplay<BfmeReplayHost, Calls> replay_;

    BfmeReplayHost(const BfmeReplayHost &);
    BfmeReplayHost &operator=(const BfmeReplayHost &);

    bool owned() const { return owner_ && currentThread() == owner_; }
    bool matches() const {
        return owned() && device_ && epoch_ && device() == device_ && deviceEpoch() == epoch_;
    }

public:
    BfmeReplayHost(Platform &platform, Calls &calls, bool enabled = false)
        : platform_(platform), enabled_(enabled), owner_(platform.currentThread()),
          device_(0), epoch_(0), sequence_(0), retiredEpoch_(0), previous_(0), lastMillis_(0),
          phase_(IDLE), prepared_(false), fault_(false), busy_(false), suspended_(false),
          replay_(*this, calls, enabled) {}

    // Invoke for every owner-thread update, including updates without Present.
    void beginUpdate(Tick sequence) {
        if (!enabled_ || !owned() || busy_) return;
        if (!sequence || sequence <= sequence_ || sequence > 0x7fffffffull) fault_ = true;
        sequence_ = sequence;
        phase_ = IDLE;
    }

    // Receives the actual device argument from the regular Present site.
    // Called after successful EndScene, before invoking the original Present.
    bool beforePresent(void *actualDevice) {
        if (!enabled_ || !owned() || busy_ || suspended_ || faulted() || !sequence_) return false;
        if (phase_ != IDLE) {
            phase_ = IDLE;
            fault_ = true;
            return false;
        }
        if (!actualDevice || actualDevice != device() || !deviceEpoch() ||
            !outsideScene() || !verifiedNormalImage() || !verifiedSwapChain()) return false;
        phase_ = IN_PRESENT;
        if (!device_) {
            device_ = actualDevice;
            epoch_ = deviceEpoch();
        }
        if (!matches() || actualDevice != device_) {
            fault_ = true;
            return false;
        }
        busy_ = true;
        if (!prepared_) prepared_ = replay_.prepare();
        const bool captured = prepared_ && replay_.capture(sequence_);
        busy_ = false;
        if (captured) phase_ = CAPTURED;
        return captured;
    }

    // EAX from the matching regular Present. Failures never authorize replay.
    void afterPresent(void *actualDevice, int status) {
        if (!owned() || busy_ || (phase_ != IN_PRESENT && phase_ != CAPTURED)) return;
        if (actualDevice != device_ || !matches() || status != 0) fault_ = true;
        phase_ = phase_ == CAPTURED && !faulted() ? READY : IDLE;
    }

    bool beginWait(unsigned previous, unsigned limit, unsigned entryMillis) {
        if (!owned() || busy_ || phase_ != READY || faulted()) return false;
        phase_ = IDLE;
        const WaitWindow window = waitWindow(previous, entryMillis, limit, 0, 0);
        if (!matches() || !window.remaining) return false;
        previous_ = previous;
        lastMillis_ = entryMillis;
        // A nonzero origin lets the existing scheduler stay monotonic across
        // the native DWORD millisecond wrap. This window ends before the next update.
        if (!replay_.completed(sequenceStart(), sequenceStart() + window.elapsed,
                               sequenceStart() + limit, sequence_)) return false;
        phase_ = WAITING;
        return true;
    }

    bool offer(unsigned copyMillis, unsigned presentMillis, unsigned guardMillis,
               const Context &proof) {
        if (!owned() || busy_ || phase_ != WAITING || faulted() || !matches()) return false;
        const unsigned sampled = platform_.millis();
        if (sampled - previous_ < lastMillis_ - previous_) {
            phase_ = IDLE;
            fault_ = true;
            return false;
        }
        lastMillis_ = sampled;
        busy_ = true;
        const bool presented = replay_.offer(sequenceStart() + (sampled - previous_),
                                             copyMillis, presentMillis, guardMillis, proof);
        busy_ = false;
        return presented;
    }

    void endWait() {
        if (owned() && !busy_) phase_ = IDLE;
    }

    // The engine supplies a pre-reset/map-exit fence while tracked COM
    // references can still legally be released. Old pointers are never
    // dereferenced solely because a new epoch has appeared.
    bool retire() {
        if (!owned() || busy_) return false;
        phase_ = RETIRING;
        busy_ = true;
        const bool closed = replay_.close();
        busy_ = false;
        phase_ = IDLE;
        if (!closed) {
            fault_ = true;
            return false;
        }
        if (replay_.faulted()) fault_ = true;
        prepared_ = false;
        device_ = 0;
        epoch_ = 0;
        return true;
    }

    // Central fence for all owner-thread reset/destroy/map transitions.
    // Block capture before draining. An unsuccessful transition never
    // opens a fresh epoch, even if the native pointer happens to match.
    bool beginTransition() {
        if (!owned() || busy_) return false;
        if (!suspended_) retiredEpoch_ = deviceEpoch();
        suspended_ = true;
        return retire();
    }

    bool finishTransition(bool succeeded) {
        if (!owned() || busy_ || !suspended_ || prepared_ || device_ ||
            faulted() || !succeeded || !device() || deviceEpoch() <= retiredEpoch_) return false;
        suspended_ = false;
        return true;
    }

    bool faulted() const { return fault_ || replay_.faulted(); }

    // Backend contract. These queries are synchronous on the owner thread.
    unsigned currentThread() const { return platform_.currentThread(); }
    Tick deviceEpoch() const { return platform_.deviceEpoch(); }
    void *device() const { return platform_.device(); }
    bool outsideScene() const { return platform_.outsideScene(); }
    bool verifiedSwapChain() const { return platform_.verifiedSwapChain(); }
    bool verifiedOverwrite() const { return platform_.verifiedOverwrite(); }
    bool verifiedNormalImage() const { return platform_.verifiedNormalImage(); }
    bool canReleaseSurfaces(Tick epoch) const {
        return (phase_ == RETIRING || matches()) && platform_.canReleaseSurfaces(epoch);
    }
    Tick now() const { return sequenceStart() + (platform_.millis() - previous_); }

private:
    // Distinct windows retain ordering across updates. DWORD deltas cannot
    // overlap successive windows, even when a native millisecond value wraps.
    Tick sequenceStart() const { return sequence_ * 0x100000000ull + 1; }
};

}
#endif
