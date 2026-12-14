# shellcheck shell=bash
# Audio (ALSA), como o worker_audio_menu do gasetup: placa padrao, volume,
# alsamixer. A placa escolhida vale para o sistema inteiro (/etc/asound.conf),
# inclusive para a voz do espeak.

ASOUND_CONF=${ASOUND_CONF:-/etc/asound.conf}

# audio_devices imprime "placa,dispositivo|Nome da placa - dispositivo" a
# partir do "aplay -l", como o worker_default_card do gasetup.
audio_devices() {
  local line
  line=$(LANG=C aplay -l 2> /dev/null) || return 1
  sed -nE 's/^card ([0-9]+): [^[]*\[([^]]*)\], device ([0-9]+): [^[]*\[([^]]*)\].*$/\1,\3|\2 - \4/p' <<< "$line"
}

audio_current() {
  conf_get alsa 2> /dev/null || echo "0,0"
}

# audio_set_default "PLACA,DISPOSITIVO"
audio_set_default() {
  conf_set alsa "$1"
  audio_write_conf
  log_info "audio: placa padrao $1"
}

# ── Sem nivelador de volume ──────────────────────────────────────
# Ate o update 58 havia um Volume leveler (o compressor SC4 do swh-plugins,
# LADSPA, no "default"). Ele nao nivelava como devia, e junto do som da tela
# ao vivo o ladspa sobre o fliperos_tee fazia o ALSA abortar (Assertion
# !snd_interval_empty em snd_pcm_hw_param_get_min) todo programa que abre o
# som: o menu grafico caia e o gabinete ficava no menu em texto (visto num
# gabinete em 2026-11-08). Saiu; audio_leveler_drop tira o que sobrou dele
# numa maquina que o tinha ligado.
audio_leveler_drop() {
  conf_unset audio_leveler 2> /dev/null
  grep -q fliperos_leveler "$ASOUND_CONF" 2> /dev/null || return 0
  audio_write_conf
  log_info "audio: o nivelador de volume saiu do asound.conf"
}

# ── O som da tela ao vivo ────────────────────────────────────────
# Live screen sound (o painel web, config/fliperos-stream), desligado de
# fabrica: uma copia de tudo o que toca vai para um loopback do ALSA
# (snd-aloop, a placa FliperOSLoop), que o ffmpeg da transmissao grava. A
# copia so entra no asound.conf com o loopback aberto: sem ele o "default" nao
# abriria e tudo ficaria mudo. Visto no gabinete (2026-10-22/23, HDA Intel):
#   - o lado da placa tem de ser o mesmo dmix que os jogos ja usam (o
#     sysdefault da placa): um dmix proprio, ou o "dmix:0,0" (outra chave),
#     da "busy" com qualquer programa tocando;
#   - o dmix padrao do loopback nao abre ("Sample format non available"): o
#     dele vai escrito, atras de um plug;
#   - o timer_source na placa deixava o loopback ocupado (EBUSY) e o hrtimer
#     nao abre: fica o timer padrao (jiffies). 30 s com o Attract-Mode tocando
#     junto: nenhum xrun nem buraco no som.
# Ao ligar, o "default" e testado (0,1 s de silencio); se nao abrir, volta
# como estava.
AUDIO_TEE_RATE=48000 AUDIO_TEE_PERIOD=1024 AUDIO_TEE_BUFFER=16384
AUDIO_LOOP_ID=${AUDIO_LOOP_ID:-FliperOSLoop}
AUDIO_LOOP_MODPROBE=${AUDIO_LOOP_MODPROBE:-/etc/modprobe.d/fliperos-aloop.conf}
AUDIO_LOOP_LOAD=${AUDIO_LOOP_LOAD:-/etc/modules-load.d/fliperos-aloop.conf}
AUDIO_PROC_CARDS=${AUDIO_PROC_CARDS:-/proc/asound/cards}

audio_stream_enabled() {
  [[ $(conf_get stream_audio 2> /dev/null) == on ]]
}

# audio_card_id PLACA: o nome da placa no ALSA (o /proc/asound/cards), que
# nao muda quando a ordem das placas muda.
audio_card_id() {
  sed -nE "s/^ *$1 \[([^] ]+) *\].*/\1/p" "$AUDIO_PROC_CARDS" 2> /dev/null | head -n 1
}

