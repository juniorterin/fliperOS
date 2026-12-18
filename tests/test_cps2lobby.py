#!/usr/bin/env python3
"""Testes do gui/cps2lobby.py: o lobby publico do CPS-2 Recomp (as partidas de
quem joga fora do FliperOS) no Matchmaker. Sem rede: o servico e uma funcao.

    docker run --rm -v "$(pwd -W):/w" -w /w fliperos-tests python3 tests/test_cps2lobby.py
"""
import importlib.util
import os
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fliperos-setup" / "gui"))

import cps2lobby  # noqa: E402


class Service:
    """O servico do autor de mentira: {protocolo: [partidas]} e o que foi perguntado."""

    def __init__(self, by_protocol):
        self.by_protocol, self.asked = by_protocol, []

    def __call__(self, url):
        self.asked.append(url)
        p = int(url.rsplit("=", 1)[1])
        return {"matches": self.by_protocol.get(p, [])}


def match(game, version, code, name, **kw):
    return dict({"game": game, "title": game, "version": version, "code": code, "name": name, "waiting": 3,
                 "watching": False}, **kw)


class LobbyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        app = os.path.join(self.tmp, "app")
        folder = os.path.join(app, "CPS2Recomp")
        os.makedirs(folder)
        launcher = os.path.join(folder, "cps2recomp-launcher")
        Path(launcher).write_text("#!/bin/sh\n")
        os.chmod(launcher, 0o755)
        Path(folder, "SOURCE.txt").write_text("https://github.com/tmcleroy/cps2recomp/tree/v2.7.0\n")
        # sfa3 le o sfa3u (e o pai sfa3, num acervo merged); mvsc le o mvsc; xmvsf o xmvsf.
        Path(app, "sets.tsv").write_text("# 2.7.0 1\nsfa3u\tsfa3\nmvsc\tmvsc\nxmvsf\txmvsf\nsfa3\tsfa3\tparent\n")
        self.roms = os.path.join(self.tmp, "roms")
        os.makedirs(self.roms)
        for name in ("sfa3u.zip", "MVSC.7z", "_info.txt", "notaset.zip"):
            Path(self.roms, name).write_text("")
        self.service = Service({30: [match("sfa3", "2.7.0", "AB12CD", "Kiwi"),
                                     match("sfa3", "2.6.0", "OLD111", "Older"),             # mais velha: some
                                     match("sfa3", "2.7.0", "BIGB01", "BIGBLUE"),           # um FliperOS
                                     match("mvsc", "2.7.0", "WATCH1", "Tv", watching=True),  # so para assistir
                                     match("xmvsf", "2.7.0", "NOROM1", "Lynx")],
                                31: [match("sfa3", "2.8.0", "NEW222", "Otter")],
                                29: [match("sfa3", "2.5.0", "PROTO9", "Gone")]})
        self.lobby = cps2lobby.Lobby(fetch=self.service, protocol=lambda: 30, app=app, roms=self.roms,
                                     clock=lambda: 100.0)
        self.lobby.load_local()
        self.lobby.poll()

    def test_only_this_protocol_and_the_newer_ones_are_asked(self):
        protocols = [int(u.rsplit("=", 1)[1]) for u in self.service.asked]
        self.assertEqual(protocols, [30, 31, 32, 33])
        self.assertTrue(all(u.startswith(cps2lobby.SERVICE + "/v1/lobby?protocol=") for u in self.service.asked))

    def test_each_match_gets_its_state_in_the_lobby_of_its_game(self):
        rows = self.lobby.players("cps2recomp:sfa3u", hide=["BIGBLUE"])
        self.assertEqual([(p["nick"], p["status"], p["code"]) for p in rows],
                         [("KIWI", "ok", "AB12CD"), ("OTTER", "update", "NEW222")])
        self.assertTrue(all(p["outside"] and p["state"] == "outside" for p in rows))
        self.assertEqual(rows[1]["version"], "2.8.0")
        # Sem o set aqui: aparece, apagada; so para assistir: nao.
        self.assertEqual([(p["nick"], p["status"]) for p in self.lobby.players("cps2recomp:xmvsf")],
                         [("LYNX", "norom")])
        self.assertEqual(self.lobby.players("cps2recomp:mvsc"), [])
        self.assertEqual(self.lobby.players("mame:sfa3u"), [])

    def test_the_counts_go_to_the_set_of_this_cabinet(self):
        # (o BIGBLUE conta aqui: o Matchmaker fica com o maior entre isto e o servidor dele)
        self.assertEqual(self.lobby.counts(), {"cps2recomp:sfa3u": 3, "cps2recomp:xmvsf": 1})

    def test_a_poll_with_nothing_new_keeps_the_serial(self):
        serial = self.lobby.serial
        self.lobby.poll()
        self.assertEqual(self.lobby.serial, serial)
        self.service.by_protocol[30] = []
        self.lobby.poll()
        self.assertEqual(self.lobby.serial, serial + 1)

    def test_without_cps2_recomp_or_its_protocol_nothing_is_asked(self):
        service = Service({30: [match("sfa3", "2.7.0", "AB12CD", "Kiwi")]})
        lobby = cps2lobby.Lobby(fetch=service, protocol=lambda: None, app=os.path.join(self.tmp, "none"),
                                roms=self.roms)
        lobby.load_local()
        lobby.poll()
        self.assertEqual((service.asked, lobby.matches), ([], []))

    def test_a_bad_code_from_the_service_is_left_out(self):
        self.service.by_protocol = {30: [match("sfa3", "2.7.0", "$(rm -rf)", "X"), {"code": 5}, "junk"]}
        self.lobby.poll()
        self.assertEqual(self.lobby.matches, [])

    def test_the_rows_and_the_join_arguments(self):
        players = self.lobby.players("cps2recomp:sfa3u")
        rows = cps2lobby.rows(players)
        self.assertEqual((rows[0]["kind"], rows[0]["name"], rows[0]["count"]), ("group", "OUTSIDE FLIPEROS", 3))
        self.assertEqual([r["player"]["nick"] for r in rows[1:]], ["BIGBLUE", "KIWI", "OTTER"])
        self.assertTrue(rows[-1]["last"])
        self.assertEqual(cps2lobby.rows(players, opened=False)[1:], [])
        self.assertEqual(cps2lobby.rows([]), [])
        self.assertEqual(cps2lobby.join_args("AB12CD", "BIG; BLUE"), ["--join", "AB12CD", "--net-name", "BIG BLUE"])
        self.assertEqual(cps2lobby.join_args("AB12CD"), ["--join", "AB12CD"])

    def test_it_asks_only_when_wanted_and_every_few_seconds(self):
        now = [0.0]
        service = Service({})
        lobby = cps2lobby.Lobby(fetch=service, protocol=lambda: 30, app=self.lobby.app, roms=self.roms,
                                clock=lambda: now[0])
        lobby.poll = lambda: setattr(lobby, "busy", False) or service.asked.append("x")

        class Now:                  # (a thread do poll, na hora)
            def __init__(self, target, daemon=None):
                self.target = target

            def start(self):
                self.target()
        saved = cps2lobby.threading.Thread
        cps2lobby.threading.Thread = Now
        self.addCleanup(setattr, cps2lobby.threading, "Thread", saved)
        lobby.tick()
        self.assertEqual(service.asked, [])
        lobby.want = True
        lobby.tick()
        lobby.tick()
        now[0] = cps2lobby.EVERY - 0.1
        lobby.tick()
        self.assertEqual(len(service.asked), 1)
        now[0] = cps2lobby.EVERY
        lobby.tick()
        self.assertEqual(len(service.asked), 2)


