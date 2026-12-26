# shellcheck shell=bash
# Setup do sistema instalado (worker_setup_menu do gasetup), na ordem de
# quem arruma um gabinete: a imagem, o som, a rede, os jogos (Games), o
# frontend, os controles e o resto do sistema (System). Cada item tem o seu balao de
# informacao (ui_menu_hints).

screen_setup_menu() {
  local choice last=""
  while true; do
    screen_reload_if_updated
    UI_STATUS=$(status_line)
    choice=$(ui_menu_hints "Setup" "" "$last" \
      "video|Video Setup|Monitor, orientation, resolution, geometry, extra monitors." \
      "audio|Audio Setup|Sound card, volume, MAME audio latency and menu sounds." \
      "network|Network Setup|Wi-Fi and the network status. Downloads and updates need it." \
      "games|Games|Emulators, extras, packages, downloads, cleaner and art." \
      "frontend|Frontend|The game list that starts when the computer turns on." \
      "marquee|Marquee|The ZeDMD and Pixelcade: game opening, art and scoreboard." \
      "joysticks|Joysticks|Button mapping, light gun, wheel, LPT and USB controller fixes." \
      "system|System|Low latency, services, updates, debug mode and the boot splash." \
      "cloud|Cloud backup|High scores, saves and settings in your cloud (rclone)." \
      "return|Return|Back to the FliperOS menu.") || return 0
    last=$choice
    case $choice in
      video) screen_video_setup ;;
      audio) screen_audio ;;
      network) screen_network ;;
      games) screen_setup_games ;;
      frontend) screen_frontend ;;
      marquee) screen_marquee ;;
      joysticks) screen_joysticks ;;
      system) screen_setup_system ;;
      cloud) screen_cloud ;;
      return) return 0 ;;
    esac
  done
}

# screen_marquee (Setup > Marquee): tudo do marquee num lugar so (lib/system.sh,
# as mesmas chaves do painel web): o tema do nome do jogo que abre no ZeDMD, com
# a previa (na tela e no painel), a abertura NOW PLAYING em 3D, o que fica no
# jogo, os recordes, o placar versus, o first to e os nomes dos jogadores.
screen_marquee() {
  local title="Marquee" choice last="" value text
  local -a items
  while true; do
    UI_STATUS=$(status_line)
    text="How a game shows on the marquee."
    "$MARQUEE_CMD" panel > /dev/null 2>&1 ||
      text="No ZeDMD or Pixelcade installed yet (Setup > Games > Extras): these settings are kept for when it is."
    items=(
      "theme|Title effect: $(screen_marquee_theme_label "$(marquee_get theme)")|How the name of the game comes in when it opens. Shows a preview."
      "intro|NOW PLAYING 3D intro ($(marquee_get intro))|A coin rolls in and the letters of NOW PLAYING come out of it."
      "show|DMD content: $(case $(marquee_get during) in title) echo "game name" ;; arcadedmd) echo "live score" ;; *) echo "game art" ;; esac)|What stays on the marquee while the game is open: the art, the name or the ArcadeDMD live score."
      "hiscores|High scores ($(marquee_get hiscores))|The three best scores of an arcade game when it opens."
      "images|Images|The game art: size, colours and logo saturation."
      "scoreboard|Scoreboard|The versus scoreboard, first to (FT) and the names of the players."
      "preview|Preview on the marquee|Plays the opening of a game on the ZeDMD as it is set now."
      "return|Return|Back to the Setup.")
    choice=$(ui_menu_hints "$title" "$text" "$last" "${items[@]}") || return 0
    last=$choice
    case $choice in
      theme) screen_marquee_theme ;;
      intro | hiscores)
        [[ $(marquee_get "$choice") == on ]] && value=off || value=on
        settings_set "marquee_$choice" "$value"
        ;;
      show)
        value=$(ui_radio "$title" "What stays on the marquee while the game is open." "$(marquee_get during)" \
          "art|Game art (the name when there is no art)" "title|Game name" \
          "arcadedmd|Live score (ArcadeDMD): score, lives and credits in the MAME and RetroArch games it knows") || continue
        settings_set marquee_show "$value"
        ;;
      images) screen_marquee_images ;;
      scoreboard) screen_marquee_scoreboard ;;
      preview) marquee_preview ;;
      return) return 0 ;;
    esac
  done
}

# screen_marquee_images (Setup > Marquee > Images): so a arte dos jogos (dmd/,
# marquee/ e logo/ de ~/media) no ZeDMD: o tamanho, a saturacao (o destaque do
# logotipo) e o metodo dela, e o monocromatico. Os textos e as animacoes ficam nas cores deles.
# Cada seletor mostra a arte de um jogo com o valor sob o cursor.
screen_marquee_images() {
  local title="Images" choice last="" value text
  local -a items looks
  while true; do
    UI_STATUS=$(status_line)
    # A saturacao e o metodo so no Original (a arte colorida); a cor, so no
    # monocromatico.
    items=(
      "artsize|Art size: $([[ $(marquee_get fit) == cover ]] && echo "fill the marquee" || echo "whole art")|Whole, or filling the marquee without stretching. Shows a preview."
      "colors|Colours: $([[ $(marquee_get mode) == mono ]] && echo Monochrome || echo Original)|Original, or one colour like a pinball DMD. Shows a preview.")
    if [[ $(marquee_get mode) == mono ]]; then
      items+=("monocolor|Monochrome colour: $(screen_marquee_label colors "$(marquee_get mono)")|The colour of the monochrome mode. Shows a preview.")
    else
      items+=(
        "saturation|Saturation: $(screen_marquee_label logo_levels "$(marquee_get logo)")|Logo stronger, background darker and blurred. Shows a preview."
        "satmethod|Saturation method: $(screen_marquee_label sat_methods "$(marquee_get sat_method)")|How the logo gets stronger colours. Shows a preview.")
    fi
    items+=("return|Return|Back to Marquee.")
    choice=$(ui_menu_hints "$title" "Only the game art: the names and the animations keep their colours." "$last" "${items[@]}") ||
      return 0
    last=$choice
    looks=()
    case $choice in
      artsize)
        screen_marquee_look fit "Art size" "The game art on the ZeDMD." \
          "contain|Whole art|All of it, with black bars when its shape is not that of the marquee." \
          "cover|Fill the marquee|Fills the whole marquee without stretching, cut around the logo."
        ;;
      saturation)
        while IFS= read -r value; do looks+=("$value"); done < <(marquee_logo_levels)
        screen_marquee_look logo "Saturation" "The logo of the game art standing out on the ZeDMD: more colour on it, less on the rest." "${looks[@]}"
        ;;
      satmethod)
        while IFS= read -r value; do looks+=("$value"); done < <(marquee_sat_methods)
        screen_marquee_look sat_method "Saturation method" "How the saturation makes the colours of the logo stronger." "${looks[@]}"
        ;;
      colors)
        screen_marquee_look mode "Colours" "The game art on the ZeDMD in its own colours, or in one colour like a pinball DMD." \
          "color|Original|The colours of the art, with the saturation and its method." \
          "mono|Monochrome|Only the brightness of each dot, in the monochrome colour."
        ;;
      monocolor)
        while IFS='|' read -r value text; do
          ((${#looks[@]} < 8)) && looks+=("$value|$text|One of the FliperOS colours, the ones of the menus and the logo.") ||
            looks+=("$value|$text|A classic colour of LED panels and pinball DMDs.")
        done < <(marquee_colors)
        screen_marquee_look mono "Monochrome colour" "The one colour of the game art in monochrome mode." "${looks[@]}"
        ;;
      return) return 0 ;;
    esac
  done
}

# screen_marquee_scoreboard (Setup > Marquee > Scoreboard): o placar versus, o
# first to (FT) e os nomes dos jogadores.
screen_marquee_scoreboard() {
  local title="Scoreboard" choice last="" value ft
  local -a items opts
  while true; do
    UI_STATUS=$(status_line)
    ft=$(versus_ft_get)
    items=(
      "scoreboard|Versus scoreboard ($(marquee_get scoreboard))|Wins and points of each side in a versus game."
      "ft|First to (FT): $( ((ft > 0)) && echo "FT$ft" || echo off)|Whoever first wins this many matches gets a WIN! on the marquee."
      "p1|Player 1 name: $(conf_get versus_p1 2> /dev/null || true)|The name of player 1 on the scoreboard in first to mode (empty: P1)."
      "p2|Player 2 name: $(conf_get versus_p2 2> /dev/null || true)|The name of player 2 on the scoreboard in first to mode (empty: P2)."
      "return|Return|Back to Marquee.")
    choice=$(ui_menu_hints "$title" "The score of a versus game on the marquee." "$last" "${items[@]}") || return 0
    last=$choice
    case $choice in
      scoreboard)
        [[ $(marquee_get scoreboard) == on ]] && value=off || value=on
        settings_set marquee_scoreboard "$value"
        ;;
      ft)
        opts=("0|Off")
        for value in $(seq 1 "$VERSUS_FT_MAX"); do opts+=("$value|FT$value"); done
        value=$(UI_STYLE=dots ui_radio "First to (FT)" \
          "In a versus game with a scoreboard, the first player to win this many matches gets their name and WIN! on the marquee, and a new set starts from 0 x 0." \
          "$ft" "${opts[@]}") || continue
        settings_set versus_ft "$value"
        ;;
      p1 | p2)
        value=$(ui_input "Player ${choice#p} name" \
          "The name on the marquee scoreboard in first to mode, up to $VERSUS_NAME_MAX letters and numbers (empty: P${choice#p})." \
          "$(conf_get "versus_$choice" 2> /dev/null || true)") || continue
        settings_set "versus_$choice" "$value" ||
          ui_msg "$title" "$(ui_bad "Up to $VERSUS_NAME_MAX letters, numbers, spaces and - _ . only.")"
        ;;
      return) return 0 ;;
    esac
  done
}

# screen_marquee_label colors|logo_levels|sat_methods VALOR: o nome do valor.
screen_marquee_label() {
  "marquee_$1" | awk -F'|' -v v="$2" '$1 == v { print $2 }'
}

# screen_marquee_look CAMPO TITULO TEXTO VALOR|NOME|DICA...: um ajuste das
# imagens do ZeDMD num seletor com a previa (UI_STYLE=marquee-CAMPO: o painel de
# LED na tela e o ZeDMD mostram a arte de um jogo com o valor sob o cursor).
# Escolher grava e mostra a arte no painel como ficou.
screen_marquee_look() {
  local field=$1 title=$2 text=$3 value
  shift 3
  local -a entries=() hints=()
  for value in "$@"; do
    entries+=("$(cut -d'|' -f1,2 <<< "$value")")
    hints+=("$(cut -d'|' -f3 <<< "$value")")
  done
  UI_HINTS=("${hints[@]}")
  value=$(UI_STYLE="marquee-$field" ui_radio "$title" "$text" "$(marquee_get "$field")" "${entries[@]}")
  local rc=$?
  UI_HINTS=()
  ((rc == 0)) || return 0
  settings_set "marquee_$field" "$value" || return 0
  marquee_preview art "$(marquee_get fit):$(marquee_get logo):$(marquee_get sat_method)"
}

# screen_marquee_theme_label TEMA: o nome do tema (Off).
screen_marquee_theme_label() {
  [[ $1 == off ]] && { echo Off; return; }
  marquee_themes | awk -F'|' -v t="$1" '$1 == t { print $2 }'
}

# screen_marquee_theme: o tema do nome do jogo. Na interface grafica, um seletor
# < previa >: o painel de LED desenhado na tela toca o tema sob o cursor, e o
# ZeDMD de verdade tambem (gui/widgets.py MarqueePicker). Escolher grava e toca
# a abertura inteira (com a 3D, se ligada) no painel.
screen_marquee_theme() {
  local value theme name hint
  local -a entries=() hints=()
  while IFS='|' read -r theme name hint; do
    entries+=("$theme|$name")
    hints+=("$hint")
  done < <(marquee_themes)
  entries+=("off|Off")
  hints+=("Now Playing and the name in pages, then the art (as before).")
  UI_HINTS=("${hints[@]}")
  value=$(UI_STYLE=marquee ui_radio "Title effect" \
    "How the name of the game comes in on the ZeDMD when it opens." "$(marquee_get theme)" "${entries[@]}")
  local rc=$?
  UI_HINTS=()
  ((rc == 0)) || return 0
  settings_set marquee_theme "$value" && marquee_preview "$value"
}

# screen_cloud (Setup > Cloud backup): o mesmo backup do painel web
# (lib/cloud.sh, config/fliperos-cloud): instalar o rclone, a conta, o que
# sincronizar, o automatico e sincronizar agora. Google Drive e Dropbox
# entram pelo site, entao so pelo painel (o navegador do celular ou do PC).
screen_cloud() {
  local title="Cloud backup" choice last="" remote what entries kind field value fields input w device
  if [[ ! -x $CLOUD_TOOL ]]; then
    ui_msg "$title" "$(ui_bad "The cloud backup tool is missing on this system.")"
    return 0
  fi
  while true; do
    if [[ $(cloud_status installed) != 1 ]]; then
      ui_yesno "$title" "Cloud backup uses rclone, which is not installed yet (a small download). Install it now?" yes ||
        return 0
      run_online "Installing rclone" "" cloud_install || return 0
      continue
    fi
    remote=$(cloud_status remote)
    if [[ -z $remote ]]; then
      entries=()
      device=$(cloud_status device)
      for kind in "${CLOUD_KINDS[@]}"; do
        # O Google Drive so com o cliente do FliperOS (Sign in with Google).
        [[ ${kind%%|*} == drive && $device != 1 ]] && continue
        entries+=("${kind%%|*}|$(cut -d'|' -f2 <<< "$kind")")
      done
      kind=$(ui_radio "$title" "Where your high scores, saves and settings go. The same folder for all your cabinets." \
        "$([[ $device == 1 ]] && echo drive || echo webdav)" "${entries[@]}") || return 0
      fields=$(cloud_kind_fields "$kind")
      if [[ $kind == drive ]]; then
        screen_need_internet "$title" && screen_cloud_google
        continue
      fi
      if [[ -z $fields ]]; then
        ui_msg "$title" "$(cloud_kind_label "$kind") signs in at its site, so it is done in the web panel:" "" \
          "http://fliperos.local > System > Cloud backup" "" "Open it on a phone or computer on the same network."
        return 0
      fi
      input=""
      for field in $fields; do
        case $field in
          url) value=$(ui_input "$title" "Address of the WebDAV folder (https://...)." "") || continue 2 ;;
          host) value=$(ui_input "$title" "Host name or IP of the computer or NAS." "") || continue 2 ;;
          port) value=$(ui_input "$title" "SSH port (empty: 22)." "22") || continue 2 ;;
          user) value=$(ui_input "$title" "User at $(cloud_kind_label "$kind")." "") || continue 2 ;;
          pass) value=$(ui_input "$title" "Password (saved hidden, only on this cabinet)." "" password) || continue 2 ;;
        esac
        value=${value//$'\n'/}
        [[ -n $value || $field == port ]] && input+="$field=$value"$'\n'
      done
      ui_info "$title" "Checking the account..." > /dev/tty 2>&1 || true
      if w=$(printf '%s' "$input" | cloud_run remote "$kind" 2>&1); then
        ui_msg "$title" "$(ui_yes "$(cloud_kind_label "$kind") saved.")"
      else
        ui_msg "$title" "$(ui_bad "Not saved: ${w:-a field is missing or wrong.}")"
      fi
      input=""
      continue
    fi
    what=$(cloud_status what)
    what=${what:-hiscores,saves,config}
    choice=$(ui_menu_hints "$title" \
      "Account: $(account=$(cloud_status account); [[ $remote == drive && -n $account ]] && echo "$account" || cloud_kind_label "$remote"). Last sync: $(last=$(cloud_status last); [[ -n $last ]] && date -d "@$last" '+%F %R' || echo never)." \
      "$last" \
      "sync|Sync now|Both ways: each side keeps the newest file, nothing is deleted." \
      "push|Send|Only from this cabinet to the cloud." \
      "pull|Get|Only from the cloud to this cabinet." \
      "autosync|By itself: $([[ $(cloud_status auto) == on ]] && echo on || echo off)|Sync after each game; settings once a day." \
      "what|What to sync|High scores, saves and settings." \
      "forget|Remove the account|Forget the cloud account; the files stay in the cloud." \
      "return|Return|Back to Setup.") || return 0
    last=$choice
    case $choice in
      sync | push | pull)
        screen_need_internet "$title" || continue
        [[ $choice == sync ]] && choice=both
        run_with_progress "$title" "" cloud_run sync "$choice"
        ;;
      autosync) cloud_run auto "$([[ $(cloud_status auto) == on ]] && echo off || echo on)" > /dev/null ;;
      what)
        value=$(ui_checklist "$title" "What goes to the cloud." "$what" \
          "hiscores|High scores (MAME hiscore and nvram)" "saves|Saves and memory cards" \
          "config|Settings (controls per game, favourites, play stats)") || continue
        cloud_run what "$(tr ' \n' ',,' <<< "$value" | sed 's/,,*/,/g; s/^,//; s/,$//')" > /dev/null
        ;;
      forget)
        ui_yesno "$title" "Remove the cloud account from this cabinet? What is in the cloud stays there." no || continue
        cloud_run forget > /dev/null
        ;;
      return) return 0 ;;
    esac
  done
}

# screen_cloud_google: "Sign in with Google", como numa smart TV: o QR code
# do endereco do Google e o codigo na tela. A espera roda no gabinete
# (fliperos-cloud google, que pede outro codigo sozinho quando um expira);
# esta tela so le o estado a cada poucos segundos. Esc desiste.
screen_cloud_google() {
  local title="Sign in with Google" out state code url account error rc synced_at=0 elapsed pct
  out=$(cloud_run google start 2>&1)
  if [[ $? -eq 3 ]]; then
    ui_msg "$title" "$(ui_bad "${out:-Google sign-in is not set up on this system.}")"
    return 0
  fi
  while true; do
    state=$(sed -n 's/^state=//p' <<< "$out")
    code=$(sed -n 's/^code=//p' <<< "$out")
    url=$(sed -n 's/^url=//p' <<< "$out")
    account=$(sed -n 's/^account=//p' <<< "$out")
    error=$(sed -n 's/^error=//p' <<< "$out")
    case $state in
      ok)
        ui_msg "$title" "$(ui_yes "Connected as ${account:-Google Drive}.")" "" \
          "The first sync is done: your backups are in the FliperOS folder of your Google Drive."
        return 0
        ;;
      denied | error | stopped | none)
        ui_msg "$title" "$(ui_bad "${error:-The sign-in stopped.}")" "" "Choose Sign in with Google to try again."
        return 0
        ;;
      syncing)
        # O tempo desde que a primeira sincronizacao comecou, que so sobe (o
        # 3 da ui_wait e so o intervalo da pergunta).
        ((synced_at)) || synced_at=$SECONDS
        elapsed=$((SECONDS - synced_at))
        pct=$(sed -n 's/^pct=//p' <<< "$out")
        # A barra anda com o rclone (o pct do fliperos-cloud); sem o primeiro
        # numero ainda, ela fica em 0.
        [[ $pct =~ ^[0-9]{1,3}$ ]] || pct=0
        ui_wait "$title" 3 "Connected as ${account:-Google Drive}." "" \
          "First sync running for $(printf '%d:%02d' $((elapsed / 60)) $((elapsed % 60)))." "@bar $pct"
        rc=$?
        ;;
      *)
        if [[ -n $code ]]; then
          ui_qr_wait "$title" 3 "$code" "$url" "On a phone, scan or open:"
          rc=$?
        else
          ui_wait "$title" 2 "Asking Google for a code..."
          rc=$?
        fi
        ;;
    esac
    if ((rc == 1)); then
      cloud_run google cancel > /dev/null 2>&1
      return 0
    fi
    out=$(cloud_run google status 2>&1)
  done
}

# screen_setup_games (Setup > Games), na ordem de por jogos no gabinete: os
# emuladores, as pastas, baixar, limpar o romset e a arte. O Frontend fica um
# nivel acima, no proprio Setup (a pedido do usuario).
screen_setup_games() {
  local choice last=""
  while true; do
    screen_reload_if_updated
    choice=$(ui_menu_hints "Games" "" "$last" \
      "emulators|Emulators & Games|What is installed, and install what is not in the image." \
      "extras|Extras|Wine, PortProton, Steam, Heroic, Pixelcade, ZeDMD, game outputs." \
      "custom|Game Packages|PC games, ROM packages, scripts and your own emulators." \
      "folders|Folders|Shortcuts to other disks, and external storage." \
      "downloader|Downloader|MAME ROM/CHD sets by torrent and free homebrew games." \
      "cleaner|Cleaner|Filter a MAME romset: only the games you want, per emulator." \
      "scraper|Scraper|Download covers, screenshots, logos and videos of the games." \
      "romlist|AttractPlus ROM List|Attract-Mode Plus lists with the real name of each game." \
      "return|Return|Back to Setup.") || return 0
    last=$choice
    case $choice in
      emulators) screen_emulators ;;
      extras) screen_extras ;;
      custom) screen_game_packages ;;
      folders) screen_folders ;;
      downloader) screen_need_internet "The Downloader" && screen_downloads ;;
      cleaner) screen_cleaner ;;
      scraper) screen_need_internet "The Scraper" && screen_scraper ;;
      romlist) screen_romlist ;;
      return) return 0 ;;
    esac
  done
}

# screen_setup_system (Setup > System): o que nao e imagem, som, rede,
# controle nem jogo. O Splash screen por ultimo.
screen_setup_system() {
  local choice last=""
  while true; do
    screen_reload_if_updated
    choice=$(ui_menu_hints "System" "" "$last" \
      "latency|Latency|Standard or low latency mode, and a check of this computer." \
      "services|Services|SSH, network share, Wi-Fi: at boot, after boot or off." \
      "quirks|Quirks (USB device fixes)|Kernel fixes for a USB device read wrong: encoders, guns, disks." \
      "password|Password|The password of the fliperos user: login, SSH and network share." \
      "cabinetname|Cabinet name|The name the other cabinets see in party and link play." \
      "timezone|Time zone|The clock of this cabinet: the city nearest to it." \
      "keyboard|Keyboard layout|The keyboard of the console and the desktop." \
      "wizard|Setup wizard|Everything of the first boot again, one step at a time." \
      "update|System Update|The FliperOS updates and the updates of all packages." \
      "version|FliperOS version|Choose the update to use: an earlier one or the newest." \
      "whatsnew|What's new|The changelog of each FliperOS version and the updates installed." \
      "debug|Debug mode ($(debug_enabled && echo on || echo off))|Show boot and emulator messages on screen to find a problem." \
      "lab|Lab mode ($(lab_enabled && echo on || echo off))|Remote help: a temporary internet address to this cabinet." \
      "usage|Usage report ($(usage_report_state))|An anonymous report once a day for the FliperOS statistics." \
      "oscr|Cartridge reader (OSCR)|The firmware that lets the frontend read cartridges over USB." \
      "splash|Splash screen|The boot screen theme, with a preview." \
      "return|Return|Back to Setup.") || return 0
    last=$choice
    case $choice in
      latency) screen_latency ;;
      services) screen_services ;;
      quirks) screen_quirks ;;
      password) screen_password ;;
      cabinetname) screen_cabinet_name ;;
      timezone) screen_timezone ;;
      keyboard) screen_keyboard_layout ;;
      wizard) screen_first_boot_again ;;
      update) screen_need_internet "System Update" && screen_update ;;
      version) screen_update_version ;;
      whatsnew) screen_whatsnew ;;
      debug) screen_debug ;;
      lab) screen_lab ;;
      usage) screen_usage_report ;;
      oscr) screen_oscr_firmware ;;
      splash) screen_splash ;;
      return) return 0 ;;
    esac
  done
}

