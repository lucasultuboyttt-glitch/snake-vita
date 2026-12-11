#ifndef RENDER_H
#define RENDER_H
#include <vita2d.h>
/* Piccoli aiuti di disegno sopra vita2d. Tutte le funzioni ignorano texture NULL. */
void r_tex(const vita2d_texture *t, float x, float y);
void r_tex_alpha(const vita2d_texture *t, float x, float y, float alpha);                 /* alpha 0..1 */
void r_tex_tint(const vita2d_texture *t, float x, float y, unsigned int color);
void r_tex_scale_alpha(const vita2d_texture *t, float x, float y, float sx, float sy, float alpha);
void r_tex_scale_tint(const vita2d_texture *t, float x, float y, float sx, float sy, unsigned int color);
void r_fill(float x, float y, float w, float h, unsigned int color);
unsigned int r_rgba(int r, int g, int b, float alpha);
#endif
