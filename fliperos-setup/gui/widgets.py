# As telas da interface grafica: uma classe para cada primitiva de
# fliperos-setup/lib/ui.sh (ui_menu, ui_radio, ui_checklist, ui_yesno,
# ui_msg, ui_input e a tela de progresso).
#
# Cada tela tem draw(surf, ctx), que desenha na tela logica de 320x240, e
# key(nome), que devolve None, ("back", None) ou ("select", valor).
#
# O visual e o de um fliperama: o titulo da tela num letreiro em degrade com
# as faixas do gabinete, a linha de placar (NET e DISK), o fundo de estrelas
# e, nos menus com icones, um carrossel. Tudo na Press Start 2P.


import math
import os
import re
import time

import pygame

import theme as T

ROW = 14
CONTENT_Y = 40
# Ate quantos itens um menu vai no carrossel de azulejos (mais, na lista): o
# Setup > Frontend inteiro cabe (os frontends, Add, Edit a custom e o Intro video).
CAROUSEL_MAX = 18
# Os menus principais (o do gabinete e o da midia de instalacao): so eles tem
# a linha de placar (rede, disco) e o uso da rede. Um titulo que so comeca
# com "FliperOS" ("FliperOS update") nao: o texto dele ia por cima.
MAIN_MENUS = ("FliperOS", "FliperOS Setup")
# A altura de uma linha do paragraph().
TEXT_ROW = 12


# A dica e a legenda das teclas seguem o pe da tela (240 deitado, 320 em pe,
# theme.set_orientation); o que fica no meio desce a metade da sobra.
def hint_y():
    return T.HEIGHT - 60


def footer_y():
    return T.HEIGHT - 20


def extra():
    """Quanto a tela tem de altura a mais que a deitada (em pe, 80)."""
    return T.HEIGHT - 240
RAINBOW = [T.RED, T.ORANGE, T.YELLOW, T.GREEN, T.CYAN, T.PURPLE]
MARQUEE = [T.YELLOW, T.ORANGE, T.PINK, T.PINK, T.PURPLE, T.CYAN, T.CYAN, T.CYAN]
MARQUEE_ERROR = [T.FG, T.ORANGE, T.RED, T.RED]
LABEL = [T.FG, T.YELLOW, T.YELLOW, T.ORANGE]


def text(surf, s, color, x, y, right=False):
    img = T.font().render(s, False, color)
    if right:
        x -= img.get_width()
    surf.blit(img, (x, y))
    return img.get_width()


def width(s):
    return T.font().size(s)[0]


