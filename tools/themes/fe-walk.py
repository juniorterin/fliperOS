#!/usr/bin/env python3
"""The frontend's HTML drawing against the classic one, on a cabinet with its
real library: the same keys pressed in both, every frame compared pixel by
pixel.

  py -3 tools/themes/fe-walk.py OUT [WALK...] [--host fliperos@192.168.1.241]

WALK is a name of WALKS or ANIMS (below) or random:SEED:STEPS; none = all of
WALKS and ANIMS, random:1:300 and random:2:300. OUT gets ref/ (pygame), html/
(the page), diff/ (pygame | HTML | the difference) and report.txt. Exit 1
when a frame differs.

How (the PC runs this file with Windows Python, stdlib only; the cabinet
runs it too, with the "cabinet" commands):
  - this tree's gui goes to the cabinet's /tmp/fewalk (nothing installed is
    touched), with a HOME of its own there: links to the real one and a
    copy of ~/.config/fliperos, fresh for each walk, so a favourite or a
    filter of the walk never reaches the cabinet's files;
  - pygame: fliperos-frontend in its --shot mode (no animation, no video,
    a frame after each key) with play/launch/scrape/delete turned into
    nothing; a random walk picks its keys there, frame by frame, never one
    that opens a game or closes the frontend;
  - the page: fliperos-ui --headless with the default theme and ?shot=1
    (the clock stopped, the star sky of seed 7), through an ssh tunnel, in
    the PC's Chrome (DevTools); the keys go in through fliperos.input.press (the SDK menus hear them too). The
    backend refuses what needs a real button (launch, edit, hide, exit...);
  - ANIMS, the animations frame by frame: the same with the animations on
    (the page's &anim=1, pygame's shot turned off once open), on a clock the
    test moves in both, FPS frames a second (time.monotonic in pygame,
    performance.now in the page).
The PC's Chrome is not the cabinet's QtWebEngine: same canvas, other engine.
"""
import base64
import json
import os
import random
import shutil
import socket
import struct
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REMOTE = "/tmp/fewalk"
TOLERANCE = 3                   # mm-compare's: off by this much is not a difference
T0 = 1000.0                     # the instant both draw at (the chosen tile's plasma follows it)
FPS = 32                        # the animations' frames a second (T0 + n / FPS, x 1000, exact in both)

# The scripted walks: (system key or None = the one frontend.json has, keys).
# Each starts on the cabinet's frontend.json game, in the list. A key "a/b" is
# a in pygame and b on the page ("-": nothing), where the two differ on
# purpose (the Tab: the classic one's VIEW and TRANSITION rows, the page's
# THEME and its THEME OPTIONS).
WALKS = {
    # the list: rows, pages, the ends, the systems both ways
    "list": (None, "down down down down b6 b6 b6 b3 up up b3 b3 b3 up up up right left left right down"),
    # the modes: full screen, grid and back, moving in each
    "modes": (None, "start down down right start down right down left start up"),
    # groups and clones: open and close what the rows open
    "groups": (None, "b1 down b2 b1 b2 up up b1 down down b2 down b1 b2 b2"),
    # the game menu: tiles, FAV twice, the "+" page and its second page
    "popup": (None, "b1 right right left b2 b1 b4 b4 right right b1 down down right left b2 b2"),
    # the filter (b5) beside the list: the search's keyboard, a criterion's
    # values, a label taken off, the similar games, and all off; then the dialog
    "filters": (None, "b5 b1 right b1 down b1 b2 down down b1 down b1 up up up up b1 down down b1 down b1 b2 b5 up b1 b2"),
    "filters-dialog": (None, "start b5 down down b1 down b1 down b1 b2 up up b1 b2 b5 up up b1 up b1 b2 start b5 b1 right b1 b2 b2"),
    # the favourites, from the list
    "favs": (None, "b4 down b4 up up up b4 b4"),
    # the exit question: NO and back
    "exit": (None, "b2 down up b2"),
    # the Tab menu: only looking (its rows change games and files)
    "tab": (None, "tab down down down up b2"),
    # Tab > Frontend controls: the rows and columns, and back (no pick: it writes)
    "controls": (None, "tab" + " down" * 10 + " down/- b1 down down down right right left down up up up b2 b2"),
}
# The animations: keys and ~S (S seconds of frames, the clock moving).
ANIMS = {
    "a-switch": (None, "right ~1.6 left ~0.2 left ~1.6"),      # the strip, the pick, the change of list
    "a-modes": (None, "start ~0.7 down ~0.3 start ~0.7 right ~0.3 start ~0.7"),
    "a-menu": (None, "down b1 ~0.6 right ~0.3 right ~0.3 b2 ~0.5"),
    "a-group": (None, "b1 ~0.4 down ~0.2 b2 ~0.4"),
    "a-scroll": (None, "b6 ~0.4 b3 ~0.4 down ~0.3 up ~0.3"),
    "a-exit": (None, "b2 ~0.5 b2 ~0.4"),
    "a-tab": (None, "tab ~0.6 down ~0.3 b2 ~0.5"),
    "a-filter": (None, "b5 ~0.5 down ~0.2 b2 ~0.4"),
    "a-fav": (None, "b4 ~0.6 b4 ~0.6"),
}
ALPHABET = "up down left right b1 b2 b3 b6 b4 b5 start".split()
SAFE_TILES = ("fav", "more", "cheevos")     # the game menu's tiles a random b1 may open
LOOK_ONLY = ("up", "down", "left", "right", "b2")


