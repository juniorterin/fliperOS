The [FliperOS frontend](FliperOS-frontend.md) can be drawn by a **theme**: a folder with HTML, CSS and JavaScript that the cabinet opens in a small built-in browser (Qt WebEngine, the graphics card draws it, no desktop). Anyone can make one and share it as a `NAME.fliperos-theme.zip`. This is **beta**. The classic frontend stays, and it opens by itself when a theme does not.

FliperOS comes with **Esqueleto**, the example theme: it does everything the default theme does (three views, groups, clones, filters, the game menu, transitions, letter mode, attract mode, music) in a 16-bit look of its own, with its own icons, system logos, fonts, sounds and music. It is the starting point for your own theme: it uses every part of the SDK, each explained where it is used, and its `README.md` is a tour with recipes (a palette, a background, a transition, a view, a Tab option, your own sounds and icons).

## Turning it on

The HTML themes are the default. A machine with 2 GB of memory or less opens the classic frontend instead, as the Qt WebEngine is too heavy there. Choosing **FliperOS frontend** in **Setup > Frontend** asks which one, **HTML themes** or **Classic** (lighter, good for machines with few resources), on any machine, and then opens the theme gallery. In the [web panel](Web-panel.md) it is **Setup > Games > Themes**. It counts the next time the frontend or the Matchmaker opens.

The engine needs the Qt WebEngine packages. They come with the ISO and with the System Update. Without them the Setup skips the question: only the classic one runs.

## Installing a theme

Any of these installs it:

- **Drop the zip in the `themes` folder.** Over the network it is the `themes` share (`\\fliperos\themes`), or `~/themes` on the cabinet. It installs by itself in a few seconds, into `themes/<id>/`, and the zip goes away. A zip still being copied is left alone until it is complete.
- **Send it from the web panel**, in Setup > Games > Themes: send or drag the zip, and it installs at once.
- **Double-click it on the [desktop](Desktop.md).**
- The **Install** button of the theme gallery (**Setup > Frontend > FliperOS frontend > HTML themes**) does the drop at once.

Installing does not switch to the theme. Choose it in the frontend, in **Tab > Frontend options > Theme** (left and right go through the installed themes, button 1 switches), in the theme gallery of **Setup > Frontend > FliperOS frontend > HTML themes** (each theme with its picture, version, author and description; FliperOS first) or in the web panel. Choosing a theme there turns the HTML engine on. A new version of a theme replaces the old folder whole; the theme's settings stay.

## The Tab menu

**Tab** opens the FliperOS menu, and it is the same in every theme: **Game options** (classify, rename, scrape, hide and delete the game), **Theme options** and **Frontend options** (the theme, clones, folders, hidden games, controls, sounds, the power button, commercial mode and the minutes per coin), with the same screens behind them. Only the lines of **Theme options** change from one theme to another: each theme lists its own.

## Theme options

Each theme has its own options, in **Tab > Theme options**, kept for that theme: in the default theme, **View** (list, full screen or grid), **Transition** (the animation of each view) and **Theme sounds**. With **Theme sounds** on (the default), the sounds the theme brings play instead of the ones in **Tab > Frontend options > Frontend sounds**, and its music instead of the frontend music; the volume of each sound is still the one set there. Frontend sounds shows the sounds the theme is replacing (THEME: and the file name). A theme without sounds of its own says NONE.

A zip that is refused stays in the folder with a `NAME.fliperos-theme.zip.erro.txt` beside it, saying why (in Portuguese and English). The web panel shows the reason too, with a button to remove the zip. A refused zip is not tried again until it changes.

To uninstall, delete the theme's folder in `themes`, or use the **Delete** button of the theme gallery or the web panel. The themes that come with FliperOS cannot be deleted.

## Making a theme

**New to themes?** The [Theme tutorial](Theme-tutorial.md) builds a handheld-style theme from an empty folder, step by step: a home screen of systems with a SETTINGS gear, and the games in a row of pictures.

The quickest start: the **Copy** button of the theme gallery (**Setup > Frontend > FliperOS frontend > HTML themes**), pick Esqueleto and give it a name. The copy goes to `themes/<your-name>/`, and you can edit it over the network with any text editor. Choose it in the same gallery.

While your theme is on screen, **saving a file reloads it** on the cabinet in a few seconds, at the same place in the list.

### The theme simulator

**Web panel > Setup > Games > Themes > Theme simulator** opens a theme on a PC, with made-up games, and its files in an editor:

- **States.** Switches for what the page can be asked to show: the monitor (horizontal or vertical), the games with or without a picture (or with a broken picture file), a logo, a video, a text, their data, as favourites or recent games, with achievements (for every game, or for one you pick); the RECENT and FAVOURITES groups, folders and clones; systems without their written logo; another cabinet on the network with link marks and open parties; a drive with a disc; commercial mode with time or without. Buttons press the controller's buttons (the game menu, filters, the view, the Tab menu, letter mode...), open each of FliperOS's screens (the link's waiting room, the copy, the disc's card, the delete question...) and send the events (a notice, a new track, a coin). A switch that changes the games opens the page again, at the same game.
- **Preview.** The theme's page as the tube shows it, with a controller below it (or the keyboard: arrows, Enter for button 1, Backspace for button 2, Tab, S for Start, F for favourite). Hover a part to see its name; click it to write a CSS rule for it. **Scanlines** draws the tube's lines over it.
- **Editor.** Every text file of the theme. A CSS change shows at once; an HTML, JavaScript or JSON change opens the page again. CSS completion knows the page's ids and classes, JavaScript completion the SDK; a colour square before each colour opens a colour picker; the editor warns about syntax errors, CSS the cabinet's browser does not know and addresses outside the cabinet. The parts the CSS rule under the cursor selects light up in the preview. **Elements** lists the ids and classes the page has now; **Files** lists the theme's files and takes pictures, fonts, sounds and videos dropped on it.

