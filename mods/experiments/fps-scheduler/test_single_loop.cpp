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
    assert(loop.poll(33000,1000,1000,c).action==SingleLoop::RETAIL);
    c.generation=2;
    assert(loop.completed(33000,35000,59316,2));
    assert(loop.poll(46158,12158,1000,c).action==SingleLoop::WAIT);
    c.device=UNSAFE;
    assert(loop.poll(47000,1,1,c).action==SingleLoop::RETAIL);
    c.device=SAFE;
    assert(loop.poll(48000,1,1,c).action==SingleLoop::RETAIL);
    assert(!loop.completed(59316,60000,85000,3));
}
