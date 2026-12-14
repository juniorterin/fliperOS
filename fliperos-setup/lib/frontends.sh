# shellcheck shell=bash
# Os sistemas do FliperOS nos frontends (Pegasus, EmulationStation-DE): as
# pastas de ~/roms com jogos e o comando de cada uma, os mesmos do
# Attract-Mode (scraper_detect e scraper_attract_emulator, lib/scraper.sh).
# O Setup grava ao escolher ou instalar o frontend.

PEGASUS_DIR=${PEGASUS_DIR:-/home/fliperos/.config/pegasus-frontend}
ESDE_DIR=${ESDE_DIR:-/home/fliperos/ES-DE}

# frontends_systems imprime "chave|pasta|plataforma|nome|executavel|argumentos|extensoes"
# das pastas com jogos (argumentos e extensoes no formato do Attract-Mode:
# [name], "[romfilename]", .zip;.7z).
frontends_systems() {
  local key dir platform name exe args exts
  while IFS='|' read -r key dir platform _; do
    IFS='|' read -r name exe args exts <<< "$(scraper_attract_emulator "$key")"
    [[ -n $name ]] && printf '%s|%s|%s|%s|%s|%s|%s\n' "$key" "$dir" "$platform" "$name" "$exe" "$args" "$exts"
  done < <(scraper_detect)
  return 0
}

# frontends_openbor_meta: os metadados dos paks do OpenBOR
# (config/fliperos-openbor-meta scan): a tela de titulo em ~/media/snap, e os
# jogadores, a resolucao, os modos e o que o Scraper trouxe (titulo, ano,
# fabricante, genero, descricao) na lista OpenBOR.txt do FliperOS. Como o
# usuario: os arquivos sao dele.
OPENBOR_META=${OPENBOR_META:-$FLIPEROS_BIN/fliperos-openbor-meta}
frontends_openbor_meta() {
  [[ -x $OPENBOR_META && -d $ROMS_DIR/openbor/Paks ]] || return 0
  local run=("$OPENBOR_META" scan --paks "$ROMS_DIR/openbor/Paks" --media "$MEDIA_DIR" --lists "$FLIPEROS_LISTS")
  if ((EUID == 0)) && [[ -n ${FLIPEROS_USER:-} ]] && id "$FLIPEROS_USER" > /dev/null 2>&1; then
    runuser -u "$FLIPEROS_USER" -- "${run[@]}" >> "$FLIPEROS_LOG" 2>&1
  else
    "${run[@]}" >> "${FLIPEROS_LOG:-/dev/null}" 2>&1
  fi
  return 0
}

