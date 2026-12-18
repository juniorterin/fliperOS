# Os controles do frontend do FliperOS: o painel (o mapa do Setup >
# Joysticks > Button mapping, /etc/fliperos/buttons.map) e o teclado. Cada
# comando do painel e cada tecla fazem a funcao que o Tab > Frontend options >
# Frontend controls deu a eles (frontend.json controls; sem nada, a de sempre:
# o botao 1 escolhe, o 2 volta...). Tudo vira acoes, com o nome da funcao:
# up, down, left, right, b1 a b6, start, tab; e coin (a ficha, sempre ela),
# esc e delete, e as letras e o apagar quando ha texto sendo digitado.
#
# O mapa tem uma linha por comando: "JOGADOR COMANDO INDICE ELEMENTO NOME",
# com o elemento como o SDL o ve: bN (botao), hN.D (direcional digital,
# D = 1 cima, 2 direita, 4 baixo, 8 esquerda), +aN / -aN (um eixo) ou k:NOME
# (a tecla do MAME de um encoder que se diz teclado). Sem o mapa, um controle
# comum: o direcional, o analogico e os botoes 0 a 5.

import os
import time

try:
    import fehaptic
except ImportError:
    fehaptic = None

MAP =os.environ.get("FLIPEROS_BUTTONS_MAP", "/etc/fliperos/buttons.map")
CONTROLS = ("up", "down", "left", "right", "b1", "b2", "b3", "b4", "b5", "b6", "start", "coin")
# As funcoes do frontend, na ordem da tela do Frontend controls. O nome e a
# acao (b1 escolhe, b2 volta, b3/b6 pagina, b4 favorito, b5 filtros, start o
# modo, tab as opcoes); cada uma tem um comando do painel e uma tecla, ou nada.
FUNCTIONS = ("up", "down", "left", "right", "b1", "b2", "b3", "b6", "b4", "b5", "start", "tab")
# Os comandos do painel que uma funcao pode ter: a ficha fica com as fichas
# do modo comercial.
PAD = CONTROLS[:-1]
# As teclas do MAME de um encoder que se diz teclado, sem k: no mapa: o
# painel e elas (como sempre foi), e nao o teclado.
MAME_KEYS = {"LCONTROL": "b1", "LALT": "b2", "SPACE": "b3", "LSHIFT": "b4", "Z": "b5", "X": "b6",
             "1": "start", "5": "coin"}
# Os nomes do MAME que o pygame chama de outro jeito.
KEY_ALIAS = {"LCONTROL": "left ctrl", "RCONTROL": "right ctrl", "LALT": "left alt", "RALT": "right alt",
             "LSHIFT": "left shift", "RSHIFT": "right shift", "ENTER": "return", "ESC": "escape",
             "DEL": "delete", "INSERT": "insert", "PGUP": "page up", "PGDN": "page down",
             "BACKSPACE": "backspace", "ENTER_PAD": "enter"}
AXIS_ON = 0.55
# O microswitch de um direcional de fliperama repica ao fechar e ao abrir: o
# contato solta e volta em poucos milissegundos, e cada volta seria mais um
# item (apertar pulava dois, soltar pulava mais um). Uma soltura so vale
# depois desse tempo sem o contato voltar, como no fliperos-padkeys do menu.
DEBOUNCE = 0.06


# O joypad (o tipo "pad" do Button mapping) tem a coluna dele no Frontend
# controls: cada funcao vai num papel do joypad, e nao num botao do painel. Os
# papeis: o aceitar e o voltar (os botoes da interface do Button mapping; sem
# eles, o de sul e o de leste), os quatro botoes pela posicao, os ombros, os
# gatilhos, Start, Select e o direcional. No mapa os botoes do joypad estao
# nos comandos do RetroPad (o 4 e o de sul, o 5 o de leste...): JOY_ROLES os
# traduz, e as linhas do joypad viram "j:PAPEL".
JOY = ("up", "down", "left", "right", "accept", "cancel", "south", "east", "west", "north", "l1", "r1", "l2",
       "r2", "start", "select")
