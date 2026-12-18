# Os dados do Matchmaker, sem pygame: as paginas (uma por emulador ou core
# que joga online), o id de cada jogo para o servidor e as linhas do lobby de
# um jogo. A lista de cada pagina e a do frontend (o Matchmaker herda a classe
# dele) com o ONLINE NOW no alto.
#
# Paginas por emulador ou core, nunca por "arcade": GroovyMAME (pasta mame),
# hbgroovymame (hbmame), cada core do RetroArch que faz net play
# ("deterministic", o rollback do proprio RetroArch) e, do Flycast, um por
# sistema como no frontend (Naomi, Naomi 2, Atomiswave e Dreamcast, cada um
# com o seu logotipo; o id online dos jogos e o do sistema: "naomi:mvsc2").

import re
import zlib

GAME_ID = re.compile(r"^[a-z0-9_.-]{1,24}:[a-z0-9_.-]{1,40}$")
PRETTY = {"fbneo": "FBNEO", "snes9x": "SNES9X", "genesis_plus_gx": "GENESIS PLUS GX", "fceumm": "FCEUMM",
          "mgba": "MGBA", "pcsx_rearmed": "PCSX REARMED"}
FLYCAST_SYSTEMS = ("naomi", "naomi2", "atomiswave", "dreamcast")
FLYCAST_NAMES = {"naomi": "NAOMI", "naomi2": "NAOMI 2", "atomiswave": "ATOMISWAVE", "dreamcast": "DREAMCAST"}
# Os jogos de console sem nome de set (o Dreamcast: "Marvel vs. Capcom 2 (USA)"):
# o id vem do nome do arquivo em minusculas, o resto vira "_"; comprido, os
# primeiros 33 e um pedaco do crc32 do nome inteiro (USA e Japan nao se juntam).
SLUG_SYSTEMS = ("dreamcast",)
SLUG_MAX = 40


def page_of(system, netplay_core=None):
    """(chave, nome) da pagina de um sistema do fedata, ou None se ele nao joga online.
    Vale o que abre os jogos (emu): o snes de um Batocera filesystem com o
    Snes9x esta na pagina do Snes9x."""
    key = system.get("emu") or system.get("key", "")
    if key == "mame":
        return "mame", "GROOVYMAME"
    if key == "hbmame":
        return "hbmame", "HBGROOVYMAME"
    if key == "fbneo":
        # O FBNeo standalone (o do GGPO): a mesma pagina e os mesmos ids do
        # core FBNeo do RetroArch, que ficou para o que for posto na pasta dele.
        return "fbneo", "FBNEO"
    if key == "cps2recomp":
        # O CPS-2 Recomp (o rollback do proprio jogo, felink.cps2recomp_command).
        return "cps2recomp", "CPS-2 RECOMP"
    if key in FLYCAST_SYSTEMS:
        return key, FLYCAST_NAMES[key]
    if key.startswith("retroarch/") and netplay_core is not None and netplay_core(key):
        core = key.split("/", 1)[1]
        return core.replace("-", "_").lower(), PRETTY.get(core, core.upper().replace("_", " "))
    return None


SAVESTATE_PAGES = ("mame", "hbmame")


def online_id(system, name, netplay_core=None, savestate_sets=None):
    """O id online ("mame:sf2ce") de um jogo que joga online, ou None. Nas
    pastas do GroovyMAME e do hbgroovymame, so com save state no driver
    (savestate_sets(chave): a lista do pacote; sem ela, nenhum)."""
    system = system or {}
    page = page_of(system, netplay_core)
    if page is None:
        return None
    key = system.get("emu") or system.get("key", "")
    if key.split("/")[0] in SAVESTATE_PAGES:
        sets = savestate_sets(key) if savestate_sets else None
        if sets is None or (name or "").lower() not in sets:
            return None
    return game_id(page[0], {"Name": name, "_system": system})


def pages(systems, netplay_core=None):
    """As paginas, na ordem fixa: GroovyMAME, hbgroovymame, os sistemas do
    Flycast (Naomi, Naomi 2, Atomiswave, Dreamcast), e os cores do RetroArch
    em ordem alfabetica. Cada uma com os sistemas dela e o
    exe do primeiro (o icone do emulador na faixa, feview.system_icon)."""
    found = {}
    for s in systems:
        p = page_of(s, netplay_core)
        if p is None:
            continue
        page = found.setdefault(p[0], {"key": p[0], "name": p[1], "systems": [], "exe": s.get("exe", ""),
                                       "args": s.get("args", "")})
        page["systems"].append(s)
    head = [k for k in ("mame", "hbmame") + FLYCAST_SYSTEMS if k in found]
    rest = sorted(k for k in found if k not in head)
    return [found[k] for k in head + rest]


def slug(name):
    """O nome de um jogo de console como id (SLUG_SYSTEMS); o mesmo slug de volta igual."""
    s = re.sub(r"[^a-z0-9.-]+", "_", (name or "").lower()).strip("_")
    if len(s) > SLUG_MAX:
        s = "%s-%06x" % (s[:SLUG_MAX - 7].rstrip("_"), zlib.crc32(s.encode()) & 0xFFFFFF)
    return s


def game_id(page_key, game):
    """O id que o servidor conhece ("mame:sf2ce"), ou None se o nome nao serve.
    Um jogo do Dreamcast tem o slug do nome do arquivo ("flycast:marvel_vs._capcom_2_usa")."""
    name = (game.get("Name") or "").lower()
    system = game.get("_system") or {}
    if (system.get("emu") or system.get("key")) in SLUG_SYSTEMS:
        name = slug(name)
    gid = "%s:%s" % (page_key, name)
    return gid if GAME_ID.match(gid) else None


