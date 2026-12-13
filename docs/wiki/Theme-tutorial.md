<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/docs/img/wiki/theme-tutorial-home.webp" width="480" alt="The Pocket theme: the systems in a column, a gear for the settings and the system's logo">

This page builds a whole [theme](Themes.md) from an empty folder, step by step: **Pocket**, a handheld-style frontend with a home screen of systems in a column, a **SETTINGS** gear, and each system's games in a row of pictures. Nothing in it is special: every line uses the same SDK as any other theme, so once it works you can change it into anything you like.

You need a text editor and the cabinet on the network (or only a PC, with the web panel's theme simulator). No programming course is needed: each piece of code is explained before it is used. [Themes](Themes.md) is the full reference; this page is the guided tour.

## The idea: your theme draws the screens

FliperOS gives the theme three things: the **data** (systems, games, pictures), the **buttons** (already mapped, from any controller) and the **actions** (play, favourite, the menus). What screens there are, how they look and what each button does on each of them is decided by the theme.

So the shape is yours. A handheld-style home with icons, then a system page, then a list of ROMs; a carousel; systems down the side and games across: all of them are only different ways of drawing the same lists. Pocket uses two screens:

```
 HOME (systems, up/down) ──B1──▶ GAMES (games, left/right) ──B1──▶ game menu ──PLAY──▶ the game
   │ the gear, or Tab                │ Tab                       (FliperOS's)
   └──────────▶ the FliperOS menu ◀──┘  (FliperOS's, the same in every theme)
```

Some things are the same in every theme, and the theme only opens them: the **Tab menu** (game, theme and frontend options), the **game menu** (PLAY, FAVOURITE, ACHIEVEMENTS, +) and **FliperOS's own screens** (the link's waiting room, a disc being read). Holding Esc on a keyboard for 3 seconds always leaves the frontend, whatever the theme does.

## Before you start

- **Turn the HTML themes on**: **Setup > Frontend > FliperOS frontend > HTML themes**.
- **Find the themes folder**: the `themes` share on the network (`\\fliperos\themes`), or `~/themes` on the cabinet. Each theme is one folder in it.
- **To try it on a PC** instead, use **Web panel > Setup > Games > Themes > Theme simulator**: it runs a theme with made-up games, and a controller under it (arrows, Enter for button 1, Backspace for button 2, Tab).

While your theme is on the cabinet's screen, saving a file reloads it in a few seconds, at the same place.

## Step 1: the folder and theme.json

Make a folder `pocket` in `themes`, with a folder `frontend` inside it. In `pocket`, a file `theme.json` tells FliperOS what the theme is and where its page is:

```json
{
  "id": "pocket",
  "name": "Pocket",
  "version": "1.0",
  "author": "Your name",
  "api": 1,
  "parts": { "frontend": "frontend/index.html" },
  "screen": "320x240",
  "description": { "en": "A handheld-style theme: systems in a column, games in a row.", "pt": "Um tema estilo portatil: sistemas numa coluna, jogos numa fileira." }
}
```

`id` must be the folder's name. `parts.frontend` is the page FliperOS opens for the game list. `screen` `320x240` means you draw on a 320x240 page and the cabinet scales it to the tube with sharp pixels. The other fields are in [theme.json](Themes.md#themejson).

## Step 2: the page and its look

In `frontend`, `index.html` is the page. It only has empty boxes; the script fills them:

```html
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <div id="top">POCKET</div>
  <div id="screen"></div>
  <div id="help"></div>
  <div id="flow" hidden></div>
  <script src="/sdk/fliperos.js"></script>
  <script src="main.js"></script>
</body>
</html>
```

`#top` is the title bar, `#screen` the middle, `#help` the line of buttons at the bottom and `#flow` the box for FliperOS's screens ([step 10](#step-10-flipeross-own-screens)). `/sdk/fliperos.js` is the SDK: it comes from the cabinet, not from your folder.

`style.css` is the look. Change the colours (`#f2a900` is the yellow, `#101820` the dark blue) and the sizes as you like. The font is the classic frontend's, which the cabinet lends to every theme:

