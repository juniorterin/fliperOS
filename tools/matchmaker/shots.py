#!/usr/bin/env python3
"""Real screenshots of the Matchmaker (fliperos-setup/gui/fliperos-matchmaker):
the program itself, drawn with a fake library (a few arcade games, with the
snaps and logos of ART_DIR when given) and a fake online session (the counts
and a lobby as the server sends them). PNGs at 3x, nearest, like the mockups.

    docker run --rm -v "$PWD:/w" -v ART:/art -w /w fliperos-guitest \\
        python3 tools/matchmaker/shots.py OUT_DIR [/art]
    docker run --rm -v "$PWD:/w" -w /w fliperos-tests-pil \\
        python3 tools/matchmaker/shots.py --gif OUT_DIR     # the page switch frames -> GIF

ART_DIR holds snap_<system>_<name>.png and logo_<system>_<name>.png.
"""
import copy
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import threading
import types

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GUI = os.path.join(ROOT, "fliperos-setup", "gui")
SCALE = 3
STEP = 1 / 30                 # the GIF's frame time

GAMES = {
    "mame": [
        ("sf2ce", "Street Fighter II': Champion Edition (World 920513)", "1992", "Capcom", "2"),
        ("ssf2t", "Super Street Fighter II Turbo (World 940223)", "1994", "Capcom", "2"),
        ("kof98", "The King of Fighters '98 - The Slugfest", "1998", "SNK", "2"),
        ("sfiii3nr1", "Street Fighter III 3rd Strike: Fight for the Future", "1999", "Capcom", "2"),
        ("garou", "Garou - Mark of the Wolves (NGM-2530)", "1999", "SNK", "2"),
        ("samsho2", "Samurai Shodown II / Shin Samurai Spirits", "1994", "SNK", "2"),
        ("xmvsf", "X-Men Vs. Street Fighter (Euro 961004)", "1996", "Capcom", "2"),
        ("3countb", "3 Count Bout / Fire Suplex (NGM-043)", "1993", "SNK", "2"),
        ("aof", "Art of Fighting / Ryuuko no Ken", "1992", "SNK", "2"),
        ("1944", "1944: The Loop Master (USA 000620)", "2000", "Capcom", "2"),
        ("xmen", "X-Men (4 Players ver EAA)", "1992", "Konami", "4"),
    ],
    "naomi": [("mvsc2", "Marvel Vs. Capcom 2 New Age of Heroes", "2000", "Capcom", "2")],
    "atomiswave": [("kofnw", "The King of Fighters Neowave", "2004", "SNK Playmore", "2")],
    "retroarch/fbneo": [
        ("sf2ce", "Street Fighter II': Champion Edition (World 920513)", "1992", "Capcom", "2"),
        ("kof98", "The King of Fighters '98 - The Slugfest", "1998", "SNK", "2"),
    ],
}
SYSTEMS = [
    {"key": "mame", "name": "Arcade (MAME)", "exe": "/usr/local/bin/fliperos-kms-run", "args": "groovymame [name]"},
    {"key": "naomi", "name": "Sega Naomi", "exe": "/usr/local/bin/fliperos-kms-run", "args": "flycast [romfilename]"},
    {"key": "atomiswave", "name": "Sammy Atomiswave", "exe": "/usr/local/bin/fliperos-kms-run",
     "args": "flycast [romfilename]"},
    {"key": "retroarch/fbneo", "name": "FinalBurn Neo", "exe": "/usr/local/bin/fliperos-kms-run",
     "args": "retroarch -L fbneo"},
    {"key": "model2", "name": "Sega Model 2", "exe": "/usr/local/bin/fliperos-x11-run", "args": "fliperos-model2"},
]
COUNTS = {
    "mame:sf2ce": {"players": 8, "looking": 3}, "mame:kof98": {"players": 3, "looking": 1},
    "mame:xmen": {"players": 3, "looking": 0}, "mame:rbff2": {"players": 2, "looking": 1},
    "flycast:mvsc2": {"players": 4, "looking": 2},
}
ME = {"id": 99, "nick": "BIGBLUE", "tag": "x1y2"}
ROOM = [
    {"id": 1, "nick": "MANGO", "tag": "a7k2", "state": "looking", "conn": "cable", "rtt": 28},
    {"id": 2, "nick": "TAPIR", "tag": "k8z1", "state": "looking", "conn": "wifi", "rtt": 75},
    {"id": 3, "nick": "ZEBRA", "tag": "5vw0", "state": "looking", "conn": "cable", "rtt": 96},
    {"id": 4, "nick": "KIWI", "tag": "0f3d", "state": "playing", "conn": "wifi", "rtt": 64, "group": "m1",
     "kind": "match", "score": "2-1"},
    {"id": 5, "nick": "LYNX", "tag": "9q2m", "state": "playing", "conn": "cable", "rtt": 70, "group": "m1",
     "kind": "match", "score": "2-1"},
    {"id": 6, "nick": "OTTER", "tag": "b52c", "state": "party", "conn": "cable", "rtt": 40, "group": "p1",
     "kind": "party", "score": "2/4", "open": True, "host": True},
    {"id": 7, "nick": "GUAVA", "tag": "3mxp", "state": "download", "conn": "wifi", "rtt": 110, "group": "p1",
     "kind": "party", "score": "2/4", "open": True, "pct": 45},
    dict(ME, state="idle", conn="cable", rtt=31),
]


