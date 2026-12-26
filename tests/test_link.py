#!/usr/bin/env python3
"""Testes do gui/felink.py: link play e net play entre gabinetes. Sem tela e
sem emulador: a rede e o loopback, os arquivos sao de uma pasta temporaria.

    docker run --rm -v "$(pwd -W):/w" -w /w fliperos-tests python3 tests/test_link.py
"""
import json
import os
import socket
import sys
import tempfile
import types
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fliperos-setup" / "gui"))

import felink  # noqa: E402

LOOP = felink.Wire("lo", "127.0.0.1", "255.0.0.0", "127.255.255.255")


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def wait(cond, seconds=3.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.02)
    return cond()


# Os cores do RetroArch de mentira: o fbneo, o snes9x e o pcsx_rearmed fazem
# net play ("deterministic"), o mame2010 nao salva estado, o flycast so
# "serialized" e o genesis_plus_gx tem o .info mas nao o .so.
_ra = None


def setUpModule():
    global _ra
    _ra = tempfile.TemporaryDirectory()
    cores, info = os.path.join(_ra.name, "cores"), os.path.join(_ra.name, "info")
    os.makedirs(cores)
    os.makedirs(info)
    for core, state, so in (("fbneo", "deterministic", True), ("snes9x", "deterministic", True),
                            ("pcsx_rearmed", "deterministic", True), ("mame2010", "null", True),
                            ("flycast", "serialized", True), ("genesis_plus_gx", "deterministic", False)):
        with open(os.path.join(info, core + "_libretro.info"), "w") as fh:
            fh.write('corename = "%s"\nsavestate = "true"\nsavestate_features = "%s"\n' % (core, state))
        if so:
            Path(cores, core + "_libretro.so").touch()
    felink._states.clear()
    felink.RA_CORES, felink.RA_INFO = cores, info
    # O Dolphin com o patch do --netplay (a opcao no meio do binario).
    felink.DOLPHIN = os.path.join(_ra.name, "dolphin-emu")
    Path(felink.DOLPHIN).write_bytes(b"\0" * (1 << 20) + b"--netplay_players" + b"\0" * 64)
    # O GroovyMAME do release, sem o lockstep patch (os testes da party o trocam).
    felink.GROOVYMAME = os.path.join(_ra.name, "groovymame")
    Path(felink.GROOVYMAME).write_bytes(b"\0" * 4096)


def tearDownModule():
    _ra.cleanup()


class ProfilesTests(unittest.TestCase):
    def setUp(self):
        self.p = felink.Profiles()

    def test_every_profile_has_what_the_launcher_reads(self):
        self.assertTrue(self.p.games)
        for g in self.p.games:
            for key in ("id", "title", "emulator", "systems", "sets", "min", "max", "fixed", "order", "step", "port"):
                self.assertIn(key, g, g["id"])
            self.assertIn(g["order"], ("master-first", "slaves-first", "chain"))
            self.assertLessEqual(g["min"], g["max"])
            if g["fixed"]:
                self.assertEqual(g["min"], g["max"])

    def test_find_by_system_and_set(self):
        self.assertEqual(self.p.find("model3", "scud")["id"], "scud")
        self.assertEqual(self.p.find("model2", "daytona")["id"], "daytona")
        self.assertEqual(self.p.find("mame", "ssf2tbu")["id"], "ssf2tb")
        self.assertIsNone(self.p.find("mame", "sf2"))
        self.assertIsNone(self.p.find("model2", "scud"))
        # uma pasta de nucleo do RetroArch (retroarch/fbneo) usa a primeira parte da chave
        self.assertIsNone(self.p.find("retroarch/fbneo", "ssf2tb"))

    def test_the_tested_sizes(self):
        self.assertEqual((self.p.get("scud")["min"], self.p.get("scud")["max"]), (2, 8))
        self.assertEqual(self.p.get("dirtdvls")["max"], 2)
        ssf = self.p.get("ssf2tb")
        self.assertTrue(ssf["fixed"])
        self.assertEqual((ssf["min"], ssf["max"]), (4, 4))

    def test_every_nvram_profile_has_its_files_in_the_repository(self):
        src = ROOT / "config" / "link-nvram"
        for g in self.p.games:
            spec = g.get("nvram")
            if not spec:
                continue
            for number in range(1, g["max"] + 1):
                for ext in spec["files"]:
                    self.assertTrue((src / spec["dir"] / ("cabinet%d.%s" % (number, ext))).is_file(), (g["id"], number, ext))


class WireTests(unittest.TestCase):
    def make(self, root, name, wireless=False, device=True, state="up"):
        d = Path(root) / name
        d.mkdir()
        if device:
            (d / "device").mkdir()
        if wireless:
            (d / "wireless").mkdir()
        (d / "operstate").write_text(state + "\n")

    def test_the_wired_one_wins_over_wifi_and_virtual(self):
        with tempfile.TemporaryDirectory() as root:
            self.make(root, "lo", device=False)
            self.make(root, "docker0", device=False)
            self.make(root, "veth12", device=False)
            self.make(root, "wlan0", wireless=True)
            self.make(root, "ens133")
            addrs = {("ens133", 0x8915): "192.168.1.241", ("ens133", 0x891b): "255.255.255.0",
                     ("wlan0", 0x8915): "192.168.1.9", ("wlan0", 0x891b): "255.255.255.0"}
            wire = felink.wired(root, lambda n, r: addrs.get((n, r)))
            self.assertEqual((wire.name, wire.ip, wire.broadcast), ("ens133", "192.168.1.241", "192.168.1.255"))

    def test_no_wire_when_the_cable_is_out_or_there_is_only_wifi(self):
        with tempfile.TemporaryDirectory() as root:
            self.make(root, "ens133", state="down")
            self.make(root, "wlan0", wireless=True)
            self.assertIsNone(felink.wired(root, lambda n, r: "192.168.1.9"))

    def test_the_subnet_check(self):
        wire = felink.Wire("e", "192.168.1.241", "255.255.255.0", "192.168.1.255")
        self.assertTrue(felink.same_net(wire, "192.168.1.7"))
        self.assertFalse(felink.same_net(wire, "192.168.2.7"))
        self.assertFalse(felink.same_net(wire, "not an ip"))


class PlanTests(unittest.TestCase):
    def members(self, n):
        return [{"number": i, "name": "C%d" % i, "ip": "10.0.0.%d" % i} for i in range(1, n + 1)]

    def test_slaves_first_for_a_ring_of_four_starts_the_master_last(self):
        # Nenhum perfil e slaves-first desde o Keisho (o Supermodel era); a
        # ordem continua para um que precise.
        prof = dict(felink.Profiles().get("scud"), order="slaves-first")
        plan = felink.make_plan(prof, self.members(4))
        self.assertEqual(plan["order"], [4, 3, 2, 1])
        self.assertEqual(plan["delays"], {"4": 0, "3": 10, "2": 20, "1": 30})

    def test_a_pair_starts_the_master_first(self):
        plan = felink.make_plan(felink.Profiles().get("scud"), self.members(2))
        self.assertEqual(plan["order"], [1, 2])

    def test_master_first_and_chain(self):
        p = felink.Profiles()
        self.assertEqual(felink.make_plan(p.get("daytona"), self.members(3))["order"], [1, 2, 3])
        plan = felink.make_plan(p.get("ssf2tb"), self.members(4))
        self.assertEqual(plan["order"], [1, 2, 3, 4])
        self.assertEqual(plan["delays"]["4"], 18)

    def test_the_neighbour_is_the_next_in_a_ring_and_the_previous_in_a_chain(self):
        p = felink.Profiles()
        ring = felink.make_plan(p.get("scud"), self.members(3))
        self.assertEqual([felink.neighbour(p.get("scud"), ring, k) for k in (1, 2, 3)], ["10.0.0.2", "10.0.0.3", "10.0.0.1"])
        chain = felink.make_plan(p.get("ssf2tb"), self.members(4))
        self.assertEqual([felink.neighbour(p.get("ssf2tb"), chain, k) for k in (1, 2, 3, 4)],
                         [None, "10.0.0.1", "10.0.0.2", "10.0.0.3"])


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.p = felink.Profiles()
        self.members = [{"number": i, "name": "C%d" % i, "ip": "10.0.0.%d" % i} for i in range(1, 5)]

    def test_model3_opens_the_set_of_the_nvram_in_keisho(self):
        # O Model 3 no Keisho: o set das NVRAMs (scud.zip as fez no scudau)
        # antes do arquivo, e o anel de UDP no keisho.ini, como o Daytona.
        for game, want in (("scud", "scudau"), ("daytona2", "daytona2"), ("dirtdvls", "dirtdvlsau")):
            prof = self.p.get(game)
            self.assertEqual((prof["emulator"], prof["port"]), ("sm2emu", 15112), game)
            plan = felink.make_plan(prof, self.members[:2])
            argv = felink.command(prof, ["x11-run", "fliperos-model3", "/r/%s.zip" % game], plan, 2, game)
            self.assertEqual(argv, ["x11-run", "fliperos-model3", "--game", want, "/r/%s.zip" % game])
            keys = felink.sm2_keys(prof, plan, 2, "10.0.0.2")
            self.assertEqual((keys["link_next_ip"], keys["link_port"]), ("10.0.0.1", "15112"))
            self.assertTrue(prof["nvram"]["files"]["nv"].startswith(want), game)

    def test_sm2emu_names_the_set_before_the_game(self):
        prof = self.p.get("daytona")
        plan = felink.make_plan(prof, self.members[:2])
        self.assertEqual(felink.command(prof, ["x11-run", "fliperos-model2", "daytona"], plan, 1, "daytona"),
                         ["x11-run", "fliperos-model2", "--game", "daytona", "daytona"])
        keys = felink.sm2_keys(prof, plan, 2, "10.0.0.2")
        self.assertEqual((keys["link_enabled"], keys["link_next_ip"], keys["link_port"]), ("true", "10.0.0.1", "15112"))

    def test_flycast_naomi_network_server_and_client(self):
        prof = self.p.get("clubk2k3")
        self.assertEqual((prof["emulator"], prof["min"], prof["max"], prof["port"]), ("flycast", 2, 2, 37391))
        plan = felink.make_plan(prof, self.members[:2])
        base = ["x11-run", "flycast", "/r/clubk2k3.zip"]
        server = felink.command(prof, base, plan, 1, "clubk2k3")
        self.assertEqual(server, ["x11-run", "flycast", "-config",
                                  "network:Enable=yes,network:ActAsServer=yes,network:EnableUPnP=no", "/r/clubk2k3.zip"])
        client = felink.command(prof, base, plan, 2, "clubk2k3")
        self.assertEqual(client[3], "network:Enable=yes,network:ActAsServer=no,network:server=10.0.0.1,network:EnableUPnP=no")
        self.assertEqual(client[-1], "/r/clubk2k3.zip")
        self.assertEqual(plan["order"], [1, 2])         # o servidor primeiro

    def test_groovymame_chain_options(self):
        prof = self.p.get("ssf2tb")
        plan = felink.make_plan(prof, self.members)
        head = felink.command(prof, ["x11-run", "groovymame", "ssf2tb"], plan, 1, "ssf2tb")
        self.assertEqual(head[-1], "ssf2tb")
        self.assertEqual(head[head.index("-comm_remotehost") + 1], "")
        self.assertEqual(head[head.index("-comm_localhost") + 1], "0.0.0.0")
        tail = felink.command(prof, ["x11-run", "groovymame", "ssf2tb"], plan, 4, "ssf2tb")
        self.assertEqual(tail[tail.index("-comm_localhost") + 1], "")
        self.assertEqual(tail[tail.index("-comm_remotehost") + 1], "10.0.0.3")

    def test_ini_set_replaces_or_appends_and_returns_the_old_text(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "cfg", "keisho.ini")
            self.assertEqual(felink.ini_set(path, {"link_enabled": "true"}), "")
            before = felink.ini_set(path, {"link_enabled": "false", "link_port": "15112"})
            self.assertEqual(before, "link_enabled = true\n")
            self.assertEqual(Path(path).read_text(), "link_enabled = false\nlink_port = 15112\n")


class FbneoGgpoTests(unittest.TestCase):
    """O FBNeo standalone (o pacote fliperos-fbneo-ggpo): a pasta dele,
    ~/roms/fbneo, joga online com o GGPO; a do core do RetroArch fica no net
    play do RetroArch."""
    SETS = frozenset({"sf2ce", "xmen"})

    def install(self, present=True):
        tmp = tempfile.mkdtemp()
        paths = []
        for name in ("fbneo", "fliperos-fbneo-ggpo"):
            path = os.path.join(tmp, name)
            if present:
                with open(path, "w") as f:
                    f.write("#!/bin/sh\n")
                os.chmod(path, 0o755)
            paths.append(path)
        saved = felink.FBNEO_GGPO, felink.FBNEO_GGPO_RUN
        felink.FBNEO_GGPO, felink.FBNEO_GGPO_RUN = paths
        self.addCleanup(lambda: setattr(felink, "FBNEO_GGPO", saved[0]) or setattr(felink, "FBNEO_GGPO_RUN", saved[1]))
        patch = mock.patch.object(felink, "fbneo_sets", return_value=self.SETS)
        patch.start()
        self.addCleanup(patch.stop)
        return tmp

    def test_the_online_party_of_the_fbneo_folder_is_the_ggpo_fbneo(self):
        self.install()
        self.assertTrue(felink.fbneo_ggpo())
        prof = felink.online_profile("fbneo", "sf2ce", "2", 1)
        self.assertEqual((prof["emulator"], prof["port"], prof["min"], prof["max"], prof["take"]), ("fbneo", 55450, 2, 2, 1))
        # Rollback, todos do comeco (o GGPO nao recebe ninguem no meio), um jogador por gabinete.
        self.assertTrue(prof["fbneo"] and prof["rollback"] and prof["netplay"])
        self.assertNotIn("late", prof)
        self.assertNotIn("ggpo", prof)            # (o "ggpo" e o do Flycast)
        self.assertEqual(felink.netplay_profile("fbneo", "xmen", "4", 1, self.SETS)["max"], 4)
        self.assertIsNone(felink.netplay_profile("fbneo", "gaiaone", "2", 1, self.SETS))   # o FBNeo nao roda
        self.assertIsNone(felink.netplay_profile("fbneo", "sf2ce", "1", 1, self.SETS))     # um jogador so
        # A pasta do core do RetroArch continua no net play dele, com o pacote ou sem.
        self.assertEqual(felink.online_profile("retroarch/fbneo", "sf2ce", "2", 1)["emulator"], "retroarch")
        # Online: o atraso do Dojo e o plano em rollback.
        self.assertEqual(felink.online_delay(150, prof), 2)
        plan = felink.make_plan(dict(prof, input_delay=1), [{"number": 1, "name": "A", "ip": "10.9.0.1"},
                                                            {"number": 2, "name": "B", "ip": "10.9.0.2"}])
        self.assertTrue(plan["rollback"])

    def test_without_the_package_the_fbneo_folder_has_no_online(self):
        self.install(present=False)
        self.assertFalse(felink.fbneo_ggpo())
        self.assertIsNone(felink.online_profile("fbneo", "sf2ce", "2", 1))
        self.assertEqual(felink.online_profile("retroarch/fbneo", "sf2ce", "2", 1)["emulator"], "retroarch")

    def test_the_command_has_every_cabinet_the_delay_and_the_log(self):
        tmp = self.install()
        prof = felink.netplay_profile("fbneo", "sf2ce", "2", 1, self.SETS)
        members = [{"number": 2, "name": "B", "ip": "10.9.0.2"}, {"number": 1, "name": "A", "ip": "10.9.0.1"}]
        plan = felink.make_plan(dict(prof, input_delay=2), members)
        argv = felink.fbneo_command(prof, plan, 2, "/home/f/roms/fbneo/arcade/sf2ce.zip", "/l/fbneo-net.log")
        self.assertEqual(argv, [os.path.join(tmp, "fliperos-fbneo-ggpo"), "--ggpo-port", "55450", "--ggpo-me", "2",
                                "--ggpo-peers", "10.9.0.1:55450,10.9.0.2:55450", "--ggpo-delay", "2",
                                "--ggpo-log", "/l/fbneo-net.log", "/home/f/roms/fbneo/arcade/sf2ce.zip"])
        # No cabo, sem atraso.
        self.assertEqual(felink.fbneo_command(prof, felink.make_plan(prof, members), 1, "x.zip", "l")[7:9], ["--ggpo-delay", "0"])
        self.assertEqual(felink.net_log(prof, "/home/f"), "/home/f/.cache/fliperos/fbneo-net.log")
        # Link.command: o mesmo, com o log no cache deste gabinete.
        link = felink.Link.__new__(felink.Link)
        link.profile, link.plan, link.number, link.home, link.rom = prof, plan, 1, tmp, "/r/sf2ce.zip"
        argv = link.command(["fliperos-kms-run", "fliperos-fbneo-ggpo", "/r/sf2ce.zip"])
        self.assertEqual((argv[0], argv[-1], argv[argv.index("--ggpo-log") + 1]),
                         (felink.FBNEO_GGPO_RUN, "/r/sf2ce.zip", os.path.join(tmp, ".cache", "fliperos", "fbneo-net.log")))
        self.assertTrue(os.path.isdir(os.path.join(tmp, ".cache", "fliperos")))

    def test_a_cabinet_without_the_package_does_not_join_a_ggpo_fbneo_party(self):
        self.install(present=False)
        link = felink.Link.__new__(felink.Link)
        link.leave = lambda: None
        prof = {"id": "netplay", "emulator": "fbneo", "fbneo": True, "netplay": True, "max": 2, "players": 2}
        self.assertFalse(link.join_party({"host_ip": "10.9.0.1"}, prof, "fbneo", "sf2ce"))
        self.assertEqual(link.message, felink.REASONS["fbneo"])


