#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:$PATH"
if [[ "$(uname -s)" != Darwin || "$(uname -m)" != arm64 ]]; then
  echo 'Serve macOS Apple Silicon in modalità nativa, non Rosetta.'; exit 1
fi
PYTHON="${PYTHON_BIN:-$(command -v python3)}"
"$PYTHON" -c 'import sys, platform, tkinter; assert sys.version_info >= (3, 10); assert platform.machine() == "arm64"; print("Python:", sys.version.split()[0], "Tk:", tkinter.TkVersion)'
"$PYTHON" -m venv .build_env
.build_env/bin/python -m pip install 'pyinstaller>=6,<7'
.build_env/bin/python FPGA_Analyzer_Step5_Integrato.py --selftest
.build_env/bin/python -m PyInstaller --noconfirm --clean --onedir --windowed \
  --target-arch arm64 --name 'FPGA Analyzer Integrato' \
  --osx-bundle-identifier com.bonna79.fpga-analyzer-integrato \
  --icon app.icns FPGA_Analyzer_Step5_Integrato.py
APP="$PWD/dist/FPGA Analyzer Integrato.app"
EXE="$APP/Contents/MacOS/FPGA Analyzer Integrato"
/usr/bin/lipo -archs "$EXE" | grep -qw arm64
/usr/bin/codesign --verify --deep --strict "$APP"
"$EXE" --selftest
printf '\nAPP generata: %s\n' "$APP"
command -v yosys >/dev/null || echo 'Per Step 3 e 5 installare Yosys: brew install yosys'
/usr/bin/open "$PWD/dist"
