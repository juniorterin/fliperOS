#!/usr/bin/env python3
"""The Matchmaker: its data (fliperos-setup/gui/mmdata.py: the pages per
emulator or core, the game ids, the rows of a page and of a game's lobby)
and the program (gui/fliperos-matchmaker, with the fake library and online
session of tools/matchmaker/shots.py; needs pygame).

    docker run --rm -v "$PWD:/w" -w /w fliperos-guitest python3 tests/test_matchmaker.py
"""
import importlib.util
import json
import shutil
import os
import re
import sys
import tempfile
import threading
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


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class PagesTests(unittest.TestCase):
    def test_one_page_per_emulator_or_core_and_one_per_flycast_system(self):
        pages = mmdata.pages(SYSTEMS, deterministic)
        self.assertEqual([p["name"] for p in pages], ["GROOVYMAME", "HBGROOVYMAME", "NAOMI", "ATOMISWAVE", "FBNEO"])
        self.assertEqual([s["key"] for s in pages[2]["systems"]], ["naomi"])
        self.assertEqual(mmdata.page_of({"key": "naomi2"}), ("naomi2", "NAOMI 2"))

    def test_the_standalone_fbneo_shares_the_page_and_the_ids_of_the_core(self):
        # ~/roms/fbneo (o FBNeo do GGPO) e ~/roms/retroarch/fbneo: uma pagina so,
        # FBNEO, e o mesmo id online ("fbneo:sf2ce") de antes da mudanca de pasta.
        standalone = {"key": "fbneo", "exe": "/x/fliperos-kms-run", "args": "fliperos-fbneo-ggpo"}
        self.assertEqual(mmdata.page_of(standalone), ("fbneo", "FBNEO"))
        pages = mmdata.pages(SYSTEMS + [standalone], deterministic)
        fbneo = [p for p in pages if p["key"] == "fbneo"]
        self.assertEqual([s["key"] for s in fbneo[0]["systems"]], ["retroarch/fbneo", "fbneo"])
        self.assertEqual(mmdata.game_id("fbneo", {"Name": "sf2ce", "_system": standalone}), "fbneo:sf2ce")

    def test_cores_without_rollback_and_other_emulators_are_left_out(self):
        self.assertIsNone(mmdata.page_of({"key": "retroarch/mame2010"}, deterministic))
        self.assertIsNone(mmdata.page_of({"key": "model2"}, deterministic))

    def test_game_ids(self):
        self.assertEqual(mmdata.game_id("mame", {"Name": "sf2ce"}), "mame:sf2ce")
        self.assertIsNone(mmdata.game_id("mame", {"Name": "Bad Name!"}))

    def test_dreamcast_has_its_page_with_the_file_name_as_id(self):
        dc = {"key": "dreamcast"}
        self.assertEqual(mmdata.page_of(dc), ("dreamcast", "DREAMCAST"))
        self.assertEqual(mmdata.game_id("dreamcast", {"Name": "Marvel vs. Capcom 2 (USA)", "_system": dc}),
                         "dreamcast:marvel_vs._capcom_2_usa")
        usa = mmdata.game_id("dreamcast", {"Name": "Capcom vs. SNK 2 - Mark of the Millennium 2001 (USA)", "_system": dc})
        jpn = mmdata.game_id("dreamcast", {"Name": "Capcom vs. SNK 2 - Mark of the Millennium 2001 (Japan)", "_system": dc})
        self.assertNotEqual(usa, jpn)                                  # long: cut, with a piece of the crc
        self.assertEqual(len(usa.split(":")[1]), mmdata.SLUG_MAX)
        # A cabinet without the game sees the id as the name: the same id again.
        self.assertEqual(mmdata.game_id("dreamcast", {"Name": usa.split(":")[1], "_system": {"key": "naomi"}}), usa)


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

    def test_this_cabinet_is_you_in_the_rows(self):
        kiwi = next(p for p in self.PLAYERS if p["nick"] == "KIWI")["id"]
        otter = next(p for p in self.PLAYERS if p["nick"] == "OTTER")["id"]
        texts = [r["text"] for r in mmdata.lobby_rows(self.PLAYERS, me=kiwi) if r["kind"] == "sub"]
        self.assertEqual(texts, ["YOU VS LYNX", "PARTY OTTER"])
        texts = [r["text"] for r in mmdata.lobby_rows(self.PLAYERS, me=otter) if r["kind"] == "sub"]
        self.assertEqual(texts, ["KIWI VS LYNX", "PARTY YOU"])

    def test_idle_opens_and_a_match_closes(self):
        rows = mmdata.lobby_rows(self.PLAYERS, opened={"IDLE": True}, open_subs={"m1": False})
        names = [r.get("name") or r.get("text") or r["player"]["nick"] for r in rows]
        self.assertNotIn("KIWI", names)
        self.assertEqual(names[-1], "ACAI")

    def test_one_playing_alone_online_is_a_party_of_one_with_a_place(self):
        solo = {"id": 7, "nick": "LIME", "tag": "k2k2", "state": "playing", "radar": True}
        rows = mmdata.lobby_rows(self.PLAYERS + [solo])
        names = [r.get("name") or r.get("text") or r["player"]["nick"] for r in rows]
        self.assertTrue(names.index("IN PARTY") < names.index("PARTY LIME") < names.index("IDLE"))
        self.assertEqual(names[names.index("PARTY LIME") + 1], "LIME")
        sub =next(r for r in rows if r["kind"] == "sub" and r["text"] == "PARTY LIME")
        self.assertEqual((sub["id"], sub["right"]), (mmdata.ALONE + "7", "1/2"))
        playing = rows[[r.get("name") for r in rows].index("PLAYING")]
        self.assertEqual(playing["count"], 2)                               # not a match of one
        self.assertEqual(rows[-1]["name"], "IDLE")

    def test_counts_are_players(self):
        rows = mmdata.lobby_rows(self.PLAYERS)
        self.assertEqual({r["name"]: r["count"] for r in rows if r["kind"] == "group"},
                         {"LOOKING": 1, "PLAYING": 2, "IN PARTY": 2, "IDLE": 1})




