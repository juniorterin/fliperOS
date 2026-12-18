# librashader: os shaders do RetroArch (os presets .slangp dos
# libretro/slang-shaders) fora do RetroArch. As camadas do FliperOS que ficam
# na troca de quadro de todo programa (config/fliperos-deflicker.c no OpenGL,
# config/fliperos-vkfps.c no Vulkan) carregam a biblioteca e passam a imagem
# pronta pelo preset escolhido (Setup > Video Setup > Screen filter, e no
# OSD): os emuladores, o Setup e o frontend, tudo debaixo do mesmo filtro.
# So numa saida de LED/LCD (monitor=lcd no fliperos.conf): no tubo, nunca.
#
# Os presets vao em /usr/local/share/fliperos/shaders (a pasta de molduras,
# bezel, fica de fora: e a maior e precisa de uma tela fixa); os da pessoa,
# em ~/shaders.
#
# Este pacote nao vai na ISO (PKG_OPTIONAL): so quem tem uma tela de LED/LCD o
# usa. O Setup o baixa pronto na primeira vez que a pessoa abre o Screen filter
# (config/fliperos-emulators, tipo package, fora da lista de emuladores); um
# gabinete que o tem sobe de versao pelos updates (updates/packages.list,
# QUANDO "installed").
#
# A tag e fixa: uma tag nova e uma versao nova. O Rust do Ubuntu 24.04 (1.75)
# e velho para ela (pede 1.88): o rustup baixa o estavel so para compilar.

PKG_NAME="fliperos-librashader"
# A tag do librashader (librashader-vX).
PKG_VERSION="0.12.1"
PKG_REVISION="1fliperos1"
PKG_OPTIONAL=1
PKG_SECTION="libs"
PKG_HOMEPAGE="https://github.com/SnowflakePowered/librashader"
PKG_SUMMARY="librashader + RetroArch slang shaders, for FliperOS's screen filter"
PKG_DESCRIPTION="librashader, the RetroArch shader runtime as a library, and the
libretro slang-shaders presets.

FliperOS uses it for the screen filter on an LED or LCD output: the frame of
every program (emulators, Setup, frontend) goes through the chosen RetroArch
preset before it reaches the screen. Never on a CRT."

PKG_BUILD_DEPS="build-essential git ca-certificates curl pkg-config"

PKG_SHLIB_TARGETS="usr/local/lib/fliperos/librashader.so"

# O commit dos slang-shaders (os presets mudam sem tag).
SLANG_COMMIT="master"

pkg_build() {
  local dir=$SRC/librashader slang=$SRC/slang-shaders cargo_home=$SRC/cargo
  git clone -q --depth 1 --branch "librashader-v$PKG_VERSION" \
    https://github.com/SnowflakePowered/librashader "$dir" || return 1
  export CARGO_HOME=$cargo_home RUSTUP_HOME=$SRC/rustup
  curl -sSf https://sh.rustup.rs | sh -s -- -y -q --profile minimal --default-toolchain stable \
    > "$SRC/rustup.log" 2>&1 || { tail -20 "$SRC/rustup.log"; return 1; }
  (cd "$dir" && "$cargo_home/bin/cargo" run -q -p librashader-build-script -- --profile optimized) \
    > "$SRC/build.log" 2>&1 || { tail -40 "$SRC/build.log"; return 1; }
  install -Dm755 "$dir/target/optimized/librashader.so" "$STAGING/usr/local/lib/fliperos/librashader.so"
  install -Dm644 "$dir/include/librashader.h" "$STAGING/usr/local/include/fliperos/librashader.h"
  install -Dm644 "$dir/include/librashader_ld.h" "$STAGING/usr/local/include/fliperos/librashader_ld.h"
  local lic
  for lic in "$dir"/LICENSE*; do
    [[ -f $lic ]] && install -Dm644 "$lic" "$STAGING/usr/local/share/doc/fliperos-librashader/${lic##*/}"
  done

  git clone -q --depth 1 --branch "$SLANG_COMMIT" https://github.com/libretro/slang-shaders "$slang" ||
    return 1
  local out=$STAGING/usr/local/share/fliperos/shaders
  mkdir -p "$out"
  tar -C "$slang" --exclude=.git --exclude=./bezel --exclude=./test -cf - . | tar -C "$out" -xf -
  install -Dm644 "$slang/README.md" "$STAGING/usr/local/share/doc/fliperos-librashader/slang-shaders.README.md"
}
