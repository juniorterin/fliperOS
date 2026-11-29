#!/usr/bin/env python3
"""The Matchmaker: its data (fliperos-setup/gui/mmdata.py: the pages per
emulator or core, the game ids, the rows of a page and of a game's lobby)
and the program (gui/fliperos-matchmaker, with the fake library and online
session of tools/matchmaker/shots.py; needs pygame).

    docker run --rm -v "$PWD:/w" -w /w fliperos-guitest python3 tests/test_matchmaker.py
"""
import importlib.util
import json
import os
import re
import sys
import tempfile
import time
import types
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GUI = os.path.join(ROOT, "fliperos-setup", "gui")
sys.path.insert(0, GUI)

import mmdata  # noqa: E402

SYSTEMS = [
    {"key": "mame", "exe": "/x/fliperos-kms-run", "args": "groovymame [name]"},
    {"key": "naomi", "exe": "/x/fliperos-kms-run", "args": "flycast [rom]"},
    {"key": "atomiswave", "exe": "/x/fliperos-kms-run", "args": "flycast [rom]"},
    {"key": "retroarch/fbneo", "exe": "/x/fliperos-kms-run", "args": "retroarch -L fbneo"},
    {"key": "retroarch/mame2010", "exe": "/x/fliperos-kms-run", "args": "retroarch -L mame2010"},
    {"key": "model2", "exe": "/x/fliperos-x11-run", "args": "fliperos-model2 [name]"},
    {"key": "hbmame", "exe": "/x/fliperos-kms-run", "args": "hbgroovymame [name]"},
]


def deterministic(key):
    return key == "retroarch/fbneo"


class PagesTests(unittest.TestCase):
    def test_one_page_per_emulator_or_core_never_per_console(self):
        pages = mmdata.pages(SYSTEMS, deterministic)
        self.assertEqual([p["name"] for p in pages], ["GROOVYMAME", "HBGROOVYMAME", "FLYCAST", "FBNEO"])
        flycast = pages[2]
        self.assertEqual([s["key"] for s in flycast["systems"]], ["naomi", "atomiswave"])

    def test_dojo_names_the_flycast_page(self):
        self.assertEqual(mmdata.page_of({"key": "naomi2"}, dojo=True), ("flycast", "FLYCAST DOJO"))

    def test_cores_without_rollback_and_other_emulators_are_left_out(self):
        self.assertIsNone(mmdata.page_of({"key": "retroarch/mame2010"}, deterministic))
        self.assertIsNone(mmdata.page_of({"key": "model2"}, deterministic))

    def test_game_ids(self):
        self.assertEqual(mmdata.game_id("mame", {"Name": "sf2ce"}), "mame:sf2ce")
        self.assertIsNone(mmdata.game_id("mame", {"Name": "Bad Name!"}))


class LobbyRowsTests(unittest.TestCase):
    PLAYERS = [
        {"id": 1, "nick": "MANGO", "tag": "a7k2", "state": "looking"},
        {"id": 2, "nick": "KIWI", "tag": "0f3d", "state": "playing", "group": "m1", "kind": "match", "score": "2-1"},
        {"id": 3, "nick": "LYNX", "tag": "9q2m", "state": "playing", "group": "m1", "kind": "match", "score": "2-1"},
        {"id": 4, "nick": "OTTER", "tag": "b52c", "state": "party", "group": "p1", "kind": "party", "score": "2/2"},
        {"id": 5, "nick": "GUAVA", "tag": "3mxp", "state": "download", "group": "p1", "kind": "party", "pct": 45},
        {"id": 6, "nick": "ACAI", "tag": "77rt", "state": "idle"},
    ]

    def test_who_plays_together_is_one_row_with_them_inside(self):
        rows = mmdata.lobby_rows(self.PLAYERS)
        kinds = [(r["kind"], r.get("name") or r.get("text") or r["player"]["nick"]) for r in rows]
        self.assertEqual(kinds, [
            ("group", "LOOKING"), ("player", "MANGO"),
            ("group", "PLAYING"), ("sub", "KIWI VS LYNX"), ("player", "KIWI"), ("player", "LYNX"),
            ("group", "IN PARTY"), ("sub", "PARTY OTTER"), ("player", "OTTER"), ("player", "GUAVA"),
            ("group", "IDLE")])
        match = rows[3]
        self.assertEqual(match["right"], "2-1")
        self.assertEqual([r["level"] for r in rows[4:6]], [2, 2])
        self.assertEqual(rows[7]["right"], "2/2")

    def test_idle_opens_and_a_match_closes(self):
        rows = mmdata.lobby_rows(self.PLAYERS, opened={"IDLE": True}, open_subs={"m1": False})
        names = [r.get("name") or r.get("text") or r["player"]["nick"] for r in rows]
        self.assertNotIn("KIWI", names)
        self.assertEqual(names[-1], "ACAI")

    def test_counts_are_players(self):
        rows = mmdata.lobby_rows(self.PLAYERS)
        self.assertEqual({r["name"]: r["count"] for r in rows if r["kind"] == "group"},
                         {"LOOKING": 1, "PLAYING": 2, "IN PARTY": 2, "IDLE": 1})