```css
@font-face { font-family: px; src: url("/fonts/PressStart2P-Regular.ttf"); }

html, body {
  margin: 0; width: 320px; height: 240px; overflow: hidden;
  background: #101820; color: #e8e8e8; font: 8px/1 px;
}
#top  { height: 16px; line-height: 16px; padding: 0 6px; background: #f2a900; color: #101820; }
#help { position: absolute; left: 6px; bottom: 4px; color: #8899aa; }
#screen { position: absolute; top: 16px; bottom: 16px; left: 0; right: 0; }

/* The rows of a list (systems, and games in COLUMN). */
.row { display: flex; align-items: center; height: 18px; padding: 0 4px; white-space: nowrap; overflow: hidden; }
.row img { width: 16px; height: 16px; margin-right: 6px; }
.row .n { margin-left: auto; padding-left: 6px; color: #8899aa; }
.row.on { background: #f2a900; color: #101820; }
.row.on .n { color: #101820; }

/* HOME: the systems on the left, the chosen one's logo on the right. */
.systems { position: absolute; left: 6px; top: 6px; width: 160px; }
.big { position: absolute; left: 172px; top: 30px; width: 142px; height: 110px; object-fit: contain; }
.big-text { position: absolute; left: 172px; top: 150px; width: 142px; text-align: center; line-height: 12px; }

/* GAMES in a ROW: five cards, the middle one bigger. */
.cards { position: absolute; left: 0; right: 0; top: 30px; height: 110px; display: flex; justify-content: center; align-items: center; }
.card { width: 56px; height: 42px; margin: 0 3px; background: #24313d; object-fit: cover; }
.card.on { width: 120px; height: 90px; outline: 2px solid #f2a900; }
.title { position: absolute; left: 6px; right: 6px; top: 150px; text-align: center; line-height: 12px; }
.title .sub { color: #8899aa; }

/* GAMES in a COLUMN: the list on the left, the picture on the right. */
.list { position: absolute; left: 6px; top: 6px; width: 150px; }

/* FliperOS's own screens (the link's waiting room, a disc...): one box over everything. */
#flow { position: absolute; left: 30px; right: 30px; top: 50px; padding: 8px; background: #24313d; outline: 2px solid #f2a900; line-height: 12px; text-align: center; }
#flow[hidden] { display: none; }
#flow .head { color: #f2a900; margin-bottom: 6px; }
#flow .bar { height: 6px; margin: 6px 0; background: #101820; }
#flow .bar div { height: 6px; background: #f2a900; }
#flow .keys { margin-top: 6px; color: #8899aa; }

/* Button 1 on PLAY: the screen goes dark before the game opens. */
body.launching #screen { opacity: 0; transition: opacity 0.4s steps(4); }
```

Add a small `gear.svg` beside it for the SETTINGS row (any 16x16 picture works):

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" shape-rendering="crispEdges">
  <circle cx="8" cy="8" r="5" fill="none" stroke="#e8e8e8" stroke-width="3" stroke-dasharray="2.6 2.6"/>
  <circle cx="8" cy="8" r="3.5" fill="none" stroke="#e8e8e8" stroke-width="2"/>
</svg>
```

Two rules of the tube are already in it. The steps in `steps(4)` make the fade jump in 4 hard steps, which looks crisp on a CRT where a smooth fade smears. And everything is in pixels of the 320x240 page.

## Step 3: the script, and what it knows

All the rest is `main.js`, in the same folder. It is built here in nine pieces, steps 3 to 10: paste each one at the end of the file, in order. The whole file is at the [end of the page](#the-whole-mainjs).

The first piece is the theme's memory: which screen is on, the list of systems, the open system's games and where the cursor is. Then three helpers: `$` finds a box of the page, `esc` makes a name safe to put in the page (a game called `<b>` stays text), and `wrap` makes the cursor go round from the last row to the first.

```js
"use strict";

// ── Step 3: what the theme knows ─────────────────────────────────────
const ui = {
  screen: "home",       // "home" (the systems) or "games"
  systems: [],          // from fliperos.library.categories()
  sys: 0,               // the row under the cursor on HOME (the last one is SETTINGS)
  games: [],            // the games of the open system
  game: 0,              // the game under the cursor
  settings: {},         // this theme's options, kept by FliperOS
};

