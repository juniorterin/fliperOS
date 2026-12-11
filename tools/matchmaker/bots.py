#!/usr/bin/env python3
"""Make-believe players for the Matchmaker's usability test: cabinets that
are only a connection (feonline.Online, the cabinet's own client) to a
Matchmaker server, each following a script. With a local server (below) and
the cabinet's Matchmaker pointed at it (FLIPEROS_MATCHMAKER_URL), every
situation can be played by hand: rooms with people, open parties, knocks,
duel cards, fist bumps, players leaving halfway.

    python3 bots.py --server 8080 [HOST]       # a local server only (needs websockets; HOST 127.0.0.1)
    python3 bots.py ws://127.0.0.1:8080/ws SCRIPT

SCRIPT: one step per line, "SECONDS NICK ACTION ARGS..." (SECONDS from the
start; # comments):
    0  KIWI connect                         online (the same identity for the nick)
    1  KIWI presence idle mame:sf2ce mame   in a game's room (state game emu)
    1  KIWI presence looking mame:sf2ce mame
    2  KIWI open mame:sf2ce mame 4 [approve] [ft=5]   a party of its own
    2  KIWI favourites mame:sf2ce=5 mame:kof98=0      duel cards (game=FT)
    3  KIWI join NICK mame:sf2ce            knock on NICK's party in that game
    3  KIWI answer yes|no|none              the host answers each knock (none: never)
    3  KIWI fist NICK|ID mame:sf2ce         a fist bump to NICK, or to the player ID (a duel)
    3  KIWI invite NICK                     the host calls NICK (playing alone) to JOIN
    3  KIWI accept                          take the last invitation
    3  KIWI rematch                         after a duel: again
    4  KIWI play                            presence "playing" (the party's game opened)
    5  KIWI leave                           out of the party
    6  KIWI profile 4 mame:sf2ce            the duel card of player 4 (its record), as the lobby's PROFILE
    6  KIWI quit                            offline
A bot can also take part in the party for real (it needs root for the tunnel:
run each bot in its own network namespace, "ip netns exec"):
    1  KIWI real mame 88games 4             the party's game (system key, set, players):
                                            the tunnel (wg-fliperos), the felink room, the plan
    1  KIWI real mame 88games 4 nohave      a guest without the game: it copies the files from the host
    1  KIWI real mame 88games 4 files=roms/mame/88games.zip   the files a host serves (from its home,
                                            /tmp/bothome/NICK)
    5  KIWI start                           the host's START (the plan, the countdown)
    5  KIWI playtime 30                     how long its "game" lasts after the launch
    5  KIWI crash                           the process dies on the spot (kill -9)
BOT_PUBLIC=IP: the public address the bots say they have (they have no
internet), the same as the cabinet's, so the tunnels try the LAN address first.
BOT_RUN=PROGRAM: the party's game for real. At the launch the bot runs
PROGRAM with the game's command (felink's, for the base "EMULATOR SET": the
profile's emulator) and BOT_NICK, BOT_NUMBER, BOT_FT, BOT_HOME in the
environment; PROGRAM's last line, JSON {"fights", "check", "build", "quit"},
is the duel's report the bot sends (a duel: a party with a FT). It is stopped
(SIGTERM) when the party ends. A fist bump to a bot that answers "yes" is
given back (the duel starts), and so is a rematch.
Lines added to SCRIPT afterwards run as they come (their SECONDS: a wait
first), to play a situation live. Every message a bot gets is printed ("<NICK msg"), with what it does (">NICK").
"""
import hashlib
import json
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "fliperos-setup", "gui"))
T0 = time.monotonic()


def say(*a):
    print("[%6.1f]" % (time.monotonic() - T0), *a, flush=True)


def serve(port, host="127.0.0.1"):
    """The real server (server/matchmaker), in memory, without the update levels."""
    import asyncio
    sys.path.insert(0, os.path.join(REPO, "server", "matchmaker"))
    from matchmaker import app

    async def main():
        ready = asyncio.get_running_loop().create_future()
        task = asyncio.create_task(app.run(host, port, ":memory:", ready))
        await ready
        say("server ready on", port)
        await task
    asyncio.run(main())


