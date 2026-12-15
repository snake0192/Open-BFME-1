#include "fps_scheduler.h"
#include <cassert>
#include <cstdio>
using namespace bfme_schedule;
static void rate(unsigned sim,unsigned render) {
    Scheduler s(sim,render,8);unsigned a=0,b=0;
    s.advance(0,true);
    for(U64 t=1000;t<=10000000;t+=1000) {
        Work w=s.advance(t,true);assert(!w.invalid&&!w.overloaded);
        a+=w.sim;b+=w.draw?1:0;
    }
    assert(a==sim*10 && b==render*10);
}
int main() {
    rate(30,60);rate(38,60);rate(30,120);rate(37,59);
    Scheduler p(30,60,8);p.advance(0,true);
    assert(p.advance(100000,true).sim==3);
    assert(p.advance(200000,false).sim==0);
    assert(p.advance(5000000,true).sim==0);
    assert(p.advance(5100000,true).sim==3);
    Scheduler lag(30,60,2);lag.advance(0,true);
    Work w=lag.advance(200000,true);
    assert(w.sim==2 && w.overloaded && !w.draw);
    w=lag.advance(200000,true);assert(w.sim==2 && w.overloaded);
    w=lag.advance(200000,true);assert(w.sim==2 && !w.overloaded);
    Scheduler missed(30,60,8);missed.advance(0,true);
    w=missed.advance(100000,true);assert(w.sim==3 && w.draw);
    assert(!missed.advance(100000,true).draw);
    Scheduler rev(30,60,8);rev.advance(100,true);
    assert(rev.advance(99,true).invalid);assert(rev.advance(101,true).invalid);
    Scheduler suspend(30,60,8);suspend.advance(0,true);
    assert(suspend.advance(1000001,true).invalid);
    Scheduler debt(30,60,1);debt.advance(0,true);
    assert(debt.advance(1000000,true).overloaded);
    assert(debt.advance(2000000,true).invalid);
    Scheduler bad(0,60,8);assert(bad.advance(0,true).invalid);
    Scheduler f(30,60,8);U64 fraction=0;f.advance(0,true);
    f.advance(10000,true);assert(f.fraction(fraction)&&fraction==300000);
    f.advance(10000,false);assert(!f.fraction(fraction));
    puts("PASS: four rate pairs, pause/resume, debt retention, presentation skip, backwards clock, suspend, debt limit, invalid rate, interpolation fraction");
}
