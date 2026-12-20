#!/bin/sh
# O filtro de flicker da camada do Vulkan (config/fliperos-vkfps.c) num Xvfb com
# o lavapipe: confere os tipos contra os cabecalhos de verdade, os shaders contra
# a fonte, e as listras de uma linha em cada nivel, com as camadas de validacao
# do Vulkan olhando. Roda num Ubuntu 24.04:
#
#   docker run --rm -v "$PWD:/w:ro" -w /w ubuntu:24.04 sh tools/vkfps-test.sh
#
# Com ARCH=i386, tudo em 32 bits (a camada dos jogos do Wine em DXVK): o
# programa de teste, o lavapipe e as camadas de validacao de 32 bits, e a
# camada pelo manifesto dela (config/fliperos-vkfps-i386.json).
#
# Grava a biblioteca em /out se a pasta existir (para levar ao gabinete).
set -eu
export DEBIAN_FRONTEND=noninteractive
arch=${ARCH:-}
q=""
m=""
if [ "$arch" = i386 ]; then
  dpkg --add-architecture i386
  q=:i386
  m=-m32
fi
apt-get update -qq
apt-get install -y -qq --no-install-recommends gcc libc6-dev pkg-config libdrm-dev libvulkan-dev libx11-dev \
  mesa-vulkan-drivers vulkan-validationlayers glslang-tools xvfb python3 > /dev/null
if [ "$arch" = i386 ]; then
  # As camadas de validacao nao tem i386 no Ubuntu: em 32 bits, so as listras.
  apt-get install -y -qq --no-install-recommends gcc-multilib libdrm-dev:i386 libvulkan-dev:i386 libx11-dev:i386 \
    mesa-vulkan-drivers:i386 > /dev/null
  export PKG_CONFIG_LIBDIR=/usr/lib/i386-linux-gnu/pkgconfig:/usr/share/pkgconfig
fi
b=/tmp/vkfps
mkdir -p $b

echo "== os tipos contra vulkan_core.h ${arch:-x86_64}"
# shellcheck disable=SC2046 # as opcoes do pkg-config, uma por palavra
gcc $m -O0 -Wall -fsyntax-only -DFLIPEROS_VK_CHECK $(pkg-config --cflags libdrm) config/fliperos-vkfps.c

echo "== os shaders contra a fonte"
python3 - config/fliperos-vkfps.c $b <<'PY'
import re, subprocess, sys
source, out = sys.argv[1:3]
text = open(source).read()
comment = text[text.index(' * #version 450'):text.index(' */\nstatic const uint32_t vert_spv')]
lines = [re.sub(r'^ \* ?', '', line) for line in comment.splitlines()]
glsl = '\n'.join(lines).split('\n--\n')
for name, stage, src in (('vert', 'vert', glsl[0]), ('frag', 'frag', glsl[1]), ('osd', 'frag', glsl[2])):
    path = '%s/%s.%s' % (out, name, stage)
    open(path, 'w').write(src + '\n')
    subprocess.run(['glslangValidator', '-V', '--quiet', '-o', path + '.spv', path], check=True)
    built = open(path + '.spv', 'rb').read()
    words = [int.from_bytes(built[i:i + 4], 'little') for i in range(0, len(built), 4)]
    m = re.search(r'static const uint32_t %s_spv\[\] = \{(.*?)\};' % name, text, re.S)
    mine = [int(w, 16) for w in re.findall(r'0x[0-9a-fA-F]+', m.group(1))]
    # O gerador (a palavra 2) muda de versao para versao do glslang.
    words[2] = mine[2]
    assert words == mine, '%s: SPIR-V differs from the source' % name
    print(name, len(mine), 'words ok')
PY

# shellcheck disable=SC2086 # sem ARCH, nenhum argumento
bash config/fliperos-deflicker-build config/fliperos-vkfps.c $b/libfliperos-vkfps.so $arch
[ -d /out ] && cp $b/libfliperos-vkfps.so /out/
# shellcheck disable=SC2086
gcc $m -O2 -Wall -o $b/vkfps_test tests/vkfps_test.c -lvulkan -lX11