const $ = id => document.getElementById(id);
const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const wrap = (i, n) => (i + n) % n;
```

## Step 4: starting

`fliperos.start()` connects to the cabinet and gives the `boot`: what the theme saved, the screen size and more. The theme reads the systems, draws the first screen and calls `fliperos.ready()`.

```js
// ── Step 4: starting ─────────────────────────────────────────────────
fliperos.start().then(async boot => {
  ui.settings = boot.theme.settings || {};
  ui.systems = await fliperos.library.categories();
  // Back from a game: open where the person was (step 9).
  const was = boot.state;
  if (was) {
    const i = ui.systems.findIndex(c => c.key === was.system);
    if (i >= 0) ui.sys = i;
    if (was.screen === "games" && i >= 0) await openSystem(was.game);
  }
  draw();
  drawFlow(boot.flow);
  fliperos.ready();
});
```

**`fliperos.ready()` is required**: without it within 8 seconds FliperOS takes the theme as broken and opens another one. The lines about `boot.state` and `drawFlow` are explained in steps 9 and 10; they do nothing yet.

## Step 5: the buttons

Every button comes through `fliperos.input.on`, already translated from the cabinet's panel, joypads and keyboard. `ev.action` is a word: `up`, `down`, `left`, `right`, `b1` (choose), `b2` (back), `tab` (options) and a few more ([the full list](Themes.md#controls)). Held directions repeat by themselves, faster and faster, as in the classic frontend.

This is where the **directions are decided**: on HOME up and down walk the systems; on GAMES left and right walk the games (or up and down, if the person picks COLUMN in [step 8](#step-8-the-gear-and-tab-the-fliperos-menu)). One small function per screen keeps it easy to read:

```js
// ── Step 5: the buttons ──────────────────────────────────────────────
fliperos.input.on(ev => {
  if (ev.type !== "press") return;
  if (ev.action === "tab") return openSettings();
  if (ui.screen === "home") homeKey(ev.action);
  else gamesKey(ev.action);
});

function homeKey(a) {
  const rows = ui.systems.length + 1;               // the systems, then SETTINGS
  if (a === "up" || a === "down") {
    ui.sys = wrap(ui.sys + (a === "down" ? 1 : -1), rows);
    fliperos.sound("move");
    draw();
  } else if (a === "b1") {
    fliperos.sound("enter");
    if (ui.sys === ui.systems.length) openSettings();
    else openSystem().then(draw);
  }
}

function gamesKey(a) {
  // ROW: left and right walk the games; COLUMN: up and down.
  const column = ui.settings.layout === "column";
  const back = column ? "up" : "left", next = column ? "down" : "right";
  if ((a === back || a === next) && ui.games.length) {
    ui.game = wrap(ui.game + (a === next ? 1 : -1), ui.games.length);
    fliperos.sound("move");
    draw();
  } else if (a === "b1" && ui.games.length) {
    gameMenu(ui.games[ui.game]);
  } else if (a === "b2") {
    fliperos.sound("back");
    ui.screen = "home";
    draw();
  }
}
```

`fliperos.sound("move")` plays the frontend's sound (or the theme's own, when its `theme.json` has `sounds`). The SETTINGS row is the row after the last system: button 1 on it opens the menu.

## Step 6: drawing HOME and GAMES

`draw()` draws whichever screen is on. **HOME** puts the systems in a column, each with its emulator's icon and its number of games, and the gear row at the end; on the right, the chosen system's logo. Only 10 rows fit, so it shows the 10 around the cursor.

```js
// ── Step 6: HOME, the systems in a column ───────────────────────────
function draw() {
  if (ui.screen === "home") drawHome(); else drawGames();
}

