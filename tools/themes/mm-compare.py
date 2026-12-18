#!/usr/bin/env python3
"""The Matchmaker's HTML theme against pygame, pixel for pixel: draws each
state of mm-refs.py OUT in a headless Chrome (mm-compare.html) and compares
it with pygame's PNG. Writes OUT/html/NAME.png, OUT/diff/NAME.png (the
different pixels in red) and prints the count of different pixels per shot.

    python3 tools/themes/mm-compare.py OUT [NAME...]     (in WSL; Chrome is Windows')
"""
import base64
import functools
import http.server
import io
import json
import os
import subprocess
import sys
import shutil
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CHROME = os.environ.get("CHROME", "/mnt/c/Program Files/Google/Chrome/Application/chrome.exe")
BATCH = 12
TOLERANCE = 3


class Handler(http.server.SimpleHTTPRequestHandler):
    refs = None

    def translate_path(self, path):
        if path.startswith("/sys/icon?path="):
            # The FliperOS drawings for themes (fliperos-ui sys_file): gui/icons.
            import urllib.parse
            rel = urllib.parse.unquote(path.split("=", 1)[1]).split("&")[0]
            return os.path.join(ROOT, "fliperos-setup", "gui", "icons", os.path.normpath("/" + rel).lstrip("/"))
        path = path.split("?", 1)[0]
        if path.startswith("/refs/"):
            return os.path.join(self.refs, os.path.basename(path))
        return super().translate_path(path)

    def log_message(self, *a):
        pass

    def log_request(self, code="-", size="-"):
        # A file the page asked for and did not get: a picture missing from
        # the theme draws differently from pygame.
        if str(code) == "404":
            sys.stderr.write("missing: %s\n" % self.path)


def render(port, names):
    url = "http://localhost:%d/tools/themes/mm-compare.html?names=%s" % (port, ",".join(names))
    # FLIPEROS_GUI_SCREEN=480x270 (a wide screen, as mm-refs.py drew it): the page at that size.
    screen = os.environ.get("FLIPEROS_GUI_SCREEN", "")
    if screen:
        url += "&screen=" + screen
    profile = subprocess.run(["wslpath", "-w", "/tmp"], capture_output=True, text=True).stdout.strip()
    out = ""
    # A profile of its own each time (a Chrome still closing kept the shared
    # one, and the next answered nothing); once more if nothing came.
    for _ in range(2):
        data = "%s\\mmcmp-chrome-%d-%d" % (profile, os.getpid(), int(time.time() * 1000))
        out = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--dump-dom", "--virtual-time-budget=120000",
                              "--force-device-scale-factor=1", "--user-data-dir=" + data, url],
                             capture_output=True, text=True, timeout=300).stdout
        local = subprocess.run(["wslpath", "-u", data], capture_output=True, text=True).stdout.strip()
        if local:
            shutil.rmtree(local, ignore_errors=True)
        if "data:image" in out:
            break
    got = {}
    for line in out.replace("&quot;", '"').splitlines():
        parts = line.strip().split(">")[-1].split(" ", 1)
        if len(parts) == 2 and parts[0] in names:
            got[parts[0]] = parts[1]
    return got


def side_by_side(pygame, a, b, diff, path):
    """pygame | HTML | the difference, 2 times, for a person to look at."""
    w, h = a.get_size()
    out = pygame.Surface((w * 3 + 8, h))
    out.fill((255, 255, 255))
    for i, s in enumerate((a, b, diff)):
        out.blit(s, (i * (w + 4), 0))
    pygame.image.save(pygame.transform.scale(out, (out.get_width() * 2, h * 2)), path)


def main():
    out = os.path.abspath(sys.argv[1])
    names = [n for n in (sys.argv[2:] or json.load(open(os.path.join(out, "index.json")))) if n != "index"]
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    import pygame
    Handler.refs = out
    server = http.server.ThreadingHTTPServer(("0.0.0.0", 0), functools.partial(Handler, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    for d in ("html", "diff"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    total = total_near = 0
    for i in range(0, len(names), BATCH):
        part = names[i:i + BATCH]
        got = render(port, part)
        for name in part:
            data = got.get(name)
            if data is None or not data.startswith("data:image/png;base64,"):
                print("%-40s %s" % (name, (data or "NO OUTPUT")[:300]))
                continue
            png = base64.b64decode(data.split(",", 1)[1])
            with open(os.path.join(out, "html", name + ".png"), "wb") as f:
                f.write(png)
            a = pygame.image.load(os.path.join(out, name + ".png"))
            b = pygame.image.load(io.BytesIO(png))
            diff = pygame.Surface(a.get_size())
            diff.blit(a, (0, 0))
            dim = pygame.Surface(a.get_size())
            dim.fill((0, 0, 0))
            dim.set_alpha(170)
            diff.blit(dim, (0, 0))
            n = near = 0
            for y in range(a.get_height()):
                for x in range(a.get_width()):
                    pa, pb = a.get_at((x, y))[:3], b.get_at((x, y))[:3]
                    if pa != pb:
                        # Off by a few in a channel: the rounding of a blend
                        # (the canvas keeps premultiplied alpha), yellow; red
                        # is a pixel that is really something else.
                        if max(abs(p - q) for p, q in zip(pa, pb)) <= TOLERANCE:
                            near += 1
                            diff.set_at((x, y), (255, 200, 0))
                        else:
                            n += 1
                            diff.set_at((x, y), (255, 0, 0))
            pygame.image.save(diff, os.path.join(out, "diff", name + ".png"))
            side_by_side(pygame, a, b, diff, os.path.join(out, "diff", name + "-side.png"))
            total += n
            total_near += near
            print("%-40s %6d  (+%d off by <= %d)" % (name, n, near, TOLERANCE))
    print("TOTAL", total, " near", total_near)
    server.shutdown()


if __name__ == "__main__":
    main()
