#ifndef ASSETS_H
#define ASSETS_H
#include <vita2d.h>
#include "art_layout.h"
#include "config.h"

/* Tutte le texture del gioco. Un campo NULL = file mancante (il disegno lo salta). */
typedef struct {
    vita2d_texture *bg;                          /* sfondo pulito 960x544 (dall'immagine di riferimento) */
    vita2d_texture *fog;                         /* nebbia grigia che scorre */
    vita2d_texture *snake[ART_SNAKE_FRAMES];     /* regione del serpente deformata (respiro/ondeggio) */
    vita2d_texture *tongue[ART_TONGUE_FRAMES];   /* lingua biforcuta */
    vita2d_texture *flame[3];
    vita2d_texture *glow, *flash_glow;
    vita2d_texture *ember[3];
    vita2d_texture *bolt[ART_BOLT_COUNT];        /* fulmini */
    vita2d_texture *btn_n[MENU_ITEM_COUNT];      /* targhe spente */
    vita2d_texture *btn_s[MENU_ITEM_COUNT];      /* targhe selezionate (con freccia, alone, teschietto) */
    int missing;      /* quanti file non si sono caricati */
} Assets;

int  assets_load(Assets *a);   /* ritorna il numero di file mancanti */
void assets_free(Assets *a);
#endif
