"""Online parties (phase 2): who plays together over the internet.

A party is one game, a host and up to `max` cabinets. The server gives each
party a /24 inside 10.207.0.0/16 (the host is .1, the guests .2, .3...) and
passes the tunnel's signals between any two of its cabinets (a mesh): the WireGuard
public key and the addresses where a cabinet can be reached (its LAN address,
IPv6, the public IPv4 from STUN, the TURN relay). Everything else (who takes
which player, the countdown, the game's command) runs inside the tunnel, in
the same party code the cabinets use on a cable (felink).

The server owns the group of a player (the party id), its kind and its
places ("2/4"): a cabinet cannot claim to be in a party it is not in.

A host whose AUTO-ACCEPT is off opens the party with "approve": whoever asks
to join knocks first (the host gets its card, the knocker hears "waiting"),
and only the host's answer lets it in (or "declined").

A party in a game with a versus scoreboard is a duel: first to ft (3..15,
or 0: free play, no end, the wins and losses still count), a versus of two,
which each cabinet counts on its marquee. A game without a scoreboard has
plain parties only.

A party that opens is a notice ("favourite") to every player that has its
game among its favourites (hub.clean_favourites, at most 200), or is playing
that same game on its own (the frontend's radar), and could come:
not the host, not in a party, not knocking, not playing. A host that hides
its game (SHOW MY GAME off) sends none. When it can no longer take them
(the host left, it is full, the game started with no late joining), the
ones told hear "over" and their notice goes away: a notice that stays on
screen after the party ended sends who holds START to THE PARTY IS OVER.

The frontend's sonar (favourites sent with "wide") hears of more while few
are online: up to WIDE_ALL players, a party in any game ("scope": "all");
up to WIDE_GENRE, one whose game may share a genre with its favourites
("scope": "genre": the cabinet knows the genres and drops the rest); from
then on, its favourites only. Either way the cabinet drops a game it does
not have.
"""
import itertools
import json
import re

NET = "10.207"
NETS = 256                  # parties at once: 10.207.0.0/24 .. 10.207.255.0/24
MAX_PLAYERS = 10            # GroovyMAME's lockstep (felink.MAME_MAX_PLAYERS)
PARTY_ID = re.compile(r"^p[0-9a-z]{1,12}$")
SIGNAL_MAX = 1024           # bytes of one signal's data (JSON)
FT_MIN, FT_MAX = 3, 15      # a first to party (a game with a versus scoreboard): first to N wins
FT_FREE = 0                 # ... or free play: no end, the wins and losses still count
WIDE_ALL = 10               # online up to this: the sonar hears of a party in any game
WIDE_GENRE = 29             # up to this: of a game of a genre among its favourites' (the cabinet checks)


def clean_ft(value):
    """The first to of a party: FT_FREE (0, free play) or an int FT_MIN..FT_MAX;
    None: no FT (a party of a game without a versus scoreboard)."""
    if isinstance(value, int) and not isinstance(value, bool) and (value == FT_FREE or FT_MIN <= value <= FT_MAX):
        return value
    return None


class Party:
    def __init__(self, pid, net, host, game, emu, max_players, approve=False, ft=None):
        self.id, self.net, self.game, self.emu, self.max = pid, net, game, emu, max_players
        self.host = host
        self.members = {host.id: (host, 1)}      # id -> (player, last byte of its address)
        self.open = True
        self.approve = approve                   # the host lets each one in (its AUTO-ACCEPT off)
        self.knocks = {}                         # id -> player, waiting for the host's answer
        self.ft = ft                             # first to N (the cabinets' versus scoreboard), or None
        self.invited = set()                     # ids the host called (JOIN in the lobby): they come in, no knock
        self.told = set()                        # ids that got its notice (favourite or invite): "over" at the end

    def addr(self, n):
        return "%s.%d.%d" % (NET, self.net, n)

    def places(self):
        return "%d/%d" % (len(self.members), self.max)

    def peer(self, player):
        """What another member sees of `player`: who it is and its tunnel address."""
        return dict(player.public(), addr=self.addr(self.members[player.id][1]))

    def free_byte(self):
        used = {n for _, n in self.members.values()}
        return next(n for n in itertools.count(2) if n not in used)