JOY_ROLES = {"up": "up", "down": "down", "left": "left", "right": "right", "b4": "south", "b5": "east",
             "b1": "west", "b2": "north", "b3": "l1", "b6": "r1", "b7": "l2", "b8": "r2", "start": "start",
             "coin": "select"}
JOY_NAMES = {"accept": "ACCEPT", "cancel": "BACK", "l1": "L1", "r1": "R1", "l2": "L2", "r2": "R2"}
# A funcao de cada papel de sempre: o aceitar escolhe e o voltar volta, os
# ombros paginam, o de norte e o favorito, o de oeste o filtro, Start o modo e
# Select as opcoes do jogo.
JOY_DEFAULT = {"up": "up", "down": "down", "left": "left", "right": "right", "b1": "accept", "b2": "cancel",
               "b3": "l1", "b6": "r1", "b4": "north", "b5": "west", "start": "start", "tab": "select"}
MAP_CONTROLS = CONTROLS + ("b7", "b8")


def read_lines(path=MAP):
    try:
        with open(path, encoding="utf-8") as f:
            return [line.split() for line in f]
    except OSError:
        return []


def read_map(path=MAP):
    """[(controle, indice do joystick, elemento)] de todos os jogadores. O
    painel com os comandos dele; o joypad com "j:PAPEL" (JOY_ROLES) e o
    aceitar e o voltar dele ("j:accept", "j:cancel": os escolhidos no Button
    mapping ou o de sul e o de leste), estes primeiro: apertando o botao
    verde, o Frontend controls pega o "aceitar", e nao a posicao dele. O
    Select do joypad e tambem a ficha."""
    rows, pads, lines = [], set(), read_lines(path)
    for parts in lines:
        if len(parts) >= 4 and parts[1] == "kind" and parts[3] == "pad":
            pads.add(parts[0])
    ui = {}
    for parts in lines:
        if len(parts) < 4 or not parts[2].isdigit():
            continue
        if parts[0] in pads:
            if parts[1] in ("accept", "cancel"):
                ui.setdefault(parts[0], {})[parts[1]] = (int(parts[2]), parts[3])
            elif parts[1] in ("b4", "b5"):
                ui.setdefault(parts[0], {}).setdefault("south" if parts[1] == "b4" else "east",
                                                       (int(parts[2]), parts[3]))
    for player, found in sorted(ui.items()):
        for role, fallback in (("accept", "south"), ("cancel", "east")):
            bind = found.get(role) or found.get(fallback)
            if bind:
                rows.append(("j:" + role, bind[0], bind[1]))
    for parts in lines:
        if len(parts) < 4 or parts[1] not in MAP_CONTROLS or not parts[2].isdigit():
            continue
        if parts[0] in pads:
            rows.append(("j:" + JOY_ROLES[parts[1]], int(parts[2]), parts[3]))
            if parts[1] == "coin":
                rows.append(("coin", int(parts[2]), parts[3]))
        elif parts[1] in CONTROLS:
            rows.append((parts[1], int(parts[2]), parts[3]))
    return rows


# Os comandos que um atalho do jogo (EXIT GAME, EMULATOR MENU) pode ter: os
# do painel e, num joypad, os gatilhos, os cliques dos analogicos e o hotkey,
# pelos nomes do mapa (os do fliperos-buttons hotkey, que os le no jogo).
COMBO_CONTROLS = CONTROLS + ("b7", "b8", "hotkey", "l3", "r3")


def read_players(path=MAP):
    """[(jogador, comando, indice do joystick, elemento)] do mapa, com os
    nomes do mapa (sem o "j:PAPEL" do joypad): de quem e cada comando
    segurado, para um atalho juntar os de jogadores diferentes."""
    rows = []
    for parts in read_lines(path):
        if len(parts) >= 4 and parts[0].isdigit() and parts[1] in COMBO_CONTROLS and \
                parts[2].lstrip("-").isdigit():
            rows.append((int(parts[0]), parts[1], int(parts[2]), parts[3]))
    return rows


