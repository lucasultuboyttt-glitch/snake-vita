#include "render.h"
#include "anim.h"

unsigned int r_rgba(int r, int g, int b, float alpha) {
    int a = (int)(clampf(alpha, 0.0f, 1.0f) * 255.0f + 0.5f);
    return RGBA8(r, g, b, a);
}

void r_tex(const vita2d_texture *t, float x, float y) {
    if (t) vita2d_draw_texture(t, x, y);
}

void r_tex_alpha(const vita2d_texture *t, float x, float y, float alpha) {
    if (!t || alpha <= 0.003f) return;
    vita2d_draw_texture_tint(t, x, y, r_rgba(255, 255, 255, alpha));
}

void r_tex_tint(const vita2d_texture *t, float x, float y, unsigned int color) {
    if (t) vita2d_draw_texture_tint(t, x, y, color);
}

void r_tex_scale_alpha(const vita2d_texture *t, float x, float y, float sx, float sy, float alpha) {
    if (!t || alpha <= 0.003f) return;
    vita2d_draw_texture_tint_scale(t, x, y, sx, sy, r_rgba(255, 255, 255, alpha));
}

void r_tex_scale_tint(const vita2d_texture *t, float x, float y, float sx, float sy, unsigned int color) {
    if (t) vita2d_draw_texture_tint_scale(t, x, y, sx, sy, color);
}

void r_fill(float x, float y, float w, float h, unsigned int color) {
    vita2d_draw_rectangle(x, y, w, h, color);
}
