# shellcheck shell=bash
# Setup > System > Time zone e Keyboard layout (e o passo Region do primeiro
# boot): o fuso do relogio e o teclado do console e do desktop. A imagem sai
# com o de Sao Paulo e o ABNT2 (fliperos-mkiso.sh).

ZONEINFO=${ZONEINFO:-/usr/share/zoneinfo}
LOCALTIME=${LOCALTIME:-/etc/localtime}
KEYBOARD_CONF=${KEYBOARD_CONF:-/etc/default/keyboard}

# ── O fuso ───────────────────────────────────────────────────────

# region_zones [PAIS] imprime os fusos (America/Sao_Paulo), um por linha: os do
# pais (BR), na ordem da tabela, ou todos, em ordem alfabetica.
region_zones() {
  [[ -r $ZONEINFO/zone.tab ]] || return 1
  if [[ -n ${1:-} ]]; then
    awk -F'\t' -v c="$1" '!/^#/ && $1 == c { print $3 }' "$ZONEINFO/zone.tab"
  else
    { awk -F'\t' '!/^#/ { print $3 }' "$ZONEINFO/zone.tab"; echo UTC; } | sort -u
  fi
}

region_timezone() {
  local zone
  zone=$(readlink "$LOCALTIME" 2> /dev/null) || zone=""
  [[ $zone == *zoneinfo/* ]] && zone=${zone#*zoneinfo/} || zone=UTC
  printf '%s\n' "$zone"
}

# region_zone_label FUSO: "Sao Paulo (America)".
region_zone_label() {
  local city=${1##*/} area=${1%%/*}
  city=${city//_/ }
  [[ $1 == */* ]] && printf '%s (%s)\n' "$city" "$area" || printf '%s\n' "$city"
}

# region_timezone_set FUSO. Status 2: um fuso que nao e da tabela.
region_timezone_set() {
  grep -qxF -- "$1" <<< "$(region_zones)" || return 2
  if ! run_logged timedatectl set-timezone "$1"; then
    ln -sfn "$ZONEINFO/$1" "$LOCALTIME" || return 1
  fi
  log_info "fuso: $1"
}

# region_country imprime o pais da internet desta maquina (BR), ou nada. Vem do
# 1.1.1.1, um dos enderecos que o net_reaches ja usa: so uma sugestao.
region_country() {
  local code
  net_online || return 1
  code=$(curl -fsS -m 5 "${REGION_TRACE_URL:-https://1.1.1.1/cdn-cgi/trace}" 2> /dev/null | sed -n 's/^loc=//p')
  [[ $code =~ ^[A-Z]{2}$ ]] && printf '%s\n' "$code"
}

# ── O teclado ────────────────────────────────────────────────────

# region_keyboards imprime "valor|nome"; o valor e LAYOUT ou LAYOUT:VARIANTE.
region_keyboards() {
  printf '%s\n' \
    "br:abnt2|Portuguese, Brazil (ABNT2)" \
    "us|English, US" \
    "us:intl|English, US international" \
    "gb|English, UK" \
    "es|Spanish, Spain" \
    "latam|Spanish, Latin America" \
    "pt|Portuguese, Portugal" \
    "fr|French" \
    "de|German" \
    "it|Italian" \
    "jp|Japanese"
}

region_keyboard() {
  local layout variant
  layout=$(sed -n 's/^XKBLAYOUT="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' "$KEYBOARD_CONF" 2> /dev/null | tail -n 1)
  variant=$(sed -n 's/^XKBVARIANT="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' "$KEYBOARD_CONF" 2> /dev/null | tail -n 1)
  printf '%s%s\n' "${layout:-us}" "${variant:+:$variant}"
}

region_keyboard_label() {
  local label
  label=$(region_keyboards | awk -F'|' -v k="$1" '$1 == k { print $2 }')
  printf '%s\n' "${label:-$1}"
}

# region_keyboard_set VALOR grava o teclado (console e desktop) e o poe no
# console agora. Status 2: um que nao e da lista.
region_keyboard_set() {
  local layout=${1%%:*} variant=""
  grep -qxF -- "$1" <<< "$(region_keyboards | cut -d'|' -f1)" || return 2
  [[ $1 == *:* ]] && variant=${1#*:}
  printf 'XKBMODEL="%s"\nXKBLAYOUT="%s"\nXKBVARIANT="%s"\nXKBOPTIONS=""\nBACKSPACE="guess"\n' \
    "$([[ $layout == jp ]] && echo jp106 || echo pc105)" "$layout" "$variant" > "$KEYBOARD_CONF" || return 1
  log_info "teclado: $1"
  have setupcon && run_logged setupcon --keyboard-only --force
  return 0
}
