#ifndef ANIM_H
#define ANIM_H
/* Funzioni di easing, interpolazione e numeri casuali */
#define PI_F 3.14159265f

float clampf(float v, float lo, float hi);
float lerpf(float a, float b, float t);
float ease_out_cubic(float t);
float approach(float v, float target, float step);          /* avvicina v a target di al piu' step */
float follow(float v, float target, float rate, float dt);  /* inseguimento morbido esponenziale */

void  rng_seed(unsigned s);
float rng_f(void);                   /* 0..1 */
float rng_range(float a, float b);
#endif
