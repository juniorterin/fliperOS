#!/usr/bin/env python3
"""A checagem online do frontend (fliperos-setup/gui/fenet.py): o SONAR ligando
confere a internet e o servidor como o Matchmaker ao abrir; sem eles, ou
passando do prazo, o aviso com TRY AGAIN e BACK. O mesmo aviso depois de um
download que falhou por falta de rede (o emulador, o core, o Wine, a chave da
Chihiro, as conquistas), e quando o SONAR perde a conexao nos menus. No
classico (feview.draw_netcheck) e nos temas em HTML (uma tela do FliperOS,
gui/uiflow.py, e o desenho do tema padrao em sdk/pixel/view.js)."""
import os
import re
import shutil
import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUI = ROOT / "fliperos-setup" / "gui"
sys.path.insert(0, str(GUI))

import fenet  # noqa: E402


class Pending:
    def result(self):
        return None


class Done:
    def __init__(self, r):
        self.r = r

    def result(self):
        return self.r


class CheckTests(unittest.TestCase):
    def test_the_results_of_the_check(self):
        for out in ("ok", "internet", "server"):
            self.assertEqual(fenet.Check(check=lambda o=out: o, wait=True).result(), out)
        # Uma resposta estranha, ou um erro: sem internet.
        self.assertEqual(fenet.Check(check=lambda: "?", wait=True).result(), "internet")

        def boom():
            raise OSError("down")
        self.assertEqual(fenet.Check(check=boom, wait=True).result(), "internet")

    def test_past_the_deadline_is_a_timeout(self):
        clock, net, answered = [0.0], threading.Event(), threading.Event()

        def slow():
            net.wait(5)                   # (a rede que nao responde)
            answered.set()
            return "ok"
        c = fenet.Check(check=slow, clock=lambda: clock[0], timeout=12)
        clock[0] = 11.9
        self.assertIsNone(c.result())
        clock[0] = 12.0
        self.assertEqual(c.result(), "timeout")
        net.set()
        answered.wait(5)
        self.assertEqual(c.result(), "timeout")      # (a resposta atrasada nao muda)

    def test_without_the_server_only_the_internet_is_checked(self):
        import feonline
        seen = []
        old = feonline.internet_up, feonline.check
        feonline.internet_up = lambda: seen.append("internet") or False
        feonline.check = lambda: seen.append("server") or "ok"
        try:
            self.assertEqual(fenet.Check(server=False, wait=True).result(), "internet")
            self.assertEqual(fenet.Check(server=True, wait=True).result(), "ok")
        finally:
            feonline.internet_up, feonline.check = old
        self.assertEqual(seen, ["internet", "server"])

    def test_network_errors(self):
        for e in ("network|no network", "<urlopen error timed out>", "URLError", "Could not resolve host"):
            self.assertTrue(fenet.network_error(e), e)
        for e in ("", "not enough space", "the package did not bring the core"):
            self.assertFalse(fenet.network_error(e), e)


