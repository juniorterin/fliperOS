"""Tests of a duel's result (phase 3): only what both cabinets say alike
counts (each fight in free play, each series that reached the FT otherwise),
and the rematch with the sides swapped; on their own and then on a real
server with WebSocket clients.

    docker run --rm -v "$PWD:/w" -w /w/server/matchmaker python:3.12-slim \\
        sh -c "pip install -q -r requirements.txt && python -m unittest discover -s tests -v"
"""
import asyncio
import json
import os
import secrets
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from websockets.asyncio.client import connect  # noqa: E402

from matchmaker import app, results  # noqa: E402
from matchmaker.duels import Duels  # noqa: E402
from matchmaker.hub import Hub, Player  # noqa: E402
from matchmaker.parties import Parties  # noqa: E402
from matchmaker.store import Store  # noqa: E402


class ResultRuleTests(unittest.TestCase):
    def test_both_reports_alike_from_the_start_is_what_counts(self):
        self.assertEqual(results.agreed([1, 2, 1, 1], [1, 2, 1]), [1, 2, 1])      # one left earlier
        self.assertEqual(results.agreed([1, 2, 2], [1, 1, 2]), [1])               # out of sync after the first
        self.assertEqual(results.agreed([], [1]), [])
        self.assertIsNone(results.clean_fights([1, 3]))
        self.assertIsNone(results.clean_fights([1, True]))
        self.assertIsNone(results.clean_fights("12"))
        self.assertIsNone(results.clean_fights([1] * (results.FIGHTS_MAX + 1)))
        self.assertEqual(results.clean_fights([2, 1]), [2, 1])

    def test_free_play_counts_each_fight_and_a_ft_each_series(self):
        self.assertEqual(results.matches_of([1, 2, 1], 0), [(1, 1, 0), (2, 0, 1), (1, 1, 0)])
        # FT3: 3-1 for P1, then 2-3 for P2; the third series, left halfway, is nothing.
        fights = [1, 2, 1, 1] + [2, 1, 2, 1, 2] + [1, 1]
        self.assertEqual(results.matches_of(fights, 3), [(1, 3, 1), (2, 2, 3)])
        self.assertEqual(results.matches_of([1, 1], 3), [])


def player(n, nick):
    return Player(n, nick, "000%d" % n, None)


class DuelCase(unittest.TestCase):
    # A RetroArch duel (no lockstep sums to bring); LockstepTests has the GroovyMAME ones.
    EMU = "fbneo"

    def setUp(self):
        self.t = [1000.0]
        self.hub = Hub()
        self.parties = Parties(self.hub)
        self.store = Store(":memory:", clock=lambda: self.t[0])
        self.a_id, _, _ = self.store.register("a" * 64, "MANGO", "10.0.0.1")
        self.b_id, _, _ = self.store.register("b" * 64, "KIWI", "10.0.0.2")
        self.a, self.b = player(self.a_id, "MANGO"), player(self.b_id, "KIWI")
        for p in (self.a, self.b):
            self.hub.join(p)
        self.duels = Duels(self.hub, self.parties, lambda: self.t[0], lambda p, g, v=None: dict(p.public(), game=g))
        self.after = []
        self.results = results.Results(self.hub, self.parties, self.duels, self.store, lambda: self.t[0],
                                       after=lambda p: self.after.append(p.id) or [])

    def duel(self, ft=3, emu=None):
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", emu or self.EMU, 2, ft=ft, fans=False)
        self.parties.admit(party, self.b)
        self.results.track(party)                    # (the game started: app.py, on "playing")
        return party

    def ops(self, notes):
        return [(who.id, m["op"]) for who, m in notes]


