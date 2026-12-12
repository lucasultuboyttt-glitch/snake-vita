#include <math.h>
#include "scene_bg.h"
#include "particles.h"
#include "render.h"
#include "anim.h"
#include "audio.h"

#define SNAKE_FPS 5.0f            /* 20 fotogrammi = ciclo di 4 secondi (sfumati l'uno nell'altro) */
#define TONGUE_PERIOD 3.4f
#define TONGUE_TIME 0.9f

void bg_init(Bg *b) {
    b->t = 0; b->strike_t = -1.0f; b->next_strike = 2.5f; b->thunder_at = 0; b->thunder_armed = 0; b->bolt_id = 0;
}

void bg_update(Bg *b, float dt) {
    b->t += dt;
    if (b->strike_t >= 0.0f) {
        b->strike_t += dt;
        if (b->thunder_armed && b->strike_t >= b->thunder_at) { audio_play(SFX_THUNDER); b->thunder_armed = 0; }
        if (b->strike_t > 1.2f) b->strike_t = -1.0f;
    } else {
        b->next_strike -= dt;
        if (b->next_strike <= 0.0f) {
            b->strike_t = 0.0f;
            b->bolt_id = (b->bolt_id + 1 + (int)(rng_f() * 2.0f)) % ART_BOLT_COUNT;
            b->thunder_armed = 1; b->thunder_at = rng_range(0.4f, 1.2f);
            b->next_strike = rng_range(4.0f, 9.0f);
        }
    }
}

/* nebbia che scorre in orizzontale senza cuciture */
static void scroll(const vita2d_texture *t, float off, float y, float alpha) {
    r_tex_alpha(t, -off, y, alpha);
    r_tex_alpha(t, 960.0f - off, y, alpha);
}

static float flicker(float t, float seed, float speed) {
    return 0.72f + 0.28f * sinf(t * speed + seed) * sinf(t * speed * 0.61f + seed * 2.3f + 1.0f);
}

/* intensita' del lampo (0..1) nel tempo: due bagliori ravvicinati e poi dissolvenza */
static float flash_env(float s) {
    if (s < 0.07f) return 0.6f;
    if (s < 0.14f) return 0.15f;
    if (s < 0.22f) return 1.0f;
    if (s < 1.0f)  return expf(-(s - 0.22f) * 4.5f);
    return 0.0f;
}

void bg_draw(const Bg *b, const Assets *a) {
    float t = b->t, fpos, frac, o[4];
    int i, f0, f1, tf;
    const vita2d_texture *glow = a->glow;

    r_tex(a->bg, 0, 0);
    scroll(a->fog, fmodf(t * 7.0f, 960.0f), 300.0f, 0.55f);
    scroll(a->fog, fmodf(t * 14.0f, 960.0f), 410.0f, 0.45f);

    /* serpente: due fotogrammi consecutivi sfumati l'uno nell'altro */
    fpos = t * SNAKE_FPS;
    f0 = ((int)fpos) % ART_SNAKE_FRAMES;
    f1 = (f0 + 1) % ART_SNAKE_FRAMES;
    frac = fpos - floorf(fpos);
    r_tex(a->snake[f0], ART_SNAKE_X, ART_SNAKE_Y);
    r_tex_alpha(a->snake[f1], ART_SNAKE_X, ART_SNAKE_Y, frac);
    for (i = 0; i < 4; i++) o[i] = ART_SNAKE_OFF[f0][i] + (ART_SNAKE_OFF[f1][i] - ART_SNAKE_OFF[f0][i]) * frac;
    /* occhio ambra che pulsa */
    r_tex_scale_tint(glow, ART_EYE_X + o[2] - 12.8f, ART_EYE_Y + o[3] - 12.8f, 0.2f, 0.2f,
                     r_rgba(255, 190, 60, 0.45f + 0.3f * sinf(t * 2.1f)));
    /* lingua che guizza ogni tanto */
    {
        float tt = fmodf(t, TONGUE_PERIOD);
        if (tt < TONGUE_TIME) {
            tf = (int)(tt / TONGUE_TIME * ART_TONGUE_FRAMES);
            if (tf >= ART_TONGUE_FRAMES) tf = ART_TONGUE_FRAMES - 1;
            r_tex(a->tongue[tf], ART_MOUTH_X + o[0] - ART_TONGUE_AX, ART_MOUTH_Y + o[1] - ART_TONGUE_AY);
        }
    }

    /* fiamme animate (candele e torce) con il loro alone */
    for (i = 0; i < ART_FLAME_COUNT; i++) {
        float x = ART_FLAMES[i][0], y = ART_FLAMES[i][1], h = ART_FLAMES[i][2];
        float fl = flicker(t, 2.9f * i, 9.0f), sc = h / 31.0f, gs = (40.0f + 3.0f * h) / 128.0f;
        int fr = ((int)(t * 9.0f + i * 1.7f)) % 3;
        r_tex_scale_alpha(glow, x - 64.0f * gs, y - h * 0.5f - 64.0f * gs, gs, gs, 0.5f * fl);
        r_tex_scale_alpha(a->flame[fr], x - 11.0f * sc + sinf(t * 7.0f + i * 1.9f) * 0.6f, y - 35.0f * sc, sc, sc, 0.7f + 0.3f * fl);
    }
    /* finestra illuminata */
    r_tex_scale_alpha(glow, 527.0f - 35.0f, 181.0f - 45.0f, 0.55f, 0.7f, 0.22f * flicker(t, 5.0f, 3.1f));

    particles_draw(a);

    /* fulmine: bagliore, saetta e lampo sul cielo */
    if (b->strike_t >= 0.0f) {
        float s = b->strike_t, e = flash_env(s);
        int id = b->bolt_id;
        if (s < 0.30f && !(s >= 0.07f && s < 0.14f)) r_tex(a->bolt[id], (float)ART_BOLTS[id][0], (float)ART_BOLTS[id][1]);
        r_tex_scale_tint(a->flash_glow, ART_BOLTS[id][0] + ART_BOLTS[id][2] * 0.5f - 300.0f, (float)ART_BOLTS[id][1] - 200.0f,
                         600.0f / 256.0f, 600.0f / 256.0f, r_rgba(255, 255, 255, e * 0.5f));
        r_tex_scale_tint(a->flash_glow, ART_BOLTS[id][0] + ART_BOLTS[id][2] * 0.5f - 512.0f, (float)ART_BOLTS[id][1] - 330.0f,
                         4.0f, 4.0f, r_rgba(255, 255, 255, e * 0.30f));   /* lampo ampio e morbido sul cielo */
    }
}
