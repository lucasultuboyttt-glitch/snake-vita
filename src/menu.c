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
        float press;                     /* effetto "pressione" dopo X */
} MenuState;

static MenuState m;

static float item_y(int i) { return (float)(MENU_Y + i * MENU_PITCH); }   /* y della texture del pulsante */

void menu_enter(void) {
    int i;
    m.sel = 0; m.t = 0; m.press = 0;
    for (i = 0; i < MENU_ITEM_COUNT; i++) m.hl[i] = (i == 0) ? 1.0f : 0.0f;
}

static void change_selection(int dir) {
    m.sel = (m.sel + dir + MENU_ITEM_COUNT) % MENU_ITEM_COUNT;   /* selezione ciclica */
    particles_burst((float)(MENU_X + 40), item_y(m.sel) + 29.0f, 7);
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
    m.press = approach(m.press, 0.0f, dt * 4.0f);
}

void menu_draw(const Assets *a) {
    int i;
    float t = m.t, fade;

    for (i = 0; i < MENU_ITEM_COUNT; i++) {
        float p = clampf((t - (0.35f + 0.07f * i)) / 0.5f, 0.0f, 1.0f);
        float e = ease_out_cubic(p);
        float x = (float)MENU_X + (1.0f - e) * 30.0f - m.hl[i] * MENU_POPOUT;   /* pop-out verso sinistra */
        float y = item_y(i);
        if (i == m.sel) x -= m.press * 5.0f;
        r_tex_alpha(a->btn_n[i], x, y, e);
        r_tex_alpha(a->btn_s[i], x, y, e * m.hl[i] * (0.93f + 0.07f * sinf(t * 5.0f + i)));
        if (i == m.sel && m.press > 0.0f)
            r_tex_alpha(a->btn_s[i], x, y, m.press * 0.9f);
    }

    /* dissolvenza iniziale dal nero */
    fade = 1.0f - clampf(t / 1.1f, 0.0f, 1.0f);
    if (fade > 0.003f) r_fill(0, 0, SCREEN_W, SCREEN_H, r_rgba(0, 0, 0, fade));
}