class ResultFlowTests(DuelCase):
    def test_the_matches_both_agree_on_go_in_the_records(self):
        party = self.duel(ft=3)
        notes = self.results.report(self.a, party.id, [1, 1, 2, 1, 2, 2])              # one report: waits
        self.assertEqual(self.ops(notes), [(self.a_id, "reported")])
        notes = self.results.report(self.b, party.id, [1, 1, 2, 1, 2, 2, 2])            # (B saw one more)
        msg = next(m for who, m in notes if who is self.a)
        self.assertEqual((msg["op"], msg["agreed"], msg["fights"]), ("result", 6, 7))
        self.assertEqual(msg["matches"], [{"winner": self.a_id, "score": [3, 1]}])      # 2-2 of the next: not yet
        self.assertEqual(self.store.record(self.a_id)[1], {"mame:sf2ce": {"w": 1, "l": 0}})
        self.assertEqual(self.store.record(self.b_id)[1], {"mame:sf2ce": {"w": 0, "l": 1}})
        self.assertEqual(self.store.head_to_head(self.a_id, self.b_id), [1, 0])
        self.assertEqual(sorted(self.after), sorted([self.a_id, self.b_id]))           # the new profiles
        # Once only: a report sent again gets the same result again, nothing counts twice.
        self.assertEqual(self.results.report(self.a, party.id, [1]), [(self.a, msg)])
        self.assertEqual(self.store.record(self.a_id)[1], {"mame:sf2ce": {"w": 1, "l": 0}})
        self.assertIsNone(self.store.duel_get(party.id)["why"])          # (one more fight is not a disagreement)

    def test_free_play_counts_every_fight_and_a_stranger_cannot_report(self):
        party = self.duel(ft=0)
        stranger = player(99, "LYNX")
        self.hub.join(stranger)
        self.assertEqual(self.results.report(stranger, party.id, [1]), [])
        self.assertEqual(self.results.report(self.a, "not an id", [1]), [])
        (who, msg), = self.results.report(self.a, "p404", [1])                       # no such duel: said so
        self.assertEqual((who, msg["op"], msg["status"]), (self.a, "result", "unknown"))
        self.results.report(self.a, party.id, [2, 2, 1])
        notes = self.results.report(self.b, party.id, [2, 2, 1])
        self.assertEqual(len(next(m for who, m in notes if who is self.b)["matches"]), 3)
        self.assertEqual(self.store.record(self.b_id)[1], {"mame:sf2ce": {"w": 2, "l": 1}})

    def test_a_report_that_never_comes_is_settled_with_the_one_that_came(self):
        party = self.duel(ft=3)
        self.results.report(self.a, party.id, [1, 1, 1])
        self.t[0] += results.FORFEIT_WAIT + 1                               # (KIWI is not playing: gone)
        notes = self.results.tick()
        msg = notes[0][1]
        self.assertEqual(notes, [(self.a, msg), (self.b, msg)])              # (KIWI too: its screen waits)
        self.assertEqual((msg["status"], msg["matches"]), ("nothing", []))
        # Its report, late: the same result (only a series left halfway would have counted).
        self.assertEqual(self.results.report(self.b, party.id, [1, 1, 1]), [(self.b, msg)])
        self.assertEqual(self.store.record(self.a_id)[1], {})
        d = self.store.duel_get(party.id)
        self.assertEqual((d["why"], d["blame"]), ("silent", self.b_id))

    def test_the_rematch_swaps_the_sides(self):
        party = self.duel(ft=5)
        self.parties.leave(self.a)                   # the game is over: both out of the party
        self.parties.leave(self.b)
        notes = self.results.rematch(self.b, party.id)
        self.assertEqual([(who.id, m["op"]) for who, m in notes],
                         [(self.a_id, "rematch"), (self.b_id, "rematch-sent")])
        notes = self.results.rematch(self.a, party.id)
        start = next(m for who, m in notes if m.get("op") == "start")
        self.assertEqual((start["p1"]["id"], start["p2"]["id"], start["ft"]), (self.b_id, self.a_id, 5))
        self.assertIs(self.parties.party_of(self.b).host, self.b)
        self.assertEqual(self.results.rematch(player(99, "LYNX"), party.id)[0][1]["code"], "gone")


