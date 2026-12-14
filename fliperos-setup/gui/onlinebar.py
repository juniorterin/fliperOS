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
# - "local": outro gabinete da rede local abriu uma party ou um link (o
#   frontend). No circulo o sininho, com o aro da conquista; em cima LOCAL
#   PARTY (ou LOCAL LINK) e HOLD START TO JOIN, embaixo o nome do gabinete e o
#   jogo; segurando START a linha enche e entra. Sem como entrar (o monitor na
#   outra orientacao, a party cheia ou comecada, o jogo fora da lista), o
#   motivo no lugar do HOLD START e nada de linha.
# - "note": um aviso curto do frontend (toast_of, warn_of): SONAR ON/OFF (o
#   radar no circulo, girando ou parado), TIME IS UP (a ficha, com o aro
#   laranja), qualquer outro say (o toast: o balao, com o aro da conquista, e
#   so o texto, numa linha) e a caixa do Matchmaker (warn: o triangulo, com o
#   aro laranja). Sem START: some depois de NOTE_SECONDS (ou do texto correr).
#   No frontend todos passam pela vaga das notificacoes (slot_push/slot_head,
#   feview.draw_slot): um de cada vez, na mesma posicao.
# - "update": saiu um update do FliperOS com o Matchmaker num jogo (a espera ou
#   a partida). No circulo a seta, com o aro laranja; em cima FliperOS UPDATE
#   N IS OUT e AFTER THIS GAME, embaixo que o Matchmaker atualiza na volta.
#   Some depois de UPDATE_SHOW s.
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
UPDATE_SHOW = 15.0         # o aviso do update some do jogo depois disso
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


# A partida online (o jogo da party aberto): com quem se joga e a conexao, o
# quadro em cima do menu da OSD (draw_match). Um arquivo a parte do da barra:
# no jogo, sem o menu aberto, nada aparece.
MATCH = "fliperos-osd-match.json"


def write_match(spec, folder=None):
    """O estado da partida (match_state), trocado de uma vez."""
    path = os.path.join(folder or runtime(), MATCH)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(spec, f)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def clear_match(folder=None):
    try:
        os.unlink(os.path.join(folder or runtime(), MATCH))
    except OSError:
        pass


def match_state(game, ft, players, mode, delay=None, rtt=None, live=None, warn=()):
    """A partida: o jogo, o FT (None sem duelo, 0 o jogo livre), os
    jogadores ([{"n": [2], "you": True} ou {"n", "nick", "tag", "path",
    "rtt"}]), o modo (ROLLBACK, LOCKSTEP, NET PLAY), o atraso de entrada, o
    ping do tunel, o do jogo e as voltas (live: felink.net_summary) e os avisos."""
    return {"kind": "match", "game": game, "ft": ft, "players": list(players), "mode": mode, "delay": delay,
            "rtt": rtt, "live": live, "warn": list(warn), "at": time.time()}


def ping_color(t, ms):
    if ms is None:
        return t.COMMENT
    return t.GREEN if ms < 60 else t.YELLOW if ms < 120 else t.RED