def combo_item_ok(item):
    """Um comando de atalho gravado: "start" (de qualquer jogador) ou "2:start"."""
    if not isinstance(item, str):
        return False
    player, sep, control = item.rpartition(":")
    return control in COMBO_CONTROLS and (not sep or player.isdigit())


def combo_from(held):
    """O atalho dos comandos segurados ({(jogador, comando)}): os nomes, se
    todos sao de um jogador (vale para qualquer um, como antes); senao
    "JOGADOR:COMANDO" (P1 START + P2 START so juntos)."""
    order = {c: i for i, c in enumerate(COMBO_CONTROLS)}
    if len({p for p, _ in held}) <= 1:
        return sorted({c for _, c in held}, key=lambda c: order.get(c, 99))
    return ["%d:%s" % pc for pc in sorted(held, key=lambda pc: (pc[0], order.get(pc[1], 99)))]


def combo_names(combo):
    """Os comandos do atalho na tela: START, COIN, 1 a 8, as direcoes e, com
    o jogador, "P2 START"."""
    out = []
    for item in combo or ():
        player, sep, control = item.rpartition(":")
        name = control[1:] if control[:1] == "b" and control[1:].isdigit() else control.upper()
        out.append("P%s %s" % (player, name) if sep else name)
    return out


def interface_roles(path=MAP):
    """{"accept": papel, "cancel": papel} do primeiro joypad do mapa: o botao
    que ele escolheu no Button mapping como aceitar e voltar, pela posicao
    (o guia desenha a funcao nele); sem escolha, o de sul e o de leste."""
    lines = read_lines(path)
    pads = [p[0] for p in lines if len(p) >= 4 and p[1] == "kind" and p[3] == "pad"]
    out = {"accept": "south", "cancel": "east"}
    if not pads:
        return out
    mine = [p for p in lines if len(p) >= 4 and p[0] == pads[0]]
    for which in ("accept", "cancel"):
        element = next((p[3] for p in mine if p[1] == which), None)
        role = next((JOY_ROLES[p[1]] for p in mine if p[3] == element and p[1] in JOY_ROLES), None)
        if role:
            out[which] = role
    return out


# O desenho do controle no guia (a linha "JOGADOR visual INDICE VALOR NOME" do mapa,
# escolhida em Setup > Joysticks > Controllers / Arcade panel > Visual layout): o
# formato do painel de arcade, na chave do feview.PANEL_LAYOUTS (o guia so tem
# os botoes 1 a 6, entao o de 8 desenha o de 6), ou "pad:VIDEOGAME" (fepads.PADS).
VISUAL_PANEL = {"arcade1": "1", "arcade2": "2", "arcade2v": "2v", "arcade3": "3", "arcade4": "4",
                "arcade6": "6", "arcade8": "6"}
VISUAL_COUNTS = (("arcade1", 1), ("arcade2", 2), ("arcade3", 3), ("arcade4", 4), ("arcade6", 6), ("arcade8", 8))


def player_visual(path=None, player=1):
    """O visual do jogador no mapa ("arcade4", "pad:xbox"...); sem a linha, o do tipo
    dele (joypad: PlayStation; painel: o formato com o maior botao mapeado, 6 sem
    botao). None se o jogador nao esta no mapa."""
    mine = [p for p in read_lines(path or MAP) if len(p) >= 4 and p[0] == str(player)]
    if not mine:
        return None
    for parts in mine:
        if parts[1] == "visual" and (parts[3] in VISUAL_PANEL or parts[3].startswith("pad:")):
            return parts[3]
    if any(p[1] == "kind" and p[3] == "pad" for p in mine):
        return "pad:playstation"
    top = max([int(p[1][1:]) for p in mine if len(p[1]) == 2 and p[1][0] == "b" and p[1][1] in "12345678"] or [6])
    return next((name for name, count in VISUAL_COUNTS if count >= top), "arcade8")


def joy_name(role):
    """O papel do joypad na tela: ACCEPT, BACK, SOUTH, L1..."""
    return None if role is None else JOY_NAMES.get(role, role.upper())