# A camada instalada como na imagem (as duas manifestas: cada carregador pega a
# da sua arquitetura).
if [ "$arch" = i386 ]; then
  install -D $b/libfliperos-vkfps.so /usr/local/lib/fliperos/i386/libfliperos-vkfps.so
else
  install -D $b/libfliperos-vkfps.so /usr/local/lib/fliperos/libfliperos-vkfps.so
fi
install -Dm644 config/fliperos-vkfps.json /usr/share/vulkan/implicit_layer.d/fliperos-vkfps.json
install -Dm644 config/fliperos-vkfps-i386.json /usr/share/vulkan/implicit_layer.d/fliperos-vkfps-i386.json

Xvfb :9 -screen 0 640x480x24 > /dev/null 2>&1 &
sleep 2
export DISPLAY=:9 FLIPEROS_DEFLICKER_QUIET=1 FLIPEROS_CONF=/nonexistent
fail=0
run() {
  # run NOME CLARA ESCURA VARIAVEIS...
  name=$1 light=$2 dark=$3
  shift 3
  log=$b/$name.log
  validation=VK_INSTANCE_LAYERS=VK_LAYER_KHRONOS_validation
  [ "$arch" = i386 ] && validation=VK_INSTANCE_LAYERS=
  if env "$@" VK_LOADER_LAYERS_DISABLE= $validation $b/vkfps_test "$light" "$dark" > "$log" 2>&1; then
    status=ok
  else
    status=FAIL
    fail=1
  fi
  errors=$(grep -c 'Validation Error' "$log" || true)
  [ "$errors" = 0 ] || { status="FAIL ($errors validation errors)"; fail=1; }
  echo "$name: $status: $(grep '^lines' "$log" || tail -1 "$log")"
  [ "$status" = ok ] || grep -m5 -E 'Validation Error|^line ' "$log" | cut -c1-500
}
# Sem a camada, e com ela e sem modo entrelacado: nada muda.
run sem-camada 255 0
run sem-entrelacado 255 0 FLIPEROS_VK_FPS=1
run off 255 0 FLIPEROS_VK_FPS=1 FLIPEROS_DEFLICKER_FORCE=1 FLIPEROS_DEFLICKER=off
# Linha clara em cima de escura e vice-versa: os pesos de cada nivel.
run medium 127 127 FLIPEROS_VK_FPS=1 FLIPEROS_DEFLICKER_FORCE=1 FLIPEROS_DEFLICKER_DEBUG=1
run light 178 76 FLIPEROS_VK_FPS=1 FLIPEROS_DEFLICKER_FORCE=1 FLIPEROS_DEFLICKER=light
run strong 86 168 FLIPEROS_VK_FPS=1 FLIPEROS_DEFLICKER_FORCE=1 FLIPEROS_DEFLICKER=strong
# O nivel do programa no fliperos.conf, e o FPS com a coluna do filtro.
printf 'deflicker=off\ndeflicker_vkfps_test=light\n' > $b/conf
run conf 178 76 FLIPEROS_VK_FPS=1 FLIPEROS_DEFLICKER_FORCE=1 FLIPEROS_CONF=$b/conf FLIPEROS_FPS_FILE=$b/fps
echo "fps: $(cat $b/fps 2> /dev/null || echo none)"
case $(cat $b/fps 2> /dev/null) in
  *" vkfps_test - 1 "*) ;;
  *) echo "FPS line without the filter column"; fail=1 ;;
