"""Tests of the admin area (adminweb.py, access.py, stats.py): the Cloudflare
Access token checked again by the server, the page, and what the admin sees
and does on a real server with real cabinets.

    docker run --rm -v "$PWD:/w" -w /w/server/matchmaker python:3.12-slim \\
        sh -c "pip install -q -r requirements.txt && python -m unittest discover -s tests -v"
"""
import asyncio
import base64
import json
import os
import secrets
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from cryptography.hazmat.primitives import hashes  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import padding, rsa  # noqa: E402
from websockets.asyncio.client import connect  # noqa: E402

from matchmaker import app, stats  # noqa: E402
from matchmaker.access import HEADER, Access  # noqa: E402
from matchmaker.store import Store  # noqa: E402

TEAM, AUD, EMAIL, ORIGIN = "fliperos-test", "aud-tag-1", "admin@example.com", "https://admin.example"


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


class Keys:
    """A team's signing key, as Cloudflare Access would have it."""

    def __init__(self, kid="k1"):
        self.kid = kid
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def jwk(self):
        n = self.key.public_key().public_numbers()
        return {"kid": self.kid, "kty": "RSA", "alg": "RS256", "e": b64(n.e.to_bytes(3, "big")),
                "n": b64(n.n.to_bytes((n.n.bit_length() + 7) // 8, "big"))}

    def token(self, email=EMAIL, aud=AUD, exp=None, iss=None, alg="RS256"):
        head = b64(json.dumps({"alg": alg, "kid": self.kid, "typ": "JWT"}).encode())
        body = b64(json.dumps({"aud": [aud], "email": email, "exp": exp or time.time() + 3600,
                               "iat": time.time(), "iss": iss or "https://%s.cloudflareaccess.com" % TEAM,
                               "type": "app"}).encode())
        sig = self.key.sign((head + "." + body).encode(), padding.PKCS1v15(), hashes.SHA256())
        return head + "." + body + "." + b64(sig)


class JWKS:
    def __init__(self, *keys):
        self.keys, self.calls = list(keys), 0

    def __call__(self, url):
        self.calls += 1
        return {"keys": [k.jwk() for k in self.keys]}


def access(jwks, **kw):
    return Access(kw.get("team", TEAM), kw.get("aud", AUD), kw.get("emails", [EMAIL]), ORIGIN, fetch=jwks)


class AccessTests(unittest.IsolatedAsyncioTestCase):
    async def test_a_good_token_and_the_bad_ones(self):
        k = Keys()
        a = access(JWKS(k))
        self.assertEqual(await a.email(k.token()), EMAIL)
        self.assertEqual(await a.email(k.token(email="ADMIN@example.com")), EMAIL)
        self.assertIsNone(await a.email(None))
        self.assertIsNone(await a.email("x.y.z"))
        self.assertIsNone(await a.email(k.token(aud="other-app")))
        self.assertIsNone(await a.email(k.token(exp=time.time() - 3600)))
        self.assertIsNone(await a.email(k.token(email="someone@example.com")))
        self.assertIsNone(await a.email(k.token(iss="https://evil.cloudflareaccess.com")))
        self.assertIsNone(await a.email(k.token(alg="none")))
        forged = Keys()                    # same kid, another key: the signature fails
        self.assertIsNone(await a.email(forged.token()))

    async def test_a_new_key_fetches_the_keys_again(self):
        k1, k2 = Keys("k1"), Keys("k2")
        jwks = JWKS(k1)
        a = access(jwks)
        self.assertEqual(await a.email(k1.token()), EMAIL)
        jwks.keys.append(k2)
        a.fetched -= 60                    # past REFETCH_GAP
        self.assertEqual(await a.email(k2.token()), EMAIL)
        self.assertEqual(jwks.calls, 2)

    async def test_without_the_settings_nobody_gets_in(self):
        k = Keys()
        for kw in ({"team": ""}, {"aud": ""}, {"emails": []}):
            self.assertIsNone(await access(JWKS(k), **kw).email(k.token()), kw)

    def test_the_origin(self):
        a = access(JWKS())
        self.assertTrue(a.origin_ok(ORIGIN))
        self.assertFalse(a.origin_ok("https://evil.example"))
        self.assertFalse(a.origin_ok(None))


class AdminServerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.keys = Keys()
        loop = asyncio.get_running_loop()
        ready = loop.create_future()
        self.task = asyncio.create_task(app.run("127.0.0.1", 0, ":memory:", ready, admin_port=0,
                                                access=access(JWKS(self.keys))))
        self.server, ws_server = await asyncio.wait_for(ready, 5)
        self.url = "ws://127.0.0.1:%d/ws" % ws_server.sockets[0].getsockname()[1]
        self.admin_port = self.server.admin_ws.sockets[0].getsockname()[1]
        self.open_ws = []
        self.n = 0

    async def asyncTearDown(self):
        for ws in self.open_ws:
            await ws.close()
        self.task.cancel()
        try:
            await self.task
        except asyncio.CancelledError:
            pass

    async def get(self, path, token=None):
        reader, writer = await asyncio.open_connection("127.0.0.1", self.admin_port)
        head = "GET %s HTTP/1.1\r\nHost: x\r\n" % path
        if token:
            head += "%s: %s\r\n" % (HEADER, token)
        writer.write((head + "\r\n").encode())
        await writer.drain()
        data = await asyncio.wait_for(reader.read(), 3)
        writer.close()
        return data

    async def cabinet(self, nick, secret=None):
        ws = await connect(self.url, additional_headers={"CF-Connecting-IP": "10.9.%d.1" % secrets.randbelow(250)})
        await ws.send(json.dumps({"t": "hello", "v": 1, "secret": secret or secrets.token_hex(32), "nick": nick,
                                  "conn": "cable"}))
        self.open_ws.append(ws)
        return ws, json.loads(await asyncio.wait_for(ws.recv(), 3))

    async def admin(self, token=None):
        ws = await connect("ws://127.0.0.1:%d/ws" % self.admin_port, origin=ORIGIN,
                           additional_headers={HEADER: token or self.keys.token()})
        self.open_ws.append(ws)
        return ws

    async def ask(self, ws, op, **args):
        self.n += 1
        await ws.send(json.dumps(dict(args, id=self.n, op=op)))

        async def find():
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("id") == self.n:
                    return msg
        return await asyncio.wait_for(find(), 3)

    async def next_of(self, ws, kind, op=None, timeout=3.0):
        async def find():
            while True:
                msg = json.loads(await ws.recv())
                if msg.get("t") == kind and (op is None or msg.get("op") == op):
                    return msg
        return await asyncio.wait_for(find(), timeout)

    async def test_the_page_only_with_the_token(self):
        self.assertIn(b" 403 ", (await self.get("/"))[:20])
        page = await self.get("/", self.keys.token())
        self.assertIn(b" 200 ", page[:20])
        self.assertIn(b"Content-Security-Policy: default-src 'self'", page)
        self.assertIn(b"text/html", page)
        self.assertIn(b" 200 ", (await self.get("/admin.js", self.keys.token()))[:20])
        self.assertIn(b" 404 ", (await self.get("/../app.py", self.keys.token()))[:20])

    async def test_the_websocket_wants_the_token_and_the_origin(self):
        with self.assertRaises(Exception):
            await connect("ws://127.0.0.1:%d/ws" % self.admin_port, origin=ORIGIN)
        with self.assertRaises(Exception):
            await connect("ws://127.0.0.1:%d/ws" % self.admin_port, origin="https://evil.example",
                          additional_headers={HEADER: self.keys.token()})
        ws = await self.admin()
        self.assertEqual((await self.next_of(ws, "live"))["t"], "live")
        self.assertEqual((await self.ask(ws, "nonsense"))["error"], "op")

    async def test_live_players_and_parties(self):
        host, h = await self.cabinet("MANGO")
        guest, g = await self.cabinet("KIWI")
        await host.send(json.dumps({"t": "party", "op": "open", "game": "mame:sf2ce", "emu": "groovymame", "max": 4}))
        opened = await self.next_of(host, "party", "opened")
        await guest.send(json.dumps({"t": "party", "op": "join", "party": opened["party"]}))
        await self.next_of(guest, "party", "joined")
        ws = await self.admin()
        live = (await self.ask(ws, "live"))["data"]
        self.assertEqual(sorted(p["nick"] for p in live["players"]), ["KIWI", "MANGO"])
        self.assertEqual(live["parties"][0]["game"], "mame:sf2ce")
        self.assertEqual(len(live["parties"][0]["members"]), 2)
        answer = await self.ask(ws, "close_party", party=opened["party"])
        self.assertTrue(answer["ok"])
        self.assertEqual((await self.next_of(host, "party", "closed"))["party"], opened["party"])
        self.assertEqual((await self.next_of(guest, "party", "closed"))["party"], opened["party"])
        self.assertEqual(self.server.parties.by_id, {})
        row = self.server.store.db.execute("SELECT * FROM party_log").fetchone()
        self.assertEqual((row["game"], json.loads(row["members"]), row["peak"]), ("mame:sf2ce", [h["id"], g["id"]], 2))
        self.assertIsNotNone(row["closed"])
        audit = (await self.ask(ws, "audit"))["data"]
        self.assertEqual((audit[0]["op"], audit[0]["who"]), ("close_party", EMAIL))

    async def test_kick_closes_and_keeps_it_out_for_a_while(self):
        s = secrets.token_hex(32)
        cab, c = await self.cabinet("MANGO", s)
        ws = await self.admin()
        answer = await self.ask(ws, "kick", who="MANGO#" + c["tag"], minutes=10)
        self.assertTrue(answer["ok"])
        with self.assertRaises(Exception):
            await self.next_of(cab, "never")
        self.assertEqual(cab.close_code, app.BANNED_CLOSE)
        _, again = await self.cabinet("MANGO", s)
        self.assertEqual(again["code"], "banned")
        self.assertAlmostEqual(again["until"], time.time() + 600, delta=30)
        self.assertTrue((await self.ask(ws, "unban", who=str(c["id"])))["data"]["unbanned"])
        _, back = await self.cabinet("MANGO", s)
        self.assertEqual(back["t"], "welcome")

    async def test_a_nickname_changes_at_once(self):
        s = secrets.token_hex(32)
        cab, c = await self.cabinet("MANGO", s)
        ws = await self.admin()
        self.assertEqual((await self.ask(ws, "nick", who=str(c["id"]), nick="porra"))["error"], "nick")
        self.assertEqual((await self.ask(ws, "nick", who=str(c["id"]), nick="player"))["data"]["nick"], "PLAYER")
        with self.assertRaises(Exception):
            await self.next_of(cab, "never")
        _, again = await self.cabinet("MANGO", s)
        self.assertEqual(again["nick"], "PLAYER")

    async def test_players_player_reports_bans_and_words(self):
        mango, m = await self.cabinet("MANGO")
        kiwi, k = await self.cabinet("KIWI")
        self.server.store.add_match("mame:sf2ce", m["id"], k["id"], k["id"], 3, 1)
        self.server.store.add_report(m["id"], k["id"], "cheat", "mame:sf2ce")
        ws = await self.admin()
        players = (await self.ask(ws, "players", text="ki"))["data"]
        self.assertEqual([p["nick"] for p in players], ["KIWI"])
        p = (await self.ask(ws, "player", who=str(k["id"])))["data"]
        self.assertTrue(p["online"])
        self.assertEqual(p["record"], {"mame:sf2ce": {"w": 1, "l": 0}})
        self.assertEqual(p["reports"][0]["reporter"]["nick"], "MANGO")
        self.assertEqual(len(p["sessions"]), 1)
        self.assertEqual((await self.ask(ws, "player", who="NOBODY#0000"))["error"], "who")
        reports = (await self.ask(ws, "reports"))["data"]
        self.assertEqual((reports[0]["nick"], reports[0]["reasons"]), ("KIWI", {"cheat": 1}))
        self.assertEqual((await self.ask(ws, "close_reports", who=str(k["id"])))["data"]["closed"], 1)
        self.assertEqual((await self.ask(ws, "reports"))["data"], [])
        self.assertTrue((await self.ask(ws, "ban", who=str(k["id"]), days=7, reason="cheat"))["ok"])
        bans = (await self.ask(ws, "bans"))["data"]
        self.assertEqual((bans[0]["nick"], bans[0]["reason"]), ("KIWI", "cheat"))
        self.assertEqual((await self.ask(ws, "word_add", word="bobo"))["data"], ["BOBO"])
        self.assertEqual((await self.ask(ws, "word_del", word="bobo"))["data"], [])
        self.assertEqual((await self.ask(ws, "ban", who=str(k["id"]), days="7"))["error"], "bad")

    async def test_the_overview_counts(self):
        await self.cabinet("MANGO")
        await self.cabinet("KIWI")
        self.server.take_sample()
        ws = await self.admin()
        o = (await self.ask(ws, "overview", tz=-3 * 3600))["data"]
        self.assertEqual(o["cabinets"]["total"], 2)
        self.assertEqual(o["cabinets"]["day"], 2)
        self.assertEqual(o["peak_today"], 2)
        self.assertEqual(o["days"][-1]["players"], 2)
        self.assertEqual(len(o["days"]), stats.CHART_DAYS)
        self.assertEqual(o["hours"][-1]["max"], 2)


    async def test_the_country_cloudflare_saw_is_the_players_flag(self):
        async def hello(secret, country):
            ws = await connect(self.url, additional_headers={"CF-Connecting-IP": "10.8.0.1", "CF-IPCountry": country})
            await ws.send(json.dumps({"t": "hello", "v": 1, "secret": secret, "nick": "TANGO", "conn": "cable"}))
            self.open_ws.append(ws)
            return json.loads(await asyncio.wait_for(ws.recv(), 3))["id"]
        secret = secrets.token_hex(32)
        cab = await hello(secret, "AR")
        ws = await self.admin()
        self.assertEqual((await self.ask(ws, "player", who=str(cab)))["data"]["country"], "AR")
        self.assertEqual((await self.ask(ws, "players", text="TANGO"))["data"][0]["country"], "AR")
        await hello(secret, "XX")                                     # (unknown: the last one stays)
        self.assertEqual((await self.ask(ws, "player", who=str(cab)))["data"]["country"], "AR")
        await hello(secret, "BR")
        self.assertEqual((await self.ask(ws, "player", who=str(cab)))["data"]["country"], "BR")
        self.assertIn(b"200 OK", (await self.get("/flags.woff2", self.keys.token()))[:20])

    async def test_the_parties_played_with_the_ping_between_the_two(self):
        _, a = await self.cabinet("MANGO")
        _, b = await self.cabinet("KIWI")
        _, c = await self.cabinet("LIMA")
        a, b, c = a["id"], b["id"], c["id"]
        store = self.server.store
        duel = store.party_opened("mame:sf2ce", "groovymame", 3, 2, a)
        store.party_members(duel, [a, b])
        store.party_played(duel)
        store.add_netstats(a, "mame:sf2ce", duel, {"net": {"rtt_med": 40, "rtt_max": 90, "waits": 5, "frames": 100},
                                                  "paths": [["direct", "stun", 41.5]], "conn": "cable"})
        store.add_netstats(b, "mame:sf2ce", duel, {"net": {"rtt_med": 50, "rtt_max": 70, "waits": 15, "frames": 100},
                                                  "paths": [["relay", None, 60]], "conn": "wifi"})
        store.add_match("mame:sf2ce", b, a, b, 3, 1)
        free = store.party_opened("mame:kof98", None, 0, 4, c)       # one of LIMA's, no network heard
        store.party_members(free, [c, a])
        store.party_played(free)
        store.party_opened("mame:mslug", None, 0, 2, c)              # never played: not in the history
        ws = await self.admin()
        got = (await self.ask(ws, "parties", days=30))["data"]["parties"]
        self.assertEqual([p["game"] for p in got], ["mame:kof98", "mame:sf2ce"])
        sf2 = got[1]
        self.assertEqual(sf2["ping"], 45.0)
        self.assertEqual(sf2["worst"], 90)
        mango, kiwi = sf2["players"]
        self.assertEqual((mango["nick"], mango["ping"], mango["path"], mango["conn"]), ("MANGO", 40, "direct/stun", "cable"))
        self.assertEqual((kiwi["path"], kiwi["waits"]), ("relay", 15))
        self.assertEqual(sf2["results"][0]["score"], [1, 3])        # in the order of the party's players
        self.assertEqual(sf2["results"][0]["winner"], b)
        self.assertIsNone(got[0]["ping"])
        self.assertEqual(got[0]["players"][0]["games"], 0)
        only = (await self.ask(ws, "parties", who=str(b)))["data"]["parties"]
        self.assertEqual([p["id"] for p in only], [duel])


class AdminClosedTests(unittest.IsolatedAsyncioTestCase):
    async def test_without_the_settings_the_admin_port_says_403(self):
        loop = asyncio.get_running_loop()
        ready = loop.create_future()
        task = asyncio.create_task(app.run("127.0.0.1", 0, ":memory:", ready, admin_port=0, access=Access()))
        server, _ = await asyncio.wait_for(ready, 5)
        port = server.admin_ws.sockets[0].getsockname()[1]
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        writer.write(("GET / HTTP/1.1\r\nHost: x\r\n%s: %s\r\n\r\n" % (HEADER, Keys().token())).encode())
        await writer.drain()
        self.assertIn(b" 403 ", (await asyncio.wait_for(reader.read(), 3))[:20])
        writer.close()
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


class StoreLogTests(unittest.TestCase):
    def test_sessions_samples_and_pruning(self):
        t = [1_000_000.0]
        store = Store(":memory:", clock=lambda: t[0])
        cab, _, _ = store.register("a" * 64, "MANGO", "1.2.3.4")
        sid = store.session_start(cab, "wifi")
        store.sample(1, 0, 0, 0)
        t[0] += 30
        store.close_open_sessions()          # a server that stopped: ends at the last sample
        row = store.db.execute("SELECT * FROM sessions WHERE id = ?", (sid,)).fetchone()
        self.assertEqual((row["end"], row["conn"]), (1_000_000.0, "wifi"))
        t[0] += 401 * 86400
        store.prune()
        self.assertEqual(store.db.execute("SELECT COUNT(*) FROM samples").fetchone()[0], 0)
        self.assertEqual(store.db.execute("SELECT COUNT(*) FROM signups").fetchone()[0], 0)

    def test_the_audit_names_the_cabinet(self):
        store = Store(":memory:")
        cab, _, tag = store.register("a" * 64, "MANGO")
        store.admin_log(EMAIL, "ban", cab, {"days": 7})
        store.admin_log(EMAIL, "word_add", "BOBO")
        rows = stats.audit(store.db)
        self.assertEqual((rows[0]["op"], rows[0]["name"]), ("word_add", None))
        self.assertEqual((rows[1]["name"], rows[1]["detail"]), ("MANGO#" + tag, {"days": 7}))


class FakeHTTP:
    """The Worker and GitHub: answers by URL, keeps every request."""

    def __init__(self, answers):
        self.answers, self.requests = answers, []

    def __call__(self, req, timeout=None):
        import io
        import urllib.error
        self.requests.append(req)
        for start, (code, body) in self.answers.items():
            if req.full_url.startswith(start):
                if code >= 400:
                    raise urllib.error.HTTPError(req.full_url, code, "x", {}, io.BytesIO(b""))
                return io.BytesIO(json.dumps(body).encode() if body is not None else b"")
        raise OSError("no route")


class PackagesTests(unittest.IsolatedAsyncioTestCase):
    """The page Pacotes: what the Telegram group's bot checked (packages.py), read from the Worker, and the moderator
    releasing or withdrawing one through the bot's workflow."""
    SHA = "ab" * 32
    URL = "https://verify.test"

    def admin(self, answers, token="gh-token", key="vk"):
        import contextlib
        import types
        from matchmaker.adminweb import Admin
        from matchmaker.packages import Packages

        class Opener(FakeHTTP):
            def __call__(self, req, timeout=None):
                return contextlib.nullcontext(super().__call__(req, timeout))

        http = Opener(answers)
        server = types.SimpleNamespace(store=Store(":memory:"))
        packages = Packages(self.URL, key, token, "owner/repo", opener=http)
        return Admin(server, None, packages=packages), http, server.store

    async def test_the_list_the_record_and_the_moderators_actions(self):
        record = {"sha256": self.SHA, "name": "Doom.fliperos-customgame.zip", "verdict": "review", "state": "held",
                  "request": json.dumps({"message_id": 55, "file_id": "F", "file_name": "Doom.fliperos-customgame.zip"})}
        admin, http, store = self.admin({self.URL + "/checks/" + self.SHA: (200, record),
                                         self.URL + "/checks": (200, {"checks": [{"sha256": self.SHA, "verdict": "review"}]}),
                                         "https://api.github.com/": (204, None)})
        listed = await admin.do(EMAIL, {"op": "packages"})
        self.assertEqual((listed["checks"][0]["sha256"], listed["can_act"]), (self.SHA, True))
        self.assertEqual(http.requests[0].get_header("X-fliperos-key"), "vk")        # o Worker so mostra com o segredo
        self.assertEqual((await admin.do(EMAIL, {"op": "package", "sha": self.SHA}))["name"], "Doom.fliperos-customgame.zip")
        # Liberar: o workflow do robo com o pedido guardado e approve.
        done = await admin.do(EMAIL, {"op": "pkg_approve", "sha": self.SHA})
        self.assertEqual(done["name"], "Doom.fliperos-customgame.zip")
        gh = http.requests[-1]
        self.assertEqual(gh.full_url, "https://api.github.com/repos/owner/repo/actions/workflows/telegram-customgame.yml/dispatches")
        self.assertEqual(gh.get_header("Authorization"), "Bearer gh-token")
        body = json.loads(gh.data)
        self.assertEqual((body["ref"], body["inputs"]["approve"]), ("main", "true"))
        self.assertEqual(json.loads(body["inputs"]["payload"])["message_id"], 55)
        # Retirar: o sha256 e o motivo.
        await admin.do(EMAIL, {"op": "pkg_revoke", "sha": self.SHA, "reason": "  steals   passwords "})
        self.assertEqual(json.loads(http.requests[-1].data)["inputs"], {"revoke": self.SHA + " steals passwords"})
        # As duas acoes vao ao registro do admin, sem se confundir com um gabinete.
        log = stats.audit(store.db)
        self.assertEqual([(a["op"], a["target"], a["name"]) for a in log],
                         [("pkg_revoke", "pkg:" + self.SHA[:16], None), ("pkg_approve", "pkg:" + self.SHA[:16], None)])
        self.assertEqual(log[0]["detail"], {"reason": "steals passwords"})

    async def test_bad_values_and_what_is_not_set_up(self):
        from matchmaker.adminweb import AdminError
        admin, http, _ = self.admin({"https://api.github.com/": (204, None)})
        for msg, code in (({"op": "pkg_revoke", "sha": "xyz", "reason": "bad one"}, "pkg_bad"),
                          ({"op": "pkg_revoke", "sha": self.SHA, "reason": "x"}, "pkg_bad"),
                          ({"op": "package", "sha": "../x"}, "pkg_bad"),
                          ({"op": "package", "sha": self.SHA}, "pkg_upstream")):     # o Worker nao respondeu
            with self.assertRaises(AdminError) as caught:
                await admin.do(EMAIL, msg)
            self.assertEqual(str(caught.exception), code)
        # Sem o pedido guardado nao da para liberar; um pacote que o Worker nao tem.
        admin, _, _ = self.admin({self.URL + "/checks/" + self.SHA: (200, {"sha256": self.SHA, "name": "x"}),
                                  self.URL + "/checks/" + "cd" * 32: (404, None)})
        for sha, code in ((self.SHA, "pkg_request"), ("cd" * 32, "pkg_gone")):
            with self.assertRaises(AdminError) as caught:
                await admin.do(EMAIL, {"op": "pkg_approve", "sha": sha})
            self.assertEqual(str(caught.exception), code)
        # Sem o GITHUB_TOKEN a pagina so le; sem o VERIFY_KEY, nem isso.
        admin, http, _ = self.admin({self.URL + "/checks": (200, {"checks": []})}, token="")
        self.assertFalse((await admin.do(EMAIL, {"op": "packages"}))["can_act"])
        with self.assertRaises(AdminError) as caught:
            await admin.do(EMAIL, {"op": "pkg_revoke", "sha": self.SHA, "reason": "bad one"})
        self.assertEqual(str(caught.exception), "pkg_off")
        admin, http, _ = self.admin({}, key="")
        with self.assertRaises(AdminError) as caught:
            await admin.do(EMAIL, {"op": "packages"})
        self.assertEqual(str(caught.exception), "pkg_off")
        self.assertEqual(http.requests, [])


if __name__ == "__main__":
    unittest.main()
