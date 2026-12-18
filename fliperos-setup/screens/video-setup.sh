# shellcheck shell=bash
# Video Setup: tipo de monitor, orientacao, resolucao e geometria, como o
# worker_video_menu do gasetup. Na midia so grava no fliperos.conf (o
# instalador leva para o disco); no sistema instalado aplica no boot.

VIDEO_CHANGED=0

# screen_pick_monitor [PADRAO] [required] [custom] imprime o preset
# escolhido; com "custom", tambem a entrada do monitor custom, logo depois
# do Generic 15.7 kHz.
screen_pick_monitor() {
  local def=${1:-} required=${2:-} custom=${3:-} entries=() entry text
  for entry in "${MONITOR_PRESETS[@]}"; do
    entries+=("$entry")
    [[ $custom == custom && ${entry%%|*} == generic_15 ]] && entries+=("custom|Custom - your own crt_range")
  done
  text="Select the monitor connected to this output."
  [[ $required == required ]] && text+=" This is needed to set the correct video mode."
  ui_menu "Monitor Type" "$text" "$def" "${entries[@]}"
}

screen_monitor_type() {
  local monitor current def
  current=$(conf_get monitor 2> /dev/null) || current=$(video_suggested_monitor)
  def=$current
  video_custom_active && def=custom
  monitor=$(screen_pick_monitor "$def" "" custom) || return 0
  if [[ $monitor == custom ]]; then
    screen_custom_monitor
    return 0
  fi
  if video_custom_active; then
    ui_yesno "Monitor Type" "Use the $(monitor_label "$monitor") preset and discard your custom crt_range?" no ||
      return 0
    # O mesmo preset de base: so volta a ele (o Reset Geometry).
    if [[ $monitor == "$current" ]]; then
      geometry_reset
      VIDEO_CHANGED=1
      return 0
    fi
  fi
  [[ $monitor == "$current" ]] && ! video_boot_mode_missing && return 0
  video_reconfigure_monitor "$monitor" || {
    ui_msg "Monitor Type" "Could not configure $(monitor_label "$monitor")."
    return 0
  }
  VIDEO_CHANGED=1
}

# screen_custom_monitor: o monitor custom do Switchres, um crt_range0 no
# lugar das faixas do preset de agora (que segue dando o modo de boot). O
# crt_range sai do Geometry (o grid parte do monitor em uso) ou e digitado,
# como os publicados para cada modelo de monitor.
screen_custom_monitor() {
  local base how
  base=$(conf_get monitor 2> /dev/null) || base=""
  if [[ -z $base ]]; then
    ui_msg "Custom monitor" "Choose the monitor model (or the closest one) first." "" \
      "The custom crt_range is built on top of it: the boot resolution still comes from that preset."
    return 0
  fi
  if [[ $base == lcd ]]; then
    ui_msg "Custom monitor" "A crt_range is for CRT monitors; the LCD preset uses the monitor's own EDID."
    return 0
  fi
  how=$(ui_menu "Custom monitor" "Your own crt_range0 (the monitor's timings) on top of $(monitor_label "$base"). The boot resolution still comes from that preset." grid \
    "grid|Make it with the test grid (Geometry)" \
    "type|Type a crt_range") || return 0
  case $how in
    grid) screen_geometry ;;
    type) screen_crt_range_input "$base" ;;
  esac
}