# ── On the cabinet ──
# What both read that the frontend on the tube (and the backend's own
# refresh) keeps writing: copied when the tree comes (BASE/<copy>), so every
# walk, pygame's and the page's, starts from the same data. Without it a
# walk's lists came grouped and the next one's not (~/.cache/fliperos/lists
# rewritten in between).
FROZEN = {".config/fliperos": "config-fliperos", ".cache/fliperos": "cache-fliperos",
          ".local/share/fliperos/lists": "share-fliperos/lists",
          ".local/share/fliperos/stats": "share-fliperos/stats"}


def cabinet_home(base):
    """BASE/home: links to everything of the real home, and fresh copies of
    the FROZEN folders taken when the tree came."""
    real = os.path.expanduser("~")
    home = os.path.join(base, "home")
    shutil.rmtree(home, ignore_errors=True)

    def mirror(rel):
        os.makedirs(os.path.join(home, rel), exist_ok=True)
        src = os.path.join(real, rel)
        for name in os.listdir(src) if os.path.isdir(src) else ():
            sub = os.path.join(rel, name) if rel else name
            if sub in FROZEN:
                continue
            if any(f.startswith(sub + "/") for f in FROZEN):
                mirror(sub)
            else:
                os.symlink(os.path.join(src, name), os.path.join(home, sub))

    mirror("")
    for rel, copy in FROZEN.items():
        if os.path.isdir(os.path.join(base, copy)):
            shutil.copytree(os.path.join(base, copy), os.path.join(home, rel), symlinks=True)
    return home


def cabinet_config(base, home, system):
    """The frontend.json both read: the list mode, no kiosk, the system asked."""
    with open(os.path.join(home, ".config", "fliperos", "frontend.json")) as f:
        cfg = json.load(f)
    cfg.update(mode="list", commercial=False)
    if system:
        cfg["category"] = system
    # The game: where the system's list was (the page opens on ?game=).
    game = (cfg.get("positions") or {}).get(cfg.get("category")) or cfg.get("game")
    cfg["game"] = game
    cfg.setdefault("positions", {})[cfg.get("category")] = game
    path = os.path.join(base, "frontend.json")
    with open(path, "w") as f:
        json.dump(cfg, f)
    return path, cfg


def cabinet_env(home):
    os.environ.update(HOME=home, FLIPEROS_HOME=home, FLIPEROS_FE_NOSOUND="1", PYGAME_HIDE_SUPPORT_PROMPT="1")


