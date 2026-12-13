# Os fundos animados, como os da interface do ZSNES: neve, agua, fogo e
# fumaca, mais o ceu de estrelas e mais dez (aurora, synthwave, plasma, tunel,
# warp, lava, circuito, constelacao, terreno e bokeh). Um e sorteado cada vez que o menu abre,
# nunca o da vez anterior (serve.py); FLIPEROS_GUI_BG=nome fixa um.
#
# Cada fundo tem draw(surf, t), com t em segundos, e e escuro o bastante
# para o texto claro ficar legivel por cima. Tirando o fogo, a imagem
# depende so de t: o mesmo t da sempre o mesmo quadro (os prints).

import math
import os
import random

import numpy
import pygame

import theme as T

W, H = T.WIDTH, T.HEIGHT


def set_size(width, height):
    """O tamanho da tela logica (em pe, 240x320) para os fundos criados
    depois (pick)."""
    global W, H
    W, H = width, height


def gradient(top, bottom):
    surf = pygame.Surface((W, H))
    for y in range(H):
        t = y / (H - 1)
        surf.fill([round(a + (b - a) * t) for a, b in zip(top, bottom)], (0, y, W, 1))
    return surf


class Stars:
    """As estrelas passando devagar, em tres camadas."""

    def __init__(self, rnd):
        self.stars = [(rnd.randrange(W), rnd.randrange(H), rnd.choice([3, 3, 6, 12]),
                       rnd.choice([T.COMMENT, T.COMMENT, T.PURPLE, T.FG])) for _ in range(80)]

    def draw(self, surf, t):
        surf.fill(T.SPACE)
        for x, y, speed, color in self.stars:
            surf.set_at((int(x - speed * t) % W, y), color)


class Snow:
    """A neve caindo: flocos de um ou dois pixels, balancando de lado."""

    def __init__(self, rnd):
        self.sky = gradient((0x08, 0x0A, 0x1C), (0x16, 0x1C, 0x3A))
        self.flakes = [(rnd.randrange(W), rnd.randrange(H), rnd.uniform(10, 34), rnd.uniform(0, 6.28),
                        rnd.choice([1, 1, 2])) for _ in range(90)]

    def draw(self, surf, t):
        surf.blit(self.sky, (0, 0))
        for x, y, speed, phase, size in self.flakes:
            px = int(x + 6 * math.sin(t * 1.3 + phase)) % W
            py = int(y + speed * t) % H
            color = T.FG if size == 2 else (0x9A, 0xA4, 0xC8)
            surf.fill(color, (px, py, size, size))