@unittest.skipUnless(importlib.util.find_spec("pygame"), "needs pygame (fliperos-guitest)")
class MatchmakerTests(unittest.TestCase):
    """O grupo OUTSIDE FliperOS no lobby de um jogo do Matchmaker (com a
    biblioteca e o online de mentira dos shots)."""

    @classmethod
    def setUpClass(cls):
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
        cls.home = tempfile.TemporaryDirectory()
        os.environ["HOME"] = os.environ["FLIPEROS_HOME"] = cls.home.name
        sys.path.insert(0, str(ROOT / "tools" / "matchmaker"))
        import shots
        cls.shots = shots
        cls.prog = shots.load_program()
        cls.prog.CONFIG = os.path.join(cls.home.name, "matchmaker.json")
        cls.prog.fefront.CONFIG = os.path.join(cls.home.name, "frontend.json")

    @classmethod
    def tearDownClass(cls):
        cls.home.cleanup()

    def lobby(self, players):
        mm, _ = self.shots.make_program(self.prog)
        saved = mm.fl.netplay_profile, mm.fl.local_players, mm.fl.cps2recomp_version
        self.addCleanup(lambda: (setattr(mm.fl, "netplay_profile", saved[0]), setattr(mm.fl, "local_players", saved[1]),
                                 setattr(mm.fl, "cps2recomp_version", saved[2])))
        mm.fl.netplay_profile = self.shots.fake_profile
        mm.fl.local_players = lambda *a: 1
        mm.overlay = None
        mm.screen = "home"
        g = mm.rows[self.shots.online_row(mm, "mame:sf2ce")][0]
        mm.open_lobby({"id": "mame:sf2ce", "game": g, "have": True})
        self.assertEqual(mm.screen, "lobby")
        mm.xlobby = self.shots.FakeOutside(players)
        mm.rebuild_mm()
        return mm

    def to(self, mm, nick):
        mm.mm_cursor = next(i for i, r in enumerate(mm.mm_rows) if r["kind"] == "player" and r["player"]["nick"] == nick)

    def test_join_match_opens_the_game_joining_by_the_code(self):
        mm = self.lobby([self.shots.outside_player("KIWI_BR", "ok", "AB12CD")])
        self.assertEqual([r["name"] for r in mm.mm_rows if r["kind"] == "group"][-1], "OUTSIDE FLIPEROS")
        played = []
        mm.run_outside = lambda argv, should_stop=None: played.append(argv)
        self.to(mm, "KIWI_BR")
        mm.act("b1")
        self.assertEqual(mm.ov["tiles"][0]["label"], "JOIN MATCH")
        mm.act("b1")
        self.assertEqual(len(played), 1)
        self.assertEqual(played[0][-4:], ["--join", "AB12CD", "--net-name", "BIGBLUE"])
        self.assertEqual(played[0][:-4], mm.lib.command(mm.lobby_game))

    def test_update_to_play_updates_then_joins_only_the_same_version(self):
        mm = self.lobby([self.shots.outside_player("RAVEN", "update", "NEW222", "2.8.0")])
        played = []
        mm.run_outside = lambda argv, should_stop=None: played.append(argv)
        self.to(mm, "RAVEN")
        mm.act("b1")
        mm.act("b1")
        self.assertEqual((mm.screen, mm.upd["title"], mm.upd["sub"]),
                         ("updating", "UPDATING CPS-2 RECOMP", "TO VERSION 2.8.0"))
        # A versao nova entrou: a partida abre.
        mm.fl.cps2recomp_version = lambda app=None: "2.8.0"
        mm.upd["rc"] = 0
        mm.tick(0.0)
        self.assertEqual((mm.screen, len(played)), ("lobby", 1))
        self.assertIn("NEW222", played[0])
        # O update falhou, ou o mais novo nao e o da partida: so o aviso.
        for rc, have, warn in ((1, "2.7.0", "COULD NOT UPDATE"), (0, "2.7.5", "CPS-2 RECOMP 2.7.5 IS THE NEWEST")):
            self.to(mm, "RAVEN")
            mm.act("b1")
            mm.act("b1")
            mm.fl.cps2recomp_version = lambda app=None, have=have: have
            mm.upd["rc"] = rc
            mm.tick(0.0)
            self.assertEqual((mm.screen, len(played)), ("lobby", 1))
            self.assertTrue(mm.message[0].startswith(warn), mm.message)

    def test_no_rom_only_warns_and_the_fliperos_cabinets_are_not_twice(self):
        mm = self.lobby([self.shots.outside_player("BISON", "norom", "NOROM1"),
                         self.shots.outside_player("MANGO", "ok", "MANGO1")])      # (MANGO e um FliperOS da sala)
        outside = [r["player"]["nick"] for r in mm.mm_rows if r["kind"] == "player" and r["player"].get("outside")]
        self.assertEqual(outside, ["BISON"])
        self.to(mm, "BISON")
        mm.act("b1")
        self.assertIsNone(mm.overlay)
        self.assertTrue(mm.message[0].startswith("NO ROM FOR THIS GAME"))

    def test_the_online_now_counts_take_the_larger_of_the_two(self):
        mm = self.lobby([])
        mm.snap["counts"] = {"cps2recomp:sfa3u": {"players": 2, "looking": 0}}
        mm.xlobby.counts = lambda: {"cps2recomp:sfa3u": 1, "cps2recomp:mvsc": 3}
        self.assertEqual(mm.all_counts(), {"cps2recomp:sfa3u": {"players": 2, "looking": 0},
                                           "cps2recomp:mvsc": {"players": 3, "looking": 0}})


if __name__ == "__main__":
    unittest.main()
