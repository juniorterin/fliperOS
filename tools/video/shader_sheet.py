"""Folha de comparacao dos shaders (shader_compare.sh): cada preset inteiro
reduzido e um recorte do meio em tamanho real, com o nome.

    python3 /t/shader_sheet.py SRC      (SRC = setup ou frontend)
"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

D = "/v/shaders"
src = sys.argv[1] if len(sys.argv) > 1 else "setup"
files = sorted(glob.glob("%s/*-%s.png" % (D, src)))
files = [f for f in files if not os.path.basename(f).startswith(("src-", "sheet-"))]
W, H, CW, CH, PAD = 480, 360, 540, 360, 12
font = ImageFont.load_default()
sheet = Image.new("RGB", (PAD + (W + CW + PAD * 2) * 2, PAD + (H + 30 + PAD) * ((len(files) + 1) // 2)), (20, 20, 24))
d = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB")
    x = PAD + (i % 2) * (W + CW + PAD * 2)
    y = PAD + (i // 2) * (H + 30 + PAD)
    sheet.paste(im.resize((W, H), Image.LANCZOS), (x, y + 24))
    cx, cy = (im.width - CW) // 2, (im.height - CH) // 2 - 120
    sheet.paste(im.crop((cx, cy, cx + CW, cy + CH)), (x + W + PAD, y + 24))
    d.text((x, y + 4), os.path.basename(f)[: -len("-%s.png" % src)], fill=(255, 255, 255), font=font)
out = "%s/sheet-%s.png" % (D, src)
sheet.save(out)
print(out)
