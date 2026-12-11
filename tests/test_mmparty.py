"""The Matchmaker's online party (phase 2): felink's party inside the tunnel
(mmparty.py), the input delay from the tunnel's ping and the file server
that never sends a ROM through the relay.

The real thing (two cabinets behind NATs) is the NAT lab's party-eim and
party-symmetric (tools/matchmaker/natlab/natlab.sh). Plain Python 3:

    MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd -W):/w" -w /w fliperos-tests python3 tests/test_mmparty.py
"""
import os
import socket
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "fliperos-setup", "gui"))

import felink  # noqa: E402
import mmparty  # noqa: E402

LOCKSTEP = {"id": "netplay", "emulator": "groovymame", "min": 2, "max": 2, "players": 2, "fixed": True,
            "order": "master-first", "step": 0, "port": 55440, "netplay": True, "lockstep": True}
ROLLBACK = {"id": "netplay", "emulator": "retroarch", "min": 2, "max": 4, "players": 4, "fixed": False,
            "order": "master-first", "step": 0, "port": 55435, "netplay": True, "late": True, "core": "x"}


class DelayTests(unittest.TestCase):
    def test_lockstep_covers_half_the_ping_and_a_margin(self):
        self.assertEqual(felink.online_delay(1, LOCKSTEP), 1)
        self.assertEqual(felink.online_delay(22, LOCKSTEP), 2)
        self.assertEqual(felink.online_delay(150, LOCKSTEP), 6)

    def test_rollback_takes_the_dojo_delay(self):
        # ceil(ping/32) - 3 (Flycast Dojo): none below ~96 ms, then a little, up to 4.
        self.assertEqual(felink.online_delay(22, ROLLBACK), 0)
        self.assertEqual(felink.online_delay(96, ROLLBACK), 0)
        self.assertEqual(felink.online_delay(97, ROLLBACK), 1)
        self.assertEqual(felink.online_delay(160, ROLLBACK), 2)
        self.assertEqual(felink.online_delay(400, ROLLBACK), 4)
        # Flycast's GGPO and the RetroArch net play: delay 0 is still online.
        members = [{"number": 1, "name": "A", "ip": "10.207.0.1"}, {"number": 2, "name": "B", "ip": "10.207.0.2"}]
        plan = felink.make_plan(dict(ROLLBACK, input_delay=0), members)
        self.assertEqual(plan["input_delay"], 0)
        cfg = felink.netplay_cfg(ROLLBACK, [1], 0)
        self.assertIn('netplay_input_latency_frames_min = "0"', cfg)
        self.assertIn('netplay_input_latency_frames_range = "2"', cfg)
        self.assertIn('netplay_input_latency_frames_range = "0"', felink.netplay_cfg(ROLLBACK, [1]))

    def test_the_groovymame_rollback_online_small_delay_and_mode_rollback(self):
        mame_rb = dict(LOCKSTEP, rollback=True)
        self.assertEqual(felink.online_delay(150, mame_rb), 2)                  # refaz o resto (Dojo)
        members = [{"number": 1, "name": "A", "ip": "10.207.0.1"}, {"number": 2, "name": "B", "ip": "10.207.0.2"}]
        self.assertNotIn("rollback", felink.make_plan(mame_rb, members))        # no cabo: lockstep
        plan = felink.make_plan(dict(mame_rb, input_delay=2), members)
        self.assertTrue(plan["rollback"])
        home = tempfile.mkdtemp()
        felink.mame_lockstep_args(mame_rb, plan, 2, home)
        ini = open(os.path.join(home, ".cache", "fliperos", "party-mame", "cfg", "fliperos-lockstep.ini")).read()
        self.assertIn("delay=2\n", ini)
        self.assertIn("mode=rollback\nwindow=8\n", ini)
        felink.mame_lockstep_args(LOCKSTEP, felink.make_plan(dict(LOCKSTEP, input_delay=2), members), 2, home)
        ini = open(os.path.join(home, ".cache", "fliperos", "party-mame", "cfg", "fliperos-lockstep.ini")).read()
        self.assertNotIn("mode=", ini)                                          # (sem o rollback no binario)
        patch = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "packaging", "patches", "groovymame",
                             "0002-rollback.patch")
        self.assertTrue(felink.mame_rollback(patch))                            # (o que o felink procura no binario)

    def test_the_plan_carries_the_delay_only_online(self):
        members = [{"number": 1, "name": "A", "ip": "10.207.0.1"}, {"number": 2, "name": "B", "ip": "10.207.0.2"}]
        self.assertNotIn("input_delay", felink.make_plan(LOCKSTEP, members))
        self.assertEqual(felink.make_plan(dict(LOCKSTEP, input_delay=3), members)["input_delay"], 3)

    def test_retroarch_gets_its_input_latency(self):
        self.assertIn('netplay_input_latency_frames_min = "0"', felink.netplay_cfg(ROLLBACK, [1]))
        cfg = felink.netplay_cfg(ROLLBACK, [1], 2)
        self.assertIn('netplay_input_latency_frames_min = "2"', cfg)
        self.assertIn('netplay_nat_traversal = "false"', cfg)        # the tunnel, never RetroArch's own

    def test_ggpo_online_is_rollback_with_the_delay(self):
        prof = {"emulator": "flycast", "ggpo": True, "port": 19713, "party": True, "order": "master-first"}
        plan = {"n": 2, "members": [{"number": 1, "ip": "10.207.0.1"}, {"number": 2, "ip": "10.207.0.2"}],
                "input_delay": 2}
        saved = felink.flycast_lockstep
        felink.flycast_lockstep = lambda path=None: True
        try:
            opts = felink.link_args(prof, plan, 2)[1]
        finally:
            felink.flycast_lockstep = saved
        self.assertIn("network:GGPODelay=2", opts)
        self.assertNotIn("GGPOMaxPrediction", opts)

    def test_dolphin_buffer_follows_the_delay(self):
        prof = {"emulator": "dolphin", "dolphin": True, "port": 2626, "order": "master-first"}
        plan = {"n": 2, "members": [{"number": 1, "ip": "10.207.0.1"}, {"number": 2, "ip": "10.207.0.2"}]}
        self.assertIn("Dolphin.NetPlay.BufferSize=2", felink.link_args(prof, plan, 2))
        self.assertIn("Dolphin.NetPlay.BufferSize=5", felink.link_args(prof, dict(plan, input_delay=5), 2))

    def test_the_mame_lockstep_ini_gets_the_delay(self):
        home = tempfile.mkdtemp()
        plan = {"n": 2, "members": [{"number": 1, "ip": "10.207.0.1"}, {"number": 2, "ip": "10.207.0.2"}],
                "input_delay": 3, "rtc": "20261128000000"}
        felink.mame_lockstep_args(LOCKSTEP, plan, 1, home)
        with open(os.path.join(home, ".cache", "fliperos", "party-mame", "cfg", "fliperos-lockstep.ini")) as f:
            self.assertIn("delay=3\n", f.read())

    def test_flycast_and_retroarch_logs_are_read_like_the_party_log(self):
        home = tempfile.mkdtemp()
        self.assertEqual(felink.net_log(LOCKSTEP, home), felink.party_log(home))
        self.assertTrue(felink.net_log({"ggpo": True}, home).endswith("flycast-net.log"))
        log = felink.net_log(ROLLBACK, home)
        self.assertTrue(log.endswith("retroarch-net.log"))
        self.assertIsNone(felink.net_log({"dolphin": True}, home))
        os.makedirs(os.path.dirname(log))
        with open(log, "w") as f:           # (o que o patch 0002 do RetroArch escreve)
            f.write("1.0 retroarch netplay: host, delay 1, 0 ports\n"
                    "1.0 rollback: window 60, check 0, state 0 bytes\n"
                    "f 1 16.70 0.00 1 40.00\nf 2 40.00 23.30 0 44.00\n"
                    "9.0 end: 2 frames, 1 waited over 1 ms, 23 ms waiting in all, worst 23.3 ms, 0 resends\n"
                    "9.0 time sync: 0 frames given back, 1 times, on\n"
                    "9.0 rollback: 3 times back, 5 frames again (deepest 2), 0.00 ms per save (0), 0 ms going "
                    "back in all, 0 states missing, synctest: 0 frames differed\n")
        net = felink.net_summary(log)
        self.assertEqual((net["frames"], net["waits"], net["hitches"], net["mode"], net["delay"]),
                         (2, 1, 1, "rollback", 1))
        self.assertEqual((net["rollbacks"], net["resim"], net["deepest"], net["rtt_max"]), (3, 5, 2, 44.0))