function drawHome() {
  const rows = ui.systems.map(c => {
    const icon = fliperos.library.systemIcon(c);
    return '<div class="row">' + (icon ? '<img src="' + icon + '">' : "") + esc(c.name) +
      '<span class="n">' + esc(c.count) + "</span></div>";
  });
  rows.push('<div class="row"><img src="gear.svg">SETTINGS</div>');
  const first = Math.max(0, Math.min(ui.sys - 4, rows.length - 10));   // 10 rows fit
  const shown = rows.slice(first, first + 10).map((r, i) =>
    first + i === ui.sys ? r.replace('class="row"', 'class="row on"') : r);
  const cat = ui.systems[ui.sys];
  const right = cat
    ? '<img class="big" src="' + fliperos.library.systemLogo(cat) + '">' +
      '<div class="big-text">' + esc(cat.system ? [cat.system.maker, cat.system.year].filter(Boolean).join(" ") : "") + "</div>"
    : '<img class="big" src="gear.svg"><div class="big-text">THE FliperOS MENU</div>';
  $("screen").innerHTML = '<div class="systems">' + shown.join("") + "</div>" + right;
  $("top").textContent = "POCKET";
  $("help").textContent = "B1 OPEN   TAB SETTINGS";
}
```

`fliperos.library.systemIcon` and `fliperos.library.systemLogo` give the same icons and written logos the classic frontend draws, as addresses for an `<img>`.

**GAMES** reads the system's games with `fliperos.library.games(key)` and shows five pictures in a row, the middle one bigger, with the title, year and maker under it. `fliperos.library.media(game, "snap")` is the address of a game's screenshot, or `null` when it has none (then an empty box keeps the row in shape).

```js
// ── Step 6: GAMES, the games in a row ───────────────────────────────
async function openSystem(keepId) {
  const list = await fliperos.library.games(ui.systems[ui.sys].key);
  ui.games = list.items;
  ui.game = Math.max(0, ui.games.findIndex(g => g.id === keepId));
  ui.screen = "games";
}

function drawGames() {
  const cat = ui.systems[ui.sys];
  $("top").textContent = cat.name;
  $("help").textContent = "B1 PLAY   B2 BACK   TAB MENU";
  if (!ui.games.length) { $("screen").innerHTML = '<div class="title">NO GAMES</div>'; return; }
  const g = ui.games[ui.game];
  const title = '<div class="title">' + esc(g.title) + '<br><span class="sub">' +
    esc([g.year, g.manufacturer].filter(Boolean).join(" ")) + "</span></div>";
  if (ui.settings.layout === "column") {
    const first = Math.max(0, Math.min(ui.game - 3, ui.games.length - 7));
    const rows = ui.games.slice(first, first + 7).map((x, i) =>
      '<div class="row' + (first + i === ui.game ? " on" : "") + '">' + esc(x.title) + "</div>");
    $("screen").innerHTML = '<div class="list">' + rows.join("") + "</div>" +
      picture(g, "big") + title;
    return;
  }
  // ROW: the two games before, this one, the two after.
  let cards = "";
  for (let d = -2; d <= 2; d++) {
    const x = ui.games[wrap(ui.game + d, ui.games.length)];
    cards += picture(x, d === 0 ? "card on" : "card");
  }
  $("screen").innerHTML = '<div class="cards">' + cards + "</div>" + title;
}