def pick(fe, rng):
    """A random key the walk may press now: never one that opens a game,
    leaves the frontend or goes where the rows change files."""
    o = fe.overlay
    if o is None:
        keys = ALPHABET
    elif o == "popup":
        tiles = fe.popup_tiles()
        tile = tiles[fe.ov.get("sel", 0) % len(tiles)] if tiles else {}
        keys = [k for k in ALPHABET if k not in ("b1", "start")] + (["b1"] if tile.get("kind") in SAFE_TILES else [])
    elif o in ("filter", "clones"):
        keys = [k for k in ALPHABET if k != "start"]
    else:
        keys = LOOK_ONLY
    return rng.choice(keys)


def frame(fe, now=None):
    """A frame (at the stopped clock, or at now), once the system logos it
    asked for are made (a thread makes them; the page has them before it
    draws): drawn again while a draw asks for one it did not have."""
    import feview
    # (the "+" page's arcade info comes in a thread: the page waits for its fetch too)
    for _ in range(3000):          # (up to 60 s: the Arcade Database online is slow)
        if not (isinstance(fe.ov, dict) and fe.ov.get("loading")):
            break
        time.sleep(0.02)
    # (the trophy's list comes in a thread too: the page waits for it, and the
    # list opens on the frame it came, as the classic one's cheevos_tick)
    wait = getattr(fe, "cheevos_wait", None)
    if wait is not None:
        for _ in range(3000):
            if not wait.get("loading"):
                break
            time.sleep(0.02)
        fe.cheevos_tick()
    # (and the achievements badge: the draw asks fecheevos for a hash or a list
    # in a thread, the page waits for its fetch: drawn again once it is known)
    cheevos = getattr(fe, "cheevos", None)

    def asking():
        if cheevos is None:
            return False
        with cheevos.lock:
            return bool(cheevos.pending)

    for _ in range(6):
        before = set(feview._logos)
        fe.draw(fe.start if now is None else now)
        asked = asking()
        for _ in range(500):
            if "..." not in list(feview._logos.values()) and not asking():
                break
            time.sleep(0.02)
        if set(feview._logos) == before and not asked:
            return


def expand(tokens):
    """Keys and ~S into the steps: a key, or "+" (a frame later)."""
    out = []
    for t in tokens:
        if t.startswith("~"):
            out += ["+"] * round(float(t[1:]) * FPS)
        else:
            out.append(t)
    return out


def cabinet_one(base, spec):
    """One walk in pygame (its own process: the frontend's modules start
    clean): BASE/ref/NAME-N.png and BASE/ref/NAME.keys."""
    import importlib.machinery
    import importlib.util
    import argparse
    walk = json.loads(spec)
    home = cabinet_home(base)
    cabinet_env(home)
    cfgpath, _ = cabinet_config(base, home, walk.get("system"))
    gui = os.path.join(base, "fliperos-setup", "gui")
    sys.path.insert(0, gui)
    path = os.path.join(gui, "fliperos-frontend")
    loader = importlib.machinery.SourceFileLoader("fe_walk_frontend", path)
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("fe_walk_frontend", loader))
    loader.exec_module(module)
    module.CONFIG = cfgpath
    import fedata
    done = []
    nothing = lambda name: (lambda *a, **k: done.append(name))
    for name in ("play", "launch", "launch_link", "launch_pending", "play_online", "scrape"):
        setattr(module.Frontend, name, nothing(name))
    fedata.Library.delete = nothing("delete")
    out = os.path.join(base, "ref")
    os.makedirs(out, exist_ok=True)
    prefix = os.path.join(out, walk["name"])
    anim = bool(walk.get("anim"))
    clock = [T0]
    if anim:
        # The clock the test moves (every module reads time.monotonic()), no video.
        time.monotonic = lambda: clock[0]
        fedata.Library.video = lambda *a, **k: None
    fe = module.Frontend(argparse.Namespace(shot=prefix, keys="", media=False))
    fe.overlay = None
    fe.start = T0
    if anim:
        fe.shot = None          # (opened as in --shot: no sound, no video, the stars of seed 7)
    rng = random.Random(walk.get("seed"))
    keys = expand(walk.get("keys") or [])
    steps = len(keys) if keys else walk.get("steps", 0)
    pressed, ticks = [], 0
    frame(fe, clock[0] if anim else None)
    fe.pg.image.save(fe.back, "%s-0.png" % prefix)
    for i in range(steps):
        k = keys[i] if keys else pick(fe, rng)
        pressed.append(k)
        if k == "+":
            ticks += 1
            clock[0] = T0 + ticks / FPS
        elif k.split("/")[0] != "-" and fe.act(k.split("/")[0]) == "quit":
            pressed.append("(quit)")
            break
        if anim:
            fe.tick(clock[0])
        frame(fe, clock[0] if anim else None)
        fe.pg.image.save(fe.back, "%s-%d.png" % (prefix, i + 1))
    with open(prefix + ".keys", "w") as f:
        json.dump({"keys": pressed, "blocked": done}, f)
    return 0


