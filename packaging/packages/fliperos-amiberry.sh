# amiberry: o Amiberry (github.com/BlitterStudio/amiberry, GPL-3.0), o emulador de Amiga
# derivado do WinUAE: OCS, ECS e AGA, do A500 ao A4000, CD32 e CDTV, disquetes (ADF,
# ADZ, DMS, IPF), WHDLoad (.lha, com o WHDBooter que vem nele) e discos rigidos. E o
# emulador que o time do AmigaVision recomenda para ele: o frontend amigavision do
# config/fliperos-sessions.conf roda nele ou no Copperline, o que a pessoa escolher.
#
# Este pacote nao vai na ISO (PKG_OPTIONAL): o Setup o baixa pronto quando o primeiro
# jogo da pasta amiberry e aberto (config/fliperos-emulators, tipo package), quando o
# AmigaVision e instalado com ele ou pelo Setup > Emulators & Games; um gabinete que o
# tem sobe de versao pelos updates (updates/packages.list, QUANDO "installed").
#
# Nao compila: traz o AppImage do release oficial (versao fixada, com o sha256 que o
# GitHub publica do arquivo), como SEMENTE, igual ao Copperline: o comando
# config/fliperos-amiberry (vem com o sistema) o copia para a pasta da pessoa e abre a
# copia, que o "fliperos-amiberry update" (sozinho uma vez por dia) sobe para o ultimo
# release. /usr/local/bin/amiberry e um link para o comando: o arquivo que diz que esta
# instalado (TryExec do menu do desktop, fliperos-emulators).
#
# Na hora de rodar: o AppImage traz o SDL3 e o resto; de fora vem o que o ldd do
# programa (com as bibliotecas dele) acha no sistema, e o que o SDL3 abre por dlopen
# (X11, OpenGL/EGL, o KMS, o udev dos controles).

PKG_NAME="fliperos-amiberry"
PKG_VERSION="8.5.0"
AMIBERRY_VERSION="$PKG_VERSION"
AMIBERRY_SHA256="0677a18c570f837eabc1be28249f25f9ba97352598d6d50242ce9024d18dfb4f"
PKG_REVISION="1fliperos1"
PKG_OPTIONAL=1
PKG_SECTION="games"
PKG_HOMEPAGE="https://amiberry.com"
PKG_SUMMARY="Amiberry: Commodore Amiga emulator (OCS, ECS, AGA, CD32), recommended by AmigaVision"
PKG_DESCRIPTION="Amiberry is a Commodore Amiga emulator based on WinUAE. It models the
A500 through the A4000, CD32 and CDTV, and boots floppy images (ADF, ADZ, DMS,
IPF), WHDLoad packages (.lha), hard disk and CD images. It comes with the AROS
Kickstart replacement; WHDLoad games usually want a real Kickstart ROM in
~/bios/amiga. Its games live in ~/roms/amiberry, and it also runs AmigaVision
(Setup > Games > Frontend > AmigaVision).

The official AppImage goes to /usr/local/lib/fliperos-amiberry; the
fliperos-amiberry command copies it to the user's folder, so FliperOS can bring
each new release."

PKG_BUILD_DEPS="ca-certificates curl"
PKG_RUNTIME_EXTRA="libasound2t64, libopengl0, libgl1, libegl1, libglvnd0, libdbus-1-3, libgmp10, libcom-err2, \
libgpg-error0, zlib1g, libx11-6, libxext6, libxcursor1, libxrandr2, libxi6, libxfixes3, libxss1, libxkbcommon0, \
libwayland-client0, libwayland-egl1, libdrm2, libgbm1, libudev1"
# Nada para o dpkg-shlibdeps: o programa esta dentro do AppImage, que ele nao le.
PKG_SHLIB_TARGETS=""

pkg_build() {
  local image=$SRC/Amiberry.AppImage lib=$STAGING/usr/local/lib/fliperos-amiberry
  curl -fsSL -o "$image" \
    "https://github.com/BlitterStudio/amiberry/releases/download/v$AMIBERRY_VERSION/Amiberry-$AMIBERRY_VERSION-x86_64.AppImage" &&
    echo "$AMIBERRY_SHA256  $image" | sha256sum -c --quiet - ||
    return 1
  chmod 755 "$image"
  # O icone e as licencas saem de dentro do AppImage (o --appimage-extract do runtime
  # nao precisa de FUSE).
  (cd "$SRC" && ./Amiberry.AppImage --appimage-extract > /dev/null) &&
    [[ -x $SRC/squashfs-root/usr/bin/amiberry ]] ||
    return 1
  install -Dm755 "$image" "$lib/Amiberry.AppImage" &&
    echo "$AMIBERRY_VERSION" > "$lib/version" &&
    install -Dm644 "$SRC/squashfs-root/com.blitterstudio.amiberry.png" "$STAGING/usr/local/share/pixmaps/amiberry.png" &&
    mkdir -p "$STAGING/usr/local/share/doc/fliperos-amiberry" &&
    cp -r "$SRC/squashfs-root/usr/share/doc/." "$STAGING/usr/local/share/doc/fliperos-amiberry/" &&
    mkdir -p "$STAGING/usr/local/bin" &&
    ln -s /usr/local/bin/fliperos-amiberry "$STAGING/usr/local/bin/amiberry" ||
    return 1
  # A versao para o Setup > Emulators & Games (config/fliperos-emulators): a da
  # semente; a da copia que roda fica com o comando (fliperos-amiberry version).
  mkdir -p "$STAGING/usr/local/share/fliperos/emulator-versions.d"
  echo "$AMIBERRY_VERSION" > "$STAGING/usr/local/share/fliperos/emulator-versions.d/amiberry"
}