# screen_oscr_firmware (Setup > System > Cartridge reader): grava no Open
# Source Cartridge Reader o firmware com o patch do FliperOS (lib/oscr.sh),
# que deixa o frontend ler cartuchos pela USB, depois de salvar o que ele
# tinha; o Restore grava o de antes de volta.
screen_oscr_firmware() {
  local title="Cartridge reader" port variant backup choice
  local -a ports entries
  mapfile -t ports < <(oscr_ports)
  if ((${#ports[@]} == 0)); then
    ui_msg "$title" "No Open Source Cartridge Reader was found." "" \
      "Plug in its USB cable, switch it on and come back."
    return 0
  fi
  port=${ports[0]}
  if ((${#ports[@]} > 1)); then
    entries=()
    for port in "${ports[@]}"; do
      entries+=("$port|$port")
    done
    port=$(UI_STYLE=list ui_menu "$title" "More than one reader is plugged in. Which port?" "${ports[0]}" \
      "${entries[@]}") || return 0
  fi
  while true; do
    entries=("install|Install the FliperOS firmware|Saves the firmware it has, then writes the FliperOS one.")
    backup=$(oscr_backup_file) &&
      entries+=("restore|Restore the backup|Writes back the firmware saved before the install.")
    entries+=("return|Return|Back.")
    choice=$(ui_menu_hints "$title" "Port: $port. With the FliperOS firmware, the frontend reads cartridges over USB, without taking out the SD card." \
      install "${entries[@]}") || return 0
    case $choice in
      install)
        variant=$(ui_radio "$title" "Which board? The VSELECT module sets the voltage by itself; without it, the board has a 3.3V/5V switch." \
          hw5 "hw5|HW5 with the voltage switch" "hw5-vselect|HW5 with the VSELECT module") || continue
        ui_yesno "$title" "Remove any cartridge, set the voltage switch to 5V (as the OSCR Tool asks) and keep the cable in until it ends. The firmware it has now is saved first. Install?" no || continue
        run_with_progress "Writing the OSCR firmware" "" oscr_flash "$port" "$variant" || continue
        ui_msg "$title" "$(ui_yes "The FliperOS firmware is on the reader.")" "" \
          "Its old firmware is saved in ~/oscr: Restore the backup puts it back." "" \
          "In the frontend, the OSCR tile under the systems reads cartridges now."
        ;;
      restore)
        ui_yesno "$title" "Write back the firmware saved on $(date -r "$backup" '+%Y-%m-%d %H:%M' 2> /dev/null)? Keep the cable in until it ends." no ||
          continue
        run_with_progress "Restoring the OSCR firmware" "" oscr_restore "$port" || continue
        ui_msg "$title" "$(ui_yes "The old firmware is back on the reader.")" "" \
          "The frontend can only read cartridges with the FliperOS one."
        ;;
      *) return 0 ;;
    esac
  done
}

# ── Jogos livres ─────────────────────────────────────────────────

# screen_free_roms (Setup > Games > Downloader) baixa os jogos livres do
# config/fliperos-freeroms para as pastas dos cores do RetroArch
# (lib/freeroms.sh).
screen_free_roms() {
  local title="Free games" names result out
  names=$(freeroms_list | paste -sd'|' - | sed 's/|/, /g')
  ui_yesno "$title" "$(printf 'Open-source homebrew, from the releases of each project, so the frontends have something to show:\n\n%s\n\nDownload them to ~/roms/retroarch?' "$names")" || return 0
  result=$(mktemp)
  if run_online "Downloading the free games" "" freeroms_fetch "$result"; then
    out=$(cat "$result")
    # As pastas novas com jogos entram no frontend padrao.
    ui_info "$title" "Putting the games in the frontend..."
    frontends_configure "$(launcher_current)"
    ui_msg "$title" "$(romclean_value "$out" downloaded) games downloaded." \
      "$(romclean_value "$out" present) were already there; $(romclean_value "$out" skipped) are for cores that are not installed." \
      "" "Setup > Games > Scraper gets their art and descriptions."
  fi
  rm -f "$result"
}

# ── Audio ────────────────────────────────────────────────────────

screen_audio() {
  local choice last="" devices=() current card_label
  while true; do
    mapfile -t devices < <(audio_devices)
    current=$(audio_current)
    card_label="none found"
    for entry in "${devices[@]}"; do
      [[ ${entry%%|*} == "$current" ]] && card_label=${entry#*|}
    done
    # Sem resumo no topo: o valor de cada item vai na dica dele (o balao do
    # cursor). Um texto em cima enche o carrossel e o tira de la (widgets.py).
    choice=$(ui_menu_hints "Audio Setup" "" "$last" \
      "card|Default card|Now: $card_label. The sound card in use." \
      "volume|Volume|Now: $(audio_volume)%. From 0 to 100; the volume keys work too." \
      "output|Stereo or mono|Now: $(audio_output_label). Mono: one speaker." \
      "mixer|AlsaMixer|Every control of the sound card, one by one." \
      "latency|MAME audio latency|Now: $(audio_mame_latency). Lower is faster; higher is safer." \
      "test|Test sound|Play a sound to check the speakers." \
      "sounds|Menu sounds ($(menu_sounds_label))|The sound and volume of each menu event." \
      "return|Return|Back to Setup.") || return 0
    last=$choice
    case $choice in
      card)
        if ((${#devices[@]} == 0)); then
          ui_msg "Default card" "No sound card was found."
          continue
        fi
        choice=$(ui_menu "Default card" "Select the sound card used by the system and the emulators." \
          "$current" "${devices[@]}") || continue
        audio_set_default "$choice"
        ;;
      volume)
        choice=$(ui_input "Volume" "Audio volume (0-100)" "$(audio_volume)") || continue
        if [[ $choice =~ ^[0-9]+$ ]] && ((choice <= 100)); then
          audio_set_volume "$choice"
        else
          ui_msg "Volume" "Type a number from 0 to 100."
        fi
        ;;
      output) screen_audio_output ;;
      mixer)
        ui_clear
        ui_text alsamixer -c "${current%,*}" < /dev/tty > /dev/tty 2>&1
        run_logged alsactl store "${current%,*}"
        ui_flush_input
        ;;
      latency)
        choice=$(ui_input "MAME audio latency" \
          "GroovyMAME audio latency, 0.0 to 50.0 (0 = default). Lower responds faster; raise it if the sound crackles." \
          "$(audio_mame_latency)") || continue
        audio_set_mame_latency "$choice" || ui_msg "MAME audio latency" "Type a number from 0.0 to 50.0."
        ;;
      test)
        ui_info "Test sound" "Playing a test sound..."
        audio_test
        ;;
      sounds) screen_menu_sounds ;;
      return) return 0 ;;
    esac
  done
}

# screen_audio_output: estereo ou mono, um item para cada (cada um com o
# icone dele, gui/theme.py), com "- current" no que vale agora. Sem texto
# acima da lista: o resumo longo tira o menu do carrossel (widgets.py), e
# sem o carrossel ficam sem icones. Vale para os jogos abertos depois.
screen_audio_output() {
  local choice mode last
  mode=$(audio_output_mode)
  last=$mode
  while true; do
    mode=$(audio_output_mode)
    choice=$(ui_menu_hints "Stereo or mono" "" "$last" \
      "stereo|Stereo$([[ $mode == stereo ]] && echo " - current")|A speaker on each side: left and right stay apart." \
      "mono|Mono$([[ $mode == mono ]] && echo " - current")|The same sound on both outputs: use it with a single speaker." \
      "return|Return|Back to Audio Setup.") || return 0
    last=$choice
    case $choice in
      stereo | mono)
        audio_set_output "$choice"
        speak "$(audio_output_label) sound."
        ;;
      return) return 0 ;;
    esac
  done
}

# ── Rede ─────────────────────────────────────────────────────────

screen_network() {
  local choice last=""
  while true; do
    UI_STATUS=$(status_line)
    choice=$(ui_menu_hints "Network Setup" "$(net_summary | head -6)" "$last" \
      "wifi|Connect to a Wi-Fi network|Pick a network from the list and type its password." \
      "hidden|Connect to a hidden network|For a network that hides its name: type the SSID." \
      "status|Network status|The connections and the IP address of this computer." \
      "return|Return|Back to Setup.") || return 0
    last=$choice
    case $choice in
      wifi) screen_wifi 0 ;;
      hidden) screen_wifi 1 ;;
      status) ui_msg "Network status" "$(net_summary)" "" "IP: $(net_ips)" ;;
      return) return 0 ;;
    esac
  done
}

# screen_need_internet O_QUE: antes do que precisa da internet (baixar,
# instalar, o update). Conectado, confere se a internet responde mesmo
# (net_reaches, com tempo limite); sem resposta, ou sem cabo e sem Wi-Fi, o
# aviso com TRY AGAIN e BACK, como o Matchmaker. Sem conexao e com uma placa
# Wi-Fi, oferece conectar e, conectado, volta para o que foi pedido.
# Status 1: a pessoa voltou sem internet.
screen_need_internet() {
  local what=$1 i
  while :; do
    # O cabo recem-ligado ou o Wi-Fi salvo ainda subindo: espera um pouco.
    if ! net_online && net_connecting; then
      ui_info "$what" "Waiting for the network to connect..."
      for ((i = 0; i < 15; i++)); do
        sleep 1
        net_online && break
      done
    fi
    if net_online; then
      ui_info "$what" "Checking the internet..."
      net_reaches && return 0
      log_info "a internet nao responde para: $what"
      ui_choice2 "$what" "Try again" "Back" "$(ui_bad "The internet does not answer.")" "" \
        "The network is connected, but nothing outside answered in time. Check the router, or try again in a while." ||
        return 1
      continue
    fi
    log_info "sem internet para: $what"
    if [[ -z $(net_wifi_devices) ]]; then
      ui_choice2 "$what" "Try again" "Back" "$(ui_bad "This needs the internet, and this computer is not connected.")" "" \
        "Plug in a network cable and try again (Setup > Network Setup shows the status)." || return 1
      continue
    fi
    ui_yesno "$what" "This needs the internet, and this computer is not connected. Connect to a Wi-Fi network now?" yes ||
      return 1
    screen_wifi 0 quiet
  done
}

# screen_wifi OCULTA [quiet] segue o worker_configure_wifi do gasetup: placa,
# rede, senha e a tentativa de conexao. quiet: chamada por
# screen_need_internet, sem o update logo depois.
screen_wifi() {
  local hidden=$1 quiet=${2:-} devs=() dev ssid pass nets=() entries=() line sig sec
  # O radio desligado (Setup > System > Services, ou ainda nao ligado no
  # "After boot"): sem ele a lista de redes vem vazia.
  if have nmcli && [[ $(nmcli radio wifi 2> /dev/null) == disabled ]]; then
    ui_yesno "Wi-Fi" "The Wi-Fi radio is off (Setup > System > Services). Turn it on, also at boot?" yes ||
      return 0
    services_set wifi boot || {
      ui_msg "Wi-Fi" "$(ui_bad "Could not turn the Wi-Fi on.")" "" "Details in /var/log/fliperos-setup.log."
      return 0
    }
  fi
  mapfile -t devs < <(net_wifi_devices)
  if ((${#devs[@]} == 0)); then
    local hw=()
    mapfile -t hw < <(net_hardware)
    ui_msg "Wi-Fi" "No Wi-Fi adapter was found. You may need additional drivers." "" \
      "Network hardware seen by Linux:" "${hw[@]}"
    return 0
  fi
  dev=${devs[0]}
  if ((${#devs[@]} > 1)); then
    for line in "${devs[@]}"; do entries+=("$line|$line"); done
    dev=$(ui_menu "Wi-Fi" "Select the Wi-Fi adapter." "" "${entries[@]}") || return 0
  fi
  if ((hidden)); then
    ssid=$(ui_input "Hidden network" "Type the network name (SSID)" "" keyboard) || return 0
    [[ -n $ssid ]] || return 0
  else
    ui_info "Wi-Fi" "Scanning for networks on $dev..."
    mapfile -t nets < <(net_scan "$dev")
    if ((${#nets[@]} == 0)); then
      ui_msg "Wi-Fi" "No network was found. For a hidden network, use the hidden network option."
      return 0
    fi
    entries=()
    for line in "${nets[@]}"; do
      IFS='|' read -r ssid sig sec <<< "$line"
      entries+=("$ssid|$(printf '%-32s %3s%%  %s' "$ssid" "$sig" "${sec:-open}")")
    done
    ssid=$(ui_menu "Wi-Fi" "Select the network." "" "${entries[@]}") || return 0
    sec=$(printf '%s\n' "${nets[@]}" | awk -F'|' -v s="$ssid" '$1 == s { print $3; exit }')
  fi
  pass=""
  if ((hidden)) || [[ -n $sec && $sec != "--" ]]; then
    pass=$(ui_input "Wi-Fi" "Password for $ssid (leave empty for an open network)" "" password) || return 0
  fi
  ui_info "Wi-Fi" "Connecting to $ssid..."
  if net_connect "$dev" "$ssid" "$pass" "$hidden"; then
    sleep 2
    UI_STATUS=$(status_line)
    speak "Connected to the network."
    ui_msg "Wi-Fi" "Connected to $ssid." "" "IP: $(net_ips)"
    # A rede acabou de chegar: o update do FliperOS, que o boot so procura
    # com ela no ar, e oferecido ja (sem nenhum pendente, nenhuma tela). Na
    # midia de instalacao nao: o update e para o disco instalado.
    if ! is_live && [[ -z $quiet ]]; then
      ui_info "FliperOS update" "Checking for FliperOS updates..."
      screen_update_check
    fi
  else
    ui_msg "Wi-Fi" "Could not connect to $ssid." "" "Check the password and the signal (details in the log)."
  fi
}

# ── Frontend ─────────────────────────────────────────────────────

screen_frontend() {
  local entries=() name desc current choice pkg label lines=() theme=() note prompt verb reason suffix warning=""
  current=$(launcher_current)
  if reason=$(launcher_unsupported "$current"); then
    warning=" WARNING: it will not open on this video card."
  fi
  while IFS='|' read -r name desc; do
    # O que a placa nao roda (ES-DE numa Intel HD sem OpenGL 3.3) leva um X no
    # icone e o motivo na dica.
    suffix=""
    if [[ $name != game ]] && reason=$(launcher_unsupported "$name"); then
      suffix=" ($reason) (not supported)"
    fi
    if [[ $name == game ]]; then
      # O jogo no boot: escolhido na tela seguinte (screen_bootgame).
      if [[ $current == game && -n $(bootgame_label) ]]; then
        entries+=("game|$desc: $(bootgame_label)")
      else
        entries+=("game|$desc (choose the game)")
      fi
    elif [[ $name == physical ]]; then
      # O boot pela midia: o drive na tela seguinte (screen_bootmedia).
      if [[ $current == physical ]]; then
        entries+=("physical|$desc: $(bootmedia_label)")
      else
        entries+=("physical|$desc: Off")
      fi
    elif launcher_installed "$name"; then
      entries+=("$name|$desc$suffix")
    elif launcher_package_available "$name" || [[ -n $(launcher_fetcher "$name") ]]; then
      entries+=("$name|$desc (not installed)$suffix")
    else
      entries+=("$name|$desc (not available yet)")
    fi
  done < <(launcher_all)
  entries+=("+add|Add a custom frontend")
  [[ -n $(launcher_custom_list) ]] && entries+=("+edit|Edit or delete a custom frontend")
  # O video antes do frontend (screen_intro_video).
  if [[ $(intro_state) == on ]]; then
    entries+=("+intro|Intro video: $(intro_file_label)")
  else
    entries+=("+intro|Intro video: Off")
  fi
  choice=$(ui_menu "Frontend" "Choose what starts when the computer turns on. Now: $(launcher_label "$current").$warning" \
    "$current" "${entries[@]}") || return 0
  case $choice in
    +intro)
      screen_intro_video
      return 0
      ;;
    +add)
      screen_frontend_custom
      return 0
      ;;
    +edit)
      screen_frontend_custom_pick
      return 0
      ;;
    game)
      screen_bootgame
      return 0
      ;;
    physical)
      screen_bootmedia
      return 0
      ;;
  esac
  label=$(launcher_label "$choice")
  # Um frontend que esta placa nao roda: avisa antes de instalar ou escolher,
  # e o padrao e nao (a pessoa ficaria com o gabinete abrindo no menu).
  if reason=$(launcher_unsupported "$choice"); then
    ui_yesno "Frontend" "$label will not open on this video card: ${reason}. Choose it anyway?" no || return 0
  fi
  if launcher_custom "$choice" && ! launcher_installed "$choice"; then
    ui_msg "Frontend" "$label: the program $(launcher_custom_program "$(launcher_field "$choice" 3)") was not found." "" \
      "Fix its command in Edit or delete a custom frontend."
    return 0
  elif ! launcher_installed "$choice" && [[ -n $(launcher_fetcher "$choice") ]]; then
    # De codigo fechado: nao vem na imagem nem no repositorio, o Setup baixa
    # do site do proprio programa.
    note=$(launcher_fetch_note "$choice")
    if [[ -n $note ]]; then
      prompt="$note Install it now?" verb=Installing
    else
      prompt="$label is not installed, and it does not come with FliperOS. Download it now from its own website?" verb=Downloading
    fi
    ui_yesno "Frontend" "$prompt" yes || return 0
    run_online "$verb $label" "" launcher_fetch "$choice" || return 0
    if ! launcher_installed "$choice"; then
      ui_msg "Frontend" "$label was downloaded, but it was not found afterwards (details in the log)."
      return 0
    fi
  elif ! launcher_installed "$choice"; then
    pkg=$(launcher_package "$choice")
    if [[ -z $pkg ]] || ! launcher_package_available "$choice"; then
      ui_msg "Frontend" "$label is not in the FliperOS repository yet." "" \
        "Choose another frontend; this one will come in a later version."
      return 0
    fi
    ui_yesno "Frontend" "$label is not installed. Install the $pkg package now?" yes || return 0
    run_online "Installing $pkg" "" update_install_package "$pkg" || return 0
    if ! launcher_installed "$choice"; then
      ui_msg "Frontend" "$pkg was installed, but $label was not found."
      return 0
    fi
  fi
  # O frontend do FliperOS: o motor (as telas em HTML ou o classico) e, nas
  # em HTML, o tema na galeria. Esc no motor desiste; na galeria, fica o tema.
  if [[ $choice == fliperos && -e $THEME_ENGINE ]]; then
    screen_frontend_engine || return 0
    [[ $(ui_engine_current) == web ]] && screen_frontend_themes flow
  fi
  launcher_set "$choice"
  # O tema padrao do Attract-Mode Plus nao vem com o FliperOS: baixado do
  # GitHub dele, se faltar. Sem ele (sem rede) as telas ficam no Basic.
  if [[ $choice == attractplus && $(scraper_attract_layout) != Arcadeflow ]]; then
    run_online "Downloading the Arcadeflow theme" "" frontends_attract_theme ||
      theme=("" "The Arcadeflow theme was not downloaded: the displays use the Basic layout."
        "Choose Attract-Mode Plus here again to try once more.")
  fi
  # As pastas de ~/roms e o comando de cada uma no frontend (lib/frontends.sh).
  ui_info "Frontend" "Putting the game folders in $label..."
  frontends_configure "$choice"
  lines=("$label will start when the computer turns on.")
  mapfile -t -O 1 lines < <(frontends_hint "$choice")
  if [[ $choice == fliperos ]]; then
    if [[ $(ui_engine_current) == web ]]; then
      lines+=("" "Engine: HTML themes, with the $(themes_active_name) theme.")
    else
      lines+=("" "Engine: Classic.")
    fi
  fi
  ui_msg "Frontend" "${lines[@]}" "${theme[@]}"
}

# screen_intro_video: o video que toca antes de o frontend abrir (lib/launcher.sh
# intro_*, gui/feintro.py), como o Menu sounds: ligar e desligar, o
# arquivo (um da pasta ou ao acaso), o volume e onde ficam os videos.
screen_intro_video() {
  local title="Intro video" choice last="" start picked file
  intro_dir > /dev/null
  while true; do
    file=$(intro_file)
    choice=$(ui_menu_hints "$title" "$(ui_fields "Video|$(intro_file_label)" "Volume|$(intro_volume)%") Any button skips it." "$last" \
      "intro-on|Intro video ($(intro_state))|Plays a video before the frontend opens. Turns it on or off." \
      "file|Video file|Choose a video from the intro videos folder." \
      "intro-random|Random video|A different video of the folder each time.${file:+ Now: $file.}" \
      "volume|Volume|From 0 to 100." \
      "folder|Intro videos folder|Where the videos are, and how to add yours." \
      "return|Return|Back to Frontend.") || return 0
    last=$choice
    case $choice in
      intro-on)
        if [[ $(intro_state) == on ]]; then
          intro_set off
        else
          intro_set on
          [[ -n $(intro_videos) ]] ||
            ui_msg "$title" "The intro videos folder is empty: put a video there first." "" "$(intro_dir)" \
              "On the network it is the FliperOS share, folder media/fliperos-intro."
        fi
        ;;
      file)
        start=$(intro_dir)
        picked=$(ui_browse "$title" "Choose the intro video (MP4, MKV, WEBM, AVI or MOV)." "$start" file \
          $INTRO_EXTS) || continue
        if intro_set_file "$picked"; then
          intro_set on
        else
          ui_msg "$title" "$(ui_bad "Choose a video inside the intro videos folder.")" "" "$(intro_dir)"
        fi
        ;;
      intro-random)
        intro_set_file ""
        intro_set on
        ;;
      volume)
        choice=$(ui_input "Volume" "Volume of the intro video (0-100)" "$(intro_volume)") || continue
        intro_set_volume "$choice" || ui_msg "Volume" "Type a number from 0 to 100."
        ;;
      folder)
        ui_msg "Intro videos folder" "$(intro_dir)" "" \
          "Put your videos there (MP4, MKV, WEBM, AVI or MOV) and choose one here, or leave it on Random." \
          "On the network it is the FliperOS share, folder media/fliperos-intro." \
          "The video fills the screen without stretching; any button skips it."
        ;;
      return) return 0 ;;
    esac
  done
}

# As telas em HTML do frontend do FliperOS (docs/wiki/Themes.md): o motor
# (ui_engine no fliperos.conf: o classico em pygame ou o das telas em HTML,
# que o config/fliperos-session abre) e o tema. Os temas sao do
# config/fliperos-theme (que roda como o usuario do gabinete).
THEME_TOOL=${FLIPEROS_THEME_TOOL:-/opt/fliperos/bin/fliperos-theme}
THEME_ENGINE=$UI_ENGINE_LIB

# themes_list: "id<TAB>nome<TAB>versao<TAB>origem<TAB>partes<TAB>ativo em<TAB>erro" por tema.
themes_list() {
  python3 "$THEME_TOOL" list --tsv 2> /dev/null
}

# themes_active_name: o nome do tema escolhido para o frontend.
themes_active_name() {
  python3 "$THEME_TOOL" list --gallery 2> /dev/null |
    python3 -c 'import json, sys; print(next((t["name"] for t in json.load(sys.stdin) if t.get("active")), "FliperOS"))' 2> /dev/null ||
    echo FliperOS
}

