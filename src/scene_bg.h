#ifndef SCENE_BG_H
#define SCENE_BG_H
#include "assets.h"
/* Sfondo animato: immagine dark fantasy + nebbia, serpente che respira, lingua, occhio,
   fiamme di candele e torce, fulmini con tuono. */
typedef struct {
    float t;                /* tempo totale */
    float strike_t;         /* secondi dall'inizio del fulmine (<0 = nessun fulmine) */
    float next_strike;      /* secondi al prossimo fulmine */
    float thunder_at;       /* quando far partire il tuono (rispetto a strike_t) */
    int   thunder_armed;
    int   bolt_id;
} Bg;
void bg_init(Bg *b);
void bg_update(Bg *b, float dt);
void bg_draw(const Bg *b, const Assets *a);
#endif