class FileServerTests(unittest.TestCase):
    def test_the_relay_gets_no_file(self):
        home = tempfile.mkdtemp()
        os.makedirs(os.path.join(home, "roms"))
        with open(os.path.join(home, "roms", "g.zip"), "wb") as f:
            f.write(b"game")
        wire = felink.Wire("lo", "127.0.0.1", "255.0.0.0", "127.255.255.255")
        allowed = {"value": False}
        srv = felink.FileServer(wire, home, ["roms/g.zip"], port=0, allow_ip=lambda ip: allowed["value"])
        port = srv.httpd.server_address[1]
        srv.start()
        try:
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen("http://127.0.0.1:%d/manifest" % port, timeout=3)
            self.assertEqual(e.exception.code, 403)
            allowed["value"] = True
            with urllib.request.urlopen("http://127.0.0.1:%d/file/roms/g.zip" % port, timeout=3) as r:
                self.assertEqual(r.read(), b"game")
        finally:
            srv.stop()

    def test_a_guest_asking_before_the_host_sees_it_direct_tries_again(self):
        host, guest = tempfile.mkdtemp(), tempfile.mkdtemp()
        os.makedirs(os.path.join(host, "roms"))
        with open(os.path.join(host, "roms", "g.zip"), "wb") as f:
            f.write(b"game")
        wire = felink.Wire("lo", "127.0.0.1", "255.0.0.0", "127.255.255.255")
        asked = []

        def allow(ip):
            asked.append(ip)
            return len(asked) > 2                    # the host sees the path direct on the third ask
        srv = felink.FileServer(wire, host, ["roms/g.zip"], port=0, allow_ip=allow)
        port = srv.httpd.server_address[1]
        srv.start()
        naps = []
        try:
            ok, missing = mmparty.fetch_missing("127.0.0.1", guest, port=port, sleep=naps.append)
            self.assertEqual((ok, missing), (True, []))
            with open(os.path.join(guest, "roms", "g.zip"), "rb") as f:
                self.assertEqual(f.read(), b"game")
            self.assertEqual(naps, [mmparty.MANIFEST_GAP] * 2)
            # Never allowed: it gives up after the tries.
            asked.clear()
            srv.allow_ip = lambda ip: False
            naps.clear()
            self.assertEqual(mmparty.fetch_missing("127.0.0.1", tempfile.mkdtemp(), port=port, tries=3,
                                                   sleep=naps.append), (False, []))
            self.assertEqual(len(naps), 2)
        finally:
            srv.stop()


