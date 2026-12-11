#!/usr/bin/env python3
"""The Matchmaker's HTML theme against pygame while it is USED: two
Matchmakers side by side, the classic one (pygame, gui/fliperos-matchmaker)
and the one of the HTML theme (uimm.headless, the class fliperos-ui runs on
the cabinet), get the same keys, the same server messages and the same clock,
frame after frame. The classic one's screen is the reference; the headless
one's state goes, as the "mm" events of the cabinet (uimm.Diff: only what
changed), to ONE page of the default theme that draws them in order
(mm-walk.html). Each frame is compared pixel for pixel (mm-compare.py's rule:
off by <= 3 in a channel is a blend's rounding).

Where mm-refs.py/mm-compare.py check each screen built by hand, this checks
what only shows in use: the diffs (a key that does not change), the
animations frame by frame (the page switch, the cards, DUEL!, the countdown),
what the server sends in the middle, and a long random walk over the keys.

    python3 tools/themes/mm-walk.py OUT [tour|random:SEED:STEPS|names:SEED:STEPS ...]
        (in WSL; Chrome is Windows'. Without runs: the tour, 3 random walks
        and a names one. names: a random walk with the names at their
        widest, NAMES below.)

OUT/RUN-NNNN.png (pygame), OUT/html/, OUT/diff/ (the different ones only),
OUT/report.txt: one line per frame that differs, and the keys that led there.
"""
import contextlib
import copy
import functools
import http.server
import importlib.util
import base64
import json
import os
import random
import shutil
import subprocess
import sys
import threading
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GUI = os.path.join(ROOT, "fliperos-setup", "gui")
sys.path.insert(0, GUI)
STEP = 1 / 30
ACTIONS = ["up"] * 6 + ["down"] * 6 + ["left"] * 4 + ["right"] * 4 + ["b1"] * 4 + ["b2"] * 3 + \
    ["b3", "b4", "b5", "b6", "tab", "start", "coin"]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


shots = load(os.path.join(ROOT, "tools", "matchmaker", "shots.py"), "mmshots")
compare = load(os.path.join(HERE, "mm-compare.py"), "mmcompare")


def guard_programs(allowed):
    """No program opens from the walk (a game, sudo, the update, systemctl...):
    only the system logo's maker. The rest fails as a missing program."""
    real_popen, real_run = subprocess.Popen, subprocess.run

    def ok(argv):
        first = argv[0] if isinstance(argv, (list, tuple)) and argv else argv
        return isinstance(first, str) and os.path.basename(first) in allowed

    def popen(argv, *a, **k):
        if ok(argv):
            return real_popen(argv, *a, **k)
        raise FileNotFoundError("mm-walk: no programs here: %r" % (argv,))

    def run(argv, *a, **k):
        if ok(argv):
            return real_run(argv, *a, **k)
        raise FileNotFoundError("mm-walk: no programs here: %r" % (argv,))
    subprocess.Popen, subprocess.run = popen, run

    def restore():
        subprocess.Popen, subprocess.run = real_popen, real_run
    return restore


class WalkOnline(shots.FakeOnline):
    """The server: answers a party open/join at once (the room comes up)."""

    def send(self, msg):
        super().send(msg)
        if msg.get("t") == "party" and msg.get("op") in ("open", "join"):
            op = "opened" if msg["op"] == "open" else "joined"
            self.inbox = getattr(self, "inbox", []) + [
                {"t": "party", "op": op, "party": "w1", "game": msg.get("game") or "mame:xmen", "net": "10.207.9.0/24",
                 "addr": "10.207.9.1" if op == "opened" else "10.207.9.3", "host": {"id": 4, "nick": "KIWI", "tag": "0f3d"}}]