# frontends_pegasus_launch "EXECUTAVEL ARGUMENTOS" troca os marcadores do
# Attract-Mode pelos do Pegasus.
frontends_pegasus_launch() {
  local cmd=$1
  cmd=${cmd//\[romfilename\]/\{file.path\}}
  printf '%s\n' "${cmd//\[name\]/\{file.basename\}}"
}

# frontends_esde_command "EXECUTAVEL ARGUMENTOS": os do ES-DE (%ROM% ja vem
# entre aspas).
frontends_esde_command() {
  local cmd=$1
  cmd=${cmd//\"\[romfilename\]\"/%ROM%}
  printf '%s\n' "${cmd//\[name\]/%BASENAME%}"
}

# frontends_pegasus: um metadata.pegasus.txt por pasta (coleção, extensões e
# o comando) e a lista das pastas. O do Setup e refeito (as extensoes podem
# ter mudado); um do Skyscraper (com os jogos) fica, so ganha o launch, se
# nao tiver.
frontends_pegasus() {
  local key dir platform name exe args exts meta dirs=()
  while IFS='|' read -r key dir platform name exe args exts; do
    meta="$dir/metadata.pegasus.txt"
    if [[ ! -f $meta ]] || head -1 "$meta" | grep -q '^# Gerado pelo FliperOS Setup'; then
      {
        printf '# Gerado pelo FliperOS Setup (Frontend).\n'
        printf 'collection: %s\nshortname: %s\n' "$name" "${key//\//-}"
        printf 'extensions: %s\n' "$(sed 's/^\.//; s/;\./, /g' <<< "$exts")"
        printf 'launch: %s\n' "$(frontends_pegasus_launch "$exe $args")"
      } > "$meta"
    elif ! grep -qE '^(launch|command):' "$meta"; then
      sed -i "/^collection:/a launch: $(frontends_pegasus_launch "$exe $args" | sed 's/[\/&]/\\&/g')" "$meta"
    fi
    chown "$FLIPEROS_USER:" "$meta" 2> /dev/null
    dirs+=("$dir")
  done < <(frontends_systems)
  mkdir -p "$PEGASUS_DIR"
  printf '%s\n' "${dirs[@]}" > "$PEGASUS_DIR/game_dirs.txt"
  frontends_pegasus_240p
  chown -R "$FLIPEROS_USER:" "$PEGASUS_DIR" 2> /dev/null
  log_info "Pegasus: ${#dirs[@]} pasta(s) de jogos"
}

# ── 240p ──────────────────────────────────────────────────────────
# Num tubo de 15 kHz os frontends rodam em 320x240, e o padrao de cada um e
# desenhado para 720 linhas ou mais: o texto fica com 4 a 8 pixels. As
# configuracoes abaixo ja ficam gravadas, uma vez so (o que a pessoa mudar
# depois, no proprio frontend, fica): o FliperOS anota no fliperos.conf que
# ja gravou. Com o frontend aberto nada e gravado (ele regrava o arquivo ao
# fechar); fica para a vez seguinte.

# Os temas do FliperOS: o do Pegasus (config/pegasus-theme-fliperos) e o do
# ES-DE (config/esde-theme-fliperos), os dois com a lista em letra de 12
# pixels e a imagem do jogo.
PEGASUS_THEME=${PEGASUS_THEME:-/usr/share/pegasus-frontend/themes/fliperos-240p}
ESDE_THEME=${ESDE_THEME:-/usr/share/es-de/themes/fliperos-240p-es-de}

# frontends_crt: o monitor escolhido no Setup e de 15 kHz?
frontends_crt() {
  [[ $(conf_get frequency 2> /dev/null) == 15* ]]
}

# frontends_240p grava a configuracao de 240p dos frontends instalados que
# ainda nao a tem. Chamado logo antes de abrir um launcher (fliperos-setup
# --session-start, quando nenhum frontend esta aberto) e no
# tools/cabinet-update.sh: assim ela nao depende de a pessoa passar de novo
# pelo Setup > Frontend.
frontends_240p() {
  frontends_crt || return 0
  if launcher_installed emulationstation && [[ $(conf_get esde_240p 2> /dev/null) != 1 ]]; then
    frontends_esde_240p
    # A pasta e do usuario: criada aqui (pelo root), o ES-DE nao gravaria nela.
    chown "$FLIPEROS_USER:" "$ESDE_DIR" 2> /dev/null
    chown -R "$FLIPEROS_USER:" "$ESDE_DIR/settings" 2> /dev/null
  fi
  if launcher_installed pegasus && [[ $(conf_get pegasus_240p 2> /dev/null) != 1 ]]; then
    frontends_pegasus_240p
    chown -R "$FLIPEROS_USER:" "$PEGASUS_DIR" 2> /dev/null
  fi
  return 0
}

# frontends_pegasus_240p: o tema FliperOS 240p (lista em letra de 12 pixels e
# a imagem do jogo), tela cheia e sem mouse.
frontends_pegasus_240p() {
  frontends_crt && [[ -f $PEGASUS_THEME/theme.qml ]] || return 0
  [[ $(conf_get pegasus_240p 2> /dev/null) == 1 ]] && return 0
  pgrep -x pegasus-fe > /dev/null 2>&1 && return 0
  pegasus_setting general.theme "$PEGASUS_THEME/"
  pegasus_setting general.fullscreen true
  pegasus_setting general.input-mouse-support false
  conf_set pegasus_240p 1
  log_info "Pegasus: configuracao de 240p gravada (tema $PEGASUS_THEME)"
}

# pegasus_setting CHAVE VALOR grava uma opcao no settings.txt do Pegasus
# ("chave: valor").
pegasus_setting() {
  local file="$PEGASUS_DIR/settings.txt"
  mkdir -p "$PEGASUS_DIR"
  if [[ -f $file ]] && grep -q "^${1//./\\.}:" "$file"; then
    sed -i "s|^${1//./\\.}:.*|$1: $2|" "$file"
  else
    printf '%s: %s\n' "$1" "$2" >> "$file"
  fi
}

# frontends_esde_240p: o tema FliperOS 240p (o ES-DE o conhece pelo nome da
# pasta; o video do jogo, se houver, entra no lugar da imagem). Sem o
# desfoque do fundo do menu e sem o aviso de versao nova.
frontends_esde_240p() {
  frontends_crt && [[ -f $ESDE_THEME/theme.xml ]] || return 0
  [[ $(conf_get esde_240p 2> /dev/null) == 1 ]] && return 0
  pgrep -x es-de > /dev/null 2>&1 && return 0
  esde_setting Theme "${ESDE_THEME##*/}"
  esde_setting ThemeAspectRatio automatic
  esde_setting ApplicationUpdaterFrequency never
  esde_setting MenuBlurBackground false bool
  conf_set esde_240p 1
  log_info "ES-DE: configuracao de 240p gravada (tema $ESDE_THEME)"
}

# ES-DE: os tipos de arte dele (subpastas de MediaDirectory/<sistema>) e as
# pastas de ~/media (lib/scraper.sh). O "marquee" do ES-DE e o logo.
ESDE_MEDIA_LINKS="screenshots:snap videos:preview marquees:logo covers:box"

# frontends_esde: os sistemas em custom_systems/es_systems.xml e, no
# es_settings.xml, a pasta das ROMs e a da arte (~/media/.es-de, com um
# link por tipo para a pasta do sistema em ~/media; num disco sem link
# simbolico, media_links_root a poe no disco de dentro).
frontends_esde() {
  local key dir platform name exe args exts root i n=0 systems=() dirs=()
  [[ -n ${FRONTENDS_BATOCERA_DONE:-} ]] || frontends_batocera
  mkdir -p "$ESDE_DIR/custom_systems" "$ESDE_DIR/settings"
  {
    printf '<?xml version="1.0"?>\n<!-- Gerado pelo FliperOS Setup (Frontend). -->\n<systemList>\n'
    while IFS='|' read -r key dir platform name exe args exts; do
      printf '  <system>\n    <name>%s</name>\n    <fullname>%s</fullname>\n    <path>%s</path>\n' \
        "${key//\//-}" "$(xml_escape "$name")" "$dir"
      exts=${exts//;/ }
      printf '    <extension>%s %s</extension>\n' "$exts" "${exts^^}"
      printf '    <command label="%s">%s</command>\n' "$(xml_escape "$name")" \
        "$(xml_escape "$(frontends_esde_command "$exe $args")")"
      printf '    <platform>%s</platform>\n    <theme>%s</theme>\n  </system>\n' "$platform" \
        "$(frontends_esde_theme "$key" "$platform")"
      systems+=("$key")
      dirs+=("$dir")
      n=$((n + 1))
    done < <(frontends_systems)
    printf '</systemList>\n'
  } > "$ESDE_DIR/custom_systems/es_systems.xml"
  root=$(media_links_root)
  for i in "${!systems[@]}"; do
    key=${systems[i]}
    # shellcheck disable=SC2086 # um par por palavra
    media_farm "$root/.es-de/${key//\//-}" "$key" $ESDE_MEDIA_LINKS
    [[ $key == batocera/* ]] && frontends_esde_batocera "$root/.es-de/${key//\//-}" "$key" "${dirs[i]}"
  done
  esde_setting ROMDirectory "$ROMS_DIR"
  esde_setting MediaDirectory "$root/.es-de"
  frontends_esde_240p
  chown -R "$FLIPEROS_USER:" "$ESDE_DIR" 2> /dev/null
  log_info "ES-DE: $n sistema(s)"
}

# frontends_esde_batocera PASTA CHAVE DIR: num console do Batocera filesystem,
# o ES-DE (uma pasta por tipo de arte) olha a dos atalhos, que tem a arte do
# FliperOS e, onde ela falta, a do Batocera (config/fliperos-batocera-media,
# feita no frontends_lists); e, sem lista do ES-DE ainda, ganha a do Batocera
# (o gamelist.xml e o mesmo formato, com os caminhos a partir da pasta do
# console). A que o ES-DE ja tem (os favoritos, as partidas dele) fica.
frontends_esde_batocera() {
  local farm=$1 key=$2 dir=$3 pair target link list
  for pair in $ESDE_MEDIA_LINKS; do
    target=$BATOCERA_MEDIA_DIR/${pair#*:}/$key link=$farm/${pair%%:*}
    # Uma pasta de verdade no lugar do link (posta a mao) fica, como no media_farm.
    if [[ -d $target ]] && [[ -L $link || ! -e $link ]]; then
      ln -sfn "$target" "$link" 2>> "$FLIPEROS_LOG"
    fi
  done
  list="$ESDE_DIR/gamelists/${key//\//-}/gamelist.xml"
  if [[ ! -f $list && -f $dir/gamelist.xml ]]; then
    mkdir -p "${list%/*}" && cp -- "$dir/gamelist.xml" "$list"
  fi
  return 0
}

# frontends_esde_theme CHAVE PLATAFORMA imprime a pasta do sistema nos temas
# do ES-DE (o logo e o fundo dele). A plataforma e a do Skyscraper, e para
# ele o Model 2, o Model 3 e os cores de MAME sao "arcade": com ela no
# <theme>, todos saiam com o logo de arcade. Os temas tem model2, model3,
# mame, fbneo e fba; os cores de MAME ficam com o do MAME (a pasta do
# GroovyMAME segue com o de arcade), o FBNeo com o dele.
frontends_esde_theme() {
  case $1 in
    model2 | model3) echo "$1" ;;
    retroarch/fbneo*) echo fbneo ;;
    retroarch/*)
      if [[ $(scraper_core_info "${1#retroarch/}" systemid) =~ ^(mame|hbmame)$ ]]; then
        echo mame
      else
        echo "$2"
      fi
      ;;
    *) echo "$2" ;;
  esac
}

# esde_setting NOME VALOR [string|bool] grava uma opcao no es_settings.xml.
esde_setting() {
  local settings="$ESDE_DIR/settings/es_settings.xml" kind=${3:-string} line
  line="<$kind name=\"$1\" value=\"$2\" />"
  mkdir -p "$ESDE_DIR/settings"
  if [[ ! -f $settings ]]; then
    printf '<?xml version="1.0"?>\n%s\n' "$line" > "$settings"
  elif grep -q "name=\"$1\"" "$settings"; then
    sed -i "s|<$kind name=\"$1\" value=\"[^\"]*\" />|$line|" "$settings"
  else
    printf '%s\n' "$line" >> "$settings"
  fi
}

ATTRACTPLUS=${ATTRACTPLUS:-attractplus}
ARCADEFLOW=${ARCADEFLOW:-/opt/fliperos/bin/fliperos-arcadeflow}

# frontends_attract_theme baixa o Arcadeflow, o tema padrao das telas do
# Attract-Mode Plus (nao vem com o FliperOS: config/fliperos-arcadeflow),
# falando com a tela de progresso por eventos. Ja instalado, nao faz nada.
frontends_attract_theme() {
  [[ $(scraper_attract_layout) == Arcadeflow ]] && return 0
  ev_step 0 "Starting"
  "$ARCADEFLOW" fetch --progress 2>> "$FLIPEROS_LOG"
}

# frontends_attract: o emulador e a tela de cada pasta no Attract-Mode Plus
# (os mesmos que o scraper cria; o que ja existe fica). Uma tela sem lista
# de jogos ganha a que o proprio Attract-Mode monta dos arquivos da pasta
# (--build-romlist); a do Scraper, com titulo, ano e arte, fica.
frontends_attract() {
  local key dir platform n=0
  # As romlists das pastas de arcade com o nome e as informacoes de cada
  # jogo (os filtros das telas leem a categoria, o fabricante e o ano): as
  # listas do FliperOS, copiadas para o Attract-Mode.
  frontends_arcade_resync
  [[ -n ${FRONTENDS_BATOCERA_DONE:-} ]] || frontends_batocera
  frontends_attract_lists
  frontends_attract_prune
  while IFS='|' read -r key dir platform _; do
    frontends_attract_system "$key" "$dir" "$platform" > /dev/null || continue
    n=$((n + 1))
  done < <(frontends_systems)
  frontends_attract_empty
  frontends_attract_defaults
  frontends_arcadeflow_sync
  frontends_arcadeflow_systems
  log_info "Attract-Mode Plus: $n sistema(s)"
}

# frontends_arcadeflow_systems: o logotipo de cada tela no menu de telas do
# Arcadeflow, que o acha pelo nome da tela entre os sistemas que ele conhece:
# "Model 2" ele conhece; "Supermodel" e "Arcade (various) (MAME 2010
# (0.139))", nao. Diz ao tema (config/fliperos-arcadeflow systems) de que
# sistema e cada tela do FliperOS, com os nomes dele: a placa do emulador
# (Model 3, GameCube), o FBNeo no core dele e, nos outros, a plataforma da
# pasta ou o nome do sistema do core. Um core de MAME ganha um sistema so
# dele ("TELA<tab>TITULO|..."), com a arte do MAME e o resto do nome por cima.
frontends_arcadeflow_systems() {
  # A tabela dos logotipos sem o tema (config/fliperos-syslogo), sempre.
  frontends_syslogo_aliases
  [[ -f $ATTRACT_DIR/layouts/Arcadeflow/data_systems.txt ]] || return 0
  frontends_system_names | "$ARCADEFLOW" systems 2>> "$FLIPEROS_LOG"
  return 0
}

# SYSLOGO_ALIASES: os sistemas do Arcadeflow de cada pasta do FliperOS
# ("NOME|SISTEMA..."), para o fliperos-syslogo desenhar o logotipo com a
# fonte e a tabela que vem na imagem, sem o tema instalado.
SYSLOGO_ALIASES=${SYSLOGO_ALIASES:-/var/lib/fliperos/syslogo-aliases}

frontends_syslogo_aliases() {
  local tmp
  mkdir -p "${SYSLOGO_ALIASES%/*}" 2> /dev/null
  tmp=$(mktemp "$SYSLOGO_ALIASES.XXXXXX" 2> /dev/null) || return 0
  # Sem o titulo de um sistema proprio (o "<tab>MAME 2010"): o glifo dele so
  # existe na fonte do tema.
  frontends_system_names | sed 's/\t[^|]*//' > "$tmp"
  # Igual ao de antes, fica o de antes: a lista de logotipos guardada
  # (fliperos-syslogo list, o cache que o Game Packages le) vale pela data dele.
  if cmp -s "$tmp" "$SYSLOGO_ALIASES"; then
    rm -f "$tmp"
  else
    chmod 644 "$tmp"
    mv -f "$tmp" "$SYSLOGO_ALIASES"
  fi
  # A lista ja pronta para a proxima pagina (desenhar cada logotipo leva uns 3 s).
  [[ ! -f ${CUSTOM_GAMES_SYSLOGO:-} ]] || python3 "$CUSTOM_GAMES_SYSLOGO" list > /dev/null 2>&1
  return 0
}

# frontends_system_names: "NOME[<tab>TITULO]|SISTEMA..." de cada pasta com
# jogos, com os nomes de sistema do Arcadeflow.
frontends_system_names() {
  local key platform name core corename systems title
  while IFS='|' read -r key _ platform name _; do
    title=""
    case $key in
      mame) systems=mame ;;
      hbmame) systems="hbmame|arcade" ;;
      model2) systems="sega model 2" ;;
      model3) systems="sega model 3" ;;
      odin) systems="sega hikaru|hikaru|arcade" ;;
      chihiro) systems="sega chihiro|chihiro|arcade" ;;
      neogeolauncher) systems="neo geo|neogeo|arcade" ;;
      cps2recomp) systems="capcom cps-2|cps2|cps-2|arcade" ;;
      copperline | amiberry) systems="commodore amiga|amiga" ;;
      naomi2) systems="naomi 2" ;;
      dolphin) systems=gamecube ;;
      retroarch/*)
        core=${key#retroarch/}
        corename=$(scraper_core_info "$core" corename)
        systems="$platform|$(scraper_core_info "$core" systemname)"
        if [[ $platform == arcade || $platform == fba ]]; then
          case ${corename,,} in
            mame*)
              # Um core de MAME e um MAME a parte, com o nome dele sem a
              # versao ("MAME 2010 (0.139)": MAME 2010): nao outro "MAME" ao
              # lado do do GroovyMAME.
              systems="mame|arcade"
              title=${corename%% (*}
              ;;
            *finalburn*neo* | fbneo*) systems="fbneo|arcade" ;;
            *) systems="arcade" ;;
          esac
        fi
        ;;
      *) systems=$platform ;;
    esac
    printf '%s%s|%s\n' "$name" "${title:+$'\t'$title}" "$systems"
  done < <(frontends_systems)
}

# frontends_attract_defaults: os padroes do FliperOS no Attract-Mode Plus, a
# cada abertura do launcher (fliperos-setup --session-start) e ao gravar as
# telas. Nao com ele aberto.
# - O controle do Button mapping no input_map (buttons_attract).
# - Toda tela no Arcadeflow (com o tema instalado): as que estao no Basic ou
#   no BasicPlus, o layout que o Attract-Mode Plus da as telas que ele mesmo
#   cria. A de outro layout, escolhido pela pessoa, fica.
# - O que o tema instalado ainda nao recebeu do FliperOS: as opcoes e a linha
#   que mostra a lista de clones de um jogo (fliperos-arcadeflow prefs).
frontends_attract_defaults() {
  local acfg
  pgrep -x "${ATTRACTPLUS##*/}" > /dev/null 2>&1 && return 0
  # O controle do Setup > Joysticks > Button mapping.
  buttons_attract
  [[ $(scraper_attract_layout) == Arcadeflow ]] || return 0
  "$ARCADEFLOW" prefs 2>> "$FLIPEROS_LOG"
  for acfg in "$ATTRACT_DIR/attract.cfg" "$ATTRACT_DIR/config/displays.cfg"; do
    [[ -f $acfg ]] && grep -qE '^[[:space:]]+layout[[:space:]]+Basic(Plus)?[[:space:]]*$' "$acfg" || continue
    sed -i -E 's/^([[:space:]]+layout[[:space:]]+)Basic(Plus)?[[:space:]]*$/\1Arcadeflow/' "$acfg"
    chown "$FLIPEROS_USER:" "$acfg" 2> /dev/null
    log_info "Attract-Mode Plus: telas de ${acfg##*/} no Arcadeflow"
  done
  return 0
}

