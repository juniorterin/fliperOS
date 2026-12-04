"""Tests of FairPlay v2 on the server: the nickname filter, the bans with an
end (and the one made while online), the reports, the nickname the admin
forces, the one who leaves a duel halfway losing it, and the admin CLI.

    docker run --rm -v "$PWD:/w" -w /w/server/matchmaker python:3.12-slim \\
        sh -c "pip install -q -r requirements.txt && python -m unittest discover -s tests -v"
"""
import asyncio
import io
import json
import os
import secrets
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from websockets.asyncio.client import connect  # noqa: E402

from matchmaker import admin, app, identity, results, store as store_mod  # noqa: E402
from matchmaker.duels import Duels  # noqa: E402
from matchmaker.hub import Hub, Player  # noqa: E402
from matchmaker.parties import Parties  # noqa: E402
from matchmaker.store import Store  # noqa: E402


class NickFilterTests(unittest.TestCase):
    def test_blocked_words_with_leet_spaces_and_repeats(self):
        for bad in ("FUUUCK", "F U C K", "C4R4LH0", "NIGGGER", "PUTA", "A PUTA", "XX-VIADO", "CU", "PORRA2"):
            self.assertTrue(identity.blocked(bad), bad)
            with self.assertRaises(ValueError):
                identity.clean_nick(bad)

    def test_innocent_names_pass(self):
        # The short words only as a whole word: PUTA in COMPUTADOR, AS, PAU in PAULO.
        for good in ("COMPUTADOR", "MANGO", "NIGERIA", "ACE AS", "PAULO", "SEXTA", "ASSASSIN", "KIWI", "CUCA"):
            self.assertFalse(identity.blocked(good), good)
            self.assertEqual(identity.clean_nick(good), good)

    def test_the_admin_words_join_the_list(self):
        self.assertEqual(identity.clean_nick("BOBO"), "BOBO")
        with self.assertRaises(ValueError):
            identity.clean_nick("BOB0 X", extra=["BOBO"])


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.t = [1_800_000_000.0]
        self.store = Store(":memory:", clock=lambda: self.t[0])
        self.a, _, _ = self.store.register("a" * 64, "MANGO")
        self.b, _, _ = self.store.register("b" * 64, "KIWI")

    def test_a_ban_ends_when_it_says_and_unban_lifts_it(self):
        self.store.ban("a" * 64, "cheat", until=self.t[0] + 3600)
        self.assertEqual(self.store.banned("a" * 64), {"reason": "cheat", "until": self.t[0] + 3600})
        self.t[0] += 3601
        self.assertIsNone(self.store.banned("a" * 64))
        self.store.ban("a" * 64, "cheat")                       # for good
        self.assertEqual(self.store.banned("a" * 64)["until"], None)
        self.assertTrue(self.store.unban("a" * 64))
        self.assertIsNone(self.store.banned("a" * 64))

    def test_reports_once_a_day_per_player_and_a_daily_limit(self):
        self.assertEqual(self.store.add_report(self.a, self.b, "cheat"), "sent")
        self.assertEqual(self.store.add_report(self.a, self.b, "quit"), "again")
        for n in range(store_mod.REPORTS_DAY - 1):
            self.assertEqual(self.store.add_report(self.a, 100 + n, "name"), "sent")
        self.assertEqual(self.store.add_report(self.a, 999, "name"), "limit")
        self.t[0] += 86401
        self.assertEqual(self.store.add_report(self.a, self.b, "quit"), "sent")

    def test_the_standing_new_good_and_warned(self):
        self.assertEqual(self.store.standing(self.b), "new")
        for _ in range(10):
            self.store.add_match("mame:sf2ce", self.a, self.b, self.a, 3, 1)
        self.assertEqual(self.store.standing(self.b), "good")
        for n in range(store_mod.WARNED):
            reporter, _, _ = self.store.register(("%d" % n) * 64, "R%d" % n)
            self.store.add_report(reporter, self.b, "cheat")
        self.assertEqual(self.store.standing(self.b), "warned")
        self.assertEqual(self.store.close_reports(target=self.b), store_mod.WARNED)

    def test_a_forced_nickname_wins_over_the_cabinet_name(self):
        self.assertEqual(self.store.lock_nick(self.a, "PLAYER")[0], "PLAYER")
        self.assertEqual(self.store.seen(self.a, "BADNAME")[0], "PLAYER")
        self.store.lock_nick(self.a, None)
        self.assertEqual(self.store.seen(self.a, "MANGO")[0], "MANGO")

    def test_an_old_database_gets_the_new_columns(self):
        path = os.path.join(tempfile.mkdtemp(), "old.db")
        db = sqlite3.connect(path)
        db.executescript("CREATE TABLE bans (key_hash TEXT PRIMARY KEY, reason TEXT NOT NULL, created REAL NOT NULL);"
                         "INSERT INTO bans VALUES ('%s', 'old', 1);" % ("c" * 64))
        db.commit()
        db.close()
        s = Store(path)
        self.assertEqual(s.banned("c" * 64), {"reason": "old", "until": None})     # an old ban is for good
        s.ban("d" * 64, "new", until=s.clock() + 60)
        self.assertIsNotNone(s.banned("d" * 64))


