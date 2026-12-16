#include "extra_render_scope.h"
#include <cassert>
#include <cstdio>
using namespace bfme_render;
static Context safe() {
 Context c;
 c.generation=1;
 c.ownerThread=c.fxStateSupported=c.uiUnlocked=c.resourcesPinned=SAFE;
 c.offline=c.active=c.device=c.snapshot=c.idle=c.normalComplete=SAFE;
 for(int i=0;i<COUNT;++i)c.operation[i]=SAFE;
 return c;
}
int main() {
 Context c=safe();
 Controller a;
 assert(!a.begin(0,100,c));
 a.normalCompleted(1000,34000,1,100);
 assert(!a.begin(16000,2000,c));
 { Scope s(a,17500,2000,c);assert(s.entered() && a.flag()==1);
   Scope nested(a,18000,100,c);assert(!nested.entered() && a.flag()==1);
   assert(s.checkpoint(18000,1500,c)); }
 assert(a.flag()==0 && !a.begin(19000,100,c));
 c.generation=2;a.normalCompleted(34000,67000,2,100);
 { Scope s(a,50500,1000,c);assert(s.entered());
   Context lost=c;lost.device=UNKNOWN;
   assert(!s.checkpoint(51000,500,lost));assert(a.flag()==1 && a.faulted()); }
 assert(a.flag()==0);
 a.normalCompleted(67000,100000,3,100);assert(!a.begin(85000,100,c));
 c=safe();
 Controller b;b.normalCompleted(0,33000,1,100);
 assert(!b.begin(17000,16000,c));assert(!b.begin(18000,100,c));
 Controller d;d.normalCompleted(0,33000,1,100);
 try { Scope s(d,17000,2000,c);assert(s.entered());throw 1; }
 catch(int) {assert(d.flag()==0);}
 Controller e;e.normalCompleted(100,33100,1,100);
 assert(!e.begin(99,10,c)&&e.faulted());
 Controller f;f.normalCompleted(0,33000,1,100);
 {Scope s(f,17000,1000,c);assert(s.entered());
  f.normalCompleted(18000,51000,1,100);assert(f.faulted());}
 assert(f.flag()==0);
 assert(a.telemetry().entered==2 && a.telemetry().nested==1);
 assert(a.telemetry().aborted==1 && b.telemetry().budgetDenied==1);
 const Time times[]={16999,18000,32000,33000,34000,18000};
 const Time costs[]={1,0,1000,1,1,~Time(0)};
 for(unsigned i=0;i<sizeof(times)/sizeof(times[0]);++i) {
   Controller g;g.normalCompleted(0,33000,1,100);
   {
     Scope s(g,17000,2000,c);assert(s.entered());
     assert(!s.checkpoint(times[i],costs[i],c));
     assert(!s.checkpoint(18500,1,c));
     assert(g.faulted() && g.telemetry().aborted==1);
     assert(g.telemetry().budgetDenied==(i==0?0u:1u));
   }
   assert(!g.flag() && !g.begin(19000,1,c));
 }
 Controller stale;stale.normalCompleted(0,33000,1,100);
 Context swapped=c;swapped.generation=2;
 assert(!stale.begin(17000,200,swapped));
 assert(!stale.begin(17000,200,c));
 stale.normalCompleted(33000,66000,1,100);
 assert(stale.faulted());
 Controller changed;changed.normalCompleted(0,33000,1,100);
 {Scope scope(changed,17000,200,c);assert(scope.entered());
  assert(!scope.checkpoint(18000,100,swapped));}
 assert(!changed.flag() && changed.faulted());
 Controller reserve;reserve.normalCompleted(0,33000,1,500);
 {Scope scope(reserve,17000,15499,c);assert(scope.entered());
  assert(!scope.checkpoint(18000,14500,c));}
 assert(reserve.telemetry().budgetDenied==1);
 Controller missing;missing.normalCompleted(0,33000,1,0);
 assert(!missing.begin(17000,1,c));
 Controller overflow;overflow.normalCompleted(0,33000,1,~Time(0));
 assert(!overflow.begin(17000,1,c));
 puts("PASS: midpoint, deadline budget, single pass, nested refusal, lost context, exception cleanup, reversed clock, normal overlap");
}
