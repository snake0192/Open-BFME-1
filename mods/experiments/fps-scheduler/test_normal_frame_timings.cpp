#include "normal_frame_timings.h"
#include <cassert>
using namespace bfme_render;
int main() {
    typedef NormalFrameTimings T;
    T timings;
    T::Sample sample;
    assert(timings.beginFrame(1,1,100));
    assert(timings.begin(T::DRAW,1,105));
    assert(timings.begin(T::PRESENT,1,115));
    assert(timings.end(T::PRESENT,1,122));
    assert(timings.end(T::DRAW,1,125));
    assert(timings.begin(T::CLEANUP,1,126));
    assert(timings.end(T::CLEANUP,1,126));
    assert(!timings.finish(2,sample));
    assert(timings.finish(1,sample));
    assert(sample.elapsed[T::DRAW]==20 && sample.elapsed[T::PRESENT]==7);
    assert(sample.present==7 && !timings.finish(1,sample));
    assert(timings.beginFrame(1,2,130));
    assert(timings.begin(T::SNAPSHOT,1,135));
    assert(!timings.end(T::SNAPSHOT,2,136)  );
    assert(timings.beginFrame(1,3,200));
    assert(timings.begin(T::SNAPSHOT,1,207));
    assert(!timings.finish(1,sample));
    assert(!timings.beginFrame(1,4,206));
    assert(timings.beginFrame(1,4,210));
    assert(timings.begin(T::SNAPSHOT,1,210));
    assert(timings.end(T::SNAPSHOT,1,211) && timings.finish(1,sample));
    assert(sample.present==(1u<<T::SNAPSHOT) && sample.elapsed[T::SNAPSHOT]==1);
}
