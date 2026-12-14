"""The Matchmaker's admin (FairPlay v2): reports, bans, nicknames and the
ledger, on the server's own database. On Coolify it runs inside the
container (Terminal of the matchmaker service, or docker exec):

    python -m matchmaker.admin players [TEXT]          the cabinets (by NICK, NICK#tag or id)
    python -m matchmaker.admin player ID               one cabinet: record, standing, reports, matches
    python -m matchmaker.admin reports [--all]         the open reports, by player (--all: the closed too)
    python -m matchmaker.admin close ID [ID...]        reports read (--player ID: all of one player)
    python -m matchmaker.admin ban ID [--days N] [--reason TEXT]   (no --days: for good)
    python -m matchmaker.admin unban ID
    python -m matchmaker.admin bans                    the bans in force
    python -m matchmaker.admin nick ID NICK            the nickname it plays with (--free: its own again)
    python -m matchmaker.admin words [add|del WORD]    the blocked words added to the nickname filter
    python -m matchmaker.admin ledger [--anchors FILE] checks the chain and the signatures of the ledger
                                                       (--anchors: the heads.txt of the repository's ledger
                                                       branch; the chain must pass through each head)
    python -m matchmaker.admin check                   the ledger, the matches without an entry in it and
                                                       the records against the matches (the server does
                                                       it once a day)
    python -m matchmaker.admin netstats [ID]           how the network went in the newest party games
    python -m matchmaker.admin netlog [ID]             the whole logs of those games (kept 7 days)
    python -m matchmaker.admin netlog --get KEY        one log, as text (> file.log to study it)

A ban takes effect at once: the server closes the connection of a cabinet
banned while online within 15 seconds (app.py BAN_CHECK), and refuses it
while the ban lasts. It holds the machines the cabinet connected from too
(FairPlay v3: an HMAC of each network card), so a new key on the same
machine stays out. The database is SQLite in WAL mode, so this runs next
to the server without stopping it.

The *_data functions give the same answers as data: the admin area
(adminweb.py) shows them on its pages, the commands print them.
"""
import argparse
import datetime
import os
import sys

from . import identity, ledger as ledger_mod, netlogs as netlogs_mod, profile
from .store import Store


