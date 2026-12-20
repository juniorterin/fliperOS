# shellcheck shell=bash
# O assistente do primeiro boot do disco instalado (e do Setup > System > Setup
# wizard): a maquina inteira configurada em passos, cada um com as telas que o
# Setup ja tem. A lista dos passos fica do lado, e o cartao do passo mostra o
# que vale agora (ui_wizard). So os controles sao obrigatorios. Nada baixa nem
# reinicia no meio: os emuladores e os extras entram numa fila, instalada no
# fim, e o reinicio e um so, no resumo. O estado e a fila: lib/wizard.sh.

screen_first_boot() {
  local id
  if [[ ! -s $WIZARD_FILE ]]; then
    speak "Welcome to FliperOS."
    # Nada a escolher para o que abre ao ligar: o frontend do FliperOS.
    launcher_installed fliperos && launcher_set fliperos
  fi
  WIZARD_UPDATE_CHECKED=0
  if [[ $(wizard_get ready) != 1 ]]; then
    if [[ $(wizard_get started) != 1 ]]; then
      screen_first_boot_welcome || return 0
    fi
    # A rede subindo no boot: sem esperar, o passo da internet aparecia a toa.
    first_boot_net_wait
    # Em frente e sempre o primeiro passo sem resposta: a lista muda no
    # caminho (a internet que chegou, o marquee que entrou na fila).
    id=$(wizard_next) || id=""
    while [[ -n $id ]]; do
      [[ $id == network || $(wizard_get rerun) == 1 ]] || screen_first_boot_update
      if first_boot_step "$id"; then
        id=$(wizard_next) || id=""
      elif ! id=$(wizard_before "$id"); then
        screen_first_boot_welcome || return 0
        id=$(wizard_next) || id=""
      fi
    done
    wizard_set ready 1
  fi
  first_boot_downloads
  screen_first_boot_summary
}

# screen_first_boot_again: Setup > System > Setup wizard, do comeco.
screen_first_boot_again() {
  printf 'rerun=1\n' > "$WIZARD_FILE" || return 0
  screen_first_boot
}

# first_boot_panel TITULO ICONE ID POSICAO TEXTO EXPLICACAO "valor|rotulo"...:
# a tela do assistente com a lista dos passos ao lado. Imprime o botao.
first_boot_panel() {
  local title=$1 icon=$2 current=$3 place=$4 text=$5 about=$6 id
  local -a steps=()
  shift 6
  while IFS= read -r id; do
    steps+=("$id|$(wizard_field "$id" 2)|$(wizard_field "$id" 3)|$(wizard_get "step.$id")")
  done < <(wizard_steps)
  WIZARD_LIST=("${steps[@]}")
  ui_wizard "$title" "$icon" "$current" "$place" "$text" "$about" "$@"
}

# screen_first_boot_welcome: status 1 quando a pessoa desiste (so no assistente
# aberto pelo Setup; no primeiro boot ele segue ate os controles).
screen_first_boot_welcome() {
  local choice entry id
  local -a other=("controls|Only controls")
  [[ $(wizard_get rerun) == 1 ]] && other=("leave|Leave")
  while true; do
    choice=$(first_boot_panel "Welcome" setup "" "" \
      "Let's set up this cabinet, one step at a time." \
      "You can skip what you don't want now. All of it is in the Setup too." \
      "start|Start" "${other[@]}") || choice=esc
    case $choice in
      start) ;;
      leave) ;;
      controls)
        for entry in "${WIZARD_STEPS[@]}"; do
          id=${entry%%|*}
          [[ $id == controls ]] || wizard_set "step.$id" skipped
        done
        ;;
      *) [[ $(wizard_get rerun) == 1 ]] || continue ;;
    esac
    break
  done
  if [[ $choice == leave || $choice == esc ]]; then
    rm -f "$WIZARD_FILE"
    return 1
  fi
  wizard_set started 1
}