class FairPlayTests(ResultFlowTests):
    """Phase 4: the same build, the same game (the lockstep's sums), the daily
    cap between two players, and the ledger of what counted."""

    def setUp(self):
        super().setUp()
        from matchmaker import ledger, profile
        self.ledger_mod = ledger
        self.signer = profile.Signer()
        self.ledger = ledger.Ledger(self.store, self.signer)
        self.results.ledger = self.ledger
        self.t[0] = 1_800_000_000.0                 # (a real date: the daily cap, the ledger's times)
        self.wall = self.t

    def settle(self, fights_a, fights_b, ft=0, **kw):
        party = self.duel(ft=ft)
        self.results.report(self.a, party.id, fights_a, kw.get("check_a"), kw.get("build_a"))
        notes = self.results.report(self.b, party.id, fights_b, kw.get("check_b"), kw.get("build_b"))
        self.parties.leave(self.a)
        self.parties.leave(self.b)
        return next(m for who, m in notes if who is self.a)

    def test_different_builds_count_nothing(self):
        msg = self.settle([1, 2], [1, 2], build_a="a" * 64, build_b="b" * 64)
        self.assertEqual((msg["status"], msg["matches"]), ("builds", []))
        msg = self.settle([1, 2], [1, 2], build_a="a" * 64, build_b="a" * 64)
        self.assertEqual((msg["status"], len(msg["matches"])), ("counted", 2))
        self.assertIsNone(results.clean_build("not hex"))

    def test_a_frame_with_two_sums_is_a_desync_and_counts_nothing(self):
        same = [[540, "3591a0dd"], [1140, "86b7808a"]]
        msg = self.settle([1], [1], check_a=same, check_b=same + [[1740, "1f77c7f0"]])
        self.assertEqual(msg["status"], "counted")                  # (the frames both have agree)
        msg = self.settle([1], [1], check_a=same, check_b=[[540, "3591a0dd"], [1140, "deadbeef"]])
        self.assertEqual((msg["status"], msg["matches"]), ("desync", []))
        self.assertEqual(results.clean_check([[1, "ab"], [True, "ab"], [2, "zz"], "x", [3]]), {1: "ab"})

    def test_two_players_count_at_most_the_daily_cap(self):
        msg = self.settle([1] * (results.PAIR_DAY_MAX - 2), [1] * (results.PAIR_DAY_MAX - 2))
        self.assertEqual(len(msg["matches"]), results.PAIR_DAY_MAX - 2)
        msg = self.settle([2] * 5, [2] * 5)
        self.assertEqual((msg["status"], len(msg["matches"])), ("cap", 2))
        msg = self.settle([2], [2])
        self.assertEqual((msg["status"], msg["matches"]), ("cap", []))
        self.wall[0] += 86401                                      # the next day
        self.assertEqual(self.settle([2], [2])["status"], "counted")

    def test_the_ledger_chains_and_signs_what_counted(self):
        self.assertEqual(self.ledger.head()["n"], 0)
        self.settle([1, 2, 1], [1, 2, 1], build_a="c" * 64, build_b="c" * 64)
        head = self.ledger.head()
        self.assertEqual(head["n"], 3)
        public = self.signer.public_info()["public"]
        self.assertTrue(self.ledger_mod.verify(self.store, public, head["hash"]))
        row = json.loads(self.store.db.execute("SELECT match FROM ledger WHERE id = 1").fetchone()["match"])
        self.assertEqual((row["game"], row["ft"], row["builds"]), ("mame:sf2ce", 0, ["c" * 64, "c" * 64]))
        # A match changed in the database (or one taken out): the chain no longer checks out.
        self.store.db.execute("UPDATE ledger SET match = replace(match, '\"score\":[1,0]', '\"score\":[0,1]') "
                              "WHERE id = 1")
        self.assertFalse(self.ledger_mod.verify(self.store, public))
        self.assertFalse(self.ledger_mod.verify(self.store, public, "0" * 64))

    def test_a_match_counts_whole_or_not_at_all(self):
        class Broken:
            def append(self, match):
                raise RuntimeError("the disk is full")
        self.results.ledger = Broken()
        party = self.duel(ft=0)
        self.results.report(self.a, party.id, [1, 2])
        with self.assertLogs("matchmaker.results", "ERROR"):
            self.assertEqual(self.results.report(self.b, party.id, [1, 2]), [])       # not written: later
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM matches").fetchone()[0], 0)
        self.assertEqual(self.store.record(self.a_id)[1], {})
        self.assertIsNone(self.store.duel_get(party.id)["done"])
        self.results.ledger = self.ledger                                          # the disk is back
        self.assertEqual(self.results.tick(), [])                                  # (not before RETRY)
        self.wall[0] += results.RETRY + 1
        msg = next(m for who, m in self.results.tick() if who is self.a)
        self.assertEqual((msg["status"], len(msg["matches"]), self.ledger.head()["n"]), ("counted", 2, 2))

    def test_the_daily_check_finds_a_record_off_and_a_match_out_of_the_ledger(self):
        from matchmaker import admin
        public = self.signer.public_info()["public"]
        self.settle([1, 2, 1], [1, 2, 1])
        self.assertTrue(admin.integrity_data(self.store, public)["ok"])
        self.store.db.execute("UPDATE profiles SET record = '{}' WHERE cabinet_id = ?", (self.a_id,))
        self.store.db.execute("DELETE FROM ledger WHERE id = 3")
        data = admin.integrity_data(self.store, public)
        self.assertEqual((data["ok"], data["ledger"]["ok"], data["gaps"]), (False, True, [3]))
        self.assertEqual([(d["id"], d["game"], d["want"]) for d in data["drift"]],
                         [(self.a_id, "mame:sf2ce", {"w": 2, "l": 1})])

    def test_the_admin_sees_why_duels_did_not_count(self):
        self.settle([1, 2], [1, 2], build_a="a" * 64, build_b="b" * 64)
        self.settle([1], [1], check_a=[[60, "aa"]], check_b=[[60, "bb"]])
        self.settle([1, 2], [2, 2])                                                # (they disagree from the first)
        self.settle([1, 1], [1, 1])
        stats = self.store.fairplay_stats(self.a_id)
        self.assertEqual((stats["duels"], stats["counted"], stats["rivals"]), (4, 1, 1))
        self.assertEqual(stats["not_counted"], {"builds": 1, "desync": 1, "disagree": 1})


