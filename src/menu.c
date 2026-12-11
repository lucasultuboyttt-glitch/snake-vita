#include <math.h>
#include "menu.h"
#include "game.h"
#include "particles.h"
#include "render.h"
#include "anim.h"
#include "config.h"
#include "audio.h"

typedef struct {
    int   sel;                       /* voce selezionata */
    float t;                         /* tempo dall'ingresso nella schermata */
    float hl[MENU_ITEM_COUNT];       /* illuminazione 0..1 di ogni voce */
    float glow_y;                    /* posizione (morbida) della barra di luce */
    float press;                     /* effetto "pressione" dopo X */
} MenuState;

static MenuState m;

static float item_y(int i) { return (float)(MENU_Y + i * MENU_PITCH); }

void menu_enter(void) {
    int i;
    m.sel = 0; m.t = 0; m.press = 0;
    for (i = 0; i < MENU_ITEM_COUNT; i++) m.hl[i] = (i == 0) ? 1.0f : 0.0f;
    m.glow_y = item_y(0);
}

static void change_selection(int dir) {
    m.sel = (m.sel + dir + MENU_ITEM_COUNT) % MENU_ITEM_COUNT;   /* selezione ciclica */
    particles_burst((float)(MENU_X + 40), item_y(m.sel) + 35.0f, 7);
    audio_play(SFX_NAVIGATE);          /* click di pietra/ferro */
}

void menu_update(const Input *in, float dt) {
    int i;
    m.t += dt;
    if (m.t > 0.7f) {                 /* durante l'intro i comandi sono bloccati per un attimo */
        if (in->up)   change_selection(-1);
        if (in->down) change_selection(+1);
        if (in->confirm) { m.press = 1.0f; audio_play(SFX_CONFIRM); game_menu_activated(m.sel); }
    }
    for (i = 0; i < MENU_ITEM_COUNT; i++)
        m.hl[i] = approach(m.hl[i], (i == m.sel) ? 1.0f : 0.0f, dt * 7.0f);
    m.glow_y = follow(m.glow_y, item_y(m.sel), 16.0f, dt);
    m.press = approach(m.press, 0.0f, dt * 4.0f);
}

void menu_draw(const Assets *a) {
    int i;
    float t = m.t;
    float tp, title_a, hint_a, fade;

    /* pannello d'ombra dietro al menu */
    r_tex_scale_alpha(a->shade, 0, 0, 4.0f, 4.0f, 1.0f);

    /* titolo: scende e appare in dissolvenza, poi pulsa */
    tp = clampf((t - 0.15f) / 0.8f, 0.0f, 1.0f);
    title_a = tp;
    r_tex_alpha(a->title_glow, TITLE_X, TITLE_Y + (1.0f - ease_out_cubic(tp)) * -22.0f, title_a * (0.45f + 0.35f * sinf(t * 1.3f)));
    r_tex_alpha(a->title, TITLE_X, TITLE_Y + (1.0f - ease_out_cubic(tp)) * -22.0f, title_a);

    /* cornice in ferro battuto con catene (scende dall'alto) */
    r_tex_alpha(a->menu_frame, FRAME_X, FRAME_Y + (1.0f - ease_out_cubic(clampf((t - 0.1f) / 0.6f, 0.0f, 1.0f))) * -40.0f,
                clampf((t - 0.1f) / 0.5f, 0.0f, 1.0f));

    /* barra di luce che scorre verso la voce selezionata */
    r_tex_alpha(a->selector, (float)(MENU_X - 5), m.glow_y, clampf((t - 0.4f) * 2.0f, 0.0f, 1.0f) * (0.8f + 0.2f * sinf(t * 3.0f)));

    for (i = 0; i < MENU_ITEM_COUNT; i++) {
        float p = clampf((t - (0.35f + 0.07f * i)) / 0.5f, 0.0f, 1.0f);
        float e = ease_out_cubic(p);
        float x = (float)MENU_X + (1.0f - e) * 70.0f - m.hl[i] * MENU_POPOUT;   /* pop-out verso sinistra */
        float y = item_y(i);
        if (i == m.sel) x -= m.press * 6.0f;
        r_tex_alpha(a->btn_n[i], x, y, e);
        r_tex_alpha(a->btn_s[i], x, y, e * m.hl[i] * (0.93f + 0.07f * sinf(t * 5.0f + i)));
        if (i == m.sel && m.press > 0.0f)
            r_tex_alpha(a->btn_s[i], x, y, m.press * 0.9f);
    }

    hint_a = clampf((t - 1.0f) * 2.0f, 0.0f, 1.0f) * 0.9f;
    r_tex_alpha(a->hint, HINT_X, HINT_Y, hint_a);        /* in basso a destra */
    r_tex_alpha(a->version, VER_X, VER_Y, hint_a);       /* in basso a sinistra */

    /* dissolvenza iniziale dal nero */
    fade = 1.0f - clampf(t / 1.1f, 0.0f, 1.0f);
    if (fade > 0.003f) r_fill(0, 0, SCREEN_W, SCREEN_H, r_rgba(0, 0, 0, fade));
}