class FakeLibrary:
    def __init__(self, art):
        self.art = art
        self.systems = SYSTEMS

    def games(self, system):
        out = []
        for name, title, year, maker, players in GAMES.get(system["key"], []):
            out.append({"Name": name, "Title": title, "Year": year, "Manufacturer": maker, "Players": players,
                        "Category": "Fighter / Versus", "Control": "8-way Joystick", "Buttons": "6",
                        "_system": system})
        return out

    def media(self, game, kind):
        if not self.art:
            return None
        kind = {"snap": "snap", "box": "snap", "logo": "logo"}.get(kind)
        system = game["_system"]["key"].split("/")[-1]
        for sys_key in (system, "mame"):
            path = os.path.join(self.art, "%s_%s_%s.png" % (kind, sys_key, game["Name"]))
            if kind and os.path.isfile(path):
                return path
        return None

    def hidden(self):
        return set()

    def rom_files(self, game):
        return []

    def command(self, game):
        return ["fliperos-kms-run", "groovymame", game["Name"]]


class FakeOnline:
    """The session as feonline.Online shows it to the program."""

    def __init__(self, status="online"):
        self.state = {"status": status, "error": None, "me": dict(ME), "profile": None, "verified": None,
                      "counts": COUNTS, "rooms": {}, "rtt": 31}
        self.changed = threading.Event()
        self.sent = []

    def snapshot(self):
        return copy.deepcopy(self.state)

    def presence(self, **fields):
        self.sent.append(("presence", fields))

    def watch(self, game):
        self.sent.append(("watch", game))
        if game:
            self.state["rooms"][game] = ROOM

    def send(self, msg):
        self.sent.append(("send", msg))

    def take(self):
        out, self.inbox = getattr(self, "inbox", []), []
        return out

    def start(self):
        pass

    def stop(self):
        pass


LOCKSTEP = {"id": "netplay", "emulator": "groovymame", "min": 2, "fixed": False, "order": "master-first", "step": 3,
            "port": 55440, "netplay": True, "lockstep": True}


def fake_profile(system_key, name, players, local, sets=None):
    """The party profile of a MAME game (the real one needs GroovyMAME's lockstep binary)."""
    if system_key != "mame":
        return None
    n = int(players or 2)
    return dict(LOCKSTEP, title=name, systems=[system_key], sets=[name], max=n, players=n) if n >= 2 else None


class FakeLink:
    def __init__(self, lobby):
        self._lobby = lobby

    def lobby(self):
        return self._lobby

    def start_now(self):
        return False


