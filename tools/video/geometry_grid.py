"""A grade da Geometry (o geometry/grid do Switchres) simulada, para os videos:
no gabinete ela le as teclas do terminal e reabre a cada tecla, o que nao se
grava bem. O desenho e o da grade de verdade (gravada no gabinete): linhas
brancas a cada 20 pixels, a borda vermelha e a caixa com o modo e os valores.
Cada tecla apaga a tela por um instante (a grade reabre num modo novo) e move
a imagem: H shift anda na horizontal, V shift uma linha, H size estica.

    python3 /t/geometry_grid.py SAIDA.mkv

Sai um FFV1 de 320x240 a 30 quadros por segundo e o SAIDA.events.txt com os
sons das teclas (move, e back no ESC), como os do gui_rec.py.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 320, 240, 30
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 8)
# (tecla, H size, H shift, V shift) depois de cada tecla.
STEPS = [("left", 1.0, -1, 0), ("left", 1.0, -2, 0), ("left", 1.0, -3, 0),
         ("right", 1.0, -2, 0), ("right", 1.0, -1, 0), ("right", 1.0, 0, 0),
         ("up", 1.0, 0, -1), ("up", 1.0, 0, -2), ("down", 1.0, 0, -1), ("down", 1.0, 0, 0),
         ("pageup", 1.01, 0, 0), ("pageup", 1.02, 0, 0), ("pagedown", 1.01, 0, 0), ("pagedown", 1.0, 0, 0)]
FIRST, EACH, BLANK, END = 1.6, 0.55, 4, 0.5      # segundos; BLANK em quadros


def grid(hsize, hshift, vshift):
    im = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    for x in range(20, W, 20):
        d.line((x, 0, x, H), fill=(255, 255, 255))
    for y in range(20, H, 20):
        d.line((0, y, W, y), fill=(255, 255, 255))
    d.rectangle((0, 0, W - 1, H - 1), outline=(255, 0, 0))
    box = (41, 70, 279, 168)
    d.rectangle(box, fill=(0, 0, 0), outline=(255, 255, 255))
    lines = ["Mode: 328 x 240 @ 60", "", "H size: %s" % ("%.2f" % hsize).rstrip("0").rstrip(".") if hsize != 1.0
             else "H size: 1.0", "H shift: %d" % hshift, "V shift: %d" % vshift,
             "Arrows: shift screen - Page Up/Down: H size", "ENTER: validate - ESC: cancel - DEL: reinit - R: reload",
             "CTRL+key: step x10"]
    y = 76
    for line in lines:
        if line:
            d.text((160, y), line, fill=(255, 255, 255), font=FONT, anchor="mt")
        y += 11
    # A imagem toda anda e estica no tubo (o Switchres mexe nos porches).
    if hsize != 1.0:
        sw = int(round(W * hsize))
        im = im.resize((sw, H), Image.NEAREST).crop(((sw - W) // 2, 0, (sw - W) // 2 + W, H))
    out = Image.new("RGB", (W, H), (0, 0, 0))
    out.paste(im, (hshift * 2, vshift))
    return out


def main():
    out = sys.argv[1]
    frames, events = [], []

    def hold(im, seconds):
        frames.extend([im] * int(round(seconds * FPS)))

    hold(grid(1.0, 0, 0), FIRST)
    black = Image.new("RGB", (W, H), (0, 0, 0))
    for key, hsize, hshift, vshift in STEPS:
        events.append("%.3f move" % (len(frames) / FPS))
        frames.extend([black] * BLANK)
        hold(grid(hsize, hshift, vshift), EACH)
    events.append("%.3f back" % (len(frames) / FPS))
    hold(black, END)
    enc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-pix_fmt", "bgr0", "-c:v", "ffv1",
                            out], stdin=subprocess.PIPE)
    for im in frames:
        enc.stdin.write(im.tobytes())
    enc.stdin.close()
    if enc.wait():
        sys.exit("geometry_grid: ffmpeg falhou")
    with open(os.path.splitext(out)[0] + ".events.txt", "w") as f:
        f.write("\n".join(events) + "\n")
    grid(1.0, -3, 0).save(os.path.splitext(out)[0] + ".png")
    print("%s: %.1f s" % (out, len(frames) / FPS))


if __name__ == "__main__":
    main()
