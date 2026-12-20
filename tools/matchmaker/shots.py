#!/usr/bin/env python3
"""Real screenshots of the Matchmaker (fliperos-setup/gui/fliperos-matchmaker):
the program itself (the frontend's class with the online on top), drawn with
a fake library (a few arcade games and clones, with the snaps and logos of
ART_DIR when given) and a fake online session (the counts and a lobby as the
server sends them). PNGs at 3x, nearest, like the mockups.

    docker run --rm -v "$PWD:/w" -v ART:/art -w /w fliperos-guitest \\
        python3 tools/matchmaker/shots.py OUT_DIR [/art [LOGOS_DIR]]
    docker run --rm -v "$PWD:/w" -w /w fliperos-tests-pil \\
        python3 tools/matchmaker/shots.py --gif OUT_DIR     # the page switch frames -> GIF

ART_DIR holds snap_<system>_<name>.png and logo_<system>_<name>.png;
LOGOS_DIR, optional, the system logos as config/fliperos-syslogo makes them
(NAME-48.png). Without it the repository's fliperos-syslogo draws them, as on
the cabinet (feview.installed_or_repo; the guitest image has Pillow).
FLIPEROS_GUI_SCREEN=480x270 draws a wide screen (theme.set_screen).
"""
import copy
import importlib.machinery
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import threading
import time as real_time
import types

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GUI = os.path.join(ROOT, "fliperos-setup", "gui")
SCALE = int(os.environ.get("SHOTS_SCALE", "3"))   # (o catalogo das telas, tools/screens: 1)
STEP = 1 / 30                 # the GIF's frame time

# (set, title, year, maker, players[, parent])
GAMES = {
    "mame": [
        ("sf2ce", "Street Fighter II': Champion Edition (World 920513)", "1992", "Capcom", "2"),
        ("sf2ceua", "Street Fighter II': Champion Edition (USA 920313)", "1992", "Capcom", "2", "sf2ce"),
        ("sf2cej", "Street Fighter II': Champion Edition (Japan 920513)", "1992", "Capcom", "2", "sf2ce"),
        ("ssf2t", "Super Street Fighter II Turbo (World 940223)", "1994", "Capcom", "2"),
        ("kof98", "The King of Fighters '98 - The Slugfest", "1998", "SNK", "2"),
        ("kof98a", "The King of Fighters '98 - The Slugfest (Korea)", "1998", "SNK", "2", "kof98"),
        ("sfiii3nr1", "Street Fighter III 3rd Strike: Fight for the Future", "1999", "Capcom", "2"),
        ("garou", "Garou - Mark of the Wolves (NGM-2530)", "1999", "SNK", "2"),
        ("samsho2", "Samurai Shodown II / Shin Samurai Spirits", "1994", "SNK", "2"),
        ("xmvsf", "X-Men Vs. Street Fighter (Euro 961004)", "1996", "Capcom", "2"),
        ("3countb", "3 Count Bout / Fire Suplex (NGM-043)", "1993", "SNK", "2"),
        ("aof", "Art of Fighting / Ryuuko no Ken", "1992", "SNK", "2"),
        ("1944", "1944: The Loop Master (USA 000620)", "2000", "Capcom", "2"),
        ("xmen", "X-Men (4 Players ver EAA)", "1992", "Konami", "4"),
    ],
    "naomi": [("mvsc2", "Marvel Vs. Capcom 2 New Age of Heroes", "2000", "Capcom", "2")],
    "atomiswave": [("kofnw", "The King of Fighters Neowave", "2004", "SNK Playmore", "2")],
    "retroarch/fbneo": [
        ("sf2ce", "Street Fighter II': Champion Edition (World 920513)", "1992", "Capcom", "2"),
        ("kof98", "The King of Fighters '98 - The Slugfest", "1998", "SNK", "2"),
    ],
}
SYSTEMS = [
    {"key": "mame", "name": "MAME", "exe": "/usr/local/bin/fliperos-kms-run", "args": "groovymame [name]",
     "arcade": True},
    {"key": "naomi", "name": "Naomi", "exe": "/usr/local/bin/fliperos-kms-run", "args": "flycast [romfilename]"},
    {"key": "atomiswave", "name": "Atomiswave", "exe": "/usr/local/bin/fliperos-kms-run",
     "args": "flycast [romfilename]"},
    {"key": "retroarch/fbneo", "name": "FinalBurn Neo", "exe": "/usr/local/bin/fliperos-kms-run",
     "args": "retroarch -L fbneo"},
    {"key": "model2", "name": "Model 2", "exe": "/usr/local/bin/fliperos-x11-run", "args": "fliperos-model2"},
]
ALL_GAMES = {"name": "All Games", "rules": [], "sort_by": "", "reverse": False, "limit": 0}
FOUR_PLAYERS = {"name": "4 Players", "rules": [{"field": "Players", "op": "equals", "what": "4"}], "sort_by": "",
                "reverse": False, "limit": 0}
# The cabinet's last games online (the server's history, the newest first): the RECENT group.
# A nota de alguns jogos (o Rating da lista, 0-1 como o Skyscraper a da); os
# outros ficam sem, para os prints terem os dois casos.
RATINGS = {"sf2ce": "0.9", "sf2ceua": "0.9", "sf2cej": "0.9", "kof98": "0.85", "garou": "0.8", "samsho2": "0.7",
           "xmen": "0.65", "mvsc2": "0.75", "3s": "0.95"}

