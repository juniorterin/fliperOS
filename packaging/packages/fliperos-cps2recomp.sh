# cps2recomp: o CPS-2 Recomp do tmcleroy (github.com/tmcleroy/cps2recomp, GPL-3.0):
# os jogos de Capcom CPS-2 (e alguns de CPS-1) com o codigo do 68000 e do Z80
# traduzido para C++ e compilado, um programa por jogo, e o launcher dele, uma
# biblioteca que tambem e um frontend (config/fliperos-sessions.conf).
#
# Este pacote nao vai na ISO (PKG_OPTIONAL): o Setup o baixa pronto quando o
# primeiro jogo da pasta cps2recomp e aberto (config/fliperos-emulators, tipo
# package) ou quando ele e escolhido como frontend, e um gabinete que o tem sobe
# de versao pelos updates (updates/packages.list, QUANDO "installed"). Como o
# Neo Geo Launcher.
#
# Nao compila: traz a pasta CPS2Recomp do release oficial (versao fixada, com o
# sha256 que o GitHub publica do tar.gz), com os jogos ja recompilados pelo
# projeto. Ela fica aqui como SEMENTE: o comando config/fliperos-cps2recomp (vem
# com o sistema) a copia para uma pasta da pessoa e abre a copia, porque o projeto
# sai com versao nova quase todo dia e o atualizador do launcher troca os arquivos
# no lugar; aqui, em /usr/local, ele nao teria permissao. O fliperos-cps2recomp
# update e o Setup > Emulators & Games tambem trazem o ultimo release para essa
# copia; um pacote novo so troca a copia quando a semente e mais nova que ela.
#
# /usr/local/bin/cps2recomp e um link para o comando: o arquivo que diz que esta
# instalado (TryExec do menu do desktop, fliperos-emulators, a linha do frontend)
# so existe com o pacote.
#
# Na hora de rodar: o SDL 3 vem dentro de cada programa (o ldd so pede libz, libm
# e libc), que carrega o resto do sistema pelo dlopen: X11, Wayland, OpenGL ou
# Vulkan, ALSA/Pulse/PipeWire, udev, dbus.

PKG_NAME="fliperos-cps2recomp"
PKG_VERSION="2.5.0"
CPS2_VERSION="$PKG_VERSION"
CPS2_SHA256="0a3a23766d151659d6828e3c43a0c4d93c552158ba2b6f9848da0e0bd6e12679"
PKG_REVISION="1fliperos1"
PKG_OPTIONAL=1
PKG_SECTION="games"
PKG_HOMEPAGE="https://github.com/tmcleroy/cps2recomp"
PKG_SUMMARY="CPS-2 Recomp: Capcom CPS-2 and CPS-1 games recompiled to native code"
PKG_DESCRIPTION="CPS-2 Recomp by tmcleroy runs Capcom CPS-2 games (and a few CPS-1
ones) from MAME ROM sets, with their 68000 and Z80 programs translated ahead of
time into C++ and compiled: one native program per game. Its launcher has its own
game library, so it also works as a frontend. Its games live in ~/roms/cps2recomp.

The official release goes to /usr/local/lib/fliperos-cps2recomp; the
fliperos-cps2recomp command copies it to the user's folder, so its own updater
(and FliperOS) can bring each new release."

PKG_BUILD_DEPS="ca-certificates curl"
# O que o SDL 3 de dentro dos programas abre pelo dlopen (as strings deles: X11,
# Wayland, libdecor, EGL/OpenGL, Vulkan, ALSA, Pulse, udev, dbus) e o zlib.
PKG_RUNTIME_EXTRA="zlib1g, libgl1, libegl1, libopengl0, libvulkan1, libgbm1, libdrm2, \
libx11-6, libxext6, libxcursor1, libxfixes3, libxi6, libxinerama1, libxrandr2, libxss1, \
libxkbcommon0, libwayland-client0, libwayland-cursor0, libwayland-egl1, libdecor-0-0, \
libasound2t64, libpulse0, libudev1, libdbus-1-3"
# Nada para o dpkg-shlibdeps: o SDL esta dentro dos programas, que o carregam
# pelo dlopen (a lista acima).
PKG_SHLIB_TARGETS=""

pkg_build() {
  local tarball=$SRC/$PKG_NAME.tar.gz lib=$STAGING/usr/local/lib/fliperos-cps2recomp
  curl -fsSL -o "$tarball" \
    "https://github.com/tmcleroy/cps2recomp/releases/download/v$CPS2_VERSION/CPS2Recomp-linux-x86_64.tar.gz" &&
    echo "$CPS2_SHA256  $tarball" | sha256sum -c --quiet - ||
    return 1
  mkdir -p "$lib" &&
    tar -xzf "$tarball" -C "$lib" &&
    [[ -x $lib/CPS2Recomp/cps2recomp-launcher ]] &&
    grep -q "/tree/v$CPS2_VERSION\$" "$lib/CPS2Recomp/SOURCE.txt" ||
    return 1
  install -Dm644 "$lib/CPS2Recomp/icon.png" "$STAGING/usr/local/share/pixmaps/cps2recomp.png" &&
    mkdir -p "$STAGING/usr/local/share/doc/fliperos-cps2recomp" &&
    cp -r "$lib/CPS2Recomp/LICENSE.txt" "$lib/CPS2Recomp/THIRD_PARTY_NOTICES.md" "$lib/CPS2Recomp/SOURCE.txt" \
      "$lib/CPS2Recomp/licenses" "$STAGING/usr/local/share/doc/fliperos-cps2recomp/" &&
    mkdir -p "$STAGING/usr/local/bin" &&
    ln -s /usr/local/bin/fliperos-cps2recomp "$STAGING/usr/local/bin/cps2recomp" ||
    return 1
  # A versao para o Setup > Emulators & Games (config/fliperos-emulators): a da
  # semente; a da copia que roda fica com o comando (fliperos-cps2recomp version).
  mkdir -p "$STAGING/usr/local/share/fliperos/emulator-versions.d"
  echo "$CPS2_VERSION" > "$STAGING/usr/local/share/fliperos/emulator-versions.d/cps2recomp"
}
