#!/bin/bash
# No gabinete: grava o tubo (fliperos-stream record, com o som) enquanto
# controles virtuais (vpad.py) apertam os botoes do painel no frontend que ja
# esta na tela: o botao 5 (filtros) nao tem tecla no teclado. Solta os Xbox 360
# de verdade do driver enquanto grava (pads.sh) e sempre os religa no fim.
#
#   SENHA=fliperos bash padrec.sh SEGUNDOS SAIDA.mp4 ROTEIRO.txt
#
# vpad.py, pads.sh e o ROTEIRO em /tmp. O roteiro tem uma linha por passo:
#   tap P CONTROLE SEGUNDOS    (como no vpad.py: tap 1 b5 0.1)
#   sleep SEGUNDOS
#   mark TEXTO                 imprime "mark SEGUNDOS TEXTO" (desde o comeco)
set -u
secs=$1 out=$2 script=$3
root() { echo "$SENHA" | sudo -S -p '' "$@"; }
trap 'root bash /tmp/pads.sh bind' EXIT
root bash /tmp/pads.sh unbind
root sh -c "/opt/fliperos/bin/fliperos-stream record $secs $out 30 > /run/tuberec.log 2>&1" &
rec=$!
sleep 0.5
start=$(date +%s.%N)
{
  sleep 2.0                 # os controles novos chegam ao SDL
  echo wake
  while read -r w a b c; do
    case $w in
      sleep) sleep "$a" ;;
      mark) awk -v n="$(date +%s.%N)" -v s="$start" -v m="$a" 'BEGIN { printf "mark %.2f %s\n", n - s + 0.5, m }' >&2 ;;
      tap|down|up) echo "$w $a $b ${c:-}" ;;
    esac
  done < "$script"
  echo quit
} | python3 -u /tmp/vpad.py > /dev/null
wait $rec
root head -3 /run/tuberec.log
ls -la "$out"
