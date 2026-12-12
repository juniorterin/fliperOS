#!/usr/bin/env python3
# O FliperOS Matchmaker num tema em HTML (gui/fliperos-ui matchmaker).
#
# A logica e a do Matchmaker de sempre (gui/fliperos-matchmaker): a classe dele
# roda aqui sem tela (Headless), com os controles, os sons, a musica, o online,
# a party e o jogo dele. No lugar de desenhar, cada quadro vira um retrato do
# estado (snapshot) que vai para a pagina do tema no evento "mm"; o tema so
# desenha (o padrao, gui/themes/fliperos/matchmaker, com o mesmo desenho do
# gui/mmview.py e do gui/feview.py em /sdk/pixel). A documentacao do retrato:
# docs/wiki/Themes.md (The Matchmaker part).
#
# O retrato e JSON: os jogos vao uma vez numa tabela ("games", pelo id) e no
# resto do retrato viram {"$g": id}; as Surfaces do pygame e o que nao e dado
# ficam de fora. Cada quadro manda so as chaves que mudaram ("set").

import json
import time

# Os jogos: os campos do pygame (os que o feview e o mmview leem) que vao a pagina.
GAME_KEYS = ("Name", "Title", "Year", "Manufacturer", "Players", "Category", "CloneOf", "Buttons", "Control",
             "Rotation", "Folder", "Series", "Status", "Favourite", "PlayedCount", "PlayedTime", "_missing", "_gid")
# O que do Matchmaker (e do frontend por baixo dele) a pagina le como esta.
FIELDS = (
    # o frontend: a lista, a tira dos sistemas, os menus
    "mode", "cat", "cursor", "top", "overlay", "letter", "ribbon_until", "picking", "pick", "strip", "show_clones",
    "group_folders", "commercial", "credit_until", "coin_minutes", "flt", "ctrl", "nag_at", "coin_at",
    "guide_mode", "guide_manual", "power_exit", "transitions", "description_on", "toast", "nowplaying",
    "notice", "cat_pos", "scraping",
    # o --shot (as capturas): as animacoes paradas, como o Python as desenha
    "shot",
    # o Matchmaker
    "screen", "card", "message", "fav_notice", "duel", "straight", "go_seen", "offline", "offline_choice",
    "restore_sel", "upd", "update_info", "strip_at", "mm_cursor", "mm_rows", "lobby_id", "lobby_game",
    "sonar_next", "start", "card_wait", "knocks", "played",
)
# As chaves de dicts que nunca vao (Surfaces, threads, o que so serve ao Python).
# fliperos-ui logo_key(name): qual logotipo do tema padrao (None: sem o
# backend, a pagina acha pelo nome).
LOGO_KEY = None
# fliperos-ui guide_of(fe): o guia dos controles como dado (o desenho do
# joypad salvo para o /sys/pad); sem o backend, so o feview.guide_state.
GUIDE = None
DROP =("under", "old", "old_ui", "frame", "surf", "img", "thread", "worker", "proc")


class Encoder:
    """Converte o estado em JSON, juntando os jogos numa tabela."""

    def __init__(self, gid_of):
        self.gid_of = gid_of
        self.games = {}             # id -> o jogo convertido (os desta conversao)

    def game_id(self, g):
        sys_key = (g.get("_system") or {}).get("key", "")
        return "%s:%s" % (sys_key, g.get("Name"))

    def game(self, g):
        gid = self.game_id(g)
        if gid not in self.games:
            out = {k: g[k] for k in GAME_KEYS if g.get(k) not in (None, "")}
            out["id"] = gid
            out["system"] = (g.get("_system") or {}).get("key", "")
            if "_gid" not in out:
                try:
                    online = self.gid_of(g)
                except Exception:
                    online = None
                if online:
                    out["_gid"] = online
            self.games[gid] = out
        return {"$g": gid}

    def __call__(self, v, depth=0):
        if depth > 12:
            return None
        if v is None or isinstance(v, (bool, int, str)):
            return v
        if isinstance(v, float):
            # O infinito nao existe em JSON: {"$inf": 1 ou -1} (a tira aberta
            # e ribbon_until = inf); NaN fica None.
            if v in (float("inf"), float("-inf")):
                return {"$inf": 1 if v > 0 else -1}
            return v if v == v else None
        if isinstance(v, dict):
            if "Name" in v and "_system" in v:
                return self.game(v)
            return {str(k): self(x, depth + 1) for k, x in v.items()
                    if k not in DROP and not callable(x) and not str(k).startswith("__")}
        if isinstance(v, (list, tuple)):
            return [self(x, depth + 1) for x in v]
        if isinstance(v, (set, frozenset)):
            out = [self(x, depth + 1) for x in v]
            try:
                return sorted(out, key=lambda x: json.dumps(x, sort_keys=True))
            except TypeError:
                return out
        return None                 # uma Surface, um objeto: a pagina nao precisa