def match_lines(t, spec):
    """As linhas do quadro: [(prioridade, [(texto, cor)], direita)]. Faltando
    lugar, saem as de prioridade maior primeiro (as voltas, depois a conexao,
    depois o jogo); os jogadores e os avisos ficam."""
    mode = str(spec.get("mode") or "")
    lines = [(0, [("ONLINE MATCH", t.GREEN)], (mode, t.CYAN))]
    ft = spec.get("ft")
    game = [(str(spec.get("game") or "").upper(), t.CYAN)]
    if ft is not None:
        game.append(("  " + ("FREE PLAY" if ft == 0 else "FT%d" % ft), t.YELLOW))
    lines.append((3, game, None))
    for pl in spec.get("players") or []:
        nums = pl.get("n") or []
        label = "/".join("P%d" % n for n in nums) or "P?"
        if pl.get("you"):
            lines.append((0, [(label + "  ", t.COMMENT), ("YOU", t.PINK)], None))
            continue
        path = str(pl.get("path") or "").upper() or "..."
        rtt = pl.get("rtt")
        lines.append((0, [(label + "  ", t.COMMENT), (str(pl.get("nick") or "?").upper(), t.YELLOW),
                          ("#" + str(pl.get("tag") or ""), _fade(t.YELLOW, t.BG_DEEP, 0.55)),
                          ("  " + path, t.ORANGE if path == "RELAY" else t.GREEN)],
                      ("%d MS" % round(rtt) if isinstance(rtt, (int, float)) else "", ping_color(t, rtt))))
    live = spec.get("live") or {}
    conn = []
    med, worst = live.get("rtt_med"), live.get("rtt_max")
    if med is None:
        med = spec.get("rtt")
    if isinstance(med, (int, float)):
        conn += [("PING ", t.COMMENT), ("%d MS" % round(med), ping_color(t, med))]
    if isinstance(worst, (int, float)):
        conn += [("  WORST ", t.COMMENT), ("%d MS" % round(worst), ping_color(t, worst))]
    delay = spec.get("delay")
    if delay is None:
        delay = live.get("delay")
    if isinstance(delay, int):
        conn += [("  DELAY ", t.COMMENT), ("%d" % delay, t.FG)]
    if conn:
        lines.append((2, conn, None))
    if live.get("frames"):
        row = []
        if live.get("rollbacks") is not None:
            row += [("ROLLBACKS ", t.COMMENT), ("%d" % live["rollbacks"], t.FG), ("  ", t.FG)]
        row += [("WAITS ", t.COMMENT), ("%d" % (live.get("waits") or 0), t.FG)]
        worst_wait = live.get("worst_ms") or 0
        row += [("  LONGEST ", t.COMMENT),
                ("%d MS" % round(worst_wait), t.RED if worst_wait > 100 else t.YELLOW if worst_wait > 20 else t.GREEN)]
        if live.get("synced"):
            row += [("  IN STEP ", t.COMMENT), ("+%d" % live["synced"], t.CYAN)]    # (a sincronia de tempo)
        lines.append((1, row, None))
    for w in spec.get("warn") or []:
        lines.append((0, [(str(w).upper(), t.ORANGE)], None))
    return lines


