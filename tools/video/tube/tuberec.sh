#!/bin/bash
# No gabinete: grava o tubo (fliperos-stream record, com o som) enquanto o
# vkey.py anda pelas telas. Abre a TELA do Setup como o painel web (Abrir no
# gabinete: setup, colour, geometry...), a 30 quadros por segundo.
#
#   SENHA=fliperos bash tuberec.sh SEGUNDOS SAIDA.mp4 TELA ROTEIRO.txt
#
# O vkey.py e o ROTEIRO precisam estar em /tmp. Os roteiros dos episodios
# ficam ao lado (epNN-*.txt). Depois, no Docker, o .mp4 vai a 320x240
# (setpts, fps=30, scale neighbor) e a .shots/video/clips (README.md).
# A grade da Geometry nao se grava assim: ela le as teclas do terminal e
# reabre a cada tecla (geometry_grid.py a simula).
set -u
secs=$1 out=$2 screen=$3 script=$4
j=/tmp/tuberec.cookies
H=(-H 'Content-Type: application/json' -H 'X-FliperOS: 1')
curl -s -c $j "${H[@]}" -d "{\"user\":\"$USER\",\"password\":\"$SENHA\"}" http://127.0.0.1:8081/api/login; echo
curl -s -b $j "${H[@]}" -d "{\"screen\":\"$screen\"}" http://127.0.0.1:8081/api/setup/open; echo
sleep "${WAIT_OPEN:-4}"
echo "$SENHA" | sudo -S -p '' sh -c "/opt/fliperos/bin/fliperos-stream record $secs $out 30 > /run/tuberec.log 2>&1 & sleep 0.5; python3 /tmp/vkey.py < $script; wait"
echo "$SENHA" | sudo -S -p "" head -3 /run/tuberec.log
ls -la "$out"
