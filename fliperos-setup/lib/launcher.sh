# shellcheck shell=bash
# Launcher padrao (o "frontend" do galauncher do GroovyArcade).
#
# A tabela /etc/fliperos/sessions.conf lista os launchers conhecidos:
#   nome|backend|binario|pacote|descricao
# e /etc/fliperos/session guarda o escolhido. O fliperos-session abre o
# escolhido no boot; "setup" nao abre nada e cai direto no menu.
#
# Os frontends que a pessoa cadastra ficam em sessions.custom.conf (uma
# atualizacao reescreve a tabela, nao este arquivo), no mesmo formato:
#   custom-N|kms|COMANDO|custom|ROTULO
# O COMANDO roda num "bash -c", no console como os outros frontends.

launcher_rows() {
  [[ -f $SESSIONS_TABLE ]] || return 1
  cat "$SESSIONS_TABLE" "$CUSTOM_SESSIONS" 2> /dev/null | grep -v '^[[:space:]]*#' | grep -v '^[[:space:]]*$'
}

launcher_field() {
  local name=$1 field=$2
  launcher_rows | awk -F'|' -v n="$name" -v f="$field" '$1 == n { print $f; exit }'
}

launcher_label() {
  local d
  d=$(launcher_field "$1" 5)
  printf '%s\n' "${d:-$1}"
}

# launcher_installed NOME diz se o binario do launcher existe.
launcher_installed() {
  local bin
  [[ $1 == setup ]] && return 0
  bin=$(launcher_field "$1" 3)
  launcher_custom "$1" && bin=$(launcher_custom_program "$bin")
  [[ -n $bin ]] || return 1
  [[ -x $bin ]] || have "$bin"
}

# ── Frontends da pessoa ──────────────────────────────────────────

launcher_custom() {
  [[ $(launcher_field "$1" 4) == custom ]]
}