def call(f, *args, default=None):
    try:
        return f(*args)
    except Exception:
        return default


def controls_view(mm):
    """Tab > Frontend options > Frontend controls como dado (o draw_controls
    de /sdk/pixel): os nomes de cada celula ja escritos, como o feview os
    poe (feinput: o comando do painel, o papel do joypad e a tecla)."""
    import feinput
    import fepads
    import feview
    sync = getattr(mm, "sync_guide", None)
    if sync:
        sync()
    count = feview.PANEL_COUNT[feview.panel_layout(mm)]
    funcs = []
    for f in feinput.FUNCTIONS:
        b = mm.input.binds[f]
        missing = bool(b["pad"]) and b["pad"][0] == "b" and int(b["pad"][1:]) > count
        funcs.append([f, feinput.pad_name(b["pad"]), feinput.joy_name(b.get("joy")),
                      feinput.key_name(mm.pg, b["key"]), missing])

    def shortcut(combo, key):
        return ["+".join(feinput.combo_names(combo or [])), key[0] if key else None]
    joypad = getattr(mm, "guide_kind", "arcade") == "joypad"
    if joypad:
        layout = dict((k, n) for k, n, _ in fepads.PADS).get(getattr(mm, "joypad_layout", ""), fepads.PADS[0][1])
    else:
        layout = dict(feview.PANEL_LAYOUTS)[feview.panel_layout(mm)]
    return {"funcs": funcs, "exit": shortcut(mm.exit_combo, mm.exit_key),
            "menu": shortcut(getattr(mm, "menu_combo", []), getattr(mm, "menu_key", None)),
            "osd": shortcut(getattr(mm, "osd_combo", []), getattr(mm, "osd_key", None)),
            "mode": getattr(mm, "guide_mode", "arcade"), "joypad": joypad,
            "follow": bool(getattr(mm, "guide_follow", None)), "layout": layout}


def status_boxes(mm):
    """Os quadros de baixo do Tab: o scrape automatico e o baixador de BIOS
    (o mesmo que o fliperos-ui status() manda ao frontend)."""
    out = {"harvest": None, "bios": None}
    h = getattr(mm, "harvest", None)
    if h is not None and call(h.visible, default=False):
        current = None
        if h.current is not None:
            current = call(mm.fd.short_title, h.current, default=str(h.current))
        out["harvest"] = {"scanned": h.scanned, "total": h.total, "left": h.left, "current": current,
                          "paused": h.paused, "packs": call(h.pack_line, default="")}
    bios = getattr(mm, "bios", None)
    box = call(bios.box, default=None) if bios is not None else None
    if box:
        right, color, pct, info = box
        out["bios"] = {"right": right, "color": color, "pct": pct, "info": info}
    return out


def strip_cats(mm, enc):
    """As paginas da tira dos sistemas."""
    import feview
    # O numero de jogos de cada pagina: o anotado da ultima leitura
    # (fedata.COUNTS), como no pygame; sem ele, a tira contava as linhas ja
    # lidas e mostrava 0 GAMES enquanto a lista carregava.
    counts = getattr(getattr(mm, "lib", None), "counts", None) or {}
    cats = []
    for c in getattr(mm, "cats", []) or []:
        one = {k: enc(c.get(k)) for k in ("key", "page", "name", "logo", "arcade")}
        one["count"] = counts.get(c.get("key"))
        one["parts"] = [s.get("key") for s in c.get("parts") or [] if isinstance(s, dict)]
        # O icone do emulador (o selo no canto do azulejo da tira): o exe
        # nao vai a pagina, entao vai o nome, como no /api/categories.
        one["icon"] = feview.system_icon(c)
        if LOGO_KEY is not None:
            # O logotipo dele em logos/ do tema padrao (fliperos-ui logo_key).
            one["logo_key"] = LOGO_KEY(c.get("logo") or c.get("name") or "")
        cats.append(one)
    return cats