def player(n, nick):
    return Player(n, nick, "000%d" % n, None)


class ForfeitTests(unittest.TestCase):
    def setUp(self):
        self.t = [1000.0]
        self.hub = Hub()
        self.parties = Parties(self.hub)
        self.store = Store(":memory:", clock=lambda: self.t[0])
        self.a_id, _, _ = self.store.register("a" * 64, "MANGO")
        self.b_id, _, _ = self.store.register("b" * 64, "KIWI")
        self.a, self.b = player(self.a_id, "MANGO"), player(self.b_id, "KIWI")
        for p in (self.a, self.b):
            self.hub.join(p)
        self.duels = Duels(self.hub, self.parties, lambda: self.t[0], lambda p, g, v=None: dict(p.public(), game=g))
        self.results = results.Results(self.hub, self.parties, self.duels, self.store, lambda: self.t[0],
                                       wall=lambda: self.t[0])

    def duel(self, ft=3):
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "fbneo", 2, ft=ft, fans=False)   # (RetroArch: no sums)
        self.parties.admit(party, self.b)
        self.results.track(party)
        self.t[0] += results.MIN_PLAY + 1
        return party

    def msg_of(self, notes, who):
        return next(m for p, m in notes if p is who and m.get("op") == "result")

    def test_the_rule(self):
        self.assertEqual(results.tail([1, 1, 2, 1, 2], 3), [0, 1])           # 3-1, then 0-1
        self.assertEqual(results.forfeit_of([1, 2, 2], 3, 1), (2, 1, 2))      # P1 behind left: P2 wins it
        self.assertEqual(results.forfeit_of([1, 2], 3, 2), (1, 1, 1))         # tied counts too
        self.assertIsNone(results.forfeit_of([1, 1, 2], 3, 1))                # ahead: only gives it up
        self.assertIsNone(results.forfeit_of([1, 1, 1], 3, 2))                # no series left halfway
        self.assertIsNone(results.forfeit_of([1, 2], 0, 1))                   # free play: each fight counted

    def test_the_one_who_closed_the_game_behind_loses_the_series(self):
        party = self.duel(ft=3)
        self.results.report(self.a, party.id, [2, 2], quit="me")             # MANGO (P1) 0-2 closed it
        notes = self.results.report(self.b, party.id, [2, 2], quit="them")
        msg = self.msg_of(notes, self.b)
        self.assertEqual((msg["status"], msg["forfeit"]), ("counted", self.a_id))
        self.assertEqual(msg["matches"], [{"winner": self.b_id, "score": [0, 2], "forfeit": self.a_id}])
        self.assertEqual(self.store.record(self.a_id)[1], {"mame:sf2ce": {"w": 0, "l": 1}})
        row = self.store.db.execute("SELECT forfeit FROM matches").fetchone()
        self.assertEqual(row["forfeit"], self.a_id)

    def test_leaving_while_ahead_or_in_a_short_game_costs_nothing(self):
        party = self.duel(ft=3)
        self.results.report(self.a, party.id, [1, 1], quit="me")
        msg = self.msg_of(self.results.report(self.b, party.id, [1, 1], quit="them"), self.a)
        self.assertEqual((msg["status"], msg["forfeit"], msg["matches"]), ("nothing", None, []))
        party, _ = self.parties.open_party(self.b, "mame:sf2ce", "fbneo", 2, ft=3, fans=False)
        self.parties.leave(self.a)
        self.parties.admit(party, self.a)
        self.results.track(party)                                            # (and no MIN_PLAY)
        self.results.report(self.a, party.id, [2], quit="me")
        msg = self.msg_of(self.results.report(self.b, party.id, [2], quit="them"), self.a)
        self.assertEqual(msg["forfeit"], None)

    def test_disagreeing_claims_count_no_forfeit(self):
        party = self.duel(ft=3)
        self.results.report(self.a, party.id, [2], quit="me")
        msg = self.msg_of(self.results.report(self.b, party.id, [2], quit="me"), self.a)
        self.assertEqual(msg["forfeit"], None)

    def test_without_a_claim_the_much_earlier_report_left(self):
        party = self.duel(ft=3)
        self.results.report(self.b, party.id, [1])                           # KIWI (P2) out first, behind
        self.t[0] += results.QUIT_GAP + 1                                    # (RetroArch went on for MANGO)
        msg = self.msg_of(self.results.report(self.a, party.id, [1]), self.a)
        self.assertEqual((msg["forfeit"], msg["matches"][0]["winner"]), (self.b_id, self.a_id))

    def test_a_cabinet_that_goes_silent_loses_by_the_tick(self):
        party = self.duel(ft=3)
        self.b.info["state"] = "playing"
        self.results.report(self.a, party.id, [1, 2, 1])
        self.t[0] += results.FORFEIT_WAIT + 1
        self.assertEqual(self.results.tick(), [])                            # still playing: it waits
        self.hub.leave(self.b)                                               # its cable came out
        notes = self.results.tick()
        msg = self.msg_of(notes, self.a)
        self.assertEqual((msg["forfeit"], msg["matches"]), (self.b_id, [{"winner": self.a_id, "score": [2, 1],
                                                                         "forfeit": self.b_id}]))
        self.assertEqual(self.results.tick(), [])                            # once