// A game's screenshot, or an empty box of the same size when it has none.
function picture(game, cls) {
  const url = fliperos.library.media(game, "snap");
  return url ? '<img class="' + cls + '" src="' + url + '">' : '<div class="' + cls + '"></div>';
}
```

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/docs/img/wiki/theme-tutorial-row.webp" width="480" alt="Pocket's GAMES screen: five screenshots in a row, the chosen one bigger, the title and year under it">

A system can have 20,000 games. Drawing only five of them keeps the page light; for a theme with bigger lists or videos, see [Only what is on screen](Themes.md#only-what-is-on-screen).

## Step 7: playing a game

Button 1 on a game opens **the game menu**, which is FliperOS's and the same in every theme: PLAY, FAVOURITE, ACHIEVEMENTS and MORE. When it closes, `r.action` is `"play"` if the person chose to play. The animation before the game is the theme's: Pocket darkens the screen (the `launching` class in `style.css`), then calls `fliperos.launch`.

```js
// ── Step 7: playing a game ───────────────────────────────────────────
async function gameMenu(game) {
  const r = await fliperos.menu.game({ game });
  if (r.action === "play") {
    document.body.classList.add("launching");          // style.css darkens the screen
    setTimeout(() => fliperos.launch(game.id), 400);
    setTimeout(() => document.body.classList.remove("launching"), 1500);
  } else {
    draw();                                             // the star may have changed
  }
}
```

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/docs/img/wiki/theme-tutorial-gamemenu.webp" width="480" alt="The FliperOS game menu over Pocket: PLAY, FAVOURITE, ACHIEVEMENTS and MORE">

The page closes while the game runs, and opens again when it ends ([step 9](#step-9-coming-back-from-a-game)).

## Step 8: the gear and Tab: the FliperOS menu

The **SETTINGS** gear is just a way to open the **Tab menu**: both call `openSettings()`, which calls `fliperos.menu.open`. That menu is FliperOS's, the same in every theme, with **FRONTEND OPTIONS** (the theme, sounds, controls, clones, commercial mode...) and a **THEME OPTIONS** part where each theme puts its own lines.

```js
// ── Step 8: the gear and Tab open the FliperOS menu ──
async function openSettings() {
  const game = ui.screen === "games" ? ui.games[ui.game] : null;   // null on HOME
  const r = await fliperos.menu.open({
    game,
    options: [
      { key: "layout", label: "GAMES", values: [["row", "ROW"], ["column", "COLUMN"]], value: ui.settings.layout || "row" },
    ],
    onOption(key, value) {
      ui.settings[key] = value;
      fliperos.settings.set(ui.settings);               // kept for next time
      draw();
    },
  });
  if (r.refresh && ui.screen === "games") await openSystem(r.keep || (game && game.id));
  draw();
}
```

**`game`** is the game under the cursor, or `null` on HOME. With `null` the menu opens on FRONTEND OPTIONS; the GAME OPTIONS lines (classify, rename, scrape...) are still listed at the top, but do nothing, as in the classic frontend in a system without games.

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/docs/img/wiki/theme-tutorial-gear.webp" width="480" alt="The Tab menu opened from the SETTINGS gear, without a game: the cursor on FRONTEND OPTIONS">


**`options`** are your lines. Pocket has one, **GAMES: ROW or COLUMN**, so the person chooses which way the games go. `values` lists the choices as `[value, label]`. When the person changes it, `onOption` runs at once: Pocket keeps it with `fliperos.settings.set` (it survives restarts and new versions of the theme) and draws again, so the change shows behind the menu. A line with `action: true` instead of `values` closes the menu and says which one was chosen, in `r.action`.

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/docs/img/wiki/theme-tutorial-optmenu.webp" width="480" alt="The Tab menu's THEME OPTIONS with Pocket's line GAMES: ROW or COLUMN">

FliperOS adds **THEME SOUNDS** after your lines. `r.refresh` says the games changed in the menu (a game hidden, renamed or deleted): Pocket reads them again. With COLUMN, `gamesKey` (step 5) walks with up and down and `drawGames` (step 6) draws a list:

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/docs/img/wiki/theme-tutorial-column.webp" width="480" alt="Pocket's GAMES screen with COLUMN: the games in a list on the left, the screenshot on the right">

## Step 9: coming back from a game

The page closes during a game, and everything in `ui` is lost. So before each game FliperOS calls `fliperos.state.provider`, and gives back what it returned in `boot.state` when the page opens again. Step 4 already reads it, and reopens the same system at the same game.

```js
// ── Step 9: coming back from a game ──────────────────────────────────
// Before a game, FliperOS asks where the theme is (it comes back in boot.state).
fliperos.state.provider = () => ({
  screen: ui.screen,
  system: ui.systems[ui.sys] ? ui.systems[ui.sys].key : null,
  game: ui.games[ui.game] ? ui.games[ui.game].id : null,
});
```

## Step 10: FliperOS's own screens

Some screens belong to FliperOS: the waiting room of a [link or party](Linked-cabinets.md), a game being copied from another cabinet, a disc being read ([Physical media](Physical-media.md)). FliperOS runs them and reads the buttons; the theme only shows them. **A theme that skips this step shows nothing while they are open**, and the person waits in front of a still screen.

Each one comes in the `flow` event with a `title`, a few `lines`, a `progress` (0 to 1, or `null`) and its `buttons`. One plain box is enough for all of them:

```js
// ── Step 10: FliperOS's own screens ──────────────────────────────────
// The link's waiting room, a game being copied, a disc being read...
// FliperOS runs them and reads the buttons; the theme only shows them.
fliperos.on("flow", ev => drawFlow(ev.screen));