# screen_frontend_themes [flow]: a galeria dos temas do frontend (o FliperOS
# primeiro, o padrao), com a foto e os dados de cada um, e os botoes de
# instalar, copiar e apagar. Escolher um tema liga o motor das telas em HTML.
# flow: no caminho do Setup > Frontend > FliperOS frontend, sem o aviso no
# fim (quem chamou mostra o resumo).
screen_frontend_themes() {
  local title="Frontend themes" flow=${1:-} choice json current=""
  while true; do
    json=$(python3 "$THEME_TOOL" list --gallery 2> /dev/null) || json="[]"
    choice=$(ui_gallery "$title" "Enter uses the theme on screen. A NAME.fliperos-theme.zip dropped in the themes folder (network share themes) installs by itself." \
      "$current" "$json" \
      "+scan|Install|scan|Install the themes in the themes folder now (a zip that does not install gets a .erro.txt beside it)." \
      "+copy|Copy|dest|Copy a theme to make your own and edit it over the network (how: docs/wiki/Themes.md)." \
      "+delete|Delete|remove|Delete a theme of yours (the ones that come with FliperOS stay).") || return 0
    case $choice in
      theme:*)
        current=${choice#theme:}
        if ! python3 "$THEME_TOOL" activate frontend "$current" > /dev/null 2>&1; then
          ui_msg "$title" "$(ui_bad "Could not choose this theme.")"
          continue
        fi
        if [[ $(ui_engine_current) != web ]]; then
          if [[ ! -e $THEME_ENGINE ]]; then
            ui_msg "$title" "$(ui_bad "The HTML engine (Qt WebEngine) is not installed.")" "" "Update FliperOS (Setup > System > Update) and try again."
            return 0
          fi
          conf_set ui_engine web
        fi
        [[ -n $flow ]] || ui_msg "$title" "The frontend opens with this theme next time."
        return 0
        ;;
      bad:*)
        current=${choice#bad:}
        ui_msg "$title" "This theme cannot open: fix its theme.json, or delete it with the Delete button." ;;
      +scan)
        ui_info "$title" "Installing the themes of the themes folder..."
        python3 "$THEME_TOOL" scan > /dev/null 2>&1
        ui_msg "$title" "Done. A zip that did not install stays in the folder, with a .erro.txt beside it saying why."
        ;;
      +copy) screen_frontend_theme_copy ;;
      +delete) screen_frontend_theme_delete ;;
    esac
  done
}

# screen_theme_install ZIP: um tema aberto pelo --install-package (o duplo
# clique, um arquivo de fora de ~/themes). Status 1: nao instalou.
screen_theme_install() {
  local title="Install a theme" out name text art rc=0
  local -a fields
  # O card do tema (ui_package) antes de instalar; um zip que nao e tema segue
  # direto para a instalacao, que diz o problema.
  art=$(mktemp -d) || art=""
  if [[ -n $art ]] && out=$(python3 "$THEME_TOOL" inspect --card "$art" "$1" 2> /dev/null); then
    mapfile -t fields <<< "$out"
    name=$(card_field name "$out")
    ui_package "$title" "Install the theme ${name:-$(basename "$1")}?" "${fields[@]}" || rc=1
  fi
  [[ -n $art ]] && rm -rf "$art"
  ((rc == 0)) || return 1
  ui_info "$title" "Installing $(basename "$1")..."
  if out=$(python3 "$THEME_TOOL" install --keep "$1" 2> /dev/null); then
    name=$(python3 -c 'import json, sys; d = json.loads(sys.stdin.read()); print(d["name"], d["version"])' <<< "$out" 2> /dev/null)
    ui_msg "$title" "Theme installed: ${name:-$(basename "$1")}." "" "Choose it in Setup > Frontend > FliperOS frontend > HTML themes."
    return 0
  fi
  text=$(python3 -c 'import json, sys; print(json.loads(sys.stdin.read()).get("text", ""))' <<< "$out" 2> /dev/null)
  ui_msg "$title" "$(ui_bad "$(basename "$1") was not installed.")" "" "${text:-It is not a FliperOS theme.}"
  return 1
}

# screen_frontend_engine: o motor do frontend do FliperOS, o classico (pygame)
# ou as telas em HTML; o tema vem depois, na galeria. Status 1: Esc.
screen_frontend_engine() {
  local title="Frontend engine" current choice
  current=$(ui_engine_current)
  UI_HINTS=("A theme made in HTML draws the frontend with the graphics card. You choose the theme next, in a gallery."
    "The frontend as it always was. It is lighter: good for machines with few resources (2 GB of memory or less, an old processor or video card).")
  choice=$(ui_radio "$title" "How the FliperOS frontend is drawn. Classic is lighter: good for machines with few resources. If a theme does not open, the classic one opens." \
    "$current" "web|HTML themes" "pygame|Classic (light)")
  local rc=$?
  UI_HINTS=()
  ((rc == 0)) || return 1
  conf_set ui_engine "$choice"
}

# screen_frontend_theme_copy: um tema (o Esqueleto, o padrao, um seu) vira uma
# pasta nova em ~/themes, para editar pela rede.
screen_frontend_theme_copy() {
  local title="Copy a theme" id name version origin parts active error choice new slug
  local -a entries=()
  while IFS=$'\t' read -r id name version origin parts active error; do
    [[ -n $id && -z $error ]] && entries+=("$id|$name $version")
  done < <(themes_list)
  choice=$(ui_menu "$title" "Which theme to start from? The Esqueleto theme is the smallest one, with every part explained." \
    "esqueleto" "${entries[@]}") || return 0
  new=$(ui_input "$title" "The name of your theme.") || return 0
  slug=$(printf '%s' "$new" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9]\+/-/g; s/^-//; s/-$//' | cut -c1-40)
  if [[ -z $slug || $slug == fliperos ]]; then
    ui_msg "$title" "$(ui_bad "Pick another name.")"
    return 0
  fi
  if python3 "$THEME_TOOL" copy "$choice" "$slug" "$new" > /dev/null 2>&1; then
    ui_msg "$title" "Your theme is in the themes folder, in $slug (network share themes)." "" \
      "Edit its files there; choose it in Frontend themes. How the files work: docs/wiki/Themes.md."
  else
    ui_msg "$title" "$(ui_bad "Could not copy it: there may be a theme named $slug already.")"
  fi
}

# screen_frontend_theme_delete: apaga um tema da pessoa (os da imagem ficam).
screen_frontend_theme_delete() {
  local title="Delete a theme" id name version origin parts active error choice
  local -a entries=()
  while IFS=$'\t' read -r id name version origin parts active error; do
    [[ -n $id && $origin != system ]] && entries+=("$id|$name $version")
  done < <(themes_list)
  if ((${#entries[@]} == 0)); then
    ui_msg "$title" "There are no themes of yours: the ones that come with FliperOS cannot be deleted."
    return 0
  fi
  choice=$(ui_menu "$title" "Which theme to delete? Its folder in themes goes away." "" "${entries[@]}") || return 0
  ui_yesno "$title" "Delete the theme ${choice}?" no || return 0
  if python3 "$THEME_TOOL" remove "$choice" > /dev/null 2>&1; then
    ui_msg "$title" "Deleted."
  else
    ui_msg "$title" "$(ui_bad "Could not delete it.")"
  fi
}

# screen_bootgame: um jogo direto no boot (lib/launcher.sh). O sistema entre
# as pastas com jogos e o arquivo nela; o Esc no jogo abre o menu do
# FliperOS. Os servicos que sobem no boot passam para depois dele
# (lib/services.sh): o jogo chega antes a tela.
screen_bootgame() {
  local title="A game at boot" key dir name exts choice file moved
  local -a entries=() lines ext_list
  local -A dirs=() ext_of=()
  while IFS='|' read -r key dir _ name _ _ exts; do
    entries+=("$key|$name")
    dirs[$key]=$dir
    ext_of[$key]=$exts
  done < <(frontends_systems)
  if ((${#entries[@]} == 0)); then
    ui_msg "$title" "There are no games in ~/roms yet." "" \
      "Copy some (network share, Setup > Games > Downloader) and come back."
    return 0
  fi
  choice=$(UI_STYLE=list ui_menu "$title" "The game opens straight when the computer turns on; leaving it (Esc) opens the FliperOS menu. Which system?" \
    "" "${entries[@]}" "return|Return") || return 0
  [[ $choice == return ]] && return 0
  IFS=';' read -ra ext_list <<< "${ext_of[$choice]}"
  file=$(ui_browse "$title" "Choose the game." "${dirs[$choice]}" file "${ext_list[@]}") || return 0
  if ! bootgame_set "$choice" "$file"; then
    ui_msg "$title" "$(ui_bad "Could not set the game.")" "" "Details in /var/log/fliperos-setup.log."
    return 0
  fi
  ui_info "$title" "Moving the services to after the boot..."
  moved=$(services_minimal)
  lines=("$(bootgame_label) will open when the computer turns on.")
  if [[ -n $moved ]]; then
    lines+=("" "To reach the game sooner, these now start after the boot: ${moved//$'\n'/, }."
      "Change it in Setup > System > Services.")
  fi
  ui_msg "$title" "${lines[@]}"
}

# screen_bootmedia: o boot pela midia (lib/launcher.sh). Um drive, o leitor
# de cartuchos (OSCR) ou Off; sem disco ou cartucho, a tela do frontend pede
# um, e o botao 2 vai para a lista.
screen_bootmedia() {
  local title="Boot from media" current choice
  local -a drives
  mapfile -t drives < <(bootmedia_drives)
  current=off
  [[ $(launcher_current) == physical ]] && { current=$(conf_get boot_media) || current=sr0; }
  choice=$(ui_radio "$title" "The FliperOS frontend opens on the disc in this drive, or the cartridge in the OSCR. With none, the screen asks for one; Button 2 goes to the game list." \
    "$current" "off|Off" "${drives[@]}") || return 0
  if ! bootmedia_set "$choice"; then
    ui_msg "$title" "$(ui_bad "Could not set it.")" "" "Details in /var/log/fliperos-setup.log."
  elif [[ $choice == off ]]; then
    ui_msg "$title" "Boot from media is off: $(launcher_label "$(launcher_current)") starts when the computer turns on."
  else
    ui_msg "$title" "$(bootmedia_label) will be read when the computer turns on."
  fi
}

# ── Game Packages ────────────────────────────────────────────────
# Tres areas: PC Games (os jogos de PC, scripts e emuladores seus,
# lib/customgames.sh), ROMs (os pacotes de ROM, lib/rompacks.sh) e Create
# package, que pergunta de que e o pacote. Os dois tipos de pacote moram na
# mesma pasta, ~/roms/custom-packages.

screen_game_packages() {
  local title="Game Packages" choice last="" n rows
  customgames_packages_migrate
  customgames_packages_dir
  while true; do
    rows=$(rompack_packages)
    n=$(awk -F'|' '$5 == "new" || $5 == "partial"' <<< "$rows" | grep -c .)
    choice=$(UI_BOARD_ENTER=OPEN ui_board "$title" \
      "PC games and ROMs in packages: install them here, or make one to take to another FliperOS." "$last" \
      "pc|PC Games|PC Games|action|PC|PC games, scripts and your own emulators, in groups." \
      "roms|ROMs$( ((n)) && echo " ($n new)")|ROMs|text|$( ((n)) && echo "$n NEW" || echo "PACKAGES")|ROM packages: the games of an emulator with their BIOS, art, memory, saves and cheats." \
      "+create|Create package|Create package|action|NEW ZIP|A package of a PC game or of ROMs." \
      "return|Return|Return|action|BACK|") || return 0
    last=$choice
    case $choice in
      return) return 0 ;;
      pc) screen_custom_games ;;
      roms) screen_rom_packages ;;
      +create)
        choice=$(ui_menu "Create package" "What goes in the package?" pc \
          "pc|A PC game (a game folder, or an installed game)" \
          "rom|ROMs (the games of an emulator or core, with what they use)" "return|Return") || continue
        case $choice in
          pc) screen_custom_create_area ;;
          rom) screen_rom_create ;;
        esac
        last=+create
        ;;
    esac
  done
}

# ── PC Games ─────────────────────────────────────────────────────
# lib/customgames.sh: programas que nao sao ROM, em grupos que os frontends
# mostram como sistemas. Os grupos em azulejos, com quantos jogos cada um
# tem, e duas areas separadas: Install games (os pacotes da pasta deles,
# ~/roms/custom-packages, o grupo perguntado ao instalar) e Create package
# (o pacote vai para essa pasta).

screen_custom_games() {
  local title="PC Games" choice last="" group n
  local -a tiles groups pending
  customgames_packages_migrate
  customgames_packages_dir
  while true; do
    mapfile -t pending < <(customgames_pending_ok)
    mapfile -t groups < <(customgames_groups)
    tiles=()
    for group in "${groups[@]}"; do
      n=$(customgames_count "$group")
      tiles+=("group:$group|$group ($n games)|$group|games|$n,0,$(customgames_group_icon "$group")|The games of $group.")
    done
    n=${#pending[@]}
    tiles+=("+group|Add a group|Add group|action|+ GROUP|A group is a system in the frontends (PC games...)."
      "+install|Install games$( ((n)) && echo " ($n new)")|Install games|text|$( ((n)) && echo "$n NEW" || echo "PACKAGES")|The packages waiting to be installed."
      "+create|Create package|Create package|action|NEW ZIP|A GAME.fliperos-customgame.zip from a game folder."
      "+squash|Packed game folders|Packed|action|FOLDERS|Game folders kept in one compressed file (squashfs)."
      "+wine|Windows settings|Windows|action|WINE|PortProton, Wine and Wine Staging settings of every Windows game."
      "return|Return|Return|action|BACK|")
    choice=$(UI_BOARD_ENTER=OPEN ui_board "$title" \
      "Games that are not a ROM, in groups. The frontends show each group as a system." \
      "$last" "${tiles[@]}") || return 0
    last=$choice
    case $choice in
      return) return 0 ;;
      +group)
        group=$(screen_custom_group_new) || continue
        last=group:$group
        screen_custom_group "$group"
        ;;
      +install) screen_custom_install_area ;;
      +create) screen_custom_create_area ;;
      +squash) screen_squash_games ;;
      +wine) screen_wine_settings ;;
      group:*) screen_custom_group "${choice#group:}" ;;
    esac
  done
}

# screen_custom_group_new: pede o nome de um grupo novo, cria a pasta e o
# imprime. Status 1: desistiu.
screen_custom_group_new() {
  local title="Custom games" group
  while true; do
    group=$(ui_input "$title" "Name of the new group (e.g. PC games). It is a system in the frontends.") || return 1
    customgames_valid_name "$group" && break
    ui_msg "$title" "The name cannot be empty, start with a dot or have / or |."
  done
  mkdir -p "$CUSTOM_GAMES_DIR/$group" && chown "$FLIPEROS_USER:" "$CUSTOM_GAMES_DIR" "$CUSTOM_GAMES_DIR/$group" 2> /dev/null
  printf '%s\n' "$group"
}

# screen_custom_group_pick TEXTO [PADRAO]: um grupo que existe ou um novo;
# imprime o nome. Sem PADRAO, o ultimo grupo usado. Status 1: desistiu.
screen_custom_group_pick() {
  local title="Custom games" choice g default
  local -a groups entries=()
  mapfile -t groups < <(customgames_groups)
  ((${#groups[@]})) || { screen_custom_group_new; return; }
  for g in "${groups[@]}"; do entries+=("$g|$g"); done
  entries+=("+new|New group")
  default=${2:-$(customgames_last_group)}
  choice=$(UI_STYLE=list ui_menu "$title" "$1" "${default:-${groups[0]}}" "${entries[@]}") || return 1
  [[ $choice == +new ]] && { screen_custom_group_new; return; }
  printf '%s\n' "$choice"
}

# screen_custom_group GRUPO: os jogos do grupo em azulejos (a imagem de
# cada um), um jogo pelo comando e apagar o grupo. Os pacotes ficam nas
# areas Install games e Create package.
screen_custom_group() {
  local group=$1 title="Custom games: $1" choice last="" name label short snap
  local -a tiles names
  while true; do
    [[ -d $CUSTOM_GAMES_DIR/$group ]] || return 0
    mapfile -t names < <(customgames_list | awk -F'|' -v g="$group" '$1 == g { print $2 }')
    tiles=("+command|Add by its command|By command|action|+ GAME|A game or program opened by a command line (no package).")
    for name in "${names[@]}"; do
      label=$(customgames_kind_label "$group" "$name")
      snap=$(customgames_snap "$group" "$name") || snap=""
      short=${label/Windows/Win}
      tiles+=("game:$name|$name ($label)|$name|image|$snap;${short/Command/Cmd}|$name: $label.")
    done
    tiles+=("+icon|Group icon|Group icon|action|PICK|The drawing of $group in the Setup, the web panel and the frontend ribbon."
      "+logo|Group logo|Group logo|action|$(customgames_group_logo "$group" && echo SET || echo PICK)|The one-colour logo of $group on the marquee and in the ribbon."
      "+rename|Rename group|Rename|action|RENAME|Another name for $group; its games go with it."
      "+delete|Delete group|Delete group|action|DELETE|Delete $group and its games."
      "return|Return|Return|action|BACK|")
    choice=$(UI_BOARD_ENTER=OPEN ui_board "$title" "${#names[@]} games in $group, a system in the frontends." "$last" \
      "${tiles[@]}") || return 0
    last=$choice
    case $choice in
      return) return 0 ;;
      +icon) screen_custom_group_icon "$group" ;;
      +logo) screen_custom_group_logo "$group" ;;
      +rename)
        screen_custom_group_rename "$group" && group=$CUSTOM_GROUP_RENAMED title="Custom games: $CUSTOM_GROUP_RENAMED"
        ;;
      +command) screen_custom_game_edit "" "" "$group" ;;
      +delete) screen_custom_group_delete "$group" && return 0 ;;
      game:*) screen_custom_game "$group" "${choice#game:}" ;;
    esac
  done
}

# screen_custom_group_icon GRUPO: o desenho do grupo, num carrossel com cada
# um (o valor e o nome do icone, que o carrossel desenha). "none": o padrao.
screen_custom_group_icon() {
  local group=$1 title="Group icon" choice current entry
  local -a entries=("none|No icon (the default)")
  current=$(customgames_group_icon "$group")
  for entry in "${CUSTOM_GAMES_ICONS[@]}"; do entries+=("$entry"); done
  choice=$(ui_menu "$title" "The drawing of $group: its tile here and in the web panel, and in the frontend's ribbon." \
    "${current:-none}" "${entries[@]}") || return 0
  [[ $choice == none ]] && choice=""
  customgames_group_icon_set "$group" "$choice"
}

# screen_custom_group_logo GRUPO: o logotipo de uma cor so do grupo (o do
# marquee e o da tira do frontend, como o dos sistemas): um dos que o FliperOS
# ja tem, ou o desenho de uma imagem da pessoa (o painel web a sobe pelo
# navegador; aqui, o caminho dela).
screen_custom_group_logo() {
  local group=$1 title="Group logo" choice key file rc
  local -a entries=("list|One of the logos we have" "file|An image of mine") logos
  customgames_group_logo "$group" && entries+=("none|Remove the logo")
  entries+=("return|Return")
  choice=$(ui_menu "$title" "The one-colour logo of $group on the marquee and in the frontend's ribbon, like the logos of the systems." \
    list "${entries[@]}") || return 0
  case $choice in
    list)
      mapfile -t logos < <(customgames_logo_list | awk -F'\t' '{ print $1 "|" $2 }')
      if ((${#logos[@]} == 0)); then
        ui_msg "$title" "This system has no list of logos."
        return 0
      fi
      key=$(UI_STYLE=list ui_menu "$title" "Pick the logo of $group." "${logos[0]%%|*}" "${logos[@]}") || return 0
      customgames_group_logo_set "$group" "system:$key" || ui_msg "$title" "That logo could not be used."
      ;;
    file)
      file=$(ui_input "$title" "Path of the image (PNG, JPG, WebP...). Only its drawing is used, in one colour: a dark logo on white or one with a transparent background works.") ||
        return 0
      [[ $file == "~/"* ]] && file=$(dirname "$ROMS_DIR")/${file#"~/"}
      customgames_group_logo_set "$group" "$file"
      rc=$?
      ((rc == 2)) && ui_msg "$title" "There is no image at $file."
      ((rc == 1)) && ui_msg "$title" "That image has no drawing to use as a logo, or it could not be read."
      ;;
    none) customgames_group_logo_set "$group" "" ;;
  esac
  return 0
}

# screen_custom_group_rename GRUPO: pede outro nome e renomeia o grupo (a
# pasta, as midias, os jogos instalados e o que vai com o nome); o nome novo
# fica em CUSTOM_GROUP_RENAMED. Status 1: desistiu ou nao deu.
screen_custom_group_rename() {
  local group=$1 title="Rename group" new rc
  while true; do
    new=$(ui_input "$title" "New name for $group. Its games, pictures and settings go with it." "$group") || return 1
    [[ $new == "$group" ]] && return 1
    customgames_valid_name "$new" && break
    ui_msg "$title" "The name cannot be empty, start with a dot or have / or |."
  done
  ui_info "$title" "Renaming $group to $new..."
  customgames_group_rename "$group" "$new"
  rc=$?
  case $rc in
    0) screen_custom_games_refresh ;;
    3) ui_msg "$title" "There is already a group called $new." ;;
    4) ui_msg "$title" "The folder ~/games/$new already has something in it." ;;
    *) ui_msg "$title" "$group could not be renamed: close its games and try again." ;;
  esac
  ((rc == 0)) || return 1
  CUSTOM_GROUP_RENAMED=$new
}

# screen_custom_group_delete GRUPO: pergunta e apaga o grupo inteiro
# (customgames_group_delete): o que vai junto (as pastas dos jogos, os
# pacotes da pasta dele, outros arquivos) e dito antes. Status 1: desistiu
# ou nao deu.
screen_custom_group_delete() {
  local group=$1 title="Delete group" info games folders packages others other text choice keep="" both=""
  info=$(customgames_group_info "$group")
  games=$(sed -n 's/^games=//p' <<< "$info")
  folders=$(sed -n 's/^folders=//p' <<< "$info")
  packages=$(sed -n 's/^packages=//p' <<< "$info")
  others=$(sed -n 's/^others=//p' <<< "$info")
  other=$(sed -n 's/^other=//p' <<< "$info")
  text="Delete the group $group and its $games game$( ((games == 1)) || echo s)?"
  ((others)) && text+=" Also deleted from its folder: $other$( ((others > 5)) && echo " and $((others - 5)) more")."
  if ((folders || packages)); then
    ((folders)) && keep="the game folders" both="the game folders"
    ((packages)) && keep+="${keep:+ and }the packages (moved to $(folders_shown_path "$CUSTOM_GAMES_PACKAGES"))" both+="${both:+ and }the packages"
    choice=$(ui_menu "$title" "$text" keep "keep|Delete it, keep $keep" "wipe|Delete it with $both" "return|Cancel") ||
      return 1
    [[ $choice == return ]] && return 1
    if [[ $choice == wipe ]]; then choice=all; else choice=""; fi
  else
    ui_yesno "$title" "$text" no || return 1
    choice=""
  fi
  if ! run_with_progress "Deleting $group" "" customgames_group_delete "$group" "$choice"; then
    screen_custom_games_refresh
    return 1
  fi
  screen_custom_games_refresh
  return 0
}

# screen_custom_game GRUPO NOME: o que fazer com um jogo.
screen_custom_game() {
  local group=$1 name=$2 title="$2" platform choice
  local -a entries=()
  platform=$(customgames_platform "$group" "$name")
  case $platform in
    windows) entries+=("info|Information and video mode" "wine|Windows settings" "+package|Make a package of it") ;;
    native) entries+=("info|Information and video mode" "+package|Make a package of it") ;;
    command) entries+=("edit|Edit name and command" "info|Information and video mode") ;;
  esac
  entries+=("delete|Delete" "return|Return")
  choice=$(ui_menu "$title" "$name: $(customgames_kind_label "$group" "$name"), in $group." info "${entries[@]}") ||
    return 0
  case $choice in
    edit) screen_custom_game_edit "$group" "$name" ;;
    info) screen_custom_game_info "$group" "$name" ;;
    wine) screen_wine_settings "$(customgames_cfg "$group" "$name")" ;;
    +package) screen_custom_package_create "$group" "$name" ;;
    delete)
      if [[ $platform == windows || $platform == native ]]; then
        choice=$(ui_menu "$title" "Delete $name from $group?" keep \
          "keep|Delete it from the list, keep the game folder" \
          "folder|Delete it and its game folder (what it saved too)" "return|Cancel") || return 0
        [[ $choice == return ]] && return 0
        [[ $choice == keep ]] && choice=""
        customgames_delete "$group" "$name" "$choice" ||
          ui_msg "$title" "$(ui_bad "Could not delete the game folder.")" "Close the game and try again."
      else
        ui_yesno "$title" "Delete \"$name\" from $group?" no || return 0
        customgames_delete "$group" "$name"
      fi
      screen_custom_games_refresh
      ;;
  esac
}

