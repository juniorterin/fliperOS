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
GAME_KEYS = ("Name", "Title", "Year", "Manufacturer", "Rating", "Players", "Category", "CloneOf", "Buttons", "Control",
             "Rotation", "Folder", "Series", "Status", "Favourite", "PlayedCount", "PlayedTime", "_missing", "_gid")
# O que do Matchmaker (e do frontend por baixo dele) a pagina le como esta.
FIELDS = (
    # o frontend: a lista, a tira dos sistemas, os menus
    "mode", "cat", "cursor", "top", "overlay", "letter", "ribbon_until", "picking", "pick", "strip", "show_clones",
    "group_folders", "commercial", "credit_until", "coin_minutes", "flt", "ctrl", "nag_at", "coin_at",
    "guide_mode", "guide_manual", "power_exit", "transitions", "description_on", "toast", "nowplaying",
    "notice", "cat_pos", "scraping",
    # as abas acima da tira (fe.kinds, a de agora, o cursor nelas: view.js draw_tabs)
    "kinds", "badge", "badge_focus",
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
# fliperos-ui art(key, jogo): as letras da midia do jogo em ~/media
# (MediaIndex.art, as do frontend em HTML). Sem elas o SDK nao pede snap,
# video, logo nem texto.
ART = None
DROP =("under", "old", "old_ui", "frame", "surf", "img", "thread", "worker", "proc")


class Cache:
    """O que um retrato aproveita do anterior (o mesmo objeto convertido: o
    Diff nem o compara). Sem ele, cada quadro convertia e comparava a lista
    inteira (1356 jogos: 140 ms no i7-870, o Matchmaker a 7 voltas por
    segundo, o controle respondendo atrasado)."""

    MAX_GAMES = 50000
    KEYS = ("rows", "cats")   # as chaves do retrato que ele reaproveita

    def __init__(self):
        self.games = {}             # (id(jogo), pagina) -> (jogo, assinatura, convertido)
        self.lines = {}             # linha de jogo convertida (encode_row): chave -> (jogo, linha, id)
        self.rows = None            # (as linhas, a pagina, convertidas, os jogos delas)
        self.cats = None            # (a chave, quando, as paginas convertidas)
        self.gid_moved = False      # um jogo mudou de id: as linhas convertidas nao servem
        self.scan = 0               # de onde o rodizio das linhas continua (rows_of)


class Encoder:
    """Converte o estado em JSON, juntando os jogos numa tabela. page: a
    pagina atual (o gid_of depende dela); cache: o Cache do Diff."""

    def __init__(self, gid_of, page=None, cache=None):
        self.gid_of = gid_of
        self.page = page
        self.cache = cache
        self.games = {}             # id -> o jogo convertido (os desta conversao)
        self.touched = []           # os jogos convertidos, na ordem (as linhas guardam os delas)

    def game_id(self, g):
        sys_key = (g.get("_system") or {}).get("key", "")
        return "%s:%s" % (sys_key, g.get("Name"))

    def convert(self, g, gid):
        out = {k: g[k] for k in GAME_KEYS if g.get(k) not in (None, "")}
        out["id"] = gid
        out["system"] = (g.get("_system") or {}).get("key", "")
        if ART is not None and out["system"] and not g.get("_missing"):
            try:
                out["art"] = ART(out["system"], g)
            except Exception:
                pass
        if "_gid" not in out:
            try:
                online = self.gid_of(g)
            except Exception:
                online = None
            if online:
                out["_gid"] = online
        return out

    def game(self, g):
        self.touched.append(g)
        cache = self.cache
        if cache is None:
            gid = self.game_id(g)
            if gid not in self.games:
                self.games[gid] = self.convert(g, gid)
            return {"$g": gid}
        system = g.get("_system") or {}
        sig = tuple(map(g.get, GAME_KEYS)) + (system.get("key"), system.get("emu"), self.page)
        # (por jogo e pagina: o mesmo jogo no ALL e no ALL ARCADE sao dois, e
        # trocar de aba reconvertia milhares deles a cada volta)
        hit = cache.games.get((id(g), self.page))
        if hit is not None and hit[0] is g and hit[1] == sig:
            out = hit[2]
        else:
            out = self.convert(g, self.game_id(g))
            if hit is not None and hit[0] is g and hit[2]["id"] != out["id"]:
                cache.gid_moved = True
            if len(cache.games) >= cache.MAX_GAMES:
                cache.games.clear()
            cache.games[(id(g), self.page)] = (g, sig, out)
        self.games.setdefault(out["id"], out)
        return {"$g": out["id"]}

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


CATS_TTL = 2.0       # a tira convertida serve por ate 2 s (um logotipo, um icone novo)
# As linhas de sempre: os jogos perto do cursor (ROWS_NEAR para cada lado) sao
# conferidos a cada retrato; os outros, ROWS_SCAN por retrato, em rodizio (a
# lista toda em poucos quadros). Conferir os 1356 a cada quadro levava 22 ms.
ROWS_NEAR, ROWS_SCAN = 40, 200


def row_game(r):
    if isinstance(r, (list, tuple)) and r and isinstance(r[0], dict) and "Name" in r[0] and "_system" in r[0]:
        return r[0]
    return None


def rows_of(mm, enc, cache, full=False):
    """As linhas convertidas: as mesmas de antes enquanto as linhas forem as
    mesmas (os jogos delas ainda passam pelo Encoder, ROWS_NEAR e ROWS_SCAN,
    ou todos com full: um favorito marcado vai)."""
    rows = getattr(mm, "rows", []) or []
    last = cache.rows if cache is not None else None
    if (last is not None and not cache.gid_moved and last[1] == enc.page and len(last[0]) == len(rows)
            and all(a is b for a, b in zip(last[0], rows))):
        games = last[3]
        if full or len(games) <= ROWS_NEAR * 2 + ROWS_SCAN:
            for g in games:
                enc.game(g)
        else:
            cursor = getattr(mm, "cursor", 0)
            cursor = cursor if isinstance(cursor, int) else 0
            for r in rows[max(0, cursor - ROWS_NEAR):cursor + ROWS_NEAR]:
                g = row_game(r)
                if g is not None:
                    enc.game(g)
            start = cache.scan % len(games)
            for g in games[start:start + ROWS_SCAN]:
                enc.game(g)
            cache.scan = start + ROWS_SCAN
        return last[2]
    start = len(enc.touched)
    gen = getattr(getattr(mm, "lib", None), "edit_gen", 0)
    out = [encode_row(enc, r, gen) for r in rows]
    if cache is not None:
        cache.gid_moved = False
        cache.rows = (tuple(rows), enc.page, out, enc.touched[start:])
    return out


def encode_row(enc, r, gen=0):
    """Uma linha convertida. Os clones de um jogo (o terceiro campo, a lista
    deles) vao so pelo numero: a pagina conta (o [+] e o numero de versoes) e,
    aberto o grupo, as linhas dos clones vem com os jogos. Converter e mandar
    cada clone parava o Matchmaker na lista nova: 12.500 jogos no ALL ARCADE
    (2.225 linhas), 1,2 s no i7-870, e a pagina ainda os lia.

    A linha de um jogo fica guardada (Cache.lines) pelo jogo, o nivel, o que
    vem depois dele, a pagina e o lib.edit_gen (um jogo editado, favorito):
    voltar a uma aba ja vista so remonta a lista (o ALL, 4.100 linhas, levava
    ~0,19 s no i7-870 convertendo tudo de novo)."""
    cache = enc.cache
    g = row_game(r)
    key = None
    if cache is not None and g is not None and len(r) == 3:
        extra = r[2]
        if isinstance(extra, list):
            extra = ("clones", len(extra)) if all(isinstance(c, dict) for c in extra) else None
        elif not isinstance(extra, (str, int, tuple, type(None))):
            extra = None
        if extra is not None or r[2] is None:
            key = (id(g), r[1], extra, enc.page, gen)
            try:
                hit = cache.lines.get(key)
            except TypeError:           # (algo nao hashable no meio)
                key = hit = None
            if hit is not None and hit[0] is g:
                enc.touched.append(g)
                enc.games.setdefault(hit[2], hit[3])
                return hit[1]
    line = encode_line(enc, r)
    if key is not None and isinstance(line, list) and line and isinstance(line[0], dict) and "$g" in line[0]:
        gid = line[0]["$g"]
        conv = enc.games.get(gid)
        if conv is not None:
            if len(cache.lines) >= cache.MAX_GAMES:
                cache.lines.clear()
            cache.lines[key] = (g, line, gid, conv)
    return line


def encode_line(enc, r):
    if (isinstance(r, (list, tuple)) and len(r) == 3 and row_game(r) is not None
            and isinstance(r[2], list) and r[2] and all(isinstance(c, dict) and "Name" in c for c in r[2])):
        return [enc(r[0]), enc(r[1]), [0] * len(r[2])]
    return enc(r)


def cats_of(mm, enc, cache, now):
    """A tira convertida de antes (as mesmas paginas, as mesmas contagens,
    ate CATS_TTL), ou None."""
    if cache is None or cache.cats is None:
        return None
    key, at, value = cache.cats
    return value if now - at < CATS_TTL and key == cats_key(mm) else None


def cats_key(mm):
    cats = tuple(getattr(mm, "cats", []) or [])
    counts = getattr(getattr(mm, "lib", None), "counts", None) or {}
    return (tuple(map(id, cats)), tuple(counts.get(c.get("key")) for c in cats), cats)


def snapshot(mm, now, encode=None, cache=None, full=False):
    """O estado do Matchmaker para a pagina: (dict, a tabela dos jogos).
    cache: o do Diff (frame), o que nao mudou desde o retrato anterior; full:
    para uma pagina nova (todos os jogos das linhas)."""
    cat = call(mm.category) or {}
    enc = encode or Encoder(mm.gid_of, cat.get("page"), cache)
    out = {"now": now}
    for name in FIELDS:
        out[name] = enc(getattr(mm, name, None))
    out["rows"] = rows_of(mm, enc, cache, full)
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
    out["cats"] = cats_of(mm, enc, cache, time.monotonic())
    if out["cats"] is None:
        out["cats"] = strip_cats(mm, enc)
        if cache is not None:
            cache.cats = (cats_key(mm), time.monotonic(), out["cats"])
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
    # (os jogos das paginas sob a da lista: as do tile ALL, ou ela)
    pages = set(call(mm.pages_of, cat.get("page"), default=None) or [cat.get("page") or ""]) \
        if hasattr(mm, "pages_of") else {cat.get("page") or ""}
    out["snap"] = enc({"status": snap.get("status"), "me": snap.get("me"), "rtt": snap.get("rtt"),
                       "until": snap.get("until"), "error": snap.get("error"), "need": snap.get("need"),
                       # (com as partidas de fora do lobby publico do CPS-2 Recomp: all_counts)
                       "counts": {k: v for k, v in (call(mm.all_counts, default=None) if hasattr(mm, "all_counts")
                                                    else snap.get("counts") or {}).items()
                                  if k.split(":", 1)[0] in pages}})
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
    out["options"] = {k: bool(call(mm.option_on, k, default=False)) for k in ("show", "auto")}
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
        # O mesmo objeto do retrato anterior (o Cache o reaproveita, ninguem o
        # muda): nao mudou, nem se compara o texto.
        self.last_obj = {}
        self.sent_obj = {}
        self.cache = Cache()

    def take(self, snap, games, full=False):
        changed = {}
        for k, v in snap.items():
            if k == "now":
                continue
            if not full and k in Cache.KEYS and self.last_obj.get(k) is v:
                continue
            self.last_obj[k] = v
            text = json.dumps(v, sort_keys=True, separators=(",", ":"))
            if full or self.last.get(k) != text:
                self.last[k] = text
                changed[k] = v
        new_games = {}
        for gid, g in games.items():
            if not full and self.sent_obj.get(gid) is g:
                continue
            self.sent_obj[gid] = g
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
    snap, games = snapshot(mm, now, cache=diff.cache, full=full)
    return diff.take(snap, games, full=full)
