A marquee display on top of the cabinet that follows what you do: the game you pick in the frontend, the game you open, its high scores, the versus score of a fight, the achievements you unlock. FliperOS works with two:

| Page | What it covers |
| --- | --- |
| [Pixelcade](Pixelcade.md) | The Pixelcade LED or LCD marquee: installing it, the paid art pack, the events it shows, DOFLinx effects during a game |
| [ZeDMD](ZeDMD.md) | The open-source LED display you build with an ESP32: installing it, what it shows, the startup animation, the firmware version and how to update it |
| [ArcadeDMD](ArcadeDMD.md) | The live score, lives and credits of MAME and RetroArch games, with a scene for each game: on by default, never in Matchmaker matches, updated by itself |
| [Versus score](Versus-score.md) | The match score of fighting games on the display, in GroovyMAME, RetroArch with FBNeo and Model 2 |
| [Scoreboard games](Scoreboard-games.md) | The list of games with the versus score and the high scores, and which emulator has each |

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/docs/img/zedmd-startup-led.gif" width="640" alt="The FliperOS startup animation drawn as the ZeDMD LEDs show it">

## What both show

Pixelcade and ZeDMD get the same events, and can be installed together:

| When | The display shows |
| --- | --- |
| A game is picked in the frontend | Its marquee or logo |
| The system changes in the FliperOS frontend | A bright line sweeps the panel and leaves the new system's written logo behind it (about 0.4 s, paced for the ZeDMD's USB link) |
| A game opens, from any frontend or emulator | On the ZeDMD, a 3D NOW PLAYING and the game's name coming in letter by letter (see [Setup > Marquee](#setup--marquee)), its high scores, then its marquee stays. On the Pixelcade, its high scores (or "Now Playing") scroll once, then its marquee |
| A fight is on | The versus score ([Versus score](Versus-score.md)) |
| An achievement is unlocked | The achievement, then the marquee again |
| The frontend is idle | The FliperOS logo animation |
| The FliperOS menu is open | The animation of the item under the cursor |
| The cabinet powers off | "Bye" |

