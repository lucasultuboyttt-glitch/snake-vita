/* Snake Remastered - Vita Edition
   Port del gioco C++ originale (Classic, Boss Fight, 2 Player). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <psp2/ctrl.h>
#include <psp2/io/stat.h>
#include <psp2/kernel/processmgr.h>
#include <psp2/kernel/threadmgr.h>
#include <vita2d.h>

#define GW 60
#define GH 21
#define CW 14
#define CH 20
#define GX 60
#define GY 62
#define MAX_SNAKE 1300
#define MAX_OBS 160

#define COL(r,g,b) RGBA8(r,g,b,255)

#define SAVE_DIR  "ux0:data/SNKR00001"
#define SAVE_FILE "ux0:data/SNKR00001/save.txt"

#define P2_UP 1
#define P2_DOWN 2
#define P2_LEFT 4
#define P2_RIGHT 8

typedef struct { int x[MAX_SNAKE], y[MAX_SNAKE]; int len; } Snake;
typedef struct { int x, y, active; unsigned long long start, dur; } Obstacle;
typedef struct { int x, y, active, left; } Weapon;

static vita2d_pgf *g_font;
static unsigned int btn, btn_old, pressed, p2dir;

static const char *MODE_NAMES[3] = { "Classic", "Boss Fight", "2 Player" };
static const char *DIFF_NAMES[4] = { "Easy", "Normal", "Hard", "Impossible" };
static const char *THEME_NAMES[4] = { "Classic White", "Retro Arcade", "Verde Matrix", "Cyberpunk" };
static const unsigned int THEME_COL[4] = { COL(255,255,255), COL(255,215,0), COL(60,255,110), COL(0,235,255) };
static const unsigned int THEME_DIM[4] = { COL(150,160,175), COL(150,125,20), COL(30,140,60), COL(0,130,145) };

static int cur_mode = -1, cur_diff = 1, theme = 0;
static int high_score = 0, last_score = 0, rec_mode = -1, rec_diff = -1;

/* stato di gioco */
static Snake g1, g2;
static int apx = -1, apy = -1, score1, score2, use_g2;
static Obstacle obs[MAX_OBS];
static Weapon wpn;
static int boss_hp, boss_max;

/* ---------- utilita' ---------- */

static unsigned long long now_ms(void) { return (unsigned long long)(sceKernelGetProcessTimeWide() / 1000ULL); }

static void rect(int x, int y, int w, int h, unsigned int c) { vita2d_draw_rectangle(x, y, w, h, c); }
static void text(float x, float y, const char *s, unsigned int c, float sc) { vita2d_pgf_draw_text(g_font, x, y, c, sc, s); }
static void text_c(const char *s, int y, unsigned int c, float sc) {
    float w = vita2d_pgf_text_width(g_font, sc, s);
    text((960 - w) / 2, y, s, c, sc);
}

static void present(void (*fn)(void)) {
    vita2d_start_drawing();
    vita2d_clear_screen();
    fn();
    vita2d_end_drawing();
    vita2d_swap_buffers();
}

static void poll(void) {
    SceCtrlData pad;
    unsigned int b;
    int sx, sy, rx, ry;
    sceCtrlPeekBufferPositive(0, &pad, 1);
    b = pad.buttons;
    sx = (int)pad.lx - 128; sy = (int)pad.ly - 128;
    if (abs(sx) >= abs(sy)) { if (sx > 60) b |= SCE_CTRL_RIGHT; else if (sx < -60) b |= SCE_CTRL_LEFT; }
    else { if (sy > 60) b |= SCE_CTRL_DOWN; else if (sy < -60) b |= SCE_CTRL_UP; }
    rx = (int)pad.rx - 128; ry = (int)pad.ry - 128;
    p2dir = 0;
    if (abs(rx) >= abs(ry)) { if (rx > 60) p2dir |= P2_RIGHT; else if (rx < -60) p2dir |= P2_LEFT; }
    else { if (ry > 60) p2dir |= P2_DOWN; else if (ry < -60) p2dir |= P2_UP; }
    pressed = b & ~btn_old;
    btn_old = b;
    btn = b;
}

static void nap(void) { sceKernelDelayThread(8000); }

static void hold(void (*fn)(void), int ms) {
    unsigned long long t = now_ms();
    while (now_ms() - t < (unsigned long long)ms) { poll(); present(fn); nap(); }
}

/* ---------- salvataggio ---------- */

static void save_data(void) {
    FILE *f;
    sceIoMkdir(SAVE_DIR, 0777);
    f = fopen(SAVE_FILE, "w");
    if (!f) return;
    fprintf(f, "%d %d %d %d %d %d\n", high_score, last_score, rec_mode, rec_diff, theme, cur_diff);
    fclose(f);
}

