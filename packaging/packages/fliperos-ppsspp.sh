# ppsspp: o PPSSPP (github.com/hrydgard/ppsspp, GPL-2.0), o emulador do PlayStation
# Portable (PSP): imagens UMD (.iso, .cso, .chd), jogos da PSN e homebrew (.pbp, .elf),
# sem BIOS (o sistema do PSP e reescrito nele).
#
# Este pacote nao vai na ISO (PKG_OPTIONAL): o Setup o baixa pronto quando o primeiro
# jogo da pasta psp e aberto (config/fliperos-emulators, tipo package) ou pelo
# Setup > Emulators & Games; um gabinete que o tem sobe de versao pelos updates
# (updates/packages.list, QUANDO "installed").
#
# Nao compila: traz o AppImage do release oficial (versao fixada, com o sha256 que o
# GitHub publica do arquivo), como SEMENTE, igual ao Amiberry e ao Copperline: o
# comando config/fliperos-ppsspp (vem com o sistema) o copia para a pasta da pessoa e
# abre a copia, que o "fliperos-ppsspp update" (sozinho uma vez por dia) sobe para o
# ultimo release. /usr/local/bin/ppsspp e um link para o comando: o arquivo que diz
# que esta instalado (TryExec do menu do desktop, fliperos-emulators).
#
# Na hora de rodar: o AppImage e um "anylinux" (sharun): traz o proprio carregador, o
# SDL3, o ALSA e o Mesa (OpenGL e Vulkan), sem pedir nada ao sistema. O auto-update
# dele (o hook do AppImageUpdate) fica desligado pelo comando: quem troca a copia e o
# FliperOS.

PKG_NAME="fliperos-ppsspp"
PKG_VERSION="2.0"
PPSSPP_VERSION="$PKG_VERSION"
PPSSPP_SHA256="3246e24f7eac5f53f19022bda9e75f59acce7e8c2f71ef1bf3718a20e3668ef7"
PKG_REVISION="1fliperos1"
PKG_OPTIONAL=1
PKG_SECTION="games"
PKG_HOMEPAGE="https://www.ppsspp.org"
PKG_SUMMARY="PPSSPP: Sony PlayStation Portable (PSP) emulator"
PKG_DESCRIPTION="PPSSPP is a PlayStation Portable emulator. It runs UMD images
(.iso, .cso, .chd), PSN games and homebrew (.pbp, .elf) without a PSP
firmware. Its games live in ~/roms/psp; the game saves and the save states
go in ~/save/psp, and cheats in ~/cheats/psp.

The official AppImage goes to /usr/local/lib/fliperos-ppsspp; the
fliperos-ppsspp command copies it to the user's folder, so FliperOS can bring
each new release."

PKG_BUILD_DEPS="ca-certificates curl"
# Nada: o AppImage traz o carregador e as bibliotecas que usa (sharun).
PKG_RUNTIME_EXTRA=""
# Nada para o dpkg-shlibdeps: o programa esta dentro do AppImage, que ele nao le.
PKG_SHLIB_TARGETS=""

pkg_build() {
  local image=$SRC/PPSSPP.AppImage lib=$STAGING/usr/local/lib/fliperos-ppsspp
  curl -fsSL -o "$image" \
    "https://github.com/hrydgard/ppsspp/releases/download/v$PPSSPP_VERSION/PPSSPP-v$PPSSPP_VERSION-anylinux-x86_64.AppImage" &&
    echo "$PPSSPP_SHA256  $image" | sha256sum -c --quiet - ||
    return 1
  chmod 755 "$image"
  # O icone e as licencas das bibliotecas saem de dentro do AppImage (o
  # --appimage-extract do runtime nao precisa de FUSE); a do PPSSPP, da tag dele.
  (cd "$SRC" && ./PPSSPP.AppImage --appimage-extract > /dev/null) &&
    [[ -x $SRC/squashfs-root/bin/PPSSPPSDL ]] ||
    return 1
  install -Dm755 "$image" "$lib/PPSSPP.AppImage" &&
    echo "$PPSSPP_VERSION" > "$lib/version" &&
    install -Dm644 "$SRC/squashfs-root/ppsspp.png" "$STAGING/usr/local/share/pixmaps/ppsspp.png" &&
    mkdir -p "$STAGING/usr/local/share/doc/fliperos-ppsspp" &&
    cp -r "$SRC/squashfs-root/share/licenses/." "$STAGING/usr/local/share/doc/fliperos-ppsspp/" &&
    curl -fsSL -o "$STAGING/usr/local/share/doc/fliperos-ppsspp/LICENSE.TXT" \
      "https://raw.githubusercontent.com/hrydgard/ppsspp/v$PPSSPP_VERSION/LICENSE.TXT" &&
    mkdir -p "$STAGING/usr/local/bin" &&
    ln -s /usr/local/bin/fliperos-ppsspp "$STAGING/usr/local/bin/ppsspp" ||
    return 1
  # A versao para o Setup > Emulators & Games (config/fliperos-emulators): a da
  # semente; a da copia que roda fica com o comando (fliperos-ppsspp version).
  mkdir -p "$STAGING/usr/local/share/fliperos/emulator-versions.d"
  echo "$PPSSPP_VERSION" > "$STAGING/usr/local/share/fliperos/emulator-versions.d/ppsspp"
}