class FairPlayServerTests(unittest.IsolatedAsyncioTestCase):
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

    async def hello(self, nick, secret=None, hw=None):
        ws = await connect(self.url, additional_headers={"CF-Connecting-IP": "10.4.%d.1" % secrets.randbelow(250)})
        msg = {"t": "hello", "v": 1, "secret": secret or secrets.token_hex(32), "nick": nick}
        if hw is not None:
            msg["hw"] = hw
        await ws.send(json.dumps(msg))
        self.open_ws.append(ws)
        return ws, json.loads(await asyncio.wait_for(ws.recv(), 3))

    async def test_a_ban_holds_the_machine(self):
        card = secrets.token_hex(32)                                 # (the sha256 of a network card)
        _, first = await self.hello("MANGO", hw=[card, secrets.token_hex(32)])
        row = self.server.store.row(first["id"])
        admin.ban_cabinet(self.server.store, row, 7, "cheat")
        _, again = await self.hello("MANGO", hw=[card])              # a new key on the same machine
        self.assertEqual((again["code"], again["until"]), ("banned", self.server.store.banned(row["key_hash"])["until"]))
        _, other = await self.hello("KIWI", hw=[secrets.token_hex(32)])
        self.assertEqual(other["t"], "welcome")
        _, older = await self.hello("LYNX")                          # (an older Matchmaker says no machine)
        self.assertEqual(older["t"], "welcome")
        self.server.store.unban(row["key_hash"])
        _, back = await self.hello("MANGO", hw=[card])
        self.assertEqual(back["t"], "welcome")
        data = admin.player_data(self.server.store, row)             # the admin sees its two keys
        self.assertEqual(([s["id"] for s in data["siblings"]], data["machines"]), ([back["id"]], 2))
        kept = json.dumps([list(r) for r in self.server.store.db.execute("SELECT * FROM cabinet_hw")])
        self.assertNotIn(card, kept)                                 # only an HMAC of it

    async def test_a_ban_made_on_the_machine_closes_a_sibling_online(self):
        card = secrets.token_hex(32)
        _, first = await self.hello("MANGO", hw=[card])
        ws, second = await self.hello("MANGO", hw=[card])            # another key of that machine, online
        admin.ban_cabinet(self.server.store, self.server.store.row(first["id"]))
        await self.server.kick_banned()
        with self.assertRaises(Exception):
            await self.next_of(ws, "never")
        self.assertEqual(ws.close_code, app.BANNED_CLOSE)

    async def test_one_machine_makes_few_identities(self):
        card = secrets.token_hex(32)
        for n in range(store_mod.HW_SIGNUPS):
            _, msg = await self.hello("P%d" % n, hw=[card])
            self.assertEqual(msg["t"], "welcome")
        _, msg = await self.hello("PX", hw=[card])
        self.assertEqual(msg["code"], "signups")
        _, msg = await self.hello("PY", hw=["not hex", 7])           # (nonsense: as if it said nothing)
        self.assertEqual(msg["t"], "welcome")

    async def test_the_integrity_of_an_empty_server(self):
        self.assertEqual(self.server.check_integrity()["ok"], True)

    async def next_of(self, ws, kind, op=None, timeout=3.0):
        async def find():
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("t") == kind and (op is None or msg.get("op") == op):
                    return msg
        return await asyncio.wait_for(find(), timeout)

    async def test_a_ban_with_an_end_says_until(self):
        s = secrets.token_hex(32)
        self.server.store.ban(identity.key_hash(s), "cheat", until=self.server.store.clock() + 86400)
        _, msg = await self.hello("MANGO", s)
        self.assertEqual((msg["code"], round(msg["until"])), ("banned", round(self.server.store.clock() + 86400)))

    async def test_a_ban_made_while_online_closes_the_connection(self):
        s = secrets.token_hex(32)
        ws, msg = await self.hello("MANGO", s)
        self.assertEqual(msg["t"], "welcome")
        self.server.store.ban(identity.key_hash(s), "cheat")
        await self.server.kick_banned()
        with self.assertRaises(Exception):
            await self.next_of(ws, "never")
        self.assertEqual(ws.close_code, app.BANNED_CLOSE)

    async def test_the_admin_words_and_the_forced_nickname(self):
        self.server.store.add_word("BOBO")
        _, msg = await self.hello("BOB0")
        self.assertEqual(msg["code"], "nick")
        s = secrets.token_hex(32)
        _, msg = await self.hello("MANGO", s)
        self.server.store.lock_nick(msg["id"], "PLAYER")
        _, again = await self.hello("PORRA", s)                      # (what it says does not matter now)
        self.assertEqual((again["t"], again["nick"]), ("welcome", "PLAYER"))

    async def test_only_one_played_lately_may_be_reported(self):
        mango, m = await self.hello("MANGO")
        kiwi, k = await self.hello("KIWI")
        await mango.send(json.dumps({"t": "report", "who": k["id"], "reason": "cheat"}))
        self.assertEqual((await self.next_of(mango, "report"))["code"], "stranger")
        self.server.store.add_match("mame:sf2ce", m["id"], k["id"], k["id"], 3, 0)
        await mango.send(json.dumps({"t": "report", "who": k["id"], "reason": "cheat"}))
        self.assertEqual((await self.next_of(mango, "report"))["op"], "sent")
        await mango.send(json.dumps({"t": "report", "who": k["id"], "reason": "quit"}))
        self.assertEqual((await self.next_of(mango, "report"))["code"], "again")
        await mango.send(json.dumps({"t": "report", "who": k["id"], "reason": "rude"}))
        self.assertEqual((await self.next_of(mango, "report"))["code"], "bad")
        self.assertEqual(self.server.store.reporters(k["id"]), 1)


