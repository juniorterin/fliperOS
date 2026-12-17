"""Tests of the cabinets' daily usage report (usage.py): GET /v1/usage on a
real server, what is kept (and what never is: the address), the sums of the
admin's Cabinets and Games pages.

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
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from matchmaker import app, stats, usage  # noqa: E402
from matchmaker.store import Store  # noqa: E402


def report(**kw):
    r = {"v": 1, "id": kw.pop("rid", secrets.token_hex(16)), "seq": 1, "days": [time.strftime("%Y-%m-%d", time.gmtime())],
         "version": "0.31", "level": 128, "base": 125,
         "hw": {"gpus": [{"name": "AMD Radeon R7 240", "driver": "amdgpu", "ids": "1002:6613"}],
                "cpu": "Intel Core i7 870", "ram_gb": 8},
         "video": {"monitor": "arcade-15", "frequency": "15", "boot": "320x240", "orientation": "horizontal",
                   "connector": "VGA"},
         "monitors": [{"maker": "SNY", "name": "PVM-14", "year": 2004, "digital": False, "connector": "VGA-1"}],
         "pads": [{"name": "Xbox 360 Controller", "ids": "045e:028e", "bus": "USB", "kind": "joystick"}],
         "storage": {"method": "internal", "disk_gb": 500, "free_gb": 120, "games": {"mame": 2232, "snes": 800}},
         "extras": ["hbgroovymame", "dolphin"], "custom_games": 3,
         "features": {"frontend": "fliperos", "matchmaker": True, "cloud": False},
         "plays": [{"system": "mame", "emu": "groovymame", "core": "", "game": "sf2ce", "plays": 3, "seconds": 1200,
                    "fps": 57.4, "hz": 59.6, "slow": 300, "fps_seconds": 1100}]}
    r.update(kw)
    return r


def pack(r):
    return base64.urlsafe_b64encode(zlib.compress(json.dumps(r).encode())).rstrip(b"=").decode()


class CleanTests(unittest.TestCase):
    TODAY = "2026-12-04"

    def test_what_is_too_long_or_wrong_is_cut(self):
        r = usage.clean(report(version="x" * 100, pads=[{"name": "p%d" % i, "kind": "joystick"} for i in range(40)],
                               extras=["OK", "bad one!", 7], days=["2026-12-03", "2020-01-01", "2099-01-01", "x"],
                               plays=[{"system": "mame", "game": "sf2ce", "seconds": 10**9},
                                      {"system": "MAME SF2", "game": "x", "seconds": 5}]), self.TODAY)
        self.assertEqual(len(r["version"]), 16)
        self.assertEqual(len(r["pads"]), 16)
        self.assertEqual(r["extras"], ["ok"])
        self.assertEqual(r["days"], ["2026-12-03"])
        self.assertEqual([p["game"] for p in r["plays"]], ["sf2ce"])
        self.assertEqual(r["plays"][0]["seconds"], 86400 * usage.DAYS_BACK)

    def test_not_a_report(self):
        for raw in ("", "!!!", base64.urlsafe_b64encode(b"not zlib").decode(), pack({"v": 2, "id": "a" * 32, "seq": 1}),
                    "A" * (usage.MAX_RAW + 1)):
            with self.assertRaises(usage.Bad):
                usage.clean(usage.decode(raw), self.TODAY)
        with self.assertRaises(usage.Bad):
            usage.clean(report(rid="NOT-HEX"), self.TODAY)
        bomb = base64.urlsafe_b64encode(zlib.compress(b"{" + b" " * (usage.MAX_JSON * 4))).decode()
        if len(bomb) <= usage.MAX_RAW:
            with self.assertRaises(usage.Bad):
                usage.decode(bomb)


class UsageServerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        loop = asyncio.get_running_loop()
        ready = loop.create_future()
        self.task = asyncio.create_task(app.run("127.0.0.1", 0, ":memory:", ready))
        self.server, ws_server = await asyncio.wait_for(ready, 5)
        self.port = ws_server.sockets[0].getsockname()[1]

    async def asyncTearDown(self):
        self.task.cancel()
        try:
            await self.task
        except asyncio.CancelledError:
            pass

    async def send(self, r, ip="203.0.113.9", country="BR", raw=None):
        reader, writer = await asyncio.open_connection("127.0.0.1", self.port)
        writer.write(("GET /v1/usage?d=%s HTTP/1.1\r\nHost: x\r\nCF-Connecting-IP: %s\r\nCF-IPCountry: %s\r\n\r\n"
                      % (raw if raw is not None else pack(r), ip, country)).encode())
        await writer.drain()
        head = await asyncio.wait_for(reader.read(), 3)
        writer.close()
        return int(head.split()[1])

    def db(self):
        return self.server.store.db

    async def test_a_report_is_kept_and_counted_once(self):
        r = report()
        self.assertEqual(await self.send(r), 204)
        self.assertEqual(await self.send(r), 204)                # sent again (no answer came): not twice
        row = self.db().execute("SELECT * FROM installs").fetchone()
        self.assertEqual((row["id"], row["level"], row["country"], row["gpu"], row["driver"], row["reports"]),
                         (r["id"], 128, "BR", "AMD Radeon R7 240", "amdgpu", 1))
        game = self.db().execute("SELECT * FROM game_days").fetchone()
        self.assertEqual((game["game"], game["plays"], game["seconds"], game["cabinets"]), ("sf2ce", 3, 1200, 1))
        perf = self.db().execute("SELECT * FROM perf_days").fetchone()
        self.assertAlmostEqual(perf["fps_sum"] / perf["seconds"], 57.4)
        r2 = dict(r, seq=2)
        self.assertEqual(await self.send(r2), 204)
        game = self.db().execute("SELECT * FROM game_days").fetchone()
        self.assertEqual((game["plays"], game["cabinets"]), (6, 2))
        self.assertEqual(self.db().execute("SELECT reports FROM installs").fetchone()[0], 2)

    async def test_a_machine_installed_again_is_the_same_cabinet(self):
        old = report()                                           # from before the machine came
        self.assertEqual(await self.send(dict(old, seq=5)), 204)
        machine = secrets.token_hex(32)
        self.assertEqual(await self.send(dict(old, seq=6, machine=machine)), 204)   # takes over its row
        rows = self.db().execute("SELECT * FROM installs").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertNotIn(rows[0]["id"], (old["id"], machine[:32]))       # an HMAC, never the hash
        self.assertNotIn(machine, "\n".join(self.db().iterdump()))
        self.assertEqual(self.db().execute("SELECT COUNT(DISTINCT id) FROM install_days").fetchone()[0], 1)
        fresh = report(machine=machine)                          # the system put in again: seq 1 again
        self.assertEqual(await self.send(fresh), 204)
        self.assertEqual(await self.send(fresh), 204)            # sent again: not twice
        rows = self.db().execute("SELECT * FROM installs").fetchall()
        self.assertEqual([(r["inst"], r["seq"], r["reinstalls"], r["reports"]) for r in rows],
                         [(fresh["id"], 1, 1, 3)])
        self.assertEqual(await self.send(report(machine=secrets.token_hex(32))), 204)   # another machine
        self.assertEqual(self.db().execute("SELECT COUNT(*) FROM installs").fetchone()[0], 2)
        s = stats.installs(self.db(), time.time())
        self.assertEqual((s["total"], s["reinstalls"]), (2, 1))

    async def test_the_address_is_never_written(self):
        await self.send(report(), ip="198.51.100.77")
        dump = "\n".join(self.db().iterdump())
        self.assertNotIn("198.51.100.77", dump)

    async def test_bad_reports_and_the_hourly_limit(self):
        self.assertEqual(await self.send(None, raw="nope"), 400)
        self.assertEqual(await self.send(report(rid="x")), 400)
        codes = [await self.send(report(), ip="192.0.2.5") for _ in range(usage.PER_IP_HOUR + 1)]
        self.assertEqual(codes[-1], 429)
        self.assertEqual(codes.count(204), usage.PER_IP_HOUR - 0)
        self.assertEqual(await self.send(report(), country="XX"), 204)
        self.assertIsNone(self.db().execute("SELECT country FROM installs ORDER BY first DESC LIMIT 1").fetchone()[0])


class UsageStatsTests(unittest.TestCase):
    def test_the_update_levels_go_newest_first_even_with_one_cabinet(self):
        store = Store(":memory:")
        today = time.strftime("%Y-%m-%d", time.gmtime())
        for i, level in enumerate([131] * 5 + [173, 176]):
            r = usage.clean(report(level=level), today)
            r["id"] = "%032x" % (i + 1)
            store.usage_report(r, "BR", today)
        s = stats.installs(store.db, time.time())
        self.assertEqual([(x["name"], x["n"]) for x in s["levels"]], [(176, 1), (173, 1), (131, 5)])

    def test_the_cabinets_and_games_pages(self):
        store = Store(":memory:")
        today = time.strftime("%Y-%m-%d", time.gmtime())
        for i in range(3):
            r = usage.clean(report(level=127 + (i > 0)), today)
            store.usage_report(r, "BR" if i else "PT", today)
        s = stats.installs(store.db, time.time())
        self.assertEqual((s["total"], s["month"], s["day"], s["newest_level"], s["on_newest"]), (3, 3, 3, 128, 2))
        self.assertEqual(s["countries"], [{"name": "BR", "n": 2}, {"name": "PT", "n": 1}])
        self.assertEqual(s["pads"], [{"name": "Xbox 360 Controller", "n": 3}])
        self.assertEqual(s["library"][0], {"name": "mame", "cabinets": 3, "games": 3 * 2232})
        self.assertEqual(s["features"], [{"name": "matchmaker", "n": 3}])
        self.assertEqual(s["days"][-1]["active"], 3)
        self.assertEqual([x["name"] for x in s["levels"]], [128, 127])
        g = stats.played(store.db, time.time())
        self.assertEqual((g["top"][0]["game"], g["top"][0]["seconds"], g["top"][0]["cabinets"]), ("sf2ce", 3600, 3))
        self.assertEqual(g["perf"][0]["speed"], round(57.4 / 59.6, 3))
        store.telegram_members(today, 812)
        self.assertEqual(stats.community(store.db, time.time())["telegram"], [{"day": today, "members": 812}])


if __name__ == "__main__":
    unittest.main()