static void load_data(void) {
    FILE *f = fopen(SAVE_FILE, "r");
    int a, b, c, d, e, g;
    if (!f) return;
    if (fscanf(f, "%d %d %d %d %d %d", &a, &b, &c, &d, &e, &g) == 6) {
        if (a >= 0) high_score = a;
        if (b >= 0) last_score = b;
        if (c >= -1 && c < 3) rec_mode = c;
        if (d >= -1 && d < 4) rec_diff = d;
        if (e >= 0 && e < 4) theme = e;
        if (g >= 0 && g < 4) cur_diff = g;
    }
    fclose(f);
}

static void update_score(int p) {
    last_score = p;
    if (p > high_score) { high_score = p; rec_mode = cur_mode; rec_diff = cur_diff; }
    save_data();
}

/* ---------- serpente e mondo ---------- */

static void snake_init(Snake *s, int px, int py, int len) {
    int i;
    s->len = len;
    for (i = 0; i < len; i++) { s->x[i] = px - i; s->y[i] = py; }
}

static void snake_move(Snake *s, int dx, int dy) {
    int i;
    for (i = s->len - 1; i > 0; i--) { s->x[i] = s->x[i - 1]; s->y[i] = s->y[i - 1]; }
    s->x[0] += dx; s->y[0] += dy;
}

static void snake_grow(Snake *s) {
    if (s->len < MAX_SNAKE) { s->x[s->len] = s->x[s->len - 1]; s->y[s->len] = s->y[s->len - 1]; s->len++; }
}

static int hit_wall(const Snake *s) { return s->x[0] <= 0 || s->x[0] >= GW - 1 || s->y[0] <= 0 || s->y[0] >= GH - 1; }
static int hit_self(const Snake *s) {
    int i;
    for (i = 1; i < s->len; i++) if (s->x[0] == s->x[i] && s->y[0] == s->y[i]) return 1;
    return 0;
}

static void reset_world(int two) {
    int i;
    for (i = 0; i < MAX_OBS; i++) obs[i].active = 0;
    wpn.active = 0; wpn.left = 0;
    apx = apy = -1;
    use_g2 = two;
}

static int occupied(int x, int y) {
    int i;
    for (i = 0; i < g1.len; i++) if (g1.x[i] == x && g1.y[i] == y) return 1;
    if (use_g2) for (i = 0; i < g2.len; i++) if (g2.x[i] == x && g2.y[i] == y) return 1;
    if (apx == x && apy == y) return 1;
    if (wpn.active && wpn.x == x && wpn.y == y) return 1;
    for (i = 0; i < MAX_OBS; i++) if (obs[i].active && obs[i].x == x && obs[i].y == y) return 1;
    return 0;
}

static void rand_free(int *ox, int *oy) {
    int t = 0, x, y;
    do { x = 1 + rand() % (GW - 2); y = 1 + rand() % (GH - 2); t++; } while (occupied(x, y) && t < 3000);
    *ox = x; *oy = y;
}

static void new_apple(void) { int x, y; apx = apy = -1; rand_free(&x, &y); apx = x; apy = y; }

static void read_dir1(int dx, int dy, int *ndx, int *ndy) {
    if ((btn & SCE_CTRL_UP) && dy != 1) { *ndx = 0; *ndy = -1; }
    else if ((btn & SCE_CTRL_DOWN) && dy != -1) { *ndx = 0; *ndy = 1; }
    else if ((btn & SCE_CTRL_LEFT) && dx != 1) { *ndx = -1; *ndy = 0; }
    else if ((btn & SCE_CTRL_RIGHT) && dx != -1) { *ndx = 1; *ndy = 0; }
}

static void read_dir2(int dx, int dy, int *ndx, int *ndy) {
    int u = (btn & SCE_CTRL_TRIANGLE) || (p2dir & P2_UP);
    int d = (btn & SCE_CTRL_CROSS) || (p2dir & P2_DOWN);
    int l = (btn & SCE_CTRL_SQUARE) || (p2dir & P2_LEFT);
    int r = (btn & SCE_CTRL_CIRCLE) || (p2dir & P2_RIGHT);
    if (u && dy != 1) { *ndx = 0; *ndy = -1; }
    else if (d && dy != -1) { *ndx = 0; *ndy = 1; }
    else if (l && dx != 1) { *ndx = -1; *ndy = 0; }
    else if (r && dx != -1) { *ndx = 1; *ndy = 0; }
}

/* ---------- disegno ---------- */