def snapshot(mm, now, encode=None):
    """O estado do Matchmaker para a pagina: (dict, a tabela dos jogos)."""
    enc = encode or Encoder(mm.gid_of)
    out = {"now": now}
    for name in FIELDS:
        out[name] = enc(getattr(mm, name, None))
    out["rows"] = enc(getattr(mm, "rows", []))
    out["ov"] = enc(getattr(mm, "ov", None))
    # Qual dict e o ov: no mesmo, a pagina guarda o que o desenho dela pos nele
    # (a rolagem do Tab), como o desenho do pygame guarda no dele.
    out["ov_id"] = id(mm.ov) if isinstance(getattr(mm, "ov", None), dict) else None
    out["again"] = dict(getattr(mm, "_again", None) or {})
    # As animacoes que a logica comeca (a tira anda de onde estava:
    # switch_category semeia anim["ribbon"]); o desenho da pagina segue com elas.
    out["anim"] = enc(getattr(mm, "anim", None) or {})
    if getattr(mm, "overlay", None) == "filter" and isinstance(out["ov"], dict):
        # Os filtros: no Python, indices em lib.filters; a pagina recebe os
        # nomes (o draw_filter de /sdk/pixel e o do frontend em HTML).
        filters = getattr(getattr(mm, "lib", None), "filters", None) or []
        out["ov"]["items"] = [filters[i].get("name", "") if isinstance(i, int) and 0 <= i < len(filters) else str(i)
                              for i in out["ov"].get("items") or []]
    out["cats"] = strip_cats(mm, enc)
    out["opened"] = enc(getattr(mm, "opened", set()))
    out["groups_open"] = enc(getattr(mm, "groups_open", set()))
    out["parties_open"] = enc(getattr(mm, "parties_open", set()))
    intro = getattr(mm, "intro", None)
    out["intro"] = ({k: enc(v) for k, v in intro.items() if k in ("start", "side", "style", "kind")}
                    if isinstance(intro, dict) else None)
    sw = getattr(mm, "swipe", None)
    out["swipe"] = enc(sw) if sw is not None else None
    down = getattr(mm, "swipe_down", None)
    out["swipe_down"] = down[1] if down else None
    snap = getattr(mm, "snap", None) or {}
    cat = call(mm.category) or {}
    prefix = (cat.get("page") or "") + ":"
    out["snap"] = enc({"status": snap.get("status"), "me": snap.get("me"), "rtt": snap.get("rtt"),
                       "until": snap.get("until"), "error": snap.get("error"), "need": snap.get("need"),
                       "counts": {k: v for k, v in (snap.get("counts") or {}).items() if k.startswith(prefix)}})
    # O que os metodos do Matchmaker dao (o desenho chama, aqui vai pronto).
    screen = getattr(mm, "screen", None)
    out["my_nick"] = call(mm.my_nick, default="")
    filters = getattr(getattr(mm, "lib", None), "filters", None) or []
    flt = getattr(mm, "flt", None)
    out["filter_name"] = filters[flt % len(filters)].get("name", "") if filters and isinstance(flt, int) else ""
    out["fe_options"] = enc(call(mm.fe_options, default=[]))
    out["tab_hints"] = dict(getattr(mm, "TAB_HINTS", {}) or {})
    # A pergunta de sair (feview.draw_exit): a do Matchmaker, nao a do frontend.
    out["EXIT_QUESTION"] = getattr(mm, "EXIT_QUESTION", None)
    out["hosting"] = bool(call(mm.hosting, default=False))
    out["early"] = bool(call(mm.early, default=False))
    out["early_status"] = call(mm.early_status, default="") if out["early"] else ""
    out["boxes"] = status_boxes(mm)
    # O guia dos controles, so aberto (o do player 1 em AUTO: sync_guide,
    # como no feview.draw_guide).
    guide = None
    if getattr(mm, "overlay", None) == "guide":
        sync = getattr(mm, "sync_guide", None)
        if sync:
            sync()
        if GUIDE is not None:
            guide = GUIDE(mm)
        else:
            import feview
            guide = feview.guide_state(mm)[0]
    out["guide"] = guide
    # Os jogos escondidos (o numero do HIDDEN GAMES nas opcoes do frontend).
    hidden = None
    if getattr(mm, "overlay", None) == "options":
        lib = getattr(mm, "lib", None)
        hidden = len(call(lib.hidden, default=())) if lib is not None and hasattr(lib, "hidden") else None
    out["hidden_count"] = hidden
    # O fundo sorteado (stars, snow...): a pagina desenha o mesmo, e de novo
    # quando ele troca (uma pagina nova, a volta de um jogo, nao sorteia outro).
    out["bg"] = getattr(getattr(mm, "bg", None), "name", None)
    out["controls_view"] = call(controls_view, mm) if getattr(mm, "overlay", None) == "controls" else None
    out["room"] = enc(call(mm.room, default=[]))
    out["music_quiet"] = bool(call(mm.music_bar_quiet, default=False))
    out["options"] = {k: bool(call(mm.option_on, k, default=False)) for k in ("show", "auto", "relay")}
    ident = getattr(mm, "ident", None)
    out["pin"] = ("none" if ident is None or not call(ident.available, default=False)
                  else "set" if call(ident.has_pin, default=False) else "unset")
    fo = getattr(mm, "fo", None)
    out["conn"] = call(fo.conn_type, default="cable") if fo is not None else "cable"
    if screen == "room" or getattr(mm, "straight", None) is not None:
        out["room_view"] = enc(call(mm.room_view))
    else:
        out["room_view"] = None
    out["transfer_view"] = enc(call(mm.transfer_view)) if screen == "transfer" else None
    out["outcome_view"] = enc(call(mm.outcome_view)) if screen == "result" else None
    out["party_row"] = enc(getattr(mm, "party_row", None))
    pending = getattr(mm, "pending", None)
    out["pending_host"] = enc((pending or {}).get("host")) if isinstance(pending, dict) else None
    if screen == "swipe":
        cards = call(mm.swipe_cards, default=[]) or []
        out["swipe_cards"] = [dict(enc(c), _seen=bool(call(mm.card_seen, c, default=True)),
                                   _game=enc(call(mm.swipe_game, c))) for c in cards[:3]]
        if sw and sw.get("out"):
            out["swipe"]["out"]["card"]["_game"] = enc(call(mm.swipe_game, sw["out"]["card"]))
    else:
        out["swipe_cards"] = []
    page = call(mm.ribbon_page) or {}
    out["ribbon_page"] = enc(page)
    out["looking"] = {p.get("page"): call(mm.looking_count, p.get("page"), default=0)
                      for p in getattr(mm, "cats", []) or [] if p.get("page")}
    # Os nomes e os jogos que as telas citam pelo id (o ultimo jogo de quem pede
    # para entrar, o historico de uma carta, o jogo do duelo...).
    out["titles"], out["page_games"] = refs(mm, out, enc)
    return out, enc.games


