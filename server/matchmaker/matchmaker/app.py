"""The FliperOS Matchmaker server: identity, presence, the counts per game
and the room of a game (phase 1), the online parties and the relay's
credentials (phase 2), over a WebSocket.

It runs on Coolify, behind the Cloudflare Tunnel of the server (the tunnel
passes WebSockets; the server opens no UDP port: STUN and the relay are
Cloudflare's).

    GET /health   -> 200 "ok"
    GET /pubkey   -> the public key the profiles are signed with ({"kid", "alg", "public"})
    GET /ledger   -> the head of the ledger of matches ({"n", "hash", "sig", "kid"}; ledger.py)
    GET /ws       -> the WebSocket (one JSON object per message)

On ADMIN_PORT (8081) the admin area answers (adminweb.py, behind Cloudflare
Access: access.py).

Client to server:
    {"t": "hello", "v": 1, "secret": "<64 hex>", "nick": "MANGO", "conn": "cable", "hw": ["<64 hex>", ...]}
                          (hw: the sha256 of each network card's own address, at most 4; the server
                           keeps only an HMAC of each: a ban holds the machine too, FairPlay v3)
    {"t": "presence", "state": "looking", "game": "mame:sf2ce", "emu": "groovymame",
     "conn": "cable", "rtt": 28, "group": "m42", "kind": "match", "score": "2-1", "pct": null,
     "show": true, "radar": false}
                          (show: SHOW MY GAME; off, it is left out of the rooms and the counts.
                           radar: online from the frontend's radar, not the Matchmaker: playing a
                           game of its own it still gets the "favourite" notice)
    {"t": "watch", "game": "mame:sf2ce"}           (null: stop)
    {"t": "favourites", "games": ["mame:sf2ce", ...], "duels": {"mame:sf2ce": 7}}
                          (at most 200; sent again on every connection. duels: the favourites with a
                           versus scoreboard and the FT wanted in each, 0 free play or 3..15: while
                           the player is free, each is a duel card of it, duels.py. "wide": true,
                           the frontend's sonar: with few online it also hears of parties outside
                           its favourites, with a "scope", parties.fans)
    {"t": "cards", "page": "mame"}                 (the duel cards of the page's games)
    {"t": "duel", "op": "fist", "to": 9, "game": "mame:sf2ce"}   (a fist bump; two that meet are a duel)
    {"t": "duel", "op": "result", "party": "p2a", "fights": [1, 2, 1], "build": "<sha256>",
     "check": [[1200, "9f3a..."], ...], "quit": "me" | "them" | null, "after": 3.2, "beat": 2}
                          (build: what played; check: the lockstep's [frame, sum]; quit: who closed
                           the game, this cabinet or the other, when it knows: one who leaves a
                           FT halfway loses it, results.py; after: seconds since the game closed;
                           beat: how often it spoke to the server in the game, its silences then
                           tell whose connection fell. Sent again until the answer comes)
                          (after a duel's game: the side that won each fight; results.py counts what
                           both cabinets say alike)
    {"t": "duel", "op": "rematch", "party": "p2a"}  (the duel again; both asked: the sides swapped)
    {"t": "netstats", "game": "mame:sf2ce", "net": {"frames", "waits", "waited_ms", "worst_ms", "hitches",
     "rtt_med", "rtt_max", "delay", "mode", "resends", "rollbacks", "resim", "deepest"},
     "paths": [["direct", "stun", 41.5]], "delay": 2, "rollback": false, "conn": "cable"}
                          (after a party game: how the network went, from the lockstep's log
                           and the tunnel; kept NETSTATS_DAYS for the admin, nothing answers.
                           "log": the key of the game's whole log, sent as netlog parts)
    {"t": "netlog", "key": "9f3a...", "n": 0, "of": 3, "game": "mame:sf2ce", "data": "<base64 of xz>"}
                          (the game's whole lockstep log, in parts; after the last, "kept" comes
                           back; kept netlogs.KEEP_DAYS for the admin, netlogs.py)
    {"t": "report", "who": 9, "reason": "cheat" | "quit" | "name"}
                          (FairPlay v2: one it played a duel with lately; the admin reads them, admin.py)
    {"t": "ping", "n": 1}
    {"t": "party", "op": "open", "game": "mame:sf2ce", "emu": "groovymame", "max": 4, "approve": false,
     "ft": 5}                      (approve: the host lets each one in; its AUTO-ACCEPT off. ft: a duel,
                                    first to 3..15 or 0 free play, a versus of two; "ft" goes in "opened",
                                    "joined", the players' presence and the "favourite" notice)
    {"t": "party", "op": "join", "party": "p2a"}
    {"t": "party", "op": "answer", "who": 9, "ok": true}   (the host, to one that knocks)
    {"t": "party", "op": "approve", "on": true}           (the host turns approve on or off)
    {"t": "party", "op": "leave"}
    {"t": "party", "op": "lock", "open": false}  (the host: no more cabinets)
    {"t": "party", "op": "invite", "to": 9}       (the host calls one playing alone in its game: JOIN;
                                                   answers "invited", or "invite-failed" with a code)
    {"t": "party", "op": "accept", "party": "p2a"}  (the one called held START: its host hears "accepted")
    {"t": "signal", "to": 7, "data": {...}}        (to another cabinet of the party)
    {"t": "probe", "to": 7, "data": {"c": {"lan", "stun"}, "k", "r"}}   (the ping between two cabinets: feping.py)
    {"t": "turn"}                                  (relay credentials, in a party)
    {"t": "turn", "op": "used", "username": "...", "bytes": 123456}
Server to client:
    {"t": "welcome", "id": 7, "nick": "MANGO", "tag": "a7k2"}
    {"t": "profile", "profile": {"kid", "payload", "sig"}}   (right after welcome, and on {"t": "profile"})
    {"t": "history", "games": ["mame:sf2ce", ...]}   (its last 50 different games online, the newest first:
                                                      after the profile, and again when it starts one)
    {"t": "error", "code": "banned" | "nick" | "secret" | "signups" | "hello" | "version" | "update"}
                          (banned also brings "until": when it ends, epoch seconds, or null: for good;
                           a ban made while it is online closes its connection, then this.
                           update brings "need": the FliperOS update everyone online is at; the
                           hello's "level" is below it, or missing: levels.py)
    {"t": "update", "need": 141}  (a newer update became required while it is online: it stays
                                   connected; the Matchmaker updates in its menus, after a game)
    {"t": "counts", "games": {"mame:sf2ce": {"players": 5, "looking": 2}}}
    {"t": "results", "duels": [{"game", "p1": "MANGO", "p2": "KIWI", "score": [5, 3]}]}
                          (the last matches that counted, of everyone, the newest first: after
                           the history, and to everyone online when one more counts)
    {"t": "room", "game": "mame:sf2ce", "players": [...]}
    {"t": "pong", "n": 1}
    {"t": "party", "op": "opened", "party": "p2a", "addr": "10.207.0.1", "net": "10.207.0.0/24", ...}
    {"t": "party", "op": "joined", "party": "p2a", "addr": "10.207.0.2", ..., "host": {player, "addr"}, "members": [...]}
    {"t": "party", "op": "member", "party": "p2a", "peer": {player, "addr"}}  (to the others: a new one)
    {"t": "party", "op": "left", "party": "p2a", "id": 9}                     (to the others)
    {"t": "party", "op": "closed", "party": "p2a"}                           (the host left)
    {"t": "party", "op": "knock", "party": "p2a", "who": {player, "last_game", "since", "wins", "losses",
     "matches", "record_game"}}          (to the host: one asks to join; the record is of the party's game)
    {"t": "party", "op": "knock-gone", "party": "p2a", "who": 9}            (it stopped asking)
    {"t": "party", "op": "waiting", "party": "p2a", "host": {player}}        (to the one that knocks)
    {"t": "cards", "page": "mame", "players": [{player, "game", "ft", "record", "all", "history", "vs"}]}
    {"t": "profile-of", "id": 9, "card": {player, "game", "record", "all", "history", "vs"} | null}
                          (the answer to {"t": "profile-of", "id": 9, "game": "mame:sf2ce"}: the
                           lobby's PROFILE; null when it is not online)
    {"t": "duel", "op": "fist", "game": "mame:sf2ce", "ft": 7, "from": {card}}   (one calls you to a duel)
    {"t": "duel", "op": "sent", "to": 9, "game": "mame:sf2ce", "ft": 7}          (your fist bump went)
    {"t": "duel", "op": "fist-gone", "from": 9}                          (it went into a party or left)
    {"t": "duel", "op": "start", "game": "mame:sf2ce", "ft": 7, "p1": {player}, "p2": {player}}
                                   (the two fist bumps met: P1 gets "opened", P2 "joined"; the FT
                                    of the card the first fist bump went to)
    {"t": "duel", "op": "reported", "party": "p2a"}   (its report is in; the other's is still to come)
    {"t": "duel", "op": "result", "party": "p2a", "game", "ft", "p1": 7, "p2": 9,
     "matches": [{"winner": 7, "score": [5, 3]}], "agreed": 8, "fights": 8,
     "status": "counted" | "nothing" | "builds" | "desync" | "proof" | "cap" | "unknown", "forfeit": 9 | null}
                          (what counted; a new profile follows. forfeit: who left halfway and lost
                           the last match by that, which has "forfeit" too. proof: a lockstep duel
                           without the sums of both; unknown: no such duel on this server. A report
                           sent again gets the same result again)
    {"t": "duel", "op": "rematch", "party": "p2a", "from": {player}}   (the other one wants a rematch)
    {"t": "duel", "op": "rematch-sent", "party": "p2a"}
    {"t": "duel", "op": "error", "code": "gone" | "busy"}
    {"t": "report", "op": "sent" | "error", "code": "again" | "limit" | "stranger" | "bad"}
    {"t": "party", "op": "favourite", "party": "p2a", "game": "mame:sf2ce", "emu": "mame", "host": {player},
     "places": "1/4", "max": 4, "approve": false}   (a party opened in one of the player's favourites;
                                                     to a wide player also one outside them, with "scope":
                                                     "all" or "genre", parties.fans)
    {"t": "party", "op": "over", "party": "p2a"}   (that party's notice is over: the host left, it is full
                                                   or its game started; parties.over)
    {"t": "party", "op": "error", "code": "gone" | "full" | "closed" | "busy" | "nets" | "bad" | "declined"}
    {"t": "signal", "from": 7, "data": {...}}
    {"t": "probe", "from": 7, "data": {...}}
    {"t": "turn", "ice": {"urls", "username", "credential", "ttl"}}  or  {"t": "turn", "error": "off" | "cap" | ...}
"""
import asyncio
import contextlib
import json
import logging
import os
import time
import urllib.parse
import urllib.request
from http import HTTPStatus

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

