# INTEGRAZIONE DELLA CINEMATICA NEL PROGETTO

## Cosa contiene questo pacchetto
- src/cutscene.c, cutscene.h, cutscene_data.h : il motore (grafica, tempi, effetti, sottotitoli, audio)
- assets/cutscene/ : sottotitoli (53 PNG), effetti (nebbia, vignetta, avviso "salta"), musica (5 loop), suoni (5), 8 immagini SEGNAPOSTO, cartella voice/ (vuota, per la voce)
- tools/cutscene/make_cutscene.py e make_audio.py : rigenerano tutto (testi, tempi, musica)
- docs/PROMPT_ILLUSTRAZIONI.md, docs/TESTI_PER_LA_VOCE.txt, docs/anteprima_cutscene.png

## Cosa serve per attivarla (lo faccio io appena ho il progetto)
1. Il file SnakeRemastered_TheBetrayal.zip (progetto con src/ e tools/). Il motore audio della cinematica va allineato con quello gia' presente nel gioco (suoni del menu).
2. In CMakeLists.txt: aggiungere src/cutscene.c ai sorgenti e SceAudio_stub alle librerie.
3. In main: dopo vita2d_init() e sceCtrlSetSamplingMode(), PRIMA del menu: `cutscene_play();`
4. Copiare la cartella assets/cutscene dentro assets/ del progetto.

## Funzionamento
- La cinematica parte all'avvio. START due volte (entro 2,5 secondi) la salta.
- Se esiste assets/cutscene/voice/scenaX.wav (mono, 24000 o 48000 Hz, 16 bit) la voce parte da sola e i sottotitoli si adattano alla sua durata. Senza voce i sottotitoli seguono un tempo di lettura.
- Durata stimata senza voce: circa 5 minuti e mezzo. Con voce dipende dalla registrazione.
- Dopo l'ultima scena compare il titolo (assets/title.png del gioco) e poi si va al menu.
- Se manca un'immagine la scena resta nera ma i sottotitoli e l'audio continuano (non si blocca).

## Cosa NON posso verificare da qui
Non posso provarla su una Vita ne' ascoltare la musica: ho controllato che il codice compili in sintassi, che giri per l'intera durata senza errori (con una Vita simulata) e che il salto funzioni, e ho analizzato livelli e giunzione dei loop musicali. Il giudizio su musica e ritmo e' tuo.
