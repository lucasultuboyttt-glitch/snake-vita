#include <string.h>
#include <psp2/ctrl.h>
#include "config.h"
#include "input.h"

static unsigned int g_prev = 0;
static float g_timer_up = 0, g_timer_down = 0;
static int g_state_up = 0, g_state_down = 0;

void input_init(void) {
    sceCtrlSetSamplingMode(SCE_CTRL_MODE_ANALOG);
}

/* ripetizione automatica: scatta subito, poi dopo REPEAT_DELAY, poi ogni REPEAT_RATE */
static int repeat(int held, float *timer, int *state, float dt) {
    if (!held) { *timer = 0; *state = 0; return 0; }
    if (*state == 0) { *state = 1; *timer = REPEAT_DELAY; return 1; }
    *timer -= dt;
    if (*timer <= 0) { *timer += REPEAT_RATE; return 1; }
    return 0;
}

void input_update(Input *in, float dt) {
    SceCtrlData pad;
    int up, down;
    unsigned int pressed;
    memset(&pad, 0, sizeof(pad));
    sceCtrlPeekBufferPositive(0, &pad, 1);

    up   = (pad.buttons & SCE_CTRL_UP)   || pad.ly < STICK_LOW;
    down = (pad.buttons & SCE_CTRL_DOWN) || pad.ly > STICK_HIGH;
    if (up && down) { up = 0; down = 0; }

    in->up   = repeat(up,   &g_timer_up,   &g_state_up,   dt);
    in->down = repeat(down, &g_timer_down, &g_state_down, dt);

    pressed = pad.buttons & ~g_prev;
    in->confirm = (pressed & SCE_CTRL_CROSS)  ? 1 : 0;
    in->back    = (pressed & SCE_CTRL_CIRCLE) ? 1 : 0;
    in->start   = (pressed & SCE_CTRL_START)  ? 1 : 0;
    g_prev = pad.buttons;
}