static void cell(int x, int y, unsigned int c) {
    if (x <= 0 || x >= GW - 1 || y <= 0 || y >= GH - 1) return;
    rect(GX + x * CW + 1, GY + y * CH + 1, CW - 2, CH - 2, c);
}

static void cell_letter(int x, int y, const char *s, unsigned int c) {
    text(GX + x * CW + 3, GY + y * CH + 15, s, c, 0.6f);
}

static void draw_field(void) {
    int x, y;
    unsigned int wall = COL(40,150,80), grass = COL(24,70,44);
    rect(GX - 3, GY - 3, GW * CW + 6, GH * CH + 6, COL(35,55,78));
    rect(GX, GY, GW * CW, GH * CH, COL(5,10,18));
    for (y = 1; y < GH - 1; y++)
        for (x = 1; x < GW - 1; x++) {
            if ((x + y) % 17 == 0) rect(GX + x * CW + 6, GY + y * CH + 12, 2, 5, grass);
            else if ((x * 3 + y) % 29 == 0) rect(GX + x * CW + 6, GY + y * CH + 5, 2, 3, grass);
        }
    rect(GX, GY, GW * CW, CH, wall);
    rect(GX, GY + (GH - 1) * CH, GW * CW, CH, wall);
    rect(GX, GY, CW, GH * CH, wall);
    rect(GX + (GW - 1) * CW, GY, CW, GH * CH, wall);
}

static void draw_snake(const Snake *s, unsigned int head, unsigned int body) {
    int i;
    for (i = s->len - 1; i >= 0; i--) cell(s->x[i], s->y[i], i == 0 ? head : body);
}

static void draw_apple(void) { if (apx > 0) cell(apx, apy, COL(255,104,126)); }

static void draw_hint(const char *s) { text_c(s, 522, COL(130,150,178), 0.62f); }

static void draw_classic(void) {
    char buf[64];
    unsigned int c = THEME_COL[theme];
    draw_field();
    draw_snake(&g1, COL(148,255,185), COL(54,187,117));
    draw_apple();
    text(60, 32, "CLASSIC MODE", COL(115,240,162), 0.9f);
    snprintf(buf, sizeof buf, "SCORE: %d", score1);
    text(60, 52, buf, c, 0.7f);
    draw_hint("D-PAD / STICK = muovi     START = pausa");
}

static void draw_legend(void) {
    rect(60, 506, 10, 10, COL(54,187,117));  text(76, 516, "Serpente", COL(200,210,225), 0.55f);
    rect(170, 506, 10, 10, COL(255,104,126)); text(186, 516, "Mela", COL(200,210,225), 0.55f);
    rect(250, 506, 10, 10, COL(220,50,60));  text(266, 516, "X Ostacolo", COL(200,210,225), 0.55f);
    rect(370, 506, 10, 10, COL(255,215,60)); text(386, 516, "A Arma (danno al boss)", COL(200,210,225), 0.55f);
}

static void draw_boss(void) {
    char buf[64];
    int i;
    unsigned int c = THEME_COL[theme];
    draw_field();
    for (i = 0; i < MAX_OBS; i++)
        if (obs[i].active) { cell(obs[i].x, obs[i].y, COL(200,40,55)); cell_letter(obs[i].x, obs[i].y, "X", COL(255,220,220)); }
    if (wpn.active) { cell(wpn.x, wpn.y, COL(255,215,60)); cell_letter(wpn.x, wpn.y, "A", COL(60,40,0)); }
    draw_snake(&g1, COL(148,255,185), COL(54,187,117));
    draw_apple();
    text(60, 32, "BOSS FIGHT", COL(255,120,135), 0.9f);
    snprintf(buf, sizeof buf, "SCORE: %d", score1);
    text(60, 52, buf, c, 0.7f);
    text(330, 22, "/\\_/\\", COL(255,215,60), 0.6f);
    text(330, 38, "( o.o )", COL(255,215,60), 0.6f);
    text(330, 54, " > ^ <", COL(255,215,60), 0.6f);
    snprintf(buf, sizeof buf, "BOSS HP  %d / %d", boss_hp, boss_max);
    text(520, 32, buf, COL(255,120,135), 0.7f);
    rect(520, 40, 300, 10, COL(50,60,80));
    rect(520, 40, (300 * boss_hp) / (boss_max > 0 ? boss_max : 1), 10, COL(220,60,80));
    draw_legend();
}

