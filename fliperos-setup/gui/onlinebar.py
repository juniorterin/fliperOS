# A barra do online fora do Matchmaker, no jogo (o OSD, config/fliperos-osd) e
# no frontend: a da conquista do RetroAchievements (o circulo a esquerda e a
# barra), com dois tipos:
# - "wait": quem abriu a party joga enquanto espera o adversario. No circulo,
#   o radar girando, com o aro verde; em cima WAITING FOR AN OPPONENT e o
#   tempo de espera, embaixo o jogo e as vagas. Some depois de WAIT_SHOW s
#   (o menu do OSD mostra a espera enquanto ela dura).
# - "join": alguem abriu uma party (ou um duelo, num jogo com placar) num jogo
#   favorito. No circulo a estrela, com o aro da conquista; em cima PARTY (ou
#   DUEL) IN A FAVOURITE e HOLD START TO JOIN, embaixo quem abriu e o jogo; a
#   linha de baixo enche segurando START (HOLD_SECONDS) e entra.
#
# Quem escreve (o Matchmaker, o radar do frontend) deixa o estado num arquivo
# JSON em $XDG_RUNTIME_DIR/fliperos-osd-online.json; o OSD (root) le e desenha
# no jogo. O que o OSD pede de volta (o Close the party do menu dele) vem no
# fliperos-osd-online.cmd da mesma pasta.

import json
import math
import os
import time

STATE = "fliperos-osd-online.json"
WAIT_SHOW = 10.0            # a barra da espera some do jogo depois disso
HOLD_SECONDS = 3.0          # segurando START isso, entra na party do aviso
RING_PERIOD = 1.1           # uma volta do aro (o da conquista)
RADAR_PERIOD = 1.5          # uma volta do radar
RADAR = ((0x0E, 0x2A, 0x1A), (0x1E, 0x5A, 0x34), (0x2E, 0x8C, 0x4E), (0x50, 0xFA, 0x7B), (0xD8, 0xFF, 0xE0))
BLIPS = ((0.7, 1.1), (0.45, 3.9))


# ── O arquivo do estado ──
MATCHMAKER_PID = "fliperos-matchmaker.pid"


def mark_matchmaker(on, folder=None):
    """O Matchmaker aberto (on) ou fechado: o radar do frontend usa a mesma
    identidade online e para enquanto ele roda (o servidor derrubaria um dos dois)."""
    path = os.path.join(folder or runtime(), MATCHMAKER_PID)
    try:
        if on:
            with open(path, "w") as f:
                f.write("%d\n" % os.getpid())
        else:
            os.unlink(path)
    except OSError:
        pass


def matchmaker_running(folder=None):
    """True com um Matchmaker vivo (o pid do arquivo existe)."""
    try:
        with open(os.path.join(folder or runtime(), MATCHMAKER_PID)) as f:
            pid = int(f.read().strip() or 0)
    except (OSError, ValueError):
        return False
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def runtime():
    return os.environ.get("XDG_RUNTIME_DIR") or "/tmp"


def write_state(spec, folder=None):
    """O estado da barra (um dict: kind, head, title, right, fill, since...),
    trocado de uma vez (o OSD nunca le um pela metade)."""
    path = os.path.join(folder or runtime(), STATE)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(spec, f)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def clear_state(folder=None):
    try:
        os.unlink(os.path.join(folder or runtime(), STATE))
    except OSError:
        pass


def take_command(folder, name):
    """O que o menu da OSD pediu (o radar: "radar on"/"radar off"), lido e apagado; ou None."""
    path = os.path.join(folder or runtime(), name)
    try:
        with open(path, encoding="utf-8") as f:
            word = f.read(64).strip()
    except OSError:
        return None
    try:
        os.unlink(path)
    except OSError:
        pass
    return word or None


def wait_state(game, places, since=None):
    """A espera de quem abriu a party (o jogo e as vagas, "1/2")."""
    return {"kind": "wait", "head": "WAITING FOR AN OPPONENT", "game": game, "places": places,
            "since": time.time() if since is None else since, "show": WAIT_SHOW}


def join_state(notice_id, duel, nick, tag, game, fill=0.0, since=None, held=None):
    """O aviso de party (ou de duelo) num favorito, com a linha de START em
    fill. held: a hora (time.time) em que o START foi apertado: quem desenha
    enche a linha por ela a cada quadro (lisa, sem esperar o proximo estado)."""
    return {"kind": "join", "id": notice_id, "head": "DUEL IN A FAVOURITE" if duel else "PARTY IN A FAVOURITE",
            "nick": nick, "tag": tag, "game": game, "fill": max(0.0, min(1.0, fill)),
            "since": time.time() if since is None else since, "held": held}


