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


# -- The cabinets' usage report (usage.py): the Cabinets, Games and Community pages --

def count(values, top=20):
    """[{"name", "n"}] of the most common values (None left out), the most first."""
    out = {}
    for v in values:
        if v is not None and v != "":
            out[v] = out.get(v, 0) + 1
    return [{"name": k, "n": n} for k, n in sorted(out.items(), key=lambda kv: (-kv[1], str(kv[0])))[:top]]


def disk_band(gb):
    return "<=128" if gb <= 128 else "<=512" if gb <= 512 else "<=2048" if gb <= 2048 else ">2048"


def installs(db, now, tz=0):
    today = day_of(now, tz)
    days = [day_name(d) for d in range(today - 89, today + 1)]
    active = {r[0]: r[1] for r in db.execute("SELECT day, COUNT(*) FROM install_days WHERE day >= ? GROUP BY day",
                                             (days[0],))}
    new = {r[0]: r[1] for r in db.execute(
        "SELECT date(first, 'unixepoch') d, COUNT(*) FROM installs WHERE first >= ? GROUP BY d", (now - 90 * DAY,))}
    rows = db.execute("SELECT * FROM installs WHERE last >= ?", (now - 30 * DAY,)).fetchall()
    data = [json.loads(r["data"]) for r in rows]
    newest = max([r["level"] for r in rows if r["level"] is not None] or [0])
    pads, monitors, gpus = [], [], []
    for d in data:
        pads += {(p.get("name") or p.get("ids") or "?") for p in d.get("pads", []) if p.get("kind") != "keyboard"}
        monitors += {" ".join(x for x in (m.get("maker"), m.get("name")) if x) or None for m in d.get("monitors", [])}
        gpus += {g.get("name") for g in d.get("hw", {}).get("gpus", [])}
    games = {}
    for d in data:
        for system, n in d.get("storage", {}).get("games", {}).items():
            g = games.setdefault(system, {"name": system, "cabinets": 0, "games": 0})
            g["cabinets"] += 1
            g["games"] += n or 0
    feats = {}
    for d in data:
        for k, v in d.get("features", {}).items():
            if v is True:
                feats[k] = feats.get(k, 0) + 1
    ram = [d.get("hw", {}).get("ram_gb") for d in data]
    disks = [d.get("storage", {}).get("disk_gb") for d in data]
    return {
        "total": one(db, "SELECT COUNT(*) FROM installs"),
        "day": one(db, "SELECT COUNT(*) FROM installs WHERE last >= ?", now - DAY),
        "week": one(db, "SELECT COUNT(*) FROM installs WHERE last >= ?", now - 7 * DAY),
        "month": len(rows),
        "new_month": one(db, "SELECT COUNT(*) FROM installs WHERE first >= ?", now - 30 * DAY),
        "reinstalls": one(db, "SELECT COALESCE(SUM(reinstalls), 0) FROM installs"),
        "newest_level": newest,
        "on_newest": sum(1 for r in rows if r["level"] == newest) if newest else 0,
        "days": [{"day": d, "active": active.get(d, 0), "new": new.get(d, 0)} for d in days],
        "versions": count(r["version"] for r in rows),
        "levels": count((r["level"] for r in rows), 15),
        "countries": count((r["country"] for r in rows), 30),
        "gpus": count(gpus), "drivers": count(r["driver"] for r in rows),
        "cpus": count(d.get("hw", {}).get("cpu") for d in data),
        "ram": count(("%d GB" % x for x in ram if x), 10),
        "monitor_types": count(r["monitor"] for r in rows),
        "frequencies": count(d.get("video", {}).get("frequency") for d in data),
        "boot": count(d.get("video", {}).get("boot") for d in data),
        "orientation": count(d.get("video", {}).get("orientation") for d in data),
        "connectors": count(d.get("video", {}).get("connector") for d in data),
        "monitors": count(monitors),
        "pads": count(pads, 30),
        "storage": count(d.get("storage", {}).get("method") for d in data),
        "disks": count((disk_band(x) for x in disks if x), 6),
        "library": sorted(games.values(), key=lambda g: -g["games"])[:40],
        "extras": count((e for d in data for e in d.get("extras", [])), 40),
        "custom_games": sum(d.get("custom_games") or 0 for d in data),
        "frontends": count(r["frontend"] for r in rows),
        "features": [{"name": k, "n": n} for k, n in sorted(feats.items(), key=lambda kv: -kv[1])],
    }


def played(db, now, days=CHART_DAYS):
    """What the cabinets played (game_days, perf_days) in the last days."""
    since = time.strftime("%Y-%m-%d", time.gmtime(now - days * DAY))
    top = [dict(r) for r in db.execute(
        "SELECT system, emu, core, game, SUM(plays) plays, SUM(seconds) seconds, SUM(cabinets) cabinets "
        "FROM game_days WHERE day >= ? GROUP BY system, emu, core, game ORDER BY seconds DESC LIMIT 60", (since,))]
    systems = [dict(r) for r in db.execute(
        "SELECT system, SUM(plays) plays, SUM(seconds) seconds, COUNT(DISTINCT game) games FROM game_days "
        "WHERE day >= ? GROUP BY system ORDER BY seconds DESC LIMIT 30", (since,))]
    emus = [dict(r) for r in db.execute(
        "SELECT CASE WHEN core != '' THEN emu || ' / ' || core ELSE emu END name, SUM(plays) plays, "
        "SUM(seconds) seconds FROM game_days WHERE day >= ? GROUP BY name ORDER BY seconds DESC LIMIT 30", (since,))]
    perf = []
    for r in db.execute("SELECT emu, core, game, gpu, SUM(seconds) s, SUM(fps_sum) f, SUM(hz_sum) h, "
                        "SUM(slow_seconds) slow FROM perf_days WHERE day >= ? GROUP BY emu, core, game, gpu "
                        "HAVING s >= 60", (since,)):
        fps, hz = r["f"] / r["s"], r["h"] / r["s"]
        perf.append({"emu": r["emu"], "core": r["core"], "game": r["game"], "gpu": r["gpu"], "seconds": round(r["s"]),
                     "fps": round(fps, 2), "hz": round(hz, 2) if hz else None,
                     "speed": round(fps / hz, 3) if hz else None, "slow": round(r["slow"] / r["s"], 3)})
    perf.sort(key=lambda p: (p["speed"] if p["speed"] is not None else 2, -p["seconds"]))
    return {"days": days, "top": top, "systems": systems, "emus": emus, "perf": perf[:80]}


def community(db, now):
    rows = [dict(r) for r in db.execute("SELECT day, members FROM telegram_days ORDER BY day DESC LIMIT 120")]
    rows.reverse()
    return {"telegram": rows}
