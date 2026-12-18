"""O mouse na interface (o Setup, gui/fliperos-gui): o ponteiro desenhado no
quadro, no tamanho dos pixels da interface (cresce com ela numa tela grande,
como o de um emulador antigo), e o que o mouse faz, em teclas:

  mexer       o item sob o ponteiro e escolhido (widgets.HITS, ("goto", N))
  esquerdo    clica: o item (escolhe e da Enter), um botao ou uma tecla da legenda
  direito     Esc (voltar)
  roda        cima e baixo (no carrossel, esquerda e direita)

O ponteiro aparece quando o mouse mexe e some sozinho com o mouse parado
(HIDE_AFTER segundos) ou com uma tecla do teclado ou do controle. O desenho e do FliperOS: uma seta de contorno escuro, o corpo claro
e a borda da direita em ciano, nas cores do tema."""

import time

import pygame

import widgets

HIDE_AFTER = 3.0           # segundos do mouse parado ate o ponteiro sumir

# A seta, 10x16: K o contorno, F o corpo, C a sombra do lado direito.
ARROW = """
K.........
KK........
KFK.......
KFFK......
KFFFK.....
KFFFCK....
KFFFFCK...
KFFFFFCK..
KFFFFFFCK.
KFFFFKKKKK
KFFKFCK...
KFK.KFCK..
KK..KFCK..
K....KFCK.
.....KFCK.
......KK..
"""


class Pointer:
    def __init__(self, theme):
        self.theme = theme
        self.pos = (theme.WIDTH // 2, theme.HEIGHT // 2)
        self.shown_at = None
        self.hover = None
        colors = {"K": theme.SPACE, "F": theme.FG, "C": theme.CYAN}
        rows = ARROW.split()
        self.image = pygame.Surface((len(rows[0]), len(rows)), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    self.image.set_at((x, y), colors[ch])

    def logical(self, window, at):
        """O ponto da janela na tela logica: o quadro fica em fit_rect (no
        tubo, a janela toda) e, com o monitor em pe, gira (theme.upright)."""
        T = self.theme
        w, h = T.WIDTH, T.HEIGHT
        fw, fh = (h, w) if T.VERTICAL else (w, h)
        rect = T.fit_rect(window, (fw, fh))
        if rect.w <= 0 or rect.h <= 0:
            return self.pos
        fx = min(fw - 1, max(0, (at[0] - rect.x) * fw // rect.w))
        fy = min(fh - 1, max(0, (at[1] - rect.y) * fh // rect.h))
        if T.VERTICAL == "vertical-cw":
            # Girada 90 graus no sentido do relogio: (x, y) -> (h - 1 - y, x).
            return fy, h - 1 - fx
        if T.VERTICAL == "vertical-ccw":
            return w - 1 - fy, fx
        return fx, fy

    def target(self):
        """O alvo sob o ponteiro (o desenhado por cima ganha: o ultimo)."""
        for rect, target in reversed(widgets.HITS):
            if rect.collidepoint(self.pos):
                return target
        return None

    def event(self, event, window, out):
        """Trata um evento do mouse, pondo em out as teclas que ele vira.
        True se o evento era do mouse."""
        if event.type == pygame.MOUSEMOTION:
            self.pos = self.logical(window, event.pos)
            self.show()
            target = self.target()
            if isinstance(target, tuple) and target != self.hover:
                out.append("goto:%d" % target[1])
            self.hover = target
            return True
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button in (4, 5):
                # A roda no SDL antigo, como botoes (o MOUSEWHEEL vem junto no SDL 2).
                return True
            self.pos = self.logical(window, event.pos)
            self.show()
            if event.button == 3:
                out.append("esc")
                return True
            if event.button == 1:
                target = self.target()
                if isinstance(target, tuple):
                    out += ["goto:%d" % target[1], "enter"]
                elif target:
                    out.append(target)
            return True
        if event.type == pygame.MOUSEWHEEL:
            if event.y:
                out.append("up" if event.y > 0 else "down")
            return True
        return event.type == pygame.MOUSEBUTTONUP

    def show(self):
        self.shown_at = time.monotonic()

    def hide(self):
        self.shown_at = None
        self.hover = None

    @property
    def visible(self):
        """Na tela: o mouse mexeu ha menos de HIDE_AFTER segundos."""
        return self.shown_at is not None and time.monotonic() - self.shown_at < HIDE_AFTER

    @visible.setter
    def visible(self, on):
        if on:
            self.show()
        else:
            self.shown_at = None

    def draw(self, surf):
        if self.visible:
            surf.blit(self.image, self.pos)
