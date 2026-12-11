#!/usr/bin/env python3
"""The pygame frontend's drawings for the default theme in HTML
(fliperos-setup/gui/sdk/pixel/assets.js, the drawing library of the default
theme and the menu): the 8-pixel Press Start 2P without antialiasing (one
bitmap per letter, as pygame draws it, and its fi/fl ligatures), tiny.py's 3x5 font, theme.py's
16x16 and 8x8 icons, the colours, and the screenshots' star sky
(background.Stars with seed 7). The theme draws with them pixel for pixel,
the same as pygame.

    python3 tools/themes/export-assets.py        (needs pygame)

Run it again when the font, an icon or a colour changes in theme.py/tiny.py;
tests/test_themes.py checks that assets.js is up to date.
"""
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GUI = os.path.join(ROOT, "fliperos-setup", "gui")
OUT = os.path.join(GUI, "sdk", "pixel", "assets.js")

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
sys.path.insert(0, GUI)
import pygame  # noqa: E402

pygame.init()
import theme as T  # noqa: E402
import tiny  # noqa: E402

# The letters: ASCII, Latin-1 and every other one the font draws (Latin
# Extended, Greek, Cyrillic, the typographic punctuation, arrows, ★ ♥ ♪...:
# a name with one of them is drawn as pygame draws it). The rest comes out as
# the missing letter (NOTDEF, the square pygame draws).
NOTDEF = "一"


def glyph(font, ch):
    """(width, [rows in hex, one bit per pixel from the left])."""
    try:
        img = font.render(ch, False, (255, 255, 255))
    except pygame.error:            # (the soft hyphen: zero width)
        return 0, []
    mask = pygame.mask.from_surface(img)
    w, h = img.get_size()
    rows = []
    for y in range(h):
        bits = 0
        for x in range(w):
            if mask.get_at((x, y)):
                bits |= 1 << (w - 1 - x)
        rows.append(bits)
    return w, rows


def main():
    font = pygame.font.Font(T.FONT_FILE, 8)
    missing = glyph(font, NOTDEF)
    chars = [chr(c) for c in range(32, 127)] + [chr(c) for c in range(160, 256)]
    chars += [chr(c) for c in range(0x100, 0x10000) if not 0xD800 <= c < 0xE000 and glyph(font, chr(c)) != missing]
    glyphs = {}
    for ch in chars:
        w, rows = glyph(font, ch)
        glyphs[ch] = [w] + rows
    notdef = glyph(font, NOTDEF)
    # The font's ligatures that pygame's text shaping applies (fi and fl: one
    # 8-pixel letter for the two): every pair of the ASCII and Latin-1 letters
    # that pygame draws narrower than the two apart, with its bitmap.
    base = chars[:190]
    ligatures = {}
    for a in base:
        for b in base:
            if font.size(a + b)[0] != glyphs[a][0] + glyphs[b][0]:
                w, rows = glyph(font, a + b)
                ligatures[a + b] = [w] + rows
    font8 = {"height": font.get_height(), "glyphs": glyphs, "notdef": [notdef[0]] + notdef[1],
             "ligatures": ligatures}
    colors = {name: "#%02x%02x%02x" % getattr(T, name)
              for name in ("BG", "RED", "GREEN", "YELLOW", "PURPLE", "PINK", "CYAN", "FG", "COMMENT", "ORANGE",
                           "GRAY", "BG_DEEP", "LINE", "SPACE", "BLUETOOTH")}
    icon_colors = {k: "#%02x%02x%02x" % tuple(v[:3]) for k, v in T.ICON_COLORS.items()}
    icons = {name: rows.split() for name, rows in T.ICONS.items()}
    small = {name: rows.split() for name, rows in T.SMALL.items()}
    rnd = random.Random(7)
    sw, sh = T.WIDTH, T.HEIGHT
    stars = [(rnd.randrange(sw), rnd.randrange(sh), rnd.choice([3, 3, 6, 12]),
              rnd.choice(["COMMENT", "COMMENT", "PURPLE", "FG"])) for _ in range(80)]
    data = {"font8": font8, "tiny": tiny.GLYPHS, "colors": colors, "iconColors": icon_colors,
            "icons": icons, "small": small, "stars7": stars, "safe": [T.SAFE_X, T.SAFE_W],
            "screen": [sw, sh]}
    body = ("// Made by tools/themes/export-assets.py from theme.py, tiny.py and\n"
            "// Press Start 2P (gui/fonts): do not edit by hand.\n"
            "window.FLIPEROS_ASSETS = %s;\n" % json.dumps(data, ensure_ascii=True, separators=(",", ":"),
                                                        sort_keys=True))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if "--check" in sys.argv:
        with open(OUT, encoding="utf-8") as f:
            same = f.read() == body
        print("assets.js up to date" if same else "assets.js is stale: run tools/themes/export-assets.py")
        return 0 if same else 1
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    print("wrote", OUT, len(body), "bytes,", len(glyphs), "glyphs,", len(icons), "icons")
    return 0


if __name__ == "__main__":
    sys.exit(main())
