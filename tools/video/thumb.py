"""A thumbnail padrao dos episodios do FliperOS no YouTube (1280x720), no
desenho da miniatura do video de apresentacao: a marca e o texto a esquerda,
o CRT na moldura a direita com um quadro do episodio.

    make(meta, frame_png, saida_png)     (episode.py chama)
    python3 /t/thumb.py                  a folha de contato de todas as thumbs
                                         (/v/ep/thumbs.png): no tamanho de
                                         verdade e no do feed (246x138)

meta["thumb"] = (PALAVRAS, LINHA_EN, LINHA_PT): PALAVRAS e o texto grande
(ate 2 linhas, "\\n" separa, em ingles), na fonte pixel quando ela tem as
letras; a linha em ingles vem primeiro, maior.
"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand  # noqa: E402
from brand import CYAN, FG, LOGO, PINK, PIXEL, PURPLE, SANS, SANSB, BG  # noqa: E402

W, H = 1280, 720
SCREEN = (664, 118, 560, 420)       # o furo do CRT: 4:3
LEFT, TEXT_W = 60, 560              # a coluna do texto


def has_glyphs(path, text):
    """A fonte tem todas as letras de text? A que falta sai desenhada como a
    caixa do .notdef (a do U+FFFF)."""
    f = ImageFont.truetype(path, 24)

    def drawn(ch):
        im = Image.new("L", (48, 48))
        ImageDraw.Draw(im).text((8, 8), ch, font=f, fill=255)
        return im.tobytes()
    notdef = drawn("￿")
    return all(ch.isspace() or drawn(ch) != notdef for ch in text)


def big_font(text, size):
    """A fonte do texto grande: a pixel, ou a Noto Bold (um pouco maior) quando
    a pixel nao tem uma das letras."""
    if has_glyphs(PIXEL, text):
        return ImageFont.truetype(PIXEL, size), True
    return ImageFont.truetype(SANSB, int(size * 1.35)), False


def fit(d, lines, size, width):
    """O maior tamanho (ate size) em que cada linha cabe em width."""
    while size > 20:
        f, pixel = big_font("".join(lines), size)
        if max(d.textlength(line, font=f) for line in lines) <= width:
            return f, pixel, size
        size -= 2
    return big_font("".join(lines), size) + (size,)


def crt(im, frame, screen=SCREEN, pad=24):
    """O CRT na moldura em im, com o quadro (PIL, qualquer tamanho) pelo mesmo
    filtro dos videos (crt.py), feito em 960x720 e reduzido para o furo."""
    import crt as crtfilter
    x, y, w, h = screen
    shot = crtfilter.filter_image(frame, 960, 720)
    im.paste(shot.resize((w, h), Image.LANCZOS), (x, y))
    im.alpha_composite(brand.bezel(screen, radius=20, pad=pad, size=im.size))


def make(meta, frame_png, out):
    words, line1, line2 = meta["thumb"]
    im = brand.background(W, H).convert("RGBA")
    d = ImageDraw.Draw(im)
    # A marca: o logo (pixel art, ampliado sem borrar) e o nome.
    lg = Image.open(LOGO).convert("RGBA")
    lg = lg.resize((lg.width * 3 // 4, lg.height * 3 // 4), Image.NEAREST)
    im.alpha_composite(lg, (LEFT - 6, 46))
    name = ImageFont.truetype(PIXEL, 34)
    brand.brand_text(d, (LEFT + lg.width + 14, 46 + lg.height // 2), "FliperOS", name, FG, PURPLE, anchor="l")
    # O numero do episodio.
    y = 46 + lg.height + 26
    tag = "EP %02d" % meta["num"]
    tf = ImageFont.truetype(SANSB, 30)
    tw = d.textlength(tag, font=tf)
    d.rounded_rectangle((LEFT, y, LEFT + tw + 28, y + 48), 10, fill=PINK)
    d.text((LEFT + 14, y + 24), tag, fill=BG, font=tf, anchor="lm")
    y += 48 + 34
    # O texto grande, com a sombra roxa, e a faixa arco-iris.
    lines = words.split("\n")
    f, pixel, size = fit(d, lines, 64, TEXT_W)
    step = int(size * (1.25 if pixel else 1.1))
    for i, line in enumerate(lines):
        ly = y + i * step + step // 2
        d.text((LEFT + 5, ly + 5), line, fill=(70, 40, 110), font=f, anchor="lm")
        d.text((LEFT, ly), line, fill=PINK, font=f, anchor="lm")
    y += step * len(lines) + 10
    width = max(d.textlength(line, font=f) for line in lines)
    brand.rainbow(d, LEFT, y, int(width))
    y += 6 * 4 + 30
    # As duas linhas: EN e PT.
    for text, color, base in ((line1, CYAN, 40), (line2, FG, 30)):
        if not text:
            continue
        lf = ImageFont.truetype(SANSB if color == CYAN else SANS, base)
        while d.textlength(text, font=lf) > TEXT_W and base > 18:
            base -= 2
            lf = ImageFont.truetype(SANSB if color == CYAN else SANS, base)
        d.text((LEFT, y), text, fill=color, font=lf, anchor="lt")
        y += base + 16
    crt(im, Image.open(frame_png), SCREEN)
    im.convert("RGB").save(out)
    return out


def contact_sheet(out="/v/ep/thumbs.png"):
    """Todas as thumbs: cada uma em 640x360 e, ao lado, no tamanho do feed."""
    thumbs = sorted(glob.glob("/v/ep/*/thumb.png"))
    if not thumbs:
        print("No thumbnails yet (render.sh episode NN).")
        return
    row = 360 + 20
    sheet = Image.new("RGB", (640 + 20 + 246 + 40, row * len(thumbs) + 20), (12, 12, 16))
    for i, path in enumerate(thumbs):
        t = Image.open(path)
        sheet.paste(t.resize((640, 360), Image.LANCZOS), (10, 10 + i * row))
        sheet.paste(t.resize((246, 138), Image.LANCZOS), (640 + 30, 10 + i * row))
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    contact_sheet()