class PromptTests(unittest.TestCase):
    def test_checking_then_ok_goes_on(self):
        results = [Pending(), Done("ok")]
        p = fenet.Prompt("THE SONAR", check=lambda: results.pop(0))
        self.assertTrue(p.state()["checking"])
        self.assertIsNone(p.tick())
        p.check = results.pop(0)
        self.assertEqual(p.tick(), "ok")

    def test_a_failure_offers_try_again_and_back(self):
        made = []

        def make():
            made.append(Done("server" if not made else "ok"))
            return made[-1]
        p = fenet.Prompt("THE SONAR", server=True, check=make)
        self.assertEqual(p.tick(), "fail")
        st = p.state()
        self.assertEqual((st["title"], st["sel"], st["choices"]), ("SERVER OFFLINE", 0, ["TRY AGAIN", "BACK"]))
        self.assertIn("SERVER DOES NOT ANSWER.", st["lines"])
        # TRY AGAIN: uma nova conferencia; deu certo, segue.
        self.assertIsNone(p.act("b1"))
        self.assertEqual(len(made), 2)
        self.assertTrue(p.state()["checking"])
        self.assertEqual(p.tick(), "ok")

    def test_back_and_b2(self):
        p = fenet.Prompt("WINE", kind="internet")
        self.assertEqual(p.state()["lines"], ["WINE", "NEEDS THE INTERNET."])
        p.act("right")
        self.assertEqual(p.state()["sel"], 1)
        self.assertEqual(p.act("b1"), "back")
        self.assertEqual(fenet.Prompt("WINE", kind="internet").act("b2"), "back")
        # Conferindo, B volta tambem (ninguem fica preso esperando).
        self.assertEqual(fenet.Prompt("X", check=Pending).act("b2"), "back")
        self.assertIsNone(fenet.Prompt("X", check=Pending).act("b1"))

    def test_a_retry_given_is_what_try_again_does(self):
        p = fenet.Prompt("THE EMULATOR", kind="internet", retry=lambda: None)
        self.assertEqual(p.act("b1"), "retry")

    def test_every_line_fits_the_notice(self):
        # 240 pixels de aviso, a fonte de 8: ate 26 letras por linha.
        whats = ("THE SONAR", "THE EMULATOR", "THE CORE", "WINE", "THE GAME KEY", "THE ACHIEVEMENTS LIST")
        for kind in fenet.TEXT:
            for what in whats:
                title, lines, hint = fenet.text(kind, what)
                self.assertLessEqual(len(title), 15, title)
                for ln in lines + hint:
                    self.assertLessEqual(len(ln), 26, (kind, ln))


class FakeOnline:
    def __init__(self):
        self.status = "connecting"
        self.started = self.stopped = False

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True

    def presence(self, **kw):
        pass

    def favourites(self, *a, **kw):
        pass

    def take(self):
        return []

    def snapshot(self):
        return {"status": self.status, "counts": {}}


class RadarTests(unittest.TestCase):
    def setUp(self):
        self.run = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.run)
        os.environ["XDG_RUNTIME_DIR"] = self.run

    def test_how_long_the_sonar_has_been_without_the_server(self):
        import feradar
        made, clock = [], [100.0]

        def make(nick):
            made.append(FakeOnline())
            return made[-1]
        radar = feradar.Radar("FLIPEROS", make_online=make, clock=lambda: clock[0], folder=self.run)
        self.assertIsNone(radar.down_for())
        radar.tick()
        self.assertEqual(radar.down_for(), 0.0)            # (conectando)
        clock[0] = 130.0
        radar.tick()
        self.assertEqual(radar.down_for(), 30.0)
        made[0].status = "online"
        clock[0] = 131.0
        radar.tick()
        self.assertIsNone(radar.down_for())
        made[0].status = "offline"
        clock[0] = 140.0
        radar.tick()
        clock[0] = 150.0
        self.assertEqual(radar.down_for(), 10.0)
        # Recusado (o update): o frontend cuida, nao e "sem o servidor".
        made[0].status = "refused"
        clock[0] = 160.0
        radar.tick()
        self.assertIsNone(radar.down_for())
        # TRY AGAIN: uma conexao nova na hora.
        radar.reconnect()
        self.assertTrue(made[0].stopped)
        self.assertEqual(len(made), 2)
        self.assertTrue(made[1].started)
        radar.set_on(False)
        self.assertIsNone(radar.down_for())


