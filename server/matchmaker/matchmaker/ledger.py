"""The ledger (phase 4, FairPlay): every match that counted, chained.

Each entry is the canonical JSON of {"prev": the hash of the entry before,
"match": the match}; its hash is the sha256 of that text, signed with the
server's Ed25519 key (the one of the profiles, kept only in Coolify) over
"fliperos-ledger-v1\\n" + hash. Changing an old match, or taking one out,
breaks every hash after it, and a new hash needs the key. The head (the last
hash and its signature) goes in every signed profile and on GET /ledger, so
it can be written down outside the server (the repository, the site) and
the history checked against it later (verify).

A GitHub Actions job (.github/workflows/ledger-anchor.yml) writes the head
down once a day on the repository's `ledger` branch (heads.txt: "date n hash
sig kid" per line, its signature checked): verify(anchors=) checks that the
chain still passes through each of them.
"""
import hashlib
import json

from . import profile

GENESIS = "0" * 64
DOMAIN = b"fliperos-ledger-v1\n"


def read_anchors(text):
    """[(n, hash)] of a heads.txt ("date n hash sig kid" per line; # comments)."""
    out = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 3 and not line.lstrip().startswith("#") and parts[1].isdigit():
            out.append((int(parts[1]), parts[2]))
    return out


def entry_text(prev, match):
    return profile.canonical({"prev": prev, "match": match})


def entry_hash(prev, match):
    return hashlib.sha256(entry_text(prev, match).encode()).hexdigest()


class Ledger:
    def __init__(self, store, signer):
        self.store, self.signer = store, signer

    def head(self):
        """{"n", "hash", "sig", "kid"} of the last entry (n 0: none yet)."""
        row = self.store.db.execute("SELECT id, hash, sig FROM ledger ORDER BY id DESC LIMIT 1").fetchone()
        if row is None:
            return {"n": 0, "hash": GENESIS, "sig": None, "kid": self.signer.kid}
        return {"n": row["id"], "hash": row["hash"], "sig": row["sig"], "kid": self.signer.kid}

    def append(self, match):
        """One more match (a dict, canonical JSON): its entry's hash."""
        with self.store.lock:
            prev = self.head()["hash"]
            digest = entry_hash(prev, match)
            sig = profile.b64(self.signer.key.sign(DOMAIN + digest.encode()))
            self.store.db.execute("INSERT INTO ledger (prev, hash, match, sig, at) VALUES (?, ?, ?, ?, ?)",
                                  (prev, digest, profile.canonical(match), sig, self.store.clock()))
        return digest


def verify(store, public_b64, head=None, anchors=()):
    """The chain from the start checks out (each prev, each hash, each
    signature), ends at head (a hash), if given, and passes through each
    anchor ((n, hash): the entry n has that hash; read_anchors). True or False."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    key = Ed25519PublicKey.from_public_bytes(profile.unb64(public_b64))
    want = dict(anchors)
    prev = GENESIS
    for row in store.db.execute("SELECT id, prev, hash, match, sig FROM ledger ORDER BY id"):
        if row["prev"] != prev or entry_hash(prev, json.loads(row["match"])) != row["hash"]:
            return False
        if want.pop(row["id"], row["hash"]) != row["hash"]:
            return False
        try:
            key.verify(profile.unb64(row["sig"]), DOMAIN + row["hash"].encode())
        except InvalidSignature:
            return False
        prev = row["hash"]
    return not want and (head is None or prev == head)
