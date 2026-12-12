#include <math.h>
#include "particles.h"
#include "anim.h"
#include "render.h"
#include "art_layout.h"

#define MAX_P 110
enum { K_EMBER, K_SPIRIT, K_DUST, K_SPARK, K_SMOKE };
#define MAX_AMBIENT 15      /* fumo/polvere/braci/spiriti contemporanei (le scintille del menu sono a parte) */

typedef struct { float x, y, vx, vy, age, life, phase; int kind, size, alive; } Particle;

static Particle g_p[MAX_P];
static float g_acc_ember, g_acc_spirit, g_acc_dust, g_acc_smoke;

static int ambient_alive(void) {
    int i, n = 0;
    for (i = 0; i < MAX_P; i++) if (g_p[i].alive && g_p[i].kind != K_SPARK) n++;
    return n;
}
static const float k_size_px[3] = { 6.0f, 10.0f, 16.0f };

static Particle *spawn(void) {
    int i;
    for (i = 0; i < MAX_P; i++) if (!g_p[i].alive) { g_p[i].alive = 1; g_p[i].age = 0; g_p[i].phase = rng_range(0, 6.28f); return &g_p[i]; }
    return 0;
}

void particles_init(void) {
    int i;
    for (i = 0; i < MAX_P; i++) g_p[i].alive = 0;
    g_acc_ember = g_acc_spirit = g_acc_dust = g_acc_smoke = 0;
    rng_seed(20260611u);
}

void particles_burst(float x, float y, int n) {
    int i;
    for (i = 0; i < n; i++) {
        Particle *p = spawn();
        float a, s;
        if (!p) return;
        a = rng_range(-1.3f, 1.3f); s = rng_range(60, 150);
        p->kind = K_SPARK; p->size = (rng_f() < 0.5f) ? 0 : 1;
        p->x = x; p->y = y; p->vx = -cosf(a) * s * 0.5f + s * 0.2f; p->vy = sinf(a) * s - 20.0f;
        p->life = rng_range(0.35f, 0.7f);
    }
}

void particles_update(float dt) {
    int i;
    /* emissione: faville dal teschio e dalle candele, spiriti dal cerchio runico, polvere ovunque */
    g_acc_ember += dt * 1.3f; g_acc_spirit += dt * 0.9f; g_acc_dust += dt * 0.8f; g_acc_smoke += dt * 1.1f;
    if (ambient_alive() >= MAX_AMBIENT) g_acc_ember = g_acc_spirit = g_acc_dust = g_acc_smoke = 0.0f;   /* tetto 15 */
    while (g_acc_ember >= 1.0f) {
        Particle *p = spawn(); g_acc_ember -= 1.0f;
        if (p) {
            p->kind = K_EMBER; p->size = (rng_f() < 0.6f) ? 0 : 1;
            { int c = (int)(rng_f() * ART_FLAME_COUNT); if (c >= ART_FLAME_COUNT) c = ART_FLAME_COUNT - 1;
                p->x = ART_FLAMES[c][0] + rng_range(-3, 3); p->y = ART_FLAMES[c][1] - ART_FLAMES[c][2]; }
            p->vx = rng_range(-6, 10); p->vy = -rng_range(18, 44); p->life = rng_range(2.0f, 3.8f);
        }
    }
    while (g_acc_smoke >= 1.0f) {    /* fumo sottile che sale dalle candele */
        Particle *p = spawn(); g_acc_smoke -= 1.0f;
        if (p) {
            int c = (int)(rng_f() * ART_FLAME_COUNT); if (c >= ART_FLAME_COUNT) c = ART_FLAME_COUNT - 1;
            p->kind = K_SMOKE; p->size = 2;
            p->x = ART_FLAMES[c][0] + rng_range(-2, 2); p->y = ART_FLAMES[c][1] - ART_FLAMES[c][2] - 4.0f;
            p->vx = rng_range(-3, 6); p->vy = -rng_range(14, 28); p->life = rng_range(3.0f, 4.5f);
        }
    }
    while (g_acc_spirit >= 1.0f) {
        Particle *p = spawn(); g_acc_spirit -= 1.0f;
        if (p) {
            p->kind = K_SPIRIT; p->size = (rng_f() < 0.5f) ? 1 : 2;
            p->x = 150 + rng_f() * 270; p->y = 470 + rng_range(0, 45);      /* dal cerchio runico attorno al serpente */
            p->vx = rng_range(-4, 4); p->vy = -rng_range(10, 26); p->life = rng_range(3.0f, 5.0f);
        }
    }
    while (g_acc_dust >= 1.0f) {
        Particle *p = spawn(); g_acc_dust -= 1.0f;
        if (p) {
            p->kind = K_DUST; p->size = 0;
            p->x = rng_f() * 960; p->y = rng_range(120, 520);
            p->vx = rng_range(4, 16); p->vy = rng_range(-3, 3); p->life = rng_range(4.0f, 8.0f);
        }
    }
    for (i = 0; i < MAX_P; i++) {
        Particle *p = &g_p[i];
        if (!p->alive) continue;
        p->age += dt;
        if (p->age >= p->life) { p->alive = 0; continue; }
        if (p->kind == K_SPARK) {
            p->vy += 220.0f * dt; p->vx *= (1.0f - 1.8f * dt);
            p->x += p->vx * dt; p->y += p->vy * dt;
        } else {
            float sway = (p->kind == K_DUST) ? 4.0f : (p->kind == K_SMOKE) ? 8.0f : 11.0f;
            p->x += (p->vx + sinf(p->phase + p->age * 1.7f) * sway) * dt;
            p->y += p->vy * dt;
        }
    }
}

void particles_draw(const Assets *a) {
    int i;
    for (i = 0; i < MAX_P; i++) {
        const Particle *p = &g_p[i];
        float t, env, off;
        unsigned int col;
        if (!p->alive) continue;
        t = p->age / p->life;
        env = sinf(PI_F * t);
        if (p->kind == K_SPARK) env = 1.0f - t;
        off = k_size_px[p->size] * 0.5f;
        switch (p->kind) {
            case K_EMBER:  col = r_rgba(255, 150, 60, env * 0.95f); break;
            case K_SPIRIT: col = r_rgba(110, 240, 190, env * 0.75f); break;
            case K_DUST:   col = r_rgba(190, 205, 230, env * 0.40f); break;
            case K_SMOKE:  col = r_rgba(150, 150, 160, env * 0.22f); break;
            default:       col = r_rgba(255, 214, 130, env); break;
        }
        r_tex_tint(a->ember[p->size], p->x - off, p->y - off, col);
    }
}
