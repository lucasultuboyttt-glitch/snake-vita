/* Cinematica iniziale - motore. Dati generati in cutscene_data.h (tools/cutscene/make_cutscene.py). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <psp2/ctrl.h>
#include <psp2/audioout.h>
#include <psp2/gxm.h>
#include <psp2/kernel/processmgr.h>
#include <psp2/kernel/threadmgr.h>
#include <vita2d.h>
#include "cutscene.h"

#define SCR_W 960
#define SCR_H 544
#define IMG_W 1056
#define IMG_H 600
#define MAX_SEG 16
#define MAX_PART 64
#define GRAIN 1024
#define OUT_RATE 48000
#define AUDIO_DIR "app0:assets/cutscene/audio/"

typedef struct { const char *file; int role; float chars; float base; } CsSeg;
typedef struct { float f; int type; unsigned int color; float a; float b; } CsEvent;
typedef struct {
    const char *img, *voice; int cue; int nseg; const CsSeg *seg; int nev; const CsEvent *ev;
    float z0, z1, px0, py0, px1, py1;
    unsigned int tint; float tint_a, tint_flick;
    float fog_a, fog_speed;
    int embers; unsigned int ember_col; float ember_speed;
    float lead, tail;
} CsScene;

#include "cutscene_data.h"

static const char *MUSIC_FILE[5] = {
    AUDIO_DIR "music_0_regno.wav", AUDIO_DIR "music_1_intrigo.wav", AUDIO_DIR "music_2_tradimento.wav",
    AUDIO_DIR "music_3_maledizione.wav", AUDIO_DIR "music_4_inferno.wav" };
static const char *SFX_FILE[5] = {
    AUDIO_DIR "sfx_0_porta.wav", AUDIO_DIR "sfx_1_spada.wav", AUDIO_DIR "sfx_2_magia.wav",
    AUDIO_DIR "sfx_3_rombo.wav", AUDIO_DIR "sfx_4_corona.wav" };

/* =================================================================== WAV / AUDIO */
typedef struct { FILE *f; long start, len, pos; int rate, ok, loop; short prev; } Wav;

static int rd_u32(FILE *f, unsigned int *v) { unsigned char b[4]; if (fread(b, 1, 4, f) != 4) return 0; *v = b[0] | (b[1] << 8) | (b[2] << 16) | ((unsigned)b[3] << 24); return 1; }

/* apre un WAV PCM 16 bit mono; ritorna 1 se ok */
static int wav_open(Wav *w, const char *path, int loop) {
    char id[4]; unsigned int sz, rate = 0; unsigned short ch = 0, bits = 0, fmt = 0;
    memset(w, 0, sizeof *w);
    w->f = fopen(path, "rb");
    if (!w->f) return 0;
    if (fread(id, 1, 4, w->f) != 4 || memcmp(id, "RIFF", 4)) goto bad;
    if (!rd_u32(w->f, &sz)) goto bad;
    if (fread(id, 1, 4, w->f) != 4 || memcmp(id, "WAVE", 4)) goto bad;
    for (;;) {
        if (fread(id, 1, 4, w->f) != 4 || !rd_u32(w->f, &sz)) goto bad;
        if (!memcmp(id, "fmt ", 4)) {
            unsigned char b[16];
            if (sz < 16 || fread(b, 1, 16, w->f) != 16) goto bad;
            fmt = b[0] | (b[1] << 8); ch = b[2] | (b[3] << 8);
            rate = b[4] | (b[5] << 8) | (b[6] << 16) | ((unsigned)b[7] << 24); bits = b[14] | (b[15] << 8);
            if (sz > 16) fseek(w->f, sz - 16 + (sz & 1), SEEK_CUR);
        } else if (!memcmp(id, "data", 4)) {
            w->start = ftell(w->f); w->len = sz; break;
        } else fseek(w->f, sz + (sz & 1), SEEK_CUR);
    }
    if (fmt != 1 || ch != 1 || bits != 16 || (rate != 24000 && rate != 48000)) goto bad;
    w->rate = rate; w->ok = 1; w->loop = loop; w->pos = 0;
    return 1;
bad:
    fclose(w->f); w->f = NULL; w->ok = 0; return 0;
}
static void wav_close(Wav *w) { if (w->f) fclose(w->f); w->f = NULL; w->ok = 0; }
static float wav_seconds(const char *path) {
    Wav w; float s;
    if (!wav_open(&w, path, 0)) return 0.0f;
    s = (float)(w.len / 2) / (float)w.rate; wav_close(&w); return s;
}
/* legge n campioni di uscita a 48 kHz (n pari), con upsample lineare se il file e' a 24 kHz.
   ritorna 0 quando il file e' finito (e riempie di silenzio) */
