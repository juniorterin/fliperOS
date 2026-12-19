"""Tests of the online parties and the relay's credentials (phase 2): the
party rules on their own, then a real server with real WebSocket clients.

    docker run --rm -v "$PWD/server/matchmaker:/m" -w /m python:3.12-slim \\
        sh -c "pip install -q -r requirements.txt && python -m unittest discover -s tests -v"
"""
import asyncio
import json
import os
import secrets
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from websockets.asyncio.client import connect  # noqa: E402

from matchmaker import app, turn  # noqa: E402
from matchmaker.hub import Hub, Player, clean_favourites, clean_presence  # noqa: E402
from matchmaker.parties import Parties, clean_signal  # noqa: E402
from matchmaker.store import Store  # noqa: E402


def player(n):
    return Player(n, "P%d" % n, "000%d" % n, None)


class PartyRuleTests(unittest.TestCase):
    def setUp(self):
        self.hub = Hub()
        self.parties = Parties(self.hub)
        self.a, self.b, self.c = player(1), player(2), player(3)
        for p in (self.a, self.b, self.c):
            self.hub.join(p)

    def test_the_host_is_dot_one_and_guests_follow(self):
        party, notes = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 4)
        self.assertEqual(notes[-1][1]["addr"], "10.207.0.1")
        _, notes = self.parties.join(self.b, party.id)
        joined = next(m for who, m in notes if who is self.b)
        self.assertEqual((joined["op"], joined["addr"], joined["host"]["addr"]), ("joined", "10.207.0.2", "10.207.0.1"))
        told = next(m for who, m in notes if who is self.a)
        self.assertEqual((told["op"], told["peer"]["id"], told["peer"]["addr"]), ("member", 2, "10.207.0.2"))
        _, notes = self.parties.join(self.c, party.id)
        joined = next(m for who, m in notes if who is self.c)
        self.assertEqual(sorted(p["addr"] for p in joined["members"]), ["10.207.0.1", "10.207.0.2"])
        self.assertEqual(sorted(who.id for who, m in notes if m["op"] == "member"), [1, 2])

    def test_every_party_gets_its_own_net(self):
        p1, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 2)
        p2, _ = self.parties.open_party(self.b, "mame:kof98", "groovymame", 2)
        self.assertNotEqual(p1.net, p2.net)

    def test_the_server_sets_group_kind_and_places(self):
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 3)
        self.parties.join(self.b, party.id)
        for p in (self.a, self.b):
            self.assertEqual((p.info["group"], p.info["kind"], p.info["score"], p.info["game"]),
                             (party.id, "party", "2/3", "mame:sf2ce"))

    def test_full_closed_and_gone(self):
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 2)
        self.parties.join(self.b, party.id)
        self.assertEqual(self.parties.join(self.c, party.id)[0], "full")
        self.parties.leave(self.b)
        self.parties.lock(self.a, False)
        self.assertEqual(self.parties.join(self.c, party.id)[0], "closed")
        self.assertEqual(self.parties.join(self.c, "pzzz")[0], "gone")
        self.assertEqual(self.parties.join(self.c, "../etc")[0], "gone")

    def test_only_the_host_locks(self):
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 3)
        self.parties.join(self.b, party.id)
        self.assertFalse(self.parties.lock(self.b, False))
        self.assertTrue(party.open)

    def test_the_host_leaving_closes_it_for_everyone(self):
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 3)
        self.parties.join(self.b, party.id)
        self.parties.join(self.c, party.id)
        notes = self.parties.leave(self.a)
        self.assertEqual(sorted(who.id for who, m in notes if m["op"] == "closed"), [2, 3])
        self.assertIsNone(self.parties.party_of(self.b))
        self.assertIsNone(self.b.info["group"])
        self.assertNotIn(party.id, self.parties.by_id)

    def test_a_guest_leaving_tells_the_others_and_frees_its_address(self):
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 3)
        self.parties.join(self.b, party.id)
        self.parties.join(self.c, party.id)
        notes = self.parties.leave(self.b)
        self.assertEqual(sorted(who.id for who, m in notes if m == {"t": "party", "op": "left", "party": party.id, "id": 2}),
                         [1, 3])
        _, notes = self.parties.join(player(4), party.id)
        self.assertEqual(next(m for who, m in notes if m["op"] == "joined")["addr"], "10.207.0.2")

    def test_signals_go_between_any_two_members(self):
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 3)
        self.parties.join(self.b, party.id)
        self.parties.join(self.c, party.id)
        self.assertIs(self.parties.may_signal(self.a, 2), self.b)
        self.assertIs(self.parties.may_signal(self.b, 1), self.a)
        self.assertIs(self.parties.may_signal(self.b, 3), self.c)       # a mesh: guest to guest too
        self.assertIsNone(self.parties.may_signal(self.a, 1))
        self.assertIsNone(self.parties.may_signal(player(4), 1))

    def test_signal_data_must_be_a_small_object(self):
        self.assertEqual(clean_signal({"key": "k"}), {"key": "k"})
        self.assertIsNone(clean_signal("text"))
        self.assertIsNone(clean_signal({"x": "y" * 2000}))

    # ── AUTO-ACCEPT off: the host lets each one in ──
    def test_with_approve_one_knocks_and_the_host_answers(self):
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 4, approve=True)
        _, notes = self.parties.join(self.b, party.id)
        ops = {(who.id, m["op"]) for who, m in notes}
        self.assertEqual(ops, {(1, "knock"), (2, "waiting")})
        knock = next(m for who, m in notes if m["op"] == "knock")
        self.assertEqual((knock["who"]["id"], knock["who"]["nick"]), (2, "P2"))
        self.assertNotIn(2, party.members)                      # not in yet
        self.assertEqual(self.parties.join(self.b, party.id), ("busy", []))
        self.assertEqual(self.parties.answer(self.b, 2, True), [])   # only the host answers
        notes = self.parties.answer(self.a, 2, True)
        self.assertEqual({(who.id, m["op"]) for who, m in notes}, {(2, "joined"), (1, "member")})
        self.assertIn(2, party.members)
        # Declined.
        self.parties.join(self.c, party.id)
        notes = self.parties.answer(self.a, 3, False)
        self.assertEqual([(who.id, m["op"], m.get("code")) for who, m in notes], [(3, "error", "declined")])
        self.assertNotIn(3, party.members)

    def test_a_knock_that_goes_away_and_the_host_leaving(self):
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 4, approve=True)
        self.parties.join(self.b, party.id)
        notes = self.parties.leave(self.b)                      # it gave up
        self.assertEqual([(who.id, m["op"], m["who"]) for who, m in notes], [(1, "knock-gone", 2)])
        self.assertEqual(self.parties.answer(self.a, 2, True), [])
        self.parties.join(self.c, party.id)
        notes = self.parties.leave(self.a)                      # the host leaves: the knocker hears it
        self.assertIn((3, "error", "gone"), [(who.id, m["op"], m.get("code")) for who, m in notes])
        self.assertEqual(self.parties.knocking, {})
        # Without approve (the default, AUTO-ACCEPT on) it joins at once.
        party, _ = self.parties.open_party(self.a, "mame:kof98", "groovymame", 2)
        _, notes = self.parties.join(self.b, party.id)
        self.assertIn((2, "joined"), [(who.id, m["op"]) for who, m in notes])
        self.assertTrue(self.parties.set_approve(self.a, True))
        self.assertFalse(self.parties.set_approve(self.b, True))
        self.assertTrue(party.approve)

    def test_show_my_game_off_leaves_it_out_of_rooms_and_counts(self):
        self.hub.update(self.a, {"game": "mame:sf2ce", "state": "idle"})
        self.hub.update(self.b, {"game": "mame:sf2ce", "state": "idle", "show": False})
        self.assertEqual(self.hub.counts(), {"mame:sf2ce": {"players": 1, "looking": 0}})
        self.assertEqual([p["id"] for p in self.hub.room("mame:sf2ce")], [1])
        self.assertEqual(clean_presence({"show": False, "state": "idle"}), {"show": False, "state": "idle",
                                                                             "game": None, "emu": None,
                                                                             "pct": None, "rtt": None})
        self.assertNotIn("show", clean_presence({"show": "no"}))

    def test_a_party_opening_tells_who_has_its_game_among_the_favourites(self):
        d, e = player(4), player(5)
        for p in (d, e):
            self.hub.join(p)
        for p in (self.b, self.c, d, e):
            p.favourites = clean_favourites(["mame:sf2ce"])
        d.favourites = clean_favourites(["mame:kof98"])                 # another game
        self.hub.update(e, {"state": "playing"})                        # in a game now
        busy, _ = self.parties.open_party(self.c, "mame:xmen", "groovymame", 4)   # in its own party
        self.a.favourites = clean_favourites(["mame:sf2ce"])            # the host itself
        party, notes = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 4, approve=True)
        fans = [(who.id, m) for who, m in notes if m["op"] == "favourite"]
        self.assertEqual([who for who, _ in fans], [2])
        note = fans[0][1]
        self.assertEqual((note["party"], note["game"], note["host"]["id"], note["places"], note["max"], note["approve"]),
                         (party.id, "mame:sf2ce", 1, "1/4", 4, True))
        self.parties.leave(self.a)
        self.hub.update(self.a, {"show": False})                        # SHOW MY GAME off: no notice
        _, notes = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 4)
        self.assertFalse([m for _, m in notes if m["op"] == "favourite"])

    def test_who_got_the_notice_hears_over_when_the_party_takes_no_one_else(self):
        # 2026-12-19: a party of four whose host left after 19 s; the notice
        # stayed on the sonar and START led to THE PARTY IS OVER.
        d = player(4)
        self.hub.join(d)
        for p in (self.b, self.c, d):
            p.favourites = clean_favourites(["mame:sf2ce"])

        def over(notes):
            return sorted(who.id for who, m in notes if m["op"] == "over")
        # The host leaves: who was told (and is still online) hears it.
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 4)
        self.hub.leave(d)
        self.assertEqual(over(self.parties.leave(self.a)), [2, 3])
        # Full: the ones left out hear it, not the members.
        self.hub.join(d)
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 2)
        _, notes = self.parties.join(self.b, party.id)
        self.assertEqual(over(notes), [3, 4])
        self.assertEqual(over(self.parties.leave(self.a)), [])          # (told once)
        # The game started with no late joining: over; still open: nothing.
        party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 4)
        self.assertEqual(over(self.parties.lock(self.a, True)), [])
        self.assertEqual(over(self.parties.lock(self.a, False)), [2, 3, 4])

    def test_the_sonar_hears_of_more_parties_while_few_are_online(self):
        # The sonar (favourites sent with "wide"): up to 10 online, a party in
        # any game ("all"); up to 29, "genre" (the cabinet checks the genre);
        # from 30 on, its favourites only. The Matchmaker (no "wide"): favourites.
        from matchmaker import parties
        self.b.wide = True
        self.c.favourites = clean_favourites(["mame:kof98"])          # the Matchmaker, another game

        def told(n_online):
            while len(self.hub.players) < n_online:
                self.hub.join(player(len(self.hub.players) + 1))
            while len(self.hub.players) > n_online:
                self.hub.leave(list(self.hub.players.values())[-1])
            party, notes = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 4)
            self.parties.leave(self.a)
            return {who.id: m.get("scope") for who, m in notes if m["op"] == "favourite"}
        self.assertEqual(told(3), {2: "all"})
        self.assertEqual(told(parties.WIDE_ALL), {2: "all"})
        self.assertEqual(told(parties.WIDE_ALL + 1), {2: "genre"})
        self.assertEqual(told(parties.WIDE_GENRE), {2: "genre"})
        self.assertEqual(told(parties.WIDE_GENRE + 1), {})
        self.b.favourites = clean_favourites(["mame:sf2ce"])           # a favourite: no scope, any count
        self.assertEqual(told(parties.WIDE_GENRE + 1), {2: None})
        self.assertEqual(told(3), {2: None})

    def test_a_first_to_party_is_a_versus_of_two_and_everyone_knows_its_n(self):
        self.b.favourites = clean_favourites(["mame:sf2ce"])
        party, notes = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 4, ft=7)
        self.assertEqual((party.ft, party.max), (7, 2))                 # first to 7: two cabinets
        opened = next(m for _, m in notes if m["op"] == "opened")
        notice = next(m for _, m in notes if m["op"] == "favourite")
        self.assertEqual((opened["ft"], notice["ft"], self.a.info["ft"]), (7, 7, 7))
        _, notes = self.parties.join(self.b, party.id)
        joined = next(m for who, m in notes if m["op"] == "joined")
        self.assertEqual((joined["ft"], self.b.info["ft"]), (7, 7))
        self.parties.leave(self.a)
        self.assertIsNone(self.b.info["ft"])
        for bad in (2, 16, -1, "5", True, None, 5.0):                    # not 0 nor 3..15: no FT
            party, _ = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 4, ft=bad)
            self.assertEqual((party.ft, party.max), (None, 4), bad)

    def test_the_history_is_the_last_fifty_different_games_newest_first(self):
        t = [1000.0]
        store = Store(":memory:", clock=lambda: t[0])
        cab, _, _ = store.register("a" * 64, "MANGO", "10.0.0.1")
        for game in ("mame:sf2ce", "mame:kof98", "mame:sf2ce"):        # sf2ce again: it goes back on top
            t[0] += 1
            store.played(cab, game)
        self.assertEqual(store.history(cab), ["mame:sf2ce", "mame:kof98"])
        for i in range(60):
            t[0] += 1
            store.played(cab, "mame:g%02d" % i)
        hist = store.history(cab)
        self.assertEqual((len(hist), hist[0], hist[-1]), (50, "mame:g59", "mame:g10"))
        self.assertEqual(store.last_played(cab)[0], "mame:g59")

    def test_on_the_radar_a_player_in_a_game_of_its_own_gets_the_notice(self):
        self.b.favourites = self.c.favourites = clean_favourites(["mame:sf2ce"])
        self.hub.update(self.b, clean_presence({"state": "playing", "game": "mame:kof98", "radar": True}))
        self.hub.update(self.c, clean_presence({"state": "playing", "game": "mame:kof98"}))   # the Matchmaker's game
        _, notes = self.parties.open_party(self.a, "mame:sf2ce", "groovymame", 4)
        self.assertEqual([who.id for who, m in notes if m["op"] == "favourite"], [2])
        self.assertEqual(self.hub.counts()["mame:kof98"]["players"], 2)       # what it plays: the counts
        self.assertNotIn("radar", clean_presence({"radar": "yes"}))

    def test_playing_the_party_s_game_alone_on_the_radar_gets_the_notice(self):
        d = player(4)
        self.hub.join(d)
        self.hub.update(self.b, clean_presence({"state": "playing", "game": "mame:kungfum", "radar": True}))
        self.hub.update(self.c, clean_presence({"state": "playing", "game": "mame:kungfum"}))  # the Matchmaker's game
        self.hub.update(d, clean_presence({"state": "playing", "game": "mame:kof98", "radar": True}))  # another game
        _, notes = self.parties.open_party(self.a, "mame:kungfum", "groovymame", 2)
        self.assertEqual([who.id for who, m in notes if m["op"] == "favourite"], [2])

    def test_join_on_one_playing_alone_calls_it_and_it_comes_in_with_no_knock(self):
        d = player(4)
        self.hub.join(d)
        self.hub.update(self.b, clean_presence({"state": "playing", "game": "mame:kungfum", "radar": True}))
        self.hub.update(d, clean_presence({"state": "playing", "game": "mame:kof98", "radar": True}))
        self.assertEqual(self.parties.invite(self.a, 2), "party")             # no party yet
        party, _ = self.parties.open_party(self.a, "mame:kungfum", "groovymame", 2, approve=True)
        self.assertEqual(self.parties.invite(self.a, 4), "busy")              # another game
        self.assertEqual(self.parties.invite(self.a, 3), "busy")              # not playing alone
        self.assertEqual(self.parties.invite(self.a, 99), "gone")
        notes = self.parties.invite(self.a, 2)
        call = next(m for who, m in notes if who is self.b)
        self.assertEqual((call["op"], call["party"], call["game"], call["host"]["id"], call["places"]),
                         ("invite", party.id, "mame:kungfum", 1, "1/2"))
        self.assertEqual(next(m for who, m in notes if who is self.a), {"t": "party", "op": "invited", "to": 2})
        self.assertEqual(self.parties.accept(self.b, party.id),
                         [(self.a, {"t": "party", "op": "accepted", "who": 2})])
        self.assertEqual(self.parties.accept(d, party.id), [])               # not called
        joined, notes = self.parties.join(self.b, party.id)                  # approve on, but called: no knock
        self.assertIs(joined, party)
        self.assertIn(2, party.members)
        self.assertFalse([m for _, m in notes if m["op"] == "knock"])

    def test_favourites_are_game_ids_at_most_two_hundred(self):
        games = ["mame:g%d" % i for i in range(260)]
        self.assertEqual(len(clean_favourites(games)), 200)
        self.assertEqual(clean_favourites(["mame:sf2ce", "mame:sf2ce", "Not A Game", 7]), {"mame:sf2ce"})
        self.assertEqual(clean_favourites("mame:sf2ce"), frozenset())


