#!/bin/sh
# O filtro da tela (Setup > Video Setup > Screen filter, os presets do RetroArch
# pelo librashader) nas duas camadas: a do OpenGL (config/fliperos-deflicker.c)
# num Xvfb com o llvmpipe, e a do Vulkan (config/fliperos-vkfps.c) com o
# lavapipe e as camadas de validacao olhando. Os presets de teste
# (tests/shaders): copy (a imagem volta igual, na mesma posicao) e invert (as
# cores invertidas). So com monitor=lcd no fliperos.conf: no tubo, nunca.
#
# Precisa do librashader.so do pacote fliperos-librashader
# (packaging/packages/fliperos-librashader.sh), montado em /lib-shader:
#
#   docker run --rm -v "$PWD:/w:ro" -v DIR_DO_SO:/lib-shader:ro -w /w ubuntu:24.04 sh tools/shader-test.sh
set -eu
export DEBIAN_FRONTEND=noninteractive
lib=${SHADER_LIB:-/lib-shader/librashader.so}
[ -f "$lib" ] || { echo "no librashader.so at $lib"; exit 1; }
apt-get update -qq
apt-get install -y -qq --no-install-recommends gcc libc6-dev pkg-config libdrm-dev libgl-dev libegl-dev \
  libx11-dev libvulkan-dev mesa-vulkan-drivers vulkan-validationlayers libgl1-mesa-dri xvfb > /dev/null
