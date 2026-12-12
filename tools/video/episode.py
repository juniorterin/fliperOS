"""Um episodio da serie do FliperOS no YouTube: o mesmo padrao em todos.

    python3 /t/episode.py NN            (tools/video/render.sh episode NN)
    THUMB_ONLY=1 python3 /t/episode.py NN   so a thumbnail e a descricao

O roteiro de cada episodio e tools/video/episodes/NN_slug.py (META e BODY;
veja o 01). Sai em /v/ep/NN (.shots/video/ep/NN):

- NN-slug.mp4: 1920x1080, a vinheta, o corpo (as cenas na moldura do CRT,
  com o numero e o titulo no canto nos primeiros segundos e o logo de marca
  d'agua), a tela final (as areas da end screen do YouTube) e a legenda
  dupla, EN em cima e PT embaixo;
- NN-slug-short.mp4: 1080x1920, ate 58 s: o trecho META["short"] do corpo,
  com o titulo em cima, o CRT no meio e a legenda embaixo;
- os .srt (pt-BR e en) dos dois, thumb.png (thumb.py) e description.txt.

O som: a musica do FliperOS por baixo (gui/sounds/music), os sons do menu nas
teclas das cenas do Setup (o .events.txt do gui_rec.py) e, nas gravacoes do
gabinete (kind "tube"), o som de verdade, com a musica mais baixa.

A imagem do tubo passa pelo filtro de CRT (crt.py: o crt-guest-advanced-ntsc
dos slang-shaders do RetroArch, pelo crtshader).
Todo texto em dois idiomas vem como (EN, PT): o ingles primeiro, em cima e
maior, e o portugues depois.
"""
import glob
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand  # noqa: E402
import crt  # noqa: E402
import thumb  # noqa: E402
from brand import BG, COMMENT, CYAN, FG, FPS, LOGO, PINK, PIXEL, PURPLE, SANS, SANSB, run, duration  # noqa: E402

V = "/v"
CLIPS = V + "/clips"
SOUNDS = "/g/sounds"
MUSIC = "/t/music"          # as faixas de uso livre da serie (music/fetch.sh), com credits.tsv
SR = 48000


def music_file(meta):
    """A faixa do episodio: a de tools/video/music (baixada pelo fetch.sh) ou
    a do FliperOS (gui/sounds/music). Uma faixa da serie que falta para o
    render, em vez de sair um video mudo."""
    name = meta.get("music", "BurtySounds - Retrowave.mp3")
    for d in (MUSIC, os.path.join(SOUNDS, "music")):
        if os.path.exists(os.path.join(d, name)):
            return os.path.join(d, name)
    if name in music_credits():
        sys.exit("falta %s: rode bash tools/video/music/fetch.sh" % name)
    return os.path.join(SOUNDS, "music", name)


def music_credits():
    try:
        rows = open(os.path.join(MUSIC, "credits.tsv"), encoding="utf-8").read().splitlines()
    except OSError:
        return {}
    return dict(r.split("\t", 1) for r in rows if "\t" in r)


def music_credit(meta):
    name = meta.get("music", "BurtySounds - Retrowave.mp3")
    return music_credits().get(name) or "%s (Pixabay)" % os.path.splitext(name)[0]
STING, END, SHORT_END = 2.5, 12.0, 2.0
SHORT_MAX = 58.0
SITE = "fliperos.juniorter.in"
LINKS = [("Site", "https://fliperos.juniorter.in"),
         ("GitHub", "https://github.com/juniorterin/fliperOS"),
         ("Wiki", "https://github.com/juniorterin/fliperOS/wiki"),
         ("Telegram", "https://t.me/fliperos15khz"),
         ("Discord", "https://discord.gg/cTmuAKZnht")]
# O som de cada evento do menu (gui/fesound.py DEFAULT_FILE).
SFX = {"move": "browse.wav", "enter": "enter.wav", "back": "back.wav", "open": "open-game.wav",
       "close": "close-game.wav", "alert": "alert.wav", "sonar": "sonar.wav"}
MUSIC_GAIN, MUSIC_DUCK, SFX_GAIN, TUBE_GAIN = 0.32, 0.10, 0.75, 1.0

# As duas telas: 16:9 e vertical (Short). rect: o furo do CRT.
WIDE = {"size": (1920, 1080), "rect": brand.SOLO, "pad": 40, "name": "wide"}
TALL = {"size": (1080, 1920), "rect": (60, 560, 960, 720), "pad": 40, "name": "tall"}


