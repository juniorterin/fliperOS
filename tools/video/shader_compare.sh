#!/bin/sh
# Folha de comparacao dos shaders de CRT do RetroArch (slang-shaders, pelo
# librashader-cli em Vulkan por software): um quadro do Setup e um do
# frontend por cada preset, em .shots/video/shaders.
#
#   docker run ... fliperos-shaders sh /t/shader_compare.sh   (render.sh shaders)
set -e
OUT=/v/shaders
mkdir -p "$OUT"
# 320x240, como o tubo: o Setup e um jogo do frontend.
ffmpeg -v error -y -ss 24 -i /v/clips/s1_install.mkv -frames:v 1 -s 320x240 "$OUT/src-setup.png"
ffmpeg -v error -y -ss 20 -i /v/clips/s5_frontend.mkv -frames:v 1 -s 320x240 "$OUT/src-frontend.png"

PRESETS=${PRESETS:-"crt/crt-guest-advanced crt/crt-guest-advanced-ntsc crt/crt-royale crt/crt-geom crt/crt-hyllian crt/crt-easymode crt/crt-lottes crt/crt-aperture"}
for p in $PRESETS; do
  name=$(basename "$p")
  for src in setup frontend; do
    # wgpu: o runtime vulkan do librashader-cli ignora o -d e sai no tamanho da fonte.
    if librashader-cli render -r wgpu -p "/shaders/$p.slangp" -i "$OUT/src-$src.png" \
      -d 1440x1080 -f 3 -o "$OUT/$name-$src.png" > "$OUT/$name.log" 2>&1; then
      echo "ok   $name $src"
    else
      echo "FAIL $name $src: $(tail -2 "$OUT/$name.log" | tr '\n' ' ')"
    fi
  done
done