# audio_loop_ready: o loopback esta aberto agora.
audio_loop_ready() {
  grep -qE "\[$AUDIO_LOOP_ID *\]" "$AUDIO_PROC_CARDS" 2> /dev/null
}

# audio_default_plays: o "default" abre e toca (0,1 s de silencio).
audio_default_plays() {
  head -c $((AUDIO_TEE_RATE / 10 * 4)) /dev/zero |
    aplay -q -D default -f S16_LE -r "$AUDIO_TEE_RATE" -c 2 -t raw >> "$FLIPEROS_LOG" 2>&1
}

# audio_stream_off_now MOTIVO: o som da transmissao desligado, o asound.conf
# sem a copia.
audio_stream_off_now() {
  log_error "audio: $1; o som da tela ao vivo fica desligado"
  # O painel web mostra esta linha no lugar de um "failed".
  printf 'Live screen sound did not open on this sound card (%s); it stays off and the game sound is unchanged.\n' \
    "$1" >&2
  rm -f "$AUDIO_LOOP_LOAD" "$AUDIO_LOOP_MODPROBE"
  modprobe -r snd-aloop 2> /dev/null
  conf_set stream_audio off
  audio_write_conf
}

# audio_stream_set on|off: o modulo do loopback (agora e nos proximos boots)
# e o asound.conf de novo. Status 1: o loopback nao abriu, ou o "default" com
# a copia nao tocou (o som da transmissao fica desligado, o resto como antes).
audio_stream_set() {
  if [[ $1 == on ]]; then
    printf 'options snd-aloop index=10 id=%s pcm_substreams=1\n' "$AUDIO_LOOP_ID" > "$AUDIO_LOOP_MODPROBE" || return 1
    echo snd-aloop > "$AUDIO_LOOP_LOAD" || return 1
    # O modulo de antes podia estar no timer_source da placa (o que deixava o
    # loopback ocupado): aberto de novo com as opcoes daqui.
    modprobe -r snd-aloop 2> /dev/null
    modprobe snd-aloop >> "$FLIPEROS_LOG" 2>&1
    if ! audio_loop_ready; then
      audio_stream_off_now "o loopback (snd-aloop) nao abriu"
      return 1
    fi
    conf_set stream_audio on
    audio_write_conf
    if ! audio_default_plays; then
      audio_stream_off_now "o default nao tocou com a copia"
      return 1
    fi
  else
    rm -f "$AUDIO_LOOP_LOAD" "$AUDIO_LOOP_MODPROBE"
    conf_set stream_audio off
    audio_write_conf
  fi
  log_info "audio: som da tela ao vivo $1"
}

# audio_stream_check (a cada sessao, antes do frontend ou do jogo): com a copia
# no asound.conf e o loopback fora (o modulo nao subiu neste boot), o
# asound.conf sem ela, para o som nao sumir.
audio_stream_check() {
  grep -q fliperos_tee "$ASOUND_CONF" 2> /dev/null || return 0
  audio_loop_ready && return 0
  log_error "audio: o loopback do som da tela ao vivo nao esta aberto; o asound.conf fica sem a copia"
  audio_write_conf
}

