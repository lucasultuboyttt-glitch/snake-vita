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

/* Layout del menu principale (coordinate dello schermo) */
#define MENU_ITEM_COUNT 6
#define MENU_X     554      /* angolo sinistro della texture del pulsante (la targa parte a +26) */
#define MENU_Y     97       /* 6 targhe 320x42 con 14 px di spazio, centrate in verticale */
#define MENU_PITCH 56
#define MENU_POPOUT 7.0f    /* spostamento a sinistra della voce selezionata (px) */
#define FRAME_X    540      /* cornice in ferro del menu */
#define FRAME_Y    0
#define TITLE_X    124
#define TITLE_Y    14
#define HINT_X     700
#define HINT_Y     516
#define VER_X      22
#define VER_Y      516

#endif