def cabinet_serve(base, system, secs, anim=False):
    """The headless backend with the default theme and ?shot=1, on its own
    HOME: prints the page's address."""
    home = cabinet_home(base)
    cfgpath, cfg = cabinet_config(base, home, system)
    gui = os.path.join(base, "fliperos-setup", "gui")
    # (clean for each walk: the theme's own settings, the view among them, are
    # kept here, and the walk before would leave its view to the next)
    themecfg = os.path.join(base, "themecfg")
    shutil.rmtree(themecfg, ignore_errors=True)
    os.makedirs(themecfg, exist_ok=True)
    with open(os.path.join(themecfg, "themes.json"), "w") as f:
        json.dump({"frontend": "fliperos"}, f)
    env = dict(os.environ, HOME=home, FLIPEROS_HOME=home,
               FLIPEROS_THEME_TOOL=os.path.join(base, "config", "fliperos-theme"),
               FLIPEROS_SYSTEM_THEMES=os.path.join(gui, "themes"), FLIPEROS_THEMES_CONFIG=themecfg,
               FLIPEROS_THEMES=os.path.join(base, "userthemes"), FLIPEROS_THEMES_CACHE=os.path.join(base, "themecache"),
               FLIPEROS_FRONTEND_CONFIG=cfgpath, FLIPEROS_UI_QUERY="shot=1&%st0=%r&game=%s" % ("anim=1&" if anim else "", T0, cfg.get("game") or ""),
               FLIPEROS_UI_READY_WAIT="600", FLIPEROS_WEB_MODULE=os.path.join(base, "config", "fliperos-web"),
               XDG_RUNTIME_DIR="/run/user/%d" % os.getuid())
    env.pop("FLIPEROS_UI_DEV", None)
    subprocess.run(["pkill", "-f", "[f]ewalk/fliperos-setup/gui/fliperos-ui --headless"])
    url = os.path.join(base, "serve.url")
    with open(url, "w") as out, open(os.path.join(base, "serve.err"), "w") as err:
        subprocess.Popen(["timeout", str(secs), "python3", os.path.join(gui, "fliperos-ui"), "--headless"],
                         stdout=out, stderr=err, stdin=subprocess.DEVNULL, env=env, start_new_session=True)
    for _ in range(200):
        with open(url) as f:
            line = f.readline().strip()
        if "start" in line:
            print(line)
            return 0
        time.sleep(0.25)
    with open(os.path.join(base, "serve.err")) as f:
        sys.stderr.write(f.read()[-2000:])
    return 1


# ── On the PC ──
PLINK = r"C:\Program Files\PuTTY\plink.exe"
PSCP = r"C:\Program Files\PuTTY\pscp.exe"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PASSWORD = os.environ.get("FLIPEROS_PASSWORD", "fliperos")


def ssh(host, command, **kw):
    return subprocess.run([PLINK, "-ssh", "-batch", "-pw", PASSWORD, host, command], **kw)