def gids_in(v, found):
    """Os ids de jogo ("sistema:nome") dentro do retrato."""
    if isinstance(v, str):
        if ":" in v and " " not in v and len(v) < 120 and not v.startswith(("/", "@")):
            found.add(v)
    elif isinstance(v, dict):
        if "$g" not in v:
            for x in v.values():
                gids_in(x, found)
    elif isinstance(v, list):
        for x in v:
            gids_in(x, found)


def refs(mm, out, enc):
    found = set()
    for key in ("ov", "card", "fav_notice", "duel", "straight", "go_seen", "room_view", "outcome_view",
                "swipe_cards", "lobby_id", "room", "party_row", "transfer_view"):
        gids_in(out.get(key), found)
    titles, games = {}, {}
    ids = call(mm.page_ids, default={}) or {}
    for gid in sorted(found):
        t = call(mm.game_title, gid)
        if t:
            titles[gid] = t
        g = ids.get(gid)
        if g is not None:
            games[gid] = enc(g)
    return titles, games


class Diff:
    """O que mudou desde o ultimo retrato mandado (chave a chave)."""

    def __init__(self):
        self.last = {}
        self.sent_games = {}

    def take(self, snap, games, full=False):
        changed = {}
        for k, v in snap.items():
            if k == "now":
                continue
            text = json.dumps(v, sort_keys=True, separators=(",", ":"))
            if full or self.last.get(k) != text:
                self.last[k] = text
                changed[k] = v
        new_games = {}
        for gid, g in games.items():
            text = json.dumps(g, sort_keys=True, separators=(",", ":"))
            if full or self.sent_games.get(gid) != text:
                self.sent_games[gid] = text
                new_games[gid] = g
        if not changed and not new_games:
            return None
        return {"set": changed, "games": new_games, "now": snap["now"]}