The changes are kept in that browser until **Save on the cabinet** writes them to the theme (a theme that comes with FliperOS is copied to `themes/` first, with the name you give). **Download .zip** makes the theme's zip with the changes. The theme's code runs in the simulator as on the cabinet, closed in: it never reaches the web panel (see [Security](#security)).

### With Claude

The copy comes with a **Claude skill** for making themes, in the hidden folder `.claude/skills/fliperos-theme/` of your theme. It teaches Claude this page, the rules of the tube (320x240, crisp motion, no internet, memory) and a checklist, so you can just say what you want ("a list on the left like a VHS menu, green on black") and look at the result on the cabinet.

- **Claude Code**: open your theme's folder (the `themes` share, `\\fliperos\themes\<your-name>`) and ask. The skill is found by itself.
- **Claude Code, from the internet**: the skill is also in the FliperOS repository. Open Claude Code in the folder where you want the theme (your theme's folder in the `themes` share, or an empty folder on your PC) and paste this. It installs the skill and starts it at once; change the last two lines to the theme you want:

  ```
  Install the fliperos-theme skill from GitHub and run it:
  1. Download
     https://raw.githubusercontent.com/juniorterin/fliperOS/main/fliperos-setup/gui/theme-skill/fliperos-theme/SKILL.md
     to ~/.claude/skills/fliperos-theme/SKILL.md
  2. Download
     https://raw.githubusercontent.com/juniorterin/fliperOS/main/fliperos-setup/gui/theme-skill/fliperos-theme/references/themes-api.md
     to ~/.claude/skills/fliperos-theme/references/themes-api.md
  3. Run the /fliperos-theme skill now. If it is not listed yet, read the
     SKILL.md you just saved and follow it from Step 0.
  4. With it, make me a FliperOS theme in this folder: a list on the left
     like a VHS menu, green on black, with the game's picture on the right.
  ```

  The skill stays installed: next time, type `/fliperos-theme` followed by what you want, or just ask for a FliperOS theme.
- **claude.ai** or the Claude app: zip the `fliperos-theme` folder from `.claude/skills/` and add it in **Settings > Capabilities > Skills**; then upload or paste your theme's files.
- A theme that did not come from a copy gets it with `/opt/fliperos/bin/fliperos-theme skill ~/themes/<id>`.

The skill **updates itself**: each time it is used, it first fetches its newest copy from the repository and, if it changed, replaces itself (in Claude Code) or follows the new text (in claude.ai). Without internet it goes on with the copy it has. The skill stays out of the zip when you share the theme.

A theme is a folder:

```
neon/
├─ theme.json
├─ frontend/
│  ├─ index.html
│  ├─ style.css
│  └─ main.js
├─ preview.png
└─ snd/move.wav
```

To share it, zip the folder. The zip may have `theme.json` at the top or everything inside one folder, as a zip made by right-clicking the folder does. On the cabinet, `/opt/fliperos/bin/fliperos-theme pack ~/themes/neon` makes the zip and checks it the same way the installer does.

### theme.json

```json
{
  "id": "neon",
  "name": "Neon",
  "version": "1.0",
  "author": "Your name",
  "api": 1,
  "parts": { "frontend": "frontend/index.html" },
  "screen": "320x240",
  "vertical": false,
  "sounds": { "move": "snd/move.wav" },
  "music": ["music/a.ogg"],
  "music_loop": false,
  "intro": "intro.mp4",
  "preview": "preview.png",
  "description": { "en": "Bright and loud.", "pt": "Claro e barulhento." }
}
```

| Field | What it is |
| --- | --- |
| `id` | The folder name on the cabinet: lowercase letters, digits and `-`, up to 40. Not `fliperos` (the default theme). A theme with the `id` of one that comes with FliperOS takes its place. |
| `name`, `version`, `author` | Shown in the Setup and the web panel. |
| `api` | The SDK version the theme was written for. Today it is `1`. A newer number is refused until the cabinet is updated. |
| `parts` | The pages of the theme: `frontend` and `matchmaker` (the [FliperOS Matchmaker](#the-matchmaker-part)). A theme without the `matchmaker` page opens the default theme's one there. The Setup menu always looks the same. |
| `screen` | `320x240` (default): the page is 320x240 and the cabinet scales it to the tube with sharp pixels. `fit`: the same on the tube and on a vertical monitor, but on a flat LED or LCD screen (Video Setup) the page is 240 lines high (270 on a 1080 screen) and as wide as the screen at that scale, from 240 to 640 pixels (480x270 on a 1920x1080 TV, 426x240 on 720p or 4K), scaled up by a whole number with sharp pixels; `boot.screen.fit` says so and `boot.screen.width`/`height` give the size. `native`: the page is the size of the screen mode. |
| `vertical` | `true` if the theme also works on a [vertical monitor](Monitors.md), where the page is 240x320. Without it, a vertical cabinet opens a theme that does (Esqueleto). |
| `sounds` | Your sounds for the events `move`, `enter`, `back`, `open`, `close` and `alert`. With the theme's **Theme sounds** option on (the default) they play instead of the frontend sounds, at the volume set in Frontend sounds. |
| `music` | Background music: with **Theme sounds** on, the folder of these files plays instead of the frontend music. |
| `music_loop` | `true`: the track that starts plays over and over (a theme with one looping song), and the `music` event, the NOW PLAYING bar, comes only once, not each time it starts again. Default `false`: one track after another, NOW PLAYING for each. |
| `intro` | The theme's intro video (WebM or MP4). When the **Intro video** is on (Setup > Frontend, or **Tab > Frontend options > INTRO VIDEO**), this video plays instead of the one from the `media/fliperos-intro` folder. The INTRO VIDEO row then says THEME. Any button skips it. FliperOS plays it over the whole page when your theme calls `fliperos.ready()`, only on the first opening of the session. A theme with its own opening animation sets `fliperos.intro.auto = false` before `ready()` and calls `await fliperos.intro.play()` when its page is all drawn; the promise resolves when the video is over (at once without one), so the next screen comes with no wait. |
| `preview` | A picture of the theme (PNG, JPEG, GIF or WebP, ideally 320x240), shown in the web panel. |
| `description` | A line or two, per language. |

### The rules

- **No internet.** The page can only load files from its own theme and from the cabinet's SDK. Every other address, on the internet or on your home network, is blocked. Fonts, pictures and libraries go inside the theme.
- **Safe code.** The installer reads the theme's code and refuses what only malware needs (see [Security](#security)).
- **Only web files:** html, css, js, json, txt, md, png, jpg, gif, webp, svg, ico, bmp, ttf, otf, woff, woff2, wav, ogg, mp3, opus, flac, webm and mp4. Hidden files and folders (`.git`) are left out. No links, no passwords on the zip.
- **Up to 300 MB and 4000 files.**
- **The browser is Chromium 87** (Qt 5.15). Modern JavaScript works (modules, async, classes). These CSS features do **not**: `:has()`, `aspect-ratio`, container queries and nested CSS.
- **The controls guide shows the person's own buttons.** Wherever the theme shows a button (the guide, a footer, a hint), it draws it as the person set up the cabinet, read from `fliperos.controls()` (see [Sound, settings and news](#sound-settings-and-news)): the panel or the joypad in use (`kind`), the panel layout chosen (`panel`, `count`) with each button in its place (`where`, from Buttons layout), the button each function is on (`binds`, from Frontend controls) and, on a joypad, its drawing and names (`pad`, `joy_names`, `roles`). Never a fixed picture or a fixed "B1": the person who moved START or uses a 4-button panel sees the guide of their cabinet. Read it again after the Tab menu closes (Frontend controls may have changed it).
- **Call `fliperos.ready()` within 8 seconds** of opening. Without it FliperOS thinks the theme is broken and opens the next one: your choice, then the default, then the classic frontend.

### Your screens, your way

The theme decides what screens there are and what each button does on each of them. FliperOS gives the data, the buttons and the actions, never a layout. A handheld-style home with icons, a system page and a list of ROMs; a carousel; the systems down the side and the games across: all of them are the same lists drawn another way.

- **The directions are yours.** `fliperos.input.on` gives `up`, `down`, `left`, `right` and the buttons; the theme moves through whatever it shows. It can let the person choose too, with a line of its own in Theme options (ROW or COLUMN, say), kept with `fliperos.settings`.
- **A settings icon is the Tab menu.** An icon or a row that calls `fliperos.menu.open()` opens the same menu as Tab. Without a game under the cursor, pass `game: null` (see [The Tab menu](#the-tab-menu)).
- **These stay the same in every theme**, and the theme only opens or shows them: the Tab menu, the game menu, [FliperOS's screens](#link-party-and-physical-media) (the link's waiting room, a disc) and the 3-second Esc that always leaves. The system settings (video, sound, network) stay in the Setup, outside the theme; `fliperos.exit()` closes the frontend and goes back to FliperOS's menu.

The [Theme tutorial](Theme-tutorial.md) does all of this, with systems in a column and the games in a row.

## The SDK

Every theme loads the cabinet's SDK and talks to FliperOS only through it:

```html
<script src="/sdk/fliperos.js"></script>
<script src="main.js"></script>
```

```js
fliperos.start().then(async boot => {
  const systems = await fliperos.library.categories();
  const list = await fliperos.library.games(systems[0].key);
  draw(list.items);
  fliperos.ready();
});

fliperos.input.on(ev => {
  if (ev.type !== "press") return;
  if (ev.action === "down") move(1);
  if (ev.action === "b1") fliperos.launch(current().id);
});
```

### Starting

`fliperos.start()` connects to the cabinet and gives `boot`:

| Field | What it is |
| --- | --- |
| `api` | The SDK version of the cabinet (`1`) |
| `part` | `frontend` |
| `theme` | `{id, name, version, settings}`: `settings` is what the theme saved with `fliperos.settings.set` |
| `screen` | `{width, height, vertical, orientation, native, fit}`: 320x240, or 240x320 on a vertical monitor (`orientation` says which way it turns); `native` when theme.json asks for `"screen": "native"`; `fit` when theme.json asks for `"screen": "fit"` and the screen is a flat one, and then `width` and `height` are the page's size (480x270 on a 1920x1080 TV) |
| `lang` | The language of the cabinet (`en`, `pt`...) |
| `version` | The FliperOS version |
| `state` | What the theme saved before the last game (see below) |
| `returned` | The id of the game that just closed, or `null` |
| `problem` | Why the last game did not open, or `null`: given once. FliperOS draws the window with the reason and a QR code for the log over any theme, as soon as the page is back, so a theme has nothing to do with it |
| `first` | `true` on the first page of this frontend session, `false` when coming back from a game: the default theme shows the controls guide only then |
| `radar` | The SONAR, FliperOS's online radar (the frontend's bridge to the Matchmaker): `available`, `on`, `lit` (the online ids of the games someone is playing online now), `players` (`{online id: people playing it now}`, for the lit ones), `notice` (a party opened in one of the person's favourites, or `null`) and `local` (a party opened by a cabinet on the local network, or `null`); the `radar` event brings it again when it changes. FliperOS asks the question and draws the notice bar over any theme (see [The SONAR](#the-sonar)); FliperOS reads START held on the notice and opens the Matchmaker in that party. The gloves on the games that play online are the theme's: `fliperos.sonar.marks()` |
| `controls_first` | `true` until the person has gone through **Frontend controls** once: the default theme opens it (`fliperos.menu.controls()`) before the guide, the first time, as the classic frontend does |
| `frontend` | What the classic frontend keeps in `frontend.json`, so a theme can open where it was and follow the Frontend options: `mode` (the view), `category` and `game` (where the cursor was), `positions` (the cursor in each system), `filters` and `control_filters` (each system's filter and control type), `criteria` (the rest of each system's filter: `{q, crit, similar}`, see [The full filter](#the-full-filter)), `clones` (show clones), `folders` (group by folder), `transitions`, `power_exit`, `coin_minutes` |
| `commercial`, `credit` | Commercial mode is on, and the seconds of credit left (`null` when it is off) |
| `sounds` | The Frontend sounds state (see [Sound](#sound-settings-and-news)) |
| `link`, `media`, `flow` | The network for playing with other cabinets, the CD/DVD drives and cartridge readers, and the FliperOS screen open now (see [Link, party and physical media](#link-party-and-physical-media)) |

`fliperos.ready()` says the first screen is drawn.

The screen is always the same 320x240 page, whatever the tube shows (240p, 480i, 31 kHz, a 1280x480 Intel mode): FliperOS scales it with sharp pixels, turns it for a vertical monitor and applies the anti-flicker, colour and scanline settings. A theme never needs to know the video mode.

### Controls

`fliperos.input.on(fn)` gets every button, already translated by [Button mapping](Button-mapping.md) and [Frontend controls](Frontend-controls.md), from joysticks and the keyboard alike. `ev.type` is `press` or `release`; `ev.action` is one of:

| Action | Meaning in the default theme |
| --- | --- |
| `up` `down` `left` `right` | Move. Held, they repeat faster and faster: `ev.repeat` is true, `ev.held` the seconds held and `ev.count` the repeats |
| `b1` | Choose, play |
| `b2` | Back |
| `b3` `b6` | Page up and down |
| `b4` | Favourite |
| `b5` | Filters |
| `start` | Change the view |
| `tab` | Options |
| `coin` | Insert coin |
| `esc`, `delete`, `backspace`, `char:X` | Only from a real keyboard. `char:X` comes while `fliperos.input.text(true)` is on |

`fliperos.input.held("b1")` says for how many seconds a button has been held (or `null`). `fliperos.input.off(fn)` stops a function from getting them. `fliperos.input.repeat` holds the numbers of the repeat (`{first: 0.4, rate0: 6, rate1: 30, fast: 3}`: it starts after `first` seconds, at `rate0` a second, faster up to `rate1` at `fast` seconds; the same as the classic frontend), for a theme that repeats by itself. `fliperos.input.text(true)` turns typing on: the keyboard's letters come as `char:X`. `fliperos.input.press("down")` fakes a press on your page only, to try the theme in a PC browser without the cabinet's controls. Holding Esc on a keyboard for 3 seconds always closes the frontend, whatever the theme does.

**A mouse.** A USB mouse on the cabinet needs nothing from the theme: its left button comes as `b1`, the right one as `b2` and the wheel as `up` and `down`, the same actions as the controls, in every theme and in FliperOS's own screens. FliperOS draws its arrow over the page, at the page's pixel size: it shows when the mouse moves and hides after 3 seconds still, or at a button of the controls. Where the arrow is, the page gets a `mousemove` event (`clientX` and `clientY` in page pixels): use it to pick what is under the arrow, as the default theme does with the games of its list and its grid (the click then plays the one picked).

### The games

- `fliperos.library.categories(kind)`: the systems, `[{key, name, arcade, kind, group, platform, count, icon, logo, logo_key, system, emulator, recomp}]`. `kind` is the tab the system is under (`arcade`, `console` or `computer`) and `group` is `true` on an ALL tile, all of a tab's systems together (it comes first, only when the tab has two or more). Leave `kind` out for the ALL tab (every system); `"arcade"`, `"console"` or `"computer"` give one tab, and `"every"` gives every system with every tab's ALL tile. `fliperos.library.kinds()` gives the tabs, `[[kind, label, icon]]` with `all` first, or `[]` when every system is of one kind: the default theme draws them above its ribbon. `key` is the system's folder (`mame`, `batocera/snes`...), `count` its number of games (`null` until it was counted once), `icon` the name of its emulator's icon (`null` when FliperOS has none for it: draw your own or nothing) and `logo` the name of its written logo (both drawn by FliperOS: see [FliperOS pictures](#fliperos-pictures-fonts-and-libraries)); `logo_key` is the default theme's own logo file for it, only for that theme. `emulator` is the program that opens its games, `{key, name, core}`: `{key: "retroarch", name: "RetroArch", core: "snes9x"}`, `{key: "groovymame", name: "GroovyMAME", core: null}` (`core` only for RetroArch; `null` for a group of your own games or a program FliperOS does not know). `recomp` is `true` for a system whose games are recompiled to native code rather than emulated (Neo Geo Launcher, CPS-2 Recomp): the default theme puts a RECOMP tag on its tile. `system` is what FliperOS knows about it (`null` for a group of your own games): `type` (`arcade`, `console`, `computer`, `handheld`, `pinball`, `collection`, `other`), `maker` (who made the hardware), `year`, `label` (its full name), `short`, `display` (`crt` or `lcd`), `resolution`, `vertical`, `media` (`rom`, `disc`, `folder`, `file`), `control` and `controllers`. Esqueleto's `js/catalog.js` and README show what a theme can make of it: kinds of system, its own logos, every tag of a game, logos for the companies.
- `fliperos.library.games(key, filter, ctrl)`: `{key, generation, items, recent}`, without the hidden games. `filter` is a filter's name and `ctrl` a control type, both from `fliperos.library.filtersOf(key)` (leave them out for all the games). `recent` lists the ids of the last games played; `generation` changes whenever the lists change.
- `fliperos.library.filtersOf(key)`: the filter menu of a system, `{items, present, ctrls}`: all the filters, the ones that have games in this system, and the control types of its games (joystick, lightgun, wheel...). `fliperos.library.filters()` gives only the names of all the filters.
- `fliperos.library.all(key)`: every game of the system at once, as `games()` gives them, each one also with `x`, the other romlist fields the Setup's filters look at; `recent` has all the played games, the last one first. `fliperos.library.filterRules()`: the Setup's filters with their rules, `[{name, rules, sort_by, reverse, limit}]`. They are what [the full filter](#the-full-filter) needs.
- `fliperos.library.game(id)`: one game, plus `text`, its history (the start of the arcade-history the scrape saved, or `~/media/texto`).
- `fliperos.favourite(id, on)` adds or removes the star.
- `fliperos.launch(id)` plays the game. The page closes while it runs and opens again when it ends, with `boot.returned`. FliperOS checks first, as the classic frontend does: without credit in commercial mode it sends a `credit` event and the `INSERT COIN` notice; when something is missing to open the game (a Namco game still packed, a RetroArch core or an emulator not installed, a Sega Chihiro disc not prepared, a Neo Geo Launcher game not recompiled yet, the Wine of a Windows game not downloaded) it shows its progress bar first, as a [FliperOS screen](#link-party-and-physical-media), and the game opens when it ends. Whenever the game does not open at once, the page gets the `launch` event with `{opened: false}`: undo your opening animation there, or the bar stays hidden under it. To skip the animation from the start, ask `await fliperos.pending(id)` first: `true` when the game will stop at a bar, a question or INSERT COIN (the default theme then opens it without turning the TV off).

**A game** has these fields:

| Field | What it is |
| --- | --- |
| `id` | `SYSTEM:FILE`, the same everywhere in the SDK |
| `name` | The file (the MAME set, the ROM without its extension) |
| `system` | The system's `key` |
| `title` | The name to show (the file name when nothing better is known) |
| `favourite`, `played`, `playtime` | The star, how many times it was played and the seconds played |
| `art` | Letters for the media it has (below): `"sbv"` has a snap, a box and a video |
| `year`, `manufacturer` | When known. `manufacturer` may name several companies: `Capcom / Sega` |
| `players`, `buttons`, `control` | From MAME's lists and the ROM packs: `2P SIM`, `6`, `joystick (8-way)`, `lightgun`... |
| `category` | The genre, `Fighter / Versus` (genre / subgenre) |
| `cloneof` | For a clone, the `name` of its parent (the main set); empty for a parent. See [Clones and their parent](#clones-and-their-parent) |
| `rating` | The rating from the scraper, `"0"` to `"100"` as text (the default theme draws it as 0 to 5 stars: divide by 20); empty when the game has none |
| `rotation` | `90` or `270` for a vertical game |
| `folder` | The subfolder it is in (with Group by folder) |
| `series` | The series it belongs to |
| `status` | MAME's emulation status: `good`, `imperfect`, `preliminary` |
| `region`, `language` | When the list knows them, separated by commas: `Japan, USA`, `Ja,En` |
| `dmd` | `true` when the game has a live score for the DMD (an ArcadeDMD scene): the default theme shows a DMD chip on it. Not the same as the `dmd` picture below |

#### The full filter

The default theme's filter (the search, the criteria that hold together, SIMILAR GAMES) works in the page, so every letter of the search answers at once. `/sdk/gamefilter.js` is that logic without any drawing, for your theme to use: load it with a `<script>` and it gives `window.GameFilter`.

- `new GameFilter.Index(games, filters, group, systemOf)`: the games of a list, with the romlist's field names (`Name`, `Title`, `Year`, `Manufacturer`, `Category`, `Players`, `Buttons`, `Control`, `Rotation`, `Status`, `Series`, `Rating`, `Region`, `Language`, `CloneOf`, `Favourite`, `PlayedCount`), the answer of `filterRules()`, the tab of an ALL tile (`all`, `arcade`, `console`, `computer`; `null` for one system) and a function that gives a game's `{key, name, kind}`.
- `index.apply(state)`: the games that pass. A state is `{saved, q, crit, similar}`: `saved` is always `null` now (`GameFilter.clean()` turns the old Setup filters into `crit.played`), then the text of the search, `{criterion: value}` and the `key:name` of the game the others must be like. `GameFilter.clean({})` is an empty one.
- `index.rows(state)`: the criteria that separate something in this list; `index.values(state, criterion)`: `[[value, how many games]]`, counted with the other criteria on.
- `new GameFilter.Menu(index, state, game, wide)`: the default theme's menu: `act(button)` moves in it and `view()` gives what to draw.

The default theme's `frontend/app.js` (`openFilters`, `applyFilters`) is the example. To offer **SIMILAR GAMES** in the Tab menu, pass `similar: true` to `fliperos.menu.open()`; its answer then has `action: "similar"` when the person picks it.

#### Clones and their parent

FliperOS knows which game is the parent (the main set) of each clone, so a theme does not need a list of its own: `cloneof` holds the parent's `name` (`sf2ce` → `sf2`). For arcade systems it comes from MAME's lists; for consoles and computers the versions of one game (regions, revisions) get it too, with one version as the parent. Pictures and videos already fall back to the parent's (below).

What FliperOS leaves to the theme:

- **Grouping.** `games()` gives every game on its own row, parents and clones mixed. Putting the clones under their parent, or in a versions dialog, is the theme's work.
- **Show clones.** `games()` gives the clones whatever the person chose in Frontend options. Read `boot.frontend.clones` (and `r.frontend.clones` when the Tab menu closes) and leave them out yourself when it is `false`.
- **A clone without its parent.** A ROM folder may hold `sf2ce` without `sf2`. Treat a game as a clone only when its parent is in the same list, or it disappears. FliperOS does the same in the classic frontend and in a system's game count, which counts the parents only.

```js
const { items } = await fliperos.library.games(key);
const byName = new Map(items.map(g => [g.name, g]));
const isClone = g => g.cloneof && g.cloneof !== g.name && byName.has(g.cloneof);
const clonesOf = new Map();          // parent name -> [its clones]
for (const g of items) if (isClone(g)) {
  if (!clonesOf.has(g.cloneof)) clonesOf.set(g.cloneof, []);
  clonesOf.get(g.cloneof).push(g);
}
const showClones = boot.frontend.clones !== false;
const rows = items.filter(g => !isClone(g))
  .map(g => ({ game: g, clones: showClones ? clonesOf.get(g.name) || [] : [] }));
```

Esqueleto does this in `js/data.js` (the clones under their parent in LIST) and `js/boxes.js` (a versions box in TILES and SHOWCASE).

**Media.** `fliperos.library.media(game, kind)` gives the address of a game's picture, video or text, for an `<img>` or `<video>`, or `null` when `art` says the game does not have it. A clone without its own uses its parent's. Each kind has a folder per system, named after the game's file (`~/media/snap/mame/sf2.png`; pictures may be PNG, JPEG, WebP or GIF).

| `kind` | Letter in `art` | What it is | Folder |
| --- | --- | --- | --- |
| `snap` | `s` | A screenshot | `~/media/snap/SYSTEM/FILE.png` |
| `box` | `b` | The box, or the arcade flyer | `~/media/box` |
| `logo` | `l` | The game's logo (wheel), transparent | `~/media/logo` |
| `marquee` | `m` | The arcade marquee | `~/media/marquee` |
| `dmd` | `d` | The picture for a DMD (128x32) | `~/media/dmd` |
| `title` | `i` | The title screen | `~/media/title` |
| `fanart` | `f` | A background picture | `~/media/fanart` |
| `preview` | `v` | The preview video (MP4 H.264 or WebM: what Chromium 87 plays) | `~/media/preview` |
| `texto` | `t` | The game's text, plain | `~/media/texto` |

The [scraper](Scraper.md) fills snap, box, logo, marquee and preview; title and fanart come only from what you put in those folders (or from Batocera's own folders on a disk with the Batocera filesystem, see [External storage](External-storage.md)). For long lists, take pictures and videos through the window below.

A letter in `art` says a file is there, not that it opens: a broken download, or a web page saved as `.png`, is still a file. Give every picture box a **placeholder** for a game without a picture and for an `<img>` that fires `error`, so the tube never shows the browser's broken-image icon. It can be a video loop or a picture; Esqueleto's is a WebM (`placeholder/no-picture.webm`, see `PLACEHOLDER` and `showPicture()` in its `js/side.js`).

### Remembering where it was

The page closes during a game. Give FliperOS a function that says where the theme is, and it is called before each game and on exit:

```js
fliperos.state.provider = () => ({ system: ui.system, game: current().id, view: ui.view });
// on start:
const was = boot.state;   // what the provider returned last time
```

`fliperos.state.save(data)` keeps a state at once, `fliperos.state.flush()` calls the provider and keeps what it says (`launch` does it by itself), and `fliperos.state.load()` gives `boot.state` again. The state is kept per theme.

To open on the same system and game as the classic frontend, and leave it where your theme was, use `boot.frontend` and write it back with `fliperos.call("frontend", {data: {category, game, positions, mode}})` (the default theme does this; the keys are the ones in `boot.frontend`, plus `commercial`).

### The Tab menu

`fliperos.menu.open({game, options, onOption, onLeave, background})` opens the FliperOS menu over your page (it is the same in every theme; your page keeps running behind it, darkened). While it is open the controls are its own. `options` are your lines of **Theme options**:

```js
const r = await fliperos.menu.open({
  game: current(),                       // the game under your cursor, or null
  options: [
    { key: "view", label: "VIEW", values: [["list", "LIST"], ["tiles", "TILES"]], value: ui.view },
    { key: "info", label: "GAME INFO", action: true },   // a line that closes the menu and says so
  ],
  onOption(key, value) { /* apply it now, and keep it with fliperos.settings.set */ },
});
// r: {action, changed, frontend, refresh, keep, say}
```

With `game: null` (a home screen, a settings icon, a system without games) the menu opens on Frontend options. The Game options lines are still listed at the top, but do nothing, as in the classic frontend in a system without games. FliperOS puts **Theme sounds** after your lines.

`fliperos.menu.controls()` opens **Frontend controls** by itself (the same screen as the menu's FRONTEND CONTROLS): what each panel control, joypad button and key does, the game shortcuts (EXIT GAME, EMULATOR MENU, OSD MENU) and the guide's layout. While it is open, FliperOS reads the controls and the keyboard (the next one pressed is the one picked) and the menu draws what it sends in the `controls` event `{screen}` (`{overlay, ov, view}`; on leaving, `screen: null` and `leave`: `"options"` or `"guide"`). When it closes, `r.controls` is `true` and `r.guide` says to show the guide now (the first time). Read `fliperos.controls()` again afterwards: the guide may have changed.

With the SONAR on, the game menu has an **ONLINE** tile after PLAY on the games that play online: PARTY, or a DUEL first to N on the games with a versus scoreboard; the Matchmaker opens already playing, waiting for someone, and your page comes back when it closes. The menu's **SONAR** row (FRONTEND OPTIONS) turns it on and off.

### The SONAR

FliperOS asks **TURN ON THE SONAR?** each time the frontend opens on a cabinet with a network, 2 s after `fliperos.ready()` (after the Tab menu closes, if it is open). While the SONAR is on, a notice bar at the bottom of the screen shows when a party opens in one of the person's favourites (or a cabinet on the local network opens one); START held on it joins. FliperOS draws both on its own layer over the page (the bar not while the Tab menu or a FliperOS screen is open), with the same text in every theme: a theme cannot change them or hide them.

**The order at the start.** The question never comes over something the person has to read first. In the default theme the order is: Frontend controls (the first time), the controls guide, then the SONAR question, then the NOW PLAYING of the music. FliperOS's own Frontend controls (`fliperos.menu.controls()`) is waited for by itself. If your theme opens something of its own at the start (its controls guide, a welcome screen), hand FliperOS a promise that resolves when it closes, right after `fliperos.ready()`: `fliperos.sonar.after(guideClosed)`. The question comes only after every promise handed in. Esqueleto does it with its CONTROLS page: `fliperos.sonar.after(openControls())`.

The SONAR in your interface, on a button press (hide it where `boot.radar.available` is false):

- **A button or link:** `await fliperos.sonar.open()` shows FliperOS's question at any time (YES turns it on, NO off) and gives `{on}`.
- **A toggle:** `await fliperos.sonar.set(on)` turns it on or off at once and gives the new state (`{available, on, ...}`, also in the `radar` event). Draw the toggle as you like; Esqueleto has **SONAR: ON/OFF** at the end of its game menu.
- **The gloves:** `await fliperos.sonar.marks(key)` gives the system's games that play online, `{id: online id}` (empty with the SONAR off: ask again after it is turned on). Show a glove on them; it is lit when the online id is in `boot.radar.lit`, with `boot.radar.players[online id]` people in it now. The `radar` event brings `lit` and `players` again when they change. FliperOS's glove is `/sys/icon?path=matchmaker/gloves_10.png`; Esqueleto draws its own, with the number of players.

**Without the question at the start.** A theme with a SONAR toggle or button may leave out the question at the start: `fliperos.sonar.startup = false` before `fliperos.ready()`. Only then: the toggle or button must be on a screen the person reaches without knowing about it (the home screen, the game menu, a settings screen), or the person never finds the SONAR. The Tab menu's SONAR row is always there too.

`fliperos.menu.game({game})` is the game menu, for button 1 on a game: the same in every theme (PLAY, FAVOURITE, ACHIEVEMENTS and MORE, with the game's page and its achievements list). When it closes, `r.action` is `"play"` if the game was chosen, and `r.frame` a picture of the menu at that moment: the animation of opening the game is yours (the default theme turns the TV off over its screen and the menu; Esqueleto grows into the picture and goes dark), and then you call `fliperos.launch(id)`. `r.pending` is `true` when the game will stop first at a FliperOS bar or question (see `fliperos.pending`): skip the animation then. `r.favourite` says the star changed.

Values that fit side by side are shown as chips, the others as one chip with arrows. When the menu closes, `r.refresh` says the games changed (hidden, renamed, deleted, classified: read them again, on `r.keep`), `r.changed` your options that changed (`{key: value}`), `r.frontend` the Frontend options that changed (`clones`, `folders`...), `r.action` the action line chosen and `r.say` a message still running (`[text, seconds]`), to show it yourself. **Theme sounds** and the theme switch come with the menu.

The other two arguments of `menu.open`: `onLeave()` runs just before the person switches to another theme from the menu (keep your settings there), and `background(surface, t)` draws behind the full pages (Classify, Rename) on the menu's canvas; without it they get a dark background.

To draw the game menu in your own style, as Esqueleto does, ask for its lines: `await fliperos.menu.items(game)` gives `[{kind, label}]` with `play`, `fav` (FAVOURITE or UNFAVOURITE), `cheevos` (only for a game with achievements) and `more`, in FliperOS's order and with its rules. Then do each one yourself: `fliperos.launch`, `fliperos.favourite`, `fliperos.library.achievements`, `fliperos.library.info`. `fliperos.menu.active` is `true` while the FliperOS menu is open.

### Only what is on screen

A system can have 20,000 games: keep in memory only what is on screen and near it. Call `fliperos.library.window(games, first, last, {kinds, before, after, videos})` whenever what is on screen changes, with the first and last game shown: the pictures of `kinds` (`["snap"]` by default) of 10 games before and 10 after stay downloaded and decoded, and the preview videos of 5 games before and 5 after are downloaded into memory, one at a time and the nearest first (so the page's other requests never wait behind them). What leaves the window is let go. Then take them from there:

- `fliperos.library.image(game, kind)`: the picture, an `<img>` (use its `src`, or draw it).
- `fliperos.library.video(game)`: the preview `<video>`, already loading and muted; put it in the page, unmute it and play it.
- `fliperos.library.wanted(url)`: whether the window still keeps an address, to let go of your own caches too.

The window fetches only the `kinds` you name (`["snap"]` when you name none). Without the window, `fliperos.library.media()` addresses work too, but nothing is let go for you.

### FliperOS pictures, fonts and libraries

A theme may use these from the cabinet without bringing its own copy:

| Address | What it is |
| --- | --- |
| `fliperos.library.systemLogo(cat)` → `/sys/logo?name=NAME` | The system's written logo, as the classic frontend draws it (a transparent PNG) |
| `fliperos.library.systemIcon(cat)` → `/sys/icon?path=NAME.png` | The icon of the system's emulator (a PNG); also any picture of FliperOS's `gui/icons`, such as Arcadeflow's genre icons in `metapics/` |
| `/sys/pad?name=PAD` | The joypad drawing of the controls guide (`fliperos.controls().pad.url`) |
| `/sys/card?title=TITLE&key=NAME` | The card of a game without a logo, as the classic frontend draws it (the title in its font, the colours picked from `key`, the game's `name`): the default theme's wheel uses it when `art` has no `l` |
| `/sys/icon?path=matchmaker/gloves_10.png` | The SONAR's glove, for the games that play online (see [The SONAR](#the-sonar)); the default theme draws it grey when nobody is playing |
| `/fonts/PressStart2P-Regular.ttf`, `/fonts/DejaVuSans-Bold.ttf` | The fonts of the classic frontend, for `@font-face` |
| `/sdk/pixel/` | The default theme's drawing library: pygame's drawing on a canvas (`pg.js`), the pixel fonts and icons (`assets.js`, `theme.js`), the animated backgrounds, and the whole default frontend drawing (`view.js`) |
| `/sdk/menu/menu.js` | The Tab menu and the game menu (loaded by `fliperos.menu`, never by hand) |

The page can also use anything Chromium 87 has: canvas, WebGL (the default theme's water background is a shader), WebAudio, CSS animations, `<video>`.

### Link, party and physical media

FliperOS does the network, the drives and the waiting; the theme shows them. The same code as the classic frontend runs them ([Linked cabinets](Linked-cabinets.md), [Physical media](Physical-media.md)).

**The network.** With a network cable to other FliperOS cabinets, a game can be played on several of them: a **link** (a game that links cabinets, as in the arcade: Daytona USA, a Street Fighter II tournament) or a **party** (net play, for more players than this cabinet has controllers).

- `fliperos.link.state()` (also `boot.link`, and the `parties` event whenever it changes): `{available, others, players, parties}`. `available`: a network cable; `others`: another cabinet on it; `players`: the controllers here; `parties`: `[{id, host, game, used, max, state, joinable}]`, where `host` is the name of the cabinet that opened it, `game` the game's `id` in this cabinet's lists (`null` if this one does not have it), `used`/`max` the seats and `state` `lobby` or `playing`.
- `fliperos.link.marks(key)`: the games of a system that link or party, `{id: {kind}}` with `kind` `link` or `net`. Empty without another cabinet on the network. Show them in the list (the default theme draws a globe, or two pads for a party, lit when someone plays it); put the games in `parties` at the top of the list, as the classic frontend does.
- `fliperos.link.options(id)`: the game menu's link tiles, which come after PLAY: `[{kind, label, party, net, most, max}]`. `kind` is `join` (JOIN LOCAL LINK or JOIN LOCAL PARTY, one per open party, with its `party`), `closed` (STARTED or FULL), `new` (NEW LOCAL LINK or NEW LOCAL PARTY: one more party in a game that already has one) or `link` (LOCAL LINK PLAY or LOCAL PARTY PLAY: the first one). These are parties on the local network only; the online game is the SONAR and the Matchmaker. `most` is how many players this cabinet can bring to a party; let the person pick between 1 and `most` (left and right, below the tile, in the FliperOS game menu).
- `fliperos.link.host(id, take)` opens the party, `fliperos.link.join(id, party, take)` joins one (`take`: the players this cabinet brings). From there FliperOS shows the screens: copying the game's files from the other cabinet when this one lacks them, the waiting room, and the game opens by itself on every cabinet at the same time. `fliperos.menu.game()` already does all of this for a theme that uses it.

**The physical media.** CD and DVD drives, and the Open Source Cartridge Reader:

- `fliperos.media.devices()` (also `boot.media`, and the `media` event `{devices}` when a disc goes in or out): `[{key, kind, name, model, state, label}]`. `kind` is `cd` or `oscr`; `state` is `disc`, `empty`, `open`, `busy`, `noaccess` or, for the reader, `ready`; `label` is the word to show (DISC, EMPTY...).
- `fliperos.media.open(key)` reads it, as button 1 on the drive in the classic frontend's PHYSICAL MEDIA row (down from the systems ribbon; Esqueleto opens a DRIVES box from its system banner). Then FliperOS shows the screens: reading the disc, its card (PLAY, EMULATOR, RIP TO FOLDER), the emulator list, the rip.
- **Boot from media** (Setup > Frontend) opens the theme on the screen that asks for a disc (`medianone`); button 2 goes to the game list.

**FliperOS screens.** While one is open, FliperOS takes the controls (no input reaches the page) and the theme only draws it. `boot.flow` and the `flow` event `{screen}` give it, `null` when none is open; `fliperos.flow.state()` asks for it. Every screen has `kind`, `title`, `lines` (text to show), `buttons` (`["b1:START", "b2:LEAVE"]`) and `progress` (0 to 1, or `null`), enough to show any of them in one simple box; each kind also has its own fields:

| `kind` | What it is | Its own fields |
| --- | --- | --- |
| `lobby` | The link's waiting room | `game`, `net`, `role` (`host` or `guest`), `members [{number, name, take, first}]`, `number` (this cabinet), `min`, `max`, `fixed`, `ready`, `started`, `closed`, `slots`, `capacity`, `take`, `first`, `left` (seconds to start), `state` (WAITING, STARTING 3...), `can_start` |
| `transfer` | Copying the game's files from the other cabinet | `game`, `host`, `done`, `total`, `file` |
| `unpack` | What is missing to open a game: `what` is `unpack` (a Namco game), `core`, `emulator` or `chihiro` | `game`, `name`, `done`, `total`, `file` |
| `mediaload` | Reading a disc or a cartridge | `device`, `oscr`, `where`, `step` |
| `mediacard` | The disc or cartridge read: PLAY, EMULATOR, RIP TO FOLDER | `device`, `oscr`, `sub`, `console`, `emulator`, `icon`, `dest`, `sel`, `tiles` |
| `medialist` | Picking the emulator, or the RetroArch core | `head`, `note`, `rows [{label, icon, tag, current, more}]`, `sel` |
| `mediacarts` | More than one cartridge in the reader | `device`, `carts [{title, system, console}]`, `sel` |
| `mediarip` | The rip (or the cartridge dump) | `head`, `dest`, `step`, `done`, `total`, `play`, `oscr` |
| `medianone` | Boot from media without a disc | `device`, `msg`, `sub`, `bad`, `cart`, `inserted` |
| `storage` | A new disk: use it for the games? | `stage` (`ask`, `work`, `done`, `later`), `sel`, `disk`, `batocera`, `ok` |
| `confirm` | FliperOS's own question before something that cannot be undone (deleting a game): YES or NO, NO chosen | `stage` (`ask`), `sel`; the same fields as `storage`, so a theme that draws the new disk's question draws this one. Before deleting a game also `delete` `{title, files, clone}`: the game, its files (names) and `true` when it is a clone of a merged set and its parent goes, with every clone. It is the only question: the game menu of `fliperos.menu.game` and `fliperos.menu.open` does not ask before it |
| `netcheck` | Something online could not reach the internet: the SONAR turning on (the internet and the Matchmaker server checked first, as the Matchmaker does), the SONAR's connection lost for 30 s, or a download (emulator, core, Wine, game key) or the achievements list that failed for lack of network. While `checking`, CONNECTING; then TRY AGAIN or BACK, TRY AGAIN chosen | `checking`, `what` (THE SONAR...), `net` (`internet`, `server`, `timeout`, `lost`), `sel`, `text`, `hint`, `choices`; `lines` is `text` + `hint` |

Every screen also has `boot` (`true` in the boot from media). `fliperos.flow.act(action)` presses a button in the open screen: only for trying a theme in a PC browser, where `fliperos.input.press` reaches the page; on the cabinet the buttons of these screens come only from the controller. The default theme draws each screen as the classic frontend does (`/sdk/pixel/view.js`, `draw_flow_screen`); Esqueleto shows them in one HTML box (`js/link.js`, `drawFlow`).

### Sound, settings and news

- `fliperos.sound("move")` plays one of the six events (the theme's own sound when **Theme sounds** is on). `fliperos.music.hold(true)` pauses the frontend music, for a video with sound; `false` resumes it.
- `boot.sounds` and `fliperos.sounds(op, args)` are the Frontend sounds page: `{rows {key: [text, volume, replaced by the theme]}, music_pause, preview_volume, theme_sounds, theme_sounds_on}`, changed with `volume`, `reset`, `test`, `pause`, `pick`, `apply` and `play_file`. Use `preview_volume` for the volume of your preview `<video>`.
- `fliperos.settings.get()` and `fliperos.settings.set({...})` keep the theme's own options (your Theme options) in `~/.config/fliperos/themes/<id>.json`. They survive a new version of the theme. One key is read by FliperOS too: `"sounds": false` turns **Theme sounds** off, and the frontend sounds play again.
- `fliperos.status()` says what FliperOS is doing in the background: `{harvest {scanned, total, left, current, paused, packs}, bios {right, color, pct, info}}`, the auto scrape and the BIOS download (each `null` when there is nothing to show). The Tab menu already shows both.
- `fliperos.marquee("logo", {name, before, step})` shows a system's logo on the marquee (Pixelcade, ZeDMD), `fliperos.marquee("screensaver", {on})` its screen saver and `fliperos.marquee("home")` the FliperOS animation when leaving. `fliperos.buzz("error")` gives a knock on a controller that vibrates.
- `fliperos.on("notice", ev => show(ev.text, ev.seconds))`: a message to show (a theme installed, a game that cannot open, the lists being updated). `fliperos.on("art", ev => ...)`: the auto scrape brought new art for the games in `ev.items`. `fliperos.on("scraped", ev => ...)`: a game's scrape ended. `fliperos.on("library", ...)`: the games changed (a scrape, a new ROM); read them again. `fliperos.on("music", ev => ...)`: a new track started, `ev.title`. `fliperos.on("credit", ev => ...)`: in commercial mode, a coin went in (`ev.coin`, with the seconds `ev.left`) or a game was refused for lack of time (`ev.nag`). `fliperos.on("parties", ...)`, `fliperos.on("media", ...)` and `fliperos.on("flow", ...)`: the network, the drives and the FliperOS screen changed (see [Link, party and physical media](#link-party-and-physical-media)). `fliperos.on("deleted", ev => ...)`: a game was deleted after FliperOS's own question (`ev.id`, `ev.files`; the `library` event follows). `fliperos.on("launch", ev => ...)`: `launch(id)` did not open the game at once (`ev.opened` is `false`: a progress bar, a question or INSERT COIN came first); undo your opening animation. `fliperos.off(name, fn)` stops listening. When the theme's files change or another theme is chosen, the page reloads by itself, after `state.flush()`.
- `fliperos.themes.list()` gives the installed themes that can draw this part, `[{id, name, version, author, vertical, description, active}]`, and `fliperos.themes.use(id)` switches to one: its page opens in place of yours. With them a theme can have its own theme menu.
- `fliperos.controls()` gives the buttons of each function (the Frontend controls and the controller in use), to draw a controls guide: `kind` (`arcade` or `joypad`), `panel` and `count` (the panel layout and its number of buttons), `binds {function: {pad, joy}}` (`pad` is the panel button, `b1`..`b6`, `start`...; `joy` the joypad button), `where` (the place of each of the 6 buttons on the panel, from Buttons layout), `roles` (which joypad button accepts and which cancels), `joy_names` (how to write each joypad button), `joypad` and `pad {url, pos}` (the drawing of the joypad in use and where each button is on it).
- `fliperos.library.info(id)`: the game's page, `{info {year, manufacturer, genre, nplayers, input_controls, serie, status, rate...}, description, sections [[title, text]], panel, arcade}`. For arcade games it comes from the Arcade Database (it can take a few seconds); `panel` is the button panel, 6 places (1-3 on top, 4-6 below), each `{button, label}` or `null`.
- `fliperos.library.cheevos(id)`: `{have, total}` of RetroAchievements (`have` is `null` without an account, without achievements, or while still looking: ask again later). `fliperos.library.achievements(id)`: the list, `{list [{title, description, points, earned}], error}`.
- `fliperos.library.scrape(id, auto)` looks the game's art up on the internet, through FliperOS. With `auto`, only what is missing, and not again for 30 days: the default theme does it for a game left under the cursor. The `scraped` event says when it ends.
- `fliperos.exit()` closes the frontend. `fliperos.log(text)` writes to `/opt/fliperos/logs/fliperos-ui.log`, where the page's errors go too.
- `fliperos.call(name, args)` is the plain call to the backend that all of the above use; the only one meant for themes directly is `"frontend"` (see [Remembering where it was](#remembering-where-it-was)). `fliperos.api` is the SDK version and `fliperos.boot` the `boot` object.

### The Matchmaker part

The `matchmaker` page draws the [FliperOS Matchmaker](Matchmaker.md). Unlike the frontend, the Matchmaker does not run in the page: the classic program runs in FliperOS without a screen (`gui/uimm.py`), with its controls, sounds, music, network and games, and sends what it would draw. The page only draws it. `boot.part` is `"matchmaker"`.

- `fliperos.on("mm", msg => ...)`: the Matchmaker's state, `{set: {field: value}, games: {id: game}, now}`. The first event of a page brings every field; the next ones only the fields that changed. A game comes once in `games` (pygame's fields: `Name`, `Title`, `Year`, `Players`...) and, inside `set`, as `{"$g": id}`. `{"$inf": 1}` is an endless time (JSON has no infinity). `now` is FliperOS's clock (seconds) when the event left: count the time of the animations from it. `set.bg` is the background FliperOS picked (`stars`, `snow`, `water`, `fire`, `smoke`).
- The fields are the classic Matchmaker's own (`screen`: `home`, `checking`, `offline`, `lobby`, `room`, `transfer`, `swipe`, `result`, `restore`, `updating`, `updated`; `overlay`, `card`, `message`, `duel`, `rows`, `cursor`...). The default theme's `matchmaker/mm.js` turns them into the drawing of `gui/mmview.py` with `/sdk/pixel/mmview.js`, pixel for pixel: the easy way to a Matchmaker of your own is to copy it and change the drawing.
- The keys go to the Matchmaker straight from the controller, never through the page. In a PC browser (`FLIPEROS_UI_DEV`), `fliperos.input.press(action)` also sends the key to the Matchmaker (`fliperos.call("matchmaker", {op: "key", action})`).
- Call `fliperos.ready()` after the first frame drawn. When the Matchmaker opens a game the page closes; it opens again when the game ends and gets everything in its first event.

To try it without other players, `tools/matchmaker/bots.py` runs a local Matchmaker server and make-believe cabinets that follow a script (rooms with people, open parties, knocks, duel cards, fist bumps, players leaving); point the Matchmaker at it with `FLIPEROS_MATCHMAKER_URL=ws://127.0.0.1:8080/ws`.

## Everything a theme can show

What the classic frontend shows, and where a theme gets it. Both themes that come with FliperOS do all of it; open their files to see how.

| Feature | How |
| --- | --- |
| Systems, with their logos and icons, by tab (ALL, ARCADE, CONSOLES, COMPUTERS) | `library.categories(kind)`, `library.kinds()`, `systemLogo()`, `systemIcon()`, `system` facts |
| The emulator of each system (its icon, name and RetroArch core), the RECOMP tag | `icon`, `emulator`, `recomp` of `categories()` |
| A game without a logo: its card | `/sys/card` |
| Gloves on the games that play online, lit with the people playing | `sonar.marks()`, `boot.radar.lit` and `players`, the `radar` event |
| The DMD chip (a live score for the DMD) | `dmd` of the game |
| Switching systems, with the marquee following | `left`/`right`, `marquee("logo")` |
| The game list, by system, filter and control type | `library.games(key, filter, ctrl)`, `filtersOf()`; the search, the criteria and the similar games: `library.all()`, `filterRules()`, [gamefilter.js](#the-full-filter) |
| RECENT and FAVOURITES groups | `recent` of `games()`, `favourite` of each game |
| Clones under their parent, a versions dialog | `cloneof` (the parent is known, the grouping is yours: [Clones and their parent](#clones-and-their-parent)); `boot.frontend.clones` (show them or not) |
| Folders (Group by folder) | `folder`; `boot.frontend.folders` |
| Hidden games | left out of `games()` already; hiding is in the Tab menu |
| Views (list, full screen, grid...) and their transitions | your own, in Theme options (`menu.open` `options`) |
| Pictures, logos, boxes, marquees, title screens, fanart | `library.media()`, `art`, the window |
| Preview videos, with the frontend's volume | `library.video()`, `sounds.preview_volume`, `music.hold()` |
| The game's text and its info page | `library.game(id).text`, `library.info(id)` |
| Genre, players, controls, buttons, year, maker, region tags | the game's fields; Esqueleto's `js/catalog.js` |
| Achievements | `library.cheevos()`, `library.achievements()` |
| The game menu (PLAY, FAVOURITE, ACHIEVEMENTS, MORE) | `menu.game()`, or your own with `menu.items()` |
| The animation of opening a game | yours, then `launch(id)` |
| The Tab menu: game options, frontend options, sounds, themes | `menu.open()` |
| Letter mode (hold up or down) | `input.held()`, `ev.repeat` |
| Attract mode (a random game after a minute) | your own timer |
| Controls guide | `controls()`, `boot.first` |
| Music, with the NOW PLAYING bar | the `music` event |
| Sounds of the six events | `sound()` |
| Notices (a theme installed, lists updating, a game that cannot open) | the `notice` event |
| Auto scrape, BIOS download, new art arriving | `status()`, `scrape()`, the `art`, `scraped` and `library` events |
| Commercial mode (coins, time left, INSERT COIN) | `boot.commercial`, `boot.credit`, the `credit` event |
| Marquee screensaver, controller buzz | `marquee("screensaver")`, `buzz()` |
| Playing with other cabinets: link and party, the games being played at the top, JOIN | `link.state()`, `link.marks()`, `link.options()`, `link.host()`, `link.join()`, the `parties` event |
| Discs and cartridges, boot from media | `media.devices()`, `media.open()`, the `media` event |
| The waiting room, the copy, the disc's card, the rip, a core to download, a game to extract, a new disk | FliperOS screens: `boot.flow`, the `flow` event |
| A vertical monitor | `boot.screen`, `"vertical": true` in theme.json |
| Choosing another theme | `themes.list()`, `themes.use()` (also in the Tab menu) |
| Leaving the frontend | `exit()` (button 2 at the top, unless in commercial mode) |

## Security

A theme is code someone else wrote, running on your cabinet. FliperOS closes it in, in layers, so a theme cannot be a virus:

- **The installer reads the code.** A theme whose HTML, JavaScript, CSS, JSON or SVG has any of these is refused, with the file and the line in the `.erro.txt`: `eval`, `new Function`, `setTimeout` or `setInterval` with a text, `import()` of something not written in the code, WebAssembly, `importScripts`, a service worker, a connection of its own (WebSocket, EventSource, WebRTC), `document.cookie`, an address outside the cabinet (`https://...`, `//host/...`), `javascript:` addresses, and scripts or `on...=` handlers inside SVG pictures. A theme you change over the network is read again before it opens; one that fails stays closed (the log says why) and the next theme opens.
- **The page is shut in.** It loads files only from the theme and from FliperOS, and talks only to the cabinet's backend; the internet and your home network do not exist for it, and running text as code is blocked. It cannot open windows, downloads, file pickers, the camera, the microphone or any permission, and cannot leave its page.
- **What changes the cabinet needs a person.** The theme cannot press a button: the buttons come from the controller, through FliperOS. Opening a game, renaming, classifying or hiding one, changing the Frontend options, switching the theme, the Frontend sounds, joining or opening a party, reading a disc and leaving the frontend work only right after a real button press (3 seconds). Deleting a game opens FliperOS's own question (`confirm` above), which only the controller answers; the `deleted` event `{id, files}` says it is done. A call refused this way fails with `refused:` and the reason, in the log.
- **Limits.** The theme's settings and state are up to 64 KB each, and its log up to 120 lines a minute.
- **Checked by the group's bot.** A theme sent to the FliperOS Telegram group is scanned and signed by the group's bot, the same check custom game packages get (see [Custom games](Custom-games.md#verified-packages)). A theme FliperOS blocked or withdrew does not install: its `.erro.txt` says why. A theme from anywhere else still installs.
- **In the theme simulator** the theme's page runs in a sandboxed frame: a blank origin of its own, no network, no access to the web panel or its login. It talks to the simulator only with messages.

## When something goes wrong

- The page's errors and `fliperos.log` lines are in `/opt/fliperos/logs/fliperos-ui.log` (the [web panel](Web-panel.md) shows the logs). The browser's own messages are in `fliperos-ui-shell.log`.
- A theme that does not call `fliperos.ready()` in 8 seconds, or crashes three times, is skipped until the frontend opens again: the next theme in line opens and a message says why.
- If the HTML engine itself does not start, the classic frontend opens. **Setup > Frontend > FliperOS frontend > Classic** turns the HTML themes off.