HISTORY = ["mame:xmen", "naomi:mvsc2", "mame:samsho2", "mame:sf2ce"]
# Who looks for a duel (the swipe cards): the game each one wants, the
# connection, the record in that game and in all, the games played online and
# the score against this cabinet.
LOOKING = [
    {"id": 21, "nick": "MANGO", "tag": "a7k2", "conn": "cable", "rtt": 28, "game": "mame:sf2ce", "ft": 5,
     "record": {"matches": 46, "wins": 34, "losses": 12}, "all": {"matches": 308, "wins": 210, "losses": 98},
     "history": ["mame:sf2ce", "mame:kof98", "mame:garou", "mame:samsho2"], "vs": [3, 5]},
    {"id": 22, "nick": "KIWI", "tag": "0f3d", "conn": "wifi", "rtt": 64, "game": "mame:kof98", "ft": 0,
     "record": {"matches": 12, "wins": 5, "losses": 7}, "all": {"matches": 40, "wins": 22, "losses": 18},
     "history": ["mame:kof98"], "vs": [0, 0]},
    {"id": 23, "nick": "LYNX", "tag": "9q2m", "conn": "cable", "rtt": 112, "game": "mame:samsho2", "ft": 7,
     "record": {"matches": 0, "wins": 0, "losses": 0}, "all": {"matches": 3, "wins": 1, "losses": 2},
     "history": [], "vs": [1, 0]},
]
COUNTS = {
    "mame:sf2ce": {"players": 8, "looking": 3}, "mame:kof98": {"players": 3, "looking": 1},
    "mame:xmen": {"players": 3, "looking": 0}, "mame:rbff2": {"players": 2, "looking": 1},
    "naomi:mvsc2": {"players": 4, "looking": 2},
}
ME = {"id": 99, "nick": "BIGBLUE", "tag": "x1y2"}
ROOM = [
    {"id": 1, "nick": "MANGO", "tag": "a7k2", "state": "looking", "conn": "cable", "rtt": 28},
    {"id": 2, "nick": "TAPIR", "tag": "k8z1", "state": "looking", "conn": "wifi", "rtt": 75},
    {"id": 3, "nick": "ZEBRA", "tag": "5vw0", "state": "looking", "conn": "cable", "rtt": 96},
    {"id": 4, "nick": "KIWI", "tag": "0f3d", "state": "playing", "conn": "wifi", "rtt": 64, "group": "m1",
     "kind": "match", "score": "2-1"},
    {"id": 5, "nick": "LYNX", "tag": "9q2m", "state": "playing", "conn": "cable", "rtt": 70, "group": "m1",
     "kind": "match", "score": "2-1"},
    {"id": 6, "nick": "OTTER", "tag": "b52c", "state": "party", "conn": "cable", "rtt": 40, "group": "p1",
     "kind": "party", "score": "2/4", "open": True, "host": True},
    {"id": 7, "nick": "GUAVA", "tag": "3mxp", "state": "download", "conn": "wifi", "rtt": 110, "group": "p1",
     "kind": "party", "score": "2/4", "open": True, "pct": 45},
    dict(ME, state="idle", conn="cable", rtt=31),
]
ALONE = {"id": 12, "nick": "LIME", "tag": "k2k2", "state": "playing", "conn": "cable", "rtt": 52, "radar": True}

_library_class = None


def fake_library(art=None):
    """A fedata.Library (the frontend's) whose folders are GAMES: the lists,
    the filters, the favourites and the hidden games live in memory."""
    global _library_class
    if _library_class is None:
        sys.path.insert(0, GUI)
        import fedata

        class FakeLibrary(fedata.Library):
            def __init__(self, art):
                self.art = art
                self.lock = threading.Lock()
                self.count_lock = threading.Lock()
                self.systems = [dict(s, folder="/nonexistent/roms/" + s["key"]) for s in SYSTEMS]
                self.filters = [fedata.FAVOURITES, ALL_GAMES, FOUR_PLAYERS]
                self.info = types.SimpleNamespace(path=lambda *a: None,      # (no synopsis files,
                                                  arcade=lambda *a: (None, None))   # no Arcade Database)
                self.cache, self.epoch, self.counts = {}, 0, {}
                self.preload_job, self.preloading = None, False
                self.stamps, self.refreshing, self.generation = {}, False, 0
                self._hidden, self.favs = set(), set()

            def games(self, category):
                if "parts" in category:
                    return super().games(category)
                key = category["key"]
                with self.lock:
                    if key in self.cache:
                        return self.cache[key]
                out = []
                for row in GAMES.get(key, []):
                    name, title, year, maker, players = row[:5]
                    g = {"Name": name, "Title": title, "Year": year, "Manufacturer": maker, "Players": players,
                         "Category": "Fighter / Versus", "Control": "8-way Joystick", "Buttons": "6",
                         "_system": category}
                    if name in RATINGS:
                        g["Rating"] = RATINGS[name]
                    if len(row) > 5:
                        g["CloneOf"] = row[5]
                    if (key, name) in self.favs:
                        g["Favourite"] = "1"
                    out.append(g)
                with self.lock:
                    self.cache[key] = out
                return out

            def favourites(self):
                return set(self.favs)

            def recent(self, games, count=10):
                return []

            def set_hidden(self, key, name, on):
                (self._hidden.add if on else self._hidden.discard)((key, name))
                return True

            def hidden_games(self):
                return []

            def set_favourite(self, game, on):
                key = (game["_system"]["key"], game["Name"])
                (self.favs.add if on else self.favs.discard)(key)
                if on:
                    game["Favourite"] = "1"
                else:
                    game.pop("Favourite", None)
                return on

            def played(self, game, seconds):
                pass

            def edits(self, system, name):
                return {}

            def save_edits(self, game, changes):
                return False

            def set_count(self, key, n):
                self.counts[key] = n

            def refresh(self, done=None):
                pass

            def changed(self):
                return []

            def folder_stamps(self):
                return {}

            def media(self, game, kind):
                if not self.art:
                    return None
                kind = {"snap": "snap", "box": "snap", "logo": "logo"}.get(kind)
                system = game["_system"]["key"].split("/")[-1]
                for sys_key in (system, "mame"):
                    path = os.path.join(self.art, "%s_%s_%s.png" % (kind, sys_key, game.get("CloneOf") or game["Name"]))
                    if kind and os.path.isfile(path):
                        return path
                return None

            def video(self, game):
                return None

            def rom_files(self, game):
                return []

            def command(self, game):
                return ["fliperos-kms-run", "groovymame", game["Name"]]

        _library_class = FakeLibrary
    return _library_class(art)


class FakeOnline:
    """The session as feonline.Online shows it to the program."""

    def __init__(self, status="online"):
        self.state = {"status": status, "error": None, "me": dict(ME), "profile": None, "verified": None,
                      "counts": COUNTS, "rooms": {}, "rtt": 31, "history": []}
        self.changed = threading.Event()
        self.sent = []

    def snapshot(self):
        return copy.deepcopy(self.state)

    def update_need(self):
        return self.state.get("update")

    def presence(self, **fields):
        self.sent.append(("presence", fields))

    def watch(self, game):
        self.sent.append(("watch", game))
        self.watching = game
        if game:
            self.state["rooms"][game] = ROOM
            self.state.setdefault("room_at", {})[game] = 1e18   # (o servidor responde na hora: sempre em dia)

    def favourites(self, games, duels=None, wide=False):
        self.sent.append(("favourites", list(games)))
        self.wide = wide                        # (the sonar: notices outside the favourites too)
        self.duels = dict(duels or {})          # (the duel cards: {id: ft})

    def send(self, msg):
        self.sent.append(("send", msg))

    def take(self):
        out, self.inbox = getattr(self, "inbox", []), []
        return out

    def rename(self, nick):
        self.sent.append(("rename", nick))
        self.state["me"] = dict(self.state["me"], nick=nick)

    def start(self):
        pass

    def stop(self):
        pass


LOCKSTEP = {"id": "netplay", "emulator": "groovymame", "min": 2, "fixed": False, "order": "master-first", "step": 3,
            "port": 55440, "netplay": True, "lockstep": True, "rollback": True}


def fake_profile(system_key, name, players, local, sets=None):
    """The party profile of a MAME game (the real one needs the GroovyMAME package with the rollback)."""
    if system_key != "mame":
        return None
    n = int(players or 2)
    return dict(LOCKSTEP, title=name, systems=[system_key], sets=[name], max=n, players=n) if n >= 2 else None


