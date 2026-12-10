#!/usr/bin/env bash
# Update 138: o scrape automatico (fliperos-scrape.service, gui/feharvest.py)
# ganhou a busca dos dados dos jogos de console pelo Skyscraper e volta a
# buscar o arcade cuja resposta falhou. O cabinet-update.sh nao reinicia esse
# servico: sem isto, o laco velho seguia rodando ate o proximo boot. So se ele
# estiver ligado (try-restart).
set -uo pipefail
systemctl try-restart fliperos-scrape.service 2> /dev/null || true