static void draw_two(void) {
    char buf[64];
    draw_field();
    draw_snake(&g1, COL(148,255,185), COL(54,187,117));
    draw_snake(&g2, COL(150,190,255), COL(70,120,235));
    draw_apple();
    text(60, 32, "2 PLAYER", COL(130,170,255), 0.9f);
    snprintf(buf, sizeof buf, "PLAYER 1: %d", score1);
    text(330, 32, buf, COL(115,240,162), 0.8f);
    snprintf(buf, sizeof buf, "PLAYER 2: %d", score2);
    text(620, 32, buf, COL(130,170,255), 0.8f);
    draw_hint("P1: D-PAD / STICK SX     P2: TRIANGOLO CROCE QUADRATO CERCHIO / STICK DX     START = pausa");
}

/* ---------- messaggi ---------- */

static char mtext[8][96];
static unsigned int mcol[8];
static float msc[8];
static int mn;

static void msg_clear(void) { mn = 0; }
static void msg_add(const char *s, unsigned int c, float sc) {
    if (mn < 8) { strncpy(mtext[mn], s, 95); mtext[mn][95] = 0; mcol[mn] = c; msc[mn] = sc; mn++; }
}
static void draw_msg(void) {
    int i;
    rect(170, 90, 620, 340, THEME_DIM[theme]);
    rect(173, 93, 614, 334, COL(16,28,45));
    for (i = 0; i < mn; i++) text_c(mtext[i], 150 + i * 38, mcol[i], msc[i]);
}

static void draw_pause_overlay(void) {
    rect(300, 215, 360, 120, COL(16,28,45));
    text_c("PAUSA", 262, COL(255,255,255), 1.2f);
    text_c("X = RIPRENDI     O = ESCI", 308, COL(115,240,162), 0.75f);
}

/* ritorna 1 se il giocatore vuole uscire */
static int pause_loop(void (*bg)(void)) {
    for (;;) {
        poll();
        if (pressed & (SCE_CTRL_CROSS | SCE_CTRL_START)) return 0;
        if (pressed & SCE_CTRL_CIRCLE) return 1;
        vita2d_start_drawing();
        vita2d_clear_screen();
        bg();
        draw_pause_overlay();
        vita2d_end_drawing();
        vita2d_swap_buffers();
        nap();
    }
}

static void msg_wait(void) {
    hold(draw_msg, 450);
    for (;;) {
        poll();
        if (pressed & (SCE_CTRL_CROSS | SCE_CTRL_CIRCLE)) break;
        present(draw_msg);
        nap();
    }
}

/* ---------- menu ---------- */

static const char *menu_title;
static char menu_items[8][96];
static int menu_n, menu_sel, menu_main;

static void perim_pt(int i, int W, int H, int *x, int *y) {
    if (i < W) { *x = i; *y = 0; }
    else if (i <= W + H - 2) { *x = W - 1; *y = i - W + 1; }
    else if (i <= 2 * W + H - 3) { *x = W - 1 - (i - (W + H - 2)); *y = H - 1; }
    else { *x = 0; *y = H - 1 - (i - (2 * W + H - 3)); }
}

static void draw_header(void) {
    const int W = 70, H = 11, P = 2 * 70 + 2 * 11 - 4;
    int k, cx, cy, idx;
    unsigned long long t = now_ms() / 70;
    unsigned int c = THEME_COL[theme], d = THEME_DIM[theme];
    rect(130, 30, 700, 2, d); rect(130, 138, 700, 2, d);
    rect(130, 30, 2, 110, d); rect(828, 30, 2, 110, d);
    for (k = 11; k >= 0; k--) {
        idx = (int)((t + (unsigned long long)P - (unsigned long long)k) % (unsigned long long)P);
        perim_pt(idx, W, H, &cx, &cy);
        rect(130 + cx * 10 + 1, 30 + cy * 10 + 1, 8, 8, k == 0 ? c : d);
    }
    text_c("SNAKE REMASTERED", 92, c, 1.5f);
    text_c("V I T A   E D I T I O N", 122, d, 0.8f);
}

static void draw_menu(void) {
    int i, y, base, step;
    char buf[128];
    unsigned int c = THEME_COL[theme], d = THEME_DIM[theme];
    if (menu_main) { draw_header(); base = 215; step = 42; }
    else { text_c(menu_title, 80, c, 1.3f); base = 170; step = 46; }
    for (i = 0; i < menu_n; i++) {
        y = base + i * step;
        if (i == menu_sel) { snprintf(buf, sizeof buf, "[> %s <]", menu_items[i]); text_c(buf, y, c, 1.0f); }
        else text_c(menu_items[i], y, d, 0.95f);
    }
    if (menu_main) {
        snprintf(buf, sizeof buf, "Current Mode      : %s", cur_mode < 0 ? "Not Selected" : MODE_NAMES[cur_mode]);
        text_c(buf, 440, d, 0.7f);
        snprintf(buf, sizeof buf, "Current Difficulty: %s", DIFF_NAMES[cur_diff]);
        text_c(buf, 462, d, 0.7f);
        snprintf(buf, sizeof buf, "Color Theme       : %s", THEME_NAMES[theme]);
        text_c(buf, 484, d, 0.7f);
    }
    draw_hint("SU / GIU = scegli     X = conferma     O = indietro");
}