class FakeTunnel:
    def __init__(self, addr, rtt=None):
        self.addr, self.rtt = addr, rtt
        self.peers = []
        self.status = "up"
        self.started = self.stopped = False
        self.handled = []

    def start(self, members):
        self.started = True

    def stop(self):
        self.stopped = True

    def handle(self, msg):
        self.handled.append(msg)

    def snapshot(self):
        return {"status": self.status, "error": None, "addr": self.addr, "peers": self.peers}

    def worst_rtt(self):
        return self.rtt

    def direct(self, ip):
        return any(p["addr"] == ip and p["path"] == "direct" for p in self.peers)


class FakeOnline:
    def __init__(self):
        self.sent = []

    def send(self, msg):
        self.sent.append(msg)


class FakeLink:
    def __init__(self):
        self.calls = []
        self.message = None
        self.profile = None
        self.role = None
        self.plan = None

    def host_game(self, profile, system, name, files, rom=None):
        self.calls.append(("host", name, tuple(files)))
        self.profile, self.role = profile, "host"
        return True

    def join_party(self, party, profile, system, name, rom=None):
        self.calls.append(("join", party["host_ip"]))
        self.profile, self.role = profile, "guest"
        return True

    def tick(self, now=None):
        return None

    def lobby(self):
        return {"members": []}

    def leave(self):
        self.calls.append(("leave",))


