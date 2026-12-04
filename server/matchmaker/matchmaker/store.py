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
"""
import json
import sqlite3
import threading
import time

from . import identity

HISTORY_MAX = 50        # the games of a cabinet's history online (the Matchmaker's RECENT)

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
"""
SAMPLES_DAYS = 400          # the online samples (one a minute) kept for the admin's charts
SIGNUPS_DAYS = 7            # the address of a new identity is only needed for the hourly limit
INSTALL_DAYS = 400          # an install whose usage report stopped this long ago leaves `installs`
# Columns that came after a table was made: (table, column, declaration).
COLUMNS = (("bans", "until", "REAL"), ("cabinets", "nick_lock", "TEXT"), ("matches", "forfeit", "INTEGER"))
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
        self.lock = threading.Lock()
        self.clock = clock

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
        with self.lock:
            return self.db.execute("DELETE FROM bans WHERE key_hash = ?", (khash,)).rowcount == 1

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

    def history(self, cab_id):
        """The different games a cabinet played online, the newest first (at most HISTORY_MAX)."""
        rows = self.db.execute("SELECT game FROM history WHERE cabinet_id = ? ORDER BY at DESC LIMIT ?",
                               (cab_id, HISTORY_MAX)).fetchall()
        return [r["game"] for r in rows]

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
        """Keeps a cleaned report: "kept", or "again" (that seq came already)."""
        now = self.clock()
        gpu = next((g for g in r["hw"]["gpus"] if g.get("name")), {})
        data = {k: r[k] for k in ("hw", "video", "monitors", "pads", "storage", "extras", "custom_games", "features")}
        with self.lock:
            row = self.db.execute("SELECT seq FROM installs WHERE id = ?", (r["id"],)).fetchone()
            if row is not None and r["seq"] <= row["seq"]:
                return "again"
            self.db.execute("BEGIN IMMEDIATE")
            try:
                if row is None:
                    self.db.execute("INSERT INTO installs (id, first, last, seq, data) VALUES (?, ?, ?, ?, '{}')",
                                    (r["id"], now, now, r["seq"]))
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
        """Once a day: the old samples, the addresses of old sign-ups and the
        installs silent for INSTALL_DAYS."""
        now = self.clock()
        with self.lock:
            self.db.execute("DELETE FROM installs WHERE last < ?", (now - INSTALL_DAYS * 86400,))
            self.db.execute("DELETE FROM samples WHERE at < ?", (now - SAMPLES_DAYS * 86400,))
            self.db.execute("DELETE FROM signups WHERE at < ?", (now - SIGNUPS_DAYS * 86400,))
            self.db.execute("UPDATE party_log SET closed = opened WHERE closed IS NULL AND opened < ?",
                            (now - 2 * 86400,))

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
