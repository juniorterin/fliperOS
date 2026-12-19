# FBNeo standalone (o burner SDL2 do upstream) com o rollback do GGPO, para as
# partidas online do FBNeo (o Matchmaker). O upstream nao tem GGPO; o do
# Fightcade e uma DLL fechada so para Windows. Aqui o GGPO e o aberto, a copia
# do Flycast (MIT) com os patches de rede do FliperOS (0002 a 0005 de
# packaging/patches/flycast, so a parte de core/deps/ggpo), no mesmo commit do
# Flycast do sistema.
#
# packaging/patches/fbneo:
# - 0001: a sessao (src/burner/sdl/ggpo_sdl.cpp), com o que o fbn_ggpo.cpp do
#   Fightcade faz em cima do GGPO, aberto: cada gabinete e um jogador (manda o
#   seu P1, que vira o Pn do jogo); os DIPs do anfitriao valem para todos e um
#   reset no primeiro quadro os aplica; Reset, Service, Test, Diagnostic, Tilt
#   e Volume nunca chegam ao jogo; SOCD (esquerda+direita = neutro, cima+baixo
#   = cima). E o clock original: CPU a 100%, o Hz do driver (sem forcar 60),
#   sem run-ahead, hiscore, cheats nem NVRAM salva (a pasta da party,
#   --ggpo-config). O estado do rollback e o de net play do FBNeo
#   (ACB_FULLSCAN | ACB_NET_OPT: com o conteudo do EEPROM, sem ele o CPS2
#   dessincroniza), com soma de verdade (a do Fightcade e sempre 0); todo
#   quadro e desenhado, tambem os refeitos (o Galaga anda as estrelas ao
#   desenhar). O log de rede no formato do lockstep do GroovyMAME, que o
#   felink.net_summary le, com as somas para o FairPlay; o estado da conexao
#   (ok, interrupted, resumed) em $XDG_RUNTIME_DIR/fliperos-net-state.json,
#   para o menu da OSD; a party acaba 5 s depois do outro sumir. E a RAM do
#   jogo em 127.0.0.1:55355, como a Network Command Interface do RetroArch
#   (READ_CORE_RAM, a area do core libretro): o placar do duelo
#   (fliperos-versus, fonte retroarch) le os detectores do Fightcade dali.
# - 0002: o Switchres do FBNeo na libswitchres 2.2 (a da ISO), como o pacote
#   fbneo do GroovyArcade (0001-fx_sr_2_2.patch): cada jogo no modo nativo, no
#   Hz do driver. FBNEO_SR_SIZE=LxA da o tamanho da placa (o -listxml do
#   GroovyMAME, como o fliperos-fightcade ja faz): o Neo Geo abre em 320 com
#   os 304 do FBNeo no meio, como na placa.
# - 0003: um quadro por vblank no CRT (com Switchres e vsync). O FBNeo SDL
#   anda pelo som, que o ALSA pede em pedacos maiores que um quadro (21 ms):
#   saiam dois quadros num vblank e o FBNeo so desenhava o ultimo (46,9 FPS
#   numa tela de 59,63 Hz, visto no gabinete). Agora a tela manda: um quadro
#   desenhado por vblank, o anel do som comeca pela metade e so e corrigido
#   nas pontas, e o SDL toca o som de um quadro por quadro da tela (o tamanho
#   do som de um quadro x o Hz de verdade da tela, o do relogio em kHz que o
#   DRM usa). A emulacao e o som de cada quadro, que o GGPO confere, ficam os
#   do driver.
# - 0004: sem o cursor do mouse. O upstream deixou o SDL_ShowCursor comentado e
#   so o esconde pelo modo relativo do mouse, que o inp_sdl2 liga apenas em
#   jogo que usa mouse: no KMS todo jogo de joystick mostrava a setinha.
# A libswitchres entra estatica (a mesma tag do fliperos-mkiso.sh): a da ISO
# fica em /usr/local, fora de qualquer pacote.
#
# Para testar sem ninguem nos controles: FBNEO_GGPO_RANDOM=semente (controles
# aleatorios), FBNEO_GGPO_DEBUG=1 (as entradas no log), FBNEO_GGPO_DUMP=pasta
# (o estado a cada 60 quadros, com o mapa das areas, para achar o que difere
# entre dois gabinetes) e --ggpo-synctest N (um gabinete, cada quadro refeito).

