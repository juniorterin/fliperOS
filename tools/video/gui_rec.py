"""Grava telas do Setup grafico (fliperos-setup/gui) seguindo um roteiro, em
tempo virtual: 30 quadros por segundo (GUI_REC_FPS muda), 320x240, sem perda
(FFV1). O relogio de todo o processo (time.monotonic) e o do video, entao as
animacoes (o fundo, o carrossel, as contagens) andam como no gabinete.

    python3 gui_rec.py SAIDA.mkv CENA.py

A cena define script(R); R tem push, replace, pop, key, keys, wait, type,
bg, boot, black, ctx e zoom. Com R.zoom = True, push (entrar) e pop (voltar)
tocam o zoom do Setup (navfx, o mesmo de App.swap em fliperos-gui) em vez de
trocar a tela de uma vez; replace nunca anima.

Ao lado do video sai SAIDA.events.txt: "segundo evento" de cada tecla, com os
eventos do som do menu (gui/fesound.py: move, enter, back), para quem monta o
video por o som do Setup na hora certa (tools/video/episode.py).
"""
import os
import subprocess
import sys
import time

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
FPS = int(os.environ.get("GUI_REC_FPS", "30"))
VT = [1000.0]
time.monotonic = lambda: VT[0]
sys.path.insert(0, "/g")
import pygame  # noqa: E402

pygame.init()
import theme  # noqa: E402
import background  # noqa: E402
import widgets as W  # noqa: E402
import demo  # noqa: E402

OUT, SCENE = sys.argv[1], sys.argv[2]
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
# A tecla e o som do menu que ela toca no gabinete (gui/fesound.py).
SOUND_EVENT = {"up": "move", "down": "move", "left": "move", "right": "move", "enter": "enter", "esc": "back"}


class Recorder:
    def __init__(self):
        theme.set_orientation("horizontal")
        background.set_size(theme.WIDTH, theme.HEIGHT)
        self.back = pygame.Surface((theme.WIDTH, theme.HEIGHT))
        self.ui = pygame.Surface((theme.WIDTH, theme.HEIGHT), pygame.SRCALPHA)
        self.bgobj = background.pick("stars")
        self.stack = []
        self.ctx = dict(demo.CONTEXT)
        self.mode = "screen"          # screen, boot, black
        self.zoom = False             # push e pop tocam o zoom do Setup
        self.t0 = VT[0]
        self.frames = 0
        self.events = []
        self.enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                     "-s", "%dx%d" % (theme.WIDTH, theme.HEIGHT), "-r", str(FPS), "-i", "-",
                                     "-c:v", "ffv1", OUT], stdin=subprocess.PIPE)
        self.splash = None            # o splash do boot (splash_text), feito no primeiro quadro

    # ── O roteiro ──
    def push(self, screen, wait=0.0):
        old = self.ui.copy()
        self.stack.append(screen)
        self.mode = "screen"
        if self.zoom:
            self.swap(old, "IN")
        self.wait(wait)

    def replace(self, screen, wait=0.0):
        self.stack[-1] = screen
        self.mode = "screen"
        self.wait(wait)

    def pop(self, wait=0.0):
        old = self.ui.copy()
        self.stack.pop()
        if self.zoom and self.stack:
            self.swap(old, "OUT")
        self.wait(wait)

    def swap(self, old, direction):
        """O zoom de entrar ("IN") ou de voltar ("OUT"), como App.swap de
        fliperos-gui: so a camada da interface anima, do quadro old (a tela que
        sai) ate a de cima da pilha, em navfx.DURATION segundos, e o fundo segue
        vivo por baixo. O andamento e o do relogio (aqui, o virtual)."""
        import navfx
        mixed = pygame.Surface(old.get_size(), pygame.SRCALPHA)
        start = VT[0]
        while (VT[0] - start) / navfx.DURATION < 1:
            p = (VT[0] - start) / navfx.DURATION
            now = VT[0] - self.t0
            self.ui.fill((0, 0, 0, 0))
            self.ctx["now"] = now
            self.stack[-1].draw(self.ui, self.ctx)
            navfx.blend(mixed, old, self.ui, p, navfx.IN if direction == "IN" else navfx.OUT)
            self.bgobj.draw(self.back, now)
            self.back.blit(mixed, (0, 0))
            self.enc.stdin.write(pygame.image.tostring(self.back, "RGB"))
            self.frames += 1
            VT[0] += 1.0 / FPS

    def key(self, k, wait=0.35):
        if k in SOUND_EVENT:
            self.events.append("%.3f %s" % (self.frames / FPS, SOUND_EVENT[k]))
        if self.stack:
            self.stack[-1].key(k)
        self.wait(wait)

    def keys(self, ks, each=0.35):
        for k in ks.split():
            self.key(k, each)

    def type(self, attr, text, each=0.09, wait=0.4):
        """Digita text no campo attr da tela de cima, uma letra por vez."""
        screen = self.stack[-1]
        for i in range(1, len(text) + 1):
            setattr(screen, attr, text[:i])
            self.wait(each)
        self.wait(wait)

    def bg(self, name):
        self.bgobj = background.pick(name)

    def boot(self, seconds):
        self.mode = "boot"
        self.wait(seconds)

    def black(self, seconds):
        self.mode = "black"
        self.wait(seconds)

    def wait(self, seconds):
        for _ in range(int(round(seconds * FPS))):
            self.frame()

    # ── Um quadro ──
    def frame(self):
        now = VT[0] - self.t0
        if self.mode == "black":
            self.back.fill((0, 0, 0))
        elif self.mode == "boot":
            # O splash padrao (fliperos-text), desenhado em 640x480 como no
            # boot do pendrive (video=640x480iS) e reduzido para a tela 4:3.
            if self.splash is None:
                import splash_text
                self.splash = splash_text.TextSplash(640, 480)
                self.splash_t0 = now
                self.splash_big = pygame.Surface((640, 480))
            self.splash.draw(self.splash_big, now - self.splash_t0)
            self.back.blit(pygame.transform.smoothscale(self.splash_big, (theme.WIDTH, theme.HEIGHT)), (0, 0))
        else:
            self.ui.fill((0, 0, 0, 0))
            self.ctx["now"] = now
            if self.stack:
                self.stack[-1].draw(self.ui, self.ctx)
                tick = getattr(self.stack[-1], "tick", None)
                if tick:
                    tick()
            self.bgobj.draw(self.back, now)
            self.back.blit(self.ui, (0, 0))
        self.enc.stdin.write(pygame.image.tostring(self.back, "RGB"))
        self.frames += 1
        VT[0] += 1.0 / FPS

    def close(self):
        self.enc.stdin.close()
        self.enc.wait()
        with open(os.path.splitext(OUT)[0] + ".events.txt", "w") as fh:
            fh.write("".join(e + "\n" for e in self.events))
        print("frames", self.frames, "seconds %.1f" % (self.frames / FPS))


R = Recorder()
scene = {"W": W, "demo": demo, "R": R}
exec(open(SCENE).read(), scene)
scene["script"](R)
R.close()
