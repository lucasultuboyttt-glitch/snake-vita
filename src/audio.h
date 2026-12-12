#ifndef AUDIO_H
#define AUDIO_H
/* Effetti sonori. Se i file .wav mancano o non sono validi NON succede nulla (nessun crash):
   audio_play() diventa semplicemente silenzioso e l'errore va in log.txt.
   File attesi in assets/: sfx_navigate.wav, sfx_confirm.wav, sfx_thunder.wav (PCM 16 bit, mono o stereo, 48000 Hz). */
typedef enum { SFX_NAVIGATE = 0, SFX_CONFIRM, SFX_THUNDER, SFX_COUNT } SfxId;

void audio_init(void);
void audio_play(SfxId id);
void audio_shutdown(void);
#endif
