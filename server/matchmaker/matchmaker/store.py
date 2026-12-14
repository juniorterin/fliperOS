"""The matchmaker's database (SQLite in WAL mode, on the Coolify volume).

Phase 1 keeps the cabinets (by the hash of their secret, never the secret),
their NICK#tag, the bans, and when new identities were made from an address
(a limit against making accounts in a loop). Phase 2 adds the relay
credentials handed out (turn.py: the month's count against the cap) and
the last game each cabinet played (the card a host sees before letting it
into a party), with the history of its last HISTORY_MAX different games
online (the Matchmaker's RECENT).

FairPlay v2 adds bans with an end (until; none: for good), the reports one
player makes of another it played, the admin's blocked words (more of the
nickname filter, identity.py), a nickname the admin forced on a cabinet
(nick_lock: it plays with that one whatever its cabinet name), and the
player who left a match that it lost by that (matches.forfeit).

The admin area (adminweb.py) adds what its charts need: each connection
(sessions), the online count once a minute (samples, SAMPLES_DAYS), each
party (party_log: game, who came, whether it played) and what the admins did
(admin_log). The sign-ups' addresses go after SIGNUPS_DAYS.

FairPlay v3 keeps each duel (results.py) from its game's start to its result
(duels: a deploy of the server no longer loses the ones being played), and
DUEL_DAYS after it: why one did not count, for the admin. The machines a
cabinet connected from (cabinet_hw: an HMAC of the hash of each network card,
never the card's address) let a ban hold the machine too (bans_hw), and cap the
identities one machine makes. A match counts in one transaction (the match,
both records, the ledger entry, the duel), and integrity() checks every day
that the ledger and the records still add up.
"""
import contextlib
import json
import sqlite3
import threading
import time

from . import identity

RECENT_MATCHES = 8      # the last matches everyone sees (recent_matches)
HISTORY_MAX = 50        # the games of a cabinet's history online (the Matchmaker's RECENT)
DUEL_DAYS = 30          # days a duel stays after its result (the admin's FairPlay, a report of who played it)
HW_DAYS = 30            # ... and how far back the identities a machine made count (HW_SIGNUPS)
HW_SIGNUPS = 3          # new identities one machine may make in HW_DAYS days

