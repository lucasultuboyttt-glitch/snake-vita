#include <stdio.h>
#include <string.h>
#include "assets.h"
#include "log.h"

static vita2d_texture *ld(Assets *a, const char *name) {
    char path[160];
    vita2d_texture *t;
    snprintf(path, sizeof(path), ASSET_DIR "%s.png", name);
    t = vita2d_load_PNG_file(path);
    if (!t) { a->missing++; log_write("ERRORE: impossibile caricare %s", path); }
    return t;
}

static void fr(vita2d_texture **t) {
    if (*t) { vita2d_free_texture(*t); *t = NULL; }
}

int assets_load(Assets *a) {
    char n[32];
    int i;
    memset(a, 0, sizeof(*a));
    a->sky = ld(a, "sky");           a->clouds = ld(a, "clouds");
    a->castle = ld(a, "castle");     a->fog_far = ld(a, "fog_far");
    a->fog_near = ld(a, "fog_near"); a->ground = ld(a, "ground");
    a->foreground = ld(a, "foreground");
    a->rune = ld(a, "rune");         a->glow = ld(a, "glow");
    a->moonglow = ld(a, "moonglow"); a->vignette = ld(a, "vignette");
    a->shade = ld(a, "shade");       a->title = ld(a, "title");
    a->title_glow = ld(a, "title_glow");
    a->menu_frame = ld(a, "menu_frame"); a->version = ld(a, "version");
    a->hint = ld(a, "hint");         a->selector = ld(a, "selector");
    a->ember[0] = ld(a, "ember_s");  a->ember[1] = ld(a, "ember_m"); a->ember[2] = ld(a, "ember_l");
    for (i = 0; i < 3; i++) { snprintf(n, sizeof(n), "flame_%d", i); a->flame[i] = ld(a, n); }
    for (i = 0; i < MENU_ITEM_COUNT; i++) {
        snprintf(n, sizeof(n), "btn_%d_n", i); a->btn_n[i] = ld(a, n);
        snprintf(n, sizeof(n), "btn_%d_s", i); a->btn_s[i] = ld(a, n);
    }
    for (i = 0; i < ART_SNAKE_FRAMES; i++) { snprintf(n, sizeof(n), "snake_%02d", i); a->snake[i] = ld(a, n); }
    log_write("asset caricati, mancanti: %d", a->missing);
    return a->missing;
}

void assets_free(Assets *a) {
    int i;
    fr(&a->sky); fr(&a->clouds); fr(&a->castle); fr(&a->fog_far); fr(&a->fog_near);
    fr(&a->ground); fr(&a->foreground); fr(&a->rune); fr(&a->glow); fr(&a->moonglow);
    fr(&a->vignette); fr(&a->shade); fr(&a->title); fr(&a->title_glow); fr(&a->hint); fr(&a->selector); fr(&a->menu_frame); fr(&a->version);
    for (i = 0; i < 3; i++) { fr(&a->ember[i]); fr(&a->flame[i]); }
    for (i = 0; i < MENU_ITEM_COUNT; i++) { fr(&a->btn_n[i]); fr(&a->btn_s[i]); }
    for (i = 0; i < ART_SNAKE_FRAMES; i++) fr(&a->snake[i]);
}