class FakeLink:
    def __init__(self, lobby):
        self._lobby = lobby

    def lobby(self):
        return self._lobby

    def start_now(self):
        return False


class FakeParty:
    """What mmparty.OnlineParty shows the program: the tunnel's peers, the
    felink room, the stage and the copy of the game."""

    def __init__(self, addr, peers, lobby=None, stage="lobby", role="guest", host=None, profile_max=4,
                 progress=None, files=None, message=None):
        self.addr, self.peers, self.stage, self.role = addr, peers, stage, role
        self.host, self.message, self.progress, self.files = host, message, progress, files
        self.game = {"profile": {"max": profile_max}, "name": "x"}
        self.link = FakeLink(lobby) if lobby is not None else None
        self.left = False

    def state(self):
        return {"stage": self.stage, "role": self.role, "message": self.message,
                "tunnel": {"status": "up", "error": None, "addr": self.addr, "peers": self.peers},
                "lobby": self.link.lobby() if self.link else None, "progress": self.progress, "rtt": None}

    def tick(self, now=None):
        return None

    def handle(self, msg):
        pass

    def leave(self):
        self.left = True


def lobby_of(addrs, role="guest", plan=None, ready=False, left=None):
    return {"role": role, "members": [{"ip": a} for a in addrs], "plan": plan, "ready": ready, "fixed": False,
            "left": left}


def load_program():
    sys.path.insert(0, GUI)
    # A tela logica antes de importar o que guarda o tamanho dela (feview):
    # FLIPEROS_GUI_SCREEN=480x270 da os prints de uma tela larga.
    import theme
    theme.set_screen(None)
    path = os.path.join(GUI, "fliperos-matchmaker")
    loader = importlib.machinery.SourceFileLoader("matchmaker_program", path)
    spec = importlib.util.spec_from_loader("matchmaker_program", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    write_savestate_list()
    return mod


SAVESTATE_SHARE = None


def write_savestate_list(names=None):
    """The list of the games whose driver has save states, as the GroovyMAME
    and hbgroovymame packages bring it (felink.savestate_sets): by default
    every fake MAME set and the ones only others have (COUNTS)."""
    global SAVESTATE_SHARE
    import felink
    if SAVESTATE_SHARE is None:
        SAVESTATE_SHARE = tempfile.mkdtemp()
    if names is None:
        names = {g[0] for g in GAMES["mame"]} | {gid.split(":", 1)[1] for gid in COUNTS if gid.startswith("mame:")}
    path = os.path.join(SAVESTATE_SHARE, felink.SAVESTATE_LIST)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(n + "\n" for n in sorted(names)))
    felink._savestate.clear()
    felink.GROOVYMAME_SHARE = felink.HBGROOVYMAME_SHARE = SAVESTATE_SHARE
    return path


def seen_controls(prog):
    """A frontend.json of someone who already said what each button does: the
    guide opens (and not the Frontend controls of the first time)."""
    path = prog.fefront.CONFIG
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"controls_seen": True, "category": "@arcade"}, f)


def make_program(prog, art=None, check="ok", status="online", nick="BIGBLUE"):
    """The Matchmaker with the fake library and session, drawn without video."""
    online = FakeOnline(status)
    online.state["history"] = list(HISTORY)          # the prints show RECENT with the last games online
    online.state["looking"] = copy.deepcopy(LOOKING)  # and who looks for a duel (the swipe cards)
    mm = prog.Matchmaker(types.SimpleNamespace(shot="x"), library=fake_library(art), online=online,
                         check=lambda: check, netplay_core=lambda k: k == "retroarch/fbneo", nick=nick)
    return mm, online


def rows_where(mm, test):
    return next(i for i, r in enumerate(mm.rows) if test(r))


def to_page(mm, page):
    """The page of the emulator (the matchmaker.json remembers the last one)."""
    mm.cat = mm.cat_pos = next(i for i, c in enumerate(mm.cats) if c["page"] == page)
    mm.load_filter()
    mm.rebuild()


def favourite_note(pid, gid, nick, tag, places, most):
    """What the server sends when a party opens in one of the player's favourites."""
    return {"t": "party", "op": "favourite", "party": pid, "game": gid, "emu": "mame",
            "host": {"id": 9, "nick": nick, "tag": tag}, "places": places, "max": most, "approve": False}


def online_row(mm, gid):
    """The row of gid inside ONLINE NOW."""
    return rows_where(mm, lambda r: r[2] == ("in", "online") and mm.gid_of(r[0]) == gid)


def list_row(mm, gid):
    """The row of gid in the list itself (not ONLINE NOW)."""
    return rows_where(mm, lambda r: r[0] is not None and r[1] == 0 and not isinstance(r[2], tuple)
                      and mm.gid_of(r[0]) == gid)


class Clock:
    """The program's clock, moved by hand (the GIF's frames); the rest of the time module stays."""

    def __init__(self):
        self.t = 1000.0

    def monotonic(self):
        return self.t

    def __getattr__(self, name):
        return getattr(real_time, name)


class FakeOutside:
    """The public lobby of CPS-2 Recomp (gui/cps2lobby.Lobby) with its matches
    already in: the players outside FliperOS, one of each state."""
    serial, want, next = 1, False, 0.0

    def __init__(self, players):
        self._players = players

    def tick(self, now=None):
        pass

    def players(self, gid, hide=()):
        return [dict(p) for p in self._players if p["nick"] not in set(hide)]

    def counts(self):
        return {}


def outside_player(nick, status, code, version="2.7.0", rtt=None):
    return {"id": "x:" + code, "nick": nick, "tag": "", "outside": True, "status": status, "code": code,
            "version": version, "rtt": rtt, "state": "outside", "conn": None}


def outside_shots(mm, save):
    """The lobby's OUTSIDE FliperOS group (cps2lobby): JOIN MATCH, UPDATE TO
    PLAY (a newer version), NO ROM, and the CPS-2 Recomp update screen."""
    mm.xlobby = FakeOutside([outside_player("KIWI_BR", "ok", "AB12CD", rtt=48),
                             outside_player("RAVEN", "update", "NEW222", "2.8.0"),
                             outside_player("BISON", "norom", "NOROM1")])
    opened = dict(mm.lobby_open)
    mm.lobby_open.update({"PLAYING": False, "IN PARTY": False})
    mm.rebuild_mm()

    def to(nick):
        mm.mm_cursor = next(i for i, r in enumerate(mm.mm_rows)
                            if r["kind"] == "player" and r["player"]["nick"] == nick)
    to("KIWI_BR")
    save(mm, "07f-lobby-outside")
    mm.act("b1")
    assert mm.overlay == "player" and mm.ov["tiles"][0]["label"] == "JOIN MATCH", mm.ov
    save(mm, "07g-outside-join-match")
    mm.overlay, mm.ov = None, {}
    to("RAVEN")
    mm.act("b1")
    assert mm.ov["tiles"][0]["label"] == "UPDATE TO PLAY", mm.ov
    save(mm, "07h-outside-update-to-play")
    mm.overlay, mm.ov = None, {}
    to("BISON")
    mm.act("b1")
    assert mm.overlay is None and mm.message[0].startswith("NO ROM"), mm.message
    save(mm, "07i-outside-no-rom", real_time.monotonic() + 1)
    mm.message = None
    back = mm.screen
    mm.begin_cps2_update(outside_player("RAVEN", "update", "NEW222", "2.8.0"))
    mm.upd.update(pct=42, msg="DOWNLOADING CPS-2 RECOMP 2.8.0 (61 OF 145 MB)")
    save(mm, "07j-outside-updating")
    mm.screen, mm.upd, mm.xlobby = back, None, None
    mm.lobby_open.clear()
    mm.lobby_open.update(opened)
    mm.rebuild_mm()