class WalkParty(shots.FakeParty):
    """mmparty.OnlineParty without the tunnel: the room with two others in it."""

    def __init__(self, online, msg, game, home, nick, relay_only=False):
        host = msg.get("op") == "opened"
        addr = msg.get("addr") or "10.207.9.1"
        peers = [dict(p, addr="10.207.9.%d" % (i + 2)) for i, p in enumerate(shots.XMEN_PEERS)]
        members = ["10.207.9.1", "10.207.9.2", "10.207.9.3"]
        super().__init__(addr, peers, shots.lobby_of(members, role="host" if host else "guest", ready=host),
                         role="host" if host else "guest",
                         host=None if host else {"id": 4, "nick": "KIWI", "tag": "0f3d", "addr": "10.207.9.2"},
                         profile_max=(game.get("profile") or {}).get("max", 4))
        self.game = dict(game, profile=dict(game.get("profile") or {}))
        self.party_id = msg.get("party")

    def start(self):
        pass


def build(prog, cls):
    online = WalkOnline("online")
    online.state["history"] = list(shots.HISTORY)
    online.state["looking"] = copy.deepcopy(shots.LOOKING)
    args = types.SimpleNamespace(shot="x", join=None, game=None, host=None, ft=None)
    mm = cls(args, library=shots.fake_library(None), online=online, check=lambda: "ok",
             netplay_core=lambda k: k == "retroarch/fbneo", nick="BIGBLUE")
    mm.shot = None                  # (made without video, as the shots; from here on it runs like on the cabinet)
    mm.mp = types.SimpleNamespace(**{k: getattr(mm.mp, k) for k in dir(mm.mp) if not k.startswith("__")})
    mm.mp.OnlineParty = WalkParty
    # What run() sets before its loop.
    mm.last_input, mm.idle = mm_time().monotonic(), False
    mm.attract_next = mm.attract_home = None
    return mm, online


def mm_time():
    import feview
    return feview.time


# ── What the server sends in the middle (the same to both) ──
def inbox(msg):
    def ev(mm, online):
        online.inbox = getattr(online, "inbox", []) + [copy.deepcopy(msg)]
    return ev


def state(**fields):
    def ev(mm, online):
        online.state.update(copy.deepcopy(fields))
        online.changed.set()
    return ev


def goto(gid, where="online"):
    """The cursor on a game (as the arrows would take it; both the same)."""
    def ev(mm, online):
        try:
            mm.cursor = (shots.online_row if where == "online" else shots.list_row)(mm, gid)
        except StopIteration:
            pass
    return ev


ME = {k: shots.ME[k] for k in ("id", "nick", "tag")}
MANGO = {k: shots.LOOKING[0][k] for k in ("id", "nick", "tag")}
EVENTS = {
    "fav": inbox(shots.favourite_note("p8", "mame:sf2ce", "MANGO", "a7k2", "1/2", 2)),
    "fav-ft": inbox(dict(shots.favourite_note("p9", "mame:kof98", "KIWI", "0f3d", "1/2", 2), ft=5)),
    "fist": inbox({"t": "duel", "op": "fist", "game": "mame:kof98", "ft": 7, "from": dict(shots.LOOKING[1])}),
    "fist-gone": inbox({"t": "duel", "op": "fist-gone", "game": "mame:kof98", "from": shots.LOOKING[1]["id"]}),
    "duel": inbox({"t": "duel", "op": "start", "game": "mame:sf2ce", "ft": 7, "p1": ME, "p2": MANGO}),
    "knock": inbox({"t": "party", "op": "knock", "who": shots.KNOCK_CARD}),
    "counts": state(counts=dict(shots.COUNTS, **{"mame:garou": {"players": 2, "looking": 2}})),
    "counts-back": state(counts=shots.COUNTS),
    "offline": state(status="offline"),
    "online": state(status="online", error=None),
    "refused": state(status="refused", error=None),
    "banned": state(status="refused", error="banned", until=1797000000),
    "nobody-looking": state(looking=[]),
    "looking-back": state(looking=copy.deepcopy(shots.LOOKING)),
    "room-xmen": state(rooms={"mame:xmen": shots.XMEN_ROOM, "mame:sf2ce": shots.ROOM}),
    "room-alone": state(rooms={"mame:sf2ce": shots.ROOM + [shots.ALONE]}),
    "profile": inbox({"t": "profile-of", "id": 21, "game": "mame:sf2ce",
                      "card": dict(shots.LOOKING[0])}),
}