def when(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M") if ts else "-"


def name(store, cab_id):
    row = store.row(cab_id)
    return "%s#%s (%d)" % (row["nick"], row["tag"], cab_id) if row else "? (%s)" % cab_id


def who(store, cab_id):
    """{"id", "nick", "tag"} of a cabinet (nick "?" if it is gone)."""
    row = store.row(cab_id) if cab_id is not None else None
    return {"id": cab_id, "nick": row["nick"] if row else "?", "tag": row["tag"] if row else "",
            "country": row["country"] if row else None}


def find(store, text):
    """The cabinet an argument names: its id, NICK#tag, or the one cabinet with that NICK."""
    text = str(text).strip()
    if text.isdigit():
        return store.row(int(text))
    if "#" in text:
        nick, tag = text.rsplit("#", 1)
        return store.db.execute("SELECT * FROM cabinets WHERE nick = ? AND tag = ?", (nick.upper(), tag)).fetchone()
    rows = store.db.execute("SELECT * FROM cabinets WHERE nick = ?", (text.upper(),)).fetchall()
    return rows[0] if len(rows) == 1 else None


def need(store, text, out):
    row = find(store, text)
    if row is None:
        out.write("no such cabinet: %s (use the id or NICK#tag)\n" % text)
        raise SystemExit(2)
    return row


# -- The answers as data (the CLI below prints them; adminweb.py shows them) --

def players_data(store, text="", limit=100):
    like = "%%%s%%" % (text or "").upper()
    rows = store.db.execute("SELECT * FROM cabinets WHERE nick LIKE ? OR CAST(id AS TEXT) = ? ORDER BY last_seen DESC "
                            "LIMIT ?", (like, text or "", limit)).fetchall()
    out = []
    for r in rows:
        ban = store.banned(r["key_hash"])
        out.append({"id": r["id"], "nick": r["nick"], "tag": r["tag"], "country": r["country"], "standing": store.standing(r["id"]),
                    "reports": store.reporters(r["id"]), "created": r["created"], "last_seen": r["last_seen"],
                    "nick_lock": r["nick_lock"], "ban": ban})
    return out


def player_data(store, row):
    cab = row["id"]
    _, record = store.record(cab)
    reports = [{"id": rep["id"], "at": rep["at"], "reason": rep["reason"], "game": rep["game"],
                "reporter": who(store, rep["reporter"]), "closed": rep["closed"]}
               for rep in store.db.execute("SELECT * FROM reports WHERE target = ? ORDER BY at DESC LIMIT 30", (cab,))]
    made = store.db.execute("SELECT COUNT(*) FROM reports WHERE reporter = ?", (cab,)).fetchone()[0]
    matches = [{"id": m["id"], "at": m["at"], "game": m["game"], "p1": who(store, m["p1"]), "p2": who(store, m["p2"]),
                "score": [m["score1"], m["score2"]], "winner": m["winner"], "forfeit": m["forfeit"]}
               for m in store.db.execute("SELECT * FROM matches WHERE p1 = ? OR p2 = ? ORDER BY at DESC LIMIT 20",
                                         (cab, cab))]
    sessions = [{"start": s["start"], "end": s["end"], "conn": s["conn"]}
                for s in store.db.execute("SELECT * FROM sessions WHERE cabinet_id = ? ORDER BY start DESC LIMIT 20",
                                          (cab,))]
    return {"id": cab, "nick": row["nick"], "tag": row["tag"], "country": row["country"], "created": row["created"],
            "last_seen": row["last_seen"], "nick_lock": row["nick_lock"], "standing": store.standing(cab),
            "ban": store.banned(row["key_hash"]), "record": record, "reports": reports, "reports_made": made,
            "matches": matches, "sessions": sessions, "history": store.history(cab)[:10],
            "fairplay": store.fairplay_stats(cab), "machines": len(store.machines(cab)),
            "siblings": [who(store, c) for c in store.siblings(cab)]}


def reports_data(store, include_closed=False):
    where = "" if include_closed else "WHERE closed IS NULL"
    rows = store.db.execute("SELECT target, COUNT(*) AS n, COUNT(DISTINCT reporter) AS who, GROUP_CONCAT(reason) AS why, "
                            "MAX(at) AS last FROM reports %s GROUP BY target ORDER BY who DESC, last DESC" % where)
    out = []
    for r in rows:
        why = {}
        for reason in (r["why"] or "").split(","):
            why[reason] = why.get(reason, 0) + 1
        out.append(dict(who(store, r["target"]), reports=r["n"], players=r["who"], reasons=why, last=r["last"],
                        standing=store.standing(r["target"])))
    return out


def bans_data(store):
    rows = store.db.execute("SELECT b.*, c.id AS cid FROM bans b LEFT JOIN cabinets c ON c.key_hash = b.key_hash "
                            "ORDER BY b.created DESC").fetchall()
    out = []
    for b in rows:
        if b["until"] is not None and b["until"] <= store.clock():
            continue
        out.append(dict(who(store, b["cid"]) if b["cid"] else {"id": None, "nick": b["key_hash"][:12], "tag": ""},
                        reason=b["reason"], created=b["created"], until=b["until"]))
    return out


def ban_cabinet(store, row, days=None, reason=None):
    """Bans a cabinet and the machines it connected from (days None: for
    good). The end, or None."""
    until = store.clock() + days * 86400 if days else None
    with store.transaction():
        store.ban(row["key_hash"], reason or "fairplay", until)
        store.ban_machines(row["id"], reason or "fairplay", until)
    return until


def set_nick(store, row, nick):
    """The nickname a cabinet plays with ((nick, tag)); ValueError if the filter refuses it."""
    return store.lock_nick(row["id"], identity.clean_nick(nick, store.words()))


def ledger_check(store, public, anchors=()):
    n = store.db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0]
    return {"entries": n, "ok": ledger_mod.verify(store, public, anchors=anchors), "anchors": len(anchors)}


