#include "single_loop.h"
#include <cassert>
#include <cmath>
using namespace bfme_render;

static double spline(double a,double b,double c,double d,double t) {
    return 0.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t);
}

int main() {
    for(unsigned hz=30;hz<=38;hz+=8) {
        SingleLoop loop;
        Context c;
        c.offline=c.active=c.device=c.snapshot=c.idle=c.normalComplete=SAFE;
        c.ownerThread=c.fxStateSupported=c.uiUnlocked=c.resourcesPinned=SAFE;
        for(int i=0;i<COUNT;++i) c.operation[i]=SAFE;
        unsigned random=23;
        unsigned long long clock=0, sync=0, expected=0;
        for(unsigned cycle=0;cycle<1000;++cycle) {
            assert(spline(cycle-1.0,cycle,cycle+1,cycle+2,1)==
                   spline(cycle,cycle+1,cycle+2,cycle+4,0));
            for(unsigned phase=1;phase<=6;++phase) {
                unsigned n=cycle*6+phase;
                unsigned length=n*1000/hz-(n-1)*1000/hz;
                random=random*1664525u+1013904223u;
                bool overrun=random%11==0, paused=random%7==0, aborted=random%5==0;
                unsigned long long deadline=clock+length*1000;
                unsigned long long end=overrun?deadline+1:clock+1000;
                assert(loop.completed(clock,end,deadline,n)==!overrun);
                c.generation=n;
                c.active=paused?UNSAFE:SAFE;
                SingleLoop::Decision decision=loop.poll(overrun?end:clock+length*500,1,1,c);
                assert(decision.action==(overrun?SingleLoop::DEADLINE_REACHED:
                       paused?SingleLoop::TRANSIENT_SKIP:SingleLoop::PRESENT_SNAPSHOT));
                float ratio;
                assert(SingleLoop::phaseRatioFromNextPhase(phase,6,0.5,ratio));
                assert(ratio>float(phase-1)/6 && ratio<float(phase)/6);
                assert(SingleLoop::phaseRatioFromNextPhase(phase,6,0.999999999999,ratio) && ratio<1);
                unsigned preview=decision.action==SingleLoop::PRESENT_SNAPSHOT && !aborted
                    ? length/2 : 0;
                sync+=preview;
                sync+=length-preview;
                expected+=length;
                assert(sync==expected);
                clock=overrun?end:deadline;
            }
        }
        assert(sync==6000000u/hz);
    }
}