def headless(prog, backend):
    """A classe do Matchmaker sem tela: a casca do HTML no lugar da janela.
    backend: o do gui/fliperos-ui (open_shell, close_shell, video_init e
    tick, chamado a cada quadro no lugar do present)."""

    class Headless(prog.Matchmaker):
        HEADLESS = True
        web_ready = False          # o backend liga quando o servidor e o tema estao prontos

        def open(self):
            # A janela e a casca do HTML: ela abre (ou volta depois do jogo).
            # O video do SDL e so o dos controles (o driver evdev do backend);
            # o jogo o fechou (close), ele abre de novo.
            self.window = None
            if backend is None:
                return
            if not self.pg.display.get_init():
                backend.video_init()
            if self.web_ready:
                backend.open_shell()

        def close(self):
            # O jogo vai abrir: a casca fecha e o teclado do console fica para ele.
            if backend is None:
                return
            backend.close_shell()
            try:
                self.pg.display.quit()
            except self.pg.error:
                pass

        def restart_program(self):
            # O execv (depois de um update) mantem os filhos: a casca velha
            # ficaria com o video (o DRM master) e a nova, em software, a 100%
            # de CPU, uma a mais a cada reinicio. Tudo fecha antes.
            if backend is not None:
                backend.close()
            super().restart_program()

        def present(self):
            # Um quadro pronto: o retrato vai para a pagina, e o backend atende
            # as chamadas dela e confere a casca.
            if backend is not None:
                backend.tick()

        def splash(self):
            self.pg.event.pump()
            if backend is not None and self.web_ready:
                backend.tick()

        def draw(self, now):
            # Nada a desenhar: o backend tira o retrato (uimm.snapshot) no
            # present. O que o desenho do pygame deixa para a logica: o quadro
            # de antes (as portas, a troca de sistema, as cartas que descem
            # so acontecem com ele; a pagina usa o ultimo quadro dela).
            self.abs_now = now
            self.last_screen = self.last_ui = PAGE_FRAME

        def __setattr__(self, name, value):
            # Um valor que a logica escreve de novo igual (o top volta a 0
            # depois que o desenho da pagina o mudou): o retrato conta as
            # escritas (again) e a pagina o aplica de novo.
            if name in AGAIN:
                again = self.__dict__.setdefault("_again", {})
                again[name] = again.get(name, 0) + 1
            super().__setattr__(name, value)

    return Headless


class PageFrame:
    """O quadro de antes no Matchmaker sem tela: so existe (a pagina tem o dela)."""

    def copy(self):
        return self

    def __bool__(self):
        return True


PAGE_FRAME = PageFrame()
# O que o desenho tambem escreve e a logica escreve de novo com o mesmo valor
# (a rolagem da lista: o desenho a acompanha, a logica a zera).
AGAIN = ("top",)


def frame(mm, diff, now=None, full=False):
    """Um retrato para mandar (ou None, se nada mudou)."""
    now = time.monotonic() if now is None else now
    snap, games = snapshot(mm, now)
    return diff.take(snap, games, full=full)