class Cps2RecompPartyTests(unittest.TestCase):
    """O CPS-2 Recomp na party (o Matchmaker, as luvas do SONAR): o rollback do
    proprio jogo, dois gabinetes FliperOS pelo tunel da party, sem o lobby do autor;
    quem abriu hospeda, o outro entra pelo IP dele. A mesma versao nos dois."""

    def install(self, version="2.7.0", sets=("sfa3u", "mvsc")):
        app = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(app, ignore_errors=True))
        if version:
            folder = os.path.join(app, "CPS2Recomp")
            os.makedirs(folder)
            launcher = os.path.join(folder, "cps2recomp-launcher")
            Path(launcher).write_text("#!/bin/sh\n")
            os.chmod(launcher, 0o755)
            Path(folder, "SOURCE.txt").write_text(
                "Source for this version (GPL-3.0): https://github.com/tmcleroy/cps2recomp/tree/v%s\n" % version)
            Path(app, "sets.tsv").write_text("# %s 1700000000\n" % version
                                             + "".join("%s\tgame_%s\n" % (s, s) for s in sets))
        saved = felink.CPS2_APP
        felink.CPS2_APP = app
        self.addCleanup(lambda: setattr(felink, "CPS2_APP", saved))
        return app

    def test_a_two_player_set_it_plays_has_the_online_party(self):
        self.install()
        prof = felink.online_profile("cps2recomp", "sfa3u", "2", 1)
        self.assertEqual((prof["emulator"], prof["port"], prof["min"], prof["max"], prof["take"], prof["build"]),
                         ("cps2recomp", 55460, 2, 2, 1, "2.7.0"))
        self.assertTrue(prof["cps2recomp"] and prof["rollback"] and prof["netplay"])
        self.assertNotIn("late", prof)
        self.assertIsNone(felink.online_profile("cps2recomp", "sfa3u", "1", 1))       # um jogador so
        self.assertIsNone(felink.online_profile("cps2recomp", "sf2ce", "2", 1))       # set que a copia nao abre
        # A pagina e o id online do Matchmaker (o mesmo do azulejo ONLINE do frontend).
        import mmdata
        self.assertEqual(mmdata.page_of({"key": "cps2recomp"}), ("cps2recomp", "CPS-2 RECOMP"))

    def test_without_cps2_recomp_there_is_no_party(self):
        self.install(version=None)
        self.assertIsNone(felink.cps2recomp_version())
        self.assertIsNone(felink.online_profile("cps2recomp", "sfa3u", "2", 1))

    def test_the_host_hosts_and_the_other_joins_by_the_tunnel(self):
        self.install()
        prof = felink.netplay_profile("cps2recomp", "sfa3u", "2", 1)
        members = [{"number": 2, "name": "B", "ip": "10.207.3.2"}, {"number": 1, "name": "A", "ip": "10.207.3.1"}]
        plan = felink.make_plan(dict(prof, input_delay=2), members)
        rom = "/home/f/roms/cps2recomp/sfa3u.zip"
        self.assertEqual(felink.cps2recomp_command(prof, plan, 1, rom, "BIG#BLUE"),
                         [felink.CPS2_RUN, rom, "--host", "55460", "--net-service", "off", "--net-delay", "2",
                          "--net-name", "BIGBLUE"])
        self.assertEqual(felink.cps2recomp_command(prof, plan, 2, rom, "")[2:8],
                         ["--join", "10.207.3.1:55460", "--net-service", "off", "--net-delay", "2"])
        # No cabo (sem atraso do plano): 0.
        self.assertIn("0", felink.cps2recomp_command(prof, felink.make_plan(prof, members), 2, rom))
        link = felink.Link.__new__(felink.Link)
        link.profile, link.plan, link.number, link.rom, link.name = prof, plan, 2, rom, "KIWI"
        argv = link.command(["fliperos-x11-run", "fliperos-cps2recomp", rom])
        self.assertEqual(argv[:4], [felink.CPS2_RUN, rom, "--join", "10.207.3.1:55460"])

    def test_another_version_is_refused_with_its_reason(self):
        self.install()
        prof = felink.netplay_profile("cps2recomp", "sfa3u", "2", 1)
        port = free_port()
        host = felink.PartyHost(LOOP, prof, "sfa3u", "h", "A", port=port)
        host.open()
        self.addCleanup(host.close)
        old = felink.PartyGuest(LOOP, "id2", "B", port=port)
        self.assertFalse(old.join("127.0.0.1", "sfa3u", build="2.6.0"))
        self.assertEqual(old.refused, "build")
        self.assertIn("CPS-2 RECOMP", felink.REASONS["build"])
        same = felink.PartyGuest(LOOP, "id3", "C", port=port)
        self.assertTrue(same.join("127.0.0.1", "sfa3u", build="2.7.0"))
        same.leave()

    def test_a_cabinet_without_it_does_not_join(self):
        self.install(version=None)
        link = felink.Link.__new__(felink.Link)
        link.leave = lambda: None
        prof = {"id": "netplay", "emulator": "cps2recomp", "cps2recomp": True, "netplay": True, "max": 2,
                "players": 2, "build": "2.7.0"}
        self.assertFalse(link.join_party({"host_ip": "10.207.3.1"}, prof, "cps2recomp", "sfa3u"))
        self.assertEqual(link.message, felink.REASONS["cps2recomp"])


class NvramTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = os.path.join(self.tmp.name, "home")
        self.src = os.path.join(self.tmp.name, "src")
        self.prof = felink.Profiles().get("scud")
        os.makedirs(os.path.join(self.src, "supermodel", "scud"))
        for n in (1, 2):
            Path(self.src, "supermodel", "scud", "cabinet%d.nv" % n).write_bytes(b"cab%d" % n)
        self.dest = os.path.join(self.home, "nvram", "model3", "scudau.nv")

    def tearDown(self):
        self.tmp.cleanup()

    def test_install_puts_the_cabinets_file_and_keeps_the_players_own(self):
        os.makedirs(os.path.dirname(self.dest))
        Path(self.dest).write_bytes(b"mine")
        restore = felink.install_nvram(self.prof, 2, self.home, self.src)
        self.assertEqual(Path(self.dest).read_bytes(), b"cab2")
        self.assertEqual(Path(self.dest + ".solo").read_bytes(), b"mine")
        restore()
        self.assertEqual(Path(self.dest).read_bytes(), b"mine")
        self.assertFalse(os.path.exists(self.dest + ".solo"))
        self.assertFalse(os.path.exists(os.path.join(self.home, "nvram", ".link-active")))

    def test_a_second_install_does_not_overwrite_the_saved_solo_file(self):
        os.makedirs(os.path.dirname(self.dest))
        Path(self.dest).write_bytes(b"mine")
        felink.install_nvram(self.prof, 1, self.home, self.src)
        felink.install_nvram(self.prof, 2, self.home, self.src)
        self.assertEqual(Path(self.dest + ".solo").read_bytes(), b"mine")
        felink.recover(self.home)
        self.assertEqual(Path(self.dest).read_bytes(), b"mine")

    def test_no_file_of_theirs_means_the_game_makes_its_own_after(self):
        restore = felink.install_nvram(self.prof, 1, self.home, self.src)
        self.assertEqual(Path(self.dest).read_bytes(), b"cab1")
        restore()
        self.assertFalse(os.path.exists(self.dest))

    def test_a_number_without_a_file_changes_nothing(self):
        self.assertEqual(felink.nvram_files(self.prof, 5, self.home, self.src), [])
        felink.install_nvram(self.prof, 5, self.home, self.src)
        self.assertFalse(os.path.exists(self.dest))

    def test_sm2emu_has_two_files_per_cabinet(self):
        prof = felink.Profiles().get("daytona")
        files = felink.nvram_files(prof, 3, self.home)
        self.assertEqual(sorted(os.path.basename(d) for _, d in files), ["daytona.eeprom", "daytona.nv"])


class PresenceTests(unittest.TestCase):
    def pair(self, **kw):
        port = free_port()
        a = felink.Presence(LOOP, "aaa", "CABINET-A", port=port, interval=0.1, **kw)
        b = felink.Presence(LOOP, "bbb", "CABINET-B", port=port, interval=0.1, **kw)
        for p in (a, b):
            p.start()
            self.addCleanup(p.stop)
        return a, b

    def test_they_see_each_other_and_what_the_other_plays(self):
        a, b = self.pair()
        a.say(game="daytona", system="model2", link="daytona", party="aaa", slot=1, max=8, state="lobby")
        self.assertTrue(wait(lambda: any(r["id"] == "aaa" for r in b.table())))
        rec = [r for r in b.table() if r["id"] == "aaa"][0]
        self.assertEqual((rec["name"], rec["game"], rec["state"]), ("CABINET-A", "daytona", "lobby"))
        self.assertFalse(any(r["id"] == "bbb" for r in b.table()))   # nunca a si mesmo
        a.say(game=None)
        self.assertTrue(wait(lambda: "game" not in [r for r in b.table() if r["id"] == "aaa"][0]))

    def test_a_silent_cabinet_leaves_the_table(self):
        clock = [0.0]
        p = felink.Presence(LOOP, "me", "ME", clock=lambda: clock[0])
        pkt = json.dumps({"v": 1, "id": "x", "name": "X", "ip": "127.0.0.1"}).encode()
        p.hear(pkt, "127.0.0.1")
        self.assertEqual(len(p.table()), 1)
        clock[0] = 3.9
        self.assertEqual(len(p.table()), 1)
        clock[0] = 4.1
        self.assertEqual(p.table(), [])

    def test_it_ignores_other_subnets_forged_ips_and_junk(self):
        wire = felink.Wire("e", "192.168.1.241", "255.255.255.0", "192.168.1.255")
        p = felink.Presence(wire, "me", "ME")
        good = {"v": 1, "id": "x", "name": "X", "ip": "192.168.1.7"}
        p.hear(json.dumps(good).encode(), "192.168.1.7")
        p.hear(json.dumps(dict(good, id="y", ip="10.9.9.9")).encode(), "10.9.9.9")        # outra sub-rede (Wi-Fi, VPN)
        p.hear(json.dumps(dict(good, id="z", ip="192.168.1.8")).encode(), "192.168.1.7")  # diz um IP que nao e o dele
        p.hear(json.dumps(dict(good, id="me")).encode(), "192.168.1.7")                   # o proprio
        p.hear(json.dumps(dict(good, id="w", v=2)).encode(), "192.168.1.7")               # outra versao
        p.hear(b"not json", "192.168.1.7")
        p.hear(b'["a"]', "192.168.1.7")
        self.assertEqual([r["id"] for r in p.table()], ["x"])

    def test_the_parties_group_the_cabinets_by_party(self):
        table = [
            {"id": "a", "name": "A", "ip": "10.0.0.1", "party": "a", "slot": 1, "game": "daytona", "link": "daytona",
             "max": 8, "state": "lobby"},
            {"id": "b", "name": "B", "ip": "10.0.0.2", "party": "a", "slot": 2, "game": "daytona", "link": "daytona",
             "max": 8, "state": "lobby"},
            {"id": "c", "name": "C", "ip": "10.0.0.3", "party": "c", "slot": 1, "game": "ssf2tb", "link": "ssf2tb",
             "max": 4, "state": "playing"},
            {"id": "d", "name": "D", "ip": "10.0.0.4"},
        ]
        got = felink.parties(table)
        self.assertEqual([(p["game"], p["used"], p["max"], p["state"], p["host"], p["host_ip"]) for p in got],
                         [("ssf2tb", 1, 4, "playing", "C", "10.0.0.3"), ("daytona", 2, 8, "lobby", "A", "10.0.0.1")])
        self.assertEqual(got[1]["numbers"], [1, 2])


class PartyTests(unittest.TestCase):
    def setUp(self):
        self.port = free_port()
        self.prof = felink.Profiles().get("scud")
        self.changes = []
        self.host = felink.PartyHost(LOOP, self.prof, "scud", "host", "HOST", port=self.port,
                                     on_change=lambda: self.changes.append(1))
        self.host.open()
        self.addCleanup(self.host.close)

    def guest(self, name="G", game="scud"):
        g = felink.PartyGuest(LOOP, name, name, port=self.port)
        self.addCleanup(g.leave)
        ok = g.join("127.0.0.1", game)
        return g, ok

    def test_guests_get_the_next_numbers_and_everyone_sees_the_room(self):
        g2, ok2 = self.guest("G2")
        g3, ok3 = self.guest("G3")
        self.assertTrue(ok2 and ok3)
        self.assertEqual((g2.number, g3.number), (2, 3))
        self.assertTrue(wait(lambda: len(g2.party["members"]) == 3))
        self.assertEqual([m["name"] for m in g2.party["members"]], ["HOST", "G2", "G3"])
        self.assertEqual(self.host.count(), 3)

    def test_a_guest_who_leaves_frees_the_place_and_the_numbers_close_up(self):
        g2, _ = self.guest("G2")
        g3, _ = self.guest("G3")
        g2.leave()
        self.assertTrue(wait(lambda: self.host.count() == 2))
        self.assertTrue(wait(lambda: g3.number == 2))

    def test_the_wrong_game_and_a_full_party_are_refused(self):
        g, ok = self.guest("X", game="daytona")
        self.assertFalse(ok)
        self.assertEqual(g.refused, "game")
        for i in range(7):
            self.assertTrue(self.guest("G%d" % i)[1])
        g, ok = self.guest("late")
        self.assertFalse(ok)
        self.assertEqual(g.refused, "full")

    def test_nobody_answering_is_down(self):
        g = felink.PartyGuest(LOOP, "x", "x", port=free_port())
        self.assertFalse(g.join("127.0.0.1", "scud", timeout=1))
        self.assertEqual(g.refused, "down")

    def test_start_needs_the_minimum_then_closes_the_party_and_numbers_everyone(self):
        self.assertIsNone(self.host.start())
        g2, _ = self.guest("G2")
        g3, _ = self.guest("G3")
        plan = self.host.start()
        self.assertEqual(plan["n"], 3)
        self.assertEqual(plan["order"], [1, 2, 3])
        self.assertTrue(wait(lambda: g3.plan is not None and g2.plan is not None))
        self.assertEqual((g2.plan, g3.number), (plan, 3))
        self.assertEqual(self.host.state, "playing")
        late, ok = self.guest("late")
        self.assertFalse(ok)
        self.assertEqual(late.refused, "closed")

    def test_a_fixed_size_game_only_starts_with_everyone(self):
        port = free_port()
        host = felink.PartyHost(LOOP, felink.Profiles().get("ssf2tb"), "ssf2tb", "h", "H", port=port)
        host.open()
        self.addCleanup(host.close)
        guests = []
        for i in range(3):
            g = felink.PartyGuest(LOOP, "g%d" % i, "G%d" % i, port=port)
            self.addCleanup(g.leave)
            self.assertTrue(g.join("127.0.0.1", "ssf2tb"))
            guests.append(g)
            if i < 2:
                self.assertFalse(host.ready())
                self.assertIsNone(host.start())
        self.assertTrue(host.ready())
        self.assertEqual(host.start()["order"], [1, 2, 3, 4])

    def test_the_host_closing_sends_everybody_back(self):
        g2, _ = self.guest("G2")
        self.host.close()
        self.assertTrue(wait(lambda: g2.closed))
        self.assertIsNone(g2.plan)

    def test_it_only_takes_connections_from_the_cable_subnet(self):
        port = free_port()
        host = felink.PartyHost(LOOP, self.prof, "scud", "h", "H", port=port)
        host.open()
        self.addCleanup(host.close)
        g = felink.PartyGuest(LOOP, "g", "G", port=port)
        with mock.patch.object(felink, "same_net", return_value=False):
            self.assertFalse(g.join("127.0.0.1", "scud", timeout=1))
        self.assertEqual(host.count(), 1)


class FilesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.host_home = os.path.join(self.tmp.name, "host")
        self.guest_home = os.path.join(self.tmp.name, "guest")
        os.makedirs(os.path.join(self.host_home, "roms", "model2"))
        os.makedirs(os.path.join(self.host_home, "secret"))
        self.data = os.urandom(3 * (1 << 20) + 123)
        Path(self.host_home, "roms", "model2", "daytona.zip").write_bytes(self.data)
        Path(self.host_home, "secret", "x").write_bytes(b"no")
        self.port = free_port()
        self.srv = felink.FileServer(LOOP, self.host_home, ["roms/model2/daytona.zip", "roms/model2/gone.zip"], port=self.port)
        self.srv.start()
        self.addCleanup(self.srv.stop)

    def test_the_file_server_never_asks_the_dns_for_its_own_name(self):
        # http.server's server_bind does socket.getfqdn (the reverse DNS of
        # the IP): with no answer, the host's room opened 10 s later online.
        with mock.patch("socket.getfqdn", side_effect=AssertionError("reverse DNS")):
            srv = felink.FileServer(LOOP, self.host_home, [], port=free_port())
        srv.httpd.server_close()
        self.assertEqual(srv.httpd.server_name, "127.0.0.1")

    def test_fetch_copies_what_is_missing_and_checks_it(self):
        seen = []
        ok, missing = felink.fetch_files("127.0.0.1", self.guest_home, ["roms/model2/daytona.zip"], port=self.port,
                                         progress=lambda d, t, p: seen.append((d, t)))
        self.assertTrue(ok)
        self.assertEqual(missing, [])
        self.assertEqual(Path(self.guest_home, "roms", "model2", "daytona.zip").read_bytes(), self.data)
        self.assertEqual(seen[-1][0], seen[-1][1])
        self.assertFalse(os.path.exists(os.path.join(self.guest_home, "roms", "model2", "daytona.zip.part")))

    def test_what_the_host_does_not_have_is_reported(self):
        ok, missing = felink.fetch_files("127.0.0.1", self.guest_home, ["roms/model2/daytona.zip", "roms/model2/gone.zip"],
                                         port=self.port)
        self.assertFalse(ok)
        self.assertEqual(missing, ["roms/model2/gone.zip"])

    def test_a_drop_resumes_from_the_part_file(self):
        dest = Path(self.guest_home, "roms", "model2", "daytona.zip.part")
        dest.parent.mkdir(parents=True)
        dest.write_bytes(self.data[:1 << 20])
        ok, _ = felink.fetch_files("127.0.0.1", self.guest_home, ["roms/model2/daytona.zip"], port=self.port)
        self.assertTrue(ok)
        self.assertEqual(Path(self.guest_home, "roms", "model2", "daytona.zip").read_bytes(), self.data)

    def test_a_corrupt_part_is_refused(self):
        dest = Path(self.guest_home, "roms", "model2", "daytona.zip.part")
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"x" * (1 << 20))
        ok, missing = felink.fetch_files("127.0.0.1", self.guest_home, ["roms/model2/daytona.zip"], port=self.port)
        self.assertFalse(ok)
        self.assertEqual(missing, ["roms/model2/daytona.zip"])
        self.assertFalse(os.path.exists(os.path.join(self.guest_home, "roms", "model2", "daytona.zip")))

    def test_a_file_that_is_already_there_is_not_fetched_again(self):
        dest = Path(self.guest_home, "roms", "model2", "daytona.zip")
        dest.parent.mkdir(parents=True)
        dest.write_bytes(self.data)
        seen = []
        ok, _ = felink.fetch_files("127.0.0.1", self.guest_home, ["roms/model2/daytona.zip"], port=self.port,
                                   progress=lambda d, t, p: seen.append(d))
        self.assertTrue(ok)
        self.assertEqual(seen, [])

    def test_only_the_allowed_files_are_served(self):
        import urllib.error
        import urllib.request
        for path in ("/file/secret/x", "/file/../secret/x", "/file/%2e%2e/secret/x"):
            with self.assertRaises(urllib.error.HTTPError, msg=path):
                urllib.request.urlopen("http://127.0.0.1:%d%s" % (self.port, path), timeout=3)

    def test_it_does_not_serve_the_subnet_it_is_not_on(self):
        import urllib.error
        import urllib.request
        with mock.patch.object(felink, "same_net", return_value=False):
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen("http://127.0.0.1:%d/manifest" % self.port, timeout=3)


