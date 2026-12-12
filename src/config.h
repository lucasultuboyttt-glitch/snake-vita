#ifndef CONFIG_H
#define CONFIG_H
/* Configurazione generale di SNAKE REMASTERED: THE BETRAYAL */

#define GAME_TITLE     "SNAKE REMASTERED: THE BETRAYAL"
#define GAME_DATA_DIR  "ux0:data/SNKR00001"
#define ASSET_DIR      "app0:assets/"

#define SCREEN_W 960
#define SCREEN_H 544

/* Input */
#define STICK_LOW   64
#define STICK_HIGH 192
#define REPEAT_DELAY 0.32f   /* secondi prima della ripetizione */
#define REPEAT_RATE  0.11f   /* secondi tra una ripetizione e l'altra */

/* Layout del menu principale (coordinate dello schermo). Le targhe sono nell'immagine di riferimento:
   tools/build_from_reference.py ne ricava posizione e sprite (art_layout.h). */
#define MENU_ITEM_COUNT 6
#define MENU_X      647      /* angolo sinistro della texture del pulsante (la targa parte a +26) */
#define MENU_Y      159      /* = prima targa (167) - 8 di margine */
#define MENU_PITCH  51
#define MENU_POPOUT 7.0f     /* spostamento a sinistra della voce selezionata (px) */

#endif