def integrity_data(store, public):
    """The ledger (chain and signatures), the matches since it began without
    an entry in it (gaps) and the records that are not what the matches add
    up to (drift). ok: all three fine."""
    ledger = ledger_check(store, public)
    gaps, drift = store.ledger_gaps(), store.record_drift()
    return {"at": store.clock(), "ok": ledger["ok"] and not gaps and not drift, "ledger": ledger, "gaps": gaps,
            "drift": drift}


WHY = {"builds": "not the same build", "desync": "lost sync", "proof": "no lockstep sums",
       "disagree": "the fights said differ", "claims": "each blamed the other", "silent": "it never reported"}


# -- The commands --

def cmd_players(store, args, out):
    for r in players_data(store, args.text):
        ban = r["ban"]
        out.write("%6d  %-18s %-7s reports %-3d last %s%s%s\n" % (
            r["id"], "%s#%s" % (r["nick"], r["tag"]), r["standing"], r["reports"],
            when(r["last_seen"]), "  NICK LOCKED" if r["nick_lock"] else "",
            "  BANNED until %s" % when(ban["until"]) if ban and ban["until"] else "  BANNED" if ban else ""))
    return 0


def cmd_player(store, args, out):
    p = player_data(store, need(store, args.id, out))
    out.write("%s  standing %s  since %s  last %s\n" % (name(store, p["id"]), p["standing"],
                                                       when(p["created"]), when(p["last_seen"])))
    ban = p["ban"]
    if ban:
        out.write("BANNED: %s (until %s)\n" % (ban["reason"], when(ban["until"]) if ban["until"] else "for good"))
    for game, wl in sorted(p["record"].items()):
        out.write("  %-24s W %d  L %d\n" % (game, wl.get("w", 0), wl.get("l", 0)))
    fp = p["fairplay"]
    out.write("fairplay (%d days): %d duels, %d counted, left halfway %d%s\n" % (
        fp["days"], fp["duels"], fp["counted"], fp["left"],
        "".join("; %s %d" % (WHY.get(k, k), n) for k, n in sorted(fp["not_counted"].items()))
        + (" (with %d players)" % fp["rivals"] if fp["not_counted"] else "")))
    if p["siblings"]:
        out.write("same machine: %s\n" % ", ".join(name(store, s["id"]) for s in p["siblings"]))
    out.write("reports about it:\n")
    for rep in p["reports"]:
        out.write("  #%d %s  %-5s by %s%s\n" % (rep["id"], when(rep["at"]), rep["reason"],
                                               name(store, rep["reporter"]["id"]),
                                               "" if rep["closed"] is None else "  (closed)"))
    out.write("last matches:\n")
    for m in p["matches"]:
        out.write("  %s %-20s %s %d-%d %s  winner %s%s\n" % (
            when(m["at"]), m["game"], name(store, m["p1"]["id"]), m["score"][0], m["score"][1],
            name(store, m["p2"]["id"]), name(store, m["winner"]),
            "  (left: %s)" % name(store, m["forfeit"]) if m["forfeit"] else ""))
    return 0


def cmd_reports(store, args, out):
    rows = reports_data(store, args.all)
    for r in rows:
        out.write("%-26s %d reports by %d players (%s), last %s, standing %s\n" % (
            name(store, r["id"]), r["reports"], r["players"],
            ", ".join("%s %d" % kv for kv in sorted(r["reasons"].items())), when(r["last"]), r["standing"]))
    if not rows:
        out.write("no reports\n")
    return 0