# frontends_attract_empty: a romlist sem nenhum jogo sai (com o banco do
# Arcadeflow e as telas dela), e depois o emulador sem romlist.
# Na primeira execucao o Attract-Mode Plus cria um emulador, uma romlist e
# uma tela para cada programa que acha no sistema (mame, flycast, pcsx2...),
# com a pasta de ROMs dele e nao a do FliperOS: telas vazias ao lado das do
# Setup. As colecoes do Arcadeflow ("AF ...") sao dele. Sem o Attract-Mode
# Plus instalado nao ha quem monte a lista, e nada sai; nao com ele aberto.
frontends_attract_empty() {
  local list name cfg acfg display
  local -A used=()
  have "$ATTRACTPLUS" || return 0
  pgrep -x "${ATTRACTPLUS##*/}" > /dev/null 2>&1 && return 0
  for list in "$ATTRACT_DIR"/romlists/*.txt; do
    [[ -f $list ]] || continue
    name=${list##*/}
    name=${name%.txt}
    [[ $name == "AF "* ]] && continue
    grep -qv -e '^#' -e '^[[:space:]]*$' "$list" && continue
    rm -f "${list%.txt}".{txt,db1,db2,tag}
    for acfg in "$ATTRACT_DIR/attract.cfg" "$ATTRACT_DIR/config/displays.cfg"; do
      [[ -f $acfg ]] || continue
      while IFS= read -r display; do
        scraper_attract_display_remove "$acfg" "$display"
      done < <(scraper_attract_romlist_displays "$acfg" "$name")
    done
    log_info "Attract-Mode Plus: romlist $name vazia, apagada"
  done
  # Fica o emulador com romlist do nome dele e o que aparece na coluna
  # Emulator de outra (a lista ATTRACT_ROMLIST_ALL, as colecoes).
  for list in "$ATTRACT_DIR"/romlists/*.txt; do
    [[ -f $list ]] || continue
    name=${list##*/}
    used[${name%.txt}]=1
  done
  while IFS= read -r name; do
    used[$name]=1
  done < <(cat "$ATTRACT_DIR"/romlists/*.txt 2> /dev/null | awk -F';' '!/^#/ && $3 != "" { sub(/\r$/, "", $3); print $3 }' | sort -u)
  for cfg in "$ATTRACT_DIR"/emulators/*.cfg; do
    [[ -f $cfg ]] || continue
    name=${cfg##*/}
    name=${name%.cfg}
    [[ -n ${used[$name]:-} ]] && continue
    rm -f "$cfg"
    log_info "Attract-Mode Plus: emulador $name sem romlist, removido"
  done
  return 0
}

