The [FliperOS frontend](FliperOS-frontend.md) can be drawn by a **theme**: a folder with HTML, CSS and JavaScript that the cabinet opens in a small built-in browser (Qt WebEngine, the graphics card draws it, no desktop). Anyone can make one and share it as a `NAME.fliperos-theme.zip`. This is **beta**. The classic frontend stays, and it opens by itself when a theme does not.

FliperOS comes with **Esqueleto**, the example theme: it does everything the default theme does (three views, groups, clones, filters, the game menu, transitions, letter mode, attract mode, music) in a 16-bit look of its own, with its own icons, system logos, fonts, sounds and music. It is the starting point for your own theme: it uses every part of the SDK, each explained where it is used, and its `README.md` is a tour with recipes (a palette, a background, a transition, a view, a Tab option, your own sounds and icons).

## Turning it on

**Setup > Games > Frontend > Themes > Engine** picks **HTML themes (beta)** or **Classic**. In the [web panel](Web-panel.md) it is **Setup > Games > Themes**. It counts the next time the frontend opens.

The engine needs the Qt WebEngine packages. They come with the ISO and with the System Update. Without them the item says so.

## Installing a theme

Any of these installs it:

- **Drop the zip in the `themes` folder.** Over the network it is the `themes` share (`\\fliperos\themes`), or `~/themes` on the cabinet. It installs by itself in a few seconds, into `themes/<id>/`, and the zip goes away. A zip still being copied is left alone until it is complete.
- **Send it from the web panel**, in Setup > Games > Themes: send or drag the zip, and it installs at once.
- **Double-click it on the [desktop](Desktop.md).**
- **Setup > Games > Frontend > Themes > Install the themes in the themes folder now** does the drop at once.

Installing does not switch to the theme. Choose it in the frontend, in **Tab > Frontend options > Theme** (left and right go through the installed themes, button 1 switches), in **Setup > Games > Frontend > Themes** or in the web panel. A new version of a theme replaces the old folder whole; the theme's settings stay.

## The Tab menu

**Tab** opens the FliperOS menu, and it is the same in every theme: **Game options** (classify, rename, scrape, hide and delete the game), **Theme options** and **Frontend options** (the theme, clones, folders, hidden games, controls, sounds, the power button, commercial mode and the minutes per coin), with the same screens behind them. Only the lines of **Theme options** change from one theme to another: each theme lists its own.

## Theme options

Each theme has its own options, in **Tab > Theme options**, kept for that theme: in the default theme, **View** (list, full screen or grid), **Transition** (the animation of each view) and **Theme sounds**. With **Theme sounds** on (the default), the sounds the theme brings play instead of the ones in **Tab > Frontend options > Frontend sounds**, and its music instead of the frontend music; the volume of each sound is still the one set there. Frontend sounds shows the sounds the theme is replacing (THEME: and the file name). A theme without sounds of its own says NONE.

A zip that is refused stays in the folder with a `NAME.fliperos-theme.zip.erro.txt` beside it, saying why (in Portuguese and English). The web panel shows the reason too, with a button to remove the zip. A refused zip is not tried again until it changes.

To uninstall, delete the theme's folder in `themes`, or use **Delete a theme** in the Setup or the web panel. The themes that come with FliperOS cannot be deleted.

## Making a theme

The quickest start: **Setup > Games > Frontend > Themes > Copy a theme to make your own**, pick Esqueleto and give it a name. The copy goes to `themes/<your-name>/`, and you can edit it over the network with any text editor. Choose it in the same menu.

While your theme is on screen, **saving a file reloads it** on the cabinet in a few seconds, at the same place in the list.

### With Claude

The copy comes with a **Claude skill** for making themes, in the hidden folder `.claude/skills/fliperos-theme/` of your theme. It teaches Claude this page, the rules of the tube (320x240, crisp motion, no internet, memory) and a checklist, so you can just say what you want ("a list on the left like a VHS menu, green on black") and look at the result on the cabinet.

- **Claude Code**: open your theme's folder (the `themes` share, `\\fliperos\themes\<your-name>`) and ask. The skill is found by itself.
- **claude.ai** or the Claude app: zip the `fliperos-theme` folder from `.claude/skills/` and add it in **Settings > Capabilities > Skills**; then upload or paste your theme's files.
- A theme that did not come from a copy gets it with `/opt/fliperos/bin/fliperos-theme skill ~/themes/<id>`.

