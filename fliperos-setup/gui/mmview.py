# As telas proprias do Matchmaker (gui/fliperos-matchmaker), no visual do
# modo lista do frontend: a conferencia ao abrir, o lobby de um jogo, a sala da
# party, a copia da ROM e o cartao do jogo. O inicio e a lista do proprio
# frontend (o Matchmaker herda a classe dele e o feview a desenha); daqui ela
# usa so a ponta direita das linhas (counts_tail, rom_tail) e o pedaco do
# painel com quem esta online (online_panel). Por cima de tudo, o que o
# frontend poe (o Tab, o guia, o aviso, a musica: feview.draw_top).
# draw(mm, agora) desenha em mm.back, a tela de 320x240.

import math
import os
import random

import pygame

import fedata
import feview
import theme as T
import widgets as W

WW, HH = T.WIDTH, T.HEIGHT
ICONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons", "matchmaker")
IND = 14            # o recuo de um nivel da arvore (o dos clones e 26: aqui cabe mais)
PITCH = 14          # a altura de uma linha da lista (a do frontend)
_icons = {}


def icon(name):
    """Um icone de 16 bits do Matchmaker (tools/matchmaker/assets.py), ou None."""
    if name not in _icons:
        try:
            img = pygame.image.load(os.path.join(ICONS_DIR, name + ".png"))
            _icons[name] = img.convert_alpha() if pygame.display.get_surface() else img
        except (pygame.error, OSError):
            _icons[name] = None
    return _icons[name]


GLOBE_FPS = 8       # o globo do topo: os quadros da tira globe_spin por segundo (uma volta em 3 s)
_globe = []