static int wav_mix_read(Wav *w, short *dst, int n) {
    short src[GRAIN]; int mul = (w->rate == 24000) ? 2 : 1, need = n / mul, got = 0, i, alive = 1;
    while (got < need) {
        long remain = w->len - w->pos; int want = need - got; long take;
        if (remain <= 0) {
            if (w->loop) { fseek(w->f, w->start, SEEK_SET); w->pos = 0; continue; }
            alive = 0; break;
        }
        take = (remain / 2 < want) ? remain / 2 : want;
        if (take <= 0) { w->pos = w->len; continue; }
        if (fread(src + got, 2, take, w->f) != (size_t)take) { w->pos = w->len; take = 0; }
        else w->pos += take * 2;
        got += (int)take;
    }
    for (i = got; i < need; i++) src[i] = 0;
    if (mul == 2) {
        for (i = 0; i < need; i++) { dst[2 * i] = (short)((src[i] + w->prev) / 2); dst[2 * i + 1] = src[i]; w->prev = src[i]; }
    } else for (i = 0; i < need; i++) dst[i] = src[i];
    return alive;
}

typedef struct { short *data; int n; int pos; } Sfx;

static int a_port = -1, a_run = 0;
static SceUID a_thr = -1;
static Wav a_music, a_voice;
static Sfx a_sfx[5];
static volatile int m_req = -1, m_cur = -1, v_cmd = 0, v_ack = 0, sfx_cmd[5];
static volatile float m_vol = 0.0f, master = 1.0f, m_target = 0.55f;
static char v_path[160];

static void load_sfx(void) {
    int i;
    for (i = 0; i < 5; i++) {
        Wav w; short *buf; int n, got = 0;
        a_sfx[i].data = NULL; a_sfx[i].n = 0; a_sfx[i].pos = -1;
        if (!wav_open(&w, SFX_FILE[i], 0)) continue;
        n = (int)(w.len / 2) * (w.rate == 24000 ? 2 : 1);
        buf = (short *)malloc((size_t)(n + GRAIN) * sizeof(short));
        if (!buf) { wav_close(&w); continue; }
        while (got < n) { int alive = wav_mix_read(&w, buf + got, GRAIN); got += GRAIN; if (!alive) break; }
        a_sfx[i].data = buf; a_sfx[i].n = n; wav_close(&w);
    }
}

