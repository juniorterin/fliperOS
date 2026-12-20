#!/usr/bin/env python3
"""O jogo que nao abriu (fliperos-setup/gui/fefail.py): o log do emulador
desta partida vira a janela com o que aconteceu, o que tentar e o QR code do
log no painel web (feview.draw_gamefail, e no SDK dos temas)."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
GUI = ROOT / "fliperos-setup" / "gui"
sys.path.insert(0, str(GUI))

import fefail  # noqa: E402

KMS = ["/opt/fliperos/bin/fliperos-kms-run", "retroarch", "-L", "/x/snes9x_libretro.so", "/r/skyblazr.zip"]
RA_FAIL = """[INFO] [Core] Loading dynamic libretro core from: "/opt/fliperos/retroarch/cores/snes9x_libretro.so".
[INFO] [Content] Loading content file: "/home/fliperos/roms/retroarch/snes9x/skyblazr.zip".
[ERROR] [Content] Could not read content file: "/home/fliperos/roms/retroarch/snes9x/skyblazr.zip".
[INFO] [Core] Unloading core...
[INFO] [Core] No content, starting dummy core.
"""


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.logs = tempfile.mkdtemp()
        self.since = time.time() - 5

    def write(self, name, text):
        Path(self.logs, name + ".log").write_text(text)

    def check(self, argv=KMS, played=3, rc=0, stopped=False):
        return fefail.check(argv, self.since, played, rc, stopped, logs=self.logs)

    def test_the_log_of_each_launcher(self):
        self.assertEqual(fefail.log_name(KMS), "retroarch")
        self.assertEqual(fefail.log_name(["/opt/fliperos/bin/fliperos-x11-run", "--mode", "640x480@60",
                                          "--wine", "flycast", "game.zip"]), "flycast")
        self.assertEqual(fefail.log_name(["fliperos-x11-run", "--app", "custom_grupo_darkula", "wine", "x.exe"]),
                         "custom_grupo_darkula")
        self.assertIsNone(fefail.log_name(["/bin/sh", "x.sh"]))
        self.assertIsNone(fefail.log_name([]))

    def test_the_rom_that_retroarch_cannot_read(self):
        # O Skyblazer do romset de SNES do MAME (spal-lz-0.u1): o RetroArch
        # fica no core vazio, e a pessoa sai dele quando quer (vale a qualquer hora).
        self.write("retroarch", RA_FAIL)
        fail = self.check(played=90, stopped=True)
        self.assertEqual(fail["what"], "THE GAME FILE COULD NOT BE READ")
        self.assertEqual(fail["try"], ["ANOTHER VERSION OF THE GAME,", "OR ANOTHER ROM FILE"])
        self.assertIn("Could not read content file", fail["line"])
        self.assertEqual(fail["log"], "retroarch")

    def test_mame_missing_files(self):
        self.write("groovymame", "spal-lz-0.u1 NOT FOUND\nrequired files are missing, the machine cannot be run.\n")
        fail = self.check(["fliperos-kms-run", "groovymame", "sf2"], rc=2)
        self.assertEqual(fail["what"], "FILES OF THE GAME ARE MISSING")

    def test_a_quick_error_exit_without_a_known_reason(self):
        self.write("flycast", "starting\nE: something odd failed here\nbye\n")
        fail = self.check(["fliperos-x11-run", "flycast", "g.zip"], played=4, rc=1)
        self.assertEqual(fail["what"], fefail.GENERAL[0])
        self.assertEqual(fail["line"], "E: something odd failed here")

    def test_retroachievements_lines_are_not_the_emulator(self):
        # Um jogo que o RetroAchievements nao conhece (uma traducao, o Gran
        # Turismo 2 PTBR): "Unknown game" e do site, nao do core. A janela
        # aparecia toda vez que a pessoa fechava o jogo.
        self.write("retroarch", "[INFO] [RCHEEVOS] Could not open track\n"
                                "[INFO] [RCHEEVOS] Load failed (-29): Unknown game\n[INFO] bye\n")
        self.assertIsNone(self.check(played=600, rc=0, stopped=True))
        self.assertIsNone(self.check(played=2, rc=0))
        fail = self.check(played=2, rc=1)                         # um erro de verdade ainda aparece
        self.assertEqual(fail["what"], fefail.GENERAL[0])
        self.assertNotIn("RCHEEVOS", fail["line"])

    def test_retroachievements_lines_of_other_emulators(self):
        # O Dolphin (Tatsunoko vs. Capcom) e os outros marcam as linhas do
        # RetroAchievements do jeito deles; a janela aparecia ao fechar.
        for prog, log in (
                ("dolphin-emu", "Core/AchievementManager.cpp:79 I[RetroAchievements]: Load failed (-29): Unknown game\n"),
                ("pcsx2", "[Achievements] Load failed (-29): Unknown game\n"),
                ("duckstation", "Achievements: Unknown game, hash not found\n")):
            self.write(prog, log + "bye\n")
            self.assertIsNone(self.check(["fliperos-x11-run", prog, "g.iso"], played=120, rc=0), prog)
            self.assertIsNone(self.check(["fliperos-x11-run", prog, "g.iso"], played=600, rc=1, stopped=True), prog)

    def test_what_is_not_a_failure(self):
        self.write("retroarch", "[INFO] fine\n[INFO] bye\n")
        self.assertIsNone(self.check(rc=0))                       # fechou bem
        self.assertIsNone(self.check(played=300, rc=1))           # jogou e saiu com erro: nao e "nao abriu"
        self.assertIsNone(self.check(rc=-15, stopped=True))       # o atalho de sair fechou cedo
        self.write("retroarch", "Segmentation fault\n")
        self.assertIsNone(self.check(played=600, rc=139))         # o crash depois de jogar nao conta
        self.assertIsNotNone(self.check(played=2, rc=139))
        old = time.time() - 3600
        os.utime(Path(self.logs, "retroarch.log"), (old, old))
        self.assertIsNone(self.check(played=2, rc=139))           # o log e de outra partida
        self.assertIsNone(self.check(["/bin/sh", "x.sh"], rc=1))  # sem log conhecido

    def test_the_window_spec_folds_the_log_and_has_the_qr(self):
        self.write("retroarch", RA_FAIL + "x" * 200 + "\n")
        fail = self.check(played=90)
        with mock.patch.object(fefail, "address", lambda: "192.168.1.241"), \
                mock.patch.object(fefail, "qr_rows", lambda url: ["1010", "0101"] if url else []):
            spec = fefail.spec(fail, "Skyblazer (Europe)", logs=self.logs)
        self.assertEqual(spec["url"], "http://192.168.1.241:8081/#system/logs/retroarch")
        self.assertEqual(spec["qr"], ["1010", "0101"])
        self.assertEqual(spec["title"], "Skyblazer (Europe)")
        self.assertNotIn('"', spec["line"])                       # a fonte pequena nao tem aspas
        self.assertTrue(all(len(r) <= fefail.LOG_COLS for r in spec["tail"]))
        self.assertTrue(spec["tail"][-1].startswith("  x"))       # quebrada, nunca cortada
        self.assertEqual(sum(r.count("x") for r in spec["tail"]), 200 + RA_FAIL.count("x"))
        with mock.patch.object(fefail, "address", lambda: None):
            self.assertEqual(fefail.spec(fail, "", logs=self.logs)["qr"], [])    # sem rede: o LOG so aqui
        # O LOG abre na linha do erro (3 antes dela), nao no fim do log.
        self.assertTrue(spec["tail"][spec["at"]].startswith("[ERROR] [Content] Could not read"))
        self.assertEqual(fefail.log_top(spec, 2), spec["at"] - 3)
        self.assertEqual(fefail.log_top(dict(spec, at=None), 2), len(spec["tail"]) - 2)
        self.assertEqual(fefail.log_top(dict(spec, at=1), 2), 0)

    def test_qr_rows_from_qrencode_ascii(self):
        out = "##  ##\n  ##  \n"
        run = mock.Mock(return_value=mock.Mock(stdout=out))
        with mock.patch.object(fefail.subprocess, "run", run):
            self.assertEqual(fefail.qr_rows("http://x"), ["101", "010"])
        with mock.patch.object(fefail.subprocess, "run", side_effect=OSError):
            self.assertEqual(fefail.qr_rows("http://x"), [])


class WiringTests(unittest.TestCase):
    def test_both_frontends_and_the_panel(self):
        fe = (GUI / "fliperos-frontend").read_text()
        self.assertIn("fail = game_fail(argv, g, since, played, self.last_exit, self.fd)", fe)
        self.assertIn('self.last_exit = (proc.returncode, "kill" in state)', fe)
        self.assertIn('if o == "gamefail":', fe)
        ui = (GUI / "fliperos-ui").read_text()
        self.assertIn("self.fefront.game_fail(argv, g, since, played, self.launcher.last_exit, self.fedata)", ui)
        self.assertIn('"problem": self.take_problem(),', ui)
        sdk = (GUI / "sdk/fliperos.js").read_text()
        self.assertIn("await window.FliperOSMenu.gamefail(fliperos, { fail });", sdk)
        self.assertLess(sdk.index("readySent = true;"), sdk.index("gamefailShow().catch"))
        menu = (GUI / "sdk/menu/menu.js").read_text()
        self.assertIn('else if (o === "gamefail") V.draw_gamefail(m, s, now);', menu)
        self.assertIn('else if (o === "gamefail") gamefailAct(a);', menu)
        view = (GUI / "sdk/pixel/view.js").read_text()
        self.assertIn("Object.assign(V, { draw_gamefail, draw_qr, GAMEFAIL_ROWS });", view)
        web = (ROOT / "config/web/app.js").read_text() + (ROOT / "config/web/system.js").read_text()
        self.assertIn('if (a === "system" && s === "logs") logWanted =', web)
        self.assertIn("keep = logWanted || select.value", web)


@unittest.skipUnless(__import__("importlib").util.find_spec("pygame"), "pygame")
class DrawTests(unittest.TestCase):
    def test_both_pages_draw(self):
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        import pygame
        pygame.init()
        pygame.display.set_mode((320, 240))
        import feview
        fail = {"log": "retroarch", "line": "[ERROR] x", "what": "THE GAME FILE COULD NOT BE READ",
                "try": ["ANOTHER VERSION OF THE GAME,", "OR ANOTHER ROM FILE"], "title": "Skyblazer (Europe)",
                "url": "http://x", "qr": ["10" * 10] * 20, "tail": ["[ERROR] x"] + ["line %d" % i for i in range(30)]}
        fe = type("Fe", (), {})()
        for page, qr in ((None, fail["qr"]), (None, []), ("log", fail["qr"])):
            fe.ov = {"sel": 1, "fail": dict(fail, qr=qr), "page": page, "top": 3}
            ui = pygame.Surface((320, 240), pygame.SRCALPHA)
            feview.draw_gamefail(fe, ui, 1.0)
            self.assertNotEqual(ui.get_at((160, 120)).a, 0)
        self.assertEqual(feview.GAMEFAIL_ROWS, 17)


if __name__ == "__main__":
    unittest.main()
