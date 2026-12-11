#ifndef GAME_H
#define GAME_H
#include "assets.h"
#include "input.h"

/* Gestione delle schermate. Per aggiungere una schermata nuova (Settings, Statistics, ...):
   1) aggiungi un id in ScreenId   2) scrivi le tre funzioni enter/update/draw
   3) registrala in game.c (tabella k_screens)   4) collega la voce del menu in k_menu_targets. */
typedef enum {
    SCREEN_NONE = -1,
    SCREEN_MENU = 0,
    SCREEN_COUNT
} ScreenId;

typedef struct {
    void (*enter)(void);
    void (*update)(const Input *in, float dt);
    void (*draw)(const Assets *a);
} Screen;

void game_init(const Assets *a);
void game_update(const Input *in, float dt);
void game_draw(void);
void game_goto(ScreenId id);
int  game_is_running(void);
void game_quit(void);

/* chiamata dal menu quando si conferma una voce (0 = NEW RUN ... 5 = CREDITS) */
void game_menu_activated(int item);
#endif
