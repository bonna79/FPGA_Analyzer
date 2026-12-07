# FPGA Analyzer — Step 1–5 integrati

Programma Python con interfaccia grafica in italiano per inventariare e confrontare file RTL in sola lettura e studiare, con benchmark didattici, le caratteristiche delle porte logiche e delle LUT.

**[Manuale illustrato per principianti (PDF, 11 pagine)](docs/Guida_utente_IT.pdf)** · [English README](README.md) · [Manuale in inglese (PDF)](docs/User_guide_EN.pdf)

## A cosa serve

- Step 1: caricamento multiplo di file/cartelle RTL, inventario lessicale, confronto, hash SHA-256, duplicati ed esportazioni TXT/CSV/JSON.
- Step 2: 14 casi didattici che mostrano i limiti del riconoscimento basato sui nomi.
- Step 3: sintesi Yosys di sorgenti pubblici e controlli locali, statistiche e netlist generiche.
- Step 4: analisi matematica delle LUT (ANF, Walsh, bilanciamento, non linearità).
- Step 5: 15 circuiti di riferimento e controllo, quattro larghezze LUT (3–6), 60 sintesi previste; confronto statistico sperimentale.

Lo Step 1 analizza i propri file; gli Step 2–5 utilizzano campioni didattici o pubblici. Non sono un riconoscitore validato di algoritmi sconosciuti.

## Avvio e compilazione sul Mac Apple Silicon

Occorre Python 3.10+ ARM64 con Tkinter. Aprire Terminale nella cartella del progetto:

```bash
python3 -m tkinter
python3 FPGA_Analyzer_Step5_Integrato.py --selftest
python3 FPGA_Analyzer_Step5_Integrato.py
```

Per gli Step 3 e 5 installare Yosys separatamente, ad esempio con Homebrew:

```bash
brew install yosys
```

Per creare l'app:

```bash
bash Compila_APP_ARM64.command
open "dist/FPGA Analyzer Integrato.app"
```

Lo script usa PyInstaller in un ambiente virtuale e verifica architettura e autotest. La firma locale non equivale alla notarizzazione Apple. La compilazione effettiva ARM64 va verificata sul Mac.

## Linux (x86-64 / ARM64)

Lo stesso sorgente Python funziona su Linux senza compilazione. Su Debian/Ubuntu:

```sh
sudo apt update
sudo apt install python3 python3-tk git yosys xdg-utils
bash Avvia_Linux.sh --selftest
bash Avvia_Linux.sh
```

Per le altre distribuzioni installare Python 3.10+, Tkinter, Git, Yosys e xdg-utils tramite il gestore pacchetti appropriato. La GUI richiede un ambiente grafico. Gli autotest da terminale e l'avvio GUI con display virtuale sono stati verificati su Linux; le 60 sintesi non sono state rieseguite su Linux. Alcuni messaggi originali indicano Homebrew: su Linux usare il gestore pacchetti della distribuzione.

## Utilizzo

Nella sezione RTL aggiungere file o cartelle, avviare l'analisi ed esportare il rapporto. Nella sezione benchmark eseguire lo Step 3 completo (Git e Internet necessari per scaricare i riferimenti pubblici); scegliere poi la cartella della singola esecuzione contenente `benchmark_step3.json` e `work/` per gli Step 4 e 5. La modalità con soli controlli locali non basta per il percorso completo. I risultati vengono salvati di norma in `~/Documents/FPGA_Analyzer_Integrato`.

## Limiti

I nomi dei file e dei segnali sono indizi testuali, non prove di attribuzione, licenza o algoritmo. Le LUT Yosys non equivalgono alle ALM fisiche Cyclone V. I benchmark statistici possono produrre falsi positivi: nello storico Step 5, 14 su 16 valutazioni di controlli holdout. Il programma non modifica i file RTL, non estrae chiavi, non analizza file di licenza e non programma FPGA. I report possono contenere percorsi locali: verificarli prima di condividerli.

## Licenze e crediti

Codice originale e fixture didattici originali: GPL-3.0-only, vedere [LICENSE](LICENSE). I riferimenti pubblici vengono scaricati al momento dei benchmark e mantengono le proprie licenze: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Non sono inclusi file RTL privati, chiavi, identificativi hardware, report privati o eseguibili.

Per ulteriori istruzioni consultare `LEGGIMI.txt` e il manuale PDF.