The skill stays out of the zip when you share the theme.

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
  "preview": "preview.png",
  "description": { "en": "Bright and loud.", "pt": "Claro e barulhento." }
}
```

| Field | What it is |
| --- | --- |
| `id` | The folder name on the cabinet: lowercase letters, digits and `-`, up to 40. Not `fliperos` (the default theme). A theme with the `id` of one that comes with FliperOS takes its place. |
| `name`, `version`, `author` | Shown in the Setup and the web panel. |
| `api` | The SDK version the theme was written for. Today it is `1`. A newer number is refused until the cabinet is updated. |
| `parts` | The page of the theme: `frontend`. Only the frontend has themes; the Matchmaker and the Setup menu always look the same. |
| `screen` | `320x240` (default): the page is 320x240 and the cabinet scales it to the tube with sharp pixels. `native`: the page is the size of the screen mode. |
| `vertical` | `true` if the theme also works on a [vertical monitor](Monitors.md), where the page is 240x320. Without it, a vertical cabinet opens a theme that does (Esqueleto). |
| `sounds` | Your sounds for the events `move`, `enter`, `back`, `open`, `close` and `alert`. With the theme's **Theme sounds** option on (the default) they play instead of the frontend sounds, at the volume set in Frontend sounds. |
| `music` | Background music: with **Theme sounds** on, the folder of these files plays instead of the frontend music. |
| `preview` | A picture of the theme (PNG, JPEG, GIF or WebP, ideally 320x240), shown in the web panel. |
| `description` | A line or two, per language. |

### The rules

- **No internet.** The page can only load files from its own theme and from the cabinet's SDK. Every other address, on the internet or on your home network, is blocked. Fonts, pictures and libraries go inside the theme.
- **Only web files:** html, css, js, json, txt, md, png, jpg, gif, webp, svg, ico, bmp, ttf, otf, woff, woff2, wav, ogg, mp3, opus, flac, webm and mp4. Hidden files and folders (`.git`) are left out. No links, no passwords on the zip.
- **Up to 300 MB and 4000 files.**
- **The browser is Chromium 87** (Qt 5.15). Modern JavaScript works (modules, async, classes). These CSS features do **not**: `:has()`, `aspect-ratio`, container queries and nested CSS.
- **Call `fliperos.ready()` within 8 seconds** of opening. Without it FliperOS thinks the theme is broken and opens the next one: your choice, then the default, then the classic frontend.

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
| `screen` | `{width, height, vertical, orientation, native}`: 320x240, or 240x320 on a vertical monitor (`orientation` says which way it turns); `native` when theme.json asks for `"screen": "native"` |
| `lang` | The language of the cabinet (`en`, `pt`...) |
| `version` | The FliperOS version |
| `state` | What the theme saved before the last game (see below) |
| `returned` | The id of the game that just closed, or `null` |
| `first` | `true` on the first page of this frontend session, `false` when coming back from a game: the default theme shows the controls guide only then |
| `frontend` | What the classic frontend keeps in `frontend.json`, so a theme can open where it was and follow the Frontend options: `mode` (the view), `category` and `game` (where the cursor was), `positions` (the cursor in each system), `filters` and `control_filters` (each system's filter and control type), `clones` (show clones), `folders` (group by folder), `transitions`, `power_exit`, `coin_minutes` |
| `commercial`, `credit` | Commercial mode is on, and the seconds of credit left (`null` when it is off) |
| `sounds` | The Frontend sounds state (see [Sound](#sound-settings-and-news)) |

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

### The games

- `fliperos.library.categories()`: the systems, `[{key, name, arcade, platform, count, icon, logo, system}]`. `key` is the system's folder (`mame`, `batocera/snes`...), `count` its number of games (`null` until it was counted once), `icon` the name of its emulator's icon and `logo` the name of its written logo (both drawn by FliperOS: see [FliperOS pictures](#fliperos-pictures-fonts-and-libraries)). `system` is what FliperOS knows about it (`null` for a group of your own games): `type` (`arcade`, `console`, `computer`, `handheld`, `pinball`, `collection`, `other`), `maker` (who made the hardware), `year`, `label` (its full name), `short`, `display` (`crt` or `lcd`), `resolution`, `vertical`, `media` (`rom`, `disc`, `folder`, `file`), `control` and `controllers`. Esqueleto's `js/catalog.js` and README show what a theme can make of it: kinds of system, its own logos, every tag of a game, logos for the companies.
- `fliperos.library.games(key, filter, ctrl)`: `{key, generation, items, recent}`, without the hidden games. `filter` is a filter's name and `ctrl` a control type, both from `fliperos.library.filtersOf(key)` (leave them out for all the games). `recent` lists the ids of the last games played; `generation` changes whenever the lists change.
- `fliperos.library.filtersOf(key)`: the filter menu of a system, `{items, present, ctrls}`: all the filters, the ones that have games in this system, and the control types of its games (joystick, lightgun, wheel...). `fliperos.library.filters()` gives only the names of all the filters.
- `fliperos.library.game(id)`: one game, plus `text`, its history (the start of the arcade-history the scrape saved, or `~/media/texto`).
- `fliperos.favourite(id, on)` adds or removes the star.
- `fliperos.launch(id)` plays the game. The page closes while it runs and opens again when it ends, with `boot.returned`. FliperOS checks first, and sends a `notice` instead of playing when: commercial mode has no time left (with a `credit` event), the emulator or core is missing, or the game still has to be unpacked. Those, like [link play](Linked-cabinets.md) and [physical media](Physical-media.md), are handled by the classic frontend; open the game there once.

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
| `cloneof` | The parent's `name`, for a clone |
| `rotation` | `90` or `270` for a vertical game |
| `folder` | The subfolder it is in (with Group by folder) |
| `series` | The series it belongs to |
| `status` | MAME's emulation status: `good`, `imperfect`, `preliminary` |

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

`fliperos.menu.game({game})` is the game menu, for button 1 on a game: the same in every theme (PLAY, FAVOURITE, ACHIEVEMENTS and MORE, with the game's page and its achievements list). When it closes, `r.action` is `"play"` if the game was chosen, and `r.frame` a picture of the menu at that moment: the animation of opening the game is yours (the default theme turns the TV off over its screen and the menu; Esqueleto grows into the picture and goes dark), and then you call `fliperos.launch(id)`. `r.favourite` says the star changed.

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
| `/fonts/PressStart2P-Regular.ttf`, `/fonts/DejaVuSans-Bold.ttf` | The fonts of the classic frontend, for `@font-face` |
| `/sdk/pixel/` | The default theme's drawing library: pygame's drawing on a canvas (`pg.js`), the pixel fonts and icons (`assets.js`, `theme.js`), the animated backgrounds, and the whole default frontend drawing (`view.js`) |
| `/sdk/menu/menu.js` | The Tab menu and the game menu (loaded by `fliperos.menu`, never by hand) |

The page can also use anything Chromium 87 has: canvas, WebGL (the default theme's water background is a shader), WebAudio, CSS animations, `<video>`.

### Sound, settings and news

- `fliperos.sound("move")` plays one of the six events (the theme's own sound when **Theme sounds** is on). `fliperos.music.hold(true)` pauses the frontend music, for a video with sound; `false` resumes it.
- `boot.sounds` and `fliperos.sounds(op, args)` are the Frontend sounds page: `{rows {key: [text, volume, replaced by the theme]}, music_pause, preview_volume, theme_sounds, theme_sounds_on}`, changed with `volume`, `reset`, `test`, `pause`, `pick`, `apply` and `play_file`. Use `preview_volume` for the volume of your preview `<video>`.
- `fliperos.settings.get()` and `fliperos.settings.set({...})` keep the theme's own options (your Theme options) in `~/.config/fliperos/themes/<id>.json`. They survive a new version of the theme. One key is read by FliperOS too: `"sounds": false` turns **Theme sounds** off, and the frontend sounds play again.
- `fliperos.status()` says what FliperOS is doing in the background: `{harvest {scanned, total, left, current, paused, packs}, bios {right, color, pct, info}}`, the auto scrape and the BIOS download (each `null` when there is nothing to show). The Tab menu already shows both.
- `fliperos.marquee("logo", {name, before, step})` shows a system's logo on the marquee (Pixelcade, ZeDMD), `fliperos.marquee("screensaver", {on})` its screen saver and `fliperos.marquee("home")` the FliperOS animation when leaving. `fliperos.buzz("error")` gives a knock on a controller that vibrates.
- `fliperos.on("notice", ev => show(ev.text, ev.seconds))`: a message to show (a theme installed, a game that cannot open, the lists being updated). `fliperos.on("art", ev => ...)`: the auto scrape brought new art for the games in `ev.items`. `fliperos.on("scraped", ev => ...)`: a game's scrape ended. `fliperos.on("library", ...)`: the games changed (a scrape, a new ROM); read them again. `fliperos.on("music", ev => ...)`: a new track started, `ev.title`. `fliperos.on("credit", ev => ...)`: in commercial mode, a coin went in (`ev.coin`, with the seconds `ev.left`) or a game was refused for lack of time (`ev.nag`). `fliperos.off(name, fn)` stops listening. When the theme's files change or another theme is chosen, the page reloads by itself, after `state.flush()`.
- `fliperos.themes.list()` gives the installed themes that can draw this part, `[{id, name, version, author, vertical, description, active}]`, and `fliperos.themes.use(id)` switches to one: its page opens in place of yours. With them a theme can have its own theme menu.
- `fliperos.controls()` gives the buttons of each function (the Frontend controls and the controller in use), to draw a controls guide: `kind` (`arcade` or `joypad`), `panel` and `count` (the panel layout and its number of buttons), `binds {function: {pad, joy}}` (`pad` is the panel button, `b1`..`b6`, `start`...; `joy` the joypad button), `where` (the place of each of the 6 buttons on the panel, from Buttons layout), `roles` (which joypad button accepts and which cancels), `joy_names` (how to write each joypad button), `joypad` and `pad {url, pos}` (the drawing of the joypad in use and where each button is on it).
- `fliperos.library.info(id)`: the game's page, `{info {year, manufacturer, genre, nplayers, input_controls, serie, status, rate...}, description, sections [[title, text]], panel, arcade}`. For arcade games it comes from the Arcade Database (it can take a few seconds); `panel` is the button panel, 6 places (1-3 on top, 4-6 below), each `{button, label}` or `null`.
- `fliperos.library.cheevos(id)`: `{have, total}` of RetroAchievements (`have` is `null` without an account, without achievements, or while still looking: ask again later). `fliperos.library.achievements(id)`: the list, `{list [{title, description, points, earned}], error}`.
- `fliperos.library.scrape(id, auto)` looks the game's art up on the internet, through FliperOS. With `auto`, only what is missing, and not again for 30 days: the default theme does it for a game left under the cursor. The `scraped` event says when it ends.
- `fliperos.exit()` closes the frontend. `fliperos.log(text)` writes to `/opt/fliperos/logs/fliperos-ui.log`, where the page's errors go too.
- `fliperos.call(name, args)` is the plain call to the backend that all of the above use; the only one meant for themes directly is `"frontend"` (see [Remembering where it was](#remembering-where-it-was)). `fliperos.api` is the SDK version and `fliperos.boot` the `boot` object.

## Everything a theme can show

What the classic frontend shows, and where a theme gets it. Both themes that come with FliperOS do all of it; open their files to see how.

| Feature | How |
| --- | --- |
| Systems, with their logos and icons | `library.categories()`, `systemLogo()`, `systemIcon()`, `system` facts |
| Switching systems, with the marquee following | `left`/`right`, `marquee("logo")` |
| The game list, by system, filter and control type | `library.games(key, filter, ctrl)`, `filtersOf()` |
| RECENT and FAVOURITES groups | `recent` of `games()`, `favourite` of each game |
| Clones under their parent, a versions dialog | `cloneof`; `boot.frontend.clones` (show them or not) |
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
| A vertical monitor | `boot.screen`, `"vertical": true` in theme.json |
| Choosing another theme | `themes.list()`, `themes.use()` (also in the Tab menu) |
| Leaving the frontend | `exit()` (button 2 at the top, unless in commercial mode) |

**Not drawn by themes.** Some screens of the classic frontend stay there: playing over the [link between cabinets](Linked-cabinets.md), [physical media](Physical-media.md) (discs and cartridges), unpacking a game, downloading a missing core, emulator or Chihiro image, the offers to move games to a bigger disk and capturing the keys of Frontend controls. When a game needs one of them, `launch` sends a `notice` saying to open it once in the classic frontend.

## When something goes wrong

- The page's errors and `fliperos.log` lines are in `/opt/fliperos/logs/fliperos-ui.log` (the [web panel](Web-panel.md) shows the logs). The browser's own messages are in `fliperos-ui-shell.log`.
- A theme that does not call `fliperos.ready()` in 8 seconds, or crashes three times, is skipped until the frontend opens again: the next theme in line opens and a message says why.
- If the HTML engine itself does not start, the classic frontend opens. **Setup > Games > Frontend > Themes > Engine > Classic** turns the HTML themes off.
