/* GENERATO da tools/build_from_reference.py - non modificare a mano */
#ifndef ART_LAYOUT_H
#define ART_LAYOUT_H

#define ART_SNAKE_FRAMES 20
#define ART_SNAKE_X 120
#define ART_SNAKE_Y 198
#define ART_SNAKE_W 322
#define ART_SNAKE_H 302
#define ART_MOUTH_X 321.0f
#define ART_MOUTH_Y 323.0f
#define ART_EYE_X 288.0f
#define ART_EYE_Y 293.0f
/* spostamento di bocca (dx,dy) e occhio (dx,dy) per ogni fotogramma del serpente */
static const float ART_SNAKE_OFF[ART_SNAKE_FRAMES][4] = {{0.25f, 0.66f, 0.44f, 1.18f}, {0.80f, 0.84f, 1.43f, 1.51f}, {1.16f, 0.70f, 2.09f, 1.26f}, {1.32f, 0.29f, 2.36f, 0.53f}, {1.28f, -0.23f, 2.30f, -0.40f}, {1.13f, -0.66f, 2.03f, -1.18f}, {0.94f, -0.84f, 1.68f, -1.51f}, {0.76f, -0.70f, 1.36f, -1.26f}, {0.61f, -0.29f, 1.09f, -0.53f}, {0.45f, 0.23f, 0.81f, 0.40f}, {0.25f, 0.66f, 0.44f, 1.18f}, {-0.05f, 0.84f, -0.10f, 1.51f}, {-0.45f, 0.70f, -0.82f, 1.26f}, {-0.91f, 0.29f, -1.63f, 0.53f}, {-1.34f, -0.23f, -2.40f, -0.40f}, {-1.62f, -0.66f, -2.91f, -1.18f}, {-1.68f, -0.84f, -3.01f, -1.51f}, {-1.47f, -0.70f, -2.63f, -1.26f}, {-1.01f, -0.29f, -1.81f, -0.53f}, {-0.40f, 0.23f, -0.71f, 0.40f}};
#define ART_TONGUE_FRAMES 8
#define ART_TONGUE_AX 6
#define ART_TONGUE_AY 5
/* fiamme: x, y dello stoppino, altezza in pixel */
#define ART_FLAME_COUNT 9
static const float ART_FLAMES[][3] = {{46.8f, 419.0f, 26.0f}, {78.0f, 452.0f, 23.0f}, {106.6f, 387.0f, 9.0f}, {574.8f, 434.0f, 19.0f}, {615.4f, 469.0f, 18.0f}, {543.4f, 386.0f, 9.0f}, {529.4f, 402.0f, 10.0f}, {460.5f, 294.0f, 14.0f}, {558.0f, 289.0f, 19.0f}};
#define ART_BOLT_COUNT 3
/* fulmini: x, y, larghezza, altezza */
static const int ART_BOLTS[][4] = {{470, 6, 150, 150}, {560, 0, 110, 120}, {300, 168, 120, 84}};
#define ART_BTN_W 232
#define ART_BTN_H 59
#define ART_PLATE_X 673
#define ART_PLATE_W 190
static const int ART_PLATE_TOPS[6] = {167, 218, 269, 320, 371, 422};

#endif