static int audio_thread(SceSize args, void *argp) {
    short out[GRAIN], tmp[GRAIN]; int acc[GRAIN]; int i, k;
    const float step = (float)GRAIN / OUT_RATE;
    (void)args; (void)argp;
    while (a_run) {
        memset(acc, 0, sizeof acc);
        /* musica con dissolvenza incrociata */
        if (m_req != m_cur) {
            if (m_vol > 0.0f) { m_vol -= step / 1.2f; if (m_vol < 0.0f) m_vol = 0.0f; }
            if (m_vol <= 0.0f) {
                wav_close(&a_music);
                if (m_req >= 0 && m_req < 5) wav_open(&a_music, MUSIC_FILE[m_req], 1);
                m_cur = m_req;
            }
        } else if (m_cur >= 0 && m_vol < m_target * master) { m_vol += step / 1.6f; if (m_vol > m_target * master) m_vol = m_target * master; }
        else if (m_vol > m_target * master) { m_vol -= step / 0.6f; if (m_vol < m_target * master) m_vol = m_target * master; }
        if (a_music.ok && m_vol > 0.0f) {
            wav_mix_read(&a_music, tmp, GRAIN);
            for (i = 0; i < GRAIN; i++) acc[i] += (int)(tmp[i] * m_vol);
        }
        /* voce narrante */
        if (v_cmd != v_ack) { wav_close(&a_voice); if (v_path[0]) wav_open(&a_voice, v_path, 0); v_ack = v_cmd; }
        if (a_voice.ok) {
            if (!wav_mix_read(&a_voice, tmp, GRAIN)) wav_close(&a_voice);
            for (i = 0; i < GRAIN; i++) acc[i] += (int)(tmp[i] * 1.0f * master);
        }
        /* effetti */
        for (k = 0; k < 5; k++) {
            if (sfx_cmd[k]) { a_sfx[k].pos = 0; sfx_cmd[k] = 0; }
            if (a_sfx[k].data && a_sfx[k].pos >= 0) {
                for (i = 0; i < GRAIN && a_sfx[k].pos < a_sfx[k].n; i++, a_sfx[k].pos++) acc[i] += (int)(a_sfx[k].data[a_sfx[k].pos] * 0.9f * master);
                if (a_sfx[k].pos >= a_sfx[k].n) a_sfx[k].pos = -1;
            }
        }
        for (i = 0; i < GRAIN; i++) { int v = acc[i]; if (v > 32767) v = 32767; if (v < -32768) v = -32768; out[i] = (short)v; }
        sceAudioOutOutput(a_port, out);
    }
    return 0;
}

static void audio_start(void) {
    int i;
    load_sfx();
    a_port = sceAudioOutOpenPort(SCE_AUDIO_OUT_PORT_TYPE_MAIN, GRAIN, OUT_RATE, SCE_AUDIO_OUT_MODE_MONO);
    if (a_port < 0) return;
    for (i = 0; i < 5; i++) sfx_cmd[i] = 0;
    a_run = 1;
    a_thr = sceKernelCreateThread("cs_audio", audio_thread, 0x10000100, 0x10000, 0, 0, NULL);
    if (a_thr >= 0) sceKernelStartThread(a_thr, 0, NULL); else a_run = 0;
}
static void audio_stop(void) {
    int i, ret = 0;
    if (a_run) { a_run = 0; if (a_thr >= 0) { sceKernelWaitThreadEnd(a_thr, &ret, NULL); sceKernelDeleteThread(a_thr); } }
    a_thr = -1;
    if (a_port >= 0) { sceAudioOutReleasePort(a_port); a_port = -1; }
    wav_close(&a_music); wav_close(&a_voice);
    for (i = 0; i < 5; i++) { free(a_sfx[i].data); a_sfx[i].data = NULL; }
    m_req = -1; m_cur = -1; m_vol = 0.0f;
}
static void music_cue(int c) { m_req = c; }
static void voice_play(const char *path) { strncpy(v_path, path, sizeof v_path - 1); v_path[sizeof v_path - 1] = 0; v_cmd++; }
static void sfx_play(int id) { if (id >= 0 && id < 5) sfx_cmd[id] = 1; }

/* =================================================================== GRAFICA */
static vita2d_texture *t_fog, *t_vig, *t_skip;
static unsigned int btn_prev;

static double now_s(void) { return (double)sceKernelGetProcessTimeWide() / 1000000.0; }
static float clampf(float v, float a, float b) { return v < a ? a : (v > b ? b : v); }
static float lerpf(float a, float b, float t) { return a + (b - a) * t; }
static float smooth(float t) { t = clampf(t, 0, 1); return t * t * (3 - 2 * t); }
static unsigned int with_alpha(unsigned int c, float a) { return (c & 0x00FFFFFF) | ((unsigned int)(clampf(a, 0, 1) * 255.0f) << 24); }
static float hash01(int n0) {   /* pseudo-casuale deterministico in [0,1) */
    unsigned int n = (unsigned int)n0; n = (n << 13) ^ n;
    return (float)((n * (n * n * 15731u + 789221u) + 1376312589u) & 0x7fffffffu) / 2147483648.0f;
}

static vita2d_texture *load_tex(const char *path) {
    vita2d_texture *t = vita2d_load_PNG_file(path);
    if (t) vita2d_texture_set_filters(t, SCE_GXM_TEXTURE_FILTER_LINEAR, SCE_GXM_TEXTURE_FILTER_LINEAR);
    return t;
}