static void set_item(int i, const char *s) { strncpy(menu_items[i], s, 95); menu_items[i][95] = 0; }

/* ritorna l'indice scelto, oppure -1 se si preme O (solo menu secondari) */
static int run_menu(const char *title, int n, int sel, int main_menu) {
    menu_title = title; menu_n = n; menu_sel = sel; menu_main = main_menu;
    for (;;) {
        poll();
        if (pressed & SCE_CTRL_UP) { menu_sel--; if (menu_sel < 0) menu_sel = menu_n - 1; }
        else if (pressed & SCE_CTRL_DOWN) { menu_sel++; if (menu_sel >= menu_n) menu_sel = 0; }
        else if (pressed & SCE_CTRL_CROSS) return menu_sel;
        else if (!menu_main && (pressed & SCE_CTRL_CIRCLE)) return -1;
        present(draw_menu);
        nap();
    }
}

static void menu_select_mode(void) {
    int r;
    set_item(0, "Classic       (Eat apples and grow longer)");
    set_item(1, "Boss Fight    (Dodge attacks and defeat the boss)");
    set_item(2, "2 Player      (Battle against another snake)");
    set_item(3, "Back          (Return to main menu)");
    r = run_menu("--- SELECT MODE ---", 4, 0, 0);
    if (r >= 0 && r <= 2) cur_mode = r;
}

static void menu_theme(void) {
    int r, i;
    char buf[96];
    static const char *desc[4] = { "(Bright White on Black)", "(Gold Yellow on Black)", "(Bright Green on Black)", "(Bright Cyan on Black)" };
    for (i = 0; i < 4; i++) { snprintf(buf, sizeof buf, "%s  %s%s", THEME_NAMES[i], desc[i], i == theme ? "  *" : ""); set_item(i, buf); }
    set_item(4, "Back           (Return to options)");
    r = run_menu("--- SELECT COLOR THEME ---", 5, theme, 0);
    if (r >= 0 && r <= 3) { theme = r; save_data(); }
}

static void menu_options(void) {
    int r, i;
    char buf[96];
    for (i = 0; i < 4; i++) { snprintf(buf, sizeof buf, "Difficulty: %s%s", DIFF_NAMES[i], i == cur_diff ? "  *" : ""); set_item(i, buf); }
    set_item(4, "Color Theme");
    set_item(5, "Back        (Return to main menu)");
    r = run_menu("--- OPTIONS ---", 6, cur_diff, 0);
    if (r >= 0 && r <= 3) { cur_diff = r; save_data(); }
    else if (r == 4) menu_theme();
}

static void show_high_scores(void) {
    char buf[96];
    msg_clear();
    msg_add("--- HIGH SCORES ---", THEME_COL[theme], 1.2f);
    msg_add("", 0, 0.5f);
    snprintf(buf, sizeof buf, "ALL-TIME HIGH SCORE : %d pts", high_score);
    msg_add(buf, COL(255,255,255), 0.85f);
    snprintf(buf, sizeof buf, "Record Mode : %s", rec_mode < 0 ? "None" : MODE_NAMES[rec_mode]);
    msg_add(buf, COL(200,210,225), 0.8f);
    snprintf(buf, sizeof buf, "Record Difficulty : %s", rec_diff < 0 ? "None" : DIFF_NAMES[rec_diff]);
    msg_add(buf, COL(200,210,225), 0.8f);
    snprintf(buf, sizeof buf, "LAST GAME SCORE : %d pts", last_score);
    msg_add(buf, COL(255,255,255), 0.85f);
    msg_add("X = torna al menu", COL(115,240,162), 0.7f);
    msg_wait();
}

/* ---------- Classic ---------- */