# screen_custom_install_area: a area Install games, os pacotes da pasta
# deles (~/roms/custom-packages): os novos para instalar (o grupo
# perguntado), os que mudaram desde a instalacao, os ja instalados (com o
# grupo: instalar de novo ou apagar o zip) e os que nao servem (o motivo).
screen_custom_install_area() {
  local title="Install games" choice last="" zip g name platform state why codes row n
  local -a entries rows problems
  while true; do
    mapfile -t rows < <(customgames_pending)
    entries=()
    n=0
    for row in "${rows[@]}"; do
      IFS='|' read -r zip g name platform state why codes <<< "$row"
      case $state in
        new) entries+=("$zip|$name (${platform^} game)") && ((n++)) ;;
        update) entries+=("$zip|$name (${platform^}, newer than the one in $g)") && ((n++)) ;;
        installed) entries+=("$zip|$name (installed in $g)") ;;
        *) entries+=("$zip|$(basename "$zip") (cannot install)") ;;
      esac
    done
    ((n > 1)) && entries+=("+all|Install all new ($n)")
    entries+=("return|Return")
    choice=$(UI_STYLE=list ui_menu "$title" \
      "Put GAME.fliperos-customgame.zip in $(folders_shown_path "$CUSTOM_GAMES_PACKAGES") (the network share \\\\fliperos\\roms\\custom-packages), or make one in Create package." \
      "$last" "${entries[@]}") || return 0
    last=$choice
    case $choice in
      return) return 0 ;;
      +all) screen_custom_install_all ;;
      *)
        row=$(printf '%s\n' "${rows[@]}" | awk -F'|' -v z="$choice" '$1 == z' | head -n 1)
        IFS='|' read -r zip g name platform state why codes <<< "$row"
        case $state in
          new)
            g=$(screen_custom_group_pick "Which group for $name? Each group is a system in the frontends.") || continue
            screen_custom_install "$zip" "$g"
            ;;
          update) screen_custom_install "$zip" "$g" ;;
          installed) screen_custom_package_installed "$zip" "$name" "$g" ;;
          *)
            # Cada problema numa linha (o que falta, o que sobra, o cfg).
            mapfile -t problems < <(printf '%s\n' "$why" | sed 's/; /\n/g' | sed 's/^/  - /')
            ui_msg "$title" "$(ui_bad "$(basename "$zip") cannot be installed:")" "${problems[@]}"
            choice=$(ui_menu "$title" "Fix the package and put it back, or delete $(basename "$zip")." keep \
              "keep|Keep it" "delpkg|Delete the file") || continue
            [[ $choice == delpkg ]] && customgames_package_delete "$zip"
            ;;
        esac
        ;;
    esac
  done
}

# screen_custom_package_installed ZIP NOME GRUPO: um pacote ja instalado:
# instalar de novo (por cima) ou apagar o zip (o jogo fica).
screen_custom_package_installed() {
  local zip=$1 name=$2 group=$3 title="Install games" choice
  choice=$(ui_menu "$title" "$name is installed in $group from $(basename "$zip")." return \
    "reinstall|Install it again (what it saved in its folder is lost)" \
    "delpkg|Delete the package (the game stays installed)" "return|Return") || return 0
  case $choice in
    reinstall) screen_custom_install "$zip" "$group" ;;
    delpkg)
      ui_yesno "$title" "Delete $(basename "$zip")? $name stays installed in $group." no || return 0
      customgames_package_delete "$zip" || ui_msg "$title" "$(ui_bad "Could not delete $(basename "$zip").")"
      ;;
  esac
}

# card_field CHAVE INFO: o valor de CHAVE= nas linhas de INFO (o primeiro).
card_field() {
  sed -n "s/^$1=//p" <<< "$2" | head -n 1
}

# screen_custom_card ZIP GRUPO INFO TEXTO: o card do jogo (ui_package) antes de
# instalar, com a imagem e o logotipo que o pacote traz; TEXTO e a pergunta no
# modo texto. Status 0: instalar.
screen_custom_card() {
  local zip=$1 group=$2 info=$3 text=$4 art platform c rc
  local -a fields
  platform=$(card_field platform "$info")
  art=$(mktemp -d) || art=""
  [[ -n $art ]] && mapfile -t -O 0 fields < <(customgames_tool inspect --art "$art" "$zip" 2> /dev/null |
    sed -n 's/^\(art=\|gamelogo=\)/\1/p')
  fields+=("kind=custom" "color=orange" "name=$(card_field name "$info")" "system=${platform^} game"
    "logo=${platform}"$'\x1d'"${platform/windows/microsoft windows}")
  [[ -n $(card_field year "$info") ]] && fields+=("row=Year|$(card_field year "$info")")
  [[ -n $(card_field developer "$info") ]] && fields+=("row=By|$(card_field developer "$info")")
  [[ -n $(card_field players "$info") ]] && fields+=("row=Players|$(card_field players "$info")")
  fields+=("row=Size|$(package_size_text "$(card_field bytes "$info")")" "row=Group|$group")
  for c in $(card_field controls "$info" | tr ',' ' '); do
    case $c in
      joy8 | joy4 | joy2) fields+=("tag=Joystick|cyan") ;;
      twin) fields+=("tag=Twin stick|cyan") ;;
      lightgun) fields+=("tag=Light gun|orange") ;;
      spinner) fields+=("tag=Dial|purple") ;;
      analog) fields+=("tag=Analog|purple") ;;
      *) fields+=("tag=$c|purple") ;;
    esac
  done
  [[ -n $(card_field category "$info") ]] && fields+=("tag=$(card_field category "$info")|pink")
  ui_package "Install games" "$text" "${fields[@]}"
  rc=$?
  [[ -n $art ]] && rm -rf "$art"
  return "$rc"
}

# screen_custom_install ZIP GRUPO [noask|nopre]: confere, pergunta e instala
# um pacote (ja existindo o jogo, pergunta se troca) e, no fim, pergunta se
# o zip sai. Com noask, nao pergunta antes nem depois (o "instalar todos"
# pergunta uma vez no fim); com nopre, so depois (o Create package ja
# perguntou). Status 1: nao instalou.
screen_custom_install() {
  local zip=$1 group=$2 title="Install games" info name platform bytes replace="" rc
  info=$(customgames_tool inspect "$zip" 2>&1) || {
    ui_msg "$title" "$(ui_bad "$(basename "$zip") is not a FliperOS game package.")" "" "$info"
    return 1
  }
  name=$(sed -n 's/^name=//p' <<< "$info")
  platform=$(sed -n 's/^platform=//p' <<< "$info")
  bytes=$(sed -n 's/^bytes=//p' <<< "$info")
  # Um jogo do Windows: o PortProton antes (so na primeira vez).
  if [[ $platform == windows ]] && ! screen_portproton_need; then
    ui_yesno "$title" "Install $name without PortProton? It will open with the system's Wine, if there is one." no ||
      return 1
  fi
  if [[ -e $(customgames_file "$group" "$name") || -e $(customgames_cfg "$group" "$name") ]]; then
    ui_yesno "$title" "$name is already in $group. Install the package over it? What the game saved in its folder is lost." no ||
      return 1
    replace=replace
  elif [[ -z ${3:-} ]]; then
    screen_custom_card "$zip" "$group" "$info" "Install $name (${platform^} game, $((bytes / 1048576)) MB) in $group?" ||
      return 1
  fi
  run_with_progress "Adding $name" "" customgames_install "$zip" "$group" $replace
  rc=$?
  screen_custom_games_refresh
  ((rc == 0)) || return 1
  if [[ ${3:-} != noask ]]; then
    if ! customgames_package_in_folder "$zip"; then
      # Um pacote de fora da pasta deles (o duplo clique no desktop): o arquivo
      # fica onde esta, so se avisa que o jogo entrou.
      ui_msg "$title" "$name is installed in $group." "" "It is in Games in the desktop menu and in the frontends."
    elif ui_yesno "$title" "$name is installed in $group. Delete the package $(basename "$zip")? Keep it to install the game again or copy it to another FliperOS." no; then
      customgames_package_delete "$zip" || ui_msg "$title" "$(ui_bad "Could not delete $(basename "$zip").")"
    fi
  fi
  return 0
}

# screen_custom_join PARTE: um pacote que veio em partes (GAME.fliperos-customgame.zip.001, .002...)
# volta a ser o zip, na pasta dos pacotes (customgames_join), com o andamento na tela; a PARTE e
# qualquer uma delas. Pergunta antes de trocar um zip que ja esta la. O zip fica em CG_JOINED.
# Status 1: nao deu (a tela diz o motivo: uma parte que falta, partes de tamanhos diferentes...).
screen_custom_join() {
  local part=$1 title="Install games" info out base count rc msg replace=""
  CG_JOINED=""
  info=$(customgames_tool parts "$part" 2>&1)
  rc=$?
  base=$(sed -n 's/^base=//p' <<< "$info")
  out=$(sed -n 's/^out=//p' <<< "$info")
  count=$(sed -n 's/^count=//p' <<< "$info")
  if ((rc != 0)); then
    msg=$(sed -n 's/^problem|//p' <<< "$info" | head -n 3)
    ui_msg "$title" "$(ui_bad "$(basename "$part") is not a complete package.")" "" "${msg:-$info}"
    return 1
  fi
  if [[ -e $out ]]; then
    ui_yesno "$title" "$base is already in $(folders_shown_path "$CUSTOM_GAMES_PACKAGES"). Join the $count parts over it?" no || return 1
    replace=replace
  fi
  run_with_progress "Joining $count parts" "$base" customgames_join "$part" $replace || return 1
  [[ -f $out ]] || return 1
  CG_JOINED=$out
}

# screen_install_packages ZIP...: os pacotes que o duplo clique no desktop abriu
# (config/applications/fliperos-customgame-install.desktop, fliperos-setup
# --install-package). Um so: o grupo (o do jogo, se ja esta instalado, ou o
# ultimo usado) e a mesma instalacao do Install games. Varios: um grupo para
# todos, e no fim, se os da pasta dos pacotes saem. Uma parte de um pacote em partes
# (qualquer uma, .001 ou .003; de jogo de PC ou de ROM) conta como o pacote: as partes se
# juntam antes (uma vez por pacote, mesmo com varias escolhidas) e o zip entra como qualquer
# outro. Status 1: nada foi instalado.
screen_install_packages() {
  local title="Install games" zip info name group default total ok=0 out seen j roms=0
  local -a zips=() installed=() joined=()
  for zip in "$@"; do
    if customgames_is_part "$zip"; then
      [[ -f $zip ]] || continue
      out=$(customgames_tool parts "$zip" 2> /dev/null | sed -n 's/^out=//p')
      seen=""
      for j in "${joined[@]}"; do
        [[ -n $out && $j == "$out" ]] && seen=1
      done
      [[ -n $seen ]] && continue
      screen_custom_join "$zip" || return 1
      joined+=("$out")
      zip=$CG_JOINED
    fi
    # Um tema (NOME.fliperos-theme.zip, docs/wiki/Themes.md): vai para
    # ~/themes pelo config/fliperos-theme; o zip escolhido fica onde estava.
    if [[ ${zip,,} == *.fliperos-theme.zip ]]; then
      [[ -f $zip ]] && screen_theme_install "$(realpath -- "$zip")" && ((roms++))
      continue
    fi
    # Um pacote de ROM (TITULO.fliperos-EMULADOR.zip): o instalador dele, que
    # nao tem grupo (cada arquivo volta ao lugar de onde saiu).
    if rompack_is_package "$zip"; then
      [[ -f $zip ]] && screen_rom_install "$(realpath -- "$zip")" && ((roms++))
      continue
    fi
    [[ -f $zip ]] && zips+=("$(realpath -- "$zip")")
  done
  total=${#zips[@]}
  ((total == 0 && roms > 0)) && return 0
  if ((total == 0)); then
    ui_msg "$title" "$(ui_bad "There is no package to install.")" "" "Double-click a GAME.fliperos-customgame.zip, a TITLE.fliperos-EMULATOR.zip of ROMs or any part of one (.zip.001, .002...)."
    return 1
  fi
  for zip in "${zips[@]}"; do
    if ! info=$(customgames_tool inspect "$zip" 2>&1); then
      ui_msg "$title" "$(ui_bad "$(basename "$zip") is not a FliperOS game package.")" "" "$info"
      return 1
    fi
  done
  if ((total == 1)); then
    zip=${zips[0]}
    name=$(sed -n 's/^name=//p' <<< "$info")
    default=$(customgames_installed_group "$name")
    group=$(screen_custom_group_pick "Which group for $name? Each group is a system in the frontends." "$default") || return 1
    screen_custom_install "$zip" "$group"
    return
  fi
  group=$(screen_custom_group_pick "Install the $total packages in which group?") || return 1
  for zip in "${zips[@]}"; do
    if screen_custom_install "$zip" "$group" noask; then
      ((ok++))
      customgames_package_in_folder "$zip" && installed+=("$zip")
    fi
  done
  ((ok)) || { ui_msg "$title" "No package was installed."; return 1; }
  if ((${#installed[@]})) &&
    ui_yesno "$title" "$ok of $total packages installed. Delete the ${#installed[@]} from $(folders_shown_path "$CUSTOM_GAMES_PACKAGES")?" no; then
    for zip in "${installed[@]}"; do
      customgames_package_delete "$zip"
    done
  else
    ui_msg "$title" "$ok of $total packages installed in $group."
  fi
  return 0
}

# screen_custom_install_all: os pacotes novos num grupo so (perguntado uma
# vez) e os que mudaram no grupo deles, um depois do outro; no fim, se os
# zips instalados saem.
screen_custom_install_all() {
  local title="Install all" row zip g state group done=0 total
  local -a rows installed=()
  mapfile -t rows < <(customgames_pending_ok)
  total=${#rows[@]}
  ((total)) || return 0
  group=$(screen_custom_group_pick "Install the $total new packages in which group?") || return 0
  for row in "${rows[@]}"; do
    IFS='|' read -r zip g _ _ state _ <<< "$row"
    [[ $state == update ]] || g=$group
    if screen_custom_install "$zip" "$g" noask; then
      ((done++))
      installed+=("$zip")
    fi
  done
  ((done)) || { ui_msg "$title" "No package was installed."; return 0; }
  if ui_yesno "$title" "$done of $total packages installed. Delete the $done installed packages from $(folders_shown_path "$CUSTOM_GAMES_PACKAGES")?" no; then
    for zip in "${installed[@]}"; do
      customgames_package_delete "$zip"
    done
  fi
}

# screen_custom_create_area: a area Create package: de uma pasta de jogo,
# ou de um jogo ja instalado (com o que ele tem agora). O zip vai para
# ~/roms/custom-packages e aparece no Install games.
screen_custom_create_area() {
  local title="Create package" choice group name
  local -a entries
  while true; do
    choice=$(ui_menu "$title" "A GAME.fliperos-customgame.zip in $(folders_shown_path "$CUSTOM_GAMES_PACKAGES"), to install here or on another FliperOS." \
      fromfolder "fromfolder|From a game folder" "fromgame|From an installed game" "return|Return") || return 0
    case $choice in
      return) return 0 ;;
      fromfolder) screen_custom_package_create "" ;;
      fromgame)
        entries=()
        while IFS='|' read -r group name _; do
          case $(customgames_platform "$group" "$name") in
            windows | native) entries+=("$group/$name|$name ($group)") ;;
          esac
        done < <(customgames_list)
        if ((${#entries[@]} == 0)); then
          ui_msg "$title" "No Windows or Linux game is installed yet: make the first package from its folder."
          continue
        fi
        choice=$(UI_STYLE=list ui_menu "$title" "Which game? The package takes what it has now (settings, art, controller map)." \
          "" "${entries[@]}" "return|Return") || continue
        [[ $choice == return ]] && continue
        screen_custom_package_create "${choice%%/*}" "${choice#*/}"
        ;;
    esac
  done
}

# ── ROMs: os pacotes de ROM ──────────────────────────────────────
# lib/rompacks.sh: TITULO.fliperos-EMULADOR.zip na pasta dos pacotes, para
# instalar (cada arquivo volta ao mesmo lugar da home) ou apagar.

screen_rom_packages() {
  local title="ROMs" choice last="" zip ptitle label games state bytes why row
  local -a rows entries
  while true; do
    mapfile -t rows < <(rompack_packages)
    entries=()
    for row in "${rows[@]}"; do
      IFS='|' read -r zip ptitle label games state bytes why <<< "$row"
      case $state in
        new) entries+=("$zip|$ptitle ($label, $games games)") ;;
        partial) entries+=("$zip|$ptitle ($label, $games games, partly installed)") ;;
        installed) entries+=("$zip|$ptitle ($label, installed)") ;;
        # Em partes (.zip.001, .002...): ZIP e a primeira; juntar vem antes de instalar.
        parts) entries+=("$zip|$ptitle (${label:+$label, }$( ((games)) && echo "$games games, ")in parts)") ;;
        *) entries+=("$zip|$(basename "$zip") (cannot install)") ;;
      esac
    done
    entries+=("return|Return")
    choice=$(UI_STYLE=list ui_menu "$title" \
      "Put TITLE.fliperos-EMULATOR.zip in $(folders_shown_path "$CUSTOM_GAMES_PACKAGES") (the network share \\\\fliperos\\roms\\custom-packages), or make one in Create package." \
      "$last" "${entries[@]}") || return 0
    last=$choice
    [[ $choice == return ]] && return 0
    row=$(printf '%s\n' "${rows[@]}" | awk -F'|' -v z="$choice" '$1 == z' | head -n 1)
    IFS='|' read -r zip ptitle label games state bytes why <<< "$row"
    if [[ $state == bad ]]; then
      ui_msg "$title" "$(ui_bad "$(basename "$zip") cannot be installed:")" "  - $why"
      ui_yesno "$title" "Delete $(basename "$zip")?" no && customgames_package_delete "$zip"
      continue
    fi
    if [[ $state == parts ]]; then
      [[ -n $why ]] && { ui_msg "$title" "$(ui_bad "$ptitle is not complete:")" "  - $why"; continue; }
      ui_yesno "$title" "$ptitle came in parts ($((bytes / 1048576)) MB). Join them into one package and install it?" yes &&
        screen_custom_join "$zip" && screen_rom_install "$CG_JOINED"
      continue
    fi
    choice=$(ui_menu "$title" "$ptitle: $games games of $label, $((bytes / 1048576)) MB." install \
      "install|Install$([[ $state == installed ]] && echo " again")" "delpkg|Delete the package (installed games stay)" \
      "return|Return") || continue
    case $choice in
      install) screen_rom_install "$zip" ;;
      delpkg)
        ui_yesno "$title" "Delete $(basename "$zip")? The games it installed stay." no &&
          { customgames_package_delete "$zip" || ui_msg "$title" "$(ui_bad "Could not delete $(basename "$zip").")"; }
        ;;
    esac
  done
}

# screen_rom_install ZIP [noask]: confere, pergunta e instala. Um arquivo que
# ja esta no gabinete com outro conteudo (o save, a memoria, uma ROM de outra
# versao) so e trocado se a pessoa disser. No fim, se o zip da pasta dos
# pacotes sai. Status 1: nao instalou.
screen_rom_install() {
  local zip=$1 title="ROMs" info ptitle label games fresh differ bytes replace="" group art rc
  ui_info "$title" "Checking $(basename "$zip")..." > /dev/tty 2>&1 || true
  # As imagens dos jogos para o card (ui_package): numa pasta que some no fim.
  art=$(mktemp -d) || art=""
  info=$(rompack_tool inspect --compare ${art:+--art "$art"} "$zip" 2>&1)
  rc=$?
  if ((rc)); then
    [[ -n $art ]] && rm -rf "$art"
    ui_msg "$title" "$(ui_bad "$(basename "$zip") is not a FliperOS ROM package.")" "" "$info"
    return 1
  fi
  screen_rom_install_run "$zip" "$info"
  rc=$?
  [[ -n $art ]] && rm -rf "$art"
  return "$rc"
}

# package_size_text BYTES: o tamanho de um pacote no card (180 MB, 1.4 GB).
package_size_text() {
  awk -v b="${1:-0}" 'BEGIN { if (b >= 1e9) printf "%.1f GB\n", b / 1e9; else if (b >= 1e6) printf "%.0f MB\n", b / 1e6; else printf "%.0f KB\n", b / 1e3 }'
}

# rompack_card_fields INFO: os campos do card (ui_package) de um pacote de ROM, do
# fliperos-rompack inspect --compare --art: o nome, o emulador, as imagens, os
# numeros e o que vem no pacote, um por linha.
rompack_card_fields() {
  local info=$1 kinds k n same differ group
  printf '%s\n' "kind=rom" "color=cyan" "name=$(sed -n 's/^title=//p' <<< "$info")" \
    "system=$(sed -n 's/^label=//p' <<< "$info")"
  sed -n 's/^\(logo=\|art=\)/\1/p' <<< "$info"
  same=$(sed -n 's/^same=//p' <<< "$info")
  differ=$(sed -n 's/^differ=//p' <<< "$info")
  group=$(sed -n 's/^group=//p' <<< "$info")
  printf '%s\n' "row=Games|$(sed -n 's/^games=//p' <<< "$info")" \
    "row=Size|$(package_size_text "$(sed -n 's/^bytes=//p' <<< "$info")")" \
    "row=New|$(sed -n 's/^new=//p' <<< "$info") files" "row=Already here|${same:-0}"
  ((${differ:-0})) && printf '%s\n' "row=Different|$differ"
  [[ -n $group ]] && printf '%s\n' "row=Group|$group"
  kinds=$(sed -n 's/^kinds=//p' <<< "$info")
  for k in ${kinds//,/ }; do
    n=${k%%:*}
    case $n in
      roms) echo "tag=ROMs|cyan" ;;
      bios) echo "tag=BIOS|purple" ;;
      media) echo "tag=Art|pink" ;;
      nvram) echo "tag=Memory|orange" ;;
      save) echo "tag=Saves|green" ;;
      cheats) echo "tag=Cheats|yellow" ;;
      config) echo "tag=Settings|gray" ;;
    esac
  done
}

# screen_rom_install_run ZIP INFO: o resto do screen_rom_install, com o que o
# inspect disse.
screen_rom_install_run() {
  local zip=$1 info=$2 title="ROMs" ptitle label games fresh differ bytes replace="" group
  local -a fields
  ptitle=$(sed -n 's/^title=//p' <<< "$info")
  label=$(sed -n 's/^label=//p' <<< "$info")
  games=$(sed -n 's/^games=//p' <<< "$info")
  fresh=$(sed -n 's/^new=//p' <<< "$info")
  differ=$(sed -n 's/^differ=//p' <<< "$info")
  bytes=$(sed -n 's/^bytes=//p' <<< "$info")
  group=$(sed -n 's/^group=//p' <<< "$info")
  if ((fresh == 0 && differ == 0)) && [[ -z $group ]]; then
    ui_msg "$title" "Everything in $ptitle is already on this cabinet."
    return 0
  fi
  mapfile -t fields < <(rompack_card_fields "$info")
  ui_package "$title" "Install $ptitle? $games games of $label: $fresh new files ($((bytes / 1048576)) MB in the package)." \
    "${fields[@]}" || return 1
  if ((differ)); then
    ui_yesno "$title" "$differ files of the package are already here with other contents (a save, the memory or a ROM of another version). Replace them with the ones in the package? No keeps yours." no &&
      replace=replace
  fi
  run_with_progress "Adding $ptitle" "" rompack_install "$zip" $replace || return 1
  [[ -n $group ]] && screen_custom_games_refresh
  if customgames_package_in_folder "$zip"; then
    if ui_yesno "$title" "$ptitle is installed. Delete the package $(basename "$zip")? Keep it to take the games to another FliperOS." no; then
      customgames_package_delete "$zip" || ui_msg "$title" "$(ui_bad "Could not delete $(basename "$zip").")"
    fi
  else
    ui_msg "$title" "$ptitle is installed." "" "The games are in the frontends, in $label."
  fi
  return 0
}