def shots(out, art, logos=None):
    home = tempfile.mkdtemp()
    os.environ["HOME"] = home                        # matchmaker.json and frontend.json go there
    os.environ["FLIPEROS_HOME"] = home               # (the player's home of fliperos-web: no fliperos user here)
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    if logos:
        cache = os.path.join(home, ".cache", "fliperos", "syslogo")
        shutil.copytree(logos, cache)
    prog = load_program()
    seen_controls(prog)
    import pygame
    os.makedirs(out, exist_ok=True)

    def make(check="ok", status="online"):
        mm, online = make_program(prog, art, check, status)
        mm.fl.netplay_profile = fake_profile          # (the shots run once: the module stays patched)
        mm.fl.local_players = lambda *a: 1
        return mm, online

    def save(mm, name, now=None):
        now = now if now is not None else real_time.monotonic()
        mm.draw(now)
        img =pygame.transform.scale(mm.back, (mm.back.get_width() * SCALE, mm.back.get_height() * SCALE))
        pygame.image.save(img, os.path.join(out, name + ".png"))
        print(name)

    def settle_logos(mm):
        """The logos are made in a thread the first time: wait for them."""
        import feview
        for cat in mm.cats:
            for _ in range(100):
                if feview.logo_source(cat["logo"]) is not None or feview._logos.get(cat["logo"]) is None:
                    break
                real_time.sleep(0.02)

    mm, online = make()
    settle_logos(mm)
    shown, mm.overlay = mm.overlay, None              # (the guide comes only after connecting)
    mm.screen = "checking"
    save(mm, "01-checking")
    mm.screen, mm.overlay = "home", shown
    mm.cursor = online_row(mm, "mame:sf2ce")
    save(mm, "02a-home-guide")                       # the guide right after connecting
    mm.act("b2")
    assert mm.overlay is None
    save(mm, "02-home")
    mm.groups_open.add("recent")                     # RECENT: the last games played online, the newest first
    mm.rebuild()
    mm.cursor = rows_where(mm, lambda r: r[2] == ("in", "recent"))
    save(mm, "02b-home-recent-online")
    mm.groups_open.discard("recent")
    mm.rebuild()
    mm.cursor = online_row(mm, "mame:rbff2")
    save(mm, "03-home-not-on-this-cabinet")
    mm.cursor = list_row(mm, "mame:samsho2")
    save(mm, "04-home-nobody")
    mm.cursor = list_row(mm, "mame:sf2ce")
    mm.act("b1")                                     # the clones open under the parent
    assert mm.rows[mm.cursor][2] == "main", mm.rows[mm.cursor]
    mm.act("down")
    save(mm, "04b-home-clones")
    mm.act("b2")                                     # closes them
    mm.act("tab")
    assert mm.overlay == "options"
    save(mm, "20-tab-options")
    mm.ov["sel"] = mm.fe_options()[-1]               # the end of the list: POWER, no commercial mode
    save(mm, "20b-tab-frontend-options")
    mm.ov["sel"] = ("row", "player")                 # the Matchmaker's own area, between the two
    save(mm, "20c-tab-matchmaker-options")
    mm.open_nick_keyboard()                          # PLAYER: the nickname, up to 12
    save(mm, "30-nickname")
    mm.act("b2")                                     # (closes the keyboard and the Tab)
    mm.act("b5")
    assert mm.overlay == "filter"
    save(mm, "21-filter")
    mm.act("b5")
    mm.letter_mode = {"press": 0.0, "last": real_time.monotonic()}
    mm.letter_jump(1)
    save(mm, "22-letter")
    mm.letter_off()
    mm.overlay, mm.ov = "controls", {"sel": prog.fefront.CONTROLS_FIRST, "col": 0, "wait": None}
    save(mm, "23-frontend-controls")
    mm.overlay, mm.ov = None, {}
    mm.nowplaying = ("FliperOS - Neon Arcade", None)
    save(mm, "24-music")
    mm.nowplaying = None
    # A party in one of the Matchmaker's favourites: the notice on top (one at
    # a time, 3 s: 1 JOIN, 2 CANCEL), the bar of the time left under it.
    t = real_time.monotonic()
    mm.fav_notice = {"msg": favourite_note("p8", "mame:sf2ce", "MANGO", "a7k2", "1/2", 2),
                     "since": t, "until": t + prog.NOTICE_TIME}
    save(mm, "32-favourite-notice", t + 0.8)
    note = dict(favourite_note("p8", "mame:sf2ce", "MANGO", "a7k2", "1/2", 2), ft=5)
    mm.fav_notice = {"msg": note, "since": t, "until": t + prog.NOTICE_TIME}
    save(mm, "32b-favourite-notice-first-to", t + 0.8)
    mm.fav_notice = None
    # DUEL: in a game with a versus scoreboard (fliperos-versus has) the party
    # is a duel of two (no ONLINE PARTY), and then the FT: 0 free play, 3 to 15.
    mm.ft_cache[("mame", "sf2ce")] = True
    mm.cursor = online_row(mm, "mame:sf2ce")
    mm.act("b1")
    mm.refresh()
    mm.card["sel"] = [tl["kind"] for tl in mm.card_tiles()].index("ft")
    save(mm, "34-card-duel")
    mm.act("up")                                     # the number is the tile's: up and down
    mm.act("up")
    save(mm, "34b-card-duel-ft7")
    for _ in range(7):
        mm.act("down")
    assert mm.card["ft"] == 0, mm.card
    save(mm, "34c-card-party")                       # 0: the party (CREATE ONLINE PARTY)
    mm.act("b2")                                     # back: no party
    # The FT of a favourite with a scoreboard (DUEL CARD): the number between the arrows.
    mm.open_ft(None, None, fav=mm.game())
    mm.act("right")
    mm.act("right")
    save(mm, "35-duel-ft-number")
    for _ in range(9):
        mm.act("left")
    assert mm.ov["n"] == 0, mm.ov
    save(mm, "35b-duel-free-play")
    mm.overlay, mm.ov = None, {}
    del mm.ft_cache[("mame", "sf2ce")]               # (the shots after it see the card as before)
    swipe_shots(prog, mm, out, save)
    mm.cursor = online_row(mm, "mame:sf2ce")
    mm.act("b1")
    assert mm.card is not None and ("watch", "mame:sf2ce") in online.sent, online.sent
    mm.refresh()
    mm.card_tiles()
    assert [t["kind"] for t in mm.card["tiles"]] == ["join", "party", "lobby"], mm.card["tiles"]
    save(mm, "05a-card-join")
    mm.act("right")
    save(mm, "05b-card-online-party")
    mm.act("right")
    save(mm, "05c-card-lobby")
    mm.act("b1")
    assert mm.screen == "lobby" and mm.card is None
    mm.mm_cursor = next(i for i, r in enumerate(mm.mm_rows) if r["kind"] == "player" and r["player"]["nick"] == "KIWI")
    save(mm, "05-lobby-playing")
    mm.mm_cursor = next(i for i, r in enumerate(mm.mm_rows) if r["kind"] == "player" and r["player"]["nick"] == "GUAVA")
    save(mm, "06-lobby-downloading")
    mm.mm_cursor = next(i for i, r in enumerate(mm.mm_rows) if r["kind"] == "player" and r["player"]["nick"] == "MANGO")
    save(mm, "07-lobby-looking")
    # Sozinho online (o radar): uma party de um com vaga (PARTY LIME 1/2).
    online.state["rooms"]["mame:sf2ce"] = ROOM + [ALONE]
    mm.refresh()
    mm.rebuild_mm()
    mm.mm_cursor = next(i for i, r in enumerate(mm.mm_rows) if r["kind"] == "player" and r["player"]["nick"] == "LIME")
    save(mm, "07b-lobby-party-of-one")
    # B1 nele: o menu do jogador (JOIN PARTY, PROFILE) e o perfil.
    mm.act("b1")
    save(mm, "07d-player-menu")
    mm.act("right")
    mm.act("b1")
    mm.ov["card"] = dict(LOOKING[0], **{k: ALONE[k] for k in ("id", "nick", "tag", "rtt", "conn")})
    save(mm, "07e-player-profile")
    mm.overlay, mm.ov = None, {}
    calls = getattr(prog, "INVITE_ANSWER", None)
    if calls is not None:
        # JOIN nele: a party de dois abre e o chama (o aviso embaixo).
        mm.host_party = lambda row, prof: setattr(mm, "screen", mm.screen)
        mm.invite_player(dict(ALONE))
        mm.warn("CALLING LIME#k2k2: THEY HOLD START TO ACCEPT", calls)
        save(mm, "07c-lobby-calling")
        mm.invite, mm.message = None, None
        del mm.host_party
    outside_shots(mm, save)
    online.state["rooms"]["mame:sf2ce"] = ROOM
    mm.refresh()
    mm.rebuild_mm()
    t = real_time.monotonic()                       # the notice over a lobby too, half its time gone
    mm.fav_notice = {"msg": favourite_note("p9", "mame:xmen", "KIWI", "0f3d", "2/4", 4),
                     "since": t, "until": t + prog.NOTICE_TIME}
    save(mm, "33-favourite-notice-lobby", t + 1.5)
    mm.fav_notice = None
    mm.act("b2")
    assert mm.screen == "home" and mm.cursor == online_row(mm, "mame:sf2ce")
    mm.act("right")
    save(mm, "08-page-switch-ribbon")
    mm.act("b1")
    mm.ribbon_until = 0
    mm.cursor = online_row(mm, "naomi:mvsc2")
    save(mm, "09-home-naomi")
    for i, check in enumerate(("internet", "server")):
        mm, _ = make(check)
        mm.offline_choice = i
        save(mm, "%02d-offline-%s" % (10 + i, check))
    mm, online = make()
    online.state["status"] = "refused"
    online.changed.set()
    mm.tick(real_time.monotonic())
    save(mm, "12-offline-refused")
    mm, online = make()
    online.state["status"], online.state["error"] = "refused", "nick"
    online.changed.set()
    mm.tick(real_time.monotonic())
    save(mm, "31-nickname-refused")
    mm, online = make()
    mm.overlay = None
    online.state.update(status="refused", error="banned", until=real_time.time() + 7 * 86400)
    online.changed.set()
    mm.tick(real_time.monotonic())
    save(mm, "12b-offline-banned")
    update_shots(make, save)
    mm, online = make()
    mm.overlay = None
    online.state["status"] = "offline"
    online.changed.set()
    mm.tick(real_time.monotonic())
    to_page(mm, "mame")
    mm.cursor = online_row(mm, "mame:sf2ce")
    save(mm, "13-home-reconnecting")
    party_shots(prog, make, save, out)
    duel_shots(prog, make, save, out)
    pin_shots(make, save)
    switch_frames(prog, make, out)
    globe_frames(make, out)