PKG_NAME="fliperos-fbneo-ggpo"
FBNEO_COMMIT="7c29a80cf59c9222dc67bbc65cd18139a3a3fba0"
# O GGPO: o do Flycast do sistema (packaging/packages/fliperos-flycast.sh).
FBNEO_GGPO_FLYCAST="7adbf3caef251b153e348df3f469a0f35878339d"
FBNEO_SWITCHRES_TAG="v2.2.1"
PKG_VERSION="1.0.0.3.20261217"
PKG_REVISION="1fliperos4"
# Opcional, como o hbgroovymame: fora da ISO; o fliperos-emulators o instala quando
# o primeiro jogo da pasta fbneo abre (e o update, onde a pasta ja tem jogos).
# Sem PKG_UPSTREAM: nada de "compilar o mais novo", que quebraria as partidas.
PKG_OPTIONAL=1
PKG_SECTION="games"
PKG_HOMEPAGE="https://github.com/finalburnneo/FBNeo"
PKG_SUMMARY="FBNeo (SDL2) with GGPO rollback for online matches"
PKG_DESCRIPTION="FinalBurn Neo, the arcade emulator, with its SDL2 front end and
FliperOS's patches: GGPO rollback net play between two to four machines (the
open GGPO from Flycast), with what Fightcade's FBNeo does for online matches
(the host's DIP switches for everyone, no reset, service or test, SOCD), the
original clock (no overclock, the driver's own refresh rate) and each game in
its native video mode through Switchres.

Installed in /usr/local/bin/fbneo."

PKG_BUILD_DEPS="build-essential pkg-config git ca-certificates nasm perl \
libsdl2-dev libsdl2-image-dev zlib1g-dev libpng-dev \
libdrm-dev libgbm-dev libxrandr-dev libxi-dev libxext-dev"

PKG_SHLIB_TARGETS="usr/local/bin/fbneo"

pkg_build() {
  local here dir=$SRC/FBNeo fc=$SRC/flycast srs=$SRC/switchres ggpo=$SRC/ggpo patch f o
  here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

  git init -q "$dir" &&
    git -C "$dir" fetch -q --depth 1 https://github.com/finalburnneo/FBNeo "$FBNEO_COMMIT" &&
    git -C "$dir" checkout -q FETCH_HEAD || return 1
  # Todo patch tem de entrar: o commit e o mesmo em que foram conferidos.
  for patch in "$here"/../patches/fbneo/*.patch; do
    git -C "$dir" apply "$patch" || return 1
  done

  # O GGPO do Flycast, com os patches de rede do FliperOS (so core/deps/ggpo).
  git init -q "$fc" &&
    git -C "$fc" fetch -q --depth 1 https://github.com/flyinghead/flycast "$FBNEO_GGPO_FLYCAST" &&
    git -C "$fc" checkout -q FETCH_HEAD || return 1
  for patch in "$here"/../patches/flycast/000[2-5]-*.patch; do
    git -C "$fc" apply --include='core/deps/ggpo/*' "$patch" || return 1
  done
  mkdir -p "$ggpo"
  for f in $(cd "$fc/core/deps/ggpo/lib/ggpo" && find . -name '*.cpp' ! -name platform_windows.cpp | sort); do
    o="$ggpo/$(echo "${f#./}" | tr / _)"
    g++ -O2 -std=c++17 -fPIC -w -I"$here/../patches/fbneo/ggpo-log" -I"$fc/core/deps/ggpo/include" \
      -I"$fc/core/deps/ggpo/lib/ggpo" -c "$fc/core/deps/ggpo/lib/ggpo/$f" -o "${o%.cpp}.o" || return 1
  done
  ar rcs "$ggpo/libggpo.a" "$ggpo"/*.o || return 1

  # A libswitchres, estatica.
  git clone -q --depth 1 --branch "$FBNEO_SWITCHRES_TAG" https://github.com/antonioginer/switchres "$srs" &&
    make -C "$srs" -j"$(nproc)" libswitchres > /dev/null || return 1
  mkdir -p "$SRC/pc"
  printf 'Name: switchres\nDescription: switchres (static)\nVersion: %s\nCflags: -I%s\nLibs: %s/libswitchres.a -ldl\n' \
    "${FBNEO_SWITCHRES_TAG#v}" "$srs" "$srs" > "$SRC/pc/switchres.pc"

  # As pastas do obj/ antes: no "all" do makefile.sdl2 o "init" que as cria
  # corre junto com os .d, e com -j um .d chega primeiro.
  local opts=(RELEASEBUILD=1 INCLUDE_SWITCHRES=1 GGPO_LIB="$ggpo/libggpo.a" GGPO_INC="$fc/core/deps/ggpo/include")
  make -C "$dir" -s -f makefile.sdl2 init "${opts[@]}" &&
    PKG_CONFIG_PATH="$SRC/pc" make -C "$dir" -j"$(nproc)" sdl2 "${opts[@]}" || return 1
  install -Dm755 "$dir/fbneo" "$STAGING/usr/local/bin/fbneo"
  install -Dm644 "$dir/src/license.txt" "$STAGING/usr/local/share/doc/fliperos-fbneo-ggpo/LICENSE"
}