DEFAULT = [("b1", -1, "b0"), ("b2", -1, "b1"), ("b3", -1, "b2"), ("b4", -1, "b3"), ("b5", -1, "b4"),
           ("b6", -1, "b5"), ("coin", -1, "b6"), ("start", -1, "b7"),
           ("up", -1, "h0.1"), ("down", -1, "h0.4"), ("left", -1, "h0.8"), ("right", -1, "h0.2"),
           ("up", -1, "-a1"), ("down", -1, "+a1"), ("left", -1, "-a0"), ("right", -1, "+a0")]
# De quanto em quanto tempo o frontend confere se o mapa mudou: um controle
# Bluetooth que chega ganha o jogador dele pelo fliperos-buttons save (o
# fliperos-controllers, pelo udev), depois do aviso do SDL.
MAP_POLL = 1.0


def map_stamp(path=None):
    """O que diz se o mapa mudou: a hora e o tamanho do arquivo (None sem ele)."""
    try:
        st = os.stat(path or MAP)
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size)


def unmapped_rows(mapped, pads):
    """As linhas de um controle comum (DEFAULT) para cada controle ligado que
    o mapa nao tem: um joypad ligado com o frontend aberto (ou nunca mapeado)
    anda nos menus como sem mapa nenhum. pads: {indice: True se e um game
    controller do SDL}; num que nao e, so o direcional digital e os botoes (o
    eixo de um volante ou de um pedal parado numa ponta seria uma direcao
    apertada para sempre). Sem mapa, o DEFAULT ja vale para todos."""
    if not mapped:
        return []
    known = {j for _, j, e in mapped if not e.startswith("k:")}
    if -1 in known:
        return []
    rows = []
    for index, gamepad in sorted(pads.items()):
        if index in known:
            continue
        rows += [(c, index, e) for c, _, e in DEFAULT if gamepad or e[0] in "bh"]
    return rows


def default_binds(pg):
    """O mapa das funcoes de sempre: {funcao: {"pad": comando do painel,
    "joy": papel do joypad, "key": tecla do pygame}}."""
    keys = {"up": pg.K_UP, "down": pg.K_DOWN, "left": pg.K_LEFT, "right": pg.K_RIGHT, "b1": pg.K_RETURN,
            "b2": pg.K_ESCAPE, "b3": pg.K_PAGEUP, "b6": pg.K_PAGEDOWN, "b4": pg.K_f, "b5": None,
            "start": pg.K_v, "tab": pg.K_TAB}
    return {f: {"pad": None if f == "tab" else f, "joy": JOY_DEFAULT[f], "key": keys[f]} for f in FUNCTIONS}


def load_binds(pg, saved):
    """O mapa gravado (frontend.json controls) por cima do de sempre. Um
    comando ou uma tecla em duas funcoes fica so na primeira."""
    binds = default_binds(pg)
    if not isinstance(saved, dict):
        return binds
    for f in FUNCTIONS:
        b = saved.get(f)
        if not isinstance(b, dict):
            continue
        if "pad" in b and (b["pad"] is None or b["pad"] in PAD):
            binds[f]["pad"] = b["pad"]
        if "joy" in b and (b["joy"] is None or b["joy"] in JOY):
            binds[f]["joy"] = b["joy"]
        if "key" in b and (b["key"] is None or (isinstance(b["key"], int) and not isinstance(b["key"], bool))):
            binds[f]["key"] = b["key"]
    for kind in ("pad", "joy", "key"):
        seen = set()
        for f in FUNCTIONS:
            if binds[f][kind] in seen:
                binds[f][kind] = None
            elif binds[f][kind] is not None:
                seen.add(binds[f][kind])
    return binds


def assign(binds, function, kind, value):
    """A funcao passa a ter value (kind "pad": o comando do painel; "key": a
    tecla). Quem o tinha fica com o que ela tinha antes: cada botao e cada
    tecla fazem uma coisa so. O mesmo de agora de novo, ou None, a deixa sem
    nada. Devolve (o novo valor, a funcao que trocou com ela ou None)."""
    old = binds[function][kind]
    if value == old:
        value = None
    other = None
    if value is not None:
        other = next((f for f in FUNCTIONS if f != function and binds[f][kind] == value), None)
        if other:
            binds[other][kind] = old
    binds[function][kind] = value
    return value, other