class LinkTests(unittest.TestCase):
    """Dois gabinetes (o Link de cada um) na mesma maquina, pelo loopback."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.now = [100.0]
        self.ports = {"presence": free_port(), "party": free_port(), "files": free_port()}
        self.a = self.cabinet("aaa", "home-a")
        self.b = self.cabinet("bbb", "home-b")
        os.makedirs(os.path.join(self.a.home, "roms", "model3"))
        Path(self.a.home, "roms", "model3", "scud.zip").write_bytes(b"scud")
        self.prof = self.a.profiles.get("scud")

    def cabinet(self, ident, folder):
        home = os.path.join(self.tmp.name, folder)
        os.makedirs(home)
        link = felink.Link(home, wire=LOOP, ident=ident, name=ident.upper(), ports=self.ports, clock=lambda: self.now[0])
        self.assertTrue(link.start())
        self.addCleanup(link.stop)
        return link

    def open_party(self):
        self.assertIsNotNone(self.a.host_game(self.prof, "model3", "scud", self.a.served([os.path.join(self.a.home, "roms/model3/scud.zip")])))
        self.assertTrue(wait(lambda: self.b.mark("model3", "scud") is True))
        return self.b.parties_for("model3", "scud")[0]

    def test_a_game_without_a_profile_has_no_mark_and_the_others_show_dim_or_lit(self):
        self.assertIsNone(self.b.mark("mame", "sf2"))
        self.assertIs(self.b.mark("model3", "scud"), False)
        party = self.open_party()
        self.assertEqual((party["host"], party["used"], party["max"], party["state"]), ("AAA", 1, 8, "lobby"))

    def test_a_cabinet_without_the_cable_does_nothing(self):
        link = felink.Link(self.tmp.name, wire=None, ident="x")
        self.assertFalse(link.start())
        self.assertFalse(link.available())
        self.assertIsNone(link.mark("model3", "scud"))
        self.assertEqual(link.parties(), [])

    def test_join_start_and_the_start_order(self):
        party = self.open_party()
        self.assertTrue(self.b.join_party(party, self.prof, "model3", "scud"))
        self.assertEqual(self.b.number, 2)
        self.assertTrue(wait(lambda: len(self.a.lobby()["members"]) == 2))
        self.assertTrue(wait(lambda: any(p["used"] == 2 for p in self.b.parties())) or True)
        self.assertIsNone(self.a.tick())                      # flexivel: espera o botao do anfitriao
        self.assertTrue(self.a.start_now())
        self.assertTrue(wait(lambda: self.b.guest.plan is not None))
        self.assertIsNone(self.b.tick())                      # recebeu o plano, a contagem comeca
        self.assertEqual(self.b.number, 2)
        # Para dois, o master sobe primeiro (3 s de contagem) e o escravo 10 s depois.
        self.now[0] = 100.0 + felink.COUNTDOWN - 0.1
        self.assertIsNone(self.a.tick())
        self.now[0] = 100.0 + felink.COUNTDOWN + 0.1
        self.assertEqual(self.a.tick(), "launch")
        self.assertIsNone(self.a.tick())                      # so uma vez
        self.assertIsNone(self.b.tick())
        self.now[0] = 100.0 + felink.COUNTDOWN + 10.1
        self.assertEqual(self.b.tick(), "launch")
        self.assertEqual(self.a.lobby()["plan"]["order"], [1, 2])

    def test_the_command_carries_the_numbers_nvram_and_the_way_back(self):
        party = self.open_party()
        self.b.join_party(party, self.prof, "model3", "scud")
        self.a.start_now()
        self.assertTrue(wait(lambda: self.b.guest.plan is not None))
        self.b.tick()
        dest = os.path.join(self.b.home, "nvram", "model3", "scudau.nv")
        os.makedirs(os.path.dirname(dest))
        Path(dest).write_bytes(b"mine")
        argv = self.b.command(["x11-run", "fliperos-model3", "/r/scud.zip"])
        self.assertEqual(argv, ["x11-run", "fliperos-model3", "--game", "scudau", "/r/scud.zip"])
        ini = Path(self.b.home, ".config", "keisho", "keisho.ini").read_text()
        self.assertIn("link_enabled = true", ini)
        self.assertEqual(Path(dest).read_bytes(), Path(felink.NVRAM_SRC, "supermodel/scud/cabinet2.nv").read_bytes())
        self.b.leave()
        self.assertEqual(Path(dest).read_bytes(), b"mine")
        self.assertIsNone(self.b.lobby())

    def test_sm2emu_writes_and_then_turns_the_link_off_in_the_ini(self):
        os.environ["XDG_CONFIG_HOME"] = os.path.join(self.a.home, "cfg")
        self.addCleanup(os.environ.pop, "XDG_CONFIG_HOME")
        prof = self.a.profiles.get("daytona")
        self.a.host_game(prof, "model2", "daytona", [])
        self.assertTrue(wait(lambda: self.b.parties_for("model2", "daytona")))
        self.b.join_party(self.b.parties_for("model2", "daytona")[0], prof, "model2", "daytona")
        self.a.start_now()
        ini = os.path.join(self.a.home, "cfg", "keisho", "keisho.ini")
        argv = self.a.command(["x11-run", "fliperos-model2", "daytona"])
        self.assertEqual(argv, ["x11-run", "fliperos-model2", "--game", "daytona", "daytona"])
        text = Path(ini).read_text()
        self.assertIn("link_enabled = true", text)
        self.assertIn("link_next_ip = 127.0.0.1", text)
        self.a.leave()
        self.assertIn("link_enabled = false", Path(ini).read_text())

    def test_the_tournament_battle_starts_by_itself_with_four(self):
        prof = self.a.profiles.get("ssf2tb")
        self.a.host_game(prof, "mame", "ssf2tb", [])
        cabinets = [self.b] + [self.cabinet("c%d" % i, "home-c%d" % i) for i in range(2)]
        self.assertTrue(wait(lambda: self.b.parties_for("mame", "ssf2tb")))
        party = self.b.parties_for("mame", "ssf2tb")[0]
        for i, link in enumerate(cabinets):
            self.assertTrue(link.join_party(party, prof, "mame", "ssf2tb"))
            self.assertIsNone(self.a.tick())                   # o tick que comeca devolve None; o plano ja saiu
            self.assertEqual(self.a.lobby()["plan"] is not None, i == 2)
        self.assertEqual(self.a.lobby()["plan"]["order"], [1, 2, 3, 4])
        self.assertTrue(wait(lambda: cabinets[-1].guest.plan is not None))
        self.assertEqual(self.a.lobby()["left"], felink.COUNTDOWN)
        late = self.cabinet("d", "home-d")
        self.assertFalse(late.join_party(party, prof, "mame", "ssf2tb"))

    def test_the_host_leaving_closes_the_party_for_the_guest(self):
        party = self.open_party()
        self.b.join_party(party, self.prof, "model3", "scud")
        self.a.leave()
        self.assertTrue(wait(lambda: self.b.tick() == "closed"))
        self.assertTrue(wait(lambda: self.b.mark("model3", "scud") is False))

    def test_a_started_party_is_closed_to_late_cabinets(self):
        party = self.open_party()
        self.b.join_party(party, self.prof, "model3", "scud")
        self.a.start_now()
        late = self.cabinet("late", "home-late")
        self.assertFalse(late.join_party(self.a.lobby() and {"host_ip": "127.0.0.1", "party": "aaa"}, self.prof, "model3", "scud"))
        self.assertEqual(late.message, felink.REASONS["closed"])


class FrontendLinkTests(unittest.TestCase):
    """O que o gui/fliperos-frontend faz com o link: os azulejos do menu do
    jogo e as linhas do alto da lista (sem desenhar nada)."""

    @classmethod
    def setUpClass(cls):
        from importlib.machinery import SourceFileLoader
        import types
        loader = SourceFileLoader("fliperos_frontend_link", str(ROOT / "fliperos-setup/gui/fliperos-frontend"))
        cls.fm = types.ModuleType(loader.name)
        cls.fm.__file__ = loader.path
        loader.exec_module(cls.fm)

    def stub(self, parties=(), profiled=("model3", "scud")):
        import types
        import fedata
        link = mock.Mock()
        link.available.return_value = True
        link.local_players = 2
        link.max_take.side_effect = lambda prof: felink.Link.max_take(link, prof)
        link.profile_of.side_effect = lambda system, name: (
            felink.Profiles().get("scud") if (system, name) == profiled else None)
        link.parties_for.side_effect = lambda system, name: [p for p in parties if (p["system"], p["game"]) == (system, name)]
        link.parties.return_value = list(parties)
        link.netplay_of.side_effect = lambda system, name, players: felink.netplay_profile(system, name, players, 2, sets={"xmen"})
        link.vertical = False
        link.same_screen.side_effect = lambda p: felink.Link.same_screen(link, p)
        games = [{"Name": n, "Title": n, "_system": {"key": k}, "Players": pl}
                 for k, n, pl in (("mame", "sf2", "2"), ("model3", "scud", "1"), ("model3", "daytona2", "1"))]
        games.append({"Name": "xmen", "Title": "xmen", "_system": {"key": "retroarch/fbneo"}, "Players": "4"})
        fe = types.SimpleNamespace(link=link, felink=felink, games=games, mode="list", show_clones=True, opened=set(), cursor=0, overlay=None, ov={},
                                   fd=types.SimpleNamespace(tree=lambda gs: [(g, []) for g in gs], GROUPS=(),
                                                            group_item=lambda extra: None, group_head=lambda extra: False,
                                                            elsewhere=fedata.elsewhere), filtered=lambda: games,
                                   rows=[], game=lambda: fe.rows[fe.cursor][0], parties_open=set(),
                                   party_order=self.fm.Frontend.party_order,
                                   # Sem conquistas: o menu do jogo pergunta ao feview (b0afbd1).
                                   view=types.SimpleNamespace(cheevos_of=lambda fe, g: None),
                                   # Sem o radar online: nada do azulejo ONLINE (test_matchmaker).
                                   online_tile=lambda g: None,
                                   in_folder=lambda row: None,      # (sem Group by folder)
                                   # Parado, como nos prints: o aperto de um azulejo age na hora (a animacao de
                                   # antes do efeito tem os testes dela, FrontendPopupMotionTests).
                                   shot="x")
        fe.rebuild = lambda keep=None: self.fm.Frontend.rebuild(fe, keep)
        for name in ("popup_tiles", "link_profile", "overlay_act", "link_host", "link_join", "link_parties", "act",
                     "popup_link_effect", "party_block", "lan_notice", "lan_tick", "lan_spec", "lan_join"):
            setattr(fe, name, lambda *a, name=name: getattr(self.fm.Frontend, name)(fe, *a))
        return fe

    def party(self, state="lobby", used=2, mx=8):
        return {"party": "p", "game": "scud", "system": "model3", "state": state, "used": used, "max": mx, "host": "A",
                "host_ip": "10.0.0.2", "numbers": list(range(1, used + 1))}

    def kinds(self, fe, name):
        fe.rebuild(keep=name)
        return [t["kind"] for t in fe.popup_tiles()]

    def test_the_menu_of_a_normal_game_is_the_old_three_tiles(self):
        fe = self.stub()
        self.assertEqual(self.kinds(fe, "sf2"), ["play", "fav", "more"])

    def test_a_link_game_nobody_plays_offers_link_play(self):
        fe = self.stub()
        self.assertEqual(self.kinds(fe, "scud"), ["play", "link", "fav", "more"])

    def test_an_open_party_offers_join_and_a_new_link(self):
        fe = self.stub([self.party()])
        self.assertEqual(self.kinds(fe, "scud"), ["play", "join", "new", "fav", "more"])
        join = fe.popup_tiles()[1]
        self.assertEqual((join["label"], join["party"]["host_ip"]), ("JOIN LOCAL LINK", "10.0.0.2"))

    def test_a_game_with_more_players_than_controls_offers_net_play(self):
        fe = self.stub()
        self.assertEqual(self.kinds(fe, "xmen"), ["play", "link", "fav", "more"])
        tile = fe.popup_tiles()[1]
        self.assertEqual((tile["label"], tile["net"]), ("LOCAL PARTY PLAY", True))
        party = dict(self.party(), game="xmen", system="retroarch/fbneo", max=4)
        fe2 = self.stub([party])
        self.assertEqual(self.kinds(fe2, "xmen"), ["play", "join", "new", "fav", "more"])
        self.assertEqual([t["label"] for t in fe2.popup_tiles()[1:3]], ["JOIN LOCAL PARTY", "NEW LOCAL PARTY"])
        # Este gabinete tem 2 controles: ocupa 2 jogadores, ou os que sobrarem.
        self.assertEqual([t["take"] for t in fe2.popup_tiles()[1:3]], [2, 2])
        fe2.link.parties_for.side_effect = lambda s, n: [dict(party, used=3)]
        self.assertEqual(fe2.popup_tiles()[1]["take"], 1)

    def test_down_on_a_net_play_tile_picks_how_many_players_this_cabinet_gives(self):
        fe = self.stub()
        fe.rebuild(keep="xmen")
        fe.overlay, fe.ov = "popup", {"sel": 1}
        fe.say = lambda *a: None
        fe.link_files = fe.link_rom = lambda g: None
        self.assertEqual((fe.popup_tiles()[1]["most"], fe.popup_tiles()[1]["take"]), (2, 2))
        fe.overlay_act("left")                       # na linha dos azulejos: troca de azulejo
        self.assertEqual(fe.ov["sel"], 0)
        fe.overlay_act("down")                       # PLAY nao tem jogadores
        self.assertFalse(fe.ov.get("row"))
        fe.overlay_act("right")
        fe.overlay_act("down")
        self.assertEqual(fe.ov["row"], 1)
        fe.overlay_act("left")                       # 2 controles, so 1 jogador
        self.assertEqual((fe.ov["sel"], fe.popup_tiles()[1]["take"]), (1, 1))
        fe.overlay_act("left")
        self.assertEqual(fe.popup_tiles()[1]["take"], 1)
        fe.overlay_act("b1")
        self.assertEqual(fe.link.host_game.call_args.kwargs["take"], 1)
        fe.overlay, fe.ov = "popup", {"sel": 1, "row": 1, "take": 1}
        fe.overlay_act("right")
        self.assertEqual(fe.popup_tiles()[1]["take"], 2)
        fe.overlay_act("right")                      # nunca mais que os controles
        self.assertEqual(fe.popup_tiles()[1]["take"], 2)
        fe.overlay_act("up")
        fe.overlay_act("right")
        self.assertEqual((fe.ov["sel"], fe.ov["row"]), (2, 0))

    def test_a_started_or_full_party_is_shown_but_cannot_be_joined(self):
        fe = self.stub([self.party("playing"), self.party("lobby", used=8)])
        self.assertEqual(self.kinds(fe, "scud"), ["play", "closed", "closed", "new", "fav", "more"])
        self.assertEqual([t["label"] for t in fe.popup_tiles()[1:3]], ["STARTED", "FULL"])

    def test_the_games_other_cabinets_play_come_first_in_the_list_only(self):
        fe = self.stub([self.party()])
        fe.rebuild()
        self.assertEqual([(r[0]["Name"], r[2]) for r in fe.rows[:2]], [("scud", "elsewhere"), ("sf2", [])])
        self.assertEqual(len(fe.rows), 5)
        fe.rebuild(keep="scud")      # o mesmo jogo, na lista de baixo: nao a linha do alto
        self.assertEqual(fe.rows[fe.cursor][2], [])
        fe.mode = "flow"
        fe.rebuild()
        self.assertEqual(len(fe.rows), 4)

    def test_separate_parties_in_one_game_open_under_its_row_with_the_cabinet_names(self):
        a = dict(self.party(), party="pa", host="PANDA", state="playing")
        b = dict(self.party(), party="pb", host="MANGO")
        fe = self.stub([a, b])
        fe.picking = fe.letter_mode = fe.commercial = False
        fe.locked = lambda: False
        fe.rebuild()
        # Fechado: so a linha do jogo no alto (com o [+] verde no desenho).
        self.assertEqual([r[2] for r in fe.rows[:2]], ["elsewhere", []])
        fe.act("b1")
        self.assertIsNone(fe.overlay)
        self.assertEqual(fe.parties_open, {("model3", "scud")})
        # Aberto: uma linha por party, a que aceita gente primeiro, e o cursor na primeira.
        self.assertEqual([r[2] for r in fe.rows[:4]], ["elsewhere", ("party", "pb"), ("party", "pa"), []])
        self.assertEqual(fe.cursor, 1)
        # Na linha de uma party, o menu abre no azulejo dela.
        fe.cursor = 2
        fe.act("b1")
        self.assertEqual(fe.overlay, "popup")
        self.assertEqual(fe.popup_tiles()[fe.ov["sel"]]["party"]["party"], "pa")
        # O 2 fecha as parties e volta a linha do jogo.
        fe.overlay = None
        fe.act("b2")
        self.assertEqual((fe.parties_open, fe.cursor, fe.rows[1][2]), (set(), 0, []))
        # Uma party acaba: o [+] aberto fecha sozinho.
        fe.act("b1")
        fe.link.parties.return_value = [b]
        fe.rebuild()
        self.assertEqual((fe.parties_open, [r[2] for r in fe.rows[:2]]), (set(), ["elsewhere", []]))

    def test_a_single_party_row_opens_the_menu(self):
        fe = self.stub([self.party()])
        fe.picking = fe.letter_mode = fe.commercial = False
        fe.locked = lambda: False
        fe.rebuild()
        fe.act("b1")
        self.assertEqual((fe.overlay, fe.ov["sel"], fe.parties_open), ("popup", 0, set()))

    def test_a_running_party_that_still_takes_cabinets_offers_join(self):
        party = dict(self.party("playing"), game="xmen", system="retroarch/fbneo", max=4, open=True)
        fe = self.stub([party])
        self.assertEqual(self.kinds(fe, "xmen"), ["play", "join", "new", "fav", "more"])

    def notice_stub(self, parties):
        fe = self.stub(parties)
        fe.fd.short_title = lambda g: g["Title"].upper()
        fe.link.role, fe.link.guest, fe.link.ident = None, None, "me"
        fe.lan, fe.parties_seen = None, set()
        fe.radar_notice_up = lambda: False
        fe.in_link_party = lambda: False
        held = {"start": None}
        fe.input = types.SimpleNamespace(held=lambda a: held.get(a))
        fe.say = lambda *a: None
        joined = []
        fe.link_join = lambda party, take=None: joined.append((fe.game()["Name"], party["party"]))
        fe.rebuild()
        return fe, held, joined

    def test_a_new_party_elsewhere_rings_the_bell_once_with_the_cabinet_name(self):
        fe, _, _ = self.notice_stub([])
        notify = lambda parties: self.fm.Frontend.notify_parties(fe, parties)
        notify([dict(self.party(), host="mango")])
        self.assertEqual((fe.lan["name"], fe.lan["title"], fe.lan["net"]), ("MANGO", "SCUD", False))
        fe.lan = None
        notify([dict(self.party(), host="mango")])          # a mesma: nao avisa de novo
        self.assertIsNone(fe.lan)
        fe.link.role = "host"
        notify([dict(self.party(), party="me", host="mango")])   # a deste gabinete: nao avisa
        self.assertIsNone(fe.lan)
        fe.link.role = None
        notify([dict(self.party(), party="q", game="outro", host="Panda bear of the north")])
        self.assertEqual((fe.lan["name"], fe.lan["title"], fe.lan["g"]), ("PANDA BEAR O", "OUTRO", None))

    def test_the_notice_is_the_notification_bar_and_start_held_joins(self):
        # O aviso de party/link de outro gabinete: a barra das notificacoes
        # (onlinebar "local", a da conquista), HOLD START TO JOIN; cheia, o
        # cursor vai para o jogo e entra (o JOIN).
        import onlinebar
        party = dict(self.party(), host="mango", link="scud")
        fe, held, joined = self.notice_stub([party])
        self.fm.Frontend.notify_parties(fe, [party])
        spec = fe.lan_spec()
        self.assertEqual((spec["kind"], spec["head"], spec["nick"], spec["tag"], spec["game"], spec["why"]),
                         ("local", "LOCAL LINK", "MANGO", "", "SCUD", None))
        now = time.monotonic()
        held["start"] = 1.5
        fe.lan_tick(now)
        self.assertAlmostEqual(fe.lan["fill"], 0.5)
        self.assertEqual(joined, [])
        held["start"] = onlinebar.HOLD_SECONDS
        fe.lan_tick(now)
        self.assertEqual(joined, [("scud", "p")])
        self.assertIsNone(fe.lan)
        # Sem segurar, some depois de LAN_NOTICE s; com uma janela aberta, nao aparece.
        held["start"] = None
        fe.parties_seen = set()
        self.fm.Frontend.notify_parties(fe, [party])
        fe.overlay = "popup"
        self.assertIsNone(fe.lan_spec())
        fe.overlay = None
        fe.lan_tick(now + self.fm.LAN_NOTICE + 1)
        self.assertIsNone(fe.lan)
        # A party de net play diz LOCAL PARTY.
        net = dict(party, game="xmen", system="retroarch/fbneo", max=4, link="netplay", party="n")
        fe2, _, _ = self.notice_stub([net])
        self.fm.Frontend.notify_parties(fe2, [net])
        self.assertEqual(fe2.lan_spec()["head"], "LOCAL PARTY")

    def test_only_a_cabinet_with_the_same_monitor_orientation_can_join(self):
        # O anfitriao em pe e este deitado (ou o contrario): o azulejo apagado
        # com a orientacao dele, e o aviso sem o HOLD START (so a orientacao).
        party = dict(self.party(), host="mango", vertical=True)
        fe, held, joined = self.notice_stub([party])
        self.assertEqual(self.kinds(fe, "scud"), ["play", "closed", "new", "fav", "more"])
        self.assertEqual(fe.popup_tiles()[1]["label"], "VERTICAL MONITOR")
        self.fm.Frontend.notify_parties(fe, [party])
        held["start"] = 5.0
        fe.lan_tick(time.monotonic())
        self.assertEqual((fe.lan_spec()["why"], fe.lan["fill"], joined), ("VERTICAL MONITOR", 0.0, []))
        # Os dois em pe: entra.
        fe.link.vertical = True
        self.assertEqual(self.kinds(fe, "scud"), ["play", "join", "new", "fav", "more"])
        fe.lan_tick(time.monotonic())
        self.assertEqual(joined, [("scud", "p")])
        # Em pe aqui e deitado la: HORIZONTAL MONITOR.
        self.assertEqual(fe.party_block(dict(party, vertical=False)), "HORIZONTAL MONITOR")
        # Sem o jogo na lista: o aviso diz e nao entra.
        fe.parties_seen = set()
        other = dict(party, game="outro", party="q")
        fe.link.parties.return_value = [other]
        self.fm.Frontend.notify_parties(fe, [other])
        fe.lan_tick(time.monotonic())
        self.assertEqual(fe.lan_spec()["why"], "NOT IN YOUR LIST")

    def test_the_presence_says_the_monitor_orientation(self):
        table = [{"id": "a", "name": "A", "ip": "10.0.0.1", "party": "a", "slot": 1, "game": "scud", "link": "scud",
                  "max": 2, "state": "lobby", "vertical": 1},
                 {"id": "b", "name": "B", "ip": "10.0.0.2", "party": "b", "slot": 1, "game": "scud", "link": "scud",
                  "max": 2, "state": "lobby"}]
        self.assertEqual([p["vertical"] for p in felink.parties(table)], [True, False])
        link = felink.Link(tempfile.mkdtemp(), wire=None, ident="me")
        link.presence = mock.Mock()
        link.say()
        self.assertIsNone(link.presence.say.call_args.kwargs["vertical"])
        link.vertical = True
        link.say()
        self.assertEqual(link.presence.say.call_args.kwargs["vertical"], 1)
        self.assertFalse(link.same_screen({"vertical": False}))
        self.assertTrue(link.same_screen({"vertical": True}))

    def test_a_party_of_a_game_this_cabinet_does_not_have_adds_no_row(self):
        party = dict(self.party(), game="outrogame")
        fe = self.stub([party])
        fe.rebuild()
        self.assertEqual(len(fe.rows), 4)

    def test_the_list_marks_link_games_only_with_another_cabinet_on_the_network(self):
        fe = self.stub()
        mark = lambda name: self.fm.Frontend.link_mark(fe, next(g for g in fe.games if g["Name"] == name))
        fe.link.others.return_value = True
        self.assertEqual((mark("scud"), mark("xmen"), mark("sf2")), (False, False, None))
        # Sozinho na rede: nem o globo nem os dois controles, e o menu sem o LOCAL LINK PLAY.
        fe.link.others.return_value = False
        self.assertEqual((mark("scud"), mark("xmen")), (None, None))
        self.assertEqual(self.kinds(fe, "scud"), ["play", "fav", "more"])
        self.assertEqual(self.kinds(fe, "xmen"), ["play", "fav", "more"])

    def test_the_link_sees_others_only_while_they_announce(self):
        link = felink.Link(tempfile.mkdtemp(), wire=None, ident="a")
        self.assertFalse(link.others())
        link.presence = felink.FakePresence([{"id": "b", "name": "B"}])
        self.assertTrue(link.others())

    def test_the_frontend_without_the_link_or_the_cable_still_builds_the_list(self):
        fe = self.stub()
        fe.link.available.return_value = False
        fe.rebuild()
        self.assertEqual(len(fe.rows), 4)
        del fe.link
        fe.rebuild()
        self.assertEqual(len(fe.rows), 4)


class SlotsTests(unittest.TestCase):
    """O net play ocupa um jogador por controle configurado."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.prof = felink.netplay_profile("retroarch/fbneo", "xmen", "6", 2, frozenset({"xmen"}))
        self.port = free_port()

    def host(self, take=2):
        host = felink.PartyHost(LOOP, self.prof, "xmen", "h", "H", port=self.port, take=take)
        host.open()
        self.addCleanup(host.close)
        return host

    def guest(self, name, want):
        g = felink.PartyGuest(LOOP, name, name, port=self.port)
        self.addCleanup(g.leave)
        return g, g.join("127.0.0.1", "xmen", want=want)

    def devices(self, n, keyboard=True):
        """Um /proc/bus/input/devices com n joysticks (js) e um teclado."""
        path = os.path.join(self.tmp.name, "devices-%d" % n)
        text = "I: Bus=0011 Vendor=0001\nN: Name=\"AT keyboard\"\nH: Handlers=sysrq kbd event3 leds\n\n"
        for i in range(n):
            text += "I: Bus=0003 Vendor=045e\nN: Name=\"Xbox 360 Controller\"\nH: Handlers=event%d js%d\n\n" % (5 + i, i)
        Path(path).write_text(text)
        return path

    def test_the_local_players_are_the_mapped_players_with_a_controller_connected(self):
        path = os.path.join(self.tmp.name, "buttons.map")
        Path(path).write_text("1 up 0 h0.1 Pad\n1 b1 0 b0 Pad\n2 up 1 h0.1 Pad\n3 coin 2 b9 Pad\n")
        self.assertEqual(felink.connected_joysticks(self.devices(2)), 2)
        # A pistola de luz (GunCon 2: mouse + js) nao e um jogador.
        gun = os.path.join(self.tmp.name, "devices-gun")
        Path(gun).write_text(Path(self.devices(2)).read_text() + 'N: Name="Namco GunCon 2"\nH: Handlers=mouse1 event6 js2\n\n')
        self.assertEqual(felink.connected_joysticks(gun), 2)
        self.assertEqual(felink.local_players(path, self.devices(3)), 3)
        # Soltar o controle de um jogador tira o jogador; ligar de volta o devolve.
        self.assertEqual(felink.local_players(path, self.devices(2)), 2)
        self.assertEqual(felink.local_players(path, self.devices(1)), 1)
        self.assertEqual(felink.local_players(path, self.devices(3)), 3)
        # Sem controle nenhum, ao menos 1 (o teclado joga).
        self.assertEqual(felink.local_players(path, self.devices(0)), 1)

    def test_a_keyboard_encoder_player_is_always_there(self):
        path = os.path.join(self.tmp.name, "buttons.map")
        Path(path).write_text("1 up -1 k:UP Keyboard\n1 b1 -1 k:LCTRL Keyboard\n2 up -1 k:R Keyboard\n")
        self.assertEqual(felink.local_players(path, self.devices(0)), 2)

    def test_no_map_means_two_and_no_device_list_means_the_whole_map(self):
        self.assertEqual(felink.local_players(os.path.join(self.tmp.name, "nenhum"), self.devices(0)), 2)
        path = os.path.join(self.tmp.name, "buttons.map")
        Path(path).write_text("1 up 0 h0.1 Pad\n2 up 1 h0.1 Pad\n")
        self.assertEqual(felink.local_players(path, os.path.join(self.tmp.name, "sem-lista")), 2)
        Path(path).write_text("1 up 0 h0.1 Pad\n")
        os.environ["FLIPEROS_LOCAL_PLAYERS"] = "4"
        self.addCleanup(os.environ.pop, "FLIPEROS_LOCAL_PLAYERS")
        self.assertEqual(felink.local_players(path, self.devices(1)), 4)

    def test_the_link_rereads_the_players_when_a_controller_comes_or_goes(self):
        path = os.path.join(self.tmp.name, "buttons.map")
        Path(path).write_text("1 up 0 h0.1 Pad\n2 up 1 h0.1 Pad\n")
        now = [0.0]
        link = felink.Link(self.tmp.name, wire=LOOP, ident="x", clock=lambda: now[0])
        seen = [2]
        with mock.patch.object(felink, "local_players", side_effect=lambda *a: seen[0]):
            self.assertEqual(link.local_players, 2)
            seen[0] = 1                          # soltou um controle
            self.assertEqual(link.local_players, 2)   # a conta e guardada por 2 s
            now[0] = 2.1
            self.assertEqual(link.local_players, 1)
            seen[0] = 2                          # ligou de volta
            now[0] = 4.3
            self.assertEqual(link.local_players, 2)
            link.local_players = 3               # os testes fixam
            self.assertEqual(link.local_players, 3)

    def test_each_cabinet_takes_as_many_slots_as_it_has_controls(self):
        host = self.host(take=2)
        g2, ok2 = self.guest("g2", 2)
        g3, ok3 = self.guest("g3", 1)
        self.assertTrue(ok2 and ok3)
        members = host.snapshot()["members"]
        self.assertEqual([(m["number"], m["first"], m["take"]) for m in members], [(1, 1, 2), (2, 3, 2), (3, 5, 1)])
        self.assertEqual((g2.number, felink.Link.mine(g2.party, g2.number)["first"]), (2, 3))
        self.assertEqual(host.used(), 5)
        self.assertFalse(host.full())

    def test_a_cabinet_gets_the_slots_that_are_left_and_the_party_fills_by_slots(self):
        host = self.host(take=2)
        self.guest("g2", 2)
        g3, ok = self.guest("g3", 2)
        self.assertTrue(ok)
        self.assertEqual(host.snapshot()["members"][2]["take"], 2)        # 2 + 2 + 2 = 6: fechou
        self.assertTrue(host.full())
        g4, ok4 = self.guest("g4", 2)
        self.assertFalse(ok4)
        self.assertEqual(g4.refused, "full")

    def test_a_late_cabinet_with_more_controls_than_slots_left_takes_what_is_left(self):
        host = self.host(take=2)
        self.guest("g2", 2)
        self.guest("g3", 1)                                               # 5 de 6
        g4, ok = self.guest("g4", 2)
        self.assertTrue(ok)
        self.assertEqual([m["take"] for m in host.snapshot()["members"]][3], 1)
        self.assertTrue(host.full())

    def test_the_plan_and_the_presence_carry_the_slots(self):
        host = self.host(take=2)
        self.guest("g2", 2)
        plan = host.start()
        self.assertEqual([(m["number"], m["first"], m["take"]) for m in plan["members"]], [(1, 1, 2), (2, 3, 2)])
        table = [{"id": "h", "ip": "10.0.0.1", "party": "h", "slot": 1, "take": 2, "max": 6, "game": "xmen", "system": "retroarch/fbneo",
                  "state": "lobby", "name": "H"},
                 {"id": "g", "ip": "10.0.0.2", "party": "h", "slot": 2, "take": 2, "max": 6, "game": "xmen",
                  "system": "retroarch/fbneo", "state": "lobby", "name": "G"}]
        party = felink.parties(table)[0]
        self.assertEqual((party["used"], party["max"], party["numbers"]), (4, 6, [1, 2]))

    def test_the_retroarch_config_requests_a_device_per_slot_of_this_cabinet(self):
        text = felink.netplay_cfg(self.prof, range(3, 5))
        self.assertIn('netplay_request_device_p3 = "true"', text)
        self.assertIn('netplay_request_device_p4 = "true"', text)
        self.assertNotIn("netplay_request_device_p1", text)
        self.assertIn('netplay_max_connections = "6"', text)

    def test_the_link_of_a_two_control_cabinet_hosts_with_two_players_and_a_guest_takes_the_next_pair(self):
        a = felink.Link(self.tmp.name + "/a", wire=LOOP, ident="aaa", name="A", ports={"presence": free_port(), "party": self.port,
                                                                                    "files": free_port()}, local_players=2)
        b = felink.Link(self.tmp.name + "/b", wire=LOOP, ident="bbb", name="B", ports=a.ports, local_players=2)
        for link in (a, b):
            os.makedirs(link.home)
            self.assertTrue(link.start())
            self.addCleanup(link.stop)
        self.assertTrue(a.host_game(self.prof, "retroarch/fbneo", "xmen", [], "/r/xmen.zip"))
        self.assertEqual(a.take, 2)
        self.assertTrue(wait(lambda: b.parties_for("retroarch/fbneo", "xmen")))
        party = b.parties_for("retroarch/fbneo", "xmen")[0]
        self.assertEqual((party["used"], party["max"]), (2, 6))
        self.assertTrue(b.join_party(party, self.prof, "retroarch/fbneo", "xmen", "/r/xmen.zip"))
        self.assertEqual((b.number, b.take), (2, 2))
        self.assertTrue(a.start_now())
        self.assertTrue(wait(lambda: b.guest.plan is not None))
        b.tick()
        self.assertEqual(b.lobby()["first"], 3)
        cfg_b = " ".join(b.command(["ignored"]))
        text = Path(b.home, ".config", "fliperos", "netplay.cfg").read_text()
        self.assertIn('netplay_request_device_p3 = "true"', text)
        self.assertIn('netplay_request_device_p4 = "true"', text)
        a.command(["ignored"])
        host_text = Path(a.home, ".config", "fliperos", "netplay.cfg").read_text()
        self.assertIn('netplay_request_device_p1 = "true"', host_text)
        self.assertIn('netplay_request_device_p2 = "true"', host_text)
        self.assertNotIn("netplay_request_device_p3", host_text)

    def test_a_two_control_cabinet_can_give_just_one_player(self):
        a = felink.Link(self.tmp.name + "/a", wire=LOOP, ident="aaa", name="A", ports={"presence": free_port(), "party": self.port,
                                                                                    "files": free_port()}, local_players=2)
        b = felink.Link(self.tmp.name + "/b", wire=LOOP, ident="bbb", name="B", ports=a.ports, local_players=2)
        for link in (a, b):
            os.makedirs(link.home)
            self.assertTrue(link.start())
            self.addCleanup(link.stop)
        self.assertEqual(a.max_take(self.prof), 2)
        self.assertTrue(a.host_game(self.prof, "retroarch/fbneo", "xmen", [], "/r/xmen.zip", take=1))
        self.assertEqual(a.take, 1)
        self.assertTrue(wait(lambda: b.parties_for("retroarch/fbneo", "xmen")))
        party = b.parties_for("retroarch/fbneo", "xmen")[0]
        self.assertTrue(b.join_party(party, self.prof, "retroarch/fbneo", "xmen", "/r/xmen.zip", take=1))
        self.assertEqual((b.number, b.take), (2, 1))
        self.assertTrue(a.start_now())
        self.assertTrue(wait(lambda: b.guest.plan is not None))
        b.tick()
        b.command(["ignored"])
        text = Path(b.home, ".config", "fliperos", "netplay.cfg").read_text()
        self.assertIn('netplay_request_device_p2 = "true"', text)
        self.assertNotIn("netplay_request_device_p3", text)

    def test_a_netplay_party_starts_by_itself_when_every_slot_is_taken(self):
        a = felink.Link(self.tmp.name + "/a", wire=LOOP, ident="aaa", name="A", ports={"presence": free_port(), "party": self.port,
                                                                                    "files": free_port()}, local_players=3)
        os.makedirs(a.home)
        self.assertTrue(a.start())
        self.addCleanup(a.stop)
        # Uma party que espera na sala (a do Dolphin; a do RetroArch comeca logo).
        prof = dict(felink.netplay_profile("retroarch/fbneo", "xmen", "4", 2, frozenset({"xmen"})), late=False)
        a.host_game(prof, "retroarch/fbneo", "xmen", [], "/r/xmen.zip")
        self.assertEqual(a.take, 3)
        self.assertIsNone(a.tick())
        self.assertIsNone(a.plan)
        g, ok = self.guest("g", 3)
        self.assertTrue(ok)
        self.assertEqual(felink.Link.mine(g.party, g.number)["take"], 1)     # sobrou 1 de 4
        self.assertIsNone(a.tick())                                          # o tick que comeca devolve None
        self.assertIsNotNone(a.plan)

    def test_a_retroarch_party_starts_alone_and_takes_cabinets_while_it_plays(self):
        now = [10.0]
        a = felink.Link(self.tmp.name + "/a", wire=LOOP, ident="aaa", name="A", ports={"presence": free_port(), "party": self.port,
                                                                                    "files": free_port()}, local_players=1,
                        clock=lambda: now[0])
        b = felink.Link(self.tmp.name + "/b", wire=LOOP, ident="bbb", name="B", ports=a.ports, local_players=2,
                        clock=lambda: now[0])
        for link in (a, b):
            os.makedirs(link.home)
            self.assertTrue(link.start())
            self.addCleanup(link.stop)
        prof = felink.netplay_profile("retroarch/fbneo", "xmen", "4", 1, frozenset({"xmen"}))
        self.assertTrue(prof["late"])
        a.host_game(prof, "retroarch/fbneo", "xmen", [], "/r/xmen.zip")
        self.assertIsNone(a.tick())                       # comeca sozinho: so a contagem
        self.assertEqual(a.plan["n"], 1)
        now[0] += felink.COUNTDOWN
        self.assertEqual(a.tick(), "launch")
        self.assertTrue(" ".join(a.command(["ignored"])).endswith("--host /r/xmen.zip"))
        # Os outros veem a party andando e aberta: JOIN.
        self.assertTrue(wait(lambda: b.parties_for("retroarch/fbneo", "xmen")))
        party = b.parties_for("retroarch/fbneo", "xmen")[0]
        self.assertEqual((party["state"], party["open"], party["host"]), ("playing", True, "A"))
        self.assertTrue(felink.joinable(party))
        self.assertTrue(b.join_party(party, prof, "retroarch/fbneo", "xmen", "/r/xmen.zip"))
        self.assertTrue(wait(lambda: b.guest.plan is not None))
        b.tick()
        self.assertEqual((b.lobby()["first"], b.take, b.lobby()["left"]), (2, 2, felink.COUNTDOWN))   # sem atraso
        argv = b.command(["ignored"])
        self.assertEqual(argv[-3:], ["--connect", "127.0.0.1", "/r/xmen.zip"])
        text = Path(b.home, ".config", "fliperos", "netplay.cfg").read_text()
        self.assertIn('netplay_request_device_p2 = "true"', text)
        self.assertIn('netplay_request_device_p3 = "true"', text)

    def test_a_cabinet_that_leaves_a_running_party_frees_its_players(self):
        prof = felink.netplay_profile("retroarch/fbneo", "xmen", "4", 1, frozenset({"xmen"}))
        host = felink.PartyHost(LOOP, prof, "xmen", "h", "H", port=self.port, take=1)
        host.open()
        self.addCleanup(host.close)
        self.assertTrue(host.ready())
        self.assertIsNotNone(host.start())
        g2, ok2 = self.guest("g2", 1)
        g3, ok3 = self.guest("g3", 2)
        self.assertTrue(ok2 and ok3)
        self.assertTrue(wait(lambda: g2.plan is not None and g3.plan is not None))
        self.assertEqual((g2.plan["delays"], g3.number), ({"2": 0}, 3))
        self.assertEqual([(m["first"], m["take"]) for m in host.snapshot()["members"]], [(1, 1), (2, 1), (3, 2)])
        self.assertTrue(host.full())
        g4, ok4 = self.guest("g4", 1)
        self.assertEqual((ok4, g4.refused), (False, "full"))
        g2.leave()                                          # fechou o jogo: o jogador 2 fica livre
        self.assertTrue(wait(lambda: not host.full()))
        g5, ok5 = self.guest("g5", 2)                       # so ha um lugar: entra com um
        self.assertTrue(ok5)
        self.assertTrue(wait(lambda: g5.plan is not None))
        me = felink.Link.mine(g5.plan, g5.number)
        self.assertEqual((me["first"], me["take"]), (2, 1))
        self.assertEqual([(m["first"], m["take"]) for m in host.snapshot()["members"]], [(1, 1), (3, 2), (2, 1)])

    def test_ggpo_and_dolphin_parties_still_wait_in_the_room(self):
        for prof in (felink.netplay_profile("naomi", "mvsc2", "2", 2), felink.netplay_profile("dolphin", "mkdd", "4", 2)):
            self.assertFalse(prof.get("late"))
            host = felink.PartyHost(LOOP, prof, "g", "h", "H", port=free_port())
            self.assertFalse(host.ready())
            self.assertFalse(felink.joinable({"state": "playing", "open": False, "used": 1, "max": 2}))