# frontends_attract_prune: uma pasta que ficou sem jogos sai do Attract-Mode
# Plus. O emulador que o Setup criou para ela, a tela, a romlist (com o banco
# do Arcadeflow) e os jogos dela na lista ATTRACT_ROMLIST_ALL sao apagados; a
# tela seguia la, com jogos que nao abrem. Um emulador da pessoa (sem o
# cabecalho do Setup) e uma pasta que nao existe agora (um disco fora) ficam.
# Nao com o Attract-Mode aberto.
frontends_attract_prune() {
  local cfg name dir acfg all rest
  pgrep -x "${ATTRACTPLUS##*/}" > /dev/null 2>&1 && return 0
  for cfg in "$ATTRACT_DIR"/emulators/*.cfg; do
    [[ -f $cfg ]] && head -1 "$cfg" | grep -q '^# Criado pelo FliperOS Setup' || continue
    dir=$(awk '$1 == "rompath" { sub(/^rompath[ \t]+/, ""); print; exit }' "$cfg")
    dir=${dir%/}
    [[ -n $dir && -d $dir ]] || continue
    (($(scraper_count "$dir") > 0)) && continue
    name=${cfg##*/}
    name=${name%.cfg}
    rm -f "$cfg" "$ATTRACT_DIR/romlists/$name".{txt,db1,db2,tag}
    for acfg in "$ATTRACT_DIR/attract.cfg" "$ATTRACT_DIR/config/displays.cfg"; do
      scraper_attract_display_remove "$acfg" "$name"
    done
    all="$ATTRACT_DIR/romlists/$ATTRACT_ROMLIST_ALL.txt"
    if [[ -f $all ]]; then
      rest=$(awk -F';' -v e="$name" 'NR == 1 || $3 != e' "$all"; printf x)
      printf '%s' "${rest%x}" > "$all"
    fi
    log_info "Attract-Mode Plus: $name sem jogos, saiu das telas"
  done
  return 0
}

