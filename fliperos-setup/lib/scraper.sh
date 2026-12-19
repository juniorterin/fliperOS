# shellcheck shell=bash
# Scraper: capas, logos, videos e informacoes de cada ROM, com o Skyscraper
# (o GroovyArcade tambem o empacota). Duas fases, como o proprio Skyscraper
# pede: "gather" baixa para o cache, "generate" monta a lista do frontend.
#
# A arte e os textos vao para ~/media (media_farm, abaixo), de onde todos os
# frontends leem; a lista vai para onde o frontend a procura. Com o
# GroovyMAME de launcher, a pasta do MAME so ganha a arte: o mame.ini e o
# ui.ini ja procuram em ~/media/<tipo>/mame. No Attract-Mode Plus (o
# frontend do repositorio do FliperOS) o Skyscraper precisa do .cfg do
# emulador em ~/.attract/emulators e escreve a romlist em ~/.attract/romlists
# e a arte nas pastas das linhas "artwork" desse .cfg; o Setup cria o
# emulador (com o comando que abre o jogo) e a tela (display) que faltarem,
# como o efc.sh do GroovyArcade. O ES-DE le a lista de
# ~/ES-DE/gamelists/<sistema> e o Pegasus a da propria pasta das ROMs.

ROMS_DIR=${ROMS_DIR:-/home/fliperos/roms}
SKYSCRAPER=${SKYSCRAPER:-Skyscraper}
# O cache do Skyscraper (uma pasta por plataforma), o do usuario que o roda.
SKYSCRAPER_CACHE=${SKYSCRAPER_CACHE:-/home/fliperos/.skyscraper/cache}
RA_INFO_DIR=${RA_INFO_DIR:-/opt/fliperos/retroarch/info}
RA_CORES_DIR=${RA_CORES_DIR:-/opt/fliperos/retroarch/cores}
ATTRACT_DIR=${ATTRACT_DIR:-/home/fliperos/.attract}
FLIPEROS_BIN=${FLIPEROS_BIN:-/opt/fliperos/bin}
# Onde ficava a arte da lista de jogos do GroovyMAME antes do ~/media
# (scraper_media_migrate).
MAME_SCRAPED=${MAME_SCRAPED:-/home/fliperos/.mame/scraped/mame}

# ── Midia ─────────────────────────────────────────────────────────
# ~/media tem uma pasta por tipo e, dentro, as mesmas pastas de ~/roms (a
# "chave" da pasta: mame, model2, naomi, retroarch/snes9x...), cada uma com a
# arte dos jogos da pasta de ROMs de mesmo nome:
#   snap     capturas da tela       logo     logos (wheel)
#   preview  videos                 box      capas e flyers
#   marquee  marquees               texto    descricoes (.txt)
# Assim cada pasta de jogos tem a arte dela (o video do Model 2 nao e o do
# MAME) e aceita a "custom folder" dela (Setup > Games > Folders). Antes era uma
# pasta por plataforma do Skyscraper (arcade, snes...), a mesma para todas
# as pastas de jogos da plataforma: media_refolder as passa para ca.
# O Skyscraper e o ES-DE usam subpastas de nome fixo por sistema
# (screenshots, covers...): para eles, ~/media/.skyscraper/<pasta> e
# ~/media/.es-de/<sistema do ES-DE> ("retroarch-snes9x") sao links com esses
# nomes para as pastas daqui. O Attract-Mode le pelas linhas "artwork" do emulador e o
# GroovyMAME pelo mame.ini e o ui.ini (config/).
MEDIA_DIR=${MEDIA_DIR:-/home/fliperos/media}
MEDIA_TYPES="snap preview logo box marquee texto"
# subpasta do Skyscraper:tipo
SCRAPER_MEDIA_LINKS="screenshots:snap videos:preview wheels:logo covers:box marquees:marquee"

# media_system CHAVE cria a pasta da CHAVE (a pasta de ~/roms: mame,
# retroarch/snes9x) em cada tipo de ~/media. A que e um link (a custom folder
# da pessoa, tambem com o disco fora) fica como esta.
media_system() {
  local t path
  for t in $MEDIA_TYPES; do
    path="$MEDIA_DIR/$t/$1"
    [[ -L $path ]] && continue
    mkdir -p "$path" || return 1
    chown "$FLIPEROS_USER:" "$MEDIA_DIR" "$MEDIA_DIR/$t" "${path%/*}" "$path" 2> /dev/null
  done
  return 0
}