def send_tree(host):
    """The gui (what git knows, as it is on disk), fliperos-theme, fliperos-web
    and this file, to the cabinet's REMOTE."""
    listed = subprocess.run(["git", "-C", ROOT, "ls-files", "-s", "fliperos-setup/gui", "config/fliperos-theme",
                             "config/fliperos-web", "config/syslogo", "config/fliperos-syslogo"],
                            capture_output=True, text=True, check=True).stdout.splitlines()
    files = [(line.split("\t", 1)[1], line.split()[0] == "100755") for line in listed]
    files.append(("tools/themes/fe-walk.py", False))
    tmp = os.path.join(tempfile.gettempdir(), "fewalk.tar")
    with tarfile.open(tmp, "w") as tar:
        for rel, exe in files:
            path = os.path.join(ROOT, rel)
            if os.path.isfile(path):
                info = tar.gettarinfo(path, rel)
                info.mode = 0o755 if exe else 0o644
                with open(path, "rb") as f:
                    tar.addfile(info, f)
    subprocess.run([PSCP, "-batch", "-q", "-pw", PASSWORD, tmp, host + ":/tmp/fewalk.tar"], check=True)
    ssh(host, "rm -rf {0} && mkdir -p {0} && tar -xf /tmp/fewalk.tar -C {0} && rm /tmp/fewalk.tar".format(REMOTE)
              + "".join(" && mkdir -p {0}/%s && (cp -a ~/%s/. {0}/%s/ 2>/dev/null || true)"
                        % (copy, rel, copy) for rel, copy in FROZEN.items()).format(REMOTE)
              # (without the saved lists: both read the frozen disk, not a list another
              # process saved; one came ungrouped from the tube's frontend)
              + " && rm -rf {0}/cache-fliperos/lists".format(REMOTE)
              # (and without the Setup's last answer of the systems and filters: the
              # page's backend asks again at once, the classic one only later; a
              # system added in between was on one side only)
              + " && rm -f {0}/cache-fliperos/frontend-systems {0}/cache-fliperos/frontend-filters".format(REMOTE),
        check=True)


def fetch_refs(host, out):
    data = ssh(host, "tar -C %s/ref -cf - ." % REMOTE, capture_output=True).stdout
    tmp = os.path.join(out, "ref.tar")
    with open(tmp, "wb") as f:
        f.write(data)
    with tarfile.open(tmp) as tar:
        tar.extractall(os.path.join(out, "ref"), filter="data")
    os.remove(tmp)


