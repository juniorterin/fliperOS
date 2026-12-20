A FliperOS package is one `.zip` with everything a game or a theme needs. There are three kinds, and **the end of the file name** says which one it is. This page is the map of the three, the format of the ROM packages, and how to install any of them from a program of your own (a download manager, for example).

| Kind | File name | Put it in | What happens there |
| --- | --- | --- | --- |
| **ROMs** | `TITLE.fliperos-EMULATOR.zip` | `~/roms/custom-packages` | It waits in the list until you install it |
| **PC game** (Windows or Linux) | `GAME.fliperos-customgame.zip` | `~/roms/custom-packages` | It waits in the list until you install it |
| **Frontend theme** | `NAME.fliperos-theme.zip` | `~/themes` | It installs by itself in a few seconds |

Over the network, the folders are `\\fliperos\roms\custom-packages` and `\\fliperos\themes`.

The `.deb` packages of the emulators are another subject: [Packages](Packages.md).

## Installing

ROM and PC game packages can be installed from:

- the **Setup**: **Setup > Games > Game Packages**;
- the [web panel](Web-panel-System.md#custom-games), in **Games**;
- the **desktop**: double-click the zip, wherever it is;
- a terminal or a program: [the commands](#installing-by-command).

A big package can come in parts (`.zip.001`, `.002`...): see [Installing a package](Custom-games.md#installing-a-package). For themes, see [Installing a theme](Themes.md#installing-a-theme).

## ROM packages

A ROM package has the games of one emulator or RetroArch core and what goes with them. `EMULATOR` is the name of the target: `FightingGames.fliperos-mame.zip`, `Shmups.fliperos-retroarch-fbneo.zip`. `/opt/fliperos/bin/fliperos-rompack targets --all --text` lists the targets of a cabinet.

Inside, every file has its path from the player's home, and installing puts it back there:

```
FightingGames.fliperos-mame.zip
├─ fliperos-package.cfg          what the package is (required)
├─ roms/mame/sf2.zip             the games (at least one file in roms/)
├─ bios/mame/qsound.zip
├─ media/snap/mame/sf2.png
├─ nvram/mame/sf2/...
└─ cheats/mame/sf2.xml
```

### The folders it can fill

| In the zip | What it is |
| --- | --- |
| `roms/` | the games |
| `bios/`, `.mame/artwork/`, `.hbmame/artwork/` | BIOS, parent sets, artwork |
| `media/` | pictures, videos, logos: `media/<kind>/<system>/<game>.<ext>` |
| `nvram/` | the memory of the machines: settings and scores |
| `save/` | saves and save states |
| `cheats/` | cheats |
| `.mame/cfg/`, `.mame/hiscore/`, `.hbmame/cfg/`, `.config/retroarch/config/` | per-game settings |

A package with a file anywhere else is refused whole, and so is one with an absolute path, a `..`, a link, a special file or a password.

### fliperos-package.cfg

A text file at the root of the zip, one `key=value` per line; lines starting with `#` are comments:

```
format=1
type=roms
title=Fighting Games
target=mame
label=GroovyMAME
game=sf2
game=mslug
```

| Key | Value |
| --- | --- |
| `type` | `roms` (required) |
| `format` | `1`, the version of the format |
| `title` | the name the screens show (without it, the one in the file name) |
| `target` | the emulator or core (without it, the one in the file name) |
| `label` | the name of the emulator on the screens |
| `game` | one line per game, the name of its file without the extension: the list and the count on the screens |
| `kinds`, `created` | what was packed and when, written by **Create package** |
| `group`, `entry` | a group of its own in the frontends, and its games |
| `meta` | the game details someone edited (title, year, category...) |

For `group`, `entry` and `meta`, let **Create package** write the file: `entry` and `meta` have several columns separated by tabs.

### Files that are already there

- **Not on the cabinet:** written.
- **There with the same contents:** left alone.
- **There with other contents:** kept, so a package does not erase your saves. The Setup asks whether to replace these files, and the command has `--replace`.

## PC game packages

The minimum is the folder `GAME/` with the game's files and a `GAME.cfg` beside it. The whole format is in [The package format](Custom-games.md#the-package-format), and what a game can and cannot reach on the cabinet in [Security](Custom-games.md#security).

## Making a package

**Game Packages > Create package**, in the Setup or in the web panel, makes both kinds from what the cabinet has. It is also the easiest way to see the format: make one and open the zip. Themes have their own page: [Themes](Themes.md#making-a-theme).

By command, a ROM package with two games and everything that goes with them:

```bash
/opt/fliperos/bin/fliperos-rompack create --target mame --title "Fighting Games" --game sf2 --game mslug
```

`--kinds bios,media` chooses what goes along (`bios`, `media`, `nvram`, `save`, `cheats`, `config`; without it, all of them).

## Installing by command

Run these on the cabinet, as the player (`fliperos`).

**ROMs:**

```bash
/opt/fliperos/bin/fliperos-rompack inspect --compare FILE.zip   # checks it and counts the new files
/opt/fliperos/bin/fliperos-rompack install FILE.zip             # --replace also writes over the different ones
```

**PC game** (`"My Games"` is the group it goes to, created if it does not exist):

```bash
sudo fliperos-setup --customgames install FILE.zip "My Games"
sudo fliperos-setup --customgames install FILE.zip "My Games" replace
```

Add `--portproton` to install PortProton first when a Windows game needs it and the cabinet does not have it (about 3 GB).

**Theme:**

```bash
/opt/fliperos/bin/fliperos-theme install FILE.zip
```

All of them end with status 0 when the package is installed. The PC game's ends with 3 when the game is already in that group and `replace` was not given. After a ROM or PC game package is installed the zip can be deleted; the theme's goes away by itself.

## Writing a download program

1. **Download under another name** (`FILE.zip.part`) and rename it when it is complete. A half zip in the folder shows as a package that cannot be installed.
2. **Keep the file name.** `FightingGames.fliperos-mame (1).zip`, as a browser names a second copy, is not a package any more.
3. **Put it in the right folder** and either leave it for the person to install or run the command.
4. **Look at the exit status**, not only at the text.

## Problems

- **The zip does not show in the list.** The name does not end like one in the table at the top of this page, or it is in another folder. Rename it or move it.
- **`fliperos-package.cfg is missing: not a FliperOS ROM package`.** The file is not at the root of the zip. Zip the files, not the folder they are in.
- **`... is outside the folders a ROM package can fill`.** Take that file out or put it in [one of the folders](#the-folders-it-can-fill).
- **The ROMs installed but a file is still the old one.** It was there with other contents: install again with `--replace`. It replaces saves too.

## How it works

- ROM packages: `config/fliperos-rompack` and `fliperos-setup/lib/rompacks.sh`.
- PC games: `config/fliperos-customgame` and `fliperos-setup/lib/customgames.sh`.
- Themes: `config/fliperos-theme`; `fliperos-themes.path` watches `~/themes`.
- On the cabinet the three programs are in `/opt/fliperos/bin`.

See also: [Custom games](Custom-games.md), [Themes](Themes.md), [Adding games](Adding-games.md), [Commands](Commands.md).
