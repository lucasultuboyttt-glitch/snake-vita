#include <stdio.h>
#include <stdarg.h>
#include <psp2/io/stat.h>
#include "config.h"
#include "log.h"

static FILE *g_log = NULL;

void log_init(void) {
    sceIoMkdir(GAME_DATA_DIR, 0777);
    g_log = fopen(GAME_DATA_DIR "/log.txt", "w");
    log_write("%s - avvio", GAME_TITLE);
}

void log_write(const char *fmt, ...) {
    va_list ap;
    if (!g_log) return;
    va_start(ap, fmt);
    vfprintf(g_log, fmt, ap);
    va_end(ap);
    fputc('\n', g_log);
    fflush(g_log);
}

void log_close(void) {
    if (g_log) { fclose(g_log); g_log = NULL; }
}