def update_shots(make, save):
    """Everyone online on the newest update: UPDATE NEEDED, the bar, UP TO
    DATE, UPDATE FAILED and ALMOST THERE (12c..12g)."""
    mm, _ = make()
    mm.overlay = None
    mm.update_info = {"level": 136, "latest": 137, "reboot": False}
    mm.offline, mm.offline_choice, mm.screen = "update", 0, "offline"
    save(mm, "12c-update-needed")
    mm.screen = "updating"
    mm.upd = {"pct": 46, "msg": "UPDATE 137: MATCHMAKER: THE WHOLE LOG OF EACH ONLINE GAME GOES TO THE SERVER",
              "rc": None, "reboot": False, "level": None, "applied": False}
    save(mm, "12d-updating", now=0.5)
    mm.screen = "updated"
    mm.upd.update(pct=100, rc=0, applied=True, level=137)
    save(mm, "12e-up-to-date")
    mm.offline, mm.offline_choice, mm.screen = "updatefail", 0, "offline"
    save(mm, "12f-update-failed")
    mm.update_info = {"level": 137, "latest": 138, "reboot": False}
    mm.offline = "updatewait"
    save(mm, "12g-update-almost-there")


def globe_frames(make, out):
    """The globe turning left of the system logo: one turn, frame by frame."""
    import pygame
    mm, _ = make()
    mm.overlay = None
    to_page(mm, "mame")
    mm.cursor = online_row(mm, "mame:sf2ce")
    frames = os.path.join(out, "globe-frames")
    os.makedirs(frames, exist_ok=True)
    turn = mm.mmv.icon("globe_spin")
    n = turn.get_width() // turn.get_height()
    for i in range(n):
        mm.draw(1000.0 + i / mm.mmv.GLOBE_FPS)
        img = pygame.transform.scale(mm.back, (mm.back.get_width() * SCALE, mm.back.get_height() * SCALE))
        pygame.image.save(img, os.path.join(frames, "%03d.png" % i))
    print("globe-frames:", n)


KNOCK_CARD = {"id": 7, "nick": "GUAVA", "tag": "3mxp", "conn": "wifi", "rtt": 64, "last_game": "mame:kof98",
              "since": 1795000000, "record_game": "mame:xmen", "matches": 5, "wins": 3, "losses": 2}


