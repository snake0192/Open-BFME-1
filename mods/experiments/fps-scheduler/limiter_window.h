#ifndef BFME_LIMITER_WINDOW_H
#define BFME_LIMITER_WINDOW_H
namespace bfme_render {
// Original limiter uses unsigned 32-bit milliseconds and wrap-safe subtraction.
// A candidate can only use spare time; never modify the original deadline.
// No engine writes or renderer calls in this adapter.
struct WaitWindow { unsigned elapsed, remaining; bool eligible; };
inline WaitWindow waitWindow(unsigned previous,unsigned now,unsigned limit,
                              unsigned cost,unsigned guard) {
    WaitWindow w;
    w.elapsed=now-previous;w.remaining=0;w.eligible=false;
    if(limit<2 || limit>100 || w.elapsed>=limit) return w;
    w.remaining=limit-w.elapsed;
    // Target half of the original full interval, not half of residual wait.
    if(w.elapsed<(limit+1)/2 || !cost || guard>=w.remaining) return w;
    w.eligible=cost<w.remaining-guard;
    return w;
}
}
#endif