esac
# A saturacao por software (a placa sem CTM), mesmo sem modo entrelacado: o
# vermelho sem saturacao vira o cinza da luminancia dele (0.213 = 54).
printf 'color_ctm=sw\ncolor_saturation=0\ndeflicker=off\n' > $b/conf
run saturacao 54 0 FLIPEROS_VK_FPS=1 FLIPEROS_CONF=$b/conf VKFPS_TEST_RED=1
# As scanlines num quadro todo branco: 2 linhas da tela por linha do jogo, a de
# baixo de cada par (as impares) escura; com o brilho de 120%, 153. Pelo
# fliperos.conf so com frequency=31k; o automatico nao as poe em 240 linhas.
printf 'scanlines_height=2\nscanlines_brightness=100\n' > $b/scan
run scanlines 255 127 FLIPEROS_VK_FPS=1 VKFPS_TEST_SOLID=1 FLIPEROS_SCANLINES_FILE=$b/scan
printf 'scanlines_height=2\nscanlines_strength=50\nscanlines_brightness=120\n' > $b/scan
run scanlines-brilho 255 153 FLIPEROS_VK_FPS=1 VKFPS_TEST_SOLID=1 FLIPEROS_SCANLINES_FILE=$b/scan
printf 'scanlines=on\nfrequency=31k\nscanlines_height=2\nscanlines_strength=100\nscanlines_brightness=100\n' > $b/conf
run scanlines-conf 255 0 FLIPEROS_VK_FPS=1 VKFPS_TEST_SOLID=1 FLIPEROS_CONF=$b/conf
printf 'scanlines=on\nfrequency=15k\nscanlines_height=2\n' > $b/conf
run scanlines-15k 255 255 FLIPEROS_VK_FPS=1 VKFPS_TEST_SOLID=1 FLIPEROS_CONF=$b/conf
printf 'scanlines=on\nfrequency=31k\n' > $b/conf
run scanlines-240 255 255 FLIPEROS_VK_FPS=1 VKFPS_TEST_SOLID=1 FLIPEROS_CONF=$b/conf
# A OSD (config/fliperos-osd): a imagem do arquivo por cima do quadro, sem filtro
# e com ele. A metade de cima do arquivo e verde opaca, a de baixo transparente:
# em cima, o verde; embaixo, as listras como estavam.
python3 -c "
import struct, sys
rows = bytes((0, 255, 0, 255)) * 640 * 240 + bytes(4) * 640 * 240
open('$b/osd', 'wb').write(struct.pack('<5I', 0x44534f46, 2, 1, 640, 480) + rows)"
run osd 255 0 FLIPEROS_VK_FPS=1 FLIPEROS_OSD_FILE=$b/osd VKFPS_TEST_OSD=1
run osd-medium 127 127 FLIPEROS_VK_FPS=1 FLIPEROS_OSD_FILE=$b/osd VKFPS_TEST_OSD=1 FLIPEROS_DEFLICKER_FORCE=1
# Com o aviso de fechar, nada e desenhado.
python3 -c "
d = bytearray(open('$b/osd', 'rb').read())
d[8] = 0
open('$b/osd', 'wb').write(d)"
run osd-fechada 255 0 FLIPEROS_VK_FPS=1 FLIPEROS_OSD_FILE=$b/osd
# O flash da pistola de luz: o gatilho apertado (BTN_LEFT=1 num arquivo no lugar
# da pistola) com gun_flash=hold deixa toda linha clara ate o ultimo quadro; com
# off, as listras como estavam (o pulse dura dois quadros, o teste olha o 45o).
# O input_event de 32 bits tem o tempo em dois campos de 4 bytes.
ev=llHHi
[ "$arch" = i386 ] && ev==iiHHi
python3 -c "
import struct
open('$b/gun', 'wb').write(struct.pack('$ev', 0, 0, 1, 0x110, 1) + struct.pack('$ev', 0, 0, 0, 0, 0))"
printf 'gun_flash=hold\n' > $b/conf
run flash 255 255 FLIPEROS_VK_FPS=1 FLIPEROS_CONF=$b/conf FLIPEROS_GUN_DEVICES=$b/gun
printf 'gun_flash=off\n' > $b/conf
run flash-off 255 0 FLIPEROS_VK_FPS=1 FLIPEROS_CONF=$b/conf FLIPEROS_GUN_DEVICES=$b/gun
exit $fail