XMEN_ROOM = [
    {"id": 4, "nick": "KIWI", "tag": "0f3d", "state": "party", "conn": "wifi", "rtt": 28, "group": "p7",
     "kind": "party", "score": "3/4", "open": True, "host": True},
    {"id": 5, "nick": "LYNX", "tag": "9q2m", "state": "party", "conn": "cable", "rtt": 64, "group": "p7",
     "kind": "party", "score": "3/4", "open": True},
    dict(ME, state="party", conn="cable", rtt=31, group="p7", kind="party", score="3/4", open=True),
]
XMEN_PEERS = [{"id": 4, "nick": "KIWI", "tag": "0f3d", "addr": "10.207.3.1", "path": "direct", "rtt": 28},
              {"id": 5, "nick": "LYNX", "tag": "9q2m", "addr": "10.207.3.2", "path": "direct", "rtt": 64}]


def party_shots(prog, make, save, out):
    """The online party: the room while the tunnel comes up, the room of a
    guest (the mockup 11), the host's START, the countdown, the copy of the
    game (12) and the warning when the relay cannot bring the ROM."""
    mm, online = make()
    mm.overlay = None
    to_page(mm, "mame")
    mm.cursor = online_row(mm, "mame:xmen")
    mm.act("b1")
    row = mm.card["row"]
    mm.card["sel"] = next(i for i, t in enumerate(mm.card_tiles()) if t["kind"] == "party")
    mm.act("b1")
    assert mm.screen == "room" and mm.pending["op"] == "open", mm.screen
    assert ("send", {"t": "party", "op": "open", "game": "mame:xmen", "emu": "mame", "max": 4,
                                  "approve": False}) in online.sent
    save(mm, "14-room-connecting")
    online.state["rooms"]["mame:xmen"] = XMEN_ROOM
    mm.refresh()
    mm.pending = None
    mm.party = FakeParty("10.207.3.3", XMEN_PEERS, lobby_of(["10.207.3.1", "10.207.3.2", "10.207.3.3"]),
                         host={"id": 4, "nick": "KIWI", "tag": "0f3d", "addr": "10.207.3.1"})
    mm.party_row = row
    mm.mm_rows = mm.room_view()["rows"]
    mm.mm_cursor = next(i for i, r in enumerate(mm.mm_rows) if r.get("you"))
    save(mm, "15-room-guest")
    host_peers = [dict(p, addr="10.207.3.%d" % (i + 2)) for i, p in enumerate(XMEN_PEERS)]
    mm.party = FakeParty("10.207.3.1", host_peers, lobby_of(["10.207.3.1", "10.207.3.2", "10.207.3.3"],
                                                              role="host", ready=True), role="host")
    mm.mm_rows = mm.room_view()["rows"]
    mm.mm_cursor = 1
    save(mm, "16-room-host-start")
    mm.ask_leave()                                   # 2 in the room: asks first (the host closes it for all)
    save(mm, "16b-room-leave")
    mm.overlay, mm.ov = None, {}
    saved = (mm.party, mm.party_row)                 # a FIRST TO room: two cabinets, FT 5 in the panel
    mm.party = FakeParty("10.207.5.1", [dict(XMEN_PEERS[0], addr="10.207.5.2")],
                         lobby_of(["10.207.5.1", "10.207.5.2"], role="host", ready=True), role="host", profile_max=2)
    mm.party.game["ft"] = 5
    mm.party_row = {"id": "mame:sf2ce", "game": mm.page_ids()["mame:sf2ce"], "have": True}
    mm.mm_rows = mm.room_view()["rows"]
    save(mm, "36-room-first-to")
    mm.party, mm.party_row = saved
    mm.mm_rows = mm.room_view()["rows"]
    pulse_frames(prog, mm, out)
    mm.party.link._lobby = lobby_of(["10.207.3.1", "10.207.3.2", "10.207.3.3"], role="host", ready=True,
                                    plan={"n": 3}, left=2.4)
    save(mm, "17-room-starting")
    countdown_frames(mm, out)
    mm.party.link._lobby = lobby_of(["10.207.3.1", "10.207.3.2"], role="host")
    mm.overlay, mm.ov = "knock", {"sel": 0, "who": KNOCK_CARD}   # AUTO-ACCEPT off: one asks to come in
    save(mm, "28-knock-card")
    mm.overlay, mm.ov = None, {}
    party, mm.party = mm.party, None
    mm.pending = {"op": "join", "row": mm.party_row, "at": real_time.monotonic(), "game": {"profile": {"max": 4}},
                  "waiting": {"id": 4, "nick": "KIWI", "tag": "0f3d"}}
    save(mm, "29-waiting-for-the-host")
    mm.pending, mm.party = None, party
    kof = mm.rows[list_row(mm, "mame:kof98")][0]
    mm.party_row = {"id": "mame:kof98", "game": kof, "have": True}
    online.state["rooms"]["mame:kof98"] = [{"id": 1, "nick": "MANGO", "tag": "a7k2", "conn": "cable"}]
    mm.refresh()
    mm.party = FakeParty("10.207.4.2", [{"id": 1, "nick": "MANGO", "tag": "a7k2", "addr": "10.207.4.1",
                                         "path": "direct", "rtt": 30}], stage="fetch",
                         host={"id": 1, "nick": "MANGO", "tag": "a7k2", "addr": "10.207.4.1"},
                         progress=(5_400_000, 12_000_000), files=["roms/mame/kof98.zip", "roms/mame/neogeo.zip"])
    mm.screen = "transfer"
    mm.speed = (0.0, 5_400_000, 1_200_000)
    save(mm, "18-transfer")
    mm.party.stage, mm.party.message = "failed", "NEEDS THE ROM (NOT THROUGH THE RELAY)"
    mm.party_back = ("home", None)
    mm.screen = "room"
    mm.party_tick(real_time.monotonic())
    assert mm.screen == "home" and mm.party is None
    save(mm, "19-needs-the-rom")


def frames_of(mm, out, folder, t0, seconds, fps=30, tick=False):
    """The frames of an animation, mm.draw(t) from t0 for seconds (tick too, if asked)."""
    import pygame
    path = os.path.join(out, folder)
    os.makedirs(path, exist_ok=True)
    n = int(seconds * fps) + 1
    for i in range(n):
        t = t0 + i / fps
        if tick:
            mm.tick(t)
        mm.draw(t)
        img = pygame.transform.scale(mm.back, (mm.back.get_width() * SCALE, mm.back.get_height() * SCALE))
        pygame.image.save(img, os.path.join(path, "%03d.png" % i))
    print(folder + ":", n)


