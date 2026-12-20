"""The admin area (https://fliperos-admin.juniorter.in): the Matchmaker's
moderation and the FliperOS statistics, on a second port of the same server
(ADMIN_PORT, 8081), behind Cloudflare Access (access.py: every request,
page or WebSocket, carries the admin's token, checked here again).

    GET /, /admin.js, /admin.css     the page (matchmaker/web, no build, nothing from outside)
    GET /ws                          the WebSocket of the page (same origin only)

The websockets library answers only GET, so everything the page asks or
does goes over its WebSocket:

    page -> server  {"id": 7, "op": "player", "who": "KIWI#0f3d"}
    server -> page  {"id": 7, "ok": true, "data": {...}}  or  {"id": 7, "ok": false, "error": "code"}
    server -> page  {"t": "live", "data": {...}}            (every LIVE_EVERY s: who is online now)

Reading: overview, live, players, player, reports, bans, words, audit, ledger, games
(online), installs, played (the cabinets' usage report, usage.py), community,
parties (the party games played and the ping between the cabinets, stats.parties),
packages (what the Telegram group's bot checked, packages.py),
emulators (the recipes at their projects' newest code and the queue of the workflow Emuladores, emulators.py).
Doing (each one goes to admin_log with the admin's e-mail): ban, unban, kick,
nick, nick_free, close_reports, close_party, word_add, word_del,
pkg_approve, pkg_revoke (through the bot's workflow, packages.py),
emu_queue, emu_unqueue, emu_launch (emulators.py: GitHub runs one at a time,
emulators_loop sends the next request).

The charts' queries run in a thread on a read-only connection (SQLite WAL),
so they never hold the cabinets' WebSocket loop.
"""
import asyncio
import json
import logging
import os
import sqlite3
import time
from http import HTTPStatus

from websockets.datastructures import Headers
from websockets.exceptions import ConnectionClosed
from websockets.http11 import Response

from . import admin, stats
from .access import HEADER
from .emulators import Emulators, EmulatorsError
from .packages import Packages, PackagesError
from .turn import month_of

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
FILES = {"/": ("index.html", "text/html; charset=utf-8"),
         "/admin.js": ("admin.js", "text/javascript; charset=utf-8"),
         "/admin.css": ("admin.css", "text/css; charset=utf-8"),
         "/favicon.svg": ("favicon.svg", "image/svg+xml"),
         "/flags.woff2": ("flags.woff2", "font/woff2")}
CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
LIVE_EVERY = 2.0
KICK_MINUTES = 10           # a kick is a short ban: the cabinet reconnects by itself at once
NICK_CLOSE = 1012           # "service restart": the cabinet reconnects and plays with its new nickname
MAX_MESSAGE = 8192
EMULATORS_EVERY = 60.0      # how often the queue of the workflow Emuladores looks at GitHub

log = logging.getLogger("matchmaker.admin")


def respond(status, body, ctype="text/plain; charset=utf-8"):
    if isinstance(body, str):
        body = body.encode()
    headers = Headers([("Content-Type", ctype), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
                       ("Content-Security-Policy", CSP), ("X-Frame-Options", "DENY"),
                       ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
                       ("X-Robots-Tag", "noindex, nofollow"), ("Connection", "close")])
    return Response(status.value, status.phrase, headers, body)


class AdminError(Exception):
    pass