def ease(p):
    p = max(0.0, min(1.0, p))
    return 1 - (1 - p) ** 3


def text_font(text, size):
    """Pixel quando a fonte tem as letras; senao a Noto Bold."""
    return thumb.big_font(text, size)[0]


def fit_font(d, text, size, width, path=SANSB):
    while size > 14 and d.textlength(text, font=ImageFont.truetype(path, size)) > width:
        size -= 1
    return ImageFont.truetype(path, size)


# ── O episodio ──
def load(num):
    paths = sorted(glob.glob("/t/episodes/%02d_*.py" % int(num)))
    if not paths:
        sys.exit("No tools/video/episodes/%02d_*.py" % int(num))
    ep = {}
    exec(open(paths[0], encoding="utf-8").read(), ep)
    meta = ep["META"]
    meta.setdefault("num", int(num))
    return meta, ep["BODY"]


def timeline(body):
    """Cada trecho do corpo com o arquivo, o inicio no clip (s), a duracao e o
    inicio no corpo (t)."""
    items, t = [], 0.0
    for b in body:
        path = CLIPS + "/" + b["clip"]
        if not os.path.exists(path):
            sys.exit("No %s: record it first (render.sh scenes / tube)." % path)
        s = b.get("start", 0.0)
        e = b.get("end") or duration(path)
        dur = round((e - s) * FPS) / FPS
        extra = {"tube_path": CLIPS + "/" + b["tube"]} if b.get("tube") else {}
        items.append(dict(b, path=path, s=s, dur=dur, t=t, **extra))
        t += dur
    return items, t


# ── As imagens fixas ──
def screen_images(L, work, band=None):
    """O fundo (com a faixa do titulo, no vertical), a moldura e as linhas."""
    w, h = L["size"]
    bg = brand.background(w, h).convert("RGBA")
    if band:
        band(bg)
    bg.convert("RGB").save("%s/bg_%s.png" % (work, L["name"]))
    brand.bezel(L["rect"], pad=L["pad"], size=L["size"]).save("%s/bezel_%s.png" % (work, L["name"]))
    brand.scanlines(L["rect"][2], L["rect"][3]).save("%s/scan_%s.png" % (work, L["name"]))


def lower_third(meta, path):
    """O numero e o titulo no canto de cima, a esquerda do CRT."""
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x, y, w = 40, 44, 380
    first, second = meta["title"]
    d.rounded_rectangle((x, y, x + w, y + 150), 16, fill=(30, 31, 40, 235), outline=(68, 71, 90, 255), width=2)
    tag = "EP %02d" % meta["num"]
    tf = ImageFont.truetype(SANSB, 24)
    d.rounded_rectangle((x + 20, y + 18, x + 20 + d.textlength(tag, font=tf) + 20, y + 54), 8, fill=PINK)
    d.text((x + 30, y + 36), tag, fill=BG, font=tf, anchor="lm")
    d.text((x + 20, y + 84), first, fill=FG, font=fit_font(d, first, 34, w - 40), anchor="lm")
    d.text((x + 20, y + 124), second, fill=CYAN, font=fit_font(d, second, 26, w - 40, SANS), anchor="lm")
    brand.rainbow(d, x + 16, y + 150 - 1, w - 32, band=2)
    im.save(path)