function drawFlow(s) {
  const box = $("flow");
  box.hidden = !s;                                       // null: none is open
  if (!s) return;
  const bar = s.progress == null ? "" :
    '<div class="bar"><div style="width:' + Math.round(s.progress * 100) + '%"></div></div>';
  box.innerHTML = '<div class="head">' + esc(s.title || s.head) + "</div>" +
    (s.lines || []).map(line => "<div>" + esc(line) + "</div>").join("") + bar +
    '<div class="keys">' + (s.buttons || []).map(b => esc(b.replace(":", " ").toUpperCase())).join("   ") + "</div>";
}
```

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/docs/img/wiki/theme-tutorial-flow.webp" width="480" alt="FliperOS's copy screen in Pocket's box: the title, the line, a progress bar and B2 CANCEL">

Each kind of screen also has fields of its own (the seats of the waiting room, the tiles of a disc), for a theme that wants to draw them better: see [Link, party and physical media](Themes.md#link-party-and-physical-media).

## Try it, then share it

- **On the cabinet**: choose Pocket in **Tab > Frontend options > Theme** (left and right, then button 1), or in **Setup > Frontend > FliperOS frontend > HTML themes**.
- **In the theme simulator**: pick Pocket. Its switches show the cases you cannot easily make on purpose: games without pictures, a vertical monitor, another cabinet on the network, each FliperOS screen.
- **To share it**, zip the `pocket` folder (right-click, compress), or run `/opt/fliperos/bin/fliperos-theme pack ~/themes/pocket` on the cabinet, which also checks it the way the installer does. Anyone installs it by dropping the zip in their `themes` folder.

## Going further

| You want | Where |
| --- | --- |
| Videos, and lists of thousands of games without slowing down | [Only what is on screen](Themes.md#only-what-is-on-screen) |
| Your own sounds and music | `sounds` and `music` in [theme.json](Themes.md#themejson) |
| A vertical monitor | `vertical` in theme.json, and `boot.screen.vertical` ([Starting](Themes.md#starting)) |
| Filters, favourites, clones, achievements, the game's info | [The games](Themes.md#the-games) and [The Tab menu](Themes.md#the-tab-menu) |
| Your own look for the game menu | `fliperos.menu.items` in [The Tab menu](Themes.md#the-tab-menu) |
| A complete theme to learn from | Esqueleto: copy it in the **Copy** button of **Setup > Frontend > FliperOS frontend > HTML themes** and read its `README.md`, a tour with recipes |
| Claude to write it with you | [With Claude](Themes.md#with-claude) |

## The whole main.js

The nine pieces together, as they are in the theme that made the pictures on this page:

```js
"use strict";

// ── Step 3: what the theme knows ─────────────────────────────────────
const ui = {
  screen: "home",       // "home" (the systems) or "games"
  systems: [],          // from fliperos.library.categories()
  sys: 0,               // the row under the cursor on HOME (the last one is SETTINGS)
  games: [],            // the games of the open system
  game: 0,              // the game under the cursor
  settings: {},         // this theme's options, kept by FliperOS
};

const $ = id => document.getElementById(id);
const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const wrap = (i, n) => (i + n) % n;

// ── Step 4: starting ─────────────────────────────────────────────────
fliperos.start().then(async boot => {
  ui.settings = boot.theme.settings || {};
  ui.systems = await fliperos.library.categories();
  // Back from a game: open where the person was (step 9).
  const was = boot.state;
  if (was) {
    const i = ui.systems.findIndex(c => c.key === was.system);
    if (i >= 0) ui.sys = i;
    if (was.screen === "games" && i >= 0) await openSystem(was.game);
  }
  draw();
  drawFlow(boot.flow);
  fliperos.ready();
});

// ── Step 5: the buttons ──────────────────────────────────────────────
fliperos.input.on(ev => {
  if (ev.type !== "press") return;
  if (ev.action === "tab") return openSettings();
  if (ui.screen === "home") homeKey(ev.action);
  else gamesKey(ev.action);
});