def centered(surf, s, color, y):
    text(surf, s, color, (T.WIDTH - width(s)) // 2, y)


def wrap(s, w):
    """Quebra o texto em linhas de ate w pixels, sem cortar palavras. Uma
    palavra que sozinha passa de w (um endereco, um caminho) vai em pedacos,
    um por linha: centrada, ela saia cortada dos dois lados."""
    lines, line = [], ""
    for word in s.split():
        while len(word) > 1 and width(word) > w:
            cut = len(word) - 1
            while cut > 1 and width(word[:cut]) > w:
                cut -= 1
            if line:
                lines.append(line)
                line = ""
            lines.append(word[:cut])
            word = word[cut:]
        trial = word if not line else line + " " + word
        if line and width(trial) > w:
            lines.append(line)
            line = word
        else:
            line = trial
    if line or not lines:
        lines.append(line)
    return lines


def hyphenate(s, w):
    """wrap, e a palavra mais larga que w quebrada com hifen (INTER- LACED
    no cabecalho estreito de uma coluna). So palavras de letras: 640X240
    fica inteiro."""
    words = []
    for word in s.split():
        while word.isalpha() and width(word) > w and len(word) > 2:
            cut = len(word) - 1
            while cut > 1 and width(word[:cut] + "-") > w:
                cut -= 1
            words.append(word[:cut] + "-")
            word = word[cut:]
        words.append(word)
    return wrap(" ".join(words), w)


def big(s, scale, colors):
    """O texto ampliado, com uma cor por linha de pixels (colors e uma cor
    ou uma lista, de cima para baixo). Num degrade (lista) o OS de FliperOS
    sai numa cor so, a do nome (T.BRAND_OS); numa cor so (a sombra) nao."""
    s = T.brand(s)
    mask = pygame.mask.from_surface(T.font().render(s, False, (255, 255, 255)))
    img = mask.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
    os_img = None
    if isinstance(colors, list):
        spans = [(T.font().size(s[:a])[0], T.font().size(s[:b])[0]) for a, b in T.brand_spans(s)]
        if spans:
            os_img = img.copy()
            os_img.fill(T.BRAND_OS, special_flags=pygame.BLEND_RGBA_MULT)
    else:
        colors = [colors]
    h = img.get_height()
    for y in range(h):
        color = colors[min(len(colors) - 1, y * len(colors) // h)]
        img.fill(color, (0, y, img.get_width(), 1), pygame.BLEND_RGBA_MULT)
    if os_img is not None:
        for x0, x1 in spans:
            img.blit(os_img, (x0, 0), (x0, 0, x1 - x0, h))
    return pygame.transform.scale(img, (img.get_width() * scale, h * scale))


def block(surf, rect, color, shadow=T.LINE):
    """O bloco solido com a sombra dura, deslocada 2 pixels."""
    x, y, w, h = rect
    if shadow:
        pygame.draw.rect(surf, shadow, (x + 2, y + 2, w, h))
    pygame.draw.rect(surf, color, rect)


# Um item de liga/desliga: o Setup poe o estado no fim do rotulo,
# "Menu sounds (on)" ou "Debug mode (off)".
TOGGLE = re.compile(r"^(.*\S) \((on|off)\)$")


def toggle(label):
    """("Menu sounds", True) de "Menu sounds (on)"; (rotulo, None) sem
    estado."""
    found = TOGGLE.match(label)
    return (found.group(1), found.group(2) == "on") if found else (label, None)


def badge(surf, x, y, size, on):
    """O selo do estado no canto de baixo a direita do icone de size pixels
    com o canto em (x, y): ON verde ou OFF apagado. Em baixo, porque em cima
    fica o texto do menu. Nos icones pequenos do carrossel (os vizinhos), so
    a luz."""
    if size < 48:
        rect = (x + size - 7, y + size - 6, 9, 9)
        block(surf, rect, T.GREEN if on else T.BG_DEEP, T.SPACE)
        pygame.draw.rect(surf, T.SPACE if on else T.COMMENT, rect, 1)
        return
    label = "ON" if on else "OFF"
    w = width(label) + 7
    rect = (x + size - w + 5, y + size - 7, w, 12)
    block(surf, rect, T.GREEN if on else T.BG_DEEP, T.SPACE)
    pygame.draw.rect(surf, T.SPACE if on else T.COMMENT, rect, 1)
    text(surf, label, T.SPACE if on else T.COMMENT, rect[0] + 4, rect[1] + 2)


def cross(surf, x, y, size):
    """O X vermelho de "nao funciona aqui", em um quadrado de size pixels com o
    canto em (x, y), com sombra escura: aparece sobre qualquer icone."""
    pad = max(2, size // 6)
    thick = 2 if size < 48 else 4
    a, b = (x + pad, y + pad), (x + size - pad, y + size - pad)
    c, d = (x + size - pad, y + pad), (x + pad, y + size - pad)
    for dx, dy, color in ((1, 1, T.SPACE), (0, 0, T.RED)):
        for p, q in ((a, b), (c, d)):
            pygame.draw.line(surf, color, (p[0] + dx, p[1] + dy), (q[0] + dx, q[1] + dy), thick)


def check(surf, x, y):
    """O check verde de instalado, de 9x7 pixels com o canto em (x, y), com
    sombra escura: aparece no fundo rosa do cursor e sobre os icones."""
    for dx, dy, color in ((1, 1, T.SPACE), (0, 0, T.GREEN)):
        pygame.draw.lines(surf, color, False, [(x + dx, y + 3 + dy), (x + 3 + dx, y + 6 + dy), (x + 8 + dx, y + dy)], 2)


SHADOWED = ("ok", "cancel")     # os icones do botao que ganham sombra no escolhido


def button(surf, label, cx, y, selected, w=80, icon=None, target=None):
    """Um botao de 20 pixels de altura. icon: o nome de um icone de 16
    pixels, desenhado a esquerda do rotulo. target: o que o clique do mouse
    faz nele (HITS)."""
    x = cx - w // 2
    if target is not None:
        hit((x, y, w, 20), target)
    if selected:
        block(surf, (x, y, w, 20), T.PINK, T.PURPLE)
        color = T.SPACE
    else:
        block(surf, (x, y, w, 20), T.BG_DEEP, None)
        pygame.draw.rect(surf, T.LINE, (x, y, w, 20), 1)
        color = T.FG
    img = T.icon(icon, 1) if icon else None
    if img:
        tx = cx - (width(label) + 20) // 2
        if selected and icon in SHADOWED:
            # O check verde e o X vermelho no rosa do escolhido: uma sombra
            # escura de 1 pixel, para a cor nao brigar com o fundo.
            shadow = pygame.mask.from_surface(img).to_surface(setcolor=T.SPACE + (255,), unsetcolor=(0, 0, 0, 0))
            surf.blit(shadow, (tx + 1, y + 3))
        surf.blit(img, (tx, y + 2))
        text(surf, label, color, tx + 20, y + 6)
        return
    text(surf, label, color, cx - width(label) // 2, y + 6)


def _dim(color, k):
    return tuple(round(b + (c - b) * k) for c, b in zip(color, T.BG_DEEP))


# As cores do fundo do azulejo escolhido: as do tema, apagadas sobre o fundo
# do painel, para o icone e o texto continuarem a frente.
GLOW = [_dim(c, k) for c, k in ((T.PURPLE, 0.10), (T.PURPLE, 0.22), (T.PINK, 0.22),
                                (T.PINK, 0.32), (T.CYAN, 0.24), (T.CYAN, 0.12))]
# Quadros por segundo do fundo animado: mais nao muda nada no tubo e so
# gasta o processador redesenhando a tela.
GLOW_FPS = 20


def glow(surf, rect, ctx):
    """O fundo animado do azulejo escolhido: um plasma em blocos de 4
    pixels, nas cores do tema, que corre devagar dentro de rect."""
    x, y, w, h = rect
    t = ctx.get("now", time.monotonic()) if isinstance(ctx, dict) else time.monotonic()
    n = len(GLOW)
    for cy in range(0, h, 4):
        for cx in range(0, w, 4):
            v = (math.sin(cx * 0.16 + t * 1.9) + math.sin(cy * 0.13 - t * 1.4)
                 + math.sin((cx + cy) * 0.08 + t * 1.1))
            surf.fill(GLOW[min(n - 1, int((v + 3) / 6 * n))], (x + cx, y + cy, min(4, w - cx), min(4, h - cy)))


class Animated:
    """Uma tela com o azulejo escolhido animado: redesenha GLOW_FPS vezes
    por segundo."""

    _drawn = 0.0

    def tick(self):
        now = time.monotonic()
        if now - self._drawn < 1 / GLOW_FPS:
            return None
        self._drawn = now
        return "redraw"


def scrollbar(surf, x, y, h, top, shown, total, color=None):
    """A barra de rolagem de uma lista que nao cabe: o trilho de h pixels
    com o canto em (x, y) e, nele, o pedaco que esta a vista (color: a cor
    dele, rosa sem ela)."""
    pygame.draw.rect(surf, T.LINE, (x, y, 4, h))
    size = max(6, h * shown // total)
    pos = y + (h - size) * top // max(1, total - shown)
    pygame.draw.rect(surf, color or T.PINK, (x, pos, 4, size))


LAST_FRAME = []                # o ultimo frame() (landscape o redesenha em pe)
# O mouse (fliperos-gui, pointer.py): as areas que se clicam no quadro
# desenhado agora, (retangulo, alvo), refeitas a cada desenho. Alvo: uma tecla
# ("enter", "esc", "space"...) ou ("goto", N), o item N da tela (o ponteiro em
# cima o escolhe, o clique o escolhe e da Enter).
HITS = []


def hit(rect, target):
    HITS.append((pygame.Rect(rect), target))


# As teclas da legenda que se clicam.
FOOTER_KEYS = {"ENTER": "enter", "ESC": "esc", "SPACE": "space"}


def landscape(draw):
    """Para as telas feitas so para a tela deitada (o painel do Button
    mapping, a grade do ROM filter...): em pe, o desenho e feito em 320x240
    e encolhido para a largura, no meio da altura; o titulo e a legenda das
    teclas sao os da tela em pe."""
    def wrapped(self, surf, ctx):
        if T.VERTICAL is None:
            return draw(self, surf, ctx)
        orientation = T.VERTICAL
        T.set_orientation("horizontal")
        try:
            tmp = pygame.Surface((T.WIDTH, T.HEIGHT), pygame.SRCALPHA)
            del LAST_FRAME[:]
            result = draw(self, tmp, ctx)
        finally:
            T.set_orientation(orientation)
        args = LAST_FRAME[-1] if LAST_FRAME else (ctx, getattr(self, "title", ""), [], False, False)
        frame(surf, *args)
        # O miolo (sem o titulo e a legenda de 320x240) encolhido.
        top, bottom = 30, footer_y_landscape() - 4
        part = tmp.subsurface((0, top, tmp.get_width(), bottom - top))
        k = T.WIDTH / tmp.get_width()
        small = pygame.transform.smoothscale(part, (T.WIDTH, round(part.get_height() * k)))
        surf.blit(small, (0, 30 + (footer_y() - 34 - small.get_height()) // 2))
        return result
    return wrapped


def footer_y_landscape():
    return 240 - 20


# O uso da rede na linha de placar: os bytes de todas as placas (menos a lo)
# em /proc/net/dev, lidos uma vez por segundo.
_net = {"at": 0.0, "bytes": None, "rate": None}
NET_DEV = "/proc/net/dev"


def net_rate():
    """(recebidos, enviados) em bytes por segundo; None antes da segunda
    leitura ou sem /proc/net/dev."""
    now = time.monotonic()
    if now - _net["at"] < 1:
        return _net["rate"]
    rx = tx = 0
    try:
        with open(NET_DEV, encoding="utf-8") as f:
            for line in f.readlines()[2:]:
                name, _, data = line.partition(":")
                if name.strip() == "lo":
                    continue
                fields = data.split()
                rx, tx = rx + int(fields[0]), tx + int(fields[8])
    except (OSError, ValueError, IndexError):
        return None
    if _net["bytes"]:
        dt = now - _net["at"]
        _net["rate"] = (max(0, rx - _net["bytes"][0]) / dt, max(0, tx - _net["bytes"][1]) / dt)
    _net["at"], _net["bytes"] = now, (rx, tx)
    return _net["rate"]


def rate_text(n):
    """Bytes por segundo em poucas letras: 512B, 1.2K, 340K, 12M."""
    if n < 1000:
        return "%dB" % n
    for unit in "KMG":
        n /= 1024
        if n < 10:
            return "%.1f%s" % (n, unit)
        if n < 1000 or unit == "G":
            return "%d%s" % (n, unit)


def net_usage(surf, x, y, right):
    """Na linha dos pontos do carrossel e da versao, a esquerda: a seta para
    baixo com o que entra e a para cima com o que sai. Fica de fora se nao
    cabe antes de right (em pe)."""
    rate = net_rate()
    if not rate:
        return
    down, up = rate_text(rate[0]), rate_text(rate[1])
    if x + 8 + width(down) + 10 + 8 + width(up) > right:
        return
    pygame.draw.polygon(surf, T.GREEN, [(x, y + 2), (x + 6, y + 2), (x + 3, y + 6)])
    x += 9
    x += text(surf, down, T.LINE, x, y) + 10
    pygame.draw.polygon(surf, T.PINK, [(x, y + 6), (x + 6, y + 6), (x + 3, y + 2)])
    text(surf, up, T.LINE, x + 9, y)


def frame(surf, ctx, title, keys, error=False, score=False):
    """O letreiro com o titulo, a linha de placar e a legenda das teclas,
    numa tela transparente (o fundo animado fica por baixo). O placar
    (score) so aparece nos menus principais."""
    LAST_FRAME[:] = [(ctx, title, keys, error, score)]
    surf.fill((0, 0, 0, 0))
    title = title.upper()
    scale = 2 if width(title) * 2 <= 240 else 1
    logo = big(title, scale, MARQUEE_ERROR if error else MARQUEE)
    lx = (T.WIDTH - logo.get_width()) // 2
    ly = 10 + (16 - logo.get_height()) // 2
    surf.blit(big(title, scale, (0x40, 0x20, 0x70)), (lx + scale, ly + scale))
    surf.blit(logo, (lx, ly))
    # As faixas do gabinete, dos dois lados do titulo.
    bar = lx - T.SAFE_X - 8
    if bar >= 8:
        for i, color in enumerate(RAINBOW):
            pygame.draw.rect(surf, color, (T.SAFE_X, 12 + i * 2, bar, 2))
            pygame.draw.rect(surf, color, (T.WIDTH - T.SAFE_X - bar, 12 + i * 2, bar, 2))

    if score:
        # A linha de placar: o IP e o uso do disco ("192.168.1.155 - 42%").
        ip, _, used = ctx.get("status", "").partition(" - ")
        right = T.SAFE_X + T.SAFE_W
        # Cada um com o icone na frente: a rede e o disco.
        surf.blit(T.small_icon("net"), (T.SAFE_X, 32))
        w = text(surf, "NET", T.RED, T.SAFE_X + 12, 32) + 12
        text(surf, ip, T.FG, T.SAFE_X + w + 8, 32)
        if used:
            w = text(surf, used, T.FG, right, 32, right=True)
            w += text(surf, "DISK", T.RED, right - w - 8, 32, right=True) + 8
            surf.blit(T.small_icon("disk"), (right - w - 12, 32))

    total = sum(width(k) + 8 + width(a) for k, a in keys) + 16 * (len(keys) - 1)
    if total > T.SAFE_W:
        # Nao cabe (em pe): a letra pequena.
        import tiny
        total = sum(tiny.width(k) + 4 + tiny.width(a) for k, a in keys) + 10 * (len(keys) - 1)
        x = (T.WIDTH - total) // 2
        for key, action in keys:
            x0 = x
            x += tiny.text(surf, key, T.CYAN, x, footer_y() + 2) + 4
            x += tiny.text(surf, action, T.COMMENT, x, footer_y() + 2) + 10
            if key in FOOTER_KEYS:
                hit((x0 - 2, footer_y() - 2, x - x0 - 6, 12), FOOTER_KEYS[key])
        return
    x = (T.WIDTH - total) // 2
    for key, action in keys:
        x0 = x
        x += text(surf, key, T.CYAN, x, footer_y()) + 8
        x += text(surf, action, T.COMMENT, x, footer_y()) + 16
        if key in FOOTER_KEYS:
            hit((x0 - 2, footer_y() - 2, x - x0 - 12, 14), FOOTER_KEYS[key])


def flow(lines, color=T.FG):
    """As linhas prontas para desenhar: (texto, cor), com as longas
    quebradas. Uma linha pode ser um texto (com quebras de linha dentro) ou
    um par (texto, cor)."""
    out = []
    for line in lines:
        line, c = line if isinstance(line, tuple) else (line, color)
        for piece in line.split("\n"):
            out += [(part, c) for part in wrap(piece, T.SAFE_W)] if piece.strip() else [("", c)]
    return out


def paragraph(surf, lines, y, color=T.FG, bottom=None):
    """Desenha as linhas centradas (quebrando as longas) e devolve o y
    seguinte. Com bottom, o texto que nao cabe ate ali aperta as linhas e,
    se ainda assim nao couber, e cortado."""
    parts = flow(lines, color)
    pitch = 12
    if bottom is not None and len(parts) * pitch > bottom - y:
        pitch = 10
        parts = parts[:max(1, (bottom - y) // pitch)]
    for part, c in parts:
        centered(surf, part, c, y)
        y += pitch
    return y


def body(surf, lines, button_h=20):
    """O texto de uma pergunta ou de um aviso: comeca mais embaixo quando e
    curto. Devolve o y do botao."""
    count = len(flow(lines))
    y = paragraph(surf, lines, (80 if count <= 5 else 40) + extra() // 2, bottom=footer_y() - 12 - button_h - 8)
    return min(y + 12, footer_y() - 12 - button_h)


class Menu(Animated):
    """ui_menu / ui_menu_hints, ui_radio (mode="radio") e ui_checklist
    (mode="check"). entries: (valor, rotulo[, dica]). O menu simples e um
    carrossel: o icone de cada item vem de tiles (valor -> funcao que o
    desenha), de theme.ICONS (pelo valor) ou, sem nenhum, e a inicial."""

    # As linhas de texto acima da lista do seletor de pastas (fixed): o pedido
    # e o caminho da pasta.
    FIXED_TEXT_ROWS = 3

    def __init__(self, title, entries, default=None, text="", mode="menu", marked=(), tiles=None, vertical=False,
                 row_icons=None, fixed=False):
        self.title = title
        self.text = text
        self.mode = mode
        # UI_STYLE=list: a lista vertical em texto, mesmo curta (as pastas).
        self.vertical = vertical
        # UI_STYLE=browse (o seletor de pastas e arquivos, ui_browse): a lista
        # tem sempre a mesma altura, entre numa pasta com muitos ou poucos
        # itens, de nome curto ou comprido, de caminho curto ou comprido.
        self.fixed = fixed
        self.tiles = tiles or {}
        # Na lista vertical, um icone de 8x8 (theme.SMALL) antes do rotulo:
        # o com fio e o sem fio da lista de controles.
        self.row_icons = row_icons or {}
        # watch: uma funcao olhada a cada segundo (joystick_signature); quando
        # o que ela devolve muda, a tela fecha com ("refresh", item do cursor).
        self.watch = None
        self._watched = (0.0, None)
        self.entries = [(e[0], e[1], e[2] if len(e) > 2 else "") for e in entries]
        # Os itens "(installed)" (serve.py): um check verde no icone ou na linha.
        self.installed = {e[0] for e in entries if len(e) > 3 and e[3]}
        # Os "(not supported)": a placa nao roda o item, um X vermelho nele.
        self.blocked = {e[0] for e in entries if len(e) > 4 and e[4]}
        self.marked = set(marked)
        self.cursor = 0
        self.top = 0
        # A transicao do carrossel: (inicio, lado) enquanto os icones deslizam.
        self.slide = None
        # Quando o menu abriu: os textos de cima que correm partem daqui.
        self.opened = time.monotonic()
        for i, e in enumerate(self.entries):
            if e[0] == default:
                self.cursor = i

    def key(self, k):
        n = len(self.entries)
        if k.startswith("goto:"):
            # O mouse: o item sob o ponteiro (a linha separadora nao).
            i = int(k[5:])
            if 0 <= i < n and i != self.cursor and self.entries[i][0] != "sep":
                if self.carousel():
                    self.slide = (time.monotonic(), 1 if i > self.cursor else -1)
                self.cursor = i
            return None
        if self.carousel():
            k = {"left": "up", "right": "down"}.get(k, k)
        if k in ("a", "A") and self.mode == "check":
            # Marca todas ou, com todas marcadas, nenhuma.
            values = {e[0] for e in self.entries}
            self.marked = set() if self.marked >= values else values
        elif k in ("up", "down"):
            step = -1 if k == "up" else 1
            # Os azulejos param no primeiro e no ultimo (sem dar a volta);
            # a lista vertical da a volta.
            if self.carousel():
                if 0 <= self.cursor + step < n:
                    self.cursor += step
                    self.slide = (time.monotonic(), step)
            else:
                self.cursor = (self.cursor + step) % n
                # A linha separadora ("sep", Controllers / Arcade panel) nao se escolhe.
                if self.entries[self.cursor][0] == "sep":
                    self.cursor = (self.cursor + step) % n
                self.slide = (time.monotonic(), step)
        elif k == "pgup":
            self.cursor = max(0, self.cursor - 5)
        elif k == "pgdn":
            self.cursor = min(n - 1, self.cursor + 5)
        elif k == "space" and self.mode == "check":
            self.marked ^= {self.entries[self.cursor][0]}
        elif k == "esc":
            return ("back", None)
        elif k == "enter":
            if self.mode == "check":
                return ("select", sorted(self.marked))
            return ("select", self.entries[self.cursor][0])
        return None

    def notes(self):
        """As linhas do texto do menu que ficam em cima do carrossel: um
        status de varias linhas ou, quando os itens tem dica, qualquer texto.
        Sem dicas, um texto curto vai no lugar da dica."""
        if not self.text:
            return []
        if "\n" in self.text.strip():
            # Um bloco de linhas (um status, "Rotulo: valor"): uma linha da tela
            # para cada, sem quebrar; a que nao cabe corre (draw_carousel). Uma
            # linha quebrada em duas encheria o texto de cima e tiraria o menu do
            # carrossel (o cartao de som de nome comprido no Audio Setup).
            lines = [(piece, T.FG) for piece in self.text.split("\n")]
        else:
            lines = flow([self.text])
        if any(e[2] for e in self.entries) or len(lines) > 3:
            return lines
        return []

    def tick(self):
        """Redesenhar enquanto o carrossel desliza, e o azulejo do meio
        animado; com watch, fechar quando a lista de fora mudou."""
        if self.watch:
            now = time.monotonic()
            at, seen = self._watched
            if now - at >= 1.0:
                current = self.watch()
                self._watched = (now, current)
                # A primeira olhada so guarda; depois, mudou, fecha.
                if at and current != seen:
                    return ("refresh", self.entries[self.cursor][0])
        if self.slide:
            return "redraw"
        return Animated.tick(self) if self.carousel() else None

    def carousel(self):
        """O menu cabe no carrossel? Uma lista longa (pastas, redes) ou um
        texto grande (uma tabela) ficam melhor na lista, e as pastas sempre."""
        return (not self.vertical and self.mode == "menu" and len(self.entries) <= CAROUSEL_MAX
                and len(self.notes()) <= 5)

    def draw(self, surf, ctx):
        if self.carousel():
            self.draw_carousel(surf, ctx)
        else:
            self.draw_list(surf, ctx)

    def tile(self, surf, entry, x, y, scale):
        """O icone do item, de 16*scale pixels, com o canto em (x, y)."""
        value, label, _ = entry
        size = 16 * scale
        if value in self.tiles:
            self.tiles[value](surf, x, y, scale)
            return
        img = T.icon(value, scale)
        if not img and not (value.isdigit() and value in label):
            # Sem icone com o nome: o do tipo do item, ou o do assunto do menu.
            img = T.icon(T.guess(self.title, value, label), scale)
        if not img:
            img = big((value if len(value) <= 2 else label[:1]).upper(), scale, MARQUEE)
        surf.blit(img, (x + (size - img.get_width()) // 2, y + (size - img.get_height()) // 2))

    def draw_carousel(self, surf, ctx):
        frame(surf, ctx, self.title, [("< >", "SELECT"), ("ENTER", "OK"), ("ESC", "BACK")],
              score=self.title in MAIN_MENUS)
        n = len(self.entries)
        notes = self.notes()
        # Com mais de uma linha de texto em cima, o carrossel encolhe: o
        # icone do meio passa de 64 para 48 pixels.
        scale = 4 if len(notes) <= 1 else 3
        size = 16 * scale + 8
        top = (48 if len(notes) <= 1 else 36 + len(notes) * 10) + extra() // 2
        for i, (line, _) in enumerate(notes):
            if width(line) > T.SAFE_W:
                # Nao cabe: corre inteira, ida e volta, em vez de quebrar ou cortar.
                scroll_text(surf, line, T.PINK, T.SAFE_X, 34 + i * 10, T.SAFE_W, since=self.opened)
            else:
                centered(surf, line, T.PINK, 34 + i * 10)

        # A transicao: a fila de icones desliza ate o novo item parar sob a
        # moldura, em 0,16 s, freando no fim.
        dx = 0
        if self.slide:
            p = (time.monotonic() - self.slide[0]) / 0.16
            if p < 1:
                dx = round(self.slide[1] * 64 * (1 - p) ** 2)
            else:
                self.slide = None
        mid = top + size // 2
        shade = pygame.Surface((40, 40), pygame.SRCALPHA)
        shade.fill(T.SPACE + (130,))
        # Os vizinhos a 68, 124, 180... do meio ate a borda da tela, o ultimo
        # cortado por ela (o carrossel enche a largura de qualquer tela; no
        # tubo, o que passa da margem de overscan some atras da moldura), e
        # mais um fora dela, que entra deslizando na troca; os de longe
        # primeiro, os de perto por cima.
        reach = 1
        while T.WIDTH // 2 + 68 + 56 * (reach - 1) - 20 < T.WIDTH:
            reach += 1
        spots = []
        for k in range(reach, 0, -1):
            spots += [(-k, T.WIDTH // 2 - 68 - 56 * (k - 1)), (k, T.WIDTH // 2 + 68 + 56 * (k - 1))]
        for off, cx in spots:
            # Sem volta: antes do primeiro e depois do ultimo, nada.
            if not 0 <= self.cursor + off < n:
                continue
            entry = self.entries[self.cursor + off]
            cx += dx
            hit((cx - 20, mid - 20, 40, 40), ("goto", self.cursor + off))
            pygame.draw.rect(surf, T.BG_DEEP, (cx - 20, mid - 20, 40, 40))
            self.tile(surf, entry, cx - 16, mid - 16, 2)
            surf.blit(shade, (cx - 20, mid - 20))
            pygame.draw.rect(surf, T.LINE, (cx - 20, mid - 20, 40, 40), 1)
            state = toggle(entry[1])[1]
            if state is not None:
                badge(surf, cx - 20, mid - 20, 40, state)
            if entry[0] in self.blocked:
                cross(surf, cx - 20, mid - 20, 40)
            if entry[0] in self.installed:
                check(surf, cx + 9, mid + 11)
        surf.set_clip(None)
        left = (T.WIDTH - size) // 2
        hit((left, top, size, size), ("goto", self.cursor))
        block(surf, (left, top, size, size), T.BG_DEEP, T.PURPLE)
        glow(surf, (left + 2, top + 2, size - 4, size - 4), ctx)
        # O icone que chega aparece so dentro da moldura.
        surf.set_clip((left + 2, top + 2, size - 4, size - 4))
        self.tile(surf, self.entries[self.cursor], left + 4 + dx, top + 4, scale)
        surf.set_clip(None)
        pygame.draw.rect(surf, T.PINK, (left, top, size, size), 2)
        # Liga/desliga: o estado vai no selo do icone, e o nome fica sem ele.
        label, state = toggle(self.entries[self.cursor][1])
        if state is not None:
            badge(surf, left, top, size, state)
        if self.entries[self.cursor][0] in self.blocked:
            cross(surf, left + 2, top + 2, size - 4)
        if self.entries[self.cursor][0] in self.installed:
            check(surf, left + size - 13, top + size - 11)

        y = top + size + 12
        hint = self.entries[self.cursor][2]
        if not hint and ": " in label:
            # "Filter: Arcade classics": o nome grande e o valor na dica.
            label, hint = label.split(": ", 1)
        label = label.upper()
        if width(label) * 2 <= T.SAFE_W:
            name = big(label, 2, LABEL)
            x = (T.WIDTH - name.get_width()) // 2
            surf.blit(big(label, 2, (0x80, 0x30, 0x60)), (x + 2, y + 2))
            surf.blit(name, (x, y))
        else:
            # Um rotulo longo: letra pequena, em ate duas linhas.
            parts = wrap(label, T.SAFE_W)[:2]
            for i, part in enumerate(parts):
                centered(surf, part, T.YELLOW, y + 4 - 5 * (len(parts) - 1) + i * 10)
        hint = hint or ("" if notes else self.text)
        y += 26 if scale == 4 else 22
        parts = wrap(hint, T.SAFE_W)
        if len(parts) > 3:
            # Mais de 3 linhas: duas quebradas e a terceira leva o resto, que
            # corre inteiro (a dica nunca e cortada).
            parts = parts[:2] + [" ".join(parts[2:])]
        for i, line in enumerate(parts):
            if y + i * 11 <= footer_y() - 12:
                if width(line) > T.SAFE_W:
                    scroll_text(surf, line, T.CYAN, T.SAFE_X, y + i * 11, T.SAFE_W, since=self.opened)
                else:
                    centered(surf, line, T.CYAN, y + i * 11)

        if scale == 4:
            for i in range(n):
                color = T.PINK if i == self.cursor else T.LINE
                pygame.draw.rect(surf, color, (T.WIDTH // 2 - n * 5 + 2 + i * 10, T.HEIGHT - 40, 6, 6))
        if self.title in MAIN_MENUS:
            # O uso da rede, a esquerda dos pontos.
            net_usage(surf, T.SAFE_X, T.HEIGHT - 41, T.WIDTH // 2 - n * 5 - 8)
        if self.title == "FliperOS" and ctx.get("version"):
            text(surf, "V" + ctx["version"], T.LINE, T.SAFE_X + T.SAFE_W, T.HEIGHT - 41, right=True)

    def draw_list(self, surf, ctx):
        keys = [("ENTER", "OK"), ("ESC", "BACK")]
        if self.mode == "check":
            keys.insert(0, ("SPACE", "MARK"))
        frame(surf, ctx, self.title, keys)
        y0 = CONTENT_Y
        hints = any(e[2] for e in self.entries)
        bottom = hint_y() - 6 if hints else footer_y() - 8
        if not hints and (self.fixed or any(width(e[1]) > T.SAFE_W - 46 for e in self.entries)):
            # Ha rotulos cortados: sobra espaco para o do cursor, inteiro (no
            # seletor de pastas, sempre: a altura nao muda de uma pasta a outra).
            bottom -= 24
        if self.text and self.fixed:
            # O seletor: o texto e o caminho num espaco fixo (FIXED_TEXT_ROWS
            # linhas); a lista comeca sempre no mesmo lugar.
            top = y0 + self.FIXED_TEXT_ROWS * TEXT_ROW + 4
            paragraph(surf, [self.text], y0, bottom=top - 4)
            y0 = top
        elif self.text:
            # O texto deixa pelo menos tres linhas para a lista.
            y0 = paragraph(surf, [self.text], y0, bottom=bottom - 3 * ROW - 4) + 4
        rows = max(1, (bottom - y0) // ROW)
        if self.cursor < self.top:
            self.top = self.cursor
        if self.cursor >= self.top + rows:
            self.top = self.cursor - rows + 1
        x = T.SAFE_X + 8
        w = T.SAFE_W - 24
        full = ""

        for i in range(self.top, min(len(self.entries), self.top + rows)):
            value, label, _ = self.entries[i]
            y = y0 + (i - self.top) * ROW
            selected = i == self.cursor
            if value != "sep":
                hit((x, y, w, ROW - 2), ("goto", i))
            if selected:
                block(surf, (x, y, w, ROW - 2), T.PINK, T.PURPLE)
            color = T.SPACE if selected else T.FG
            if self.mode == "menu":
                if selected:
                    pygame.draw.polygon(surf, T.SPACE, [(x + 5, y + 2), (x + 5, y + 9), (x + 9, y + 5)])
            else:
                on = value in self.marked
                pygame.draw.rect(surf, color if selected else T.COMMENT, (x + 4, y + 2, 8, 8), 1)
                if on:
                    pygame.draw.rect(surf, color if selected else T.GREEN, (x + 6, y + 4, 4, 4))
                    if not selected:
                        color = T.GREEN
            # O rotulo que nao cabe e cortado; o do cursor aparece inteiro
            # embaixo, no lugar da dica. O check de instalado fica no fim da
            # linha.
            room = w - 22 - (14 if value in self.installed or value in self.blocked else 0)
            lx = x + 18
            if value in self.row_icons:
                surf.blit(T.small_icon(self.row_icons[value]), (lx, y + 2))
                lx += 12
                room -= 12
            if width(label) > room:
                if selected:
                    full = label
                while width(label + "..") > room:
                    label = label[:-1]
                label += ".."
            text(surf, label, color, lx, y + 2)
            if value in self.blocked:
                cross(surf, x + w - 14, y, 10)
            if value in self.installed:
                check(surf, x + w - 14, y + 2)

        # A barra de rolagem de quando a lista nao cabe.
        if rows < len(self.entries):
            scrollbar(surf, x + w + 8, y0, rows * ROW - 2, self.top, rows, len(self.entries))

        if hints:
            for i, line in enumerate(wrap(self.entries[self.cursor][2], T.SAFE_W)[:3]):
                centered(surf, line, T.CYAN, hint_y() + i * 11)
        elif full:
            for i, line in enumerate(wrap(full, T.SAFE_W)[:2]):
                centered(surf, line, T.CYAN, bottom + 6 + i * 10)


class SlotGrid(Animated):
    """Setup > Joysticks > Controllers / Arcade panel > Map controllers: as vagas de player (Player 1
    a 8), duas por linha, cada uma um cartao com o selo do player, o desenho do controle (o painel
    com os botoes ou o joypad) e o nome, que corre inteiro no cartao escolhido. entries: (valor,
    "P1 [BT] nome", dica); a dica e "CHAVE: texto" (a chave e o visual: arcade6, pad:xbox...; o
    texto o tipo do controle) e, numa vaga vazia, so o texto. O valor de uma vaga com controle e
    "PLAYER@INDICE" (o indice do SDL de quem esta nela): outro controle segurando um botao nela a toma
    (os dois trocam)."""

    COLS = 2
    GAP = 4
    CARD_H = 44
    # Segurar um botao num cartao por tantos segundos poe aquele controle nesse player (num cartao
    # com outro controle, os dois trocam).
    HOLD = 1.2
    AXIS_PRESS = 0.6

    def __init__(self, title, entries, default=None):
        self.title = title
        self.entries = [(e[0], e[1], e[2] if len(e) > 2 else "") for e in entries]
        self.cursor = 0
        for i, e in enumerate(self.entries):
            if default is not None and e[0].split("@")[0] == str(default).split("@")[0]:
                self.cursor = i
        # watch: como no Menu, uma funcao olhada a cada segundo (joystick_signature).
        self.watch = None
        self._watched = (0.0, None)
        # O controle que esta sendo segurado num cartao vazio, desde quando, e se ja se soltou tudo
        # uma vez (o botao que abriu a tela nao conta).
        self.pressing = self.pressed_device
        self.hold_dev = None
        self.hold_since = None
        self.armed = False
        self.pads = {}
        # Enter de um controle que nao e o do cartao: abre o cartao ao soltar, ou toma a vaga se
        # segurou ate a barra encher.
        self.enter_wait = False

    @staticmethod
    def occupant(entry):
        """O indice do SDL do controle que esta na vaga (None: vazia, ou o encoder de teclado)."""
        index = entry[0].partition("@")[2]
        return int(index) if index.isdigit() else None

    def pressed_device(self, exclude=None, buttons_only=False):
        """O indice do SDL do primeiro controle com algo apertado agora (um botao, uma direcao ou um
        eixo fora do repouso), ou None. Os eixos de gatilho repousam em -1: o repouso e o da abertura.
        exclude: um indice que nao conta (o controle que ja esta na vaga); buttons_only: so botoes
        (num cartao ocupado, segurar o direcional para andar pela lista nao toma a vaga)."""
        try:
            if not pygame.joystick.get_init():
                pygame.joystick.init()
            count = pygame.joystick.get_count()
        except pygame.error:
            return None
        for i in range(count):
            if i == exclude:
                continue
            if i not in self.pads:
                try:
                    js = pygame.joystick.Joystick(i)
                    js.init()
                except pygame.error:
                    continue
                self.pads[i] = (js, [js.get_axis(a) for a in range(js.get_numaxes())])
            js, rest = self.pads[i]
            try:
                if (any(js.get_button(b) for b in range(js.get_numbuttons()))
                        or not buttons_only and (
                            any(js.get_hat(h) != (0, 0) for h in range(js.get_numhats()))
                            or any(abs(js.get_axis(a) - r) > self.AXIS_PRESS for a, r in enumerate(rest)))):
                    return i
            except pygame.error:
                continue
        return None

    def progress(self, now=None):
        """De 0 a 1: quanto falta para o controle segurado tomar o player do cartao."""
        if self.hold_since is None:
            return 0.0
        return min(1.0, ((now if now is not None else time.monotonic()) - self.hold_since) / self.HOLD)

    @staticmethod
    def parse(entry):
        """(player, Bluetooth?, nome, visual ou "", texto) de uma entrada."""
        value, label, hint = entry
        found = re.match(r"^P(\d+)( BT)? ?(.*)$", label)
        player, bt, name = (found.group(1), bool(found.group(2)), found.group(3)) if found else (value, False, label)
        key = re.match(r"^((?:pad:\w+)|(?:arcade\w+)): (.*)$", hint)
        return player, bt, name, key.group(1) if key else "", key.group(2) if key else hint

    def key(self, k):
        n = len(self.entries)
        if k in ("left", "right"):
            if self.cursor ^ 1 < n:
                self.cursor ^= 1
        elif k in ("up", "down"):
            self.cursor = (self.cursor + (-self.COLS if k == "up" else self.COLS)) % (n + n % self.COLS)
            if self.cursor >= n:
                self.cursor = (self.cursor + self.COLS) % (n + n % self.COLS) if k == "down" else n - 1
        elif k == "pgup":
            self.cursor = 0
        elif k == "pgdn":
            self.cursor = n - 1
        elif k == "esc":
            return ("back", None)
        elif k == "enter":
            # Um cartao vazio se define segurando um botao (a barra): o Enter nao faz nada nele.
            entry = self.entries[self.cursor]
            if self.parse(entry)[3]:
                # Num ocupado, o Enter vindo de outro controle espera: solto logo, abre o cartao;
                # segurado ate a barra encher, esse controle toma a vaga (tick).
                if self.pressing(self.occupant(entry), True) is not None:
                    self.enter_wait = True
                    return None
                return ("select", entry[0].split("@")[0])
        return None

    def tick(self):
        if self.watch:
            now = time.monotonic()
            at, seen = self._watched
            if now - at >= 1.0:
                current = self.watch()
                self._watched = (now, current)
                if at and current != seen:
                    return ("refresh", self.entries[self.cursor][0])
        # Segurar um botao num cartao: a barra enche e, cheia, o controle toma o player. Num cartao
        # ocupado so outro controle, e so com botao.
        entry = self.entries[self.cursor]
        taken = bool(self.parse(entry)[3])
        device = self.pressing(self.occupant(entry), True) if taken else self.pressing()
        if device is None:
            self.hold_dev = self.hold_since = None
            self.armed = True
            if self.enter_wait:
                self.enter_wait = False
                return ("select", entry[0].split("@")[0])
        elif self.armed or self.enter_wait:
            now = time.monotonic()
            if device != self.hold_dev:
                self.hold_dev, self.hold_since = device, now
            if self.progress(now) >= 1.0:
                self.hold_dev = self.hold_since = None
                self.armed = self.enter_wait = False
                return ("select", "assign:%s:%d" % (entry[0].split("@")[0], device))
        if self.hold_since is not None:
            return "redraw"
        return Animated.tick(self)

    def art(self, surf, visual, x, y, w, h, lit=False):
        """O desenho minimalista do controle na area (x, y, w, h): o painel de arcade com os botoes do
        formato, so aneis, na posicao do guia e em escala para caber; o joypad, a cruz e os quatro
        botoes."""
        if visual.startswith("pad:"):
            cy = y + h // 2
            ink = T.PINK if lit else T.COMMENT
            cx = x + w // 4 + 1
            for rect in ((cx - 7, cy - 2, 14, 4), (cx - 2, cy - 7, 4, 14)):
                pygame.draw.rect(surf, ink, rect, 1)
            pygame.draw.rect(surf, T.BG_DEEP if not lit else shade(T.PINK, 0.45), (cx - 1, cy - 1, 2, 2))
            bx = x + w - w // 4 - 1
            for dx, dy in ((0, -6), (0, 6), (-6, 0), (6, 0)):
                pygame.draw.circle(surf, ink, (bx + dx, cy + dy), 3, 1)
            return
        if visual not in SHAPE_LAYOUT:
            return
        import fepads
        buttons, pts, (r, lift), box = shape_geometry(visual, 1.0)
        f = min(w / (box[2] - box[0]), h / (box[3] - box[1]))
        mx, my = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        neo = {role: color for role, _, _, _, color, _, _ in fepads.NEOGEO} if visual == "arcade4" else {}
        for n, b in enumerate(buttons):
            bx, by = round(x + w / 2 + (pts[b][0] - mx) * f), round(y + h / 2 + (pts[b][1] - my) * f)
            color = neo.get("abcd"[n], PANEL_CAPS[n]) if neo else PANEL_CAPS[n]
            pygame.draw.circle(surf, color, (bx, by), max(2, round(r * f)), 1)

    @staticmethod
    def fit(s, room):
        """O texto em room pixels, cortado com ".." (o do cartao escolhido corre inteiro)."""
        if width(s) <= room:
            return s
        while len(s) > 1 and width(s + "..") > room:
            s = s[:-1]
        return s + ".."

    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("ARROWS", "SELECT"), ("ENTER", "OK"), ("ESC", "BACK")])
        n = len(self.entries)
        rows = (n + self.COLS - 1) // self.COLS
        y0, bottom = CONTENT_Y, footer_y() - 8
        card_h = min(self.CARD_H, (bottom - y0 - (rows - 1) * self.GAP) // rows)
        card_w = (T.SAFE_W - 8 - self.GAP) // self.COLS
        x0 = T.SAFE_X + 4
        art_w = card_w * 9 // 25
        for i, entry in enumerate(self.entries):
            player, bt, name, visual, info = self.parse(entry)
            x = x0 + (i % self.COLS) * (card_w + self.GAP)
            y = y0 + (i // self.COLS) * (card_h + self.GAP)
            on, selected = bool(visual), i == self.cursor
            fill = shade(T.PINK, 0.45) if selected else T.BG_DEEP
            pygame.draw.rect(surf, fill, (x, y, card_w, card_h), border_radius=3)
            pygame.draw.rect(surf, T.PINK if selected else (T.PURPLE if on else T.LINE), (x, y, card_w, card_h),
                             2 if selected else 1, border_radius=3)
            if on:
                self.art(surf, visual, x + 4, y + 4, art_w - 4, card_h - 8, selected)
            else:
                # O + grande do cartao vazio: dois tracos de 3 pixels.
                mx, my, arm = x + art_w // 2, y + card_h // 2, min(10, card_h // 3)
                ink = T.PINK if selected else T.COMMENT
                pygame.draw.rect(surf, ink, (mx - arm, my - 1, 2 * arm + 1, 3))
                pygame.draw.rect(surf, ink, (mx - 1, my - arm, 3, 2 * arm + 1))
            tx, room = x + art_w + 6, card_w - art_w - 12
            # A linha de cima: o selo do player (aceso com controle), o tipo e o com fio ou sem fio.
            pygame.draw.rect(surf, T.PINK if on else T.LINE, (tx, y + 5, 22, 11), border_radius=5)
            label = "%sP" % player
            text(surf, label, T.BG_DEEP if on else T.COMMENT, tx + 11 - width(label) // 2, y + 7)
            if on:
                if info.endswith("MAME keys"):
                    text(surf, "KEYS", T.CYAN if selected else T.COMMENT, tx + 28, y + 7)
                elif info.endswith("Bluetooth") or bt:
                    surf.blit(T.small_icon("wireless"), (tx + 28, y + 7))
                else:
                    surf.blit(T.small_icon("wired"), (tx + 28, y + 7))
            # A de baixo: o nome, que corre inteiro no cartao escolhido.
            color = T.SPACE if selected else (T.FG if on else T.COMMENT)
            if selected and (not on or self.hold_since is not None):
                # Segurar um botao por um tempo define o player: o texto pequeno e a barra que enche
                # (num cartao com controle, so enquanto outro controle segura).
                import tiny
                tiny.centered(surf, "HOLD A BUTTON TO SET", T.CYAN, tx + room // 2, y + card_h - 19)
                pygame.draw.rect(surf, T.LINE, (tx, y + card_h - 10, room, 5), 1)
                fill = round((room - 2) * self.progress())
                if fill:
                    surf.fill(T.PINK, (tx + 1, y + card_h - 9, fill, 3))
                continue
            shown = name if on else "empty"
            if selected:
                scroll_text(surf, shown, color, tx, y + card_h - 15, room)
            else:
                text(surf, self.fit(shown, room), color, tx, y + card_h - 15)


class YesNo:
    """ui_yesno e ui_choice2: a pergunta e dois botoes."""

    def __init__(self, title, lines, default="yes", yes="YES", no="NO", icon=None):
        self.title = title
        self.lines = lines
        self.labels = (yes, no)
        self.icon = icon
        self.choice = 0 if default == "yes" else 1

    def key(self, k):
        if k in ("goto:0", "goto:1"):
            self.choice = int(k[5:])
        elif k in ("left", "right", "up", "down"):
            self.choice ^= 1
        elif k == "esc":
            return ("back", None)
        elif k == "enter":
            return ("select", "yes" if self.choice == 0 else "no")
        return None

    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("< >", "SELECT"), ("ENTER", "OK"), ("ESC", "BACK")])
        img = T.icon(self.icon, 2) if self.icon else None
        if img:
            surf.blit(img, ((T.WIDTH - 32) // 2, 38))
        # Um sim/nao (o segundo e NO ou CANCEL) leva o visto verde e o X
        # vermelho, como todo par sim/nao do FliperOS; uma escolha entre duas
        # coisas (ui_choice2 com outros nomes) fica so com o texto.
        icons = ("ok", "cancel") if self.labels[1].upper() in ("NO", "CANCEL") else (None, None)
        w = max(80, max(width(label) for label in self.labels) + 16 + (20 if icons[0] else 0))
        if 2 * w + 16 <= T.SAFE_W:
            y = body(surf, self.lines)
            button(surf, self.labels[0], T.WIDTH // 2 - w // 2 - 8, y, self.choice == 0, w, icons[0], ("goto", 0))
            button(surf, self.labels[1], T.WIDTH // 2 + w // 2 + 8, y, self.choice == 1, w, icons[1], ("goto", 1))
        else:
            # Rotulos longos: um botao embaixo do outro.
            y = body(surf, self.lines, 46)
            w = min(w, T.SAFE_W)
            button(surf, self.labels[0], T.WIDTH // 2, y, self.choice == 0, w, icons[0], ("goto", 0))
            button(surf, self.labels[1], T.WIDTH // 2, y + 26, self.choice == 1, w, icons[1], ("goto", 1))


class WizardStep(Animated):
    """ui_wizard: um passo do assistente do primeiro boot. A lista dos passos
    ao lado (em pe, uma faixa de icones em cima) com o feito, o pulado e o da
    vez, e o cartao do passo: o icone, o nome, o que vale agora (lines), a
    explicacao na letra pequena e os botoes um embaixo do outro. steps:
    [(id, rotulo, icone, estado)]; buttons: [(valor, rotulo)]."""

    PITCH = 11

    def __init__(self, title, icon, current, place, lines, about, steps, buttons):
        self.title = title
        self.icon = icon
        self.current = current
        self.place = place
        self.lines = lines
        self.about = about
        self.steps = steps
        self.buttons = buttons
        self.choice = 0

    def key(self, k):
        if k.startswith("goto:"):
            self.choice = min(int(k[5:]), len(self.buttons) - 1)
        elif k in ("up", "left"):
            self.choice = (self.choice - 1) % len(self.buttons)
        elif k in ("down", "right"):
            self.choice = (self.choice + 1) % len(self.buttons)
        elif k == "enter":
            return ("select", self.buttons[self.choice][0])
        elif k == "esc":
            return ("back", None)
        return None

    def side(self, surf, y):
        """A lista dos passos, com o alto em y; devolve o retangulo do cartao."""
        bottom = footer_y() - 11
        pitch = min(14, max(self.PITCH, (bottom - y) // max(1, len(self.steps))))
        for i, (ident, label, _, state) in enumerate(self.steps):
            row = y + i * pitch
            here = ident == self.current
            if here:
                pygame.draw.rect(surf, T.PINK, (T.SAFE_X, row - 1, 100, 10))
            if state == "done" and not here:
                check(surf, T.SAFE_X + 2, row)
            elif state == "skipped" and not here:
                pygame.draw.rect(surf, T.COMMENT, (T.SAFE_X + 3, row + 3, 6, 2))
            else:
                pygame.draw.rect(surf, T.SPACE if here else T.LINE, (T.SAFE_X + 4, row + 2, 4, 4))
            text(surf, label, T.SPACE if here else T.COMMENT if state else T.FG, T.SAFE_X + 16, row)
        x = T.SAFE_X + 108
        return x, y - 1, T.WIDTH - T.SAFE_X - 2 - x, bottom - y

    def strip(self, surf, y):
        """Em pe: os icones dos passos em linhas de 8; devolve o cartao."""
        cell = 27
        x0 = (T.WIDTH - 8 * cell + 1) // 2
        for i, (ident, _, icon, state) in enumerate(self.steps):
            x, top = x0 + i % 8 * cell, y + i // 8 * cell
            here = ident == self.current
            pygame.draw.rect(surf, T.BG_DEEP, (x, top, 26, 26))
            img = T.icon(icon, 1)
            if img:
                if not here:
                    img = img.copy()
                    img.set_alpha(110)
                surf.blit(img, (x + 13 - img.get_width() // 2, top + 13 - img.get_height() // 2))
            pygame.draw.rect(surf, T.PINK if here else T.LINE, (x, top, 26, 26), 2 if here else 1)
            if state == "done":
                check(surf, x + 15, top + 17)
            elif state == "skipped":
                pygame.draw.rect(surf, T.COMMENT, (x + 17, top + 20, 6, 2))
        top = y + (len(self.steps) + 7) // 8 * cell + 6
        return T.SAFE_X, top, T.SAFE_W - 2, footer_y() - 10 - top

    def draw(self, surf, ctx):
        import tiny
        frame(surf, ctx, "Setup wizard", [("ENTER", "OK"), ("ESC", "BACK")])
        x, y, w, h = self.strip(surf, 36) if T.VERTICAL else self.side(surf, 34)
        block(surf, (x, y, w, h), T.BG_DEEP, T.PURPLE)
        pygame.draw.rect(surf, T.LINE, (x, y, w, h), 1)
        img = T.icon(self.icon, 2)
        if img:
            surf.blit(img, (x + 24 - img.get_width() // 2, y + 23 - img.get_height() // 2))
        scroll_text(surf, self.title.upper(), T.YELLOW, x + 48, y + (11 if self.place else 19), w - 56)
        if self.place:
            text(surf, self.place, T.COMMENT, x + 48, y + 25)
        # Os botoes encostados no pe do cartao; o que sobra acima deles e do texto.
        top = y + h - 4 - 23 * len(self.buttons)
        for i, (_, label) in enumerate(self.buttons):
            button(surf, label.upper(), x + w // 2, top + i * 23, i == self.choice, min(w - 24, 150), target=("goto", i))
        row = y + 47
        about = tiny_wrap(self.about, w - 16)
        # Uma linha comprida quebra enquanto couber no cartao; senao ela corre.
        room = max(1, (top - 5 - row - 7 * len(about)) // 11)
        lines = [(part, color) for line, color in self.lines for part in wrap(line, w - 16)]
        for line, color in (lines if len(lines) <= room else self.lines[:3]):
            scroll_text(surf, line, color, x + 8, row, w - 16)
            row += 11
        row += 3
        shown, _, _ = tiny_page(about, max(1, (top - 2 - row) // 7))
        for line in shown:
            tiny.text(surf, line, T.CYAN, x + 8, row)
            row += 7


class Message:
    """ui_msg (espera o Enter) e, com kind="error", o aviso de falha. Com
    wait=False e o ui_info: so o texto, sem botao (um "aguarde...")."""

    def __init__(self, title, lines, kind="info", wait=True):
        self.title = title
        self.lines = lines
        self.kind = kind
        self.wait = wait

    def key(self, k):
        if k in ("enter", "esc"):
            return ("back", None)
        return None

    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("ENTER", "OK")] if self.wait else [], self.kind == "error")
        y = body(surf, self.lines)
        if self.wait:
            button(surf, "OK", T.WIDTH // 2, y, True, target="enter")


class Input:
    """ui_input: um campo de texto. O cursor e fixo, nao pisca. Com action
    (valor, rotulo, explicacao), ou uma lista delas, ha botoes lado a lado
    embaixo do campo: cima e baixo vao do campo aos botoes, esquerda e
    direita trocam de botao, e o Enter num botao devolve o valor dele. A
    explicacao embaixo e a do botao escolhido.

    keyboard: um teclado na tela embaixo do campo, para o controle (como o
    Rename do frontend). As setas andam pelas teclas e o Enter (botao 1)
    digita a tecla; SHIFT troca minusculas por maiusculas e simbolos, SHOW
    mostra a senha e OK confirma. Quem digita num teclado de verdade digita
    direto, e ai o Enter confirma. Sem botoes, o teclado fica aberto; com
    botoes, o Enter no campo o abre (no lugar dos botoes) e o Esc o fecha."""

    KB_ROWS = (("1234567890", "qwertyuiop", "asdfghjkl-", "zxcvbnm.@_"),
               ("!#$%&*()+=", "QWERTYUIOP", "ASDFGHJKL:", "ZXCVBNM,?/"))
    # A ultima fileira: rotulo e largura (em teclas de 1/10 da fileira).
    KB_LAST = (("SHIFT", 2), ("SPACE", 3), ("DEL", 2), ("SHOW", 1.5), ("OK", 1.5))

    def __init__(self, title, lines, value="", password=False, action=None, focus=0, keyboard=False):
        self.title = title
        self.lines = lines
        self.value = value
        self.password = password
        self.actions = [] if not action else list(action) if isinstance(action, list) else [action]
        self.action = self.actions[0] if self.actions else None
        self.focus = min(focus, len(self.actions))    # 0: o campo; 1...: os botoes
        # O teclado na tela: sempre aberto num campo sem botoes; com botoes,
        # aberto pelo Enter no campo (kb_allowed).
        self.kb_allowed = keyboard
        self.keyboard = keyboard and not self.actions
        self.kb = (1, 0)          # fileira e coluna (na ultima, o indice em KB_LAST)
        self.shift = False
        self.show = False
        self.typed = False        # algo veio de um teclado de verdade

    def kb_key(self, k):
        r, c = self.kb
        last = len(self.KB_LAST)
        if k in ("up", "down"):
            nr = (r + (1 if k == "down" else -1)) % 5
            # Da fileira de baixo para as outras (e de volta), a coluna mais perto.
            if nr == 4:
                c = min(last - 1, c * last // 10)
            elif r == 4:
                c = min(9, round((c + 0.5) * 10 / last))
            r = nr
        elif k in ("left", "right"):
            c = (c + (1 if k == "right" else -1)) % (last if r == 4 else 10)
        elif k == "enter" and self.typed:
            return ("select", self.value)
        elif k == "enter":
            if r < 4:
                self.value += self.KB_ROWS[self.shift][r][c]
            else:
                label = self.KB_LAST[c][0]
                if label == "OK":
                    return ("select", self.value)
                if label == "SHIFT":
                    self.shift = not self.shift
                elif label == "SPACE":
                    self.value += " "
                elif label == "DEL":
                    self.value = self.value[:-1]
                else:
                    self.show = not self.show
        elif k == "backspace":
            self.value = self.value[:-1]
        elif len(k) == 1:
            self.value += k
            self.typed = True
        self.kb = (r, c)
        return None

    def key(self, k):
        if k == "esc":
            if self.keyboard and self.actions:
                # O teclado aberto pelo Enter fecha; os botoes voltam.
                self.keyboard = False
                return None
            return ("back", None)
        if self.keyboard:
            return self.kb_key(k)
        n = len(self.actions)
        if n and k in ("up", "down", "left", "right"):
            # Lado a lado: cima e baixo vao do campo aos botoes, esquerda e
            # direita trocam de botao. Empilhados: cima e baixo andam pela
            # pilha (do primeiro botao, cima volta ao campo).
            stacked = getattr(self, "stacked", False)
            if k in ("left", "right"):
                if self.focus and n > 1:
                    self.focus = (self.focus - 1 + (1 if k == "right" else -1)) % n + 1
            elif not stacked:
                self.focus = 0 if self.focus else 1
            elif k == "down":
                self.focus = min(n, self.focus + 1)
            else:
                self.focus = max(0, self.focus - 1)
            return None
        if k == "enter":
            if not self.focus and self.kb_allowed and not self.typed:
                # O campo escolhido pelo controle: o teclado na tela abre.
                self.keyboard = True
                return None
            return ("select", self.actions[self.focus - 1][0] if self.focus else self.value)
        elif self.focus:
            return None
        elif k == "backspace":
            self.value = self.value[:-1]
        elif len(k) == 1:
            self.value += k
            self.typed = True
        return None

    def draw_keyboard(self, surf, y, ctx):
        kw = min(28, T.SAFE_W // 10)
        kh = 18
        x0 = (T.WIDTH - 10 * kw) // 2
        r0, c0 = self.kb
        rows = self.KB_ROWS[self.shift]

        def key(rect, label, on, color=T.LINE):
            block(surf, rect, T.BG_DEEP, T.PURPLE if on else None)
            if on:
                glow(surf, (rect[0] + 2, rect[1] + 2, rect[2] - 4, rect[3] - 4), ctx)
            pygame.draw.rect(surf, T.PINK if on else color, rect, 2 if on else 1)
            text(surf, label, T.FG if on else (color if color != T.LINE else T.COMMENT),
                 rect[0] + (rect[2] - width(label)) // 2 + 1, rect[1] + 5)

        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                key((x0 + c * kw, y + r * (kh + 2), kw - 3, kh), ch, (r, c) == (r0, c0))
        y += 4 * (kh + 2)
        x = x0
        for i, (label, units) in enumerate(self.KB_LAST):
            wd = round(units * kw)
            on_label = (label == "SHIFT" and self.shift) or (label == "SHOW" and self.show)
            color = T.GREEN if label == "OK" else (T.CYAN if on_label else T.LINE)
            key((x, y, wd - 3, kh), label, (r0, c0) == (4, i), color)
            x += wd

    def draw(self, surf, ctx):
        keys = [("ENTER", "OK"), ("ESC", "BACK")]
        if self.actions:
            keys.insert(0, ("ARROWS" if len(self.actions) > 1 else "UP DOWN", "SELECT"))
        if self.keyboard:
            keys = [("ARROWS", "KEY"), ("ENTER", "TYPE"), ("ESC", "CLOSE" if self.actions else "BACK")]
        elif self.kb_allowed and not self.focus:
            keys = [("UP DOWN", "SELECT"), ("ENTER", "KEYBOARD"), ("ESC", "BACK")]
        frame(surf, ctx, self.title, keys)
        if self.keyboard:
            y = paragraph(surf, self.lines, 34 + extra() // 2, bottom=60 + extra() // 2) + 4
        else:
            y = paragraph(surf, self.lines, (56 if self.actions else 80) + extra() // 2) + 12
        x = T.SAFE_X
        on = not self.focus
        block(surf, (x, y, T.SAFE_W - 2, 22), T.BG_DEEP, T.PURPLE if on else None)
        pygame.draw.rect(surf, T.PINK if on else T.LINE, (x, y, T.SAFE_W - 2, 22), 2 if on else 1)
        if self.keyboard:
            self.draw_keyboard(surf, y + 28, ctx)
        shown = "*" * len(self.value) if self.password and not self.show else self.value
        # Um texto longo (um magnet link) mostra so o fim, onde se digita.
        if width(shown) > T.SAFE_W - 32:
            while width(".." + shown) > T.SAFE_W - 32:
                shown = shown[1:]
            shown = ".." + shown
        w = text(surf, shown, T.FG, x + 8, y + 7)
        if on:
            pygame.draw.rect(surf, T.PINK, (x + 9 + w, y + 6, 7, 10))
        if self.actions and not self.keyboard:
            # Os botoes lado a lado, centrados (um embaixo do outro, se nao
            # cabem); a explicacao e a do escolhido.
            # Cada botao com o icone do que ele faz (o .torrent, o navegador).
            icons = [T.guess(label, "", "") or None for _, label, _ in self.actions]
            ws = [width(label) + (32 if len(self.actions) == 1 else 16) + (20 if ic else 0)
                  for (_, label, _), ic in zip(self.actions, icons)]
            gap = 8
            row = sum(ws) + gap * (len(ws) - 1) <= T.SAFE_W
            self.stacked = not row
            bx = T.WIDTH // 2 - (sum(ws) + gap * (len(ws) - 1)) // 2
            by = y + 40
            for i, ((_, label, _), bw, ic) in enumerate(zip(self.actions, ws, icons)):
                if row:
                    button(surf, label, bx + bw // 2, by, self.focus == i + 1, w=bw, icon=ic)
                    bx += bw + gap
                else:
                    button(surf, label, T.WIDTH // 2, by, self.focus == i + 1, w=bw, icon=ic)
                    by += 22
            about = self.actions[max(0, self.focus - 1)][2]
            paragraph(surf, [about], (y + 72) if row else (by + 10), T.CYAN)


class Progress:
    """A tela de progresso (screens/progress.sh): os passos, a barra e a
    ultima mensagem. steps: (rotulo, "done" | "run" | "todo" | "fail")."""

    def __init__(self, title, steps, pct, msg=""):
        self.title = title
        self.steps = steps
        self.pct = pct
        self.msg = msg

    def key(self, k):
        return ("back", None) if k == "esc" else None

    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [])
        x, y = T.SAFE_X + 24, 56 + extra() // 3
        for label, state in self.steps:
            color = {"done": T.GREEN, "run": T.YELLOW, "fail": T.RED}.get(state, T.COMMENT)
            if state == "run":
                pygame.draw.polygon(surf, T.PINK, [(x + 2, y), (x + 2, y + 7), (x + 6, y + 3)])
            elif state == "todo":
                pygame.draw.rect(surf, color, (x + 1, y + 1, 6, 6), 1)
            else:
                pygame.draw.rect(surf, color, (x + 1, y + 1, 6, 6))
            text(surf, label, color, x + 16, y)
            y += ROW
        # A barra em blocos: 24, com 2 pixels de espaco, uma cor do arco-iris
        # a cada 4; o bloco encolhe para caber na largura (em pe, 7).
        cell = min(12, (T.SAFE_W + 2) // 24)
        x, y = (T.WIDTH - 24 * cell + 2) // 2, 150 + extra() // 2
        full = round(self.pct * 24 / 100)
        for i in range(24):
            pygame.draw.rect(surf, RAINBOW[i // 4] if i < full else T.LINE, (x + i * cell, y, cell - 2, 12))
        pct = "%d%%" % self.pct
        name = big(pct, 2, T.YELLOW)
        surf.blit(name, ((T.WIDTH - name.get_width()) // 2, y + 22))
        centered(surf, wrap(self.msg, T.SAFE_W)[0], T.CYAN, y + 48)


def round_button(surf, cx, cy, r, state, label=""):
    """Um botao do painel: "done" (ja tem), "ask" (o da vez) ou "todo"."""
    if state == "ask":
        pygame.draw.circle(surf, T.PINK, (cx, cy), r + 3)
    if state == "todo":
        pygame.draw.circle(surf, T.SPACE, (cx, cy), r)
        pygame.draw.circle(surf, T.LINE, (cx, cy), r, 1)
    else:
        pygame.draw.circle(surf, T.YELLOW if state == "ask" else T.GREEN, (cx, cy), r)
    if label:
        text(surf, label, T.COMMENT if state == "todo" else T.SPACE, cx - width(label) // 2 + 1, cy - 4)


def layout_tile(order):
    """O icone de um layout no carrossel: o painel de 3x2 com o numero do
    botao do jogo em cada posicao usada (order: a posicao de cada botao)."""
    def draw(surf, x, y, scale):
        size = 16 * scale
        for pos in range(6):
            cx = x + size * (1 + 2 * (pos % 3)) // 6
            cy = y + size * (1 + pos // 3) // 3
            if pos + 1 in order:
                round_button(surf, cx, cy, scale * 2, "done", str(order.index(pos + 1) + 1) if scale > 2 else "")
            else:
                round_button(surf, cx, cy, scale * 2, "todo")
    return draw


# Os controles ligados, como o kernel os lista: muda quando um controle e
# ligado, pareado ou tirado (a lista do Button mapping se refaz).
INPUT_DEVICES = "/proc/bus/input/devices"


def joystick_signature(path=None):
    """(nome, handlers) de cada aparelho com um /dev/input/jsN."""
    import os
    out, name = [], ""
    try:
        with open(path or os.environ.get("FLIPEROS_INPUT_DEVICES", INPUT_DEVICES), errors="replace") as f:
            for line in f:
                if line.startswith("N: Name="):
                    name = line[8:].strip().strip('"')
                elif line.startswith("H: Handlers=") and re.search(r"\bjs\d+\b", line):
                    out.append((name, line[12:].strip()))
    except OSError:
        return ()
    return tuple(sorted(out))


# ── O painel de arcade (Button mapping) ─────────────────────────────

def shade(color, k):
    """A cor mais escura (k < 1) ou mais clara (k > 1, rumo ao branco)."""
    if k <= 1:
        return tuple(round(c * k) for c in color)
    return tuple(round(c + (255 - c) * (k - 1)) for c in color)


# As posicoes dos botoes de um painel de arcade: 1 2 3 7 em cima, 4 5 6 8
# embaixo, cada coluna um pouco mais alta ou baixa como os dedos pedem (o
# arco dos paineis Vewlix e Astro City). (coluna, linha) de b1 a b8.
PANEL_SPOTS = {1: (0, 0), 2: (1, 0), 3: (2, 0), 4: (0, 1), 5: (1, 1), 6: (2, 1), 7: (3, 0), 8: (3, 1)}
PANEL_ARC = [7, 0, 0, 4]
# As cores das tampas dos botoes num painel parado (o icone do numero de
# botoes): as de um painel classico.
PANEL_CAPS = [T.RED, T.YELLOW, T.GREEN, T.CYAN, T.PURPLE, T.PINK, T.ORANGE, T.FG]


def panel_spot(n, x, y, step, row):
    """O centro do botao n do painel com a coluna 1 em x e a linha de cima em y."""
    col, line = PANEL_SPOTS[n]
    return x + col * step, y + line * row + PANEL_ARC[col] * step // 34


def arcade_button(surf, cx, cy, r, state, label="", pulse=0.0, cap=None):
    """Um botao de arcade visto de cima: a sombra, o aro, a tampa concava e o
    brilho. state e "done" (verde), "ask" (amarelo, com o aro rosa pulsando),
    "todo" (apagado) ou "idle" (a cor cap, o painel parado)."""
    color = {"done": T.GREEN, "ask": T.YELLOW}.get(state, cap or T.LINE)
    if state == "todo":
        color = shade(T.LINE, 0.9)
    if state == "ask":
        pygame.draw.circle(surf, T.PINK, (cx, cy), r + 3 + round(2 * pulse))
        pygame.draw.circle(surf, T.BG_DEEP, (cx, cy), r + 2)
    pygame.draw.circle(surf, T.SPACE, (cx + 1, cy + 2), r)
    pygame.draw.circle(surf, shade(color, 0.55), (cx, cy), r)
    pygame.draw.circle(surf, color, (cx, cy), r - max(1, r // 5))
    # A tampa concava: mais escura em cima, a luz batendo embaixo.
    inner = max(2, r - max(2, r * 2 // 5))
    pygame.draw.circle(surf, shade(color, 0.8), (cx, cy), inner)
    pygame.draw.circle(surf, shade(color, 1.0), (cx, cy + 1), max(1, inner - 1))
    if r >= 6:
        pygame.draw.circle(surf, shade(color, 1.45), (cx - r // 3, cy - r // 3), max(1, r // 6))
    if label:
        ink = T.COMMENT if state == "todo" else T.SPACE
        text(surf, label, ink, cx - width(label) // 2 + 1, cy - 3)


def bat_top(surf, cx, cy, r, tilt=(0, 0), color=T.RED):
    """A alavanca bat-top vista de cima: a arruela preta, a haste e a bola,
    inclinada (tilt) para o lado pedido."""
    pygame.draw.circle(surf, T.SPACE, (cx, cy + r // 2), r + r // 2)
    pygame.draw.circle(surf, shade(T.LINE, 0.7), (cx, cy + r // 2), r + r // 2, max(1, r // 6))
    bx, by = cx + tilt[0] * r // 2, cy - r // 2 + tilt[1] * r // 2
    pygame.draw.line(surf, shade(T.FG, 0.6), (cx, cy + r // 2), (bx, by), max(2, r // 3))
    pygame.draw.circle(surf, T.SPACE, (bx + 1, by + 2), r)
    pygame.draw.circle(surf, shade(color, 0.6), (bx, by), r)
    pygame.draw.circle(surf, color, (bx - 1, by - 1), r - max(1, r // 4))
    pygame.draw.circle(surf, shade(color, 1.6), (bx - r // 3, by - r // 3), max(1, r // 4))


def panel_tile(count):
    """O icone de um painel de `count` botoes (1 a 8) no carrossel: a alavanca
    e os botoes nas cores de um painel classico, no arco do painel."""
    def draw(surf, x, y, scale):
        size = 16 * scale
        top = y + size // 5
        h = size * 3 // 5
        pygame.draw.rect(surf, shade(T.PURPLE, 0.45), (x, top + 2, size, h), border_radius=max(1, scale))
        pygame.draw.rect(surf, T.BG_DEEP, (x, top, size, h), border_radius=max(1, scale))
        pygame.draw.rect(surf, T.PURPLE, (x, top, size, h), max(1, scale // 2), border_radius=max(1, scale))
        r = max(1, size // 14)
        bat_top(surf, x + size * 3 // 16, top + h * 9 // 16, max(2, size // 11))
        step = size * 3 // 16
        for n in range(1, count + 1):
            cx, cy = panel_spot(n, x + size * 7 // 16, top + h * 5 // 16, step, h * 3 // 8)
            arcade_button(surf, cx, cy, r + 1, "idle", "", cap=PANEL_CAPS[n - 1])
    return draw


# O formato do guia do frontend (feview.PANEL_LAYOUTS) de cada visual de painel do Visual layout.
# O de 8 botoes desenha o de 6 (o guia so tem os botoes 1 a 6).
SHAPE_LAYOUT = {"arcade6": "6", "arcade8": "6", "arcade4": "4", "arcade3": "3", "arcade2": "2",
                "arcade2v": "2v", "arcade1": "1"}


def shape_geometry(visual, k):
    """Os botoes de um formato de painel na escala k (1 = o tamanho do guia do frontend):
    (lista dos comandos "b1"..., {comando: (x, y)} do centro do topo de cada um a partir do meio
    do painel, (raio, altura do lado), (esquerda, cima, direita, baixo) do que todos ocupam).
    O mesmo desenho do guia (feview.panel_slots, com o arco do meio mais alto); o painel de 8 botoes
    tem o 7 e o 8 no fim de cada fileira (1 2 3 7 em cima, 4 5 6 8 embaixo, como no Button mapping)."""
    import feview
    layout = SHAPE_LAYOUT[visual]
    count = 8 if visual == "arcade8" else feview.PANEL_COUNT[layout]
    buttons = ["b%d" % n for n in range(1, count + 1)]
    # O aro escuro de baixo de cada botao (button3d) tem 4 pixels de folga que nao crescem com a
    # escala: o passo e maior que o do guia e o raio cabe dentro dele, para os aros de dois
    # botoes lado a lado nunca se encostarem.
    step = max(8, round(34 * k))
    r = max(3, min(round(12 * k), step // 2 - 5))
    lift = max(1, round(feview.LIFT * k))
    ry = round(r * feview.FLAT)
    if count == 8:
        spots = [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (3, 0), (3, 1)]
        pts = {"b%d" % (n + 1): (round((col - 1.5) * step), row * 32 - (3 if col in (1, 2) else 0))
               for n, (col, row) in enumerate(spots)}
    else:
        slots = feview.panel_slots(layout, [1, 2, 3, 4, 5, 6], buttons, step)
        pts = {b: (dx, dy - raised) for b, (dx, dy, raised, _, _) in slots.items()}
    minx, maxx = min(p[0] for p in pts.values()), max(p[0] for p in pts.values())
    miny, maxy = min(p[1] for p in pts.values()), max(p[1] for p in pts.values())
    return buttons, pts, (r, lift), (minx - r - 4, miny - ry - 4, maxx + r + 4, maxy + lift + ry + 4)


def shape_tile(visual):
    """O icone de um formato de painel (arcade6, arcade4, arcade2v...): so os botoes, como o
    guia do frontend (feview.draw_guide) os desenha, em perspectiva (feview.button3d) nas
    posicoes de shape_geometry. Sem o direcional."""
    def draw(surf, x, y, scale, width=None):
        import feview
        size = 16 * scale
        wide = width or size
        # So os botoes (sem o direcional): a escala em que cabem no icone, e o desenho no meio dele.
        box = shape_geometry(visual, 1.0)[3]
        k = min((wide - 2 * scale) / (box[2] - box[0]), (size * 4 // 5) / (box[3] - box[1]), 1.25)
        buttons, pts, (r, lift), box = shape_geometry(visual, k)
        ox = x + wide // 2 - (box[0] + box[2]) // 2
        oy = y + size // 2 - (box[1] + box[3]) // 2
        # O 4 em linha e o do Neo Geo MVS: os botoes A, B, C e D nas cores e com as letras dele.
        neo = {}
        if visual == "arcade4":
            import fepads
            neo = {role: (color, glyph) for role, _, _, _, color, glyph, _ in fepads.NEOGEO}
        for n, b in enumerate(buttons):
            cx, cy = ox + pts[b][0], oy + pts[b][1]
            color, glyph = neo.get("abcd"[n], (PANEL_CAPS[n], "")) if neo else (PANEL_CAPS[n], "")
            feview.button3d(surf, cx, cy, r, color, lift)
            if glyph:
                fepads.letter(surf, cx, cy, glyph, fepads.WHITE, 2 if r >= 12 else 1)
    return draw


class Picker:
    """Um seletor visual < [desenho] >: o desenho da opcao no meio, uma seta de cada
    lado, o nome embaixo e a dica; esquerda e direita trocam (dando a volta), Enter
    escolhe e Esc volta. entries: (valor, rotulo, dica); tiles: {valor: desenho(surf,
    x, y, escala)}, os mesmos do carrossel (panel_tile, pad_tile, layout_tile). Serve
    o Visual layout (os paineis e os joypads) e o Buttons layout (por numero de
    botoes)."""

    SCALE = 5                  # o desenho: 16 x 5 = 80 pixels

    def __init__(self, title, entries, default=None, text="", tiles=None, wide=False):
        self.title = title
        self.text = text
        # wide: a caixa do desenho com o dobro da largura (o Visual layout: um painel de
        # quatro botoes em linha e um joypad sao largos); os desenhos recebem a largura.
        self.wide = wide
        self.entries = [(e[0], e[1], e[2] if len(e) > 2 else "") for e in entries if e[0] != "return"]
        self.tiles = tiles or {}
        self.cursor = next((i for i, e in enumerate(self.entries) if e[0] == default), 0)

    def key(self, k):
        n = len(self.entries)
        if k in ("left", "up"):
            self.cursor = (self.cursor - 1) % n
        elif k in ("right", "down"):
            self.cursor = (self.cursor + 1) % n
        elif k == "esc":
            return ("back", None)
        elif k == "enter":
            return ("select", self.entries[self.cursor][0])
        return None

    @landscape
    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("< >", "CHANGE"), ("ENTER", "OK"), ("ESC", "BACK")])
        value, label, hint = self.entries[self.cursor]
        for i, line in enumerate(wrap(self.text, T.SAFE_W)[:2]):
            centered(surf, line, T.PINK, 34 + i * 11)
        size = 16 * self.SCALE
        box = size + 8
        boxw = size * 2 + 8 if self.wide else box
        left, top = (T.WIDTH - boxw) // 2, 58
        block(surf, (left, top, boxw, box), T.BG_DEEP, T.PURPLE)
        draw = self.tiles.get(value)
        if draw:
            if self.wide:
                draw(surf, left + 4, top + 4, self.SCALE, boxw - 8)
            else:
                draw(surf, left + 4, top + 4, self.SCALE)
        pygame.draw.rect(surf, T.PINK, (left, top, boxw, box), 2)
        # As setas dos lados.
        mid = top + box // 2
        for side, x in ((-1, left - 26), (1, left + boxw + 26)):
            pygame.draw.polygon(surf, T.PINK, [(x - 8 * side, mid - 12), (x + 4 * side, mid), (x - 8 * side, mid + 12)])
        text_label = label.upper()
        scale = 2 if width(text_label) * 2 <= T.SAFE_W else 1
        name = big(text_label, scale, LABEL)
        nx = (T.WIDTH - name.get_width()) // 2
        surf.blit(big(text_label, scale, (0x80, 0x30, 0x60)), (nx + 2, 154))
        surf.blit(name, (nx, 152))
        count = len(self.entries)
        for i in range(count):
            pygame.draw.rect(surf, T.PINK if i == self.cursor else T.LINE,
                             (T.WIDTH // 2 - count * 5 + 2 + i * 10, 176, 6, 6))
        for i, line in enumerate(wrap(hint, T.SAFE_W)[:2]):
            centered(surf, line, T.CYAN, 190 + i * 11)


class MarqueePicker(Picker):
    """Setup > Marquee > Game name: o seletor < tema > com a previa. O painel de LED
    (128x32, cada ponto um LED) desenhado na tela toca o tema sob o cursor, com um
    nome curto e um comprido alternados; o ZeDMD de verdade toca junto (serve.py
    marquee). Os quadros sao os do proprio config/fliperos-dmd (game_intro e
    title_frames), feitos numa thread: a tela mostra o que o painel vai mostrar."""

    SAMPLES = ("Street Fighter Alpha 2", "Teenage Mutant Ninja Turtles IV: Turtles in Time")
    PANEL = (128, 32)
    DOT = 2                    # cada LED: 2x2 pontos na tela (o painel: 256x64)
    _dmd = None

    # O campo do seletor (UI_STYLE marquee-CAMPO) e onde o valor sob o cursor entra
    # nas configuracoes de cor (modo, cor) do fliperos-dmd.
    LOOK_FIELDS = {"mode": 0, "mono": 1}
    # Os da arte (marquee_fit, marquee_logo: a saturacao, marquee_sat_method).
    ART_FIELDS = {"fit": 0, "logo": 1, "sat_method": 2}

    def __init__(self, title, entries, default=None, text="", field="theme"):
        super().__init__(title, entries, default, text)
        self.field = field
        self.frames = {}       # (tema, cor, amostra) -> [(bytes, ms)]
        self.surfaces = {}
        self.busy = set()
        self.sample = 0
        self.started = time.monotonic()
        self.shown = None
        self.error = ""

    @classmethod
    def dmd(cls):
        """O config/fliperos-dmd como modulo (o do sistema, ou o do repositorio)."""
        if cls._dmd is None:
            import importlib.machinery
            import importlib.util
            here = os.path.dirname(os.path.abspath(__file__))
            path = next((p for p in (os.environ.get("FLIPEROS_DMD", ""), "/opt/fliperos/bin/fliperos-dmd",
                                     os.path.join(here, "..", "..", "config", "fliperos-dmd")) if p and os.path.isfile(p)),
                        None)
            if path is None:
                raise ImportError("fliperos-dmd")
            loader = importlib.machinery.SourceFileLoader("fliperos_dmd", path)
            spec = importlib.util.spec_from_loader("fliperos_dmd", loader)
            mod = importlib.util.module_from_spec(spec)
            loader.exec_module(mod)
            if mod.Image is None:
                raise ImportError("python3-pil")
            cls._dmd = mod
        return cls._dmd

    def theme(self):
        """O tema da previa: o sob o cursor, ou (nos seletores de cor) o gravado."""
        if self.field == "theme":
            return self.entries[self.cursor][0]
        try:
            return self.dmd().theme_of()
        except Exception:
            return "decode"

    def look(self):
        """(modo, cor) da previa: os gravados com o valor sob o cursor. A cor
        monocromatica mostra o modo mono."""
        try:
            settings = list(self.dmd().look_settings())
        except Exception:
            settings = ["color", "orange"]
        at = self.LOOK_FIELDS.get(self.field)
        if at is not None:
            settings[at] = self.entries[self.cursor][0]
            if self.field == "mono":
                settings[0] = "mono"
        return tuple(settings)

    def art(self):
        """(tamanho, saturacao, metodo) da arte na previa: os gravados com o valor
        sob o cursor. No metodo com a saturacao desligada, a Medium: senao o
        metodo nao muda nada na previa."""
        try:
            settings = list(self.dmd().art_settings())
        except Exception:
            settings = ["contain", "off", "natural"]
        if self.field == "sat_method" and settings[1] == "off":
            settings[1] = "medium"
        at = self.ART_FIELDS.get(self.field)
        if at is not None:
            settings[at] = self.entries[self.cursor][0]
        return tuple(settings)

    def art_paths(self):
        """As artes de jogo da previa (as mesmas do fliperos-dmd preview art)."""
        if getattr(self, "_arts", None) is None:
            self._arts = self.dmd().preview_arts()
        return self._arts

    def preview_args(self):
        """O que o serve.py manda ao fliperos-marquee preview (o ZeDMD de verdade)."""
        if self.field == "theme":
            return (self.theme(), "off")
        return ("art", ":".join(self.art()), ":".join(self.look()))

    def render(self, key):
        """Os quadros de um tema com um nome e uma cor (na thread)."""
        theme, settings, art, n = key
        try:
            mod = self.dmd()
            # As imagens (o tamanho, o destaque e as cores): a arte de um jogo.
            arts = self.art_paths() if self.field != "theme" else []
            if arts:
                frames = mod.image_frames(arts[n % len(arts)], art, settings)
                self.frames[key] = [(frames[0][0], 2500)] if len(frames) == 1 else frames
                return
            title = self.SAMPLES[n]
            frames = mod.game_intro(title, "", theme, False)
            steady = mod.title_frames(title, mod.COLOR["game"])
            frames = frames + [(steady[0][0], 1800)] if steady else frames
            self.frames[key] = frames or [(bytes(128 * 32 * 3), 1000)]
        except Exception as error:      # sem o Pillow, um fliperos-dmd velho
            self.error = "NO PREVIEW: %s" % error
            self.frames[key] = []
        finally:
            self.busy.discard(key)

    def want(self, key):
        if key in self.frames or key in self.busy:
            return
        import threading
        self.busy.add(key)
        threading.Thread(target=self.render, args=(key,), daemon=True).start()

    def key(self, k):
        before = self.cursor
        result = super().key(k)
        if self.cursor != before:
            self.started, self.sample, self.shown = time.monotonic(), 0, None
        return result

    def current(self):
        """(indice do quadro, quadros) agora; no fim, a proxima amostra."""
        theme, settings, art = self.theme(), self.look(), self.art()
        key = (theme, settings, art, self.sample)
        self.want(key)
        self.want((theme, settings, art, 1 - self.sample))
        frames = self.frames.get(key)
        if not frames:
            self.started = time.monotonic()
            return None, key
        at = (time.monotonic() - self.started) * 1000
        for i, (_, ms) in enumerate(frames):
            if at < ms:
                return i, key
            at -= ms
        self.sample, self.started = 1 - self.sample, time.monotonic()
        return None, key

    def tick(self):
        index, key = self.current()
        if (index, key) != self.shown:
            self.shown = (index, key)
            return "redraw"
        return None

    def surface(self, key, index):
        cache = self.surfaces.setdefault(key, {})
        if index not in cache:
            w, h = self.PANEL
            led = pygame.image.frombuffer(self.frames[key][index][0], (w, h), "RGB").copy()
            cache[index] = pygame.transform.scale(led, (w * self.DOT, h * self.DOT))
        return cache[index]

    @landscape
    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("< >", "CHANGE"), ("ENTER", "OK"), ("ESC", "BACK")])
        value, label, hint = self.entries[self.cursor]
        for i, line in enumerate(wrap(self.text, T.SAFE_W)[:2]):
            centered(surf, line, T.PINK, 34 + i * 11)
        w, h = self.PANEL[0] * self.DOT, self.PANEL[1] * self.DOT
        left, top = (T.WIDTH - w - 8) // 2, 60
        block(surf, (left, top, w + 8, h + 8), (0, 0, 0), T.PURPLE)
        # Os LEDs apagados (um ponto escuro em cada) e, por cima, os acesos.
        panel = pygame.Rect(left + 4, top + 4, w, h)
        for y in range(panel.top, panel.bottom, self.DOT):
            for x in range(panel.left, panel.right, self.DOT):
                surf.set_at((x, y), (22, 22, 26))
        index, key = self.shown or self.current()
        if index is not None and self.frames.get(key):
            lit = self.surface(key, index)
            grid = getattr(MarqueePicker, "_grid", None)
            if grid is None or grid.get_size() != lit.get_size():
                grid = pygame.Surface(lit.get_size())
                grid.fill((0, 0, 0))
                for y in range(0, lit.get_height(), self.DOT):
                    for x in range(0, lit.get_width(), self.DOT):
                        grid.set_at((x, y), (255, 255, 255))
                MarqueePicker._grid = grid
            dots = lit.copy()
            if self.field == "theme":
                # O nome: um ponto aceso por LED (o painel de pontinhos). A arte
                # acende o LED inteiro: com um ponto em quatro ela fica escura.
                dots.blit(grid, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            surf.blit(dots, panel.topleft, special_flags=pygame.BLEND_RGB_MAX)
        elif self.error:
            centered(surf, self.error[:40], T.ORANGE, panel.centery - 4)
        pygame.draw.rect(surf, T.PINK, (left, top, w + 8, h + 8), 2)
        mid = top + (h + 8) // 2
        for side, x in ((-1, left - 12), (1, left + w + 8 + 12)):
            pygame.draw.polygon(surf, T.PINK, [(x - 6 * side, mid - 10), (x + 3 * side, mid), (x - 6 * side, mid + 10)])
        text_label = label.upper()
        scale = 2 if width(text_label) * 2 <= T.SAFE_W else 1
        name = big(text_label, scale, LABEL)
        nx = (T.WIDTH - name.get_width()) // 2
        surf.blit(big(text_label, scale, (0x80, 0x30, 0x60)), (nx + 2, 150))
        surf.blit(name, (nx, 148))
        count = len(self.entries)
        swatches = {}
        if self.field == "mono":
            # A cor monocromatica: cada ponto e a amostra da cor (a escolhida, maior).
            try:
                swatches = dict((k, c) for k, _, c in self.dmd().MONO_COLORS)
            except Exception:
                swatches = {}
        for i in range(count):
            x = T.WIDTH // 2 - count * 5 + 2 + i * 10
            swatch = swatches.get(self.entries[i][0])
            if swatch:
                if i == self.cursor:
                    pygame.draw.rect(surf, T.PINK, (x - 2, 170, 10, 10), 1)
                pygame.draw.rect(surf, swatch, (x, 172, 6, 6))
            else:
                pygame.draw.rect(surf, T.PINK if i == self.cursor else T.LINE, (x, 172, 6, 6))
        for i, line in enumerate(wrap(hint, T.SAFE_W)[:2]):
            centered(surf, line, T.CYAN, 186 + i * 11)


def joypad_tile():
    """A ilustracao de um joypad (o tipo "Joypad" do Controllers / Arcade panel): o corpo com
    as duas empunhaduras, a cruz a esquerda e os quatro botoes coloridos a direita."""
    def draw(surf, x, y, scale):
        size = 16 * scale
        body = pygame.Rect(x + size // 16, y + size * 3 // 10, size * 7 // 8, size * 2 // 5)
        grip = size // 5
        for gx in (body.left + size // 16, body.right - size // 16 - grip):
            pygame.draw.rect(surf, shade(T.PURPLE, 0.35), (gx, body.bottom - size // 10, grip, size // 4),
                             border_radius=size // 12)
            pygame.draw.rect(surf, T.PURPLE, (gx, body.bottom - size // 10, grip, size // 4), max(1, scale // 2),
                             border_radius=size // 12)
        pygame.draw.rect(surf, shade(T.PURPLE, 0.45), body, border_radius=size // 6)
        pygame.draw.rect(surf, T.PURPLE, body, max(1, scale // 2), border_radius=size // 6)
        cx, cy = body.left + size // 4, body.centery
        arm = max(2, size // 14)
        pygame.draw.rect(surf, T.FG, (cx - arm * 3 // 2, cy - arm // 2, arm * 3, arm))
        pygame.draw.rect(surf, T.FG, (cx - arm // 2, cy - arm * 3 // 2, arm, arm * 3))
        bx, by, d = body.right - size // 4, body.centery, size // 11
        for (dx, dy), color in (((0, -d), T.YELLOW), ((d, 0), T.RED), ((0, d), T.GREEN), ((-d, 0), T.CYAN)):
            pygame.draw.circle(surf, color, (bx + dx, by + dy), max(2, size // 22))
    return draw


def pad_tile(kind):
    """O icone de um joypad no carrossel (Visual layout): os botoes do videogame
    KIND (gui/fepads.py) desenhados de uma vez e ampliados sem suavizar."""
    def draw(surf, x, y, scale, width=None):
        import fepads
        size = 16 * scale
        # Os botoes de cada videogame num quadro grande, recortados e reduzidos para
        # caber na placa (o conjunto do GameCube e bem maior que o do NES).
        base = pygame.Surface((192, 192), pygame.SRCALPHA)
        fepads.draw(base, kind, 96, 96)
        box = base.get_bounding_rect()
        if not box.w or not box.h:
            return
        # Sem a placa em volta: so os botoes, no meio do espaco do icone.
        plate = pygame.Rect(x, y + size // 10, width or size, size * 4 // 5 if width else size * 3 // 5)
        # So reduz (o conjunto grande do GameCube): um joypad de poucos botoes (o NES) fica
        # no tamanho que o guia do frontend o desenha, nao ampliado para encher a caixa.
        k = min((plate.w - 2 * scale) / box.w, (plate.h - 2 * scale) / box.h, 1.0)
        w, h = max(1, int(box.w * k)), max(1, int(box.h * k))
        art = base.subsurface(box) if k == 1.0 else pygame.transform.scale(base.subsurface(box), (w, h))
        surf.blit(art, (plate.centerx - w // 2, plate.centery - h // 2))
    return draw


class Capture:
    """O Button mapping pedindo um comando: o painel de arcade desenhado (a
    alavanca, os botoes do painel no arco de um Vewlix, Start e a ficha), com
    o comando da vez aceso e os ja apertados em verde. controls sao up, down,
    left, right, b1 a b8, start e coin; buttons e quantos botoes o painel tem."""

    LABELS = {"up": "UP", "down": "DOWN", "left": "LEFT", "right": "RIGHT", "start": "START", "coin": "COIN"}
    TILT = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
    # O Esc do teclado cancela o mapeamento (serve.py cria o arquivo cancel).
    cancelable = True

    def __init__(self, title, player, asking, done=(), number=1, total=12, left=8, seconds=8, buttons=6):
        self.title = title
        self.player = player
        self.asking = asking
        self.done = set(done)
        self.number, self.total = number, total
        self.left, self.seconds = left, seconds
        self.buttons = max(1, min(8, buttons))
        # O tempo anda sozinho: um quadrado a menos por segundo (tick).
        self.start = time.monotonic()
        self._drawn = 0.0

    def key(self, k):
        return ("back", None) if k == "esc" else None

    def tick(self):
        left = max(0, self.seconds - int(time.monotonic() - self.start))
        now = time.monotonic()
        # O aro do botao da vez pulsa: uns 12 quadros por segundo.
        if left != self.left or now - self._drawn >= 1 / 12:
            self.left = left
            self._drawn = now
            return "redraw"
        return None

    def state(self, control):
        if control == self.asking:
            return "ask"
        return "done" if control in self.done else "todo"

    def keys(self):
        """A legenda das teclas do rodape."""
        return [("WAIT", "TO SKIP IT"), ("ESC", "CANCEL")]

    def tilt(self):
        """O lado para onde a alavanca se inclina: o do comando da vez."""
        return self.TILT.get(self.asking, (0, 0))

    def footer(self, surf, pulse):
        """A parte de baixo: o comando pedido em letras grandes, quantos faltam e o tempo."""
        label = "PRESS " + self.LABELS.get(self.asking, "BUTTON " + self.asking[1:])
        name = big(label, 2, LABEL)
        x = (T.WIDTH - name.get_width()) // 2
        surf.blit(big(label, 2, (0x80, 0x30, 0x60)), (x + 2, 160))
        surf.blit(name, (x, 158))
        centered(surf, "%d OF %d" % (self.number, self.total), T.CYAN, 182)
        # O tempo que falta para pular o comando, um quadrado por segundo.
        for i in range(self.seconds):
            color = T.PINK if i < self.left else T.LINE
            pygame.draw.rect(surf, color, (T.WIDTH // 2 - self.seconds * 5 + 2 + i * 10, 198, 6, 6))

    @landscape
    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, self.keys())
        pulse = (math.sin(time.monotonic() * 8) + 1) / 2
        # O tampo: a madeira escura, a borda (T-molding) e a frente do painel.
        x0, y0, w, h = 18, 42, 284, 108
        pygame.draw.rect(surf, shade(T.PURPLE, 0.35), (x0 + 2, y0 + 4, w, h), border_radius=6)
        pygame.draw.rect(surf, T.BG_DEEP, (x0, y0, w, h), border_radius=6)
        pygame.draw.rect(surf, shade(T.BG_DEEP, 1.12), (x0 + 4, y0 + 4, w - 8, 18), border_radius=4)
        pygame.draw.rect(surf, T.PURPLE, (x0, y0, w, h), 2, border_radius=6)
        pygame.draw.line(surf, shade(T.PURPLE, 0.6), (x0 + 6, y0 + h - 4), (x0 + w - 7, y0 + h - 4))

        # O jogador numa plaquinha.
        tag = "%dP" % self.player
        pygame.draw.rect(surf, T.PINK, (x0 + 8, y0 + 7, width(tag) + 6, 12), border_radius=3)
        text(surf, tag, T.SPACE, x0 + 11, y0 + 9)
        text(surf, "PLAYER %d" % self.player, T.PINK, x0 + width(tag) + 20, y0 + 9)

        # Start (redondo, o 1P) e a ficha (a fenda da moedeira), em cima.
        for control, x in (("start", 184), ("coin", 252)):
            state = self.state(control)
            label = self.LABELS[control]
            if control == "start":
                arcade_button(surf, x, y0 + 13, 6, state, "", pulse, cap=T.FG)
            else:
                color = {"done": T.GREEN, "ask": T.YELLOW}.get(state, T.LINE)
                if state == "ask":
                    pygame.draw.rect(surf, T.PINK, (x - 9 - round(2 * pulse), y0 + 4 - round(2 * pulse),
                                                    18 + round(4 * pulse), 18 + round(4 * pulse)), border_radius=3)
                pygame.draw.rect(surf, shade(color, 0.55), (x - 7, y0 + 6, 14, 14), border_radius=2)
                pygame.draw.rect(surf, color, (x - 6, y0 + 7, 12, 12), border_radius=2)
                pygame.draw.rect(surf, T.SPACE, (x - 1, y0 + 9, 2, 8))
            text(surf, label, T.COMMENT if state == "todo" else T.FG, x + 11, y0 + 9)

        # A alavanca, inclinada para o lado pedido, com uma seta de cada lado.
        cx, cy = 74, 108
        tilt = self.tilt()
        for control, dx, dy in (("up", 0, -1), ("down", 0, 1), ("left", -1, 0), ("right", 1, 0)):
            state = self.state(control)
            for grow, color in ((2 + round(2 * pulse), T.PINK if state == "ask" else None),
                                (0, {"ask": T.YELLOW, "done": T.GREEN}.get(state, T.LINE))):
                if color:
                    tip, base, half = 33 + grow, 24 - grow, 6 + grow
                    pygame.draw.polygon(surf, color, [
                        (cx + dx * tip, cy + dy * tip),
                        (cx + dx * base - dy * half, cy + dy * base - dx * half),
                        (cx + dx * base + dy * half, cy + dy * base + dx * half)])
        bat_top(surf, cx, cy + 2, 10, tilt)

        # Os botoes do painel: 1 2 3 7 em cima, 4 5 6 8 embaixo.
        step = 34 if self.buttons <= 6 else 31
        for n in range(1, self.buttons + 1):
            bx, by = panel_spot(n, 154, 88, step, 34)
            arcade_button(surf, bx, by, 12, self.state("b%d" % n), str(n), pulse)
        self.footer(surf, pulse)


class ConfirmCapture:
    """O passo depois do mapeamento: os botoes da interface. O verde aceita e
    o vermelho volta nos menus; o da vez (which: accept ou cancel) pulsa, e
    sem apertar nada por seconds fica o de sempre. Sem nome de botao (sul,
    leste, A): a pessoa olha o proprio controle, de qualquer tipo."""

    cancelable = True

    def __init__(self, title, player, which, seconds=10):
        self.title = title
        self.player = player
        self.which = which if which in ("accept", "cancel") else "accept"
        self.seconds = self.left = seconds
        self.start = time.monotonic()
        self._drawn = 0.0

    def key(self, k):
        return ("back", None) if k == "esc" else None

    def tick(self):
        now = time.monotonic()
        left = max(0, self.seconds - int(now - self.start))
        if left != self.left or now - self._drawn >= 1 / 12:
            self.left = left
            self._drawn = now
            return "redraw"
        return None

    @landscape
    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("WAIT", "KEEP THE USUAL"), ("ESC", "CANCEL")])
        pulse = (math.sin(time.monotonic() * 8) + 1) / 2
        centered(surf, "PLAYER %d: MENU BUTTONS" % self.player, T.PINK, 36)
        x0, y0, w, h = 40, 50, 240, 96
        pygame.draw.rect(surf, shade(T.PURPLE, 0.35), (x0 + 2, y0 + 4, w, h), border_radius=6)
        pygame.draw.rect(surf, T.BG_DEEP, (x0, y0, w, h), border_radius=6)
        pygame.draw.rect(surf, T.PURPLE, (x0, y0, w, h), 2, border_radius=6)
        for which, cx, color, word in (("accept", 112, T.GREEN, "ACCEPT"), ("cancel", 208, T.RED, "BACK")):
            asking = which == self.which
            done = which == "accept" and self.which == "cancel"
            if asking:
                pygame.draw.circle(surf, T.PINK, (cx, 92), 25 + round(3 * pulse))
                pygame.draw.circle(surf, T.BG_DEEP, (cx, 92), 24)
            cap = color if asking or done else shade(color, 0.45)
            arcade_button(surf, cx, 92, 20, "idle", "", cap=cap)
            if done:
                pygame.draw.lines(surf, T.SPACE, False, [(cx - 8, 92), (cx - 2, 99), (cx + 9, 85)], 4)
            ink = T.FG if asking or done else T.COMMENT
            text(surf, word, ink, cx - width(word) // 2, 126)
        label = "PRESS ACCEPT" if self.which == "accept" else "PRESS BACK"
        name = big(label, 2, LABEL)
        x = (T.WIDTH - name.get_width()) // 2
        surf.blit(big(label, 2, (0x80, 0x30, 0x60)), (x + 2, 160))
        surf.blit(name, (x, 158))
        centered(surf, "THE BUTTON THAT %s IN THE MENUS" % ("ACCEPTS" if self.which == "accept" else "GOES BACK"),
                 T.CYAN, 182)
        for i in range(self.seconds):
            color = T.PINK if i < self.left else T.LINE
            pygame.draw.rect(surf, color, (T.WIDTH // 2 - self.seconds * 5 + 2 + i * 10, 198, 6, 6))


# ── O mapeador de joypad (o do Batocera) ────────────────────────────

# As linhas, na ordem do GuiInputConfig do batocera-emulationstation: o
# comando do mapa (fliperos-buttons), o nome e o desenho (gui/icons/pad, os
# do proprio Batocera).
PAD_ROWS = [
    ("b4", "SOUTH", "buttons_south"), ("b5", "EAST", "buttons_east"), ("b2", "NORTH", "buttons_north"),
    ("b1", "WEST", "buttons_west"), ("start", "START", "button_start"), ("coin", "SELECT", "button_select"),
    ("up", "D-PAD UP", "dpad_up"), ("down", "D-PAD DOWN", "dpad_down"), ("left", "D-PAD LEFT", "dpad_left"),
    ("right", "D-PAD RIGHT", "dpad_right"), ("b3", "LEFT SHOULDER", "button_l"),
    ("b6", "RIGHT SHOULDER", "button_r"), ("lsup", "LEFT ANALOG UP", "analog_up"),
    ("lsleft", "LEFT ANALOG LEFT", "analog_left"), ("rsup", "RIGHT ANALOG UP", "analog_up"),
    ("rsleft", "RIGHT ANALOG LEFT", "analog_left"), ("b7", "LEFT TRIGGER", "button_lt"),
    ("b8", "RIGHT TRIGGER", "button_rt"), ("l3", "LEFT STICK PRESS", "analog_thumb"),
    ("r3", "RIGHT STICK PRESS", "analog_thumb"), ("hotkey", "HOTKEY", "button_hotkey"),
]
# O botao como ele se chama no controle: um desenho do Batocera (as letras,
# os simbolos do PlayStation) com a cor do controle, ou um rotulo.
PAD_GLYPHS = {
    "xbox": {"b4": ("button_a", T.GREEN), "b5": ("button_b", T.RED), "b1": ("button_x", T.CYAN),
             "b2": ("button_y", T.YELLOW), "b3": "LB", "b6": "RB", "b7": "LT", "b8": "RT", "coin": "BACK",
             "hotkey": "GUIDE"},
    "playstation": {"b4": ("button_cross", T.CYAN), "b5": ("button_circle", T.RED),
                    "b1": ("button_square", T.PINK), "b2": ("button_triangle", T.GREEN), "b3": "L1", "b6": "R1",
                    "b7": "L2", "b8": "R2", "hotkey": "PS"},
    "nintendo": {"b4": ("button_b", T.YELLOW), "b5": ("button_a", T.RED), "b1": ("button_y", T.GREEN),
                 "b2": ("button_x", T.CYAN), "b3": "L", "b6": "R", "b7": "ZL", "b8": "ZR", "coin": "-",
                 "start": "+", "hotkey": "HOME"},
}
PAD_TYPES = {"xbox": "XBOX", "playstation": "PLAYSTATION", "nintendo": "NINTENDO"}
PAD_ICON_DIR = T.ICON_DIR + "/pad"
_pad_icons = {}


def pad_icon(name, size, color):
    """O desenho do Batocera (branco) com `size` pixels, na cor pedida; None
    sem o arquivo."""
    key = (name, size, color)
    if key not in _pad_icons:
        img = None
        try:
            src = pygame.image.load("%s/%s.png" % (PAD_ICON_DIR, name))
            img = pygame.transform.smoothscale(src.convert_alpha() if pygame.display.get_surface() else src,
                                               (size, size))
            img.fill(color + (255,), special_flags=pygame.BLEND_RGBA_MULT)
        except (pygame.error, FileNotFoundError):
            img = None
        _pad_icons[key] = img
    return _pad_icons[key]


def element_name(element):
    """O que foi apertado, como o Batocera mostra: BUTTON 3, HAT UP, AXIS 1-."""
    if not element or element == "-":
        return "-NOT DEFINED-"
    if element.startswith("b"):
        return "BUTTON " + element[1:]
    if element.startswith("h"):
        hat, _, bit = element[1:].partition(".")
        side = {"1": "UP", "2": "RIGHT", "4": "DOWN", "8": "LEFT"}.get(bit, bit)
        return "HAT %s" % side if hat == "0" else "HAT %s %s" % (hat, side)
    if element.startswith("k:"):
        return "KEY " + element[2:]
    return "AXIS %s%s" % (element[2:], element[0])


def scroll_text(surf, s, color, x, y, w, since=None):
    """Um texto em w pixels: inteiro se cabe; senao ele corre, ida e volta,
    sem cortar nada para sempre (o nome de um controle comprido). Com since (um
    time.monotonic()), a corrida parte dali, parada no comeco do texto."""
    full = width(s)
    if full <= w:
        text(surf, s, color, x, y)
        return
    img = T.font().render(s, False, color)
    travel = full - w
    t = (time.monotonic() - since if since is not None else time.monotonic()) * 30 % (2 * travel + 60)
    offset = min(travel, max(0, t - 30)) if t < travel + 30 else max(0, travel - (t - travel - 60))
    surf.blit(img, (x, y), (round(offset), 0, w, img.get_height()))


class PadCapture:
    """O mapeador de joypad, como o "configure a controller" do Batocera: a
    lista de todos os comandos com o desenho de cada um, o da vez aceso, os
    feitos com o que foi apertado (BUTTON 3, AXIS 1-) e os pulados em
    -NOT DEFINED-. Segurar qualquer botao pula o da vez. kind e o tipo do
    controle (xbox, playstation, nintendo, generic): o nome de cada botao
    nele vai junto (A, CROSS, LB...). done e {comando: elemento ou "-"}."""

    ROW_H = 13
    cancelable = True

    def __init__(self, title, player, asking, number, kind="generic", name="", done=None):
        self.title = title
        self.player = player
        self.asking = asking
        self.number = number
        self.kind = kind if kind in PAD_GLYPHS else "generic"
        self.name = name
        self.done = dict(done or {})
        self._drawn = 0.0

    def key(self, k):
        return ("back", None) if k == "esc" else None

    def tick(self):
        now = time.monotonic()
        if now - self._drawn >= 1 / 12:
            self._drawn = now
            return "redraw"
        return None

    def glyph(self, surf, control, x, y, color):
        """O nome do botao no controle, depois do nome da linha; a largura."""
        glyph = PAD_GLYPHS.get(self.kind, {}).get(control)
        if not glyph:
            return 0
        if isinstance(glyph, tuple):
            img = pad_icon(glyph[0], 11, glyph[1])
            if img:
                surf.blit(img, (x, y - 2))
                return 13
            return 0
        w = width(glyph) + 4
        pygame.draw.rect(surf, color, (x, y - 2, w, 11), 1, border_radius=2)
        text(surf, glyph, color, x + 2, y)
        return w + 2

    @landscape
    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("HOLD", "TO SKIP"), ("ESC", "CANCEL")])
        pulse = (math.sin(time.monotonic() * 8) + 1) / 2
        left, right = T.SAFE_X, T.SAFE_X + T.SAFE_W
        # O cabecalho: o jogador, o controle e o tipo dele.
        head = "PLAYER %d" % self.player
        w = text(surf, head, T.PINK, left, 34)
        # O controle (o tipo dele ja aparece no nome de cada botao).
        device = self.name.upper() or "GAMEPAD %d" % self.player
        scroll_text(surf, device, T.FG, left + w + 10, 34, right - left - w - 10)
        centered(surf, "HOLD ANY BUTTON TO SKIP", T.CYAN, 46)

        top, bottom = 58, footer_y() - 6
        shown = (bottom - top) // self.ROW_H
        cursor = next((i for i, row in enumerate(PAD_ROWS) if row[0] == self.asking), 0)
        first = max(0, min(cursor - shown // 2, len(PAD_ROWS) - shown))
        for i, (control, label, icon) in enumerate(PAD_ROWS[first:first + shown]):
            y = top + i * self.ROW_H
            asking = control == self.asking
            if asking:
                glowing = shade(T.PINK, 0.25 + 0.15 * pulse)
                pygame.draw.rect(surf, glowing, (left - 4, y - 2, right - left + 2, self.ROW_H), border_radius=2)
                pygame.draw.rect(surf, T.PINK, (left - 4, y - 2, right - left + 2, self.ROW_H), 1, border_radius=2)
            color = T.YELLOW if asking else T.FG if control in self.done else T.COMMENT
            img = pad_icon(icon, 11, color)
            if img:
                surf.blit(img, (left, y - 1))
            x = left + 15 + text(surf, label, color, left + 15, y + 1) + 4
            self.glyph(surf, control, x, y + 1, color)
            if asking:
                value, ink = "PRESS", T.YELLOW if pulse > 0.3 else T.ORANGE
            elif control in self.done:
                value = element_name(self.done[control])
                ink = T.COMMENT if self.done[control] == "-" else T.GREEN
            else:
                value, ink = "", T.COMMENT
            if value:
                text(surf, value, ink, right - 6, y + 1, right=True)
        if len(PAD_ROWS) > shown:
            scrollbar(surf, right - 2, top - 2, shown * self.ROW_H, first, shown, len(PAD_ROWS))
        text(surf, "%d/%d" % (self.number, len(PAD_ROWS)), T.CYAN, right, footer_y(), right=True)


class LayoutEdit:
    """O Buttons layout: escolher no proprio painel de 3x2 onde fica o
    proximo botao do jogo. order e a posicao (1 a 6) dos botoes ja postos."""

    POSITIONS = ["Top row, left", "Top row, middle", "Top row, right",
                 "Bottom row, left", "Bottom row, middle", "Bottom row, right"]

    def __init__(self, title, count, order=(), default=False):
        self.title = title
        self.count = count
        self.order = list(order)
        self.cursor = next(p for p in range(6) if p + 1 not in self.order)
        # default: Espaco, no primeiro botao, escolhe o layout padrao.
        self.default = default

    def key(self, k):
        col, row = self.cursor % 3, self.cursor // 3
        if k == "left":
            col = (col - 1) % 3
        elif k == "right":
            col = (col + 1) % 3
        elif k in ("up", "down"):
            row ^= 1
        elif k == "esc":
            return ("back", None)
        elif k == "space" and not self.order and self.default:
            return ("select", "default")
        elif k == "enter" and self.cursor + 1 not in self.order:
            return ("select", self.cursor + 1)
        self.cursor = row * 3 + col
        return None

    @landscape
    def draw(self, surf, ctx):
        keys = [("ARROWS", "MOVE"), ("ENTER", "OK"), ("ESC", "BACK")]
        if self.default and not self.order:
            keys = [("ARROWS", "MOVE"), ("ENTER", "OK"), ("SPACE", "DEFAULT")]
        frame(surf, ctx, self.title, keys)
        n = len(self.order) + 1
        centered(surf, "%d-BUTTON GAMES" % self.count, T.PINK, 36)
        block(surf, (64, 50, 192, 96), T.BG_DEEP, T.PURPLE)
        pygame.draw.rect(surf, T.LINE, (64, 50, 192, 96), 1)
        for pos in range(6):
            cx, cy = 112 + (pos % 3) * 48, 78 + (pos // 3) * 40
            if pos + 1 in self.order:
                if pos == self.cursor:
                    pygame.draw.circle(surf, T.PINK, (cx, cy), 18)
                round_button(surf, cx, cy, 15, "done", str(self.order.index(pos + 1) + 1))
            elif pos == self.cursor:
                round_button(surf, cx, cy, 15, "ask", str(n))
            else:
                round_button(surf, cx, cy, 15, "todo")

        label = "WHERE IS BUTTON %d?" % n
        name = big(label, 2, LABEL)
        x = (T.WIDTH - name.get_width()) // 2
        surf.blit(big(label, 2, (0x80, 0x30, 0x60)), (x + 2, 160))
        surf.blit(name, (x, 158))
        centered(surf, self.POSITIONS[self.cursor], T.CYAN, 184)
        centered(surf, "Green: buttons already placed.", T.COMMENT, 198)


WHITE = (255, 255, 255)


def bullseye(surf, cx, cy):
    """O alvo: os aneis e o + do meio, onde se mira."""
    for r, color in ((18, T.RED), (13, WHITE), (8, T.RED), (3, WHITE)):
        pygame.draw.circle(surf, color, (cx, cy), r)
    pygame.draw.line(surf, T.SPACE, (cx - 24, cy), (cx + 24, cy))
    pygame.draw.line(surf, T.SPACE, (cx, cy - 24), (cx, cy + 24))


class GunTarget:
    """A calibracao do GunCon 2 pedindo os tiros num alvo. A tela e branca:
    a pistola so enxerga a tela onde ha luz, entao aqui nao ha fundo escuro
    nem letreiro. where e "top-left", "bottom-right" ou "center"."""

    # Os alvos nos cantos de verdade da tela (deitada ou em pe).
    SPOTS = {"top-left": (44 / 320, 40 / 240), "bottom-right": (276 / 320, 200 / 240), "center": (0.5, 0.5)}

    def __init__(self, step, steps, where, need=3, shots=0, last=""):
        self.step, self.steps = step, steps
        self.where = where
        self.need, self.shots = need, shots
        self.last = last

    def key(self, k):
        return ("back", None) if k == "esc" else None

    def draw(self, surf, ctx):
        surf.fill(WHITE)
        fx, fy = self.SPOTS[self.where]
        bullseye(surf, round(fx * T.WIDTH), round(fy * T.HEIGHT))
        # No alvo do centro o texto sobe, para nao ficar em cima dele.
        y = 40 if self.where == "center" else 84
        centered(surf, "GUNCON 2 CALIBRATION", T.COMMENT, y)
        label = "TARGET %d OF %d" % (self.step, self.steps)
        name = big(label, 2, [T.SPACE, T.SPACE, (0x40, 0x20, 0x70), (0x40, 0x20, 0x70)])
        surf.blit(name, ((T.WIDTH - name.get_width()) // 2, y + 14))
        if self.where == "center":
            y = 140
        aim = "Aim at the + and pull the trigger"
        if width(aim) > T.SAFE_W:
            aim = "Aim at the + and shoot"
        centered(surf, aim, T.SPACE, y + 38)
        # Um cartucho por tiro: cheio o que falta, vazio o ja dado.
        x = T.WIDTH // 2 - self.need * 8
        for i in range(self.need):
            rect = (x + i * 16 + 3, y + 54, 9, 16)
            if i < self.shots:
                pygame.draw.rect(surf, T.LINE, rect, 1)
            else:
                pygame.draw.rect(surf, T.ORANGE, rect)
                pygame.draw.rect(surf, T.RED, (rect[0], rect[1], 9, 5))
                pygame.draw.rect(surf, T.SPACE, rect, 1)
        centered(surf, self.last, T.COMMENT, y + 76)
        if self.where != "bottom-right":
            text(surf, "ESC CANCEL", T.COMMENT, T.SAFE_X + T.SAFE_W, footer_y(), right=True)
        else:
            text(surf, "ESC CANCEL", T.COMMENT, T.SAFE_X, footer_y())


class GunResult:
    """O fim da calibracao: onde o tiro de conferencia caiu em relacao ao
    centro (hit e want em % da tela), e salvar ou repetir."""

    def __init__(self, title, hit, want=(50, 50)):
        self.title = title
        self.hit, self.want = hit, want
        self.choice = 0

    def key(self, k):
        if k in ("left", "right", "up", "down"):
            self.choice ^= 1
        elif k == "esc":
            return ("back", None)
        elif k == "enter":
            return ("select", "yes" if self.choice == 0 else "no")
        return None

    @landscape
    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("< >", "SELECT"), ("ENTER", "OK"), ("ESC", "BACK")])
        # A tela em miniatura, com o alvo no centro e o tiro onde caiu.
        x, y, w, h = 104, 42, 112, 84
        block(surf, (x, y, w, h), T.FG, T.PURPLE)
        pygame.draw.rect(surf, T.PINK, (x, y, w, h), 2)
        cx, cy = x + w * self.want[0] // 100, y + h * self.want[1] // 100
        for r, color in ((14, T.RED), (10, T.FG), (6, T.RED), (2, T.FG)):
            pygame.draw.circle(surf, color, (cx, cy), r)
        hx, hy = x + round(w * self.hit[0] / 100), y + round(h * self.hit[1] / 100)
        pygame.draw.circle(surf, T.SPACE, (hx, hy), 4)
        pygame.draw.circle(surf, T.GREEN, (hx, hy), 3)

        off = max(abs(self.hit[0] - self.want[0]), abs(self.hit[1] - self.want[1]))
        label = "ON TARGET!" if off <= 3 else "A BIT OFF"
        name = big(label, 2, LABEL)
        nx = (T.WIDTH - name.get_width()) // 2
        surf.blit(big(label, 2, (0x80, 0x30, 0x60)), (nx + 2, 138))
        surf.blit(name, (nx, 136))
        centered(surf, "Center shot at %d%% x %d%%" % self.hit, T.CYAN, 160)
        centered(surf, "(target %d%% x %d%%)" % self.want, T.COMMENT, 171)
        button(surf, "SAVE", 104, 188, self.choice == 0)
        button(surf, "RETRY", 216, 188, self.choice == 1)


class Download:
    """O download do romset em andamento (screen_downloader_watch): uma
    linha por torrent (rotulo, feito, total, peers e fracao de 0 a 1), a
    barra do total, a velocidade e o tempo que falta."""

    def __init__(self, title, parts, pct, speed, left):
        self.title = title
        self.parts = parts
        self.pct = pct
        self.speed, self.left = speed, left

    def key(self, k):
        return ("back", None)

    @landscape
    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("ANY KEY", "BACK TO THE MENU")])
        x, right = T.SAFE_X, T.SAFE_X + T.SAFE_W
        y = 38
        for label, done, total, peers, frac in self.parts:
            w = text(surf, label, T.PINK, x, y)
            if total:
                text(surf, "%d PEERS" % peers, T.COMMENT, x + w + 8, y)
                w = text(surf, total, T.FG, right, y, right=True)
                w += text(surf, "OF", T.COMMENT, right - w - 8, y, right=True) + 8
                text(surf, done, T.GREEN, right - w - 8, y, right=True)
            else:
                # Sem tamanho: o estado ("DONE", "NOT STARTED").
                text(surf, done, T.GREEN if frac else T.COMMENT, right, y, right=True)
            pygame.draw.rect(surf, T.LINE, (x, y + 11, T.SAFE_W, 5))
            pygame.draw.rect(surf, T.GREEN, (x, y + 11, round(T.SAFE_W * frac), 5))
            y += 26

        # A barra do total, em blocos, e a porcentagem grande.
        full = round(self.pct * 24 / 100)
        for i in range(24):
            pygame.draw.rect(surf, RAINBOW[i // 4] if i < full else T.LINE, (x + i * 12, 96, 10, 12))
        name = big("%d%%" % self.pct, 3, T.YELLOW)
        surf.blit(name, ((T.WIDTH - name.get_width()) // 2, 118))

        for bx, label, value in ((x, "SPEED", self.speed), (168, "TIME LEFT", self.left)):
            block(surf, (bx, 152, 134, 30), T.BG_DEEP, T.PURPLE)
            pygame.draw.rect(surf, T.LINE, (bx, 152, 134, 30), 1)
            text(surf, label, T.RED, bx + 8, 157)
            text(surf, value, T.FG, bx + 8, 169)
        centered(surf, "The download goes on in the", T.CYAN, 192)
        centered(surf, "background, even with a game open.", T.CYAN, 203)


def person(surf, x, y, s, color):
    """Um jogador: a cabeca e o corpo, em 8*s por 12*s pixels."""
    pygame.draw.rect(surf, color, (x + 2 * s, y, 4 * s, 4 * s))
    pygame.draw.rect(surf, color, (x + s, y + 5 * s, 6 * s, 7 * s))


def count_color(kind, n, i):
    """A cor da figura i de um "ate n": apagada depois de n, e todas em
    amarelo quando n e 0 (qualquer quantidade)."""
    if not n:
        return T.YELLOW
    if i >= n:
        return T.LINE
    return T.CYAN if kind == "people" else T.PINK


def mini(surf, kind, data, x, y):
    """O valor de um parametro desenhado dentro do azulejo (84x20 pixels a
    partir de x, y)."""
    if kind in ("people", "dots"):
        n, top = data
        for i in range(top):
            color = count_color(kind, n, i)
            if kind == "people":
                person(surf, x + i * 10, y + 2, 1, color)
            else:
                pygame.draw.circle(surf, color, (x + 4 + i * 10, y + 8), 4)
    elif kind == "blocks":
        flags, label = data
        w = 84 // len(flags)
        for i, flag in enumerate(flags):
            pygame.draw.rect(surf, RAINBOW[i % 6] if flag else T.LINE, (x + i * w, y, w - 2, 8))
        text(surf, label, T.FG, x, y + 11)
    elif kind == "lamps":
        for i, color in enumerate((T.GREEN, T.YELLOW, T.RED)):
            pygame.draw.circle(surf, color if i < data else T.LINE, (x + 8 + i * 22, y + 9), 7)
    elif kind == "switch":
        flag, label = data
        pygame.draw.rect(surf, T.GREEN if flag else T.LINE, (x, y + 4, 24, 10))
        pygame.draw.rect(surf, T.FG, (x + (14 if flag else 0), y + 2, 10, 14))
        text(surf, label, T.FG if flag else T.COMMENT, x + 30, y + 5)
    elif kind == "screens":
        wide, tall = data
        pygame.draw.rect(surf, T.CYAN if wide else T.LINE, (x + 8, y + 3, 24, 16), 0 if wide else 1)
        pygame.draw.rect(surf, T.CYAN if tall else T.LINE, (x + 50, y, 16, 20), 0 if tall else 1)
    elif kind == "games":
        # Os jogos de um grupo (Custom games) e, embaixo, os pacotes novos; no
        # canto, o desenho que a pessoa escolheu para o grupo.
        n, new = data[0], data[1]
        icon = data[2] if len(data) > 2 else ""
        text(surf, "%d GAME%s" % (n, "" if n == 1 else "S"), T.FG, x, y + (1 if new else 5))
        if new:
            text(surf, "%d NEW" % new, T.GREEN, x, y + 11)
        img = T.icon(icon, 1) if icon else None
        if img:
            surf.blit(img, (x + 68, y + 2))
    elif kind == "image":
        # A imagem do jogo (ou um quadro vazio) e o rotulo em duas linhas.
        path, label = data
        img = thumbnail(path, 26, 20)
        if img:
            surf.blit(img, (x + (26 - img.get_width()) // 2, y + (20 - img.get_height()) // 2))
        else:
            pygame.draw.rect(surf, T.LINE, (x, y, 26, 20), 1)
        words = label.split(" ", 1) + [""]
        scroll_text(surf, words[0], T.FG, x + 30, y + 1, 54)
        scroll_text(surf, words[1], T.CYAN, x + 30, y + 11, 54)
    else:
        scroll_text(surf, data, T.GREEN if kind == "action" else T.FG, x, y + 5, 84)


_THUMBS = {}


def thumbnail(path, w, h):
    """A imagem do arquivo reduzida para caber em w x h (guardada pelo
    caminho e pela data); None se nao abre."""
    try:
        key = (path, os.path.getmtime(path), w, h)
    except (OSError, TypeError):
        return None
    if key not in _THUMBS:
        try:
            src = pygame.image.load(path)
            scale = min(w / src.get_width(), h / src.get_height())
            size = (max(1, int(src.get_width() * scale)), max(1, int(src.get_height() * scale)))
            _THUMBS[key] = pygame.transform.smoothscale(src.convert_alpha() if pygame.display.get_surface() else src, size)
        except (pygame.error, ValueError, ZeroDivisionError, OSError):
            _THUMBS[key] = None
    return _THUMBS[key]


def clipped_text(surf, s, color, x, y, w):
    """O comeco do texto que cabe em w pixels (o azulejo que nao esta sob o
    cursor: o selecionado corre, scroll_text)."""
    img = T.font().render(s, False, color)
    surf.blit(img, (x, y), (0, 0, w, img.get_height()))


class FilterBoard(Animated):
    """Os parametros do filtro de ROMs num painel de azulejos: cada um
    mostra o proprio valor desenhado. items: (chave, titulo, tipo, dado,
    ajuda); os tipos sao os de mini()."""

    COLS, ROWS = 3, 3

    def __init__(self, title, items, cursor=0, games="", size="", note="", score="", enter="CHANGE"):
        self.title = title
        self.items = items
        self.cursor = cursor
        # O que o Enter faz: CHANGE nos parametros, OPEN nos azulejos que
        # levam a outra tela (os grupos e os jogos de Custom games).
        self.enter = enter or "CHANGE"
        self.games, self.size = games, size
        self.note = note
        self.top = 0
        # score: o arquivo que a contagem do Setup escreve (games=, bytes=);
        # ate ele aparecer, o placar diz que esta contando.
        self.score = score
        self.checked = 0
        if score and not games:
            self.games, self.size = "...", "..."

    def tick(self):
        if not self.score or time.monotonic() - self.checked < 0.5:
            return Animated.tick(self)
        self.checked = time.monotonic()
        try:
            with open(self.score, encoding="utf-8") as f:
                values = dict(line.strip().split("=", 1) for line in f if "=" in line)
        except OSError:
            return Animated.tick(self)
        self.score = ""
        games, size = values.get("games", ""), values.get("bytes", "")
        if not games.isdigit():
            self.games = self.size = ""
            return "redraw"
        self.games = "{:,}".format(int(games))
        n = int(size) if size.isdigit() else 0
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if n < 1000 or unit == "TB":
                break
            n /= 1000
        self.size = ("%d %s" % (n, unit)) if unit == "B" else ("%.1f %s" % (n, unit))
        return "redraw"

    def key(self, k):
        n = len(self.items)
        step = {"left": -1, "right": 1, "up": -self.COLS, "down": self.COLS}.get(k)
        if step and 0 <= self.cursor + step < n:
            self.cursor += step
        elif k == "esc":
            return ("back", None)
        elif k == "enter":
            return ("select", self.items[self.cursor][0])
        return None

    @landscape
    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("ARROWS", "MOVE"), ("ENTER", self.enter), ("ESC", "BACK")])
        x, right = T.SAFE_X, T.SAFE_X + T.SAFE_W
        row = self.cursor // self.COLS
        self.top = min(max(self.top, row - self.ROWS + 1), row)
        rows = (len(self.items) + self.COLS - 1) // self.COLS
        if self.games:
            # O placar: quantos jogos passam no filtro e quanto ocupam.
            w = text(surf, "GAMES", T.RED, x, 34)
            text(surf, self.games, T.FG, x + w + 8, 34)
            w = text(surf, self.size, T.FG, right, 34, right=True)
            text(surf, "SIZE", T.RED, right - w - 8, 34, right=True)
        elif self.note:
            # Sem o placar, a linha do que esta sendo filtrado (a primeira
            # frase); a que nao cabe corre, nada e cortado.
            scroll_text(surf, self.note.split(". ")[0], T.COMMENT, x, 34, T.SAFE_W - 8 * (rows + 1))
        # Uma marca por linha de azulejos: onde o cursor esta no painel.
        for r in range(rows):
            color = T.PINK if r == row else T.COMMENT if self.top <= r < self.top + self.ROWS else T.LINE
            px = T.WIDTH // 2 - rows * 3 + r * 6 if self.games else right - (rows - r) * 6
            pygame.draw.rect(surf, color, (px, 36, 4, 4))

        for i in range(self.top * self.COLS, min(len(self.items), (self.top + self.ROWS) * self.COLS)):
            _, title, kind, data, _ = self.items[i]
            tx = x + (i % self.COLS) * 98
            ty = 48 + (i // self.COLS - self.top) * 44
            on = i == self.cursor
            block(surf, (tx, ty, 92, 40), T.BG_DEEP, T.PURPLE if on else None)
            if on:
                glow(surf, (tx + 2, ty + 2, 88, 36), ctx)
            pygame.draw.rect(surf, T.PINK if on else T.LINE, (tx, ty, 92, 40), 2 if on else 1)
            # O nome que nao cabe corre no azulejo sob o cursor.
            if on:
                scroll_text(surf, title.upper(), T.PINK, tx + 4, ty + 4, 84)
            else:
                clipped_text(surf, title.upper(), T.COMMENT, tx + 4, ty + 4, 84)
            mini(surf, kind, data, tx + 4, ty + 16)

        for i, line in enumerate(wrap(self.items[self.cursor][4], T.SAFE_W)[:2]):
            centered(surf, line, T.CYAN, 186 + i * 11)


def tiny_wrap(s, w):
    """As linhas de s na letra pequena (tiny.py, 4 pixels por letra) em w pixels."""
    per = max(1, (w + 1) // 4)
    lines, line = [], ""
    for word in s.split():
        while len(word) > per:
            if line:
                lines.append(line)
                line = ""
            lines.append(word[:per])
            word = word[per:]
        trial = word if not line else line + " " + word
        if line and len(trial) > per:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


def tiny_page(lines, rows, every=4.0):
    """O pedaco de rows linhas que aparece agora: o texto que nao cabe passa
    de pagina em pagina (every segundos cada), nada fica cortado para sempre.
    (linhas, pagina, paginas)."""
    pages = max(1, (len(lines) + rows - 1) // rows)
    page = int(time.monotonic() / every) % pages
    return lines[page * rows:(page + 1) * rows], page, pages


class ThemeGallery(Animated):
    """Setup > Frontend > FliperOS frontend > HTML themes: a galeria dos temas
    do frontend. Cada tema com a foto (o preview do theme.json), o nome, a
    versao, o autor, de onde veio, as partes, a tela e a descricao; esquerda e
    direita trocam de tema, Enter usa o tema. Embaixo, os botoes (instalar os
    zips da pasta, copiar, apagar): para baixo e para cima trocam a linha.
    themes: os dicionarios do fliperos-theme list --gallery (o padrao
    primeiro); buttons: (valor, rotulo, icone, dica). Devolve "theme:ID",
    "bad:ID" (um tema quebrado) ou o valor do botao."""

    PW, PH = 128, 96           # a foto: a tela de 320x240 em 40%, com folga para as setas e os botoes
    BUTTONS_Y = 164

    def __init__(self, title, themes, current="", text="", buttons=()):
        self.title = title
        self.text = text
        self.themes = list(themes)
        self.buttons = list(buttons)
        ids = [t.get("id") for t in self.themes]
        self.cursor = ids.index(current) if current in ids else \
            next((i for i, t in enumerate(self.themes) if t.get("active")), 0)
        self.row = 0 if self.themes else 1
        self.button = 0
        self.moved = time.monotonic()

    def key(self, k):
        n = len(self.themes)
        if k == "esc":
            return ("back", None)
        if k == "down" and self.buttons:
            self.row = 1
        elif k == "up" and self.themes:
            self.row = 0
        elif k in ("left", "right"):
            step = -1 if k == "left" else 1
            if self.row == 0 and n:
                self.cursor = (self.cursor + step) % n
                self.moved = time.monotonic()
            elif self.row == 1 and self.buttons:
                self.button = (self.button + step) % len(self.buttons)
        elif k == "enter":
            if self.row == 1 and self.buttons:
                return ("select", self.buttons[self.button][0])
            if n:
                t = self.themes[self.cursor]
                return ("select", ("bad:" if t.get("error") else "theme:") + t["id"])
        return None

    def preview(self, surf, t, x, y):
        """A foto do tema na caixa; sem ela, o nome escrito grande."""
        w, h = self.PW, self.PH
        block(surf, (x - 2, y - 2, w + 4, h + 4), T.BG_DEEP, T.PURPLE)
        img = thumbnail(t.get("preview") or None, w, h)
        if img:
            surf.blit(img, (x + (w - img.get_width()) // 2, y + (h - img.get_height()) // 2))
        else:
            for i, line in enumerate(wrap(t.get("name", "").upper(), w - 8)[:3]):
                name = big(line, 1, LABEL)
                surf.blit(name, (x + (w - name.get_width()) // 2, y + 40 + i * 12))
            import tiny
            label = "NO PICTURE"
            tiny.text(surf, label, T.COMMENT, x + (w - tiny.width(label)) // 2, y + h - 14)
        if t.get("error"):
            cross(surf, x + (w - 64) // 2, y + (h - 64) // 2, 64)
        on = self.row == 0
        pygame.draw.rect(surf, T.PINK if on else T.LINE, (x - 2, y - 2, w + 4, h + 4), 2)
        if t.get("active"):
            # O selo do tema em uso, no canto de cima da foto.
            label = "IN USE"
            bw = width(label) + 8
            block(surf, (x + 2, y + 2, bw, 12), T.GREEN, T.SPACE)
            text(surf, label, T.SPACE, x + 6, y + 4)

    @landscape
    def draw(self, surf, ctx):
        import tiny
        keys = [("< >", "THEME" if self.row == 0 else "BUTTON"), ("ENTER", "USE" if self.row == 0 else "OK"),
                ("ESC", "BACK")]
        if self.buttons and self.themes:
            keys.insert(1, ("UP DOWN", "ROW"))
        frame(surf, ctx, self.title, keys)
        x0, y0 = T.SAFE_X + 2, 38
        if self.themes:
            t = self.themes[self.cursor]
            self.preview(surf, t, x0, y0)
            # Debaixo da foto: as setas e onde a galeria esta (2 / 5).
            n = len(self.themes)
            mid, ay = x0 + self.PW // 2, y0 + self.PH + 8
            label = "%d / %d" % (self.cursor + 1, n)
            text(surf, label, T.FG if self.row == 0 else T.COMMENT, mid - width(label) // 2, ay)
            color = T.PINK if self.row == 0 else T.LINE
            for side, ax in ((-1, x0 + 8), (1, x0 + self.PW - 8)):
                pygame.draw.polygon(surf, color, [(ax - 4 * side, ay - 1), (ax + 4 * side, ay + 4),
                                                  (ax - 4 * side, ay + 9)])
            # A coluna dos dados, a direita da foto.
            cx = x0 + self.PW + 10
            cw = T.SAFE_X + T.SAFE_W - cx
            name = t.get("name", "").upper()
            if width(name) <= cw:
                surf.blit(big(name, 1, (0x80, 0x30, 0x60)), (cx + 1, y0 + 1))
                surf.blit(big(name, 1, LABEL), (cx, y0))
            else:
                scroll_text(surf, name, T.YELLOW, cx, y0, cw, since=self.moved)
            y = y0 + 13
            version, author = t.get("version", ""), t.get("author", "")
            facts = [(((("V" + version) if version else "") + ((" BY " + author) if author else "")).strip(), T.FG)]
            facts.append(("BUILT IN" if t.get("origin") == "system" else
                          "YOURS (REPLACES THE BUILT-IN ONE)" if t.get("origin") == "override" else "YOURS",
                          T.CYAN))
            parts = [p.upper() for p in t.get("parts", [])]
            if parts:
                facts.append((" + ".join(parts), T.ORANGE))
            screen = t.get("screen", "")
            if screen or t.get("vertical"):
                facts.append((", ".join(filter(None, [
                    "SCREEN " + screen.upper() if screen else "",
                    "VERTICAL TOO" if t.get("vertical") else ""])), T.COMMENT))
            for line, color in facts:
                for piece in tiny_wrap(line, cw):
                    if piece:
                        tiny.text(surf, piece, color, cx, y)
                        y += 7
            y += 4
            if t.get("error"):
                about, color = "BROKEN: " + t["error"], T.RED
            else:
                desc = t.get("description") or {}
                about, color = desc.get("en") or desc.get("pt") or "", T.FG
            rows = max(1, (self.BUTTONS_Y - 10 - y) // 7)
            lines, page, pages = tiny_page(tiny_wrap(about, cw), rows)
            for line in lines:
                tiny.text(surf, line, color, cx, y)
                y += 7
            if pages > 1:
                for i in range(pages):
                    pygame.draw.rect(surf, T.PINK if i == page else T.LINE,
                                     (cx + cw - (pages - i) * 5, self.BUTTONS_Y - 7, 3, 3))
        else:
            centered(surf, "NO THEMES", T.COMMENT, 90)
        # Os botoes, numa linha.
        hint = self.text
        if self.buttons:
            n = len(self.buttons)
            gap = 6
            bw = (T.SAFE_W - gap * (n - 1)) // n
            by = self.BUTTONS_Y
            for i, (value, label, icon, about) in enumerate(self.buttons):
                cx = T.SAFE_X + i * (bw + gap) + bw // 2
                on = self.row == 1 and i == self.button
                button(surf, label.upper(), cx, by, on, w=bw, icon=icon if width(label) + 20 <= bw - 4 else None)
            if self.row == 1:
                hint = self.buttons[self.button][3]
        if hint:
            lines, _, _ = tiny_page(tiny_wrap(hint, T.SAFE_W), 2)
            for i, line in enumerate(lines):
                tiny.text(surf, line, T.CYAN, (T.WIDTH - tiny.width(tiny.upper(line))) // 2, 194 + i * 8)


class Stepper:
    """Um parametro de quantidade maxima (jogadores, botoes): as figuras
    acesas ate o valor. options: (valor, rotulo); o valor 0 e qualquer
    quantidade."""

    def __init__(self, title, help, options, current, kind="people"):
        self.title = title
        self.help = help
        self.options = options
        self.kind = kind
        self.cursor = [o[0] for o in options].index(current)

    def key(self, k):
        if k in ("left", "down"):
            self.cursor = max(0, self.cursor - 1)
        elif k in ("right", "up"):
            self.cursor = min(len(self.options) - 1, self.cursor + 1)
        elif k == "esc":
            return ("back", None)
        elif k == "enter":
            return ("select", self.options[self.cursor][0])
        return None

    @landscape
    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("< >", "CHANGE"), ("ENTER", "OK"), ("ESC", "BACK")])
        top = max(int(o[0]) for o in self.options)
        n = int(self.options[self.cursor][0])
        x0 = (T.WIDTH - (top * 32 - 8)) // 2
        for i in range(top):
            color = count_color(self.kind, n, i)
            if self.kind == "people":
                person(surf, x0 + i * 32, 56, 3, color)
            else:
                pygame.draw.circle(surf, color, (x0 + 12 + i * 32, 74), 12)
        label = self.options[self.cursor][1].upper()
        name = big(label, 2, LABEL)
        nx = (T.WIDTH - name.get_width()) // 2
        surf.blit(big(label, 2, (0x80, 0x30, 0x60)), (nx + 2, 112))
        surf.blit(name, (nx, 110))
        count = len(self.options)
        for i in range(count):
            pygame.draw.rect(surf, T.PINK if i == self.cursor else T.LINE,
                             (T.WIDTH // 2 - count * 5 + 2 + i * 10, 138, 6, 6))
        for i, line in enumerate(wrap(self.help, T.SAFE_W)[:3]):
            centered(surf, line, T.CYAN, 160 + i * 11)


def control_art(surf, cx, cy, value, color):
    """O desenho de cada tipo de controle do painel (o filtro Controls)."""
    c, d = pygame.draw.circle, pygame.draw.rect
    if value in ("joy8", "joy4", "joy2"):
        c(surf, color, (cx, cy), 5)
        ways = {"joy8": [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)],
                "joy4": [(0, -1), (-1, 0), (1, 0), (0, 1)], "joy2": [(-1, 0), (1, 0)]}[value]
        for dx, dy in ways:
            d(surf, color, (cx + dx * 11 - 1, cy + dy * 11 - 1, 3, 3))
    elif value == "twin":
        for dx in (-8, 8):
            c(surf, color, (cx + dx, cy - 4), 5)
            d(surf, color, (cx + dx - 1, cy, 3, 9))
    elif value == "trackball":
        c(surf, color, (cx, cy), 11)
        c(surf, T.BG_DEEP, (cx - 4, cy - 4), 3)
    elif value == "spinner":
        c(surf, color, (cx, cy), 11, 3)
        d(surf, color, (cx - 1, cy - 11, 3, 8))
    elif value == "paddle":
        c(surf, color, (cx, cy), 11, 3)
        d(surf, color, (cx - 11, cy - 1, 23, 3))
        d(surf, T.BG_DEEP, (cx - 12, cy + 6, 25, 7))
    elif value == "positional":
        c(surf, color, (cx, cy), 12, 1)
        c(surf, color, (cx, cy), 6)
        d(surf, color, (cx + 9, cy - 9, 4, 4))
    elif value == "analog":
        pygame.draw.line(surf, color, (cx - 4, cy + 10), (cx + 5, cy - 6), 3)
        c(surf, color, (cx + 6, cy - 8), 5)
        d(surf, color, (cx - 11, cy + 9, 22, 3))
    elif value == "pedal":
        pygame.draw.polygon(surf, color, [(cx - 5, cy - 11), (cx + 5, cy - 11), (cx + 9, cy + 9), (cx - 9, cy + 9)])
        d(surf, color, (cx - 12, cy + 10, 24, 3))
    elif value == "lightgun":
        d(surf, color, (cx - 12, cy - 8, 22, 6))
        d(surf, color, (cx - 6, cy - 2, 7, 12))
        d(surf, color, (cx + 9, cy - 10, 2, 2))
    elif value == "keyboard":
        for i in range(12):
            d(surf, color, (cx - 11 + (i % 4) * 6, cy - 9 + (i // 4) * 6, 5, 5))
    else:
        d(surf, color, (cx - 8, cy - 11, 16, 22), 2)
        for dx, dy in ((-3, -5), (3, -5), (0, 0), (-3, 5), (3, 5)):
            d(surf, color, (cx + dx - 1, cy + dy - 1, 3, 3))


class ToggleGrid(Animated):
    """Um parametro de marcar varios (controles, anos) como uma grade de
    azulejos: o cursor anda pela grade e Espaco marca. art desenha cada
    opcao (surf, cx, cy, valor, cor); sem ela, o azulejo mostra o rotulo."""

    def __init__(self, title, help, options, marked, cols, art=None, cursor=0):
        self.title = title
        self.help = help
        self.options = options
        self.marked = set(marked)
        self.cols = cols
        self.art = art
        self.cursor = cursor

    def key(self, k):
        step = {"left": -1, "right": 1, "up": -self.cols, "down": self.cols}.get(k)
        if step and 0 <= self.cursor + step < len(self.options):
            self.cursor += step
        elif k == "space":
            self.marked ^= {self.options[self.cursor][0]}
        elif k == "esc":
            return ("back", None)
        elif k == "enter":
            return ("select", sorted(self.marked))
        return None

    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("ARROWS", "MOVE"), ("SPACE", "MARK"), ("ENTER", "OK")])
        w = (T.SAFE_W - (self.cols - 1) * 6) // self.cols
        y0 = 38 if len(self.options) > self.cols else 76
        for i, (value, label, short) in enumerate(self.options):
            x = T.SAFE_X + (i % self.cols) * (w + 6)
            y = y0 + (i // self.cols) * 43
            marked = value in self.marked
            on = i == self.cursor
            block(surf, (x, y, w, 38), T.BG_DEEP, T.PURPLE if on else None)
            if on:
                glow(surf, (x + 2, y + 2, w - 4, 34), ctx)
            pygame.draw.rect(surf, T.PINK if on else T.GREEN if marked else T.LINE, (x, y, w, 38), 2 if on else 1)
            color = T.FG if marked else T.LINE
            if self.art:
                self.art(surf, x + w // 2, y + 19, value, color)
            else:
                text(surf, short, color, x + (w - width(short)) // 2 + 1, y + 15)
            if marked:
                pygame.draw.rect(surf, T.GREEN, (x + w - 9, y + 3, 6, 6))

        value, label, _ = self.options[self.cursor]
        label = label.upper()
        scale = 2 if width(label) * 2 <= T.SAFE_W else 1
        name = big(label, scale, LABEL if value in self.marked else [T.COMMENT])
        surf.blit(name, ((T.WIDTH - name.get_width()) // 2, 172 if scale == 2 else 176))
        for i, line in enumerate(wrap(self.help, T.SAFE_W)[:2]):
            centered(surf, line, T.CYAN, 194 + i * 11)


class Grid:
    """ui_grid: uma tabela de marcar, uma marca por linha (os servicos em
    Boot, After boot ou Off). rows: (chave, rotulo, coluna marcada, ajuda,
    valores permitidos separados por virgula, ou nada para todos); columns:
    (valor, rotulo). As setas de cima e de baixo andam pelas linhas (a lista
    rola quando nao cabe), as dos lados (ou Espaco) mudam a marca entre as
    colunas que a linha aceita; Enter grava tudo. ask: marcar essa coluna
    numa linha devolve ("ask", chave e marcas, uma linha cada) na hora.
    live: toda mudanca devolve assim (quem chamou grava na hora), e Enter so
    sai.
    levels: "COLUNA=valor/Rotulo,valor/Rotulo..." da a essa coluna niveis
    (Interlaced hacks: o filtro em Light, PowerVR, Medium, Strong): as setas
    correm por eles dentro da coluna, que mostra "< NIVEL >"; o nivel de cada
    linha vem no 6o campo e a marca sai "chave=COLUNA:nivel". enter: Enter
    numa linha marcada nessa coluna devolve ("enter", chave)."""

    PITCH = 12

    def __init__(self, title, text, columns, rows, ask="", cursor="", live=False, levels="", enter=""):
        self.live = live
        self.title = title
        self.text = text
        self.columns = columns
        values = [c[0] for c in columns]
        everything = list(range(len(values)))
        column, _, spec = levels.partition("=")
        self.lcol = values.index(column) if column in values and spec else -1
        self.levels = [tuple(item.split("/", 1)) for item in spec.split(",") if "/" in item]
        level_values = [lv[0] for lv in self.levels]
        self.enter = values.index(enter) if enter in values else -1
        self.rows = [(row[0], row[1], row[3]) for row in rows]
        self.allowed = []
        self.state = []
        self.level = []
        for row in rows:
            allowed = [values.index(v) for v in (row[4] if len(row) > 4 else "").split(",") if v in values]
            allowed = allowed or everything
            self.allowed.append(allowed)
            state = values.index(row[2]) if row[2] in values else allowed[0]
            self.state.append(state if state in allowed else allowed[0])
            sub = row[5] if len(row) > 5 else ""
            self.level.append(level_values.index(sub) if sub in level_values else 0)
        keys = [row[0] for row in rows]
        self.cursor = keys.index(cursor) if cursor in keys else 0
        self.ask = values.index(ask) if ask in values else -1
        self.top = 0

    def mark(self, r):
        value = self.columns[self.state[r]][0]
        if self.state[r] == self.lcol:
            value += ":" + self.levels[self.level[r]][0]
        return value

    def marks(self):
        return ",".join("%s=%s" % (row[0], self.mark(r)) for r, row in enumerate(self.rows))

    def track(self, r):
        """As paradas da linha, da esquerda para a direita: cada coluna que
        ela aceita e, na coluna com niveis, cada nivel."""
        stops = []
        for c in self.allowed[r]:
            if c == self.lcol:
                stops += [(c, i) for i in range(len(self.levels))]
            else:
                stops.append((c, None))
        return stops

    def move(self, step):
        r = self.cursor
        stops = self.track(r)
        here = (self.state[r], self.level[r] if self.state[r] == self.lcol else None)
        before = self.mark(r)
        c, level = stops[(stops.index(here) + step) % len(stops)]
        self.state[r] = c
        if level is not None:
            self.level[r] = level
        if self.live and self.mark(r) != before or self.state[r] == self.ask:
            return ("ask", self.rows[r][0] + "\n" + self.marks())
        return None

    def key(self, k):
        if k == "up":
            self.cursor = max(0, self.cursor - 1)
        elif k == "down":
            self.cursor = min(len(self.rows) - 1, self.cursor + 1)
        elif k == "left":
            return self.move(-1)
        elif k in ("right", "space"):
            return self.move(1)
        elif k == "esc":
            return ("back", None)
        elif k == "enter":
            if self.enter >= 0 and self.state[self.cursor] == self.enter:
                return ("enter", self.rows[self.cursor][0])
            return ("back", None) if self.live else ("select", self.marks())
        return None

    def col_width(self, c):
        # A coluna com niveis e mais larga: cabe o "< POWERVR >"; com ela, as
        # outras cabem o "640X240" numa linha.
        if self.lcol < 0:
            return 52
        return 78 if c == self.lcol else 58

    @landscape
    def draw(self, surf, ctx):
        if self.live and self.enter >= 0 and self.state[self.cursor] == self.enter:
            frame(surf, ctx, self.title, [("< >", "MARK, SAVED"), ("ENTER", "PREVIEW"), ("ESC", "BACK")])
        elif self.live:
            frame(surf, ctx, self.title, [("< >", "MARK, SAVED"), ("ESC", "BACK")])
        else:
            frame(surf, ctx, self.title, [("< >", "MARK"), ("ENTER", "SAVE"), ("ESC", "BACK")])
        # A coluna dos nomes e, a direita, uma coluna por estado.
        lefts = [0]
        for c in range(len(self.columns)):
            lefts.append(lefts[-1] + self.col_width(c))
        y = CONTENT_Y
        if self.text:
            for line in wrap(self.text, T.SAFE_W)[:2]:
                centered(surf, line, T.COMMENT, y)
                y += 11
            y += 4
        room = hint_y() - 6 - y - 22
        pitch = min(18, room // max(1, len(self.rows)))
        shown = len(self.rows)
        # Quando nao cabe, a lista rola e a barra de rolagem fica na direita,
        # dentro da margem: as linhas encolhem para dar lugar a ela.
        scrolls = pitch < self.PITCH
        right = T.SAFE_X + T.SAFE_W - (12 if scrolls else 0)
        x0 = right - lefts[-1]
        heads = [hyphenate(label.upper(), self.col_width(i) - (0 if self.lcol >= 0 else 4))[:3] for i, (_, label) in enumerate(self.columns)]
        for i, parts in enumerate(heads):
            for j, part in enumerate(parts):
                cx = x0 + lefts[i] + self.col_width(i) // 2
                text(surf, part, T.CYAN, cx - width(part) // 2, y + j * 9)
        y += 4 + 9 * max(2, max(len(parts) for parts in heads))
        if scrolls:
            # A linha escolhida sempre a vista.
            pitch = self.PITCH
            shown = max(1, room // pitch)
            self.top = min(max(self.top, self.cursor - shown + 1), self.cursor)
            scrollbar(surf, T.SAFE_X + T.SAFE_W - 4, y - 3, shown * pitch - 2, self.top, shown, len(self.rows))
        else:
            self.top = 0
        for r in range(self.top, min(len(self.rows), self.top + shown)):
            label = self.rows[r][1]
            on = r == self.cursor
            if on:
                bar = (T.SAFE_X - 4, y - 3, right - T.SAFE_X + 8, pitch - 2)
                block(surf, bar, T.BG_DEEP, T.PURPLE)
                pygame.draw.rect(surf, T.PINK, bar, 1)
            name = label.upper()
            while name and width(name) > x0 - T.SAFE_X - 6:
                name = name[:-1]
            text(surf, name, T.FG if on else T.COMMENT, T.SAFE_X, y + 1)
            for c in range(len(self.columns)):
                cx = x0 + lefts[c] + self.col_width(c) // 2
                box = (cx - 5, y, 10, 10)
                if c == self.lcol and self.state[r] == c:
                    # O nivel no lugar da marca; na linha do cursor, com as setas.
                    name = self.levels[self.level[r]][1].upper()
                    text(surf, name, T.GREEN, cx - width(name) // 2, y + 1)
                    if on:
                        text(surf, "<", T.PINK, x0 + lefts[c] + 2, y + 1)
                        text(surf, ">", T.PINK, x0 + lefts[c + 1] - 2, y + 1, right=True)
                elif c not in self.allowed[r]:
                    # A coluna que a linha nao tem.
                    pygame.draw.line(surf, T.LINE, (cx - 3, y + 5), (cx + 2, y + 5))
                elif self.state[r] == c:
                    pygame.draw.rect(surf, T.GREEN, box)
                else:
                    pygame.draw.rect(surf, T.PINK if on else T.LINE, box, 1)
            y += pitch
        for i, line in enumerate(wrap(self.rows[self.cursor][2], T.SAFE_W)[:3]):
            centered(surf, line, T.CYAN, hint_y() + i * 11)


class Timed(Message):
    """ui_timed_confirm: o aviso que espera o Enter por um tempo. tick()
    devolve ("timeout", None) quando o tempo acaba."""

    def __init__(self, title, lines, label, seconds):
        super().__init__(title, lines)
        self.label = label.upper()
        self.deadline = time.monotonic() + seconds
        self.left = seconds

    def key(self, k):
        if k == "enter":
            return ("select", None)
        return ("back", None) if k == "esc" else None

    def tick(self):
        left = max(0, int(self.deadline - time.monotonic() + 0.999))
        if left <= 0:
            return ("timeout", None)
        if left != self.left:
            self.left = left
            return "redraw"
        return None

    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("ENTER", "OK"), ("ESC", "BACK")])
        y = body(surf, self.lines, 34)
        button(surf, self.label, T.WIDTH // 2, y, True, w=min(T.SAFE_W, width(self.label) + 32))
        centered(surf, "%d s" % self.left, T.COMMENT, y + 26)


class Waiting(Timed):
    """ui_wait: uma espera sem prazo. Os segundos sao so o intervalo em que o
    Setup pergunta o estado; a tela nao mostra contagem (ela recomecaria a
    cada volta), so o WAITING com os pontos andando. Esc desiste."""

    def __init__(self, title, lines, seconds, pct=None):
        super().__init__(title, lines, "", seconds)
        # Uma espera que sabe quanto ja andou (a primeira sincronizacao com a
        # nuvem) mostra a barra: "@bar PCT" numa linha do ui_wait.
        self.pct = pct

    def key(self, k):
        return ("back", None) if k == "esc" else None

    def tick(self):
        if time.monotonic() >= self.deadline:
            return ("timeout", None)
        dots = int(time.monotonic()) % 4
        if dots != self.left:
            self.left = dots
            return "redraw"
        return None

    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("ESC", "BACK")])
        y = body(surf, self.lines, 34)
        if self.pct is not None:
            # A barra em blocos de Progress: 24, uma cor do arco-iris a cada 4.
            pct = max(0, min(100, self.pct))
            cell = min(12, (T.SAFE_W + 2) // 24)
            x, by = (T.WIDTH - 24 * cell + 2) // 2, y + 8
            full = round(pct * 24 / 100)
            for i in range(24):
                pygame.draw.rect(surf, RAINBOW[i // 4] if i < full else T.LINE, (x + i * cell, by, cell - 2, 12))
            centered(surf, "%d%%" % pct, T.YELLOW, by + 18)
            y = by + 20
        centered(surf, "WAITING" + "." * (int(time.monotonic()) % 4), T.COMMENT, y + 6)


class QrWait(Timed):
    """ui_qr_wait: o Entrar com o Google no tubo, como numa smart TV. O QR
    code (a matriz do qrencode, "1" e o modulo escuro) a esquerda, em branco
    e preto com a margem, e a direita o endereco e o codigo grandes. Espera
    como o Timed: no fim do tempo devolve "timeout", e o Setup pergunta o
    estado e desenha de novo; Esc desiste."""

    def __init__(self, title, lines, code, rows, seconds):
        super().__init__(title, lines, "", seconds)
        self.code = code
        self.rows = [r for r in rows if r and set(r) <= {"0", "1"}]

    def key(self, k):
        return ("back", None) if k == "esc" else None

    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [("ESC", "BACK")])
        top = 40 + extra() // 2
        x = T.SAFE_X
        if self.rows:
            n = len(self.rows)
            px = max(1, min(4, 132 // (n + 4)))
            side = (n + 4) * px
            pygame.draw.rect(surf, (255, 255, 255), (x, top, side, side))
            for j, row in enumerate(self.rows):
                for i, c in enumerate(row):
                    if c == "1":
                        pygame.draw.rect(surf, (0, 0, 0), (x + (i + 2) * px, top + (j + 2) * px, px, px))
            x += side + 10
        y = top
        right = T.SAFE_X + T.SAFE_W - x
        for line, color in self.lines:
            for part in wrap(line, right):
                text(surf, part, color or T.FG, x, y)
                y += 12
        img = big(self.code, 2, LABEL)
        if img.get_width() > right:
            img = big(self.code, 1, LABEL)
        surf.blit(img, (x, y + 6))
        text(surf, "WAITING" + "." * (int(time.monotonic()) % 4), T.COMMENT, x, y + 14 + img.get_height())


class Pager:
    """ui_pager: um texto longo (um log, uma lista, um changelog) com
    rolagem. As linhas largas demais quebram nas palavras, e a continuacao de
    um item ("- ", "1. ") fica alinhada ao texto dele; so uma palavra maior
    que a linha quebra no meio."""

    ROWS, COLS = 17, 36
    BULLET = re.compile(r"\s*(?:[-*]|\d+\.)\s+")
    # rpg: o texto corre letra a letra, uma pagina da caixa por vez, como o
    # dialogo de um RPG (o What's new). Letras por segundo; uma linha vazia
    # conta como uma letra.
    CPS = 80
    _drawn = 0.0                # Animated.tick (a setinha piscando)
    # Os titulos do What's new (lib/whatsnew.sh e as notas do fliperos-update):
    # "Update 124: ...", "- 124. ...", "FliperOS 0.31", "This is FliperOS ...".
    HEAD = re.compile(r"(Update \d+:|- \d+\. |FliperOS \d|This is FliperOS|Updates installed:)")

    def __init__(self, title, content, start=False, rpg=False):
        self.title = title
        self.lines = []
        # As linhas (ja quebradas) do titulo de cada update: no rpg, amarelas.
        self.heads = set()
        for line in content.split("\n"):
            folded = self.fold(line.expandtabs(4).rstrip())
            if self.HEAD.match(line):
                self.heads.update(range(len(self.lines), len(self.lines) + len(folded)))
            self.lines += folded
        self.rpg = rpg
        if rpg:
            # Some as linhas vazias do fim: a ultima pagina nao fica vazia.
            while self.lines and not self.lines[-1].strip():
                self.lines.pop()
            self.top = 0
            self.typing_from = time.monotonic()
            self.shown = 0
        else:
            self.top = 0 if start else max(0, len(self.lines) - self.ROWS)

    def page(self):
        return self.lines[self.top:self.top + self.ROWS]

    def page_chars(self):
        return sum(max(1, len(line)) for line in self.page())

    def typing(self):
        return self.rpg and self.shown < self.page_chars()

    def turn(self, top):
        """Vai para a pagina que comeca em top, e ela corre de novo."""
        self.top = top
        self.typing_from = time.monotonic()
        self.shown = 0

    def tick(self):
        if not self.rpg:
            return None
        if self.typing():
            self.shown = min(self.page_chars(), int((time.monotonic() - self.typing_from) * self.CPS))
            return "redraw"
        # A setinha da proxima pagina pisca.
        if self.top + self.ROWS < len(self.lines):
            return Animated.tick(self)
        return None

    def rpg_key(self, k):
        """Como num RPG: o botao com o texto correndo mostra a pagina toda;
        com ela inteira, vai para a proxima (na ultima, sai). Para cima volta
        uma pagina, ja inteira."""
        if k == "esc":
            return ("back", None)
        if k in ("enter", "down", "right", "pgdn"):
            if self.typing():
                self.shown = self.page_chars()
            elif self.top + self.ROWS < len(self.lines):
                self.turn(self.top + self.ROWS)
            elif k == "enter":
                return ("back", None)
        elif k in ("up", "left", "pgup") and self.top > 0:
            self.top = max(0, self.top - self.ROWS)
            self.shown = self.page_chars()
        return None

    @classmethod
    def fold(cls, line):
        if len(line) <= cls.COLS:
            return [line]
        bullet = cls.BULLET.match(line)
        hang = bullet.end() if bullet else len(line) - len(line.lstrip())
        if hang > cls.COLS // 2:
            hang = 0
        out, rest = [], line
        while len(rest) > cls.COLS:
            cut = rest.rfind(" ", 0, cls.COLS + 1)
            if cut <= hang:
                cut = cls.COLS
            out.append(rest[:cut].rstrip())
            rest = " " * hang + rest[cut:].lstrip()
        out.append(rest)
        return out

    def key(self, k):
        if self.rpg:
            return self.rpg_key(k)
        last = max(0, len(self.lines) - self.ROWS)
        step = {"up": -1, "down": 1, "pgup": -self.ROWS, "pgdn": self.ROWS, "left": -self.ROWS,
                "right": self.ROWS}.get(k)
        if step:
            self.top = min(last, max(0, self.top + step))
        elif k in ("enter", "esc"):
            return ("back", None)
        return None

    def draw(self, surf, ctx):
        if self.rpg:
            self.draw_rpg(surf, ctx)
            return
        frame(surf, ctx, self.title, [("UP DOWN", "SCROLL"), ("ENTER", "BACK")])
        pygame.draw.rect(surf, T.BG_DEEP, (T.SAFE_X - 4, 34, T.SAFE_W + 8, self.ROWS * 10 + 6))
        for i, line in enumerate(self.lines[self.top:self.top + self.ROWS]):
            text(surf, line, T.FG, T.SAFE_X, 38 + i * 10)
        if len(self.lines) > self.ROWS:
            # A barra do lado: onde a janela esta no texto.
            h = self.ROWS * 10
            size = max(8, h * self.ROWS // len(self.lines))
            pos = (h - size) * self.top // (len(self.lines) - self.ROWS)
            pygame.draw.rect(surf, T.PINK, (T.SAFE_X + T.SAFE_W + 1, 37 + pos, 2, size))

    def draw_rpg(self, surf, ctx):
        more = self.top + self.ROWS < len(self.lines)
        action = "SKIP" if self.typing() else ("NEXT" if more else "OK")
        frame(surf, ctx, self.title, [("ENTER", action), ("ESC", "BACK")])
        box = (T.SAFE_X - 4, 34, T.SAFE_W + 8, self.ROWS * 10 + 6)
        pygame.draw.rect(surf, T.BG_DEEP, box)
        # A moldura da caixa de dialogo: rosa, com o fio roxo por dentro.
        pygame.draw.rect(surf, T.PINK, box, 1)
        pygame.draw.rect(surf, T.PURPLE, (box[0] + 2, box[1] + 2, box[2] - 4, box[3] - 4), 1)
        left = self.shown
        for i, line in enumerate(self.page()):
            if left <= 0:
                break
            part = line[:left]
            left -= max(1, len(line))
            # O titulo de cada update em amarelo, como o nome de quem fala.
            color = T.YELLOW if self.top + i in self.heads else T.FG
            text(surf, part, color, T.SAFE_X, 38 + i * 10)
        if not self.typing() and more and int(time.monotonic() * 3) % 2 == 0:
            # A setinha da proxima pagina, no canto da caixa.
            x, y = box[0] + box[2] - 12, box[1] + box[3] - 9
            pygame.draw.polygon(surf, T.PINK, [(x, y), (x + 6, y), (x + 3, y + 4)])


class Live:
    """A tela de progresso do Setup (screens/progress.sh), redesenhada a
    cada evento: o alvo, a barra, a etapa e as ultimas mensagens."""

    def __init__(self, title, target, pct, step, footer, msgs):
        self.title = title
        self.target = target
        self.pct = pct
        self.step = step
        self.footer = footer
        self.msgs = msgs

    def key(self, k):
        return None

    @landscape
    def draw(self, surf, ctx):
        frame(surf, ctx, self.title, [])
        x = T.SAFE_X
        for i, part in enumerate(wrap(self.target, T.SAFE_W)[:2] if self.target else []):
            centered(surf, part, T.CYAN, 34 + i * 10)
        full = round(self.pct * 24 / 100)
        for i in range(24):
            pygame.draw.rect(surf, RAINBOW[i // 4] if i < full else T.LINE, (x + i * 12, 56, 10, 12))
        name = big("%d%%" % self.pct, 3, T.YELLOW)
        surf.blit(name, ((T.WIDTH - name.get_width()) // 2, 76))
        y = paragraph(surf, [self.step], 110, T.FG, bottom=134) + 6
        for msg in self.msgs[-3:]:
            centered(surf, wrap(msg, T.SAFE_W)[0], T.COMMENT, y)
            y += 12
        parts = wrap(self.footer, T.SAFE_W)[:2]
        for i, part in enumerate(parts):
            centered(surf, part, T.COMMENT, footer_y() - 11 * (len(parts) - 1) + i * 11)


HOURGLASS = """
FFFFFFFFF
.FYYYYYF.
.FYYYYYF.
..FYYYF..
...FYF...
....F....
...F.F...
..F...F..
.F..Y..F.
.FYYYYYF.
FFFFFFFFF
"""
_hourglass = None


def hourglass(surf, t, cx=T.SAFE_X + T.SAFE_W - 8, cy=T.HEIGHT - 20):
    """A ampulheta do canto: o Setup esta trabalhando. A areia escorre
    parada e, a cada segundo, ela vira (gira 180 graus em 0,4 s)."""
    global _hourglass
    if _hourglass is None:
        rows = HOURGLASS.split()
        _hourglass = pygame.Surface((len(rows[0]), len(rows)), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    _hourglass.set_at((x, y), T.ICON_COLORS[ch])
        _hourglass = pygame.transform.scale(_hourglass, (_hourglass.get_width() * 2, _hourglass.get_height() * 2))
    phase = t % 1.0
    angle = 0 if phase < 0.6 else (phase - 0.6) / 0.4 * 180
    img = pygame.transform.rotate(_hourglass, -angle)
    surf.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2))


# ── O card de um pacote (ui_package) ──

LOGO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "themes", "fliperos", "logos")
_logo_names = None


def theme_logo(names):
    """O logotipo do sistema (o PNG branco do tema fliperos, o mesmo do frontend
    HTML) pelo primeiro dos nomes que o indice dele conhece, ou None."""
    global _logo_names
    if _logo_names is None:
        import json
        try:
            with open(os.path.join(LOGO_DIR, "index.json"), encoding="utf-8") as f:
                data = json.load(f)
            _logo_names = dict(data.get("names", {}))
            _logo_names.update({k.replace("-", " "): v for k, v in data.get("extra", {}).items()})
        except (OSError, ValueError):
            _logo_names = {}
    for name in names:
        low = name.lower().strip()
        for key in (low, re.sub(r"[_/-]+", " ", low), low.replace(" ", "")):
            if key in _logo_names:
                try:
                    return pygame.image.load(os.path.join(LOGO_DIR, _logo_names[key])).convert_alpha()
                except (pygame.error, OSError):
                    return None
    return None


def tiny_scroll(surf, s, color, x, y, w, right=False):
    """Um texto da letra pequena em w pixels: inteiro se cabe (encostado a
    direita com right); senao ele corre, ida e volta, como o scroll_text."""
    import tiny
    full = tiny.width(s)
    if full <= w:
        tiny.text(surf, s, color, x + w if right else x, y, right=right)
        return
    img = pygame.Surface((full, 5), pygame.SRCALPHA)
    tiny.text(img, s, color, 0, 0)
    travel = full - w
    t = time.monotonic() * 30 % (2 * travel + 60)
    offset = min(travel, max(0, t - 30)) if t < travel + 30 else max(0, travel - (t - travel - 60))
    surf.blit(img, (x, y), (round(offset), 0, w, 5))


class PackageBox(Animated):
    """O card de um pacote antes de instalar (ui_package): o pacote como a
    caixa do jogo (a faixa com o logotipo do sistema, a
    imagem do jogo na capa, o nome embaixo) e, ao lado, o nome, o sistema, os
    numeros e as etiquetas, com INSTALL e CANCEL. Num pacote de varios jogos
    as capas se revezam, e a de tras ja e a seguinte. fields: os pares
    (chave, valor) de ui_package."""

    COLORS = {"cyan": T.CYAN, "orange": T.ORANGE, "green": T.GREEN, "pink": T.PINK, "purple": T.PURPLE,
              "yellow": T.YELLOW, "red": T.RED, "gray": T.COMMENT}
    TURN = 2.5      # os segundos de cada capa
    BOX = (34, 40, 92, 132)

    def __init__(self, title, fields, yes="INSTALL", no="CANCEL"):
        self.title = title
        self.labels = (yes, no)
        self.choice = 0
        get = {}
        self.art, self.rows, self.tags = [], [], []
        for key, value in fields:
            if key == "art":
                path, _, game = value.partition("\t")
                self.art.append((path, game))
            elif key == "row":
                self.rows.append(tuple((value.split("|", 1) + [""])[:2]))
            elif key == "tag":
                label, _, color = value.partition("|")
                self.tags.append((label, self.COLORS.get(color, T.CYAN)))
            else:
                get[key] = value
        self.name = get.get("name", "")
        self.system = get.get("system", "")
        self.color = self.COLORS.get(get.get("color", ""), T.CYAN)
        self.logo_names = [n for n in get.get("logo", "").split("\x1d") if n]
        self.gamelogo = get.get("gamelogo", "")
        self.kind = get.get("kind", "")
        self._img = {}
        self._logo = False

    def key(self, k):
        if k in ("left", "right", "up", "down"):
            self.choice ^= 1
        elif k == "esc":
            return ("back", None)
        elif k == "enter":
            return ("select", "yes" if self.choice == 0 else "no")
        return None

    def image(self, path, w, h, cover=True):
        """A imagem do arquivo em w x h (cover: cobrindo, cortada no meio;
        senao inteira dentro dele), ou None."""
        key = (path, w, h, cover)
        if key not in self._img:
            try:
                src = pygame.image.load(path).convert_alpha()
            except (pygame.error, OSError):
                self._img[key] = None
                return None
            iw, ih = src.get_size()
            k = (max if cover else min)(w / iw, h / ih)
            img = pygame.transform.smoothscale(src, (max(1, round(iw * k)), max(1, round(ih * k))))
            if cover:
                out = pygame.Surface((w, h), pygame.SRCALPHA)
                out.blit(img, ((w - img.get_width()) // 2, (h - img.get_height()) // 2))
                img = out
            self._img[key] = img
        return self._img[key]

    def system_logo(self, w, h):
        """O logotipo do sistema em w x h, escuro (na faixa colorida), ou None."""
        if self._logo is False:
            self._logo = theme_logo(self.logo_names)
        if self._logo is None:
            return None
        key = ("logo", w, h)
        if key not in self._img:
            iw, ih = self._logo.get_size()
            k = min(w / iw, h / ih)
            img = pygame.transform.smoothscale(self._logo, (max(1, round(iw * k)), max(1, round(ih * k))))
            img.fill(T.SPACE + (255,), special_flags=pygame.BLEND_RGBA_MULT)
            self._img[key] = img
        return self._img[key]

    def draw_box(self, surf, now):
        import tiny
        bx, by, bw, bh = self.BOX
        side = [(bx + bw, by), (bx + bw + 10, by + 6), (bx + bw + 10, by + bh + 4), (bx + bw, by + bh)]
        pygame.draw.polygon(surf, T.BG_DEEP, side)
        pygame.draw.polygon(surf, T.LINE, side, 1)
        pygame.draw.rect(surf, (12, 12, 16), (bx, by, bw, bh))
        # A faixa do sistema: o logotipo dele ou, sem logotipo, o nome.
        pygame.draw.rect(surf, self.color, (bx, by, bw, 14))
        logo = self.system_logo(bw - 10, 9)
        if logo:
            surf.blit(logo, (bx + (bw - logo.get_width()) // 2, by + 3))
        else:
            tiny_scroll(surf, self.system.upper(), T.SPACE, bx + 4, by + 5, bw - 8)
        cw, ch = bw - 14, bh - 34
        arts = [a for a in self.art if self.image(a[0], cw, ch)]
        if len(arts) > 1:
            turn = int(now / self.TURN) % len(arts)
            surf.blit(self.image(arts[(turn + 1) % len(arts)][0], cw, ch), (bx + 10, by + 22))
            front = self.image(arts[turn][0], cw, ch)
            pygame.draw.rect(surf, T.FG, (bx + 3, by + 17, cw + 2, ch + 2))
            surf.blit(front, (bx + 4, by + 18))
            caption = "%d/%d %s" % (turn + 1, len(arts), arts[turn][1])
        elif arts:
            surf.blit(self.image(arts[0][0], bw - 8, ch), (bx + 4, by + 18))
            caption = self.name
        else:
            # Sem imagem: o desenho do tipo de pacote no meio da capa.
            pygame.draw.rect(surf, T.BG_DEEP, (bx + 4, by + 18, bw - 8, ch))
            icon = T.icon({"custom": "customgames", "theme": "frontend"}.get(self.kind, "games"), 2)
            if icon:
                surf.blit(icon, (bx + (bw - icon.get_width()) // 2, by + 18 + (ch - icon.get_height()) // 2))
            caption = self.name
        # Embaixo da capa: o logotipo do jogo, quando o pacote traz um; senao o nome.
        glogo = self.image(self.gamelogo, bw - 8, 10, cover=False) if self.gamelogo and len(arts) < 2 else None
        if glogo:
            surf.blit(glogo, (bx + (bw - glogo.get_width()) // 2, by + bh - 13))
        elif tiny.width(caption.upper()) <= bw - 8:
            tiny.centered(surf, caption, T.FG, bx + bw // 2, by + bh - 11)
        else:
            tiny_scroll(surf, caption.upper(), T.FG, bx + 4, by + bh - 11, bw - 8)
        pygame.draw.rect(surf, T.LINE, (bx, by, bw, bh), 1)

    def draw(self, surf, ctx):
        import tiny
        frame(surf, ctx, self.title, [("< >", "SELECT"), ("ENTER", "OK"), ("ESC", "BACK")])
        now = ctx.get("now", time.monotonic()) if isinstance(ctx, dict) else time.monotonic()
        self.draw_box(surf, now)
        x, y, w = 164, 42, 140
        # O nome em ate duas linhas; o que sobra corre na segunda.
        lines = wrap(self.name, w) or [""]
        if len(lines) > 2:
            lines = [lines[0], " ".join(lines[1:])]
        for line in lines:
            scroll_text(surf, line, T.FG, x, y, w)
            y += 11
        tiny_scroll(surf, self.system.upper(), self.color, x, y + 1, w)
        y += 14
        for label, value in self.rows[:6]:
            label = label.upper()
            tiny.text(surf, label, T.COMMENT, x, y)
            lw = tiny.width(label) + 6
            tiny_scroll(surf, value.upper(), T.YELLOW, x + lw, y, w - lw, right=True)
            pygame.draw.line(surf, T.LINE, (x, y + 7), (x + w, y + 7))
            y += 11
        if self.tags:
            y += 4
            tx = x
            for label, color in self.tags:
                label = label.upper()
                cw = tiny.width(label) + 6
                if tx + cw > x + w:
                    tx, y = x, y + 12
                pygame.draw.rect(surf, color, (tx, y, cw, 9))
                tiny.text(surf, label, T.SPACE, tx + 3, y + 2)
                tx += cw + 3
            y += 9
        y = min(max(y + 8, 140), footer_y() - 52)
        button(surf, self.labels[0], x + w // 2, y, self.choice == 0, w, "ok")
        button(surf, self.labels[1], x + w // 2, y + 24, self.choice == 1, w, "cancel")