# The tour: [keys or event or ("wait", seconds)], one frame per entry (a wait: every 1/30 s).
TOUR = [
    ("wait", 0.6), "b2", ("wait", 0.3),
    goto("mame:sf2ce"), "down", "down", "up", ("wait", 0.2),
    goto("mame:sf2ce", "list"), "b1", ("wait", 0.2), "down", "b2", ("wait", 0.2),
    "tab", ("wait", 0.3), *["down"] * 14, "up", "right", ("wait", 0.2), "left", "b2", ("wait", 0.3),
    "b5", ("wait", 0.2), "down", "down", "b2", ("wait", 0.2),
    "b6", "b6", "b3", ("wait", 0.2),
    "right", ("wait", 2.6), "left", ("wait", 2.6),
    "right", "left", "down", ("wait", 2.7), "down", ("wait", 0.3), "up", "left", ("wait", 0.6), "right",
    ("wait", 0.6), "up", ("wait", 0.8),
    "nobody-looking", "right", "left", "down", ("wait", 2.6), "up", ("wait", 0.8), "looking-back",
    goto("mame:sf2ce"), "b1", ("wait", 0.5), "right", "right", "left", "b1", ("wait", 0.5),
    "down", "down", "down", "b1", ("wait", 0.3), "right", "b2", "room-alone", ("wait", 0.3), "up", "up",
    "b2", ("wait", 0.5),
    "fav", ("wait", 1.2), "down", "b2", ("wait", 0.4),
    "fav-ft", ("wait", 0.6), "b2",
    "counts", ("wait", 0.3), "counts-back",
    "fist", ("wait", 1.0), "fist-gone", ("wait", 0.4),
    goto("mame:xmen"), "room-xmen", "b1", ("wait", 0.4), "right", "b1", ("wait", 1.0), "knock", ("wait", 0.6),
    "down", "b1", ("wait", 0.4), "b2", ("wait", 0.3), "right", "b1", ("wait", 0.6),
    "duel", ("wait", 3.6), "b2", ("wait", 0.3), "b1", ("wait", 0.5),
    "offline", ("wait", 0.6), "online", ("wait", 0.6),
    "banned", ("wait", 0.5), "right", "left", "online", "b1", ("wait", 1.0),
    "refused", ("wait", 0.5), "right", ("wait", 0.2), "online", "left", "b1", ("wait", 1.0),
    "b2", ("wait", 0.3), "right", "left", "b2", ("wait", 0.3),
]


class Walk:
    def __init__(self, prog, uimm, clock, out, run, classic=None):
        self.prog, self.uimm, self.clock, self.out, self.run = prog, uimm, clock, out, run
        self.pg, self.on_pg = build(prog, classic or prog.Matchmaker)
        self.hd, self.on_hd = build(prog, uimm.headless(prog, None))
        self.diff = uimm.Diff()
        self.frames = []
        self.trail = []             # the keys and events, for the report
        self.done = None

    def frame(self, keys=(), event=None, dt=STEP, label=None):
        """One turn of the frontend's loop (input, attract, tick, draw) in both."""
        if self.done:
            return
        import pygame
        self.clock.t += dt
        now = self.clock.t
        n = len(self.frames)
        out = []
        for mm, online in ((self.pg, self.on_pg), (self.hd, self.on_hd)):
            random.seed(n)
            if event is not None:
                event(mm, online)
            acts = list(keys)
            if mm.launching:
                mm.launching = False
                acts.append("go")
            r = None
            for a in acts:
                r = mm.act(a) or r
                if r in ("quit", "launch"):
                    break
            mm.attract_tick(now)
            mm.tick(now)
            mm.draw(now)
            out.append(r)
        name = "%s-%04d" % (self.run, n)
        if self.out:                # (the tests only look at the state)
            pygame.image.save(self.pg.back, os.path.join(self.out, name + ".png"))
        msg = self.uimm.frame(self.hd, self.diff, now=now, full=(n == 0)) or {"set": {}, "games": {}, "now": now}
        self.frames.append({"name": name, "msg": msg})
        self.trail.append(label or " ".join(keys) or "-")
        if out[0] != out[1]:
            self.done = "the two answered differently: %r" % (out,)
        elif out[0] in ("quit", "launch"):
            self.done = out[0]

    def wait(self, seconds):
        for _ in range(max(1, round(seconds / STEP))):
            self.frame()

    def save(self):
        with open(os.path.join(self.out, self.run + ".json"), "w", encoding="utf-8") as f:
            json.dump(self.frames, f, separators=(",", ":"))
        return [(f["name"], t) for f, t in zip(self.frames, self.trail)]


