#!/usr/bin/env python3
# As animacoes do marquee (128x32) em estilo synthwave: um desenho animado a
# esquerda, na frente de um sol listrado, e uma palavra em traco futurista com
# cromado neon (ciano, branco, magenta), com glitches de tempos em tempos (fatias
# deslocadas, separacao de cor, ruido) e uma linha de varredura. 3 s em laco, sem
# emenda. Pixel a pixel, sem suavizacao: cada pixel e um LED. So numpy + Pillow.
#
#   marquee-fliperos.gif       o logotipo padrao: um coqueiro balancando e FliperOS, o
#                              OS com o cromado invertido (a previa do painel web sem
#                              jogo nem sistema)
#   marquee-menu-ITEM.gif      cada item do menu do FliperOS (fliperos-marquee
#                              menu ITEM): frontend (joystick), setup (engrenagens),
#                              desktop (monitor), shell (terminal), power (energia),
#                              achievements (taca), matchmaker (a Terra girando).
#                              Item novo no menu principal = animacao nova aqui.
#
#   python3 tools/marquee-logo-anim.py [PASTA]      (padrao config/web)
#   PREVIEW=pasta python3 tools/marquee-logo-anim.py   tambem grava uma folha de cada
#                                                      e ampliacoes com pontos de LED
import math
import os
import random
import sys

import numpy as np
from PIL import Image

W, H = 128, 32
FPS = 25
N = 75                                    # 3 s
CYAN, WHITE, MAGENTA = (25, 227, 255), (255, 255, 255), (255, 62, 181)
PURPLE, ORANGE, YELLOW = (150, 70, 230), (255, 140, 60), (255, 220, 90)
DEEP, BLACK = (40, 18, 72), (0, 0, 0)


def mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def line(mask, x0, y0, x1, y1, brush=1):
    """Bresenham num mapa booleano; brush 2 = traco de 2x2."""
    x0, y0, x1, y1 = (int(round(v)) for v in (x0, y0, x1, y1))
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        for bx in range(brush):
            for by in range(brush):
                if 0 <= x0 + bx < W and 0 <= y0 + by < H:
                    mask[y0 + by, x0 + bx] = True
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def disc(cx, cy, r):
    yy, xx = np.mgrid[0:H, 0:W]
    return (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r


def stamp(frame, mask, color):
    """Pinta mask (uma cor ou uma funcao (y, x) -> cor) com um contorno preto de
    1 pixel em volta: o desenho se le na frente do sol."""
    grown = mask.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            grown |= np.roll(np.roll(mask, dy, 0), dx, 1)
    frame[grown & ~mask] = BLACK
    ys, xs = np.nonzero(mask)
    for y, x in zip(ys, xs):
        frame[y, x] = color(y, x) if callable(color) else color


# -- A palavra: o mesmo traco do tools/zedmd-vector-anim.py ---------------------
GLYPHS = {
    'F': [[(0, 14), (0, 0), (8, 0)], [(0, 7), (6, 7)]],
    'L': [[(0, 0), (0, 14), (8, 14)]],
    'I': [[(0, 0), (6, 0)], [(3, 0), (3, 14)], [(0, 14), (6, 14)]],
    'P': [[(0, 14), (0, 0), (7, 0), (9, 2), (9, 5), (7, 7), (0, 7)]],
    'E': [[(8, 0), (0, 0), (0, 14), (8, 14)], [(0, 7), (6, 7)]],
    'R': [[(0, 14), (0, 0), (7, 0), (9, 2), (9, 5), (7, 7), (0, 7)], [(4, 7), (9, 14)]],
    'O': [[(2, 0), (7, 0), (9, 2), (9, 12), (7, 14), (2, 14), (0, 12), (0, 2), (2, 0)]],
    'S': [[(9, 2), (7, 0), (2, 0), (0, 2), (0, 5), (2, 7), (7, 7), (9, 9), (9, 12), (7, 14), (2, 14), (0, 12)]],
    # As minusculas de FliperOS (o nome nunca vai em caixa alta): altura de x 9
    # (de 5 a 14), o l sobe ate o topo, o i tem o ponto e o p desce 3 abaixo da base.
    'l': [[(0, 0), (2, 0), (2, 14)]],
    'i': [[(2, 1), (2, 2.5)], [(0, 5), (2, 5), (2, 14)]],
    'p': [[(0, 17), (0, 5), (5, 5), (7, 7), (7, 12), (5, 14), (0, 14)]],
    'e': [[(0, 9.5), (7, 9.5), (7, 7), (5, 5), (2, 5), (0, 7), (0, 12), (2, 14), (5, 14), (7, 12)]],
    'r': [[(0, 14), (0, 5)], [(0, 8), (2, 5), (5, 5)]],
    'N': [[(0, 14), (0, 0), (9, 14), (9, 0)]],
    'T': [[(0, 0), (9, 0)], [(4.5, 0), (4.5, 14)]],
    'D': [[(0, 0), (6, 0), (9, 3), (9, 11), (6, 14), (0, 14), (0, 0)]],
    'U': [[(0, 0), (0, 12), (2, 14), (7, 14), (9, 12), (9, 0)]],
    'K': [[(0, 0), (0, 14)], [(9, 0), (1, 8)], [(3, 6), (9, 14)]],
    'H': [[(0, 0), (0, 14)], [(9, 0), (9, 14)], [(0, 7), (9, 7)]],
    'W': [[(0, 0), (2.5, 14), (5.5, 5), (8.5, 14), (11, 0)]],
    'C': [[(9, 2), (7, 0), (2, 0), (0, 2), (0, 12), (2, 14), (7, 14), (9, 12)]],
    'V': [[(0, 0), (4.5, 14), (9, 0)]],
    'M': [[(0, 14), (0, 0), (5.5, 8), (11, 0), (11, 14)]],
    'A': [[(0, 14), (0, 4), (4, 0), (5, 0), (9, 4), (9, 14)], [(0, 8), (9, 8)]],
}
WIDTH = {'F': 8, 'L': 8, 'I': 6, 'P': 9, 'E': 8, 'R': 9, 'O': 9, 'S': 9,
         'l': 3, 'i': 3, 'p': 8, 'e': 8, 'r': 6,
         'N': 9, 'T': 9, 'D': 9, 'U': 9, 'K': 9, 'H': 9, 'W': 11, 'C': 9, 'V': 9, 'M': 11, 'A': 9}
GAP = 4
AREA = (38, 126)                          # onde a palavra cabe (a esquerda e do desenho)
BRAND = 'FliperOS'                        # o nome: o OS tem outra cor (cromado invertido)
# O tamanho do texto: scale (o glifo e de 14 de altura), y (o topo), scan (quanto a linha
# de varredura desce) e rows (onde os glitches cortam). O nome vai maior que as palavras do
# menu: com traco de 2 pixels as minusculas (altura de x 9) so se leem a partir daqui.
STYLE = {None: dict(scale=0.8, y=9, scan=18, rows=12),
         BRAND: dict(scale=1.0, y=8, scan=21, rows=15),
         # (10 letras: menores e mais juntas, comecando logo depois do globo)
         'MATCHMAKER': dict(scale=0.6, y=11, scan=14, rows=9, gap=3, area=(34, 127))}


def style(word):
    return STYLE.get(word, STYLE[None])


def word_width(word):
    st = style(word)
    return sum(WIDTH[ch] for ch in word) * st['scale'] + st.get('gap', GAP) * (len(word) - 1) + 1


def word_mask(word, x0):
    mask = np.zeros((H, W), bool)
    st = style(word)
    x = x0
    for ch in word:
        for path in GLYPHS[ch]:
            for (ax, ay), (bx, by) in zip(path, path[1:]):
                line(mask, x + ax * st['scale'], st['y'] + ay * st['scale'],
                     x + bx * st['scale'], st['y'] + by * st['scale'], brush=2)
        x += WIDTH[ch] * st['scale'] + st.get('gap', GAP)
    return mask


def os_start(word, x0):
    """A coluna em que o OS de FliperOS comeca (no meio da folga antes do O); None
    nas outras palavras."""
    if word != BRAND:
        return None
    x = x0
    for ch in word[:-2]:
        x += WIDTH[ch] * style(word)['scale'] + GAP
    return x - GAP / 2


def chrome(y, st, os=False):
    """O cromado: ciano em cima, branco no meio, magenta embaixo; o OS ao contrario
    (magenta em cima, ciano embaixo)."""
    k = max(0.0, min(1.0, (y - st['y']) / (14 * st['scale'] + 1)))
    if os:
        k = 1 - k
    return mix(CYAN, WHITE, k * 2) if k < 0.5 else mix(WHITE, MAGENTA, (k - 0.5) * 2)


# -- O sol e os desenhos da esquerda ---------------------------------------------
SUN_C, SUN_R, HORIZON = (17, 24), 10, 30


def sun(frame):
    for y in range(H):
        for x in range(0, 36):
            d = math.hypot(x - SUN_C[0], (y - SUN_C[1]) * 1.1)
            if d <= SUN_R and y <= HORIZON:
                # As listas do sol synthwave: frestas que engrossam para baixo.
                band = y - (SUN_C[1] - 2)
                if band > 0 and band % 3 == 0:
                    continue
                k = (y - (SUN_C[1] - SUN_R)) / (2 * SUN_R)
                frame[y, x] = mix(YELLOW, MAGENTA, max(0.0, min(1.0, k * 1.4)))
    frame[HORIZON + 1, 0:36] = PURPLE


def palm(frame, t):
    """O coqueiro do logotipo padrao, balancando."""
    sway = math.sin(2 * math.pi * t / 3.0)
    base, top = (11.0, 31.0), (19.0 + 1.2 * sway, 9.0)
    trunk = np.zeros((H, W), bool)
    pts = []
    for i in range(13):                      # o tronco curvo, com aneis
        u = i / 12
        x = base[0] + (top[0] - base[0]) * u + 3.5 * math.sin(math.pi * u)
        y = base[1] + (top[1] - base[1]) * u
        pts.append((x, y))
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        line(trunk, ax, ay, bx, by, brush=2)
    ys, xs = np.nonzero(trunk)
    for y, x in zip(ys, xs):
        frame[y, x] = (95, 45, 150) if (y // 2) % 2 else (140, 70, 200)
    cx, cy = top
    fronds = np.zeros((H, W), bool)
    for i, (ang, length) in enumerate(((-2.9, 13), (-2.3, 12), (-1.7, 9), (-1.2, 11), (-0.5, 13), (0.1, 12))):
        a = ang + 0.14 * math.sin(2 * math.pi * t / 3.0 + i * 0.7)
        prev = (cx, cy)
        for s in range(1, length + 1):
            u = s / length
            x = cx + math.cos(a) * s
            y = cy + math.sin(a) * s + 5.0 * u * u          # a folha cai na ponta
            line(fronds, prev[0], prev[1], x, y)
            if 2 <= s < length - 1 and s % 2 == 0:       # os foliolos
                line(fronds, x, y, x + 0.9 * math.cos(a + 1.9), y + 1.8)
            prev = (x, y)
    ys, xs = np.nonzero(fronds)
    for y, x in zip(ys, xs):
        frame[y, x] = MAGENTA if (x + y) % 3 else (255, 140, 220)
    for dx, dy in ((-1, 1), (1, 1), (0, 2)):                 # os cocos
        x, y = int(round(cx + dx)), int(round(cy + dy))
        if 0 <= x < W and 0 <= y < H:
            frame[y, x] = ORANGE


def joystick(frame, t):
    """Start frontend: o joystick de fliperama balancando e os botoes piscando."""
    base = np.zeros((H, W), bool)
    base[25:30, 5:31] = True
    stamp(frame, base, lambda y, x: (255, 120, 210) if y == 25 else DEEP)
    tilt = 4.0 * math.sin(2 * math.pi * t / 1.5)
    top = (13 + tilt, 11.0)
    stick = np.zeros((H, W), bool)
    line(stick, 13, 24, top[0], top[1], brush=2)
    stamp(frame, stick, (170, 190, 225))
    ball = disc(top[0] + 0.5, top[1], 4.2)
    stamp(frame, ball, lambda y, x: (255, 170, 230) if (x - top[0]) + (y - top[1]) < -2.5 else MAGENTA)
    lit = int(t / 0.25) % 2
    for n, (bx, color) in enumerate(((22, CYAN), (28, YELLOW))):
        stamp(frame, disc(bx, 22.5, 2.3), color if lit == n else mix(color, BLACK, 0.55))


def gear_mask(cx, cy, outer, inner, hole, teeth, angle):
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot(xx - cx, yy - cy)
    a = (np.arctan2(yy - cy, xx - cx) - angle) % (2 * math.pi / teeth)
    tooth = a < (2 * math.pi / teeth) * 0.5
    return ((r <= inner) | ((r <= outer) & tooth)) & (r > hole)


def gears(frame, t):
    """Setup: duas engrenagens engrenadas girando (2 dentes por volta do laco)."""
    a = 2 * (2 * math.pi / 8) * t / 3.0
    big = gear_mask(15.5, 13.5, 10.5, 7.5, 3.0, 8, a)
    stamp(frame, big, lambda y, x: (255, 150, 220) if math.hypot(x - 15.5, y - 13.5) > 8.2 else MAGENTA)
    small = gear_mask(28.0, 24.5, 6.0, 4.2, 1.6, 6, -a * 8 / 6 + 0.25)
    stamp(frame, small, lambda y, x: (150, 245, 255) if math.hypot(x - 28, y - 24.5) > 4.6 else CYAN)


def desktop(frame, t):
    """Start desktop: o monitor com duas janelas e o cursor do mouse que clica."""
    mon = np.zeros((H, W), bool)
    mon[4:23, 4:31] = True
    stamp(frame, mon, lambda y, x: CYAN if y in (4, 22) or x in (4, 30) else (22, 12, 44))
    stand = np.zeros((H, W), bool)
    stand[23:26, 15:20] = True
    stand[26:28, 11:24] = True
    stamp(frame, stand, PURPLE)
    u = (t % 3.0) / 3.0
    click = 0.42 < u < 0.52
    frame[7, 7:19] = (255, 150, 220) if click else MAGENTA         # a janela de tras
    frame[8:15, 7:19] = (70, 40, 120)
    for y in (10, 12):
        frame[y, 9:17] = (120, 90, 180)
    frame[11, 14:28] = CYAN                                           # a da frente
    frame[12:20, 14:28] = (55, 30, 100)
    for y in (14, 16, 18):
        frame[y, 16:26 - (y % 3)] = (110, 80, 170)
    # o cursor vai ao titulo da janela de tras, clica e volta
    k = math.sin(math.pi * min(1.0, u / 0.45)) if u < 0.45 else 1.0 if u < 0.55 else math.sin(math.pi * 0.5 * (1 - (u - 0.55) / 0.45))
    cx, cy = 25 - 14 * k, 19 - 11 * k
    arrow = ("W....", "WW...", "WWW..", "WWWW.", "WW...", "W....")
    cur = np.zeros((H, W), bool)
    for j, row in enumerate(arrow):
        for i, ch in enumerate(row):
            if ch == "W" and 0 <= int(cy) + j < H and 0 <= int(cx) + i < W:
                cur[int(cy) + j, int(cx) + i] = True
    stamp(frame, cur, WHITE)


TINY = {  # letras 3x5 do terminal
    '>': ("#..", ".#.", "..#", ".#.", "#.."),
    'O': ("###", "#.#", "#.#", "#.#", "###"), 'K': ("#.#", "#.#", "##.", "#.#", "#.#"),
    'M': ("#.#", "###", "#.#", "#.#", "#.#"), 'E': ("###", "#..", "##.", "#..", "###"),
    'N': ("##.", "#.#", "#.#", "#.#", "#.#"), 'U': ("#.#", "#.#", "#.#", "#.#", "###"),
}


def tiny(frame, text, x, y, color):
    for ch in text:
        if ch in TINY:
            for j, row in enumerate(TINY[ch]):
                for i, c in enumerate(row):
                    if c == "#":
                        frame[y + j, x + i] = color
        x += 4


def shell(frame, t):
    """Exit to shell: o terminal digitando, com o cursor piscando."""
    win = np.zeros((H, W), bool)
    win[6:28, 3:32] = True
    stamp(frame, win, lambda y, x: MAGENTA if y < 9 else CYAN if x in (3, 31) or y == 27 else (14, 8, 30))
    for x, color in ((5, YELLOW), (7, CYAN), (9, WHITE)):
        frame[7, x] = color
    tiny(frame, "OK", 5, 11, (90, 200, 160))
    typed = "MENU"[:min(4, int(t / 0.35))]
    tiny(frame, ">", 5, 19, YELLOW)
    tiny(frame, typed, 10, 19, WHITE)
    if int(t / 0.25) % 2 == 0:
        x = 10 + 4 * len(typed)
        frame[19:24, x:x + 3] = CYAN


def power(frame, t):
    """Shutdown / Reboot: o simbolo de energia pulsando, com ondas saindo."""
    k = 0.5 + 0.5 * math.sin(2 * math.pi * t / 1.5)
    ring_r = 9.0 + ((t / 1.5) % 1.0) * 6.5
    fade = 1.0 - ((t / 1.5) % 1.0)
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot(xx - 17, yy - 15)
    ring = (np.abs(r - ring_r) < 0.55) & (xx < 36) & ((xx + yy) % 2 == 0)
    frame[ring] = mix(BLACK, MAGENTA, fade)
    sym = np.zeros((H, W), bool)
    prev = None
    for deg in range(-55, 236, 6):                           # o arco aberto em cima (-90 e para cima)
        a = math.radians(deg)
        p = (17 + 8.5 * math.cos(a), 15 + 8.5 * math.sin(a))
        if prev:
            line(sym, prev[0], prev[1], p[0], p[1], brush=2)
        prev = p
    line(sym, 16.5, 4, 16.5, 14, brush=2)                     # o traco do meio
    stamp(frame, sym, mix(CYAN, WHITE, k))


def trophy(frame, t):
    """RetroAchievements: a taca dourada com um brilho passando e estrelinhas piscando em volta."""
    cup = np.zeros((H, W), bool)
    for y in range(5, 17):
        half = 8.0 - (y - 5) * 0.42
        cup[y, int(round(17 - half)):int(round(17 + half)) + 1] = True
    for side in (-1, 1):                                       # as alcas
        pts = [(17 + side * (8 + 3.2 * math.sin(math.pi * k / 6)), 6 + k * 1.4) for k in range(7)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            line(cup, ax, ay, bx, by)
    cup[17:22, 16:19] = True                                   # a haste
    cup[22:24, 12:23] = True                                   # o pe
    cup[24:27, 10:25] = True                                   # a base
    shine = 6 + ((t / 1.5) % 1.0) * 26                         # o brilho atravessa a taca
    stamp(frame, cup, lambda y, x: WHITE if abs(x - shine + (y - 5) * 0.4) < 1.0 and y < 17
          else YELLOW if y < 9 else ORANGE if y < 22 else mix(ORANGE, MAGENTA, 0.5))
    frame[25, 14:21] = (120, 60, 30)                            # a plaquinha da base
    for n, (sx, sy) in enumerate(((5, 5), (30, 4), (31, 15), (3, 16))):
        k = 0.5 + 0.5 * math.sin(2 * math.pi * (t / 1.0 + n * 0.25))
        if k > 0.35:
            color = mix(BLACK, CYAN if n % 2 else WHITE, k)
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= sx + dx < W and 0 <= sy + dy < H:
                    frame[sy + dy, sx + dx] = color


def sonar(frame, t):
    """Start Matchmaker: o radar do SONAR varrendo (uma volta por laco), com um rastro
    que apaga, e os gabinetes online acendendo quando a varredura passa por eles."""
    cx, cy, R = 17.0, 15.0, 12.0
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy)
    face = r <= R
    sweep = 2 * math.pi * t / 3.0 - math.pi / 2               # o angulo do ponteiro (comeca em cima)
    behind = (sweep - np.arctan2(dy, dx)) % (2 * math.pi)      # quanto o ponteiro ja passou
    trail = np.ceil(np.clip(1 - behind / 1.6, 0, 1) * 4) / 4      # o rastro em 4 degraus (cabe no GIF)

    def paint(y, x):
        if r[y, x] > R - 1.0:
            return CYAN                                       # a borda
        if abs(r[y, x] - R / 2) < 0.5 or x == int(cx) or y == int(cy):
            base = (40, 70, 110)                              # o anel do meio e a cruz
        else:
            base = (10, 14, 34)
        return mix(base, (40, 200, 150), trail[y, x] * 0.85)

    stamp(frame, face, paint)
    tip = np.zeros((H, W), bool)                              # o ponteiro
    line(tip, cx, cy, cx + (R - 1) * math.cos(sweep), cy + (R - 1) * math.sin(sweep))
    frame[tip] = (170, 255, 210)
    for n, (bx, by) in enumerate(((22.0, 9.0), (10.0, 19.0), (23.0, 21.0))):
        k = max(0.0, 1 - ((sweep - math.atan2(by - cy, bx - cx)) % (2 * math.pi)) / 2.4)
        if k > 0:
            color = mix((10, 14, 34), (MAGENTA, YELLOW, WHITE)[n], math.ceil(k * 4) / 4)
            frame[int(by):int(by) + 2, int(bx):int(bx) + 2] = color


# O mapa do mundo em quadrados de 10 graus (36 colunas de -180 a 180, 18 linhas
# de 90N a 90S): (linha, coluna inicial, coluna final) de cada faixa de terra.
LAND = (
    (1, 6, 11), (1, 12, 15), (1, 25, 31),
    (2, 1, 11), (2, 13, 15), (2, 18, 20), (2, 21, 35),
    (3, 3, 11), (3, 17, 17), (3, 18, 34),
    (4, 5, 12), (4, 17, 32),
    (5, 6, 11), (5, 17, 31),
    (6, 7, 9), (6, 16, 23), (6, 25, 30),
    (7, 8, 9), (7, 16, 22), (7, 25, 28),
    (8, 10, 12), (8, 17, 22), (8, 28, 30),
    (9, 10, 14), (9, 19, 22), (9, 29, 32),
    (10, 10, 14), (10, 19, 22), (10, 30, 32),
    (11, 11, 13), (11, 19, 21), (11, 23, 23), (11, 29, 33),
    (12, 11, 12), (12, 20, 20), (12, 29, 32),
    (13, 11, 11), (14, 11, 11),
)
WORLD = np.zeros((18, 36), bool)
for _row, _a, _b in LAND:
    WORLD[_row, _a:_b + 1] = True


def globe(frame, t):
    """Start Matchmaker: a Terra girando (uma volta por laco), inclinada, os
    continentes em ciano com a borda do lado do sol mais clara, o oceano azul
    escuro, a borda magenta, e um anel de orbita com o satelite passando na
    frente e por tras (os gabinetes ligados)."""
    cx, cy, R = 17.0, 15.0, 11.5
    spin = 2 * math.pi * t / 3.0
    tilt = math.radians(20)
    ring_tilt = math.radians(-18)

    def orbit(k):                         # o ponto k (0..1) do anel: (x, y, na frente?)
        a = 2 * math.pi * k
        x, z = math.cos(a) * (R + 4.5), math.sin(a) * (R + 4.5)
        y = z * math.sin(ring_tilt) * 0.55
        return cx + x, cy + y + math.cos(a) * 1.2, z > 0

    def draw_orbit(front):
        for k in range(160):
            x, y, near = orbit(k / 160)
            if near == front and 0 <= int(y) < H and 0 <= int(x) < W:
                frame[int(y), int(x)] = (120, 40, 110) if front else (60, 22, 70)

    draw_orbit(False)
    sat = (t / 3.0 * 2) % 1.0              # duas voltas do satelite por laco
    sx, sy, sat_front = orbit(sat)
    if not sat_front:
        frame[int(sy), int(sx)] = (90, 70, 40)
    stamp(frame, disc(cx, cy, R + 0.4), (6, 16, 46))
    yy, xx = np.mgrid[0:H, 0:W]
    nx, ny = (xx - cx) / R, (yy - cy) / R
    inside = nx * nx + ny * ny <= 1.0
    for y, x in zip(*np.nonzero(inside)):
        px, py = nx[y, x], ny[y, x]
        pz = math.sqrt(max(0.0, 1 - px * px - py * py))
        gy = py * math.cos(tilt) + pz * math.sin(tilt)
        gz = -py * math.sin(tilt) + pz * math.cos(tilt)
        lat = math.asin(max(-1.0, min(1.0, -gy)))
        lon = (math.atan2(px, gz) - spin) % (2 * math.pi)
        row = min(17, int((math.pi / 2 - lat) / math.radians(10)))
        col = int(lon / math.radians(10)) % 36
        light = -px * 0.6 - py * 0.5 + pz * 0.6          # o sol vem da esquerda de cima
        if WORLD[row, col]:
            frame[y, x] = WHITE if light > 0.75 else (CYAN if light > 0.1 else (10, 110, 140))
        else:
            frame[y, x] = (14, 40, 90) if light > 0.4 else (6, 16, 46)
    frame[disc(cx, cy, R + 0.4) & ~disc(cx, cy, R - 0.6)] = MAGENTA   # a borda
    draw_orbit(True)
    if sat_front:
        frame[int(sy) - 1:int(sy) + 1, int(sx) - 1:int(sx) + 1] = YELLOW


# A palavra e o desenho de cada animacao.
ANIMS = {
    "marquee-fliperos": (BRAND, palm, None),
    "marquee-menu-frontend": ("FRONTEND", joystick, None),
    "marquee-menu-setup": ("SETUP", gears, None),
    "marquee-menu-desktop": ("DESKTOP", desktop, None),
    "marquee-menu-shell": ("SHELL", shell, None),
    "marquee-menu-power": ("POWER", power, None),
    "marquee-menu-achievements": ("CHEEVOS", trophy, None),
    "marquee-menu-matchmaker": ("MATCHMAKER", globe, None),
}


# -- Os glitches ---------------------------------------------------------------------
GLITCHES = [(17, 4), (43, 3), (61, 5)]    # (quadro inicial, quantos quadros)


def glitch(frame, mask, x0, i, rnd, st):
    on = [g for g in GLITCHES if g[0] <= i < g[0] + g[1]]
    if not on:
        return frame
    out = frame.copy()
    region = slice(x0 - 4, W)
    # separacao de cor: uma copia ciano a esquerda e uma magenta a direita
    k = rnd.choice((1, 2))
    shifted_l = np.roll(mask, -k, axis=1)
    shifted_r = np.roll(mask, k, axis=1)
    out[shifted_l & ~mask] = CYAN
    out[shifted_r & ~mask] = MAGENTA
    # fatias deslocadas (poucas e curtas: a palavra continua legivel)
    for _ in range(rnd.randint(1, 2)):
        y0 = rnd.randrange(st['y'] - 1, st['y'] + st['rows'])
        h = rnd.randint(1, 2)
        dx = rnd.choice((-1, 1)) * rnd.randint(2, 4)
        out[y0:y0 + h, region] = np.roll(out[y0:y0 + h, region], dx, axis=1)
    # ruido: blocos e pixels soltos
    for _ in range(rnd.randint(2, 4)):
        x, y = rnd.randrange(x0 - 4, W - 3), rnd.randrange(2, H - 2)
        out[y:y + 1, x:x + rnd.randint(2, 6)] = rnd.choice((CYAN, MAGENTA, WHITE))
    return out


def frame_at(i, mask, x0, painter, st, os_x=None):
    t = i / FPS
    frame = np.zeros((H, W, 3), np.uint8)
    sun(frame)
    painter(frame, t)
    ys, xs = np.nonzero(mask)
    for y, x in zip(ys, xs):
        frame[y, x] = chrome(y, st, os_x is not None and x >= os_x)
    # a linha de varredura descendo pelo texto (2 voltas no laco)
    sy = st['y'] - 2 + int((t * 2 / 3.0 % 1.0) * st['scan'])
    if 0 <= sy < H:
        row = frame[sy, x0 - 2:]
        lit = row.sum(1) > 0
        row[lit] = WHITE
        row[~lit] = (40, 25, 70)
    # o horizonte neon embaixo do texto
    frame[H - 2, x0 - 2:W - 2] = PURPLE
    if (i // 3) % 2:
        frame[H - 2, x0 - 2 + (i * 3) % (W - x0)] = CYAN
    return glitch(frame, mask, x0, i, random.Random(i * 7919), st)


def palettize(frames):
    colors = {(0, 0, 0): 0}
    for f in frames:
        for c in np.unique(f.reshape(-1, 3), axis=0):
            colors.setdefault(tuple(int(v) for v in c), len(colors))
    if len(colors) > 256:
        raise SystemExit('%d cores: mais que um GIF comporta' % len(colors))
    pal = [0] * 768
    for c, k in colors.items():
        pal[k * 3:k * 3 + 3] = c
    table = {(c[0] << 16 | c[1] << 8 | c[2]): k for c, k in colors.items()}
    out = []
    for f in frames:
        key = f[..., 0].astype(np.uint32) << 16 | f[..., 1].astype(np.uint32) << 8 | f[..., 2]
        im = Image.fromarray(np.vectorize(table.__getitem__, otypes=[np.uint8])(key), 'P')
        im.putpalette(pal)
        out.append(im)
    return out, len(colors)


def led_sim(a, scale=6):
    img = np.kron(a, np.ones((scale, scale, 1), np.uint8)).astype(np.float32)
    yy, xx = np.mgrid[0:H * scale, 0:W * scale]
    cx, cy = (xx % scale) - (scale - 1) / 2, (yy % scale) - (scale - 1) / 2
    dot = np.clip(1.5 - np.hypot(cx, cy) / (scale * 0.42), 0, 1)
    return Image.fromarray(np.clip(img * dot[..., None], 0, 255).astype(np.uint8), 'RGB')


def render(name):
    word, painter, x0 = ANIMS[name]
    if x0 is None:                        # a palavra no meio da area dela
        left, right = style(word).get('area', AREA)
        x0 = int(left + (right - left - word_width(word)) // 2)
    mask = word_mask(word, x0)
    os_x = os_start(word, x0)
    return [frame_at(i, mask, x0, painter, style(word), os_x) for i in range(N)]


def main(argv):
    out = argv[1] if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'config', 'web')
    prev = os.environ.get('PREVIEW')
    sheets = []
    for name in ANIMS:
        arrays = render(name)
        frames, ncolors = palettize(arrays)
        path = os.path.join(out, name + '.gif')
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=round(1000 / FPS),
                       loop=0, disposal=1, optimize=False)
        print('%s: %d quadros, %d cores, %d bytes' % (path, N, ncolors, os.path.getsize(path)))
        if prev:
            sheets.append([arrays[k] for k in (0, 18, 37, 56)])
            big = [led_sim(a) for a in arrays]
            os.makedirs(prev, exist_ok=True)
            big[0].save(os.path.join(prev, name + '-led.gif'), save_all=True, append_images=big[1:],
                        duration=round(1000 / FPS), loop=0)
    if prev:
        sheet = Image.new('RGB', (W * 3 * 4, H * 3 * len(sheets)), (30, 30, 30))
        for r, row in enumerate(sheets):
            for c, a in enumerate(row):
                sheet.paste(Image.fromarray(np.kron(a, np.ones((3, 3, 1), np.uint8)), 'RGB'),
                            (c * W * 3, r * H * 3))
        sheet.save(os.path.join(prev, 'marquee-anims-sheet.png'))


if __name__ == '__main__':
    sys.exit(main(sys.argv))
