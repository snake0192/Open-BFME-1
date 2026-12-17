#include "single_loop.h"
#include <cassert>
using namespace bfme_render;

int main() {
    Context c;
    c.generation=1;
    c.offline=c.active=c.device=c.snapshot=c.idle=c.normalComplete=SAFE;
    c.ownerThread=c.fxStateSupported=c.uiUnlocked=c.resourcesPinned=SAFE;
    for(int i=0;i<COUNT;++i) c.operation[i]=SAFE;
    SingleLoop loop;
    assert(loop.completed(0,13000,33000,1));
    assert(loop.poll(16499,1000,1000,c).action==SingleLoop::WAIT);
    SingleLoop::Decision middle=loop.poll(16500,1000,1000,c);
    assert(middle.action==SingleLoop::PRESENT_SNAPSHOT && middle.fraction==0.5);
    assert(loop.poll(17000,1000,1000,c).action==SingleLoop::WAIT);
    assert(loop.poll(33000,1000,1000,c).action==SingleLoop::DEADLINE_REACHED);
    c.generation=2;
    assert(loop.completed(33000,35000,59316,2));
    assert(loop.poll(46158,12158,1000,c).action==SingleLoop::BUDGET_DENIED);
    c.device=UNSAFE;
    assert(loop.poll(47000,1,1,c).action==SingleLoop::TRANSIENT_SKIP);
    c.device=SAFE;
    assert(loop.poll(48000,1,1,c).action==SingleLoop::WAIT);
    assert(!loop.completed(59316,85001,85000,3));
    assert(loop.poll(85001,1,1,c).action==SingleLoop::DEADLINE_REACHED);
    assert(loop.completed(85001,86000,118001,4));
    c.generation=4;
    assert(loop.poll(109000,1,1,c).action==SingleLoop::TRANSIENT_SKIP);
    assert(loop.poll(108999,1,1,c).action==SingleLoop::LATCHED_FAULT);
    SingleLoop recovery;
    c.generation=1;
    assert(!recovery.completed(0,20,0,1));
    assert(recovery.poll(20,1,1,c).action==SingleLoop::TRANSIENT_SKIP);
    recovery.onDeviceReset();
    c.generation=2;
    assert(!recovery.completed(30,40,130,2));
    recovery.onDeviceRecovered();
    assert(recovery.poll(80,1,1,c).action!=SingleLoop::PRESENT_SNAPSHOT);
    c.generation=3;
    assert(recovery.completed(130,140,230,3));
    assert(recovery.poll(180,1,1,c).action==SingleLoop::PRESENT_SNAPSHOT);
    float ratio=0;
    assert(SingleLoop::phaseRatioFromCompletedPhase(5,6,0.5,ratio));
    assert(ratio>5.0f/6 && ratio<1.0f);
    assert(!SingleLoop::phaseRatioFromCompletedPhase(6,6,0.5,ratio));
}
