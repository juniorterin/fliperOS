"""Everyone online plays the same FliperOS: the server reads the update list
(updates/index of the repository, the one each cabinet's fliperos-update
reads) and lets in only a cabinet at the newest update (its "level" in the
hello). One below gets {"t": "error", "code": "update", "need": N}; the
Matchmaker then updates it (fliperos-update goto latest) and comes back.

A new update counts only GRACE seconds after the server first saw it: the
list comes through GitHub's cache (up to 5 minutes), and a cabinet that
still sees the one before would be sent away with nothing to install. The
updates already there when the server starts count at once. Until the list
was read once, nobody is held back (no GitHub, no lockout).
"""
import os
import time
import urllib.request

INDEX_URL = os.environ.get("MATCHMAKER_UPDATE_INDEX",
                           "https://raw.githubusercontent.com/juniorterin/fliperOS/main/updates/index")
REFRESH = 300.0               # how often the list is read again
GRACE = 600.0                 # seconds a new update waits before it is required
TIMEOUT = 20


def parse(text):
    """The update numbers in the list (lines "N<TAB>commit<TAB>...")."""
    out = []
    for line in text.splitlines():
        head = line.split("\t", 1)[0]
        if head.isdigit() and "\t" in line:
            out.append(int(head))
    return out


def fetch(url=INDEX_URL):
    with urllib.request.urlopen(url, timeout=TIMEOUT) as r:
        return r.read().decode("utf-8", errors="replace")


class Levels:
    def __init__(self, clock=time.monotonic, enabled=None):
        self.clock = clock
        self.seen = {}                # update number -> when the server first saw it
        self.read_at = None           # the last time the list was read
        if enabled is None:
            enabled = os.environ.get("MATCHMAKER_REQUIRE_LATEST", "1") != "0"
        self.enabled = enabled

    def due(self):
        return self.read_at is None or self.clock() - self.read_at >= REFRESH

    def update(self, text):
        """A fresh copy of the list."""
        now = self.clock()
        first = not self.seen
        for n in parse(text):
            if n not in self.seen:
                self.seen[n] = now - GRACE if first else now
        self.read_at = now

    def failed(self):
        self.read_at = self.clock()   # (tried: again in REFRESH; what it had stays)

    def required(self):
        """The update a cabinet must be at, or None (nothing required)."""
        if not self.enabled:
            return None
        now = self.clock()
        ready = [n for n, at in self.seen.items() if now - at >= GRACE]
        return max(ready) if ready else None

    def refuse(self, level):
        """The update a cabinet at `level` must install first, or None (it may play)."""
        need = self.required()
        if need is None:
            return None
        if isinstance(level, bool) or not isinstance(level, int) or level < need:
            return need
        return None
