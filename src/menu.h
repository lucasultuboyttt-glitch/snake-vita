#ifndef MENU_H
#define MENU_H
#include "assets.h"
#include "input.h"
void menu_enter(void);
void menu_update(const Input *in, float dt);
void menu_draw(const Assets *a);
#endif