from . import admin as admin_cli, adminweb, identity, profile, usage as usage_mod
from .access import Access
from .adminweb import Admin
from .hub import Hub, Player, clean_favourites, clean_presence, EMU, GAME
from .duels import Duels, clean_duels
from .ledger import GENESIS, Ledger
from .results import Results
from .parties import Parties, clean_signal
from .netlogs import Netlogs, clean_key as clean_log_key
from .levels import Levels, fetch as fetch_levels
from .turn import Turn, TurnError
from .store import HW_SIGNUPS, REPORT_REASONS, Store

LEDGER_GENESIS = GENESIS        # the ledger's head before any match (ledger.py chains the matches)

PROTOCOL = 1
HELLO_TIMEOUT = 10.0
SIGNUPS_PER_HOUR = 5          # new identities from one address
MAX_MESSAGE = 65536           # bytes of one message (a netlog part is the biggest)
RATE, BURST = 20.0, 40.0      # messages per second a connection may send
TICK = 0.5                    # how often counts and rooms go out
BAN_CHECK = 15.0              # how often the players online are checked against the bans (admin.py)
BANNED_CLOSE = 4003           # the close code of a connection whose cabinet was just banned
PROBE_MAX = 60                # ping probes one cabinet may send (to the ones on its screen)
PROBE_IN_MAX = 30             # ... and asks for its ping it may get (a thousand watching it: only these)
PROBE_WINDOW = 60.0           # ... in this many seconds
# The probes have a bucket of their own: a cabinet answering many of them
# never has its party's messages dropped by the RATE of the rest.
PROBE_RATE, PROBE_BURST = 5.0, 20.0
SAMPLE_EVERY = 60.0           # the online count goes to the admin's charts once a minute
NETSTATS_MAX = 20             # network summaries one cabinet may send ...
NETSTATS_WINDOW = 3600.0      # ... in this many seconds
NET_NUMBERS = ("frames", "waits", "waited_ms", "worst_ms", "hitches", "rtt_med", "rtt_max", "delay",
               "resends", "rollbacks", "resim", "deepest")
