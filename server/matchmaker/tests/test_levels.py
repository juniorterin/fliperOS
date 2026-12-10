"""Everyone online on the same FliperOS: the update list read by the server
(levels.Levels) and the hello of a cabinet below the newest update refused
with "update" and the update it needs (the cabinet's feonline against the
real server)."""
import asyncio
import os
import sys
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..", "fliperos-setup", "gui")))

import feonline  # noqa: E402
from matchmaker import app, levels  # noqa: E402

INDEX = "".join("%d\tc%d\tt%d\tno\tUpdate %d\n" % (n, n, n, n) for n in range(1, 137))


def wait_for(cond, timeout=5.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


class LevelsTests(unittest.TestCase):
    def setUp(self):
        self.t = [1000.0]
        self.lv = levels.Levels(clock=lambda: self.t[0], enabled=True)

    def test_nothing_is_required_before_the_list_is_read(self):
        self.assertIsNone(self.lv.required())
        self.assertIsNone(self.lv.refuse(None))
        self.assertTrue(self.lv.due())

    def test_the_updates_there_at_start_count_at_once(self):
        self.lv.update(INDEX)
        self.assertEqual(self.lv.required(), 136)
        self.assertEqual(self.lv.refuse(135), 136)
        self.assertEqual(self.lv.refuse(None), 136)      # (an old Matchmaker: no level in its hello)
        self.assertEqual(self.lv.refuse("136"), 136)
        self.assertIsNone(self.lv.refuse(136))
        self.assertIsNone(self.lv.refuse(140))
        self.assertFalse(self.lv.due())

    def test_a_new_update_waits_the_grace_time(self):
        self.lv.update(INDEX)
        self.t[0] += levels.REFRESH
        self.assertTrue(self.lv.due())
        self.lv.update(INDEX + "137\tc\tt\tno\tNew\n")
        self.assertEqual(self.lv.required(), 136)        # (GitHub's cache: the cabinets may not see it yet)
        self.t[0] += levels.GRACE
        self.assertEqual(self.lv.required(), 137)

    def test_a_failed_read_keeps_what_it_had_and_off_requires_nothing(self):
        self.lv.update(INDEX)
        self.t[0] += levels.REFRESH
        self.lv.failed()
        self.assertFalse(self.lv.due())
        self.assertEqual(self.lv.required(), 136)
        off = levels.Levels(enabled=False)
        off.update(INDEX)
        self.assertIsNone(off.refuse(1))
        self.assertEqual(levels.parse("# comment\n\n3\tx\n4\ty\nnope\n"), [3, 4])


class HelloTests(unittest.TestCase):
    def setUp(self):
        self.lv = levels.Levels(enabled=True)
        self.lv.update(INDEX)
        self.lv.read_at = time.monotonic() + 3600        # (no fetch from GitHub in the test)
        self.ready = threading.Event()

        def run():
            async def main():
                self.loop = asyncio.get_running_loop()
                fut = self.loop.create_future()
                self.task = asyncio.ensure_future(app.run("127.0.0.1", 0, ":memory:", fut, levels=self.lv))
                self.server, ws = await fut
                self.port = ws.sockets[0].getsockname()[1]
                self.ready.set()
                try:
                    await self.task
                except asyncio.CancelledError:
                    pass
            asyncio.run(main())
        threading.Thread(target=run, daemon=True).start()
        self.assertTrue(self.ready.wait(10))
        self.old = os.environ.get("FLIPEROS_ONLINE_LEVEL")

    def tearDown(self):
        self.loop.call_soon_threadsafe(self.task.cancel)
        if self.old is None:
            os.environ.pop("FLIPEROS_ONLINE_LEVEL", None)
        else:
            os.environ["FLIPEROS_ONLINE_LEVEL"] = self.old

    def online(self, level):
        os.environ["FLIPEROS_ONLINE_LEVEL"] = level
        o = feonline.Online("MANGO", "ws://127.0.0.1:%d/ws" % self.port, secret=os.urandom(32).hex(), netlog_dir=None)
        o.start()
        self.addCleanup(o.stop)
        self.assertTrue(wait_for(lambda: o.snapshot()["status"] in ("online", "refused")))
        return o.snapshot()

    def test_below_the_newest_update_is_refused_with_the_one_it_needs(self):
        snap = self.online("135")
        self.assertEqual((snap["status"], snap["error"], snap["need"]), ("refused", "update", 136))
        snap = self.online("")                            # (no level known: refused too)
        self.assertEqual((snap["status"], snap["need"]), ("refused", 136))

    def test_at_the_newest_update_it_gets_in(self):
        self.assertEqual(self.online("136")["status"], "online")

    def test_the_profile_of_one_online_and_of_one_gone(self):
        os.environ["FLIPEROS_ONLINE_LEVEL"] = "136"
        ons = []
        for nick in ("MANGO", "KIWI"):
            o = feonline.Online(nick, "ws://127.0.0.1:%d/ws" % self.port, secret=os.urandom(32).hex(), netlog_dir=None)
            o.start()
            self.addCleanup(o.stop)
            self.assertTrue(wait_for(lambda: o.snapshot()["status"] == "online"))
            ons.append(o)
        kiwi = ons[1].snapshot()["me"]["id"]
        got = []

        def answer():
            got.extend(m for m in ons[0].take() if m.get("t") == "profile-of")
            return bool(got)
        ons[0].send({"t": "profile-of", "id": kiwi, "game": "mame:sf2ce"})
        self.assertTrue(wait_for(answer))
        card = got[0]["card"]
        self.assertEqual((card["nick"], card["game"], card["record"]["matches"], card["vs"]),
                         ("KIWI", "mame:sf2ce", 0, [0, 0]))
        got.clear()
        ons[0].send({"t": "profile-of", "id": 99999, "game": "mame:sf2ce"})
        self.assertTrue(wait_for(answer))
        self.assertIsNone(got[0]["card"])

    def test_a_new_update_while_online_is_told_and_the_cabinet_stays(self):
        os.environ["FLIPEROS_ONLINE_LEVEL"] = "136"
        o = feonline.Online("MANGO", "ws://127.0.0.1:%d/ws" % self.port, secret=os.urandom(32).hex(), netlog_dir=None)
        o.start()
        self.addCleanup(o.stop)
        self.assertTrue(wait_for(lambda: o.snapshot()["status"] == "online"))
        self.assertIsNone(o.snapshot()["update"])
        self.lv.seen[137] = time.monotonic() - levels.GRACE              # update 137 is out (and its grace over)
        self.assertTrue(wait_for(lambda: o.snapshot()["update"] == 137))
        self.assertEqual(o.snapshot()["status"], "online")                # not sent away


if __name__ == "__main__":
    unittest.main()