def swipe_shots(prog, mm, out, save):
    """The duel cards: the DUEL row under the system strip (the frontend's
    PHYSICAL MEDIA row), the bar of the 2 s, the cards coming up, the card, the
    profile, a PASS and a DUEL going out to the side, and nobody left."""
    t = real_time.monotonic()
    mm.act("right")
    mm.act("left")                                   # the strip up, on this page
    assert mm.picking and mm.pick == 0, (mm.picking, mm.pick)
    save(mm, "40-strip-duel-row", t + 0.1)
    mm.act("down")
    assert mm.strip == 0
    mm.strip_at = t
    save(mm, "41-duel-row-focus", t + 1.0)
    mm.tick(t + prog.SWIPE_WAIT + 0.01)              # 2 s on the row: the cards come up
    assert mm.screen == "swipe", mm.screen
    start = mm.swipe["since"]
    frames_of(mm, out, "swipe-rise-frames", start, prog.SWIPE_RISE + 0.2)
    save(mm, "42-swipe-card", start + 1.0)
    mm.act("down")
    assert mm.swipe["info"]
    save(mm, "43-swipe-profile", start + 1.2)
    mm.act("up")
    mm.act("left")                                   # PASS: the card goes out to the left
    mm.swipe["out"]["at"] = start + 2.0
    frames_of(mm, out, "swipe-pass-frames", start + 2.0, prog.SWIPE_OUT + 0.25, tick=True)
    mm.act("right")                                  # DUEL: out to the right
    mm.swipe["out"]["at"] = start + 3.0
    frames_of(mm, out, "swipe-duel-frames", start + 3.0, prog.SWIPE_OUT + 0.25, tick=True)
    mm.draw(start + 4.0)                             # (LYNX on top)
    mm.act("up")                                     # back to the list: the cards slide down over it
    assert mm.screen == "home" and mm.swipe_down is not None, mm.screen
    mm.swipe_down = (mm.swipe_down[0], start + 5.0)
    frames_of(mm, out, "swipe-down-frames", start + 5.0, prog.SWIPE_RISE + 0.2)
    online = mm.online                               # nobody looking: the empty screen
    looking, online.state["looking"] = online.state["looking"], []
    mm.refresh()
    mm.open_swipe(start + 7.0)
    save(mm, "46-swipe-nobody", start + 8.0)
    mm.act("up")
    online.state["looking"] = looking
    mm.refresh()
    mm.swipe_down = None


def pin_shots(make, save):
    """The backup PIN (feident.py): its row in the Tab, the keyboard, and the
    screen of a reinstalled cabinet whose online identity came in the backup."""
    import types
    mm, online = make()
    mm.overlay = None
    to_page(mm, "mame")
    state = {"pin": False}
    mm.ident = types.SimpleNamespace(PIN_LEN=6, available=lambda: True, has_pin=lambda: state["pin"],
                                     pin_ok=lambda p: len(p) == 6, pending_restore=lambda: True)
    mm.act("tab")
    mm.ov["sel"] = ("row", "pin")
    save(mm, "54-tab-backup-pin-not-set")
    state["pin"] = True
    save(mm, "54b-tab-backup-pin-set")
    mm.act("b1")
    mm.ov["value"] = "4829"
    save(mm, "54c-backup-pin-keyboard")
    mm.overlay, mm.ov = None, {}
    mm.online, mm.result = None, "ok"
    mm.finish_check()
    assert mm.screen == "restore", mm.screen
    save(mm, "55-restore-from-the-backup")
    mm.restore_sel = 1
    save(mm, "55b-restore-new-id")


def duel_shots(prog, make, save, out):
    """The duel: the DUEL tile of the card (in a game with a scoreboard), the
    card of who already sent a fist (WANTS A DUEL), the notice of a fist
    outside the cards, and DUEL! when the two fists meet (frame by frame)."""
    mm, online = make()
    mm.overlay = None
    to_page(mm, "mame")
    online.state["looking"] = copy.deepcopy(LOOKING)
    mm.refresh()
    mm.ft_cache[("mame", "sf2ce")] = True
    mm.cursor = list_row(mm, "mame:sf2ce")           # the favourite (4): a game with a scoreboard asks its FT
    mm.toggle_fav()
    assert mm.overlay == "ft" and mm.ov.get("fav") is not None, mm.overlay
    mm.act("right")
    mm.act("right")
    save(mm, "48-favourite-duel-card-ft")
    mm.act("b2")
    t = real_time.monotonic()
    kiwi = dict(LOOKING[1])
    online.inbox = [{"t": "duel", "op": "fist", "game": "mame:kof98", "ft": 7, "from": kiwi}]
    mm.tick(t)
    assert mm.fav_notice and mm.fav_notice["msg"]["kind"] == "fist", mm.fav_notice
    save(mm, "50-fist-notice", t + 0.8)
    mm.fav_notice = None
    mm.open_swipe(t)
    assert mm.swipe_cards()[0].get("wants")
    save(mm, "49-swipe-wants-a-duel", t + 1.0)
    save(mm, "49b-swipe-wants-a-duel-blink", t + 1.4)
    me = {k: ME[k] for k in ("id", "nick", "tag")}
    mango = {k: LOOKING[0][k] for k in ("id", "nick", "tag")}
    t0 = 5000.0
    online.inbox = [{"t": "duel", "op": "start", "game": "mame:sf2ce", "ft": 7, "p1": me, "p2": mango}]
    mm.tick(t0)
    assert mm.duel is not None and mm.screen == "room", (mm.duel, mm.screen)
    frames_of(mm, out, "duel-frames", t0, prog.DUEL_TIME)
    save(mm, "51-duel", t0 + 1.2)
    mm.duel = dict(mm.duel, p1=mango, p2=me)          # the other side: MANGO sent the first fist (P1)
    save(mm, "51b-duel-p2", t0 + 1.2)
    mm.duel = dict(mm.duel, ft=0)                     # a free play duel: no end
    save(mm, "51d-duel-free-play", t0 + 1.2)
    mm.duel = None
    save(mm, "52-duel-room", t0 + 3.0)
    # After the duel's game: the result (the fights of the tally), the
    # server's count, the rematch. P2 here (MANGO sent the first fist).
    import types
    sf2ce = mm.page_ids()["mame:sf2ce"]
    lob = {"first": 2, "members": [{"name": "MANGO", "first": 1}, {"name": "BIGBLUE", "first": 2}]}
    party = types.SimpleNamespace(party_id="d7", game={"ft": 5}, host={"id": 21}, link=None)
    mm.last_duel = {"game": "mame:sf2ce", "p1": mango, "p2": me}
    mm.show_outcome(party, sf2ce, [1, 2, 2, 1, 2, 1, 2, 2], lob)
    save(mm, "53-result-win-counting", 6000.3)
    mm.outcome["server"] = {"matches": [{"winner": me["id"]}], "agreed": 8, "fights": 8}
    mm.outcome["them"] = True
    save(mm, "53b-result-counted-rematch", 6000.2)
    mm.outcome["me"], mm.outcome["them"], mm.outcome["sel"] = True, False, 0
    save(mm, "53c-result-waiting-rematch", 6000.2)
    party.game = {"ft": 0}
    mm.show_outcome(party, sf2ce, [1, 1, 2, 1, 1, 2, 1], lob)
    mm.outcome["server"] = {"matches": [{}] * 4, "agreed": 4, "fights": 7}
    save(mm, "53d-result-free-play-partial", 6000.2)
    party.game = {"ft": 5}
    mm.show_outcome(party, sf2ce, [2, 2, 1], lob)
    mm.outcome["server"] = {"matches": [], "agreed": 3, "fights": 3}
    save(mm, "53e-result-no-result", 6000.2)
    # FairPlay v2: who left a FT halfway (not ahead) loses that series.
    mm.show_outcome(party, sf2ce, [2, 1, 2], lob)
    mm.outcome["server"] = {"matches": [{"winner": me["id"], "score": [1, 2], "forfeit": mango["id"]}],
                            "agreed": 3, "fights": 3, "status": "counted", "forfeit": mango["id"]}
    save(mm, "53f-result-they-left", 6000.2)
    mm.show_outcome(party, sf2ce, [1, 2, 1], lob)          # (behind 1-2 here, and this cabinet left)
    mm.outcome["server"] = {"matches": [{"winner": mango["id"], "score": [2, 1], "forfeit": me["id"]}],
                            "agreed": 3, "fights": 3, "status": "counted", "forfeit": me["id"]}
    save(mm, "53g-result-you-left", 6000.2)
    # The report: REPORT on the right, its reasons, then REPORTED.
    mm.outcome["server"] = {"matches": [], "agreed": 3, "fights": 3, "status": "nothing"}
    mm.outcome["sel"] = 2
    save(mm, "53h-result-report", 6000.2)
    mm.act("b1")
    assert mm.overlay == "report", mm.overlay
    mm.act("down")
    save(mm, "53i-report-reasons", 6000.2)
    mm.act("b1")
    mm.on_report_msg({"t": "report", "op": "sent", "who": mango["id"]})
    save(mm, "53j-result-reported", 6000.2)
    mm.close_outcome()


