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

FairPlay v3, so that an honest result is never lost and the lack of a proof
is not taken as one:
- every duel is in the database (store.duels) from its game's start: a
  deploy of the server no longer loses the ones being played. A game lives up
  to GAME_MAX; once one report is in, the result comes within SETTLE_MAX
  even if the other cabinet says it is still playing (and then, with nobody
  saying who left, the one that reported left: the other's game went on);
- every report gets an answer: {"t": "duel", "op": "reported"} (the other's
  is still to come), the result (the two are in, or again: a report sent once
  more after a reconnection), or a result with the status "unknown";
- the proof is required: one side without its build is "builds"; a duel of a
  lockstep emulator (LOCKSTEP) without the sums of both, or with sums of
  frames that hardly meet, is "proof"; a frame with two sums stays "desync";
- a report says how long after the game it was sent ("after"): one sent again
  after a reconnection is not taken as the one who left later;
- who left, when the reports blame each other (the lockstep of both ends in
  "no answer" when a cable comes out) or neither says: the one whose
  connection went silent at the end of the game. In a duel's game the
  cabinet speaks every "beat" seconds (its report says how often); heard()
  keeps every pause of SILENCE or more as a silence of the duel;
- a match counts in one transaction (the match, both records, the ledger
  entry and the duel), and why a duel did not count (why, blame) stays for
  the admin: builds, desync, proof, disagree (the fights said differ),
  claims (each one blamed the other), silent (one never reported).
"""
import logging
import re

from .parties import PARTY_ID

KEEP = 900.0            # seconds a duel with its result stays at hand (its rematch, a report sent again)
GAME_MAX = 6 * 3600.0   # a duel's game this long without a report: over (nothing counts)
SETTLE_MAX = 300.0      # seconds after one report before the duel is settled with it alone, whatever the other does
FIGHTS_MAX = 500        # fights of one duel (a free play evening is long, not endless)
CHECKS_MAX = 64         # [frame, sum] pairs of one report
PAIR_DAY_MAX = 20       # matches between the same two players that count in a day
FORFEIT_WAIT = 60.0     # seconds after one report before the other, gone and silent, has left
QUIT_GAP = 10.0         # without a word on who left: the report this much earlier is the one who left
MIN_PLAY = 30.0         # seconds of game before leaving it means losing it
RETRY = 60.0            # a result the database refused: tried again this much later
SILENCE = 6.0           # seconds without a word from a cabinet in a duel's game: its connection fell
SILENCES_MAX = 8        # silences kept per cabinet and duel
BEAT_MAX = 3.0          # a report whose cabinet spoke at least this often in the game: its silences tell
SILENCE_BEFORE, SILENCE_AFTER = 25.0, 5.0     # the window around the game's end a silence has to touch
LOCKSTEP = ("mame", "hbmame")   # the emulators (party emu) whose duels bring the lockstep's sums
BUILD = re.compile(r"^[0-9a-f]{64}$")
SUM = re.compile(r"^[0-9a-f]{1,32}$")

log = logging.getLogger("matchmaker.results")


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


def clean_quit(value):
    return value if value in ("me", "them") else None


def number(value, lo, hi):
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and lo <= value <= hi \
        else None


def clean_after(value):
    """The seconds between the game's end and the report (0 when not said)."""
    return number(value, 0, KEEP) or 0.0


def clean_beat(value):
    """How often (s) the cabinet spoke to the server in the game; None when not said."""
    return number(value, 0.1, 60)


def desynced(a, b):
    """Two lockstep checks ({frame: sum}) disagree on a frame both have."""
    return any(a[f] != b[f] for f in set(a) & set(b))


def proof(emu, ra, rb):
    """What FairPlay finds wrong with two reports, or None: "builds" (two
    builds, or one side without its build), "proof" (a lockstep duel with
    fights but without the sums of both, or with sums of frames that hardly
    meet: half of the shorter list at least) or "desync" (a frame with two sums)."""
    if ra["build"] != rb["build"]:
        return "builds"
    a, b = dict(ra["check"]), dict(rb["check"])
    if desynced(a, b):
        return "desync"
    fights = ra["fights"] or rb["fights"]
    if emu in LOCKSTEP and fights and (not a or not b or 2 * len(set(a) & set(b)) < min(len(a), len(b))):
        return "proof"
    return None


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


def who_left(ra, rb, quiet=(None, None)):
    """(the side, 1 or 2, that left, or None; whether the reports blamed each
    other). A report says it ("quit": "me" or "them"); when the two blame each
    other, or neither says, the side whose connection went silent at the end
    of the game (quiet: True or False per side; None when its report did not
    keep the beat, and then silences tell nothing); with neither saying, the
    report much earlier (RetroArch goes on alone when the other leaves)."""
    sides = set()
    if ra["quit"] == "me" or rb["quit"] == "them":
        sides.add(1)
    if rb["quit"] == "me" or ra["quit"] == "them":
        sides.add(2)
    if len(sides) == 1:
        return sides.pop(), False
    if None not in quiet and quiet[0] != quiet[1]:
        return (1 if quiet[0] else 2), bool(sides)
    if sides:
        return None, True
    if rb["ended"] - ra["ended"] >= QUIT_GAP:
        return 1, False
    if ra["ended"] - rb["ended"] >= QUIT_GAP:
        return 2, False
    return None, False


def unknown(pid):
    """The answer to a report of a duel this server does not have."""
    return {"t": "duel", "op": "result", "party": pid, "game": None, "ft": None, "p1": None, "p2": None,
            "matches": [], "agreed": 0, "fights": 0, "status": "unknown", "forfeit": None}


class Results:
    def __init__(self, hub, parties, duels, store, clock, after=None, ledger=None, wall=None):
        self.hub, self.parties, self.duels, self.store, self.clock = hub, parties, duels, store, clock
        self.ledger = ledger                # ledger.Ledger: each match that counts, chained and signed
        # Every time of a duel (kept in the database, the daily cap): the clock of the wall.
        self.wall = wall or clock
        # after(player) -> [(player, message)]: what a player gets once its
        # record changed (app.py: its signed profile).
        self.after = after or (lambda player: [])
        self.games = {}             # party id -> the duel (store.duel_put has its fields)
        self.playing_in = {}        # cabinet id -> the duel whose game it is in (its report still to come)
        self.last_heard = {}        # cabinet id -> when its last message came, in a duel's game
        self.load()

    def load(self):
        """The duels of the database: the ones without a result (the server
        stopped during their game) and the results of the last KEEP seconds."""
        for pid, d in self.store.duels_since(self.wall() - KEEP):
            d["rematch"] = set()
            self.games[pid] = d
            if not d["done"]:
                for cab in (d["p1"], d["p2"]):
                    if cab not in d["reports"]:
                        self.playing_in[cab] = pid

    def save(self, pid, d):
        self.store.duel_put(pid, d)

    def track(self, party):
        """The duel's game started: keep what its result needs."""
        if party.ft is None or party.id in self.games or len(party.members) != 2:
            return
        other = next(p for p, _ in party.members.values() if p is not party.host)
        now = self.wall()
        d = {"game": party.game, "emu": party.emu, "ft": party.ft, "p1": party.host.id, "p2": other.id,
             "started": now, "at": now, "reports": {}, "silences": {}, "done": None, "status": None, "why": None,
             "blame": None, "result": None, "rematch": set()}
        self.games[party.id] = d
        for cab in (d["p1"], d["p2"]):
            self.playing_in[cab] = party.id
            self.last_heard[cab] = now
        self.save(party.id, d)

    def heard(self, cab_id, now=None):
        """A message from a cabinet. In a duel's game (its report still to
        come), a pause of SILENCE s or more before it is a silence of the
        duel: its connection fell, the cable came out."""
        pid = self.playing_in.get(cab_id)
        if pid is None:
            return
        now = self.wall() if now is None else now
        last = self.last_heard.get(cab_id)
        self.last_heard[cab_id] = now
        d = self.games.get(pid)
        if d is None or d["done"] or cab_id in d["reports"]:
            self.playing_in.pop(cab_id, None)
            return
        if last is not None and now - last >= SILENCE:
            pauses = d["silences"].setdefault(cab_id, [])
            pauses.append([round(last, 3), round(now, 3)])
            del pauses[:-SILENCES_MAX]
            self.save(pid, d)

    def met(self, a, b):
        """Two players played a duel together lately (one may report the other)."""
        if any({a, b} == {d["p1"], d["p2"]} for d in self.games.values()):
            return True
        since = self.wall() - 86400
        return self.store.duel_between(a, b, since) or self.store.pair_since(a, b, since) > 0

    def _duel_of(self, player, pid):
        """The duel of a party this player played (from memory, or the
        database when it is older), or None."""
        if not isinstance(pid, str):
            return None
        d = self.games.get(pid)
        if d is None:
            d = self.store.duel_get(pid)
            if d is not None:
                d["rematch"] = set()
                self.games[pid] = d
        return d if d is not None and player.id in (d["p1"], d["p2"]) else None

    def report(self, player, pid, fights, check=None, build=None, quit=None, after=None, beat=None):
        """One cabinet's fights and its FairPlay (build, check; quit: who left,
        as it saw it; after: the seconds since its game closed; beat: how often
        it spoke to the server in the game). Every report gets an answer:
        "reported" (the other's is still to come), the result (the two are in,
        or again, for a report sent once more) or a result "unknown" (no such
        duel here). [(player, message)]."""
        if not isinstance(pid, str) or not PARTY_ID.match(pid):
            return []
        if self.games.get(pid) is None and self.store.duel_get(pid) is None:
            return [(player, unknown(pid))]
        d = self._duel_of(player, pid)
        if d is None:
            return []
        if d["done"]:
            return [(player, d["result"])] if d.get("result") else []
        fights = clean_fights(fights)
        if fights is None:
            return []
        if player.id not in d["reports"]:
            now = self.wall()
            d["reports"][player.id] = {"fights": fights, "check": sorted(clean_check(check).items()),
                                       "build": clean_build(build), "quit": clean_quit(quit), "at": now,
                                       "ended": now - clean_after(after), "beat": clean_beat(beat)}
            d["at"] = now
            if self.playing_in.get(player.id) == pid:
                del self.playing_in[player.id]
            self.save(pid, d)                       # (kept even if the result cannot be written now)
            if len(d["reports"]) == 2:
                return self._settle(pid, d)
        return [(player, {"t": "duel", "op": "reported", "party": pid})]

    def tick(self):
        """The duels to settle now: one report for FORFEIT_WAIT seconds and
        the other not playing (gone, or out of the game without a word), one
        report for SETTLE_MAX seconds whatever the other does, a game of
        GAME_MAX without reports (nothing), a result the database refused
        (again). And the results older than KEEP leave memory.
        [(player, message)]."""
        now = self.wall()
        notes = []
        for pid, d in list(self.games.items()):
            if d["done"]:
                if now - d["at"] > KEEP:
                    del self.games[pid]
                continue
            if d.get("retry") and now < d["retry"]:
                continue
            if len(d["reports"]) == 2:
                notes += self._settle(pid, d)
            elif len(d["reports"]) == 1:
                (cab, rep), = d["reports"].items()
                other = self.hub.players.get(d["p2"] if cab == d["p1"] else d["p1"])
                gone = other is None or other.info.get("state") != "playing"
                waited = now - rep["at"]
                if (gone and waited >= FORFEIT_WAIT) or waited >= SETTLE_MAX:
                    notes += self._settle(pid, d, playing=not gone)
            elif now - d["started"] > GAME_MAX:
                notes += self._settle(pid, d)
        return notes

    def _quiet(self, d, cab, end):
        """Whether a cabinet's connection went silent around the game's end
        (True or False); None when its report did not keep the beat."""
        rep = d["reports"].get(cab)
        if rep is None or rep.get("beat") is None or rep["beat"] > BEAT_MAX:
            return None
        return any(s <= end + SILENCE_AFTER and e >= end - SILENCE_BEFORE for s, e in d["silences"].get(cab, []))

    def _settle(self, pid, d, playing=False):
        """The result of a duel: what counted (the matches, both records, the
        ledger and the duel in one transaction), told to both. playing: the
        one without a report was still in a game SETTLE_MAX after the other's."""
        now = self.wall()
        ra, rb = d["reports"].get(d["p1"]), d["reports"].get(d["p2"])
        found, status, why, blame, forfeit, same, a, b = [], "nothing", None, None, None, [], [], []
        if ra is not None and rb is not None:
            a, b = ra["fights"], rb["fights"]
            same = agreed(a, b)
            if len(same) < min(len(a), len(b)):
                why = "disagree"            # (one with more fights is only one that left later)
            bad = proof(d.get("emu"), ra, rb)
            if bad:
                status = why = bad
            else:
                found = matches_of(same, d["ft"])
                status = "counted" if found else "nothing"
                end = min(ra["ended"], rb["ended"])
                left, blamed = who_left(ra, rb, (self._quiet(d, d["p1"], end), self._quiet(d, d["p2"], end)))
                if blamed and left is None:
                    why = why or "claims"
                forfeit = self._forfeit(d, same, left, end)
        elif ra is not None or rb is not None:
            # One report only: the other went silent. Only the series it left halfway.
            mine = ra or rb
            side = 1 if ra is not None else 2
            a = b = same = mine["fights"]
            if mine["quit"] == "me":
                left = side
            elif mine["quit"] == "them":
                left = 3 - side
            else:
                left = side if playing else 3 - side      # (the other's game went on: this one left it)
            if d.get("emu") in LOCKSTEP and not mine["check"]:
                left = None                                # (a lockstep one needs the sums of who tells it)
            forfeit = self._forfeit(d, same, left, mine["ended"])
            why, blame = "silent", d["p2"] if side == 1 else d["p1"]
        else:
            why = "silent"                                 # nobody reported in GAME_MAX
        if forfeit is not None:
            found, status = found + [forfeit[0]], "counted"
            forfeit = blame = forfeit[1]
            if why == "silent":
                why = None                                 # (it counted: who left lost it)
        room = max(0, PAIR_DAY_MAX - self.store.pair_since(d["p1"], d["p2"], now - 86400))
        if len(found) > room:
            found, status = found[:room], "cap"
            forfeit = None                                 # (it was the last one: cut)
        msg = {"t": "duel", "op": "result", "party": pid, "game": d["game"], "ft": d["ft"], "p1": d["p1"],
               "p2": d["p2"], "matches": [], "agreed": len(same), "fights": max(len(a), len(b)),
               "status": status, "forfeit": forfeit}
        try:
            with self.store.transaction():
                for i, (side, s1, s2) in enumerate(found):
                    winner = d["p1"] if side == 1 else d["p2"]
                    left = forfeit if forfeit is not None and i == len(found) - 1 else None
                    match = self.store.add_match(d["game"], d["p1"], d["p2"], winner, s1, s2, forfeit=left)
                    if self.ledger is not None:
                        self.ledger.append(dict(match, ft=d["ft"],
                                                builds=[(ra or {}).get("build"), (rb or {}).get("build")]))
                    item = {"winner": winner, "score": [s1, s2]}
                    if left is not None:
                        item["forfeit"] = left
                    msg["matches"].append(item)
                d.update(done=now, at=now, status=status, why=why, blame=blame, result=msg)
                self.save(pid, d)
        except Exception:
            log.exception("duel %s: its result was not written, again in %d s", pid, RETRY)
            d.update(done=None, status=None, why=None, blame=None, result=None, retry=now + RETRY)
            return []
        d.pop("retry", None)
        for cab in (d["p1"], d["p2"]):
            if self.playing_in.get(cab) == pid:
                del self.playing_in[cab]
        notes = []
        for cab in (d["p1"], d["p2"]):
            p = self.hub.players.get(cab)
            if p is not None and d["reports"]:
                notes.append((p, msg))
                if msg["matches"]:
                    notes += self.after(p)
        return notes

    def _forfeit(self, d, fights, left, end):
        """(the match, the id of who left) of a duel left halfway, or None."""
        if left is None or end - d["started"] < MIN_PLAY:
            return None
        match = forfeit_of(fights, d["ft"], left)
        if match is None:
            return None
        return match, d["p1"] if left == 1 else d["p2"]

    def rematch(self, player, pid):
        """Asks for a rematch of a duel; both asked: the duel again, sides swapped."""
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
        d["at"] = self.wall()
        if d["rematch"] != {d["p1"], d["p2"]}:
            return [(other, {"t": "duel", "op": "rematch", "party": pid, "from": player.public()}),
                    (player, {"t": "duel", "op": "rematch-sent", "party": pid})]
        d["rematch"] = set()                    # (the reports of this one may still be coming)
        first, second = self.hub.players[d["p2"]], self.hub.players[d["p1"]]     # the sides swapped
        return self.duels.duel(first, second, d["game"], d["ft"])