class Parties:
    def __init__(self, hub, card=None, start=1):
        self.hub = hub
        self.by_id = {}
        self.of_player = {}
        self.knocking = {}                       # id -> the party it waits to get into
        # The party ids ("p" and hex) count from `start`: the server starts it
        # from the clock (app.py), so a duel kept from before a restart
        # (results.py) never meets a new party with its id.
        self.counter = itertools.count(start)
        # What a host sees of who knocks: the player and its profile (app.py adds
        # the last game it played and its record).
        self.card = card or (lambda player, game=None: player.public())
        # events(kind, party): "open", "members" and "close", for the admin's log (app.py).
        self.events = lambda kind, party: None

    def party_of(self, player):
        return self.of_player.get(player.id)

    def _mark(self, party):
        """The presence of every member: the party's id, kind and places."""
        for player, _ in party.members.values():
            self.hub.update(player, {"group": party.id, "kind": "party", "score": party.places(),
                                     "game": party.game, "emu": party.emu, "open": party.open,
                                     "host": player is party.host, "ft": party.ft})

    def _clear(self, player):
        self.hub.update(player, {"group": None, "kind": None, "score": None, "open": None, "host": None,
                                 "ft": None})

    def _free_net(self):
        used = {p.net for p in self.by_id.values()}
        return next((n for n in range(NETS) if n not in used), None)

    def open_party(self, player, game, emu, max_players, approve=False, ft=None, fans=True):
        """The player's own party (it leaves the one it was in). (party, [notes]) or (error, [notes]).
        ft: first to N (clean_ft), a versus of two. fans=False: no notice to who has
        the game among its favourites (a duel: it is full at once)."""
        notes = self.leave(player)
        net = self._free_net()
        if net is None:
            return "nets", notes
        pid = "p%x" % next(self.counter)
        ft = clean_ft(ft)
        most = 2 if ft is not None else max(2, min(MAX_PLAYERS, max_players))
        party = Party(pid, net, player, game, emu, most, approve, ft)
        self.by_id[pid] = party
        self.of_player[player.id] = party
        self._mark(party)
        self.events("open", party)
        notes.append((player, {"t": "party", "op": "opened", "party": pid, "addr": party.addr(1),
                               "net": "%s.%d.0/24" % (NET, net), "game": game, "emu": emu, "max": party.max,
                               "ft": party.ft}))
        return party, notes + (self.fans(party) if fans else [])

    def fans(self, party):
        """The notice of a party that opened, to whoever has its game among its
        favourites and is free to come (playing a game counts as free on the
        radar: a game of its own, not a party). [(player, message)]."""
        host = party.host
        if not host.info.get("show", True):
            return []
        note = {"t": "party", "op": "favourite", "party": party.id, "game": party.game, "emu": party.emu,
                "host": host.public(), "places": party.places(), "max": party.max, "approve": party.approve,
                "ft": party.ft}
        scope = self.scope()
        out = []
        for p in list(self.hub.players.values()):
            if (p is host or self.party_of(p) is not None or p.id in self.knocking
                    or (p.info.get("state") == "playing" and not p.info.get("radar"))):
                continue
            if party.game in getattr(p, "favourites", ()) or self.alone_in(p, party.game):
                out.append((p, note))
            elif scope is not None and getattr(p, "wide", False):
                out.append((p, dict(note, scope=scope)))
        party.told.update(p.id for p, _ in out)
        return out

    def over(self, party):
        """The party takes no one else now: who got its notice and is still
        online hears "over" (its notice goes away). [(player, message)]."""
        out = []
        for pid in sorted(party.told):
            p = self.hub.players.get(pid)
            if p is not None and pid not in party.members:
                out.append((p, {"t": "party", "op": "over", "party": party.id}))
        party.told.clear()
        return out

    def scope(self):
        """How far the sonar's notices go now, by how many are online: "all"
        (up to WIDE_ALL), "genre" (up to WIDE_GENRE) or None (favourites only)."""
        n = len(self.hub.players)
        return "all" if n <= WIDE_ALL else "genre" if n <= WIDE_GENRE else None

    @staticmethod
    def alone_in(player, game):
        """Playing this game on its own (a game of the frontend, on the radar):
        the lobby shows it there (PLAYING ALONE), so a party of that game is
        its notice too, a favourite or not."""
        return (bool(player.info.get("radar")) and player.info.get("state") == "playing"
                and player.info.get("game") == game)

    def invite(self, host, to):
        """JOIN on one playing alone (the frontend's game, on the radar): the
        host's party calls it, and only it. It holds START to accept (its
        Matchmaker then joins, no knock). [(player, message)], or an error
        code: "party" (not the host of an open party with a place), "gone"
        (not online), "busy" (not alone in that game now)."""
        party = self.party_of(host)
        if party is None or party.host is not host or not party.open or len(party.members) >= party.max:
            return "party"
        target = self.hub.players.get(to) if isinstance(to, int) and not isinstance(to, bool) else None
        if target is None or target is host:
            return "gone"
        if not self.alone_in(target, party.game) or self.party_of(target) is not None or target.id in self.knocking:
            return "busy"
        party.invited.add(target.id)
        party.told.add(target.id)
        note = {"t": "party", "op": "invite", "party": party.id, "game": party.game, "emu": party.emu,
                "host": host.public(), "places": party.places(), "max": party.max, "approve": False,
                "ft": party.ft}
        return [(target, note), (host, {"t": "party", "op": "invited", "to": target.id})]

    def accept(self, player, pid):
        """The one called held START: its host hears it (and waits for its
        Matchmaker to open and join). [(player, message)]."""
        party = self.by_id.get(pid) if isinstance(pid, str) and PARTY_ID.match(pid) else None
        if party is None or player.id not in party.invited:
            return []
        return [(party.host, {"t": "party", "op": "accepted", "who": player.id})]

    def join(self, player, pid):
        """Into another cabinet's party. (party, [notes]) or (error code, [notes])."""
        party = self.by_id.get(pid) if isinstance(pid, str) and PARTY_ID.match(pid) else None
        if party is None:
            return "gone", []
        if player.id in party.members:
            return "busy", []
        if not party.open:
            return "closed", []
        if len(party.members) >= party.max:
            return "full", []
        if party.approve and player is not party.host and player.id not in party.invited:
            # The host lets it in: it knocks (the host gets its card) and waits.
            if player.id in party.knocks:
                return "busy", []
            notes = self.withdraw(player)
            party.knocks[player.id] = player
            self.knocking[player.id] = party
            card = self.card(player, party.game)
            notes.append((party.host, {"t": "party", "op": "knock", "party": party.id, "who": card}))
            notes.append((player, {"t": "party", "op": "waiting", "party": party.id,
                                   "host": party.host.public()}))
            return party, notes
        return party, self._admit(party, player)

    def admit(self, party, player):
        """The player in at once, with no knock (a duel's second player). [(player, message)]."""
        return self._admit(party, player)

    def _admit(self, party, player):
        """The player gets in (the join itself). [(player, message)]."""
        notes = self.leave(player) + self.withdraw(player)
        n = party.free_byte()
        party.members[player.id] = (player, n)
        self.of_player[player.id] = party
        self._mark(party)
        self.events("members", party)
        others = [p for p, _ in party.members.values() if p is not player]
        notes.append((player, {"t": "party", "op": "joined", "party": party.id, "addr": party.addr(n),
                               "net": "%s.%d.0/24" % (NET, party.net), "game": party.game, "emu": party.emu,
                               "max": party.max, "ft": party.ft, "host": party.peer(party.host),
                               "members": [party.peer(p) for p in others]}))
        for other in others:
            notes.append((other, {"t": "party", "op": "member", "party": party.id, "peer": party.peer(player)}))
        if len(party.members) >= party.max:
            notes += self.over(party)
        return notes

    def answer(self, host, who, ok):
        """The host's answer to one who knocks: in (the join), or "declined". [(player, message)]."""
        party = self.party_of(host)
        if party is None or party.host is not host:
            return []
        player = party.knocks.pop(who, None) if isinstance(who, int) else None
        if player is None:
            return []
        self.knocking.pop(player.id, None)
        if not ok:
            return [(player, {"t": "party", "op": "error", "code": "declined"})]
        if not party.open:
            return [(player, {"t": "party", "op": "error", "code": "closed"})]
        if len(party.members) >= party.max:
            return [(player, {"t": "party", "op": "error", "code": "full"})]
        return self._admit(party, player)

    def set_approve(self, host, on):
        """The host turns its AUTO-ACCEPT on or off with the party open."""
        party = self.party_of(host)
        if party is None or party.host is not host:
            return False
        party.approve = bool(on)
        return True

    def withdraw(self, player):
        """It stops knocking (it left, went elsewhere, dropped): the host's card goes away."""
        party = self.knocking.pop(player.id, None)
        if party is None or party.knocks.pop(player.id, None) is None:
            return []
        return [(party.host, {"t": "party", "op": "knock-gone", "party": party.id, "who": player.id})]

    def leave(self, player):
        """Out of its party: the host's leaving closes it for everyone. [(player, message)]."""
        notes = self.withdraw(player)
        party = self.of_player.pop(player.id, None)
        if party is None:
            return notes
        if party.host is player:
            # Who was knocking hears that the party is over.
            for knocker in list(party.knocks.values()):
                self.knocking.pop(knocker.id, None)
                notes.append((knocker, {"t": "party", "op": "error", "code": "gone"}))
            party.knocks.clear()
            for other, _ in list(party.members.values()):
                self.of_player.pop(other.id, None)
                self._clear(other)
                if other is not player:
                    notes.append((other, {"t": "party", "op": "closed", "party": party.id}))
            notes += self.over(party)
            del self.by_id[party.id]
            self.events("close", party)
        else:
            party.members.pop(player.id, None)
            self._clear(player)
            self._mark(party)
            for other, _ in party.members.values():
                notes.append((other, {"t": "party", "op": "left", "party": party.id, "id": player.id}))
        return notes

    def close(self, pid):
        """The admin closes a party: every member hears "closed", the host too
        (leave(host) tells only the others), and who knocked hears "gone".
        [(player, message)], or None: no such party."""
        party = self.by_id.get(pid) if isinstance(pid, str) else None
        if party is None:
            return None
        host = party.host
        notes = self.leave(host)
        return notes + [(host, {"t": "party", "op": "closed", "party": party.id})]

    def lock(self, player, is_open):
        """The host says whether the party still takes new cabinets (a game that
        started). [(player, message)]: closed, its notices are over."""
        party = self.party_of(player)
        if party is None or party.host is not player:
            return []
        party.open = bool(is_open)
        self._mark(party)
        return [] if party.open else self.over(party)

    def may_signal(self, a, b_id):
        """Two members of the same party talk: the tunnel is a mesh (GroovyMAME's
        lockstep and Flycast's GGPO send to every cabinet of the party)."""
        party = self.party_of(a)
        if party is None or b_id not in party.members or b_id == a.id:
            return None
        return party.members[b_id][0]


def clean_signal(data):
    """A signal's data, if it is a small JSON object; None otherwise."""
    if not isinstance(data, dict):
        return None
    try:
        raw = json.dumps(data, separators=(",", ":"))
    except (TypeError, ValueError):
        return None
    return data if len(raw) <= SIGNAL_MAX else None
