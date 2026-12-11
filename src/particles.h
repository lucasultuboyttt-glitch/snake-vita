#ifndef PARTICLES_H
#define PARTICLES_H
#include "assets.h"
void particles_init(void);
void particles_update(float dt);
void particles_draw(const Assets *a);
void particles_burst(float x, float y, int n);   /* scintille (cambio selezione menu) */
#endif
