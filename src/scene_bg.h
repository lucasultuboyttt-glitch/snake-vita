#ifndef SCENE_BG_H
#define SCENE_BG_H
#include "assets.h"
/* Sfondo dark fantasy animato (cielo, castello, nebbia, serpente, candele...). */
typedef struct { float t, cloud_x, far_x, near_x; } Bg;
void bg_init(Bg *b);
void bg_update(Bg *b, float dt);
void bg_draw(const Bg *b, const Assets *a);
#endif
