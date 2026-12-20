"""Tests of the admin's Emuladores page (emulators.py): the recipes against their projects' newest code, and the queue
that sends GitHub one request at a time, follows it to the ISO and lets a blocked one be launched later.

    docker run --rm -v "$PWD:/w" -w /w/server/matchmaker python:3.12-slim \\
        sh -c "pip install -q -r requirements.txt && python -m unittest discover -s tests -v"
"""
import json
import os
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from matchmaker import emulators  # noqa: E402
from matchmaker.emulators import Emulators, EmulatorsError  # noqa: E402
from matchmaker.store import Store  # noqa: E402

API = "https://api.github.com/repos/juniorterin/fliperOS"
RAW = "https://raw.githubusercontent.com/juniorterin/fliperOS/main/"
OLD, NEW = "a" * 40, "b" * 40

FLYCAST = '''PKG_NAME="fliperos-flycast"
FLYCAST_COMMIT="%s"
PKG_UPSTREAM="https://github.com/flyinghead/flycast"
PKG_COMMIT_VAR="FLYCAST_COMMIT"
PKG_VERSION="2.7.20261031"
PKG_REVISION="1fliperos5"
PKG_DESCRIPTION="two
lines"
''' % OLD
DOLPHIN = '''PKG_VERSION="2609b"
PKG_UPSTREAM="https://github.com/dolphin-emu/dolphin"
PKG_COMMIT_VAR="PKG_VERSION"
PKG_EDGE_TAGS='^[0-9]{4}[a-z]?$'
PKG_REVISION="1fliperos1"
'''
PCSX2 = '''PCSX2_TAG="v2.8.2"
PKG_VERSION="2.8.2"
PKG_REVISION="1fliperos1"
PKG_UPSTREAM="https://github.com/PCSX2/pcsx2"
PKG_COMMIT_VAR="PCSX2_TAG"
PKG_EDGE_RELEASE=1
'''
TABLE = "flycast|image|$root/usr/local/bin/flycast|Flycast (Dreamcast, Naomi, Atomiswave)\n" \
        "dolphin|image|$root/usr/local/bin/dolphin-emu|Dolphin (GameCube, Wii, Triforce)\n"


def pkt(*lines):
    out = b""
    for line in lines:
        data = (line + "\n").encode()
        out += b"%04x" % (len(data) + 4) + data
    return out


def refs(*pairs, head=None):
    lines = []
    if head:
        lines.append("%s HEAD\0multi_ack symref=HEAD:refs/heads/master" % head)
    lines += ["%s %s" % (sha, ref) for ref, sha in pairs]
    return pkt("# service=git-upload-pack") + b"0000" + pkt(*lines) + b"0000"