function homeKey(a) {
  const rows = ui.systems.length + 1;               // the systems, then SETTINGS
  if (a === "up" || a === "down") {
    ui.sys = wrap(ui.sys + (a === "down" ? 1 : -1), rows);
    fliperos.sound("move");
    draw();
  } else if (a === "b1") {
    fliperos.sound("enter");
    if (ui.sys === ui.systems.length) openSettings();
    else openSystem().then(draw);
  }
}

function gamesKey(a) {
  // ROW: left and right walk the games; COLUMN: up and down.
  const column = ui.settings.layout === "column";
  const back = column ? "up" : "left", next = column ? "down" : "right";
  if ((a === back || a === next) && ui.games.length) {
    ui.game = wrap(ui.game + (a === next ? 1 : -1), ui.games.length);
    fliperos.sound("move");
    draw();
  } else if (a === "b1" && ui.games.length) {
    gameMenu(ui.games[ui.game]);
  } else if (a === "b2") {
    fliperos.sound("back");
    ui.screen = "home";
    draw();
  }
}

// ── Step 6: HOME, the systems in a column ───────────────────────────
function draw() {
  if (ui.screen === "home") drawHome(); else drawGames();
}

function drawHome() {
  const rows = ui.systems.map(c => {
    const icon = fliperos.library.systemIcon(c);
    return '<div class="row">' + (icon ? '<img src="' + icon + '">' : "") + esc(c.name) +
      '<span class="n">' + esc(c.count) + "</span></div>";
  });
  rows.push('<div class="row"><img src="gear.svg">SETTINGS</div>');
  const first = Math.max(0, Math.min(ui.sys - 4, rows.length - 10));   // 10 rows fit
  const shown = rows.slice(first, first + 10).map((r, i) =>
    first + i === ui.sys ? r.replace('class="row"', 'class="row on"') : r);
  const cat = ui.systems[ui.sys];
  const right = cat
    ? '<img class="big" src="' + fliperos.library.systemLogo(cat) + '">' +
      '<div class="big-text">' + esc(cat.system ? [cat.system.maker, cat.system.year].filter(Boolean).join(" ") : "") + "</div>"
    : '<img class="big" src="gear.svg"><div class="big-text">THE FliperOS MENU</div>';
  $("screen").innerHTML = '<div class="systems">' + shown.join("") + "</div>" + right;
  $("top").textContent = "POCKET";
  $("help").textContent = "B1 OPEN   TAB SETTINGS";
}

// ── Step 6: GAMES, the games in a row ───────────────────────────────
async function openSystem(keepId) {
  const list = await fliperos.library.games(ui.systems[ui.sys].key);
  ui.games = list.items;
  ui.game = Math.max(0, ui.games.findIndex(g => g.id === keepId));
  ui.screen = "games";
}

function drawGames() {
  const cat = ui.systems[ui.sys];
  $("top").textContent = cat.name;
  $("help").textContent = "B1 PLAY   B2 BACK   TAB MENU";
  if (!ui.games.length) { $("screen").innerHTML = '<div class="title">NO GAMES</div>'; return; }
  const g = ui.games[ui.game];
  const title = '<div class="title">' + esc(g.title) + '<br><span class="sub">' +
    esc([g.year, g.manufacturer].filter(Boolean).join(" ")) + "</span></div>";
  if (ui.settings.layout === "column") {
    const first = Math.max(0, Math.min(ui.game - 3, ui.games.length - 7));
    const rows = ui.games.slice(first, first + 7).map((x, i) =>
      '<div class="row' + (first + i === ui.game ? " on" : "") + '">' + esc(x.title) + "</div>");
    $("screen").innerHTML = '<div class="list">' + rows.join("") + "</div>" +
      picture(g, "big") + title;
    return;
  }
  // ROW: the two games before, this one, the two after.
  let cards = "";
  for (let d = -2; d <= 2; d++) {
    const x = ui.games[wrap(ui.game + d, ui.games.length)];
    cards += picture(x, d === 0 ? "card on" : "card");
  }
  $("screen").innerHTML = '<div class="cards">' + cards + "</div>" + title;
}