def tour(walk):
    for item in TOUR:
        if isinstance(item, tuple) and item[0] == "wait":
            walk.wait(item[1])
        elif callable(item):
            walk.frame(event=item, label="(cursor)")
        elif item in EVENTS:
            walk.frame(event=EVENTS[item], label="<" + item + ">")
        else:
            walk.frame(keys=item.split(), label=item)


def random_walk(walk, seed, steps):
    rng = random.Random(seed)
    names = sorted(EVENTS)
    for _ in range(steps):
        if walk.done:
            break
        roll = rng.random()
        if roll < 0.08:
            e = rng.choice(names)
            walk.frame(event=EVENTS[e], label="<" + e + ">")
        elif roll < 0.18:
            walk.wait(rng.choice((0.2, 0.5, 1.0, 2.6)))
        else:
            a = rng.choice(ACTIONS)
            # (the exit's YES would close it: the walk goes on in the Matchmaker)
            if a == "b1" and walk.pg.overlay == "exit":
                a = "b2"
            walk.frame(keys=[a], label=a)


def prepare(home):
    """The Matchmaker program with the fake library and server, its own home,
    the clock moved by hand and no program opening: (prog, uimm, clock, undo).
    undo() gives the environment, the clock and the programs back (the tests)."""
    saved = dict(os.environ)
    os.environ.update(FLIPEROS_SYSLOGO=os.path.join(ROOT, "config", "fliperos-syslogo"),
                      FLIPEROS_SYSLOGO_DATA=os.path.join(ROOT, "config", "syslogo"),
                      ATTRACT_DIR="/nonexistent", FLIPEROS_SYSLOGO_ALIASES="/nonexistent",
                      SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy", FLIPEROS_FE_NOSOUND="1",
                      PYGAME_HIDE_SUPPORT_PROMPT="1")
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home)
    os.environ["HOME"] = os.environ["FLIPEROS_HOME"] = home
    prog = shots.load_program()
    shots.seen_controls(prog)
    import feview
    import mmview
    import uimm
    unguard = guard_programs({os.path.basename(feview.SYSLOGO)})
    clock = shots.Clock()
    modules = [m for m in (prog, prog.fefront, feview, mmview) if hasattr(m, "time")]
    times = [m.time for m in modules]
    for m in modules:
        m.time = clock

    def undo():
        unguard()
        for m, t in zip(modules, times):
            m.time = t
        os.environ.clear()
        os.environ.update(saved)
    return prog, uimm, clock, undo


def settle_logos(mm):
    """The system logos are made in a thread the first time: wait for them
    (the page has them from the start)."""
    import feview
    for cat in mm.cats:
        for _ in range(250):
            if feview.logo_source(cat["logo"]) is not None or feview._logos.get(cat["logo"]) is None:
                break
            time.sleep(0.02)


