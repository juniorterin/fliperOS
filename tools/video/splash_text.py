"""O splash padrao do FliperOS (config/splashscreen/fliperos-text, o
fliperos-text.script do Plymouth) desenhado em pygame, para as cenas de boot
gravadas pelo gui_rec.py. Segue o script linha a linha: o titulo que se monta
de letras embaralhadas e ondula no gradiente do Dracula, o prompt que digita o
subtitulo, a barra de progresso com a ponta e o brilho, o log das unidades e a
chuva de caracteres. O Plymouth chama refresh() ate 50 vezes por segundo:
aqui, frame = segundos * 50.

    s = TextSplash(320, 240); s.draw(superficie, segundos)
"""
import os
import random

import pygame

FONTS = "/repo/config/fonts/jetbrains-mono"
WEIGHT = {"": "JetBrainsMono-Regular.ttf", "Bold": "JetBrainsMono-Bold.ttf",
          "Ultra-Bold": "JetBrainsMono-ExtraBold.ttf"}
RATE = 50

FG = (0.973, 0.973, 0.949)
DIM = (0.384, 0.447, 0.643)
SOFT = (0.749, 0.765, 0.851)
LINE = (0.267, 0.278, 0.353)
GREEN = (0.314, 0.980, 0.482)
CYAN = (0.545, 0.914, 0.992)
PINK = (1.0, 0.475, 0.776)
STOPS = [(0.741, 0.576, 0.976), (1.0, 0.475, 0.776), (0.545, 0.914, 0.992), (0.741, 0.576, 0.976)]
POOL = "ABCDEFGHJKLMNPQRSTUVWXYZ0123456789#$%&*+=?<>/[]{}"
TITLE = "FliperOS"
SUB = "arcade system for 15 kHz CRTs"
COLORS = 18
# O que o systemd manda ao Plymouth durante o boot (o log de baixo).
UNITS = ["systemd-journald.service", "systemd-udevd.service", "systemd-udev-trigger.service",
         "systemd-modules-load.service", "systemd-tmpfiles-setup.service", "NetworkManager.service",
         "alsa-restore.service", "fliperos-boot.service", "getty@tty1.service"]


def rgb(c):
    return tuple(int(round(v * 255)) for v in c)


def grad(t):
    seg = min(2, int(t * 3))
    k = t * 3 - seg
    return tuple(a + (b - a) * k for a, b in zip(STOPS[seg], STOPS[seg + 1]))


