# shellcheck shell=bash
# O assistente do primeiro boot (screens/first-boot.sh): os passos, o estado e
# a fila de downloads. O estado fica no proprio /etc/fliperos/firstboot, no
# formato do fliperos.conf: o arquivo vazio que a instalacao cria e "ainda nao
# comecou", e ele so some no fim. Uma maquina desligada no meio continua no
# mesmo passo.
#
#   started=1           a pessoa passou das boas-vindas
#   rerun=1             aberto pelo Setup > System > Setup wizard
#   step.ID=done|skipped
#   queue=emulator:xemu extra:zedmd   o que baixar no fim
#   ready=1             as perguntas acabaram: faltam os downloads e o resumo
#   failed=...          o que nao instalou (os mesmos nomes da fila)
#   reboot=1            algo so vale depois de reiniciar

WIZARD_FILE=${WIZARD_FILE:-$FLIPEROS_ETC/firstboot}

# ID|Nome na lista (ate 10 letras)|Icone (gui/theme.py)|A explicacao do cartao
WIZARD_STEPS=(
  "network|Internet|network|Updates, downloads and online play need it."
  "controls|Controls|joysticks|Map at least player 1: all the emulators use it. This step can't be skipped."
  "region|Region|region|The clock of this cabinet and the keyboard you type on."
  "picture|Picture|video|The monitor, how it is mounted, and the picture centred on the tube."
  "sound|Sound|audio|The sound card, the volume, and one or two speakers."
  "name|Name|cabinetname|What the other cabinets on your network see in party and link play."
  "password|Password|password|For SSH, the network share and the web panel."
  "disk|Game disk|disk|Games on another disk, a Batocera disk or a network folder."
  "emulators|Emulators|emulators|More emulators. What you mark is downloaded at the end."
  "extras|Extras|extras|Wine, Steam, LED marquees and more. Downloaded at the end."
  "frontend|Frontend|frontend|The look of the game list that opens at power on."
  "cheevos|Trophies|achievements|RetroAchievements: a free account that unlocks trophies in the games."
  "marquee|Marquee|marquee|How a game shows on the LED marquee."
  "latency|Latency|latency|Low latency answers faster, and needs a modern CPU."
  "services|Services|services|What runs in the background: SSH, network share, web panel."
  "cloud|Cloud|cloud|High scores, saves and settings kept in your own cloud."
)

wizard_get() { conf_get "$1" "$WIZARD_FILE" 2> /dev/null; }
wizard_set() { conf_set "$1" "$2" "$WIZARD_FILE"; }

# wizard_field ID CAMPO (2 nome, 3 icone, 4 explicacao).
wizard_field() {
  printf '%s\n' "${WIZARD_STEPS[@]}" | awk -F'|' -v k="$1" -v f="$2" '$1 == k { print $f; exit }'
}

# wizard_applies ID: o passo serve a esta maquina agora? Um que ja foi
# respondido fica na lista (a internet, depois de conectada).
wizard_applies() {
  [[ -n $(wizard_get "step.$1") ]] && return 0
  case $1 in
    network) ! net_online && [[ -n $(net_wifi_devices) ]] ;;
    cheevos | cloud) net_online ;;
    marquee)
      [[ " $(wizard_get queue) " =~ \ extra:(zedmd|pixelcade)\  ]] || extras_installed zedmd || extras_installed pixelcade
      ;;
    *) return 0 ;;
  esac
}

# wizard_steps imprime os IDs dos passos desta maquina, na ordem.
wizard_steps() {
  local entry
  for entry in "${WIZARD_STEPS[@]}"; do
    wizard_applies "${entry%%|*}" && printf '%s\n' "${entry%%|*}"
  done
  return 0
}

# wizard_next imprime o primeiro passo sem resposta; status 1: acabaram.
wizard_next() {
  local id
  while IFS= read -r id; do
    [[ -n $(wizard_get "step.$id") ]] && continue
    printf '%s\n' "$id"
    return 0
  done < <(wizard_steps)
  return 1
}

# wizard_before ID: o passo antes deste na lista; status 1 no primeiro.
wizard_before() {
  local id last=""
  while IFS= read -r id; do
    [[ $id == "$1" ]] && break
    last=$id
  done < <(wizard_steps)
  [[ -n $last ]] && printf '%s\n' "$last"
}

# wizard_controls_ready: o player 1 tem um controle mapeado ou o encoder de
# teclado (as teclas do MAME)?
wizard_controls_ready() {
  buttons_keyboard_on && return 0
  [[ -r $BUTTONS_MAP ]] && awk '$1 == "1" { found = 1 } END { exit !found }' "$BUTTONS_MAP"
}

# ── A fila ───────────────────────────────────────────────────────

# wizard_queue_of TIPO: os nomes da fila desse tipo, separados por virgula.
wizard_queue_of() {
  local item out=""
  for item in $(wizard_get queue); do
    [[ $item == "$1:"* ]] && out+="${out:+,}${item#*:}"
  done
  printf '%s\n' "$out"
}

# wizard_queue_set TIPO NOMES troca os desse tipo (NOMES separados por virgula).
wizard_queue_set() {
  local kind=$1 item out=""
  for item in $(wizard_get queue); do
    [[ $item == "$kind:"* ]] || out+="${out:+ }$item"
  done
  for item in ${2//,/ }; do
    out+="${out:+ }$kind:$item"
  done
  wizard_set queue "$out"
}

# wizard_item_label TIPO:NOME: o nome para a tela, sem o parentese da lista.
wizard_item_label() {
  local label
  case $1 in
    emulator:*) label=$(emulators_field "${1#*:}" 4) ;;
    *) label=$(extras_label "${1#*:}") ;;
  esac
  label=${label%% (*}
  printf '%s\n' "${label:-${1#*:}}"
}

# wizard_queue_install TIPO:NOME instala um item, com os eventos da tela de
# progresso.
wizard_queue_install() {
  case $1 in
    emulator:*) emulators_install "${1#*:}" ;;
    extra:*) extras_install "${1#*:}" ;;
    *) return 1 ;;
  esac
}

# wizard_queue_run instala a fila inteira sem perguntar nada: uma falha fica
# anotada em failed= e a fila segue. O que terminou sai da fila na hora: depois
# de um desligamento ela continua no que faltava.
wizard_queue_run() {
  local item i=0 n left failed=""
  local -a items
  read -ra items <<< "$(wizard_get queue)"
  n=${#items[@]}
  for item in "${items[@]}"; do
    i=$((i + 1))
    if ! screen_progress "Downloads $i/$n" "$(wizard_item_label "$item")" \
      < <(wizard_queue_install "$item" < /dev/null); then
      log_info "assistente: $item nao instalou: $PROGRESS_FAIL_MSG"
      failed+="${failed:+ }$item"
    fi
    left="${items[*]:i}"
    wizard_set queue "$left"
    wizard_set failed "$failed"
  done
  [[ -z $failed ]]
}
