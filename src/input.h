#ifndef INPUT_H
#define INPUT_H
/* Stato input di un frame. I campi "fire" valgono 1 solo nel frame in cui scatta l'azione. */
typedef struct {
    int up, down;       /* D-pad o stick sinistro, con ripetizione se tenuto premuto */
    int confirm;        /* X */
    int back;           /* O */
    int start;          /* START */
} Input;

void input_init(void);
void input_update(Input *in, float dt);
#endif
