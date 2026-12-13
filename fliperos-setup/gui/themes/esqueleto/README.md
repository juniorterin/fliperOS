# Esqueleto: the example theme

Esqueleto is a complete FliperOS frontend theme made to be read and copied. It
does everything the default theme does, in a look of its own (16-bit windows,
its own icons, system logos, fonts, sounds and music), and every file explains
itself. Use it to learn how a theme works, or copy it and turn it into yours.

The theme API is in the FliperOS wiki, on the **Themes** page
(`docs/wiki/Themes.md` in the FliperOS repository). This file is the tour of
Esqueleto.

Esqueleto is big. If this is your first theme, start with the **Theme
tutorial** page of the wiki (`docs/wiki/Theme-tutorial.md`): it builds a small
handheld-style theme from an empty folder in ten short steps, then come back
here for the rest.

## What it has

- **Three views** (Start, or Tab > Theme options > VIEW): **LIST** (the list and
  the game's details beside the picture), **TILES** (a grid of pictures; the
  chosen one grows and plays its video) and **SHOWCASE** (the game full screen,
  a shelf of the games around it).
- **The list like FliperOS's**: RECENT and FAVOURITES on top, Group by folder,
  clones under their parent behind a `[+]` (in TILES and SHOWCASE, button 1
  asks which version), letter mode (up/down held 3 s, a big letter on screen).
- **Systems**: left/right shows a banner with the next system's logo; held, it
  runs through them; let go, the list comes in with a **transition** (NONE,
  FADE, SLIDE, FLIP, ZOOM, WIPE). The marquee follows.
- **Its own system logos**: an emblem for each of ten kinds of system (arcade
  cabinet, arcade board, console, disc console, handheld, computer, pinball,
  PC, game engine, collection) in a colour of the system's own, and its name;
  the banner adds who made it, when, and its full name. Every system FliperOS
  knows is covered. No company's logo is copied. Tab > Theme options > LOGOS >
  CLASSIC shows FliperOS's own pictures of the system instead (its
  emulator's icon and its written logo).
- **Its own logos of the game companies**: a monogram in a shape and a colour
  of its own, made from the name, in the footer.
- **The game menu** (button 1): the same items as the FliperOS one (PLAY,
  FAVOURITE, ACHIEVEMENTS, MORE), drawn its own way, with its own icons and
  effects; PLAY opens the game with Esqueleto's own animation.
- **Other cabinets**: with a network cable to other FliperOS cabinets, the
  games being played on them come first in the list (ON THE NETWORK), each
  game that links or parties gets a mark, and the game menu adds JOIN, NEW,
  LOCAL LINK PLAY or LOCAL PARTY PLAY (left/right picks the players this cabinet brings).
- **Discs and cartridges**: down on the system banner opens the DRIVES box;
  button 1 reads the disc in a drive, or the Open Source Cartridge Reader.
- **FliperOS's own screens**: the link's waiting room, the copy of a game
  from the other cabinet, the disc's card (PLAY, EMULATOR, RIP TO FOLDER),
  the rip, the boot from media without a disc, a core or emulator being
  installed and the new disk question, all shown in one box (`#flow`) while
  FliperOS runs them.
- **Boxes**: the filter menu (button 5: control type and the filters that have
  games), the game's page (pictures, Arcade Database info, the button panel,
  the history), the achievements, the controls guide (open the first time),
  leaving.
- **The details**: picture or video with the game's logo over it, up to 19
  tags with icons (genre, players, control, region, status, trophies, how many
  times played...), the synopsis scrolling up, and a note while its art is
  being looked for. The year and who made the game are only in the footer,
  with a logo for each company.
- **Pictures**: the snap, else the box, else the title screen; SHOWCASE puts
  the game's fanart behind it when there is one. A game without a picture, or
  one whose file does not open, gets the **placeholder**: a short video loop
  (TV snow and NO PICTURE) in `placeholder/`.
