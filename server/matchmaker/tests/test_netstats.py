"""How a party game's network went: the cabinet's summary (app.clean_netstats),
kept per cabinet with a limit (Server.netstats), pruned and read by the admin."""
import io
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from matchmaker import admin, app  # noqa: E402
from matchmaker.store import NETSTATS_DAYS, Store  # noqa: E402

GOOD = {"t": "netstats", "game": "mame:sf2ce",
        "net": {"frames": 3600, "waits": 40, "waited_ms": 512, "worst_ms": 48.5, "hitches": 12,
                "rtt_med": 41.5, "rtt_max": 90.0, "delay": 2, "mode": "lockstep", "resends": 3},
        "paths": [["direct", "stun", 41.5]], "delay": 2, "rollback": False, "conn": "wifi"}


class CleanTests(unittest.TestCase):
    def test_only_known_keys_and_numbers_in_range_stay(self):
        msg = dict(GOOD, net=dict(GOOD["net"], evil="x" * 9999, frames=-1, worst_ms=True, mode="turbo"),
                   paths=[["direct", "stun", 41.5], ["warp", "lan", 1], ["direct", "moon", 1e9]] + [["direct", "lan", 1]] * 20,
                   delay=999, conn="satellite", rollback="yes")
        got = app.clean_netstats(msg)
        self.assertNotIn("evil", got["net"])
        self.assertNotIn("frames", got["net"])         # out of range
        self.assertNotIn("worst_ms", got["net"])       # a bool is not a number
        self.assertNotIn("mode", got["net"])
        self.assertEqual(got["paths"][:2], [["direct", "stun", 41.5], ["direct", None, None]])
        self.assertLessEqual(len(got["paths"]), 8)
        self.assertNotIn("delay", got)
        self.assertNotIn("conn", got)
        self.assertNotIn("rollback", got)

    def test_a_summary_with_nothing_is_dropped(self):
        self.assertIsNone(app.clean_netstats({"t": "netstats"}))
        self.assertIsNone(app.clean_netstats({"t": "netstats", "net": "x", "paths": "y"}))
        self.assertEqual(app.clean_netstats(GOOD)["net"]["mode"], "lockstep")


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.t = [1_800_000_000.0]
        self.store = Store(":memory:", clock=lambda: self.t[0])
        self.a, _, _ = self.store.register("a" * 64, "MANGO")
        party = types.SimpleNamespace(log_id=self.store.party_opened("mame:sf2ce", "groovymame", 3, 2, self.a))
        self.server = types.SimpleNamespace(store=self.store, parties=types.SimpleNamespace(party_of=lambda p: party))
        self.player = types.SimpleNamespace(id=self.a)

    def send(self, msg):
        app.Server.netstats(self.server, self.player, msg)

    def test_kept_with_the_party_and_limited_per_cabinet(self):
        self.send(GOOD)
        self.send(dict(GOOD, game="not a game!"))
        rows = self.store.netstats(self.a)
        self.assertEqual(len(rows), 2)
        self.assertIsNone(rows[0]["game"])
        self.assertEqual(rows[1]["game"], "mame:sf2ce")
        self.assertIsNotNone(rows[1]["party"])
        self.assertEqual(rows[1]["data"]["net"]["hitches"], 12)
        for _ in range(app.NETSTATS_MAX * 2):
            self.send(GOOD)
        self.assertEqual(len(self.store.netstats(self.a, limit=999)), app.NETSTATS_MAX)

    def test_pruned_after_netstats_days(self):
        self.send(GOOD)
        self.t[0] += NETSTATS_DAYS * 86400 + 1
        self.store.prune()
        self.assertEqual(self.store.netstats(), [])

    def test_the_admin_lists_them(self):
        self.send(GOOD)
        out = io.StringIO()
        self.assertEqual(admin.main(["netstats"], out=out, store=self.store), 0)
        line = out.getvalue()
        for part in ("MANGO", "mame:sf2ce", "lockstep", "delay 2", "3600 frames", "hitches 12", "ping 41.5/90.0",
                     "direct/stun", "wifi"):
            self.assertIn(part, line)
        out = io.StringIO()
        admin.main(["netstats", str(self.a), "--limit", "1"], out=out, store=self.store)
        self.assertEqual(len(out.getvalue().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