# screen_rom_create: Create package > ROMs: o emulador ou core, os jogos
# (marcados numa lista), o que vai junto e o titulo. O zip,
# TITULO.fliperos-EMULADOR.zip, vai para a pasta dos pacotes.
screen_rom_create() {
  local title="Create package: ROMs" target choice picked kinds ptitle list rc out entries_n i replace="" group="" logo=""
  local -a targets entries games kindrows logos
  mapfile -t targets < <(rompack_targets | awk -F'|' '{ print $1 "|" $2 " (" $3 " games)" }')
  if ((${#targets[@]} == 0)); then
    ui_msg "$title" "No emulator or core has games in ~/roms yet."
    return 0
  fi
  target=$(UI_STYLE=list ui_menu "$title" "The games of which emulator or core?" "" "${targets[@]}" "return|Return") || return 0
  [[ $target == return ]] && return 0
  ui_info "$title" "Reading the games..." > /dev/tty 2>&1 || true
  mapfile -t games < <(rompack_games "$target")
  # NOME|BYTES|SUBPASTA: o FBNeo tem uma subpasta por sistema (nes/, megadriv/).
  local -a names sizes subs folders folder_rows
  local name size sub folder=all n_loose=0 n
  for i in "${!games[@]}"; do
    IFS='|' read -r name size sub <<< "${games[i]}"
    names[i]=$name sizes[i]=${size:-0} subs[i]=$sub
    [[ -n $sub ]] || n_loose=$((n_loose + 1))
  done
  # Agrupado por pasta: com jogos em subpastas, primeiro a pasta (ou todos).
  mapfile -t folders < <(printf '%s\n' "${subs[@]}" | grep -v '^$' | sort -fu)
  if ((${#folders[@]})); then
    folder_rows=()
    for sub in "${folders[@]}"; do
      n=0
      for i in "${!subs[@]}"; do [[ ${subs[i]} == "$sub" ]] && n=$((n + 1)); done
      folder_rows+=("d:$sub|$sub/ ($n games)")
    done
    ((n_loose)) && folder_rows+=("loose|Outside the folders ($n_loose games)")
    folder=$(UI_STYLE=list ui_menu "$title" "The games are grouped by folder. Which folder?" "" \
      "all|All the games (${#games[@]})" "${folder_rows[@]}" "return|Return") || return 0
    [[ $folder == return ]] && return 0
  fi
  # O valor de cada linha e o numero dela (um nome pode ter virgula, e a
  # lista de marcados volta separada por virgula).
  entries=()
  for i in "${!games[@]}"; do
    case $folder in
      all) ;;
      loose) [[ -z ${subs[i]} ]] || continue ;;
      *) [[ ${subs[i]} == "${folder#d:}" ]] || continue ;;
    esac
    entries+=("$i|${subs[i]:+${subs[i]}/}${names[i]} ($((sizes[i] / 1048576)) MB)")
  done
  entries_n=${#entries[@]}
  ((entries_n)) || { ui_msg "$title" "This emulator has no games in its folders."; return 0; }
  picked=$(ui_checklist "$title" "Mark the games that go in the package ($entries_n games)." "" "${entries[@]}") || return 0
  [[ -n $picked ]] || { ui_msg "$title" "No game was marked."; return 0; }
  mapfile -t kindrows < <(rompack_kinds "$target")
  kinds=$(ui_checklist "$title" "What goes with the ROMs? Each type of art is its own line." \
    "$(printf '%s\n' "${kindrows[@]}" | cut -d'|' -f1 | paste -sd,)" "${kindrows[@]}") || return 0
  while true; do
    ptitle=$(ui_input "$title" "Title of the package (e.g. FightingGames): the file is TITLE.fliperos-$target.zip.") || return 0
    ptitle=$(sed -E 's#[/\\:*?"<>|]##g; s/^[ .]+//; s/[ .]+$//' <<< "$ptitle")
    [[ -n $ptitle ]] && break
  done
  # O grupo proprio: nos frontends, um sistema com estes jogos e o logotipo de
  # sistema escolhido (tambem no gabinete que instalar o pacote).
  if ui_yesno "$title" "Make a group of its own with these games? In the frontends it is a system with the system logo you choose. The ROMs stay in the emulator folder." no; then
    while true; do
      group=$(ui_input "$title" "Name of the group (the system in the frontends)." "$ptitle") || { group=""; break; }
      customgames_valid_name "$group" && break
    done
    if [[ -n $group ]]; then
      mapfile -t logos < <(customgames_logo_list | awk -F'\t' '{ print $1 "|" $2 }')
      logo=$(UI_STYLE=list ui_menu "$title" "The logo of $group in the frontends and on the marquee." none \
        "none|No logo (the group name)" "${logos[@]}") || logo=none
      [[ $logo == none ]] && logo=""
    fi
  fi
  out="$ptitle.fliperos-$target.zip"
  if [[ -e $CUSTOM_GAMES_PACKAGES/$out ]]; then
    ui_yesno "$title" "$out is already in $(folders_shown_path "$CUSTOM_GAMES_PACKAGES"). Make it again over it?" no || return 0
    replace=replace
  fi
  list=$(mktemp)
  for i in ${picked//,/ }; do
    [[ $i =~ ^[0-9]+$ && -n ${names[i]:-} ]] && printf '%s\n' "${names[i]}"
  done > "$list"
  run_with_progress "Making $out" "" rompack_create "$target" "$ptitle" "$kinds" "$list" "$replace" "$group" "$logo"
  rc=$?
  rm -f "$list"
  ((rc == 0)) || return 1
  [[ -n $group ]] && screen_custom_games_refresh
  ui_msg "$title" "$out is ready in $(folders_shown_path "$CUSTOM_GAMES_PACKAGES").${group:+ The group $group is in the frontends.}" "" \
    "Copy it to another FliperOS (the network share \\\\fliperos\\roms\\custom-packages) and install it in Game Packages > ROMs."
}

# ── As informacoes de um jogo: video, categoria, controles ──
# Os seletores do filtro de ROMs (lib/romclean.sh): a mesma lista de
# controles e os desenhos de jogadores e botoes.

# screen_custom_pick_mode NOME ATUAL: imprime o modo (240p, 240p hack, 480i
# ou LARGURAxALTURA@HZ). Status 1: Esc.
screen_custom_pick_mode() {
  local title="Video mode" choice current=${2:-640x480@60} screen
  # A tela que o jogo ve (o /LxA; o 240p hack de antes e 240p com 640x480) fica: ela e o Game screen.
  screen=$(customgames_screen_of "$current")
  current=${current%%/*}
  case $(customgames_mode_label "$current") in
    240p) choice=240p ;;
    480i) choice=480i ;;
    *) choice=custom ;;
  esac
  choice=$(ui_radio "$title" "Video mode of $1: the resolution and refresh rate it opens in (the screen the game sees is the next step)." "$choice" \
    "240p|240p (640x240)" \
    "480i|480i (640x480, interlaced on a 15 kHz monitor)" \
    "custom|Other (width x height @ Hz)") || return 1
  if [[ $choice == custom ]]; then
    while true; do
      choice=$(ui_input "$title" "Video mode as WIDTHxHEIGHT@HZ (e.g. 320x240@60, 384x224@59.6)." \
        "$([[ $(customgames_mode_label "$current") == "$current" ]] && printf '%s' "$current")") || return 1
      [[ $choice != */* ]] && customgames_mode "$choice" > /dev/null && break
      ui_msg "$title" "Invalid mode: $choice" "" "Use WIDTHxHEIGHT@HZ, e.g. 320x240@60."
    done
  fi
  choice=$(customgames_mode "$choice") || return 1
  printf '%s\n' "$choice${screen:+/$screen}"
}

# screen_custom_pick_screen NOME MODO: a tela que o jogo ve (o /LxA do modo):
# a do modo, uma da lista ou outra. Imprime o modo com ela. Status 1: Esc.
screen_custom_pick_screen() {
  local title="Game screen" game=${1:-the game} mode=${2:-640x480@60} base now choice value
  base=${mode%%/*}
  now=$(customgames_screen_of "$mode")
  choice=${now:-none}
  [[ -n $now && " $CUSTOM_GAMES_SCREENS " != *" $now "* ]] && choice=custom
  local -a options=("none|The mode's own (${base%@*})")
  for value in $CUSTOM_GAMES_SCREENS; do options+=("$value|$value"); done
  options+=("custom|Other (width x height)")
  choice=$(ui_radio "$title" "The screen $game sees: the tube stays in its video mode and a bigger screen is scaled down into it. For games that only open at one size (640x480, 800x600...). The old 240p hack is 240p with 640x480." \
    "$choice" "${options[@]}") || return 1
  if [[ $choice == custom ]]; then
    while true; do
      choice=$(ui_input "$title" "The screen as WIDTHxHEIGHT (e.g. 1600x1200)." "$now") || return 1
      [[ $choice =~ ^[1-9][0-9]{1,3}x[1-9][0-9]{1,3}$ ]] && break
      ui_msg "$title" "Invalid screen: $choice" "" "Use WIDTHxHEIGHT, e.g. 800x600."
    done
  fi
  [[ $choice == none ]] && { printf '%s\n' "$base"; return 0; }
  printf '%s/%s\n' "$base" "$choice"
}

# screen_wine_settings [CFG]: as configuracoes avancadas dos jogos do Windows
# (PortProton, Wine e Wine Staging; as WINE_OPTIONS do fliperos-customgame).
# Sem CFG, as gerais (o fliperos.conf); com CFG, as de um jogo ou de um pacote
# a criar (um cfg de rascunho), em que Default segue a geral.
screen_wine_settings() {
  local cfg=${1:-} title="Windows settings" choice last="" what a b c d key value shown text rc runner=portproton
  local -a opts entries options
  local -A kinds labels neutrals globals games choices versions_label
  local versions
  while true; do
    opts=() entries=() kinds=() labels=() neutrals=() globals=() games=() choices=() versions_label=() versions=""
    while IFS='|' read -r what a b c d; do
      case $what in
        opt) opts+=("$a") kinds[$a]=$b labels[$a]=$c neutrals[$a]=$d ;;
        choice) choices[$a]+="$b|$c"$'\n' ;;
        version) versions+="$a|$b"$'\n' versions_label[$a]=$b ;;
        global) globals[$a]=$b ;;
        game) games[$a]=$b ;;
        runner) runner=$a ;;
      esac
    done < <(customgames_tool wine-options --lines ${cfg:+--cfg "$cfg"} 2>> "${FLIPEROS_LOG:-/dev/null}")
    ((${#opts[@]})) || { ui_msg "$title" "The Windows settings could not be read (details in the log)."; return 0; }
    for key in "${opts[@]}"; do
      [[ $key == wine_version && -n $cfg && $runner != portproton ]] && continue
      if [[ -n $cfg ]]; then value=${games[$key]:-} else value=${globals[$key]:-}; fi
      shown=$(screen_wine_value_label "$key" "$value")
      if [[ -z $value ]]; then
        if [[ -n $cfg && -n ${globals[$key]:-} ]]; then
          shown="Default ($(screen_wine_value_label "$key" "${globals[$key]}"))"
        else
          shown=$([[ -n $cfg ]] && echo Default || echo Automatic)
        fi
      fi
      entries+=("$key|${labels[$key]}: $shown")
    done
    entries+=("return|Return")
    choice=$(UI_STYLE=list ui_menu "$title" \
      "$(if [[ -n $cfg ]]; then echo "What this game changes from the general Windows settings (Default follows them)."; else echo "The settings of every Windows game (PortProton, Wine and Wine Staging). A game or package can change any of them. They count the next time a game opens."; fi)" \
      "$last" "${entries[@]}") || return 0
    last=$choice
    [[ $choice == return ]] && return 0
    key=$choice
    if [[ -n $cfg ]]; then value=${games[$key]:-} else value=${globals[$key]:-}; fi
    case ${kinds[$key]} in
      choice | version | fps)
        options=()
        [[ -n $cfg ]] && options+=("default|Default (follows the general one)")
        [[ -z $cfg ]] && options+=("default|Automatic")
        if [[ ${kinds[$key]} == version ]]; then text=$versions; else text=${choices[$key]}; fi
        while IFS= read -r a; do
          [[ -n $a ]] || continue
          # O neutro (auto, off, 0) nas gerais e o proprio Automatic.
          [[ -z $cfg && ${a%%|*} == "${neutrals[$key]}" ]] && continue
          options+=("$a")
        done <<< "$text"
        [[ ${kinds[$key]} == fps ]] && options+=("other|Other number")
        value=$(UI_STYLE=list ui_radio "$title" "${labels[$key]}: $(screen_wine_hint "$key")" "${value:-default}" "${options[@]}") ||
          continue
        if [[ $value == other ]]; then
          value=$(ui_input "$title" "FPS limit, 10 to 360 (0: no limit)." "${games[$key]:-${globals[$key]:-}}") || continue
        fi
        [[ $value == default ]] && value=""
        ;;
      *)
        value=$(ui_input "$title" "${labels[$key]}: $(screen_wine_hint "$key") Empty: $([[ -n $cfg ]] && echo "follows the general one" || echo "none")." \
          "$value" long) || continue
        ;;
    esac
    if [[ -n $cfg ]]; then
      text=$(customgames_tool wine-set --cfg "$cfg" "$key=$value" 2>> "${FLIPEROS_LOG:-/dev/null}")
    else
      text=$(customgames_tool wine-set --global "$key=$value" 2>> "${FLIPEROS_LOG:-/dev/null}")
    fi
    rc=$?
    ((rc == 0)) || ui_msg "$title" "$(ui_bad "Not saved:")" "${text:-see the log}"
  done
}

# screen_wine_value_label CHAVE VALOR: o valor como a tela o mostra.
screen_wine_value_label() {
  case $1:$2 in
    *:) echo "" ;;
    wine_renderer:vulkan) echo "Vulkan (DXVK, VKD3D)" ;;
    wine_renderer:opengl) echo "OpenGL (WineD3D)" ;;
    wine_fps:0) echo "No limit" ;;
    wine_vsync:off) echo "Off (screen's Hz)" ;;
    wine_winver:xp) echo "Windows XP" ;;
    wine_winver:auto | wine_renderer:auto | wine_sync:auto | wine_laa:auto | wine_vsync:auto) echo "Automatic" ;;
    wine_winver:*) echo "Windows $2" ;;
    *:on) echo "On" ;;
    *:off) echo "Off" ;;
    *) echo "$2" ;;
  esac
}

# screen_wine_hint CHAVE: o que a opcao faz, em uma frase.
screen_wine_hint() {
  case $1 in
    wine_renderer) echo "Vulkan (DXVK and VKD3D) is faster on cards that have it; OpenGL (WineD3D) works on every card." ;;
    wine_version) echo "Which PortProton Wine or Proton runs the game (downloaded before it opens)." ;;
    wine_sync) echo "Fsync and Esync make many games faster; turn them off if a game freezes." ;;
    wine_fps) echo "Caps the frames per second of DXVK and VKD3D." ;;
    wine_vsync) echo "Off: the game does not wait for the screen and is capped at its Hz (games stuck at 30 fps)." ;;
    wine_winver) echo "The Windows the game sees; old games may want XP or 7." ;;
    wine_laa) echo "Lets a 32-bit game use up to 4 GB of memory." ;;
    wine_desktop) echo "The game runs inside a Wine desktop of the screen's size." ;;
    wine_dlls) echo "DLL=n, b, n,b, b,n or d, separated by ; (e.g. d3d9,dinput8=n,b)." ;;
    wine_args) echo "What goes after the .exe, as in a Windows shortcut." ;;
    wine_env) echo "NAME=value separated by ; (PortProton, Wine, DXVK, VKD3D and video driver variables)." ;;
  esac
}


# screen_custom_pick_crop NOME ATUAL: o "16:9 crop" (1 ou 0, imprime) com a
# explicacao dele. Status 1: Esc.
screen_custom_pick_crop() {
  local answer
  answer=$(ui_radio "16:9 crop" "$(customgames_crop_description)" "$([[ ${2:-} == 1 ]] && echo on || echo off)" \
    "off|Off (the game opens in the normal screen)" \
    "on|On (the game gets a 16:9 screen, the tube shows its middle in 4:3)") || return 1
  [[ $answer == on ]] && echo 1 || echo 0
}

# screen_custom_pick_runner NOME ATUAL: imprime o que roda o jogo do Windows
# (portproton, wine ou wine-staging). Status 1: Esc.
screen_custom_pick_runner() {
  ui_radio "Runner" "What runs $1: if the game does not open or runs badly in one, try another." "${2:-portproton}" \
    "portproton|PortProton (default, made for games)" \
    "wine|Wine" \
    "wine-staging|Wine Staging (newest Wine)"
}

# screen_custom_pick_category ATUAL: o genero e depois a categoria do
# catver.ini ("Shooter / Gallery"). Status 1: Esc.
screen_custom_pick_category() {
  local title="Category" genre sub g
  local -a entries=() subs=() genres
  IFS='|' read -ra genres <<< "$CUSTOM_GAMES_GENRES"
  for g in "${genres[@]}"; do entries+=("$g|$g"); done
  genre=$(UI_STYLE=list ui_radio "$title" "The kind of game, as in MAME's catver.ini (the frontend filters by it)." \
    "${1%% / *}" "${entries[@]}") || return 1
  mapfile -t subs < <(customgames_subgenres "$genre")
  ((${#subs[@]})) || { printf '%s\n' "$genre"; return 0; }
  entries=()
  for sub in "${subs[@]}"; do entries+=("$sub|${sub#"$genre / "}"); done
  UI_STYLE=list ui_radio "$title" "$genre: which one?" "$1" "${entries[@]}"
}

# screen_custom_pick_controls ATUAIS: os controles (joy8,trackball...).
screen_custom_pick_controls() {
  local -a options
  mapfile -t options < <(romclean_options controls)
  UI_STYLE=controls ui_checklist "Controls" "Mark the controls the game uses." "$1" "${options[@]}"
}

# screen_custom_pick_year ATUAL: o ano do jogo (quatro digitos) ou nada.
# Status 1: Esc.
screen_custom_pick_year() {
  local value
  while true; do
    value=$(ui_input "Year" "The year the game came out, four digits (the frontend shows it next to the name). Empty: none." "${1:-}") ||
      return 1
    [[ -z $value || $value =~ ^(19|20)[0-9]{2}$ ]] && break
    ui_msg "Year" "$(ui_bad "Four digits, from 1900 to 2099.")"
  done
  printf '%s\n' "$value"
}

# screen_custom_pick_developer ATUAL: quem fez o jogo (ate 80 letras) ou nada.
# Status 1: Esc.
screen_custom_pick_developer() {
  local value
  while true; do
    value=$(ui_input "Developer" "Who made the game (the frontend shows it next to the year). Empty: none." "${1:-}") || return 1
    ((${#value} <= 80)) && break
    ui_msg "Developer" "$(ui_bad "At most 80 characters.")"
  done
  printf '%s\n' "$value"
}

# screen_custom_pick_count players|buttons ATUAL
screen_custom_pick_count() {
  local -a options=()
  local n low=1 style=people what=players
  [[ $1 == buttons ]] && low=0 style=dots what=buttons
  for ((n = low; n <= 8; n++)); do
    if [[ $1 == buttons ]]; then
      options+=("$n|$n button$( ((n != 1)) && echo s)")
    else
      options+=("$n|$n player$( ((n != 1)) && echo s)")
    fi
  done
  UI_STYLE=$style ui_radio "${what^}" "How many $what the game has." "${2:-$low}" "${options[@]}"
}

# screen_custom_game_info GRUPO NOME: o modo de video e o que o frontend
# mostra e filtra (categoria, ano, desenvolvedora, controles, botoes,
# jogadores), no cfg.
screen_custom_game_info() {
  local group=$1 name=$2 title="$2" cfg choice last="" value
  cfg=$(customgames_cfg "$group" "$name")
  [[ -f $cfg ]] || { ui_msg "$title" "$name was made by hand: edit its script."; return 0; }
  while true; do
    choice=$(ui_menu "$title" "What the frontend shows and filters, and the video mode." "$last" \
      "mode|Video mode: $(customgames_mode_label "$(customgames_cfg_field "$cfg" mode)")" \
      "screen|Game screen: $(value=$(customgames_screen_of "$(customgames_cfg_field "$cfg" mode)"); echo "${value:-same as the mode}")" \
      "crop|16:9 crop: $([[ $(customgames_cfg_field "$cfg" crop169) == 1 ]] && echo on || echo off)" \
      "category|Category: $(customgames_cfg_field "$cfg" category)" \
      "year|Year: $(customgames_cfg_field "$cfg" year)" \
      "developer|Developer: $(customgames_cfg_field "$cfg" developer)" \
      "controls|Controls: $(customgames_cfg_field "$cfg" controls)" \
      "buttons|Buttons: $(customgames_cfg_field "$cfg" buttons)" \
      "players|Players: $(customgames_cfg_field "$cfg" players)" \
      "return|Return") || break
    last=$choice
    case $choice in
      return) break ;;
      mode)
        value=$(screen_custom_pick_mode "$name" "$(customgames_cfg_field "$cfg" mode)") || continue
        customgames_cfg_set "$cfg" mode "$value" && customgames_entry "$group" "$name"
        ;;
      screen)
        value=$(screen_custom_pick_screen "$name" "$(customgames_cfg_field "$cfg" mode)") || continue
        customgames_cfg_set "$cfg" mode "$value" && customgames_entry "$group" "$name"
        ;;
      crop)
        value=$(screen_custom_pick_crop "$name" "$(customgames_cfg_field "$cfg" crop169)") || continue
        customgames_cfg_set "$cfg" crop169 "$([[ $value == 1 ]] && echo 1)"
        ;;
      category) value=$(screen_custom_pick_category "$(customgames_cfg_field "$cfg" category)") && customgames_cfg_set "$cfg" category "$value" ;;
      controls) value=$(screen_custom_pick_controls "$(customgames_cfg_field "$cfg" controls)") && customgames_cfg_set "$cfg" controls "$value" ;;
      year) value=$(screen_custom_pick_year "$(customgames_cfg_field "$cfg" year)") && customgames_cfg_set "$cfg" year "$value" ;;
      developer) value=$(screen_custom_pick_developer "$(customgames_cfg_field "$cfg" developer)") && customgames_cfg_set "$cfg" developer "$value" ;;
      buttons | players) value=$(screen_custom_pick_count "$choice" "$(customgames_cfg_field "$cfg" "$choice")") && customgames_cfg_set "$cfg" "$choice" "$value" ;;
    esac
  done
  screen_custom_games_refresh
}

# ── O PortProton ──

# screen_portproton_need: o PortProton antes do primeiro jogo do Windows
# (criar ou instalar um pacote): pergunta, confere a internet e instala.
# Status 1: nao ficou instalado.
screen_portproton_need() {
  local title="PortProton"
  portproton_installed && return 0
  ui_yesno "$title" "Windows games run in PortProton (Wine and Proton made for games), not installed yet. Download it now? About 3 GB, in ~/PortProton." yes ||
    return 1
  screen_need_internet "PortProton" || return 1
  run_with_progress "Getting PortProton" "" portproton_run_install || return 1
  portproton_installed
}

# screen_portproton_ppdb EXE: o Wine que roda o jogo, gravado no EXE.ppdb
# pelo PortProton (o caminho fica em PORTPROTON_PPDB; vazio se ele nao o
# gravou). Status 1: Esc.
screen_portproton_ppdb() {
  local exe=$1 title="PortProton" choice value label
  local -a entries=()
  PORTPROTON_PPDB=""
  while IFS='|' read -r value label; do
    [[ -n $value ]] && entries+=("$value|$label")
  done < <("$CUSTOM_GAMES_PORTPROTON" versions 2>> "${FLIPEROS_LOG:-/dev/null}")
  ((${#entries[@]})) || entries=("PROTON_LG|Proton LG (PortProton's default)")
  choice=$(UI_STYLE=list ui_radio "$title" \
    "Which Wine runs $(basename "$exe")? Keep the first one; try another only if the game fails with it." \
    "${entries[0]%%|*}" "${entries[@]}") || return 1
  ui_info "$title" "Writing the PortProton settings of $(basename "$exe")..."
  "$CUSTOM_GAMES_PORTPROTON" edit-db "$exe" "PW_WINE_USE=$choice" >> "${FLIPEROS_LOG:-/dev/null}" 2>&1
  [[ -f $exe.ppdb ]] && PORTPROTON_PPDB=$exe.ppdb
  return 0
}

# ── Criar um pacote ──
# O assistente de Create package: o nome, Windows ou Linux, a pasta, o .exe
# (o PortProton) ou o comando, a imagem, o video, o texto, o modo e as
# informacoes, num JOGO.fliperos-customgame.zip em ~/roms/custom/GRUPO. Cada
# seletor de arquivo abre na pasta do ultimo arquivo escolhido (guardada
# para a proxima vez tambem, customgames_last_dir).

# customgames_browse TEXTO dir|file [EXT...]: o ui_browse do assistente, a
# partir da ultima pasta.
customgames_browse() {
  local path
  path=$(ui_browse "Create package" "$1" "$(customgames_last_dir)" "${@:2}") || return 1
  customgames_last_dir_set "$path"
  printf '%s\n' "$path"
}

# screen_custom_package_create GRUPO [NOME]: o assistente; com NOME, o
# pacote de um jogo ja instalado (comeca com o que ele tem).
screen_custom_package_create() {
  local group=$1 from=${2:-} title="Create package" name="" platform=native folder="" exe="" cmd="" snap="" video=""
  local text="" text_string="" mode=640x480@60 category="" controls="" buttons="" players="" key="" ppdb="" cfg choice
  local year="" developer="" logo="" icon="" joystick=0 crop=0
  local out base value rel runner=portproton
  local -a args
  if [[ -n $from ]]; then
    cfg=$(customgames_cfg "$group" "$from")
    name=$from
    platform=$(customgames_cfg_field "$cfg" platform)
    folder=$(customgames_cfg_field "$cfg" folder)
    exe=$(customgames_cfg_field "$cfg" exe)
    runner=$(customgames_cfg_field "$cfg" runner)
    runner=${runner:-portproton}
    cmd=$(customgames_cfg_field "$cfg" command)
    mode=$(customgames_cfg_field "$cfg" mode)
    [[ $(customgames_cfg_field "$cfg" crop169) == 1 ]] && crop=1
    category=$(customgames_cfg_field "$cfg" category)
    controls=$(customgames_cfg_field "$cfg" controls)
    buttons=$(customgames_cfg_field "$cfg" buttons)
    players=$(customgames_cfg_field "$cfg" players)
    year=$(customgames_cfg_field "$cfg" year)
    developer=$(customgames_cfg_field "$cfg" developer)
    [[ -f ${cfg%.cfg}.key ]] && key=${cfg%.cfg}.key
    [[ -n $exe && -f $folder/$exe.ppdb ]] && ppdb=$folder/$exe.ppdb
    snap=$(customgames_snap "$group" "$from") || snap=""
    for value in $(customgames_media_exts preview); do
      [[ -f $CUSTOM_GAMES_MEDIA/preview/custom/$group/$from.$value ]] && video=$CUSTOM_GAMES_MEDIA/preview/custom/$group/$from.$value
    done
    [[ -f $CUSTOM_GAMES_MEDIA/texto/custom/$group/$from.txt ]] && text=$CUSTOM_GAMES_MEDIA/texto/custom/$group/$from.txt
    # O logotipo (png, jpg ou webp) do jogo instalado.
    for value in $(customgames_media_exts logo); do
      [[ -f $CUSTOM_GAMES_MEDIA/logo/custom/$group/$from.$value ]] && logo=$CUSTOM_GAMES_MEDIA/logo/custom/$group/$from.$value
    done
    # O icone do jogo no desktop (png, jpg, webp ou ico) do jogo instalado.
    for value in $(customgames_media_exts icon); do
      [[ -f $CUSTOM_GAMES_MEDIA/icon/custom/$group/$from.$value ]] && icon=$CUSTOM_GAMES_MEDIA/icon/custom/$group/$from.$value
    done
    # As de exemplo nao vao no pacote: quem instala ganha as suas.
    for value in snap video text logo; do
      customgames_media_sample "${!value}" && printf -v "$value" '%s' ""
    done
  else
    # 1. O nome.
    while true; do
      name=$(ui_input "$title" "Name of the game, as the frontend shows it." "$name") || return 0
      customgames_valid_name "$name" && break
      ui_msg "$title" "The name cannot be empty, start with a dot or have / or |."
    done
    # 2. Windows ou Linux.
    platform=$(ui_radio "$title" "Is $name a Windows game (a .exe) or a Linux one?" windows \
      "windows|Windows (.exe)" "native|Linux (a program or a command)") || return 0
    # 3. A pasta do jogo.
    folder=$(customgames_browse "Open the folder of $name (everything the game needs), then Use this folder." dir) ||
      return 0
    # O que veio com a pasta, na estrutura do pacote (o zip aberto, ou
    # JOGO.jpg, JOGO.mp4, JOGO.txt, JOGO.key e JOGO.ppdb ao lado dela): a
    # pasta do jogo de dentro, e a arte ja preenchida no passo 5.
    customgames_found "$folder"
    folder=$CG_FOUND_FOLDER snap=$CG_FOUND_SNAP video=$CG_FOUND_VIDEO text=$CG_FOUND_TEXT key=$CG_FOUND_KEY
    year=$CG_FOUND_YEAR developer=$CG_FOUND_DEVELOPER logo=$CG_FOUND_LOGO icon=$CG_FOUND_ICON
    [[ $CG_FOUND_CROP169 == 1 ]] && crop=1
    # 4. O que abre o jogo (o .exe do JOGO.cfg, se veio um).
    if [[ $platform == windows ]]; then
      exe=$CG_FOUND_EXE
      while [[ -z $exe ]]; do
        exe=$(customgames_browse "The .exe that opens $name, inside its folder." file .exe .bat) || return 0
        [[ $exe == "$folder"/* ]] && break
        ui_msg "$title" "$(ui_bad "The .exe must be inside the game folder:")" "$folder"
        exe=""
      done
      exe=${exe#"$folder"/}
      # O que roda o jogo (runner= no cfg): o PortProton, o Wine ou o Wine
      # Staging (o do JOGO.cfg, se veio um).
      runner=${CG_FOUND_RUNNER:-$runner}
      runner=$(screen_custom_pick_runner "$name" "$runner") || return 0
      # As configuracoes do PortProton do jogo (o Wine dele) no .ppdb: o
      # JOGO.ppdb que veio com a pasta, ou feito agora. So com o PortProton.
      if [[ $runner != portproton ]]; then
        ppdb=""
      elif [[ -n $CG_FOUND_PPDB ]]; then
        ppdb=$CG_FOUND_PPDB
      elif screen_portproton_need; then
        screen_portproton_ppdb "$folder/$exe" || return 0
        ppdb=$PORTPROTON_PPDB
      else
        ui_msg "$title" "Without PortProton the package goes without a .ppdb:" \
          "the FliperOS that installs it runs the game with PortProton's defaults."
      fi
    else
      while true; do
        cmd=$(ui_input "$title" "Command that opens $name, run inside its folder (e.g. ./game.x86_64 -fullscreen)." \
          "$cmd" long "Browse" "Pick the program in the game folder")
        case $? in
          0) customgames_valid_command "$cmd" && break ;;
          3)
            value=$(ui_browse "$title" "The program that opens $name." "$folder" file) || continue
            [[ $value == "$folder"/* ]] || { ui_msg "$title" "$(ui_bad "Pick a file inside the game folder.")"; continue; }
            rel=${value#"$folder"/}
            cmd="./${rel// /\\ }"
            continue
            ;;
          *) return 0 ;;
        esac
        ui_msg "$title" "The command cannot be empty."
      done
    fi
  fi
  # 5. A imagem, o logotipo, o icone do desktop, o video e o texto (todos opcionais).
  while true; do
    choice=$(ui_menu "$title" "Picture, logo, icon, video and text of $name (optional: without them the game gets samples, and the icon is the picture)." next \
      "snap|Picture: ${snap:+$(basename "$snap")}${snap:-none}" \
      "logo|Logo: ${logo:+$(basename "$logo")}${logo:-none}" \
      "icon|Icon: ${icon:+$(basename "$icon")}${icon:-none}" \
      "video|Video: ${video:+$(basename "$video")}${video:-none}" \
      "text|Text: $([[ -n $text_string ]] && echo typed || echo "${text:+$(basename "$text")}${text:-none}")" \
      "next|Next") || return 0
    case $choice in
      next) break ;;
      snap) value=$(customgames_browse "A picture of $name (.png, .jpg, .webp)." file .png .jpg .jpeg .webp .gif) && snap=$value ;;
      logo) value=$(customgames_browse "The logo of $name (.png with a transparent background, .jpg or .webp)." file .png .jpg .jpeg .webp) && logo=$value ;;
      icon)
        # O icone do jogo no menu do desktop (Games); sem ele vale a imagem.
        choice=$(ui_menu "$title" "The icon of $name in the desktop menu (Games). Without one, the picture is the icon." file \
          "file|Pick an image" "none|No icon (use the picture)") || continue
        case $choice in
          file) value=$(customgames_browse "The icon of $name (.png, .jpg, .webp or .ico)." file .png .jpg .jpeg .webp .ico) && icon=$value ;;
          none) icon="" ;;
        esac
        ;;
      video) value=$(customgames_browse "A video of $name (.mp4, .mkv, .webm)." file .mp4 .mkv .webm .avi .mov .flv) && video=$value ;;
      text)
        choice=$(ui_menu "$title" "The text the frontend shows about $name." file "file|Pick a .txt file" "type|Type it" \
          "none|No text") || continue
        case $choice in
          file) value=$(customgames_browse "The text of $name (.txt)." file .txt) && text=$value text_string="" ;;
          type) value=$(ui_input "$title" "About $name, in a few words." "$text_string" long) && text_string=$value text="" ;;
          none) text="" text_string="" ;;
        esac
        ;;
    esac
  done
  # 6 e 7. O modo e as informacoes.
  mode=$(screen_custom_pick_mode "$name" "$mode") || return 0
  mode=$(screen_custom_pick_screen "$name" "$mode") || return 0
  crop=$(screen_custom_pick_crop "$name" "$crop") || return 0
  category=$(screen_custom_pick_category "$category") || category=""
  controls=$(screen_custom_pick_controls "$controls") || controls=""
  buttons=$(screen_custom_pick_count buttons "$buttons") || buttons=""
  players=$(screen_custom_pick_count players "$players") || players=""
  year=$(screen_custom_pick_year "$year") || year=""
  developer=$(screen_custom_pick_developer "$developer") || developer=""
  # O joystick: um jogo que ja o aceita vai com um .key vazio (sem mapa do
  # controle para o teclado, e o menu na tela nao pergunta por um). Com um .key
  # (o da pasta, ou o do jogo instalado) nao pergunta: o pacote leva esse.
  joystick=0
  if [[ -z $key ]] && ui_yesno "$title" "Does $name already work with the joystick? If so, the package gets an empty .key: no controller-to-keyboard map, and the on-screen menu does not ask for one." no; then
    joystick=1
  fi
  # 8. O pacote, na pasta dos pacotes (aparece no Install games).
  out=$(customgames_package_out "$name")
  if [[ -e $out ]]; then
    ui_yesno "$title" "$(basename "$out") already exists in $(folders_shown_path "$CUSTOM_GAMES_PACKAGES"). Replace it?" no || return 0
  fi
  args=(--out "$out" --name "$name" --platform "$platform" --folder "$folder" --mode "$mode")
  [[ $platform == windows ]] && args+=(--exe "$exe" --runner "$runner") || args+=(--command "$cmd")
  for value in category controls buttons players year developer snap logo icon video text key ppdb; do
    [[ -n ${!value} ]] && args+=("--$value" "${!value}")
  done
  [[ -n $text_string ]] && args+=(--text-string "$text_string")
  ((joystick)) && args+=(--joystick)
  [[ $crop == 1 ]] && args+=(--crop169)
  # As configuracoes avancadas do Windows do pacote (as do jogo instalado, se e dele), num cfg de rascunho.
  if [[ $platform == windows ]]; then
    value=$(mktemp)
    printf 'platform=windows\nrunner=%s\n' "$runner" > "$value"
    [[ -n $from ]] && customgames_wine_opts "$cfg" | tr '|' '\n' >> "$value"
    if ui_yesno "$title" "Change the advanced Windows settings of $name (renderer, sync, FPS, Windows version...)? Without it the game follows the general ones of the FliperOS that installs it." no; then
      screen_wine_settings "$value"
    fi
    args+=(--wine-opts "$(customgames_wine_opts "$value")")
    rm -f "$value"
  fi
  run_with_progress "Packing $name" "" customgames_pack_run "${args[@]}" || return 0
  if [[ -n $from ]]; then
    ui_msg "$title" "$name is packed:" "  $(basename "$out")" "in $(folders_shown_path "$CUSTOM_GAMES_PACKAGES")" "" \
      "Copy it to another FliperOS and install it there, in Install games."
    return 0
  fi
  ui_yesno "$title" "$(basename "$out") is ready in $(folders_shown_path "$CUSTOM_GAMES_PACKAGES"). Install $name here now? The game folder is copied to ~/games." yes ||
    return 0
  group=$(screen_custom_group_pick "Which group for $name? Each group is a system in the frontends.") || return 0
  screen_custom_install "$out" "$group" nopre
}

# screen_squash_games: as pastas de jogo guardadas em squashfs
# (lib/customgames.sh, squashgames_*): empacotar uma pasta, ou voltar uma
# empacotada a pasta comum. A pasta fica no mesmo lugar: os comandos dos
# jogos nao mudam.
screen_squash_games() {
  local title="Packed game folders" choice last="" folder mounted size start
  local -a entries
  while true; do
    entries=()
    while IFS='|' read -r folder mounted size; do
      if ((mounted)); then
        entries+=("$folder|${folder#"$(dirname "$ROMS_DIR")/"} ($size)")
      else
        entries+=("$folder|${folder#"$(dirname "$ROMS_DIR")/"} ($size, not mounted)")
      fi
    done < <(squashgames_list)
    entries+=("+pack|Pack a game folder" "return|Return")
    choice=$(UI_STYLE=list ui_menu "$title" \
      "A game folder with thousands of files (a PC game in Wine) packed into one compressed file, mounted in the same place: the game runs as before and can still write in its folder." \
      "$last" "${entries[@]}") || return 0
    last=$choice
    case $choice in
      return) return 0 ;;
      +pack)
        start=$(dirname "$ROMS_DIR")
        [[ -d $start/games ]] && start=$start/games
        folder=$(ui_browse "$title" "Open the game folder, then Use this folder." "$start" dir) || continue
        ui_yesno "$title" "Pack $folder into $(basename "$folder").squashfs? The loose files are removed after the packed copy is checked. Close the game first." yes ||
          continue
        if run_with_progress "Packing $(basename "$folder")" "" squashgames_run pack "$folder"; then
          ui_msg "$title" "$(basename "$folder") is packed. The folder stays where it was."
          last=$folder
        fi
        ;;
      *)
        folder=$choice
        ui_yesno "$title" "Unpack $folder back into a normal folder, with what the game saved in it? Close the game first." no ||
          continue
        if run_with_progress "Unpacking $(basename "$folder")" "" squashgames_run unpack "$folder"; then
          ui_msg "$title" "$(basename "$folder") is a normal folder again."
          last=+pack
        fi
        ;;
    esac
  done
}

# screen_custom_game_edit [GRUPO NOME [GRUPO_NOVO]]: uma entrada nova (no
# GRUPO_NOVO, sem perguntar o grupo), ou a NOME do GRUPO.
screen_custom_game_edit() {
  local old_group=${1:-} old_name=${2:-} title="Custom games" group=${3:-} name="" mode="" cmd="" choice file
  if [[ -n $old_name ]]; then
    file=$(customgames_file "$old_group" "$old_name")
    mode=$(customgames_field "$file" mode)
    cmd=$(customgames_field "$file" command)
    name=$old_name
  fi
  # O grupo: um sistema nos frontends.
  if [[ -z $group ]]; then
    group=$(screen_custom_group_pick "Which group? Each group is a system in the frontends." "$old_group") || return 0
  fi
  while true; do
    name=$(ui_input "$title" "Name of the game or program, as the frontend shows it." "$name") || return 0
    customgames_valid_name "$name" && break
    ui_msg "$title" "The name cannot be empty, start with a dot or have / or |."
  done
  while true; do
    cmd=$(ui_input "$title" "Command that opens $name, as you would type it in a terminal (e.g. wine ~/games/pang/pang.exe)." \
      "$cmd" long) || return 0
    customgames_valid_command "$cmd" && break
    ui_msg "$title" "The command cannot be empty."
  done
  # A resolucao: 240p, 480i ou uma escolhida.
  choice=$(screen_custom_pick_mode "$name" "${mode:-640x480@60}") || return 0
  if ! customgames_save "$group" "$name" "$choice" "$cmd" "$old_group" "$old_name"; then
    ui_msg "$title" "$(ui_bad "Could not save $name.")" "" "Details in /var/log/fliperos-setup.log."
    return 0
  fi
  ui_info "$title" "Making a picture, a video, a text and a logo for $name..."
  customgames_media "$group" "$name"
  screen_custom_games_refresh
  # A imagem, o video, o texto e o logotipo de exemplo: onde estao, para
  # trocar pelos de verdade (os frontends os procuram pelo nome).
  ui_msg "$title" "$name is in the group $group." "" "The frontend shows it in the system $group," \
    "with a sample picture, video, text and logo. Replace them with the real ones, same name, in ~/media" \
    "(the network share \\\\fliperos\\media):" \
    "  snap/custom/$group/$name.png (picture)" \
    "  preview/custom/$group/$name.mp4 (video)" \
    "  texto/custom/$group/$name.txt (text)" \
    "  logo/custom/$group/$name.png (logo)" \
    "box and marquee go the same way. Also .jpg or .webp; the video also .mkv or .webm."
}

# screen_custom_games_refresh: os grupos nos frontends (como a pasta nova de
# jogos do Free games).
screen_custom_games_refresh() {
  ui_info "Custom games" "Putting the games in the frontend..."
  frontends_configure "$(launcher_current)"
  # E no menu do desktop (Games > Custom games).
  customgames_desktop
}

# O AmigaVision (config/fliperos-amigavision): a imagem de disco com o launcher e os
# jogos de Amiga dentro. Nao e um frontend: instala-se pela tela do Copperline ou do
# Amiberry (Emulators & Games) e, instalado, e um jogo da lista do emulador.
AMIGAVISION_CMD=${AMIGAVISION_CMD:-/opt/fliperos/bin/fliperos-amigavision}

# amigavision_hint: a descricao do item AmigaVision, com o estado dele.
amigavision_hint() {
  local status
  status=$("$AMIGAVISION_CMD" status 2> /dev/null)
  case $(romclean_value "$status" state) in
    done) echo "Installed: in the list of games, as AmigaVision." ;;
    downloading | stopped) echo "Downloading in the background: $(romclean_value "$status" pct)%." ;;
    unpacking) echo "Unpacking: $(romclean_value "$status" pct)%." ;;
    *) echo "3,000 Amiga games and 600 demos in one image, with its launcher." ;;
  esac
}

# amigavision_start: o download em segundo plano (o torrent no Transmission do
# Downloader); um .7z largado na pasta e extraido ja (eventos de progresso).
amigavision_start() {
  "$AMIGAVISION_CMD" download --background --progress 2>> "$FLIPEROS_LOG"
}

# screen_amigavision EMULADOR ROTULO (Emulators & Games > Copperline ou Amiberry >
# AmigaVision): instalado, onde ele esta; baixando ou extraindo, o andamento (e parar o
# download); senao, o .torrent dele e o download, que segue em segundo plano.
screen_amigavision() {
  local emu=$1 label=$2 title=AmigaVision cmd=$AMIGAVISION_CMD status state line choice
  [[ -x $cmd ]] || return 0
  # O emulador da tela e o dele (o menu da area de trabalho o abre nele).
  "$cmd" emulator "$emu" 2>> "$FLIPEROS_LOG" || true
  while true; do
    status=$("$cmd" status 2> /dev/null)
    state=$(romclean_value "$status" state)
    line=$(romclean_value "$status" line)
    case $state in
      done)
        "$cmd" entries 2>> "$FLIPEROS_LOG"
        ui_msg "$title" "AmigaVision is installed: it is in the list of $label games, as AmigaVision." "" \
          "Its games and demos are inside it, in its own launcher. Its files: $ROMS_DIR/amigavision."
        return 0
        ;;
      downloading | stopped | unpacking)
        if [[ $state == unpacking ]]; then
          choice=$(ui_menu_hints "$title" "Unpacking AmigaVision: $line" "" \
            "watch|Show the progress|It goes on in the background; any key returns." \
            "return|Return|Back to $label.") || return 0
        else
          choice=$(ui_menu_hints "$title" "Downloading AmigaVision in the background: $line" "" \
            "watch|Show the progress|It goes on in the background; any key returns." \
            "cancel|Stop the download|What came stays; starting again goes on from there." \
            "return|Return|Back to $label.") || return 0
        fi
        case $choice in
          watch) screen_amigavision_watch ;;
          cancel)
            ui_yesno "$title" "Stop the AmigaVision download?" no || continue
            "$cmd" cancel >> "$FLIPEROS_LOG" 2>&1
            downloader_service_sync
            return 0
            ;;
          *) return 0 ;;
        esac
        ;;
      *)
        if [[ $state == failed ]]; then
          ui_msg "$title" "$(ui_bad "AmigaVision was not installed.")" "$line"
        fi
        ui_yesno "$title" "$("$cmd" about) Download it now?" yes || return 0
        if ! "$cmd" has-source 2> /dev/null; then
          screen_amigavision_torrent || return 0
        fi
        downloader_service_on
        run_online "AmigaVision" "" amigavision_start || return 0
        if [[ $(romclean_value "$("$cmd" status 2> /dev/null)" state) == done ]]; then
          continue
        fi
        ui_msg "$title" "AmigaVision is downloading in the background (about 9 GB): it goes on with a game open, with the Setup closed and after a restart." "" \
          "When it ends it is unpacked, and it appears in the list of $label games. Its progress: here, in $label > AmigaVision."
        return 0
        ;;
    esac
  done
}

# screen_amigavision_watch: a barra do download (ou da extracao), ate acabar ou ate uma
# tecla (ele continua).
screen_amigavision_watch() {
  local status state pct line
  ui_size
  ui_clear
  ui_topbar
  stty -echo < /dev/tty 2> /dev/null
  printf '\e[?25l' > /dev/tty
  # shellcheck disable=SC2034 # lido pelo _progress_draw
  PROGRESS_FOOTER="Any key returns to the menu; the download goes on."
  while true; do
    status=$("$AMIGAVISION_CMD" status 2> /dev/null)
    state=$(romclean_value "$status" state)
    pct=$(romclean_value "$status" pct)
    line=$(romclean_value "$status" line)
    _progress_draw "AmigaVision" "" "${pct:-0}" "$line"
    [[ $state == downloading || $state == stopped || $state == unpacking ]] || break
    ui_wait_key 2 && break
  done
  # shellcheck disable=SC2034
  PROGRESS_FOOTER=""
  printf '\e[?25h' > /dev/tty
  stty echo < /dev/tty 2> /dev/null
  ui_flush_input
}

# screen_amigavision_torrent: o .torrent do AmigaVision (o time dele nao o distribui): o
# arquivo (de um pendrive, da rede ou da pasta pessoal) ou o endereco dele / um link
# magnetico colado no campo. Status 1: a pessoa desistiu.
screen_amigavision_torrent() {
  local title=AmigaVision cmd=$AMIGAVISION_CMD link page rc start
  page=$("$cmd" page 2> /dev/null)
  link=$(ui_input "$title" "AmigaVision comes by torrent. Find \"AmigaVision for Emulators\" at ${page:-archive.org}, open it and get its .torrent (TORRENT, under DOWNLOAD OPTIONS). Choose that .torrent file below, or paste its address or a magnet link here." \
    "" long ".torrent file" "Choose the AmigaVision .torrent file on a USB disk, the network share or the home folder.")
  rc=$?
  if ((rc == 3)); then
    start=/home/$FLIPEROS_USER
    [[ -d $start/Downloads ]] && start=$start/Downloads
    [[ -d /media/fliperos ]] && compgen -G "/media/fliperos/*" > /dev/null && start=/media/fliperos
    link=$(ui_browse "$title" "Choose the AmigaVision .torrent file." "$start" file .torrent) || return 1
  else
    ((rc == 0)) || return 1
    link=${link//[[:space:]]/}
    if [[ ! $link =~ ^magnet:\?.*xt=urn:bt(ih|mh): && ! $link =~ ^https?://[^[:space:]]+$ ]]; then
      ui_msg "$title" "$(ui_bad "That is not a .torrent address nor a magnet link.")" \
        "It starts with http:// (the address of the .torrent) or magnet:?xt=urn:btih:."
      return 1
    fi
  fi
  if ! "$cmd" torrent "$link" 2>> "$FLIPEROS_LOG"; then
    ui_msg "$title" "$(ui_bad "That is not an AmigaVision .torrent.")" "Details in $FLIPEROS_LOG."
    return 1
  fi
  log_info "AmigaVision: torrent guardado"
}

# screen_frontend_custom [NOME]: cadastra um frontend da pessoa (rotulo e
# comando), ou edita o NOME.
screen_frontend_custom() {
  local name=${1:-} label="" cmd="" title="Custom frontend"
  if [[ -n $name ]]; then
    label=$(launcher_label "$name")
    cmd=$(launcher_field "$name" 3)
  fi
  while true; do
    label=$(ui_input "$title" "Name shown in the menu." "$label") || return 0
    launcher_custom_valid "$label" && break
    ui_msg "$title" "The name cannot be empty or have a | character."
  done
  while true; do
    cmd=$(ui_input "$title" "Command that opens $label, on the console like the other frontends." \
      "$cmd" long) || return 0
    launcher_custom_valid "$cmd" && break
    ui_msg "$title" "The command cannot be empty or have a | character." "" \
      "For a pipe, put the command in a script and use the script."
  done
  if ! name=$(launcher_custom_save "$name" "$label" "$cmd"); then
    ui_msg "$title" "Could not save $label (details in the log)."
    return 0
  fi
  if ! launcher_installed "$name"; then
    ui_msg "$title" "$label was saved, but the program $(launcher_custom_program "$cmd") was not found." "" \
      "It can be fixed later in Edit or delete a custom frontend."
    return 0
  fi
  [[ $(launcher_current) == "$name" ]] && return 0
  ui_yesno "$title" "$label was saved. Start it when the computer turns on?" yes || return 0
  launcher_set "$name"
}

# screen_frontend_custom_pick: escolhe um frontend da pessoa para editar ou
# apagar.
screen_frontend_custom_pick() {
  local entries=() name label choice title="Custom frontend"
  mapfile -t entries < <(launcher_custom_list)
  ((${#entries[@]})) || return 0
  name=$(ui_menu "$title" "Choose the custom frontend to edit or delete." "" "${entries[@]}") || return 0
  label=$(launcher_label "$name")
  choice=$(ui_menu "$title" "$label"$'\n'"$(ui_dim "$(launcher_field "$name" 3)")" "edit" \
    "edit|Edit the name and the command" "delete|Delete") || return 0
  case $choice in
    edit) screen_frontend_custom "$name" ;;
    delete)
      ui_yesno "$title" "Delete $label?" no || return 0
      launcher_custom_delete "$name"
      ;;
  esac
}

# ── Extras ───────────────────────────────────────────────────────
# Wine, Steam e Heroic: nao vem na imagem, o Setup instala pela rede
# (lib/extras.sh).

# screen_extras_pixelcade: o Pixelcade ja instalado: atualizar, ou instalar o
# pacote de arte pago com o codigo da compra. Status 0 = atualizar.
screen_extras_pixelcade() {
  local choice code
  while true; do
    choice=$(ui_menu "Pixelcade" "Pixelcade is installed." update \
      "update|Download it again to update it" \
      "artpack|Install the paid art pack (license code)" \
      "return|Return") || return 1
    case $choice in
      update) return 0 ;;
      artpack)
        code=$(ui_input "Pixelcade art pack" "The license code you got when you bought the art pack from Pixelcade. It needs the network.") || continue
        code=${code//[[:space:]]/}
        [[ -n $code ]] || continue
        if run_online "Installing the Pixelcade art pack" "" extras_artpack "$code"; then
          ui_msg "Pixelcade art pack" "The art pack is installed."
        fi
        ;;
      *) return 1 ;;
    esac
  done
}

screen_extras() {
  local entries=() name inst desc choice label note last=""
  while true; do
    entries=()
    while IFS='|' read -r name inst desc; do
      # A dica do item (o que ele traz: o Wine Staging diz o ganho sobre o Wine).
      if ((inst)); then entries+=("$name|$desc (installed)|$(extras_hint "$name")"); else entries+=("$name|$desc|$(extras_hint "$name")"); fi
    done < <(extras_list)
    entries+=("return|Return|")
    choice=$(ui_menu_hints "Extras" "Programs that don't come with FliperOS, to keep the download small. Installing one needs the network." \
      "$last" "${entries[@]}") || return 0
    last=$choice
    [[ $choice == return ]] && return 0
    label=$(extras_label "$choice")
    # Instalado: instalar de novo atualiza (o Pixelcade baixa o pixelweb e a
    # arte novos, o apt a versao nova do pacote).
    if [[ $choice == pixelcade ]] && extras_installed "$choice"; then
      screen_extras_pixelcade || continue
    elif extras_installed "$choice"; then
      ui_yesno "Extras" "$label is already installed. Download it again to update it?" no || continue
    else
      # O aviso do extra antes da pergunta (o firmware que o ZeDMD pede).
      note=$(extras_note "$choice")
      ui_yesno "Extras" "${note:+$note }Download and install $label now?" yes || continue
    fi
    if run_online "Installing $label" "" extras_install "$choice"; then
      note=$(extras_done "$choice")
      ui_msg "Extras" "$label installed.${note:+ $note}"
    fi
  done
}

# ── Emulators & Games ────────────────────────────────────────────
# Os emuladores do menu do desktop, com o que falta instalar, e a instalacao
# um por um dos que nao vem na imagem (lib/emulators.sh).

screen_emulators() {
  local title="Emulators & Games" entries=() name inst kind desc choice last="" label version why suffix
  local -A versions unsupported
  while true; do
    entries=()
    versions=()
    unsupported=()
    while IFS='|' read -r name version; do
      versions[$name]=$version
    done < <(emulators_versions)
    while IFS='|' read -r name inst kind desc; do
      # O que pede OpenGL 3.3 ou Vulkan (o minimo de cada um, segundo quem
      # os faz) leva um X numa placa que so da OpenGL 2.1, como a Intel HD
      # de 1a geracao.
      suffix=""
      case $name in
        pcsx2 | pcsx2x6 | dolphin | duckstation)
          if why=$(gpu_needs 3.3 "or Vulkan"); then
            unsupported[$name]=$why
            suffix=" ($why) (not supported)"
          fi
          ;;
      esac
      if ((inst)); then
        version=${versions[$name]:-}
        entries+=("$name|$desc${version:+ $version} (installed)$suffix")
      else
        entries+=("$name|$desc (not installed)$suffix")
      fi
    done < <(emulators_list)
    entries+=("+restore|Restore FliperOS settings" "return|Return")
    choice=$(ui_menu "$title" \
      "Choose one to install it, or to update it when it is installed. HBMAME, Odin, xemu, Neo Geo Launcher, CPS-2 Recomp, Copperline, Amiberry, PPSSPP, Fightcade 2, DuckStation and KOF Final Attack don't come in the image and need the network." \
      "$last" "${entries[@]}") || return 0
    last=$choice
    [[ $choice == return ]] && return 0
    if [[ $choice == +restore ]]; then
      screen_emulators_restore
      continue
    fi
    label=$(emulators_field "$choice" 4)
    kind=$(emulators_field "$choice" 3)
    inst=$(emulators_field "$choice" 2)
    if [[ -n ${unsupported[$choice]:-} ]]; then
      gpu_unsupported_ok "$title" "$label" "${unsupported[$choice]}" || continue
    fi
    # Instalado: o Update de cada um (o que vem na imagem atualiza com o
    # FliperOS).
    if ((inst)) && [[ $kind != image ]]; then
      screen_emulator_update "$choice" "$label" "$kind"
      continue
    fi
    case $kind in
      image)
        if ((inst)) && dpkg-query -W "fliperos-$choice" > /dev/null 2>&1; then
          screen_emulator_package "$choice" "$label"
        elif ((inst)); then
          ui_msg "$title" "$label comes with FliperOS and is installed." "" \
            "$(emulators_update_line "$choice" "$label")" "" \
            "It changes version with each new FliperOS image (the updates offered at boot keep it)."
        else
          ui_msg "$title" "$label comes compiled in the FliperOS image, and this image was built without it." "" \
            "It can't be installed from here: use an image that has it."
        fi
        ;;
      source) screen_emulators_kof "$choice" "$label" "$inst" ;;
      *)
        if [[ $kind == build ]]; then
          ui_yesno "$title" "Download and build $label now? It needs the network and takes several minutes." yes ||
            continue
        else
          ui_yesno "$title" "Download and install $label now?" yes || continue
        fi
        if run_online "Installing $label" "" emulators_install "$choice"; then
          ui_msg "$title" "$label installed." "" "It is in the desktop menu, in Games."
        fi
        ;;
    esac
  done
}

# screen_emulators_restore: Restore FliperOS settings, um emulador por vez. A
# configuracao de agora vai para ~/config-backup/NOME-DATA (para voltar a
# ela, a copia esta la), volta a original do FliperOS e os ajustes do Setup
# (botoes, monitor, latencia) sao gravados de novo (lib/emulators.sh). Os que
# ainda nao foram abertos nao tem o que restaurar e nao aparecem.
screen_emulators_restore() {
  local title="Restore FliperOS settings" entries=() name has choice label last="" backup
  while true; do
    entries=()
    while IFS='|' read -r name has; do
      ((has)) || continue
      entries+=("$name|$(emulators_field "$name" 4)")
    done < <("$EMULATORS_CMD" restorable 2> /dev/null)
    if ((${#entries[@]} == 0)); then
      ui_msg "$title" "No emulator has settings to restore: they are all as FliperOS installs them."
      return 0
    fi
    entries+=("return|Return")
    choice=$(ui_menu "$title" \
      "The settings of the chosen one go back to the FliperOS ones. The current ones are saved in ~/config-backup. ROMs, saves, memory and cheats stay." \
      "$last" "${entries[@]}") || return 0
    [[ $choice == return ]] && return 0
    last=$choice
    label=$(emulators_field "$choice" 4)
    ui_yesno "$title" "Restore the FliperOS settings of $label? What was changed in it (in its own menu too) is undone; a copy goes to ~/config-backup." no ||
      continue
    if run_with_progress "Restoring $label" "" emulators_restore "$choice"; then
      backup=$(find "$EMULATORS_HOME/config-backup" -maxdepth 1 -name "$choice-*" 2> /dev/null | sort | tail -n 1)
      ui_msg "$title" "$label is back to the FliperOS settings." "" \
        "The ones it had are in ~/config-backup${backup:+/${backup##*/}}."
    fi
  done
}

# emulators_update_line NOME ROTULO: "Installed: X. Update: Y." (a versao
# nova vem do GitHub; sem rede, so a instalada).
emulators_update_line() {
  local have want state
  ui_info "$2" "Checking the newest version..." > /dev/tty 2>&1 || true
  IFS='|' read -r have want state < <(emulators_latest "$1")
  have="Installed: ${have:-version unknown}."
  case $state in
    same) echo "$have Up to date ($want)." ;;
    new) echo "$have Update: $want." ;;
    *) echo "$have The newest version could not be checked (no network?)." ;;
  esac
}