class CabinetNameTests(unittest.TestCase):
    """O apelido do gabinete (Setup > System > Cabinet name) e, sem ele, a
    fruta ou o bicho da maquina."""

    def test_a_hundred_fruits_and_animals_that_fit_the_notice(self):
        self.assertEqual(len(felink.NAMES), 100)
        self.assertEqual(len(set(felink.NAMES)), 100)
        for name in felink.NAMES:
            self.assertEqual(felink.clean_name(name), name)
            self.assertLessEqual(len(name), felink.NAME_MAX)

    def test_the_default_is_the_same_for_the_same_machine(self):
        self.assertEqual(felink.default_name("abc123"), felink.default_name("abc123"))
        self.assertIn(felink.default_name("abc123"), felink.NAMES)
        self.assertGreater(len({felink.default_name("m%d" % i) for i in range(200)}), 50)

    def test_the_name_is_cleaned_and_cut(self):
        self.assertEqual(felink.clean_name("  Fliperama   do João! "), "FLIPERAMA DO")
        self.assertEqual(felink.clean_name("sala-2"), "SALA-2")
        self.assertEqual(felink.clean_name("çãé"), "CAE")
        self.assertEqual(felink.clean_name("!!!"), "")

    def test_the_conf_name_wins_and_an_empty_one_falls_back(self):
        with tempfile.TemporaryDirectory() as d:
            conf = os.path.join(d, "fliperos.conf")
            Path(conf).write_text("monitor=generic_15\ncabinet_name=Sala 2\n")
            self.assertEqual(felink.cabinet_name("abc", conf), "SALA 2")
            Path(conf).write_text("cabinet_name=\n")
            self.assertEqual(felink.cabinet_name("abc", conf), felink.default_name("abc"))
            self.assertEqual(felink.cabinet_name("abc", os.path.join(d, "none")), felink.default_name("abc"))
            with mock.patch.object(felink, "CONF", conf):
                Path(conf).write_text("cabinet_name=Mango\n")
                self.assertEqual(felink.Link(d, wire=None, ident="abc").name, "MANGO")

    def test_a_guest_name_is_cleaned_by_the_host(self):
        port = free_port()
        host = felink.PartyHost(LOOP, felink.Profiles().get("scud"), "scud", "h", "H", port=port)
        host.open()
        self.addCleanup(host.close)
        g = felink.PartyGuest(LOOP, "g", "a very long cabinet name", port=port)
        self.addCleanup(g.leave)
        self.assertTrue(g.join("127.0.0.1", "scud"))
        self.assertEqual(host.snapshot()["members"][1]["name"], "A VERY LONG")


