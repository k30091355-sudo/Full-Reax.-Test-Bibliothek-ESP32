#!/bin/sh
# lcdlib auf den ESP32 kopieren (Linux/macOS)
#   sh tools/install.sh                  automatischer Port
#   sh tools/install.sh /dev/ttyUSB0     fester Port
#   sh tools/install.sh /dev/ttyUSB0 mpy kompiliert (spart RAM)
set -e
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
CONN=""
[ -n "$1" ] && CONN="connect $1"

echo "[1/3] mpremote installieren/aktualisieren ..."
$PY -m pip install --quiet --upgrade mpremote

SRC=lcdlib
if [ "$2" = "mpy" ]; then
    echo "[2/3] Bibliothek kompilieren (.mpy) ..."
    $PY -m pip install --quiet --upgrade mpy-cross
    $PY tools/build_mpy.py
    SRC=build/lcdlib
else
    echo "[2/3] Kompilieren übersprungen (Option 'mpy' für .mpy)"
fi

echo "[3/3] Kopiere $SRC auf den ESP32 ..."
$PY -m mpremote $CONN cp -r $SRC :
$PY -m mpremote $CONN exec "import lcdlib; print('lcdlib', lcdlib.__version__, 'installiert')"
echo "Fertig! Test:  $PY -m mpremote $CONN run examples/einfach/01_hallo_welt.py"