# screen_emulator_package NOME ROTULO: um emulador num pacote do FliperOS (o
# RetroArch, o Dolphin, o Flycast). O update o troca pela rede; o que tem
# receita para isso (o Flycast) tambem compila aqui o mais novo do projeto,
# com os patches do FliperOS, e volta ao pacote quando a pessoa quiser.
screen_emulator_package() {
  local name=$1 label=$2 line edge choice entries=() verb=Build doing=Building ask hint
  ask="Download and build the newest $label with the FliperOS patches? It is untested, needs the network and takes several minutes. The FliperOS package stays saved."
  hint="Its latest version, untested by FliperOS."
  # O GroovyMAME: o MAME inteiro compilado aqui, com os patches do FliperOS
  # (a party): horas, e espaco. Cada versao do MAME muda o romset.
  if [[ $name == groovymame ]]; then
    ask="Build the newest $label? FliperOS compiles the whole MAME here to put its patches in (party play), so it takes a long time: many hours, often a whole night, with 20 GB free on the disk and the cabinet left on. Each MAME version changes the romset: some games may need updated ROMs. The FliperOS package stays saved."
    hint="Compiled here with our patches: takes hours."
  fi
  line=$(emulators_update_line "$name" "$label")
  if ! emulators_edge_available "$name"; then
    ui_msg "$label" "$label comes with FliperOS and is installed." "" "$line" "" \
      "The FliperOS updates offered at boot bring its new versions."
    return 0
  fi
  edge=$(emulators_edge_status "$name")
  if [[ -n $edge ]]; then
    line="Newest build installed: ${edge:0:7} (untested). The FliperOS package is saved."
    entries+=("package|Back to the FliperOS package|The tested version, kept by the updates.")
  else
    line+=" The updates offered at boot bring its new versions."
  fi
  entries+=("edge|$verb the newest $label|$hint")
  choice=$(ui_menu_hints "$label" "$line" "" "${entries[@]}" \
    "return|Return|Back to Emulators & Games.") || return 0
  case $choice in
    edge)
      ui_yesno "$label" "$ask" no || return 0
      if run_online "$doing $label" "" emulators_edge "$name"; then
        ui_msg "$label" "The newest $label is installed." "" "Back to the FliperOS package from this same screen."
      fi
      ;;
    package)
      if emulators_edge_off "$name"; then
        ui_msg "$label" "Back to the FliperOS package of $label."
      else
        ui_msg "$label" "$(ui_bad "Could not bring the package back.")" "Details in $FLIPEROS_LOG."
      fi
      ;;
  esac
}