- **Around it**: four colour palettes, three animated backgrounds, the coin
  time in commercial mode, notices, the music bar, attract mode (with the
  marquee's screensaver).
- **Its own sounds and music**: six event sounds and a music loop, all made by
  `tools/themes/esqueleto-audio.py` (FM synthesis, no samples). With **Theme
  sounds** on (Tab > Theme options), they play instead of the FliperOS ones.
- **Memory**: only what is on screen is built, and only the pictures and videos
  near it are kept (`fliperos.library.window`).

## The files

```
esqueleto/
  theme.json          id, name, the page, the sounds and the music
  README.md           this tour
  preview.png         the picture the web panel shows
  frontend/
    index.html        every element the theme draws into
    style.css         the look: palettes, windows, views, effects, backgrounds
    js/main.js        where it starts; what each button does; the Tab menu
    js/state.js       the state (one object, S) and small helpers
    js/data.js        systems, games, filters, groups, clones
    js/catalog.js     system kinds and logos, every tag, the companies' logos
    js/views.js       LIST, TILES, SHOWCASE and draw()
    js/side.js        the game's details, the video, the auto scrape
    js/boxes.js       game menu, versions, filter menu, game page, achievements, guide, exit
    js/fx.js          system logos and banner, transitions, letter, toast, music bar,
                      attract mode, the launch animation, palettes and backgrounds
    js/link.js        other cabinets (link and party), the drives, FliperOS's screens
  icons/              its own icons (9x9: menus and tags) and system emblems
                      (13x13: sys-KIND.svg), SVG, drawn by tools/themes/esqueleto-art.py
  fonts/              Press Start 2P, JetBrains Mono, DejaVu Sans, with their licences
  sounds/             move, enter, back, open, close, alert (WAV)
  music/              the music loop (OGG)
  placeholder/        no-picture.webm, what a picture box shows with no picture
```

The JavaScript files are ES modules (`import`/`export`): no build step, no
framework. Read `main.js` first, then follow its imports.

## How a theme talks to FliperOS

Everything goes through the SDK, `/sdk/fliperos.js`. The page never reaches the
internet or the home network; FliperOS gives it the data and does the work.

| You want to | Esqueleto does it in | With |
| --- | --- | --- |
| start, know the screen and your settings | `main.js` (Start) | `fliperos.start()`, `boot`, `fliperos.ready()` |
| the systems and games | `data.js` | `library.categories()`, `library.games(key, filter, ctrl)` |
| what a system is (kind, maker, year) | `catalog.js` | `category.system` |
| FliperOS's logo and icon of a system | `catalog.js` systemBadge (LOGOS > CLASSIC) | `library.systemLogo()`, `library.systemIcon()` |
| the filter menu of a system | `data.js`, `boxes.js` | `library.filtersOf(key)` |
| pictures and videos (snap, box, title, fanart, logo, preview) | `side.js` picture/video, `views.js` draw | `library.window()`, `library.image()`, `library.video()`, `library.media()`, `game.art` |
| the game's history, info, trophies | `side.js`, `boxes.js` | `library.game()`, `library.info()`, `library.cheevos()`, `library.achievements()` |
| play, favourite | `fx.js`, `boxes.js`, `main.js` | `fliperos.launch()`, `fliperos.favourite()` |
| look for missing art | `side.js` | `library.scrape(id, true)` |
| the buttons | `main.js` | `fliperos.input.on()`, `ev.repeat`, `ev.held` |
| the Tab menu (same in every theme) | `main.js` openMenu | `fliperos.menu.open({options, onOption})` |
| the game menu's items | `boxes.js` | `fliperos.menu.items(game)` |
| the controls guide | `boxes.js` | `fliperos.controls()` |
| sounds, music | everywhere, `side.js` | `fliperos.sound()`, `fliperos.music.hold()`, `boot.sounds.preview_volume` |
| switch themes, Frontend options, game options | (the Tab menu does it) | `fliperos.menu.open()` |
| your own settings | `state.js` saveSettings | `fliperos.settings.get()/set()` |
| the marquee, the controller | `fx.js` (switchSystem, attract mode), `main.js` | `fliperos.marquee("logo" / "screensaver")`, `fliperos.buzz()` |
| what FliperOS does in the background | `boxes.js` | `fliperos.status()` |
| come back where it was after a game | `main.js` | `fliperos.state.provider`, `boot.state`, `boot.returned`, `boot.frontend` |
| show the controls guide on the first open | `main.js` | `boot.first` |
| the SONAR question waits for the guide to close (one thing at a time at the start) | `main.js`, `boxes.js` openControls | `fliperos.sonar.after(promise)` |
| the SONAR: ON/OFF toggle (the question and the notice bar are FliperOS's, never the theme's) | `boxes.js` openGameMenu | `fliperos.sonar.set(on)`, `boot.radar`, `fliperos.on("radar")` |
| the glove on the games that play online, lit with the number of players | `link.js` refreshOnline/onlineOf, `views.js`, `style.css` `i.glove` | `fliperos.sonar.marks(key)`, `boot.radar.players` |
| the emulator (and its core) and RECOMP in the system banner | `catalog.js` systemLine, `fx.js` | `categories` `emulator {key, name, core}`, `recomp` |
| commercial mode | `fx.js` drawCredit, `main.js` | `boot.commercial`, `boot.credit`, `fliperos.on("credit")` |
| news from FliperOS | `main.js` | `fliperos.on("notice" / "library" / "art" / "scraped" / "credit" / "music")` |
| leave | `boxes.js` | `fliperos.exit()` |

## The rules of the tube

- The page is **320x240** CSS pixels (**240x320** on a vertical monitor);
  FliperOS scales it to the tube with sharp pixels. Use whole pixels.
- The tube hides a little of every edge: keep text inside `--safe-x` and
  `--safe-y` (16 and 10 pixels; 10 and 16 vertical).
- Pixel fonts look right at their size (Press Start 2P at 8 or 16 px).
- Animate in **steps** (`steps(n)` in CSS): smooth sub-pixel motion blurs on a
  CRT. Esqueleto's animations all use steps.
- Text that does not fit **runs** (side to side), never cut for good:
  `runIfLong()` in `state.js` and `span.run` in the CSS.
- The browser is **Chromium 87** (Qt WebEngine 5.15): no `:has()`, no
  `aspect-ratio`, no container queries, no CSS nesting.
- **Memory**: never build all the games of a system. Build the rows on screen,
  and call `fliperos.library.window(games, first, last)` every time they change
  (see `views.js` draw()).

## Tags, systems and developers

Everything Esqueleto shows about a game, a system or a company is decided in
one file, `js/catalog.js`, so it is the place to start when you want to show
more, show less, or show it differently. It has three parts.

### Systems

**What FliperOS knows.** Each system from `fliperos.library.categories()`
carries, besides `key`, `name`, `arcade`, `platform` and `count`, a `system`
object with what FliperOS knows about it (from the systems table the image
already has for its system logos; `null` for a group of your own games):

| Field | What it is | Example |
| --- | --- | --- |
| `type` | `arcade`, `console`, `computer`, `handheld`, `pinball`, `collection` or `other` | `arcade` |
| `maker` | who made the hardware (`Various` for collections like MAME) | `Sega` |
| `year` | when it came out, or `null` | `1998` |
| `label` | its full name | `Naomi` |
| `short` | a short code | `NAOM` |
| `display` | `crt` or `lcd` | `crt` |
| `resolution` | `[width, height]` of its picture, or `null` | `[256, 224]` |
| `vertical` | a vertical screen | `false` |
| `media` | `rom` (cartridges, boards), `disc`, `folder`, `file` | `rom` |
| `control` | its usual control | `joystick (8-way)` |
| `controllers` | how many controllers it takes | `4` |

FliperOS finds it by the name on screen, that name without its parentheses,
the aliases the Setup writes for each folder, the folder and the platform; a
few the table lacks are filled in by FliperOS itself.

**Esqueleto's ten kinds.** `systemKind()` turns that into one of this theme's
kinds; each has an emblem, `icons/sys-KIND.svg`:

| Kind | Emblem | When |
| --- | --- | --- |
| `cabinet` | an arcade cabinet | `type` arcade and a collection: MAME, HBMAME, FBNeo, the Arcade list, `maker` Various |
| `board` | a circuit board with chips | `type` arcade otherwise: Naomi, Atomiswave, Model 2, Model 3, Chihiro, System 2x6, Hikaru |
| `console` | a game pad | `type` console on cartridges |
| `disc` | a disc | `type` console with `media` disc: PlayStation, Saturn, Dreamcast, GameCube |
| `handheld` | a handheld with its screen | `type` handheld |
| `computer` | a monitor and a keyboard | `type` computer |
| `pinball` | a ball and a flipper | `type` pinball |
| `pc` | a tower and a monitor | a folder named like Windows, Wine or PC games |
| `engine` | a gear | OpenBOR, ScummVM, PICO-8, TIC-80, LÖVE, EasyRPG, Solarus, Ikemen, M.U.G.E.N |
| `group` | a folder of discs | a group of your own games, or anything else |

**Its colour.** `systemHue()` makes a hue (0 to 359) from the folder's key, so
a system always has the same colour and two systems rarely share one. The
logo (`systemBadge()`, drawn by `.badge` in `style.css`) is the emblem painted
in that hue through a CSS mask, and the name in a gradient of the same hue.
The banner adds `systemLine()`: who made it, the year and the full name
("SEGA - 1998 - NAOMI").

**Change it.**
- One system: `SYSTEM_OVERRIDES` at the top of the SYSTEMS part takes, by the
  folder's key, a `kind`, a `hue` and a `name` for the logo.
- A new kind: draw its emblem in `EMBLEMS` of `tools/themes/esqueleto-art.py`
  (13x13, `#` for a pixel), run the script, add the kind to `KINDS` and a rule
  in `systemKind()`.
- Other emblems: change the drawings and run the script again; the emblems
  are white and take their colour from the CSS.
- The FliperOS logos instead: `fliperos.library.systemLogo(cat)` is the address
  of FliperOS's picture of the system's name, for an `<img>`; and
  `fliperos.library.systemIcon(cat)` the icon of its emulator.

### Tags

`TAGS` is a table, one line per tag, in the order they are shown. A line is
`{id, icon, text(game, ctx)}`: `text` gives the tag's words, or `null` when the
game has none, so a game shows only the tags it has. `gameTags(game, ctx,
only)` makes the list; `fillTags()` in `js/side.js` draws it.

The game's fields come from `fliperos.library.games()`. `ctx.recent` is the
list of the last games played and `ctx.cheevos(game)` its RetroAchievements
(`{have, total}`, or `null`).

| Tag | Icon | From | Example | Shown when |
| --- | --- | --- | --- | --- |
| `genre` | `genre` | `category` before the `/` | FIGHTER | the game has a category |
| `subgenre` | `genre` | `category` after the `/` | VERSUS | the category has two parts |
| `players` | `players` | `players` | 2P SIM | known |
| `lightgun` | `lightgun` | `control` with "gun" | LIGHTGUN | a gun game |
| `control` | `control` | `control` | JOYSTICK (8-WAY) | known, and not a gun |
| `buttons` | `buttons` | `buttons` | 6 BUTTONS | known |
| `vertical` | `vertical` | `rotation` 90 or 270 | VERTICAL | a vertical game |
| `series` | `series` | `series` | STREET FIGHTER | known |
| `status` | `good` / `warning` | `status` | IMPERFECT | known (MAME's emulation status) |
| `region` | `region` | the title's or file's parentheses | JAPAN, USA / EUROPE | a region is written: `(Japan)`, `(World 910522)`, `(USA, Europe)`, `(JP)`, `(U)` |
| `clone` | `clone` | `cloneof` | CLONE OF SF2 | a clone |
| `folder` | `folder` | `folder` | HACKS | in a folder |
| `favourite` | `heart` | `favourite` | FAVOURITE | a favourite |
| `recent` | `recent` | `ctx.recent` | RECENT | among the last played |
| `played` | `played` | `played` | PLAYED 12X | played at least once |
| `time` | `time` | `playtime` (seconds) | 3H 25MIN | played more than 30 s |
| `trophies` | `cheevos` | `ctx.cheevos()` | 12/40 | it has achievements |
| `online` | `glove` | `ctx.online()` (`fliperos.sonar.marks`) | 3 PLAYING ONLINE | the SONAR is on and the game plays online |
| `dmd` | `dmd` | `dmd` | DMD SCORE | it has a live score on the DMD (ArcadeDMD) |
| `video` | `video` | `art` has `v` | VIDEO | it has a preview video |
| `history` | `text` | `art` has `t` | HISTORY | it has a text |

**Change them.**
- Add a tag: a line in `TAGS`. If it needs a new picture, draw it in `ICONS`
  of `tools/themes/esqueleto-art.py` (9x9, in its own colour) and run the script.
- Take one out, or reorder them: delete or move its line.
- Fewer in one place: `fillTags(list, game, ["genre", "players"])` shows only
  those, in TAGS order. SHOWCASE does that.
- In two lines: `fillTags(list, game, null, true)` puts the game's own tags on
  one line and the person's (`YOU` in `js/side.js`: favourite, recent,
  played, time, trophies, video, history) on the next; a line longer than the
  panel runs sideways (`runIfLong`). LIST does that, so the synopsis below
  keeps five lines. Without `true` they wrap, as many lines as they need.
- Colour: each tag has the class `tag-ID` (an `<li>`, or a `<b>` inside a
  line); `style.css` colours them by group (what the game is, how it plays,
  where it comes from, what the person did with it).
- The region words are in `REGIONS`: add a country or a code there.

### Developers

The footer shows the year and, for each company in the game's
`manufacturer`, a logo of Esqueleto's own: `makerBadge(name)`.

- **The companies**: `makers()` splits "Arc System Works / Sega" (by `/`, `,`,
  `&`, `+`, "and") into two, at most two, and drops parts that are only
  "Co.", "Ltd.", "Inc." and the like (`NOISE`).
- **The name shown**: `makerName()` drops those words too: "Capcom Co., Ltd."
  becomes CAPCOM, "Data East Corporation" DATA EAST.
- **The monogram**: the short name people use, from `MONOGRAMS` (SNK, CP for
  Capcom, NC for Namco...); else the initials of the words (Arc System Works:
  ASW, Nintendo of America: NOA), or the first two letters of a one-word name.
- **The shape and the colour**: from the name, so a company always looks the
  same: a circle, a shield, a diamond, a hexagon or a square (`SHAPES`, drawn
  by `.maker .mono.shape-*` in `style.css`), and a hue of its own.

**Change it.** Add a company to `MONOGRAMS` to choose its letters; add a word
to `NOISE` that should not count as a name; change the shapes in `style.css`.
To use pictures instead (only ones you may share): put
`icons/makers/NAME.svg` in the theme and, in `makerBadge()`, an `<img>` with
that address, the monogram when there is none (the image's `onerror`).

## Recipes

### Change the colours, or add a palette

All colours are CSS variables, set per `body[data-colors]` at the top of
`style.css`. Copy a block, change the values and the name, and add the name to
`COLORS` in `js/fx.js`: it shows up in Tab > Theme options > COLORS.

### Add a background

Backgrounds are pure CSS on `#bg .layer`, per `body[data-background]` (end of
`style.css`). Write a block for your name and add it to `BACKGROUNDS` in
`js/fx.js`.

### Add a transition between systems

`transition()` in `js/fx.js` sets `#stage` to `tr-NAME from-left|from-right`.
Write the `@keyframes` and the `#stage.tr-NAME` rule in `style.css`, and add the
name to `TRANSITIONS` (and `TRANSITION_NAMES`) in `js/fx.js`.

### Add a view

1. Add its markup to `index.html` (a `<main class="view" hidden>`).
2. In `js/views.js`: add its name to `VIEWS`, a `drawYours()` that builds only
   what is on screen, and its range in `onScreen()` and `page()`.
3. Call it from `draw()`, and say where its video plays (the `holder`).
4. Style it in `style.css`. Tab > VIEW and Start pick it up from `VIEWS`.

### Add a line to Tab > Theme options

In `openMenu()` (`js/main.js`) add an item: `{key, label, values: [[value,
"TEXT"], ...], value}` for a choice, or `{key, label, action: true}` for a line
that closes the menu and comes back in `r.action`. Apply it in `onOption()` and
keep it with `saveSettings()`. Values that fit side by side are shown as chips;
more become one chip with arrows. The Tab menu itself (game and frontend
options) is FliperOS's and is the same in every theme.

### Make the game menu yours

`fliperos.menu.items(game)` gives the items (always the same as FliperOS's);
`openGameMenu()` and `drawCtx()` in `js/boxes.js` draw them, and `ctxAct()`
answers the buttons. Change the look in `style.css` (`#ctx`, `.box-list`), the
icons in `icons/`, the effects in the `press` and `spin` keyframes. If you would
rather use the FliperOS game menu as it is, call `fliperos.menu.game({game})`
instead: on PLAY it closes with `{action: "play", frame}` and the animation of
opening the game is yours.

### Your own animation for opening a game

`launch()` in `js/fx.js`: Esqueleto adds `launching` to `<body>` (the
`@keyframes launch` in `style.css`), then calls `fliperos.launch(id)`.

### Your own sounds and music

List them in `theme.json`: `"sounds": {"move": "sounds/move.wav", ...}` (any of
move, enter, back, open, close, alert) and `"music": ["music/a.ogg"]` (its folder
plays). One song that should play over and over: add `"music_loop": true`, and
the NOW PLAYING bar shows once instead of at each new start. With **Theme sounds** on (Tab > Theme options, on by default) they play
instead of the FliperOS ones, at the volumes of Frontend sounds; Frontend sounds
shows which ones the theme replaces. Esqueleto's are made by
`tools/themes/esqueleto-audio.py`: change an instrument or the melody there and
run it.

### Your own icons and system logos

The icons and emblems are SVG pixel art drawn as text in
`tools/themes/esqueleto-art.py`; edit a drawing and run it. The system logos,
the tags and the companies' logos are all in `js/catalog.js`: see
[Tags, systems and developers](#tags-systems-and-developers).

To use FliperOS's pictures of a system instead, as LOGOS > CLASSIC does,
put `fliperos.library.systemLogo(category)` (the written logo, a transparent
PNG) and `fliperos.library.systemIcon(category)` (its emulator's icon, or
`null`) in an `<img>`; see `systemBadge()` in `js/catalog.js`. Keep a text
fallback in `onerror`: a system FliperOS has no logo for gets none.

### More pictures of a game: title screen, fanart

`game.art` has a letter for each picture the game has: `s` snap, `b` box, `l`
logo, `m` marquee, `d` DMD, `i` title screen, `f` fanart, `v` video, `t` text.
`picture(g, kinds)` in `js/side.js` takes the first one the game has, from
the window; SHOWCASE asks for `["fanart", "snap", "box", "title"]`, so a game
with fanart gets it behind. Name every kind you show in the `kinds` of
`fliperos.library.window()` (`views.js` draw()), or the window will not keep
it ready.

### The placeholder: a video or a picture

A game with no picture, or one whose file does not open (a broken download,
an HTML page saved as `.png`), shows the placeholder instead of a broken
image. Its file is named once, `PLACEHOLDER` in `js/side.js`:

```js
export const PLACEHOLDER = "../placeholder/no-picture.webm";   // a video
export const PLACEHOLDER = "../placeholder/no-picture.png";    // or a picture
```

A video (WebM or MP4) plays in a loop, without sound; a picture (PNG, GIF,
JPG, WebP) is shown as it is, and an animated GIF moves. `showPicture()` in
`js/side.js` puts it in the box: hidden while the game's picture is there,
shown when there is none or when its `<img>` fires `error`. The small boxes
(the TILES grid, the SHOWCASE shelf) show the game's name instead, with
`smallPicture()`: one video per tile would cost too much.

Keep it small, like the rest of the tube (Esqueleto's is 128x96, 2 s, about
100 KB). Esqueleto's was made with ffmpeg: a dark background, grey noise at
22 %, a blue bar rolling down and the text in Press Start 2P:

```
ffmpeg -f lavfi -i "color=c=0x050818:s=128x96:r=30:d=2" \
  -f lavfi -i "nullsrc=s=128x96:r=30:d=2,geq=lum='random(1)*255':cb=128:cr=128" \
  -filter_complex "[1]format=rgba,colorchannelmixer=aa=0.22[n];[0][n]overlay,\
drawbox=x=0:y='mod(t*48,112)-16':w=128:h=10:color=0x3048a8@0.35:t=fill,\
drawbox=x=14:y=37:w=100:h=22:color=0x101850@0.9:t=fill,\
drawbox=x=14:y=37:w=100:h=22:color=0xe8e8f8:t=1,\
drawtext=fontfile=fonts/PressStart2P-Regular.ttf:fontsize=8:text='NO PICTURE':\
fontcolor=0xffd040:x=(w-tw)/2:y=44:enable='lt(mod(t\,1)\,0.7)'" \
  -c:v libvpx -crf 10 -b:v 400k -auto-alt-ref 0 -an placeholder/no-picture.webm
```

### Other cabinets, discs and FliperOS's screens

`js/link.js` has all of it, with the SDK calls in its comments
(`fliperos.link`, `fliperos.media`, the `parties`, `media` and `flow`
events). FliperOS does the network, the drives and the waiting; the theme
only shows them:

- `linkItems()` turns `fliperos.link.options(id)` into game menu items, and
  `linkPick()` calls `fliperos.link.join` or `fliperos.link.host`. To show
  them your own way, change `linkLabel()` and the `link`/`party` icons.
- The list's marks are classes on the `<li>` (`mark-link`, `mark-net`,
  `mark-playing`), drawn in `style.css`; ON THE NETWORK is a header in
  `build()` (`js/data.js`).
- `drawFlow()` fills the `#flow` box from the screen's state: every screen
  has `title`, `lines`, `buttons` and `progress`, so one simple box shows
  them all; `OWN` adds what a kind has of its own (the room's seats, the
  disc's tiles, the emulator list). Give a kind a look of its own by adding
  it to `OWN` and styling `#flow[data-kind="KIND"]`. The table of kinds and
  their fields is in the wiki's Themes page.

To try it without another cabinet or a drive, open the theme in a PC browser
(below): `fliperos.flow.act()` sends your keys to the open screen there.

### Commercial mode

With commercial mode on, `boot.commercial` is `true` and `boot.credit` the
seconds of play left. The `credit` event comes when a coin goes in (`ev.coin`,
`ev.left`) and when a game is refused for lack of time (`ev.nag`):
`drawCredit()` in `js/fx.js` and the handler in `js/main.js` show the time and
a blinking INSERT COIN. FliperOS itself refuses the game without time; the
theme only shows it.

### Fonts

Put the font file in `fonts/` with its licence beside it, and declare it with
`@font-face` in `style.css` (a path relative to the CSS). Share only fonts you
may share (SIL OFL and similar).

The cabinet also has the classic frontend's fonts, to use without bringing a
copy: `@font-face { font-family: "Classic"; src: url("/fonts/PressStart2P-Regular.ttf"); }`
(and `/fonts/DejaVuSans-Bold.ttf`). Esqueleto brings its own, so its look does not
depend on the cabinet's files.

### A vertical monitor

`"vertical": true` in `theme.json` says the theme works at 240x320; the
`@media (orientation: portrait)` block at the end of `style.css` rearranges it.

### Try it on a PC

The web panel's **theme simulator** (Setup > Games > Themes > Theme simulator)
opens Esqueleto with made-up games and every state a switch away: a game
without a picture, the link's waiting room, a disc's card, commercial mode, a
vertical monitor. Its editor changes `style.css` as you type (the page follows
at once) and the JavaScript and HTML (the page opens again); **Save on the
cabinet** copies Esqueleto to a theme of yours with the changes. On the
cabinet, `fliperos.log(text)` writes to `/opt/fliperos/logs/fliperos-ui.log`,
where the page's errors go too, and saving a file in `~/themes/<id>/` reloads
the frontend.

### Make it yours and share it

Copy the folder to `~/themes/<your-id>/` (or the Copy button of Setup >
Frontend > FliperOS frontend > HTML themes), change `id` and `name` in `theme.json`, edit away. To share it, `fliperos-theme pack ~/themes/<your-id>` (on the
cabinet, in `/opt/fliperos/bin`) makes `<your-id>.fliperos-theme.zip`; dropping
it in anyone's `themes` folder installs it.
