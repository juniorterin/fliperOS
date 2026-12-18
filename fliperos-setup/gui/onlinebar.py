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
BAR_FADE = 24               # o degrade do fim da barra (draw, bar_box)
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
# O estado da conexao que o proprio emulador escreve quando ele muda
# ({"state": "ok" | "interrupted" | "resumed", "at": segundos}): o OSD o le a
# cada segundo, mais novo que o quadro do Matchmaker. Sem o arquivo (um
# emulador que nao o escreve), o quadro nao diz nada da conexao.
NET = "fliperos-net-state.json"
NET_STATES = ("ok", "interrupted", "resumed")


def write_match(spec, folder=None):
    """O estado da partida (match_state), trocado de uma vez."""
    return _write_json(os.path.join(folder or runtime(), MATCH), spec)


def _write_json(path, data):
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def clear_match(folder=None):
    for name in (MATCH, NET):
        try:
            os.unlink(os.path.join(folder or runtime(), name))
        except OSError:
            pass


def write_net(state, folder=None):
    """O estado da conexao (NET_STATES), para o quadro da partida."""
    if state not in NET_STATES:
        return False
    return _write_json(os.path.join(folder or runtime(), NET), {"state": state, "at": time.time()})


def match_state(game, ft, players, mode, delay=None, rtt=None, live=None, warn=(), score=None, net=None):
    """A partida: o jogo, o FT (None sem duelo, 0 o jogo livre), os
    jogadores ([{"n": [2], "you": True, "nick", "conn"} ou {"n", "nick",
    "tag", "path", "rtt", "conn"}]; conn "cable" ou "wifi"), o modo
    (ROLLBACK, LOCKSTEP, NET PLAY), o atraso de entrada, o ping do tunel, o
    do jogo e as voltas (live: felink.net_summary), os avisos, o placar do
    duelo ([lutas do lado 1, do lado 2]) e o estado da conexao (NET_STATES,
    None sem saber)."""
    return {"kind": "match", "game": game, "ft": ft, "players": list(players), "mode": mode, "delay": delay,
            "rtt": rtt, "live": live, "warn": list(warn), "score": list(score) if score else None, "net": net,
            "at": time.time()}


def ping_color(t, ms):
    if ms is None:
        return t.COMMENT
    return t.GREEN if ms < 60 else t.YELLOW if ms < 120 else t.RED


def ping_level(ms):
    """As barrinhas do ping, de 0 (sem medida) a 4: as faixas do Matchmaker
    (mmview.ping_level)."""
    if not isinstance(ms, (int, float)):
        return 0
    return 4 if ms <= 40 else 3 if ms <= 80 else 2 if ms <= 130 else 1


def player_label(p):
    return "/".join("P%d" % n for n in p.get("n") or []) or "P?"


def ft_label(spec):
    ft = spec.get("ft")
    if ft is None:
        return ""
    return "FREE PLAY" if ft == 0 else "FT%d" % ft


def net_status(t, spec, now):
    """(texto, cor) do estado da conexao, ou None sem saber. Interrompida pisca."""
    net = spec.get("net")
    if net == "interrupted":
        return "CONNECTION INTERRUPTED", t.ORANGE if int(now * 3) % 2 == 0 else _fade(t.ORANGE, t.BG_DEEP, 0.5)
    if net == "resumed":
        return "CONNECTION BACK", t.CYAN
    if net == "ok":
        return "LINK OK", t.GREEN
    return None


def stats_parts(t, spec):
    """Os numeros da rede, do rodape: [(texto, cor)]."""
    live = spec.get("live") or {}
    out = []
    med = live.get("rtt_med")
    if med is None:
        med = spec.get("rtt")
    if isinstance(med, (int, float)):
        out += [("PING ", t.COMMENT), ("%d" % round(med), ping_color(t, med))]
    worst = live.get("rtt_max")
    if isinstance(worst, (int, float)):
        out += [("  WORST ", t.COMMENT), ("%d" % round(worst), ping_color(t, worst))]
    delay = spec.get("delay")
    if delay is None:
        delay = live.get("delay")
    if isinstance(delay, int):
        out += [("  DELAY ", t.COMMENT), ("%d" % delay, t.FG)]
    if live.get("frames"):
        if live.get("rollbacks") is not None:
            out += [("  ROLLBACKS ", t.COMMENT), ("%d" % live["rollbacks"], t.FG)]
        wait = live.get("worst_ms") or 0
        out += [("  LONGEST ", t.COMMENT),
                ("%d MS" % round(wait), t.RED if wait > 100 else t.YELLOW if wait > 20 else t.GREEN)]
        if live.get("synced"):
            out += [("  IN STEP ", t.COMMENT), ("+%d" % live["synced"], t.CYAN)]    # (a sincronia de tempo)
    return [(s.lstrip() if i == 0 else s, c) for i, (s, c) in enumerate(out)]


ICONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons", "matchmaker")
_images, _fonts = {}, {}


def _icon(pg, name):
    if name not in _images:
        try:
            _images[name] = pg.image.load(os.path.join(ICONS, name + ".png"))
        except Exception:
            _images[name] = None
    return _images[name]


def _font8(pg, t):
    if "f" not in _fonts:
        if not pg.font.get_init():
            pg.font.init()
        _fonts["f"] = pg.font.Font(t.FONT_FILE, 8)
    return _fonts["f"]


def _big(pg, t, surface, s, color, x, y, center=False):
    """A letra do menu (8 px), com a sombra de 1 px."""
    import tiny
    f = _font8(pg, t)
    s = tiny.upper(s)
    img = f.render(s, False, color)
    if center:
        x -= img.get_width() // 2
    surface.blit(f.render(s, False, (0x06, 0x06, 0x0A)), (x + 1, y + 1))
    surface.blit(img, (x, y))
    return img.get_width()


def _run(pg, surface, parts, x, y, w, now, right=False):
    """Uma linha da fonte pequena em w px; a que nao cabe corre."""
    import tiny
    w = max(0, w)
    total = sum(tiny.width(s) for s, _ in parts)
    if total <= w:
        cx = x + w - total if right else x
        for s, c in parts:
            cx += tiny.text(surface, s, c, cx, y)
        return
    img = pg.Surface((max(1, total + 1), 7), pg.SRCALPHA)
    cx = 0
    for s, c in parts:
        cx += tiny.text(img, s, c, cx, 0)
    surface.set_clip(pg.Rect(x, y, w, 7))
    surface.blit(img, (x - scroll_offset(total - w, now), y))
    surface.set_clip(None)


def _bars(t, surface, x, y, ms):
    level, color = ping_level(ms), ping_color(t, ms)
    for i in range(4):
        h = 3 + i
        surface.fill(color if i < level else t.LINE, (x + i * 3, y + 7 - h, 2, h))
    return 11


def _frame(pg, t, surface, rect):
    """A caixa da OSD com os cantos cortados."""
    x, y, w, h = rect
    edge = t.PURPLE
    pg.draw.rect(surface, t.BG_DEEP + (236,), (x + 1, y + 1, w - 2, h - 2))
    pg.draw.line(surface, edge, (x + 2, y), (x + w - 3, y))
    pg.draw.line(surface, edge, (x + 2, y + h - 1), (x + w - 3, y + h - 1))
    pg.draw.line(surface, edge, (x, y + 2), (x, y + h - 3))
    pg.draw.line(surface, edge, (x + w - 1, y + 2), (x + w - 1, y + h - 3))
    for cx, cy in ((x + 1, y + 1), (x + w - 2, y + 1), (x + 1, y + h - 2), (x + w - 2, y + h - 2)):
        surface.fill(edge, (cx, cy, 1, 1))