# screen_emulator_update NOME ROTULO TIPO: um emulador instalado que nao
# vem na imagem. Update baixa a versao nova por cima (o SM2-Emu: o codigo
# novo e compila de novo; o KOF: o patch e o Ikemen GO novos, convertendo o
# jogo original de novo).
screen_emulator_update() {
  local name=$1 label=$2 kind=$3 entry choice line
  local -a extra=()
  line=$(emulators_update_line "$name" "$label")
  case $kind in
    build) entry="update|Update|The newest source, built again: several minutes." ;;
    source) entry="update|Update|The newest game, 4:3 patch and Ikemen GO; converts again." ;;
    *) entry="update|Update|Download the newest version over this one." ;;
  esac
  # Os emuladores de Amiga: o AmigaVision (a imagem com o launcher e os jogos), que
  # instalado e um jogo da lista deles.
  case $name in
    copperline | amiberry)
      extra=("amigavision|AmigaVision|$(amigavision_hint)")
      ;;
  esac
  choice=$(ui_menu_hints "$label" "$line" "" "$entry" "${extra[@]}" \
    "return|Return|Back to Emulators & Games.") || return 0
  if [[ $choice == amigavision ]]; then
    screen_amigavision "$name" "$label"
    return 0
  fi
  [[ $choice == update ]] || return 0
  if [[ $kind == source ]]; then
    screen_emulators_kof "$name" "$label" 0
    return 0
  fi
  if run_online "Updating $label" "" emulators_install "$name"; then
    ui_msg "Emulators & Games" "$label updated."
  fi
}

# screen_emulators_kof NOME ROTULO INSTALADO: o KOF Final Attack baixado do
# itch.io, ou da pasta do jogo original que a pessoa aponta; a instalacao
# baixa o patch 4:3 e o Ikemen GO e monta a copia convertida
# (config/fliperos-kof).
screen_emulators_kof() {
  local name=$1 label=$2 inst=$3 title="KOF Final Attack" dir game choice
  if ((inst)); then
    ui_yesno "$title" "$label is already installed. Install it again? The installed copy is replaced." no ||
      return 0
  fi
  choice=$(ui_menu_hints "$title" \
    "The King of Fighters: Final Attack on Ikemen GO, in 4:3 at 320x240 for the CRT. The 4:3 patch and Ikemen GO are downloaded and a converted copy is made in ~/roms/ikemen (about 2 GB)." "" \
    "download|Download from itch.io|The free game (1.4 GB), patched by itself. Needs 7 GB free." \
    "folder|Use a folder I have|The game you have (Final Attack.exe): USB, network or home." \
    "return|Return|Back to Emulators & Games.") || return 0
  case $choice in
    download)
      if run_online "Installing $title" "" emulators_install "$name"; then
        ui_msg "$title" "$title installed." "" "It is in the desktop menu, in Games; on a terminal, fliperos-kof."
      fi
      return 0
      ;;
    folder) ;;
    *) return 0 ;;
  esac
  dir=$(ui_browse "$title" "Open the folder of the original game, then Use this folder. It is not changed." \
    "$(folders_browse_start)" dir) || return 0
  if ! game=$(emulators_kof_find "$dir"); then
    ui_msg "$title" "No Final Attack.exe in $dir." "" "Choose the folder of the original game (MUGEN)."
    return 0
  fi
  if run_online "Installing $title" "$game" emulators_install "$name" "$game"; then
    ui_msg "$title" "$title installed." "" "It is in the desktop menu, in Games; on a terminal, fliperos-kof."
  fi
}

# ── Scraper ──────────────────────────────────────────────────────

# screen_scraper (Setup > Games > Scraper): o scrape, um so, com todas as
# fontes em cascata (lib/scraper.sh scraper_fliperos), as contas dos sites
# que pedem ou aceitam uma e os pacotes de arte por torrent
# (screens/mediapacks.sh).
screen_scraper() {
  local choice last="" accounts
  while true; do
    accounts=$(scraper_account_label screenscraper)
    choice=$(ui_menu_hints "Scraper" "" "$last" \
      "scrape|Scrape the games|Every source in turn: what one lacks, the next one fills." \
      "source|Scraper accounts: ScreenScraper $accounts|ScreenScraper login for more games a day; MobyGames, IGDB keys." \
      "torrent|Art packs by torrent|Logos and videos from torrents, only for the ROMs you have." \
      "return|Return|Back to Games.") || return 0
    last=$choice
    case $choice in
      scrape) screen_scraper_fliperos ;;
      source) screen_scraper_source ;;
      torrent) screen_mediapacks ;;
      return) return 0 ;;
    esac
  done
}