static void play_classic(void) {
    static const int speeds[4] = { 130, 90, 60, 40 };
    int dx = 1, dy = 0, ndx = 1, ndy = 0, running = 1;
    unsigned long long last, t;
    char buf[64];
    snake_init(&g1, 15, 10, 4);
    score1 = 0;
    reset_world(0);
    new_apple();
    last = now_ms();
    while (running) {
        poll();
        if (pressed & SCE_CTRL_START) {
            t = now_ms();
            if (pause_loop(draw_classic)) break;
            last += now_ms() - t;
        }
        read_dir1(dx, dy, &ndx, &ndy);
        if (now_ms() - last >= (unsigned long long)speeds[cur_diff]) {
            last = now_ms();
            dx = ndx; dy = ndy;
            snake_move(&g1, dx, dy);
            if (hit_wall(&g1) || hit_self(&g1)) { running = 0; }
            else if (g1.x[0] == apx && g1.y[0] == apy) { snake_grow(&g1); score1++; new_apple(); }
        }
        if (running) present(draw_classic);
        nap();
    }
    update_score(score1);
    msg_clear();
    msg_add("SNAKE BASE", THEME_COL[theme], 1.2f);
    msg_add("", 0, 0.5f);
    msg_add("GAME OVER", COL(255,120,135), 1.2f);
    snprintf(buf, sizeof buf, "Punteggio: %d", score1);
    msg_add(buf, COL(255,255,255), 0.9f);
    snprintf(buf, sizeof buf, "HIGH SCORE: %d", high_score);
    msg_add(buf, COL(200,210,225), 0.85f);
    if (score1 == high_score && score1 > 0) msg_add("NUOVO HIGH SCORE!", COL(115,240,162), 0.95f);
    msg_add("X = continua", COL(130,150,178), 0.7f);
    msg_wait();
}

/* ---------- Boss Fight ---------- */

static void impact_msg(const char *line) {
    msg_clear();
    msg_add("", 0, 0.5f);
    msg_add("!!! IMPACT !!!", COL(255,120,135), 1.5f);
    msg_add("", 0, 0.5f);
    msg_add(line, COL(255,255,255), 1.1f);
    hold(draw_msg, 350);
}

static void play_boss(void) {
    static const int hp[4] = { 60, 100, 150, 200 };
    static const int obs_tick[4] = { 35, 25, 18, 12 };
    static const int obs_dur[4] = { 7, 10, 13, 15 };
    static const int wpn_tick[4] = { 80, 100, 120, 150 };
    static const int speeds[4] = { 120, 80, 55, 35 };
    int dx = 1, dy = 0, ndx = 1, ndy = 0, playing = 1, impact = 0, cont_obs = 0, cont_wpn = 0, i;
    unsigned long long last, t, now;
    char buf[64];
    snake_init(&g1, 30, 10, 8);
    score1 = 0;
    boss_max = boss_hp = hp[cur_diff];
    reset_world(0);
    new_apple();
    last = now_ms();
    while (playing) {
        poll();
        if (pressed & SCE_CTRL_START) {
            t = now_ms();
            if (pause_loop(draw_boss)) return;
            t = now_ms() - t;
            last += t;
            for (i = 0; i < MAX_OBS; i++) if (obs[i].active) obs[i].start += t;
        }
        read_dir1(dx, dy, &ndx, &ndy);
        now = now_ms();
        if (now - last >= (unsigned long long)speeds[cur_diff]) {
            last = now;
            dx = ndx; dy = ndy;
            snake_move(&g1, dx, dy);
            if (hit_wall(&g1)) { impact = 1; playing = 0; }
            if (playing && g1.x[0] == apx && g1.y[0] == apy) { snake_grow(&g1); score1++; new_apple(); }
            if (playing && hit_self(&g1)) { impact = 1; playing = 0; }
            if (playing) {
                /* ostacoli */
                cont_obs++;
                if (cont_obs >= obs_tick[cur_diff]) {
                    for (i = 0; i < MAX_OBS; i++) if (!obs[i].active) break;
                    if (i < MAX_OBS) {
                        int ox, oy;
                        rand_free(&ox, &oy);
                        obs[i].x = ox; obs[i].y = oy; obs[i].active = 1;
                        obs[i].start = now_ms(); obs[i].dur = (unsigned long long)obs_dur[cur_diff] * 1000ULL;
                    }
                    cont_obs = 0;
                }
                for (i = 0; i < MAX_OBS; i++)
                    if (obs[i].active && now_ms() - obs[i].start >= obs[i].dur) obs[i].active = 0;
                for (i = 0; i < MAX_OBS; i++)
                    if (obs[i].active && obs[i].x == g1.x[0] && obs[i].y == g1.y[0]) { impact = 1; playing = 0; break; }
            }
            if (playing) {
                /* arma */
                cont_wpn++;
                if (cont_wpn >= wpn_tick[cur_diff] && !wpn.active) {
                    int wx, wy;
                    rand_free(&wx, &wy);
                    wpn.x = wx; wpn.y = wy; wpn.active = 1; wpn.left = 100;
                    cont_wpn = 0;
                }
                if (wpn.active) { wpn.left--; if (wpn.left <= 0) wpn.active = 0; }
                if (wpn.active && g1.x[0] == wpn.x && g1.y[0] == wpn.y) {
                    wpn.active = 0;
                    boss_hp -= 20;
                    if (boss_hp < 0) boss_hp = 0;
                }
                if (boss_hp <= 0) playing = 0;
            }
        }
        if (playing) present(draw_boss);
        nap();
    }
    if (impact) {
        hold(draw_boss, 100);
        snake_move(&g1, -dx, -dy);
        hold(draw_boss, 150);
        impact_msg("SNAKE CRASH!");
    }
    update_score(score1);
    msg_clear();
    msg_add("", 0, 0.5f);
    if (boss_hp <= 0) {
        msg_add("BOSS SCONFITTO!", COL(115,240,162), 1.4f);
        msg_add("", 0, 0.5f);
        msg_add("HAI VINTO LA BATTAGLIA!", COL(255,255,255), 1.0f);
    } else {
        msg_add("GAME OVER", COL(255,120,135), 1.4f);
        msg_add("", 0, 0.5f);
        msg_add("HAI PERSO!", COL(255,255,255), 1.0f);
    }
    snprintf(buf, sizeof buf, "Punteggio: %d", score1);
    msg_add(buf, COL(200,210,225), 0.9f);
    msg_add("X = continua", COL(130,150,178), 0.7f);
    msg_wait();
}