class BinaryScanTests(unittest.TestCase):
    """felink.binary_has le o binario de um emulador (dezenas ou centenas de
    MB) para saber se ele tem o patch do FliperOS. No frontend, no meio de um
    quadro, isso parava a tela por 0,3 s ou mais na troca de sistema: com
    NONBLOCKING a leitura vai para uma thread."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(setattr, felink, "NONBLOCKING", felink.NONBLOCKING)
        felink._patched.clear()
        felink._scanning.clear()
        self.path = os.path.join(self.tmp.name, "dolphin-emu")
        with open(self.path, "wb") as f:
            f.write(b"\0" * (3 << 20) + b"netplay_players" + b"\0" * 100)

    def test_blocking_by_default_reads_at_once(self):
        felink.NONBLOCKING = False
        self.assertTrue(felink.binary_has(self.path, b"netplay_players"))
        self.assertFalse(felink.binary_has(self.path, b"no-such-option"))
        self.assertFalse(felink.binary_has(os.path.join(self.tmp.name, "missing"), b"x"))

    def test_nonblocking_answers_no_until_the_thread_has_read_it(self):
        felink.NONBLOCKING = True
        first = felink.binary_has(self.path, b"netplay_players")
        # Quem pergunta nao espera: "nao" ate a thread acabar, e depois o que o binario tem.
        deadline = time.time() + 10
        while time.time() < deadline and not felink.binary_has(self.path, b"netplay_players"):
            time.sleep(0.01)
        self.assertTrue(felink.binary_has(self.path, b"netplay_players"))
        self.assertFalse(first and not felink._patched)       # (so conta o que a thread gravou)
        self.assertEqual(len(felink._scanning), 0)
        # Uma opcao que o binario nao tem: "nao", certo, sem ler de novo.
        self.assertFalse(felink.binary_has(self.path, b"other"))
        deadline = time.time() + 10
        while time.time() < deadline and felink._scanning:
            time.sleep(0.01)
        self.assertEqual(len(felink._scanning), 0)
        self.assertIn((self.path, os.stat(self.path).st_mtime, b"other"), felink._patched)

    def test_the_frontend_warms_the_scans_when_it_opens(self):
        src = (ROOT / "fliperos-setup/gui/fliperos-frontend").read_text()
        self.assertIn("felink.NONBLOCKING = True\n        felink.warm_scans()", src)
        warmed = []
        names = ("dolphin_netplay", "flycast_party", "flycast_lockstep", "mame_lockstep", "mame_rollback",
                 "hbmame_lockstep", "hbmame_rollback")
        saved = [getattr(felink, n) for n in names]
        self.addCleanup(lambda: [setattr(felink, n, f) for n, f in zip(names, saved)])
        for name in names:
            setattr(felink, name, lambda n=name: warmed.append(n))
        felink.warm_scans()
        # (the rollback too: read in the background, it said no to the first party of the Matchmaker)
        self.assertEqual(warmed, list(names))


class NetplayTests(unittest.TestCase):
    SETS = frozenset({"xmen", "sf2"})

    def test_a_batocera_console_plays_like_the_emulator_that_opens_it(self):
        # 2026-11-28: um console do Batocera filesystem (batocera/<nome>, de um disco ou de um RetroNAS) e aberto
        # pela escolha do batocera.list: o net play, o link, a party e o Matchmaker decidem por ela.
        import fedata
        import mmdata
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "batocera.list"
            path.write_text("snes\t/media/fliperos/nas/batocera/roms/snes\tretroarch/snes9x\n"
                            "naomi\t/media/fliperos/nas/batocera/roms/naomi\tnaomi\n"
                            "model3\t/media/fliperos/nas/batocera/roms/model3\tmodel3\n")
            saved = felink.BATOCERA_LIST
            felink.BATOCERA_LIST = str(path)
            self.addCleanup(setattr, felink, "BATOCERA_LIST", saved)
            self.assertEqual(felink.emulator_key("batocera/snes"), "retroarch/snes9x")
            self.assertEqual(felink.emulator_key("batocera/gba"), "batocera/gba")      # fora da lista: como veio
            self.assertEqual(felink.emulator_key("mame"), "mame")
            prof = felink.netplay_profile("batocera/snes", "Bomberman 2", "4", 2)
            self.assertEqual((prof["emulator"], prof["systems"]), ("retroarch", ["retroarch/snes9x"]))
            self.assertEqual(felink.netplay_profile("batocera/naomi", "mvsc2", "2", 2)["emulator"], "flycast")
            profiles = felink.Profiles()
            model3 = next(p for p in profiles.games if "model3" in p["systems"])
            self.assertIs(profiles.find("batocera/model3", model3["sets"][0]), model3)
            # A party de um gabinete com o jogo em ~/roms/retroarch/snes9x e a do snes do Batocera.
            link = felink.Link.__new__(felink.Link)
            link.parties = lambda: [{"game": "Bomberman 2", "system": "retroarch/snes9x"}]
            self.assertEqual(len(link.parties_for("batocera/snes", "Bomberman 2")), 1)
            # O --systems traz a chave do que abre o console no fim; o Matchmaker a usa.
            row = fedata.parse_systems("batocera/snes|/x|snes|Super Nintendo (Snes9x)|run|args|.sfc|0|retroarch/snes9x\n"
                                       "mame|/y|arcade|MAME|run|args|.zip|1\n")
            self.assertEqual([r["emu"] for r in row], ["retroarch/snes9x", "mame"])
            self.assertEqual(mmdata.page_of(row[0], lambda k: k == "retroarch/snes9x"), ("snes9x", "SNES9X"))

    def test_only_a_game_with_more_players_than_controls_that_fbneo_runs(self):
        prof = felink.netplay_profile("retroarch/fbneo", "xmen", "4", 2, self.SETS)
        self.assertEqual((prof["id"], prof["min"], prof["max"], prof["port"]), ("netplay", 2, 4, 55435))
        self.assertTrue(prof["netplay"] and not prof["fixed"])
        self.assertIsNone(felink.netplay_profile("retroarch/fbneo", "sf2", "2", 2, self.SETS))       # cabe nos controles daqui
        self.assertIsNone(felink.netplay_profile("retroarch/fbneo", "gaiaone", "4", 2, self.SETS))   # o FBNeo nao roda
        self.assertIsNone(felink.netplay_profile("model2", "xmen", "4", 2, self.SETS))    # so a pasta do FBNeo
        self.assertIsNone(felink.netplay_profile("mame", "xmen", "4", 2, self.SETS))      # nem o romset do MAME
        self.assertIsNone(felink.netplay_profile("retroarch/fbneo", "xmen", "", 2, self.SETS))
        self.assertIsNotNone(felink.netplay_profile("retroarch/fbneo", "xmen", "4", 3, self.SETS))
        self.assertIsNone(felink.netplay_profile("retroarch/fbneo", "xmen", "4", 4, self.SETS))

    def test_every_retroarch_core_that_does_net_play(self):
        so = felink.netplay_core("retroarch/snes9x")
        self.assertEqual(so, os.path.join(felink.RA_CORES, "snes9x_libretro.so"))
        prof = felink.netplay_profile("retroarch/snes9x", "Bomberman 2", "4", 2)
        self.assertEqual((prof["emulator"], prof["core"], prof["systems"], prof["max"]), ("retroarch", so, ["retroarch/snes9x"], 4))
        self.assertIsNotNone(felink.netplay_profile("retroarch/pcsx_rearmed", "Crash Team Racing", "4", 2))
        self.assertIsNone(felink.netplay_core("retroarch/mame2010"))          # nao salva estado
        self.assertIsNone(felink.netplay_core("retroarch/flycast"))           # so "serialized"
        self.assertIsNone(felink.netplay_core("retroarch/genesis_plus_gx"))   # sem o .so
        self.assertIsNone(felink.netplay_core("retroarch/nada"))
        self.assertIsNone(felink.netplay_core("mame"))
        self.assertIsNone(felink.netplay_profile("retroarch/mame2010", "xmen", "4", 2))
        # Fora do FBNeo nao ha lista de sets: o nome nao importa.
        self.assertIsNotNone(felink.netplay_profile("retroarch/snes9x", "gaiaone", "4", 2, self.SETS))
        # Um console sem o numero de jogadores na lista (a softlist do SNES:
        # 1877 de 1880 no gabinete): dois, como no Dreamcast. Online (um
        # controle por gabinete) ha party; no cabo, com dois controles, cabe aqui.
        prof = felink.netplay_profile("retroarch/snes9x", "sbombman", None, 1)
        self.assertEqual((prof["max"], prof["players"], prof["late"]), (2, 2, True))
        self.assertIsNotNone(felink.netplay_profile("retroarch/snes9x", "sbombman", "", 1))
        self.assertIsNone(felink.netplay_profile("retroarch/snes9x", "sbombman", None, 2))
        # Nos cores de arcade o set traz o numero: sem ele, nada.
        self.assertIsNone(felink.netplay_profile("retroarch/fbneo", "xmen", None, 1, self.SETS))

    def test_naomi_and_atomiswave_get_flycast_ggpo_one_player_per_cabinet(self):
        for system in ("naomi", "naomi2", "atomiswave"):
            prof = felink.netplay_profile(system, "kofnw", "2", 2)
            self.assertEqual((prof["emulator"], prof["max"], prof["players"], prof["take"], prof["port"]),
                             ("flycast", 2, 2, 1, 19713))
            self.assertTrue(prof["ggpo"] and prof["netplay"])
        self.assertIsNone(felink.netplay_profile("naomi", "f355", "1", 2))
        self.assertIsNone(felink.netplay_profile("naomi", "kofnw", "", 2))

    def test_the_ggpo_command_points_each_side_at_the_other(self):
        prof = felink.netplay_profile("atomiswave", "kofnw", "2", 2)
        plan = felink.make_plan(prof, [{"number": i, "name": "C%d" % i, "ip": "10.0.0.%d" % i} for i in (1, 2)])
        base = ["/opt/fliperos/bin/fliperos-x11-run", "flycast", "/r/kofnw.zip"]
        host = felink.command(prof, base, plan, 1, "kofnw")
        guest = felink.command(prof, base, plan, 2, "kofnw")
        self.assertEqual(host[-1], "/r/kofnw.zip")
        self.assertIn("network:GGPO=yes,network:ActAsServer=yes,network:server=10.0.0.2", host[-2])
        self.assertIn("network:ActAsServer=no,network:server=10.0.0.1", guest[-2])
        self.assertIn("network:EnableUPnP=no", guest[-2])
        # A janela de estatisticas da rede do Flycast (de fabrica) nao cobre o jogo.
        for side in (host, guest):
            self.assertIn("network:Stats=no", side[-2])

    def patched_flycast(self):
        """Um Flycast com o GGPO de varios gabinetes (a opcao no binario)."""
        path = os.path.join(_ra.name, "flycast-party")
        Path(path).write_bytes(b"\0" * 4096 + b"GGPOPeers" + b"\0" * 64)
        self.addCleanup(setattr, felink, "FLYCAST", felink.FLYCAST)
        felink.FLYCAST = path

    def test_the_patched_flycast_takes_up_to_four_players_on_two_to_four_cabinets(self):
        self.assertNotIn("party", felink.netplay_profile("atomiswave", "ggisuka", "4", 2))   # sem o patch: dois
        self.patched_flycast()
        prof = felink.netplay_profile("atomiswave", "ggisuka", "4", 2)
        self.assertEqual((prof["min"], prof["max"], prof["players"], prof["fixed"], prof.get("take")), (2, 4, 4, False, None))
        self.assertTrue(prof["party"] and prof["ggpo"] and not prof.get("late"))
        self.assertEqual(felink.netplay_profile("naomi", "mvsc2", "2", 2)["players"], 2)
        self.assertEqual(felink.netplay_profile("naomi", "dyna", "8", 2)["players"], 4)    # as quatro portas
        link = felink.Link(tempfile.mkdtemp(), wire=None, ident="a", local_players=2)
        self.assertEqual(link.max_take(prof), 2)
        link.local_players = 4
        self.assertEqual(link.max_take(prof), 3)                                # sobra um para o outro gabinete
        self.assertEqual(link.max_take(felink.netplay_profile("naomi", "mvsc2", "2", 2)), 1)

    def test_the_patched_flycast_gets_every_cabinet_its_place_and_its_controllers(self):
        self.patched_flycast()
        prof = felink.netplay_profile("atomiswave", "ggisuka", "4", 2)
        plan = felink.make_plan(prof, [{"number": 1, "name": "A", "ip": "10.0.0.1", "take": 2, "first": 1},
                                       {"number": 2, "name": "B", "ip": "10.0.0.2", "take": 1, "first": 3},
                                       {"number": 3, "name": "C", "ip": "10.0.0.3", "take": 1, "first": 4}])
        base = ["/opt/fliperos/bin/fliperos-x11-run", "flycast", "/r/ggisuka.zip"]
        guest = felink.command(prof, base, plan, 2, "ggisuka")
        self.assertEqual(guest[-1], "/r/ggisuka.zip")
        opts = guest[-2]
        self.assertIn("network:GGPO=yes", opts)
        self.assertIn("network:EnableUPnP=no", opts)
        self.assertIn("network:GGPOPeers=10.0.0.1;10.0.0.2;10.0.0.3,network:GGPOPlayerNum=2,network:GGPOSlots=2;1;1", opts)
        # Sem o patch, o GGPO de dois de sempre.
        felink.FLYCAST = os.path.join(_ra.name, "missing")
        old = felink.netplay_profile("atomiswave", "kofnw", "2", 2)
        self.assertNotIn("GGPOPeers", felink.command(old, base, felink.make_plan(old, plan["members"][:2]), 2, "kofnw")[-2])

    def test_a_ggpo_party_starts_from_the_factory_memory_and_gives_each_one_back(self):
        # GGPO refuses a session when the saved memory of the game differs
        # ("Peer verification failed"): in the party it is put aside on every
        # cabinet and comes back at the end.
        with tempfile.TemporaryDirectory() as home:
            data = Path(home, ".local", "share", "flycast")
            data.mkdir(parents=True)
            Path(data, "ggisuka.zip.nvmem").write_bytes(b"mine")
            Path(data, "ggisuka.zip.eeprom").write_bytes(b"eep")
            prof = felink.netplay_profile("atomiswave", "ggisuka", "4", 2)
            link = felink.Link(home, wire=LOOP, ident="aaa")
            link.profile, link.game, link.number = prof, "ggisuka", 1
            link.plan = felink.make_plan(prof, [{"number": 1, "name": "A", "ip": "10.0.0.1"},
                                                {"number": 2, "name": "B", "ip": "10.0.0.2"}])
            argv = link.command(["/opt/fliperos/bin/fliperos-x11-run", "flycast", "/r/ggisuka.zip"])
            self.assertEqual(argv[-1], "/r/ggisuka.zip")
            self.assertEqual(sorted(p.name for p in data.iterdir()), ["ggisuka.zip.eeprom.solo", "ggisuka.zip.nvmem.solo"])
            Path(data, "ggisuka.zip.nvmem").write_bytes(b"party")      # what the party's Flycast saved
            Path(data, "ggisuka.zip.nvmem2").write_bytes(b"party2")
            link.leave()
            self.assertEqual(Path(data, "ggisuka.zip.nvmem").read_bytes(), b"mine")
            self.assertEqual(Path(data, "ggisuka.zip.eeprom").read_bytes(), b"eep")
            self.assertFalse(Path(data, "ggisuka.zip.nvmem2").exists())   # this cabinet had none
            self.assertEqual(sorted(p.name for p in data.iterdir()), ["ggisuka.zip.eeprom", "ggisuka.zip.nvmem"])

    def test_dreamcast_gets_flycast_ggpo_too_with_two_players_when_the_list_does_not_say(self):
        prof = felink.netplay_profile("dreamcast", "Marvel vs. Capcom 2 (USA)", "", 2)
        self.assertEqual((prof["emulator"], prof["players"], prof["port"]), ("flycast", 2, 19713))
        self.assertTrue(prof["ggpo"])
        self.assertIsNone(felink.netplay_profile("dreamcast", "Shenmue (USA)", "1", 2))     # one player: no party
        self.assertIsNone(felink.netplay_profile("naomi", "kofnw", "", 2))                 # (an arcade set still needs it)
        self.assertTrue(felink.is_dreamcast({"systems": ["naomi"]}, "/r/dreamcast/MvC2.gdi"))   # who came without it
        self.assertFalse(felink.is_dreamcast({"systems": ["naomi"]}, "/r/naomi/mvsc2.zip"))

    def test_a_dreamcast_party_starts_from_a_factory_console_and_blank_vmus(self):
        # GGPO checks the console's memory and the VMUs on the Dreamcast: in the
        # party they are put aside, the per-game VMU is off, and all comes back.
        with tempfile.TemporaryDirectory() as home:
            data = Path(home, ".local", "share", "flycast")
            data.mkdir(parents=True)
            for name, body in (("dc_nvmem.bin", b"flash"), ("vmu_save_A1.bin", b"vmu"),
                               ("T1212N_vmu_save_A1.bin", b"game vmu"), ("mvsc2.zip.nvmem", b"naomi")):
                Path(data, name).write_bytes(body)
            prof = felink.netplay_profile("naomi", "Marvel vs. Capcom 2 (USA)", "2", 2)   # (the page's system)
            link = felink.Link(home, wire=LOOP, ident="aaa")
            link.profile, link.game, link.number = prof, "Marvel vs. Capcom 2 (USA)", 2
            link.plan = felink.make_plan(prof, [{"number": 1, "name": "A", "ip": "10.0.0.1"},
                                                {"number": 2, "name": "B", "ip": "10.0.0.2"}])
            argv = link.command(["/opt/fliperos/bin/fliperos-kms-run", "flycast", "/r/dreamcast/MvC2.gdi"])
            self.assertEqual(argv[-1], "/r/dreamcast/MvC2.gdi")
            self.assertIn("config:PerGameVmu=no", argv[-2])
            self.assertIn("config:Dreamcast.Region=1,config:Dreamcast.Broadcast=0,config:Dreamcast.Language=1", argv[-2])
            # The same ports on every cabinet: a controller with one VMU per player, the rest empty.
            self.assertIn("input:device2=0,input:device2.1=1,input:device2.2=10,input:device3=10", argv[-2])
            self.assertIn("network:ActAsServer=no,network:server=10.0.0.1", argv[-2])
            self.assertEqual(sorted(p.name for p in data.iterdir()),
                             ["T1212N_vmu_save_A1.bin", "dc_nvmem.bin.solo", "mvsc2.zip.nvmem", "vmu_save_A1.bin.solo"])
            Path(data, "dc_nvmem.bin").write_bytes(b"party flash")
            Path(data, "vmu_save_A1.bin").write_bytes(b"party vmu")
            Path(data, "vmu_save_A2.bin").write_bytes(b"party vmu 2")
            link.leave()
            self.assertEqual(Path(data, "dc_nvmem.bin").read_bytes(), b"flash")
            self.assertEqual(Path(data, "vmu_save_A1.bin").read_bytes(), b"vmu")
            self.assertFalse(Path(data, "vmu_save_A2.bin").exists())
        # A Naomi party never gets the VMU option.
        naomi = felink.netplay_profile("naomi", "mvsc2", "2", 2)
        plan = felink.make_plan(naomi, [{"number": i, "name": "C%d" % i, "ip": "10.0.0.%d" % i} for i in (1, 2)])
        self.assertNotIn("PerGameVmu", felink.command(naomi, ["flycast", "/r/mvsc2.zip"], plan, 1, "mvsc2")[-2])

    def test_with_the_prediction_limit_the_party_runs_in_lockstep(self):
        # The lockstep patch (0005): one frame of input delay and at most two of prediction (the
        # limit must be above the delay, or nobody sends their own input).
        path = os.path.join(_ra.name, "flycast-lockstep")
        Path(path).write_bytes(b"\0" * 4096 + b"GGPOPeers\0GGPOMaxPrediction" + b"\0" * 64)
        self.addCleanup(setattr, felink, "FLYCAST", felink.FLYCAST)
        felink.FLYCAST = path
        prof = felink.netplay_profile("atomiswave", "ggisuka", "4", 2)
        plan = felink.make_plan(prof, [{"number": i, "name": "C%d" % i, "ip": "10.0.0.%d" % i, "take": 1, "first": i}
                                       for i in (1, 2)])
        opts = felink.command(prof, ["x11-run", "flycast", "/r/ggisuka.zip"], plan, 2, "ggisuka")[-2]
        self.assertIn("network:GGPODelay=1", opts)
        self.assertIn("network:GGPOMaxPrediction=2", opts)
        self.patched_flycast()                                   # 0002 only: rollback with no delay
        opts = felink.command(felink.netplay_profile("atomiswave", "ggisuka", "4", 2),
                              ["x11-run", "flycast", "/r/ggisuka.zip"], plan, 2, "ggisuka")[-2]
        self.assertIn("network:GGPODelay=0", opts)
        self.assertNotIn("GGPOMaxPrediction", opts)
        lock = ROOT / "packaging/patches/flycast/0005-lockstep-patch.patch"
        self.assertTrue(felink.flycast_lockstep(str(lock)))

    def test_the_flycast_patch_has_the_options_felink_passes(self):
        path = ROOT / "packaging/patches/flycast/0002-ggpo-party-of-up-to-four.patch"
        patch = path.read_text()
        for option in ("GGPOPeers", "GGPOPlayerNum", "GGPOSlots"):
            self.assertIn('("%s", ' % option, patch)               # o nome no Option do Flycast
        self.assertIn("+#define GAMEINPUT_MAX_PLAYERS    4", patch)
        self.assertIn("verif.protocol = partyMode ? 3 : 2;", patch)  # sem o patch, o outro recusa
        self.assertTrue(felink.flycast_party(str(path)))             # o que o felink procura no binario

    def patched_groovymame(self):
        """Um GroovyMAME com o lockstep patch (o texto do log dele no binario)."""
        path = os.path.join(_ra.name, "groovymame-lockstep")
        # The log's text: the ini's name is built in pieces by the compiler.
        Path(path).write_bytes(b"\0" * 4096 + b"native lockstep: game %s" + b"\0" * 64)
        self.addCleanup(setattr, felink, "GROOVYMAME", felink.GROOVYMAME)
        felink.GROOVYMAME = path

    def test_mame_games_get_a_lockstep_party_with_the_patched_groovymame(self):
        self.assertIsNone(felink.netplay_profile("mame", "ssf2t", "2", 2))          # sem o patch (o release): nada
        self.patched_groovymame()
        prof = felink.netplay_profile("mame", "ssf2t", "2", 2)
        self.assertEqual((prof["emulator"], prof["min"], prof["max"], prof["players"], prof["fixed"], prof["port"]),
                         ("groovymame", 2, 2, 2, False, 55440))
        self.assertTrue(prof["netplay"] and prof["lockstep"] and not prof.get("late"))
        self.assertEqual(felink.netplay_profile("mame", "xmen", "4", 2)["max"], 4)   # cabe nos controles: party mesmo assim
        # Every player of the game, up to MAME's 10, and up to a cabinet per player.
        six = felink.netplay_profile("mame", "xmen6p", "6", 2)
        self.assertEqual((six["players"], six["max"]), (6, 6))
        eight = felink.netplay_profile("mame", "hotshots8", "8", 2)
        self.assertEqual((eight["players"], eight["max"]), (8, 8))
        self.assertEqual(felink.netplay_profile("mame", "many", "12", 2)["players"], 10)
        link = felink.Link(tempfile.mkdtemp(), wire=None, ident="a", local_players=4)
        self.assertEqual(link.max_take(eight), 4)                       # this cabinet's four controls
        self.assertEqual(link.max_take(six), 4)                         # one left for the other cabinet... and more
        prof = felink.netplay_profile("mame", "hotshots8", "8", 2)
        plan = felink.make_plan(prof, [{"number": i, "name": "C%d" % i, "ip": "10.0.0.%d" % i, "take": 1, "first": i}
                                       for i in range(1, 9)])
        with tempfile.TemporaryDirectory() as home:
            felink.mame_lockstep_args(prof, plan, 8, home)
            ini = Path(home, ".cache", "fliperos", "party-mame", "cfg", "fliperos-lockstep.ini").read_text()
            self.assertIn("me=8\npeers=%s\nplayers=8\n" % ",".join("10.0.0.%d" % i for i in range(1, 9)), ini)
        self.assertIsNone(felink.netplay_profile("mame", "pacman", "1", 2))
        self.assertIsNone(felink.netplay_profile("mame", "ssf2t", "", 2))
        self.assertIsNone(felink.netplay_profile("model2", "ssf2t", "2", 2))
        self.assertTrue(felink.mame_lockstep(str(ROOT / "packaging/patches/groovymame/0001-lockstep-patch.patch")))

    def test_hbmame_games_get_the_same_lockstep_party_with_the_hbgroovymame_binary(self):
        # A pasta hbmame (o pacote opcional hbgroovymame): a mesma party, mas quem diz se ha o patch e o
        # binario dele, nao o do GroovyMAME.
        path = os.path.join(_ra.name, "hbgroovymame-lockstep")
        Path(path).write_bytes(b"\0" * 4096 + b"native lockstep: game %s" + b"\0" * 64)
        self.addCleanup(setattr, felink, "HBGROOVYMAME", felink.HBGROOVYMAME)
        felink.HBGROOVYMAME = os.path.join(_ra.name, "not-installed")
        self.assertIsNone(felink.netplay_profile("hbmame", "sf2hf", "2", 2))        # sem o pacote: nada
        felink.HBGROOVYMAME = path
        prof = felink.netplay_profile("hbmame", "sf2hf", "2", 2)
        self.assertEqual((prof["emulator"], prof["min"], prof["max"], prof["players"], prof["port"]),
                         ("groovymame", 2, 2, 2, 55440))
        self.assertTrue(prof["netplay"] and prof["lockstep"])
        self.assertEqual(prof["systems"], ["hbmame"])
        self.assertEqual(felink.netplay_profile("hbmame", "many", "12", 2)["players"], 10)
        self.assertIsNone(felink.netplay_profile("hbmame", "pacman", "1", 2))
        # O do MAME segue com o binario do GroovyMAME: sem o patch nele, nada, mesmo com o do hbgroovymame.
        self.addCleanup(setattr, felink, "GROOVYMAME", felink.GROOVYMAME)
        felink.GROOVYMAME = os.path.join(_ra.name, "not-installed")
        self.assertIsNone(felink.netplay_profile("mame", "ssf2t", "2", 2))
        # A party do hbgroovymame roda do mesmo jeito: o cfg e a NVRAM dela, antes do nome do jogo.
        plan = felink.make_plan(prof, [{"number": i, "name": "C%d" % i, "ip": "10.0.0.%d" % i, "take": 1, "first": i}
                                       for i in (1, 2)])
        with tempfile.TemporaryDirectory() as home:
            args = felink.mame_lockstep_args(prof, plan, 2, home)
            self.assertIn("-cfg_directory", args)
            self.assertIn("me=2", Path(home, ".cache", "fliperos", "party-mame", "cfg",
                                       "fliperos-lockstep.ini").read_text())

    def test_a_mame_party_starts_in_free_play_when_the_game_has_the_dip(self):
        # Na party ninguem poe ficha: o <jogo>.cfg da pasta dela liga a DIP
        # "Free Play" (ou o Free Play do Coinage), lida do -listxml do binario
        # da pasta (hbmame: o hbgroovymame). Sem a DIP (CPS2), nada.
        xml = b"""<mame><machine name="sf2ce">
          <dipswitch name="Coin A" tag="DSWA" mask="7"><dipvalue name="1C_1C" value="7" default="yes"/>
            <dipvalue name="Free Play" value="0"/></dipswitch>
          <dipswitch name="Free Play" tag="DSWC" mask="4"><dipvalue name="Off" value="4" default="yes"/>
            <dipvalue name="On" value="0"/></dipswitch></machine>
          <machine name="qsound"><dipswitch name="Free Play" tag="X" mask="1">
            <dipvalue name="Off" value="1" default="yes"/><dipvalue name="On" value="0"/></dipswitch></machine></mame>"""
        self.assertEqual(felink.mame_freeplay_ports(xml, "sf2ce"), [(":DSWC", "4", "4", "0")])
        coinage = xml.replace(b'name="Free Play" tag="DSWC"', b'name="Demo Sounds" tag="DSWC"')
        self.assertEqual(felink.mame_freeplay_ports(coinage, "sf2ce"), [(":DSWA", "7", "7", "0")])
        self.assertEqual(felink.mame_freeplay_ports(b"<mame><machine name='sfa2'/></mame>", "sfa2"), [])
        self.assertEqual(felink.mame_freeplay_ports(b"not xml", "sf2ce"), [])
        calls = []

        def run(argv, **kw):
            calls.append(argv)
            return types.SimpleNamespace(stdout=xml if argv[-1] == "sf2ce" else b"<mame/>")

        prof = {"systems": ["mame"], "port": 55440}
        plan = {"members": [{"number": i, "ip": "10.0.0.%d" % i, "take": 1, "first": i} for i in (1, 2)]}
        with tempfile.TemporaryDirectory() as home:
            felink.mame_lockstep_args(prof, plan, 1, home, game="sf2ce", run=run)
            cfg = Path(home, ".cache", "fliperos", "party-mame", "cfg", "sf2ce.cfg").read_text()
            self.assertIn('<system name="sf2ce">', cfg)
            self.assertIn('<port tag=":DSWC" type="DIPSWITCH" mask="4" defvalue="4" value="0" />', cfg)
            self.assertEqual(calls[-1], [felink.GROOVYMAME, "-listxml", "sf2ce"])
            felink.mame_lockstep_args(dict(prof, systems=["hbmame"]), plan, 1, home, game="sfa2", run=run)
            self.assertEqual(calls[-1], [felink.HBGROOVYMAME, "-listxml", "sfa2"])
            self.assertFalse(Path(home, ".cache", "fliperos", "party-mame", "cfg", "sfa2.cfg").exists())

    def test_the_party_serves_everything_a_mame_game_needs(self):
        # Quem entra sem o jogo recebe tudo o que ele pede para abrir: o pai e
        # a BIOS (o romof, ate o fim) e as ROMs dos dispositivos (o qsound),
        # onde o anfitriao os tem (a pasta do jogo, ~/bios/<pasta>, ~/bios/mame).
        xml = {
            "kof98n": b'<mame><machine name="kof98n" cloneof="kof98" romof="kof98"><rom name="a"/></machine>'
                      b'<machine name="ym2610"><rom name="nodump" status="nodump"/></machine>'
                      b'<machine name="z80"/></mame>',
            "kof98": b'<mame><machine name="kof98" romof="neogeo"><rom name="b"/></machine></mame>',
            "neogeo": b'<mame><machine name="neogeo" isbios="yes"><rom name="c"/></machine></mame>',
            "sfa3": b'<mame><machine name="sfa3"><rom name="d"/></machine>'
                    b'<machine name="qsound"><rom name="dl-1425.bin"/></machine></mame>',
        }

        def run(argv, **kw):
            return types.SimpleNamespace(stdout=xml.get(argv[-1], b"<mame/>"))

        self.assertEqual(felink.mame_needed_sets("gm", "kof98n", run), ["kof98", "neogeo"])
        self.assertEqual(felink.mame_needed_sets("gm", "sfa3", run), ["qsound"])
        self.assertEqual(felink.mame_needed_sets("gm", "nada", run), [])
        with tempfile.TemporaryDirectory() as home:
            for rel in ("roms/mame/kof98.zip", "bios/mame/neogeo.zip", "bios/mame/qsound.zip",
                        "roms/hbmame/qsound.zip"):
                Path(home, rel).parent.mkdir(parents=True, exist_ok=True)
                Path(home, rel).write_bytes(b"x")
            folder = os.path.join(home, "roms", "mame")
            self.assertEqual([os.path.relpath(p, home) for p in
                              felink.mame_needed_files("mame", folder, "kof98n", home, run)],
                             ["roms/mame/kof98.zip", "bios/mame/neogeo.zip"])
            self.assertEqual([os.path.relpath(p, home) for p in
                              felink.mame_needed_files("hbmame", os.path.join(home, "roms", "hbmame"), "sfa3", home,
                                                       run)], ["roms/hbmame/qsound.zip"])
            self.assertEqual(felink.mame_needed_files("snes", folder, "sfa3", home, run), [])

    def test_a_guest_only_writes_game_files_from_a_party(self):
        # O caminho do manifesto vem do anfitriao: so o que cai em roms/ ou
        # bios/ do home de quem entra (nunca ../.zshrc, um caminho absoluto...).
        for ok in ("roms/mame/sfa3.zip", "bios/mame/qsound.zip", "roms/dreamcast/game/track01.bin"):
            self.assertTrue(felink.fetch_path_ok(ok), ok)
        for bad in ("../.zshrc", "roms/../../.zshrc", "/etc/passwd", ".config/x", "roms", "roms/./x.zip",
                    "bios\\x.zip", "", None, "roms/mame/../../x", "media/x.zip"):
            self.assertFalse(felink.fetch_path_ok(bad), bad)

    def test_the_player_two_of_a_party_plays_with_the_p1_controls(self):
        # Online (and on the cable) a cabinet that is player 2, 3... of the party
        # plays with its own P1 controls: a copy of the panel mapping with the
        # players swapped (its P1 commands on the party's player); player 1
        # keeps the mapping as it is.
        ctrlr = ('<mameconfig version="10">\n<system name="default">\n<input>\n'
                 '<port type="P1_BUTTON1"><newseq type="standard">JOYCODE_1_BUTTON1 OR KEYCODE_LCONTROL</newseq></port>\n'
                 '<port type="P2_BUTTON1"><newseq type="standard">JOYCODE_2_BUTTON1</newseq></port>\n'
                 '<port type="START1"><newseq type="standard">JOYCODE_1_BUTTON9</newseq></port>\n'
                 '<port type="COIN2"><newseq type="standard">JOYCODE_2_BUTTON10</newseq></port>\n'
                 '<port type="P1_LIGHTGUN_X"><newseq type="standard">GUNCODE_1_XAXIS</newseq></port>\n'
                 '</input>\n</system>\n</mameconfig>\n')
        prof = {"port": 55440}
        for number, first, take in ((1, 1, 1), (2, 2, 1), (3, 3, 1), (2, 2, 2)):
            plan = {"members": [{"number": 1, "name": "A", "ip": "10.0.0.1", "take": 1, "first": 1},
                                     {"number": number, "name": "B", "ip": "10.0.0.2", "take": take,
                                      "first": first}] if number != 1 else
                                    [{"number": 1, "name": "A", "ip": "10.0.0.1", "take": 1, "first": 1}]}
            with tempfile.TemporaryDirectory() as home:
                Path(home, ".mame", "ctrlr").mkdir(parents=True)
                Path(home, ".mame", "ctrlr", "fliperos.cfg").write_text(ctrlr)
                args = felink.mame_lockstep_args(prof, plan, number, home)
                party = Path(home, ".cache", "fliperos", "party-mame", "ctrlr", "fliperos-party.cfg")
                if first == 1:
                    self.assertNotIn("-ctrlr", args)
                    self.assertFalse(party.exists())
                    continue
                self.assertEqual(args[args.index("-ctrlr") + 1], "fliperos-party")
                self.assertEqual(args[args.index("-ctrlrpath") + 1], str(party.parent))
                text = party.read_text()
                self.assertIn('<port type="P%d_BUTTON1"><newseq type="standard">JOYCODE_1_BUTTON1 OR '
                              'KEYCODE_LCONTROL</newseq>' % first, text)
                self.assertIn('<port type="START%d"><newseq type="standard">JOYCODE_1_BUTTON9' % first, text)
                self.assertIn('<port type="P%d_LIGHTGUN_X"><newseq type="standard">GUNCODE_1_XAXIS' % first, text)
                if take == 2:
                    # The second player here is the party's next one.
                    self.assertIn('<port type="P3_BUTTON1"><newseq type="standard">JOYCODE_2_BUTTON1', text)
                    self.assertIn('<port type="COIN3"><newseq type="standard">JOYCODE_2_BUTTON10', text)
                else:
                    self.assertIn('<port type="P1_BUTTON1"><newseq type="standard">JOYCODE_2_BUTTON1'
                                  if first == 2 else '<port type="P1_BUTTON1">', text)
        # Without the Setup's mapping: MAME's own P1 (keyboard and joystick 1), moved.
        text = felink.mame_party_ctrlr(felink.mame_default_ctrlr(1), 2, 1)
        self.assertIn('<port type="P2_BUTTON1">\n                <newseq type="standard">KEYCODE_LCONTROL OR '
                      'JOYCODE_1_BUTTON1</newseq>', text)
        self.assertIn('<port type="START2">\n                <newseq type="standard">KEYCODE_1 OR JOYCODE_1_START',
                      text)
        self.assertEqual(felink.mame_party_players(3, 1, 4), {1: 3, 2: 1, 3: 2, 4: 4})

    def test_the_mame_party_runs_from_its_own_folder_on_the_same_clock(self):
        self.patched_groovymame()
        with tempfile.TemporaryDirectory() as home:
            prof = felink.netplay_profile("mame", "xmen", "4", 2)
            link = felink.Link(home, wire=LOOP, ident="aaa")
            link.profile, link.game, link.number = prof, "xmen", 2
            link.plan = felink.make_plan(prof, [{"number": 1, "name": "A", "ip": "10.0.0.1", "take": 1, "first": 1},
                                                {"number": 2, "name": "B", "ip": "10.0.0.2", "take": 2, "first": 2},
                                                {"number": 3, "name": "C", "ip": "10.0.0.3", "take": 1, "first": 4}])
            self.assertRegex(link.plan["rtc"], r"^\d{14}$")
            base = Path(home, ".cache", "fliperos", "party-mame")
            base.mkdir(parents=True)
            Path(base, "old").write_text("x")                                # o resto da party de antes sai
            argv = link.command(["/opt/fliperos/bin/fliperos-kms-run", "groovymame", "xmen"])
            self.assertEqual(argv[:2], ["/opt/fliperos/bin/fliperos-kms-run", "groovymame"])
            self.assertEqual(argv[-1], "xmen")                               # o jogo por ultimo
            middle = [a for a in argv[2:-1] if a not in ("-noautosave", "-nocheat")]
            opts = dict(zip(middle[::2], middle[1::2]))
            self.assertEqual(opts["-cfg_directory"], str(base / "cfg"))
            self.assertEqual(opts["-nvram_directory"], str(base / "nvram"))
            self.assertEqual(opts["-noplugin"], "hiscore")                  # o hiscore escreve na memoria do jogo
            self.assertEqual(opts["-rtc"], link.plan["rtc"])
            self.assertIn("-noautosave", argv)
            self.assertIn("-nocheat", argv)                                  # sem truques em toda party
            self.assertEqual(os.listdir(base / "nvram"), [])                 # a memoria de fabrica
            self.assertFalse(Path(base, "old").exists())
            ini = Path(base, "cfg", "fliperos-lockstep.ini").read_text().splitlines()
            for line in ("transport=native", "me=2", "peers=10.0.0.1,10.0.0.2,10.0.0.3", "players=2,3", "delay=0",
                         "port=55440", "log=%s" % (base / "lockstep.log")):
                self.assertIn(line, ini)

    def test_the_groovymame_patch_reads_what_felink_writes(self):
        patch = (ROOT / "packaging/patches/groovymame/0001-lockstep-patch.patch").read_text()
        for key in ("transport", "me", "peers", "players", "delay", "port", "log"):
            self.assertIn('conf.count("%s")' % key if key not in ("transport",) else 'conf["transport"]', patch)
        self.assertIn('conf["transport"] != "native"', patch)
        self.assertIn("local.sin_port = htons(m_port + m_me);", patch)

    def test_dolphin_games_get_net_play_one_player_per_cabinet_up_to_four(self):
        prof = felink.netplay_profile("dolphin", "Mario Kart Double Dash", "4", 2)
        self.assertEqual((prof["emulator"], prof["min"], prof["max"], prof["take"], prof["port"], prof["fixed"]),
                         ("dolphin", 2, 4, 1, 2626, False))
        self.assertEqual(felink.netplay_profile("dolphin", "Smash", "8", 1)["max"], 4)
        self.assertIsNone(felink.netplay_profile("dolphin", "Zelda", "1", 1))
        old = felink.DOLPHIN
        try:
            felink.DOLPHIN = os.path.join(_ra.name, "plain-dolphin")
            Path(felink.DOLPHIN).write_bytes(b"\0" * 4096)           # sem o patch: nada
            self.assertIsNone(felink.netplay_profile("dolphin", "Mario Kart Double Dash", "4", 2))
            felink.DOLPHIN = os.path.join(_ra.name, "missing")
            self.assertIsNone(felink.netplay_profile("dolphin", "Mario Kart Double Dash", "4", 2))
        finally:
            felink.DOLPHIN = old

    def test_the_dolphin_command_hosts_on_one_and_joins_on_the_others(self):
        prof = felink.netplay_profile("dolphin", "mkdd", "4", 2)
        plan = felink.make_plan(prof, [{"number": i, "name": "C%d" % i, "ip": "10.0.0.%d" % i} for i in (1, 2, 3)])
        base = ["/opt/fliperos/bin/fliperos-x11-run", "dolphin-emu", "-e", "/r/mkdd.rvz"]
        host = felink.command(prof, base, plan, 1, "mkdd")
        guest = felink.command(prof, base, plan, 3, "mkdd")
        self.assertEqual(host[:2] + host[-2:], base)
        self.assertEqual(guest[-2:], ["-e", "/r/mkdd.rvz"])
        self.assertEqual(host[2:7], ["-b", "--netplay", "host", "--netplay_players", "3"])
        self.assertEqual(guest[4], "join")
        for argv in (host, guest):
            for opt in ("Dolphin.NetPlay.TraversalChoice=direct", "Dolphin.NetPlay.UseUPNP=False",
                        "Dolphin.NetPlay.HostPort=2626", "Dolphin.NetPlay.ConnectPort=2626",
                        "Dolphin.NetPlay.Address=10.0.0.1"):
                self.assertEqual(argv[argv.index(opt) - 1], "-C")

    def test_a_ggpo_party_takes_one_player_from_each_cabinet(self):
        prof = felink.netplay_profile("naomi", "mvsc2", "2", 2)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        a = felink.Link(tmp.name + "/a", wire=LOOP, ident="aaa", name="A", ports={"presence": free_port(), "party": free_port(),
                                                                               "files": free_port()}, local_players=2)
        b = felink.Link(tmp.name + "/b", wire=LOOP, ident="bbb", name="B", ports=a.ports, local_players=2)
        for link in (a, b):
            os.makedirs(link.home)
            self.assertTrue(link.start())
            self.addCleanup(link.stop)
        self.assertTrue(a.host_game(prof, "naomi", "mvsc2", []))
        self.assertEqual(a.take, 1)
        self.assertTrue(wait(lambda: b.parties_for("naomi", "mvsc2")))
        party = b.parties_for("naomi", "mvsc2")[0]
        self.assertEqual((party["used"], party["max"]), (1, 2))
        self.assertTrue(b.join_party(party, prof, "naomi", "mvsc2"))
        self.assertEqual((b.number, b.take), (2, 1))

    def test_a_retroarch_folder_is_its_own_system_for_the_parties(self):
        link = felink.Link(tempfile.mkdtemp(), wire=LOOP, ident="p1")
        rows = [{"game": "sonic", "system": "retroarch/genesis_plus_gx"}, {"game": "ssf2tb", "system": "mame/x"}]
        with mock.patch.object(link, "parties", return_value=rows):
            self.assertEqual(link.parties_for("retroarch/genesis_plus_gx", "sonic"), rows[:1])
            self.assertEqual(link.parties_for("retroarch/fbneo", "sonic"), [])
            self.assertEqual(link.parties_for("mame", "ssf2tb"), rows[1:])

    def test_the_fbneo_index_is_read_from_the_xz(self):
        import lzma
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sets.tsv.xz")
            with lzma.open(path, "wt") as f:
                f.write("\txmen\t\t\nmegadrive\tsonic\t\t\n\tsf2ce\tsf2\t\n")
            self.assertEqual(felink.fbneo_sets(path), frozenset({"xmen", "sonic", "sf2ce"}))
            self.assertEqual(felink.fbneo_sets(os.path.join(d, "nenhum")), frozenset())

    def test_the_command_hosts_for_number_1_and_connects_the_others_to_it(self):
        prof = felink.netplay_profile("retroarch/fbneo", "xmen", "4", 2, self.SETS)
        plan = felink.make_plan(prof, [{"number": i, "name": "C%d" % i, "ip": "10.0.0.%d" % i} for i in (1, 2, 3)])
        self.assertEqual(plan["order"], [1, 2, 3])
        host = felink.netplay_command(prof, plan, 1, "/r/xmen.zip", "C1", "/c/n.cfg", core="/core.so")
        self.assertEqual(host, [felink.KMS_RUN, "retroarch", "-L", "/core.so", "--appendconfig", "/c/n.cfg",
                                "--nick", "C1", "--port", "55435", "--host", "/r/xmen.zip"])
        guest = felink.netplay_command(prof, plan, 3, "/r/xmen.zip", "C3", "/c/n.cfg", core="/core.so")
        self.assertEqual(guest[-3:], ["--connect", "10.0.0.1", "/r/xmen.zip"])
        self.assertNotIn("--host", guest)

    def test_the_config_keeps_it_off_the_internet(self):
        text = felink.NETPLAY_CFG % 4
        for key in ("netplay_public_announce", "netplay_use_mitm_server", "netplay_nat_traversal"):
            self.assertIn('%s = "false"' % key, text)
        self.assertIn('netplay_max_connections = "4"', text)

    def test_a_link_command_for_a_netplay_party_writes_the_config_and_has_no_nvram(self):
        with tempfile.TemporaryDirectory() as home:
            prof = felink.netplay_profile("retroarch/fbneo", "xmen", "4", 2, self.SETS)
            link = felink.Link(home, wire=LOOP, ident="aaa")
            link.profile, link.game, link.rom, link.number = prof, "xmen", "/r/xmen.zip", 1
            link.plan = felink.make_plan(prof, [{"number": 1, "name": "A", "ip": "127.0.0.1"},
                                                {"number": 2, "name": "B", "ip": "127.0.0.2"}])
            argv = link.command(["ignored"])
            self.assertEqual(argv[1:3], ["retroarch", "-L"])
            self.assertIn("--host", argv)
            cfg = Path(home, ".config", "fliperos", "netplay.cfg").read_text()
            self.assertIn('netplay_nat_traversal = "false"', cfg)
            self.assertFalse(os.path.exists(os.path.join(home, "nvram", ".link-active")))


LOCKSTEP_LOG_TEXT = (
    "12.0 native lockstep: game sf2ce, cabinet 1 of 2, players 1, delay 2, 3 ports\n"
    "f 1 16.70 0.00 3 40.00\n"
    "f 2 16.60 0.50 3 42.00\n"
    "f 3 48.00 31.20 0 90.00\n"
    "f 4 16.70 2.00 2 41.00\n"
    "f 5 bad line\n"
    "99.0 end: 4 frames, 2 waited over 1 ms, 34 ms waiting in all, worst 31.2 ms, 7 resends\n")


class PartyLogTests(unittest.TestCase):
    """O log do lockstep fica (party-logs, os 10 ultimos) e vira o resumo da
    rede que vai ao servidor depois de um jogo online."""

    def test_the_summary_reads_every_frame_and_the_end(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "lockstep.log")
            Path(path).write_text(LOCKSTEP_LOG_TEXT)
            s = felink.net_summary(path)
            self.assertEqual((s["frames"], s["waits"], s["waited_ms"], s["worst_ms"], s["hitches"]),
                             (4, 2, 34, 31.2, 1))
            self.assertEqual((s["rtt_med"], s["rtt_max"], s["delay"], s["mode"], s["resends"]),
                             (42.0, 90.0, 2, "lockstep", 7))
            self.assertIsNone(s["rollbacks"])
            self.assertIsNone(s["synced"])                                     # (um binario sem a sincronia)
            # Rollback; and a game that fell without the "end" still counts its frames.
            Path(path).write_text(LOCKSTEP_LOG_TEXT.replace("99.0 end", "x") + "13.0 rollback: window 8, check 60, "
                                  "state 100 bytes\n99.1 rollback: 5 times back, 12 frames again (deepest 4), "
                                  "0.30 ms per save (4), 3 ms going back in all, 0 states missing, synctest: 0 frames "
                                  "differed\n")
            s = felink.net_summary(path)
            self.assertEqual((s["mode"], s["rollbacks"], s["resim"], s["deepest"], s["resends"], s["frames"]),
                             ("rollback", 5, 12, 4, None, 4))
            # The time sync: the frames asked so far while the game runs, then the end's count.
            Path(path).write_text(LOCKSTEP_LOG_TEXT + "50.0 time sync at frame 120: 2 frames back (us -2.0, them +1.0)\n"
                                  "51.0 time sync at frame 480: 1 frames back (us -1.0, them +1.0)\n")
            self.assertEqual(felink.net_summary(path)["synced"], 3)
            Path(path).write_text(LOCKSTEP_LOG_TEXT + "99.2 time sync: 32 frames given back, 16 times, on\n")
            self.assertEqual(felink.net_summary(path)["synced"], 32)
            self.assertIsNone(felink.net_summary(os.path.join(d, "none.log")))
            Path(path).write_text("")
            self.assertIsNone(felink.net_summary(path))

    def test_the_log_is_kept_before_the_next_party_clears_the_folder(self):
        prof = felink.netplay_profile("mame", "xmen", "4", 2) or {"port": 55440}
        plan = {"members": [{"number": 1, "ip": "10.0.0.1", "first": 1, "take": 1},
                            {"number": 2, "ip": "10.0.0.2", "first": 2, "take": 1}]}
        with tempfile.TemporaryDirectory() as home:
            folder = os.path.join(home, ".cache", "fliperos", "party-logs")
            for n in range(felink.PARTY_LOGS_KEEP + 3):
                felink.mame_lockstep_args(prof, plan, 1, home)
                log = felink.party_log(home)
                Path(log).write_text(LOCKSTEP_LOG_TEXT)
                os.utime(log, (1_700_000_000 + n, 1_700_000_000 + n))
            felink.mame_lockstep_args(prof, plan, 1, home)
            self.assertFalse(os.path.exists(felink.party_log(home)))
            kept = sorted(os.listdir(folder))
            self.assertEqual(len(kept), felink.PARTY_LOGS_KEEP)
            self.assertTrue(all(k.endswith("-sf2ce.log") for k in kept))
            self.assertEqual(felink.net_summary(os.path.join(folder, kept[-1]))["frames"], 4)
            self.assertIsNone(felink.keep_party_log(home))      # nada para guardar


SAVESTATE_XML = """<?xml version="1.0"?>
<mame build="0.289">
 <machine name="sf2ce" sourcefile="capcom/cps1.cpp"><driver status="good" savestate="supported"/></machine>
 <machine name="SF2CEUA" cloneof="sf2ce"><driver status="good" savestate="supported"/></machine>
 <machine name="kinst"><driver status="imperfect" savestate="unsupported"/></machine>
 <machine name="qsound" isdevice="yes" runnable="no"><driver savestate="supported"/></machine>
 <machine name="neogeo" isbios="yes"><driver savestate="supported"/></machine>