# media_farm PASTA CHAVE SUBPASTA:TIPO... cria as pastas da CHAVE
# (media_system) e, em PASTA (dois niveis abaixo de ~/media), um link
# relativo por SUBPASTA para a do tipo. Uma SUBPASTA que ja e pasta de
# verdade fica.
media_farm() {
  local farm=$1 key=$2 pair link root=${1%/*/*}
  shift 2
  media_system "$key" || return 1
  mkdir -p "$farm" || return 1
  for pair in "$@"; do
    link="$farm/${pair%%:*}"
    [[ -d $link && ! -L $link ]] && continue
    ln -sfn "$(media_farm_target "$root" "${pair#*:}" "$key")" "$link" 2>> "$FLIPEROS_LOG" || return 1
  done
  # Fora de ~/media, as pastas que o mkdir -p acabou de criar (.local e as
  # outras, sendo root) tambem sao da pessoa.
  [[ $root == "$MEDIA_DIR" ]] || chown "$FLIPEROS_USER:" "${root%/*/*/*}" "${root%/*/*}" "${root%/*}" "$root" 2> /dev/null
  chown -h "$FLIPEROS_USER:" "$MEDIA_DIR" "$(dirname "$farm")" "$farm" "$farm"/* 2> /dev/null
  return 0
}

# media_links_root imprime onde ficam as pastas de links do Skyscraper
# (.skyscraper) e do ES-DE (.es-de): em ~/media, a nao ser que o disco dela
# nao guarde link simbolico (FAT, exFAT e NTFS: o HD externo do Storage, onde o
# ln da "Operation not permitted" e a raspagem nem comecava). Ai ficam no
# disco de dentro, em MEDIA_LINKS_HOME, com os links apontando para ~/media.
MEDIA_LINKS_HOME=${MEDIA_LINKS_HOME:-/home/fliperos/.local/share/fliperos/media-links}
media_links_root() {
  local probe="$MEDIA_DIR/.link-probe.$$"
  mkdir -p "$MEDIA_DIR" 2> /dev/null
  if ln -s . "$probe" 2> /dev/null; then
    rm -f "$probe"
    printf '%s\n' "$MEDIA_DIR"
  else
    printf '%s\n' "$MEDIA_LINKS_HOME"
  fi
}

# Os atalhos para a arte que o Batocera guarda ao lado dos jogos de cada console
# do Batocera filesystem (config/fliperos-batocera-media): BATOCERA_MEDIA_DIR/
# TIPO/batocera/CONSOLE/JOGO.ext, com a arte daqui por cima, no disco de dentro.
BATOCERA_MEDIA_DIR=${BATOCERA_MEDIA_DIR:-/home/fliperos/.local/share/fliperos/batocera-media}

# media_farm_target RAIZ TIPO CHAVE imprime para onde aponta o link do TIPO
# (snap, logo...) da CHAVE numa pasta de links de RAIZ (media_links_root):
# relativo dentro de ~/media, com o caminho inteiro fora dela.
media_farm_target() {
  if [[ $1 == "$MEDIA_DIR" ]]; then
    printf '../../%s/%s\n' "$2" "$3"
  else
    printf '%s/%s/%s\n' "$MEDIA_DIR" "$2" "$3"
  fi
}

# scraper_media CHAVE imprime a pasta de midia do Skyscraper (-o) para a
# pasta de jogos.
scraper_media() {
  local root farm
  root=$(media_links_root)
  farm="$root/.skyscraper/${1//\//-}"
  # shellcheck disable=SC2086 # um par por palavra
  media_farm "$farm" "$1" $SCRAPER_MEDIA_LINKS || return 1
  printf '%s\n' "$farm"
}

# media_link_dir LINK PASTA faz de LINK um link para PASTA (o que apontava
# para outra passa a apontar para ela). Se LINK era uma pasta, o que tem nela
# vai para PASTA (sem sobrescrever) antes; se sobrar algo, ela fica.
media_link_dir() {
  local link=$1 real=$2
  if [[ -L $link ]]; then
    [[ $(readlink -- "$link") == "$real" ]] || ln -sfn "$real" "$link"
    return 0
  fi
  mkdir -p "$real" "$(dirname "$link")" || return 1
  if [[ -d $link ]]; then
    find "$link" -mindepth 1 -maxdepth 1 -exec mv -n -t "$real" {} + 2> /dev/null
    rmdir "$link" 2> /dev/null || return 0
  fi
  ln -s "$real" "$link"
}

# media_move PASTA CHAVE SUBPASTA:TIPO... passa o que tem em
# PASTA/SUBPASTA para ~/media/TIPO/CHAVE, sem sobrescrever; as pastas
# que ficarem vazias saem.
media_move() {
  local old=$1 platform=$2 pair sub
  shift 2
  [[ -d $old && ! -L $old ]] || return 0
  for pair in "$@"; do
    sub="$old/${pair%%:*}"
    [[ -d $sub && ! -L $sub ]] || continue
    mkdir -p "$MEDIA_DIR/${pair#*:}/$platform" || continue
    find "$sub" -mindepth 1 -maxdepth 1 -exec mv -n -t "$MEDIA_DIR/${pair#*:}/$platform" {} + 2> /dev/null
    rmdir "$sub" 2> /dev/null
    chown -R "$FLIPEROS_USER:" "$MEDIA_DIR/${pair#*:}/$platform" 2> /dev/null
    log_info "Midia: $sub -> $MEDIA_DIR/${pair#*:}/$platform"
  done
  rmdir "$old" 2> /dev/null
  return 0
}

# scraper_media_migrate passa para ~/media a arte de antes dele: a da lista
# do GroovyMAME (~/.mame/scraped/mame), a do Attract-Mode
# (~/.attract/scraped/<pasta>) e a do EmulationStation e do Pegasus
# (<pasta das ROMs>/media). As listas antigas apontam para la: o Scraper as
# refaz do cache. E a arte que estava em ~/media por plataforma passa para as
# pastas de ~/roms (media_refolder). Roda no tools/cabinet-update.sh.
scraper_media_migrate() {
  local key dir platform
  # shellcheck disable=SC2086 # um par por palavra
  media_move "$MAME_SCRAPED" mame $SCRAPER_MEDIA_LINKS
  rm -f "$MAME_SCRAPED/gamelist.xml"
  rmdir "$MAME_SCRAPED" "$(dirname "$MAME_SCRAPED")" 2> /dev/null
  while IFS='|' read -r key dir platform _; do
    # shellcheck disable=SC2086
    media_move "$dir/media" "$key" $SCRAPER_MEDIA_LINKS
    media_move "$ATTRACT_DIR/scraped/${key//\//-}" "$key" snap:snap video:preview wheel:logo flyer:box \
      marquee:marquee
  done < <(scraper_detect)
  rmdir "$ATTRACT_DIR/scraped" 2> /dev/null
  media_refolder
  return 0
}

# ── Das plataformas para as pastas de ~/roms ──────────────────────
# media_empty PASTA: so tem o que o FliperOS cria sozinho (pastas e os
# _info.txt)?
media_empty() {
  [[ -z $(find "$1" -type f ! -name _info.txt -print -quit 2> /dev/null) ]]
}

# media_refolder passa a arte de ~/media/<tipo>/<plataforma> (como era:
# arcade, snes, psx...) para as pastas com o nome das de ~/roms. Uma pasta de
# ~/media/<tipo> que nao tem o nome de uma de ~/roms e de plataforma; as
# pastas de jogos dela sao as do scraper_detect (as que tem jogos agora).
# - A "principal" fica com tudo: a do MAME para arcade (as outras pastas de
#   arcade tambem procuram nela, scraper_attract_prepare), senao a primeira
#   pasta de jogos da plataforma. As outras ganham a arte dos jogos que tem,
#   pelo nome do arquivo (um hard link: nao ocupa espaco de novo).
# - A que era um link (custom folder, Setup > Games > Folders) vira o mesmo link em
#   cada pasta de jogos da plataforma, e a "old-" ao lado segue a principal.
# - Na pasta que ja e uma custom folder nada e gravado: e da pessoa.
# - Sem pasta de jogos agora (um disco fora), a de plataforma fica para a vez
#   seguinte. Roda no tools/cabinet-update.sh e a cada abertura do launcher.
media_refolder() {
  local t src platform line key dir p main dest target list link sys root detected=0
  local -a lines=() keys=()
  [[ -d $MEDIA_DIR && -d $ROMS_DIR ]] || return 0
  for t in $MEDIA_TYPES dmd; do
    for src in "$MEDIA_DIR/$t"/*; do
      [[ -d $src || -L $src ]] || continue
      platform=${src##*/}
      [[ $platform =~ ^old[0-9]*- ]] && continue
      [[ -e $ROMS_DIR/$platform || -L $ROMS_DIR/$platform ]] && continue
      if ((!detected)); then
        mapfile -t lines < <(scraper_detect)
        detected=1
      fi
      keys=()
      for line in "${lines[@]}"; do
        IFS='|' read -r key dir p _ <<< "$line"
        [[ $p == "$platform" ]] && keys+=("$key|$dir")
      done
      if [[ $platform == arcade ]]; then
        main=mame
      elif ((${#keys[@]})); then
        main=${keys[0]%%|*}
      else
        continue
      fi
      if [[ -L $src ]]; then
        target=$(readlink -- "$src")
        [[ $target == /* ]] || target=$(realpath -m -- "${src%/*}/$target")
        for key in "$main" "${keys[@]%%|*}"; do
          dest="$MEDIA_DIR/$t/$key"
          [[ -L $dest ]] && continue
          if [[ -d $dest ]]; then
            media_empty "$dest" || continue
            rm -rf -- "$dest"
          fi
          mkdir -p "${dest%/*}" && ln -s -- "$target" "$dest" || continue
          chown -h "$FLIPEROS_USER:" "${dest%/*}" "$dest" 2> /dev/null
          log_info "Midia: $dest -> $target (como era $src)"
        done
        rm -f -- "$src"
      elif media_empty "$src"; then
        rm -rf -- "$src"
      else
        dest="$MEDIA_DIR/$t/$main"
        if [[ -L $dest ]]; then
          # A principal e uma custom folder: a de plataforma fica guardada
          # ao lado dela, como a pasta de antes.
          [[ -e ${dest%/*}/old-${dest##*/} ]] || mv -- "$src" "${dest%/*}/old-${dest##*/}"
          continue
        fi
        list=$(mktemp) || continue
        for line in "${keys[@]}"; do
          key=${line%%|*} dir=${line#*|}
          [[ $key == "$main" || -L $MEDIA_DIR/$t/$key ]] && continue
          media_refolder_names "$src" "$dir" > "$list"
          [[ -s $list ]] || continue
          mkdir -p "$MEDIA_DIR/$t/$key" || continue
          (cd "$src" && { xargs -d '\n' -r cp -ln -t "$MEDIA_DIR/$t/$key" -- < "$list" 2> /dev/null ||
            xargs -d '\n' -r cp -n --preserve=all -t "$MEDIA_DIR/$t/$key" -- < "$list" 2> /dev/null; })
          chown "$FLIPEROS_USER:" "$MEDIA_DIR/$t/${key%/*}" "$MEDIA_DIR/$t/$key" 2> /dev/null
          log_info "Midia: $(wc -l < "$list") de $src tambem em $MEDIA_DIR/$t/$key"
        done
        rm -f "$list"
        mkdir -p "$dest" || continue
        chown "$FLIPEROS_USER:" "${dest%/*}" "$dest" 2> /dev/null
        find "$src" -mindepth 1 -maxdepth 1 ! -name _info.txt -exec mv -n -t "$dest" {} + 2> /dev/null
        rm -f "$src/_info.txt"
        rmdir "$src" 2> /dev/null
        log_info "Midia: $src -> $dest"
      fi
      # A pasta guardada de uma custom folder (Setup > Games > Folders) segue a
      # principal.
      dest="$MEDIA_DIR/$t/$main"
      if [[ ! -e $src && -d ${src%/*}/old-$platform && ! -e ${dest%/*}/old-${dest##*/} ]]; then
        mv -- "${src%/*}/old-$platform" "${dest%/*}/old-${dest##*/}" 2> /dev/null
      fi
      # Os links do Skyscraper e do ES-DE que apontavam para a de plataforma.
      for root in "$MEDIA_DIR" "$MEDIA_LINKS_HOME"; do
        for link in "$root"/.skyscraper/*/* "$root"/.es-de/*/*; do
          [[ -L $link && $(readlink -- "$link") == "$(media_farm_target "$root" "$t" "$platform")" ]] || continue
          sys=${link%/*}
          sys=${sys##*/}
          key=$main
          [[ $link == "$root"/.es-de/* && -e $MEDIA_DIR/$t/${sys/#retroarch-/retroarch/} ]] &&
            key=${sys/#retroarch-/retroarch/}
          ln -sfn "$(media_farm_target "$root" "$t" "$key")" "$link"
        done
      done
    done
  done
  return 0
}

# media_refolder_names PASTA_DE_ARTE PASTA_DE_JOGOS imprime os arquivos de
# arte (so o nome) dos jogos que estao na pasta de jogos: mesmo nome, sem a
# extensao.
media_refolder_names() {
  find -H "$2" -maxdepth 1 -type f ! -name '.*' ! -name _info.txt -printf '%f\n' 2> /dev/null |
    awk -v art="$1" '
      { sub(/\.[^.]*$/, ""); rom[$0] = 1 }
      END {
        cmd = "find \"" art "\" -maxdepth 1 -type f -printf \"%f\\n\""
        while ((cmd | getline f) > 0) { n = f; sub(/\.[^.]*$/, "", n); if (n in rom) print f }
      }'
}

# scraper_texts LISTA PLATAFORMA grava a descricao de cada jogo da lista
# (gamelist.xml ou metadata.pegasus.txt) em ~/media/texto/CHAVE/<rom>.txt.
# No Attract-Mode o proprio Skyscraper as grava la (o overview do emulador e
# um link).
scraper_texts() {
  local list=$1 dest="$MEDIA_DIR/texto/$2" n
  [[ -f $list ]] || return 0
  mkdir -p "$dest" || return 0
  n=$(python3 - "$list" "$dest" << 'PY'
import os, re, sys
import xml.etree.ElementTree as ET

lst, dest = sys.argv[1], sys.argv[2]
games = []
if lst.endswith('.xml'):
    for g in ET.parse(lst).getroot().iter('game'):
        games.append((g.findtext('path') or '', g.findtext('desc') or ''))
else:
    # Pegasus: "chave: valor", continuacao recuada e " ." entre paragrafos.
    cur = key = None
    with open(lst, encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.rstrip('\n')
            if line[:1] in (' ', '\t'):
                if cur is not None and key == 'description':
                    text = line.strip()
                    cur['description'] += '\n' + ('' if text == '.' else text)
                continue
            m = re.match(r'([^:#\s][^:]*):\s?(.*)$', line)
            key = m.group(1).strip() if m else None
            if key == 'game':
                cur = {'file': '', 'description': ''}
                games.append(cur)
            elif cur is not None and key in ('file', 'description'):
                cur[key] = m.group(2)
    games = [(g['file'], g['description']) for g in games]
n = 0
for path, desc in games:
    desc = desc.strip()
    if path and desc:
        name = os.path.splitext(os.path.basename(path))[0]
        with open(os.path.join(dest, name + '.txt'), 'w', encoding='utf-8') as f:
            f.write(desc + '\n')
        n += 1
print(n)
PY
  ) || n=0
  chown -R "$FLIPEROS_USER:" "$dest" 2> /dev/null
  log_info "Textos: $n em $dest"
}

# scraper_platform PASTA: pasta de emulador de ~/roms (fliperos-roms) ->
# plataforma do Skyscraper. Os consoles do RetroArch vem pelos cores
# (scraper_libretro_platform); so entra o que o FliperOS sabe abrir.
scraper_platform() {
  case $1 in
    mame | hbmame | odin) echo arcade ;;
    # O FBNeo (o standalone do pacote fliperos-fbneo-ggpo): os sets do FBNeo, com os
    # consoles numa subpasta por sistema (arcade/, nes/, megadrive/...), como no core.
    fbneo) echo fba ;;
    # A Sega Chihiro: o xemu abre as imagens de netboot (.bin) dos sets do MAME.
    chihiro) echo arcade ;;
    # O Neo Geo Launcher: os sets do MAME/FBNeo (e os discos do Neo Geo CD).
    neogeolauncher) echo neogeo ;;
    # O CPS-2 Recomp: os sets do MAME.
    cps2recomp) echo arcade ;;
    # O Copperline e o Amiberry: o Amiga (e o CD32, pelo nome do jogo).
    copperline | amiberry) echo amiga ;;
    dreamcast) echo dreamcast ;;
    # Os arcades do Flycast, uma pasta por sistema (MAME ROM Cleaner).
    naomi | naomi2 | atomiswave) echo "$1" ;;
    # Keisho (Model 2 e 3): os .zip do MAME, que o Skyscraper
    # procura como arcade.
    model2 | model3) echo arcade ;;
    ps2) echo ps2 ;;
    psp) echo psp ;;
    # Os arcades Namco rodam no fork do PCSX2: o Skyscraper nao tem a placa,
    # entao a arte vem pela do PS2 (os mesmos jogos nos consoles).
    namco2x6) echo ps2 ;;
    ps1) echo psx ;;
    dolphin) echo gc ;;
    *) return 1 ;;
  esac
}

# scraper_file_platform PLATAFORMA ARQUIVO: a plataforma em que o
# ScreenScraper procura o jogo. Uma pasta pode ter jogos de dois sistemas: a
# do Neo Geo (o Neo Geo Launcher) tem os sets do MAME e os discos do Neo Geo
# CD, que o ScreenScraper so acha no sistema do CD (o .chd voltava sem nada).
# A do Dolphin tem discos de GameCube e de Wii: o de Wii, pelo cabecalho.
scraper_file_platform() {
  case $1:${2,,} in
    neogeo:*.chd | neogeo:*.cue | neogeo:*.iso) echo neogeocd ;;
    gc:*.wbfs | gc:*.wad) echo wii ;;
    gc:*) if scraper_wii_disc "$2"; then echo wii; else echo gc; fi ;;
    *) echo "$1" ;;
  esac
}

# scraper_wii_disc ARQUIVO: o disco e de Wii? A imagem crua (.iso, .nkit.iso)
# tem o numero do Wii em 0x18; o .rvz e o .wia, o tipo do disco (2) em 0x48;
# o .gcz, o subtipo (1) em 4. O mesmo que o wii_disc do fliperos-web.
scraper_wii_disc() {
  local h
  h=$(od -An -v -tx1 -N80 "$1" 2> /dev/null | tr -d ' \n')
  [[ ${h:48:8} == 5d1c9ea3 ]] && return 0
  [[ ${h:0:8} =~ ^(57494101|52565a01)$ && ${h:144:8} == 00000002 ]] && return 0
  [[ ${h:0:8} == 01c00bb1 && ${h:8:8} == 01000000 ]]
}

# scraper_libretro_platform SYSTEMID: o systemid do .info de um core do
# RetroArch -> plataforma do Skyscraper (as que ele conhece, peas.json).
scraper_libretro_platform() {
  case $1 in
    super_nes) echo snes ;;
    nes) echo nes ;;
    mame | hbmame) echo arcade ;;
    fb_alpha) echo fba ;;
    playstation) echo psx ;;
    playstation2) echo ps2 ;;
    playstation_portable) echo psp ;;
    game_boy) echo gb ;;
    game_boy_advance) echo gba ;;
    nintendo_64) echo n64 ;;
    nds) echo nds ;;
    3ds) echo 3ds ;;
    gamecube) echo gc ;;
    virtual_boy) echo virtualboy ;;
    pokemon_mini) echo pokemini ;;
    mega_drive) echo megadrive ;;
    master_system) echo mastersystem ;;
    sega_saturn) echo saturn ;;
    dreamcast) echo dreamcast ;;
    neogeo) echo neogeo ;;
    neo_geo_cd) echo neogeocd ;;
    neo_geo_pocket) echo ngpc ;;
    pc_engine) echo pcengine ;;
    pc_fx) echo pcfx ;;
    wonderswan) echo wonderswancolor ;;
    atari_2600) echo atari2600 ;;
    atari_5200) echo atari5200 ;;
    atari_7800) echo atari7800 ;;
    atari_lynx) echo atarilynx ;;
    atari_jaguar) echo atarijaguar ;;
    atari_st) echo atarist ;;
    commodore_amiga) echo amiga ;;
    commodore_c64) echo c64 ;;
    commodore_c128) echo c128 ;;
    commodore_vic20) echo vic20 ;;
    commodore_plus4) echo plus4 ;;
    colecovision) echo coleco ;;
    intellivision) echo intellivision ;;
    vectrex) echo vectrex ;;
    odyssey2) echo videopac ;;
    channel_f) echo channelf ;;
    msx) echo msx ;;
    cpc) echo amstradcpc ;;
    zx_spectrum) echo zxspectrum ;;
    zx81) echo zx81 ;;
    sharp_x68000) echo x68000 ;;
    sharp_x1) echo x1 ;;
    pc_88) echo pc88 ;;
    pc_98) echo pc98 ;;
    dos) echo pc ;;
    3do) echo 3do ;;
    cdi) echo cdi ;;
    scummvm) echo scummvm ;;
    daphne) echo daphne ;;
    *) return 1 ;;
  esac
}

# scraper_core_info CORE CHAVE: um valor do .info do core.
scraper_core_info() {
  sed -n "s/^$2 *= *\"\(.*\)\"/\1/p" "$RA_INFO_DIR/${1}_libretro.info" 2> /dev/null | head -1
}

# scraper_core_exts CORE: as extensoes dos jogos do core ("." e ";", como no
# Attract-Mode): as do .info e o .zip/.7z, que o RetroArch descompacta antes
# de passar o jogo ao core (o .info do Snes9x so diz smc|sfc|swc|fig|bs|st).
# Um core com block_extract recebe o arquivo fechado: so o que ele lista.
scraper_core_exts() {
  local exts
  exts=$(scraper_core_info "$1" supported_extensions)
  [[ -n $exts ]] || return 0
  exts=".${exts//|/;.}"
  if [[ $(scraper_core_info "$1" block_extract) != true ]]; then
    [[ ";$exts;" == *";.zip;"* ]] || exts+=";.zip"
    [[ ";$exts;" == *";.7z;"* ]] || exts+=";.7z"
  fi
  printf '%s\n' "$exts"
}

# scraper_count PASTA: arquivos de jogo, sem o _info.txt do fliperos-roms,
# os ocultos e o que o proprio scraper gravou (lista e media/).
scraper_count() {
  # -H: a pasta pode ser um link (a custom folder do Setup > Games > Folders).
  find -H "$1" -maxdepth 2 -type f ! -name '.*' ! -name '_info.txt' ! -name 'gamelist.xml' \
    ! -name 'metadata.pegasus.txt' ! -path "$1/media/*" 2> /dev/null | wc -l
}

# scraper_has_files PASTA: ha algo alem do _info.txt? Sem abrir processo:
# das ~330 pastas de core do RetroArch quase todas estao vazias, e o .info
# e o find de cada uma levavam ~2 s por scraper_detect.
scraper_has_files() {
  local f
  for f in "$1"/*; do
    [[ -e $f && ${f##*/} != _info.txt ]] && return 0
  done
  return 1
}

# scraper_detect imprime "chave|pasta|plataforma|quantidade" das pastas com
# jogos que o Skyscraper conhece: as de ~/roms e as dos cores do RetroArch
# (~/roms/retroarch/<core>, pela plataforma do systemid do core).
scraper_detect() {
  local dir name platform count core
  for dir in "$ROMS_DIR"/*/; do
    [[ -d $dir ]] || continue
    dir=${dir%/}
    name=${dir##*/}
    scraper_has_files "$dir" || continue
    platform=$(scraper_platform "$name") || continue
    count=$(scraper_count "$dir")
    ((count > 0)) && printf '%s|%s|%s|%s\n' "$name" "$dir" "$platform" "$count"
  done
  # O OpenBOR: os paks de ~/roms/openbor/Paks (a extensao em qualquer caixa,
  # HFFgp32.PAK). A pasta de cima tem Saves, Logs e o v3 do 3.0, que nao sao
  # jogos. Plataforma openbor do Skyscraper (id 214 no ScreenScraper); o que
  # sai do proprio pak vem do fliperos-openbor-meta (frontends_openbor_meta).
  count=$(scraper_files openbor "$ROMS_DIR/openbor/Paks" | wc -l)
  ((count > 0)) && printf 'openbor|%s|openbor|%s\n' "$ROMS_DIR/openbor/Paks" "$count"
  for dir in "$ROMS_DIR"/retroarch/*/; do
    [[ -d $dir ]] || continue
    dir=${dir%/}
    core=${dir##*/}
    scraper_has_files "$dir" || continue
    platform=$(scraper_libretro_platform "$(scraper_core_info "$core" systemid)") || continue
    count=$(scraper_count "$dir")
    ((count > 0)) && printf 'retroarch/%s|%s|%s|%s\n' "$core" "$dir" "$platform" "$count"
  done
  # Os grupos de Setup > Games > Custom games (lib/customgames.sh), um .sh
  # por entrada: nos frontends, um sistema cada. Plataforma "ports", a dos
  # jogos que sao scripts no ES-DE; o Scraper os deixa de fora.
  for dir in "$ROMS_DIR"/custom/*/; do
    [[ -d $dir ]] || continue
    dir=${dir%/}
    count=$(find -H "$dir" -maxdepth 1 -type f -name '*.sh' 2> /dev/null | wc -l)
    ((count > 0)) && printf 'custom/%s|%s|ports|%s\n' "${dir##*/}" "$dir" "$count"
  done
  # Os consoles de um Batocera filesystem (Setup > Games > Folders > External
  # storage, lib/batocera.sh): um sistema cada, com o core escolhido, lido na
  # pasta do disco (nada em ~/roms).
  declare -F batocera_detect_systems > /dev/null && batocera_detect_systems
  return 0
}

