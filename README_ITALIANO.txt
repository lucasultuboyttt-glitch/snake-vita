SNAKE REMASTERED - PORT NATIVO PS VITA
======================================

Questo archivio contiene il progetto nativo PS Vita e la configurazione CMake per generare il VPK.
Non e' un VPK gia' compilato: per ottenere il file installabile serve VitaSDK e il suo compilatore ARM.

CONTROLLI
- D-PAD: muovi il serpente
- X: scegli Classic / riprendi / riprova
- O: scegli Boss Fight / torna al menu
- START: pausa (dal gioco) o esci (dal menu)

COMPILAZIONE
1) Installa VitaSDK seguendo la guida ufficiale: https://vitasdk.org/
2) Installa la libreria vita2d con il gestore pacchetti: vdpm install libvita2d
3) Apri una shell con VITASDK e PATH configurati.
4) Dalla cartella SnakeVita esegui:
   cmake -S . -B build -DCMAKE_TOOLCHAIN_FILE="$VITASDK/share/vita.toolchain.cmake"
   cmake --build build
5) Il VPK verra' generato nella cartella build.

INSTALLAZIONE SU VITA
Copia il VPK generato in ux0:data tramite VitaShell (USB o FTP), poi selezionalo e premi X per installarlo.

NOTA
Questo e' un port autonomo ricostruito: non e' una conversione binaria dei vecchi file Windows.
Le meccaniche e il bilanciamento sono una ricostruzione basata sulle informazioni disponibili in chat.
