# shellcheck shell=bash
# Setup > System > Password: a senha do usuario do gabinete (fliperos), a
# mesma no login, no sudo, no SSH e no compartilhamento da rede. O Samba tem
# a senha dele (o smbpasswd do fliperos-mkiso.sh): as duas mudam juntas.

PASSWORD_MIN=4

# password_valid SENHA: pelo menos PASSWORD_MIN caracteres, numa linha.
password_valid() {
  ((${#1} >= PASSWORD_MIN)) && [[ $1 != *$'\n'* ]]
}

# password_is_default: a senha do FLIPEROS_USER ainda e a de fabrica, que esta
# na documentacao? (o crypt do perl le qualquer formato do /etc/shadow)
PASSWORD_DEFAULT=fliperos
password_is_default() {
  local hash
  hash=$(getent shadow "$FLIPEROS_USER" 2> /dev/null | cut -d: -f2)
  [[ $hash == \$* ]] || return 1
  printf '%s\n%s\n' "$hash" "$PASSWORD_DEFAULT" |
    perl -e 'chomp(my $h = <STDIN>); chomp(my $p = <STDIN>); exit((crypt($p, $h) // "") ne $h)'
}

# password_set SENHA troca a senha do FLIPEROS_USER. A senha so passa pela
# entrada dos programas (printf e um builtin: nao aparece no ps) e nunca vai
# para o log. Status 1: senha invalida ou o chpasswd falhou; 2: a do sistema
# mudou e a do Samba nao.
password_set() {
  local pass=$1 user=$FLIPEROS_USER
  password_valid "$pass" || return 1
  printf '%s:%s\n' "$user" "$pass" | chpasswd 2>> "$FLIPEROS_LOG" || return 1
  log_info "senha de $user trocada"
  have smbpasswd || return 0
  if ! printf '%s\n%s\n' "$pass" "$pass" | smbpasswd -s -a "$user" >> "$FLIPEROS_LOG" 2>&1; then
    log_info "smbpasswd falhou: a senha do Samba ficou a de antes"
    return 2
  fi
  return 0
}

# ── O apelido do gabinete ────────────────────────────────────────
# Setup > System > Cabinet name (e na instalacao): o nome que os outros
# gabinetes da rede local veem na party e no link (cabinet_name= no
# fliperos.conf, que o gui/felink.py le). Sem apelido, uma fruta ou um bicho,
# sempre o mesmo para a maquina. A limpeza e o nome de fabrica sao os do
# felink: o mesmo codigo que mostra o nome.
CABINET_NAME_MAX=12

# cabinet_name_py FUNCAO [TEXTO] chama felink.FUNCAO: clean (o TEXTO limpo),
# default (a fruta ou o bicho desta maquina) ou current (o que os outros veem).
cabinet_name_py() {
  python3 - "$SETUP_DIR/gui" "$FLIPEROS_CONF" "$@" << 'PY' 2>> "$FLIPEROS_LOG"
import sys
sys.path.insert(0, sys.argv[1])
import felink
conf, what = sys.argv[2], sys.argv[3]
ident = felink.machine_id()
if what == "clean":
    print(felink.clean_name(sys.argv[4]))
elif what == "default":
    print(felink.default_name(ident))
else:
    print(felink.cabinet_name(ident, conf))
PY
}

# cabinet_name_set TEXTO grava o apelido (limpo); vazio volta ao de fabrica.
cabinet_name_set() {
  local name
  name=$(cabinet_name_py clean "$1") || return 1
  if [[ -n $name ]]; then
    conf_set cabinet_name "$name"
  else
    conf_unset cabinet_name
  fi
}

# ── As configuracoes sem tela (o painel web) ─────────────────────
# fliperos-setup --settings imprime os ajustes que o painel web
# (config/fliperos-web) mostra, um por linha:
#   chave|grupo|rotulo|tipo|valor|opcoes|ajuda
# tipo choice (opcoes "valor=Rotulo;..."), number (opcoes "min..max:passo"),
# text (opcoes: o tamanho maximo) ou action (um botao, sem valor nem opcoes:
# o --setting recebe 1).
# fliperos-setup --setting CHAVE VALOR muda um deles pelas mesmas funcoes das
# telas do Setup. Os grupos saem na ordem do Setup: Video (e as telas dele),
# Audio, GunCon 2, a tela ao vivo, System, Services e Power.
#
# O monitor e a resolucao de boot tambem estao aqui: com outro monitor (ou um
# preset errado) o gabinete fica sem imagem, e o painel, que nao precisa da
# tela, e o caminho de volta. O driver de video fica so no Setup: a troca
# pede uma confirmacao na tela (amd_driver_trial).

# marquee_overlay_enabled: o marquee do jogo para o OBS (config/fliperos-marquee
# grava o estado, o painel web mostra a pagina).
marquee_overlay_enabled() {
  [[ $(conf_get marquee_overlay 2> /dev/null) == on ]]
}

# O marquee (Setup > Marquee): o tema do nome do jogo que abre no ZeDMD
# (config/fliperos-dmd), a abertura NOW PLAYING em 3D, o que fica durante o
# jogo, os recordes e o placar versus (config/fliperos-marquee). Chaves
# marquee_theme, marquee_intro, marquee_show, marquee_hiscores e
# marquee_scoreboard do fliperos.conf. marquee_arcadedmd: o ArcadeDMD
# (config/fliperos-arcadedmd), ligado por padrao; no Setup e uma das
# escolhas do Durante o jogo (marquee_show=arcadedmd, marquee_get during).
MARQUEE_CMD=${MARQUEE_CMD:-${FLIPEROS_BIN:-/opt/fliperos/bin}/fliperos-marquee}

# marquee_themes: "tema|nome|o que faz", o padrao primeiro.
marquee_themes() {
  printf '%s\n' \
    "decode|Decode|Every letter spins in grey and they settle from left to right." \
    "wave|Wave|The letters spin one after the other, with a cursor under them." \
    "reel|Slot reel|Each letter rolls up like a slot machine reel and stops on the right one." \
    "table|Now Playing table|NOW PLAYING small on top and the name spinning in under it." \
    "alphabet|Name entry|The A-Z bar of a high score entry: the cursor goes to each letter, then END."
}

# marquee_colors: "cor|nome" do modo monocromatico, as do FliperOS primeiro (a
# interface e a abertura), depois as de LED e DMD. As mesmas do MONO_COLORS do
# config/fliperos-dmd.
marquee_colors() {
  printf '%s\n' "orange|Orange" "cyan|Cyan" "pink|Pink" "purple|Purple" "green|Green" "yellow|Yellow" \
    "red|Red" "white|White" "neoncyan|Neon cyan" "magenta|Magenta" "gold|Gold" "amber|Pinball amber" \
    "dmdred|DMD red" "phosphor|Phosphor green" "ice|Ice blue" "blue|Blue" "lime|Lime" "teal|Teal" \
    "violet|Violet" "warmwhite|Warm white"
}

# marquee_sat_methods: "metodo|nome|o que faz": como a saturacao deixa o
# logotipo mais forte (config/fliperos-dmd saturate).
marquee_sat_methods() {
  printf '%s\n' \
    "natural|Natural|Pulls the colours away from grey: every dot keeps its brightness." \
    "hsv|HSV|Scales the saturation of every colour of the logo by the same amount." \
    "vibrance|Vibrance|Boosts the dull colours more than the strong ones." \
    "vivid|Vivid|Saturation plus every lit dot of the logo at full LED brightness."
}

# marquee_logo_levels: "nivel|nome|o que faz" da saturacao (o destaque do
# logotipo na arte; Strong e Max tambem levam o escuro ate o preto).
marquee_logo_levels() {
  printf '%s\n' \
    "off|Off|The art as it was drawn." \
    "soft|Soft|The logo a little stronger, the background a little softer." \
    "medium|Medium|The logo saturated and lit, the background darker and out of focus." \
    "strong|Strong|Only the logo sharp and bright: the background dark, the darks black." \
    "max|Max|The logo at full colour, the rest almost gone: darks go black."
}

# marquee_get theme|intro|show|hiscores|scoreboard|mode|mono|sat_method|fit|logo:
# o valor (ou o padrao).
marquee_get() {
  local value
  # during: o que fica no jogo, numa escolha so (o Durante o jogo): o placar do
  # ArcadeDMD ligado, ou a arte ou o nome (marquee_show).
  if [[ $1 == during ]]; then
    if [[ $(marquee_get arcadedmd) == on ]]; then echo arcadedmd; else marquee_get show; fi
    return
  fi
  value=$(conf_get "marquee_$1" 2> /dev/null) || value=""
  case $1 in
    theme)
      if [[ $value != off ]] && ! marquee_themes | cut -d'|' -f1 | grep -qx -- "$value"; then value=decode; fi
      ;;
    show) [[ $value == title ]] || value=art ;;
    mode) [[ $value == mono ]] || value=color ;;
    mono) marquee_colors | cut -d'|' -f1 | grep -qx -- "$value" || value=orange ;;
    sat_method) marquee_sat_methods | cut -d'|' -f1 | grep -qx -- "$value" || value=natural ;;
    fit) [[ $value == cover ]] || value=contain ;;
    logo) marquee_logo_levels | cut -d'|' -f1 | grep -qx -- "$value" || value=off ;;
    *) [[ $value == off ]] || value=on ;;
  esac
  printf '%s\n' "$value"
}