/* ---------- 2 Player ---------- */

static int ready1, ready2;

static void build_ready_msg(const char *last_line, unsigned int lc) {
    msg_clear();
    msg_add("2 PLAYER BATTLE", THEME_COL[theme], 1.2f);
    msg_add("", 0, 0.5f);
    msg_add(ready1 ? "PLAYER 1: [ READY ]" : "PLAYER 1: [ NOT READY ]", COL(115,240,162), 0.9f);
    msg_add(ready2 ? "PLAYER 2: [ READY ]" : "PLAYER 2: [ NOT READY ]", COL(130,170,255), 0.9f);
    msg_add("", 0, 0.5f);
    msg_add(last_line, lc, 1.0f);
}

static void two_countdown(const char *s) {
    msg_clear();
    msg_add("2 PLAYER BATTLE", THEME_COL[theme], 1.2f);
    msg_add("", 0, 0.5f);
    msg_add("PLAYER 1: [ READY ]", COL(115,240,162), 0.9f);
    msg_add("PLAYER 2: [ READY ]", COL(130,170,255), 0.9f);
    msg_add("", 0, 0.5f);
    msg_add(s, COL(255,255,255), 1.6f);
}

static void play_two(void) {
    int d1x = 1, d1y = 0, n1x = 1, n1y = 0, d2x = 1, d2y = 0, n2x = 1, n2y = 0;
    int vivo1 = 1, vivo2 = 1, partita = 1, imp1 = 0, imp2 = 0, i, mx;
    unsigned long long last, t;
    char buf[64];

    ready1 = ready2 = 0;
    for (;;) {
        poll();
        if (pressed & SCE_CTRL_L1) ready1 = 1;
        if (pressed & SCE_CTRL_R1) ready2 = 1;
        if (pressed & (SCE_CTRL_CIRCLE | SCE_CTRL_START)) return;
        if (ready1 && ready2) break;
        build_ready_msg("L = PLAYER 1     R = PLAYER 2     O = esci", COL(200,210,225));
        present(draw_msg);
        nap();
    }
    two_countdown("3..."); hold(draw_msg, 700);
    two_countdown("2..."); hold(draw_msg, 700);
    two_countdown("1..."); hold(draw_msg, 700);
    two_countdown("GO!");  hold(draw_msg, 500);

    snake_init(&g1, 15, 10, 7);
    snake_init(&g2, 45, 10, 7);
    score1 = score2 = 0;
    reset_world(1);
    new_apple();
    last = now_ms();

    while (partita) {
        poll();
        if (pressed & SCE_CTRL_START) {
            t = now_ms();
            if (pause_loop(draw_two)) return;
            last += now_ms() - t;
        }
        read_dir1(d1x, d1y, &n1x, &n1y);
        read_dir2(d2x, d2y, &n2x, &n2y);
        if (now_ms() - last >= 85) {
            last = now_ms();
            d1x = n1x; d1y = n1y; d2x = n2x; d2y = n2y;
            if (vivo1) snake_move(&g1, d1x, d1y);
            if (vivo2) snake_move(&g2, d2x, d2y);
            imp1 = imp2 = 0;
            if (vivo1 && vivo2 && g1.x[0] == g2.x[0] && g1.y[0] == g2.y[0]) { vivo1 = vivo2 = 0; imp1 = imp2 = 1; }
            if (vivo1) {
                if (hit_wall(&g1) || hit_self(&g1)) { vivo1 = 0; imp1 = 1; }
            }
            if (vivo2) {
                if (hit_wall(&g2) || hit_self(&g2)) { vivo2 = 0; imp2 = 1; }
            }
            if (vivo1) {
                for (i = 0; i < g2.len; i++) if (g1.x[0] == g2.x[i] && g1.y[0] == g2.y[i]) { vivo1 = 0; imp1 = 1; break; }
            }
            if (vivo2) {
                for (i = 0; i < g1.len; i++) if (g2.x[0] == g1.x[i] && g2.y[0] == g1.y[i]) { vivo2 = 0; imp2 = 1; break; }
            }
            if (vivo1 && g1.x[0] == apx && g1.y[0] == apy) { snake_grow(&g1); score1++; new_apple(); }
            if (vivo2 && g2.x[0] == apx && g2.y[0] == apy) { snake_grow(&g2); score2++; new_apple(); }
            if (!vivo1 || !vivo2) partita = 0;
        }
        if (partita) present(draw_two);
        nap();
    }

    if (imp1 || imp2) {
        hold(draw_two, 100);
        if (imp1) snake_move(&g1, -d1x, -d1y);
        if (imp2) snake_move(&g2, -d2x, -d2y);
        hold(draw_two, 150);
        impact_msg(imp1 && imp2 ? "DOUBLE CRASH!" : (imp1 ? "PLAYER 1 CRASH!" : "PLAYER 2 CRASH!"));
    }

    msg_clear();
    msg_add("2 PLAYER BATTLE", THEME_COL[theme], 1.2f);
    msg_add("", 0, 0.5f);
    if (!vivo1 && !vivo2) { msg_add("PAREGGIO!", COL(255,255,255), 1.3f); msg_add("Entrambi i giocatori sono morti.", COL(200,210,225), 0.8f); }
    else if (!vivo1) { msg_add("PLAYER 2 HA VINTO!", COL(130,170,255), 1.3f); msg_add("Player 1 e' stato eliminato.", COL(200,210,225), 0.8f); }
    else { msg_add("PLAYER 1 HA VINTO!", COL(115,240,162), 1.3f); msg_add("Player 2 e' stato eliminato.", COL(200,210,225), 0.8f); }
    msg_add("", 0, 0.5f);
    snprintf(buf, sizeof buf, "PLAYER 1 - Mele: %d", score1);
    msg_add(buf, COL(115,240,162), 0.9f);
    snprintf(buf, sizeof buf, "PLAYER 2 - Mele: %d", score2);
    msg_add(buf, COL(130,170,255), 0.9f);
    msg_add("X = continua", COL(130,150,178), 0.7f);
    mx = score1 > score2 ? score1 : score2;
    update_score(mx);
    msg_wait();
}

