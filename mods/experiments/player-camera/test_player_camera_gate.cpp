#include "player_camera_gate.h"
#include <cassert>
#include <iostream>
int main() {
    using namespace player_camera;
    Context c = {};
    assert(!allowed(c));
    unsigned long cases = 0, permits = 0;
    unsigned long combinations = 1;
    for (int i = 0; i < COUNT; ++i) combinations *= 3;
    for (int mode = -1; mode <= 8; ++mode) {
        c.mode = mode;
        for (unsigned long code = 0; code < combinations; ++code) {
            unsigned long n = code;
            bool all_clear = true;
            for (int i = 0; i < COUNT; ++i) {
                c.gate[i] = static_cast<State>(n % 3);
                if (c.gate[i] != CLEAR) all_clear = false;
                n /= 3;
            }
            bool result = allowed(c);
            assert(result == ((mode == 0 || mode == 2) && all_clear));
            ++cases;
            if (result) ++permits;
        }
    }
    assert(permits == 2);
    std::cout << cases << " cases; " << permits << " permitted; PASS\n";
}
