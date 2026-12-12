#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <psp2/audioout.h>
#include <psp2/kernel/threadmgr.h>
#include "audio.h"
#include "config.h"
#include "log.h"

#define SAMPLE_RATE 48000
#define GRAIN 1024
#define MAX_VOICES 4

typedef struct { short *data; int len; } Sfx;
typedef struct { const Sfx *sfx; int pos; } Voice;

static const char *k_names[SFX_COUNT] = { "sfx_navigate", "sfx_confirm", "sfx_thunder" };
static Sfx g_sfx[SFX_COUNT];
static Voice g_voice[MAX_VOICES];
static volatile int g_run = 0;
static int g_port = -1;
static SceUID g_thread = -1;

/* legge un .wav PCM16 (mono o stereo, 48 kHz); stereo viene convertito in mono */
static int load_wav(const char *path, Sfx *out) {
    FILE *f = fopen(path, "rb");
    unsigned char hdr[12], ck[8];
    int ch = 0, bits = 0, rate = 0, ok = 0;
    if (!f) return 0;
    if (fread(hdr, 1, 12, f) != 12 || memcmp(hdr, "RIFF", 4) || memcmp(hdr + 8, "WAVE", 4)) { fclose(f); return 0; }
    while (fread(ck, 1, 8, f) == 8) {
        unsigned int sz = ck[4] | (ck[5] << 8) | (ck[6] << 16) | ((unsigned)ck[7] << 24);
        if (!memcmp(ck, "fmt ", 4) && sz >= 16) {
            unsigned char fm[16];
            if (fread(fm, 1, 16, f) != 16) break;
            ch = fm[2] | (fm[3] << 8); rate = fm[4] | (fm[5] << 8) | (fm[6] << 16) | (fm[7] << 24); bits = fm[14] | (fm[15] << 8);
            if (sz > 16) fseek(f, (long)(sz - 16), SEEK_CUR);
        } else if (!memcmp(ck, "data", 4)) {
            if ((ch == 1 || ch == 2) && bits == 16 && rate == SAMPLE_RATE && sz > 0 && sz < 4000000u) {
                short *raw = (short *)malloc(sz);
                if (raw && fread(raw, 1, sz, f) == sz) {
                    int frames = (int)(sz / (2 * ch)), i;
                    short *mono = (short *)malloc((size_t)frames * 2);
                    if (mono) {
                        for (i = 0; i < frames; i++) mono[i] = (ch == 1) ? raw[i] : (short)((raw[2 * i] + raw[2 * i + 1]) / 2);
                        out->data = mono; out->len = frames; ok = 1;
                    }
                }
                free(raw);
            }
            break;
        } else {
            fseek(f, (long)sz + (long)(sz & 1u), SEEK_CUR);
        }
    }
    fclose(f);
    return ok;
}

/* thread audio: mescola le voci attive e le invia alla porta (blocca da solo al ritmo giusto) */
static int audio_thread(SceSize args, void *argp) {
    static short buf[GRAIN];
    (void)args; (void)argp;
    while (g_run) {
        int i, v;
        memset(buf, 0, sizeof(buf));
        for (v = 0; v < MAX_VOICES; v++) {
            const Sfx *s = g_voice[v].sfx;
            if (!s) continue;
            for (i = 0; i < GRAIN && g_voice[v].pos < s->len; i++, g_voice[v].pos++) {
                int mix = buf[i] + s->data[g_voice[v].pos];
                buf[i] = (short)(mix > 32767 ? 32767 : (mix < -32768 ? -32768 : mix));
            }
            if (g_voice[v].pos >= s->len) g_voice[v].sfx = NULL;
        }
        sceAudioOutOutput(g_port, buf);
    }
    return 0;
}

void audio_init(void) {
    int i, loaded = 0;
    char path[160];
    memset(g_sfx, 0, sizeof(g_sfx)); memset(g_voice, 0, sizeof(g_voice));
    for (i = 0; i < SFX_COUNT; i++) {
        snprintf(path, sizeof(path), ASSET_DIR "%s.wav", k_names[i]);
        if (load_wav(path, &g_sfx[i])) loaded++;
        else log_write("audio: %s mancante o non valido (si procede senza suono)", path);
    }
    if (!loaded) return;
    g_port = sceAudioOutOpenPort(SCE_AUDIO_OUT_PORT_TYPE_MAIN, GRAIN, SAMPLE_RATE, SCE_AUDIO_OUT_MODE_MONO);
    if (g_port < 0) { log_write("audio: porta non aperta (%d)", g_port); return; }
    g_run = 1;
    g_thread = sceKernelCreateThread("snk_audio", audio_thread, 0x10000100, 0x10000, 0, 0, NULL);
    if (g_thread < 0) { g_run = 0; log_write("audio: thread non creato"); return; }
    sceKernelStartThread(g_thread, 0, NULL);
}

void audio_play(SfxId id) {
    int v;
    if (!g_run || id < 0 || id >= SFX_COUNT || !g_sfx[id].data) return;
    for (v = 0; v < MAX_VOICES; v++)
        if (!g_voice[v].sfx) { g_voice[v].pos = 0; g_voice[v].sfx = &g_sfx[id]; return; }
    g_voice[0].pos = 0; g_voice[0].sfx = &g_sfx[id];     /* tutte occupate: riparte la prima */
}

void audio_shutdown(void) {
    int i;
    if (g_thread >= 0) {
        g_run = 0;
        sceKernelWaitThreadEnd(g_thread, NULL, NULL);
        sceKernelDeleteThread(g_thread);
        g_thread = -1;
    }
    if (g_port >= 0) { sceAudioOutReleasePort(g_port); g_port = -1; }
    for (i = 0; i < SFX_COUNT; i++) { free(g_sfx[i].data); g_sfx[i].data = NULL; }
}
