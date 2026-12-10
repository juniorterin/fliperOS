"""A party game's whole lockstep log: sent in parts by the cabinet
(netlogs.Netlogs.part), kept as a file KEEP_DAYS, linked to the game's
netstats, pruned, and read by the admin (admin.py netlog)."""
import base64
import io
import lzma
import os
import shutil
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from matchmaker import admin, app, netlogs  # noqa: E402
from matchmaker.store import Store  # noqa: E402

LOG = "".join("f %d 16.70 0.00 1 74.00\n" % f for f in range(1, 5000)).encode()
KEY = "0123456789abcdef0123456789abcdef"


def parts(blob, size=netlogs.PART_MAX):
    text = base64.b64encode(blob).decode()
    chunks = [text[i:i + size] for i in range(0, len(text), size)] or [""]
    return chunks


class NetlogTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.t = [1_800_000_000.0]
        self.store = Store(":memory:", clock=lambda: self.t[0])
        self.a, _, _ = self.store.register("a" * 64, "MANGO")
        self.b, _, _ = self.store.register("b" * 64, "KIWI")
        self.logs = netlogs.Netlogs(self.store, os.path.join(self.dir, "netlogs"), clock=lambda: self.t[0])
        self.pa = types.SimpleNamespace(id=self.a)
        self.pb = types.SimpleNamespace(id=self.b)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def send(self, player, blob, key=KEY, size=netlogs.PART_MAX, game="mame:sf2ce"):
        chunks = parts(blob, size)
        answers = [self.logs.part(player, {"t": "netlog", "key": key, "n": n, "of": len(chunks), "game": game,
                                           "data": c}) for n, c in enumerate(chunks)]
        return answers

    def test_a_log_in_parts_is_kept_and_read_back(self):
        answers = self.send(self.pa, lzma.compress(LOG), size=1000)
        self.assertGreater(len(answers), 2)
        self.assertEqual(answers[:-1], [None] * (len(answers) - 1))
        self.assertEqual(answers[-1], {"t": "netlog", "op": "kept", "key": KEY})
        self.assertEqual(self.logs.read(KEY), LOG.decode())
        row, = self.store.netlogs()
        self.assertEqual((row["key"], row["cabinet_id"], row["game"]), (KEY, self.a, "mame:sf2ce"))

    def test_sent_again_it_is_kept_at_once_but_not_by_another_cabinet(self):
        self.send(self.pa, lzma.compress(LOG))
        self.assertEqual(self.logs.part(self.pa, {"key": KEY, "n": 0, "of": 9, "data": ""})["op"], "kept")
        self.assertIsNone(self.logs.part(self.pb, {"key": KEY, "n": 0, "of": 1, "data": "AAAA"}))
        self.assertEqual(self.logs.read(KEY), LOG.decode())

    def test_bad_parts_keep_nothing(self):
        blob = lzma.compress(LOG)
        self.assertEqual(self.send(self.pa, b"not xz at all")[-1], None)          # not xz
        self.assertEqual(self.send(self.pa, blob, key="../../etc")[-1], None)     # not a key
        chunks = parts(blob, 1000)
        for n in (0, 2):                                                           # a part skipped
            self.logs.part(self.pa, {"key": KEY, "n": n, "of": len(chunks), "data": chunks[n]})
        self.assertIsNone(self.logs.part(self.pa, {"key": KEY, "n": len(chunks) - 1, "of": len(chunks),
                                                   "data": chunks[-1]}))
        self.assertIsNone(self.logs.part(self.pa, {"key": KEY, "n": 0, "of": 1, "data": "x" * (netlogs.PART_MAX + 1)}))
        self.assertIsNone(self.logs.part(self.pa, {"key": KEY, "n": 0, "of": netlogs.PARTS_MAX + 1, "data": ""}))
        self.assertEqual(self.store.netlogs(), [])
        self.assertEqual(os.listdir(os.path.join(self.dir, "netlogs")), [])

    def test_limited_per_cabinet(self):
        blob = lzma.compress(LOG)
        for i in range(netlogs.LOGS_MAX + 3):
            self.assertEqual(self.send(self.pa, blob, key="%032x" % i)[-1]["op"], "kept")   # (refused too: not again)
        self.assertEqual(len(self.store.netlogs(limit=999)), netlogs.LOGS_MAX)

    def test_pruned_after_keep_days_with_the_file(self):
        self.send(self.pa, lzma.compress(LOG))
        self.t[0] += netlogs.KEEP_DAYS * 86400 + 1
        self.logs.prune()
        self.assertEqual(self.store.netlogs(), [])
        self.assertIsNone(self.logs.read(KEY))
        self.assertEqual(os.listdir(os.path.join(self.dir, "netlogs")), [])

    def test_linked_to_the_netstats_and_listed_by_the_admin(self):
        party = types.SimpleNamespace(log_id=self.store.party_opened("mame:sf2ce", "groovymame", 3, 2, self.a))
        server = types.SimpleNamespace(store=self.store, parties=types.SimpleNamespace(party_of=lambda p: party))
        app.Server.netstats(server, self.pa, {"t": "netstats", "game": "mame:sf2ce", "log": KEY,
                                              "net": {"frames": 10, "mode": "rollback"}})
        app.Server.netstats(server, self.pa, {"t": "netstats", "game": "mame:sf2ce", "log": "nope!",
                                              "net": {"frames": 10}})
        self.assertEqual([r["data"].get("log") for r in self.store.netstats(self.a)], [None, KEY])
        self.send(self.pa, lzma.compress(LOG))
        self.assertEqual(self.store.netlogs()[0]["party"], party.log_id)
        out = io.StringIO()
        self.assertEqual(admin.main(["netlog"], out=out, store=self.store, data_dir=self.dir), 0)
        for part in ("MANGO", "mame:sf2ce", "party %d" % party.log_id, KEY):
            self.assertIn(part, out.getvalue())
        out = io.StringIO()
        self.assertEqual(admin.main(["netlog", "--get", KEY], out=out, store=self.store, data_dir=self.dir), 0)
        self.assertEqual(out.getvalue(), LOG.decode())
        out = io.StringIO()
        admin.main(["netstats"], out=out, store=self.store, data_dir=self.dir)
        self.assertIn("log " + KEY, out.getvalue())
        self.assertEqual(admin.main(["netlog", "--get", "f" * 32], out=io.StringIO(), store=self.store,
                                    data_dir=self.dir), 1)


if __name__ == "__main__":
    unittest.main()