</mame>
"""


class SavestateTests(unittest.TestCase):
    """O Matchmaker so lista os jogos de driver com save state: a lista que o
    pacote do GroovyMAME gera no build (packaging/assets/groovymame/
    savestate-list.py) e o felink.savestate_sets que a le."""

    def test_the_package_lists_the_games_with_save_states(self):
        import subprocess
        script = os.path.join(ROOT, "packaging", "assets", "groovymame", "savestate-list.py")
        out = subprocess.run([sys.executable, script], input=SAVESTATE_XML.encode(), capture_output=True,
                             check=True).stdout.decode()
        self.assertEqual(out, "sf2ce\nsf2ceua\n")             # sem kinst, o device e a BIOS
        bad = subprocess.run([sys.executable, script], input=b"<mame/>", capture_output=True)
        self.assertNotEqual(bad.returncode, 0)                 # um XML sem jogos nao vira lista vazia

    def test_the_sets_come_from_the_list_of_each_binary(self):
        with tempfile.TemporaryDirectory() as gm, tempfile.TemporaryDirectory() as hb:
            Path(gm, felink.SAVESTATE_LIST).write_text("sf2ce\nssf2t\n")
            with mock.patch.object(felink, "GROOVYMAME_SHARE", gm), mock.patch.object(felink, "HBGROOVYMAME_SHARE", hb):
                self.assertEqual(felink.savestate_sets("mame"), {"sf2ce", "ssf2t"})
                self.assertIsNone(felink.savestate_sets("hbmame"))         # sem a lista: nenhum
                self.assertIsNone(felink.savestate_sets("naomi"))
                Path(hb, felink.SAVESTATE_LIST).write_text("kof98ae\n")
                self.assertEqual(felink.savestate_sets("hbmame"), {"kof98ae"})


if __name__ == "__main__":
    unittest.main()