class FakeCloudflare:
    def __init__(self):
        self.calls = 0

    def __call__(self, key_id, token, ttl):
        self.calls += 1
        return {"iceServers": [{"urls": ["stun:stun.cloudflare.com:3478"]},
                               {"urls": ["turn:turn.cloudflare.com:3478?transport=udp",
                                         "turns:turn.cloudflare.com:443?transport=tcp"],
                                "username": "u%d" % self.calls, "credential": "c%d" % self.calls}]}


class TurnRuleTests(unittest.IsolatedAsyncioTestCase):
    async def test_off_without_a_key(self):
        t = turn.Turn(Store(":memory:"))
        with self.assertRaises(turn.TurnError) as e:
            await t.credentials(1)
        self.assertEqual(e.exception.code, "off")

    async def test_the_turn_urls_of_the_answer(self):
        t = turn.Turn(Store(":memory:"), "k", "t", fetch=FakeCloudflare())
        ice = await t.credentials(1)
        self.assertEqual(ice["urls"], ["turn:turn.cloudflare.com:3478?transport=udp",
                                       "turns:turn.cloudflare.com:443?transport=tcp"])
        self.assertEqual((ice["username"], ice["ttl"]), ("u1", turn.TTL))

    async def test_the_old_answer_shape_too(self):
        old = {"iceServers": {"urls": ["turn:turn.cloudflare.com:3478"], "username": "u", "credential": "c"}}
        self.assertEqual(turn.ice_of(old)["username"], "u")

    async def test_the_monthly_cap(self):
        st = Store(":memory:")
        t = turn.Turn(st, "k", "t", cap_gb=(turn.RESERVE * 2) / 10**9, fetch=FakeCloudflare())
        await t.credentials(1)
        await t.credentials(2)
        with self.assertRaises(turn.TurnError) as e:
            await t.credentials(3)
        self.assertEqual(e.exception.code, "cap")

    async def test_a_report_replaces_the_reserve_once(self):
        st = Store(":memory:")
        t = turn.Turn(st, "k", "t", fetch=FakeCloudflare())
        ice = await t.credentials(1)
        month = turn.month_of(t.clock())
        self.assertEqual(st.turn_bytes(month), turn.RESERVE)
        self.assertFalse(t.used(2, ice["username"], 10))          # not that cabinet's
        self.assertTrue(t.used(1, ice["username"], 1234))
        self.assertFalse(t.used(1, ice["username"], 1))            # only once
        self.assertEqual(st.turn_bytes(month), 1234)
        self.assertFalse(t.used(1, ice["username"], -5))

    async def test_a_report_never_beyond_what_a_credential_carries(self):
        st = Store(":memory:")
        t = turn.Turn(st, "k", "t", fetch=FakeCloudflare())
        ice = await t.credentials(1)
        t.used(1, ice["username"], 10**15)
        self.assertEqual(st.turn_bytes(turn.month_of(t.clock())), turn.TTL * turn.CEILING)

    async def test_credentials_per_cabinet_per_day(self):
        t = turn.Turn(Store(":memory:"), "k", "t", fetch=FakeCloudflare())
        for _ in range(turn.PER_DAY):
            await t.credentials(1)
        with self.assertRaises(turn.TurnError) as e:
            await t.credentials(1)
        self.assertEqual(e.exception.code, "daily")
        await t.credentials(2)

    async def test_cloudflare_down_is_fail(self):
        def broken(*a):
            raise OSError("down")
        t = turn.Turn(Store(":memory:"), "k", "t", fetch=broken)
        with self.assertRaises(turn.TurnError) as e:
            await t.credentials(1)
        self.assertEqual(e.exception.code, "fail")


class PartyServerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        loop = asyncio.get_running_loop()
        ready = loop.create_future()
        self.task = asyncio.create_task(app.run("127.0.0.1", 0, ":memory:", ready))
        self.server, ws_server = await asyncio.wait_for(ready, 5)
        self.cloudflare = FakeCloudflare()
        self.server.turn = turn.Turn(self.server.store, "k", "t", fetch=self.cloudflare)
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

    async def cabinet(self, nick, secret=None):
        ws = await connect(self.url, additional_headers={"CF-Connecting-IP": "10.1.%d.1" % secrets.randbelow(250)})
        await ws.send(json.dumps({"t": "hello", "v": 1, "secret": secret or secrets.token_hex(32), "nick": nick}))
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

    async def test_open_join_signal_and_close(self):
        host, host_id = await self.cabinet("MANGO")
        guest, guest_id = await self.cabinet("KIWI")
        await self.send(host, t="party", op="open", game="mame:sf2ce", emu="groovymame", max=2)
        opened = await self.next_of(host, "party", "opened")
        await self.send(guest, t="party", op="join", party=opened["party"])
        joined = await self.next_of(guest, "party", "joined")
        self.assertEqual((joined["host"]["id"], joined["host"]["nick"], joined["addr"]),
                         (host_id, "MANGO", "10.207.0.2"))
        told = await self.next_of(host, "party", "member")
        self.assertEqual(told["peer"]["id"], guest_id)
        await self.send(guest, t="signal", to=host_id, data={"key": "abc", "cands": [["stun", "203.0.113.5", 40000]]})
        sig = await self.next_of(host, "signal")
        self.assertEqual((sig["from"], sig["data"]["key"]), (guest_id, "abc"))
        await host.close()
        closed = await self.next_of(guest, "party", "closed")
        self.assertEqual(closed["party"], opened["party"])

    async def test_the_room_shows_the_party(self):
        host, _ = await self.cabinet("MANGO")
        watcher, _ = await self.cabinet("LYNX")
        await self.send(watcher, t="watch", game="mame:sf2ce")
        await self.send(host, t="party", op="open", game="mame:sf2ce", emu="groovymame", max=4)
        opened = await self.next_of(host, "party", "opened")
        room = await self.next_of(watcher, "room")
        while not room["players"]:
            room = await self.next_of(watcher, "room")
        p = room["players"][0]
        self.assertEqual((p["group"], p["kind"], p["score"], p["open"], p["host"]),
                         (opened["party"], "party", "1/4", True, True))

    async def test_a_cabinet_cannot_fake_a_group(self):
        a, _ = await self.cabinet("MANGO")
        await self.send(a, t="presence", state="playing", game="mame:sf2ce", group="pfake", kind="match", score="5-0")
        await asyncio.sleep(0.2)
        info = next(iter(self.server.hub.players.values())).info
        self.assertEqual((info["group"], info["kind"], info["score"]), (None, None, None))

    async def test_no_signal_outside_a_party(self):
        a, _ = await self.cabinet("MANGO")
        b, b_id = await self.cabinet("KIWI")
        await self.send(a, t="signal", to=b_id, data={"key": "x"})
        with self.assertRaises(asyncio.TimeoutError):
            await self.next_of(b, "signal", timeout=0.5)

    async def test_relay_credentials_only_in_a_party(self):
        a, _ = await self.cabinet("MANGO")
        await self.send(a, t="turn")
        self.assertEqual((await self.next_of(a, "turn"))["error"], "party")
        await self.send(a, t="party", op="open", game="mame:sf2ce", emu="groovymame", max=2)
        await self.next_of(a, "party", "opened")
        await self.send(a, t="turn")
        got = await self.next_of(a, "turn")
        self.assertEqual(got["ice"]["username"], "u1")
        self.assertTrue(all(u.startswith(("turn:", "turns:")) for u in got["ice"]["urls"]))

    async def test_join_errors(self):
        a, _ = await self.cabinet("MANGO")
        await self.send(a, t="party", op="join", party="p999")
        self.assertEqual((await self.next_of(a, "party", "error"))["code"], "gone")
        await self.send(a, t="party", op="open", game="BAD GAME", emu="groovymame", max=2)
        self.assertEqual((await self.next_of(a, "party", "error"))["code"], "bad")

    async def test_the_same_cabinet_again_ends_its_old_party(self):
        secret = secrets.token_hex(32)
        host, _ = await self.cabinet("MANGO", secret)
        guest, _ = await self.cabinet("KIWI")
        await self.send(host, t="party", op="open", game="mame:sf2ce", emu="groovymame", max=2)
        opened = await self.next_of(host, "party", "opened")
        await self.send(guest, t="party", op="join", party=opened["party"])
        await self.next_of(guest, "party", "joined")
        await self.cabinet("MANGO", secret)
        await self.next_of(guest, "party", "closed")
        self.assertEqual(self.server.parties.by_id, {})

    async def test_a_knock_carries_the_card_and_playing_keeps_the_last_game(self):
        host, host_id = await self.cabinet("MANGO")
        guest, guest_id = await self.cabinet("KIWI")
        self.server.store.played(guest_id, "mame:kof98")          # what it played before
        self.server.store.add_result(guest_id, "mame:sf2ce", True)   # one win in this game...
        self.server.store.add_result(guest_id, "mame:kof98", False)  # ...and a loss in another
        await self.send(host, t="party", op="open", game="mame:sf2ce", emu="groovymame", max=2, approve=True)
        opened = await self.next_of(host, "party", "opened")
        await self.send(guest, t="party", op="join", party=opened["party"])
        waiting = await self.next_of(guest, "party", "waiting")
        self.assertEqual(waiting["host"]["id"], host_id)
        knock = await self.next_of(host, "party", "knock")
        who = knock["who"]
        self.assertEqual((who["id"], who["nick"], who["last_game"]), (guest_id, "KIWI", "mame:kof98"))
        # The record is the one of the party's game only.
        self.assertEqual((who["record_game"], who["wins"], who["losses"], who["matches"]), ("mame:sf2ce", 1, 0, 1))
        self.assertIsInstance(who["since"], int)
        await self.send(host, t="party", op="answer", who=guest_id, ok=True)
        await self.next_of(guest, "party", "joined")
        await self.send(guest, t="presence", state="playing")
        for _ in range(100):
            if (self.server.store.last_played(guest_id) or ("",))[0] == "mame:sf2ce":
                break
            await asyncio.sleep(0.02)
        self.assertEqual(self.server.store.last_played(guest_id)[0], "mame:sf2ce")

    async def test_the_history_comes_after_the_profile_and_when_a_game_starts(self):
        secret = secrets.token_hex(32)
        ws, cab_id = await self.cabinet("MANGO", secret)
        self.assertEqual((await self.next_of(ws, "history"))["games"], [])
        await self.send(ws, t="presence", state="playing", game="mame:sf2ce", emu="groovymame")
        self.assertEqual((await self.next_of(ws, "history"))["games"], ["mame:sf2ce"])
        await ws.close()
        again, _ = await self.cabinet("MANGO", secret)                 # the same identity, later
        self.assertEqual((await self.next_of(again, "history"))["games"], ["mame:sf2ce"])

    async def test_the_favourites_of_a_cabinet_bring_the_notice_of_a_party(self):
        host, host_id = await self.cabinet("MANGO")
        fan, _ = await self.cabinet("KIWI")
        await self.send(fan, t="favourites", games=["mame:kof98", "mame:sf2ce"])
        await self.send(fan, t="ping", n=1)
        await self.next_of(fan, "pong")                               # (the favourites are in)
        await self.send(host, t="party", op="open", game="mame:sf2ce", emu="groovymame", max=2)
        note = await self.next_of(fan, "party", "favourite")
        self.assertEqual((note["game"], note["host"]["id"], note["places"]), ("mame:sf2ce", host_id, "1/2"))
        await self.send(fan, t="party", op="join", party=note["party"])
        await self.next_of(fan, "party", "joined")


if __name__ == "__main__":
    unittest.main()
