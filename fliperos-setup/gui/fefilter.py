# O filtro do frontend (o botao 5): a busca de texto, os criterios que valem
# juntos (como o Custom Filter do MAME) e os jogos semelhantes a um. Sem tela:
# o feview.py e o sdk/pixel/view.js desenham o que Menu.view() da, o
# fliperos-frontend (pygame, e o Matchmaker, feito sobre ele) e o fliperos-ui
# (os temas em HTML) passam os botoes a Menu.act(). O painel web faz a mesma
# conta no navegador (sdk/gamefilter.js, o dos temas em HTML): tests/test_fefilter.py
# confere que os dois dao a mesma lista.
#
# O estado de uma romlist e um dict:
#   saved    sempre None: era o filtro do Setup (Favourites, Most Played, os
#            generos, fabricantes e anos), que as linhas do menu ja fazem;
#            clean() passa Favourites e Most Played para o PLAYED
#   q        o texto da busca
#   crit     {criterio: valor}
#   similar  "pasta:set" do jogo com que os outros se parecem (None: nenhum)
# No frontend.json ele fica em tres chaves, todas pela chave da romlist:
# filters (o saved) e control_filters (o crit de controle), as de antes, que os
# temas tambem leem, e criteria (o resto).

import re
import unicodedata

import fedata
import mmdata

SIMILAR_MAX = 30             # como o Arcadeflow
# O que se soma a conta do Arcadeflow (mmdata.similarity). Ano, controle e
# jogadores so contam num jogo que ja se parece no genero, na serie ou no
# nome: sozinhos, juntavam jogos sem relacao do mesmo fabricante.
SIMILAR_GENRE, SIMILAR_YEAR, SIMILAR_CONTROL, SIMILAR_PLAYERS = 6, 3, 3, 2
SIMILAR_YEARS, SIMILAR_TITLE = 3, 0.5
MOST_PLAYED = 25             # o MOST PLAYED: os mais jogados (como o filtro antigo)

# (criterio, o rotulo no menu, a ordem dos valores: "count" os com mais jogos
# antes, "value" pelo valor, ou a lista deles).
CRITERIA = (
    ("kind", "SYS. TYPE", tuple(k for k, _, _ in fedata.KINDS)),
    ("system", "SYSTEM", "count"),
    ("genre", "GENRE", "genre"),
    ("maker", "MAKER", "count"),
    ("year", "YEAR", "value"),
    ("series", "SERIES", "count"),
    ("players", "PLAYERS", "value"),
    ("buttons", "BUTTONS", "value"),
    ("control", "CONTROL", fedata.CONTROL_TYPES),
    ("rotation", "ROTATION", ("Horizontal", "Vertical")),
    ("status", "STATUS", ("good", "imperfect", "preliminary")),
    ("rating", "RATING", ("5", "4", "3", "2", "1")),
    ("region", "REGION", "count"),
    ("language", "LANGUAGE", "count"),
    ("clones", "CLONES", ("parents", "clones")),
    ("played", "PLAYED", ("favourites", "most", "played", "never")),
)
LABELS = {c: label for c, label, _ in CRITERIA}
ORDER = {c: order for c, _, order in CRITERIA}
TEXTS = {"clones": {"parents": "PARENTS ONLY", "clones": "CLONES ONLY"},
         "played": {"favourites": "FAVOURITES", "most": "MOST PLAYED", "played": "PLAYED", "never": "NEVER PLAYED"},
         "kind": {k: name for k, name, _ in fedata.KINDS}}


def fold(text):
    """O texto para a busca: sem acentos, em minusculas, so letras e numeros."""
    text = unicodedata.normalize("NFKD", str(text or "")).lower()
    return " ".join(re.sub(r"[\W_]+", " ", "".join(c for c in text if not unicodedata.combining(c))).split())


