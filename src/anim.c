#include <math.h>
#include "anim.h"

static unsigned g_rng = 2463534242u;

float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
float lerpf(float a, float b, float t) { return a + (b - a) * t; }
float ease_out_cubic(float t) { t = clampf(t, 0.0f, 1.0f); t = 1.0f - t; return 1.0f - t * t * t; }

float approach(float v, float target, float step) {
    if (v < target) { v += step; if (v > target) v = target; }
    else if (v > target) { v -= step; if (v < target) v = target; }
    return v;
}

float follow(float v, float target, float rate, float dt) {
    return v + (target - v) * (1.0f - expf(-rate * dt));
}

void rng_seed(unsigned s) { g_rng = s ? s : 1u; }

static unsigned rng_u32(void) {
    g_rng ^= g_rng << 13; g_rng ^= g_rng >> 17; g_rng ^= g_rng << 5;
    return g_rng;
}
float rng_f(void) { return (float)(rng_u32() & 0xFFFFFF) / 16777216.0f; }
float rng_range(float a, float b) { return a + (b - a) * rng_f(); }
