"""Tests of the duels (phase 3): the cards (the favourites with a FT), the
fist bumps and the duel when two meet, on their own and then on a real server with WebSocket clients.

    docker run --rm -v "$PWD:/w" -w /w/server/matchmaker python:3.12-slim \\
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

from matchmaker import app, duels  # noqa: E402
from matchmaker.duels import Duels  # noqa: E402
from matchmaker.hub import Hub, Player, clean_favourites  # noqa: E402
from matchmaker.parties import Parties  # noqa: E402


def player(n, nick=None):
    return Player(n, nick or "P%d" % n, "000%d" % n, None)


class DuelRuleTests(unittest.TestCase):
    def setUp(self):
        self.t = [1000.0]
        self.hub = Hub()
        self.parties = Parties(self.hub)
        self.duels = Duels(self.hub, self.parties, lambda: self.t[0],
                           lambda p, game, viewer=None: dict(p.public(), game=game, card_for=viewer.id if viewer else None))
        self.a, self.b, self.c = player(1, "MANGO"), player(2, "KIWI"), player(3, "LYNX")
        for p in (self.a, self.b, self.c):
            self.hub.join(p)

    def fav(self, p, **games):
        """Its favourites with a FT (the duel cards): fav(p, sf2ce=7) is mame:sf2ce in FT7."""
        p.duels = duels.clean_duels({"mame:" + g: ft for g, ft in games.items()})
        p.favourites = clean_favourites(list(p.duels))

    def test_the_duels_are_the_favourites_with_a_ft_0_or_3_to_15(self):
        self.assertEqual(duels.clean_duels({"mame:sf2ce": 7, "mame:kof98": 0, "mame:xmen": 2, "mame:garou": 16,
                                            "MAME SF2": 5, "mame:rbff2": True, "mame:ssf2t": "5"}),
                         {"mame:sf2ce": 7, "mame:kof98": 0})
        self.assertEqual(duels.clean_duels(["mame:sf2ce"]), {})
        self.assertEqual(len(duels.clean_duels({"mame:g%d" % i: 5 for i in range(80)})), duels.DUELS_MAX)

    def test_the_cards_of_a_page_are_the_free_players_favourites_with_a_ft(self):
        self.fav(self.a, sf2ce=7, kof98=0)
        self.b.duels = duels.clean_duels({"hbmame:sf2ce": 5})            # another page
        self.fav(self.c, sf2ce=5)
        self.hub.update(self.c, {"show": False})                        # SHOW MY GAME off: no card
        viewer = player(4)
        self.hub.join(viewer)
        self.assertEqual([(c["nick"], c["game"], c["ft"]) for c in self.duels.cards(viewer, "mame")],
                         [("MANGO", "mame:kof98", 0), ("MANGO", "mame:sf2ce", 7)])
        self.fav(viewer, sf2ce=5)                                       # the viewer's own favourites first
        self.assertEqual([c["game"] for c in self.duels.cards(viewer, "mame")], ["mame:sf2ce", "mame:kof98"])
        self.assertEqual([c["nick"] for c in self.duels.cards(self.a, "mame")], ["P4"])   # not one's own card
        self.assertEqual(self.duels.cards(viewer, "bad page!"), [])
        self.assertEqual(self.hub.counts()["mame:sf2ce"], {"players": 0, "looking": 2})   # MANGO and P4 (LYNX hides)
        self.hub.update(self.a, {"state": "playing"})                   # playing: no card
        self.assertEqual(self.duels.cards(viewer, "mame"), [])
        self.hub.update(self.a, {"state": "idle"})
        self.parties.open_party(self.a, "mame:sf2ce", "mame", 2)        # in a party: no card
        self.assertEqual(self.duels.cards(viewer, "mame"), [])
        self.assertEqual(self.hub.counts()["mame:sf2ce"]["looking"], 1)          # P4 only

    def test_a_fist_bump_calls_the_card_owner_in_its_ft(self):
        self.fav(self.a, sf2ce=7)
        notes = self.duels.fist(self.b, self.a.id, "mame:sf2ce")
        to_a = next(m for who, m in notes if who is self.a)
        self.assertEqual((to_a["op"], to_a["game"], to_a["ft"], to_a["from"]["nick"], to_a["from"]["card_for"]),
                         ("fist", "mame:sf2ce", 7, "KIWI", self.a.id))
        self.assertEqual(next(m for who, m in notes if who is self.b)["op"], "sent")
        self.assertEqual(self.b.info["state"], "idle")                  # the sender is not a card for it

    def test_the_fist_back_is_the_duel_in_the_cards_ft_and_p1_is_the_first(self):
        fan = player(5)
        self.hub.join(fan)
        fan.favourites = clean_favourites(["mame:sf2ce"])
        self.fav(self.a, sf2ce=7)
        self.duels.fist(self.b, self.a.id, "mame:sf2ce")                # KIWI first: P1
        notes = self.duels.fist(self.a, self.b.id, "mame:sf2ce")        # MANGO answers (KIWI has no card)
        starts = [(who, m) for who, m in notes if m.get("op") == "start"]
        self.assertEqual(sorted(who.id for who, _ in starts), [1, 2])
        start = starts[0][1]
        self.assertEqual((start["p1"]["nick"], start["p2"]["nick"], start["ft"], start["game"]),
                         ("KIWI", "MANGO", 7, "mame:sf2ce"))
        opened = next(m for who, m in notes if m.get("op") == "opened")
        joined = next(m for who, m in notes if m.get("op") == "joined")
        self.assertEqual((opened["ft"], opened["max"], joined["ft"]), (7, 2, 7))
        party = self.parties.party_of(self.b)
        self.assertIs(party.host, self.b)
        self.assertIs(self.parties.party_of(self.a), party)
        self.assertFalse([m for _, m in notes if m.get("op") == "favourite"])   # full at once: no notice
        self.assertFalse([m for _, m in notes if m.get("op") == "fist-gone"])   # (their own fists: no blink)
        self.assertEqual(self.duels.fists, {})
        self.assertEqual(self.duels.cards(self.c, "mame"), [])             # both in the duel: no cards

    def test_a_free_play_duel_has_no_end_but_is_still_a_versus_of_two(self):
        self.fav(self.a, sf2ce=0)
        self.duels.fist(self.b, self.a.id, "mame:sf2ce")
        notes = self.duels.fist(self.a, self.b.id, "mame:sf2ce")
        opened = next(m for who, m in notes if m.get("op") == "opened")
        self.assertEqual((opened["ft"], opened["max"]), (0, 2))
        party, _ = self.parties.open_party(self.c, "mame:kof98", "mame", 4, ft=0)
        self.assertEqual((party.ft, party.max), (0, 2))

    def test_a_fist_bump_goes_when_its_sender_goes_into_a_party_or_waits_too_long(self):
        self.fav(self.a, sf2ce=7)
        self.duels.fist(self.b, self.a.id, "mame:sf2ce")
        gone = self.duels.withdraw(self.b)
        self.assertEqual([(who.id, m["op"], m["from"]) for who, m in gone], [(1, "fist-gone", 2)])
        self.duels.fist(self.b, self.a.id, "mame:sf2ce")
        self.t[0] += duels.FIST_TTL + 1                                   # ten minutes later
        notes = self.duels.fist(self.a, self.b.id, "mame:sf2ce")
        self.assertEqual(notes[0][1], {"t": "duel", "op": "error", "code": "gone"})   # expired; KIWI has no card

    def test_who_has_no_card_or_is_busy_gets_no_fist_bump(self):
        notes = self.duels.fist(self.b, self.a.id, "mame:sf2ce")          # MANGO has no card there
        self.assertEqual(notes, [(self.b, {"t": "duel", "op": "error", "code": "gone"})])
        self.assertEqual(self.duels.fist(self.b, self.b.id, "mame:sf2ce")[0][1]["code"], "gone")
        self.assertEqual(self.duels.fist(self.b, 99, "mame:sf2ce")[0][1]["code"], "gone")
        self.fav(self.a, sf2ce=7)
        self.parties.open_party(self.b, "mame:kof98", "mame", 2)
        self.assertEqual(self.duels.fist(self.b, self.a.id, "mame:sf2ce")[0][1]["code"], "busy")


class DuelServerTests(unittest.IsolatedAsyncioTestCase):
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
        ws = await connect(self.url, additional_headers={"CF-Connecting-IP": "10.2.%d.1" % secrets.randbelow(250)})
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

    async def test_from_the_favourite_to_the_duel(self):
        mango, mango_id = await self.cabinet("MANGO")
        kiwi, kiwi_id = await self.cabinet("KIWI")
        self.server.store.add_result(mango_id, "mame:sf2ce", True)
        await self.send(mango, t="favourites", games=["mame:sf2ce", "mame:xmen"], duels={"mame:sf2ce": 7})
        await self.send(kiwi, t="ping", n=1)
        await self.next_of(kiwi, "pong")
        for _ in range(50):
            await self.send(kiwi, t="cards", page="mame")
            cards = (await self.next_of(kiwi, "cards"))["players"]
            if cards:
                break
            await asyncio.sleep(0.02)
        card = cards[0]
        self.assertEqual((card["nick"], card["game"], card["ft"], card["record"], card["vs"]),
                         ("MANGO", "mame:sf2ce", 7, {"matches": 1, "wins": 1, "losses": 0}, [0, 0]))
        self.assertEqual(len(cards), 1)                                  # xmen: no FT, no card
        await self.send(kiwi, t="duel", op="fist", to=mango_id, game="mame:sf2ce")
        fist = await self.next_of(mango, "duel", "fist")
        self.assertEqual((fist["from"]["nick"], fist["ft"]), ("KIWI", 7))
        await self.send(mango, t="duel", op="fist", to=kiwi_id, game="mame:sf2ce")
        start = await self.next_of(mango, "duel", "start")
        self.assertEqual((start["p1"]["id"], start["p2"]["id"], start["ft"]), (kiwi_id, mango_id, 7))
        opened = await self.next_of(kiwi, "party", "opened")             # KIWI sent the first: P1, the host
        joined = await self.next_of(mango, "party", "joined")
        self.assertEqual((opened["ft"], joined["ft"], joined["host"]["id"]), (7, 7, kiwi_id))

if __name__ == "__main__":
    unittest.main()