# screen_scraper_fliperos: o scraper do FliperOS (lib/scraper.sh
# scraper_fliperos), o mesmo que o frontend roda sozinho, em todas as pastas
# ou numa so, com a barra e quantos jogos ficaram sem algum dado.
screen_scraper_fliperos() {
  local -a found entries keys=()
  local line key dir platform count choice result="$JOBS_DIR/scrape.result"
  # Rodando (a pessoa saiu da tela antes): de volta ao andamento.
  if job_running scrape; then
    screen_scraper_fliperos_watch
    return 0
  fi
  mapfile -t found < <(scraper_detect | grep -v '^custom/')
  if ((${#found[@]} == 0)); then
    ui_msg "Scraper" "No ROMs were found in $ROMS_DIR."
    return 0
  fi
  entries=("all|All systems (${#found[@]})")
  for line in "${found[@]}"; do
    IFS='|' read -r key dir platform count <<< "$line"
    entries+=("$key|$key - $count files")
  done
  choice=$(ui_menu "Scraper" "What each game still lacks: information, pictures, logos and videos. What is already in ~/media stays." \
    all "${entries[@]}") || return 0
  [[ $choice == all ]] || keys=("$choice")
  rm -f "$result"
  if ! job_start scrape "$SETUP_DIR/fliperos-setup" --scrape-now "$result" "${keys[@]}"; then
    ui_msg "Scraper" "$(ui_bad "The scraper did not start.")" "Details in /var/log/fliperos-setup.log."
    return 0
  fi
  screen_scraper_fliperos_watch
}

# screen_scraper_fliperos_watch: o andamento do Scrape the games e, quando
# ele termina com a tela aberta, o resultado.
screen_scraper_fliperos_watch() {
  local result="$JOBS_DIR/scrape.result" out rc=0 lines=()
  screen_job_watch scrape "Scraper" "Scraping the games" || rc=$?
  case $rc in
    0)
      out=$(cat "$result" 2> /dev/null)
      lines=("$(romclean_value "$out" tried) games were looked up, of $(romclean_value "$out" total)."
        "$(romclean_value "$out" left) still lack something no source has.")
      [[ $(romclean_value "$out" snaps) =~ ^[1-9] ]] &&
        lines+=("$(romclean_value "$out" snaps) arcade screenshots came from progetto-SNAPS.")
      [[ $(romclean_value "$out" lists) =~ ^[1-9] ]] &&
        lines+=("$(romclean_value "$out" lists) game lists made for the other frontends.")
      ui_msg "Scraper" "${lines[@]}" "" "Logos and videos from the torrents keep arriving in the background."
      ;;
    2) ui_msg "Scraper" "$(ui_bad "The scraper stopped: $PROGRESS_FAIL_MSG")" "Details in /var/log/fliperos-setup.log." ;;
  esac
  return 0
}

# screen_scraper_source (Scraper accounts): a conta de um site do scrape:
# usuario e senha (ScreenScraper, opcional: sem ela a cota do dia e menor), a
# chave de API (MobyGames) ou o client ID e o secret (IGDB); com a chave, o
# site entra na cascata. Fica guardado para as proximas vezes (lib/scraper.sh).
screen_scraper_source() {
  local title="Scraper accounts" key name kind note source creds user pass old
  local -a entries=()
  while IFS='|' read -r key name kind note; do
    entries+=("$key|$name ($(scraper_account_label "$key")): $note")
  done < <(scraper_sources)
  source=$(ui_radio "$title" "The scrape uses every source; these sites go further with your account. Pick one to log in." \
    screenscraper "${entries[@]}") || return 0
  name=$(scraper_source_field "$source" 2)
  kind=$(scraper_source_field "$source" 3)
  old=$(scraper_account "$source") || old=""
  case $kind in
    login)
      user=${old%%:*}
      [[ -n $user ]] || user=$(conf_get screenscraper_user 2> /dev/null)
      user=$(ui_input "$name" "$name user (leave empty to scrape without an account)." "$user") || return 0
      user=${user//[[:space:]]/}
      if [[ -z $user ]]; then
        scraper_account_set "$source"
        ui_msg "$title" "$name will be used without an account." "" \
          "It works, with lower limits: a free account at the site scrapes more games per day."
        return 0
      fi
      pass=$(ui_input "$name" "$name password${old:+ (leave empty to keep the saved one)}." "" password) || return 0
      [[ -z $pass && $user == "${old%%:*}" ]] && pass=${old#*:}
      if [[ -z $pass ]]; then
        ui_msg "$title" "$(ui_bad "No password: the account was not saved.")"
        return 0
      fi
      creds="$user:$pass"
      ;;
    key)
      creds=$(ui_input "$name" "$name API key (from your profile at the site; empty removes it)." "" long) || return 0
      creds=${creds//[[:space:]]/}
      ;;
    idsecret)
      user=$(ui_input "$name" "$name client ID (a Twitch developer application; empty removes it)." "") || return 0
      user=${user//[[:space:]]/}
      creds=""
      if [[ -n $user ]]; then
        pass=$(ui_input "$name" "$name client secret." "" password) || return 0
        pass=${pass//[[:space:]]/}
        [[ -n $pass ]] && creds="$user:$pass"
      fi
      ;;
  esac
  if [[ -z $creds ]]; then
    scraper_account_set "$source"
    ui_msg "$title" "$name is not used: no key is saved." "" "The scrape goes on with the other sources."
    return 0
  fi
  scraper_account_set "$source" "$creds"
  ui_msg "$title" "$(ui_yes "$name account saved.")" "" \
    "The next scrape uses it. The login is saved on this computer."
}

# screen_cheevos_signup: a pagina de cadastro do RetroAchievements no
# navegador do gabinete (o Falkon do Downloader, que o fliperos-tty1 abre
# depois que o Setup sai); com ele fechado, o Setup volta nesta tela
# (screen_cheevos_resume). Sem o navegador, o endereco para abrir no celular.
screen_cheevos_signup() {
  local title="RetroAchievements"
  if ! downloader_browser_ok || ! screen_need_internet "$title"; then
    ui_msg "$title" "Create the account on a phone or computer, at:" "" "$CHEEVOS_SIGNUP_URL" "" \
      "Then come back here and choose Sign in."
    return 0
  fi
  mkdir -p "$(dirname "$BROWSER_URL_FILE")" 2> /dev/null
  if ! printf '%s\n' "$CHEEVOS_SIGNUP_URL" > "$BROWSER_URL_FILE" || ! : > "$CHEEVOS_BROWSER_PENDING" ||
    ! launcher_request browser; then
    rm -f "$BROWSER_URL_FILE" "$CHEEVOS_BROWSER_PENDING"
    ui_msg "$title" "$(ui_bad "Could not open the browser.")" "Details in $FLIPEROS_LOG."
    return 0
  fi
  chmod 644 "$BROWSER_URL_FILE" 2> /dev/null
  ui_clear
  ui_console_dark
  exit "$SETUP_EXIT_LAUNCH"
}

# screen_cheevos_resume: de volta do navegador do cadastro, a tela do
# RetroAchievements (para entrar com a conta nova).
screen_cheevos_resume() {
  [[ -e $CHEEVOS_BROWSER_PENDING ]] || return 0
  rm -f "$CHEEVOS_BROWSER_PENDING" "$BROWSER_URL_FILE"
  screen_cheevos
}

# screen_cheevos (menu principal > RetroAchievements): a conta do site para
# as conquistas no RetroArch, DuckStation, PCSX2, Dolphin e Flycast
# (lib/cheevos.sh). So o token da conta fica guardado, nunca a senha.
# screen_cheevos_apikey_help: a Web API Key se cola no painel web, que tem o
# link para a pagina do site de onde ela se copia. Com ela, o frontend mostra
# as conquistas de cada jogo.
screen_cheevos_apikey_help() {
  ui_msg "RetroAchievements" "To see all your achievements in the games list, paste your Web API Key in the web panel:" "" \
    "http://fliperos.local > System > RetroAchievements" "" \
    "Open it on a phone or computer on the same network. The page has the link to where you copy the key."
}

screen_cheevos() {
  local title="RetroAchievements" choice last="" user pass reason entries
  while true; do
    entries=()
    if cheevos_logged_in; then
      entries+=("enable|Achievements: $(cheevos_on && echo on || echo off)|Turn the achievements on or off in every emulator."
        "hardcore|Hardcore mode: $([[ $(cheevos_get hardcore) == 1 ]] && echo on || echo off)|No save states, rewind or cheats: the strict way to play."
        "apikey|Web API key: $([[ -n $(cheevos_get apikey) ]] && echo set || echo not set)|Paste it in the web panel, System > RetroAchievements."
        "login|Change account|Sign in with another RetroAchievements account."
        "logout|Sign out|Forget the account on this cabinet.")
    else
      entries+=("login|Sign in|Your user and password at retroachievements.org."
        "signup|Create an account|Free, at retroachievements.org; opens a browser here.")
    fi
    entries+=("return|Return|Back to the menu.")
    choice=$(ui_menu_hints "$title" \
      "Account: $(cheevos_label). Free at retroachievements.org; the games tell you on screen when you unlock one." \
      "$last" "${entries[@]}") || return 0
    last=$choice
    case $choice in
      signup) screen_cheevos_signup ;;
      login)
        screen_need_internet "RetroAchievements" || continue
        user=$(ui_input "$title" "RetroAchievements user." "$(cheevos_get user)") || continue
        user=${user//[[:space:]]/}
        [[ -n $user ]] || continue
        pass=$(ui_input "$title" "Password of $user at retroachievements.org (it is not saved: only the login key is)." "" password) ||
          continue
        [[ -n $pass ]] || continue
        ui_info "$title" "Signing in..." > /dev/tty 2>&1 || true
        if reason=$(printf '%s\n' "$pass" | cheevos_login "$user"); then
          ui_msg "$title" "$(ui_yes "Signed in as $(cheevos_get user).")" "" \
            "RetroArch, DuckStation, PCSX2, Dolphin and Flycast use this account from the next game on."
          [[ -n $(cheevos_get apikey) ]] || screen_cheevos_apikey_help
        else
          ui_msg "$title" "$(ui_bad "Not signed in: $reason")"
        fi
        pass=""
        ;;
      apikey)
        # A chave e longa: o caminho e colar no painel web (o celular ou o PC),
        # que tem o link para a pagina do site onde ela fica. Digitar aqui
        # continua possivel, com um teclado.
        screen_cheevos_apikey_help
        ui_yesno "$title" "Or type the key here, with a keyboard?" no || continue
        screen_need_internet "RetroAchievements" || continue
        pass=$(ui_input "$title" "Web API Key from retroachievements.org/settings?tab=applications. Empty removes it." "" password) ||
          continue
        ui_info "$title" "Checking the key..." > /dev/tty 2>&1 || true
        if reason=$(printf '%s\n' "$pass" | cheevos_apikey); then
          ui_msg "$title" "$(ui_yes "$([[ -n $pass ]] && echo "Key saved." || echo "Key removed.")")" "" \
            "The frontend shows how many achievements each game has, and how many you have."
        else
          ui_msg "$title" "$(ui_bad "Not saved: $reason")"
        fi
        pass=""
        ;;
      enable) cheevos_cli enable "$(cheevos_on && echo off || echo on)" > /dev/null ;;
      hardcore) cheevos_cli hardcore "$([[ $(cheevos_get hardcore) == 1 ]] && echo off || echo on)" > /dev/null ;;
      logout)
        ui_yesno "$title" "Sign out of $(cheevos_get user) on this cabinet?" no || continue
        cheevos_logout
        ;;
      return) return 0 ;;
    esac
  done
}

# ── AttractPlus ROM List ─────────────────────────────────────────
# As romlists do Attract-Mode Plus das pastas de arcade, com o nome de cada
# jogo do -listxml do GroovyMAME (lib/frontends.sh).

screen_romlist() {
  local title="AttractPlus ROM List" found=() entries=() targets=() line key dir platform count name
  local picked="" result games clones unknown lines=()
  if ! launcher_installed attractplus; then
    ui_msg "$title" "Attract-Mode Plus is not installed." "" "Install it in Setup > Frontend."
    return 0
  fi
  mapfile -t found < <(frontends_romlist_systems)
  if ((${#found[@]} == 0)); then
    # As pastas que nao sao de arcade ganham a tela e a lista que faltarem.
    frontends_attract
    ui_msg "$title" "No arcade games were found." "" \
      "Copy the sets to $ROMS_DIR/mame, naomi, naomi2, atomiswave, model2, model3" \
      "or to the folder of a RetroArch arcade core (mame2010, fbneo...)."
    return 0
  fi
  for line in "${found[@]}"; do
    IFS='|' read -r key dir platform count name <<< "$line"
    entries+=("$key|$name - $count files")
    picked+="${picked:+,}$key"
  done
  picked=$(ui_checklist "$title" "Game lists with the real name of each game, from the GroovyMAME list, clones and bootlegs included. Mark the folders." \
    "$picked" "${entries[@]}") || return 0
  [[ -n $picked ]] || return 0
  for line in "${found[@]}"; do
    [[ ",$picked," == *",${line%%|*},"* ]] && targets+=("$line")
  done
  ui_yesno "$title" "This replaces the game lists of these folders in Attract-Mode Plus, also a list made by the Scraper (the art stays). The \"$ATTRACT_ROMLIST_ALL\" list gets all of them together. Go on?" yes ||
    return 0
  result=$(mktemp)
  if run_with_progress "Generating the ROM lists" "" frontends_romlist "$result" "${targets[@]}"; then
    while IFS=$'\t' read -r name games clones unknown; do
      [[ $name == total ]] && continue
      line="$name: $games games"
      ((clones > 0)) && line+=" ($clones clones inside the parent's zip)"
      ((unknown > 0)) && line+=", $unknown not in the MAME list"
      lines+=("$line")
    done < "$result"
    ui_msg "$title" "${lines[@]}" "" \
      "\"$ATTRACT_ROMLIST_ALL\": $(awk -F'\t' '$1 == "total" { print $2 }' "$result") games." \
      "A game not in the MAME list keeps its file name."
  fi
  rm -f "$result"
}

# ── Modo debug ───────────────────────────────────────────────────
# lib/debug.sh: todo texto na tela (boot, frontends, emuladores) ou nenhum.

screen_debug() {
  if debug_enabled; then
    ui_yesno "Debug mode" "Debug mode is on. Turn it off? The boot goes straight to the splash again and the output of frontends and emulators is only saved in /opt/fliperos/logs." yes ||
      return 0
    debug_set off
  else
    ui_yesno "Debug mode" "Show all text? The boot menu and the kernel and system messages at boot, and the output of frontends and emulators (now hidden and saved in /opt/fliperos/logs)." no ||
      return 0
    debug_set on
  fi
  if is_installed && ! is_live; then
    ui_info "Debug mode" "Saving the boot settings..."
    if ! boot_apply; then
      ui_msg "Debug mode" "Could not update the boot settings (see /var/log/fliperos-setup.log)."
      return 1
    fi
  fi
  ui_msg "Debug mode" "Debug mode is $(debug_enabled && echo on || echo off)." "" \
    "Frontends and emulators follow it now; the boot, after a restart."
}

# ── Relatorio de uso ─────────────────────────────────────────────
# lib/system.sh usage_report_*: o relatorio anonimo de cada dia
# (config/fliperos-report), ligado de fabrica.
screen_usage_report() {
  if [[ $(usage_report_state) == on ]]; then
    ui_yesno "Usage report" "Stop sending the anonymous usage report? It tells the FliperOS project which versions, video cards, monitors, controllers and games are used, so the work goes where it matters. No name, address or personal file goes in it." no ||
      return 0
    usage_report_set off
  else
    ui_yesno "Usage report" "Send the anonymous usage report again, once a day? Versions, hardware, monitor, controllers, emulators and the games played (with their speed). No name, address or personal file goes in it." yes ||
      return 0
    usage_report_set on
  fi
  ui_msg "Usage report" "Usage report is $(usage_report_state)." "" \
    "What it sends: fliperos.juniorter.in/en/privacy"
}

# ── Modo lab ─────────────────────────────────────────────────────
# lib/services.sh: o painel web num endereco temporario da internet
# (config/fliperos-lab), para quem ajuda de longe; o endereco para copiar
# fica tambem no painel (Settings > Lab mode).

screen_lab() {
  local until
  if lab_enabled; then
    until=$(date -d "@$(lab_value expires)" +%H:%M 2> /dev/null)
    ui_yesno "Lab mode" "$(printf 'Lab mode is on until %s. The address:\n\n%s\n\nTurn it off? The address stops working.' \
      "$until" "$(lab_value url)")" no || return 0
    lab_stop
    ui_msg "Lab mode" "Lab mode is off: the address no longer works."
    return 0
  fi
  ui_yesno "Lab mode" "Open the web panel of this cabinet on a temporary internet address, for someone helping you from far away (a FliperOS developer)? Whoever has the address sees the cabinet and gets a root terminal, without your password. It ends by itself after $(lab_value hours) hours, at power off, or here." no ||
    return 0
  screen_need_internet "Lab mode" || return 0
  run_with_progress "Lab mode" "" lab_start || return 0
  ui_msg "Lab mode" "Send this address to who is helping you:" "" "$(lab_value url)" "" \
    "To copy it: the web panel (http://fliperos.local), Settings > Lab mode."
}

# ── Quirks ───────────────────────────────────────────────────────
# Quirks dos dispositivos USB com nome (lib/quirks.sh): a lista, adicionar
# e apagar. Fica em System: vale para qualquer USB (controle, pistola, disco).

screen_quirks() {
  local entries code name choice last=""
  while true; do
    entries=()
    while IFS='|' read -r code name; do
      [[ -n $code ]] && entries+=("$code|$name ($code)")
    done < <(quirks_list)
    entries+=("add|Add a quirk" "usb|USB devices connected now" "return|Return")
    choice=$(ui_menu "Quirks" "Kernel fixes for USB devices read wrong (controllers, guns, keyboards, disks). Choose a quirk to delete it. Changes apply after a restart." \
      "$last" "${entries[@]}") || return 0
    last=$choice
    case $choice in
      add) screen_quirk_add ;;
      usb)
        {
          echo "Vendor:product of each device, then its name. Controllers, guns,"
          echo "keyboards: 0xVENDOR:0xPRODUCT:0xFLAGS. Disks: VENDOR:PRODUCT:LETTERS,"
          echo "without the 0x."
          echo
          quirks_usb_devices
        } > /tmp/fliperos-usb.txt
        ui_pager "USB devices" /tmp/fliperos-usb.txt
        ;;
      return) return 0 ;;
      *) screen_quirk_delete "$choice" ;;
    esac
  done
}

screen_quirk_add() {
  local name code rc
  name=$(ui_input "Add a quirk" "Name, to recognize it in the list (e.g. Xin-Mo dual encoder)") || return 0
  code=$(ui_input "Add a quirk" "Code (IDs in Quirks > USB devices). Controller, gun, keyboard: 0xVENDOR:0xPRODUCT:0xFLAGS, e.g. 0x16c0:0x05e1:0x40 (0x40 one device per player, 0x8 no GET requests, 0x400 always poll). Disk: VENDOR:PRODUCT:LETTERS, e.g. 152d:0578:u (u turns UAS off).") || return 0
  quirk_add "$name" "$code"
  rc=$?
  case $rc in
    0) screen_quirks_save "Quirk saved." ;;
    1) ui_msg "Add a quirk" "Invalid code: $code" "" \
      "Controller, gun, keyboard: 0xVENDOR:0xPRODUCT:0xFLAGS (e.g. 0x16c0:0x05e1:0x40)." \
      "Disk: VENDOR:PRODUCT:LETTERS, without 0x (e.g. 152d:0578:u)." ;;
    2) ui_msg "Add a quirk" "The kernel reads at most $QUIRKS_MAX quirks of controllers, guns and keyboards." "" \
      "Delete one before adding another." ;;
    3) ui_msg "Add a quirk" "This device (${code%:*}) already has a quirk." "" \
      "Delete it first to change its code." ;;
  esac
}

screen_quirk_delete() {
  local code=$1 name
  name=$(quirks_list | awk -F'|' -v c="$code" '$1 == c { print $2; exit }')
  ui_yesno "Delete quirk" "Delete \"$name\" ($code)?" no || return 0
  if ! quirk_delete "$code"; then
    ui_msg "Delete quirk" "Could not delete it (see /var/log/fliperos-setup.log)."
    return 0
  fi
  screen_quirks_save "Quirk deleted."
}

# screen_quirks_save MENSAGEM leva os quirks para a linha do kernel do
# sistema instalado. Na midia de instalacao eles vao junto na instalacao.
screen_quirks_save() {
  if is_installed && ! is_live; then
    ui_info "Quirks" "Saving the boot settings..."
    if ! boot_apply; then
      ui_msg "Quirks" "Could not update the boot settings (see /var/log/fliperos-setup.log)."
      return 1
    fi
  fi
  ui_msg "Quirks" "$1" "" "Restart the computer to apply it."
}

# ── Servicos ─────────────────────────────────────────────────────
# lib/services.sh: cada servico no boot, depois do boot ou desligado.

screen_services() {
  local title="Services" result failed
  local -a rows
  mapfile -t rows < <(services_rows)
  if ((${#rows[@]} == 0)); then
    ui_msg "$title" "No services to choose on this computer."
    return 0
  fi
  result=$(ui_grid "$title" "Boot: with the computer. After boot: once the menu or game is on screen. Off: never." \
    "boot|Boot;after|After boot;off|Off" "${rows[@]}") || return 0
  # Pelo SSH: a conexao aberta fica, mas nenhuma outra entra.
  if ((SETUP_REMOTE == 1)) && [[ ,$result, == *,ssh=off,* && $(services_state ssh) != off ]]; then
    ui_yesno "$title" "You are connected by SSH. With SSH off this connection stays open, but no new one can be made. Turn it off?" no ||
      return 0
  fi
  ui_info "$title" "Saving..."
  failed=$(services_save "$result")
  if [[ -n $failed ]]; then
    ui_msg "$title" "$(ui_bad "Could not change: ${failed//$'\n'/, }.")" "" "Details in /var/log/fliperos-setup.log."
    return 0
  fi
  ui_msg "$title" "Saved." "" "After boot: the service starts about 15 s after the menu, frontend or game opens."
}

# ── Senha ────────────────────────────────────────────────────────
# lib/system.sh: a do sistema e a do Samba juntas.

screen_password() {
  local title="Password" first second rc
  while true; do
    first=$(ui_input "$title" "New password of the $FLIPEROS_USER user (login, SSH and the network share). At least $PASSWORD_MIN characters." \
      "" password) || return 0
    if ! password_valid "$first"; then
      ui_msg "$title" "The password needs at least $PASSWORD_MIN characters."
      continue
    fi
    second=$(ui_input "$title" "Type the new password again." "" password) || return 0
    [[ $first == "$second" ]] && break
    ui_msg "$title" "The two passwords are different. Type them again."
  done
  password_set "$first"
  rc=$?
  case $rc in
    0) ui_msg "$title" "Password changed." "" "Use it from now on for SSH and the network share." ;;
    2) ui_msg "$title" "The login and SSH password changed," "$(ui_bad "but the network share one did not.")" "" \
      "Details in /var/log/fliperos-setup.log." ;;
    *) ui_msg "$title" "$(ui_bad "The password was not changed.")" "" "Details in /var/log/fliperos-setup.log." ;;
  esac
}

# screen_timezone (Setup > System > Time zone): os fusos do pais da internet
# primeiro, com o resto em "Another country": o continente e a cidade.
screen_timezone() {
  local title="Time zone" current country="" zone
  local -a near=() entries=()
  current=$(region_timezone)
  ui_info "$title" "Looking for your country..."
  country=$(region_country) || country=""
  [[ -n $country ]] && mapfile -t near < <(region_zones "$country")
  for zone in "${near[@]}"; do entries+=("$zone|$(region_zone_label "$zone")"); done
  while true; do
    zone=other
    if ((${#near[@]})); then
      zone=${near[0]}
      [[ " ${near[*]} " == *" $current "* ]] && zone=$current
      zone=$(UI_STYLE=list ui_menu "$title" "Where is this cabinet?" "$zone" "${entries[@]}" \
        "other|Another country" "return|Return") || return 0
    fi
    [[ $zone == return ]] && return 0
    [[ $zone == other ]] || break
    zone=$(region_pick_zone "$title" "$current") && break
    ((${#near[@]})) || return 0
  done
  if region_timezone_set "$zone"; then
    ui_msg "$title" "$(region_zone_label "$zone")" "" "It is $(TZ=$zone date '+%R') now."
  else
    ui_msg "$title" "$(ui_bad "The time zone was not changed.")" "" "Details in /var/log/fliperos-setup.log."
  fi
}

# region_pick_zone TITULO ATUAL: o continente, depois a cidade. Imprime o fuso.
region_pick_zone() {
  local title=$1 current=$2 area city zone
  local -a areas=() entries=() cities
  mapfile -t areas < <(region_zones | grep / | cut -d/ -f1 | sort -u)
  for area in "${areas[@]}"; do entries+=("$area|$area"); done
  entries+=("UTC|UTC")
  area=${current%%/*}
  while true; do
    area=$(UI_STYLE=list ui_menu "$title" "Which part of the world?" "$area" "${entries[@]}") || return 1
    [[ $area == UTC ]] && { echo UTC; return 0; }
    cities=()
    while IFS= read -r zone; do
      city=${zone#*/}
      city=${city//_/ }
      cities+=("$zone|${city//\// - }")
    done < <(region_zones | grep "^$area/")
    zone=$(UI_STYLE=list ui_menu "$title" "The city nearest to you:" "$current" "${cities[@]}") || continue
    printf '%s\n' "$zone"
    return 0
  done
}

# screen_keyboard_layout (Setup > System > Keyboard layout).
screen_keyboard_layout() {
  local title="Keyboard layout" value
  local -a entries
  mapfile -t entries < <(region_keyboards)
  value=$(ui_radio "$title" "The keyboard of the console and the desktop." "$(region_keyboard)" "${entries[@]}") || return 0
  [[ $value == "$(region_keyboard)" ]] && return 0
  if region_keyboard_set "$value"; then
    ui_msg "$title" "$(region_keyboard_label "$value")" "" "The desktop uses it from the next time it opens."
  else
    ui_msg "$title" "$(ui_bad "The keyboard was not changed.")" "" "Details in /var/log/fliperos-setup.log."
  fi
}

# screen_cabinet_name [install] (Setup > System > Cabinet name, e na
# instalacao): o apelido opcional do gabinete, o nome que os outros gabinetes
# da rede local veem na party e no link (lib/system.sh). Na instalacao a
# maquina ainda nao tem o machine-id dela: o nome de fabrica nao aparece.
screen_cabinet_name() {
  local title="Cabinet name" install=${1:-} value fallback="a fruit or animal name picked for this cabinet"
  [[ -n $install ]] || fallback=$(cabinet_name_py default) || fallback=""
  value=$(conf_get cabinet_name 2> /dev/null) || value=""
  while true; do
    value=$(ui_input "$title" "Optional. Used for party and link play between the cabinets on your local network: the others see \"NAME IS PLAYING\" when this one opens a game. Up to $CABINET_NAME_MAX letters and numbers; empty: ${fallback:-a fruit or animal name}." \
      "$value") || return 0
    value=$(printf '%s' "$value" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')
    ((${#value} <= CABINET_NAME_MAX)) && break
    ui_msg "$title" "The name has ${#value} characters: use up to $CABINET_NAME_MAX, so it fits on the screen of the other cabinets."
    value=${value:0:$CABINET_NAME_MAX}
  done
  cabinet_name_set "$value"
  [[ -n $install ]] && return 0
  ui_msg "$title" "Other cabinets on the network now see this one as $(cabinet_name_py current)." "" \
    "The frontend shows the new name the next time it opens."
}

# ── Atualizacao ──────────────────────────────────────────────────

screen_update() {
  local list="" ask="Download and install the updates of all packages now?"
  # Os updates do FliperOS primeiro, na mesma tela do boot, e os pacotes na
  # mesma barra (update_all). Sem nenhum (ou na midia de instalacao), so os
  # pacotes.
  if ! is_live; then
    ui_info "System Update" "Checking for updates..."
    if list=$(patch_pending 2> /dev/null); then
      ask="FliperOS is up to date. $ask"
    else
      list=""
    fi
  fi
  if [[ -n $list ]]; then
    screen_update_install "$list" packages
    return 0
  fi
  ui_yesno "System Update" "$ask" yes || return 0
  if run_with_progress "System Update" "" update_run; then
    ui_msg "System Update" "The system is up to date."
  fi
}
