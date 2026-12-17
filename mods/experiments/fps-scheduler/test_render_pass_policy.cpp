#include "render_pass_policy.h"
#include <cassert>
#include <cstdio>
using namespace bfme_render;
int main() {
 Context c;
 assert(!allowedExtra(c));
 for(int i=0;i<COUNT;++i) assert(c.operation[i]==UNKNOWN);
 c.offline=c.active=c.device=c.snapshot=c.idle=c.normalComplete=SAFE;
 for(int i=0;i<COUNT;++i)c.operation[i]=SAFE;
 c.ownerThread=c.fxStateSupported=c.uiUnlocked=c.resourcesPinned=SAFE;
 assert(!allowedExtra(c));
 c.generation=1;
 assert(allowedExtra(c));
 for(int i=0;i<COUNT;++i) {
  Operation o=static_cast<Operation>(i);
  assert(execute(NORMAL,o,c));
  bool draw=o==VIEW_DRAW || o==SHADOW_DRAW || o==PARTICLE_DRAW ||
            o==UI_DRAW || o==PRESENT || o==RENDER_ENTRY || o==RENDER_EXIT;
  assert(execute(EXTRA,o,c)==draw);
 }
 for(int i=VIEW_DRAW;i<COUNT;++i) {
  if(!presentationOperation(static_cast<Operation>(i))) continue;
  c.operation[i]=UNKNOWN;assert(!allowedExtra(c));
  c.operation[i]=UNSAFE;assert(!allowedExtra(c));c.operation[i]=SAFE;
 }
 Evidence *g[]={&c.offline,&c.active,&c.device,&c.snapshot,&c.idle,&c.normalComplete,
                &c.ownerThread,&c.fxStateSupported,&c.uiUnlocked,&c.resourcesPinned};
 for(unsigned i=0;i<sizeof(g)/sizeof(g[0]);++i) {
  *g[i]=UNKNOWN;assert(!allowedExtra(c));
  *g[i]=UNSAFE;assert(!allowedExtra(c));*g[i]=SAFE;
 }
 assert(!execute(EXTRA,COUNT,c));
 puts("PASS: normal path, forbidden updates, render evidence, context and snapshot gates, invalid operation");
}