/* ---------- main ---------- */

int main(void) {
    int sel, quit = 0;
    srand((unsigned int)time(NULL));
    sceCtrlSetSamplingMode(SCE_CTRL_MODE_ANALOG);
    vita2d_init();
    vita2d_set_clear_color(RGBA8(7,13,24,255));
    g_font = vita2d_load_default_pgf();
    load_data();

    while (!quit) {
        set_item(0, "START GAME");
        set_item(1, "SELECT MODE");
        set_item(2, "OPTIONS");
        set_item(3, "HIGH SCORES");
        set_item(4, "EXIT");
        sel = run_menu("", 5, 0, 1);
        if (sel == 0) {
            if (cur_mode < 0) {
                msg_clear();
                msg_add("SNAKE REMASTERED", THEME_COL[theme], 1.2f);
                msg_add("", 0, 0.5f);
                msg_add("You must select a game mode first!", COL(255,255,255), 0.9f);
                msg_add("", 0, 0.5f);
                msg_add("Go to SELECT MODE.", COL(200,210,225), 0.85f);
                msg_add("X = continua", COL(130,150,178), 0.7f);
                msg_wait();
            } else if (cur_mode == 0) play_classic();
            else if (cur_mode == 1) play_boss();
            else play_two();
        }
        else if (sel == 1) menu_select_mode();
        else if (sel == 2) menu_options();
        else if (sel == 3) show_high_scores();
        else if (sel == 4) {
            msg_clear();
            msg_add("", 0, 0.5f);
            msg_add("THANK YOU FOR PLAYING!", THEME_COL[theme], 1.3f);
            msg_add("", 0, 0.5f);
            msg_add("SNAKE REMASTERED", COL(255,255,255), 1.0f);
            hold(draw_msg, 700);
            quit = 1;
        }
    }
    vita2d_fini();
    sceKernelExitProcess(0);
    return 0;
}
