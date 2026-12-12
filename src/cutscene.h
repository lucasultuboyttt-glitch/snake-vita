#ifndef CUTSCENE_H
#define CUTSCENE_H
/* Cinematica iniziale di Snake Remastered: The Betrayal.
   Va chiamata DOPO vita2d_init() e sceCtrlSetSamplingMode(), PRIMA del menu.
   Blocca finche' la cinematica finisce. Ritorna 1 se completata, 0 se saltata (START due volte). */
int cutscene_play(void);
#endif