class LockstepTests(DuelCase):
    """FairPlay v3: a GroovyMAME duel (the lockstep) counts only with the sums
    of both cabinets, and sums of frames that meet; a build on one side only is
    not the same build; its W.O. needs the sums of who tells it."""
    EMU = "mame"
    SUMS = [[60 * i, "%016x" % (i * 7919)] for i in range(1, 11)]

    def settle(self, check_a, check_b, build_a=None, build_b=None, fights=(1, 2, 1)):
        party = self.duel(ft=0)
        self.results.report(self.a, party.id, list(fights), check_a, build_a)
        notes = self.results.report(self.b, party.id, list(fights), check_b, build_b)
        return next(m for who, m in notes if who is self.a), party

    def test_the_sums_of_both_meeting_count(self):
        msg, _ = self.settle(self.SUMS, self.SUMS[3:])                  # (KIWI's log began later: they meet)
        self.assertEqual((msg["status"], len(msg["matches"])), ("counted", 3))

    def test_without_the_sums_nothing_counts(self):
        for a, b in ((self.SUMS, []), ([], []), (self.SUMS[:4], self.SUMS[6:]), (self.SUMS[:6], self.SUMS[4:])):
            msg, party = self.settle(a, b)                             # none, or frames that hardly meet
            self.assertEqual((msg["status"], msg["matches"]), ("proof", []))
            self.assertEqual(self.store.duel_get(party.id)["why"], "proof")
        msg, _ = self.settle([], [], fights=())                       # (no fight: nothing to prove)
        self.assertEqual(msg["status"], "nothing")

    def test_a_build_on_one_side_only_is_not_the_same_build(self):
        msg, _ = self.settle(self.SUMS, self.SUMS, build_a="a" * 64)
        self.assertEqual((msg["status"], msg["matches"]), ("builds", []))
        msg, _ = self.settle(self.SUMS, self.SUMS, build_a="a" * 64, build_b="a" * 64)
        self.assertEqual(msg["status"], "counted")

    def test_a_lockstep_forfeit_needs_the_sums_of_who_tells_it(self):
        for sums, left in ((None, None), (self.SUMS, self.b_id)):
            party = self.duel(ft=3)
            self.t[0] += results.MIN_PLAY + 1
            self.results.report(self.a, party.id, [1], sums, quit="them")      # KIWI left, behind 0-1
            self.t[0] += results.FORFEIT_WAIT + 1                             # (and it is not playing)
            msg = next(m for who, m in self.results.tick() if who is self.a)
            self.assertEqual(msg["forfeit"], left)

    def test_the_cable_out_is_the_one_who_left(self):
        # Both lockstep logs end in "no answer", so both reports blame the
        # other; KIWI's connection went silent at the end of the game (its cable
        # came out): KIWI left, behind, and loses the series.
        for beat, left in ((2, self.b_id), (None, None)):          # (an older Matchmaker: its silences tell nothing)
            party = self.duel(ft=3)
            for _ in range(20):                                     # 40 s of game, both speaking every 2 s
                self.t[0] += 2
                self.results.heard(self.a_id)
                self.results.heard(self.b_id)
            for _ in range(5):                                      # KIWI's cable out: 10 s, then "no answer"
                self.t[0] += 2
                self.results.heard(self.a_id)
            self.results.report(self.a, party.id, [1], self.SUMS, quit="them", beat=beat)
            self.t[0] += 8                                          # the cable back: KIWI speaks, then reports
            self.results.heard(self.b_id)
            notes = self.results.report(self.b, party.id, [1], self.SUMS, quit="them", after=8, beat=beat)
            msg = next(m for who, m in notes if who is self.a)
            self.assertEqual(msg["forfeit"], left)
            d = self.store.duel_get(party.id)
            self.assertEqual(d["why"], None if left else "claims")
            if left:
                self.assertEqual(msg["matches"], [{"winner": self.a_id, "score": [1, 0], "forfeit": self.b_id}])

    def test_both_silent_nobody_left(self):
        party = self.duel(ft=3)
        self.t[0] += 40
        self.results.heard(self.a_id)                               # (40 s without a word from either)
        self.results.heard(self.b_id)
        self.results.report(self.a, party.id, [1], self.SUMS, quit="them", beat=2)
        msg = next(m for who, m in self.results.report(self.b, party.id, [1], self.SUMS, quit="them", beat=2)
                   if who is self.a)
        self.assertEqual((msg["forfeit"], msg["matches"]), (None, []))