def countdown_frames(mm, out):
    """The room full: the countdown in the middle and, at the end, the TV switching off (30 fps)."""
    import pygame
    lobby = mm.party.link._lobby
    frames = os.path.join(out, "countdown-frames")
    os.makedirs(frames, exist_ok=True)
    n = 0
    left = 3.0
    while left > -0.04:
        mm.party.link._lobby = dict(lobby, left=max(0.0, left), first=2, take=1)
        mm.draw(3000.0 + n / 30)
        img = pygame.transform.scale(mm.back, (mm.back.get_width() * SCALE, mm.back.get_height() * SCALE))
        pygame.image.save(img, os.path.join(frames, "%03d.png" % n))
        n += 1
        left -= 1 / 30
    mm.party.link._lobby = lobby
    print("countdown-frames:", n)


def pulse_frames(prog, mm, out):
    """WAITING PLAYERS pulsing with the sonar: one ping to the next, 10 frames a second."""
    import pygame
    party = mm.party
    mm.party = FakeParty("10.207.3.1", party.peers, lobby_of(["10.207.3.1", "10.207.3.2"], role="host"), role="host")
    base = 2000.0
    mm.sonar_next = base
    frames = os.path.join(out, "pulse-frames")
    os.makedirs(frames, exist_ok=True)
    steps = round(prog.SONAR_EVERY / 0.1)
    for i in range(steps):
        mm.draw(base + i * 0.1)
        img = pygame.transform.scale(mm.back, (mm.back.get_width() * SCALE, mm.back.get_height() * SCALE))
        pygame.image.save(img, os.path.join(frames, "%03d.png" % i))
    mm.party, mm.sonar_next = party, None
    print("pulse-frames:", steps)


def switch_frames(prog, make, out):
    """The page switch as on the cabinet: right on the GAME LIST strip, the
    stop (PICK_WAIT), the strip fading and the double door, at 30 fps."""
    import pygame
    import feview
    clock = Clock()
    modules = (prog, prog.fefront, feview)
    saved = [m.time for m in modules]
    for m in modules:
        m.time = clock
    try:
        mm, _ = make()
        mm.shot = None                       # (made without video; now the animations run)
        mm.overlay = None
        to_page(mm, "mame")
        mm.cursor = online_row(mm, "mame:sf2ce")
        frames = os.path.join(out, "switch-frames")
        os.makedirs(frames, exist_ok=True)
        n = 0

        def frame():
            nonlocal n
            mm.tick(clock.t)
            mm.draw(clock.t)
            img = pygame.transform.scale(mm.back, (mm.back.get_width() * SCALE, mm.back.get_height() * SCALE))
            pygame.image.save(img, os.path.join(frames, "%03d.png" % n))
            n += 1
            clock.t += STEP
        for _ in range(10):
            frame()
        mm.act("right")
        fe = prog.fefront
        total = fe.PICK_WAIT + fe.RIBBON_HOLD + fe.RIBBON_FADE + 0.85 + 0.3
        for _ in range(round(total / STEP)):
            frame()
        print("switch-frames:", n)
    finally:
        for m, t in zip(modules, saved):
            m.time = t


def make_gif(out):
    from PIL import Image
    frames = os.path.join(out, "switch-frames")
    names = sorted(f for f in os.listdir(frames) if f.endswith(".png"))
    images = [Image.open(os.path.join(frames, f)).convert("RGB") for f in names]
    gif = os.path.join(out, "14-page-switch.gif")
    images[0].save(gif, save_all=True, append_images=images[1:], duration=round(STEP * 1000), loop=0,
                   optimize=False)
    # A sheet of every third frame, 6 across, at 1x.
    pick = images[::3]
    w, h = images[0].width // SCALE, images[0].height // SCALE
    cols = 6
    sheet = Image.new("RGB", (cols * w, ((len(pick) + cols - 1) // cols) * h))
    for i, im in enumerate(pick):
        sheet.paste(im.resize((w, h), Image.NEAREST), ((i % cols) * w, (i // cols) * h))
    sheet.save(os.path.join(out, "14-page-switch-frames.png"))
    print(gif, len(images), "frames")
    for folder, name, ms in (("globe-frames", "25-title-globe.gif", 125), ("pulse-frames", "26-room-pulse.gif", 100),
                              ("countdown-frames", "27-room-countdown.gif", 33),
                              ("swipe-rise-frames", "41b-swipe-rise.gif", 33),
                              ("swipe-pass-frames", "44-swipe-pass.gif", 33),
                              ("swipe-duel-frames", "45-swipe-duel.gif", 33),
                              ("swipe-down-frames", "47-swipe-down.gif", 33),
                              ("duel-frames", "51c-duel.gif", 33)):
        path = os.path.join(out, folder)
        if not os.path.isdir(path):
            continue
        names = sorted(f for f in os.listdir(path) if f.endswith(".png"))
        images = [Image.open(os.path.join(path, f)).convert("RGB") for f in names]
        gif = os.path.join(out, name)
        images[0].save(gif, save_all=True, append_images=images[1:], duration=ms, loop=0, optimize=False)
        print(gif, len(images), "frames")


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--gif":
        make_gif(sys.argv[2])
        return 0
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    shots(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, sys.argv[3] if len(sys.argv) > 3 else None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
