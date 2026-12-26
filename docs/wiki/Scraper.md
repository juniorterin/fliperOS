The art of your games: covers, screenshots, logos, marquees, videos and descriptions. Most of it arrives by itself; **Setup > Games > Scraper > Scrape the games** fetches it all at once.

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/website/public/screenshots/frontend/list-more.webp" width="480" alt="Game information and art fetched by the Scraper">

## One scraper, every source

There is one scraper, and it runs in two ways:

| Way | What it does |
| --- | --- |
| **Automatically** | The FliperOS frontend fetches what a game lacks when the cursor stays on it for 2 seconds, and the *Auto scrape* service keeps fetching in the background, also during a game |
| **Scrape the games** | The same, for every game at once (or one folder), and at the end the arcade screenshots of progetto-SNAPS and the game lists of the other frontends |

Every source runs one after another, and each one only gets the games the ones before it didn't find:

1. **Arcade:** the information, screenshot, flyer, marquee and logo from the [Arcade Database](https://adb.arcadeitalia.net). When the Arcade Database is down, unreachable at that moment, or lacks a picture, the screenshot, cover and logo come from the MAME set of [libretro-thumbnails](https://github.com/libretro-thumbnails/MAME) (then the FBNeo set) by the game's MAME name ("Metal Slug 3 (NGM-2560)").
2. **Consoles:** the cover and screenshot from [libretro-thumbnails](https://github.com/libretro-thumbnails) (its GitHub copy: thumbnails.libretro.com went empty in December 2026), by the No-Intro name the game got from its CRC (see [FliperOS frontend](FliperOS-frontend.md)) or else by the file name.
   **Neo Geo CD:** almost every disc is an MVS game, so it also gets the Arcade Database information of its MAME set: year, maker, genre, players, buttons and the arcade-history text. The set comes from the disc's title in FBNeo's Neo Geo DAT ("Samurai Spirits ~ Samurai Shodown (Japan)" is `samsho`), in any folder. A game that only came out on CD (ADK World, Xeno Crisis) has no set and stays with step 4.
3. **Logos and videos:** from the art packs by torrent below, only the files of your games.
4. **The year, maker, genre, players and description still missing:** the sites of Skyscraper, in this order: **ScreenScraper** (every system), **TheGamesDB** (consoles and computers), **MobyGames** and **IGDB** (only with your key, see below) and **OpenRetro** (Amiga and the old computers). An arcade game goes to ScreenScraper only when the Arcade Database answered that it doesn't know it; the console-only sites never get arcade games.
5. **Arcade screenshots still missing:** [progetto-SNAPS](https://www.progettosnaps.net/snapshots/) by AntoPISA, the set GroovyArcade users know. Only in **Scrape the games**, since its pack is about 520 MB, and only when a game in an arcade folder has no screenshot.

**Art packs by torrent** brings the logos and videos of the arcade games you have, in the background.

The art goes to `~/media` ([ROMs, BIOS and artwork](ROMs.md#media)), where every frontend reads it. What the sites brought reaches the FliperOS frontend too: the title, year, maker, genre, players and description go in `~/.local/share/fliperos/lists/<system>.meta`, the description in `~/media/texto`. A title from a list or from **Rename** still wins.

## Scrape the games

It runs in the background: any key returns to the menu while it goes on, and opening it again shows the progress. While it runs, the automatic scrape waits. At the end it says how many games still lack something no source has, how many screenshots came from progetto-SNAPS and how many game lists were made.

A game tried once isn't tried again for 30 days; one whose fetch failed (no network, site down) is tried again in 6 hours. A game none of the sites knows is tried again in 7 days, or right away when you scrape its folder alone (not *All systems*).

### Scraper accounts

Nothing needs an account. These sites go further with one:

| Site | With the account | Account |
| --- | --- | --- |
| ScreenScraper | More games per day (without it, the anonymous daily limit stops the round, and it resumes six hours later) | User and password |
| MobyGames | Joins the scrape | Your API key (from your profile at the site) |
| IGDB | Joins the scrape | A Twitch client ID and secret |

The account is easier to type in the web panel's **Library > Art** than with a joystick. When a site stops answering for the day (the limit reached, the login refused, the site closed), the scrape goes on with the other sites and tries that one again in the next round.

### The other frontends

With **Attract-Mode Plus**, **ES-DE** or **Pegasus** installed, the end of each scrape makes their game lists of every folder the sites had data for: Attract-Mode Plus romlists, ES-DE gamelists, Pegasus metadata. A game no site knew stays in the list with its file name. The arcade folders of Attract-Mode Plus keep the list of **AttractPlus ROM List**, which has the real name of every set.

## Art packs by torrent

Logos and videos from torrents, without an account and without the daily limits of the sites. The screen comes filled with packs from the Internet Archive: logos and videos for MAME (also used by the RetroArch arcade cores), Naomi and Naomi 2, Atomiswave, Model 2 and Model 3.

- A pack **only downloads when its folders have ROMs**, and only the files of the games in them. A game that already has that art is skipped.
- The download runs in the background, even with a game open, and an interrupted one can be resumed.
- **Add a torrent** takes a pack of your own: a magnet link or a `.torrent` address, the kind of art and the folder it is for. The link of a pack that comes filled in can be changed too.

## How it works

- **The scraper** is `gui/feharvest.py`, run by `gui/fliperos-scrape` as the player (`--daemon` is the *Auto scrape* service, at the lowest CPU and disk priority). The games it tried are in `~/.local/share/fliperos/scrape-state.json`. **Scrape the games** is `fliperos-setup --scraper scrape` (`scraper_fliperos` in `lib/scraper.sh`): the torrents, then `fliperos-scrape`, then `scraper_snaps` and `scraper_lists`.
- **Skyscraper** (the Gemba fork, built into the image) runs one site at a time, with only the games the earlier sites didn't find, one folder at a time in batches of 10 (`--includefrom`). The real name the game got from its CRC goes in as an alias during the batch (ScreenScraper doesn't know MAME software-list names like `3ninja.zip`). Its cache (`~/.skyscraper/cache/<platform>`) is read into the FliperOS lists after each site.
- **The accounts** are in `/etc/fliperos/scraper-accounts`, readable by root only, with a copy for the player in `~/.config/fliperos/scraper-accounts`. They reach Skyscraper in a temporary `config.ini` (`userCreds`), never on the command line, where `ps` would show the password.
- **The lists** come from Skyscraper's cache (`--flags unattend,skipped`): ES-DE's go to `~/ES-DE/gamelists/<system>`; Attract-Mode Plus's to `~/.attract/romlists`, and any missing emulator and display is created, like GroovyArcade's `efc.sh`; Pegasus's `metadata.pegasus.txt` lives in the ROM folder. The images come out each as it came (the Setup's `artwork.xml`), not composited as in Skyscraper's default. The automatic scrape makes them again when the sites brought something (`fliperos-setup --scraper lists`), only for the folders whose cache changed.
- Skyscraper writes each type into a fixed folder name (`screenshots`, `covers`, `wheels`, `marquees`, `videos`), so `~/media/.skyscraper/<system>` has links with those names into `~/media` (on an external disk formatted as FAT, exFAT or NTFS, which can't hold links, that folder is `~/.local/share/fliperos/media-links/.skyscraper/<system>` on the internal disk, with the links pointing at the disk's `~/media`). The RetroArch core folders are scraped as the platform of the `systemid` in the core's `.info`.
- **progetto-SNAPS:** `/opt/fliperos/bin/fliperos-snaps` follows the site's guidelines: the pack names come from its Snapshots page, each pack through its download link, one at a time; the monthly update wins over the full set (about 520 MB). The packs stay in `/var/cache/fliperos/snaps` (about 1 GB unpacked), so another folder later downloads nothing again.
- **The art packs** are `config/fliperos-media-torrents`, run by `/opt/fliperos/bin/fliperos-mediapacks` (`fliperos-setup --mediapacks auto`, checked every 6 hours by the frontend). The torrent's file list is compared with your ROM names, and the rest is never downloaded. A pack that keeps its files in one `.zip` per letter (the MAME videos) would bring gigabytes for a few videos, so those files come one at a time from inside the zip over HTTP. The download is the same Transmission as the [Downloader](Downloader.md); each file goes to `~/media/logo/<games folder>` or `~/media/preview/<games folder>`, and the torrent is removed.
- The commands: `fliperos-setup --scraper status|sources|systems|account|scrape|lists|snaps|sync` (`lib/scraper.sh`).

See also: [ROMs, BIOS and artwork](ROMs.md), [FliperOS frontend](FliperOS-frontend.md), [Web panel: Library](Web-panel-Library.md#art).