# audio_write_conf grava o /etc/asound.conf: a placa padrao e, com o som da
# tela ao vivo, a saida e o fliperos_tee: o mesmo som no dmix da placa e no do
# loopback (o route copia os 2 canais para os 4 do multi). Um plug escrito
# numa string ("plug:dmix:0,0") nao abre: o ALSA le o ",0" como um segundo
# argumento do plug; por isso os plugs daqui vao em bloco.
audio_write_conf() {
  local current card dev tee=0 cardpcm ttable
  current=$(audio_current)
  card=${current%,*} dev=${current#*,}
  if audio_stream_enabled && audio_loop_ready; then
    tee=1
  fi
  # O lado da placa da copia: o default dela (o mesmo dmix dos jogos); num
  # dispositivo que nao e o 0 (uma HDMI), o dmix dele.
  if ((dev == 0)); then
    cardpcm="\"sysdefault:$card\""
  else
    cardpcm="{ type plug slave.pcm \"dmix:$card,$dev\" }"
  fi
  # A tabela da copia: cada canal vai para a placa (0, 1) e para o loopback
  # (2, 3). Em mono, os 2 de entrada saem misturados (0,5 de cada) nas 4 saidas:
  # a mistura fica na propria tabela, porque um route sobre o fliperos_tee nao
  # abre (assertion !snd_interval_empty do ALSA; visto no gabinete).
  if audio_mono_on; then
    ttable=$'    ttable.0.0 0.5\n    ttable.1.0 0.5\n    ttable.0.1 0.5\n    ttable.1.1 0.5\n    ttable.0.2 0.5\n    ttable.1.2 0.5\n    ttable.0.3 0.5\n    ttable.1.3 0.5'
  else
    ttable=$'    ttable.0.0 1\n    ttable.1.1 1\n    ttable.0.2 1\n    ttable.1.3 1'
  fi
  {
    echo "# Gerado pelo fliperos-setup (Setup > Audio Setup)."
    echo "defaults.pcm.card $card"
    echo "defaults.ctl.card $card"
    echo "defaults.pcm.device $dev"
    if ((tee)); then
      cat << EOF

# Live screen sound: o som de tudo tambem no loopback que a transmissao grava.
# A placa pelo mesmo dmix dos jogos; o loopback pelo dmix dele, atras de um plug.
pcm.fliperos_loop {
    type dmix
    ipc_key 58202
    ipc_perm 0666
    slave {
        pcm "hw:$AUDIO_LOOP_ID,0,0"
        format S16_LE
        rate $AUDIO_TEE_RATE
        channels 2
        period_size $AUDIO_TEE_PERIOD
        buffer_size $AUDIO_TEE_BUFFER
    }
}
# O lado de gravacao do loopback para quantos lerem (o go2rtc abre um ffmpeg
# por taxa de quadros; o hw so aceita um).
pcm.fliperos_loopcap {
    type dsnoop
    ipc_key 58203
    ipc_perm 0666
    slave {
        pcm "hw:$AUDIO_LOOP_ID,1,0"
        format S16_LE
        rate $AUDIO_TEE_RATE
        channels 2
        period_size $AUDIO_TEE_PERIOD
        buffer_size $AUDIO_TEE_BUFFER
    }
}
pcm.fliperos_tee {
    type route
    slave.pcm {
        type multi
        slaves.a { pcm $cardpcm channels 2 }
        slaves.b { pcm { type plug slave.pcm "fliperos_loop" } channels 2 }
        bindings.0 { slave a channel 0 }
        bindings.1 { slave a channel 1 }
        bindings.2 { slave b channel 0 }
        bindings.3 { slave b channel 1 }
    }
$ttable
}
EOF
      printf '%s\n' 'pcm.!default {' '    type plug' '    slave.pcm "fliperos_tee"' '}'
    elif audio_mono_on; then
      # Som mono sem a copia: o "default" mistura os 2 canais (0,5 de cada um) e
      # toca o mesmo em esquerda e direita no dmix da placa (o dos jogos). O
      # route vai direto na placa, sem um plug dentro dele (com o plug o ALSA
      # aborta: assertion !snd_interval_empty; medido no gabinete); o plug do
      # "default" adapta formato e taxa.
      cat << EOF

# Mono sound: both channels mixed and played on both speakers.
pcm.fliperos_mono {
    type route
    slave.pcm $cardpcm
    slave.channels 2
    ttable.0.0 0.5
    ttable.0.1 0.5
    ttable.1.0 0.5
    ttable.1.1 0.5
}
EOF
      printf '%s\n' 'pcm.!default {' '    type plug' '    slave.pcm "fliperos_mono"' '}'
    fi
  } > "$ASOUND_CONF"
}

# ── Estereo ou mono ──────────────────────────────────────────────
# Um gabinete com uma caixa so (ou a saida de som numa so caixa) perde metade
# do que toca em estereo: em mono os 2 canais saem misturados nas duas saidas.
# Vale para o sistema inteiro (asound.conf); os jogos abertos depois da troca
# usam o novo.
audio_mono_on() {
  [[ $(conf_get mono 2> /dev/null) == on ]]
}

# audio_output_mode imprime stereo ou mono.
audio_output_mode() {
  audio_mono_on && echo mono || echo stereo
}

# audio_output_label imprime Stereo ou Mono, para o menu.
audio_output_label() {
  audio_mono_on && echo Mono || echo Stereo
}

# audio_set_output stereo|mono: grava e escreve o asound.conf de novo. Status 1
# para qualquer outro valor.
audio_set_output() {
  case $1 in
    mono) conf_set mono on ;;
    stereo) conf_set mono off ;;
    *) return 1 ;;
  esac
  audio_write_conf
  log_info "audio: som $1"
}