// A game's screenshot, or an empty box of the same size when it has none.
function picture(game, cls) {
  const url = fliperos.library.media(game, "snap");
  return url ? '<img class="' + cls + '" src="' + url + '">' : '<div class="' + cls + '"></div>';
}

// ── Step 7: playing a game ───────────────────────────────────────────
async function gameMenu(game) {
  const r = await fliperos.menu.game({ game });
  if (r.action === "play") {
    document.body.classList.add("launching");          // style.css darkens the screen
    setTimeout(() => fliperos.launch(game.id), 400);
    setTimeout(() => document.body.classList.remove("launching"), 1500);
  } else {
    draw();                                             // the star may have changed
  }
}

// ── Step 8: the gear and Tab open the FliperOS menu ──
async function openSettings() {
  const game = ui.screen === "games" ? ui.games[ui.game] : null;   // null on HOME
  const r = await fliperos.menu.open({
    game,
    options: [
      { key: "layout", label: "GAMES", values: [["row", "ROW"], ["column", "COLUMN"]], value: ui.settings.layout || "row" },
    ],
    onOption(key, value) {
      ui.settings[key] = value;
      fliperos.settings.set(ui.settings);               // kept for next time
      draw();
    },
  });
  if (r.refresh && ui.screen === "games") await openSystem(r.keep || (game && game.id));
  draw();
}

// ── Step 9: coming back from a game ──────────────────────────────────
// Before a game, FliperOS asks where the theme is (it comes back in boot.state).
fliperos.state.provider = () => ({
  screen: ui.screen,
  system: ui.systems[ui.sys] ? ui.systems[ui.sys].key : null,
  game: ui.games[ui.game] ? ui.games[ui.game].id : null,
});

// ── Step 10: FliperOS's own screens ──────────────────────────────────
// The link's waiting room, a game being copied, a disc being read...
// FliperOS runs them and reads the buttons; the theme only shows them.
fliperos.on("flow", ev => drawFlow(ev.screen));

function drawFlow(s) {
  const box = $("flow");
  box.hidden = !s;                                       // null: none is open
  if (!s) return;
  const bar = s.progress == null ? "" :
    '<div class="bar"><div style="width:' + Math.round(s.progress * 100) + '%"></div></div>';
  box.innerHTML = '<div class="head">' + esc(s.title || s.head) + "</div>" +
    (s.lines || []).map(line => "<div>" + esc(line) + "</div>").join("") + bar +
    '<div class="keys">' + (s.buttons || []).map(b => esc(b.replace(":", " ").toUpperCase())).join("   ") + "</div>";
}
```

## Problems

- **Another theme opens instead of Pocket, with a message.** The theme did not call `fliperos.ready()` within 8 seconds, usually because a mistake in `main.js` stops the script. The error, with its line, is in `/opt/fliperos/logs/fliperos-ui.log` (the [web panel](Web-panel.md) shows the logs). `fliperos.log("text")` writes your own lines there.
- **The screen stays still during a link or a disc.** Step 10 is missing: FliperOS is showing one of its screens and the theme does not draw it.
- **A picture shows the browser's broken-image icon.** A file can be there and still be broken. Give each picture a fallback, as Esqueleto does (see the placeholder in [The games](Themes.md#the-games)).
- **The zip is refused.** A `NAME.fliperos-theme.zip.erro.txt` beside it says why, with the file and the line: a file type that is not allowed ([The rules](Themes.md#the-rules)), or code the installer refuses ([Security](Themes.md#security)).

## How it works

The theme is a web page in a small built-in browser (Chromium 87) that FliperOS opens on the tube, 320x240 scaled with sharp pixels. It reaches only the cabinet: every request outside it is blocked, so fonts and pictures go inside the theme. The SDK talks to FliperOS's frontend service over a local connection; the buttons, the sounds and the games are FliperOS's, so they work the same in every theme.

The theme on this page was run in the theme simulator's made-up cabinet and checked with `fliperos-theme pack` before it was written here.

## See also

- [Themes](Themes.md): installing, the rules, the whole SDK
- [FliperOS frontend](FliperOS-frontend.md): the classic frontend, which the default theme draws
- [Frontend controls](Frontend-controls.md): which button is `b1`, `b2` and `tab` on your panel