def fill_of(spec, wall=None):
    """O quanto a linha do START esta cheia agora (pelo held, se ha)."""
    fill = float(spec.get("fill") or 0)
    held = spec.get("held")
    if isinstance(held, (int, float)) and not isinstance(held, bool):
        now = time.time() if wall is None else wall
        fill = max(fill, (now - held) / HOLD_SECONDS)
    return max(0.0, min(1.0, fill))


def clock(seconds):
    seconds = max(0, int(seconds))
    return "%d:%02d" % (seconds // 60, seconds % 60)


def shown(spec, now=None):
    """A barra aparece no jogo agora? A espera, so nos primeiros WAIT_SHOW s."""
    if not spec:
        return False
    if spec.get("kind") == "wait":
        now = time.time() if now is None else now
        return now - float(spec.get("since") or 0) < float(spec.get("show") or WAIT_SHOW)
    return spec.get("kind") == "join"


# ── O desenho (pygame) ──
SCROLL_HOLD, SCROLL_SPEED = 1.0, 28.0      # o texto que nao cabe: a pausa e os px/s (os letreiros do frontend)


def scroll_offset(travel, now):
    """Quanto o texto que passa travel px da barra anda agora: vai e volta."""
    if travel <= 0:
        return 0
    run = travel / SCROLL_SPEED
    t = now % (2 * (SCROLL_HOLD + run))
    if t < SCROLL_HOLD:
        return 0
    if t < SCROLL_HOLD + run:
        return round((t - SCROLL_HOLD) * SCROLL_SPEED)
    if t < 2 * SCROLL_HOLD + run:
        return travel
    return round(travel - (t - 2 * SCROLL_HOLD - run) * SCROLL_SPEED)

def _fade(color, bg, k):
    return tuple(round(b + (c - b) * k) for c, b in zip(color, bg))


def _lerp(a, b, f):
    f = max(0.0, min(1.0, f))
    return tuple(round(a[i] + (b[i] - a[i]) * f) for i in range(3))


def ring_color(t, behind):
    """A cor do aro da conquista a behind graus atras da cabeca do cometa."""
    if behind < 15:
        return _lerp(t.FG, t.PINK, behind / 15)
    if behind < 110:
        return _lerp(t.PINK, t.PURPLE, (behind - 15) / 95)
    if behind < 230:
        return _lerp(t.PURPLE, t.COMMENT, (behind - 110) / 120)
    return t.COMMENT


def radar(pg, surface, cx, cy, r, angle, rings=False, alpha=255):
    """O radar de pixel: o disco escuro, a varredura com o rastro e os pontos
    que acendem quando ela passa e apagam depois. rings: os aneis e a cruz."""
    dark, mid, ring, lit, white = RADAR

    def c(color):
        return tuple(color) + (alpha,)
    pg.draw.circle(surface, c(dark), (cx, cy), r)
    if rings:
        pg.draw.circle(surface, c(mid), (cx, cy), r, 1)
        if r >= 9:
            pg.draw.circle(surface, c(mid), (cx, cy), r * 5 // 9, 1)
        pg.draw.line(surface, c(mid), (cx - r + 1, cy), (cx + r - 1, cy))
        pg.draw.line(surface, c(mid), (cx, cy - r + 1), (cx, cy + r - 1))
    trail = ((0.0, lit), (0.12, ring), (0.24, ring), (0.36, mid), (0.5, mid))
    for back, color in reversed(trail):
        a = angle - back
        for k in (0.0, 0.06):
            x = cx + round(math.cos(a - k) * (r - 1))
            y = cy + round(math.sin(a - k) * (r - 1))
            pg.draw.line(surface, c(color), (cx, cy), (x, y))
    size = 2 if r < 10 else 3
    for dist, at in BLIPS:
        since = (angle - at) % (2 * math.pi)
        if since < 2.2:
            color = white if since < 0.3 else lit if since < 1.0 else ring
            bx, by = cx + round(math.cos(at) * r * dist), cy + round(math.sin(at) * r * dist)
            pg.draw.rect(surface, c(color), (bx - 1, by - 1, size, size))
    pg.draw.circle(surface, c(ring), (cx, cy), r, 1)
    surface.set_at((cx, cy), c(white))


_circle = {}


def circle_pixels(cx, cy, rx, outer, par, small):
    """Os pixels do circulo da barra: o fundo e os do aro com o angulo de cada
    um (a conta da conquista do OSD; guardada por geometria)."""
    key = (cx, cy, rx, outer, par, small)
    if key in _circle:
        return _circle[key]
    inner = outer - (2 if small else 2.5)
    disc, ring = [], []
    for py in range(math.floor(cy - outer), math.ceil(cy + outer)):
        for px in range(math.floor(cx - rx), math.ceil(cx + rx)):
            dx, dy = (px + 0.5 - cx) * par, py + 0.5 - cy
            d = math.hypot(dx, dy)
            if d >= outer:
                continue
            if d < inner:
                disc.append((px, py))
            else:
                ring.append((px, py, math.degrees(math.atan2(dy, dx))))
    if len(_circle) > 16:
        _circle.clear()
    _circle[key] = (disc, ring)
    return disc, ring


def draw(pg, t, surface, spec, now, font, star=None, par=1.0, y=None, wall=None):
    """A barra de spec em surface (SRCALPHA, o tamanho da tela logica ou do
    quadro do jogo). now: os segundos da animacao (o aro e o radar giram);
    wall: a hora de agora (o tempo da espera). font: a letra grande (a do
    tema); star: a estrela de 12 px do Matchmaker (icons/matchmaker/fav_12).
    y: o alto da barra (sem: embaixo, na area segura)."""
    import tiny
    W, H = surface.get_size()
    small = W < 200 or H < 200
    safe_x, safe_y = min(t.SAFE_X, W // 20), min(t.SAFE_Y, H // 24)
    height = 16 if small else 24
    rx = height / 2 / par
    x0, width = safe_x, W - 2 * safe_x
    y0 = H - safe_y - height if y is None else y
    cx, cy = x0 + rx, y0 + height / 2
    right = x0 + width
    wait = spec.get("kind") == "wait"
    bar = pg.Rect(round(cx), y0, right - round(cx), height)
    pg.draw.rect(surface, t.BG_DEEP + (232,), bar)
    pg.draw.rect(surface, t.PURPLE + (255,), bar, 1)
    tx = round(cx + rx) + (4 if small else 6)
    aw = right - 6 - tx
    if wait:
        since = float(spec.get("since") or 0)
        side = clock((time.time() if wall is None else wall) - since) if since else ""
    else:
        fill = fill_of(spec, wall)
        side = "JOINING..." if fill >= 1 else "HOLD START TO JOIN"
    head = str(spec.get("head") or "")
    accent = t.GREEN if wait else t.YELLOW
    surface.set_clip(pg.Rect(tx, y0 + 1, max(0, aw), height - 2))
    tiny.text(surface, tiny.fit(head, max(0, aw - tiny.width(side) - 8)), accent, tx, y0 + (2 if small else 4))
    tiny.text(surface, side, t.FG, right - 6, y0 + (2 if small else 4), right=True)
    # Embaixo: o jogo e as vagas (a espera) ou quem abriu e o jogo (o aviso).
    if wait:
        parts = [(str(spec.get("game") or ""), t.CYAN), ("  " + str(spec.get("places") or ""), t.GREEN)]
    else:
        nick = str(spec.get("nick") or "").upper()
        parts = [(nick, t.YELLOW), ("#" + str(spec.get("tag") or ""), _fade(t.YELLOW, t.BG_DEEP, 0.55)),
                 ("  " + str(spec.get("game") or ""), t.CYAN)]
    imgs = []
    for text, color in parts:
        if not text.strip():
            continue
        if small:
            img = pg.Surface((tiny.width(text.upper()) + 1, 6), pg.SRCALPHA)
            tiny.text(img, text.upper(), color, 0, 0)
        else:
            img = font.render(text, False, color)
        imgs.append(img)
    line = pg.Surface((max(1, sum(i.get_width() for i in imgs)), max([i.get_height() for i in imgs] + [1])),
                      pg.SRCALPHA)
    x = 0
    for img in imgs:
        line.blit(img, (x, 0))
        x += img.get_width()
    # O que nao cabe corre (nunca cortado): parado SCROLL_HOLD s, ate o fim,
    # parado, e volta.
    surface.blit(line, (tx - scroll_offset(line.get_width() - aw, now), y0 + (8 if small else 12)))
    if not wait:
        # A linha de START: enche da esquerda enquanto se segura.
        ly = y0 + height - 3
        surface.fill(t.LINE + (255,), (tx, ly, max(0, aw), 1))
        if fill > 0:
            surface.fill(t.GREEN + (255,), (tx, ly - 1, round(aw * min(1.0, fill)), 2))
    surface.set_clip(None)
    # O circulo: o fundo, o aro (verde girando na espera; o cometa da
    # conquista no aviso) e o radar ou a estrela.
    disc, ring = circle_pixels(cx, cy, rx, height / 2, par, small)
    for px, py in disc:
        surface.fill(t.BG_DEEP + (240,), (px, py, 1, 1))
    head_ang = (-90 + 360 * now / RING_PERIOD) % 360
    for px, py, ang in ring:
        behind = (head_ang - ang) % 360
        color = (t.GREEN if behind < 40 else RADAR[2]) if wait else ring_color(t, behind)
        surface.fill(color + (255,), (px, py, 1, 1))
    if wait:
        radar(pg, surface, round(cx), round(cy), 5 if small else 8, now * 2 * math.pi / RADAR_PERIOD)
    elif star is not None:
        s = star if not small else pg.transform.scale(star, (8, 8))
        surface.blit(s, (round(cx) - s.get_width() // 2, round(cy) - s.get_height() // 2))
    return height