# Controles que fazem o papel de volume. O PCM fica no maximo, como no
# worker_set_volume do gasetup: movido junto, ele multiplicaria a atenuacao
# do Master (80 viraria bem menos que 80).
AUDIO_VOLUME_CONTROLS="Master Front Speaker Headphone"
AUDIO_STEP=5

audio_card() {
  local card
  card=$(audio_current)
  printf '%s\n' "${card%,*}"
}

# audio_controls PLACA imprime os controles de volume que a placa tem. Placa
# so com PCM (varias USB simples) usa o proprio PCM como volume.
audio_controls() {
  local have c found=0
  have=$(amixer -c "$1" scontrols 2> /dev/null | sed -n "s/^Simple mixer control '\([^']*\)',0$/\1/p")
  for c in $AUDIO_VOLUME_CONTROLS; do
    if grep -qx "$c" <<< "$have"; then
      printf '%s\n' "$c"
      found=1
    fi
  done
  if ((!found)) && grep -qx PCM <<< "$have"; then
    echo PCM
  fi
  return 0
}

# audio_volume imprime o volume de verdade (o do mixer, que as teclas de
# volume tambem mudam); sem mixer legivel, o gravado no Setup.
audio_volume() {
  local card control pct
  card=$(audio_card)
  control=$(audio_controls "$card" | head -1)
  if [[ -n $control ]]; then
    pct=$(amixer -c "$card" sget "$control" 2> /dev/null | sed -n 's/.*\[\([0-9]\{1,3\}\)%\].*/\1/p' | head -1)
    if [[ -n $pct ]]; then
      printf '%s\n' "$pct"
      return 0
    fi
  fi
  conf_get volume 2> /dev/null || echo 80
}

# audio_muted: status 0 se o som esta mudo (o primeiro controle de volume
# em [off], o "toggle" das teclas e do painel web).
audio_muted() {
  local card control
  card=$(audio_card)
  control=$(audio_controls "$card" | head -1)
  [[ -n $control ]] || return 1
  amixer -c "$card" sget "$control" 2> /dev/null | grep -q '\[off\]'
}

# audio_set_volume PORCENTAGEM ajusta os controles de volume, deixa o PCM
# no maximo e grava o estado (vale no proximo boot).
audio_set_volume() {
  local pct=$1 card control controls
  card=$(audio_card)
  controls=$(audio_controls "$card")
  if [[ $controls != PCM ]]; then
    amixer -q -c "$card" sset PCM 100% unmute > /dev/null 2>&1 || true
  fi
  for control in $controls; do
    amixer -q -c "$card" sset "$control" "$pct%" unmute > /dev/null 2>&1 || true
  done
  run_logged alsactl store "$card" || true
  conf_set volume "$pct"
}

# audio_osd_notice: a barra de volume por cima do jogo (config/fliperos-osd). Abre
# para ler e escrever: assim nao trava se o servico nao estiver lendo.
audio_osd_notice() {
  local fifo=${OSD_CONTROL:-/run/fliperos-osd/control} fd
  [[ -p $fifo && -w $fifo ]] || return 0
  exec {fd}<> "$fifo" || return 0
  printf 'volume\n' >&"$fd"
  exec {fd}>&-
}