def pad_name(control):
    """O comando do painel na tela: BUTTON 1 a 6, START, COIN e as direcoes."""
    if control is None:
        return None
    return "BUTTON " + control[1:] if control[0] == "b" and control[1:].isdigit() else control.upper()


def key_name(pg, key):
    """A tecla na tela (RETURN, PAGE UP, LEFT CTRL)."""
    if key is None:
        return None
    try:
        return (pg.key.name(key) or "?").upper()
    except (AttributeError, TypeError, ValueError):
        return "?"


def panel_keyboard(pg, rows):
    """As teclas do painel (um encoder que se diz teclado): {tecla: comando}.
    Os k:NOME do mapa; sem nenhum, as teclas do MAME de cada botao."""
    named = [(c, e[2:]) for c, _, e in rows if e.startswith("k:")]
    if not named:
        named = [(c, n) for n, c in MAME_KEYS.items()]
    keys = {}
    for control, name in named:
        try:
            code = pg.key.key_code(KEY_ALIAS.get(name, name.lower()))
        except (AttributeError, ValueError, TypeError):
            continue
        keys.setdefault(code, control)
    return keys


def player_keyboard(pg, prows):
    """As teclas de um encoder que se diz teclado: {tecla: [(jogador,
    comando)]}. Os k:NOME do mapa; sem nenhum, as do MAME do jogador 1."""
    named = [(p, c, e[2:]) for p, c, _, e in prows if e.startswith("k:")]
    if not named:
        named = [(1, c, n) for n, c in MAME_KEYS.items()]
    keys = {}
    for player, control, name in named:
        try:
            code = pg.key.key_code(KEY_ALIAS.get(name, name.lower()))
        except (AttributeError, ValueError, TypeError):
            continue
        keys.setdefault(code, []).append((player, control))
    return keys


# As teclas do mouse (pointer.py) nas acoes do frontend.
MOUSE_KEYS = {"enter": "b1", "esc": "b2"}