# scraper_target CHAVE imprime para onde vai a lista da pasta: a lista de
# jogos do proprio GroovyMAME (mameui) quando ele e o launcher padrao e a
# pasta e a do MAME; senao o formato do launcher padrao (o EmulationStation
# do FliperOS e o ES-DE); sem frontend (o Setup, um emulador, o desktop), o
# Attract-Mode Plus se estiver instalado.
scraper_target() {
  local launcher
  launcher=$(launcher_current)
  if [[ $launcher == groovymame && $1 == mame ]]; then
    echo mameui
    return
  fi
  case $launcher in
    attractplus) echo attractmode ;;
    emulationstation) echo esde ;;
    pegasus) echo pegasus ;;
    *) launcher_installed attractplus && echo attractmode || echo esde ;;
  esac
}

scraper_format_label() {
  case $1 in
    mameui) echo "GroovyMAME" ;;
    attractmode) echo "Attract-Mode Plus" ;;
    pegasus) echo "Pegasus" ;;
    esde) echo "ES-DE" ;;
    *) echo "EmulationStation" ;;
  esac
}

# scraper_attract_emulator CHAVE imprime "nome|executavel|argumentos|extensoes"
# do emulador do Attract-Mode que abre os jogos daquela pasta.
scraper_attract_emulator() {
  local key=$1 core name corename exts
  case $key in
    mame)
      echo "MAME|$FLIPEROS_BIN/fliperos-x11-run|groovymame [name]|.zip;.7z" ;;
    # A pasta hbmame: o HBMAME com o Switchres, instalado quando chega o
    # primeiro jogo (fliperos-emulators, tipo package). O nome sai "HBMAME".
    hbmame)
      echo "HBMAME|$FLIPEROS_BIN/fliperos-x11-run|hbgroovymame [name]|.zip;.7z" ;;
    dreamcast)
      echo "Flycast|$FLIPEROS_BIN/fliperos-x11-run|flycast \"[romfilename]\"|.gdi;.cdi;.chd;.cue;.zip;.7z" ;;
    naomi)
      echo "Naomi|$FLIPEROS_BIN/fliperos-x11-run|flycast \"[romfilename]\"|.zip;.7z" ;;
    naomi2)
      echo "Naomi 2|$FLIPEROS_BIN/fliperos-x11-run|flycast \"[romfilename]\"|.zip;.7z" ;;
    atomiswave)
      echo "Atomiswave|$FLIPEROS_BIN/fliperos-x11-run|flycast \"[romfilename]\"|.zip;.7z" ;;
    model3)
      echo "Model 3|$FLIPEROS_BIN/fliperos-x11-run|fliperos-model3 \"[romfilename]\"|.zip" ;;
    model2)
      echo "Model 2|$FLIPEROS_BIN/fliperos-x11-run|fliperos-model2 [name]|.zip" ;;
    # A pasta odin: o Odin (Sega Hikaru e Gaelco 3D), instalado quando chega o
    # primeiro jogo (fliperos-emulators, tipo package).
    odin)
      echo "Odin|$FLIPEROS_BIN/fliperos-x11-run|fliperos-odin [name]|.zip;.7z" ;;
    # A pasta chihiro: o xemu do Tovarichtch (Sega Chihiro), instalado quando
    # chega o primeiro jogo (fliperos-emulators, tipo package). O jogo e a
    # imagem de netboot (.bin) ou o disco dele (.7z do TOSEC, .cue, .gdi, .chd),
    # que o fliperos-chihiro-prepare converte na primeira abertura.
    chihiro)
      echo "Sega Chihiro|$FLIPEROS_BIN/fliperos-x11-run|fliperos-chihiro \"[romfilename]\"|.bin;.7z;.cue;.gdi;.chd" ;;
    # A pasta neogeolauncher: o Neo Geo Launcher (o Neo Geo recompilado), instalado
    # quando chega o primeiro jogo (fliperos-emulators, tipo package). Cartuchos
    # (.zip do MAME/FBNeo, .neo) e discos do Neo Geo CD (.chd, .cue).
    neogeolauncher)
      echo "Neo Geo Launcher|$FLIPEROS_BIN/fliperos-x11-run|fliperos-neogeo-launcher \"[romfilename]\"|.zip;.neo;.chd;.cue" ;;
    # A pasta cps2recomp: o CPS-2 Recomp (os jogos de CPS-2 ja recompilados),
    # instalado quando chega o primeiro jogo (fliperos-emulators, tipo package). O
    # comando acha o programa do jogo pelo nome do set.
    cps2recomp)
      echo "CPS-2 Recomp|$FLIPEROS_BIN/fliperos-x11-run|fliperos-cps2recomp \"[romfilename]\"|.zip;.7z;.rar" ;;
    # A pasta copperline: o Copperline (Amiga), instalado quando chega o primeiro jogo
    # (fliperos-emulators, tipo package). Disquetes, pacotes WHDLoad, discos rigidos e
    # CDs do CD32/CDTV; a pasta amigavision (o AmigaVision) nao e de jogos.
    copperline)
      echo "Copperline|$FLIPEROS_BIN/fliperos-x11-run|fliperos-copperline \"[romfilename]\"|.adf;.adz;.dms;.ipf;.lha;.lzh;.zip;.hdf;.cue;.iso;.chd;.amigavision" ;;
    # A pasta amiberry: o Amiberry (Amiga), as pastas so dele; instalado como o Copperline.
    amiberry)
      echo "Amiberry|$FLIPEROS_BIN/fliperos-x11-run|fliperos-amiberry \"[romfilename]\"|.adf;.adz;.dms;.ipf;.lha;.lzh;.zip;.hdf;.cue;.iso;.chd;.amigavision" ;;
    # A pasta fbneo: o FBNeo standalone (o pacote fliperos-fbneo-ggpo, o mesmo das partidas
    # online), instalado quando chega o primeiro jogo (fliperos-emulators, tipo package). Os
    # consoles na subpasta do sistema (nes/smb.zip), como no core do RetroArch.
    fbneo)
      echo "FinalBurn Neo|$FLIPEROS_BIN/fliperos-kms-run|$FLIPEROS_BIN/fliperos-fbneo-ggpo \"[romfilename]\"|.zip;.7z" ;;
    ps2)
      echo "PCSX2|$FLIPEROS_BIN/fliperos-x11-run|pcsx2 \"[romfilename]\"|.iso;.chd;.cso;.bin;.gz" ;;
    # A pasta psp: o PPSSPP, instalado quando chega o primeiro jogo (fliperos-emulators,
    # tipo package). Imagens UMD e os EBOOT.PBP da PSN e do homebrew.
    psp)
      echo "PPSSPP|$FLIPEROS_BIN/fliperos-x11-run|fliperos-ppsspp \"[romfilename]\"|.iso;.cso;.chd;.pbp;.elf" ;;
    # O jogo e o .acgame (o fork abre o jogo por ele); a pasta e a imagem
    # dele ficam ao lado e nao entram na lista.
    namco2x6)
      echo "Namco System 2X6|$FLIPEROS_BIN/fliperos-x11-run|pcsx2x6 \"[romfilename]\"|.acgame" ;;
    ps1)
      # Sem .bin: o jogo e o .cue que aponta para ele (um .bin sozinho
      # apareceria em dobro na lista).
      echo "DuckStation|$FLIPEROS_BIN/fliperos-x11-run|duckstation \"[romfilename]\"|.cue;.chd;.pbp;.m3u;.iso;.img;.ecm;.mds;.exe;.psexe" ;;
    dolphin)
      echo "Dolphin|$FLIPEROS_BIN/fliperos-x11-run|dolphin-emu -e \"[romfilename]\"|.iso;.gcm;.rvz;.wbfs;.ciso;.gcz;.wad" ;;
    # Os paks de ~/roms/openbor/Paks (scraper_detect; ~/roms/openbor e um link
    # para a pasta do core, ~/roms/retroarch/anybor): abrem no core AnyBOR do
    # RetroArch, que o fliperos-core instala (o pacote opcional fliperos-anybor)
    # quando o primeiro pak e aberto. O comando openbor (config/fliperos-openbor,
    # o motor proprio, no menu Games > OpenBOR) segue no sistema.
    openbor)
      echo "OpenBOR|$FLIPEROS_BIN/fliperos-kms-run|retroarch -L $RA_CORES_DIR/anybor_libretro.so \"[romfilename]\"|.pak" ;;
    retroarch/*)
      core=${key#retroarch/}
      name=$(scraper_core_info "$core" systemname)
      corename=$(scraper_core_info "$core" corename)
      exts=$(scraper_core_exts "$core")
      name="${name:-$core} (${corename:-$core})"
      # O nome vira arquivo (.cfg, romlist): sem barra.
      echo "${name//\//-}|$FLIPEROS_BIN/fliperos-kms-run|retroarch -L $RA_CORES_DIR/${core}_libretro.so \"[romfilename]\"|$exts"
      ;;
    custom/*)
      # Custom games (lib/customgames.sh): cada .sh abre o seu programa.
      echo "${key#custom/}|/bin/sh|\"[romfilename]\"|.sh"
      ;;
    # Um console do Batocera filesystem: o que a pessoa escolheu para ele.
    batocera/*)
      declare -F batocera_emulator > /dev/null && batocera_emulator "$key"
      ;;
    *) return 1 ;;
  esac
}

# scraper_attract_prepare CHAVE PASTA PLATAFORMA cria o que falta no
# Attract-Mode para a pasta (o .cfg do emulador, a pasta das romlists e a
# tela) e imprime o nome do emulador. Um .cfg do Setup e refeito (a arte
# passou para ~/media); um mudado pelo Attract-Mode ou a mao fica.
scraper_attract_prepare() {
  local key=$1 dir=$2 platform=$3 name exe args exts cfg t
  local -A art=()
  IFS='|' read -r name exe args exts <<< "$(scraper_attract_emulator "$key")"
  [[ -n $name ]] || return 1
  cfg="$ATTRACT_DIR/emulators/$name.cfg"
  mkdir -p "$ATTRACT_DIR/emulators" "$ATTRACT_DIR/romlists" || return 1
  media_system "$key" || return 1
  # Video junto da captura, como no efc.sh: o Skyscraper acha a pasta do
  # video na linha do snap.
  art=([flyer]="box" [marquee]="marquee" [wheel]="logo" [snap]="snap preview")
  for t in "${!art[@]}"; do
    # shellcheck disable=SC2086 # um tipo por palavra
    art[$t]=$(scraper_attract_paths "$key" ${art[$t]})
  done
  # As outras pastas de arcade (Model 2, Naomi, os cores de MAME e FBNeo...)
  # tambem procuram na do MAME, depois da deles: a arte do mesmo set serve
  # para elas.
  if scraper_arcade "$key" && [[ $key != mame ]]; then
    media_system mame || return 1
    art[flyer]+=";$(scraper_attract_paths mame box)"
    art[marquee]+=";$(scraper_attract_paths mame marquee)"
    art[wheel]+=";$(scraper_attract_paths mame logo)"
    art[snap]+=";$(scraper_attract_paths mame snap preview)"
  fi
  if [[ ! -f $cfg ]] || head -1 "$cfg" | grep -q '^# Criado pelo FliperOS Setup'; then
    {
      printf '# Criado pelo FliperOS Setup (Scraper).\n'
      printf '%-20s %s\n' executable "$exe" args "$args" workdir "\$HOME" rompath "$dir/" romext "$exts" \
        system "$platform"
      for t in flyer marquee wheel snap; do
        printf 'artwork    %-15s %s\n' "$t" "${art[$t]}"
      done
    } > "$cfg"
  fi
  # A descricao de cada jogo: o Skyscraper a grava (e o Attract-Mode a le) em
  # scraper/<emulador>/overview, um link para ~/media/texto.
  media_link_dir "$ATTRACT_DIR/scraper/$name/overview" "$MEDIA_DIR/texto/$key"
  scraper_attract_display "$name"
  chown -R "$FLIPEROS_USER:" "$ATTRACT_DIR" 2> /dev/null
  printf '%s\n' "$name"
}

# scraper_attract_paths CHAVE TIPO... imprime as pastas de ~/media dos
# tipos, separadas por ";" (o formato das linhas artwork). Num console do
# Batocera filesystem, depois de cada uma, a dos atalhos para a arte do Batocera.
scraper_attract_paths() {
  local key=$1 t out=""
  shift
  for t in "$@"; do
    out+="${out:+;}$MEDIA_DIR/$t/$key"
    [[ $key == batocera/* ]] && out+=";$BATOCERA_MEDIA_DIR/$t/$key"
  done
  printf '%s\n' "$out"
}

# scraper_attract_layout imprime o layout das telas novas: o Arcadeflow, que
# o Setup > Frontend baixa (config/fliperos-arcadeflow), ou, sem ele, o Basic
# do FliperOS (config/attractplus-layouts, desenhado na resolucao da tela).
scraper_attract_layout() {
  if [[ -f $ATTRACT_DIR/layouts/Arcadeflow/layout.nut ]]; then
    echo Arcadeflow
  else
    echo Basic
  fi
}

# scraper_attract_display ROMLIST: uma tela da romlist, com o layout padrao
# (scraper_attract_layout), se ainda nao tiver. O Attract-Mode Plus 3.x le as
# telas de config/displays.cfg quando ha config/attract.cfg e ignora as do
# attract.cfg de fora (este so vale antes da primeira execucao, que o migra).
# A tela vai no formato em que o Attract-Mode Plus 3.x grava ("display NOME"
# e as opcoes com 4 espacos e o valor na coluna 24): o Arcadeflow le o
# displays.cfg contando as colunas (parseconfig) e, de uma tela gravada com
# tab, tirava "adeflow" do layout e cortava o nome da romlist; ao regravar o
# arquivo (as colecoes dele), a tela ficava sem layout e sem jogos.
scraper_attract_display() {
  local acfg="$ATTRACT_DIR/attract.cfg"
  if [[ -f $ATTRACT_DIR/config/attract.cfg ]]; then
    acfg="$ATTRACT_DIR/config/displays.cfg"
  fi
  scraper_attract_display_format "$acfg"
  if ! awk -v n="$1" '$1 == "romlist" { sub(/^[ \t]*romlist[ \t]+/, ""); if ($0 == n) f = 1 } END { exit !f }' \
    "$acfg" 2> /dev/null; then
    {
      printf 'display %s\n' "$1"
      printf '    %-24s%s\n' layout "$(scraper_attract_layout)" romlist "$1" in_cycle yes in_menu yes
      scraper_attract_filters
      printf '\n'
    } >> "$acfg"
  fi
  scraper_attract_default_filters "$acfg"
}

# scraper_attract_display_remove ARQUIVO NOME tira a tela NOME (com os
# filtros dela) do arquivo das telas. Reescreve no lugar, com o mesmo dono, e
# so se a tela estiver la.
scraper_attract_display_remove() {
  local acfg=$1 new
  [[ -f $acfg ]] || return 0
  new=$(awk -v n="$2" '
    /^display[ \t]/ { d = $0; sub(/^display[ \t]+/, "", d); skip = (d == n) }
    /^[^ \t#]/ && !/^display[ \t]/ { skip = 0 }
    !skip { print }' "$acfg"; printf x) || return 1
  [[ $new == "$(cat "$acfg"; printf x)" ]] && return 0
  printf '%s' "${new%x}" > "$acfg"
}

# scraper_attract_romlist_displays ARQUIVO ROMLIST imprime o nome das telas
# que mostram a romlist.
scraper_attract_romlist_displays() {
  awk -v n="$2" '
    /^display[ \t]/ { d = $0; sub(/^display[ \t]+/, "", d) }
    /^[^ \t#]/ && !/^display[ \t]/ { d = "" }
    $1 == "romlist" && d != "" { r = $0; sub(/^[ \t]*romlist[ \t]+/, "", r); if (r == n) print d }' "$1"
}

# scraper_attract_display_format ARQUIVO passa as telas gravadas com tab (as
# do Setup de antes) para o formato do Attract-Mode Plus. Reescreve o arquivo
# no lugar, com o mesmo dono, e so se houver o que mudar.
scraper_attract_display_format() {
  local acfg=$1 new
  [[ -f $acfg ]] || return 0
  grep -qE $'^(display\t|\t(layout|romlist|in_cycle|in_menu)[ \t])' "$acfg" || return 0
  new=$(awk '
    /^display\t/ { sub(/^display\t+/, "display "); print; next }
    /^\t(layout|romlist|in_cycle|in_menu)[ \t]/ {
      key = $1
      sub(/^\t[a-z_]+[ \t]+/, "")
      printf "    %-24s%s\n", key, $0
      next
    }
    { print }' "$acfg"; printf x) || return 1
  printf '%s' "${new%x}" > "$acfg"
}

# scraper_attract_filters imprime os filtros de toda tela: todos os jogos,
# os mais jogados, e por genero (Category, do catver.ini), fabricante e ano.
scraper_attract_filters() {
  local c=$'\xc2\xa9' name rule
  printf '\tfilter               "All Games"\n\t\tsort_by              Title\n'
  printf '\tfilter               "Most Played"\n\t\tsort_by              PlayedTime\n\t\treverse_order        true\n\t\tlist_limit           25\n'
  while IFS='|' read -r name rule; do
    printf '\tfilter               "%s"\n\t\tsort_by              Title\n\t\trule                 %s\n' "$name" "$rule"
  done << EOF
Breakout Games|Category contains Breakout
Driving Games|Category equals Driving.+
Fighting Games|Category equals Fight.+
Maze Games|Category equals Maze.+
Platform Games|Category equals Platform.+
Puzzle Games|Category equals Puzzle.+
Shooting Games|Category equals Shooter.+
Sports Games|Category equals Sport.+
$c Alpha Denshi|Manufacturer equals (Alpha.Densh.*)|(.*/.Alpha.Densh.*)
$c Bally/Midway|Manufacturer equals (Ball.*)|(Midwa.*)|(.*/.Ball.*)|(.*/.Midwa.*)
$c Capcom|Manufacturer equals (Capco.*)|(.*/.Capco.*)
$c Cave|Manufacturer equals (Cav.*)|(.*/.Cav.*)
$c Data East|Manufacturer equals (Data.Eas.*)|(.*/.Data.Eas.*)
$c Irem|Manufacturer equals (Ire.*)|(.*/.Ire.*)
$c Jaleco|Manufacturer equals (Jalec.*)|(.*/.Jalec.*)
$c Kaneko|Manufacturer equals (Kanek.*)|(.*/.Kanek.*)
$c Konami|Manufacturer equals (Konam.*)|(.*/.Konam.*)
$c Namco|Manufacturer equals (Namc.*)|(.*/.Namc.*)
$c Nintendo|Manufacturer equals (Nintend.*)|(.*/.Nintend.*)
$c Psikyo|Manufacturer equals (Psiky.*)|(.*/.Psiky.*)
$c Raizing / Eighting|Manufacturer equals (Raizin.*)|(Eightin.*)|(.*/.Raizin.*)|(.*/.Eightin.*)
$c Seibu Kaihatsu|Manufacturer equals (Seibu.Kaihats.*)|(.*/.Seibu.Kaihats.*)
$c Sega|Manufacturer equals (Seg.*)|(.*/.Seg.*)
$c SNK|Manufacturer equals (SN.*)|(.*/.SN.*)
$c Taito|Manufacturer equals (Tait.*)|(.*/.Tait.*)
$c Technos|Manufacturer equals (Techno.*)|(.*/.Techno.*)
$c Tecmo|Manufacturer equals (Tecm.*)|(.*/.Tecm.*)
$c Toaplan|Manufacturer equals (Toapla.*)|(.*/.Toapla.*)
$c Universal|Manufacturer equals (Universa.*)|(.*/.Universa.*)
$c Video System Co.|Manufacturer equals (Visc.*)|(Video.System.Co.*)|(.*/.Visc.*)|(.*/.Video.System.C.*)
$c Zaccaria|Manufacturer equals (Zaccari.*)|(.*/.Zaccari.*)
Released 1970 - 1979|Year equals 197.
Released 1980|Year equals 1980
Released 1981|Year equals 1981
Released 1982|Year equals 1982
Released 1983|Year equals 1983
Released 1984 - 1985|Year equals 1984|1985
Released 1986 - 1987|Year equals 1986|1987
Released 1988 - 1989|Year equals 1988|1989
Released 1990 - 1994|Year equals 1990|1991|1992|1993|1994
Released 1995 - 1999|Year equals 1995|1996|1997|1998|1999
Released 2000 - 2020|Year equals 20..
EOF
}