def cmd_close(store, args, out):
    if args.player:
        n = store.close_reports(target=need(store, args.player, out)["id"])
    else:
        n = store.close_reports(ids=[int(i) for i in args.ids])
    out.write("%d closed\n" % n)
    return 0


def cmd_ban(store, args, out):
    r = need(store, args.id, out)
    until = ban_cabinet(store, r, args.days, args.reason)
    out.write("banned %s %s\n" % (name(store, r["id"]), "until %s UTC" % when(until) if until else "for good"))
    return 0


def cmd_unban(store, args, out):
    r = need(store, args.id, out)
    out.write(("unbanned %s\n" if store.unban(r["key_hash"]) else "%s was not banned\n") % name(store, r["id"]))
    return 0


def cmd_bans(store, args, out):
    for b in bans_data(store):
        out.write("%-26s %s  since %s  until %s\n" % (name(store, b["id"]) if b["id"] else b["nick"],
                                                     b["reason"], when(b["created"]),
                                                     when(b["until"]) if b["until"] else "for good"))
    return 0


def cmd_nick(store, args, out):
    r = need(store, args.id, out)
    if args.free:
        store.lock_nick(r["id"], None)
        out.write("%s plays with its own nickname again (on its next connection)\n" % name(store, r["id"]))
        return 0
    try:
        nick, tag = set_nick(store, r, args.nick)
    except ValueError:
        out.write("not a nickname the filter lets through: %s\n" % args.nick)
        return 2
    out.write("%d now plays as %s#%s (on its next connection)\n" % (r["id"], nick, tag))
    return 0


def cmd_words(store, args, out):
    if args.op == "add" and args.word:
        store.add_word(args.word)
    elif args.op == "del" and args.word:
        store.del_word(args.word)
    out.write("".join(w + "\n" for w in store.words()) or "no words of the admin (the built-in list is in identity.py)\n")
    return 0


def public_key(out):
    if not os.environ.get("MATCHMAKER_SIGNING_KEY"):
        out.write("MATCHMAKER_SIGNING_KEY is not set here: the signatures cannot be checked\n")
        raise SystemExit(2)
    return profile.Signer.from_env().public_info()["public"]


def cmd_ledger(store, args, out):
    public = public_key(out)
    anchors = []
    if args.anchors:
        with open(args.anchors, encoding="utf-8") as f:
            anchors = ledger_mod.read_anchors(f.read())
    check = ledger_check(store, public, anchors)
    out.write("ledger: %d entries%s, %s\n" % (check["entries"],
                                              ", %d published heads" % len(anchors) if args.anchors else "",
                                              "OK" if check["ok"] else "BROKEN"))
    return 0 if check["ok"] else 1


def cmd_check(store, args, out):
    data = integrity_data(store, public_key(out))
    out.write("ledger: %d entries, %s\n" % (data["ledger"]["entries"], "OK" if data["ledger"]["ok"] else "BROKEN"))
    out.write("matches without a ledger entry: %s\n" % (", ".join(map(str, data["gaps"])) or "none"))
    for d in data["drift"]:
        out.write("record off: %s %s has W %d L %d, the matches say W %d L %d\n" % (
            name(store, d["id"]), d["game"], d["have"]["w"], d["have"]["l"], d["want"]["w"], d["want"]["l"]))
    out.write("%s\n" % ("all fine" if data["ok"] else "PROBLEMS"))
    return 0 if data["ok"] else 1