class Water:
    """O fundo de uma piscina: a rede de luz que a superficie projeta (as
    causticas, o metodo iterativo classico dos shaders de agua), sobre o
    azul em degrade, uns raios de sol inclinados e bolhas subindo. A agua e
    calculada em 160x120 com numpy e ampliada suave."""

    GW, GH = 160, 120
    TAU = 6.28318

    def __init__(self, rnd):
        x = numpy.arange(self.GW, dtype=numpy.float32)[:, None] / self.GW
        y = numpy.arange(self.GH, dtype=numpy.float32)[None, :] / self.GW
        self.px = numpy.broadcast_to((x * self.TAU * 1.6) % self.TAU - 250, (self.GW, self.GH)).copy()
        self.py = numpy.broadcast_to((y * self.TAU * 1.6) % self.TAU - 250, (self.GW, self.GH)).copy()
        self.x = numpy.arange(self.GW, dtype=numpy.float32)[:, None]
        self.y = numpy.arange(self.GH, dtype=numpy.float32)[None, :]
        depth = self.y / (self.GH - 1)
        # Do azul da superficie ao fundo escuro.
        self.base = numpy.stack([(5 + 0 * self.x + 3 * depth), (30 + 0 * self.x - 16 * depth),
                                 (64 + 0 * self.x - 26 * depth)], -1)
        self.light = (1 - 0.6 * depth)[..., None] * numpy.array([60, 150, 170], numpy.float32)
        self.small = pygame.Surface((self.GW, self.GH))
        self.offset = rnd.uniform(0, 50)
        self.cached = None
        self.big = pygame.Surface((W, H))
        self.bubbles = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(14, 34), rnd.uniform(0, 6.28),
                         rnd.choice([1, 1, 2, 2, 3])) for _ in range(20)]

    def draw(self, surf, t):
        # A agua anda devagar: recalculada a 30 Hz, as bolhas a cada quadro.
        if self.cached is None or abs(t - self.cached[0]) >= 1 / 30:
            self.cached = (t, self.render(t))
        surf.blit(self.cached[1], (0, 0))
        for bx, by, speed, phase, size in self.bubbles:
            yy = (by - speed * t) % (H + 20) - 10
            xx = bx + 4 * math.sin(t * 1.7 + phase + yy * 0.05)
            pygame.draw.circle(surf, (110, 190, 220), (int(xx), int(yy)), size, 1)
            if size > 1:
                surf.set_at((int(xx) - 1, int(yy) - 1), (200, 240, 255))

    def render(self, t):
        time_ = t * 0.45 + 23 + self.offset
        px, py = self.px, self.py
        ix, iy = px, py
        c = numpy.ones_like(px)
        inten = 0.005
        for n in range(4):
            t2 = time_ * (1 - 3.5 / (n + 1))
            ix, iy = (px + numpy.cos(t2 - ix) + numpy.sin(t2 + iy), py + numpy.sin(t2 - iy) + numpy.cos(t2 + ix))
            c += 1 / numpy.hypot(px / (numpy.sin(ix + t2) / inten), py / (numpy.cos(iy + t2) / inten))
        c /= 4
        c = 1.17 - c ** 1.4
        caustic = numpy.clip(numpy.abs(c) ** 8, 0, 1)
        x, y = self.x, self.y
        rays = numpy.zeros_like(caustic)
        for k, x0 in enumerate((20, 75, 120, 155)):
            center = x0 - 40 + y * 0.45 + 9 * math.sin(t * 0.35 + k * 1.7)
            rays += numpy.exp(-((x - center) / 8.0) ** 2) * (0.30 + 0.12 * math.sin(t * 0.8 + k))
        rays *= (1 - y / self.GH) ** 1.6
        rgb = self.base + self.light * (caustic * 0.8 + rays * 0.35)[..., None]
        pygame.surfarray.blit_array(self.small, numpy.clip(rgb, 0, 255).astype(numpy.uint8))
        pygame.transform.smoothscale(self.small, (W, H), self.big)
        return self.big