SCHEMA = """
CREATE TABLE IF NOT EXISTS cabinets (
    id INTEGER PRIMARY KEY,
    key_hash TEXT NOT NULL UNIQUE,
    nick TEXT NOT NULL,
    tag TEXT NOT NULL,
    created REAL NOT NULL,
    last_seen REAL NOT NULL,
    UNIQUE (nick, tag)
);
CREATE TABLE IF NOT EXISTS bans (
    key_hash TEXT PRIMARY KEY,
    reason TEXT NOT NULL,
    created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS signups (
    ip TEXT NOT NULL,
    at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS signups_ip ON signups (ip, at);
CREATE TABLE IF NOT EXISTS profiles (
    cabinet_id INTEGER PRIMARY KEY REFERENCES cabinets (id),
    version INTEGER NOT NULL,
    record TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS turn (
    username TEXT PRIMARY KEY,
    cabinet_id INTEGER NOT NULL,
    month TEXT NOT NULL,
    bytes INTEGER NOT NULL,
    reported INTEGER NOT NULL DEFAULT 0,
    at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS played (
    cabinet_id INTEGER PRIMARY KEY REFERENCES cabinets (id),
    game TEXT NOT NULL,
    at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS history (
    cabinet_id INTEGER NOT NULL REFERENCES cabinets (id),
    game TEXT NOT NULL,
    at REAL NOT NULL,
    PRIMARY KEY (cabinet_id, game)
);
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY,
    game TEXT NOT NULL,
    p1 INTEGER NOT NULL REFERENCES cabinets (id),
    p2 INTEGER NOT NULL REFERENCES cabinets (id),
    winner INTEGER NOT NULL REFERENCES cabinets (id),
    score1 INTEGER NOT NULL,
    score2 INTEGER NOT NULL,
    at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS matches_pair ON matches (p1, p2);
CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY,
    prev TEXT NOT NULL,
    hash TEXT NOT NULL,
    match TEXT NOT NULL,
    sig TEXT NOT NULL,
    at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY,
    reporter INTEGER NOT NULL REFERENCES cabinets (id),
    target INTEGER NOT NULL REFERENCES cabinets (id),
    reason TEXT NOT NULL,
    game TEXT,
    at REAL NOT NULL,
    closed REAL
);
CREATE INDEX IF NOT EXISTS reports_target ON reports (target, at);
CREATE INDEX IF NOT EXISTS reports_reporter ON reports (reporter, at);
CREATE TABLE IF NOT EXISTS words (
    word TEXT PRIMARY KEY,
    at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS turn_month ON turn (month);
CREATE INDEX IF NOT EXISTS turn_cabinet ON turn (cabinet_id, at);
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY,
    cabinet_id INTEGER NOT NULL REFERENCES cabinets (id),
    start REAL NOT NULL,
    end REAL,
    conn TEXT
);
CREATE INDEX IF NOT EXISTS sessions_start ON sessions (start);
CREATE INDEX IF NOT EXISTS sessions_cabinet ON sessions (cabinet_id, start);
CREATE TABLE IF NOT EXISTS samples (
    at REAL PRIMARY KEY,
    online INTEGER NOT NULL,
    playing INTEGER NOT NULL,
    looking INTEGER NOT NULL,
    parties INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS party_log (
    id INTEGER PRIMARY KEY,
    game TEXT NOT NULL,
    emu TEXT,
    ft INTEGER,
    max INTEGER NOT NULL,
    host INTEGER NOT NULL,
    members TEXT NOT NULL,
    opened REAL NOT NULL,
    closed REAL,
    peak INTEGER NOT NULL DEFAULT 1,
    played INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS party_log_opened ON party_log (opened);
CREATE TABLE IF NOT EXISTS installs (
    id TEXT PRIMARY KEY,
    first REAL NOT NULL,
    last REAL NOT NULL,
    seq INTEGER NOT NULL,
    reports INTEGER NOT NULL DEFAULT 1,
    version TEXT,
    level INTEGER,
    base INTEGER,
    hold INTEGER,
    country TEXT,
    gpu TEXT,
    driver TEXT,
    monitor TEXT,
    frontend TEXT,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS installs_last ON installs (last);
CREATE TABLE IF NOT EXISTS install_days (
    day TEXT NOT NULL,
    id TEXT NOT NULL,
    version TEXT,
    level INTEGER,
    country TEXT,
    PRIMARY KEY (day, id)
);
CREATE TABLE IF NOT EXISTS game_days (
    day TEXT NOT NULL,
    system TEXT NOT NULL,
    emu TEXT NOT NULL,
    core TEXT NOT NULL,
    game TEXT NOT NULL,
    plays INTEGER NOT NULL,
    seconds INTEGER NOT NULL,
    cabinets INTEGER NOT NULL,
    PRIMARY KEY (day, system, emu, core, game)
);
CREATE TABLE IF NOT EXISTS perf_days (
    day TEXT NOT NULL,
    emu TEXT NOT NULL,
    core TEXT NOT NULL,
    game TEXT NOT NULL,
    gpu TEXT NOT NULL,
    seconds REAL NOT NULL,
    fps_sum REAL NOT NULL,
    hz_sum REAL NOT NULL,
    slow_seconds REAL NOT NULL,
    PRIMARY KEY (day, emu, core, game, gpu)
);
CREATE TABLE IF NOT EXISTS telegram_days (
    day TEXT PRIMARY KEY,
    members INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS admin_log (
    id INTEGER PRIMARY KEY,
    at REAL NOT NULL,
    who TEXT NOT NULL,
    op TEXT NOT NULL,
    target TEXT,
    detail TEXT
);
CREATE TABLE IF NOT EXISTS duels (
    party TEXT PRIMARY KEY,
    game TEXT NOT NULL,
    emu TEXT,
    ft INTEGER NOT NULL,
    p1 INTEGER NOT NULL,
    p2 INTEGER NOT NULL,
    started REAL NOT NULL,
    at REAL NOT NULL,
    data TEXT NOT NULL,
    done REAL,
    status TEXT,
    why TEXT,
    blame INTEGER
);
CREATE INDEX IF NOT EXISTS duels_p1 ON duels (p1, started);
CREATE INDEX IF NOT EXISTS duels_p2 ON duels (p2, started);
CREATE INDEX IF NOT EXISTS duels_done ON duels (done);
CREATE TABLE IF NOT EXISTS cabinet_hw (
    hw TEXT NOT NULL,
    cabinet_id INTEGER NOT NULL,
    first REAL NOT NULL,
    last REAL NOT NULL,
    PRIMARY KEY (hw, cabinet_id)
);
CREATE INDEX IF NOT EXISTS cabinet_hw_cabinet ON cabinet_hw (cabinet_id);
CREATE TABLE IF NOT EXISTS bans_hw (
    hw TEXT PRIMARY KEY,
    cabinet_id INTEGER,
    reason TEXT NOT NULL,
    created REAL NOT NULL,
    until REAL
);
CREATE TABLE IF NOT EXISTS netstats (
    id INTEGER PRIMARY KEY,
    at REAL NOT NULL,
    cabinet_id INTEGER NOT NULL,
    game TEXT,
    party INTEGER,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS netstats_at ON netstats (at);
CREATE INDEX IF NOT EXISTS netstats_cabinet ON netstats (cabinet_id, at);
CREATE TABLE IF NOT EXISTS netlogs (
    key TEXT PRIMARY KEY,
    at REAL NOT NULL,
    cabinet_id INTEGER NOT NULL,
    game TEXT,
    size INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS netlogs_at ON netlogs (at);
"""
NETSTATS_DAYS = 30          # how a party game's network went (waits, ping, path), for the admin
SAMPLES_DAYS = 400          # the online samples (one a minute) kept for the admin's charts
SIGNUPS_DAYS = 7            # the address of a new identity is only needed for the hourly limit
INSTALL_DAYS = 400          # an install whose usage report stopped this long ago leaves `installs`
# Columns that came after a table was made: (table, column, declaration).
COLUMNS = (("bans", "until", "REAL"), ("cabinets", "nick_lock", "TEXT"), ("matches", "forfeit", "INTEGER"),
           ("installs", "inst", "TEXT"), ("installs", "reinstalls", "INTEGER NOT NULL DEFAULT 0"),
           ("cabinets", "country", "TEXT"))