class SeparateProgramTests(unittest.TestCase):
    """The Matchmaker is its own program (a frontend of the sessions table,
    with its own icon) built on the standard frontend: it inherits the class,
    and the frontend never loads anything of the online."""

    def test_it_is_a_session_of_its_own(self):
        with open(os.path.join(ROOT, "config", "fliperos-sessions.conf"), encoding="utf-8") as f:
            rows = [line.split("|") for line in f.read().splitlines() if line and not line.startswith("#")]
        row = next(r for r in rows if r[0] == "matchmaker")
        self.assertEqual(row[1:4], ["kms", "/usr/local/lib/fliperos-setup/gui/fliperos-matchmaker", ""])
        with open(os.path.join(ROOT, "fliperos-rootfs.sh"), encoding="utf-8") as f:
            self.assertIn('"$root/usr/local/lib/fliperos-setup/gui/fliperos-matchmaker"', f.read())

    def test_it_inherits_the_frontend_and_the_frontend_stays_offline(self):
        with open(os.path.join(GUI, "fliperos-matchmaker"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn('os.path.join(HERE, "fliperos-frontend")', text)
        self.assertRegex(text, r"class Matchmaker\(fefront\.Frontend\)")
        for name in ("fliperos-frontend", "feview.py"):
            with open(os.path.join(GUI, name), encoding="utf-8") as f:
                self.assertNotRegex(f.read(), r"import (feonline|fetunnel|mmdata|mmview|mmparty)\b", name)

    def test_the_setup_icon_is_16_by_16_in_the_theme_letters(self):
        with open(os.path.join(GUI, "theme.py"), encoding="utf-8") as f:
            text = f.read()
        art = re.search(r'ICONS\["matchmaker"\] = """(.*?)"""', text, re.S).group(1).split()
        self.assertEqual((len(art), {len(r) for r in art}), (16, {16}))
        self.assertLessEqual(set("".join(art)) - {"."}, set("PKCFMGORYDLB"))

    def test_every_icon_the_screens_load_exists(self):
        with open(os.path.join(GUI, "mmview.py"), encoding="utf-8") as f:
            text = f.read()
        names = set(re.findall(r'icon\("([a-z0-9_]+)"', text))
        names |= {"ping_%d" % n for n in range(1, 5)} | {"retry_32", "back_32"}
        missing = [n for n in sorted(names) if not os.path.isfile(os.path.join(GUI, "icons", "matchmaker", n + ".png"))]
        self.assertEqual(missing, [])


@unittest.skipUnless(importlib.util.find_spec("pygame"), "needs pygame (fliperos-guitest)")
class ProgramTests(unittest.TestCase):
    """The program with the fake library and online session of the shots."""

    @classmethod
    def setUpClass(cls):
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
        cls.home = tempfile.TemporaryDirectory()
        os.environ["HOME"] = os.environ["FLIPEROS_HOME"] = cls.home.name
        sys.path.insert(0, os.path.join(ROOT, "tools", "matchmaker"))
        import shots
        cls.shots = shots
        cls.prog = shots.load_program()
        cls.prog.CONFIG = os.path.join(cls.home.name, "matchmaker.json")
        cls.fe_config = os.path.join(cls.home.name, "frontend.json")
        cls.prog.fefront.CONFIG = cls.fe_config

    @classmethod
    def tearDownClass(cls):
        cls.home.cleanup()

    def setUp(self):
        for path in (self.prog.CONFIG, self.fe_config):
            if os.path.exists(path):
                os.unlink(path)
        self.write_frontend({"controls_seen": True, "category": "@arcade", "positions": {"@arcade": "galaga"}})

    def write_frontend(self, data):
        with open(self.fe_config, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def read(self, path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def make(self, check="ok", guide=False):
        self.online = self.shots.FakeOnline()
        checks = []

        def fake_check():
            checks.append(1)
            return check if len(checks) == 1 else "ok"
        self.checks = checks
        mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x"), library=self.shots.fake_library(None),
                                  online=self.online, check=fake_check,
                                  netplay_core=lambda k: k == "retroarch/fbneo", nick="FLIPEROS")
        if not guide and mm.overlay == "guide":
            mm.act("b2")                         # the guide closes with any button
        return mm

    def ids(self, mm):
        """Each row: the group ("@online") or the game's id; a clone row, "<id"."""
        out = []
        for g, level, extra in mm.rows:
            if g is None:
                out.append("@" + extra[1])
            else:
                out.append(("<" if level else "") + (mm.gid_of(g) or g["Name"]))
        return out

    def row_of(self, mm, gid, online=True):
        return (self.shots.online_row if online else self.shots.list_row)(mm, gid)

    # ── The frontend, inherited ──
    def test_pages_are_the_emulators_with_the_system_logo_and_online_now_on_top(self):
        mm = self.make()
        self.assertEqual([p["name"] for p in mm.cats], ["GROOVYMAME", "FLYCAST", "FBNEO"])
        self.assertEqual([p["logo"] for p in mm.cats], ["MAME", "Naomi", "FinalBurn Neo"])
        self.assertEqual(mm.view.cat_logo(mm.category()), "MAME")
        self.assertEqual(mm.screen, "home")
        self.assertEqual(self.ids(mm)[:5], ["@online", "mame:sf2ce", "mame:kof98", "mame:xmen", "mame:rbff2"])
        self.assertTrue(mm.rows[4][0].get("_missing"))
        # The list of the page follows, as in the frontend (a game with people repeats there, like RECENT).
        self.assertIn("mame:1944", self.ids(mm)[5:])
        mm.draw(time.monotonic())

    def test_a_globe_turns_left_of_the_system_logo(self):
        import pygame
        mm = self.make()
        mmv, fv = mm.mmv, mm.view
        sheet = mmv.icon("globe_spin")
        n = sheet.get_width() // sheet.get_height()
        self.assertEqual((sheet.get_width() % sheet.get_height(), n), (0, 24))
        mm.abs_now = 100.0
        first = mm.title_mark()
        mm.abs_now += 1 / mmv.GLOBE_FPS
        self.assertIsNot(mm.title_mark(), first)                  # the next step of the turn
        mm.abs_now = 100.0 + n / mmv.GLOBE_FPS
        self.assertIs(mm.title_mark(), first)                     # a whole turn
        # The pair (globe and name; here no logo is made) in the middle of the band.
        ui = pygame.Surface((fv.WW, fv.HH), pygame.SRCALPHA)
        fv.title_logo(ui, "NO SUCH SYSTEM", first, "GROOVYMAME")
        text = fv.title_text("GROOVYMAME", 240 - first.get_width() - fv.TITLE_GAP)
        gx = (fv.WW - text.get_width() - first.get_width() - fv.TITLE_GAP) // 2
        self.assertGreater(ui.get_at((gx + first.get_width() // 2, 18)).a, 0)
        self.assertEqual(ui.get_at((gx - 3, 18)).a, 0)            # a gap before the rainbow
        # The frontend's own band, without the mark, stays as it was.
        plain = pygame.Surface((fv.WW, fv.HH), pygame.SRCALPHA)
        fv.title_logo(plain, "NO SUCH SYSTEM")
        self.assertEqual(plain.get_bounding_rect().width, 0)
        mm.draw(time.monotonic())

    def test_the_tab_has_no_view_and_no_commercial_mode(self):
        fe = self.prog.fefront
        self.write_frontend({"controls_seen": True, "commercial": True, "coin_minutes": 10, "credit_until": 5.0})
        mm = self.make()
        self.assertFalse(mm.commercial)
        self.assertEqual(mm.fe_options(), [fe.OPT_TRANSITION, fe.OPT_CLONES, fe.OPT_HIDDEN, fe.OPT_CONTROLS,
                                           fe.OPT_SOUNDS, fe.OPT_POWER])
        mm.cursor = self.row_of(mm, "mame:garou", online=False)
        mm.act("tab")
        for _ in range(11):
            mm.act("down")                            # past the game's and the Matchmaker's: TRANSITION, not VIEW
        self.assertEqual(mm.ov["sel"], fe.OPT_TRANSITION)
        mm.act("up")
        self.assertEqual(mm.ov["sel"], ("row", "sonar"))
        mm.ov["sel"] = fe.OPT_POWER
        mm.act("down")                                # no COMMERCIAL MODE after POWER: back to the top
        self.assertEqual(mm.ov["sel"], 0)
        mm.draw(time.monotonic())
        mm.act("tab")
        mm.show_clones = False
        mm.remember()                                 # the frontend's commercial mode stays as it was
        data = self.read(self.fe_config)
        self.assertEqual((data["commercial"], data["coin_minutes"], data["credit_until"], data["clones"]),
                         (True, 10, 5.0, False))
        # The frontend itself keeps every row (the minutes per coin with the commercial mode on).
        plain = types.SimpleNamespace(commercial=True)
        plain.option_count = types.MethodType(fe.Frontend.option_count, plain)
        self.assertEqual(fe.Frontend.fe_options(plain), list(range(fe.OPT_MODE, fe.OPT_COIN + 1)))
        plain.commercial = False
        self.assertEqual(fe.Frontend.fe_options(plain), list(range(fe.OPT_MODE, fe.OPT_COIN)))

    def test_the_tab_has_a_matchmaker_options_area(self):
        fe = self.prog.fefront
        mm = self.make()
        keys = ["player", "connection", "show", "auto", "relay", "sonar"]
        self.assertEqual(mm.tab_sections(), [("MATCHMAKER OPTIONS", keys)])
        rows = mm.tab_rows()
        self.assertEqual(rows[5:11], [("row", k) for k in keys])
        self.assertEqual(rows[11], fe.OPT_TRANSITION)
        mm.cursor = self.row_of(mm, "mame:garou", online=False)
        mm.act("tab")
        for _ in range(5):
            mm.act("down")                                # past the game's options: the player
        self.assertEqual(mm.ov["sel"], ("row", "player"))
        mm.draw(time.monotonic())
        mm.act("b1")                                      # the nickname keyboard
        self.assertEqual(mm.overlay, "rename")
        mm.act("b2")
        mm.overlay, mm.ov = "options", {"sel": ("row", "player")}
        for _ in range(4):
            mm.act("down")
        self.assertEqual((mm.ov["sel"], mm.option_on("relay")), (("row", "relay"), False))
        mm.act("b1")
        self.assertTrue(mm.option_on("relay"))
        self.assertTrue(self.read(self.prog.CONFIG)["relay_only"])
        mm.act("down")
        mm.act("left")
        self.assertFalse(mm.option_on("sonar"))
        mm.draw(time.monotonic())
        mm.act("down")                                    # then the frontend's
        self.assertEqual(mm.ov["sel"], fe.OPT_TRANSITION)
        mm.act("tab")
        # With the sonar off the room stays quiet.
        pings = []
        mm.play_sonar = lambda: pings.append(1)
        mm.screen, mm.sonar_next = "room", 0.0
        mm.sonar_tick(1.0, "more")
        self.assertEqual(pings, [])
        # The lobby's Tab opens on the Matchmaker's area.
        mm.screen = "lobby"
        mm.lobby_act("tab")
        self.assertEqual(mm.ov["sel"], ("row", "player"))
        # The frontend's own Tab has no such area.
        plain = types.SimpleNamespace(commercial=False)
        plain.option_count = types.MethodType(fe.Frontend.option_count, plain)
        plain.fe_options = types.MethodType(fe.Frontend.fe_options, plain)
        self.assertEqual(fe.Frontend.tab_rows(plain), list(range(fe.OPT_COIN)))

    def test_the_player_picks_a_nickname_up_to_12(self):
        mm = self.make()
        self.assertEqual(mm.my_nick(), "FLIPEROS")                      # (none chosen: the cabinet's name)
        mm.overlay, mm.ov = "options", {"sel": ("row", "player")}
        mm.act("b1")                                                   # the frontend's Rename keyboard
        self.assertEqual((mm.overlay, mm.ov["max"], mm.ov["title"]), ("rename", 12, "Nickname"))
        for _ in range(8):
            mm.act("backspace")
        mm.act("char:mango.42-x!")                                     # only letters, digits, space and -
        self.assertEqual(mm.ov["value"], "MANGO42-X")
        mm.act("char:abcdefgh")
        self.assertEqual(mm.ov["value"], "MANGO42-XABC")               # 12 at most
        mm.draw(time.monotonic())
        mm.ov["key"] = (4, 2)                                          # SAVE
        mm.act("b1")
        self.assertIsNone(mm.overlay)
        self.assertEqual((mm.my_nick(), self.read(self.prog.CONFIG)["nick"]), ("MANGO42-XABC", "MANGO42-XABC"))
        self.assertIn(("rename", "MANGO42-XABC"), self.online.sent)    # online again with it
        # The server refuses it: the one before comes back.
        self.online.state["status"], self.online.state["error"] = "refused", "nick"
        self.online.changed.set()
        mm.tick(time.monotonic())
        self.assertEqual((mm.my_nick(), mm.screen), ("FLIPEROS", "home"))
        self.assertNotIn("nick", self.read(self.prog.CONFIG))
        self.assertEqual(self.online.sent[-1], ("rename", "FLIPEROS"))
        self.assertIn("NOT ALLOWED", mm.toast[0])

    def test_a_refused_nickname_at_the_start_offers_another(self):
        mm = self.make()
        self.online.state["status"], self.online.state["error"] = "refused", "nick"
        self.online.changed.set()
        mm.tick(time.monotonic())
        self.assertEqual((mm.screen, mm.offline), ("offline", "nick"))
        mm.draw(time.monotonic())
        mm.act("b1")                                                   # NICKNAME
        self.assertEqual(mm.overlay, "rename")
        self.online.state["status"], self.online.state["error"] = "online", None
        mm.ov["value"], mm.ov["key"] = "KIWI", (4, 2)
        mm.act("b1")
        self.assertEqual((mm.screen, mm.my_nick()), ("home", "KIWI"))

    def test_show_my_game_goes_with_the_presence(self):
        mm = self.make()
        self.assertIn(("presence", {"show": True}), self.online.sent)      # said on connecting
        mm.mm_option_act("show", "b1")
        self.assertEqual(self.online.sent[-1], ("presence", {"show": False}))
        self.assertIs(self.read(self.prog.CONFIG)["show_game"], False)
        self.assertFalse(mm.option_on("show"))

    def host_room(self, mm):
        """This cabinet opens the X-Men party and the server answers."""
        made = []
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class(made)
        self.card_on(mm, "mame:xmen")
        mm.card["sel"] = [t["kind"] for t in mm.card["tiles"]].index("party")
        mm.act("b1")
        self.online.inbox = [{"t": "party", "op": "opened", "party": "p3", "addr": "10.207.3.1"}]
        mm.tick(time.monotonic())
        return made

    def test_auto_accept_off_shows_the_card_and_the_host_answers(self):
        mm = self.with_parties(self.make())
        mm.mm_option_act("auto", "b1")                                  # AUTO-ACCEPT off
        self.host_room(mm)
        opened = next(m for k, m in self.online.sent if k == "send" and m.get("op") == "open")
        self.assertIs(opened["approve"], True)
        card = {"id": 7, "nick": "GUAVA", "tag": "3mxp", "conn": "wifi", "rtt": 64, "last_game": "mame:kof98",
                "since": 1795000000, "matches": 0, "wins": 0, "losses": 0}
        self.online.inbox = [{"t": "party", "op": "knock", "party": "p3", "who": card}]
        mm.tick(time.monotonic())
        self.assertEqual((mm.overlay, mm.ov["sel"], mm.ov["who"]["id"]), ("knock", 0, 7))
        self.assertEqual(mm.game_title("mame:kof98"), "The King of Fighters '98 - The Slugfest")
        mm.draw(time.monotonic())
        mm.act("b1")                                                     # ACCEPT
        self.assertEqual(self.online.sent[-1], ("send", {"t": "party", "op": "answer", "who": 7, "ok": True}))
        self.assertIsNone(mm.overlay)
        # One more, declined with 2; one that gives up takes its card away.
        self.online.inbox = [{"t": "party", "op": "knock", "party": "p3", "who": dict(card, id=8)},
                             {"t": "party", "op": "knock", "party": "p3", "who": dict(card, id=9)}]
        mm.tick(time.monotonic())
        mm.act("b2")
        self.assertEqual(self.online.sent[-1], ("send", {"t": "party", "op": "answer", "who": 8, "ok": False}))
        mm.tick(time.monotonic())
        self.assertEqual(mm.ov["who"]["id"], 9)
        self.online.inbox = [{"t": "party", "op": "knock-gone", "party": "p3", "who": 9}]
        mm.tick(time.monotonic())
        self.assertEqual((mm.overlay, mm.knocks), (None, []))
        # AUTO-ACCEPT on again: the server is told, and a knock gets in at once.
        mm.mm_option_act("auto", "b1")
        self.assertEqual(self.online.sent[-1], ("send", {"t": "party", "op": "approve", "on": False}))
        self.online.inbox = [{"t": "party", "op": "knock", "party": "p3", "who": dict(card, id=10)}]
        mm.tick(time.monotonic())
        self.assertEqual(self.online.sent[-1], ("send", {"t": "party", "op": "answer", "who": 10, "ok": True}))
        self.assertIsNone(mm.overlay)

    def test_who_knocks_waits_for_the_host(self):
        mm = self.with_parties(self.make())
        self.card_on(mm, "mame:sf2ce")
        mm.act("b1")                                                     # JOIN OTTER#b52c
        host = {"id": 6, "nick": "OTTER", "tag": "b52c"}
        self.online.inbox = [{"t": "party", "op": "waiting", "party": "p1", "host": host}]
        mm.tick(time.monotonic())
        view = mm.room_view()
        self.assertEqual((view["status"], view["host"]["nick"]), ("knocking", "OTTER"))
        mm.draw(time.monotonic())
        mm.tick(time.monotonic() + 30)                                   # longer than the server's 12 s
        self.assertEqual(mm.screen, "room")
        mm.tick(time.monotonic() + self.prog.KNOCK_WAIT + 1)
        self.assertEqual((mm.screen, mm.message[0]), ("home", "THE HOST DID NOT ANSWER"))
        self.assertIn(("send", {"t": "party", "op": "leave"}), self.online.sent)
        # Declined.
        self.card_on(mm, "mame:sf2ce")
        mm.act("b1")
        self.online.inbox = [{"t": "party", "op": "waiting", "party": "p1", "host": host},
                             {"t": "party", "op": "error", "code": "declined"}]
        mm.tick(time.monotonic())
        self.assertEqual((mm.screen, mm.message[0]), ("home", "THE HOST SAID NO"))

    def test_the_guide_shows_after_connecting(self):
        mm = self.make("internet", guide=True)
        self.assertEqual((mm.screen, mm.overlay), ("offline", None))      # not over the warning
        mm.act("b1")                                                      # TRY AGAIN
        self.assertEqual((mm.screen, mm.overlay), ("home", "guide"))
        mm.draw(time.monotonic())
        mm.act("b1")
        self.assertIsNone(mm.overlay)

    def test_the_first_time_the_frontend_controls_come_first(self):
        self.write_frontend({})
        mm = self.make(guide=True)
        self.assertEqual(mm.overlay, "controls")

    def test_clones_are_grouped_under_the_parent(self):
        mm = self.make()
        i = self.row_of(mm, "mame:sf2ce", online=False)
        self.assertEqual([c["Name"] for c in mm.rows[i][2]], ["sf2cej", "sf2ceua"])   # (by title: Japan, USA)
        self.assertNotIn("mame:sf2ceua", self.ids(mm))
        mm.cursor = i
        mm.act("b1")                                       # opens the [+]
        self.assertIsNone(mm.card)
        self.assertEqual(self.ids(mm)[i + 1:i + 4], ["<mame:sf2ce", "<mame:sf2cej", "<mame:sf2ceua"])
        mm.act("down")
        mm.act("b1")                                       # a version: its card
        self.assertEqual(mm.card["id"], "mame:sf2cej")

    def test_tab_filters_favourites_and_letters_are_the_frontends(self):
        mm = self.make()
        mm.cursor = self.row_of(mm, "mame:garou", online=False)
        mm.act("tab")
        self.assertEqual(mm.overlay, "options")
        mm.draw(time.monotonic())
        mm.act("tab")
        mm.act("b5")
        self.assertEqual(mm.overlay, "filter")
        mm.ov["sel"] = 1 + [mm.lib.filters[i]["name"] for i in mm.ov["items"]].index("4 Players")
        mm.act("b1")
        self.assertEqual([g for g in self.ids(mm) if not g.startswith("@")], ["mame:xmen", "mame:xmen"])
        mm.act("b5")
        mm.ov["sel"] = 1 + [mm.lib.filters[i]["name"] for i in mm.ov["items"]].index("All Games")
        mm.act("b1")
        mm.cursor = self.row_of(mm, "mame:garou", online=False)
        mm.act("b4")
        self.assertEqual(mm.rows[mm.cursor][0].get("Favourite"), "1")
        self.assertIn("@fav", self.ids(mm))
        # The letter jump skips ONLINE NOW and the groups: G (garou) -> S (samsho2).
        mm.cursor = self.row_of(mm, "mame:garou", online=False)
        mm.letter_jump(1)
        self.assertEqual(mm.rows[mm.cursor][0]["Name"], "samsho2")
        self.assertEqual(mm.letter[0], "S")

    def test_settings_are_shared_and_the_page_is_its_own(self):
        controls = {"up": {"keys": [103]}}
        self.write_frontend({"controls_seen": True, "category": "@arcade", "controls": controls, "mode": "flow"})
        mm = self.make()
        self.assertEqual(mm.mode, "list")
        mm.act("right")
        self.assertTrue(mm.picking)
        self.assertEqual(mm.category()["name"], "GROOVYMAME")       # the strip moves first
        mm.act("b1")
        self.assertEqual(mm.category()["name"], "FLYCAST")
        self.assertEqual(self.ids(mm)[:2], ["@online", "flycast:mvsc2"])
        self.assertEqual(mm.cursor, 1)                      # a new page: on its fullest online game
        mm.show_clones = False
        mm.remember()
        fe, own = self.read(self.fe_config), self.read(self.prog.CONFIG)
        self.assertEqual((fe["category"], fe["mode"], fe["clones"]), ("@arcade", "flow", False))
        self.assertEqual(own["category"], "@mm/flycast")
        self.assertNotIn("controls", own)
        again = self.make()
        self.assertEqual(again.category()["name"], "FLYCAST")

    def test_without_internet_the_warning_then_try_again(self):
        mm = self.make("internet")
        self.assertEqual((mm.screen, mm.offline), ("offline", "internet"))
        mm.draw(time.monotonic())
        self.assertEqual(mm.act("b1"), None)          # TRY AGAIN
        self.assertEqual((len(self.checks), mm.screen), (2, "home"))

    def test_back_on_the_warning_asks_then_closes(self):
        mm = self.make("server")
        mm.act("right")
        self.assertIsNone(mm.act("b1"))                       # BACK: the question first, NO chosen
        self.assertEqual((mm.overlay, mm.ov["sel"]), ("exit", 1))
        mm.draw(time.monotonic())
        mm.act("b1")                                          # NO: still on the warning
        self.assertEqual((mm.overlay, mm.screen), (None, "offline"))
        mm.act("b2")                                          # 2 asks too
        mm.act("left")
        self.assertEqual(mm.act("b1"), "quit")                # YES

    def test_leaving_the_matchmaker_asks_first(self):
        mm = self.make()
        mm.act("b2")                                          # 2 on the list: the frontend's question...
        self.assertEqual(mm.overlay, "exit")
        self.assertEqual(mm.EXIT_QUESTION, "LEAVE THE MATCHMAKER?")     # ...with the Matchmaker's words
        mm.draw(time.monotonic())
        mm.act("b2")                                          # 2 again: it stays
        self.assertIsNone(mm.overlay)
        # While connecting, too; the guide waits for the question to close.
        mm.after_connect, mm.screen = ("guide", {}), "checking"
        mm.act("b2")
        self.assertEqual(mm.overlay, "exit")
        mm.screen = "home"
        mm.tick(time.monotonic())
        self.assertEqual(mm.overlay, "exit")
        mm.act("b1")                                          # NO
        mm.tick(time.monotonic())
        self.assertEqual(mm.overlay, "guide")

    def to_lobby(self, mm):
        """1 on the game: its card; the LOBBY tile is the last one."""
        mm.act("b1")
        self.assertIsNotNone(mm.card)
        while mm.card["tiles"][mm.card["sel"]]["kind"] != "lobby":
            mm.act("right")
        mm.act("b1")

    def test_the_lobby_tells_the_server_and_back_leaves_it(self):
        mm = self.make()
        mm.cursor = self.row_of(mm, "mame:sf2ce")
        self.to_lobby(mm)
        self.assertEqual(mm.screen, "lobby")
        self.assertIn(("presence", {"state": "idle", "game": "mame:sf2ce", "emu": "mame"}), self.online.sent)
        self.assertIn(("watch", "mame:sf2ce"), self.online.sent)
        self.assertEqual([r["name"] for r in mm.mm_rows if r["kind"] == "group"],
                         ["LOOKING", "PLAYING", "IN PARTY", "IDLE"])
        mm.draw(time.monotonic())
        mm.act("tab")                                 # the frontend's options over the lobby too
        self.assertEqual(mm.overlay, "options")
        mm.draw(time.monotonic())
        mm.act("tab")
        mm.act("b2")
        self.assertEqual(mm.screen, "home")
        self.assertEqual(mm.cursor, self.row_of(mm, "mame:sf2ce"))
        self.assertEqual(self.online.sent[-2:], [("presence", {"state": "idle", "game": None}), ("watch", None)])

    def test_online_now_opens_and_closes_like_recent(self):
        mm = self.make()
        mm.cursor = 0
        mm.act("b1")
        self.assertEqual(self.ids(mm)[:2], ["@online", "mame:1944"])
        mm.act("b1")
        self.assertEqual(self.ids(mm)[1], "mame:sf2ce")
        mm.cursor = 2
        mm.act("b2")                                  # back inside the group: it closes, the cursor on it
        self.assertEqual((self.ids(mm)[1], mm.cursor), ("mame:1944", 0))

    def test_the_counts_follow_the_server_and_the_cursor_stays(self):
        mm = self.make()
        mm.cursor = self.row_of(mm, "mame:xmen")
        self.online.state["counts"] = dict(self.online.state["counts"], **{"mame:garou": {"players": 9}})
        self.online.changed.set()
        mm.tick(time.monotonic())
        self.assertEqual(self.ids(mm)[1], "mame:garou")
        self.assertEqual(mm.gid_of(mm.rows[mm.cursor][0]), "mame:xmen")

    def test_a_refused_cabinet_gets_the_warning(self):
        mm = self.make()
        self.online.state["status"] = "refused"
        self.online.changed.set()
        mm.tick(time.monotonic())
        self.assertEqual((mm.screen, mm.offline), ("offline", "refused"))

    # ── The online party (phase 2) ──
    def with_parties(self, mm):
        for name, value in (("netplay_profile", self.shots.fake_profile), ("local_players", lambda *a: 1)):
            self.addCleanup(setattr, mm.fl, name, getattr(mm.fl, name))
            setattr(mm.fl, name, value)
        return mm

    def card_on(self, mm, gid):
        mm.cursor = self.row_of(mm, gid)
        mm.act("b1")
        mm.refresh()
        return [t["kind"] for t in mm.card_tiles()]

    def test_the_card_joins_the_fullest_open_party_opens_one_or_shows_the_lobby(self):
        mm = self.with_parties(self.make())
        self.assertEqual(self.card_on(mm, "mame:sf2ce"), ["join", "party", "lobby"])
        self.assertEqual(mm.card["tiles"][0]["label"], "JOIN OTTER#b52c")
        self.assertEqual(mm.card["tiles"][0]["slots"], (2, 4, (3, 1)))
        mm.draw(time.monotonic())
        mm.act("b2")
        self.assertIsNone(mm.card)
        self.assertEqual(self.online.sent[-1], ("watch", None))

    def test_a_game_without_an_online_party_has_only_the_lobby(self):
        mm = self.make()                                      # no lockstep GroovyMAME here
        self.assertNotIn("party", self.card_on(mm, "mame:kof98"))

    def test_a_game_this_cabinet_lacks_can_join_but_not_open(self):
        mm = self.with_parties(self.make())
        kinds = self.card_on(mm, "mame:rbff2")
        self.assertNotIn("party", kinds)
        mm.act("b2")
        self.assertIsNone(mm.toggle_fav())                    # no favourite for a game that is not here

    def fake_party_class(self, made):
        shots = self.shots

        class Party(shots.FakeParty):
            def __init__(self, online, msg, game, home, name, relay_only=False):
                super().__init__(msg["addr"], [], shots.lobby_of([msg["addr"]], role="host"), role="host")
                self.started = False
                made.append((msg, game))

            def start(self):
                self.started = True
        return Party

    # ── The favourites of the Matchmaker and the notice of a party in one ──
    def test_the_matchmaker_keeps_its_own_favourites_up_to_fifty(self):
        mm = self.make()
        mm.cursor = self.row_of(mm, "mame:sf2ce", online=False)
        self.assertTrue(mm.toggle_fav())
        self.assertEqual(self.read(self.prog.CONFIG)["favourites"][0],
                         {"id": "mame:sf2ce", "system": "mame", "name": "sf2ce"})
        self.assertEqual(self.online.sent[-1], ("favourites", ["mame:sf2ce"]))   # the server knows
        self.assertFalse(os.path.exists(os.path.join(self.home.name, ".config", "fliperos", "favourites")))
        self.assertIn("sf2ce", [g["Name"] for g in mm.lib.games(mm.category()) if g.get("Favourite") == "1"])
        # Fifty: the 51st is not taken (and says why); taking one out still works.
        mm.cfg["favourites"] = [{"id": "mame:g%d" % i, "system": "mame", "name": "g%d" % i} for i in range(49)] \
            + mm.cfg["favourites"]
        mm.cursor = self.row_of(mm, "mame:xmen", online=False)
        self.assertFalse(mm.toggle_fav())
        self.assertEqual(mm.toast[0], "50 FAVOURITES AT MOST")
        self.assertEqual(len(mm.favs()), 50)
        mm.cursor = self.row_of(mm, "mame:sf2ce", online=False)
        self.assertFalse(mm.toggle_fav())
        self.assertEqual(len(mm.favs()), 49)
        self.assertNotIn("mame:sf2ce", self.online.sent[-1][1])

    # ── FIRST TO: a party of two in FT, in a game with a versus scoreboard ──
    def test_first_to_is_a_tile_only_in_games_with_a_scoreboard_and_picks_three_to_fifteen(self):
        mm = self.with_parties(self.make())
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class([])
        mm.ft_cache[("mame", "xmen")] = False
        self.assertNotIn("ft", self.card_on(mm, "mame:xmen"))                 # no scoreboard: no FT
        mm.close_card()
        mm.ft_cache[("mame", "sf2ce")] = True                                   # (fliperos-versus has)
        kinds = self.card_on(mm, "mame:sf2ce")
        self.assertEqual(kinds[-2:], ["ft", "lobby"])
        mm.card["sel"] = kinds.index("ft")
        mm.act("b1")
        self.assertEqual((mm.overlay, mm.ov["n"]), ("ft", self.prog.FT_FIRST))
        for _ in range(20):
            mm.act("left")
        self.assertEqual(mm.ov["n"], 3)                                         # not under 3
        for _ in range(20):
            mm.act("right")
        self.assertEqual(mm.ov["n"], 15)                                        # nor over 15
        mm.act("down")
        mm.draw(time.monotonic())
        mm.act("b1")
        opened = [m for kind, m in self.online.sent if kind == "send" and m.get("op") == "open"][-1]
        self.assertEqual((opened["ft"], opened["max"], mm.screen), (14, 2, "room"))
        self.assertEqual(self.read(self.prog.CONFIG)["ft"], 14)                 # the next FT starts from it
        self.assertEqual(mm.pending["game"]["ft"], 14)

    def test_the_guest_learns_the_ft_and_each_cabinet_writes_its_side(self):
        mm = self.with_parties(self.make())
        made = []
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class(made)
        mm.join_party({"id": "mame:sf2ce", "game": mm.page_ids()["mame:sf2ce"], "have": True},
                      {"id": "p4", "host": {"nick": "MANGO"}, "used": 1, "max": 2, "ft": 7})
        self.online.inbox = [{"t": "party", "op": "joined", "party": "p4", "addr": "10.207.4.2", "ft": 7,
                              "host": {"id": 9, "addr": "10.207.4.1"}, "members": []}]
        mm.tick(time.monotonic())
        self.assertEqual(made[0][1]["ft"], 7)
        lobby = {"members": [{"number": 1, "name": "MANGO", "first": 1, "take": 1},
                             {"number": 2, "name": "BIG BLUE", "first": 2, "take": 1}], "first": 2}
        party = types.SimpleNamespace(game={"ft": 7}, link=types.SimpleNamespace(lobby=lambda: lobby))
        run = tempfile.mkdtemp()
        old = os.environ.get("XDG_RUNTIME_DIR")
        os.environ["XDG_RUNTIME_DIR"] = run
        try:
            path = mm.write_ft(party, {"Name": "sf2ce"})
        finally:
            if old is None:
                del os.environ["XDG_RUNTIME_DIR"]
            else:
                os.environ["XDG_RUNTIME_DIR"] = old
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "versus_ft=7\nversus_p1=MANGO\nversus_p2=BIG BLUE\nversus_side=2\n"
                                       "versus_game=sf2ce\n")
        self.assertIsNone(mm.write_ft(types.SimpleNamespace(game={}, link=None), {"Name": "sf2ce"}))

    def test_recent_is_the_last_games_played_online(self):
        # The server's history (the newest first, up to 50): on each page, its
        # games that are here, in that order; another page's and a game this
        # cabinet does not have stay out.
        mm = self.make()
        self.online.state["history"] = ["mame:xmen", "flycast:mvsc2", "mame:nothere", "mame:sf2ce"]
        mm.refresh()
        mm.groups_open.add("recent")
        mm.rebuild()
        ids = self.ids(mm)
        at = ids.index("@recent")
        self.assertEqual(ids[at + 1:at + 3], ["mame:xmen", "mame:sf2ce"])
        self.assertNotIn("mame:sf2ce", ids[at + 3:at + 4])
        self.assertEqual(self.prog.RECENT_MAX, 50)

    def favourite_note(self, pid, gid, nick="MANGO"):
        return {"t": "party", "op": "favourite", "party": pid, "game": gid, "emu": "mame",
                "host": {"id": 9, "nick": nick, "tag": "a7k2"}, "places": "1/4", "max": 4, "approve": False}

    def test_a_party_in_a_favourite_is_a_notice_one_at_a_time_for_three_seconds(self):
        mm = self.with_parties(self.make())
        t0 = time.monotonic()
        self.online.inbox = [self.favourite_note("p1", "mame:sf2ce"), self.favourite_note("p2", "mame:xmen", "KIWI"),
                             self.favourite_note("p1", "mame:sf2ce")]
        mm.tick(t0)
        self.assertEqual(mm.fav_notice["msg"]["party"], "p1")
        self.assertEqual([m["party"] for m, _ in mm.fav_notices], ["p2"])          # the same party only once
        before = mm.cursor
        mm.act("down")                                                         # the list still moves
        self.assertNotEqual(mm.cursor, before)
        self.assertEqual(mm.fav_notice["msg"]["party"], "p1")
        mm.draw(t0 + 1.0)
        mm.tick(t0 + self.prog.NOTICE_TIME + 0.1)                              # its 3 s are over: the next
        self.assertEqual(mm.fav_notice["msg"]["party"], "p2")
        mm.act("b2")                                                           # 2: not now
        self.assertIsNone(mm.fav_notice)
        mm.tick(t0 + 5)
        self.assertIsNone(mm.fav_notice)
        # One that waited in the line too long (the Tab was open) is gone.
        mm.overlay = "options"
        self.online.inbox = [self.favourite_note("p3", "mame:sf2ce")]
        mm.tick(t0 + 10)
        self.assertIsNone(mm.fav_notice)
        mm.overlay = None
        mm.tick(t0 + 10 + self.prog.NOTICE_STALE + 1)
        self.assertIsNone(mm.fav_notice)

    def test_join_on_the_notice_asks_for_that_party(self):
        mm = self.with_parties(self.make())
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class([])
        self.online.inbox = [self.favourite_note("p7", "mame:xmen")]
        mm.tick(time.monotonic())
        mm.act("b1")
        self.assertIn(("send", {"t": "party", "op": "join", "party": "p7"}), self.online.sent)
        self.assertEqual((mm.screen, mm.party_row["id"]), ("room", "mame:xmen"))
        self.assertIsNone(mm.fav_notice)

    def test_online_each_cabinet_is_one_player_whatever_controls_it_has(self):
        # Two controls plugged in here: online this cabinet is still one player
        # (the one who connects), so the X-Men party takes 4 cabinets and the
        # room has one YOU (the LAN party would make it P1 and P2).
        mm = self.with_parties(self.make())
        mm.fl.local_players = lambda *a: 2
        seen = []
        fake = mm.fl.netplay_profile
        mm.fl.netplay_profile = lambda system, name, players, local, sets=None: seen.append(local) or fake(
            system, name, players, local, sets)
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class([])
        self.card_on(mm, "mame:xmen")
        mm.card["sel"] = [t["kind"] for t in mm.card["tiles"]].index("party")
        mm.act("b1")
        self.assertEqual(set(seen), {1})                              # the profile of one control
        opened = [m for kind, m in self.online.sent if kind == "send" and m.get("op") == "open"]
        self.assertEqual(opened[-1]["max"], 4)
        self.assertEqual([r.get("you") for r in mm.room_view()["rows"] if r["kind"] == "slot"], [True])

    def test_online_party_asks_the_server_then_the_room_and_back_leaves(self):
        mm = self.with_parties(self.make())
        made = []
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class(made)
        self.card_on(mm, "mame:xmen")
        mm.card["sel"] = [t["kind"] for t in mm.card["tiles"]].index("party")
        mm.act("b1")
        self.assertEqual(mm.screen, "room")
        self.assertIn(("send", {"t": "party", "op": "open", "game": "mame:xmen", "emu": "mame", "max": 4,
                                  "approve": False}),
                      self.online.sent)
        mm.draw(time.monotonic())
        self.online.inbox = [{"t": "party", "op": "opened", "party": "p3", "addr": "10.207.3.1"}]
        mm.tick(time.monotonic())
        self.assertEqual(made[0][1]["name"], "xmen")
        self.assertTrue(mm.party.started)
        self.assertEqual(mm.room_view()["status"], "more")
        mm.draw(time.monotonic())
        party = mm.party
        mm.act("b2")                                  # leaving asks first, with NO chosen
        self.assertEqual((mm.overlay, mm.ov["sel"]), ("leave", 1))
        mm.draw(time.monotonic())
        mm.act("b1")                                  # NO: still in the room
        self.assertEqual((mm.overlay, mm.screen, party.left), (None, "room", False))
        mm.act("b2")
        mm.act("left")                                # YES
        mm.act("b1")
        self.assertTrue(party.left)
        self.assertIsNone(mm.party)
        self.assertEqual((mm.screen, mm.overlay), ("home", None))
        self.assertEqual(mm.cursor, self.row_of(mm, "mame:xmen"))

    def test_the_room_fades_the_music_out_pings_the_sonar_and_fades_it_back(self):
        mm = self.with_parties(self.make())
        fades, pings = [], []
        mm.music.fade = lambda up, seconds=1.2, now=None: fades.append((up, seconds))
        mm.play_sonar = lambda: pings.append(1)
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class([])
        self.card_on(mm, "mame:xmen")
        mm.card["sel"] = [t["kind"] for t in mm.card["tiles"]].index("party")
        mm.act("b1")
        self.assertEqual(fades, [(False, self.prog.MUSIC_OUT)])
        # The waiting text pulses with the sonar: lit on each ping, dark half way, in 5 steps of colour.
        ping, every = mm.sonar_next, self.prog.SONAR_EVERY
        self.assertEqual((mm.pulse(ping), mm.pulse(ping + every / 2), mm.pulse(ping + every)), (1.0, 0.0, 1.0))
        self.assertEqual(sorted({mm.pulse(ping + every * i / 100) for i in range(100)}), [0.0, 0.25, 0.5, 0.75, 1.0])
        t0 = mm.sonar_next - self.prog.SONAR_FIRST
        mm.tick(t0 + 0.5)
        self.assertEqual(pings, [])                   # the first ping a moment after coming in
        mm.tick(t0 + self.prog.SONAR_FIRST)
        mm.tick(t0 + self.prog.SONAR_FIRST + 1.0)
        mm.tick(t0 + self.prog.SONAR_FIRST + self.prog.SONAR_EVERY)
        self.assertEqual(len(pings), 2)
        self.online.inbox = [{"t": "party", "op": "opened", "party": "p3", "addr": "10.207.3.1"}]
        mm.tick(t0 + 6.0)
        mm.party.link._lobby = self.shots.lobby_of(["10.207.3.1"], role="host", plan={"n": 2}, left=2.0)
        before = len(pings)
        mm.tick(t0 + 20.0)                            # the countdown to the game: no ping
        self.assertEqual(len(pings), before)
        mm.act("b2")
        self.assertEqual(mm.overlay, "leave")
        top = self.pygame_surface()
        mm.mmv.draw_leave(mm, top, 0.0)               # the host closes the party for everyone
        mm.act("left")
        mm.act("b1")
        self.assertEqual(fades[-1], (True, self.prog.MUSIC_IN))
        self.assertIsNone(mm.sonar_next)
        mm.tick(t0 + 40.0)
        self.assertEqual(len(pings), before)

    def test_a_full_room_counts_down_in_the_middle_and_switches_off_like_a_tv(self):
        mm = self.with_parties(self.make())
        self.card_on(mm, "mame:xmen")
        mm.card["sel"] = [t["kind"] for t in mm.card["tiles"]].index("party")
        mm.act("b1")
        mm.pending = None
        lobby = self.shots.lobby_of(["10.207.3.1", "10.207.3.2"], role="host", plan={"n": 2}, left=2.5)
        lobby.update(first=1, take=1)
        mm.party = self.shots.FakeParty("10.207.3.1", [], lobby, role="host")
        view = mm.room_view()
        self.assertEqual((view["status"], view["first"], view["take"]), ("starting", 1, 1))

        import mmview as v

        def middle(left):
            mm.party.link._lobby["left"] = left
            mm.draw(time.monotonic())
            return [tuple(mm.back.get_at((x, y)))[:3] for x in range(130, 190, 3)
                    for y in range(v.COUNT_Y, v.COUNT_Y + 56, 3)]
        three, two = middle(2.5), middle(1.5)
        self.assertNotEqual(three, two)                            # 3 then 2, in the middle
        self.assertEqual(middle(2.4), three)                       # the same second, the same number

        # Above the number, the gloves of the duel (in place of GET READY):
        # off the screen when the room fills, touching in the middle with the
        # palette flash, and pulling back at each new second.
        import felink
        import pygame
        lw, rw = v.icon("bump_left").get_width(), v.icon("bump_right").get_width()

        def bump(since, beat=0.5):
            surf = pygame.Surface((320, 240), pygame.SRCALPHA)
            return v.draw_bump(surf, since, beat), surf.get_bounding_rect()
        self.assertEqual(bump(0.0)[1].width, 0)                     # the room just filled: both off the screen
        touch = len(v.BUMP_IN) * v.BUMP_STEP
        self.assertTrue(bump(touch + 0.02)[0])                      # the touch flashes
        flash, box = bump(touch + 0.4)
        self.assertFalse(flash)
        self.assertEqual((box.x, box.width), (160 - v.BUMP_GAP // 2 - lw, lw + rw + v.BUMP_GAP))   # touching in the middle
        flash, recoil = bump(1.01, 0.01)                            # a new second: each pulls back, then bumps again
        self.assertEqual(recoil.width, box.width + 2 * v.BUMP_RECOIL)
        mm.party.link._lobby["left"] = felink.COUNTDOWN - (touch + 0.02)
        mm.draw(time.monotonic())
        self.assertEqual(tuple(mm.back.get_at((4, 236)))[:3], v.BUMP_TINT)   # the flash swaps the whole palette
        mm.party.link._lobby["left"] = 0.0
        mm.draw(time.monotonic())                                  # the TV is off: all dark when the game opens
        space = tuple(mm.view.T.SPACE)[:3]
        self.assertEqual({tuple(mm.back.get_at((x, y)))[:3] for x in range(0, 320, 16) for y in range(0, 240, 16)},
                         {space})

    def pygame_surface(self):
        import pygame
        return pygame.Surface((320, 240), pygame.SRCALPHA)

    def test_the_music_fades_out_pausing_where_it_was_and_back_in(self):
        import fesound

        class Mixer:
            def __init__(self):
                self.calls, self.volume = [], None

            def get_init(self):
                return True

            def set_volume(self, v):
                self.volume = v

            def pause(self):
                self.calls.append("pause")

            def unpause(self):
                self.calls.append("unpause")

            def get_busy(self):
                return True
        music = Mixer()
        pg = types.SimpleNamespace(mixer=types.SimpleNamespace(get_init=music.get_init, music=music), error=Exception)
        m = fesound.Music(pg, source="off", volume=40)
        m.current = "/x/track.mp3"
        m.fade(False, 1.0, now=10.0)
        m.fade_step(now=10.5)
        self.assertAlmostEqual(music.volume, 0.2)     # half way down
        m.fade_step(now=11.0)
        self.assertEqual((music.volume, m.quiet, music.calls), (0.0, True, ["pause"]))
        m.hold(True)
        m.hold(False)                                 # a preview video ending does not wake it
        self.assertEqual(music.calls, ["pause", "pause"])
        m.fade(True, 2.0, now=20.0)
        self.assertEqual(music.calls[-1], "unpause")  # where it was, from silence
        m.fade_step(now=21.0)
        self.assertAlmostEqual(music.volume, 0.2)
        m.fade_step(now=22.0)
        self.assertEqual((music.volume, m.quiet, m.fading), (0.4, False, None))

    def test_a_full_party_comes_back_with_the_reason(self):
        mm = self.with_parties(self.make())
        self.card_on(mm, "mame:sf2ce")
        mm.act("b1")                                          # JOIN OTTER#b52c
        self.assertIn(("send", {"t": "party", "op": "join", "party": "p1"}), self.online.sent)
        self.online.inbox = [{"t": "party", "op": "error", "code": "full"}]
        mm.tick(time.monotonic())
        self.assertEqual((mm.screen, mm.message[0]), ("home", "THE PARTY IS FULL"))
        mm.draw(time.monotonic())

    def test_the_room_numbers_the_places_by_tunnel_address(self):
        mm = self.with_parties(self.make())
        self.card_on(mm, "mame:xmen")
        mm.card["sel"] = [t["kind"] for t in mm.card["tiles"]].index("party")
        mm.act("b1")
        mm.pending = None
        mm.party = self.shots.FakeParty("10.207.3.3", self.shots.XMEN_PEERS,
                                        self.shots.lobby_of(["10.207.3.1", "10.207.3.3"]),
                                        host={"id": 4, "addr": "10.207.3.1"})
        view = mm.room_view()
        slots = [r for r in view["rows"] if r["kind"] == "slot"]
        self.assertEqual([(r["number"], r.get("you", False), r.get("free", False)) for r in slots],
                         [(1, False, False), (2, False, False), (3, True, False), (4, False, True)])
        self.assertEqual([r.get("ready") for r in slots[:3]], [True, False, True])   # LYNX still on the way
        self.assertEqual((view["host"]["nick"], view["path"], view["status"]), ("KIWI", "direct", "waiting"))

    def test_the_game_runs_with_the_exit_shortcut_of_the_frontend(self):
        import mmplay
        args = mmplay.hotkey_args({}, ["/opt/fliperos/bin/fliperos-kms-run", "groovymame", "sf2ce"],
                                  lambda c: True)
        self.assertEqual(args[:4], ["--combo", "coin+start", "--hold", "1.0"])
        self.assertIn("groovymame", args)
        self.assertEqual(mmplay.hotkey_args({"shortcuts": True, "exit_combo": []}, ["x"], lambda c: True), [])
        mm = self.make()
        self.assertEqual(mm.settings()["exit_combo"], ["coin", "start"])     # the frontend's, to mmplay


if __name__ == "__main__":
    unittest.main()
