#!/usr/bin/env python3
"""The Claude skill for making themes (fliperos-setup/gui/theme-skill/fliperos-theme):
copies the theme API (docs/wiki/Themes.md) into its references/, and with
--zip OUT also packs the skill folder as a zip to upload in claude.ai
(Settings > Capabilities > Skills).

    python3 tools/themes/sync-skill.py [--zip fliperos-theme-skill.zip]

Run it whenever docs/wiki/Themes.md changes; tests/test_themes.py checks
that the copy is up to date.
"""
import argparse
import os
import shutil
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKILL = os.path.join(ROOT, "fliperos-setup", "gui", "theme-skill", "fliperos-theme")
API = os.path.join(ROOT, "docs", "wiki", "Themes.md")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", help="also write the skill as this zip")
    args = ap.parse_args()
    os.makedirs(os.path.join(SKILL, "references"), exist_ok=True)
    shutil.copyfile(API, os.path.join(SKILL, "references", "themes-api.md"))
    if args.zip:
        with zipfile.ZipFile(args.zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for top, _, names in os.walk(SKILL):
                for n in sorted(names):
                    full = os.path.join(top, n)
                    zf.write(full, os.path.join("fliperos-theme", os.path.relpath(full, SKILL)))
        print(args.zip)


if __name__ == "__main__":
    main()
