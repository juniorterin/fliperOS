#!/usr/bin/env python3
"""The ping between two cabinets (fliperos-setup/gui/feping.py), over a
simulated internet: two homes behind port-restricted NATs (the usual home
router), a STUN server and the Matchmaker server passing the "probe"
messages. No sockets, no threads: the test drives Prober.run's steps.

    docker run --rm -v "$PWD:/w" -w /w fliperos-guitest python3 tests/test_feping.py
"""
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "fliperos-setup", "gui"))

import fenat  # noqa: E402
import feping  # noqa: E402

STUN = ("9.9.9.9", 3478)
STEP = 0.05


class Net:
    """Packets go out on one step and arrive on the next. A NAT lets a packet
    in to a cabinet's public address only from where that cabinet has sent
    to (port-restricted cone); a home's LAN address is not reachable from the
    other home."""

    def __init__(self):
        self.homes = {}         # name -> {"lan", "public", "sent_to", "inbox", "prober"}
        self.flight = []        # (to name, data, from addr)

    def add(self, name, lan, public):
        self.homes[name] = {"lan": lan, "public": public, "sent_to": set(), "inbox": []}

    def sendto(self, name, data, addr):
        home = self.homes[name]
        addr = tuple(addr)
        home["sent_to"].add(addr)
        if addr == STUN:
            msg = fenat.parse(data)
            if msg:
                ip, port = home["public"]
                reply = fenat.message(fenat.BINDING | fenat.SUCCESS, msg[1],
                                      [(fenat.A_XOR_MAPPED, fenat.xor_addr(ip, port))])
                self.flight.append((name, reply, STUN))
            return
        for other, h in self.homes.items():
            if other != name and addr == h["public"]:
                self.flight.append((other, data, home["public"]))

    def deliver(self):
        flight, self.flight = self.flight, []
        for name, data, src in flight:
            home = self.homes[name]
            if src == STUN or src in home["sent_to"]:
                home["inbox"].append((data, src))


class Sock:
    def __init__(self, net, name):
        self.net, self.name = net, name

    def getsockname(self):
        return tuple(self.net.homes[self.name]["lan"])

    def sendto(self, data, addr):
        self.net.sendto(self.name, data, addr)

    def setblocking(self, flag):
        pass

    def close(self):
        pass


class World:
    def __init__(self):
        self.net = Net()
        self.now = 0.0
        self.probers = {}       # name -> Prober
        self.ids = {}           # name -> cabinet id on the server
        self.server = []        # probe messages on their way (one step)

    def cabinet(self, name, cab_id, lan, public):
        self.net.add(name, lan, public)
        lan_ip = lan[0]

        def send(msg, name=name):
            self.server.append((name, msg))

        p = feping.Prober(send, clock=lambda: self.now, stun_server=STUN,
                          lan=lambda: {"lan": lan_ip}, sock=Sock(self.net, name))
        self.probers[name], self.ids[name] = p, cab_id
        return p

    def step(self):
        """One turn of each Prober.run, then the network and the server move."""
        for name, p in self.probers.items():
            while not p.jobs.empty():
                kind, arg = p.jobs.get_nowait()
                if kind == "want":
                    p.on_want(arg, self.now)
                else:
                    p.on_probe(arg, self.now)
            p.tick(self.now)
            inbox, self.net.homes[name]["inbox"] = self.net.homes[name]["inbox"], []
            for data, src in inbox:
                p.on_packet(data, src, self.now)
        self.now += STEP
        self.net.deliver()
        server, self.server = self.server, []
        by_id = {i: n for n, i in self.ids.items()}
        for name, msg in server:
            to = by_id.get(msg.get("to"))
            if to is not None:
                self.probers[to].handle({"t": "probe", "from": self.ids[name], "data": msg["data"]})

    def run(self, seconds):
        for _ in range(int(seconds / STEP)):
            self.step()


class PingTest(unittest.TestCase):
    def setUp(self):
        self.w = World()
        self.b = self.w.cabinet("b", 2, ("192.168.1.20", 5000), ("2.2.2.2", 7000))
        self.w.run(1.0)                          # B is online for a while: it knows its address

    def test_the_first_ask_waits_for_the_public_address(self):
        """A just came online and B is already on its screen: the first ask
        used to go out with A's LAN address only (before the STUN answer),
        B sent its pings to that inside address, the routers stayed closed
        and the card showed --MS for the 90 s of FRESH_FAILED."""
        a = self.w.cabinet("a", 1, ("192.168.0.10", 5000), ("1.1.1.1", 6000))
        a.want([2])                              # on the screen before the first tick
        self.w.run(8.0)
        self.assertIsInstance(a.rtt(2), int)
        self.assertLess(a.rtt(2), 200)

    def test_an_address_that_arrives_mid_measure_joins_it(self):
        """B asks A right when A came online: A answers before its STUN does,
        then sends its public address too, and B punches to it."""
        a = self.w.cabinet("a", 1, ("192.168.0.10", 5000), ("1.1.1.1", 6000))
        self.b.want([1])
        self.w.run(8.0)
        self.assertIsInstance(self.b.rtt(1), int)

    def test_no_stun_answer_still_measures_after_the_wait(self):
        """Without the STUN (blocked), the ask still goes out after STUN_WAIT."""
        a = self.w.cabinet("a", 1, ("192.168.0.10", 5000), ("1.1.1.1", 6000))
        sent = []
        a.send = lambda m: sent.append(m)
        a.stun_server = ("9.9.9.8", 3478)        # nobody answers there
        a.want([2])
        self.w.run(feping.STUN_WAIT - STEP * 2)
        self.assertEqual(sent, [])
        self.w.run(STEP * 10)
        self.assertEqual([m["to"] for m in sent], [2])


if __name__ == "__main__":
    unittest.main()