typedef struct {
    float start[MAX_SEG], end[MAX_SEG];
    float lead, body, tail, total;
    float ev_t[16];
    int ev_done[16];
} Timing;

static void compute_timing(const CsScene *s, float voice_len, Timing *tm) {
    int i; float sum = 0, acc = 0, tot_chars = 0;
    tm->lead = s->lead; tm->tail = s->tail;
    for (i = 0; i < s->nseg; i++) { sum += s->seg[i].base; tot_chars += s->seg[i].chars; }
    tm->body = voice_len > 0.0f ? voice_len + 0.4f : sum;
    for (i = 0; i < s->nseg; i++) {
        if (voice_len > 0.0f) { tm->start[i] = tm->body * acc / tot_chars; acc += s->seg[i].chars; tm->end[i] = tm->body * acc / tot_chars; }
        else { tm->start[i] = acc; acc += s->seg[i].base; tm->end[i] = acc; }
    }
    tm->total = tm->lead + tm->body + tm->tail;
    for (i = 0; i < s->nev && i < 16; i++) { tm->ev_t[i] = tm->lead + s->ev[i].f * tm->body; tm->ev_done[i] = 0; }
}

static void draw_ember_field(const CsScene *s, float t, float alpha) {
    int i;
    for (i = 0; i < s->embers; i++) {
        float sp = s->ember_speed * (0.5f + 0.9f * hash01(i * 3 + 1));
        float ph = hash01(i * 7 + 2) * 700.0f;
        float y = SCR_H + 20 - fmodf(t * sp + ph, SCR_H + 60);
        float x = hash01(i * 11 + 3) * SCR_W + sinf(t * 0.8f + i) * 14.0f;
        float life = clampf(1.0f - fabsf((y - SCR_H * 0.5f) / (SCR_H * 0.62f)), 0, 1);
        float sz = 1.5f + 2.0f * hash01(i * 5 + 4);
        vita2d_draw_rectangle(x, y, sz, sz, with_alpha(s->ember_col, life * 0.85f * alpha));
    }
}

static void draw_frame(const CsScene *s, const Timing *tm, vita2d_texture *img, vita2d_texture *sub, float sub_a,
                       float t, float shake, float flash, unsigned int flash_col, float fade, int skip_hint) {
    float u = clampf((t - tm->lead * 0.0f) / tm->total, 0, 1), z, px, py, sx = 0, sy = 0, w, h, x0, y0, fl;
    int i;
    vita2d_start_drawing(); vita2d_clear_screen();
    z = lerpf(s->z0, s->z1, smooth(u));
    px = lerpf(s->px0, s->px1, u); py = lerpf(s->py0, s->py1, u);
    px += 2.5f * sinf(t * 0.55f) + 1.2f * sinf(t * 1.3f + 1.0f); py += 1.8f * sinf(t * 0.43f + 2.0f);     /* respiro della camera */
    if (shake > 0.0f) { sx = shake * sinf(t * 83.0f); sy = shake * cosf(t * 71.0f); }
    if (img) {
        w = IMG_W * z; h = IMG_H * z;
        px = clampf(px, -(w - SCR_W) / 2 + 1, (w - SCR_W) / 2 - 1); py = clampf(py, -(h - SCR_H) / 2 + 1, (h - SCR_H) / 2 - 1);
        x0 = (SCR_W - w) / 2 + px + sx; y0 = (SCR_H - h) / 2 + py + sy;
        vita2d_draw_texture_scale(img, x0, y0, z, z);
    }
    /* colore d'ambiente + tremolio di fiamma */
    fl = s->tint_a + s->tint_flick * (0.5f * sinf(t * 13.1f) + 0.3f * sinf(t * 7.3f + 1.0f) + 0.2f * sinf(t * 23.7f));
    vita2d_draw_rectangle(0, 0, SCR_W, SCR_H, with_alpha(s->tint, fl));
    /* nebbia a due strati */
    if (t_fog && s->fog_a > 0.0f) {
        float o1 = fmodf(t * s->fog_speed, 1024.0f), o2 = fmodf(t * s->fog_speed * 0.55f + 400.0f, 1024.0f);
        vita2d_draw_texture_tint(t_fog, -o1, 250, with_alpha(0xFFFFFFFF, s->fog_a * 3.2f));
        vita2d_draw_texture_tint(t_fog, 1024 - o1, 250, with_alpha(0xFFFFFFFF, s->fog_a * 3.2f));
        vita2d_draw_texture_tint(t_fog, -o2, 290, with_alpha(0xFFFFFFFF, s->fog_a * 2.2f));
        vita2d_draw_texture_tint(t_fog, 1024 - o2, 290, with_alpha(0xFFFFFFFF, s->fog_a * 2.2f));
    }
    draw_ember_field(s, t, 1.0f);
    if (t_vig) vita2d_draw_texture_tint(t_vig, 0, 0, 0xFFFFFFFF);
    if (flash > 0.0f) vita2d_draw_rectangle(0, 0, SCR_W, SCR_H, with_alpha(flash_col, flash));
    /* fascia scura per i sottotitoli */
    for (i = 0; i < 8; i++) vita2d_draw_rectangle(0, 330 + i * 27, SCR_W, 27, with_alpha(0xFF000000, 0.075f * (i + 1) * 0.9f));
    if (sub && sub_a > 0.0f) vita2d_draw_texture_tint(sub, 0, SCR_H - 150 - 8, with_alpha(0xFFFFFFFF, sub_a));
    if (skip_hint && t_skip) vita2d_draw_texture_tint(t_skip, SCR_W - 340, 14, 0xFFFFFFFF);
    if (fade > 0.0f) vita2d_draw_rectangle(0, 0, SCR_W, SCR_H, with_alpha(0xFF000000, fade));
    vita2d_end_drawing(); vita2d_swap_buffers();
}