def last_int(text):
    """O numero de "2", "1-4" (o maior, o ultimo); None sem numero ou zero."""
    found = re.findall(r"\d+", str(text or ""))
    return int(found[-1]) or None if found else None


def makers(text):
    """Os fabricantes de "Eighting / Raizing (Capcom license)": um a um, sem
    o que esta entre parenteses."""
    parts = re.sub(r"\([^)]*\)?", "", text or "").split(" / ")
    return tuple(dict.fromkeys(p.strip() for p in parts if p.strip() and not p.strip().startswith("<")))


def genre_of(game):
    return (game.get("Category") or "").split(" / ")[0].strip()


def listed(text):
    return tuple(dict.fromkeys(p.strip() for p in (text or "").split(",") if p.strip()))


def values_of(criterion, game):
    """Os valores do jogo num criterio (nenhum, um ou mais)."""
    if criterion == "system":
        return (game["_system"]["key"],)
    if criterion == "kind":
        return (game["_system"].get("kind") or fedata.system_kind(game["_system"]),)
    if criterion == "genre":
        # O genero e o genero / subgenero, numa linha so (como a decada e o ano).
        top, text = genre_of(game), (game.get("Category") or "").strip()
        return ((top, text) if " / " in text else (top,)) if top else ()
    if criterion == "maker":
        return makers(game.get("Manufacturer"))
    if criterion == "year":
        year = str(game.get("Year") or "")[:4]
        if re.fullmatch(r"\d{4}", year):
            return (year[:3] + "0s", year)
        return (year[:3] + "0s",) if re.fullmatch(r"\d{3}.", year) else ()
    if criterion in ("players", "buttons"):
        n = last_int(game.get(criterion.capitalize()))
        return (str(n),) if n else ()
    if criterion == "control":
        return tuple(fedata.control_kinds(game))
    if criterion == "rotation":
        turn = str(game.get("Rotation") or "").lower()
        return (("Horizontal",) if turn in ("0", "180", "horizontal") else
                ("Vertical",) if turn in ("90", "270", "vertical") else ())
    if criterion == "status":
        return tuple(filter(None, ((game.get("Status") or "").lower(),)))
    if criterion == "series":
        return tuple(filter(None, ((game.get("Series") or "").strip(),)))
    if criterion == "rating":
        # As estrelas como o desenho as arredonda (feview.tiny_stars): "4" e
        # quatro ou mais.
        stars = int(((fedata.rate_of(game) or 0) + 5) // 20)
        return tuple(str(n) for n in range(stars, 0, -1))
    if criterion in ("region", "language"):
        return listed(game.get(criterion.capitalize()))
    if criterion == "clones":
        return ("clones",) if game.get("CloneOf") else ("parents",)
    if criterion == "played":
        fav = ("favourites",) if game.get("Favourite") == "1" else ()
        return fav + (("played",) if fedata.number(game.get("PlayedCount")) > 0 else ("never",))
    return ()


def play_time(game):
    return fedata.number(game.get("PlayedTime")) or fedata.number(game.get("PlayedCount"))


def game_id(game):
    return "%s:%s" % (game["_system"]["key"], game["Name"])


# ── O estado e o frontend.json ─────────────────────────────────────

def clean(state):
    """Um estado certo a partir de qualquer coisa (o frontend.json, um tema)."""
    state = state if isinstance(state, dict) else {}
    crit = dict(state["crit"]) if isinstance(state.get("crit"), dict) else {}
    # (de antes: a CATEGORY virou o subgenero do GENRE, e o filtro do Setup
    # deixou de ser uma linha: Favourites e Most Played vao para o PLAYED)
    if crit.get("category") and not crit.get("genre"):
        crit["genre"] = crit["category"]
    saved = str(state.get("saved") or "").lower()
    if saved in ("favourites", "most played") and not crit.get("played"):
        crit["played"] = "favourites" if saved == "favourites" else "most"
    return {"saved": None,
            "q": state["q"][:60] if isinstance(state.get("q"), str) else "",
            "crit": {c: v for c, v in crit.items() if c in LABELS and isinstance(v, str) and v},
            "similar": state["similar"] if isinstance(state.get("similar"), str) and state["similar"] else None}


def join(saved, control, rest):
    """O estado a partir das tres partes do frontend.json."""
    state = clean(dict(rest or {}, saved=saved) if isinstance(rest, dict) else {"saved": saved})
    state["crit"].pop("control", None)
    if isinstance(control, str) and control:
        state["crit"]["control"] = control
    return state


def split(state):
    """(filters, control_filters, criteria) de um estado: None onde nao ha nada."""
    rest = {k: v for k, v in (("q", state["q"]), ("similar", state["similar"]),
                              ("crit", {c: v for c, v in state["crit"].items() if c != "control"})) if v}
    return state["saved"], state["crit"].get("control"), rest or None


def frozen(state):
    return (state["saved"], state["q"], state["similar"], tuple(sorted(state["crit"].items())))


def active(state):
    return bool(state["saved"] or state["q"].strip() or state["crit"] or state["similar"])


# ── Os jogos de uma romlist ────────────────────────────────────────

class Index:
    """Os jogos de uma romlist com os valores de cada criterio e o texto da
    busca, calculados uma vez: cada tecla da busca nao le tudo de novo. Vale
    enquanto a lista for a mesma (quem a guarda confere)."""

    def __init__(self, games, filters=(), group=None):
        self.games = games
        self.filters = {f["name"]: f for f in filters}
        self.default = next((f for f in filters if f["name"].lower() == "all games"), None)
        # As linhas de sistema: as duas no ALL de todos, so o sistema no ALL
        # de uma aba (ela ja e o tipo) e nenhuma na lista de um sistema.
        hide = () if group == "all" else ("kind",) if group else ("kind", "system")
        self.criteria = [c for c, _, _ in CRITERIA if c not in hide]
        self.columns, self.bases, self.scores = {}, {}, {}
        self.texts = self.family = None

    def column(self, criterion):
        col = self.columns.get(criterion)
        if col is None:
            col = self.columns[criterion] = [values_of(criterion, g) for g in self.games]
            if criterion == "played":
                # MOST PLAYED: os MOST_PLAYED jogados ha mais tempo nesta lista.
                ranked = sorted((i for i, g in enumerate(self.games) if play_time(g) > 0),
                                key=lambda i: -play_time(self.games[i]))[:MOST_PLAYED]
                for i in ranked:
                    col[i] += ("most",)
        return col

    def base(self, saved):
        """As posicoes que o filtro do Setup deixa, na ordem dele."""
        flt = self.filters.get(saved) or self.default
        name = flt["name"] if flt else None
        if name not in self.bases:
            at = {id(g): i for i, g in enumerate(self.games)}
            self.bases[name] = [at[id(g)] for g in fedata.apply_filter(self.games, flt)]
        return self.bases[name]

    def found(self, q):
        """Um teste da posicao: todas as palavras da busca no nome, no set, no
        fabricante ou no ano."""
        words = fold(q).split()
        if not words:
            return None
        if self.texts is None:
            self.texts = [fold(" ".join(str(g.get(f) or "") for f in ("Title", "Name", "Manufacturer", "Year")))
                          for g in self.games]
        texts = self.texts
        return lambda i: all(w in texts[i] for w in words)

    def passing(self, state, without=()):
        """As posicoes que passam em tudo menos nos criterios de without."""
        out = self.base(state["saved"] if "saved" not in without else None)
        for criterion, value in state["crit"].items():
            if criterion in self.criteria and criterion not in without:
                col = self.column(criterion)
                out = [i for i in out if value in col[i]]
        test = self.found(state["q"])
        return [i for i in out if test(i)] if test else out

    def seed(self, similar):
        return next((g for g in self.games if game_id(g) == similar), None) if similar else None

    def scored(self, similar):
        """{posicao: pontos} dos jogos parecidos com o de id similar. Os clones
        ficam de fora (entram com o pai) e a familia do proprio jogo tambem."""
        if similar not in self.scores:
            seed, out = self.seed(similar), {}
            if seed is not None:
                names = {(g["_system"]["key"], g["Name"]) for g in self.games}
                family = seed.get("CloneOf") or seed["Name"]
                for i, g in enumerate(self.games):
                    key = g["_system"]["key"]
                    if g.get("CloneOf") and (key, g["CloneOf"]) in names:
                        continue
                    if key == seed["_system"]["key"] and family in (g["Name"], g.get("CloneOf")):
                        continue
                    points = similarity(seed, g)
                    if points >= mmdata.SIMILAR_MIN:
                        out[i] = points
            self.scores[similar] = out
        return self.scores[similar]

    def apply(self, state):
        """Os jogos do estado. Com semelhantes: os SIMILAR_MAX mais parecidos,
        o mais parecido antes, cada um com os clones dele. No MOST PLAYED, o
        mais jogado antes."""
        found = self.passing(state)
        if state["crit"].get("played") == "most" and "played" in self.criteria:
            found = sorted(found, key=lambda i: -play_time(self.games[i]))
        if state["similar"] and self.seed(state["similar"]) is not None:
            points = self.scored(state["similar"])
            best = sorted((i for i in found if i in points),
                          key=lambda i: (-points[i], (self.games[i].get("Title") or self.games[i]["Name"]).lower()))
            best = best[:SIMILAR_MAX]
            parents = {(self.games[i]["_system"]["key"], self.games[i]["Name"]): [] for i in best}
            for i in found:
                g = self.games[i]
                clones = parents.get((g["_system"]["key"], g.get("CloneOf")))
                if clones is not None and g["CloneOf"] != g["Name"]:
                    clones.append(i)
            found = [i for b in best
                     for i in [b] + parents[(self.games[b]["_system"]["key"], self.games[b]["Name"])]]
        return [self.games[i] for i in found]

    def text(self, criterion, value):
        """O valor como aparece na tela."""
        if criterion == "system":
            system = next((g["_system"] for g in self.games if g["_system"]["key"] == value), None)
            return ((system or {}).get("name") or value).upper()
        if criterion == "players":
            return value + (" PLAYER" if value == "1" else " PLAYERS")
        if criterion == "rating":
            return value + (" STARS" if value == "5" else "+ STARS")
        if criterion == "buttons":
            return value + (" BUTTON" if value == "1" else " BUTTONS")
        return (TEXTS.get(criterion, {}).get(value) or value).upper()

    def rows(self, state):
        """Os criterios que separam alguma coisa nesta lista (e os em uso)."""
        out = []
        for criterion in self.criteria:
            seen, full = set(), True
            for values in self.column(criterion):
                seen.update(values)
                full = full and bool(values)
                if len(seen) > 1 or (seen and not full):
                    break
            if criterion in state["crit"] or len(seen) > 1 or (seen and not full):
                out.append(criterion)
        return out

    def parents(self, i):
        """As posicoes dos pais possiveis do jogo i, pelo nome, como o
        fedata.tree (o mesmo nome pode estar em dois sistemas)."""
        if self.family is None:
            at = {}
            for j, g in enumerate(self.games):
                at.setdefault(g["Name"], []).append(j)
            self.family = [at.get(g.get("CloneOf"), ()) if g.get("CloneOf") != g["Name"] else () for g in self.games]
        return self.family[i]

    def like(self, found, state):
        """As posicoes de found que os semelhantes em uso deixam."""
        if not state["similar"] or self.seed(state["similar"]) is None:
            return found
        points = self.scored(state["similar"])
        return [i for i in found if i in points or any(p in points for p in self.parents(i))]

    def values(self, state, criterion):
        """[(valor, quantos jogos)]: contados com os outros criterios valendo,
        entao nenhum leva a uma lista vazia (o em uso fica, mesmo com zero).
        Um clone com o pai no mesmo valor nao conta, como no total do menu."""
        # (o tipo de sistema troca o sistema junto: set_value)
        count, col = {}, self.column(criterion)
        found = self.like(self.passing(state, (criterion, "system") if criterion == "kind" else (criterion,)), state)
        kept = set(found)
        for i in found:
            above = [col[p] for p in self.parents(i) if p in kept]
            for v in col[i]:
                if not any(v in values for values in above):
                    count[v] = count.get(v, 0) + 1
        if state["crit"].get(criterion):
            count.setdefault(state["crit"][criterion], 0)
        order = ORDER[criterion]
        if order == "genre":
            # o genero, com mais jogos antes, e logo abaixo os subgeneros dele
            def key(v):
                top, _, rest = v.partition(" / ")
                return (-count.get(top, 0), top.lower(), bool(rest), -count[v], v.lower())
        elif order == "count":
            key = lambda v: (-count[v], v.lower())
        elif order == "value":
            # (a decada antes dos anos dela: "1990s", "1990", "1991"...)
            key = lambda v: (last_int(v) or 0, not v.endswith("s"))
        else:
            key = lambda v: (order.index(v) if v in order else len(order), v)
        return [(v, count[v]) for v in sorted(count, key=key)]

    def set_value(self, state, criterion, value):
        if value is None:
            state["crit"].pop(criterion, None)
        else:
            state["crit"][criterion] = value
        if criterion == "kind" and value and state["crit"].get("system"):
            system = state["crit"]["system"]
            kinds = {g["_system"]["key"]: k for g, (k,) in zip(self.games, self.column("kind"))}
            if kinds.get(system) != value:
                del state["crit"]["system"]

    def chips(self, state):
        """[(o que e, o texto)] do que esta em uso, na ordem do menu."""
        out = []
        if state["similar"]:
            seed = self.seed(state["similar"])
            if seed is not None:
                out.append(("similar", "LIKE " + fedata.short_title(seed).upper()))
        if state["q"].strip():
            out.append(("q", "'%s'" % state["q"].strip().upper()))
        out.extend((c, self.text(c, state["crit"][c])) for c in self.criteria if state["crit"].get(c))
        return out


def similarity(a, b):
    """O quanto o jogo b se parece com o a: a conta do Arcadeflow (a do
    Matchmaker) com o genero, a epoca, o controle e os jogadores."""
    meta = [dict(Title=g.get("Title"), Series=g.get("Series"), Category=g.get("Category"),
                 Manufacturer=g.get("Manufacturer"), System=g["_system"].get("name")) for g in (a, b)]
    points = mmdata.similarity(*meta)
    genre = bool(genre_of(a)) and genre_of(a) == genre_of(b)
    if genre and a.get("Category") != b.get("Category"):
        points += SIMILAR_GENRE
    if not (genre or (a.get("Series") and a.get("Series") == b.get("Series"))
            or mmdata.simtitle(a.get("Title"), b.get("Title")) >= SIMILAR_TITLE):
        return points
    years = [last_int(str(g.get("Year") or "")[:4]) for g in (a, b)]
    if all(y and y > 1900 for y in years) and abs(years[0] - years[1]) <= SIMILAR_YEARS:
        points += SIMILAR_YEAR
    if fedata.control_kinds(a) & fedata.control_kinds(b):
        points += SIMILAR_CONTROL
    players = [last_int(g.get("Players")) for g in (a, b)]
    if players[0] and players[0] == players[1]:
        points += SIMILAR_PLAYERS
    return points


def value_label(index, criterion, value):
    """Um valor na lista do menu: o subgenero recuado debaixo do genero."""
    if criterion == "genre" and " / " in value:
        return "  " + value.partition(" / ")[2].upper()
    return index.text(criterion, value)


# ── O menu ─────────────────────────────────────────────────────────

KEYS = ("1234567890", "QWERTYUIOP", "ASDFGHJKL-", "ZXCVBNM.:/")
KEYS_LAST = ("SPACE", "DELETE", "OK")
WINDOW = 40              # os valores que view() da em volta do escolhido (a lista pode ter mil)


class Menu:
    """O menu aberto. act(botao) anda nele e devolve "close" (fechar),
    "changed" (o estado mudou: refazer a lista) ou None; view() e o que o
    desenho precisa, so com textos e numeros (vai em JSON para os temas).

    Tres niveis: "rows" (as etiquetas do que esta em uso, sel -1, e as linhas),
    "values" (os valores de um criterio) e "keys" (o teclado da busca).
    wide: a dialog de tres colunas, que mostra os valores do criterio sob o
    cursor e os primeiros jogos do resultado."""

    def __init__(self, index, state, seed=None, wide=False):
        self.index, self.state, self.wide = index, clean(state), wide
        # O jogo do SIMILAR TO: o escolhido ao abrir, ou o que ja esta em uso.
        found = index.seed(self.state["similar"])
        self.seed = found or seed
        if found is None:
            self.state["similar"] = None     # (um jogo que saiu da lista)
        self.level, self.sel, self.chip = "rows", 0, 0
        self.vsel, self.vals, self.key = 0, [], (1, 0)
        self.refresh()

    def refresh(self):
        self.chips = self.index.chips(self.state)
        self.lines = (["q"] + self.index.rows(self.state)
                      + (["similar"] if self.seed is not None else []) + ["clear"])
        games = self.index.apply(self.state)
        tree = fedata.tree(games)
        self.count = len(tree)
        self.games = [fedata.short_title(g).upper() for g, _ in tree[:WINDOW]] if self.wide else []
        if not self.chips:
            self.sel = max(self.sel, 0)
        self.sel = min(self.sel, len(self.lines) - 1)
        self.chip = max(0, min(self.chip, len(self.chips) - 1))

    @property
    def typing(self):
        return self.level == "keys"

    def changed(self):
        self.refresh()
        return "changed"

    def act(self, a):
        return getattr(self, "act_" + self.level)(a)

    def act_rows(self, a):
        first = -1 if self.chips else 0
        n = len(self.lines)
        if a in ("up", "down"):
            self.sel = first + (self.sel - first + (1 if a == "down" else -1)) % (n - first)
        elif a in ("b3", "b6"):
            self.sel = max(first, min(n - 1, self.sel + (-8 if a == "b3" else 8)))
        elif a in ("left", "right") and self.sel < 0:
            self.chip = (self.chip + (1 if a == "right" else -1)) % len(self.chips)
        elif a in ("b2", "b5", "esc"):
            return "close"
        elif a == "b1":
            if self.sel < 0:
                self.drop(self.chips[self.chip][0])
                return self.changed()
            line = self.lines[self.sel]
            if line == "clear":
                if not active(self.state):
                    return None
                self.state = clean({})
                return self.changed()
            if line == "similar":
                self.state["similar"] = None if self.state["similar"] else game_id(self.seed)
                return self.changed()
            if line == "q":
                self.level, self.key = "keys", (1, 0)
            else:
                self.open_values(line)
        return None

    def drop(self, what):
        if what == "similar":
            self.state[what] = None
        elif what == "q":
            self.state["q"] = ""
        else:
            self.state["crit"].pop(what, None)

    def open_values(self, criterion):
        self.level = "values"
        self.load_values(criterion)

    def load_values(self, criterion):
        self.vals = [(None, None)] + self.index.values(self.state, criterion)
        now = self.state["crit"].get(criterion)
        self.vsel = next((i for i, (v, _) in enumerate(self.vals) if v == now), 0)

    def act_values(self, a):
        n = len(self.vals)
        if a in ("up", "down"):
            self.vsel = (self.vsel + (1 if a == "down" else -1)) % n
        elif a in ("b3", "b6"):
            self.vsel = max(0, min(n - 1, self.vsel + (-10 if a == "b3" else 10)))
        elif a in ("b2", "b5", "esc"):
            self.level = "rows"
        elif a == "b1":
            line = self.lines[self.sel]
            self.index.set_value(self.state, line, self.vals[self.vsel][0])
            self.level = "rows"
            self.refresh()
            self.sel = self.lines.index(line) if line in self.lines else 0
            return "changed"
        return None

    def act_keys(self, a):
        r, c = self.key
        before = self.state["q"]
        if a.startswith("char:"):
            self.state["q"] += a[5:]
            # (com um teclado de verdade, o Enter confirma)
            r, c = len(KEYS), 2
        elif a == "backspace":
            self.state["q"] = before[:-1]
        elif a in ("up", "down"):
            down, rows = a == "down", len(KEYS) + 1
            nr = (r + (1 if down else -1)) % rows
            if nr == len(KEYS):
                c = min(2, c * 3 // 10)
            elif r == len(KEYS):
                c = (0, 4, 8)[c]
            r = nr
        elif a in ("left", "right"):
            c = (c + (1 if a == "right" else -1)) % (10 if r < len(KEYS) else 3)
        elif a == "b1":
            if r < len(KEYS):
                self.state["q"] += KEYS[r][c]
            elif c == 0:
                self.state["q"] += " "
            elif c == 1:
                self.state["q"] = before[:-1]
            else:
                self.level = "rows"
        elif a in ("b2", "b5", "esc"):
            self.level = "rows"
        self.key = (r, c)
        self.state["q"] = self.state["q"][:60]
        return self.changed() if self.state["q"] != before else None

    def line_view(self, line):
        """(o rotulo, o valor em uso)"""
        if line == "q":
            return "SEARCH", self.state["q"].strip().upper()
        if line == "similar":
            return "SIMILAR TO", fedata.short_title(self.seed).upper()
        if line == "clear":
            return "CLEAR ALL", ""
        value = self.state["crit"].get(line)
        return LABELS[line], self.index.text(line, value) if value else ""

    def view(self):
        rows = []
        for line in self.lines:
            label, value = self.line_view(line)
            rows.append({"id": line, "label": label, "value": value,
                         "on": bool(self.state["similar"] if line == "similar" else value)})
        line = self.lines[self.sel] if self.sel >= 0 else None
        out = {"level": self.level, "sel": self.sel, "chip": self.chip, "count": self.count,
               "chips": [t for _, t in self.chips], "rows": rows, "q": self.state["q"].upper(),
               "keys": KEYS, "last": KEYS_LAST, "key": list(self.key)}
        if self.wide:
            out["games"] = self.games
            out["hint"] = {"q": "TYPE A PART OF THE NAME, THE SET, THE MAKER OR THE YEAR",
                           "similar": "THE %d GAMES MOST LIKE %s: GENRE, SERIES, MAKER, YEAR AND CONTROLS"
                                      % (SIMILAR_MAX, fedata.short_title(self.seed).upper() if self.seed else ""),
                           "clear": "TAKE ALL THE FILTERS OFF"}.get(line, "")
            if self.level == "rows" and line not in (None, "q", "similar", "clear"):
                self.load_values(line)
        if self.level == "values" or (self.wide and line not in (None, "q", "similar", "clear")):
            now = self.state["crit"].get(line)
            first = max(0, self.vsel - WINDOW)
            out.update(title=rows[self.sel]["label"], vsel=self.vsel, first=first, total=len(self.vals),
                       values=[{"label": "ANY" if v is None else value_label(self.index, line, v), "count": n, "on": v == now}
                               for v, n in self.vals[first:self.vsel + WINDOW + 1]])
        return out
