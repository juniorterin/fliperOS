#!/usr/bin/env python3
"""The Matchmaker's reference shots for the HTML theme: every screen of
tools/matchmaker/shots.py as pygame draws it (NAME.png, 320x240) and the
state the HTML page gets for the same frame (NAME.json, gui/uimm.py). The
page tools/themes/mm-compare.html draws each JSON and mm-compare.py compares.

    python3 tools/themes/mm-refs.py OUT [ART]

FLIPEROS_GUI_SCREEN=480x270 draws them on a wide screen (theme.set_screen);
mm-compare.py with the same variable draws the page at that size.
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GUI = os.path.join(ROOT, "fliperos-setup", "gui")
sys.path.insert(0, GUI)
sys.path.insert(0, os.path.join(ROOT, "tools", "matchmaker"))


def main():
    out = os.path.abspath(sys.argv[1])
    art = sys.argv[2] if len(sys.argv) > 2 else None
    os.makedirs(out, exist_ok=True)
    # The systems' logos as on a cabinet without Arcadeflow (the image's
    # config/syslogo): the same ones the theme carries (export-logos.py).
    os.environ.update(FLIPEROS_SYSLOGO=os.path.join(ROOT, "config", "fliperos-syslogo"),
                      FLIPEROS_SYSLOGO_DATA=os.path.join(ROOT, "config", "syslogo"),
                      ATTRACT_DIR="/nonexistent", FLIPEROS_SYSLOGO_ALIASES="/nonexistent")
    spec = importlib.util.spec_from_file_location("mmshots", os.path.join(ROOT, "tools", "matchmaker", "shots.py"))
    shots = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(shots)
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    import pygame
    import uimm
    real_load = shots.load_program
    last = {}

    def load_program():
        prog = real_load()
        draw = prog.Matchmaker.draw

        def recording(self, now):
            last["mm"], last["now"] = self, now
            return draw(self, now)
        prog.Matchmaker.draw = recording
        return prog
    shots.load_program = load_program
    save = pygame.image.save
    only = set(os.environ.get("MM_ONLY", "").split(",")) - {""}

    def saving(img, path, *a):
        name = os.path.splitext(os.path.basename(path))[0]
        mm = last.get("mm")
        # Only the shots themselves (the frames of an animation go to folders
        # of their own, NAME-frames/, and stay out).
        mine = os.path.dirname(os.path.abspath(path)) == out
        if mm is None or not mine or (only and name not in only):
            return None if path.startswith(out) else save(img, path, *a)
        save(mm.back, path)
        # The screen of before that a transition takes out (the page keeps its
        # own last frame; here there is none): NAME-old.png.
        intro = getattr(mm, "intro", None)
        old = intro.get("old") if isinstance(intro, dict) else None
        old_path = os.path.join(out, name + "-old.png")
        if old is not None:
            save(old, old_path)
        elif os.path.exists(old_path):
            os.remove(old_path)
        snap, games = uimm.snapshot(mm, last["now"])
        with open(os.path.join(out, name + ".json"), "w", encoding="utf-8") as f:
            json.dump({"snap": snap, "games": games}, f, separators=(",", ":"))
    pygame.image.save = saving
    shots.shots(out, art)
    names = sorted(n[:-5] for n in os.listdir(out) if n.endswith(".json"))
    with open(os.path.join(out, "index.json"), "w", encoding="utf-8") as f:
        json.dump(names, f)
    print(len(names), "shots in", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