def watermark(path, size=(1920, 1080), at=None):
    """O logo pequeno no canto de cima, a direita, meio transparente."""
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    lg = Image.open(LOGO).convert("RGBA")
    lg = lg.resize((lg.width // 2, lg.height // 2), Image.NEAREST)
    a = lg.getchannel("A").point(lambda v: v * 70 // 100)
    lg.putalpha(a)
    im.alpha_composite(lg, at or (size[0] - lg.width - 44, 40))
    im.save(path)


def sting_frame(meta, t, bg):
    """Um quadro da vinheta: o logo, a faixa arco-iris, o EP e o titulo."""
    im = bg.copy()
    d = ImageDraw.Draw(im)
    cx = 960
    lg = Image.open(LOGO).convert("RGBA")
    k = 0.92 + 0.08 * ease(t / 0.5)
    lg = lg.resize((int(lg.width * k), int(lg.height * k)), Image.NEAREST)
    lg.putalpha(lg.getchannel("A").point(lambda v, a=ease(t / 0.4): int(v * a)))
    im.alpha_composite(lg, (cx - lg.width // 2, 120 + (220 - lg.height) // 2))
    first = meta["title"][0]
    big = first.upper() if meta.get("upper", True) else first
    f = text_font(big, 60)
    y = 470
    tw = min(1700, d.textlength(big, font=f))
    grow = ease((t - 0.3) / 0.5)
    if grow > 0:
        bw = int(tw * grow)
        brand.rainbow(d, cx - bw // 2, y + 52, bw)
    a = ease((t - 0.55) / 0.35)
    if a > 0:
        layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        tag = "EP %02d" % meta["num"]
        tf = ImageFont.truetype(SANSB, 34)
        tg = ld.textlength(tag, font=tf)
        ld.rounded_rectangle((cx - tg / 2 - 18, y - 110, cx + tg / 2 + 18, y - 62), 10, fill=PINK)
        ld.text((cx, y - 86), tag, fill=BG, font=tf, anchor="mm")
        dy = int(16 * (1 - a))
        brand.brand_text(ld, (cx + 4, y + 4 + dy), big, f, (70, 40, 110), (70, 40, 110))
        brand.brand_text(ld, (cx, y + dy), big, f, FG, PURPLE)
        tag1, tag2 = meta.get("tagline", ("", ""))
        b = ease((t - 0.85) / 0.35)
        if b > 0:
            ld.text((cx, y + 140), tag1, fill=FG + (int(255 * b),), font=ImageFont.truetype(SANSB, 42), anchor="mm")
            ld.text((cx, y + 200), tag2, fill=CYAN + (int(255 * b),), font=ImageFont.truetype(SANS, 34), anchor="mm")
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
        im.alpha_composite(layer)
    return im


def seg_sting(meta, work, out):
    bg = Image.open(work + "/bg_wide.png").convert("RGBA")
    enc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", "1920x1080", "-r", str(FPS), "-i", "-", "-vf",
                            "fade=out:st=%.2f:d=0.3,format=yuv420p" % (STING - 0.3),
                            "-c:v", "libx264", "-crf", "12", "-preset", "veryfast", out], stdin=subprocess.PIPE)
    for i in range(int(STING * FPS)):
        enc.stdin.write(sting_frame(meta, i / FPS, bg).convert("RGB").tobytes())
    enc.stdin.close()
    enc.wait()


def end_card(meta, path):
    """A tela final: as areas onde o YouTube poe o proximo video e o botao de
    inscrever, o nome e o site."""
    im = Image.open(os.path.dirname(path) + "/bg_wide.png").convert("RGBA")
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(PIXEL, 48)
    brand.brand_text(d, (960, 120), "FliperOS", f, FG, PURPLE)
    brand.rainbow(d, 960 - 200, 160, 400)
    # O video (16:9) a esquerda e o botao de inscrever (redondo) a direita.
    vx, vy, vw, vh = 180, 300, 880, 495
    d.rounded_rectangle((vx, vy, vx + vw, vy + vh), 18, fill=(30, 31, 40, 255), outline=(68, 71, 90, 255), width=3)
    d.text((vx, vy - 34), "Next episode  ·  Próximo episódio", fill=FG, font=ImageFont.truetype(SANSB, 32), anchor="lm")
    cx, cy, r = 1460, vy + vh // 2, 170
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(30, 31, 40, 255), outline=PINK + (255,), width=4)
    d.text((cx, cy + r + 50), "Subscribe", fill=FG, font=ImageFont.truetype(SANSB, 36), anchor="mm")
    d.text((cx, cy + r + 96), "Inscreva-se", fill=CYAN, font=ImageFont.truetype(SANS, 30), anchor="mm")
    d.text((960, 960), "%s  ·  github.com/juniorterin/fliperOS" % SITE, fill=COMMENT,
           font=ImageFont.truetype(SANSB, 30), anchor="mm")
    im.convert("RGB").save(path)


def short_band(meta):
    """A faixa do titulo, em cima, no vertical."""
    def draw(im):
        d = ImageDraw.Draw(im)
        lg = Image.open(LOGO).convert("RGBA")
        lg = lg.resize((lg.width * 3 // 4, lg.height * 3 // 4), Image.NEAREST)
        im.alpha_composite(lg, (60, 90))
        brand.brand_text(d, (60 + lg.width + 20, 90 + lg.height // 2), "FliperOS", ImageFont.truetype(PIXEL, 40),
                         FG, PURPLE, anchor="l")
        first, second = meta["title"]
        y = 90 + lg.height + 50
        tag = "EP %02d" % meta["num"]
        tf = ImageFont.truetype(SANSB, 34)
        tg = d.textlength(tag, font=tf)
        d.rounded_rectangle((60, y, 60 + tg + 32, y + 52), 10, fill=PINK)
        d.text((76, y + 26), tag, fill=BG, font=tf, anchor="lm")
        big = first.upper() if meta.get("upper", True) else first
        f = text_font(big, 44)
        while d.textlength(big, font=f) > 960 - tg - 60 and f.size > 20:
            f = text_font(big, f.size - 2)
        d.text((60 + tg + 60, y + 26), big, fill=FG, font=f, anchor="lm")
        d.text((60, y + 100), second, fill=CYAN, font=ImageFont.truetype(SANS, 38), anchor="lm")
        brand.rainbow(d, 60, y + 140, 960, band=3)
        d.text((540, 1830), SITE, fill=COMMENT, font=ImageFont.truetype(SANSB, 36), anchor="mm")
    return draw


def short_end(meta, work, path):
    im = Image.open(work + "/bg_tall.png").convert("RGBA")
    d = ImageDraw.Draw(im)
    x, y, w, h = TALL["rect"]
    d.rounded_rectangle((x - 40, y - 40, x + w + 40, y + h + 40), 26, fill=(30, 31, 40, 255),
                        outline=(68, 71, 90, 255), width=3)
    d.text((540, y + h // 2 - 70), "Full episode on the channel", fill=FG, font=ImageFont.truetype(SANSB, 54),
           anchor="mm")
    d.text((540, y + h // 2 + 10), "Episódio completo no canal", fill=CYAN, font=ImageFont.truetype(SANS, 44),
           anchor="mm")
    brand.rainbow(d, 540 - 220, y + h // 2 + 80, 440)
    im.convert("RGB").save(path)


# ── Os trechos ──
def crt_clip(item, ss, dur, w, h, work):
    """O trecho do clip pelo filtro de CRT (crt.py) em w x h, sem perda. Fica
    guardado em work: o 16:9 e o Short do mesmo trecho usam o mesmo."""
    preset = os.path.splitext(os.path.basename(crt.PRESET))[0]
    name = "%s/crt_%s_%s_%.3f_%.3f_%dx%d.mkv" % (work, preset, os.path.splitext(os.path.basename(item["path"]))[0],
                                                ss, dur, w, h)
    if not os.path.exists(name):
        n = crt.filter_clip(item["path"], name + ".tmp.mkv", w, h, ss, dur)
        os.replace(name + ".tmp.mkv", name)
        print("crt %s: %d frames" % (os.path.basename(name), n), flush=True)
    return name


def phone_rect(L, tube=False):
    """A tela do celular (kind "web", o painel gravado pelo render.sh webtab,
    412x892): no meio, acima da legenda; com o tubo ao lado (kind
    "webtube"), a direita no 16:9 e a esquerda no vertical."""
    top, h = (52, 860) if L["name"] == "wide" else (560, 840)
    w = round(h * 412 / 892)
    if not tube:
        x = (L["size"][0] - w) // 2
    else:
        x = 1196 + (598 - w) // 2 if L["name"] == "wide" else 60
    return x, top, w, h


def pc_rect(L, tube=False):
    """A janela do navegador do PC ("device": "pc", o painel gravado em
    1280x800): a esquerda do tubo no 16:9, em cima dele no vertical."""
    if L["name"] == "wide":
        w, h = 1152, 720
        return (48 if tube else (1920 - w) // 2), 118, w, h
    return 40, 430, 1000, 625


def screen_rect(L, item, tube=False):
    return pc_rect(L, tube) if item.get("device") == "pc" else phone_rect(L, tube)


def tube_rect(L, item=None):
    """O CRT ao lado do celular ou do navegador (kind "webtube")."""
    if item and item.get("device") == "pc":
        return (1236, 238, 640, 480) if L["name"] == "wide" else (320, 1100, 440, 330)
    return brand.TUBE if L["name"] == "wide" else (480, 777, 540, 405)


def browser_frame(size, rect):
    """A janela do navegador (transparente na pagina), com o endereco."""
    x, y, w, h = rect
    bar = 44
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x - 10, y - bar - 4, x + w + 10, y + h + 18), 18, fill=(0, 0, 0, 110))
    d.rounded_rectangle((x - 6, y - bar - 6, x + w + 6, y + h + 6), 14, fill=(33, 34, 44, 255),
                        outline=(80, 82, 100, 255), width=2)
    for i, c in enumerate([(255, 85, 85), (241, 250, 140), (80, 250, 123)]):
        cx = x + 18 + i * 24
        d.ellipse((cx - 7, y - bar / 2 - 7, cx + 7, y - bar / 2 + 7), fill=c + (255,))
    d.rounded_rectangle((x + 100, y - bar + 8, x + w - 20, y - 8), 14, fill=(24, 25, 32, 255))
    d.text((x + 120, y - bar / 2), "fliperos.local", fill=(190, 192, 210, 255),
           font=ImageFont.truetype(SANS, 20), anchor="lm")
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=(0, 0, 0, 0))
    return im


def device_frame(size, rect, item):
    return browser_frame(size, rect) if item.get("device") == "pc" else phone_frame(size, rect)


def seg_webtube(out, item, ss, dur, L, work):
    """O celular e o tubo do mesmo instante: o clipe do tubo (alinhado ao do
    celular pelo web_clip.py) no CRT, pelo filtro, e o celular ao lado."""
    tx, ty, tw, th = tube_rect(L, item)
    px, py, pw, ph = screen_rect(L, item, tube=True)
    clip = crt_clip(dict(path=item["tube_path"]), ss, dur, tw, th, work)
    frame = "%s/webtube_%s_%s.png" % (work, item.get("device", "phone"), L["name"])
    if not os.path.exists(frame):
        im = brand.bezel((tx, ty, tw, th), pad=L["pad"] if L["name"] == "wide" else 24, size=L["size"]).convert("RGBA")
        im.alpha_composite(device_frame(L["size"], (px, py, pw, ph), item))
        im.save(frame)
    run("ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i",
        "%s/bg_%s.png" % (work, L["name"]), "-i", clip, "-ss", "%.3f" % ss, "-i", item["path"],
        "-loop", "1", "-i", frame, "-filter_complex",
        "[1:v]setsar=1[t];[2:v]fps=%d,scale=%d:%d:flags=lanczos,setsar=1[p];[0:v][t]overlay=%d:%d[a];"
        "[a][p]overlay=%d:%d[b];[b][3:v]overlay=0:0,fade=in:0:6,fade=out:st=%.3f:d=0.25,format=yuv420p[o]"
        % (FPS, pw, ph, tx, ty, px, py, max(0.0, dur - 0.25)),
        "-map", "[o]", "-t", "%.3f" % dur, "-an", "-c:v", "libx264", "-crf", "12", "-preset", "veryfast",
        "-r", str(FPS), out)


def phone_frame(size, rect):
    """A moldura do celular (transparente na tela)."""
    x, y, w, h = rect
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x - 22, y - 30 + 12, x + w + 22, y + h + 30 + 12), 46, fill=(0, 0, 0, 120))
    d.rounded_rectangle((x - 16, y - 26, x + w + 16, y + h + 26), 40, fill=(18, 18, 22, 255),
                        outline=(80, 82, 100, 255), width=3)
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=(0, 0, 0, 0))
    d.rounded_rectangle((x + w // 2 - 30, y - 17, x + w // 2 + 30, y - 11), 3, fill=(50, 52, 64, 255))
    return im


def seg_phone(out, item, ss, dur, L, work):
    """O painel no celular: o clipe na moldura do aparelho, sem filtro de CRT."""
    x, y, w, h = screen_rect(L, item)
    frame = "%s/%s_%s.png" % (work, item.get("device", "phone"), L["name"])
    if not os.path.exists(frame):
        device_frame(L["size"], (x, y, w, h), item).save(frame)
    run("ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i",
        "%s/bg_%s.png" % (work, L["name"]), "-ss", "%.3f" % ss, "-i", item["path"], "-loop", "1", "-i", frame,
        "-filter_complex",
        "[1:v]fps=%d,scale=%d:%d:flags=lanczos,setsar=1[s];[0:v][s]overlay=%d:%d[a];[a][2:v]overlay=0:0,"
        "fade=in:0:6,fade=out:st=%.3f:d=0.25,format=yuv420p[o]" % (FPS, w, h, x, y, max(0.0, dur - 0.25)),
        "-map", "[o]", "-t", "%.3f" % dur, "-an", "-c:v", "libx264", "-crf", "12", "-preset", "veryfast",
        "-r", str(FPS), out)


def seg_screen(out, item, ss, dur, L, work):
    """A cena na moldura do CRT (ja filtrada), sem som."""
    if item.get("kind") == "web":
        return seg_phone(out, item, ss, dur, L, work)
    if item.get("kind") == "webtube":
        return seg_webtube(out, item, ss, dur, L, work)
    x, y, w, h = L["rect"]
    clip = crt_clip(item, ss, dur, w, h, work)
    run("ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i",
        "%s/bg_%s.png" % (work, L["name"]), "-i", clip,
        "-loop", "1", "-i", "%s/bezel_%s.png" % (work, L["name"]),
        "-filter_complex",
        "[1:v]setsar=1[s];[0:v][s]overlay=%d:%d[a];[a][2:v]overlay=0:0,"
        "fade=in:0:6,fade=out:st=%.3f:d=0.25,format=yuv420p[o]" % (x, y, max(0.0, dur - 0.25)),
        "-map", "[o]", "-t", "%.3f" % dur, "-an", "-c:v", "libx264", "-crf", "12", "-preset", "veryfast",
        "-r", str(FPS), out)


def seg_still(out, png, dur, fade_in=True):
    run("ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", png, "-t", "%.3f" % dur,
        "-vf", "%sformat=yuv420p" % ("fade=in:0:9," if fade_in else ""), "-c:v", "libx264", "-crf", "12",
        "-preset", "veryfast", "-r", str(FPS), out)


def concat(parts, out, work):
    with open(work + "/parts.txt", "w") as fh:
        fh.write("".join("file '%s'\n" % p for p in parts))
    run("ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", work + "/parts.txt", "-c", "copy", out)


def window(items, a, b):
    """Os pedacos do corpo entre a e b: (trecho, inicio no clip, duracao, inicio no corpo)."""
    for it in items:
        lo, hi = max(a, it["t"]), min(b, it["t"] + it["dur"])
        if hi - lo > 1.0 / FPS:
            yield it, it["s"] + lo - it["t"], round((hi - lo) * FPS) / FPS, lo


# ── O som ──
def decode(path, ss=0.0, dur=None):
    """O audio de path em float32 estereo a 48 kHz (vazio sem audio)."""
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", "%.3f" % ss, "-i", path]
    if dur:
        cmd += ["-t", "%.3f" % dur]
    cmd += ["-vn", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]
    r = subprocess.run(cmd, capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2)


def has_audio(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return bool(r.stdout.strip())


def add(track, sound, at, gain=1.0):
    i = int(at * SR)
    if i >= len(track) or not len(sound):
        return
    n = min(len(sound), len(track) - i)
    track[i:i + n] += sound[:n] * gain


def soundtrack(meta, items, a, b, lead, tail, out):
    """O som do trecho [a, b] do corpo, com lead segundos antes (a vinheta) e
    tail depois (a tela final): musica, sons do menu e o som do gabinete."""
    total = lead + (b - a) + tail
    n = int(total * SR) + 1
    mix = np.zeros((n, 2), dtype=np.float32)
    music_gain = np.full(n, MUSIC_GAIN, dtype=np.float32)
    sfx = {k: decode(os.path.join(SOUNDS, v)) for k, v in SFX.items() if os.path.exists(os.path.join(SOUNDS, v))}
    if lead and "open" in sfx:
        add(mix, sfx["open"], 0.0, SFX_GAIN * 0.8)
    for it, ss, dur, at in window(items, a, b):
        pos = lead + at - a
        if it.get("kind", "crt") == "crt":
            events = os.path.splitext(it["path"])[0] + ".events.txt"
            if os.path.exists(events):
                for line in open(events):
                    t, ev = line.split()
                    t = float(t)
                    if ss <= t < ss + dur and ev in sfx:
                        add(mix, sfx[ev], pos + t - ss, SFX_GAIN)
        elif has_audio(it.get("tube_path", it["path"])):
            add(mix, decode(it.get("tube_path", it["path"]), ss, dur), pos, TUBE_GAIN * it.get("gain", 1.0))
            i0, i1 = int(pos * SR), int((pos + dur) * SR)
            music_gain[i0:i1] = MUSIC_DUCK
    music = music_file(meta)
    if os.path.exists(music):
        m = decode(music, meta.get("music_from", 0.0))
        if len(m):
            m = np.tile(m, (n // len(m) + 1, 1))[:n]
            # As trocas de volume em 0,4 s, sem degrau.
            k = int(0.4 * SR)
            g = np.convolve(music_gain, np.ones(k) / k, mode="same").astype(np.float32)
            fade = np.ones(n, dtype=np.float32)
            fi, fo = int(1.0 * SR), int(min(3.0, total / 4) * SR)
            fade[:fi] = np.linspace(0, 1, fi)
            fade[-fo:] = np.linspace(1, 0, fo)
            mix += m * (g * fade)[:, None]
    peak = float(np.abs(mix).max()) if len(mix) else 0
    if peak > 0.95:
        mix *= 0.95 / peak
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-",
                    "-c:a", "pcm_s16le", out], input=mix.tobytes(), check=True)


# ── A legenda ──
def subs_for(items, a, b, lead):
    """As legendas do trecho [a, b] do corpo, como brand.write_subs as quer:
    (inicio, fim, pt, en). Nos roteiros elas vem (inicio, fim, EN, PT)."""
    out = []
    for it in items:
        for s0, s1, en, pt in it.get("subs", []):
            t0, t1 = it["t"] + s0, it["t"] + s1
            lo, hi = max(a, t0), min(b, t1)
            if hi - lo > 0.3:
                out.append((lead + lo - a, lead + hi - a, pt, en))
    return out


def finish(video, audio, ass, out, overlays=()):
    """O video final: as camadas (png, inicio, fim), a legenda e o som."""
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", video, "-i", audio]
    chain, last = [], "[0:v]"
    for i, (png, t0, t1) in enumerate(overlays):
        cmd += ["-loop", "1", "-framerate", str(FPS), "-i", png]
        fade = ("fade=in:st=%.2f:d=0.4:alpha=1,fade=out:st=%.2f:d=0.4:alpha=1" % (t0, t1 - 0.4))
        chain.append("[%d:v]format=rgba,%s[l%d]" % (i + 2, fade, i))
        chain.append("%s[l%d]overlay=0:0:shortest=1:enable='between(t,%.2f,%.2f)'[v%d]" % (last, i, t0, t1, i))
        last = "[v%d]" % i
    chain.append("%sass=%s:fontsdir=/usr/share/fonts/truetype/noto,format=yuv420p[o]" % (last, ass))
    # O som no volume do YouTube (-14 LUFS): ele abaixa o que passa, mas nao sobe o baixo.
    chain.append("[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]")
    cmd += ["-filter_complex", ";".join(chain), "-map", "[o]", "-map", "[a]", "-shortest",
            "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-profile:v", "high", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
    run(*cmd)


# ── A descricao ──
def clock(t):
    t = int(t)
    return "%d:%02d" % (t // 60, t % 60)


def description(meta, items, out):
    en, pt = meta["title"]
    lines = ["%s | %s · FliperOS #%02d" % (en, pt, meta["num"]), ""]
    desc_en, desc_pt = meta.get("description", ("", ""))
    lines += [desc_en, "", desc_pt, ""]
    chapters = [(0.0, "Intro / Abertura")] + [(STING + it["t"], "%s / %s" % it["chapter"]) for it in items
                                              if it.get("chapter")]
    # O YouTube so mostra capitulos com 3 ou mais, o primeiro em 0:00 e cada um com 10 s ou mais.
    total = STING + sum(it["dur"] for it in items)
    chapters.append((total, "End / Fim"))
    ok = len(chapters) >= 3 and all(b[0] - a[0] >= 10 for a, b in zip(chapters, chapters[1:]))
    if ok:
        lines += ["Chapters / Capítulos"] + ["%s %s" % (clock(t), name) for t, name in chapters] + [""]
    lines += ["%s: %s" % link for link in LINKS] + [""]
    lines += ["Music / Música: %s" % music_credit(meta), ""]
    tags = []
    for t in ["FliperOS", "CRT", "15kHz", "arcade"] + meta.get("tags", []):
        if t.lower() not in [x.lower() for x in tags]:
            tags.append(t)
    lines += [" ".join("#" + t.replace(" ", "") for t in tags)]
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")


# ── Tudo ──
def main():
    meta, body = load(sys.argv[1])
    slug = "%02d-%s" % (meta["num"], meta["slug"])
    work = "%s/ep/%02d" % (V, meta["num"])
    tmp = work + "/work"
    os.makedirs(tmp, exist_ok=True)
    brand.OUT = tmp
    items, body_len = timeline(body)

    # A thumbnail: o quadro META["thumb_at"] (segundos do corpo).
    at = meta.get("thumb_at", body_len / 2)
    it = [i for i in items if i["t"] <= at][-1]
    frame = tmp + "/thumb_frame.png"
    # Do celular (kind "web"), um pedaco 4:3 da tela, a partir de thumb_crop
    # (0 a 1, da altura que sobra).
    crop = (["-vf", "crop=iw:iw*3/4:0:(ih-iw*3/4)*%.3f" % meta.get("thumb_crop", 0.0)]
            if it.get("kind") == "web" else [])
    run("ffmpeg", "-loglevel", "error", "-y", "-ss", "%.3f" % (it["s"] + at - it["t"]), "-i", it.get("tube_path", it["path"]),
        *crop, "-frames:v", "1", frame)
    thumb.make(meta, frame, work + "/thumb.png")
    description(meta, items, work + "/description.txt")
    if os.environ.get("THUMB_ONLY"):
        print(work + "/thumb.png")
        return

    # ── 16:9 ──
    screen_images(WIDE, tmp)
    lower_third(meta, tmp + "/lower.png")
    watermark(tmp + "/mark.png")
    end_card(meta, tmp + "/end.png")
    parts = [tmp + "/p00_sting.mp4"]
    seg_sting(meta, tmp, parts[0])
    for k, it in enumerate(items):
        p = "%s/p%02d.mp4" % (tmp, k + 1)
        seg_screen(p, it, it["s"], it["dur"], WIDE, tmp)
        parts.append(p)
    parts.append(tmp + "/p99_end.mp4")
    seg_still(parts[-1], tmp + "/end.png", END)
    concat(parts, tmp + "/wide.mp4", tmp)
    soundtrack(meta, items, 0.0, body_len, STING, END, tmp + "/wide.wav")
    subs = subs_for(items, 0.0, body_len, STING)
    brand.OUT = work
    brand.write_subs(subs, name=slug, ass=tmp + "/wide.ass", first="en")
    finish(tmp + "/wide.mp4", tmp + "/wide.wav", tmp + "/wide.ass", "%s/%s.mp4" % (work, slug),
           [(tmp + "/lower.png", STING + 0.3, STING + 5.5), (tmp + "/mark.png", STING, STING + body_len)])

    # ── Short ──
    a, b = meta.get("short", (0.0, min(body_len, SHORT_MAX - SHORT_END)))
    b = min(b, a + SHORT_MAX - SHORT_END, body_len)
    brand.OUT = tmp
    screen_images(TALL, tmp, band=short_band(meta))
    short_end(meta, tmp, tmp + "/short_end.png")
    sparts = []
    for k, (it, ss, dur, _) in enumerate(window(items, a, b)):
        p = "%s/s%02d.mp4" % (tmp, k)
        seg_screen(p, it, ss, dur, TALL, tmp)
        sparts.append(p)
    sparts.append(tmp + "/s99_end.mp4")
    seg_still(sparts[-1], tmp + "/short_end.png", SHORT_END)
    concat(sparts, tmp + "/tall.mp4", tmp)
    soundtrack(meta, items, a, b, 0.0, SHORT_END, tmp + "/tall.wav")
    brand.OUT = work
    brand.write_subs(subs_for(items, a, b, 0.0), name=slug + "-short", size=(1080, 1920), ass=tmp + "/tall.ass",
                     first="en")
    finish(tmp + "/tall.mp4", tmp + "/tall.wav", tmp + "/tall.ass", "%s/%s-short.mp4" % (work, slug))
    for f in sorted(os.listdir(work)):
        if os.path.isfile(os.path.join(work, f)):
            print("%10d  %s" % (os.path.getsize(os.path.join(work, f)), os.path.join(work, f)))


if __name__ == "__main__":
    main()