# O Arcadeflow nao le o titulo, o ano e o genero da romlist a cada vez: guarda
# o que leu em romlists/<emulador>.db1 e depois so acrescenta os jogos que
# faltam nele. Uma romlist refeita (ROM List, Scraper) seguia na tela com o
# nome do arquivo de antes, sem ano nem fabricante.
# frontends_arcadeflow_sync esvazia o .db1 mais velho que a romlist: o tema le
# de novo todos os jogos dela ao abrir a tela, e o .db2 (favoritos, vezes
# jogadas, ultima vez) fica. Sem .db2 o .db1 sai, e o tema refaz os dois. Nao
# com o Attract-Mode aberto (o tema regrava o banco); fica para a vez
# seguinte, no fliperos-setup --session-start.
frontends_arcadeflow_sync() {
  local list db n=0
  pgrep -x "${ATTRACTPLUS##*/}" > /dev/null 2>&1 && return 0
  for list in "$ATTRACT_DIR"/romlists/*.txt; do
    db=${list%.txt}.db1
    [[ -f $db ]] || continue
    if [[ ! $list -nt $db ]]; then
      frontends_arcadeflow_fill "$list" "$db"
      continue
    fi
    if [[ -f ${list%.txt}.db2 ]]; then
      printf 'return({\n})\n' > "$db"
    else
      rm -f "$db"
    fi
    n=$((n + 1))
  done
  ((n)) && log_info "Arcadeflow: $n romlist(s) para ler de novo"
  return 0
}

# frontends_arcadeflow_fill ROMLIST DB1: o scraper do Arcadeflow troca o
# titulo, o ano, o fabricante, o genero, os jogadores, a rotacao, o controle e
# os botoes do jogo pelo que o ArcadeDB responde, e sem resposta grava vazio:
# o jogo raspado ficava sem nome e sem os indicadores do topo (jogadores,
# controle, botoes). O campo vazio no .db1 volta a ter o valor da romlist; o
# que o scraper preencheu fica. Reescreve no lugar, so se houver o que mudar.
frontends_arcadeflow_fill() {
  local list=$1 db=$2 tmp
  grep -q '^      z_[a-z]* = ""$' "$db" || return 0
  tmp=$(mktemp) || return 0
  if awk -v list="$list" '
    BEGIN {
      col["z_title"] = 2; col["z_year"] = 5; col["z_manufacturer"] = 6; col["z_category"] = 7
      col["z_players"] = 8; col["z_rotation"] = 9; col["z_control"] = 10; col["z_buttons"] = 17
      while ((getline line < list) > 0) {
        sub(/\r$/, "", line)
        if (line ~ /^#/ || split(line, f, ";") < 2) continue
        for (key in col) {
          v = f[col[key]]
          gsub(/"/, "\047", v)
          if (v != "" && v !~ /\\/) val[f[1], key] = v
        }
      }
    }
    /^   "[^"]+" : [{]$/ { name = $0; sub(/^   "/, "", name); sub(/" : [{]$/, "", name) }
    /^      z_[a-z]+ = ""$/ && ((name, $1) in val) { printf "      %s = \"%s\"\n", $1, val[name, $1]; next }
    { print }' "$db" > "$tmp" && ! cmp -s "$tmp" "$db"; then
    cat "$tmp" > "$db"
    log_info "Arcadeflow: ${db##*/} com os campos da romlist de volta"
  fi
  rm -f "$tmp"
  return 0
}

# O modo de video do console, "LARGURA,ALTURA": o do boot, em que os
# frontends em KMS abrem (config/fliperos-kms-run).
FB_SIZE=${FLIPEROS_FB_SIZE:-/sys/class/graphics/fb0/virtual_size}

# frontends_arcadeflow_screen: num tubo de 15 kHz em modo de pixel largo
# (640x240) o Arcadeflow desenha em 4:3 e a imagem e esticada ate a largura
# do modo (config/fliperos-arcadeflow screen); em outro modo ou monitor,
# volta ao tamanho da tela. O modo e o do console agora ou, sem ele, o
# escolhido no Video Setup. A cada abertura do launcher (fliperos-setup
# --session-start): o modo de boot pode ter mudado.
frontends_arcadeflow_screen() {
  local w="" h=""
  [[ -f $ATTRACT_DIR/layouts/Arcadeflow/layout.nut ]] || return 0
  if ! frontends_crt; then
    "$ARCADEFLOW" screen 2>> "$FLIPEROS_LOG"
    return 0
  fi
  [[ -r $FB_SIZE ]] && IFS=', ' read -r w h _ < "$FB_SIZE"
  [[ $w =~ ^[1-9][0-9]*$ && $h =~ ^[1-9][0-9]*$ ]] || read -r w h _ <<< "$(geometry_mode)"
  "$ARCADEFLOW" screen "$w" "$h" 2>> "$FLIPEROS_LOG"
  return 0
}

# frontends_attract_system CHAVE PASTA PLATAFORMA: o emulador, a tela e (se
# faltar) a lista de jogos de uma pasta; imprime o nome do emulador.
frontends_attract_system() {
  local name
  name=$(scraper_attract_prepare "$1" "$2" "$3") || return 1
  if [[ ! -s $ATTRACT_DIR/romlists/$name.txt ]] && have "$ATTRACTPLUS"; then
    runuser -u "$FLIPEROS_USER" -- "$ATTRACTPLUS" --build-romlist "$name" -o "$name" >> "$FLIPEROS_LOG" 2>&1
  else
    frontends_attract_refresh "$1" "$2" "$name"
  fi
  printf '%s\n' "$name"
}

# frontends_attract_refresh CHAVE PASTA EMULADOR: a lista que ja existe segue
# a pasta. O jogo copiado depois de a lista ser feita entra nela, com o nome
# do arquivo (como no --build-romlist), e o que saiu da pasta sai da lista; as
# outras linhas ficam como estao (o titulo e o ano do Scraper). Vale o romext
# do emulador, na pasta e nao nas de dentro dela, como o Attract-Mode le.
# A lista de arcade com os nomes de verdade (ROM List, Scraper) nao: ela nao
# tem os BIOS da pasta e tem os clones sem arquivo de um romset merged; quem
# a refaz e o Setup > Games > AttractPlus ROM List. Uma pasta que nao existe agora
# (um disco fora) ou sem nenhum jogo nao mexe na lista.
frontends_attract_refresh() {
  local key=$1 dir=$2 name=$3 list cfg exts tmp
  list="$ATTRACT_DIR/romlists/$name.txt"
  cfg="$ATTRACT_DIR/emulators/$name.cfg"
  [[ -s $list && -f $cfg && -d $dir ]] || return 0
  if scraper_arcade "$key" && awk -F';' '!/^#/ && NF > 1 && $2 != $1 { f = 1; exit } END { exit !f }' "$list"; then
    return 0
  fi
  exts=$(awk '$1 == "romext" { sub(/^romext[ \t]+/, ""); sub(/[ \t\r]+$/, ""); print; exit }' "$cfg")
  [[ -n $exts ]] || return 0
  tmp=$(mktemp) || return 0
  if find -H "$dir" -maxdepth 1 -type f ! -name '.*' ! -name '*;*' -printf '%f\n' 2> /dev/null | LC_ALL=C sort |
    awk -v exts="$exts" -v list="$list" -v emulator="$name" '
      BEGIN { n = split(tolower(exts), ext, ";"); fields = 21 }
      {
        for (i = 1; i <= n; i++) {
          l = length(ext[i])
          if (l && length($0) > l && tolower(substr($0, length($0) - l + 1)) == ext[i]) {
            rom = substr($0, 1, length($0) - l)
            if (!(rom in have)) { have[rom] = 1; order[++roms] = rom }
            break
          }
        }
      }
      END {
        if (!roms) exit 1
        while ((getline line < list) > 0) {
          if (line ~ /^#/) {
            if (!lines) fields = split(line, f, ";")
          } else if (line !~ /^[ \t\r]*$/) {
            split(line, f, ";")
            if (!(f[1] in have)) continue
            seen[f[1]] = 1
          }
          out[++lines] = line
        }
        for (i = 1; i <= lines; i++) print out[i]
        for (i = 1; i <= roms; i++) {
          if (order[i] in seen) continue
          line = order[i] ";" order[i] ";" emulator
          for (j = 3; j < fields; j++) line = line ";"
          print line
        }
      }' > "$tmp" && ! cmp -s "$tmp" "$list"; then
    cat "$tmp" > "$list"
    log_info "Attract-Mode Plus: lista $name acertada com a pasta ($(grep -cv '^#' "$list") jogos)"
  fi
  rm -f "$tmp"
  return 0
}

