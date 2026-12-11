/* SNAKE REMASTERED: THE BETRAYAL - PS Vita
   main.c: solo inizializzazione e ciclo principale. Tutto il resto e' nei moduli. */
#include <psp2/kernel/processmgr.h>
#include <vita2d.h>
#include "config.h"
#include "log.h"
#include "input.h"
#include "assets.h"
#include "game.h"
#include "anim.h"
#include "audio.h"

int main(void) {
    Assets assets;
    Input in = {0, 0, 0, 0, 0};
    unsigned long long last, now;

    log_init();
    input_init();
    vita2d_init();
    vita2d_set_clear_color(RGBA8(4, 5, 10, 255));
    assets_load(&assets);
    audio_init();
    game_init(&assets);

    last = sceKernelGetProcessTimeWide();
    while (game_is_running()) {
        float dt;
        now = sceKernelGetProcessTimeWide();
        dt = (float)(now - last) / 1000000.0f;
        last = now;
        dt = clampf(dt, 0.001f, 0.05f);

        input_update(&in, dt);
        game_update(&in, dt);

        vita2d_start_drawing();
        vita2d_clear_screen();
        game_draw();
        vita2d_end_drawing();
        vita2d_swap_buffers();
    }

    vita2d_wait_rendering_done();
    audio_shutdown();
    assets_free(&assets);
    vita2d_fini();
    log_close();
    sceKernelExitProcess(0);
    return 0;
}