# launcher_custom_program COMANDO imprime o programa que o comando abre: a
# primeira palavra depois das variaveis (FOO=1 programa ...), com o ~ na
# pasta da pessoa (o Setup roda como root).
launcher_custom_program() {
  local word words
  read -ra words <<< "$1"
  for word in "${words[@]}"; do
    [[ $word =~ ^[A-Za-z_][A-Za-z0-9_]*= ]] && continue
    [[ $word == "~/"* ]] && word=/home/$FLIPEROS_USER/${word#\~/}
    printf '%s\n' "$word"
    return 0
  done
}

# launcher_custom_list imprime "nome|rotulo" de cada frontend da pessoa.
launcher_custom_list() {
  local name pkg desc
  [[ -f $CUSTOM_SESSIONS ]] || return 0
  while IFS='|' read -r name _ _ pkg desc; do
    [[ $pkg == custom ]] && printf '%s|%s\n' "$name" "$desc"
  done < "$CUSTOM_SESSIONS"
  return 0
}

# launcher_custom_valid TEXTO: o rotulo ou o comando cabe numa linha da
# tabela (nao vazio, sem "|" e sem quebra de linha).
launcher_custom_valid() {
  [[ -n ${1//[[:space:]]/} && $1 != *'|'* && $1 != *$'\n'* ]]
}

# launcher_custom_save NOME ROTULO COMANDO grava (NOME vazio: um novo, e o
# nome dele sai na saida).
launcher_custom_save() {
  local name=$1 label=$2 cmd=$3 n=1 line tmp
  launcher_custom_valid "$label" && launcher_custom_valid "$cmd" || return 1
  if [[ -z $name ]]; then
    while launcher_field "custom-$n" 1 | grep -q .; do n=$((n + 1)); done
    name=custom-$n
  fi
  tmp=$(mktemp "$CUSTOM_SESSIONS.XXXXXX") || return 1
  if [[ -f $CUSTOM_SESSIONS ]]; then
    while IFS= read -r line; do
      [[ ${line%%|*} == "$name" ]] || printf '%s\n' "$line"
    done < "$CUSTOM_SESSIONS" > "$tmp"
  fi
  printf '%s|kms|%s|custom|%s\n' "$name" "$cmd" "$label" >> "$tmp"
  chmod 644 "$tmp"
  mv -f "$tmp" "$CUSTOM_SESSIONS" || return 1
  log_info "frontend da pessoa: $name = $label ($cmd)"
  printf '%s\n' "$name"
}

# launcher_custom_delete NOME apaga; se era o que abre ao ligar, volta o menu.
launcher_custom_delete() {
  local name=$1 line tmp
  launcher_custom "$name" || return 1
  tmp=$(mktemp "$CUSTOM_SESSIONS.XXXXXX") || return 1
  while IFS= read -r line; do
    [[ ${line%%|*} == "$name" ]] || printf '%s\n' "$line"
  done < "$CUSTOM_SESSIONS" > "$tmp"
  chmod 644 "$tmp"
  mv -f "$tmp" "$CUSTOM_SESSIONS" || return 1
  log_info "frontend da pessoa apagado: $name"
  [[ $(launcher_current) == "$name" ]] && launcher_set setup
  return 0
}

# ── Um jogo direto no boot ───────────────────────────────────────
# O launcher "game" (config/fliperos-bootgame) abre um jogo so, escolhido em
# Setup > Frontend. BOOTGAME_FILE tem o nome do jogo, o arquivo da
# ROM e, uma por linha, a linha de comando ja resolvida: a mesma que os
# frontends usam para a pasta (scraper_attract_emulator), sem shell no meio.
BOOTGAME_FILE=${BOOTGAME_FILE:-$FLIPEROS_ETC/bootgame}

# bootgame_command CHAVE ARQUIVO imprime a linha de comando do jogo, uma
# palavra por linha, com os marcadores do Attract-Mode trocados.
bootgame_command() {
  local key=$1 file=$2 exe args word base
  local -a words
  IFS='|' read -r _ exe args _ <<< "$(scraper_attract_emulator "$key")"
  [[ -n $exe ]] || return 1
  base=${file##*/}
  base=${base%.*}
  printf '%s\n' "$exe"
  read -ra words <<< "$args"
  for word in "${words[@]}"; do
    case $word in
      '"[romfilename]"' | '[romfilename]') printf '%s\n' "$file" ;;
      '[name]') printf '%s\n' "$base" ;;
      *) printf '%s\n' "$word" ;;
    esac
  done
}

# bootgame_set CHAVE ARQUIVO grava o jogo e o poe como o launcher padrao.
bootgame_set() {
  local key=$1 file cmd label tmp
  # O caminho inteiro: o jogo abre no boot, na pasta do usuario.
  file=$(readlink -f -- "$2") && [[ -f $file ]] || return 1
  cmd=$(bootgame_command "$key" "$file") || return 1
  # O nome vai para os menus: sem o separador deles.
  label=${file##*/}
  label=${label%.*}
  label=${label//|/ }
  tmp=$(mktemp "$BOOTGAME_FILE.XXXXXX") || return 1
  printf '%s\n%s\n%s\n' "$label" "$file" "$cmd" > "$tmp"
  chmod 644 "$tmp"
  mv -f "$tmp" "$BOOTGAME_FILE" || return 1
  log_info "jogo no boot: $file ($key)"
  launcher_set game
}

# bootgame_label imprime o nome do jogo do boot (vazio se nao ha).
bootgame_label() {
  head -n 1 "$BOOTGAME_FILE" 2> /dev/null
}

# ── O boot pela midia ────────────────────────────────────────────
# O launcher "physical" e o frontend do FliperOS com --media: abre na tela que
# pede o disco do drive do boot_media (fliperos.conf), e o cartao do disco
# espera o PLAY. Os drives sao os /sys/block/srN, na ordem do kernel, com o
# nome que o frontend da (Drive 1, Drive 2...: gui/femedia.py).
MEDIA_SYS_BLOCK=${MEDIA_SYS_BLOCK:-/sys/block}

# bootmedia_drives imprime "srN|Drive N - MODELO (srN)" de cada drive e, por
# ultimo, o leitor de cartuchos (o OSCR com o firmware do FliperOS: sem disco
# para sentir, a tela pede o cartucho e o botao 1 o le).
bootmedia_drives() {
  local dev name n=0 model
  while IFS= read -r name; do
    n=$((n + 1))
    dev=$MEDIA_SYS_BLOCK/$name/device
    model=$(cat "$dev/vendor" "$dev/model" 2> /dev/null | tr -s ' \n' ' ' | sed 's/^ //; s/ $//')
    printf '%s|Drive %d - %s (%s)\n' "$name" "$n" "${model:-CD/DVD}" "$name"
  done < <(find "$MEDIA_SYS_BLOCK" -maxdepth 1 -name 'sr[0-9]*' -printf '%f\n' 2> /dev/null | sort -V)
  printf '%s\n' "oscr|Cartridge reader (OSCR)"
}

# bootmedia_label imprime o drive do boot pela midia (Drive 1... ou Cartridge
# reader), vazio se o launcher nao e o physical.
bootmedia_label() {
  local key line
  [[ $(launcher_current) == physical ]] || return 0
  key=$(conf_get boot_media) || key=sr0
  line=$(bootmedia_drives | grep "^$key|")
  line=${line#*|}
  line=${line%% - *}
  printf '%s\n' "${line% (OSCR)}"
}

# bootmedia_set CHAVE: o boot pela midia no drive (srN) ou no OSCR (oscr), ou
# off: de volta ao frontend do FliperOS se o boot era pela midia.
bootmedia_set() {
  if [[ $1 == off ]]; then
    [[ $(launcher_current) == physical ]] && launcher_set fliperos
    return 0
  fi
  [[ $1 =~ ^(sr[0-9]+|oscr)$ ]] || return 1
  conf_set boot_media "$1"
  log_info "boot pela midia: $1"
  launcher_set physical
}

# launcher_listed MARCAS: a linha entra nas listas (Setup > Frontend,
# o primeiro boot, o painel web). Uma linha com "hidden" na sexta coluna e um
# programa ainda em construcao (o Matchmaker): fica de fora, e so aparece com
# hidden_frontends=1 no fliperos.conf, para quem o desenvolve. O
# fliperos-session a abre do mesmo jeito.
launcher_listed() {
  [[ $1 != hidden ]] || [[ $(conf_get hidden_frontends 2> /dev/null) == 1 ]]
}

# launcher_available imprime "nome|descricao" dos launchers instalados, na
# ordem da tabela: a lista do primeiro boot e gerada do que existe de fato.
# O jogo no boot fica de fora: no primeiro boot ainda nao ha jogos.
launcher_available() {
  local name desc marks
  while IFS='|' read -r name _ _ _ desc marks; do
    [[ $name == game || $name == physical ]] && continue
    launcher_listed "$marks" || continue
    launcher_installed "$name" && printf '%s|%s\n' "$name" "$desc"
  done < <(launcher_rows)
  # Sem isto, o status era o da ultima linha da tabela (1, se nao instalado).
  return 0
}

launcher_all() {
  local name desc marks
  while IFS='|' read -r name _ _ _ desc marks; do
    launcher_listed "$marks" || continue
    printf '%s|%s\n' "$name" "$desc"
  done < <(launcher_rows)
}

launcher_current() {
  local s=setup
  [[ -r $SESSION_FILE ]] && s=$(tr -d '[:space:]' < "$SESSION_FILE")
  printf '%s\n' "${s:-setup}"
}

launcher_set() {
  printf '%s\n' "$1" > "$SESSION_FILE"
  conf_set launcher "$1"
  log_info "launcher padrao: $1"
  # O jogo direto no boot quer o boot mais curto: o Limine espera menos.
  boot_menu_timeout "$1"
}

# launcher_package NOME imprime o pacote que traz o launcher (repositorio
# do FliperOS), vazio se ele ja vem na imagem ou e baixado do site dele.
launcher_package() {
  local pkg
  pkg=$(launcher_field "$1" 4)
  [[ $pkg == fetch:* ]] || printf '%s\n' "$pkg"
}

# launcher_fetcher NOME imprime o comando que baixa o launcher do site dele
# (a coluna do pacote com "fetch:COMANDO": programa de codigo fechado, que
# nao pode vir na imagem nem no repositorio); vazio para os demais.
launcher_fetcher() {
  local pkg
  pkg=$(launcher_field "$1" 4)
  if [[ $pkg == fetch:* ]]; then
    printf '%s\n' "${FLIPEROS_BIN:-/opt/fliperos/bin}/${pkg#fetch:}"
  fi
}

# launcher_unsupported NOME: o frontend nao abre nesta maquina. Imprime o
# motivo e devolve 0; devolve 1 se abre ou se nao da para saber. Quem sabe
# e o proprio instalador (config/fliperos-frontend-build "unsupported"): o
# ES-DE pede OpenGL 3.3 ou ES 3.0, e uma Intel HD de 1a geracao so da 2.1.
launcher_unsupported() {
  local cmd
  case $1 in emulationstation | pegasus) ;; *) return 1 ;; esac
  cmd=$(launcher_fetcher "$1")
  [[ -x $cmd ]] || return 1
  "$cmd" unsupported 2> /dev/null
}

# launcher_fetch_note NOME imprime o aviso do proprio comando antes de
# instalar ("about"), se ele tem um: o ES-DE e o Pegasus sao compilados aqui
# (config/fliperos-frontend-build) e a pessoa precisa saber do tempo. Vazio
# para quem so baixa (o Fightcade).
launcher_fetch_note() {
  local cmd
  cmd=$(launcher_fetcher "$1")
  [[ -x $cmd ]] && "$cmd" about 2> /dev/null
  return 0
}

# launcher_fetch NOME baixa e instala o launcher, falando com a tela de
# progresso por eventos (lib/progress.sh): o proprio comando os escreve.
launcher_fetch() {
  local cmd
  cmd=$(launcher_fetcher "$1")
  ev_step 0 "Starting"
  if [[ -z $cmd || ! -x $cmd ]]; then
    ev_fail "the installer of $(launcher_label "$1") is missing"
    return 1
  fi
  log_line cmd "\$ $cmd fetch --progress"
  "$cmd" fetch --progress 2>> "$FLIPEROS_LOG"
}

# launcher_package_available NOME: o pacote do launcher existe em algum
# repositorio que o apt conhece (o local da imagem, /opt/fliperos/repo, ou
# outro). Sem isso, tentar instalar so da "Impossivel encontrar o pacote".
launcher_package_available() {
  local pkg
  pkg=$(launcher_package "$1")
  [[ -n $pkg ]] || return 1
  apt-cache show "$pkg" > /dev/null 2>&1
}

# O launcher nao abre de dentro do setup: o setup roda como root no pty do
# sudo, e o X precisa do tty1 como terminal de controle (aberto dali, para
# no "xf86OpenConsole: VT_ACTIVATE failed: Operation not permitted").
# launcher_request grava o pedido (o padrao ou NOME) e o setup sai com
# SETUP_EXIT_LAUNCH; o laco do fliperos-tty1, no shell do login, abre o
# launcher como no boot e volta ao setup quando ele fecha.
LAUNCH_REQUEST=${LAUNCH_REQUEST:-/run/fliperos/launch}

launcher_request() {
  mkdir -p "$(dirname "$LAUNCH_REQUEST")" 2> /dev/null
  printf '%s\n' "${1:-default}" > "$LAUNCH_REQUEST" 2> /dev/null || return 1
  chmod 644 "$LAUNCH_REQUEST" 2> /dev/null
  log_info "launcher pedido: ${1:-padrao}"
}

# ── O video de abertura (Setup > Frontend > Intro video) ──
# Um video que toca no frontend ja carregado, antes da abertura e do guia
# (gui/feintro.py: na janela do classico, por cima da pagina nos temas em HTML). Como os sons do menu: ligar e desligar
# (intro_video=on|off no fliperos.conf, desligado ate a pessoa ligar), o
# arquivo (intro_video_file: o nome de um video da pasta; vazio, um da pasta
# ao acaso a cada abertura) e o volume (intro_video_volume, 0 a 100). Os
# videos ficam em ~/media/fliperos-intro (no compartilhamento, a pasta
# media/fliperos-intro). Qualquer botao pula o video.
INTRO_EXTS=".mp4 .mkv .webm .avi .mov .flv .mpg .mpeg .m4v"

# intro_dir imprime a pasta dos videos (e a cria, do usuario do gabinete).
intro_dir() {
  local dir=${FLIPEROS_INTRO_DIR:-${FOLDERS_HOME:-/home/${FLIPEROS_USER:-fliperos}}/media/fliperos-intro}
  if [[ ! -d $dir ]] && mkdir -p "$dir" 2> /dev/null; then
    chown "${FLIPEROS_USER:-fliperos}:" "$dir" 2> /dev/null
  fi
  printf '%s\n' "$dir"
}

# intro_videos imprime o nome de cada video da pasta, em ordem.
intro_videos() {
  local dir path name ext
  dir=$(intro_dir)
  for path in "$dir"/*; do
    [[ -f $path ]] || continue
    name=${path##*/}
    ext=.${name##*.}
    [[ " $INTRO_EXTS " == *" ${ext,,} "* ]] && printf '%s\n' "$name"
  done
  return 0
}

# intro_state imprime on ou off.
intro_state() {
  if [[ $(conf_get intro_video) == on ]]; then echo on; else echo off; fi
}

# intro_set on|off liga ou desliga o video de abertura.
intro_set() {
  [[ $1 == on || $1 == off ]] || return 1
  conf_set intro_video "$1"
}

# intro_file imprime o video escolhido (o nome, na pasta); vazio: ao acaso.
intro_file() {
  local name
  name=$(conf_get intro_video_file) || return 0
  [[ -n $name && -f $(intro_dir)/$name ]] && printf '%s\n' "$name"
  return 0
}

# intro_file_label imprime o video para o menu: o nome ou Random.
intro_file_label() {
  local name
  name=$(intro_file)
  printf '%s\n' "${name:-Random}"
}

# intro_set_file NOME|CAMINHO grava o video (um da pasta); vazio: ao acaso.
# Status 1: nao e um video da pasta.
intro_set_file() {
  local name=${1##*/}
  if [[ -z $1 ]]; then
    conf_unset intro_video_file
    return 0
  fi
  intro_videos | grep -qxF -- "$name" || return 1
  conf_set intro_video_file "$name"
}

# intro_volume imprime o volume (0 a 100; 100 sem nada gravado).
intro_volume() {
  local v
  v=$(conf_get intro_video_volume)
  [[ $v =~ ^[0-9]{1,3}$ ]] && ((10#$v <= 100)) || v=100
  printf '%s\n' "$((10#$v))"
}

# intro_set_volume 0-100 grava o volume.
intro_set_volume() {
  [[ $1 =~ ^[0-9]{1,3}$ ]] && ((10#$1 <= 100)) || return 1
  conf_set intro_video_volume "$((10#$1))"
}