# ── As listas de jogos de arcade ─────────────────────────────────
# Setup > Games > AttractPlus ROM List: a lista de cada pasta de arcade com o
# nome de verdade de cada jogo, do -listxml do GroovyMAME (fliperos-romclean
# romlist), no formato das romlists do Attract-Mode. A pasta do core
# mame2010 le primeiro o XML do 0.139. Uma lista a mais, ATTRACT_ROMLIST_ALL,
# junta todas numa tela so. As listas sao do FliperOS (FLIPEROS_LISTS: o
# frontend do FliperOS e o painel web as leem); o Attract-Mode Plus e um
# frontend opcional, e so quando ele esta ganha uma copia delas nas romlists
# dele (frontends_attract_lists).
ATTRACT_ROMLIST_ALL=${ATTRACT_ROMLIST_ALL:-Arcade}
FLIPEROS_LISTS=${FLIPEROS_LISTS:-/home/fliperos/.local/share/fliperos/lists}

# frontends_attract_wanted: o Attract-Mode Plus esta instalado (ou ja foi
# configurado): as listas vao para ele tambem.
frontends_attract_wanted() {
  launcher_installed attractplus || [[ -d $ATTRACT_DIR/emulators || -d $ATTRACT_DIR/romlists ]]
}

# frontends_attract_lists copia as listas do FliperOS que mudaram para as
# romlists do Attract-Mode.
frontends_attract_lists() {
  local list target
  [[ -d $FLIPEROS_LISTS ]] || return 0
  mkdir -p "$ATTRACT_DIR/romlists" || return 1
  for list in "$FLIPEROS_LISTS"/*.txt; do
    [[ -f $list ]] || continue
    target="$ATTRACT_DIR/romlists/${list##*/}"
    cmp -s "$list" "$target" || cp -f "$list" "$target"
  done
  return 0
}

# frontends_lists: as listas do FliperOS em dia com as pastas e, com o
# Attract-Mode Plus, as telas e as romlists dele (fliperos-setup --romlists).
frontends_lists() {
  frontends_arcade_resync
  frontends_openbor_meta
  frontends_batocera
  frontends_gamemeta
  if frontends_attract_wanted; then
    frontends_attract > /dev/null
    chown -R "$FLIPEROS_USER:" "$ATTRACT_DIR" 2> /dev/null
  fi
  return 0
}

# frontends_batocera: a arte e os dados que o Batocera guarda ao lado dos
# jogos de cada console do Batocera filesystem (config/fliperos-batocera-media):
# as imagens e os videos onde falta a arte do FliperOS, as descricoes e, na
# lista do console, o titulo, o ano, o fabricante, o genero e os jogadores do
# gamelist.xml (antes das edicoes do "+", que valem por cima). Como o usuario:
# os arquivos sao dele. O Attract-Mode e o ES-DE refeitos sozinhos (o
# frontends_configure de cada update) passam por aqui antes, uma vez por
# execucao (FRONTENDS_BATOCERA_DONE): as pastas de arte deles apontam para os
# atalhos, que tem de existir.
BATOCERA_MEDIA_CMD=${BATOCERA_MEDIA_CMD:-$FLIPEROS_BIN/fliperos-batocera-media}
frontends_batocera() {
  local key dir name exts args=()
  FRONTENDS_BATOCERA_DONE=1
  [[ -f $BATOCERA_MEDIA_CMD ]] || return 0
  while IFS='|' read -r key dir _ name _ _ exts; do
    [[ $key == batocera/* ]] && args+=("$key" "$dir" "$FLIPEROS_LISTS/${name//\//-}.txt" "${exts:--}")
  done < <(frontends_systems)
  ((${#args[@]})) || return 0
  if ((EUID == 0)) && id "${FLIPEROS_USER:-fliperos}" > /dev/null 2>&1; then
    runuser -u "$FLIPEROS_USER" -- python3 "$BATOCERA_MEDIA_CMD" refresh "${args[@]}" > /dev/null 2>> "$FLIPEROS_LOG"
  else
    python3 "$BATOCERA_MEDIA_CMD" refresh "${args[@]}" > /dev/null 2>> "${FLIPEROS_LOG:-/dev/null}"
  fi
  return 0
}

# frontends_gamemeta: os metadados que a pessoa editou (o "+" de cada jogo no
# painel, config/fliperos-gamemeta) de volta nas listas refeitas, em cada
# pasta que tem edicao. Como o usuario: as listas sao dele.
GAMEMETA_CMD=${GAMEMETA_CMD:-$FLIPEROS_BIN/fliperos-gamemeta}
frontends_gamemeta() {
  local store key dir name keys
  store=$(getent passwd "${FLIPEROS_USER:-fliperos}" | cut -d: -f6)/.config/fliperos/game-meta.tsv
  [[ -x $GAMEMETA_CMD && -s $store ]] || return 0
  keys=$(cut -f1 "$store" | sort -u)
  while IFS='|' read -r key dir _ name _; do
    grep -qxF -- "$key" <<< "$keys" || continue
    if ((EUID == 0)) && id "${FLIPEROS_USER:-fliperos}" > /dev/null 2>&1; then
      runuser -u "$FLIPEROS_USER" -- python3 "$GAMEMETA_CMD" apply "$key" "$FLIPEROS_LISTS/${name//\//-}.txt" "$dir" > /dev/null 2>> "$FLIPEROS_LOG"
    else
      python3 "$GAMEMETA_CMD" apply "$key" "$FLIPEROS_LISTS/${name//\//-}.txt" "$dir" > /dev/null 2>> "${FLIPEROS_LOG:-/dev/null}"
    fi
  done < <(frontends_systems)
  return 0
}

# frontends_names [CHAVE]: os dados dos jogos que as listas do FliperOS nao
# tem (config/fliperos-web): o que o Scraper do Setup trouxe, do cache do
# Skyscraper (--skyscraper: lists/<sistema>.meta, a descricao e a arte em
# ~/media), e o nome de verdade dos consoles e das subpastas do FBNeo, pelo
# CRC nos .dat No-Intro, pelos DATs do FBNeo e pelas listas de software do
# MAME (--names: lists/<sistema>.names; as de arcade do MAME ficam de fora, a
# lista delas ja tem o nome). Com CHAVE, so aquela pasta. Como o usuario: as
# listas e a arte sao dele.
WEB_NAMES_CMD=${WEB_NAMES_CMD:-$FLIPEROS_BIN/fliperos-web}
frontends_names() {
  local only=${1:-} line key lines=() out
  [[ -f $WEB_NAMES_CMD ]] || return 0
  while IFS= read -r line; do
    key=${line%%|*}
    [[ -z $only || $key == "$only" ]] || continue
    if scraper_arcade "$key"; then lines+=("$line|1"); else lines+=("$line|0"); fi
  done < <(frontends_systems)
  ((${#lines[@]})) || return 0
  if ((EUID == 0)) && id "${FLIPEROS_USER:-fliperos}" > /dev/null 2>&1; then
    out=$(printf '%s\n' "${lines[@]}" |
      runuser -u "${FLIPEROS_USER:-fliperos}" -- python3 "$WEB_NAMES_CMD" --names --skyscraper 2>> "$FLIPEROS_LOG")
  else
    out=$(printf '%s\n' "${lines[@]}" | python3 "$WEB_NAMES_CMD" --names --skyscraper 2>> "${FLIPEROS_LOG:-/dev/null}")
  fi
  [[ -n $out ]] && log_info "Dados dos jogos: $(awk -F'\t' '
    $1 == "skyscraper" { if ($3) printf "%s Scraper %d  ", $2, $3; next }
    $2 { printf "%s %d/%d  ", $1, $2, $3 }' <<< "$out")"
  return 0
}

# frontends_romlist_systems imprime "chave|pasta|plataforma|quantidade|emulador"
# das pastas de arcade com jogos.
frontends_romlist_systems() {
  local key dir platform count name
  while IFS='|' read -r key dir platform count; do
    scraper_arcade "$key" || continue
    IFS='|' read -r name _ <<< "$(scraper_attract_emulator "$key")"
    [[ -n $name ]] && printf '%s|%s|%s|%s|%s\n' "$key" "$dir" "$platform" "$count" "$name"
  done < <(scraper_detect)
  return 0
}

# A pasta de cada romlist de arcade quando ela foi feita: "EMULADOR<TAB>md5
# dos nomes dos arquivos". Comparar os arquivos com a romlist nao serve: a
# AttractPlus ROM List deixa as BIOS de fora de proposito.
FRONTENDS_ROMLIST_STATE=${FRONTENDS_ROMLIST_STATE:-/var/lib/fliperos/attract-romlists.state}

# frontends_folder_signature PASTA: o md5 dos nomes dos arquivos dela. A
# versao da romlist entra junto: quando o que ela leva muda (a 2, o sistema do
# Flycast pela BIOS; a 3, os botoes do Controls.dat e da tabela do Flycast),
# as que ja existem sao refeitas ao abrir o frontend.
FRONTENDS_ROMLIST_VERSION=3
frontends_folder_signature() {
  { printf 'romlist %s\n' "$FRONTENDS_ROMLIST_VERSION"
    # O HBMAME instalado depois da lista (ou noutra versao): ela ganha os clones e as
    # informacoes do XML dele, entao o que ele e entra na assinatura.
    [[ ${1##*/} == hbmame ]] && printf 'hbgroovymame %s\n' "$(hbgroovymame_version 2> /dev/null)"
    find -H "$1" -maxdepth 1 -type f ! -name '.*' -printf '%f\n' 2> /dev/null | LC_ALL=C sort; } | md5sum | cut -c1-32
}

