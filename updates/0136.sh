#!/usr/bin/env bash
# Update 136: o scrape do frontend gravava a resposta do site sem olhar o que
# era. O Arcade Database responde 200 com a sua pagina inicial (HTML) para um
# set que nao conhece (Odin, alguns Naomi, Model 2/3, HBMAME): ela ficava em
# ~/media/snap|box|marquee/SISTEMA/JOGO.png, o tema mostrava uma imagem
# quebrada e o scrape nunca mais buscava (o arquivo "existia"). O
# fedata.download agora confere os bytes (media_bytes_ok); aqui saem as
# paginas ja gravadas, para o scrape buscar a arte de novo. So sai o arquivo
# de imagem ou video que comeca como pagina HTML/XML; nenhum outro.
set -uo pipefail
home=${FLIPEROS_HOME:-/home/fliperos}
media=$home/media
[[ -d $media ]] || exit 0
python3 - "$media" << 'EOF'
import os, sys
media = sys.argv[1]
KINDS = ("snap", "box", "marquee", "logo", "title", "fanart", "preview", "dmd")
EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".mp4", ".mkv", ".webm", ".avi", ".mov", ".flv")
gone = 0
for kind in KINDS:
    top = os.path.join(media, kind)
    # followlinks: ~/media/KIND pode ser um link para um disco de fora.
    for folder, _, files in os.walk(top, followlinks=True):
        for name in files:
            if not name.lower().endswith(EXTS):
                continue
            path = os.path.join(folder, name)
            try:
                with open(path, "rb") as f:
                    head = f.read(64).lstrip(b"\xef\xbb\xbf \t\r\n").lower()
            except OSError:
                continue
            if head.startswith((b"<!doctype", b"<html", b"<?xml", b"<head", b"<body")):
                try:
                    os.remove(path)
                    gone += 1
                except OSError:
                    pass
if gone:
    print("%d web pages saved as pictures or videos removed: the scrape looks for their art again" % gone)
EOF
exit 0
