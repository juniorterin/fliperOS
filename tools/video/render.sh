#!/bin/sh
# O video de apresentacao do FliperOS (tools/video/README.md): grava as cenas
# e monta o video, tudo em Docker. A saida fica em .shots/video/out.
#
#   sh tools/video/render.sh images              as imagens Docker
#   sh tools/video/render.sh library IP          a biblioteca de amostra, do gabinete
#   sh tools/video/render.sh scenes [CENA]       as cenas do CRT (todas ou uma)
#   sh tools/video/render.sh web IP              o painel no tablet e o tubo (abre o SF2!)
#   sh tools/video/render.sh webtab NN IP        o painel no PC (DEVICE=phone: celular; TUBE=1: e o tubo), de tools/video/web/epNN.py
#   sh tools/video/render.sh gifs [CENA]         as animacoes do site que nao sao o painel
#   sh tools/video/render.sh gifs-live IP        as animacoes do painel com o SF2 (abre o SF2!)
#   sh tools/video/render.sh transitions         a troca de romlist em cada animacao, a 60 qps
#   sh tools/video/render.sh media               a midia fisica (discos e OSCR) para a pagina do site
#   sh tools/video/render.sh media-clips         as mesmas cenas em clipes sem perda (clips/media-*.mkv)
#   sh tools/video/render.sh compose [TRECHO]    o video final (ou so um trecho)
#   sh tools/video/render.sh all IP              tudo, em ordem
#
# A serie do YouTube (um video curto por feature, tools/video/episodes):
#   sh tools/video/render.sh episode NN          o episodio NN: 16:9, Short, thumb e descricao
#   sh tools/video/render.sh thumb NN            so a thumbnail e a descricao do NN
#   sh tools/video/render.sh thumbs              a folha de contato das thumbnails
#   sh tools/video/render.sh channel             a arte do canal (banner, avatar, marca d'agua)
#   sh tools/video/render.sh youtube-login       entra na conta do canal (uma vez, publish.py)
#   sh tools/video/render.sh publish NN          envia o episodio NN ao canal (PRIVACY=private...)
#
# FLIPEROS_USER e FLIPEROS_PASSWORD: o login do gabinete (fliperos/fliperos).
set -eu
cd "$(dirname "$0")/../.."
export MSYS_NO_PATHCONV=1
# pwd -W: o caminho do Windows no Git Bash (o Docker Desktop nao entende /c/...).
root=$(pwd -W 2> /dev/null || pwd)
work=.shots/video
mkdir -p "$work/clips" "$work/web" "$work/out"
w=$(cd "$work" && (pwd -W 2> /dev/null || pwd))
step=${1:-help}
arg=${2:-}
user=${FLIPEROS_USER:-fliperos}
pass=${FLIPEROS_PASSWORD:-fliperos}
opts="-o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=error"

run() {
  docker run --rm -v "$root:/repo:ro" -v "$root/fliperos-setup/gui:/g:ro" -v "$root/config:/config:ro" \
    -v "$root/tools/video:/t:ro" -v "$w:/v" "$@"
}

# cab "COMANDO": roda no gabinete, pelo ssh do container.
cab() {
  run fliperos-video sshpass -p "$pass" ssh $opts "$user@$cabinet" "$1"
}

need_cabinet() {
  cabinet=$arg
  [ -n "$cabinet" ] || { echo "Usage: render.sh $step CABINET_IP" >&2; exit 2; }
}

images() {
  docker build -q -t fliperos-guitest -f tools/Dockerfile.guitest tools
  docker build -q -t fliperos-shaders -f tools/video/Dockerfile.shaders tools/video
  docker build -q -t fliperos-video tools/video
  docker build -q -t fliperos-video-web -f tools/video/Dockerfile.web tools/video
}

# A biblioteca do frontend: jogos conhecidos com toda a midia (tela, capa,
# logo, marquee, video e informacao), copiados do gabinete.
library() {
  need_cabinet
  run fliperos-video sh -c "sshpass -p '$pass' scp $opts /t/pick.py /t/export.py '$user@$cabinet:/tmp/' &&
    sshpass -p '$pass' ssh $opts '$user@$cabinet' 'python3 /tmp/pick.py > /tmp/pick.txt && python3 /tmp/export.py' &&
    sshpass -p '$pass' scp $opts '$user@$cabinet:/tmp/demo.tar' /v/demo.tar"
}

