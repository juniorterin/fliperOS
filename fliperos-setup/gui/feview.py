# O desenho do frontend do FliperOS (gui/fliperos-frontend): os tres modos
# (lista, tela cheia, grade) e o que fica por cima deles (o guia dos
# controles, o menu do jogo, a pagina "+", os filtros, as categorias, o menu
# do Tab, o Classify, o Rename e a pergunta de sair). draw(fe, agora) desenha
# em fe.back, a tela logica de 320x240.

import colorsys
import contextlib
import math
import os
import random
import re
import sys
import time
import zlib

import pygame

import fedata
import theme as T
import tiny
import widgets as W

SX, SW = T.SAFE_X, T.SAFE_W
WW, HH = T.WIDTH, T.HEIGHT
# Os dialogos (o guia, o menu do jogo, as paginas por cima da lista) tem a
# largura da tela de 320: numa tela larga (theme.set_screen) so o fundo se
# espalha, e eles ficam no meio (dialog_space).
DIALOG_W = 320


@contextlib.contextmanager
def dialog_space(surface):
    """(superficie, dx) onde um dialogo se desenha: numa tela larga, a faixa
    de DIALOG_W no meio de surface, com WW, SX e SW (e os do tema) dessa
    faixa enquanto ele desenha; senao a propria surface e 0."""
    global WW, SW
    if WW <= DIALOG_W or T.VERTICAL is not None:
        yield surface, 0
        return
    dx = (WW - DIALOG_W) // 2
    saved = WW, SW, T.WIDTH, T.SAFE_W
    WW = T.WIDTH = DIALOG_W
    SW = T.SAFE_W = DIALOG_W - 2 * SX
    DIALOG_WIDE.append(saved)
    try:
        yield surface.subsurface((dx, 0, DIALOG_W, HH)), dx
    finally:
        DIALOG_WIDE.pop()
        WW, SW, T.WIDTH, T.SAFE_W = saved


DIALOG_WIDE = []           # as medidas da tela larga, dentro de dialog_space


def page_room():
    """A largura do nome no cabecalho de uma pagina (240 em 320)."""
    return (DIALOG_WIDE[-1][0] if DIALOG_WIDE else WW) - 80


def page_frame(ui, title):
    """O cabecalho de uma pagina (W.frame: o nome e as faixas): sempre na
    largura toda da tela, tambem de dentro de dialog_space."""
    global WW, SW
    parent = ui.get_parent()
    if not DIALOG_WIDE or parent is None:
        W.frame(ui, {}, title, [])
        return
    narrow = WW, SW, T.WIDTH, T.SAFE_W
    WW, SW, T.WIDTH, T.SAFE_W = DIALOG_WIDE[-1]
    try:
        W.frame(parent, {}, title, [])
    finally:
        WW, SW, T.WIDTH, T.SAFE_W = narrow


# ── Imagens ────────────────────────────────────────────────────────

LIST_PW, LIST_SH = 100, 74  # a imagem do modo lista (4:3); a lista fica com o resto da largura
GRID_COLS = 3              # a grade (o COLS do fliperos-frontend)
PRELOAD_ROWS = 3           # fileiras da grade com o video pronto, antes e depois


def grid_geom(fe):
    """(miniatura, a escolhida, fileiras, espaco): 4:3, ou 3:4 com o
    monitor em pe (orientation=vertical-* no fliperos.conf)."""
    if getattr(fe, "vertical", False):
        return (54, 72), (72, 96), (3 if T.VERTICAL else 2), 14
    if WW <= 320 and HH <= 240:
        return (80, 60), (112, 84), 2, 10
    return grid_wide()[:4]


def grid_cols(fe):
    """As colunas da grade: 3 no tubo e em pe; numa tela larga, as que
    couberem sem a miniatura encolher (o COLS do fliperos-frontend)."""
    if getattr(fe, "vertical", False) or (WW <= 320 and HH <= 240):
        return GRID_COLS
    return grid_wide()[4]


def grid_wide():
    """A grade de uma tela maior que 320x240 (theme.set_screen): duas
    fileiras de miniaturas 4:3 na altura que sobra entre o cabecalho e os
    textos do jogo, e tantas colunas quantas couberem perdendo no maximo um
    decimo do tamanho (a grade enche a largura em vez de sobrar dos lados)."""
    key = (SW, HH)
    if GRID_WIDE.get("key") != key:
        gap, aw = 10, SW - 16                   # (a barra de rolagem no canto)
        th_h = (HH - 46 - 18 - 38) // 2 - 4     # dos 38 do topo ate os textos
        sizes = []
        for cols in range(GRID_COLS, 9):
            tw = (aw - (cols - 1) * gap) // cols
            sizes.append((min(th_h, tw * 3 // 4), cols))
        best = max(th for th, _ in sizes)
        th, cols = [s for s in sizes if s[0] >= best * 9 // 10][-1]
        tw = th * 4 // 3
        GRID_WIDE.update(key=key, geom=((tw, th), (tw * 7 // 5, th * 7 // 5), 2, gap, cols))
    return GRID_WIDE["geom"]


GRID_WIDE = {}
SLIDE = 0.3                # segundos da troca de romlist
CACHE = 400              # imagens e caminhos guardados (os mais antigos saem)


def remember(fe, key, value):
    fe.media[key] = value
    while len(fe.media) > CACHE:
        del fe.media[next(iter(fe.media))]
    return value


def media(fe, game, kind):
    """O arquivo de midia do jogo (fedata), guardado: procurar no disco a
    cada quadro deixava a troca de jogo lenta."""
    key = ("path", kind, game["_system"]["key"], game["Name"])
    if key in fe.media:
        return fe.media[key]
    return remember(fe, key, fe.lib.media(game, kind))


def load(path, w, h, how):
    """O arquivo lido e ajustado a w x h (fit: inteira; cover: cortada
    para encher); serve tambem a thread que adianta os proximos jogos."""
    try:
        img = pygame.image.load(path)
    except (pygame.error, OSError):
        return None
    iw, ih = img.get_size()
    k = (max if how == "cover" else min)(w / iw, h / ih)
    size = (max(1, round(iw * k)), max(1, round(ih * k)))
    try:                       # (a PNG de paleta nao suaviza: fica o simples)
        img = pygame.transform.smoothscale(img, size)
    except ValueError:
        img = pygame.transform.scale(img, size)
    if how == "cover":
        x, y = (size[0] - w) // 2, (size[1] - h) // 2
        img = img.subsurface((max(0, x), max(0, y), min(w, size[0]), min(h, size[1]))).copy()
    return img


def image(fe, path, w, h, how="fit"):
    """A imagem do arquivo ajustada a w x h, guardada para os proximos
    quadros. A que a thread de adiantar ja leu (fe.ready) so e convertida."""
    if not path:
        return None
    key = (path, w, h, how)
    if key in fe.media:
        img = fe.media.pop(key)
        fe.media[key] = img
        return img
    img = fe.ready.pop(key, None) if key in fe.ready else load(path, w, h, how)
    if img is not None and pygame.display.get_surface():
        img = img.convert_alpha()
    return remember(fe, key, img)


def wanted(fe, game):
    """As imagens que o modo de agora desenha para o jogo (caminho, w, h,
    modo): o que a thread de adiantar le antes do cursor chegar nele."""
    out = []
    shot = media(fe, game, "snap") or media(fe, game, "box")
    cover = media(fe, game, "box") or media(fe, game, "snap")
    logo = media(fe, game, "logo")
    if fe.mode == "list":
        _, (_, _, pw, ph) = list_geom()
        out += [(shot, pw - 4, ph - 4, "cover"), (logo, min(pw - 8, 200), 28, "fit")]
    elif fe.mode == "full":
        right = wheel_geom()["left"] - 8
        out += [(shot, WW, HH, "cover"), (logo, WHEEL_SRC[0], WHEEL_SRC[1], "fit"),
                (logo, min(200, right - SX), 44, "fit")]
    else:
        snap = media(fe, game, "snap")
        tile, big, _, _ = grid_geom(fe)
        for (w, h), pad in ((tile, 2),):
            out.append((snap, w - pad, h - pad, "cover") if snap else (cover, w - pad, h - pad, "fit"))
        out.append((logo, 110, 30, "fit"))
    return [k for k in out if k[0]]


def ease(fe, name, target, now, speed=16.0, reach=6):
    """O valor que corre ate target (a rolagem animada); de longe (um salto
    de pagina, de letra) ele comeca a reach do destino."""
    v, last = fe.anim.get(name, (target, now))
    if fe.shot:                # os prints do --shot: ja no lugar
        v = target
    if abs(target - v) > reach:
        v = target - reach if target > v else target + reach
    v += (target - v) * min(1.0, max(0.0, now - last) * speed)
    if abs(target - v) < 0.01:
        v = target
    fe.anim[name] = (v, now)
    return v


def spring(fe, name, target, now, omega=16.0):
    """Como ease, mas com velocidade: uma mola sem balanco (a solucao exata,
    igual em qualquer taxa de quadros). Sai devagar, acelera e para devagar
    no destino, sem passar dele, tambem quando o destino muda no meio."""
    x, v, last = fe.anim.get(name, (target, 0.0, now))
    if fe.shot:
        x, v = target, 0.0
    t = min(0.1, max(0.0, now - last))
    e = x - target
    k = math.exp(-omega * t)
    e, v = (e + (v + omega * e) * t) * k, (v - omega * (v + omega * e) * t) * k
    if abs(e) < 0.002 and abs(v) < 0.02:
        e, v = 0.0, 0.0
    fe.anim[name] = (target + e, v, now)
    return target + e


def video_frame(fe, game, w, h):
    """O quadro de agora do video do jogo em w x h (fevideo.py), ou None:
    sem video, sem o ffmpeg, ou enquanto o primeiro quadro nao chega (a
    imagem fica no lugar)."""
    if not getattr(fe, "video_ok", False):
        return None
    key = ("video", game["_system"]["key"], game["Name"])
    if key not in fe.media:
        fe.media[key] = fe.lib.video(game)
    fe.video_used = True
    frame = fe.player.request(fe.media[key], w, h, fe.abs_now)
    if not frame:
        return None
    return pygame.image.frombuffer(frame, (w, h), "RGB")


# O chuvisco de TV fora do ar, no lugar do jogo sem video e sem imagem:
# STATIC_FRAMES quadros de ruido cinza por tamanho (feitos uma vez, em
# paleta de 8 bits), sorteados a 30 por segundo, e a faixa clara que rola de
# cima para baixo como na TV. Sem som.
STATIC_FRAMES = 10
STATIC_GRAYS = [(round(16 + 200 * (i / 255) ** 1.4),) * 3 for i in range(256)]
_static = {}


def static(fe, w, h, salt=0):
    """O quadro de agora do chuvisco em w x h (salt: um diferente para cada
    miniatura da grade). No --shot, sempre o mesmo."""
    if w <= 0 or h <= 0:
        return None
    frames = _static.get((w, h))
    if frames is None:
        frames = []
        for k in range(STATIC_FRAMES):
            surf = pygame.image.frombytes(random.Random(k * 7919 + w * 31 + h).randbytes(w * h), (w, h), "P")
            surf.set_palette(STATIC_GRAYS)
            frames.append(surf.convert() if pygame.display.get_surface() else surf)
        if len(_static) > 24:
            _static.clear()
        _static[(w, h)] = frames
    now = getattr(fe, "abs_now", None) or time.monotonic()
    tick = 0 if getattr(fe, "shot", False) else int(now * 30)
    img = frames[random.Random(tick * 131 + salt).randrange(STATIC_FRAMES)].copy()
    band = max(2, h // 6)
    y = 0 if getattr(fe, "shot", False) else int(now * h / 2.5) % (h + band) - band
    img.fill((22, 22, 22), (0, y, w, band), special_flags=pygame.BLEND_RGB_ADD)
    return img


def picture(fe, game, w, h):
    """O video do jogo e, sem ele, a imagem (a tela, ou a capa); sem as
    duas, o chuvisco (o jogo que falta no gabinete fica sem nada)."""
    return video_frame(fe, game, w, h) or image(
        fe, media(fe, game, "snap") or media(fe, game, "box"), w, h, "cover") or (
        None if game.get("_missing") else static(fe, w, h))


def blit_center(surf, img, x, y, w, h):
    if img:
        surf.blit(img, (x + (w - img.get_width()) // 2, y + (h - img.get_height()) // 2))


def tile_frame(surf, rect, on, now):
    x, y, w, h = rect
    W.block(surf, rect, T.BG_DEEP, T.PURPLE if on else None)
    if on:
        W.glow(surf, (x + 2, y + 2, w - 4, h - 4), {"now": now})


def fit(s, w):
    s = s.upper()
    while s and W.width(s) > w:
        s = s[:-1]
    return s


# ── Icones ─────────────────────────────────────────────────────────

def arrow(surf, cx, cy, d, color, size=6):
    dx, dy = d
    pts = [(cx + dx * size, cy + dy * size), (cx - dy * size - dx * 2, cy + dx * size - dy * 2),
           (cx + dy * size - dx * 2, cy - dx * size - dy * 2)]
    pygame.draw.polygon(surf, color, pts)


# As setas que piscam (ha mais para la, o FT, a fileira de baixo, os
# jogadores): todas no mesmo passo e na mesma fase, 0,4 s acesas e 0,4 s apagadas.
# (O frontend em HTML tem o mesmo, sdk/pixel/view.js.)
ARROW_BLINK = 2.5


def blink_on(now):
    """A fase acesa das setas que piscam (a mesma em todas as telas)."""
    return int(now * ARROW_BLINK) % 2 == 0


def ft_arrows(ui, cx, ty, size, up, down, now):
    """As setas do FT (o PLAY ONLINE do frontend e o cartao do Matchmaker):
    grandes, em cima e embaixo do azulejo, fora da moldura, em pixels inteiros
    (nitidas no tubo). A que ainda anda pisca em rosa (blink_on); a do limite
    fica apagada, parada."""
    lit = blink_on(now)
    for i in range(6):
        if not up or lit:
            pygame.draw.line(ui, T.PINK if up else T.LINE, (cx - i, ty - 9 + i), (cx + i, ty - 9 + i))
        if not down or lit:
            pygame.draw.line(ui, T.PINK if down else T.LINE, (cx - i, ty + size + 8 - i), (cx + i, ty + size + 8 - i))


def star(surf, cx, cy, color, r=7, outline=False, rot=0.0):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + rot + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    pygame.draw.polygon(surf, color, pts, 1 if outline else 0)


def play_icon(surf, cx, cy, c, s=1.0):
    """O triangulo do PLAY; s o amplia ou encolhe em torno de (cx, cy), em pixels inteiros."""
    pygame.draw.polygon(surf, c, [(cx - round(7 * s), cy - round(10 * s)), (cx - round(7 * s), cy + round(10 * s)),
                                  (cx + round(10 * s), cy)])


def plus_icon(surf, cx, cy, c, ang=0.0):
    """O "+" (5 de grossura, 21 de ponta a ponta); ang (radianos) o gira em
    torno do centro. Em 0 e nas voltas de um quarto e o desenho de quadrados,
    sem borda serrilhada."""
    if abs(math.sin(2 * ang)) < 0.02:
        surf.fill(c, (cx - 2, cy - 10, 5, 21))
        surf.fill(c, (cx - 10, cy - 2, 21, 5))
        return
    w, n = 2.5, 10.5
    cross = [(-w, -n), (w, -n), (w, -w), (n, -w), (n, w), (w, w), (w, n), (-w, n), (-w, w), (-n, w), (-n, -w), (-w, -w)]
    s, k = math.sin(ang), math.cos(ang)
    pygame.draw.polygon(surf, c, [(cx + 0.5 + x * k - y * s, cy + 0.5 + x * s + y * k) for x, y in cross])


# O link: um globo de linhas verdes (apagado quando ninguem joga o jogo em
# outro gabinete, aceso, com tres nos brancos, quando alguem joga) e os
# gabinetes do link, acesos os que estao nele.
GREEN_DIM, GREEN_MID = (0x2E, 0x5E, 0x40), (0x3C, 0xB0, 0x5C)


_globes = {}
# O globo pequeno (a lista, r ate 6), pixel a pixel: o contorno, o equador e
# um meridiano em lente. Reduzido, o desenho grande vira um borrao.
GLOBE_SMALL = ("...#####...",
               ".##..#..##.",
               ".#..#.#..#.",
               "#..#...#..#",
               "#..#...#..#",
               "###########",
               "#..#...#..#",
               "#..#...#..#",
               ".#..#.#..#.",
               ".##..#..##.",
               "...#####...")


def globe_small(c, lit):
    img = pygame.Surface((11, 11), pygame.SRCALPHA)
    if lit:
        pygame.draw.circle(img, (*c[:3], 70), (5, 5), 5)
    for y, line in enumerate(GLOBE_SMALL):
        for x, ch in enumerate(line):
            if ch == "#":
                img.set_at((x, y), c)
    return img


def globe_icon(surf, cx, cy, r, lit, unlit=None):
    """O globo do link: pequeno, o desenho a mao (GLOBE_SMALL); grande,
    desenhado 4 vezes maior e reduzido com suavizacao (linhas finas, sem
    degraus), com duas latitudes. Aceso, o fundo um pouco cheio."""
    c = T.GREEN if lit else (unlit or GREEN_DIM)
    key = (r, tuple(c), bool(lit))
    img = _globes.get(key)
    if img is None and r <= 6:
        img = _globes[key] = globe_small(c, lit)
    if img is None:
        k, size = 4, 2 * r + 1
        big = pygame.Surface((size * k, size * k), pygame.SRCALPHA)
        o, R, w = size * k / 2, r * k + k / 2 - 1, k
        if lit:
            pygame.draw.circle(big, (*c[:3], 60), (o, o), R)
        pygame.draw.circle(big, c, (o, o), R, w)
        mw = R * (0.55 if r < 8 else 0.5)
        pygame.draw.ellipse(big, c, (o - mw, o - R, 2 * mw, 2 * R), w)
        pygame.draw.line(big, c, (o - R, o), (o + R, o), w)
        if r >= 8:
            pygame.draw.line(big, c, (o, o - R), (o, o + R), w)
            for dy in (-0.5, 0.5):
                half = R * 0.84
                pygame.draw.line(big, c, (o - half, o + dy * R), (o + half, o + dy * R), w)
        img = _globes[key] = pygame.transform.smoothscale(big, (size, size))
    surf.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2))


def link_mark(fe, g):
    """None: o jogo nao tem link. False: tem, e ninguem joga. True: alguem joga."""
    f = getattr(fe, "link_mark", None)
    return f(g) if f and g else None


def link_kind(fe, g):
    """"link" (o jogo liga gabinetes), "net" (net play: mais jogadores do que controles) ou None."""
    f = getattr(fe, "link_kind", None)
    return f(g) if f and g else None


def link_party(fe, g):
    f = getattr(fe, "link_party", None)
    return f(g) if f and g else None


def link_parties(fe, g):
    f = getattr(fe, "link_parties", None)
    return f(g) if f and g else []


def link_badge(fe, ui, g, x, y, w, h):
    """A marca do link no canto da miniatura (a grade e a tela cheia): o globo
    e, se alguem joga o jogo, os gabinetes da festa na beirada de baixo."""
    lit = link_mark(fe, g)
    if lit is None:
        return
    ui.fill((0x10, 0x12, 0x18), (x, y, 13, 13))
    if link_kind(fe, g) == "net":
        pads_icon(ui, x + 6, y + 6, lit, small=True)
    else:
        globe_icon(ui, x + 6, y + 6, 5, lit)
    party = link_party(fe, g) if lit else None
    if party and h >= 30:
        ui.fill((0x10, 0x12, 0x18), (x, y + h - 11, w, 11))
        cabinet_row(ui, x + 3, y + h - 9, party["used"], party["max"] or 1, w=5, h=7, gap=1)


GLINT = (210, 255, 225)          # o verde claro do brilho (a onda dos gabinetes, o pulso do PLAY)


def cabinet_icon(surf, x, y, w, h, lit, hit=False):
    """Um gabinetezinho: a tela e o painel (aceso: verde e ciano). hit: a onda
    de energia passa por ele (mais claro; o apagado acende fraquinho)."""
    if lit:
        c, screen = (GLINT, (255, 255, 255)) if hit else (T.GREEN, T.CYAN)
    else:
        c, screen = (T.COMMENT, T.LINE) if hit else (T.LINE, T.BG_DEEP)
    pygame.draw.rect(surf, c, (x, y, w, h), 1)
    surf.fill(screen, (x + 1, y + 1, w - 2, h // 2 - 1))
    pygame.draw.line(surf, c, (x + 1, y + h // 2 + 1), (x + w - 2, y + h // 2 + 1))
    surf.fill(c, (x + w // 2, y + h // 2 + 3, 1, 1))


def cabinet_row(surf, x, y, filled, total, you=None, w=5, h=8, gap=1, clock=None):
    """Os gabinetes de um link, da esquerda: `filled` acesos, o resto apagado;
    `you` (de 0) leva o aro rosa: o lugar deste gabinete. clock (o relogio do
    menu do jogo): uma onda de energia corre pela fileira, ate pelas vagas
    vazias. Devolve onde acaba."""
    wave = (clock * 7) % (total + 5) if clock is not None else None
    for i in range(total):
        cabinet_icon(surf, x + i * (w + gap), y, w, h, i < filled, wave is not None and 0 <= wave - i < 1.6)
    if you is not None:
        pygame.draw.rect(surf, T.PINK, (x + you * (w + gap) - 2, y - 2, w + 4, h + 4), 1)
    return x + total * (w + gap) - gap


def person_icon(surf, x, y, lit, color=None, dy=0):
    """Um jogador (10x12): a cabeca e os ombros; aceso, verde. dy o sobe ou desce."""
    c = color or (T.GREEN if lit else T.LINE)
    pygame.draw.circle(surf, c, (x + 5, y + 3 + dy), 3)
    surf.fill(c, (x + 1, y + 7 + dy, 9, 5))


def slots_row(surf, x, y, used, total, ring=None, step=14, clock=None):
    """Os jogadores de um jogo de net play: `used` acesos (os ja ocupados) e o
    resto apagado; ring = (primeiro, quantos), de 1, leva o aro rosa: os
    lugares deste gabinete (um por controle). clock (o relogio do menu do
    jogo): os acesos levantam um pixel em onda (ola). Devolve onde acaba."""
    for i in range(total):
        up = clock is not None and i < used and math.sin(2 * math.pi * (clock / 1.2 - i * 0.18)) > 0.55
        person_icon(surf, x + i * step, y, i < used, dy=-1 if up else 0)
    if ring:
        first, take = ring
        # 2 pixels livres dos quatro lados (o boneco ocupa x+1..x+9, y..y+11).
        pygame.draw.rect(surf, T.PINK, (x + (first - 1) * step - 2, y - 3, (take - 1) * step + 15, 18), 1)
    return x + total * step - (step - 10)


def pads_icon(surf, cx, cy, lit=True, small=False):
    """O net play: dois controles ligados por uma linha (small: o da lista)."""
    c = T.CYAN if lit else T.LINE
    link = T.GREEN if lit else GREEN_DIM
    if small:
        pygame.draw.rect(surf, c, (cx - 5, cy + 1, 5, 4), 1)
        pygame.draw.rect(surf, c, (cx, cy - 4, 5, 4), 1)
        pygame.draw.lines(surf, link, False, [(cx - 3, cy), (cx - 3, cy - 1), (cx + 1, cy - 1)])
        return
    pygame.draw.rect(surf, c, (cx - 9, cy + 1, 8, 6), 1)
    pygame.draw.rect(surf, c, (cx + 1, cy - 8, 8, 6), 1)
    pygame.draw.lines(surf, link, False, [(cx - 5, cy), (cx - 5, cy - 1), (cx + 2, cy - 1)])


def menu_icon(surf, cx, cy, c):
    for dy in (-4, 0, 4):
        surf.fill(c, (cx - 5, cy + dy - 1, 11, 2))


def back_icon(surf, cx, cy, c):
    pygame.draw.polygon(surf, c, [(cx - 6, cy), (cx - 1, cy - 5), (cx - 1, cy + 5)])
    surf.fill(c, (cx - 1, cy - 2, 7, 4))


def chevrons(surf, cx, cy, c, up):
    """As duas setas da pagina, centradas em (cx, cy): cada uma um V de 2
    pixels de grossura, 5 pixels uma da outra (de cy - 6 a cy + 6)."""
    s = -1 if up else 1
    for k in (0, 1):
        tip = cy + s * (3 - 5 * k)
        pygame.draw.polygon(surf, c, [(cx - 5, tip - 4 * s), (cx, tip + s), (cx + 5, tip - 4 * s),
                                      (cx + 5, tip - 2 * s), (cx, tip + 3 * s), (cx - 5, tip - 2 * s)])


def funnel(surf, cx, cy, c):
    pygame.draw.polygon(surf, c, [(cx - 6, cy - 5), (cx + 6, cy - 5), (cx + 1, cy + 1), (cx + 1, cy + 6),
                                  (cx - 1, cy + 6), (cx - 1, cy + 1)])


# ── O modo comercial ──────────────────────────────────────────────
# O indicador (Tab > Frontend options > Commercial mode): na lista debaixo
# dos icones dos comandos, na tela cheia no canto de cima a esquerda, na
# grade no canto de baixo a direita.

COIN_W, COIN_H = 80, 30
COIN_CREAM, COIN_GLASS = (236, 232, 218), (178, 176, 170)
COIN_CYCLE = 1.6                              # segundos de uma ficha entrando
# A placa (17x18; com a chapa cinza, 19x20) tem a mesma folga de 3 pixels
# ate a linha da moldura (2 pixels) em cima, embaixo e a esquerda.
COIN_PLATE = (6, 6)                           # onde a placa comeca na moldura
COIN_TEXT = 27                                # onde o texto comeca


def coin_slot(x, y):
    """(x, y) do meio da fenda, no meio da faixa clara da placa que comeca
    em x, y (a faixa vai de y + 1 a y + 16; a fenda, de y + 4 a y + 13)."""
    return x + 3, y + 8


def coin_icon(ui, x, y, t):
    """A entrada de ficha da porta do gabinete: numa moldura preta sobre a
    chapa cinza, a faixa clara com a fenda fina e, ao lado, a janelinha
    iluminada."""
    px, py = x, y
    pygame.draw.rect(ui, (112, 114, 120), (px - 1, py - 1, 19, 20), 1)   # a chapa da porta
    ui.fill(T.SPACE, (px, py, 17, 18))
    ui.fill(COIN_CREAM, (px + 1, py + 1, 5, 16))
    sx, sy = coin_slot(px, py)
    # A fenda, centrada na faixa: a largura e a espessura da ficha de lado.
    ui.fill(T.SPACE, (sx - 1, sy - 4, 3, 10))
    ui.fill(COIN_CREAM, (px + 7, py + 1, 9, 16))
    ui.fill(COIN_GLASS, (px + 7, py + 12, 9, 5))


# A ficha prateada: a face cinza clara, o contorno e o relevo mais escuros,
# e a borda (a espessura) no cinza do meio.
COIN_FACE, COIN_LINE, COIN_EDGE = (214, 216, 222), (150, 153, 162), (128, 131, 140)


def coin_moving(ui, x, y, t):
    """A ficha, um pouco de lado (a face e a espessura dela), vem da
    esquerda (passa por cima da moldura), chega na fenda, termina de virar
    (so a espessura) e some nela."""
    sx, sy = coin_slot(x, y)
    p = (t % COIN_CYCLE) / COIN_CYCLE
    # A altura e a da fenda (10, de sy - 4 a sy + 5): a ficha entra justa.
    h, thick = 10, 3
    if p < 0.3:                               # vem deslizando
        k = p / 0.3
        cx, face = round(x - 14 + (sx - x + 14) * (1 - (1 - k) ** 2)), 7
    elif p < 0.45:                            # termina de virar e entra
        cx, face = sx, round(7 - (p - 0.3) / 0.15 * 7)
    else:
        return
    w = face + thick
    coin = pygame.Surface((w, h), pygame.SRCALPHA)
    # A espessura: a mesma elipse, atras, deslocada para a direita.
    pygame.draw.ellipse(coin, COIN_EDGE, (thick, 0, max(2, face), h))
    coin.fill(COIN_EDGE, (max(1, face // 2), 1, thick, h - 2))
    if face >= 2:
        pygame.draw.ellipse(coin, COIN_FACE, (0, 0, face, h))
        if face >= 5:
            pygame.draw.ellipse(coin, COIN_LINE, (0, 0, face, h), 1)
            coin.fill(COIN_LINE, (face // 2, 4, 1, 3))   # o relevo
    # Espelhada: a espessura a esquerda, a face a direita (o giro e para la).
    ui.blit(pygame.transform.flip(coin, True, False), (cx - w // 2, sy - 4))


def clock_icon(ui, cx, cy, color, t):
    """O relogio: o ponteiro dos segundos da a volta em 4 s."""
    pygame.draw.circle(ui, color, (cx, cy), 7, 2)
    ui.fill(color, (cx - 1, cy - 10, 3, 2))
    pygame.draw.line(ui, color, (cx, cy), (cx, cy - 4))
    a = t * math.pi / 2
    pygame.draw.line(ui, color, (cx, cy), (cx + round(5 * math.sin(a)), cy - round(5 * math.cos(a))))


def time_left(seconds):
    """O tempo que resta no indicador: MIN, SEC no ultimo minuto, e horas
    com muitas fichas."""
    if seconds < 60:
        return "%d SEC" % math.ceil(seconds)
    minutes = math.ceil(seconds / 60)
    return "%d MIN" % minutes if minutes < 100 else "%dH%02d" % divmod(minutes, 60)


def coin_box(fe, ui, x, y, t):
    """Sem tempo: a ficha entrando na fenda e o INSERT COIN piscando (mais
    rapido logo depois de um jogo pedido sem ficha). Com tempo: o relogio e
    o que resta, piscando logo depois da ficha e no ultimo minuto (vermelho).
    Tudo numa moldura."""
    left = fe.left()
    W.block(ui, (x, y, COIN_W, COIN_H), T.BG_DEEP, None)
    if left <= 0:
        nag = time.monotonic() - getattr(fe, "nag_at", 0.0) < 1.5
        on = int(t * (6 if nag else 2)) % 2 == 0
        coin_icon(ui, x + COIN_PLATE[0], y + COIN_PLATE[1], t)
        if on:
            W.text(ui, "INSERT", T.YELLOW, x + COIN_TEXT, y + 6)
            W.text(ui, "COIN", T.YELLOW, x + COIN_TEXT, y + 17)
        border = T.YELLOW if nag and on else T.PINK
    else:
        last = left < 60
        color = T.RED if last else T.GREEN
        fresh = time.monotonic() - getattr(fe, "coin_at", 0.0) < 2
        clock_icon(ui, x + 14, y + 16, color, t)
        if not (last and int(t * 2) % 2) and not (fresh and int(t * 6) % 2):
            W.text(ui, time_left(left), color, x + COIN_TEXT, y + 6)
        tiny.text(ui, "LEFT", T.COMMENT, x + COIN_TEXT, y + 19)
        border = color
    pygame.draw.rect(ui, border, (x, y, COIN_W, COIN_H), 2)
    if left <= 0:
        # A ficha por ultimo: ela vem de fora da moldura, por cima dela.
        coin_moving(ui, x + COIN_PLATE[0], y + COIN_PLATE[1], t)


# ── Os icones do Arcadeflow ────────────────────────────────────────
# O genero, o controle e os botoes de cada jogo com os icones do Arcadeflow,
# copiados em gui/icons/metapics. Sem o icone, a linha fica so com o texto.
# O icone do genero tem o nome da categoria do MAME sem pontuacao
# ("Fighter / Versus" e fighterversus.png); sem ele, o do genero principal
# (fighter.png).

METAPICS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons", "metapics")


def af_path(fe, kind, name):
    base = os.path.join(METAPICS, kind, name + ".png")
    return base if os.path.isfile(base) else None


def af_source(fe, kind, name):
    """O icone recortado do quadro transparente (so a parte solida: a sombra
    suave dos icones grandes do Arcadeflow ocupa o quadro inteiro), no tamanho
    original e sem cor. Ler o PNG e achar o recorte e o que custa (3 ms): fica
    guardado e a thread de aquecimento (warm_icons) o faz antes de o icone
    aparecer."""
    key = ("afsrc", kind, name)
    if key in fe.media:
        return fe.media[key]
    path = af_path(fe, kind, name)
    src = None
    if path:
        try:
            src = pygame.image.load(path)
            src = src.convert_alpha() if pygame.display.get_surface() else src
            rect = src.get_bounding_rect(min_alpha=180)
            src = src.subsurface(rect).copy() if rect.w and rect.h else None
        except (pygame.error, OSError, ValueError):
            src = None
    fe.media[key] = src
    return src


def warm_icons(fe):
    """Em segundo plano, na abertura: o recorte de todos os icones do Arcadeflow
    (os de genero, controle e botoes), para a primeira vez que um genero novo
    aparece na lista nao parar o quadro (visto no gabinete: 30 a 45 ms)."""
    try:
        for kind in sorted(os.listdir(METAPICS)):
            folder = os.path.join(METAPICS, kind)
            if kind.startswith("overlay") or not os.path.isdir(folder):
                continue
            for entry in sorted(os.listdir(folder)):
                if entry.endswith(".png"):
                    af_source(fe, kind, entry[:-4])
    except (OSError, RuntimeError):
        pass


def af_icon(fe, kind, name, h, color):
    """O icone, recortado do quadro transparente e na cor pedida, com h
    pixels de altura (os pequenos ficam nitidos, sem suavizar)."""
    key = ("af", kind, name, h, color)
    if key in fe.media:
        return fe.media[key]
    src = af_source(fe, kind, name)
    img = None
    if src is not None:
        try:
            w = max(1, round(src.get_width() * h / src.get_height()))
            small = src.get_height() <= 2 * h
            img = (pygame.transform.scale if small else pygame.transform.smoothscale)(src, (min(w, 4 * h), h))
            img.fill(color + (255,), special_flags=pygame.BLEND_RGBA_MULT)
        except (pygame.error, ValueError):
            img = None
    fe.media[key] = img
    return img


def af_glyph(fe, name, color):
    """O icone de genero do Arcadeflow (16x16, um quadrado branco com o
    desenho em preto) so com o desenho, na cor pedida e no tamanho
    original: pintar o quadrado inteiro virava um borrao."""
    key = ("glyph", name, color)
    if key in fe.media:
        return fe.media[key]
    path = af_path(fe, "category", name)
    img = None
    if path:
        try:
            src = pygame.image.load(path)
            out = pygame.Surface(src.get_size(), pygame.SRCALPHA)
            for y in range(src.get_height()):
                for x in range(src.get_width()):
                    r, g, b, a = src.get_at((x, y))
                    if a > 128 and r + g + b < 384:
                        out.set_at((x, y), color + (255,))
            rect = out.get_bounding_rect()
            img = out.subsurface(rect).copy() if rect.w and rect.h else None
        except (pygame.error, OSError, ValueError):
            img = None
    fe.media[key] = img
    return img


# Os generos do ScreenScraper (o que o Scraper traz) que nao tem o nome de um
# icone do Arcadeflow (os nomes vem das categorias do MAME): o icone de cada
# um. O mesmo em sdk/pixel/view.js.
GENRE_ALIASES = {
    "fighting": "fighter", "fighting2d": "fighter2d", "fighting25d": "fighter25d", "fighting3d": "fighter3d",
    "fightingversus": "fighterversus", "fightingvscoop": "fighterversuscoop",
    "racing": "race", "racingfpv": "race1stpersview", "racingtpv": "race3rdpersview",
    "motorcycleracefpv": "motorcyclerace1stpers",
    "motorcycleracetpv": "motorcyclerace3rdpers", "horseracing": "sportshorseracing",
    "roleplayinggame": "rpg", "partybasedrpg": "rpg",
    "shooterfpv": "shooter1stperson", "shootertpv": "shooter3rdperson", "shootertopview": "shooterfield",
    "sportsfootballsoccer": "sportssoccer", "sportsfootballamerican": "sportsamerfootball",
    "sportswater": "sportsswimming", "puzzleglide": "puzzlesliding", "puzzlethrow": "puzzletoss",
    "music": "musicanddance", "musicanddancing": "musicanddance", "dancing": "rhythmdance",
    "huntingandfishing": "simulationfishandhunt", "casualgame": "miscminigames", "shougi": "tabletopshouji",
}


def genre_icon(fe, game, h, color):
    cat = game.get("Category") or ""
    if not cat:
        return None
    full = re.sub(r"[^a-z0-9]", "", cat.lower())
    main = re.sub(r"[^a-z0-9]", "", cat.split("/")[0].lower())
    for name in (full, GENRE_ALIASES.get(full), main, GENRE_ALIASES.get(main), main.rstrip("s")):
        img = af_glyph(fe, name, color) if name else None
        if img and img.get_height() > h:
            # A linha pequena da tela cheia e da grade.
            w = max(1, round(img.get_width() * h / img.get_height()))
            img = pygame.transform.smoothscale(img, (w, h))
        if img:
            return img
    return None


# O icone de jogadores, no mesmo jeito dos de genero (16 pixels, cheio).
PLAYER_ICON = (
    "......####......",
    ".....######.....",
    "....########....",
    "....########....",
    "....########....",
    "....########....",
    ".....######.....",
    "......####......",
    "................",
    "...##########...",
    "..############..",
    ".##############.",
    ".##############.",
    ".##############.",
    ".##############.",
    ".##############.",
)


def players_num_x(img):
    """Onde comeca o numero de jogadores no boneco: logo depois da cabeca
    (ela vai ate a coluna 12 de 16 do PLAYER_ICON), com 1 pixel de folga."""
    return round(img.get_width() * 12 / len(PLAYER_ICON[0])) + 1


def players_icon(fe, color, h=None):
    """h: a altura pedida (o bitmap tem 16); sem h, o tamanho do bitmap."""
    key = ("players", color, h)
    if key not in fe.media:
        img = pygame.Surface((len(PLAYER_ICON[0]), len(PLAYER_ICON)), pygame.SRCALPHA)
        for y, row in enumerate(PLAYER_ICON):
            for x, c in enumerate(row):
                if c == "#":
                    img.set_at((x, y), color + (255,))
        if h and h != img.get_height():
            img = pygame.transform.smoothscale(img, (round(img.get_width() * h / img.get_height()), h))
        fe.media[key] = img
    return fe.media[key]


def lightgun_art(k):
    """A pistola (o Arcadeflow nao tem icone de lightgun) virada para a
    direita, numa grade de 64x40 com k pixels cada, em branco: o cano com a
    mira, o cabo inclinado e o guarda-mato vazado com o gatilho. Mais escura
    embaixo, como os icones do Arcadeflow (a luz vem de cima)."""
    img = pygame.Surface((64 * k, 40 * k), pygame.SRCALPHA)
    white, clear = (255, 255, 255, 255), (0, 0, 0, 0)

    def rect(x, y, w, h, r=0, c=white):
        pygame.draw.rect(img, c, (x * k, y * k, w * k, h * k), 0, round(r * k))

    def poly(points):
        pygame.draw.polygon(img, white, [(x * k, y * k) for x, y in points])

    rect(22, 8, 20, 22, 8)
    rect(27, 13, 10, 12, 4, clear)
    poly([(8, 12), (27, 12), (20, 36), (3, 36)])
    rect(2.5, 32, 17.5, 7, 3)
    rect(5, 3, 56, 13, 4)
    rect(52, 0.5, 4, 4, 1)
    poly([(30, 15), (33, 15), (32, 22), (30, 22)])
    shade = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    for y in range(shade.get_height()):
        v = round(255 - 85 * y / shade.get_height())
        shade.fill((v, v, v, 255), (0, y, shade.get_width(), 1))
    img.blit(shade, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return img


def lightgun_icon(fe, h, color):
    """A pistola com h pixels de altura: desenhada grande e reduzida com
    suavizacao, como os icones de controle do Arcadeflow ao lado dela."""
    key = ("lightgun", h, color)
    if key not in fe.media:
        img = lightgun_art(8)
        img = img.subsurface(img.get_bounding_rect()).copy()
        w = max(1, round(img.get_width() * h / img.get_height()))
        img = pygame.transform.smoothscale(img, (w, h))
        img.fill(color + (255,), special_flags=pygame.BLEND_RGBA_MULT)
        fe.media[key] = img
    return fe.media[key]


def control_icon(fe, game, h, color):
    c = (game.get("Control") or "").lower()
    name = None
    if "lightgun" in c or "gun" in c.split(","):
        return lightgun_icon(fe, h, color)
    if "trackball" in c:
        name = "control_trackball"
    elif "double joystick" in c:
        name = "control_double_joystick"
    elif "pedal" in c:
        name = "control_paddle_pedal"
    elif "paddle" in c or "dial" in c:
        name = "control_paddle"
    elif "analog" in c:
        name = "control_joystick_analog"
    elif "2-way" in c:
        name = "control_joystick_2way"
    elif "4-way" in c:
        name = "control_joystick_4way"
    elif "joystick" in c:
        name = "control_joystick_8way"
    return af_icon(fe, "overlaycontroller", name, h, color) if name else None


def buttons_icon(fe, game, h, color):
    n = (game.get("Buttons") or "").strip()
    if not n.isdigit():
        return None
    n = int(n)
    # O Arcadeflow tem 0 a 4 e 6: 5 fica no de 6.
    name = str(n if n in (0, 1, 2, 3, 4, 6) else (6 if n >= 5 else 0))
    return af_icon(fe, "overlaybuttons", name, h, color)


def control_short(control):
    """O controle em poucas letras, o que o icone nao diz: "joystick
    (8-way)" e 8-WAY, "double joystick (8-way)" e 2X 8-WAY."""
    c = control.split(",")[0].strip().lower()
    inside = re.search(r"\(([^()]*)\)", c)
    if "joystick" in c and inside:
        return ("2x " if c.startswith("double") else "") + inside.group(1)
    return c


def icon_rows(fe, game, h=10, icons_only=False):
    """[(icone ou None, texto, cor)] do genero, do controle e dos botoes e
    jogadores."""
    rows = []
    if game.get("Category"):
        rows.append((genre_icon(fe, game, h, T.CYAN), game["Category"].split(" / ")[0], T.CYAN))
    # Os jogadores: o boneco e o numero, depois do genero (o modo lista os
    # desenha a parte, por isso o icons_only os deixa de fora).
    players = (game.get("Players") or "").strip()
    if players.isdigit() and not icons_only:
        rows.append((players_icon(fe, T.GREEN, h), players, T.GREEN))
    if game.get("Control"):
        rows.append((control_icon(fe, game, h, T.PINK), control_short(game["Control"]), T.PINK))
    parts = []
    if game.get("Buttons"):
        parts.append("%s BTN" % game["Buttons"])
    if players and not players.isdigit() and not icons_only:
        parts.append("%sP" % players)
    if parts:
        rows.append((buttons_icon(fe, game, h, T.YELLOW), ", ".join(parts), T.YELLOW))
    return rows


def icon_line(fe, ui, game, x, y, right, h=10, rows=None):
    """Os icones lado a lado numa linha (a tela cheia e a grade); rows: so
    esses (a grade do modo comercial os divide em duas linhas)."""
    for img, text, color in icon_rows(fe, game, h) if rows is None else rows:
        if img:
            if x + img.get_width() > right:
                break
            ui.blit(img, (x, y))
            x += img.get_width() + 3
        label = text.upper()
        if x + tiny.width(label) > right:
            break
        x += tiny.text(ui, label, T.FG, x, y + (h - 5) // 2) + 10
    return x


# ── As informacoes do jogo ─────────────────────────────────────────

def category(game):
    return (game.get("Category") or "").split(" / ")[0]


def facts_line(game):
    parts = [p for p in (game.get("Year"), (game.get("Manufacturer") or "").split(" (")[0]) if p]
    return " ".join(parts)


rate_of = fedata.rate_of      # a nota de 0 a 100, ou None


TINY_STARS_W = 5 * 6 - 1     # as cinco estrelas da nota (TINY_STAR, 5x5, 1 pixel entre elas)


def tiny_stars(surf, x, y, rate):
    """As cinco estrelas da nota na altura da letra pequena (a estrelinha
    dos favoritos, TINY_STAR), a meia com a metade da esquerda acesa;
    devolve a largura."""
    n = round(max(0.0, min(100.0, rate)) / 10) / 2      # de meia em meia estrela
    for i in range(5):
        lit = 5 if n >= i + 1 else (3 if n > i else 0)
        for row, bits in enumerate(TINY_STAR):
            for col, b in enumerate(bits):
                if b != ".":
                    surf.fill(T.YELLOW if col < lit else T.LINE, (x + i * 6 + col, y + row, 1, 1))
    return TINY_STARS_W


def rated_facts(ui, game, x, y, w, now, color, small=False):
    """A nota (as estrelas, paradas) e depois o ano e o fabricante (o que
    nao cabe corre). small: na letra pequena; senao na normal, as estrelas no
    meio da altura dela. Sem nota so o texto; sem os dois nada (False)."""
    rate, facts = rate_of(game), facts_line(game)
    if rate is None and not facts:
        return False
    if rate is not None:
        tiny_stars(ui, x, y + (0 if small else 1), rate)
        x, w = x + TINY_STARS_W + 5, w - TINY_STARS_W - 5
    if facts and w > 8:
        img = tiny_img(facts.upper(), color) if small else text_img(facts.upper(), color)
        ticker(ui, img, x, y, w, now)
    return True


def stars(surf, x, y, rate, r=5, fx=None):
    """As cinco estrelas da nota. fx: acendem da esquerda para a direita,
    cada uma branca por um instante e depois amarela (a meia por ultimo)."""
    n = max(0.0, min(5.0, rate / 20.0))
    for i in range(5):
        cx = x + r + i * (2 * r + 4)
        star(surf, cx, y + r, T.LINE, r)
        age = fx_age(fx, 0.2 + i * STAR_GAP)
        if age < 0:
            continue
        color = (255, 255, 255) if age < 0.05 else T.YELLOW
        if n >= i + 1:
            star(surf, cx, y + r, color, r)
        elif n > i:
            half = pygame.Surface((2 * r + 2, 2 * r + 2), pygame.SRCALPHA)
            star(half, r + 1, r + 1, color, r)
            surf.blit(half, (cx - r - 1, y - 1), (0, 0, r + 1, 2 * r + 2))


def info_rows(game):
    """(rotulo, valor) do que a romlist sabe do jogo."""
    rows = []
    for label, field in (("GENRE", "Category"), ("PLAYERS", "Players"), ("BUTTONS", "Buttons"),
                         ("CONTROL", "Control"), ("SERIES", "Series")):
        if game.get(field):
            rows.append((label, game[field]))
    return rows


# ── A entrada da lista nova (a troca de romlist) ───────────────────
#
# Escolhido o sistema na tira, a tela de antes sai (leave) e a nova entra
# pedaco por pedaco (part): o titulo da romlist, a lista (linha por linha) ou
# as miniaturas, a imagem ou o video, o logo do jogo, os icones e o texto.
# Cada pedaco e desenhado numa camada so dele enquanto entra.

TRANSITIONS = {"list": "doors", "full": "mosaic", "flow": "pop"}
# As cinco de cada modo (a primeira, a tela inteira deslizando, e a de antes).
TRANSITION_CHOICES = {"list": ("slide", "cascade", "drum", "blinds", "doors"),
                      "full": ("slide", "tv", "zoom", "mosaic", "curtain"),
                      "flow": ("slide", "flip", "fall", "explode", "pop")}
TRANSITION_NAMES = {"slide": "SLIDE", "cascade": "CASCADE", "drum": "SLOT DRUM", "blinds": "BLINDS",
                    "doors": "DOUBLE DOOR", "tv": "TV", "zoom": "ZOOM", "mosaic": "MOSAIC",
                    "curtain": "CURTAIN", "flip": "CARD FLIP", "fall": "FALLING CARDS",
                    "explode": "EXPLOSION", "pop": "POP"}
INTRO = 0.85               # segundos de toda a troca
INTRO_EXIT = 0.25          # a tela de antes saindo
INTRO_PART = 0.35          # cada pedaco entrando
RIBBON_FADE = 0.25         # a tira some nos ultimos segundos dela
# Quando cada pedaco comeca a entrar (as linhas e as miniaturas, uma depois
# da outra), contado do fim da saida da tela de antes.
INTRO_DELAY = {"title": 0.0, "chrome": 0.05, "row": 0.06, "thumb": 0.06, "picture": 0.1,
               "logo": 0.2, "icons": 0.26, "text": 0.3}
INTRO_STEP = {"row": 0.022, "thumb": 0.045}


def transition(fe):
    """A animacao da troca de romlist no modo de agora: a escolhida no Tab >
    Transition (fe.transitions) ou a de TRANSITIONS ("slide": a tela inteira
    desliza, a de antes)."""
    picked = (getattr(fe, "transitions", None) or {}).get(fe.mode)
    return picked if picked in TRANSITION_CHOICES.get(fe.mode, ()) else TRANSITIONS.get(fe.mode, "slide")


def intro_now(fe):
    """A troca em andamento: (o estilo, o lado, os segundos desde o comeco),
    ou None."""
    intro = getattr(fe, "intro", None)
    if not intro or fe.shot or intro.get("style") == "slide":
        return None
    t = fe.abs_now - intro["start"]
    return (intro["style"], intro["side"], t) if t < INTRO else None


def intro_progress(fe, name, order):
    """Quanto o pedaco ja entrou: None (no lugar; desenhado direto no ui), ou
    de 0 (ainda escondido) a 1."""
    state = intro_now(fe)
    if state is None:
        return None
    if state[0] == "curtain":
        # A cortina: tudo aparece de uma vez, atras dela (curtain_open).
        return 0.0 if state[2] < INTRO_EXIT else None
    t = state[2] - INTRO_EXIT * 0.6 - INTRO_DELAY[name] - INTRO_STEP.get(name, 0) * order
    p = t / INTRO_PART
    return None if p >= 1 else max(0.0, p)


@contextlib.contextmanager
def part(fe, ui, name, order=0):
    """Desenha um pedaco da tela: fora da troca, direto no ui; durante ela,
    numa camada que entra no ui com a animacao do pedaco."""
    p = intro_progress(fe, name, order)
    if p is None:
        yield ui
        return
    layer = pygame.Surface(ui.get_size(), pygame.SRCALPHA)
    layer.set_clip(ui.get_clip())
    yield layer
    if p > 0:
        place(ui, layer, lambda rect: enter(fe.intro["style"], fe.intro["side"], name, p, rect))


def ribbon_center():
    """O meio do azulejo do sistema escolhido na tira (o do zoom)."""
    return WW / 2, 118


def bounce(p):
    """De 0 a 1 quicando no fim, como uma carta que cai na mesa."""
    if p < 1 / 2.75:
        return 7.5625 * p * p
    if p < 2 / 2.75:
        p -= 1.5 / 2.75
        return 7.5625 * p * p + 0.75
    if p < 2.5 / 2.75:
        p -= 2.25 / 2.75
        return 7.5625 * p * p + 0.9375
    p -= 2.625 / 2.75
    return 7.5625 * p * p + 0.984375


def enter(style, side, name, p, rect):
    """Como o pedaco (em rect) esta, com p de 0 a 1: deslocado (dx, dy),
    esticado (sx, sy, em volta do centro dele), transparente (alpha), aceso
    (glow), em blocos (pixel) ou so a faixa do meio a vista (reveal)."""
    e = 1 - (1 - p) ** 3
    # O titulo, os icones e o texto, nos estilos das miniaturas e da TV:
    # aparecem subindo (o titulo descendo) um pouco.
    plain = {"dy": (1 - e) * (-10 if name == "title" else 10), "alpha": e}
    if style == "cascade":
        # LIST: cada pedaco chega do lado da romlist nova, um depois do outro;
        # o titulo desce de cima.
        if name == "title":
            return {"dy": -(1 - e) * 24, "alpha": e}
        return {"dx": side * (1 - e) * WW * 0.55, "alpha": min(1.0, e * 1.6)}
    if style == "drum":
        # LIST: o tambor do caca-niquel: as linhas sobem de baixo, girando, e
        # param no lugar; o resto vem junto, mais devagar.
        if name == "title":
            return {"dy": -(1 - e) * 24, "alpha": e}
        if name == "row":
            return {"dy": (1 - e) * HH * 0.7, "sy": 0.55 + 0.45 * e, "alpha": min(1.0, e * 2)}
        return {"dy": (1 - e) * 70, "alpha": e}
    if style == "blinds":
        # LIST: a persiana abrindo: cada pedaco cresce da linha do meio dele.
        return {"sy": max(0.02, e), "alpha": min(1.0, e * 2)}
    if style == "doors":
        # LIST: a porta dupla fechando: a lista vem da esquerda, a imagem e as
        # informacoes da direita, o titulo de cima.
        if name == "title":
            return {"dy": -(1 - e) * 24, "alpha": e}
        left = name in ("row", "chrome")
        return {"dx": (-1 if left else 1) * (1 - e) * WW * 0.6}
    if style == "tv":
        # FULL SCREEN: a imagem acende como a TV de tubo: uma linha clara que
        # se abre na largura e depois na altura; o resto aparece por cima.
        if name == "picture":
            if p < 0.35:
                return {"sx": max(0.02, p / 0.35), "sy": 0.012, "glow": True}
            q = (p - 0.35) / 0.65
            return {"sy": max(0.012, 1 - (1 - q) ** 3), "glow": q < 0.3}
        return plain
    if style == "zoom":
        # FULL SCREEN: cada pedaco sai do azulejo escolhido na tira e cresce
        # ate o lugar dele.
        cx, cy = ribbon_center()
        return {"dx": (cx - rect.centerx) * (1 - e), "dy": (cy - rect.centery) * (1 - e),
                "sx": max(0.02, e), "sy": max(0.02, e), "alpha": min(1.0, e * 2)}
    if style == "mosaic":
        # FULL SCREEN: comeca em blocos grandes, que se desfazem.
        return {"pixel": 1 + round((1 - e) * 14), "alpha": min(1.0, e * 1.8)}
    if style == "flip":
        # GRID: cada miniatura vira como uma carta, na diagonal.
        if name == "thumb":
            return {"sx": max(0.02, e), "alpha": min(1.0, e * 3)}
        return plain
    if style == "fall":
        # GRID: as cartas caem de cima, na diagonal, e quicam no lugar.
        if name == "thumb":
            return {"dy": -(1 - bounce(p)) * (rect.bottom + 8)}
        return plain
    if style == "explode":
        # GRID: as miniaturas voam do meio da tela para o lugar.
        if name == "thumb":
            return {"dx": (WW / 2 - rect.centerx) * (1 - e), "dy": (HH / 2 - rect.centery) * (1 - e),
                    "sx": 0.3 + 0.7 * e, "sy": 0.3 + 0.7 * e, "alpha": min(1.0, e * 2)}
        return plain
    if style == "pop":
        # GRID: cada miniatura nasce do meio dela, passa um pouco do tamanho e
        # volta (um pulinho).
        if name == "thumb":
            s = 1 + 2.7 * (p - 1) ** 3 + 1.7 * (p - 1) ** 2
            return {"sx": max(0.02, s), "sy": max(0.02, s), "alpha": min(1.0, p * 3)}
        return plain
    return {}


def place(ui, layer, move):
    """Poe no ui o que foi desenhado na camada, com o movimento que
    move(rect do desenho) devolve."""
    rect = layer.get_bounding_rect()
    if not rect.w or not rect.h:
        return
    m = move(rect)
    piece = layer.subsurface(rect)
    reveal = m.get("reveal")
    if reveal is not None:
        # So a faixa do meio, reveal da largura, a vista.
        w = max(1, round(rect.w * reveal))
        cut = pygame.Rect(rect.x + (rect.w - w) // 2, rect.y, w, rect.h)
        ui.blit(layer.subsurface(cut), cut.topleft)
        return
    w = max(1, round(rect.w * m.get("sx", 1)))
    h = max(1, round(rect.h * m.get("sy", 1)))
    piece = pygame.transform.smoothscale(piece, (w, h)) if (w, h) != rect.size else piece.copy()
    block = m.get("pixel", 1)
    if block > 1:
        small = pygame.transform.scale(piece, (max(1, w // block), max(1, h // block)))
        piece = pygame.transform.scale(small, (w, h))
    if m.get("glow"):
        piece.fill((90, 90, 90, 0), special_flags=pygame.BLEND_RGBA_ADD)
    alpha = m.get("alpha", 1.0)
    if alpha < 1:
        piece.set_alpha(round(255 * max(0.0, alpha)))
    ui.blit(piece, (round(rect.centerx - w / 2 + m.get("dx", 0)), round(rect.centery - h / 2 + m.get("dy", 0))))


def scaled(img, k, center):
    """img em k do tamanho, com o meio em center."""
    w, h = max(1, round(WW * k)), max(1, round(HH * k))
    return pygame.transform.smoothscale(img, (w, h)), (round(center[0] - w / 2), round(center[1] - h / 2))


def curtain_panels(back, k):
    """As duas metades da cortina, fechadas k (0: abertas, 1: encostadas no meio)."""
    w = round(WW / 2 * k)
    if w <= 2:
        return                # aberta (sem sobrar a borda rosa no canto)
    for x in (0, WW - w):
        back.fill(T.BG_DEEP, (x, 0, w, HH))
        for i in range(x + 6, x + w, 12):
            back.fill(T.SPACE, (i, 0, 2, HH))
    pygame.draw.line(back, T.PINK, (w - 1, 0), (w - 1, HH - 1), 2)
    pygame.draw.line(back, T.PINK, (WW - w, 0), (WW - w, HH - 1), 2)


def curtain_open(back, fe):
    """A cortina abrindo por cima da tela nova (depois da saida)."""
    state = intro_now(fe)
    if state is None or state[0] != "curtain" or state[2] < INTRO_EXIT:
        return
    q = (state[2] - INTRO_EXIT) / (INTRO - INTRO_EXIT)
    curtain_panels(back, (1 - q) ** 2)


def leave(back, fe):
    """A tela de antes saindo, por baixo do que entra."""
    state = intro_now(fe)
    old = fe.intro.get("old") if state else None
    if old is None or state[2] >= INTRO_EXIT:
        return
    style, side, t = state
    e = t / INTRO_EXIT
    k = e * e
    if style == "drum":
        img = old.copy()
        img.set_alpha(round(255 * (1 - e)))
        back.blit(img, (0, round(-k * HH * 0.7)))
        return
    if style == "blinds":
        # A persiana fechando: tiras da altura de uma linha da lista.
        for y in range(0, HH, 14):
            h = round(14 * (1 - k))
            if h > 0:
                back.blit(old, (0, y + (14 - h) // 2), (0, y + (14 - h) // 2, WW, h))
        return
    if style == "doors":
        # A porta abrindo: a lista vai para a esquerda, a imagem para a direita.
        cut = list_geom()[1][0] - 7 if fe.mode == "list" and not T.VERTICAL else WW // 2
        back.blit(old, (round(-k * cut), 0), (0, 0, cut, HH))
        back.blit(old, (cut + round(k * (WW - cut)), 0), (cut, 0, WW - cut, HH))
        return
    if style == "zoom":
        cx, cy = ribbon_center()
        img, at = scaled(old, max(0.02, 1 - k), (WW / 2 + (cx - WW / 2) * k, HH / 2 + (cy - HH / 2) * k))
        back.blit(img, at)
        return
    if style == "mosaic":
        block = 1 + round(e * 14)
        img = pygame.transform.scale(pygame.transform.scale(old, (WW // block, HH // block)), (WW, HH))
        img.set_alpha(round(255 * min(1.0, 2 * (1 - e))))
        back.blit(img, (0, 0))
        return
    if style == "curtain":
        back.blit(old, (0, 0))
        curtain_panels(back, 1 - (1 - e) ** 2)
        return
    if style == "fall":
        back.blit(old, (0, round(k * HH)))
        return
    if style == "explode":
        img, at = scaled(old, 1 + 0.6 * e, (WW / 2, HH / 2))
        img.set_alpha(round(255 * (1 - e)))
        back.blit(img, at)
        return
    if style == "pop":
        img, at = scaled(old, max(0.02, 1 - k), (WW / 2, HH / 2))
        back.blit(img, at)
        return
    if style == "tv":
        # A TV desligando: a tela achata numa linha clara, e a linha num ponto.
        if e < 0.6:
            h = max(2, round(HH * (1 - e / 0.6)))
            img = pygame.transform.smoothscale(old, (WW, h))
            img.fill((round(140 * e), round(140 * e), round(140 * e)), special_flags=pygame.BLEND_RGB_ADD)
            back.blit(img, (0, (HH - h) // 2))
        else:
            w = max(2, round(WW * (1 - (e - 0.6) / 0.4)))
            back.fill((230, 230, 240), ((WW - w) // 2, HH // 2 - 1, w, 2))
        return
    if style == "flip":
        # A carta da tela inteira virando: estreita ate a linha do meio.
        w = max(1, round(WW * (1 - k)))
        back.blit(pygame.transform.smoothscale(old, (w, HH)), ((WW - w) // 2, 0))
        return
    # cascade: sai para o lado contrario e some.
    img = old.copy()
    img.set_alpha(round(255 * (1 - e)))
    back.blit(img, (round(-side * k * WW * 0.6), 0))


# ── Os modos ───────────────────────────────────────────────────────

def cat_logo(cat):
    """O nome do logotipo escrito de uma romlist: o dela ("logo", quando o nome
    na tela nao e o de um sistema, como a pagina de um emulador) ou o nome."""
    return cat.get("logo") or cat.get("name") or ""


def title_mark(fe):
    """O icone de um programa feito sobre o frontend a esquerda do logotipo
    do topo (fe.title_mark(): uma surface, o quadro de agora), ou None."""
    mark = getattr(fe, "title_mark", None)
    return mark() if mark is not None else None


def frame(fe, ui):
    cat = fe.category()
    W.frame(ui, {}, (cat or {}).get("name", "FliperOS") or "FliperOS", [])
    if cat and cat.get("name"):
        title_logo(ui, cat_logo(cat), title_mark(fe), cat["name"])
    # O que esta em uso no filtro, pequeno, debaixo do titulo (com o menu dele
    # aberto ao lado, as etiquetas ja dizem).
    text = getattr(fe, "filter_text", "")
    if text and not filter_side(fe):
        ticker(ui, tiny_img("FILTER: " + text, T.CYAN), SX, 29, SW, getattr(fe, "abs_now", 0) or 0)


TITLE_GAP = 5      # entre o icone (title_mark) e o logotipo do topo


def title_text(text, room):
    """O nome escrito como o W.frame o escreve (as letras do letreiro e a
    sombra roxa), numa surface: em escala 2 se couber em room pixels."""
    title = text.upper()
    scale = 2 if W.width(title) * 2 <= room else 1
    img = W.big(title, scale, W.MARQUEE)
    out = pygame.Surface((img.get_width() + scale, img.get_height() + scale), pygame.SRCALPHA)
    out.blit(W.big(title, scale, (0x40, 0x20, 0x70)), (scale, scale))
    out.blit(img, (0, 0))
    return out


def title_logo(ui, name, mark=None, text=None):
    """O logotipo escrito do sistema no topo, no lugar do nome da romlist (que
    o W.frame escreveu): no meio, com as faixas do mesmo tamanho dos dois lados.
    Sem logotipo, fica o do W.frame, o nome. mark: um icone a esquerda dele (o
    par no meio, as faixas iguais dos dois lados do par); sem logotipo, a
    esquerda do nome escrito (text)."""
    side = mark.get_width() + TITLE_GAP if mark is not None else 0
    logo = system_logo(name, min(180, T.SAFE_W - 2 * 24) - side, 18)
    if logo is None:
        if mark is None or not text:
            return
        logo = title_text(text, 240 - side)
    gx = (WW - logo.get_width() - side) // 2
    ui.fill((0, 0, 0, 0), (0, 8, WW, 22))
    if mark is not None:
        ui.blit(mark, (gx, 9 + (18 - mark.get_height()) // 2))
    ui.blit(logo, (gx + side, 9 + (18 - logo.get_height()) // 2))
    bar = gx - T.SAFE_X - 8
    if bar >= 8:
        for i, color in enumerate(W.RAINBOW):
            pygame.draw.rect(ui, color, (T.SAFE_X, 12 + i * 2, bar, 2))
            pygame.draw.rect(ui, color, (T.WIDTH - T.SAFE_X - bar, 12 + i * 2, bar, 2))


def empty(fe, ui):
    frame(fe, ui)
    text = getattr(fe, "filter_text", "")
    W.paragraph(ui, ["No games here.", ""] + (["Filter: " + text, "The filter button changes it."] if text else [
                     "Copy games to the folders in ~/roms (the network share \\\\fliperos\\roms)."]), 80)


def list_geom():
    """((x, largura, y, linhas) da lista, (x, y, largura, altura) da imagem).
    Deitado, a lista a esquerda e a imagem a direita; em pe, a imagem em
    cima, larga, e a lista embaixo."""
    if T.VERTICAL:
        return (SX, SW - 8, 164, 10), (SX + SW - 87, 34, 87, 116)
    # A imagem fica 4:3 em qualquer largura (theme.set_screen): numa tela
    # larga, o que sobra vai para os nomes dos jogos (174 em 320).
    px = SX + SW - LIST_PW
    # Mais alta, mais linhas (13 em 240; 15 em 270).
    return (SX, px - 14 - SX, 36, 13 + (HH - 240) // 14), (px, 36, LIST_PW, LIST_SH)


def draw_list(fe, ui, now):
    with part(fe, ui, "title") as s:
        frame(fe, s)
    (lx, lw, y0, rows), (px, py, pw, sh) = list_geom()
    side = filter_side(fe)
    swap = side_swap(fe, now)
    if swap is not None:
        side = swap >= 0.5            # (a lista estreita no meio da troca)
    if side and not T.VERTICAL:
        lw -= FILTER_PW - LIST_PW
    # Os jogos que outros gabinetes jogam (no alto) e o resto: um vao de sep
    # pixels com a linha no meio; uma linha a menos na lista para caber.
    sep = 8 if fe.rows and fe.rows[0][2] == "elsewhere" else 0
    rows -= 1 if sep else 0
    # Deitado, o escolhido cresce LIST_SUB pixels (a nota, o ano e o
    # fabricante embaixo do nome): uma linha a menos para caber. Em pe eles
    # ficam no alto da coluna da esquerda (list_info_vertical).
    grown = 0 if T.VERTICAL else LIST_SUB
    rows -= 1 if grown else 0
    if fe.cursor < fe.top:
        fe.top = fe.cursor
    if fe.cursor >= fe.top + rows:
        fe.top = fe.cursor - rows + 1
    fe.top = max(0, min(fe.top, max(0, len(fe.rows) - rows)))
    shown = sep and fe.fd.elsewhere(fe.rows[fe.top][2])
    grow = LIST_SUB if list_sub(fe, fe.cursor) else 0
    for i in range(fe.top, min(len(fe.rows), fe.top + rows)):
        y = y0 + (i - fe.top) * 14 + (sep if shown and not fe.fd.elsewhere(fe.rows[i][2]) else 0)
        y += grow if i > fe.cursor else 0
        with part(fe, ui, "row", i - fe.top) as s:
            list_row(fe, s, i, lx, lw, y, sep, now)
        W.hit(pygame.Rect(lx, y, lw, 14), ("goto", i))
    with part(fe, ui, "chrome") as s:
        if len(fe.rows) > rows:
            W.scrollbar(s, lx + lw + 4, y0, rows * 14 - 2 + sep + grown, fe.top, rows, len(fe.rows))
        # O contador debaixo da ultima linha, tambem com o vao dos jogos de
        # outro gabinete (que empurra a lista para baixo).
        count = "%d/%d" % (min(fe.cursor + 1, len(fe.rows)), len(fe.rows))
        if side and not fe.rows:
            W.text(s, "NO GAMES", T.COMMENT, lx + (lw - W.width("NO GAMES")) // 2, y0 + rows * 7)
        elif T.VERTICAL:
            # Em pe a lista vai quase ate o fim da tela: o contador na letra pequena.
            tiny.text(s, count, T.LINE, lx + lw - tiny.width(count), y0 + rows * 14 + 2 + sep + grown)
        else:
            W.text(s, count, T.LINE, lx + lw, y0 + rows * 14 + 1 + sep + grown, right=True)
    panel = (SX, 34, SW - 2, 122) if T.VERTICAL else (SX + SW - FILTER_PW, 34, FILTER_PW - 2, HH - 44)
    if swap is not None:
        # O botao 5 e o 2: o filtro entra pela direita empurrando o card para
        # fora (e o contrario ao fechar), cada um na sua camada.
        far = WW - panel[0] + 4
        off = int(ease_out(swap) * far + 0.5)
        layer = pygame.Surface(ui.get_size(), pygame.SRCALPHA)
        layer.set_clip(ui.get_clip())
        draw_list_card(fe, layer, now, px, py, pw, sh)
        ui.blit(layer, (off, 0))
        layer = pygame.Surface(ui.get_size(), pygame.SRCALPHA)
        layer.set_clip(ui.get_clip())
        # (fechando: o filtro como estava)
        draw_filter_side(fe, layer, panel, now, fe.side_swap[2] or fe.ov)
        ui.blit(layer, (far - off, 0))
        return
    if side:
        # O menu do filtro no lugar da imagem e das informacoes.
        draw_filter_side(fe, ui, panel, now, fe.ov)
        return
    draw_list_card(fe, ui, now, px, py, pw, sh)


SWAP_T = 0.3        # o card e o filtro trocando de lugar no modo lista


def side_swap(fe, now):
    """Onde esta a troca do card pelo filtro no modo lista: de 0 (o card) a 1
    (o filtro), ou None parada. fe.side_swap = (inicio, abrindo, a tela do
    filtro ao fechar)."""
    swap = getattr(fe, "side_swap", None)
    if not swap or getattr(fe, "shot", None) or fe.mode != "list" or fe.overlay not in (None, "filter"):
        return None
    p = (getattr(fe, "abs_now", now) - swap[0]) / SWAP_T     # (o relogio de verdade, como o inicio)
    if not 0 <= p < 1 or (not swap[1] and not swap[2]):
        return None
    return p if swap[1] else 1 - p


def draw_list_card(fe, ui, now, px, py, pw, sh):
    """O card do modo lista: a imagem, o logo e as informacoes (a direita, ou
    em cima em pe)."""
    game = fe.game()
    y0 = py
    with part(fe, ui, "picture") as s:
        W.block(s, (px, y0, pw, sh), T.BG_DEEP, T.PURPLE)
        if game is None:
            # Num cabecalho de grupo: so a moldura e o que abrir faz.
            pygame.draw.rect(s, T.PINK, (px, y0, pw, sh), 2)
            head = fe.rows[fe.cursor][2] if fe.rows else None
            if fe.fd.group_head(head):
                opened = head[1] in fe.groups_open
                tiny.centered(s, "%d GAMES" % head[2], T.FG, px + pw // 2, y0 + sh // 2 - 8)
                tiny.centered(s, "1: CLOSE" if opened else "1: OPEN", T.COMMENT, px + pw // 2, y0 + sh // 2 + 4)
        else:
            shot = picture(fe, game, pw - 4, sh - 4)
            if shot:
                blit_center(s, shot, px + 2, y0 + 2, pw - 4, sh - 4)
                if fe.scraping is game:
                    looking(s, px + 4, y0 + sh - 14, pw - 8)
            elif fe.scraping is game:
                # Sem nada ainda: o scrape sozinho esta buscando.
                W.glow(s, (px + 2, y0 + 2, pw - 4, sh - 4), {"now": now})
                tiny.centered(s, "LOOKING FOR ART...", T.CYAN, px + pw // 2, y0 + sh // 2 - 2)
            pygame.draw.rect(s, T.PINK, (px, y0, pw, sh), 2)
    if game is None:
        return
    logo = image(fe, media(fe, game, "logo"), min(pw - 8, 200), 28)
    if logo:
        with part(fe, ui, "logo") as s:
            blit_center(s, logo, px, y0 + sh - 14, pw, 28)
    if T.VERTICAL:
        with part(fe, ui, "text") as s:
            list_info_vertical(fe, s, game, (SX, y0, px - SX - 6, sh), now)
        return
    y = y0 + sh + 6
    with part(fe, ui, "text") as s:
        if logo:
            y = y0 + sh + 18
        else:
            # Sem logo, o titulo numa linha: o que nao cabe corre em circulo.
            ticker(s, text_img(fe.fd.short_title(game).upper(), T.YELLOW), px, y, pw, now)
            y += 12
        # O ano e o fabricante estao na lista, embaixo do nome (list_row).
    with part(fe, ui, "icons") as s:
        # Os icones numa fileira so: o genero, os jogadores, o controle e os botoes.
        strip = icon_strip(fe, s, game, px, y, SX + SW)
        y += strip + 4 if strip else 0
        panel = getattr(fe, "list_panel", None)
        if panel is not None:
            # Um programa feito sobre o frontend poe aqui o que ele sabe do jogo
            # (no lugar do link da rede local); devolve a altura que usou.
            y += panel(s, game, px, y, now)
        elif link_mark(fe, game) is not None:
            # Um jogo de link: o globo (aceso se alguem joga) e os gabinetes dessa festa.
            party = link_party(fe, game)
            if link_kind(fe, game) == "net":
                pads_icon(s, px + 7, y + 7, party is not None)
            else:
                globe_icon(s, px + 7, y + 7, 7, party is not None)
            if party:
                cabinet_row(s, px + 22, y + 3, party["used"], party["max"] or 1, w=5, h=8, gap=1)
            y += 18
        y += play_chips(s, game, px, y, cheevos_of(fe, game), chip_clock(fe))
    # O modo comercial: o indicador debaixo dos icones dos comandos; fora
    # dele, a sinopse do jogo rolando.
    with part(fe, ui, "text", 1) as s:
        if fe.commercial:
            coin_box(fe, s, px, min(y + 2, HH - COIN_H - 6), now)
        else:
            draw_synopsis(fe, s, game, (px, y, pw, HH - 6 - y), now)


def list_row(fe, ui, i, lx, lw, y, sep, now):
    """A linha i da lista: o jogo (o pai com o [+], o clone com o trilho, o
    de outro gabinete com o globo, e o [+] verde com mais de uma party nele;
    aberto, cada party com o trilho e o nome do gabinete) ou o cabecalho de
    um grupo."""
    game, level, extra = fe.rows[i]
    on = i == fe.cursor
    if game is None:
        group_header(fe, ui, (lx, y, lw, 12), extra, on, now)
        return
    # Debaixo do escolhido, que cresceu: os trilhos comecam mais em cima, sem vao.
    up = LIST_SUB if i - 1 == fe.cursor and list_sub(fe, i - 1) else 0
    in_folder = getattr(fe, "in_folder", None)
    if in_folder is not None and in_folder(fe.rows[i]):
        # Dentro de uma pasta aberta (Group by folder): a linha inteira recuada,
        # com o trilho da pasta descendo do [+] do cabecalho.
        nxt = fe.rows[i + 1] if i + 1 < len(fe.rows) else None
        last = nxt is None or in_folder(nxt) != in_folder(fe.rows[i])
        pygame.draw.line(ui, T.LINE, (lx + 4, y - 1 - up), (lx + 4, y + (6 if last else 13)))
        lx, lw = lx + 10, lw - 10
    # Os clones do jogo pai; "elsewhere" (um jogo que outro gabinete joga
    # agora, no alto da lista) e ("party", id) (uma das parties dele, com o
    # [+] aberto) nao sao uma lista deles.
    clones = extra if isinstance(extra, list) else None
    parties = link_parties(fe, game) if fe.fd.elsewhere(extra) else []
    party = next((p for p in parties if extra == "elsewhere" or p["party"] == extra[1]), None)
    in_party = party is not None and extra != "elsewhere"
    # A ponta direita (os gabinetes, quantas parties): por cima da moldura do escolhido.
    tail = None
    if party and i + 1 < len(fe.rows) and not fe.fd.elsewhere(fe.rows[i + 1][2]):
        pygame.draw.line(ui, T.LINE, (lx, y + 13 + sep // 2), (lx + lw - 2, y + 13 + sep // 2))
    if party and extra == "elsewhere" and len(parties) > 1:
        # Varias parties no jogo: o globo, o [+] meio verde depois dele e, na
        # ponta, quantas sao.
        globe_icon(ui, lx + 5, y + 6, 5, True)
        expand_mark(ui, lx + 15, y + 1, (game["_system"]["key"], game["Name"]) in fe.parties_open, T.GREEN)
        x = lx + 29
        label, color = fe.fd.short_title(game), T.YELLOW
        count = str(len(parties))
        tail = lambda: W.text(ui, count, T.GREEN, lx + lw - 14, y + 2, right=True)
        room = lx + lw - x - 12 - W.width(count) - 6
    elif party:
        total = party["max"] or 1
        sw = total * 6 - 1
        tail = lambda: cabinet_row(ui, lx + lw - 14 - sw, y + 2, party["used"], total, w=5, h=8, gap=1)
        if in_party:
            # Uma party do jogo: o trilho, como o de um clone (descendo do
            # [+], depois do globo), e o gabinete dela.
            x = lx + 34
            last = i + 1 >= len(fe.rows) or not isinstance(fe.rows[i + 1][2], tuple) or fe.rows[i + 1][2][:1] != ("party",)
            pygame.draw.line(ui, T.LINE, (lx + 20, y - 3), (lx + 20, y + (5 if last else 14)))
            pygame.draw.line(ui, T.LINE, (lx + 20, y + 5), (lx + 29, y + 5))
            label, color = fe.felink.clean_name(party["host"]) or "A CABINET", T.GREEN
        else:
            globe_icon(ui, lx + 5, y + 6, 5, True)
            x = lx + 14
            label, color = fe.fd.short_title(game), T.YELLOW
        room = lx + lw - x - 12 - sw - 6
    elif level == 0:
        room = None
        lmark = link_mark(fe, game)
        x = lx + 14 if clones else lx
        if fe.fd.group_item(extra):
            # Um jogo dentro de RECENT ou FAVOURITES: recuado, com um trilho
            # na cor do grupo.
            x = lx + 12
            pygame.draw.line(ui, T.LINE, (lx + 4, y - 1 - up), (lx + 4, y + 13))
        if clones:
            # O [+] do jogo pai, um pouco transparente (aberto, menos).
            expand_mark(ui, lx, y + 1, game["Name"] in fe.opened)
        if lmark is not None:
            # O link: o globo (ou, no net play, os dois controles) ao lado
            # do titulo, apagado ou aceso.
            if link_kind(fe, game) == "net":
                pads_icon(ui, x + 5, y + 6, lmark, small=True)
            else:
                globe_icon(ui, x + 5, y + 6, 5, lmark)
            x += 14
        label = fe.fd.short_title(game)
        color = T.FG if game["Name"] in fe.opened or fe.fd.group_item(extra) else T.COMMENT
    else:
        room = None
        x = lx + 26
        last = i + 1 >= len(fe.rows) or fe.rows[i + 1][1] == 0
        pygame.draw.line(ui, T.LINE, (lx + 5, y - 3 - up), (lx + 5, y + (5 if last else 14)))
        pygame.draw.line(ui, T.LINE, (lx + 5, y + 5), (lx + 20, y + 5))
        label = "MAIN SET" if extra == "main" else fe.fd.variant(game, extra)
        color = T.CYAN
    # Um programa feito sobre o frontend pode por algo na ponta direita da
    # linha (antes da estrela): row_side(jogo, nivel, extra) devolve (largura,
    # desenho(ui, direita, y, escolhido), cor do nome ou None), ou None.
    side = getattr(fe, "row_side", None)
    side = side(game, level, extra) if side is not None and tail is None else None
    if side and side[2] is not None:
        color = side[2]
    sub = on and list_sub(fe, i)
    if on:
        h = 12 + (LIST_SUB if sub else 0)
        tile_frame(ui, (x - 4, y, lx + lw - x + 4, h), True, now)
        pygame.draw.rect(ui, T.PINK, (x - 4, y, lx + lw - x + 4, h), 1)
        color = T.FG
    if sub:
        # Embaixo do nome: a nota (parada) e, na letra pequena, o ano e o
        # fabricante (o que nao cabe corre).
        rated_facts(ui, game, x, y + 12, lx + lw - x - 4, now, T.CYAN, small=True)
    if tail:
        tail()
    if side:
        side[1](ui, lx + lw - 12, y, on)
    if game.get("Favourite") == "1" and level == 0 and not in_party:
        star(ui, lx + lw - 6, y + 6, T.YELLOW, 4)
    room = lx + lw - x - 12 if room is None else room
    if side and side[0]:
        room -= side[0] + 4
    if on:
        # O escolhido inteiro: o que nao cabe corre em circulo; o nome do
        # gabinete de uma party corre sempre.
        ticker(ui, text_img(label.upper(), color), x, y + 2, room, now, always=in_party)
    else:
        W.text(ui, fit(label, room), color, x, y + 2)


LIST_SUB = 8        # o quanto a linha escolhida da lista cresce (list_sub)


def list_sub(fe, i):
    """A linha i da lista tem a nota, o ano e o fabricante embaixo do nome
    (quando escolhida, na tela deitada): um jogo (nao um cabecalho, nem uma
    party de outro gabinete) com algum dos tres."""
    if T.VERTICAL or not 0 <= i < len(fe.rows):
        return False
    game, _, extra = fe.rows[i]
    if game is None or fe.fd.elsewhere(extra):
        return False
    return rate_of(game) is not None or bool(facts_line(game))


def expand_mark(ui, x, y, opened, color=None):
    """O [+] (aberto, o [-]) do jogo pai com clones e do grupo RECENT: um
    pouco transparente (aberto, menos). color: a cor nos dois estados (o
    verde do jogo com varias parties de outros gabinetes)."""
    c = color or (T.PINK if opened else T.COMMENT)
    mark = pygame.Surface((10, 10), pygame.SRCALPHA)
    mark.fill(T.BG_DEEP)
    pygame.draw.rect(mark, c, (0, 0, 10, 10), 1)
    mark.fill(c, (2, 4, 6, 2))
    if not opened:
        mark.fill(c, (4, 2, 2, 6))
    mark.set_alpha(190 if opened else 120)
    ui.blit(mark, (x, y))


def group_header(fe, ui, rect, head, on, now):
    """O cabecalho de RECENT (com o [+] de sempre) ou FAVOURITES (com a
    estrela) no alto da lista, como a linha de um jogo pai: o nome, e quantos
    jogos tem na ponta direita."""
    lx, y, lw, _ = rect
    key, count = head[1], head[2]
    opened = key in fe.groups_open
    x = lx + 14
    color = T.FG if opened else T.COMMENT
    if on:
        tile_frame(ui, (x - 4, y, lx + lw - x + 4, 12), True, now)
        pygame.draw.rect(ui, T.PINK, (x - 4, y, lx + lw - x + 4, 12), 1)
        color = T.FG
    if key == "fav":
        star(ui, lx + 5, y + 6, T.PINK if opened else T.COMMENT, 4)
    else:
        expand_mark(ui, lx, y + 1, opened)
    # (um grupo que nao e do fedata, o de um programa feito sobre o frontend:
    # o nome dele em GROUP_NAMES; o de uma pasta, Group by folder: "dir:PASTA")
    name = dict(fe.fd.GROUPS).get(key) or getattr(fe, "GROUP_NAMES", {}).get(key)
    if name is None:
        name = str(key)[4:].upper() if str(key).startswith("dir:") else str(key).upper()
    room = lx + lw - x - 12 - W.width(str(count))
    if on and W.width(name) > room:
        # O nome de uma pasta que nao cabe corre em circulo (o escolhido).
        ticker(ui, text_img(name, color), x, y + 2, room, now)
    else:
        W.text(ui, fit(name, room), color, x, y + 2)
    W.text(ui, str(count), color, lx + lw - 6, y + 2, right=True)


# O trofeu amarelo de 7x7 do selo das conquistas.
TROPHY = (".YYYYY.", "YYYYYYY", "Y.YYY.Y", ".YYYYY.", "..YYY..", "...Y...", ".YYYYY.")


def cheevos_of(fe, game):
    """(tem, total) das conquistas do jogo (gui/fecheevos.py), ou None."""
    cheevos = getattr(fe, "cheevos", None)
    if cheevos is None:
        return None
    try:
        return cheevos.lookup(game)
    except Exception:          # um cache estragado nao derruba a tela
        return None


# Os pontos de um painel de LED de 7x7 do selo DMD (o DMD dinamico do ArcadeDMD).
DMD_DOTS = ("Y.Y.Y.Y", ".......", "Y.Y.Y.Y", ".......", "Y.Y.Y.Y", ".......", "Y.Y.Y.Y")
CHIP_GAP = 3        # pixels entre o icone de um selo e o texto


def chip_clock(fe):
    """O relogio dos selos: fe.abs_now; parado no 0 numa captura (fe.shot)."""
    return 0.0 if getattr(fe, "shot", False) else (getattr(fe, "abs_now", None) or 0.0)


def dmd_dot_lit(i, j, now):
    """O ponto (i, j) do painel 4x4 do selo DMD esta aceso? Uma faixa de tres
    diagonais varre o painel a 10 passos por segundo, como um letreiro
    rolando; o resto fica apagado (T.LINE). Duas cores, sem mistura (CRT)."""
    return (i + j - int(now * 10)) % 7 < 3


def play_chips(ui, game, x, y, trophy=None, now=0.0):
    """Os selinhos do jogo: * FAV, o contador de partidas (PLAYED nX, do
    NOME.stat), num jogo com conquistas do RetroAchievements o trofeu com
    quantas o jogador tem e quantas o jogo tem (trophy = (tem, total), ja
    todas em amarelo) e, num jogo com cena do ArcadeDMD, o DMD (gui/fedmd.py),
    com os pontos animados pelo relogio now (chip_clock). Devolve a altura que
    usou (0 sem nenhum)."""
    import fedmd
    played = game.get("PlayedCount")
    chips = []
    if game.get("Favourite") == "1":
        chips.append(("* FAV", T.YELLOW, None, None))
    if played:
        chips.append(("PLAYED %sX" % played, T.COMMENT, None, None))
    if trophy:
        have, total = trophy
        chips.append(("%d/%d" % (have, total), T.YELLOW if total and have >= total else T.FG, TROPHY, T.YELLOW))
    if fedmd.has_dmd(game):
        chips.append(("DMD", T.ORANGE, DMD_DOTS, T.ORANGE))
    for text, color, icon, icon_color in chips:
        lead = 3 + 7 + CHIP_GAP if icon else 4
        w = tiny.width(text) + lead + 4
        W.block(ui, (x, y, w, 10), T.BG_DEEP, None)
        pygame.draw.rect(ui, T.LINE, (x, y, w, 10), 1)
        if icon:
            for j, row in enumerate(icon):
                for i, c in enumerate(row):
                    if c == "Y":
                        lit = icon is not DMD_DOTS or dmd_dot_lit(i // 2, j // 2, now)
                        ui.fill(icon_color if lit else T.LINE, (x + 3 + i, y + 2 + j, 1, 1))
        tiny.text(ui, text, color, x + lead, y + 3)
        x += w + 4
    return 14 if chips else 0


def list_info_vertical(fe, ui, game, box, now):
    """O modo lista em pe: a coluna a esquerda da imagem (que e em pe, 3:4,
    no canto de cima a direita). De cima para baixo: o ano e o fabricante (o
    que nao cabe corre em circulo), os icones dois por linha e, no resto, a
    sinopse rolando; no modo comercial, no lugar da sinopse, o indicador de
    ficha. O nome do jogo ja esta na lista."""
    x, y, w, h = box
    bottom = y + h
    # No alto: a nota (parada), o ano e o fabricante (o que nao cabe corre);
    # sem os tres a linha fica vazia e os icones sobem para ela.
    if rated_facts(ui, game, x, y + 1, w, now, T.YELLOW):
        y += 14
    # Os icones, dois por linha.
    cell = (w - 6) // 2
    rows = icon_rows(fe, game, 12)
    for i, (img, text, color) in enumerate(rows):
        cx = x + (i % 2) * (cell + 6)
        if img:
            ui.blit(img, (cx, y + 14 * (i // 2)))
        off = img.get_width() + 3 if img else 0
        tiny.text(ui, tiny.fit(text.upper(), cell - off), T.FG, cx + off, y + 14 * (i // 2) + 3)
    y += 14 * ((len(rows) + 1) // 2)
    if link_mark(fe, game) is not None:
        # Um jogo de link: o globo (aceso se alguem joga) e os gabinetes dessa festa.
        party = link_party(fe, game)
        if link_kind(fe, game) == "net":
            pads_icon(ui, x + 7, y + 6, party is not None)
        else:
            globe_icon(ui, x + 7, y + 6, 7, party is not None)
        if party:
            cabinet_row(ui, x + 22, y + 2, party["used"], party["max"] or 1, w=5, h=8, gap=1)
        y += 14
    y += play_chips(ui, game, x, y + 2, cheevos_of(fe, game), chip_clock(fe))
    if fe.commercial:
        # No meio do espaco que sobra embaixo dos icones.
        coin_box(fe, ui, x + (w - COIN_W) // 2, y + max(0, (bottom - y - COIN_H) // 2), now)
    else:
        # A sinopse comeca com uma folga debaixo dos icones.
        y += 6
        draw_synopsis(fe, ui, game, (x, y, w, bottom - y), now)


def icon_strip(fe, ui, game, x, y, right):
    """Os icones do jogo numa fileira so (o modo lista): o genero, os
    jogadores (o boneco e o numero), o controle e os botoes; sem o icone, o
    texto pequeno no lugar dele. Na maior altura em que todos cabem ate right
    (16, 13 ou 10; na menor, o que nao cabe fica de fora). Devolve a altura
    (0 sem nenhum)."""
    players = (game.get("Players") or "").strip()

    def width(item):
        img, text, color = item
        if color == T.GREEN:
            return max(img.get_width(), players_num_x(img) + tiny.width(text))
        return img.get_width() if img else tiny.width(text)
    for h in (16, 13, 10):
        items = []
        for img, text, color in icon_rows(fe, game, h, icons_only=True):
            if color == T.YELLOW:
                # O dos botoes e largo: um pouco mais baixo que os outros.
                img = buttons_icon(fe, game, round(h * 0.75), T.YELLOW)
            items.append((img, text.upper(), color))
            if color == T.CYAN and players.isdigit():
                items.append((players_icon(fe, T.GREEN, h - 2), players, T.GREEN))
        if players.isdigit() and not any(c == T.GREEN for _, _, c in items):
            items.insert(0, (players_icon(fe, T.GREEN, h - 2), players, T.GREEN))
        if not items:
            return 0
        if sum(width(i) for i in items) + 6 * (len(items) - 1) <= right - x or h == 10:
            break
    for img, text, color in items:
        if x + width((img, text, color)) > right:
            break
        if color == T.GREEN:
            top = y + (h - img.get_height()) // 2
            ui.blit(img, (x, top))
            # O numero pequeno e cinza no alto, junto da cabeca (no vao acima do ombro).
            tiny.text(ui, text, T.COMMENT, x + players_num_x(img), top)
        elif img:
            ui.blit(img, (x, y + (h - img.get_height()) // 2))
        else:
            tiny.text(ui, text, color, x, y + (h - 5) // 2)
        x += width((img, text, color)) + 6
    return h


SYNOPSIS_FADE, SYNOPSIS_SPEED, SYNOPSIS_WAIT = 10, 6.0, 2.0  # pixels, pixels por segundo, segundos


def game_description(fe, game):
    """A sinopse do jogo: o comeco da historia do arcade-history, do que o
    scrape ja salvou em ~/media/info (sem rede); o clone sem a sua usa a do
    pai. Sem ela, a descricao em ~/media/texto/PASTA/NOME.txt (a do scraper
    para o Attract-Mode, a de exemplo de um jogo personalizado). Sem nenhuma,
    vazia."""
    system = game["_system"]
    key = ("desc", system["key"], game["Name"])
    if key not in fe.media:
        text = ""
        # O jogo de console do FBNeo (Platform) nao tem os dados do arcade de
        # mesmo nome; o disco do Neo Geo CD tem os do set dele (adb_name, sem
        # esperar a rede: a tela).
        if fe.fd.web.arcade_game(system, game):
            names = (game["Name"], game.get("CloneOf"))
        else:
            names = (fe.fd.web.adb_name(system, game, fetch=False),)
        for name in names:
            path = fe.lib.info.path(system["key"], name, "en") if name else None
            info = ((fe.lib.info.load(path) if path else None) or {}).get("info")
            if info:
                text = fe.fd.web.history_parts(info.get("history"))[0]
                if text:
                    break
        if not text:
            try:
                path = fe.fd.web.media_file(system["key"], (game["Name"], game.get("CloneOf")), "texto", (".txt",))
                with open(path, encoding="utf-8", errors="replace") as f:
                    text = " ".join(f.read(4000).split())
            except (OSError, TypeError, KeyError):
                # Sem o arquivo (TypeError: nenhum) ou sem o usuario do jogador.
                text = ""
        return remember(fe, key, text)
    return fe.media[key]


TINY_SWAP = str.maketrans({'"': "'", "`": "'", ";": ",", "[": "(", "]": ")", "{": "(", "}": ")"})


def wrap_tiny(text, w):
    """O texto em linhas da fonte pequena de ate w pixels. Sem os acentos e
    com os sinais que ela nao tem trocados por parecidos (senao saem "?")."""
    import unicodedata
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().translate(TINY_SWAP)
    lines = []
    for para in text.split("\n"):
        line = ""
        for word in para.split():
            while tiny.width(word) > w:
                cut = max(1, w // 4)
                if line:
                    lines.append(line)
                    line = ""
                lines.append(word[:cut])
                word = word[cut:]
            joined = (line + " " + word).strip()
            if tiny.width(joined) <= w:
                line = joined
            else:
                lines.append(line)
                line = word
        lines.append(line)
    while lines and not lines[-1]:
        lines.pop()
    return lines


def draw_synopsis(fe, ui, game, box, now):
    """A sinopse debaixo das informacoes do modo lista, subindo devagar (do
    fim volta ao comeco, sem emenda), com um degrade transparente em cima e
    embaixo. Comeca SYNOPSIS_WAIT segundos depois de o cursor parar no jogo;
    a que cabe inteira fica parada."""
    x, y, w, h = box
    text = game_description(fe, game) if h >= 24 else ""
    if not text:
        return
    key = ("desc-img", text, w)
    img = fe.media.get(key)
    if img is None:
        lines = wrap_tiny(text, w - 2)
        img = pygame.Surface((w, max(1, len(lines) * 7)), pygame.SRCALPHA)
        for i, line in enumerate(lines):
            tiny.text(img, line, T.FG, 0, i * 7)
        remember(fe, key, img)
    if getattr(fe, "synopsis_game", None) is not game:
        fe.synopsis_game, fe.synopsis_at = game, now
    view = pygame.Surface((w, h), pygame.SRCALPHA)
    if img.get_height() <= h:
        view.blit(img, (0, 0))
    else:
        period = img.get_height() + h // 2
        moved = int(max(0.0, now - fe.synopsis_at - SYNOPSIS_WAIT) * SYNOPSIS_SPEED)
        off = moved % period
        view.blit(img, (0, -off))
        view.blit(img, (0, period - off))
        # O degrade de cima aparece aos poucos, com o texto ja subindo: parada,
        # a primeira linha fica inteira.
        top = min(SYNOPSIS_FADE, moved)
        view.blit(fade_mask(w, h, top), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    ui.blit(view, (x, y))


FADE_MASKS = {}


def fade_mask(w, h, top=SYNOPSIS_FADE):
    """A mascara do degrade: transparente nas bordas de cima (top pixels) e
    de baixo (SYNOPSIS_FADE pixels), opaca no meio."""
    if (w, h, top) not in FADE_MASKS:
        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        mask.fill((255, 255, 255, 255))
        for i in range(SYNOPSIS_FADE):
            mask.fill((255, 255, 255, round(255 * i / SYNOPSIS_FADE)), (0, h - 1 - i, w, 1))
        for i in range(top):
            mask.fill((255, 255, 255, round(255 * i / top)), (0, i, w, 1))
        FADE_MASKS[(w, h, top)] = mask
    return FADE_MASKS[(w, h, top)]


def looking(ui, x, y, w=None):
    """O aviso de que o scrape sozinho esta buscando a arte do jogo."""
    label = "LOOKING FOR ART..." if w is None or w >= tiny.width("LOOKING FOR ART...") + 6 else "SCRAPING..."
    w = w or tiny.width(label) + 8
    W.block(ui, (x, y, w, 10), T.BG_DEEP, None)
    pygame.draw.rect(ui, T.CYAN, (x, y, w, 10), 1)
    tiny.centered(ui, label, T.CYAN, x + w // 2, y + 3)


def full_shade(fe):
    """O escuro em cima e embaixo da imagem da tela cheia (feito uma vez)."""
    key = ("full_shade",)
    if key not in fe.media:
        shade = pygame.Surface((WW, HH), pygame.SRCALPHA)
        for y in range(HH):
            a = int(120 * (1 - y / 40)) if y < 40 else (int(165 * min(1, (y - (HH - 115)) / 60)) if y > HH - 115 else 0)
            pygame.draw.line(shade, T.SPACE + (max(0, a),), (0, y), (WW, y))
        remember(fe, key, shade)
    return fe.media[key]


def full_picture(fe, i):
    """O fundo da tela cheia para o jogo da linha i: o do escolhido e o
    video com o som (o Player); o dos outros, o video mudo ja aberto
    (fevideo.Grid) ou a imagem."""
    g = fe.rows[i][0]
    frame_ = None
    if getattr(fe, "video_ok", False):
        path = video_path(fe, g)
        if i == fe.cursor:
            fe.video_used = True
            start = fe.grid.offset(path, WW, HH) if getattr(fe, "grid", None) is not None else 0.0
            frame_ = fe.player.request(path, WW, HH, fe.abs_now, start)
        if frame_ is None and getattr(fe, "grid", None) is not None:
            frame_ = fe.grid.frame(path, WW, HH)
    if frame_:
        return pygame.image.frombuffer(frame_, (WW, HH), "RGB")
    return image(fe, media(fe, g, "snap") or media(fe, g, "box"), WW, HH, "cover") or static(fe, WW, HH, i)


def full_background(fe, back):
    """O fundo desliza com o cursor, como a coluna de miniaturas: o jogo de
    antes sai e o novo entra (de baixo, andando para baixo). Os videos de
    PRELOAD_ROWS jogos antes e depois ficam abertos, parados no primeiro
    quadro, para o novo ja entrar tocando."""
    pos = ease(fe, "full_bg", fe.cursor, fe.abs_now)
    base = int(math.floor(pos))
    frac = pos - base
    shown = [base] if frac < 0.002 else [base, base + 1]
    for i in shown:
        if 0 <= i < len(fe.rows):
            pic = full_picture(fe, i)
            if pic:
                back.blit(pic, (0, round((i - pos) * HH)))
    if getattr(fe, "grid", None) is not None:
        if getattr(fe, "video_ok", False):
            def paths(idx):
                return [p for p in (video_path(fe, fe.rows[k][0]) for k in idx if 0 <= k < len(fe.rows)) if p]
            near = range(fe.cursor - PRELOAD_ROWS, fe.cursor + PRELOAD_ROWS + 1)
            # O do jogo escolhido fica parado no primeiro quadro, o mesmo
            # com que o video com som (o Player) comeca: a troca entre os
            # dois nao pisca.
            fe.grid.update(paths([i for i in shown if i != fe.cursor]), paths(near), WW, HH)
        else:
            fe.grid.stop()
    back.blit(full_shade(fe), (0, 0))


def clone_badge(ui, right, y):
    """O selo do clone, no canto de cima a direita da miniatura da tela
    cheia e da grade (a seta para cima: o jogo pai vem antes); devolve onde comeca."""
    label = "CLONE"
    w = tiny.width(label) + 6
    x = right - w
    # Fino e discreto: um fundo preto leve e transparente, 1 pixel de
    # folga em volta da seta e do texto.
    shade = pygame.Surface((w, 7), pygame.SRCALPHA)
    shade.fill((0, 0, 0, 110))
    ui.blit(shade, (x, y))
    ui.fill(T.ORANGE, (x + 2, y + 1, 1, 1))
    ui.fill(T.ORANGE, (x + 1, y + 2, 3, 1))
    ui.fill(T.ORANGE, (x + 2, y + 3, 1, 3))
    tiny.text(ui, label, T.ORANGE, x + 5, y + 1)
    return x


FULL_LOGO = (110, 14)      # o logotipo do sistema no topo da tela cheia (cabe em), em cima da faixa
FULL_SHADOW = 2            # a sombra dele: o mesmo desenho escuro, esses pixels para a direita e para baixo
FULL_SHADOW_ALPHA = 140    # solida e transparente (de 255)
_full_logos = {}


def full_title_logo(name):
    """O logotipo do sistema da tela cheia com a sombra (o mesmo desenho
    escuro e transparente, FULL_SHADOW pixels para a direita e para baixo,
    sem borrar),
    feito uma vez; None sem logotipo."""
    logo = system_logo(name, *FULL_LOGO)
    if logo is None:
        return None
    key = (logo_key(name), logo.get_size())
    if key not in _full_logos:
        w, h = logo.get_size()
        out = pygame.Surface((w + FULL_SHADOW, h + FULL_SHADOW), pygame.SRCALPHA)
        dark = logo.copy()
        dark.fill((0, 0, 0, FULL_SHADOW_ALPHA), special_flags=pygame.BLEND_RGBA_MULT)
        out.blit(dark, (FULL_SHADOW, FULL_SHADOW))
        out.blit(logo, (0, 0))
        _full_logos[key] = out
    return _full_logos[key]


def draw_full(fe, ui, back, now):
    game = fe.game()
    with part(fe, back, "picture") as s:
        full_background(fe, s)
    cat = fe.category()
    with part(fe, ui, "title") as s:
        # O logotipo do sistema no canto de cima a esquerda, com sombra (o
        # fundo do jogo pode ser branco), e a faixa embaixo; sem logotipo, o nome.
        logo = full_title_logo(cat_logo(cat)) if cat and cat.get("name") else None
        if logo is not None:
            s.blit(logo, (SX, 9 + (FULL_LOGO[1] - logo.get_height() + FULL_SHADOW) // 2))
        else:
            W.text(s, (cat or {}).get("name", "").upper()[:24], T.RED, SX, 12)
        for i, c in enumerate(W.RAINBOW):
            pygame.draw.rect(s, c, (SX, 24 + i, 40, 1))
    with part(fe, ui, "chrome") as s:
        W.text(s, "%d/%d" % (fe.cursor + 1, len(fe.rows)), T.FG, SX + SW, 12, right=True)
        # O modo comercial: o indicador no canto de cima, a esquerda.
        if fe.commercial:
            coin_box(fe, s, SX, 34, now)
        if fe.scraping is game:
            looking(s, SX, 38 + COIN_H if fe.commercial else 36)
    # A roda de logos na lateral direita (o fichario): o logo do meio (o escolhido) o
    # maior e o mais perto do centro da tela, os outros inclinados em perspectiva,
    # menores e sobrepostos. Ela gira ate o jogo novo. Parado, os logos somem (os
    # cartoes viram de lado) e um balltop de arcade aparece no canto de baixo a
    # direita; o primeiro toque traz os logos de volta.
    geo = wheel_geom()
    now = fe.abs_now
    pos = ease(fe, "full_sel", fe.cursor, now, speed=12.0, reach=6)
    hide = wheel_hide(fe, now)
    if hide < 0.999:
        shade = wheel_shade(fe, geo)
        if hide > 0.001:
            shade = shade.copy()
            shade.fill((255, 255, 255, round(255 * (1 - hide))), special_flags=pygame.BLEND_RGBA_MULT)
        with part(fe, ui, "chrome") as s:
            s.blit(shade, (0, 0))
        half, first = geo["half"], int(math.floor(pos)) - geo["half"] - 2
        items = [(i, i - pos) for i in range(first, first + geo["n"] + 5)
                 if 0 <= i < len(fe.rows) and abs(i - pos) < half + 0.6]
        # Os de fora primeiro: o do meio fica por cima.
        for n, (i, d) in enumerate(sorted(items, key=lambda it: -abs(it[1]))):
            with part(fe, ui, "thumb", n) as s:
                wheel_item(fe, s, i, d, geo, fe.wheel_state[0])
    with part(fe, ui, "thumb", geo["n"]) as s:
        draw_stick(fe, s, now, hide)
    # O nome, o ano e os icones embaixo a esquerda (fora da roda). O logo em cima do nome
    # so aparece com a roda escondida: com ela a mostra, o logo do meio ja e o do jogo.
    right = geo["left"] - 8
    clone = is_clone(fe, game)
    with part(fe, ui, "logo") as s:
        full_logo(fe, s, game, right, hide, now)
    y = HH - 56
    with part(fe, ui, "text") as s:
        # O clone: o nome completo dele; o titulo que nao cabe (a roda deixa menos
        # largura) corre, nunca cortado.
        title = (game.get("Title") or game["Name"]) if clone else fe.fd.short_title(game)
        ticker(s, text_img(title.upper(), T.YELLOW, big=True), SX, y, right - SX, now)
        # A nota antes do ano e do fabricante.
        facts = rated_facts(s, game, SX, y + 12, right - SX, now, T.CYAN)
    # Sem nota, ano e fabricante os icones sobem para a linha vazia.
    iy = y + 24 if facts else y + 13
    with part(fe, ui, "icons") as s:
        icon_line(fe, s, game, SX, iy, right, 12)
        lit = link_mark(fe, game)
        if lit is not None:
            # O link, no fim da linha dos icones (os gabinetes da festa ficam nos
            # logos): o globo, aceso se alguem joga.
            globe_icon(s, right - 8, iy + 6, 6, lit)


# ── A roda de logos da tela cheia ───────────────────────────────────
# No lugar da coluna de miniaturas: os logos como cartoes de um fichario giratorio,
# numa linha vertical na lateral direita. O escolhido fica no meio, o maior e o mais
# perto do centro da tela; os outros se afastam num arco raso ("("), encolhem e se
# inclinam em perspectiva (em torno do eixo horizontal: a ponta de fora mais longe),
# sobrepostos e mais escuros; o primeiro e o ultimo somem num degrade. Sao cinco na
# tela deitada e sete na em pe. O jogo sem logo vira um cartao 4:3 com o titulo numa
# fonte suave (nao pixelada) e cores sorteadas pelo nome (as mesmas toda vez).
WHEEL_SRC = (192, 96)        # o logo lido (ou o cartao) antes de ir para a roda
WHEEL_FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "DejaVuSans-Bold.ttf")
WHEEL_CACHE = 160            # logos inclinados guardados
WHEEL_IDLE = 2.0             # segundos sem tocar no controle: os logos somem
WHEEL_HIDE, WHEEL_SHOW = 0.40, 0.32     # o tempo de sumir e de voltar (a TV desligando, wheel_tv)
WHEEL_TV_LAG = 0.6                      # o quanto o logo do meio desliga depois dos das pontas
WHEEL_TV_LINE = 0.6                     # ate aqui o logo achata numa linha; depois a linha vira um ponto
WHEEL_TV_LIGHT = 0.35                   # daqui em diante o logo achatando clareia
WHEEL_TV_COLOR = (235, 240, 255)        # a linha clara
_card_fonts = {}
_wheel_geoms = {}


def sign(x):
    return (x > 0) - (x < 0)


def wheel_shape(geo, d):
    """O logo do lugar d (jogos do escolhido; negativo: antes dele): o desvio em x do arco, o y do centro, a escala, a
    inclinacao (graus, positivo: a ponta de baixo mais longe) e o quanto escurece."""
    a, sg = abs(d), sign(d)
    return {"x": geo["arc"] * d * d, "y": geo["cy"] + geo["step"] * d, "sc": 1.06 - geo["sc"] * a if a else 1.06,
            "pitch": sg * min(68.0, geo["pitch"] * a), "dark": 1 - 0.30 * min(1.0, a / geo["half"])}


def wheel_geom():
    """A roda: cinco logos na tela deitada, sete na em pe; o tamanho do logo do meio, a folga do arco, o espaco entre
    eles, onde o do meio fica (xc, cy: o de fora encosta na margem segura da direita) e onde a roda comeca (left, para
    o resto da tela caber)."""
    key = (SX, SW, WW, HH, T.VERTICAL)
    geo = _wheel_geoms.get(key)
    if geo is None:
        n = 7 if T.VERTICAL else 5
        # Na tela deitada a roda e grande: os logos quase tocam o topo e a base da tela (o espaco entre eles vai a
        # 0,192 da altura); o arco e raso, para o conjunto ficar encostado na direita.
        bw = min(88, int(SW * 0.38)) if T.VERTICAL else min(108, int(SW * 0.375))
        geo = {"n": n, "half": n // 2, "bw": bw, "bh": round(bw * 0.43), "cy": HH // 2,
               "arc": (3.4 if n == 7 else 4.0) * bw / 86.0, "sc": 0.12 if n == 7 else 0.16,
               "pitch": 24.0 if n == 7 else 34.0, "step": 32 * HH / 240.0 if n == 7 else HH * 0.192}
        outer = max(wheel_shape(geo, float(d))["x"] + bw * wheel_shape(geo, float(d))["sc"] / 2
                    for d in (-geo["half"], geo["half"]))
        geo["xc"] = SX + SW - outer
        geo["left"] = round(geo["xc"]) - bw // 2 - 6
        _wheel_geoms[key] = geo
    return geo


def wheel_cache(fe):
    cache = getattr(fe, "wheel", None)
    if cache is None:
        cache = fe.wheel = {}
    return cache


def wheel_keep(cache, key, value):
    cache[key] = value
    while len(cache) > WHEEL_CACHE:
        del cache[next(iter(cache))]
    return value


def wheel_shade(fe, geo):
    """O escuro atras da roda, da esquerda para a direita, para o logo nao se perder sobre a imagem do jogo."""
    cache = wheel_cache(fe)
    key = ("shade", geo["left"], WW, HH)
    if key not in cache:
        band = pygame.Surface((WW, HH), pygame.SRCALPHA)
        for x in range(WW):
            a = round(155 * clamp01((x - (geo["left"] - 20)) / 70))
            if a:
                band.fill(T.SPACE + (a,), (x, 0, 1, HH))
        cache[key] = band
    return cache[key]


def rgba(surf):
    """A imagem em 32 bits com alfa (a PNG de paleta, sem tela aberta, vem em 8)."""
    if surf.get_bitsize() == 32 and surf.get_flags() & pygame.SRCALPHA:
        return surf
    out = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    out.blit(surf, (0, 0))
    return out


def card_font(size):
    font = _card_fonts.get(size)
    if font is None:
        try:
            font = pygame.font.Font(WHEEL_FONT, size)
        except (pygame.error, OSError):
            font = pygame.font.Font(None, size + 6)
        _card_fonts[size] = font
    return font


def card_colors(key):
    """As cores do cartao de um jogo, sorteadas pelo nome (sempre as mesmas): fundo em degrade,
    moldura da cor oposta e o texto claro."""
    digest = zlib.crc32(key.encode("utf-8"))
    rng = random.Random(digest)
    hue = (digest % 360) / 360.0
    s, v = rng.uniform(0.62, 0.92), rng.uniform(0.62, 0.90)

    def hsv(h, sat, val):
        return tuple(round(c * 255) for c in colorsys.hsv_to_rgb(h % 1.0, sat, val))
    return (hsv(hue, s, v), hsv(hue + rng.uniform(0.05, 0.14), s, v * 0.50), hsv(hue + 0.5, rng.uniform(0.30, 0.55), 1.0))


def text_card(title, key):
    """O jogo sem logo: um cartao 4:3 com o titulo quebrado em linhas, numa fonte suave (TTF) no maior
    tamanho que cabe, sobre cores sorteadas pelo nome."""
    cw, ch = 128, 96
    top, bottom, accent = card_colors(key)
    card = pygame.Surface((cw, ch), pygame.SRCALPHA)
    for y in range(ch):
        k = y / (ch - 1)
        card.fill(tuple(round(a + (b - a) * k) for a, b in zip(top, bottom)), (0, y, cw, 1))
    mask = pygame.Surface((cw, ch), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, cw, ch), border_radius=10)
    card.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    pygame.draw.rect(card, accent, (2, 2, cw - 4, ch - 4), 3, border_radius=8)
    inner_w, inner_h = cw - 18, ch - 16
    lines, font = [title], card_font(8)
    for size in range(24, 7, -1):
        font = card_font(size)
        lines, line = [], ""
        for word in title.split():
            trial = (line + " " + word).strip()
            if font.size(trial)[0] <= inner_w or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
        step = font.get_linesize()
        if all(font.size(t)[0] <= inner_w for t in lines) and step * len(lines) <= inner_h:
            break
    step = font.get_linesize()
    y = (ch - step * len(lines)) // 2
    for text_line in lines:
        img = font.render(text_line, True, (255, 255, 255))
        card.blit(img, ((cw - img.get_width()) // 2, y))
        y += step
    return card


def wheel_source(fe, game):
    """(imagem, eh_cartao) do jogo na roda: o logo (lido uma vez, pelo image) ou o cartao de texto."""
    path = media(fe, game, "logo")
    img = image(fe, path, WHEEL_SRC[0], WHEEL_SRC[1], "fit") if path else None
    if img is not None:
        return rgba(img), False
    cache = wheel_cache(fe)
    key = ("card", game["_system"]["key"], game["Name"])
    if key not in cache:
        wheel_keep(cache, key, text_card(fe.fd.short_title(game), game["Name"]))
    return cache[key], True


def wheel_warp(img, w, h, tilt):
    """O logo em w x h inclinado tilt graus em torno do eixo horizontal (positivo: a ponta de baixo
    mais longe): a largura cai de uma ponta a outra, em faixas de 2 linhas."""
    base = pygame.transform.smoothscale(img, (w, h))
    if abs(tilt) < 1:
        return base
    k = 0.30 * math.sin(math.radians(min(abs(tilt), 60)))
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(0, h, 2):
        t = (y + 1) / max(1, h - 1)
        wc = max(2, round(w * (1 - k * (t if tilt > 0 else 1 - t))))
        band = base.subsurface((0, y, w, min(2, h - y)))
        out.blit(pygame.transform.smoothscale(band, (wc, band.get_height())), ((w - wc) // 2, y))
    return out


def wheel_fade(surf, outer_top, strength):
    """O degrade: a ponta de fora do logo (a de cima nos de cima, a de baixo nos de baixo) some aos poucos."""
    if strength <= 0.01:
        return
    w, h = surf.get_size()
    grad = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(h):
        u = i / max(1, h - 1)
        u = u if outer_top else 1 - u
        grad.fill((255, 255, 255, round(255 * (1 - strength * (1 - u) ** 1.3))), (0, i, w, 1))
    surf.blit(grad, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)


def wheel_alpha(a, n=5):
    """Quanto do logo aparece a a jogos do escolhido: cheio no meio, e some no primeiro e no ultimo (a 2,5 jogos nos cinco,
    a 3,5 nos sete)."""
    if n >= 7:
        if a <= 1:
            return 1 - 0.06 * a
        if a <= 2:
            return 0.94 - 0.20 * (a - 1)
        if a <= 3:
            return 0.74 - 0.40 * (a - 2)
        return max(0.0, 0.34 * (1 - (a - 3) / 0.5))
    if a <= 1:
        return 1 - 0.08 * a
    if a <= 2:
        return 0.92 - 0.40 * (a - 1)
    return max(0.0, 0.52 * (1 - (a - 2) / 0.5))


def stack_badge(ui, clones, right, bottom):
    """O selo do pai com clones: dois quadradinhos empilhados e quantas versoes ele tem (o pai e os clones)."""
    if not clones:
        return
    label = str(len(clones) + 1)
    w = tiny.width(label) + 14
    x, y = right - w, bottom - 10
    ui.fill(T.BG_DEEP, (x, y, w, 10))
    pygame.draw.rect(ui, T.PINK, (x, y, w, 10), 1)
    pygame.draw.rect(ui, T.CYAN, (x + 4, y + 3, 4, 4), 1)
    pygame.draw.rect(ui, T.CYAN, (x + 2, y + 2, 4, 4), 1)
    tiny.text(ui, label, T.FG, x + 11, y + 2)


def wheel_tv(a, half, hide):
    """Quanto da TV desligando o logo a a jogos do escolhido ja andou (0 a 1) com a roda hide escondida (0 a 1, sem
    suavizar): os das pontas primeiro, o do meio por ultimo; voltando, o mesmo caminho ao contrario."""
    k = clamp01(1 - a / half)
    return clamp01(hide * (1 + WHEEL_TV_LAG) - k * WHEEL_TV_LAG)


def wheel_item(fe, ui, i, d, geo, hide=0.0):
    """O logo (ou o cartao) do jogo da linha i, a d jogos do escolhido (negativo: antes dele). hide, de 0 a 1 (sem
    suavizar): os logos somindo (parados) como uma TV desligando (wheel_tv): cada um achata numa linha clara e a linha
    encolhe num ponto; voltam ao contrario."""
    game = fe.rows[i][0]
    src, card = wheel_source(fe, game)
    a = abs(d)
    p = wheel_shape(geo, d)
    x = geo["xc"] + p["x"]
    box_h = geo["bh"] * (1.4 if card else 1.0)
    box_w = box_h * 4 / 3 if card else geo["bw"]
    iw, ih = src.get_size()
    k = min(box_w * p["sc"] / iw, box_h * p["sc"] / ih)
    w = max(6, round(iw * k))

    def tall(pitch):
        return max(6, round(ih * k * max(0.18, math.cos(math.radians(min(abs(pitch), 85)) * 0.7))))
    if i == fe.cursor and a < 0.5:
        fe.sel_rect = pygame.Rect(round(x - w / 2), round(p["y"] - tall(p["pitch"]) / 2), w, tall(p["pitch"]))
    alpha = wheel_alpha(a, geo["n"])
    tv = wheel_tv(a, geo["half"], hide)
    if alpha <= 0.01 or tv >= 1:
        return
    pitch = p["pitch"]
    h = tall(pitch)
    strength = round(clamp01((a - (geo["half"] - 0.8)) / 1.0) * 0.8 * 8) / 8
    cache = wheel_cache(fe)
    key = ("pic", game["Name"], id(src), w, h, round(pitch), strength, d < 0, round(p["dark"] * 20))
    pic = cache.get(key)
    if pic is None:
        pic = wheel_warp(src, w, h, pitch)
        wheel_fade(pic, d < 0, strength)
        if p["dark"] < 0.995:
            shade = round(255 * p["dark"])
            pic.fill((shade, shade, shade, 255), special_flags=pygame.BLEND_RGBA_MULT)
        wheel_keep(cache, key, pic)
    left, top = round(x - w / 2), round(p["y"] - h / 2)
    if tv <= 0:
        pic.set_alpha(round(255 * clamp01(alpha)))
        ui.blit(pic, (left, top))
        if a < 1.5 and hide < 0.05:
            stack_badge(ui, fe.rows[i][2], left + w, top + h)
        return
    cy = top + h // 2
    if tv < WHEEL_TV_LINE:
        # Achatando (linhas inteiras, sem suavizar), e clareando no fim.
        flat = max(1, round(h * (1 - tv / WHEEL_TV_LINE)))
        img = pygame.transform.scale(pic, (w, flat))
        if tv > WHEEL_TV_LIGHT:
            img.fill((90, 90, 90, 0), special_flags=pygame.BLEND_RGBA_ADD)
        img.set_alpha(round(255 * clamp01(alpha)))
        ui.blit(img, (left, cy - flat // 2))
    else:
        # A linha clara encolhendo num ponto.
        lw = max(1, round(w * (1 - (tv - WHEEL_TV_LINE) / (1 - WHEEL_TV_LINE))))
        ui.fill(WHEEL_TV_COLOR, (left + w // 2 - lw // 2, cy, lw, 1))


LOGO_OUT = 0.10                 # o logo de cima do nome some em 0,1 s ao primeiro toque


def full_logo(fe, ui, game, right, hide, now=None):
    """O logo do jogo embaixo a esquerda, em cima do nome: aparece quando a roda some (hide de 0,4 a 1). Ao primeiro toque
    ele some depressa (LOGO_OUT) e ainda e o do jogo que estava la: o cursor ja andou, mas o logo do jogo seguinte nao
    aparece trocado, so a roda volta; o do jogo novo vem quando a roda sumir de novo. O clone nao tem (o logo seria o do
    pai)."""
    state = getattr(fe, "logo_state", None)
    if state is None:
        state = fe.logo_state = {"game": None, "alpha": 0.0, "t": now}
    dt = 0.0 if now is None or state["t"] is None else max(0.0, min(0.1, now - state["t"]))
    state["t"] = now
    shown = state["game"]
    if shown is not None and shown is not game and shown.get("Name") != game.get("Name"):
        # O cursor mudou com o logo a mostra: o de antes sai, o novo so depois (com a roda escondida de novo).
        state["alpha"] = max(0.0, state["alpha"] - (dt / LOGO_OUT if dt else 1.0))
        if state["alpha"] <= 0:
            state["game"] = None
    else:
        want = clamp01((hide - 0.4) / 0.6)
        # (so com a roda sumindo: com ela voltando, o do jogo novo piscava aqui)
        if state["game"] is None and want > 0 and hide >= state.get("hide", 0.0) and not is_clone(fe, game):
            state["game"] = game
        if want >= state["alpha"]:
            state["alpha"] = want if hide >= state.get("hide", 0.0) else state["alpha"]
        else:
            state["alpha"] = max(want, state["alpha"] - (dt / LOGO_OUT if dt else 1.0))
    state["hide"] = hide
    shown, alpha = state["game"], state["alpha"]
    if shown is None or alpha <= 0:
        return
    logo = image(fe, media(fe, shown, "logo"), min(200, right - SX), 44)
    if logo is None:
        return
    logo.set_alpha(round(255 * alpha))
    ui.blit(logo, (SX, HH - 62 - logo.get_height()))
    logo.set_alpha(255)


def wheel_hide(fe, now):
    """Quanto da roda esta escondido, de 0 (a mostra) a 1 (so o balltop): os logos somem depois de WHEEL_IDLE s sem
    tocar no controle e voltam ao primeiro toque. Com um menu aberto, ou nos prints, ficam a mostra."""
    last = getattr(fe, "last_input", None)
    busy = getattr(fe, "shot", None) or getattr(fe, "overlay", None) or last is None
    target = 0.0 if busy or now - last < WHEEL_IDLE else 1.0
    state = getattr(fe, "wheel_state", None)
    if state is None:
        state = fe.wheel_state = [0.0, now]
    h, before = state
    dt = max(0.0, min(0.1, now - before))
    if target > h:
        h = min(1.0, h + dt / WHEEL_HIDE)
    elif target < h:
        h = max(0.0, h - dt / WHEEL_SHOW)
    fe.wheel_state = [h, now]
    return h * h * (3 - 2 * h)


# ── O balltop que aparece quando a roda some ────────────────────────
# Uma alavanca de arcade em pixel-art 16 bits (bola roxa, aro rosa, haste ciano): a base
# pequena e redonda, a haste curta. Sobe e desce sozinha em tempos sorteados (no maximo
# 2 s entre um movimento e outro): a haste GIRA em torno do pivo (uma projecao 3D, a
# camera um pouco de cima e de lado), a bola anda num arco, menor para longe (cima) e
# maior para perto (baixo). Aparece e some em pontilhado, em quatro passos.
STICK_SIZE = (56, 44)
STICK_TILT = 32.0                   # graus de curso da haste
STICK_PLATE = ((40, 30, 70), (255, 121, 198), (22, 16, 40))              # a face, o aro e a borda
STICK_BALL = ((90, 50, 140), (189, 147, 249), (222, 190, 255), (250, 236, 255))
STICK_SHAFT = ((139, 233, 253), (230, 250, 255), (50, 120, 140))         # o corpo, a luz e a sombra
STICK_INK = (22, 22, 34)
STICK_WAIT = (0.35, 2.0)            # a espera sorteada entre os movimentos (s)
STICK_MOVE = 0.45                   # a duracao de um movimento (s)
# A elevacao (a camera de cima, que da o curso na vertical) e o giro (o lado: so um pouco, para a haste torcer de leve
# e a bola nao andar na diagonal).
STICK_CAM = (math.radians(40), math.radians(8))
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


STICK_FOOT = 43                     # a linha da camada onde a base do balltop termina


def stick_pos():
    """O canto de baixo a direita, com a base do balltop na mesma linha de baixo dos icones do jogo (a fileira deles, em
    draw_full, vai de HH - 32 a HH - 20)."""
    return SX + SW - STICK_SIZE[0] + 3, HH - 20 - STICK_FOOT


def _ellipse(surf, color, cx, cy, rx, ry, width=0):
    pygame.draw.ellipse(surf, color, (round(cx - rx), round(cy - ry), max(1, round(2 * rx)), max(1, round(2 * ry))), width)


def _line(surf, color, a, b, width=1):
    pygame.draw.line(surf, color, (round(a[0]), round(a[1])), (round(b[0]), round(b[1])), width)


def stick_draw(lean):
    """O balltop numa camada de 56x44, com a inclinacao lean (-1: empurrado para cima, para longe; +1: puxado para baixo,
    para perto). Tudo em pixels inteiros, sem suavizar; a luz vem de cima a esquerda."""
    surf = pygame.Surface(STICK_SIZE, pygame.SRCALPHA)
    cx, by, base_rx = STICK_SIZE[0] // 2, 33, 15
    ry = max(3, round(base_rx * 0.36))
    face, rim, edge = STICK_PLATE
    _ellipse(surf, STICK_INK, cx, by + 4, base_rx + 1, ry + 1)
    _ellipse(surf, edge, cx, by + 3, base_rx, ry)
    _ellipse(surf, face, cx, by, base_rx, ry)
    _ellipse(surf, rim, cx, by, base_rx, ry, 1)
    for sx in (-10, 10):                                           # os parafusos
        surf.fill(STICK_INK, (cx + sx - 1, by - 1, 3, 2))
        surf.fill((235, 238, 250), (cx + sx, by - 1, 1, 1))
    elev, yaw = STICK_CAM
    phi = math.radians(-lean * STICK_TILT)
    length = 16
    sx = length * math.sin(phi) * math.sin(yaw)
    sy = length * (math.cos(phi) * math.cos(elev) + math.sin(phi) * math.cos(yaw) * math.sin(elev))
    scale = 1 - 0.22 * math.sin(phi) * math.cos(yaw)
    center = (cx + sx, by - 1 - sy)
    r = 8 * scale
    _ellipse(surf, edge, cx + sx * 0.5 + 2, by + 1 + ry * 0.3, max(3, r * 0.8), max(1, ry * 0.45))   # a sombra
    boot_top = (cx + sx * 0.28, by - 4)
    bw = 7
    pygame.draw.polygon(surf, (24, 24, 36), [(cx - bw, by + 2), (cx + bw, by + 2), (round(boot_top[0] + 2), round(boot_top[1])),
                                             (round(boot_top[0] - 2), round(boot_top[1]))])
    _ellipse(surf, (24, 24, 36), cx, by + 2, bw, 3)
    _ellipse(surf, (62, 62, 88), cx - 1, by + 1, 4, 1, 1)
    body, hi, lo = STICK_SHAFT
    dx, dy = center[0] - boot_top[0], center[1] - boot_top[1]
    dist = math.hypot(dx, dy) or 1
    tip = (center[0] - dx / dist * (r - 1), center[1] - dy / dist * (r - 1))
    _line(surf, STICK_INK, boot_top, tip, 5)
    _line(surf, lo, boot_top, tip, 3)
    _line(surf, body, (boot_top[0] - 1, boot_top[1]), (tip[0] - 1, tip[1]), 2)
    _line(surf, hi, (boot_top[0] - 1, boot_top[1]), (tip[0] - 1, tip[1]), 1)
    bx, bz, rr = round(center[0]), round(center[1]), max(3, round(r))
    pal = STICK_BALL
    pygame.draw.circle(surf, STICK_INK, (bx, bz), rr + 1)
    pygame.draw.circle(surf, pal[0], (bx, bz), rr)
    pygame.draw.circle(surf, pal[1], (bx - 1, bz - 1), max(2, rr - 2))
    pygame.draw.circle(surf, pal[2], (bx - 2, bz - 2), max(2, rr - 5))
    surf.fill(pal[3], (bx - rr // 2 - 1, bz - rr // 2 - 1, 3, 2))
    surf.fill((255, 255, 255), (bx - rr // 2, bz - rr // 2 - 1, 1, 1))
    return surf


def stick_curve(u):
    """A inclinacao de um movimento, u segundos depois de comecar: vai ao fim do curso em 0,09 s com 12% de excesso, segura
    ate 0,27 s e volta ao centro com um balanco (a mola) ate 0,45 s. 1 = o fim do curso."""
    if u < 0 or u > STICK_MOVE:
        return 0.0
    if u < 0.09:
        return 1.12 * (1 - (1 - u / 0.09) ** 2)
    if u < 0.14:
        return 1.12 - 0.12 * (u - 0.09) / 0.05
    if u < 0.27:
        return 1.0
    if u < 0.34:
        return 1.0 - 1.18 * (u - 0.27) / 0.07
    return -0.18 * (1 - (u - 0.34) / 0.11)


def stick_lean(state, now):
    """A inclinacao do balltop agora: os movimentos sao sorteados (a espera entre eles vai de STICK_WAIT[0] a
    STICK_WAIT[1] s, e a direcao, para cima ou para baixo, cai ao acaso)."""
    rng, schedule = state["rng"], state["schedule"]
    while not schedule or schedule[-1][0] + STICK_MOVE < now:
        begin = schedule[-1][0] + STICK_MOVE if schedule else state["t0"] + 0.2
        schedule.append((begin + rng.uniform(*STICK_WAIT), rng.choice((-1, 1))))
    del schedule[:-4]
    for begin, direction in schedule:
        if begin <= now <= begin + STICK_MOVE:
            return direction * stick_curve(now - begin)
    return 0.0


def stick_dissolve(fe, surf, shown):
    """Aparece (ou some) em pontilhado, como numa tela de 16 bits: shown de 0 a 1, em quatro passos."""
    step = round(clamp01(shown) * 4)
    if step >= 4:
        return surf
    out = surf.copy()
    cache = wheel_cache(fe)
    mask = cache.get(("dither", step))
    if mask is None:
        mask = pygame.Surface(STICK_SIZE, pygame.SRCALPHA)
        mask.fill((255, 255, 255, 0))
        cut = step * 4
        for y in range(STICK_SIZE[1]):
            for x in range(STICK_SIZE[0]):
                if BAYER[y % 4][x % 4] < cut:
                    mask.set_at((x, y), (255, 255, 255, 255))
        cache[("dither", step)] = mask
    out.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return out


def draw_stick(fe, ui, now, hide):
    """O balltop no canto de baixo a direita: aparece em pontilhado quando os cartoes ja viraram (hide > 0,5), mexe
    sozinho, e some ao primeiro toque."""
    shown = clamp01((hide - 0.5) / 0.5)
    state = getattr(fe, "stick", None)
    if state is None:
        state = fe.stick = {"t0": None, "schedule": [], "rng": random.Random()}
    if shown <= 0:
        if hide < 0.5:
            state["t0"], state["schedule"] = None, []
        return
    if state["t0"] is None:
        state["t0"] = now
    lean = stick_lean(state, now)
    cache = wheel_cache(fe)
    key = ("stick", round(lean * 24))
    sprite = cache.get(key)
    if sprite is None:
        sprite = wheel_keep(cache, key, stick_draw(round(lean * 24) / 24))
    ui.blit(stick_dissolve(fe, sprite, shown), stick_pos())


# ── A dialog dos clones (tela cheia e grade) ────────────────────────
# O pai com clones aparece uma vez so na grade e na tela cheia; o 1 abre uma
# dialog com todas as versoes (a linha MAIN SET e uma por clone, como o [+] da
# lista): ela cresce da miniatura (ou do logo) dele num contorno de cinco
# passos e o conteudo entra no fim. Escolher pisca a linha (como o PLAY), a
# dialog encolhe de volta e abre o menu do jogo da versao; fechar toca o
# mesmo ao contrario, mais depressa.
CLONES_OPEN, CLONES_CLOSE, CLONES_FLASH = 0.20, 0.12, 0.14
CLONES_HEAD, CLONES_ROW, CLONES_FOOT = 30, 14, 16


def clones_rows_max():
    """Quantas versoes cabem na dialog (as de mais rolam)."""
    return max(3, (HH - 2 * (T.SAFE_Y + 4) - CLONES_HEAD - CLONES_FOOT) // CLONES_ROW)


def clones_pos(ov, now):
    """A moldura da linha escolhida: desliza em 0,04 s, so ela (o nome fica na linha dele)."""
    return ov["prev"] + (ov["sel"] - ov["prev"]) * clamp01((now - ov["sel_t"]) / 0.04)


def clones_geom(fe, ov):
    """O retangulo do cartao, guardado: a largura segue o titulo e as linhas que cabem."""
    geom = ov.get("geom")
    if geom is None:
        rows = ov["rows"]
        shown = min(len(rows), clones_rows_max())
        h = CLONES_HEAD + shown * CLONES_ROW + CLONES_FOOT
        title = fe.fd.short_title(rows[0][1]).upper()
        widest = max([W.width(title)] + [W.width(label) for label, _ in rows if W.width(label) <= 210])
        w = max(208, min(SW - 8, widest + 24))
        geom = ov["geom"] = (pygame.Rect((WW - w) // 2, (HH - h) // 2 - 4, w, h), shown)
    return geom


def clones_progress(fe, ov):
    """(u, fechando): u de 0 (fechada) a 1 (aberta). Escolhida uma versao, a dialog fecha depois do
    pisca; o Esc fecha logo."""
    if getattr(fe, "shot", None):
        return 1.0, False
    now, t0 = fe.abs_now, ov["t0"]
    close = ov.get("close_t") or (ov["pick_t"] + CLONES_FLASH if ov.get("pick_t") else None)
    if close is None or now < close:
        return clamp01((now - t0) / CLONES_OPEN), False
    u0 = clamp01((close - t0) / CLONES_OPEN)
    return u0 * (1 - clamp01((now - close) / CLONES_CLOSE)), True


def clones_dim(fe, now):
    """O escurecimento atras da dialog (160 aberta); escolhida a versao, fica ate o menu do jogo
    abrir (ele continua dali)."""
    ov = fe.ov
    if getattr(fe, "shot", None) or not ov:
        return 160
    u, closing = clones_progress(fe, ov)
    return 160 if closing and ov.get("pick_t") else round(160 * clamp01(u * 1.4))


def clones_layer(fe, ov, t):
    """O cartao inteiro, no lugar final, numa camada com alfa."""
    layer = pygame.Surface((WW, HH), pygame.SRCALPHA)
    rect, shown = clones_geom(fe, ov)
    rows, sel = ov["rows"], ov["sel"]
    card(layer, rect)
    title = fe.fd.short_title(rows[0][1]).upper()
    start = max(0.0, fe.abs_now - ov["t0"] - 0.5)
    ticker(layer, text_img(title, T.YELLOW), rect.x + 8, rect.y + 8, rect.w - 16, start)
    tiny.text(layer, "%d VERSIONS" % len(rows), T.COMMENT, rect.x + 8, rect.y + 20)
    # A janela das linhas: a escolhida sempre dentro dela.
    top = max(0, min(ov.get("top", 0), len(rows) - shown))
    if sel < top:
        top = sel
    elif sel >= top + shown:
        top = sel - shown + 1
    ov["top"] = top
    lit = False
    if ov.get("pick_t") and not getattr(fe, "shot", None):
        age = fe.abs_now - ov["pick_t"]
        lit = age < 0.035 or age >= 0.07              # acende, apaga, acende: o aperto do PLAY
    # Primeiro a moldura (por baixo, em pixels inteiros), depois cada nome na linha dele.
    frame_y = rect.y + CLONES_HEAD + round((clones_pos(ov, fe.abs_now) - top) * CLONES_ROW)
    frame = (rect.x + 6, frame_y, rect.w - 12, 12)
    if lit:
        layer.fill(T.PINK, frame)
        pygame.draw.rect(layer, (255, 255, 255), frame, 1)
    else:
        tile_frame(layer, frame, True, t)
        pygame.draw.rect(layer, T.PINK, frame, 1)
    x, room = rect.x + 12, rect.w - 24 - (6 if len(rows) > shown else 0)
    for k in range(top, top + shown):
        y = rect.y + CLONES_HEAD + (k - top) * CLONES_ROW
        label = rows[k][0]
        if k == sel:
            wait = max(0.0, fe.abs_now - max(ov["t0"], ov["sel_t"]) - 0.5)
            ticker(layer, text_img(label, T.SPACE if lit else T.FG), x, y + 2, room, wait)
        else:
            W.text(layer, fit(label, room), T.CYAN, x, y + 2)
    if len(rows) > shown:
        W.scrollbar(layer, rect.right - 8, rect.y + CLONES_HEAD, shown * CLONES_ROW - 2, top, shown, len(rows))
    foot = rect.bottom - 12
    tiny.text(layer, "1: SELECT   2: BACK", T.COMMENT, rect.x + 8, foot)
    count = "%d/%d" % (sel + 1, len(rows))
    tiny.text(layer, count, T.COMMENT, rect.right - 8 - tiny.width(count), foot)
    return layer


def draw_clones(fe, ui, t):
    """A dialog: o contorno cresce da miniatura (ou do logo) do pai ate o cartao em cinco passos, e o
    conteudo entra no fim; fechar e o mesmo ao contrario."""
    ov = fe.ov
    u, closing = clones_progress(fe, ov)
    if u <= 0:
        return
    if u >= 1:
        ui.blit(clones_layer(fe, ov, t), (0, 0))
        return
    rect = clones_geom(fe, ov)[0]
    origin = pygame.Rect(ov["origin"]) if ov.get("origin") else pygame.Rect(0, 0, 0, 0).move(rect.center).inflate(40, 30)
    q = max(1, math.ceil(u * 5 - 1e-6)) / 5
    box = pygame.Rect(round(origin.x + (rect.x - origin.x) * q), round(origin.y + (rect.y - origin.y) * q),
                      round(origin.w + (rect.w - origin.w) * q), round(origin.h + (rect.h - origin.h) * q))
    card(ui, box)


def grid_image(fe, g, w, h):
    """A miniatura 4:3 da grade: a tela do jogo cortada para encher; sem
    ela, a capa inteira."""
    shot = media(fe, g, "snap")
    if shot:
        return image(fe, shot, w, h, "cover")
    return image(fe, media(fe, g, "box"), w, h)


def video_path(fe, game):
    key = ("video", game["_system"]["key"], game["Name"])
    if key not in fe.media:
        remember(fe, key, fe.lib.video(game))
    return fe.media[key]


def grid_picture(fe, g, w, h, index):
    """A miniatura da grade: o video do jogo (o do escolhido com o som, pelo
    Player; os outros mudos, pelo fevideo.Grid) ou a imagem."""
    frame_ = None
    if getattr(fe, "video_ok", False):
        path = video_path(fe, g)
        if index == fe.cursor:
            fe.video_used = True
            start = fe.grid.offset(path, w, h) if getattr(fe, "grid", None) is not None else 0.0
            frame_ = fe.player.request(path, w, h, fe.abs_now, start)
        if frame_ is None and getattr(fe, "grid", None) is not None:
            frame_ = fe.grid.frame(path, w, h)
    if frame_:
        return pygame.image.frombuffer(frame_, (w, h), "RGB")
    return grid_image(fe, g, w, h)


def grid_videos(fe, top_row, rows_shown, w, h):
    """Os videos da grade: tocando os das fileiras a vista, prontos (parados no
    primeiro quadro) os de PRELOAD_ROWS fileiras antes e depois."""
    if getattr(fe, "grid", None) is None:
        return
    if not getattr(fe, "video_ok", False):
        fe.grid.stop()
        return
    cols = grid_cols(fe)

    def paths(r0, r1):
        out = []
        for i in range(max(0, r0) * cols, min(len(fe.rows), r1 * cols)):
            p = video_path(fe, fe.rows[i][0])
            if p:
                out.append(p)
        return out
    visible = paths(top_row, top_row + rows_shown + 1)
    preload = paths(top_row - PRELOAD_ROWS, top_row) + paths(top_row + rows_shown + 1,
                                                              top_row + rows_shown + 1 + PRELOAD_ROWS)
    # O escolhido parado no primeiro quadro, ate o video com som (o Player)
    # chegar nele: sem a piscada da troca.
    chosen = video_path(fe, fe.rows[fe.cursor][0]) if fe.rows else None
    if chosen in visible:
        visible.remove(chosen)
        preload.append(chosen)
    fe.grid.update(visible, preload, w, h)


def draw_flow(fe, ui, now):
    with part(fe, ui, "title") as s:
        frame(fe, s)
    # A grade: tres por fileira, miniaturas 4:3 (3:4 no monitor em pe) com a
    # tela do jogo (sem ela, a capa inteira); a esquerda as setas de quando
    # ha mais fileiras, no canto direito a barra de rolagem.
    (tw, th), (bw, bh), rows_shown, gap = grid_geom(fe)
    cols = grid_cols(fe)
    x0 = SX + (SW - 8 - (cols * tw + (cols - 1) * gap)) // 2
    y0 = 40 if th <= 60 else 38
    step_y = th + (8 if th <= 60 else 4)
    row, top_row = fe.cursor // cols, fe.top // cols
    if row < top_row:
        top_row = row
    elif row > top_row + rows_shown - 1:
        top_row = row - rows_shown + 1
    fe.top = top_row * cols
    total_rows = (len(fe.rows) + cols - 1) // cols
    # As fileiras deslizam ate o lugar novo, e a moldura rosa ate o jogo
    # escolhido; todo jogo do mesmo tamanho, nenhum escurecido.
    now_abs = fe.abs_now
    ftop = ease(fe, "flow_top", top_row, now_abs)
    frow = ease(fe, "flow_row", row, now_abs)
    fcol = ease(fe, "flow_col", fe.cursor % cols, now_abs)
    gw = cols * tw + (cols - 1) * gap
    ui.set_clip((x0 - 3, y0 - 3, gw + 6, rows_shown * step_y + 2))
    sel = None
    first_row = int(math.floor(ftop))
    for i in range(first_row * cols, min(len(fe.rows), (first_row + rows_shown + 1) * cols)):
        r, c = divmod(i, cols)
        x, y = x0 + c * (tw + gap), round(y0 + (r - ftop) * step_y)
        if i == fe.cursor:
            sel = fe.rows[i][0]
        # As cartas viram na diagonal, do canto de cima a esquerda.
        with part(fe, ui, "thumb", r - first_row + c) as s:
            flow_thumb(fe, s, i, x, y, tw, th)
        W.hit(pygame.Rect(x, y, tw, th).clip(ui.get_clip()), ("goto", i))
    grid_videos(fe, top_row, rows_shown, tw - 2, th - 2)
    with part(fe, ui, "chrome") as s:
        fx = round(x0 + fcol * (tw + gap))
        fy = round(y0 + (frow - ftop) * step_y)
        pygame.draw.rect(s, T.PINK, (fx - 2, fy - 2, tw + 4, th + 4), 2)
        fe.sel_rect = pygame.Rect(fx, fy, tw, th)      # de onde a dialog dos clones cresce
    ui.set_clip(None)
    with part(fe, ui, "chrome") as s:
        # No canto, a barra de rolagem com uma seta pequena em cima e embaixo.
        bx_, by_, bh_ = SX + SW - 2, y0 + 7, rows_shown * step_y - 22
        W.scrollbar(s, bx_, by_, bh_, top_row, rows_shown, max(rows_shown, total_rows))
        arrow(s, bx_ + 2, by_ - 4, (0, -1), T.PINK if top_row > 0 else T.LINE, 3)
        arrow(s, bx_ + 2, by_ + bh_ + 4, (0, 1), T.PINK if top_row + rows_shown < total_rows else T.LINE, 3)
        if sel:
            # A aba debaixo das miniaturas, do lado do jogo escolhido: mais um
            # toque para aquele lado troca a romlist.
            col = fe.cursor % cols
            if len(fe.cats) > 1 and (col == cols - 1 or fe.cursor == len(fe.rows) - 1 or col == 0):
                side = 1 if (col == cols - 1 or fe.cursor == len(fe.rows) - 1) else -1
                nxt = fe.cats[(fe.cat + side) % len(fe.cats)]["name"].upper()
                bottom_tab(s, nxt, side, x0, gw, y0 + rows_shown * step_y - 4)
    g = fe.game()
    # No modo comercial o logo, os textos e os icones sobem um pouco, os
    # icones vao em duas linhas, e o indicador fica no canto de baixo a
    # direita.
    commercial = fe.commercial
    y = HH - 52 if commercial else HH - 46
    clone = is_clone(fe, g)
    # Em pe nao ha largura para o logo, os icones e o indicador: o nome.
    vertical = getattr(fe, "vertical", False)
    narrow = commercial and vertical
    logo = None if clone or narrow else image(fe, media(fe, g, "logo"), 110, 30)
    # Em pe, uma margem a direita (o texto nao encosta na borda da tela) e o
    # que nao cabe corre em circulo.
    right = SX + SW - (8 if vertical else 0)
    tx = SX
    if logo:
        with part(fe, ui, "logo") as s:
            blit_center(s, logo, SX, y, 110, 30)
        tx = SX + 118
    with part(fe, ui, "text") as s:
        if logo:
            facts_x, facts_w = tx, right - tx
        else:
            if vertical:
                title = (g.get("Title") or g["Name"]) if clone else fe.fd.short_title(g)
                ticker(s, text_img(title.upper(), T.YELLOW), SX, y + 2, 92, now)
            else:
                # O clone: o nome completo (o logo seria o do pai); o titulo
                # que nao cabe corre.
                title = (g.get("Title") or g["Name"]) if clone else fe.fd.short_title(g)
                ticker(s, text_img(title.upper(), T.YELLOW), SX, y + 2, 150, now)
            facts_x, facts_w = (SX + 100, right - SX - 100) if vertical else (SX + 154, 150)
            tx = SX
        # A nota antes do ano e do fabricante.
        facts = rated_facts(s, g, facts_x, y + 2, facts_w, now, T.CYAN)
    # Com o logo e sem nota, ano e fabricante, a linha do lado do logo fica
    # vazia: os icones sobem para ela.
    up = 11 if logo and not facts else 0
    with part(fe, ui, "icons") as s:
        if commercial:
            bx, by = SX + SW - COIN_W, HH - COIN_H - 8
            rows = icon_rows(fe, g, 12)
            icon_line(fe, s, g, tx, y + 13 - up, bx - 4, 12, rows[:2])
            icon_line(fe, s, g, tx, y + 26 - up, bx - 4, 12, rows[2:])
            coin_box(fe, s, bx, by, now)
        else:
            icon_line(fe, s, g, tx, y + 14 - up, right, 12)


def flow_thumb(fe, ui, i, x, y, tw, th):
    """A miniatura do jogo da linha i na grade."""
    g = fe.rows[i][0]
    pygame.draw.rect(ui, T.BG_DEEP, (x, y, tw, th))
    img = grid_picture(fe, g, tw - 2, th - 2, i)
    if img:
        blit_center(ui, img, x, y, tw, th)
    else:
        # Sem video e sem imagem: o chuvisco, e o nome por cima numa faixa
        # escura (no clone, o texto comeca embaixo do selo).
        blit_center(ui, static(fe, tw - 2, th - 2, i), x, y, tw, th)
        top = 10 if fe.rows[i][1] else 4
        lines = W.wrap(fe.fd.short_title(g).upper(), tw - 6)[:4]
        if lines:
            shade = pygame.Surface((tw - 2, len(lines) * 8 + 3), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 170))
            ui.blit(shade, (x + 1, y + top - 2))
        for k, line in enumerate(lines):
            tiny.text(ui, tiny.fit(line, tw - 6), T.FG if i == fe.cursor else T.COMMENT,
                      x + 3, y + top + k * 8)
    pygame.draw.rect(ui, T.LINE, (x, y, tw, th), 1)
    clone = fe.rows[i][1]
    if clone:
        clone_badge(ui, x + tw - 1, y + 1)
    if g.get("Favourite") == "1":
        # No clone a estrela vai para a esquerda: a direita e do selo.
        star(ui, x + 6 if clone else x + tw - 6, y + 6, T.YELLOW, 4)
    link_badge(fe, ui, g, x + 1, y + 1, tw - 2, th - 2)
    # O pai com clones: o selo com quantas versoes ele tem (o 1 abre a dialog).
    stack_badge(ui, fe.rows[i][2], x + tw - 1, y + th - 1)
    if fe.scraping is g:
        looking(ui, x + 2, y + th - 12, tw - 4)


def bottom_tab(ui, label, side, x0, width, y):
    """A aba deitada da proxima romlist, encostada no lado (side 1: a
    direita, -1: a esquerda) da faixa de x0 a x0 + width."""
    label = tiny.fit(label, width - 30)
    w = tiny.width(label) + 22
    x = x0 + width - w if side > 0 else x0
    W.block(ui, (x, y, w, 11), T.PINK, T.PURPLE)
    if side > 0:
        tiny.text(ui, label, T.SPACE, x + 5, y + 3)
        arrow(ui, x + w - 7, y + 5, (1, 0), T.SPACE, 4)
    else:
        arrow(ui, x + 6, y + 5, (-1, 0), T.SPACE, 4)
        tiny.text(ui, label, T.SPACE, x + 15, y + 3)


def edge_tab(ui, label, side):
    tab = pygame.Surface((tiny.width(label) + 8, 7), pygame.SRCALPHA)
    tiny.text(tab, label, T.SPACE, 4, 1)
    tab = pygame.transform.rotate(tab, -90 if side > 0 else 90)
    h = tab.get_height() + 16
    x = WW - 12 if side > 0 else 0
    y = 60
    W.block(ui, (x, y, 12, h), T.PINK, T.PURPLE)
    ui.blit(tab, (x + 3, y + 3 if side > 0 else y + 13))
    arrow(ui, x + 6, y + h - 7 if side > 0 else y + 6, (side, 0), T.SPACE, 4)


# ── Por cima ───────────────────────────────────────────────────────

def dim(back, alpha=170):
    d = pygame.Surface((WW, HH), pygame.SRCALPHA)
    d.fill(T.SPACE + (alpha,))
    back.blit(d, (0, 0))


def card(ui, rect):
    W.block(ui, rect, T.BG_DEEP, T.PURPLE)
    pygame.draw.rect(ui, T.PINK, rect, 1)


def view_icon(surf, cx, cy, c):
    """O modo de ver: quatro quadradinhos."""
    for dx in (-4, 1):
        for dy in (-4, 1):
            surf.fill(c, (cx + dx, cy + dy, 4, 4))


def exit_icon(surf, cx, cy, c):
    """Fechar o jogo: um X."""
    pygame.draw.line(surf, c, (cx - 4, cy - 4), (cx + 4, cy + 4), 3)
    pygame.draw.line(surf, c, (cx - 4, cy + 4), (cx + 4, cy - 4), 3)


def reset_icon(surf, cx, cy, c):
    """Voltar ao padrao: uma volta com a ponta da seta."""
    pygame.draw.circle(surf, c, (cx, cy), 5, 2)
    pygame.draw.polygon(surf, c, [(cx + 2, cy - 7), (cx + 6, cy - 4), (cx + 2, cy - 2)])


def save_icon(surf, cx, cy, c):
    """Salvar: um visto."""
    pygame.draw.lines(surf, c, False, [(cx - 5, cy), (cx - 1, cy + 4), (cx + 5, cy - 4)], 3)


def options_icon(surf, cx, cy, c):
    """As opcoes do Tab: tres linhas."""
    for dy in (-4, 0, 4):
        surf.fill(c, (cx - 5, cy + dy - 1, 11, 2))


def osd_icon(surf, cx, cy, c):
    """O menu na tela (OSD): uma tela com o painel embaixo."""
    pygame.draw.rect(surf, c, (cx - 6, cy - 5, 13, 11), 2)
    surf.fill(c, (cx - 4, cy + 1, 9, 3))


# As funcoes do frontend (feinput.FUNCTIONS): o nome, a cor e o desenho no
# topo do botao, no guia dos controles e no Frontend controls.
FUNCTION_NAMES = {"up": "GAMES UP", "down": "GAMES DOWN", "left": "LIST LEFT", "right": "LIST RIGHT",
                  "b1": "SELECT", "b2": "BACK", "b3": "PAGE UP", "b6": "PAGE DOWN", "b4": "FAVOURITE",
                  "b5": "FILTER", "start": "VIEW MODE", "tab": "GAME OPTIONS"}
FUNCTION_STYLE = {
    "up": (T.CYAN, lambda s, x, y, c: arrow(s, x, y, (0, -1), c, 6)),
    "down": (T.CYAN, lambda s, x, y, c: arrow(s, x, y, (0, 1), c, 6)),
    "left": (T.PINK, lambda s, x, y, c: arrow(s, x, y, (-1, 0), c, 6)),
    "right": (T.PINK, lambda s, x, y, c: arrow(s, x, y, (1, 0), c, 6)),
    "b1": (T.GREEN, menu_icon), "b2": (T.RED, back_icon),
    "b3": (T.CYAN, lambda s, x, y, c: chevrons(s, x, y, c, True)),
    "b6": (T.CYAN, lambda s, x, y, c: chevrons(s, x, y, c, False)),
    "b4": (T.YELLOW, lambda s, x, y, c: star(s, x, y + 1, c)), "b5": (T.PURPLE, funnel),
    "start": (T.ORANGE, view_icon), "tab": (T.PINK, options_icon)}
# No direcional, a funcao da propria direcao leva o nome curto (a seta ja diz
# para onde).
STICK_NAMES = {"up": "GAMES", "down": "GAMES", "left": "GAME LIST", "right": "GAME LIST"}


def shade(color, k):
    """A cor mais escura (k < 1) ou mais clara (k > 1)."""
    if k < 1:
        return tuple(int(c * k) for c in color)
    return tuple(min(255, int(c + (255 - c) * (k - 1))) for c in color)


FLAT, LIFT = 0.62, 4       # o botao visto de cima e de lado: a elipse e a altura


def ellipse(ui, color, cx, cy, rx, ry, width=0):
    pygame.draw.ellipse(ui, color, (cx - rx, cy - ry, 2 * rx, 2 * ry), width)


BOWL_CACHE = {}             # (r, cor, desenho): o topo concavo pronto (bowl_top)
BOWL_DEPTH = 0.15          # a fundura da concha, em raios do botao
BOWL_LIGHT = (-0.45, 0.55, 0.70)   # a luz: da esquerda, do fundo e de cima
BOWL_SAMPLES = 3           # amostras por pixel (3 x 3), para as bordas suaves


def bowl_top(r, color, art=None):
    """O topo concavo de um botao de arcade, numa simulacao 3D: uma concha
    (z = -D (1 - rho^2)) vista pela camera do guia (de cima, inclinada como
    FLAT), cada pixel pelo raio que sai dela ate a superficie. O desenho vai
    chapado no topo (ART = (chave, funcao(cor) -> desenho visto de cima, no
    meio da folha)) e a luz de cada ponto vem da inclinacao da superficie.
    Calculado uma vez por (r, cor, desenho)."""
    key = (r, tuple(color), art[0] if art else None)
    top = BOWL_CACHE.get(key)
    if top is not None:
        return top
    sin_e = FLAT
    cos_e = math.sqrt(1 - sin_e * sin_e)
    ry = round(r * FLAT)
    depth = BOWL_DEPTH * r
    lx, ly, lz = BOWL_LIGHT
    ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ln, ly / ln, lz / ln
    amb, dif = 0.45, 0.75
    flat = amb + dif * lz
    if art:
        tex = art[1](shade(color, 0.3))
        tw, th = tex.get_size()
    def hit(sx, sy):
        """O ponto (y, z) da concha que o raio do pixel (sx, sy) acerta."""
        y0, z0 = -sy * sin_e, -sy * cos_e
        t = -2.0 * r
        while t < 2.0 * r:
            y, z = y0 + t * cos_e, z0 - t * sin_e
            rho = (sx * sx + y * y) / (r * r)
            if rho <= 1 and z <= -depth * (1 - rho):
                break
            t += 0.25
        return y, z

    # O meio do desenho vai onde o raio do meio do topo acerta (no fundo da
    # concha ele cairia mais para tras e o desenho pareceria baixo).
    yc = hit(0.0, 0.0)[0]
    w, h = 2 * r + 1, 2 * ry + 3
    top = pygame.Surface((w, h), pygame.SRCALPHA)
    n = BOWL_SAMPLES
    for py in range(h):
        for px in range(w):
            acc = [0.0, 0.0, 0.0]
            hits = 0
            for i in range(n):
                for j in range(n):
                    sx = px - r + (i + 0.5) / n - 0.5
                    sy = py - ry + (j + 0.5) / n - 0.5
                    # So o que esta dentro da borda (a elipse do topo) e da concha.
                    if (sx / r) ** 2 + (sy / (r * sin_e)) ** 2 > 1:
                        continue
                    # O raio da camera ate a concha.
                    y, z = hit(sx, sy)
                    rho = min(1.0, (sx * sx + y * y) / (r * r))
                    # A normal da concha e a luz que ela recebe.
                    nx, ny = -2 * depth * sx / (r * r), -2 * depth * y / (r * r)
                    nn = math.sqrt(nx * nx + ny * ny + 1)
                    k = (amb + dif * max(0.0, (nx * lx + ny * ly + lz) / nn)) / flat
                    c = color
                    if art:
                        tx, ty = int(tw / 2 + sx), int(th / 2 - (y - yc))
                        if 0 <= tx < tw and 0 <= ty < th and tex.get_at((tx, ty))[3] > 127:
                            c = shade(color, 0.3)
                    c = shade(c, k) if k != 1 else c
                    acc[0] += c[0]
                    acc[1] += c[1]
                    acc[2] += c[2]
                    hits += 1
            if hits:
                top.set_at((px, py), (round(acc[0] / hits), round(acc[1] / hits), round(acc[2] / hits),
                                      round(255 * hits / (n * n))))
    BOWL_CACHE[key] = top
    return top


def dish(ui, cx, cy, r, color, art=None):
    """O topo concavo (bowl_top) no lugar do topo do botao em (cx, cy)."""
    ui.blit(bowl_top(r, color, art), (cx - r, cy - round(r * FLAT)))


def button3d(ui, cx, cy, r, color, lift=None, concave=False, art=None):
    """O botao do painel em perspectiva, visto um pouco de cima: o aro preto
    no painel, o lado do botao (um cilindro mais escuro) e o topo, com o
    brilho. (cx, cy) e o centro do topo. lift: a altura do lado (LIFT; menor,
    o botao esta apertado)."""
    lift = LIFT if lift is None else lift
    ry = round(r * FLAT)
    # O aro, no painel, um pouco maior e abaixo do topo (apertado, o topo desce
    # e o aro fica onde estava: cy + lift + 1 dos dois jeitos).
    ellipse(ui, (0x10, 0x10, 0x16), cx, cy + lift + 1, r + 4, ry + 3)
    ellipse(ui, T.LINE, cx, cy + lift + 1, r + 4, ry + 3, 1)
    # O lado: a elipse de baixo e o retangulo ate o topo.
    side = shade(color, 0.5)
    ellipse(ui, shade(color, 0.35), cx, cy + lift, r, ry)
    ui.fill(side, (cx - r, cy, 2 * r, lift))
    pygame.draw.line(ui, shade(color, 0.7), (cx - r + 2, cy + 1), (cx - r + 2, cy + lift))
    # O topo e o brilho do lado da luz (em cima, a esquerda).
    ellipse(ui, color, cx, cy, r, ry)
    if concave:
        dish(ui, cx, cy, r, color, art)
    else:
        ellipse(ui, shade(color, 1.35), cx - r // 3, cy - ry // 3, r // 2, max(1, ry // 3))
    ellipse(ui, shade(color, 0.6), cx, cy, r, ry, 1)


# O formato do painel (Frontend controls > Panel layout): seis botoes em duas
# fileiras, quatro em linha como o do Neo Geo MVS, tres ou dois em linha, ou
# dois um em cima do outro. O guia so desenha os botoes que ele tem.
PANEL_LAYOUTS = (("6", "6 BUTTONS"), ("4", "4 IN LINE (MVS)"), ("3", "3 IN LINE"), ("2", "2 IN LINE"),
                 ("2v", "2 STACKED"), ("1", "1 BUTTON"))
PANEL_COUNT = {"6": 6, "4": 4, "3": 3, "2": 2, "2v": 2, "1": 1}


def panel_layout(fe):
    layout = getattr(fe, "panel_layout", "6")
    return layout if layout in PANEL_COUNT else "6"


def panel_slots(layout, where, buttons, step, row=32):
    """Onde cada botao fica no guia: {botao: (dx, dy, subido, lado do nome,
    alinhamento)}. dx a partir do meio; dy a fileira (0 e ROW, ou 16 numa
    fileira so); os do meio de uma fileira sobem 3 pixels, como num painel.
    O nome vai em cima ("up") ou embaixo; no de 6 botoes os das pontas
    encostam do lado de fora (-1, 1), nas fileiras so alternam em cima e
    embaixo (centrados, 0). No de 6, a posicao e a do Buttons layout (where)."""
    slots = {}
    for b in buttons:
        n = int(b[1:])
        if layout == "6":
            i = where[n - 1] - 1
            col, line = i % 3, i // 3
            slots[b] = ((col - 1) * step, line * row, 3 if col == 1 else 0, "down" if line else "up", col - 1)
        elif layout == "2v":
            slots[b] = (0, (n - 1) * row, 0, "down" if n > 1 else "up", 0)
        else:
            count, i = PANEL_COUNT[layout], n - 1
            raised = 3 if 0 < i < count - 1 else 0
            slots[b] = (round((i - (count - 1) / 2) * step), 16, raised, "down" if i % 2 else "up", 0)
    return slots


def guide_map(fe):
    """O que o guia desenha, do Frontend controls: {comando do painel: funcao}.
    Um botao que o formato do painel nao tem (o 5 num MVS) e como nenhum."""
    count = PANEL_COUNT[panel_layout(fe)]
    return {b["pad"]: f for f, b in fe.input.binds.items()
            if b["pad"] and not (b["pad"][0] == "b" and int(b["pad"][1:]) > count)}


def stick_parts(pad):
    """O direcional do guia, em volta do centro (0, 0): [(direcao, funcao,
    nome, cor)] e os limites (esquerda, cima, direita, baixo) com os nomes."""
    parts = []
    for direction in ("up", "down", "left", "right"):
        f = pad.get(direction)
        if f:
            parts.append((direction, f, STICK_NAMES[f] if f == direction else FUNCTION_NAMES[f],
                          FUNCTION_STYLE[f][0]))
    widths = {d: tiny.width(label) for d, _, label, _ in parts}
    hold = pad.get("down") in ("up", "down") or pad.get("up") in ("up", "down")
    side = max([35, widths.get("up", 0) // 2, widths.get("down", 0) // 2]
               + ([tiny.width("3S: LETTER BY LETTER") // 2] if hold else []))
    left = -max(side, 19 + widths.get("left", 0))
    right = max(side, 19 + widths.get("right", 0))
    top = -44 if "up" in widths else -35
    bottom = 61 if hold else (45 if "down" in widths else 35)
    return parts, hold, (left, top, right, bottom)


def button_parts(layout, where, pad, buttons, step=30, r=12, row=32):
    """Os botoes do guia em volta do centro (0, 0) do painel: [(botao,
    funcao, x, y do topo, nome, x do nome, y do nome, lado)] e os limites
    (esquerda, cima, direita, baixo) com os nomes."""
    ry = round(r * FLAT)
    slots = panel_slots(layout, where, buttons, step, row)
    # A largura do nome do botao do meio de cada fileira (o de 6 botoes).
    middle = {dy: tiny.width(b[1:] + " " + FUNCTION_NAMES[pad[b]])
              for b, (_, dy, _, _, align) in slots.items() if layout == "6" and align == 0}
    parts, xs, ys = [], [], []
    for b in buttons:
        dx, dy, raised, side, align = slots[b]
        cy = dy - raised
        text = b[1:] + " " + FUNCTION_NAMES[pad[b]]
        w = tiny.width(text)
        # Um nome longo no meio (GAME OPTIONS) empurra os dos lados para fora.
        mid = middle.get(dy, 0) // 2 + 4
        tx = {-1: min(dx + 3, dx + step - mid) - w, 0: dx - w // 2, 1: max(dx - 3, dx - step + mid)}[align]
        ty = dy - 30 if side == "up" else cy + LIFT + ry + 18
        parts.append((b, pad[b], dx, cy, text, tx, ty, side))
        xs += [dx - r - 4, dx + r + 4, tx, tx + w]
        ys += [cy - ry - 4, cy + LIFT + ry + 4, ty, ty + 5]
    return parts, ((min(xs), min(ys), max(xs), max(ys)) if parts else (0, 0, 0, 0))


JOY_PAIRS = (("l1", "r1"), ("l2", "r2"), ("select", "start"))
JOY_FOOTER_SKIP = ("b3", "b6", "b4", "b5")   # PAGE UP/DOWN, FAVOURITE e FILTER fora do rodape


def joy_map(fe):
    """{posicao do joypad: funcao} do Frontend controls (a coluna JOYPAD): o
    aceitar e o voltar viram o botao que o Button mapping escolheu para eles."""
    import feinput
    try:
        ui_roles = feinput.interface_roles()
    except Exception:
        ui_roles = {"accept": "south", "cancel": "east"}
    out = {}
    for f in feinput.FUNCTIONS:
        role = fe.input.binds.get(f, {}).get("joy")
        out.setdefault(ui_roles.get(role, role), f) if role else None
    return out


def joypad_parts(fe, joy, limit=1000):
    """Os botoes do videogame do Joypad layout para o guia, em volta do
    centro (0, 0): (o desenho, o meio dele, [(nome, cor, x, y do nome, ponta
    da linha no botao, ponta da linha no nome)], [([(papel, funcao, cor)],
    y)], limites). Cada botao com funcao leva o nome dela numa coluna fora do
    conjunto (a esquerda ou a direita, como ele esta), com uma linha ate ele;
    o do meio em cima ou embaixo. Mais largo que LIMIT, o de cima de uma
    coluna sobe para cima do conjunto (e o de baixo desce), ate caber. Os
    ombros, Start, Select e o que o videogame nao tem vao embaixo, o nome do
    papel e a funcao na cor dela."""
    import feinput
    import fepads
    size = 180
    c = size // 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    pos = fepads.draw(surf, getattr(fe, "joypad_layout", "playstation"), c, c)
    box = surf.get_bounding_rect()
    top, bottom = box.top - c, box.bottom - c
    sides = {-1: [], 1: []}
    # Em cima e embaixo: [x do meio, nivel, nome, cor, largura, x, y, raio].
    above, below = [], []
    for role, (x, y, r) in pos.items():
        f = joy.get(role)
        if not f:
            continue
        text, color = FUNCTION_NAMES[f], FUNCTION_STYLE[f][0]
        item = [text, color, tiny.width(text), x - c, y - c, r]
        if abs(x - c) < r // 2:
            (above if y < c else below).append(item)
        else:
            sides[-1 if x < c else 1].append(item)

    def fits(group, item):
        """O primeiro nivel de GROUP em que ITEM cabe sem encostar em outro."""
        for level in range(3):
            if all(abs(o[3] - item[3]) * 2 >= o[2] + item[2] + 6 for o in group if o[6] == level):
                return level
        return None

    for group in (above, below):
        for item in list(group):
            item.append(fits([o for o in group if len(o) > 6], item) or 0)

    def width():
        cols = [max([o[2] for o in sides[s]] or [0]) for s in (-1, 1)]
        xs = [box.left - c - (cols[0] + 5 if cols[0] else 0), box.right - c + (cols[1] + 5 if cols[1] else 0)]
        xs += [o[3] - o[2] // 2 for o in above + below] + [o[3] + o[2] - o[2] // 2 for o in above + below]
        return max(xs) - min(xs)

    while width() > limit:
        # A coluna mais larga cede o nome de cima (ou o de baixo).
        side = max((-1, 1), key=lambda s: max([o[2] for o in sides[s]] or [0]))
        if not sides[side]:
            break
        moved = False
        for pick, group in ((min, above), (max, below)):
            item = pick(sides[side], key=lambda o: o[4])
            level = fits(group, item)
            if level is not None:
                sides[side].remove(item)
                group.append(item + [level])
                moved = True
                break
        if not moved:
            break
    labels = []
    for item in above:
        text, color, w, bx, by, r, level = item
        ty = top - 8 - 7 * level
        labels.append((text, color, bx - w // 2, ty, (bx, by - round(r * FLAT) - 2), (bx, ty + 6)))
    for item in below:
        text, color, w, bx, by, r, level = item
        ty = bottom + 3 + 7 * level
        labels.append((text, color, bx - w // 2, ty, (bx, by + round(r * FLAT) + LIFT + 2), (bx, ty - 1)))
    for side, column in sides.items():
        # A coluna em ordem de altura, cada nome 7 pixels abaixo do anterior.
        column.sort(key=lambda o: o[4])
        last = None
        for text, color, w, bx, by, r in column:
            ty = by - 2 if last is None else max(by - 2, last + 7)
            last = ty
            edge = (box.left - c - 5) if side < 0 else (box.right - c + 5)
            labels.append((text, color, edge - w if side < 0 else edge, ty, (bx + side * (r + 1), by),
                           (edge - side, ty + 2)))
    # Os outros papeis com funcao (as setas sao do direcional): dois por
    # linha, ou um se assim passar da largura.
    drawn = set(pos)
    order = [r for pair in JOY_PAIRS for r in pair] + ["south", "east", "west", "north"]
    # Paginar, o favorito e o filtro nao vao em texto: so os do desenho.
    rest = sorted((r for r in joy if r not in drawn and r not in ("up", "down", "left", "right")
                   and joy[r] not in JOY_FOOTER_SKIP),
                  key=lambda r: order.index(r) if r in order else len(order))
    words = [(feinput.joy_name(r), FUNCTION_NAMES[joy[r]], FUNCTION_STYLE[joy[r]][0]) for r in rest]
    per = 2 if words and max(joy_words_width(words[i:i + 2]) for i in range(0, len(words), 2)) <= limit else 1
    xs = [box.left - c, box.right - c] + [t[2] for t in labels] + [t[2] + tiny.width(t[0]) for t in labels]
    ys = [top, bottom] + [t[3] for t in labels] + [t[3] + 5 for t in labels]
    y = max(ys) + 6
    lines = []
    for i in range(0, len(words), per):
        w = joy_words_width(words[i:i + per])
        xs += [-w // 2, w - w // 2]
        lines.append((words[i:i + per], y))
        y += 7
    return surf, c, labels, lines, (min(xs), min(ys), max(xs), y - 1 if lines else max(ys))


def joy_words_width(words):
    """A largura de uma linha de papeis do guia: "L1 PAGE UP   R1 PAGE DOWN"."""
    return sum(tiny.width(r) + 4 + tiny.width(f) for r, f, _ in words) + 12 * (len(words) - 1)


def joy_words(ui, words, cx, y):
    """Desenha uma linha de papeis no meio de cx: o papel em cinza, a funcao na cor dela."""
    x = cx - joy_words_width(words) // 2
    for r, f, color in words:
        tiny.text(ui, r, T.COMMENT, x, y)
        x += tiny.width(r) + 4
        tiny.text(ui, f, T.FG, x, y)
        x += tiny.width(f) + 12


def dpad(ui, cx, cy):
    """O direcional de um joypad (a cruz), no lugar da bola do painel: um
    triangulo escuro em cada braco, o meio afundado."""
    for grow, color in ((2, (0x10, 0x10, 0x16)), (0, (0x3C, 0x3E, 0x48))):
        pygame.draw.rect(ui, color, (cx - 7 - grow, cy - 20 - grow, 14 + 2 * grow, 40 + 2 * grow),
                         border_radius=3)
        pygame.draw.rect(ui, color, (cx - 20 - grow, cy - 7 - grow, 40 + 2 * grow, 14 + 2 * grow),
                         border_radius=3)
    for d in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        arrow(ui, cx + d[0] * 14, cy + d[1] * 14, d, (0x22, 0x23, 0x2A), 4)
    pygame.draw.circle(ui, (0x30, 0x32, 0x3A), (cx, cy), 5)


KEYCAP_H = 16              # a altura da tecla de teclado antigo (keycap)


def keycap(ui, x, y, label):
    """Uma tecla de teclado antigo, cinza: a base escura, a borda chanfrada e
    o topo mais claro, o nome em cima. (x, y) e o canto de cima a esquerda;
    volta a largura."""
    w = max(28, tiny.width(label) + 14)
    h = KEYCAP_H
    pygame.draw.rect(ui, (0x10, 0x10, 0x16), (x - 1, y - 1, w + 2, h + 3), border_radius=2)
    pygame.draw.rect(ui, (0x6E, 0x70, 0x78), (x, y, w, h + 1), border_radius=2)
    pygame.draw.rect(ui, (0x8C, 0x8E, 0x96), (x + 1, y, w - 2, h - 2), border_radius=2)
    pygame.draw.rect(ui, (0xA8, 0xAA, 0xB2), (x + 3, y + 1, w - 6, h - 6), border_radius=1)
    tiny.text(ui, label, (0x30, 0x30, 0x36), x + 6, y + 3)
    return w


def guide_hints(fe):
    """As dicas do pe do guia: o atalho do menu na tela no jogo (o osd_combo:
    as direcoes em seta, os botoes em branco com o nome do lado) e a tecla do
    Tab (o menu do frontend e do Matchmaker), cada uma (pecas, nome, cor,
    linha de baixo, largura dos desenhos, largura dos nomes). Sem atalho ou
    sem tecla, a dica nao aparece; no modo comercial, nenhuma (o jogador nao
    mexe nos menus)."""
    import feinput
    out = []
    if getattr(fe, "commercial", False):
        return out
    joypad = getattr(fe, "guide_kind", "arcade") == "joypad"
    combo = sorted(getattr(fe, "osd_combo", None) or [],
                   key=lambda c: c.rpartition(":")[2] not in ("up", "down", "left", "right"))
    if combo:
        parts = []
        for i, (item, name) in enumerate(zip(combo, feinput.combo_names(combo))):
            if i:
                parts.append(("plus", None, 13))
            control = item.rpartition(":")[2]
            if control in ("up", "down", "left", "right"):
                parts.append(("arrow", control, 17))
            elif joypad:
                # No joypad o botao e a pilula do Start/Select, o nome em cima.
                parts.append(("pill", name, max(GUIDE_PILL_W, tiny.width(name)) + 2))
            else:
                # O nome escrito no topo do botao branco (o aro passa 4 de cada lado).
                parts.append(("button", name, 2 * max(GUIDE_BUTTON_R, (tiny.width(name) + 7) // 2) + 8))
        out.append((parts, "OSD MENU", T.CYAN, "IN GAME"))
    key = feinput.key_name(fe.pg, fe.input.binds.get("tab", {}).get("key"))
    if key:
        out.append(([("key", key, max(28, tiny.width(key) + 14))], "MENU", T.PINK, "FRONTEND / MATCHMAKER"))
    return [(parts, name, color, sub, sum(p[2] for p in parts) + GUIDE_PART_GAP * (len(parts) - 1),
             max(tiny.width(name), tiny.width(sub))) for parts, name, color, sub in out]


GUIDE_LABEL_GAP = 6        # entre os desenhos de uma dica e o nome dela
GUIDE_PART_GAP = 4         # entre a seta, o + e o botao de uma dica
GUIDE_BUTTON_R = 10        # o raio do botao branco do atalho no pe do guia
GUIDE_HINT_ROW = 26        # a altura da linha das dicas lado a lado
GUIDE_HINT_STACK = 22      # a altura de cada dica uma em cima da outra (em pe)
GUIDE_COMPACT_GAP = 12     # entre as dicas compactas, com a linha no meio
GUIDE_HINT_COMPACT = 30    # a altura da linha das dicas compactas (em pe)


def guide_state(fe, where=None):
    """O guia dos controles como dado, para o tema em HTML (o draw_guide de
    /sdk/pixel): (dict, o desenho do joypad ou None). FE e um frontend (o
    de agora: guide_kind, panel_layout, joypad_layout, input, osd_combo) e
    WHERE a posicao de cada botao no painel de 6 (Buttons layout)."""
    import feinput
    import fepads
    if where is None:
        try:
            where = fe.fd.web.button_layout(6)
        except Exception:
            where = list(range(1, 7))
    try:
        roles = feinput.interface_roles()
    except Exception:
        roles = {"accept": "south", "cancel": "east"}
    kind = getattr(fe, "guide_kind", "arcade")
    panel = panel_layout(fe)
    pads = [k for k, _, _ in fepads.PADS]
    joypad = getattr(fe, "joypad_layout", None)
    joypad = joypad if joypad in pads else pads[0]
    binds = {f: {"pad": b.get("pad"), "joy": b.get("joy")} for f, b in fe.input.binds.items()}
    out = {"kind": kind, "panel": panel, "count": PANEL_COUNT[panel], "binds": binds,
           "where": list(where), "roles": roles, "joypad": joypad,
           "joy_names": {r: feinput.joy_name(r) for r in
                         {"l1", "r1", "l2", "r2", "select", "start", "south", "east", "west", "north"}
                         | {b["joy"] for b in binds.values() if b.get("joy")}}}
    out["hints"] = [[[list(p) for p in parts], name, list(color), sub, iw, lw]
                    for parts, name, color, sub, iw, lw in guide_hints(fe)]
    surf = None
    if kind == "joypad":
        surf = pygame.Surface((180, 180), pygame.SRCALPHA)
        pos = fepads.draw(surf, joypad, 90, 90)
        out["pad"] = {"url": "/sys/pad?name=" + joypad, "pos": {k: list(v) for k, v in pos.items()}}
    return out, surf


def guide_hint_subs(hint, compact):
    """As linhas de baixo do nome de uma dica: compacta, a que tem uma barra
    quebra depois dela (FRONTEND / e MATCHMAKER)."""
    sub = hint[3]
    if compact and " / " in sub:
        a, b = sub.split(" / ", 1)
        return [a + " /", b]
    return [sub]


def guide_hint_width(hint, compact=False):
    """A largura de uma dica do pe do guia: os desenhos e os nomes do lado.
    Compacta (em pe), o nome do botao vai embaixo dele e a linha de baixo
    quebra na barra."""
    parts, name = hint[0], hint[1]
    if compact:
        iw = sum(w for k, _, w in parts) + GUIDE_PART_GAP * (len(parts) - 1)
        return iw + GUIDE_LABEL_GAP + max(tiny.width(t) for t in [name] + guide_hint_subs(hint, True))
    return hint[4] + GUIDE_LABEL_GAP + hint[5]


# A seta do pe do guia em pixel art de 16 bits, para baixo: o contorno (o),
# o brilho (h), o corpo (b) e a sombra (s); as outras direcoes giram ela.
PIXEL_ARROW = ("....ooooooo....",
               "....ohbbbso....",
               "....ohbbbso....",
               "....ohbbbso....",
               "....ohbbbso....",
               "....ohbbbso....",
               "....ohbbbso....",
               "....ohbbbso....",
               "....ohbbbso....",
               "....ohbbbso....",
               "....ohbbbso....",
               "ooooohbbbsooooo",
               "ohhhhbbbbbsssso",
               ".ohhhbbbbbssso.",
               "..ohhbbbbbsso..",
               "...ohbbbbbso...",
               "....ohbbbso....",
               ".....ohbso.....",
               "......obo......",
               ".......o.......")


def pixel_arrow(ui, cx, cy, direction, color=None):
    """A seta de PIXEL_ARROW no meio de (cx, cy), com a sombra de um pixel
    embaixo a direita."""
    color = color or T.CYAN
    tones = {"o": (0x10, 0x10, 0x16), "h": shade(color, 1.55), "b": color, "s": shade(color, 0.62)}
    rows = PIXEL_ARROW
    for _ in range({"down": 0, "left": 1, "up": 2, "right": 3}[direction]):
        rows = ["".join(r[i] for r in rows)[::-1] for i in range(len(rows[0]))]
    x0, y0 = cx - len(rows[0]) // 2, cy - len(rows) // 2
    for pass_, dx in (("shadow", 1), ("art", 0)):
        for y, row in enumerate(rows):
            for x, p in enumerate(row):
                if p != ".":
                    ui.fill((0, 0, 0) if pass_ == "shadow" else tones[p], (x0 + x + dx, y0 + y + dx, 1, 1))


GUIDE_PILL_W = 26          # a pilula do Start/Select de um joypad no pe do guia
GUIDE_PILL_TEXT = "inside"


def pill(ui, cx, top, label):
    """O Start/Select de um joypad: uma pilula cinza deitada, vista um pouco
    de cima (o lado mais escuro embaixo), no meio de cx, com o nome em cima
    dela. TOP e o topo do conjunto (o do nome)."""
    w, h = GUIDE_PILL_W, 9
    x, y = cx - w // 2, top + 9
    if GUIDE_PILL_TEXT == "inside":
        w = max(w, tiny.width(label) + 10)
        h = 11
        x, y = cx - w // 2, top
    pygame.draw.rect(ui, (0x10, 0x10, 0x16), (x - 2, y - 2, w + 4, h + 6), border_radius=(h + 6) // 2)
    pygame.draw.rect(ui, (0x2A, 0x2B, 0x32), (x, y + 2, w, h), border_radius=h // 2)
    pygame.draw.rect(ui, (0x5C, 0x5E, 0x68), (x, y, w, h), border_radius=h // 2)
    pygame.draw.rect(ui, (0x7C, 0x7E, 0x8A), (x + 3, y + 1, w - 6, 2), border_radius=1)
    if GUIDE_PILL_TEXT == "inside":
        tiny.centered(ui, label, T.FG, cx, y + 4)
    else:
        tiny.centered(ui, label, T.FG, cx, y - 9)


def draw_guide_hint(ui, hint, cx, cy, compact=False):
    """Uma dica do pe do guia (de guide_hints) no meio de cx: os desenhos no
    meio de cy e os nomes do lado deles (compacta: guide_hint_width)."""
    parts, name, color = hint[:3]
    x = cx - guide_hint_width(hint, compact) // 2
    # Tudo comeca na mesma altura: o topo da tecla, da seta, do botao e do nome.
    top = cy - KEYCAP_H // 2 - 1
    for kind, value, w in parts:
        if kind == "plus":
            # O atalho e de segurar: HOLD embaixo do +, o + no meio das pecas
            # do lado (a pilula do joypad e mais baixa que o botao e a seta).
            py = top + 6 if any(k == "pill" for k, _, _ in parts) else cy - 2
            tiny.centered(ui, "HOLD", T.COMMENT, x + w // 2, py + w // 2 + 2)
            ui.fill(T.COMMENT, (x + 2, py - 1, w - 4, 3))
            ui.fill(T.COMMENT, (x + w // 2 - 1, py - w // 2 + 2, 3, w - 4))
        elif kind == "arrow":
            pixel_arrow(ui, x + w // 2, top + len(PIXEL_ARROW) // 2, value)
        elif kind == "button":
            r = w // 2 - 4
            # O aro passa 4 pixels do botao de cada lado; o nome no topo, escuro.
            by = top + round(r * FLAT)
            white = (0xF2, 0xF2, 0xF2)

            def label_for(c, value=value):
                # O nome chapado no meio do topo, esticado no comprido (1 / FLAT)
                # para a camera deitada o mostrar na altura da fonte.
                surf = pygame.Surface((tiny.width(value) + 2, 9), pygame.SRCALPHA)
                tiny.text(surf, value, c, 1, 2)
                return pygame.transform.scale(surf, (surf.get_width(), round(9 / FLAT)))
            button3d(ui, x + 4 + r, by, r, white, concave=True, art=("text:" + value, label_for))
        elif kind == "pill":
            pill(ui, x + w // 2, top, value)
        else:
            keycap(ui, x, top, value)
        x += w + GUIDE_PART_GAP
    x += GUIDE_LABEL_GAP - GUIDE_PART_GAP
    tiny.text(ui, name, color, x, top)
    for i, sub in enumerate(guide_hint_subs(hint, compact)):
        tiny.text(ui, sub, T.COMMENT, x, top + 7 * (i + 1))


def draw_guide(fe, ui):
    """O guia dos controles, do jeito que o Frontend controls os deixou: o
    direcional com a funcao de cada direcao e os botoes no formato do painel,
    cada um na cor da funcao dele. Um comando sem funcao nao aparece (o
    direcional sem nenhuma, nem ele). Os dois ficam no meio da janela. Com o
    guia em joypad, a cruz e os botoes do videogame do Joypad layout, com as
    funcoes da coluna JOYPAD."""
    # Em AUTO o guia e o do controle do player 1: de novo se o mapa mudou.
    sync = getattr(fe, "sync_guide", None)
    if sync:
        sync()
    # Deitado, o direcional a esquerda e os botoes a direita; em pe, o
    # direcional em cima e os botoes embaixo.
    vertical = T.VERTICAL is not None
    pw, ph = SW, (276 if vertical else 162)
    # O pe: o atalho do menu na tela e a tecla do Tab, os nomes do lado dos
    # desenhos, com uma linha entre eles.
    hints = guide_hints(fe)
    # Sem 10 pixels de folga em volta de cada uma: compactas, numa linha so;
    # nem assim, uma em cima da outra.
    compact = (pw - 20 - sum(guide_hint_width(h) for h in hints)) // (len(hints) + 1) < 10
    stack = compact and sum(guide_hint_width(h, True) for h in hints) + GUIDE_COMPACT_GAP * (len(hints) - 1) > pw - 20
    compact = compact and not stack
    # Compacta, o nome do botao embaixo dele pede uma linha mais alta.
    tall = False
    step = GUIDE_HINT_STACK if stack else (
        (GUIDE_HINT_COMPACT if tall else GUIDE_HINT_STACK) if compact else GUIDE_HINT_ROW)
    foot = 14 + step * (len(hints) if stack else 1) if hints else 0   # 4 de folga antes do PRESS
    ph = min(ph + foot, HH - 2 * T.SAFE_Y)
    px, py = SX, min((HH - ph) // 2 + 6, HH - T.SAFE_Y - ph)
    card(ui, (px, py, pw, ph))
    fe.guide_box = (px, py, pw, ph)     # (a montagem do guia ao abrir: guide_build)
    if hints:
        line = py + ph - 22 - foot + 6
        # A linha de cima das dicas vai depois, no meio do espaco entre elas
        # e o que vem acima (draw_guide, mais embaixo).
        hint_top = line + (6 if compact or stack else 8)   # o topo das dicas (cy - 9)

    def draw_hints(dy):
        """As dicas do pe, DY pixels abaixo de onde o pe as poe."""
        for i, hint in enumerate(hints):
            if stack:
                # Um embaixo do outro, os dois comecando na mesma coluna.
                widest = max(guide_hint_width(h) for h in hints)
                cx = px + pw // 2 - widest // 2 + guide_hint_width(hint) // 2
                cy = (line + dy) + 4 + i * step + step // 2
            elif compact:
                # As duas juntas no meio do cartao, uma linha entre elas.
                ws, gap_ = [guide_hint_width(h, True) for h in hints], GUIDE_COMPACT_GAP
                left = px + pw // 2 - (sum(ws) + gap_ * (len(ws) - 1)) // 2 + sum(ws[:i]) + gap_ * i
                cx, cy = left + ws[i] // 2, (line + dy) + 15
                if i:
                    pygame.draw.line(ui, T.LINE, (left - gap_ // 2, cy - 10), (left - gap_ // 2, (line + dy) + 2 + step))
            else:
                # O espaco que sobra em partes iguais (antes, entre e depois),
                # com a linha no meio do espaco entre elas.
                ws = [guide_hint_width(h) for h in hints]
                gap_ = (pw - 20 - sum(ws)) // (len(ws) + 1)
                left = px + 10 + gap_ * (i + 1) + sum(ws[:i])
                cx, cy = left + ws[i] // 2, (line + dy) + 17
                if i:
                    sx = left - (gap_ + 1) // 2
                    pygame.draw.line(ui, T.LINE, (sx, cy - 10), (sx, cy + 12))
            draw_guide_hint(ui, hint, cx, cy, compact)

    if hints and not vertical:
        draw_hints(0)

    title = "CONTROLS"
    ui.blit(W.big(title, 1, W.LABEL), (px + 10, py + 9))
    for i, c in enumerate(W.RAINBOW):
        pygame.draw.rect(ui, c, (px + 18 + W.width(title), py + 10 + i, pw - 28 - W.width(title), 1))
    joypad = getattr(fe, "guide_kind", "arcade") == "joypad"
    if joypad:
        joy = joy_map(fe)
        pad = {d: f for d, f in joy.items() if d in ("up", "down", "left", "right")}
        # A largura que sobra ao lado do direcional (os nomes sobem se precisar).
        sl, sr = stick_parts(pad)[2][::2] if pad else (0, 0)
        limit = pw - 16 - ((sr - sl + 24) if pad and not vertical else 0)
        jsurf, jc, jlabels, jlines, (bl, bt, br, bb) = joypad_parts(fe, joy, limit)
        bparts = [] if not (jlabels or jlines) else [None]
        # Em pe, o rodape (SELECT GAME OPTIONS, START VIEW MODE) vai para o
        # canto de baixo a direita, um por linha, e o desenho ganha a altura.
        jleft = [w for words, _ in jlines for w in words] if vertical else []
        if jleft and len(jleft) <= 3:
            bb, jlines = jlines[0][1] - 6, []
        else:
            jleft = []
    else:
        pad = guide_map(fe)
        # Os botoes que o painel tem (o formato dele) e que fazem alguma coisa.
        layout = panel_layout(fe)
        buttons = ["b%d" % n for n in range(1, PANEL_COUNT[layout] + 1) if pad.get("b%d" % n)]
        try:
            where = fe.fd.web.button_layout(6)
        except Exception:  # sem o painel web (os testes): a ordem do painel
            where = list(range(1, 7))
        # Em pe as duas fileiras ficam mais juntas (a altura e pouca).
        bparts, (bl, bt, br, bb) = button_parts(layout, where, pad, buttons, row=26 if vertical else 32)
    sparts, hold, (sl, st, sr, sb) = stick_parts(pad)
    # Em pe, o "HOLD: FASTER" vai para a direita do GAMES de baixo (no canto
    # do cartao), e o direcional ganha a altura dele.
    hold_side = vertical and hold
    if hold_side:
        sb = 45 if any(p[0] == "down" for p in sparts) else 35
    split = bool(sparts and bparts)
    # A area entre o titulo e o "PRESS ANY BUTTON", e o espaco entre os dois.
    top, bottom, gap = py + 28, py + ph - 22 - foot, 24
    if vertical:
        # Um em cima do outro, os dois no meio da largura e o par no meio da altura.
        hs, hb = (sb - st if sparts else 0), (bb - bt if bparts else 0)
        # A altura que sobra em partes iguais: a mesma margem em cima, em
        # volta de cada linha e entre as dicas do pe e o PRESS ANY BUTTON;
        # sem o pe, uma embaixo. Com o pe, o titulo chega 4 pixels mais perto.
        hh = (len(hints) * GUIDE_HINT_STACK if stack else (26 if tall and compact else 22)) if hints else 0
        if hints:
            top, bottom = top - 4, py + ph - 16
        unit = max(2, (bottom - top - hs - hb - hh) // ((2 if split else 0) + (4 if hints else 2)))
        gap = 2 * unit
        y = top + unit
        if hints:
            fy = y + hs + hb + (gap if split else 0) + unit
            pygame.draw.line(ui, T.LINE, (px + 10, fy), (px + pw - 11, fy))
            draw_hints(fy + unit - hint_top)
        jx, jy = WW // 2 - (sl + sr) // 2, y - st
        mx, by0 = WW // 2 - (bl + br) // 2, y + hs + (gap if split else 0) - bt
        if split:
            pygame.draw.line(ui, T.LINE, (px + 10, y + hs + gap // 2), (px + pw - 11, y + hs + gap // 2))
    else:
        # Lado a lado, o par no meio da largura; cada um no meio da altura.
        ws, wb = (sr - sl if sparts else 0), (br - bl if bparts else 0)
        x = WW // 2 - (ws + wb + (gap if split else 0)) // 2
        jx, mx = x - sl, x + ws + (gap if split else 0) - bl
        jy, by0 = (top + bottom) // 2 - (st + sb) // 2, (top + bottom) // 2 - (bt + bb) // 2
        if split:
            pygame.draw.line(ui, T.LINE, (x + ws + gap // 2, top), (x + ws + gap // 2, bottom - 4))
        if joypad and jlines:
            # O Select e o Start embaixo, a ultima linha na base do "3 S: LETTER
            # BY LETTER" do direcional; os botoes no meio do que sobra em cima.
            last = jy + 56 if sparts and hold else bottom - 6
            first = last - 7 * (len(jlines) - 1)
            btm = jlines[0][1] - 6
            by0 = max(top - bt, (top + first - 4) // 2 - (bt + btm) // 2)
            jlines = [(words, first + 7 * i - by0) for i, (words, _) in enumerate(jlines)]
        if hints:
            # A linha das dicas no meio entre o fim do direcional e dos botoes
            # e o topo das dicas: a mesma margem em cima e embaixo dela.
            ends = [jy + sb] if sparts else []
            if bparts:
                ends.append(by0 + (jlines[-1][1] + 5 if joypad and jlines else bb))
            fy = (max(ends, default=top) + hint_top) // 2
            pygame.draw.line(ui, T.LINE, (px + 10, fy), (px + pw - 11, fy))
    if sparts and joypad:
        dpad(ui, jx, jy)
    elif sparts:
        pygame.draw.circle(ui, T.SPACE, (jx, jy), 21)
        pygame.draw.circle(ui, T.LINE, (jx, jy), 21, 2)
        pygame.draw.circle(ui, T.RED, (jx, jy), 9)
        pygame.draw.circle(ui, (0xff, 0xa0, 0xa0), (jx - 3, jy - 3), 3)
    if sparts:
        for direction, f, label, color in sparts:
            d = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[direction]
            arrow(ui, jx + d[0] * 30, jy + d[1] * 30, d, color, 5)
            if direction == "up":
                tiny.centered(ui, label, color, jx, jy - 44)
            elif direction == "down":
                tiny.centered(ui, label, color, jx, jy + 40)
            elif direction == "left":
                tiny.text(ui, label, color, jx - 19 - tiny.width(label), jy + 9)
            else:
                tiny.text(ui, label, color, jx + 19, jy + 9)
        # Segurar acelera o que anda pelos jogos (onde quer que esteja).
        if hold_side:
            tiny.text(ui, "HOLD: FASTER", T.COMMENT, px + pw - 10, jy + 26, right=True)
            tiny.text(ui, "3S: LETTER BY LETTER", T.COMMENT, px + pw - 10, jy + 33, right=True)
        elif hold:
            tiny.centered(ui, "HOLD: FASTER", T.COMMENT, jx, jy + 49)
            tiny.centered(ui, "3S: LETTER BY LETTER", T.COMMENT, jx, jy + 56)
    # Os botoes, o nome de cada um fora, em cima ou embaixo, com uma linha e a
    # seta ate ele.
    if joypad and bparts:
        ui.blit(jsurf, (mx - jc, by0 - jc))
        for text, color, tx, ty, end, start in jlabels:
            pygame.draw.line(ui, T.COMMENT, (mx + start[0], by0 + start[1]), (mx + end[0], by0 + end[1]))
            tiny.text(ui, text, T.FG, mx + tx, by0 + ty)
        for words, ly in jlines:
            joy_words(ui, words, mx, by0 + ly)
        for i, (role, f, _) in enumerate(jleft):
            ly = by0 + bb - 5 - 7 * (len(jleft) - 1 - i)
            x = px + pw - 10 - tiny.width(role) - 4 - tiny.width(f)
            tiny.text(ui, f, T.FG, x + 4 + tiny.text(ui, role, T.COMMENT, x, ly), ly)
        bparts = []
    r = 12
    ry = round(r * FLAT)
    for b, f, dx, dy, text, tx, ty, side in bparts:
        color, draw_icon = FUNCTION_STYLE[f]
        cx, cy = mx + dx, by0 + dy

        # O desenho chapado no topo concavo (visto de cima; a camera o deita).
        def icon_for(c, draw_icon=draw_icon):
            icon = pygame.Surface((24, 24), pygame.SRCALPHA)
            draw_icon(icon, 12, 12, c)
            return icon
        button3d(ui, cx, cy, r, color, concave=True, art=("icon:" + f, icon_for))
        tiny.text(ui, text, T.FG, mx + tx, by0 + ty)
        if side == "up":
            y0, y1, d = by0 + ty + 7, cy - ry - 4, (0, 1)
        else:
            y0, y1, d = by0 + ty - 2, cy + LIFT + ry + 5, (0, -1)
        pygame.draw.line(ui, T.COMMENT, (cx, y0), (cx, y1 - d[1] * 2))
        arrow(ui, cx, y1, d, T.COMMENT, 3)
    msg = "PRESS ANY BUTTON TO START"
    ui.blit(W.big(msg, 1, W.LABEL), (px + (pw - W.width(msg)) // 2, py + ph - 16))


HINT_H = 22                 # a altura do botao de uma dica (button_hint)


def button_hint(ui, x, y, items):
    """As dicas de uma janela com os botoes do guia: para cada (funcao, nome),
    um botao com a borda na cor da funcao e, dentro dele, o botao pequeno do
    painel (com o desenho da funcao no topo) e o nome. (x, y) e o canto de
    cima a esquerda da linha; cada botao tem HINT_H de altura."""
    r = 7
    for f, label in items:
        color, draw_icon = FUNCTION_STYLE[f]
        w = 2 * r + 16 + W.width(label) + 8
        W.block(ui, (x, y, w, HINT_H), T.BG_DEEP, None)
        ui.fill(shade(color, 0.25), (x + 1, y + 1, w - 2, HINT_H - 2))
        pygame.draw.rect(ui, color, (x, y, w, HINT_H), 1)
        cx, cy = x + r + 7, y + 8
        button3d(ui, cx, cy, r, color)
        icon = pygame.Surface((24, 24), pygame.SRCALPHA)
        draw_icon(icon, 12, 12, shade(color, 0.3))
        icon = pygame.transform.smoothscale(icon, (14, round(14 * FLAT)))
        ui.blit(icon, (cx - 7, cy - icon.get_height() // 2))
        W.text(ui, label, T.FG, cx + r + 7, y + 7)
        x += w + 6


LINK_KINDS = ("link", "join", "new", "closed")


# ── O menu do jogo: o movimento ─────────────────────────────────────
# Tudo e conta do relogio (fe.abs_now, o time.monotonic do laco) e do que o
# frontend marcou em fe.ov: "t0" (a hora em que abriu), "act" = (azulejo, hora
# [, favoritou]) do azulejo apertado (a animacao toca e so depois vem o efeito:
# jogar, fechar, abrir o "+") e "burst" = (hora, favoritou), o 4 (so a estrela).
# Nos prints (fe.shot) fica tudo parado.
POP_IN = 0.24              # o menu abre ao escolher o jogo
POP_OUT = 0.12             # e fecha (Esc, e o fim do favoritar)
# Do aperto ao efeito. Os azulejos do link e do party (LINK_KINDS) piscam em
# verde como o PLAY e o efeito (a sala, o JOIN) vem depois; o STARTED/FULL nao
# tem efeito: treme, avisa e o menu fica.
POP_ACT = {"play": 0.30, "more": 0.26, "fav": 0.55, "link": 0.30, "new": 0.30, "join": 0.30, "closed": 0.30, "online": 0.30}
PRESS_FLASH = ("play", "link", "new", "join", "online")      # os azulejos que acendem em verde cheio ao apertar
STAGGER = 0.035            # um azulejo depois do outro, ao abrir
TILE_PAD = 12              # a folga em volta do azulejo (o que cresce nao e cortado)


def clamp01(x):
    return max(0.0, min(1.0, x))


def out_cubic(p):
    """Rapido no comeco e freando no fim."""
    return 1 - (1 - clamp01(p)) ** 3


def out_back(p, s=1.70158):
    """Passa um pouco do destino e volta (0 em p=0, 1 em p=1)."""
    p = clamp01(p) - 1
    return 1 + p * p * ((s + 1) * p + s)


def smooth01(p):
    p = clamp01(p)
    return p * p * (3 - 2 * p)


def pop_time(kind):
    return POP_ACT.get(kind, POP_OUT)


TV_HOLD, TV_LINE = 0.07, 0.21     # o PLAY apertado: a TV so comeca a desligar em 0,07 s; a linha encolhe a partir de 0,21 s


def play_flash(age):
    """O PLAY apertado acende em verde cheio (0,035 s), apaga um instante
    (0,035 s) e acende de novo, e assim fica enquanto a tela desliga: True nas
    fases acesas."""
    return age < 0.035 or age >= TV_HOLD


def popup_tvoff(fe, back, now):
    """O PLAY apertado desliga a tela como uma TV de tubo, em passos nitidos
    (a imagem e redimensionada sem suavizar): depois de TV_HOLD a imagem se
    achata numa linha clara (ate TV_LINE), a linha encolhe num ponto e tudo
    fica preto em POP_ACT["play"], quando o jogo abre (o corte para o
    emulador, que comeca preto, nao se nota). Troca o quadro em back, e e a
    ultima coisa desenhada."""
    act = (fe.ov or {}).get("act")
    if getattr(fe, "shot", None) or not act or act[0] != "play":
        return
    tv_off(back, now - act[1])


def tv_off(back, age):
    """A TV de tubo desligando em back, age segundos depois de comecar: parada
    ate TV_HOLD, achatando numa linha clara ate TV_LINE, a linha encolhendo
    num ponto e, de POP_ACT["play"] em diante, tudo preto (o corte para o
    emulador). O PLAY do menu do jogo e a contagem da party online a usam."""
    if age < TV_HOLD:
        return
    if age >= POP_ACT["play"] - 0.001:
        back.fill(T.SPACE)
        return
    w, h = back.get_size()
    frame = back.copy()
    back.fill(T.SPACE)
    if age < TV_LINE:
        p = (age - TV_HOLD) / (TV_LINE - TV_HOLD)
        rows = max(3, round(h * (1 - p * p)))
        squashed = pygame.transform.scale(frame, (w, rows))
        squashed.fill((round(200 * p ** 3),) * 3, special_flags=pygame.BLEND_RGB_ADD)
        back.blit(squashed, (0, (h - rows) // 2))
    elif age < POP_ACT["play"] - 0.001:
        q = (age - TV_LINE) / (POP_ACT["play"] - TV_LINE)
        length = max(4, round(w * (1 - q * q)))
        back.fill((255, 255, 255), ((w - length) // 2, h // 2 - 1, length, 3))


# ── A abertura do frontend: a TV ligando e o guia se montando ──
# A TV: um ponto que vira linha ate TVON_DOT, a linha abrindo na tela ate
# TVON_OPEN (o contrario do tv_off do PLAY). O guia comeca GUIDE_AFTER depois
# da TV: escurece o fundo (GUIDE_DIM), uma linha rosa corre a borda do cartao
# (GUIDE_TRACE) e as partes acendem uma a uma (GUIDE_PIECE entre elas), cada
# uma com o desenho branco por GUIDE_FLASH (troca de paleta: o fundo do cartao
# fica). Sem a TV (o guia aberto depois), a montagem comeca na hora.
TVON_DOT, TVON_OPEN = 0.12, 0.42
GUIDE_AFTER, GUIDE_DIM, GUIDE_TRACE, GUIDE_PIECE, GUIDE_FLASH = 0.62, 0.15, 0.30, 0.10, 0.04
GUIDE_TITLE, GUIDE_FOOT, GUIDE_SPLIT = 22, 50, 22     # as partes: o titulo, o pe, o meio (direcional | botoes)
GUIDE_DONE = GUIDE_TRACE + 3 * GUIDE_PIECE + GUIDE_FLASH


def tv_power_on(fe, back, now):
    """A TV de tubo ligando por cima da tela (fe.tv_on_at: quando a abertura comecou)."""
    start = getattr(fe, "tv_on_at", None)
    if start is None or fe.shot:
        return
    age = now - start
    if age >= TVON_OPEN:
        fe.tv_on_at = None if age > GUIDE_AFTER + GUIDE_DONE else start
        return
    w, h = back.get_size()
    if age < TVON_DOT:
        q = max(0.0, age) / TVON_DOT
        length = max(4, round(w * q * q))
        back.fill(T.SPACE)
        back.fill((255, 255, 255), ((w - length) // 2, h // 2 - 1, length, 3))
        return
    p = 1 - (1 - (age - TVON_DOT) / (TVON_OPEN - TVON_DOT)) ** 3
    rows = max(3, round(h * p))
    squashed = pygame.transform.scale(back, (w, rows))
    squashed.fill((round(200 * (1 - p) ** 2),) * 3, special_flags=pygame.BLEND_RGB_ADD)
    back.fill(T.SPACE)
    back.blit(squashed, (0, (h - rows) // 2))


def guide_age(fe, now):
    """Ha quanto tempo a montagem do guia comecou (negativo: esperando a TV), ou
    None (montado, ou nos prints)."""
    if fe.shot or not isinstance(fe.ov, dict):
        return None
    at = fe.ov.get("built_at")
    if at is None:
        tv = getattr(fe, "tv_on_at", None)
        at = fe.ov["built_at"] = max(now, tv + GUIDE_AFTER) if tv is not None else now
    age = now - at
    return age if age < GUIDE_DONE else None


def guide_dim(fe, now):
    age = guide_age(fe, now)
    if age is None:
        return 175
    return 0 if age <= 0 else round(175 * min(1.0, age / GUIDE_DIM))


def guide_pieces(box):
    """As partes do guia que acendem em ordem: o titulo, o direcional, os botoes, o pe."""
    px, py, pw, ph = box
    w, h = pw + 2, ph + 2            # (com a sombra do cartao)
    mid = w // 2 - GUIDE_SPLIT
    foot = h - GUIDE_FOOT
    return [(px, py, w, GUIDE_TITLE), (px, py + GUIDE_TITLE, mid, foot - GUIDE_TITLE),
            (px + mid, py + GUIDE_TITLE, w - mid, foot - GUIDE_TITLE), (px, py + foot, w, h - foot)]


def guide_white(top):
    """O desenho do guia em branco (letras, botoes, setas, borda), com o fundo do cartao como esta."""
    white = top.copy()
    drawn = pygame.mask.from_surface(top)
    drawn.erase(pygame.mask.from_threshold(top, tuple(T.BG_DEEP) + (255,), (2, 2, 2, 255)), (0, 0))
    white.blit(drawn.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)), (0, 0))
    return white


def guide_trace(back, box, p):
    """A linha rosa correndo a borda do cartao no sentido do relogio (p de 0 a 1)."""
    px, py, pw, ph = box
    x0, y0, x1, y1 = px, py, px + pw - 1, py + ph - 1
    left = round((2 * (x1 - x0) + 2 * (y1 - y0)) * p)
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        k = min(abs(bx - ax) + abs(by - ay), left)
        if k <= 0:
            break
        ex = ax + (k if bx > ax else -k if bx < ax else 0)
        ey = ay + (k if by > ay else -k if by < ay else 0)
        pygame.draw.line(back, T.PINK, (ax, ay), (ex, ey), 2)
        left -= k


def guide_build(fe, back, top, age):
    """O guia (desenhado em top) se montando em back, age segundos depois de comecar."""
    box = getattr(fe, "guide_box", None)
    if age <= 0 or box is None:
        return
    if age < GUIDE_TRACE:
        guide_trace(back, box, 1 - (1 - age / GUIDE_TRACE) ** 3)
        return
    card(back, box)
    white = None
    for i, rect in enumerate(guide_pieces(box)):
        a = age - GUIDE_TRACE - i * GUIDE_PIECE
        if a < 0:
            break
        if a < GUIDE_FLASH and white is None:
            white = fe.ov.get("white")
            if white is None:
                white = fe.ov["white"] = guide_white(top)
        old = back.get_clip()
        back.set_clip(pygame.Rect(rect).clip(old))
        back.blit(white if a < GUIDE_FLASH else top, (0, 0))
        back.set_clip(old)


def popup_motion(fe, now):
    """(escala, opacidade, escuro) do cartao do menu do jogo e do fundo atras
    dele (escuro: 0 a 1 da cor de 160): abrindo, o cartao cresce de 78% com um
    leve estouro; apertado, o "+" o aproxima e o faz sumir, e o favoritar e o
    Esc o encolhem e apagam no fim. O PLAY nao mexe nele (popup_tvoff desliga
    a tela)."""
    ov = fe.ov
    if getattr(fe, "shot", None) or not ov:
        return 1.0, 1.0, 1.0
    scale, alpha, dark = 1.0, 1.0, 1.0
    t0 = ov.get("t0")
    if t0 is not None and now - t0 < POP_IN:
        p = (now - t0) / POP_IN
        # Vindo da dialog dos clones (keep_dim): o escurecimento continua (160), sem piscar.
        scale, alpha, dark = 0.78 + 0.22 * out_back(p), clamp01(p / 0.45), 1.0 if ov.get("keep_dim") else clamp01(p)
    act = ov.get("act")
    if act:
        kind, age = act[0], now - act[1]
        p = clamp01(age / pop_time(kind))
        if kind in ("play", "closed"):
            pass                # o STARTED/FULL nao fecha o menu: so o azulejo treme
        elif kind == "more":
            scale, alpha = 1 + 0.45 * p * p, 1 - clamp01((p - 0.3) / 0.7)
        else:
            q = clamp01((age - (pop_time(kind) - POP_OUT)) / POP_OUT)
            scale, alpha, dark = 1 - 0.1 * q, 1 - q, 1 - q
    return scale, alpha, dark


def popup_dim(fe, now):
    """O escurecimento atras do menu do jogo (160 quando aberto)."""
    return round(160 * popup_motion(fe, now)[2])


def scale_fade(top, box, scale, alpha):
    """A parte box de top (uma camada com alfa), no tamanho scale e a opacidade
    alpha, centrada no mesmo lugar; devolve a camada nova (ou a propria, parada)."""
    if abs(scale - 1) < 0.004 and alpha >= 1.0:
        return top
    box = pygame.Rect(box).clip(top.get_rect())
    crop = top.subsurface(box).copy()
    if abs(scale - 1) >= 0.004:
        crop = pygame.transform.smoothscale(
            crop, (max(1, round(box.w * scale)), max(1, round(box.h * scale))))
    if alpha < 1.0:
        crop.set_alpha(round(255 * clamp01(alpha)))
    out = pygame.Surface(top.get_size(), pygame.SRCALPHA)
    out.blit(crop, (box.centerx - crop.get_width() // 2, box.centery - crop.get_height() // 2))
    return out


def popup_fx(fe, top, rect, now):
    """O cartao do menu do jogo (rect) com o movimento de agora. A margem
    deixa passar o anel e as faiscas, que saem do cartao."""
    scale, alpha, _ = popup_motion(fe, now)
    return scale_fade(top, pygame.Rect(rect).inflate(88, 88), scale, alpha)


# ── Os icones do menu em movimento (o escolhido) ─────────────────────
# So cor em passos, pixels inteiros e desenho: nada de brilho translucido nem
# de escala suave sobre o pixel-art (o tubo borra).
TAU = 2 * math.pi
GLOBE_SPIN = (0.87, 1.31)      # rad/s do globo (ninguem na festa / com festa)
NODES = ((0.0, 0.35), (2.3, -0.45), (4.2, 0.1))    # (longitude, latitude) dos tres nos do globo
_spin_globes = {}


def lerp_color(a, b, k):
    k = clamp01(k)
    return tuple(round(x + (y - x) * k) for x, y in zip(a[:3], b[:3]))


def play_pulse(now):
    """(escala, cor) do triangulo do PLAY parado: a cada 1,8 s cresce em tres
    passos inteiros (100, 110, 120%), acende no pico e volta."""
    steps = (1.0, 1.1, 1.2, 1.1, 1.0)
    i = int((now % 1.8) / 0.07)
    s = steps[i] if i < len(steps) else 1.0
    return s, lerp_color(T.GREEN, GLINT, 0.9 if s >= 1.2 else 0.45 if s > 1.0 else 0.0)


def globe_spin(ui, cx, cy, r, color, lit, ang):
    """O globo grande do popup (o mesmo desenho do globe_icon: 4 vezes e
    reduzido) com os meridianos girando: dois meridianos a 90 graus, de modo
    que a imagem se repete a cada quarto de volta (10 quadros em cache)."""
    step = int((ang % (math.pi / 2)) / (math.pi / 2) * 10)
    key = (r, tuple(color), bool(lit), step)
    img = _spin_globes.get(key)
    if img is None:
        k, size = 4, 2 * r + 1
        big = pygame.Surface((size * k, size * k), pygame.SRCALPHA)
        o, R, w = size * k / 2, r * k + k / 2 - 1, k
        if lit:
            pygame.draw.circle(big, (*color[:3], 60), (o, o), R)
        pygame.draw.circle(big, color, (o, o), R, w)
        a = step * (math.pi / 2) / 10
        for lon in (0, math.pi / 2):
            hw = abs(math.sin(a + lon)) * R
            if hw >= 2:
                pygame.draw.ellipse(big, color, (o - hw, o - R, 2 * hw, 2 * R), w)
            else:
                pygame.draw.line(big, color, (o, o - R), (o, o + R), w)
        pygame.draw.line(big, color, (o - R, o), (o + R, o), w)
        for dy in (-0.5, 0.5):
            pygame.draw.line(big, color, (o - R * 0.84, o + dy * R), (o + R * 0.84, o + dy * R), w)
        img = _spin_globes[key] = pygame.transform.smoothscale(big, (size, size))
    ui.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2))


def globe_nodes(ui, cx, cy, ang, big, color, R=8):
    """Tres nos na esfera, que giram com ela; os indices em `big` ficam brancos e maiores."""
    for i, (lon, lat) in enumerate(NODES):
        a = lon + ang
        if math.cos(a) < 0:
            continue
        px, py = round(cx + R * math.cos(lat) * math.sin(a)), round(cy - R * math.sin(lat))
        if i in big:
            ui.fill((255, 255, 255), (px - 1, py - 1, 3, 3))
        else:
            ui.fill(color, (px, py, 2, 2))


def plus_mark(ui, x, y, now, dark, size=7):
    """O "+" verde do NEW: pulsa do verde para o verde claro (escuro na fase acesa do aperto)."""
    col = T.SPACE if dark else lerp_color(T.GREEN, GLINT, 0.5 - 0.5 * math.cos(TAU * now / 1.2))
    ui.fill(col, (x, y + size // 2 - 1, size, 2))
    ui.fill(col, (x + size // 2 - 1, y, 2, size))


def link_shake(act):
    """O STARTED/FULL apertado treme (2 pixels, em passos de 0,06 s) e fica onde estava."""
    return (2, -2, 2, -1, 0)[min(4, int(act[1] / 0.06))] if act and act[0] == "closed" else 0


def link_globe(ui, kind, cx, cy, lit, now, act, dark):
    """O botao do link: o globo gira (mais rapido com festa), os nos orbitam e
    piscam um de cada vez; apertado, da uma volta rapida com os tres brancos."""
    c = T.SPACE if dark else (T.GREEN if lit else GREEN_MID)
    ang = 0.6 if kind == "closed" else now * GLOBE_SPIN[1 if lit else 0]
    if act and kind != "closed":
        ang += TAU * out_cubic(act[1] / 0.4)
    globe_spin(ui, cx, cy, 10, c, lit, ang)
    if lit and not dark:
        if kind == "closed":
            big = {0, 1, 2} if int(now / 0.9) % 2 == 0 else set()
        elif act:
            big = {0, 1, 2}
        else:
            big = {int(now / 0.4) % 3}
        globe_nodes(ui, cx, cy, ang, big, c)


def pad_icon(ui, x, y, c):
    """Um controle (13x9): o contorno, a cruzeta e dois botoes."""
    pygame.draw.rect(ui, c, (x, y, 13, 9), 1)
    ui.fill(c, (x + 3, y + 4, 3, 1))
    ui.fill(c, (x + 4, y + 3, 1, 3))
    ui.fill(c, (x + 8, y + 3, 2, 2))
    ui.fill(c, (x + 10, y + 5, 2, 2))


def link_pads(ui, kind, cx, cy, lit, now, act, dark):
    """O botao do party: dois controles ligados por um fio e, embaixo, quatro
    vagas que enchem uma a uma (o STARTED/FULL ja esta cheio; apertado, enche)."""
    c = T.SPACE if dark else (T.CYAN if lit or kind == "new" else lerp_color(T.CYAN, T.LINE, 0.4))
    wire = T.SPACE if dark else (T.GREEN if lit else GREEN_DIM)
    pad_icon(ui, cx - 17, cy - 3, c)
    pad_icon(ui, cx + 4, cy - 11, c)
    pygame.draw.lines(ui, wire, False, [(cx - 4, cy + 1), (cx, cy + 1), (cx, cy - 7), (cx + 4, cy - 7)])
    n = 4 if act or kind == "closed" else int(now / 0.45) % 5
    dim = kind == "closed" and not act and int(now / 0.9) % 2 == 1      # cheio: as vagas piscam devagar
    for i in range(4):
        x = cx - 14 + i * 8
        full = lerp_color(T.GREEN, T.LINE, 0.5) if dim else T.GREEN
        col = T.SPACE if dark else (full if i < n else T.LINE)
        pygame.draw.circle(ui, col, (x + 2, cy + 10), 2)
        ui.fill(col, (x, cy + 13, 5, 3))


def popup_icon(ui, kind, cx, cy, on, lit=False, net=False, now=None, act=None):
    """O icone de um azulejo do menu do jogo (net: os controles, no lugar do
    globo). now: o relogio do azulejo escolhido, que anima (o triangulo do PLAY
    pulsa em degraus, a estrela bate e balanca, o "+" da meia volta, o globo do
    link gira, as vagas do party enchem); act = (azulejo, idade[, favoritou])
    quando ele acabou de ser apertado."""
    if kind == "play":
        dx, color, s = 0, T.GREEN if on else T.COMMENT, 1.0
        if act and act[0] == "play":
            # Apertado: o triangulo desliza 6 px e, nas fases acesas, fica escuro
            # sobre o verde cheio do azulejo (popup_tile).
            dx = round(6 * out_cubic(act[1] / 0.2))
            if play_flash(act[1]):
                color = T.SPACE
        elif on and now is not None:
            # Parado, ele pulsa em degraus inteiros, de dentro para fora e sem
            # sair do lugar (um pixel que anda de um lado a outro treme no tubo).
            s, color = play_pulse(now)
        play_icon(ui, cx + dx, cy, color, s)
    elif kind in LINK_KINDS:
        if on and now is not None:
            # O azulejo escolhido anima; apertado, pisca em verde (popup_tile) e o
            # icone fica escuro nas fases acesas; o STARTED/FULL treme.
            dark = bool(act and act[0] in PRESS_FLASH and play_flash(act[1]))
            cx += link_shake(act)
            if net:
                link_pads(ui, kind, cx, cy, lit, now, act, dark)
            else:
                link_globe(ui, kind, cx, cy, lit, now, act, dark)
            if kind == "new":
                plus_mark(ui, cx + (6 if net else 4), cy + 4, now, dark)
        else:
            if net:
                pads_icon(ui, cx, cy, lit or on)
            else:
                globe_icon(ui, cx, cy, 10, lit, GREEN_MID if on else GREEN_DIM)
            if kind == "new":
                ui.fill(T.GREEN, (cx + 4, cy + 6, 7, 2))
                ui.fill(T.GREEN, (cx + 6, cy + 4, 2, 7))
    elif kind == "net":
        pads_icon(ui, cx, cy, on)
    elif kind == "online":
        # As luvas (o Matchmaker): apagadas como os outros icones; em foco, nas
        # cores e pulando de leve; apertado, escuras no verde do azulejo.
        dark = bool(act and act[0] == "online" and play_flash(act[1]))
        if dark:
            gloves_icon(ui, cx, cy, "dark")
        elif on and now is not None:
            # Em foco: as luvas entram e se tocam (a contagem 3 2 1 do Matchmaker); apertado, o toque.
            gloves_bump(ui, cx, cy, now, act[1] if act and act[0] == "online" else None)
        else:
            gloves_icon(ui, cx, cy, "on" if on else "off")
    elif kind == "fav":
        r, rot, color = 11.0, 0.0, T.YELLOW if on else T.COMMENT
        if act and act[0] == "fav":
            p = clamp01(act[1] / 0.45)
            if len(act) > 2 and act[2]:
                # Favoritou: a estrela volta de pequena, gira e passa do tamanho.
                r, rot = 11 * (0.25 + 0.75 * out_back(p, 3.2)), -1.2 * (1 - out_cubic(p))
            else:
                # Tirou: ela encolhe e apaga.
                r = 11 * (1 - 0.25 * out_cubic(p))
                color = tuple(round(a + (b - a) * p) for a, b in zip(T.YELLOW, T.COMMENT))
        elif on and now is not None:
            # Bate duas vezes por segundo e meio, balancando; o brilho pisca.
            r, rot = 11 * (1 + 0.16 * abs(math.sin(now * 4.1)) ** 8), 0.18 * math.sin(now * 2.3)
        star(ui, cx, cy, color, r, outline=False, rot=rot)
        if on and now is not None and not act and (now % 1.6) < 0.3:
            g = round(4 * math.sin(math.pi * (now % 1.6) / 0.3))
            pygame.draw.line(ui, T.FG, (cx + 9 - g, cy - 9), (cx + 9 + g, cy - 9))
            pygame.draw.line(ui, T.FG, (cx + 9, cy - 9 - g), (cx + 9, cy - 9 + g))
    elif kind == "cheevos":
        trophy_icon(ui, cx, cy, 2, None if on else T.COMMENT)
    else:
        ang = 0.0
        if act and act[0] == "more":
            ang = math.pi * clamp01(act[1] / POP_ACT["more"]) ** 2
        elif on and now is not None:
            # Uma meia volta de um quarto a cada 1,8 s (o "+" cai no lugar).
            ang = (math.pi / 2) * smooth01((now % 1.8) / 0.55)
        plus_icon(ui, cx, cy, T.CYAN if on else T.COMMENT, ang)


_GLOVES = {}
GLOVE_CUT = 0.45            # abaixo desse valor da cor, o pixel fica vazado (as luvas apagadas)


def gloves_icon(ui, cx, cy, mode="on"):
    """As luvas do Matchmaker (icons/matchmaker/gloves_tile) centradas em
    (cx, cy). mode "on": nas cores delas (o azulejo em foco); "off": apagadas
    como os outros icones, numa cor so, com o escuro do desenho vazado;
    "dark": escuras no verde do azulejo apertado."""
    img = _GLOVES.get(mode)
    if img is None:
        try:
            base = pygame.image.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons",
                                                  "matchmaker", "gloves_tile.png")).convert_alpha()
        except (pygame.error, OSError):
            return
        img = base.subsurface(base.get_bounding_rect()).copy()
        if mode != "on":
            # Uma cor so, como os outros icones: o escuro do desenho (o contorno,
            # o polegar, as costuras do punho) fica vazado, e a luva aparece
            # como silhueta recortada.
            color = T.SPACE if mode == "dark" else T.COMMENT
            w, h = img.get_size()
            for y in range(h):
                for x in range(w):
                    r, g, b, a = img.get_at((x, y))
                    if a:
                        v = max(r, g, b) / 255     # o valor: o vermelho e o azul cheios contam claros
                        img.set_at((x, y), (0, 0, 0, 0) if v < GLOVE_CUT else tuple(color) + (255,))
        _GLOVES[mode] = img
    ui.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2))


# As luvas de um azulejo em foco (o ONLINE do menu do jogo, o DUEL do PLAY
# ONLINE), na batida da contagem 3 2 1 do Matchmaker: elas chegam de perto
# (GLOVE_IN, em degraus), se tocam, as marcas do impacto do desenho piscam
# em branco e ficam amarelas, recuam um pixel e batem de novo; GLOVE_CYCLE s.
GLOVE_IN = (5, 3, 1)                    # o caminho ate o toque, um degrau por GLOVE_STEP
GLOVE_STEP = 0.06
GLOVE_CYCLE = 1.0
GLOVE_FLASH = 0.08                      # as marcas brancas logo no toque (a troca de paleta)
GLOVE_MARKS = 0.45                      # e amarelas ate aqui
GLOVE_RECOIL = (0.62, 0.68)             # o recuo de um pixel, como a batida de cada numero
# As marcas do impacto do gloves_tile (dx do meio, dy do alto das luvas).
GLOVE_TICKS = ((0, -7), (0, -6), (0, -5), (-3, -5), (-3, -4), (-2, -4), (-2, -3), (3, -5), (2, -4))
_GLOVE_PARTS = []


def glove_parts():
    """(a luva vermelha, a azul): os corpos do gloves_tile (sem as marcas do
    impacto, que gloves_bump desenha), cada um ate a frente dele: lado a
    lado, se tocam. Os pixels do desenho, sem escala (nitidos no tubo)."""
    if _GLOVE_PARTS:
        return _GLOVE_PARTS[0]
    parts = None
    try:
        img = pygame.image.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons",
                                             "matchmaker", "gloves_tile.png")).convert_alpha()
        w, h = img.get_size()
        # O corpo: as linhas com pixels dos dois lados do meio (as marcas ficam so no alto).
        rows = [y for y in range(h) if sum(1 for x in range(w) if img.get_at((x, y))[3]) >= 6]
        top, bottom = rows[0], rows[-1]
        cols = [x for x in range(w) if any(img.get_at((x, y))[3] for y in range(top, bottom + 1))]
        gap = [x for x in range(cols[0], cols[-1]) if x not in cols]
        lo, hi = gap[0], gap[-1]
        parts = (img.subsurface((cols[0], top, lo - cols[0], bottom - top + 1)).copy(),
                 img.subsurface((hi + 1, top, cols[-1] - hi, bottom - top + 1)).copy())
    except (pygame.error, OSError, IndexError):
        parts = None
    _GLOVE_PARTS.append(parts)
    return parts


def gloves_bump(ui, cx, cy, now, pressed=None):
    """As luvas animadas em (cx, cy). now: o relogio do azulejo; pressed: os
    segundos desde o aperto (o toque, com as marcas brancas), ou None."""
    parts = glove_parts()
    if parts is None:
        gloves_icon(ui, cx, cy, "on")
        return
    left, right = parts
    touch = len(GLOVE_IN) * GLOVE_STEP
    away, marks = 0, None
    if pressed is not None:
        marks = T.FG if pressed < GLOVE_FLASH else T.YELLOW
    else:
        t = now % GLOVE_CYCLE
        if t < touch:
            away = GLOVE_IN[int(t / GLOVE_STEP)]
        elif t < touch + GLOVE_FLASH:
            marks = T.FG
        elif t < touch + GLOVE_MARKS:
            marks = T.YELLOW
        elif GLOVE_RECOIL[0] <= t < GLOVE_RECOIL[1]:
            away = 1
        elif t >= GLOVE_CYCLE - touch:
            away = GLOVE_IN[min(len(GLOVE_IN) - 1, len(GLOVE_IN) - 1 - int((t - GLOVE_CYCLE + touch) / GLOVE_STEP))]
    h = left.get_height()
    y = cy - h // 2 + 2                     # (o meio das luvas um pouco abaixo: as marcas ficam em cima)
    ui.blit(left, (cx - left.get_width() - away, y))
    ui.blit(right, (cx + away, y))
    if marks is not None:
        for dx, dy in GLOVE_TICKS:
            ui.fill(marks, (cx + dx, y + dy, 1, 1))


def trophy_icon(ui, cx, cy, scale=1, color=None):
    """A taca do menu (theme.ICONS["achievements"], 16x16) centrada em (cx,
    cy), nas cores dela ou toda em color (apagada)."""
    rows = T.ICONS["achievements"].strip("\n").split("\n")
    x0, y0 = cx - 8 * scale, cy - 8 * scale
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != ".":
                ui.fill(color or T.ICON_COLORS[c], (x0 + i * scale, y0 + j * scale, scale, scale))


def popup_tile(ui, spark, tile, rect, on, now, idle, k=1.0, alpha=1.0, act=None):
    """Um azulejo do menu do jogo, desenhado numa folha propria (com folga) para
    poder crescer, encolher e aparecer: k a escala, alpha a opacidade, idle o
    relogio que anima o icone do escolhido e act o aperto (ver popup_icon).
    O que sai dele (anel, faiscas) vai em spark, por cima de tudo."""
    x, y, size = rect
    pad = TILE_PAD
    cell = pygame.Surface((size + 2 * pad, size + 2 * pad), pygame.SRCALPHA)
    local = (pad, pad, size, size)
    tile_frame(cell, local, on, now)
    pygame.draw.rect(cell, T.PINK if on else T.LINE, local, 2 if on else 1)
    if act and act[0] in PRESS_FLASH and play_flash(act[1]):
        # O PLAY (e o link e o party) apertado acende: verde cheio e a borda
        # branca, sem ampliar nada.
        cell.fill(T.GREEN, (pad + 2, pad + 2, size - 4, size - 4))
        pygame.draw.rect(cell, T.FG, local, 2)
    elif act and act[0] == "closed" and int(act[1] / 0.06) % 2 == 0:
        pygame.draw.rect(cell, T.ORANGE, local, 2)       # sem lugar: a borda avisa, laranja
    popup_icon(cell, tile["kind"], pad + size // 2, pad + size // 2, on, tile.get("lit", False),
               tile.get("net", False), idle, act)
    cx, cy = x + size // 2, y + size // 2
    if abs(k - 1) >= 0.01:
        cell = pygame.transform.smoothscale(cell, (round(cell.get_width() * k), round(cell.get_height() * k)))
    if alpha < 1.0:
        cell.set_alpha(round(255 * clamp01(alpha)))
    ui.blit(cell, (cx - cell.get_width() // 2, cy - cell.get_height() // 2))
    if act:
        popup_spark(spark, tile["kind"], cx, cy, size, act)


def popup_spark(layer, kind, cx, cy, size, act):
    """O que sai do azulejo apertado: o anel do "+" (ciano) e as faiscas da
    estrela que favoritou. O PLAY nao solta nada: ele acende (popup_tile) e a
    tela desliga (popup_tvoff); o link e o party tambem so acendem."""
    if kind == "play" or kind in LINK_KINDS:
        return
    age = act[1]
    if kind == "fav":
        p = clamp01(age / 0.5)
        if len(act) > 2 and act[2] and p < 1:
            d, s = 8 + 24 * out_cubic(p), 3 if p < 0.5 else 2
            for j in range(8):
                ang = j * math.pi / 4 + 0.4
                layer.fill(tuple(T.YELLOW) + (round(255 * (1 - p)),),
                           (round(cx + d * math.cos(ang)) - s // 2, round(cy + d * math.sin(ang)) - s // 2, s, s))
        return
    p = clamp01(age / POP_ACT[kind])
    pygame.draw.circle(layer, tuple(T.CYAN) + (round(210 * (1 - p)),), (cx, cy),
                       round(14 + 34 * out_cubic(p)), max(1, round(4 * (1 - p))))


def draw_popup(fe, ui, now):
    """O menu do jogo: os azulejos (jogar, o link se o jogo tem, os favoritos e
    o "+") com o nome do escolhido embaixo. Um jogo de link ainda mostra, sob o
    nome, os gabinetes da festa: acesos os que estao nela e o aro rosa no lugar
    deste. Devolve o retangulo do cartao (o movimento de abrir e fechar, em
    popup_fx, e dele)."""
    g = fe.game()
    tiles = fe.popup_tiles() if hasattr(fe, "popup_tiles") else [
        {"kind": "play", "label": "PLAY"},
        {"kind": "fav", "label": "UNFAVOURITE" if g.get("Favourite") == "1" else "FAVOURITE"},
        {"kind": "more", "label": "MORE"}]
    n = len(tiles)
    gap = 12 if n <= 3 else 6
    size = 52 if n <= 3 else min(40, (WW - 4 - 28 - gap * (n - 1)) // n)
    pw = max(216, n * size + (n - 1) * gap + 28) if n <= 3 else min(WW - 4, n * size + (n - 1) * gap + 28)
    sel = fe.ov["sel"] % n
    kind = tiles[sel]["kind"]
    # Net play com mais de um controle aqui: a seta embaixo do azulejo chama
    # para baixo, onde as setas dos lados escolhem quantos jogadores este
    # gabinete fornece (fe.ov["row"] 1); o resto desce para dar lugar a ela.
    pick = tiles[sel].get("net") and (tiles[sel].get("most") or 1) > 1 and kind != "closed"
    row = pick and fe.ov.get("row")
    drop = 8 if pick else 0
    host = (tiles[sel].get("party") or {}).get("host")
    ph = 28 + size + 28 + drop + (22 if kind in LINK_KINDS else 0) + (4 if host else 0)
    px, py = (WW - pw) // 2, (HH - ph) // 2 - 4
    card(ui, (px, py, pw, ph))
    ticker(ui, text_img(fe.fd.short_title(g).upper(), T.YELLOW), px + 8, py + 8, pw - 16, now)
    tx0 = px + (pw - (n * size + (n - 1) * gap)) // 2
    ty = py + 24
    # O relogio do movimento (fe.abs_now); nos prints e sem ele, tudo parado.
    clock = getattr(fe, "abs_now", None)
    still = clock is None or bool(getattr(fe, "shot", None))
    ov = fe.ov
    seen = ov.get("_seen")
    if seen is None or seen[0] != sel:
        # A escolha mudou: o azulejo novo da um pulinho (na primeira vez, nao).
        ov["_seen"] = seen = (sel, -9.0 if seen is None else (clock or 0.0))
    spark = pygame.Surface(ui.get_size(), pygame.SRCALPHA)
    for i, tile in enumerate(tiles):
        x = tx0 + i * (size + gap)
        on = i == sel
        k, alpha, act = 1.0, 1.0, None
        if not still:
            t0 = ov.get("t0")
            if t0 is not None:
                # Abrindo: os azulejos entram um depois do outro, com um estouro.
                e = out_back((clock - t0 - STAGGER * i) / 0.18)
                k, alpha = 0.45 + 0.55 * e, clamp01(e * 1.6)
            if on:
                k *= 1 + 0.14 * math.sin(math.pi * clamp01((clock - seen[1]) / 0.18))
            pressed = ov.get("act") if on else None
            burst = ov.get("burst") if tile["kind"] == "fav" else None
            if pressed and pressed[0] in POP_ACT:
                act = (pressed[0], clock - pressed[1]) + tuple(pressed[2:])
            elif burst and clock - burst[0] < 0.5:
                act = ("fav", clock - burst[0], burst[1])
            if act:
                a = act[1]
                if act[0] == "fav":
                    k *= 1 + 0.2 * math.sin(math.pi * clamp01(a / 0.3))
                elif act[0] == "more":
                    k *= 1 + 0.25 * out_cubic(a / POP_ACT["more"])
        popup_tile(ui, spark, tile, (x, ty, size), on, now, clock if on and not still else None, k, alpha, act)
    ui.blit(spark, (0, 0))
    label = tiles[sel]["label"]
    ui.blit(W.big(label, 1, W.LABEL), (px + (pw - W.width(label)) // 2, ty + size + 10 + drop))
    blink = blink_on(now)
    if pick and not row and blink:
        arrow(ui, tx0 + sel * (size + gap) + size // 2, ty + size + 9, (0, 1), T.PINK, 4)
    if kind in LINK_KINDS:
        party = tiles[sel].get("party")
        total = (party or {}).get("max") or tiles[sel].get("max") or 2
        used = party["used"] if party else 0
        # Quem esta (acesos) e o lugar deste gabinete (o aro): o primeiro, numa
        # festa nova, ou o proximo livre, numa que ja existe; numa que ja
        # comecou, nenhum.
        filled = used if kind in ("join", "closed") else 1
        you = {"link": 0, "new": 0, "join": used}.get(kind)
        if tiles[sel].get("net"):
            # Os jogadores: este gabinete ocupa um por controle configurado
            # (take); acesos os que ja tem dono, o aro nos deste.
            take = tiles[sel].get("take", 1)
            lit = used if kind in ("join", "closed") else take
            first = used + 1 if kind == "join" else 1
            width = total * 14 - 4
            slots_row(ui, px + (pw - width) // 2, ty + size + 24 + drop, lit, total,
                      None if kind == "closed" else (first, take), clock=None if still else clock)
            if row and blink:
                sx = px + (pw - width) // 2
                arrow(ui, sx - 12, ty + size + 30 + drop, (-1, 0), T.PINK, 4)
                arrow(ui, sx + width + 11, ty + size + 30 + drop, (1, 0), T.PINK, 4)
        else:
            width = total * 11 - 3
            cabinet_row(ui, px + (pw - width) // 2, ty + size + 26, filled, total, you=you, w=8, h=12, gap=3,
                        clock=None if still else clock)
        if host:
            # De quem e a party ou o link (o nome do gabinete que abriu).
            tiny.centered(ui, tiny.fit("HOST " + host, pw - 16), T.COMMENT, px + pw // 2, ty + size + 43 + drop)
    return px, py, pw, ph


def draw_lobby(fe, ui, now):
    """A sala de espera do link: os gabinetes da festa acendem conforme chegam,
    cada um com o nome dele (o aro rosa e este), o contador do comeco e uma
    palavra de estado. So os icones, o titulo, os nomes e os numeros: nada de
    frase."""
    lob = fe.link.lobby()
    g = fe.link_game
    if not lob or not g:
        return
    net = bool(lob["profile"].get("netplay"))
    members = len(lob["members"])
    # No net play so os gabinetes que ja entraram (cada um com os seus jogadores)
    # e, embaixo, os jogadores do jogo.
    total = max(1, members) if net else lob["max"]
    # Em pe (240 de largura), tres por linha: o nome de 12 letras cabe na caixa.
    cols = 4 if WW >= 300 else 3
    rows = (total + cols - 1) // cols
    # A caixa tem a altura do que mostra (o titulo, as fileiras de gabinetes,
    # os jogadores, a palavra e os botoes), no meio da tela; so com mais
    # fileiras do que cabem ela vai ate a borda e as caixas encolhem.
    pw, ph = WW - 16, min(HH - 24, 100 + rows * 56)
    px, py = 8, (HH - ph) // 2
    cw = (pw - 16) // cols
    card(ui, (px, py, pw, ph))
    W.text(ui, fit(fe.fd.short_title(g), pw - 40), T.YELLOW, px + 8, py + 8)
    if net:
        pads_icon(ui, px + pw - 14, py + 12, True)
    else:
        globe_icon(ui, px + pw - 14, py + 12, 7, True)
    y0 = py + 28
    # Embaixo dos gabinetes vem os jogadores, a palavra de estado e os botoes.
    # Com muitos gabinetes (a party do MAME vai ate 10) a caixa encolhe e
    # perde o desenho do gabinete: ficam os jogadores e o nome.
    ch = min(52, (py + ph - y0 - 64) // rows - 4)
    full = ch >= 52
    for i in range(total):
        cx, cy = px + 8 + (i % cols) * cw, y0 + (i // cols) * (ch + 4)
        lit = i < members
        you = i + 1 == lob["number"]
        W.block(ui, (cx, cy, cw - 6, ch), T.BG_DEEP, None)
        pygame.draw.rect(ui, T.GREEN if lit else T.LINE, (cx, cy, cw - 6, ch), 1)
        if full:
            cabinet_icon(ui, cx + (cw - 6) // 2 - 7, cy + 5, 14, 22, lit)
        label = "#%d" % (i + 1)
        if net and i < members:
            m = lob["members"][i]
            label = "P%d" % m["first"] if m["take"] == 1 else "P%d-%d" % (m["first"], m["first"] + m["take"] - 1)
        W.text(ui, label, T.GREEN if lit else T.LINE, cx + (cw - 6 - W.width(label)) // 2, cy + (33 if full else 3))
        if lit:
            # O nome do gabinete (o apelido do Setup, ou a fruta ou o bicho dele).
            name = tiny.fit(lob["members"][i].get("name") or "", cw - 10)
            tiny.text(ui, name, T.FG if you else T.COMMENT, cx + (cw - 6 - tiny.width(name)) // 2,
                      cy + (44 if full else ch - 9))
        if you:
            pygame.draw.rect(ui, T.PINK, (cx - 2, cy - 2, cw - 2, ch + 4), 1)
    y = y0 + rows * (ch + 4) + 4
    if net:
        cap = lob["capacity"]
        width = cap * 14 - 4
        slots_row(ui, px + (pw - width) // 2, y, lob["slots"], cap, (lob["first"], lob["take"]))
        y += 20
    else:
        globe_icon(ui, px + pw // 2 - 22, y + 6, 7, True)
        W.text(ui, "%d/%d" % (members, total), T.GREEN, px + pw // 2 - 10, y + 2)
        y += 22
    left = lob["left"]
    if left is not None:
        word, color = ("STARTING %d" % math.ceil(left) if left > 0 else "STARTING"), T.GREEN
    elif lob["closed"]:
        word, color = "CLOSED", T.RED
    else:
        word, color = "WAITING", T.FG
    W.text(ui, word, color, px + (pw - W.width(word)) // 2, y)
    hint = [("b2", "LEAVE")]
    if lob["role"] == "host" and not lob["fixed"] and lob["ready"] and left is None:
        hint = [("b1", "START")] + hint
    button_hint(ui, px + 8, py + ph - HINT_H - 6, hint)


def draw_transfer(fe, ui, now):
    """A copia dos arquivos do jogo do anfitriao: os dois gabinetes, a seta e
    o andamento."""
    g = fe.link_game
    pw, ph = WW - 16, 136
    px, py = 8, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    if g:
        W.text(ui, fit(fe.fd.short_title(g), pw - 16), T.YELLOW, px + 8, py + 8)
    done, total, name = fe.ov.get("progress", (0, 0, ""))
    cabinet_icon(ui, px + 24, py + 26, 18, 26, True)
    cabinet_icon(ui, px + pw - 42, py + 26, 18, 26, False)
    pygame.draw.rect(ui, T.PINK, (px + pw - 45, py + 23, 24, 32), 1)
    for i in range(5):
        on = (int(now * 4) % 6) == i
        x = px + 62 + i * 16
        pygame.draw.polygon(ui, T.GREEN if on else GREEN_DIM, [(x, py + 32), (x, py + 46), (x + 9, py + 39)])
    bar = (px + 12, py + 64, pw - 24, 12)
    pygame.draw.rect(ui, T.LINE, bar, 1)
    pct = (done / total) if total else 0
    ui.fill(T.GREEN, (bar[0] + 2, bar[1] + 2, round((bar[2] - 4) * min(1.0, pct)), bar[3] - 4))
    W.text(ui, "%d%%" % round(pct * 100), T.FG, px + (pw - W.width("%d%%" % round(pct * 100))) // 2, py + 82)
    if name:
        W.text(ui, fit(os.path.basename(name), pw - 16), T.COMMENT, px + 8, py + 96)
    button_hint(ui, px + 8, py + ph - HINT_H - 6, [("b2", "CANCEL")])


def draw_unpack(fe, ui, now):
    """A extracao de um jogo Namco empacotado (gui/fenamco.py), ou o download
    do core do RetroArch que falta (o titulo vem no ov): o jogo e a barra de
    andamento no centro da tela, com o arquivo que esta saindo do .gz (ou o
    que o download diz)."""
    g = fe.ov.get("game")
    pw, ph = WW - 16, 104
    px, py = 8, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    ui.blit(W.big(fe.ov.get("title", "EXTRACTING"), 1, W.LABEL), (px + 10, py + 8))
    if g:
        tiny.text(ui, tiny.fit(fe.fd.short_title(g).upper(), pw - 20), T.COMMENT, px + 10, py + 20)
    done, total, name = fe.ov.get("progress", (0, 0, ""))
    bar = (px + 12, py + 36, pw - 24, 12)
    pygame.draw.rect(ui, T.LINE, bar, 1)
    pct = min(1.0, done / total) if total else 0.0
    ui.fill(T.GREEN, (bar[0] + 2, bar[1] + 2, round((bar[2] - 4) * pct), bar[3] - 4))
    label = "%d%%" % round(pct * 100)
    W.text(ui, label, T.FG, px + (pw - W.width(label)) // 2, py + 52)
    if name:
        tiny.text(ui, tiny.fit(os.path.basename(name).upper(), pw - 20), T.COMMENT, px + 10, py + 66)
    button_hint(ui, px + 8, py + ph - HINT_H - 6, [("b2", "CANCEL")])


# O letreiro de um texto que nao cabe: parado com "..." por MARQUEE_HOLD
# segundos, rola ate o fim a MARQUEE_SPEED pixels por segundo, para no fim
# e volta ao comeco.
MARQUEE_HOLD, MARQUEE_SPEED = 1.6, 28.0


def marquee(ui, s, color, x, y, w, now):
    s = s.upper()
    full = W.width(s)
    if full <= w:
        W.text(ui, s, color, x, y)
        return
    travel = full - w
    run = travel / MARQUEE_SPEED
    t = now % (2 * MARQUEE_HOLD + run)
    if t < MARQUEE_HOLD:
        W.text(ui, fit(s, w - W.width("...")) + "...", color, x, y)
        return
    offset = min(travel, (t - MARQUEE_HOLD) * MARQUEE_SPEED)
    old = ui.get_clip()
    ui.set_clip(pygame.Rect(x, y - 2, w, 12).clip(old))
    W.text(ui, s, color, x - round(offset), y)
    ui.set_clip(old)


def text_img(s, color, big=False):
    """O texto numa surface (para o ticker): a letra normal ou a grande."""
    if big:
        return W.big(s, 1, W.LABEL)
    surf = pygame.Surface((W.width(s) + 1, 10), pygame.SRCALPHA)
    W.text(surf, s, color, 0, 0)
    return surf


def ticker(ui, img, x, y, w, now, always=False):
    """Um texto que nao cabe em w corre em circulo: sai pela esquerda e
    volta pela direita, depois de um espaco. always: corre mesmo cabendo
    (volta pela beirada direita de w)."""
    if img.get_width() <= w and not always:
        ui.blit(img, (x, y))
        return
    period = max(img.get_width() + 40, w)
    off = int(now * MARQUEE_SPEED) % period
    old = ui.get_clip()
    ui.set_clip(pygame.Rect(x, y - 2, w, img.get_height() + 4).clip(old))
    ui.blit(img, (x - off, y))
    ui.blit(img, (x - off + period, y))
    ui.set_clip(old)


TICKER_FADE = 16           # o degrade do comeco e do fim de um letreiro que corre (ticker_fade)
EDGE_MASKS = {}


def edge_mask(w, h, fade=TICKER_FADE):
    """A mascara do degrade dos lados: transparente nas pontas (fade pixels
    de cada lado), opaca no meio."""
    if (w, h, fade) not in EDGE_MASKS:
        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        mask.fill((255, 255, 255, 255))
        for i in range(fade):
            a = round(255 * i / fade)
            mask.fill((255, 255, 255, a), (i, 0, 1, h))
            mask.fill((255, 255, 255, a), (w - 1 - i, 0, 1, h))
        EDGE_MASKS[(w, h, fade)] = mask
    return EDGE_MASKS[(w, h, fade)]


def ticker_fade(ui, img, x, y, w, now):
    """Um texto na faixa de w pixels: o que cabe fica parado no meio dela; o
    que nao cabe corre (ticker) e some num degrade no comeco e no fim."""
    if img.get_width() <= w:
        ui.blit(img, (x + (w - img.get_width()) // 2, y))
        return
    view = pygame.Surface((w, img.get_height()), pygame.SRCALPHA)
    ticker(view, img, 0, 0, w, now)
    view.blit(edge_mask(w, img.get_height()), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    ui.blit(view, (x, y))


def is_clone(fe, game):
    """O jogo e um clone (na lista com o pai, ou pelos dados do MAME)."""
    return bool(game.get("CloneOf") or (fe.rows and fe.rows[fe.cursor][1]))


# ── A pagina "+" em movimento ───────────────────────────────────────
# Os componentes de cada pagina entram um depois do outro, em passos nitidos
# (cor cheia, pixels inteiros): os dados digitados, os botoes do painel
# descendo, a capa e as fotos ligando como TV de tubo, as estrelas, o texto
# linha a linha. fx = (relogio, inicio da pagina) (None: parado, tudo no
# lugar, como nos prints). fe.ov: "pt" (quando os componentes comecam; a troca
# de pagina o poe depois do deslize), "slide" = (de, para, hora, rolagem de
# quem sai) e "scroll_t" (a ultima rolagem do texto). Cada vez que uma pagina
# aparece, ela anima de novo.
PAGE_SLIDE = 0.16          # a troca entre as duas paginas
ROW_GAP, ROW_REVEAL, LABEL_FLASH = 0.08, 0.16, 0.06     # dados: um a cada 0,08 s; o valor aparece em 0,16 s
PRESS_GAP = 0.12           # painel: um botao a cada 0,12 s
TV_START, TV_GAP, TV_ON = 0.06, 0.14, 0.34     # capa e fotos: comeca, uma depois da outra, liga em 0,34 s
STAR_GAP, LINE_GAP = 0.11, 0.07
SETTLED = 1e9              # a idade de um componente parado: ja terminou


def fx_age(fx, delay=0.0):
    """Os segundos desde que o componente comecou (SETTLED sem fx)."""
    return SETTLED if not fx else fx[0] - fx[1] - delay


def more_rows(ui, rows, x, y, right, lw, now, small=False, fx=None):
    """Linhas "ROTULO valor" da pagina do jogo (small: o rotulo na fonte
    pequena e a linha mais baixa); o valor que nao cabe vira letreiro.
    fx: cada linha entra depois da outra: o rotulo acende em rosa e o valor
    aparece de 4 em 4 pixels, com um cursor de bloco. Devolve o y de baixo."""
    span = right - x - lw
    n = 0
    for label, value in rows:
        if not value:
            continue
        age = fx_age(fx, 0.05 + n * ROW_GAP)
        n += 1
        if age >= 0:
            color = T.PINK if age < LABEL_FLASH else T.COMMENT
            if T.VERTICAL or small:
                tiny.text(ui, label, color, x, y + 2)
            else:
                W.text(ui, label, color, x, y)
            reveal = clamp01((age - 0.03) / ROW_REVEAL)
            if reveal >= 1:
                marquee(ui, str(value), T.FG, x + lw, y, span, now)
            elif reveal > 0:
                shown = min(span, math.ceil(reveal * min(W.width(str(value).upper()), span) / 4) * 4)
                old = ui.get_clip()
                ui.set_clip(pygame.Rect(x + lw, y - 2, shown, 14).clip(old))
                marquee(ui, str(value), T.FG, x + lw, y, span, now)
                ui.set_clip(old)
                ui.fill(T.FG, (x + lw + shown, y, 4, 8))
        y += 11 if small else 13
    return y


def tv_on(surf, img, x, y, w, h, age):
    """A imagem img, centrada em (x, y, w, h), ligando como uma TV de tubo
    (o inverso do PLAY que desliga a tela): um ponto, uma linha que abre para
    os lados e a imagem que abre para cima e para baixo, em linhas inteiras
    e com um clarao que apaga. age < 0: ainda desligada."""
    if not img or age < 0:
        return
    if age >= TV_ON:
        blit_center(surf, img, x, y, w, h)
        return
    p = age / TV_ON
    iw, ih = img.get_size()
    cx, cy = x + w // 2, y + h // 2
    if p < 0.22:
        surf.fill((255, 255, 255), (cx - 1, cy - 1, 3, 3))
    elif p < 0.52:
        length = max(4, round(iw * out_cubic((p - 0.22) / 0.30) / 4) * 4)
        surf.fill((255, 255, 255), (cx - length // 2, cy - 1, length, 3))
    else:
        q = out_cubic((p - 0.52) / 0.48)
        rows = max(3, round(ih * q))
        squashed = pygame.transform.scale(img, (iw, rows))
        squashed.fill((round(190 * (1 - q) ** 2),) * 3, special_flags=pygame.BLEND_RGB_ADD)
        surf.blit(squashed, (cx - iw // 2, cy - rows // 2))


def tv_border(age, color):
    """A borda da imagem que liga: some ate ela abrir e pisca em branco duas vezes."""
    done = age - TV_ON
    if done < 0:
        return None
    return T.FG if (done < 0.04 or 0.08 <= done < 0.12) else color


def button_panel(fe, g, info):
    """O painel de 6 posicoes com os botoes do jogo onde o Buttons layout os
    poe (o mesmo do painel web); sem o Arcade Database, so os numeros."""
    web = fe.fd.web
    if info:
        return web.button_panel(info)
    try:
        count = min(web.PANEL_SIZE, int(g.get("Buttons") or 0))
    except ValueError:
        count = 0
    if not count:
        return []
    cells = [None] * web.PANEL_SIZE
    for n, pos in zip(range(1, count + 1), web.button_layout(count)):
        cells[pos - 1] = {"button": n, "color": "", "label": ""}
    return cells


def draw_button_panel(ui, cells, x, y, w, fx=None):
    """Os botoes no painel como no guia dos controles: os seis juntos, em
    perspectiva, o do jogo na cor dele e a posicao livre apagada; a funcao
    fora, em cima (a fileira de cima) ou embaixo, com a linha e a seta.
    fx: os botoes descem um por vez, na ordem dos numeros (apagados, brancos
    ao apertar, na cor deles ao subir) e o nome de cada um sai de 3 em 3
    pixels. Devolve a altura."""
    r, step = 8, 21
    ry = round(r * FLAT)
    bx0 = x + (w - 2 * step) // 2
    by0 = y + 22
    order = sorted(c["button"] for c in cells if c)
    for i, cell in enumerate(cells):
        col, row = i % 3, i // 3
        cx = bx0 + col * step
        cy = by0 + row * 22 - (2 if col == 1 else 0)
        color, age = T.LINE, SETTLED
        if cell:
            try:
                color = tuple(pygame.Color(cell["color"].lower()))[:3] if cell["color"] else T.PURPLE
            except ValueError:
                color = T.PURPLE
            age = fx_age(fx, 0.12 + order.index(cell["button"]) * PRESS_GAP)
            if age < 0:
                color = T.LINE
            elif age < 0.04:
                color = (255, 255, 255)
        if cell and 0 <= age < 0.09:
            button3d(ui, cx, cy + 3, r, color, lift=1)       # desce: o topo 3 px, o lado so 1
        else:
            button3d(ui, cx, cy, r, color)
        if not cell or age < 0.09:
            continue
        text = (cell["label"] or str(cell["button"])).upper()
        text = tiny.fit(text, 70)
        tw = tiny.width(text)
        tx = {0: cx + 3 - tw, 1: cx - tw // 2, 2: cx - 3}[col]
        top, bottom = cy - ry - 3, cy + LIFT + ry + 4
        # O nome do meio uma linha mais para fora: nomes longos lado a lado
        # (LIGHT PUNCH, MIDDLE PUNCH) nao se encostam.
        out = 8 if col == 1 else 0
        if row == 0:
            ty, y0, y1, d = by0 - 16 - out, by0 - 9 - out, top, (0, 1)
        else:
            ty, y0, y1, d = bottom + 9 + out, bottom + 7 + out, bottom, (0, -1)
        reveal = clamp01((age - 0.09) / 0.16)
        if reveal >= 1:
            tiny.text(ui, text, T.FG, tx, ty)
        else:
            old = ui.get_clip()
            ui.set_clip(pygame.Rect(tx, ty - 1, min(tw + 1, math.ceil(reveal * tw / 3) * 3), 9).clip(old))
            tiny.text(ui, text, T.FG, tx, ty)
            ui.set_clip(old)
        pygame.draw.line(ui, T.COMMENT, (cx, y0), (cx, y1 - d[1] * 2))
        arrow(ui, cx, y1, d, T.COMMENT, 2)
    return 78


def text_box(fe, ui, box, parts, empty, fx=None, delay=0.2, scroll=None):
    """A caixa de texto rolavel: parts sao (cor, texto); o titulo de uma
    secao vem em rosa. fx: as linhas aparecem uma depois da outra (a partir
    de delay; o titulo da secao pisca em branco ao entrar) e a barra de
    rolagem acende por um instante quando o texto rola. scroll: a rolagem
    de quem esta saindo da tela (sem tocar na de agora)."""
    x, y, w, h = box
    W.block(ui, box, T.BG_DEEP, None)
    pygame.draw.rect(ui, T.LINE, box, 1)
    lines = []
    for color, text in parts or [(T.FG, empty)]:
        for para in text.split("\n"):
            lines.extend((color, line) for line in (W.wrap(para, w - 20) if para.strip() else [""]))
    shown = max(1, (h - 8) // 11 - 1)
    top = min(fe.ov.get("scroll", 0) if scroll is None else scroll, max(0, len(lines) - shown))
    if scroll is None:
        fe.ov["scroll"] = top
    for i, (color, line) in enumerate(lines[top:top + shown]):
        age = fx_age(fx, delay + i * LINE_GAP)
        if age < 0:
            continue
        W.text(ui, line, T.FG if color == T.PINK and age < 0.08 else color, x + 6, y + 5 + i * 11)
    if len(lines) > shown:
        lit = fx and fx[0] - fe.ov.get("scroll_t", -9.0) < 0.25
        W.scrollbar(ui, x + w - 7, y + 4, h - 8, top, shown, len(lines), T.FG if lit else None)


def page_arrow(ui, now, side):
    """A seta que pisca na borda: ha mais para aquele lado."""
    if not blink_on(now):
        return
    cx = WW - 5 if side > 0 else 5
    arrow(ui, cx, HH // 2, (side, 0), T.PINK, 5)


def draw_more(fe, ui, now):
    """A pagina do jogo (o "+") com o movimento de agora: os componentes
    entram um depois do outro (more_page) e a troca de pagina desliza em
    passos de 8 pixels: a que sai vai para um lado e a outra entra pelo
    outro, com o titulo no lugar; os componentes dela so comecam quando ela
    assenta. Parado nos prints (fe.shot) e sem relogio."""
    ov = fe.ov
    page = ov.get("page", 0)
    clock = getattr(fe, "abs_now", None)
    if clock is None or getattr(fe, "shot", None):
        return more_page(fe, ui, now, page, None)
    fx = (clock, ov.get("pt", ov.get("t0", clock)))
    slide = ov.get("slide")
    if not slide or clock - slide[2] >= PAGE_SLIDE:
        return more_page(fe, ui, now, page, fx)
    src, dst, t0, src_scroll = slide
    old, new = pygame.Surface((WW, HH), pygame.SRCALPHA), pygame.Surface((WW, HH), pygame.SRCALPHA)
    more_page(fe, old, now, src, None, scroll=src_scroll, arrows=False)
    more_page(fe, new, now, dst, fx, arrows=False)
    p = (clock - t0) / PAGE_SLIDE
    d = round(WW * out_cubic(p) / 8) * 8
    sign = 1 if dst > src else -1               # +1: o conteudo vai para a esquerda
    ui.blit(new, (0, 0), (0, 0, WW, 31))        # o titulo fica
    clip = ui.get_clip()
    ui.set_clip(pygame.Rect(0, 31, WW, HH - 31).clip(clip))
    ui.blit(old, (-sign * d, 0))
    ui.blit(new, (sign * (WW - d), 0))
    ui.set_clip(clip)
    # A seta de onde veio da um tranco de 3 pixels no sentido do aperto.
    nudge = round(3 * (1 - clamp01(p / 0.6)))
    arrow(ui, (WW - 5 + nudge) if src < dst else (5 - nudge), HH // 2, (1 if src < dst else -1, 0), T.PINK, 5)


def more_page(fe, ui, now, page, fx, scroll=None, arrows=True):
    """Uma pagina do jogo (o "+"): na 1, a capa, os dados, os botoes no painel
    e a descricao; na 2 (a direita), as fotos, mais dados e as secoes do
    arcade-history. fx: ver fx_age; scroll: a rolagem de quem esta saindo."""
    g = fe.ov["game"]
    info = fe.ov.get("info") or {}
    page_frame(ui, fit(fe.fd.short_title(g), page_room()) or "Game")
    y0 = 34
    lw = 34 if T.VERTICAL else 62       # a coluna dos rotulos
    right = SX + SW - 8                 # a direita fica a seta
    description, sections = fe.fd.web.history_parts(info.get("history"))
    if page == 0:
        bw, bh = (60, 82) if T.VERTICAL else (84, 122)
        W.block(ui, (SX, y0, bw, bh), T.BG_DEEP, T.PURPLE)
        cover = fx_age(fx, TV_START)
        tv_on(ui, image(fe, media(fe, g, "box") or media(fe, g, "snap"), bw - 6, bh - 6) or static(fe, bw - 6, bh - 6),
              SX, y0, bw, bh, cover)
        border = tv_border(cover, T.PINK)
        if border:
            pygame.draw.rect(ui, border, (SX, y0, bw, bh), 2)
        x = SX + bw + 10
        y = more_rows(ui, [
            ("YEAR", " ".join(p for p in (info.get("year") or g.get("Year"),
                                          info.get("manufacturer") or g.get("Manufacturer")) if p)),
            ("GENRE", info.get("genre") or g.get("Category")),
            ("PLAYERS", info.get("nplayers") or g.get("Players")),
            ("CONTROL", info.get("input_controls") or g.get("Control"))], x, y0 + 2, right, lw, now, fx=fx)
        cells = button_panel(fe, g, info)
        if cells:
            y += 2 + draw_button_panel(ui, cells, x, y + 2, min(right - x, 180), fx=fx)
        ty = max(y0 + bh, y) + 8
        box = (SX, ty, right - SX, HH - 12 - ty)
        if fe.ov.get("loading"):
            W.block(ui, box, T.BG_DEEP, None)
            W.glow(ui, (box[0] + 2, box[1] + 2, box[2] - 4, box[3] - 4), {"now": now})
            W.centered(ui, "LOOKING IT UP...", T.CYAN, ty + box[3] // 2 - 4)
        else:
            empty = "Not in the Arcade Database." if g["_system"]["arcade"] and not g.get("Platform") else \
                "No information yet. Tab > Scrape this game brings it."
            text_box(fe, ui, box, [(T.FG, description)] if description else [], empty, fx=fx, scroll=scroll)
        if arrows:
            page_arrow(ui, now, 1)
        return
    # Pagina 2: as fotos que o jogo tem, lado a lado.
    pics = [p for p in (media(fe, g, k) for k in ("snap", "marquee", "box", "logo")) if p][:3]
    ph = 44 if T.VERTICAL else 50
    if pics:
        pw = (right - SX - 6 * (len(pics) - 1)) // len(pics)
        for i, path in enumerate(pics):
            px = SX + i * (pw + 6)
            W.block(ui, (px, y0, pw, ph), T.BG_DEEP, None)
            tv_on(ui, image(fe, path, pw - 4, ph - 4), px, y0, pw, ph, fx_age(fx, TV_START + i * TV_GAP))
            pygame.draw.rect(ui, T.LINE, (px, y0, pw, ph), 1)
        y0 += ph + 8
    parent = g.get("CloneOf")
    y = more_rows(ui, [
        ("MAKER", info.get("manufacturer") or g.get("Manufacturer")),
        ("SERIES", info.get("serie") or g.get("Series")),
        ("SCREEN", ", ".join(p for p in (info.get("screen_resolution"), info.get("screen_orientation")) if p)),
        ("STATUS", info.get("status") or g.get("Status")),
        ("LANGUAGE", info.get("languages")),
        ("SET", g["Name"] + (" (clone of %s)" % parent if parent else ""))], SX, y0, right, 40, now, small=True, fx=fx)
    if info.get("rate"):
        tiny.text(ui, "RATING", T.COMMENT, SX, y + 3)
        stars(ui, SX + 40, y, float(info["rate"]), 4, fx=fx)
        y += 11
    parts = []
    for title, body in sections:
        parts += [(T.PINK, title.upper()), (T.FG, body)]
    ty = y + 6
    if HH - 12 - ty >= 30:
        text_box(fe, ui, (SX, ty, right - SX, HH - 12 - ty), parts, "Nothing more about this game.", fx=fx,
                 delay=0.95, scroll=scroll)
    source = (info.get("history_copyright_short") or "").upper()
    if source:
        tiny.text(ui, tiny.fit(source, SW - 20), T.COMMENT, right - 4, HH - 9, right=True)
    if arrows:
        page_arrow(ui, now, -1)


CHEEVO_ROW = 21             # a altura de uma conquista na lista (titulo e descricao)


def draw_cheevos(fe, ui, now):
    """As conquistas do jogo (o trofeu do menu do jogo): quantas feitas, e
    cada uma com a taca (amarela se feita), o titulo, os pontos e a
    descricao; as feitas primeiro. A escolhida fica acesa, e o que nao cabe
    dela corre (marquee); nas outras, o fim sai com "...". """
    g = fe.ov["game"]
    page_frame(ui, fit(fe.fd.short_title(g), page_room()) or "Game")
    y0 = 34
    right = SX + SW
    rows = fe.ov.get("list")
    if fe.ov.get("loading") or not rows:
        box = (SX, y0, SW, HH - 12 - y0)
        W.block(ui, box, T.BG_DEEP, None)
        if fe.ov.get("loading"):
            # (a lista abre so quando chega: aqui, no maximo o relogio)
            W.hourglass(ui, now - fe.ov.get("t0", now))
            return
        if fe.ov.get("error"):
            msg, color = "NO ANSWER FROM RETROACHIEVEMENTS.ORG", T.ORANGE
        else:
            msg, color = "NO ACHIEVEMENTS", T.COMMENT
        tiny.centered(ui, msg, color, SX + SW // 2, y0 + box[3] // 2 - 2)
        return
    done = sum(1 for a in rows if a["earned"])
    points = sum(a["points"] for a in rows if a["earned"])
    trophy_icon(ui, SX + 8, y0 + 4, 1)
    W.text(ui, "%d/%d" % (done, len(rows)), T.YELLOW if done == len(rows) else T.FG, SX + 20, y0 + 1)
    tiny.text(ui, "%d/%d POINTS" % (points, sum(a["points"] for a in rows)), T.COMMENT, right, y0 + 3, right=True)
    top = y0 + 16
    visible = max(1, (HH - 12 - top) // CHEEVO_ROW)
    sel = fe.ov["sel"] % len(rows)
    first = max(0, min(sel - visible // 2, len(rows) - visible))
    for i, a in enumerate(rows[first:first + visible]):
        y = top + i * CHEEVO_ROW
        on = first + i == sel
        if on:
            W.block(ui, (SX, y, SW, CHEEVO_ROW - 2), T.LINE, None)
            pygame.draw.rect(ui, T.PINK, (SX, y, SW, CHEEVO_ROW - 2), 1)
        for j, line in enumerate(TROPHY):
            for k, c in enumerate(line):
                if c == "Y":
                    ui.fill(T.YELLOW if a["earned"] else T.COMMENT, (SX + 4 + k, y + 3 + j, 1, 1))
        pts = "%d" % a["points"]
        tiny.text(ui, pts, T.CYAN if a["earned"] else T.COMMENT, right - 4, y + 3, right=True)
        tx = SX + 15
        tw = right - 10 - tiny.width(pts) - tx
        title_color = T.FG if a["earned"] else T.COMMENT
        desc_color = T.PURPLE if a["earned"] else T.COMMENT
        if on:
            marquee(ui, a["title"], T.PINK, tx, y + 2, tw, now)
            img = pygame.Surface((tiny.width(a["description"]) + 1, 6), pygame.SRCALPHA)
            tiny.text(img, a["description"], T.FG, 0, 0)
            ticker(ui, img, tx, y + 12, right - 4 - tx, now)
        else:
            W.text(ui, fit(a["title"].upper(), tw), title_color, tx, y + 2)
            tiny.text(ui, tiny.fit(a["description"], right - 4 - tx), desc_color, tx, y + 12)
    # Ha mais acima ou abaixo.
    if first > 0:
        pygame.draw.polygon(ui, T.COMMENT, [(right - 2, top - 2), (right - 8, top - 2), (right - 5, top - 5)])
    if first + visible < len(rows):
        bottom = top + visible * CHEEVO_ROW
        pygame.draw.polygon(ui, T.COMMENT, [(right - 2, bottom), (right - 8, bottom), (right - 5, bottom + 3)])


# O menu do filtro (o botao 5, gui/fefilter.py Menu): fe.ov e o view() dele.
# Na lista ele fica a direita, no lugar das informacoes do jogo (FILTER_PW de
# largura, a lista encolhe) ou, em pe, em cima dela; na tela cheia e na grade,
# uma dialog de tres colunas: os criterios, os valores do escolhido e os jogos
# que sobram (em pe, sem os jogos). O mesmo em sdk/pixel/view.js.
FILTER_PW, FILTER_ROW, FILTER_CHIP = 150, 13, 11
FILTER_CHIP_ROWS = 3
FILTER_TOPS = {}         # (a rolagem de cada lista do menu)


def filter_side(fe):
    """O filtro aberto ao lado da lista (e nao numa dialog)."""
    return fe.overlay == "filter" and fe.mode == "list"


def filter_top(key, sel, total, shown):
    """A primeira linha a vista de uma lista do menu, com a escolhida dentro."""
    tops = FILTER_TOPS
    top = max(sel - shown + 1, min(tops.get(key, 0), sel))
    tops[key] = top = max(0, min(top, total - shown))
    return top


def filter_chips(ui, ov, x, y, w):
    """As etiquetas do que esta em uso, que quebram em linhas (ate
    FILTER_CHIP_ROWS, as em volta da escolhida). Devolve onde acabam."""
    lines, cx = [[]], x
    for i, label in enumerate(ov["chips"]):
        label = tiny.fit(label, w - 13)
        cw = tiny.width(label) + 13
        if cx > x and cx + cw > x + w:
            lines.append([])
            cx = x
        lines[-1].append((i, label, cx, cw))
        cx += cw + 2
    if not ov["chips"]:
        return y
    here = next(n for n, line in enumerate(lines) if any(c[0] == ov["chip"] for c in line))
    first = max(0, min(here, len(lines) - FILTER_CHIP_ROWS)) if ov["sel"] < 0 else 0
    for line in lines[first:first + FILTER_CHIP_ROWS]:
        for i, label, cx, cw in line:
            on = ov["sel"] < 0 and i == ov["chip"] and ov["level"] == "rows"
            pygame.draw.rect(ui, T.PINK if on else T.PURPLE, (cx, y, cw, 9))
            tiny.text(ui, label, T.SPACE, cx + 3, y + 2)
            px = cx + cw - 7
            pygame.draw.line(ui, T.SPACE, (px, y + 3), (px + 3, y + 6))
            pygame.draw.line(ui, T.SPACE, (px + 3, y + 3), (px, y + 6))
        y += FILTER_CHIP
    return y


def filter_line(ui, rect, on, now):
    """O fundo da linha escolhida, com a sombra antes da linha de baixo."""
    tile_frame(ui, rect, on, now)
    pygame.draw.rect(ui, T.PINK, rect, 1)


def filter_rows(ov, ui, x, y, w, bottom, now, values=True):
    """Os criterios; values: o valor de cada um a direita, na letra pequena."""
    rows = ov["rows"]
    shown = (bottom - y) // FILTER_ROW
    top = filter_top("rows", max(0, ov["sel"]), len(rows), shown)
    if len(rows) > shown:
        W.scrollbar(ui, x + w - 4, y, shown * FILTER_ROW - 2, top, shown, len(rows))
        w -= 7
    for i in range(top, min(len(rows), top + shown)):
        row, ry, on = rows[i], y + (i - top) * FILTER_ROW, i == ov["sel"]
        if on and ov["level"] == "rows":
            filter_line(ui, (x, ry, w, 11), True, now)
        elif on:
            pygame.draw.rect(ui, T.PINK, (x, ry, w, 11), 1)
        W.text(ui, row["label"], T.FG if on else T.CYAN if row["on"] else T.COMMENT, x + 4, ry + 2)
        if row["id"] != "clear":
            arrow(ui, x + w - 5, ry + 5, (1, 0), T.PINK if on else T.LINE, 3)
        if values and row["value"]:
            room = w - W.width(row["label"]) - 20
            color = T.CYAN if row["on"] else T.COMMENT
            if on and tiny.width(row["value"]) > room:
                ticker(ui, tiny_img(row["value"], color), x + w - 11 - room, ry + 3, room, now)
            else:
                tiny.text(ui, tiny.fit(row["value"], room), color, x + w - 11, ry + 3, right=True)


def filter_values(ov, ui, x, y, w, bottom, now):
    """Os valores do criterio, com quantos jogos cada um deixa. Numa coluna
    estreita, na letra pequena."""
    shown, total, sel = (bottom - y) // FILTER_ROW, ov["total"], ov["vsel"]
    big, active = w >= 130, ov["level"] == "values"
    top = filter_top("values " + ov["title"], sel, total, shown)
    if total > shown:
        W.scrollbar(ui, x + w - 4, y, shown * FILTER_ROW - 2, top, shown, total)
        w -= 7
    for i in range(top, min(total, top + shown)):
        if not 0 <= i - ov["first"] < len(ov["values"]):
            continue
        v, ry, on = ov["values"][i - ov["first"]], y + (i - top) * FILTER_ROW, active and i == sel
        if on:
            filter_line(ui, (x, ry, w, 11), True, now)
        count = "" if v["count"] is None else str(v["count"])
        tiny.text(ui, count, T.YELLOW, x + w - 4, ry + 3, right=True)
        room = w - 12 - tiny.width(count)
        color = T.FG if on else T.CYAN if v["on"] else T.COMMENT
        size, small = (W.width if big else tiny.width)(v["label"]), 2 if big else 3
        if on and size > room:
            ticker(ui, (text_img if big else tiny_img)(v["label"], color), x + 4, ry + small, room, now)
        elif big:
            W.text(ui, fit(v["label"], room), color, x + 4, ry + 2)
        else:
            tiny.text(ui, tiny.fit(v["label"], room), color, x + 4, ry + 3)


def filter_keys(ov, ui, x, y, w, now):
    """O teclado da busca: o texto, as letras e SPACE, DELETE e OK."""
    W.block(ui, (x, y, w, 13), T.SPACE, None)
    pygame.draw.rect(ui, T.PINK, (x, y, w, 13), 1)
    shown = ov["q"]
    while W.width(shown) > w - 16:
        shown = shown[1:]
    W.text(ui, shown, T.FG, x + 4, y + 3)
    if blink_on(now):
        pygame.draw.rect(ui, T.PINK, (x + 5 + W.width(shown), y + 2, 5, 9))
    kw, y = w // 10, y + 18
    x += (w - kw * 10) // 2
    r0, c0 = ov["key"]
    for r, row in enumerate(ov["keys"]):
        for c, ch in enumerate(row):
            on = (r, c) == (r0, c0)
            if on:
                pygame.draw.rect(ui, T.PINK, (x + c * kw, y + r * 14, kw, 12))
            W.text(ui, ch, T.SPACE if on else T.FG, x + c * kw + (kw - 8) // 2, y + r * 14 + 2)
    y += 14 * len(ov["keys"]) + 2
    bw = kw * 10 // 3
    for i, label in enumerate(ov["last"]):
        on, bx = (r0, c0) == (len(ov["keys"]), i), x + i * bw
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (bx, y, bw - 2, 11), 0 if on else 1)
        tiny.text(ui, label, T.SPACE if on else T.GREEN if label == "OK" else T.FG,
                  bx + (bw - 2 - tiny.width(label)) // 2, y + 3)


def filter_count(ui, ov, right, y):
    tiny.text(ui, "%d GAME%s" % (ov["count"], "" if ov["count"] == 1 else "S"), T.GREEN if ov["count"] else T.RED,
              right, y, right=True)


def draw_filter_side(fe, ui, rect, now, ov):
    """O filtro na lista: uma coluna; os valores e o teclado abrem no lugar
    dos criterios."""
    x, y, w, h = rect
    card(ui, rect)
    ui.blit(W.big("FILTER", 1, W.LABEL), (x + 6, y + 5))
    filter_count(ui, ov, x + w - 6, y + 7)
    cy = filter_chips(ui, ov, x + 5, y + 17, w - 10)
    pygame.draw.line(ui, T.LINE, (x + 5, cy + 1), (x + w - 6, cy + 1))
    cy, bottom = cy + 5, y + h - 4
    if ov["level"] == "keys":
        filter_keys(ov, ui, x + 4, cy, w - 8, now)
    elif ov["level"] == "values":
        arrow(ui, x + 9, cy + 4, (-1, 0), T.PINK, 3)
        W.text(ui, ov["title"], T.PINK, x + 16, cy)
        filter_values(ov, ui, x + 4, cy + 12, w - 8, bottom, now)
    else:
        filter_rows(ov, ui, x + 4, cy, w - 8, bottom, now)


def draw_filter(fe, ui, now):
    """O filtro na tela cheia e na grade: a dialog de tres colunas."""
    ov = fe.ov
    pw, ph = min(WW - 12, 440), min(HH - 24, 260)
    px, py = (WW - pw) // 2, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    ui.blit(W.big("FILTER", 1, W.LABEL), (px + 8, py + 6))
    filter_count(ui, ov, px + pw - 8, py + 8)
    y = filter_chips(ui, ov, px + 8, py + 18, pw - 16)
    pygame.draw.line(ui, T.LINE, (px + 6, y + 1), (px + pw - 7, y + 1))
    y, bottom = y + 5, py + ph - 4
    x1, w1 = px + 4, 104
    x2 = x1 + w1 + 5
    rest = px + pw - 4 - x2
    w2 = rest if T.VERTICAL else (rest - 5) // 2 + 4
    filter_rows(ov, ui, x1, y, w1, bottom, now, values=False)
    pygame.draw.line(ui, T.LINE, (x2 - 3, y), (x2 - 3, bottom - 2))
    if ov["level"] == "keys":
        filter_keys(ov, ui, x2, y, w2, now)
    elif "values" in ov:
        filter_values(ov, ui, x2, y, w2, bottom, now)
    elif ov.get("hint"):
        draw_hint(ui, ov["hint"], x2 + 3, y + 3, w2 - 6, now, rows=9)
    if T.VERTICAL:
        return
    x3 = x2 + w2 + 5
    pygame.draw.line(ui, T.LINE, (x3 - 3, y), (x3 - 3, bottom - 2))
    w3 = px + pw - 6 - x3
    for i, title in enumerate(ov.get("games") or ["NO GAMES"]):
        gy = y + 3 + i * 9
        if gy + 5 > bottom:
            break
        tiny.text(ui, tiny.fit(title, w3), T.FG if ov.get("games") else T.COMMENT, x3 + 1, gy)


RIBBON_WIDE = 2.2        # o azulejo com logotipo vai ate 2,2 vezes a altura
# Entre os centros: o do meio no mais largo (2,2 x 56), o vizinho (2,2 x 40),
# o icone do emulador que vaza do canto e um vao de uns 12 pixels.
RIBBON_STEP = 124


# Os sistemas que rodam jogos recompilados (o codigo do processador traduzido
# para nativo, nao emulado): o azulejo da fileira leva a etiqueta RECOMP.
RECOMP_SYSTEMS = {"neogeolauncher", "cps2recomp"}


def recomp_tag(alpha=None):
    """A etiqueta RECOMP: laranja, o texto escuro, 9 px de altura."""
    label = "RECOMP"
    tag = pygame.Surface((tiny.width(label) + 4, 9), pygame.SRCALPHA)
    tag.fill(T.ORANGE)
    pygame.draw.rect(tag, T.BG_DEEP, tag.get_rect(), 1)
    tiny.text(tag, label, T.BG_DEEP, 2, 2)
    if alpha is not None:
        tag.set_alpha(max(alpha, 200))
    return tag


TABS_PAD = 15            # com as abas, a faixa cresce isso e os azulejos descem isso
TABS_GAP = 16            # o espaco fixo de uma aba a outra (o conjunto fica no meio da tela)
TAB_ICON_ON, TAB_ICON_OFF = 190, 90     # a opacidade do icone chapado da aba de agora e a do colorido das outras
# O icone chapado da aba de agora fica vazado nestas cores quando elas estao
# dentro do desenho (os botoes do controle, a tela do computador); as que
# tocam o lado de fora (os gatilhos, os direcionais de baixo) ficam.
TAB_HOLES = {"pad": "MCGRY", "desktop": "D"}
_tab_flat = {}


def tab_flat_icon(name):
    """O icone de uma aba chapado em FG, transparente (TAB_ICON_ON), com os
    buracos de TAB_HOLES; None sem desenho em T.ICONS."""
    if name in _tab_flat:
        return _tab_flat[name]
    rows = T.ICONS.get(name, "").split()
    img = None
    if rows:
        holes = TAB_HOLES.get(name, "")
        h, w = len(rows), max(len(r) for r in rows)

        def at(x, y):
            return rows[y][x] if 0 <= y < h and 0 <= x < len(rows[y]) else "."
        # (o lado de fora: das bordas, passando pelo vazio e pelas cores de buraco)
        out, todo = set(), [(x, y) for x in range(-1, w + 1) for y in (-1, h)] + \
            [(x, y) for y in range(h) for x in (-1, w)]
        while todo:
            x, y = todo.pop()
            if (x, y) in out or not (-1 <= x <= w and -1 <= y <= h):
                continue
            ch = at(x, y)
            if ch != "." and ch not in holes:
                continue
            out.add((x, y))
            todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        img = pygame.Surface((16, 16), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != "." and (ch not in holes or (x, y) in out):
                    img.set_at((x, y), T.FG)
        img.set_alpha(TAB_ICON_ON)
    _tab_flat[name] = img
    return img


class Geom:
    """Onde fica a tira dos sistemas: band_y/band_h (a faixa), pad (quanto os
    azulejos descem pelas abas), strip_y/strip_h (a fileira de baixo: PHYSICAL
    MEDIA ou o DUEL do Matchmaker), row (as distancias dentro dela) e tabs."""
    def __init__(self, band_y, band_h, pad, strip_y, strip_h, row, tabs):
        self.band_y, self.band_h, self.pad = band_y, band_h, pad
        self.strip_y, self.strip_h, self.row, self.tabs = strip_y, strip_h, row, tabs


def has_tabs(fe):
    """A tira tem as abas (ALL, ARCADE, CONSOLES, COMPUTERS): o frontend com
    mais de um tipo de sistema; o Matchmaker, nao."""
    return bool(getattr(fe, "kinds", None))


def ribbon_geom(fe):
    """A geometria da tira. Sem abas, a de antes (70, 104; a fileira em 176).
    Com abas, a faixa tem 119 de altura e centrada; com a fileira de baixo,
    ela sobe ate y=41 e a fileira (8 px mais alta, com mais folga) vai a 168,
    a seta para baixo no vao entre as duas."""
    two = bool(getattr(fe, "devices", None) or getattr(fe, "STRIP_ROW", False))
    if not has_tabs(fe):
        return Geom(70, 104, 0, STRIP_Y, STRIP_H, (3, 11, 3, 9, 10, 3, 10), False)
    band_h = 104 + TABS_PAD
    strip_y, strip_h = 168, 70
    band_y = strip_y - 8 - band_h if two else 62
    # row: titulo, azulejos (midia), nome, estado; azulejo, texto e barra (DUEL)
    return Geom(band_y, band_h, TABS_PAD, strip_y, strip_h, (3, 13, 5, 12, 13, 5, 12), True)


def ribbon_arrow(ui, fe, g):
    """A seta para baixo que pisca na tira (vai a fileira de baixo): com as
    abas, no vao entre a faixa e a fileira; sem elas, dentro da faixa."""
    if g.tabs:
        arrow(ui, WW // 2, g.band_y + g.band_h + 2, (0, 1), T.PINK, 3)
    else:
        arrow(ui, WW // 2, g.band_y + g.band_h - 7, (0, 1), T.PINK, 4)


def draw_tabs(fe, ui, g, now):
    """As abas acima dos azulejos: o icone e o nome de cada uma, a de agora
    acesa e sublinhada; o sublinhado anda ate a aba nova na mola da tira, em
    pixels inteiros. Com o cursor nelas (cima), a de agora fica rosa e a seta
    para cima pisca nela."""
    kinds = fe.kinds
    y = g.band_y + 6
    n = len(kinds)
    focus = getattr(fe, "badge_focus", False)
    widths = [16 + 3 + tiny.width(label) for kind, label, icon in kinds]
    x = (WW - sum(widths) - TABS_GAP * (n - 1)) // 2
    spots = []
    for w in widths:
        spots.append((x, w))
        x += w + TABS_GAP
    i = next((i for i, k in enumerate(kinds) if k[0] == fe.badge), 0)
    x, w = spots[i]
    left = spring(fe, "tab_l", x - 2, fe.abs_now)
    right = spring(fe, "tab_r", x + w + 2, fe.abs_now)
    l, r = round(left), round(right)
    if focus:
        # (o cursor nas abas: um fundo atras da de agora, que anda com o sublinhado)
        ui.fill(T.LINE, (l - 2, y - 3, max(1, r - l) + 4, 21))
    for i, (kind, label, icon) in enumerate(kinds):
        on = kind == fe.badge
        x, w = spots[i]
        # (a de agora: o icone chapado e vazado; as outras, o colorido apagado)
        img = tab_flat_icon(icon) if on else None
        if img is None:
            img = T.icon(icon, 1)
            if img is not None and not on:
                img = img.copy()
                img.set_alpha(TAB_ICON_OFF)
        if img is not None:
            ui.blit(img, (x, y))
        tiny.text(ui, label, (T.PINK if focus else T.YELLOW) if on else T.COMMENT, x + 19, y + 6)
    pygame.draw.rect(ui, T.PINK, (l, y + 18, max(1, r - l), 2 if focus else 1))


def draw_ribbon(fe, ui, now):
    g = ribbon_geom(fe)
    band_y, band_h = g.band_y, g.band_h
    # Com drives de midia fisica, o mesmo recipiente leva as duas fileiras (a
    # dos sistemas e, logo abaixo, a PHYSICAL MEDIA), so com a borda de fora.
    # Um programa feito sobre o frontend pode ter a fileira dele ali
    # (STRIP_ROW e draw_strip_row: o DUEL do Matchmaker).
    two = getattr(fe, "devices", None) or getattr(fe, "STRIP_ROW", False)
    box_h = g.strip_y + g.strip_h - band_y if two else band_h
    W.block(ui, (0, band_y, WW, box_h), T.BG_DEEP, None)
    pygame.draw.line(ui, T.PINK, (0, band_y), (WW, band_y))
    pygame.draw.line(ui, T.PINK, (0, band_y + box_h - 1), (WW, band_y + box_h - 1))
    if g.tabs:
        draw_tabs(fe, ui, g, now)
    else:
        tiny.centered(ui, "GAME LIST", T.COMMENT, WW // 2, band_y + 7)
    band_y += g.pad      # (os azulejos, o nome e o numero descem com as abas)
    n = len(fe.cats)
    # A tira desliza ate a romlist nova: pos corre ate fe.cat_pos (o indice
    # sem dar a volta), e cada quadrado cresce ao passar pelo meio. No meio
    # fica o sistema escolhido na tira (pick passos alem do da lista).
    pick = getattr(fe, "pick", 0)
    pos = spring(fe, "ribbon", getattr(fe, "cat_pos", fe.cat), fe.abs_now)
    base = math.floor(pos)
    tiles = []
    for k in range(-3, 5):
        d = base + k - pos
        if abs(d) > 2.6 or (n < 2 and abs(d) > 0.5):
            continue
        idx = fe.cat + pick + round(base + k - getattr(fe, "cat_pos", fe.cat))
        if 0 <= idx < n:          # (a tira tem pontas: nada antes do primeiro nem depois do ultimo)
            tiles.append((abs(d), d, idx))
    badges = []
    for dist, d, idx in sorted(tiles, reverse=True):
        c = fe.cats[idx]
        # O tamanho segue uma curva lisa da distancia ao meio (56 no meio, 40 a
        # um passo, ~35 a dois), sem quina: o azulejo cresce aos poucos.
        sf = 32 + 24 / (1 + 2 * dist * dist)
        on = dist < 0.5
        # Os azulejos com logotipo sao fluidos: a largura acompanha a proporcao
        # do logotipo (de 1 a RIBBON_WIDE vezes a altura), que ocupa 80% dele.
        src = logo_source(cat_logo(c))
        wf = sf
        if src is not None:
            wf = max(sf, min(RIBBON_WIDE * sf, 0.45 * sf * src.get_width() / src.get_height() / 0.8))
        # As bordas saem do centro em ponto flutuante, cada uma arredondada:
        # o azulejo cresce igual para os dois lados, sem tremer um pixel.
        cx, cy = WW / 2 + d * RIBBON_STEP, band_y + 48
        x, y = round(cx - wf / 2), round(cy - sf / 2)
        w, size = round(cx + wf / 2) - x, round(cy + sf / 2) - y
        tile_frame(ui, (x, y, w, size), on, now)
        # A borda vai do cinza ao rosa conforme chega ao meio.
        lit = max(0.0, 1.0 - dist)
        edge = tuple(round(a + (b - a) * lit) for a, b in zip(T.LINE[:3], T.PINK[:3]))
        pygame.draw.rect(ui, edge, (x, y, w, size), 2 if on else 1)
        name = system_icon(c)
        alpha = round(255 - 145 * min(1.0, dist)) if dist > 0.05 else None
        logo = system_logo(cat_logo(c), round(wf * 0.8), round(sf * 0.8)) if src is not None else None
        if logo is not None:
            # O logotipo escrito do sistema no meio, e o icone do emulador em
            # cima da borda, no canto de baixo a direita, quase vazando.
            if alpha is not None:
                logo = logo.copy()
                logo.set_alpha(alpha)
            ui.blit(logo, (round(cx - logo.get_width() / 2), round(cy - logo.get_height() / 2)))
            badge = T.icon(name, 1) if name else None
            right = x + w - 2
            if badge is not None:
                # Por cima de todos os azulejos (um vizinho nao o cobre).
                if alpha is not None:
                    badge = badge.copy()
                    badge.set_alpha(max(alpha, 200))
                bx = x + w - round(badge.get_width() * 0.65)
                badges.append((badge, (bx, y + size - round(badge.get_height() * 0.65))))
                right = bx - 1
            if c.get("key") in RECOMP_SYSTEMS:
                # A etiqueta no mesmo canto, a esquerda do icone do emulador, sobre a borda de baixo.
                tag = recomp_tag(alpha)
                badges.append((tag, (right - tag.get_width(), y + size - 5)))
            continue
        icon = ribbon_icon(c, name, sf)
        if alpha is not None:
            icon = icon.copy()
            icon.set_alpha(alpha)
        ui.blit(icon, (round(cx - icon.get_width() / 2), round(cy - icon.get_height() / 2)))
        if c.get("key") in RECOMP_SYSTEMS:
            tag = recomp_tag(alpha)
            badges.append((tag, (x + w - 2 - tag.get_width(), y + size - 5)))
    for badge, at in badges:
        ui.blit(badge, at)
    # O nome do sistema ja esta no logotipo do azulejo; so sem logotipo ele vem escrito.
    c = fe.cats[(fe.cat + pick) % n]
    count_y = band_y + 84
    if logo_source(cat_logo(c)) is None:
        label = fit(c["name"], WW - 20)
        ui.blit(W.big(label, 1, W.LABEL), ((WW - W.width(label)) // 2, band_y + 80))
        count_y = band_y + 93
    # O numero de jogos da lista do sistema no meio: o anotado da ultima vez
    # que ela foi lida (fedata.COUNTS, no cache), tambem antes de abri-la.
    counts = getattr(getattr(fe, "lib", None), "counts", None) or {}
    shown = counts.get(c["key"])
    if shown is None and not pick:
        shown = sum(1 for g, _, extra in fe.rows if g is not None and not fe.fd.group_item(extra))
    if shown is not None:
        tiny.centered(ui, "%d GAMES" % shown, T.CYAN, WW // 2, count_y)


# O logotipo escrito de cada sistema (o do Arcadeflow, config/fliperos-syslogo)
# para os azulejos da tira de romlists: feito uma vez por nome, numa thread, e
# guardado em ~/.cache (a fonte e a tabela vem na imagem); sem o sistema na
# tabela, o azulejo fica so com
# o icone, como antes.
def installed_or_repo(env, installed, repo):
    """O caminho de env; sem ele, o instalado, e fora do gabinete (os prints,
    o fe-emulator, os testes, sem o instalado) o do repositorio, em config/
    ao lado desta pasta: o logotipo certo sai em qualquer lugar."""
    path = os.environ.get(env)
    if path:
        return path
    repo = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "config", repo))
    return installed if os.path.exists(installed) or not os.path.exists(repo) else repo


SYSLOGO = installed_or_repo("FLIPEROS_SYSLOGO", "/opt/fliperos/bin/fliperos-syslogo", "fliperos-syslogo")
SYSLOGO_CACHE = os.path.join(os.path.expanduser("~"), ".cache", "fliperos", "syslogo")
SYSLOGO_HEIGHT = 48
_logos = {}          # nome -> surface, None (sem logotipo) ou "..." (sendo feito)
_fitted = {}         # (nome, largura, altura) -> surface no tamanho do azulejo
FITTED_MAX = 400


# O logotipo que a pessoa subiu para um grupo de jogos custom (GRUPO/.logo.png,
# Setup ou painel web) vale no lugar do da fonte: o fliperos-syslogo o desenha
# pelo nome do grupo. Trocar ou tirar o logotipo muda a data do arquivo, e ela
# entra na chave de cada cache (a da memoria e a do disco): o azulejo muda sem
# abrir o frontend de novo.
CUSTOM_ROMS = os.environ.get("FLIPEROS_CUSTOM_DIR") or os.path.join(os.path.expanduser("~"), "roms", "custom")
GROUP_LOGO_TTL = 4.0     # segundos entre uma leitura e outra da data do GRUPO/.logo.png
_group_logo_seen = {}    # nome -> (quando foi lida, a data do arquivo ou 0)


def group_logo_stamp(name):
    """A data (ns) do logotipo do grupo `name`, ou 0 sem ele. Lida de tempos em
    tempos: o azulejo pede o logotipo a cada quadro."""
    now = time.monotonic()
    seen = _group_logo_seen.get(name)
    if seen is None or now - seen[0] > GROUP_LOGO_TTL:
        stamp = 0
        if name and "/" not in name and "\\" not in name and not name.startswith("."):
            try:
                stamp = os.stat(os.path.join(CUSTOM_ROMS, name, ".logo.png")).st_mtime_ns
            except OSError:
                stamp = 0
        _group_logo_seen[name] = seen = (now, stamp)
    return seen[1]


# Um sistema que a fonte do tema nao tem (a Sega Chihiro) tem o logotipo num PNG da imagem
# (config/syslogo/extra/NOME.png, config/fliperos-syslogo): a data dele entra na chave dos
# caches como a do logotipo do grupo, e o PNG feito antes (o do apelido "arcade", sem o do
# sistema) deixa de valer sem apagar nada a mao.
SYSLOGO_DATA = installed_or_repo("FLIPEROS_SYSLOGO_DATA", "/usr/local/share/fliperos/syslogo", "syslogo")
_extra_logo_seen = {}    # nome -> (quando foi lida, a data do PNG extra ou 0)


def extra_logo_stamp(name):
    """A data (ns) do logotipo extra do sistema `name` (SYSLOGO_DATA/extra/NOME.png), ou 0 sem
    ele. Lida de tempos em tempos, como a do grupo: o azulejo a pede a cada quadro."""
    now = time.monotonic()
    seen = _extra_logo_seen.get(name)
    if seen is None or now - seen[0] > GROUP_LOGO_TTL:
        stamp = 0
        slug = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
        if slug:
            try:
                stamp = os.stat(os.path.join(SYSLOGO_DATA, "extra", slug + ".png")).st_mtime_ns
            except OSError:
                stamp = 0
        _extra_logo_seen[name] = seen = (now, stamp)
    return seen[1]


def logo_stamp(name):
    """A data que diferencia o logotipo de name dos feitos antes: o do grupo custom que a pessoa
    subiu (vale no lugar de tudo) ou o do PNG extra do sistema; 0 sem nenhum dos dois."""
    return group_logo_stamp(name) or extra_logo_stamp(name)


def logo_key(name):
    """A chave dos caches do logotipo de name: o nome, e com o logotipo que a
    pessoa subiu para o grupo (ou o PNG extra do sistema), a data dele."""
    stamp = logo_stamp(name)
    return "%s#%d" % (name, stamp) if stamp else name


def logo_file(name, stamp=0):
    """O PNG do logotipo do sistema (branco-Dracula, SYSLOGO_HEIGHT de altura),
    feito pelo fliperos-syslogo na primeira vez; None sem logotipo. stamp: a
    data do logotipo do grupo (os que ficaram para tras saem do disco)."""
    import glob
    import subprocess
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "_"
    base = "%s-%d" % (safe, SYSLOGO_HEIGHT)
    path = os.path.join(SYSLOGO_CACHE, "%s%s.png" % (base, "-%d" % stamp if stamp else ""))
    if os.path.isfile(path):
        return path
    # O temporario termina em .png: o fliperos-syslogo (Pillow) escolhe o
    # formato pela extensao.
    tmp = path[:-len(".png")] + ".tmp.png"
    try:
        os.makedirs(SYSLOGO_CACHE, exist_ok=True)
        # (a copia do repositorio pode vir sem o bit de execucao: o python a roda)
        tool = [SYSLOGO] if os.access(SYSLOGO, os.X_OK) else [sys.executable, SYSLOGO]
        r = subprocess.run(tool + ["png", name, tmp, str(SYSLOGO_HEIGHT), "f8f8f2"],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=20, env=dict(os.environ, FLIPEROS_CUSTOM_DIR=CUSTOM_ROMS,
                                                FLIPEROS_SYSLOGO_DATA=SYSLOGO_DATA))
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0 or not os.path.isfile(tmp):
        return None
    os.replace(tmp, path)
    for old in glob.glob(glob.escape(os.path.join(SYSLOGO_CACHE, base)) + "-*.png"):
        if old != path:
            try:
                os.unlink(old)
            except OSError:
                pass
    return path


def system_logo(name, w, h):
    """O logotipo do sistema dentro de w x h, ou None (ainda sendo feito, ou sem
    logotipo)."""
    got = logo_source(name)
    if got is None:
        return None
    key = (logo_key(name), w, h)
    if key not in _fitted:
        k = min(w / got.get_width(), h / got.get_height())
        size = (max(1, round(got.get_width() * k)), max(1, round(got.get_height() * k)))
        fit_keep(key, pygame.transform.smoothscale(got.convert_alpha() if pygame.display.get_surface() else got, size))
    return _fitted[key]


def fit_keep(key, img):
    """Guarda img em _fitted. Cheio, ele se esvazia antes, e nao depois: o novo
    fica (o zoom da tira passa por dezenas de tamanhos de cada sistema; esvaziar
    depois apagava o que ia ser devolvido, e o KeyError fechava o frontend)."""
    if len(_fitted) >= FITTED_MAX:
        _fitted.clear()
    _fitted[key] = img


def ribbon_icon(cat, name, size):
    """O icone do azulejo sem logotipo para um azulejo de size pixels: o do
    meio (56) no tamanho certo do desenho, e os outros reduzidos suave, pixel a
    pixel, sem o salto de uma escala para a outra."""
    px = min(56, round(size))
    key = ("icon", name or cat["name"][:1].upper(), px)
    if key not in _fitted:
        img = (T.icon(name, 2) if name else None) or W.big(cat["name"][:1].upper(), 3, W.MARQUEE)
        if px < 56:
            k = px / 56
            img = pygame.transform.smoothscale(img.convert_alpha() if pygame.display.get_surface() else img,
                                               (max(1, round(img.get_width() * k)), max(1, round(img.get_height() * k))))
        fit_keep(key, img)
    return _fitted[key]


def logo_source(name):
    """O logotipo do sistema no tamanho em que foi feito (para a proporcao), ou
    None (ainda sendo feito, ou sem logotipo). Na primeira vez, comeca a faze-lo."""
    stamp = logo_stamp(name)
    key = "%s#%d" % (name, stamp) if stamp else name
    got = _logos.get(key)
    if got is None and key not in _logos:
        _logos[key] = "..."

        def work():
            path = logo_file(name, stamp)
            surf = None
            if path:
                try:
                    surf = pygame.image.load(path)
                except (pygame.error, OSError):
                    surf = None
            _logos[key] = surf
        if os.environ.get("SDL_VIDEODRIVER") == "dummy":
            # Sem video (os prints, os testes): um quadro so, o logotipo ja nele.
            work()
            got = _logos[key]
            return got if isinstance(got, pygame.Surface) else None
        import threading
        threading.Thread(target=work, daemon=True).start()
        return None
    return got if isinstance(got, pygame.Surface) else None


_group_icons = {}        # pasta do grupo -> (quando foi lido, nome do icone ou None)
GROUP_ICON_TTL = 4.0     # segundos entre uma leitura e outra do GRUPO/.icon


def group_icon(cat):
    """O desenho que a pessoa escolheu para um grupo de jogos custom (o
    GRUPO/.icon: Setup, painel web), ou None. Lido de tempos em tempos: o
    azulejo o pede a cada quadro."""
    folder = cat.get("folder") or ""
    if not str(cat.get("key", "")).startswith("custom/") or not folder:
        return None
    now = time.monotonic()
    seen = _group_icons.get(folder)
    if seen is None or now - seen[0] > GROUP_ICON_TTL:
        name = None
        try:
            with open(os.path.join(folder, ".icon"), encoding="utf-8") as f:
                name = f.readline().strip()
        except OSError:
            pass
        _group_icons[folder] = seen = (now, name if name and re.fullmatch(r"[a-z0-9-]{1,24}", name) and name in T.ICONS else None)
    return seen[1]


# O emulador de cada sistema, pelas palavras do comando que abre os jogos (o
# nome do programa, sem a pasta): (chave, nome, palavras, ícone). O ícone é o
# PNG de gui/icons; None: o da chave, se houver o arquivo (um emulador novo
# com o seu gui/icons/CHAVE.png aparece sozinho). recomp: os jogos são
# recompilados para código nativo, não emulados (a etiqueta RECOMP).
EMULATORS = (
    ("hbgroovymame", "HBGroovyMAME", ("hbgroovymame",), "groovymame"),
    ("groovymame", "GroovyMAME", ("groovymame",), None),
    ("pcsx2x6", "PCSX2x6", ("pcsx2x6",), None),
    ("pcsx2", "PCSX2", ("pcsx2", "pcsx2-qt"), None),
    ("duckstation", "DuckStation", ("duckstation", "duckstation-qt"), None),
    ("dolphin", "Dolphin", ("dolphin-emu", "dolphin"), None),
    ("keisho", "Keisho", ("keisho", "sm2-emu", "fliperos-model2", "fliperos-model3", "supermodel"), "model2"),
    ("openbor", "OpenBOR", ("openbor", "anybor"), None),
    ("neogeolauncher", "Neo Geo Launcher", ("fliperos-neogeo-launcher", "neogeo-launcher"), None),
    ("cps2recomp", "CPS-2 Recomp", ("fliperos-cps2recomp", "cps2recomp"), None),
    ("copperline", "Copperline", ("fliperos-copperline", "copperline"), None),
    ("amiberry", "Amiberry", ("fliperos-amiberry", "amiberry"), None),
    ("ppsspp", "PPSSPP", ("fliperos-ppsspp", "ppsspp"), None),
    ("xemu", "xemu", ("xemu", "fliperos-chihiro"), None),
    ("odin", "Odin", ("fliperos-odin", "odin"), None),
    ("hypseus", "Hypseus Singe", ("hypseus",), None),
    ("flycast", "Flycast", ("flycast", "fightcade-flycast"), None),
    ("fightcade", "Fightcade", ("fightcade",), None),
    # O FBNeo standalone (a pasta fbneo): o lancador dele, ou o programa.
    ("fbneo", "FinalBurn Neo", ("fliperos-fbneo-ggpo", "fbneo"), None),
    ("retroarch", "RetroArch", ("retroarch",), None),
)
RECOMP_EMULATORS = {"neogeolauncher", "cps2recomp"}
ICONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")


def _icon_file(name):
    return bool(name) and os.path.isfile(os.path.join(ICONS_DIR, name + ".png"))


def emulator_of(cat):
    """O emulador da pasta: {key, name, core (o nucleo do RetroArch, -L
    .../NUCLEO_libretro.so), icon (o PNG de gui/icons, ou None), recomp}, ou
    None (um grupo custom, um programa que o FliperOS nao conhece)."""
    words = (cat.get("exe", "") + " " + cat.get("args", "")).replace('"', " ").replace("'", " ").split()
    names = [os.path.basename(w).lower() for w in words]
    core = None
    for i, w in enumerate(words[:-1]):
        if w == "-L":
            base = os.path.basename(words[i + 1])
            core = base[:-len("_libretro.so")] if base.endswith("_libretro.so") else None
    for key, name, needles, icon in EMULATORS:
        if any(n in needles for n in names):
            icon = icon or key
            # Um emulador conhecido sem PNG proprio (o DuckStation, cuja licenca
            # CC BY-NC-ND nao deixa redistribuir o icone; o Odin, o xemu) fica
            # com o desenho de emulador do Setup, nunca sem icone na faixa.
            return {"key": key, "name": name, "core": core if key == "retroarch" else None,
                    "icon": icon if _icon_file(icon) else "emulators", "recomp": key in RECOMP_EMULATORS}
    # Um programa que a tabela nao tem, com o seu PNG em gui/icons (o nome
    # sem o fliperos- da frente): o icone vem do arquivo.
    for n in names:
        n = n[len("fliperos-"):] if n.startswith("fliperos-") else n
        if _icon_file(n):
            return {"key": n, "name": n, "core": None, "icon": n, "recomp": n in RECOMP_EMULATORS}
    return None


def system_icon(cat):
    """O icone do programa da pasta (os de gui/icons, pelo emulator_of); o de
    um grupo de jogos custom e o que a pessoa escolheu."""
    if cat.get("group"):
        # O ALL tem o icone da aba de agora (o do tipo do grupo).
        import fedata
        kind = cat.get("kind") or "arcade"
        return next((k[2] for k in fedata.KINDS if k[0] == kind), "games")
    if cat.get("key") == "@arcade":
        return "arcade"
    chosen = group_icon(cat)
    if chosen:
        return chosen
    emu = emulator_of(cat)
    return emu["icon"] if emu else None


def eye(ui, cx, cy, c, crossed=False):
    """O olho do Hide this game (riscado: escondido)."""
    pygame.draw.ellipse(ui, c, (cx - 7, cy - 4, 15, 9), 1)
    pygame.draw.circle(ui, c, (cx, cy), 2)
    if crossed:
        pygame.draw.line(ui, c, (cx - 7, cy + 5), (cx + 7, cy - 5), 2)


def option_row(ui, rect, label, on, now):
    """Uma linha do menu do Tab: o azulejo e o rotulo."""
    x, y, w, h = rect
    tile_frame(ui, rect, on, now)
    pygame.draw.rect(ui, T.PINK if on else T.LINE, rect, 2 if on else 1)
    W.text(ui, label, T.FG if on else T.COMMENT, x + 28, y + 4)


GAME_ITEMS = [("CLASSIFY", T.YELLOW), ("RENAME", T.CYAN), ("SCRAPE THIS GAME", T.GREEN),
              ("HIDE THIS GAME", T.PURPLE), ("DELETE THIS GAME", T.RED)]

# As linhas das opcoes do jogo no Tab, na ordem: os GAME_ITEMS (0 a 4) e o
# SIMILAR GAMES (OPT_SIMILAR do fliperos-frontend) depois do SCRAPE.
GAME_ROWS = (0, 1, 2, 19, 3, 4)
SIMILAR_ITEM = ("SIMILAR GAMES", T.CYAN, "THE LIST WITH THE GAMES MOST LIKE THIS ONE. THE FILTER MENU TAKES IT OFF")

# A descricao de cada item do Tab: cinza, na fonte pequena, embaixo do rotulo
# do escolhido (ate duas linhas; a linha cresce). O menu do jogo (B1) nao tem
# (o usuario). As mesmas em sdk/pixel/view.js (o tema HTML); tests/test_themes.py confere.
GAME_HINTS = ["GENRE, PLAYERS, BUTTONS, CONTROL, YEAR, MAKER: THE FILTERS USE THEM",
              "THE NAME THE LIST SHOWS. THE GAME'S FILE STAYS THE SAME",
              "FETCH THE ART, VIDEO AND INFO OF THIS GAME FROM THE INTERNET",
              "TAKE IT OFF THE LIST. HIDDEN GAMES, BELOW, BRINGS IT BACK",
              "ERASE THE GAME'S FILES FROM THE DISK (IT ASKS FIRST)"]
# Um clone de set merged (o arquivo dele e o zip do pai, fe.tab_merged):
# esconder e so o clone; apagar e o zip do pai, com todos os clones. As
# mesmas em sdk/pixel/view.js.
MERGED_ITEMS = {3: "HIDE THIS CLONE", 4: "DELETE PARENT ROM"}
MERGED_HINTS = {3: "TAKE THIS CLONE OFF THE LIST. THE PARENT AND THE OTHER CLONES STAY",
                4: "THIS CLONE IS IN THE PARENT'S ZIP: ERASE THE PARENT ROM AND ALL ITS CLONES (IT ASKS FIRST)"}
FE_HINTS = {"mode": "HOW THE GAMES SHOW: A LIST, FULL SCREEN ART OR A GRID",
            "transition": "THE ANIMATION WHEN LEFT AND RIGHT CHANGE THE SYSTEM",
            "clones": "THE OTHER VERSIONS OF A GAME (REGIONS, SETS, BOOTLEGS) UNDER IT",
            "folders": "GAMES IN SUBFOLDERS SHOW AS FOLDERS THAT THE GREEN BUTTON OPENS",
            "hidden": "THE GAMES YOU HID: PICK ONE TO BRING IT BACK",
            "controls": "WHICH BUTTON DOES WHAT IN THE FRONTEND",
            "sounds": "THE SOUNDS, THE MUSIC AND THE PREVIEW VOLUME",
            "power": "ON: THE POWER BUTTON CLOSES THE GAME. OFF: IT DOES NOTHING IN GAMES",
            "radar": "YOUR BRIDGE TO THE MATCHMAKER: CASUAL MATCHES ONLINE FROM HERE",
            "commercial": "GAMES NEED A COIN: EACH COIN BUYS MINUTES OF PLAY",
            "coin": "HOW MANY MINUTES OF PLAY EACH COIN BUYS",
            "intro": "A VIDEO BEFORE THE FRONTEND OPENS: OFF, AT RANDOM OR ONE OF YOURS"}
HINT_ROW = 7            # cada linha da descricao embaixo do rotulo (a fonte pequena e o espaco)
CARD_HINT = 10          # o que ela soma ao cartao do jogo do Matchmaker (as vagas descem)


def hint_lines(text, w):
    """A descricao quebrada em linhas de ate w pixels (nas palavras)."""
    lines = []
    for word in tiny.upper(text).split():
        if lines and tiny.width(lines[-1] + " " + word) <= w:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def draw_hint(ui, text, x, y, w, now, rows=2, color=None, center=False, shadow=True):
    """A descricao de um item em ate rows linhas da fonte pequena, cinza com
    a sombra escura de 1 pixel (le-se no mosaico da linha escolhida); o que
    sobra vai na ultima, que corre (nada cortado)."""
    if not text:
        return
    if shadow:
        draw_hint(ui, text, x + 1, y + 1, w, now, rows, T.BG_DEEP, center, False)
    color = T.COMMENT if color is None else color
    lines = hint_lines(text, w)
    if len(lines) > rows:
        lines = lines[:rows - 1] + [" ".join(lines[rows - 1:])]
    for i, line in enumerate(lines):
        ly = y + i * HINT_ROW
        if tiny.width(line) > w:
            ticker(ui, tiny_img(line, color), x, ly, w, now)
        elif center:
            tiny.centered(ui, line, color, x + w // 2, ly)
        else:
            tiny.text(ui, line, color, x, ly)


def hint_rows(text, w, rows=2):
    """Quantas linhas a descricao ocupa (ate rows: o resto corre na ultima)."""
    return min(rows, len(hint_lines(text, w))) if text else 0


def option_hint(fe, sel):
    """A descricao da linha escolhida no Tab."""
    if isinstance(sel, tuple):
        f = getattr(fe, "tab_hint", None)
        return f(sel[1]) if f else ""
    if isinstance(sel, int) and 0 <= sel < 5:
        if sel in MERGED_HINTS and getattr(fe, "tab_merged", None):
            return MERGED_HINTS[sel]
        return GAME_HINTS[sel]
    if sel == GAME_ROWS[3]:
        return SIMILAR_ITEM[2]
    if isinstance(sel, int) and 0 <= sel - 5 < len(FE_OPTIONS):
        return FE_HINTS.get(FE_OPTIONS[sel - 5][0], "")
    return ""


def game_option(ui, i, rect, on, now, merged=False):
    """Uma linha das opcoes do jogo: o icone e o rotulo (merged: o clone de
    set merged, MERGED_ITEMS)."""
    label, color = GAME_ITEMS[i] if i < len(GAME_ITEMS) else SIMILAR_ITEM[:2]
    label = MERGED_ITEMS.get(i, label) if merged else label
    option_row(ui, rect, label, on, now)
    ix, iy = rect[0] + 12, rect[1] + 8
    if i == 0:
        pygame.draw.polygon(ui, color, [(ix - 6, iy - 4), (ix + 2, iy - 4), (ix + 6, iy), (ix + 2, iy + 4),
                                        (ix - 6, iy + 4)])
        pygame.draw.circle(ui, T.BG_DEEP, (ix - 3, iy), 1)
    elif i == 1:
        pygame.draw.polygon(ui, color, [(ix - 5, iy + 5), (ix - 5, iy + 2), (ix + 3, iy - 6), (ix + 6, iy - 3),
                                        (ix - 2, iy + 5)])
    elif i == 2:
        ui.fill(color, (ix - 1, iy - 6, 3, 7))
        pygame.draw.polygon(ui, color, [(ix - 5, iy), (ix + 5, iy), (ix, iy + 4)])
        ui.fill(color, (ix - 6, iy + 5, 13, 2))
    elif i == 3:
        eye(ui, ix, iy, color, crossed=True)
    elif i == GAME_ROWS[3]:
        # Duas cartas iguais, uma atras da outra.
        pygame.draw.rect(ui, color, (ix - 6, iy - 6, 9, 9), 1)
        ui.fill(color, (ix - 2, iy - 2, 9, 9))
    else:
        trash(ui, ix, iy - 1, color)


def fe_options(fe):
    """As linhas das opcoes do frontend no Tab (os OPT_* do fliperos-frontend,
    5 em diante): fe.fe_options() (um programa feito sobre o frontend tira as
    que nao valem nele); sem ela, todas, e os minutos por ficha so com o modo
    comercial ligado."""
    f = getattr(fe, "fe_options", None)
    if f:
        return list(f())
    # (o INTRO VIDEO, o ultimo da conta, vem logo abaixo do FRONTEND SOUNDS)
    keys = [k for k, _ in FE_OPTIONS]
    rows = [5 + i for i, k in enumerate(keys) if k != "intro" and (k != "coin" or fe.commercial)]
    rows.insert(rows.index(5 + keys.index("sounds")) + 1, 5 + keys.index("intro"))
    return rows


def draw_options(fe, ui, now):
    """O menu do Tab: as opcoes do jogo e, debaixo delas, as do frontend (as
    linhas 5 em diante do fliperos-frontend, OPT_*), numa lista so que rola com a
    escolhida, com os titulos; o andamento do scrape automatico fica fixo
    embaixo. O cartao tem 200 de altura: cabe inteiro no tubo."""
    g = fe.game()
    pw, ph = min(236, WW - 4), 200
    px, py = (WW - pw) // 2, max(8, (HH - ph) // 2)
    sel = fe.ov["sel"]
    card(ui, (px, py, pw, ph))
    # A lista: (y no conteudo, altura, o que e). Titulo e linha tem cada um a
    # sua altura, e a rolagem e em pixels.
    lines, y = [], 0
    vw = pw - 16

    def label_x(what):
        return 28 if what in GAME_ROWS else 8        # (os do jogo tem o icone antes)

    def hint_w(what):
        return vw - 8 - label_x(what) - 6

    def row_h(what):
        """A altura da linha: a escolhida cresce com a descricao embaixo do rotulo."""
        if what != sel:
            return 17
        return 17 + HINT_ROW * hint_rows(option_hint(fe, what), hint_w(what))

    lines.append((y, 22 if g else 14, "game-title"))
    y += 22 if g else 14
    for i in GAME_ROWS:
        lines.append((y, row_h(i), i))
        y += row_h(i)
    # As secoes de um programa feito sobre o frontend, entre as do jogo e as do
    # frontend: fe.tab_sections() da [(titulo, [chave...])], e cada linha e a
    # tupla ("row", chave), desenhada por fe.draw_tab_row.
    firsts = []                      # a primeira linha de cada parte leva o titulo junto
    for title, keys in (fe.tab_sections() if hasattr(fe, "tab_sections") else []):
        y += 4
        lines.append((y, 14, ("title", title)))
        y += 14
        for n, key in enumerate(keys):
            if n == 0:
                firsts.append(("row", key))
            lines.append((y, row_h(("row", key)), ("row", key)))
            y += row_h(("row", key))
    y += 4
    lines.append((y, 14, "fe-title"))
    y += 14
    shown_opts = fe_options(fe)
    if shown_opts:
        firsts.append(shown_opts[0])
    for opt in shown_opts:
        lines.append((y, row_h(opt), opt))
        y += row_h(opt)
    total = y
    # Os quadros de baixo: o do scrape automatico (onde sempre ficou) e, acima
    # dele, o do baixador de BIOS. Um que acabou sai do menu, e a lista ganha
    # o lugar dele.
    harvest = fe.harvest.visible()
    bios = getattr(fe, "bios", None)
    bios = bios.box() if bios else None
    hy = py + ph - 44
    by = hy - 34 if harvest else hy
    top = by if bios else hy if harvest else py + ph - 4
    # A janela: do alto do cartao ate o primeiro quadro.
    vx, vy = px + 8, py + 8
    vh = top - 4 - vy
    # A escolhida sempre inteira a vista; a primeira de cada parte leva o
    # titulo junto.
    scroll = fe.ov.get("scroll", 0)
    for ly, lh, what in lines:
        if what == sel:
            top = ly
            if sel == 0:
                top = 0
            elif sel in firsts:
                top = ly - 14
            scroll = min(scroll, top)
            scroll = max(scroll, ly + lh - vh)
    scroll = max(0, min(scroll, total - vh))
    # Sem linha cortada: em cima a lista para no comeco de uma linha, e
    # embaixo a que nao cabe inteira nao aparece.
    scroll = fe.ov["scroll"] = min((ly for ly, _, _ in lines if ly >= scroll), default=0)
    shown = max(ly + lh for ly, lh, _ in lines if ly + lh <= scroll + vh) - scroll
    # As linhas deixam 8 pixels a direita para a barra de rolagem.
    right = vx + vw - 14
    ui.set_clip((vx - 2, vy, vw + 4, shown))
    for ly, lh, what in lines:
        sy = vy + ly - scroll
        if sy + lh < vy or sy > vy + vh:
            continue
        if what == "game-title":
            ui.blit(W.big("GAME OPTIONS", 1, W.LABEL), (px + 10, sy))
            if g:
                tiny.text(ui, tiny.fit(g.get("Title") or g["Name"], pw - 20), T.COMMENT, px + 10, sy + 12)
        elif what == "fe-title":
            ui.blit(W.big("FRONTEND OPTIONS", 1, W.LABEL), (px + 10, sy + 2))
        elif isinstance(what, tuple) and what[0] == "title":
            ui.blit(W.big(what[1], 1, W.LABEL), (px + 10, sy + 2))
        elif isinstance(what, tuple):
            fe.draw_tab_row(ui, what[1], (vx, sy, vw - 8, lh - 1), what == sel, right, now)
        elif what in GAME_ROWS:
            game_option(ui, what, (vx, sy, vw - 8, lh - 1), what == sel, now, bool(getattr(fe, "tab_merged", None)))
        else:
            draw_option(fe, ui, what, (vx, sy, vw - 8, lh - 1), what == sel, right, now)
        if what == sel and lh > 17:
            # O que ela faz: cinza, na fonte pequena, embaixo do rotulo.
            draw_hint(ui, option_hint(fe, what), vx + label_x(what), sy + 15, hint_w(what), now,
                      color=T.COMMENT)
    ui.set_clip(None)
    if total > vh:
        W.scrollbar(ui, px + pw - 7, vy, vh, scroll, vh, total)
    if harvest:
        draw_harvest(fe, ui, px + 8, hy, pw - 16)
    if bios:
        draw_bios(ui, px + 8, by, pw - 16, bios)


def chip(ui, right, y, text, lit, on):
    """O valor de uma linha do Tab, encostado a direita: aceso (ON, o modo de
    agora) ou so contornado. Devolve onde comeca."""
    w = tiny.width(text) + 8
    if lit:
        W.block(ui, (right - w, y + 3, w, 10), T.PINK if on else T.PURPLE, None)
    else:
        W.block(ui, (right - w, y + 3, w, 10), T.BG_DEEP, None)
        pygame.draw.rect(ui, T.LINE, (right - w, y + 3, w, 10), 1)
    tiny.text(ui, text, T.SPACE if lit else T.COMMENT, right - w + 4, y + 6)
    return right - w


# As linhas das opcoes do frontend, da 5 em diante (os OPT_* do
# fliperos-frontend, na mesma ordem); os minutos por ficha so com o modo
# comercial ligado.
FE_OPTIONS = [("mode", "VIEW"), ("transition", "TRANSITION"), ("clones", "SHOW CLONES"),
              ("folders", "GROUP BY FOLDER"), ("hidden", "HIDDEN GAMES"), ("controls", "FRONTEND CONTROLS"), ("sounds", "FRONTEND SOUNDS"), ("power", "POWER CLOSES GAME"),
              ("radar", "SONAR"), ("commercial", "COMMERCIAL MODE"), ("coin", "MINUTES PER COIN"),
              ("intro", "INTRO VIDEO")]


def draw_option(fe, ui, opt, rect, on, right, now):
    """Uma linha das opcoes do frontend: o rotulo e o valor dela."""
    x, y, _, _ = rect
    what, label = FE_OPTIONS[opt - 5]
    option_row(ui, rect, "", on, now)
    W.text(ui, label, T.FG if on else T.COMMENT, x + 8, y + 4)
    if what == "mode":
        # O modo: os tres lado a lado, o de agora aceso.
        cx = right
        for mode, label in reversed((("list", "LIST"), ("full", "FULL SCREEN"), ("flow", "GRID"))):
            cx = chip(ui, cx, y, label, fe.mode == mode, on) - 3
    elif what == "transition":
        # A animacao da troca de romlist no modo de agora, entre setas.
        name = TRANSITION_NAMES[transition(fe)]
        cx = chip(ui, right - 10, y, name, True, on)
        if on:
            arrow(ui, cx - 5, y + 8, (-1, 0), T.PINK, 3)
            arrow(ui, right - 4, y + 8, (1, 0), T.PINK, 3)
    elif what == "clones":
        chip(ui, right, y, "ON" if fe.show_clones else "OFF", fe.show_clones, on)
    elif what == "folders":
        folders = getattr(fe, "group_folders", False)
        chip(ui, right, y, "ON" if folders else "OFF", folders, on)
    elif what == "hidden":
        tiny.text(ui, "%d  >" % len(fe.lib.hidden()), T.PINK if on else T.COMMENT, right, y + 6, right=True)
    elif what in ("controls", "sounds"):
        tiny.text(ui, ">", T.PINK if on else T.COMMENT, right, y + 6, right=True)
    elif what == "power":
        chip(ui, right, y, "ON" if fe.power_exit else "OFF", fe.power_exit, on)
    elif what == "intro":
        # Desligado, ao acaso ou o video (gui/feintro.py), entre setas.
        import feintro
        choice = getattr(fe, "intro_video", "off")
        room = right - 10 - (x + 8 + W.width(label) + 16)
        cx = chip(ui, right - 10, y, tiny.fit(feintro.label(choice), max(16, room - 8)), choice != "off", on)
        if on:
            arrow(ui, cx - 5, y + 8, (-1, 0), T.PINK, 3)
            arrow(ui, right - 4, y + 8, (1, 0), T.PINK, 3)
    elif what == "radar":
        lit = getattr(fe, "radar_cfg", None) is True
        chip(ui, right, y, "ON" if lit else "OFF", lit, on)
    elif what == "commercial":
        chip(ui, right, y, "ON" if fe.commercial else "OFF", fe.commercial, on)
    elif what == "coin":
        cx = chip(ui, right - 8, y, "%d" % fe.coin_minutes, True, on)
        if on:
            arrow(ui, cx - 5, y + 8, (-1, 0), T.PINK, 3)
            arrow(ui, right - 3, y + 8, (1, 0), T.PINK, 3)


# ── Tab > Frontend options > Frontend sounds ────────────────────────
# Os seis eventos (os de gui/fesound.py: o mesmo conjunto do Setup > Audio >
# Menu sounds), a trilha, o volume dela e o do video de preview dos jogos.
# Esquerda e direita mudam o volume da linha, o botao 1 abre o seletor de
# arquivos, o 4 toca e o 5 volta ao padrao.
SOUND_ROWS = [("move", "BROWSE"), ("enter", "ENTER"), ("back", "BACK"), ("open", "OPEN GAME"),
              ("close", "CLOSE GAME"), ("alert", "ALERT DIALOG"), ("music", "MUSIC"),
              ("music_volume", "MUSIC VOLUME"), ("music_pause", "PAUSE MUSIC"), ("preview", "PREVIEW VOLUME")]
SOUND_HINTS = {"move": "WHEN THE CURSOR MOVES", "enter": "WHEN YOU GO INTO SOMETHING",
               "back": "WHEN YOU GO BACK", "open": "WHEN A GAME OPENS", "close": "WHEN THE GAME CLOSES",
               "alert": "WHEN AN ALERT OPENS",
               "music": "A FILE, OR A FOLDER AT RANDOM",
               "music_volume": "HOW LOUD THE MUSIC PLAYS",
               "music_pause": "PAUSE IT WHEN A PREVIEW HAS SOUND",
               "preview": "SOUND OF THE GAME PREVIEW"}


def sound_value(fe, key):
    """(o texto, o volume) de uma linha do Frontend sounds; None no que nao tem."""
    fs = fe.fs
    if key in fs.EVENTS:
        return fs.describe(fe.snd.file(key)).upper(), fe.snd.volume(key)
    if key == "music":
        source = fe.snd.music_source()
        if source == "off":
            return "OFF", None
        if not source:
            return "DEFAULT (THE MUSIC FOLDER)", None
        name = os.path.basename(source.rstrip("/"))
        return ("FOLDER " + name if os.path.isdir(source) else name).upper(), None
    if key == "music_volume":
        return None, fe.snd.music_volume()
    if key == "music_pause":
        return None, None
    return None, fe.snd.preview_volume()


def volume_bar(ui, x, y, w, vol, on):
    """O volume: a barra com o que esta cheio em verde, e o numero."""
    ui.fill(T.LINE, (x, y + 5, w, 4))
    ui.fill(T.GREEN if on else T.PURPLE, (x, y + 5, round(w * vol / 100), 4))


def draw_sounds(fe, ui, now):
    pw, ph = min(290, WW - 6), 226
    px, py = (WW - pw) // 2, max(4, (HH - ph) // 2)
    sel = fe.ov["sel"]
    card(ui, (px, py, pw, ph))
    ui.blit(W.big("FRONTEND SOUNDS", 1, W.LABEL), (px + 10, py + 7))
    label_w = 112
    avail = pw - 16 - label_w - 16
    bar_w = max(24, avail * 3 // 10)
    y = py + 21
    for i, (key, label) in enumerate(SOUND_ROWS):
        on = i == sel
        rect = (px + 8, y, pw - 16, 14)
        tile_frame(ui, rect, on, now)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, rect, 2 if on else 1)
        W.text(ui, label, T.FG if on else T.COMMENT, px + 14, y + 3)
        text, vol = sound_value(fe, key)
        vx = px + 8 + label_w + 6
        right = px + pw - 14
        color = T.CYAN if on else T.LINE
        if key == "music_pause":
            paused = fe.snd.music_pause()
            chip(ui, right, y, "ON" if paused else "OFF", paused, on)
            room = 0
        elif vol is not None:
            tiny.text(ui, "%d" % vol, T.FG if on else T.COMMENT, right, y + 6, right=True)
            bx = right - 14 - bar_w
            volume_bar(ui, bx, y, bar_w, vol, on)
            if on:
                arrow(ui, bx - 5, y + 8, (-1, 0), T.PINK, 3)
                arrow(ui, bx + bar_w + 5, y + 8, (1, 0), T.PINK, 3)
            room = bx - 12 - vx
        else:
            room = right - vx
        if text:
            if on:
                ticker(ui, tiny_img(text, color), vx, y + 5, room, now)
            else:
                tiny.text(ui, tiny.fit(text, room), color, vx, y + 6)
        y += 15
    hint = SOUND_HINTS[SOUND_ROWS[sel][0]]
    ticker(ui, text_img(hint, T.YELLOW), px + 12, py + 21 + 15 * len(SOUND_ROWS) + 4, pw - 24, now)
    tiny.centered(ui, "LEFT/RIGHT VOLUME   GREEN CHOOSE FILE", T.COMMENT, px + pw // 2, py + ph - 22)
    tiny.centered(ui, "B4 PLAY   B5 DEFAULT   RED BACK", T.COMMENT, px + pw // 2, py + ph - 14)


def draw_sndpick(fe, ui, now):
    """O seletor de arquivos do Frontend sounds: o padrao e o mudo no alto,
    depois as pastas e os arquivos de som (so os da pasta fliperos-sounds para
    baixo). Na trilha, USE THIS FOLDER toca todas as faixas da pasta, sorteadas."""
    ov = fe.ov
    pw, ph = min(290, WW - 6), 214
    px, py = (WW - pw) // 2, max(4, (HH - ph) // 2)
    card(ui, (px, py, pw, ph))
    music = ov["for"] == "music"
    ui.blit(W.big("CHOOSE THE MUSIC" if music else "CHOOSE A SOUND", 1, W.LABEL), (px + 10, py + 8))
    root = fe.fs.sounds_dir()
    rel = os.path.relpath(ov["dir"], os.path.dirname(root)) if ov["dir"].startswith(root) else ov["dir"]
    ticker(ui, tiny_img(rel.upper().replace(os.sep, "/"), T.CYAN), px + 10, py + 21, pw - 20, now)
    entries, sel = ov["entries"], ov["sel"]
    shown = (ph - 56) // 15
    top = max(0, min(sel - shown // 2, len(entries) - shown))
    for i in range(top, min(len(entries), top + shown)):
        kind, name, _ = entries[i]
        y = py + 32 + (i - top) * 15
        on = i == sel
        tile_frame(ui, (px + 8, y, pw - 16, 14), on, now)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (px + 8, y, pw - 16, 14), 2 if on else 1)
        color = {"default": T.CYAN, "off": T.ORANGE, "use": T.GREEN, "up": T.COMMENT,
                 "dir": T.YELLOW}.get(kind, T.FG if on else T.COMMENT)
        if kind == "dir":
            pygame.draw.rect(ui, T.YELLOW, (px + 14, y + 4, 4, 2))
            pygame.draw.rect(ui, T.YELLOW, (px + 14, y + 5, 11, 6))
        elif kind == "file":
            ui.fill(T.PINK, (px + 20, y + 3, 1, 7))
            ui.fill(T.PINK, (px + 16, y + 8, 5, 3))
            ui.fill(T.PINK, (px + 20, y + 3, 3, 1))
        room = pw - 16 - 28 - 8
        if on:
            ticker(ui, text_img(name.upper(), color), px + 30, y + 3, room, now)
        else:
            W.text(ui, fit(name, room), color if kind != "file" else T.COMMENT, px + 30, y + 3)
    if len(entries) > shown:
        W.scrollbar(ui, px + pw - 6, py + 32, shown * 15 - 1, top, shown, len(entries))
    tiny.centered(ui, "GREEN OPEN/CHOOSE   B4 PLAY   RED CANCEL" if not music else "GREEN OPEN/CHOOSE   RED CANCEL",
                  T.COMMENT, px + pw // 2, py + ph - 10)


# ── A barra da musica ───────────────────────────────────────────────
# Quando uma faixa comeca, uma barra no estilo da das conquistas do
# RetroAchievements (config/fliperos-osd): o aro se desenha em volta do circulo
# com uma nota, a barra sai dele, o nome da faixa corre se nao cabe, e a linha
# verde se esvazia nos MUSIC_SECONDS. Cor cheia e pixel inteiro, como as outras
# animacoes do frontend no tubo (nada de translucido nem de aro fino).
MUSIC_SECONDS, MUSIC_ENTER, MUSIC_LEAVE, MUSIC_RING = 5.0, 0.45, 0.3, 1.1
MUSIC_HOLD_START, MUSIC_HOLD_END = 1.0, 0.7
# O nome que nao cabe corre a MUSIC_SPEED pixels por segundo, e a barra fica o
# tempo que ele leva (ate MUSIC_MAX_SECONDS). Ela ocupa a vaga das
# notificacoes (slot_y): a mesma da barra dos avisos (onlinebar.draw).
MUSIC_SPEED, MUSIC_MAX_SECONDS = 34.0, 16.0
# A barra da musica so entra com a vaga livre (sem janela nem aviso) ha
# SLOT_SETTLE s: o aviso que um botao manda (o SONAR ON do YES da pergunta)
# chega um instante depois da janela fechar, e a barra nao pisca antes dele.
SLOT_SETTLE = 1.0
MUSIC_NOTE = (
    "................", "................", "........KKKK....", "........KKKKK...",
    "........K..KKK..", "........K...KK..", "........K.......", "........K.......",
    "........K.......", "........K.......", "....KKK.K.......", "...KKKKKK.......",
    "...KKKKKK.......", "....KKK.........", "................", "................")
_ring_cache = {}


def ease_out(f):
    f = max(0.0, min(1.0, f))
    return 1 - (1 - f) ** 3


def ring_color(behind):
    """A cor do aro a behind graus atras da cabeca do cometa: branco, rosa,
    roxo e o azul do resto do aro (como a barra das conquistas)."""
    if behind < 15:
        return lerp_color(T.FG, T.PINK, behind / 15)
    if behind < 110:
        return lerp_color(T.PINK, T.PURPLE, (behind - 15) / 95)
    if behind < 230:
        return lerp_color(T.PURPLE, T.COMMENT, (behind - 110) / 120)
    return T.COMMENT


def ring_pixels(r):
    """Os pixels do aro (2,5 de grossura) de um circulo de raio r com o centro
    na origem, com o angulo de cada um."""
    if r not in _ring_cache:
        ring, inner = [], r - 2.5
        for py in range(-r, r):
            for px in range(-r, r):
                d = math.hypot(px + 0.5, py + 0.5)
                if inner <= d < r:
                    ring.append((px, py, math.degrees(math.atan2(py + 0.5, px + 0.5))))
        _ring_cache[r] = ring
    return _ring_cache[r]


def slot_y():
    """O alto da vaga das notificacoes: embaixo, na area segura, onde a barra
    dos avisos fica (onlinebar.draw sem y). A musica e os avisos dividem
    esta vaga, um de cada vez (draw_top)."""
    return HH - min(T.SAFE_Y, HH // 24) - 24


def music_metrics():
    """A geometria da barra: altura, raio do circulo, as margens e a largura do
    texto. A barra comeca e termina onde a dos avisos (onlinebar.draw): dentro
    da area segura da tela, que o tubo corta a borda."""
    h, r = 24, 12
    x0 = min(T.SAFE_X, WW // 20)
    right_full = WW - x0
    cx = x0 + r
    tx = cx + r + 6
    return h, r, right_full, cx, tx, right_full - 6 - tx


def music_right(title):
    """Onde a barra termina de crescer: logo depois do nome (e do "NOW
    PLAYING"), se ele e mais curto que a barra inteira; um nome que nao cabe
    leva a barra ate a margem (e corre)."""
    import onlinebar
    _, _, right_full, _, tx, _ = music_metrics()
    need = max(W.width(title.upper()) + 1, tiny.width("NOW PLAYING")) + 6
    return min(right_full, tx + need + onlinebar.bar_fade(T, WW))


def music_seconds(title):
    """Quanto tempo a barra fica: MUSIC_SECONDS; um nome que nao cabe corre
    (MUSIC_SPEED pixels por segundo) e a barra espera ele chegar ao fim."""
    travel = W.width(title.upper()) + 1 - music_metrics()[5]
    if travel <= 0:
        return MUSIC_SECONDS
    runs = MUSIC_ENTER + MUSIC_HOLD_START + travel / MUSIC_SPEED + MUSIC_HOLD_END
    return min(MUSIC_MAX_SECONDS, max(MUSIC_SECONDS, runs))


def draw_music_bar(ui, title, age, y):
    """A barra de "NOW PLAYING" age segundos depois de aparecer, com o alto em y."""
    seconds = music_seconds(title)
    if age >= seconds + MUSIC_LEAVE:
        return
    import onlinebar
    h, r, _, cx, tx, _ = music_metrics()
    right_full = music_right(title)       # a barra diminui ate caber o nome
    fade = onlinebar.bar_fade(T, WW)      # e acaba no degrade
    aw = right_full - 6 - tx - fade
    cy = y + h // 2
    if age < MUSIC_ENTER:
        sweep, grow = ease_out(age / 0.2), ease_out((age - 0.15) / 0.3)
    elif age >= seconds:
        back = (age - seconds) / MUSIC_LEAVE
        grow, sweep = 1 - ease_out(back / 0.6), 1 - ease_out((back - 0.5) / 0.5)
    else:
        sweep = grow = 1.0
    right = round(cx + (right_full - cx) * grow)
    if right - cx > 2:
        onlinebar.bar_box(pygame, T, ui, (cx, y, right - cx, h), fade)
        old = ui.get_clip()
        ui.set_clip(pygame.Rect(tx, y + 1, max(0, min(aw, right - 2 - tx)), h - 2).clip(old))
        tiny.text(ui, "NOW PLAYING", T.PINK, tx, y + 4)
        img = text_img(title.upper(), T.FG)
        travel = img.get_width() - aw
        offset = 0.0
        if travel > 0:
            # Espera um instante, corre ate o fim e fica nele um instante, tudo dentro do tempo da barra.
            room = seconds - MUSIC_ENTER - MUSIC_HOLD_START - MUSIC_HOLD_END
            speed = max(MUSIC_SPEED, travel / room)
            offset = min(travel, max(0.0, age - MUSIC_ENTER - MUSIC_HOLD_START) * speed)
        ui.blit(img, (tx - round(offset), y + 11))
        left = max(0.0, seconds - age)
        ui.fill(T.LINE, (tx, y + h - 3, max(0, aw), 1))
        ui.fill(T.GREEN, (tx, y + h - 3, max(0, round(aw * left / seconds)), 1))
        ui.set_clip(old)
    if sweep <= 0:
        return
    pygame.draw.circle(ui, T.BG_DEEP, (cx, cy), r)
    head = (-90 + 360 * age / MUSIC_RING) % 360
    for px, py, ang in ring_pixels(r):
        if ((ang + 90) % 360) / 360 > sweep:
            continue
        color = T.PINK if sweep < 1 else ring_color((head - ang) % 360)
        ui.fill(color, (cx + px, cy + py, 1, 1))
    if sweep < 1:
        return
    glint = (age - MUSIC_ENTER) * 40 - 4
    for j, line in enumerate(MUSIC_NOTE):
        for i, c in enumerate(line):
            if c == ".":
                continue
            color = T.FG if abs((i + j) / 2 - glint) < 1.2 else T.PINK
            ui.fill(color, (cx - 8 + i, cy - 8 + j, 1, 1))


def draw_hidden(fe, ui, now):
    """Tab > Hidden games: os jogos escondidos, com a pasta de cada um; o
    botao 1 traz o escolhido de volta."""
    pw, ph = min(236, WW - 4), 224
    px, py = (WW - pw) // 2, max(8, (HH - ph) // 2)
    card(ui, (px, py, pw, ph))
    ui.blit(W.big("HIDDEN GAMES", 1, W.LABEL), (px + 10, py + 8))
    rows, sel = fe.ov["rows"], fe.ov["sel"]
    if not rows:
        tiny.centered(ui, "NO HIDDEN GAMES", T.COMMENT, px + pw // 2, py + ph // 2)
        return
    shown = (ph - 34) // 15
    top = max(0, min(sel - shown // 2, len(rows) - shown))
    for i in range(top, min(len(rows), top + shown)):
        key, name, folder, title = rows[i]
        y = py + 26 + (i - top) * 15
        on = i == sel
        tile_frame(ui, (px + 8, y, pw - 16, 14), on, now)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (px + 8, y, pw - 16, 14), 2 if on else 1)
        eye(ui, px + 19, y + 7, T.PURPLE if on else T.LINE, crossed=True)
        label = tiny.fit(folder.upper(), 70)
        tiny.text(ui, label, T.CYAN if on else T.LINE, px + pw - 14, y + 5, right=True)
        room = pw - 16 - 28 - tiny.width(label) - 10
        if on:
            ticker(ui, text_img(title.upper(), T.FG), px + 30, y + 3, room, now)
        else:
            W.text(ui, fit(title, room), T.COMMENT, px + 30, y + 3)
    if len(rows) > shown:
        W.scrollbar(ui, px + pw - 6, py + 26, shown * 15 - 1, top, shown, len(rows))


# A folga entre as funcoes e a linha do RESET/SAVE (Frontend controls).
BUTTONS_GAP = 3


def draw_controls(fe, ui, now):
    """Tab > Frontend options > Frontend controls: cada funcao com o comando do
    painel, o papel do joypad e a tecla dela (um traco: nenhum), o atalho que
    fecha o jogo (EXIT GAME: os botoes segurados juntos e a tecla), o guia
    (arcade ou joypad), o formato do painel ou o videogame do joypad e o
    RESET, a celula escolhida acesa. Esperando o novo, a celula pisca e a
    dica diz o que fazer."""
    import feinput
    import fepads
    page_frame(ui, "Controls")
    sync = getattr(fe, "sync_guide", None)
    if sync:
        sync()
    follow = getattr(fe, "guide_follow", None)
    ov = fe.ov
    sel, col, wait = ov["sel"], ov["col"], ov.get("wait")
    funcs = feinput.FUNCTIONS
    # O guia e o formato dele primeiro, depois as funcoes (como o
    # fliperos-frontend: CONTROLS_FIRST = 2), o atalho e o RESET/SAVE.
    guide_row, layout_row, first = 0, 1, 2
    # Os atalhos do jogo: EXIT GAME, EMULATOR MENU e OSD MENU (o SHORTCUTS do
    # fliperos-frontend).
    exit_row, menu_row, osd_row = first + len(funcs), first + len(funcs) + 1, first + len(funcs) + 2
    reset_row = osd_row + 1
    joypad = getattr(fe, "guide_kind", "arcade") == "joypad"
    # As colunas do painel, do joypad e da tecla (em pe, mais estreitas).
    pw, jw, kw = (34, 38, 48) if T.VERTICAL is not None else (40, 46, 60)
    kx = SX + SW - kw
    jx = kx - 3 - jw
    padx = jx - 3 - pw
    columns = ((padx, pw), (jx, jw), (kx, kw))
    # As linhas: 11 pixels onde cabem (em pe), senao o que cabe nos 240 com
    # o RESET/SAVE e as duas linhas de dica embaixo.
    y0 = 40
    rh = max(9, min(11, (HH - y0 - BUTTONS_GAP - 19) // (reset_row + 1)))
    count = PANEL_COUNT[panel_layout(fe)]
    for c, (title, (cx, cw)) in enumerate(zip(("PANEL", "JOYPAD", "KEYBOARD"), columns)):
        tiny.centered(ui, title, T.CYAN if col == c else T.COMMENT, cx + cw // 2, 32)
    blink = int(now * 3) % 2

    def label(i, text, draw_icon, color):
        """O comeco da linha i: o fundo (escolhida), o icone e o nome."""
        y = y0 + i * rh
        if i == sel:
            tile_frame(ui, (SX, y, SW, rh - 1), True, now)
        icon = pygame.Surface((14, 14), pygame.SRCALPHA)
        draw_icon(icon, 7, 7, color)
        ui.blit(pygame.transform.smoothscale(icon, (9, 9)), (SX + 4, y + 1))
        W.text(ui, fit(text, padx - SX - 22), T.FG if i == sel else T.COMMENT, SX + 17, y + 1)
        return y

    def cells(i, y, values, dim=(False, False, False), span=False):
        """As tres celulas (painel, joypad e tecla) da linha i; dim apaga o
        valor. Com span, a primeira ocupa o painel e o joypad (o atalho do
        jogo vale nos dois, e "P1 START+P2 START" nao cabe numa)."""
        for c, (cx, cw) in enumerate(columns):
            if span and c == 1:
                continue
            if span and c == 0:
                cw = jx + jw - padx
            value, lit = values[c], i == sel and (c == col or (span and c == 0 and col < 2))
            rect = (cx, y, cw, rh - 1)
            if lit and wait:
                W.block(ui, rect, T.PINK if blink else T.PURPLE, None)
                tiny.centered(ui, "?", T.SPACE, cx + cw // 2, y + 2)
                continue
            W.block(ui, rect, T.PINK if lit else T.BG_DEEP, None)
            pygame.draw.rect(ui, T.PINK if lit else T.LINE, rect, 1)
            shown = tiny.fit(value, cw - 6) if value else "-"
            tiny.centered(ui, shown, T.SPACE if lit else (T.FG if value and not dim[c] else T.LINE),
                          cx + cw // 2, y + 2)

    def wide(i, y, text, arrows=False):
        """Uma celula so, da coluna do painel ate a da tecla."""
        on = i == sel
        rect = (padx, y, kx + kw - padx, rh - 1)
        W.block(ui, rect, T.PINK if on else T.BG_DEEP, None)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, rect, 1)
        tiny.centered(ui, text, T.SPACE if on else T.FG, padx + rect[2] // 2, y + 2)
        if on and arrows:
            arrow(ui, padx + 6, y + 4, (-1, 0), T.SPACE, 3)
            arrow(ui, kx + kw - 7, y + 4, (1, 0), T.SPACE, 3)

    for i, f in enumerate(funcs, first):
        y = label(i, FUNCTION_NAMES[f], FUNCTION_STYLE[f][1], FUNCTION_STYLE[f][0])
        b = fe.input.binds[f]
        # Um botao que o formato do painel nao tem fica apagado.
        missing = bool(b["pad"]) and b["pad"][0] == "b" and int(b["pad"][1:]) > count
        cells(i, y, (feinput.pad_name(b["pad"]), feinput.joy_name(b.get("joy")),
                     feinput.key_name(fe.pg, b["key"])), (missing, False, False))
    # O atalho que fecha o jogo e o que abre o menu do emulador: os botoes
    # segurados juntos (de um jogador, ou "P1 START+P2 START") e a tecla.
    y = label(exit_row, "EXIT GAME", exit_icon, T.RED)
    combo = "+".join(feinput.combo_names(fe.exit_combo))
    cells(exit_row, y, (combo, None, fe.exit_key[0] if fe.exit_key else None), span=True)
    y = label(menu_row, "EMULATOR MENU", options_icon, T.PURPLE)
    combo = "+".join(feinput.combo_names(getattr(fe, "menu_combo", [])))
    key = getattr(fe, "menu_key", None)
    cells(menu_row, y, (combo, None, key[0] if key else None), span=True)
    # O do menu na tela do FliperOS (o osd_combo e o osd_key do fliperos.conf).
    y = label(osd_row, "OSD MENU", osd_icon, T.CYAN)
    combo = "+".join(feinput.combo_names(getattr(fe, "osd_combo", [])))
    key = getattr(fe, "osd_key", None)
    cells(osd_row, y, (combo, None, key[0] if key else None), span=True)
    # O guia: o do controle do player 1 (AUTO), o painel de arcade ou um joypad
    # (esquerda e direita trocam).
    mode = getattr(fe, "guide_mode", "arcade")
    y = label(guide_row, "GUIDE", view_icon, T.CYAN)
    wide(guide_row, y, "AUTO: FOLLOWS PLAYER 1" if mode == "auto" else "JOYPAD" if joypad else "ARCADE PANEL",
         arrows=True)
    # O formato do painel ou o videogame do joypad (em AUTO, o do player 1: sem setas).
    y = label(layout_row, "JOYPAD LAYOUT" if joypad else "PANEL LAYOUT", view_icon, T.YELLOW)
    if joypad:
        name = dict((k, n) for k, n, _ in fepads.PADS).get(getattr(fe, "joypad_layout", ""), fepads.PADS[0][1])
    else:
        name = dict(PANEL_LAYOUTS)[panel_layout(fe)]
    wide(layout_row, y, name, arrows=not follow)
    # A ultima linha: RESET e SAVE lado a lado (a coluna escolhe), afastados
    # das funcoes e um do outro, mais altos que as linhas de cima.
    y = y0 + reset_row * rh + BUTTONS_GAP
    gap = max(8, SW // 14)
    half = (SW - 3 * gap) // 2
    bh = rh + 2
    for c, (text, draw_icon, color) in enumerate((("RESET", reset_icon, T.ORANGE), ("SAVE", save_icon, T.GREEN))):
        lit = sel == reset_row and c == min(col, 1)
        rect = (SX + gap + c * (half + gap), y, half, bh)
        W.block(ui, rect, T.PINK if lit else T.BG_DEEP, None)
        pygame.draw.rect(ui, T.PINK if lit else (color if c else T.LINE), rect, 2 if lit else 1)
        icon = pygame.Surface((14, 14), pygame.SRCALPHA)
        draw_icon(icon, 7, 7, T.SPACE if lit else color)
        tx = rect[0] + (half - W.width(text) - 14) // 2
        ui.blit(pygame.transform.smoothscale(icon, (9, 9)), (tx, y + 2))
        W.text(ui, text, T.SPACE if lit else T.FG, tx + 14, y + 2)
    if wait == "pad":
        tips = ("PRESS A PANEL CONTROL - THE SAME ONE AGAIN: NONE", "ESC: CANCEL")
    elif wait == "joy":
        tips = ("PRESS A JOYPAD BUTTON - THE SAME ONE AGAIN: NONE", "ESC: CANCEL")
    elif wait == "key":
        tips = ("PRESS A KEY - THE SAME KEY OR DELETE: NONE", "BACK ON THE PANEL: CANCEL")
    elif sel == exit_row:
        tips = ("SELECT: HOLD THE BUTTONS / PRESS THE KEY   DELETE: OFF",
                "IN A GAME THEY CLOSE IT (THE BUTTONS HELD 1 S)")
    elif sel == menu_row:
        tips = ("SELECT: HOLD THE BUTTONS / PRESS THE KEY   DELETE: OFF",
                "IN A GAME THEY OPEN THE EMULATOR'S MENU (HELD 1 S)")
    elif sel == osd_row:
        tips = ("SELECT: HOLD THE BUTTONS / PRESS THE KEY   DELETE: OFF",
                "IN A GAME THEY OPEN THE FliperOS OSD MENU (HELD 1 S)")
    elif sel == guide_row:
        tips = ("LEFT/RIGHT: AUTO, THE ARCADE PANEL OR A JOYPAD",
                "AUTO: THE GUIDE FOLLOWS THE PLAYER 1 CONTROLLER" if mode == "auto" else "THE GUIDE DRAWS ITS BUTTONS")
    elif sel == layout_row and follow:
        tips = ("THE LAYOUT OF THE PLAYER 1 CONTROLLER", "CHANGE IT IN SETUP > JOYSTICKS > CONTROLLERS")
    elif sel == layout_row and joypad:
        tips = ("LEFT/RIGHT: THE VIDEOGAME OF THE JOYPAD", "THE GUIDE DRAWS ITS BUTTONS")
    elif sel == layout_row:
        tips = ("LEFT/RIGHT: THE SHAPE OF THE PANEL", "THE GUIDE DRAWS ONLY THE BUTTONS IT HAS")
    elif sel == reset_row and col == 1:
        tips = ("SELECT: SAVE AND LEAVE", "EACH CHANGE ALREADY WORKS   LEFT: RESET")
    elif sel == reset_row:
        tips = ("SELECT: THE FUNCTIONS GO BACK TO THE DEFAULTS", "THE GAME SHORTCUTS AND THE LAYOUT STAY")
    else:
        tips = ("SELECT: CHANGE   DELETE: NONE   LEFT/RIGHT: COLUMN",
                "A BUTTON IN USE SWAPS WITH THE OLD ONE   BACK: DONE")
    y = y0 + (reset_row + 1) * rh + BUTTONS_GAP + 2
    tiny.centered(ui, tips[0], T.YELLOW if wait else T.COMMENT, WW // 2, y + 3)
    tiny.centered(ui, tips[1], T.COMMENT, WW // 2, y + 10)


def draw_bios(ui, x, y, w, box):
    """O baixador de BIOS (febios.py): o que esta baixando e a barra, ou o que
    nao deu certo. Do mesmo tamanho e jeito do quadro do scrape."""
    right, color, pct, info = box
    pygame.draw.rect(ui, T.LINE, (x, y, w, 31), 1)
    W.text(ui, "BIOS DOWNLOAD", T.COMMENT, x + 8, y + 3)
    tiny.text(ui, right, getattr(T, color.upper()), x + w - 8, y + 5, right=True)
    bx, by, bw = x + 8, y + 13, w - 16
    if pct is not None:
        W.block(ui, (bx, by, bw, 6), T.BG_DEEP, None)
        if pct:
            ui.fill(T.PINK, (bx, by, round(bw * pct / 100), 6))
        pygame.draw.rect(ui, T.LINE, (bx, by, bw, 6), 1)
    tiny.text(ui, tiny.fit(info.upper(), bw), T.COMMENT, bx, y + 22)


def draw_harvest(fe, ui, x, y, w):
    """O scrape automatico (feharvest.py): a barra dos jogos que ja tem os
    dados, quantos faltam e o andamento dos torrents de logos e videos."""
    h = fe.harvest
    packs = h.pack_line()
    pygame.draw.rect(ui, T.LINE, (x, y, w, 39 if packs else 31), 1)
    # Os pacotes de logos e videos por torrent (ou um a um, os de .zip).
    if packs:
        tiny.text(ui, tiny.fit(packs, w - 16), T.YELLOW, x + 8, y + 31)
    W.text(ui, "AUTO SCRAPE", T.COMMENT, x + 8, y + 3)
    if not h.scanned:
        tiny.text(ui, "COUNTING THE GAMES...", T.COMMENT, x + w - 8, y + 5, right=True)
        return
    done = h.total - h.left
    if h.left:
        text = "%d GAMES LEFT" % h.left
    else:
        text = "ALL %d GAMES DONE" % h.total
    tiny.text(ui, text, T.CYAN if h.left else T.GREEN, x + w - 8, y + 5, right=True)
    bx, by, bw = x + 8, y + 13, w - 16
    W.block(ui, (bx, by, bw, 6), T.BG_DEEP, None)
    fill = round(bw * done / h.total) if h.total else bw
    if fill:
        ui.fill(T.GREEN if not h.left else T.PINK, (bx, by, fill, 6))
    pygame.draw.rect(ui, T.LINE, (bx, by, bw, 6), 1)
    info = "%d OF %d HAVE THEIR DATA" % (done, h.total)
    if h.current is not None:
        info = "NOW: " + fe.fd.short_title(h.current)
    if h.paused:
        info = "PAUSED: A GAME IS OPEN"
    tiny.text(ui, tiny.fit(info.upper(), bw), T.COMMENT, bx, y + 22)


LABELS = {"Category": "GENRE", "Players": "PLAYERS", "Buttons": "BUTTONS", "Control": "CONTROL", "Year": "YEAR",
          "Manufacturer": "MAKER", "Rotation": "ROTATION", "Series": "SERIES"}


def draw_classify(fe, ui, now):
    g = fe.ov["game"]
    page_frame(ui, "Classify")
    tiny.centered(ui, tiny.fit(g.get("Title") or g["Name"], SW), T.COMMENT, WW // 2, 32)
    y0 = 42
    fields = fe.ov["fields"]
    for i, (field, values, k) in enumerate(fields):
        y = y0 + i * 20
        on = i == fe.ov["sel"]
        tile_frame(ui, (SX, y, SW, 17), on, now)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (SX, y, SW, 17), 2 if on else 1)
        W.text(ui, LABELS.get(field, field.upper()), T.YELLOW if on else T.COMMENT, SX + 8, y + 5)
        value = values[k] if values else "-"
        vx = SX + 92
        if on and values:
            pygame.draw.polygon(ui, T.PINK, [(vx - 8, y + 8), (vx - 3, y + 4), (vx - 3, y + 12)])
        W.text(ui, fit(value, SX + SW - vx - 14), T.FG, vx, y + 5)
        if on and values:
            ax = vx + W.width(fit(value, SX + SW - vx - 14)) + 4
            pygame.draw.polygon(ui, T.PINK, [(ax + 5, y + 8), (ax, y + 4), (ax, y + 12)])
    y = y0 + len(fields) * 20 + 2
    on = fe.ov["sel"] == len(fields)
    W.button(ui, "SAVE", WW // 2, y, on, w=90)
    tiny.centered(ui, "SAVED WITH THE GAME'S INFO - THE FILTERS USE IT", T.GREEN, WW // 2, y + 24)


def draw_rename(fe, ui, now):
    # Um pedido com "title" e "note" (o apelido do Matchmaker) diz o titulo
    # dele e a linha de ajuda no lugar do nome original do jogo.
    page_frame(ui, fe.ov.get("title") or "Rename")
    g = fe.game()
    value = fe.ov["value"]
    W.block(ui, (SX, 36, SW, 22), T.BG_DEEP, T.PURPLE)
    pygame.draw.rect(ui, T.PINK, (SX, 36, SW, 22), 2)
    shown = value.upper()
    while W.width(shown) > SW - 24:
        shown = shown[1:]
    w = W.text(ui, shown, T.FG, SX + 8, 43)
    pygame.draw.rect(ui, T.PINK, (SX + 9 + w, 42, 7, 10))
    note = fe.ov.get("note")
    if note is not None:
        tiny.text(ui, tiny.fit(note, SW), T.COMMENT, SX, 62)
        if fe.ov.get("max"):
            count = "%d/%d" % (len(value), fe.ov["max"])
            tiny.text(ui, count, T.PINK if len(value) >= fe.ov["max"] else T.COMMENT, SX + SW, 62, right=True)
    else:
        tiny.text(ui, tiny.fit("ORIGINAL: " + (g.get("Title") or g["Name"]), SW), T.COMMENT, SX, 62)
    keys = fe.KEYS
    kw, kh = min(28, (SW + 4) // 10), 22   # (em pe, as teclas encolhem)
    kx0 = (WW - 10 * kw) // 2
    r0, c0 = fe.ov["key"]
    for r, row in enumerate(keys):
        for c, ch in enumerate(row):
            x, y = kx0 + c * kw, 74 + r * (kh + 3)
            on = (r, c) == (r0, c0)
            tile_frame(ui, (x, y, kw - 3, kh), on, now)
            pygame.draw.rect(ui, T.PINK if on else T.LINE, (x, y, kw - 3, kh), 2 if on else 1)
            W.text(ui, ch, T.FG if on else T.COMMENT, x + (kw - 3 - W.width(ch)) // 2 + 1, y + 7)
    y = 74 + 4 * (kh + 3)
    k = kw / 28
    for i, (label, wd, xo) in enumerate((("SPACE", round(92 * k), 0), ("DELETE", round(72 * k), round(98 * k)),
                                         ("SAVE", round(72 * k), round(176 * k)))):
        x = kx0 + xo
        on = (r0, c0) == (4, i)
        tile_frame(ui, (x, y, wd, kh), on, now)
        pygame.draw.rect(ui, T.PINK if on else (T.GREEN if label == "SAVE" else T.LINE), (x, y, wd, kh),
                         2 if on else 1)
        W.text(ui, label, T.FG if on else (T.GREEN if label == "SAVE" else T.COMMENT),
               x + (wd - W.width(label)) // 2, y + 7)


def trash(ui, cx, cy, c):
    ui.fill(c, (cx - 6, cy - 6, 13, 2))
    ui.fill(c, (cx - 2, cy - 8, 5, 2))
    pygame.draw.polygon(ui, c, [(cx - 5, cy - 3), (cx + 5, cy - 3), (cx + 4, cy + 7), (cx - 4, cy + 7)])
    for dx in (-2, 0, 2):
        ui.fill(T.BG_DEEP, (cx + dx, cy - 1, 1, 6))


def draw_delete(fe, ui, now):
    """A pergunta antes de apagar o jogo, com os arquivos que saem."""
    import os
    g = fe.ov["game"]
    files = fe.ov["files"]
    pw, ph = min(248, WW - 6), 98
    px, py = (WW - pw) // 2, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    # (o clone de set merged apaga o pai: ov "clone", o clone escolhido)
    W.centered(ui, "DELETE THE PARENT ROM?" if fe.ov.get("clone") else "DELETE THIS GAME?", T.RED, py + 10)
    title = g.get("Title") or g["Name"]
    if fe.ov.get("clone"):
        title += " AND ALL ITS CLONES"
    tiny.centered(ui, tiny.fit(title, pw - 16), T.FG, WW // 2, py + 24)
    names = ", ".join(os.path.basename(f) + ("/" if os.path.isdir(f) else "") for f in files)
    tiny.centered(ui, tiny.fit(names, pw - 16), T.COMMENT, WW // 2, py + 34)
    tiny.centered(ui, "THE FILES CANNOT BE BROUGHT BACK", T.ORANGE, WW // 2, py + 44)
    W.button(ui, "YES", WW // 2 - 50, py + 60, fe.ov["sel"] == 0, w=88, icon="ok")
    W.button(ui, "NO", WW // 2 + 50, py + 60, fe.ov["sel"] == 1, w=88, icon="cancel")


def draw_emuask(fe, ui, now):
    """O emulador (ou o core do RetroArch) do jogo nao esta instalado: a pergunta antes de
    baixar e instalar."""
    g = fe.ov.get("game") or {}
    pw, ph = min(248, WW - 6), 98
    px, py = (WW - pw) // 2, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    W.centered(ui, fe.ov.get("title") or "INSTALL THE EMULATOR?", T.YELLOW, py + 10)
    tiny.centered(ui, tiny.fit(fe.ov["label"], pw - 16), T.FG, WW // 2, py + 24)
    title = g.get("Title") or g.get("Name") or ""
    tiny.centered(ui, tiny.fit(("TO PLAY " + title) if title else "TO PLAY THIS GAME", pw - 16), T.COMMENT,
                  WW // 2, py + 34)
    tiny.centered(ui, "IT IS DOWNLOADED FROM THE INTERNET", T.ORANGE, WW // 2, py + 44)
    W.button(ui, "YES", WW // 2 - 50, py + 60, fe.ov["sel"] == 0, w=88, icon="ok")
    W.button(ui, "NO", WW // 2 + 50, py + 60, fe.ov["sel"] == 1, w=88, icon="cancel")


GAMEFAIL_ROWS = 17         # as linhas do log por pagina no LOG (o fliperos-frontend rola por elas)


def tiny_img(s, color):
    """O texto da fonte pequena numa surface (para o ticker)."""
    s = tiny.upper(s)
    surf = pygame.Surface((tiny.width(s) + 1, 7), pygame.SRCALPHA)
    tiny.text(surf, s, color, 0, 0)
    return surf


def draw_qr(ui, rows, x, y, px, quiet=2):
    """O QR code (as linhas do qrencode, "1" e o modulo escuro) em branco e
    preto, com a margem; devolve o lado."""
    side = (len(rows) + 2 * quiet) * px
    ui.fill((255, 255, 255), (x, y, side, side))
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c == "1":
                ui.fill((0, 0, 0), (x + (i + quiet) * px, y + (j + quiet) * px, px, px))
    return side


def draw_gamefail(fe, ui, now):
    """O jogo nao abriu (gui/fefail.py): o que aconteceu e o que tentar em
    palavras simples, o QR code do log no painel web, OK e LOG. Na pagina
    LOG, o fim do log (ja quebrado nas linhas da tela), as linhas de erro em
    vermelho."""
    ov = fe.ov
    f = ov["fail"]
    if ov.get("page") == "log":
        px, py, pw, ph = 6, 6, WW - 12, HH - 12
        card(ui, (px, py, pw, ph))
        W.text(ui, "THE LOG", T.YELLOW, px + 8, py + 8)
        tiny.text(ui, (f.get("log") or "") + ".LOG", T.COMMENT, px + pw - 8, py + 10, right=True)
        rows = f.get("tail") or []
        top = ov.get("top", 0)
        for i, line in enumerate(rows[top:top + GAMEFAIL_ROWS]):
            bad = "ERROR" in line.upper() or (f.get("line") and f["line"][:40] in line)
            tiny.text(ui, line, T.RED if bad else T.FG, px + 8, py + 26 + 9 * i)
        if len(rows) > GAMEFAIL_ROWS:
            W.scrollbar(ui, px + pw - 6, py + 24, 9 * GAMEFAIL_ROWS, top, GAMEFAIL_ROWS, len(rows))
        if not rows:
            tiny.centered(ui, "THE LOG IS EMPTY", T.COMMENT, WW // 2, py + 60)
        W.button(ui, "BACK", WW // 2, py + ph - 28, True, w=88, icon="cancel")
        return
    # Numa tela estreita (em pe) o cartao cabe nela, o titulo quebra em duas
    # linhas e o QR code (ou o aviso sem rede) vai embaixo dos textos.
    rows = f.get("qr") or []
    side = (len(rows) + 4) * 2 if rows else 66
    pw = min(268, WW - 8)
    narrow = pw < 268
    heads = ["OOPS! THE GAME DID NOT OPEN"]
    if W.width(heads[0]) > pw - 16:
        heads = ["OOPS!", "THE GAME DID NOT OPEN"]
    dh = 14 * (len(heads) - 1)
    below = (side + 14 if rows else 12) if narrow else 0
    ph = 152 + dh + below
    px, py = (WW - pw) // 2, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    for i, head in enumerate(heads):
        W.centered(ui, head, T.YELLOW, py + 9 + 14 * i)
    ticker(ui, text_img(tiny.upper(f.get("title") or ""), T.FG), px + 10, py + 23 + dh, pw - 20, now)
    if narrow:
        right = px + (pw - side) // 2
        tw = pw - 24
        qy = py + 98 + dh
    else:
        right = px + pw - 12 - side
        tw = right - 8 - (px + 12)
        qy = py + 38 + dh
    y = py + 40 + dh
    tiny.text(ui, "WHAT HAPPENED", T.PINK, px + 12, y)
    ticker(ui, tiny_img(f.get("what") or "", T.FG), px + 12, y + 10, tw, now)
    tiny.text(ui, "WHAT TO TRY", T.PINK, px + 12, y + 26)
    for i, line in enumerate((f.get("try") or [])[:2]):
        ticker(ui, tiny_img(line, T.FG), px + 12, y + 36 + 9 * i, tw, now)
    if rows:
        draw_qr(ui, rows, right, qy, 2)
        tiny.centered(ui, "THE LOG", T.YELLOW, right + side // 2, qy + 4 + side)
    elif narrow:
        tiny.centered(ui, "NO NETWORK: PRESS LOG", T.COMMENT, WW // 2, qy)
    else:
        # Sem rede (ou sem o qrencode): o log so aqui, no LOG.
        tiny.centered(ui, "NO NETWORK:", T.COMMENT, right + side // 2, py + 58 + dh)
        tiny.centered(ui, "PRESS LOG", T.COMMENT, right + side // 2, py + 67 + dh)
    W.button(ui, "OK", WW // 2 - 50, py + ph - 26, ov.get("sel", 0) == 0, w=88, icon="ok")
    W.button(ui, "LOG", WW // 2 + 50, py + ph - 26, ov.get("sel", 0) == 1, w=88, icon="info")


def draw_capture(fe, ui, now):
    """A escolha do atalho que fecha o jogo ou abre o menu do emulador (ov
    "which"): a tecla (a proxima apertada) ou os comandos segurados juntos,
    de um jogador ou de varios, com o tempo que falta."""
    import feinput
    pw, ph = min(250, WW - 6), 110
    px, py = (WW - pw) // 2, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    mono = time.monotonic()
    does = {"menu": "OPENS THE EMULATOR'S MENU", "osd": "OPENS THE OSD MENU"}.get(fe.ov.get("which"),
                                                                                  "CLOSES THE GAME")
    if fe.overlay == "exitkey":
        W.centered(ui, "PRESS THE KEY", T.FG, py + 10)
        tiny.centered(ui, "ON THE KEYBOARD THAT " + does, T.COMMENT, WW // 2, py + 24)
        # Uma tecla desenhada, piscando.
        kx, ky = WW // 2 - 16, py + 36
        W.block(ui, (kx, ky, 32, 28), T.BG_DEEP, None)
        pygame.draw.rect(ui, T.PINK if int(now * 2) % 2 else T.PURPLE, (kx, ky, 32, 28), 2)
        pygame.draw.rect(ui, T.LINE, (kx + 3, ky + 3, 26, 18), 1)
        W.text(ui, "?", T.YELLOW, kx + 12, ky + 8)
        tiny.centered(ui, "BACK ON THE PANEL: CANCEL", T.COMMENT, WW // 2, py + 72)
    else:
        W.centered(ui, "HOLD THE BUTTONS", T.FG, py + 10)
        tiny.centered(ui, "2 OR MORE TOGETHER FOR 1 S - ANY PLAYERS", T.COMMENT, WW // 2, py + 24)
        held = fe.ov.get("held")
        names = "+".join(feinput.combo_names(feinput.combo_from(held))) if held else ""
        W.centered(ui, fit(names, pw - 12) if names else "...", T.YELLOW, py + 40)
        # A barra de quanto ja foi segurado.
        bx, bw = px + 30, pw - 60
        W.block(ui, (bx, py + 56, bw, 8), T.BG_DEEP, None)
        if held:
            fill = min(1.0, (mono - fe.ov.get("at", mono)) / 1.0)
            ui.fill(T.GREEN, (bx, py + 56, round(bw * fill), 8))
        pygame.draw.rect(ui, T.LINE, (bx, py + 56, bw, 8), 1)
        tiny.centered(ui, "HELD 1 SECOND IN A GAME, THEY " + does.replace("S ", " ", 1), T.COMMENT, WW // 2, py + 72)
    wait = max(0, 8 - (mono - fe.ov.get("since", mono)))
    tiny.centered(ui, "NOTHING PRESSED: KEEPS AS IT WAS IN %d S" % math.ceil(wait), T.ORANGE, WW // 2, py + 90)


def draw_exit(fe, ui, now):
    pw, ph = 220, 74
    px, py = (WW - pw) // 2, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    # (um programa feito sobre o frontend diz a pergunta dele em EXIT_QUESTION)
    W.centered(ui, getattr(fe, "EXIT_QUESTION", "BACK TO THE FliperOS MENU?"), T.FG, py + 12)
    W.button(ui, "YES", WW // 2 - 50, py + 40, fe.ov["sel"] == 0, w=88, icon="ok")
    W.button(ui, "NO", WW // 2 + 50, py + 40, fe.ov["sel"] == 1, w=88, icon="cancel")


# A pergunta do SONAR (o radar online: o nome para o jogador e sonar, o
# usuario), a ponte do frontend para o Matchmaker, em frases inteiras (a fonte
# pequena: ate 53 letras por linha); "" e uma linha em branco. \x01 e a
# estrelinha amarela dos favoritos (TINY_STAR, 2 letras) e \x02 as luvas do
# Matchmaker (TINY_GLOVES, 13x5: 3 letras e meia); \x03START\x03
# e o nome de um botao, desenhado como um (tiny_key).
TINY_STAR = ("..Y..", "YYYYY", ".YYY.", ".Y.Y.", "Y...Y")
# As luvas do Matchmaker (as do icone dele: a vermelha e a azul, os punhos
# brancos para fora) na altura da fonte pequena; cores do T.ICON_COLORS.
TINY_GLOVES = ("..RRR...BBB..", "FRRRRR.BBBBBF", "FRRRRR.BBBBBF", "FRRRRR.BBBBBF", "..RRR...BBB..")
RADAR_TITLE = "TURN ON THE SONAR?"
RADAR_ASK = ("THE SONAR IS YOUR BRIDGE TO THE MATCHMAKER: A QUICK,",
             "CASUAL MATCH ONLINE WITHOUT LEAVING THE FRONTEND.",
             "WHILE YOU PLAY, THE \x02MATCHMAKER SHOWS WHICH GAME",
             "YOU ARE IN, AND OTHER PLAYERS CAN ASK TO JOIN YOU.",
             "",
             "WHEN SOMEONE OPENS A MATCH IN ONE OF YOUR \x01FAVOURITE",
             "GAMES (THE SAME AS THE MATCHMAKER'S), A NOTICE POPS",
             "UP: HOLD \x03START\x03 FOR 3 SECONDS AND THE MATCHMAKER",
             "TAKES YOU INTO IT.",
             "",
             "WANT MORE? DUELS WITH A SCOREBOARD, OPEN PARTIES AND",
             "THE LOBBY ARE IN THE MATCHMAKER ITSELF.",
             "",
             "TURN IT OFF ANYTIME: TAB > SONAR, OR THE OSD MENU.")


def tiny_key(ui, label, x, y):
    """O nome de um botao na fonte pequena como uma tecla: o tampo claro com
    os cantos cortados, a borda de baixo mais escura (o botao em relevo) e o
    nome escuro. y e o alto do texto da linha; devolve a largura."""
    w, top, h = tiny.width(label) + 6, y - 2, 9
    ui.fill(T.FG, (x + 1, top, w - 2, h - 1))
    ui.fill(T.FG, (x, top + 1, w, h - 3))
    ui.fill(T.COMMENT, (x + 1, top + h - 1, w - 2, 1))      # a borda de baixo
    ui.fill(T.COMMENT, (x, top + h - 2, 1, 1))
    ui.fill(T.COMMENT, (x + w - 1, top + h - 2, 1, 1))
    tiny.text(ui, label, T.BG_DEEP, x + 3, y)
    return w


def tiny_line(ui, line, color, x, y):
    """Uma linha da fonte pequena; \\x01 vira a estrelinha amarela
    (TINY_STAR) e \\x02 as luvas do Matchmaker, cada um com 1 pixel de folga."""
    for part in re.split("(\x01|\x02|\x03[^\x03]*\x03)", line):
        if part.startswith("\x03"):
            x += tiny_key(ui, part.strip("\x03"), x + 1, y) + 3
        elif part in ("\x01", "\x02"):
            art = TINY_STAR if part == "\x01" else TINY_GLOVES
            for r, row in enumerate(art):
                for c, ch in enumerate(row):
                    if ch != ".":
                        ui.fill(T.ICON_COLORS[ch], (x + c, y + r, 1, 1))
            x += len(art[0]) + 3
        elif part:
            x += tiny.text(ui, part, color, x, y) + 1


def draw_radarask(fe, ui, now):
    """A pergunta do SONAR (o radar online; depois do guia dos controles, com rede)."""
    import onlinebar
    pw, ph = 236, 32 + 9 * len(RADAR_ASK) + 34
    px, py = (WW - pw) // 2, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    onlinebar.radar(pygame, ui, px + 18, py + 17, 9, (now - fe.start) * 2 * 3.14159 / onlinebar.RADAR_PERIOD)
    W.text(ui, RADAR_TITLE, T.FG, px + 32, py + 12)
    for i, line in enumerate(RADAR_ASK):
        tiny_line(ui, line, T.COMMENT, px + 12, py + 32 + 9 * i)
    # O par sim/nao do Matchmaker (o visto e o X; o mmview.yes_no).
    W.button(ui, "YES", WW // 2 - 50, py + ph - 24, fe.ov.get("sel", 0) == 0, w=88, icon="ok")
    W.button(ui, "NO", WW // 2 + 50, py + ph - 24, fe.ov.get("sel", 0) == 1, w=88, icon="cancel")


# Os icones chapados do aviso da rede, os do Matchmaker (mmview._retry,
# _back, _close: o frontend nao carrega nada do online), e as cores dele.
def _net_flat(ui, name, cx, cy, c, k):
    leaf = pygame.Surface((16 * k, 16 * k), pygame.SRCALPHA)
    o = 8 * k
    if name == "retry":
        r, w = 5 * k, 2 * k
        pygame.draw.circle(leaf, c, (o, o), r, w)
        pygame.draw.polygon(leaf, (0, 0, 0, 0), [(o, o), (o, 0), (o + 8 * k, 0), (o + 8 * k, o - k)])
        tip = o + r - w // 2
        pygame.draw.polygon(leaf, c, [(tip - 3 * k, o - k), (tip + 3 * k, o - k), (tip, o - 5 * k)])
    elif name == "back":
        pygame.draw.polygon(leaf, c, [(o - 6 * k, o), (o - k, o - 5 * k), (o - k, o + 5 * k)])
        leaf.fill(c, (o - k, o - 2 * k, 7 * k, 4 * k))
    else:
        pygame.draw.line(leaf, c, (o - 4 * k, o - 4 * k), (o + 4 * k, o + 4 * k), 3 * k)
        pygame.draw.line(leaf, c, (o - 4 * k, o + 4 * k), (o + 4 * k, o - 4 * k), 3 * k)
    ui.blit(leaf, (cx - leaf.get_width() // 2, cy - leaf.get_height() // 2))


NET_GLOBE_DIM = (0x3C, 0x6E, 0x50)
NET_COLORS = (T.CYAN, T.PINK)


def draw_netcheck(fe, ui, now):
    """O aviso da rede (gui/fenet.py), o mesmo do Matchmaker sem internet:
    conferindo, o globo aceso e CONNECTING; falhou, o globo apagado com o X, o
    titulo grande, o motivo e os azulejos TRY AGAIN e BACK."""
    st = fe.ov["p"].state()
    if st["checking"]:
        pw, ph = 200, 76
        px, py = (WW - pw) // 2, (HH - ph) // 2
        card(ui, (px, py, pw, ph))
        globe_icon(ui, WW // 2, py + 22, 14, True)
        dots = int(now * 3) % 4
        label = "CONNECTING" + "." * dots + " " * (3 - dots)
        W.text(ui, label, T.CYAN, (WW - W.width(label)) // 2, py + 44)
        tiny.centered(ui, tiny.fit(st["what"], pw - 12), T.COMMENT, WW // 2, py + ph - 12)
        return
    w, h = 240, 190
    x0, y0 = (WW - w) // 2, 24
    W.block(ui, (x0, y0, w, h), T.BG_DEEP, T.PURPLE)
    pygame.draw.rect(ui, T.PINK, (x0, y0, w, h), 1)
    gx, gy = WW // 2, y0 + 25
    globe_icon(ui, gx, gy, 13, False, NET_GLOBE_DIM)
    W.block(ui, (gx + 6, gy + 3, 13, 13), T.BG_DEEP, None)
    _net_flat(ui, "close", gx + 12, gy + 9, T.RED, 1)
    big = W.big(st["title"], 2, [T.ORANGE, T.ORANGE, T.YELLOW])
    shadow = W.big(st["title"], 2, [T.PURPLE])
    bx = (WW - big.get_width()) // 2
    ui.blit(shadow, (bx + 1, y0 + 47))
    ui.blit(big, (bx, y0 + 46))
    y = y0 + 70
    for ln in st["lines"]:
        W.text(ui, ln, T.ORANGE, (WW - W.width(ln)) // 2, y)
        y += 12
    y += 4
    for ln in st["hint"]:
        W.text(ui, ln, T.COMMENT, (WW - W.width(ln)) // 2, y)
        y += 12
    size, gap = 44, 10
    tx, ty = (WW - (2 * size + gap)) // 2, y0 + h - size - 22
    for i, name in enumerate(("retry", "back")):
        x = tx + i * (size + gap)
        on = st["sel"] == i
        tile_frame(ui, (x, ty, size, size), on, now)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (x, ty, size, size), 2 if on else 1)
        _net_flat(ui, name, x + size // 2, ty + size // 2, NET_COLORS[i] if on else T.COMMENT, 2)
    label = st["choices"][st["sel"]]
    W.text(ui, label, T.YELLOW, (WW - W.width(label)) // 2, ty + size + 6)


def draw_onlinepick(fe, ui, now):
    """O ONLINE num jogo com placar versus: PARTY (as luvas, quem chegar) ou
    DUEL (o FT, nas setas de cima e de baixo; 0 e o jogo livre). Os dois
    abrem o Matchmaker ja jogando, na espera. (O frontend fica sem o codigo
    do online: o FT e as setas sao desenhados aqui.)"""
    import feradar
    ov = fe.ov
    sel, n = ov.get("sel", 0), ov.get("n", 5)
    pw, ph = 236, 132
    px, py = (WW - pw) // 2, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    W.centered(ui, "PLAY ONLINE", T.FG, py + 8)
    size, gap = 64, 20
    x0 = WW // 2 - size - gap // 2
    ty = py + 32
    for i in (0, 1):
        x = x0 + i * (size + gap)
        on = sel == i
        tile_frame(ui, (x, ty, size, size), on, now)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (x, ty, size, size), 2 if on else 1)
        cx = x + size // 2
        if i == 0:
            popup_icon(ui, "link", cx, ty + 22, on, False, True, now if on else None)    # (os controles do PARTY PLAY)
            W.text(ui, "PARTY", T.FG if on else T.COMMENT, cx - W.width("PARTY") // 2, ty + size - 18)
            continue
        if on:
            ui.set_clip((x + 2, ty + 2, size - 4, 26))      # (o estouro nao passa do FT embaixo)
            gloves_bump(ui, cx, ty + 15, now)
            ui.set_clip(None)
        else:
            gloves_icon(ui, cx, ty + 15, "off")
        label = "FREE" if n == 0 else "FT%d" % n
        W.text(ui, label, T.YELLOW if on else T.COMMENT, cx - W.width(label) // 2, ty + 30)
        if on:
            # As setas do FT: a de cima aumenta, a de baixo diminui (apagada no limite).
            ft_arrows(ui, cx, ty, size, n < feradar.FT_STEPS[-1], n > feradar.FT_STEPS[0], now)
        W.text(ui, "DUEL", T.FG if on else T.COMMENT, cx - W.width("DUEL") // 2, ty + size - 18)
    hint = ("ANYONE CAN JOIN. YOU PLAY WHILE YOU WAIT" if sel == 0 else
            "FREE PLAY, NO END. UP AND DOWN: FT" if n == 0 else "FIRST TO %d WINS. UP AND DOWN: FT" % n)
    tiny.centered(ui, tiny.fit(hint, pw - 12), T.COMMENT, WW // 2, py + ph - 12)


def draw_radar_notice(fe, ui, spec, now):
    """O aviso do radar no frontend: a mesma barra da OSD no jogo."""
    import onlinebar
    global _RADAR_STAR
    if _RADAR_STAR is None:
        try:
            _RADAR_STAR = pygame.image.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons",
                                                         "matchmaker", "fav_12.png"))
        except (pygame.error, OSError):
            _RADAR_STAR = False
    onlinebar.draw(pygame, T, ui, spec, now, T.font(), star=_RADAR_STAR or None)


_RADAR_STAR = None


def draw_storage(fe, ui, now):
    """O disco novo (gui/festorage.py): a pergunta SIM/NAO se vira o armazenamento, o
    Setup ligando as pastas ("work"), o resultado ("done") e, depois do NAO
    ("later"), o texto de onde mudar quando a pessoa quiser."""
    import festorage
    ov = fe.ov
    stage, offer = ov["stage"], ov["offer"]
    pw, ph = min(290, WW - 6), 124
    px, py = (WW - pw) // 2, (HH - ph) // 2
    cx = WW // 2
    card(ui, (px, py, pw, ph))
    disk = "%s - %s - %s" % (offer["label"], offer["fs"], festorage.human(offer["total"]))
    where = festorage.WHERE
    batocera = festorage.kind_of(offer) == "batocera"

    def logo(title):
        # O logo do Batocera (gui/icons/batocera.png) ao lado do titulo: o disco e um Batocera filesystem.
        emu_icon(ui, cx - W.width(title) // 2 - 14, py + 14, "batocera")

    if stage == "ask" and batocera:
        # Um disco com um Batocera filesystem (lib/batocera.sh): usa as roms
        # (um sistema por console, com o core padrao) e as pastas irmas.
        n = offer.get("consoles", "0")
        logo("BATOCERA FILESYSTEM")
        W.centered(ui, "BATOCERA FILESYSTEM", T.YELLOW, py + 10)
        tiny.centered(ui, tiny.fit(disk, pw - 16), T.FG, cx, py + 26)
        tiny.centered(ui, "USE ITS ROMS, BIOS, SAVES AND ART?", T.COMMENT, cx, py + 40)
        tiny.centered(ui, ("%s CONSOLES, EACH WITH A CORE YOU CAN CHANGE" % n) if n not in ("0", "1")
                      else "EACH CONSOLE GETS A CORE YOU CAN CHANGE", T.COMMENT, cx, py + 48)
        tiny.centered(ui, "NOTHING IS COPIED OR DELETED. A FEW NEW", T.ORANGE, cx, py + 62)
        tiny.centered(ui, "FOLDERS ARE ADDED FOR FliperOS SYSTEMS", T.ORANGE, cx, py + 70)
        W.button(ui, "YES", cx - 50, py + 90, ov["sel"] == 0, w=88, icon="ok")
        W.button(ui, "NO", cx + 50, py + 90, ov["sel"] == 1, w=88, icon="cancel")
    elif stage == "ask":
        W.centered(ui, "NEW DISK", T.YELLOW, py + 10)
        tiny.centered(ui, tiny.fit(disk, pw - 16), T.FG, cx, py + 26)
        tiny.centered(ui, "USE IT FOR THE ROMS, BIOS, ART, SAVES", T.COMMENT, cx, py + 40)
        tiny.centered(ui, "AND DOWNLOADS OF FliperOS?", T.COMMENT, cx, py + 48)
        tiny.centered(ui, "NOTHING IS DELETED: THE FOLDERS YOU HAVE NOW", T.ORANGE, cx, py + 62)
        tiny.centered(ui, "STAY IN YOUR HOME AS OLD-ROMS, OLD-BIOS...", T.ORANGE, cx, py + 70)
        W.button(ui, "YES", cx - 50, py + 90, ov["sel"] == 0, w=88, icon="ok")
        W.button(ui, "NO", cx + 50, py + 90, ov["sel"] == 1, w=88, icon="cancel")
    elif stage == "work":
        W.centered(ui, "SETTING UP" + "." * (int(now * 3) % 4), T.FG, py + 38)
        tiny.centered(ui, tiny.fit(disk, pw - 16), T.COMMENT, cx, py + 58)
        tiny.centered(ui, "PLEASE WAIT", T.COMMENT, cx, py + 72)
    elif stage == "done":
        ok, lines = ov["result"]
        if ok and batocera:
            logo("BATOCERA IN USE")
            W.centered(ui, "BATOCERA IN USE", T.GREEN, py + 10)
            tiny.centered(ui, tiny.fit(disk, pw - 16), T.FG, cx, py + 26)
            tiny.centered(ui, "ITS CONSOLES, BIOS, SAVES AND ART", T.COMMENT, cx, py + 40)
            tiny.centered(ui, "ARE NOW USED BY FliperOS", T.COMMENT, cx, py + 48)
            tiny.centered(ui, "THE FOLDERS OF BEFORE STAY IN YOUR HOME", T.ORANGE, cx, py + 62)
            tiny.centered(ui, "THE CORES: " + festorage.WHERE_FULL, T.COMMENT, cx, py + 76)
        elif ok:
            W.centered(ui, "DISK IN USE", T.GREEN, py + 10)
            tiny.centered(ui, tiny.fit(disk, pw - 16), T.FG, cx, py + 26)
            tiny.centered(ui, "ROMS, BIOS, ART, SAVES AND DOWNLOADS", T.COMMENT, cx, py + 40)
            tiny.centered(ui, "NOW GO TO THIS DISK", T.COMMENT, cx, py + 48)
            tiny.centered(ui, "THE FOLDERS OF BEFORE STAY IN YOUR HOME", T.ORANGE, cx, py + 62)
            tiny.centered(ui, "TO CHANGE IT: " + festorage.WHERE_FULL, T.COMMENT, cx, py + 76)
        else:
            W.centered(ui, "COULD NOT USE IT", T.RED, py + 10)
            tiny.centered(ui, tiny.fit(disk, pw - 16), T.FG, cx, py + 26)
            tiny.centered(ui, tiny.fit(lines[0] if lines else "DETAILS IN THE SETUP LOG", pw - 16), T.ORANGE, cx,
                          py + 44)
            tiny.centered(ui, "TRY AGAIN IN " + festorage.WHERE_FULL, T.COMMENT, cx, py + 62)
        W.button(ui, "OK", cx, py + 90, True)
    else:
        W.centered(ui, "ALL RIGHT", T.FG, py + 10)
        tiny.centered(ui, tiny.fit(disk, pw - 16), T.COMMENT, cx, py + 26)
        tiny.centered(ui, "THE DISK STAYS AS IT IS. IF YOU CHANGE", T.COMMENT, cx, py + 40)
        tiny.centered(ui, "YOUR MIND, YOU CAN USE IT LATER IN:", T.COMMENT, cx, py + 48)
        W.centered(ui, where[0], T.YELLOW, py + 62)
        tiny.centered(ui, where[1], T.COMMENT, cx, py + 76)
        W.button(ui, "OK", cx, py + 90, True)


def draw_letter(ui, letter):
    size = 80
    x, y = (WW - size) // 2, (HH - size) // 2 + 6
    W.block(ui, (x, y, size - 2, size - 2), T.BG_DEEP, T.PURPLE)
    pygame.draw.rect(ui, T.PINK, (x, y, size - 2, size - 2), 2)
    big = W.big(letter, 7, W.MARQUEE)
    shadow = W.big(letter, 7, (0x40, 0x20, 0x70))
    lx, ly = x + (size - 2 - big.get_width()) // 2, y + (size - 2 - big.get_height()) // 2 + 2
    ui.blit(shadow, (lx + 3, ly + 3))
    ui.blit(big, (lx, ly))


def bell_icon(ui, cx, cy, c):
    """O sininho de 12x12 com o centro em (cx, cy)."""
    pygame.draw.rect(ui, c, (cx - 1, cy - 6, 2, 2))
    pygame.draw.polygon(ui, c, [(cx - 3, cy - 4), (cx + 2, cy - 4), (cx + 4, cy + 1), (cx + 5, cy + 3),
                                (cx - 6, cy + 3), (cx - 5, cy + 1)])
    pygame.draw.rect(ui, c, (cx - 2, cy + 4, 3, 2))
    pygame.draw.line(ui, T.BG_DEEP, (cx - 2, cy - 3), (cx - 3, cy + 1))


# ── A midia fisica (gui/femedia.py) ────────────────────────────────
# A fileira PHYSICAL MEDIA debaixo da tira de romlists (um azulejo por
# drive de CD/DVD e o OSCR), o aviso enquanto o disco e lido, o cartao do
# disco (PLAY, EMULATOR, RIP TO FOLDER), a lista do emulador e dos cores, a
# barra do rip e a tela do boot pela midia sem disco.

SILVER = (0xC8, 0xCC, 0xD8)
DISC_TILT = 0.36           # a altura do disco deitado, em fracao da largura
STRIP_Y, STRIP_H = 176, 62  # a fileira, logo abaixo da tira (70 + 104 + 2)


def disc(ui, cx, cy, r, on=True, spin=0.0):
    """O disco visto de frente: prata, o brilho de arco-iris (que gira) e o furo."""
    pygame.draw.circle(ui, SILVER if on else T.COMMENT, (cx, cy), r)
    if r >= 6:
        rect = pygame.Rect(cx - r + 2, cy - r + 2, 2 * r - 4, 2 * r - 4)
        for k, color in enumerate((T.PURPLE, T.CYAN, T.PINK, T.YELLOW)):
            a = spin + k * math.pi / 2
            pygame.draw.arc(ui, color if on else T.LINE, rect, a, a + 0.55, max(1, r // 4))
    pygame.draw.circle(ui, T.LINE, (cx, cy), max(2, round(r * 0.36)))
    pygame.draw.circle(ui, T.BG_DEEP, (cx, cy), max(1, round(r * 0.18)))
    pygame.draw.circle(ui, T.LINE, (cx, cy), r, 1)


def drive_icon(ui, cx, cy, s, on, has_disc, spin=0.0):
    """O drive do azulejo: a frente com a gaveta e o disco aparecendo por cima."""
    w, h = round(s * 0.95), round(s * 0.3)
    r = round(s * 0.36)
    if has_disc:
        disc(ui, cx, cy - round(s * 0.08), r, on, spin)
    else:
        pygame.draw.circle(ui, T.LINE, (cx, cy - round(s * 0.08)), r, 1)
    body = pygame.Rect(cx - w // 2, cy + round(s * 0.18), w, h)
    W.block(ui, body, T.BG, None)
    pygame.draw.rect(ui, T.FG if on else T.COMMENT, body, 1)
    pygame.draw.line(ui, T.COMMENT, (body.x + 3, body.y + h // 2), (body.right - 9, body.y + h // 2))
    led = T.GREEN if has_disc else T.ORANGE
    ui.fill(led if on else T.LINE, (body.right - 6, body.y + h // 2 - 1, 3, 2))


def cart(ui, cx, cy, s, color, label=None):
    """Um cartucho: o corpo, a etiqueta e os frisos embaixo."""
    w, h = round(s * 0.7), round(s * 0.8)
    x, y = cx - w // 2, cy - h // 2
    pygame.draw.polygon(ui, color, [(x, y + 3), (x + 3, y), (x + w - 3, y), (x + w, y + 3), (x + w, y + h),
                                    (x, y + h)])
    pygame.draw.rect(ui, T.BG_DEEP, (x, y, w, h), 1)
    ui.fill(label or T.FG, (x + 3, y + 4, w - 6, round(h * 0.45)))
    for i in range(3):
        pygame.draw.line(ui, shade(color, 0.6), (x + 3, y + h - 4 - i * 3), (x + w - 4, y + h - 4 - i * 3))


def oscr_icon(ui, cx, cy, s, on, now=0.0):
    """O OSCR: a placa com a telinha e o botao, e um cartucho espetado nela."""
    cart(ui, cx, cy - round(s * 0.2), round(s * 0.55), T.PURPLE if on else T.COMMENT, T.FG if on else T.LINE)
    w, h = round(s * 0.95), round(s * 0.32)
    body = pygame.Rect(cx - w // 2, cy + round(s * 0.12), w, h)
    W.block(ui, body, (0x1F, 0x5F, 0x3F) if on else T.BG, None)
    pygame.draw.rect(ui, T.FG if on else T.COMMENT, body, 1)
    ui.fill(T.CYAN if on else T.LINE, (body.x + 3, body.y + 3, round(w * 0.4), h - 6))
    pygame.draw.circle(ui, T.FG if on else T.COMMENT, (body.right - 7, body.centery), max(2, h // 3))
    if on and int(now * 3) % 2:
        ui.fill(T.RED, (body.right - 14, body.y + 2, 2, 2))


def rip_icon(ui, cx, cy, on, oscr=False):
    """Rippar: o disco (ou o cartucho) caindo na pasta."""
    c = T.ORANGE if on else T.COMMENT
    pygame.draw.polygon(ui, c, [(cx - 13, cy + 2), (cx - 5, cy + 2), (cx - 2, cy + 5), (cx + 13, cy + 5),
                                (cx + 13, cy + 15), (cx - 13, cy + 15)])
    if oscr:
        cart(ui, cx, cy - 9, 16, T.PURPLE if on else T.COMMENT, T.FG if on else T.LINE)
    else:
        disc(ui, cx, cy - 9, 7, on)
    arrow(ui, cx, cy + 3, (0, 1), T.GREEN if on else T.LINE, 4)


def emu_icon(ui, cx, cy, icon, on=True, scale=1):
    """O icone do emulador (os de gui/icons) ou, sem icone, a inicial."""
    img = T.icon(icon, scale) if icon else None
    if img is None:
        img = W.big((icon or "?")[:1].upper(), scale, W.MARQUEE if on else [T.COMMENT])
    elif not on:
        img = img.copy()
        img.set_alpha(110)
    ui.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2))


def swap_icon(ui, cx, cy, on, icon):
    """Trocar de emulador: o icone do de agora e as duas setas."""
    emu_icon(ui, cx, cy - 2, icon, on, 2)
    c = T.PINK if on else T.COMMENT
    pygame.draw.line(ui, c, (cx - 10, cy + 16), (cx + 8, cy + 16))
    arrow(ui, cx + 10, cy + 16, (1, 0), c, 3)
    pygame.draw.line(ui, c, (cx - 8, cy + 20), (cx + 10, cy + 20))
    arrow(ui, cx - 10, cy + 20, (-1, 0), c, 3)


def draw_media_strip(fe, ui, now):
    """A fileira PHYSICAL MEDIA embaixo da tira de romlists, com a seta que
    pisca na tira (para baixo) ou na fileira (para cima, de volta). Cada
    azulejo diz se tem disco ou cartucho. Um programa com a fileira dele
    (draw_strip_row) a desenha no lugar."""
    own = getattr(fe, "draw_strip_row", None)
    if own is not None:
        return own(ui, now)
    devices = getattr(fe, "devices", None) or []
    if not devices:
        return
    g = ribbon_geom(fe)
    band_y, band_h = g.band_y, g.band_h
    title_dy, tile_dy, name_dy, state_dy = g.row[:4]
    focus = getattr(fe, "strip", None)
    media = focus is not None
    if media:
        # A tira dos sistemas apaga: o foco esta embaixo.
        shadow = pygame.Surface((WW, band_h - 2), pygame.SRCALPHA)
        shadow.fill(T.SPACE + (130,))
        ui.blit(shadow, (0, band_y + 1))
    blink = blink_on(now)
    if not media and blink:
        ribbon_arrow(ui, fe, g)
    y0, h = g.strip_y, g.strip_h
    # O fundo e a borda de fora sao do recipiente que draw_ribbon desenha.
    tiny.centered(ui, "PHYSICAL MEDIA", T.CYAN if media else T.COMMENT, WW // 2, y0 + title_dy)
    if media and blink:
        arrow(ui, WW // 2, y0 - 1, (0, -1), T.PINK, 3)
    n, size = len(devices), 30
    gap = max(6, min(34, (WW - 16 - n * size) // max(1, n - 1)))
    x0 = (WW - (n * size + (n - 1) * gap)) // 2
    for i, d in enumerate(devices):
        x, y = x0 + i * (size + gap), y0 + tile_dy
        on = media and i == focus
        if on:
            tile_frame(ui, (x, y, size, size), True, now)
            pygame.draw.rect(ui, T.PINK, (x, y, size, size), 2)
        else:
            W.block(ui, (x, y, size, size), T.BG, None)
            pygame.draw.rect(ui, T.LINE, (x, y, size, size), 1)
        lit = on or not media
        if d["kind"] == "oscr":
            oscr_icon(ui, x + size // 2, y + size // 2 + 2, size - 6, lit, now)
        else:
            drive_icon(ui, x + size // 2, y + size // 2, size - 6, lit, d.get("state") == "disc")
        tiny.centered(ui, d["name"], T.FG if on else T.COMMENT, x + size // 2, y + size + name_dy)
        state = d.get("label") or ""
        good = d.get("state") in ("disc", "carts")
        tiny.centered(ui, state, (T.GREEN if good else T.ORANGE) if lit else T.LINE, x + size // 2,
                      y + size + state_dy)


def draw_media_load(fe, ui, now):
    """O disco (ou o OSCR) sendo lido: o disco girando, READING..., o drive e
    o passo; a barrinha corre (nao se sabe quanto falta)."""
    ov = fe.ov
    pw, ph = min(228, WW - 8), 82
    px, py = (WW - pw) // 2, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    if ov.get("oscr"):
        oscr_icon(ui, px + 32, py + 42, 40, True, now)
    else:
        disc(ui, px + 32, py + 40, 20, True, spin=now * 7)
    W.text(ui, "READING" + "." * (int(now * 3) % 4), T.FG, px + 62, py + 18)
    tiny.text(ui, tiny.fit(ov.get("where", ""), pw - 70), T.COMMENT, px + 62, py + 32)
    tiny.text(ui, tiny.fit(ov.get("step", "WHICH CONSOLE IS IT?"), pw - 70), T.CYAN, px + 62, py + 44)
    bx, bw, seg = px + 62, pw - 74, 28
    pygame.draw.rect(ui, T.LINE, (bx, py + 58, bw, 6), 1)
    k = (now * 0.9) % 1.0
    sx = bx + 1 + round((bw - seg - 2) * (0.5 - 0.5 * math.cos(k * 2 * math.pi)))
    ui.fill(T.GREEN, (sx, py + 60, seg, 2))


MEDIA_TILES = (("play", "PLAY"), ("emu", "EMULATOR"), ("rip", "RIP TO FOLDER"))


def draw_media_card(fe, ui, now):
    """O cartao do disco ou do cartucho: o titulo, o console e o serial, e os
    tres azulejos (jogar com o emulador de agora, trocar o emulador, rippar
    para a pasta); embaixo, o nome do escolhido e o detalhe dele."""
    ov = fe.ov
    pw, ph = min(252, WW - 8), 120
    px, py = (WW - pw) // 2, (HH - ph) // 2 - 4
    card(ui, (px, py, pw, ph))
    marquee(ui, ov.get("title", ""), T.YELLOW, px + 8, py + 8, pw - 16, now)
    tiny.text(ui, tiny.fit(ov.get("sub", ""), pw - 16), T.COMMENT, px + 8, py + 20)
    n, size, gap = len(MEDIA_TILES), 48, 16
    tx0 = px + (pw - (n * size + (n - 1) * gap)) // 2
    ty = py + 30
    sel = ov.get("sel", 0) % n
    for i, (kind, _) in enumerate(MEDIA_TILES):
        x = tx0 + i * (size + gap)
        on = i == sel
        tile_frame(ui, (x, ty, size, size), on, now)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (x, ty, size, size), 2 if on else 1)
        cx, cy = x + size // 2, ty + size // 2
        if kind == "play":
            play_icon(ui, cx - 2, cy - 2, T.GREEN if on else T.COMMENT)
            emu_icon(ui, x + size - 7, ty + size - 7, ov.get("icon"), on, 1)
        elif kind == "emu":
            swap_icon(ui, cx, cy - 6, on, ov.get("icon"))
        else:
            rip_icon(ui, cx, cy, on, ov.get("oscr", False))
    kind, label = MEDIA_TILES[sel]
    ui.blit(W.big(label, 1, W.LABEL), (px + (pw - W.width(label)) // 2, ty + size + 10))
    detail = ov.get("dest", "") if kind == "rip" else ov.get("emu", "")
    tiny.centered(ui, tiny.fit(detail, pw - 16), T.CYAN, px + pw // 2, ty + size + 23)


def draw_media_list(fe, ui, now):
    """A escolha do emulador (ou do core do RetroArch): uma linha por opcao,
    com o icone, o nome e, a direita, STANDALONE, a seta (abre os cores) ou
    DOWNLOAD (o core ainda nao esta instalado); o visto no de agora."""
    ov = fe.ov
    rows = ov["rows"]
    pw = min(236, WW - 8)
    shown = min(len(rows), 6)
    ph = 38 + shown * 22 + (14 if ov.get("note") else 0)
    px, py = (WW - pw) // 2, (HH - ph) // 2 - 4
    card(ui, (px, py, pw, ph))
    ui.blit(W.big(ov["head"], 1, W.LABEL), (px + 8, py + 8))
    tiny.text(ui, tiny.fit(ov.get("title", ""), pw - 16), T.COMMENT, px + 8, py + 20)
    top = max(0, min(ov["sel"] - shown + 1, len(rows) - shown))
    for i in range(top, top + shown):
        row = rows[i]
        y = py + 30 + (i - top) * 22
        on = i == ov["sel"]
        if on:
            tile_frame(ui, (px + 6, y, pw - 12, 20), True, now)
            pygame.draw.rect(ui, T.PINK, (px + 6, y, pw - 12, 20), 1)
        emu_icon(ui, px + 18, y + 10, row["icon"], True, 1)
        W.text(ui, fit(row["label"], pw - 100), T.FG if on else T.COMMENT, px + 30, y + 6)
        if row.get("more"):
            arrow(ui, px + pw - 16, y + 10, (1, 0), T.PINK if on else T.LINE, 4)
        elif row.get("tag"):
            tiny.text(ui, row["tag"], T.CYAN if on else T.LINE, px + pw - 12, y + 8, right=True)
        if row.get("current"):
            pygame.draw.lines(ui, T.GREEN, False, [(px + pw - 62, y + 9), (px + pw - 59, y + 12),
                                                   (px + pw - 54, y + 6)], 2)
    if len(rows) > shown:
        W.scrollbar(ui, px + pw - 4, py + 30, shown * 22, top, shown, len(rows))
    if ov.get("note"):
        tiny.centered(ui, ov["note"], T.COMMENT, px + pw // 2, py + ph - 12)


CART_COLORS = {"SNES": T.PURPLE, "MD": T.RED, "N64": T.GREEN, "GB": T.YELLOW, "GBA": T.CYAN}


def draw_media_carts(fe, ui, now):
    """Mais de um cartucho no OSCR: um azulejo por cartucho (o slot e o
    sistema), e o nome do escolhido embaixo."""
    ov = fe.ov
    carts = ov["carts"]
    n = len(carts)
    pw, ph = min(WW - 8, 40 + n * 118), 132
    px, py = (WW - pw) // 2, (HH - ph) // 2 - 4
    card(ui, (px, py, pw, ph))
    ui.blit(W.big("CARTRIDGE READER", 1, W.LABEL), (px + 8, py + 8))
    tiny.text(ui, "%d CARTRIDGES FOUND - PICK ONE" % n, T.COMMENT, px + 8, py + 20)
    gap = 10
    tw = min(116, (pw - 16 - gap * (n - 1)) // n)
    tx0 = px + (pw - (n * tw + (n - 1) * gap)) // 2
    sel = ov["sel"] % n
    for i, c in enumerate(carts):
        x, y, on = tx0 + i * (tw + gap), py + 30, i == sel
        tile_frame(ui, (x, y, tw, 70), on, now)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (x, y, tw, 70), 2 if on else 1)
        cart(ui, x + tw // 2, y + 24, 40, CART_COLORS.get(c["system"], T.PURPLE) if on else T.COMMENT,
             T.FG if on else T.LINE)
        tiny.centered(ui, c["system"] + " SLOT", T.CYAN if on else T.LINE, x + tw // 2, y + 50)
        name = (fe.fm.CONSOLES.get(c["console"]) or {}).get("name", c["system"]) if hasattr(fe, "fm") else c["system"]
        tiny.centered(ui, tiny.fit(name, tw - 8), T.FG if on else T.COMMENT, x + tw // 2, y + 58)
    marquee(ui, carts[sel].get("title") or "?", T.YELLOW, px + 8, py + ph - 18, pw - 16, now)


def draw_media_rip(fe, ui, now):
    """O rip (ou o dump do cartucho): a barra, o que esta sendo feito e o
    arquivo que fica na pasta; B cancela."""
    ov = fe.ov
    pw, ph = WW - 16, 112
    px, py = 8, (HH - ph) // 2
    card(ui, (px, py, pw, ph))
    ui.blit(W.big(ov.get("head", "RIPPING"), 1, W.LABEL), (px + 10, py + 8))
    tiny.text(ui, tiny.fit(ov.get("title", ""), pw - 60), T.COMMENT, px + 10, py + 20)
    if ov.get("oscr"):
        oscr_icon(ui, px + pw - 24, py + 18, 26, True, now)
    else:
        disc(ui, px + pw - 22, py + 16, 10, True, spin=now * 9)
    done, total, text = ov.get("progress", (0, 100, ""))
    p = min(1.0, done / total) if total else 0.0
    bar = (px + 12, py + 34, pw - 24, 12)
    pygame.draw.rect(ui, T.LINE, bar, 1)
    ui.fill(T.GREEN, (bar[0] + 2, bar[1] + 2, round((bar[2] - 4) * p), bar[3] - 4))
    label = "%d%%" % round(p * 100)
    W.text(ui, label, T.FG, px + (pw - W.width(label)) // 2, py + 50)
    tiny.text(ui, tiny.fit(text, pw - 20), T.COMMENT, px + 10, py + 64)
    tiny.text(ui, tiny.fit(ov.get("dest", ""), pw - 20), T.CYAN, px + 10, py + 72)
    button_hint(ui, px + 8, py + ph - HINT_H - 6, [("b2", "CANCEL")])


# O boot pela midia sem disco, em traco fino: o contorno do drive com a
# fenda e o disco deitado (uma elipse) flutuando devagar embaixo dela, com o
# chevron pulsando entre os dois. Posto o disco, ele sobe e some na fenda,
# que acende em verde.
FLOAT_PERIOD = 1.8         # uma subida e descida do disco
INSERT_TIME = 0.8          # o disco subindo ate sumir na fenda


def ease_io(p):
    p = max(0.0, min(1.0, p))
    return p * p * (3 - 2 * p)


def disc_outline(ui, cx, cy, w, color):
    """O disco deitado em traco: a elipse, o anel do meio e o furo."""
    h = max(4, round(w * DISC_TILT))
    rect = pygame.Rect(round(cx - w / 2), round(cy - h / 2), round(w), h)
    pygame.draw.ellipse(ui, T.BG_DEEP, rect)
    pygame.draw.ellipse(ui, color, rect, 2)
    hole = pygame.Rect(0, 0, round(w * 0.3), max(2, round(h * 0.3)))
    hole.center = rect.center
    pygame.draw.ellipse(ui, shade(color, 0.55), hole, 1)


def draw_media_none(fe, back, now):
    """A tela do boot pela midia sem disco (ou sem cartucho): o drive, o
    disco pedindo para entrar, NO DISC e o botao 2 que vai para a lista."""
    ov = fe.ov
    fe.bg.draw(back, now - fe.start)
    ui = pygame.Surface((WW, HH), pygame.SRCALPHA)
    page_frame(ui, "FliperOS")
    if ov.get("cart"):
        draw_cart_none(ui, ov, now)
        back.blit(ui, (0, 0))
        return
    cx, dw, dh = WW // 2, 132, 28
    body = pygame.Rect(cx - dw // 2, 62, dw, dh)
    slot = body.y + 18
    inserted = ov.get("inserted")
    e = now - inserted if inserted is not None else 0.0
    done = inserted is not None and e >= INSERT_TIME
    pygame.draw.rect(ui, T.COMMENT, body, 1, border_radius=3)
    lit = T.GREEN if inserted is not None else T.FG
    pygame.draw.line(ui, lit, (cx - 44, slot), (cx + 44, slot), 2)
    led = T.GREEN if done and int(now * 6) % 2 else (T.LINE if done else T.COMMENT)
    ui.fill(led, (body.right - 12, body.y + 6, 4, 2))
    rest, w = 140, 76
    if inserted is None:
        k = 0.5 - 0.5 * math.cos((now - ov.get("since", 0.0)) / FLOAT_PERIOD * 2 * math.pi)
        y = rest - 10 * k
        # O chevron entre o disco e a fenda, mais forte quando o disco sobe.
        c = tuple(round(a + (b - a) * k) for a, b in zip(T.LINE, T.PINK))
        pygame.draw.lines(ui, c, False, [(cx - 6, slot + 24), (cx, slot + 18), (cx + 6, slot + 24)], 2)
        disc_outline(ui, cx, y, w, T.CYAN)
        msg = ov.get("msg", "NO DISC")
        ui.blit(W.big(msg, 2, W.MARQUEE), ((WW - W.width(msg) * 2) // 2, 172))
        tiny.centered(ui, tiny.fit(ov.get("sub", ""), WW - 16), T.FG, WW // 2, 194)
        button_hint(ui, (WW - 110) // 2, 206, [("b2", "GAME LIST")])
    else:
        if not done:
            # Sobe e entra: o que passa da fenda fica escondido atras dela.
            y = rest + (slot - 2 - rest - w * DISC_TILT / 2) * ease_io(e / INSERT_TIME)
            clip = ui.get_clip()
            ui.set_clip(pygame.Rect(0, slot + 1, WW, HH - slot - 1))
            disc_outline(ui, cx, y, w, T.CYAN)
            ui.set_clip(clip)
        else:
            W.centered(ui, "READING THE DISC", T.GREEN, 172)
    back.blit(ui, (0, 0))


def cart_outline(ui, cx, top, w, h, color):
    """O cartucho em traco: o corpo com os cantos de cima cortados e a etiqueta."""
    x = round(cx - w / 2)
    pts = [(x, top + 4), (x + 4, top), (x + w - 4, top), (x + w, top + 4), (x + w, top + h), (x, top + h)]
    pygame.draw.polygon(ui, T.BG_DEEP, pts)
    pygame.draw.polygon(ui, color, pts, 2)
    pygame.draw.rect(ui, shade(color, 0.55), (x + 6, top + 6, w - 12, h // 2 - 2), 1)


def draw_cart_none(ui, ov, now):
    """O boot pelo OSCR sem cartucho: o contorno do leitor com a fenda em cima
    e o cartucho flutuando sobre ela; o botao 1 o poe, e ele desce ate a fenda
    ficar logo abaixo do rotulo (o rotulo todo fica para fora, como num
    cartucho de verdade) e la fica, encaixado, com a fenda acesa."""
    cx, cw, ch = WW // 2, 48, 40
    body = pygame.Rect(cx - 66, 116, 132, 26)
    slot = body.y + 8
    inserted = ov.get("inserted")
    e = now - inserted if inserted is not None else 0.0
    done = inserted is not None and e >= INSERT_TIME
    pygame.draw.rect(ui, T.COMMENT, body, 1, border_radius=3)
    led = T.GREEN if done and int(now * 6) % 2 else (T.LINE if done else T.COMMENT)
    ui.fill(led, (body.right - 12, body.bottom - 8, 4, 2))
    rest = slot - ch - 22
    # Encaixado: a fenda 4 px abaixo do fim do rotulo (cart_outline: de 6 a
    # 6 + ch // 2 - 2 do topo).
    seated = slot - (6 + ch // 2 - 2) - 4
    if inserted is not None:
        # Desce e para no encaixe: o que passa da fenda fica dentro do leitor,
        # e a fenda acesa por cima do cartucho.
        y = rest + (seated - rest) * ease_io(e / INSERT_TIME)
        clip = ui.get_clip()
        ui.set_clip(pygame.Rect(0, 0, WW, slot))
        cart_outline(ui, cx, round(y), cw, ch, T.CYAN)
        ui.set_clip(clip)
        pygame.draw.line(ui, T.GREEN, (cx - 30, slot), (cx + 30, slot), 2)
        if done:
            W.centered(ui, "READING THE CARTRIDGE", T.GREEN, 172)
        return
    pygame.draw.line(ui, T.FG, (cx - 30, slot), (cx + 30, slot), 2)
    k = 0.5 - 0.5 * math.cos((now - ov.get("since", 0.0)) / FLOAT_PERIOD * 2 * math.pi)
    c = tuple(round(a + (b - a) * k) for a, b in zip(T.LINE, T.PINK))
    pygame.draw.lines(ui, c, False, [(cx - 6, slot - 14), (cx, slot - 8), (cx + 6, slot - 14)], 2)
    cart_outline(ui, cx, round(rest + 8 * k), cw, ch, T.CYAN)
    msg = ov.get("msg", "NO CARTRIDGE")
    ui.blit(W.big(msg, 2, W.MARQUEE), ((WW - W.width(msg) * 2) // 2, 172))
    tiny.centered(ui, tiny.fit(ov.get("sub", ""), WW - 16), T.FG, WW // 2, 194)
    button_hint(ui, (WW - 110) // 2, 206, [("b2", "GAME LIST")])


def draw(fe, now):
    """Um quadro em fe.back."""
    back = fe.back
    t = now - fe.start
    fe.bg.draw(back, t)
    ui = pygame.Surface((WW, HH), pygame.SRCALPHA)
    # O video nos tres modos, e nao com uma tela inteira por cima (a pagina
    # "+", o Classify, o Rename). Na lista, os da grade e da tela cheia param.
    fe.abs_now = now
    # A troca de romlist: a tela de antes sai por baixo do que entra. Ela
    # comeca quando a tira dos sistemas fecha (intro["start"] no futuro): ate
    # la, a tela de antes fica parada (waiting).
    intro = getattr(fe, "intro", None)
    waiting = None
    if intro is not None:
        intro.setdefault("style", transition(fe))
        if now < intro["start"]:
            waiting = intro.get("old")
        elif intro["style"] == "slide" or now - intro["start"] >= INTRO:
            fe.intro = None
        else:
            fe.slide = None
            leave(back, fe)
    fe.video_used = False
    fe.video_ok = fe.overlay not in ("more", "classify", "rename", "controls")
    if (fe.mode == "list" or not fe.video_ok) and getattr(fe, "grid", None) is not None and fe.grid.videos:
        fe.grid.stop()
    if not fe.rows and not filter_side(fe):
        empty(fe, ui)
    elif fe.mode == "list":
        draw_list(fe, ui, t)
    elif fe.mode == "full":
        draw_full(fe, ui, back, t)
    else:
        draw_flow(fe, ui, t)
    if not fe.video_used or waiting is not None:
        fe.player.request(None, 0, 0, now)
    slide = getattr(fe, "slide", None)
    if waiting is not None and not fe.shot:
        # A tira ainda aberta: a lista nova so entra depois dela.
        back.blit(waiting, (0, 0))
    elif slide and not fe.shot and 0 <= now - slide[2] < SLIDE:
        # A troca de romlist: a tela de antes sai para um lado e a nova
        # entra pelo outro (o fundo fica).
        old, side, start = slide
        p = (now - start) / SLIDE
        p = 1 - (1 - p) ** 3
        back.blit(old, (round(-side * p * WW), 0))
        back.blit(ui, (round(side * (1 - p) * WW), 0))
    else:
        fe.slide = None
        back.blit(ui, (0, 0))
        curtain_open(back, fe)
    fe.last_ui = ui
    # A tela como estava, para sair na proxima troca de romlist (sem a tira
    # nem os menus por cima).
    fe.last_screen = back.copy()
    draw_top(fe, back, now, t)
    tv_power_on(fe, back, now)


def slot_adopt(fe):
    """A fila da vaga (fe.slot), com os avisos novos: o say (fe.toast, o
    texto e ate quando) e a caixa do Matchmaker (fe.message). Eles entram na
    fila com o tempo que tinham (NOTE_SECONDS no minimo), contado so quando
    aparecem; um aviso apagado (None) sai da fila."""
    import onlinebar
    queue = getattr(fe, "slot", None)
    if queue is None:
        queue = fe.slot = []
    seen = getattr(fe, "slot_seen", None)
    if seen is None:
        seen = fe.slot_seen = {}
    clock = time.monotonic()
    for attr, make in (("toast", onlinebar.toast_of), ("message", onlinebar.warn_of)):
        v = getattr(fe, attr, None)
        if v is seen.get(attr):
            continue
        seen[attr] = v
        if v is None:
            queue[:] = [item for item in queue if item[3] != attr]
            continue
        left = v[1] - clock
        if left > 0:
            onlinebar.slot_push(queue, make(v[0]), max(left, onlinebar.NOTE_SECONDS), attr)
    return queue


def slot_shown(item, clock):
    """O item entra na tela: o relogio dele comeca, e o texto que nao cabe
    ganha o tempo de correr ate o fim."""
    import onlinebar
    if item[2] is None:
        item[2] = clock
        travel = T.font().size(str(item[0].get("text") or ""))[0] - onlinebar.line_room(WW, HH, T)
        item[1] = onlinebar.hold_seconds(item[1], travel)
    return clock - item[2]


def draw_slot(fe, back, now, o):
    """A vaga das notificacoes: uma so, embaixo (slot_y), com fila; nunca duas
    barras uma por cima da outra. Os avisos vem primeiro, um de cada vez: os
    da fila (slot_adopt: o say, que antes era o toast no alto, com as notas de
    onlinebar.NOTES, e a caixa do Matchmaker), por cima de qualquer janela, e
    depois o do SONAR e o da party de outro gabinete da rede local (lan_spec,
    que espera o do SONAR). A barra da musica (NOW PLAYING) espera eles e as
    janelas; chegando um aviso com ela na tela, ela sai (MUSIC_LEAVE), o aviso
    entra e ela volta inteira quando ele sai."""
    import onlinebar
    clock = time.monotonic()        # (o now de um quadro depois de um jogo e o de antes dele)
    item = onlinebar.slot_head(slot_adopt(fe), clock)
    spec = item[0] if item else None
    if not spec and hasattr(fe, "radar_spec"):
        spec = fe.radar_spec()
    if not spec and hasattr(fe, "lan_spec"):
        spec = fe.lan_spec()
    busy = bool(spec)
    playing = getattr(fe, "nowplaying", None)
    quiet = getattr(fe, "music_bar_quiet", None)
    if playing and quiet is not None and quiet():
        # O Matchmaker nas telas grandes dele (DUEL!, o 3 2 1...): a barra
        # nao aparece, nem a que ja estava na tela.
        playing = None
    on_air = False
    if playing and playing[1] is not None:
        seconds = music_seconds(playing[0])
        age = now - playing[1]
        if age < seconds + MUSIC_LEAVE:
            on_air = True
            if busy and age < seconds:
                # Um aviso chegou: a barra sai ja, e a faixa volta para a fila.
                playing = fe.nowplaying = (playing[0], now - seconds)
                fe.music_again = playing[0]
        elif getattr(fe, "music_again", None) == playing[0]:
            playing = fe.nowplaying = (playing[0], None)
            fe.music_again = None
    if spec and not on_air:
        # Um aviso da fila anima (o aro, o texto correndo) do quadro em que entrou.
        age = slot_shown(item, clock) if item is not None and spec is item[0] else now
        top = pygame.Surface((WW, HH), pygame.SRCALPHA)
        draw_radar_notice(fe, top, spec, age)
        back.blit(top, (0, 0))
    if o or busy:
        fe.slot_busy_at = clock
    if playing and playing[1] is None:
        if o or busy or clock - getattr(fe, "slot_busy_at", -SLOT_SETTLE) < SLOT_SETTLE:
            # Com o guia, um dialogo ou um aviso na tela a barra espera: ela
            # aparece (e comeca a contar) so SLOT_SETTLE s depois que tudo sai.
            playing = None
        else:
            # A barra conta daqui, do primeiro quadro que a mostra, e depois do que
            # este quadro leu: o primeiro depois de um jogo e lento e nao gasta a barra.
            playing = fe.nowplaying = (playing[0], time.monotonic())
    if playing and now - playing[1] < music_seconds(playing[0]) + MUSIC_LEAVE:
        top = pygame.Surface((WW, HH), pygame.SRCALPHA)
        draw_music_bar(top, playing[0], max(0.0, now - playing[1]), slot_y())
        back.blit(top, (0, 0))


def draw_top(fe, back, now, t):
    """O que fica por cima da tela, em back: a letra do modo letra, a tira
    dos sistemas, o menu aberto (o Tab, o guia, os filtros...), o aviso, a
    party de outro gabinete e a barra da musica. Um programa feito sobre o
    frontend, com telas proprias, chama so esta parte por cima delas."""
    if fe.letter and now < fe.letter[1] and fe.letter[0]:
        top = pygame.Surface((WW, HH), pygame.SRCALPHA)
        draw_letter(top, fe.letter[0])
        back.blit(top, (0, 0))
    o = fe.overlay
    if not o and now < fe.ribbon_until and fe.cats:
        # Escolhido o sistema, a tira some aos poucos (RIBBON_FADE) e a lista
        # nova entra.
        k = min(1.0, (fe.ribbon_until - now) / RIBBON_FADE)
        dim(back, round(120 * k))
        top = pygame.Surface((WW, HH), pygame.SRCALPHA)
        draw_ribbon(fe, top, t)
        draw_media_strip(fe, top, t)
        if k < 1:
            top.set_alpha(round(255 * k))
        back.blit(top, (0, 0))
    if o == "medianone":
        # O boot pela midia sem disco: a tela inteira (o relogio de verdade,
        # o do ov).
        draw_media_none(fe, back, now)
    elif o and not filter_side(fe):
        # As paginas inteiras (o "+", a lista das conquistas...) trocam a
        # lista pelo fundo: com ela so escurecida, as linhas de uma se
        # misturavam com as da outra.
        if o in ("more", "cheevos", "classify", "rename", "controls"):
            fe.bg.draw(back, t)
        else:
            dim(back, popup_dim(fe, now) if o == "popup" else clones_dim(fe, now) if o == "clones"
                else 160 if o != "guide" else guide_dim(fe, now))
        top = pygame.Surface((WW, HH), pygame.SRCALPHA)
        if o.startswith("media") and getattr(fe, "strip", None) is not None:
            # O cartao por cima da fileira de onde veio (a tira apagada atras).
            draw_ribbon(fe, top, t)
            draw_media_strip(fe, top, t)
            back.blit(top, (0, 0))
            dim(back, 120)
            top = pygame.Surface((WW, HH), pygame.SRCALPHA)
        # O dialogo na faixa de 320 no meio (numa tela larga).
        popup = None
        if o == "filter":
            draw_filter(fe, top, t)        # (as tres colunas usam a largura toda)
        with dialog_space(top) as (dlg, dx):
            if o == "guide":
                draw_guide(fe, dlg)
            elif o == "mediaload":
                draw_media_load(fe, dlg, t)
            elif o == "mediacard":
                draw_media_card(fe, dlg, t)
            elif o == "medialist":
                draw_media_list(fe, dlg, t)
            elif o == "mediarip":
                draw_media_rip(fe, dlg, t)
            elif o == "mediacarts":
                draw_media_carts(fe, dlg, t)
            elif o == "popup" and fe.rows:
                popup = draw_popup(fe, dlg, t)
                wait = getattr(fe, "cheevos_wait", None)
                if wait is not None:
                    # As conquistas chegando: so a ampulheta do canto (a do Setup).
                    W.hourglass(top, now - wait["t0"])
            elif o == "clones":
                draw_clones(fe, dlg, t)
            elif o == "more":
                draw_more(fe, dlg, t)
            elif o == "cheevos":
                draw_cheevos(fe, dlg, t)
            elif o == "lobby":
                draw_lobby(fe, dlg, t)
            elif o == "transfer":
                draw_transfer(fe, dlg, t)
            elif o == "unpack":
                draw_unpack(fe, dlg, t)
            elif o == "options":
                draw_options(fe, dlg, t)
            elif o == "hidden":
                draw_hidden(fe, dlg, t)
            elif o == "controls":
                draw_controls(fe, dlg, t)
            elif o == "sounds":
                draw_sounds(fe, dlg, t)
            elif o == "sndpick":
                draw_sndpick(fe, dlg, t)
            elif o == "classify":
                draw_classify(fe, dlg, t)
            elif o == "rename":
                draw_rename(fe, dlg, t)
            elif o == "exit":
                draw_exit(fe, dlg, t)
            elif o == "radarask":
                draw_radarask(fe, dlg, t)
            elif o == "onlinepick":
                draw_onlinepick(fe, dlg, t)
            elif o == "netcheck":
                draw_netcheck(fe, dlg, t)
            elif o == "delete":
                draw_delete(fe, dlg, t)
            elif o == "emuask":
                draw_emuask(fe, dlg, t)
            elif o == "gamefail":
                draw_gamefail(fe, dlg, t)
            elif o == "storage":
                draw_storage(fe, dlg, t)
            elif o in ("exitkey", "exitpad"):
                draw_capture(fe, dlg, t)
        if dx and o == "guide" and getattr(fe, "guide_box", None):
            # A montagem do guia (guide_build) e em back, a tela toda.
            fe.guide_box = pygame.Rect(fe.guide_box).move(dx, 0)
        if popup is not None:
            top = popup_fx(fe, top, pygame.Rect(popup).move(dx, 0), now)
        age = guide_age(fe, now) if o == "guide" else None
        if age is not None:
            guide_build(fe, back, top, age)
        else:
            back.blit(top, (0, 0))
    draw_slot(fe, back, now, o)
    if o == "popup":
        popup_tvoff(fe, back, now)     # o PLAY apertado: a tela desliga como uma TV (por ultimo)
