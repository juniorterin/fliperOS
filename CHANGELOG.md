# Changelog

What changed in each ISO published in [Releases](https://github.com/juniorterin/fliperOS/releases), in the format of GroovyArcade's releases. Each version's section is the text of its release: `tools/release-publish.sh` doesn't publish an ISO without its section.

## 0.37

**A first boot wizard, a full game filter, and updates 180 to 184**: 0.37 opens the Setup wizard on a new install, from the Wi-Fi and the controls to the emulators and the frontend. The frontend gets a filter that searches and combines criteria, the scrapers become one that goes through every source, and on an LED or LCD TV the menus fill the screen, with RetroArch shaders over the whole system.

**System changes:**

- **First boot wizard** (update 182): Wi-Fi, controls, time zone and keyboard, picture, sound, name, password, game disk, emulators, frontend and more, with the list of steps at the side; only the controls are required, the downloads wait for the end, and it goes on from the same step if the cabinet is turned off halfway. Also in Setup > System > Setup wizard
- **Time zone and keyboard layout** (update 182) in Setup > System and in the web panel
- **Full game filter** (update 182): button 5 searches by name, maker or year and combines genre, maker, year, players, buttons, control, rating and more, each option with its number of games; SIMILAR GAMES lists the 30 games most like the chosen one. Also in the Matchmaker and the web panel
- **One scraper for every source** (updates 181 and 182): each source gets only the games the ones before it did not find, in the background; a site that stops no longer stops the scrape, the frontend's automatic scrape uses the ScreenScraper account, and Wii and Neo Geo CD discs are looked up on their own system
- **Every screen fits LED and LCD TVs** (update 180): the menu, the frontend and the Matchmaker use the whole width of the TV with sharp square pixels; nothing changes on the tube
- **Screen filter** (update 180): a RetroArch shader over the games, the menus and the frontend, only on an LED/LCD output
- **Mouse** (update 180) in the menu, the frontend and the Matchmaker
- **Frontend** (updates 182 and 183): the rating in stars, the system's logo in full screen and its video at 60 frames per second, PlayStation games kept one per folder, icons for the ScreenScraper genres, left and right in a tab with a single system, and each Sega console with its own name in the RetroArch core folders
- **OSD** (update 182): the on-screen menu and the notices are drawn at the size of the game's own picture, sharp at any resolution
- **Matchmaker** (update 182): the notice of a party leaves the screen when the party ends, fills up or starts, and REMATCH is already chosen at the end of a duel
- **Fightcade** (update 180): FinalBurn Neo opens in a mode that the video card really shows, instead of stopping at "Problem setting ... display mode"
- **CPS-2 Recomp** (update 182): the games fill the screen again with its launcher 2.7
- **Network folder** (update 182): the systems of a NAS come back by themselves when the network is slow to start, and a NAS that is turned off no longer stops an update
- **Late updates at once** (update 182): a cabinet several updates behind downloads only the newest one and applies them all together
- **Also in update 182**: a single Bluetooth controller becomes player 1 as soon as it is mapped, and holding START in FinalBurn Neo (RetroArch) no longer opens the test menu

**Package changes:**

- `fliperos-librashader` (new, 0.12.1-1fliperos1): the RetroArch shader runtime of the screen filter, installed on demand
- `fliperos-hbgroovymame` (0.289.8-1fliperos1): HBMAME 0.289.8, installed on demand
- `fliperos-fbneo-ggpo` (1.0.0.3.20261217-1fliperos4): no mouse pointer over the games, installed on demand

**fliperos-setup changes:**

- The Setup wizard, the single scraper with its accounts page, the time zone and keyboard screens, and the screen filter in Video Setup
- `gui/fliperos-frontend`, `gui/feview.py` and the HTML SDK: the full filter, the rating, the full screen view, the screens for LED and LCD TVs and the mouse
- `gui/fliperos-matchmaker` and `gui/mmview.py`: the filter, the notice of a party that ended and the vertical layout

**Tool changes:**

- `config/fliperos-update`: several pending updates in one go
- `config/fliperos-deflicker.c` and `config/fliperos-vkfps.c`: the screen filter in OpenGL and Vulkan
- `config/fliperos-osd` and `config/fliperos-osd-x11`: the menu and the notices at the game's resolution
- `config/fliperos-fightcade`: the display modes tried before the game opens
- `tools/emulator-bump.sh` and `tools/emulator-release.py` (new): emulators rebuilt at their projects' latest code from the admin area
- `tools/screens/` (new): the catalog with every state of the frontend, the Matchmaker and the Setup

## 0.36

**PSP games, FinalBurn Neo online with GGPO, and updates 173 to 179**: 0.36 brings PPSSPP for PlayStation Portable games, FinalBurn Neo online with GGPO rollback in the Matchmaker, and CPS-2 Recomp matches between FliperOS cabinets. The system list gets tabs (ALL, ARCADE, CONSOLES, COMPUTERS) and is up to 6 times faster, the Matchmaker takes the faster path through Cloudflare's relay when the direct route goes a long way round, and 480i games fit the tube on amdgpu with GCN 2 cards, with a new 15 kHz kernel. Also: the web panel's Packages area for ROMs, PC games and themes, a game-box card before installing a package, and no more getting stuck when the internet is down.

**System changes:**

- **System tabs** (update 173): ALL, ARCADE, CONSOLES and COMPUTERS above the system ribbon in the frontend and the Matchmaker, each with an ALL tile; lists kept ready, so switching is up to 6 times faster; an hourglass from the first frame. Left and right go on to the next tab in a tab with one system (update 175)
- **PPSSPP** (update 174): PSP games in `~/roms/psp` (`.iso`, `.cso`, `.chd`, `.pbp`), full screen at 640x240 on the tube, with the OSD and the web panel's live screen; saves in `~/save/psp`, cheats in `~/cheats/psp`
- **A missing emulator is asked for first** (update 174): INSTALL THE EMULATOR? or DOWNLOAD THE CORE?, then the progress bar; the web panel closes PPSSPP, Copperline, Amiberry and xemu
- **Windows games get their Wine first** (update 175): a custom game whose Wine PortProton has not downloaded yet shows DOWNLOADING WINE and then opens, instead of "failed to fetch metadata"
- **Matchmaker** (update 176): when the direct path is slower than 120 ms the cabinets also measure Cloudflare's relay and move the match to it when it is clearly faster (Brazil to Chile from about 250 ms to about 60 ms); the RELAY ONLY option is gone
- **A window when a game does not open** (update 176): what happened and what to try, with a QR code for the log in the web panel and a LOG button
- **FinalBurn Neo online with GGPO** (updates 177 and 178): the FBNEO page of the Matchmaker plays in a standalone FinalBurn Neo with GGPO rollback, 2 to 4 cabinets, original clocks and refresh rates, one frame per frame of the tube; its games go in `~/roms/fbneo` (`~/roms/retroarch/fbneo` stays in the RetroArch core). The online match in the OSD menu as cards; the versus score counts only fights between two people; no cheats in any GroovyMAME party
- **480i on amdgpu with GCN 2** (update 179): on Kaveri, Kabini and Mullins and on the HD 7790, R7 260/360 and R9 290/390, a 480i game no longer comes out twice as tall on `amdgpu` (kernel 6.18.54-15khz.3, patch 11)
- **CPS-2 Recomp in the Matchmaker** (update 179): two FliperOS cabinets in the same match, its games get the SONAR gloves and a lobby, and the matches of its public lobby show in OUTSIDE FliperOS; its launcher no longer shows "Version X is out"
- **Packages in the web panel** (update 179): ROMs, PC games and themes in one Packages area, an upload board with one line per file, and Create a theme starting from the original theme
- **A game-box card before installing a package** (update 179), on the desktop and in Setup > Install games; PPSSPP, Amiberry and Copperline in Create package
- **Online without getting stuck** (update 179): SONAR, the frontend downloads and the Setup show TRY AGAIN / BACK when the internet or the server do not answer; big downloads give up after a minute almost stopped
- **Also in update 179**: FinalBurn Neo's icon and new games in its subfolders showing up on their own, HIDE THIS CLONE and DELETE PARENT ROM for clones of merged sets, and the splash preview working from the graphical Setup

**Package changes:**

- `fliperos-ppsspp` (new, 2.0-1fliperos1): PPSSPP, installed on demand
- `fliperos-fbneo-ggpo` (new, 1.0.0.3.20261217-1fliperos3): the standalone FinalBurn Neo with GGPO rollback, Switchres and the vsync lock, installed on demand
- `linux-image-6.18.54-15khz.3` and `linux-headers-6.18.54-15khz.3`: the 15 kHz kernel with the DCE8 interlace fix; cabinets updated over the network get it from `updates/kernel.list`

**fliperos-setup changes:**

- `gui/fliperos-frontend`, `gui/feview.py`, `gui/fenet.py` (new) and the HTML SDK: the system tabs, the emulator question, the game error window, the network notice, the package card and the clone options
- `gui/fliperos-matchmaker`, `gui/mmview.py`, `gui/cps2lobby.py` (new): the relay race, FBNeo and CPS-2 Recomp lobbies
- `screens/splash.sh`: the preview through `ui_text`

**Tool changes:**

- `config/fliperos-ppsspp` and `config/fliperos-fbneo-ggpo` (new): the launchers of PPSSPP and of the GGPO FinalBurn Neo
- `config/fliperos-cps2recomp`: party games and the launcher defaults
- `config/fliperos-portproton`: the Wine download before the game
- `config/web/customgames.js` and `config/web/rompacks.js`: the Packages area and the upload board
- `tools/publish-kernel.sh` (new) and `updates/kernel.list`: the kernel for cabinets updated over the network

## 0.35

**Shared games and themes checked for viruses, and updates 170 to 172**: 0.35 makes the packages people share safer. A custom game or a theme posted in the FliperOS Telegram group is checked by the FliperOS robot with ClamAV and VirusTotal and signed; the cabinet says "Verified by FliperOS" when you install it, warns when a package was not verified, and refuses one FliperOS found harmful or withdrew. Custom games now run in a closed box that sees only their own folder. Also: the live screen on Intel cards, games kept in region subfolders, the SONAR keeping the cabinet up to date, and game art back in the Matchmaker on HTML themes.

**System changes:**

- **Verified packages** (update 172): the robot of the Telegram group downloads the whole package, scans its programs with ClamAV, looks their hashes up on VirusTotal (never uploads them) and signs the verdict (Ed25519); the cabinet checks the signature when it installs a custom game or a theme and shows Verified, not verified (still installs), or refuses a package flagged or withdrawn. A package with a program VirusTotal has never seen waits for the FliperOS team before it is posted
- **Closed box for custom games** (updates 171 and 172): each shared custom game runs in `bwrap` and sees only its folder, its saves, its own Wine or PortProton prefix and your ROMs and BIOS read only; no internet unless the package asks for it with `net=yes` (the cabinet warns at install), and no `sudo`. Games you set up with your own command run as before
- **SONAR** (update 171): turning it on in a cabinet behind on updates installs the update first; an update released while it is on comes when you are back in the menus
- **Matchmaker** (update 171): video, logo and text of the games back in the HTML themes; a network folder with its server off no longer holds the screen
- **Intel cards** (update 170): the web panel's live screen without stripes (the Intel VA-API drivers)
- **Region subfolders** (update 170): a Batocera console with its games only in subfolders (`pcengine/Japan`, `pcengine/USA`) shows up, and the same game in two region folders shows once, with the other versions under it

**Package changes:**

- No FliperOS package changed: the `.deb`s are the ones of 0.34. The image gains `python3-cryptography` (to check the signed verdicts), from Ubuntu; `bubblewrap` was already in it

**fliperos-setup changes:**

- `lib/customgames.sh`: the verification at install, the sandbox and the `net=yes` warning
- `lib/batocera.sh`: games two folder levels down and versions across folders
- `gui/fliperos-matchmaker`, `gui/uimm.py`, `gui/feradar.py` and `gui/fliperos-ui`: the SONAR update and the Matchmaker art in HTML themes

**Tool changes:**

- `config/fliperos-sandbox` (new): the closed box (`bwrap`) of the custom games
- `config/fliperos-verify` (new): checks a package's signed verdict with the FliperOS public key
- `config/fliperos-theme` and `config/fliperos-customgame`: the verification and the sandbox
- `config/fliperos-stream` and `config/fliperos-extras`: the Intel VA-API drivers

## 0.34

**The Amiga on the tube, CPS-2 Recomp, and updates 158 to 169**: 0.34 brings two new kinds of games. The Commodore Amiga, CD32 and CDTV play in Copperline (or Amiberry) at the Amiga's own 49.92 Hz, filling the tube in 4:3, and AmigaVision, Amiga games and demos with their own launcher, installs as a game in that list and downloads in the background like the MAME ROM sets. CPS-2 Recomp plays Capcom's CPS-2 games as native programs, made for the tube, with challengers from outside in its own online lobby. Also in this ISO: the SONAR in every theme, the theme gallery in the Setup, the intro video, one bar for every notice, the whole Setup in the web panel, faster updates and the Matchmaker out of beta. Cabinets already installed get everything from the updates.

**System changes:**

- **Commodore Amiga** (updates 165, 166 and 168): Copperline (the default) and Amiberry, optional, installed from Setup > Games > Emulators & Games or by the first game opened from `~/roms/copperline` or `~/roms/amiberry`; the machine comes from the game (CD32, CDTV, AGA); Kickstarts in `~/bios/amiga`, or the free AROS. The Amiga runs at 49.92 Hz in a 4:3 screen that fills the glass, on a 31 kHz monitor too, and the on-screen menu stays inside the lines the tube shows
- **AmigaVision** (updates 165, 166 and 168): installed from the Copperline or Amiberry item in the Setup and listed as the game *AmigaVision*; its torrent (about 9 GB, checked against archive.org's SHA-1) goes to the Downloader, keeps going after you leave the Setup or restart, and is unpacked by itself at the end. Your AmigaVision saves are never overwritten
- **CPS-2 Recomp** (updates 160, 161 and 162): Capcom's CPS-2 games as native programs, optional, installed with the first game from `~/roms/cps2recomp` and kept up to date by FliperOS; each game fills the tube in the board's own mode with VSync, buttons and players in the Setup's order; with the SONAR on, challengers from outside join your game in its own online lobby, with rollback (`cps2recomp_challengers=0` turns it off). It is also a frontend of its own
- **Themes** (updates 158, 159, 160, 163 and 164): the SONAR and its question in every theme, with a theme's own SONAR switch; theme music on a loop; the theme gallery in Setup > Frontend (picture, author, Install, Copy, Delete) and the engine choice; one thing at a time when the frontend opens; the glove, online players, emulator, RECOMP tag and DMD score for custom themes; deleting a game keeps your place
- **Intro video** (updates 160, 161 and 162): Setup > Frontend > Intro video, or Tab > Frontend options, plays a video from `~/media/fliperos-intro` (or a theme's own) before the frontend, any button skips it, with no grey console in between
- **Notices** (updates 161 and 162): every short notice and the NOW PLAYING bar in one bar at the bottom, one at a time, in the classic look and the HTML themes; SONAR ON/OFF and TIME IS UP in the achievements bar; the SONAR shows only in games that play online
- **Neo Geo Launcher** (updates 160 and 161): a game that was never recompiled shows a progress bar and starts when it is done; the daily update only replaces a copy that works; the CPS-2 Recomp and Neo Geo Launcher libraries open in 480i on a 15 kHz tube
- **Web panel** (update 163): the whole Setup, with Menu sounds, the MAME keyboard encoder, missing frontends and building an emulator; the Recent filter; Play works with an HTML theme
- **Updates** (update 167): about a minute and a half faster, and only the 5 newest backups and downloaded updates are kept (over 10 GB freed on a cabinet that followed every update)
- **Matchmaker** (update 168): out of beta; its intro video works like the frontend's
- **Also** (updates 159, 160 and 161): lighter animated backgrounds, DuckStation opens again (the whole AppImage), Namco 246/256 and Chihiro in the Arcade list

**Package changes:**

- `fliperos-copperline` 1.4.0 (new, optional): the Copperline Amiga emulator
- `fliperos-amiberry` 8.5.0-1fliperos1 (new, optional): the Amiberry Amiga emulator
- `fliperos-cps2recomp` 2.5.0-1fliperos1 (new, optional): CPS-2 Recomp

**fliperos-setup changes:**

- `screens/setup-menu.sh`: Copperline, Amiberry, AmigaVision and CPS-2 Recomp items, the theme gallery, the frontend engine and the intro video
- `gui/feintro.py` (new): the intro video
- `gui/uiradar.py`, `gui/uiflow.py`, `gui/widgets.py` and `gui/themes/`: the SONAR in every theme, the notice bar and the new theme data
- `lib/audio.sh`, `lib/launcher.sh`, `lib/scraper.sh`, `lib/system.sh` and `lib/ui.sh`: menu sounds in the panel, the recomp launchers and the Amiga lists

**Tool changes:**

- `config/fliperos-copperline`, `config/fliperos-amiberry` and `config/fliperos-crt43` (new): the Amiga emulators and the 4:3 screen that fills the tube
- `config/fliperos-amigavision` and `config/fliperos-amigavision-link` (new): AmigaVision, downloaded through the Downloader
- `config/fliperos-cps2recomp` (new): CPS-2 Recomp and its online lobby
- `config/fliperos-downloader`: `fetch-file --background`, `fetch-status` and `fetch-cancel`, a single-file download that goes on in the background

## 0.33

**The consolidated rollback version, HTML themes for the frontend, the Neo Geo Launcher, and updates 132 to 157**: 0.33 closes the online play cycle. The Matchmaker plays with rollback only, GroovyMAME and HBGroovyMAME have GGPO's time sync, Flycast has Dojo's input delay and RetroArch a delay that adjusts to the connection; everyone online plays the same update, and the direct path between cabinets works more often, with the relay as the last resort. The FliperOS frontend can now be drawn by a theme made of HTML, CSS and JavaScript, and that is the default (the classic frontend opens on machines with 2 GB of memory or less, and whenever a theme does not open). The default theme is the classic frontend frame by frame, and Esqueleto is an example to start your own. Also in this ISO: the SONAR and online play straight from the frontend, the Matchmaker on the LED marquee, the Neo Geo Launcher with Neo Geo games recompiled to native code, real names for console games, console versions grouped like arcade clones, a PowerVR level in the flicker filter and the 8BitDo Ultimate 2 vibrating over Bluetooth, ten new animated backgrounds and the HTML frontend at 60 fps. Cabinets already installed get everything from the updates.

**System changes:**

- **Frontend themes in HTML** (updates 136, 146, 148, 149, 150, 154 and 155): a theme is a folder with HTML, CSS and JavaScript that the cabinet opens in a built-in browser (Qt WebEngine, drawn by the graphics card, no desktop). A `NAME.fliperos-theme.zip` dropped in `~/themes` installs by itself. The default theme draws the classic frontend and the Matchmaker pixel for pixel, with every screen: the Tab menu, Frontend controls, the SONAR, link, party and discs. Themes never reach the internet. Setup > Frontend > Themes picks the engine and the theme; the web panel has a theme simulator. HTML is the default engine except on machines with 2 GB of memory or less
- **Online from the frontend** (updates 136, 137, 140, 142 and 157): the SONAR shows which games are being played online and opens the Matchmaker on them; while few are online it also calls you to parties outside your favourites (any game you have up to 10 online, a favourite's genre up to 29); the ONLINE tile in the game menu; join anyone who is playing; the player menu; P2, P3 and up online; everyone online plays the same FliperOS update
- **Local link and party** (update 155): they say LOCAL now (LOCAL LINK PLAY, JOIN LOCAL PARTY...); another cabinet's party comes in the notification bar of the achievements and the SONAR, and holding START joins it; a cabinet only joins a host with the monitor the same way, and the notice says VERTICAL MONITOR or HORIZONTAL MONITOR when they differ
- **Matchmaker** (updates 136 to 147): rollback only online; GGPO time sync in GroovyMAME and HBGroovyMAME, the Flycast Dojo input delay and RetroArch's adaptive delay; the log of each online game kept on the server for 7 days; a direct path more often and the relay as a last resort; the host plays while waiting; SNES and other RetroArch consoles host parties; a party that drops mid-game; updates from inside the Matchmaker
- **LED marquee** (updates 141, 144, 145, 147 and 152): the Matchmaker on the marquee with its own scenes, Setup > Marquee, the ZeDMD emulator (update 156) with the on-screen menu and ArcadeDMD (update 157), ArcadeDMD's live score, one choice for what stays during the game, the Title effect, the retrowave look and PRESS GREEN
- **Game lists** (updates 132, 135, 138, 143 and 148): games in subfolders and Group by folder, `.zip` and `.7z` in the RetroArch folders, console and FBNeo games with their real names and the auto scrape bringing their data, console versions grouped like arcade clones (MAME software lists too), games copied into an empty folder showing up
- **Neo Geo Launcher** (updates 148, 149 and 153): optional, Neo Geo games recompiled to native code, installed with the first game, on the tube at 60 Hz with VSync; the panel buttons follow Button mapping and Buttons layout, and each player gets their own controller
- **Backgrounds** (updates 156 and 157): ten new animated backgrounds in the menu, the Matchmaker and the frontend (aurora, synthwave, plasma, tunnel, warp, lava lamp, circuit board, constellation, wireframe valley, bokeh), darkened behind the text; the HTML frontend at 60 frames per second
- **Video** (update 149): a PowerVR level in the flicker filter (the Naomi and Dreamcast anti-flicker), and the level chosen on the Interlaced hacks row itself
- **Controllers** (updates 151 and 152): the 8BitDo Ultimate 2 vibrates over Bluetooth, holding a button takes any player, alerts vibrate, and the screens say GREEN and RED instead of B1 and B2
- **Setup and web panel** (updates 133, 134, 140, 145 and 157): Frontend is its own Setup item, right after Games; Map controllers takes a held button at once; Open on the cabinet opens the graphical Setup, a readable achievements list, each menu item explains itself, the panel shows the games of the system you picked, and the usage report counts a reinstalled cabinet once

**Package changes:**

- `python3-pyqt5`, `python3-pyqt5.qtquick`, `python3-pyqt5.qtwebengine` and the QML modules of Qt WebEngine, for the HTML themes; `python3-serial`
- `fliperos-groovymame` 1fliperos6 and `fliperos-hbgroovymame` 1fliperos5: rollback with time sync, the savestate list, no empty box when a game opens
- `fliperos-flycast` 1fliperos5 and `fliperos-retroarch` 1fliperos2: the network log of each online game
- `fliperos-neogeo-launcher` 0.18 (new, optional): the Neo Geo Launcher

**fliperos-setup changes:**

- `gui/fliperos-ui`, `gui/fliperos-ui-shell`, `gui/uishell.qml`, `gui/uiserver.py`, `gui/uiflow.py`, `gui/uicontrols.py`, `gui/uiradar.py`, `gui/uimm.py`, `gui/sdk/` and `gui/themes/`: the HTML themes, their SDK, the default theme and Esqueleto
- `gui/feradar.py`, `gui/onlinebar.py` and `gui/feportmap.py`: the SONAR and the online paths
- `gui/felink.py`: the monitor orientation in the cabinet's presence on the local network
- `gui/fedmd.py`: the DMD badge and ArcadeDMD
- `gui/theme-skill/`: the skill that helps write a theme with an AI assistant
- `screens/setup-menu.sh` and `lib/system.sh`: Frontend themes, the engine, Setup > Marquee and the item descriptions

**Tool changes:**

- `config/fliperos-theme`, `fliperos-themes.path` and `fliperos-themes.service` (new): installing, checking and packing themes
- `config/fliperos-ui-engine` (new): the frontend engine, HTML or classic
- `config/fliperos-dmd-mm` and `config/fliperos-arcadedmd` (new): the Matchmaker on the marquee and the live score
- `config/fliperos-neogeo-launcher` and `config/fliperos-sdl-order.c` (new): the Neo Geo Launcher and its players in the Setup's order
- `config/web/themesim.*` (new): the theme simulator in the web panel

## 0.32

**The installed disk boots on every board, and updates 126 to 131**: after installing to an SSD, some PCs went back to their setup and listed only the DVD drive, because the bootloader was only at the generic EFI path. The installer now adds a FliperOS entry to the firmware's boot list. Also in this ISO: a simpler update screen, System Update with the FliperOS updates, What's new typed out like an RPG, TV static where a game has no art, a cleaner Matchmaker game list, ROM packages for every RetroArch core and the anonymous usage report. Cabinets already installed get everything from the updates.

**System changes:**

- **The installed disk in the boot list** (update 130): the installer and Recovery Mode > Reinstall the bootloader copy Limine to `EFI/fliperos/` too and, when the stick booted in UEFI, add a **FliperOS** entry to the firmware's NVRAM (first in the boot order, replacing older FliperOS entries). Many boards (HP, Lenovo, Dell, several AMI ones) don't list an internal disk by the removable path `EFI/BOOT/BOOTX64.EFI` alone. In BIOS (legacy) mode, the protective MBR is marked active. A disk installed with an older ISO gets the entry from Recovery Mode on this one
- **Updates** (update 127): one screen with Install now, Read what changes and Not now, one progress bar, and "FliperOS is up to date"; Setup > System > System Update installs the FliperOS updates too; What's new types out page by page like an RPG
- **Frontend** (update 127): silent TV static where a game has no video, screenshot or box art, in every view, on the game page and in the Matchmaker
- **Matchmaker** (update 128): the player figure and count at the end of each game's row, and an empty panel for a game nobody plays
- **ROM packages** (updates 126 and 130): every RetroArch core lists its games (cores with `_` in the name, such as Beetle Saturn, had an empty list), and a file dated before 1980 no longer stops a package
- **Anonymous usage report, on by default** (update 129): once a day, the version, the hardware, the features in use and the games played with their speed; never names, passwords, files or the IP. Setup > System > Usage report turns it off

**Package changes:**

- `efibootmgr` in the image, for the installer's boot entry

**fliperos-setup changes:**

- `lib/install.sh`: `install_boot_entry`, the firmware boot entry (UEFI) or the active protective MBR (BIOS)
- `screens/patches.sh`, `screens/whatsnew.sh`, `lib/update.sh`, `lib/progress.sh` and `gui/widgets.py`: the update screens, System Update and What's new
- `gui/feview.py`, `gui/mmview.py` and `gui/feping.py`: the TV static, the Matchmaker game list and the peer ping
- `lib/system.sh` and `screens/setup-menu.sh`: Setup > System > Usage report

**Tool changes:**

- `config/fliperos-rompack`, `config/fliperos-customgame`: files before 1980, and the error's reason on the screen
- `config/fliperos-report` and `fliperos-report.service` (new): the anonymous usage report; `config/fliperos-playlog`: the games played
- `config/fliperos-vkfps.c` and `config/fliperos-deflicker.c`: the screen's refresh rate next to the FPS
- `tools/verify-iso.sh`: checks that `efibootmgr` is in the image

## 0.31

**FliperOS Matchmaker (beta), and updates 117 to 125**: the cabinet plays online. The Matchmaker is a frontend for duels and parties with cabinets anywhere: the players looking for a fight show as cards to swipe, two fists that meet start a first-to duel with a signed record, open parties take up to ten players, GroovyMAME and HBGroovyMAME play with rollback and Flycast with GGPO (Dreamcast too), and the game comes from the other cabinet when you don't have it. **It is in beta**: it is being tested between real cabinets now. Also in this ISO: a 15 kHz tube and a 31 kHz monitor on one cable, custom games on a 31 kHz monitor, the GunCon in PC games with mods, and ROM packages that see a Batocera disk, go in parts and carry what each emulator needs. Cabinets already installed get everything from the updates.

**System changes:**

- **FliperOS Matchmaker, beta** (updates 117 and 124): Start Matchmaker in the FliperOS menu, or Setup > Games > Frontend. One page per emulator (GroovyMAME, HBGroovyMAME, Naomi, Naomi 2, Atomiswave, Dreamcast and the RetroArch cores with net play) with ONLINE NOW on top; a lobby per game (LOOKING, PLAYING with the score, IN PARTY, cable or Wi-Fi and the ping); duels by swiping cards (left passes, right sends a fist, first to 3 to 15 or free play) with DUEL!, the result, REMATCH with the sides swapped and REPORT; online parties with QUICK JOIN and knock-to-join; the game copied cabinet to cabinet, only over a direct connection. Each match has its own WireGuard tunnel, direct first, through a relay that carries only the inputs when the routers block it (RELAY ONLY keeps the IP hidden). FairPlay: the same build on both sides, the game in sync, no cheats, save states, pause or fast forward in a duel, the one who leaves loses, at most 20 counted duels a day between the same two players, results in a record signed by the server. The NICK#tag goes in the cloud backup, sealed with a 6-digit PIN. The cabinet is online only while the Matchmaker is open
- **Rollback in GroovyMAME and HBGroovyMAME** (update 124): online, the game goes on with a guess of the other player's input and redoes up to 8 frames, unseen and unheard, when the real input arrives; on the cable at home the lockstep stays. The Z80 now starts with its temporaries zeroed, so two machines with the same inputs keep the same state
- **Dreamcast parties** (update 124), online and on the cable, through Flycast's GGPO: both cabinets start from a factory console memory and blank VMUs, and yours come back at the end
- **Screen switch** (update 118): Video Setup > Screen Switch reads which monitor is on the cable (its EDID) and uses that screen's video: the tube keeps its 15 kHz modes, a 31 kHz monitor gets 640x480 and 480p, each with its own settings. Off until you turn it on
- **Custom games on a 31 kHz monitor** (update 120): 240p and the 240p hack open at 640x480, a game bigger than the monitor gets the size it asked for scaled into the monitor's mode, and super resolution only where the card needs it
- **The GunCon in PC games** (update 119): the screen flash is drawn over Windows games that PortProton runs, and BepInEx, MelonLoader and the ASI Loader get their DLL loaded first (The House of the Dead Remake's ArcadeMod works with the GunCon)
- **Batocera disks** (updates 117 and 119): Game Packages, Download BIOS, the arcade lists, the marquee and net play see the consoles of a Batocera disk or a RetroNAS; their pictures, videos and gamelist.xml data show in every frontend and the web panel, without writing in the Batocera folders
- **ROM packages** (updates 117, 121, 122 and 123): packages in parts with the same size field as PC games, a clone with its parent's art, short download names for long packages, the art every frontend shows (OpenBOR's too), each emulator's extra files (MAME samples and artwork, the Namco 246/256 dongle, Keisho states, Dreamcast memory cards, RetroArch remaps), and one line per system: Flycast as Dreamcast, Naomi, Naomi 2 and Atomiswave, Keisho as Model 2 and Model 3
- **Setup** (update 124): the menus that had lost their icons have them again, Network's items no longer share one, and the frontend list keeps its tiles with the Matchmaker in it

**Package changes:**

- `fliperos-groovymame` 0.289.222f-1fliperos3 and `fliperos-hbgroovymame` 0.289.6-1fliperos2: the rollback patch (`packaging/patches/groovymame/0002-rollback.patch`) and the Z80 fix (`0003-z80-zero-temporaries.patch`, `hbgroovymame/0004-z80-zero-temporaries.patch`)
- `wireguard-tools` in the image, for the Matchmaker's tunnels

**fliperos-setup changes:**

- `gui/fliperos-matchmaker`, `mmview.py`, `mmdata.py`, `felink.py`, `feonline.py`, `feident.py`, `fews.py`: the Matchmaker, the online party and duel, rollback chosen when both GroovyMAME builds have it, the Dreamcast GGPO settings, the identity and its PIN
- `screens/main-menu.sh`: Start Matchmaker after Start frontend; `config/fliperos-sessions.conf`: the Matchmaker is no longer hidden
- `gui/theme.py` and `gui/widgets.py`: the missing icons, and the carousel holds up to 14 items
- `lib/screens.sh` and `screens/video-setup.sh`: Screen Switch; `lib/rompacks.sh`, `lib/batocera.sh`: the ROM packages and Batocera disks

**Tool changes:**

- `config/fliperos-online-tunnel` (new): the WireGuard tunnel of each match, run as root for the Matchmaker
- `config/fliperos-customgame`, `config/fliperos-rompack`, `config/fliperos-gamemeta`: the 31 kHz modes, the loaders' DLLs, packages in parts and per system
- `server/matchmaker/`: the Matchmaker's server (lobby, duels, parties, FairPlay, signed records), with its admin CLI
- `tools/matchmaker/shots.py` and `site-media.py`: the Matchmaker's screens for the website and the README

## 0.30

**Network folder, ROM packages, cheats and updates 105 to 116**: the games of a NAS, RetroNAS or another PC are played where they are, as one more disk; Game Packages carry ROMs with their BIOS, art and saves to another cabinet, and packages over 2 GB go in parts; each emulator reads its cheats from `~/cheats`; the versus scoreboard got first to (FT) on the LED marquee; a Batocera disk is used where its real games are; and an arcade monitor on VGA gets a picture from the boot even when the Setup was done on a PVM.

**System changes:**

- **Network folder** (update 113): Setup > Games > Folders > External storage > Network folder, and the web panel's System > Setup > Games, ask for the computer, the user and the password, list its shared folders and open the one you pick at every boot in `/media/fliperos` (a systemd mount with an automount, so a NAS that starts after the cabinet works without a restart). A RetroNAS or a Batocera share with `batocera/roms/<console>` goes straight to the Batocera filesystem, each console a system of the frontends; a computer that is off is skipped after 2 seconds
- **Game Packages** (updates 105, 106 and 111): Custom games becomes Game Packages, with PC Games, ROMs and Create package. A ROM package (`TITLE.fliperos-EMULATOR.zip`) carries the games of an emulator or RetroArch core with, each one optional, the BIOS and parent sets they need, every type of art, NVRAM, saves, cheats and per-game settings, and can bring a group of its own with a system logo; the web panel picks the games with the frontend and MAME filters and edits each game's details. A package over 2 GB is cut in parts (`.zip.001`...) at the size chosen in the panel, 2000 MB by default; a double click on any part, or dropping all of them in the panel, joins and installs it. **Emulators & Games > Restore FliperOS settings** puts an emulator's settings back to FliperOS's, keeping a copy in `~/config-backup`
- **Cheats** (update 107): `~/cheats` has one folder for each emulator that reads cheats (MAME, HBMAME, PCSX2, PCSX2x6, DuckStation, Flycast, Dolphin) and one for each RetroArch core that has them, and each one finds its game's file when it starts; GroovyMAME and hbgroovymame have the cheat engine on, and the old cheat folders become links to the new ones
- **Versus scoreboard** (update 109): first to 1 to 10 with the players' names on the LED marquee, the winner with WIN! and fireworks; PLAY FT and a version picker on the web panel's game page, and the Marquee card with Art, Scoreboard or FT
- **Batocera disk** (updates 108 and 112): every folder that looks like Batocera is compared and the one with the most games wins (an old copy of its empty folders was taken before); a disk set up on the wrong folder is fixed at boot or with `fliperos-setup --batocera repair`; a Batocera disk on ext4 no longer stops the updates, and RetroArch saves on it again
- **ZeDMD and the marquee** (updates 108 and 109): a system change is a sweep that keeps up with the panel's USB link, Now Playing and the high scores go in still pages, and the 3D logo no longer shows up in the middle of a game
- **16:9 crop** (updates 108 and 110): the game sees the whole 1280x720 (Wine with `UseXRandR=N` and `UseXVidMode=N` in the prefix), so PortProton games open again
- **Arcade monitor on VGA** (updates 114 to 116): a VGA or DVI-I output without an EDID is always forced on at boot (`video=VGA-1:...e`), since the card sees the monitor only by the 75 Ω load that a PVM has and many arcade monitors (often behind a J-PAC) don't; cabinets set up that way get the `e` from the update. On the VGA of an APU that comes from a DisplayPort bridge chip (Kaveri, Trinity, Richland: `CRT1: NUTMEG` or `TRAVIS` in the kernel log), the `e` made the kernel skip the detection, where the driver reads the bridge, and every boot was black, even on a PVM (update 114; update 115 takes it out). There the output is turned on right after the detection instead, as CRT Emudriver's emulated EDID does on Windows (update 116)
- **MAME from the FliperOS frontend** (update 109): the games go through the launcher again (marquee, log, game outputs, cloud backup, scoreboard), and HBMAME no longer crashes opening CPS2 games (player 4 keypad keys under names MAME doesn't know)

**Package changes:**

- None: the `.deb`s of the image and of the `packages` release are the ones of 0.29

**fliperos-setup changes:**

- `lib/netshare.sh` and `screens/storage.sh`: the network folder; `lib/batocera.sh`: the folder with the most games wins, and the repair
- `lib/rompacks.sh` (new), `lib/customgames.sh`, `lib/emulators.sh` and `screens/setup-menu.sh`: ROM packages, packages in parts and Restore FliperOS settings
- `lib/video.sh`, `lib/drm.sh` and `screens/output-test.sh`: the forced analog output (`video_forces_output`, `video_analog_force_refresh` for the update), the DisplayPort bridge read from the kernel log (`drm_dp_bridge`) and its output turned on after the detection (`video_force_after_detect`, `force_after_detect=1` in `fliperos.conf`, and `video_bridge_force_undo` for the update)
- `lib/launcher.sh`: a row of `sessions.conf` with `hidden` in a sixth column stays out of the Setup, first boot and web panel lists (`hidden_frontends=1` in `fliperos.conf` shows it); `gui/fliperos-matchmaker`, `mmview.py`, `mmdata.py`, `fews.py` and `feonline.py` are an online program still being built, kept hidden that way

**Tool changes:**

- `config/fliperos-rompack` and `config/fliperos-gamemeta` (new): building, inspecting and installing ROM packages, and the edited game details; `config/fliperos-customgame`: packages in parts (`parts`, `join`)
- `config/fliperos-dmd`, `config/fliperos-pixelcade` and `config/fliperos-versus`: the ZeDMD sweep and pages, and first to on the scoreboard
- `config/fliperos-roms`, `config/mame.ini`, `config/retroarch.cfg`, `config/fliperos-x11-run` and `config/smb.conf`: the cheats folders and their share
- `config/fliperos-video-force` and `config/99-fliperos-video.rules` (new): the udev rule that runs the detection of a bridge VGA and then turns it on
- `tools/telegram-customgame.py` and `tools/telegram-translate/`: the Telegram group's package robot (names, warnings) and the translation worker

## 0.29

**Sega Chihiro with xemu, and updates 100 to 104**: the Sega Chihiro arcade board (Virtua Cop 3, House of the Dead 3, Ghost Squad, OutRun 2 SP, Crazy Taxi High Roller and others) runs in xemu, which installs itself the first time you open one of its games and prepares the game from its disc; the desktop got a Setup at 240p, a screen that scrolls with the controller pointer and a double click that installs a custom-game package; Dolphin and RAHasher are in their newest releases. This ISO gathers updates 100 to 104; cabinets already installed get everything from the updates.

**System changes:**

- **Sega Chihiro** (update 104): a system for `~/roms/chihiro` with the xemu emulator (the Chihiro build by Tovarichtch, an optional package that is not in the image). A game is its disc (a `.7z` from the TOSEC set, a `.cue`, a `.gdi` or a `.chd`): the first time you open it FliperOS installs the emulator, reads the disc and downloads only that game's key file from the MAME romset, using the link of the Downloader (the one you saved or the one the image ships), and builds the game image with a progress bar. It has its own system logo, video through Vulkan on AMD cards (OpenGL froze the GPU of a Radeon R7 240), sound through ALSA, the emulator's CPU and GPU speed-ups, the buttons of your panel or pad from Setup > Joysticks > Button mapping (coin, start, stick and b1 to b7, the same in every game), and in the gun games the GunCon 2 buttons and a shot off the screen no longer open the emulator's menu. Tried on a cabinet with Virtua Cop 3; the other games use the same code but were not tried.
- **Frontend** (update 104): PLAY goes straight to the progress bar when the game still needs the emulator, a core, the unpacking of a Namco game or the conversion of a Chihiro disc, instead of turning the TV off and showing the bar afterwards
- **Desktop** (updates 100 to 104): on a 31 kHz monitor the desktop always gets its 640x480 at 31.5 kHz (an EDID from a DisplayPort or HDMI to VGA converter made the X pick a mode the monitor refuses); the Setup opens at 240p on the tube; the screen scrolls with the controller pointer when a window is bigger than it; double-clicking a `GAME.fliperos-customgame.zip` installs the game, and the package has its own icon; custom games get an optional **Icon** and are listed once in the Games menu; the on-screen keyboard only comes up on a click
- **Custom games** (updates 102 and 103): windows wider than 640 pixels (854x480, 720x576) are no longer cut off on the right, since the flicker filter restarts when the screen size changes; new **16:9 crop** for games that only run in a widescreen picture
- **On-screen menu** (update 103): Video configuration and Controller configuration are separate pages; Controller configuration has GunCon 2 and Joystick to keyboard
- **Boot splash** (update 104): on a 31 kHz monitor the text theme is drawn in the 640x480 that the tube shows, so the title and the bar are no longer cut off
- **Midway 2D games** (update 101): they go back to GroovyMAME's own mode (400x254 at 54.7 Hz), undoing the forced 320x240p of update 65
- **Odin** (update 104): cabinets that had the factory 320x240 line now open it at 640x480, since the emulator's window does not go below that

**Package changes:**

- `fliperos-dolphin` 2609b (the net play patch still applies) and `fliperos-rahasher` 1.8.5, both in the `packages` release
- New optional package, published in the `packages` release and installed on demand, not in the ISO: `fliperos-xemu-chihiro` 0.8.134 (the `perf-experimental` branch of the Chihiro fork, pinned to a commit, with the ALSA audio driver added to its SDL3 by a patch). The other `.deb`s of the image are the ones of 0.28

**fliperos-setup changes:**

- `gui/fliperos-frontend` and `gui/feview.py`: the Sega Chihiro system (its logo, the progress bar of the game's preparation) and PLAY going straight to the bar
- `screens/setup-menu.sh`, `lib/customgames.sh`, `lib/downloader.sh`, `lib/scraper.sh`, `lib/frontends.sh` and `lib/splash.sh`: the package installer window, the Downloader link used by the Chihiro key, the Chihiro system in the frontends and the 31 kHz splash size

**Tool changes:**

- `packaging/packages/fliperos-xemu-chihiro.sh` and `packaging/patches/xemu-chihiro/` (new): the recipe of the xemu package and its ALSA patch; `fliperos-dolphin.sh` and `fliperos-rahasher.sh` move to their newest releases (the RAHasher recipe now initialises only the submodules the tag has)
- `config/fliperos-chihiro`, `config/fliperos-chihiro-input` and `config/fliperos-chihiro-prepare` (new): the wrapper that opens xemu, the one that writes the keys of each game and the one that prepares a game from its disc; `config/chihiro/` carries the netboot converter and the table of games
- `config/fliperos-downloader` (`fetch-sets`) and `config/fliperos-syslogo` (extra logos): the key download and the system logo of the Chihiro

## 0.28

**Emulators that install themselves, a Map controllers screen, and a new full screen**: HBGroovyMAME (HBMAME with Switchres), Odin (Sega Hikaru and Gaelco 3D) and the AnyBOR core (OpenBOR in RetroArch) are not in the image: each one downloads and installs itself the first time you open one of its games; Setup > Joysticks > Controllers / Arcade panel is now a menu with eight player slots set by holding a button and a live tester for every pad and panel; the frontend's full screen has a wheel of logos and groups the clones; and the on-screen menu captures a picture and a 30 s video of the game. Cabinets already installed get all of this from updates 93 to 99.

**System changes:**

- **Emulators that install themselves** (updates 93, 94 and 99): three systems that do not come in the image. **HBGroovyMAME** is HBMAME with Switchres, in `~/roms/hbmame`: each game opens in its own video mode on the CRT, with the audio kept in step with the video, party play on 2 or more cabinets, multi-screen games and the high scores on the Pixelcade, in the web panel and in the cloud backup; the clones that come inside the zip of their parent show up in the lists. **Odin** runs the Sega Hikaru (Air Trix, Brave Firefighters, Planet Harriers, NASCAR Arcade, Star Wars Racer Arcade, Virtual-On 4) and the Gaelco 3D boards (ATV Track, Smashing Drive, Football Power, Radikal Bikers, Speed Up, Surf Planet), in `~/roms/odin`: Vulkan with the amdgpu driver, OpenGL with the others; 640x480 on every monitor (interlaced, 480i, on a 15 kHz tube: its window has a minimum of 640x480); the panel's hat moves the stick, the wheel and the aim; and Download BIOS brings `hikaru.zip`, `mie.zip` and `tms320c31.zip`. **AnyBOR** is a libretro core for OpenBOR with 322 engine profiles that opens the paks of the OpenBOR system in RetroArch (the engine of Games > OpenBOR stays); `~/roms/openbor` is now a shortcut to `~/roms/retroarch/anybor`, and the games already in it are moved there one file at a time, nothing overwritten. The first time you open a game of one of them, the frontend downloads the package (5 to 50 MB, with the progress bar) and the game opens. The AnyBOR core includes OpenBOR 3400 and 3741, whose license forbids selling the code or the binaries. Tested with test ROMs and three paks, not yet on a CRT
- **Map controllers** (update 98): Setup > Joysticks > Controllers / Arcade panel is a menu with Map controllers, Keyboard encoder, Add LPT joysticks, Haptic events and Lights. Map controllers has eight player slots, two per line: hold a button on a controller until the bar fills and the card takes it. A card with a controller has its own menu (Player, Type, Visual layout, Mapping, Buttons layout and Test controller), and a controller without a player keeps its mapping. **Test controller** lights every button, direction, stick and trigger live, with a drawing for Xbox, PlayStation, GameCube, Super Nintendo, NES, Dreamcast, Saturn, Mega Drive, Neo Geo CD and Nintendo 64 pads and for the arcade panels. A game opens with the controllers in player order (Flycast and the Flycast Dojo give port 1 to the first one Linux lists, so the USB controllers are replugged by software when they are out of order), and Odin takes player 1 and 2 from the Setup
- **Stereo or mono** (update 98): Setup > Audio Setup > Stereo or mono; Mono mixes both channels and plays the same sound on both outputs, for a cabinet with a single speaker. The installer asks it right after the video step and the web panel has it under Audio. Audio Setup keeps its icons and shows each item's current value in its hint
- **Frontend** (updates 93 and 95): the full screen has a wheel of logos on the right (five at a time, seven on a vertical monitor) that turns edge-on after 2 seconds, with the game's logo above its name and a neon ball-top in the corner; in the grid and in full screen the clones are grouped, with a badge saying how many versions a game has and a dialog that lists them; the PHYSICAL MEDIA row sits in its own container; the music starts with a random song each time, never the last one; the main menu shows the number of the update installed next to the version (V0.28, u99)
- **On-screen menu** (update 97): Media capture, with a camera icon, takes a Thumbnail of the screen and a 30 s Preview video at 60 fps with the game's sound, saved where the frontend looks for the game's art; Configuration has a gear icon and Close is now Close OSD menu
- **Web panel** (update 96): the Live screen page has a Turn on the live screen button on the stage when the service is installed but off
- **Website**: a Share button above the Wiki button, with a text for each network (X, Instagram, Facebook, LinkedIn and Telegram) and language, and HBGroovyMAME and Odin among the highlights of the home page

**Package changes:**

- Three optional packages, published in the `packages` release and installed on demand, not in the ISO: `fliperos-hbgroovymame` 0.289.6, `fliperos-odin` 0.1.1 and `fliperos-anybor` 0.2.48 (the core built at a pinned commit). The `.deb`s of the image are the ones of 0.27

**fliperos-setup changes:**

- `gui/padtest.py` (new), `gui/widgets.py`, `gui/theme.py`, `gui/feinput.py`, `screens/joysticks.sh`, `lib/buttons.sh` and `config/fliperos-buttons` (new): Map controllers, the player order and the live tester
- `gui/feview.py` and `gui/fliperos-frontend`: the wheel of logos, the grouped clones and their dialog, the random music, the update number on the main menu and the PHYSICAL MEDIA row
- `lib/audio.sh`, `screens/setup-menu.sh`, `screens/install-progress.sh` and `screens/first-boot.sh`: Stereo or mono and the installer's sound step
- `lib/emulators.sh`, `lib/scraper.sh` and `lib/frontends.sh`: HBGroovyMAME, Odin and AnyBOR as systems of the frontends
- `config/fliperos-core`, `config/fliperos-emulators` and `config/fliperos-roms`: a package that brings an emulator or a core when its first game opens, and `~/roms/openbor` as a shortcut to the core's folder
- `config/fliperos-osd`: Media capture
- `config/fliperos-web` and `config/web/`: the Turn on button of the Live screen and Stereo or mono

**Tool changes:**

- `packaging/packages/fliperos-hbgroovymame.sh`, `fliperos-odin.sh` and `fliperos-anybor.sh` (new): the recipes of the three optional packages; `tools/publish-packages.sh` and `tools/publish-changed-packages.sh` publish them
- `website/scripts/check-share.mjs` (new): checks the Share texts (the size limit of each network, and that they were reviewed at the latest update); `tools/make-update.sh` runs it
- `tools/video/gui_rec.py` and `tools/video/gifs/setup_zoom.py`: the Setup's zoom in video

## 0.27

**Sounds and music, folders and disks, and a Games page for custom games**: the Setup and the frontend share six sounds, each with its own file and volume, and the frontend plays music with a now-playing bar; Folders is now Folder shortcuts and External storage, which can format a disk and use a Batocera filesystem where it is; custom games have one Games page with editing, group logos and renaming; the Setup and the game menu of the frontend are animated; and Fightcade, Wine and PortProton games open where they failed. Cabinets already installed get all of this from updates 86 to 92.

**System changes:**

- **Sounds and music** (update 91): Setup > Audio Setup > Menu sounds has six sounds (the cursor moving, Enter, Back, a game opening, a game closing and an alert dialog), each with a file picked in a file picker (WAV, OGG, MP3 or FLAC, in `~/media/fliperos-sounds`) and a volume of its own. The frontend's Tab > FRONTEND SOUNDS is the same set (change a file or a volume in either place and the other follows) and adds the music: a file, or a subfolder of `music/` played at random, its volume, PAUSE MUSIC (off by default) and the volume of the game preview video. A NOW PLAYING bar slides in when a song starts: it is only as wide as the name needs, stays clear of the screen's edges, and runs a name that does not fit. FliperOS comes with retrowave sounds (soft sine waves with a warm echo) and with three songs (BurtySounds, Musinova and kaazoom, from Pixabay, distributed with the authors' authorization and credited in the README), copied to `~/media/fliperos-sounds/music` the first time (a song you delete does not come back). The sound of a game preview video now comes out together with its picture (the frontend measures the ALSA delay, about 0.3 s with Live screen sound, and the picture waits that long). Opening the frontend, the desktop or the shell plays only the game-open sound, and so does PLAY in a game's menu
- **Folders and disks** (update 89): Setup > Games > Folders is two things. **Folder shortcuts** (formerly Link) sends one FliperOS folder to another disk, with the list saying what each folder keeps and where a shortcut points; **External storage** is for a whole disk: use a second disk for the ROMs, BIOS, art, saves and downloads (moved here from Setup > System > Storage), **Format this disk** (ext4 or exFAT, asking twice and refusing a disk the system or the FliperOS folders use), and **Batocera filesystem**, which uses a disk that keeps its games the way Batocera does (`batocera/roms/snes`…) where it is, with the core you choose for each console and nothing copied. The frontend asks once, with the Batocera logo, when such a disk is plugged in, and offers a plain new disk for the ROMs, BIOS, art and saves. The screens and the web panel say where a folder really is when it is on another disk. Scraping works with `~/media` on an exFAT, FAT or NTFS disk
- **Animations in the Setup and the frontend** (updates 89 and 90): entering an item in the Setup zooms in from where you left it, and going back zooms out (0.3 s); the Setup and the frontend ask for vsync (no tearing). The menu of a game (PLAY, the star, the +) opens animated and each tile plays its effect before it acts (PLAY lights green and the picture switches off like a tube TV as the game opens); the button you pick moves also in link and party games (the globe spins, a wave runs along the cabinets, the seats fill), and the game page (the +) plays its parts one after the other. Sharp steps with no blurred scaling. Not seen on a CRT yet
- **Custom games** (updates 86 to 88): one Games page in the web panel (send a zip into a group, a filter, cards with Open, edit, download and a menu), an installed game edited in one form (mode, information, executable and runner, command, controller map, art, Test on the cabinet), Download rebuilding the package with the settings and the `.key` that changed, Create package making many packages at once in a table; a group has a one-colour logo (uploaded or one of the 322 system logos, on the marquee, the ribbon and the list) and can be renamed with everything that goes with it; Create package > Test records 30 s at 60 frames per second with the game's sound; "Does the game already work with the joystick?" and a Close button in Test on the cabinet; Play and Close in the web panel see a custom game (Windows games included); custom Windows games of 32 bits open on cards that use the Mesa Vulkan driver (OpenGL until the driver is there)
- **Fightcade and Wine** (update 86): Naomi and Atomiswave games open (Fightcade's Flycast gets the arcade BIOS from `~/bios/dc`); Wine games, Fightcade's FBNeo included, can change the screen mode (`libxrandr2:i386`); the web panel no longer breaks while Fightcade's lobby or an emulator without the FPS layer is open, and shows the frame rate of FBNeo, FBA and SNES9x
- **Interlaced filter and on-screen menu** (updates 86 and 88): custom Windows games that open through PortProton get the flicker filter (through the compositor, at the level of Video Setup > Interlaced hacks); the on-screen menu no longer goes black when the filter level changes, and a page that takes a moment shows a small ring with a spinning comet instead of staying still
- **MAME 2010** (update 87): the unlocked arcade memory also comes for the RetroArch arcade core (Tekken 3, Tekken Tag Tournament, Soul Edge, Soul Calibur, Dead or Alive++, Street Fighter EX and EX 2, Street Fighter Alpha 3, Rival Schools, Star Gladiator 2, Kikaioh and Ultimate Mortal Kombat 3)
- **Button mapping** (update 86): GroovyMAME opens with the panel's six buttons however the mapping was saved
- **USB Wi-Fi adapters** (update 88): adapters that start as a CD-ROM with their own drivers (the Realtek RTL8188GU and similar) switch to Wi-Fi by themselves (`usb-modeswitch`); not tried yet with a real adapter
- **Web panel** (updates 86 and 88): Playing now, the marquee preview and the volume sit in one aligned grid, and the Games page's filters fade and scroll at the edge
- **Frontend** (update 86): a video with no sound track plays anyway
- FliperOS is written FliperOS everywhere, never in capitals, with the "OS" in another colour where the name is drawn (update 88)

**Package changes:**

- No FliperOS package changed: the `.deb`s are the ones of 0.26. The image gains `exfatprogs` (to format a disk as exFAT) and `usb-modeswitch` with `usb-modeswitch-data`, from Ubuntu

**fliperos-setup changes:**

- `gui/fesound.py` (new), `gui/sounds/` (new), `screens/sounds.sh` (new), `lib/audio.sh`, `gui/fliperos-gui`, `gui/serve.py`, `gui/fliperos-frontend`, `gui/feview.py`, `gui/fevideo.py` and `config/fliperos-tty1`: the sounds, the music and the preview sound in sync
- `lib/batocera.sh` (new), `screens/storage.sh` (new), `lib/storage.sh`, `lib/folders.sh`, `screens/folders.sh`, `gui/festorage.py` (new) and `config/batocera-systems.list` (new): Folder shortcuts, External storage, Format and the Batocera filesystem
- `gui/navfx.py` (new), `gui/feview.py`, `gui/theme.py`, `gui/tiny.py` and `gui/fliperos-frontend`: the zoom, vsync and the animated game menu and game page
- `lib/customgames.sh`, `screens/setup-menu.sh` and `config/fliperos-web`: the Games page, group logos and renaming, Create package and Test on the cabinet
- `lib/scraper.sh`: the Skyscraper and ES-DE link folders stay on the main disk when `~/media` is on a disk without links

**Tool changes:**

- `tools/make-default-sounds.py` (new): makes the default sounds, `fliperos-setup/gui/sounds/*.wav`
- `tools/video/frontend_motion.py` (new) and `tools/video/gifs/setup_sounds.py` (new): record the animations of the frontend and the Setup for the site and the Telegram group
- `tools/make-update.sh`: `--no-telegram` publishes an update without the post in the group

## 0.26

**One disk for everything, Keisho for Model 2 and Model 3, and a smoother frontend**: a second or external data disk gets the whole FliperOS folder structure and can hold the ROMs, BIOS, art, saves and downloads; Keisho (the former SM2-Emu) runs Model 2 and Model 3 and Supermodel is gone; the frontend no longer stalls when switching systems; and the web panel shows all of the machine's hardware with a report to copy. Cabinets already installed get all of this from updates 78 to 85.

**System changes:**

- **Storage** (update 85): a data disk you plug in (8 GB or more, writable) gets a `fliperos` folder with `roms` (one folder per emulator and per RetroArch core), `bios`, `media` (one folder per type of art), `nvram` and `save`; Setup > System > Storage lists the disks and **Use** links the five folders of the home to the disk's (what was there stays beside, as `old-roms`…), so everything the Downloader, the Scraper and the art packs download, and the saves, go to the second disk; **Back to the main disk** undoes it. `storage_auto=off` in `fliperos.conf` turns the automatic folders off. The web panel opens the same screen on the cabinet
- **Keisho** (updates 80 and 83): the Model 2 emulator SM2-Emu is now Keisho (github.com/Keisho-Emu/Keisho) and also runs Model 3, so Supermodel is gone; it comes as a package (no more building on the cabinet), uses Vulkan with the amdgpu driver and OpenGL with the others, and has the game outputs patch (gun recoil, ammo, life, round wins, credits) built in. Model 3 memory files stay (Keisho reads Supermodel's format); the link games Scud Race, Daytona USA 2 and Dirt Devils go through Keisho (not raced there yet)
- **Frontend** (update 85): switching systems no longer stalls and the frame rate is smoother (the emulators' files, the art and the system icons are read in the background); the first button after the cabinet sat idle works (the attract mode swallowed it); with no year and no developer the list's icons rise into the empty line
- **Custom games** (updates 78, 79, 83, 84 and 85): the video mode "240p hack" (a game that only runs at 640x480 sees it, the tube gets 240p); a Windows game opens with PortProton, Wine or Wine Staging and uses Vulkan or OpenGL by the video card's driver (`wine_renderer=` forces one); year, developer, logo and a group icon you choose; nothing stays running after a game; a game with its controller mapped to keys opens without seeing the joystick; "Take a photo" and "Record 10 s" in Test on the cabinet put the picture and video in the package; the web panel shows the link to download a finished package, and Custom games is an area of its own in it
- **Video cards that only do super resolution** (update 79): OpenBOR, Ikemen GO and MUGEN games fill the wide mode, and a game that doesn't fill the screen shows a "VIDEO CARD WARNING" on the on-screen menu; the "Video card changed" question no longer shows up falsely after a boot
- **On-screen menu** (updates 78 and 84): opens over the games that draw through X without OpenGL (Mugen, Fightcade) and over every PortProton game; saving a created or cleared controller map says the game may need a restart
- **Web panel** (updates 82, 84 and 85): System opens on Setup; Status shows the whole hardware (motherboard, CPU and socket, PCI addresses, the sound output in use, sound cards, disks, connected devices) with **Copy full report** for a help request (no IP or MAC addresses); Logs has Copy log; Send packages has a drag-and-drop area with the progress of the upload and of the install
- **Haptic feedback** (updates 84 and 85): modern gamepads vibrate in the Setup menu, in the frontend and when a frontend or game opens, closes or fails to start, with a preset per event in Setup > Joysticks > Haptic events; it vibrates only when the action happens
- **Cloud backup** (updates 81, 84 and 85): custom folders go with the settings; the automatic sync is on by default, every hour and on shutdown, and leaving the Setup sends the settings at once; the first sync shows a progress bar in the Setup and in the web panel
- **Dolphin** (update 85): Wii games open in 4:3 (`wii_aspect=16:9` in `fliperos.conf` for the wide picture) and NKit images open without the "NKit Warning"
- **Desktop and installer** (update 85): the Onboard on-screen keyboard only opens by itself with the joystick; taking the stick out and restarting at the end of the installation no longer prints an error
- The `ps1`, `custom` and `custom-packages` folders of `~/roms` exist from the first login (update 82)

**Package changes:**

- `fliperos-keisho` 0.9.63.20261116-1fliperos1 (new): Model 2 and Model 3, with the GunCon 2 aim patch
- `fliperos-supermodel` removed

**fliperos-setup changes:**

- `lib/storage.sh` (new) and `screens/setup-menu.sh`: Setup > System > Storage; `fliperos-setup --storage list|prepare|use|unuse`
- `lib/customgames.sh`, `screens/setup-menu.sh` and `config/fliperos-customgame`: year, developer, logo and group icon; the Windows game runner and its renderer (`config/fliperos-wine-renderer`, new)
- `gui/feview.py`, `gui/felink.py`, `gui/fedata.py` and `gui/fliperos-frontend`: the background reads and the attract mode that no longer swallows the first press
- `screens/install-progress.sh`: unmounts the install medium before the restart

**Tool changes:**

- `tools/styleguide.py` (new): makes `docs/styleguide/index.html`, a page for developers with the colours, type, icons and components of the web panel and the Setup, and an audit of what is off the standard
- `tools/publish-changed-packages.sh`: publishes only the `.deb` files that changed

## 0.25

**Custom games are the heart of this ISO**: any game that isn't a ROM (a Windows game through PortProton, a Linux game, a PC port, a homebrew) joins the cabinet like a system of its own, with its picture, video, text and controls in the FliperOS frontend. A game travels as one file, `GAME.fliperos-customgame.zip`, holding the game folder, the art, the video mode, the controls, buttons and players, the controller-to-keyboard map and PortProton's settings. Install it from Setup > Games > Custom games or from the web panel, which also makes packages (with a preview of the frontend card and a test run on the cabinet before packing), installs them from cards like the frontend's, and adds many games at once in a table. A PC game that only takes the keyboard gets Controller configuration in the on-screen menu: you choose which button sends each key. Also in this ISO: the wheel calibration redone (it closed by itself as soon as the wheel turned) with a new graphical screen that tests the pedals, every button in its real place and the force feedback; achievements on screen and in the frontend; game shortcuts for the emulator menu and exit; the whole Setup in the web panel, redesigned; faster cloud backup with Google sign-in; and the graphical Setup menu, which the 0.24 image had lost. Cabinets already installed get all of this from the Setup's own update (updates 67 to 77).

**System changes:**

- **Custom game packages** (updates 73, 74 and 77): `config/fliperos-customgame` packs, checks and installs `GAME.fliperos-customgame.zip` (the game folder, `GAME.cfg` with name, platform, exe or command, video mode, category, controls, buttons and players, `GAME.jpg`, `GAME.mp4`, `GAME.txt`, the `GAME.key` controller-to-keyboard map and PortProton's `GAME.ppdb`). Packages live in `~/roms/custom-packages` (older ones move there in the System Update); the check lists every problem of a package at once, and the minimum is the folder and a `.cfg` with name, platform and exe or command (without a mode the game opens in 640x480i). A folder already laid out like a package fills in the art, `.key`, `.ppdb` and `.cfg` by itself
- **Setup > Games > Custom games** (updates 73 and 77): the groups as tiles with their game count, the games with their pictures, **Install games** (the group is asked, the last one comes marked, and the package can go once installed), **Create package**, **Delete group** (an empty group could never go before) and All new; the submenu Games > Custom games in the desktop menu
- **Custom games in the web panel** (updates 74 and 77): the tabs Games, Install packages (cards with picture, video, scrolling text and control icons, 10 per page, with search, filter and order, the media read from inside the zip) and Create package (card preview, Test on the cabinet: the game opens from its folder without installing, and the `.key` made in the test goes into the package); the package structure and an example shown in the panel; many games at once in a table (typed, picked in lists, imported from a folder or pasted from a spreadsheet, each wrong cell marked with the reason)
- **Controller configuration** (update 73): the on-screen menu of a custom game has a keyboard on the screen where each button gets a key, for PC games without joystick support; a game without a `.key` opens it by itself
- **PortProton** (updates 73, 76 and 77): Windows packages run in PortProton, downloaded (about 3 GB) the first time one is created or installed, or from Setup > Games > Extras > PortProton; the desktop menu has Games > PortProton and the installation puts a shortcut on the desktop
- **Wheel, pedals and analog stick** (update 77): the calibration closed by itself as soon as the wheel turned (the controller-as-keyboard sent arrow keys and the calibrator took their Esc as cancel). The controller-as-keyboard is off while it runs, only a lone Esc cancels, and a wheel's centre is the middle of its travel (a wheel without a spring stays wherever the hand leaves it). In the graphical Setup, a new screen over the menu's background: the wheel turns with yours in degrees, the pedals fill up, then every button lights up in its real place on a drawing of the controller (a wheel, a joypad, or rows for a panel), then the force feedback pulls both ways and shakes. Hold a button to go on. In the menus a wheel moves only with its d-pad and buttons
- **Achievements** (updates 68 to 70): each unlocked achievement shows over the game for 5 seconds in a bar like the volume one (RetroArch, Dolphin, PCSX2, DuckStation, Flycast; the emulators' own notices are off), and on the Pixelcade/ZeDMD marquee; the frontend shows a trophy with how many you have (3/24) and the game menu lists them all; disc games use RetroAchievements' RAHasher
- **Game shortcuts** (updates 68 and 69): coin + Start held for a second closes the game, coin + button 1 opens the emulator's own menu, Start + Down the on-screen menu; buttons of several players can be joined, and Frontend controls changes them
- **On-screen menu** (updates 67 to 69): legible in any game size, profiles (default, resolution, emulator, core, game), a Scanlines page live in the game, a GunCon 2 page, the video mode and the game's FPS under the title, following the game live
- **Web panel** (updates 74 and 75): System > Setup is the whole Setup of the cabinet, as a list of settings like a phone's (search over every setting, one row per setting); what needs the tube or a controller in hand has Open on the cabinet. New there: Folders, custom frontends, Quirks, Bluetooth, the controller light, System Update, the OSD profiles and the menu sounds
- **Cloud backup** (updates 67 and 74): Sign in with Google with a QR code, every setting and what you leave behind in the backup, one pass to send and one to receive (much faster), and its progress in the web panel and the Setup
- **Frontend** (updates 69 and 72): game counts on the system strip, button 1 opens a system at once, the lists read in the background, a controller connected while it is open moves in the list
- **Desktop** (updates 67 and 68): the controller is the mouse, with the Onboard on-screen keyboard docked at the bottom in text fields; the controller light (DualSense, DualShock 4, 8BitDo Ultimate 2) turns FliperOS purple
- Arcade memory with unlocked content (Tekken 3, Tekken Tag, Soul Edge, SF EX, UMK3, Naomi and Atomiswave games...) comes with the system, also for games that already had their own memory (updates 67 and 69)
- GunCon 2 calibration works again after a bad one (update 71)
- The Setup's graphical menu is back: the 0.24 image always opened the text menu (update 67)

**Package changes:**

- `fliperos-flycast` 2.7.20261031-1fliperos4: its achievement notices go to the FliperOS bar (patch 0006)
- `fliperos-rahasher` 1.8.4-1fliperos1 (new): RetroAchievements' hasher for disc games
- Onboard on-screen keyboard settings for the desktop

**fliperos-setup changes:**

- `lib/customgames.sh` and `screens/setup-menu.sh`: Custom games with groups, Install games, Create package and Delete group
- `screens/joysticks.sh`: the controller-as-keyboard off during the wheel calibration, which uses the new `gui/wheelscreen.py` in the graphical Setup
- `lib/extras.sh`: PortProton in the Extras

**Tool changes:**

- `tools/cabinet-update.sh` moves the custom game packages to `~/roms/custom-packages`
- `tools/web-shots.py`: the custom games screens of the web panel

## 0.24

**Bluetooth controllers, and a Button mapping for joypads too**: Setup > Joysticks > Bluetooth pairs, connects and forgets controllers, and Button mapping now starts from the connected controllers, asks the player, and maps an arcade panel or JAMMA board (1 to 8 buttons) or a joypad (recognised like in Batocera), then the buttons that accept and go back in the menus. The frontend's controls get a JOYPAD column and a guide drawn with the buttons of ten consoles. Also in this ISO, everything the updates 64 to 66 brought since 0.23: the FliperOS version chooser (go back to an earlier update or forward to a newer one), Midway 2D games in 320x240 at 59 Hz, the power button closing GroovyMAME at once, RetroAchievements for every emulator, cloud backup of scores and saves, the cabinet choice in the web panel, and updates that no longer stop on a repository added by hand. Cabinets already installed get all of this from the Setup's own update (updates 64 to 66).

**System changes:**

- **Bluetooth** (update 65): `config/fliperos-bluetooth` drives `bluetoothctl` (power, scan, pair, automatic pairing for 30 s, connect, disconnect, remove) with JustWorks repairing and fast connect; Setup > Joysticks > Bluetooth is its screen. Wired controllers always take the first players, by USB port; Bluetooth ones take the players left in the order they connect (profiles by GUID in `/etc/fliperos/buttons-bt.map`), and the players are worked out again when a controller connects or goes away. SDL's HIDAPI is off, so the Setup (root) and the emulators see the controllers in the same order
- **Button mapping** (update 65): the list of connected controllers (wired or wireless icon, refreshed when one is turned on), the player (P1 to Pn), arcade/JAMMA with 1 to 8 buttons and a new panel drawing, or a joypad mapped like Batocera's (the controller type comes from its SDL mapping, hold a button to skip one), and the menu buttons (accept and go back, used by the Setup's controller keys and the frontend). Esc cancels; buttons 7 and 8 reach RetroArch, MAME, FBNeo, Flycast and SDL
- **Frontend controls** (update 65): GUIDE (arcade panel or joypad) and JOYPAD LAYOUT (PlayStation, Xbox, GameCube, Super Nintendo, NES, Dreamcast, Saturn, Mega Drive, Neo Geo CD, Nintendo 64, measured from the real controllers) come first, then each function with its panel control, joypad button and key
- **FliperOS version** (update 65): Setup > System > FliperOS version and the web panel list the updates from the image's own to the newest; an earlier one goes back (the files it replaces are copied first) and holds the cabinet there until a newer update comes out
- Midway 2D games (Y, T, W and X-unit) run in 320x240p at 59 Hz in GroovyMAME, no longer stretched on the tube (update 65)
- The power button closes a GroovyMAME game at once, saving like Esc; a keyboard, panel or controller plugged in after boot works with the power and volume keys (update 65)
- The cartridge in the OSCR stops with its label outside the reader (update 64)
- **RetroAchievements** (update 66): RetroAchievements in the Setup's main menu (after Start desktop) and the web panel's Settings sign in to a retroachievements.org account once (only the token is kept, never the password), turn achievements on or off and switch hardcore mode, for RetroArch (an `appendconfig`), DuckStation, PCSX2, Dolphin and Flycast (`config/fliperos-cheevos`)
- **Cloud backup** (update 66): the web panel's Settings > Cloud backup syncs high scores (MAME hiscore and NVRAM), saves and the player's settings with Google Drive, Dropbox, WebDAV/Nextcloud, SFTP or MEGA through rclone (`config/fliperos-cloud`; rclone is installed by the card the first time): both sides keep the newest file and nothing is deleted, with Sync now, Send, Receive and an automatic sync after each game (the settings once a day)
- With more than one FliperOS on the network, `fliperos.local` lists the cabinets and lets you pick one: each web panel announces itself over Avahi as `_fliperos-web._tcp` (update 66)
- Screen Resolution is now Desktop Resolution, with an icon on the desktop (update 66)
- The Setup opens its graphical menu with any `/dev/dri/cardN` (with the card as card1, after the firmware framebuffer was released, it stayed in the text menu), and the colour calibration uses the first card with outputs (update 66)
- **Updates and apt sources** (update 66): the same repository in two apt sources with different keys (WineHQ added by hand next to the Setup's Wine Staging) made apt refuse every source and stopped the update at 100; `fliperos-update apt-heal` keeps one (the FliperOS one) and turns the others off, before each update, in the System Update and in the Extras. The update's dry run gets a tmpfs of its own (the small `/run` filled up and every file showed as changed here)

**Package changes:**

- `bluez` in the image and on cabinets updated to 65

**fliperos-setup changes:**

- `lib/bluetooth.sh` and `screens/bluetooth.sh`: the Bluetooth manager
- `screens/joysticks.sh` and `lib/buttons.sh`: the new Button mapping flow; `gui/widgets.py` and `gui/serve.py`: the controller list, the panel tiles, the joypad capture and the menu buttons screen
- `gui/fepads.py`, `gui/feinput.py`, `gui/feview.py` and `gui/fliperos-frontend`: the JOYPAD column and the console guides
- `lib/update.sh`: the apt sources checked before the System Update
- `lib/cheevos.sh` and RetroAchievements in the main menu

**Tool changes:**

- `tools/cabinet-update.sh` checks the apt sources first and installs `bluez`

## 0.23

**Your original games, from the disc or the cartridge**: the frontend plays CDs and DVDs from a drive connected to the cabinet, and cartridges from the Open Source Cartridge Reader (OSCR). It finds the console from the disc or the cart itself, lets you pick the emulator or the RetroArch core that reads it, and plays it straight away or rips it to the right folder; the cabinet can even boot straight from the disc. Setup > System installs the FliperOS firmware on the OSCR. Also in this ISO, everything the updates 55 to 63 brought since 0.22: MAME parties with every player of the game, Wine games with the flicker filter, packed game folders, super resolutions for a CRT on DisplayPort, the scanline switch in the on-screen menu and a Setup that keeps the keyboard when its graphical menu crashes. Cabinets already installed get all of this from the Setup's own update (updates 55 to 63). Discs and the cartridge reader have not been tried on real hardware yet.

**System changes:**

- **Physical media** (updates 62 and 63): with a CD or DVD drive connected (USB too), the system strip shows a down arrow to the PHYSICAL MEDIA row, one tile per drive and one for the OSCR. The console is read from the disc: the `SYSTEM.CNF` of PlayStation and PS2 discs, the headers of Saturn, Sega CD, PC-FX and 3DO, the PC Engine CD and Neo Geo CD marks; Dreamcast and GameCube discs are refused, since a PC drive can't read them. The disc's card has PLAY (DuckStation `/dev/srN`, PCSX2 `-disc`, or a RetroArch core with physical CD support through `cdrom://driveN.cue`), EMULATOR (the standalone and RETROARCH, which lists only the cores that read a real disc; one core goes straight to it) and RIP TO FOLDER (`cdrdao` + `chdman` make one `.chd`, a DVD an `.iso`, in the chosen emulator's folder)
- **Cartridge reader**: the OSCR HW5 with the FliperOS firmware (`patches/oscr`) answers over USB: the frontend reads each slot at 3.3V (a 3.3V cart is never put at 5V; a cart that doesn't answer is picked by system), plays the cart from a temporary copy and rips the ROM and its `.srm`. Setup > System > Cartridge reader (OSCR) saves the reader's firmware to `~/oscr`, writes the FliperOS one with `avrdude` and checks it; Restore the backup puts the old one back
- **Boot from media**: Setup > Games > Frontend > Boot from media (the `physical` launcher) opens the frontend on a drive or the cartridge reader; with nothing in it, a minimal screen asks for a disc or a cartridge, the card waits for PLAY, and button 2 goes to the game list
- MAME parties take every player of the game, up to MAME's 10, from two cabinets to one per player (update 55)
- Wine games get the interlaced flicker filter and the on-screen menu, 32-bit and DXVK games too; custom games get their own flicker level, sample art and Pack a game folder (squashfs); Setup > Games > Extras > Wine Staging (update 56, and update 60 for the JACK conflict)
- A CRT on DisplayPort gets super resolutions like HDMI and DVI-D, and a converter that shows native 15 kHz modes keeps them after a one-time test grid (updates 60 and 62); the web panel has Monitor type, Boot resolution and "Back to the previous monitor"
- The on-screen menu turns the scanlines on and off over a game, with a 31 kHz monitor (update 61)
- The Setup keeps the keyboard and the controller in its text menu when the graphical menu crashes, and opens without menu sounds when the sound card doesn't (updates 58 and 59); the Volume leveler is gone (update 59)
- The first boot applies the updates published after the ISO as soon as there is internet, and its text button mapping draws the panel (update 60)
- The link and party marks show only when another cabinet is on the wired network (update 58)

**Package changes:**

- `cdrdao` and `mame-tools` (the disc rip) and `avrdude` (the OSCR firmware) in the image
- The cabinet's user is in the `cdrom` group (the drives and RetroArch's `/dev/sgN`)

**fliperos-setup changes:**

- `gui/femedia.py`: the drives and their state, the console read from the disc, the command of each emulator, the rip, and the OSCR client (`SCAN`, `INFO`, `DUMP`, `GET` at 1 Mbaud with a CRC32)
- `gui/fliperos-frontend` and `gui/feview.py`: the PHYSICAL MEDIA row, the disc and cartridge cards, the core list, the cartridge choice, the rip bar and the boot-from-media screens; `--media`
- `lib/launcher.sh` and `screens/setup-menu.sh`: Boot from media (`bootmedia_*`, `boot_media` in `fliperos.conf`); `lib/oscr.sh` and Setup > System > Cartridge reader
- `config/fliperos-session` and `config/fliperos-sessions.conf`: the `physical` launcher

**Tool changes:**

- `patches/oscr` and `tools/oscr-firmware.sh`: the OSCR firmware patch (on sanni/cartreader `060d8ae`) and its build with arduino-cli, for the HW5 with and without VSELECT; the built `.hex` files ship in `config/oscr`
- `tools/video/fe_media.py` (`render.sh media`): the site's physical media animations, recorded from the real frontend with fake drives and reader

## 0.22

**Party play for MAME games**: cabinets on the wired local network play the same GroovyMAME game with every player it has (up to 10), each cabinet with its own controllers, on the same frame like an arcade link board and with no input delay. Flycast's party (Naomi and Atomiswave) also runs in lockstep now, for up to four players. Also in this ISO, everything the updates 47 to 57 brought since 0.21: cabinet names, Flycast as a package updated over the network, the newest emulators from the Setup, light gun in every RetroArch core, the flicker filter in Wine games, art for custom games and Wine Staging. Cabinets already installed get all of this from the Setup's own update (updates 47 to 57).

**System changes:**

- **GroovyMAME party (lockstep)**: every MAME game of two or more players has PARTY PLAY in the frontend, with every player of the game (up to MAME's 10, update 55), from two cabinets up to one per player. Every emulated frame each cabinet sends its players' controls (UDP, port 55440 plus the cabinet's number) and waits for the others' of the same frame, so every machine runs the same game on the same frame, as a link board does; on the cable a round trip takes under 1 ms, so there is no input delay. Every cabinet starts from the game's factory memory and settings (a folder of the party's own in `~/.cache/fliperos/party-mame`), on the first cabinet's clock (`-rtc`), without the hiscore plugin and the autosave; each cabinet's own saves stay untouched. Tested with Super Street Fighter II Turbo between a cabinet and a PC: in 9 runs the game's RAM was the same on both machines every second, and screenshots of the same frames were identical byte for byte
- **Flycast party in lockstep** (update 52): up to four players on two to four cabinets, each with its own controllers, one frame of input delay, the faster machine waiting a few ms for the others each frame; the party starts from the factory saved memory and gives each cabinet its own back
- **Cabinet names** (update 52): Setup > System > Cabinet name, also asked during the installation, or a fruit or an animal of its own; shown in the party room and in the "NAME IS PLAYING" notice with a bell. "Net play" is called party: it only runs on the local network
- Light gun in every RetroArch core that has one (FBNeo, PlayStation, SNES, Mega Drive, Master System, NES); a RetroArch game downloads its folder's core when it is missing; DuckStation plays PAL games at 50 Hz and opens PS1 games from the frontend again
- Setup > Emulators & Games can build or take the newest Flycast, RetroArch, Dolphin, GroovyMAME, Supermodel, OpenBOR and PCSX2 right on the cabinet, and go back to the package. The newest GroovyMAME is compiled with the FliperOS patches, so the party keeps working with it: the whole MAME, hours, with 20 GB free on the disk (the Setup warns before it starts)
- The D-pad of a controller set in Button mapping works in RetroArch even without a ready RetroArch profile for it (update 53)
- Download BIOS brings every BIOS Flycast uses; Samba shares open again from Windows (`samba-vfs-modules`); OpenBOR's and DuckStation's own logs in the web panel
- **Wine games** get the interlaced flicker filter and the on-screen menu, 32-bit and Vulkan (DXVK) games too; Setup > Games > Extras > **Wine Staging** (update 56)
- **Custom games**: a flicker filter level for each one, sample picture, video, text and logo so a new one shows up with art, the media follow a rename, and Pack a game folder turns a PC game of thousands of files into one squashfs file mounted in the same place (update 56)
- The frontend list shows a green [+] when other cabinets play the same game in separate parties, one row per party (updates 54 and 55); the frontend shows the description in `~/media/texto` for games without an arcade history (update 56)

**Package changes:**

- `fliperos-groovymame` 0.289.222f-1fliperos2: built from the source of the release's tag (`gm0289sr222f`, commit `953db38`) with the lockstep patch (`packaging/patches/groovymame/0001-lockstep-patch.patch`), without the Qt debugger and the tools; it was the release's binary
- `fliperos-flycast` 2.7.20261031-1fliperos2: patches 0001 to 0005 (no loading screen, party of up to four, network every millisecond, machines within a frame, the lockstep patch)
- `samba-vfs-modules` in the image

**fliperos-setup changes:**

- `gui/felink.py`: the GroovyMAME party (`mame_lockstep`, `mame_lockstep_args`, the plan's `rtc`), the Flycast party and its lockstep options, cabinet names, the RetroArch party that starts at once
- `gui/feview.py` and `gui/fliperos-frontend`: the bell notice, the names in the room, the buttons with the panel button inside
- `lib/system.sh` and `screens/setup-menu.sh`: Cabinet name; `screens/install-progress.sh` asks it
- `config/fliperos-emulators`: the newest version of each packaged emulator (`edge`); a recipe says how long it takes (`PKG_EDGE_WAIT`); `screens/setup-menu.sh` warns that the newest GroovyMAME takes hours

**Tool changes:**

- `fliperos-mkiso.sh`: OpenBOR's folders are made inside the chroot (`/opt/fliperos/roms` is an absolute link to `/home/fliperos/roms`, dangling from outside, and the build stopped there since OpenBOR became a package)
- `packaging/build-deb.sh --skip-existing`; the Release workflow takes the `.deb` already published in the `packages` release (checked against `updates/packages.list`) and builds only the recipes that have none, so the image and the updates install the same packages

## 0.21

Namco System 246 and 256 arcade games (Tekken 4 and 5, Soul Calibur II and III, Time Crisis 3 and 4...) now have their own emulator, **PCSX2x6**, next to PCSX2. The BIOS download now comes from RetroBIOS, and Dolphin is a package updated over the network. Also in this ISO, everything the updates 40 to 46 brought since 0.20: GroovyMAME in KMS from the frontend, the same packages as the ISO over the network, the Custom monitor in the menus. Cabinets already installed get all of this from the Setup's own update (updates 40 to 46).

**System changes:**

- **Namco System 246/256 in PCSX2x6** (PS2Homebrew-arcade's fork of PCSX2, v0.2.22, checked by sha256): it opens in Vulkan at 640x240 like the other emulators and keeps its own settings in `~/.config/PCSX2x6`, apart from PCSX2's. Each game is a `NM00000.acgame` file plus a folder with its `boot.elf` and image, in `~/roms/namco246` or `~/roms/namco256`; the dongle (`NM00000.ps2`) goes in `~/save/namco246|256`, the arcade BIOS in `~/bios/namco246|256`, and the game memory (`sram.bin`, 32 KB) is linked into `~/nvram/namco246|256`. The panel's buttons follow Setup > Joysticks > Button mapping (the arcade buttons come from the emulator's `[JVS]` section, not from the pad). The games, BIOS and dongles are not in the ISO. Seen on a cabinet: Tekken 5 boots and plays with the arcade BIOS, and dips to 56-57 FPS in fights on an i7 870 (EE thread at 100%, the card at 5-35%); the dips are not the sound, the card or the blending, and the cabinet inside the arcade overheated (94-98 C, thermal throttling), which a better cooling fixes
- **BIOS download from RetroBIOS**: Setup > Games > Downloader > Download BIOS takes each file from RetroBIOS with its SHA1 checked, and the Batocera pack only as a reserve. It also asks for the Namco arcade BIOS (with its `.nvm` and `.mec`) and the DuckStation BIOS
- The frontend's Tab menu shows a **BIOS DOWNLOAD** box (the file being downloaded and a bar, or what failed or is missing) next to AUTO SCRAPE; both leave the menu when everything is done
- **DuckStation's folder is `~/roms/ps1`** (it was `~/roms/duckstation`, and `~/roms/psx` before that), the same for its art in `~/media/<type>/ps1`: what was in the old folders moves over at the next login without overwriting anything, and a custom folder (Setup > Games > Folders) just changes name
- **Dolphin comes as the `fliperos-dolphin` package**, with the net play patch, so the updates bring it to cabinets that never reinstalled
- From updates 40 to 43: the Custom monitor's menus use the games' video mode; light gun screen flash and the GunCon 2 menu; GroovyMAME opened from the frontend runs in KMS; a cabinet gets the ISO's packages over the network (Attract-Mode Plus fliperos4, GroovyMAME's KMS SDL, RetroArch with the Vulkan patch)

**Package changes:**

- New `fliperos-dolphin` (2609-1fliperos1): Dolphin from the stable release with FliperOS's net play patch, in `/usr/local`
- PCSX2x6 v0.2.22 AppImage extracted in `/opt/pcsx2x6`, with the `pcsx2x6` command and its icon; `updates/0044.sh` installs it on cabinets already installed
- `fliperos-retroarch` and `fliperos-sdl2-kms` as in the updates 42 and 43

**fliperos-setup changes:**

- `config/fliperos-bios`: RetroBIOS first (`database.json` and `platforms/retroarch.yml`), SHA1 per file, gzip answers read within a size limit, the pack as reserve; the progress is written to `/var/lib/fliperos/bios/running`
- `lib/downloader.sh`: Namco 246/256 and DuckStation BIOS; the progress of the folder check
- `gui/febios.py` and the BIOS DOWNLOAD box in `gui/feview.py`; `Harvester.visible()` hides the AUTO SCRAPE box when it is done
- `config/fliperos-x11-run`: `pcsx2x6` next to `pcsx2` (BIOS, memory cards and games per board, `sram.bin` linked into `~/nvram`, the `[JVS]` buttons from `config/pcsx2x6-jvs-bindings`); `config/fliperos-roms` makes the per-board folders in `~/roms`, `~/bios`, `~/save`, `~/nvram` and `~/media`
- Namco folders in the frontends (`.acgame`), the video table, Setup > Emulators & Games and the web panel

**Tool changes:**

- `tools/pcsx2x6-jvs-bindings.py` writes `config/pcsx2x6-jvs-bindings` from the fork's `ACJV_Inputs.h`: direcional, Start and coin by SDL role, every game button as `button:C:N` (button N of a game with C buttons)
- `config/fliperos-buttons`: `pcsx2x6_save` (in `save`, and `fliperos-buttons pcsx2x6 INI` for the first launch) writes the `[JVS]` section of the PCSX2x6 `PCSX2.ini` on the panel position that Buttons layout gives each game button, on the controller of each player (it used the PS2 default layout, so SixButton's heavy punch went to a shoulder the panel does not have)

## 0.20

The Radeon R9 285, 380 and 380X get a picture on the DVI-I from the installation on, and a fresh install opens the desktop and the emulators again. Also in this ISO: RetroArch in Vulkan on amdgpu, GroovyMAME on the console without Xorg again, scanlines for a 31 kHz monitor, the light gun in every emulator, and net play in more systems.

**System changes:**

- RetroArch runs in **Vulkan** when the CRT's card is on the amdgpu driver (Setup > Video Setup > Video driver), and back in glcore on any other driver or card; it is decided at every launch, so changing the driver or the card needs nothing else. Its Vulkan output now switches the CRT's mode for each game like glcore does (a patch to RetroArch's `khr_display`, `config/retroarch-patches`). Seen on the cabinet's R7 240: Street Fighter II (384x224, 15.68 kHz) and Tekken Tag Tournament, with all seven of its mode changes, put the same timing on the card in Vulkan as in glcore. The picture itself was not looked at on the tube
- **GroovyMAME opens on the console without Xorg again** (KMS), with each game's own mode: on the cabinet sf2 ran at 384x224 59.64 Hz and kof98 at 320x224 59.19 Hz. It needs the new `fliperos-sdl2-kms` package that comes in this ISO; without it (a cabinet updated only over the network), with games on more than one monitor or with `groovymame_video=x11` in `fliperos.conf`, it stays in its own Xorg
- **Radeon R9 285, 380 and 380X** (Tonga): the installation media had no picture on these cards. On kernel 6.18, amdgpu's new display code has no analog output, so the DVI-I showed up as DVI-D and stayed dark. FliperOS now loads amdgpu with `dc=0` when it finds one of these cards, from the installation media on, and the installed system also writes `amdgpu.dc=0` on the kernel line. Other cards load amdgpu as before
- A fresh installation from the 0.18 or 0.19 ISO went back to the menu when opening the desktop, GroovyMAME, Flycast and the other emulators that open their own screen: some folders in the home (`~/.local`, `~/nvram`, `~/save`) came from the image owned by root, so the X server could not write its log. The image now gives the whole home to the user, and update 39 fixes the cabinets already installed
- **Scanlines for a 31 kHz monitor**: Setup > Video Setup > Scanlines (only with a 31 kHz Monitor Type). A 240-line game doubled to 480 gets the dark gap between lines of a 15 kHz tube. Darkness, thickness, line height and a brightness boost, set on the screen with a test picture or in numbers, and in the web panel's Scanlines group. They work in OpenGL and Vulkan, and change live with a game open. Not yet seen on a 31 kHz tube
- "480i hacks" is now "Interlaced hacks": the filter and the per-program choice cover every interlaced mode (448i, 576i, 1280x480i...). Saved choices stay
- **Light gun (GunCon 2) in every emulator**: SM2-Emu reads the gun directly, and in Virtua Cop and The House of the Dead a shot no longer turns into a reload when the gun misses the beam for a moment. MAME 2010 gun games in RetroArch aim with the gun, GroovyMAME's aim no longer sticks at the bottom, no crosshair is drawn when a gun is connected, and two guns are two players. Start and Select work as the player's keys in games, and the gun moves through the Setup menu and the frontend (d-pad, trigger = Enter, B/Select = back)
- **Net play in every RetroArch core that supports it**, and Flycast GGPO for NAOMI and Atomiswave (two cabinets). Down on the NET PLAY tile picks how many players this cabinet gives. FBNeo net play now marks only the games of the FBNeo folder
- **GameCube and Wii net play** from the frontend: the Dolphin in this ISO carries FliperOS's net play patch (`--netplay host|join`), and the official Dolphin for Windows joins it. Played between a cabinet and a PC; a game started from a savestate goes out of sync
- Frontend: attract mode, after a minute without a button the cursor jumps to a random game and plays its video, a new one every 30 seconds; the first press only wakes it. Button 5's menu gains a CONTROL filter (joystick types, trackball, spinner, light gun...), and lists only filters that leave games
- Supermodel: Model 3 games fill the screen in the interlaced mode instead of a box in the middle, and polygons come out clean on Radeon cards (no spikes or see-through textures, and faster)
- Sound: a package that brings PulseAudio or PipeWire (the desktop's Bluetooth manager does) no longer takes over the sound and leaves the frontend and the emulators silent
- ROM filter: Screen starts with the monitor's orientation only
- Desktop: when it doesn't open, the error screen shows why this attempt failed (what X and xinit said), instead of harmless lines from an old log

**Package changes:**

- New `fliperos-sdl2-kms`: Ubuntu's SDL2 with GroovyArcade's `force_modes_refresh` and `restore_crtc_at_DestroyWindow` patches, in `/usr/local/lib/fliperos/sdl2-kms`, loaded only by GroovyMAME
- RetroArch with FliperOS's `khr_display` patch (`config/retroarch-patches/0001`): the Vulkan output applies the CRT modes Switchres makes

- Dolphin built with FliperOS's net play patch (`config/dolphin-patches`), with the EGL/GL headers it needs fetched by the build itself
- The GunCon 2 DKMS driver with FliperOS's patch (`config/guncon2-patches/0001`): it holds the aim while the gun misses the beam and reloads only off screen. It comes only with the ISO, not with the updates

**fliperos-setup changes:**

- `config/fliperos-amdgpu-load` and `/etc/modprobe.d/fliperos-amdgpu.conf`: the `install amdgpu` rule that adds `dc=0` on Tonga cards (falls back to a plain load when the script is missing or fails); `lib/bootloader.sh` reads the loaded `dc` parameter, so a card already on `dc=0` doesn't reboot again
- Video Setup > Scanlines (`frequency=31k` only), with the GL and Vulkan layers and the web panel group
- `gui/felink.py`: net play profiles for the RetroArch cores, Flycast GGPO and Dolphin, and the players this cabinet gives

**Tool changes:**

- `tools/fe-emulator/run.sh`: the real frontend in Docker, seen in the browser through noVNC
- `tools/verify-iso.sh` checks that the amdgpu rule and its script are in the initramfs

## 0.19

Cabinets on the same wired network can start the games that link machines from the frontend, and play together the games that have more players than one cabinet has controls (net play). The number of players follows the connected controllers, and each resolution keeps its own geometry.

**System changes:**

- **Link play in the frontend**, on the wired network only (never Wi-Fi or the Internet). Games that link cabinets (Daytona USA, Scud Race, Daytona USA 2, Dirt Devils, Club Kart: European Session, the Super Street Fighter II Tournament Battle) get a green globe next to the title (dim when nobody plays it, lit when another cabinet does), the games other cabinets are playing come first in the list with their cabinets, and the game menu gains LINK PLAY, or JOIN LINK for each waiting party. The waiting room fills as cabinets arrive, starts by itself for the Tournament Battle (four cabinets) and with A for the others, starts the machines in the order each emulator needs, and puts the right NVRAM in place for each cabinet number (`config/link-nvram`; yours comes back after the game). A cabinet without the game copies it from the host first. Seen working: Daytona USA started from the frontend on a cabinet with a Windows PC as the second machine; Scud Race and Daytona USA 2 in pairs and in fours, Dirt Devils in a pair (four did not link) and the Tournament Battle in a chain of four, all on a PC; Club Kart between the cabinet's Flycast and the PC's. Initial D Ver. 3 and F355 Challenge started their network link between two Flycast on one cabinet (the server logs "Master starting: 1 slaves"), but what their screens showed was not seen, and they are not in the frontend's list. Not seen: two people racing
- **Net play** for a game that has more players than the cabinet has controls and that FBNeo runs: the game menu gains NET PLAY (or JOIN PARTY), with the same party and waiting room, through RetroArch's net play (no public lobby, no relay, no NAT traversal). Each cabinet takes as many players as it has controls configured in the Button mapping, so two cabinets with two controls fill the four players of X-Men, and the party starts by itself when every player has an owner. Seen with X-Men: the frontend of the cabinet hosted players 1 and 2, and a Windows PC joined with two RetroArch windows, one player each (3 and 4), with a ping of about 15 ms; the coin, start and character selection of each player showed on that player on all three screens. RetroArch warns when the machines don't run the same version, and turns its desync check off when the builds of the core differ, so every cabinet should run the same release
- The number of players follows the connected controllers: Setup > Joysticks says how many players of the Button mapping have their controller connected right now, and "How many players?" starts on the number of controllers; unplug one and its player leaves the count, plug it back and it returns (`fliperos-buttons players`). The frontend says "1 PLAYER" or "2 PLAYERS" when it changes, and net play takes that many player slots
- On-screen menu: each resolution has its own geometry. The Geometry page says which one it is adjusting (for example `GEOMETRY 640x480i`), Save keeps the three adjustments of that resolution only, and "Use the default" takes the resolution back to the monitor's range. When a game opens, or changes resolution, in a mode that has a saved geometry, the service puts it on the card (KMS with `fliperos-color timing`, X with `xrandr`), once for each game and resolution. Choosing another monitor, or Reset Geometry, erases them all
- PCSX2: started with a game, it opens the game directly (`-nogui`, without the Big Picture first), and closing the game closes PCSX2 and goes back to the frontend; started without a game, it opens the Big Picture
- Web panel: the login screen no longer shows the PLAYER 1 and INSERT COIN lines
- The Model 2 wrapper (`fliperos-model2`) leaves the value of `--game`, `--nvram` and the other options as they came, and turns only a bare game name into the path of its zip

**Package changes:**

- None: the packages are the ones of 0.18

**fliperos-setup changes:**

- `gui/felink.py` is the link: it says on the wired network what each cabinet plays (UDP broadcast on the subnet of the cable), opens the party (TCP), serves the files of a game and gives each emulator its command, with one profile for each game in `gui/link-profiles.json` (order of the machines, delays, ports). The frontend (`gui/fliperos-frontend`, `gui/feview.py`) draws the globes, the tiles, the waiting room and the copy of a missing game
- Setup > Joysticks says "Players now: 2 of 2 mapped (controllers connected: 2)", and "How many players?" starts on the number of controllers

**Tool changes:**

- `tools/link-tests/`: the scripts used to test the links (the NVRAM files of each cabinet number, key presses on Windows, screenshots and mock-ups of the frontend) and a README that says how they were run

**Documentation:**

- New wiki page **Linked cabinets**: the games that link machines, how each emulator sets the link up, how a link and net play start from the frontend, and what was tested on real machines and what was not. The Controls page says how the number of players follows the controllers. Research notes in `docs/research/` (`linked-cabinets.md`, `link-frontend-plan.md` and `mame-link-sets.md`)

## 0.18

A fix for DisplayPort and HDMI to VGA converters (the menu and the games now open at 15 kHz), an on-screen menu over any game, the Vulkan version of the 480i filter, and a lot more on the Pixelcade and ZeDMD marquee.

**System changes:**

- On-screen menu over any game or frontend: hold Start and Down for a second, or press Pause on a keyboard or Play/Pause on a remote, for volume, the 480i filter, geometry and colour. Geometry changes on the tube at once and stays only if saved. The game keeps running and doesn't see the controls while the menu is open, and the volume keys show a bar for 2 seconds (`config/fliperos-osd`). Seen working over PCSX2 in Vulkan and over the frontend
- The 480i flicker filter and the software saturation and hue now work in Vulkan too (`config/fliperos-vkfps.c`): the emulators stay on Vulkan instead of going back to OpenGL
- New folders `~/nvram` and `~/save` (and the `nvram` and `save` shares on the network, and in Setup > Games > Folders and in the web panel's Files). `~/nvram` holds what the MAME games remember without power; `~/save` has one folder per emulator: `retroarch` (saves and states), `mame` (states) and `ps2` (PCSX2 memory cards). The old folders (`~/.mame/nvram`, `~/.mame/sta`, `/opt/fliperos/saves/retroarch`, `~/.config/PCSX2/memcards`) are moved there with what they had inside and become links, so nothing is lost and the old paths keep working
- Web panel, Frontend > games: a **Clones** button next to the filters. Clones are hidden by default (only when their original game is in the list; favourites and most played always show), and the choice is remembered in the browser
- DisplayPort and HDMI to VGA converters: a converter reports an EDID of its own, with 31 to 48 kHz modes, so the output test took the output for an LCD and saved no boot mode. The menu, the frontend and the screen after leaving a game then opened at 48 kHz and the tube lost the picture, even though the games, which set their own modes, were fine. With a CRT monitor chosen, the Setup now replaces the converter's EDID with a 15 kHz one (`generic_15_super_resp.bin`, the file of the *EDID progressive* boot entry) and forces the output. Seen on a Ryzen 5 5600GT cabinet with a CableDeconn-type converter: native modes from 224 to 640 pixels wide and from 712 up showed on the tube; modes between about 13.1 and 14.4 MHz and below 4 MHz gave no signal on that converter
- HDMI or DVI-D with a CRT: the Setup uses super resolutions by itself, even on an AMD card (`1280x480iS` at boot and `dotclock_min 25.0`), because that link doesn't go under about 25 MHz. An LCD on those outputs isn't affected
- `~/nvram` has one folder per emulator and core, and an update no longer erases the nvram (the step that rebuilds the root file system wiped it on every update)
- Frontend: a **Frontend controls** area (Tab > Frontend options > Frontend controls) to map buttons and keys, with SAVE and RESET; the shortcut that closes the game moved into it, it opens the first time, and the guide follows the map. List mode shows the icons in one row and scrolls the synopsis. The roms list tiles and the top bar show the written logo of the system. Attract-Mode Plus no longer loses the keyboard after Button mapping
- Desktop: the App Store icon is on the desktop
- ZeDMD: the opening animation is a minimalist 3D vector logo in two colours (cyan and magenta), and the logo animation is what shows when the machine sits idle for 30 seconds. Pixelcade and ZeDMD show the system logo when the frontend opens, when the lists finish loading, when the idle animation ends, when a game closes and in ES-DE; each item of the FliperOS menu has its own animation; a game name that doesn't fit on one line scrolls. The ZeDMD no longer waits for the Pixelcade to answer, and the marquee events called as root run as the cabinet user
- Web panel: a marquee preview next to Playing now (Pixelcade, or ZeDMD in 128x32 dots) that shows the system logo, the score of the game (GroovyMAME from 0 x 0, versus, high scores, achievements) or the art, and checks that the Pixelcade or ZeDMD is installed; the OBS marquee page plays the same animations. With the marquee overlay on, the cabinet downloads the score detectors at start

**Package changes:**

- None: the packages are the ones of 0.16

**fliperos-setup changes:**

- Pixelcade and ZeDMD marquee: switching the game list in the FliperOS frontend shows the system's written logo (the one of Arcadeflow's displays menu, drawn from the theme's font) sliding in with the screen and blinking twice. New `fliperos-syslogo`; no Arcadeflow file is shipped. The web panel's marquee preview and the OBS marquee page draw it too
- Video Setup > Monitor Type: choosing the monitor that is already set writes the boot mode again when it is missing, which is how a cabinet saved before the converter rule gets it
- Video Setup > Card firmware: the ATOM-15 firmware (with the author's permission for the translation) goes into the BIOS of an AMD card, with a test at the next boot and a way back to the original BIOS. The menu reads the card's BIOS when it opens and says what it has. The real flash has not been run on a card yet. "Test the video outputs" and "Card firmware" have their icons

**Tool changes:**

- `tools/zedmd-vector-anim.py` draws the ZeDMD opening animation, and `tools/marquee-logo-anim.py` the animations of the menu items
- `third-party/fightcade-detectors`: a copy of the score detectors of Fightcade is kept in the repository

**Documentation:**

- ROMs page and the READMEs: the `nvram` and `save` folders. Web panel page: Files and Clones. Website: the web panel page shows the panel on the real cabinet with Street Fighter II running and the buttons being pressed, and the commercial mode with two coins
- Install and Video cards pages: what to choose with a DisplayPort or HDMI to VGA converter, and what the numbered test cards showed on one. The website's Hardware section says the same, and has the RGB-80 board (VGA to component video, from Art Repair 80, tested with FliperOS and it works). The wiki list of games has the data each one has on the display and its files

## 0.16

FliperOS now runs on Intel HD graphics. On a Core i3-540 (Ironlake, first generation) with the VGA output, the FliperOS frontend, the Setup, RetroArch, GroovyMAME and Attract-Mode Plus work, and the boot menu has a new **Intel 15 kHz 240p** entry that comes up in progressive 1280x240 instead of 1280x480 interlaced. The Setup marks with a red X what a card without OpenGL 3 can't run (EmulationStation-DE, the 480i filter, PCSX2, Dolphin, DuckStation) and asks before opening it. EmulationStation-DE and Pegasus are no longer in the image: the Setup builds the one you choose, on the cabinet, with FliperOS's patches. The limits of the Intel HD are in the Video cards page of the wiki.

**System changes:**

- Intel HD graphics: the screen is released when a program closes it. On Ironlake the Mesa leaves descriptors of `/dev/dri/card0` open after `pygame.display.quit()`, so the process stayed the master of the screen: RetroArch failed with `Error when switching mode` and the frontend could not reopen (`kmsdrm not available`). The frontend and the graphic Setup now drop the master (`gui/drmmaster.py`)
- Boot menu: new entry **Intel 15 kHz 240p** (`drm.edid_firmware=edid/fliperos-1280x240.bin`). The image builds the EDID (26.058 MHz, 15.66 kHz, 60 Hz) and checks it; the installer and the installed system keep the mode, with the EDID in the initramfs. Seen on a CRT with an Ironlake
- EmulationStation-DE and Pegasus are not in the image or in its local repository any more. Setup > Games > Frontend builds the one you choose the first time, with its patches (the horizontal stretch of ES-DE, the KMS patch of Pegasus). It needs the network and takes a while
- Attract-Mode Plus on Intel Ironlake: its SFML makes the screen buffer in ARGB8888, which the card refuses to show, so the screen stayed black (`Failed to create fb`). The package carries two SFML patches: a fallback to XRGB8888 and the release of the screen master when the context is cleaned up

**Package changes:**

- Removed from the image and from `/opt/fliperos/repo`: `fliperos-emulationstation` and `fliperos-pegasus` (their recipes stay, marked `PKG_ON_DEMAND=1`, and are built on the cabinet)
- `fliperos-attractplus` 3.2.3-1fliperos4: SFML patches `0002` (XRGB8888 fallback) and `0003` (drop the DRM master)

**fliperos-setup changes:**

- Video Setup > Resolution: on an Intel i915 card with a 15 kHz monitor, a new **1280x240 60 Hz progressive** mode, made from an EDID of the FliperOS. Pick a 480i entry to go back
- Items the card can't run get a red X (the text menus show `(not supported)`), the reason (`Needs OpenGL 3.3 or Vulkan, and this video card gives OpenGL 2.1 and OpenGL ES 2.0`) and a question before they open, with *No* as the default: EmulationStation-DE in Games > Frontend, 480i hacks in Video Setup, and PCSX2, Dolphin and DuckStation in Games > Emulators & Games. The check reads the card with `eglinfo`; without it nothing is marked
- Games > Frontend: choosing EmulationStation-DE or Pegasus says that it will be built on this machine (network, time) and asks. ES-DE is refused before the build on a card without OpenGL 3.3 or OpenGL ES 3.0
- The installer takes the Intel 240p EDID to the disk (`install_configure_video`), and `boot_apply` rebuilds the initramfs when that mode is chosen

**Tool changes:**

- `config/fliperos-frontend-build`, installed as `fliperos-emulationstation` and `fliperos-pegasus`: `about`, `unsupported` and `fetch --progress`. It installs the build tools of the recipe, builds the `.deb`, installs it and removes only the tools it brought. The log is `/var/log/<package>-build.log`
- `packaging/build-deb.sh --list-iso` lists the recipes the CI builds for the image (the ones without `PKG_ON_DEMAND=1`); the recipes and patches are in `/usr/local/share/fliperos/packaging`
- `lib/drm.sh`: `gpu_gl_levels` and `gpu_needs` read the OpenGL of the card; `gui/widgets.py` draws the red X; `config/fliperos-rebuild-edids` also writes `fliperos-1280x240.bin`

**Documentation:**

- Video cards page: what was tested on the Intel HD, its limits (no native low resolutions, OpenGL 2.1, no Vulkan, the processor must have graphics, Recovery Mode for a changed card) and what the Setup marks. Install page: the new boot entry. Frontends page: building ES-DE and Pegasus on the cabinet

## 0.15

The first boot is now a short wizard instead of a launcher question: the FliperOS frontend is already what opens, and the wizard offers the Wi-Fi (only when the network cable brings no internet), then the controls. The FliperOS frontend can charge by the time played (commercial mode, with a coin slot on screen), closes a game with a key or a button combination of your choice, and its power button now powers off the cabinet when no game is open. On the AMD amdgpu driver, Flycast and Dolphin run in Vulkan. Booting straight into one game and rebooting are quicker, and the web panel is never kept by the browser. None of the frontend's new options, the Vulkan renderers or the first boot wizard have been seen on a CRT yet.

**System changes:**

- The first boot no longer asks what opens at power on. A wizard offers the Wi-Fi when the cable has no internet and an adapter exists (and asks again after a failed connection), then the Button mapping (a mapping that already exists is kept), then installs the Live screen
- Button mapping refuses a button already given to another input, of the same player or another one on the same controller, and says which input has it
- Video driver: on amdgpu, Flycast goes to the Vulkan renderer that matches its OpenGL one and Dolphin to Vulkan; PCSX2 and DuckStation stay on Automatic, which already picks Vulkan. On radeon each goes back to its factory renderer. It is checked at every session start, so a choice made in an emulator stays until the driver changes. RetroArch stays on glcore, because its Vulkan output cannot switch the CRT's modes
- Vulkan games count in the web panel's FPS: a small implicit Vulkan layer (`FLIPEROS_VK_FPS=1`, set by `fliperos-kms-run` and `fliperos-x11-client`) counts the frames. It shows GroovyMAME's FPS; Flycast's does not show up yet
- The cabinet's power button with the FliperOS frontend open used to kill the frontend's video player and never power off, because everything below the frontend counted as the game. The frontend now writes the game's PID to the file in `FLIPEROS_POWERKEY=games:FILE`: no game, it powers off; a game, it closes the game and what runs under it
- Booting straight into one game: the hidden Limine menu waits 1 second, not 3 (a held key still opens it), and the automatic login on tty1 no longer waits for the network. The `pam_lastlog` line that errored at each login is gone
- Reboot and power off: every system and user service that ignores the stop request is killed after 10 seconds, not systemd's 90. On the last reboot of the project's cabinet the web panel sat 90 seconds in final-sigterm. Applying an update at power off keeps its 20 minutes
- Web panel: the browser never keeps the pages, code, icons or fonts (`Cache-Control: no-store`), so each visit has the cabinet's current version. Game pictures and videos are checked each time. The Live screen is 4:3 on a phone
- Downloader (Transmission): up to 150 peers per torrent and 500 in all (were 50 and 200), a 64 MB write cache, no speed limit, and best-effort disk priority 7 instead of idle, which only wrote while the disk was otherwise unused

**Package changes:**

- None: nothing was added to or removed from the image. The Vulkan layer is compiled with the flicker filter and the other native helpers

**fliperos-setup changes:**

- Tab > Frontend options is one scrolling list with the game options, with the Auto scrape box fixed below and no line cut in half. New options: Exit key, Exit buttons (Delete clears them), Power closes game, Commercial mode and Minutes per coin
- Commercial mode: with no credit a game cannot be chosen; each coin (also during a game) adds the minutes chosen; when the time ends the game closes; the controller's button 2 never leaves the frontend while the keyboard Esc still asks to; turning it off clears the time left. A coin slot with a silver coin and INSERT COIN, or a clock with the minutes left, sits under the controls icons in the list, in the top left corner in full screen and in the bottom right corner in the grid
- The Setup writes `FLIPEROS_TIMEOUT` of the boot menu from the launcher (`boot_menu_timeout`)

**Tool changes:**

- `fliperos-buttons hotkey`: read alongside the game, it prints `exit` for the chosen key or buttons and `coin` for each coin; the SDL reading of `watch` became the `Sticks` class
- `fliperos-powerkey` understands `hold` in the games file (the button does nothing while that game is open) and closes the PIDs listed there with what runs under them
- `config/fliperos-vkfps.c` and `.json`, `config/fliperos-stop-timeout.conf` and `config/fliperos-user-sessions.service`

**Documentation:**

- Frontends page: the options of Tab, commercial mode and the power button. Controls, Video cards, Web panel, ROMs and Installed system pages: the new behaviours above

## 0.14

NVIDIA cards can now switch from nouveau to NVIDIA's own driver in Video Setup > Video driver. It is downloaded from Ubuntu and compiled for the 15 kHz kernel, and it is the driver Batocera uses for native 320x240 on these cards. A new Lab mode gives a temporary internet address to the web panel, for someone helping you from far away. The live screen in OBS has sound, sound is on from the start and Watch live opens at 60 fps. The 480i flicker filter works on the desktop again and covers Fightcade. The install media's boot menu, invisible on a 15 kHz tube, now boots by itself after 10 seconds instead of 30. The NVIDIA driver has not been seen on an NVIDIA card yet, and Lab mode has only been tried on the project's cabinet.

**System changes:**

- NVIDIA's own driver (`nvidia-driver-580`, GTX 900 series and newer) as an option to nouveau. Both stay installed and the kernel line chooses (`modprobe.blacklist=nouveau nvidia-drm.modeset=1 nvidia-drm.fbdev=1`, or the NVIDIA modules blacklisted). The package's own nouveau blacklist is overridden in `/etc/modprobe.d`. X uses the `nvidia` driver with relaxed `ModeValidation` (modes without EDID, low pixel clocks, any sync range). The 470 driver of the GTX 600/700 doesn't build on kernel 6.18, so those cards stay on nouveau
- The switch is on trial, like radeon/amdgpu: confirm the picture after the restart, or FliperOS goes back to nouveau. The installed boot menu has a *FliperOS - nouveau driver* entry. If a kernel update leaves no NVIDIA module, the boot tries DKMS again and otherwise goes back to nouveau and restarts
- Install media: the boot menu waits 10 s instead of 30 before booting the 15 kHz entry by itself. Any key stops the countdown
- Lab mode: a Cloudflare Quick Tunnel (`cloudflared`, downloaded the first time with a fixed version and checksum) to the web panel. The address carries a key kept in `/run`; it opens a session without the password, with a root terminal. It ends after 4 hours, at power off or when turned off, and its sessions end with it
- Flicker filter: Ubuntu's own picom started first on the desktop and took the screen, so the filter's picom closed. It is now kept out, and the filter follows a change of Screen Resolution without closing the desktop
- Flicker filter: the Fightcade 2 lobby (480i on a 15 kHz tube) and its Flycast matches are covered, and the filter finds the interlaced mode on any video card, not only card0
- Live screen in OBS with sound: the page set the stream twice, once per track, and the second time interrupted the first play, which it took as the browser refusing sound
- Live screen sound is on from the start: installing the live screen turns it on, and a cabinet that never changed the setting gets it on with the update

**Package changes:**

- None in the image: `cloudflared` (Lab mode) and the NVIDIA driver are downloaded only when they are turned on

**fliperos-setup changes:**

- Video Setup > Video driver also shows on NVIDIA cards: nouveau or the NVIDIA driver, with the download, the trial and, after the picture is confirmed, the 320x240 low resolution test on the new driver
- Video output test on nouveau: when the 320x240 grid doesn't show, the result says the grid didn't show on nouveau (super resolutions, the same picture on a CRT) instead of "your video card doesn't support low dotclocks". It also points to the Video driver. The kernel lines of the grid go to the Setup's log
- System > Lab mode, with the address on screen; the graphical Setup has a lab flask icon for it

**Tool changes:**

- `fliperos-lab fetch|start|stop|status` and `fliperos-lab.service`; the web panel's `/lab?key=` and `/api/lab`, and a Lab mode card on the Settings page with the address to copy
- `fliperos-nvidia package|installed|install`: the newest `nvidia-driver-NNN` whose Modaliases list the card, built by DKMS
- Web panel, Live: Watch live starts at 60 fps (15 and 30 are still in the list)

**Documentation:**

- Web panel page: Lab mode. Video cards page: NVIDIA's own driver, and why a GTX 980 Ti didn't show 320x240 on nouveau while it does on Batocera. Install page and READMEs: the 10 s boot menu

## 0.13

The web panel's Live screen works again on AMD cards, and it now says what went wrong instead of staying on "Connecting". A Quality choice sets how sharp the stream is, from Light for a weak Wi-Fi to Maximum for a network cable. A new Controller for OBS page shows the player's stick and buttons lighting up on the stream, and its look is changed right in the panel, in a CSS editor with a live preview. The Setup downloads KOF Final Attack from itch.io and applies the 4:3 patch by itself. Esc now closes Flycast, Dolphin and OpenBOR like the other emulators, and Dolphin fills the screen without the cursor or on-screen messages. The Controller page has been tried on the cabinet without a player pressing the buttons yet, and the new qualities have not been looked at on a stream yet.

**System changes:**

- Live screen: on AMD cards the capture only reads the screen through VA-API, and the live screen's installation left that driver out because the image already has ffmpeg, so Watch live waited until it gave up. The driver is now in the image, the installation adds whatever is missing, and the VA-API check runs again every time the service starts
- Live screen: when the capture fails, the panel shows why within about a second, on the video area, with a button to try again (and to install again when the VA-API driver is missing). It also says so when the cabinet doesn't answer in 35 s, or connects but sends no picture in 15 s
- Live screen quality: Light, Normal, High or Maximum (1.8, 3, 6 or 10.5 Mbit/s at 60 fps). High and Maximum also use slower x264 presets that compress better; on the cabinet's i7 870, Maximum still encodes 640x480 at 2.5 times real time. It counts from the next connection
- Controller for OBS: `/overlay/input?key=…` (the marquee's key) draws the stick, buttons 1 to 6, Start and Coin of one or two players, lit while pressed. It reads the Button mapping controls, joysticks through SDL and a keyboard encoder's keys from the input devices without taking them from the game, and runs only while a page is open
- Esc closes the game in Flycast, Dolphin and OpenBOR (4 and 3.0), as in the other emulators; before, leaving meant going through their own menus
- Controls in games: the menu's controller-as-keyboard (`fliperos-padkeys`) stayed on after the Setup was stopped without closing (a restart of tty1 with it open), so in the frontend and in games every panel button also sent a key, and button 2, as Esc, closed the game. The flag now holds the PID of the Setup (or the Downloader's browser) that turned it on, and with that process gone the service ignores and deletes it
- Dolphin stretches 4:3 games to the whole 640x240 screen, with VSync and without the cursor; Dolphin and PCSX2 no longer show messages on the screen
- Flycast: Tab opens its menu again when the panel is mapped as a keyboard, so Naomi games have a way to the menu
- Programs opened in X get `/dev/null` as their input: KOF Final Attack (Ikemen GO) stopped on a black screen with no sound, waiting to read the terminal

**Package changes:**

- mesa-va-drivers is in the image (the live screen reads AMD screens through it)

**fliperos-setup changes:**

- Emulators & Games > KOF Final Attack > Download from itch.io downloads the free game, converts it with the 4:3 patch and deletes the download (about 7 GB free needed); Use a folder I have stays for a copy you already have. Only one installation runs at a time
- The graphical Setup marks installed items with a green check, in the list and on the carousel icon
- DuckStation uses `~/roms/duckstation` instead of `~/roms/psx`; what was in the old folder, and its art in `~/media`, moves over without overwriting anything
- Settings > Live screen quality, also on the web panel's Live page

**Tool changes:**

- `fliperos-buttons watch [MAP]` prints the pressed controls of each player as one JSON line per change
- Web panel: the Controller for OBS card has a CSS editor with syntax colours, a live preview, a demo that presses the buttons by itself and *Format* (one property per line). *Save* writes `/etc/fliperos/input-overlay.css` and the pages open in OBS change at once, without refreshing the source; *Factory CSS* goes back to the default
- `fliperos-stream status` reports the quality and the last capture error

**Documentation:**

- Web panel page of the wiki: Controller for OBS, its classes and how it works

## 0.12

NVIDIA cards with VGA or DVI-I can now show native 15 kHz resolutions: FliperOS's own kernel patch lets the open driver (nouveau) take the low clocks, and the output test checks each card with a 320x240 grid before using them. Cards that don't pass keep the super resolutions. The new Video cards page of the wiki lists which AMD, NVIDIA and Intel cards work and what each one gives. The first boot of an installed system already installs and turns on the web panel's Live screen. Art packs that stopped when the cabinet was turned off now continue where they were, and the Auto scrape panel says which system each pack is for (MAME logos, MAME videos). The NVIDIA path has not been seen on a real NVIDIA card yet.

**System changes:**

- **15 kHz kernel**: patch 10 (FliperOS's own) removes nouveau's 25 MHz floor on analog outputs (VGA, DVI-I), so NVIDIA cards from the GeForce 8 to the GTX 900 can boot at `640x480iS` and run each game at its native resolution
- The frontend: switching between list, grid and full screen stays on the same game, clones too; clones with a name of their own (hacks, bootlegs) show the whole title in the list, and the selected title scrolls in a loop instead of wrapping
- Art packs: a torrent stuck with no peers comes by HTTP straight from archive.org; a pack interrupted by a reboot continues from the file it was on instead of starting over

**Package changes:**

- go2rtc (the Live screen) is downloaded by the first boot of the installed system, a pinned version checked by sha256; it still isn't in the image

**fliperos-setup changes:**

- The video output test shows a 320x240 grid on NVIDIA cards with an analog output: seen, native resolutions; not seen, super resolutions. Video Setup > Low resolutions repeats it
- The installer lists the HD/SSDs as a vertical text list (device, size, type and model)
- The first boot installs and turns on the Live screen of the web panel (it offers Wi-Fi when there is no internet)
- The Auto scrape panel names the system of each art pack: MAME LOGOS, MAME VIDEOS, NAOMI LOGOS...

**Tool changes:**

- `fliperos-mediapacks resume` and `fliperos-setup --mediapacks resume` continue the art packs in progress; the automatic scrape calls them when a pack is stopped

**Documentation:**

- New wiki page: Video cards, the list of supported AMD, NVIDIA and Intel cards

## 0.11

FliperOS has a frontend of its own, and it is the default: game lists made by FliperOS itself (Attract-Mode and ES-DE are optional), a grid and a full-screen view with each game's video, and a scraper that fetches the missing art, logos, videos and info of every game by itself. The cabinet also has a web panel at http://fliperos.local: open and close games, see the screen live with sound, change settings mid-game, manage files, the ROM filter and the downloads from a phone. On a vertical monitor the frontend, the Setup menu, the boot screen and the terminal now stand upright. Updates show what they change before asking to apply, and after a new version or update the menu shows what's new once. The frontend and the web panel run on the cabinet; the vertical mode has not been seen on a CRT yet. An installed 0.10 gets all of this through updates 18 to 22. This ISO was rebuilt on 2026-10-25 with updates 19 to 22: a faster boot, a reboot without the 90 s wait, updates applied at power off, the installer in the graphical menu, an on-screen keyboard for the Wi-Fi password, MAME 2010 buttons pressed once (also on panels that show up as Xbox 360 pads), the automatic scrape running during games, the arcade videos by torrent one letter at a time, and hiding games and clones in the frontend.

**System changes:**

- **FliperOS frontend** (`fliperos-frontend`, the default session): the look of the Setup menu, a list, a grid of three per row (3:4 tiles on a vertical monitor) and a full-screen view with four thumbnails on the right. Every visible game plays its video, the videos around the cursor are loaded ahead, moves and list changes slide, the list wraps from the last game to the first, and each game list remembers where the cursor stopped. A button guide, clones grouped under their parent, and a Tab menu with Frontend options, favourites, filters and deleting a game. A loading screen replaces the black screen when it opens from the menu
- **Automatic scrape** in the frontend: what each game lacks (art, logo, video, description, players, buttons) comes from the Arcade Database, libretro-thumbnails and the Internet Archive art packs, torrents first and zip packs one file at a time. Tab > Frontend options shows the progress and how many games are left. A game left under the cursor for 2 s is scraped only when something is missing, once every 30 days
- **Game lists of FliperOS's own** (`~/.local/share/fliperos/lists`), with the real names from MAME, the real buttons of each arcade game (Controls.dat and Flycast's table) and Naomi, Naomi 2 and Atomiswave split by BIOS. Attract-Mode and ES-DE get copies; favourites, filters and play statistics stay in FliperOS
- **Vertical monitor**: the frontend and the Setup menu lay out for a 3:4 screen, the boot screen (Plymouth) has upright art, and the terminal boots in 640x480i with an EDID of FliperOS's own (640x240 and 640x480i), so the console has room on its side
- **GroovyMAME** opens the game straight away: no warnings screen and no "Initializing" (a patch to the binary). Its sound goes through ALSA's default again
- **Web panel** at http://fliperos.local (port 8081): Status, Games (FliperOS's names, filters, info and favourites), Files, ROM filter, Downloads, Settings that save at once, Terminal, Screenshot, and **Live**: the screen in the browser through WebRTC with the game's sound, plus `/overlay/live` and `/overlay/marquee` pages for OBS
- The power button closes a game opened from the web panel instead of turning the cabinet off
- Disks without a label mount in `/media/fliperos` with the disk model's name
- The initramfs no longer carries nouveau and the NVIDIA firmware (104 MB less); the firmware stays in the system
- **What's new**: after a new version or update the FliperOS menu shows, once, the changelog of what came in. Setup > System > What's new shows it again
- **Updates show their changelog** (`updates/notes/NNNN.md`) before asking to apply, with scrolling, and *Read what changes* shows it again

**Package changes:**

- `ffmpeg` is in the image (the frontend's videos and the live screen)
- **DuckStation** (PlayStation) installs from Setup > Emulators & Games; its license does not allow it in the image
- RetroFE is no longer offered as a frontend, and the Model 2 Emulator (Wine) is gone: Model 2 is SM2-Emu only

**fliperos-setup changes:**

- Setup > Games > Scraper scrapes the same way as the frontend, with no account needed; the sites with login stay as an option
- Extras moved into Games, and each emulator has its own Update
- The graphical menu: a conventional scroll bar in lists, Video Setup > Resolution as a vertical list, one tap on the joystick moves one item, and the menu closes when the Setup dies with a menu on screen
- The Downloader takes a magnet link or a `.torrent` file
- Colour calibration changes live with a game open, and going back to the default resets everything
- The install media opens the graphical menu after the video output test, so installing is graphical too
- Everything that downloads checks the internet first and offers to connect to Wi-Fi; passwords have an on-screen keyboard for the joystick
- Scraper > Scrape the games and the automatic scrape go on in the background (a service, Setup > System > Services > Auto scrape), also during a game
- MAME 2010 reads each panel button once (only through the RetroPad), so Buttons layout works in it
- Video Setup > 480i games is now 480i hacks; the menu shows the network use, and its tiles stop at the ends

**Tool changes:**

- `fliperos-update notes` prints the changelog of the pending updates; `tools/make-update.sh` refuses to publish an update without `updates/notes/NNNN.md`
- New `fliperos-scrape` (the scraper of the frontend and the Setup) and `fliperos-web` (the web panel)
- `tools/cabinet-update.sh` rebuilds the flicker filter and `fliperos-color` when their source changes, and updates the frontends of the local repository

**Documentation:**

- New wiki page: Web panel. The paragraphs are shorter, and the BIOS come through Download BIOS
- The README presents FliperOS as an alternative to GroovyArcade, Batocera, Recalbox, ReplayOS and RGB-Pi

## 0.10

The Setup has a graphical interface: on the cabinet every menu is a carousel of big icons over an animated background (snow, water, fire, smoke, stars), and over SSH the same menus stay in text. Also new are a flicker filter for 480i, the choice of 640x240 or 480i for each program, colour calibration, a custom monitor range made on the geometry grid, and the choice between the radeon and amdgpu drivers on the AMD cards that work with both. The 0.9.1 ISO never got out (its build stopped on GitHub), so everything written for it below comes in this one. The amdgpu driver was seen working at 15 kHz on the cabinet's R7 240; the 480i filter and the colour calibration have not been seen on a CRT yet. An installed 0.9 already has updates 16 and 17; the rest of this list comes with this ISO.

The MAME ROM Cleaner works out of the box: `catver.ini`, `nplayers.ini` and `controls.xml` now ship in the image, so the categories, adult games, play mode and real button count filters show without copying anything. The 0.9 ISO left their folder empty. Also new are the versus scoreboard on the LED display for fighting games, the game outputs for light guns and button lights, and Arcadeflow as the Attract-Mode Plus theme. None of the scoreboard and outputs work has been tried with a real gun, LED board or two-player match on the tube. The ISO comes with updates 16 and 17 already applied; an installed 0.8.x or 0.9 gets the same changes through the updates at boot.

**System changes:**

- **Graphical Setup.** On the cabinet the FliperOS menu and the whole Setup open in a graphical interface (pygame, 320x240 stretched to the tube): menus as carousels of icons, the official icon of each program, the ROM filter as a board of tiles with the GAMES / SIZE count of what passes, the Button mapping panel and the Buttons layout drawn, the GunCon 2 calibration drawn with a target and the shots, and a new animated background each time the menu opens. On a vertical monitor the menu stands up with the tube. Over SSH, on the installation media or without KMS video the Setup is the text one, as before; `ui=text` in `fliperos.conf` keeps it in text
- **480i flicker filter**, like RePlayOS's: an OpenGL layer over every emulator and frontend (picom on the desktop) that softens the line flicker of 480i, in light, medium or strong
- **Video driver: radeon or amdgpu** on the AMD cards that work with both (GCN 1.0 and 1.1: HD 7000, R7/R9 200 and 300, like the R7 240), in Video Setup and in the installation. The Setup finds out from the kernel modules themselves whether the card has the choice. radeon is the recommended one and the default: 15 kHz was validated on it. amdgpu brings Vulkan, was seen working at 15 kHz on an R7 240, and goes in with `amdgpu.dc=0`, because the 6.18 kernel has no VGA/DVI-I output in amdgpu's new display code for these cards. Every switch is on trial: the next boot asks to confirm the picture with Enter within 15 s, and with no answer (no picture) it goes back to the previous driver and restarts by itself; a trial boot that hangs goes back at the next boot. With amdgpu set, the boot menu (a key during boot) also has a **FliperOS - radeon driver** entry. The first time the menu opens, a card running on the driver that is not the recommended one gets a popup offering the switch, once
- **Game mode**: with a game set to open at boot, it opens before everything else. The update check, the `~/roms` folders and the frontends' lists wait until the game closes, and the network is not waited for (on the cabinet the game took 56 s to open, 36 of them waiting for the network)
- **Volume leveler** (Audio Setup), off by default: a compressor in ALSA's `default`, where every emulator goes through, so loud and quiet systems come closer to the same volume, with no added delay
- **Flycast**: no loading screen (the screen stays black while the game loads; a loading error still shows), and Texture Filtering in Force Nearest, sharp pixels as on the board
- The NVIDIA firmware is back in the image: without it nouveau does not accelerate the newer cards
- Attract-Mode Plus: the joysticks come in the kernel's order. With two joysticks whose input numbers cross 9/10 (a split double encoder does), the frontend's Joy0 was the second player
- Attract-Mode Plus opens about 5 s sooner after the menu, and an arcade list is rebuilt only when its folder changes (it was redone at every opening)
- Arcadeflow in 640x240 is drawn for a 4:3 screen and stretched to the width: everything came out twice as wide. The context menu and the grouped clones work, opening a clone, and the clones of a merged romset are no longer marked unavailable
- A Wi-Fi network connected in the Setup looks for FliperOS updates right away; on a new install the update only showed at the next boot
- **GroovyMAME no longer closes at its game list.** The slimmed image came without `libX11.so`, `libXrandr.so` and `libdrm.so`, which Switchres opens by name, so no video mode was created. The build and the update put those names back
- **Scraper: art packs by torrent.** Setup > Games > Scraper > Art packs by torrent brings logos and videos from torrents, already filled with Internet Archive packs for MAME, Naomi, Atomiswave, Model 2 and Model 3. A pack only downloads when its folders have ROMs, and only the files of the games you have. Your own torrents can be added. On the cabinet only a test download was tried, not the screens on the tube
- **Scraper: choose the provider and log in.** Scraper provider picks ScreenScraper, TheGamesDB, ArcadeDB, progetto-SNAPS, MobyGames, IGDB or OpenRetro, and saves the account of the ones that ask (user and password, or API key). The ScreenScraper password used to be asked on every scrape
- **ROM Cleaner: the Naomi, Naomi 2 and Atomiswave games are filtered by the controls they really use.** MAME's XML gives nearly all of them the board's generic panel (an 8-way joystick and 6 buttons), so steering wheel, flight stick and light gun games passed as joystick games (Ferrari F355, Initial D, Club Kart, Ninja Assault...). Their controls and buttons now come from Flycast's own game table
- **The ROM Cleaner's data files are in the image**, in `/usr/local/share/fliperos/romclean`: `catver.ini` 0.289 (progetto-SNAPS), `nplayers.ini` 0.278 (NPlayers, CC BY-SA 3.0) and `controls.xml` 0.141.1 (Controls.dat). Files of your own in the romset folder, or in the one above it, are used instead. The AttractPlus ROM List gets its categories from the same `catver.ini`
- Downloader and MAME CHD Cleaner: from a game's CHD folder only the disks of the chosen versions are taken. In a merged CHD collection the parent's folder holds the disks of every version, and all of them were downloaded or copied
- **Versus scoreboard on the LED display.** In a fighting game, the Pixelcade or ZeDMD shows each side's character and the wins of the session. It works in about 200 games in GroovyMAME and 100 in RetroArch's FBNeo core, through Fightcade's detectors (downloaded by Extras > Pixelcade or ZeDMD, not in the image), and in the Sega Model 2 fighters. The list is in [Scoreboard games](https://github.com/juniorterin/fliperOS/wiki/Scoreboard-games)
- **Game outputs** (recoil, lamps, motors). GroovyMAME, Flycast, Supermodel and SM2-Emu publish them on port 8000, the MAMEHooker protocol, only while an outputs reader from Extras is installed
- **Setup > Joysticks > Buttons layout**: where the buttons of a game go on the panel, by how many buttons the game uses (1 to 5). A 4-button game can be 1 2 on top and 3 4 below, or 1 3 on top and 2 4 below. For GroovyMAME, RetroArch's MAME and MAME 2010 cores, Model 2 (SM2-Emu) and Model 3 (Supermodel). In Model 2 the panel's button N is now the game's button N; button 1 used to be on the bottom row Joysticks now comes right after Network Setup in the Setup
- Buttons layout in RetroArch's MAME 2010 core: Tekken 3 and the other games that MAME 0.139 numbers by the board's button block (1 2 4 5 of 6) keep their buttons in place. The layout of the 4-button games moved them, and one kick button did nothing
- **Setup > Emulators & Games**, after Frontend: the emulators of the desktop menu, each marked installed or not installed, and the installation of the ones that don't come in the image. Model 2 is downloaded and built from there, Fightcade 2 is downloaded, and **KOF Final Attack** is converted to Ikemen GO in 4:3 at 320x240 from the folder of the original game you bring, with the 4:3 patch. Splash screen is now the last item of the Setup
- **The cabinet's power button** closes the open game and returns to the frontend. In the frontend, the menu or the desktop it shuts down, as before
- When the session drops, the frontend closes with it. A frontend left running with no screen kept the sound card open, and GroovyMAME was silent in every game
- Fightcade at 15 kHz: the screen runs at the game's own refresh rate also for the games that stay in a table mode (vertical games, widths the modeline cannot make exact)

**Package changes:**

- RetroArch, Flycast and Dolphin are built with **Vulkan**, for the amdgpu driver. RetroArch's default stays glcore, and Flycast goes back to OpenGL while the 480i flicker filter is on. PCSX2 was seen running in Vulkan on the CRT with amdgpu (R7 240)
- An emulator no longer fails to open, with no message, when the colour calibration cannot be applied (another program holds the screen): the launchers go on without it
- ES-DE in 640x240 draws its interface in 4:3 (320x240) and stretches it 2x horizontally, so text and pictures keep their proportions on the tube (not yet seen on the CRT)
- RetroArch: the **FinalBurn Neo** core comes in the image
- RetroArch: one press of Esc closes the game. It asked for a second press with a notice that FliperOS keeps hidden
- RetroArch's FBNeo core opens the console sets (Mega Drive, Master System, ZX Spectrum and the like) that sit loose in the arcade folder
- ES-DE: RetroArch games open again; they closed in the same second with no error
- ES-DE: returning from a game no longer leaves the screen black, and the preview video no longer plays under the game
- ES-DE: Model 2, Model 3 and the MAME cores show their own logo in place of the arcade one
- Attract-Mode Plus: **Arcadeflow** is the default theme. Setup > Frontend downloads it (it has no license, so it is not in the image); without network the displays stay on Basic. The select button opens the game on the first press
- Attract-Mode Plus: Arcadeflow starts the video of the game under the selector sooner (the theme's "Video delay multiplier" at 0.25x: a quarter of a second in place of one before it loads the video)
- Attract-Mode Plus: in Arcadeflow's displays menu, the Supermodel display has the Sega Model 3 logo, and the MAME 2010 one is **MAME 2010**, with the MAME logo and picture and a tilted "2010" on them, apart from GroovyMAME's *MAME*. Every FliperOS display gets the logo of its system (GameCube for Dolphin, PlayStation for its RetroArch cores...); only the ones named like the system had it
- `~/media`: every type of art (`snap`, `preview`, `logo`, `box`, `marquee`, `dmd`, `texto`) has the same folders as `~/roms` (`mame`, `model2`, `naomi`, `retroarch/mame2010`...) in place of one per scraper platform (`arcade`, `snes`). Each games folder has its own art, and its own custom folder in Setup > Folders (`~/media/preview/model2` on another disk). What was in the platform folders is moved the next time the launcher opens; the other arcade folders still look in the `mame` one after their own
- Attract-Mode Plus: selecting games no longer leaves a zombie process behind each one
- Attract-Mode Plus: a game copied to a folder that already had its list shows up the next time the frontend opens, and a deleted one leaves. The list was made once and never looked at the folder again. An arcade list made by AttractPlus ROM List is still redone there
- SM2-Emu: FliperOS's patch adds recoil, ammo, life and credits to the outputs of the gun games (Virtua Cop, Virtua Cop 2, House of the Dead, Gunblade NY, Behind Enemy Lines, Rail Chase 2), credits to 21 games and each side's rounds to the fighters

**fliperos-setup changes:**

- **Video Setup > 480i games**: a table of every program (emulators, RetroArch cores, Fightcade, the desktop) where each one gets 640x240, 480i with the flicker filter at its own level, with a preview on the tube, or pure 480i. Saved as it changes
- **Video Setup > Colour calibration**: brightness, contrast, gamma, colour temperature, gain, black level and gamma for each gun, saturation and hue (by software on cards without a colour matrix, like the R7 240 on radeon) and the RGB range. Test patterns on the tube (colour bars, grey steps, black and white level, ColorChecker) or the numbers over SSH
- **Video Setup > Monitor Type > Custom**, right after Generic 15.7 kHz: the monitor's own range (`crt_range0`), made on the Geometry grid or typed, on top of the preset in use; choosing a preset undoes it. The Geometry grid no longer closes at the first arrow (it opens 8 pixels wider than the boot mode, like GroovyArcade's 648), and an error of the tool shows as an error, not as cancelled
- **Setup > System > Services**: SSH, the network share, `fliperos.local`, the Wi-Fi radio, the Downloader and *Wait for network*, each at boot, after boot (about 40 s later) or off. **Setup > System > Password** changes the `fliperos` password for login, SSH and the share
- **Setup > Games > Downloader > Download BIOS**: only the BIOS the games in each `~/roms` folder lack (from each RetroArch core's `.info`, MAME's XML for the arcade sets, and PCSX2's and Flycast's), file by file, from the Batocera 36 BIOS pack on the Internet Archive. It also checks by itself, in the background, each time the menu opens. Tried on the cabinet (the four PS1 BIOS, the PS2 one, Naomi and Neo-Geo); the screens were not seen on the CRT
- **Setup > Games > Custom games**: games and programs that are not a ROM (a PC game, your own emulator, a script), in groups the frontends show as systems, each with its video mode (240p, 480i or WIDTHxHEIGHT@HZ)
- **Setup > Games > Folders**: a custom folder for `~/roms`, `~/bios`, `~/media`, `~/splashscreen` or any folder inside them (an emulator, a RetroArch core, a type of art). It becomes a link to the folder chosen on a disk, and the one before stays beside it as `old-<name>`; nothing is copied or deleted
- **Button mapping**: *Keyboard encoder (MAME default keys)* writes MAME's keys of each player to RetroArch, GroovyMAME, Supermodel, Hypseus, Flycast and OpenBOR. The mapping also reaches Attract-Mode Plus, Flycast gets the hat D-pad (an Xbox 360 style controller had none) and the triggers, and a trigger saved inverted, which held a button down at rest in every emulator, is fixed, also in an old `buttons.map`. Fightcade's Dojo gets Flycast's video and control options
- Buttons layout in MAME with a keyboard: one key no longer presses two buttons when the layout moves them
- Downloader: switching the filter to another emulator no longer deletes the games the previous one brought (the Naomi and Atomiswave games left when the filter went to GroovyMAME)
- The ROM filter starts from the monitor's orientation: only horizontal games on a horizontal monitor, only vertical ones on a vertical monitor
- `fliperos-menu` typed over SSH opens the Setup in text there; frontends, games and the desktop open only from the cabinet
- Every Setup menu opens on its first item, and Games comes before Joysticks
- The progress screen fits the 15-line console of 640x240 (the Downloader scrolled the screen)
- **The Setup is grouped, in the order of setting up a cabinet**: Video Setup, Audio Setup, Network Setup, Joysticks, **Games** (Frontend, Emulators & Games, Folders, Downloader, Cleaner, Scraper, AttractPlus ROM List) and **System** (Extras, Latency, System Update, Debug mode, Splash screen). Quirks is inside Joysticks. It was one list of 17 items
- **Info balloons**: under the list, a balloon says what the item under the cursor is for, in the FliperOS menu, the Setup and its groups, Video, Audio and Network Setup, Joysticks and the Downloader. It needs the gum of this ISO: a system that came from an older ISO shows the same menus without the balloons
- MAME ROM Cleaner on a MAME 2010 romset: the Naomi and Atomiswave games the filter leaves out go with the rest. They were always kept (for Flycast, which can't read that romset) and showed up in the MAME 2010 list
- MAME ROM Cleaner and Downloader filter: *Data files* shows the three files that ship with FliperOS and their version
- AttractPlus ROM List: every folder with games gets its display, also one removed before; a folder left without games loses its display, and Arcadeflow reads a rebuilt list
- Extras: **Hook Of The Reaper** (through Wine), **QMamehook** (native, for serial-port guns) and **LEDSpicer** (button lights), the readers of the game outputs. None of them is in the image
- Extras > Pixelcade, with Pixelcade installed: update it, or install the paid art pack with the license code of the purchase
- The frontends no longer list Fightcade's whole ROM collection as FBNeo games

**Tool changes:**

- New `fliperos-color` (applies the colour calibration through DRM and in X) and `fliperos-gui` (the graphical Setup)
- New `fliperos-versus` (the scoreboard), `fliperos-outputs` (the outputs readers), `fliperos-arcadeflow`, `fliperos-fbneo` (the system of each FBNeo set) and `fliperos-powerkey`
- `tools/verify-iso.sh` checks that the three ROM Cleaner data files in the image are the repository's

**Documentation:**

- The wiki spells out the address, user and password for SSH, SFTP and the network share
- New page: [Scoreboard games](https://github.com/juniorterin/fliperOS/wiki/Scoreboard-games)
- ROMs page: where the ROM Cleaner's data files come from and how to use newer ones
- Website: the displays section (ZeDMD and the scoreboard) and a section on open hardware

## 0.9

Two or three arcade monitors: games made for several screens, such as Darius, Punch-Out!! and F355 Challenge, open each screen on its own tube. Also new is support for LED marquees, the Pixelcade and the open-source ZeDMD, which show the game you select and the game you open. The marquee support has not been tried on a real marquee yet. The ISO comes with updates 12 to 15 already applied; an installed 0.8.x gets those through the updates at boot, and the changes made after update 15 (the marquees, SM2-Emu 0.9.44, the Downloader fix) in a later update.

**System changes:**

- **Two or three CRTs.** A second and a third arcade monitor on the other analog outputs of the video card get the boot mode of the main one. Games with 2 or 3 screens open one screen per monitor, each in its own 15 kHz mode; everything else stays on monitor 1. Monitors on digital outputs (with an active converter) or on a second video card are also offered, as experimental
- **LED marquee (Pixelcade and ZeDMD).** The marquee shows the game selected in ES-DE or Attract-Mode Plus and the game opened from any frontend or emulator. When a game opens, its top three high scores (arcade games) or its name scroll once; when it closes, the marquee goes back to the selection. The frontend's screensaver puts the marquee in attract mode, RetroAchievements unlocked in RetroArch show on it, and it says "Bye" at shutdown
- Emulators fill the screen on Intel and NVIDIA cards. On a card without a low dot clock, Flycast came out narrow in the middle of the screen and Supermodel and Hypseus in a corner of it
- Downloader: changing the filter no longer deletes the BIOS (`neogeo.zip`, `qsound.zip` and the like) that games still in the folders need

**Package changes:**

- GroovyMAME: games with 2 or 3 screens (Darius, The Ninja Warriors, Punch-Out!!) get one window per monitor, also when the game is chosen in GroovyMAME's own list
- Flycast: the NAOMI multiboard games (F355 Challenge, Airline Pilots, Sega Strike Fighter) on three monitors
- SM2-Emu 0.9.44. Its project accepted FliperOS's five patches, so they are no longer applied here; Games > Model 2 updates the source before rebuilding
- RetroArch opens with `--verbose` when RetroAchievements are on and a marquee is installed, which is how an achievement reaches the marquee
- The Games menu shows the official icons of GroovyMAME, SM2-Emu and Fightcade

**fliperos-setup changes:**

- Video Setup > Multiple Monitors: *Monitor 2* and *Monitor 3* (which output each one uses), *Multi-Screen Games* (one screen per monitor, or everything on monitor 1), *Game Screen Order* and *Identify Monitors* (turns each monitor off for 3 seconds, in order)
- Extras: **Pixelcade** (downloads Pixelcade's closed-source software and artwork, hi2txt for the high scores and Java from apt), **ZeDMD** (the open-source `dmdserver` from libdmdutil) and **DOFLinx** (effects on the Pixelcade marquee during FBNeo arcade games). None of them is in the image
- Extras: choosing one that is already installed offers to download it again, which updates it
- The version shows next to "FliperOS" at the top of the Setup

**Tool changes:**

- New `fliperos-pixelcade` (the marquee events, the installs and the services) and `fliperos-dmd` (draws the 128x32 picture for the ZeDMD)
- New `fliperos-mame-screens` and `fliperos-multiscreen` (the multi-screen games in GroovyMAME and Flycast)
- udev rules that start the marquee service when a Pixelcade (LED, or LCD over USB) or a ZeDMD is plugged in

**Documentation:**

- New pages: [Multiple monitors](https://github.com/juniorterin/fliperOS/wiki/Multiple-Monitors) and [DIY hardware](https://github.com/juniorterin/fliperOS/wiki/DIY-hardware) (open-source projects to build with an Arduino, a Raspberry Pi Pico or an ESP32)
- Frontends page: the Pixelcade marquee, the ZeDMD and DOFLinx
- README: the menus explained item by item, and the LXDE desktop as the main way to copy games

## 0.8.3

Sega Model 2 on the tube: SM2-Emu replaces the Wine Model 2 Emulator, and the 2B and 2C games run at full speed even on older CPUs, stretched to fill the screen and with VSync. Every disk is also mounted by itself, with an icon on the desktop. The ISO comes with updates 10 and 11 already applied; an installed 0.8, 0.8.1 or 0.8.2 gets the same changes through the updates at boot.

**System changes:**

- **Every disk is mounted by itself**, at boot and when plugged in (a USB stick, an external HD), in `/media/fliperos/<label>`, with an icon on the LXDE desktop. Mounting, unmounting and ejecting need no password; system partitions (EFI, recovery, Windows reserved), swap, LUKS, LVM and RAID are left alone
- Downloader: Start no longer leaves the download paused. Transmission saw the torrent with no files chosen yet as finished and paused it at the seed ratio limit

**Package changes:**

- Model 2 is SM2-Emu, from the Games menu. It is not compiled into the image; the first launch clones and builds it, then lists the games in `~/roms/model2`. A set that cannot be loaded stays on that list and names the missing chip. The Wine Model 2 Emulator is no longer in the menu
- Model 2: the 2B and 2C games run at full speed on older CPUs. FliperOS patches SM2-Emu so the geometry coprocessor no longer spins while it waits for data, and builds it with link-time optimization. The emulated machine is unchanged. On an i3-540, House of the Dead went from 0.93× to 2.34× and Last Bronx from 0.71× to 1.65×
- Model 2 at 15 kHz stretches the frame to fill 640x240. The emulator's settings file starts at 4:3, which left the picture in the middle of the tube
- Model 2: VSync is on by default, so the picture no longer tears on the tube. Turning it off in the F10 menu sticks
- Model 2: the F10 settings menu can be read at 640x240. Its text was shrunk to about 6 pixels high and the window covered the menu and status bars; now the text stays at its normal size and the window scrolls
- Model 2: opening a game no longer overwrites its saved NVRAM

**fliperos-setup changes:**

- ROM Cleaner for Model 2 (now SM2-Emu): the I/O board sets `model1io.zip` and `model1io2.zip` go along with Daytona USA, Desert Tank and Virtua Cop, which do not start without them. The Model 2 game list hides them

**Tool changes:**

- New `fliperos-automount` (mounts each disk that appears) and `fliperos-sm2emu` (builds SM2-Emu with FliperOS's patches and lists the Model 2 games)

**Documentation:**

- Emulators page: SM2-Emu, built from the menu instead of into the image, its speed patches and settings
- Desktop page: disks mounted by themselves, with an icon on the desktop

## 0.8.2

Fightcade 2 on the tube as it should be: every online match in the game's native resolution, with the Setup's buttons and a pure picture. The ISO comes with updates 8 and 9 already applied; an installed 0.8 or 0.8.1 gets the same changes through the updates at boot.

**System changes:**

- The boot splash stays on screen until the menu or the frontend opens: before, it left halfway through the boot, and the login and the wait for the network (for the update check) were about 15 seconds of black screen
- **Esc closes the frontend** and returns to the FliperOS menu, in Attract-Mode Plus, ES-DE, RetroFE, Pegasus and the Fightcade lobby (only when no game is open; inside a game, Esc stays with the game)
- LXDE desktop: a window that doesn't fit the 640x480 screen, even maximized, makes the desktop scroll (move the mouse to the edge), so its buttons can be reached
- Boot splash: the title of the default theme no longer gets stuck on "AliperOS"

**Package changes:**

- Fightcade 2: **each FBNeo and FBA game plays in its own native resolution** at 15 kHz, like GroovyMAME in GroovyArcade (384x224 for CPS, with a Switchres modeline from GroovyMAME's game data), with no scaling to 320x240; SNES9x plays at the console's 256x224
- Fightcade 2: pure picture in the emulators (no scanlines, bilinear filtering, shaders or effects) with VSync on
- Fightcade 2: FBNeo and FBA get the buttons mapped in Setup > Joysticks, for each player
- Fightcade 2: the lobby opens at 512x448, with bigger text on the tube
- Fightcade 2: an FBNeo left open with no game after an error (missing ROM) closes by itself, instead of leaving a black square over the lobby

**fliperos-setup changes:**

- New: Setup > Frontend > *Add a custom frontend*, to open any program you choose (label and command) as the frontend, including at boot; *Edit or delete a custom frontend* changes or removes it

**Tool changes:**

- `fliperos-buttons fbneo MAP VERSION`: writes FBNeo's input preset from the Setup's button mapping
- New `fliperos-escquit` (Esc closes the frontend) and `fliperos-panning` (desktop scrolling)

**Documentation:**

- Fightcade 2 page: native resolution, pure picture and the lobby mode
- Website: support section and the new desktop screenshot

## 0.8.1

The first ISO with the update system: 0.8's build stopped at the audit before publishing, so 0.8.1 brings everything in 0.8 (in [CHANGELOG.md](https://github.com/juniorterin/fliperOS/blob/main/CHANGELOG.md)) and comes with updates 1 to 7 already applied. An installed 0.8 gets the same changes through the updates at boot.

**System changes:**

- New boot splash: an animated text theme in the style of modern terminals is the default
- More splash themes come in the image (Cogwheel, Into It and Windoze 95), and `~/splashscreen` is the folder for your own themes
- New default LXDE wallpaper
- The update check at boot waits for Wi-Fi to connect (on Wi-Fi it gave up before the network was up)

**Package changes:**

- OpenBOR: paks made for OpenBOR 3.0, which OpenBOR 4 refuses, open again. OpenBOR 3.0 (build 6391) comes in the image, and when OpenBOR 4 fails on a pak the launcher remembers it and opens that pak with 3.0, with the same button mapping
- Attract-Mode Plus: the Basic layout is the default, sharp on the CRT, and every display without filters gets GroovyArcade's: All Games, Most Played, and by genre, manufacturer and year

**fliperos-setup changes:**

- New: Setup > Splash screen, to choose the boot theme, with a preview
- The menu no longer freezes after a splash preview

**Tool changes:**

- ISO build: `updates/` goes into the build's Docker image, so the ISO records the level of the last update (0.8's ISO came out with level 0 and failed the audit)
- `tools/build-openbor-legacy.sh`: builds the OpenBOR 3.0 that comes in the image
- `tools/vm-test.py`: the dev and site runs record the update level after the rootfs

**Documentation:**

- Step-by-step guide from writing the USB stick to playing a game, in the README in English and in Portuguese (`README.pt-BR.md`); the Portuguese website links to the Portuguese README

## 0.8

Updates without a new ISO: from this version on, small fixes reach the installed cabinet at boot. The ISO comes with update 1, which brings everything below to an installed 0.7 (`updates/bootstrap.sh` installs the update system there).

**System changes:**

- FliperOS updates without a new ISO: at every boot with internet, before the launcher, the cabinet asks GitHub whether there are updates and asks before applying them
- Updates are numbered and always applied in order: one only goes in after all the previous ones, and a failure stops the ones after it
- Before asking, the update lists the files changed on this machine that it replaces, and keeps a copy of each in `/var/lib/fliperos/update/backup` (`fliperos-update restore N` puts them back)
- Each update is checked against the sha256 in the update list before anything is written
- Terminal: Ctrl+V pastes in Alacritty, as in the browser

**Package changes:**

- MAME 2010 as the "MAME 3D": the PlayStation-based arcade games, with their own preset in the filter
- Attract-Mode Plus: a new system's display goes to `config/displays.cfg`, which Attract-Mode Plus 3.x reads (the system didn't show up in the frontend)
- Scraper: progetto-SNAPS as the source of arcade screenshots
- The links of the MAME 0.289 romset and of the 0.288 CHDs come in the image, already filled in the Downloader

**fliperos-setup changes:**

- New: FliperOS update screen at boot (`fliperos-setup --update-check`): *Apply now* or *Not now*, with the list of replaced files
- New: Downloader — ROM/CHD MAME torrent from magnet links, downloading only what the filter chooses, through Transmission, with the final folder and Start/Pause; and Free games
- New: AttractPlus ROM List — Attract-Mode Plus game lists of the arcade folders with each game's real name, clones and bootlegs included
- Cleaner: the MAME ROM Cleaner and the MAME CHD Cleaner in one area
- Cleaner and Downloader filter: Model 2 Emulator and Supermodel (Model 3) targets, besides GroovyMAME, Flycast and MAME 2010
- Filter: Mahjong is a genre of its own, off by default
- Scraper: a single system reached Skyscraper without its folder or platform

**Tool changes:**

- `tools/make-update.sh`: publishes the current commit as the next update (`updates/index`, with the sha256 of the files)
- `updates/bootstrap.sh`: brings the update system to installs from 0.7
- `tools/cabinet-update.sh` records the update manifest and level; `tools/verify-iso.sh` checks them in the ISO

## 0.7

First published ISO. The changes are relative to 0.6, which never left the workbench.

**System changes:**

- 15 kHz kernel: kernel.org 6.18.54 LTS with the D0023R patches, the ones in GroovyArcade's `linux-15khz`
- Limine instead of GRUB, on the ISO (hybrid, BIOS and UEFI) and on the installed disk
- Boot menu with GroovyArcade's entries: 15, 25 and 31 kHz, LCD, Intel and NVIDIA in super resolution, NTSC, PAL and EDID
- Boot without text, straight to the splash, and a quiet console after it
- Network on the installed system: DNS from DHCP, wired through NetworkManager and the clock from the network
- Folders in `~`: `roms`, `bios`, `media` and `config`, also over the network (Samba)
- Sound: HDA codec always on (no pops with the menu idle) and volume keys on any screen
- LXDE desktop with the Dracula theme, Alacritty as the terminal, App Store (GNOME Software with Flathub), Falkon and Transmission
- Logging out of LXDE opens the FliperOS menu
- zsh terminal with Oh My Zsh and the Dracula theme
- Input drivers through DKMS: GunCon 2, Thrustmaster (`hid-tmff2`) and Logitech (`new-lg4ff`) wheels
- SDL mapping completed for any connected controller
- Slim ISO, below GitHub's 2 GiB per-file limit: no build packages, no apt cache, no out-of-scope firmware (NVIDIA, datacenter networking, Qualcomm SoCs) and the system in xz

**Package changes:**

- GroovyMAME: official release `gm0289sr222f` (MAME 0.289, Switchres 2.22f) instead of compiling
- GroovyMAME: `mame.ini` like GroovyArcade's, in its own Xorg with `modesetting 1`, at each game's native resolution
- RetroArch: CRT SwitchRes on, 6 cores in the image and the Core Downloader enabled
- RetroArch: automatic profile for panels and encoders, remaps for the MAME cores, input and joypad in linuxraw
- RetroArch: glcore video and sdl2 audio by default, no on-screen notifications
- MAME 2010: compiled without `_FORTIFY_SOURCE` (Tekken Tag didn't open)
- Flycast, PCSX2, Dolphin, Supermodel, Hypseus Singe and Model 2: at 15 kHz they open at 640x240 progressive, stretched to 200%, never at 480i
- PCSX2 from the official AppImage; Supermodel through the project's Makefile; Model 2 in Wine
- Flycast: the panel's directions on the D-pad, linear interpolation off, per-pixel transparency
- PCSX2: no setup wizard, in Big Picture, vsync, no mouse pointer, BIOS in `~/bios/ps2` and games in `~/roms/ps2`
- PCSX2: Mesa's OpenGL thread on; the panel's directions also on the left analog stick
- Supermodel: opens from the menu (game list in a terminal), finds the game list, Button mapping buttons; `model3` folder in the frontends
- Supermodel: CPU emulated at 75 MHz in Step 1.5 and 2.x games, which were slow (Virtua Fighter 3tb from 35 to 59 fps)
- OpenBOR in full screen out of the box
- Wine (Model 2, the Fightcade emulators), Steam and Heroic (GOG, Epic, Amazon) out of the ISO: Setup > Extras installs them over the network
- Frontends: Attract-Mode Plus, EmulationStation (ES-DE) and Pegasus as `.deb`s, in an APT repository inside the image, with the games already configured
- FliperOS 240p theme for EmulationStation and Pegasus
- Fightcade 2 as a frontend option, downloaded from its website; each match in its emulator's mode
- Fightcade's Flycast Dojo with the system Flycast's options (interpolation, transparency and both controllers)
- Attract-Mode: a new display starts with the folder's game list
- Skyscraper 3.21.0, Gum 2.0.2 (arrows in the pagination and menu sounds), AntiMicroX 3.6.1, Switchres 2.2.1

**fliperos-setup changes:**

- New: the equivalent of gasetup, in Bash and Gum, with the Dracula theme, made for 640x480i (80x30)
- Video output test with voice and *Testing Results*, ported from gatools
- Installation to HD/SSD and Recovery Mode
- Video Setup: monitor, orientation, resolution, geometry and Reset Geometry
- Audio Setup like GroovyArcade's, and menu sounds with your own WAV files
- Network Setup: Wi-Fi from the list of networks or a hidden network
- Frontend: chooses the boot launcher and installs what didn't come in the image
- Extras: installs Wine, Steam and Heroic over the network
- Latency: Standard and Low latency modes, with a hardware check
- Scraper: covers, videos and text for every frontend, with the choice of media types
- MAME ROM Cleaner (checklist parameters, like ROMLister; Flycast; network folder) and MAME CHD Cleaner
- Free games: open-source homebrew to fill the frontends
- Joysticks: Button mapping for every emulator (RetroArch, GroovyMAME, Flycast and Flycast Dojo, PCSX2, Dolphin, Supermodel, Hypseus Singe, OpenBOR), light gun and wheel calibration, parallel port joysticks
- `usbhid` quirks for USB controllers
- The cabinet's controller in the menus
- Debug mode and System Update; the Setup waits for the package lock instead of failing
- Start frontend and Start desktop through tty1 (the desktop didn't open from the menu)

**Tool changes:**

- `tools/vm-test.py`: installs in QEMU and boots the disk on BIOS and UEFI; captures the screens; `dev` mode with a fake gamepad
- `tools/verify-iso.sh`: read-only audit of the generated ISO
- `tools/cabinet-push.sh`: updates a cabinet over the network, without a new ISO
- Documentation in the wiki (`docs/wiki`, `tools/wiki-publish.sh`) and in a single HTML file (`tools/render-docs.py`)
- `tools/release-publish.sh`: publishes the ISO to Releases with this changelog
- Automatic release: pushing a version tag builds the ISO on GitHub Actions and publishes it (`.github/workflows/release.yml`)
