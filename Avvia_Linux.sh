#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ "$(uname -s)" != Linux ]]; then
  echo "This launcher is for Linux. Use Avvia_Python.command on macOS." >&2
  exit 1
fi
PYTHON="${PYTHON_BIN:-python3}"
"$PYTHON" -c 'import sys, tkinter; assert sys.version_info >= (3,10), "Python 3.10+ required"'
exec "$PYTHON" FPGA_Analyzer_Step5_Integrato.py "$@"