class Bot:
    def __init__(self, nick, url):
        import feonline
        self.nick = nick
        # The same identity for the same nick on every run (the server lets only
        # SIGNUPS_PER_HOUR new ones come from one address).
        secret = hashlib.sha256(("fliperos-bot:" + nick).encode()).hexdigest()
        self.online = feonline.Online(nick, url=url, secret=secret)
        self.answer = "yes"
        self.knocks = []                  # the knocks not answered yet (answer none)
        self.invited = None
        self.party = None
        self.game = None
        self.real = None                  # (system key, set, players): the party for real
        self.op = None                    # the mmparty.OnlineParty of the real party
        self.playtime = 30.0
        threading.Thread(target=self.listen, daemon=True).start()

    def listen(self):
        while True:
            self.online.changed.wait(0.5)
            self.online.changed.clear()
            for msg in self.online.take():
                text = json.dumps(msg)
                say("<%s" % self.nick, text if msg.get("t") == "profile-of" else text[:300])
                self.react(msg)

    def react(self, msg):
        t, op = msg.get("t"), msg.get("op")
        if self.op is not None and t in ("party", "signal", "turn", "session"):
            self.op.handle(msg)
        if t == "party" and op in ("opened", "joined"):
            self.party = msg.get("party")
            self.online.presence(state="party", game=self.game, pct=None)
            if self.real and msg.get("addr"):
                self.real_party(msg)
            self.last_party = self.party
        elif t == "party" and op == "knock" and self.answer in ("yes", "no"):
            who = msg.get("who") or {}
            time.sleep(1.5)                       # (a person takes a moment)
            self.send({"t": "party", "op": "answer", "who": who.get("id"), "ok": self.answer == "yes"})
        elif t == "party" and op == "knock":
            self.knocks.append((msg.get("who") or {}).get("id"))
        elif t == "party" and op == "knock-gone":
            self.knocks = [k for k in self.knocks if k != msg.get("who")]
        elif t == "party" and op == "closed":
            self.party = None
        elif t == "party" and op in ("invited", "invite", "favourite") and msg.get("party"):
            self.invited = msg.get("party")
        elif t == "duel" and op == "start":
            self.game = msg.get("game") or self.game
        elif t == "duel" and op == "rematch" and self.answer == "yes" and msg.get("party"):
            time.sleep(1.0)                       # the other one wants a rematch: yes
            self.send({"t": "duel", "op": "rematch", "party": msg["party"]})
        elif t == "duel" and op == "fist" and self.answer == "yes" and (msg.get("from") or {}).get("id"):
            time.sleep(1.0)
            self.send({"t": "duel", "op": "fist", "to": msg["from"]["id"], "game": msg.get("game")})

    def send(self, msg):
        say(">%s" % self.nick, json.dumps(msg))
        self.online.send(msg)

    # -- the party for real: what the Matchmaker does with an OnlineParty
    def real_party(self, msg):
        import felink
        import fenat
        import fetunnel
        import mmparty
        system, name, players = self.real
        prof = felink.netplay_profile(system, name, players, mmparty.ONLINE_PLAYERS)
        if not prof:
            say("!%s" % self.nick, "no online profile for", system, name)
            return
        ft = msg.get("ft") if isinstance(msg.get("ft"), int) else None
        if ft is not None:
            prof = dict(prof, max=2, players=2)          # a duel: two (the Matchmaker's start_duel)
        home = os.path.join("/tmp", "bothome", self.nick)
        os.makedirs(home, exist_ok=True)
        game = {"system": system, "name": name, "profile": dict(prof), "files": getattr(self, "real_files", []),
                "rom": None, "have": getattr(self, "real_have", True), "ft": ft}
        helper = fetunnel.Helper([sys.executable, "-I", os.path.join(REPO, "config", "fliperos-online-tunnel")])
        public = os.environ.get("BOT_PUBLIC")

        def tunnel(addr):
            return fetunnel.Tunnel(addr, self.online.send, helper=helper,
                                   stun=(lambda port: (public, port)) if public else fenat.public_port)
        if self.op is not None:
            self.op.leave()
        self.op = mmparty.OnlineParty(self.online, msg, game, home, self.nick, tunnel_factory=tunnel)
        self.op.start()
        threading.Thread(target=self.real_loop, args=(self.op,), daemon=True).start()

    def real_game(self, p):
        """BOT_RUN with the game's command; a duel's report from its last line."""
        import signal
        import subprocess
        emulator = p.game["profile"].get("emulator") or "groovymame"
        argv = p.command([emulator, p.game["name"]])
        env = dict(os.environ, BOT_NICK=self.nick, BOT_NUMBER=str(p.link.number),
                   BOT_FT=str(p.game.get("ft") or ""), BOT_HOME=p.home)
        say("~%s" % self.nick, "RUN", " ".join(argv)[:300])
        proc = subprocess.Popen([os.environ["BOT_RUN"]] + argv, env=env, stdout=subprocess.PIPE, text=True,
                                start_new_session=True)
        out = []
        threading.Thread(target=lambda: out.extend(proc.stdout), daemon=True).start()
        while proc.poll() is None:
            if p.stage in ("closed", "failed"):
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(20)
                break
            time.sleep(0.3)
        time.sleep(0.5)
        report = None
        for line in reversed(out):
            try:
                report = json.loads(line)
                break
            except ValueError:
                continue
        say("~%s" % self.nick, "game report", json.dumps(report)[:300])
        if report is not None and p.game.get("ft") is not None:
            self.send({"t": "duel", "op": "result", "party": p.party_id, "fights": report.get("fights") or [],
                       "check": report.get("check") or [], "build": report.get("build"),
                       "quit": report.get("quit")})

    def real_loop(self, p):
        last = None
        while self.op is p:
            got = p.tick()
            st = p.state()
            lob = st["lobby"] or {}
            now = (st["stage"], st["tunnel"]["status"], len(lob.get("members") or []), bool(lob.get("plan")),
                   st["message"], tuple((x["nick"], x["path"]) for x in st["tunnel"]["peers"]))
            if now != last:
                say("~%s" % self.nick, "stage=%s tunnel=%s room=%d plan=%s msg=%s peers=%s" % now)
                if st["stage"] == "lobby" and p.files:
                    say("~%s" % self.nick, "copied", st["progress"], p.files)
                last = now
            if got == "launch":
                say("~%s" % self.nick, "LAUNCH as player", p.link.number, "delay", (p.link.plan or {}).get("delays"))
                self.online.presence(state="playing", pct=None)
                if os.environ.get("BOT_RUN"):
                    self.real_game(p)
                else:
                    end = time.monotonic() + self.playtime
                    while time.monotonic() < end and p.stage not in ("closed", "failed"):
                        time.sleep(0.2)
                say("~%s" % self.nick, "the game closed", p.stage, p.message)
                p.leave()
                self.op = None
                self.party = None
                self.online.presence(state="idle", pct=None)
                return
            if st["stage"] in ("closed", "failed"):
                p.leave()
                if self.op is p:
                    self.op = None
                return
            time.sleep(0.1)

    def player(self, nick, game=None):
        """A player by nick, from the rooms this bot sees (it watches the game)."""
        rooms = self.online.snapshot()["rooms"]
        for g, people in rooms.items():
            if game and g != game:
                continue
            for p in people:
                if p.get("nick", "").upper() == nick.upper():
                    return p
        return None

    def wait_player(self, nick, game, seconds=8):
        self.online.watch(game)
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            p = self.player(nick, game)
            if p:
                return p
            time.sleep(0.2)
        say("!%s" % self.nick, "no %s in the room of %s" % (nick, game))
        return None

    def do(self, action, args):
        o = self.online
        if action == "connect":
            o.start()
            end = time.monotonic() + 10
            while o.snapshot()["status"] != "online" and time.monotonic() < end:
                time.sleep(0.1)
            say("=%s" % self.nick, o.snapshot()["status"], o.snapshot()["me"])
        elif action == "presence":
            state, game, emu = (args + [None, None, None])[:3]
            self.game = game
            o.presence(state=state, game=game, emu=emu, show=True)
        elif action == "open":
            game, emu, n = args[0], args[1], int(args[2])
            self.game = game
            msg = {"t": "party", "op": "open", "game": game, "emu": emu, "max": n, "approve": "approve" in args}
            for a in args[3:]:
                if a.startswith("ft="):
                    msg["ft"] = int(a[3:])
            o.presence(state="party", game=game, emu=emu, show=True)
            self.send(msg)
        elif action == "favourites":
            games, duels = [], {}
            for a in args:
                g, _, ft = a.partition("=")
                games.append(g)
                if ft:
                    duels[g] = int(ft)
            o.favourites(games, duels)
        elif action == "join":
            p = self.wait_player(args[0], args[1])
            if p and p.get("group"):
                self.game = args[1]
                self.send({"t": "party", "op": "join", "party": p["group"]})
            elif p:
                say("!%s" % self.nick, "%s has no party" % args[0])
        elif action == "answer":
            # yes/no: the knocks from now on, and the ones waiting (none: never answer)
            self.answer = args[0]
            if self.answer in ("yes", "no"):
                for who in self.knocks:
                    self.send({"t": "party", "op": "answer", "who": who, "ok": self.answer == "yes"})
                self.knocks = []
        elif action == "fist":
            # NICK (in the game's room) or the player's id (a card, outside the room)
            p = {"id": int(args[0])} if args[0].isdigit() else self.wait_player(args[0], args[1])
            if p:
                self.send({"t": "duel", "op": "fist", "to": p["id"], "game": args[1]})
        elif action == "invite":
            p = self.wait_player(args[0], self.game)
            if p:
                self.send({"t": "party", "op": "invite", "to": p["id"]})
        elif action == "accept":
            if self.invited:
                self.send({"t": "party", "op": "accept", "party": self.invited})
        elif action == "rematch":
            party = self.party or getattr(self, "last_party", None)     # (after the game: the duel's party)
            if party:
                self.send({"t": "duel", "op": "rematch", "party": party})
        elif action == "play":
            o.presence(state="playing", pct=None)
        elif action == "real":
            self.real = (args[0], args[1], int(args[2]) if len(args) > 2 else 2)
            self.real_have = "nohave" not in args
            self.real_files = next((a[6:].split(",") for a in args if a.startswith("files=")), [])
        elif action == "start":
            if self.op is not None and self.op.link is not None:
                end = time.monotonic() + 8           # (the host waits the tunnel's ping, RTT_WAIT)
                while not self.op.link.start_now() and time.monotonic() < end:
                    time.sleep(0.3)
                say("=%s" % self.nick, "plan", bool(self.op.link.plan))
        elif action == "playtime":
            self.playtime = float(args[0])
        elif action == "crash":
            say("!%s" % self.nick, "crash")
            os._exit(9)
        elif action == "leave" and self.op is not None:
            p, self.op = self.op, None
            p.leave()
            self.party = None
            o.presence(state="idle", pct=None)
        elif action == "leave":
            self.send({"t": "party", "op": "leave"})
            self.party = None
            o.presence(state="idle", pct=None)
        elif action == "profile":
            self.send({"t": "profile-of", "id": int(args[0]), "game": args[1] if len(args) > 1 else None})
        elif action == "quit":
            o.stop()
        else:
            say("!%s" % self.nick, "unknown action", action)