def draw_match(pg, t, surface, spec, bottom, now=0.0):
    """O quadro da partida em surface, terminando em bottom (o alto do menu
    da OSD): so as linhas que cabem (match_lines), o que nao cabe na largura
    corre. Devolve o alto do quadro, ou None sem lugar nem para o basico."""
    import tiny
    W, H = surface.get_size()
    safe_x, safe_y = min(t.SAFE_X, W // 20), min(t.SAFE_Y, H // 24)
    lines = match_lines(t, spec)
    row = 8
    room = bottom - safe_y
    keep = sorted({pri for pri, _, _ in lines})
    while lines and len(lines) * row + 6 > room:
        worst = max(pri for pri, _, _ in lines)
        if worst == 0:
            break
        lines = [ln for ln in lines if ln[0] != worst]
    del keep
    height = len(lines) * row + 6
    if height > room or not lines:
        return None
    x0, width = safe_x, W - 2 * safe_x
    y0 = bottom - height
    box = pg.Rect(x0, y0, width, height)
    pg.draw.rect(surface, t.BG_DEEP + (232,), box)
    pg.draw.rect(surface, t.PURPLE + (255,), box, 1)
    tx, aw = x0 + 6, width - 12
    for i, (_, parts, right) in enumerate(lines):
        y = y0 + 4 + i * row
        side = ""
        if right and right[0]:
            side = right[0]
            tiny.text(surface, side, right[1], x0 + width - 6, y, right=True)
        avail = aw - (tiny.width(side) + 8 if side else 0)
        total = sum(tiny.width(text) for text, _ in parts)
        img = pg.Surface((max(1, total + 1), 7), pg.SRCALPHA)
        x = 0
        for text, color in parts:
            tiny.text(img, text, color, x, 0)
            x += tiny.width(text)
        surface.set_clip(pg.Rect(tx, y, max(0, avail), 7))
        surface.blit(img, (tx - scroll_offset(total - avail, now), y))
        surface.set_clip(None)
    return y0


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


def join_state(notice_id, duel, nick, tag, game, fill=0.0, since=None, held=None, head=None):
    """O aviso de party (ou de duelo) num favorito, com a linha de START em
    fill. held: a hora (time.time) em que o START foi apertado: quem desenha
    enche a linha por ela a cada quadro (lisa, sem esperar o proximo estado).
    head: outro titulo (o chamado de alguem do lobby: WANTS TO PLAY WITH YOU)."""
    return {"kind": "join", "id": notice_id,
            "head": head or ("DUEL IN A FAVOURITE" if duel else "PARTY IN A FAVOURITE"),
            "nick": nick, "tag": tag, "game": game, "fill": max(0.0, min(1.0, fill)),
            "since": time.time() if since is None else since, "held": held}


def local_state(party_id, net, name, game, fill=0.0, since=None, held=None, why=None):
    """O aviso de uma party (net) ou de um link de outro gabinete da rede
    local. why: o motivo de nao dar para entrar (OTHER ORIENTATION, FULL...):
    sem ele, HOLD START TO JOIN e a linha que enche."""
    return {"kind": "local", "id": party_id, "head": "LOCAL PARTY" if net else "LOCAL LINK",
            "nick": name, "tag": "", "game": game, "fill": 0.0 if why else max(0.0, min(1.0, fill)),
            "since": time.time() if since is None else since, "held": None if why else held, "why": why}


# Os toasts do frontend que vem na barra (Frontend.say): o texto do say ->
# (o icone, o titulo, a linha de baixo).
NOTES = {
    "SONAR ON": ("sonar", "SONAR ON", "PARTIES IN YOUR FAVOURITES SHOW UP HERE"),
    "SONAR OFF": ("sonar_off", "SONAR OFF", "TAB > SONAR TURNS IT BACK ON"),
    "TIME IS UP - INSERT COIN": ("coin", "TIME IS UP", "INSERT COIN"),
}
NOTE_SECONDS = 3.0          # o minimo na tela (o toast era de 1,6 a 3 s: a barra se le mais devagar)


def note_of(text):
    """A barra de um texto de NOTES (com titulo e icone proprios), ou None."""
    n = NOTES.get(text)
    return {"kind": "note", "icon": n[0], "head": n[1], "text": n[2]} if n else None


def toast_of(text):
    """A barra de um say: a de NOTES, ou o toast (o balao e so o texto)."""
    return note_of(text) or {"kind": "note", "icon": "toast", "head": "", "text": str(text)}


def warn_of(text):
    """A barra de um aviso do Matchmaker (warn: a party fechou, faltou a ROM...)."""
    return {"kind": "note", "icon": "warn", "head": "", "text": str(text)}


# ── A vaga das notificacoes: a fila ──
# Um item e [o aviso, os segundos, desde quando esta na tela (None: esperando),
# de onde veio]. Um aviso novo da mesma familia (o toast, o SONAR ON/OFF...)
# toma o lugar do que ja estava na fila, mesmo o da tela (como o toast fazia);
# os outros esperam a vez.
def _family(spec):
    return str(spec.get("icon") or spec.get("kind") or "").replace("_off", "")


def slot_push(queue, spec, seconds, origin=None):
    item = [spec, seconds, None, origin]
    for i, old in enumerate(queue):
        if _family(old[0]) == _family(spec):
            queue[i] = item
            return item
    queue.append(item)
    return item


def slot_head(queue, now):
    """O item da vez (o que esta na tela ou o proximo), tirando os que acabaram."""
    while queue and queue[0][2] is not None and now - queue[0][2] >= queue[0][1]:
        queue.pop(0)
    return queue[0] if queue else None


def line_room(W, H, t):
    """A largura do texto na barra (o quadro inteiro, sem a barra baixa)."""
    return W - 2 * min(t.SAFE_X, W // 20) - 36


def hold_seconds(seconds, travel):
    """O tempo de um aviso cujo texto passa travel px da barra: o bastante
    para ele correr ate o fim (parado, correndo, parado)."""
    return seconds if travel <= 0 else max(seconds, 2 * SCROLL_HOLD + travel / SCROLL_SPEED)


# Os icones do toast e do aviso, em pixel (o do aviso e o do OSD, config/fliperos-osd).
TOAST_ICON = (".###########.", "#############", "#############", "###.##.##.###", "#############",
              "#############", ".###########.", "...###.......", "...##........", "...#.........")
MINI_TOAST = (".#####.", "#######", "#.#.#.#", "#######", ".#####.", ".##....", ".#.....")
WARN_ICON = (".......OO.......", ".......OO.......", "......OOOO......", "......OFFO......",
             ".....OOFFOO.....", ".....OOFFOO.....", "....OOOFFOOO....", "....OOOFFOOO....",
             "...OOOOFFOOOO...", "...OOOOOOOOOO...", "..OOOOOFFOOOOO..", "..OOOOOFFOOOOO..",
             ".OOOOOOOOOOOOOO.", ".OOOOOOOOOOOOOO.")
MINI_WARN = ("...OO...", "...OO...", "..OFFO..", "..OFFO..", ".OOFFOO.", ".OOOOOO.", "OOOFFOOO", "OOOOOOOO")


def pixels(surface, rows, cx, cy, colors):
    """Um icone de pixel (rows) com o centro em (cx, cy)."""
    ox, oy = cx - len(rows[0]) // 2, cy - len(rows) // 2
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != ".":
                surface.fill(colors[c] + (255,), (ox + i, oy + j, 1, 1))


def update_state(need, since=None):
    """O aviso do update N no jogo: o Matchmaker atualiza quando o jogo fechar."""
    return {"kind": "update", "head": "FliperOS UPDATE %d IS OUT" % need, "need": need,
            "text": "UPDATES WHEN THE GAME CLOSES",
            "since": time.time() if since is None else since, "show": UPDATE_SHOW}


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
    if spec.get("kind") in ("wait", "update"):
        now = time.time() if now is None else now
        default = WAIT_SHOW if spec.get("kind") == "wait" else UPDATE_SHOW
        return now - float(spec.get("since") or 0) < float(spec.get("show") or default)
    return spec.get("kind") in ("join", "local")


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
    update = spec.get("kind") == "update"
    note = spec.get("kind") == "note"
    icon = spec.get("icon")
    bar = pg.Rect(round(cx), y0, right - round(cx), height)
    pg.draw.rect(surface, t.BG_DEEP + (232,), bar)
    pg.draw.rect(surface, t.PURPLE + (255,), bar, 1)
    tx = round(cx + rx) + (4 if small else 6)
    aw = right - 6 - tx
    if wait:
        since = float(spec.get("since") or 0)
        side = clock((time.time() if wall is None else wall) - since) if since else ""
    elif update:
        side = "AFTER THIS GAME"
    elif note:
        side = ""
    else:
        fill = fill_of(spec, wall)
        side = "JOINING..." if fill >= 1 else "HOLD START TO JOIN"
    why = str(spec.get("why") or "") if not note else ""
    if why:
        fill, side = 0.0, why
    head = str(spec.get("head") or "")
    accent = t.GREEN if wait else t.ORANGE if update else t.YELLOW
    if note:
        accent = t.GREEN if icon == "sonar" else t.COMMENT if icon == "sonar_off" else t.ORANGE
    surface.set_clip(pg.Rect(tx, y0 + 1, max(0, aw), height - 2))
    tiny.text(surface, tiny.fit(head, max(0, aw - tiny.width(side) - 8)), accent, tx, y0 + (2 if small else 4))
    tiny.text(surface, side, t.FG, right - 6, y0 + (2 if small else 4), right=True)
    # Embaixo: o jogo e as vagas (a espera) ou quem abriu e o jogo (o aviso).
    if wait:
        parts = [(str(spec.get("game") or ""), t.CYAN), ("  " + str(spec.get("places") or ""), t.GREEN)]
    elif update or note:
        parts = [(str(spec.get("text") or ""), t.FG)]
    else:
        nick = str(spec.get("nick") or "").upper()
        tag = str(spec.get("tag") or "")
        parts = [(nick, t.YELLOW), ("#" + tag if tag else "", _fade(t.YELLOW, t.BG_DEEP, 0.55)),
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
    # parado, e volta. Sem titulo (o toast, o aviso), a linha fica no meio.
    ly = (height - line.get_height()) // 2 if note and not head else (8 if small else 12)
    surface.blit(line, (tx - scroll_offset(line.get_width() - aw, now), y0 + ly))
    if not wait and not update and not note and not why:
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
        if wait or (note and icon == "sonar"):
            color = t.GREEN if behind < 40 else RADAR[2]
        elif note and icon == "sonar_off":
            color = t.COMMENT
        elif note and icon == "toast":
            color = ring_color(t, behind)
        elif update or note:
            color = t.ORANGE if behind < 40 else _fade(t.ORANGE, t.BG_DEEP, 0.4)
        else:
            color = ring_color(t, behind)
        surface.fill(color + (255,), (px, py, 1, 1))
    if wait or (note and icon == "sonar"):
        radar(pg, surface, round(cx), round(cy), 5 if small else 8, now * 2 * math.pi / RADAR_PERIOD)
    elif note and icon == "sonar_off":
        radar(pg, surface, round(cx), round(cy), 5 if small else 8, 0.0)     # (parado: nenhum ponto aceso)
    elif note and icon == "toast":
        pixels(surface, MINI_TOAST if small else TOAST_ICON, round(cx), round(cy), {"#": t.PINK})
    elif note and icon == "warn":
        pixels(surface, MINI_WARN if small else WARN_ICON, round(cx), round(cy), {"O": t.ORANGE, "F": t.FG})
    elif note:
        coin(pg, surface, round(cx), round(cy), t.YELLOW, t.BG_DEEP)
    elif update:
        update_arrow(pg, surface, round(cx), round(cy), 3 if small else 5, t.ORANGE)
    elif spec.get("kind") == "local":
        swing = (0, 1, 0, -1)[int(now * 6) % 4]
        bell(pg, surface, round(cx) + swing, round(cy), t.YELLOW, t.BG_DEEP)
    elif star is not None:
        s = star if not small else pg.transform.scale(star, (8, 8))
        surface.blit(s, (round(cx) - s.get_width() // 2, round(cy) - s.get_height() // 2))
    return height


def coin(pg, surface, cx, cy, color, back):
    """A ficha de 13x13 com o centro em (cx, cy): a borda, o aro e a fenda."""
    pg.draw.circle(surface, color + (255,), (cx, cy), 6)
    pg.draw.circle(surface, _fade(color, back, 0.45) + (255,), (cx, cy), 4)
    pg.draw.circle(surface, color + (255,), (cx, cy), 3)
    surface.fill(_fade(color, back, 0.45) + (255,), (cx, cy - 2, 1, 5))


def bell(pg, surface, cx, cy, color, back):
    """O sininho de 12x12 com o centro em (cx, cy) (o do aviso do frontend)."""
    c = color + (255,)
    pg.draw.rect(surface, c, (cx - 1, cy - 6, 2, 2))
    pg.draw.polygon(surface, c, [(cx - 3, cy - 4), (cx + 2, cy - 4), (cx + 4, cy + 1), (cx + 5, cy + 3),
                                 (cx - 6, cy + 3), (cx - 5, cy + 1)])
    pg.draw.rect(surface, c, (cx - 2, cy + 4, 3, 2))
    pg.draw.line(surface, back + (255,), (cx - 2, cy - 3), (cx - 3, cy + 1))


def update_arrow(pg, surface, cx, cy, r, color):
    """A seta para baixo do update, de pixel: a haste e a ponta, numa base."""
    surface.fill(color + (255,), (cx - 1, cy - r, 2, r))
    for i in range(r):
        surface.fill(color + (255,), (cx - r + i, cy + i - 1, 2 * (r - i), 1))
    surface.fill(color + (255,), (cx - r, cy + r, 2 * r, 1))
