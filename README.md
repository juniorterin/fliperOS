<p align="center">
  <a href="https://fliperos.juniorter.in"><img src="website/public/art/og-room.png" width="100%" alt="Pixel art of a white arcade cabinet in a purple-lit room, a fighting game on its CRT and the PC beside it"></a>
</p>

<h1 align="center">FliperOS 0.33</h1>

<p align="center">
  <a href="https://donate.stripe.com/7sYbJ3cetcU17Cm5eM3VC00"><img alt="Donate with Stripe" src="https://img.shields.io/badge/donate-with%20Stripe-635BFF?style=for-the-badge&logo=stripe&logoColor=white&labelColor=282a36"></a>
</p>

<p align="center">
  <b>Arcade Linux. Built for CRT.</b><br>
  Ubuntu 24.04 for arcade cabinets with a 15 kHz tube, set up from the cabinet itself.
</p>

<p align="center">
  <a href="https://github.com/juniorterin/fliperOS/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/juniorterin/fliperOS?label=release&style=for-the-badge&color=ff79c6&labelColor=282a36"></a>
  <a href="https://github.com/juniorterin/fliperOS/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/juniorterin/fliperOS/total?label=downloads&style=for-the-badge&color=50fa7b&labelColor=282a36"></a>
  <a href="https://github.com/juniorterin/fliperOS/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/juniorterin/fliperOS?label=stars&style=for-the-badge&color=f1fa8c&labelColor=282a36"></a>
  <a href="https://github.com/juniorterin/fliperOS/commits/main"><img alt="Last commit" src="https://img.shields.io/github/last-commit/juniorterin/fliperOS?label=last%20commit&style=for-the-badge&color=8be9fd&labelColor=282a36"></a>
</p>

<p align="center">
  <img alt="Ubuntu 24.04" src="https://img.shields.io/badge/Ubuntu-24.04-E95420?logo=ubuntu&logoColor=white">
  <img alt="Kernel 6.18 LTS" src="https://img.shields.io/badge/kernel-6.18%20LTS-FCC624?logo=linux&logoColor=black">
  <img alt="15 kHz" src="https://img.shields.io/badge/CRT-15%20kHz-bd93f9">
  <img alt="Switchres" src="https://img.shields.io/badge/modes-Switchres-ff79c6">
  <img alt="AMD, NVIDIA and Intel" src="https://img.shields.io/badge/GPU-AMD%20%C2%B7%20NVIDIA%20%C2%B7%20Intel-ff5555">
  <img alt="amd64" src="https://img.shields.io/badge/arch-amd64-6272a4">
  <img alt="Limine" src="https://img.shields.io/badge/boot-Limine-ffb86c">
</p>

<p align="center">
  <a href="https://t.me/fliperos15khz"><img alt="Telegram group" src="https://img.shields.io/badge/Telegram-join%20the%20group-26A5E4?logo=telegram&logoColor=white"></a>
  <a href="https://discord.gg/cTmuAKZnht"><img alt="Discord server" src="https://img.shields.io/badge/Discord-join%20the%20server-5865F2?logo=discord&logoColor=white"></a>
  <a href="https://fliperos.juniorter.in"><img alt="Website" src="https://img.shields.io/badge/website-fliperos.juniorter.in-50fa7b?logo=googlechrome&logoColor=white"></a>
  <a href="https://github.com/juniorterin/fliperOS/wiki"><img alt="Wiki" src="https://img.shields.io/badge/docs-wiki-8be9fd?logo=github&logoColor=white"></a>
</p>

<p align="center">
  <a href="https://github.com/juniorterin/fliperOS/releases/latest"><b>Download</b></a> ·
  <a href="https://fliperos.juniorter.in">Website</a> ·
  <a href="https://github.com/juniorterin/fliperOS/wiki">Wiki</a> ·
  <a href="CHANGELOG.md">Changelog</a> ·
  <a href="https://t.me/fliperos15khz">Telegram</a> ·
  <a href="https://discord.gg/cTmuAKZnht">Discord</a>
  <br>
  <b>English</b> · <a href="README.pt-BR.md">Português</a>
</p>

Ubuntu 24.04 (amd64) for arcade cabinets with a CRT monitor, in the style of GroovyArcade: a **15 kHz kernel**, Switchres, emulators and frontends ready to play, and a setup menu (`fliperos-setup`) made for the tube's screen. A PC alternative to GroovyArcade, Batocera, Recalbox, ReplayOS and RGB-Pi for 15 kHz arcade CRTs.