# audio_step up|down|mute: as teclas de volume do teclado (triggerhappy, ver
# config/fliperos-volume.triggers), em qualquer tela: KMS, X ou console. O
# estado e gravado a cada toque, porque gabinete costuma ser desligado na
# tomada. Tambem get (imprime o volume), state ("PORCENTAGEM on|off", off
# = mudo) e set PORCENTAGEM: o painel web
# (config/fliperos-web).
audio_step() {
  local card control change
  case $1 in
    up) change="$AUDIO_STEP%+ unmute" ;;
    down) change="$AUDIO_STEP%-" ;;
    mute) change="toggle" ;;
    get)
      audio_volume
      return 0
      ;;
    state)
      printf '%s %s\n' "$(audio_volume)" "$(audio_muted && echo off || echo on)"
      return 0
      ;;
    set)
      [[ ${2:-} =~ ^[0-9]{1,3}$ ]] || return 1
      ((10#$2 <= 100)) || return 1
      audio_set_volume "$((10#$2))"
      return 0
      ;;
    *) return 1 ;;
  esac
  card=$(audio_card)
  for control in $(audio_controls "$card"); do
    # shellcheck disable=SC2086 # "5%+ unmute" sao dois argumentos
    amixer -q -c "$card" sset "$control" $change > /dev/null 2>&1 || true
  done
  alsactl store "$card" > /dev/null 2>&1 || true
  audio_osd_notice
}

# ── Latencia de audio do GroovyMAME (Audio Latency MAME do gasetup) ────
# audio_latency do mame.ini: 0.0 a 50.0, 0 = o padrao do GroovyMAME. Menos
# responde mais rapido; mais evita estalos.

audio_mame_latency() {
  ini_get "$MAME_INI" audio_latency 2> /dev/null || echo 0.0
}

audio_valid_mame_latency() {
  [[ $1 =~ ^[0-9]{1,2}(\.[0-9]+)?$ ]] && awk -v v="$1" 'BEGIN { exit !(v <= 50) }'
}

audio_set_mame_latency() {
  audio_valid_mame_latency "$1" || return 1
  ini_set "$MAME_INI" audio_latency "$1"
}

# audio_test toca a voz de teste na placa escolhida.
audio_test() {
  speak_wait "Sound test. If you can hear this, the audio output is working."
}

# ── Sons do menu ─────────────────────────────────────────────────
# Seis eventos (o cursor andando, entrar, voltar, abrir o jogo, fechar o jogo e
# o dialogo de alerta), cada um com o arquivo e o volume dele (vazio: o som
# padrao; off: mudo). Sao os mesmos do Frontend sounds do frontend: ficam em
# ~/.config/fliperos/sounds.json (gui/fesound.py, Shared), que os dois gravam;
# so o menu_sounds=off do fliperos.conf cala os dois. Os arquivos ficam em
# ~/media/fliperos-sounds; o padrao vem em gui/sounds e a primeira vez e copiado
# para la. O gum
# (packaging/patches/gum/0002-sons-do-menu.patch) toca GUM_SOUND_MOVE quando o
# cursor anda e GUM_SOUND_SELECT no Enter, so WAV e no volume do proprio
# arquivo: o fesound entrega o arquivo ja no volume do evento. A interface
# grafica (gui/fliperos-gui) toca os seis sozinha.
SOUNDS_HELPER=${SOUNDS_HELPER:-${SETUP_DIR:-/usr/local/lib/fliperos-setup}/gui/fesound.py}
MENU_SOUND_EVENTS="move enter back open close alert"

# sounds_dir imprime a pasta dos sons: ~/media/fliperos-sounds do usuario do
# gabinete (o Setup roda como root).
sounds_dir() {
  printf '%s\n' "${FLIPEROS_SOUNDS_DIR:-${FOLDERS_HOME:-/home/${FLIPEROS_USER:-fliperos}}/media/fliperos-sounds}"
}

# sounds_file imprime o arquivo dos seis eventos, o mesmo do frontend: o
# ~/.config/fliperos/sounds.json do usuario do gabinete.
sounds_file() {
  printf '%s\n' "${FLIPEROS_SOUNDS_FILE:-${FOLDERS_HOME:-/home/${FLIPEROS_USER:-fliperos}}/.config/fliperos/sounds.json}"
}

# sounds_helper ARGUMENTO...: o gui/fesound.py, com a pasta, o arquivo dos
# eventos e o fliperos.conf deste Setup.
sounds_helper() {
  have python3 && [[ -f $SOUNDS_HELPER ]] || return 1
  FLIPEROS_SOUNDS_DIR=$(sounds_dir) FLIPEROS_SOUNDS_FILE=$(sounds_file) FLIPEROS_CONF=$FLIPEROS_CONF \
    python3 -I "$SOUNDS_HELPER" "$@"
}

# sounds_seed copia os sons padrao para a pasta (so os que faltam).
sounds_seed() {
  sounds_helper seed 2> /dev/null
  return 0
}

