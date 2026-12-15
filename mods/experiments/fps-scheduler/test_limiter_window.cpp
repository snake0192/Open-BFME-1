#include "limiter_window.h"
#include <cassert>
#include <cstdio>
using namespace bfme_render;
int main() {
 assert(!waitWindow(100,115,33,4,2).eligible);
 assert(waitWindow(100,117,33,4,2).eligible);
 assert(!waitWindow(100,128,33,4,2).eligible);
 assert(!waitWindow(100,133,33,4,2).eligible);
 assert(!waitWindow(100,99,33,4,2).eligible);
 assert(waitWindow(0xfffffff0u,1,33,4,2).eligible);
 assert(!waitWindow(100,117,0,4,2).eligible);
 assert(!waitWindow(100,117,1000,4,2).eligible);
 assert(!waitWindow(100,117,33,0,2).eligible);
 assert(!waitWindow(100,117,33,4,0xffffffffu).eligible);
 puts("PASS: original deadline, midpoint, budget, wraparound, invalid limits and costs");
}
