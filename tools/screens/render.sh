#!/bin/sh
# O catalogo das telas (docs/screens): cada estado do frontend, do Matchmaker,
# das telas de demonstracao do Setup e de cada tela de verdade do Setup
# (screen_*), desenhado pelos programas de verdade com dados de mentira, em
# cada condicao de tela (CONDITIONS abaixo, a mesma lista do index.py). Um PNG
# por estado, na tela logica (1x), e o docs/screens/README.md com todos.
#
#   docker build -t fliperos-guitest -f tools/Dockerfile.guitest tools
#   sh tools/screens/render.sh               (todas as condicoes)
#   sh tools/screens/render.sh 480x270       (so uma)
#
# Uma tela, um modo, um dialogo ou um componente novo entra no gerador dele
# (tools/screens/frontend-states.py, tools/matchmaker/shots.py,
# tools/gui-shots.sh; as screen_* entram sozinhas, tools/screens/setup-screens.sh)
# e o catalogo e refeito no mesmo commit (tests/test_build.py,
# ScreenCatalogTests). Dentro do container (SCREENS_IN=1) desenha; fora, chama
# o Docker.
set -eu

if [ "${SCREENS_IN:-0}" != 1 ]; then
  cd "$(dirname "$0")/../.."
  # pwd -W: o caminho do Windows no Git Bash (o Docker Desktop nao entende /c/...).
  root=$(pwd -W 2> /dev/null || pwd)
  MSYS_NO_PATHCONV=1 exec docker run --rm -e SCREENS_IN=1 -e SDL_VIDEODRIVER=dummy -e SDL_AUDIODRIVER=dummy \
    -v "$root:/w" -w /w fliperos-guitest sh tools/screens/render.sh "$@"
fi

# condicao:FLIPEROS_GUI_SCREEN:orientacao (o tubo em pe e 240x320: a tela
# logica gira, o tamanho forcado nao vale).
CONDITIONS="320x240:crt:horizontal 240x320:crt:vertical-cw 426x240:426x240:horizontal 480x270:480x270:horizontal 640x270:640x270:horizontal"
docs=docs/screens
tmp=$(mktemp -d)
# Os snaps e logos de verdade dos jogos (sh tools/screens/cabinet-art.sh IP,
# copiados das midias de um gabinete); sem eles, o chiado de "sem imagem".
art=""
if ls .shots/screens-art/snap_*.png > /dev/null 2>&1; then
  art=$(pwd)/.shots/screens-art
else
  echo "(sem .shots/screens-art: os jogos sem imagem; tools/screens/cabinet-art.sh)"
fi
export SCREENS_ART=$art
for cond in $CONDITIONS; do
  name=${cond%%:*} rest=${cond#*:}
  screen=${rest%%:*} orient=${rest#*:}
  if [ $# -gt 0 ] && [ "$1" != "$name" ]; then continue; fi
  export FLIPEROS_GUI_SCREEN=$screen FLIPEROS_GUI_ORIENTATION=$orient FLIPEROS_FE_ORIENTATION=$orient
  for prog in frontend matchmaker setup setup-real; do
    rm -rf "${docs:?}/$prog/$name"
  done
  mkdir -p "$docs/frontend/$name" "$docs/setup/$name"
  echo "== $name: frontend"
  python3 tools/screens/frontend-states.py "$docs/frontend/$name" > "$tmp/fe.log" 2>&1 ||
    { cat "$tmp/fe.log"; exit 1; }
  echo "== $name: matchmaker"
  mkdir -p "$docs/matchmaker/$name"
  # (so os estados: os quadros das animacoes ficam nas subpastas, fora do catalogo)
  # shellcheck disable=SC2086 # sem a arte, nenhum argumento
  SHOTS_SCALE=1 python3 tools/matchmaker/shots.py "$tmp/mm-$name" $art > "$tmp/mm.log" 2>&1 ||
    { cat "$tmp/mm.log"; exit 1; }
  cp "$tmp/mm-$name"/*.png "$docs/matchmaker/$name/"
  echo "== $name: setup (demonstracoes)"
  FLIPEROS_SHOT_LOGICAL=1 GUI_SHOTS_IN=1 GUI_SHOTS_DIR="$docs/setup/$name" \
    sh tools/gui-shots.sh > "$tmp/setup.log" 2>&1 || { cat "$tmp/setup.log"; exit 1; }
  echo "== $name: setup (telas de verdade)"
  sh tools/screens/setup-screens.sh "$docs/setup-real/$name"
done
rm -rf "$tmp"
python3 tools/screens/index.py "$docs"
echo "catalogo em $docs/README.md"