# first_boot_step ID: o cartao do passo. Status 0: em frente (feito,
# mantido ou pulado); 1: voltar.
first_boot_step() {
  local id=$1 choice n=0 total=0 other state pass touched=0
  local -a buttons
  while true; do
    n=0 total=0
    while IFS= read -r other; do
      total=$((total + 1))
      [[ $other == "$id" ]] && n=$total
    done < <(wizard_steps)
    state=$(wizard_get "step.$id")
    # Depois de configurar: Next na frente. Antes: Set up, e passar adiante
    # com o que ja vale (Keep) ou sem nada (Skip).
    pass=$(first_boot_pass "$id")
    if [[ $pass == none ]]; then
      buttons=("set|Set up")
    elif ((touched)) || [[ $state == done ]]; then
      buttons=("next|Next" "set|Change")
    elif [[ $pass == keep ]]; then
      buttons=("set|Set up" "next|Keep")
    else
      buttons=("set|Set up" "skip|Skip")
    fi
    buttons+=("back|Back")
    choice=$(first_boot_panel "$(wizard_field "$id" 2)" "$(wizard_field "$id" 3)" "$id" "$n of $total" \
      "$("first_boot_info_$id")" "$(wizard_field "$id" 4)" "${buttons[@]}") || choice=back
    case $choice in
      set)
        "first_boot_do_$id"
        touched=1
        # Sem nada configurado ainda (a senha de fabrica), o passo segue como estava.
        [[ $(first_boot_pass "$id") == skip ]] && touched=0
        ;;
      next)
        wizard_set "step.$id" done
        return 0
        ;;
      skip)
        wizard_set "step.$id" skipped
        return 0
        ;;
      *) return 1 ;;
    esac
  done
}

# first_boot_pass ID: como se passa deste passo agora: "keep" (ja ha um
# valor que serve), "skip" (nada configurado) ou "none" (obrigatorio).
first_boot_pass() {
  local ok=1
  case $1 in
    controls) wizard_controls_ready && echo keep || echo none; return 0 ;;
    network) net_online || ok=0 ;;
    password) password_is_default && ok=0 ;;
    disk) storage_list | grep -qE '\|(all|some)$' || ok=0 ;;
    emulators) [[ -n $(wizard_queue_of emulator) ]] || ok=0 ;;
    extras) [[ -n $(wizard_queue_of extra) ]] || ok=0 ;;
    cheevos) cheevos_logged_in || ok=0 ;;
    cloud) [[ -n $(cloud_status remote) ]] || ok=0 ;;
  esac
  ((ok)) && echo keep || echo skip
}

# ── O que vale agora em cada passo (ate 3 linhas no cartao) ──────

first_boot_info_network() { net_online && echo "Connected: $(net_ips)" || echo "Not connected"; }

first_boot_info_controls() {
  wizard_controls_ready || { echo "Player 1: not mapped"; return 0; }
  echo "Player 1: ready"
  buttons_players_line | sed -E 's/^Players now: (.*) mapped \(controllers connected: (.*)\)$/Playing now: \1\nControllers: \2/'
}

first_boot_info_region() {
  printf '%s\nTime: %s\n%s\n' "$(region_zone_label "$(region_timezone)")" "$(date +%R)" \
    "$(region_keyboard_label "$(region_keyboard)")"
}

first_boot_info_picture() {
  printf '%s\nMounted: %s\n' "$(video_monitor_label)" \
    "$(orientation_short "$(conf_get orientation 2> /dev/null || echo horizontal)")"
  [[ $(conf_get monitor 2> /dev/null) == lcd ]] ||
    echo "Geometry: $(conf_get geometry > /dev/null 2>&1 && echo adjusted || echo default)"
}

first_boot_info_sound() {
  local current label
  current=$(audio_current)
  label=$(audio_devices | awk -F'|' -v c="$current" '$1 == c { print $2; exit }')
  printf '%s\nVolume: %s%%\nOutput: %s\n' "${label:-No sound card}" "$(audio_volume)" "$(audio_output_mode)"
}

first_boot_info_name() { echo "Name: $(cabinet_name_py current)"; }

first_boot_info_password() {
  if password_is_default; then
    printf 'Still "%s", which everyone knows.\n' "$PASSWORD_DEFAULT"
  else
    echo "You have set your own."
  fi
}

first_boot_info_disk() {
  local mount label fs total free usable state n=0
  while IFS='|' read -r mount label fs total free usable state; do
    [[ -n $mount ]] || continue
    n=$((n + 1))
    [[ $state == all || $state == some ]] && { echo "In use: $label ($(human_size "$free") free)"; return 0; }
  done < <(storage_list)
  echo "Games: main disk"
  echo "Other disks: $n"
}

# first_boot_picked TIPO: o que foi marcado, pelo nome.
first_boot_picked() {
  local item names=""
  for item in $(wizard_get queue); do
    [[ $item == "$1:"* ]] && names+="${names:+, }$(wizard_item_label "$item")"
  done
  echo "To install: ${names:-nothing}"
}

first_boot_info_emulators() { first_boot_picked emulator; }
first_boot_info_extras() { first_boot_picked extra; }