class AdminTests(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.a, _, _ = self.store.register("a" * 64, "MANGO")
        self.b, _, _ = self.store.register("b" * 64, "KIWI")

    def run_admin(self, *argv):
        out = io.StringIO()
        try:
            code = admin.main(list(argv), out=out, store=self.store)
        except SystemExit as e:
            code = e.code
        return code, out.getvalue()

    def test_ban_by_nick_tag_and_unban(self):
        tag = self.store.row(self.b)["tag"]
        code, text = self.run_admin("ban", "KIWI#" + tag, "--days", "7", "--reason", "cheat")
        self.assertEqual(code, 0)
        self.assertIn("until", text)
        self.assertIn("BANNED until", self.run_admin("players")[1])
        self.assertIn("KIWI", self.run_admin("bans")[1])
        self.assertIn("unbanned", self.run_admin("unban", str(self.b))[1])
        self.assertEqual(self.run_admin("ban", "NOBODY")[0], 2)

    def test_reports_by_player_and_closing_them(self):
        self.store.add_report(self.a, self.b, "cheat")
        code, text = self.run_admin("reports")
        self.assertIn("KIWI", text)
        self.assertIn("cheat 1", text)
        self.assertIn("1 closed", self.run_admin("close", "--player", str(self.b))[1])
        self.assertIn("no reports", self.run_admin("reports")[1])
        self.assertIn("(closed)", self.run_admin("player", str(self.b))[1])

    def test_nick_and_words(self):
        self.assertIn("now plays as PLAYER#", self.run_admin("nick", str(self.a), "player")[1])
        self.assertEqual(self.run_admin("nick", str(self.a), "PORRA")[0], 2)
        self.assertIn("own nickname", self.run_admin("nick", str(self.a), "--free")[1])
        self.assertIn("BOBO", self.run_admin("words", "add", "bobo")[1])
        self.assertNotIn("BOBO", self.run_admin("words", "del", "bobo")[1])

    def test_the_ledger_check(self):
        from matchmaker import ledger, profile
        seed = profile.b64(os.urandom(32))
        os.environ["MATCHMAKER_SIGNING_KEY"] = seed
        try:
            ledger.Ledger(self.store, profile.Signer(seed)).append({"id": 1, "game": "mame:sf2ce"})
            self.assertEqual(self.run_admin("ledger"), (0, "ledger: 1 entries, OK\n"))
            self.store.db.execute("UPDATE ledger SET match = '{}'")
            self.assertEqual(self.run_admin("ledger")[0], 1)
        finally:
            del os.environ["MATCHMAKER_SIGNING_KEY"]

    def test_the_chain_passes_through_the_published_heads(self):
        from matchmaker import ledger, profile
        seed = profile.b64(os.urandom(32))
        lg = ledger.Ledger(self.store, profile.Signer(seed))
        h1, h2 = lg.append({"id": 1, "game": "mame:sf2ce"}), lg.append({"id": 2, "game": "mame:sf2ce"})
        folder = tempfile.mkdtemp()

        def heads(*lines):
            path = os.path.join(folder, "heads-%d.txt" % len(os.listdir(folder)))
            with open(path, "w", encoding="utf-8") as f:
                f.write("# date n hash sig kid\n" + "".join("2026-12-0%d %d %s sig kid\n" % (i + 4, n, h)
                                                            for i, (n, h) in enumerate(lines)))
            return path
        os.environ["MATCHMAKER_SIGNING_KEY"] = seed
        try:
            self.assertEqual(self.run_admin("ledger", "--anchors", heads((1, h1), (2, h2))),
                             (0, "ledger: 2 entries, 2 published heads, OK\n"))
            self.assertEqual(self.run_admin("ledger", "--anchors", heads((1, h2)))[0], 1)       # rewritten
            self.assertEqual(self.run_admin("ledger", "--anchors", heads((3, h2)))[0], 1)       # taken out
            self.assertEqual(ledger.read_anchors("2026-12-04 1 %s s k\nnonsense\n" % h1), [(1, h1)])
        finally:
            del os.environ["MATCHMAKER_SIGNING_KEY"]

    def test_the_check_of_the_records_and_the_ledger(self):
        from matchmaker import ledger, profile
        seed = profile.b64(os.urandom(32))
        lg = ledger.Ledger(self.store, profile.Signer(seed))
        lg.append(self.store.add_match("mame:sf2ce", self.a, self.b, self.a, 3, 1))
        os.environ["MATCHMAKER_SIGNING_KEY"] = seed
        try:
            self.assertEqual(self.run_admin("check")[0], 0)
            self.store.add_match("mame:sf2ce", self.a, self.b, self.b, 1, 3)           # (no ledger entry)
            self.store.db.execute("UPDATE profiles SET record = '{}' WHERE cabinet_id = ?", (self.b,))
            code, text = self.run_admin("check")
            self.assertEqual(code, 1)
            self.assertIn("matches without a ledger entry: 2", text)
            self.assertIn("record off: KIWI#", text)
            self.assertIn("the matches say W 1 L 1", text)
        finally:
            del os.environ["MATCHMAKER_SIGNING_KEY"]

    def test_the_player_shows_its_fairplay(self):
        self.store.duel_put("p1", {"game": "mame:sf2ce", "emu": "mame", "ft": 3, "p1": self.a, "p2": self.b,
                                   "started": self.store.clock(), "at": self.store.clock(), "reports": {},
                                   "done": self.store.clock(), "status": "proof", "why": "proof", "blame": None})
        code, text = self.run_admin("player", str(self.a))
        self.assertIn("fairplay (30 days): 1 duels, 0 counted, left halfway 0; no lockstep sums 1 (with 1 players)",
                      text)


if __name__ == "__main__":
    unittest.main()