class OnlinePartyTests(unittest.TestCase):
    def party(self, msg, game, rtt=None):
        self.online = FakeOnline()
        self.tunnel = FakeTunnel(msg["addr"], rtt)
        self.link = FakeLink()
        p = mmparty.OnlineParty(self.online, msg, game, tempfile.mkdtemp(), "MANGO",
                                tunnel_factory=lambda addr: self.tunnel, link_factory=lambda: self.link)
        p.start()
        return p

    def test_a_duel_locks_the_game_and_a_party_does_not(self):
        game = {"system": "mame", "name": "sf2ce", "profile": dict(LOCKSTEP), "files": []}
        self.link_commands = []
        for ft, locked in ((3, True), (0, True), (None, False)):
            p = self.party({"op": "opened", "party": "p1", "addr": "10.207.0.1"}, dict(game, ft=ft))
            self.link.command = lambda base, link=self.link: self.link_commands.append(link.fairplay) or base
            p.link = self.link
            p.command(["groovymame", "sf2ce"])
            self.assertEqual(self.link_commands[-1], locked)

    def test_the_host_opens_the_room_once_the_tunnel_is_up(self):
        p = self.party({"op": "opened", "party": "p1", "addr": "10.207.0.1"},
                       {"system": "mame", "name": "sf2ce", "profile": dict(LOCKSTEP), "files": ["roms/mame/sf2ce.zip"]})
        self.tunnel.status = "starting"
        p.tick(0)
        self.assertEqual(self.link.calls, [])
        self.tunnel.status = "up"
        p.tick(1)
        self.assertEqual(self.link.calls, [("host", "sf2ce", ("roms/mame/sf2ce.zip",))])
        self.assertEqual(p.state()["stage"], "lobby")

    def test_a_guest_with_the_game_joins_over_the_relay(self):
        p = self.party({"op": "joined", "party": "p1", "addr": "10.207.0.2", "members": [],
                        "host": {"id": 7, "addr": "10.207.0.1"}},
                       {"system": "mame", "name": "sf2ce", "profile": dict(LOCKSTEP), "have": True})
        self.tunnel.peers = [{"id": 7, "addr": "10.207.0.1", "path": "relay"}]
        p.tick(0)
        self.assertEqual(self.link.calls, [("join", "10.207.0.1")])

    def test_a_guest_without_the_game_never_gets_it_through_the_relay(self):
        p = self.party({"op": "joined", "party": "p1", "addr": "10.207.0.2", "members": [],
                        "host": {"id": 7, "addr": "10.207.0.1"}},
                       {"system": "mame", "name": "sf2ce", "profile": dict(LOCKSTEP), "have": False})
        self.tunnel.peers = [{"id": 7, "addr": "10.207.0.1", "path": "relay"}]
        p.tick(0)
        self.assertEqual(p.state()["stage"], "failed")
        self.assertIn("NEEDS THE ROM", p.state()["message"])
        self.assertEqual(self.link.calls, [])

    def test_no_way_to_the_host(self):
        p = self.party({"op": "joined", "party": "p1", "addr": "10.207.0.2", "members": [],
                        "host": {"id": 7, "addr": "10.207.0.1"}},
                       {"system": "mame", "name": "sf2ce", "profile": dict(LOCKSTEP), "have": True})
        self.tunnel.peers = [{"id": 7, "addr": "10.207.0.1", "path": "failed"}]
        p.tick(0)
        self.assertEqual(p.state()["message"], mmparty.NO_PATH)
        self.assertIn("51888", mmparty.NO_PATH)

    def test_the_host_closing_ends_the_party(self):
        p = self.party({"op": "joined", "party": "p1", "addr": "10.207.0.2", "members": [],
                        "host": {"id": 7, "addr": "10.207.0.1"}},
                       {"system": "mame", "name": "sf2ce", "profile": dict(LOCKSTEP), "have": True})
        p.handle({"t": "party", "op": "closed", "party": "p1"})
        self.assertEqual(p.state()["stage"], "closed")
        p.handle({"t": "signal", "from": 7, "data": {}})
        self.assertEqual(self.tunnel.handled, [{"t": "signal", "from": 7, "data": {}}])

    def test_a_server_drop_in_the_game_does_not_end_the_party(self):
        # In the game the tunnel goes on without the server: only the party
        # closed ends it (before the game, the drop ends it).
        p = self.party({"op": "joined", "party": "p1", "addr": "10.207.0.2", "members": [],
                        "host": {"id": 7, "addr": "10.207.0.1"}},
                       {"system": "mame", "name": "sf2ce", "profile": dict(LOCKSTEP), "have": True})
        p.stage = "playing"
        p.handle({"t": "session", "op": "lost"})
        self.assertEqual(p.state()["stage"], "playing")
        p.handle({"t": "party", "op": "closed", "party": "p1"})
        self.assertEqual(p.state()["stage"], "closed")

    def test_the_full_room_closes_the_party_on_the_server_already_in_the_countdown(self):
        # Who came in the 3 s of the countdown got THE PARTY ALREADY STARTED:
        # the server now hears "no more cabinets" as soon as the plan is made.
        three = dict(LOCKSTEP, max=3, players=3, fixed=False)
        p = self.party({"op": "opened", "party": "p1", "addr": "10.207.0.1"},
                       {"system": "mame", "name": "powerdrv", "profile": three, "files": []})
        p.tick(0)
        self.assertEqual(p.state()["stage"], "lobby")
        self.assertFalse([m for m in self.online.sent if m.get("op") == "lock"])
        self.link.plan = {"n": 2}
        p.tick(1)
        p.tick(2)
        self.assertEqual([m for m in self.online.sent if m.get("op") == "lock"],
                         [{"t": "party", "op": "lock", "open": False}])

    def test_leaving_tells_the_server_and_drops_the_tunnel(self):
        p = self.party({"op": "opened", "party": "p1", "addr": "10.207.0.1"},
                       {"system": "mame", "name": "sf2ce", "profile": dict(LOCKSTEP), "files": []})
        p.tick(0)
        p.leave()
        self.assertIn({"t": "party", "op": "leave"}, self.online.sent)
        self.assertTrue(self.tunnel.stopped)
        self.assertIn(("leave",), self.link.calls)