# menu_sounds_state imprime on ou off: o interruptor de todos os sons do menu.
menu_sounds_state() {
  if [[ $(conf_get menu_sounds) == off ]]; then
    echo off
  else
    echo on
  fi
}

# menu_sounds_label imprime o estado para o menu: on ou off.
menu_sounds_label() {
  menu_sounds_state
}

# menu_sounds_set on|off liga ou desliga os sons do menu.
menu_sounds_set() {
  conf_set menu_sounds "$1"
}

# menu_sound_rows imprime uma linha por evento: id|Rotulo|arquivo|volume. O
# arquivo e o nome, DEFAULT ou OFF.
menu_sound_rows() {
  sounds_helper status menu 2> /dev/null | tr '\t' '|'
}

# menu_sound_row EVENTO imprime a linha do evento (menu_sound_rows).
menu_sound_row() {
  menu_sound_rows | awk -F'|' -v e="$1" '$1 == e'
}

# menu_sound_valid_event EVENTO: e um dos seis?
menu_sound_valid_event() {
  [[ " $MENU_SOUND_EVENTS " == *" $1 "* ]]
}

# menu_sound_set_file EVENTO ARQUIVO grava o som do evento: um arquivo, off
# (mudo) ou vazio (o padrao).
menu_sound_set_file() {
  menu_sound_valid_event "$1" || return 1
  sounds_helper set "$1" file "$2"
}

# menu_sound_set_volume EVENTO 0-100 grava o volume do evento.
menu_sound_set_volume() {
  menu_sound_valid_event "$1" || return 1
  [[ $2 =~ ^[0-9]{1,3}$ ]] && (($2 <= 100)) || return 1
  sounds_helper set "$1" volume "$((10#$2))"
}

# menu_sound_play EVENTO toca o som do evento agora (no volume dele, com o
# aplay, sem esperar). Mudo com os sons do menu desligados.
menu_sound_play() {
  menu_sound_valid_event "$1" || return 1
  sounds_helper play menu "$1" 2> /dev/null
  return 0
}

# menu_sounds_env imprime as variaveis do gum (GUM_SOUND_MOVE=...), uma por
# linha, no volume de cada evento; nada com os sons desligados.
menu_sounds_env() {
  sounds_helper menu-env 2> /dev/null
  return 0
}

# menu_sounds_cli list|set EVENTO file NOME|set EVENTO volume N|path EVENTO|play
# EVENTO (o Audio > Menu sounds no painel web, fliperos-setup --menu-sounds):
# list imprime "dir|PASTA", "event|ID|ARQUIVO|VOLUME" (ARQUIVO: o nome, DEFAULT
# ou OFF, como na tela) e "file|NOME" dos sons da pasta. O NOME do set e um
# arquivo da pasta, default ou off. Status 2: pedido errado.
menu_sounds_cli() {
  local name dir
  dir=$(sounds_dir)
  case ${1:-} in
    list)
      sounds_seed
      printf 'dir|%s\n' "$dir"
      menu_sound_rows | sed 's/^/event|/'
      for name in "$dir"/*; do
        [[ -f $name ]] || continue
        name=${name##*/}
        [[ ${name,,} =~ \.(wav|ogg|mp3|flac)$ && $name != .* ]] && printf 'file|%s\n' "$name"
      done
      return 0
      ;;
    set)
      menu_sound_valid_event "${2:-}" || return 2
      case ${3:-} in
        volume) menu_sound_set_volume "$2" "${4:-}" || return 2 ;;
        file)
          case ${4:-} in
            default) menu_sound_set_file "$2" "" ;;
            off) menu_sound_set_file "$2" off ;;
            *)
              name=${4:-}
              [[ -n $name && $name != */* && $name != .* && -f $dir/$name && ${name,,} =~ \.(wav|ogg|mp3|flac)$ ]] ||
                return 2
              menu_sound_set_file "$2" "$dir/$name"
              ;;
          esac
          ;;
        *) return 2 ;;
      esac
      ;;
    path)
      menu_sound_valid_event "${2:-}" || return 2
      sounds_helper path "$2"
      ;;
    play)
      menu_sound_valid_event "${2:-}" || return 2
      menu_sound_play "$2"
      ;;
    *) return 2 ;;
  esac
}