NET_PATHS = ("direct", "relay")
NET_VIAS = ("lan", "v6", "map", "stun", "race")       # race: o relay ganhou do direto lento (fetunnel)


def _number(v, most=1e9):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or not 0 <= v <= most:
        return None
    return round(v, 1) if isinstance(v, float) else v


def clean_netstats(msg):
    """What is kept of a cabinet's network summary (only known keys, numbers
    in range, short lists), or None when there is nothing in it."""
    out = {}
    net = msg.get("net")
    if isinstance(net, dict):
        clean = {k: _number(net.get(k)) for k in NET_NUMBERS}
        clean = {k: v for k, v in clean.items() if v is not None}
        if net.get("mode") in ("lockstep", "rollback"):
            clean["mode"] = net["mode"]
        if clean:
            out["net"] = clean
    paths = []
    for p in (msg.get("paths") if isinstance(msg.get("paths"), list) else [])[:8]:
        if isinstance(p, list) and len(p) == 3 and p[0] in NET_PATHS:
            paths.append([p[0], p[1] if p[1] in NET_VIAS else None, _number(p[2], 10000)])
    if paths:
        out["paths"] = paths
    delay = _number(msg.get("delay"), 60)
    if delay is not None:
        out["delay"] = delay
    if isinstance(msg.get("rollback"), bool):
        out["rollback"] = msg["rollback"]
    if msg.get("conn") in ("cable", "wifi"):
        out["conn"] = msg["conn"]
    if clean_log_key(msg.get("log")):
        out["log"] = msg["log"]
    return out if ("net" in out or "paths" in out) else None

log = logging.getLogger("matchmaker")