class Fire:
    """O fogo subindo de baixo: o algoritmo classico, numa grade de 80x44
    calculada com numpy a 30 passos por segundo e ampliada suave."""

    GW, GH = 80, 44
    STEPS = 30   # passos por segundo

    def __init__(self, rnd):
        self.rng = numpy.random.default_rng(rnd.randrange(1 << 30))
        self.heat = numpy.zeros((self.GH + 1, self.GW), numpy.int32)
        self.small = pygame.Surface((self.GW, self.GH))
        self.step = 0
        # Do preto ao laranja, sem chegar ao branco: o texto fica por cima.
        f = numpy.arange(64, dtype=numpy.float32) / 63
        self.palette = numpy.stack([numpy.minimum(1, f * 1.6) * 205, numpy.maximum(0, f - 0.35) * 195, f * 20],
                                   -1).astype(numpy.uint8)

    def advance(self):
        heat = self.heat
        fuel = self.rng.integers(30, 64, self.GW)
        heat[self.GH] = numpy.where(self.rng.random(self.GW) < 0.6, fuel, 0)
        below = heat[1:]
        total = numpy.roll(below, 1, 1) + below * 2 + numpy.roll(below, -1, 1)
        heat[:self.GH] = numpy.maximum(0, total * 10 // 43 - 1)

    def draw(self, surf, t):
        target = min(int(t * self.STEPS), self.step + 400)
        while self.step < target:
            self.advance()
            self.step += 1
        rgb = self.palette[numpy.minimum(63, self.heat[:self.GH])]
        pygame.surfarray.blit_array(self.small, rgb.transpose(1, 0, 2))
        surf.fill((0, 0, 0))
        pygame.transform.smoothscale(self.small, (W, self.GH * 4), surf.subsurface((0, H - self.GH * 4, W, self.GH * 4)))


class Smoke:
    """A fumaca: nuvens que sobem devagar, crescendo e sumindo."""

    def __init__(self, rnd):
        self.sky = gradient((0x0C, 0x0A, 0x14), (0x1E, 0x18, 0x2A))
        self.layer = pygame.Surface((W, H), pygame.SRCALPHA)
        self.puffs = [(rnd.randrange(W), rnd.randrange(H + 80), rnd.uniform(8, 20), rnd.uniform(0, 6.28))
                      for _ in range(26)]

    def draw(self, surf, t):
        surf.blit(self.sky, (0, 0))
        self.layer.fill((0, 0, 0, 0))
        for x, y, speed, phase in self.puffs:
            rise = (y + speed * t) % (H + 80)
            px = int(x + 18 * math.sin(t * 0.4 + phase))
            radius = 10 + int(rise / 9)
            alpha = max(0, 46 - int(rise / 7))
            pygame.draw.circle(self.layer, (0x8A, 0x80, 0xA8, alpha), (px, H + 30 - int(rise)), radius)
        surf.blit(self.layer, (0, 0))


# Os outros dez, os mesmos do tema HTML (sdk/pixel/theme.js, PIX): o que e
# por pixel vai em numpy, as linhas e as luzes com o pygame.

def _ramp(stops):
    """Uma paleta de 256 cores (uint8, 256x3) de paradas [(pos 0..1, cor), ...]."""
    p = numpy.linspace(0, 1, 256)
    pos = [s[0] for s in stops]
    return numpy.stack([numpy.interp(p, pos, [s[1][i] for s in stops]) for i in range(3)], -1).astype(numpy.uint8)


def _column_gradient(top, bottom, y0=0, y1=None):
    """As cores de cada linha de y0 a y1 (float32, n x 3), de top a bottom."""
    y1 = H if y1 is None else y1
    k = numpy.arange(y1 - y0, dtype=numpy.float32)[:, None] / max(1, y1 - y0 - 1)
    return numpy.array(top, numpy.float32) + (numpy.array(bottom, numpy.float32) - top) * k


def _blit_hw(surf, rgb):
    """Uma imagem H x W x 3 (o jeito do JS) na tela do pygame (W x H)."""
    pygame.surfarray.blit_array(surf, numpy.clip(rgb, 0, 255).astype(numpy.uint8).transpose(1, 0, 2))


def _shade(color, k, under=(0, 0, 0)):
    """A cor de uma linha somada com brilho k sobre o fundo under (o add do JS)."""
    return [min(255, int(u + c * k)) for c, u in zip(color, under)]


class Aurora:
    """As cortinas de uma aurora ondulando sobre um ceu de estrelas."""

    CURTAINS = [(40, 20, 110, (40, 255, 150), (120, 60, 220), 0.0, 0.35),
                (88, 26, 90, (60, 220, 200), (200, 70, 200), 2.1, 0.27),
                (140, 18, 70, (90, 255, 170), (60, 60, 200), 4.0, 0.21)]

    def __init__(self, rnd):
        self.stars = [(rnd.randrange(W), rnd.randrange(round(H * 0.62)), rnd.uniform(0, 6.28)) for _ in range(60)]
        self.sky = _column_gradient((4, 6, 18), (14, 10, 34))[:, None, :]
        # A luz e lisa: calculada em meia resolucao (2x2) a 30 Hz, as estrelas a cada quadro.
        self.y = numpy.arange(0, H, 2, dtype=numpy.float32)[:, None] + 0.5
        self.u = numpy.arange(0, W, 2, dtype=numpy.float32)[None, :] / W * 6.28
        self.cached = None
        self.big = pygame.Surface((W, H))

    def draw(self, surf, t):
        if self.cached is None or abs(t - self.cached) >= 1 / 30:
            self.cached = t
            self.render(t)
        surf.blit(self.big, (0, 0))
        for x, yy, p in self.stars:
            k = 0.5 + 0.5 * math.sin(t * 2 + p)
            c = self.big.get_at((x % W, yy % H))
            surf.set_at((x % W, yy % H), _shade((90 + 120 * k, 90 + 120 * k, 130 + 100 * k), 1, c[:3]))

    def render(self, t):
        u, y = self.u, self.y
        light = numpy.zeros((y.shape[0], u.shape[1], 3), numpy.float32)
        for base, amp, length, c0, c1, ph, sp in self.CURTAINS:
            top = base + amp * numpy.sin(u * 1.3 + t * sp + ph) + 8 * numpy.sin(u * 3.7 - t * sp * 1.7)
            glow = 0.33 + 0.27 * numpy.sin(u * 5 + t * 1.1 + ph) * numpy.sin(u * 1.7 - t * 0.6)
            ln = length * (0.7 + 0.3 * numpy.sin(u * 2.3 + t * 0.4))
            k = (y - top) / ln
            inside = (y >= numpy.floor(top)) & (k < 1)
            k = numpy.clip(k, 0, 1)
            fall = numpy.where(inside, numpy.minimum(k / 0.08, 1) * (1 - k) ** 1.5 * glow, 0)
            c0, c1 = numpy.array(c0, numpy.float32), numpy.array(c1, numpy.float32)
            light += (c0 + (c1 - c0) * k[..., None]) * fall[..., None]
        rgb = numpy.repeat(numpy.repeat(light, 2, axis=0)[:H], 2, axis=1)[:, :W] + self.sky
        _blit_hw(self.big, rgb)


class Synthwave:
    """A grade neon correndo ate um sol listrado."""

    def __init__(self, rnd):
        self.hz = round(H * 0.58)
        rows = numpy.concatenate([_column_gradient((10, 4, 30), (70, 16, 70), 0, self.hz),
                                  _column_gradient((24, 6, 36), (8, 2, 16), self.hz, H)])
        self.sky = pygame.Surface((W, H))
        _blit_hw(self.sky, numpy.broadcast_to(rows[:, None, :], (H, W, 3)))

    def draw(self, surf, t):
        hz, cx = self.hz, W / 2
        surf.blit(self.sky, (0, 0))
        cy, r = hz - 6, 52
        for y in range(cy - r, hz):
            k = (y - (cy - r)) / (2 * r)
            if k > 0.45 and (y - t * 10) % 12 < 2 + k * 8:
                continue
            half = math.sqrt(max(0, r * r - (y - cy) ** 2))
            x0 = math.ceil(cx - half)
            col = [round(a + (b - a) * k) for a, b in zip((255, 220, 90), (255, 60, 140))]
            surf.fill(col, (x0, y, math.ceil(cx + half) - x0, 1))
        speed = (t * 0.9) % 1
        for i in range(18):
            z = 1 / (i + 1 - speed)
            y = int(hz + (H - hz) * z * 0.9)
            if hz <= y < H:
                pygame.draw.line(surf, _shade((255, 60, 200), min(1, max(0.15, z * 1.6)), (16, 4, 26)), (0, y), (W - 1, y))
        for i in range(-14, 15):
            pygame.draw.line(surf, _shade((60, 200, 255), 0.55, (16, 4, 26)), (int(cx + i * 3), hz), (int(cx + i * 40), H - 1))
        surf.fill((190, 56, 190), (0, hz, W, 1))
        surf.fill((130, 36, 130), (0, hz - 1, W, 1))


class Plasma:
    """O plasma da demoscene, de tabelas, com a paleta girando."""

    def __init__(self, rnd):
        self.pal = _ramp([(0, (6, 3, 24)), (0.25, (32, 16, 88)), (0.45, (144, 32, 128)), (0.55, (204, 96, 112)),
                          (0.7, (48, 24, 112)), (1, (6, 3, 24))])
        x = numpy.arange(W, dtype=numpy.float32)
        y = numpy.arange(H, dtype=numpy.float32)
        self.x, self.y = x, y
        self.rad = numpy.sin(numpy.hypot(x[None, :] - W / 2, y[:, None] - H / 2) / 18) * 1.5 + 6

    def draw(self, surf, t):
        sx = numpy.sin(self.x / 31 + t * 0.7) + numpy.sin(self.x / 17 - t * 0.4)
        sy = numpy.sin(self.y / 23 - t * 0.5) + numpy.sin(self.y / 41 + t * 0.9)
        v = ((sx[None, :] + sy[:, None] + self.rad) * 42 + t * 40).astype(numpy.int32) & 255
        _blit_hw(surf, self.pal[v])


class Tunnel:
    """O voo por um tunel de aneis neon girando (profundidade e angulo de tabelas)."""

    def __init__(self, rnd):
        dx = numpy.arange(W, dtype=numpy.float32)[None, :] - W / 2
        dy = numpy.arange(H, dtype=numpy.float32)[:, None] - H / 2
        r = numpy.hypot(dx, dy) + 0.5
        self.depth = (5200 / r).astype(numpy.int32)
        self.angle = ((numpy.arctan2(dy, dx) / math.pi + 1) * 128).astype(numpy.int32)
        fog = numpy.clip((r - 4) / 90, 0, 1)
        self.f = (fog * fog)[..., None]
        q = numpy.clip((1 - fog - 0.25) * 1.33, 0, None) * (1 - fog > 0.25)
        self.glow = (q * q)[..., None] * numpy.array([120, 60, 220], numpy.float32)
        self.ring = numpy.array([70, 230, 255], numpy.float32)
        self.seam = numpy.array([180, 60, 255], numpy.float32)
        self.tiles = numpy.array([[16 * 0.7, 16 * 0.4, 16 * 1.8], [34 * 0.7, 34 * 0.4, 34 * 1.8]], numpy.float32)
        self.cached = None
        self.big = pygame.Surface((W, H))

    def draw(self, surf, t):
        # Recalculado a 30 Hz, como a agua.
        if self.cached is None or abs(t - self.cached) >= 1 / 30:
            self.cached = t
            self.render(self.big, t)
        surf.blit(self.big, (0, 0))

    def render(self, surf, t):
        u = (self.depth + int(t * 60)) & 255
        v = (self.angle + int(t * 18) + (u >> 2)) & 255
        rgb = self.tiles[((u >> 4) + (v >> 4)) & 1]
        rgb = numpy.where(((v & 15) < 1)[..., None], self.seam, rgb)
        rgb = numpy.where(((u & 15) < 2)[..., None], self.ring, rgb)
        _blit_hw(surf, rgb * self.f + self.glow)


class Warp:
    """As estrelas em 3D vindo na tela, com rastro (o quadro anterior sumindo)."""

    def __init__(self, rnd):
        self.rnd = rnd
        self.stars = [self.spawn(rnd.uniform(0.05, 1)) for _ in range(260)]
        self.last = None
        self.buf = numpy.zeros((W, H, 3), numpy.float32)
        self.layer = pygame.Surface((W, H))

    def spawn(self, z):
        return [self.rnd.uniform(-1, 1), self.rnd.uniform(-1, 1), z]

    def draw(self, surf, t):
        dt = 0 if self.last is None else min(0.1, max(0, t - self.last))
        self.last = t
        self.buf *= 0.8
        self.buf += (1, 1, 4)
        layer = self.layer
        layer.fill((0, 0, 0))
        speed = 0.35 + 0.15 * math.sin(t * 0.5)
        for s in self.stars:
            px, py = W / 2 + s[0] / s[2] * W * 0.5, H / 2 + s[1] / s[2] * H * 0.5
            s[2] -= dt * speed
            if s[2] <= 0.02:
                s[:] = self.spawn(1)
                continue
            nx, ny = W / 2 + s[0] / s[2] * W * 0.5, H / 2 + s[1] / s[2] * H * 0.5
            if nx < -10 or ny < -10 or nx > W + 10 or ny > H + 10:
                s[:] = self.spawn(1)
                continue
            pygame.draw.line(layer, _shade((190, 215, 255), min(1, max(0.25, 1.4 - s[2]))), (int(px), int(py)), (int(nx), int(ny)))
        self.buf += pygame.surfarray.pixels3d(layer)
        numpy.minimum(self.buf, 255, out=self.buf)
        pygame.surfarray.blit_array(surf, self.buf.astype(numpy.uint8))


class Lava:
    """A lampada de lava: bolhas que se fundem (um campo de um quarto da tela, ampliado suave)."""

    def __init__(self, rnd):
        self.blobs = [(rnd.uniform(0.12, 0.88), rnd.uniform(0, 6.28), rnd.uniform(0.15, 0.35), rnd.uniform(4.5, 7.5))
                      for _ in range(7)]
        self.pal = _ramp([(0, (12, 4, 20)), (0.45, (34, 8, 44)), (0.5, (150, 30, 80)), (0.66, (220, 80, 60)),
                          (1, (255, 150, 80))])
        self.gw, self.gh = round(W / 4), round(H / 4)
        self.gx = numpy.arange(self.gw, dtype=numpy.float32)[:, None]
        self.gy = numpy.arange(self.gh, dtype=numpy.float32)[None, :]
        self.small = pygame.Surface((self.gw, self.gh))

    def draw(self, surf, t):
        gw, gh, k = self.gw, self.gh, self.gw / 80
        f = numpy.zeros((gw, gh), numpy.float32)
        for x, p, s, r in self.blobs:
            bx = x * gw + 8 * k * math.sin(t * s * 2 + p)
            by = gh / 2 + gh * 0.57 * math.sin(t * s + p)
            f += r * r * k * k / ((self.gx - bx) ** 2 + ((self.gy - by) * 1.1) ** 2 + 1)
        pygame.surfarray.blit_array(self.small, self.pal[numpy.minimum(255, (f * 107).astype(numpy.int32))])
        pygame.transform.smoothscale(self.small, (W, H), surf)


class Circuit:
    """As trilhas de uma placa com pulsos de luz correndo nelas."""

    def __init__(self, rnd):
        self.paths = []
        base = numpy.broadcast_to(_column_gradient((4, 14, 14), (2, 8, 12))[:, None, :], (H, W, 3))
        self.base = pygame.Surface((W, H))
        _blit_hw(self.base, base)
        for _ in range(34):
            x, y, d = rnd.randrange(W // 8) * 8, rnd.randrange(H // 8) * 8, rnd.randrange(4)
            pts = [(x, y)]
            for _ in range(6):
                n = (2 + rnd.randrange(6)) * 8
                x, y = x + (1, 0, -1, 0)[d] * n, y + (0, 1, 0, -1)[d] * n
                pts.append((x, y))
                d = (d + (1 if rnd.random() < 0.5 else 3)) % 4
            walk = []
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                sx, sy = (bx > ax) - (bx < ax), (by > ay) - (by < ay)
                walk += [(ax + sx * q, ay + sy * q) for q in range(abs(bx - ax) + abs(by - ay))]
            self.paths.append((numpy.array(walk, numpy.int32).reshape(-1, 2), rnd.uniform(40, 110), rnd.uniform(0, 400)))
            pygame.draw.lines(self.base, (20, 70, 60), False, pts)
            for ex, ey in (pts[0], pts[-1]):
                self.base.fill((40, 120, 100), (ex - 1, ey - 1, 3, 3))
        self.tail = (1 - numpy.arange(40) / 40) ** 1.5

    def draw(self, surf, t):
        surf.blit(self.base, (0, 0))
        xs, ys, ks = [], [], []
        for walk, speed, ph in self.paths:
            n = len(walk)
            head = int((t * speed + ph) % (n + 120))
            i = head - numpy.arange(40)
            ok = (i >= 0) & (i < n)
            xs.append(walk[i[ok], 0])
            ys.append(walk[i[ok], 1])
            ks.append(self.tail[ok])
        x, y, k = numpy.concatenate(xs), numpy.concatenate(ys), numpy.concatenate(ks)
        ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
        x, y, k = x[ok], y[ok], k[ok]
        px = pygame.surfarray.pixels3d(surf)
        glow = numpy.zeros((W, H, 3), numpy.float32)
        numpy.add.at(glow, (x, y), k[:, None] * numpy.array([90, 255, 220], numpy.float32))
        px[...] = numpy.minimum(255, px + glow).astype(numpy.uint8)
        del px


class Constellation:
    """Os pontos flutuando, ligados por linhas quando chegam perto."""

    def __init__(self, rnd):
        self.pts = numpy.array([(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(-8, 8), rnd.uniform(-6, 6),
                                 rnd.uniform(0, 6.28)) for _ in range(46)], numpy.float32)
        self.sky = pygame.Surface((W, H))
        _blit_hw(self.sky, numpy.broadcast_to(_column_gradient((6, 8, 24), (16, 8, 30))[:, None, :], (H, W, 3)))

    def draw(self, surf, t):
        surf.blit(self.sky, (0, 0))
        p = self.pts
        x, y = (p[:, 0] + p[:, 2] * t) % W, (p[:, 1] + p[:, 3] * t) % H
        dist = numpy.hypot(x[:, None] - x[None, :], y[:, None] - y[None, :])
        for i, j in zip(*numpy.nonzero(numpy.triu(dist < 62, 1))):
            pygame.draw.line(surf, _shade((120, 140, 255), (1 - dist[i, j] / 62) * 0.45, (11, 8, 27)),
                             (int(x[i]), int(y[i])), (int(x[j]), int(y[j])))
        for xi, yi, ph in zip(x.astype(int), y.astype(int), p[:, 4]):
            k = 0.6 + 0.4 * math.sin(t * 2.5 + ph)
            for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= xi + ax < W and 0 <= yi + ay < H:
                    surf.set_at((xi + ax, yi + ay), _shade((40, 40, 70), 1, surf.get_at((xi + ax, yi + ay))))
            surf.set_at((xi, yi), (int(220 * k + 35), int(230 * k + 25), 255))


class Terrain:
    """O voo baixo por um vale de montanhas em wireframe, como nos jogos vetoriais."""

    ROWS, COLS = 20, 26

    def __init__(self, rnd):
        self.hz = round(H * 0.43)
        rows = numpy.concatenate([_column_gradient((2, 4, 14), (20, 6, 40), 0, self.hz),
                                  _column_gradient((4, 2, 12), (2, 2, 6), self.hz, H)])
        self.sky = pygame.Surface((W, H))
        _blit_hw(self.sky, numpy.broadcast_to(rows[:, None, :], (H, W, 3)))
        self.sky.fill((74, 32, 126), (0, self.hz, W, 1))
        self.gx = (numpy.arange(self.COLS, dtype=numpy.float32) - (self.COLS - 1) / 2) * 1.2

    def draw(self, surf, t):
        surf.blit(self.sky, (0, 0))
        rows, hz, gx = self.ROWS, self.hz, self.gx
        travel = t * 2.2
        off, base = travel % 1, math.floor(travel)
        r = numpy.arange(rows, dtype=numpy.float32)[:, None]
        z = rows - r - off + 2.2
        zz = base + rows - r
        h = (14 * numpy.sin(gx * 0.35 + zz * 0.21) * numpy.sin(zz * 0.17 - gx * 0.12)
             + 6 * numpy.sin(gx * 0.9 + zz * 0.5) + 0.55 * gx * gx)
        sx = (W / 2 + gx / z * 210).astype(int)
        sy = (hz + (16 - h * 0.55) / z * 46).astype(int)
        for i in range(rows):
            col = _shade((40, 255, 200), min(1, max(0.06, 1.25 - float(z[i, 0]) / (rows + 2))), (3, 2, 9))
            pygame.draw.lines(surf, col, False, list(zip(sx[i], sy[i])))
            if i + 1 < rows:
                for c in range(self.COLS):
                    pygame.draw.line(surf, col, (sx[i, c], sy[i, c]), (sx[i + 1, c], sy[i + 1, c]))


class Bokeh:
    """As luzes desfocadas subindo devagar."""

    LEVELS = 12

    def __init__(self, rnd):
        cols = [(255, 170, 80), (255, 90, 140), (120, 160, 255), (180, 110, 255), (255, 220, 140)]
        self.lights = [(rnd.uniform(0, W), rnd.uniform(0, H), round(rnd.uniform(6, 22)), rnd.uniform(-5, 5),
                        rnd.uniform(-9, -2), rnd.uniform(0, 6.28), rnd.choice(cols)) for _ in range(22)]
        self.sky = pygame.Surface((W, H))
        _blit_hw(self.sky, numpy.broadcast_to(_column_gradient((10, 6, 20), (24, 10, 28))[:, None, :], (H, W, 3)))
        self.sprites = {}

    def sprite(self, r, color, level):
        key = (r, color, level)
        if key not in self.sprites:
            s = 2 * r + 1
            g = numpy.arange(s, dtype=numpy.float32)
            q = numpy.hypot(g[:, None] - r, g[None, :] - r) / r
            a = numpy.where(q > 1, 0, numpy.where(q > 0.82, (1 - q) / 0.18, 0.55 + 0.45 * q * q)) * 0.9
            k = 0.1 + 0.5 * level / (self.LEVELS - 1)
            spr = pygame.Surface((s, s))
            pygame.surfarray.blit_array(spr, (a[..., None] * numpy.array(color, numpy.float32) * k).astype(numpy.uint8))
            self.sprites[key] = spr
        return self.sprites[key]

    def draw(self, surf, t):
        surf.blit(self.sky, (0, 0))
        for x0, y0, r, vx, vy, ph, color in self.lights:
            x = (x0 + vx * t + 6 * math.sin(t * 0.5 + ph)) % (W + 60) - 30
            y = (y0 + vy * t) % (H + 60) - 30
            k = 0.35 + 0.25 * math.sin(t * 0.8 + ph)
            level = round((k - 0.1) / 0.5 * (self.LEVELS - 1))
            surf.blit(self.sprite(r, color, level), (int(x) - r, int(y) - r), special_flags=pygame.BLEND_RGB_ADD)


BACKGROUNDS = {"stars": Stars, "snow": Snow, "water": Water, "fire": Fire, "smoke": Smoke,
               "aurora": Aurora, "synthwave": Synthwave, "plasma": Plasma, "tunnel": Tunnel, "warp": Warp,
               "lava": Lava, "circuit": Circuit, "constellation": Constellation, "terrain": Terrain, "bokeh": Bokeh}


# O texto claro por cima tem de ficar legivel: os dez novos sao escurecidos no
# fim de cada quadro (o mesmo DIM do sdk/pixel/theme.js).
DIM = {"aurora": 0.45, "synthwave": 0.3, "plasma": 0.3, "tunnel": 0.28, "warp": 0.45, "lava": 0.35, "circuit": 0.45, "constellation": 0.55, "terrain": 0.32, "bokeh": 0.45}


class Dimmed:
    """Um fundo com o quadro escurecido por k (BLEND_RGB_MULT, no C do pygame)."""

    def __init__(self, bg, k):
        self.bg, self.mult = bg, (round(k * 256),) * 3

    def draw(self, surf, t):
        self.bg.draw(surf, t)
        surf.fill(self.mult, special_flags=pygame.BLEND_RGB_MULT)


def pick(name=None, seed=None, exclude=None):
    """O fundo pedido ou, sem nome (nem FLIPEROS_GUI_BG), um sorteado, que
    nao e o exclude (o que estava na tela). O sorteado tambem tem estrelas,
    flocos e nuvens em lugares novos; o pedido (os prints) e sempre igual."""
    fixed = name or os.environ.get("FLIPEROS_GUI_BG")
    if fixed:
        name = fixed if fixed in BACKGROUNDS else "stars"
    else:
        name = random.choice([n for n in BACKGROUNDS if n != exclude] or list(BACKGROUNDS))
    if seed is None:
        seed = 7 if fixed else random.randrange(1 << 30)
    bg = BACKGROUNDS[name](random.Random(seed))
    if name in DIM:
        bg = Dimmed(bg, DIM[name])
    bg.name = name
    return bg
