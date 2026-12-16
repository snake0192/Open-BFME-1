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
 assert(allowedExtra(c));
 for(int i=0;i<COUNT;++i) {
  Operation o=static_cast<Operation>(i);
  assert(execute(NORMAL,o,c));
  assert(execute(EXTRA,o,c)==(i>=VIEW_DRAW));
 }
 for(int i=VIEW_DRAW;i<COUNT;++i) {
  c.operation[i]=UNKNOWN;assert(!allowedExtra(c));
  c.operation[i]=UNSAFE;assert(!allowedExtra(c));c.operation[i]=SAFE;
 }
 Evidence *g[]={&c.offline,&c.active,&c.device,&c.snapshot,&c.idle,&c.normalComplete};
 for(unsigned i=0;i<sizeof(g)/sizeof(g[0]);++i) {
  *g[i]=UNKNOWN;assert(!allowedExtra(c));
  *g[i]=UNSAFE;assert(!allowedExtra(c));*g[i]=SAFE;
 }
 assert(!execute(EXTRA,COUNT,c));
 puts("PASS: normal path, forbidden updates, render evidence, six context gates, invalid operation");
}
