#include <cassert>
#include <iostream>
#include "mem/cache/replacement_policies/smar_tracker.hh"
using gem5::replacement_policy::SMARTracker;
int main() {
    SMARTracker t(2,3,4,128,64);
    auto access = [&](uint64_t pc,uint64_t b){t.advance();t.observe(pc,b);};
    for (uint64_t b=0;b<=7;b++) access(1,b);
    assert(t.behind(1,3) && !t.behind(1,4) && !t.behind(2,0));
    access(1,6); assert(!t.behind(1,20));
    for (uint64_t b=5;b>=2;b--) access(1,b);
    assert(t.behind(1,6) && !t.behind(1,5));
    access(1,2); assert(!t.behind(1,6));
    for (uint64_t b=3;b<=9;b++) access(1,b);
    for(int i=0;i<129;i++) t.advance();
    assert(!t.behind(1,0));
    for (uint64_t b=10;b<=16;b++) access(1,b);
    assert(t.behind(1,10));
    access(2,0); access(3,0); assert(!t.behind(1,10));
    std::cout<<"SMAR tracker tests passed\n";
}