REPORT_REASONS = ("cheat", "quit", "name")
REPORTS_DAY = 10            # reports one player may make in a day
REPORT_DAYS = 30            # how far back a player's reports count (its standing)
WARNED = 3                  # different players who reported one: it is WARNED (the admin looks)


class Store:
    def __init__(self, path, clock=time.time):
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        if path != ":memory:":
            self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        for table, column, decl in COLUMNS:
            have = {r["name"] for r in self.db.execute("PRAGMA table_info(%s)" % table)}
            if column not in have:
                self.db.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table, column, decl))
        # Re-entrant: a transaction() holds it while the methods it calls take it again.
        self.lock = threading.RLock()
        self.clock = clock

    @contextlib.contextmanager
    def transaction(self):
        """All or nothing: the methods called inside take part in one
        transaction (BEGIN IMMEDIATE ... COMMIT; an exception rolls it back)."""
        with self.lock:
            if self.db.in_transaction:
                yield                       # (inside one already: part of it)
                return
            self.db.execute("BEGIN IMMEDIATE")
            try:
                yield
            except BaseException:
                self.db.execute("ROLLBACK")
                raise
            self.db.execute("COMMIT")

    def find(self, khash):
        return self.db.execute("SELECT * FROM cabinets WHERE key_hash = ?", (khash,)).fetchone()

    def banned(self, khash):
        """The ban in force of a key ({"reason", "until"}; until None: for good), or None."""
        row = self.db.execute("SELECT reason, until FROM bans WHERE key_hash = ?", (khash,)).fetchone()
        if row is None or (row["until"] is not None and row["until"] <= self.clock()):
            return None
        return {"reason": row["reason"], "until": row["until"]}

    def ban(self, khash, reason, until=None):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO bans (key_hash, reason, created, until) VALUES (?, ?, ?, ?)",
                            (khash, reason, self.clock(), until))

    def unban(self, khash):
        """The ban of a key out, and the bans of the machines it was made on."""
        with self.lock:
            row = self.find(khash)
            if row is not None:
                self.db.execute("DELETE FROM bans_hw WHERE cabinet_id = ?", (row["id"],))
            return self.db.execute("DELETE FROM bans WHERE key_hash = ?", (khash,)).rowcount == 1

    # -- The machines (FairPlay v3): what a ban holds besides the key --
    def hw_seen(self, cab_id, machines):
        """The machines (HMACs, app.py) a cabinet connected from now."""
        now = self.clock()
        with self.lock:
            for hw in machines:
                self.db.execute("INSERT INTO cabinet_hw VALUES (?, ?, ?, ?) "
                                "ON CONFLICT (hw, cabinet_id) DO UPDATE SET last = ?", (hw, cab_id, now, now, now))

    def machines(self, cab_id):
        return [r["hw"] for r in self.db.execute("SELECT hw FROM cabinet_hw WHERE cabinet_id = ? ORDER BY first",
                                                 (cab_id,))]

    def ban_machines(self, cab_id, reason, until=None):
        """The machines a cabinet connected from banned with it (the same end)."""
        with self.lock:
            for hw in self.machines(cab_id):
                self.db.execute("INSERT OR REPLACE INTO bans_hw (hw, cabinet_id, reason, created, until) "
                                "VALUES (?, ?, ?, ?, ?)", (hw, cab_id, reason, self.clock(), until))

    def hw_banned(self, machines):
        """The ban in force on one of these machines ({"reason", "until"}), or None."""
        for hw in machines:
            row = self.db.execute("SELECT reason, until FROM bans_hw WHERE hw = ?", (hw,)).fetchone()
            if row is not None and (row["until"] is None or row["until"] > self.clock()):
                return {"reason": row["reason"], "until": row["until"]}
        return None

    def hw_signups(self, machines, days=HW_DAYS):
        """The identities made in the last days on one of these machines."""
        if not machines:
            return 0
        marks = ",".join("?" * len(machines))
        return self.db.execute("SELECT COUNT(DISTINCT c.id) FROM cabinet_hw h JOIN cabinets c ON c.id = h.cabinet_id "
                               "WHERE h.hw IN (%s) AND c.created > ?" % marks,
                               tuple(machines) + (self.clock() - days * 86400,)).fetchone()[0]

    def siblings(self, cab_id):
        """The other cabinets (ids) seen on one of this one's machines."""
        return [r[0] for r in self.db.execute(
            "SELECT DISTINCT b.cabinet_id FROM cabinet_hw a JOIN cabinet_hw b ON a.hw = b.hw "
            "WHERE a.cabinet_id = ? AND b.cabinet_id != ? ORDER BY b.cabinet_id", (cab_id, cab_id))]

    # -- FairPlay v2: the admin's words, the forced nickname, the reports --
    def words(self):
        return [r["word"] for r in self.db.execute("SELECT word FROM words ORDER BY word")]

    def add_word(self, word):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO words VALUES (?, ?)", (word.upper(), self.clock()))

    def del_word(self, word):
        with self.lock:
            return self.db.execute("DELETE FROM words WHERE word = ?", (word.upper(),)).rowcount == 1

    def lock_nick(self, cab_id, nick):
        """The nickname a cabinet plays with whatever it says (None: its own
        again, on its next connection). (nick, tag), or None: no such cabinet."""
        with self.lock:
            row = self.db.execute("SELECT * FROM cabinets WHERE id = ?", (cab_id,)).fetchone()
            if row is None:
                return None
            tag = row["tag"]
            if nick:
                taken = self.db.execute("SELECT id FROM cabinets WHERE nick = ? AND tag = ? AND id != ?",
                                        (nick, tag, cab_id)).fetchone()
                if taken:
                    tag = self._free_tag(row["key_hash"], nick, cab_id)
                self.db.execute("UPDATE cabinets SET nick = ?, tag = ?, nick_lock = ? WHERE id = ?",
                                (nick, tag, nick, cab_id))
            else:
                self.db.execute("UPDATE cabinets SET nick_lock = NULL WHERE id = ?", (cab_id,))
            return (nick or row["nick"]), tag

    def add_report(self, reporter, target, reason, game=None):
        """One player reports another: "sent", "again" (it did today already)
        or "limit" (REPORTS_DAY reports today)."""
        with self.lock:
            day = self.clock() - 86400
            again = self.db.execute("SELECT 1 FROM reports WHERE reporter = ? AND target = ? AND at > ?",
                                    (reporter, target, day)).fetchone()
            if again:
                return "again"
            n = self.db.execute("SELECT COUNT(*) FROM reports WHERE reporter = ? AND at > ?",
                                (reporter, day)).fetchone()[0]
            if n >= REPORTS_DAY:
                return "limit"
            self.db.execute("INSERT INTO reports (reporter, target, reason, game, at) VALUES (?, ?, ?, ?, ?)",
                            (reporter, target, reason, game, self.clock()))
            return "sent"

    def reporters(self, target, days=REPORT_DAYS):
        """How many different players reported one in the last days."""
        return self.db.execute("SELECT COUNT(DISTINCT reporter) FROM reports WHERE target = ? AND at > ?",
                               (target, self.clock() - days * 86400)).fetchone()[0]

    def standing(self, cab_id):
        """The FairPlay standing: "warned" (WARNED players reported it in
        REPORT_DAYS days), "new" (under 10 matches) or "good"."""
        if self.reporters(cab_id) >= WARNED:
            return "warned"
        n = self.db.execute("SELECT COUNT(*) FROM matches WHERE p1 = ? OR p2 = ?", (cab_id, cab_id)).fetchone()[0]
        return "new" if n < 10 else "good"

    def close_reports(self, target=None, ids=()):
        """The admin read them: closed (all of a player, or by id). How many."""
        with self.lock:
            now = self.clock()
            if target is not None:
                return self.db.execute("UPDATE reports SET closed = ? WHERE target = ? AND closed IS NULL",
                                       (now, target)).rowcount
            return sum(self.db.execute("UPDATE reports SET closed = ? WHERE id = ? AND closed IS NULL",
                                       (now, i)).rowcount for i in ids)

    def signups_since(self, ip, seconds):
        row = self.db.execute("SELECT COUNT(*) FROM signups WHERE ip = ? AND at > ?",
                              (ip, self.clock() - seconds)).fetchone()
        return row[0]

    def _free_tag(self, khash, nick, own_id=None):
        for tag in identity.tags_for(khash):
            row = self.db.execute("SELECT id FROM cabinets WHERE nick = ? AND tag = ?", (nick, tag)).fetchone()
            if row is None or row["id"] == own_id:
                return tag

    def register(self, khash, nick, ip=""):
        """A new cabinet: its tag is the first free one for this nickname."""
        with self.lock:
            now = self.clock()
            self.db.execute("BEGIN IMMEDIATE")
            try:
                tag = self._free_tag(khash, nick)
                cur = self.db.execute(
                    "INSERT INTO cabinets (key_hash, nick, tag, created, last_seen) VALUES (?, ?, ?, ?, ?)",
                    (khash, nick, tag, now, now))
                self.db.execute("INSERT INTO signups VALUES (?, ?)", (ip, now))
                self.db.execute("COMMIT")
            except Exception:
                self.db.execute("ROLLBACK")
                raise
            return cur.lastrowid, nick, tag

    def record(self, cab_id):
        """(version, {game: {"w": n, "l": n}}) of a cabinet; (1, {}) before any match."""
        import json
        row = self.db.execute("SELECT version, record FROM profiles WHERE cabinet_id = ?", (cab_id,)).fetchone()
        return (row["version"], json.loads(row["record"])) if row else (1, {})

    def add_result(self, cab_id, game, won):
        """One more win or loss in a game: the version goes up (phase 3 calls it
        once both cabinets agree on the result)."""
        import json
        with self.lock:
            version, rec = self.record(cab_id)
            r = rec.setdefault(game, {"w": 0, "l": 0})
            r["w" if won else "l"] += 1
            self.db.execute("INSERT OR REPLACE INTO profiles VALUES (?, ?, ?)",
                            (cab_id, version + 1, json.dumps(rec, sort_keys=True)))
            return version + 1, rec

    def add_match(self, game, p1, p2, winner, score1, score2, forfeit=None):
        """A duel's match both cabinets agreed on (results.py): in the matches
        table (the score between two players) and in both records. forfeit:
        the one who left it halfway (and lost it by that)."""
        with self.lock:
            at = self.clock()
            cur = self.db.execute("INSERT INTO matches (game, p1, p2, winner, score1, score2, at, forfeit) "
                                  "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                                  (game, p1, p2, winner, score1, score2, at, forfeit))
        self.add_result(p1, game, winner == p1)
        self.add_result(p2, game, winner == p2)
        out = {"id": cur.lastrowid, "game": game, "p1": p1, "p2": p2, "winner": winner,
               "score": [score1, score2], "at": round(at, 3)}
        if forfeit is not None:
            out["forfeit"] = forfeit
        return out

    def pair_since(self, a, b, since):
        """The matches between two players since a time (the daily cap of results.py)."""
        row = self.db.execute("SELECT COUNT(*) AS n FROM matches WHERE ((p1 = ? AND p2 = ?) OR (p1 = ? AND p2 = ?)) "
                              "AND at >= ?", (a, b, b, a, since)).fetchone()
        return row["n"]

    # -- The duels (results.py): from the game's start to the result, and DUEL_DAYS after --
    DUEL_FIELDS = ("game", "emu", "ft", "p1", "p2", "started", "at", "done", "status", "why", "blame")

    def duel_put(self, pid, d):
        """A duel as results.py keeps it: its reports and silences by cabinet id."""
        data = {"reports": [[k, v] for k, v in d["reports"].items()],
                "silences": [[k, v] for k, v in d.get("silences", {}).items()], "result": d.get("result")}
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO duels (party, %s, data) VALUES (?, %s, ?)"
                            % (", ".join(self.DUEL_FIELDS), ", ".join("?" * len(self.DUEL_FIELDS))),
                            (pid,) + tuple(d.get(k) for k in self.DUEL_FIELDS) + (json.dumps(data, sort_keys=True),))

    def _duel(self, row):
        data = json.loads(row["data"])
        d = {k: row[k] for k in self.DUEL_FIELDS}
        d.update(reports={int(k): v for k, v in data.get("reports", [])},
                 silences={int(k): v for k, v in data.get("silences", [])}, result=data.get("result"))
        return d

    def duel_get(self, pid):
        row = self.db.execute("SELECT * FROM duels WHERE party = ?", (pid,)).fetchone()
        return self._duel(row) if row else None

    def duels_since(self, since):
        """[(party, duel)]: the ones without a result and the ones with one since a time."""
        return [(r["party"], self._duel(r)) for r in
                self.db.execute("SELECT * FROM duels WHERE done IS NULL OR done >= ?", (since,))]

    def duel_between(self, a, b, since):
        """Two players met in a duel's game since a time (counted or not)."""
        return self.db.execute("SELECT 1 FROM duels WHERE ((p1 = ? AND p2 = ?) OR (p1 = ? AND p2 = ?)) "
                               "AND started >= ? LIMIT 1", (a, b, b, a, since)).fetchone() is not None

    def fairplay_stats(self, cab_id, days=DUEL_DAYS):
        """The admin's FairPlay of a cabinet in the last days: its duels, how
        many counted, the ones that did not (why: builds, desync, proof,
        disagree, claims, silent) and with how many different players, the
        ones it went silent in, the ones it left halfway and lost."""
        since = self.clock() - days * 86400
        rows = self.db.execute("SELECT * FROM duels WHERE (p1 = ? OR p2 = ?) AND done IS NOT NULL AND started >= ?",
                               (cab_id, cab_id, since)).fetchall()
        why, rivals, silent = {}, set(), 0
        for r in rows:
            if not r["why"]:
                continue
            if r["why"] == "silent":
                silent += r["blame"] == cab_id          # (the other's silence is not this one's doing)
                if r["blame"] != cab_id:
                    continue
            why[r["why"]] = why.get(r["why"], 0) + 1
            rivals.add(r["p2"] if r["p1"] == cab_id else r["p1"])
        left = self.db.execute("SELECT COUNT(*) FROM matches WHERE forfeit = ? AND at >= ?",
                               (cab_id, since)).fetchone()[0]
        return {"days": days, "duels": len(rows), "counted": sum(r["status"] in ("counted", "cap") for r in rows),
                "not_counted": why, "rivals": len(rivals), "silent": silent, "left": left}

    # -- Integrity (once a day, app.py): the records and the ledger add up --
    def record_drift(self, most=20):
        """The records (profiles) that are not what the matches add up to:
        [{"id", "game", "have", "want"}], at most `most`."""
        want = {}
        for r in self.db.execute("SELECT game, p1, p2, winner FROM matches"):
            for cab in (r["p1"], r["p2"]):
                wl = want.setdefault(cab, {}).setdefault(r["game"], {"w": 0, "l": 0})
                wl["w" if r["winner"] == cab else "l"] += 1
        have = {r["cabinet_id"]: json.loads(r["record"]) for r in self.db.execute("SELECT * FROM profiles")}
        zero = {"w": 0, "l": 0}
        out = []
        for cab in sorted(set(want) | set(have)):
            mine, should = have.get(cab, {}), want.get(cab, {})
            for game in sorted(set(mine) | set(should)):
                a = dict(zero, **(mine.get(game) or {}))
                b = should.get(game, zero)
                if (a["w"], a["l"]) != (b["w"], b["l"]):
                    out.append({"id": cab, "game": game, "have": a, "want": b})
        return out[:most]

    def ledger_gaps(self, most=20):
        """The matches since the ledger began that have no entry in it (ids)."""
        ids = set()
        for r in self.db.execute("SELECT match FROM ledger"):
            mid = json.loads(r["match"]).get("id")
            if isinstance(mid, int):
                ids.add(mid)
        if not ids:
            return []
        rows = self.db.execute("SELECT id FROM matches WHERE id >= ? ORDER BY id", (min(ids),))
        return [r["id"] for r in rows if r["id"] not in ids][:most]

    def row(self, cab_id):
        return self.db.execute("SELECT * FROM cabinets WHERE id = ?", (cab_id,)).fetchone()

    def played(self, cab_id, game):
        """The game a cabinet started playing now (its last game), at the top
        of its history; the history keeps the HISTORY_MAX newest games."""
        now = self.clock()
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO played VALUES (?, ?, ?)", (cab_id, game, now))
            self.db.execute("INSERT OR REPLACE INTO history VALUES (?, ?, ?)", (cab_id, game, now))
            self.db.execute("DELETE FROM history WHERE cabinet_id = ? AND game NOT IN "
                            "(SELECT game FROM history WHERE cabinet_id = ? ORDER BY at DESC LIMIT ?)",
                            (cab_id, cab_id, HISTORY_MAX))

    def head_to_head(self, a, b):
        """[wins of a against b, wins of b against a] in the duels between the two."""
        rows = self.db.execute("SELECT winner, COUNT(*) AS n FROM matches WHERE (p1 = ? AND p2 = ?) OR "
                               "(p1 = ? AND p2 = ?) GROUP BY winner", (a, b, b, a)).fetchall()
        won = {r["winner"]: r["n"] for r in rows}
        return [won.get(a, 0), won.get(b, 0)]

    def add_netstats(self, cab_id, game, party, data):
        """How the network went in one party game of this cabinet (app.clean_netstats)."""
        with self.lock:
            self.db.execute("INSERT INTO netstats (at, cabinet_id, game, party, data) VALUES (?, ?, ?, ?, ?)",
                            (self.clock(), cab_id, game, party, json.dumps(data, sort_keys=True)))

    def netstats(self, cab_id=None, limit=30):
        """The newest network summaries, of one cabinet or of all: dicts with
        at, cabinet_id, game, party and data."""
        where, args = ("WHERE cabinet_id = ?", (cab_id,)) if cab_id is not None else ("", ())
        rows = self.db.execute("SELECT at, cabinet_id, game, party, data FROM netstats %s ORDER BY at DESC, id DESC "
                               "LIMIT ?" % where, args + (limit,)).fetchall()
        return [dict(r, data=json.loads(r["data"])) for r in rows]

    # -- A party game's whole lockstep log (netlogs.py: the file; here, whose and when) --
    def add_netlog(self, key, cab_id, game, size):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO netlogs (key, at, cabinet_id, game, size) VALUES (?, ?, ?, ?, ?)",
                            (key, self.clock(), cab_id, game, size))

    def netlog_owner(self, key):
        row = self.db.execute("SELECT cabinet_id FROM netlogs WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    def netlogs(self, cab_id=None, limit=30):
        """The newest logs, of one cabinet or of all: dicts with key, at,
        cabinet_id, game, size and party (that of the game's netstats, if any)."""
        where, args = ("WHERE l.cabinet_id = ?", (cab_id,)) if cab_id is not None else ("", ())
        rows = self.db.execute(
            "SELECT l.key, l.at, l.cabinet_id, l.game, l.size, (SELECT n.party FROM netstats n WHERE n.cabinet_id = "
            "l.cabinet_id AND json_extract(n.data, '$.log') = l.key) AS party FROM netlogs l %s "
            "ORDER BY l.at DESC LIMIT ?" % where, args + (limit,)).fetchall()
        return [dict(r) for r in rows]

    def netlog_keys(self):
        return [r[0] for r in self.db.execute("SELECT key FROM netlogs")]

    def netlogs_bytes(self):
        return self.db.execute("SELECT COALESCE(SUM(size), 0) FROM netlogs").fetchone()[0]

    def netlogs_prune(self, days):
        """Forgets the logs `days` old: their keys (the files go too, netlogs.py)."""
        with self.lock:
            old = self.clock() - days * 86400
            keys = [r[0] for r in self.db.execute("SELECT key FROM netlogs WHERE at < ?", (old,))]
            self.db.execute("DELETE FROM netlogs WHERE at < ?", (old,))
        return keys

    def history(self, cab_id):
        """The different games a cabinet played online, the newest first (at most HISTORY_MAX)."""
        rows = self.db.execute("SELECT game FROM history WHERE cabinet_id = ? ORDER BY at DESC LIMIT ?",
                               (cab_id, HISTORY_MAX)).fetchall()
        return [r["game"] for r in rows]

    def recent_matches(self, count=RECENT_MATCHES):
        """The last matches that counted, of everyone, the newest first: the
        ticker on the cabinets' marquee (fliperos-dmd-mm ticker). (last id, [{game,
        p1, p2 (nicknames), score}])."""
        rows = self.db.execute("SELECT m.id, m.game, a.nick AS n1, b.nick AS n2, m.score1, m.score2 FROM matches m "
                               "JOIN cabinets a ON a.id = m.p1 JOIN cabinets b ON b.id = m.p2 "
                               "ORDER BY m.id DESC LIMIT ?", (count,)).fetchall()
        return (rows[0]["id"] if rows else 0,
                [{"game": r["game"], "p1": r["n1"], "p2": r["n2"], "score": [r["score1"], r["score2"]]} for r in rows])

    def last_played(self, cab_id):
        """(game, when) of the last game a cabinet played, or None."""
        row = self.db.execute("SELECT game, at FROM played WHERE cabinet_id = ?", (cab_id,)).fetchone()
        return (row["game"], row["at"]) if row else None

    def seen(self, cab_id, nick):
        """A cabinet that came back: last_seen, and the new nickname if it
        changed (the tag stays unless another cabinet has it with that name).
        A nickname the admin forced (nick_lock) wins over the one it says."""
        with self.lock:
            row = self.db.execute("SELECT * FROM cabinets WHERE id = ?", (cab_id,)).fetchone()
            nick = row["nick_lock"] or nick
            tag = row["tag"]
            if nick != row["nick"]:
                taken = self.db.execute("SELECT id FROM cabinets WHERE nick = ? AND tag = ? AND id != ?",
                                        (nick, tag, cab_id)).fetchone()
                if taken:
                    tag = self._free_tag(row["key_hash"], nick, cab_id)
            self.db.execute("UPDATE cabinets SET nick = ?, tag = ?, last_seen = ? WHERE id = ?",
                            (nick, tag, self.clock(), cab_id))
            return nick, tag

    def set_country(self, cab_id, country):
        """The country Cloudflare saw it connect from (CF-IPCountry, the
        admin's flag): the newest wins; the address itself is never kept."""
        if country:
            with self.lock:
                self.db.execute("UPDATE cabinets SET country = ? WHERE id = ?", (country, cab_id))

    # -- What the admin area charts (adminweb.py): connections, the online count, parties --
    def session_start(self, cab_id, conn=None):
        with self.lock:
            return self.db.execute("INSERT INTO sessions (cabinet_id, start, conn) VALUES (?, ?, ?)",
                                   (cab_id, self.clock(), conn)).lastrowid

    def session_end(self, sid):
        with self.lock:
            self.db.execute("UPDATE sessions SET end = ? WHERE id = ? AND end IS NULL", (self.clock(), sid))

    def close_open_sessions(self):
        """At start: the connections of a server that stopped end where its last sample was."""
        with self.lock:
            last = self.db.execute("SELECT MAX(at) FROM samples").fetchone()[0]
            self.db.execute("UPDATE sessions SET end = MAX(start, COALESCE(?, start)) WHERE end IS NULL", (last,))

    def sample(self, online, playing, looking, parties):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO samples VALUES (?, ?, ?, ?, ?)",
                            (self.clock(), online, playing, looking, parties))

    def party_opened(self, game, emu, ft, most, host):
        with self.lock:
            return self.db.execute("INSERT INTO party_log (game, emu, ft, max, host, members, opened) "
                                   "VALUES (?, ?, ?, ?, ?, ?, ?)",
                                   (game, emu, ft, most, host, json.dumps([host]), self.clock())).lastrowid

    def party_members(self, pid, members):
        with self.lock:
            row = self.db.execute("SELECT members, peak FROM party_log WHERE id = ?", (pid,)).fetchone()
            if row is None:
                return
            seen = json.loads(row["members"])
            seen += [m for m in members if m not in seen]
            self.db.execute("UPDATE party_log SET members = ?, peak = ? WHERE id = ?",
                            (json.dumps(seen), max(row["peak"], len(members)), pid))

    def party_played(self, pid):
        with self.lock:
            self.db.execute("UPDATE party_log SET played = 1 WHERE id = ?", (pid,))

    def party_closed(self, pid):
        with self.lock:
            self.db.execute("UPDATE party_log SET closed = ? WHERE id = ? AND closed IS NULL", (self.clock(), pid))

    def admin_log(self, who, op, target=None, detail=None):
        with self.lock:
            self.db.execute("INSERT INTO admin_log (at, who, op, target, detail) VALUES (?, ?, ?, ?, ?)",
                            (self.clock(), who, op, None if target is None else str(target),
                             None if detail is None else json.dumps(detail, sort_keys=True)))

    # -- The cabinets' daily usage report (usage.py) --
    def usage_report(self, r, country, today):
        """Keeps a cleaned report: "kept", or "again" (that seq came already).
        r["id"] is the row (the machine's, usage.Usage.take) and r["inst"] the
        install that sent it: another install on the row is the system put in
        again (reinstalls + 1, its seq starts over), and a machine's first
        report takes over the row its install had before machines came."""
        now = self.clock()
        inst = r.get("inst") or r["id"]
        gpu = next((g for g in r["hw"]["gpus"] if g.get("name")), {})
        data = {k: r[k] for k in ("hw", "video", "monitors", "pads", "storage", "extras", "custom_games", "features")}
        with self.lock:
            row = self.db.execute("SELECT seq, COALESCE(inst, id) inst FROM installs WHERE id = ?", (r["id"],)).fetchone()
            if row is None and inst != r["id"]:
                row = self.db.execute("SELECT seq, COALESCE(inst, id) inst FROM installs WHERE id = ?",
                                      (inst,)).fetchone()
                adopt = row is not None
            else:
                adopt = False
            again = row is not None and row["inst"] != inst
            if row is not None and not again and r["seq"] <= row["seq"]:
                return "again"
            self.db.execute("BEGIN IMMEDIATE")
            try:
                if adopt:
                    self.db.execute("UPDATE installs SET id = ? WHERE id = ?", (r["id"], inst))
                    self.db.execute("UPDATE OR REPLACE install_days SET id = ? WHERE id = ?", (r["id"], inst))
                if row is None:
                    self.db.execute("INSERT INTO installs (id, first, last, seq, data) VALUES (?, ?, ?, ?, '{}')",
                                    (r["id"], now, now, r["seq"]))
                self.db.execute("UPDATE installs SET inst = ?, reinstalls = reinstalls + ? WHERE id = ?",
                                (inst, 1 if again else 0, r["id"]))
                self.db.execute("UPDATE installs SET last = ?, seq = ?, reports = reports + ?, version = ?, level = ?, "
                                "base = ?, hold = ?, country = ?, gpu = ?, driver = ?, monitor = ?, frontend = ?, data = ? "
                                "WHERE id = ?",
                                (now, r["seq"], 0 if row is None else 1, r["version"], r["level"], r["base"],
                                 r["hold"], country, gpu.get("name"), gpu.get("driver"), r["video"].get("monitor"),
                                 r["features"].get("frontend") if isinstance(r["features"].get("frontend"), str)
                                 else None, json.dumps(data, sort_keys=True), r["id"]))
                for day in r["days"]:
                    self.db.execute("INSERT OR REPLACE INTO install_days VALUES (?, ?, ?, ?, ?)",
                                    (day, r["id"], r["version"], r["level"], country))
                gpu_name = gpu.get("name") or ""
                for p in r["plays"]:
                    self.db.execute("INSERT INTO game_days VALUES (?, ?, ?, ?, ?, ?, ?, 1) "
                                    "ON CONFLICT (day, system, emu, core, game) DO UPDATE SET plays = plays + ?, "
                                    "seconds = seconds + ?, cabinets = cabinets + 1",
                                    (today, p["system"], p["emu"], p["core"], p["game"], p["plays"], p["seconds"],
                                     p["plays"], p["seconds"]))
                    if p["fps"] is not None and p["fps_seconds"]:
                        s = p["fps_seconds"]
                        hz = p["hz"] if p["hz"] is not None else 0.0
                        self.db.execute("INSERT INTO perf_days VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
                                        "ON CONFLICT (day, emu, core, game, gpu) DO UPDATE SET seconds = seconds + ?, "
                                        "fps_sum = fps_sum + ?, hz_sum = hz_sum + ?, slow_seconds = slow_seconds + ?",
                                        (today, p["emu"], p["core"], p["game"], gpu_name, s, p["fps"] * s, hz * s,
                                         p["slow"], s, p["fps"] * s, hz * s, p["slow"]))
                self.db.execute("COMMIT")
            except Exception:
                self.db.execute("ROLLBACK")
                raise
        return "kept"

    def telegram_members(self, day, members):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO telegram_days VALUES (?, ?)", (day, members))

    def prune(self):
        """Once a day: the old samples, the addresses of old sign-ups, the
        installs silent for INSTALL_DAYS and the duels DUEL_DAYS old."""
        now = self.clock()
        with self.lock:
            self.db.execute("DELETE FROM installs WHERE last < ?", (now - INSTALL_DAYS * 86400,))
            self.db.execute("DELETE FROM samples WHERE at < ?", (now - SAMPLES_DAYS * 86400,))
            self.db.execute("DELETE FROM signups WHERE at < ?", (now - SIGNUPS_DAYS * 86400,))
            self.db.execute("UPDATE party_log SET closed = opened WHERE closed IS NULL AND opened < ?",
                            (now - 2 * 86400,))
            self.db.execute("DELETE FROM duels WHERE COALESCE(done, started) < ?", (now - DUEL_DAYS * 86400,))
            self.db.execute("DELETE FROM netstats WHERE at < ?", (now - NETSTATS_DAYS * 86400,))

    # -- The relay's credentials (turn.py) --
    def turn_bytes(self, month):
        row = self.db.execute("SELECT COALESCE(SUM(bytes), 0) FROM turn WHERE month = ?", (month,)).fetchone()
        return row[0]

    def turn_issued_since(self, cab_id, since):
        row = self.db.execute("SELECT COUNT(*) FROM turn WHERE cabinet_id = ? AND at > ?", (cab_id, since)).fetchone()
        return row[0]

    def turn_issue(self, cab_id, username, month, reserve, now):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO turn VALUES (?, ?, ?, ?, 0, ?)",
                            (username, cab_id, month, reserve, now))

    def turn_report(self, cab_id, username, nbytes):
        """The bytes a credential carried, once, by the cabinet it was given to."""
        with self.lock:
            cur = self.db.execute("UPDATE turn SET bytes = ?, reported = 1 WHERE username = ? AND cabinet_id = ? "
                                  "AND reported = 0", (nbytes, username, cab_id))
            return cur.rowcount == 1
