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
#define MENU_X     574
#define MENU_Y     186
#define MENU_PITCH 54
#define TITLE_X    116
#define TITLE_Y    10
#define HINT_X     580
#define HINT_Y     518

#endif