# ── Names at their widest ──
# The nicknames the server lets in (12 of A-Z, 0-9, space and hyphen, its
# identity.py) as wide as they go; titles and a system with accents, CJK, an
# emoji (custom games and consoles have them) and more length than any row.
NAMES = {
    "nick": {"MANGO": "WWWWWWWWWWWW", "KIWI": "MMMM-MMMM MM", "LYNX": "W-W-W-W-W-W-", "TAPIR": "000000000000",
             "ZEBRA": "QQQQ QQQQ QQ", "OTTER": "WMWMWMWMWMWM", "GUAVA": "MMMMMMMMMMMM", "LIME": "WWWW WWWW WW",
             "BIGBLUE": "MWMWMWMWMWMW"},
    "title": {"sf2ce": "Street Fighter II': Édition Spéciale Ç Ñ Ü ß Ação ストリートファイター 😀 (World 920513)",
              "kof98": "The King of Fighters '98 - 拳皇 ★ Ünïcödé Ẽdição Ultra Longa Mesmo Que Não Caiba",
              "xmen": "X-Men 😀😀 (4 Players ver EAA) Ñandú",
              "mvsc2": "Marvel Vs. Capcom 2 Nouvel Âge des Héros 🎮"},
    "system": {"naomi": "Naömi Système Très Long 🎮"},
}


def renamed(value):
    """value with NAMES in place (a copy)."""
    if isinstance(value, dict):
        out = {k: renamed(v) for k, v in value.items()}
        if isinstance(out.get("nick"), str):
            out["nick"] = NAMES["nick"].get(out["nick"], out["nick"])
        if "key" in value and "name" in value and value["key"] in NAMES["system"]:
            out["name"] = NAMES["system"][value["key"]]
        return out
    if isinstance(value, list):
        return [renamed(v) for v in value]
    if isinstance(value, tuple) and len(value) >= 2 and value[0] in NAMES["title"]:
        return (value[0], NAMES["title"][value[0]]) + tuple(value[2:])
    return value


@contextlib.contextmanager
def wide_names():
    """The walk's server and library (tools/matchmaker/shots.py) with NAMES."""
    saved = {k: v for k, v in vars(shots).items() if k.isupper() and isinstance(v, (dict, list))}
    for k, v in saved.items():
        setattr(shots, k, renamed(v))
    try:
        yield
    finally:
        for k, v in saved.items():
            setattr(shots, k, v)


# ── The page ──
class Handler(compare.Handler):
    """mm-compare's server, plus POST /put/NAME: a frame's PNG (a data URL)
    the page drew, kept in OUT/html/NAME.png."""
    out = None

    def do_POST(self):
        name = os.path.basename(self.path.split("?", 1)[0])
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        ok = self.path.startswith("/put/") and body.startswith("data:image/png;base64,")
        if ok:
            with open(os.path.join(self.out, "html", name + ".png"), "wb") as f:
                f.write(base64.b64decode(body.split(",", 1)[1]))
        self.send_response(200 if ok else 400)
        self.send_header("Content-Length", "0")
        self.end_headers()


def render(port, run):
    """One Chrome draws the whole run; the frames arrive through Handler.
    A Chrome that leaves without the page done (it happens, rarely, on the
    first start) gets one more go."""
    url = "http://localhost:%d/tools/themes/mm-walk.html?run=%s" % (port, run)
    profile = subprocess.run(["wslpath", "-w", "/tmp"], capture_output=True, text=True).stdout.strip()
    for _ in range(2):
        data = "%s\\mmwalk-chrome-%d-%d" % (profile, os.getpid(), int(time.time() * 1000))
        got = subprocess.run([compare.CHROME, "--headless=new", "--disable-gpu", "--dump-dom",
                              "--virtual-time-budget=36000000", "--force-device-scale-factor=1",
                              "--user-data-dir=" + data, url], capture_output=True, text=True, timeout=7200)
        local = subprocess.run(["wslpath", "-u", data], capture_output=True, text=True).stdout.strip()
        if local:
            shutil.rmtree(local, ignore_errors=True)
        out = got.stdout
        for line in out.replace("&quot;", '"').splitlines():
            if line.strip().split(">")[-1].startswith("PAGE ERROR"):
                print(line.strip()[:400])
        if "DONE" in out:
            return True
        print("chrome left early:", got.returncode, got.stderr.strip()[-300:])
    return False


