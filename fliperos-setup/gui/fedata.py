# Os dados do frontend do FliperOS (gui/fliperos-frontend): as pastas de
# jogos, os jogos de cada uma, os filtros, os favoritos, a midia e as
# informacoes salvas. Sao os mesmos do painel web: as funcoes vem dele
# (config/fliperos-web, importado como modulo), para os dois mostrarem a
# mesma coisa.
#
# - As pastas e o comando de cada uma: fliperos-setup --systems.
# Nada aqui depende do Attract-Mode Plus ou do ES-DE, que sao opcionais.
#
# - Os jogos: os arquivos de cada pasta e, nas de arcade, a lista do FliperOS
#   (~/.local/share/fliperos/lists, no formato das romlists do Attract-Mode)
#   com o nome, o ano, o fabricante, os clones e a categoria do XML do MAME
#   (fliperos-romclean romlist); um arquivo que a lista ainda nao tem aparece
#   pelo nome. Uma pasta que muda pede ao Setup que refaca as listas
#   (fliperos-setup --romlists) e o frontend as le de novo.
# - Os filtros: os do Setup (fliperos-setup --filters, no formato dos do
#   Attract-Mode), aplicados como ele aplica.
# - Os favoritos: ~/.config/fliperos/favourites. As vezes jogadas:
#   ~/.local/share/fliperos/stats (fliperos-web stats_folder).
# - O que a pessoa muda num jogo (Classify, Rename):
#   ~/media/info/<pasta>/<set>.user.json, por cima da romlist.