# frontends_romlist_state_save EMULADOR PASTA guarda a pasta da romlist feita.
frontends_romlist_state_save() {
  local tmp sig
  sig=$(frontends_folder_signature "$2")
  mkdir -p "$(dirname "$FRONTENDS_ROMLIST_STATE")" 2> /dev/null
  tmp=$(mktemp "$FRONTENDS_ROMLIST_STATE.XXXXXX") || return 1
  awk -F'\t' -v n="$1" '$1 != n' "$FRONTENDS_ROMLIST_STATE" 2> /dev/null > "$tmp"
  printf '%s\t%s\n' "$1" "$sig" >> "$tmp"
  chmod 644 "$tmp"
  mv -f "$tmp" "$FRONTENDS_ROMLIST_STATE"
}

# frontends_arcade_stale PASTA EMULADOR: a romlist da pasta de arcade esta
# atrasada - nao existe, tem so o nome do arquivo de cada jogo (sem as
# informacoes do MAME: os filtros de categoria, fabricante e ano das telas
# ficam vazios) ou a pasta mudou desde que ela foi feita (jogos postos
# depois da AttractPlus ROM List, pelo Downloader ou pela rede).
frontends_arcade_stale() {
  local dir=$1 name=$2 list="$FLIPEROS_LISTS/$2.txt" saved
  [[ -s $list ]] || return 0
  awk -F';' '!/^#/ && NF > 1 && $2 != $1 { f = 1; exit } END { exit !f }' "$list" || return 0
  saved=$(awk -F'\t' -v n="$name" '$1 == n { s = $2 } END { print s }' "$FRONTENDS_ROMLIST_STATE" 2> /dev/null)
  [[ $saved != "$(frontends_folder_signature "$dir")" ]]
}