class SeparateProgramTests(unittest.TestCase):
    """The Matchmaker is a launcher of its own (a frontend of the sessions
    table, with its own icon) that opens the frontend in its Matchmaker mode:
    it inherits the class, and the frontend loads nothing of the online until
    the Matchmaker opens."""

    def test_it_is_a_session_of_its_own(self):
        with open(os.path.join(ROOT, "config", "fliperos-sessions.conf"), encoding="utf-8") as f:
            rows = [line.split("|") for line in f.read().splitlines() if line and not line.startswith("#")]
        row = next(r for r in rows if r[0] == "matchmaker")
        self.assertEqual(row[1:4], ["kms", "/usr/local/lib/fliperos-setup/gui/fliperos-frontend", ""])
        with open(os.path.join(ROOT, "fliperos-rootfs.sh"), encoding="utf-8") as f:
            self.assertIn('"$root/usr/local/lib/fliperos-setup/gui/fliperos-matchmaker"', f.read())

    def test_it_inherits_the_frontend_and_the_frontend_stays_offline(self):
        with open(os.path.join(GUI, "fliperos-matchmaker"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn('os.path.join(HERE, "fliperos-frontend")', text)
        self.assertRegex(text, r"class Matchmaker\(fefront\.Frontend\)")
        # O online do frontend e so o radar (gui/feradar.py), carregado quando ele e usado.
        for name in ("fliperos-frontend", "feview.py"):
            with open(os.path.join(GUI, name), encoding="utf-8") as f:
                code = f.read()
            self.assertNotRegex(code, r"import (feonline|fetunnel|mmdata|mmview|mmparty)\b", name)
            self.assertNotRegex(code, r"(?m)^import feradar\b", name)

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
    def test_it_always_opens_at_the_top_of_the_list(self):
        mm = self.make()
        key = mm.category()["key"]
        mm.cursor = self.row_of(mm, "mame:xmen", online=False)
        mm.remember()
        self.assertEqual(self.read(self.prog.CONFIG)["positions"][key], "xmen")
        mm = self.make()                                 # opened again: the top, the page kept
        self.assertEqual(mm.category()["key"], key)
        self.assertEqual(mm.cursor, 0)                   # the very top: ONLINE NOW
        self.assertNotEqual(mm.gid_of(mm.game()), "mame:xmen")

    def test_pages_are_the_emulators_with_the_system_logo_and_online_now_on_top(self):
        mm = self.make()
        self.assertEqual([p["name"] for p in mm.cats], ["ALL", "GROOVYMAME", "NAOMI", "ATOMISWAVE", "FBNEO"])
        self.assertEqual([p["logo"] for p in mm.cats], ["", "MAME", "Naomi", "Atomiswave", "FinalBurn Neo"])
        self.assertEqual(mm.view.cat_logo(mm.category()), "MAME")
        self.assertEqual(mm.screen, "home")
        self.assertEqual(self.ids(mm)[:5], ["@online", "mame:sf2ce", "mame:kof98", "mame:xmen", "mame:rbff2"])
        self.assertTrue(mm.rows[4][0].get("_missing"))
        # The list of the page follows, as in the frontend (a game with people repeats there, like RECENT).
        self.assertIn("mame:1944", self.ids(mm)[5:])
        mm.draw(time.monotonic())

    def test_mame_lists_only_the_games_whose_driver_has_save_states(self):
        from unittest import mock
        names = {g[0] for g in self.shots.GAMES["mame"]} - {"garou"}
        self.shots.write_savestate_list(names)                    # no garou, and no rbff2 (only others have it)
        try:
            mm = self.make()
            ids = self.ids(mm)
            self.assertIn("mame:sf2ce", ids)
            self.assertNotIn("mame:garou", ids)
            self.assertNotIn("mame:rbff2", ids)                   # not even in ONLINE NOW
            # No party for it either (a favourite or a duel that asks for it).
            garou = {"Name": "garou", "Players": "2", "_system": {"key": "mame"}}
            rollback = {"id": "netplay", "max": 2, "lockstep": True, "rollback": True}
            with mock.patch.object(mm.fl, "netplay_profile", lambda *a: dict(rollback)):
                self.assertIsNone(mm.party_profile(garou))
                self.assertIsNotNone(mm.party_profile(dict(garou, Name="sf2ce")))
        finally:
            self.shots.write_savestate_list()

    def test_no_save_state_list_no_groovymame_page(self):
        path = self.shots.write_savestate_list()
        os.unlink(path)                                           # a GroovyMAME package from before the list
        try:
            mm = self.make()
            self.assertEqual([p["name"] for p in mm.cats], ["ALL", "NAOMI", "ATOMISWAVE", "FBNEO"])
        finally:
            self.shots.write_savestate_list()

    def test_online_is_rollback_only(self):
        from unittest import mock
        mm = self.make()
        game = {"Name": "sf2ce", "Players": "2", "_system": {"key": "mame"}}
        for prof, ok in (({"lockstep": True}, False),                   # an old GroovyMAME: lockstep
                         ({"lockstep": True, "rollback": True}, True),
                         ({"dolphin": True}, False),                    # Dolphin: a fixed buffer
                         ({"ggpo": True}, True)):
            with mock.patch.object(mm.fl, "netplay_profile", lambda *a, p=prof: dict(p, id="netplay", max=2)):
                self.assertEqual(mm.party_profile(game) is not None, ok, prof)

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
                                           fe.OPT_SOUNDS, fe.OPT_INTRO, fe.OPT_POWER])
        mm.cursor = self.row_of(mm, "mame:garou", online=False)
        mm.act("tab")
        for _ in range(11):
            mm.act("down")                            # past the game's and the Matchmaker's: TRANSITION, not VIEW
        self.assertEqual(mm.ov["sel"], fe.OPT_TRANSITION)
        mm.act("up")
        self.assertEqual(mm.ov["sel"], ("row", "auto"))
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
        # (INTRO VIDEO right under FRONTEND SOUNDS)
        under = lambda rows: rows[:rows.index(fe.OPT_SOUNDS) + 1] + [fe.OPT_INTRO] + rows[rows.index(fe.OPT_SOUNDS) + 1:]
        self.assertEqual(fe.Frontend.fe_options(plain), under(list(range(fe.OPT_MODE, fe.OPT_COIN + 1))))
        plain.commercial = False
        self.assertEqual(fe.Frontend.fe_options(plain), under(list(range(fe.OPT_MODE, fe.OPT_COIN))))

    def test_the_tab_has_a_matchmaker_options_area(self):
        fe = self.prog.fefront
        mm = self.make()
        # (No ROOM SONAR: there is no waiting room any more, whoever waits plays.)
        keys = ["player", "pin", "connection", "show", "auto"]
        self.assertEqual(mm.tab_sections(), [("MATCHMAKER OPTIONS", keys)])
        rows = mm.tab_rows()
        self.assertEqual(rows[6:11], [("row", k) for k in keys])
        self.assertEqual(rows[11], fe.OPT_TRANSITION)
        mm.cursor = self.row_of(mm, "mame:garou", online=False)
        mm.act("tab")
        for _ in range(6):
            mm.act("down")                                # past the game's options: the player
        self.assertEqual(mm.ov["sel"], ("row", "player"))
        mm.draw(time.monotonic())
        mm.act("b1")                                      # the nickname keyboard
        self.assertEqual(mm.overlay, "rename")
        mm.act("b2")
        mm.overlay, mm.ov = "options", {"sel": ("row", "player")}
        for _ in range(4):
            mm.act("down")
        self.assertEqual(mm.ov["sel"], ("row", "auto"))            # the last row: no RELAY ONLY
        self.assertNotIn("relay", mm.SWITCHES)
        mm.draw(time.monotonic())
        mm.act("down")                                    # then the frontend's
        self.assertEqual(mm.ov["sel"], fe.OPT_TRANSITION)
        mm.act("tab")
        self.assertNotIn("sonar", mm.SWITCHES)
        self.assertFalse(hasattr(mm, "play_sonar"))
        # The lobby's Tab opens on the Matchmaker's area.
        mm.screen = "lobby"
        mm.lobby_act("tab")
        self.assertEqual(mm.ov["sel"], ("row", "player"))
        # The frontend's own Tab has no such area.
        plain = types.SimpleNamespace(commercial=False)
        plain.option_count = types.MethodType(fe.Frontend.option_count, plain)
        plain.fe_options = types.MethodType(fe.Frontend.fe_options, plain)
        rows = list(range(fe.OPT_COIN))
        rows.insert(rows.index(fe.OPT_SOUNDS) + 1, fe.OPT_INTRO)
        plain.view = mm.view
        rows.insert(3, fe.OPT_SIMILAR)                    # SIMILAR GAMES after SCRAPE
        self.assertEqual(fe.Frontend.tab_rows(plain), rows)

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
        self.assertIsNone(mm.overlay)                                     # (no favourites guide after it)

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
        # The frontend's filter (gui/fefilter.py): SAVED, then the Setup's "4 Players".
        menu = mm.filter_menu
        menu.sel = menu.lines.index("saved")
        mm.act("b1")
        menu.vsel = [v for v, _ in menu.vals].index("4 Players")
        mm.act("b1")
        mm.draw(time.monotonic())
        mm.act("b2")
        self.assertIsNone(mm.overlay)
        self.assertEqual([g for g in self.ids(mm) if not g.startswith("@")], ["mame:xmen", "mame:xmen"])
        mm.act("b5")
        menu = mm.filter_menu
        menu.sel = menu.lines.index("clear")
        mm.act("b1")
        mm.act("b2")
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
        self.assertEqual(mm.category()["name"], "NAOMI")
        self.assertEqual(self.ids(mm)[:2], ["@online", "naomi:mvsc2"])
        self.assertEqual(mm.cursor, 1)                      # a new page: on its fullest online game
        mm.show_clones = False
        mm.remember()
        fe, own = self.read(self.fe_config), self.read(self.prog.CONFIG)
        self.assertEqual((fe["category"], fe["mode"], fe["clones"]), ("@arcade", "flow", False))
        self.assertEqual(own["category"], "@mm/naomi")
        self.assertNotIn("controls", own)
        again = self.make()
        self.assertEqual(again.category()["name"], "NAOMI")

    def test_the_all_tile_shows_who_is_online_on_every_page(self):
        mm = self.make()
        self.assertTrue(mm.cats[0].get("group"))
        self.assertEqual(mm.category()["name"], "GROOVYMAME")      # nothing saved: the first emulator
        mm.act("left")
        mm.act("b1")
        self.assertEqual(mm.category()["name"], "ALL")
        ids = self.ids(mm)
        online = ids[1:ids.index("@online", 1)] if "@online" in ids[1:] else ids
        self.assertIn("mame:sf2ce", online)
        self.assertIn("naomi:mvsc2", online)                       # other pages' players too
        self.assertIn("mame:1944", ids)                            # and every page's games
        self.assertIn("atomiswave:kofnw", ids)
        mm.draw(time.monotonic())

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

    def test_a_refusal_before_the_list_is_not_lost(self):
        # The refusal came while CONNECTING (or the guide) was on the screen:
        # the warning comes when the list does, not never (the person stayed on
        # the list without the online and without knowing why).
        mm = self.make()
        mm.screen, mm.offline = "offline", "server"
        self.online.state["status"] = "refused"
        self.online.changed.set()
        mm.tick(time.monotonic())
        self.assertEqual(mm.offline, "server")
        mm.screen = "home"
        mm.tick(time.monotonic())
        self.assertEqual((mm.screen, mm.offline), ("offline", "refused"))

    def test_a_late_hello_is_tried_again(self):
        # {"t": "error", "code": "hello"}: the server did not get the hello in
        # time (it was restarting): a fall like any other, not a refusal for good.
        import feonline
        import fews

        class Ws:
            def __init__(self, answer):
                self.answer = answer

            def send(self, text):
                pass

            def recv(self, timeout=None):
                return json.dumps(self.answer)

            def close(self):
                pass
        for code, refused in (("hello", False), ("banned", True)):
            o = feonline.Online("KIWI", url="ws://x/ws", secret="0" * 64,
                                connect=lambda u, c=code: Ws({"t": "error", "code": c}))
            if refused:
                self.assertFalse(o._session())
                self.assertEqual(o.snapshot()["status"], "refused")
            else:
                with self.assertRaises(fews.Closed):
                    o._session()
                self.assertEqual(o.snapshot()["status"], "connecting")

    # ── Everyone online on the newest update ──
    def make_updating(self, need, run=None):
        """The Matchmaker on a cabinet that lacks an update (need: what the
        check says), with a fake fliperos-update goto (run sets upd)."""
        self.online = self.shots.FakeOnline()
        self.runs = []

        def fake_run(upd):
            self.runs.append(dict(upd))
            (run or (lambda u: u.update(pct=100, rc=0, applied=True, level=need and need["latest"])))(upd)
        mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x"), library=self.shots.fake_library(None),
                                  online=self.online, check=lambda: "ok", netplay_core=lambda k: False,
                                  nick="FLIPEROS", update_check=lambda: need, update_run=fake_run)
        self.restarts, self.reboots = [], []
        mm.restart_program = lambda: self.restarts.append(1)
        mm.reboot_now = lambda: self.reboots.append(1)
        return mm

    def test_a_cabinet_below_the_newest_update_updates_before_playing_online(self):
        mm = self.make_updating({"level": 136, "latest": 137, "reboot": False})
        self.assertEqual((mm.screen, mm.offline, mm.offline_choice), ("offline", "update", 0))
        title, lines, hint = mm.mmv.offline_text(mm)
        self.assertEqual(title, "UPDATE NEEDED")
        self.assertIn("FliperOS UPDATE 137.", lines)
        self.assertIn("THIS CABINET IS AT 136.", hint)
        mm.act("b1")                                     # UPDATE
        self.assertEqual(len(self.runs), 1)
        mm.act("b2")                                     # no button leaves an update halfway
        mm.act("b1")
        now = time.monotonic()
        mm.tick(now)
        self.assertEqual(mm.screen, "updated")
        mm.tick(now + 1)
        self.assertEqual(self.restarts, [])
        mm.tick(now + self.prog.UPDATED_WAIT + 0.1)      # UP TO DATE, then the Matchmaker opens again
        self.assertEqual((self.restarts, self.reboots), ([1], []))

    def test_an_update_that_asks_for_it_restarts_the_computer(self):
        mm = self.make_updating({"level": 130, "latest": 137, "reboot": True},
                                run=lambda u: u.update(rc=0, applied=True, reboot=True, level=137))
        self.assertIn("IT RESTARTS AT THE END.", mm.mmv.offline_text(mm)[2])
        mm.act("b1")
        now = time.monotonic()
        mm.tick(now)
        mm.tick(now + self.prog.UPDATED_WAIT + 0.1)
        self.assertEqual((self.restarts, self.reboots), ([], [1]))

    def test_a_failed_update_offers_it_again_or_back(self):
        mm = self.make_updating({"level": 136, "latest": 137, "reboot": False}, run=lambda u: u.update(rc=1))
        mm.act("b1")
        mm.tick(time.monotonic())
        self.assertEqual((mm.screen, mm.offline), ("offline", "updatefail"))
        mm.act("b1")                                     # TRY AGAIN: the update again
        self.assertEqual(len(self.runs), 2)
        mm.tick(time.monotonic())
        mm.act("right")
        mm.act("b1")                                     # BACK: the exit question, never online
        self.assertEqual(mm.overlay, "exit")
        self.assertEqual(self.online.sent, [])

    def test_up_to_date_goes_straight_online(self):
        mm = self.make_updating(None)
        self.assertEqual(mm.screen, "home")
        self.assertEqual(self.runs, [])

    def test_the_server_asking_for_an_update_opens_the_same_warning(self):
        mm = self.make_updating(None)
        self.online.state.update(status="refused", error="update", need=138)
        self.online.changed.set()
        mm.tick(time.monotonic())
        self.assertEqual((mm.screen, mm.offline), ("offline", "update"))
        self.assertEqual(mm.update_info["latest"], 138)
        # The list here does not have 138 yet (GitHub's cache): nothing comes in, ALMOST THERE.
        mm.update_run_fn = lambda u: u.update(rc=0, applied=False, level=137)
        mm.act("b1")
        mm.tick(time.monotonic())
        self.assertEqual((mm.screen, mm.offline), ("offline", "updatewait"))
        self.assertEqual(mm.mmv.offline_text(mm)[1][0], "UPDATE 138 IS STILL")
        mm.act("b1")                                     # TRY AGAIN: the check again
        self.assertEqual(mm.screen, "home")

    def test_an_update_out_while_in_the_menus_installs_at_once(self):
        mm = self.make_updating(None)
        self.addCleanup(setattr, mm.fo, "update_level", mm.fo.update_level)
        mm.fo.update_level = lambda: 137
        self.online.state["update"] = 137                # (at 137 already: nothing)
        mm.tick(time.monotonic())
        self.assertEqual((mm.screen, self.runs), ("home", []))
        self.online.state["update"] = 138                # {"t": "update", "need": 138} from the server
        self.online.changed.set()
        mm.tick(time.monotonic())
        self.assertEqual((len(self.runs), mm.update_info["latest"]), (1, 138))
        self.assertIn(mm.screen, ("updating", "updated"))

    def test_an_update_out_during_a_game_is_a_notice_then_installs_after_it(self):
        mm = self.make_updating(None)
        self.addCleanup(setattr, mm.fo, "update_level", mm.fo.update_level)
        mm.fo.update_level = lambda: 137
        written = []
        self.addCleanup(setattr, mm.ob, "write_state", mm.ob.write_state)
        mm.ob.write_state = lambda spec, folder=None: written.append(spec)
        self.online.state["update"] = 138
        mm.update_in_game()                              # (what the game's poll calls)
        mm.update_in_game()
        self.assertEqual([(s["kind"], s["need"]) for s in written], [("update", 138)])
        self.assertTrue(mm.ob.shown(written[0]))
        self.assertEqual(self.runs, [])
        mm.tick(time.monotonic())                        # back in the menus: the update
        self.assertEqual(len(self.runs), 1)
        mm.tick(time.monotonic())
        self.assertEqual(len(self.runs), 1)              # once per update

    def test_the_update_check_reads_fliperos_update_versions(self):
        mm = self.make_updating(None)
        out = "level=135\nbase=100\nlatest=137\nhold=\nreboot=no\n137\tnewer\tno\tB\n136\tnewer\tyes\tA\n135\tcurrent\tno\tC\n"
        run = types.SimpleNamespace(stdout=out)
        self.addCleanup(setattr, self.prog.subprocess, "run", self.prog.subprocess.run)
        self.prog.subprocess.run = lambda *a, **k: run
        self.assertEqual(mm.update_needed(), {"level": 135, "latest": 137, "reboot": True})
        run.stdout = "level=137\nlatest=137\n137\tcurrent\tno\tB\n"
        self.assertIsNone(mm.update_needed())
        run.stdout = "garbage"
        self.assertIsNone(mm.update_needed())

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
        self.assertEqual((mm.card["tiles"][0]["label"], mm.card["tiles"][0]["host"]), ("QUICK JOIN", "OTTER#b52c"))
        self.assertEqual(mm.card["tiles"][0]["slots"], (2, 4, (3, 1)))
        mm.draw(time.monotonic())
        mm.act("b2")
        self.assertIsNone(mm.card)
        self.assertEqual(self.online.sent[-1], ("watch", None))

    def test_the_card_opens_with_every_tile_once_the_room_is_in(self):
        # A sala do jogo (o QUICK JOIN) vem do servidor depois do pedido: o
        # cartao so abre com ela (a ampulheta no canto ate la), ou depois de
        # CARD_WAIT_MAX s; parado no jogo, a sala ja e pedida antes.
        mm = self.with_parties(self.make())
        online = self.online
        slow = []

        def watch(game):                         # o servidor ainda nao respondeu
            online.sent.append(("watch", game))
            online.watching = game
            slow.append(game)
        online.watch = watch
        mm.cursor = self.row_of(mm, "mame:sf2ce")
        mm.act("b1")
        self.assertIsNone(mm.card)
        self.assertIsNotNone(mm.card_wait)
        self.assertEqual(online.sent[-1], ("watch", "mame:sf2ce"))
        mm.draw(time.monotonic())                # (a ampulheta)
        mm.act("right")                          # os botoes esperam o cartao
        self.assertIsNone(mm.card)
        now = time.monotonic()
        mm.tick(now)
        self.assertIsNone(mm.card)
        online.state["rooms"]["mame:sf2ce"] = self.shots.ROOM        # a sala chegou
        online.state.setdefault("room_at", {})["mame:sf2ce"] = time.monotonic() + 1
        mm.refresh()
        mm.tick(now)
        self.assertIsNone(mm.card_wait)
        self.assertEqual([t["kind"] for t in mm.card["tiles"]], ["join", "party", "lobby"])
        mm.act("b2")
        self.assertIsNone(mm.card)
        # Sem resposta: depois de CARD_WAIT_MAX s abre do mesmo jeito.
        mm.cursor = self.row_of(mm, "mame:xmen")
        mm.act("b1")
        self.assertIsNone(mm.card)
        mm.tick(time.monotonic() + self.prog.CARD_WAIT_MAX + 0.1)
        self.assertIsNotNone(mm.card)
        mm.act("b2")
        # B2 desiste antes de o cartao abrir.
        mm.act("b1")
        mm.act("b2")
        self.assertIsNone(mm.card_wait)
        mm.tick(time.monotonic() + 9)
        self.assertIsNone(mm.card)
        # Parado PRELOAD_AFTER s num jogo, a sala dele ja e pedida.
        mm.cursor = self.row_of(mm, "mame:sf2ce")
        start = time.monotonic()
        mm.tick(start)
        mm.tick(start + self.prog.PRELOAD_AFTER + 0.05)
        self.assertEqual(online.sent[-1], ("watch", "mame:sf2ce"))

    def test_join_takes_the_lowest_ping_then_the_fullest_party(self):
        # The host's ping by the bars' bands (green up to 40 ms, yellow 80,
        # orange 130, red): the lowest band first; in a band, the fullest; then the exact ping.
        def party(pid, nick, rtt, used, total=4):
            return {"id": 30 + len(nick), "nick": nick, "tag": "t%s" % pid, "state": "party", "rtt": rtt,
                    "group": pid, "kind": "party", "score": "%d/%d" % (used, total), "open": True, "host": True}
        mm = self.make()
        self.online.state["rooms"]["mame:sf2ce"] = [
            party("p1", "FULL", 120, 3),          # orange, fuller
            party("p2", "NEAR", 35, 1),           # green, emptier
            party("p3", "NEARFULL", 38, 2),       # green, fuller: the one
            party("p4", "NEAREST", 12, 2),        # green, as full, lower ping: before it
            party("p5", "NOPING", None, 3)]       # no ping known: last
        mm.refresh()
        self.assertEqual([p["host"]["nick"] for p in mm.open_parties("mame:sf2ce")],
                         ["NEAREST", "NEARFULL", "NEAR", "FULL", "NOPING"])
        self.assertEqual([mm.mmv.ping_level(ms) for ms in (40, 41, 80, 130, 131, None)], [0, 1, 1, 2, 3, 4])

    def test_cards_and_lobby_show_the_ping_between_the_two_cabinets(self):
        # The server's rtt is each one's ping to it (through the Cloudflare
        # Tunnel): the cards, the lobby and the parties show the one feping
        # measured straight between the two cabinets, or no number yet.
        class Prober:
            def __init__(self):
                self.pings, self.wanted, self.handled = {31: 18}, [], []
                self.changed = threading.Event()

            def rtt(self, cab_id):
                return self.pings.get(cab_id)

            def want(self, ids):
                self.wanted.append(list(ids))

            def handle(self, m):
                self.handled.append(m)

            def stop(self):
                pass
        prober = Prober()
        mm = self.make()
        mm.prober = prober
        me = self.online.state["me"]["id"]
        self.online.state["rooms"]["mame:sf2ce"] = [
            {"id": 31, "nick": "NEAR", "tag": "aaaa", "state": "idle", "rtt": 120},
            {"id": 32, "nick": "FAR", "tag": "bbbb", "state": "idle", "rtt": 30},
            {"id": me, "nick": "FLIPEROS", "tag": "cccc", "state": "idle", "rtt": 122}]
        self.online.state["looking"] = [{"id": 32, "nick": "FAR", "tag": "bbbb", "rtt": 30, "game": "mame:sf2ce"}]
        mm.refresh()
        room = {p["id"]: p["rtt"] for p in mm.snap["rooms"]["mame:sf2ce"]}
        self.assertEqual(room, {31: 18, 32: None, me: 122})          # (its own: the CONNECTION, to the server)
        self.assertIsNone(mm.snap["looking"][0]["rtt"])
        self.assertEqual(prober.wanted[-1], [31, 32])
        prober.pings[32] = 95                                         # measured: the screen redraws
        prober.changed.set()
        self.online.inbox = [{"t": "probe", "from": 32, "data": {}}]
        mm.tick(time.monotonic())
        self.assertEqual(prober.handled, [{"t": "probe", "from": 32, "data": {}}])
        self.assertEqual(mm.snap["looking"][0]["rtt"], 95)

    def test_a_game_with_duel_cards_only_is_online_now_with_how_many(self):
        # Nobody plays it, but someone can be called to a duel there (a duel
        # card): it is in ONLINE NOW, the row shows how many (no gloves).
        mm = self.make()
        self.online.state["counts"] = dict(self.shots.COUNTS, **{"mame:garou": {"players": 0, "looking": 2}})
        mm.refresh()
        mm.rebuild()
        at = self.row_of(mm, "mame:garou")
        self.assertEqual(mm.rows[at][2], ("in", self.prog.ONLINE))
        w, _, _ = mm.row_side(mm.rows[at][0], 0, mm.rows[at][2])
        self.assertEqual(w, mm.mmv.counts_width(0, 2))
        mm.cursor = at
        mm.draw(time.monotonic())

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
            def __init__(self, online, msg, game, home, name):
                super().__init__(msg["addr"], [], shots.lobby_of([msg["addr"]], role="host"), role="host")
                self.started = False
                made.append((msg, game))

            def start(self):
                self.started = True
        return Party

    # ── The favourites of the Matchmaker and the notice of a party in one ──
    # ── The backup PIN: the online identity sealed for the cloud (feident.py) ──
    def fake_ident(self, mm, pending=False):
        class WrongPin(Exception):
            pass
        ident = types.SimpleNamespace(PIN_LEN=6, WrongPin=WrongPin, saved=[], pending=[pending],
                                      available=lambda: True, pin_ok=lambda p: len(p) == 6 and p.isdigit())
        ident.save = lambda secret, pin: ident.saved.append((secret, pin))
        ident.has_pin = lambda: bool(ident.saved)
        ident.pending_restore = lambda: ident.pending[0]

        def restore(pin):
            if pin != "482913":
                raise WrongPin()
            ident.pending[0] = False
            return "ab" * 32
        ident.restore = restore
        self.addCleanup(setattr, mm, "ident", mm.ident)
        mm.ident = ident
        return ident

    def test_the_backup_pin_seals_this_cabinets_identity(self):
        mm = self.make()
        ident = self.fake_ident(mm)
        self.online.secret = "cd" * 32
        mm.act("tab")
        mm.ov["sel"] = ("row", "pin")
        mm.draw(time.monotonic())                                            # NOT SET
        mm.act("b1")
        self.assertEqual((mm.overlay, mm.ov["allow"], mm.ov["max"]), ("rename", "0123456789", 6))
        mm.ov["save"]("12345")                                              # too short
        self.assertEqual(mm.toast[0], "THE PIN IS 6 NUMBERS")
        mm.ov["save"]("482913")
        self.assertEqual(ident.saved, [("cd" * 32, "482913")])
        self.assertTrue(mm.toast[0].startswith("BACKUP PIN SAVED"))

    def test_a_reinstalled_cabinet_asks_the_pin_before_making_a_new_id(self):
        mm = self.make()
        ident = self.fake_ident(mm, pending=True)
        made = []
        self.addCleanup(setattr, mm.fo, "Online", mm.fo.Online)
        mm.fo.Online = lambda nick: made.append(nick) or self.shots.FakeOnline()
        mm.online = None
        mm.result = "ok"
        mm.finish_check()
        self.assertEqual((mm.screen, made), ("restore", []))                # no new identity yet
        mm.draw(time.monotonic())
        mm.act("b1")                                                        # TYPE THE PIN
        self.assertEqual(mm.overlay, "rename")
        save = mm.ov["save"]
        save("000000")
        self.assertEqual((mm.toast[0], mm.screen), ("WRONG PIN", "restore"))
        save("482913")
        self.assertEqual((mm.screen, len(made)), ("home", 1))               # the same player again, online
        # NEW ID: a new player (the backup stays where it is).
        mm2 = self.make()
        self.fake_ident(mm2, pending=True)
        mm2.online = None
        mm2.result = "ok"
        mm2.finish_check()
        mm2.act("right")
        mm2.act("b1")
        self.assertEqual(mm2.screen, "home")

    def test_the_favourites_are_the_frontends(self):
        # A star here is a star in the frontend (the library's favourites); the
        # server gets the ones that play online. The Matchmaker's own list of
        # before the radar goes to the frontend's once, with its duel FT.
        mm = self.make()
        mm.cursor = self.row_of(mm, "mame:sf2ce", online=False)
        self.assertTrue(mm.toggle_fav())
        self.assertIn(("mame", "sf2ce"), mm.lib.favourites())
        self.assertNotIn("favourites", self.read(self.prog.CONFIG))
        self.assertEqual(self.online.sent[-1], ("favourites", ["mame:sf2ce"]))   # the server knows
        self.assertIn("sf2ce", [g["Name"] for g in mm.lib.games(mm.category()) if g.get("Favourite") == "1"])
        mm.lib.favs.add(("model2", "vf2"))                    # a favourite that does not play online
        self.assertEqual([f["id"] for f in mm.favs()], ["mame:sf2ce"])
        mm.cursor = self.row_of(mm, "mame:sf2ce", online=False)
        self.assertFalse(mm.toggle_fav())
        self.assertNotIn("mame:sf2ce", self.online.sent[-1][1])
        lib = self.shots.fake_library(None)
        self.prog.write_json(self.prog.CONFIG, {"favourites": [
            {"id": "mame:kof98", "system": "mame", "name": "kof98", "ft": 7, "meta": {"Title": "KOF"}},
            {"id": "mame:garou", "system": "mame", "name": "garou"}]})
        mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x"), library=lib, online=self.online,
                                  check=lambda: "ok", netplay_core=lambda k: False, nick="BIGBLUE")
        self.assertEqual(lib.favourites(), {("mame", "kof98"), ("mame", "garou")})
        cfg = self.read(self.prog.CONFIG)
        self.assertNotIn("favourites", cfg)
        self.assertEqual(cfg["duels"], {"mame:kof98": {"ft": 7, "meta": {"Title": "KOF"}}})

    # ── The duel cards (the swipe), from the DUEL row under the system strip ──
    def test_down_from_the_strip_is_the_duel_row_and_two_seconds_bring_the_cards(self):
        mm = self.make()
        self.online.state["looking"] = json.loads(json.dumps(self.shots.LOOKING))
        mm.refresh()
        mm.act("right")
        mm.act("left")                                              # the strip up, on this page
        self.assertTrue(mm.picking)
        if mm.kinds:
            mm.side_at = None                                       # (a moment later: not the diagonal)
            mm.act("up")                                            # on the tabs, down is back to
            self.assertTrue(mm.badge_focus)                         # the strip, not the DUEL row
            mm.act("down")
            self.assertEqual((mm.badge_focus, mm.strip, mm.picking), (False, None, True))
        mm.act("down")                                              # the DUEL row (like PHYSICAL MEDIA)
        self.assertEqual(mm.strip, 0)
        mm.draw(time.monotonic())
        mm.tick(mm.strip_at + 1.0)
        self.assertEqual(mm.screen, "home")                         # 1 s on it: not yet
        mm.act("up")                                                # back to the strip
        self.assertEqual((mm.strip, mm.picking), (None, True))
        mm.act("down")
        mm.tick(mm.strip_at + self.prog.SWIPE_WAIT + 0.01)          # 2 s: the cards come up
        self.assertEqual((mm.screen, mm.swipe["page"]), ("swipe", "mame"))
        self.assertEqual([c["nick"] for c in mm.swipe_cards()], ["MANGO", "KIWI", "LYNX"])
        mm.draw(time.monotonic())
        mm.act("down")                                              # the profile
        self.assertTrue(mm.swipe["info"])
        mm.draw(time.monotonic())
        mm.act("up")                                                # back to the card
        self.assertFalse(mm.swipe["info"])
        mm.act("left")                                              # PASS
        self.assertEqual([c["nick"] for c in mm.swipe_cards()], ["KIWI", "LYNX"])
        mm.act("right")                                             # (the card still going out: nothing)
        self.assertEqual(len(mm.swipe_cards()), 2)
        mm.tick(mm.swipe["out"]["at"] + self.prog.SWIPE_OUT + 0.01)
        mm.act("right")                                             # DUEL
        self.assertEqual([c["nick"] for c in mm.swipe_cards()], ["LYNX"])
        mm.draw(time.monotonic())
        mm.tick(mm.swipe["out"]["at"] + self.prog.SWIPE_OUT + 0.01)
        mm.act("up")                                                # back to the list of games
        self.assertEqual((mm.screen, mm.swipe), ("home", None))
        self.assertIsNotNone(mm.swipe_down)                         # (the cards slide down over it)
        mm.draw(time.monotonic())

    def test_the_keyboard_esc_is_one_press_not_two(self):
        # feinput sends the Esc of a keyboard as its function (b2) and "esc":
        # one press opens the leave question and it stays; on the cards, it
        # closes the profile only. A lone "esc" (Esc not bound to b2) still works.
        mm = self.with_parties(self.make())
        self.card_on(mm, "mame:sf2ce")
        mm.card["sel"] = [t["kind"] for t in mm.card_tiles()].index("party")
        mm.act("b1")
        self.assertEqual(mm.screen, "room")
        mm.act("b2")
        mm.act("esc")
        self.assertEqual(mm.overlay, "leave")
        mm.overlay, mm.ov = None, {}
        mm.b2_at = -1.0
        mm.act("esc")
        self.assertEqual(mm.overlay, "leave")
        mm.leave_party()
        self.looking(mm)
        mm.open_swipe()
        mm.act("down")
        mm.act("b2")
        mm.act("esc")
        self.assertEqual((mm.screen, mm.swipe["info"]), ("swipe", False))

    def looking(self, mm, *extra):
        self.online.state["looking"] = list(extra) + json.loads(json.dumps(self.shots.LOOKING))
        mm.refresh()

    def test_another_tab_goes_out_at_once_and_its_list_on_the_next_tick(self):
        # The tabs and the strip of another tab go to the page at once; its
        # list (thousands of games on ALL) is made on the next tick, so the
        # frame with the tabs is not held by it. A key before that tick makes
        # it first.
        mm = self.make()
        mm.refresh()
        mm.act("right")
        mm.act("left")
        if not mm.kinds:
            self.skipTest("one kind of system: no tabs")
        mm.side_at = None
        mm.act("up")
        key = mm.category()["key"]
        for _ in mm.kinds:                                      # (a tab with another list: one
            mm.act("right")                                     # page of the same list is no switch)
            if mm.category()["key"] != key:
                break
            mm.tick(time.monotonic())
        self.assertNotEqual(mm.category()["key"], key)
        self.assertEqual(mm.rows, [])
        mm.tick(time.monotonic())                               # (the light frame)
        self.assertEqual(mm.rows, [])
        mm.tick(time.monotonic())
        self.assertTrue(mm.rows)
        key = mm.category()["key"]
        for _ in mm.kinds:
            mm.act("left")
            if mm.category()["key"] != key:
                break
        self.assertEqual(mm.rows, [])
        mm.act("down")                                          # a key before the tick: the list first
        self.assertTrue(mm.rows)
        self.assertFalse(mm.badge_focus)

    # ── The duel: the fists, the notice of one, DUEL! and the room of two ──
    def test_a_favourite_with_a_scoreboard_asks_its_ft_and_is_a_duel_card(self):
        # Favouriting a game with a versus scoreboard asks the FT of its duels
        # (0 free play, 3..15): the favourite is then this cabinet's duel card
        # there (the server gets {id: ft}). BACK: not a favourite. A game
        # without a scoreboard is a plain favourite.
        mm = self.make()
        mm.ft_cache[("mame", "sf2ce")] = True
        mm.ft_cache[("mame", "kof98")] = True
        mm.cursor = self.row_of(mm, "mame:sf2ce", online=False)
        self.assertIsNone(mm.toggle_fav())
        self.assertEqual((mm.overlay, mm.ov["n"], mm.ov["fav"]["Name"]), ("ft", self.prog.FT_FIRST, "sf2ce"))
        mm.draw(time.monotonic())
        mm.act("right")
        mm.act("right")
        mm.act("b1")
        fav = self.read(self.prog.CONFIG)["duels"]["mame:sf2ce"]
        self.assertEqual((fav["ft"], fav["meta"]["Manufacturer"]), (7, "Capcom"))
        self.assertIn(("mame", "sf2ce"), mm.lib.favourites())                  # the frontend's star
        self.assertEqual(self.online.sent[-1], ("favourites", ["mame:sf2ce"]))
        self.assertEqual(self.online.duels, {"mame:sf2ce": 7})
        self.assertEqual(mm.toast[0], "FAVOURITE: DUEL CARD FT7")
        mm.cursor = self.row_of(mm, "mame:kof98", online=False)
        mm.toggle_fav()
        mm.act("b2")                                                            # BACK: not a favourite
        self.assertEqual([f["id"] for f in mm.favs()], ["mame:sf2ce"])
        mm.cursor = self.row_of(mm, "mame:kof98", online=False)
        mm.toggle_fav()
        for _ in range(5):
            mm.act("left")                                                      # down to 0: free play
        mm.act("b1")
        self.assertEqual(self.online.duels, {"mame:sf2ce": 7, "mame:kof98": 0})
        mm.ft_cache[("mame", "xmen")] = False
        mm.cursor = self.row_of(mm, "mame:xmen", online=False)
        self.assertTrue(mm.toggle_fav())                                        # no scoreboard: no FT, no card
        self.assertNotIn("mame:xmen", self.online.duels)
        self.assertIsNone(mm.overlay)

    def test_a_right_swipe_calls_the_card_owner_and_its_card_waits(self):
        mm = self.with_parties(self.make())
        self.looking(mm)
        mm.open_swipe()
        mm.tick(time.monotonic())
        self.assertEqual(self.online.sent[-1], ("send", {"t": "cards", "page": "mame"}))   # the cards, now
        mm.act("right")
        self.assertEqual(self.online.sent[-1], ("send", {"t": "duel", "op": "fist", "to": 21, "game": "mame:sf2ce"}))
        self.assertFalse([f for kind, f in self.online.sent if kind == "presence" and f.get("state") == "looking"])
        self.online.inbox = [{"t": "duel", "op": "sent", "to": 21, "game": "mame:sf2ce", "ft": 5}]
        mm.tick(time.monotonic())
        self.assertEqual(mm.message[0], "FIST SENT: WAITING FOR THEIRS")
        mm.draw(time.monotonic())
        self.online.inbox = [{"t": "duel", "op": "error", "code": "gone"}]
        mm.tick(time.monotonic())
        self.assertEqual(mm.message[0], "THEY ARE NOT LOOKING ANYMORE")
        # The deck starts again when all were seen, without the one that has this cabinet's fist.
        for _ in range(2):
            mm.tick(mm.swipe["out"]["at"] + self.prog.SWIPE_OUT + 0.01)
            mm.act("left")
        mm.tick(mm.swipe["out"]["at"] + self.prog.SWIPE_OUT + 0.01)
        self.assertEqual([c["nick"] for c in mm.swipe_cards()], ["KIWI", "LYNX"])
        mm.act("up")
        self.assertEqual(mm.screen, "home")

    def test_the_deck_is_favourites_then_similar_then_ping_new_first_and_again(self):
        # A round: the cabinet's favourite games, the games like them
        # (Arcadeflow's count: the same category is 12, enough), the rest; in
        # each, the lowest ping. A card never seen has NEW and, arriving in the
        # middle of a round, comes right after the top one. All passed: the
        # deck starts again (all seen: no NEW); opened later, a new one first.
        mm = self.make()
        mm.page_ids()["mame:samsho2"]["Category"] = "Fighter / Weapon"     # (the others: Fighter / Versus)
        self.addCleanup(mm.page_ids()["mame:samsho2"].__setitem__, "Category", "Fighter / Versus")
        mm.lib.favs.add(("mame", "sf2ce"))
        mm.cfg["duels"] = {"mame:sf2ce": {"ft": 5}}

        def card(n, nick, game, rtt):
            return {"id": n, "nick": nick, "tag": "t%d" % n, "conn": "cable", "rtt": rtt, "game": game, "ft": 5}
        self.online.state["looking"] = [card(23, "LYNX", "mame:samsho2", 112), card(22, "KIWI", "mame:kof98", 64),
                                        card(24, "OTTER", "mame:sf2ce", 90), card(21, "MANGO", "mame:sf2ce", 28),
                                        card(25, "ZEBRA", "mame:samsho2", 20)]
        mm.refresh()
        mm.open_swipe()

        def nicks():
            return [c["nick"] for c in mm.swipe_cards()]

        def pass_top():
            mm.act("left")
            mm.tick(mm.swipe["out"]["at"] + self.prog.SWIPE_OUT + 0.01)
        self.assertEqual(nicks(), ["MANGO", "OTTER", "KIWI", "ZEBRA", "LYNX"])
        self.assertFalse(mm.card_seen(mm.swipe_cards()[0]))                    # NEW
        mm.draw(time.monotonic())
        pass_top()
        self.online.state["looking"].append(card(26, "NEWBIE", "mame:samsho2", 200))
        mm.refresh()
        self.assertEqual(nicks(), ["OTTER", "NEWBIE", "KIWI", "ZEBRA", "LYNX"])  # new: right after the top
        for _ in range(5):
            pass_top()
        self.assertEqual(nicks(), ["MANGO", "OTTER", "KIWI", "ZEBRA", "LYNX", "NEWBIE"])   # again
        self.assertTrue(all(mm.card_seen(c) for c in mm.swipe_cards()))
        self.assertIn("mame:sf2ce@21", self.read(self.prog.CONFIG)["seen"])
        mm.draw(time.monotonic())
        mm.close_swipe()
        self.online.state["looking"].append(card(27, "FRESH", "mame:samsho2", 300))
        mm.refresh()
        mm.open_swipe()
        self.assertEqual(nicks()[:2], ["FRESH", "MANGO"])

    def test_no_first_fist_for_a_game_this_cabinet_lacks(self):
        # The first fist makes P1, who opens the party and serves the ROM.
        mm = self.with_parties(self.make())
        otter = {"id": 30, "nick": "OTTER", "tag": "b52c", "conn": "cable", "rtt": 10, "game": "mame:rbff2"}
        self.looking(mm, otter)
        mm.open_swipe()
        self.assertEqual(mm.swipe_cards()[0]["nick"], "OTTER")
        mm.act("right")
        self.assertEqual(mm.message[0], "YOU DON'T HAVE THIS GAME")
        self.assertIsNone(mm.swipe["out"])
        self.assertFalse([m for kind, m in self.online.sent if kind == "send" and m.get("op") == "fist"])
        # Their fist first: then the fist back is fine (they host and the ROM comes from them).
        self.online.inbox = [{"t": "duel", "op": "fist", "game": "mame:rbff2", "from": otter}]
        mm.tick(time.monotonic())
        self.assertTrue(mm.swipe_cards()[0].get("wants"))
        mm.draw(time.monotonic())
        mm.act("right")
        self.assertEqual(self.online.sent[-1], ("send", {"t": "duel", "op": "fist", "to": 30, "game": "mame:rbff2"}))

    def test_a_fist_is_a_notice_outside_the_cards_and_the_first_card_inside(self):
        mm = self.with_parties(self.make())
        self.looking(mm)
        kiwi = self.shots.LOOKING[1]
        t0 = time.monotonic()
        self.online.inbox = [{"t": "duel", "op": "fist", "game": "mame:kof98", "from": dict(kiwi)}]
        mm.tick(t0)
        n = mm.fav_notice["msg"]
        self.assertEqual((n["kind"], n["host"]["nick"], n["ft"]), ("fist", "KIWI", self.prog.DUEL_FT))
        mm.draw(t0 + 0.5)
        mm.act("b1")                                                           # DUEL: the fist back
        self.assertIsNone(mm.fav_notice)
        self.assertEqual(self.online.sent[-1], ("send", {"t": "duel", "op": "fist", "to": 22, "game": "mame:kof98"}))
        # On the cards, who already sent a fist comes first, marked (and only once).
        mm.open_swipe()
        cards = mm.swipe_cards()
        self.assertEqual([(c["nick"], bool(c.get("wants"))) for c in cards],
                         [("KIWI", True), ("MANGO", False), ("LYNX", False)])
        mm.draw(time.monotonic())
        # A fist that comes while on the cards is no notice (the card is there).
        self.online.inbox = [{"t": "duel", "op": "fist", "game": "mame:sf2ce", "from": dict(self.shots.LOOKING[0])}]
        mm.tick(time.monotonic())
        self.assertEqual(mm.fav_notices, [])
        # They stopped looking: the mark goes (their card may stay, as a plain one).
        self.online.inbox = [{"t": "duel", "op": "fist-gone", "from": 22}, {"t": "duel", "op": "fist-gone", "from": 21}]
        mm.tick(time.monotonic())
        self.assertFalse([c for c in mm.swipe_cards() if c.get("wants")])
        # A notice still waiting goes with its fist too.
        mm.close_swipe()
        self.online.inbox = [{"t": "duel", "op": "fist", "game": "mame:sf2ce", "from": dict(self.shots.LOOKING[0])},
                             self.favourite_note("p1", "mame:xmen")]
        mm.tick(time.monotonic())
        self.assertEqual(mm.fav_notice["msg"]["kind"], "fist")
        self.online.inbox = [{"t": "duel", "op": "fist-gone", "from": 21}]
        mm.tick(time.monotonic())
        self.assertEqual(mm.fav_notice["msg"]["party"], "p1")                 # the next one

    def test_the_duel_starts_the_room_of_two_in_ft5_under_the_duel_screen(self):
        mm = self.with_parties(self.make())
        made = []
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class(made)
        self.looking(mm)
        mm.open_swipe()
        me = dict(self.shots.ME)
        mango = {k: self.shots.LOOKING[0][k] for k in ("id", "nick", "tag")}
        t0 = time.monotonic()
        self.online.inbox = [{"t": "duel", "op": "fist", "game": "mame:sf2ce", "from": dict(self.shots.LOOKING[0])},
                             {"t": "duel", "op": "start", "game": "mame:sf2ce", "ft": 5, "p1": me, "p2": mango}]
        mm.tick(t0)
        self.assertEqual((mm.screen, mm.swipe, mm.pending["op"]), ("room", None, "duel"))
        self.assertEqual((mm.pending["game"]["ft"], mm.pending["game"]["profile"]["max"]), (5, 2))
        self.assertEqual(mm.fists_in, {})
        self.assertEqual(mm.duel["p1"]["id"], me["id"])
        self.assertIn(("presence", {"state": "party", "game": "mame:sf2ce", "emu": "mame", "pct": None}),
                      self.online.sent)
        for k in (0.0, 0.2, 0.4, 0.8, 1.5):
            mm.draw(t0 + k)                                                    # the gloves, DUEL!, the names
        self.assertIsNone(mm.act("b2"))                                         # DUEL! on screen: no leaving
        self.assertIsNone(mm.overlay)
        mm.tick(t0 + self.prog.DUEL_TIME + 0.01)
        self.assertIsNone(mm.duel)                                              # the room of the duel stays
        self.online.inbox = [{"t": "party", "op": "opened", "party": "d1", "addr": "10.207.4.1", "ft": 5,
                              "members": []}]
        mm.tick(time.monotonic())
        self.assertEqual((len(made), made[0][1]["ft"]), (1, 5))
        mm.draw(time.monotonic())

    def test_a_duel_in_a_game_this_cabinet_has_no_party_for_is_left(self):
        mm = self.make()                                                       # no online profile here
        self.online.inbox = [{"t": "duel", "op": "start", "game": "mame:sf2ce", "ft": 5,
                              "p1": {"id": 21, "nick": "MANGO", "tag": "a7k2"}, "p2": dict(self.shots.ME)}]
        mm.tick(time.monotonic())
        self.assertEqual(self.online.sent[-1], ("send", {"t": "party", "op": "leave"}))
        self.assertIsNone(mm.duel)
        self.assertEqual(mm.screen, "home")

    # ── DUEL: in a game with a versus scoreboard, the party is a duel of two in FT ──
    def test_a_game_with_a_scoreboard_has_one_tile_party_at_zero_duel_from_three_to_fifteen(self):
        # Num jogo com placar, um azulejo so: o numero nas setas de cima e de
        # baixo. 0 e a party (CREATE ONLINE PARTY, todos os lugares, sem FT);
        # de 3 a 15, DUEL FTn (dois lugares). O 1 abre direto, sem o seletor.
        mm = self.with_parties(self.make())
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class([])
        mm.ft_cache[("mame", "xmen")] = False
        kinds = self.card_on(mm, "mame:xmen")
        self.assertIn("party", kinds)                                           # no scoreboard: a party
        self.assertNotIn("ft", kinds)
        mm.close_card()
        mm.ft_cache[("mame", "sf2ce")] = True                                   # (fliperos-versus has)
        kinds = self.card_on(mm, "mame:sf2ce")
        self.assertEqual(kinds, ["join", "ft", "lobby"])
        mm.card["sel"] = 1
        self.assertEqual(mm.card["tiles"][1]["label"], "DUEL FT%d" % self.prog.FT_FIRST)
        for _ in range(20):
            mm.act("down")
        tile = mm.card["tiles"][1]
        self.assertEqual((tile["n"], tile["label"]), (0, "CREATE ONLINE PARTY"))
        self.assertEqual(tile["slots"][1], tile["profile"]["max"])             # all the game's places
        mm.draw(time.monotonic())
        mm.act("up")
        self.assertEqual(mm.card["tiles"][1]["label"], "DUEL FT3")              # then 3
        for _ in range(20):
            mm.act("up")
        self.assertEqual(mm.card["tiles"][1]["n"], 15)                          # not over 15
        mm.act("down")
        mm.draw(time.monotonic())
        mm.act("b1")
        self.assertIsNone(mm.overlay)                                           # (no FT picker)
        opened = [m for kind, m in self.online.sent if kind == "send" and m.get("op") == "open"][-1]
        self.assertEqual((opened["ft"], opened["max"], mm.screen), (14, 2, "room"))
        self.assertEqual(self.read(self.prog.CONFIG)["ft"], 14)                 # the next card starts from it
        self.assertEqual(mm.pending["game"]["ft"], 14)
        mm.leave_party()
        self.card_on(mm, "mame:sf2ce")
        mm.card["sel"] = 1
        self.assertEqual(mm.card["tiles"][1]["label"], "DUEL FT14")
        for _ in range(20):
            mm.act("down")
        mm.act("b1")
        opened = [m for kind, m in self.online.sent if kind == "send" and m.get("op") == "open"][-1]
        self.assertNotIn("ft", opened)                                          # 0: the party, no FT
        self.assertIsNone(mm.pending["game"]["ft"])
        self.assertEqual(self.read(self.prog.CONFIG)["ft"], 0)

    # ── The result of a duel: the fights, the report, the screen, the rematch ──
    def test_the_score_of_a_duel_by_its_fights(self):
        self.assertEqual(self.prog.duel_score([1, 2, 1], 0), ([(1, 1, 0), (2, 0, 1), (1, 1, 0)], [2, 1]))
        self.assertEqual(self.prog.duel_score([1, 2, 1, 1, 2, 2], 3), ([(1, 3, 1)], [0, 2]))
        out = tempfile.mkdtemp()
        path = os.path.join(out, "r")
        with open(path, "w") as f:
            f.write("start sf2ce\nwin 1 1 0\nwin 2 1 1\nnoise\nwin 9 1 1\n")
        self.assertEqual(self.prog.read_fights(path), [1, 2])
        self.assertEqual(self.prog.read_fights(os.path.join(out, "missing")), [])

    def test_the_tally_runs_with_the_duels_game_and_its_fights_come_back(self):
        mm = self.make()
        tmp = tempfile.mkdtemp()
        script = os.path.join(tmp, "fliperos-versus")
        with open(script, "w") as f:
            f.write('#!/bin/sh\n[ "$1" = tally ] || exit 1\nprintf "start %s\\nwin 2 0 1\\nwin 1 1 1\\n" "$3" > "$4"\n'
                    'exec sleep 30\n')
        os.chmod(script, 0o755)
        self.addCleanup(setattr, mm.fd.web, "VERSUS", mm.fd.web.VERSUS)
        mm.fd.web.VERSUS = script
        old = os.environ.get("XDG_RUNTIME_DIR")
        os.environ["XDG_RUNTIME_DIR"] = tmp
        self.addCleanup(lambda: os.environ.__setitem__("XDG_RUNTIME_DIR", old) if old is not None
                        else os.environ.pop("XDG_RUNTIME_DIR", None))
        with open(os.path.join(tmp, "fliperos-versus.feed"), "w") as f:
            f.write("mame_start = kof98\nfliperos_wins1 = 3\n")            # a game of before, no mame_stop
        tally = mm.start_tally(["fliperos-kms-run", "groovymame", "-rompath", "x", "sf2ce"])
        self.assertIsNotNone(tally)
        self.assertFalse(os.path.exists(os.path.join(tmp, "fliperos-versus.feed")))    # (not counted again)
        for _ in range(50):
            if os.path.exists(tally[1]) and "win 1" in open(tally[1]).read():
                break
            time.sleep(0.05)
        self.assertEqual(mm.stop_tally(tally), [2, 1])
        self.assertIsNotNone(tally[0].poll())                                 # stopped with the game
        self.assertIsNone(mm.start_tally(["fliperos-kms-run", "flycast", "game.zip"]))   # no score there
        self.assertIsNone(mm.stop_tally(None))

    def outcome_party(self, ft):
        return types.SimpleNamespace(party_id="d7", game={"ft": ft}, host={"id": 21, "nick": "MANGO"}, link=None)

    def test_after_a_duel_the_fights_go_to_the_server_and_the_result_shows(self):
        mm = self.make()
        lob = {"first": 2, "members": [{"name": "MANGO", "first": 1}, {"name": "BIGBLUE", "first": 2}]}
        mm.last_duel = {"game": None, "p1": {"id": 21, "nick": "MANGO", "tag": "a7k2"}, "p2": dict(self.shots.ME)}
        mm.show_outcome(self.outcome_party(3), mm.page_ids()["mame:sf2ce"], [1, 2, 2, 1, 2], lob)
        sent = self.online.sent[-1][1]
        self.assertEqual({k: sent[k] for k in ("t", "op", "party", "fights")},
                         {"t": "duel", "op": "result", "party": "d7", "fights": [1, 2, 2, 1, 2]})
        self.assertIn("check", sent)                                          # (the FairPlay goes along)
        self.assertIn("build", sent)
        self.assertEqual(mm.screen, "result")
        v = mm.outcome_view()
        self.assertEqual((v["verdict"], v["score"], v["counted"]), ("win", (3, 2), "wait"))   # P2 got to 3 first
        mm.draw(time.monotonic())
        # The server answers: the five fights alike, the series counted.
        self.online.inbox = [{"t": "duel", "op": "result", "party": "d7", "matches": [{"winner": 99}],
                              "agreed": 5, "fights": 5}]
        mm.tick(time.monotonic())
        self.assertEqual(mm.outcome_view()["counted"], "counted")
        # The other one asks for a rematch: it shows; REMATCH asks too.
        self.online.inbox = [{"t": "duel", "op": "rematch", "party": "d7", "from": {"id": 21}}]
        mm.tick(time.monotonic())
        self.assertTrue(mm.outcome_view()["them"])
        mm.draw(time.monotonic())
        mm.act("b1")
        self.assertEqual(self.online.sent[-1], ("send", {"t": "duel", "op": "rematch", "party": "d7"}))
        mm.act("b1")                                                            # (once only)
        self.assertEqual(len([m for k, m in self.online.sent if k == "send" and m.get("op") == "rematch"]), 1)
        self.assertEqual(mm.outcome["sel"], 1)                                  # REMATCH, in the middle
        mm.act("left")
        mm.act("b1")                                                            # BACK, on the left
        self.assertEqual((mm.screen, mm.outcome), ("home", None))

    def test_fairplay_the_lockstep_sums_and_the_build_go_with_the_fights(self):
        tmp = tempfile.mkdtemp()
        log = os.path.join(tmp, "lockstep.log")
        with open(log, "w") as f:
            f.write("f 539 16.7\n71817418.3 frame 540 sum 3591a0dda6c908ef (2.0 ms)\nnoise\n"
                    "71827486.6 frame 1140 sum 86b7808a5e24ef08 (2.0 ms)\n")
        self.assertEqual(self.prog.read_checks(log), [[540, "3591a0dda6c908ef"], [1140, "86b7808a5e24ef08"]])
        self.assertEqual(self.prog.read_checks(log, 1), [[1140, "86b7808a5e24ef08"]])
        self.assertEqual(self.prog.read_checks(os.path.join(tmp, "missing")), [])
        core = os.path.join(tmp, "fbneo_libretro.so")
        with open(core, "wb") as f:
            f.write(b"core one")
        argv = ["fliperos-kms-run", "retroarch", "-L", core, "/roms/sf2.zip"]
        one = self.prog.build_of(argv)
        self.assertRegex(one, r"^[0-9a-f]{64}$")
        self.assertEqual(self.prog.build_of(argv), one)
        with open(core, "wb") as f:
            f.write(b"core two")                                              # another build: another hash
        self.assertNotEqual(self.prog.build_of(argv), one)
        self.assertIsNone(self.prog.build_of(["fliperos-kms-run", "flycast", "x.zip"]))
        # The server's FairPlay answer on the result screen.
        mm = self.make()
        lob = {"first": 1, "members": [{"name": "BIGBLUE", "first": 1}, {"name": "KIWI", "first": 2}]}
        for status in ("builds", "desync", "cap"):
            mm.show_outcome(self.outcome_party(3), mm.page_ids()["mame:sf2ce"], [1, 1, 1], lob)
            self.online.inbox = [{"t": "duel", "op": "result", "party": "d7", "matches": [], "agreed": 3,
                                  "fights": 3, "status": status}]
            mm.tick(time.monotonic())
            self.assertEqual(mm.outcome_view()["counted"], status)
            mm.draw(time.monotonic())

    def test_fairplay_of_the_ggpo_fbneo_reads_its_own_log_and_binary(self):
        # O FBNeo do GGPO (fliperos-fbneo-ggpo) escreve as somas e o fim no
        # formato do lockstep, no log dele; o build e o do binario do pacote.
        argv = ["/opt/fliperos/bin/fliperos-fbneo-ggpo", "--ggpo-me", "1", "/roms/fbneo/sf2ce.zip"]
        self.assertEqual(self.prog.duel_log(argv), self.prog.FBNEO_NET_LOG)
        self.assertTrue(self.prog.FBNEO_NET_LOG.endswith(os.path.join(".cache", "fliperos", "fbneo-net.log")))
        self.assertEqual(self.prog.duel_log(["groovymame", "sf2ce"]), self.prog.LOCKSTEP_LOG)
        self.assertEqual(self.prog.duel_log(["fliperos-kms-run", "retroarch", "-L", "x.so", "a.zip"]),
                         self.prog.LOCKSTEP_LOG)
        tmp = tempfile.mkdtemp()
        log = os.path.join(tmp, "fbneo-net.log")
        with open(log, "w") as f:
            f.write("fbneo ggpo: game sf2ce, me 1 of 2, delay 0, 2 ports, 4 bytes of input\nf 60 16.70 0.00 0 31\n"
                    "frame 50 sum 0a1b2c3d\nf 61 16.70 0.00 0 31\n"
                    "the party ended at frame 900 (no answer from the other cabinet)\n"
                    "end: 900 frames, 12 ms waited, 0 resends\n")
        self.assertEqual(self.prog.read_checks(log), [[50, "0a1b2c3d"]])
        self.assertEqual(self.prog.read_quit(log), "them")
        binary = os.path.join(tmp, "fbneo")
        with open(binary, "wb") as f:
            f.write(b"fbneo one")
        saved = self.prog.FBNEO_BIN
        self.prog.FBNEO_BIN = binary
        self.addCleanup(setattr, self.prog, "FBNEO_BIN", saved)
        one = self.prog.build_of(argv)
        self.assertRegex(one, r"^[0-9a-f]{64}$")
        with open(binary, "wb") as f:
            f.write(b"fbneo two")
        self.assertNotEqual(self.prog.build_of(argv), one)

    def test_fairplay2_who_left_goes_with_the_fights_and_the_forfeit_shows(self):
        tmp = tempfile.mkdtemp()
        log = os.path.join(tmp, "lockstep.log")
        with open(log, "w") as f:
            f.write("12.0 native lockstep: game sf2ce\n99.0 frame 540 sum 3591a0dd (2.0 ms)\n")
        self.assertIsNone(self.prog.read_quit(log))                           # (still playing)
        with open(log, "a") as f:
            f.write("2000.5 end: 5000 frames, 3 waited over 1 ms, 9 ms waiting in all, worst 2.0 ms, 0 resends\n")
        self.assertEqual(self.prog.read_quit(log), "me")                      # this cabinet closed it
        with open(log, "w") as f:
            f.write("1999.0 the party ended at frame 4990: the other cabinet left\n2000.5 end: 4990 frames\n")
        self.assertEqual(self.prog.read_quit(log), "them")
        self.assertIsNone(self.prog.read_quit(os.path.join(tmp, "missing")))  # RetroArch: no log
        mm = self.make()
        self.online.state["me"] = dict(self.shots.ME)
        mm.refresh()
        lob = {"first": 1, "members": [{"name": "BIGBLUE", "first": 1}, {"name": "KIWI", "first": 2}]}
        mm.last_duel = {"game": None, "p1": dict(self.shots.ME), "p2": {"id": 31, "nick": "KIWI", "tag": "0f3d"}}
        mm.show_outcome(self.outcome_party(3), mm.page_ids()["mame:sf2ce"], [2, 1], lob)
        self.assertIn("quit", self.online.sent[-1][1])
        self.assertEqual(mm.outcome_view()["verdict"], "none")                # FT3 not reached here
        # KIWI left at 1-1: the series is ours, and the screen says why.
        self.online.inbox = [{"t": "duel", "op": "result", "party": "d7", "agreed": 2, "fights": 2,
                              "status": "counted", "forfeit": 31,
                              "matches": [{"winner": 99, "score": [1, 1], "forfeit": 31}]}]
        mm.tick(time.monotonic())
        v = mm.outcome_view()
        self.assertEqual((v["verdict"], v["score"], v["counted"]), ("win", (1, 1), "they_left"))
        mm.draw(time.monotonic())
        # The one who left sees the loss.
        mm.show_outcome(self.outcome_party(3), mm.page_ids()["mame:sf2ce"], [2, 2], lob)
        self.online.inbox = [{"t": "duel", "op": "result", "party": "d7", "agreed": 2, "fights": 2,
                              "status": "counted", "forfeit": 99,
                              "matches": [{"winner": 31, "score": [0, 2], "forfeit": 99}]}]
        mm.tick(time.monotonic())
        v = mm.outcome_view()
        self.assertEqual((v["verdict"], v["score"], v["counted"]), ("lose", (0, 2), "you_left"))
        mm.draw(time.monotonic())

    def test_fairplay2_report_the_rival_from_the_result(self):
        mm = self.make()
        lob = {"first": 1, "members": [{"name": "BIGBLUE", "first": 1}, {"name": "KIWI", "first": 2}]}
        mm.last_duel = {"game": None, "p1": dict(self.shots.ME), "p2": {"id": 31, "nick": "KIWI", "tag": "0f3d"}}
        mm.show_outcome(self.outcome_party(3), mm.page_ids()["mame:sf2ce"], [1, 1, 1], lob)
        self.assertTrue(mm.outcome_view()["can_report"])
        mm.act("right")                                                       # REMATCH -> REPORT
        self.assertEqual(mm.outcome["sel"], 2)
        mm.act("b1")
        self.assertEqual(mm.overlay, "report")
        mm.draw(time.monotonic())
        mm.act("down")                                                        # LEFT ON PURPOSE
        mm.act("b1")
        self.assertEqual(self.online.sent[-1], ("send", {"t": "report", "who": 31, "reason": "quit"}))
        self.assertIsNone(mm.overlay)
        self.online.inbox = [{"t": "report", "op": "sent", "who": 31}]
        mm.tick(time.monotonic())
        self.assertEqual((mm.outcome_view()["reported"], mm.outcome_view()["report_text"]), ("sent", "REPORT SENT"))
        mm.draw(time.monotonic())
        mm.act("b1")                                                          # once: it only says so
        self.assertIsNone(mm.overlay)
        self.assertEqual(len([m for k, m in self.online.sent if k == "send" and m.get("t") == "report"]), 1)
        # Turned down by the server: why.
        mm.on_report_msg({"t": "report", "op": "error", "code": "again"})
        self.assertIn("TODAY", mm.outcome_view()["report_text"])
        # 2 gives up the reasons without sending.
        mm.outcome["reported"] = None
        mm.act("b1")
        mm.act("b2")
        self.assertIsNone(mm.overlay)
        self.assertEqual(len([m for k, m in self.online.sent if k == "send" and m.get("t") == "report"]), 1)

    def test_fairplay2_a_banned_cabinet_sees_until_when(self):
        mm = self.make()
        self.online.state.update(status="refused", error="banned", until=1_900_000_000)
        self.online.changed.set()
        mm.tick(time.monotonic())
        self.assertEqual((mm.screen, mm.offline), ("offline", "banned"))
        self.assertTrue(mm.mmv.banned_until(1_900_000_000).startswith("UNTIL 20"))
        self.assertEqual(mm.mmv.banned_until(None), "FOR GOOD.")
        mm.draw(time.monotonic())

    def test_a_disc_image_takes_its_tracks_along(self):
        tmp = tempfile.mkdtemp()
        gdi = os.path.join(tmp, "MvC2.gdi")
        with open(gdi, "w") as f:
            f.write('3\n1 0 4 2352 track01.bin 0\n2 756 0 2352 "track 02.raw" 0\n3 45000 4 2352 track03.bin 0\n')
        for name in ("track01.bin", "track 02.raw", "track03.bin"):
            open(os.path.join(tmp, name), "wb").close()
        self.assertEqual([os.path.basename(p) for p in self.prog.disc_tracks(gdi)],
                         ["track01.bin", "track 02.raw", "track03.bin"])
        cue = os.path.join(tmp, "Game.cue")
        with open(cue, "w") as f:
            f.write('FILE "Game (Track 1).bin" BINARY\n  TRACK 01 MODE1/2352\nFILE missing.bin BINARY\n')
        open(os.path.join(tmp, "Game (Track 1).bin"), "wb").close()
        self.assertEqual([os.path.basename(p) for p in self.prog.disc_tracks(cue)], ["Game (Track 1).bin"])
        self.assertEqual(self.prog.disc_tracks(os.path.join(tmp, "game.chd")), [])

    def test_fairplay2_a_duel_locks_the_game(self):
        fl = self.make().fl
        home = tempfile.mkdtemp()
        plan = {"members": [{"number": 1, "ip": "10.207.0.1"}, {"number": 2, "ip": "10.207.0.2"}], "rtc": "20260101"}
        prof = {"port": 55440, "max": 2}
        free = fl.mame_lockstep_args(prof, plan, 1, home)
        self.assertIn("-nocheat", free)                                  # toda party, duelo ou nao
        self.assertNotIn("-norewind", free)
        args = fl.mame_lockstep_args(prof, plan, 1, home, fairplay=True)
        for opt in ("-nocheat", "-norewind"):
            self.assertIn(opt, args)
        self.assertIn("cheat", args[args.index("-noplugin", args.index("hiscore")):])
        cfg = args[args.index("-cfg_directory") + 1]
        with open(os.path.join(cfg, "default.cfg")) as f:
            text = f.read()
        for key in ("UI_SAVE_STATE", "UI_LOAD_STATE", "UI_PAUSE", "UI_FAST_FORWARD", "UI_TOGGLE_CHEAT"):
            self.assertIn('<port type="%s">' % key, text)
        self.assertEqual(text.count("<newseq type=\"standard\">NONE</newseq>"), len(fl.MAME_FAIRPLAY_KEYS))
        net = fl.netplay_cfg(prof, [1], fairplay=True)
        for line in ('savestate_auto_load = "false"', 'netplay_allow_pausing = "false"', 'input_load_state = "nul"',
                     'input_load_state_btn = "nul"', 'input_rewind_axis = "nul"', 'input_cheat_toggle = "nul"'):
            self.assertIn(line, net)
        self.assertNotIn("input_load_state", fl.netplay_cfg(prof, [1]))

    def test_free_play_shows_the_totals_and_what_did_not_count(self):
        mm = self.make()
        lob = {"first": 1, "members": [{"name": "BIGBLUE", "first": 1}, {"name": "KIWI", "first": 2}]}
        mm.show_outcome(self.outcome_party(0), mm.page_ids()["mame:sf2ce"], [2, 2, 1, 2], lob)
        v = mm.outcome_view()
        self.assertEqual((v["verdict"], v["score"], v["rival"]["nick"]), ("lose", (1, 3), "KIWI"))
        self.online.inbox = [{"t": "duel", "op": "result", "party": "d7", "matches": [{}, {}], "agreed": 2,
                              "fights": 4}]
        mm.tick(time.monotonic())
        self.assertEqual(mm.outcome_view()["counted"], "partial")             # the cabinets disagreed after 2
        mm.draw(time.monotonic())
        mm.show_outcome(self.outcome_party(5), mm.page_ids()["mame:sf2ce"], [1, 1], lob)
        self.assertEqual(mm.outcome_view()["verdict"], "none")                # FT5 not reached
        mm.act("b2")
        self.assertEqual(mm.screen, "home")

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
        # (the party's worst ping, 45 ms: the marquee's network bars, versus_net=good)
        party = types.SimpleNamespace(game={"ft": 7}, link=types.SimpleNamespace(lobby=lambda: lobby),
                                      state=lambda: {"rtt": 45})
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
                                       "versus_game=sf2ce\nversus_net=good\n")
        self.assertIsNone(mm.write_ft(types.SimpleNamespace(game={}, link=None), {"Name": "sf2ce"}))
        party0 = types.SimpleNamespace(game={"ft": 0}, link=types.SimpleNamespace(lobby=lambda: lobby),
                                       state=lambda: {"rtt": None})
        os.environ["XDG_RUNTIME_DIR"] = run
        try:
            path = mm.write_ft(party0, {"Name": "sf2ce"})               # free play: the marquee counts, no end
        finally:
            if old is None:
                del os.environ["XDG_RUNTIME_DIR"]
            else:
                os.environ["XDG_RUNTIME_DIR"] = old
        with open(path, encoding="utf-8") as f:
            self.assertTrue(f.read().startswith("versus_ft=0\n"))

    # ── The marquee: one scene per screen (fliperos-marquee mm, config/fliperos-dmd-mm) ──
    def test_each_screen_has_its_marquee_scene(self):
        mm = self.make()
        now = time.monotonic()
        mm.mm_hello = None
        mm.screen = "checking"
        self.assertEqual(mm.marquee_scene(now), ("connect",))
        mm.screen, mm.offline = "offline", "banned"
        self.assertEqual(mm.marquee_scene(now), ("offline", "BANNED"))
        mm.screen, mm.upd, mm.update_info = "updating", {"pct": 63}, {"latest": 141}
        self.assertEqual(mm.marquee_scene(now), ("update", "60", "141"))      # (in steps of 5)
        mm.screen = "home"
        mm.idle = False
        self.assertIsNone(mm.marquee_scene(now))          # the list: the system logo, as in the frontend
        mm.duel = {"since": now, "p1": {"nick": "MANGO"}, "p2": {"nick": "KIWI"}, "game": "mame:sf2ce", "ft": 7}
        self.assertEqual(mm.marquee_scene(now), ("duel", "MANGO", "KIWI", "7"))
        mm.duel = None
        mm.mm_hello = now
        self.assertEqual(mm.marquee_scene(now), ("hello", mm.my_nick()))
        self.assertEqual(mm.marquee_scene(now + 7), ("hello", mm.my_nick()))     # (the whole 3D animation + the line)
        self.assertIsNone(mm.marquee_scene(now + self.prog.HELLO_HOLD))

    def test_the_idle_list_turns_through_who_plays_the_sonar_and_the_last_duels(self):
        mm = self.make()
        now = time.monotonic()
        mm.mm_hello, mm.screen, mm.idle = None, "home", True
        mm.snap["counts"] = {"mame:sf2ce": {"players": 3, "looking": 1}, "mame:xmen": {"players": 2}}
        mm.snap["rooms"] = {"mame:sf2ce": [{"id": 7, "nick": "A", "rtt": 23}, {"id": 8, "nick": "B", "rtt": 141},
                                           {"id": 9, "nick": "C", "rtt": None}]}
        mm.snap["results"] = [{"game": "mame:sf2ce", "p1": "MANGO", "p2": "KIWI", "score": [5, 3]}]
        turn = self.prog.MARQUEE_TURN
        mm.last_input = now
        self.assertEqual(mm.marquee_scene(now), ("online", "5", "1"))
        self.assertEqual(mm.marquee_scene(now + turn), ("radar", "20", "140"))   # (rounded to 10 ms)
        scene = mm.marquee_scene(now + 2 * turn)
        self.assertEqual(scene[0], "ticker")
        self.assertTrue(scene[1].startswith("MANGO|5|3|KIWI|"), scene)
        self.assertEqual(mm.marquee_scene(now + 3 * turn)[0], "online")

    def test_the_result_counts_the_streak_and_shows_the_walkover(self):
        mm = self.make()
        now = time.monotonic()
        mm.screen = "result"
        mm.cfg["streak"] = 1
        view = {"verdict": "win", "score": (5, 3), "counted": "counted", "me": False, "them": False,
                "rival": {"nick": "KIWI"}}
        mm.outcome = {"since": now}
        mm.outcome_view = lambda: dict(view)
        self.assertEqual(mm.marquee_scene(now), ("result", "win", "5", "3", "KIWI"))
        self.assertEqual(mm.cfg["streak"], 2)              # counted once per duel
        mm.marquee_scene(now)
        self.assertEqual(self.read(self.prog.CONFIG)["streak"], 2)
        self.assertEqual(mm.marquee_scene(now + self.prog.MARQUEE_TURN), ("streak", "2"))
        view["them"] = True
        self.assertEqual(mm.marquee_scene(now), ("rematch", "them"))
        view.update(counted="they_left", them=False)
        self.assertEqual(mm.marquee_scene(now), ("wo", mm.my_nick()))
        mm.outcome = {"since": now}                         # the next duel, lost: the streak ends
        view.update(verdict="lose", counted="counted", score=(2, 5))
        self.assertEqual(mm.marquee_scene(now), ("result", "lose", "2", "5", "KIWI"))
        self.assertEqual(mm.cfg["streak"], 0)

    def test_the_marquee_gets_each_scene_once_and_the_logo_back(self):
        from unittest import mock
        mm = self.make()
        mm.shot, mm.mm_hello, mm.mm_online = None, None, True      # (online already: no hello)
        now = time.monotonic()
        with mock.patch.object(self.prog.subprocess, "Popen") as popen:
            mm.screen = "checking"
            mm.marquee_tick(now)
            mm.marquee_tick(now + 0.1)
            self.assertEqual([c.args[0][1:] for c in popen.call_args_list], [["bg", "mm", "connect"]])
            mm.screen, mm.idle = "home", False
            mm.marquee_tick(now + 0.2)
            self.assertEqual(popen.call_args_list[-1].args[0][1:3], ["bg", "logo"])
            # The same scene with other numbers waits MARQUEE_EVERY s.
            mm.screen, mm.upd, mm.update_info = "updating", {"pct": 10}, None
            mm.marquee_tick(now + 0.3)
            mm.upd["pct"] = 20
            mm.marquee_tick(now + 0.4)
            self.assertEqual(popen.call_args_list[-1].args[0][1:], ["bg", "mm", "update", "10"])
            mm.marquee_tick(now + 0.3 + self.prog.MARQUEE_EVERY)
            self.assertEqual(popen.call_args_list[-1].args[0][1:], ["bg", "mm", "update", "20"])

    def test_a_system_switch_sends_one_logo(self):
        # Paging through systems: the ribbon's logo goes once (the list
        # switching after it does not send it again), and leaving an idle
        # scene with that press does not lay the old logo over the slide.
        from unittest import mock
        mm = self.make()
        if len(mm.cats) < 2:
            self.skipTest("one page only")
        mm.shot, mm.mm_hello, mm.mm_online = None, None, True
        now = time.monotonic()
        with mock.patch.object(self.prog.subprocess, "Popen") as popen:
            mm.screen, mm.overlay, mm.idle = "home", None, True
            mm.last_input = now - 1
            mm.marquee_tick(now)
            self.assertEqual(popen.call_args_list[-1].args[0][1:3], ["bg", "mm"])
            popen.reset_mock()
            mm.idle = False
            mm.switch_category(1)
            mm.marquee_tick(now + 0.1)
            mm.pick_category(now=True)
            mm.marquee_tick(now + 0.2)
            logos = [c.args[0] for c in popen.call_args_list if c.args[0][1:3] == ["bg", "logo"]]
            self.assertEqual(len(logos), 1, logos)
            self.assertEqual(len(popen.call_args_list), 1)

    def test_recent_is_the_last_games_played_online(self):
        # The server's history (the newest first, up to 50): on each page, its
        # games that are here, in that order; another page's and a game this
        # cabinet does not have stay out.
        mm = self.make()
        self.online.state["history"] = ["mame:xmen", "naomi:mvsc2", "mame:nothere", "mame:sf2ce"]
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

    def test_join_on_one_playing_alone_opens_a_party_of_two_and_calls_them(self):
        mm = self.with_parties(self.make())
        made = []
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class(made)
        mm.cursor = self.row_of(mm, "mame:sf2ce")
        self.to_lobby(mm)
        self.online.state["rooms"]["mame:sf2ce"] = self.shots.ROOM + [self.shots.ALONE]
        mm.refresh()
        mm.rebuild_mm()
        mm.mm_cursor = next(i for i, r in enumerate(mm.mm_rows)
                            if r["kind"] == "player" and r["player"]["nick"] == "LIME")
        mm.draw(time.monotonic())
        mm.act("b1")                                  # the player's menu: JOIN PARTY, PROFILE
        self.assertEqual(mm.overlay, "player")
        self.assertEqual([t["kind"] for t in mm.ov["tiles"]], ["join", "profile"])
        mm.draw(time.monotonic())
        mm.act("b1")                                  # JOIN PARTY: no party screen to go through
        self.assertEqual((mm.screen, mm.overlay), ("room", None))
        opened = [m for k, m in self.online.sent if k == "send" and m.get("op") == "open"]
        self.assertEqual((opened[-1]["game"], opened[-1]["max"]), ("mame:sf2ce", 2))
        self.online.inbox = [{"t": "party", "op": "opened", "party": "p3", "addr": "10.207.3.1"}]
        now = time.monotonic()
        mm.tick(now)
        self.assertIn(("send", {"t": "party", "op": "invite", "to": 12}), self.online.sent)
        self.assertIn("CALLING LIME#k2k2", mm.message[0])
        self.assertIsNone(mm.solo)                    # no wait game while calling
        self.online.inbox = [{"t": "party", "op": "accepted", "who": 12}]
        mm.tick(now + 1)
        self.assertIn("ACCEPTED", mm.message[0])
        party = mm.party
        mm.tick(now + 1 + self.prog.INVITE_COME + 1)  # never came: the party closes
        self.assertTrue(party.left)
        self.assertIsNone(mm.invite)
        self.assertIn("DID NOT ARRIVE", mm.message[0])

    def test_quick_join_takes_a_party_of_one_after_the_real_ones(self):
        mm = self.with_parties(self.make())
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class([])
        alone = dict(self.shots.ALONE, rtt=40)               # (OTTER's ping band)
        self.card_on(mm, "mame:sf2ce")
        self.online.state["rooms"]["mame:sf2ce"] = self.shots.ROOM + [alone]
        mm.refresh()
        parties = mm.open_parties("mame:sf2ce")
        self.assertEqual([p["host"]["nick"] for p in parties], ["OTTER", "LIME"])
        self.online.state["rooms"]["mame:sf2ce"] = [p for p in self.shots.ROOM if p.get("group") != "p1"] + [alone]
        mm.refresh()
        tiles = mm.card_tiles()
        self.assertEqual((tiles[0]["kind"], tiles[0]["host"]), ("join", "LIME#k2k2"))
        mm.card["sel"] = 0
        mm.act("b1")                                     # QUICK JOIN on the party of one: it calls LIME
        self.assertEqual(mm.screen, "room")
        self.assertEqual(mm.invite["to"], 12)

    def test_the_player_menu_shows_the_profile_and_back_returns(self):
        mm = self.with_parties(self.make())
        mm.cursor = self.row_of(mm, "mame:sf2ce")
        self.to_lobby(mm)
        mm.mm_cursor = next(i for i, r in enumerate(mm.mm_rows)
                            if r["kind"] == "player" and r["player"]["nick"] == "KIWI")
        mm.act("b1")                                  # KIWI is in a match: no party to join
        self.assertEqual([t["kind"] for t in mm.ov["tiles"]], ["profile"])
        mm.act("b1")
        self.assertEqual(mm.ov["page"], "profile")
        self.assertIn(("send", {"t": "profile-of", "id": 4, "game": "mame:sf2ce"}), self.online.sent)
        mm.draw(time.monotonic())                     # the hourglass until the server answers
        card = dict(self.shots.LOOKING[0], id=4, nick="KIWI")
        self.online.inbox = [{"t": "profile-of", "id": 4, "card": card}]
        mm.tick(time.monotonic())
        self.assertEqual(mm.ov["card"]["all"]["matches"], 308)
        mm.draw(time.monotonic())
        mm.act("b1")                                  # BACK: the menu again
        self.assertEqual((mm.overlay, mm.ov["page"]), ("player", "menu"))
        mm.act("b2")
        self.assertIsNone(mm.overlay)
        # Someone in an open party with a place: JOIN PARTY joins it.
        mm.mm_cursor = next(i for i, r in enumerate(mm.mm_rows)
                            if r["kind"] == "player" and r["player"]["nick"] == "OTTER")
        mm.act("b1")
        self.assertEqual([t["kind"] for t in mm.ov["tiles"]], ["join", "profile"])
        # Gone before the answer: the warning.
        mm.act("right")
        mm.act("b1")
        self.online.inbox = [{"t": "profile-of", "id": 6, "card": None}]
        mm.tick(time.monotonic())
        self.assertIsNone(mm.overlay)
        self.assertIn("NOT ONLINE", mm.message[0])

    def test_a_call_not_accepted_in_time_closes_the_party(self):
        mm = self.with_parties(self.make())
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class([])
        mm.cursor = self.row_of(mm, "mame:sf2ce")
        self.to_lobby(mm)
        mm.invite_player(dict(self.shots.ALONE))
        self.online.inbox = [{"t": "party", "op": "opened", "party": "p3", "addr": "10.207.3.1"}]
        now = time.monotonic()
        mm.tick(now)
        mm.tick(now + self.prog.INVITE_ANSWER + 1)
        self.assertIsNone(mm.party)
        self.assertIn("LIME#k2k2 DID NOT ACCEPT", mm.message[0])

    def test_the_room_fades_the_music_out_pulses_and_fades_it_back(self):
        # (The ping that played with the pulse, the ROOM SONAR, is gone: no sound.)
        mm = self.with_parties(self.make())
        fades = []
        mm.music.fade = lambda up, seconds=1.2, now=None: fades.append((up, seconds))
        self.addCleanup(setattr, mm.mp, "OnlineParty", mm.mp.OnlineParty)
        mm.mp.OnlineParty = self.fake_party_class([])
        self.card_on(mm, "mame:xmen")
        mm.card["sel"] = [t["kind"] for t in mm.card["tiles"]].index("party")
        mm.act("b1")
        self.assertEqual(fades, [(False, self.prog.MUSIC_OUT)])
        # The waiting text pulses: lit on each beat, dark half way, in 5 steps of colour.
        ping, every = mm.sonar_next, self.prog.SONAR_EVERY
        self.assertEqual((mm.pulse(ping), mm.pulse(ping + every / 2), mm.pulse(ping + every)), (1.0, 0.0, 1.0))
        self.assertEqual(sorted({mm.pulse(ping + every * i / 100) for i in range(100)}), [0.0, 0.25, 0.5, 0.75, 1.0])
        t0 = mm.sonar_next - self.prog.SONAR_FIRST
        mm.tick(t0 + self.prog.SONAR_FIRST)
        self.assertEqual(mm.sonar_next, t0 + self.prog.SONAR_FIRST + self.prog.SONAR_EVERY)   # the next beat
        self.online.inbox = [{"t": "party", "op": "opened", "party": "p3", "addr": "10.207.3.1"}]
        mm.tick(t0 + 6.0)
        mm.party.link._lobby = self.shots.lobby_of(["10.207.3.1"], role="host", plan={"n": 2}, left=2.0)
        mm.tick(t0 + 20.0)                            # the countdown to the game
        mm.act("b2")
        self.assertEqual(mm.overlay, "leave")
        top = self.pygame_surface()
        mm.mmv.draw_leave(mm, top, 0.0)               # the host closes the party for everyone
        mm.act("left")
        mm.act("b1")
        self.assertEqual(fades[-1], (True, self.prog.MUSIC_IN))
        self.assertIsNone(mm.sonar_next)
        mm.tick(t0 + 40.0)

    # ── O radar online do frontend (gui/feradar.py) ──
    def radar_env(self):
        run = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, run)
        os.environ["XDG_RUNTIME_DIR"] = run
        import feradar
        import onlinebar
        return run, feradar, onlinebar

    def test_the_radar_is_online_while_playing_and_brings_the_notices(self):
        run, feradar, onlinebar = self.radar_env()
        made = []

        def make(nick):
            made.append(self.shots.FakeOnline())
            return made[-1]
        clock = [100.0]
        radar = feradar.Radar("FLIPEROS", make_online=make, clock=lambda: clock[0])
        # O status diz o frontend (o pid: um que sobrou de um fechado a forca nao
        # vale) e se o jogo aberto joga online (so com ele a OSD mostra o SONAR).
        self.assertEqual(read_json(os.path.join(run, feradar.STATUS)), {"on": True, "pid": os.getpid(), "game": False})
        radar.set_game(True)
        self.assertEqual(read_json(os.path.join(run, feradar.STATUS))["game"], True)
        radar.set_game(False)
        self.assertEqual(read_json(os.path.join(run, feradar.STATUS))["game"], False)
        radar.set_favourites(["mame:sf2ce", "mame:xmen"])
        radar.tick()
        online = made[0]
        self.assertIn(("presence", {"state": "idle", "game": None, "radar": True, "show": True}), online.sent)
        self.assertIn(("favourites", ["mame:sf2ce", "mame:xmen"]), online.sent)
        radar.playing("mame:sf2ce")
        self.assertEqual(online.sent[-1], ("presence", {"state": "playing", "game": "mame:sf2ce", "radar": True,
                                                        "show": True}))
        self.assertTrue(radar.lit("mame:kof98"))             # (COUNTS: alguem nele)
        self.assertFalse(radar.lit("mame:1944"))
        # Uma party num favorito: o aviso; a mesma de novo nao repete. DUEL
        # so com placar (ft); sem ele, PARTY.
        duel = {"t": "party", "op": "favourite", "party": "p1", "game": "mame:sf2ce", "ft": 3,
                "host": {"nick": "MANGO", "tag": "a7k2"}, "places": "1/2", "max": 2}
        online.inbox = [duel, dict(duel), dict(duel, party="p2", game="mame:xmen", ft=None, max=4)]
        radar.tick()
        self.assertEqual(radar.spec(lambda gid: "SF2")["head"], "DUEL IN A FAVOURITE")
        self.assertEqual(radar.spec()["game"], "mame:sf2ce")
        self.assertEqual(len(radar.queue), 1)
        # START segurado: a linha enche; solto, volta; cheio, entra.
        self.assertFalse(radar.hold(1.5))
        self.assertAlmostEqual(radar.notice["fill"], 0.5)
        radar.hold(None)
        self.assertEqual(radar.notice["fill"], 0.0)
        # Sem ninguem segurar, o aviso passa e vem o proximo.
        clock[0] += feradar.NOTICE_TIME + 1
        radar.tick()
        self.assertEqual(radar.spec()["head"], "PARTY IN A FAVOURITE")
        self.assertTrue(radar.hold(onlinebar.HOLD_SECONDS))
        self.assertEqual(radar.take_joined()["party"], "p2")
        self.assertIsNone(radar.notice)
        # O Matchmaker aberto: o radar sai (a mesma identidade); fechado, volta.
        onlinebar.mark_matchmaker(True, run)
        radar.tick()
        self.assertIsNone(radar.online)
        onlinebar.mark_matchmaker(False, run)
        radar.tick()
        self.assertIs(radar.online, made[1])
        # O menu da OSD: desligado (o arquivo dele), sai; ligado, volta.
        with open(os.path.join(run, feradar.COMMAND), "w") as f:
            f.write("radar off\n")
        radar.tick()
        self.assertIsNone(radar.online)
        self.assertEqual(read_json(os.path.join(run, feradar.STATUS)), {"on": False, "pid": os.getpid(), "game": False})
        with open(os.path.join(run, feradar.COMMAND), "w") as f:
            f.write("radar on\n")
        radar.tick()
        self.assertIs(radar.online, made[2])
        # Um gabinete reinstalado (o segredo no backup, com PIN): nada de radar.
        late = feradar.Radar("X", make_online=make, restore_pending=lambda: True)
        late.tick()
        self.assertIsNone(late.online)
        radar.stop()
        self.assertFalse(os.path.exists(os.path.join(run, feradar.STATUS)))

    def test_the_radar_drops_the_notice_of_a_party_that_is_over(self):
        # O host saiu (ou encheu, ou o jogo comecou): o "over" do servidor tira
        # o aviso da tela e da fila. Ficando, START segurado so dava THE PARTY IS OVER.
        run, feradar, onlinebar = self.radar_env()
        online = self.shots.FakeOnline()
        radar = feradar.Radar("FLIPEROS", make_online=lambda nick: online, clock=lambda: 100.0)
        radar.tick()
        note = {"t": "party", "op": "favourite", "party": "p1", "game": "mame:sf2ce",
                "host": {"nick": "MANGO", "tag": "a7k2"}, "places": "1/4", "max": 4}
        online.inbox = [note, dict(note, party="p2"), dict(note, party="p3")]
        radar.tick()
        self.assertEqual(radar.notice["msg"]["party"], "p1")
        online.inbox = [{"t": "party", "op": "over", "party": "p2"}, {"t": "party", "op": "over", "party": "p1"}]
        radar.tick()
        self.assertEqual(radar.notice["msg"]["party"], "p3")
        self.assertEqual(radar.queue, [])
        radar.stop()

    def test_the_sonar_answers_the_ping_of_who_sees_it_in_the_lobby(self):
        # Jogando sozinho com o SONAR, o lobby de quem esta no Matchmaker mede o
        # ping ate aqui: o medidor (feping) abre no primeiro pedido, responde
        # pelo Online do radar e fecha com ele.
        run, feradar, onlinebar = self.radar_env()
        online = self.shots.FakeOnline()
        probers = []

        class Prober:
            def __init__(self, send):
                self.send, self.got, self.on = send, [], False
                probers.append(self)

            def start(self):
                self.on = True

            def stop(self):
                self.on = False

            def handle(self, m):
                self.got.append(m)
        radar = feradar.Radar("X", make_online=lambda n: online, make_prober=Prober)
        radar.tick()
        radar.playing("mame:svc")
        self.assertEqual(probers, [])                       # ninguem pediu: nada aberto
        ask = {"t": "probe", "from": 7, "data": {"c": {"stun": ["203.0.113.5", 40000]}, "k": "00" * 8}}
        online.inbox = [ask, dict(ask, **{"from": 8})]
        radar.tick()
        self.assertEqual(len(probers), 1)
        self.assertTrue(probers[0].on)
        self.assertEqual([m["from"] for m in probers[0].got], [7, 8])
        probers[0].send({"t": "probe", "to": 7, "data": {"r": 1}})      # a resposta, pelo servidor
        self.assertEqual(online.sent[-1], ("send", {"t": "probe", "to": 7, "data": {"r": 1}}))
        self.assertIsNone(radar.notice)                     # (nao e aviso)
        with open(os.path.join(run, feradar.COMMAND), "w") as f:
            f.write("radar off\n")
        radar.tick()
        self.assertFalse(probers[0].on)
        self.assertIsNone(radar.prober)
        radar.stop()

    def frontend(self):
        test = self

        class FE(self.prog.fefront.Frontend):
            def make_library(self):
                lib = test.shots.fake_library(None)
                for system in lib.systems:
                    system.setdefault("arcade", False)
                return lib
        fe = FE(types.SimpleNamespace(shot="x"))
        fe.shot = None                  # (o que os prints pulam: a pergunta e as luvas)
        return fe

    def test_the_frontend_asks_after_the_guide_and_the_tab_switches_it(self):
        run, feradar, onlinebar = self.radar_env()
        self.addCleanup(setattr, feradar, "has_network", feradar.has_network)
        feradar.has_network = lambda: True
        import fenet
        from unittest import mock
        quiet = mock.patch.object(fenet, "Check", lambda *a, **k: types.SimpleNamespace(result=lambda: None))
        quiet.start()                   # (a conferencia nao sai para a rede no teste)
        self.addCleanup(quiet.stop)
        fe = self.frontend()
        started = []
        fe.radar_start = lambda: started.append(1)
        fe.overlay = "guide"
        fe.act("b2")
        self.assertEqual(fe.overlay, "radarask")
        fe.draw(time.monotonic())
        fe.act("right")
        fe.act("left")
        fe.act("b1")
        # SIM: a internet e o servidor conferidos antes (gui/fenet.py), como o
        # Matchmaker ao abrir; so com eles o SONAR liga.
        self.assertEqual(fe.overlay, "netcheck")
        self.assertEqual(started, [])
        fe.ov["p"].check = types.SimpleNamespace(result=lambda: "ok")
        fe.netcheck_tick()
        self.assertIsNone(fe.overlay)
        self.assertIs(fe.radar_cfg, True)
        self.assertEqual(started, [1])
        # Sem eles: TRY AGAIN / BACK; BACK deixa o SONAR desligado.
        fe.radar_set(False)
        fe.radar_answer(True)
        fe.ov["p"].check = types.SimpleNamespace(result=lambda: "internet")
        fe.netcheck_tick()
        self.assertEqual(fe.ov["p"].state()["title"], "NO INTERNET")
        fe.draw(time.monotonic())
        fe.act("right")
        fe.act("b1")
        self.assertIsNone(fe.overlay)
        self.assertIs(fe.radar_cfg, False)
        self.assertEqual(started, [1])
        self.assertIsInstance(fenet.TIMEOUT, float)
        fe.radar_set(True)
        self.assertIs(read_json(self.fe_config)["radar"], True)
        # O guia aberto de novo (Tab) nao pergunta; o frontend aberto de novo,
        # sim (toda vez, com a ultima resposta guardada); sem rede, nao.
        fe.overlay = "guide"
        fe.act("b2")
        self.assertIsNone(fe.overlay)
        fe2 = self.frontend()
        self.assertIs(fe2.radar_cfg, True)
        fe2.overlay = "guide"
        fe2.act("b2")
        self.assertEqual(fe2.overlay, "radarask")
        fe2.act("b2")                                   # (o 2: NAO)
        self.assertIs(fe2.radar_cfg, False)
        feradar.has_network = lambda: False
        fe3 = self.frontend()
        fe3.overlay = "guide"
        fe3.act("b2")
        self.assertIsNone(fe3.overlay)
        # No Tab, SONAR (no Matchmaker, nao).
        import feview
        self.assertIn(("radar", "SONAR"), feview.FE_OPTIONS)
        self.assertEqual(feview.FE_OPTIONS.index(("radar", "SONAR")) + 5, self.prog.fefront.OPT_RADAR)
        mm = self.make()
        self.assertFalse(mm.RADAR)
        self.assertIn(self.prog.fefront.OPT_RADAR, feview.fe_options(fe))
        self.assertNotIn(self.prog.fefront.OPT_RADAR, feview.fe_options(mm))

    def test_the_sonar_takes_a_notice_outside_the_favourites_of_a_game_it_has(self):
        # Com pouca gente online o servidor avisa de party fora dos favoritos
        # ("scope"): "all", de um jogo da lista; "genre", de um jogo do genero
        # de um favorito. O titulo diz de onde veio.
        run, feradar, onlinebar = self.radar_env()
        fe = self.frontend()
        games = {g["Name"]: g for g in fe.lib.games(fe.lib.systems[0])}
        online = self.shots.FakeOnline()
        fe.radar = feradar.Radar("X", make_online=lambda n: online, wanted=fe.radar_wanted)
        fe.radar.genre = fe.radar_genre
        fe.radar.tick()
        self.assertIs(online.wide, True)
        sf2, other = games["sf2ce"], games["1944"]
        sf2["Category"], other["Category"] = "Fighter / Versus", "Shooter / Flying Vertical"
        fe.radar_genres = {"Fighter"}

        def note(pid, gid, scope, ft=None):
            return {"t": "party", "op": "favourite", "party": pid, "game": gid, "scope": scope, "ft": ft,
                    "host": {"nick": "MANGO", "tag": "a7k2"}, "places": "1/4", "max": 4}
        online.inbox = [note("p1", "mame:nothere", "all"), note("p2", "mame:1944", "genre"),
                        note("p3", "mame:sf2ce", "genre", ft=5), note("p4", "mame:1944", "all")]
        fe.radar.tick()
        heads = [fe.radar.spec()["head"]]
        while fe.radar.queue:
            fe.radar.notice = None
            fe.radar.tick()
            heads.append(fe.radar.spec()["head"])
        self.assertEqual(heads, ["FIGHTER DUEL", "PARTY ONLINE"])
        fe.radar.stop()

    def test_gloves_only_on_the_radar_and_on_the_parents_that_play_online(self):
        run, feradar, onlinebar = self.radar_env()
        fe = self.frontend()
        games = {g["Name"]: g for g in fe.lib.games(fe.lib.systems[0])}
        self.assertEqual(fe.lib.systems[0]["key"], "mame")
        sf2 = games["sf2ce"]
        self.assertIsNone(fe.row_side(sf2, 0, None))               # fora do radar, sem luvas
        fe.radar = feradar.Radar("X", make_online=lambda n: self.shots.FakeOnline())
        fe.radar.tick()
        self.assertIsNotNone(fe.row_side(sf2, 0, None))
        self.assertIsNone(fe.row_side(sf2, 1, None))               # o clone (nivel 1), nao
        self.shots.write_savestate_list({"kof98"})
        self.addCleanup(self.shots.write_savestate_list)
        fe.radar_ids.clear()
        self.assertIsNone(fe.row_side(sf2, 0, None))               # sem save state no driver
        self.assertIsNotNone(fe.row_side(games["kof98"], 0, None))
        grey = fe.glove_icon(False)
        self.assertIsNot(fe.glove_icon(fe.radar.lit("mame:kof98")), grey)
        fe.radar.set_on(False)                                   # desligado (Tab ou OSD): somem
        self.assertIsNone(fe.row_side(games["kof98"], 0, None))
        fe.radar.stop()

    def test_the_online_tile_opens_the_matchmaker_playing_while_it_waits(self):
        # No menu do jogo, com o radar ligado e num jogo que joga online (o
        # pai ou um clone), o azulejo ONLINE depois do PLAY, com quantos estao
        # nele; ele abre o Matchmaker ja na party do jogo (--host).
        from unittest import mock
        import felink
        run, feradar, onlinebar = self.radar_env()
        # (o GroovyMAME com o rollback: a party online existe)
        for name in ("mame_lockstep", "mame_rollback"):
            patcher = mock.patch.object(felink, name, lambda *a: True)
            patcher.start()
            self.addCleanup(patcher.stop)
        fe = self.frontend()
        games = {g["Name"]: g for g in fe.lib.games(fe.lib.systems[0])}
        self.assertIsNone(fe.online_tile(games["sf2ce"]))                  # fora do radar
        online = self.shots.FakeOnline()
        fe.radar = feradar.Radar("X", make_online=lambda n: online)
        fe.radar.tick()
        tile = fe.online_tile(games["sf2ce"])
        self.assertEqual((tile["gid"], tile["label"]), ("mame:sf2ce", "ONLINE: 8 ON THE SONAR"))
        self.assertEqual(fe.online_tile(games["1944"])["label"], "ONLINE")
        clone = next(g for g in games.values() if g.get("CloneOf") and fe.online_id(g))
        self.assertEqual(fe.online_tile(clone)["kind"], "online")            # num clone tambem
        # Sem party no Matchmaker (um jogador so, ou o GroovyMAME sem rollback),
        # sem ONLINE: ele abria e voltava com THIS GAME HAS NO ONLINE PARTY HERE.
        self.assertIsNone(fe.online_tile(dict(games["1944"], Players="1")))
        with mock.patch.object(felink, "mame_rollback", lambda *a: False):
            self.assertIsNone(fe.online_tile(games["sf2ce"]))
        opened = []
        fe.run_matchmaker = opened.append
        fe.cursor = next(i for i, r in enumerate(fe.rows) if r[0] is not None and r[0]["Name"] == "sf2ce"
                         and r[1] == 0 and not fe.fd.group_item(r[2]))
        fe.overlay, fe.ov = "popup", {"sel": 0}
        fe.shot = "x"                                     # (sem a animacao do aperto)
        kinds = [t["kind"] for t in fe.popup_tiles()]
        self.assertEqual(kinds[:2], ["play", "online"])
        fe.act("right")
        fe.act("b1")
        self.assertEqual(opened, [["--host", "mame:sf2ce"]])     # sem placar: a party direto
        # Com placar versus: PARTY ou DUEL; no DUEL, cima e baixo mudam o FT.
        fe.ft_ok = lambda g: True
        for keys, want in ((["b1"], ["--host", "mame:sf2ce"]),
                           (["right", "up", "up", "b1"], ["--host", "mame:sf2ce", "--ft", "7"]),
                           (["right", "down", "down", "down", "down", "b1"], ["--host", "mame:sf2ce", "--ft", "0"])):
            opened.clear()
            fe.overlay, fe.ov = "popup", {"sel": 1}
            fe.act("b1")
            self.assertEqual(fe.overlay, "onlinepick")
            self.assertEqual(fe.ov["n"], 5)
            fe.draw(time.monotonic())
            for k in keys:
                fe.act(k)
            self.assertEqual(opened, [want], keys)
            self.assertIsNone(fe.overlay)
        fe.overlay, fe.ov = "popup", {"sel": 1}
        fe.act("b1")
        fe.act("b2")
        self.assertIsNone(fe.overlay)
        fe.radar.stop()
        # O Matchmaker com --game: conectado, o cartao do jogo, sem os guias.
        self.online = self.shots.FakeOnline()
        mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x", game="mame:xmen"),
                                  library=self.shots.fake_library(None), online=self.online,
                                  check=lambda: "ok", netplay_core=lambda k: k == "retroarch/fbneo", nick="FLIPEROS")
        self.assertIsNone(mm.overlay)
        self.assertEqual((mm.card or {}).get("id"), "mame:xmen")
        mm2 = self.prog.Matchmaker(types.SimpleNamespace(shot="x", game="../etc"),
                                   library=self.shots.fake_library(None), online=self.shots.FakeOnline(),
                                   check=lambda: "ok", netplay_core=lambda k: False, nick="FLIPEROS")
        self.assertIsNone(mm2.card)

    def test_in_the_game_the_notice_goes_to_the_osd_and_start_closes_it(self):
        run, feradar, onlinebar = self.radar_env()
        fe = self.frontend()
        online = self.shots.FakeOnline()
        fe.radar = feradar.Radar("X", make_online=lambda n: online)
        fe.radar.tick()
        g = next(g for g in fe.lib.games(fe.lib.systems[0]) if g["Name"] == "sf2ce")
        # O SONAR na OSD so num jogo que joga online: um do Matchmaker ou do CPS-2 Recomp.
        self.assertTrue(fe.radar_capable(g))
        self.assertTrue(fe.radar_capable({"Name": "sfa2u", "_system": {"key": "cps2recomp"}}))
        self.assertFalse(fe.radar_capable({"Name": "x", "_system": {"key": "ports"}}))
        self.assertFalse(fe.radar_capable({"Name": "x"}))
        radar = fe.radar_in_game(g)
        self.assertEqual(online.sent[-1][1]["game"], "mame:sf2ce")
        online.inbox = [{"t": "party", "op": "favourite", "party": "p1", "game": "mame:kof98", "ft": None,
                         "host": {"nick": "MANGO", "tag": "a7k2"}}]
        self.assertFalse(fe.radar_game_tick(radar))
        state = read_json(os.path.join(run, onlinebar.STATE))
        self.assertEqual((state["kind"], state["head"], state["fill"]), ("join", "PARTY IN A FAVOURITE", 0.0))
        self.assertNotEqual(state["game"], "mame:kof98")             # o titulo da lista
        fe.radar_start_held = time.monotonic() - onlinebar.HOLD_SECONDS
        self.assertTrue(fe.radar_game_tick(radar))
        self.assertFalse(os.path.exists(os.path.join(run, onlinebar.STATE)))
        fe.radar_game_end(radar)
        self.assertEqual(online.sent[-1][1]["game"], None)
        # O jogo de uma party do link (a rede local): sem radar nele.
        fe.link_game = g
        self.assertIsNone(fe.radar_in_game(g))
        self.assertFalse(fe.radar_capable(g))
        fe.link_game = None
        # De volta ao frontend: o Matchmaker abre com --join no aviso.
        opened = []
        status = os.path.join(run, feradar.STATUS)
        fe.run_matchmaker = lambda argv: opened.append((argv, os.path.exists(status)))
        fe.radar_tick(time.monotonic())
        argv, shown = opened[0]
        self.assertEqual(argv[0], "--join")
        self.assertEqual(json.loads(argv[1])["party"], "p1")
        self.assertFalse(shown)                         # no Matchmaker, o Online radar some da OSD
        self.assertTrue(os.path.exists(status))         # e volta depois
        fe.radar.stop()

    def test_the_sonar_on_a_cabinet_behind_the_newest_update_updates_it(self):
        # O servidor so deixa entrar quem esta no update mais novo: o SONAR
        # recusado (ou um update saindo com ele ligado) abre o Matchmaker so
        # para o update (--update N), uma vez cada; no jogo, o aviso na OSD.
        run, feradar, onlinebar = self.radar_env()
        self.addCleanup(setattr, feradar.feonline, "update_level", feradar.feonline.update_level)
        feradar.feonline.update_level = lambda: 137
        fe = self.frontend()
        online = self.shots.FakeOnline()
        fe.radar = feradar.Radar("X", make_online=lambda n: online)
        fe.radar.tick()
        opened = []
        fe.run_matchmaker = opened.append
        fe.radar_tick(time.monotonic())
        self.assertEqual(opened, [])                                 # em dia: nada
        online.state.update(status="refused", error="nick")
        fe.radar_tick(time.monotonic())
        self.assertEqual(opened, [])                                 # outra recusa: nada de update
        online.state.update(status="refused", error="update", need=138)
        fe.overlay = "popup"
        fe.radar_tick(time.monotonic())
        self.assertEqual(opened, [])                                 # espera o dialogo fechar
        fe.overlay = None
        fe.radar_tick(time.monotonic())
        fe.radar_tick(time.monotonic())
        self.assertEqual(opened, [["--update", "138"]])              # uma vez (o que falhou nao repete)
        online.state.update(status="refused", error="update", need=None)
        fe.radar_tick(time.monotonic())
        self.assertEqual(opened[-1], ["--update", "0"])              # sem o numero: o mais novo
        # Ligado e em dia, sai o 139 com um jogo aberto: o aviso, uma vez; o update nos menus.
        opened.clear()
        online.state.update(status="online", error=None, update=139)
        g = next(g for g in fe.lib.games(fe.lib.systems[0]) if g["Name"] == "sf2ce")
        radar = fe.radar_in_game(g)
        written = []
        self.addCleanup(setattr, onlinebar, "write_state", onlinebar.write_state)
        onlinebar.write_state = lambda spec, folder=None: written.append(spec)
        fe.radar_game_tick(radar)
        fe.radar_game_tick(radar)
        self.assertEqual([(s["kind"], s["need"]) for s in written], [("update", 139)])
        self.assertEqual(opened, [])
        fe.radar_game_end(radar)
        fe.radar_tick(time.monotonic())
        self.assertEqual(opened, [["--update", "139"]])
        fe.radar.stop()

    def test_the_matchmaker_opened_for_the_update_only_updates(self):
        def make(update, need=None, run=None):
            self.online = self.shots.FakeOnline()
            self.runs = []

            def fake_run(upd):
                self.runs.append(dict(upd))
                (run or (lambda u: u.update(pct=100, rc=0, applied=True, level=update)))(upd)
            mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x", update=update),
                                      library=self.shots.fake_library(None), online=self.online,
                                      check=lambda: "ok", netplay_core=lambda k: False, nick="FLIPEROS",
                                      update_check=lambda: need, update_run=fake_run)
            self.restarts = []
            mm.restart_program = lambda: self.restarts.append(1)
            return mm
        import feonline
        self.addCleanup(setattr, feonline, "update_level", feonline.update_level)
        feonline.update_level = lambda: 137
        mm = make(138)
        self.assertTrue(mm.from_frontend)
        self.assertIsNone(mm.go_seen)                                # nada da tela grande da party
        self.assertEqual((mm.screen, mm.update_info["latest"], len(self.runs)), ("updating", 138, 1))
        now = time.monotonic()
        mm.tick(now)
        self.assertEqual(mm.screen, "updated")
        mm.tick(now + self.prog.UPDATED_WAIT + 0.1)                  # o frontend reabre com o codigo novo
        self.assertEqual(self.restarts, [1])
        self.assertEqual(self.online.sent, [])                       # nunca online
        mm = make(137)                                               # (reaberto ja no 137): volta
        self.assertEqual(self.runs, [])
        self.assertIsNotNone(mm.quit_at)
        mm = make(0, run=lambda u: u.update(rc=0, applied=False, level=137))
        mm.tick(time.monotonic())                                    # nada entrou e o servidor nao disse: volta
        self.assertEqual((len(self.runs), self.restarts), (1, []))
        self.assertIsNotNone(mm.quit_at)

    def test_a_call_from_the_lobby_jumps_the_queue_and_start_accepts_it(self):
        run, feradar, onlinebar = self.radar_env()
        fe = self.frontend()
        online = self.shots.FakeOnline()
        fe.radar = feradar.Radar("X", make_online=lambda n: online)
        fe.radar.tick()
        g = next(g for g in fe.lib.games(fe.lib.systems[0]) if g["Name"] == "sf2ce")
        radar = fe.radar_in_game(g)
        fav = {"t": "party", "op": "favourite", "party": "p1", "game": "mame:kof98", "ft": None,
               "host": {"nick": "MANGO", "tag": "a7k2"}}
        call = {"t": "party", "op": "invite", "party": "p2", "game": "mame:sf2ce", "ft": None, "max": 2,
                "places": "1/2", "host": {"nick": "KIWI", "tag": "0f3d"}}
        online.inbox = [fav]
        fe.radar_game_tick(radar)
        online.inbox = [call]                           # the call takes the favourite's place
        fe.radar_game_tick(radar)
        state = read_json(os.path.join(run, onlinebar.STATE))
        self.assertEqual((state["head"], state["nick"]), ("WANTS TO PLAY WITH YOU", "KIWI"))
        fe.radar_start_held = time.monotonic() - onlinebar.HOLD_SECONDS
        self.assertTrue(fe.radar_game_tick(radar))
        self.assertIn(("send", {"t": "party", "op": "accept", "party": "p2"}), online.sent)
        self.assertEqual(fe.radar.take_joined()["party"], "p2")
        self.assertEqual(fe.radar.queue[0][0]["party"], "p1")    # the favourite still waits its turn
        fe.radar_game_end(radar)
        fe.radar.stop()

    def test_in_a_party_or_a_duel_no_notice_comes(self):
        # Os avisos de antes saem ao entrar na party (nao voltam depois dela) e
        # nenhum novo entra enquanto se esta nela, nem entrando.
        mm = self.with_parties(self.make())
        now = time.monotonic()
        fav = {"t": "party", "op": "favourite", "party": "p7", "game": "mame:sf2ce", "ft": None,
               "host": {"nick": "MANGO", "tag": "a7k2"}, "places": "1/4", "max": 4}
        mm.on_favourite(fav, now)
        self.assertEqual(len(mm.fav_notices), 1)
        self.card_on(mm, "mame:xmen")
        mm.card["sel"] = [t["kind"] for t in mm.card["tiles"]].index("party")
        mm.act("b1")
        self.assertIsNotNone(mm.pending)
        self.assertEqual((mm.fav_notices, mm.fav_notice), ([], None))
        mm.on_favourite(dict(fav, party="p8"), now)
        mm.on_duel_msg({"t": "duel", "op": "fist", "game": "mame:sf2ce", "ft": 3,
                        "from": {"id": 42, "nick": "OTTER", "tag": "b52c"}}, now)
        self.assertEqual(mm.fav_notices, [])
        mm.leave_party()
        mm.on_favourite(dict(fav, party="p9"), now)
        self.assertEqual([n["party"] for n, _ in mm.fav_notices], ["p9"])

    def test_the_radar_opens_it_straight_into_the_party(self):
        # O radar do frontend (START segurado no aviso) abre o Matchmaker com
        # --join: conectado, direto para a party do aviso, sem os guias.
        notice = {"party": "p9", "game": "mame:xmen", "places": "1/4", "max": 4,
                  "host": {"nick": "MANGO", "tag": "a7k2"}}
        self.assertEqual(self.prog.parse_join(json.dumps(notice)), notice)
        for bad in (None, "", "not json", "[]", json.dumps({"party": "p9"}), json.dumps({"party": "p9", "game": "x"}),
                    json.dumps({"party": 9, "game": "mame:xmen"})):
            self.assertIsNone(self.prog.parse_join(bad), bad)
        self.with_parties(self.make())              # (o felink com o perfil de party falso)
        self.online = self.shots.FakeOnline()
        mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x", join=json.dumps(notice)),
                                  library=self.shots.fake_library(None), online=self.online,
                                  check=lambda: "ok", netplay_core=lambda k: k == "retroarch/fbneo", nick="FLIPEROS")
        self.assertIsNone(mm.overlay)
        self.assertEqual((mm.pending or {}).get("op"), "join")
        self.assertIn(("send", {"t": "party", "op": "join", "party": "p9"}), self.online.sent)
        self.assertIsNone(mm.join_first)
        # Com a conexao ainda subindo, o pedido espera: mandado antes, o
        # feonline o perdia e a party acabava em NO ANSWER FROM THE SERVER.
        slow = self.shots.FakeOnline()
        slow.state["status"] = "connecting"
        mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x", join=json.dumps(notice)),
                                  library=self.shots.fake_library(None), online=slow,
                                  check=lambda: "ok", netplay_core=lambda k: k == "retroarch/fbneo", nick="FLIPEROS")
        self.assertIsNone(mm.pending)
        self.assertNotIn(("send", {"t": "party", "op": "join", "party": "p9"}), slow.sent)
        # Vindo do frontend: a trilha calada desde o primeiro quadro (nem um trecho).
        self.assertTrue(mm.music.quiet)
        self.assertIsNone(mm.music.tick())
        mm.tick_rest(time.monotonic())
        self.assertIsNone(mm.pending)
        slow.state["status"] = "online"
        mm.refresh()
        mm.tick_rest(time.monotonic())
        self.assertEqual((mm.pending or {}).get("op"), "join")
        self.assertIn(("send", {"t": "party", "op": "join", "party": "p9"}), slow.sent)
        # A marca de Matchmaker aberto (o radar para): escrita e apagada.
        run = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, run)
        import onlinebar
        self.assertFalse(onlinebar.matchmaker_running(run))
        onlinebar.mark_matchmaker(True, run)
        self.assertTrue(onlinebar.matchmaker_running(run))
        onlinebar.mark_matchmaker(False, run)
        self.assertFalse(onlinebar.matchmaker_running(run))

    def test_the_host_plays_its_game_while_it_waits(self):
        # Alone in its party's room, the host plays the game (no network) and
        # the OSD shows the wait (the state file); someone arriving closes the
        # game and the room is back. Once per party.
        run = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, run)
        os.environ["XDG_RUNTIME_DIR"] = run
        import onlinebar
        mm = self.with_parties(self.make())
        self.card_on(mm, "mame:xmen")
        mm.card["sel"] = [t["kind"] for t in mm.card["tiles"]].index("party")
        mm.act("b1")
        mm.pending = None
        mm.party = self.shots.FakeParty("10.207.3.1", [], self.shots.lobby_of(["10.207.3.1"], role="host"),
                                        role="host")
        mm.solo_on = True
        self.assertTrue(mm.solo_ready())
        # A RetroArch party (late) opens its own game at once: no waiting game first.
        mm.party.game["profile"]["late"] = True
        self.assertFalse(mm.solo_ready())
        del mm.party.game["profile"]["late"]
        polls, states = [], []

        def outside(argv, should_stop=None):
            states.append(read_json(os.path.join(run, onlinebar.STATE)))
            polls.append(should_stop())
            mm.party.peers = [dict(self.shots.XMEN_PEERS[0])]      # someone arrives
            polls.append(should_stop())
        mm.run_outside = outside
        mm.tick(time.monotonic())
        self.assertEqual(polls, [False, True])
        self.assertEqual((states[0]["kind"], states[0]["places"]), ("wait", "1/4"))
        self.assertFalse(os.path.exists(os.path.join(run, onlinebar.STATE)))
        self.assertIsNone(mm.solo)
        mm.party.peers = []
        self.assertTrue(mm.solo_ready())                             # alone again: the game opens again
        # The host closes the waiting game (its exit shortcut), nobody came:
        # the party closes, no waiting room; opened by the frontend, it goes back.
        mm.from_frontend = True
        mm.run_outside = lambda argv, should_stop=None: should_stop()
        mm.tick(time.monotonic())
        self.assertIsNone(mm.party)
        self.assertNotEqual(mm.screen, "room")
        self.assertIsNotNone(mm.quit_at)
        mm.quit_at = time.monotonic() - 1
        mm.tick(time.monotonic())
        self.assertEqual(mm.act("go"), "quit")

    def test_the_party_game_closes_when_the_party_ends_on_the_other_side(self):
        # In the party's game the server is still read: the host dropping (the
        # party closed) closes the game here, and the reason shows on the way back.
        mm = self.with_parties(self.make())
        mm.party_row = {"id": "mame:sf2ce", "game": mm.page_ids()["mame:sf2ce"], "have": True}
        p = self.shots.FakeParty("10.207.3.2", [], self.shots.lobby_of(["10.207.3.1", "10.207.3.2"]),
                                 stage="playing")

        def handle(msg):
            if msg.get("op") == "closed":
                p.stage, p.message = "closed", "THE PARTY IS OVER"
        p.handle = handle
        p.command = lambda base: list(base)
        mm.party = p
        polls, warned = [], []
        mm.warn = lambda text, *a: warned.append(text)

        def outside(argv, should_stop=None):
            polls.append(should_stop())
            self.online.inbox = [{"t": "party", "op": "closed", "party": "p1"}]
            polls.append(should_stop())
        mm.run_outside = outside
        mm.launch_party()
        self.assertEqual(polls, [False, True])
        self.assertTrue(p.left)
        self.assertIsNone(mm.party)
        self.assertEqual(warned, ["THE PARTY IS OVER"])

    def test_a_favourites_party_shows_in_the_waiting_game_and_start_switches(self):
        # In the waiting game, a party in a favourite comes on the OSD instead
        # of the wait; START held leaves this party and joins that one.
        run = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, run)
        os.environ["XDG_RUNTIME_DIR"] = run
        import onlinebar
        mm = self.with_parties(self.make())
        self.card_on(mm, "mame:xmen")
        mm.card["sel"] = [t["kind"] for t in mm.card["tiles"]].index("party")
        mm.act("b1")
        mm.pending = None
        mm.party = self.shots.FakeParty("10.207.3.1", [], self.shots.lobby_of(["10.207.3.1"], role="host"),
                                        role="host")
        mm.solo_on = True
        fav = {"t": "party", "op": "favourite", "party": "p7", "game": "mame:sf2ce", "ft": None,
               "host": {"nick": "MANGO", "tag": "a7k2"}, "places": "1/4", "max": 4}
        mm.watch_start = lambda: None
        states = []

        def outside(argv, should_stop=None):
            self.online.inbox = [fav]
            self.assertFalse(should_stop())
            states.append(read_json(os.path.join(run, onlinebar.STATE)))
            mm.solo_held = time.monotonic() - onlinebar.HOLD_SECONDS
            self.assertTrue(should_stop())
        mm.run_outside = outside
        mm.tick(time.monotonic())
        self.assertEqual((states[0]["kind"], states[0]["head"]), ("join", "PARTY IN A FAVOURITE"))
        self.assertEqual((mm.pending or {}).get("op"), "join")
        self.assertIn(("send", {"t": "party", "op": "join", "party": "p7"}), self.online.sent)

    def test_host_looks_for_an_open_party_then_opens_its_own(self):
        # --host (the frontend's ONLINE): connected, it looks at the game's
        # room; an open party in the same mode is joined, none opens one.
        self.with_parties(self.make())
        for rooms, op in ((True, "join"), (False, "open")):
            self.online = self.shots.FakeOnline()
            mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x", host="mame:sf2ce", ft=None),
                                      library=self.shots.fake_library(None), online=self.online,
                                      check=lambda: "ok", netplay_core=lambda k: k == "retroarch/fbneo",
                                      nick="FLIPEROS")
            self.assertIsNone(mm.overlay)
            self.assertTrue(mm.from_frontend)
            self.assertIsNotNone(mm.host_look)
            if not rooms:
                self.online.state["rooms"] = {}
                mm.host_look["until"] = 0
            mm.refresh()
            mm.host_tick(time.monotonic())
            self.assertIsNone(mm.host_look)
            self.assertEqual((mm.pending or {}).get("op"), op, rooms)
        # A duel in FT 7 does not join a party (no FT): it opens its duel.
        self.online = self.shots.FakeOnline()
        mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x", host="mame:sf2ce", ft=7),
                                  library=self.shots.fake_library(None), online=self.online,
                                  check=lambda: "ok", netplay_core=lambda k: k == "retroarch/fbneo", nick="FLIPEROS")
        mm.ft_ok = lambda g: True
        mm.host_look = None
        mm.start_host("mame:sf2ce", 7)
        mm.refresh()
        mm.host_look["until"] = 0
        mm.host_tick(time.monotonic())
        self.assertEqual(mm.pending["game"]["ft"], 7)
        self.assertEqual(mm.straight["ft"], 7)               # no room: the DUEL! screen
        # A game with no online party here: the notice and back to the frontend.
        mm.pending = None
        mm.start_host("mame:nothere", None)
        self.assertIsNotNone(mm.quit_at)

    def test_inside_the_frontend_it_stays_warm_and_each_entry_starts_clean(self):
        # The frontend runs the Matchmaker in its own process (host=): one
        # Matchmaker for the whole session; each ONLINE or notice is a reenter,
        # with nothing left of the last entry and the scrape left to the frontend.
        self.with_parties(self.make())
        mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x", host="mame:sf2ce", ft=None),
                                  library=self.shots.fake_library(None), online=self.online,
                                  check=lambda: "ok", netplay_core=lambda k: k == "retroarch/fbneo",
                                  nick="FLIPEROS", host=object())
        self.assertTrue(mm.hosted)
        self.assertTrue(mm.harvest.paused)
        mm.straight, mm.played, mm.quit_at, mm.message = {"since": 0, "ft": None}, True, 5.0, ("X", 9)
        mm.duel, mm.fists_out, mm.cursor = {"since": 0}, {"k": 1}, 4
        lib = mm.lib
        mm.leave_all()
        mm.ft_ok = lambda g: True
        mm.reenter(types.SimpleNamespace(shot="x", join=None, game=None, host="mame:sf2ce", ft=3))
        self.assertIs(mm.lib, lib)                           # the lists already read stay
        self.assertEqual(mm.host_ft, 3)
        self.assertEqual((mm.host_look or {}).get("ft"), 3)  # (connected: looking at the room of the game)
        self.assertTrue(mm.from_frontend)
        self.assertEqual((mm.straight, mm.played, mm.quit_at, mm.message, mm.duel, mm.fists_out),
                         (None, False, None, None, None, {}))
        self.assertEqual(mm.rows[mm.cursor][0]["Name"], "sf2ce")       # on the game, not where it was
        self.assertIsNone(mm.overlay)
        self.assertTrue(mm.harvest.paused)                  # (step_in opens the rest, not the scrape)
        self.assertEqual(mm.screen, "home")                  # (shot: the check runs at once)
        self.assertIsNotNone(mm.window)

    def test_from_the_frontend_the_big_screen_comes_first_and_the_list_never(self):
        # The ONLINE tile (or a notice): from the first frame (loading, connecting,
        # looking for a party) the DUEL!/PARTY! screen with YOU and a status line,
        # never the list; the gloves go on when the party opens (not again from
        # the start), and the game of the wait opens only after they touched.
        self.with_parties(self.make())
        drawn = []
        mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x", host="mame:sf2ce", ft=5),
                                  library=self.shots.fake_library(None), online=self.online,
                                  check=lambda: "ok", netplay_core=lambda k: k == "retroarch/fbneo",
                                  nick="FLIPEROS", host=object())
        self.assertEqual(mm.go_seen["gid"], "mame:sf2ce")
        self.assertTrue(mm.early())                          # (home, looking: still the big screen)
        mm.ft_ok = lambda g: True
        self.assertIn(mm.early_status(), ("LOOKING FOR AN OPPONENT...", "LOOKING FOR A PARTY..."))
        real = mm.view.draw
        mm.view.draw = lambda *a: drawn.append("list")
        try:
            mm.draw(mm.go_seen["since"] + 1.0)
        finally:
            mm.view.draw = real
        self.assertEqual(drawn, [])                          # nothing of the list
        since = mm.go_seen["since"]
        mm.host_look["until"] = 0
        mm.refresh()
        mm.host_tick(time.monotonic())
        self.assertIsNotNone(mm.straight)
        self.assertEqual(mm.straight["since"], since)        # the gloves go on
        # The party is open and nobody came: the game of the wait waits for the intro.
        mm.solo_on, mm.screen, mm.pending = True, "room", None
        mm.party = self.shots.FakeParty("10.207.3.1", [], self.shots.lobby_of(["10.207.3.1"], role="host"),
                                        role="host")
        mm.hosting = lambda: True
        mm.party_row = {"id": "mame:sf2ce", "game": mm.page_ids()["mame:sf2ce"], "have": True}
        mm.straight["since"] = time.monotonic()
        self.assertFalse(mm.solo_ready())
        mm.straight["since"] = time.monotonic() - self.prog.GO_INTRO
        self.assertTrue(mm.solo_ready())
        # B2 on the big screen before the room: back to the frontend.
        mm2 = self.prog.Matchmaker(types.SimpleNamespace(shot="x", host="mame:sf2ce", ft=None),
                                   library=self.shots.fake_library(None), online=self.shots.FakeOnline(),
                                   check=lambda: "ok", netplay_core=lambda k: False, nick="FLIPEROS")
        self.assertTrue(mm2.early())
        mm2.act("b2")
        self.assertIsNotNone(mm2.quit_at)
        self.assertIsNone(mm2.overlay)

    def test_the_big_screen_draws_while_the_lists_are_still_read(self):
        # The first entry from the frontend: the Matchmaker's lists are being
        # read (no cats, no lib yet) and the big screen is already up, with
        # the game's name from the frontend's list.
        mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x", host="mame:sf2ce", ft=5),
                                  library=self.shots.fake_library(None), online=self.shots.FakeOnline(),
                                  check=lambda: "ok", netplay_core=lambda k: False, nick="FLIPEROS",
                                  host=types.SimpleNamespace(game_title=lambda gid: "STREET FIGHTER II'"))
        del mm.cats
        lib, mm.lib = mm.lib, None
        try:
            self.assertEqual(mm.game_title("mame:sf2ce"), "STREET FIGHTER II'")
            mm.screen = "loading"
            mm.mmv.draw_early(mm, mm.back, mm.go_seen["since"] + 2.0)
        finally:
            mm.lib = lib

    def test_leave_all_lets_go_of_its_own_connection(self):
        # Its own Online (not a test's): stopped and dropped, the next entry opens another.
        mm = self.prog.Matchmaker(types.SimpleNamespace(shot="x"), library=self.shots.fake_library(None),
                                  online=self.shots.FakeOnline(), check=lambda: "ok", nick="FLIPEROS")
        mm.online_given = False
        stopped = []
        mm.online = types.SimpleNamespace(stop=lambda: stopped.append(1))
        mm.leave_all()
        self.assertEqual((stopped, mm.online), ([1], None))

    def test_the_frontend_runs_it_in_its_own_process(self):
        # Frontend.run_matchmaker: the first ONLINE builds the Matchmaker with
        # host=, the next ones reenter it; an error in it does not close the
        # frontend (the next one is built again) and the screen always comes back.
        fe_mod = self.load_frontend()
        made, calls = [], []

        class FakeMM:
            def __init__(self, args, host=None):
                made.append((args.host, host))
                self.fail = False

            def reenter(self, args):
                calls.append(("reenter", args.host))

            def run(self):
                calls.append("run")
                if made[-1][0] == "mame:boom":
                    raise RuntimeError("boom")

            def step_out(self):
                calls.append("mm out")

        module = types.SimpleNamespace(Matchmaker=FakeMM, parser=self.prog.parser)
        fe = types.SimpleNamespace(pg=types.SimpleNamespace(display=types.SimpleNamespace(quit=lambda: None),
                                                            mixer=types.SimpleNamespace(quit=lambda: None)))
        fe.remember = lambda: None
        fe.step_out = lambda: calls.append("fe out")
        fe.step_in = lambda: calls.append("fe in")
        fe.category = lambda: {"name": "MAME"}
        fe.marquee_logo = lambda *a: None
        said = []
        fe.say = lambda text, *a: said.append(text)
        old = fe_mod.matchmaker_module
        fe_mod.matchmaker_module = lambda: module
        try:
            run = fe_mod.Frontend.run_matchmaker
            run(fe, ["--host", "mame:sf2ce"])
            run(fe, ["--host", "mame:xmen", "--ft", "3"])
            self.assertEqual(made, [("mame:sf2ce", fe)])
            self.assertEqual(calls, ["fe out", "run", "mm out", "fe in",
                                     "fe out", ("reenter", "mame:xmen"), "run", "mm out", "fe in"])
            fe.mm_warm = None
            run(fe, ["--host", "mame:boom"])
            self.assertIsNone(fe.mm_warm)
            self.assertEqual(calls[-1], "fe in")
            self.assertEqual(said, ["THE MATCHMAKER CLOSED WITH AN ERROR"])
        finally:
            fe_mod.matchmaker_module = old

    def test_the_launcher_opens_the_frontend_in_matchmaker_mode(self):
        fe_mod = self.load_frontend()
        got = []
        old, argv = fe_mod.matchmaker_module, sys.argv
        fe_mod.matchmaker_module = lambda: types.SimpleNamespace(main=lambda a: got.append(a) or 0)
        sys.argv = ["fliperos-frontend", "--matchmaker", "--host", "mame:sf2ce"]
        try:
            self.assertEqual(fe_mod.main(), 0)
        finally:
            fe_mod.matchmaker_module, sys.argv = old, argv
        self.assertEqual(got, [["--host", "mame:sf2ce"]])
        conf = open(os.path.join(ROOT, "config", "fliperos-sessions.conf"), encoding="utf-8").read()
        self.assertIn("\nmatchmaker|kms|/usr/local/lib/fliperos-setup/gui/fliperos-frontend||", conf)
        session = open(os.path.join(ROOT, "config", "fliperos-session"), encoding="utf-8").read()
        self.assertIn("fliperos | physical | matchmaker)", session)
        self.assertIn("[[ $_name == matchmaker ]] && program+=(--matchmaker)", session)

    def load_frontend(self):
        """The frontend module the Matchmaker itself uses (one copy per process)."""
        self.assertIs(sys.modules["fliperos_frontend"], self.prog.fefront)
        return self.prog.fefront

    def test_the_start_line_fills_from_the_time_start_went_down(self):
        # The OSD draws the line by the time START went down (held), at each
        # frame: smooth, not in the steps of the game loop.
        import onlinebar
        spec = onlinebar.join_state("p1", True, "MANGO", "a7k2", "SF2", 0.0, since=100.0, held=1000.0)
        self.assertEqual(onlinebar.fill_of(spec, 1000.0), 0.0)
        self.assertAlmostEqual(onlinebar.fill_of(spec, 1000.0 + onlinebar.HOLD_SECONDS / 2), 0.5)
        self.assertEqual(onlinebar.fill_of(spec, 1000.0 + 2 * onlinebar.HOLD_SECONDS), 1.0)
        self.assertEqual(onlinebar.fill_of(dict(spec, held=None, fill=0.25)), 0.25)
        import feradar
        radar = feradar.Radar.__new__(feradar.Radar)
        radar.notice = {"msg": {"party": "p1", "game": "mame:sf2ce", "host": {"nick": "MANGO", "tag": "a7k2"}},
                        "since": 0.0, "fill": 0.0, "wall": 1.0}
        radar.joined = None
        before = time.time()
        radar.hold(1.0)
        held = radar.spec()["held"]
        self.assertTrue(before - 1.0 - 0.1 <= held <= time.time() - 1.0 + 0.1)
        radar.hold(None)
        self.assertIsNone(radar.spec()["held"])

    def test_the_game_lists_open_from_the_cache_and_are_checked_after(self):
        # The first read of each system comes from the list saved last time
        # (no folder, no stats); the disk is checked in the background and a
        # change comes in by the generation. A changed folder reads the disk.
        import fedata
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        system = {"key": "mame", "folder": folder, "name": "MAME", "args": "", "arcade": False}
        rows = [{"Name": "sf2ce", "Title": "SF2"}]
        favs = set()
        calls = []

        def games(s, f):                                 # (the favourites marked, as web.games does)
            calls.append(s["key"])
            return [dict(r, Favourite="1") if (s["key"], r["Name"]) in f else dict(r) for r in rows]
        for mod, name, value in ((fedata, "cached", lambda name, fresh: ""),
                                 (fedata, "parse_systems", lambda text: [system]),
                                 (fedata, "CHECK_WAIT", 0.0), (fedata, "PRELOAD_REST", 0.0),
                                 (fedata.web, "parse_filters", lambda text: []),
                                 (fedata.web, "games", games),
                                 (fedata.web, "favourite_set", lambda systems: set(favs))):
            self.addCleanup(setattr, mod, name, getattr(mod, name))
            setattr(mod, name, value)
        lib = fedata.Library()
        self.assertEqual([g["Name"] for g in lib.games(system)], ["sf2ce"])
        self.assertEqual(calls, ["mame"])
        rows.append({"Name": "xmen", "Title": "X-MEN"})
        favs.add(("mame", "sf2ce"))
        lib = fedata.Library()
        first = lib.games(system)                        # the saved list, at once
        self.assertEqual([(g["Name"], g.get("Favourite")) for g in first], [("sf2ce", "1")])
        self.assertIs(first[0]["_system"], system)
        for _ in range(100):                             # checked after: the new list, generation up
            if lib.generation and not lib.checker:       # (and saved: the check is over)
                break
            time.sleep(0.02)
        self.assertEqual(lib.generation, 1)
        self.assertEqual([g["Name"] for g in lib.games(system)], ["sf2ce", "xmen"])
        self.assertEqual(calls, ["mame", "mame"])
        lib = fedata.Library()                           # the list saved by the check: nothing new
        self.assertEqual(len(lib.games(system)), 2)
        time.sleep(0.2)
        self.assertEqual(lib.generation, 0)
        stamp = os.stat(folder).st_mtime + 10            # a game put in the folder: the disk, now
        os.utime(folder, (stamp, stamp))
        rows.append({"Name": "kof98", "Title": "KOF 98"})
        lib = fedata.Library()
        n = len(calls)
        self.assertEqual(len(lib.games(system)), 3)
        self.assertEqual(len(calls), n + 1)

    def test_a_notice_goes_straight_to_the_duel_screen_and_the_knock_is_one_notice(self):
        # By a notice (or the frontend's ONLINE) there is no room: the big
        # DUEL! screen until the game opens; a host that approves shows only
        # who has to accept, with the time left.
        mm = self.with_parties(self.make())
        note = dict(self.shots.favourite_note("p8", "mame:sf2ce", "MANGO", "a7k2", "1/2", 2), ft=5)
        mm.notice_join(note)
        self.assertEqual((mm.screen, mm.straight["ft"]), ("room", 5))
        drawn = []
        real = mm.mmv.versus
        self.addCleanup(setattr, mm.mmv, "versus", real)
        mm.mmv.versus = lambda *a, **k: (drawn.append(a[3:7]), real(*a, **k))
        mm.draw(time.monotonic())
        title, left, right, gid = drawn[-1]
        self.assertEqual((title, left.get("nick"), right, gid), ("DUEL!", "MANGO", {"you": True}, "mame:sf2ce"))
        mm.pending["waiting"] = {"id": 9, "nick": "MANGO", "tag": "a7k2"}
        self.assertAlmostEqual(mm.room_view()["knock"], 1.0, places=1)
        mm.pending["at"] -= self.prog.KNOCK_WAIT / 2
        self.assertAlmostEqual(mm.room_view()["knock"], 0.5, places=1)
        drawn.clear()
        mm.draw(time.monotonic())
        self.assertEqual(drawn, [])                          # the waiting notice, not the duel screen
        mm.leave_party()
        self.assertIsNone(mm.straight)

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
            # (o fundo, as linhas de impacto, se mexe: so o numero conta)
            bg = {tuple(v.IMPACT_COLOR)[:3], tuple(v.T.SPACE)[:3]}
            px = [tuple(mm.back.get_at((x, y)))[:3] for x in range(130, 190, 3)
                  for y in range(v.COUNT_Y, v.COUNT_Y + 56, 3)]
            return [None if c in bg else c for c in px]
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

    def test_no_default_argument_holds_a_subprocess_function(self):
        # popen=subprocess.Popen num def fica com o Popen da hora do import: um
        # teste que o troca (o guard_programs do mm-walk) deixava o mmplay.run
        # sem abrir jogo nenhum nas suites seguintes. O padrao e None.
        import ast
        gui = os.path.join(ROOT, "fliperos-setup", "gui")
        found = []
        for name in sorted(os.listdir(gui)):
            path = os.path.join(gui, name)
            if not os.path.isfile(path):
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                code = f.read()
            if not (name.endswith(".py") or code.startswith("#!/usr/bin/env python3")):
                continue
            for node in ast.walk(ast.parse(code)):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                    for d in node.args.defaults + [d for d in node.args.kw_defaults if d is not None]:
                        if (isinstance(d, ast.Attribute) and isinstance(d.value, ast.Name)
                                and d.value.id == "subprocess" and d.attr in ("Popen", "run", "call",
                                                                             "check_output", "check_call")):
                            found.append("%s:%d" % (name, d.lineno))
        self.assertEqual(found, [])

    def test_the_game_runs_with_the_exit_shortcut_of_the_frontend(self):
        import mmplay
        # The power button closes a game the Matchmaker opened (the party's or
        # the wait's, through mmplay), as in the frontend: its PID goes to the
        # FLIPEROS_POWERKEY file while it runs ("hold" with the button off in
        # games), and the file goes away when it closes.
        with tempfile.TemporaryDirectory() as tmp:
            mark, seen = os.path.join(tmp, "mm.game"), os.path.join(tmp, "seen")
            saved = os.environ.get("FLIPEROS_POWERKEY")
            os.environ["FLIPEROS_POWERKEY"] = "games:" + mark
            try:
                for cfg, want in (({}, r"^\d+\n$"), ({"power_exit": False}, r"^hold\n$")):
                    self.assertTrue(mmplay.run(["sh", "-c", "cat %s > %s" % (mark, seen)], cfg, lambda c: True,
                                               tool="/nonexistent"))
                    with open(seen) as f:
                        self.assertRegex(f.read(), want)
                    self.assertFalse(os.path.exists(mark))
            finally:
                if saved is None:
                    os.environ.pop("FLIPEROS_POWERKEY", None)
                else:
                    os.environ["FLIPEROS_POWERKEY"] = saved
        args = mmplay.hotkey_args({}, ["/opt/fliperos/bin/fliperos-kms-run", "groovymame", "sf2ce"],
                                  lambda c: True)
        self.assertEqual(args[:4], ["--combo", "coin+start", "--hold", "1.0"])
        self.assertIn("groovymame", args)
        self.assertEqual(mmplay.hotkey_args({"shortcuts": True, "exit_combo": []}, ["x"], lambda c: True), [])
        mm = self.make()
        self.assertEqual(mm.settings()["exit_combo"], ["coin", "start"])     # the frontend's, to mmplay


if __name__ == "__main__":
    unittest.main()
