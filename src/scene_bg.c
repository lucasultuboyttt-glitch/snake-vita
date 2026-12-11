#include <math.h>
#include "scene_bg.h"
#include "particles.h"
#include "render.h"
#include "anim.h"

#define SNAKE_FPS 10.0f

void bg_init(Bg *b) { b->t = 0; b->cloud_x = 0; b->far_x = 0; b->near_x = 0; }

void bg_update(Bg *b, float dt) {
    b->t += dt;
    b->cloud_x = fmodf(b->cloud_x + dt * 6.0f, 960.0f);
    b->far_x   = fmodf(b->far_x   + dt * 10.0f, 960.0f);
    b->near_x  = fmodf(b->near_x  + dt * 17.0f, 960.0f);
}

/* disegna una texture larga 960 che scorre in orizzontale senza cuciture */
static void scroll(const vita2d_texture *t, float off, float y, float alpha) {
    r_tex_alpha(t, -off, y, alpha);
    r_tex_alpha(t, 960.0f - off, y, alpha);
}

static float flicker(float t, float seed, float speed) {
    return 0.72f + 0.28f * sinf(t * speed + seed) * sinf(t * speed * 0.61f + seed * 2.3f + 1.0f);
}

void bg_draw(const Bg *b, const Assets *a) {
    float t = b->t, fpos, frac;
    int i, f0, f1;

    r_tex(a->sky, 0, 0);
    r_tex_alpha(a->moonglow, ART_MOON_X - 256, ART_MOON_Y - 256, 0.55f + 0.12f * sinf(t * 0.5f));
    scroll(a->clouds, b->cloud_x, 20.0f, 0.9f);
    r_tex(a->castle, 0, 0);
    /* finestre illuminate che tremolano */
    for (i = 0; i < ART_WINDOW_COUNT; i++) {
        float fl = flicker(t, 1.7f * i + 0.5f, 2.3f);
        r_tex_scale_alpha(a->glow, ART_WINDOWS[i][0] - 28, ART_WINDOWS[i][1] - 28, 0.44f, 0.44f, 0.75f * fl);
    }
    scroll(a->fog_far, b->far_x, 300.0f, 0.85f);
    r_tex(a->ground, 0, 0);
    r_tex_alpha(a->rune, ART_RUNE_X, ART_RUNE_Y, 0.60f + 0.30f * sinf(t * 1.6f));

    /* serpente: due frame consecutivi sfumati l'uno nell'altro */
    fpos = t * SNAKE_FPS;
    f0 = ((int)fpos) % ART_SNAKE_FRAMES;
    f1 = (f0 + 1) % ART_SNAKE_FRAMES;
    frac = fpos - floorf(fpos);
    {   /* respiro lento (0.15 Hz): le spire si dilatano appena, ancorate al pavimento */
        float br = sinf(6.2832f * 0.15f * t);
        float sy = 1.0f + 0.016f * br, sx = 1.0f + 0.007f * br;
        float ox = ART_SNAKE_X - ART_SNAKE_W * 0.5f * (sx - 1.0f);
        float oy = ART_SNAKE_Y - ART_SNAKE_H * (sy - 1.0f);
        r_tex_scale_alpha(a->snake[f0], ox, oy, sx, sy, 1.0f);
        r_tex_scale_alpha(a->snake[f1], ox, oy, sx, sy, frac);
    }

    scroll(a->fog_near, b->near_x, 420.0f, 0.55f);
    r_tex(a->foreground, 0, 0);

    /* candele: bagliore + fiamma */
    for (i = 0; i < ART_CANDLE_COUNT; i++) {
        float fl = flicker(t, 2.9f * i, 9.0f);
        float jx = sinf(t * 7.0f + i * 1.9f) * 0.8f;
        int fr = ((int)(t * 8.0f + i * 1.7f)) % 3;
        float cx = (float)ART_CANDLES[i][0], wy = (float)ART_CANDLES[i][1];
        r_tex_scale_alpha(a->glow, cx - 110.0f, wy - 122.0f, 1.7f, 1.7f, 0.60f * fl);
        r_tex_alpha(a->flame[fr], cx - 11.0f + jx, wy - 35.0f, 0.55f + 0.45f * fl);
    }
    particles_draw(a);
    /* vignettatura (texture piccola ingrandita) */
    r_tex_scale_alpha(a->vignette, 0, 0, 4.0f, 4.0f, 1.0f);
}
