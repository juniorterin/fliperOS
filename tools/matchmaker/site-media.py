#!/usr/bin/env python3
"""The Matchmaker's screens and animations on the website and in the README,
from the captures of tools/matchmaker/shots.py (the real program, with a fake
library and a fake online session):

    docker run --rm -v "$PWD:/w" -v ART:/art -v SHOTS:/s -w /w fliperos-guitest \\
        python3 tools/matchmaker/shots.py /s /art [LOGOS]
    docker run --rm -v "$PWD:/w" -v SHOTS:/s -w /w fliperos-tests-pil \\
        python3 tools/matchmaker/shots.py --gif /s
    docker run --rm -v "$PWD:/w" -v SHOTS:/s -w /w fliperos-tests-pil \\
        python3 tools/matchmaker/site-media.py /s

Writes website/public/screenshots/matchmaker/*.webp (960x720, lossless, like
frontend/) and anim/matchmaker-*.webp (native 320x240, the page scales them up
without smoothing). matchmaker-tour is the "video": the screens in the order a
duel goes, the animations at their own speed and each still held a moment.
"""
import os
import sys

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SHOTS = os.path.join(ROOT, "website", "public", "screenshots")

# shots.py name -> website id (under screenshots/matchmaker/)
STILLS = {
    "02-home": "home",
    "07-lobby-looking": "lobby",
    "34-card-duel": "card-duel",
    "42-swipe-card": "swipe-card",
    "43-swipe-profile": "swipe-profile",
    "49-swipe-wants-a-duel": "wants-a-duel",
    "50-fist-notice": "fist-notice",
    "51-duel": "duel",
    "53b-result-counted-rematch": "result",
    "53h-result-report": "result-no-result",
    "16-room-host-start": "party-room",
    "18-transfer": "transfer",
    "54b-tab-backup-pin-set": "options",
}

FPS = 30                      # the frames of shots.py are 1/30 s apart


def frames(shots, folder):
    path = os.path.join(shots, folder)
    names = sorted(f for f in os.listdir(path) if f.endswith(".png"))
    return [small(Image.open(os.path.join(path, f))) for f in names]


def small(img):
    img = img.convert("RGB")
    return img.resize((320, 240), Image.NEAREST) if img.size != (320, 240) else img


def still(shots, name, seconds):
    return [small(Image.open(os.path.join(shots, name + ".png")))] * round(seconds * FPS)


def save_anim(images, name, fps=FPS, step=1):
    """An animated WebP; step=2 keeps every other frame (15 fps)."""
    images = images[::step]
    out = os.path.join(SHOTS, "anim", name + ".webp")
    # A held still is one frame with a long duration, not many equal frames.
    merged, durations = [], []
    for im in images:
        if merged and im.tobytes() == merged[-1].tobytes():
            durations[-1] += 1000 * step / fps
        else:
            merged.append(im)
            durations.append(1000 * step / fps)
    merged[0].save(out, save_all=True, append_images=merged[1:], duration=[round(d) for d in durations],
                   loop=0, lossless=False, quality=80, method=6)
    print("%s: %d frames, %.1f s, %d KB" % (out, len(merged), sum(durations) / 1000, os.path.getsize(out) // 1024))


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    shots = sys.argv[1]
    os.makedirs(os.path.join(SHOTS, "matchmaker"), exist_ok=True)
    for src, dst in STILLS.items():
        out = os.path.join(SHOTS, "matchmaker", dst + ".webp")
        Image.open(os.path.join(shots, src + ".png")).convert("RGB").save(out, lossless=True, method=6)
        print(out)

    # The swipe: the card rises, is dragged to the right with the fists, and DUEL!
    save_anim(frames(shots, "swipe-rise-frames") + still(shots, "42-swipe-card", 1.6)
              + frames(shots, "swipe-duel-frames") + frames(shots, "duel-frames") + still(shots, "51-duel", 1.5),
              "matchmaker-duel")
    # The page switch: GroovyMAME, Naomi, Atomiswave... like the frontend.
    save_anim(frames(shots, "switch-frames"), "matchmaker-pages")
    # The party room counting down to the game.
    save_anim(still(shots, "16-room-host-start", 1.5) + frames(shots, "countdown-frames"), "matchmaker-party")

    # The tour: from the list to the result.
    tour = (still(shots, "02-home", 3.0)
            + frames(shots, "switch-frames") + still(shots, "07-lobby-looking", 3.0)
            + frames(shots, "swipe-rise-frames") + still(shots, "42-swipe-card", 2.5)
            + still(shots, "43-swipe-profile", 2.5) + still(shots, "42-swipe-card", 0.8)
            + frames(shots, "swipe-duel-frames") + frames(shots, "duel-frames") + still(shots, "51-duel", 1.5)
            + still(shots, "18-transfer", 2.5) + still(shots, "53b-result-counted-rematch", 3.0)
            + still(shots, "16-room-host-start", 2.5) + frames(shots, "countdown-frames"))
    save_anim(tour, "matchmaker-tour")
    return 0


if __name__ == "__main__":
    sys.exit(main())