# As cenas: as do Setup (def script) em tempo virtual, as do frontend
# (TIMELINE) em tempo real, com os videos dos jogos.
scenes() {
  for scene in tools/video/scenes/*.py; do
    name=$(basename "$scene" .py)
    [ -z "$arg" ] || [ "$arg" = "$name" ] || continue
    echo "== $name"
    if grep -q '^TIMELINE' "$scene"; then
      [ -f "$work/demo.tar" ] || { echo "No $work/demo.tar: run 'render.sh library IP' first." >&2; exit 1; }
      run fliperos-video bash /t/rig.sh /t/fe_rec.py "/v/clips/$name.mkv" "/t/scenes/$name.py"
    else
      run fliperos-video python3 /t/gui_rec.py "/v/clips/$name.mkv" "/t/scenes/$name.py"
    fi
  done
}

# O painel web no tablet e, ao mesmo tempo, a tela do gabinete (o go2rtc do
# painel, gravado no proprio gabinete). Abre o Street Fighter II no gabinete,
# mexe na saturacao (e volta ao valor de antes) e fecha o jogo.
web() {
  need_cabinet
  cab "rm -f /tmp/tube.mkv; nohup ffmpeg -nostdin -loglevel error -rtsp_transport tcp \
    -i rtsp://127.0.0.1:8554/cabinet60 -t 190 -an -c copy -y /tmp/tube.mkv > /tmp/tube.log 2>&1 < /dev/null &"
  sleep 2
  rm -rf "$work/web"
  mkdir -p "$work/web"
  run --shm-size=2g fliperos-video-web python3 /t/web_rec.py "http://$cabinet:8081" /v/web
  echo "Waiting for the tube recording to end..."
  # ([r]tsp: o shell que roda o pgrep nao se acha na propria linha.)
  while cab "pgrep -f '[r]tsp://127.0.0.1:8554/cabinet60 -t 190' > /dev/null"; do sleep 5; done
  run fliperos-video sshpass -p "$pass" scp $opts "$user@$cabinet:/tmp/tube.mkv" /v/clips/tube.mkv
  run fliperos-video python3 /t/sync.py
}

# As animacoes do site (website/public/screenshots/anim) que o frontend de
# verdade grava sozinho: uma cena por arquivo de tools/video/gifs, no mesmo
# formato das cenas do video (TIMELINE), e a saida em .shots/video/gifs.
gifs() {
  mkdir -p "$work/gifs"
  for scene in tools/video/gifs/*.py; do
    name=$(basename "$scene" .py)
    [ -z "$arg" ] || [ "$arg" = "$name" ] || continue
    echo "== $name"
    if grep -q '^def script' "$scene"; then
      # As do Setup (def script): gui_rec.py, a 50 quadros por segundo (o zoom do Setup dura 0,3 s).
      run -e GUI_REC_FPS=50 fliperos-video python3 /t/gui_rec.py "/v/gifs/$name.mkv" "/t/gifs/$name.py"
    else
      [ -f "$work/demo.tar" ] || { echo "No $work/demo.tar: run 'render.sh library IP' first." >&2; exit 1; }
      run fliperos-video bash /t/rig.sh /t/fe_rec.py "/v/gifs/$name.mkv" "/t/gifs/$name.py"
    fi
  done
}

# O painel web no desktop, com o Street Fighter II rodando e os botoes sendo
# apertados (controles virtuais, vpad.py): as animacoes do site em
# .shots/video/gifs/web-*.webp. Mexe no gabinete: abre o SF2 (fecha no fim) e
# solta os dois Xbox 360 do driver enquanto grava; sempre os religa.
gifs_live() {
  need_cabinet
  sudo_cab() { cab "echo '$pass' | sudo -S -p '' bash /tmp/pads.sh $1"; }
  run fliperos-video sshpass -p "$pass" scp $opts /t/vpad.py /t/pads.sh "$user@$cabinet:/tmp/"
  trap 'sudo_cab bind' EXIT
  sudo_cab unbind
  rm -rf "$work/webgifs"
  mkdir -p "$work/webgifs" "$work/gifs"
  # STOP_AT=marca e SKIP_PLAY=1 (o jogo ja aberto) servem para ensaiar.
  run --shm-size=2g -e FLIPEROS_USER="$user" -e FLIPEROS_PASSWORD="$pass" -e STOP_AT="${STOP_AT:-}" -e SKIP_PLAY="${SKIP_PLAY:-}" \
    fliperos-video-web \
    python3 /t/web_gifs.py "http://$cabinet:8081" /v/webgifs "$cabinet" || echo "the recording failed" >&2
  sudo_cab bind
  trap - EXIT
  run fliperos-video python3 /t/web_gifs_cut.py /v/webgifs /v/gifs
}

# A troca de romlist em cada animacao de cada modo, a 60 quadros por segundo:
# .shots/video/transitions (um MP4 por animacao e o all.mp4 com todas).
transitions() {
  [ -f "$work/demo.tar" ] || { echo "No $work/demo.tar: run 'render.sh library IP' first." >&2; exit 1; }
  rm -rf "$work/transitions"
  run fliperos-video bash /t/rig.sh /t/fe_transitions.py /v/transitions
  ls -la "$work/transitions"
}

# A midia fisica do frontend (fe_media.py: drives, discos e OSCR de mentira):
# um WebP animado por cena em website/public/screenshots/anim/media-*.webp.
media() {
  [ -f "$work/demo.tar" ] || { echo "No $work/demo.tar: run 'render.sh library IP' first." >&2; exit 1; }
  rm -rf "$work/media-anim"
  run fliperos-video bash /t/rig.sh /t/fe_media.py /v/media-anim
  cp "$work"/media-anim/media-*.webp website/public/screenshots/anim/
  ls -la website/public/screenshots/anim/media-*.webp
}

# media_clips: as cenas do media() em ffv1 para a serie (episodes/25_midia.py).
media_clips() {
  [ -f "$work/demo.tar" ] || { echo "No $work/demo.tar: run 'render.sh library IP' first." >&2; exit 1; }
  run -e FE_MEDIA_CLIP=1 fliperos-video bash /t/rig.sh /t/fe_media.py /v/clips
  ls -la "$work"/clips/media-*.mkv
}

compose() {
  run -e ONLY="$arg" fliperos-video python3 /t/compose.py
  [ -n "$arg" ] || ls -la "$work/out/"fliperos-apresentacao*
}


# Um episodio do painel web no celular (tools/video/web/epNN.py): o
# navegador chega ao painel por um tunel ssh no localhost do container, e os
# quadros viram .shots/video/clips/epNN_web.mkv (web_clip.py, com as marcas
# do roteiro em epNN_web.marks). TUBE=1 grava junto o tubo (o go2rtc, no
# proprio gabinete, com a hora real do primeiro quadro) e o web_clip.py o
# alinha ao celular em clips/epNN_tube.mkv, pela diferenca de relogio entre o
# container e o gabinete (clock.txt).
webtab() {
  need_episode
  cabinet=${3:-}
  [ -n "$cabinet" ] || { echo "Usage: render.sh webtab NN CABINET_IP" >&2; exit 2; }
  nn=$(printf '%02d' "$arg")
  rm -rf "$work/webtab/$nn"
  mkdir -p "$work/webtab/$nn"
  if [ "${TUBE:-0}" = 1 ]; then
    cab "rm -f /tmp/webtube.mkv; nohup ffmpeg -nostdin -hide_banner -rtsp_transport tcp -use_wallclock_as_timestamps 1 \
      -i rtsp://127.0.0.1:8554/cabinet60 -t 600 -c copy -y /tmp/webtube.mkv > /tmp/webtube.log 2>&1 < /dev/null &"
    sleep 3
  fi
  # O navegador do PC (1280x800, layout de desktop); DEVICE=phone grava num
  # celular (412x892: abaixo de 760 px o painel tem o layout de celular).
  if [ "${DEVICE:-pc}" = phone ]; then
    size="-e WEB_W=${WEB_W:-412} -e WEB_H=${WEB_H:-892}"
  else
    size="-e WEB_W=${WEB_W:-1280} -e WEB_H=${WEB_H:-800} -e WEB_SCALE=1 -e WEB_MOBILE=0"
  fi
  run --shm-size=2g -e STOP_AT="${STOP_AT:-}" $size fliperos-video-web sh -c \
    "{ sshpass -p '$pass' ssh $opts -N -L 8081:127.0.0.1:8081 '$user@$cabinet' & } && sleep 3 &&
     python3 /t/web_rec.py http://localhost:8081 /v/webtab/$nn /t/web/ep$nn.py" || echo "the recording failed" >&2
  if [ "${TUBE:-0}" = 1 ]; then
    # ([w]ebtube: o shell do pkill nao se acha na propria linha.)
    cab "pkill -INT -f '[w]ebtube.mkv'; sleep 2"
    run fliperos-video sh -c "a=\$(date +%s.%N); c=\$(sshpass -p '$pass' ssh $opts '$user@$cabinet' date +%s.%N);
      b=\$(date +%s.%N); echo \"\$a \$c \$b\" > /v/webtab/$nn/clock.txt &&
      for f in webtube.mkv webtube.log; do sshpass -p '$pass' scp $opts \"$user@$cabinet:/tmp/\$f\" /v/webtab/$nn/ || exit 1; done"
  fi
  run $size fliperos-video python3 /t/web_clip.py "/v/webtab/$nn" "/v/clips/ep${nn}_web.mkv"
}

need_episode() {
  [ -n "$arg" ] || { echo "Usage: render.sh $step NN" >&2; exit 2; }
}

case $step in
  episode) need_episode; run fliperos-video python3 /t/episode.py "$arg" ;;
  thumb) need_episode; run -e THUMB_ONLY=1 fliperos-video python3 /t/episode.py "$arg" ;;
  thumbs) run fliperos-video python3 /t/thumb.py ;;
  channel) run fliperos-video python3 /t/channel.py ;;
  # O retorno do login do Google vem ao 127.0.0.1:8765 do Windows, que o
  # Docker passa ao container.
  youtube-login) run -p 127.0.0.1:8765:8765 fliperos-video python3 -u /t/publish.py login ;;
  publish) need_episode; run -e PRIVACY="${PRIVACY:-public}" fliperos-video python3 -u /t/publish.py "$arg" ;;
  images) images ;;
  library) library ;;
  scenes) scenes ;;
  web) web ;;
  webtab) webtab "$@" ;;
  gifs) gifs ;;
  gifs-live) gifs_live ;;
  transitions) transitions ;;
  media) media ;;
  media-clips) media_clips ;;
  compose) compose ;;
  all)
    need_cabinet
    images
    library
    arg=""
    scenes
    arg=$cabinet
    web
    arg=""
    compose
    ;;
  *) sed -n '2,25p' "$0" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