/* ritorna 1 se saltata. START due volte (entro 2.5 s) per saltare */
static int poll_skip(double now, double *hint_until) {
    SceCtrlData pad; unsigned int pressed;
    sceCtrlPeekBufferPositive(0, &pad, 1);
    pressed = pad.buttons & ~btn_prev; btn_prev = pad.buttons;
    if (pressed & SCE_CTRL_START) {
        if (now < *hint_until) return 1;
        *hint_until = now + 2.5;
    }
    return 0;
}

static void fade_audio_out(void) { master = 0.0f; }

int cutscene_play(void) {
    int si, i, skipped = 0, cur_seg = -1, voice_started;
    double t0, hint_until = 0, last;
    vita2d_texture *img = NULL, *sub = NULL;
    SceCtrlData pad;

    sceCtrlPeekBufferPositive(0, &pad, 1); btn_prev = pad.buttons;
    t_fog = load_tex("app0:assets/cutscene/fx/fog.png");
    t_vig = load_tex("app0:assets/cutscene/fx/vignette.png");
    t_skip = load_tex("app0:assets/cutscene/fx/skip.png");
    master = 1.0f;
    audio_start();

    for (si = 0; si < N_SCENES && !skipped; si++) {
        const CsScene *s = &SCENES[si];
        Timing tm; float vlen; double now, t; float fade, flash = 0, shake = 0; unsigned int flash_col = 0xFFFFFFFF;
        float ev_start[16], ev_len[16], ev_peak[16]; int ev_kind[16];
        vlen = wav_seconds(s->voice);
        compute_timing(s, vlen, &tm);
        img = load_tex(s->img);
        if (s->cue != m_req) music_cue(s->cue);
        cur_seg = -1; voice_started = 0;
        for (i = 0; i < 16; i++) { ev_len[i] = 0; ev_kind[i] = 0; ev_peak[i] = 0; ev_start[i] = 0; }
        t0 = now_s(); last = t0;
        for (;;) {
            float sub_a = 0, sh = 0, fl = 0;
            now = now_s(); t = now - t0; (void)last; last = now;
            if (poll_skip(now, &hint_until)) { skipped = 1; break; }
            if (t >= tm.total) break;
            /* dissolvenze di inizio e fine scena */
            fade = 0;
            if (t < 0.9) fade = 1.0f - (float)(t / 0.9);
            if (t > tm.total - 0.9) fade = (float)((t - (tm.total - 0.9)) / 0.9);
            /* voce */
            if (!voice_started && vlen > 0.0f && t >= tm.lead) { voice_play(s->voice); voice_started = 1; }
            /* eventi: scosse, lampi, suoni */
            for (i = 0; i < s->nev && i < 16; i++) {
                if (!tm.ev_done[i] && t >= tm.ev_t[i]) {
                    tm.ev_done[i] = 1;
                    if (s->ev[i].type == 3) sfx_play((int)s->ev[i].a);
                    else { ev_kind[i] = s->ev[i].type; ev_start[i] = (float)t; ev_peak[i] = s->ev[i].a; ev_len[i] = s->ev[i].b; if (s->ev[i].type == 2) flash_col = s->ev[i].color; }
                }
                if (ev_kind[i] && t - ev_start[i] < ev_len[i]) {
                    float k = 1.0f - (float)(t - ev_start[i]) / ev_len[i];
                    if (ev_kind[i] == 1) { if (ev_peak[i] * k > sh) sh = ev_peak[i] * k; }
                    else { if (ev_peak[i] * k * k > fl) fl = ev_peak[i] * k * k; }
                }
            }
            shake = sh; flash = fl;
            /* sottotitolo corrente */
            {
                int want = -1; double st = t - tm.lead;
                for (i = 0; i < s->nseg; i++) if (st >= tm.start[i] && st < tm.end[i]) { want = i; break; }
                if (want != cur_seg) {
                    if (sub) { vita2d_wait_rendering_done(); vita2d_free_texture(sub); sub = NULL; }
                    if (want >= 0) sub = load_tex(s->seg[want].file);
                    cur_seg = want;
                }
                if (want >= 0) {
                    float a = (float)(st - tm.start[want]), b = (float)(tm.end[want] - st);
                    sub_a = clampf(a / 0.35f, 0, 1) * clampf(b / 0.35f, 0, 1);
                }
            }
            draw_frame(s, &tm, img, sub, sub_a, (float)t, shake, flash, flash_col, fade, now < hint_until);
        }
        if (sub) { vita2d_wait_rendering_done(); vita2d_free_texture(sub); sub = NULL; }
        if (img) { vita2d_wait_rendering_done(); vita2d_free_texture(img); img = NULL; }
    }

    /* titolo finale */
    if (!skipped) {
        vita2d_texture *title = load_tex("app0:assets/title.png");
        double a0 = now_s(), n2;
        CsScene fake = SCENES[N_SCENES - 1]; Timing ft; memset(&ft, 0, sizeof ft); ft.total = 1;
        fake.embers = 0; fake.fog_a = 0; fake.tint_a = 0; fake.tint_flick = 0;
        for (;;) {
            float t, a;
            n2 = now_s(); t = (float)(n2 - a0);
            if (poll_skip(n2, &hint_until) || t > 5.2f) break;
            a = clampf(t / 1.2f, 0, 1) * clampf((5.2f - t) / 1.0f, 0, 1);
            vita2d_start_drawing(); vita2d_clear_screen();
            if (title) {
                int tw = vita2d_texture_get_width(title), th = vita2d_texture_get_height(title);
                vita2d_draw_texture_tint_scale(title, (SCR_W - tw * 1.6f) / 2, (SCR_H - th * 1.6f) / 2, 1.6f, 1.6f, with_alpha(0xFFFFFFFF, a));
            }
            vita2d_end_drawing(); vita2d_swap_buffers();
        }
        if (title) { vita2d_wait_rendering_done(); vita2d_free_texture(title); }
        (void)ft; (void)fake;
    }

    fade_audio_out();
    sceKernelDelayThread(700000);
    audio_stop();
    if (t_fog) { vita2d_wait_rendering_done(); vita2d_free_texture(t_fog); t_fog = NULL; }
    if (t_vig) { vita2d_wait_rendering_done(); vita2d_free_texture(t_vig); t_vig = NULL; }
    if (t_skip) { vita2d_wait_rendering_done(); vita2d_free_texture(t_skip); t_skip = NULL; }
    return skipped ? 0 : 1;
}
