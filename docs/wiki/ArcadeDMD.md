[ArcadeDMD](https://github.com/Byoyoyo/ArcadeDMD), by Byoyoyo, shows the live score, lives and credits of MAME and RetroArch games on the LED display, with an animated scene for each game it knows (Metal Slug, Neo Geo fighters, Capcom CPS1/2/3, Cave, After Burner II, Sonic and more). FliperOS downloads it, keeps it up to date and runs it on the ZeDMD or the Pixelcade. It is on by default: **Setup > Marquee > During the game > Live score (ArcadeDMD)**.

## When it shows

| When | The display shows |
| --- | --- |
| A game ArcadeDMD knows opens | First the usual FliperOS opening (NOW PLAYING, the name, the high scores), then ArcadeDMD's scene with the live values |
| A game it doesn't know | The usual marquee: nothing changes |
| An achievement is unlocked | The achievement, then ArcadeDMD again |
| A Matchmaker match | Never: the Matchmaker scenes and the online score stay |
| A first to (FT) set | Never: the FliperOS scoreboard and WIN! stay |
| The game closes | The frontend's marquee, as always |

ArcadeDMD reads the game in GroovyMAME through its MAME plugin, and in RetroArch (FinalBurn Neo, Genesis Plus GX) through RetroArch's network commands. Nothing in the games or the emulators changes. Which games it knows, and how well each one is done, is in its [PROGRESS.md](https://github.com/Byoyoyo/ArcadeDMD/blob/main/PROGRESS.md).

## Turning it on and off

**Setup > Marquee > During the game**: *Live score (ArcadeDMD)* turns it on; *Game art* or *Game name* turn it off. The same choice is in the web panel (Setup > Games > Marquee) and in the on-screen menu's Marquee page. The games ArcadeDMD doesn't know keep the art or the name chosen before. Off, the engine closes, the MAME plugin isn't loaded and the display goes back to what it showed before.

It only runs with a ZeDMD or a Pixelcade installed (**Setup > Games > Extras**). The first time, it needs the internet to download (about 18 MB).

## Updates

ArcadeDMD updates itself: at each boot, and every 6 hours, FliperOS asks GitHub for its newest release and installs it, never during a game. Your own ArcadeDMD files stay (`config.json`, `runtime/`, `learned/`).

## Licence

ArcadeDMD is free for personal, non-commercial use, and can't be redistributed without its author's agreement. So it is not in the FliperOS image or repository: each cabinet downloads it from the [official repository](https://github.com/Byoyoyo/ArcadeDMD). A cabinet run in a business (rented, or in an arcade) needs the author's written agreement; ask on [its issues page](https://github.com/Byoyoyo/ArcadeDMD/issues).

## Problems

- **Nothing on the display in a known game.** Check that a ZeDMD or Pixelcade is installed and the setting is on, then `journalctl -u fliperos-arcadedmd` (the download) and `~/arcadedmd/runtime/arcadedmd.log` (the engine: `game: mslug "Metal Slug" -> scene mslug`).
- **A RetroArch game isn't seen.** ArcadeDMD reads RetroArch's arcade cores (FinalBurn Neo) and Genesis Plus GX. Other cores show the usual marquee.
- **The Pixelcade** goes to ArcadeDMD over its serial port while the scene is on, as with Visual Pinball, and back to the Pixelcade software after. This was only tried without the hardware.

## How it works

- **Files:** `config/fliperos-arcadedmd` (the service, the download and the output), `fliperos-arcadedmd.service` (runs as `fliperos`, starts with a ZeDMD or Pixelcade installed). ArcadeDMD itself goes in `~/arcadedmd`; `~/arcadedmd/.fliperos-version` is the release installed.
- **Updates:** `https://github.com/Byoyoyo/ArcadeDMD/releases/latest` redirects to the newest tag; the release's `ArcadeDMD-X.Y.Z.zip` is unpacked next to the old folder and swapped in at once. `fliperos-arcadedmd fetch` does it by hand, `latest` and `version` show the versions.
- **Drawing:** ArcadeDMD's own engine draws, unchanged, with its ZeDMD and Pixelcade outputs off. FliperOS gives it one output of its own: the ZeDMD frames go to `dmdserver` (`127.0.0.1:6789`) in `fliperos-dmd`'s turn (`fliperos-dmd.pid`), only after the opening has ended (`fliperos-dmd.pid.hold`), up to 30 frames per second. The Pixelcade takes the `/tmp/fliperos-pixelcade.hold` that stops the Pixelcade software.
- **The game:** `fliperos-groovymame` adds `-plugin hiscore,arcadedmd` and ArcadeDMD's plugin folder; `fliperos-kms-run` turns on RetroArch's network commands (port 55355). Both ask `fliperos-arcadedmd wanted`: on, downloaded, a display installed, and no Matchmaker (`fliperos-matchmaker.pid`) or first to (`fliperos-versus.ft`).
- **While it draws** (`$XDG_RUNTIME_DIR/fliperos-arcadedmd.owner`), `fliperos-marquee` doesn't draw the versus score or the game art over it.

See also: [LED displays](LED-displays.md), [ZeDMD](ZeDMD.md), [Pixelcade](Pixelcade.md), [Matchmaker](Matchmaker.md).