def globe_frame(now):
    """O quadro de agora do globo que gira a esquerda do logotipo do topo (a
    tira icons/matchmaker/globe_spin.png, quadrados lado a lado), ou None."""
    if not _globe:
        sheet = icon("globe_spin")
        if sheet is None:
            return None
        h = sheet.get_height()
        _globe.extend(sheet.subsurface((i * h, 0, h, h)) for i in range(sheet.get_width() // h))
    return _globe[int(now * GLOBE_FPS) % len(_globe)]


def blit(ui, img, x, y):
    if img is not None:
        ui.blit(img, (x, y))


def blit_w(ui, img, x, y):
    """Desenha e devolve a largura (14 sem o icone: o lugar dele fica)."""
    if img is None:
        return 14
    ui.blit(img, (x, y))
    return img.get_width()


def mid(ui, img, x, text_y):
    """O icone no meio da linha de texto de 8 px que comeca em text_y; devolve a largura."""
    if img is None:
        return 0
    ui.blit(img, (x, text_y + (8 - img.get_height()) // 2))
    return img.get_width()


def fade(color, bg, k):
    """color misturada ao fundo: k da cor (a #tag meio transparente)."""
    return tuple(round(c * k + b * (1 - k)) for c, b in zip(color[:3], bg[:3]))


PING_STEPS = (40, 80, 130)     # as faixas do ping (ms): verde, amarelo, laranja; acima, vermelho


def ping_level(ms):
    """A faixa do ping: 0 (verde) a 3 (vermelho); 4 sem ping conhecido."""
    if not isinstance(ms, (int, float)) or isinstance(ms, bool):
        return len(PING_STEPS) + 1
    return next((i for i, top in enumerate(PING_STEPS) if ms <= top), len(PING_STEPS))


def ping_icon(ms):
    if ms is None:
        return None
    return icon("ping_%d" % (4 - ping_level(ms)))


def ping_color(ms):
    return (T.GREEN, T.YELLOW, T.ORANGE, T.RED)[min(3, ping_level(ms))]


def ft_label(ft):
    """O FT de um duelo como aparece: FT7, ou FREE (o 0: jogo livre, sem fim)."""
    return "FREE" if ft == 0 else "FT%d" % (ft if isinstance(ft, int) else 5)


def tri(ui, x, y, d, color, h=7):
    """Uma seta triangular de pixels inteiros (nitida no tubo), h de altura
    (impar): d "left", "right", "up" ou "down"; (x, y) o canto de cima a
    esquerda. Devolve a largura."""
    n = h // 2 + 1
    for i in range(n):
        if d in ("left", "right"):
            col = x + (i if d == "left" else n - 1 - i)
            pygame.draw.line(ui, color, (col, y + n - 1 - i), (col, y + n - 1 + i))
        else:
            row = y + (i if d == "up" else n - 1 - i)
            pygame.draw.line(ui, color, (x + n - 1 - i, row), (x + n - 1 + i, row))
    return n if d in ("left", "right") else h


def hint_line(ui, items, cx, y, color, small=False, arrow=None):
    """A linha das dicas com setas em vez de palavras: items [(seta, texto,
    seta_depois)]; as setas na cor do sistema (arrow, rosa), o texto em color,
    centrada em cx. small: a fonte pequena (tiny)."""
    import tiny
    arrow = arrow or T.PINK
    width, text = (tiny.width, tiny.text) if small else (W.width, W.text)
    h = 5 if small else 7
    gap, sep = 3, 14

    def tri_w(d):
        return h // 2 + 1 if d in ("left", "right") else h
    total = sum(tri_w(d) + gap + width(t) for d, t, _ in items) + sep * (len(items) - 1)
    x = cx - total // 2
    for d, t, after in items:
        if not after:
            dy = (h - (h // 2 + 1)) // 2 if d in ("up", "down") else 0
            x += tri(ui, x, y + dy, d, arrow, h) + gap
        text(ui, t, color, x, y)
        x += width(t)
        if after:
            x += gap
            x += tri(ui, x, y, d, arrow, h)
        x += sep


def person(ui, x, y, color):
    """O boneco de 8 px do numero de jogadores."""
    pygame.draw.rect(ui, color, (x + 2, y, 4, 3))
    pygame.draw.rect(ui, color, (x, y + 4, 8, 4))


def tag_text(p, w, prefix=""):
    """NICK#tag cortado em w pixels: o apelido em maiusculas e a tag em
    minusculas (o feview.fit poe tudo em maiusculas)."""
    s = prefix + "%s#%s" % (p.get("nick", "?").upper(), p.get("tag", ""))
    while s and W.width(s) > w:
        s = s[:-1]
    return s


def title_of(game):
    return fedata.short_title(game) if game and game.get("Name") else "?"


# ── A lista ───────────────────────────────────────────────────────

def geom():
    """(x, largura, y, linhas) da lista e (x, y, largura, altura) da imagem: as do frontend."""
    (lx, lw, y0, nrows), box = feview.list_geom()
    return lx, lw, y0, nrows, box


def select(ui, x, y, now):
    """A moldura rosa da linha escolhida, de x ate a ponta da lista (o icone dentro)."""
    lx, lw = geom()[:2]
    rect = (x - 4, y, lx + lw - x + 4, 12)
    feview.tile_frame(ui, rect, True, now)
    pygame.draw.rect(ui, T.PINK, rect, 1)


def rails(ui, y, level, last, outer=False):
    """Os trilhos da arvore: o de fora (nivel 2, se o grupo de cima continua)
    e o L do nivel da linha, descendo do meio do [+] de cima."""
    lx = geom()[0]
    if level == 2 and outer:
        pygame.draw.line(ui, T.LINE, (lx + 5, y - 3), (lx + 5, y + 14))
    base = lx + IND * (level - 1)
    pygame.draw.line(ui, T.LINE, (base + 5, y - 3), (base + 5, y + (5 if last else 14)))
    pygame.draw.line(ui, T.LINE, (base + 5, y + 5), (base + 11, y + 5))


def group_row(ui, y, row, on, now):
    """ONLINE NOW, LOOKING, PLAYING...: o [+] e, na ponta, quantos."""
    lx, lw = geom()[:2]
    if on:
        select(ui, lx, y, now)
    feview.expand_mark(ui, lx, y + 1, row["open"])
    color = T.FG if row["open"] or on else T.COMMENT
    W.text(ui, row["name"], color, lx + 14, y + 2)
    W.text(ui, str(row["count"]), color, lx + lw - 6, y + 2, right=True)


# A ponta direita de um jogo na lista do inicio (a do frontend, feview.list_row,
# pelo row_side do Matchmaker): o boneco e quantos jogam (so cartas de duelo,
# ninguem jogando: quantas, em rosa); o jogo que o gabinete nao tem, a seta de
# baixar. As luvas ficam so no painel.
def counts_width(players, looking):
    return 10 + 8 * len(str(players or looking))


def counts_tail(ui, right, y, players, looking):
    x = right - counts_width(players, looking)
    color = T.CYAN if players else T.PINK
    person(ui, x, y + 2, color)
    W.text(ui, str(players or looking), color, x + 10, y + 2)


def rom_width():
    img = icon("rom_10")
    return img.get_width() if img is not None else 0


def rom_tail(ui, right, y):
    mid(ui, icon("rom_10"), right - rom_width(), y + 2)


def player_row(ui, y, row, on, now, me_id=None):
    """Um jogador: Wi-Fi ou cabo, NICK e a #tag meio apagada; na ponta, as
    barras do ping (ou quanto da ROM ja baixou)."""
    lx, lw = geom()[:2]
    level = row.get("level", 1)
    rails(ui, y, level, row.get("last", False), row.get("outer", False))
    x = lx + IND * level
    if on:
        select(ui, x, y, now)
    p = row["player"]
    if p.get("outside"):
        outside_row(ui, x, y, p, on)
        return
    mid(ui, icon("wifi_10" if p.get("conn") == "wifi" else "cable_10"), x, y + 2)
    x += 12
    you = me_id is not None and p.get("id") == me_id
    downloading = p.get("state") == "download"
    color = T.FG if on else T.PINK if you else T.ORANGE if downloading else T.CYAN
    if you:                                 # este gabinete: YOU, sem o apelido e a #tag
        W.text(ui, "YOU", color, x, y + 2)
    else:
        nick = p.get("nick", "?")
        W.text(ui, nick, color, x, y + 2)
        bg = (0x2C, 0x2C, 0x3C) if on else T.SPACE
        W.text(ui, "#" + p.get("tag", ""), fade(color, bg, 0.5), x + W.width(nick), y + 2)
    right = lx + lw - 6
    if downloading and p.get("pct") is not None:
        W.text(ui, "%d%%" % p["pct"], T.ORANGE, right, y + 2, right=True)
    else:
        img = ping_icon(p.get("rtt"))
        if img is not None:
            mid(ui, img, right - img.get_width(), y + 2)


OUTSIDE_RIGHT = {"update": ("UPDATE", "ORANGE"), "norom": ("NO ROM", "COMMENT")}


def outside_row(ui, x, y, p, on):
    """Uma partida do lobby publico do CPS-2 Recomp (cps2lobby, fora do FliperOS):
    o globo no lugar do cabo, o nome sem #tag e, na ponta, o ping (o palpite do
    servico), UPDATE (uma versao mais nova) ou NO ROM (o set nao esta aqui)."""
    lx, lw = geom()[:2]
    mid(ui, icon("online_10"), x, y + 2)
    x += 12
    status = p.get("status")
    color = T.FG if on else T.COMMENT if status == "norom" else T.CYAN
    right = lx + lw - 6
    label = OUTSIDE_RIGHT.get(status)
    room = right - x - (W.width(label[0]) + 6 if label else 0)
    W.text(ui, feview.fit(p.get("nick", "?"), room), color, x, y + 2)
    if label:
        W.text(ui, label[0], getattr(T, label[1]), right, y + 2, right=True)
    else:
        img = ping_icon(p.get("rtt"))
        if img is not None:
            mid(ui, img, right - img.get_width(), y + 2)


def sub_row(ui, y, row, on, now):
    """Quem joga junto: "KIWI VS LYNX 2-1" ou "PARTY OTTER 2/2", com o [+]."""
    lx, lw = geom()[:2]
    rails(ui, y, 1, row.get("last", False))
    x = lx + IND
    if on:
        select(ui, x, y, now)
    feview.expand_mark(ui, x, y + 1, row["open"])
    right = lx + lw - 6
    W.text(ui, feview.fit(row["text"], right - (x + 14) - 8 * len(row["right"]) - 6),
           T.FG if row["open"] or on else T.COMMENT, x + 14, y + 2)
    if row["right"]:
        W.text(ui, row["right"], T.YELLOW if "-" in row["right"] else T.GREEN, right, y + 2, right=True)


def draw_rows(mm, ui, rows, cursor, now, kinds, top=0):
    """As linhas, cada uma numa parte da porta dupla (top: as primeiras
    linhas da tela que nao sao da lista, como o titulo do jogo no lobby);
    a barra rosa e o contador n/N embaixo, como no frontend."""
    lx, lw, y0, nrows, _ = geom()
    shown = nrows - top
    first = max(0, min(cursor - shown // 2, len(rows) - shown))
    for i in range(first, min(len(rows), first + shown)):
        y = y0 + (top + i - first) * PITCH
        with feview.part(mm, ui, "row", top + i - first) as s:
            kinds(s, y, rows[i], i == cursor)
    with feview.part(mm, ui, "chrome") as s:
        W.scrollbar(s, lx + lw + 4, y0, nrows * PITCH - 2, first, shown, max(shown, len(rows)))
        count = "%d/%d" % (cursor + 1, len(rows)) if rows else "0/0"
        W.text(s, count, T.LINE, lx + lw, y0 + nrows * PITCH + 1, right=True)


# ── O painel ──────────────────────────────────────────────────────

def art_box(mm, ui, game):
    """A imagem do jogo na moldura rosa com a sombra roxa (a do frontend) e o
    logo por cima da borda de baixo; devolve (x, y onde o texto comeca, largura)."""
    _, (px, py, pw, ph) = feview.list_geom()
    real = game is not None and not game.get("_missing") and game.get("_system")
    with feview.part(mm, ui, "picture") as s:
        W.block(s, (px, py, pw, ph), T.BG_DEEP, T.PURPLE)
        shot = None
        if real:
            try:
                shot = feview.picture(mm, game, pw - 4, ph - 4)
            except Exception:       # uma imagem estragada nao derruba a tela
                shot = None
        if shot is not None:
            feview.blit_center(s, shot, px + 2, py + 2, pw - 4, ph - 4)
        elif game is not None and game.get("_missing"):
            rom = icon("rom_16")
            if rom is not None:
                s.blit(rom, (px + (pw - rom.get_width()) // 2, py + (ph - rom.get_height()) // 2))
        pygame.draw.rect(s, T.PINK, (px, py, pw, ph), 2)
    logo = None
    if real:
        try:
            logo = feview.image(mm, feview.media(mm, game, "logo"), min(pw - 8, 200), 28)
        except Exception:
            logo = None
    if logo is not None:
        with feview.part(mm, ui, "logo") as s:
            feview.blit_center(s, logo, px, py + ph - 14, pw, 28)
    return px, py + ph + (18 if logo is not None else 6), pw


def online_panel(mm, ui, game, px, y, counts):
    """No painel da lista do inicio (feview.draw_list, pelo list_panel do
    Matchmaker), depois dos icones do jogo: sem o jogo aqui, o aviso; quantos
    estao online (o globo) e procuram duelo (as luvas), ou nada sem ninguem; a
    conexao caida.
    Devolve a altura usada."""
    top = y
    if game.get("_missing"):
        W.text(ui, "NOT ON THIS", T.ORANGE, px, y)
        W.text(ui, "CABINET", T.ORANGE, px, y + 10)
        y += 24
    players, looking = counts.get("players", 0), counts.get("looking", 0)
    if players or looking:
        # (so cartas de duelo, ninguem jogando: o globo apagado e as luvas)
        x = px + blit_w(ui, icon("online_14" if players else "online_dim_14"), px, y) + 4
        W.text(ui, str(players), T.CYAN if players else T.COMMENT, x, y + 3)
        x += 8 * len(str(players)) + 10
        if looking:
            gl = icon("gloves_14")
            if gl is not None:
                ui.blit(gl, (x, y + (14 - gl.get_height()) // 2))
                x += gl.get_width() + 4
            W.text(ui, str(looking), T.PINK, x, y + 3)
        y += 18
    if mm.status() != "online":
        W.text(ui, "RECONNECTING", T.ORANGE, px, y)
        y += 12
    return y - top + 2


STATE_TEXT = {"looking": ("LOOKING", T.PINK), "playing": ("PLAYING", T.YELLOW), "party": ("IN A PARTY", T.GREEN),
              "download": ("GETTING THE ROM", T.ORANGE), "idle": ("IDLE", T.COMMENT)}


def panel_player(mm, ui, p, game, players):
    """O jogador da linha: NICK#tag, a conexao e o ping, e o que ele faz
    (contra quem joga, a party, quanto da ROM ja baixou)."""
    px, y, pw = art_box(mm, ui, game)
    if T.VERTICAL:
        return
    you = p.get("id") is not None and p.get("id") == mm.me_id()
    with feview.part(mm, ui, "text") as s:
        W.text(s, "YOU" if you else tag_text(p, pw + 8), T.PINK if you else T.YELLOW, px, y)
    with feview.part(mm, ui, "icons") as s:
        y += 16
        x = px + mid(s, icon("wifi_10" if p.get("conn") == "wifi" else "cable_10"), px, y) + 4
        rtt = p.get("rtt")
        if rtt is not None:
            x += mid(s, ping_icon(rtt), x, y) + 4
            W.text(s, "%dMS" % rtt, ping_color(rtt), x, y)
        y += 16
        st = p.get("state") or "idle"
        text, color = STATE_TEXT.get(st, STATE_TEXT["idle"])
        group = p.get("group")
        mates = [q for q in players if group and q.get("group") == group and q.get("id") != p.get("id")]
        if st == "playing" and not group:
            # Sozinho online (o radar): uma party de um com vaga (mmdata.alone).
            W.text(s, feview.fit("PARTY OF 1", pw + 8), T.GREEN, px, y)
            if not you:
                W.text(s, feview.fit("PRESS TO JOIN", pw + 8), T.GREEN, px, y + 14)
            return
        if st == "playing" and mates:
            text = "VS YOU" if mates[0].get("id") == mm.me_id() else tag_text(mates[0], pw + 8, "VS ")
        elif st in ("party", "download") and group:
            text = "PARTY OF %d" % (len(mates) + 1)
        W.text(s, text if st == "playing" and mates else feview.fit(text, pw + 8), color, px, y)
        if st == "download" and p.get("pct") is not None:
            W.text(s, "ROM %d%%" % p["pct"], T.ORANGE, px, y + 14)


# ── As telas ──────────────────────────────────────────────────────

def draw_title(mm, ui, cat=None):
    """A faixa do titulo (W.frame) com o logotipo escrito do sistema da
    pagina (o da lista do frontend); sem pagina, MATCHMAKER."""
    name = (cat or {}).get("name") or "MATCHMAKER"
    with feview.part(mm, ui, "title") as s:
        W.frame(s, {}, name, [])
        feview.title_logo(s, feview.cat_logo(cat) if cat else name, feview.title_mark(mm), name)


# Os icones chapados, como os do frontend (feview.back_icon, reset_icon...):
# uma cor so (a do azulejo aceso, ou COMMENT apagado), desenhados no tamanho
# de uso (k: 1 = 12 px, 2 = 24 px), sem ampliar (a ampliacao borrava as pontas).
def _retry(leaf, c, k):
    o, r, w = 8 * k, 5 * k, 2 * k
    pygame.draw.circle(leaf, c, (o, o), r, w)
    # A abertura em cima a direita, e a ponta subindo para ela.
    pygame.draw.polygon(leaf, (0, 0, 0, 0), [(o, o), (o, 0), (o + 8 * k, 0), (o + 8 * k, o - k)])
    tip = o + r - w // 2
    pygame.draw.polygon(leaf, c, [(tip - 3 * k, o - k), (tip + 3 * k, o - k), (tip, o - 5 * k)])


def _back(leaf, c, k):
    o = 8 * k
    pygame.draw.polygon(leaf, c, [(o - 6 * k, o), (o - k, o - 5 * k), (o - k, o + 5 * k)])
    leaf.fill(c, (o - k, o - 2 * k, 7 * k, 4 * k))


def _report(leaf, c, k):
    o = 8 * k
    pygame.draw.polygon(leaf, c, [(o, o - 6 * k), (o + 6 * k, o + 5 * k), (o - 6 * k, o + 5 * k)])
    leaf.fill((0, 0, 0, 0), (o - k // 2, o - 2 * k, max(1, k), 4 * k))
    leaf.fill((0, 0, 0, 0), (o - k // 2, o + 3 * k, max(1, k), max(1, k)))


def _close(leaf, c, k):
    o = 8 * k
    pygame.draw.line(leaf, c, (o - 4 * k, o - 4 * k), (o + 4 * k, o + 4 * k), 3 * k)
    pygame.draw.line(leaf, c, (o - 4 * k, o + 4 * k), (o + 4 * k, o - 4 * k), 3 * k)


FLAT = {"retry": _retry, "back": _back, "report": _report, "close": _close}


def flat_icon(ui, name, cx, cy, color, scale=2):
    """Um icone chapado (FLAT) centrado em (cx, cy), no tamanho scale."""
    leaf = pygame.Surface((16 * scale, 16 * scale), pygame.SRCALPHA)
    FLAT[name](leaf, color, scale)
    ui.blit(leaf, (cx - leaf.get_width() // 2, cy - leaf.get_height() // 2))


def flat_tiles(ui, tiles, sel, y, now, size=36, gap=12):
    """Azulejos como os do menu do jogo do frontend: [(icone, cor acesa,
    rotulo)]; o escolhido com a borda rosa e o brilho, o icone na cor dele, e
    o rotulo dele embaixo, em amarelo."""
    x0 = (WW - (len(tiles) * size + (len(tiles) - 1) * gap)) // 2
    for i, (name, color, _) in enumerate(tiles):
        x, on = x0 + i * (size + gap), sel == i
        feview.tile_frame(ui, (x, y, size, size), on, now)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (x, y, size, size), 2 if on else 1)
        flat_icon(ui, name, x + size // 2, y + size // 2, color if on else T.COMMENT)
    centered(ui, tiles[sel][2], T.YELLOW, y + size + 5)


def art_base(mm, ui, g, title, now, alpha=222):
    """A base do resultado e da copia do jogo: a arte do jogo bem apagada no
    fundo e, em cima, a faixa do titulo (escura, com a linha rosa e a sombra
    roxa embaixo; o nome corre se nao cabe)."""
    ui.fill(T.SPACE)
    if g is not None and not g.get("_missing") and g.get("_system"):
        try:
            bg = feview.picture(mm, g, WW, HH)
        except Exception:
            bg = None
        if bg is not None:
            feview.blit_center(ui, bg, 0, 0, WW, HH)
    feview.dim(ui, alpha)
    ui.fill(T.BG_DEEP, (0, 0, WW, 20))
    ui.fill(T.PINK, (0, 20, WW, 1))
    ui.fill(T.PURPLE, (0, 21, WW, 1))
    title = (title or "").upper()
    img = feview.text_img(title, T.YELLOW)
    name = pygame.Surface((img.get_width() + 1, img.get_height() + 1), pygame.SRCALPHA)
    name.blit(feview.text_img(title, TEXT_SHADOW), (1, 1))
    name.blit(img, (0, 0))
    feview.ticker(ui, name, max(8, (WW - name.get_width()) // 2), 6, WW - 16, now)


def centered(ui, s, color, y):
    W.text(ui, s, color, (WW - W.width(s)) // 2, y)


def centered_lines(ui, s, color, y, w=None):
    """O texto no meio, em quantas linhas precisar na largura w (a do cartao:
    numa tela estreita, o monitor em pe, um aviso quebra em vez de vazar)."""
    for i, line in enumerate(wrap(s, w or WW - 36)):
        centered(ui, line, color, y + i * 10)


def draw_checking(mm, ui, now):
    """Ao abrir: a internet e o servidor sendo conferidos."""
    draw_title(mm, ui)
    feview.globe_icon(ui, WW // 2, HH // 2 - 24, 14, True)
    dots = int(now * 3) % 4
    centered(ui, "CONNECTING" + "." * dots + " " * (3 - dots), T.CYAN, HH // 2 + 4)


OFFLINE_TEXT = {
    "internet": ("NO INTERNET", ["THE MATCHMAKER ONLY", "WORKS ONLINE."], ["CHECK THE CABLE", "OR THE WI-FI."]),
    "server": ("SERVER OFFLINE", ["THE INTERNET IS FINE,", "BUT THE MATCHMAKER", "SERVER DOES NOT ANSWER."],
               ["TRY AGAIN IN A WHILE."]),
    "refused": ("NOT ALLOWED", ["THE SERVER DID NOT", "LET THIS CABINET IN."], []),
    "nick": ("NICKNAME REFUSED", ["THE SERVER DID NOT", "ACCEPT THIS NICKNAME."], ["CHOOSE ANOTHER ONE."]),
    "banned": ("BANNED", ["THIS CABINET CANNOT", "PLAY ONLINE FOR NOW."], []),
    # Todos online jogam o mesmo FliperOS (fliperos-matchmaker UPDATE_KINDS):
    # {latest} e {level} vem de mm.update_info (offline_text).
    "update": ("UPDATE NEEDED", ["EVERYONE ONLINE PLAYS", "FliperOS UPDATE {latest}."],
               ["THIS CABINET IS AT {level}."]),
    "updatefail": ("UPDATE FAILED", ["THE UPDATE DID NOT FINISH.", "ONLINE PLAY NEEDS IT."],
                   ["IF IT KEEPS FAILING, UPDATE", "IN SETUP > SYSTEM."]),
    "updatewait": ("ALMOST THERE", ["UPDATE {latest} IS STILL", "REACHING THE SERVERS."],
                   ["TRY AGAIN IN A FEW MINUTES."]),
}


def offline_text(mm):
    """(titulo, linhas, dica) do aviso de agora, com os numeros do update."""
    title, lines, hint = OFFLINE_TEXT.get(mm.offline, OFFLINE_TEXT["server"])
    info = getattr(mm, "update_info", None) or {}
    nums = {"latest": info.get("latest") if info.get("latest") is not None else "",
            "level": info.get("level") if info.get("level") is not None else "?"}
    lines = [ln.format(**nums).replace(" .", ".") for ln in lines]
    hint = [ln.format(**nums) for ln in hint]
    if mm.offline == "update" and info.get("reboot"):
        hint = hint + ["IT RESTARTS AT THE END."]
    return title, lines, hint


def banned_until(until):
    """A linha do fim do banimento: UNTIL 2026-12-09 (no relogio daqui), ou FOR GOOD."""
    import time as _time
    if not isinstance(until, (int, float)) or isinstance(until, bool):
        return "FOR GOOD."
    return "UNTIL " + _time.strftime("%Y-%m-%d %H:%M", _time.localtime(until))
# A primeira saida do aviso: tentar de novo, ou (o apelido recusado) escolher outro.
OFFLINE_FIRST = {"nick": "NICKNAME", "update": "UPDATE"}
OFFLINE_CHOICES = ("retry", "back")
OFFLINE_COLORS = (T.CYAN, T.PINK)
GREEN_DIM_GLOBE = (0x3C, 0x6E, 0x50)       # (o globo apagado do aviso: um pouco mais claro que o GREEN_DIM)
OFFLINE_LABELS = ("TRY AGAIN", "BACK")


def draw_offline(mm, ui, now):
    """Sem internet, sem o servidor ou recusado: o aviso e as duas saidas,
    TRY AGAIN e BACK (as telas 14 e 14b do plano)."""
    draw_title(mm, ui)
    dark = pygame.Surface((WW, HH), pygame.SRCALPHA)
    dark.fill(tuple(T.SPACE[:3]) + (150,))
    ui.blit(dark, (0, 0))
    title, lines, hint = offline_text(mm)
    if mm.offline == "banned":
        hint = [banned_until((getattr(mm, "snap", None) or {}).get("until"))]
    w = min(240, WW - 16)
    x0, y0, h = (WW - w) // 2, 24, 190
    W.block(ui, (x0, y0, w, h), T.BG_DEEP, T.PURPLE)
    pygame.draw.rect(ui, T.PINK, (x0, y0, w, h), 1)
    gx, gy = WW // 2, y0 + 25
    feview.globe_icon(ui, gx, gy, 13, False, GREEN_DIM_GLOBE)
    W.block(ui, (gx + 6, gy + 3, 13, 13), T.BG_DEEP, None)
    flat_icon(ui, "close", gx + 12, gy + 9, T.RED, 1)
    big = W.big(title, 2, [T.ORANGE, T.ORANGE, T.YELLOW])
    shadow = W.big(title, 2, [T.PURPLE])
    bx = (WW - big.get_width()) // 2
    ui.blit(shadow, (bx + 1, y0 + 47))
    ui.blit(big, (bx, y0 + 46))
    y = y0 + 70
    for ln in lines:
        centered(ui, ln, T.ORANGE, y)
        y += 12
    y += 4
    for ln in hint:
        centered(ui, ln, T.COMMENT, y)
        y += 12
    size, gap = 44, 10
    tx, ty = (WW - (2 * size + gap)) // 2, y0 + h - size - 22
    for i, name in enumerate(OFFLINE_CHOICES):
        x = tx + i * (size + gap)
        on = mm.offline_choice == i
        feview.tile_frame(ui, (x, ty, size, size), on, now)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (x, ty, size, size), 2 if on else 1)
        flat_icon(ui, name, x + size // 2, ty + size // 2, OFFLINE_COLORS[i] if on else T.COMMENT)
    label = OFFLINE_LABELS[mm.offline_choice]
    if mm.offline_choice == 0:
        label = OFFLINE_FIRST.get(mm.offline, label)
    centered(ui, label, T.YELLOW, ty + size + 6)


def draw_updating(mm, ui, now):
    """O update antes de jogar online: a barra do fliperos-update, o passo de
    agora (corre se nao cabe) e o aviso de nao desligar. Nenhum botao sai."""
    draw_title(mm, ui)
    upd = getattr(mm, "upd", None) or {}
    info = getattr(mm, "update_info", None) or {}
    feview.card(ui, (14, 30, WW - 28, 170))
    # (o UPDATE TO PLAY do CPS-2 Recomp usa a mesma tela: title e sub no upd)
    shadowed(ui, upd.get("title") or "UPDATING FliperOS", T.CYAN, WW // 2, 38)
    if upd.get("sub"):
        centered(ui, upd["sub"], T.FG, 58)
    elif info.get("latest") is not None:
        centered(ui, "TO UPDATE %s" % info["latest"], T.FG, 58)
    lit = int(now * 6) % 7
    for i in range(6):
        feview.play_icon(ui, WW // 2 - 42 + i * 16, 78, T.GREEN if i < lit else feview.GREEN_DIM, 0.6)
    pct = max(0, min(100, int(upd.get("pct") or 0)))
    W.block(ui, (34, 104, WW - 68, 16), T.SPACE, None)
    pygame.draw.rect(ui, T.LINE, (34, 104, WW - 68, 16), 1)
    if pct:
        ui.fill(T.GREEN, (36, 106, round((WW - 72) * pct / 100), 12))
    centered(ui, "%d%%" % pct, T.FG, 126)
    msg = upd.get("msg") or ""
    if msg:
        img = feview.text_img(msg, T.COMMENT)
        if img.get_width() <= WW - 48:
            ui.blit(img, ((WW - img.get_width()) // 2, 146))
        else:
            feview.ticker(ui, img, 24, 146, WW - 48, now)
    centered_lines(ui, "DO NOT TURN OFF THE CABINET", T.ORANGE, 176)


def draw_updated(mm, ui, now):
    """O update entrou: em dia, e o Matchmaker reabre (ou o computador reinicia)."""
    draw_title(mm, ui)
    upd = getattr(mm, "upd", None) or {}
    feview.card(ui, (14, 30, WW - 28, 170))
    feview.globe_icon(ui, WW // 2, 70, 14, True)
    shadowed(ui, "UP TO DATE", T.GREEN, WW // 2, 98)
    if upd.get("level") is not None:
        centered(ui, "FliperOS UPDATE %s" % upd["level"], T.FG, 120)
    dots = int(now * 3) % 4
    text = "RESTARTING" if upd.get("reboot") else "OPENING THE MATCHMAKER AGAIN"
    centered_lines(ui, text + "." * dots + " " * (3 - dots), T.CYAN, 150)


def status_line(mm, ui):
    """Caiu a conexao com o servidor no meio: o aviso embaixo do painel (o
    feonline tenta de novo sozinho)."""
    if mm.status() != "online":
        _, (px, _, pw, _) = feview.list_geom()
        with feview.part(mm, ui, "text", 2) as s:
            W.text(s, feview.fit("RECONNECTING", pw), T.ORANGE, px, HH - 19)


def draw_lobby(mm, ui, now):
    """O lobby de um jogo: o titulo dele com quantos estao la, e os grupos
    LOOKING, PLAYING, IN PARTY e IDLE."""
    draw_title(mm, ui, mm.category())
    lx, lw, y0, _, _ = geom()
    players = mm.room()
    with feview.part(mm, ui, "row", 0) as s:
        x = lx - 2 + blit_w(s, icon("online_10" if players else "online_dim_10"), lx - 2, y0 + 1) + 4
        count = str(len(players))
        W.text(s, feview.fit(title_of(mm.lobby_game), lx + lw - 6 - x - 8 * len(count) - 6), T.YELLOW, x, y0 + 2)
        W.text(s, count, T.CYAN, lx + lw - 6, y0 + 2, right=True)
    rows = mm.mm_rows
    me = mm.me_id()

    def kinds(s, y, row, on):
        if row["kind"] == "group":
            group_row(s, y, row, on, now)
        elif row["kind"] == "sub":
            sub_row(s, y, row, on, now)
        else:
            player_row(s, y, row, on, now, me)
    draw_rows(mm, ui, rows, mm.mm_cursor, now, kinds, top=1)
    row = rows[mm.mm_cursor] if 0 <= mm.mm_cursor < len(rows) else None
    if row is not None and row["kind"] == "player" and not row["player"].get("outside"):
        panel_player(mm, ui, row["player"], mm.lobby_game, players)
    else:
        art_box(mm, ui, mm.lobby_game)
    status_line(mm, ui)


# ── A party online (fase 2) ───────────────────────────────────────

def direct_icon(ui, x, y, color=None):
    """O caminho direto: a seta de duas pontas (12x7)."""
    c = color or T.GREEN
    pygame.draw.line(ui, c, (x + 1, y + 3), (x + 10, y + 3))
    pygame.draw.polygon(ui, c, [(x, y + 3), (x + 3, y), (x + 3, y + 6)])
    pygame.draw.polygon(ui, c, [(x + 11, y + 3), (x + 8, y), (x + 8, y + 6)])
    return 12


def relay_icon(ui, x, y, color=None):
    """Pelo relay: a caixa no meio do fio (15x8)."""
    c = color or T.ORANGE
    pygame.draw.line(ui, c, (x, y + 5), (x + 4, y + 5))
    pygame.draw.line(ui, c, (x + 10, y + 5), (x + 14, y + 5))
    pygame.draw.rect(ui, c, (x + 5, y + 1, 5, 7), 1)
    pygame.draw.line(ui, c, (x + 6, y + 3), (x + 8, y + 3))
    return 15


def path_icon(ui, x, y, path):
    if path == "direct":
        return direct_icon(ui, x, y)
    if path == "relay":
        return relay_icon(ui, x, y - 1)
    return 0


def card_tile_icon(ui, kind, cx, cy, on, now):
    """O icone de um azulejo do cartao do jogo: QUICK JOIN (o globo aceso),
    ONLINE PARTY (o globo apagado com o + verde), DUEL (o selo FT: a party
    num jogo com placar) e LOBBY (o ringue)."""
    name = {"join": "online_32", "party": "online_dim_32", "ft": "ft_tile", "lobby": "lobby_32"}.get(kind)
    img = icon(name) if name else None
    if img is not None:
        ui.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2))
    if kind == "party":
        feview.plus_mark(ui, cx + 8, cy + 6, now if on else 0.0, False, 9)


FT_TOP = 15        # o FT mais alto do azulejo (o FT_MAX do Matchmaker)


def ft_arrows(ui, cx, ty, size, n, now):
    """As setas do FT, as do PLAY ONLINE do frontend (feview.draw_onlinepick):
    grandes, em cima e embaixo do azulejo, fora da moldura, em pixels inteiros
    (nitidas no tubo); rosa a que ainda anda, apagada a do limite (0 embaixo,
    FT_TOP em cima)."""
    up, down = n < FT_TOP, n > 0
    for i in range(6):
        pygame.draw.line(ui, T.PINK if up else T.LINE, (cx - i, ty - 9 + i), (cx + i, ty - 9 + i))
        pygame.draw.line(ui, T.PINK if down else T.LINE, (cx - i, ty + size + 8 - i), (cx + i, ty + size + 8 - i))


def draw_card(mm, ui, now):
    """O cartao do jogo (o do frontend: os azulejos e o nome do escolhido
    embaixo), por cima da tela escurecida. JOIN e ONLINE PARTY mostram as
    vagas: acesas as ocupadas e o aro rosa no lugar deste gabinete."""
    c = mm.card
    tiles = c["tiles"]
    n = len(tiles)
    size, gap = 44, 8
    pw = max(216, n * size + (n - 1) * gap + 28)
    sel = c["sel"] % n
    tile = tiles[sel]
    slots = tile.get("slots")
    ph = 32 + size + 26 + 20 + feview.CARD_HINT     # (+8: as setas do FT, fora do azulejo) a mesma altura em todos os azulejos (o cartao nao pula)
    px, py = (WW - pw) // 2, (HH - ph) // 2 - 4
    feview.dim(ui, 150)
    feview.card(ui, (px, py, pw, ph))
    feview.ticker(ui, feview.text_img(title_of(c["game"]).upper(), T.YELLOW), px + 8, py + 8, pw - 16, now)  # (corre)
    tx0 = px + (pw - (n * size + (n - 1) * gap)) // 2
    ty = py + 28
    for i, t in enumerate(tiles):
        x = tx0 + i * (size + gap)
        on = i == sel
        feview.tile_frame(ui, (x, ty, size, size), on, now)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (x, ty, size, size), 2 if on else 1)
        # O azulejo do numero (jogo com placar): no 0 a party (o icone dela), acima o DUEL (o selo FT).
        kind = "party" if t["kind"] == "ft" and t.get("n") == 0 else t["kind"]
        card_tile_icon(ui, kind, x + size // 2, ty + size // 2, on, now)
        if t["kind"] == "ft" and on:
            ft_arrows(ui, x + size // 2, ty, size, t.get("n", 0), now)
    label = tile["label"]
    W.text(ui, label, T.YELLOW, px + (pw - W.width(label)) // 2, ty + size + 12)
    # O que ele faz: cinza, na fonte pequena, embaixo do nome; as vagas descem.
    feview.draw_hint(ui, tile.get("hint", ""), px + 8, ty + size + 23, pw - 16, now, rows=1, color=T.COMMENT,
                     center=True)
    y = ty + size + 26 + feview.CARD_HINT
    if slots:
        used, total, ring = slots
        width = total * 14 - 4
        sx = px + (pw - width) // 2
        feview.slots_row(ui, sx, y, used, total, ring)
        for k in range(ring[1]):              # o lugar deste gabinete: o boneco rosa, como no plano
            feview.person_icon(ui, sx + (ring[0] - 1 + k) * 14, y, True, T.PINK)
    elif tile["kind"] == "lobby":
        online = c.get("online", 0)
        text = "%d ONLINE" % online if online else "NOBODY ONLINE"
        globe = icon("online_14" if online else "online_dim_14")
        w = (globe.get_width() + 4 if globe else 0) + W.width(text)
        x = px + (pw - w) // 2
        if globe is not None:
            ui.blit(globe, (x, y - 3))
            x += globe.get_width() + 4
        W.text(ui, text, T.CYAN if online else T.COMMENT, x, y)


def slot_row(ui, y, row, on, now):
    """Um lugar da party: o numero, Wi-Fi ou cabo, NICK#tag (o deste
    gabinete, YOU em rosa) e o ping; um lugar livre, apagado."""
    lx, lw = geom()[:2]
    rails(ui, y, 1, row.get("last", False))
    x = lx + IND
    if on:
        select(ui, x, y, now)
    right = lx + lw - 6
    if row.get("free"):
        W.text(ui, str(row["number"]), T.LINE, x, y + 2)
        person(ui, x + 12, y + 2, T.LINE)
        W.text(ui, "FREE", T.LINE, x + 24, y + 2)
        return
    p = row["player"]
    W.text(ui, str(row["number"]), T.GREEN if row.get("ready") else T.COMMENT, x, y + 2)
    x += 12
    x += mid(ui, icon("wifi_10" if p.get("conn") == "wifi" else "cable_10"), x, y + 2) + 2
    if row.get("you"):
        W.text(ui, "YOU", T.PINK, x, y + 2)
    else:
        color = T.FG if on else T.CYAN if row.get("ready") else T.COMMENT
        nick = p.get("nick", "?")
        W.text(ui, nick, color, x, y + 2)
        bg = (0x2C, 0x2C, 0x3C) if on else T.SPACE
        W.text(ui, "#" + p.get("tag", ""), fade(color, bg, 0.5), x + W.width(nick), y + 2)
    if row.get("pct") is not None:
        W.text(ui, "%d%%" % row["pct"], T.ORANGE, right, y + 2, right=True)
        return
    img = ping_icon(p.get("rtt"))
    if img is not None:
        mid(ui, img, right - img.get_width(), y + 2)
    elif not row.get("you"):
        W.text(ui, "...", T.COMMENT, right, y + 2, right=True)


ROOM_STATUS = {"connecting": ("CONNECTING...", T.CYAN), "fetch": ("GETTING THE ROM", T.ORANGE),
               "waiting": ("WAITING HOST", T.COMMENT), "more": ("WAITING PLAYERS", T.COMMENT),
               "start": ("", T.GREEN), "failed": ("", T.ORANGE), "closed": ("PARTY OVER", T.ORANGE),
               "knocking": ("WAITING FOR THE HOST", T.COMMENT)}
# Os avisos da espera pulsam com o sonar (mm.pulse): do apagado ao aceso.
PULSING = {"connecting": (T.COMMENT, T.CYAN), "waiting": (T.COMMENT, T.CYAN), "more": (T.COMMENT, T.CYAN),
           "knocking": (T.COMMENT, T.CYAN)}


def wrap(text, w):
    """As palavras em linhas de w pixels."""
    out, line = [], ""
    for word in text.split():
        cand = (line + " " + word).strip()
        if W.width(cand) <= w or not line:
            line = cand
        else:
            out.append(line)
            line = word
    if line:
        out.append(line)
    return out


def draw_room(mm, ui, now):
    """A sala da party online (a tela 11 do plano), no modo lista: o jogo com
    as vagas, os lugares (o numero, a conexao, o apelido e o ping) e, no
    painel, a imagem, as vagas com o caminho (direto ou relay), quem abriu e
    o que se espera."""
    if getattr(mm, "straight", None) is not None:
        return draw_go(mm, ui, mm.room_view())
    draw_title(mm, ui, mm.category())
    lx, lw, y0, _, _ = geom()
    room = mm.room_view()
    g = room["game"]
    places = "%d/%d" % (room["count"], room["capacity"])
    with feview.part(mm, ui, "row", 0) as s:
        W.text(s, feview.fit(title_of(g), lw - 8 * len(places) - 12), T.YELLOW, lx, y0 + 2)
        W.text(s, places, T.GREEN, lx + lw - 6, y0 + 2, right=True)

    def kinds(s, y, row, on):
        if row["kind"] == "group":
            group_row(s, y, row, on, now)
        else:
            slot_row(s, y, row, on, now)
    draw_rows(mm, ui, room["rows"], mm.mm_cursor, now, kinds, top=1)
    px, y, pw = art_box(mm, ui, g)
    if T.VERTICAL:
        return
    with feview.part(mm, ui, "text") as s:
        facts = feview.facts_line(g) if g else ""
        if facts:
            W.text(s, feview.fit(facts, pw), T.YELLOW, px, y)
            y += 14
        feview.person_icon(s, px, y, True)
        W.text(s, places, T.GREEN, px + 14, y + 2)
        path_icon(s, px + 14 + W.width(places) + 8, y + 2, room.get("path"))
        y += 20
        if room.get("ft") is not None:
            W.text(s, "DUEL " + ft_label(room["ft"]), T.CYAN, px, y)    # um duelo (o placar conta no marquee)
            y += 16
        if room.get("host"):
            W.text(s, "HOST", T.COMMENT, px, y)
            host = room["host"]
            W.text(s, "YOU" if host.get("you") else tag_text(host, pw + 8), T.PINK if host.get("you") else T.FG,
                   px, y + 11)
        y += 28
        # (comecando: nada aqui; a contagem grande, com as luvas, ja esta por cima)
        text, color = ROOM_STATUS.get(room["status"], ("", T.COMMENT))
        if room["status"] in ("failed", "closed") and room.get("message"):
            text = room["message"]
        if room["status"] in PULSING:
            dim, lit = PULSING[room["status"]]
            color = fade(lit, dim, mm.pulse(mm.abs_now))
        if room["status"] == "start":
            # O botao que a pessoa pos para aceitar (o desenho do guia), e o PLAY.
            feview.button_hint(s, px, y - 4, [("b1", "PLAY")])
        tx = px
        if room["status"] == "more":
            wait_clock(s, px + 9, y + 9, color, mm.abs_now)     # (o relogio andando ao lado da espera)
            tx += 23
        for i, part in enumerate(wrap(text, pw + 8 - (tx - px))[:3]):
            W.text(s, part, color, tx, y + i * 11)


def wait_clock(ui, cx, cy, color, t):
    """O relogio da espera (da altura das duas linhas do texto): o aro, as
    marcas das 12/3/6/9, o ponteiro curto parado e o longo dando a volta em
    2 s, aos saltos de 1/8 (pixel art nao gira liso)."""
    pygame.draw.circle(ui, color, (cx, cy), 9, 2)
    for dx, dy in ((0, -6), (6, 0), (0, 6), (-6, 0)):
        ui.fill(color, (cx + dx, cy + dy, 1, 1))
    pygame.draw.line(ui, color, (cx, cy), (cx + 3, cy))
    a = int(t * 4) % 8 * math.pi / 4
    pygame.draw.line(ui, color, (cx, cy), (cx + round(5 * math.sin(a)), cy - round(5 * math.cos(a))), 2)


def mb(n):
    return "%.1f" % (n / 1e6) if n < 10e6 else "%d" % round(n / 1e6)


def draw_transfer(mm, ui, now):
    """A copia do jogo de quem abriu a party (a tela 12 do plano): os dois
    gabinetes, as setas andando, a barra, quanto ja veio, o caminho direto e
    os arquivos. B cancela (sai da party)."""
    tr = mm.transfer_view()
    g = tr["game"]
    art_base(mm, ui, g, title_of(g), now)
    feview.card(ui, (14, 30, WW - 28, 170))
    shadowed(ui, "COPYING THE GAME", T.CYAN, WW // 2, 38)
    c = WW // 2                      # (os dois gabinetes e as setas em volta do meio)
    feview.cabinet_icon(ui, c - 98, 52, 26, 36, True)
    feview.cabinet_icon(ui, c + 72, 52, 26, 36, False)
    pygame.draw.rect(ui, T.PINK, (c + 69, 49, 33, 43), 1)
    host = tr.get("host") or {}
    if WW >= 300:
        name = tag_text(host, 120)
        nx = c - 85 - W.width(name) // 2
    else:                            # (estreita, o monitor em pe: da borda do cartao ate o meio)
        name = tag_text(host, c - 32)
        nx = 22
    W.text(ui, name, T.FG, nx, 96)
    W.text(ui, "YOU", T.PINK, c + 85 - W.width("YOU") // 2, 96)
    mid(ui, icon("wifi_10" if host.get("conn") == "wifi" else "cable_10"), c - 90, 108)
    mid(ui, icon("wifi_10" if tr.get("my_conn") == "wifi" else "cable_10"), c + 80, 108)
    lit = int(now * 6) % 7
    for i in range(6):
        feview.play_icon(ui, c - 42 + i * 16, 70, T.GREEN if i < lit else feview.GREEN_DIM, 0.6)
    done, total = tr.get("progress") or (0, 0)
    pct = int(100 * done / total) if total else 0
    W.block(ui, (34, 124, WW - 68, 16), T.SPACE, None)
    pygame.draw.rect(ui, T.LINE, (34, 124, WW - 68, 16), 1)
    if pct:
        ui.fill(T.GREEN, (36, 126, round((WW - 72) * pct / 100), 12))
    centered(ui, "%d%%  %s/%s MB" % (pct, mb(done), mb(total)) if total else "...", T.FG, 146)
    speed = tr.get("speed")
    text = "DIRECT %s MB/S" % mb(speed) if speed else "DIRECT"
    w = 16 + W.width(text)
    x = (WW - w) // 2
    direct_icon(ui, x, 160)
    W.text(ui, text, T.GREEN, x + 16, 160)
    import tiny
    files = "  ".join(os.path.basename(f) for f in (tr.get("files") or [])[-2:]).upper()
    if files:
        tiny.text(ui, files, T.COMMENT, (WW - tiny.width(files)) // 2, 180)
    # Embaixo, a faixa como a de cima, com o 2 CANCEL.
    ui.fill(T.PURPLE, (0, HH - 22, WW, 1))
    ui.fill(T.PINK, (0, HH - 21, WW, 1))
    ui.fill(T.BG_DEEP, (0, HH - 20, WW, 20))
    flat_icon(ui, "back", 20, HH - 10, T.PINK, 1)
    W.text(ui, "2 CANCEL", T.FG, 30, HH - 14)


TAB_LABELS = {"player": "PLAYER", "pin": "BACKUP PIN", "connection": "CONNECTION", "show": "SHOW MY GAME", "auto": "AUTO-ACCEPT",
              "relay": "RELAY ONLY", "sonar": "ROOM SONAR"}


def tab_row(mm, ui, key, rect, on, right, now):
    """Uma linha do Tab > MATCHMAKER OPTIONS (feview.draw_options), no visual
    das do frontend: o rotulo e, na direita, o valor: NICK#tag, a conexao (o
    icone do cabo ou do Wi-Fi e o ping ao servidor), ou ON/OFF."""
    import tiny
    x, y, _, _ = rect
    feview.option_row(ui, rect, "", on, now)
    W.text(ui, TAB_LABELS.get(key, key.upper()), T.FG if on else T.COMMENT, x + 8, y + 4)
    if key == "player":
        me = mm.snap.get("me") or {}
        nick = mm.my_nick().upper()
        tag = "#" + me["tag"] if me.get("tag") and me.get("nick") == nick else ""      # (o novo ainda chegando: sem tag)
        tw = W.width(tag)
        W.text(ui, tag, fade(T.CYAN, (0x2C, 0x2C, 0x3C) if on else T.BG_DEEP, 0.55), right, y + 4, right=True)
        W.text(ui, nick, T.CYAN, right - tw, y + 4, right=True)
    elif key == "pin":
        if not mm.ident.available():
            text, color = "NEEDS AN UPDATE", T.COMMENT
        elif mm.ident.has_pin():
            text, color = "SET", T.GREEN
        else:
            text, color = "NOT SET", T.ORANGE
        W.text(ui, text, color, right, y + 4, right=True)
    elif key == "connection":
        online = mm.status() == "online"
        rtt = mm.snap.get("rtt")
        if online and rtt is not None:
            text, color = "%d MS" % rtt, ping_color(rtt)
        else:
            text, color = ("ONLINE" if online else "OFFLINE"), (T.GREEN if online else T.ORANGE)
        tiny.text(ui, text, color, right, y + 6, right=True)
        img = icon("wifi_10" if mm.fo.conn_type() == "wifi" else "cable_10")
        if img is not None:
            ui.blit(img, (right - tiny.width(text) - 4 - img.get_width(), y + (16 - img.get_height()) // 2))
    else:
        lit = mm.option_on(key)
        feview.chip(ui, right, y, "ON" if lit else "OFF", lit, on)


COUNT_SCALE = 7        # o numero da contagem: a fonte de 8 px, 7 vezes (sem suavizar)
COUNT_FLASH = 0.12      # o numero novo aparece branco por isso (troca de paleta) e depois no degrade


# As luvas da contagem (o toque de punhos do duelo, no lugar do GET READY):
# entram das bordas em degraus inteiros, se tocam no meio com o clarao (a
# troca de paleta e o estouro branco, depois amarelo) e, a cada segundo novo,
# recuam e batem de novo junto com o numero. icons/matchmaker/bump_left e
# bump_right: as luvas de fists.py, 2 vezes.
BUMP_IN = (160, 110, 64, 30, 10, 0)     # quanto cada luva ainda esta longe do toque, um degrau por BUMP_STEP
BUMP_STEP = 0.06
BUMP_Y = 40                             # o alto das luvas
COUNT_Y = 118                           # o alto do numero, embaixo delas (e do estouro)
BUMP_GAP = 2                            # a folga entre as duas no toque
BUMP_FLASH = 0.07                       # o clarao do toque: o fundo na cor de BUMP_TINT e o estouro branco
BUMP_BURST = 0.08                       # cada degrau do estouro amarelo depois do clarao
BUMP_TINT = (0x3A, 0x1A, 0x40)
BUMP_RAYS = ((18, 34), (22, 40), (26, 46))  # o estouro atras das luvas: do clarao (branco) e os dois amarelos crescendo
BUMP_RECOIL = 4                         # o recuo de cada luva a cada segundo novo
BUMP_BEAT = 0.06                        # quanto dura o recuo, e depois o estouro pequeno da batida
BUMP_SMALL = (18, 30)
TEXT_SHADOW = (0x6A, 0x4C, 0x9C)       # a sombra de 1 pixel dos textos sobre a contagem (a do DUEL! dos desenhos)


def draw_bump(surf, since, beat, y0=None):
    """As duas luvas da contagem em surf, since segundos depois da sala encher
    (beat: quanto ja passou do segundo de agora). True no clarao do toque."""
    left_img, right_img = icon("bump_left"), icon("bump_right")
    if left_img is None or right_img is None or since < 0:
        return False
    away = BUMP_IN[min(len(BUMP_IN) - 1, int(since / BUMP_STEP))]
    touch = len(BUMP_IN) * BUMP_STEP
    rays, color, flash = None, T.YELLOW, False
    if since >= touch:
        t = since - touch
        if t < BUMP_FLASH:
            rays, color, flash = BUMP_RAYS[0], T.FG, True
        elif t < BUMP_FLASH + 2 * BUMP_BURST:
            rays = BUMP_RAYS[1 + int((t - BUMP_FLASH) / BUMP_BURST)]
        elif since > 1.0 and beat < BUMP_BEAT:
            away = BUMP_RECOIL
        elif since > 1.0 and beat < 2 * BUMP_BEAT:
            rays = BUMP_SMALL
    y0 = BUMP_Y if y0 is None else y0
    cx, cy = WW // 2, y0 + left_img.get_height() // 2
    if rays:
        # Atras das luvas (como a faisca do par): so o que passa delas aparece.
        r0, r1 = rays
        for dx, dy in ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)):
            pygame.draw.line(surf, color, (cx + dx * r0, cy + dy * r0), (cx + dx * r1, cy + dy * r1), 2)
    surf.blit(left_img, (cx - BUMP_GAP // 2 - left_img.get_width() - away, y0))
    surf.blit(right_img, (cx + BUMP_GAP // 2 + away, y0))
    return flash


def draw_countdown(mm, back, room):
    """A sala cheia (o plano feito): em cima, as luvas se tocando (draw_bump);
    no meio, os segundos que faltam para o jogo abrir, grandes; embaixo, que
    jogador este gabinete e. No ultimo instante, a TV desligando
    (feview.tv_off), que chega ao preto quando o emulador abre."""
    import math
    import felink
    left = max(0.0, float(room.get("left") or 0.0))
    if getattr(mm, "straight", None) is None:
        # O fundo da tela grande (versus): as linhas de impacto girando atras das luvas.
        impact_lines(back, felink.COUNTDOWN - left, WW // 2, BUMP_Y)
    else:
        feview.dim(back, 195)
    top = pygame.Surface((WW, HH), pygame.SRCALPHA)
    beat = math.ceil(left) - left if left > 0 else 1.0
    # (quem tem atraso a mais no plano comeca com mais que COUNTDOWN: as luvas esperam)
    # (na tela grande de quem entrou direto, mm.straight, as luvas ja estao la embaixo)
    if getattr(mm, "straight", None) is None and draw_bump(top, felink.COUNTDOWN - left, beat):
        back.fill(BUMP_TINT)
    n = max(1, math.ceil(left))
    fresh = beat < COUNT_FLASH and left > 0
    digit = str(n)
    img = W.big(digit, COUNT_SCALE, [T.FG] if fresh else W.MARQUEE)
    shadow = W.big(digit, COUNT_SCALE, [T.PURPLE])
    x, y = (WW - img.get_width()) // 2, COUNT_Y
    top.blit(shadow, (x + COUNT_SCALE // 2 + 1, y + COUNT_SCALE // 2 + 1))
    top.blit(img, (x, y))
    first, take = room.get("first"), room.get("take") or 1
    if first:
        you = "YOU ARE P%d" % first if take <= 1 else "YOU ARE P%d-P%d" % (first, first + take - 1)
        tx, ty = (WW - W.width(you)) // 2, y + img.get_height() + 12
        W.text(top, you, TEXT_SHADOW, tx + 1, ty + 1)
        W.text(top, you, T.PINK, tx, ty)
    back.blit(top, (0, 0))
    feview.tv_off(back, feview.POP_ACT["play"] - left)


def draw_leave(mm, ui, now):
    """Sair da sala (ou da copia do jogo): a pergunta SIM/NAO, como a de sair
    do frontend. Quem abriu a party fecha ela para todos."""
    pw, ph = 220, 74
    px, py = (WW - pw) // 2, (HH - ph) // 2
    feview.card(ui, (px, py, pw, ph))
    W.centered(ui, "CLOSE THE PARTY?" if mm.hosting() else "LEAVE THE PARTY?", T.FG, py + 12)
    yes_no(ui, ("YES", "NO"), py + 40, mm.ov.get("sel"))


def yes_no(ui, labels, y, sel):
    """O par sim/nao das perguntas do Matchmaker, com os icones que o Setup ja
    usa para isso: o visto verde (ok) e o X vermelho (cancel)."""
    for i, (label, icon_name) in enumerate(zip(labels, ("ok", "cancel"))):
        W.button(ui, label, WW // 2 + (100 * i - 50), y, sel == i, w=88, icon=icon_name)


def draw_knock(mm, ui, now):
    """Alguem pede para entrar na sua party (AUTO-ACCEPT desligado): em cima,
    o card dele (NICK#tag, cabo ou Wi-Fi e o ping, o ultimo jogo que jogou, as
    partidas no jogo da party e desde quando esta online); embaixo, ACCEPT ou
    DECLINE."""
    import time as _time
    import tiny
    who = mm.ov.get("who") or {}
    cw, ch = min(260, WW - 16), 102
    cx, cy = (WW - cw) // 2, 18
    feview.card(ui, (cx, cy, cw, ch))
    nick = (who.get("nick") or "?").upper()
    x = cx + 10
    W.text(ui, nick, T.YELLOW, x, cy + 10)
    W.text(ui, "#" + who.get("tag", ""), fade(T.YELLOW, T.BG_DEEP, 0.55), x + W.width(nick), cy + 10)
    right = cx + cw - 10
    rtt = who.get("rtt")
    ping = "%d MS" % rtt if isinstance(rtt, int) else ""
    if ping:
        tiny.text(ui, ping, ping_color(rtt), right, cy + 12, right=True)
    img = icon("wifi_10" if who.get("conn") == "wifi" else "cable_10")
    if img is not None:
        ui.blit(img, (right - (tiny.width(ping) + 4 if ping else 0) - img.get_width(), cy + 10))
    tiny.text(ui, "LAST PLAYED", T.COMMENT, x, cy + 28)
    last = mm.game_title(who.get("last_game")) or "NOTHING YET"
    feview.ticker(ui, feview.text_img(last.upper(), T.CYAN), x, cy + 37, cw - 20, now)    # (o que nao cabe corre)
    # O recorde e o do jogo da party (o que vale aqui), nunca o total.
    tiny.text(ui, "RECORD IN THIS GAME", T.COMMENT, x, cy + 56)
    draw_record(ui, x, cy + 65, who.get("matches") or 0, who.get("wins") or 0, who.get("losses") or 0,
                T.FG if who.get("matches") else T.COMMENT)
    since = who.get("since")
    when = _time.strftime("%Y-%m-%d", _time.localtime(since)) if isinstance(since, int) else "?"
    tiny.text(ui, "ONLINE SINCE " + when, T.COMMENT, x, cy + 84)
    # A pergunta, como a de sair.
    pw, ph = 220, 70
    px, py = (WW - pw) // 2, cy + ch + 10
    feview.card(ui, (px, py, pw, ph))
    question = "LET %s IN?" % nick
    W.centered(ui, feview.fit(question, pw - 16), T.FG, py + 12)
    yes_no(ui, ("ACCEPT", "DECLINE"), py + 38, mm.ov.get("sel"))


def draw_record(ui, x, y, matches, wins, losses, color):
    """Partidas, vitorias e derrotas, sempre do mesmo jeito: as espadas
    cruzadas e o numero de partidas, a carinha verde sorrindo e as vitorias, a
    vermelha triste e as derrotas (icons/matchmaker/matches_12, win_12,
    loss_12; sem o icone, a palavra). y e o da linha de texto; devolve a largura."""
    x0 = x
    for name, letter, n in (("matches_12", "MATCHES", matches), ("win_12", "W", wins), ("loss_12", "L", losses)):
        img = icon(name)
        if img is not None:
            ui.blit(img, (x, y + 4 - img.get_height() // 2))
            x += img.get_width() + 2
        else:
            x += W.text(ui, letter, color, x, y) + 8
        x += W.text(ui, str(n), color, x, y) + 16
    return x - 16 - x0


FT_W, FT_H = 220, 104          # (a largura das perguntas da sala: os botoes cabem com folga)


def draw_ft(mm, ui, now):
    """O FT do DUEL, antes de abrir a party (OPEN) ou ao favoritar um jogo com
    placar (DUEL CARD, SAVE): o N grande entre as setas (esquerda diminui,
    direita aumenta; a seta do limite apagada), de ov["lo"] a ov["hi"]; o 0 e
    o jogo livre, sem fim. 1 confirma, 2 volta."""
    import tiny
    ov = mm.ov
    n, lo, hi = ov.get("n", 5), ov.get("lo", 0), ov.get("hi", 15)
    fav = ov.get("fav") is not None
    px, py = (WW - FT_W) // 2, (HH - FT_H) // 2
    feview.card(ui, (px, py, FT_W, FT_H))
    W.centered(ui, "DUEL CARD: FIRST TO" if fav else "DUEL: FIRST TO", T.YELLOW, py + 10)
    img = W.big(str(n), 4, W.MARQUEE)
    x, y = (WW - img.get_width()) // 2, py + 26
    ui.blit(W.big(str(n), 4, [T.PURPLE]), (x + 2, y + 2))
    ui.blit(img, (x, y))
    cy, reach = y + img.get_height() // 2, 30
    for side, live in ((-1, n > lo), (1, n < hi)):
        tip = WW // 2 + side * (reach + 22)
        base = tip - side * 9
        pygame.draw.polygon(ui, T.PINK if live else T.LINE, [(tip, cy), (base, cy - 9), (base, cy + 9)])
    hint = "FREE PLAY, NO END" if n == 0 else "0 IS FREE PLAY"
    tiny.text(ui, hint, T.CYAN if n == 0 else T.COMMENT, (WW - tiny.width(hint)) // 2, y + img.get_height() + 5)
    yes_no(ui, ("SAVE" if fav else "OPEN", "BACK"), py + FT_H - 30, 0)


NOTICE_W, NOTICE_H, NOTICE_Y = 264, 76, 26


def draw_notice(mm, ui, now):
    """O aviso de party num jogo favorito (um de cada vez, NOTICE_TIME s):
    quem abriu, o jogo e os lugares; 1 JOIN e 2 CANCEL; embaixo, a barra do
    tempo que falta. Em cima, embaixo do titulo: a barra da musica e o
    contador ficam a vista. now: o relogio de sempre (o do tick)."""
    import tiny
    n = getattr(mm, "fav_notice", None)
    if not n:
        return
    m = n["msg"]
    fist = m.get("kind") == "fist"           # um punho recebido: quem quer duelo, em que jogo, FT5
    x, y = (WW - NOTICE_W) // 2, NOTICE_Y
    feview.card(ui, (x, y, NOTICE_W, NOTICE_H))
    mark = icon("gloves_14" if fist else "fav_12")   # (a estrela de pixel: o poligono entorta nesse tamanho)
    if mark is not None:
        ui.blit(mark, (x + 7, y + 4 + (12 - mark.get_height()) // 2))
    tiny.text(ui, "WANTS A DUEL" if fist else "DUEL IN A FAVOURITE" if m.get("ft") is not None
              else "PARTY IN A FAVOURITE", T.COMMENT,
              x + 10 + (mark.get_width() if mark is not None else 12), y + 8)
    places = m.get("places") or ""
    right = x + NOTICE_W - 10
    if fist:
        W.text(ui, ft_label(m.get("ft")), T.CYAN, right, y + 6, right=True)
    elif places:
        W.text(ui, places, T.GREEN, right, y + 6, right=True)
        feview.person_icon(ui, right - W.width(places) - 13, y + 4, True)
        if m.get("ft") is not None:              # um duelo: o FT antes das vagas
            W.text(ui, ft_label(m["ft"]), T.CYAN, right - W.width(places) - 18, y + 6, right=True)
    host = m.get("host") or {}
    nick = (host.get("nick") or "?").upper()
    W.text(ui, nick, T.YELLOW, x + 10, y + 20)
    W.text(ui, "#" + host.get("tag", ""), fade(T.YELLOW, T.BG_DEEP, 0.55), x + 10 + W.width(nick), y + 20)
    title = (mm.game_title(m.get("game")) or "").upper()
    feview.ticker(ui, feview.text_img(title, T.CYAN), x + 10, y + 32, NOTICE_W - 20, now - mm.start)
    yes_no(ui, ("DUEL", "LATER") if fist else ("JOIN", "CANCEL"), y + 46, 0)
    # O tempo que falta: a barra esvazia da direita para a esquerda, em pixels inteiros.
    span = max(0.001, n["until"] - n["since"])
    bw = NOTICE_W - 20
    pygame.draw.rect(ui, T.LINE, (x + 10, y + NOTICE_H - 6, bw, 2))
    pygame.draw.rect(ui, T.PINK, (x + 10, y + NOTICE_H - 6, round(bw * max(0.0, n["until"] - now) / span), 2))


def draw_message(mm, ui, now):
    """Um aviso curto (a party fechou, faltou a ROM...) na tela grande de
    antes da sala, que nao tem o draw_top: a barra da vaga das notificacoes
    (onlinebar.warn_of). Nas outras telas ele vem pela fila da vaga
    (feview.draw_slot); visto aqui, ele nao volta nela."""
    import onlinebar
    msg = getattr(mm, "message", None)
    if not msg or mm.abs_now > msg[1]:
        return
    seen = getattr(mm, "slot_seen", None)
    if seen is None:
        seen = mm.slot_seen = {}
    seen["message"] = msg
    feview.draw_radar_notice(mm, ui, onlinebar.warn_of(msg[0]), now)


# ── O duelo: a fileira DUEL embaixo da tira e as cartas (o swipe) ──
SWIPE_WAIT, SWIPE_RISE, SWIPE_OUT = 2.0, 0.35, 0.32     # (os do fliperos-matchmaker)
CARD_W, CARD_H = 168, 190
CARD_Y = 24


def draw_strip_row(mm, ui, now):
    """A fileira DUEL embaixo da tira dos sistemas (a PHYSICAL MEDIA do
    frontend): as luvas e quantos procuram duelo nos jogos da pagina sob a
    tira. Com o foco nela, a tira apaga, a seta para cima pisca e a barra
    enche em SWIPE_WAIT s: cheia, as cartas sobem."""
    import tiny
    g = feview.ribbon_geom(mm)
    band_y, band_h = g.band_y, g.band_h
    title_dy, tile_dy, text_dy, bar_dy = g.row[0], g.row[4], g.row[5], g.row[6]
    focus = getattr(mm, "strip", None) is not None
    if focus:
        shadow = pygame.Surface((WW, band_h - 2), pygame.SRCALPHA)
        shadow.fill(T.SPACE + (130,))
        ui.blit(shadow, (0, band_y + 1))
    blink = int(now * 2.5) % 2 == 0
    if not focus and blink:
        feview.ribbon_arrow(ui, mm, g)
    y0 = g.strip_y
    tiny.centered(ui, "ONLINE DUEL", T.CYAN if focus else T.COMMENT, WW // 2, y0 + title_dy)
    if focus and blink:
        feview.arrow(ui, WW // 2, y0 - 1, (0, -1), T.PINK, 3)
    tw, th = 46, 32
    x, y = (WW - tw) // 2, y0 + tile_dy
    if focus:
        feview.tile_frame(ui, (x, y, tw, th), True, now)
        pygame.draw.rect(ui, T.PINK, (x, y, tw, th), 2)
    else:
        W.block(ui, (x, y, tw, th), T.BG, None)
        pygame.draw.rect(ui, T.LINE, (x, y, tw, th), 1)
    gloves = icon("gloves_tile")
    if gloves is not None:
        ui.blit(gloves, (x + (tw - gloves.get_width()) // 2, y + (th - gloves.get_height()) // 2))
    page = (mm.ribbon_page() or {}).get("page") or ""
    n = mm.looking_count(page)
    tiny.centered(ui, "%d LOOKING" % n if n else "NOBODY LOOKING", T.GREEN if n else T.COMMENT, WW // 2,
                  y + th + text_dy)
    if focus:
        # O tempo ate as cartas subirem: a barra enche (o loader de toda espera).
        k = min(1.0, max(0.0, (getattr(mm, "abs_now", 0.0) - mm.strip_at) / SWIPE_WAIT))
        pygame.draw.rect(ui, T.LINE, (x, y + th + bar_dy, tw, 2))
        pygame.draw.rect(ui, T.PINK, (x, y + th + bar_dy, round(tw * k), 2))


def swipe_card(mm, card, now):
    """Uma carta: a arte do jogo que a pessoa quer com o logo, o NICK#tag
    grande, a conexao e o ping, e o recorde no jogo e no total (as espadas e
    as carinhas, draw_record). Uma Surface com a sombra roxa."""
    s = pygame.Surface((CARD_W + 2, CARD_H + 2), pygame.SRCALPHA)
    W.block(s, (0, 0, CARD_W, CARD_H), T.BG_DEEP, T.PURPLE)
    g = mm.swipe_game(card)
    art_h = 104
    shot = None
    if g is not None and not g.get("_missing") and g.get("_system"):
        try:
            shot = feview.picture(mm, g, CARD_W - 4, art_h)
        except Exception:
            shot = None
    if shot is not None:
        feview.blit_center(s, shot, 2, 2, CARD_W - 4, art_h)
    else:
        s.fill(T.BG, (2, 2, CARD_W - 4, art_h))
    logo = None
    if g is not None and not g.get("_missing") and g.get("_system"):
        try:
            logo = feview.image(mm, feview.media(mm, g, "logo"), CARD_W - 40, 26)
        except Exception:
            logo = None
    wants = card.get("wants")               # ja deu o punho neste gabinete: a faixa WANTS A DUEL em cima
    if logo is not None:
        feview.blit_center(s, logo, 2, 18 if wants else 6, CARD_W - 4, 26)
    if wants:
        s.fill(T.PINK, (2, 2, CARD_W - 4, 13))
        gl = icon("gloves_10")
        label = "WANTS A DUEL"
        lx = (CARD_W - W.width(label) - (gl.get_width() + 4 if gl is not None else 0)) // 2
        if gl is not None:
            s.blit(gl, (lx, 2 + (13 - gl.get_height()) // 2))
            lx += gl.get_width() + 4
        W.text(s, label, T.BG_DEEP, lx, 5)
    # O apelido grande sobre o pe da arte, a tag pequena e apagada ao lado.
    nick = (card.get("nick") or "?").upper()
    scale = 2 if W.width(nick) * 2 + W.width("#" + card.get("tag", "")) <= CARD_W - 12 else 1
    big = W.big(nick, scale, [T.FG])
    ny = art_h - big.get_height() - 2
    s.blit(W.big(nick, scale, [T.PURPLE]), (8 + 1, ny + 1))
    s.blit(big, (8, ny))
    W.text(s, "#" + card.get("tag", ""), fade(T.CYAN, T.BG_DEEP, 0.4), 8 + big.get_width() + 2,
           ny + big.get_height() - 8)
    y = art_h + 10
    wifi = card.get("conn") == "wifi"
    img = icon("wifi_10" if wifi else "cable_10")
    if img is not None:
        s.blit(img, (8, y))
    W.text(s, "WI-FI" if wifi else "CABLE", T.GREEN, 22, y + 1)
    rtt = card.get("rtt")
    if isinstance(rtt, int):
        ms = "%dMS" % rtt
        W.text(s, ms, ping_color(rtt), CARD_W - 8, y + 1, right=True)
        bars = ping_icon(rtt)
        if bars is not None:
            s.blit(bars, (CARD_W - 10 - W.width(ms) - bars.get_width(), y))
    # O recorde: o nome da linha em cima e as espadas e as carinhas embaixo (cabe com 3 algarismos).
    for i, (label, rec) in enumerate((("IN THIS GAME", card.get("record") or {}), ("IN ALL", card.get("all") or {}))):
        ry = y + 18 + i * 28
        W.text(s, label, T.COMMENT, 8, ry)
        if i == 0 and card.get("ft") is not None:
            W.text(s, ft_label(card["ft"]), T.CYAN, CARD_W - 8, ry, right=True)    # o FT do duelo dessa carta
        draw_record(s, 8, ry + 12, rec.get("matches") or 0, rec.get("wins") or 0, rec.get("losses") or 0,
                    T.FG if rec.get("matches") else T.COMMENT)
    if card.get("new"):
        # O selo NEW: a carta nunca vista (sai quando ela passa ou leva o punho).
        nw = W.width("NEW") + 6
        ny0 = 17 if wants else 4
        s.fill(T.PURPLE, (CARD_W - nw - 3, ny0 + 1, nw, 11))
        s.fill(T.GREEN, (CARD_W - nw - 4, ny0, nw, 11))
        W.text(s, "NEW", T.BG_DEEP, CARD_W - nw - 1, ny0 + 2)
    # A moldura: a de quem quer duelo pisca em degraus (rosa e amarelo, troca de paleta).
    frame = T.YELLOW if wants and int(now * 2.5) % 2 else T.PINK
    pygame.draw.rect(s, frame, (0, 0, CARD_W, CARD_H), 3 if wants else 2)
    return s


def swipe_buttons_at():
    """Onde ficam o PASS e o DUEL: dos lados da carta; numa tela estreita (o
    monitor em pe, 240 de largura, onde eles cobririam a carta), embaixo
    dela, um de cada lado do meio."""
    if (WW - CARD_W) // 2 >= 60:
        return (34, CARD_Y + CARD_H // 2), (WW - 34, CARD_Y + CARD_H // 2)
    y = CARD_Y + CARD_H + 30
    return (WW // 2 - 48, y), (WW // 2 + 48, y)


def swipe_button(ui, cx, cy, kind, label, color, now):
    """O botao redondo do lado da carta: o X do PASS ou as luvas do DUEL, e o nome embaixo."""
    pygame.draw.circle(ui, T.PURPLE, (cx + 2, cy + 2), 21)
    pygame.draw.circle(ui, T.BG_DEEP, (cx, cy), 21)
    pygame.draw.circle(ui, color, (cx, cy), 21, 2)
    img = icon("pass_16" if kind == "pass" else "gloves_14")
    if img is not None:
        ui.blit(img, (cx - img.get_width() // 2, cy - img.get_height() // 2))
    # O nome com a seta do lado (a cor do sistema), a sombra de 1 pixel no nome.
    after = kind != "pass"
    word = label.strip("<>")
    w = W.width(word) + 3 + 4
    x = cx - w // 2
    if not after:
        x += tri(ui, x, cy + 26, "left", T.PINK) + 3
    W.text(ui, word, TEXT_SHADOW, x + 1, cy + 27)
    W.text(ui, word, color, x, cy + 26)
    if after:
        tri(ui, x + W.width(word) + 3, cy + 26, "right", T.PINK)


def draw_swipe(mm, ui, now):
    """As cartas: no fundo, a arte do jogo da carta de cima (apagada); a pilha
    no meio (duas atras, deslocadas); o PASS a esquerda e o DUEL a direita;
    embaixo, o que cima e baixo fazem. A tela entra subindo (SWIPE_RISE s, de
    8 em 8 pixels) e a carta que sai vai para o lado inclinando, com o
    carimbo PASS ou DUEL. Com o perfil aberto (baixo), o perfil por cima."""
    import tiny
    sw = mm.swipe or {}
    t_abs = getattr(mm, "abs_now", 0.0)
    cards = mm.swipe_cards()
    layer = pygame.Surface((WW, HH))                 # (opaca: sobe por cima da lista)
    layer.fill(T.SPACE)
    top = cards[0] if cards else None
    g = mm.swipe_game(top) if top else None
    if g is not None and not g.get("_missing") and g.get("_system"):
        try:
            bg = feview.picture(mm, g, WW, HH)
        except Exception:
            bg = None
        if bg is not None:
            feview.blit_center(layer, bg, 0, 0, WW, HH)
            feview.dim(layer, 190)
    # O nome do jogo com a sombra: no meio se cabe, correndo se nao cabe.
    title = (title_of(g) if g is not None else "ONLINE DUEL").upper()
    img = feview.text_img(title, T.YELLOW)
    name = pygame.Surface((img.get_width() + 1, img.get_height() + 1), pygame.SRCALPHA)
    name.blit(feview.text_img(title, TEXT_SHADOW), (1, 1))
    name.blit(img, (0, 0))
    feview.ticker(layer, name, max(8, (WW - name.get_width()) // 2), 8, WW - 16, now)
    cx = (WW - CARD_W) // 2
    for k in (2, 1):                                   # a pilha: as cartas de baixo, deslocadas
        if len(cards) > k:
            W.block(layer, (cx + 3 * k, CARD_Y + 3 * k, CARD_W, CARD_H), T.BG_DEEP, None)
            pygame.draw.rect(layer, T.LINE, (cx + 3 * k, CARD_Y + 3 * k, CARD_W, CARD_H), 1)
    if top is not None:
        top = dict(top, new=not mm.card_seen(top))
        layer.blit(swipe_card(mm, top, now), (cx, CARD_Y))
    out = sw.get("out")
    if top is not None or out is not None:            # (antes da carta que sai: ela voa por cima)
        (lx, ly), (rx, ry) = swipe_buttons_at()
        swipe_button(layer, lx, ly, "pass", "<PASS", T.RED, now)
        swipe_button(layer, rx, ry, "duel", "DUEL>", T.GREEN, now)
    else:
        W.centered(layer, "NOBODY LOOKING", T.FG, 100)
        W.centered(layer, "FOR A DUEL HERE NOW", T.COMMENT, 114)
    if out is not None:
        # A carta que saiu: de 24 em 24 pixels para o lado, inclinando e caindo um pouco, com o carimbo.
        step = min(8, int(max(0.0, t_abs - out["at"]) / SWIPE_OUT * 8))
        card = swipe_card(mm, out["card"], now)
        d = out["dir"]
        stamp_text, stamp_color = ("DUEL", T.GREEN) if d > 0 else ("PASS", T.RED)
        stamp = W.big(stamp_text, 2, [stamp_color])
        sx, sy = (CARD_W - stamp.get_width()) // 2, 40
        pygame.draw.rect(card, stamp_color, (sx - 6, sy - 6, stamp.get_width() + 12, stamp.get_height() + 12), 2)
        card.blit(stamp, (sx, sy))
        card = pygame.transform.rotate(card, -d * 3 * step)
        layer.blit(card, (cx + d * 24 * step - (card.get_width() - CARD_W) // 2, CARD_Y + 2 * step))
    if sw.get("info") and top is not None:
        draw_profile(mm, layer, top, now)            # (o perfil tem a dica dele)
    else:
        items = [("down", "PROFILE", False), ("up", "GAMES", False)] if top is not None else [("up", "GAMES", False)]
        hint_line(layer, items, WW // 2, HH - 9, T.COMMENT, small=True)
    # A tela subindo ao entrar: de 8 em 8 pixels.
    k = min(1.0, max(0.0, (t_abs - sw.get("since", t_abs)) / SWIPE_RISE))
    dy = (round((1.0 - k) * HH) // 8) * 8
    under = sw.get("under")
    if dy and under is not None:
        ui.blit(under, (0, 0))                       # a lista dos jogos, parada embaixo
    else:
        ui.fill(T.SPACE)
    ui.blit(layer, (0, dy))


NARROW_CARD = 280   # um cartao mais estreito (o monitor em pe, 240 de largura) empilha o que ia lado a lado


def history_logos(mm, ui, games, px, y, pw, t, small):
    """Os jogos que a pessoa jogou online (os logos, ou o nome) em caixas: 4
    numa linha, ou 2x2 num cartao estreito. Devolve a altura a mais (a da
    segunda linha)."""
    cols = 4 if pw >= NARROW_CARD else 2
    lw = (pw - 20 - (cols - 1) * 6) // cols
    for i, gid in enumerate(games):
        bx = px + 10 + (i % cols) * (lw + 6)
        by = y + (i // cols) * 32
        pygame.draw.rect(ui, T.LINE, (bx, by, lw, 26), 1)
        g = mm.page_ids().get(gid)
        logo = None
        if g is not None:
            try:
                logo = feview.image(mm, feview.media(mm, g, "logo"), lw - 6, 22)
            except Exception:       # um logo estragado nao derruba a tela
                logo = None
        if logo is not None:
            feview.blit_center(ui, logo, bx + 3, by + 2, lw - 6, 22)
        elif small:
            W.text(ui, feview.fit((mm.game_title(gid) or gid).upper(), lw - 6), T.FG, bx + 3, by + 9)
        else:
            feview.ticker(ui, feview.text_img(short_title(mm, gid), T.FG), bx + 3, by + 9, lw - 6, t)
    return 32 * ((len(games) - 1) // cols) if games else 0


def draw_profile(mm, ui, card, now):
    """O perfil (baixo na carta): NICK#tag, a conexao e o ping; os jogos que a
    pessoa jogou online (os logos, do historico dela no servidor); o placar
    contra voce; as partidas online."""
    px, py, pw, ph = 12, 12, WW - 24, HH - 24
    feview.card(ui, (px, py, pw, ph))
    nick = (card.get("nick") or "?").upper()
    big = W.big(nick, 2, [T.FG])
    ui.blit(W.big(nick, 2, [T.PURPLE]), (px + 11, py + 11))
    ui.blit(big, (px + 10, py + 10))
    W.text(ui, "#" + card.get("tag", ""), T.CYAN, px + 12 + big.get_width(), py + 18)
    rtt = card.get("rtt")
    right = px + pw - 10
    if isinstance(rtt, int):
        ms = "%dMS" % rtt
        W.text(ui, ms, ping_color(rtt), right, py + 14, right=True)
        bars = ping_icon(rtt)
        if bars is not None:
            ui.blit(bars, (right - W.width(ms) - 2 - bars.get_width(), py + 13))
    y = py + 38
    W.text(ui, "PLAYS ONLINE", T.COMMENT, px + 10, y)
    y += 12
    games = [gid for gid in card.get("history") or []][:4]
    y += history_logos(mm, ui, games, px, y, pw, now, True)
    if not games:
        W.text(ui, "NOTHING YET", T.COMMENT, px + 10, y + 9)
    y += 40
    W.text(ui, "AGAINST YOU", T.COMMENT, px + 10, y)
    mine, theirs = (list(card.get("vs") or (0, 0)) + [0, 0])[:2]
    x = px + 10
    x += W.text(ui, "YOU", T.PINK, x, y + 12) + 8
    x += W.text(ui, "%d - %d" % (mine, theirs), T.FG, x, y + 12) + 8
    W.text(ui, nick, T.YELLOW, x, y + 12)
    y += 32
    W.text(ui, "MATCHES ONLINE", T.COMMENT, px + 10, y)
    W.text(ui, str((card.get("all") or {}).get("matches") or 0), T.FG, px + 10, y + 12)
    hint_line(ui, [("up", "CARD", False), ("left", "PASS", False), ("right", "DUEL", True)], WW // 2, py + ph - 16,
              T.COMMENT)


# ── O menu de um jogador do lobby e o perfil dele ──
_profile_icons = {}


def profile_icon(size):
    """O PROFILE: a ficha de pixel (o clipe, o boneco e as linhas), chapada
    no tamanho de uso (16 ou 32 px), como os outros icones desenhados aqui."""
    img = _profile_icons.get(size)
    if img is None:
        k = max(1, size // 16)
        img = pygame.Surface((16 * k, 16 * k), pygame.SRCALPHA)
        for x, y, w, h, c in ((1, 3, 14, 11, T.CYAN), (2, 4, 12, 9, T.BG_DEEP), (4, 5, 3, 3, T.YELLOW),
                              (3, 9, 5, 3, T.PINK), (9, 6, 4, 1, T.FG), (9, 8, 3, 1, T.COMMENT),
                              (9, 10, 4, 1, T.COMMENT), (5, 2, 6, 2, T.PURPLE)):
            img.fill(c, (x * k, y * k, w * k, h * k))
        _profile_icons[size] = img
    return img


def short_title(mm, gid):
    """O nome curto de um jogo (antes do ':' e do '('), em maiusculas."""
    title = mm.game_title(gid) or str(gid or "")
    return title.split("(")[0].split(":")[0].strip().upper()


def player_head(mm, ui, p, px, py, pw):
    """O cabecalho do jogador (o menu e o perfil): NICK grande com a sombra,
    a #tag, cabo ou Wi-Fi e o ping; embaixo o que ele faz agora."""
    nick = (p.get("nick") or "?").upper()
    ui.blit(W.big(nick, 2, [T.PURPLE]), (px + 11, py + 9))
    big = W.big(nick, 2, [T.FG])
    ui.blit(big, (px + 10, py + 8))
    outside = bool(p.get("outside"))
    if not outside:
        W.text(ui, "#" + p.get("tag", ""), T.CYAN, px + 12 + big.get_width(), py + 16)
    right = px + pw - 10
    rtt = p.get("rtt")
    x = right
    if isinstance(rtt, int):
        ms = "%dMS" % rtt
        W.text(ui, ms, ping_color(rtt), right, py + 12, right=True)
        x -= W.width(ms) + 2
        bars = ping_icon(rtt)
        if bars is not None:
            x -= bars.get_width()
            ui.blit(bars, (x, py + 11))
    conn = icon("online_10" if outside else "wifi_10" if p.get("conn") == "wifi" else "cable_10")
    if conn is not None:
        ui.blit(conn, (x - conn.get_width() - 4, py + 11))
    st = p.get("state") or "idle"
    game = p.get("game") or mm.lobby_id
    doing = {"playing": "PLAYING ", "party": "IN A PARTY OF ", "download": "GETTING ",
             "looking": "LOOKING IN ", "outside": "WAITING IN "}.get(st, "IDLE IN ")
    x = px + 10
    x += W.text(ui, doing, T.COMMENT, x, py + 32)
    feview.ticker(ui, feview.text_img(short_title(mm, game), T.CYAN), x, py + 32, right - x, mm_now(mm))


def mm_now(mm):
    return getattr(mm, "abs_now", None) or 0.0


def draw_player(mm, ui, t):
    if (mm.ov or {}).get("page") == "profile":
        draw_player_profile(mm, ui, t)
        return
    ov = mm.ov
    p = ov["who"]
    tiles = ov["tiles"]
    sel = ov["sel"] % len(tiles)
    size, gap = 44, 8
    pw, ph = 232, 150
    px, py = (WW - pw) // 2, (HH - ph) // 2
    feview.card(ui, (px, py, pw, ph))
    player_head(mm, ui, p, px, py, pw)
    n = len(tiles)
    tx0 = px + (pw - (n * size + (n - 1) * gap)) // 2
    ty = py + 50
    for i, tile in enumerate(tiles):
        x = tx0 + i * (size + gap)
        on = i == sel
        feview.tile_frame(ui, (x, ty, size, size), on, t)
        pygame.draw.rect(ui, T.PINK if on else T.LINE, (x, ty, size, size), 2 if on else 1)
        img = icon("online_32") if tile["kind"] == "join" else profile_icon(32)
        if img is not None:
            ui.blit(img, (x + (size - img.get_width()) // 2, ty + (size - img.get_height()) // 2))
    tile = tiles[sel]
    W.text(ui, tile["label"], T.YELLOW, px + (pw - W.width(tile["label"])) // 2, ty + size + 8)
    feview.draw_hint(ui, tile["hint"], px + 8, ty + size + 19, pw - 16, t, rows=1, color=T.COMMENT, center=True)


def draw_player_profile(mm, ui, t):
    """O perfil (o desenho B): o cabecalho do jogador, os jogos que ele jogou
    online (os logos), os numeros neste jogo e em todos, o placar contra
    voce e o BACK. Ate o servidor responder, a ampulheta."""
    ov = mm.ov
    p = dict(ov["who"], **{k: v for k, v in (ov.get("card") or {}).items() if k in ("rtt", "conn")})
    card = ov.get("card")
    px, py, pw, ph = 12, 12, WW - 24, HH - 24
    feview.card(ui, (px, py, pw, ph))
    player_head(mm, ui, p, px, py, pw)
    right = px + pw - 10
    W.button(ui, "BACK", WW // 2, py + ph - 28, True, w=88, icon="return")
    if card is None:
        W.hourglass(ui, t, cx=px + pw - 14, cy=py + ph - 18)
        return
    y = py + 48
    pygame.draw.line(ui, T.LINE, (px + 10, y), (right, y))
    y += 6
    W.text(ui, "PLAYS ONLINE", T.COMMENT, px + 10, y)
    y += 11
    games = [g for g in card.get("history") or [] if isinstance(g, str)][:4]
    y += history_logos(mm, ui, games, px, y, pw, t, False)
    if not games:
        W.text(ui, "NOTHING YET", T.COMMENT, px + 10, y + 9)
    y += 34
    # Os numeros neste jogo e em todos lado a lado; num cartao estreito (o
    # monitor em pe) um embaixo do outro.
    narrow = pw < NARROW_CARD
    half = (pw - 30) // 2
    for k, (label, rec) in enumerate((("IN THIS GAME", card.get("record") or {}),
                                      ("IN ALL GAMES", card.get("all") or {}))):
        x, yk = (px + 10, y + k * 40) if narrow else (px + 10 + k * (half + 10), y)
        W.text(ui, label, T.COMMENT, x, yk)
        x2 = x + W.text(ui, str(rec.get("matches", 0)), T.FG, x, yk + 12)
        W.text(ui, " MATCHES", T.COMMENT, x2, yk + 12)
        x2 = x + W.text(ui, "%d WON" % rec.get("wins", 0), T.GREEN, x, yk + 24) + 10
        W.text(ui, "%d LOST" % rec.get("losses", 0), T.RED, x2, yk + 24)
    y += 82 if narrow else 42
    pygame.draw.line(ui, T.LINE, (px + 10, y), (right, y))
    y += 6
    W.text(ui, "AGAINST YOU", T.COMMENT, px + 10, y)
    mine, theirs = (list(card.get("vs") or (0, 0)) + [0, 0])[:2]
    # As letras grandes; o que nao cabe nelas (um apelido comprido, o monitor
    # em pe) vai na metade.
    for scale in (2, 1):
        parts = [W.big("YOU", scale, [T.PINK]), W.big("%d - %d" % (mine, theirs), scale, [T.FG]),
                 W.big((p.get("nick") or "?").upper(), scale, [T.YELLOW])]
        total = sum(i.get_width() for i in parts) + 20
        if total <= pw - 20:
            break
    x = px + (pw - total) // 2
    for img in parts:
        ui.blit(img, (x, y + 12))
        x += img.get_width() + 10


def shadowed(ui, text, color, cx, y, scale=1):
    """Um texto centrado em cx com a sombra roxa de 1 pixel (a do DUEL! dos desenhos)."""
    if scale > 1:
        img, sh = W.big(text, scale, [color]), W.big(text, scale, [TEXT_SHADOW])
        x = cx - img.get_width() // 2
        ui.blit(sh, (x + scale // 2 + 1, y + scale // 2 + 1))
        ui.blit(img, (x, y))
        return
    x = cx - W.width(text) // 2
    W.text(ui, text, TEXT_SHADOW, x + 1, y + 1)
    W.text(ui, text, color, x, y)


# A tela DUEL! vai de 8 a 202 (o DUEL! ao FT): DUEL_DY a desce ate o meio da altura.
DUEL_DY = (HH - 202 - 8) // 2


def draw_duel(mm, back, now):
    """A tela DUEL! (o desenho 09 da fase 0), por cima da sala do duelo: as
    luvas entram das bordas e se tocam no meio com o clarao (draw_bump), DUEL!
    aparece em cima, e embaixo os dois nomes (o P1 a esquerda, o da luva
    vermelha; este gabinete em rosa, YOU), o logotipo do jogo e o FT."""
    d = mm.duel
    me = mm.me_id()
    you = [dict(p or {}, you=(p or {}).get("id") == me) for p in (d.get("p1"), d.get("p2"))]
    foot = "FREE PLAY" if d.get("ft") == 0 else ft_label(d.get("ft"))
    versus(mm, back, now - d["since"], "DUEL!", you[0], you[1], d.get("game"), foot, now)


# O fundo da tela grande: linhas de impacto (as do manga) saindo das luvas,
# sorteadas de novo IMPACT_FPS vezes por segundo, cor chapada (nitidas no tubo).
IMPACT_FPS = 15
IMPACT_LINES = 46
IMPACT_COLOR = fade(T.PURPLE, T.SPACE, 0.25)


def impact_lines(back, since, cx, cy):
    back.fill(T.SPACE)
    r = random.Random(int(since * IMPACT_FPS))
    far = WW + HH
    for _ in range(IMPACT_LINES):
        a = r.uniform(0, math.tau)
        r0 = r.uniform(110, 160)            # (longe das luvas e do titulo)
        w = r.uniform(0.012, 0.03)
        pygame.draw.polygon(back, IMPACT_COLOR, [
            (cx + math.cos(a) * r0, cy + math.sin(a) * r0),
            (cx + math.cos(a - w) * far, cy + math.sin(a - w) * far),
            (cx + math.cos(a + w) * far, cy + math.sin(a + w) * far)])


def versus(mm, back, since, title, p1, p2, gid, foot, now=0.0):
    """A tela grande: as luvas entram e se tocam, title em cima, os dois
    nomes (p1 a esquerda; {"you": True} e este gabinete, YOU; None, ainda
    ninguem: ... piscando), o logotipo do jogo e foot embaixo."""
    touch = len(BUMP_IN) * BUMP_STEP
    dy = DUEL_DY                    # (tudo centrado na altura da tela)
    impact_lines(back, since, WW // 2, BUMP_Y + dy)
    top = pygame.Surface((WW, HH), pygame.SRCALPHA)
    if draw_bump(top, since, 1.0, BUMP_Y + dy):
        back.fill(BUMP_TINT)
    if since >= touch + 0.1:
        shadowed(top, title, T.PINK, WW // 2, 8 + dy, 3)
    if since >= touch + 0.3:
        for cx, p in ((WW // 4, p1), (3 * WW // 4, p2)):
            if p is None:
                if int(now * 2) % 2 == 0:
                    shadowed(top, "...", T.COMMENT, cx, 108 + dy)
                continue
            if p.get("you"):
                shadowed(top, "YOU", T.PINK, cx, 108 + dy)
                continue
            # NICK#tag: o apelido em maiusculas e a tag em minusculas, apagada (como na carta).
            tag = "#" + p.get("tag", "")
            nick = feview.fit((p.get("nick") or "?").upper(), min(150, WW // 2 - 10) - W.width(tag))
            x = cx - (W.width(nick) + W.width(tag)) // 2
            for text, color in ((nick, T.YELLOW), (tag, fade(T.YELLOW, T.SPACE, 0.55))):
                W.text(top, text, TEXT_SHADOW, x + 1, 109 + dy)
                x += W.text(top, text, color, x, 108 + dy)
        g = mm.page_ids().get(gid) if gid and getattr(mm, "lib", None) is not None else None
        logo = None
        if g is not None:
            try:
                logo = feview.image(mm, feview.media(mm, g, "logo"), 170, 44)
            except Exception:
                logo = None
        if logo is not None:
            feview.blit_center(top, logo, 0, 126 + dy, WW, 44)
        else:
            # O nome do jogo: no meio se cabe; se nao, correndo, com o degrade
            # no comeco e no fim (qualquer tela, deitada ou em pe).
            name = (mm.game_title(gid) or "").upper()
            if W.width(name) <= WW - 16:
                shadowed(top, name, T.CYAN, WW // 2, 142 + dy)
            else:
                img = pygame.Surface((W.width(name) + 1, 11), pygame.SRCALPHA)
                W.text(img, name, TEXT_SHADOW, 1, 1)
                W.text(img, name, T.CYAN, 0, 0)
                feview.ticker_fade(top, img, 8, 142 + dy, WW - 16, now)
        shadowed(top, foot, T.CYAN, WW // 2, 186 + dy, 2)
    back.blit(top, (0, 0))


KNOCK_BAR = 160                         # a barra do tempo do pedido (draw_go)


def draw_go(mm, ui, room):
    """Entrou por um aviso ou pelo ONLINE do frontend (mm.straight): no lugar
    da sala, a tela grande ate o jogo abrir (o 3 2 1 vem por cima, draw);
    pedindo para entrar numa party que aprova, so o aviso de quem tem de
    aceitar e a barra do tempo."""
    now = getattr(mm, "abs_now", 0.0)
    st = mm.straight
    gid = (room["game"] and mm.gid_of(room["game"])) or (mm.party_row or {}).get("id")
    host = room.get("host") or dict((mm.pending or {}).get("host") or {}, you=False)
    if room["status"] == "knocking":
        ui.fill(T.SPACE)
        y = DUEL_DY + 40
        shadowed(ui, "WAITING FOR", T.CYAN, WW // 2, y, 2)
        tag = "#" + host.get("tag", "")
        nick = feview.fit((host.get("nick") or "?").upper(), WW - 40 - W.width(tag))
        x = (WW - W.width(nick) - W.width(tag)) // 2
        for text, color in ((nick, T.YELLOW), (tag, fade(T.YELLOW, T.SPACE, 0.55))):
            W.text(ui, text, TEXT_SHADOW, x + 1, y + 29)
            x += W.text(ui, text, color, x, y + 28)
        shadowed(ui, "TO ACCEPT", T.CYAN, WW // 2, y + 46, 2)
        bx, by = (WW - KNOCK_BAR) // 2, y + 80
        pygame.draw.rect(ui, T.LINE, (bx - 2, by - 2, KNOCK_BAR + 4, 8), 1)
        ui.fill(T.CYAN, (bx, by, round(KNOCK_BAR * (room.get("knock") or 0.0)), 4))
        hint_center(ui, by + 16, [("b2", "CANCEL")])
        return
    duel = st.get("ft") is not None or room.get("ft") is not None
    ft = room.get("ft") if room.get("ft") is not None else st.get("ft")
    me = {"you": True}
    others = [r["player"] for r in room["rows"] if r.get("kind") == "slot" and not r.get("free") and not r.get("you")]
    if host.get("you") or not host.get("nick"):
        left, right = me, (others[0] if others else None)
    else:
        left, right = host, me
    if duel:
        title, foot = "DUEL!", "FREE PLAY" if ft == 0 else ft_label(ft)
    else:
        title, foot = "PARTY!", "%d/%d PLAYERS" % (room["count"], room["capacity"])
    versus(mm, ui, now - st["since"], title, left, right, gid, foot, now)
    mine = next((r.get("number") for r in room["rows"] if r.get("kind") == "slot" and r.get("you")), None)
    if isinstance(mine, int) and mine > 1 and now - st["since"] >= len(BUMP_IN) * BUMP_STEP + 0.3:
        # Online cada gabinete e um jogador, sempre no controle do P1 daqui
        # (felink.write_party_ctrlr; o RetroArch e o Flycast ja fazem assim).
        shadowed(ui, "YOU ARE P%d: PLAY WITH YOUR P1 CONTROLS" % mine, T.COMMENT, WW // 2, 186 + DUEL_DY + 22)
    if room["status"] == "start":
        # Quem abriu uma party que nao encheu: o botao de comecar ja.
        hint_center(ui, HH - feview.HINT_H - 8, [("b1", "PLAY")])


def draw_early(mm, ui, now):
    """Vindo do frontend, antes da sala (abrindo, conectando, procurando a
    party): a mesma tela grande, com YOU de um lado e ... do outro, e embaixo
    o que se espera (mm.early_status). Nada da lista."""
    st = mm.go_seen
    ft = st.get("ft")
    title = "DUEL!" if ft is not None else "PARTY!"
    foot = ("FREE PLAY" if ft == 0 else ft_label(ft)) if ft is not None else ""
    versus(mm, ui, now - st["since"], title, {"you": True}, None, st.get("gid"), foot, now)
    if now - st["since"] >= len(BUMP_IN) * BUMP_STEP + 0.3:
        shadowed(ui, mm.early_status(), T.COMMENT, WW // 2, 186 + DUEL_DY + 22)   # (embaixo do FT)


def hint_center(ui, y, items):
    """As dicas com os botoes do guia (feview.button_hint), no meio da largura."""
    w = sum(2 * 7 + 16 + W.width(label) + 8 for _, label in items) + 6 * (len(items) - 1)
    feview.button_hint(ui, (WW - w) // 2, y, items)


VERDICT = {"win": ("YOU WIN!", T.GREEN), "lose": ("YOU LOSE", T.RED), "draw": ("DRAW", T.YELLOW),
           "none": ("NO RESULT", T.COMMENT)}
COUNTED = {"wait": ("COUNTING...", T.COMMENT), "counted": ("COUNTED IN YOUR RECORD", T.GREEN),
           "partial": ("NOT ALL COUNTED: THE CABINETS DISAGREE", T.ORANGE), "none": ("NOTHING TO COUNT", T.COMMENT),
           "builds": ("NOT COUNTED: NOT THE SAME EMULATOR", T.ORANGE),
           "desync": ("NOT COUNTED: THE GAMES LOST SYNC", T.ORANGE),
           "cap": ("TODAY'S LIMIT WITH THIS PLAYER", T.ORANGE),
           "they_left": ("THEY LEFT: THE WIN IS YOURS", T.GREEN),
           "you_left": ("YOU LEFT: COUNTED AS A LOSS", T.RED)}


WIN_HORIZON = 60                        # a linha do horizonte da grade, do alto do cartao
WIN_SPEED = 0.8                         # as linhas que vem chegando, por segundo (de 8)


def win_grid(ui, rect, now):
    """O fundo do YOU WIN!: a grade synthwave andando para quem olha, em rosa
    apagado (as linhas mais perto, mais acesas), com o horizonte ciano; tudo
    em pixel inteiro, por baixo dos textos."""
    x0, y0, w, h = rect
    hz = y0 + WIN_HORIZON
    clip = ui.get_clip()
    ui.set_clip(rect)
    for i in range(-12, 13):                     # as linhas ate o horizonte
        pygame.draw.line(ui, fade(T.PINK, T.BG_DEEP, 0.35), (x0 + w // 2 + i * 6, hz), (x0 + w // 2 + i * 60, y0 + h))
    k = (now * WIN_SPEED) % 1.0
    for j in range(8):                           # as de traves, chegando
        z = (j + k) / 8
        y = hz + int(z * z * (y0 + h - hz))
        pygame.draw.line(ui, fade(T.PINK, T.BG_DEEP, 0.15 + 0.3 * z), (x0, y), (x0 + w, y))
    pygame.draw.line(ui, fade(T.CYAN, T.BG_DEEP, 0.5), (x0, hz), (x0 + w, hz))
    ui.set_clip(clip)


def draw_result(mm, ui, now):
    """O resultado de um duelo, depois do jogo: no fundo a arte do jogo
    apagada; o jogo e o FT; quem ganhou, grande; YOU e o placar e o outro;
    as series (mais de uma num FT); se o servidor contou; a revanche; e
    BACK, REMATCH (no meio) ou REPORT."""
    v = mm.outcome_view()
    g = v["game"]
    art_base(mm, ui, g, title_of(g) if g is not None else "DUEL", now)
    cx0, cy0, cw = 14, 28, WW - 28
    # Num cartao estreito (o monitor em pe) as colunas chegam para o meio e a
    # revanche vai em duas linhas: o cartao cresce (cabe na tela de 320 de altura).
    narrow = cw < NARROW_CARD
    extra = 24 if narrow else 0
    ch = 146 + extra
    feview.card(ui, (cx0, cy0, cw, ch))
    if v["verdict"] == "win":
        win_grid(ui, (cx0 + 2, cy0 + 2, cw - 4, ch - 4), now)
    head = "DUEL " + ("FREE PLAY" if v["ft"] == 0 else ft_label(v["ft"]))
    if v["series"]:
        head += "  SERIES %d-%d" % v["series"]
    shadowed(ui, head, T.CYAN, WW // 2, cy0 + 7)
    text, color = VERDICT[v["verdict"]]
    shadowed(ui, text, color, WW // 2, cy0 + 20, 3)
    # As duas colunas: o nome em cima, o placar grande embaixo (o de quem
    # ganhou na cor do resultado), e quem ja pediu a revanche.
    mine, theirs = v["score"]
    rival = v["rival"] or {}
    half = 56 if narrow else 72
    left, right = WW // 2 - half, WW // 2 + half
    shadowed(ui, "YOU", T.PINK, left, cy0 + 58)
    tag = "#" + rival.get("tag", "") if rival.get("tag") else ""
    nick = (rival.get("nick") or "?").upper()
    if narrow:
        nick = feview.fit(nick, 2 * (WW - right) - 8 - W.width(tag))
    x = right - (W.width(nick) + W.width(tag)) // 2
    for t, c in ((nick, T.YELLOW), (tag, fade(T.YELLOW, T.BG_DEEP, 0.55))):
        W.text(ui, t, TEXT_SHADOW, x + 1, cy0 + 59)
        x += W.text(ui, t, c, x, cy0 + 58)
    win = v["verdict"] in ("win", "lose")
    shadowed(ui, str(mine), color if win and v["verdict"] == "win" else T.FG, left, cy0 + 72, 4)
    shadowed(ui, str(theirs), color if win and v["verdict"] == "lose" else T.FG, right, cy0 + 72, 4)
    shadowed(ui, "VS", T.COMMENT, WW // 2, cy0 + 84)
    who = (rival.get("nick") or "?").upper()
    if v["them"] and not v["me"]:
        if int(now * 2.5) % 2 == 0:
            shadowed(ui, "WANTS A REMATCH", T.PINK, WW // 2 if narrow else right, cy0 + 108)
    elif v["me"]:
        shadowed(ui, "REMATCH ASKED", T.CYAN, WW // 2 if narrow else left, cy0 + 108)
        shadowed(ui, "WAITING...", T.COMMENT, WW // 2 if narrow else right, cy0 + (120 if narrow else 108))
    # Se contou: a pilula embaixo do cartao, com a borda na cor do que diz.
    text, scolor = COUNTED[v["counted"]]
    if v["counted"] == "wait" and int(now * 2) % 2:
        scolor = fade(scolor, T.BG_DEEP, 0.5)               # (o servidor ainda vai responder)
    # (o que nao cabe numa linha do cartao vai em duas: a pilula cresce para cima)
    lines = wrap(text, cw - 24)
    up = 10 * (len(lines) - 1)
    pw = max(W.width(line) for line in lines) + 16
    pill = ((WW - pw) // 2, cy0 + ch - 22 - up, pw, 14 + up)
    ui.fill(T.SPACE, pill)
    pygame.draw.rect(ui, scolor, pill, 1)
    for i, line in enumerate(lines):
        W.text(ui, line, scolor, (WW - W.width(line)) // 2, cy0 + ch - 19 - up + 10 * i)
    # A resposta da denuncia, se houve (verde: mandada).
    if v.get("report_text"):
        shadowed(ui, v["report_text"], T.GREEN if v["reported"] == "sent" else T.COMMENT
                 if v["reported"] == "wait" else T.ORANGE, WW // 2, cy0 + ch + 5)
    report = "REPORTED" if v.get("reported") else "REPORT"
    flat_tiles(ui, (("back", T.PINK, "BACK"), ("retry", T.GREEN, "REMATCH"), ("report", T.ORANGE, report)),
               v["sel"], 190 + extra, now, size=30, gap=14)


REPORT_W, REPORT_H = 220, 120


def draw_report(mm, ui, now):
    """A denuncia, por cima do resultado: quem, os motivos (um por linha, o
    escolhido aceso) e o aviso de que o admin le. 1 manda, 2 desiste."""
    import tiny
    reasons = mm.REPORT_REASONS
    who = mm.ov.get("who") or {}
    px, py = (WW - REPORT_W) // 2, (HH - REPORT_H) // 2
    feview.card(ui, (px, py, REPORT_W, REPORT_H))
    nick, tag = (who.get("nick") or "?").upper(), ("#" + who["tag"]) if who.get("tag") else ""
    x = (WW - W.width("REPORT ") - W.width(nick) - W.width(tag)) // 2
    for t, c in (("REPORT ", T.YELLOW), (nick, T.FG), (tag, fade(T.FG, T.BG_DEEP, 0.55))):
        x += W.text(ui, t, c, x, py + 10)
    for i, (_, label) in enumerate(reasons):
        W.button(ui, label, WW // 2, py + 26 + i * 24, mm.ov.get("sel", 0) == i, w=180)
    hint = "THE ADMIN READS EVERY REPORT"
    tiny.text(ui, hint, T.COMMENT, (WW - tiny.width(hint)) // 2, py + REPORT_H - 14)


def draw_restore(mm, ui, now):
    """Um gabinete reinstalado com a identidade online no backup (o online.fpo
    sem o online.key): o PIN a traz de volta (o mesmo NICK#tag e a ficha), ou
    um jogador novo."""
    ui.fill(T.SPACE)
    draw_title(mm, ui)
    pw = min(280, WW - 16)
    # As linhas do texto; numa tela estreita (o monitor em pe) o texto quebra
    # de novo, o titulo vai em duas linhas e os botoes um embaixo do outro.
    lines = ("TYPE ITS PIN AND THIS CABINET", "IS THE SAME PLAYER AGAIN:", "THE NAME, THE TAG AND THE RECORD.")
    if any(W.width(line) > pw - 16 for line in lines):
        lines = wrap(" ".join(lines), pw - 16)
    heads = ["YOUR ONLINE ID"] if W.width("YOUR ONLINE ID") * 2 <= pw - 16 else ["YOUR", "ONLINE ID"]
    stacked = 2 * 116 + 8 > pw - 16
    top = 22 * (len(heads) - 1)
    ph = 132 + top + 12 * (len(lines) - 3) + (28 if stacked else 0)
    px, py = (WW - pw) // 2, 52
    feview.card(ui, (px, py, pw, ph))
    for i, head in enumerate(heads):
        shadowed(ui, head, T.YELLOW, WW // 2, py + 12 + 22 * i, 2)
    shadowed(ui, "IS IN THE CLOUD BACKUP", T.YELLOW, WW // 2, py + 34 + top)
    for i, line in enumerate(lines):
        W.centered(ui, line, T.FG, py + 54 + top + 12 * i)
    for i, (label, icon_name) in enumerate((("TYPE THE PIN", "ok"), ("NEW ID", "cancel"))):
        if stacked:
            bx, by = WW // 2, py + ph - 54 + 28 * i
        else:
            bx, by = WW // 2 + (124 * i - 62), py + ph - 26
        W.button(ui, label, bx, by, mm.restore_sel == i, w=116, icon=icon_name)


SCREENS = {"checking": draw_checking, "loading": draw_checking, "offline": draw_offline,
           "updating": draw_updating, "updated": draw_updated, "lobby": draw_lobby,
           "room": draw_room, "transfer": draw_transfer, "swipe": draw_swipe, "result": draw_result,
           "restore": draw_restore}


def draw(mm, now):
    """Um quadro das telas daqui (o inicio e a lista do frontend, feview.draw)
    em mm.back, na ordem do feview.draw: o fundo, a tela de antes saindo (a
    porta dupla), a tela nova entrando e, por cima, o que o frontend poe por
    cima de tudo (o Tab, o guia, o aviso, a barra da musica: feview.draw_top)."""
    back = mm.back
    t = now - mm.start
    mm.bg.draw(back, t)
    mm.abs_now = now
    # O video do jogo so na lista do inicio: aqui a imagem (o ffmpeg para).
    mm.video_ok = False
    player = getattr(mm, "player", None)
    if player is not None:
        player.request(None, 0, 0, now)
    ui = pygame.Surface((WW, HH), pygame.SRCALPHA)
    intro = mm.intro
    waiting = None
    if intro is not None:
        intro.setdefault("style", "doors")
        if now < intro["start"]:
            waiting = intro.get("old")
        elif now - intro["start"] >= feview.INTRO:
            mm.intro = None
        else:
            feview.leave(back, mm)
    SCREENS[mm.screen](mm, ui, t)
    if getattr(mm, "card", None) and mm.screen == "lobby":
        draw_card(mm, ui, t)
    if waiting is not None and not mm.shot:
        back.blit(waiting, (0, 0))
    else:
        back.blit(ui, (0, 0))
    mm.last_screen = back.copy()
    feview.draw_top(mm, back, now, t)
    if getattr(mm, "overlay", None) in ("leave", "knock", "ft", "report", "player"):
        top = pygame.Surface((WW, HH), pygame.SRCALPHA)       # (o escuro e o do draw_top)
        {"leave": draw_leave, "knock": draw_knock, "ft": draw_ft, "report": draw_report,
         "player": draw_player}[mm.overlay](mm, top, t)
        back.blit(top, (0, 0))
    if mm.screen == "room":
        room = mm.room_view()
        if room["status"] == "starting":
            draw_countdown(mm, back, room)
