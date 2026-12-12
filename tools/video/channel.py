"""A arte do canal do FliperOS no YouTube, no visual da serie (brand.py):

- banner.png (2560x1440): o que importa na area que aparece em todo lugar
  (1546x423 no meio); banner-safe.png e o mesmo com a area marcada;
- avatar.png (800x800): o logo, legivel no circulo;
- watermark.png (150x150): a marca d'agua dos videos (Personalizacao > Marca);
- endscreen.png (1920x1080): o fundo da tela final, igual ao dos episodios;
- description.txt (o "Sobre", ate 1000 caracteres) e keywords.txt.

    python3 /t/channel.py          (tools/video/render.sh channel)

Sai em /v/channel (.shots/video/channel).
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand  # noqa: E402
from brand import COMMENT, CYAN, FG, LOGO, PINK, PIXEL, PURPLE, SANS, SANSB  # noqa: E402

OUT = "/v/channel"
SAFE = (507, 508, 1546, 423)      # a area do banner que aparece no celular

# O "Sobre" do canal (Personalizacao > Informacoes basicas > Descricao): o
# YouTube aceita ate 1000 caracteres. Ingles primeiro, como nos videos.
DESCRIPTION = """\
FliperOS is a free, open-source Linux (Ubuntu 24.04) that turns a PC into an arcade machine for real CRT \
monitors: true 15 kHz and 240p from the boot, GroovyMAME, RetroArch, Flycast and more, each in the right video \
mode, a frontend and a Setup drawn for the tube, and a web panel on your phone. Here: one short video per \
feature, from the installation on.

O FliperOS é um Linux gratuito e aberto (Ubuntu 24.04) que transforma um PC num fliperama para monitor CRT de \
verdade: 15 kHz e 240p reais desde o boot, GroovyMAME, RetroArch, Flycast e mais, cada um no modo de vídeo \
certo, frontend e Setup desenhados para o tubo e um painel web no celular. Aqui: um vídeo curto por recurso, \
da instalação em diante.

Site: https://fliperos.juniorter.in
GitHub: https://github.com/juniorterin/fliperOS
Telegram: https://t.me/fliperos15khz
Discord: https://discord.gg/cTmuAKZnht
"""
# As palavras-chave do canal (Configuracoes > Canal): ate 500 caracteres.
KEYWORDS = ("FliperOS, CRT, 15kHz, arcade, fliperama, retrogaming, GroovyMAME, MAME, RetroArch, Switchres, "
            "Flycast, emulation, emulação, Linux, Ubuntu, 240p, arcade cabinet, arcade PC, open source")


def logo(scale):
    lg = Image.open(LOGO).convert("RGBA")
    return lg.resize((int(lg.width * scale), int(lg.height * scale)), Image.NEAREST)


def banner():
    im = brand.background(2560, 1440).convert("RGBA")
    d = ImageDraw.Draw(im)
    x, y, w, h = SAFE
    lg = logo(1.5)                                           # 303x330: cabe nos 423 de altura
    f = ImageFont.truetype(PIXEL, 88)
    # O bloco (logo + textos) no meio da area segura.
    line1, line2 = "Arcade Linux built for CRT  ·  15 kHz", "Arcade Linux feito para CRT"
    tw = max(d.textlength("FliperOS", font=f), d.textlength(line1, font=ImageFont.truetype(SANSB, 54)),
             d.textlength(line2, font=ImageFont.truetype(SANS, 44)))
    lx = x + int((w - (lg.width + 60 + tw)) // 2)
    im.alpha_composite(lg, (lx, y + (h - lg.height) // 2))
    tx = lx + lg.width + 60
    brand.brand_text(d, (tx + 6, y + 120 + 6), "FliperOS", f, (70, 40, 110), (70, 40, 110), anchor="l")
    brand.brand_text(d, (tx, y + 120), "FliperOS", f, FG, PURPLE, anchor="l")
    brand.rainbow(d, tx, y + 190, int(d.textlength("FliperOS", font=f)), band=6)
    d.text((tx, y + 270), line1, fill=FG, font=ImageFont.truetype(SANSB, 54), anchor="lm")
    d.text((tx, y + 340), line2, fill=CYAN, font=ImageFont.truetype(SANS, 44), anchor="lm")
    # Fora da area segura (so na TV e no computador): o site, embaixo.
    d.text((1280, 1180), "fliperos.juniorter.in", fill=COMMENT, font=ImageFont.truetype(SANSB, 44), anchor="mm")
    im.convert("RGB").save(OUT + "/banner.png")
    safe = im.copy()
    ImageDraw.Draw(safe).rectangle((x, y, x + w, y + h), outline=PINK + (255,), width=4)
    safe.convert("RGB").save(OUT + "/banner-safe.png")


def avatar():
    im = brand.background(800, 800).convert("RGBA")
    lg = logo(2.6)                                           # 525x572: dentro do circulo de 800
    im.alpha_composite(lg, ((800 - lg.width) // 2, (800 - lg.height) // 2 + 10))
    im.convert("RGB").save(OUT + "/avatar.png")
    # A previa no circulo, para conferir.
    mask = Image.new("L", (800, 800), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 799, 799), fill=255)
    round_ = Image.new("RGBA", (800, 800), (0, 0, 0, 0))
    round_.paste(im, (0, 0), mask)
    round_.save(OUT + "/avatar-circle.png")


def watermark():
    lg = Image.open(LOGO).convert("RGBA")
    k = 140 / max(lg.size)
    lg = lg.resize((int(lg.width * k), int(lg.height * k)), Image.LANCZOS)
    im = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    im.alpha_composite(lg, ((150 - lg.width) // 2, (150 - lg.height) // 2))
    im.save(OUT + "/watermark.png")


def texts():
    assert len(DESCRIPTION) <= 1000, "a descricao do canal passa de 1000 caracteres: %d" % len(DESCRIPTION)
    assert len(KEYWORDS) <= 500, "as palavras-chave passam de 500 caracteres: %d" % len(KEYWORDS)
    with open(OUT + "/description.txt", "w", encoding="utf-8") as f:
        f.write(DESCRIPTION)
    with open(OUT + "/keywords.txt", "w", encoding="utf-8") as f:
        f.write(KEYWORDS + "\n")
    print("description: %d/1000, keywords: %d/500" % (len(DESCRIPTION), len(KEYWORDS)))


def endscreen():
    import episode
    brand.OUT = OUT
    episode.screen_images(episode.WIDE, OUT)
    episode.end_card({}, OUT + "/endscreen.png")
    for f in ("bezel_wide.png", "scan_wide.png", "bg_wide.png"):
        if os.path.exists(os.path.join(OUT, f)):
            os.remove(os.path.join(OUT, f))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    banner()
    avatar()
    watermark()
    endscreen()
    texts()
    for f in sorted(os.listdir(OUT)):
        print(os.path.join(OUT, f))
