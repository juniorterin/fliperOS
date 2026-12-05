#!/bin/bash
# No gabinete: grava o tubo (fliperos-stream record, com o som) enquanto o
# vkey.py anda pelo frontend que ja esta na tela (o tuberec.sh abre uma tela
# do Setup; este nao abre nada).
#
#   SENHA=fliperos bash ferec.sh SEGUNDOS SAIDA.mp4 ROTEIRO.txt
#
# O vkey.py e o ROTEIRO precisam estar em /tmp.
set -u
secs=$1 out=$2 script=$3
echo "$SENHA" | sudo -S -p '' sh -c "/opt/fliperos/bin/fliperos-stream record $secs $out 30 > /run/tuberec.log 2>&1 & sleep 0.5; python3 /tmp/vkey.py < $script; wait"
echo "$SENHA" | sudo -S -p "" head -3 /run/tuberec.log
ls -la "$out"