# scraper_attract_default_filters ARQUIVO poe os filtros nas telas sem
# nenhum (as de antes e as que o Attract-Mode criou); as que ja tem filtro
# ficam como estao. Reescreve o arquivo no lugar, com o mesmo dono.
scraper_attract_default_filters() {
  local acfg=$1 new old
  [[ -f $acfg ]] || return 0
  old=$(cat "$acfg"; printf x)
  new=$(FILTERS=$(scraper_attract_filters) awk '
    function flush(   i, last) {
      if (!n) return
      last = n
      while (last > 0 && block[last] ~ /^[ \t\r]*$/) last--
      for (i = 1; i <= last; i++) print block[i]
      if (!filtered) print ENVIRON["FILTERS"]
      for (i = last + 1; i <= n; i++) print block[i]
      n = 0
      filtered = 0
    }
    /^display[ \t]/ { flush(); inblock = 1 }
    inblock && /^[^ \t]/ && !/^display[ \t]/ { flush(); inblock = 0 }
    inblock { block[++n] = $0; if ($1 == "filter") filtered = 1; next }
    { print }
    END { flush() }' "$acfg"; printf x) || return 1
  [[ $new == "$old" ]] && return 0
  new=${new%x}
  printf '%s' "$new" > "$acfg"
}

# scraper_arcade CHAVE: a pasta e de jogos de arcade (sets do MAME)? As do
# MAME, do Flycast (Naomi, Naomi 2, Atomiswave), do Model 2 e do Model 3, e
# as dos cores de arcade do RetroArch (MAME 20xx, HBMAME, FBNeo, FB Alpha).
scraper_arcade() {
  local key=$1
  # Um console do Batocera filesystem (lib/batocera.sh) e o que o abre: o mame
  # no GroovyMAME e o neogeo no FBNeo sao sets do MAME como os de ~/roms.
  if [[ $key == batocera/* ]]; then
    declare -F batocera_resolve > /dev/null && key=$(batocera_resolve "$key") && [[ $key != batocera/* ]] || return 1
  fi
  case $key in
    mame | hbmame | naomi | naomi2 | atomiswave | model2 | model3 | odin | neogeolauncher | cps2recomp | fbneo) return 0 ;;
    retroarch/*) [[ $(scraper_core_info "${key#retroarch/}" systemid) =~ ^(mame|hbmame|fb_alpha)$ ]] ;;
    *) return 1 ;;
  esac
}

# scraper_arcade_board CHAVE: a pasta e de uma placa de arcade, para a lista
# "Arcade" do frontend e do painel (o "|1" do --systems). As de sets do MAME
# (scraper_arcade) e as placas cujos jogos nao sao sets do MAME: o Namco
# System 246/256 (.acgame) e a Sega Chihiro (discos do TOSEC). Estas ficam
# fora do scraper_arcade: a ROM List e a arte do MAME as tratariam como sets.
scraper_arcade_board() {
  scraper_arcade "$1" && return 0
  case $1 in
    namco2x6 | chihiro) return 0 ;;
    *) return 1 ;;
  esac
}

# ── Fontes e contas ───────────────────────────────────────────────
# De onde o Scraper busca (Setup > Games > Scraper > Scraper provider): os
# modulos do Skyscraper e o progetto-SNAPS. A escolha fica no fliperos.conf
# (scraper_source). Os que pedem conta guardam o que vai no -u do Skyscraper
# em SCRAPER_ACCOUNTS ("fonte=credenciais", so o root le), como o ES-DE e o
# Arcadeflow guardam o login do ScreenScraper nas opcoes deles.
SCRAPER_ACCOUNTS=${SCRAPER_ACCOUNTS:-$FLIPEROS_ETC/scraper-accounts}
# A conta do ScreenScraper tambem para o scrape automatico do frontend
# (gui/feharvest.py), que roda como o usuario e nao le o SCRAPER_ACCOUNTS:
# sem ela, o modo anonimo (a cota dele acaba cedo, e os jogos ficavam sem dados).
SCRAPER_USER_ACCOUNT=${SCRAPER_USER_ACCOUNT:-/home/fliperos/.config/fliperos/screenscraper-account}

# scraper_sources imprime "fonte|nome|conta|o que tem" de cada uma. conta:
# login (usuario e senha, opcional), key (uma chave de API, obrigatoria),
# idsecret (client ID e secret, obrigatorios) ou none.
scraper_sources() {
  printf '%s\n' \
    "screenscraper|ScreenScraper|login|every system; a free account raises the limits" \
    "thegamesdb|TheGamesDB|none|consoles and computers; no account" \
    "arcadedb|ArcadeDB|none|arcade games only; no account" \
    "progettosnaps|progetto-SNAPS|none|arcade screenshots only; no account" \
    "mobygames|MobyGames|key|every system; needs your API key" \
    "igdb|IGDB|idsecret|consoles and computers; needs a Twitch client ID" \
    "openretro|OpenRetro|none|Amiga and old computers; no account"
}

# scraper_source_field FONTE N imprime o campo N da fonte (2 = nome, 3 =
# conta). Status 1 = fonte desconhecida.
scraper_source_field() {
  scraper_sources | awk -F'|' -v s="$1" -v n="$2" '$1 == s { print $n; f = 1 } END { exit !f }'
}

# scraper_source_saved imprime a fonte escolhida (ou o ScreenScraper).
scraper_source_saved() {
  local source
  source=$(conf_get scraper_source 2> /dev/null)
  scraper_source_field "$source" 1 2> /dev/null || echo screenscraper
}

# scraper_account FONTE imprime as credenciais guardadas (status 1 sem elas).
scraper_account() {
  local line
  [[ -f $SCRAPER_ACCOUNTS ]] || return 1
  line=$(grep -m1 "^$1=" "$SCRAPER_ACCOUNTS") || return 1
  [[ -n ${line#*=} ]] || return 1
  printf '%s\n' "${line#*=}"
}

# scraper_account_set FONTE [CREDENCIAIS] guarda as credenciais da fonte
# (sem elas, tira). O arquivo e so do root e o valor nao vai para o log.
scraper_account_set() {
  local tmp
  mkdir -p "$(dirname "$SCRAPER_ACCOUNTS")"
  tmp=$(umask 077 && mktemp "$SCRAPER_ACCOUNTS.XXXXXX") || return 1
  [[ -f $SCRAPER_ACCOUNTS ]] && grep -v "^$1=" "$SCRAPER_ACCOUNTS" > "$tmp"
  [[ -n ${2:-} ]] && printf '%s=%s\n' "$1" "$2" >> "$tmp"
  chmod 600 "$tmp"
  mv -f "$tmp" "$SCRAPER_ACCOUNTS"
  log_info "Scraper: conta de $1 $([[ -n ${2:-} ]] && echo guardada || echo removida)"
  [[ $1 == screenscraper ]] && scraper_account_sync
  return 0
}

# scraper_account_sync: a copia da conta do ScreenScraper do usuario
# (SCRAPER_USER_ACCOUNT, so ele le), igual a do SCRAPER_ACCOUNTS; sem a conta,
# nenhuma. O update a faz nos gabinetes que ja tinham a conta.
scraper_account_sync() {
  local creds dir tmp
  creds=$(scraper_account screenscraper) || creds=""
  if [[ $creds != *:* ]]; then
    rm -f "$SCRAPER_USER_ACCOUNT"
    return 0
  fi
  dir=$(dirname "$SCRAPER_USER_ACCOUNT")
  mkdir -p "$dir" && chown "$FLIPEROS_USER:" "$dir" 2> /dev/null
  tmp=$(umask 077 && mktemp "$SCRAPER_USER_ACCOUNT.XXXXXX") || return 1
  printf '%s\n' "$creds" > "$tmp"
  chown "$FLIPEROS_USER:" "$tmp" 2> /dev/null
  chmod 600 "$tmp"
  mv -f "$tmp" "$SCRAPER_USER_ACCOUNT"
}

# scraper_account_label FONTE: uma linha para a tela, sem a senha.
scraper_account_label() {
  local kind creds
  kind=$(scraper_source_field "$1" 3)
  creds=$(scraper_account "$1") || creds=""
  case $kind in
    none) echo "no account needed" ;;
    login) [[ -n $creds ]] && echo "account ${creds%%:*}" || echo "no account" ;;
    *) [[ -n $creds ]] && echo "key saved" || echo "key missing" ;;
  esac
}

# scraper_account_missing FONTE: a fonte so funciona com conta e nao tem?
scraper_account_missing() {
  [[ $(scraper_source_field "$1" 3) =~ ^(key|idsecret)$ ]] && ! scraper_account "$1" > /dev/null
}

# ── Retomada ──────────────────────────────────────────────────────
# O Skyscraper so grava o cache no fim de cada execucao: um desligamento no
# meio perdia tudo. Os jogos vao em lotes (SCRAPER_CHUNK por execucao, com
# --includefrom), e o trabalho fica anotado em SCRAPER_JOB_DIR:
#   options        "fonte|midia|clones" (midia e a lista de tipos, ou 0/1 =
#                  videos num trabalho antigo). A conta nao vai junto: a
#                  retomada usa a guardada agora (scraper_account). Um
#                  trabalho comecado sem conta retomava anonimo depois de a
#                  pessoa guardar a dela, e a cota anonima do ScreenScraper
#                  acabava em todas as pastas.
#   pending        as pastas que faltam, uma linha do scraper_detect cada
#   done.<pasta>   os arquivos da pasta atual que ja estao no cache
# O Setup > Games > Scraper oferece retomar enquanto houver pasta pendente.
SCRAPER_JOB_DIR=${SCRAPER_JOB_DIR:-/var/lib/fliperos/scraper}
SCRAPER_CHUNK=${SCRAPER_CHUNK:-20}
# Onde ficam os clones (arquivos de referencia) da pasta do MAME. Fora do
# ~/.skyscraper: com a pasta ja existindo, o Skyscraper nao copia os
# arquivos dele na primeira vez (peas.json) e para.
SCRAPER_STAGE=${SCRAPER_STAGE:-/home/fliperos/.cache/fliperos-scraper}
GROOVYMAME=${GROOVYMAME:-groovymame}

# A conta vai ao Skyscraper num config.ini temporario (-c), so do usuario,
# e nao no -u: a linha de comando aparece no ps para todo mundo, senha
# junto. O temporario e o config.ini da pessoa com a secao do site no fim
# (userCreds; a secao do modulo vale mais que o resto do arquivo).
SKYSCRAPER_CONFIG=${SKYSCRAPER_CONFIG:-/home/fliperos/.skyscraper/config.ini}

# scraper_creds_config FONTE CREDENCIAIS imprime o config.ini temporario
# (quem chama apaga). Status 1 se nao deu para criar.
scraper_creds_config() {
  local source=$1 creds=$2 file value
  file=$(umask 077 && mktemp /tmp/fliperos-skyscraper.XXXXXX) || return 1
  value=${creds//\\/\\\\}
  value=${value//\"/\\\"}
  {
    [[ -f $SKYSCRAPER_CONFIG ]] && cat "$SKYSCRAPER_CONFIG"
    printf '\n[%s]\nuserCreds="%s"\n' "$source" "$value"
  } > "$file"
  chown "$FLIPEROS_USER:" "$file" 2> /dev/null
  printf '%s\n' "$file"
}

# scraper_job_start FONTE MIDIA CLONES ALVO... anota um trabalho.
scraper_job_start() {
  local source=$1 videos=$2 clones=$3
  shift 3
  rm -rf "$SCRAPER_JOB_DIR"
  mkdir -p "$SCRAPER_JOB_DIR" && chmod 700 "$SCRAPER_JOB_DIR" || return 1
  (
    umask 077
    printf '%s|%s|%s\n' "$source" "$videos" "$clones" > "$SCRAPER_JOB_DIR/options"
  )
  printf '%s\n' "$@" > "$SCRAPER_JOB_DIR/pending"
}

scraper_job_pending() {
  [[ -s $SCRAPER_JOB_DIR/pending && -f $SCRAPER_JOB_DIR/options ]] && cat "$SCRAPER_JOB_DIR/pending"
}

scraper_job_options() {
  cat "$SCRAPER_JOB_DIR/options" 2> /dev/null
}

# scraper_job_done CHAVE tira a pasta do trabalho; sem nada pendente, o
# trabalho acaba.
scraper_job_done() {
  local key=$1
  [[ -f $SCRAPER_JOB_DIR/pending ]] || return 0
  awk -F'|' -v k="$key" '$1 != k' "$SCRAPER_JOB_DIR/pending" > "$SCRAPER_JOB_DIR/pending.new"
  mv -f "$SCRAPER_JOB_DIR/pending.new" "$SCRAPER_JOB_DIR/pending"
  rm -f "$SCRAPER_JOB_DIR/done.${key//\//-}"
  [[ -s $SCRAPER_JOB_DIR/pending ]] || scraper_job_clear
}

scraper_job_clear() {
  rm -rf "$SCRAPER_JOB_DIR"
}

# ── Clones ───────────────────────────────────────────────────────
# Num romset merged os clones (mvscu, mvscj...) estao dentro do zip do pai e
# nao tem arquivo: o Skyscraper nao os veria. Para a lista do GroovyMAME e a
# do Attract-Mode (que acham o jogo pelo nome), a pasta raspada passa a ser
# uma copia de referencias: os arquivos de verdade (links) e um arquivo
# pequeno com o nome de cada clone dos jogos que existem.

# scraper_clones_input PASTA imprime a pasta com os jogos e os clones.
scraper_clones_input() {
  local dir=$1 stage="$SCRAPER_STAGE/mame" f clone parent
  rm -rf "$stage"
  mkdir -p "$stage" || return 1
  for f in "$dir"/*.zip "$dir"/*.7z; do
    [[ -e $f ]] && ln -s "$f" "$stage/${f##*/}"
  done
  while read -r clone parent; do
    [[ -e $stage/$parent.zip || -e $stage/$parent.7z ]] || continue
    [[ -e $stage/$clone.zip || -e $stage/$clone.7z ]] && continue
    # Conteudo diferente por clone: o cache do Skyscraper usa o hash.
    printf 'FliperOS: %s, clone de %s\n' "$clone" "$parent" > "$stage/$clone.zip"
  done < <(runuser -u "$FLIPEROS_USER" -- "$GROOVYMAME" -listclones 2> /dev/null | awk 'NR > 1 && NF == 2 { print $1, $2 }')
  chown -R "$FLIPEROS_USER:" "$SCRAPER_STAGE" 2> /dev/null
  printf '%s\n' "$stage"
}

# ── Tipos de midia ────────────────────────────────────────────────
# O que o Scraper busca, pelos nomes das pastas de ~/media. A pessoa marca na
# tela (Setup > Games > Scraper) e a escolha fica no fliperos.conf (scraper_media);
# sem escolha, tudo menos os videos, que ocupam muito mais.
SCRAPER_MEDIA_DEFAULT="snap,logo,box,marquee,texto"

# scraper_media_options imprime "tipo|rotulo" de cada tipo, para a tela.
scraper_media_options() {
  printf '%s\n' "snap|Screenshots (snap)" "logo|Logos (logo)" "box|Box art and flyers (box)" \
    "marquee|Marquees (marquee)" "texto|Descriptions (texto)" "preview|Videos (preview: much more disk space)"
}

# scraper_media_saved imprime a escolha guardada (ou o padrao).
scraper_media_saved() {
  conf_get scraper_media 2> /dev/null || printf '%s\n' "$SCRAPER_MEDIA_DEFAULT"
}

# scraper_media_list VALOR imprime a lista de tipos: a propria lista, ou a
# de um trabalho anotado antes desta escolha, que so dizia videos sim (1) ou
# nao (0).
scraper_media_list() {
  case $1 in
    1) printf '%s\n' "$SCRAPER_MEDIA_DEFAULT,preview" ;;
    0 | "") printf '%s\n' "$SCRAPER_MEDIA_DEFAULT" ;;
    *) printf '%s\n' "$1" ;;
  esac
}

