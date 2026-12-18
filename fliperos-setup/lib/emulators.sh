# shellcheck shell=bash
# Setup > Games > Emulators & Games: os emuladores do menu do desktop, quais estao
# instalados, e a instalacao dos que nao vem na imagem (o Model 2, compilado
# na maquina; o Fightcade 2, baixado do site dele; o KOF Final Attack no
# Ikemen GO, baixado do itch.io ou da pasta que a pessoa traz). O
# config/fliperos-emulators
# os instala, escrevendo os eventos da tela de progresso (lib/progress.sh).

EMULATORS_CMD=${EMULATORS_CMD:-${FLIPEROS_BIN:-/opt/fliperos/bin}/fliperos-emulators}
KOF_CMD=${KOF_CMD:-/usr/local/bin/fliperos-kof}

# emulators_list imprime "nome|instalado (0 ou 1)|tipo|descricao" (tipo:
# image, build, fetch ou source).
emulators_list() {
  [[ -x $EMULATORS_CMD ]] || return 1
  "$EMULATORS_CMD" list
}

# emulators_field NOME CAMPO: um campo da linha do emulador.
emulators_field() {
  emulators_list | awk -F'|' -v n="$1" -v f="$2" '$1 == n { print $f; exit }'
}

# emulators_kof_find PASTA imprime a pasta do KOF Final Attack original (a
# que tem o "Final Attack.exe") achada em PASTA ou dentro dela.
emulators_kof_find() {
  [[ -x $KOF_CMD ]] && "$KOF_CMD" find "$1"
}

# emulators_install NOME [PASTA]: PASTA e a do jogo original (tipo source;
# sem ela, o jogo e baixado).
emulators_install() {
  local args=()
  ev_step 0 "Starting"
  if [[ ! -x $EMULATORS_CMD ]]; then
    ev_fail "the installer of the emulators ($EMULATORS_CMD) is missing"
    return 1
  fi
  [[ -z ${2:-} ]] || args=(--source "$2")
  log_line cmd "\$ $EMULATORS_CMD install $1 --progress ${args[*]}"
  "$EMULATORS_CMD" install "$1" --progress "${args[@]}" 2>> "$FLIPEROS_LOG"
}

# emulators_ensure NOME: o emulador do jogo que o frontend quer abrir, se
# ainda nao esta aqui. Os de fora da imagem como no Emulators & Games (o
# Model 2 compilado, o DuckStation e o Fightcade baixados); um da imagem que
# falta (uma imagem antiga) pelo pacote do FliperOS no repositorio dos
# updates, ou, sem o pacote, compilado da receita dele com os patches do
# FliperOS (o edge). Os eventos da barra (lib/progress.sh) saem na saida.
emulators_ensure() {
  local name=$1 kind pkg
  if [[ -x $EMULATORS_CMD ]] && "$EMULATORS_CMD" installed "$name" > /dev/null 2>&1; then
    ev_step 100 "$name is installed"
    return 0
  fi
  kind=$(emulators_field "$name" 3)
  case $kind in
    "")
      ev_fail "unknown emulator: $name"
      return 1
      ;;
    image)
      pkg=fliperos-$name
      ev_step 1 "Looking for the $pkg package"
      if apt-cache show "$pkg" > /dev/null 2>&1 || { apt-get "${APT_NET[@]}" update > /dev/null 2>&1 && apt-cache show "$pkg" > /dev/null 2>&1; }; then
        update_install_package "$pkg" || return 1
      elif emulators_edge_available "$name"; then
        emulators_edge "$name" || return 1
      else
        ev_fail "there is no package or recipe for $name"
        return 1
      fi
      ;;
    *)
      emulators_install "$name" || return 1
      ;;
  esac
  if ! "$EMULATORS_CMD" installed "$name" > /dev/null 2>&1; then
    ev_fail "$name is still missing after the install"
    return 1
  fi
  # O HBMAME recem-instalado: o XML dele (o -listxml, guardado no cache) e a lista
  # de jogos ja saem agora, com os clones do zip do pai e os titulos dos hacks,
  # e nao so no proximo --romlists. A lista que nao sai nao desfaz a instalacao.
  if [[ $name == hbgroovymame ]] && declare -F frontends_arcade_resync > /dev/null; then
    ev_step 90 "Reading the HBMAME game list"
    FRONTENDS_RESYNC_FULL=1 frontends_arcade_resync > /dev/null 2>&1 || log_info "HBMAME game list not made now"
  fi
  ev_step 100 "$name installed"
}

# O mais novo do projeto (config/fliperos-emulators edge): um emulador num
# pacote do FliperOS compilado aqui do ultimo commit, com os patches do
# FliperOS; o pacote fica guardado e volta com emulators_edge_off.
emulators_edge_available() {
  [[ -x $EMULATORS_CMD ]] && "$EMULATORS_CMD" edge-available "$1"
}

