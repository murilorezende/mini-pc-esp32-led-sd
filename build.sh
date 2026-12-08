#!/bin/sh
# Compila os modulos para .mpy e, se uma porta for informada, envia ao ESP32.
#   ./build.sh                       so compila (saida em build/)
#   ./build.sh /dev/cu.usbserial-0001  compila, envia e reinicia a placa
# Requer: pip install mpy-cross mpremote  (mpy-cross da mesma versao do firmware)
set -e
cd "$(dirname "$0")"
rm -rf build
mkdir -p build
cd src
for f in *.py; do
    m=${f%.py}
    if [ "$m" = main ]; then
        cp "$f" ../build/main.py
    else
        # -march=xtensawin e necessario para as funcoes @micropython.viper
        mpy-cross -march=xtensawin -o "../build/$m.mpy" "$f"
    fi
done
cd ..
echo "Compilado em build/:"
ls build

if [ -n "$1" ]; then
    for f in build/*; do
        mpremote connect "$1" cp "$f" ":$(basename "$f")"
    done
    mpremote connect "$1" reset
    echo "Enviado para $1."
fi