def cmd_netstats(store, args, out):
    """How the network went in the newest party games (of one player, or all):
    frames that waited, the worst wait, the hitches you see, the ping in the
    game, input delay, lockstep or rollback, and the path (direct by lan, v6
    or stun)."""
    cab = need(store, args.id, out)["id"] if args.id else None
    for r in store.netstats(cab, args.limit):
        d, net = r["data"], r["data"].get("net") or {}
        frames = net.get("frames") or 0
        out.write("%s %-18s %-20s %s delay %s  %s frames, waited %s (%.1f%%) %s ms, worst %s ms, hitches %s, "
                  "ping %s/%s ms%s  %s %s\n" % (
                      when(r["at"]), name(store, r["cabinet_id"]), r["game"] or "?", net.get("mode", "?"),
                      d.get("delay", net.get("delay", "?")), frames, net.get("waits", "?"),
                      100.0 * (net.get("waits") or 0) / frames if frames else 0.0, net.get("waited_ms", "?"),
                      net.get("worst_ms", "?"), net.get("hitches", "?"), net.get("rtt_med", "?"),
                      net.get("rtt_max", "?"),
                      ", rollbacks %s (deepest %s)" % (net["rollbacks"], net.get("deepest")) if "rollbacks" in net
                      else "",
                      " ".join("%s/%s" % (p[0], p[1] or "?") for p in d.get("paths") or []) or "no path",
                      d.get("conn", "") + ("  log %s" % d["log"] if d.get("log") else "")))
    return 0


def cmd_netlog(store, args, out):
    """The whole lockstep logs of the party games, kept netlogs.KEEP_DAYS:
    the newest (of one player, or all), or one of them with --get KEY (the
    text, to study a game frame by frame)."""
    folder = os.path.join(args.data_dir, "netlogs")
    if args.get:
        text = netlogs_mod.Netlogs(store, folder).read(args.get)
        if text is None:
            out.write("no log %s\n" % args.get)
            return 1
        out.write(text)
        return 0
    cab = need(store, args.id, out)["id"] if args.id else None
    for r in store.netlogs(cab, args.limit):
        out.write("%s %-18s %-20s party %-5s %7.1f KB  %s\n" % (
            when(r["at"]), name(store, r["cabinet_id"]), r["game"] or "?", r["party"] or "?",
            r["size"] / 1024.0, r["key"]))
    return 0


def main(argv=None, out=sys.stdout, store=None, data_dir=None):
    ap = argparse.ArgumentParser(prog="python -m matchmaker.admin", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("players")
    sp.add_argument("text", nargs="?")
    sp = sub.add_parser("player")
    sp.add_argument("id")
    sp = sub.add_parser("reports")
    sp.add_argument("--all", action="store_true")
    sp = sub.add_parser("close")
    sp.add_argument("ids", nargs="*")
    sp.add_argument("--player")
    sp = sub.add_parser("ban")
    sp.add_argument("id")
    sp.add_argument("--days", type=float)
    sp.add_argument("--reason")
    sp = sub.add_parser("unban")
    sp.add_argument("id")
    sub.add_parser("bans")
    sp = sub.add_parser("nick")
    sp.add_argument("id")
    sp.add_argument("nick", nargs="?")
    sp.add_argument("--free", action="store_true")
    sp = sub.add_parser("words")
    sp.add_argument("op", nargs="?", choices=("add", "del"))
    sp.add_argument("word", nargs="?")
    sp = sub.add_parser("ledger")
    sp.add_argument("--anchors")
    sub.add_parser("check")
    sp = sub.add_parser("netstats")
    sp.add_argument("id", nargs="?")
    sp.add_argument("--limit", type=int, default=30)
    sp = sub.add_parser("netlog")
    sp.add_argument("id", nargs="?")
    sp.add_argument("--limit", type=int, default=30)
    sp.add_argument("--get", metavar="KEY")
    args = ap.parse_args(argv)
    args.data_dir = data_dir or os.environ.get("DATA_DIR", "/data")
    if args.cmd == "nick" and not args.free and not args.nick:
        ap.error("nick: give the NICK, or --free")
    if store is None:
        store = Store(os.path.join(args.data_dir, "matchmaker.db"))
    return globals()["cmd_" + args.cmd](store, args, out)


if __name__ == "__main__":
    sys.exit(main())