class Input:
    """Le os eventos do pygame e mantem o que esta apertado agora. poll()
    devolve as acoes apertadas desde a ultima chamada; held(acao) diz ha
    quanto tempo a acao esta segura (None se solta)."""

    def __init__(self, pygame, binds=None):
        self.pg = pygame
        # O mouse (pointer.Pointer, posto pelo frontend) e o tamanho da janela
        # (uma funcao): mexer escolhe o jogo sob ele, o esquerdo e o botao 1,
        # o direito o 2, a roda cima e baixo.
        self.mouse = None
        self.mouse_window = None
        # Ou, sem tela (fliperos-ui): os eventos do mouse vao para mouse_sink(ev).
        self.mouse_sink = None
        self.sticks = []
        self.pads = {}             # indice do controle -> e um game controller do SDL?
        self.down = {}             # acao -> hora em que foi apertada
        # A hora da ultima leitura (poll): segurado conta so ate ela. Um quadro
        # lento (abrir uma lista grande) nao vira "segurou meio segundo" e
        # repete a tecla que ja tinha sido solta durante ele.
        self.polled_at = None
        self.loose = {}            # acao solta -> quando a soltura vale
        self.sources = {}          # acao -> fontes que a seguram (teclado, botoes)
        self.text = False          # digitando: as teclas viram letras
        # Escolhendo uma tecla (a que fecha o jogo, a de uma funcao): cada
        # tecla vira "key:CODIGO" (o do pygame), e nao a acao dela.
        self.capture = False
        # Escolhendo o comando do painel de uma funcao: cada comando apertado
        # vira "pad:COMANDO", e nao a funcao dele.
        self.capture_pad = False
        self.player_down = {}
        # O retorno haptico (gui/fehaptic.py): cada acao vibra o controle que a
        # fez; o teclado nao vibra nada.
        self.buzzer = fehaptic.Buzzer() if fehaptic else None
        self.joys = {}             # indice do controle -> Joystick
        self.load_map()
        self.bind(binds or default_binds(pygame))
        self.open()

    def load_map(self):
        """O mapa (o Button mapping), lido de novo quando o arquivo muda: com
        o frontend aberto, um controle Bluetooth que chega entra no mapa pelo
        fliperos-buttons save. Antes ele era lido so ao abrir, e o controle
        novo avisava e nao andava nos menus."""
        pg = self.pg
        self.stamp = map_stamp(MAP)
        self.map_checked = time.monotonic()
        self.mapped = read_map(MAP)
        self.panel_keys = panel_keyboard(pg, self.mapped or DEFAULT)
        # Os comandos de cada jogador segurados agora (players_held): o
        # jogador 1 sem mapa.
        self.prows = read_players(MAP) or [(1, c, j, e) for c, j, e in DEFAULT]
        self.player_keys = player_keyboard(pg, self.prows)
        self.player_down.clear()
        self.rows = (self.mapped or DEFAULT) + unmapped_rows(self.mapped, self.pads)

    def check_map(self):
        """O mapa mudou desde a ultima vez (MAP_POLL): de novo."""
        now = time.monotonic()
        if now - self.map_checked < MAP_POLL:
            return
        self.map_checked = now
        if map_stamp(MAP) != self.stamp:
            self.load_map()

    def gamepad(self, index, stick):
        """O controle e um game controller do SDL (um joypad de verdade, com o
        mapeamento do banco do SDL)? Sem o modulo, os que tem direcional e
        quatro botoes."""
        try:
            from pygame._sdl2 import controller
            if not controller.get_init():
                controller.init()
            return bool(controller.is_controller(index))
        except Exception:
            try:
                return stick.get_numhats() > 0 and stick.get_numbuttons() >= 4
            except Exception:
                return False

    def bind(self, binds):
        """As funcoes de cada comando do painel e de cada tecla (default_binds)."""
        self.binds = binds
        self.pad_fn = {b["pad"]: f for f, b in binds.items() if b["pad"]}
        # O joypad pelos papeis dele (as linhas "j:PAPEL" do mapa).
        self.pad_fn.update({"j:" + b["joy"]: f for f, b in binds.items() if b.get("joy")})
        self.key_fn = {b["key"]: f for f, b in binds.items() if b["key"] is not None}

    def pad_action(self, control):
        return "coin" if control == "coin" else self.pad_fn.get(control)

    def pad_press(self, control, source, out):
        """Um comando do painel: o estado dele (os botoes do atalho que fecha o
        jogo sao os do painel) e a funcao dele."""
        self.press("pad:" + control, source, out if self.capture_pad else [])
        action = self.pad_action(control)
        if action and not self.capture_pad:
            self.press(action, source, out)

    def pad_release(self, control, source):
        self.release("pad:" + control, source)
        action = self.pad_action(control)
        if action:
            self.release(action, source)

    def pad_held(self):
        """Os comandos do painel segurados agora."""
        return {c for c in CONTROLS if self.held("pad:" + c) is not None}

    def track(self, element, joy, on, source):
        """O elemento do controle joy apertado (on) ou solto: os comandos dos
        jogadores que ele e."""
        for player, control, j, e in self.prows:
            if e == element and j in (-1, joy):
                sources = self.player_down.setdefault((player, control), set())
                (sources.add if on else sources.discard)(source)

    def players_held(self):
        """{(jogador, comando)} segurados agora."""
        return {k for k, sources in self.player_down.items() if sources}

    def open(self):
        pg = self.pg
        pg.joystick.init()
        self.sticks = []
        self.order = {}            # instance_id do SDL -> indice do controle (o do mapa)
        self.joys = {}
        self.pads = {}
        for i in range(pg.joystick.get_count()):
            try:
                j = pg.joystick.Joystick(i)
                j.init()
                self.sticks.append(j)
                self.order[j.get_instance_id()] = i
                self.joys[i] = j
                self.pads[i] = self.gamepad(i, j)
            except pg.error:
                pass
        # Um controle ligado agora: o mapa pode ter mudado com ele, e o que o
        # mapa nao tem ganha os comandos de um controle comum.
        self.load_map()

    def index(self, ev):
        """O indice do controle do evento, na ordem do SDL (a do mapa)."""
        iid = getattr(ev, "instance_id", getattr(ev, "joy", 0))
        return self.order.get(iid, iid)

    def close(self):
        """Solta os controles (o jogo vai abri-los)."""
        try:
            from pygame._sdl2 import controller
            if controller.get_init():
                controller.quit()
        except Exception:
            pass
        self.pg.joystick.quit()
        self.joys.clear()
        if self.buzzer:
            self.buzzer.pad, self.buzzer.queue = None, []
        self.down.clear()
        self.sources.clear()
        self.loose.clear()
        self.player_down.clear()

    def press(self, action, source, out):
        held = self.sources.setdefault(action, set())
        if not held:
            if self.loose.pop(action, None) is None:
                self.down[action] = time.monotonic()
                out.append(action)
            # Voltou antes de DEBOUNCE: era o repique da chave, o mesmo toque.
        held.add(source)

    def release(self, action, source):
        held = self.sources.get(action)
        if held is None:
            return
        held.discard(source)
        if not held:
            # A soltura so vale depois de DEBOUNCE sem a chave voltar.
            self.loose[action] = time.monotonic() + DEBOUNCE
            # Quando soltou de verdade, so se sabe que foi depois da leitura
            # anterior (o evento nao tem hora): ate ela, para o held().
            last = getattr(self, "last_poll", None)
            self.let_go = getattr(self, "let_go", {})
            self.let_go[action] = time.monotonic() if last is None else last

    def settle(self):
        """As solturas que passaram de DEBOUNCE sem o contato voltar."""
        now = time.monotonic()
        for action, when in list(self.loose.items()):
            if now >= when:
                del self.loose[action]
                self.down.pop(action, None)

    def match(self, element, joy, value=None):
        """As acoes de um elemento do controle joy."""
        return [c for c, j, e in self.rows if e == element and j in (-1, joy)]

    def poll(self):
        pg = self.pg
        out = []
        done, source = 0, None         # as acoes ja atribuidas a um controle (haptico)
        self.last_poll = getattr(self, "polled_at", None)
        self.settle()
        self.check_map()
        for ev in pg.event.get():
            # As acoes que o evento anterior gerou vibram o controle dele.
            self.feel(out[done:], source)
            done = len(out)
            source = self.joys.get(self.index(ev)) if ev.type in (
                pg.JOYBUTTONDOWN, pg.JOYHATMOTION, pg.JOYAXISMOTION) else None
            if self.buzzer and ev.type in (pg.KEYDOWN, pg.JOYBUTTONDOWN, pg.JOYHATMOTION, pg.JOYAXISMOTION):
                self.buzzer.use(source)
            if ev.type in (pg.KEYDOWN, pg.KEYUP) and ev.key in self.player_keys:
                # O comando de cada jogador (o atalho do jogo), alem do resto.
                for pc in self.player_keys[ev.key]:
                    sources = self.player_down.setdefault(pc, set())
                    (sources.add if ev.type == pg.KEYDOWN else sources.discard)(("k", ev.key))
            if self.mouse_sink is not None and ev.type in (pg.MOUSEMOTION, pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP,
                                                           getattr(pg, "MOUSEWHEEL", -3)):
                self.mouse_sink(ev)
                continue
            if self.mouse is not None and self.mouse_window is not None:
                keys = []
                if self.mouse.event(ev, self.mouse_window(), keys):
                    out += [MOUSE_KEYS.get(k, k) for k in keys]
                    continue
                if ev.type in (pg.KEYDOWN, pg.JOYBUTTONDOWN, pg.JOYHATMOTION):
                    self.mouse.hide()
            if ev.type == pg.QUIT:
                out.append("quit")
            elif ev.type == pg.KEYDOWN:
                if self.capture:
                    out.append("key:%d" % ev.key)
                    continue
                if self.text:
                    if ev.key == pg.K_BACKSPACE:
                        out.append("backspace")
                        continue
                    if ev.key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_ESCAPE, pg.K_UP, pg.K_DOWN, pg.K_LEFT,
                                  pg.K_RIGHT):
                        pass
                    elif ev.unicode and ev.unicode.isprintable():
                        out.append("char:" + ev.unicode)
                        continue
                control = self.panel_keys.get(ev.key)
                if control:
                    self.pad_press(control, ("k", ev.key), out)
                elif self.key_fn.get(ev.key):
                    self.press(self.key_fn[ev.key], ("k", ev.key), out)
                if not self.text:
                    # O Esc de um teclado de verdade, alem da funcao dele: no
                    # modo comercial so ele (o operador) fecha o frontend. O
                    # Delete apaga (o atalho, a tecla de uma funcao).
                    if ev.key == pg.K_ESCAPE:
                        out.append("esc")
                    elif ev.key == pg.K_DELETE:
                        out.append("delete")
            elif ev.type == pg.KEYUP:
                control = self.panel_keys.get(ev.key)
                if control:
                    self.pad_release(control, ("k", ev.key))
                elif self.key_fn.get(ev.key):
                    self.release(self.key_fn[ev.key], ("k", ev.key))
            elif ev.type == pg.JOYBUTTONDOWN:
                self.track("b%d" % ev.button, self.index(ev), True, ("b", ev.joy, ev.button))
                for c in self.match("b%d" % ev.button, self.index(ev)):
                    self.pad_press(c, ("b", ev.joy, ev.button), out)
            elif ev.type == pg.JOYBUTTONUP:
                self.track("b%d" % ev.button, self.index(ev), False, ("b", ev.joy, ev.button))
                for c in self.match("b%d" % ev.button, self.index(ev)):
                    self.pad_release(c, ("b", ev.joy, ev.button))
            elif ev.type == pg.JOYHATMOTION:
                x, y = ev.value
                bits = (1 if y > 0 else 0) | (4 if y < 0 else 0) | (2 if x > 0 else 0) | (8 if x < 0 else 0)
                joy = self.index(ev)
                for d in (1, 2, 4, 8):
                    self.track("h%d.%d" % (ev.hat, d), joy, bool(bits & d), ("h", joy, ev.hat, d))
                    for c in self.match("h%d.%d" % (ev.hat, d), joy):
                        if bits & d:
                            self.pad_press(c, ("h", joy, ev.hat, d), out)
                        else:
                            self.pad_release(c, ("h", joy, ev.hat, d))
            elif ev.type == pg.JOYAXISMOTION:
                joy = self.index(ev)
                for sign, on in (("+", ev.value > AXIS_ON), ("-", ev.value < -AXIS_ON)):
                    self.track("%sa%d" % (sign, ev.axis), joy, on, ("a", joy, ev.axis, sign))
                    for c in self.match("%sa%d" % (sign, ev.axis), joy):
                        if on:
                            self.pad_press(c, ("a", joy, ev.axis, sign), out)
                        else:
                            self.pad_release(c, ("a", joy, ev.axis, sign))
            elif ev.type in (getattr(pg, "JOYDEVICEADDED", -1), getattr(pg, "JOYDEVICEREMOVED", -2)):
                self.open()
        self.feel(out[done:], source)
        if self.buzzer:
            self.buzzer.pump()
        self.polled_at = time.monotonic()
        return out

    def feel(self, actions, joystick):
        """O toque do que o controle acabou de fazer (fehaptic.ACTION_EVENT)."""
        if not (self.buzzer and joystick and actions):
            return
        for action in actions:
            event = fehaptic.action_event(action)
            if event:
                self.buzzer.feel(event, joystick)

    def held(self, action):
        t = self.down.get(action)
        if t is None:
            return None
        end = getattr(self, "polled_at", None)
        if end is None:
            end = time.monotonic()
        if action in self.loose:
            # Ja solta (esperando o repique): segurou so ate soltar.
            end = min(end, getattr(self, "let_go", {}).get(action, end))
        return max(0.0, end - t)
