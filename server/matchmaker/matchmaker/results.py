"""Results (phase 3): what a duel (a party with a FT, a versus of two) ended
with, counted only when both cabinets say the same; and the rematch.

When the game of a duel starts (a member turns "playing"), the server keeps
the party's game, FT and sides (P1 is the host). After the game, each cabinet
sends the fights it saw won, in order: {"t": "duel", "op": "result",
"party": "p1", "fights": [1, 2, 1]} (the side that won each one, from its
fliperos-versus tally). The two lists are compared from the start: what both
say alike counts, what only one of them says does not (one left earlier, the
game lost sync). In free play (FT 0) each fight is a match; in a FT N, each
series that reached N is. Each match goes in the matches table and in both
records (a win, a loss), and both hear the result (and get their profile).

After a duel either one may ask for a rematch ({"t": "duel", "op": "rematch",
"party": "p1"}): the other one hears it; when both did, a new duel in the
same game and FT starts, with the sides swapped (the old P2 is P1).

FairPlay (phase 4): with the fights each report brings "build" (the sha256
of what played: the emulator, the score plugin and its detector) and
"check" (the last [frame, sum] of the lockstep: the state of the game every
60 frames). Different builds, or one frame with two different sums (the games
were not the same game any more: lost sync, or one was changed), and nothing
counts. Between the same two players at most PAIR_DAY_MAX matches count in a
day (no farming wins on a friend). Each match that counts goes in the ledger
(ledger.py), chained and signed.

FairPlay v2: one who leaves a duel halfway loses it. In a FT (not free play),
a series left with a fight in it and the one who left not ahead in it (leaving
while ahead only gives that series up) is a match lost by the one who left
(matches.forfeit). Who left: the report says it ("quit": "me", this cabinet
closed the game; "them", the other one did: the lockstep's log tells), and
without that, the one whose report came QUIT_GAP seconds before the other's
(RetroArch goes on alone when the other leaves). A cabinet that never reports
(it went off, its cable came out) and is not playing FORFEIT_WAIT seconds
after the other's report has left: tick() settles it with the one report
(only the series left halfway counts then, nothing the absent one did not say).
A duel shorter than MIN_PLAY has nobody leaving it.
"""
import re
import time

KEEP = 900.0            # seconds a duel waits for its reports and its rematch
FIGHTS_MAX = 500        # fights of one duel (a free play evening is long, not endless)
CHECKS_MAX = 64         # [frame, sum] pairs of one report
PAIR_DAY_MAX = 20       # matches between the same two players that count in a day
FORFEIT_WAIT = 60.0     # seconds after one report before the other, gone and silent, has left
QUIT_GAP = 10.0         # without a word on who left: the report this much earlier is the one who left
MIN_PLAY = 30.0         # seconds of game before leaving it means losing it
BUILD = re.compile(r"^[0-9a-f]{64}$")
SUM = re.compile(r"^[0-9a-f]{1,32}$")


def clean_fights(value):
    """The fights of a report: [1 or 2, ...], at most FIGHTS_MAX; None if it is not that."""
    if not isinstance(value, list) or len(value) > FIGHTS_MAX:
        return None
    if any(not isinstance(v, int) or isinstance(v, bool) or v not in (1, 2) for v in value):
        return None
    return list(value)


def clean_build(value):
    return value if isinstance(value, str) and BUILD.match(value) else None


def clean_check(value):
    """{frame: sum} of a report's lockstep sums (at most CHECKS_MAX); {} if none."""
    out = {}
    for item in (value if isinstance(value, list) else [])[:CHECKS_MAX]:
        if (isinstance(item, list) and len(item) == 2 and isinstance(item[0], int) and not isinstance(item[0], bool)
                and item[0] >= 0 and isinstance(item[1], str) and SUM.match(item[1])):
            out[item[0]] = item[1]
    return out


def desynced(a, b):
    """Two lockstep checks disagree on a frame both have."""
    return any(a[f] != b[f] for f in set(a) & set(b))


def agreed(a, b):
    """The fights both reports say alike, from the start."""
    out = []
    for x, y in zip(a, b):
        if x != y:
            break
        out.append(x)
    return out