def parse(line):
    line = line.split("#", 1)[0].split()
    return (float(line[0]), line[1].upper(), line[2], line[3:]) if len(line) >= 3 else None


def run(url, script):
    bots = {}

    def step(nick, action, args):
        bot = bots.get(nick)
        if bot is None:
            bot = bots[nick] = Bot(nick, url)
        say("*%s" % nick, action, " ".join(args))
        try:
            bot.do(action, args)
        except Exception as e:
            say("!%s" % nick, "%s: %s" % (type(e).__name__, e))

    f = open(script, encoding="utf-8")
    steps = sorted(filter(None, (parse(line) for line in f)), key=lambda s: s[0])
    for at, nick, action, args in steps:
        delay = at - (time.monotonic() - T0)
        if delay > 0:
            time.sleep(delay)
        step(nick, action, args)
    say("script done: lines added to the script now run as they come (SECONDS: a wait first)")
    while True:                          # the bots stay until Ctrl+C (or the kill)
        line = f.readline()
        if not line:
            time.sleep(0.3)
            continue
        s = parse(line)
        if s:
            time.sleep(max(0.0, s[0]))
            step(*s[1:])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--server"]:
        serve(int(sys.argv[2]) if len(sys.argv) > 2 else 8080, *sys.argv[3:4])
    elif len(sys.argv) == 3:
        run(sys.argv[1], sys.argv[2])
    else:
        print(__doc__)
        sys.exit(2)