def _card(pg, t, surface, p, x, y, w, h, now):
    """O cartao de um jogador: P1 e o nick em cima; embaixo o cabo ou o Wi-Fi,
    as barrinhas, o ping e o caminho (o seu: YOU)."""
    import tiny
    you = p.get("you")
    edge = t.PINK if you else t.CYAN
    pg.draw.rect(surface, _fade(edge, t.BG_DEEP, 0.16), (x, y, w, h))
    pg.draw.rect(surface, _fade(edge, t.BG_DEEP, 0.55), (x, y, w, h), 1)
    surface.fill(edge, (x, y, 2, h))
    lab = player_label(p)
    tiny.text(surface, lab, _fade(edge, t.BG_DEEP, 0.7), x + 5, y + 3)
    nick = str(p.get("nick") or ("YOU" if you else "?"))
    color = t.PINK if you else t.YELLOW
    lx = x + 5 + tiny.width(lab) + 4
    if h >= 20 and _font8(pg, t).size(tiny.upper(nick))[0] <= x + w - lx - 4:
        _big(pg, t, surface, nick, color, lx, y + 2)
    else:
        _run(pg, surface, [(nick, color)], lx, y + 3, x + w - lx - 4, now)
    if h < 20:
        return
    ly = y + h - 11
    ix = x + 5
    img = _icon(pg, "wifi_10" if p.get("conn") == "wifi" else "cable_10") if p.get("conn") else None
    if img is not None:
        surface.blit(img, (ix, ly))
        ix += img.get_width() + 3
    if you:
        tiny.text(surface, "YOU", t.PINK, ix, ly + 3)
        return
    ms = p.get("rtt")
    ix += _bars(t, surface, ix, ly + 2, ms) + 2
    if isinstance(ms, (int, float)):
        ix += tiny.text(surface, "%d MS" % round(ms), ping_color(t, ms), ix, ly + 3) + 4
    path = str(p.get("path") or "").upper()
    if path and ix + tiny.width(path) < x + w - 3:
        tiny.text(surface, path, _fade(t.GREEN, t.BG_DEEP, 0.35), ix, ly + 3)


# Os degraus do quadro quando falta lugar (o primeiro que cabe): (cabecalho,
# rodape, avisos, alto do cartao). Os cartoes ficam sempre.
MATCH_STEPS = ((True, True, True, 26), (True, True, False, 26), (True, False, False, 22), (False, False, False, 20),
               (False, False, False, 12))


def match_layout(spec, room):
    """O degrau do quadro que cabe em room px de alto: (cabecalho, rodape,
    avisos, alto do cartao, alto do quadro), ou None."""
    players = spec.get("players") or []
    rows = 1 if len(players) <= 2 else (len(players) + 1) // 2
    warns = len(spec.get("warn") or [])
    for head, foot, warn, card in MATCH_STEPS:
        if warn and not warns:
            continue
        height = (12 if head else 4) + rows * (card + 2) + (9 if foot else 2) + (warns * 8 if warn else 0)
        if height <= room:
            return head, foot, warn, card, height
    return None