def matches_of(fights, ft):
    """[(winner side, score1, score2)]: each fight in free play (ft 0); each
    series that reached ft wins otherwise (a series left halfway: nothing)."""
    if not ft:
        return [(side, int(side == 1), int(side == 2)) for side in fights]
    out, wins = [], [0, 0]
    for side in fights:
        wins[side - 1] += 1
        if wins[side - 1] >= ft:
            out.append((side, wins[0], wins[1]))
            wins = [0, 0]
    return out


def tail(fights, ft):
    """[wins of side 1, of side 2] of the series left halfway at the end."""
    wins = [0, 0]
    for side in fights:
        wins[side - 1] += 1
        if wins[side - 1] >= ft:
            wins = [0, 0]
    return wins


def forfeit_of(fights, ft, left):
    """The match the side that left loses: (winner side, score1, score2), or
    None (free play, no fight in the series left halfway, or it was ahead)."""
    if not ft or left not in (1, 2):
        return None
    wins = tail(fights, ft)
    if not sum(wins) or wins[left - 1] > wins[2 - left]:
        return None
    return 3 - left, wins[0], wins[1]


def clean_quit(value):
    return value if value in ("me", "them") else None


def who_left(ra, rb):
    """The side (1 or 2) that left, from both reports; None if unknown or they disagree."""
    sides = set()
    if ra["quit"] == "me" or rb["quit"] == "them":
        sides.add(1)
    if rb["quit"] == "me" or ra["quit"] == "them":
        sides.add(2)
    if sides:
        return sides.pop() if len(sides) == 1 else None
    if rb["at"] - ra["at"] >= QUIT_GAP:
        return 1
    if ra["at"] - rb["at"] >= QUIT_GAP:
        return 2
    return None


