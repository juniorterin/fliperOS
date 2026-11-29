"""Tests of the duels (phase 3): the cards, the fist bumps and the duel when
two meet, on their own and then on a real server with WebSocket clients.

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

    def look(self, p, game="mame:sf2ce"):
        self.hub.update(p, {"state": "looking", "game": game, "emu": "mame"})

    def test_the_cards_of_a_page_are_who_looks_for_a_duel_in_its_games(self):
        self.look(self.a)
        self.look(self.b, "hbmame:sf2ce")                               # another page
        self.look(self.c)
        self.hub.update(self.c, {"show": False})                        # SHOW MY GAME off
        viewer = player(4)
        self.hub.join(viewer)
        self.assertEqual([c["nick"] for c in self.duels.cards(viewer, "mame")], ["MANGO"])
        self.assertEqual(self.duels.cards(self.a, "mame"), [])          # not one's own card
        self.assertEqual(self.duels.cards(viewer, "bad page!"), [])
        self.parties.open_party(self.a, "mame:sf2ce", "mame", 2)        # in a party: no card
        self.assertEqual(self.duels.cards(viewer, "mame"), [])

    def test_a_fist_bump_tells_the_other_one_and_the_sender_looks_for_that_game(self):
        self.look(self.a)
        notes = self.duels.fist(self.b, self.a.id, "mame:sf2ce")
        to_a = next(m for who, m in notes if who is self.a)
        self.assertEqual((to_a["op"], to_a["game"], to_a["from"]["nick"], to_a["from"]["card_for"]),
                         ("fist", "mame:sf2ce", "KIWI", self.a.id))
        self.assertEqual(next(m for who, m in notes if who is self.b)["op"], "sent")
        self.assertEqual((self.b.info["state"], self.b.info["game"]), ("looking", "mame:sf2ce"))

    def test_two_fist_bumps_are_a_duel_of_two_in_ft5_and_p1_is_the_first(self):
        fan = player(5)
        self.hub.join(fan)
        fan.favourites = clean_favourites(["mame:sf2ce"])
        self.look(self.a)
        self.duels.fist(self.b, self.a.id, "mame:sf2ce")                # KIWI first: P1
        notes = self.duels.fist(self.a, self.b.id, "mame:sf2ce")
        starts = [(who, m) for who, m in notes if m.get("op") == "start"]
        self.assertEqual(sorted(who.id for who, _ in starts), [1, 2])
        start = starts[0][1]
        self.assertEqual((start["p1"]["nick"], start["p2"]["nick"], start["ft"], start["game"]),
                         ("KIWI", "MANGO", duels.DUEL_FT, "mame:sf2ce"))
        opened = next(m for who, m in notes if m.get("op") == "opened")
        joined = next(m for who, m in notes if m.get("op") == "joined")
        self.assertEqual((opened["ft"], opened["max"], joined["ft"]), (5, 2, 5))
        party = self.parties.party_of(self.b)
        self.assertIs(party.host, self.b)
        self.assertIs(self.parties.party_of(self.a), party)
        self.assertFalse([m for _, m in notes if m.get("op") == "favourite"])   # full at once: no notice
        self.assertFalse([m for _, m in notes if m.get("op") == "fist-gone"])   # (their own fists: no blink)
        self.assertEqual(self.duels.fists, {})
        self.assertEqual(self.duels.cards(self.c, "mame"), [])             # both in the duel: no cards

    def test_a_fist_bump_goes_when_its_sender_stops_looking_or_waits_too_long(self):
        self.look(self.a)
        self.duels.fist(self.b, self.a.id, "mame:sf2ce")
        gone = self.duels.withdraw(self.b)
        self.assertEqual([(who.id, m["op"], m["from"]) for who, m in gone], [(1, "fist-gone", 2)])
        self.look(self.b)
        self.duels.fist(self.b, self.a.id, "mame:sf2ce")
        self.t[0] += duels.FIST_TTL + 1                                   # ten minutes later
        notes = self.duels.fist(self.a, self.b.id, "mame:sf2ce")
        self.assertFalse([m for _, m in notes if m.get("op") == "start"])   # it expired: no duel

    def test_who_is_not_looking_or_is_busy_gets_no_fist_bump(self):
        notes = self.duels.fist(self.b, self.a.id, "mame:sf2ce")          # MANGO is not looking
        self.assertEqual(notes, [(self.b, {"t": "duel", "op": "error", "code": "gone"})])
        self.assertEqual(self.duels.fist(self.b, self.b.id, "mame:sf2ce")[0][1]["code"], "gone")
        self.assertEqual(self.duels.fist(self.b, 99, "mame:sf2ce")[0][1]["code"], "gone")
        self.look(self.a)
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

    async def test_from_the_card_to_the_duel(self):
        mango, mango_id = await self.cabinet("MANGO")
        kiwi, kiwi_id = await self.cabinet("KIWI")
        self.server.store.add_result(mango_id, "mame:sf2ce", True)
        await self.send(mango, t="presence", state="looking", game="mame:sf2ce", emu="mame")
        await self.send(kiwi, t="ping", n=1)
        await self.next_of(kiwi, "pong")
        for _ in range(50):
            await self.send(kiwi, t="cards", page="mame")
            cards = (await self.next_of(kiwi, "cards"))["players"]
            if cards:
                break
            await asyncio.sleep(0.02)
        card = cards[0]
        self.assertEqual((card["nick"], card["game"], card["record"], card["vs"]),
                         ("MANGO", "mame:sf2ce", {"matches": 1, "wins": 1, "losses": 0}, [0, 0]))
        await self.send(kiwi, t="duel", op="fist", to=mango_id, game="mame:sf2ce")
        fist = await self.next_of(mango, "duel", "fist")
        self.assertEqual(fist["from"]["nick"], "KIWI")
        await self.send(mango, t="duel", op="fist", to=kiwi_id, game="mame:sf2ce")
        start = await self.next_of(mango, "duel", "start")
        self.assertEqual((start["p1"]["id"], start["p2"]["id"], start["ft"]), (kiwi_id, mango_id, 5))
        opened = await self.next_of(kiwi, "party", "opened")             # KIWI sent the first: P1, the host
        joined = await self.next_of(mango, "party", "joined")
        self.assertEqual((opened["ft"], joined["ft"], joined["host"]["id"]), (5, 5, kiwi_id))


if __name__ == "__main__":
    unittest.main()