GROUPS = ("LOOKING", "PLAYING", "IN PARTY", "IDLE")
ALONE = "alone-"            # o id da party de um so (alone): "alone-<id do jogador>"


def alone(p):
    """Joga sozinho online: um jogo do frontend (o radar), fora de party. No
    lobby e no QUICK JOIN e uma party de um com vaga; entrar nela e chama-lo
    (ele segura START para aceitar e o jogo dele fecha)."""
    return p.get("state") == "playing" and not p.get("group")


def lobby_rows(players, opened=None, open_subs=None, me=None):
    """As linhas do lobby de um jogo: LOOKING, PLAYING (cada partida uma linha
    com o placar e os dois jogadores dentro), IN PARTY (cada party uma linha
    com os membros dentro, quem baixa a ROM tambem) e IDLE. opened: {grupo:
    aberto}; open_subs: {id do grupo: aberto} (o padrao: aberto); me: o id
    deste gabinete (o nome dele nas linhas e YOU)."""

    def nick(p):
        return "YOU" if me is not None and p.get("id") == me else p.get("nick", "?")
    opened = dict({"LOOKING": True, "PLAYING": True, "IN PARTY": True, "IDLE": False}, **(opened or {}))
    open_subs = open_subs or {}
    looking = [p for p in players if p.get("state") == "looking"]
    idle = [p for p in players if p.get("state") in (None, "idle")]
    playing, parties = {}, {}
    for p in players:
        st = p.get("state")
        if alone(p):
            parties[ALONE + str(p.get("id"))] = [p]      # (sozinho online: uma party de um, com vaga)
        elif st == "playing":
            playing.setdefault(p.get("group") or "solo-%s" % p.get("id"), []).append(p)
        elif st in ("party", "download"):
            parties.setdefault(p.get("group") or "solo-%s" % p.get("id"), []).append(p)
    rows = []

    def players_of(group, members):
        rows.append({"kind": "group", "name": group, "count": len(members), "open": opened[group]})
        if opened[group]:
            for n, p in enumerate(members):
                rows.append({"kind": "player", "player": p, "level": 1, "last": n == len(members) - 1})

    def subs_of(group, subs, label):
        count = sum(len(m) for m in subs.values())
        rows.append({"kind": "group", "name": group, "count": count, "open": opened[group]})
        if not opened[group]:
            return
        items = sorted(subs.items(), key=lambda kv: kv[0])
        for k, (gid, members) in enumerate(items):
            last_sub = k == len(items) - 1
            is_open = open_subs.get(gid, True)
            text, right = label(members)
            rows.append({"kind": "sub", "id": gid, "text": text, "right": right, "open": is_open, "last": last_sub,
                         "members": members})
            if is_open:
                for n, p in enumerate(members):
                    rows.append({"kind": "player", "player": p, "level": 2, "last": n == len(members) - 1,
                                 "outer": not last_sub})

    def match_label(members):
        names = " VS ".join(nick(p) for p in members[:2])
        return names, next((p.get("score") for p in members if p.get("score")), "")

    def party_label(members):
        host = nick(next((p for p in members if p.get("host")), members[0]))
        if alone(members[0]):
            return "PARTY " + host, "1/2"
        return "PARTY " + host, next((p.get("score") for p in members if p.get("score")), "%d" % len(members))

    players_of("LOOKING", looking)
    subs_of("PLAYING", playing, match_label)
    subs_of("IN PARTY", parties, party_label)
    players_of("IDLE", idle)
    return rows


def tag_of(p):
    return "%s#%s" % (p.get("nick", "?"), p.get("tag", ""))


# Os jogos semelhantes, a conta do "Similar Games" do Arcadeflow (layout.nut:
# similarmenu e simtitle): cada campo igual (e nao vazio) soma o peso dele, e
# o nome soma SIMILAR_NAME vezes a parte das palavras em comum (so o que vem
# antes de "(" ou "["); SIMILAR_MIN ou mais e semelhante. O "sistema arcade"
# do Arcadeflow vem do scraper dele: aqui fica vazio, e campo vazio nao soma.
SIMILAR_FIELDS = (("Title", 100), ("Series", 18), ("Category", 12), ("Manufacturer", 3), ("ArcadeSystem", 2),
                  ("System", 1))
SIMILAR_NAME, SIMILAR_MIN = 6, 12


def title_words(title):
    """As palavras do nome antes de "(" ou "[", em minusculas."""
    return re.split(r"[(\[]", title or "", maxsplit=1)[0].lower().split()


def simtitle(a, b):
    """A parte das palavras em comum de dois nomes (0 a 1)."""
    wa, wb = title_words(a), title_words(b)
    if not wa and not wb:
        return 0.0
    return sum(1 for w in wa if w in wb) * 2.0 / (len(wa) + len(wb))


def similarity(a, b):
    """O quanto o jogo b se parece com o a (dicts com Title, Series, Category,
    Manufacturer, ArcadeSystem e System): os pontos do Arcadeflow."""
    score = sum(w for f, w in SIMILAR_FIELDS if (b.get(f) or "") != "" and b.get(f) == a.get(f))
    return score + SIMILAR_NAME * simtitle(a.get("Title"), b.get("Title"))
