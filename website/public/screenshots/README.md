# Screenshots

Real FliperOS captures only. `src/lib/site.ts` says where each one shows:
`HERO_SHOTS` (the carousel of the home), `HOME_GALLERY` (the gallery of the
home, one group per page), `PAGE_SHOTS` ("All screens" at the end of each
detail page) and the `rows` of each page in `src/i18n`. Each id looks for one
of these files (`.avif`, `.webp`, `.gif`, `.png` or `.jpg`, first match wins)
and is left out until it exists. Titles and captions live in `shots` in
`src/i18n`. Rebuild the site after adding images.

`anim/` holds animated WebPs cut from the scenes recorded for the presentation
video (`tools/video`, `.shots/video/clips`): native 320x240, 12–15 fps, lossy
quality 55–70, a few seconds each; the page scales them up without smoothing.
An animated GIF with the same name works too. Example:

```sh
ffmpeg -ss 87 -t 11 -i .shots/video/clips/s5_frontend.mkv -an -vf fps=12 \
  -c:v libwebp_anim -lossless 0 -quality 55 -loop 0 anim/frontend-grid.webp
```

`anim/frontend-menu.webp` and `anim/frontend-page.webp` (the game menu with link and party, and the
+ page) are rendered by `tools/video/frontend_motion.py`: the real frontend, with a fake game
library and a fake network, a virtual clock and the player's keys, at 320x240 and 25 fps (the
steps of the motion are 0.07 s long, so they need more than the 12 fps of the others).

`anim/netplay-{en,pt}.webp` and `anim/ssf2tb-{en,pt}.webp` are the illustrations of the
Linked cabinets page: Japanese candy cabinets in pixel art (as in the isometric room of the
home) joined by network cables on the floor, 1200x900, with the
real frontend screens and the real game on their tubes (Escape Kids net play on two
cabinets; the four-cabinet Super Street Fighter II: The Tournament Battle, recorded from
four linked MAME). `anim/daytona-{en,pt}.webp` is the same for racing: the Formula 1
cabinets of the home's RACE LINK room in a ring, with Daytona USA recorded from four
MAME linked in a ring (`m2comm`), frame by frame together. Made by
`tools/link-tests/netplay-anim.py`, `ssf2tb-anim.py` and `daytona-anim.py`; the
steps are in `tools/link-tests/README.md`.

`frontend/` holds the FliperOS frontend in its three views, each with what
opens in it, and `matchmaker/` the Matchmaker: the 320x240 captures of the
screen catalog (`docs/screens/frontend` and `docs/screens/matchmaker`, rendered
with the snaps and logos of a cabinet: `sh tools/screens/cabinet-art.sh IP`
before `tools/screens/render.sh`), scaled 3x nearest-neighbour to 960x720 and
saved as lossless WebP.

`gui/` holds every screen of the graphical interface: the 320x240 captures of
the screen catalog (`docs/screens/setup/320x240`, made by `tools/screens/render.sh`
from `tools/gui-shots.sh`), named without the number, scaled 3x
nearest-neighbour to 960x720 and saved as lossless WebP. `gui/video-driver` is
`docs/screens/setup-real/320x240/demo_nvidia_driver.png` (a state of
`tools/ui-demo.sh`). When the interface changes, render the catalog again and
convert them all.

`desktop.webp` is the LXDE desktop with the Dracula theme.

`web/` holds the web panel, one capture per language (`-en`, `-pt`): `frontend`, `phone`, `status` and `obs` (the Controller for OBS card), made by `tools/web-shots.py --demo` (the repository's panel with example data) and scaled to 1280 px (780x1688 on the phone).

`anim/web-*.webp` are the web panel on the real cabinet with Street Fighter II running and the buttons being pressed (`sh tools/video/render.sh gifs-live IP`: virtual Xbox 360 pads, 1280x800 desktop, English panel), and `anim/frontend-commercial.webp` is the commercial mode with two coins two seconds apart (`render.sh gifs commercial`).

`multi/` holds the multi-monitor examples: MAME snaps of Darius and Punch-Out!!
cut into one image per screen (4x nearest-neighbour, lossless WebP).

Captures must be 4:3: the frame shows the whole image without cropping it.

Ids used in a row of a page with no file yet are simply left out (the row becomes a card with the text only). Waiting for a capture: `gui/unsupported` and `gui/lab` (Setup screens, to add to `tools/gui-shots.sh`) and `frontend/options` (the `--shot` rig of the frontend). An empty file never counts: `npm run build` fails on one.

The pixel-art rooms of the home are not captures: they live in `public/art` and are drawn by `node tools/site-art/iso-arcade.mjs`.
