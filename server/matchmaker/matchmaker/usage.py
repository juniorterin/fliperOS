"""The cabinets' daily usage report (FliperOS's config/fliperos-report): every
installed cabinet, Matchmaker or not, sends it once a day unless its owner
turned it off (Setup > System > USAGE REPORT). It is anonymous:

- **id:** a random id made by the cabinet, not tied to a person, the cabinet's name or its address.
- **machine:** the sha256 of the address the machine's network card came with
  from the factory (fliperos-report machine_card): a reinstall on the same
  machine is the same cabinet. Never kept as it came: the row's key is an HMAC
  of it under the server's own key (MACHINE_LABEL), so the database holds not
  even the hash.
- **IP:** never written; only the country Cloudflare reads from it (CF-IPCountry).
- **Games:** go into the per-day sums WITHOUT the id (game_days, perf_days).

    GET /v1/usage?d=<base64url(zlib(JSON))>  ->  204 (kept), 400 (not a report), 429 (too many)

The JSON (every field optional except v, id and seq; the server cuts what is too long):

    {"v": 1, "id": "<32 hex>", "machine": "<64 hex>", "seq": 12, "days": ["2026-12-03", ...],
     "version": "0.31", "level": 128, "base": 125, "hold": null,
     "hw": {"gpus": [{"name", "driver", "ids": "1002:6611"}], "cpu": "...", "ram_gb": 8},
     "video": {"monitor", "frequency", "boot", "orientation", "connector"},
     "monitors": [{"maker": "SNY", "name": "...", "year": 2004, "digital": false, "connector": "VGA-1"}],
     "pads": [{"name", "ids": "045e:028e", "bus": "USB", "kind": "joystick"}],
     "storage": {"method": "internal", "disk_gb": 500, "free_gb": 120, "games": {"mame": 2232}},
     "extras": ["hbgroovymame", ...], "custom_games": 3,
     "features": {"frontend": "fliperos", "matchmaker": true, "cloud": false, ...},
     "plays": [{"system", "emu", "core", "game", "plays": 3, "seconds": 1200,
                "fps": 59.6, "hz": 59.6, "slow": 12, "fps_seconds": 1100}]}

seq grows with every report a cabinet sends: one it sent again (it got no
answer) is not counted twice. days: the days the cabinet was on since its
last report (the active days count those).

With a machine the row is the machine's (store.usage_report): a report with
another id (the system was installed again) is kept whatever its seq, and the
first report with a machine takes over the row its id had (a cabinet that
reported before the machine came).
"""
import base64
import calendar
import hashlib
import hmac
import json
import re
import time
import zlib

MAX_RAW = 6000              # the base64 text in the URL
MAX_JSON = 64 * 1024        # the JSON once inflated
PER_IP_HOUR = 30            # reports from one address in an hour (in memory only)
DAYS_BACK = 35              # the oldest active day a report may bring
INSTALL_DAYS = 400          # an install that sent nothing for this long leaves `installs`

ID = re.compile(r"^[0-9a-f]{32}$")
MACHINE = re.compile(r"^[0-9a-f]{64}$")
MACHINE_LABEL = "usage-machine"     # profile.Signer.derive: the key of the machines' HMAC
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
KEY = re.compile(r"^[a-z0-9_.+-]{1,40}$")
IDS = re.compile(r"^[0-9a-f]{4}:[0-9a-f]{4}$")
COUNTRY = re.compile(r"^[A-Z]{2}$")


class Bad(Exception):
    pass


def text(v, n=80):
    if not isinstance(v, str):
        return None
    v = "".join(c for c in v if c.isprintable()).strip()
    return v[:n] or None


def key(v):
    v = text(v, 40)
    return v.lower() if v and KEY.match(v.lower()) else None


def number(v, lo, hi, cast=int):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return cast(min(hi, max(lo, v)))


def flag(v):
    return v if isinstance(v, bool) else None


def items(v, n):
    return [x for x in v if isinstance(x, dict)][:n] if isinstance(v, list) else []


def decode(raw):
    """The report in the URL's d=, or Bad."""
    if not isinstance(raw, str) or not raw or len(raw) > MAX_RAW:
        raise Bad("size")
    try:
        packed = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
        inflater = zlib.decompressobj()
        data = inflater.decompress(packed, MAX_JSON)
        if inflater.unconsumed_tail:
            raise Bad("size")
        report = json.loads(data)
    except (ValueError, zlib.error):
        raise Bad("format")
    if not isinstance(report, dict) or report.get("v") != 1:
        raise Bad("format")
    return report