# scraper_media_has LISTA TIPO
scraper_media_has() {
  [[ ",$1," == *",$2,"* ]]
}

# Os tipos ja buscados para cada pasta ("chave=lista"). O Skyscraper nao
# volta a um jogo que ja esta no cache: um tipo de arte marcado agora e que
# a pasta ainda nao tinha so chega aos jogos ja raspados com o --refresh.
SCRAPER_MEDIA_STATE=${SCRAPER_MEDIA_STATE:-/var/lib/fliperos/scraper-media}

# scraper_media_fetched CHAVE imprime os tipos ja buscados para a pasta. Sem
# registro, o padrao: o que o Scraper buscava antes de haver escolha (numa
# pasta nunca raspada o --refresh nao custa nada).
scraper_media_fetched() {
  conf_get "$1" "$SCRAPER_MEDIA_STATE" 2> /dev/null || printf '%s\n' "$SCRAPER_MEDIA_DEFAULT"
}

# scraper_media_adds ANTES AGORA: a escolha de agora tem algum tipo de arte
# que a de antes nao tinha?
scraper_media_adds() {
  local t
  for t in snap logo box marquee preview; do
    scraper_media_has "$2" "$t" && ! scraper_media_has "$1" "$t" && return 0
  done
  return 1
}

# scraper_media_record CHAVE LISTA junta a lista aos tipos ja buscados da
# pasta.
scraper_media_record() {
  local have t
  have=$(scraper_media_fetched "$1")
  for t in snap logo box marquee preview texto; do
    scraper_media_has "$2" "$t" && ! scraper_media_has "$have" "$t" && have+=",$t"
  done
  conf_set "$1" "$have" "$SCRAPER_MEDIA_STATE"
}