def draw_match(pg, t, surface, spec, bottom, now=0.0):
    """O quadro da partida em surface, terminando em bottom (o alto do menu
    da OSD): um cartao por jogador (o duelo: os dois lado a lado, com as
    luvas, o placar e o FT no meio; a party: dois por linha), o jogo e o modo
    em cima, o estado da conexao e os numeros da rede embaixo. Faltando
    lugar, saem os avisos, o rodape, o cabecalho (match_layout). O que nao
    cabe na largura corre. Devolve o alto do quadro, ou None sem lugar."""
    import tiny
    W, H = surface.get_size()
    safe_x, safe_y = min(t.SAFE_X, W // 20), min(t.SAFE_Y, H // 24)
    fit = match_layout(spec, bottom - safe_y)
    if fit is None:
        return None
    head, foot, warn, card_h, height = fit
    x0, width = safe_x, W - 2 * safe_x
    y0 = bottom - height
    _frame(pg, t, surface, (x0, y0, width, height))
    players = spec.get("players") or []
    if head:
        chip = str(spec.get("mode") or "")
        if isinstance(spec.get("delay"), int):
            chip += " D%d" % spec["delay"]
        cw = tiny.width(chip) + 6 if chip else 0
        if chip:
            surface.fill(t.CYAN, (x0 + width - 4 - cw, y0 + 3, cw, 7))
            tiny.text(surface, chip, t.BG_DEEP, x0 + width - 1 - cw, y0 + 4)
        _run(pg, surface, [(str(spec.get("game") or ""), t.FG)], x0 + 5, y0 + 4, width - cw - 14, now)
    cy = y0 + (12 if head else 4)
    if len(players) <= 2:
        mid = 46 if width >= 260 else 34
        cwid = (width - 8 - mid) // 2
        for i, p in enumerate(players):
            _card(pg, t, surface, p, x0 + 4 + i * (cwid + mid), cy, cwid, card_h, now)
        # O meio: as luvas, o placar (ou VS) e o FT.
        mx = x0 + 4 + cwid + mid // 2
        gloves = _icon(pg, "gloves_14") if card_h >= 20 else None
        top = cy - 1
        if gloves is not None:
            surface.blit(gloves, (mx - gloves.get_width() // 2, top))
            top += 14
        score = spec.get("score")
        _big(pg, t, surface, "%d-%d" % tuple(score[:2]) if score else "VS", t.YELLOW, mx + 1,
             top if gloves is not None else cy + max(0, (card_h - 8) // 2), center=True)
        ft = ft_label(spec)
        if ft and card_h >= 26 and tiny.width(ft) <= mid:
            tiny.centered(surface, ft, _fade(t.YELLOW, t.BG_DEEP, 0.7), mx + 1, top + 9)
    else:
        cwid = (width - 10) // 2
        for i, p in enumerate(players):
            _card(pg, t, surface, p, x0 + 4 + (i % 2) * (cwid + 2), cy + (i // 2) * (card_h + 2), cwid, card_h,
                  now)
    y = y0 + height - (9 if foot else 2) - (len(spec.get("warn") or []) * 8 if warn else 0)
    if foot:
        fy = y + 1
        x = x0 + 5
        status = net_status(t, spec, now)
        if status:
            text, color = status
            surface.fill(color, (x + 1, fy, 3, 5))
            surface.fill(color, (x, fy + 1, 5, 3))
            x += 7 + tiny.text(surface, text, color, x + 7, fy) + 6
        _run(pg, surface, stats_parts(t, spec), x, fy, x0 + width - 5 - x, now, right=True)
        y += 9
    if warn:
        for w in spec.get("warn") or []:
            _run(pg, surface, [(str(w), t.ORANGE)], x0 + 5, y, width - 10, now)
            y += 8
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


def bar_fade(t, width):
    """O degrade do fim das barras de notificacao, em qualquer tela (no tubo
    tambem): a barra acaba depois do texto. Num quadro pequeno, a metade."""
    return BAR_FADE if width >= 200 else BAR_FADE // 2


def bar_box(pg, t, surface, rect, fade, alpha=255):
    """O corpo de uma barra de notificacao (o fundo e a moldura roxa) em rect;
    com fade, os ultimos fade pixels sao o degrade: o fundo e as linhas de
    cima e de baixo sumindo juntos, sem a linha da direita."""
    rect = pg.Rect(rect)
    if not fade or rect.width <= fade + 2:
        surface.fill(t.BG_DEEP + (alpha,), rect)
        pg.draw.rect(surface, t.PURPLE + (255,), rect, 1)
        return
    body = pg.Rect(rect.x, rect.y, rect.width - fade, rect.height)
    surface.fill(t.BG_DEEP + (alpha,), body)
    for i in range(fade):
        k = 1 - (i + 1) / (fade + 1)
        x = body.right + i
        surface.fill(t.BG_DEEP + (round(alpha * k),), (x, rect.y + 1, 1, rect.height - 2))
        surface.fill(t.PURPLE + (round(255 * k),), (x, rect.y, 1, 1))
        surface.fill(t.PURPLE + (round(255 * k),), (x, rect.bottom - 1, 1, 1))
    surface.fill(t.PURPLE + (255,), (body.x, body.y, body.width, 1))
    surface.fill(t.PURPLE + (255,), (body.x, body.bottom - 1, body.width, 1))
    surface.fill(t.PURPLE + (255,), (body.x, body.y, 1, body.height))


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
    tx = round(cx + rx) + (4 if small else 6)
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
    # A barra acaba depois do texto, no degrade (bar_box); o texto que nao
    # cabe corre nela toda.
    fade = bar_fade(t, W)
    if fade:
        need = max(line.get_width() if imgs else 0,
                   tiny.width(head) + (8 + tiny.width(side) if side else 0))
        right = min(right, tx + need + 6 + fade)
    aw = right - 6 - tx - fade
    bar_box(pg, t, surface, pg.Rect(round(cx), y0, right - round(cx), height), fade, 232)
    surface.set_clip(pg.Rect(tx, y0 + 1, max(0, aw + fade), height - 2))
    tiny.text(surface, tiny.fit(head, max(0, aw - tiny.width(side) - 8)), accent, tx, y0 + (2 if small else 4))
    tiny.text(surface, side, t.FG, tx + aw, y0 + (2 if small else 4), right=True)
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