class FlowTests(unittest.TestCase):
    def test_the_html_themes_get_it_as_a_fliperos_screen(self):
        import uiflow
        for name in ("net_prompt", "net_close", "netcheck_tick", "netcheck_act"):
            self.assertIn(name, uiflow.BORROW)
        ns = types.SimpleNamespace(overlay="netcheck", boot=None,
                                   ov={"p": fenet.Prompt("THE SONAR", check=Pending)})
        s = uiflow.Flow.snapshot(ns)
        self.assertEqual((s["kind"], s["checking"], s["title"], s["buttons"]),
                         ("netcheck", True, "CONNECTING", ["b2:BACK"]))
        ns.ov["p"] = fenet.Prompt("THE SONAR", kind="lost")
        s = uiflow.Flow.snapshot(ns)
        self.assertEqual((s["title"], s["net"], s["sel"]), ("CONNECTION LOST", "lost", 0))
        self.assertEqual(s["buttons"], ["b1:TRY AGAIN", "b2:BACK"])
        self.assertEqual(s["lines"], s["text"] + s["hint"])


class SourceTests(unittest.TestCase):
    """O que o classico e o tema padrao fazem com o aviso."""

    def test_the_frontend_uses_it(self):
        front = (GUI / "fliperos-frontend").read_text()
        answer = front.split("    def radar_answer(self, on):")[1].split("\n    def ")[0]
        self.assertIn('self.net_prompt("THE SONAR"', answer)
        self.assertIn("server=True", answer)
        self.assertIn("self.radar_lost_check(radar, now)", front)
        self.assertIn('if o == "netcheck":\n            return self.netcheck_act(a)', front)
        self.assertIn("self.netcheck_tick()", front)
        unpack = front.split("    def unpack_tick(self):")[1].split("\n    def ")[0]
        for what in ("THE GAME KEY", "WINE", '"THE CORE" if core else "THE EMULATOR"'):
            self.assertIn("self.net_prompt(%s" % (what if what.startswith('"') else '"%s"' % what), unpack)
        self.assertNotIn("NO INTERNET: THE GAME NEEDS ITS WINE", front)
        self.assertIn('"again": lambda: self.fetch_start(', front)
        self.assertIn("CHEEVOS_TIMEOUT", front.split("    def cheevos_tick(self):")[1].split("\n    def ")[0])
        for name in ("radar_set", "radar_lost_check"):
            self.assertIn('"%s"' % name, (GUI / "uiradar.py").read_text())

    def test_drawn_alike_in_pygame_and_in_the_default_theme(self):
        view = (GUI / "feview.py").read_text()
        self.assertIn('elif o == "netcheck":\n                draw_netcheck(fe, dlg, t)', view)
        js = (GUI / "sdk" / "pixel" / "view.js").read_text()
        self.assertIn("netcheck: draw_netcheck", js)
        py = view.split("def draw_netcheck(")[1].split("\ndef ")[0]
        fn = js.split("function draw_netcheck(")[1].split("\n  }\n")[0]
        # As mesmas medidas: o cartao do conferindo, o aviso de 240x190 e os azulejos de 44.
        for n in ("200", "76", "240", "190", "44", "y0 + 70", "y0 + 46", "y0 + 47", "py + 44"):
            self.assertIn(n, py)
            self.assertIn(n, fn)


class DownloadTests(unittest.TestCase):
    def test_long_downloads_give_up_when_the_network_stalls(self):
        # Um download parado (menos de 1 KB/s por 60 s) desiste, em vez de
        # segurar a barra ate o --max-time (ate uma hora) ou para sempre.
        found = 0
        for path in sorted((ROOT / "config").iterdir()):
            if not path.is_file():
                continue
            try:
                text = path.read_text()
            except UnicodeDecodeError:
                continue
            for n, line in enumerate(text.splitlines(), 1):
                if line.lstrip().startswith("#") or not re.search(r"\bcurl .*(-o |--output )", line):
                    continue
                m = re.search(r"(?:-m|--max-time) (\d+)", line)
                if m and int(m.group(1)) < 120:
                    continue                    # (os curtos ja tem prazo)
                found += 1
                self.assertIn("--speed-limit 1024 --speed-time 60", line, "%s:%d" % (path.name, n))
                self.assertIn("--connect-timeout", line, "%s:%d" % (path.name, n))
        self.assertGreater(found, 10)


if __name__ == "__main__":
    unittest.main()
