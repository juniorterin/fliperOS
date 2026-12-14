# copperline: o Copperline (github.com/LinuxJedi/Copperline, GPL-3.0 ou posterior), um
# emulador de Amiga em Rust, ciclo a ciclo: OCS, ECS e AGA, do A1000 ao A4000, CDTV e
# CD32. Abre direto os disquetes (ADF, ADZ, DMS, IPF), os pacotes WHDLoad (.lha, .zip)
# e as imagens de disco rigido e de CD, e ja traz o AROS no lugar do Kickstart (os
# jogos de WHDLoad em geral pedem um Kickstart de verdade, em ~/bios/amiga). Tambem
# roda o AmigaVision (a imagem de disco do projeto, com o launcher dele): o frontend
# amigavision do config/fliperos-sessions.conf.
#
# Este pacote nao vai na ISO (PKG_OPTIONAL): o Setup o baixa pronto quando o primeiro
# jogo da pasta copperline e aberto (config/fliperos-emulators, tipo package), quando
# o AmigaVision e instalado ou pelo Setup > Emulators & Games; um gabinete que o tem
# sobe de versao pelos updates (updates/packages.list, QUANDO "installed").
#
# Nao compila: traz o AppImage do release oficial (versao fixada, com o sha256 que o
# GitHub publica do arquivo), como SEMENTE, igual ao Neo Geo Launcher: o comando
# config/fliperos-copperline (vem com o sistema) o copia para a pasta da pessoa e abre
# a copia, que o "fliperos-copperline update" (sozinho uma vez por dia) sobe para o
# ultimo release sem esperar um pacote novo do FliperOS (o projeto sai com versao nova
# toda semana). /usr/local/bin/copperline e um link para o comando: o arquivo que diz
# que esta instalado (TryExec do menu do desktop, fliperos-emulators).
#
# Na hora de rodar: Vulkan (a placa, ou o Mesa por software, que vem na imagem) e o
# ALSA. O resto que ele usa (X11/Wayland, o udev dos controles) ou vem dentro do
# AppImage ou e aberto por dlopen: a lista abaixo saiu do ldd e dos dlopen do
# programa num ubuntu:24.04 limpo.

PKG_NAME="fliperos-copperline"
PKG_VERSION="1.4.0"
COPPERLINE_VERSION="$PKG_VERSION"
COPPERLINE_SHA256="5d648760ece5f9e3a1c2e8ce584e2446f730555477d663785d7135e505fd7e01"
PKG_REVISION="1fliperos1"
PKG_OPTIONAL=1
PKG_SECTION="games"
PKG_HOMEPAGE="https://github.com/LinuxJedi/Copperline"
PKG_SUMMARY="Copperline: cycle-accurate Commodore Amiga emulator (OCS, ECS, AGA, CD32)"
PKG_DESCRIPTION="Copperline is a cycle-driven Commodore Amiga emulator written in Rust. It
models the A1000 and A500 through the A4000, CDTV and CD32, and boots floppy
images (ADF, ADZ, DMS, IPF), WHDLoad packages (.lha, .zip), hard disk and CD
images. It comes with the AROS Kickstart replacement; WHDLoad games usually want
a real Kickstart ROM in ~/bios/amiga. Its games live in ~/roms/copperline, and it
also runs AmigaVision (Setup > Games > Frontend > AmigaVision).

The official AppImage goes to /usr/local/lib/fliperos-copperline; the
fliperos-copperline command copies it to the user's folder, so FliperOS can bring
each new release."

PKG_BUILD_DEPS="ca-certificates curl"
PKG_RUNTIME_EXTRA="libasound2t64, libvulkan1, mesa-vulkan-drivers, libx11-6, libx11-xcb1, libxcursor1, \
libxrandr2, libxi6, libxkbcommon0, libxkbcommon-x11-0, libwayland-client0, libwayland-cursor0, libudev1"
# Nada para o dpkg-shlibdeps: o programa esta dentro do AppImage, que ele nao le.
PKG_SHLIB_TARGETS=""

pkg_build() {
  local image=$SRC/Copperline.AppImage lib=$STAGING/usr/local/lib/fliperos-copperline
  curl -fsSL -o "$image" \
    "https://github.com/LinuxJedi/Copperline/releases/download/v$COPPERLINE_VERSION/Copperline-$COPPERLINE_VERSION-x86_64.AppImage" &&
    echo "$COPPERLINE_SHA256  $image" | sha256sum -c --quiet - ||
    return 1
  chmod 755 "$image"
  # O icone e as licencas saem de dentro do AppImage (o --appimage-extract do runtime
  # nao precisa de FUSE).
  (cd "$SRC" && ./Copperline.AppImage --appimage-extract > /dev/null) &&
    [[ -x $SRC/squashfs-root/usr/bin/copperline ]] ||
    return 1
  install -Dm755 "$image" "$lib/Copperline.AppImage" &&
    echo "$COPPERLINE_VERSION" > "$lib/version" &&
    install -Dm644 "$SRC/squashfs-root/dev.copperline.Copperline.png" "$STAGING/usr/local/share/pixmaps/copperline.png" &&
    mkdir -p "$STAGING/usr/local/share/doc/fliperos-copperline" &&
    cp -r "$SRC/squashfs-root/usr/share/licenses/." "$STAGING/usr/local/share/doc/fliperos-copperline/" &&
    mkdir -p "$STAGING/usr/local/bin" &&
    ln -s /usr/local/bin/fliperos-copperline "$STAGING/usr/local/bin/copperline" ||
    return 1
  # A versao para o Setup > Emulators & Games (config/fliperos-emulators): a da
  # semente; a da copia que roda fica com o comando (fliperos-copperline version).
  mkdir -p "$STAGING/usr/local/share/fliperos/emulator-versions.d"
  echo "$COPPERLINE_VERSION" > "$STAGING/usr/local/share/fliperos/emulator-versions.d/copperline"
}