# scraper_media_flags LISTA imprime as flags do Skyscraper: so baixa os tipos
# marcados.
scraper_media_flags() {
  local flags=unattend
  scraper_media_has "$1" preview && flags+=,videos
  scraper_media_has "$1" snap || flags+=,noscreenshots
  scraper_media_has "$1" box || flags+=,nocovers
  scraper_media_has "$1" logo || flags+=,nowheels
  scraper_media_has "$1" marquee || flags+=,nomarquees
  printf '%s\n' "$flags"
}

# scraper_artwork [LISTA] imprime o artwork.xml do Setup: cada imagem dos
# tipos marcados como veio (captura, capa, logo, marquee), cada uma na sua
# pasta. O padrao do Skyscraper monta a captura com a capa e o logo por cima
# e nao exporta os dois; a lista do GroovyMAME e as telas do Attract-Mode
# montam sozinhas.
scraper_artwork() {
  local media=${1:-$SCRAPER_MEDIA_DEFAULT} file="$SCRAPER_STAGE/artwork.xml" pair
  mkdir -p "$SCRAPER_STAGE" || return 1
  {
    printf '<?xml version="1.0" encoding="UTF-8"?>\n<artwork>\n'
    for pair in snap:screenshot box:cover logo:wheel marquee:marquee; do
      scraper_media_has "$media" "${pair%%:*}" && printf '  <output type="%s"/>\n' "${pair#*:}"
    done
    printf '</artwork>\n'
  } > "$file"
  chown -R "$FLIPEROS_USER:" "$SCRAPER_STAGE" 2> /dev/null
  chmod 644 "$file"
  printf '%s\n' "$file"
}

