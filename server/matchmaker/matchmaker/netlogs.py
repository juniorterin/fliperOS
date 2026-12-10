"""The whole lockstep log of a party game, from each cabinet, after the game:
the netstats summary says that a game went badly, the log says why (each
frame's wait, lead and ping, the sums, the rollbacks). The cabinet sends it
xz-compressed in parts, one message each (the WebSocket takes MAX_MESSAGE at
most), at a pace under the server's rate; the server keeps it as a file in
DATA_DIR/netlogs for KEEP_DAYS, and the admin reads it (admin.py netlog).

    {"t": "netlog", "key": "9f3a...", "n": 0, "of": 3, "game": "mame:sf2ce", "data": "<base64>"}
        (part n of `of`; the key is the cabinet's own, random, and goes in the
         game's netstats as "log")
    -> {"t": "netlog", "op": "kept", "key": "9f3a..."}
        (after the last part, or at once for a key already kept: the cabinet
         deletes its copy; with no answer it sends the log again later)
"""
import base64
import binascii
import lzma
import os
import re
import time

from .hub import GAME

KEEP_DAYS = 7                 # how long a log is kept
PART_MAX = 48000              # base64 characters in one part
SIZE_MAX = 4 << 20            # bytes of one compressed log
PARTS_MAX = -(-SIZE_MAX * 4 // 3 // PART_MAX) + 1
LOGS_MAX = 20                 # whole logs one cabinet may send ...
LOGS_WINDOW = 3600.0          # ... in this many seconds
TOTAL_MAX = 2 << 30           # bytes of all the logs kept: past it, new ones are refused
TEXT_MAX = 256 << 20          # bytes a log may grow to when read back (an xz bomb stops here)
KEY = re.compile(r"^[0-9a-f]{16,32}$")
XZ_MAGIC = b"\xfd7zXZ\x00"


def clean_key(v):
    return v if isinstance(v, str) and KEY.match(v) else None


class Netlogs:
    def __init__(self, store, folder, clock=time.monotonic):
        self.store, self.folder, self.clock = store, folder, clock
        if folder:
            os.makedirs(folder, exist_ok=True)

    def path(self, key):
        return os.path.join(self.folder, key + ".log.xz")

    def part(self, player, msg):
        """One part from a cabinet: the answer to send it ("kept" when the log
        is whole and stored, or was already), or None."""
        key = clean_key(msg.get("key"))
        n, of, data = msg.get("n"), msg.get("of"), msg.get("data")
        if (key is None or not self.folder or not isinstance(n, int) or not isinstance(of, int)
                or isinstance(n, bool) or isinstance(of, bool) or not 0 < of <= PARTS_MAX or not 0 <= n < of
                or not isinstance(data, str) or len(data) > PART_MAX):
            return None
        kept = {"t": "netlog", "op": "kept", "key": key}
        if self.store.netlog_owner(key) == player.id:
            player.netlog = None
            return kept
        if self.store.netlog_owner(key) is not None:
            return None                                 # (another cabinet's key)
        cur = getattr(player, "netlog", None)
        if n == 0:
            game = msg.get("game") if isinstance(msg.get("game"), str) and GAME.match(msg["game"]) else None
            cur = player.netlog = {"key": key, "of": of, "game": game, "parts": []}
        if cur is None or cur["key"] != key or cur["of"] != of or len(cur["parts"]) != n:
            player.netlog = None                        # (out of order: it starts over)
            return None
        cur["parts"].append(data)
        if n < of - 1:
            return None
        player.netlog = None
        try:
            blob = base64.b64decode("".join(cur["parts"]), validate=True)
        except (binascii.Error, ValueError):
            return None
        if not blob.startswith(XZ_MAGIC) or len(blob) > SIZE_MAX:
            return None
        now = self.clock()
        sent = [t for t in getattr(player, "netlogs_sent", []) if now - t < LOGS_WINDOW]
        if len(sent) >= LOGS_MAX or self.store.netlogs_bytes() + len(blob) > TOTAL_MAX:
            return kept                                 # (refused: the cabinet need not send it again)
        player.netlogs_sent = sent + [now]
        tmp = self.path(key) + ".tmp"
        with open(tmp, "wb") as f:
            f.write(blob)
        os.replace(tmp, self.path(key))
        self.store.add_netlog(key, player.id, cur["game"], len(blob))
        return kept

    def read(self, key):
        """The log as text, or None (not kept, gone, or not xz)."""
        if clean_key(key) is None:
            return None
        try:
            with open(self.path(key), "rb") as f:
                blob = f.read()
            text = lzma.LZMADecompressor().decompress(blob, max_length=TEXT_MAX)
        except (OSError, lzma.LZMAError):
            return None
        return text.decode("ascii", errors="replace")

    def prune(self):
        """Once a day: the logs KEEP_DAYS old (rows and files), and files no row knows."""
        for key in self.store.netlogs_prune(KEEP_DAYS):
            try:
                os.unlink(self.path(key))
            except OSError:
                pass
        if not self.folder:
            return
        known = set(self.store.netlog_keys())
        old = time.time() - KEEP_DAYS * 86400
        for name in os.listdir(self.folder):
            full = os.path.join(self.folder, name)
            key = name.split(".")[0]
            try:
                if key not in known and os.path.getmtime(full) < old:
                    os.unlink(full)
            except OSError:
                pass
