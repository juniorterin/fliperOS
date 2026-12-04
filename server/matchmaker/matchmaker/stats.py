"""The admin area's numbers (adminweb.py): each function takes a SQLite
connection (read-only, in a thread) and gives plain data for the page.
Days follow the admin's clock: tz is its offset from UTC in seconds.
"""
import json
import time

DAY = 86400
CHART_DAYS = 30
HOURS = 7 * 24


def day_of(t, tz):
    return int((t + tz) // DAY)


def day_name(day):
    return time.strftime("%Y-%m-%d", time.gmtime(day * DAY))


def one(db, sql, *args):
    return db.execute(sql, args).fetchone()[0] or 0


def per_day(db, sql, since, tz, *args):
    """{day: n} of a query that selects (day, n), the day as day_of."""
    return {r[0]: r[1] for r in db.execute(sql, (tz, since) + args)}


def overview(db, now, tz=0):
    today = day_of(now, tz)
    start = today * DAY - tz                      # the admin's midnight
    since = start - (CHART_DAYS - 1) * DAY
    days = list(range(today - CHART_DAYS + 1, today + 1))
    by_day = "CAST((%s + ?) / 86400 AS INTEGER)"
    series = {
        "new": per_day(db, "SELECT %s d, COUNT(*) FROM cabinets WHERE created >= ? GROUP BY d" % (by_day % "created"),
                       since, tz),
        "players": per_day(db, "SELECT %s d, COUNT(DISTINCT cabinet_id) FROM sessions WHERE start >= ? GROUP BY d"
                           % (by_day % "start"), since, tz),
        "matches": per_day(db, "SELECT %s d, COUNT(*) FROM matches WHERE at >= ? GROUP BY d" % (by_day % "at"),
                           since, tz),
        "parties": per_day(db, "SELECT %s d, COUNT(*) FROM party_log WHERE opened >= ? GROUP BY d"
                           % (by_day % "opened"), since, tz),
    }
    hour0 = int(now // 3600) - HOURS + 1
    hourly = {r[0]: (r[1], r[2]) for r in db.execute(
        "SELECT CAST(at / 3600 AS INTEGER) h, MAX(online), AVG(online) FROM samples WHERE at >= ? GROUP BY h",
        (hour0 * 3600,))}
    return {
        "now": now,
        "cabinets": {"total": one(db, "SELECT COUNT(*) FROM cabinets"),
                     "day": one(db, "SELECT COUNT(*) FROM cabinets WHERE last_seen >= ?", now - DAY),
                     "week": one(db, "SELECT COUNT(*) FROM cabinets WHERE last_seen >= ?", now - 7 * DAY),
                     "month": one(db, "SELECT COUNT(*) FROM cabinets WHERE last_seen >= ?", now - 30 * DAY),
                     "new_month": one(db, "SELECT COUNT(*) FROM cabinets WHERE created >= ?", now - 30 * DAY)},
        "peak_today": one(db, "SELECT MAX(online) FROM samples WHERE at >= ?", start),
        "matches": {"today": one(db, "SELECT COUNT(*) FROM matches WHERE at >= ?", start),
                    "week": one(db, "SELECT COUNT(*) FROM matches WHERE at >= ?", now - 7 * DAY),
                    "total": one(db, "SELECT COUNT(*) FROM matches")},
        "parties": {"today": one(db, "SELECT COUNT(*) FROM party_log WHERE opened >= ?", start),
                    "played_today": one(db, "SELECT COUNT(*) FROM party_log WHERE opened >= ? AND played = 1", start),
                    "week": one(db, "SELECT COUNT(*) FROM party_log WHERE opened >= ?", now - 7 * DAY)},
        "reports_open": one(db, "SELECT COUNT(DISTINCT target) FROM reports WHERE closed IS NULL"),
        "bans": one(db, "SELECT COUNT(*) FROM bans WHERE until IS NULL OR until > ?", now),
        "days": [{"day": day_name(d), **{k: v.get(d, 0) for k, v in series.items()}} for d in days],
        "hours": [{"at": h * 3600, "max": hourly.get(h, (None, None))[0],
                   "avg": round(hourly[h][1], 2) if h in hourly else None} for h in range(hour0, hour0 + HOURS)],
    }


def games(db, now, days=CHART_DAYS):
    """The games played online in the last days: parties (opened, played,
    cabinets that came) and duels that counted."""
    since = now - days * DAY
    out = {}
    for r in db.execute("SELECT game, COUNT(*) n, SUM(played) played, SUM(peak) cabinets FROM party_log "
                        "WHERE opened >= ? GROUP BY game", (since,)):
        out[r[0]] = {"game": r[0], "parties": r[1], "played": r[2] or 0, "cabinets": r[3] or 0, "matches": 0}
    for r in db.execute("SELECT game, COUNT(*) FROM matches WHERE at >= ? GROUP BY game", (since,)):
        out.setdefault(r[0], {"game": r[0], "parties": 0, "played": 0, "cabinets": 0, "matches": 0})["matches"] = r[1]
    rows = sorted(out.values(), key=lambda g: (-(g["played"] + g["matches"]), -g["parties"], g["game"]))
    return {"days": days, "games": rows[:100]}


def audit(db, limit=100):
    rows = db.execute("SELECT a.*, c.nick, c.tag FROM admin_log a LEFT JOIN cabinets c "
                      "ON c.id = CAST(a.target AS INTEGER) AND a.target GLOB '[0-9]*' "
                      "ORDER BY a.id DESC LIMIT ?", (limit,)).fetchall()
    return [{"at": r["at"], "who": r["who"], "op": r["op"], "target": r["target"],
             "name": "%s#%s" % (r["nick"], r["tag"]) if r["nick"] else None,
             "detail": json.loads(r["detail"]) if r["detail"] else None} for r in rows]
