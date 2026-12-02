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
    python -m matchmaker.admin ledger                  checks the chain and the signatures of the ledger

A ban takes effect at once: the server closes the connection of a cabinet
banned while online within 15 seconds (app.py BAN_CHECK), and refuses it
while the ban lasts. The database is SQLite in WAL mode, so this runs next
to the server without stopping it.
"""
import argparse
import datetime
import json
import os
import sys

from . import identity, ledger as ledger_mod, profile
from .store import Store


def when(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M") if ts else "-"


def name(store, cab_id):
    row = store.row(cab_id)
    return "%s#%s (%d)" % (row["nick"], row["tag"], cab_id) if row else "? (%s)" % cab_id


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


def cmd_players(store, args, out):
    like = "%%%s%%" % (args.text or "").upper()
    rows = store.db.execute("SELECT * FROM cabinets WHERE nick LIKE ? OR CAST(id AS TEXT) = ? ORDER BY last_seen DESC "
                            "LIMIT 100", (like, args.text or "")).fetchall()
    for r in rows:
        ban = store.banned(r["key_hash"])
        out.write("%6d  %-18s %-7s reports %-3d last %s%s%s\n" % (
            r["id"], "%s#%s" % (r["nick"], r["tag"]), store.standing(r["id"]), store.reporters(r["id"]),
            when(r["last_seen"]), "  NICK LOCKED" if r["nick_lock"] else "",
            "  BANNED until %s" % when(ban["until"]) if ban and ban["until"] else "  BANNED" if ban else ""))
    return 0


def cmd_player(store, args, out):
    r = need(store, args.id, out)
    _, record = store.record(r["id"])
    ban = store.banned(r["key_hash"])
    out.write("%s  standing %s  since %s  last %s\n" % (name(store, r["id"]), store.standing(r["id"]),
                                                       when(r["created"]), when(r["last_seen"])))
    if ban:
        out.write("BANNED: %s (until %s)\n" % (ban["reason"], when(ban["until"]) if ban["until"] else "for good"))
    for game, wl in sorted(record.items()):
        out.write("  %-24s W %d  L %d\n" % (game, wl.get("w", 0), wl.get("l", 0)))
    out.write("reports about it:\n")
    for rep in store.db.execute("SELECT * FROM reports WHERE target = ? ORDER BY at DESC LIMIT 30", (r["id"],)):
        out.write("  #%d %s  %-5s by %s%s\n" % (rep["id"], when(rep["at"]), rep["reason"], name(store, rep["reporter"]),
                                               "" if rep["closed"] is None else "  (closed)"))
    out.write("last matches:\n")
    for m in store.db.execute("SELECT * FROM matches WHERE p1 = ? OR p2 = ? ORDER BY at DESC LIMIT 20",
                              (r["id"], r["id"])):
        out.write("  %s %-20s %s %d-%d %s  winner %s%s\n" % (
            when(m["at"]), m["game"], name(store, m["p1"]), m["score1"], m["score2"], name(store, m["p2"]),
            name(store, m["winner"]), "  (left: %s)" % name(store, m["forfeit"]) if m["forfeit"] else ""))
    return 0


def cmd_reports(store, args, out):
    where = "" if args.all else "WHERE closed IS NULL"
    rows = store.db.execute("SELECT target, COUNT(*) AS n, COUNT(DISTINCT reporter) AS who, GROUP_CONCAT(reason) AS why, "
                            "MAX(at) AS last FROM reports %s GROUP BY target ORDER BY who DESC, last DESC" % where)
    any_ = False
    for r in rows:
        any_ = True
        why = {}
        for reason in (r["why"] or "").split(","):
            why[reason] = why.get(reason, 0) + 1
        out.write("%-26s %d reports by %d players (%s), last %s, standing %s\n" % (
            name(store, r["target"]), r["n"], r["who"], ", ".join("%s %d" % kv for kv in sorted(why.items())),
            when(r["last"]), store.standing(r["target"])))
    if not any_:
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
    until = store.clock() + args.days * 86400 if args.days else None
    store.ban(r["key_hash"], args.reason or "fairplay", until)
    out.write("banned %s %s\n" % (name(store, r["id"]), "until %s UTC" % when(until) if until else "for good"))
    return 0


def cmd_unban(store, args, out):
    r = need(store, args.id, out)
    out.write(("unbanned %s\n" if store.unban(r["key_hash"]) else "%s was not banned\n") % name(store, r["id"]))
    return 0


def cmd_bans(store, args, out):
    rows = store.db.execute("SELECT b.*, c.id AS cid FROM bans b LEFT JOIN cabinets c ON c.key_hash = b.key_hash "
                            "ORDER BY b.created DESC").fetchall()
    for b in rows:
        if b["until"] is not None and b["until"] <= store.clock():
            continue
        out.write("%-26s %s  since %s  until %s\n" % (name(store, b["cid"]) if b["cid"] else b["key_hash"][:12],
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
        nick = identity.clean_nick(args.nick, store.words())
    except ValueError:
        out.write("not a nickname the filter lets through: %s\n" % args.nick)
        return 2
    nick, tag = store.lock_nick(r["id"], nick)
    out.write("%d now plays as %s#%s (on its next connection)\n" % (r["id"], nick, tag))
    return 0


def cmd_words(store, args, out):
    if args.op == "add" and args.word:
        store.add_word(args.word)
    elif args.op == "del" and args.word:
        store.del_word(args.word)
    out.write("".join(w + "\n" for w in store.words()) or "no words of the admin (the built-in list is in identity.py)\n")
    return 0


def cmd_ledger(store, args, out):
    if not os.environ.get("MATCHMAKER_SIGNING_KEY"):
        out.write("MATCHMAKER_SIGNING_KEY is not set here: the signatures cannot be checked\n")
        return 2
    pub = profile.Signer.from_env().public_info()["public"]
    n = store.db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0]
    ok = ledger_mod.verify(store, pub)
    out.write("ledger: %d entries, %s\n" % (n, "OK" if ok else "BROKEN"))
    return 0 if ok else 1


def main(argv=None, out=sys.stdout, store=None):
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
    sub.add_parser("ledger")
    args = ap.parse_args(argv)
    if args.cmd == "nick" and not args.free and not args.nick:
        ap.error("nick: give the NICK, or --free")
    if store is None:
        store = Store(os.path.join(os.environ.get("DATA_DIR", "/data"), "matchmaker.db"))
    return globals()["cmd_" + args.cmd](store, args, out)


if __name__ == "__main__":
    sys.exit(main())