# emulators_edge_status NOME imprime o commit do build instalado (vazio: o
# do pacote).
emulators_edge_status() {
  [[ -x $EMULATORS_CMD ]] && "$EMULATORS_CMD" edge-status "$1"
}

emulators_edge() {
  ev_step 0 "Starting"
  if [[ ! -x $EMULATORS_CMD ]]; then
    ev_fail "the installer of the emulators ($EMULATORS_CMD) is missing"
    return 1
  fi
  log_line cmd "\$ $EMULATORS_CMD edge $1 --progress"
  "$EMULATORS_CMD" edge "$1" --progress 2>> "$FLIPEROS_LOG"
}

emulators_edge_off() {
  [[ -x $EMULATORS_CMD ]] && "$EMULATORS_CMD" edge-off "$1" >> "$FLIPEROS_LOG" 2>&1
}

# emulators_versions imprime "nome|versao instalada" (vazia: nao instalado
# ou sem como saber). Le arquivos, nao abre os emuladores.
emulators_versions() {
  [[ -x $EMULATORS_CMD ]] || return 1
  "$EMULATORS_CMD" versions
}

# emulators_latest NOME imprime "instalada|a do update|estado" (same, new ou
# unknown, este sem rede). Pergunta ao GitHub: alguns segundos.
emulators_latest() {
  [[ -x $EMULATORS_CMD ]] || return 1
  "$EMULATORS_CMD" latest "$1"
}

# ── O Vulkan pelo driver de video ────────────────────────────────
# Com o amdgpu (Setup > Video Setup > Video driver) os emuladores que tem
# Vulkan passam a usa-lo; com o radeon, que nao tem Vulkan, cada um volta ao
# renderizador de fabrica. Vale o driver que a placa usa de fato:
# emulators_vulkan_sync roda a cada sessao (--session-start) e so mexe
# quando ele muda (a troca, a volta do teste da troca, a instalacao).
# O Flycast vai do OpenGL ao Vulkan equivalente (pvr.rend 0 e 3, 4 e 5) e o
# Dolphin ao Vulkan; o PCSX2 e o DuckStation ficam no automatico, que ja
# escolhe o Vulkan onde ha. O Keisho (Model 2 e 3) vai ao vulkan ou ao opengl. O RetroArch nao passa por aqui: o
# fliperos-kms-run o abre em Vulkan no amdgpu a cada abertura (so com o
# patch do khr_display, packaging/patches/retroarch, que troca o modo do CRT).
EMULATORS_HOME=${EMULATORS_HOME:-/home/$FLIPEROS_USER}
EMULATORS_INI_SET=${EMULATORS_INI_SET:-${FLIPEROS_BIN:-/opt/fliperos/bin}/fliperos-ini-set}

# emulators_ini ARQUIVO SECAO CHAVE VALOR: a chave no ini do emulador, que
# continua do usuario (o ini-set grava um arquivo novo, de quem roda). Sem a
# pasta do emulador (nunca aberto, nao instalado), nada.
emulators_ini() {
  [[ -d ${1%/*} ]] || return 0
  bash "$EMULATORS_INI_SET" "$@" 2>> "$FLIPEROS_LOG" || return 1
  chown --reference="${1%/*}" "$1" 2> /dev/null
  return 0
}

# emulators_ini_get ARQUIVO CHAVE: o valor de "CHAVE = valor" (vazio sem ele).
emulators_ini_get() {
  sed -n "s/^$2 *= *//p" "$1" 2> /dev/null | head -1 | tr -d '\r'
}

# emulators_keisho ARQUIVO VALOR: o graphics_backend do keisho.ini (sem
# secao: o Keisho le a chave em qualquer uma), trocado ou acrescentado.
emulators_keisho() {
  if grep -q '^graphics_backend[[:space:]=]' "$1"; then
    sed -i -E "s/^graphics_backend[[:space:]=].*/graphics_backend = $2/" "$1"
  else
    printf 'graphics_backend = %s\n' "$2" >> "$1"
  fi
  # O sed -i grava um arquivo novo, de quem roda (root, no Setup).
  chown --reference="${1%/*}" "$1" 2> /dev/null
  return 0
}

# emulators_vulkan DRIVER (amdgpu ou radeon) acerta o renderizador de cada
# emulador.
emulators_vulkan() {
  local driver=$1 home=$EMULATORS_HOME file value
  [[ $driver == amdgpu || $driver == radeon ]] || return 0
  file=$home/.config/flycast/emu.cfg
  value=$(emulators_ini_get "$file" 'pvr\.rend')
  case $driver:$value in
    amdgpu:0) emulators_ini "$file" config pvr.rend 4 ;;
    amdgpu:3 | amdgpu:) emulators_ini "$file" config pvr.rend 5 ;;
    radeon:4) emulators_ini "$file" config pvr.rend 0 ;;
    radeon:5) emulators_ini "$file" config pvr.rend 3 ;;
  esac
  file=$home/.config/dolphin-emu/Dolphin.ini
  value=$(emulators_ini_get "$file" GFXBackend)
  if [[ $driver == amdgpu ]]; then
    [[ $value == Vulkan ]] || emulators_ini "$file" Core GFXBackend Vulkan
  elif [[ $value == Vulkan ]]; then
    emulators_ini "$file" Core GFXBackend OGL
  fi
  # PCSX2: -1 o automatico, 12 OpenGL, 14 Vulkan.
  file=$home/.config/PCSX2/inis/PCSX2.ini
  value=$(emulators_ini_get "$file" Renderer)
  if [[ -f $file ]] && [[ $driver:$value == amdgpu:12 || $driver:$value == radeon:14 ]]; then
    emulators_ini "$file" EmuCore/GS Renderer -1
  fi
  file=$home/.local/share/duckstation/settings.ini
  value=$(emulators_ini_get "$file" Renderer)
  if [[ -f $file ]] && [[ $driver:$value == amdgpu:OpenGL || $driver:$value == radeon:Vulkan ]]; then
    emulators_ini "$file" GPU Renderer Automatic
  fi
  # Keisho (Model 2 e 3): graphics_backend vulkan ou opengl. Sem a chave, o
  # fliperos-x11-run a grava pelo driver na primeira abertura.
  file=$home/.config/keisho/keisho.ini
  value=$(emulators_ini_get "$file" graphics_backend)
  if [[ -f $file ]]; then
    if [[ $driver == amdgpu && $value != vulkan ]]; then
      emulators_keisho "$file" vulkan
    elif [[ $driver == radeon && $value == vulkan ]]; then
      emulators_keisho "$file" opengl
    fi
  fi
  log_info "emuladores no driver $driver: $([[ $driver == amdgpu ]] && echo Vulkan || echo o renderizador de fabrica)"
}