No display at all? The web panel draws the same marquee in the browser, and makes a page of it for OBS ([Web panel: Frontend](Web-panel-Frontend.md#marquee), [Web panel: Live](Web-panel-Live.md#marquee-for-obs)).

## Art for the display

The ZeDMD, the web panel's preview and the OBS page look in `~/media`, in this order:

1. `dmd/<games folder>/<rom>.png` or `.gif`: art made for a 128x32 display (`dmd/mame/sf2.gif`); a GIF plays animated;
2. the scraped `marquee`, then `logo` images ([Scraper](Scraper.md)).

Without any picture, the game's name stays in the biggest letters that fit: one line, two lines, then up to four lines in a 5x7 pixel font (21 letters each); only a name longer than that goes in pages. A system's picture goes in `~/media/dmd/<system>.png`.

The name is the one the FliperOS frontend shows in its list (it passes it to the game), so a RetroArch game shows "1943: The Battle of Midway" and not its file name `1943`. From the other frontends it comes from the Attract-Mode Plus romlists or the ES-DE gamelists.

## Setup > Marquee

Everything about the marquee in one place (also in the web panel, Setup > Games > Marquee):

| Setting | What it does |
| --- | --- |
| Title effect | How the name comes in on the ZeDMD when a game opens. Left and right show each one on a drawn LED panel and on the ZeDMD itself. **Decode** (the default): every letter spins in grey and they settle from left to right. **Wave**: the letters spin one after the other, with a cursor under them. **Slot reel**: each letter rolls up and stops on the right one. **Now Playing table**: NOW PLAYING small on top and the name under it. **Name entry**: the A-Z bar of a high score entry, the cursor going to each letter, then END. **Off**: "Now Playing" and the name in pages, as before. |
| NOW PLAYING 3D intro | Before the name, a wireframe 3D scene (about 4 s): a coin rolls in on a floor, hops and bursts, the letters of NOW PLAYING come out of it spinning, do a wave and fall back into the floor. |
| DMD content | The game's art (its name when it has none), its name, or **ArcadeDMD**: in the games [ArcadeDMD](ArcadeDMD.md) knows, the live score, lives and credits after the opening (the others keep the art or the name; never in Matchmaker matches). The default. |
| High scores | The three best scores of an arcade game when it opens. |
| Versus scoreboard | The versus score of a fight ([Versus score](Versus-score.md)); off, the art stays. |
| First to (FT), player names | The first to mode of the scoreboard and the names on it. |
| Images > Art size | The game art (`~/media/dmd`, `marquee`, `logo`) whole, with black bars when its shape isn't 4:1, or **Fill the marquee**: the whole panel without stretching, cut around the logo. |
| Images > Colours | The game art in its own colours (**Original**), or **Monochrome**: like a pinball DMD, each dot lit at its brightness in one colour. The names and the animations keep their own colours. Original shows Saturation and its method; Monochrome shows its colour instead. |
| Images > Saturation (Original) | Makes the logo of the game art stand out: the logo more saturated and lit, the background darker, less coloured and out of focus. **Off** (the art as drawn), **Soft**, **Medium**, **Strong** and **Max**; at Strong and Max the dark parts also go down to black. |
| Images > Saturation method (Original) | How the logo gets stronger colours: **Natural** pulls them away from grey, every dot keeping its brightness; **HSV** scales every colour's saturation the same; **Vibrance** boosts the dull colours more than the strong ones; **Vivid** also lights every dot of the logo at full LED brightness. It does nothing with the saturation off. |
| Images > Monochrome colour (Monochrome) | 20 colours: first the FliperOS ones (orange, cyan, pink, purple, green, yellow, red, white), then LED and DMD classics (neon cyan, magenta, gold, pinball amber, DMD red, phosphor green, ice blue, blue, lime, teal, violet, warm white). Each dot of the picker is the colour itself. |
| Preview on the marquee | Plays the opening of a game on the ZeDMD as it is set now. |

The Images pickers show a preview too: the drawn LED panel and the ZeDMD show the art of a game with the value under the cursor. The web panel's marquee preview, in ZeDMD mode, shows the art size and the monochrome colour. The Pixelcade keeps its own colours.

The ZeDMD's USB link takes about 10 ms per frame plus 1 ms for every 8 changed dots, so every animation moves only a few letters at a time and gives each frame the time the link needs: nothing scrolls, nothing skips.

The Pixelcade uses its own artwork, which is licensed only for Pixelcade hardware, so FliperOS doesn't use it anywhere else.

## The FliperOS menu animations

In the FliperOS menu, the marquee follows the cursor. Each item has its own animation in the style of the logo: a synthwave sun with an animated icon and the item's name in neon chrome, with glitches.

| Item | Icon |
| --- | --- |
| FRONTEND | A joystick |
| SETUP | Two gears |
| DESKTOP | A monitor with windows and a mouse |
| SHELL | A terminal typing |
| POWER | The power symbol pulsing |

Entering an item keeps its animation through the submenus.

## The Matchmaker on the marquee

In the [Matchmaker](Matchmaker.md) each screen has its own scene on the ZeDMD. The web panel preview and the OBS marquee show the same animation; the Pixelcade gets a short text, and the game's art for the game you are looking at.

| When | The marquee shows |
| --- | --- |
| Connecting | The SONAR radar sweeping, CONNECTING |
| The update before playing online | UPDATE and its number, a progress bar |
| No server, banned, refused | OFFLINE and the reason, a cut cable with sparks |
| Just connected | HI and your nickname |
| A game's card | The game's art, with how many are in its room |
| A party in a favourite (or someone wants a duel) | PARTY! (or DUEL?), who opened it, the game, PRESS GREEN |
| The list left alone for 30 s | In turns, 10 s each: how many are playing and how many want a duel; the SONAR map, each cabinet a dot as far from the middle as its ping; the last duels of everyone, score and game |
| The duel cards | The card flipping over: the owner, the game, the FT and the ping; after your fist bump, the fist pulsing and WAITING FOR |
| Two fist bumps meet | DUEL!: the gloves touch, the two names, the FT |
| The party room | The path for 3 s (the padlock open on port 51888, or RELAY), then each place: the nickname, the ping bars, YOU for this cabinet |
| The last 3 s before the game | 3 2 1 FIGHT! |
| Copying the game | Both cabinets, arrows moving, the bar and the percentage |
| During an online duel | The usual score, with the network bars under it (green, yellow or red) |
| The result | YOU WIN! with fireworks or GG, the final score and the rival; W.O. when the other side left; REMATCH? while a rematch is asked; your wins in a row with flames, every other 10 s |

## How it works

- Every game goes through `fliperos-kms-run` or `fliperos-x11-run`, which call `fliperos-marquee launch` (it used to be called `fliperos-pixelcade`, and that name still works) in the background, so a game never waits for the marquee; the same helper sends the events to the ZeDMD through `fliperos-dmd`. The frontends' own events come from the Attract-Mode Plus plugin and the ES-DE scripts that FliperOS installs.
- The system logos are characters of Arcadeflow's logo font, drawn by `fliperos-syslogo` from the font and `data_systems.txt`, which ship in the image (`config/syslogo`, installed in `/usr/local/share/fliperos/syslogo`) with the permission of Arcadeflow's author. `fliperos-syslogo export DIR` writes every logo as a PNG. Systems the font does not have (the Sega Chihiro) use a PNG from `config/syslogo/extra` instead, which the marquee and the frontend find the same way (`fliperos-syslogo find` answers `extra`).
- The menu animations are made by `tools/marquee-logo-anim.py`; the graphical Setup sends each cursor move (`fliperos-marquee menu ITEM`), the text Setup the item you enter.
- The Matchmaker scenes are in `fliperos-dmd-mm`, next to `fliperos-dmd`; the Matchmaker sends `fliperos-marquee mm SCENE ...` when the screen changes, and the web panel draws the same GIF with `DMD_GIF=FILE fliperos-dmd mm SCENE ...`. The last duels come from the Matchmaker server.
- Achievements: `fliperos-cheevos watch` reads each unlock from the emulator's log and calls `fliperos-marquee achievement` ([RetroAchievements](RetroAchievements.md)).

See also: [DIY hardware](DIY-hardware.md#led-display-marquee-dmd), [Scoreboard games](Scoreboard-games.md).