# scraper_files CHAVE PASTA lista os jogos da pasta (as extensoes do
# emulador da pasta), um por linha. A pasta pode ser um link (para um
# disco, a pasta de outro romset): o -H a segue.
scraper_files() {
  local key=$1 dir=$2 exts e args=()
  IFS='|' read -r _ _ _ exts <<< "$(scraper_attract_emulator "$key")"
  for e in ${exts//;/ }; do
    args+=(-o -iname "*$e")
  done
  ((${#args[@]})) || return 0
  find -H "$dir" -maxdepth 1 \( -type f -o -type l \) \( "${args[@]:1}" \) 2> /dev/null | sort
}

# scraper_run CHAVE PASTA PLATAFORMA FONTE MIDIA [USUARIO:SENHA] [CLONES]
# junta (em lotes, retomando o que ja foi) e gera a lista de uma pasta,
# falando com a tela por eventos. MIDIA: os tipos a buscar
# (scraper_media_list). Um tipo de arte que a pasta ainda nao tinha faz
# buscar de novo os jogos que ja estao no cache.
scraper_run() {
  local key=$1 dir=$2 platform=$3 source=$4 media creds=${6:-} clones=${7:-0} refresh=0
  local flags format name exe cmd args gen input done_file chunk config farm list="" files=() todo=() i n from to
  local exts f p gather=() parts=()
  if [[ $source == progettosnaps ]]; then
    scraper_snaps_run "$key" "$dir" "$platform" "$clones"
    return
  fi
  have "$SKYSCRAPER" || { ev_fail "Skyscraper is not installed"; return 1; }
  media=$(scraper_media_list "$5")
  flags=$(scraper_media_flags "$media")
  scraper_media_adds "$(scraper_media_fetched "$key")" "$media" && refresh=1
  format=$(scraper_target "$key")
  # O ES-DE quer o caminho do jogo relativo a pasta do sistema ("./x.zip").
  [[ $format == esde ]] && flags+=,relative
  input=$dir
  if [[ $key == mame && $clones == 1 && $format =~ ^(mameui|attractmode)$ ]]; then
    ev_msg "Looking for the clones of the games found"
    input=$(scraper_clones_input "$dir") || { ev_fail "Could not list the MAME clones"; return 1; }
  fi
  # A arte da pasta que ficou de antes do ~/media vai para la primeiro.
  # shellcheck disable=SC2086 # um par por palavra
  media_move "$dir/media" "$key" $SCRAPER_MEDIA_LINKS
  farm=$(scraper_media "$key") || { ev_fail "Could not create the folders in $MEDIA_DIR"; return 1; }
  args=(-p "$platform" -i "$input" --flags "$flags")
  # Todas as extensoes que o emulador abre: as que o Skyscraper nao tem para a
  # plataforma (o .neo do Neo Geo Launcher) ficavam fora da lista.
  IFS='|' read -r _ _ _ exts <<< "$(scraper_attract_emulator "$key")"
  [[ -n $exts ]] && args+=(--addext "${exts//;/ }")
  case $format in
    attractmode)
      name=$(scraper_attract_prepare "$key" "$dir" "$platform") ||
        { ev_fail "Attract-Mode has no emulator for $key"; return 1; }
      gen=(-f attractmode -e "$name")
      ;;
    # A lista do GroovyMAME e a do proprio MAME: do gamelist.xml so saem os
    # textos.
    mameui)
      gen=(-f emulationstation -g "$farm" -o "$farm")
      list="$farm/gamelist.xml"
      ;;
    esde)
      gen=(-f esde -g "$ESDE_DIR/gamelists/${key//\//-}" -o "$farm")
      list="$ESDE_DIR/gamelists/${key//\//-}/gamelist.xml"
      ;;
    pegasus)
      # O metadata.pegasus.txt que o Skyscraper grava leva o comando da
      # pasta (lib/frontends.sh), senao o Pegasus lista e nao abre.
      IFS='|' read -r _ exe cmd _ <<< "$(scraper_attract_emulator "$key")"
      gen=(-f pegasus -g "$dir" -o "$farm" -e "$(frontends_pegasus_launch "$exe $cmd")")
      list="$dir/metadata.pegasus.txt"
      ;;
    *) gen=(-f "$format" -g "$dir" -o "$farm") ;;
  esac
  # O que ainda nao esta no cache, em lotes; cada lote gravado fica anotado.
  mkdir -p "$SCRAPER_JOB_DIR"
  done_file="$SCRAPER_JOB_DIR/done.${key//\//-}"
  touch "$done_file"
  mapfile -t files < <(scraper_files "$key" "$input")
  mapfile -t todo < <(printf '%s\n' "${files[@]}" | grep -vxF -f "$done_file" | grep -v '^$')
  if ((${#files[@]} > ${#todo[@]})); then
    ev_msg "Resuming: $((${#files[@]} - ${#todo[@]})) of ${#files[@]} games already fetched"
  fi
  ev_step 5 "Fetching $platform data from $source"
  # O lote fica fora da pasta do trabalho (so do root): o Skyscraper roda
  # como o usuario.
  chunk=$(mktemp /tmp/fliperos-scraper.XXXXXX) || { ev_fail "No space for the scraper"; return 1; }
  chmod 644 "$chunk"
  config=""
  if [[ -n $creds ]]; then
    config=$(scraper_creds_config "$source" "$creds") || { rm -f "$chunk"; ev_fail "No space for the scraper"; return 1; }
  fi
  n=${#todo[@]}
  for ((i = 0; i < n; i += SCRAPER_CHUNK)); do
    from=$((5 + 75 * i / n))
    to=$((5 + 75 * (i + SCRAPER_CHUNK < n ? i + SCRAPER_CHUNK : n) / n))
    # Um lote por plataforma de busca (scraper_file_platform). O de outra
    # plataforma grava no cache da pasta (-d), onde a lista o procura.
    mapfile -t parts < <(for f in "${todo[@]:i:SCRAPER_CHUNK}"; do
      scraper_file_platform "$platform" "$f"
    done | sort -u)
    for p in "${parts[@]}"; do
      for f in "${todo[@]:i:SCRAPER_CHUNK}"; do
        [[ $(scraper_file_platform "$platform" "$f") == "$p" ]] && printf '%s\n' "$f"
      done > "$chunk"
      gather=("$SKYSCRAPER" "${args[@]}" -s "$source" --includefrom "$chunk")
      [[ $p != "$platform" ]] && gather+=(-p "$p" -d "$SKYSCRAPER_CACHE/$platform")
      [[ -n $config ]] && gather+=(-c "$config")
      ((refresh)) && gather+=(--refresh)
      SCRAPER_STOP=""
      if ! scraper_stream "$from" "$to" runuser -u "$FLIPEROS_USER" -- "${gather[@]}"; then
        rm -f "$chunk" ${config:+"$config"}
        ev_fail "${SCRAPER_STOP:-Skyscraper could not fetch the $p data}"
        return 1
      fi
    done
    printf '%s\n' "${todo[@]:i:SCRAPER_CHUNK}" >> "$done_file"
  done
  rm -f "$chunk" ${config:+"$config"}
  ev_step 85 "Building the $(scraper_format_label "$format") game list"
  gen+=(-a "$(scraper_artwork "$media")")
  if [[ $format == esde ]]; then
    mkdir -p "$ESDE_DIR/gamelists/${key//\//-}"
    chown -R "$FLIPEROS_USER:" "$ESDE_DIR" 2> /dev/null
  fi
  if ! ev_run runuser -u "$FLIPEROS_USER" -- "$SKYSCRAPER" "${args[@]}" "${gen[@]}"; then
    return 1
  fi
  # As descricoes em ~/media/texto, se marcadas (no Attract-Mode quem as
  # grava e o proprio Skyscraper, junto da lista).
  [[ -n $list ]] && scraper_media_has "$media" texto && scraper_texts "$list" "$key"
  scraper_media_record "$key" "$media"
  # O OpenBOR: o titulo, o ano, o fabricante e a descricao do cache do
  # Skyscraper vao para a lista do FliperOS, por cima do que saiu dos paks.
  [[ $key == openbor ]] && frontends_openbor_meta
  # O titulo, o ano, a descricao e a arte para o frontend do FliperOS, que
  # nao le a lista acima (lib/frontends.sh).
  frontends_names "$key"
  # O sistema no ES-DE, com a arte de ~/media (lib/frontends.sh).
  [[ $format == esde ]] && frontends_esde
  ev_step 100 "$platform: done"
}

# ── progetto-SNAPS ────────────────────────────────────────────────
# As capturas dos jogos de arcade, dos pacotes do progetto-SNAPS
# (config/fliperos-snaps, que baixa como o site pede e guarda os pacotes em
# SNAPS_CACHE). So ha sets do MAME e so capturas: logos, capas e textos vem
# das outras fontes.
SNAPS=${SNAPS:-/opt/fliperos/bin/fliperos-snaps}
SNAPS_CACHE=${SNAPS_CACHE:-/var/cache/fliperos/snaps}

# scraper_snaps_run CHAVE PASTA PLATAFORMA [CLONES] grava as capturas em
# ~/media/snap/CHAVE (a que ja existe fica) e poe a pasta no frontend,
# que acha a imagem pelo nome do jogo.
scraper_snaps_run() {
  local key=$1 dir=$2 platform=$3 clones=${4:-0} input=$2 names result dest format
  scraper_arcade "$key" || { ev_fail "progetto-SNAPS only has arcade (MAME) games"; return 1; }
  if [[ $key == mame && $clones == 1 ]]; then
    ev_msg "Looking for the clones of the games found"
    input=$(scraper_clones_input "$dir") || { ev_fail "Could not list the MAME clones"; return 1; }
  fi
  media_system "$key" || { ev_fail "Could not create the folders in $MEDIA_DIR"; return 1; }
  dest="$MEDIA_DIR/snap/$key"
  names=$(mktemp) && result=$(mktemp) || { ev_fail "No space for the scraper"; return 1; }
  scraper_files "$key" "$input" | sed 's|.*/||; s|\.[^.]*$||' > "$names"
  if [[ ! -s $names ]]; then
    rm -f "$names" "$result"
    ev_fail "No games in $dir"
    return 1
  fi
  log_line cmd "\$ $SNAPS get --dest $dest --cache $SNAPS_CACHE"
  if ! "$SNAPS" get --dest "$dest" --cache "$SNAPS_CACHE" --names "$names" --progress --result "$result" \
    2>> "$FLIPEROS_LOG"; then
    rm -f "$names" "$result"
    return 1
  fi
  chown -R "$FLIPEROS_USER:" "$dest" 2> /dev/null
  log_info "progetto-SNAPS ($key): $(tr '\n' ' ' < "$result")"
  ev_msg "$(conf_get found "$result") screenshots saved, $(conf_get kept "$result") already there," \
    "$(conf_get missing "$result") not in progetto-SNAPS"
  rm -f "$names" "$result"
  format=$(scraper_target "$key")
  ev_step 97 "Updating the $(scraper_format_label "$format") game list"
  case $format in
    attractmode) frontends_attract_system "$key" "$dir" "$platform" > /dev/null ;;
    esde) frontends_esde ;;
    pegasus) frontends_pegasus ;;
  esac
  ev_step 100 "$platform: done"
}