# emulators_vulkan_sync: o driver da placa AMD mudou desde a ultima vez
# (emulators_driver no fliperos.conf)? Os emuladores o acompanham.
emulators_vulkan_sync() {
  local card driver=""
  for card in "$DRM_SYSFS"/card[0-9]*; do
    [[ ${card##*/} == *-* ]] && continue
    case $(drm_card_driver "${card##*/}") in
      amdgpu | radeon) driver=$(drm_card_driver "${card##*/}") ;;
      *) continue ;;
    esac
    break
  done
  [[ -n $driver ]] || return 0
  [[ $(conf_get emulators_driver 2> /dev/null) == "$driver" ]] && return 0
  emulators_vulkan "$driver"
  conf_set emulators_driver "$driver"
}

# ── Restaurar as configuracoes originais ─────────────────────────
# Emulators & Games > um emulador > Restore FliperOS settings
# (config/fliperos-emulators restore): a configuracao de agora vai para
# ~/config-backup/NOME-DATA e volta a original do FliperOS.

# emulators_restorable NOME: status 0 se o emulador tem configuracao que o
# FliperOS sabe restaurar (ja aberto uma vez).
emulators_restorable() {
  [[ -x $EMULATORS_CMD ]] || return 1
  "$EMULATORS_CMD" restorable | grep -qx "$1|1"
}

# emulators_restore NOME: com os eventos da tela de progresso.
emulators_restore() {
  ev_step 0 "Starting"
  if [[ ! -x $EMULATORS_CMD ]]; then
    ev_fail "the installer of the emulators ($EMULATORS_CMD) is missing"
    return 1
  fi
  log_line cmd "\$ $EMULATORS_CMD restore $1 --progress"
  "$EMULATORS_CMD" restore "$1" --progress 2>> "$FLIPEROS_LOG"
}

# emulators_reapply: o que o Setup decide por maquina, gravado de novo nas
# configuracoes dos emuladores depois de uma restauracao (o mesmo que o
# tools/cabinet-update.sh regrava depois do fliperos-rootfs.sh): a largura do
# CRT SwitchRes, o aspecto e o monitor do MAME, a latencia, o Vulkan pelo
# driver, o Button mapping e o Buttons layout. Cada um que falha so vai ao log.
emulators_reapply() {
  local driver bin=${FLIPEROS_BIN:-/opt/fliperos/bin}
  video_retroarch_super || log_info "reapply: video_retroarch_super failed"
  video_mame_aspect || log_info "reapply: video_mame_aspect failed"
  video_mame_monitor || log_info "reapply: video_mame_monitor failed"
  latency_emulators "$(latency_mode)" || log_info "reapply: latency_emulators failed"
  driver=$(conf_get emulators_driver 2> /dev/null)
  [[ -z $driver ]] || emulators_vulkan "$driver"
  if [[ -f /etc/fliperos/buttons.map && -x $bin/fliperos-buttons ]]; then
    "$bin/fliperos-buttons" save /etc/fliperos/buttons.map >> "$FLIPEROS_LOG" 2>&1 ||
      log_info "reapply: fliperos-buttons save failed"
  fi
  [[ ! -s /etc/fliperos/buttons.layout ]] || buttons_layout_apply || log_info "reapply: buttons_layout_apply failed"
  return 0
}