import json
import os
import re
import subprocess
import threading
import time
from importlib.machinery import SourceFileLoader
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_namco():
    """O gui/fenamco.py: os jogos Namco System 246/256 empacotados (.gz)."""
    try:
        import fenamco as module
        return module
    except ImportError:
        spec = importlib.util.spec_from_file_location("fenamco", os.path.join(HERE, "fenamco.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


fenamco = _load_namco()
SETUP = os.environ.get("FLIPEROS_SETUP", "/usr/local/bin/fliperos-setup")
WEB = os.environ.get("FLIPEROS_WEB_MODULE", "/opt/fliperos/bin/fliperos-web")
MEDIA_TYPES = ("snap", "box", "logo", "marquee")
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")
VIDEO_EXTS = (".mp4", ".mkv", ".webm", ".avi", ".mov", ".flv")
# Os campos que o Classify muda (os da romlist do Attract-Mode).
EDIT_FIELDS = ("Title", "Category", "Players", "Buttons", "Control", "Year", "Manufacturer", "Rotation", "Series")
ARCADE_ALL = "ALL"
# As abas acima da tira dos sistemas: a categoria de cada sistema (system_kind)
# e, na ordem, (tipo, nome na aba, icone de gui/theme.py). "all" mostra todos.
KINDS = (("all", "ALL", "games"), ("arcade", "ARCADE", "arcade"), ("console", "CONSOLES", "pad"),
         ("computer", "COMPUTERS", "desktop"))
# O tile ALL de cada aba: os jogos de todos os sistemas dela juntos (a chave
# do de arcade segue a de antes, @arcade: as posicoes e os filtros guardados).
GROUP_KEYS = {"all": "@all", "arcade": "@arcade", "console": "@console", "computer": "@computer"}
# As plataformas (scraper_platform / scraper_libretro_platform do Setup) que
# sao computadores; "ports" sao os Custom games (jogos de PC, Wine, scripts).
COMPUTER_PLATFORMS = {"amiga", "atarist", "c64", "c128", "vic20", "plus4", "msx", "amstradcpc", "zxspectrum",
                      "zx81", "x68000", "x1", "pc88", "pc98", "pc", "scummvm", "ports", "dos", "amiga500",
                      "amiga1200", "amigacd32", "amigacdtv", "atari800", "apple2", "bbcmicro", "oricatmos",
                      "thomson", "samcoupe", "ti99", "trs80coco", "dragon32", "fmtowns", "pc8800", "pc9800",
                      "msx1", "msx2", "msx2+", "msxturbor", "windows", "xbox_pc"}
# Os que nao sao sets do MAME mas sao jogos de arcade (o OpenBOR: beat 'em ups).
ARCADE_PLATFORMS = {"openbor"}


def system_kind(system):
    """A aba do sistema: arcade (as placas, o flag arcade do Setup, e o
    OpenBOR), computer (as plataformas de computador e os Custom games) ou
    console (o resto, o laserdisc tambem)."""
    key, platform = system.get("key", ""), (system.get("platform") or "").lower()
    if system.get("arcade") or platform in ARCADE_PLATFORMS or key in ("openbor", "retroarch/anybor"):
        return "arcade"
    if platform in COMPUTER_PLATFORMS or key.startswith("custom/"):
        return "computer"
    return "console"
# Quantos jogos a lista de cada romlist mostrou da ultima vez ({chave: n},
# em ~/.cache/fliperos): a tira dos sistemas mostra o numero ja ao passar
# por ela, antes de ler a lista (Library.counts).
COUNTS = "frontend-counts.json"
# A pre-leitura das listas (Library.preload) descansa entre uma e outra: a
# tela segue lisa enquanto ela le.
PRELOAD_REST = 0.05
# Os tipos de arte que a lista de um sistema mostra (a pre-carga lista a pasta de cada um).
MEDIA_KINDS = ("snap", "box", "marquee", "logo", "preview")


def load_web():
    """O config/fliperos-web como modulo (instalado ou o do repositorio)."""
    path = WEB if os.path.exists(WEB) else os.path.join(HERE, "..", "..", "config", "fliperos-web")
    loader = SourceFileLoader("fliperos_web", path)
    spec = importlib.util.spec_from_loader("fliperos_web", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


web = load_web()


def setup(*args, timeout=120):
    """O fliperos-setup, como root (a regra do sudoers do usuario) ou direto."""
    cmd = [SETUP, *args]
    if os.geteuid() != 0 and os.path.exists("/usr/bin/sudo"):
        cmd = ["sudo", "-n", *cmd]
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def parse_systems(out):
    rows = []
    for line in out.splitlines():
        parts = line.split("|")
        if len(parts) >= 7:
            key, folder, platform, name, exe, args, exts = parts[:7]
            # emu: a chave do que abre os jogos (a escolha de um console do
            # Batocera filesystem; um cache de antes nao a tem: a propria).
            rows.append({"key": key, "folder": folder, "platform": platform, "name": name, "exe": exe,
                         "args": args, "extensions": [e.lower() for e in exts.split(";") if e],
                         "arcade": len(parts) > 7 and parts[7] == "1",
                         "emu": parts[8] if len(parts) > 8 and parts[8] else key})
            rows[-1]["kind"] = system_kind(rows[-1])
    return rows


def cache_dir():
    path = os.path.join(web.player_home(), ".cache", "fliperos")
    os.makedirs(path, exist_ok=True)
    return path


def cached(name, fresh):
    """O que o Setup respondeu da ultima vez (abre na hora) ou, sem isso, a
    resposta de agora."""
    path = os.path.join(cache_dir(), name)
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        pass
    return save_cache(name, fresh())


# As datas das pastas que o frontend-systems guardado ja viu (Library.refresh):
# a base do changed() ao abrir. Sem ela a base era o disco na hora de abrir, e
# o que mudou com o frontend fechado so entrava pelo refresh da abertura; sair
# antes de ele acabar (visto num gabinete: 8 s e 20 s) deixava a lista velha
# ate outra pasta mudar.
STAMPS = "frontend-stamps.json"


def saved_stamps():
    """As datas guardadas com as listas; sem elas, {} (tudo conta como mudado)."""
    try:
        with open(os.path.join(cache_dir(), STAMPS), encoding="utf-8") as f:
            data = json.load(f)
        return dict(data) if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def load_counts():
    """O numero de jogos de cada romlist da ultima vez (COUNTS)."""
    try:
        with open(os.path.join(cache_dir(), COUNTS), encoding="utf-8") as f:
            data = json.load(f)
        return {str(k): int(v) for k, v in data.items()} if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def save_cache(name, text):
    if text.strip():
        path = os.path.join(cache_dir(), name)
        try:
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(path + ".tmp", path)
        except OSError:
            pass
    return text


# ── Filtros, como o Attract-Mode os aplica ─────────────────────────

NUMERIC = {"greater_than": lambda a, b: a > b, "less_than": lambda a, b: a < b,
           "greater_than_or_equal": lambda a, b: a >= b, "less_than_or_equal": lambda a, b: a <= b}
SPECIAL = re.compile(r"[.+*?^$()\[\]{}|\\]")


def number(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return 0.0


def rule_matches(rule, game):
    target = str(game.get(rule["field"], "") or "")
    what = rule.get("what", "")
    if rule["op"] in NUMERIC:
        return NUMERIC[rule["op"]](number(target), number(what))
    if "rex" not in rule:
        rule["rex"] = None
        if SPECIAL.search(what):
            try:
                rule["rex"] = re.compile(what, re.I)
            except re.error:
                pass
    rex, low, w = rule["rex"], target.lower(), what.lower()
    op = rule["op"]
    if op == "equals":
        return not what if not target else (bool(rex.fullmatch(target)) if rex else low == w)
    if op == "not_equals":
        return bool(what) if not target else (not rex.fullmatch(target) if rex else low != w)
    if op == "contains":
        return bool(target) and (bool(rex.search(target)) if rex else w in low)
    if op == "not_contains":
        return not target or (not rex.search(target) if rex else w not in low)
    return True


def sort_key(value):
    """Como o Attract-Mode (e o painel) ordena: o vazio antes de tudo, os
    numeros pelo valor e o resto pelo texto."""
    s = "" if value is None else str(value)
    if not s:
        return (0, 0.0, "")
    try:
        return (1, float(s), "")
    except ValueError:
        return (2, 0.0, s.lower())


def apply_filter(games, flt):
    if not flt:
        return games
    out = []
    for g in games:
        keep = True
        for rule in flt.get("rules", []):
            if rule_matches(rule, g) == rule.get("exception", False):
                keep = rule.get("exception", False)
                break
        if keep:
            out.append(g)
    if flt.get("sort_by"):
        out.sort(key=lambda g: sort_key(g.get(flt["sort_by"])))
    if flt.get("reverse"):
        out.reverse()
    limit = flt.get("limit", 0)
    if limit > 0:
        out = out[:limit]
    elif limit < 0:
        out = out[limit:]
    return out


def has_games(games, flt):
    """Se o filtro deixa ao menos um jogo (o limite nao conta): o menu de
    filtros so mostra os que tem jogo na romlist."""
    for g in games:
        for rule in flt.get("rules", []):
            if rule_matches(rule, g) == rule.get("exception", False):
                if rule.get("exception", False):
                    return True
                break
        else:
            return True
    return False


# Os tipos de controle do filtro do frontend, na ordem do menu: as familias
# do fliperos-romclean (--controls), pelo campo Control da romlist como o
# Attract-Mode o escreve ("joystick (8-way), trackball").
CONTROL_TYPES = ("Joystick 8-way", "Joystick 4-way", "Joystick 2-way", "Twin joystick", "Analog stick",
                 "Trackball", "Spinner", "Paddle", "Positional", "Pedal", "Lightgun", "Keyboard", "Mahjong")


def control_kind(part):
    """Um controle do campo Control no tipo do filtro (None: so botoes)."""
    c = part.strip().lower()
    if not c or c in ("only_buttons", "buttons"):
        return None
    if "joy" in c:
        if c.startswith(("double", "triple")):
            return "Twin joystick"
        ways = re.search(r"(\d+)", c)
        n = int(ways.group(1)) if ways else 8
        return "Joystick 8-way" if n in (5, 8, 16) else "Joystick 4-way" if n in (3, 4) else "Joystick 2-way"
    for words, kind in ((("gun",), "Lightgun"), (("trackball", "mouse"), "Trackball"),
                        (("dial", "spinner"), "Spinner"), (("paddle",), "Paddle"),
                        (("positional", "wheel", "steering"), "Positional"), (("pedal",), "Pedal"),
                        (("stick", "analog"), "Analog stick"), (("keyboard", "keypad"), "Keyboard"),
                        (("mahjong", "hanafuda", "gambling"), "Mahjong")):
        if any(w in c for w in words):
            return kind
    return part.strip().capitalize()


def rate_of(game):
    """A nota do jogo de 0 a 100 (o Rating da lista: 0-1 do Skyscraper, 0-5
    ou 0-100), ou None sem nota."""
    try:
        n = float(str(game.get("Rating") or "").strip().replace(",", "."))
    except ValueError:
        return None
    if n <= 0:
        return None
    return min(100.0, n * 100 if n <= 1 else (n * 20 if n <= 5 else n))


def control_kinds(game):
    """Os tipos de controle do jogo (um jogo pode ter mais de um)."""
    return {k for k in map(control_kind, (game.get("Control") or "").split(",")) if k}


def controls_present(games):
    """Os tipos de controle que algum jogo da romlist tem, na ordem do menu."""
    found = set()
    for g in games:
        found |= control_kinds(g)
    order = {k: i for i, k in enumerate(CONTROL_TYPES)}
    return sorted(found, key=lambda k: (order.get(k, len(order)), k))


def apply_control(games, kind):
    return [g for g in games if kind in control_kinds(g)] if kind else games


FAVOURITES = {"name": "Favourites", "rules": [{"field": "Favourite", "op": "equals", "what": "1"}],
              "sort_by": "", "reverse": False, "limit": 0}

# Os grupos do inicio da lista (modo lista): cabecalhos que abrem e fecham,
# RECENT (os ultimos jogados) e FAVOURITES. Na lista de linhas (jogo, nivel,
# extra), o cabecalho e (None, 0, ("group", chave, quantos)) e cada jogo dentro
# de um grupo aberto e (jogo, 0, ("in", chave)).
GROUPS = (("recent", "RECENT"), ("fav", "FAVOURITES"))
RECENT_COUNT = 10


def group_head(extra):
    return isinstance(extra, tuple) and extra[:1] == ("group",)


def group_item(extra):
    return isinstance(extra, tuple) and extra[:1] == ("in",)


def elsewhere(extra):
    """Uma linha do alto da lista, a dos jogos que outros gabinetes jogam: a
    do jogo ("elsewhere") ou, com o [+] dele aberto, a de uma das parties
    (("party", id))."""
    return extra == "elsewhere" or (isinstance(extra, tuple) and extra[:1] == ("party",))


# ── A biblioteca ───────────────────────────────────────────────────

LISTS = "lists"              # ~/.cache/fliperos/lists: a lista de cada sistema da ultima vez
LIST_VERSION = 1
CHECK_WAIT = 2.0             # a conferencia das listas guardadas comeca depois da abertura
SUBDIRS = 32                 # as subpastas de cada sistema que o folder_stamps olha


def strip(rows):
    """A lista sem o _system (o que se compara e se grava)."""
    return [{k: v for k, v in g.items() if k != "_system"} for g in rows]


class Library:
    """As pastas, os jogos e os filtros. reload() le de novo; changed() diz
    se alguma pasta mudou desde a ultima leitura."""

    def __init__(self):
        self.lock = threading.Lock()
        self.systems = parse_systems(cached("frontend-systems", lambda: setup("--systems")))
        self.filters = [FAVOURITES] + web.parse_filters(cached("frontend-filters", lambda: setup("--filters")))
        self.info = web.GameInfo()
        self.cache = {}            # chave -> lista de jogos
        # As listas da ultima vez (LISTS): a primeira leitura de cada sistema
        # vem delas, na hora; o disco e conferido depois (revalidate).
        self.from_disk = set()     # os sistemas que ja usaram a lista guardada
        self.checking = []         # os que ainda vao ser conferidos
        self.checker = False
        self.epoch = 0             # muda quando o cache esvazia (uma lista lida antes nao entra)
        self.counts = load_counts()
        self.count_lock = threading.Lock()
        self.preload_job = None    # (romlists, count) que a pre-leitura ainda vai fazer
        self.preloading = False
        self.subs = self.sub_folders()
        self.stamps = saved_stamps()
        self.refreshing = False
        self.generation = 0        # muda a cada releitura (a tela refaz a lista)

    # As categorias: as pastas e o tile ALL de cada aba (todas as pastas dela
    # juntas, como a tela "Arcade" do Attract-Mode).
    def kinds(self):
        """As abas que tem sistemas, na ordem de KINDS: [(tipo, nome, icone)]."""
        have = {system_kind(s) if "kind" not in s else s["kind"] for s in self.systems}
        return [k for k in KINDS if k[0] == "all" and self.systems or k[0] in have]

    def group(self, kind):
        """O tile ALL da aba: os sistemas dela juntos (so com dois ou mais)."""
        parts = [s for s in self.systems if kind == "all" or s.get("kind", system_kind(s)) == kind]
        if len(parts) < 2:
            return None
        # O nome diz a aba: ALL ARCADE, ALL CONSOLES, ALL COMPUTERS (na aba ALL, so ALL).
        label = next((t for k, t, _ in KINDS if k == kind), "")
        name = ARCADE_ALL if kind == "all" else "%s %s" % (ARCADE_ALL, label)
        return {"key": GROUP_KEYS[kind], "name": name, "logo": "", "kind": kind, "group": True,
                "arcade": all(s.get("arcade") for s in parts), "parts": parts}

    def categories(self, kind=None):
        """A tira de uma aba (kind): o tile ALL dela e os sistemas dela. Sem
        kind, todas: os tiles ALL de todas as abas e todos os sistemas (para
        achar uma categoria pela chave)."""
        if kind is not None:
            group = self.group(kind)
            mine = [s for s in self.systems if kind == "all" or s.get("kind", system_kind(s)) == kind]
            return ([group] if group else []) + mine
        rows = [g for g in (self.group(k) for k, _, _ in KINDS) if g]
        rows.extend(self.systems)
        return rows

    def favourites(self):
        try:
            return web.favourite_set(self.systems)
        except OSError:
            return set()

    def recent(self, games, count=RECENT_COUNT):
        """Os count jogos de games jogados por ultimo, do mais novo: o NOME.stat
        de cada um (stats_folder) e regravado a cada partida, e a data dele diz
        quando foi."""
        stamps = {}
        for system in {s["key"]: s for s in (g["_system"] for g in games)}.values():
            try:
                with os.scandir(web.stats_folder(system)) as entries:
                    for e in entries:
                        if e.name.endswith(".stat"):
                            stamps[(system["key"], e.name[:-5])] = e.stat().st_mtime
            except OSError:
                continue
        seen = [g for g in games if (g["_system"]["key"], g["Name"]) in stamps]
        seen.sort(key=lambda g: -stamps[(g["_system"]["key"], g["Name"])])
        return seen[:count]

    def games(self, category):
        """Os jogos da categoria, com o que a pessoa mudou e a pasta de cada um."""
        key = category["key"]
        with self.lock:
            if key in self.cache:
                return self.cache[key]
            epoch = self.epoch
        if "parts" in category:
            # Todas as de arcade juntas: as listas de cada pasta (as mesmas,
            # lidas uma vez so), pelo titulo.
            out = [g for system in category["parts"] for g in self.games(system)]
            out.sort(key=lambda e: (e.get("Title") or e["Name"]).lower())
            return self.keep(key, out, epoch)
        system = category
        saved = self.saved_list(system)
        if saved is not None:
            # No cache antes da conferencia: ela pode acabar antes desta
            # volta, e a guardada (a de antes) apagaria a nova.
            saved = self.keep(key, saved, epoch)
            self.revalidate(system)
            return saved
        rows = self.read_system(system)
        self.save_list(system, rows)
        return self.keep(key, rows, epoch)

    def read_system(self, system):
        """Os jogos do sistema lidos do disco (a pasta, a romlist, as
        estatisticas), com o que a pessoa mudou."""
        try:
            rows = web.games(system, self.favourites())
        except OSError:
            rows = []
        # Namco 246/256: as pastas com os .gz do archive.org viram o jogo
        # (a versao mais nova) e as outras versoes, extraidas ao escolher.
        if system.get("key") in fenamco.KEYS:
            try:
                rows = fenamco.merge(system, rows)
            except OSError:
                pass
        # As edicoes que existem: a pasta lida uma vez (abrir o .user.json de
        # cada jogo, quase nunca existente, eram milhares de open() por
        # sistema na conferencia de fundo, e a tela engasgava junto).
        have = self.edited_names(system, rows[0]["Name"]) if rows else set()
        for g in rows:
            g["_system"] = system
            if have is not None:
                path = self.edits_path(system, g["Name"]) if have else None
                if not path or os.path.basename(path) not in have:
                    continue
            edits = self.edits(system, g["Name"])
            if edits:
                g.update(edits)
                g["Edited"] = "1"
        return rows

    # ── As listas guardadas (abrir sem o LOADING THE GAMES) ──
    def list_path(self, system):
        name = re.sub(r"[^A-Za-z0-9._-]", "_", system["key"])
        return os.path.join(cache_dir(), LISTS, name + ".json")

    def saved_list(self, system):
        """A lista guardada do sistema, so na primeira vez de cada um (depois,
        o disco, como sempre); a conferencia com o disco, o games() poe na fila."""
        key = system["key"]
        with self.lock:
            done = self.__dict__.setdefault("from_disk", set())   # (uma Library sem o __init__: os testes)
            if key in done:
                return None
            done.add(key)
        try:
            with open(self.list_path(system), encoding="utf-8") as f:
                data = json.load(f)
            # A pasta mudou (um jogo posto ou tirado): o disco, ja.
            if (data.get("v") != LIST_VERSION or data.get("folder") != system.get("folder")
                    or data.get("stamp") != getattr(self, "stamps", {}).get(key)):
                return None
            rows = data["games"]
            if not isinstance(rows, list):
                return None
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return None
        favs = self.favourites()            # (os de agora: o arquivo e pequeno)
        for g in rows:
            g["_system"] = system
            if (key, g.get("Name")) in favs:
                g["Favourite"] = "1"
            else:
                g.pop("Favourite", None)
        return rows

    def save_list(self, system, rows):
        """Grava a lista lida (sem o _system) para a proxima vez."""
        data = {"v": LIST_VERSION, "folder": system.get("folder"), "stamp": getattr(self, "stamps", {}).get(system["key"]),
                "games": [{k: v for k, v in g.items() if k != "_system"} for g in rows]}
        try:
            folder = os.path.join(cache_dir(), LISTS)
            os.makedirs(folder, exist_ok=True)
            path = self.list_path(system)
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(data, f, separators=(",", ":"))
            os.replace(path + ".tmp", path)
        except (OSError, TypeError, ValueError):
            pass

    def revalidate(self, system):
        """Em segundo plano, um sistema de cada vez: le do disco e, se a lista
        mudou desde a guardada, troca a da memoria e grava a nova (a tela se
        refaz pelo generation, no mesmo jogo)."""
        with self.lock:
            self.__dict__.setdefault("checking", []).append(system)
            if getattr(self, "checker", False):
                return
            self.checker = True

        def work():
            time.sleep(CHECK_WAIT)            # (a abertura primeiro)
            while True:
                with self.lock:
                    if not self.checking:
                        self.checker = False
                        return
                    system = self.checking.pop(0)
                    epoch = self.epoch
                try:
                    rows = self.read_system(system)
                except Exception:  # uma pasta fora (o disco saiu): fica a guardada
                    continue
                key = system["key"]
                with self.lock:
                    old = self.cache.get(key)
                    same = old is not None and strip(old) == strip(rows)
                    if not same and self.epoch == epoch:
                        self.cache[key] = rows
                        for group in GROUP_KEYS.values():     # (os tiles ALL que a juntam)
                            self.cache.pop(group, None)
                        self.generation += 1
                if not same:
                    self.save_list(system, rows)
                time.sleep(PRELOAD_REST)

        threading.Thread(target=work, daemon=True).start()

    def keep(self, key, games, epoch):
        """Guarda a lista lida, se o cache nao esvaziou enquanto ela era lida
        (uma releitura ou um forget no meio: a lista seria a de antes)."""
        with self.lock:
            if self.epoch == epoch:
                self.cache[key] = games
        return games

    def forget(self, key=None):
        with self.lock:
            self.epoch += 1
            if key is None:
                self.cache.clear()
            else:
                self.cache.pop(key, None)
                for group in GROUP_KEYS.values():     # (os tiles ALL que a juntam)
                    self.cache.pop(group, None)

    # ── O numero de jogos de cada romlist e a pre-leitura ──
    def set_count(self, key, n):
        """Anota quantos jogos a lista da romlist mostra (o numero da tira),
        gravado em ~/.cache so quando muda."""
        with self.count_lock:
            if self.counts.get(key) == n:
                return
            self.counts[key] = n
            save_cache(COUNTS, json.dumps(self.counts, sort_keys=True))

    def preload(self, categories, count=None):
        """Em segundo plano, os jogos de cada romlist na ordem dada (as vizinhas
        na tira primeiro): escolher um sistema na tira abre a lista na hora.
        count(romlist), se dado, e o numero que a lista dela mostra
        (set_count). Um pedido novo no meio recomeca por ele."""
        with self.lock:
            self.preload_job = (list(categories), count)
            if self.preloading:
                return
            self.preloading = True

        def work():
            while True:
                with self.lock:
                    job, self.preload_job = self.preload_job, None
                    if job is None:
                        self.preloading = False
                        return
                cats, count = job
                for cat in cats:
                    if self.preload_job is not None:
                        break
                    try:
                        self.games(cat)
                        if count:
                            self.set_count(cat["key"], count(cat))
                        # A arte do sistema: a pasta de cada tipo listada aqui,
                        # nao no primeiro quadro da lista dele (a troca de sistema
                        # parava ate 0,15 s listando milhares de arquivos).
                        for kind in MEDIA_KINDS:
                            web.media_names(web.media_dir(kind, cat["key"]))
                    except Exception:  # uma pasta fora (o disco saiu): fica para a proxima
                        pass
                    time.sleep(PRELOAD_REST)

        threading.Thread(target=work, daemon=True).start()

    # ── O que a pessoa muda num jogo ──
    def edits_path(self, system, name):
        path = self.info.path(system["key"], name, "x")
        return path[:-len(".x.json")] + ".user.json" if path else None

    def edited_names(self, system, name):
        """Os .user.json da pasta do sistema (a do jogo name), num listdir;
        None sem saber (olhar jogo a jogo)."""
        try:
            path = self.edits_path(system, name)
        except Exception:
            return None
        try:
            return {f for f in os.listdir(os.path.dirname(path)) if f.endswith(".user.json")} if path else set()
        except OSError:
            return set()

    def edits(self, system, name):
        path = self.edits_path(system, name)
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            return {k: str(v) for k, v in data.items() if k in EDIT_FIELDS and v not in (None, "")}
        except (OSError, ValueError, TypeError):
            return {}

    def save_edits(self, game, changes):
        system = game["_system"]
        path = self.edits_path(system, game["Name"])
        if not path:
            return False
        data = self.edits(system, game["Name"])
        data.update({k: v for k, v in changes.items() if k in EDIT_FIELDS})
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
            os.replace(path + ".tmp", path)
        except OSError:
            return False
        game.update(data)
        game["Edited"] = "1"
        self.touched()
        return True

    def touched(self):
        """Um jogo mudou no lugar (editado, favorito, escondido): as listas
        filtradas guardadas pelo frontend (filtered) se refazem."""
        self.edit_gen = getattr(self, "edit_gen", 0) + 1

    def values(self, category, field):
        """Os valores que o campo ja tem nas listas (para o Classify)."""
        seen = {}
        for g in self.games(category):
            v = g.get(field)
            if v:
                seen[v] = seen.get(v, 0) + 1
        return sorted(seen, key=lambda v: (-seen[v], v.lower()))[:200]

    # ── Favoritos e vezes jogadas ──
    def set_favourite(self, game, on):
        try:
            on = web.set_favourite(self.systems, game["_system"], game["Name"], on)
        except OSError:
            return game.get("Favourite") == "1"
        if on:
            game["Favourite"] = "1"
        else:
            game.pop("Favourite", None)
        self.touched()
        return on

    # Os jogos escondidos (Tab > Hide this game): "pasta<TAB>jogo" por linha
    # em ~/.config/fliperos/hidden, junto dos favoritos. Os arquivos ficam;
    # o frontend so nao os mostra, e Tab > Hidden games os traz de volta.
    def hidden_path(self):
        return os.path.join(web.player_home(), ".config", "fliperos", "hidden")

    def hidden(self):
        if getattr(self, "_hidden", None) is None:
            try:
                with open(self.hidden_path(), encoding="utf-8") as f:
                    self._hidden = {tuple(line.rstrip("\n").split("\t", 1)) for line in f if "\t" in line}
            except OSError:
                self._hidden = set()
        return self._hidden

    def set_hidden(self, key, name, on):
        rows = set(self.hidden())
        rows.discard((key, name))
        if on:
            rows.add((key, name))
        path = self.hidden_path()
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                f.writelines("%s\t%s\n" % row for row in sorted(rows))
            os.replace(path + ".tmp", path)
        except OSError:
            return False
        self._hidden = rows
        self.touched()
        return True

    def hidden_games(self):
        """Os escondidos para a lista do Tab: (pasta, jogo, nome da pasta,
        titulo), pelo titulo."""
        out = []
        systems = {s["key"]: s for s in self.systems}
        for key, name in self.hidden():
            system = systems.get(key)
            title = name
            if system:
                title = next((g.get("Title") or name for g in self.games(system) if g["Name"] == name), name)
            out.append((key, name, (system or {}).get("name", key), title))
        return sorted(out, key=lambda r: r[3].lower())

    def played(self, game, seconds):
        """Uma partida a mais no stats do Attract-Mode (os filtros Most Played)."""
        system = game["_system"]
        folder = web.stats_folder(system)
        path = os.path.join(folder, game["Name"] + ".stat")
        count, total = web.play_stats(system).get(game["Name"], (0, 0))
        count, total = count + 1, total + int(seconds)
        try:
            os.makedirs(folder, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write("%d\n%d\n" % (count, total))
        except OSError:
            return
        game["PlayedCount"], game["PlayedTime"] = count, total

    def command(self, game):
        return web.game_command(game["_system"], game["Name"])

    def rom_files(self, game):
        """Os arquivos do jogo na pasta: a ROM e, no MAME, a pasta dos CHDs
        de mesmo nome. A arte em ~/media fica."""
        system = game["_system"]
        folder = system["folder"]
        out = []
        if game.get("file"):
            out.append(os.path.join(folder, game["file"]))
        chd = os.path.join(folder, game["Name"])
        if system.get("arcade") and os.path.isdir(chd) and not os.path.islink(chd):
            out.append(chd)
        return [p for p in out if os.path.lexists(p)]

    def merged_parent(self, game):
        """Um clone de set merged (sem arquivo seu: ele mora no zip do pai): o
        jogo pai, com arquivos na pasta. None num jogo com arquivo proprio, num
        pai ou num clone cujo pai nao esta na pasta. No Tab o clone mostra
        HIDE THIS CLONE e DELETE PARENT ROM (apagar e apagar o zip do pai, com
        todos os clones; esconder e so o clone)."""
        parent = game.get("CloneOf")
        if not parent or not game.get("_system") or self.rom_files(game):
            return None
        pg = next((g for g in self.games(game["_system"]) if g["Name"] == parent), None)
        return pg if pg and self.rom_files(pg) else None

    def delete(self, game):
        """Apaga o jogo da pasta (rom_files). Devolve quantos itens sairam;
        a lista e lida de novo (a pasta mudou: o frontend pede ao Setup as
        romlists novas, como com um jogo copiado)."""
        import shutil
        n = 0
        for path in self.rom_files(game):
            try:
                if os.path.isdir(path) and not os.path.islink(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)
                n += 1
            except OSError:
                pass
        if n:
            self.forget()
        return n

    # ── Midia ──
    def media(self, game, kind):
        """O arquivo de midia do jogo (o do set; o clone sem o dele usa o do
        pai), pela busca do painel web (a mesma nos dois)."""
        return web.media_file(game["_system"]["key"], (game["Name"], game.get("CloneOf")), kind, IMAGE_EXTS)

    def video(self, game):
        """O video do jogo (~/media/preview), o do set ou o do pai."""
        return web.media_file(game["_system"]["key"], (game["Name"], game.get("CloneOf")), "preview", VIDEO_EXTS)

    # ── Pastas que mudaram ──
    def sub_folders(self):
        """As subpastas de cada sistema (as primeiras SUBDIRS de cada um, para
        uma pasta de rede com muitas), listadas a cada leitura das pastas e nao
        a cada conferencia: uma subpasta nova muda a data da pasta de cima."""
        subs = []
        for s in self.systems:
            try:
                with os.scandir(s["folder"]) as entries:
                    found = [e.path for e in entries if not e.name.startswith(".") and e.is_dir()]
            except OSError:
                continue
            subs.extend(sorted(found)[:SUBDIRS])
        return subs

    def folder_stamps(self):
        out = {}
        # Uma pasta da rede que responde (ou deixou de responder): os sistemas
        # dela nao estao na lista de um boot antes da rede, e voltam sozinhos.
        for where, _ in web.netshare_mounts():
            out["net:" + where] = not web.netshare_offline(where)
        for s in self.systems:
            try:
                out[s["key"]] = os.stat(s["folder"]).st_mtime
            except OSError:
                out[s["key"]] = None
        # Os jogos numa subpasta (o FBNeo: arcade/, nes/...) nao mudam a data
        # da pasta do sistema: as subpastas tambem contam.
        for path in self.subs:
            try:
                out["sub:" + path] = os.stat(path).st_mtime
            except OSError:
                out["sub:" + path] = None
        # As pastas ainda sem jogos (o --systems so traz as com jogos): as
        # mesmas que o scraper_detect olha. Jogos copiados numa pasta vazia
        # (ou uma pasta nova) refazem as listas sem reabrir o frontend.
        roms = os.path.join(web.player_home(), "roms")
        for parent in (roms, os.path.join(roms, "retroarch")):
            try:
                with os.scandir(parent) as entries:
                    for e in entries:
                        if e.is_dir():
                            out["dir:" + e.path] = e.stat().st_mtime
            except OSError:
                continue
        try:
            out["dir:" + os.path.join(roms, "openbor", "Paks")] = os.stat(os.path.join(roms, "openbor", "Paks")).st_mtime
        except OSError:
            pass
        return out

    def changed(self):
        """As chaves das pastas que mudaram (jogos postos ou tirados)."""
        now = self.folder_stamps()
        keys = [k for k, v in now.items() if self.stamps.get(k) != v]
        self.stamps = now
        return keys

    def refresh(self, done=None):
        """Em segundo plano: o Setup refaz as listas (as de arcade pelo XML do
        MAME) e confere as pastas e os filtros; depois o frontend relê."""
        if self.refreshing:
            return
        self.refreshing = True

        def work():
            # As datas das pastas de ANTES de refazer: o que chegar enquanto o
            # Setup trabalha (o Samba copiando, o XML do GroovyMAME leva 10 s
            # ou mais) fica de fora da foto e a conferencia seguinte o ve.
            # Tiradas depois, esses jogos so entravam quando outra pasta mudava.
            before = self.folder_stamps()
            try:
                setup("--romlists", timeout=900)
                systems = parse_systems(save_cache("frontend-systems", setup("--systems")))
                filters = web.parse_filters(save_cache("frontend-filters", setup("--filters")))
                with self.lock:
                    if systems:
                        self.systems = systems
                    if filters:
                        self.filters = [FAVOURITES] + filters
                    self.cache.clear()
                    self.epoch += 1
                    self.generation += 1
                self.subs = self.sub_folders()
                # (uma pasta que so apareceu agora: a data de agora)
                self.stamps = {k: before.get(k, v) for k, v in self.folder_stamps().items()}
                save_cache(STAMPS, json.dumps(self.stamps, sort_keys=True))
            finally:
                self.refreshing = False
                if done:
                    done()

        threading.Thread(target=work, daemon=True).start()


# ── Clones ─────────────────────────────────────────────────────────

def tree(games):
    """A lista com os clones debaixo do pai: [(jogo, clones)]. Um clone cujo
    pai nao esta na lista fica sozinho."""
    by_name = {g["Name"]: g for g in games}
    children = {}
    for g in games:
        parent = g.get("CloneOf")
        if parent and parent in by_name and parent != g["Name"]:
            children.setdefault(parent, []).append(g)
    out = []
    for g in games:
        parent = g.get("CloneOf")
        if parent and parent in by_name and parent != g["Name"]:
            continue
        out.append((g, children.get(g["Name"], [])))
    return out


def variant(clone, parent):
    """O que muda no nome do clone em relacao ao pai: o que esta entre
    parenteses e o pai nao tem (a regiao, o set, bootleg). Um hack ou
    bootleg com nome proprio ("The King of Fighters 2002 Plus", "Crouching
    Tiger Hidden Dragon 2003") mostra o titulo inteiro: so os parenteses
    perdiam o nome dele."""
    # (o nome No-Intro tem a regiao; o titulo do Scraper, "The 7th Saga", nao)
    title = clone.get("NoIntro") or clone.get("Title") or clone["Name"]
    theirs = (parent.get("NoIntro") if clone.get("NoIntro") else None) or parent.get("Title") or ""
    short = title.split(" (")[0]
    if short != theirs.split(" (")[0]:
        return title
    own = re.findall(r"\(([^()]*)\)", title)
    theirs = set(re.findall(r"\(([^()]*)\)", theirs))
    parts = [p for p in own if p not in theirs]
    return ", ".join(parts) if parts else clone["Name"]


def short_title(game):
    """O titulo sem os parenteses e sem o segundo nome ("A / B")."""
    title = game.get("Title") or game["Name"]
    return title.split(" (")[0].split(" / ")[0].strip() or title


def first_letter(game):
    c = short_title(game)[:1].upper()
    return c if "A" <= c <= "Z" else "#"


# ── Scrape de um jogo ──────────────────────────────────────────────

# O logo de um set no Arcade Database: o endereco de hoje e o de antes.
ADB_DECALS = ("%s/media/mame/machines/%s/decal", "%s/media/mame.current/decals/%s.png")


def media_bytes_ok(data, path):
    """Os bytes sao mesmo do tipo do arquivo? Um site que nao tem a imagem
    pode responder 200 com a sua pagina HTML (o Arcade Database devolve a
    pagina inicial para um set que nao conhece): gravada como .png, o tema
    mostrava uma imagem quebrada e o scrape nunca mais buscava (o arquivo
    "existia"). Imagem: PNG, JPEG, GIF, WebP ou BMP; video: MP4/MOV (ftyp),
    WebM/MKV (EBML) ou AVI."""
    ext = os.path.splitext(path)[1].lower()
    head = data[:16]
    if ext in VIDEO_EXTS:
        return head[4:8] == b"ftyp" or head[:4] == b"\x1a\x45\xdf\xa3" or (head[:4] == b"RIFF" and head[8:12] == b"AVI ")
    return (head[:8] == b"\x89PNG\r\n\x1a\n" or head[:3] == b"\xff\xd8\xff" or head[:6] in (b"GIF87a", b"GIF89a")
            or (head[:4] == b"RIFF" and head[8:12] == b"WEBP") or head[:2] == b"BM")


def download(url, path):
    import urllib.request
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "FliperOS frontend"})
        with urllib.request.urlopen(req, timeout=20) as res:
            data = web.http_body(res, 16 << 20)
        if len(data) < 64 or not media_bytes_ok(data, path):
            return False
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "wb") as f:
            f.write(data)
        os.replace(path + ".tmp", path)
        return True
    except (OSError, ValueError):
        return False


# ── Os pacotes de arte do archive.org ──────────────────────────────
# Os mesmos do Setup > Games > Scraper > Art packs by torrent
# (config/fliperos-media-torrents): o logo e o video que o Arcade Database
# nao tem para o jogo saem dali, um arquivo so, pelo HTTP do archive.org,
# sem baixar o pacote. A lista de arquivos de cada pacote (e a de dentro
# de cada .zip de letra) fica guardada em ~/.cache/fliperos/archive.
PACKS_FILE = os.environ.get("FLIPEROS_MEDIA_TORRENTS", "/usr/local/share/fliperos/media-torrents")
ARCHIVE = os.environ.get("FLIPEROS_ARCHIVE_URL", "https://archive.org")
PACK_EXTS = {"logo": (".png", ".jpg"), "preview": VIDEO_EXTS}
LISTING_DAYS = 30


def art_packs(system, kind):
    """Os pacotes (id) do tipo de arte para a pasta do jogo."""
    out = []
    try:
        with open(PACKS_FILE, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return out
    key = system["key"]
    for line in lines:
        parts = line.split("\t")
        if len(parts) < 4 or line.startswith("#") or parts[1] != kind:
            continue
        folders = parts[2].split(",")
        if (key in folders or ("@arcade" in folders and system.get("arcade"))
                or ("@arcade-cores" in folders and system.get("arcade")
                    and system.get("emu", key).startswith("retroarch/"))):
            m = re.search(r"/download/([^/]+)/", parts[3])
            if m:
                out.append(m.group(1))
    return out


def fetch_text(url, cache_name):
    """O texto do endereco, guardado LISTING_DAYS dias."""
    import urllib.request
    path = os.path.join(web.player_home(), ".cache", "fliperos", "archive", cache_name)
    try:
        if time.time() - os.path.getmtime(path) < LISTING_DAYS * 86400:
            with open(path, encoding="utf-8") as f:
                return f.read()
    except OSError:
        pass
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "FliperOS frontend"})
        with urllib.request.urlopen(req, timeout=30) as res:
            text = web.http_body(res, 32 << 20).decode("utf-8", "replace")
    except (OSError, ValueError):
        return None
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(path + ".tmp", path)
    except OSError:
        pass
    return text


def pack_file(item, names, exts, zipped_only=False):
    """O endereco do arquivo do jogo (um dos nomes) no pacote: solto, ou
    dentro do .zip da letra dele (o archive.org serve um arquivo de dentro
    do zip). None: o pacote nao tem. zipped_only: so o de dentro de um zip
    (os soltos vem pelo torrent do pacote)."""
    from urllib.parse import quote, unquote
    text = fetch_text("%s/metadata/%s/files" % (ARCHIVE, item), item + ".json")
    try:
        files = [f["name"] for f in json.loads(text or "{}").get("result", [])]
    except (ValueError, AttributeError, TypeError):
        return None
    loose = {}
    for name in files:
        stem, ext = os.path.splitext(os.path.basename(name))
        if ext.lower() in exts and not stem.endswith(".ia"):
            loose.setdefault(stem.lower(), name)
    zips = {os.path.splitext(n)[0].upper(): n for n in files if n.lower().endswith(".zip") and "/" not in n}
    for game in names:
        if game.lower() in loose:
            if zipped_only:
                return None
            return "%s/download/%s/%s" % (ARCHIVE, item, quote(loose[game.lower()]))
    for game in names:
        letter = game[:1].upper()
        zname = zips.get(letter) or (zips.get("#") if not letter.isalpha() else None)
        if not zname:
            continue
        listing = fetch_text("%s/download/%s/%s/" % (ARCHIVE, item, quote(zname)),
                             "%s-%s.html" % (item, re.sub(r"[^A-Za-z0-9]", "_", zname)))
        for href in re.findall(r'href="([^"]+)"', listing or ""):
            inner = href.rsplit("/", 1)[-1]
            stem, ext = os.path.splitext(unquote(inner).rsplit("/", 1)[-1])
            if stem.lower() == game.lower() and ext.lower() in exts:
                return "%s/download/%s/%s/%s" % (ARCHIVE, item, quote(zname), inner)
    return None


def pack_art(library, game, kinds, zipped_only=False):
    """O logo e o video do jogo dos pacotes do archive.org. Devolve
    quantos arquivos vieram."""
    system = game["_system"]
    names = [n for n in (game["Name"], game.get("CloneOf")) if n]
    got = 0
    for kind in kinds:
        exts = PACK_EXTS.get(kind)
        if not exts:
            continue
        for item in art_packs(system, kind):
            url = pack_file(item, names, exts, zipped_only)
            if not url:
                continue
            ext = os.path.splitext(url)[1].lower()
            target = os.path.join(web.player_home(), "media", kind, system["key"], game["Name"] + ext)
            if download(url, target):
                got += 1
                break
    return got


# O fallback do arcade (scrape): os repositorios do libretro-thumbnails com os
# nomes do MAME, na ordem. O do FBNeo nao tem logos.
ARCADE_THUMBS = ("MAME", "FBNeo - Arcade Games")


def arcade_thumbnails(game):
    """As imagens do libretro-thumbnails de um jogo de arcade (capa, tela, logo),
    pelo nome dele no MAME, como o RetroArch as procura."""
    from urllib.parse import quote
    title = (game.get("Title") or "").strip()
    if not title or title == game.get("Name"):
        return []
    name = quote(re.sub(r'[&*/:`<>?\\|"]', "_", title))
    out = []
    for repo in ARCADE_THUMBS:
        base = "%s/libretro-thumbnails/%s/master" % (web.THUMBS_URL, quote(repo.replace(" ", "_")))
        folders = [("boxart", "Named_Boxarts"), ("snap", "Named_Snaps")]
        if repo == "MAME":
            folders.append(("logo", "Named_Logos"))
        out += [{"kind": kind, "url": "%s/%s/%s.png" % (base, folder, name)} for kind, folder in folders]
    return out


def missing_art(library, game):
    """As midias que o jogo ainda nao tem (das que o scrape traz)."""
    out = [kind for kind in ("snap", "box", "marquee", "logo") if not library.media(game, kind)]
    if not library.video(game):
        out.append("preview")
    return out


def scrape(library, game, lang="en", only_missing=False, bulk=False):
    """As informacoes (salvas em ~/media/info), as imagens e o video do jogo
    em ~/media: do Arcade Database nos de arcade (a tela, o marquee, o flyer,
    o logo e o video curto), do libretro-thumbnails nos de console e, o logo
    e o video que faltarem, dos pacotes do archive.org. Devolve quantos
    arquivos novos vieram. only_missing: so o que falta (o scrape sozinho do
    frontend nao baixa de novo o que ja esta la). bulk: o scrape de todos os
    jogos (feharvest.py): os videos grandes do Arcade Database nao; dos
    pacotes, so o que esta dentro dos .zip de letra (os arquivos soltos vem
    pelo torrent; um zip de letra inteiro, de GB, por uns videos, nao)."""
    system = game["_system"]
    home = web.player_home()
    got = 0
    want = set(missing_art(library, game)) if only_missing else None
    if bulk and want is not None:
        want.discard("preview")
    if web.arcade_game(system, game):
        path = library.info.path(system["key"], game["Name"], lang)
        if path and os.path.exists(path):
            os.remove(path)            # pedido de novo: busca de verdade
        library.info.cache.clear()
        try:
            info, _ = library.info.arcade(system["key"], game["Name"], lang)
        except (OSError, ValueError, AttributeError):
            # Sem rede, o Arcade Database fora ou respondendo outra coisa: a
            # arte dos pacotes (abaixo) ainda vem.
            info = None
        for field, kind in (("url_image_ingame", "snap"), ("url_image_marquee", "marquee"),
                            ("url_image_flyer", "box"), ("url_video_shortplay", "preview")):
            url = (info or {}).get(field)
            if url and (want is None or kind in want) and not (bulk and kind == "preview"):
                # O video do Arcade Database vem de download_file.php?...: a
                # extensao do endereco nao serve (um .php nunca era achado).
                ext = os.path.splitext(url.split("?")[0])[1].lower()
                if ext not in (VIDEO_EXTS if kind == "preview" else IMAGE_EXTS):
                    ext = ".mp4" if kind == "preview" else ".png"
                target = os.path.join(home, "media", kind, system["key"], game["Name"] + ext)
                got += download(url, target)
        # O logo: o "decal" do Arcade Database (fora da API, o mesmo que o
        # Skyscraper busca), o do set ou o do pai. Desde 2026-11 ele fica ao
        # lado das imagens da API (media/mame/machines/SET/decal); o endereco
        # antigo (media/mame.current/decals) responde 403.
        if info and (want is None or "logo" in want):
            target = os.path.join(home, "media", "logo", system["key"], game["Name"] + ".png")
            from urllib.parse import quote
            names = [n for n in (game["Name"], game.get("CloneOf")) if n]
            if any(download(url % (web.ADB_ORIGIN, quote(n)), target)
                   for n in names for url in ADB_DECALS):
                got += 1
        got += 1 if info else 0
        # O que o Arcade Database nao deu (fora do ar, sem rede naquela hora, sem a
        # imagem): a tela, a capa e o logo do libretro-thumbnails do MAME, pelo nome
        # do jogo no MAME (o Title da lista: "Metal Slug 3 (NGM-2560)").
        missing = missing_art(library, game)
        for item in arcade_thumbnails(game):
            kind = {"boxart": "box", "snap": "snap", "logo": "logo"}.get(item["kind"])
            if kind in missing and (want is None or kind in want):
                target = os.path.join(home, "media", kind, system["key"], game["Name"] + ".png")
                if download(item["url"], target):
                    got += 1
                    missing.remove(kind)
    else:
        # O disco que e um jogo de arcade (o Neo Geo CD: web.adb_name): as
        # informacoes do set no Arcade Database, e o ano, o genero, os
        # jogadores e os botoes na lista; a arte e a do disco, abaixo.
        twin = web.adb_name(system, game)
        if twin:
            path = library.info.path(system["key"], twin, lang)
            if path and os.path.exists(path):
                os.remove(path)        # pedido de novo: busca de verdade
            library.info.cache.clear()
            try:
                info, _ = library.info.arcade(system["key"], twin, lang)
            except (OSError, ValueError, AttributeError):
                info = None
            if info:
                fields = web.adb_fields(info)
                web.merge_meta(system, game.get("file"), fields)
                # A lista aberta ja mostra (a proxima leitura vem do .meta).
                for field, value in fields.items():
                    if not game.get(field):
                        game[field] = value
                got += 1
        for item in web.thumbnails(system, game):
            kind = {"boxart": "box", "snap": "snap"}.get(item["kind"])
            if kind and (want is None or kind in want):
                target = os.path.join(home, "media", kind, system["key"], game["Name"] + ".png")
                got += download(item["url"], target)
    # O logo (e o video que o Arcade Database nao tinha) dos pacotes; no bulk,
    # os soltos vem pelo torrent deles (fliperos-setup --mediapacks auto).
    missing = missing_art(library, game)
    got += pack_art(library, game, [k for k in ("logo", "preview") if k in missing], zipped_only=bulk)
    return got
