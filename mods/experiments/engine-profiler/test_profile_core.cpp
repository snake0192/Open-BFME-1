#include "profile_core.h"
#include <cassert>
#include <cstdio>
using namespace bfme_profile;
static Stats get(Window &w,unsigned z) { Stats s; assert(w.snapshot(z,s)); return s; }
int main() {
    Window w;
    assert(w.begin(0,100)); assert(w.end(0,130));
    assert(w.begin(0,140)); assert(w.end(0,150));
    Stats s=get(w,0); assert(s.calls==2 && s.inclusive==40 && s.exclusive==40 && s.peak==30);
    w.reset();
    assert(w.begin(0,10)); assert(w.begin(1,20)); assert(w.begin(2,25));
    assert(w.end(2,30)); assert(w.end(1,40)); assert(w.end(0,60));
    s=get(w,0); assert(s.inclusive==50 && s.exclusive==30);
    s=get(w,1); assert(s.inclusive==20 && s.exclusive==15);
    s=get(w,2); assert(s.inclusive==5 && s.exclusive==5);
    w.reset(); assert(w.begin(0,0)); assert(w.begin(0,1)); assert(w.end(0,3)); assert(w.end(0,5));
    s=get(w,0); assert(s.calls==2 && s.inclusive==7 && s.exclusive==5 && s.peak==5);
    w.reset(); assert(w.begin(0,5)); assert(!w.snapshot(0,s)); assert(!w.end(1,6)); assert(!w.ready()); assert(!w.end(0,7));
    w.reset(); assert(w.begin(0,10)); assert(!w.end(0,9)); assert(!w.snapshot(0,s));
    w.reset(); assert(!w.end(0,0)); assert(!w.ready());
    w.reset(); assert(!w.begin(ZONES,0));
    w.reset(); for(unsigned i=0;i<DEPTH;++i) assert(w.begin(0,i)); assert(!w.begin(0,DEPTH));
    w.reset(); assert(w.begin(0,0)); assert(w.begin(0,0)); assert(w.end(0,~Tick(0))); assert(!w.end(0,~Tick(0))); assert(!w.ready());
    w.reset(); assert(w.begin(0,42)); assert(w.end(0,42)); s=get(w,0); assert(s.calls==1 && s.inclusive==0);
    w.reset(); assert(w.ready()); s=get(w,0); assert(s.calls==0 && s.inclusive==0 && s.exclusive==0 && s.peak==0);
    puts("PASS: aggregation, nesting, recursion, incomplete scope, mismatch, reverse clock, underflow, invalid zone, depth overflow, tick overflow, zero duration, reset");
}
