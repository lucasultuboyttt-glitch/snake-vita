#include "game.h"
#include "menu.h"
#include "scene_bg.h"
#include "particles.h"
#include "log.h"

static const Assets *g_assets = 0;
static Bg g_bg;
static ScreenId g_cur = SCREEN_MENU;
static int g_running = 1;

/* tabella delle schermate: l'indice e' ScreenId */
static const Screen k_screens[SCREEN_COUNT] = {
    { menu_enter, menu_update, menu_draw },   /* SCREEN_MENU */
};

/* a quale schermata porta ogni voce del menu. SCREEN_NONE = non ancora realizzata. */
static const ScreenId k_menu_targets[6] = {
    SCREEN_NONE,   /* NEW RUN */
    SCREEN_NONE,   /* CONTINUE */
    SCREEN_NONE,   /* CHANGE SKIN */
    SCREEN_NONE,   /* STATISTICS */
    SCREEN_NONE,   /* SETTINGS */
    SCREEN_NONE    /* CREDITS */
};

void game_init(const Assets *a) {
    g_assets = a;
    bg_init(&g_bg);
    particles_init();
    game_goto(SCREEN_MENU);
}

void game_goto(ScreenId id) {
    if (id <= SCREEN_NONE || id >= SCREEN_COUNT) return;
    g_cur = id;
    if (k_screens[id].enter) k_screens[id].enter();
}

void game_menu_activated(int item) {
    log_write("menu: voce %d confermata", item);
    if (item >= 0 && item < 6) game_goto(k_menu_targets[item]);
}

void game_update(const Input *in, float dt) {
    bg_update(&g_bg, dt);
    particles_update(dt);
    if (k_screens[g_cur].update) k_screens[g_cur].update(in, dt);
}

void game_draw(void) {
    bg_draw(&g_bg, g_assets);
    if (k_screens[g_cur].draw) k_screens[g_cur].draw(g_assets);
}

int  game_is_running(void) { return g_running; }
void game_quit(void) { g_running = 0; }