class PersistenceTests(unittest.TestCase):
    """FairPlay v3: the duels live in the database. A server that restarts
    during their game still counts them, the ids of its new parties never meet
    an old one, a long game is not forgotten, and the result comes within
    SETTLE_MAX of the first report whatever the other cabinet says."""

    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "matchmaker.db")
        self.t = [1_800_000_000.0]
        self.start()
        self.a_id, _, _ = self.store.register("a" * 64, "MANGO")
        self.b_id, _, _ = self.store.register("b" * 64, "KIWI")
        self.come_back()

    def start(self):
        """A server's state on the database file (a restart: a new one)."""
        self.store = Store(self.path, clock=lambda: self.t[0])
        self.hub = Hub()
        self.parties = Parties(self.hub, start=int(self.t[0]) << 8)
        self.duels = Duels(self.hub, self.parties, lambda: self.t[0], lambda p, g, v=None: dict(p.public(), game=g))
        self.results = results.Results(self.hub, self.parties, self.duels, self.store, lambda: self.t[0])

    def come_back(self):
        self.a, self.b = player(self.a_id, "MANGO"), player(self.b_id, "KIWI")
        for p in (self.a, self.b):
            self.hub.join(p)

    def duel(self, ft=3):
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "fbneo", 2, ft=ft, fans=False)
        self.parties.admit(party, self.b)
        self.results.track(party)
        return party

    def test_a_restart_during_the_game_still_counts_it(self):
        party = self.duel()
        self.t[0] += 600
        self.results.report(self.a, party.id, [1, 2, 1, 1])
        self.start()                                                # a deploy: memory gone
        self.come_back()
        notes = self.results.report(self.b, party.id, [1, 2, 1, 1])
        msg = next(m for who, m in notes if who is self.a)
        self.assertEqual((msg["status"], msg["matches"]), ("counted", [{"winner": self.a_id, "score": [3, 1]}]))
        new, _ = self.parties.open_party(self.a, "mame:sf2", "fbneo", 2, ft=3, fans=False)
        self.assertGreater(int(new.id[1:], 16), int(party.id[1:], 16))  # (a new party never takes an old id)

    def test_a_long_game_is_not_forgotten(self):
        party = self.duel(ft=10)
        for _ in range(3):                                          # a FT10 evening: hours of game
            self.t[0] += 3600
            self.assertEqual(self.results.tick(), [])
        self.results.report(self.a, party.id, [1] * 10)
        msg = next(m for who, m in self.results.report(self.b, party.id, [1] * 10) if who is self.a)
        self.assertEqual(msg["matches"], [{"winner": self.a_id, "score": [10, 0]}])

    def test_a_game_nobody_reports_ends(self):
        party = self.duel()
        self.t[0] += results.GAME_MAX + 1
        self.assertEqual(self.results.tick(), [])                   # (nobody is waiting for it)
        self.assertEqual(self.store.duel_get(party.id)["status"], "nothing")

    def test_one_who_keeps_playing_does_not_hold_the_result(self):
        # RetroArch: MANGO left behind (0-1) and reported; KIWI's game went
        # on alone, it says it is still playing: SETTLE_MAX later, MANGO left.
        party = self.duel(ft=3)
        self.b.info["state"] = "playing"
        self.t[0] += results.MIN_PLAY + 1
        self.results.report(self.a, party.id, [2])
        self.t[0] += results.FORFEIT_WAIT + 1
        self.assertEqual(self.results.tick(), [])
        self.t[0] += results.SETTLE_MAX
        msg = next(m for who, m in self.results.tick() if who is self.a)
        self.assertEqual((msg["forfeit"], msg["matches"][0]["winner"]), (self.a_id, self.b_id))

    def test_a_report_sent_again_later_is_not_the_one_who_left_later(self):
        # RetroArch, nobody says who left: KIWI left at once (behind), MANGO's
        # game went on 15 s; KIWI's report was lost and came again 40 s after its game.
        party = self.duel(ft=3)
        self.t[0] += results.MIN_PLAY + 1
        left_at = self.t[0]
        self.t[0] += 15
        self.results.report(self.a, party.id, [1])
        self.t[0] = left_at + 40
        msg = next(m for who, m in self.results.report(self.b, party.id, [1], after=40) if who is self.a)
        self.assertEqual(msg["forfeit"], self.b_id)
        self.assertEqual(self.results.report(self.a, party.id, [1]), [(self.a, msg)])   # (and again: the same)

    def test_one_may_report_who_it_met_in_a_duel_that_did_not_count(self):
        party = self.duel(ft=0)
        self.results.report(self.a, party.id, [1], build="a" * 64)
        self.results.report(self.b, party.id, [1], build="b" * 64)
        self.start()
        self.assertTrue(self.results.met(self.a_id, self.b_id))
        self.t[0] += 86401
        self.results.tick()                                         # (the server ticks: old results leave memory)
        self.assertFalse(self.results.met(self.a_id, self.b_id))


class ResultServerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        loop = asyncio.get_running_loop()
        ready = loop.create_future()
        self.task = asyncio.create_task(app.run("127.0.0.1", 0, ":memory:", ready))
        self.server, ws_server = await asyncio.wait_for(ready, 5)
        self.url = "ws://127.0.0.1:%d/ws" % ws_server.sockets[0].getsockname()[1]
        self.open_ws = []

    async def asyncTearDown(self):
        for ws in self.open_ws:
            await ws.close()
        self.task.cancel()
        try:
            await self.task
        except asyncio.CancelledError:
            pass

    async def cabinet(self, nick):
        ws = await connect(self.url, additional_headers={"CF-Connecting-IP": "10.3.%d.1" % secrets.randbelow(250)})
        await ws.send(json.dumps({"t": "hello", "v": 1, "secret": secrets.token_hex(32), "nick": nick}))
        welcome = await self.next_of(ws, "welcome")
        self.open_ws.append(ws)
        return ws, welcome["id"]

    async def next_of(self, ws, kind, op=None, timeout=3.0):
        async def find():
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("t") == kind and (op is None or msg.get("op") == op):
                    return msg
        return await asyncio.wait_for(find(), timeout)

    async def send(self, ws, **msg):
        await ws.send(json.dumps(msg))

    async def test_a_duel_ends_both_report_and_the_record_counts(self):
        mango, mango_id = await self.cabinet("MANGO")
        kiwi, kiwi_id = await self.cabinet("KIWI")
        await self.send(mango, t="favourites", games=["mame:sf2ce"], duels={"mame:sf2ce": 0})
        await self.send(kiwi, t="ping", n=1)
        await self.next_of(kiwi, "pong")
        await self.send(kiwi, t="duel", op="fist", to=mango_id, game="mame:sf2ce")
        await self.next_of(mango, "duel", "fist")
        await self.send(mango, t="duel", op="fist", to=kiwi_id, game="mame:sf2ce")
        opened = await self.next_of(kiwi, "party", "opened")
        await self.next_of(mango, "party", "joined")
        for ws in (kiwi, mango):
            await self.send(ws, t="presence", state="playing")
        await self.send(kiwi, t="ping", n=2)                 # (the presence is in before the reports)
        await self.next_of(kiwi, "pong")
        sums = [[60, "00000000deadbeef"], [120, "00000000feedface"]]     # (GroovyMAME: the lockstep's sums)
        await self.send(kiwi, t="duel", op="result", party=opened["party"], fights=[1, 2, 1], check=sums)
        await self.next_of(kiwi, "duel", "reported")
        await self.send(mango, t="duel", op="result", party=opened["party"], fights=[1, 2, 1], check=sums)
        result = await self.next_of(mango, "duel", "result")
        self.assertEqual(([m["winner"] for m in result["matches"]], result["ft"]), ([kiwi_id, mango_id, kiwi_id], 0))
        profile = await self.next_of(mango, "profile")
        record = json.loads(profile["profile"]["payload"])
        self.assertIn("mame:sf2ce", json.dumps(record))
        self.assertEqual(self.server.store.head_to_head(kiwi_id, mango_id), [2, 1])


if __name__ == "__main__":
    unittest.main()