class Results:
    def __init__(self, hub, parties, duels, store, clock, after=None, ledger=None, wall=time.time):
        self.hub, self.parties, self.duels, self.store, self.clock = hub, parties, duels, store, clock
        self.ledger = ledger                # ledger.Ledger: each match that counts, chained and signed
        self.wall = wall                    # (the day of the daily cap: the clock of the wall)
        # after(player) -> [(player, message)]: what a player gets once its
        # record changed (app.py: its signed profile).
        self.after = after or (lambda player: [])
        self.games = {}             # party id -> {"game", "ft", "p1", "p2", "at", "reports", "done", "rematch"}

    def _alive(self, now):
        for pid, d in list(self.games.items()):
            if now - d["at"] > KEEP:
                del self.games[pid]

    def track(self, party):
        """The duel's game started: keep what its result needs."""
        if party.ft is None or party.id in self.games or len(party.members) != 2:
            return
        self._alive(self.clock())
        other = next(p for p, _ in party.members.values() if p is not party.host)
        self.games[party.id] = {"game": party.game, "ft": party.ft, "p1": party.host.id, "p2": other.id,
                                "at": self.clock(), "started": self.clock(), "reports": {}, "done": False,
                                "rematch": set()}

    def met(self, a, b):
        """Two players played a duel together lately (one may report the other)."""
        if any({a, b} == {d["p1"], d["p2"]} for d in self.games.values()):
            return True
        return self.store.pair_since(a, b, self.wall() - 86400) > 0

    def _duel_of(self, player, pid):
        d = self.games.get(pid) if isinstance(pid, str) else None
        return d if d is not None and player.id in (d["p1"], d["p2"]) else None

    def report(self, player, pid, fights, check=None, build=None, quit=None):
        """One cabinet's fights (and its FairPlay: build, check; quit: who
        left, as it saw it). When both reported: the matches that count.
        [(player, message)]."""
        self._alive(self.clock())
        d = self._duel_of(player, pid)
        fights = clean_fights(fights)
        if d is None or fights is None or d["done"] or player.id in d["reports"]:
            return []
        d["reports"][player.id] = {"fights": fights, "check": clean_check(check), "build": clean_build(build),
                                   "quit": clean_quit(quit), "at": self.clock()}
        d["at"] = self.clock()
        if len(d["reports"]) < 2:
            return []
        return self._settle(pid, d)

    def tick(self):
        """The duels whose other cabinet went silent: one report for
        FORFEIT_WAIT seconds and the other not playing (gone, or out of the
        game without a word). [(player, message)]."""
        now = self.clock()
        notes = []
        for pid, d in list(self.games.items()):
            if d["done"] or len(d["reports"]) != 1:
                continue
            (cab, rep), = d["reports"].items()
            other = self.hub.players.get(d["p2"] if cab == d["p1"] else d["p1"])
            if now - rep["at"] >= FORFEIT_WAIT and (other is None or other.info.get("state") != "playing"):
                notes += self._settle(pid, d)
        return notes

    def _settle(self, pid, d):
        d["done"] = True
        ra, rb = d["reports"].get(d["p1"]), d["reports"].get(d["p2"])
        forfeit = None
        if ra is not None and rb is not None:
            a, b = ra["fights"], rb["fights"]
            same = agreed(a, b)
            found = matches_of(same, d["ft"])
            status = "counted" if found else "nothing"
            if ra["build"] and rb["build"] and ra["build"] != rb["build"]:
                found, status = [], "builds"          # not the same emulator, plugin or detector
            elif desynced(ra["check"], rb["check"]):
                found, status = [], "desync"          # the two games were not the same game any more
            else:
                forfeit = self._forfeit(d, same, who_left(ra, rb))
        else:
            # One report only: the other went silent. Only the series it left halfway.
            mine = ra or rb
            a = b = same = mine["fights"]
            side = 1 if ra is not None else 2
            left = side if mine["quit"] == "me" else 3 - side
            found, status = [], "nothing"
            forfeit = self._forfeit(d, same, left)
        if forfeit is not None:
            found, status = found + [forfeit[0]], "counted"
            forfeit = forfeit[1]
        day = self.wall() - 86400
        room = max(0, PAIR_DAY_MAX - self.store.pair_since(d["p1"], d["p2"], day))
        if len(found) > room:
            found, status = found[:room], "cap"
            forfeit = None                          # (it was the last one: cut)
        out = []
        for i, (side, s1, s2) in enumerate(found):
            winner = d["p1"] if side == 1 else d["p2"]
            left = forfeit if forfeit is not None and i == len(found) - 1 else None
            match = self.store.add_match(d["game"], d["p1"], d["p2"], winner, s1, s2, forfeit=left)
            if self.ledger is not None:
                self.ledger.append(dict(match, ft=d["ft"], builds=[(ra or {}).get("build"), (rb or {}).get("build")]))
            item = {"winner": winner, "score": [s1, s2]}
            if left is not None:
                item["forfeit"] = left
            out.append(item)
        msg = {"t": "duel", "op": "result", "party": pid, "game": d["game"], "ft": d["ft"], "p1": d["p1"],
               "p2": d["p2"], "matches": out, "agreed": len(same), "fights": max(len(a), len(b)),
               "status": status, "forfeit": forfeit}
        notes = []
        for cab in (d["p1"], d["p2"]):
            p = self.hub.players.get(cab)
            if p is not None:
                notes.append((p, msg))
                if out:
                    notes += self.after(p)
        return notes

    def _forfeit(self, d, fights, left):
        """(the match, the id of who left) of a duel left halfway, or None."""
        if left is None or self.clock() - d.get("started", d["at"]) < MIN_PLAY:
            return None
        match = forfeit_of(fights, d["ft"], left)
        if match is None:
            return None
        return match, d["p1"] if left == 1 else d["p2"]

    def rematch(self, player, pid):
        """Asks for a rematch of a duel; both asked: the duel again, sides swapped."""
        self._alive(self.clock())
        d = self._duel_of(player, pid)
        if d is None:
            return [(player, {"t": "duel", "op": "error", "code": "gone"})]
        other_id = d["p2"] if player.id == d["p1"] else d["p1"]
        other = self.hub.players.get(other_id)
        if other is None:
            return [(player, {"t": "duel", "op": "error", "code": "gone"})]
        if self.parties.party_of(player) is not None or self.parties.party_of(other) is not None:
            return [(player, {"t": "duel", "op": "error", "code": "busy"})]
        d["rematch"].add(player.id)
        d["at"] = self.clock()
        if d["rematch"] != {d["p1"], d["p2"]}:
            return [(other, {"t": "duel", "op": "rematch", "party": pid, "from": player.public()}),
                    (player, {"t": "duel", "op": "rematch-sent", "party": pid})]
        d["rematch"] = set()                    # (the reports of this one may still be coming)
        first, second = self.hub.players[d["p2"]], self.hub.players[d["p1"]]     # the sides swapped
        return self.duels.duel(first, second, d["game"], d["ft"])