# frontends_arcade_resync refaz as romlists de arcade (como a AttractPlus ROM
# List) quando alguma esta atrasada, so com a lista do GroovyMAME ja no
# cache: le-la de novo (o -listxml) leva um minuto, e isto roda ao abrir o
# frontend. Sem o cache, a romlist simples fica ate a AttractPlus ROM List;
# com FRONTENDS_RESYNC_FULL=1 (o frontend do FliperOS, em segundo plano) o
# -listxml e lido na hora, e os jogos novos ja ganham o nome do MAME.
frontends_arcade_resync() {
  local line key dir name stale=0 version
  local -a systems
  ((${FRONTENDS_RESYNCING:-0})) && return 0
  mapfile -t systems < <(frontends_romlist_systems)
  ((${#systems[@]})) || return 0
  for line in "${systems[@]}"; do
    IFS='|' read -r key dir _ _ name <<< "$line"
    frontends_arcade_stale "$dir" "$name" && stale=1
  done
  ((stale)) || return 0
  version=$(groovymame_version)
  if [[ -z $version || ! -f $ROMCLEAN_CACHE/romclean-groovymame-$version.json ]] && ((!${FRONTENDS_RESYNC_FULL:-0})); then
    log_info "Attract-Mode Plus: romlist de arcade atrasada, sem a lista do GroovyMAME no cache (AttractPlus ROM List)"
    return 0
  fi
  log_info "Attract-Mode Plus: romlists de arcade refeitas (jogos novos ou sem as informacoes)"
  FRONTENDS_RESYNCING=1 frontends_romlist /dev/null "${systems[@]}" > /dev/null
}

# frontends_romlist RESULTADO SISTEMA... (linhas do frontends_romlist_systems)
# cria o emulador e a tela que faltam e grava as romlists, falando com a tela
# de progresso. RESULTADO ganha "emulador<TAB>jogos<TAB>clones<TAB>fora do XML"
# por pasta e "total<TAB>jogos". Os clones sem arquivo proprio (romset
# merged) so entram no MAME: o GroovyMAME abre o jogo pelo nome e acha o
# clone no zip do pai; os outros emuladores abrem o arquivo.
frontends_romlist() {
  local result=$1 line key emu dir platform count name xml catver controls flycast clones
  local -a specs=() source=()
  shift
  ev_step 0 "Preparing Attract-Mode Plus"
  for line in "$@"; do
    IFS='|' read -r key dir platform count name <<< "$line"
    if frontends_attract_wanted; then
      name=$(scraper_attract_prepare "$key" "$dir" "$platform") || continue
    else
      IFS='|' read -r name _ <<< "$(scraper_attract_emulator "$key")"
      [[ -n $name ]] || continue
    fi
    # O console do Batocera filesystem decide pelo que o abre (o mame dele no
    # GroovyMAME, o naomi no Flycast): lib/batocera.sh.
    emu=$key
    [[ $key == batocera/* ]] && declare -F batocera_resolve > /dev/null && emu=$(batocera_resolve "$key")
    xml=main
    [[ $emu == retroarch/mame2010 && -f $MAME2010_XML ]] && xml=alt
    # O HBMAME (a pasta hbmame, quando o hbgroovymame esta instalado): o XML dele
    # tem os hacks e homebrews, que o do GroovyMAME nao conhece.
    [[ $emu == hbmame ]] && hbgroovymame_installed && xml=hb
    # Os clones sem arquivo proprio de um romset merged (o zip do pai os traz): no
    # MAME sempre; no HBMAME so com o XML dele (o do GroovyMAME nao conhece os
    # hacks que vem dentro do zip, e listaria jogos que o zip nao tem).
    clones=0
    [[ $emu == mame || $xml == hb ]] && clones=1
    # Naomi, Naomi 2 e Atomiswave: so os jogos daquele sistema, pela BIOS
    # (as tres pastas podem ser a mesma, com o romset inteiro do Flycast).
    flycast=
    [[ $emu == naomi || $emu == naomi2 || $emu == atomiswave ]] && flycast=$emu
    specs+=(--system "$name|$dir|$xml|$clones|$flycast")
  done
  ((${#specs[@]})) || ev_fail "No arcade folder with games" || return 1
  scraper_attract_display "$ATTRACT_ROMLIST_ALL"
  mapfile -t source < <(romclean_xml_args groovymame)
  [[ -f $MAME2010_XML ]] && source+=(--alt-xml "$MAME2010_XML" --alt-cache "$ROMCLEAN_CACHE/romclean-mame2010.json")
  if hbgroovymame_installed; then
    source+=(--hb-xml-command "$HBGROOVYMAME -listxml")
    [[ -n $(hbgroovymame_version) ]] &&
      source+=(--hb-cache "$ROMCLEAN_CACHE/romclean-hbgroovymame-$(hbgroovymame_version).json")
  fi
  catver=$(romclean_data_find catver.ini "$ROMS_DIR/mame") && source+=(--catver "$catver")
  # Os botoes de verdade de cada jogo (o Controls.dat e a tabela do Flycast,
  # como no ROM Cleaner): o XML da o painel generico a Naomi e Atomiswave.
  controls=$(romclean_data_find controls.xml "$ROMS_DIR/mame") && source+=(--controls-xml "$controls")
  [[ -f $ROMCLEAN_DATA/flycast-controls.tsv ]] && source+=(--flycast-controls "$ROMCLEAN_DATA/flycast-controls.tsv")
  log_info "AttractPlus ROM List: $*"
  mkdir -p "$FLIPEROS_LISTS" || { ev_fail "Could not create $FLIPEROS_LISTS"; return 1; }
  if ! "$ROMCLEAN" romlist "${source[@]}" "${specs[@]}" --out "$FLIPEROS_LISTS" \
    --combined "$ATTRACT_ROMLIST_ALL" --progress --result "$result" 2>> "$FLIPEROS_LOG"; then
    ev_fail "Could not read the GroovyMAME game list (details in the log)"
    return 1
  fi
  # A pasta de cada romlist feita: muda, e ela e refeita ao abrir o frontend.
  for line in "$@"; do
    IFS='|' read -r _ dir _ _ name <<< "$line"
    frontends_romlist_state_save "$name" "$dir"
  done
  chown -R "$FLIPEROS_USER:" "${FLIPEROS_LISTS%/lists}" 2> /dev/null
  # Com o Attract-Mode Plus: as listas vao para ele, e as outras pastas com
  # jogos (consoles, as de arcade nao marcadas) ganham o emulador, a tela e
  # a lista que faltarem, para todo sistema aparecer.
  if frontends_attract_wanted; then
    frontends_attract
    chown -R "$FLIPEROS_USER:" "$ATTRACT_DIR" 2> /dev/null
  fi
  return 0
}

# frontends_configure NOME grava os sistemas no frontend (os que precisam).
# frontends_supermodel_gone: o Model 3 passou do Supermodel ao Keisho, e a
# tela "Supermodel" virou "Model 3" (scraper_attract_emulator). Sai a tela
# velha do Attract-Mode, com o .cfg que o Setup fez (um mudado a mao fica); a
# lista do FliperOS dela sai (o Setup refaz a do Model 3) e as partidas
# jogadas, guardadas pelo nome da tela, passam para o nome novo. Os
# favoritos sao pela pasta (model3) e ficam.
frontends_supermodel_gone() {
  local acfg dir cfg=$ATTRACT_DIR/emulators/Supermodel.cfg
  if [[ -f $cfg ]] && head -1 "$cfg" | grep -q '^# Criado pelo FliperOS Setup'; then
    rm -f "$cfg" "$ATTRACT_DIR/romlists/Supermodel.txt"
    for acfg in "$ATTRACT_DIR/attract.cfg" "$ATTRACT_DIR/config/displays.cfg"; do
      scraper_attract_display_remove "$acfg" Supermodel
    done
  fi
  rm -f "$FLIPEROS_LISTS/Supermodel.txt"
  for dir in "${FLIPEROS_STATS:-/home/fliperos/.local/share/fliperos/stats}" "$ATTRACT_DIR/stats"; do
    [[ -d $dir/Supermodel && ! -e "$dir/Model 3" ]] && mv "$dir/Supermodel" "$dir/Model 3"
  done
  return 0
}

frontends_configure() {
  case $1 in
    attractplus) frontends_attract ;;
    pegasus) frontends_pegasus ;;
    emulationstation) frontends_esde ;;
  esac
  return 0
}

# frontends_hint NOME imprime as linhas a mais da mensagem final do Setup > Games >
# Frontend, para quem nao usa as pastas dos emuladores do FliperOS: o
# Fightcade tem as ROMs dele (config/fliperos-roms) e nao sai com Esc.
frontends_hint() {
  case $1 in
    fightcade)
      printf '%s\n' "" "Its ROMs go in $ROMS_DIR/fightcade, one folder per emulator." \
        "It needs a keyboard and a mouse; Ctrl+W closes it."
      ;;
    # O Neo Geo Launcher so mostra os jogos de Neo Geo, da pasta dele.
    neogeolauncher)
      printf '%s\n' "" "It lists only the Neo Geo games, from $ROMS_DIR/neogeolauncher." \
        "Start opens its menu; Quit launcher closes it. Main menu > Updates brings a new version."
      ;;
    # O CPS-2 Recomp so mostra os jogos de CPS-2 (e os de CPS-1 dele), da pasta dele.
    cps2recomp)
      printf '%s\n' "" "It lists only the Capcom CPS-2 games, from $ROMS_DIR/cps2recomp." \
        "It updates itself; each new version brings its games already recompiled."
      ;;
    # O AmigaVision: a imagem de disco com o launcher dele, no Amiberry ou no Copperline.
    amigavision)
      if [[ $(/opt/fliperos/bin/fliperos-amigavision emulator 2> /dev/null) == copperline ]]; then
        printf '%s\n' "" "Amiga games and demos from its own disk image, in $ROMS_DIR/amigavision (about 16 GB), run in Copperline." \
          "The menu button held, or Alt+Q, closes it; Alt+E opens the Copperline menu."
      else
        printf '%s\n' "" "Amiga games and demos from its own disk image, in $ROMS_DIR/amigavision (about 16 GB), run in Amiberry." \
          "The menu button held closes it; F12 opens the Amiberry menu."
      fi
      ;;
  esac
  return 0
}

# xml_escape TEXTO: &, < e > para XML.
xml_escape() {
  local s=$1
  s=${s//&/&amp;}
  s=${s//</&lt;}
  printf '%s\n' "${s//>/&gt;}"
}