# screen_crt_range_input BASE: um crt_range digitado, da mesma faixa (15, 25
# ou 31 kHz) do preset de base, senao o modo de boot nao casaria com ele.
screen_crt_range_input() {
  local base=$1 range rfreq bfreq
  range=$(conf_get geometry 2> /dev/null) || range=$(video_preset_range "$base") || range=""
  range=$(ui_input "Custom monitor" "crt_range0: 16 values separated by commas, as in switchres.ini (HfreqMin-HfreqMax,VfreqMin-VfreqMax, 6 porch/sync values, 2 polarities, 4 line limits)" "$range") ||
    return 0
  range=${range//[[:space:]]/}
  [[ -n $range ]] || return 0
  if ! crt_range_valid "$range"; then
    ui_msg "Custom monitor" "That is not a crt_range; nothing was changed." "" \
      "Example: 15625-16200,49.5-65,2.0,4.7,8.0,0.064,0.192,1.024,0,0,192,288,448,576"
    return 0
  fi
  rfreq=$(crt_range_frequency "$range") || rfreq=""
  bfreq=$(monitor_frequency "$base") || bfreq=""
  if [[ -z $rfreq || $rfreq != "$bfreq" ]]; then
    ui_msg "Custom monitor" "This crt_range is for ${rfreq:-an unknown} frequency, but $(monitor_label "$base") boots at ${bfreq:-?}." "" \
      "Choose a preset of the same frequency first, then Custom."
    return 0
  fi
  geometry_apply "$range"
  VIDEO_CHANGED=1
  ui_msg "Custom monitor" "Saved: the monitor is now $(video_monitor_label)." "" "$range"
}

screen_orientation() {
  local o current
  current=$(conf_get orientation 2> /dev/null) || current=horizontal
  o=$(ui_menu "Monitor Orientation" "How is the monitor mounted in the cabinet?" "$current" \
    "horizontal|Horizontal" \
    "vertical-cw|Vertical clockwise (rotated right)" \
    "vertical-ccw|Vertical counter-clockwise (rotated left)") || return 0
  [[ $o == "$current" ]] && return 0
  orientation_apply "$o"
  ui_orientation "$o"
  # O boot em pe tambem: o splash girado e o console em 640x480i (o
  # initramfs e refeito: uns segundos).
  run_with_progress "Monitor Orientation" "Preparing the boot" orientation_boot "$o"
  # Os filtros de ROMs seguem o monitor: so os jogos desta orientacao.
  downloader_filter_orientation
  ui_msg "Monitor Orientation" "$(orientation_label "$o") saved." "" \
    "The ROM filters (Cleaner and Downloader) now take only the $(romclean_screen_orientation) games."
  VIDEO_CHANGED=1
}

screen_resolution() {
  local conn monitor choices=() choice current w h r text
  conn=$(conf_get connector 2> /dev/null) || {
    ui_msg "Resolution" "No video output was selected by the output test." "" \
      "The resolution comes from the entry chosen in the boot menu."
    return 0
  }
  monitor=$(conf_get monitor 2> /dev/null) || monitor=generic_15
  mapfile -t choices < <(video_resolution_choices)
  current=$(conf_get boot_resolution 2> /dev/null) || current=""
  if ((${#choices[@]} == 0)); then
    # Um monitor sem tabela propria (LCD, VESA): os modos sao os que a saida
    # lista, do EDID dele.
    mapfile -t choices < <(video_connector_modes)
    if ((${#choices[@]} == 0)); then
      ui_msg "Resolution" "The $(monitor_label "$monitor") monitor doesn't need a special boot resolution." "" \
        "The monitor's own EDID defines the video mode."
      return 0
    fi
    choice=$(UI_STYLE=list ui_menu "Resolution" \
      "Boot resolution for $conn ($(monitor_label "$monitor")). These are the modes the monitor reports." \
      "$current" "${choices[@]}") || return 0
  else
    text="Boot resolution for $conn ($(monitor_label "$monitor"))."
    drm_output_low_dotclock "$(conf_get card 2> /dev/null)" "$conn" 2> /dev/null ||
      text+=" This video card or output can't generate low dotclocks: only super resolutions are listed."
    # Na interface grafica, a lista vertical: os modos se leem e se comparam
    # melhor um embaixo do outro do que no carrossel.
    choice=$(UI_STYLE=list ui_menu "Resolution" "$text" "$current" "${choices[@]}" \
      "custom|Custom resolution (generates an EDID)") || return 0
  fi
  if [[ $choice == custom ]]; then
    screen_custom_resolution
    return 0
  fi
  [[ $choice == "$current" ]] && return 0
  video_set_resolution "$choice"
  xorg_generate
  VIDEO_CHANGED=1
}

# screen_low_dotclock_retest repete o grid de dotclock baixo da NVIDIA ou do
# conversor de uma DisplayPort (o teste de saidas o faz uma vez) e, se o
# resultado mudou, refaz o modo de boot, o Switchres, o MAME e o RetroArch
# com ele.
screen_low_dotclock_retest() {
  local title="Low resolution test" card conn monitor before=0 after=0 what="card"
  card=$(video_conf_card) || return 0
  conn=$(conf_get connector 2> /dev/null) || return 0
  monitor=$(conf_get monitor 2> /dev/null) || monitor=generic_15
  [[ $conn == DP-* ]] && what="converter"
  if ((SETUP_REMOTE == 1)) || [[ -n ${DISPLAY:-} ]]; then
    ui_msg "$title" "The grid opens on the cabinet screen, from the FliperOS menu (not over SSH or inside the desktop)."
    return 0
  fi
  if ! drm_output_low_dotclock_testable "$card" "$conn" || [[ $(monitor_frequency "$monitor" 2> /dev/null) != 15k ]]; then
    ui_msg "$title" "The test needs a 15 kHz monitor on an analog output (VGA, DVI-I) of an NVIDIA card, or on a DisplayPort output." "" \
      "This output ($conn, $(monitor_label "$monitor")) keeps the super resolutions."
    return 0
  fi
  drm_output_low_dotclock "$card" "$conn" && before=1:$(video_low_dotclock_min "$card" "$conn")
  screen_low_dotclock_test "$card" "$monitor" "$conn" && after=1:$(video_low_dotclock_min "$card" "$conn")
  if [[ $after == 1:0 ]]; then
    ui_msg "$title" "$(ui_yes "Native low resolutions will be used on this $what.")"
  elif [[ $after == 1:* ]]; then
    ui_msg "$title" "$(ui_yes "Native low resolutions will be used from ${after#1:} MHz.")" "" \
      "Narrower games are shown at double width, with the same picture on a CRT."
  else
    ui_msg "$title" "Super resolutions will be used on this $what."
  fi
  [[ $before == "$after" ]] && return 0
  if ! video_low_dotclock_apply; then
    ui_msg "$title" "Could not save the new video settings (see the log)."
    return 0
  fi
  xorg_generate
  VIDEO_CHANGED=1
}

# screen_custom_resolution e o worker_custom_video_mode do gasetup: testa o
# modo no grid do Switchres antes de gerar o EDID, para ninguem ficar com
# tela preta no proximo boot.
screen_custom_resolution() {
  local w h r out tmp
  w=$(ui_input "Custom resolution" "Width in pixels (e.g. 648)" "$(conf_get custom_width 2> /dev/null)") || return 0
  h=$(ui_input "Custom resolution" "Height in lines (e.g. 480)" "$(conf_get custom_height 2> /dev/null)") || return 0
  r=$(ui_input "Custom resolution" "Refresh rate in Hz (e.g. 60)" "$(conf_get custom_refresh 2> /dev/null)") || return 0
  if [[ ! $w =~ ^[0-9]+$ || ! $h =~ ^[0-9]+$ || ! $r =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
    ui_msg "Custom resolution" "Width, height and refresh rate must be numbers."
    return 0
  fi
  have switchres || { ui_msg "Custom resolution" "Switchres is not installed."; return 0; }
  ui_msg "Custom resolution" "The new mode will now be tested with a grid." "" \
    "Press ESC if you can't see the grid, ENTER or Q to leave it."
  ui_clear
  GRID_TEXT="Testing ${w}x${h} ${r} Hz" ui_text switchres "$w" "$h" "$r" -s -l grid >> "$FLIPEROS_LOG" 2>&1
  ui_flush_input
  ui_yesno "Custom resolution" "Did you see the grid correctly?" no || return 0
  tmp=$(mktemp -d /tmp/fliperos-edid.XXXXXX)
  if ! (cd "$tmp" && switchres "$w" "$h" "$r" --edid --monitor "$(conf_get monitor 2> /dev/null || echo generic_15)" >> "$FLIPEROS_LOG" 2>&1); then
    rm -rf "$tmp"
    ui_msg "Custom resolution" "Switchres could not generate the EDID (see the log)."
    return 0
  fi
  out=$(find "$tmp" -name '*.bin' | head -1)
  if [[ -z $out ]]; then
    rm -rf "$tmp"
    ui_msg "Custom resolution" "Switchres did not produce an EDID file."
    return 0
  fi
  install -D -m 644 "$out" "$EDID_DIR/custom_resolution.bin"
  rm -rf "$tmp"
  conf_set custom_width "$w"
  conf_set custom_height "$h"
  conf_set custom_refresh "$r"
  video_set_custom_edid custom_resolution.bin
  xorg_generate
  VIDEO_CHANGED=1
}

# screen_geometry roda o mesmo "geometry 648 480 60" do gasetup (o
# geometry.py do Switchres, que desenha o grid e devolve o crt_range).
screen_geometry() {
  local out range w h r
  have geometry || { ui_msg "Geometry" "The geometry tool (Switchres) is not installed."; return 0; }
  read -r w h r <<< "$(geometry_grid_mode)"
  ui_msg "Geometry" "A test grid will be shown at ${w}x${h} (${r} Hz) to adjust the picture." "" \
    "Arrows: move the picture   Page Up/Down: width" \
    "ENTER: save   ESC: cancel   DEL: reset   CTRL + key: bigger steps" "" \
    "The picture only moves down while there are blank lines below it." \
    "If it stops, use the monitor's V-POS (vertical position) adjustment."
  ui_clear
  out=$(ui_text geometry "$w" "$h" "$r" 2>&1)
  printf '%s\n' "$out" >> "$FLIPEROS_LOG"
  ui_flush_input
  range=$(geometry_parse "$out")
  if [[ -z $range ]]; then
    if geometry_aborted "$out"; then
      ui_msg "Geometry" "The adjustment was cancelled; nothing was changed."
    else
      ui_msg "Geometry" "The geometry tool stopped with an error; nothing was changed." "" \
        "$(grep . <<< "$out" | tail -1)" "" "Details in $FLIPEROS_LOG."
    fi
    return 0
  fi
  geometry_apply "$range"
  # O modo de boot (frontend, desktop) segue o crt_range: o boot e refeito.
  VIDEO_CHANGED=1
  ui_msg "Geometry" "Saved: the monitor is now $(video_monitor_label)." "" "$range"
}

# screen_geometry_reset volta a geometria ao padrao do monitor escolhido.
screen_geometry_reset() {
  local monitor
  if ! conf_get geometry > /dev/null 2>&1; then
    ui_msg "Reset Geometry" "No geometry was saved: the monitor's default is already in use."
    return 0
  fi
  monitor=$(monitor_label "$(conf_get monitor 2> /dev/null || echo generic_15)")
  ui_yesno "Reset Geometry" "Discard the saved geometry and go back to the default of the monitor ($monitor)?" no ||
    return 0
  geometry_reset
  VIDEO_CHANGED=1
  ui_msg "Reset Geometry" "Geometry reset: games and RetroArch use the default of the monitor ($monitor)."
}

# screen_multi_monitor: os monitores 2 e 3 nas outras saidas analogicas da
# placa (lib/multimonitor.sh). Os jogos de 2 ou 3 telas do GroovyMAME e os
# de varias placas do Flycast abrem uma tela em cada; os outros programas
# ficam no monitor 1.
screen_multi_monitor() {
  local conn choice last="" extras=() entries summary note="" games
  conn=$(conf_get connector 2> /dev/null) || {
    ui_msg "Multiple Monitors" "No video output was selected by the output test." "" \
      "The other monitors use the same video card as monitor 1: run the output test first."
    return 0
  }
  while true; do
    mapfile -t extras < <(mm_extras)
    games=On
    mm_games_on || games=Off
    summary=$(ui_fields "Monitor 1|$conn (main)" "Monitor 2|${extras[0]:-off}" "Monitor 3|${extras[1]:-off}" \
      "Game screens|$(mm_screens | paste -sd' ' | sed 's/ /, /g')" "Multi-screen games|$games")
    note="Games with 2 or 3 screens open one screen on each monitor (GroovyMAME, Flycast)."
    [[ $games == Off ]] && note="Multi-screen games are off: every game opens on monitor 1."
    mm_pending && note="$(ui_no "The new monitors turn on after a reboot.")"
    entries=("2|Monitor 2: ${extras[0]:-off}")
    if ((${#extras[@]} > 0)); then
      ((MM_MAX > 2)) && entries+=("3|Monitor 3: ${extras[1]:-off}")
      entries+=("games|Multi-Screen Games: $games")
      entries+=("order|Game Screen Order")
      mm_pending || entries+=("identify|Identify Monitors")
    fi
    entries+=("return|Return")
    choice=$(ui_menu "Multiple Monitors" "$summary"$'\n\n'"$note" "$last" "${entries[@]}") || choice=return
    last=$choice
    case $choice in
      2 | 3) screen_mm_output "$choice" ;;
      games) screen_mm_games ;;
      order) screen_mm_order ;;
      identify) screen_mm_identify ;;
      return) break ;;
    esac
  done
}

# screen_screen_switch: Video Setup > Screen Switch (lib/screens.sh). Um tubo
# de 15 kHz e um monitor de 31 kHz no mesmo cabo, um de cada vez: o FliperOS
# ve pelo EDID qual esta la e usa o video dele, sem reiniciar.
screen_screen_switch() {
  local why choice last="" entries=() id active label summary note
  if ! screens_on; then
    if ! why=$(screens_available) || ! why=$(screens_home_ok); then
      ui_msg "Screen Switch" "A 15 kHz tube and a 31 kHz monitor (a PC monitor, an EDTV plasma) on the same cable, one at a time: FliperOS reads which one is there when it starts and uses its video." \
        "" "$why"
      return 0
    fi
    ui_msg "Screen Switch" "FliperOS reads the monitor on the cable (its EDID) and uses that screen's video: this tube, or a 31 kHz monitor at 640x480. Every start begins in this tube's mode." \
      "" "Swap the cable with the cabinet off. With it on, what is open closes, going back to the tube restarts the cabinet, and a VGA switch box swaps faster than the signal can be cut." \
      "" "Never put the tube behind a splitter or a box that answers with another monitor's EDID."
    ui_yesno "Screen Switch" "Turn on the screen switch? It counts after a restart." no || return 0
    ui_info "Screen Switch" "Saving the boot settings..."
    if ! screens_enable; then
      ui_msg "Screen Switch" "Could not update the boot settings (see the log)."
      return 0
    fi
    ui_yesno "Screen Switch" "The screen switch works after a reboot. Reboot now?" no && screen_reboot_now
    return 0
  fi
  while true; do
    active=$(screens_active)
    summary=$(ui_fields "On the cable|$(screens_label "$active")" "Screens seen|$(screens_list | grep -c .)")
    note="A new 31 kHz monitor on the cable gets 640x480. Monitor Type, Resolution and Geometry change the screen that is on the cable."
    entries=()
    while IFS= read -r id; do
      label=$(screens_label "$id")
      [[ $id == "$active" ]] && label="$label - now"
      entries+=("show:$id|$label")
    done < <(screens_list)
    entries+=("off|Turn Off" "return|Return")
    choice=$(ui_menu "Screen Switch" "$summary"$'\n\n'"$note" "$last" "${entries[@]}") || choice=return
    last=$choice
    case $choice in
      off)
        if screens_away; then
          ui_msg "Screen Switch" "Put the 15 kHz tube on the cable to turn it off: every start uses its mode."
          continue
        fi
        ui_yesno "Screen Switch" "Turn off the screen switch? Only this tube's video stays." no || continue
        ui_info "Screen Switch" "Saving the boot settings..."
        screens_disable || ui_msg "Screen Switch" "Could not update the boot settings (see the log)."
        return 0
        ;;
      show:*)
        id=${choice#show:}
        label=$(screens_label "$id")
        if [[ $id == "$SCREEN_HOME" || $id == "$active" ]]; then
          ui_msg "Screen Switch" "$label." "" \
            "While it is on the cable, Monitor Type, Resolution and Geometry change its video."
          continue
        fi
        ui_yesno "Screen Switch" "Forget $label? Next time on the cable it comes back as a new screen, at 640x480." no || continue
        screens_forget "$id"
        ;;
      return) break ;;
    esac
  done
}

# screen_mm_output MONITOR escolhe a saida do monitor 2 ou 3.
screen_mm_output() {
  local slot=$1 extras=() current pick choices=() c gpu
  mapfile -t extras < <(mm_extras)
  current=${extras[slot - 2]:-off}
  for c in $(mm_candidates "$current"); do
    choices+=("$c|$(mm_label "$c")")
  done
  gpu=$(conf_get gpu 2> /dev/null) || gpu="the video card"
  if ((${#choices[@]} == 0)) && [[ $current == off ]]; then
    ui_msg "Monitor $slot" "No other video output is free." "" \
      "Each arcade monitor needs its own output: another one on $gpu, or on a second video card."
    return 0
  fi
  pick=$(ui_radio "Monitor $slot" \
    "Output of monitor $slot. Analog outputs (VGA, DVI-I) of $gpu are the tested way; most cards drive two." \
    "$current" "${choices[@]}" "off|Off") || return 0
  [[ $pick == "$current" ]] && return 0
  if [[ $pick != off ]] && mm_digital "$pick" && ! ui_yesno "Monitor $slot" \
    "$(mm_entry_name "$pick") is digital: a CRT needs an active converter to VGA there, and it gets the super resolution ($(mm_kernel_spec "$pick" | sed 's/e$//')). This is experimental and not tested yet. Use it?"; then
    return 0
  fi
  if [[ $pick != off ]] && mm_other_card "$pick" && ! ui_yesno "Monitor $slot" \
    "$pick is on another video card ($(drm_card_name "${pick%%:*}")). X shows it as an output of $gpu, which draws the picture. This is experimental and not tested yet. Use it?"; then
    return 0
  fi
  if [[ $pick != off ]] && ! ui_yesno "Monitor $slot" \
    "Is an arcade monitor of the same type as monitor 1 ($(monitor_label "$(conf_get monitor 2> /dev/null || echo generic_15)")) connected to $pick? It gets the video mode of monitor 1."; then
    return 0
  fi
  mm_set_extra "$slot" "$pick"
  screen_mm_changed
}

# screen_mm_games liga ou desliga os jogos de varias telas nos extras.
screen_mm_games() {
  local current=on pick
  mm_games_on || current=off
  pick=$(ui_radio "Multi-Screen Games" \
    "Games with 2 or 3 screens: one screen on each monitor, or the whole game on monitor 1." "$current" \
    "on|On: one screen on each monitor" "off|Off: everything on monitor 1") || return 0
  [[ $pick == "$current" ]] && return 0
  mm_set_games "$pick"
  [[ $pick == on ]] && screen_mm_changed
  return 0
}

# screen_mm_order escolhe que monitor mostra cada tela dos jogos.
screen_mm_order() {
  local current pick orders=()
  mapfile -t orders < <(mm_orders)
  ((${#orders[@]} > 0)) || return 0
  current=$(mm_screens | paste -sd,)
  pick=$(ui_radio "Game Screen Order" \
    "Outputs from the first screen of a game to the last: left to right, or top to bottom (Punch-Out!!)." \
    "$current" "${orders[@]}") || return 0
  [[ $pick == "$current" ]] && return 0
  IFS=, read -r -a orders <<< "$pick"
  mm_save "${orders[@]}"
  VIDEO_CHANGED=1
}

# screen_mm_identify apaga um monitor de cada vez, na ordem das telas.
screen_mm_identify() {
  local screens=() i
  mapfile -t screens < <(mm_screens)
  for i in "${!screens[@]}"; do
    ui_info "Identify Monitors" "Game screen $((i + 1)): ${screens[i]}" "" "This monitor turns off for 3 seconds."
    speak "Screen $((i + 1)). Output $(speech_connector "${screens[i]}")."
    mm_blink "${screens[i]}"
    sleep 1
  done
  ui_flush_input
}

# screen_mm_changed: novo monitor ou monitor a menos. Os .ini do GroovyMAME
# sao refeitos para o numero de monitores; a linha do kernel e o Xorg saem
# ao fechar o Video Setup.
screen_mm_changed() {
  VIDEO_CHANGED=1
  if (($(mm_count) > 1)); then
    ui_info "Multiple Monitors" "Preparing the GroovyMAME games with 2 or 3 screens..." "" \
      "The first time this reads the whole game list: about a minute."
    mm_mame_prepare || ui_msg "Multiple Monitors" "Could not prepare the GroovyMAME games (see the log)." "" \
      "GroovyMAME prepares them when it opens the next game."
  fi
}

# screen_video_setup e o menu; ao sair, no sistema instalado, grava a linha
# do kernel e oferece reiniciar.
# screen_mode480: o metodo de cada aplicacao para os jogos entrelacados
# (lib/video.sh, mode480_*), na tabela com uma marca por linha, como a dos
# servicos. Cada mudanca e gravada na hora (UI_GRID_LIVE), sem Enter. A
# coluna "Interlaced filter" tem os niveis (UI_GRID_LEVELS): as setas correm
# 640x240, Light, PowerVR, Medium, Strong e Interlaced pure na mesma linha.
# Enter numa linha com o filtro abre o preview no monitor (UI_GRID_ENTER).
# A tabela volta na mesma linha; Esc sai.
screen_mode480() {
  local title="Interlaced hacks" text result key state level rc
  local -a rows
  text="How each program shows interlaced games. Changes save at once."
  [[ $(conf_get frequency 2> /dev/null) == 15* ]] ||
    text="Not a 15 kHz monitor: these only count on one."
  key=""
  while true; do
    mapfile -t rows < <(mode480_rows)
    rc=0
    result=$(UI_GRID_LIVE=1 UI_GRID_CURSOR=$key UI_GRID_ENTER=filter UI_GRID_LEVELS=$MODE480_LEVELS ui_grid "$title" "$text" \
      "240p|640x240;filter|Interlaced filter;pure|Interlaced pure" "${rows[@]}") || rc=$?
    if ((rc == 3)); then
      key=$result
      level=$(screen_deflicker_preview "$(mode480_field "$key" 2)" "$(mode480_level "$key")") || continue
      [[ $level == off ]] && state=pure level="" || state=filter
    else
      ((rc == 2)) || return 0
      key=${result%%$'\n'*}
      state=$(tr ',' '\n' <<< "${result#*$'\n'}" | sed -n "s/^$key=//p")
      level=""
      [[ $state == filter:* ]] && level=${state#filter:} state=filter
    fi
    mode480_set "$key" "$state" "$level" ||
      ui_msg "$title" "$(ui_bad "Could not save (see /var/log/fliperos-setup.log).")"
  done
}

# screen_colour: a calibracao de cor (lib/video.sh, color_*): na tela com
# os padroes de teste, ou parametro por parametro em numeros (o caminho pelo
# SSH), e o voltar ao padrao.
screen_colour() {
  local title="Colour calibration" caps choice last="" lut ctm range summary
  caps=$(color_caps)
  lut=$(sed -n 's/^lut //p' <<< "$caps")
  ctm=$(sed -n 's/^ctm //p' <<< "$caps")
  range=$(sed -n 's/^range //p' <<< "$caps")
  if [[ ! -x $COLOR_BIN ]]; then
    ui_msg "$title" "The colour calibration is not installed on this system (a FliperOS update builds it)."
    return 0
  fi
  while true; do
    summary="Gamma table: $([[ ${lut:-0} -gt 0 ]] && echo "$lut points" || echo "none")."
    summary+=" Saturation and hue: $([[ $ctm == yes ]] && echo "by the card" || echo "by software (games, menus, desktop; not the text console)")."
    [[ ${range:-none} != none ]] && summary+=" RGB range: $range."
    choice=$(ui_menu_hints "$title" "$summary" "$last" \
      "calibrate|Calibrate on the screen|Test patterns; the arrows change each setting on the tube." \
      "values|Settings in numbers|Each setting by its number (also over SSH)." \
      "reset|Back to the defaults|The picture exactly as the card sends it." \
      "return|Return|Back to Video Setup.") || return 0
    last=$choice
    case $choice in
      calibrate) screen_colour_calibrate "$range" ;;
      values) screen_colour_values "$range" ;;
      reset)
        ui_yesno "$title" "Every colour setting back to the default?" no || continue
        color_reset
        ui_text color_apply "$caps"
        ui_msg "$title" "Back to the defaults."
        ;;
      return) return 0 ;;
    esac
  done
}

# screen_colour_calibrate FAIXA: o calibrador (gui/color-calibrate.py) no
# modo do Video Setup, pelo fliperos-x11-run com a camada da matriz de cor.
screen_colour_calibrate() {
  local range=${1:-none} dir w h r key value rc
  if ((SETUP_REMOTE == 1)) || [[ -n ${DISPLAY:-} ]]; then
    ui_msg "Colour calibration" "The test patterns open on the cabinet screen, from the FliperOS menu (not over SSH or inside the desktop)." \
      "" "Over SSH, use Settings in numbers."
    return 0
  fi
  dir=$(mktemp -d) || return 0
  color_table > "$dir/table"
  {
    while IFS='|' read -r key _; do
      printf 'color_%s=%s\n' "$key" "$(color_get "$key")"
    done < <(color_table)
    [[ -n $(color_range) ]] && printf 'color_range=%s\n' "$(color_range)"
  } > "$dir/color.conf"
  read -r w h r <<< "$(geometry_mode)"
  ui_text env FLIPEROS_COLOR_FILE="$dir/color.conf" \
    "$DEFLICKER_X11_RUN" --mode "${w}x${h}@${r}" python3 "$SETUP_DIR/gui/color-calibrate.py" \
    --table "$dir/table" --conf "$dir/color.conf" --out "$dir/out" --range "$range" --bin "$COLOR_BIN" \
    >> "$FLIPEROS_LOG" 2>&1
  rc=$?
  ui_flush_input
  if ((rc == 0)) && [[ -s $dir/out ]]; then
    color_reset
    while IFS='=' read -r key value; do
      key=${key#color_}
      if [[ $key == range ]]; then
        color_range_set "$value"
      else
        color_set "$key" "$value"
      fi
    done < "$dir/out"
    ui_text color_apply
    ui_msg "Colour calibration" "Saved: it counts everywhere from now on."
  else
    # O X que fechou devolve a tabela de antes; a matriz e a faixa tambem.
    ui_text color_apply
  fi
  rm -rf "$dir"
}

# screen_colour_values FAIXA: cada parametro pelo numero.
screen_colour_values() {
  local range=${1:-none} key label min max help choice value last=""
  local -a entries
  while true; do
    entries=()
    while IFS='|' read -r key label min max _ _ help; do
      entries+=("$key|$label: $(color_pretty "$key" "$(color_get "$key")")|$help ($min to $max)")
    done < <(color_table)
    value=$(color_range)
    [[ $range != none ]] &&
      entries+=("range|RGB range: ${value:-card default}|Full for a PC monitor or CRT, limited for a TV that expects 16-235.")
    entries+=("return|Return|Back.")
    choice=$(ui_menu_hints "Colour settings" "Changes count right away." "$last" "${entries[@]}") || return 0
    last=$choice
    case $choice in
      return) return 0 ;;
      range)
        value=$(ui_radio "RGB range" "Full for a PC monitor or CRT; limited only for a TV that expects 16-235." \
          "$(r=$(color_range); echo "${r:-default}")" "default|Card default" "full|Full (0-255)" \
          "limited|Limited (16-235)") || continue
        [[ $value == default ]] && value=""
        color_range_set "$value"
        ;;
      *)
        value=$(ui_input "$(color_field "$choice" 2)" \
          "$(color_field "$choice" 7) From $(color_field "$choice" 3) to $(color_field "$choice" 4)." \
          "$(color_get "$choice")") || continue
        color_set "$choice" "$value" || { ui_msg "Colour settings" "Not a number: $value"; continue; }
        ;;
    esac
    ui_text color_apply
  done
}

# screen_shader: o filtro da tela de LED/LCD (lib/video.sh, shader_*): um
# preset do RetroArch por cima de tudo, ou Off. Vale na hora, mesmo com um
# jogo aberto (a camada rele o fliperos.conf).
screen_shader() {
  local title="Screen filter" current choice key label help
  local -a items=()
  # O pacote (o librashader e os presets) nao vem na imagem: so quem tem uma
  # tela de LED/LCD o usa. Ele e baixado aqui, na primeira vez.
  if [[ ! -f $SHADER_LIB ]]; then
    ui_yesno "$title" "The screen filter (RetroArch shaders) is downloaded the first time. Download and install it now?" yes ||
      return 0
    run_online "Installing the screen filter" "" emulators_install librashader || return 0
    [[ -f $SHADER_LIB ]] || return 0
  fi
  while IFS='|' read -r key label help; do
    items+=("$key|$label|$help")
  done < <(shader_choices)
  current=$(shader_get)
  choice=$(ui_menu_hints "$title" "A RetroArch shader over everything: games, menus and the frontend. Your own presets go in ~/shaders." \
    "$current" "${items[@]}") || return 0
  [[ $choice == "$current" ]] && return 0
  shader_set "$choice" || ui_msg "$title" "This filter could not be found."
}

# screen_scanlines: as scanlines de um monitor de 31 kHz (lib/video.sh,
# scanline_*): ligar e desligar, ajustar na tela com o preview, ou cada valor
# em numeros (o caminho pelo SSH). Tudo vale na hora, mesmo com um jogo aberto.
screen_scanlines() {
  local title="Scanlines" choice last="" state summary key
  local -a fields
  while true; do
    state=Off
    scanlines_on && state=On
    fields=("Scanlines|$state")
    while IFS='|' read -r key _; do
      fields+=("$(scanline_field "$key" 2)|$(scanline_pretty "$key" "$(scanline_get "$key")")")
    done < <(scanline_table)
    summary=$(ui_fields "${fields[@]}")
    choice=$(ui_menu_hints "$title" "$summary" "$last" \
      "toggle|Turn $([[ $state == On ]] && echo off || echo on)|Dark gaps between the game lines, as on a 15 kHz tube." \
      "adjust|Adjust on the screen|A test picture; the arrows change each setting." \
      "values|Settings in numbers|Each setting by its number (also over SSH)." \
      "reset|Back to the defaults|Darkness, thickness, line height and boost." \
      "return|Return|Back to Video Setup.") || return 0
    last=$choice
    case $choice in
      toggle)
        if [[ $state == On ]]; then scanlines_set_on off; else scanlines_set_on on; fi
        ;;
      adjust) screen_scanlines_adjust ;;
      values) screen_scanline_values ;;
      reset)
        ui_yesno "$title" "Every scanline setting back to the default?" no || continue
        scanline_reset
        ;;
      return) return 0 ;;
    esac
  done
}

# screen_scanlines_adjust: o preview (gui/scanline-preview.py) no modo do
# monitor, pelo fliperos-x11-run com a camada: as setas mudam o arquivo que a
# camada rele, Enter grava (e liga as scanlines), Esc deixa como estava.
screen_scanlines_adjust() {
  local title="Scanlines" dir w h r key value rc
  if ((SETUP_REMOTE == 1)) || [[ -n ${DISPLAY:-} ]]; then
    ui_msg "$title" "The test picture opens on the cabinet screen, from the FliperOS menu (not over SSH or inside the desktop)." \
      "" "Over SSH, use Settings in numbers."
    return 0
  fi
  if [[ ! -f $DEFLICKER_LIB ]]; then
    ui_msg "$title" "The scanlines are not installed on this system (a FliperOS update builds them)."
    return 0
  fi
  dir=$(mktemp -d) || return 0
  scanline_table > "$dir/table"
  while IFS='|' read -r key _; do
    printf 'scanlines_%s=%s\n' "$key" "$(scanline_get "$key")"
  done < <(scanline_table) > "$dir/scanlines.conf"
  read -r w h r <<< "$(geometry_mode)"
  ui_text env FLIPEROS_SCANLINES_FILE="$dir/scanlines.conf" \
    "$DEFLICKER_X11_RUN" --mode "${w}x${h}@${r}" python3 "$SETUP_DIR/gui/scanline-preview.py" \
    --table "$dir/table" --conf "$dir/scanlines.conf" --out "$dir/out" >> "$FLIPEROS_LOG" 2>&1
  rc=$?
  ui_flush_input
  if ((rc == 0)) && [[ -s $dir/out ]]; then
    while IFS='=' read -r key value; do
      scanline_set "${key#scanlines_}" "$value"
    done < "$dir/out"
    scanlines_set_on on
    ui_msg "$title" "Saved: the scanlines are on in every game."
  fi
  rm -rf "$dir"
}

# screen_scanline_values: cada valor pelo numero.
screen_scanline_values() {
  local key label min max help choice value last=""
  local -a entries
  while true; do
    entries=()
    while IFS='|' read -r key label min max _ _ help; do
      entries+=("$key|$label: $(scanline_pretty "$key" "$(scanline_get "$key")")|$help ($min to $max)")
    done < <(scanline_table)
    entries+=("return|Return|Back.")
    choice=$(ui_menu_hints "Scanline settings" "Changes count right away, even in a game that is open." "$last" "${entries[@]}") ||
      return 0
    last=$choice
    [[ $choice == return ]] && return 0
    value=$(ui_input "$(scanline_field "$choice" 2)" \
      "$(scanline_field "$choice" 7) From $(scanline_field "$choice" 3) to $(scanline_field "$choice" 4)." \
      "$(scanline_get "$choice")") || continue
    scanline_set "$choice" "$value" || ui_msg "Scanline settings" "Not a number: $value"
  done
}

# screen_deflicker_preview ROTULO NIVEL abre o preview (gui/flicker-preview.py)
# em 640x480 no monitor, pelo fliperos-x11-run com a camada do filtro: as
# setas trocam o nivel na hora, Enter fica com ele. Imprime o escolhido.
screen_deflicker_preview() {
  local label=$1 level=$2 dir out rc
  if ((SETUP_REMOTE == 1)) || [[ -n ${DISPLAY:-} ]]; then
    ui_msg "Flicker filter" "The preview opens on the cabinet screen, from the FliperOS menu (not over SSH or inside the desktop)."
    return 1
  fi
  if [[ ! -f $DEFLICKER_LIB ]]; then
    ui_msg "Flicker filter" "The filter is not installed on this system (a FliperOS update builds it)."
    return 1
  fi
  dir=$(mktemp -d) || return 1
  out=$dir/chosen
  ui_text env FLIPEROS_DEFLICKER_FILE="$dir/level" FLIPEROS_DEFLICKER_FORCE="$([[ $(conf_get frequency 2> /dev/null) == 15* ]] && echo 0 || echo 1)" \
    "$DEFLICKER_X11_RUN" --mode 640x480@60 python3 "$SETUP_DIR/gui/flicker-preview.py" \
    --level "$level" --out "$out" --title "$label" >> "$FLIPEROS_LOG" 2>&1
  rc=$?
  ui_flush_input
  if ((rc == 0)) && [[ -s $out ]]; then
    cat "$out"
  else
    rc=1
  fi
  rm -rf "$dir"
  return "$rc"
}

# screen_video_retest_request: o teste de saidas precisa da tela livre (sem a
# interface grafica aberta), entao roda no proximo boot, antes do launcher
# (screen_hw_change_check, fliperos-tty1). Pede o teste e oferece reiniciar.
screen_video_retest_request() {
  if ! is_installed || is_live; then
    ui_msg "Test the video outputs" "On the install media the test runs when the media starts."
    return 0
  fi
  conf_set hw_retest 1
  ui_yesno "Test the video outputs" "The test runs at the next start, before the frontend, with the screen free. Reboot now?" yes || {
    ui_msg "Test the video outputs" "It will run the next time the computer starts."
    return 0
  }
  screen_reboot_now
}

screen_video_setup() {
  local choice last="" summary monitors=() mode480_label mode480_why="" scanlines=() scanlines_label shader=() before
  VIDEO_CHANGED=0
  # O video de agora: se o monitor ou a resolucao mudam e o gabinete fica sem
  # imagem, o painel web volta a ele (video_previous_restore).
  before=$(video_snapshot)
  # Os itens que so aparecem em algumas placas (lib/system.sh, os mesmos que
  # o Setup do painel web mostra): Video driver, Low resolutions e Card
  # firmware.
  local driver=() lowdot=() firmware=() hint
  hint=$(setup_driver_hint) && driver=("driver|Video driver|$hint")
  hint=$(setup_lowdot_hint) && lowdot=("lowdot|Low resolutions|$hint")
  hint=$(setup_firmware_hint) && firmware=("firmware|Card firmware|$hint")
  while true; do
    # Ate 5 linhas na interface grafica, ou o carrossel de icones vira lista:
    # a orientacao vai junto da resolucao, e Monitors so com mais de um.
    monitors=()
    (($(mm_count) > 1)) && monitors=("Monitors|$(mm_count)")
    # O filtro de flicker do entrelacado pede OpenGL 3.0 (o log do programa diz "OpenGL
    # 3.0 or newer is needed; filter off"): numa Intel HD de 1a geracao ele
    # fica desligado, e a tela leva a marca de nao suportado.
    mode480_label="Interlaced hacks"
    if mode480_why=$(gpu_needs 3.0); then
      mode480_label=$(gpu_unsupported_label "Interlaced hacks" "$mode480_why")
    fi
    # As scanlines so com um monitor de 31 kHz (no de 15 kHz o tubo ja as tem),
    # e pela mesma camada do filtro: o mesmo OpenGL 3.0.
    scanlines=()
    if scanlines_available; then
      scanlines_label=Scanlines
      [[ -n $mode480_why ]] && scanlines_label=$(gpu_unsupported_label "Scanlines" "$mode480_why")
      scanlines=("scanlines|$scanlines_label|Dark gaps between the game lines, as on a 15 kHz tube.")
    fi
    # O filtro (os shaders do RetroArch) so numa tela de LED/LCD: no tubo nem aparece.
    shader=()
    shader_available && shader=("shader|Screen filter|A RetroArch shader over everything: a tube look on a flat screen.")
    summary=$(ui_fields \
      "Monitor|$(video_monitor_label)" \
      "Resolution|$(mode_pretty "$(conf_get boot_resolution 2> /dev/null || echo "boot menu")"), $(orientation_short "$(conf_get orientation 2> /dev/null || echo horizontal)")" \
      "Geometry|$(conf_get geometry > /dev/null 2>&1 && echo "adjusted" || echo "monitor default")" \
      "${monitors[@]}")
    choice=$(ui_menu_hints "Video Setup" "$summary" "$last" \
      "monitor|Monitor Type|The monitor model or its frequencies (15, 25 or 31 kHz)." \
      "orientation|Monitor Orientation|Horizontal, or vertical for a rotated monitor." \
      "resolution|Resolution|The resolution of the menus and the frontend." \
      "geometry|Geometry|Center and size the picture on the tube, with a test grid." \
      "geometry_reset|Reset Geometry|Undo the geometry: back to the monitor preset." \
      "monitors|Multiple Monitors|A second and a third monitor, for multi-screen games." \
      "screens|Screen Switch|A 15 kHz tube or a 31 kHz monitor on one cable." \
      "mode480|$mode480_label|Per program: 640x240, or interlaced with or without the filter." \
      "colour|Colour calibration|Brightness, contrast, gamma, each gun, colour and hue." \
      "${scanlines[@]}" \
      "${shader[@]}" \
      "retest|Test the video outputs|Run the output test again after a card change." \
      "${driver[@]}" \
      "${lowdot[@]}" \
      "${firmware[@]}" \
      "return|Return|Save and leave. New video settings need a reboot.") || choice="return"
    last=$choice
    case $choice in
      monitor) screen_monitor_type ;;
      orientation) screen_orientation ;;
      resolution) screen_resolution ;;
      geometry) screen_geometry ;;
      geometry_reset) screen_geometry_reset ;;
      monitors) screen_multi_monitor ;;
      screens) screen_screen_switch ;;
      mode480)
        if [[ -z $mode480_why ]] || gpu_unsupported_ok "Interlaced hacks" "Interlaced hacks" "$mode480_why"; then
          screen_mode480
        fi
        ;;
      colour) screen_colour ;;
      scanlines)
        if [[ -z $mode480_why ]] || gpu_unsupported_ok "Scanlines" "Scanlines" "$mode480_why"; then
          screen_scanlines
        fi
        ;;
      shader) screen_shader ;;
      retest) screen_video_retest_request ;;
      driver) screen_video_driver ;;
      lowdot) screen_low_dotclock_retest ;;
      firmware) screen_atom15 ;;
      return) break ;;
    esac
  done
  video_setup_leave "$before"
}

# video_setup_leave ANTES: o fim do Video Setup (tambem o de uma tela dele
# aberta pelo painel web, screen_from_panel): com algo mudado, o video de
# antes guardado, o Xorg e a linha do kernel de novo, e reiniciar.
video_setup_leave() {
  local before=$1
  ((VIDEO_CHANGED)) || return 0
  video_snapshot_keep "$before"
  if is_installed && ! is_live; then
    ui_info "Video Setup" "Saving the boot settings..."
    xorg_generate
    if ! boot_apply; then
      ui_msg "Video Setup" "Could not update the boot settings (see the log)."
      return 1
    fi
    if ui_yesno "Video Setup" "The new video settings are used after a reboot. Reboot now?" no; then
      screen_reboot_now
    fi
  fi
  return 0
}
