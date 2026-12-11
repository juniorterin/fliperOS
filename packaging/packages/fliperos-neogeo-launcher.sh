# neogeo-launcher: o Neo Geo Launcher do vornoff (github.com/vornoff/neogeo-launcher,
# MIT): os jogos de Neo Geo (cartucho AES/MVS e Neo Geo CD) com o codigo do 68000
# recompilado para codigo nativo, e os chips de video e som emulados. Tem a
# biblioteca dele (filtros, favoritos, tempo de jogo, 10 states por jogo), entao
# tambem e um frontend (config/fliperos-sessions.conf).
#
# Este pacote nao vai na ISO (PKG_OPTIONAL): o Setup o baixa pronto quando o
# primeiro jogo da pasta neogeolauncher e aberto (config/fliperos-emulators, tipo
# package) ou quando ele e escolhido como frontend, e um gabinete que o tem sobe
# de versao pelos updates (updates/packages.list, QUANDO "installed"). Como o
# xemu-chihiro.
#
# Nao compila: traz o AppImage do release oficial (versao fixada, com o sha256 que
# o GitHub publica do arquivo). O AppImage fica aqui como SEMENTE: o comando
# config/fliperos-neogeo-launcher (vem com o sistema) o copia para uma pasta da
# pessoa e abre a copia, porque o projeto sai com versao nova quase todo dia e o
# atualizador dele (Main menu > Updates) troca o proprio AppImage no lugar; aqui,
# em /usr/local, ele nao teria permissao. O fliperos-neogeo-launcher update e o
# Setup > Emulators & Games tambem trazem o ultimo release para essa copia; um
# pacote novo so troca a copia quando a semente e mais nova que ela.
#
# /usr/local/bin/neogeo-launcher e um link para o comando: o arquivo que diz que
# esta instalado (TryExec do menu do desktop, fliperos-emulators, a linha do
# frontend) so existe com o pacote.
#
# Na hora de rodar: python3 e o gcc (com os headers da libc) fazem a traducao de
# cada jogo para codigo nativo, em segundo plano, na primeira vez que ele abre (ate
# la o jogo roda no interpretador). OpenGL 3.3.

PKG_NAME="fliperos-neogeo-launcher"
PKG_VERSION="0.18"
NGL_VERSION="$PKG_VERSION"
NGL_SHA256="7dcc08bf55243ce1ce449356f685a9be7dd1a3d1aafe8a6c3e1257dee86125ed"
PKG_REVISION="1fliperos1"
PKG_OPTIONAL=1
PKG_SECTION="games"
PKG_HOMEPAGE="https://github.com/vornoff/neogeo-launcher"
PKG_SUMMARY="Neo Geo Launcher: Neo Geo and Neo Geo CD games recompiled to native code"
PKG_DESCRIPTION="Neo Geo Launcher by vornoff runs Neo Geo cartridge (AES/MVS: MAME or
FBNeo .zip sets and .neo files) and Neo Geo CD (.chd, .cue) games with their 68000
code statically recompiled to native code; the video and sound chips are
emulated. It has its own game library, so it also works as a frontend. Its games
live in ~/roms/neogeolauncher.

The official AppImage goes to /usr/local/lib/fliperos-neogeo-launcher; the
fliperos-neogeo-launcher command copies it to the user's folder, so its own
updater (and FliperOS) can bring each new release."

PKG_BUILD_DEPS="ca-certificates curl"
# A traducao de cada jogo: o script dele (python3) gera C e compila com o cc. O
# resto e o que o programa e o SDL que vem dentro do AppImage pedem ao sistema
# (o ldd deles extraidos num ubuntu:24.04 limpo): OpenGL, X11, Wayland, som.
PKG_RUNTIME_EXTRA="python3, gcc, libc6-dev, libgl1, libegl1, libopengl0, libgbm1, libdrm2, \
libx11-6, libxext6, libxcursor1, libxfixes3, libxi6, libxinerama1, libxrandr2, libxss1, libxxf86vm1, \
libxkbcommon0, libwayland-client0, libwayland-cursor0, libwayland-egl1, libdecor-0-0, \
libasound2t64, libpulse0"
# Nada para o dpkg-shlibdeps: as bibliotecas estao dentro do AppImage, que ele
# nao le (a lista acima saiu delas).
PKG_SHLIB_TARGETS=""

pkg_build() {
  local image=$SRC/NeoGeoLauncher.AppImage lib=$STAGING/usr/local/lib/fliperos-neogeo-launcher
  curl -fsSL -o "$image" \
    "https://github.com/vornoff/neogeo-launcher/releases/download/v$NGL_VERSION/NeoGeoLauncher-$NGL_VERSION-x86_64.AppImage" &&
    echo "$NGL_SHA256  $image" | sha256sum -c --quiet - ||
    return 1
  chmod 755 "$image"
  # O icone e as licencas (a dele e as das partes que ele traz) saem de dentro do
  # AppImage: o --appimage-extract do runtime nao precisa de FUSE.
  (cd "$SRC" && ./NeoGeoLauncher.AppImage --appimage-extract > /dev/null) &&
    [[ -x $SRC/squashfs-root/usr/bin/neogeo-launcher ]] ||
    return 1
  install -Dm755 "$image" "$lib/NeoGeoLauncher.AppImage" &&
    echo "$NGL_VERSION" > "$lib/version" &&
    install -Dm644 "$SRC/squashfs-root/neogeo-launcher.png" "$STAGING/usr/local/share/pixmaps/neogeo-launcher.png" &&
    mkdir -p "$STAGING/usr/local/share/doc/fliperos-neogeo-launcher" &&
    cp -r "$SRC/squashfs-root/usr/share/doc/neogeo-launcher/." "$STAGING/usr/local/share/doc/fliperos-neogeo-launcher/" &&
    mkdir -p "$STAGING/usr/local/bin" &&
    ln -s /usr/local/bin/fliperos-neogeo-launcher "$STAGING/usr/local/bin/neogeo-launcher" ||
    return 1
  # A versao para o Setup > Emulators & Games (config/fliperos-emulators): a da
  # semente; a da copia que roda fica com o comando (fliperos-neogeo-launcher version).
  mkdir -p "$STAGING/usr/local/share/fliperos/emulator-versions.d"
  echo "$NGL_VERSION" > "$STAGING/usr/local/share/fliperos/emulator-versions.d/neogeo-launcher"
}