# marquee_preview [TEMA [on|off]]: a abertura de um jogo no ZeDMD, em segundo
# plano (sem TEMA, o do fliperos.conf).
marquee_preview() {
  [[ -x $MARQUEE_CMD ]] || return 0
  "$MARQUEE_CMD" bg preview "$@" > /dev/null 2>&1 || true
}

# O first to do placar versus (versus_ft=, config/fliperos-versus) e o nome
# de cada jogador nele (versus_p1=, versus_p2=; o config/fliperos-marquee
# os poe no marquee).
VERSUS_FT_MAX=10
VERSUS_NAME_MAX=12

# versus_ft_get: o N do first to (0: desligado).
versus_ft_get() {
  local value
  value=$(conf_get versus_ft 2> /dev/null)
  [[ $value =~ ^[0-9]+$ ]] && ((value <= VERSUS_FT_MAX)) && echo "$((10#$value))" || echo 0
}

# settings_opts: as linhas "nome|descricao" da entrada como as opcoes
# "nome=descricao;..." de um ajuste de escolha.
settings_opts() {
  local name desc opts=""
  while IFS='|' read -r name desc; do
    [[ -n $name ]] && opts+="${opts:+;}$name=${desc//[;=|]/ }"
  done
  printf '%s\n' "$opts"
}

# O Qt WebEngine do motor das telas em HTML (gui/fliperos-ui-shell).
UI_ENGINE_LIB=${FLIPEROS_QTWEBENGINE:-/usr/lib/python3/dist-packages/PyQt5/QtWebEngine.abi3.so}
# O motor em uso: o ui_engine ou o padrao (HTML; o classico ate 2 GB de memoria).
UI_ENGINE_TOOL=${FLIPEROS_UI_ENGINE_TOOL:-/opt/fliperos/bin/fliperos-ui-engine}
ui_engine_current() {
  local value
  value=$("$UI_ENGINE_TOOL" 2> /dev/null) || value=pygame
  [[ $value == web ]] || value=pygame
  echo "$value"
}

# settings_list_marquee: as linhas do Setup > Marquee e do placar versus, as
# mesmas do settings_list. Sozinhas (fliperos-setup --settings marquee), na
# hora: o OSD > Marquee abre sem esperar a lista inteira (uns 9 s no gabinete).
settings_list_marquee() {
  local opts value
  # ── Setup > Marquee (o ZeDMD: config/fliperos-dmd; os eventos: config/fliperos-marquee) ──
  printf 'marquee_theme|Marquee|Title effect|choice|%s|%s;off=Off|How the name of the game comes in on the ZeDMD when it opens, letter by letter like a high score entry. Off: Now Playing and the name, then the art.\n' \
    "$(marquee_get theme)" "$(marquee_themes | cut -d'|' -f1,2 | settings_opts)"
  printf 'marquee_intro|Marquee|NOW PLAYING 3D intro|choice|%s|on=On;off=Off|Before the name, a 3D NOW PLAYING: a coin rolls in and the letters come out of it, spinning.\n' \
    "$(marquee_get intro)"
  printf 'marquee_show|Marquee|DMD content|choice|%s|art=Game art;title=Game name;arcadedmd=ArcadeDMD|What stays on the marquee while the game is open: its art (the name when it has none), its name, or the live score, lives and credits from ArcadeDMD in the MAME and RetroArch games it knows, a scene for each game (from github.com/Byoyoyo/ArcadeDMD; the other games keep the art or the name; never in Matchmaker matches).\n' \
    "$(marquee_get during)"
  printf 'marquee_hiscores|Marquee|High scores|choice|%s|on=On;off=Off|The three best scores of an arcade game when it opens (hi2txt).\n' \
    "$(marquee_get hiscores)"
  printf 'marquee_scoreboard|Marquee|Versus scoreboard|choice|%s|on=On;off=Off|In a versus game the marquee shows the wins and the points of each side; the first to (FT) needs it.\n' \
    "$(marquee_get scoreboard)"
  printf 'marquee_fit|Marquee|Art size|choice|%s|contain=Whole art;cover=Fill the marquee|The game art on the ZeDMD: whole, with black bars when its shape is not 4:1, or filling the whole marquee without stretching (the cut follows the logo).\n' \
    "$(marquee_get fit)"
  # Colours decide o resto: no Original a saturacao e o metodo dela (a arte
  # colorida); no monocromatico, a cor dele.
  printf 'marquee_mode|Marquee|Colours|choice|%s|color=Original;mono=Monochrome|The game art on the ZeDMD in its own colours, or in one colour like a pinball DMD (the brightness of each dot in the colour chosen).\n' \
    "$(marquee_get mode)"
  if [[ $(marquee_get mode) == mono || ${1:-} == all ]]; then
    printf 'marquee_mono|Marquee|Monochrome colour|choice|%s|%s|The colour of the monochrome mode: first the FliperOS ones, then LED and DMD classics.\n' \
      "$(marquee_get mono)" "$(marquee_colors | settings_opts)"
  fi
  if [[ $(marquee_get mode) != mono || ${1:-} == all ]]; then
    printf 'marquee_logo|Marquee|Saturation|choice|%s|%s|Makes the logo of the game art stand out on the ZeDMD: the logo more saturated and lit, the background darker and out of focus (Strong and Max: the darks go black).\n' \
      "$(marquee_get logo)" "$(marquee_logo_levels | cut -d'|' -f1,2 | settings_opts)"
    printf 'marquee_sat_method|Marquee|Saturation method|choice|%s|%s|How the saturation makes the colours of the logo stronger.\n' \
      "$(marquee_get sat_method)" "$(marquee_sat_methods | cut -d'|' -f1,2 | settings_opts)"
  fi
  printf 'marquee.preview|Marquee|Preview on the marquee|action|||Plays the opening of a game on the ZeDMD as it is set now.\n'
  # O first to do placar versus (config/fliperos-versus): quem chega a N
  # vitorias aparece no marquee com WIN! e a serie recomeca.
  opts="0=Off"
  for value in $(seq 1 "$VERSUS_FT_MAX"); do opts+=";$value=FT$value"; done
  printf 'versus_ft|Live screen|Scoreboard: first to (FT)|choice|%s|%s|In a versus game with a scoreboard, the first player to win this many matches gets their name and WIN! on the marquee, and a new set starts from 0 x 0.\n' \
    "$(versus_ft_get)" "$opts"
  printf 'versus_p1|Live screen|Scoreboard: player 1 name|text|%s|%s|The name of player 1 on the marquee scoreboard in first to mode, up to %s letters (empty: P1).\n' \
    "$(conf_get versus_p1 2> /dev/null)" "$VERSUS_NAME_MAX" "$VERSUS_NAME_MAX"
  printf 'versus_p2|Live screen|Scoreboard: player 2 name|text|%s|%s|The name of player 2 on the marquee scoreboard in first to mode, up to %s letters (empty: P2).\n' \
    "$(conf_get versus_p2 2> /dev/null)" "$VERSUS_NAME_MAX" "$VERSUS_NAME_MAX"
}