b=/tmp/shader
mkdir -p $b
cp tests/shaders/* $b/
bash config/fliperos-deflicker-build config/fliperos-deflicker.c $b/libfliperos-deflicker.so
bash config/fliperos-deflicker-build config/fliperos-vkfps.c $b/libfliperos-vkfps.so
gcc -O2 -Wall -o $b/deflicker_test tests/deflicker_test.c -lGL -lEGL -lX11 -ldl
gcc -O2 -Wall -o $b/vkfps_test tests/vkfps_test.c -lvulkan -lX11
install -D $b/libfliperos-vkfps.so /usr/local/lib/fliperos/libfliperos-vkfps.so
install -Dm644 config/fliperos-vkfps.json /usr/share/vulkan/implicit_layer.d/fliperos-vkfps.json

Xvfb :9 -screen 0 640x480x24 > /dev/null 2>&1 &
sleep 2
export DISPLAY=:9 LIBGL_ALWAYS_SOFTWARE=1 FLIPEROS_SHADER_LIB=$lib
fail=0
check() {
  # check NOME ESPERADO OBTIDO
  if [ "$2" = "$3" ]; then echo "$1: ok ($3)"; else echo "$1: FAIL: wanted '$2', got '$3'"; fail=1; fi
}
rows() {
  env "$@" $b/deflicker_test $mode 2> $b/gl.log | sed -n 's/^rows: //p'
}

echo "== OpenGL"
printf 'shader_preset=%s/copy.slangp\n' $b > $b/copy
printf 'shader_preset=%s/invert.slangp\n' $b > $b/invert
for mode in "link" "link core" "dlsym core" "egl"; do
  # shellcheck disable=SC2086 # o modo e o contexto, uma palavra cada
  plain=$(rows FLIPEROS_CONF=/dev/null)
  inverted=$(echo "$plain" | awk '{ for (i = 1; i <= NF; i++) printf "%s%d", (i > 1 ? " " : ""), 255 - $i; print "" }')
  pre="LD_PRELOAD=$b/libfliperos-deflicker.so FLIPEROS_CONF=/dev/null"
  # shellcheck disable=SC2086
  check "gl $mode copy" "$plain" "$(rows $pre FLIPEROS_SHADER_FILE=$b/copy)"
  # shellcheck disable=SC2086
  check "gl $mode invert" "$inverted" "$(rows $pre FLIPEROS_SHADER_FILE=$b/invert)"
done
mode=link
plain=$(rows FLIPEROS_CONF=/dev/null)
inverted=$(echo "$plain" | awk '{ for (i = 1; i <= NF; i++) printf "%s%d", (i > 1 ? " " : ""), 255 - $i; print "" }')
# Pelo fliperos.conf: so com monitor=lcd.
printf 'monitor=lcd\nshader_preset=%s/invert.slangp\n' $b > $b/conf
check "gl conf lcd" "$inverted" "$(rows LD_PRELOAD=$b/libfliperos-deflicker.so FLIPEROS_CONF=$b/conf)"
printf 'monitor=generic_15\nshader_preset=%s/invert.slangp\n' $b > $b/conf
check "gl conf tube" "$plain" "$(rows LD_PRELOAD=$b/libfliperos-deflicker.so FLIPEROS_CONF=$b/conf)"
# Um preset que nao existe: o quadro como veio, e o erro no log.
printf 'shader_preset=/nonexistent.slangp\n' > $b/bad
check "gl missing preset" "$plain" "$(rows LD_PRELOAD=$b/libfliperos-deflicker.so FLIPEROS_CONF=/dev/null FLIPEROS_SHADER_FILE=$b/bad)"
grep -m1 "screen filter" $b/gl.log || { echo "gl missing preset: no log line"; fail=1; }
# Sem a biblioteca: o quadro como veio.
check "gl no library" "$plain" "$(rows LD_PRELOAD=$b/libfliperos-deflicker.so FLIPEROS_CONF=/dev/null \
  FLIPEROS_SHADER_FILE=$b/invert FLIPEROS_SHADER_LIB=/nonexistent.so)"

echo "== Vulkan"
vk() {
  # vk NOME CLARA ESCURA VARIAVEIS...
  name=$1 light=$2 dark=$3
  shift 3
  log=$b/vk-$name.log
  if env "$@" FLIPEROS_VK_FPS=1 FLIPEROS_DEFLICKER_QUIET=1 VK_INSTANCE_LAYERS=VK_LAYER_KHRONOS_validation \
    VKFPS_TEST_SOLID=1 $b/vkfps_test "$light" "$dark" > "$log" 2>&1; then
    status=ok
  else
    status=FAIL
    fail=1
  fi
  # O librashader 0.12.1 nao destroi, no libra_vk_filter_chain_free, o layout,
  # os descriptors e os render passes de cada passe do preset (sobram no
  # vkDestroyDevice: poucos objetos por troca de preset). Esses tipos, e so no
  # fim, nao contam; uma imagem ou memoria nossa que sobrar conta.
  errors=$(grep 'Validation Error' "$log" | grep -cvE 'VUID-vkDestroyDevice-device-05137.*VK_OBJECT_TYPE_(DESCRIPTOR_POOL|DESCRIPTOR_SET|DESCRIPTOR_SET_LAYOUT|PIPELINE_LAYOUT|RENDER_PASS);' || true)
  [ "$errors" = 0 ] || { status="FAIL ($errors validation errors)"; fail=1; }
  echo "vk $name: $status: $(grep '^lines' "$log" || tail -1 "$log")"
  [ "$status" = ok ] || grep -E 'Validation Error|^line ' "$log" | grep -vE 'VUID-vkDestroyDevice-device-05137.*VK_OBJECT_TYPE_(DESCRIPTOR_POOL|DESCRIPTOR_SET|DESCRIPTOR_SET_LAYOUT|PIPELINE_LAYOUT|RENDER_PASS);' | head -5 | cut -c1-600
}
vk none 255 255 FLIPEROS_CONF=/dev/null
vk copy 255 255 FLIPEROS_CONF=/dev/null FLIPEROS_SHADER_FILE=$b/copy
vk invert 0 0 FLIPEROS_CONF=/dev/null FLIPEROS_SHADER_FILE=$b/invert
printf 'monitor=lcd\nshader_preset=%s/invert.slangp\n' $b > $b/conf
vk conf-lcd 0 0 FLIPEROS_CONF=$b/conf
printf 'monitor=generic_15\nshader_preset=%s/invert.slangp\n' $b > $b/conf
vk conf-tube 255 255 FLIPEROS_CONF=$b/conf
vk missing 255 255 FLIPEROS_CONF=/dev/null FLIPEROS_SHADER_FILE=$b/bad
exit $fail