def differ(pygame, a, b):
    """(really different, off by <= TOLERANCE, the picture of the difference)."""
    if pygame.image.tostring(a, "RGB") == pygame.image.tostring(b, "RGB"):
        return 0, 0, None
    diff = a.copy()
    dim = pygame.Surface(a.get_size())
    dim.set_alpha(170)
    diff.blit(dim, (0, 0))
    n = near = 0
    for y in range(a.get_height()):
        for x in range(a.get_width()):
            pa, pb = a.get_at((x, y))[:3], b.get_at((x, y))[:3]
            if pa != pb:
                if max(abs(p - q) for p, q in zip(pa, pb)) <= compare.TOLERANCE:
                    near += 1
                    diff.set_at((x, y), (255, 200, 0))
                else:
                    n += 1
                    diff.set_at((x, y), (255, 0, 0))
    return n, near, diff


def main():
    out = os.path.abspath(sys.argv[1])
    runs = sys.argv[2:] or ["tour", "random:1:400", "random:2:400", "random:3:400", "names:4:400"]
    os.makedirs(out, exist_ok=True)
    import pygame
    prog, uimm, clock, undo = prepare(os.path.join(out, "home"))
    trails = {}
    for spec in runs:
        kind, *rest = spec.split(":")
        run = kind if kind == "tour" else ("n%s" if kind == "names" else "r%s") % rest[0]
        with wide_names() if kind == "names" else contextlib.nullcontext():
            walk = Walk(prog, uimm, clock, out, run)
            settle_logos(walk.pg)
            if kind == "tour":
                tour(walk)
            else:
                random_walk(walk, int(rest[0]), int(rest[1]))
        trails[run] = walk.save()
        print(run, len(walk.frames), "frames", ("(stopped: %s)" % walk.done) if walk.done else "")
    undo()
    # One Chrome per run; the page sends each frame's PNG to the server.
    Handler.refs = Handler.out = out
    server = http.server.ThreadingHTTPServer(("0.0.0.0", 0), functools.partial(Handler, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    for d in ("html", "diff"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    report, total, bad_frames = [], 0, 0
    for run, trail in trails.items():
        names = [n for n, _ in trail]
        keys = dict(trail)
        for name in names:
            path = os.path.join(out, "html", name + ".png")
            if os.path.exists(path):
                os.remove(path)
        if not render(port, run):
            report.append("%s: the page did not finish" % run)
        for name in names:
            path = os.path.join(out, "html", name + ".png")
            if not os.path.exists(path):
                report.append("%s NO OUTPUT" % name)
                bad_frames += 1
                continue
            a = pygame.image.load(os.path.join(out, name + ".png"))
            b = pygame.image.load(path)
            n, near, diff = differ(pygame, a, b)
            if diff is not None:
                pygame.image.save(diff, os.path.join(out, "diff", name + ".png"))
                compare.side_by_side(pygame, a, b, diff, os.path.join(out, "diff", name + "-side.png"))
            if n:
                bad_frames += 1
                total += n
                k = names.index(name)
                report.append("%s %6d  (+%d near)  after: %s" % (name, n, near,
                              " | ".join(keys[x] for x in names[max(0, k - 6):k + 1])))
    server.shutdown()
    frames = sum(len(t) for t in trails.values())
    report.append("FRAMES %d  DIFFERENT %d  PIXELS %d" % (frames, bad_frames, total))
    with open(os.path.join(out, "report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    print("\n".join(report[-40:]))
    return 1 if bad_frames else 0


if __name__ == "__main__":
    sys.exit(main())
