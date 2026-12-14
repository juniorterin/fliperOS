#!/usr/bin/env bash
# Update 168: o AmigaVision deixou de ser um frontend (config/fliperos-sessions.conf
# nao tem mais a linha dele). Quem o tinha como o frontend do boot cairia no menu do
# Setup ("Unknown launcher"): volta ao frontend do FliperOS. O AmigaVision ja instalado
# vira o jogo AmigaVision da lista do Copperline/Amiberry instalado (as entradas, como
# a pessoa, e o marcador do menu da area de trabalho).
set -uo pipefail
session=/etc/fliperos/session
if [[ -f $session && $(tr -d '[:space:]' < "$session") == amigavision ]]; then
  printf 'fliperos\n' > "$session"
fi
/opt/fliperos/bin/fliperos-amigavision entries > /dev/null 2>&1 || true