def num(value, lo, hi, default=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        if default is None:
            raise AdminError("bad")
        return default
    if not lo <= value <= hi:
        raise AdminError("bad")
    return value


class Admin:
    def __init__(self, server, access, db_path=":memory:", packages=None, emulators=None):
        self.server, self.access, self.db_path = server, access, db_path
        self.packages = packages or Packages.from_env(os.environ)
        self.emulators = emulators or Emulators.from_env(os.environ)
        self.sockets = set()

    async def emulators_loop(self):
        """The queue of the workflow Emuladores follows GitHub with the page closed too."""
        while True:
            try:
                await asyncio.to_thread(self.emulators.tick)
            except EmulatorsError as e:
                log.warning("emulators: GitHub (%s)", e)
            except Exception:
                log.exception("emulators tick")
            await asyncio.sleep(EMULATORS_EVERY)

    # -- HTTP: the page, and the gate of the WebSocket --
    async def http(self, connection, request):
        path = request.path.split("?", 1)[0]
        email = await self.access.email(request.headers.get(HEADER))
        if email is None:
            return respond(HTTPStatus.FORBIDDEN, "forbidden\n")
        if path == "/ws":
            if not self.access.origin_ok(request.headers.get("Origin")):
                return respond(HTTPStatus.FORBIDDEN, "forbidden\n")
            connection.admin_email = email
            return None
        entry = FILES.get(path)
        if entry is None:
            return respond(HTTPStatus.NOT_FOUND, "not found\n")
        try:
            with open(os.path.join(WEB, entry[0]), "rb") as f:
                return respond(HTTPStatus.OK, f.read(), entry[1])
        except OSError:
            return respond(HTTPStatus.NOT_FOUND, "not found\n")

    async def handler(self, ws):
        email = getattr(ws, "admin_email", None)
        if email is None:
            return
        self.sockets.add(ws)
        pusher = asyncio.create_task(self.push_live(ws))
        try:
            async for raw in ws:
                try:
                    msg = json.loads(raw)
                except ValueError:
                    continue
                if not isinstance(msg, dict):
                    continue
                answer = {"id": msg.get("id")}
                try:
                    answer.update(ok=True, data=await self.do(email, msg))
                except AdminError as e:
                    answer.update(ok=False, error=str(e))
                except Exception:          # one bad request does not take the page down
                    log.exception("admin op %r", msg.get("op"))
                    answer.update(ok=False, error="server")
                await ws.send(json.dumps(answer, separators=(",", ":")))
        except ConnectionClosed:
            pass
        finally:
            pusher.cancel()
            self.sockets.discard(ws)

    async def push_live(self, ws):
        try:
            while True:
                await ws.send(json.dumps({"t": "live", "data": self.live()}, separators=(",", ":")))
                await asyncio.sleep(LIVE_EVERY)
        except ConnectionClosed:
            pass

    # -- Reading --
    async def query(self, fn, *args):
        """fn(db, *args) on a read-only connection, in a thread (the test's
        in-memory database: on the server's own connection)."""
        if self.db_path == ":memory:":
            return fn(self.server.store.db, *args)

        def run():
            db = sqlite3.connect("file:%s?mode=ro" % self.db_path, uri=True)
            db.row_factory = sqlite3.Row
            try:
                return fn(db, *args)
            finally:
                db.close()
        return await asyncio.to_thread(run)

    def live(self):
        s = self.server
        store = s.store
        players = []
        for p in s.hub.players.values():
            party = s.parties.party_of(p)
            players.append(dict(p.public(), country=admin.who(store, p.id)["country"], since=getattr(p, "since", None), party=party.id if party else None,
                                knocking=p.id in s.parties.knocking))
        players.sort(key=lambda p: (p["nick"], p["tag"]))
        parties = []
        for party in s.parties.by_id.values():
            parties.append({"id": party.id, "game": party.game, "emu": party.emu, "ft": party.ft, "max": party.max,
                            "open": party.open, "approve": party.approve, "opened": getattr(party, "opened", None),
                            "host": admin.who(store, party.host.id),
                            "members": [dict(admin.who(store, p.id), state=p.info["state"])
                                        for p, _ in party.members.values()],
                            "knocks": len(party.knocks)})
        now = s.results.wall()
        duels = []
        for pid, d in s.results.games.items():
            duels.append({"party": pid, "game": d["game"], "ft": d["ft"], "p1": admin.who(store, d["p1"]),
                          "p2": admin.who(store, d["p2"]), "seconds": round((d["done"] or now) - d["started"]),
                          "reports": len(d["reports"]), "done": bool(d["done"]), "status": d.get("status"),
                          "why": d.get("why")})
        month = month_of(time.time())
        return {"at": time.time(), "players": players, "parties": parties, "duels": duels,
                "fists": len(s.duels.fists),
                "turn": {"month": month, "bytes": store.turn_bytes(month), "cap": s.turn.cap,
                         "enabled": s.turn.enabled}}

    def row(self, msg):
        row = admin.find(self.server.store, msg.get("who", ""))
        if row is None:
            raise AdminError("who")
        return row

    def online(self, cab_id):
        return self.server.hub.players.get(cab_id)

    async def do(self, email, msg):
        op = msg.get("op")
        store = self.server.store
        tz = num(msg.get("tz"), -14 * 3600, 14 * 3600, 0)
        if op == "overview":
            data = await self.query(stats.overview, time.time(), tz)
            data["integrity"] = self.server.integrity      # (the daily check of the ledger and the records)
            return data
        if op == "games":
            return await self.query(stats.games, time.time(), num(msg.get("days"), 1, 400, 30))
        if op == "installs":
            data = await self.query(stats.installs, time.time(), tz)
            seen = getattr(getattr(self.server, "levels", None), "seen", None) or {}
            data["published"] = max(seen) if seen else None     # the newest update in updates/index
            return data
        if op == "played":
            return await self.query(stats.played, time.time(), num(msg.get("days"), 1, 400, 30))
        if op == "parties":
            cab = self.row(msg)["id"] if msg.get("who") else None
            return await self.query(stats.parties, time.time(), num(msg.get("days"), 1, 400, 30), cab)
        if op == "community":
            return await self.query(stats.community, time.time())
        if op == "live":
            return self.live()
        if op == "players":
            text = msg.get("text") or ""
            if not isinstance(text, str) or len(text) > 40:
                raise AdminError("bad")
            return admin.players_data(store, text, 200)
        if op == "player":
            data = admin.player_data(store, self.row(msg))
            data["online"] = self.online(data["id"]) is not None
            return data
        if op == "reports":
            return admin.reports_data(store, msg.get("all") is True)
        if op == "bans":
            return admin.bans_data(store)
        if op == "words":
            return store.words()
        if op == "audit":
            return await self.query(stats.audit, num(msg.get("limit"), 1, 500, 100))
        if op == "ledger":
            return self.server.check_integrity()           # (the ledger, its gaps and the records, now)
        if op == "packages":
            return await self.package_call(self.packages.list)
        if op == "package":
            return await self.package_call(self.packages.get, msg.get("sha"))
        if op == "emulators":
            return await self.emulator_call(self.emulators.status, msg.get("refresh") is True)
        return await self.act(email, op, msg)

    async def emulator_call(self, fn, *args):
        try:
            return await asyncio.to_thread(fn, *args)
        except EmulatorsError as e:
            raise AdminError("emu_" + str(e))

    async def package_call(self, fn, *args):
        """The Worker and GitHub are slow next to the loop: in a thread."""
        try:
            return await asyncio.to_thread(fn, *args)
        except PackagesError as e:
            raise AdminError("pkg_" + str(e))

    # -- Doing --
    async def close_online(self, cab_id, code, reason):
        player = self.online(cab_id)
        ws = getattr(player, "ws", None) if player else None
        if ws is not None:
            await ws.close(code, reason)

    async def act(self, email, op, msg):
        from .app import BANNED_CLOSE
        store = self.server.store
        if op in ("ban", "kick"):
            row = self.row(msg)
            if op == "kick":
                minutes = num(msg.get("minutes"), 1, 24 * 60, KICK_MINUTES)
                until = admin.ban_cabinet(store, row, minutes / 1440.0, "kick")
                detail = {"minutes": minutes}
            else:
                days = msg.get("days")
                days = None if days in (None, 0) else num(days, 0.01, 36500)
                reason = msg.get("reason") or "fairplay"
                if not isinstance(reason, str) or len(reason) > 80:
                    raise AdminError("bad")
                until = admin.ban_cabinet(store, row, days, reason)
                detail = {"days": days, "reason": reason}
            await self.close_online(row["id"], BANNED_CLOSE, "banned")
            store.admin_log(email, op, row["id"], detail)
            return {"id": row["id"], "until": until}
        if op == "unban":
            row = self.row(msg)
            done = store.unban(row["key_hash"])
            store.admin_log(email, op, row["id"])
            return {"id": row["id"], "unbanned": done}
        if op in ("nick", "nick_free"):
            row = self.row(msg)
            if op == "nick_free":
                store.lock_nick(row["id"], None)
                nick, tag = None, row["tag"]
            else:
                try:
                    nick, tag = admin.set_nick(store, row, msg.get("nick"))
                except ValueError:
                    raise AdminError("nick")
            await self.close_online(row["id"], NICK_CLOSE, "nickname")
            store.admin_log(email, op, row["id"], {"nick": nick})
            return {"id": row["id"], "nick": nick, "tag": tag}
        if op == "close_reports":
            if msg.get("who") is not None:
                row = self.row(msg)
                n = store.close_reports(target=row["id"])
                target = row["id"]
            else:
                ids = msg.get("ids")
                if not isinstance(ids, list) or not ids or len(ids) > 500 or \
                        not all(isinstance(i, int) and not isinstance(i, bool) for i in ids):
                    raise AdminError("bad")
                n = store.close_reports(ids=ids)
                target = ",".join(map(str, ids[:20]))
            store.admin_log(email, op, target, {"closed": n})
            return {"closed": n}
        if op == "close_party":
            notes = self.server.parties.close(msg.get("party"))
            if notes is None:
                raise AdminError("gone")
            await self.server.notify(notes)
            store.admin_log(email, op, msg.get("party"))
            return {"closed": msg.get("party")}
        if op == "pkg_approve":
            done = await self.package_call(self.packages.approve, msg.get("sha"))
            store.admin_log(email, op, "pkg:" + done["sha256"][:16], {"name": done["name"]})
            return done
        if op == "pkg_revoke":
            done = await self.package_call(self.packages.revoke, msg.get("sha"), msg.get("reason"))
            store.admin_log(email, op, "pkg:" + done["sha256"][:16], {"reason": " ".join(str(msg.get("reason")).split())[:80]})
            return done
        if op == "emu_queue":
            done = await self.emulator_call(self.emulators.enqueue, msg.get("names"))
            store.admin_log(email, op, ",".join(done["added"])[:200])
            # The next request goes now if GitHub is free, not at the next minute.
            asyncio.create_task(asyncio.to_thread(self.emulators.tick))
            return done
        if op == "emu_unqueue":
            done = await self.emulator_call(self.emulators.unqueue, msg.get("name"))
            store.admin_log(email, op, str(msg.get("name"))[:80])
            return done
        if op == "emu_launch":
            done = await self.emulator_call(self.emulators.launch, msg.get("run"), msg.get("force") is True)
            store.admin_log(email, op, "run:%s" % msg.get("run"), {"force": msg.get("force") is True})
            asyncio.create_task(asyncio.to_thread(self.emulators.tick))
            return done
        if op in ("word_add", "word_del"):
            word = msg.get("word")
            if not isinstance(word, str) or not 2 <= len(word.strip()) <= 24:
                raise AdminError("bad")
            (store.add_word if op == "word_add" else store.del_word)(word.strip())
            store.admin_log(email, op, word.strip().upper())
            return store.words()
        raise AdminError("op")