class FakeGitHub:
    """GitHub by URL: the longest matching prefix answers; every request is kept."""

    def __init__(self):
        self.answers, self.requests = {}, []
        self.set("GET", API + "/contents/packaging/packages?ref=main",
                 [{"name": n} for n in ("fliperos-flycast.sh", "fliperos-dolphin.sh", "fliperos-pcsx2.sh",
                                        "fliperos-gum.sh", "README.md")])
        self.set("GET", RAW + "packaging/packages/fliperos-flycast.sh", FLYCAST)
        self.set("GET", RAW + "packaging/packages/fliperos-dolphin.sh", DOLPHIN)
        self.set("GET", RAW + "packaging/packages/fliperos-pcsx2.sh", PCSX2)
        self.set("GET", RAW + "packaging/packages/fliperos-gum.sh", 'PKG_NAME="fliperos-gum"\n')
        self.set("GET", RAW + "config/fliperos-emulators", TABLE)
        self.set("GET", "https://github.com/flyinghead/flycast.git/info/refs", refs(("refs/heads/master", NEW), head=NEW))
        self.set("GET", "https://github.com/dolphin-emu/dolphin.git/info/refs",
                 refs(("refs/tags/2509", "1" * 40), ("refs/tags/2612", "2" * 40), ("refs/tags/2612^{}", "3" * 40),
                      ("refs/tags/5.0-21088", "4" * 40), ("refs/tags/2609b", "5" * 40)))
        self.set("GET", "https://api.github.com/repos/PCSX2/pcsx2/releases/latest", {"tag_name": "v2.8.2"})
        self.set("GET", "https://api.github.com/repos/flyinghead/flycast/compare/%s...%s" % (OLD, NEW), {"ahead_by": 42})
        self.runs([], [])

    def set(self, method, url, body, status=200):
        self.answers[(method, url)] = (status, body)

    def runs(self, emulators_runs, release_runs):
        self.set("GET", API + "/actions/workflows/emulators.yml/runs", {"workflow_runs": emulators_runs})
        self.set("GET", API + "/actions/workflows/release.yml/runs", {"workflow_runs": release_runs})

    def __call__(self, method, url, body=None, headers=None):
        self.requests.append((method, url, body, headers))
        best = None
        for (m, prefix), answer in self.answers.items():
            if m == method and url.startswith(prefix) and (best is None or len(prefix) > len(best[0])):
                best = (prefix, answer)
        if best is None:
            return 404, b""
        status, data = best[1]
        if isinstance(data, bytes):
            return status, data
        if isinstance(data, str):
            return status, data.encode()
        return status, json.dumps(data).encode() if data is not None else b""

    def dispatches(self):
        return [b for m, u, b, _ in self.requests if m == "POST" and u.endswith("/emulators.yml/dispatches")]


class EmulatorsTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.gh = FakeGitHub()
        self.now = [1000.0]
        self.emu = Emulators("tok", path=os.path.join(self.dir.name, "emulators.json"), http=self.gh,
                             clock=lambda: self.now[0])

    def test_without_a_token_nothing_reaches_github(self):
        emu = Emulators("", path=os.path.join(self.dir.name, "x.json"), http=self.gh)
        with self.assertRaises(EmulatorsError) as e:
            emu.status()
        self.assertEqual(str(e.exception), "off")
        emu.tick()
        self.assertEqual(self.gh.requests, [])

    def test_each_recipe_against_its_projects_newest_code(self):
        rows = {r["name"]: r for r in self.emu.status()["emulators"]}
        # Only the recipes that know their project (PKG_UPSTREAM), with the label of config/fliperos-emulators.
        self.assertEqual(sorted(rows), ["fliperos-dolphin", "fliperos-flycast", "fliperos-pcsx2"])
        fly = rows["fliperos-flycast"]
        self.assertEqual((fly["label"], fly["pinned"], fly["newest"], fly["behind"], fly["kind"]),
                         ("Flycast", OLD, NEW, 42, "commit"))
        self.assertEqual(fly["version"], "2.7.20261031-1fliperos5")
        # The newest stable tag like sort -V (2612, not 5.0-21088 nor 2609b), the latest release for PCSX2.
        self.assertEqual((rows["fliperos-dolphin"]["newest"], rows["fliperos-dolphin"]["behind"]), ("2612", None))
        self.assertEqual((rows["fliperos-pcsx2"]["label"], rows["fliperos-pcsx2"]["newest"]), ("pcsx2", "v2.8.2"))
        # Kept for half an hour; "Verificar agora" asks again.
        asked = len(self.gh.requests)
        self.emu.status()
        self.assertEqual(len(self.gh.requests), asked)
        self.emu.status(refresh=True)
        self.assertGreater(len(self.gh.requests), asked)

    def test_one_request_at_a_time_and_followed_to_the_iso(self):
        self.emu.status()
        self.emu.enqueue(["fliperos-flycast"])
        self.emu.enqueue(["fliperos-dolphin", "fliperos-flycast"])
        with self.assertRaises(EmulatorsError):
            self.emu.enqueue(["fliperos-flycast"])
        with self.assertRaises(EmulatorsError):
            self.emu.enqueue(["fliperos-gum"])            # no PKG_UPSTREAM
        # GitHub busy (a Release still running): nothing goes.
        self.gh.runs([], [{"id": 7, "status": "in_progress", "head_branch": "0.36"}])
        self.emu.tick()
        self.assertEqual(self.gh.dispatches(), [])
        self.assertTrue(self.emu.status()["busy"])
        # Free: the whole queue in one request.
        self.gh.runs([], [{"id": 7, "status": "completed", "conclusion": "success", "head_branch": "0.36"}])
        self.gh.set("POST", API + "/actions/workflows/emulators.yml/dispatches", None, 204)
        self.emu.tick()
        self.assertEqual(self.gh.dispatches(), [{"ref": "main", "inputs": {
            "request": "#1", "recipes": "fliperos-flycast fliperos-dolphin"}}])
        state = self.emu.status()
        self.assertEqual((state["queue"], state["current"]["recipes"]), ([], ["fliperos-flycast", "fliperos-dolphin"]))
        # Queued meanwhile: waits for the next request, even with the run not listed yet.
        self.emu.enqueue(["fliperos-pcsx2"])
        self.emu.tick()
        self.assertEqual(len(self.gh.dispatches()), 1)
        # The run shows up by its name; it builds; it ends with the update and the version.
        run = {"id": 55, "status": "in_progress", "display_title": "Emuladores #1: fliperos-flycast fliperos-dolphin",
               "html_url": "https://github.com/x/actions/runs/55"}
        self.gh.runs([run], [])
        self.gh.set("GET", API + "/actions/runs/55", run)
        self.emu.tick()
        self.assertEqual((self.emu.status()["current"]["run"], self.emu.status()["current"]["status"]),
                         (55, "in_progress"))
        self.gh.set("GET", API + "/actions/runs/55", dict(run, status="completed", conclusion="success"))
        self.gh.set("GET", API + "/actions/runs/55/jobs", {"jobs": [
            {"id": 1, "name": "plan", "conclusion": "success"},
            {"id": 2, "name": "build (fliperos-flycast)", "conclusion": "success"},
            {"id": 3, "name": "build (fliperos-dolphin)", "conclusion": "success"},
            {"id": 4, "name": "release", "conclusion": "success", "steps": [
                {"name": "Mudancas sem update no main", "conclusion": "success"}]}]})
        self.gh.set("GET", API + "/check-runs/2/annotations", [])
        self.gh.set("GET", API + "/check-runs/3/annotations", [
            {"message": "fliperos-dolphin was already at the project's latest code"}])
        self.gh.set("GET", API + "/check-runs/4/annotations", [
            {"message": "update 183 and FliperOS 0.37: Flycast at its project's latest code"}])
        self.gh.runs([dict(run, status="completed")], [{"id": 9, "status": "queued", "head_branch": "0.37"}])
        self.emu.tick()
        cur = self.emu.status()["current"]
        self.assertEqual((cur["phase"], cur["version"], cur["update"], cur["iso_run"]), ("iso", "0.37", 183, 9))
        self.assertEqual(cur["builds"], {"fliperos-flycast": "success", "fliperos-dolphin": "uptodate"})
        # The ISO is a heavy job too: the queued PCSX2 waits for it.
        self.assertEqual(len(self.gh.dispatches()), 1)
        self.gh.runs([dict(run, status="completed")],
                     [{"id": 9, "status": "completed", "conclusion": "success", "head_branch": "0.37"}])
        self.emu.tick()
        state = self.emu.status()
        self.assertEqual(state["history"][0]["result"], "ok")
        self.assertEqual(state["current"]["recipes"], ["fliperos-pcsx2"])
        self.assertEqual(self.gh.dispatches()[-1]["inputs"], {"request": "#2", "recipes": "fliperos-pcsx2"})

    def test_blocked_by_changes_in_no_update_then_launched(self):
        self.emu.status()
        self.gh.set("POST", API + "/actions/workflows/emulators.yml/dispatches", None, 204)
        self.emu.enqueue(["fliperos-flycast"])
        self.emu.tick()
        run = {"id": 60, "status": "completed", "conclusion": "failure", "display_title": "Emuladores #1: fliperos-flycast"}
        self.gh.runs([run], [])
        self.gh.set("GET", API + "/actions/runs/60", run)
        self.gh.set("GET", API + "/actions/runs/60/jobs", {"jobs": [
            {"id": 2, "name": "build (fliperos-flycast)", "conclusion": "success"},
            {"id": 4, "name": "release", "conclusion": "failure", "steps": [
                {"name": "Mudancas sem update no main", "conclusion": "failure"}]}]})
        self.gh.set("GET", API + "/check-runs/", [])
        self.emu.tick()
        done = self.emu.status()["history"][0]
        self.assertEqual((done["result"], done["built"], done["run"]), ("blocked", True, 60))
        with self.assertRaises(EmulatorsError):
            self.emu.launch(61, False)                   # not a run of ours
        self.emu.launch(60, True)
        with self.assertRaises(EmulatorsError):
            self.emu.launch(60, True)                    # already asked
        self.gh.runs([run], [])
        self.emu.tick()
        self.assertEqual(self.gh.dispatches()[-1]["inputs"], {"request": "#2", "from_run": "60", "force": "true"})
        cur = self.emu.status()["current"]
        self.assertEqual((cur["from_run"], cur["recipes"]), (60, ["fliperos-flycast"]))

    def test_a_request_github_never_ran_is_given_up(self):
        self.emu.status()
        self.gh.set("POST", API + "/actions/workflows/emulators.yml/dispatches", None, 204)
        self.emu.enqueue(["fliperos-flycast"])
        self.emu.tick()
        self.now[0] += emulators.LOST + 1
        self.emu.tick()
        self.assertEqual(self.emu.status()["history"][0]["result"], "lost")

    def test_a_failed_dispatch_keeps_the_queue(self):
        self.emu.status()
        self.gh.set("POST", API + "/actions/workflows/emulators.yml/dispatches", {"message": "no"}, 422)
        self.emu.enqueue(["fliperos-flycast"])
        with self.assertRaises(EmulatorsError):
            self.emu.tick()
        state = self.emu.status()
        self.assertEqual((state["queue"], state["current"]), (["fliperos-flycast"], None))