def clean(report, today):
    """What is kept of a report (everything cut to size), or Bad."""
    rid = report.get("id")
    seq = number(report.get("seq"), 0, 10**9)
    if not isinstance(rid, str) or not ID.match(rid) or seq is None:
        raise Bad("id")
    oldest = time.strftime("%Y-%m-%d", time.gmtime(calendar.timegm(time.strptime(today, "%Y-%m-%d")) - DAYS_BACK * 86400))
    days = sorted({d for d in report.get("days", []) if isinstance(d, str) and DAY.match(d) and oldest <= d <= today}
                  if isinstance(report.get("days"), list) else set())
    hw = report.get("hw") if isinstance(report.get("hw"), dict) else {}
    video = report.get("video") if isinstance(report.get("video"), dict) else {}
    storage = report.get("storage") if isinstance(report.get("storage"), dict) else {}
    features = report.get("features") if isinstance(report.get("features"), dict) else {}
    games = storage.get("games") if isinstance(storage.get("games"), dict) else {}
    machine = report.get("machine")
    out = {
        "id": rid, "inst": rid, "machine": machine if isinstance(machine, str) and MACHINE.match(machine) else None,
        "seq": seq, "days": days or [today],
        "version": text(report.get("version"), 16), "level": number(report.get("level"), 0, 100000),
        "base": number(report.get("base"), 0, 100000), "hold": number(report.get("hold"), 0, 100000),
        "hw": {"gpus": [{"name": text(g.get("name")), "driver": key(g.get("driver")),
                         "ids": g.get("ids") if isinstance(g.get("ids"), str) and IDS.match(g["ids"]) else None}
                        for g in items(hw.get("gpus"), 4)],
               "cpu": text(hw.get("cpu")), "ram_gb": number(hw.get("ram_gb"), 0, 4096)},
        "video": {k: text(video.get(k), 32) for k in ("monitor", "frequency", "boot", "orientation", "connector")},
        "monitors": [{"maker": text(m.get("maker"), 3), "name": text(m.get("name"), 13),
                      "year": number(m.get("year"), 1990, 2100), "digital": flag(m.get("digital")),
                      "connector": text(m.get("connector"), 24)} for m in items(report.get("monitors"), 4)],
        "pads": [{"name": text(p.get("name"), 60), "bus": text(p.get("bus"), 12), "kind": key(p.get("kind")),
                  "ids": p.get("ids") if isinstance(p.get("ids"), str) and IDS.match(p["ids"]) else None}
                 for p in items(report.get("pads"), 16)],
        "storage": {"method": key(storage.get("method")), "disk_gb": number(storage.get("disk_gb"), 0, 10**6),
                    "free_gb": number(storage.get("free_gb"), 0, 10**6),
                    "games": {k: number(v, 0, 10**6) for k, v in list(games.items())[:120]
                              if key(k) and number(v, 0, 10**6) is not None}},
        "extras": sorted({key(e) for e in report.get("extras", []) if key(e)})[:40]
        if isinstance(report.get("extras"), list) else [],
        "custom_games": number(report.get("custom_games"), 0, 10**5),
        "features": {k: (flag(v) if isinstance(v, bool) else key(v)) for k, v in list(features.items())[:30]
                     if key(k) and (isinstance(v, bool) or key(v))},
        "plays": [],
    }
    for p in items(report.get("plays"), 100):
        game, system = key(p.get("game")), key(p.get("system"))
        seconds = number(p.get("seconds"), 0, 86400 * DAYS_BACK)
        if not game or not system or not seconds:
            continue
        fps_seconds = number(p.get("fps_seconds"), 0, seconds) or 0
        out["plays"].append({"system": system, "emu": key(p.get("emu")) or "", "core": key(p.get("core")) or "",
                             "game": game, "plays": number(p.get("plays"), 0, 10**5) or 0, "seconds": seconds,
                             "fps": number(p.get("fps"), 0, 1000, float), "hz": number(p.get("hz"), 0, 1000, float),
                             "slow": number(p.get("slow"), 0, seconds) or 0, "fps_seconds": fps_seconds})
    return out


def machine_id(key, machine):
    """The row's key for a machine: 32 hex of an HMAC of its hash."""
    return hmac.new(key, bytes.fromhex(machine), hashlib.sha256).hexdigest()[:32]


class Usage:
    def __init__(self, store, key, clock=time.time):
        self.store, self.key, self.clock = store, key, clock
        self.recent = {}            # address -> [times] (the hourly limit; never written)

    def limited(self, ip):
        now = self.clock()
        seen = [t for t in self.recent.get(ip, ()) if now - t < 3600]
        if len(self.recent) > 10000:
            self.recent = {k: v for k, v in self.recent.items() if v and now - v[-1] < 3600}
        if len(seen) >= PER_IP_HOUR:
            self.recent[ip] = seen
            return True
        self.recent[ip] = seen + [now]
        return False

    def take(self, raw, ip, country):
        """A report from the URL: "kept", "again" (its seq came already) or Bad."""
        if self.limited(ip or "?"):
            raise Bad("limit")
        today = time.strftime("%Y-%m-%d", time.gmtime(self.clock()))
        report = clean(decode(raw), today)
        machine = report.pop("machine")
        if machine:
            report["id"] = machine_id(self.key, machine)
        country = country if isinstance(country, str) and COUNTRY.match(country) and country not in ("XX", "T1") \
            else None
        return self.store.usage_report(report, country, today)