class Server:
    def __init__(self, db_path=":memory:", clock=time.monotonic, signer=None, turn=None, levels=None):
        self.store = Store(db_path)
        # (the update everyone online must be at: off unless given, main() turns it on)
        self.levels = levels or Levels(enabled=False)
        self.levels_reading = False
        self.hub = Hub()
        # (the party ids from the clock: never one of a duel kept from before a restart)
        self.parties = Parties(self.hub, card=self.card, start=int(time.time()) << 8)
        self.turn = turn or Turn.from_env(self.store, os.environ)
        self.clock = clock
        self.duels = Duels(self.hub, self.parties, clock, self.duel_card)
        self.signer = signer or profile.Signer.from_env()
        if self.signer.ephemeral:
            log.warning("MATCHMAKER_SIGNING_KEY not set: profiles signed with a throwaway key")
        self.hw_key = self.signer.derive("hw")      # the HMAC of the machines (identity.machine)
        self.ledger = Ledger(self.store, self.signer)
        self.results = Results(self.hub, self.parties, self.duels, self.store, clock, ledger=self.ledger,
                               after=lambda p: [(p, {"t": "profile", "profile": self.signed_profile(p.id)})],
                               wall=time.time)
        self.results_sent = self.store.recent_matches(1)[0]    # (flush: a new one goes to everyone)
        self.integrity = None           # the last daily check (check_integrity), for the admin's overview
        self.parties.events = self.party_event
        self.store.close_open_sessions()
        self.usage = usage_mod.Usage(self.store, self.signer.derive(usage_mod.MACHINE_LABEL))
        self.netlogs = Netlogs(self.store, None if db_path == ":memory:" else
                               os.path.join(os.path.dirname(os.path.abspath(db_path)), "netlogs"))
        self.telegram = (os.environ.get("TELEGRAM_BOT_TOKEN", ""), os.environ.get("TELEGRAM_CHAT") or "@fliperos15khz")

    async def telegram_snapshot(self):
        """The members of the FliperOS Telegram group, once a day (the admin's Community page)."""
        token, chat = self.telegram
        if not token:
            return
        url = "https://api.telegram.org/bot%s/getChatMemberCount?chat_id=%s" % (token, urllib.parse.quote(chat))

        def fetch():
            req = urllib.request.Request(url, headers={"User-Agent": "FliperOS-Matchmaker-Server/1"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read())
        try:
            answer = await asyncio.to_thread(fetch)
        except (OSError, ValueError):
            log.warning("telegram: the member count did not come")
            return
        if answer.get("ok") and isinstance(answer.get("result"), int):
            self.store.telegram_members(time.strftime("%Y-%m-%d", time.gmtime()), answer["result"])

    def party_event(self, kind, party):
        """The admin's log of the parties (store.party_log): opened, who came, closed."""
        if kind == "open":
            party.opened = time.time()
            party.log_id = self.store.party_opened(party.game, party.emu, party.ft, party.max, party.host.id)
        elif kind == "members" and getattr(party, "log_id", None):
            self.store.party_members(party.log_id, list(party.members))
        elif kind == "close" and getattr(party, "log_id", None):
            self.store.party_closed(party.log_id)

    def card(self, player, game=None):
        """What a host sees of one who knocks at its party: the player (NICK#tag,
        cable or Wi-Fi, ping), the last game it played, since when it is online
        and its record in THIS game (the party's: wins and losses elsewhere do
        not tell how it plays this one; from phase 3 on)."""
        out = player.public()
        last = self.store.last_played(player.id)
        row = self.store.row(player.id)
        _, record = self.store.record(player.id)
        here = record.get(game) or {} if game else {}
        wins, losses = here.get("w", 0), here.get("l", 0)
        out.update(last_game=last[0] if last else None, since=int(row["created"]) if row else None,
                   record_game=game, wins=wins, losses=losses, matches=wins + losses,
                   standing=self.store.standing(player.id))
        return out

    def profile_of(self, viewer, who, game):
        """The profile of one online (the PROFILE of the lobby's player menu):
        its duel card in that game (the record there and in all, its last games
        online, the score with the viewer); "card": null when it is gone."""
        target = self.hub.players.get(who) if isinstance(who, int) and not isinstance(who, bool) else None
        if target is None or not (isinstance(game, str) and GAME.match(game)):
            return {"t": "profile-of", "id": who, "card": None}
        return {"t": "profile-of", "id": who, "card": self.duel_card(target, game, viewer)}

    def duel_card(self, player, game, viewer=None):
        """A card of the duel (the Matchmaker's swipe): the player, the game it
        wants, its record in that game and in all, the last games it played
        online and the score of its duels with the viewer."""
        out = player.public()
        _, record = self.store.record(player.id)
        here = record.get(game) or {}
        w, l = here.get("w", 0), here.get("l", 0)
        aw = sum(r.get("w", 0) for r in record.values())
        al = sum(r.get("l", 0) for r in record.values())
        out.update(game=game, record={"matches": w + l, "wins": w, "losses": l},
                   all={"matches": aw + al, "wins": aw, "losses": al},
                   history=self.store.history(player.id)[:4],
                   vs=self.store.head_to_head(viewer.id, player.id) if viewer is not None else [0, 0],
                   standing=self.store.standing(player.id))
        return out

    def signed_profile(self, cab_id):
        version, record = self.store.record(cab_id)
        return self.signer.sign(profile.payload(self.store.row(cab_id), record, version, self.ledger.head()["hash"]))

    def client_country(self, ws):
        """CF-IPCountry of the connection (two letters), or None."""
        headers = ws.request.headers if ws.request else {}
        c = headers.get("CF-IPCountry") or ""
        return c if usage_mod.COUNTRY.match(c) and c not in ("XX", "T1") else None

    def client_ip(self, ws):
        headers = ws.request.headers if ws.request else {}
        return headers.get("CF-Connecting-IP") or (ws.remote_address or ("",))[0]

    async def send(self, ws, msg):
        try:
            await ws.send(json.dumps(msg, separators=(",", ":")))
        except ConnectionClosed:
            pass

    async def hello(self, ws):
        """The first message: who this cabinet is. The Player, or None (and an error sent)."""
        try:
            raw = await asyncio.wait_for(ws.recv(), HELLO_TIMEOUT)
            msg = json.loads(raw)
        except (asyncio.TimeoutError, ValueError, ConnectionClosed):
            await self.send(ws, {"t": "error", "code": "hello"})
            return None
        if not isinstance(msg, dict) or msg.get("t") != "hello":
            await self.send(ws, {"t": "error", "code": "hello"})
            return None
        if msg.get("v") != PROTOCOL:
            await self.send(ws, {"t": "error", "code": "version"})
            return None
        need = self.levels.refuse(msg.get("level"))
        if need is not None:
            await self.send(ws, {"t": "error", "code": "update", "need": need})
            return None
        try:
            khash = identity.key_hash(msg.get("secret"))
        except ValueError:
            await self.send(ws, {"t": "error", "code": "secret"})
            return None
        machines = [identity.machine(self.hw_key, hw) for hw in identity.clean_hw(msg.get("hw"))]
        ban = self.store.banned(khash) or self.store.hw_banned(machines)     # (a new key on a banned machine too)
        if ban:
            await self.send(ws, {"t": "error", "code": "banned", "until": ban["until"]})
            return None
        row = self.store.find(khash)
        try:
            # (a nickname the admin forced is the one it plays with: what it says does not matter)
            nick = identity.clean_nick(msg.get("nick"), self.store.words()) if not (row and row["nick_lock"]) \
                else row["nick_lock"]
        except ValueError:
            await self.send(ws, {"t": "error", "code": "nick"})
            return None
        if row is None:
            ip = self.client_ip(ws)
            if self.store.signups_since(ip, 3600) >= SIGNUPS_PER_HOUR or self.store.hw_signups(machines) >= HW_SIGNUPS:
                await self.send(ws, {"t": "error", "code": "signups"})
                return None
            cab_id, nick, tag = self.store.register(khash, nick, ip)
        else:
            cab_id = row["id"]
            nick, tag = self.store.seen(cab_id, nick)
        self.store.hw_seen(cab_id, machines)
        self.store.set_country(cab_id, self.client_country(ws))

        async def send(m, ws=ws):
            await self.send(ws, m)
        player = Player(cab_id, nick, tag, send)
        player.key_hash = khash
        player.machines = machines
        player.ws = ws
        level = msg.get("level")
        player.level = level if isinstance(level, int) and not isinstance(level, bool) else None
        player.told_update = None
        if msg.get("conn") in ("cable", "wifi"):
            player.info["conn"] = msg["conn"]
        await self.send(ws, {"t": "welcome", "id": cab_id, "nick": nick, "tag": tag})
        await self.send(ws, {"t": "profile", "profile": self.signed_profile(cab_id)})
        await self.send(ws, {"t": "history", "games": self.store.history(cab_id)})
        await self.send(ws, self.results_msg()[1])
        return player

    async def handler(self, ws):
        player = await self.hello(ws)
        if player is None:
            return
        old = self.hub.players.get(player.id)
        if old is not None:
            await self.notify(self.parties.leave(old))   # the same cabinet again: its old party is over
        self.hub.join(player)
        player.since = time.time()
        session = self.store.session_start(player.id, player.info["conn"])
        tokens, last = BURST, self.clock()
        ptokens = PROBE_BURST
        try:
            async for raw in ws:
                self.results.heard(player.id)      # (in a duel's game: a long pause before this is a silence)
                now = self.clock()
                tokens = min(BURST, tokens + (now - last) * RATE)
                ptokens = min(PROBE_BURST, ptokens + (now - last) * PROBE_RATE)
                last = now
                if tokens < 1 and ptokens < 1:
                    continue                      # too fast: dropped
                try:
                    msg = json.loads(raw)
                except ValueError:
                    tokens -= 1
                    continue
                kind = msg.get("t") if isinstance(msg, dict) else None
                if kind == "probe":
                    if ptokens < 1:
                        continue                  # too many pings: dropped (the party's messages are not)
                    ptokens -= 1
                else:
                    if tokens < 1:
                        continue                  # too fast: dropped
                    tokens -= 1
                if not isinstance(msg, dict):
                    continue
                if kind == "presence":
                    fields = clean_presence(msg)
                    if self.parties.party_of(player):
                        fields.pop("game", None)          # in a party, the party's game
                        fields.pop("emu", None)
                    playing = fields.get("state") == "playing" and player.info["state"] != "playing"
                    self.hub.update(player, fields)
                    if playing and self.parties.party_of(player) is not None:
                        self.results.track(self.parties.party_of(player))   # a duel's game: its result counts
                        log_id = getattr(self.parties.party_of(player), "log_id", None)
                        if log_id:
                            self.store.party_played(log_id)
                    if playing and player.info["game"]:
                        self.store.played(player.id, player.info["game"])    # its last game (the card)
                        await player.send({"t": "history", "games": self.store.history(player.id)})
                elif kind == "profile-of":
                    await player.send(self.profile_of(player, msg.get("id"), msg.get("game")))
                elif kind == "cards":
                    page = msg.get("page")
                    await player.send({"t": "cards", "page": page, "players": self.duels.cards(player, page)})
                elif kind == "duel":
                    if msg.get("op") == "fist":
                        await self.notify(self.duels.fist(player, msg.get("to"), msg.get("game")))
                    elif msg.get("op") == "result":
                        await self.notify(self.results.report(player, msg.get("party"), msg.get("fights"),
                                                              msg.get("check"), msg.get("build"), msg.get("quit"),
                                                              msg.get("after"), msg.get("beat")))
                    elif msg.get("op") == "rematch":
                        await self.notify(self.results.rematch(player, msg.get("party")))
                elif kind == "report":
                    await player.send(self.report(player, msg))
                elif kind == "party":
                    await self.party(player, msg)
                elif kind == "signal":
                    to = self.parties.may_signal(player, msg.get("to"))
                    data = clean_signal(msg.get("data"))
                    if to is not None and data is not None:
                        await to.send({"t": "signal", "from": player.id, "data": data})
                elif kind == "probe":
                    to = self.may_probe(player, msg.get("to"), answer=isinstance(msg.get("data"), dict)
                                        and bool(msg["data"].get("r")))
                    data = clean_signal(msg.get("data"))
                    if to is not None and data is not None:
                        await to.send({"t": "probe", "from": player.id, "data": data})
                elif kind == "turn":
                    await self.relay(player, msg)
                elif kind == "watch":
                    game = msg.get("game")
                    if game is None or (isinstance(game, str) and GAME.match(game)):
                        player.watching = game
                        if game:
                            await player.send({"t": "room", "game": game, "players": self.hub.room(game)})
                elif kind == "favourites":
                    player.favourites = clean_favourites(msg.get("games"))
                    player.duels = clean_duels(msg.get("duels"))     # its duel cards (the counts change)
                    player.wide = msg.get("wide") is True
                    self.hub.dirty_counts = True
                elif kind == "netstats":
                    self.netstats(player, msg)
                elif kind == "netlog":
                    answer = self.netlogs.part(player, msg)
                    if answer is not None:
                        await player.send(answer)
                elif kind == "profile":
                    await player.send({"t": "profile", "profile": self.signed_profile(player.id)})
                elif kind == "ping" and isinstance(msg.get("n"), int):
                    await player.send({"t": "pong", "n": msg["n"]})
        except ConnectionClosed:
            pass
        finally:
            self.store.session_end(session)
            if self.hub.players.get(player.id) is player:
                await self.notify(self.parties.leave(player) + self.duels.withdraw(player))
            self.hub.leave(player)

    def netstats(self, player, msg):
        """A party game's network summary goes to the store (the admin's
        netstats), at most NETSTATS_MAX in NETSTATS_WINDOW s per cabinet; the
        game must look like a game id."""
        now = time.monotonic()
        sent = [t for t in getattr(player, "netstats_sent", []) if now - t < NETSTATS_WINDOW]
        data = clean_netstats(msg)
        if data is None or len(sent) >= NETSTATS_MAX:
            return
        player.netstats_sent = sent + [now]
        game = msg.get("game") if isinstance(msg.get("game"), str) and GAME.match(msg["game"]) else None
        party = self.parties.party_of(player)
        self.store.add_netstats(player.id, game, getattr(party, "log_id", None), data)

    def may_probe(self, player, to_id, answer=False):
        """The one a ping probe goes to (the cabinets measure the ping between
        them, for the cards and the lobby), or None: not online, itself, past
        PROBE_MAX probes sent in PROBE_WINDOW s, or (an ask, not the answer to
        one) playing an online game now (its game's network is the rollback's)
        or past PROBE_IN_MAX asks got. Its ping then shows as --MS. A game of
        its own on the radar (the SONAR) is measured: nothing online to spoil."""
        if not isinstance(to_id, int) or isinstance(to_id, bool) or to_id == player.id:
            return None
        to = self.hub.players.get(to_id)
        if to is None:
            return None
        now = time.monotonic()
        sent = [t for t in getattr(player, "probes", ()) if now - t < PROBE_WINDOW]
        if len(sent) >= PROBE_MAX:
            player.probes = sent
            return None
        if not answer:
            if to.info.get("state") == "playing" and not to.info.get("radar"):
                return None
            got = [t for t in getattr(to, "probes_in", ()) if now - t < PROBE_WINDOW]
            if len(got) >= PROBE_IN_MAX:
                to.probes_in = got
                return None
            to.probes_in = got + [now]
        player.probes = sent + [now]
        return to

    def report(self, player, msg):
        """A player reports another it played a duel with lately (FairPlay v2)."""
        who, reason = msg.get("who"), msg.get("reason")
        if not isinstance(who, int) or isinstance(who, bool) or who == player.id or reason not in REPORT_REASONS:
            return {"t": "report", "op": "error", "code": "bad"}
        if not self.results.met(player.id, who):
            return {"t": "report", "op": "error", "code": "stranger"}
        target = self.hub.players.get(who)
        game = target.info.get("game") if target is not None else None
        got = self.store.add_report(player.id, who, reason, game)
        if got != "sent":
            return {"t": "report", "op": "error", "code": got}
        log.info("report: %s reported %s (%s)", player.id, who, reason)
        return {"t": "report", "op": "sent", "who": who}

    async def kick_banned(self):
        """The players online whose cabinet (or machine) the admin just banned: out."""
        for player in list(self.hub.players.values()):
            ws = getattr(player, "ws", None)
            if ws is not None and getattr(player, "key_hash", None) and (
                    self.store.banned(player.key_hash) or self.store.hw_banned(getattr(player, "machines", ()))):
                log.info("banned while online: %s", player.id)
                await ws.close(BANNED_CLOSE, "banned")

    def check_integrity(self):
        """Once a day (and on the admin's asking): the ledger's chain and
        signatures, the matches since it began without an entry in it, and
        the records against what the matches add up to. A problem goes in the
        log as an error and on the admin's overview."""
        self.integrity = admin_cli.integrity_data(self.store, self.signer.public_info()["public"])
        if not self.integrity["ok"]:
            log.error("integrity: ledger %s (%d entries), matches without an entry %s, records off %s",
                      "OK" if self.integrity["ledger"]["ok"] else "BROKEN", self.integrity["ledger"]["entries"],
                      self.integrity["gaps"], [(d["id"], d["game"]) for d in self.integrity["drift"]])
        return self.integrity

    async def notify(self, notes):
        for who, msg in notes:
            await who.send(msg)

    async def party(self, player, msg):
        op = msg.get("op")
        if op == "open":
            game, emu, most = msg.get("game"), msg.get("emu"), msg.get("max")
            if not (isinstance(game, str) and GAME.match(game) and isinstance(emu, str) and EMU.match(emu)
                    and isinstance(most, int) and not isinstance(most, bool)):
                await player.send({"t": "party", "op": "error", "code": "bad"})
                return
            party, notes = self.parties.open_party(player, game, emu, most, approve=msg.get("approve") is True,
                                                   ft=msg.get("ft"))
        elif op == "join":
            party, notes = self.parties.join(player, msg.get("party"))
        elif op == "leave":
            party, notes = None, self.parties.leave(player)
        elif op == "answer":
            party, notes = None, self.parties.answer(player, msg.get("who"), msg.get("ok") is True)
        elif op == "approve":
            self.parties.set_approve(player, msg.get("on") is True)
            return
        elif op == "invite":
            notes = self.parties.invite(player, msg.get("to"))
            if isinstance(notes, str):
                await player.send({"t": "party", "op": "invite-failed", "to": msg.get("to"), "code": notes})
            else:
                await self.notify(notes)
            return
        elif op == "accept":
            await self.notify(self.parties.accept(player, msg.get("party")))
            return
        elif op == "lock":
            await self.notify(self.parties.lock(player, msg.get("open") is True))
            return
        else:
            return
        if op in ("open", "join"):
            notes = self.duels.withdraw(player) + notes      # in a party: no more fist bumps from it
        await self.notify(notes)
        if isinstance(party, str):
            await player.send({"t": "party", "op": "error", "code": party})

    async def relay(self, player, msg):
        """The relay's credentials, only to a cabinet in a party; or what it used."""
        if msg.get("op") == "used":
            self.turn.used(player.id, msg.get("username"), msg.get("bytes"))
            return
        if not self.parties.party_of(player):
            await player.send({"t": "turn", "error": "party"})
            return
        try:
            ice = await self.turn.credentials(player.id)
        except TurnError as e:
            await player.send({"t": "turn", "error": e.code})
            return
        await player.send({"t": "turn", "ice": ice})

    async def ticker(self):
        checked = sampled = self.clock()
        pruned = None
        while True:
            await asyncio.sleep(TICK)
            await self.flush()
            await self.tell_update()
            if self.levels.enabled and self.levels.due() and not self.levels_reading:
                self.levels_reading = True
                asyncio.create_task(self.read_levels())
            if self.clock() - checked >= BAN_CHECK:
                checked = self.clock()
                await self.kick_banned()
            if self.clock() - sampled >= SAMPLE_EVERY:
                sampled = self.clock()
                self.take_sample()
                day = int(time.time() // 86400)
                if pruned != day:
                    pruned = day
                    self.store.prune()
                    self.netlogs.prune()
                    self.check_integrity()
                    asyncio.create_task(self.telegram_snapshot())

    async def tell_update(self):
        """A new update that became required with cabinets online below it:
        each one hears {"t": "update", "need": N} once (it is not sent away:
        the Matchmaker updates at once in its menus, or tells it in the game
        and updates when it comes back from it)."""
        need = self.levels.required()
        if need is None:
            return
        for p in list(self.hub.players.values()):
            if getattr(p, "told_update", None) == need or self.levels.refuse(getattr(p, "level", None)) is None:
                continue
            p.told_update = need
            await p.send({"t": "update", "need": need})

    async def read_levels(self):
        """The update list again (levels.py), off the event loop."""
        try:
            self.levels.update(await asyncio.to_thread(fetch_levels))
        except Exception as e:
            log.warning("update list not read: %s", e)
            self.levels.failed()
        finally:
            self.levels_reading = False

    def take_sample(self):
        """The online count of the minute (the admin's charts)."""
        players = list(self.hub.players.values())
        self.store.sample(len(players), sum(p.info["state"] == "playing" for p in players),
                          sum(bool(p.offering()) or p.info["state"] == "looking" for p in players),
                          len(self.parties.by_id))

    def results_msg(self):
        """(last match id, the "results" message): the last duels that counted."""
        last, duels = self.store.recent_matches()
        return last, {"t": "results", "duels": duels}

    async def flush(self):
        for player, msg in self.hub.flush():
            await player.send(msg)
        last, msg = self.results_msg()
        if last != self.results_sent:
            # A duel counted: the ticker of everyone online (the hello brings it to the new ones).
            self.results_sent = last
            for player in list(self.hub.players.values()):
                await player.send(msg)
        await self.notify(self.results.tick())     # the duels whose other cabinet went silent


def http_for(server):
    """/health and /pubkey answer in plain HTTP; only /ws becomes a WebSocket.
    /v1/usage takes the cabinets' daily usage report (usage.py)."""
    def http(connection, request):
        if request.path.startswith("/v1/usage?") or request.path == "/v1/usage":
            query = urllib.parse.parse_qs(request.path.partition("?")[2])
            headers = request.headers
            ip = headers.get("CF-Connecting-IP") or (connection.remote_address or ("",))[0]
            try:
                server.usage.take((query.get("d") or [""])[0], ip, headers.get("CF-IPCountry"))
            except usage_mod.Bad as e:
                return connection.respond(HTTPStatus.TOO_MANY_REQUESTS if str(e) == "limit"
                                          else HTTPStatus.BAD_REQUEST, "%s\n" % e)
            return connection.respond(HTTPStatus.NO_CONTENT, "")
        if request.path == "/health":
            return connection.respond(HTTPStatus.OK, "ok\n")
        if request.path == "/pubkey":
            return connection.respond(HTTPStatus.OK, json.dumps(server.signer.public_info()) + "\n")
        if request.path == "/ledger":
            return connection.respond(HTTPStatus.OK, json.dumps(server.ledger.head()) + "\n")
        if request.path != "/ws":
            return connection.respond(HTTPStatus.NOT_FOUND, "not found\n")
        return None
    return http


async def run(host="0.0.0.0", port=8080, db_path=":memory:", ready=None, admin_port=None, access=None, levels=None):
    """The server; with admin_port, the admin area too (adminweb.py), behind
    Cloudflare Access (access.Access; from the environment by default). With
    levels, only cabinets at the newest FliperOS update get in (levels.py)."""
    server = Server(db_path, levels=levels)
    async with contextlib.AsyncExitStack() as stack:
        ws_server = await stack.enter_async_context(
            serve(server.handler, host, port, process_request=http_for(server), max_size=MAX_MESSAGE,
                  ping_interval=20, ping_timeout=20))
        if admin_port is not None:
            server.admin = Admin(server, access or Access.from_env(os.environ), db_path)
            if not server.admin.access.configured:
                log.warning("admin area closed: CF_ACCESS_TEAM, CF_ACCESS_AUD and ADMIN_EMAILS are not all set")
            server.admin_ws = await stack.enter_async_context(
                serve(server.admin.handler, host, admin_port, process_request=server.admin.http,
                      max_size=adminweb.MAX_MESSAGE, ping_interval=20, ping_timeout=20))
        if ready is not None:
            ready.set_result((server, ws_server))
        ticker = asyncio.create_task(server.ticker())
        # The queue of the workflow Emuladores (emulators.py), with a GitHub token only.
        emulators = asyncio.create_task(server.admin.emulators_loop()) \
            if admin_port is not None and server.admin.emulators.configured else None
        try:
            await ws_server.serve_forever()
        finally:
            ticker.cancel()
            if emulators is not None:
                emulators.cancel()


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    data = os.environ.get("DATA_DIR", "/data")
    os.makedirs(data, exist_ok=True)
    asyncio.run(run(port=int(os.environ.get("PORT", "8080")), db_path=os.path.join(data, "matchmaker.db"),
                    admin_port=int(os.environ.get("ADMIN_PORT", "8081")), levels=Levels()))


if __name__ == "__main__":
    main()
