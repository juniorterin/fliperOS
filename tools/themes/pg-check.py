#!/usr/bin/env python3
"""The raster of /sdk/pixel/pg.js against pygame: circles (filled, 1 and
thick), ellipses, lines of every width (crossing the edge and the clip) and
polygons (filled and outlined, corners off the surface), each drawn by
pygame and by pg.js under node, pixel for pixel. Nothing may differ.

    python3 tools/themes/pg-check.py        (pygame and node)

The pygame to match is FliperOS's: python3-pygame 2.5.2 of Ubuntu 24.04
(2.6 fills polygons another way). Elsewhere: a venv with pip install
pygame==2.5.2, and its python.
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PG_JS = os.path.join(ROOT, "fliperos-setup", "gui", "sdk", "pixel", "pg.js")
SIZE = 130
PYGAME = "2.5.2"                # the python3-pygame FliperOS ships (Ubuntu 24.04)

JS = r"""
const PG = require(process.argv[2]);
const R = PG.raster;
const data = JSON.parse(require("fs").readFileSync(process.argv[3], "utf8"));
const S = %d;
let total = 0;
for (const t of data) {
  const m = new Uint8Array(S * S);
  const cl = t.case[3] || [0, 0, S, S];
  const out = (x0, x1, y) => {
    for (let x = x0; x <= x1; x++) if (x >= cl[0] && x < cl[0] + cl[2] && y >= cl[1] && y < cl[1] + cl[3]) m[y * S + x] = 1;
  };
  out.clip = cl;
  const c = t.case;
  if (c[0] === "circle") R.circle(out, 64, 64, c[1], c[2]);
  else if (c[0] === "ellipse") R.ellipse(out, c[1][0], c[1][1], c[1][2], c[1][3], c[2]);
  else if (c[0] === "poly") R.polygon(out, c[1], c[2]);
  else R.lineWidth(out, c[1][0][0], c[1][0][1], c[1][1][0], c[1][1][1], c[2]);
  let bad = 0;
  for (let i = 0; i < m.length; i++) if (String(m[i]) !== t.px[i]) bad++;
  if (bad) console.log(JSON.stringify(c), "bad", bad);
  total += bad;
}
console.log("total bad", total, "of", data.length, "cases");
process.exit(total ? 1 : 0);
""" % SIZE


def cases():
    out = []
    for r in [5, 9, 14, 23, 33, 57, 58, 61]:
        for w in [0, 1, 2, 3, 4, 5]:
            out.append(["circle", r, w])
    for rect in [(3, 5, 40, 22), (2, 2, 37, 114), (10, 4, 21, 21), (1, 1, 60, 9)]:
        for w in [0, 1, 2, 4]:
            out.append(["ellipse", rect, w])
    clips = [None, (20, 20, 60, 50), (31, 7, 17, 90)]
    segs = [((3, 3), (100, 40)), ((10, 90), (80, 5)), ((5, 50), (120, 50)), ((60, 2), (60, 110)),
            ((-20, 10), (150, 90)), ((64, -30), (10, 160)), ((-50, -50), (200, 140)), ((10, 64), (140, 70)),
            ((90, 3), (2, 70)), ((40, 40), (41, 120)), ((0, 25), (129, 26))]
    for clip in clips:
        for a, b in segs:
            for w in [1, 2, 3, 4, 5]:
                out.append(["line", [a, b], w, clip])
    rnd = random.Random(7)
    for _ in range(60):
        pts = [(rnd.uniform(-80, 210), rnd.uniform(-80, 210)) for _ in range(rnd.choice([3, 3, 4, 5]))]
        out.append(["poly", pts, rnd.choice([0, 0, 1, 2]), rnd.choice([None, (20, 20, 60, 50)])])
    # The small stars (feview.star: the favourite mark is r=4), points in floats.
    import math
    for r in (4, 5, 7):
        for rot in (0.0, 0.3, 1.1):
            for cx, cy in ((64, 64), (63.5, 20), (100, 101)):
                pts = []
                for i in range(10):
                    a = -math.pi / 2 + rot + i * math.pi / 5
                    rr = r if i % 2 == 0 else r * 0.45
                    pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
                out.append(["poly", pts, 0, None])
    # ... and the favourite's at every place of the list (integer centres:
    # x + rr * cos lands on a .5 or a whole number differently from (64, 64)).
    for cx in range(100, 128):
        for cy in range(96, 126, 3):
            pts = []
            for i in range(10):
                a = -math.pi / 2 + i * math.pi / 5
                rr = 4 if i % 2 == 0 else 4 * 0.45
                pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
            out.append(["poly", pts, 0, None])
    return out


def main():
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame
    if pygame.version.ver != PYGAME:
        print("pg-check: pygame %s here; FliperOS has %s (see above)" % (pygame.version.ver, PYGAME))
        return 2
    data = []
    for c in cases():
        s = pygame.Surface((SIZE, SIZE))
        if len(c) > 3 and c[3]:
            s.set_clip(c[3])
        white = (255, 255, 255)
        if c[0] == "circle":
            pygame.draw.circle(s, white, (64, 64), c[1], c[2])
        elif c[0] == "ellipse":
            pygame.draw.ellipse(s, white, c[1], c[2])
        elif c[0] == "poly":
            pygame.draw.polygon(s, white, c[1], c[2])
        else:
            pygame.draw.line(s, white, c[1][0], c[1][1], c[2])
        px = "".join("1" if s.get_at((x, y))[0] else "0" for y in range(SIZE) for x in range(SIZE))
        data.append({"case": c, "px": px})
    # (in the repo: a Windows node reads a WSL /tmp only through its path)
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        cases_path, js_path = os.path.join(tmp, "cases.json"), os.path.join(tmp, "check.js")
        with open(cases_path, "w") as f:
            json.dump(data, f)
        with open(js_path, "w") as f:
            f.write(JS)
        args = [js_path, PG_JS, cases_path]
        node = shutil.which("node")
        if node is None and shutil.which("node.exe"):
            # WSL without node: the Windows one, with Windows paths.
            node = "node.exe"
            args = [subprocess.run(["wslpath", "-w", a], capture_output=True, text=True).stdout.strip() for a in args]
        if node is None:
            print("pg-check: node not found")
            return 2
        return subprocess.run([node] + args).returncode


if __name__ == "__main__":
    sys.exit(main())
