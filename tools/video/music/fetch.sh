#!/bin/bash
# As musicas da serie do YouTube (tools/video/episodes, "music"): todas de uso
# livre, so pedem o credito (CC BY) ou nem isso (CC0). Os MP3 nao vao para o
# git: este script baixa de novo e escreve o credits.tsv, de onde o episode.py
# tira a linha "Music / Musica" da descricao.
#   bash tools/video/music/fetch.sh
# Generos: liquid drum and bass, vaporwave, vocaloid e chiptune.
set -e
cd "$(dirname "$0")"
O=https://opengameart.org/sites/default/files
P=https://opengameart.org/content
F=https://files.freemusicarchive.org/storage-freemusicarchive-org/music/WFMU/BoxCat_Games/Nameless_The_Hackers_RPG_Soundtrack
FP=https://freemusicarchive.org/music/BoxCat_Games/Nameless_the_Hackers_RPG_Soundtrack/
: > credits.tsv
while IFS='|' read -r name url credit; do
  [ -z "$name" ] && continue
  if [ ! -s "$name" ]; then
    case "$url" in
      *.wav) curl -sfL -m 300 -o tmp.wav "$url"
             ffmpeg -v error -y -i tmp.wav -c:a libmp3lame -b:a 192k "$name"; rm -f tmp.wav;;
      *)     curl -sfL -m 300 -o "$name" "$url";;
    esac
  fi
  printf '%s\t%s\n' "$name" "$credit" >> credits.tsv
  echo "ok  $name"
done <<EOF
Of Far Different Nature - 1 Minute DnB.mp3|$O/Of%20Far%20Different%20Nature%20-%201%20Minute%20DnB%20%28CC-BY%29.mp3|"1 Minute DnB" by Of Far Different Nature (OpenGameArt), CC BY 4.0: $P/1-minute-dnb
Of Far Different Nature - Another Step Back.mp3|$O/Of%20Far%20Different%20Nature%20-%20Another%20Step%20Back%20%28CC-BY%29.mp3|"Another Step Back" by Of Far Different Nature (OpenGameArt), CC BY 4.0: $P/another-step-back
Joth - Black Diamond.mp3|$O/Black%20Diamond.mp3|"Black Diamond" by Joth (OpenGameArt), CC0: $P/black-diamond
1thermidor226 - c star algebra.mp3|$O/cstaralgebra.mp3|"c* algebra" by 1thermidor226 (autumncheney, OpenGameArt), CC BY 3.0: $P/1thermidor226-c-algebra
vandalorum - soft gurl.mp3|$O/04%20soft%20gurl.mp3|"soft gurl" by vandalorum (OpenGameArt), CC BY 4.0: $P/experimental-synth-beats
vandalorum - idea.mp3|$O/02%20idea.mp3|"idea" by vandalorum (OpenGameArt), CC BY 4.0: $P/experimental-synth-beats
Chance de la Soul - Nananeigh.mp3|$O/nananeigh.wav|"Nananeigh" by Chance de la Soul (OpenGameArt), CC BY 4.0: $P/nananeigh
Chance de la Soul - The Tuna.mp3|$O/the_tuna.wav|"The Tuna" by Chance de la Soul (OpenGameArt), CC BY 4.0: $P/the-tuna
BoxCat Games - Mission.mp3|$F/BoxCat_Games_-_19_-_Mission.mp3|"Mission" by BoxCat Games (Free Music Archive), CC BY 3.0: $FP
BoxCat Games - Tricks.mp3|$F/BoxCat_Games_-_24_-_Tricks.mp3|"Tricks" by BoxCat Games (Free Music Archive), CC BY 3.0: $FP
BoxCat Games - Rolling.mp3|$F/BoxCat_Games_-_13_-_Rolling.mp3|"Rolling" by BoxCat Games (Free Music Archive), CC BY 3.0: $FP
EOF
