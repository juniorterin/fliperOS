#!/bin/bash
# Copias de ate ~9,4 MiB dos videos para enviar pelo YouTube Studio com o
# Claude in Chrome (o file_upload dele aceita no maximo 10,4 MB por vez).
# Duas passagens de x264 no bitrate que cabe, com o SSIM contra o original
# (acima de 0,99 nao se ve diferenca). Saem em .shots/video/upload/small.
#
#   docker run --rm -v "$PWD/.shots/video/upload:/u" -v "$PWD/tools/video:/t:ro" \
#     fliperos-video bash /t/upload_small.sh 05-audio-wifi 05-audio-wifi-short
#
# Os nomes sao os .mp4 de .shots/video/upload, sem a extensao.
set -e
mkdir -p /u/small
cd /u
for f in "$@"; do
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f.mp4")
  kb=$(python3 -c "print(int(9.4*8*1024*1024/$d/1000 - 128 - 20))")
  ffmpeg -v error -y -i "$f.mp4" -c:v libx264 -preset slower -b:v "${kb}k" -pass 1 -passlogfile "/tmp/p$f" -an -f null /dev/null
  ffmpeg -v error -y -i "$f.mp4" -c:v libx264 -preset slower -b:v "${kb}k" -pass 2 -passlogfile "/tmp/p$f" \
    -profile:v high -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart "small/$f.mp4"
  s=$(ffmpeg -i "small/$f.mp4" -i "$f.mp4" -lavfi ssim -f null - 2>&1 | grep -o "All:[0-9.]*")
  echo "$f ${kb}k $(stat -c %s "small/$f.mp4") $s"
done