first_boot_info_frontend() {
  echo "Opens: $(launcher_label "$(launcher_current)")"
  [[ $(ui_engine_current) == web ]] && echo "Theme: $(themes_active_name)" || echo "Look: Classic"
}

first_boot_info_cheevos() { echo "Account: $(cheevos_label)"; }

first_boot_info_marquee() {
  printf 'Title: %s\n3D intro: %s\nHigh scores: %s\n' "$(screen_marquee_theme_label "$(marquee_get theme)")" \
    "$(marquee_get intro)" "$(marquee_get hiscores)"
}

first_boot_info_latency() {
  echo "Mode: $(latency_label "$(latency_mode)")"
  hw_low_latency_ok && echo "This CPU can do low." || echo "Standard is best here."
}

first_boot_info_services() {
  local key label state n=0 off=0
  while IFS='|' read -r key label state _; do
    n=$((n + 1))
    [[ $state == off ]] && off=$((off + 1))
  done < <(services_rows)
  printf 'On: %s\nOff: %s\n' $((n - off)) "$off"
}

first_boot_info_cloud() {
  local remote
  remote=$(cloud_status remote)
  echo "Account: $([[ -n $remote ]] && cloud_kind_label "$remote" || echo none)"
}

# ── O Set up de cada passo ───────────────────────────────────────

first_boot_do_network() { screen_wifi 0 quiet; }

# Os controles: o mapa, o Bluetooth (com adaptador) e o encoder de teclado, que
# tambem serve a quem so tem um teclado.
first_boot_do_controls() {
  local choice last=""
  local -a bt
  while true; do
    bt=()
    bluetooth_present && bt=("bluetooth|Bluetooth|Pair a wireless controller first, then map it.")
    choice=$(ui_menu_hints "Controls" "" "$last" \
      "map|Map controllers|Give each player a controller and press its buttons." \
      "${bt[@]}" \
      "kbenc|Keyboard encoder: $(buttons_keyboard_on && echo on || echo off)|An arcade encoder or a keyboard with the MAME keys, for players 1 and 2." \
      "return|Return|Back to the wizard.") || return 0
    last=$choice
    case $choice in
      map) screen_controllers_map ;;
      bluetooth) screen_bluetooth ;;
      kbenc) screen_keyboard_encoder ;;
      *) return 0 ;;
    esac
  done
}

first_boot_do_region() {
  local choice last=""
  while true; do
    choice=$(ui_menu_hints "Region" "" "$last" \
      "timezone|Time zone|Now: $(region_zone_label "$(region_timezone)"). The clock of this cabinet." \
      "keyboard|Keyboard layout|Now: $(region_keyboard_label "$(region_keyboard)"). For passwords, names and the desktop." \
      "return|Return|Back to the wizard.") || return 0
    last=$choice
    case $choice in
      timezone) screen_timezone ;;
      keyboard) screen_keyboard_layout ;;
      *) return 0 ;;
    esac
  done
}

# O video: o que muda vai para o boot aqui, sem perguntar pelo reinicio (o do
# resumo). O video de antes fica guardado, como no Video Setup.
first_boot_do_picture() {
  local choice last="" before
  local -a geometry
  VIDEO_CHANGED=0
  before=$(video_snapshot)
  while true; do
    geometry=()
    [[ $(conf_get monitor 2> /dev/null) == lcd ]] ||
      geometry=("geometry|Geometry|Center and size the picture on the tube, with a test grid.")
    choice=$(ui_menu_hints "Picture" "" "$last" \
      "monitor|Monitor Type|Now: $(video_monitor_label)." \
      "orientation|Monitor Orientation|Horizontal, or vertical for a rotated monitor." \
      "${geometry[@]}" \
      "return|Return|Back to the wizard.") || choice="return"
    last=$choice
    case $choice in
      monitor) screen_monitor_type ;;
      orientation) screen_orientation ;;
      geometry) screen_geometry ;;
      *) break ;;
    esac
  done
  ((VIDEO_CHANGED)) || return 0
  video_snapshot_keep "$before"
  ui_info "Picture" "Saving the boot settings..."
  xorg_generate
  boot_apply || ui_msg "Picture" "Could not update the boot settings (see the log)."
  VIDEO_CHANGED=0
  wizard_set reboot 1
}

first_boot_do_sound() { screen_audio; }
first_boot_do_name() { screen_cabinet_name; }
first_boot_do_password() { screen_password; }
first_boot_do_disk() { screen_external_storage; }

