#include "presentation_session.h"
#include <cassert>
using namespace bfme_render;
static Context safe() {
 Context c;
 c.generation=1;
 c.offline=c.active=c.device=c.snapshot=c.idle=c.normalComplete=SAFE;
 c.ownerThread=c.fxStateSupported=c.uiUnlocked=c.resourcesPinned=SAFE;
 for(int i=0;i<COUNT;++i)c.operation[i]=SAFE;
 return c;
}
int main() {
 Context c=safe();
 PresentationSession s(60,1000000);
 s.normalCompleted(0,33333,1,1000);
 assert(!s.opportunity(0,0,0,33,1,1,1000,c));
 assert(s.opportunity(17000,0,17,33,1,1,1000,c));
 assert(s.marker()==1);
 assert(!s.opportunity(2000000,0,17,33,1,1,1000,c) && s.marker()==1);
 c.resourcesPinned=UNKNOWN;
 assert(!s.checkpoint(18000,1000,c));
 assert(s.fallback() && !s.marker());
 c=safe();
 assert(!s.opportunity(19000,0,19,33,1,1,1000,c));
 PresentationSession budget(60,1000000);
 budget.normalCompleted(13000,33000,1,1000);
 assert(budget.opportunity(17000,0,17,33,1,1,1000,c));
 budget.complete();
 PresentationSession overlap(60,1000000);
 overlap.normalCompleted(0,33333,1,1000);
 assert(!overlap.opportunity(0,0,0,33,1,1,1000,c));
 assert(overlap.opportunity(17000,0,17,33,1,1,1000,c));
 overlap.normalCompleted(18000,50000,2,1000);
 assert(overlap.fallback() && !overlap.marker());
 PresentationSession invalid(120,1000000);
 assert(invalid.fallback());
 PresentationSession normal(30,1000000);
 normal.normalCompleted(0,33333,1,1000);
 assert(!normal.opportunity(0,0,0,33,1,1,1000,c));
 assert(!normal.opportunity(17000,0,17,33,1,1,1000,c));
 PresentationSession lost(60,1000000);
 assert(!lost.opportunity(0,0,0,33,1,1,1000,c));
 assert(!lost.opportunity(1000001,0,17,33,1,1,1000,c));
 assert(!lost.fallback());
}
