#!/bin/sh
# A arte de verdade para o catalogo das telas (tools/screens/render.sh): o snap
# e o logo de cada jogo da biblioteca de mentira (GAMES em
# tools/matchmaker/shots.py), copiados das midias de um gabinete (~/media/snap
# e ~/media/logo, so leitura) para .shots/screens-art, com os nomes que o
# shots.py le (snap_<sistema>_<set>.png, logo_<sistema>_<set>.png). A pasta
# fica fora do repositorio; com ela, o render.sh desenha os prints com as
# imagens dos jogos em vez do chiado de "sem imagem".
#
#   sh tools/screens/cabinet-art.sh IP
#   SSH="plink -batch -pw SENHA" sh tools/screens/cabinet-art.sh IP   (Windows)
set -eu
ip=${1:?uso: cabinet-art.sh IP}
cd "$(dirname "$0")/../.."
out=.shots/screens-art
mkdir -p "$out"
# Os sistemas e os sets do GAMES (sistema set, um por linha).
# O python (no Windows o "python3" pode ser o atalho da loja: o "py -3").
py=python3
python3 -c '' 2> /dev/null || py="py -3"
# shellcheck disable=SC2086 # "py -3" sao duas palavras
list=$($py -c '
import ast
src = open("tools/matchmaker/shots.py", encoding="utf-8").read()
i = src.index("GAMES = {")
games = ast.literal_eval(src[i + 8:src.index("\n}\n", i) + 2])
for system, rows in games.items():
    for row in rows:
        print(system.split("/")[-1], row[5] if len(row) > 5 else row[0])
')
files=$(printf '%s\n' "$list" | sort -u | awk '{ for (k = 1; k <= 2; k++) printf "media/%s/%s/%s.png ", (k == 1 ? "snap" : "logo"), $1, $2 }')
# Um tar so, no gabinete (o que nao existir la fica de fora).
# shellcheck disable=SC2086 # o comando do ssh pode ter argumentos (plink -batch -pw)
${SSH:-ssh} "fliperos@$ip" "cd ~ && for f in $files; do [ -f \"\$f\" ] && echo \"\$f\"; done | tar cf - -T -" |
  tar xf - -C "$out"
n=0
for f in "$out"/media/snap/*/*.png "$out"/media/logo/*/*.png; do
  [ -f "$f" ] || continue
  kind=$(basename "$(dirname "$(dirname "$f")")") system=$(basename "$(dirname "$f")")
  mv "$f" "$out/${kind}_${system}_$(basename "$f")"
  n=$((n + 1))
done
rm -rf "$out/media"
echo "$n imagens em $out"
