# FPGA Analyzer — Integrated Steps 1–5

An open-source, read-only Verilog/RTL inventory and educational FPGA synthesis and LUT analysis laboratory. Written in Python with Tkinter, with a native macOS Apple Silicon build script. The application interface and detailed manual are in Italian.

[Italian instructions](README.it.md) · [Italian PDF manual](docs/Guida_utente_IT.pdf) · [English PDF manual](docs/User_guide_EN.pdf)

## Features

| Step | Purpose |
| --- | --- |
| 1 | Inventory and compare RTL files, count textual constructs, calculate SHA-256 hashes, find duplicate files, export TXT/CSV/JSON. |
| 2 | Test the limits of lexical analysis using 14 small educational cases and optionally inspect public reference HDL. |
| 3 | Run Yosys synthesis on public references and local controls, producing gate and LUT4 netlists and statistics. |
| 4 | Analyze LUT truth tables, algebraic normal form, Walsh spectra, nonlinearity and balance using Step 3 output. |
| 5 | Run a benchmark of 15 reference/control circuits at four LUT widths (3–6), for 60 synthesis cases. Compare experimental features and evaluate false positives and negatives. |

Step 1 accepts your own Verilog files in read-only mode. Steps 2–5 are laboratory benchmarks using educational or public reference designs, not a validated classifier for arbitrary user netlists. The original source includes filename-based group labels; these are hints, not verified attribution or license information.

## Requirements

- Python 3.10+ with Tkinter. For native macOS builds use an ARM64 Python installation on Apple Silicon.
- Git and internet access for the complete public-reference Step 3 benchmark (optional downloads also exist in Step 2).
- Yosys for Steps 3 and 5, installed separately; on macOS with Homebrew: `brew install yosys`.
- PyInstaller, installed into an isolated environment by the build script, only needed to build the app.

## Run from source

Open Terminal in the extracted project directory:

```sh
python3 -m tkinter
python3 FPGA_Analyzer_Step5_Integrato.py --selftest
python3 FPGA_Analyzer_Step5_Integrato.py
```

## Build on Apple Silicon

```sh
bash Compila_APP_ARM64.command
open "dist/FPGA Analyzer Integrato.app"
```

The script checks ARM64 and Python/Tk availability, creates a local virtual environment, installs PyInstaller and runs self-tests before and after the build. The application has a local ad-hoc signature, not Apple notarization. No precompiled macOS application is distributed in this source package.

## Linux (x86-64 / ARM64)

The same Python source runs on Linux; no separate native executable is required. On Debian/Ubuntu, install the distribution packages:

```sh
sudo apt update
sudo apt install python3 python3-tk git yosys xdg-utils
bash Avvia_Linux.sh --selftest
bash Avvia_Linux.sh
```

Other distributions: install Python 3.10+, Tkinter, Git, Yosys and xdg-utils using the appropriate package manager. A graphical desktop is required for the Tk interface. For a terminal-only self-test use `python3 FPGA_Analyzer_Step5_Integrato.py --selftest`. The current interface is in Italian; some missing-Yosys messages still mention Homebrew. On Linux use the distribution package manager instead. Linux self-tests and a virtual-display GUI smoke test passed; full Yosys benchmarking on Linux has not been rerun.

## Workflow

For your own RTL, use the RTL inventory tab: add files or a directory, analyze, and export the report. For the laboratory, run Step 2 if desired, then run full Step 3. Select the timestamped Step 3 directory containing `benchmark_step3.json` and `work/` when running Steps 4 and 5. The controls-only Step 3 run is not sufficient for the full later benchmarks. Results default to `~/Documents/FPGA_Analyzer_Integrato` and can be redirected in the GUI.

## Limitations and privacy

The inventory is lexical, not a complete HDL parser or circuit reconstruction tool. A name or LUT metric cannot establish the presence of a cryptographic algorithm. The historical Step 5 benchmark had 14 false positives out of 16 holdout control evaluations. Generic Yosys LUTs are not physical Cyclone V ALMs. The app does not extract keys, process license files, modify RTL, or program FPGA hardware. No user RTL, license files, hardware identifiers or private analysis reports are included here. Local reports may include file paths; review them before sharing. Public-source downloads are initiated by the benchmark options.

## Project files and license

The single Python source contains all five analysis engines and educational HDL fixtures. `Compila_APP_ARM64.command` builds the macOS app; `Avvia_Python.command` launches the source. `app.icns` is the icon. See `LEGGIMI.txt` and `docs/` for the detailed Italian documentation.

Original project code and included original educational fixtures are released under GPL-3.0-only. See [LICENSE](LICENSE). External reference projects and tools retain their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). They are not bundled in this repository.

Version 1.0 source publication: local self-tests passed; native Apple Silicon build and full benchmark rerun must be verified on the target Mac.