# Os emuladores que nao vem na imagem: marcar so poe na fila.
first_boot_do_emulators() {
  local title="Emulators" name inst kind desc why picked keep="" item
  local -a entries=()
  while IFS='|' read -r name inst kind desc; do
    ((inst)) || [[ $kind == image ]] || entries+=("$name|$desc")
  done < <(emulators_list)
  if ((${#entries[@]} == 0)); then
    ui_msg "$title" "Every emulator is already installed."
    return 0
  fi
  picked=$(ui_checklist "$title" "Mark what to install at the end." "$(wizard_queue_of emulator)" "${entries[@]}") || return 0
  for item in ${picked//,/ }; do
    # O que esta placa nao roda: avisa, como no Emulators & Games.
    if [[ $item =~ ^(pcsx2|pcsx2x6|dolphin|duckstation)$ ]] && why=$(gpu_needs 3.3 "or Vulkan"); then
      gpu_unsupported_ok "$title" "$(wizard_item_label "emulator:$item")" "$why" || continue
    fi
    keep+="${keep:+,}$item"
  done
  wizard_queue_set emulator "$keep"
}

first_boot_do_extras() {
  local title="Extras" name inst desc picked item note before
  local -a entries=()
  while IFS='|' read -r name inst desc; do
    # A tela ao vivo entra sozinha na fila (first_boot_downloads).
    ((inst)) || [[ $name == stream ]] || entries+=("$name|$desc")
  done < <(extras_list)
  if ((${#entries[@]} == 0)); then
    ui_msg "$title" "Every extra is already installed."
    return 0
  fi
  before=,$(wizard_queue_of extra),
  picked=$(ui_checklist "$title" "Mark what to install at the end." "${before:1:-1}" "${entries[@]}") || return 0
  # O Wine Staging toma o lugar do Wine: os dois marcados, fica ele.
  [[ ,$picked, == *,wine-staging,* ]] && picked=$(tr ',' '\n' <<< "$picked" | grep -vxF wine | paste -sd,)
  for item in ${picked//,/ }; do
    [[ $before == *",$item,"* ]] && continue
    note=$(extras_note "$item")
    [[ -n $note ]] && ui_msg "$title" "$note"
  done
  wizard_queue_set extra "$picked"
}

# O frontend do FliperOS: o motor e, nas telas em HTML, o tema. Os outros
# frontends baixam na hora e ficam no Setup > Frontend.
first_boot_do_frontend() {
  if [[ ! -e $THEME_ENGINE ]]; then
    ui_msg "Frontend" "The FliperOS frontend opens when the computer turns on." "" "Others: Setup > Frontend."
    return 0
  fi
  screen_frontend_engine || return 0
  [[ $(ui_engine_current) == web ]] && screen_frontend_themes flow
  launcher_set fliperos
}

first_boot_do_cheevos() { screen_cheevos; }
first_boot_do_marquee() { screen_marquee; }

first_boot_do_latency() {
  local mode missing
  mode=$(ui_radio "Latency" "How fast the games answer to the controls." "$(latency_mode)" \
    "standard|Standard (any hardware)" "low|Low latency (modern CPUs)") || return 0
  [[ $mode == "$(latency_mode)" ]] && return 0
  if [[ $mode == low ]] && ! hw_low_latency_ok; then
    missing=$(hw_low_latency_missing)
    ui_yesno "Low latency" "This computer is below the recommendation: $missing. Games may stutter. Enable low latency mode anyway?" no ||
      return 0
  fi
  ui_info "Latency" "Applying $(latency_label "$mode") mode..."
  if latency_apply "$mode" && { ! is_installed || boot_apply; }; then
    wizard_set reboot 1
  else
    ui_msg "Latency" "Could not apply every setting." "" "Details in $FLIPEROS_LOG."
  fi
}

first_boot_do_services() { screen_services; }
first_boot_do_cloud() { screen_cloud; }

# ── Os updates, os downloads e o resumo ──────────────────────────

# screen_first_boot_update: os updates publicados depois da ISO, logo que ha
# internet e antes do resto do assistente, para os controles e o resto ja
# abrirem na versao nova. Num disco recem-instalado nada foi mudado a mao:
# aplica sem perguntar. Com o Setup novo em disco, ele se reabre com os
# mesmos argumentos e o assistente continua no mesmo passo (lib/wizard.sh);
# FLIPEROS_FIRSTBOOT_UPDATED impede uma segunda volta. Um update que pede
# reinicio reinicia, e o primeiro boot continua no proximo boot.
WIZARD_UPDATE_CHECKED=0
WIZARD_NET_WAITED=0
screen_first_boot_update() {
  local title="Welcome to FliperOS" list result reboot n
  ((${FLIPEROS_FIRSTBOOT_UPDATED:-0} || WIZARD_UPDATE_CHECKED)) && return 0
  # O cabo ou o Wi-Fi que veio da instalacao ainda subindo.
  first_boot_net_wait
  net_online || return 0
  WIZARD_UPDATE_CHECKED=1
  ui_info "$title" "Checking for updates..."
  list=$(patch_pending) || return 0
  [[ -n $list ]] || return 0
  log_info "primeiro boot: updates pendentes: $(cut -f1 <<< "$list" | paste -sd' ')"
  result=$(mktemp)
  if ! run_with_progress "Updating FliperOS" "" patch_apply "$result"; then
    rm -f "$result"
    ui_msg "$title" "$(ui_bad "The FliperOS update did not finish.")" \
      "It is offered again at the next boot. Log: /var/log/fliperos-update.log."
    return 0
  fi
  reboot=$(awk -F'\t' '$1 == "applied" && $3 == "yes" { print "yes"; exit }' "$result")
  n=$(awk -F'\t' '$1 == "applied" { n = $2 } END { print n }' "$result")
  rm -f "$result"
  log_info "primeiro boot: update ${n:-?} aplicado (reboot=${reboot:-no})"
  if [[ $reboot == yes ]]; then
    ui_info "$title" "FliperOS is up to date (update $n)." "Restarting to finish; the setup continues afterwards."
    sleep 3
    screen_power_now reboot
  fi
  ui_info "$title" "FliperOS is up to date (update $n)." "The setup continues with the new version..."
  sleep 2
  restore_terminal
  export FLIPEROS_FIRSTBOOT_UPDATED=1
  exec "$SETUP_DIR/fliperos-setup" "${SETUP_ARGS[@]}"
}

first_boot_net_wait() {
  local i
  ((WIZARD_NET_WAITED)) && return 0
  WIZARD_NET_WAITED=1
  net_online && return 0
  net_connecting || return 0
  ui_info "Welcome to FliperOS" "Waiting for the network to connect..."
  for ((i = 0; i < 15; i++)); do
    sleep 1
    net_online && return 0
  done
  return 0
}

# first_boot_downloads: a fila inteira, sem perguntas. A tela ao vivo do
# painel web (o go2rtc; o resto vem na imagem) vai junto. Sem internet, oferece
# o Wi-Fi so quando a pessoa marcou algo; o que nao baixou fica em failed=.
first_boot_downloads() {
  local queue ok=1
  queue=$(wizard_get queue)
  if ! extras_installed stream && [[ " $queue $(wizard_get failed) " != *" extra:stream "* ]]; then
    queue+="${queue:+ }extra:stream"
    wizard_set queue "$queue"
  fi
  [[ -n $queue ]] || return 0
  if [[ $queue == extra:stream ]]; then
    net_online && net_reaches || ok=0
  else
    screen_need_internet "Downloads" || ok=0
  fi
  if ((!ok)); then
    wizard_set failed "$queue"
    wizard_set queue ""
    return 0
  fi
  wizard_queue_run
}

# screen_first_boot_summary: o que ficou feito e pulado (a lista ao lado), o que
# nao instalou, e o fim: reiniciar, quando algo pede, ou abrir o frontend.
screen_first_boot_summary() {
  local choice text skipped failed names item reboot
  local -a buttons
  while true; do
    reboot=$(wizard_get reboot)
    failed=$(wizard_get failed)
    skipped=$(grep -c '^step\..*=skipped$' "$WIZARD_FILE" 2> /dev/null)
    names=""
    for item in $failed; do names+="${names:+, }$(wizard_item_label "$item")"; done
    text="Web panel: http://fliperos.local"
    ((skipped)) && text+=$'\n'"Skipped: $skipped"
    [[ -n $names ]] && text+=$'\n'"Not installed: $names"
    buttons=("finish|$([[ $reboot == 1 ]] && echo Restart || echo Finish)")
    [[ -n $failed ]] && buttons+=("retry|Try again")
    choice=$(first_boot_panel "Ready" ok "" "" "$text" \
      "$([[ $reboot == 1 ]] && echo "Restart to use the new settings. ")What you skipped is in the Setup." "${buttons[@]}") ||
      continue
    [[ $choice == finish ]] && break
    wizard_set queue "$failed"
    wizard_set failed ""
    first_boot_downloads
  done
  rm -f "$WIZARD_FILE"
  log_info "primeiro boot concluido: $(launcher_current) (pulados: ${skipped:-0}; nao instalados: ${failed:-nenhum})"
  [[ $reboot == 1 ]] && screen_reboot_now
  return 0
}
