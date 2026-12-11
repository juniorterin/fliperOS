#!/usr/bin/env python3
"""The default theme's own pictures (gui/themes/fliperos), the base for other
themes: the written logo of every system and every icon of the classic
frontend.

  logos/NAME.png    each system's logo as the classic frontend draws it
                    (config/fliperos-syslogo png NAME FILE 48 f8f8f2), one
                    file per drawing
  logos/index.json  {"names": {system or alias in lower case: file},
                     "extra": {slug: file}}: how a name finds its file, in the
                    order of fliperos-syslogo resolve (the extra PNG first)
  icons/...         a copy of gui/icons (the programs, metapics/, matchmaker/, pad/)

The page asks FliperOS (/sys/logo, /sys/icon) only for what is not here: the
logo a person uploaded for a custom group, a system that only an installed
Arcadeflow knows.

    python3 tools/themes/export-logos.py        (in WSL: needs Pillow)
"""
import importlib.machinery
import importlib.util
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GUI = os.path.join(ROOT, "fliperos-setup", "gui")
THEME = os.path.join(GUI, "themes", "fliperos")
HEIGHT = 48                       # feview.SYSLOGO_HEIGHT
COLOR = (0xF8, 0xF8, 0xF2)        # feview.logo_file: "f8f8f2"


def syslogo():
    data = os.path.join(ROOT, "config", "syslogo")
    os.environ.update(FLIPEROS_SYSLOGO_DATA=data, ATTRACT_DIR="/nonexistent",
                      FLIPEROS_SYSLOGO_ALIASES="/nonexistent", FLIPEROS_CUSTOM_DIR="/nonexistent")
    path = os.path.join(ROOT, "config", "fliperos-syslogo")
    loader = importlib.machinery.SourceFileLoader("fliperos_syslogo", path)
    spec = importlib.util.spec_from_loader("fliperos_syslogo", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def logos(mod):
    out = os.path.join(THEME, "logos")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    index = {"names": {}, "extra": {}}
    by_cp = {}
    for key, cp in sorted(mod.table().items(), key=lambda kv: (kv[1], kv[0])):
        if cp < mod.FIRST:
            continue
        if cp not in by_cp:
            img = mod.render(key, HEIGHT, COLOR, groups=False)
            if img is None:
                continue
            name = "%s.png" % (mod.slug(key) or "u%04x" % cp)
            img.save(os.path.join(out, name))
            by_cp[cp] = name
        index["names"][key] = by_cp[cp]
    extra = os.path.join(mod.BUNDLED, mod.EXTRA)
    for f in sorted(os.listdir(extra)):
        if not f.endswith(".png"):
            continue
        slug = f[:-4]
        img = mod.render(slug.replace("-", " "), HEIGHT, COLOR, groups=False)
        if img is None:
            continue
        name = "extra-%s.png" % slug
        img.save(os.path.join(out, name))
        index["extra"][slug] = name
    with open(os.path.join(out, "index.json"), "w") as f:
        json.dump(index, f, sort_keys=True, separators=(",", ":"))
    return len(by_cp) + len(index["extra"])


def icons():
    out = os.path.join(THEME, "icons")
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(os.path.join(GUI, "icons"), out, ignore=shutil.ignore_patterns("*.md"))
    return sum(len(files) for _, _, files in os.walk(out))


def main():
    print("%d logos, %d icons" % (logos(syslogo()), icons()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