class TextSplash:
    def __init__(self, w, h, seed=7):
        self.W, self.H = w, h
        self.py = 0.5 if w > 2 * h else 1
        self.u = min(w / 640, h / self.py / 480)
        self.rnd = random.Random(seed)
        self.fonts = {}
        self.frame = 0
        self.bg = pygame.Surface((w, h))
        top, bottom = rgb((0.157, 0.165, 0.212)), rgb((0.071, 0.075, 0.098))
        for y in range(h):
            k = y / max(1, h - 1)
            self.bg.fill(tuple(int(a + (b - a) * k) for a, b in zip(top, bottom)), (0, y, w, 1))
        u, py = self.u, self.py
        # O titulo.
        self.TITLE_PX = 46
        cell = self.txt("M", FG, self.TITLE_PX, "Ultra-Bold")
        self.cw, self.ch = cell.get_size()
        self.title_x = int((w - self.cw * len(TITLE)) / 2)
        self.title_y = int(h * 0.27 - self.ch / 2)
        self.scramble = [self.txt(c, DIM, self.TITLE_PX, "Ultra-Bold") for c in POOL]
        self.scramble += [self.txt("░", DIM, self.TITLE_PX, "Ultra-Bold"), self.txt("▒", DIM, self.TITLE_PX, "Ultra-Bold"),
                          self.txt("▓", PINK, self.TITLE_PX, "Ultra-Bold")]
        self.letter_img = [[self.txt(ch, grad(c / COLORS), self.TITLE_PX, "Ultra-Bold") for c in range(COLORS)]
                           for ch in TITLE]
        self.letter_flash = [self.txt(ch, FG, self.TITLE_PX, "Ultra-Bold") for ch in TITLE]
        self.letter = [None] * len(TITLE)
        self.letter_y = [self.title_y] * len(TITLE)
        self.letter_start = [4 + i * 3 for i in range(len(TITLE))]
        self.letter_lock = [28 + i * 6 for i in range(len(TITLE))]
        self.TITLE_DONE = self.letter_lock[-1] + 4
        self.glitch_letter, self.glitch_until = -1, 0
        # O prompt e o subtitulo.
        self.SUB_PX = 17
        self.sub_cw = self.txt("M", FG, self.SUB_PX, "").get_width()
        self.sub_x = int((w - self.sub_cw * (len(SUB) + 3)) / 2) + self.sub_cw * 2
        self.sub_y = int(self.title_y + self.ch + 6 * u * py)
        self.prompt = self.txt("❯", GREEN, self.SUB_PX, "Bold")
        self.cursor = self.txt("▌", PINK, self.SUB_PX, "")
        self.sub_img = None
        # A barra.
        self.bar_w = int(w * 0.56)
        self.bar_h = max(2, int(6 * u * py))
        self.bar_x = int((w - self.bar_w) / 2)
        self.bar_y = int(h * 0.60)
        self.SLICES = 40
        sw = self.bar_w / self.SLICES
        self.slices = [(int(s * sw), int((s + 1) * sw), rgb(grad(s / self.SLICES * 0.66))) for s in range(self.SLICES)]
        self.head_w = max(2, int(3 * u))
        self.head_h = max(self.bar_h + 2, int(self.bar_h * 2.2))
        self.shine_w = max(4, int(self.bar_w * 0.09))
        self.progress_target = self.progress_shown = 0.0
        self.LOG_PX = 14
        # O log.
        lc = self.txt("M", FG, self.LOG_PX, "")
        self.log_cw = lc.get_width()
        self.log_lh = int(lc.get_height() * 1.15)
        self.log_x = self.bar_x
        self.log_y = int(self.bar_y + self.bar_h + 14 * u * py)
        self.LOG_MAX = max(8, int((w - self.log_x - 4) / self.log_cw) - 3)
        self.spin = [self.txt(c, CYAN, self.LOG_PX, "Bold") for c in "▘▀▝▐▗▄▖▌"]
        self.check = self.txt("✓", GREEN, self.LOG_PX, "Bold")
        self.log_text = ["", "", "starting fliperos"]
        # A chuva.
        self.rain_img = [self.txt(c, DIM, 13, "") for c in POOL]
        self.rain_cw = self.rain_img[0].get_width()
        self.rain = [self.rain_spawn(True) for _ in range(14)]

    def font(self, px, weight):
        size = max(6, int(px * self.u))
        key = (size, weight)
        if key not in self.fonts:
            self.fonts[key] = pygame.font.Font(os.path.join(FONTS, WEIGHT[weight]), size)
        return self.fonts[key]

    def txt(self, text, color, px, weight):
        img = self.font(px, weight).render(text, True, rgb(color))
        if self.py < 1:
            img = pygame.transform.smoothscale(img, (img.get_width(), max(1, int(img.get_height() * self.py))))
        return img

    def rain_spawn(self, anywhere):
        r = self.rnd
        return {"img": self.rain_img[int(r.random() * len(POOL))],
                "x": int(r.random() * (self.W / self.rain_cw)) * self.rain_cw,
                "y": r.random() * self.H if anywhere else -self.rain_cw * 2,
                "v": (0.25 + r.random() * 0.6) * self.u * self.py,
                "a": 0.06 + r.random() * 0.14}

    def fit(self, text):
        return text if len(text) <= self.LOG_MAX else text[:self.LOG_MAX - 1] + "…"

    # ── Um refresh do Plymouth ──
    def refresh(self):
        self.frame += 1
        f, r = self.frame, self.rnd
        for i in range(len(TITLE)):
            if f < self.letter_start[i]:
                self.letter[i] = None
            elif f < self.letter_lock[i]:
                if f % 3 == 0 or self.letter[i] is None:
                    self.letter[i] = self.scramble[int(r.random() * len(self.scramble))]
            elif f < self.letter_lock[i] + 4:
                self.letter[i] = self.letter_flash[i]
            elif i == self.glitch_letter and f < self.glitch_until:
                self.letter[i] = self.scramble[int(r.random() * len(self.scramble))]
            else:
                self.letter[i] = self.letter_img[i][(int(f / 4) + i * 2) % COLORS]
                import math
                self.letter_y[i] = self.title_y + int(math.sin(f * 0.07 + i * 0.75) * 3 * self.u * self.py)
        if f > self.TITLE_DONE and f >= self.glitch_until and r.random() < 0.006:
            self.glitch_letter = int(r.random() * len(TITLE))
            self.glitch_until = f + 5
        if f >= self.TITLE_DONE:
            typed = min(len(SUB), int((f - self.TITLE_DONE) / 2))
            if typed > 0:
                self.sub_img = self.txt(SUB[:typed], SOFT, self.SUB_PX, "")
        # O progresso do boot: o systemd o manda; aqui ele anda sozinho, e o log
        # recebe uma unidade a cada ~0,4 s.
        self.progress_target = min(0.97, f / (RATE * 4.0))
        self.progress_shown += (self.progress_target - self.progress_shown) * 0.06
        if f % 20 == 0 and f // 20 - 1 < len(UNITS):
            self.log_text = self.log_text[1:] + [UNITS[f // 20 - 1]]
        for d in self.rain:
            d["y"] += d["v"]
            if d["y"] > self.H:
                d.update(self.rain_spawn(False))
            if r.random() < 0.02:
                d["img"] = self.rain_img[int(r.random() * len(POOL))]

    # ── O quadro ──
    def draw(self, surf, seconds):
        while self.frame < int(seconds * RATE):
            self.refresh()
        import math
        f = self.frame
        surf.blit(self.bg, (0, 0))

        def blit(img, xy, alpha=1.0):
            if alpha < 1:
                img = img.copy()
                img.set_alpha(int(255 * alpha))
            surf.blit(img, xy)
        for d in self.rain:
            blit(d["img"], (d["x"], int(d["y"])), d["a"])
        # A barra.
        surf.fill(rgb(LINE), (self.bar_x, self.bar_y, self.bar_w, self.bar_h))
        px = int(self.progress_shown * self.bar_w)
        for x0, x1, color in self.slices:
            if x0 < px:
                surf.fill(color, (self.bar_x + x0, self.bar_y, min(x1, px) - x0, self.bar_h))
        if px > self.shine_w * 2:
            sx = self.bar_x + (f * max(1, int(3 * self.u))) % (px - self.shine_w)
            shine = pygame.Surface((self.shine_w, self.bar_h))
            shine.fill(rgb(FG))
            blit(shine, (sx, self.bar_y), 0.28)
        head = pygame.Surface((self.head_w, self.head_h))
        head.fill(rgb(FG))
        blit(head, (self.bar_x + max(0, px - self.head_w // 2), self.bar_y - (self.head_h - self.bar_h) // 2),
             0.55 + 0.45 * math.sin(f * 0.15))
        pct = self.txt("%d%%" % int(self.progress_shown * 100 + 0.5), DIM, self.LOG_PX, "Bold")
        surf.blit(pct, (self.bar_x + self.bar_w + int(10 * self.u), self.bar_y + (self.bar_h - pct.get_height()) // 2))
        # O titulo, o prompt e o subtitulo.
        for i, img in enumerate(self.letter):
            if img is not None:
                surf.blit(img, (self.title_x + i * self.cw, self.letter_y[i]))
        if f >= self.TITLE_DONE:
            surf.blit(self.prompt, (self.sub_x - self.sub_cw * 2, self.sub_y))
            typed = min(len(SUB), int((f - self.TITLE_DONE) / 2))
            if self.sub_img is not None:
                surf.blit(self.sub_img, (self.sub_x, self.sub_y))
            if typed < len(SUB) or int(f / 20) % 2 == 0:
                surf.blit(self.cursor, (self.sub_x + typed * self.sub_cw, self.sub_y))
        # O log: a linha de baixo com o spinner, as de cima apagando.
        for n, text in enumerate(self.log_text):
            if not text:
                continue
            y = self.log_y + n * self.log_lh
            if n == len(self.log_text) - 1:
                blit(self.spin[int(f / 5) % 8], (self.log_x, y))
                blit(self.txt(self.fit(text), SOFT, self.LOG_PX, ""), (self.log_x + self.log_cw * 2, y))
            else:
                a = 0.35 + 0.3 * n
                blit(self.check, (self.log_x, y), a)
                blit(self.txt(self.fit(text), DIM, self.LOG_PX, ""), (self.log_x + self.log_cw * 2, y), a)
