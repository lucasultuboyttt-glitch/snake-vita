#ifndef ASSETS_H
#define ASSETS_H
#include <vita2d.h>
#include "art_layout.h"
#include "config.h"

/* Tutte le texture del gioco. Un campo NULL = file mancante (il disegno lo salta). */
typedef struct {
    vita2d_texture *sky, *clouds, *castle, *fog_far, *fog_near, *ground, *foreground;
    vita2d_texture *rune, *glow, *moonglow, *vignette, *shade;
    vita2d_texture *title, *title_glow, *hint, *selector, *menu_frame, *version;
    vita2d_texture *ember[3];
    vita2d_texture *flame[3];
    vita2d_texture *btn_n[MENU_ITEM_COUNT];
    vita2d_texture *btn_s[MENU_ITEM_COUNT];
    vita2d_texture *snake[ART_SNAKE_FRAMES];
    int missing;      /* quanti file non si sono caricati */
} Assets;

int  assets_load(Assets *a);   /* ritorna il numero di file mancanti */
void assets_free(Assets *a);
#endif