# scraper_stream INICIO FIM COMANDO... repassa o progresso "#N/TOTAL" que o
# Skyscraper imprime por jogo como porcentagem entre INICIO e FIM.
scraper_stream() {
  local from=$1 to=$2 line n total rc=1
  shift 2
  log_line cmd "\$ $*"
  while IFS= read -r line; do
    printf '%s\n' "$line" >> "$FLIPEROS_LOG"
    if [[ $line =~ \#([0-9]+)/([0-9]+) ]]; then
      n=${BASH_REMATCH[1]}
      total=${BASH_REMATCH[2]}
      ((total > 0)) && ev_pct $((from + (to - from) * n / total))
    elif [[ $line =~ ^Game\ \'(.+)\'\ found ]]; then
      ev_msg "Found: ${BASH_REMATCH[1]}"
    elif [[ $line == "@rc "* ]]; then
      rc=${line#@rc }
    elif [[ -z $SCRAPER_STOP ]]; then
      SCRAPER_STOP=$(scraper_stop_reason "$line")
    fi
  done < <("$@" 2>&1; printf '@rc %s\n' "$?")
  ((rc == 0)) && [[ -z $SCRAPER_STOP ]]
}

# scraper_stop_reason LINHA: o motivo, para a tela, de uma linha do
# Skyscraper que quer dizer que o site parou de responder de verdade. Ele
# segue sem a conta quando o ScreenScraper recusa o login e sai com 0 quando
# a cota do dia acaba: os jogos voltavam "nao encontrados" e o lote ficava
# anotado como feito.
SCRAPER_STOP=""
scraper_stop_reason() {
  case $1 in
    *"ScreenScraper login error"*)
      echo "ScreenScraper refused the account: check the user name and password in Scraper provider" ;;
    *"request limit has been reached"*)
      echo "ScreenScraper's daily limit was reached: resume the scrape tomorrow" ;;
    *"API is currently closed"* | *"currently closed or too busy"*)
      echo "ScreenScraper is closed or too busy right now: resume the scrape later" ;;
    *"has apparently been blacklisted"*)
      echo "ScreenScraper is refusing Skyscraper right now: resume the scrape later" ;;
  esac
}

# ── O scraper do FliperOS ─────────────────────────────────────────
# O mesmo do frontend do FliperOS (gui/feharvest.py): o que falta de cada
# jogo, um de cada vez. Arcade: as informacoes, a tela, o flyer, o marquee e
# o logo do Arcade Database; console: a capa e a tela do libretro-thumbnails;
# logos e videos: os pacotes em torrent (mediapacks_auto) e, os de .zip de
# letra, arquivo por arquivo pelo archive.org. Sem conta em site nenhum. O
# Skyscraper (scraper_run) fica para os sites com conta e para as listas de
# jogos dos outros frontends.
FLIPEROS_SCRAPE=${FLIPEROS_SCRAPE:-/usr/local/lib/fliperos-setup/gui/fliperos-scrape}

# scraper_fliperos RESULTADO [CHAVE...]: o scraper do FliperOS, com eventos de
# progresso, nas pastas das chaves (sem chave, todas). RESULTADO recebe
# total, tried e left (gui/fliperos-scrape).
scraper_fliperos() {
  local result=$1 key
  local -a args=(--progress --retry --result "$result")
  shift
  for key in "$@"; do args+=(--folder "$key"); done
  ev_step 0 "Starting the art packs by torrent"
  mediapacks_auto > /dev/null
  touch "$result"
  chown "$FLIPEROS_USER:" "$result" 2> /dev/null
  runuser -u "$FLIPEROS_USER" -- python3 "$FLIPEROS_SCRAPE" "${args[@]}" 2>> "$FLIPEROS_LOG"
}

# ── Sem tela (o painel web) ──────────────────────────────────────
# fliperos-setup --scraper (config/fliperos-web, pagina Scraper): o mesmo que
# Setup > Games > Scraper, pelas mesmas funcoes.

# O scrape automatico (gui/fliperos-scrape --daemon) usa a mesma conta do
# ScreenScraper: a conta deixa poucas conexoes ao mesmo tempo, e os dois
# juntos dividiam a cota do dia. Enquanto a raspagem com o site roda, ele
# para, e volta no fim (tambem se o trabalho for interrompido).
SCRAPER_AUTO_UNIT=${SCRAPER_AUTO_UNIT:-fliperos-scrape.service}
SCRAPER_AUTO_PAUSED=0
SCRAPER_SITE_LOCK=${SCRAPER_SITE_LOCK:-/run/fliperos/scraper-site.lock}

# scraper_auto_pause para o scrape automatico, se estiver rodando.
scraper_auto_pause() {
  systemctl is-active --quiet "$SCRAPER_AUTO_UNIT" 2> /dev/null || return 0
  systemctl stop "$SCRAPER_AUTO_UNIT" 2> /dev/null || return 0
  SCRAPER_AUTO_PAUSED=1
  log_info "Scraper: scrape automatico pausado durante a raspagem com o site"
}

# scraper_auto_resume volta com o scrape automatico que o pause parou.
scraper_auto_resume() {
  ((SCRAPER_AUTO_PAUSED)) || return 0
  SCRAPER_AUTO_PAUSED=0
  systemctl start "$SCRAPER_AUTO_UNIT" 2> /dev/null
  log_info "Scraper: scrape automatico de volta"
}

# scraper_scrape_all FONTE MIDIA CREDENCIAIS CLONES ALVO... a raspagem com o
# site, pasta por pasta, sem tela: anota o trabalho (o Resume da tela e do
# painel), eventos de progresso de cada pasta e, no fim, "failed=CHAVES".
# Quando o site para de responder para todas (a cota do dia, o login
# recusado, o site fechado: scraper_stop_reason), as pastas seguintes nem
# comecam: ficam pendentes para o Resume, e sai tambem "stopped=MOTIVO".
# Status 1 se alguma pasta nao terminou.
scraper_scrape_all() {
  local source=$1 media=$2 creds=$3 clones=$4 t key dir platform count n=0 failed=() stopped="" lock
  shift 4
  # Uma raspagem com o site por vez: a da tela (em segundo plano) e a do
  # painel web anotam o mesmo trabalho.
  mkdir -p "${SCRAPER_SITE_LOCK%/*}" 2> /dev/null
  if exec {lock}>> "$SCRAPER_SITE_LOCK" 2> /dev/null && ! flock -n "$lock"; then
    ev_fail "Another scrape with the site is already running"
    return 1
  fi
  scraper_job_start "$source" "$media" "$clones" "$@"
  scraper_auto_pause
  trap 'scraper_auto_resume' EXIT
  trap 'scraper_auto_resume; exit 143' TERM
  for t in "$@"; do
    IFS='|' read -r key dir platform count <<< "$t"
    if [[ -n $stopped ]]; then
      failed+=("$key")
      continue
    fi
    n=$((n + 1))
    ev_msg "Folder $n of $#: $key ($count files)"
    SCRAPER_STOP=""
    if scraper_run "$key" "$dir" "$platform" "$source" "$media" "$creds" "$clones"; then
      scraper_job_done "$key"
    else
      failed+=("$key")
      stopped=$SCRAPER_STOP
    fi
  done
  scraper_auto_resume
  trap - EXIT TERM
  [[ -n $lock ]] && exec {lock}>&-
  printf 'failed=%s\n' "${failed[*]}"
  [[ -n $stopped ]] && printf 'stopped=%s\n' "$stopped"
  ((${#failed[@]} == 0))
}

# scraper_cli_targets [CHAVE...] imprime as linhas do scraper_detect das
# chaves (sem chave, todas; os Custom games nunca). Status 2 com uma chave
# que nao e pasta de jogos.
scraper_cli_targets() {
  local found key line ok
  found=$(scraper_detect | grep -v '^custom/')
  if (($# == 0)); then
    [[ -n $found ]] && printf '%s\n' "$found"
    return 0
  fi
  for key in "$@"; do
    ok=0
    while IFS= read -r line; do
      [[ ${line%%|*} == "$key" ]] && printf '%s\n' "$line" && ok=1
    done <<< "$found"
    ((ok)) || return 2
  done
}

# scraper_cli status|sources|systems|source FONTE|account FONTE|media LISTA|
# scrape [CHAVE...]|site [--clones] [CHAVE...]|resume. A conta do account vem
# pela entrada padrao (uma linha: usuario:senha, a chave ou id:secret; vazia
# tira a conta), para nao aparecer na lista de processos. Status 2: pedido
# errado.
scraper_cli() {
  local source name kind creds media clones=0 result rc t line
  local -a targets pending
  source=$(scraper_source_saved)
  case ${1:-} in
    status)
      kind=$(scraper_source_field "$source" 3)
      creds=$(scraper_account "$source") || creds=""
      printf 'source=%s\nname=%s\nkind=%s\naccount=%s\n' "$source" "$(scraper_source_field "$source" 2)" "$kind" \
        "$(scraper_account_label "$source")"
      # O usuario do login, sem a senha.
      [[ $kind == login && -n $creds ]] && printf 'user=%s\n' "${creds%%:*}"
      printf 'media=%s\nskyscraper=%s\n' "$(scraper_media_saved)" "$(have "$SKYSCRAPER" && echo 1 || echo 0)"
      mapfile -t pending < <(scraper_job_pending)
      printf 'pending=%s\n' "$(printf '%s\n' "${pending[@]}" | cut -d'|' -f1 | xargs)"
      # O Scrape the games ou a raspagem com o site abertos pela tela (o
      # job_start de screens/progress.sh).
      printf 'running=%s\n' "$(systemctl is-active --quiet fliperos-job-scrape.service fliperos-job-site.service \
        2> /dev/null && echo 1 || echo 0)"
      ;;
    sources) scraper_sources ;;
    systems)
      # Com "|1" no fim as de arcade (sets do MAME), que tem mais arte: o
      # Arcade Database e os pacotes por torrent so servem a elas.
      while IFS= read -r line; do
        if scraper_arcade "${line%%|*}"; then printf '%s|1\n' "$line"; else printf '%s|0\n' "$line"; fi
      done < <(scraper_detect | grep -v '^custom/')
      ;;
    source)
      scraper_source_field "${2:-}" 1 > /dev/null 2>&1 || return 2
      conf_set scraper_source "$2"
      ;;
    account)
      kind=$(scraper_source_field "${2:-}" 3 2> /dev/null) || return 2
      [[ $kind != none ]] || return 2
      IFS= read -r creds || true
      creds=${creds//[[:space:]]/}
      # Usuario e senha, id e secret: os dois, ou so o usuario (o login do
      # ScreenScraper e opcional).
      if [[ $kind == idsecret && -n $creds && ! $creds =~ ^[^:]+:.+$ ]]; then
        return 2
      fi
      scraper_account_set "$2" "$creds"
      ;;
    media)
      media=${2:-}
      [[ -z $media || $media =~ ^(snap|logo|box|marquee|texto|preview)(,(snap|logo|box|marquee|texto|preview))*$ ]] ||
        return 2
      conf_set scraper_media "${media:-none}"
      ;;
    scrape)
      shift
      scraper_cli_targets "$@" > /dev/null || return 2
      result=$(mktemp) || return 1
      scraper_fliperos "$result" "$@"
      rc=$?
      cat "$result" 2> /dev/null
      rm -f "$result"
      return "$rc"
      ;;
    site)
      shift
      [[ ${1:-} == --clones ]] && clones=1 && shift
      scraper_cli_targets "$@" > /dev/null || return 2
      mapfile -t targets < <(scraper_cli_targets "$@")
      if ((${#targets[@]} == 0)); then
        ev_fail "No ROMs were found in $ROMS_DIR"
        return 1
      fi
      name=$(scraper_source_field "$source" 2)
      if [[ $source == progettosnaps ]]; then
        # So as pastas de arcade, e so as capturas (como a tela).
        mapfile -t targets < <(for t in "${targets[@]}"; do scraper_arcade "${t%%|*}" && printf '%s\n' "$t"; done)
        if ((${#targets[@]} == 0)); then
          ev_fail "progetto-SNAPS only has arcade games (MAME sets)"
          return 1
        fi
        scraper_scrape_all progettosnaps snap "" "$clones" "${targets[@]}"
        return
      fi
      if ! have "$SKYSCRAPER"; then
        ev_fail "Skyscraper is not installed"
        return 1
      fi
      if scraper_account_missing "$source"; then
        ev_fail "$name only works with an account, and none is saved"
        return 1
      fi
      creds=$(scraper_account "$source") || creds=""
      scraper_scrape_all "$source" "$(scraper_media_saved)" "$creds" "$clones" "${targets[@]}"
      ;;
    resume)
      mapfile -t pending < <(scraper_job_pending)
      if ((${#pending[@]} == 0)); then
        ev_fail "No interrupted scrape to resume"
        return 1
      fi
      # A conta guardada agora, nao a de quando o trabalho comecou.
      IFS='|' read -r source media clones _ <<< "$(scraper_job_options)"
      if scraper_account_missing "$source"; then
        ev_fail "$(scraper_source_field "$source" 2) only works with an account, and none is saved"
        return 1
      fi
      creds=$(scraper_account "$source") || creds=""
      scraper_scrape_all "$source" "$media" "$creds" "$clones" "${pending[@]}"
      ;;
    *) return 2 ;;
  esac
}