class FakeParty:
    """What mmparty.OnlineParty shows the program: the tunnel's peers, the
    felink room, the stage and the copy of the game."""

    def __init__(self, addr, peers, lobby=None, stage="lobby", role="guest", host=None, profile_max=4,
                 progress=None, files=None, message=None):
        self.addr, self.peers, self.stage, self.role = addr, peers, stage, role
        self.host, self.message, self.progress, self.files = host, message, progress, files
        self.game = {"profile": {"max": profile_max}, "name": "x"}
        self.link = FakeLink(lobby) if lobby is not None else None
        self.left = False

    def state(self):
        return {"stage": self.stage, "role": self.role, "message": self.message,
                "tunnel": {"status": "up", "error": None, "addr": self.addr, "peers": self.peers},
                "lobby": self.link.lobby() if self.link else None, "progress": self.progress, "rtt": None}

    def tick(self, now=None):
        return None

    def handle(self, msg):
        pass

    def leave(self):
        self.left = True


def lobby_of(addrs, role="guest", plan=None, ready=False, left=None):
    return {"role": role, "members": [{"ip": a} for a in addrs], "plan": plan, "ready": ready, "fixed": False,
            "left": left}


def load_program():
    path = os.path.join(GUI, "fliperos-matchmaker")
    loader = importlib.machinery.SourceFileLoader("matchmaker_program", path)
    spec = importlib.util.spec_from_loader("matchmaker_program", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class Clock:
    """The program's clock, moved by hand (the GIF's frames)."""

    def __init__(self):
        self.t = 1000.0

    def monotonic(self):
        return self.t


def shots(out, art):
    os.environ["HOME"] = tempfile.mkdtemp()          # the program's matchmaker.json goes there
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    sys.path.insert(0, GUI)
    prog = load_program()
    import pygame
    os.makedirs(out, exist_ok=True)

    def make(check="ok", status="online", shot=True):
        online = FakeOnline(status)
        mm = prog.Matchmaker(types.SimpleNamespace(shot="x" if shot else None), library=FakeLibrary(art),
                             online=online, check=lambda: check, netplay_core=lambda k: k == "retroarch/fbneo",
                             nick="BIGBLUE")
        mm.fl.netplay_profile = fake_profile          # (the shots run once: the module stays patched)
        mm.fl.local_players = lambda *a: 1
        return mm, online

    def save(mm, name, now=None):
        mm.draw(now if now is not None else prog.time.monotonic())
        img = pygame.transform.scale(mm.back, (mm.back.get_width() * SCALE, mm.back.get_height() * SCALE))
        pygame.image.save(img, os.path.join(out, name + ".png"))
        print(name)

    def cursor_on(mm, test):
        mm.cursor = next(i for i, r in enumerate(mm.rows) if test(r))

    mm, online = make()
    mm.screen = "checking"
    save(mm, "01-checking")
    mm.screen = "home"
    mm.rebuild()
    cursor_on(mm, lambda r: r.get("id") == "mame:sf2ce" and r["kind"] == "online")
    save(mm, "02-home")
    cursor_on(mm, lambda r: r.get("id") == "mame:rbff2")
    save(mm, "03-home-not-on-this-cabinet")
    cursor_on(mm, lambda r: r.get("id") == "mame:samsho2")
    save(mm, "04-home-nobody")
    cursor_on(mm, lambda r: r.get("id") == "mame:sf2ce" and r["kind"] == "online")
    mm.accept()
    assert ("watch", "mame:sf2ce") in online.sent, online.sent
    mm.refresh()
    mm.card_tiles()
    assert [t["kind"] for t in mm.card["tiles"]] == ["join", "party", "lobby"], mm.card["tiles"]
    save(mm, "05a-card-join")
    mm.act("right")
    save(mm, "05b-card-online-party")
    mm.act("right")
    save(mm, "05c-card-lobby")
    mm.act("b1")
    assert mm.screen == "lobby" and mm.card is None
    cursor_on(mm, lambda r: r["kind"] == "player" and r["player"]["nick"] == "KIWI")
    save(mm, "05-lobby-playing")
    cursor_on(mm, lambda r: r["kind"] == "player" and r["player"]["nick"] == "GUAVA")
    save(mm, "06-lobby-downloading")
    cursor_on(mm, lambda r: r["kind"] == "player" and r["player"]["nick"] == "MANGO")
    save(mm, "07-lobby-looking")
    mm.act("b2")
    assert mm.screen == "home" and mm.rows[mm.cursor].get("id") == "mame:sf2ce"
    mm.switch_page(1)
    save(mm, "08-page-switch-ribbon")
    mm.pick_page(now=True)
    mm.ribbon_until = 0
    cursor_on(mm, lambda r: r.get("id") == "flycast:mvsc2" and r["kind"] == "online")
    save(mm, "09-home-flycast")
    for i, (check, status) in enumerate((("internet", "online"), ("server", "online"))):
        mm, _ = make(check)
        mm.offline_choice = i
        save(mm, "%02d-offline-%s" % (10 + i, check))
    mm, online = make()
    online.state["status"] = "refused"
    online.changed.set()
    mm.tick(prog.time.monotonic())
    save(mm, "12-offline-refused")
    mm, online = make()
    online.state["status"] = "offline"
    online.changed.set()
    mm.tick(prog.time.monotonic())
    save(mm, "13-home-reconnecting")
    party_shots(prog, make, save)
    switch_frames(prog, make, out)


XMEN_ROOM = [
    {"id": 4, "nick": "KIWI", "tag": "0f3d", "state": "party", "conn": "wifi", "rtt": 28, "group": "p7",
     "kind": "party", "score": "3/4", "open": True, "host": True},
    {"id": 5, "nick": "LYNX", "tag": "9q2m", "state": "party", "conn": "cable", "rtt": 64, "group": "p7",
     "kind": "party", "score": "3/4", "open": True},
    dict(ME, state="party", conn="cable", rtt=31, group="p7", kind="party", score="3/4", open=True),
]
XMEN_PEERS = [{"id": 4, "nick": "KIWI", "tag": "0f3d", "addr": "10.207.3.1", "path": "direct", "rtt": 28},
              {"id": 5, "nick": "LYNX", "tag": "9q2m", "addr": "10.207.3.2", "path": "direct", "rtt": 64}]


def party_shots(prog, make, save):
    """The online party: the room while the tunnel comes up, the room of a
    guest (the mockup 11), the host's START, the countdown, the copy of the
    game (12) and the warning when the relay cannot bring the ROM."""
    mm, online = make()
    mm.cat = mm.cat_pos = next(i for i, p in enumerate(mm.cats) if p["key"] == "mame")   # the earlier shots left FLYCAST
    mm.screen = "home"
    mm.rebuild()
    mm.cursor = next(i for i, r in enumerate(mm.rows) if r.get("id") == "mame:xmen" and r["kind"] == "online")
    row = mm.rows[mm.cursor]
    mm.accept()
    mm.card["sel"] = next(i for i, t in enumerate(mm.card_tiles()) if t["kind"] == "party")
    mm.act("b1")
    assert mm.screen == "room" and mm.pending["op"] == "open", mm.screen
    assert ("send", {"t": "party", "op": "open", "game": "mame:xmen", "emu": "mame", "max": 4}) in online.sent
    save(mm, "14-room-connecting")
    online.state["rooms"]["mame:xmen"] = XMEN_ROOM
    mm.refresh()
    mm.pending = None
    mm.party = FakeParty("10.207.3.3", XMEN_PEERS, lobby_of(["10.207.3.1", "10.207.3.2", "10.207.3.3"]),
                         host={"id": 4, "nick": "KIWI", "tag": "0f3d", "addr": "10.207.3.1"})
    mm.party_row = row
    mm.rows = mm.room_view()["rows"]
    mm.cursor = next(i for i, r in enumerate(mm.rows) if r.get("you"))
    save(mm, "15-room-guest")
    host_peers = [dict(p, addr="10.207.3.%d" % (i + 2)) for i, p in enumerate(XMEN_PEERS)]
    mm.party = FakeParty("10.207.3.1", host_peers, lobby_of(["10.207.3.1", "10.207.3.2", "10.207.3.3"],
                                                              role="host", ready=True), role="host")
    mm.rows = mm.room_view()["rows"]
    mm.cursor = 1
    save(mm, "16-room-host-start")
    mm.party.link._lobby = lobby_of(["10.207.3.1", "10.207.3.2", "10.207.3.3"], role="host", ready=True,
                                    plan={"n": 3}, left=2.4)
    save(mm, "17-room-starting")
    kof = next(r for r in mm.md.home_rows(mm.page(), mm.games_of(mm.page()), {}, True) if r.get("id") == "mame:kof98")
    mm.party_row = dict(kof)
    online.state["rooms"]["mame:kof98"] = [{"id": 1, "nick": "MANGO", "tag": "a7k2", "conn": "cable"}]
    mm.refresh()
    mm.party = FakeParty("10.207.4.2", [{"id": 1, "nick": "MANGO", "tag": "a7k2", "addr": "10.207.4.1",
                                         "path": "direct", "rtt": 30}], stage="fetch",
                         host={"id": 1, "nick": "MANGO", "tag": "a7k2", "addr": "10.207.4.1"},
                         progress=(5_400_000, 12_000_000), files=["roms/mame/kof98.zip", "roms/mame/neogeo.zip"])
    mm.screen = "transfer"
    mm.speed = (0.0, 5_400_000, 1_200_000)
    save(mm, "18-transfer")
    mm.party.stage, mm.party.message = "failed", "NEEDS THE ROM (NOT THROUGH THE RELAY)"
    mm.party_back = ("home", ("online", "mame:kof98"))
    mm.screen = "room"
    mm.party_tick(prog.time.monotonic())
    assert mm.screen == "home" and mm.party is None
    save(mm, "19-needs-the-rom")


def switch_frames(prog, make, out):
    """The page switch as on the cabinet: right on the GAME LIST strip, the
    stop (PICK_WAIT), the strip fading and the double door, at 30 fps."""
    import pygame
    clock = Clock()
    real_time = prog.time
    prog.time = clock
    try:
        prog.CONFIG = os.path.join(tempfile.mkdtemp(), "matchmaker.json")     # opens on GROOVYMAME
        mm, _ = make(shot=False)
        mm.worker.join()
        mm.tick(clock.t)                     # the check is over: the home
        mm.cursor = next(i for i, r in enumerate(mm.rows) if r.get("id") == "mame:sf2ce")
        frames = os.path.join(out, "switch-frames")
        os.makedirs(frames, exist_ok=True)
        n = 0

        def frame():
            nonlocal n
            mm.tick(clock.t)
            mm.draw(clock.t)
            img = pygame.transform.scale(mm.back, (mm.back.get_width() * SCALE, mm.back.get_height() * SCALE))
            pygame.image.save(img, os.path.join(frames, "%03d.png" % n))
            n += 1
            clock.t += STEP
        for _ in range(10):
            frame()
        mm.act("right")
        total = prog.PICK_WAIT + prog.RIBBON_HOLD + prog.RIBBON_FADE + 0.85 + 0.3
        for _ in range(round(total / STEP)):
            frame()
        print("switch-frames:", n)
    finally:
        prog.time = real_time


def make_gif(out):
    from PIL import Image
    frames = os.path.join(out, "switch-frames")
    names = sorted(f for f in os.listdir(frames) if f.endswith(".png"))
    images = [Image.open(os.path.join(frames, f)).convert("RGB") for f in names]
    gif = os.path.join(out, "14-page-switch.gif")
    images[0].save(gif, save_all=True, append_images=images[1:], duration=round(STEP * 1000), loop=0,
                   optimize=False)
    # A sheet of every third frame, 6 across, at 1x.
    pick = images[::3]
    w, h = images[0].width // SCALE, images[0].height // SCALE
    cols = 6
    sheet = Image.new("RGB", (cols * w, ((len(pick) + cols - 1) // cols) * h))
    for i, im in enumerate(pick):
        sheet.paste(im.resize((w, h), Image.NEAREST), ((i % cols) * w, (i // cols) * h))
    sheet.save(os.path.join(out, "14-page-switch-frames.png"))
    print(gif, len(images), "frames")


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--gif":
        make_gif(sys.argv[2])
        return 0
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    shots(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
