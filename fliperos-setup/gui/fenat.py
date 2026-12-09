"""The way through the internet for the Matchmaker's tunnel: STUN.

STUN (RFC 5389) tells a cabinet the public address its router gives one UDP
port: the WireGuard of the match then listens on that same port, and the two
cabinets open their routers by sending to each other at the same time.

There is no relay (TURN) since 2026-12-09: like Fightcade, two cabinets
without a direct path do not play.

Standard library only, like fews.py.
"""
import os
import select
import socket
import struct
import time

MAGIC = 0x2112A442
STUN_SERVER = ("stun.cloudflare.com", 3478)

# Methods (class bits added below) and attributes.
BINDING, ALLOCATE, REFRESH, SEND, DATA, CREATE_PERMISSION, CHANNEL_BIND = 0x001, 0x003, 0x004, 0x006, 0x007, 0x008, 0x009
REQUEST, INDICATION, SUCCESS, ERROR = 0x0000, 0x0010, 0x0100, 0x0110
A_MAPPED, A_USERNAME, A_INTEGRITY, A_ERROR, A_CHANNEL, A_LIFETIME = 0x0001, 0x0006, 0x0008, 0x0009, 0x000C, 0x000D
A_PEER, A_DATA, A_REALM, A_NONCE, A_RELAYED, A_TRANSPORT = 0x0012, 0x0013, 0x0014, 0x0015, 0x0016, 0x0019
A_XOR_MAPPED, A_SOFTWARE, A_FINGERPRINT = 0x0020, 0x8022, 0x8028
SOFTWARE = b"FliperOS Matchmaker"


class StunError(Exception):
    pass


def message(method_class, tid, attrs=()):
    body = b"".join(attr(t, v) for t, v in attrs)
    return struct.pack("!HHI12s", method_class, len(body), MAGIC, tid) + body


def attr(kind, value):
    pad = (4 - len(value) % 4) % 4
    return struct.pack("!HH", kind, len(value)) + value + b"\0" * pad


def parse(data):
    """(type, tid, {attribute: [values]}) of a STUN message, or None."""
    if len(data) < 20:
        return None
    kind, length, magic, tid = struct.unpack("!HHI12s", data[:20])
    if magic != MAGIC or kind & 0xC000 or 20 + length > len(data):
        return None
    attrs, pos = {}, 20
    while pos + 4 <= 20 + length:
        t, n = struct.unpack("!HH", data[pos:pos + 4])
        attrs.setdefault(t, []).append(data[pos + 4:pos + 4 + n])
        pos += 4 + n + (4 - n % 4) % 4
    return kind, tid, attrs


def xor_addr(ip, port, tid=b""):
    """XOR-*-ADDRESS of an IPv4 address (an IPv6 one also needs its message's tid)."""
    packed = socket.inet_pton(socket.AF_INET6 if ":" in ip else socket.AF_INET, ip)
    key = struct.pack("!I", MAGIC) + tid
    xored = bytes(a ^ b for a, b in zip(packed, key))
    family = 2 if len(packed) == 16 else 1
    return struct.pack("!BBH", 0, family, port ^ (MAGIC >> 16)) + xored


def read_addr(value, tid=None):
    """(ip, port) of a MAPPED-ADDRESS (tid None) or an XOR-*-ADDRESS."""
    if len(value) < 8:
        return None
    family, port = value[1], struct.unpack("!H", value[2:4])[0]
    raw = value[4:20] if family == 2 else value[4:8]
    if tid is not None:
        port ^= MAGIC >> 16
        key = struct.pack("!I", MAGIC) + tid
        raw = bytes(a ^ b for a, b in zip(raw, key))
    return socket.inet_ntop(socket.AF_INET6 if family == 2 else socket.AF_INET, raw), port


def mapped(attrs, tid):
    if A_XOR_MAPPED in attrs:
        return read_addr(attrs[A_XOR_MAPPED][0], tid)
    if A_MAPPED in attrs:
        return read_addr(attrs[A_MAPPED][0])
    return None


def resolve(host, port, family=socket.AF_INET):
    return socket.getaddrinfo(host, port, family, socket.SOCK_DGRAM)[0][4][:2]


def stun_mapped(sock, server=STUN_SERVER, timeout=1.0, tries=3):
    """The public (ip, port) of a UDP socket, by STUN Binding; StunError if no answer."""
    dest = resolve(*server, family=sock.family)
    tid = os.urandom(12)
    req = message(BINDING | REQUEST, tid)
    for _ in range(tries):
        sock.sendto(req, dest)
        end = time.monotonic() + timeout
        while True:
            left = end - time.monotonic()
            if left <= 0 or not select.select([sock], [], [], left)[0]:
                break
            data, _ = sock.recvfrom(2048)
            msg = parse(data)
            if msg and msg[0] == BINDING | SUCCESS and msg[1] == tid:
                addr = mapped(msg[2], tid)
                if addr:
                    return addr
    raise StunError("no STUN answer from %s:%d" % server)


def public_port(port, server=STUN_SERVER, timeout=1.0):
    """Ask STUN from local UDP `port` and let it go: the router keeps the
    mapping for a while, and the WireGuard of the match listens on the same
    port and inherits it. (ip, port) or None."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", port))
        return stun_mapped(s, server, timeout)
    except (OSError, StunError):
        return None
    finally:
        s.close()


def free_udp_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def lan_addrs():
    """This cabinet's IPv4 on the LAN (the one with the default route) and its
    global IPv6, for two cabinets in the same house or with IPv6 on both ends."""
    out = {}
    for family, probe, key in ((socket.AF_INET, ("192.0.2.1", 9), "lan"),
                               (socket.AF_INET6, ("2001:db8::1", 9), "v6")):
        s = socket.socket(family, socket.SOCK_DGRAM)
        try:
            s.connect(probe)
            ip = s.getsockname()[0]
            if family == socket.AF_INET6 and (ip.startswith(("fe80", "fd", "fc")) or ip == "::1"):
                continue
            out[key] = ip
        except OSError:
            pass
        finally:
            s.close()
    return out