settings_list() {
  local name desc key label state allowed help opts min max step entry monitor res value level
  # ── Video (Setup > Video Setup) ──
  # O monitor: o preset ou, com o custom do Geometry ativo, o custom (escolher
  # um preset o desfaz, como no Monitor Type).
  monitor=$(conf_get monitor 2> /dev/null) || monitor=""
  opts=$(for entry in "${MONITOR_PRESETS[@]}"; do printf '%s\n' "$entry"; done | settings_opts)
  if [[ -n $monitor ]] && video_custom_active; then
    label=$(monitor_label "$monitor")
    opts="custom=Custom crt_range (on ${label//[;=|]/ });$opts"
    monitor=custom
  fi
  printf 'monitor|Video|Monitor type|choice|%s|%s|The monitor model or its frequencies (15, 25 or 31 kHz): Switchres, MAME and RetroArch follow it, and it picks the boot resolution. It counts after a restart.\n' \
    "$monitor" "$opts"
  # A resolucao de boot (o modo do console, do Setup, do frontend e do
  # desktop), so depois do teste de saidas, que escolheu a saida.
  if conf_get connector > /dev/null 2>&1; then
    res=$(conf_get boot_resolution 2> /dev/null) || res=""
    opts=$(video_resolution_rows | settings_opts)
    if [[ $res == custom ]]; then
      opts="custom=Custom $(conf_get custom_width 2> /dev/null)x$(conf_get custom_height 2> /dev/null) $(conf_get custom_refresh 2> /dev/null) Hz (made on the cabinet)${opts:+;$opts}"
    elif [[ -n $res && ";$opts" != *";$res="* ]]; then
      opts="$res=$(mode_pretty "$res")${opts:+;$opts}"
    elif [[ -z $res && -n $opts ]]; then
      opts="=From the monitor (EDID);$opts"
    fi
    [[ -n $opts ]] &&
      printf 'resolution|Video|Boot resolution|choice|%s|%s|The video mode of the boot, the menus, the frontend and the desktop (the games pick their own). It counts after a restart.\n' \
        "$res" "$opts"
  fi
  # O video de antes da ultima troca (aqui ou no Video Setup): a volta quando
  # o monitor novo fica sem imagem.
  if label=$(video_previous_label); then
    printf 'video.previous|Video|Back to the previous monitor|action|||Back to %s: the monitor and resolution before the last change. Use it when the picture did not come back. It counts after a restart.\n' \
      "${label//|/ }"
  fi
  printf 'orientation|Video|Monitor orientation|choice|%s|horizontal=Horizontal;vertical-cw=Vertical clockwise (rotated right);vertical-ccw=Vertical counter-clockwise (rotated left)|How the monitor is mounted in the cabinet. The boot is prepared again (about a minute); everything follows it after a restart.\n' \
    "$(conf_get orientation 2> /dev/null || echo horizontal)"
  # Video Setup > Screen Switch (lib/screens.sh): onde ela serve, ou ligada.
  if screens_on || screens_available > /dev/null; then
    printf 'screen_switch|Video|Screen switch by the cable|choice|%s|off=Off;on=On|A 15 kHz tube and a 31 kHz monitor (a PC monitor, an EDTV plasma) on the same cable, one at a time: FliperOS reads which one is there and uses its video. Turn it on with the tube on the cable; every start begins in its mode. Swap the cable with the cabinet off. Counts after a restart.\n' \
      "$(screens_on && echo on || echo off)"
  fi
  if (($(mm_count) > 1)); then
    printf 'mm_games|Video|Multi-screen games|choice|%s|on=One screen on each monitor;off=Everything on monitor 1|Games with 2 or 3 screens. Counts after a restart.\n' \
      "$(mm_games_on && echo on || echo off)"
  fi
  printf 'osd|Video|On-screen menu|choice|%s|on=On;off=Off|Volume, filter, geometry and colour over any game: hold Start and Down for a second (Frontend controls > OSD MENU changes it), or press Pause on a keyboard or Play/Pause on a remote.\n' \
    "$([[ $(conf_get osd 2> /dev/null) == off ]] && echo off || echo on)"
  # Video Setup > Colour calibration.
  while IFS='|' read -r key label min max _ step help; do
    printf 'color.%s|Colour|%s|number|%s|%s..%s:%s|%s\n' "$key" "$label" "$(color_get "$key")" "$min" "$max" "$step" "$help"
  done < <(color_table)
  if [[ $(color_caps | sed -n 's/^range //p') != none ]]; then
    printf 'color.range|Colour|RGB range|choice|%s|default=Card default;full=Full (0-255);limited=Limited (16-235)|Full for a PC monitor or CRT, limited for a TV that expects 16-235.\n' \
      "$(r=$(color_range); echo "${r:-default}")"
  fi
  printf 'color.reset|Colour|Back to the defaults|action|||Every colour setting back to the default: the picture exactly as the card sends it.\n'
  # Video Setup > Scanlines, so com um monitor de 31 kHz.
  if scanlines_available; then
    printf 'scanlines|Scanlines|Scanlines|choice|%s|off=Off;on=On|Dark gaps between the game lines, as on a 15 kHz tube. Counts at once, even in a game that is open.\n' \
      "$(scanlines_on && echo on || echo off)"
    while IFS='|' read -r key label min max _ step help; do
      printf 'scanline.%s|Scanlines|%s|number|%s|%s..%s:%s|%s\n' "$key" "$label" "$(scanline_get "$key")" "$min" "$max" "$step" "$help"
    done < <(scanline_table)
    printf 'scanline.reset|Scanlines|Back to the defaults|action|||Darkness, thickness, line height and boost back to the default.\n'
  fi
  # Video Setup > Screen filter, so numa tela de LED/LCD (no tubo nem aparece).
  if shader_available; then
    printf 'shader|Screen filter|Screen filter|choice|%s|%s|A RetroArch shader over everything (games, menus, frontend): a tube look on a flat screen. Counts at once.\n' \
      "$(shader_get)" "$(shader_choices | awk -F'|' '{ printf "%s%s=%s", (NR > 1 ? ";" : ""), $1, $2 }')"
  fi
  # Video Setup > Interlaced hacks.
  while IFS='|' read -r key label state help allowed level; do
    opts=""
    [[ ,$allowed, == *,240p,* ]] && opts+="240p=640x240;"
    [[ ,$allowed, == *,filter,* ]] && opts+="filter=Interlaced filter;"
    [[ ,$allowed, == *,pure,* ]] && opts+="pure=Interlaced pure;"
    printf 'mode480.%s|Interlaced hacks|%s|choice|%s|%s|%s\n' "$key" "$label" "$state" "${opts%;}" "$help"
    printf 'deflicker.%s|Interlaced hacks|%s: filter level|choice|%s|light=Light;powervr=Naomi anti-flicker;medium=Medium;strong=Strong|The flicker filter level when Interlaced filter is marked.\n' \
      "$key" "$label" "$level"
  done < <(mode480_rows)
  # ── Audio (Setup > Audio Setup; o volume fica no Frontend) ──
  opts=$(audio_devices | while IFS='|' read -r name desc; do printf '%s|%s\n' "${name/,/_}" "$desc"; done | settings_opts)
  if [[ -n $opts ]]; then
    name=$(audio_current)
    printf 'audio_card|Audio|Sound card|choice|%s|%s|The card used by the system and the emulators. Games opened after the change use it.\n' \
      "${name/,/_}" "$opts"
  fi
  printf 'audio_output|Audio|Stereo or mono|choice|%s|stereo=Stereo;mono=Mono|Mono plays the same sound on both speakers: use it with a single speaker. Games opened after the change use it.\n' \
    "$(audio_output_mode)"
  printf 'mame_latency|Audio|MAME audio latency|number|%s|0..50:0.5|GroovyMAME audio latency (0 = default). Lower responds faster; raise it if the sound crackles.\n' \
    "$(audio_mame_latency)"
  printf 'menu_sounds|Audio|Menu sounds|choice|%s|on=On;off=Off|All the menu sounds on or off. Each event has its own sound and volume, in the Setup (Audio > Menu sounds).\n' \
    "$(menu_sounds_state)"
  printf 'audio.test|Audio|Test sound|action|||A voice on the cabinet speakers: if it is heard, the sound card is the right one.\n'
  # ── GunCon 2 (Setup > Joysticks > GunCon 2), menos a calibracao (os alvos na tela) ──
  printf 'gun_flash|GunCon 2|Screen flash|choice|%s|pulse=Pulse (two light frames on each shot);hold=Hold (light while the trigger is held);off=Off|A CRT gun only finds its aim where the screen is lit: the flash lights it on a shot, so dark parts hit and off screen reloads. Counts at once, even in a game that is open.\n' \
    "$(gunflash_mode)"
  while IFS='|' read -r key label min max _ step help; do
    printf 'gun.%s|GunCon 2|%s|number|%s|%s..%s:%s|%s\n' "$key" "$label" "$(gun_get "$key")" "$min" "$max" "$step" "$help"
  done < <(gun_table)
  printf 'gun_offscreen_reload|GunCon 2|Off-screen reload button|choice|%s|on=On;off=Off|Off the screen the trigger also presses the reload button of Flycast, RetroArch and Keisho.\n' \
    "$(gun_reload_on && echo on || echo off)"
  printf 'gun.reset|GunCon 2|Back to the defaults|action|||Flash, numbers and the reload button back to the defaults. The calibration stays.\n'
  # ── Joysticks > Controller light (lib/buttons.sh) ──
  opts=$(padcolor_table | while IFS='|' read -r name label value; do printf '%s|%s\n' "$value" "$label"; done | settings_opts)
  value=$(padcolor_get)
  # Uma cor fora da tabela (#RRGGBB digitado a mao) continua escolhida.
  [[ ";$opts;" == *";$value="* || $value == off ]] || opts="$value=#$value;$opts"
  # Joysticks > Controllers / Arcade panel > Keyboard encoder (screen_keyboard_encoder).
  printf 'kbenc|Joysticks|MAME keyboard encoder|choice|%s|on=On;off=Off|An arcade encoder that acts as a USB keyboard and sends the MAME keys of two players (player 1: arrows, Ctrl, Alt, Space, Shift, Z, X, 1 start, 5 coin). On, nothing needs mapping: players 1 and 2 use the MAME keys in all the emulators, and a controller that was player 1 or 2 moves to the next free player.\n' \
    "$(buttons_keyboard_on && echo on || echo off)"
  printf 'padcolor|Joysticks|Controller light|choice|%s|%s;off=Off|The light colour of DualSense, DualShock 4 and 8BitDo Ultimate 2 (an 8BitDo on Bluetooth saves it once plugged in by USB cable). Off: the controller keeps its own.\n' \
    "$value" "$opts"
  # ── Joysticks > Haptic events (lib/buttons.sh) ──
  printf 'haptic|Joysticks|Haptic strength|choice|%s|low=Low;on=On;high=High;off=Off|The force of every vibration of modern controllers (low is half, high one and a half; off silences every event, also game start and end).\n' \
    "$(haptic_strength_get)"
  opts="off=Off;$(haptic_presets | awk -F'|' '{ print $1 "|" $1 ": " $2 }' | settings_opts)"
  while IFS='|' read -r key label _ help; do
    printf 'haptic.%s|Joysticks|Haptic: %s|choice|%s|%s|%s Picking a preset plays it on the connected controllers.\n' \
      "$key" "$label" "$(haptic_get "$key")" "$opts" "$help"
  done < <(haptic_events)
  # ── A tela ao vivo (config/fliperos-stream) e o marquee para o OBS ──
  if [[ -x $STREAM_GO2RTC ]]; then
    printf 'stream_audio|Live screen|Live screen sound|choice|%s|off=Off;on=On|A copy of the sound for the live screen (an ALSA loopback on the card clock). Games opened after the change get it.\n' \
      "$(audio_stream_enabled && echo on || echo off)"
    printf 'stream_quality|Live screen|Live screen quality|choice|%s|light=Light (weak Wi-Fi);normal=Normal;high=High;max=Maximum (network cable)|The picture of the live screen: more quality takes more network and CPU. It counts from the next connection.\n' \
      "$(conf_get stream_quality 2> /dev/null | grep -xE 'light|high|max' || echo normal)"
  fi
  printf 'marquee_overlay|Live screen|Marquee overlay for OBS|choice|%s|off=Off;on=On|The marquee of the game on screen as a page for an OBS Browser Source (the address is on the Live page of the panel).\n' \
    "$(marquee_overlay_enabled && echo on || echo off)"
  settings_list_marquee
  # ── System (Setup > System, e o Frontend de Setup > Games) ──
  name=$(cabinet_name_py default 2> /dev/null) || name=""
  printf 'cabinet_name|System|Cabinet name|text|%s|%s|The name the other cabinets on the network see in party and link play. Up to %s letters and numbers; empty: %s.\n' \
    "$(conf_get cabinet_name 2> /dev/null)" "$CABINET_NAME_MAX" "$CABINET_NAME_MAX" "${name:-a fruit or animal name}"
  opts=$(region_zones | while IFS= read -r value; do printf '%s|%s\n' "$value" "${value//_/ }"; done | settings_opts)
  [[ -n $opts ]] &&
    printf 'timezone|System|Time zone|choice|%s|%s|The clock of this cabinet.\n' "$(region_timezone)" "$opts"
  printf 'keyboard|System|Keyboard layout|choice|%s|%s|The keyboard of the console and the desktop. The desktop uses it from the next time it opens.\n' \
    "$(region_keyboard)" "$(region_keyboards | settings_opts)"
  opts=$(launcher_available | settings_opts)
  # O jogo direto no boot, quando um ja foi escolhido (no Setup ou na pagina do
  # jogo no painel web).
  if [[ -s $BOOTGAME_FILE ]]; then
    name=$(bootgame_label)
    opts+=";game=A game: ${name//[;=|]/ }"
  fi
  # O boot pela midia, quando um drive ja foi escolhido (Setup > Frontend).
  if conf_get boot_media > /dev/null; then
    opts+=";physical=Boot from media"
  fi
  printf 'launcher|System|What starts when the cabinet turns on|choice|%s|%s|The default launcher (Setup > Frontend). To open one game, use Open at power on on its page in Frontend. Counts from the next boot.\n' \
    "$(launcher_current)" "$opts"
  # O boot pela midia (Setup > Frontend > Boot from media, screen_bootmedia): o
  # drive escolhido ja vira o que abre ao ligar.
  opts=$(bootmedia_drives | settings_opts)
  value=off
  [[ $(launcher_current) == physical ]] && { value=$(conf_get boot_media) || value=sr0; }
  printf 'boot_media|System|Boot from media|choice|%s|off=Off;%s|The FliperOS frontend opens on the disc in this drive, or the cartridge in the OSCR; with none, the screen asks for one. Choosing a drive makes it what starts when the cabinet turns on; Off goes back to the FliperOS frontend.\n' \
    "$value" "$opts"
  # O motor do frontend do FliperOS (Setup > Frontend > FliperOS frontend > HTML themes): o
  # classico ou as telas em HTML, so com o Qt WebEngine instalado.
  if [[ -e ${THEME_ENGINE:-$UI_ENGINE_LIB} ]]; then
    value=$(ui_engine_current)
    printf 'ui_engine|System|FliperOS frontend engine|choice|%s|pygame=Classic;web=HTML themes (beta)|The FliperOS frontend drawn by the classic engine or by an HTML theme (the graphics card draws it; the themes are in Themes). If a theme does not open, the classic one opens. Counts the next time the frontend opens.\n' \
      "$value"
  fi
  # O video antes do frontend (Setup > Frontend > Intro video).
  printf 'intro_video|System|Intro video|choice|%s|on=On;off=Off|A video on the tube before the frontend opens; any button skips it. The videos go in the folder media/fliperos-intro of the FliperOS share.\n' \
    "$(intro_state)"
  opts="random=Random"
  while IFS= read -r name; do
    opts+=";${name//[;=|]/_}=${name//[;=|]/ }"
  done < <(intro_videos)
  value=$(intro_file)
  printf 'intro_video_file|System|Intro video file|choice|%s|%s|The video that plays, or a different one of the folder each time (Random).\n' \
    "$([[ -n $value ]] && printf '%s' "${value//[;=|]/_}" || echo random)" "$opts"
  printf 'intro_video_volume|System|Intro video volume|number|%s|0..100:1|The sound of the intro video (0 = silent).\n' \
    "$(intro_volume)"
  opts=$(splash_list | settings_opts)
  if [[ -n $opts ]]; then
    printf 'splash|System|Boot splash|choice|%s|%s|The picture while the cabinet boots (Setup > Splash screen, where the preview is). The boot image is rebuilt: about a minute.\n' \
      "$(splash_current 2> /dev/null)" "$opts"
  fi
  printf 'latency|System|Latency mode|choice|%s|standard=Standard;low=Low latency|The emulator settings apply now; the kernel settings after a restart.\n' \
    "$(latency_mode)"
  printf 'debug|System|Debug mode|choice|%s|off=Off;on=On (show all text)|Frontends and emulators follow it now; the boot, after a restart.\n' \
    "$(debug_enabled && echo on || echo off)"
  printf 'usage_report|System|Usage report|choice|%s|on=On;off=Off|An anonymous report once a day for the FliperOS statistics: versions, hardware, monitor, controllers, emulators and the games played. No name, address or personal file.\n' \
    "$(usage_report_state)"
  # ── Services (Setup > System > Services) ──
  while IFS='|' read -r key label state help; do
    printf 'service.%s|Services|%s|choice|%s|boot=Boot;after=After boot;off=Off|%s\n' "$key" "$label" "$state" "$help"
  done < <(services_rows)
  # ── Power, por ultimo ──
  printf 'power.reboot|Power|Restart the cabinet|action|||The game on screen closes and the cabinet restarts. The panel comes back in about a minute.\n'
  printf 'power.poweroff|Power|Turn off the cabinet|action|||The game on screen closes and the cabinet turns off. It is turned on again at the cabinet.\n'
}

# settings_boot: a linha do kernel de novo (o debug, a latencia), como as
# telas: so no sistema instalado.
settings_boot() {
  is_installed && ! is_live || return 0
  boot_apply
}

# settings_video: o Xorg e a linha do kernel de novo, como ao fechar o Video
# Setup com algo mudado (vale no proximo boot).
settings_video() {
  is_installed && ! is_live || return 0
  xorg_generate
  boot_apply
}

# settings_set CHAVE VALOR. Status 2: chave ou valor que nao existe.
settings_set() {
  local key=$1 value=$2 name before uid file
  case $key in
    launcher)
      if [[ $value == game && -s $BOOTGAME_FILE ]]; then
        launcher_set game
        return 0
      fi
      if [[ $value == physical ]] && conf_get boot_media > /dev/null; then
        launcher_set physical
        return 0
      fi
      while IFS='|' read -r name _; do
        if [[ $name == "$value" ]]; then
          launcher_set "$value"
          return 0
        fi
      done < <(launcher_available)
      return 2
      ;;
    latency)
      [[ $value == standard || $value == low ]] || return 2
      latency_apply "$value" && settings_boot
      ;;
    debug)
      [[ $value == on || $value == off ]] || return 2
      debug_set "$value"
      settings_boot
      ;;
    usage_report)
      [[ $value == on || $value == off ]] || return 2
      usage_report_set "$value"
      ;;
    intro_video)
      intro_set "$value" || return 2
      ;;
    intro_video_file)
      if [[ $value == random ]]; then
        intro_set_file ""
        return 0
      fi
      while IFS= read -r name; do
        if [[ ${name//[;=|]/_} == "$value" ]]; then
          intro_set_file "$name"
          return 0
        fi
      done < <(intro_videos)
      return 2
      ;;
    intro_video_volume)
      intro_set_volume "$value" || return 2
      ;;
    ui_engine)
      [[ $value == pygame || ($value == web && -e ${THEME_ENGINE:-$UI_ENGINE_LIB}) ]] || return 2
      conf_set ui_engine "$value"
      ;;
    menu_sounds)
      [[ $value == on || $value == off ]] || return 2
      menu_sounds_set "$value"
      ;;
    stream_audio)
      [[ ($value == on || $value == off) && -x $STREAM_GO2RTC ]] || return 2
      audio_stream_set "$value"
      ;;
    stream_quality)
      [[ $value =~ ^(light|normal|high|max)$ && -x $STREAM_GO2RTC ]] || return 2
      conf_set stream_quality "$value"
      ;;
    marquee_overlay)
      [[ $value == on || $value == off ]] || return 2
      conf_set marquee_overlay "$value"
      # Os avisos dos frontends (os scripts do ES-DE, o plugin do Attract-Mode
      # Plus), que sem Pixelcade nem ZeDMD ainda nao estao la; como o jogador,
      # para os arquivos do ES-DE continuarem dele.
      # E o jogo que ja esta aberto (ligado no meio de uma live): sem
      # isto, a pagina so mostrava algo no proximo jogo.
      if [[ $value == on && -x $FLIPEROS_BIN/fliperos-marquee ]]; then
        runuser -u "$FLIPEROS_USER" -- "$FLIPEROS_BIN/fliperos-marquee" frontends >> "$FLIPEROS_LOG" 2>&1 || true
        runuser -u "$FLIPEROS_USER" -- env XDG_RUNTIME_DIR="/run/user/$(id -u "$FLIPEROS_USER")" \
          "$FLIPEROS_BIN/fliperos-marquee" now >> "$FLIPEROS_LOG" 2>&1 || true
      fi
      # Os detectores de placar do Fightcade (config/fliperos-versus) so eram
      # baixados ao instalar o Pixelcade ou o ZeDMD: sem eles o marquee e a
      # previa do painel nunca tinham placar. Em segundo plano (leva segundos
      # e o pedido nao espera), so se ainda nao estao la.
      if [[ $value == on && -x $FLIPEROS_BIN/fliperos-versus ]]; then
        local detectors
        detectors=$(getent passwd "$FLIPEROS_USER" | cut -d: -f6)/.local/share/fliperos/versus-detectors
        compgen -G "$detectors/*.inf" > /dev/null || {
          runuser -u "$FLIPEROS_USER" -- "$FLIPEROS_BIN/fliperos-versus" fetch >> "$FLIPEROS_LOG" 2>&1 < /dev/null &
          disown
        }
      fi
      ;;
    monitor)
      # Como o Video Setup > Monitor Type: o mesmo preset com o custom ativo
      # volta a ele (o Reset Geometry); outro preset refaz o modo de boot.
      # "custom" so e valor enquanto ja esta em uso (o crt_range e feito no tubo
      # ou digitado na Geometria).
      if [[ $value == custom ]]; then
        video_custom_active && return 0
        return 2
      fi
      monitor_known "$value" || return 2
      name=$(conf_get monitor 2> /dev/null) || name=""
      [[ $value == "$name" ]] && ! video_custom_active && ! video_boot_mode_missing && return 0
      before=$(video_snapshot)
      if [[ $value == "$name" ]]; then
        geometry_reset
      else
        video_reconfigure_monitor "$value" || return 1
      fi
      video_snapshot_keep "$before"
      settings_video
      ;;
    resolution)
      # Como o Video Setup > Resolution, sem a personalizada (ela testa o modo
      # na grade, no tubo): um modo da lista, que o monitor de agora aceita.
      conf_get connector > /dev/null 2>&1 || return 2
      name=$(conf_get boot_resolution 2> /dev/null) || name=""
      [[ $value == "$name" ]] && return 0
      [[ -n $value ]] && video_resolution_rows | cut -d"|" -f1 | grep -qxF -- "$value" || return 2
      before=$(video_snapshot)
      video_set_resolution "$value" || return 1
      video_snapshot_keep "$before"
      settings_video
      ;;
    video.previous)
      video_previous_restore || return 2
      settings_video
      ;;
    marquee_theme)
      [[ $value == off ]] || marquee_themes | cut -d'|' -f1 | grep -qx -- "$value" || return 2
      conf_set marquee_theme "$value"
      ;;
    marquee_show)
      # (o ArcadeDMD e uma das escolhas: a arte ou o nome o desligam, ele
      # liga e deixa a arte ou o nome para os jogos que nao conhece)
      case $value in
        arcadedmd) conf_set marquee_arcadedmd on ;;
        art | title) conf_set marquee_show "$value" && conf_set marquee_arcadedmd off ;;
        *) return 2 ;;
      esac
      ;;
    marquee_intro | marquee_hiscores | marquee_scoreboard | marquee_arcadedmd)
      [[ $value == on || $value == off ]] || return 2
      conf_set "$key" "$value"
      ;;
    marquee_mode)
      [[ $value == color || $value == mono ]] || return 2
      conf_set marquee_mode "$value"
      ;;
    marquee_fit)
      [[ $value == contain || $value == cover ]] || return 2
      conf_set marquee_fit "$value"
      ;;
    marquee_logo)
      marquee_logo_levels | cut -d'|' -f1 | grep -qx -- "$value" || return 2
      conf_set marquee_logo "$value"
      ;;
    marquee_mono | marquee_sat_method)
      case $key in
        marquee_mono) marquee_colors ;;
        *) marquee_sat_methods ;;
      esac | cut -d'|' -f1 | grep -qx -- "$value" || return 2
      conf_set "$key" "$value"
      ;;
    marquee.preview)
      marquee_preview
      ;;
    versus_ft)
      [[ $value =~ ^[0-9]+$ ]] && ((value <= VERSUS_FT_MAX)) || return 2
      conf_set versus_ft "$((10#$value))"
      ;;
    screen_switch)
      # Como o Video Setup > Screen Switch: liga com o tubo de 15 kHz no cabo e
      # escolhido; desliga so com ele no cabo (lib/screens.sh).
      case $value in
        on)
          screens_on && return 0
          screens_available > /dev/null && screens_home_ok > /dev/null || return 2
          is_installed && ! is_live || return 2
          screens_enable || return 1
          ;;
        off)
          screens_on || return 0
          screens_away && return 2
          screens_disable || return 1
          ;;
        *) return 2 ;;
      esac
      ;;
    versus.reset)
      # O Reset do cartao Marquee do painel: o fliperos-versus do jogo aberto
      # ve o arquivo mudar e zera a serie (sem jogo, nada a zerar).
      [[ $value == 1 ]] || return 2
      file=${VERSUS_RESET_FILE:-}
      if [[ -z $file ]]; then
        uid=$(id -u "$FLIPEROS_USER" 2> /dev/null) || return 1
        file=/run/user/$uid/fliperos-versus.reset
      fi
      [[ -d ${file%/*} ]] || return 0
      touch "$file" || return 1
      ((EUID == 0)) && chown "$FLIPEROS_USER:" "$file" 2> /dev/null
      return 0
      ;;
    versus_p1 | versus_p2)
      # Letras, numeros, espaco e - _ . (o nome vai para o painel de LED e
      # para uma linha do fliperos.conf).
      value=$(printf '%s' "$value" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')
      ((${#value} <= VERSUS_NAME_MAX)) && [[ $value =~ ^[[:alnum:]\ ._-]*$ ]] || return 2
      conf_set "$key" "$value"
      ;;
    cabinet_name)
      value=$(printf '%s' "$value" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')
      ((${#value} <= CABINET_NAME_MAX)) || return 2
      cabinet_name_set "$value"
      ;;
    timezone)
      region_timezone_set "$value"
      ;;
    keyboard)
      region_keyboard_set "$value"
      ;;
    orientation)
      [[ $value =~ ^(horizontal|vertical-cw|vertical-ccw)$ ]] || return 2
      [[ $value == "$(conf_get orientation 2> /dev/null || echo horizontal)" ]] && return 0
      # Como o Video Setup > Monitor Orientation: o console agora, o boot (o
      # splash girado, o console em pe), os filtros de ROMs e, ao sair, o
      # Xorg e a linha do kernel.
      orientation_apply "$value"
      orientation_boot "$value" || return 1
      downloader_filter_orientation
      settings_video
      ;;
    splash)
      [[ -n $value ]] && splash_list | cut -d"|" -f1 | grep -qxF "$value" || return 2
      [[ $value == "$(splash_current 2> /dev/null)" ]] && return 0
      splash_set "$value"
      ;;
    mm_games)
      [[ ($value == on || $value == off) && $(mm_count) -gt 1 ]] || return 2
      mm_set_games "$value"
      # Os .ini do GroovyMAME para os jogos de varias telas (screen_mm_changed).
      [[ $value == off ]] || mm_mame_prepare || log_info "settings: mm_mame_prepare falhou"
      settings_video
      ;;
    audio_card)
      [[ $value =~ ^[0-9]+_[0-9]+$ ]] && audio_devices | cut -d"|" -f1 | grep -qxF "${value/_/,}" || return 2
      audio_set_default "${value/_/,}"
      ;;
    audio_output)
      audio_set_output "$value" || return 2
      ;;
    mame_latency)
      audio_set_mame_latency "$value" || return 2
      ;;
    gun_flash)
      gunflash_set "$value" || return 2
      ;;
    gun_offscreen_reload)
      gun_reload_set "$value" || return 2
      ;;
    boot_media)
      [[ $value == off ]] || bootmedia_drives | cut -d'|' -f1 | grep -qxF -- "$value" || return 2
      bootmedia_set "$value" || return 1
      ;;
    kbenc)
      [[ $value == on || $value == off ]] || return 2
      [[ $(buttons_set_keyboard mame "$value" "Keyboard encoder") == ok ]] || return 1
      buttons_apply || return 1
      ;;
    padcolor)
      padcolor_set "$value" || return 2
      ;;
    haptic)
      haptic_strength_set "$value" || return 2
      ;;
    haptic.*)
      haptic_set "${key#haptic.}" "$value" || return 2
      ;;
    gun.reset)
      gun_reset
      ;;
    gun.*)
      [[ -n $(gun_field "${key#gun.}" 3) ]] || return 2
      gun_set "${key#gun.}" "$value" || return 2
      ;;
    audio.test)
      audio_test
      ;;
    power.reboot | power.poweroff)
      # Depois da resposta: o painel recebe o 200 antes de o gabinete sair.
      systemd-run --on-active=2 --unit=fliperos-web-power systemctl "${key#power.}" >> "$FLIPEROS_LOG" 2>&1
      ;;
    service.*)
      [[ -n $(services_field "${key#service.}" 1) && " ${SERVICE_STATES[*]} " == *" $value "* ]] || return 2
      services_set "${key#service.}" "$value"
      ;;
    mode480.*)
      [[ -n $(mode480_field "${key#mode480.}" 1) ]] || return 2
      mode480_set "${key#mode480.}" "$value" || return 2
      ;;
    deflicker.*)
      [[ -n $(mode480_field "${key#deflicker.}" 1) && " light powervr medium strong " == *" $value "* ]] || return 2
      mode480_set "${key#deflicker.}" "$(mode480_state "${key#deflicker.}")" "$value"
      ;;
    level.*)
      # A OSD (config/fliperos-osd): o nivel pelo nome do programa aberto ou
      # do core, que a camada conhece; a linha "other" e a dos outros.
      [[ " $DEFLICKER_LEVELS " == *" $value "* ]] || return 2
      name=$(mode480_key_of "${key#level.}")
      if [[ $value == off ]]; then
        mode480_set "$name" pure || return 2
      else
        mode480_set "$name" filter "$value" || return 2
      fi
      ;;
    osd)
      [[ $value == on || $value == off ]] || return 2
      conf_set osd "$value"
      ;;
    osd_combo)
      # O atalho da OSD (Frontend controls > OSD MENU): os comandos do Button
      # mapping, "start+down" ou de jogadores diferentes "1:start+2:start";
      # vazio, nenhum. A OSD o rele sozinha.
      [[ -z $value || $value =~ ^([0-9]+:)?[a-z0-9]+(\+([0-9]+:)?[a-z0-9]+)*$ ]] || return 2
      conf_set osd_combo "$value"
      ;;
    osd_key)
      # As teclas dela, como codigos do evdev ("119,164,201,207"); vazio, 0.
      [[ -z $value || $value =~ ^[0-9]+(,[0-9]+)*$ ]] || return 2
      conf_set osd_key "${value:-0}"
      ;;
    color.reset)
      color_reset
      color_apply > /dev/null 2>&1 || true
      ;;
    color.range)
      [[ $value == default ]] && value=""
      color_range_set "$value" || return 2
      color_apply > /dev/null 2>&1 || true
      ;;
    color.*)
      color_set "${key#color.}" "$value" || return 2
      # Na placa agora, mesmo com um jogo aberto (o fliperos-color usa o
      # descritor do dono do video); a saturacao e o matiz por software, a
      # camada GL do jogo rele do fliperos.conf.
      color_apply > /dev/null 2>&1 || true
      ;;
    scanlines)
      scanlines_available && scanlines_set_on "$value" || return 2
      ;;
    scanline.reset)
      scanlines_available || return 2
      scanline_reset
      ;;
    scanline.*)
      # A camada GL ou Vulkan do jogo aberto rele do fliperos.conf.
      scanlines_available && scanline_set "${key#scanline.}" "$value" || return 2
      ;;
    shader)
      # A camada do programa aberto rele o fliperos.conf: vale na hora.
      shader_set "$value" || return 2
      ;;
    *) return 2 ;;
  esac
}

# ── O resto do Setup no painel web ───────────────────────────────
# O Setup do painel (config/web/setup.js) mostra a arvore inteira do Setup.
# Daqui: os itens que so aparecem em alguns gabinetes (os mesmos do Video
# Setup e do Joysticks) e o que da para mudar de longe sem tela: Quirks,
# Folders, os frontends da pessoa, Bluetooth, System Update e a AttractPlus
# ROM List. O que precisa do tubo o painel abre no gabinete
# (screens/panel.sh, --screen).

# setup_driver_hint: a dica do Video driver quando a placa tem escolha (AMD
# que aceita os dois drivers, ou NVIDIA). Status 1: sem escolha.
setup_driver_hint() {
  if [[ -n $(drm_dual_amd_cards) ]]; then
    echo "radeon (tested on the CRT) or amdgpu (with Vulkan)."
  elif nvidia_card > /dev/null; then
    echo "nouveau or NVIDIA's own driver (native 15 kHz, 3D speed)."
  else
    return 1
  fi
}

# setup_lowdot_hint: a dica do Low resolutions, o grid de dotclock baixo com
# uma NVIDIA (nouveau) na saida principal, ou numa DisplayPort (o conversor
# decide). Status 1: nao se aplica.
setup_lowdot_hint() {
  local conn
  conn=$(conf_get connector 2> /dev/null) || conn=""
  if [[ $conn == DP-* ]] && drm_output_low_dotclock_testable "$(video_conf_card)" "$conn" 2> /dev/null; then
    echo "Test if the DisplayPort converter shows native 15 kHz modes."
  elif drm_card_low_dotclock_testable "$(conf_get card 2> /dev/null)" 2> /dev/null; then
    echo "NVIDIA: test if this card shows native 15 kHz modes."
  else
    return 1
  fi
}

# setup_firmware_hint: o ATOM-15, so numa placa AMD e no sistema instalado.
setup_firmware_hint() {
  is_installed && ! is_live && atom15_card > /dev/null 2>&1 || return 1
  echo "15 kHz from power on. Rewrites the card's BIOS: at your own risk."
}

# setup_items: "item|ID|0 ou 1" dos itens que dependem do gabinete e
# "info|ID|TEXTO" do que o painel mostra junto de um item.
setup_items() {
  local hint
  printf 'item|scanlines|%d\n' "$(scanlines_available && echo 1 || echo 0)"
  printf 'item|shader|%d\n' "$(shader_available && echo 1 || echo 0)"
  hint=$(setup_driver_hint) && printf 'item|driver|1\ninfo|driver|%s\n' "$hint" || echo "item|driver|0"
  hint=$(setup_lowdot_hint) && printf 'item|lowdot|1\ninfo|lowdot|%s\n' "$hint" || echo "item|lowdot|0"
  hint=$(setup_firmware_hint) && printf 'item|firmware|1\ninfo|firmware|%s\n' "$hint" || echo "item|firmware|0"
  printf 'item|bluetooth|%d\n' "$(bluetooth_present && echo 1 || echo 0)"
  printf 'item|romlist|%d\n' "$(launcher_installed attractplus && echo 1 || echo 0)"
  printf 'info|monitors|%s\n' "$(mm_count)"
  printf 'info|buttons|%s\n' "$(buttons_players_line 2> /dev/null | tr '\n|' '  ')"
  printf 'info|lpt|%s\n' "$(lpt_current)"
  printf 'info|latency|%s\n' "$(latency_mode)"
  return 0
}

# quirks_cli list|devices|add NOME CODIGO|delete CODIGO (Setup > System >
# Quirks): add e delete levam os quirks para a linha do kernel, como as telas.
# Status: 1 codigo invalido, 2 pedido errado (ou ja ha 4 do usbhid: "max" na
# saida), 3 o dispositivo ja tem quirk.
quirks_cli() {
  local rc
  case ${1:-} in
    list) quirks_list ;;
    devices) quirks_usb_devices | sed 's/  /|/' ;;
    add)
      [[ -n ${3:-} ]] || return 1
      quirk_add "${2:-}" "$3"
      rc=$?
      ((rc == 2)) && echo "max=$QUIRKS_MAX"
      ((rc == 0)) || return "$rc"
      settings_boot
      ;;
    delete)
      quirks_list | cut -d'|' -f1 | grep -qxF -- "${2:-}" || return 2
      quirk_delete "$2" || return 1
      settings_boot
      ;;
    *) return 2 ;;
  esac
}

# folders_cli list [PASTA] | link PASTA ALVO | unlink PASTA | shown PASTA (Setup >
# Games > Folders). list: "pasta|estado|alvo|tem pastas dentro|descricao" das
# raizes, ou das pastas de dentro da PASTA. link e unlink imprimem o motivo de uma
# recusa (status 1) e, com as pastas de jogos ou de arte, refazem o frontend.
# cloud-export e cloud-restore: a lista das custom folders do backup na nuvem
# (lib/folders.sh); cloud-restore imprime "restored=PASTA" de cada uma.
folders_cli() {
  local rel rc=0
  case ${1:-} in
    list)
      if [[ -n ${2:-} ]]; then
        folders_known "$2" || return 2
        rel=$(folders_children "$2")
      else
        rel=$(folders_list)
      fi
      while IFS= read -r rel; do
        [[ -n $rel ]] || continue
        printf '%s|%s|%s|%d|%s\n' "$rel" "$(folders_state "$rel")" "$(folders_target "$rel" 2> /dev/null)" \
          "$(folders_container "$rel" && echo 1 || echo 0)" "$(folders_description "$rel" | tr '|\n' '  ')"
      done <<< "$rel"
      printf 'start|%s\n' "$(folders_browse_start)"
      ;;
    link)
      folders_known "${2:-}" && [[ -n ${3:-} ]] || return 2
      if ! folders_link "$2" "$3"; then
        echo "${FOLDERS_ERROR:-Could not link the folder (details in the log).}"
        return 1
      fi
      [[ -n $FOLDERS_KEPT ]] && echo "kept=${FOLDERS_KEPT/#$FOLDERS_HOME/\~}"
      folders_cli_refresh "$2"
      ;;
    unlink)
      folders_known "${2:-}" || return 2
      folders_unlink "$2" || rc=$?
      if ((rc == 1)); then
        echo "${FOLDERS_ERROR:-Could not unlink the folder (details in the log).}"
        return 1
      fi
      ((rc == 2)) && echo "new=1"
      folders_cli_refresh "$2"
      ;;
    shown)
      # Como a pasta aparece nos textos: o caminho, e onde ela esta de verdade
      # quando e um atalho para outro disco (folders_shown).
      folders_known "${2:-}" || return 2
      folders_shown "$2"
      ;;
    cloud-export)
      # O backup na nuvem (config/fliperos-cloud), antes de cada passada.
      folders_cloud_export
      ;;
    cloud-restore)
      # Depois de receber da nuvem: as custom folders que faltam aqui.
      local refresh=""
      while IFS= read -r rel; do
        [[ -n $rel ]] || continue
        echo "restored=$rel"
        [[ -n $refresh || ! ($rel == roms* || $rel == media*) ]] || refresh=$rel
      done < <(folders_cloud_restore)
      [[ -z $refresh ]] || folders_cli_refresh "$refresh"
      ;;
    *) return 2 ;;
  esac
  return 0
}

# folders_cli_refresh PASTA: as pastas de jogos e de arte mudaram de lugar,
# o frontend padrao le de novo (o screen_folders_refresh sem a tela).
folders_cli_refresh() {
  [[ $1 == roms || $1 == roms/* || $1 == media || $1 == media/* ]] || return 0
  frontends_configure "$(launcher_current)" >> "$FLIPEROS_LOG" 2>&1
  return 0
}

# frontends_cli list|save NOME ROTULO COMANDO|delete NOME (Setup > Games >
# Frontend > a custom frontend). list: "nome|rotulo|comando|instalado".
# save com NOME vazio cria um novo e imprime o nome dele. Status 2: pedido
# errado; 1: rotulo ou comando que nao serve.
frontends_cli() {
  local name label
  case ${1:-} in
    list)
      while IFS='|' read -r name label; do
        [[ -n $name ]] || continue
        printf '%s|%s|%s|%d\n' "$name" "$label" "$(launcher_field "$name" 3)" \
          "$(launcher_installed "$name" && echo 1 || echo 0)"
      done < <(launcher_custom_list)
      ;;
    save)
      [[ -z ${2:-} ]] || launcher_custom "$2" || return 2
      launcher_custom_save "${2:-}" "${3:-}" "${4:-}" || return 1
      ;;
    delete)
      launcher_custom "${2:-}" || return 2
      launcher_custom_delete "$2"
      ;;
    available)
      # Os da lista do Setup > Frontend que ainda nao estao instalados:
      # "NOME|ROTULO|package ou fetch|MOTIVO de nao abrir nesta placa".
      local how reason
      while IFS='|' read -r name label; do
        [[ $name == game || $name == physical ]] && continue
        launcher_custom "$name" && continue
        launcher_installed "$name" && continue
        if [[ -n $(launcher_fetcher "$name") ]]; then
          how=fetch
        elif launcher_package_available "$name"; then
          how=package
        else
          continue
        fi
        reason=$(launcher_unsupported "$name") || reason=""
        printf '%s|%s|%s|%s\n' "$name" "$label" "$how" "$reason"
      done < <(launcher_all)
      ;;
    install)
      # Instala (o pacote do repositorio do FliperOS) ou baixa do site dele,
      # como o Setup > Frontend; os eventos da barra saem na saida.
      name=${2:-}
      frontends_cli available | cut -d'|' -f1 | grep -qxF -- "$name" || return 2
      if [[ -n $(launcher_fetcher "$name") ]]; then
        launcher_fetch "$name" || return 1
      else
        update_install_package "$(launcher_package "$name")" || return 1
      fi
      launcher_installed "$name" || { ev_fail "$(launcher_label "$name") was not found after the installation"; return 1; }
      ev_step 100 "$(launcher_label "$name") installed"
      ;;
    *) return 2 ;;
  esac
}

# bluetooth_cli status|devices|scan [SEGUNDOS]|pair MAC|connect MAC|
# disconnect MAC|remove MAC|power on|off (Setup > Joysticks > Bluetooth).
# Os aparelhos: "MAC|NOME|ICONE|pareado|conectado". Status 2: pedido errado.
bluetooth_cli() {
  local mac_re='^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$'
  case ${1:-} in
    status) bluetooth_status ;;
    devices) bluetooth_devices ;;
    scan)
      [[ -z ${2:-} || ${2:-} =~ ^[0-9]{1,2}$ ]] || return 2
      bluetooth_scan "${2:-$BLUETOOTH_SCAN}"
      ;;
    pair)
      [[ ${2:-} =~ $mac_re ]] || return 2
      bluetooth_pair "$2"
      ;;
    connect | disconnect | remove)
      [[ ${2:-} =~ $mac_re ]] || return 2
      bluetooth_do "$1" "$2"
      ;;
    power)
      [[ ${2:-} == on || ${2:-} == off ]] || return 2
      bluetooth_do power "$2"
      ;;
    *) return 2 ;;
  esac
}

# system_update_cli: o System Update sem tela (Setup > System > System
# Update), com os eventos de progresso.
system_update_cli() {
  update_run || return 1
  ev_step 100 "The system is up to date"
}

# romlists_cli: a AttractPlus ROM List de todas as pastas de arcade, sem
# perguntar (a tela deixa escolher as pastas), com os eventos de progresso.
romlists_cli() {
  local result line
  local -a found
  launcher_installed attractplus || { ev_fail "Attract-Mode Plus is not installed"; return 2; }
  mapfile -t found < <(frontends_romlist_systems)
  if ((${#found[@]} == 0)); then
    frontends_attract
    ev_fail "No arcade games were found"
    return 1
  fi
  result=$(mktemp)
  frontends_romlist "$result" "${found[@]}" || { rm -f "$result"; return 1; }
  while IFS=$'\t' read -r line _; do
    [[ -n $line && $line != total ]] && ev_msg "$line: $(awk -F'\t' -v n="$line" '$1 == n { print $2 }' "$result") games"
  done < "$result"
  ev_step 100 "$(awk -F'\t' '$1 == "total" { print $2 }' "$result") games in the lists"
  rm -f "$result"
}

# -- O relatorio de uso (config/fliperos-report) --------------------
# usage_report=0 no fliperos.conf o desliga (Setup > System > Usage report e o
# painel web); sem a chave, ligado: e o padrao do FliperOS.
FLIPEROS_REPORT_BIN=${FLIPEROS_REPORT_BIN:-/opt/fliperos/bin/fliperos-report}

usage_report_state() {
  case $(conf_get usage_report 2> /dev/null) in
    0 | off | no | false) echo off ;;
    *) echo on ;;
  esac
}

# usage_report_set on|off. Desligado, o que esperava para ir e apagado na hora.
usage_report_set() {
  case $1 in
    on) conf_set usage_report 1 ;;
    off)
      conf_set usage_report 0 || return 1
      [[ ! -x $FLIPEROS_REPORT_BIN ]] || "$FLIPEROS_REPORT_BIN" send > /dev/null 2>&1 || true
      ;;
    *) return 2 ;;
  esac
}