class AdminOpsTests(unittest.IsolatedAsyncioTestCase):
    async def test_the_page_ops_and_the_admin_log(self):
        from matchmaker.adminweb import Admin, AdminError
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        gh = FakeGitHub()
        gh.runs([], [{"id": 1, "status": "in_progress"}])       # busy: the queue stays
        emu = Emulators("tok", path=os.path.join(d.name, "e.json"), http=gh)
        server = types.SimpleNamespace(store=Store(":memory:"))
        admin = Admin(server, None, packages=types.SimpleNamespace(), emulators=emu)
        data = await admin.do("a@b.c", {"op": "emulators"})
        self.assertEqual(len(data["emulators"]), 3)
        done = await admin.do("a@b.c", {"op": "emu_queue", "names": ["fliperos-flycast"]})
        self.assertEqual(done["queue"], ["fliperos-flycast"])
        with self.assertRaises(AdminError) as e:
            await admin.do("a@b.c", {"op": "emu_queue", "names": ["../etc"]})
        self.assertEqual(str(e.exception), "emu_bad")
        await admin.do("a@b.c", {"op": "emu_unqueue", "name": "fliperos-flycast"})
        log = [dict(r) for r in server.store.db.execute("SELECT who, op, target FROM admin_log")]
        self.assertEqual([(r["op"], r["target"]) for r in log],
                         [("emu_queue", "fliperos-flycast"), ("emu_unqueue", "fliperos-flycast")])


if __name__ == "__main__":
    unittest.main()