In development: 0.33 is tested in QEMU and on a 15 kHz CRT cabinet. Full documentation in the **[wiki](https://github.com/juniorterin/fliperOS/wiki)**. Website: **[fliperos.juniorter.in](https://fliperos.juniorter.in)** (source in [`website/`](website)). The **[Telegram group](https://t.me/fliperos15khz)** and the **[Discord server](https://discord.gg/cTmuAKZnht)** have questions, photos of cabinets and help from other users (on Discord, messages are translated between Portuguese, English, Spanish and Italian); each release is posted in both, with pictures and how the new features work.

## New: FliperOS Matchmaker, online play (beta)

<p align="center">
  <a href="https://fliperos.juniorter.in/en/matchmaker"><img src="website/public/screenshots/anim/matchmaker-tour.webp" width="640" alt="The FliperOS Matchmaker on a 320x240 screen: the game list with ONLINE NOW, the lobby of Street Fighter II, a duel card swiped to the right, DUEL! with two fists meeting, the game copied from the other cabinet, YOU WIN 5 to 3 and an X-Men party room counting down"></a>
</p>

> [!WARNING]
> **Beta.** The Matchmaker came in update 124 and is being tested between real cabinets now. A duel that loses sync counts nothing, and a game or emulator may still misbehave online. Tell us in the [Telegram group](https://t.me/fliperos15khz) or on [Discord](https://discord.gg/cTmuAKZnht) what worked and what didn't, with the game and the time.

A frontend made for playing online with cabinets anywhere. It looks like the FliperOS frontend's list, with **ONLINE NOW** on top: the games people are playing right now, the players looking for a duel and the open parties. The cabinet is online only while it is open.

- **Duels by cards.** Favourite a game with a scoreboard and pick the first to (FT3 to FT15). The players looking for a fight show as cards: left passes, right sends a fist, and two fists that meet start the duel. The result goes into a record signed by the server, with REMATCH (sides swapped) and REPORT.
- **Open parties** of up to ten players, with QUICK JOIN and knock-to-join.
- **Rollback in GroovyMAME and HBGroovyMAME** (a FliperOS patch), Flycast GGPO for Naomi, Atomiswave and **Dreamcast**, and RetroArch net play cores.
- **The game comes from the other cabinet** when you don't have it: only the files that are missing, cabinet to cabinet, never through the server.
- **WireGuard per match**, direct first, with a relay that carries only the inputs; **FairPlay** (same build on both sides, no cheats or save states, leaving loses); your **NICK#tag** in the cloud backup with a 6-digit PIN.

<table>
  <tr>
    <td align="center" width="33%"><img src="website/public/screenshots/matchmaker/swipe-card.webp" width="240" alt="A Matchmaker duel card: MANGO#a7k2 on cable at 28 ms, 34 wins and 12 losses in Street Fighter II, PASS on the left and DUEL on the right"><br><sub><b>Duel cards</b>: left passes, right sends a fist</sub></td>
    <td align="center" width="33%"><img src="website/public/screenshots/matchmaker/lobby.webp" width="240" alt="The Matchmaker lobby of Street Fighter II: players LOOKING, PLAYING with the score and IN PARTY, each with cable or Wi-Fi and the ping"><br><sub><b>Lobby</b>: who is looking, playing and in a party</sub></td>
    <td align="center" width="33%"><img src="website/public/screenshots/matchmaker/result.webp" width="240" alt="The Matchmaker result: YOU WIN, 5 against 3 in a first to 5, counted in your record, with REMATCH, BACK and REPORT"><br><sub><b>Result</b>: counted in your record, with REMATCH</sub></td>
  </tr>
</table>

Open it from **Start Matchmaker** in the FliperOS menu, or make it the frontend in Setup > Frontend. Everything about it: the **[Matchmaker page](https://fliperos.juniorter.in/en/matchmaker)** of the website and the [wiki](https://github.com/juniorterin/fliperOS/wiki/Matchmaker).

<table>
  <tr>
    <td align="center" width="33%"><img src="website/public/screenshots/frontend/full.webp" width="240" alt="FliperOS frontend in full screen: Aggressors of Dark Kombat with its video behind and its name, year and controls in front"><br><sub><b>Full screen</b>: the game's video behind, its name and info in front</sub></td>
    <td align="center" width="33%"><img src="website/public/screenshots/frontend/grid.webp" width="240" alt="FliperOS frontend in grid view: six arcade games, three per row"><br><sub><b>Grid</b>: three per row, every visible game playing its video</sub></td>
    <td align="center" width="33%"><img src="website/public/screenshots/frontend/list.webp" width="240" alt="FliperOS frontend in list view: arcade game names on the left, the picture and info on the right"><br><sub><b>List</b>: the games on the left, picture, logo and info on the right</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="website/public/screenshots/gui/setup.webp" width="240" alt="FliperOS Setup carousel on Video Setup"><br><sub><b>Setup</b>: every menu is an arcade carousel drawn at 320x240</sub></td>
    <td align="center"><img src="website/public/screenshots/anim/frontend-play.webp" width="240" alt="Animation: a game card opens, Play is pressed and the game starts"><br><sub><b>Play</b>: the card opens, Play, and the game is on the tube</sub></td>
    <td align="center"><img src="website/public/screenshots/anim/romfilter.webp" width="240" alt="Animation: the MAME ROM filter, the game count changing as tiles are set"><br><sub><b>ROM filter</b>: games and size change with every tile you set</sub></td>
  </tr>
</table>

<sub>Real captures at 320x240, the way the tube shows them.</sub>

## What's included

- 📺 **Video**: 6.18 LTS kernel with the 15 kHz patches, boot at 15, 25 or 31 kHz or LCD, Switchres.
- 🕹️ **Emulators**: GroovyMAME, RetroArch, Flycast, PCSX2 (and PCSX2x6 for Namco 246/256), Dolphin, Keisho (Model 2 and Model 3), Hypseus Singe and OpenBOR; Wine, Steam and Heroic through Setup > Games > Extras. Three are not in the image and **install themselves when you open the first game**: HBGroovyMAME (HBMAME with Switchres), Odin (Sega Hikaru and Gaelco 3D) and the AnyBOR core (OpenBOR inside RetroArch).
- 🎮 **Frontends**: FliperOS's own frontend by default (in the look of the Setup menu: list, full screen with a wheel of logos, and grid; clones folded under each game; letter-by-letter scrolling; menu sounds and music), plus Attract-Mode Plus, EmulationStation (ES-DE) and Pegasus (built on the cabinet the first time you choose them) and Fightcade 2, whose online matches play in each game's native resolution on the tube.
- 🔫 **Light gun**: GunCon 2 out of the box (driver via DKMS), calibrated for the tube in Setup > Joysticks. Wheels too.
- ⚙️ **Setup**: video, geometry, audio (stereo or mono, menu sounds), network, scraper, ROM lists, MAME romset cleaning, controls (Map controllers with eight player slots) and latency.
- 📁 **Folders** `roms`, `bios`, `media`, `nvram`, `save`, `cheats` and `config` in `~` and over the network (Samba); LXDE desktop with an app store.
- 🔑 **SSH** on from the first boot (`ssh fliperos@fliperos.local`, password `fliperos`). Under the menus it's a regular Ubuntu, so an AI assistant can configure it over SSH.

<table>
  <tr>
    <td align="center" width="33%"><img src="website/public/art/arcade-link-4.png" width="288" alt="Pixel art of four Super Street Fighter II cabinets joined by network cables"><br><b>Linked cabinets</b><br><sub>A network cable between cabinets: the four-cabinet Street Fighter tournament, races of up to eight, and party play on the local network.</sub></td>
    <td align="center" width="33%"><img src="website/public/art/arcade-3-screens.png" width="208" alt="Pixel art of a sit-down racing cabinet with three CRTs side by side"><br><b>Two or three screens</b><br><sub>Darius, Punch-Out!! and F355 Challenge, each screen on its own CRT.</sub></td>
    <td align="center" width="33%"><img src="website/public/screenshots/anim/setup-guncon.webp" width="240" alt="Animation: the GunCon 2 calibration, shots at the corners and one in the center"><br><b>Light gun on the tube</b><br><sub>GunCon 2 with its driver built in and a calibration made for the CRT.</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="website/public/screenshots/anim/frontend-commercial.webp" width="240" alt="Animation: commercial mode, two coins adding minutes on screen"><br><b>Commercial mode</b><br><sub>Each coin adds minutes, and the game closes when they end.</sub></td>
    <td align="center"><img src="website/public/screenshots/anim/setup-colour.webp" width="240" alt="Animation: gamma and colour changing on screen in the Setup"><br><b>Colour and interlace</b><br><sub>Gamma and colour change as you move them; interlaced games get a flicker filter.</sub></td>
    <td align="center"><img src="website/public/screenshots/anim/setup-latency.webp" width="240" alt="Animation: Setup latency screen, Standard and Low latency modes"><br><b>Low latency</b><br><sub>1000 Hz USB, kernel preemption, frame delay and preemptive frames.</sub></td>
  </tr>
</table>

## Web panel: the cabinet from your phone

Open **http://fliperos.local** on a phone or PC on the same network (user `fliperos`, password `fliperos`). Nothing to install. From the couch you can:

- **pick a game and play it** on the tube, with the pictures, history and buttons of each arcade game from the Arcade Database;
- **watch the cabinet live** in the browser, and put the live screen and the game's marquee in OBS;
- **change colour, Interlaced hacks and other settings** while a game runs;
- **copy games, BIOS and artwork**, filter a MAME romset and download only what suits your cabinet;
- **check the system** (video mode and modeline, temperatures, logs), preview the marquee (Pixelcade or ZeDMD) with no hardware, or open a terminal.

<p align="center">
  <img src="website/public/screenshots/web/frontend-en.webp" width="600" alt="Web panel in a browser: Street Fighter II playing now on the cabinet, at 15.688 kHz, with volume and the game's systems">
  <img src="website/public/screenshots/web/phone-en.webp" width="173" alt="Web panel on a phone: now playing at 59.6 FPS and the game list with search">
</p>

At the cabinet, hold **Start and Down** for a second in any game to open the [on-screen menu](https://github.com/juniorterin/fliperOS/wiki/On-screen-menu): Interlaced filter, scanlines, geometry, colour and the GunCon 2, saved per game if you want, plus **Media capture** (a thumbnail of the screen or a 30 s preview video, saved as the game's art), the emulator's menu and Quit, over the running game.

Every page in detail: [Web panel](https://github.com/juniorterin/fliperOS/wiki/Web-panel).

### New: your controller on the stream

The stick and the buttons light up on your live stream while you press them on the cabinet, like the input displays of fighting game streams. It's a page for an OBS Browser Source, with a transparent background: copy its address from **Live > Controller for OBS** and paste it in OBS.

It reads the controls of Button mapping, joysticks and keyboard encoders alike, for one or two players. You restyle it in the panel, in a CSS editor with a live preview, and a saved style shows up in OBS at once. Step by step and CSS examples: [Controller on the stream](https://github.com/juniorterin/fliperOS/wiki/Controller-overlay).

<p align="center">
  <img src="website/public/screenshots/anim/web-controller.webp" width="600" alt="Animation: the Controller for OBS page, two players' sticks leaning and buttons lighting up while Street Fighter II is played on the cabinet">
</p>

## From zero to playing: step by step

This guide goes from an empty cabinet to a game on screen. Each step says what you will see and what to press. The details behind each screen are in the wiki pages linked along the way.

### 1. What you need

- **A PC (amd64)** for the cabinet. For arcade games up to the 90s and consoles up to the PlayStation, a 2-core CPU, 4 GB of RAM and a 16 GB disk are enough. For PS2, Model 3 and Dreamcast, a 4-core CPU with AVX2 (Core i7-7700, Ryzen 5 3600 or newer), 16 GB and an SSD. The disk you install to is **erased completely**.
- **A graphics card with analog output.** The best fit is an **AMD Radeon with VGA or DVI-I** from the HD 2000 series to the R7/R9 (GCN 1.0), which generates 15 kHz natively. Intel and NVIDIA work at 15 kHz with "super resolution" modes (an Intel HD of the first generation has only OpenGL 2.1: no EmulationStation-DE, no interlaced flicker filter, no Vulkan; see its limits in the wiki); an NVIDIA with VGA or DVI-I (GeForce 8 to GTX 900) gets native resolutions if it passes the low resolution test. Cards without an analog output need a DisplayPort/HDMI to VGA converter. The full list is in [Video cards](https://github.com/juniorterin/fliperOS/wiki/Video-cards).
  - **Intel HD: you need a monitor at a standard frequency first.** The boot menu and the installation are drawn at 31 kHz, and an Intel card does not make low clocks. Install FliperOS and set the video with a regular VGA monitor (an LCD or a PC monitor), and only then power off and connect the CRT.
- **The monitor**: an arcade CRT (15 kHz), a TV through a VGA to SCART/component adapter, or a 25/31 kHz monitor. An LCD also works.
- **A USB stick of 4 GB or more** (it will be erased).
- **A USB keyboard** for the installation. After that, the panel or a gamepad moves through all the menus.
- **A network connection** (cable or Wi-Fi), to copy games from another computer and to receive updates. Optional, but it makes everything easier.
- **Another computer** (Windows, Linux or macOS) to write the USB stick and, later, to copy the games over the network.

### 2. Download the ISO

1. Open [Releases](https://github.com/juniorterin/fliperOS/releases) and download `fliperos-0.33.iso` from the latest version (what changed is in [CHANGELOG.md](CHANGELOG.md)).
2. If the release lists a SHA-256, compare it: `sha256sum fliperos-0.33.iso` on Linux, `Get-FileHash fliperos-0.33.iso` in Windows PowerShell.

### 3. Write the USB stick

The ISO must be written **byte for byte**. Programs that rebuild the stick's boot structure break it: **Rufus in its default mode ("ISO image"), Ventoy and UNetbootin don't work.**

- **Windows, macOS or Linux, the easiest**: [balenaEtcher](https://etcher.balena.io). *Flash from file* > choose the ISO > *Select target* > the USB stick > *Flash!*.
- **Windows with Rufus**: choose the stick and the ISO, click *START* and, when it asks, choose **"Write in DD Image mode"**.
- **Linux**: find the stick with `lsblk` (here `/dev/sdX`; the wrong device erases the wrong disk) and run:

  ```bash
  sudo dd if=fliperos-0.33.iso of=/dev/sdX bs=4M status=progress conv=fsync
  ```

### 4. Prepare the cabinet's BIOS

Enter the BIOS/UEFI setup (usually **Del**, **F2** or **F10** right after power-on) and:

1. **Disable Secure Boot**: the 15 kHz kernel is custom and unsigned, and with Secure Boot on it doesn't start.
2. **SATA mode on AHCI** (not RAID or Intel RST); otherwise the installer doesn't see the disk.
3. **Boot from the USB stick**: put it first in the boot order, or use the one-time boot menu (often **F8**, **F11** or **F12**). BIOS (legacy) and UEFI both work.

Save and exit with the stick plugged in.

**With an Intel HD card**, keep the regular monitor (standard frequency) connected through steps 5 and 6, and connect the CRT only after the installation.

### 5. Boot from the USB stick

1. **Wait about 10 seconds without pressing anything.** The boot menu (15 kHz, 25 kHz, 31 kHz, LCD...) is drawn at 31 kHz, so **it doesn't show on a 15 kHz tube**. With no key pressed, the **15 kHz** entry boots by itself, which is the safe one for a cabinet. On a PC monitor or an LCD, you can pick *SVGA / LCD monitor* in the menu instead.
2. The FliperOS splash appears, already at 15 kHz.
3. **Output test.** FliperOS turns on one video output at a time and a voice says *"Testing output VGA 1. If you can see this screen, press Enter."* When the text *"If you can see this screen clearly, press ENTER"* is readable on **your** monitor, press **Enter**. Without Enter it moves on to the next output and repeats the round up to three times.
4. **Testing Results** shows the card, the output, the mode and the frequency. Choose **Validate settings** (or **Repeat test**).
5. **Monitor type**: choose your monitor from the list (for example *generic_15* for a common arcade monitor or TV, *arcade_15*, *ntsc*, *pal*, or a specific model). The list opens on the suggestion for the boot entry. The full table of boot entries is in [Install](https://github.com/juniorterin/fliperOS/wiki/Install).

### 6. Install to the disk

The **FliperOS Setup** menu opens (Install to HD/SSD, Recovery Mode, Terminal, Shutdown). The arrows move, **Enter** confirms and **Esc** goes back.

1. Choose **Install to HD/SSD**.
2. **Do you want to configure video?** Choose *Yes* to adjust it now (you can also do it later in Setup > Video Setup):
   - **Monitor Type**: the same monitor as in the test;
   - **Monitor Orientation**: horizontal, or vertical for a rotated monitor (vertical games);
   - **Resolution**: the modes your monitor and card accept (the suggestion is fine);
   - **Geometry**: a grid to center the picture and fit its size on the tube. Use the arrows to adjust and Enter to save.

   Right after the video comes **Sound: stereo or mono?**: *Stereo* (two speakers, left and right apart) or *Mono* (one speaker: both channels mixed and played on both outputs). Change it later in Setup > Audio Setup.
3. **Automatically Partition**: choose the disk by model, size and type (USB/NVMe/SATA). If yours isn't listed, **My drive is not listed (details)** explains why (usually the SATA mode, step 4).
4. **WARNING**: it shows the disk that will be **completely erased**. Check it and confirm (*No* goes back to the list).
5. **Installing FliperOS**: a progress bar with the current step. It takes a few minutes.
6. **Installation completed successfully**: remove the USB stick and choose **Reboot now**. On an **Intel HD**, power off instead: move the cable from the regular monitor to the CRT, then turn the cabinet on.

<p align="center">
  <img src="website/public/screenshots/anim/install.webp" width="320" alt="Animation: the installation on the tube, picking the monitor and the disk, then the progress bar">
  <br><sub>The installation on the tube (2x speed).</sub>
</p>

### 7. First boot of the installed system

1. The cabinet boots straight to the splash, without text.
2. **Nothing to choose for what opens at power on**: it is the FliperOS frontend (change it later in Setup > Frontend). A short wizard gets the cabinet ready: **Wi-Fi** (only when the network cable brings no internet and there is a Wi-Fi adapter), **controls** (the Button mapping of step 8) and the **live screen** of the web panel.
3. When you leave the frontend (Esc), the **FliperOS menu** appears: *Start frontend*, *Start desktop*, *RetroAchievements*, *Setup*, *Exit to shell*, *Shutdown / Reboot*. The title shows the cabinet's IP address. Every item is explained in [The menus, item by item](#the-menus-item-by-item).
4. **Network**: a network cable works by itself. For Wi-Fi: *Setup > Network Setup*, choose the network and type the password. Once connected, the IP appears in the menu title.
5. **Updates**: at each boot with internet, if there is a FliperOS update, a screen describes it and asks **Apply now** or **Not now**.

<p align="center">
  <img src="website/public/screenshots/gui/main.webp" width="400" alt="The FliperOS menu: Start frontend selected in the carousel, the network address and disk use at the top">
  <br><sub>The FliperOS menu, with the cabinet's IP address at the top.</sub>
</p>

### 8. Set up the controls

In the menus, the panel or a gamepad already acts as the keyboard: directions = arrows, button 1 = Enter, button 2 = Esc.

1. *Setup > Joysticks > Controllers / Arcade panel > Map controllers* (the first boot already offers it; this is how to redo it). It shows eight player slots: **hold a button** on a controller for about a second and it takes the slot.
2. Open the card of a controller and choose *Map all buttons*: press what it asks for, in order: up, down, left, right, **buttons 1 to 8** in panel order (1 2 3 in the top row, 4 5 6 in the bottom row, and so on), **Start** and **Coin**. With nothing pressed for 8 seconds, that input is skipped. A joypad FliperOS already knows can keep its own layout with nothing to press. *Test controller* lights every button live.
3. The mapping goes to every emulator at once (GroovyMAME, RetroArch, Flycast, PCSX2, Dolphin, Keisho, Hypseus, Odin and OpenBOR).
4. Light gun (GunCon 2), wheel and pedals have their own calibrators in the same menu, and *Setup > System > Quirks* fixes USB devices that arrive wrong (for example a dual encoder showing up as a single player). See [Controls](https://github.com/juniorterin/fliperOS/wiki/Controls).

<p align="center">
  <img src="website/public/screenshots/anim/setup-buttons.webp" width="320" alt="Animation: Button mapping, how many players, then each button asked for in turn">
  <br><sub>Button mapping: press each button when asked; the layout follows your panel.</sub>
</p>

### 9. Copy your games

Use only games you have the right to use (your own dumps, or the free homebrew from *Setup > Games > Downloader > Free games*).

**Use the LXDE desktop.** Plug a USB mouse and keyboard into the cabinet and choose **Start desktop** in the FliperOS menu. It is a regular desktop, and it makes all the work with games easier:

- **Folders**: the file manager opens your home folder, with `roms`, `bios`, `media`, `nvram`, `save`, `cheats` and `config`. You see where each file goes and can create, rename and move files with the mouse.
- **Browser**: *Falkon (browser)* in the desktop menu, to search for the torrents of your games.
- **Torrents**: *Transmission (torrent)* opens the `.torrent` files and magnet links from the browser. When the download finishes, move the files from `Downloads` to the right folder in `roms`.
- **External storage**: plug in a USB stick or an external disk. It is mounted by itself and gets an icon on the desktop: open it, copy the files and paste them into the right folder in `roms` (or `bios`).
- **To go back to the games**: *Logout* in the desktop menu > back to the FliperOS menu.

<p align="center">
  <img src="website/public/screenshots/desktop.webp" width="480" alt="The LXDE desktop with the Dracula theme and a pixel-art city wallpaper">
  <br><sub>The LXDE desktop: Dracula theme, Games menu, app store and an icon for each disk.</sub>
</p>

**Over the network**, from another computer on the same network:

- **Windows**: in File Explorer's address bar type `\\fliperos\roms` (or `\\IP-of-the-cabinet\roms`) and press Enter. If it asks for a login: user `fliperos`, password `fliperos`.
- **macOS**: Finder > Go > Connect to Server > `smb://fliperos.local/roms`.
- **Linux**: `smb://fliperos.local/roms` in the file manager.
- Also available: `\\fliperos\bios` (BIOS files), `\\fliperos\media` (artwork) and `\\fliperos\config` (emulator settings).

**SFTP** also works: `fliperos@fliperos.local`, password `fliperos`.

**Each emulator has its folder** in `roms`. Copy the files as they come: MAME sets stay zipped and are **never renamed** (`sf2ce.zip`, not `Street Fighter II.zip`).

| Folder | Games | Emulator |
| --- | --- | --- |
| `mame` | Arcade: MAME sets (`.zip`, `.7z`) and their CHD folders | GroovyMAME |
| `naomi`, `naomi2`, `atomiswave` | Sega Naomi and Sammy Atomiswave sets | Flycast |
| `model3` | Sega Model 3 sets | Model 3 (Keisho) |
| `model2` | Sega Model 2 sets | Model 2 (Keisho) |
| `dreamcast` | `.gdi`, `.cdi`, `.chd` | Flycast |
| `ps2` | `.iso`, `.chd`, `.cso` | PCSX2 |
| `dolphin` | GameCube and Wii (`.iso`, `.rvz`, `.wbfs`) | Dolphin |
| `retroarch/<core>` | Consoles and computers; the `_info.txt` in each folder lists the extensions | RetroArch |
| `hbmame` | HBMAME homebrew and hacks (`.zip`), with their clones | HBGroovyMAME |
| `odin` | Sega Hikaru and Gaelco 3D sets | Odin |
| `chihiro` | Sega Chihiro: the game disc (`.7z`, `.cue`, `.gdi`, `.chd`), converted on first open, or a netboot `.bin` | xemu |
| `neogeolauncher` | Neo Geo: `.zip` sets and `.neo` (cartridge), `.chd` and `.cue` (Neo Geo CD) | Neo Geo Launcher |
| `cps2recomp` | Capcom CPS-2 and CPS-1: MAME `.zip`, `.7z` or `.rar` sets | CPS-2 Recomp |
| `copperline` | Commodore Amiga: `.adf`, WHDLoad `.lha`, `.hdf`, CD32 `.cue`/`.chd` (Kickstarts in `~/bios/amiga`) | Copperline |
| `amiberry` | Commodore Amiga (its own folder): `.adf`, WHDLoad `.lha`, `.hdf`, CD32 `.cue`/`.chd` (Kickstarts in `~/bios/amiga`) | Amiberry |
| `namco2x6` | Namco System 246 and 256 | PCSX2x6 |
| `openbor/Paks` | OpenBOR games (`.pak`); `openbor` is a shortcut to `retroarch/anybor` | AnyBOR core in RetroArch |

**BIOS** come by themselves: *Setup > Games > Downloader > Download BIOS* brings the ones your games lack. Ones you bring yourself go in `bios`, never in a games folder: `bios/mame` for MAME (`neogeo.zip`, `qsound.zip`...), `bios/dc` for Flycast (`naomi.zip`, `awbios.zip`, `dc_boot.bin`), `bios/ps2` for PCSX2, and the `bios` folder itself for the RetroArch cores.

Has a full MAME romset? *Setup > Games > Cleaner > MAME ROM Cleaner* keeps only the games that work and suit your cabinet (horizontal or vertical, the controls you have) and puts them in the right emulator's folder. More in [ROMs, BIOS and artwork](https://github.com/juniorterin/fliperOS/wiki/ROMs).

### 10. Make the frontend show the games

1. **The FliperOS frontend makes its lists by itself.** When it opens, and whenever a games folder changes, it redoes them in the background. Arcade games get their real name (*Street Fighter II* instead of `sf2`), year, manufacturer and clones from MAME's data; a new set may take about a minute the first time.
2. **Artwork** (screenshots, logos, videos, descriptions): the frontend fetches what a game lacks when the cursor stays on it for 2 seconds, and keeps fetching in the background while it is open. To do it all at once, use *Setup > Games > Scraper*, which needs internet. See [Scraper](https://github.com/juniorterin/fliperOS/wiki/Scraper).
3. **If you use Attract-Mode Plus instead**: *Setup > Frontend* > choose it (the Setup creates a system for each folder that has games; do it again every time a folder gets its first games) and run *Setup > Games > AttractPlus ROM List* for the real names. For games added later, run the ROM List or the Scraper again.

Details in [Frontends](https://github.com/juniorterin/fliperOS/wiki/Frontends) and [Adding games](https://github.com/juniorterin/fliperOS/wiki/Adding-games).

<p align="center">
  <img src="website/public/screenshots/anim/frontend-info.webp" width="320" alt="Animation: a game's card in the frontend (Play, favourite, more), then its page with buttons, pictures and history">
  <br><sub>Each game's page: its buttons on your panel, pictures and history.</sub>
</p>

### 11. Play

1. In the FliperOS menu choose **Start frontend** (or just turn the cabinet on: the default launcher opens by itself).
2. In the **FliperOS frontend**: **up/down** move through the games (hold to jump letter by letter), **left/right** change the game list (each folder, and *Arcade* with all the arcade folders together) and **Start** switches between list, full screen and grid. **Button 4** marks a favourite and **button 5** opens the filters; **Tab** opens the options. (In **Attract-Mode Plus**, left/right change the system and up/down move through the games; **Tab** opens its configuration, where *Controls* binds buttons to change filters and anything else.)
3. Press **button 1** (or Enter) on a game and choose *Play*. The screen goes black for a moment while Switchres sets the video mode for that game, and the game starts.
4. Insert a credit with **Coin** and start with **Start**.
5. **Leaving the game**: hold **Coin + Start** for a second, in any emulator. **Coin + button 1** opens the emulator's own menu, and **Start + Down** the FliperOS on-screen menu, which also has *Quit*. You go back to the game list. The shortcuts can be changed in the frontend's *Tab > Frontend controls* ([Frontend controls](https://github.com/juniorterin/fliperOS/wiki/Frontend-controls)).
6. **Button 2** in the game list (or **Esc**, and confirming) leaves the frontend and returns to the FliperOS menu, where *Shutdown / Reboot* turns the cabinet off safely.
7. **The cabinet's power button** (a short press): with a game open, it closes the game and returns to the game list; in the game list, it turns the cabinet off safely. So from inside a game it takes two presses to power off: wait for the list to show before the second one.

### 12. If something goes wrong

- **No picture at boot**: wait 10 seconds (the menu doesn't show at 15 kHz). On a 15 kHz-only tube, connect an LCD temporarily to choose another boot entry.
- **The installer doesn't list the disk**: SATA mode on AHCI in the BIOS. *My drive is not listed (details)* shows what Linux sees.
- **The picture is off-center or too big**: *Setup > Video Setup > Geometry*.
- **Two or three monitors** (Darius, Punch-Out!!, F355 Challenge): *Setup > Video Setup > Multiple Monitors*, see [Multiple monitors](https://github.com/juniorterin/fliperOS/wiki/Multiple-Monitors).
- **A system doesn't appear in the frontend**: the folder needs at least one game file (the `_info.txt` doesn't count); then choose the frontend again in *Setup > Frontend*.
- **A game doesn't open**: turn on *Setup > System > Debug mode* to see the emulator's messages on screen; without it they are saved in `/opt/fliperos/logs`. A missing BIOS: *Setup > Games > Downloader > Download BIOS*.
- **No sound**: *Setup > Audio Setup* chooses the card and the volume and plays a test.
- **Something the menus don't cover**: over SSH (`ssh fliperos@fliperos.local`, password `fliperos`) it's a regular Ubuntu 24.04, and an AI assistant with terminal access can configure it for you. On a network you don't control, change the password with `passwd`.

More in [Installed system](https://github.com/juniorterin/fliperOS/wiki/Installed-system), [Frontends](https://github.com/juniorterin/fliperOS/wiki/Frontends) and [Latency](https://github.com/juniorterin/fliperOS/wiki/Latency).

## The menus, item by item

Everything in the menus, in the order it appears on screen. In any menu: **arrows** move, **Enter** confirms, **Esc** goes back (or choose *Return*). The panel or a gamepad works too: directions = arrows, button 1 = Enter, button 2 = Esc, button 3 = Space (marks items in lists with checkboxes).

### FliperOS Setup (on the USB stick)

The menu that opens when you boot from the USB stick, before installing.

- **Install to HD/SSD**: installs FliperOS on a disk, as in step 6. It asks for the video settings, the disk (which will be **completely erased**) and shows the progress.
- **Recovery Mode**: repairs a FliperOS already installed on this computer, without installing again. It looks for the installation and offers:
  - *Open a terminal in the installed system*: a command line inside the installed system, to fix something by hand;
  - *Reinstall the bootloader*: puts Limine back on the disk when the computer no longer boots FliperOS (after installing Windows on another disk, for example);
  - *Apply this session's video settings (new video card)*: changed the video card or the monitor? Boot from the USB stick, adjust the video and bring those settings into the installed system;
  - *Restore system files (keeps ROMs and settings)*: puts the original FliperOS files back, keeping your games, saves and settings.
- **Terminal**: a command line on the USB stick itself.
- **Shutdown**: power off or reboot.

### FliperOS menu (installed system)

It appears when you leave the frontend (Esc). The title shows the cabinet's name, its IP address and how full the disk is, and next to FliperOS its version and the last update applied (`0.28, u100`).

- **Start frontend**: opens the default launcher (Attract-Mode Plus, for example). When you leave it, you come back to this menu.
- **RetroAchievements**: signs in to your retroachievements.org account to earn achievements in RetroArch and other emulators.
- **Setup**: all the settings, explained below.
- **Start desktop**: opens LXDE, a regular desktop with a mouse, file manager, browser (*Falkon*), torrent client (*Transmission*) and app store. It is the easiest way to organize folders and copy games (step 9). To leave: *Logout* in the desktop menu, which opens a small menu: back to the FliperOS menu, reboot, power off or cancel.
- **Exit to shell**: a full-screen command line. Type `fliperos-menu` to return to the menu.
- **Shutdown / Reboot**: *Power off* or *Reboot*, always asking first. Use it instead of switching the cabinet off at the wall. The cabinet's power button does the same without asking, and with a game open it only closes the game.

### Setup

The items come in the order of setting up a cabinet: picture, sound, network, controls, games and the rest of the system. Under the list, a balloon says what the item under the cursor is for.

<table>
  <tr>
    <td align="center" width="33%"><img src="website/public/screenshots/gui/video.webp" width="240" alt="Setup, Video Setup menu"><br><sub><b>Video Setup</b>: monitor type, orientation, resolution and geometry</sub></td>
    <td align="center" width="33%"><img src="website/public/screenshots/gui/joysticks.webp" width="240" alt="Setup, Joysticks menu"><br><sub><b>Joysticks</b>: button mapping, layout, GunCon 2 and the other controls</sub></td>
    <td align="center" width="33%"><img src="website/public/screenshots/gui/setup-games.webp" width="240" alt="Setup, Games menu"><br><sub><b>Games</b>: frontend, emulators, folders, downloader and scraper</sub></td>
  </tr>
</table>

- **Video Setup**: how the picture comes out on the monitor. The top of the screen shows what is set now.
  - *Monitor Type*: the kind of monitor (arcade CRT 15 kHz, 25 kHz, 31 kHz, TV, LCD...). It decides which video modes are allowed;
  - *Monitor Orientation*: horizontal, or vertical (rotated clockwise or counterclockwise) for vertical games;
  - *Resolution*: the resolution of the menus and the frontend;
  - *Geometry*: a grid to center the picture and fit its size on the tube; the arrows adjust and Enter saves;
  - *Reset Geometry*: goes back to the monitor's default geometry;
  - *Multiple Monitors*: a second and a third arcade monitor, for games with 2 or 3 screens (Darius, Punch-Out!!, F355 Challenge).

    Inside: *Monitor 2* and *Monitor 3* (which video output each one uses), *Multi-Screen Games* (one screen per monitor, or everything on monitor 1), *Game Screen Order* (which monitor shows each screen) and *Identify Monitors* (turns each monitor off for 3 seconds, in order). See [Multiple monitors](https://github.com/juniorterin/fliperOS/wiki/Multiple-Monitors).

  When you leave Video Setup with something changed, it saves the boot settings and offers to reboot.
- **Audio Setup**: the sound.
  - *Default card*: which sound card the system and every emulator use;
  - *Volume*: from 0 to 100 (the keyboard's volume keys also work, anywhere);
  - *Stereo or mono*: *Mono* mixes both channels and plays the same sound on both outputs, for a cabinet with a single speaker (the default is stereo; the installer asks it too);
  - *AlsaMixer*: the full mixer, channel by channel;
  - *MAME audio latency*: from 0.0 to 50.0 (0 = default). Lower responds faster; raise it if the sound crackles in GroovyMAME;
  - *Test sound*: plays a sound to check the speakers;
  - *Menu sounds*: six sounds like a game's select screen (the cursor moving, Enter, Back, a game opening, a game closing and an alert), each with its own file and volume. FliperOS comes with a retrowave set; pick another WAV, OGG, MP3 or FLAC in the file picker, or turn them all off. The frontend uses the same six (Tab > Frontend sounds) and adds music with a now-playing bar. See [Audio and Network Setup](https://github.com/juniorterin/fliperOS/wiki/Setup-Audio-and-Network).
- **Network Setup**: the network cable works by itself; this is for Wi-Fi.
  - *Connect to a Wi-Fi network*: the list of networks with their signal; choose one and type the password;
  - *Connect to a hidden network*: for a network that doesn't appear in the list;
  - *Network status*: the connection and the IP address.
- **Joysticks**:
  - *Controllers / Arcade panel*: a menu for everything about the players' controls (step 8):
    - *Map controllers*: eight player slots, two per line, each a card with the drawing of its controller. Hold a button on a controller to give it the slot; opening a card sets its player, type (arcade panel or joypad), visual layout, button mapping (once for every emulator), *Buttons layout* (where the buttons of a game of 1 to 5 buttons go on the panel) and a live *Test controller*. Flycast and Odin follow your players too: the USB controllers are put in player order when a game opens;
    - *Keyboard encoder*: players 1 and 2 on a USB encoder that sends the MAME keys, with nothing to map;
    - *Add LPT joysticks*: old controllers on the parallel port: gamepad adapter (NES, SNES, N64, PlayStation), DB9 adapter (Atari, Amiga, Sega) or TurboGraFX interface (up to 7 joysticks);
    - *Haptic events*: the vibration of the joypads in the games;
    - *Lights*: the colour of the joypad lights.
  - *Bluetooth* (only with an adapter): pair, connect and forget Bluetooth controllers;
  - *GunCon 2 (light gun)*: calibration (shoot the top-left and bottom-right targets, then the center one to check), screen flash and how the gun reads dark parts;
  - *Wheels, pedals and analog sticks*: the limits and center of each axis.

  See [Button mapping](https://github.com/juniorterin/fliperOS/wiki/Button-mapping).
- **Games**: what puts games in the cabinet, in the order you use it.
  - *Frontend*: what opens every time the cabinet is turned on: the FliperOS frontend, Attract-Mode Plus, EmulationStation (ES-DE), Pegasus, RetroArch, the LXDE desktop or the FliperOS Setup itself. What isn't installed is installed (or downloaded) from here; ES-DE and Pegasus are built on the cabinet, which needs the network and some time. A choice the video card can't run (ES-DE without OpenGL 3, for example) gets a red X and a question before it opens.

    Choosing a frontend also puts every game folder into it, so choose it again whenever a folder gets its first games. *Add a custom frontend* adds another program by its command, and *Edit or delete a custom frontend* changes or removes it. See [Frontends](https://github.com/juniorterin/fliperOS/wiki/Frontends).
  - *Extras*: programs left out of the ISO to keep the download small, installed over the internet: Wine (needed by some Fightcade 2 emulators), Steam and Heroic (GOG games), Pixelcade, ZeDMD and game output tools.
  - *Game Packages*: *PC Games* (PC games, scripts and your own emulators, which the frontends show as systems, installed from packages or made on the cabinet; see [Custom games](https://github.com/juniorterin/fliperOS/wiki/Custom-games)), *ROMs* (ROM packages, `TITLE.fliperos-EMULATOR.zip` such as `FightingGames.fliperos-mame.zip` or `Shmups.fliperos-retroarch-fbneo.zip`: the games of one emulator or core with their BIOS and parent sets, art, NVRAM, saves, cheats and per-game settings, each file installed back in the same folder) and *Create package*, for either kind. A double-click on a package on the desktop installs it.
  - *Emulators & Games*: the emulators of the desktop menu, each marked *installed* or *not installed*. *Restore FliperOS settings* puts an emulator's settings back to the FliperOS ones (the current ones are kept in `~/config-backup`).

    Choose one that is not installed to install it: **Fightcade 2** (downloaded from its site) and **KOF Final Attack** on Ikemen GO in 4:3 at 320x240: you point to the folder of the original game (the one with `Final Attack.exe`, on a USB disk or the network) and it downloads the [4:3 patch](https://github.com/juniorterin/KOF-Final-Attack-4-3-patch) and Ikemen GO and makes a converted copy. **HBGroovyMAME**, **Odin** and the **AnyBOR** core are not in the image either: they install themselves when the first game of their folder (`hbmame`, `odin`, `openbor`) opens, or from here. The others come in the image.
  - *Folders*, in two parts:
    - *Folder shortcuts* (called *Link* before): the folders FliperOS uses (`roms`, `bios`, `media`, `nvram`, `save`, `cheats`, `splashscreen`) and the ones inside them: each emulator, each RetroArch core, each type of art. Choose one and *Point it to a folder on another disk* to use another folder in its place, for when the ROMs or the art are on external storage (a USB disk, a second drive): `~/roms/mame` becomes a shortcut to it and the folder used until then is kept as `~/roms/old-mame`. Each folder can point to a different place. *Remove the shortcut* brings the previous one back.
    - *External storage*: a whole disk. *FliperOS folders* makes the folder structure on a second disk and can use it for everything, or format the disk (ext4 or exFAT). *Batocera filesystem* uses a disk that already keeps its games in Batocera's folders (`batocera/roms/snes`, `megadrive`...): each console becomes a system, with the core you choose for it. Plug such a disk in and the frontend asks once whether to use it. More in [External storage](docs/wiki/External-storage.md).
  - *Downloader*:
    - *ROM/CHD MAME torrent*: you paste the magnet link of a romset (and one of CHDs) and it downloads, through Transmission, only the games the ROM Cleaner filter chooses, straight into the emulator's folder. The MAME version of the romset must match the emulator;
    - *Free games (open-source homebrew)*: downloads free homebrew games to the RetroArch folders, so the frontend has something to show.
  - *Cleaner*: for those who have a full romset.
    - *MAME ROM Cleaner*: you say where the romset is (a folder, USB disk or network share) and which emulator it is for (GroovyMAME, Flycast, Model 2, Model 3, MAME 2010...).

      It keeps only the games that work and suit your cabinet (horizontal or vertical, players, buttons and controls you have, categories, with or without clones, bootlegs, prototypes and adult games), shows how many and how much space, and copies or moves them to the right folder. *See the list* shows the games, *Change the parameters* changes the filter;
    - *MAME CHD Cleaner*: brings the CHDs (the disk images some games need) of only the games that stayed.

    See [ROMs, BIOS and artwork](https://github.com/juniorterin/fliperOS/wiki/ROMs).
  - *Scraper*: downloads screenshots, covers, logos, videos and descriptions for the games found in `roms`. You choose the systems (or all of them), the provider (*ScreenScraper*, *TheGamesDB*, *ArcadeDB*, *progetto-SNAPS*, *MobyGames*, *IGDB* or *OpenRetro*, with the login saved for the ones that ask) and the kinds of media.

    *Art packs by torrent* brings logos and videos only for the ROMs you have. An interrupted scrape can be resumed later. Needs internet. See [Scraper](https://github.com/juniorterin/fliperOS/wiki/Scraper).
  - *AttractPlus ROM List*: makes the Attract-Mode Plus game lists of the arcade folders with each game's real name, year and manufacturer (*Street Fighter II* instead of `sf2`), clones included. Works offline. Mark the folders and confirm.
- **System**: the rest.
  - *Latency*: shows the CPU, memory, video card and analog output of this computer.
    - *Standard (any hardware)*: the default, works on any machine;
    - *Low latency (modern CPUs)*: less delay between the button and the picture, for recent CPUs. If the computer is below the recommendation, it says what is missing;
    - *Check this computer*: compares this machine with the recommendation;
    - *Recommended hardware*: the list of ideal parts. See [Latency](https://github.com/juniorterin/fliperOS/wiki/Latency).
  - *Services*: SSH, the network share, `fliperos.local`, the Wi-Fi radio, waiting for the network and the web panel, each one at boot, after boot or off.
  - *Quirks (USB device fixes)*: fixes for USB devices that arrive wrong (a dual encoder showing up as a single player, a controller that freezes). *Add a quirk* asks for a name and a code; *USB devices connected now* shows the codes of what is plugged in; choosing a quirk in the list deletes it. Applies after a reboot. See [Controls](https://github.com/juniorterin/fliperOS/wiki/Controls).
  - *Password*: the password of the `fliperos` user (login, SSH and the network share).
  - *System Update*: downloads and installs the updates of every Ubuntu package. The FliperOS updates themselves are offered at boot (step 7).
  - *What's new*: the updates installed on this machine and the changelog of each version.
  - *Debug mode (on/off)*: off (the default), the boot shows only the splash and the messages of frontends and emulators are saved in `/opt/fliperos/logs`. On, every text appears on screen: the boot menu, the system messages and the emulator errors. Turn it on when a game doesn't open, to see why. Emulators follow it right away; the boot, after a reboot.
  - *Lab mode (on/off)*: remote help. A temporary internet address to the web panel, with a terminal, for someone far away to look at a problem; it ends after 4 hours, at power off, or here.
  - *Splash screen*: the picture shown while the cabinet boots. Choose a theme to see a 10-second *Preview* or to *Use at boot*. Themes are folders in `~/splashscreen` (the `splashscreen` share on the network); more on [Gnome-look](https://www.gnome-look.org/browse?cat=108&ord=latest).

## Build and tests

Always in Docker ([`CLAUDE.md`](CLAUDE.md) explains why).

```powershell
docker build -f Dockerfile.fliperos -t fliperos-builder .
docker run --rm --privileged --mount "type=bind,source=$PWD/output,target=/output" fliperos-builder bash /build/fliperos-mkiso.sh --output /output/fliperos-0.33.iso

docker build -t fliperos-tests -f tests/Dockerfile tests
docker run --rm -v "${PWD}:/w" -w /w fliperos-tests python3 tests/test_setup.py
docker run --rm -v "${PWD}:/w" -w /w fliperos-tests python3 tests/test_build.py
```

## Documentation

**Using it:** [Video cards](https://github.com/juniorterin/fliperOS/wiki/Video-cards) · [Monitors](https://github.com/juniorterin/fliperOS/wiki/Monitors) · [Install](https://github.com/juniorterin/fliperOS/wiki/Install) · [Black screen](https://github.com/juniorterin/fliperOS/wiki/Black-screen) · [Installed system](https://github.com/juniorterin/fliperOS/wiki/Installed-system) · [Frontends](https://github.com/juniorterin/fliperOS/wiki/Frontends) · [ROMs, BIOS and artwork](https://github.com/juniorterin/fliperOS/wiki/ROMs) · [Emulators](https://github.com/juniorterin/fliperOS/wiki/Emulators) · [Controls](https://github.com/juniorterin/fliperOS/wiki/Controls) · [LED displays](https://github.com/juniorterin/fliperOS/wiki/LED-displays) · [Multiple monitors](https://github.com/juniorterin/fliperOS/wiki/Multiple-Monitors) · [DIY hardware](https://github.com/juniorterin/fliperOS/wiki/DIY-hardware) · [Latency](https://github.com/juniorterin/fliperOS/wiki/Latency) · [Web panel](https://github.com/juniorterin/fliperOS/wiki/Web-panel) · [Linked cabinets](https://github.com/juniorterin/fliperOS/wiki/Linked-cabinets)

**Hacking on it:** [Development](https://github.com/juniorterin/fliperOS/wiki/Development) · [15 kHz kernel](https://github.com/juniorterin/fliperOS/wiki/Kernel-15-kHz) · [Build and tests](https://github.com/juniorterin/fliperOS/wiki/Build-and-tests) · [Architecture](https://github.com/juniorterin/fliperOS/wiki/Architecture) · [Sources](https://github.com/juniorterin/fliperOS/wiki/Sources) · [References](https://github.com/juniorterin/fliperOS/wiki/References)

Each of these pages opens with a table of its subpages (the Setup screen by screen, the web panel by area, each frontend, the Pixelcade and the ZeDMD…), and the wiki's sidebar lists them all. The pages live in [`docs/wiki`](docs/wiki) and go to the wiki with `bash tools/wiki-publish.sh`. [`fliperos-doc.html`](fliperos-doc.html) is all of it in one file (`tools/render-docs.py`).

## Contributors

People who helped FliperOS with code, tests on their own hardware or ideas:

<table>
  <tr>
    <td align="center"><a href="https://github.com/ultimatevga-dot"><img src="https://github.com/ultimatevga-dot.png?size=128" width="64" alt=""><br><sub>ultimatevga-dot</sub></a></td>
    <td align="center"><a href="https://github.com/theblackk62"><img src="https://github.com/theblackk62.png?size=128" width="64" alt=""><br><sub>theblackk62</sub></a></td>
    <td align="center"><a href="https://github.com/neo-tokio"><img src="https://github.com/neo-tokio.png?size=128" width="64" alt=""><br><sub>neo-tokio</sub></a></td>
    <td align="center"><a href="https://github.com/vkiss"><img src="https://github.com/vkiss.png?size=128" width="64" alt=""><br><sub>vkiss</sub></a></td>
  </tr>
</table>

## Credits

The songs that play in the [FliperOS frontend](https://github.com/juniorterin/fliperOS/wiki/FliperOS-frontend#sounds-and-music), from [Pixabay](https://pixabay.com/) under the [Pixabay Content License](https://pixabay.com/service/license-summary/):

- **Retrowave**, by BurtySounds: [pixabay.com/music/synthwave-retrowave-181955](https://pixabay.com/music/synthwave-retrowave-181955/)
- **Information Flow (Liquid Jungle Breakbeat Drum And Bass)**, by Musinova: [pixabay.com/music/drum-n-bass-information-flow-…-358432](https://pixabay.com/music/drum-n-bass-information-flow-liquid-jungle-breakbeat-drum-and-bass-358432/)
- **Looking For A Way Back - 1970s Glam Rock**, by kaazoom: [pixabay.com/music/rock-looking-for-a-way-back-…-355935](https://pixabay.com/music/rock-looking-for-a-way-back-1970s-glam-rock-355935/)

The songs come with FliperOS, distributed with the authors' authorization, and are copied to `~/media/fliperos-sounds/music` the first time (a song you delete does not come back). The menu and frontend sounds that FliperOS comes with are made by [`tools/make-default-sounds.py`](tools/make-default-sounds.py).

<p align="center">
  <img src="website/public/fliperos-logo.png" width="101" alt="FliperOS logo: a pixel-art arcade cabinet in a small isometric room">
  <br><sub>Free, with no account: the code and every ISO are on GitHub.</sub>
</p>
