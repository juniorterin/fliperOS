"""Who a cabinet is online: NICK#tag.

The nickname is the cabinet's name (upper case, the same rules as Setup >
System > Cabinet name: A-Z, 0-9, space and dash, up to 12). The tag is four
characters of base36 (digits and lower case), tied to the cabinet's secret:
the server keeps only the sha256 of that secret, and the tag comes from it.
Two cabinets with the same nickname get different tags.
"""
import hashlib
import re

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyz"
TAG_LEN = 4
NICK_MAX = 12
_NICK = re.compile(r"^[A-Z0-9](?:[A-Z0-9 -]{0,%d})$" % (NICK_MAX - 1))
_SECRET = re.compile(r"^[0-9a-f]{64}$")

# The nickname filter (FairPlay v2). The nickname is read in a few forms:
# upper case with the digits that pass for letters turned back (0 O, 1 I, 3 E,
# 4 A, 5 S, 7 T, 8 B, 9 G: a nickname has no other signs), and with a letter said many
# times said once and said twice (FUUUCK is FUCK, NIGGGER is NIGGER).
# SUBSTRINGS may not appear in any form (spaces and dashes out); WORDS (short
# ones, that live inside innocent words: PUTA in COMPUTADOR) may not be one of
# the nickname's words nor the whole of it. The admin adds more words in the
# database (admin.py words add), checked like SUBSTRINGS.
SUBSTRINGS = (
    # English
    "FUCK", "SHIT", "CUNT", "NIGGER", "NIGGA", "FAGGOT", "WHORE", "BITCH", "HITLER", "NAZI", "RAPIST", "PORN",
    # Portuguese
    "PORRA", "CARALHO", "BUCETA", "BOCETA", "PUNHETA", "ARROMBAD", "CUZAO", "MERDA", "PIROCA", "XERECA",
    "VAGABUNDA", "PUTINHA", "FILHADAPUTA", "VIADINHO", "BAITOLA",
    # Spanish
    "PENDEJO", "CABRON", "MARICON", "HIJODEPUTA", "CHINGA", "GILIPOLLAS",
    # Italian
    "CAZZO", "VAFFANCULO", "STRONZO", "MINCHIA", "PUTTANA", "FROCIO",
)
WORDS = ("PUTA", "PUTO", "PUTAS", "VIADO", "CU", "FDP", "VSF", "PQP", "TNC", "CONO", "FAG", "ASS", "DICK",
         "COCK", "SEX", "KKK", "PAU", "ROLA")
_LEET = str.maketrans("01345789", "OIEASTBG")
_REPEAT = re.compile(r"(.)\1+")
_REPEAT3 = re.compile(r"(.)\1\1+")


def forms(text):
    """The forms a filter reads (letters only): leet undone, then with the
    repeats said once and said twice."""
    flat = re.sub(r"[^A-Z]", "", (text or "").upper().translate(_LEET))
    return {flat, _REPEAT.sub(r"\1", flat), _REPEAT3.sub(r"\1\1", flat)}


def blocked(nick, extra=()):
    """The nickname says one of the blocked words (extra: the admin's ones)."""
    words = set()
    for word in re.split(r"[ -]+", nick or ""):
        words |= forms(word)
    whole = forms(nick)
    if any(w in words | whole for w in WORDS):
        return True
    bad = [w for w in (re.sub(r"[^A-Z]", "", str(x).upper()) for x in tuple(SUBSTRINGS) + tuple(extra)) if w]
    return any(w in f for w in bad for f in whole)


def key_hash(secret):
    """The server's handle of a cabinet: sha256 of its 32-byte secret (64 hex)."""
    secret = (secret or "").strip().lower()
    if not _SECRET.match(secret):
        raise ValueError("secret")
    return hashlib.sha256(bytes.fromhex(secret)).hexdigest()


def base36(n, width=TAG_LEN):
    out = []
    for _ in range(width):
        n, r = divmod(n, 36)
        out.append(ALPHABET[r])
    return "".join(reversed(out))


def tags_for(khash):
    """The tags this key may take, best first: the first is its own, the next
    ones are for when a cabinet with the same nickname already has it."""
    n = 0
    while True:
        digest = hashlib.sha256(("%s:%d" % (khash, n)).encode()).digest()
        yield base36(int.from_bytes(digest[:8], "big"))
        n += 1


def clean_nick(nick, extra=()):
    """The nickname as the server keeps it, or ValueError("nick") (not the
    form of a cabinet name, or a blocked word; extra: the admin's words)."""
    nick = re.sub(r"\s+", " ", (nick or "").strip().upper())
    if not _NICK.match(nick) or blocked(nick, extra):
        raise ValueError("nick")
    return nick


def full(nick, tag):
    return "%s#%s" % (nick, tag)


HW_MAX = 4
_HW = re.compile(r"^[0-9a-f]{64}$")


def clean_hw(value):
    """The machine a cabinet says it is (FairPlay v3): the sha256 of each of
    its network cards' own address (feonline.machine_hashes), at most HW_MAX,
    never the address itself. [] when it says nothing (an older Matchmaker, a
    container without a card of its own)."""
    if not isinstance(value, list):
        return []
    out = []
    for item in value[:HW_MAX]:
        if isinstance(item, str) and _HW.match(item) and item not in out:
            out.append(item)
    return out


def machine(key, hw):
    """What the server keeps of a card's hash: an HMAC under its own key
    (profile.Signer.derive), so that its database does not hold even the hash."""
    import hmac
    return hmac.new(key, bytes.fromhex(hw), hashlib.sha256).hexdigest()