class WS:
    """The DevTools websocket (stdlib only)."""

    def __init__(self, url):
        host, path = url[len("ws://"):].split("/", 1)
        h, p = host.split(":")
        self.s = socket.create_connection((h, int(p)))
        self.s.settimeout(120)          # (a page that never answers: an error, not a test stuck)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(("GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (path, host, key)).encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.s.recv(4096)
        self.rest, self.n, self.events = buf.split(b"\r\n\r\n", 1)[1], 0, []

    def read(self, n):
        while len(self.rest) < n:
            chunk = self.s.recv(1 << 20)
            if not chunk:
                raise EOFError
            self.rest += chunk
        out, self.rest = self.rest[:n], self.rest[n:]
        return out

    def send(self, obj):
        data = json.dumps(obj).encode()
        mask = os.urandom(4)
        n = len(data)
        head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n)
                                if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n))
        self.s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        data = b""
        while True:
            b0, b1 = self.read(2)
            n = b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self.read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self.read(8))[0]
            data += self.read(n)
            if b0 & 0x80:
                return json.loads(data)

    def call(self, method, **params):
        self.n += 1
        self.send({"id": self.n, "method": method, "params": params})
        while True:
            msg = self.recv()
            if msg.get("id") == self.n:
                return msg.get("result", msg)
            self.events.append(msg)

    def js(self, code):
        r = self.call("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            raise RuntimeError(str(r["exceptionDetails"])[:500])
        return r.get("result", {}).get("value")


# Counted from the start (on every new document, before the page's own
# scripts): the requests the first frame waits for too.
INFLIGHT_JS = r"""
// The requests on their way (the game's info for the "+" page, a system's
// list): the frame waits for them, as pygame's waits for its threads. (Events
// come by the WebSocket: no request stays open.)
if (!window.__inflight) {
  const real = window.fetch.bind(window);
  window.__inflight = { n: 0 };
  const count = p => { __inflight.n++; return p.finally(() => { __inflight.n--; }); };
  window.fetch = (...a) => count(real(...a));
  // (fetch ends at the headers: the body, read after, counts too)
  for (const k of ["json", "text", "blob", "arrayBuffer"]) {
    const body = Response.prototype[k];
    Response.prototype[k] = function () { return count(body.call(this)); };
  }
}
"""


# What the page runs: wait for it to settle, the frame, and the comparison.
PAGE_JS = r"""
window.__walk = {
  frames: n => new Promise(r => { let k = 0; const f = () => (++k >= n ? r() : requestAnimationFrame(f)); requestAnimationFrame(f); }),
  async idle() {
    await this.frames(3);
    for (let i = 0; i < 1500; i++) {
      const busy = (window.PG && PG.image.pending && PG.image.pending()) || __inflight.n > 0;
      if (!busy) break;
      await new Promise(r => setTimeout(r, 20));
    }
    await this.frames(3);
  },
  // What the screen shows now (every canvas of the screen's size, in order).
  screen() {
    const w = fe.back.canvas.width, h = fe.back.canvas.height;
    const comp = document.createElement("canvas"); comp.width = w; comp.height = h;
    const cc = comp.getContext("2d");
    document.querySelectorAll("canvas").forEach(c => { if (c.width === w && c.height === h) cc.drawImage(c, 0, 0); });
    return comp;
  },
  // Until the screen stops changing (the clock is stopped in every shot): what
  // a drawing asks for only as it draws (a logo, an icon) comes in and is drawn
  // too, as pygame's frame() draws again while its threads still make logos.
  async settle() {
    await this.idle();
    let last = this.screen().toDataURL();
    for (let i = 0; i < 40; i++) {
      await new Promise(r => setTimeout(r, 120));
      await this.idle();
      const now = this.screen().toDataURL();
      if (now === last) break;
      last = now;
    }
  },
  load: src => new Promise((ok, bad) => { const i = new Image(); i.onload = () => ok(i); i.onerror = bad; i.src = src; }),
  async compare(ref, tol) {
    // What the screen shows: every canvas on the page, in order (the Tab menu
    // and the game menu are the SDK's, a canvas over the theme's).
    const w = fe.back.canvas.width, h = fe.back.canvas.height;
    const comp = document.createElement("canvas"); comp.width = w; comp.height = h;
    const cc = comp.getContext("2d");
    document.querySelectorAll("canvas").forEach(c => { if (c.width === w && c.height === h) cc.drawImage(c, 0, 0); });
    const html = comp.toDataURL("image/png");
    const page = cc.getImageData(0, 0, w, h).data;
    const img = await this.load(ref);
    const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
    const cx = cv.getContext("2d"); cx.drawImage(img, 0, 0);
    const want = cx.getImageData(0, 0, w, h);
    if (img.width !== w || img.height !== h) return { html, n: w * h, near: 0, size: [img.width, img.height] };
    const d = want.data; let n = 0, near = 0;
    const out = cx.createImageData(w, h);
    for (let i = 0; i < d.length; i += 4) {
      const m = Math.max(Math.abs(d[i] - page[i]), Math.abs(d[i + 1] - page[i + 1]), Math.abs(d[i + 2] - page[i + 2]));
      const dim = [d[i] * 0.33, d[i + 1] * 0.33, d[i + 2] * 0.33];
      const px = m === 0 ? dim : m <= tol ? [255, 200, 0] : [255, 0, 0];
      if (m > tol) n++; else if (m) near++;
      out.data.set([px[0], px[1], px[2], 255], i);
    }
    let side = null;
    if (n || near) {
      const s = document.createElement("canvas"); s.width = (w * 3 + 8) * 2; s.height = h * 2;
      const sx = s.getContext("2d"); sx.imageSmoothingEnabled = false; sx.fillStyle = "#fff"; sx.fillRect(0, 0, s.width, s.height);
      cx.putImageData(out, 0, 0);
      const pageImg = await this.load(html);
      [img, pageImg, cv].forEach((src, k) => sx.drawImage(src, 0, 0, w, h, k * (w + 4) * 2, 0, w * 2, h * 2));
      side = s.toDataURL("image/png");
    }
    return { html, n, near, side };
  },
};
true
"""


def chrome():
    prof = tempfile.mkdtemp(prefix="fewalk-chrome-")
    port = 9400 + os.getpid() % 500
    proc = subprocess.Popen([CHROME, "--headless=new", "--remote-debugging-port=%d" % port, "--user-data-dir=" + prof,
                             "--window-size=800,600", "--force-device-scale-factor=1", "--disable-gpu",
                             "--autoplay-policy=no-user-gesture-required", "about:blank"])
    for _ in range(100):
        try:
            tabs = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json" % port))
            page = next(t for t in tabs if t["type"] == "page")
            break
        except Exception:
            time.sleep(0.2)
    ws = WS(page["webSocketDebuggerUrl"])
    ws.call("Page.enable")
    ws.call("Runtime.enable")
    return proc, prof, ws


def save_data_url(data, path):
    with open(path, "wb") as f:
        f.write(base64.b64decode(data.split(",", 1)[1]))


# The animations: performance.now is the test's clock (T0 from the start).
CLOCK_JS = """(() => {
  let T = %r;
  performance.now = () => T * 1000;
  window.__walkClock = t => { T = t; };
})();"""


def run_page(host, ws, out, name, system, keys, anim=False):
    """The page with the walk's keys: (frames compared, report lines)."""
    url = ssh(host, "python3 %s/tools/themes/fe-walk.py cabinet-serve %s %s 900%s"
              % (REMOTE, REMOTE, system or "-", " anim" if anim else ""),
              capture_output=True, text=True).stdout.strip().splitlines()
    url = url[-1] if url else ""
    if "127.0.0.1:" not in url:
        return 0, ["%s: no backend (%s)" % (name, url)]
    port = int(url.split("127.0.0.1:", 1)[1].split("/", 1)[0])
    tunnel = subprocess.Popen([PLINK, "-ssh", "-batch", "-pw", PASSWORD, "-N", "-L",
                               "127.0.0.1:%d:127.0.0.1:%d" % (port, port), host],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    report, frames = [], 0
    try:
        time.sleep(2)
        script = ws.call("Page.addScriptToEvaluateOnNewDocument", source=CLOCK_JS % T0)["identifier"] if anim else None
        counter = ws.call("Page.addScriptToEvaluateOnNewDocument", source=INFLIGHT_JS)["identifier"]
        # (the page before is marked: navigate returns before it leaves, and its
        # fe would pass for the new one's)
        try:
            ws.js("window.__stale = true; true")
        except RuntimeError:
            pass
        ws.call("Page.navigate", url=url)
        for _ in range(300):
            time.sleep(0.2)
            try:
                if ws.js("!window.__stale && !!(window.fe && fe.press && fe.cats && fe.cats.length && fe.rows && fe.back)"):
                    break
            except RuntimeError:
                pass
        ws.js(PAGE_JS)
        # Never a game on the tube from here (the backend refuses it too).
        ws.js("fliperos.launch = async () => false; true")
        # The automatic scrape as pygame's here sees it (made in --shot, it never
        # follows the cabinet's service): still counting, not the real progress.
        ws.js("fliperos.status = async () => ({ harvest: { scanned: false } }); true")
        ticks = 0
        for i in range(len(keys) + 1):
            if i and keys[i - 1] == "+":
                ticks += 1
                ws.js("__walkClock(%r); true" % (T0 + ticks / FPS))
            elif i and keys[i - 1].split("/")[-1] != "-":
                ws.js("fliperos.input.press(%s); true" % json.dumps(keys[i - 1].split("/")[-1]))
            ws.js("__walk.settle()")
            ref = os.path.join(out, "ref", "%s-%d.png" % (name, i))
            if not os.path.exists(ref):
                report.append("%s-%d: no pygame frame" % (name, i))
                break
            with open(ref, "rb") as f:
                ref_url = "data:image/png;base64," + base64.b64encode(f.read()).decode()
            got = ws.js("__walk.compare(%s, %d)" % (json.dumps(ref_url), TOLERANCE))
            frames += 1
            save_data_url(got["html"], os.path.join(out, "html", "%s-%d.png" % (name, i)))
            if got.get("side"):
                save_data_url(got["side"], os.path.join(out, "diff", "%s-%d.png" % (name, i)))
            if got["n"]:
                report.append("%s-%d %6d  (+%d near)  after: %s" % (name, i, got["n"], got["near"],
                              " ".join(keys[max(0, i - 6):i])))
        errors = [e for e in ws.events if e.get("method") == "Runtime.exceptionThrown"]
        for e in errors[:5]:
            d = e["params"]["exceptionDetails"]
            report.append("%s PAGE ERROR %s" % (name, ((d.get("exception") or {}).get("description") or d.get("text"))[:300]))
        ws.events.clear()
        if script:
            ws.call("Page.removeScriptToEvaluateOnNewDocument", identifier=script)
        ws.call("Page.removeScriptToEvaluateOnNewDocument", identifier=counter)
    finally:
        tunnel.terminate()
        ssh(host, "pkill -f '[f]ewalk/fliperos-setup/gui/fliperos-ui --headless'")
    return frames, report


def main():
    if sys.argv[1:2] == ["cabinet-one"]:
        return cabinet_one(sys.argv[2], sys.argv[3])
    if sys.argv[1:2] == ["cabinet-serve"]:
        return cabinet_serve(sys.argv[2], None if sys.argv[3] == "-" else sys.argv[3], int(sys.argv[4]),
                             sys.argv[5:6] == ["anim"])
    args = sys.argv[1:]
    host = "fliperos@192.168.1.241"
    if "--host" in args:
        i = args.index("--host")
        host = args[i + 1]
        del args[i:i + 2]
    out = os.path.abspath(args[0])
    names = args[1:] or list(WALKS) + list(ANIMS) + ["random:1:300", "random:2:300"]
    for d in ("ref", "html", "diff"):
        shutil.rmtree(os.path.join(out, d), ignore_errors=True)
        os.makedirs(os.path.join(out, d))
    walks = []
    for n in names:
        if n.startswith("random:"):
            _, seed, steps = n.split(":")
            walks.append({"name": "r" + seed, "seed": int(seed), "steps": int(steps), "system": None})
        else:
            system, keys = WALKS[n] if n in WALKS else ANIMS[n]
            walks.append({"name": n, "keys": keys.split(), "system": system, "anim": n in ANIMS})
    print("sending the tree to", host)
    send_tree(host)
    for w in walks:
        r = ssh(host, "cd %s && python3 tools/themes/fe-walk.py cabinet-one %s '%s'" % (REMOTE, REMOTE, json.dumps(w)),
                capture_output=True, text=True)
        print("pygame", w["name"], "rc=%d" % r.returncode, r.stderr.strip()[-600:])
    fetch_refs(host, out)
    proc, prof, ws = chrome()
    report, frames = [], 0
    try:
        for w in walks:
            with open(os.path.join(out, "ref", w["name"] + ".keys")) as f:
                keys = [k for k in json.load(f)["keys"] if k != "(quit)"]
            try:
                n, lines = run_page(host, ws, out, w["name"], w.get("system"), keys, w.get("anim"))
            except (OSError, RuntimeError, EOFError) as e:
                # (the next walk in a new Chrome)
                n, lines = 0, ["%s STOPPED %s: %s" % (w["name"], type(e).__name__, e)]
                proc.terminate()
                proc, prof, ws = chrome()
            frames += n
            report += lines
            print("page", w["name"], n, "frames,", len([x for x in lines if " near)" in x]), "different")
    finally:
        proc.terminate()
        time.sleep(1)
        shutil.rmtree(prof, ignore_errors=True)
    bad = len([x for x in report if " near)" in x])
    report.append("FRAMES %d  DIFFERENT %d" % (frames, bad))
    with open(os.path.join(out, "report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    print("\n".join(report[-40:]))
    return 1 if bad or len(report) > 1 else 0


if __name__ == "__main__":
    sys.exit(main())