class OnlineLinkTests(unittest.TestCase):
    def test_online_a_cabinet_is_one_player_whatever_controls_it_has(self):
        # The LAN party takes one player per control; online the cabinet is the
        # one who connects: Power Drive online is three cabinets, one each.
        saved = felink.local_players
        felink.local_players = lambda *a: 2                  # two controls plugged in here
        self.addCleanup(setattr, felink, "local_players", saved)
        link = mmparty.OnlineLink(tempfile.mkdtemp(), FakeTunnel("10.207.0.1", rtt=3), "MANGO", ident="abc")
        three = dict(LOCKSTEP, max=3, players=3, fixed=False)
        self.assertEqual((link.local_players, link.max_take(three)), (1, 1))

    def test_the_host_waits_for_the_ping_and_puts_the_delay_in_the_profile(self):
        tunnel = FakeTunnel("10.207.0.1", rtt=None)
        clock = [0.0]
        link = mmparty.OnlineLink(tempfile.mkdtemp(), tunnel, "MANGO", ident="abc", local_players=1,
                                  clock=lambda: clock[0])
        self.assertEqual((link.wire.name, link.wire.ip, link.wire.broadcast), ("wg-fliperos", "10.207.0.1",
                                                                               "10.207.0.255"))
        link.role, link.profile = "host", dict(LOCKSTEP)
        self.assertFalse(link.start_now())                  # no ping yet
        tunnel.rtt = 22
        self.assertEqual(link.tune(), 2)
        self.assertEqual(link.profile["input_delay"], 2)
        self.assertEqual(link.file_allow, tunnel.direct)

    def test_a_room_open_for_long_still_waits_for_the_ping_of_who_just_came(self):
        tunnel = FakeTunnel("10.207.0.1", rtt=3)
        tunnel.peers = [{"id": 2, "addr": "10.207.0.2", "path": "direct", "rtt": 3}]
        clock = [100.0]                                     # the room has been open for 100 s
        link = mmparty.OnlineLink(tempfile.mkdtemp(), tunnel, "MANGO", ident="abc", local_players=1,
                                  clock=lambda: clock[0])
        link.role, link.profile = "host", dict(LOCKSTEP)
        tunnel.peers.append({"id": 3, "addr": "10.207.0.3", "path": "direct", "rtt": None})
        started = []
        members = [{"ip": "10.207.0.1"}, {"ip": "10.207.0.2"}, {"ip": "10.207.0.3"}]
        link.party = type("P", (), {"start": lambda self: started.append(1) or None,
                                    "snapshot": lambda self: {"members": members}})()
        self.assertFalse(link.start_now())                  # the newcomer's ping is on its way
        clock[0] += mmparty.RTT_WAIT - 0.5
        self.assertFalse(link.start_now())
        tunnel.peers[1]["rtt"], tunnel.rtt = 4, 4
        link.start_now()                                    # measured: the delay from the real ping
        self.assertEqual((link.profile["input_delay"], link.rtt_since, started), (1, None, [1]))

    def test_start_waits_for_who_is_in_the_tunnel_but_not_in_the_room_yet(self):
        # START right after someone joined: his tunnel is up (and pinged) but
        # he is not in the felink room yet. The host waits for him (up to
        # RTT_WAIT s), or he was left out with THE PARTY ALREADY STARTED.
        tunnel = FakeTunnel("10.207.0.1", rtt=3)
        tunnel.peers = [{"id": 2, "addr": "10.207.0.2", "path": "direct", "rtt": 3},
                        {"id": 3, "addr": "10.207.0.3", "path": None, "rtt": None},
                        {"id": 4, "addr": "10.207.0.4", "path": "failed", "rtt": None}]
        clock = [0.0]
        link = mmparty.OnlineLink(tempfile.mkdtemp(), tunnel, "MANGO", ident="abc", local_players=1,
                                  clock=lambda: clock[0])
        link.role, link.profile = "host", dict(LOCKSTEP)
        started = []
        members = [{"ip": "10.207.0.1"}, {"ip": "10.207.0.2"}]
        link.party = type("P", (), {"start": lambda self: started.append(1) or None, "state": "lobby",
                                    "full": lambda self: False, "ready": lambda self: False,
                                    "snapshot": lambda self: {"members": members}})()
        self.assertEqual([p["id"] for p in link.arriving()], [3])      # (the failed one is not waited)
        link.start_now()
        self.assertEqual(started, [])
        self.assertTrue(link.asked)                                     # START pressed once: it counts
        members.append({"ip": "10.207.0.3"})                            # he is in
        link.tick()                                                     # it starts by itself
        self.assertEqual((started, link.asked), ([1], False))
        # One who never makes it holds the START only RTT_WAIT s.
        started.clear()
        members.pop()
        link.rtt_since = None
        link.start_now()
        clock[0] += mmparty.RTT_WAIT + 0.1
        link.start_now()
        self.assertEqual(started, [1])


    def test_alone_the_host_does_not_wait_for_a_ping(self):
        # The RetroArch party opens the host's game at once (late): with nobody
        # in the tunnel there is no ping to wait for (it waited RTT_WAIT s).
        tunnel = FakeTunnel("10.207.0.1", rtt=None)
        link = mmparty.OnlineLink(tempfile.mkdtemp(), tunnel, "MANGO", ident="abc", local_players=1,
                                  clock=lambda: 0.0)
        link.role, link.profile = "host", dict(LOCKSTEP, late=True)
        started = []
        link.party = type("P", (), {"start": lambda self: started.append(1) or None,
                                    "snapshot": lambda self: {"members": [{"ip": "10.207.0.1"}]}})()
        link.start_now()
        self.assertEqual((started, link.asked, link.rtt_since), ([1], False, None))


if __name__ == "__main__":
    unittest.main()
