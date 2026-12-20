What an installed FliperOS does from power on: the boot, the first boot, the FliperOS menu and the Setup. Each part of the Setup has a page of its own.

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/website/public/screenshots/gui/main.webp" width="480" alt="The FliperOS menu of an installed cabinet">

| Page | What it covers |
| --- | --- |
| [Video Setup](Setup-Video.md) | Monitor type, orientation, resolution, geometry, extra monitors, the video driver, card firmware |
| [Audio and Network Setup](Setup-Audio-and-Network.md) | Sound card, volume, MAME audio latency, menu sounds, Wi-Fi, the internet check |
| [Games Setup](Setup-Games.md) | Frontend, Emulators & Games, Extras, Folders and the other game items |
| [System Setup](Setup-System.md) | Latency, services, USB quirks, password, cabinet name, debug mode, splash screen |
| [On-screen menu](On-screen-menu.md) | The menu over a running game: settings, profiles, geometry, colour, quitting |
| [Interlaced, colour and scanlines](Picture-filters.md) | 640x240 or interlaced per program, the flicker filter, colour calibration, scanlines |
| [Updates and versions](Updates-and-versions.md) | FliperOS updates without a new ISO, going back to an earlier one, What's new |
| [RetroAchievements](RetroAchievements.md) | The account, hardcore mode, the bar over the game, the badge in the frontend |
| [Cloud backup](Cloud-backup.md) | High scores, saves and settings in Google Drive, Dropbox, WebDAV, SFTP or MEGA |
| [Power and volume buttons](Power-and-volume-buttons.md) | What the power button does on each screen, the volume keys, shutting down |
| [Desktop and theme](Desktop.md) | LXDE, the programs in the menu, the controller as a mouse, the Dracula theme |
| [Remote access](Remote-access.md) | SSH and SFTP, the network share, AI assistants, lab mode |

## From power on to the game list

The cabinet boots without text: from Limine straight to the splash screen, which stays until the frontend or the menu opens. There is no login to type.

Then it opens the **default launcher**: the FliperOS frontend, unless you chose another in **Setup > Frontend** ([Games Setup](Setup-Games.md#frontend)). When the launcher closes, the **FliperOS menu** opens.

The menu is a loop. **Start frontend** and **Start desktop** open the launcher or the desktop, and when it closes you are back in the menu.

If the X server fails to start, its errors stay on screen until Enter. A copy goes to `/opt/fliperos/logs/Xorg-failed.log`.

## First boot

The first boot opens the **Setup wizard**: the whole cabinet set up one step at a time, on the tube, with the list of steps on the left (on a vertical monitor, a strip of icons on top) and the card of the step on the right. The card shows what is set now, a line about the step and the buttons:

- **Set up** opens the screens the Setup already has for it.
- **Keep** goes on with what is set now; **Skip** goes on without setting anything. After setting it up, **Next** comes first.
- **Back** (or Esc) goes to the step before.

Only **Controls** can't be skipped: player 1 needs a controller (or the keyboard encoder). The welcome card has **Only controls**, which skips everything else. What opens at power on is the FliperOS frontend, with nothing to choose.

| Step | What it sets | Shows up |
| --- | --- | --- |
| **Internet** | Wi-Fi | Without internet on the cable and with a Wi-Fi adapter |
| **Controls** | Button mapping, Bluetooth pairing, keyboard encoder ([Controls](Button-mapping.md)) | Always |
| **Region** | Time zone and keyboard layout | Always |
| **Picture** | Monitor type, orientation, geometry (on a tube) | Always |
| **Sound** | Card, volume, stereo or mono | Always |
| **Name** | The cabinet name other cabinets see | Always |
| **Password** | The `fliperos` password: the default one is public | Always |
| **Game disk** | Another disk, a Batocera disk, a network folder ([External storage](External-storage.md)) | Always |
| **Emulators** | The emulators that are not in the image | Always |
| **Extras** | Wine, Steam, LED marquees and the others | Always |
| **Frontend** | The frontend engine and its theme | Always |
| **Trophies** | RetroAchievements sign in | With internet |
| **Marquee** | How games show on the LED marquee | With ZeDMD or Pixelcade installed or marked |
| **Latency** | Standard or low latency | Always |
| **Services** | SSH, network share, web panel | Always |
| **Cloud** | [Cloud backup](Cloud-backup.md) | With internet |

The count ("5 of 14") is only of the steps this cabinet gets. The **updates** published after the ISO go in as soon as there is internet, before the next step: the wizard reopens in the new version, on the same step (an update that needs a restart restarts, and the wizard goes on after it).

Nothing is downloaded in the middle: the emulators and extras marked go in a queue, downloaded at the end together with the web panel's live screen, without questions. One that fails doesn't stop the others. The last card, **Ready**, shows the web panel's address, how many steps were skipped and what didn't install (**Try again**), and restarts once when a setting needs it (the picture, the latency).

If the cabinet turns off in the middle, the wizard goes on from the first step without an answer. **Setup > System > Setup wizard** opens it again later, from the start.

## The FliperOS menu

The title shows the cabinet's name and IP address, the network use and how full the disk is. Next to the name of FliperOS comes its version and, after a comma, the number of the last update applied: `0.28, u100` is version 0.28 with updates up to the 100th ([Updates and versions](Updates-and-versions.md)). Without an update applied, only the version shows.

| Item | What it does |
| --- | --- |
| **Start frontend** | Opens the game list. With a game set to open at boot, it reads **Start** and the game's name |
| **Start desktop** | The LXDE desktop, for a mouse and a keyboard ([Desktop and theme](Desktop.md)) |
| **RetroAchievements** | Sign in to earn achievements in RetroArch and other emulators ([RetroAchievements](RetroAchievements.md)) |
| **Setup** | Everything below |
| **Exit to shell** | The command line. Type `fliperos-menu` to come back |
| **Shutdown / Reboot** | Power off or restart |

The first time after an update or a new version, the menu opens on a **What's new** screen ([Updates and versions](Updates-and-versions.md#whats-new)).

## The Setup menu

The items come in the order you set up a cabinet. A balloon under the list says what the item under the cursor is for.

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/website/public/screenshots/gui/setup.webp" width="480" alt="The Setup menu">

- **Video Setup**: [Video Setup](Setup-Video.md)
  - Monitor Type, Monitor Orientation, Resolution, Geometry, Reset Geometry
  - Multiple Monitors ([Multiple monitors](Multiple-Monitors.md))
  - Interlaced hacks, Colour calibration, Scanlines ([Interlaced, colour and scanlines](Picture-filters.md))
  - Test the video outputs, Video driver, Low resolutions, Card firmware
- **Audio Setup**: [Audio and Network Setup](Setup-Audio-and-Network.md#audio-setup)
- **Network Setup**: [Audio and Network Setup](Setup-Audio-and-Network.md#network-setup)
- **Games**: [Games Setup](Setup-Games.md)
  - Emulators & Games, Extras ([Games Setup](Setup-Games.md))
  - Custom games ([Custom games](Custom-games.md))
  - Folders: Folder shortcuts and External storage (a second disk, a Batocera filesystem, formatting) ([External storage](External-storage.md))
  - Downloader and Download BIOS ([ROMs, BIOS and artwork](ROMs.md))
  - Cleaner, Scraper, AttractPlus ROM List ([ROMs, BIOS and artwork](ROMs.md), [Scraper](Scraper.md))
- **Frontend**: what starts when the computer turns on, and the themes ([Games Setup](Setup-Games.md#frontend))
- **Joysticks**: [Controls](Controls.md)
  - Button mapping, Bluetooth, Buttons layout, GunCon 2, Calibrate wheel, Controller light, LPT joysticks
- **System**: [System Setup](Setup-System.md)
  - Latency ([Latency](Latency.md)), Services, Quirks, Password, Cabinet name
  - System Update, FliperOS version, What's new ([Updates and versions](Updates-and-versions.md))
  - Debug mode, Lab mode ([Remote access](Remote-access.md#lab-mode)), Cartridge reader, Splash screen
- **Cloud backup**: [Cloud backup](Cloud-backup.md)

### Graphical and text menus

On the cabinet the menus are **graphical**: a carousel of tiles with icons, drawn for the tube. The same screens also exist as a **text menu** (Bash with [Gum](https://github.com/charmbracelet/gum), in the Dracula theme), which is what you get:

- over SSH, with `sudo fliperos-setup` or `fliperos-menu` typed in the session;
- on the installation media before the output test;
- when the graphical menu can't open, or crashes. The Setup carries on in text, with the keyboard and the controller working.

`ui=text` in `/etc/fliperos/fliperos.conf` keeps the text menu on the cabinet too, and `ui=gui` forces the graphical one.

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/website/public/screenshots/anim/setup-carousel.webp" width="480" alt="The graphical Setup">

Every text field of the graphical menu has an **on-screen keyboard** for the controller: the arrows pick a key, button 1 types it, SHIFT gives capitals and symbols, and SHOW shows a password.

### Controller in the menus

With a menu on screen, the controller acts as the keyboard:

| Controller | Key |
| --- | --- |
| D-pad, hat or analog stick | Arrows (they repeat while held) |
| Button 1, A or Start | Enter |
| Button 2, B or Select | Esc |
| Button 3, X or Y | Space (toggles a mark in a checklist) |
| L / R | Page Up / Page Down |

It works with arcade encoders, gamepads and USB joysticks. Light guns are left out, because aiming would move through the menu.

## On-screen menu

Holding **Start and Down** for a second over a game opens a menu with its settings and Quit. It has its own page: [On-screen menu](On-screen-menu.md).

## Web panel

The cabinet in a browser on the same network, a phone too: **http://fliperos.local**. It has its own page: [Web panel](Web-panel.md).

## How it works

- tty1 logs in by itself and follows the flow of GroovyArcade's `.bash_profile`: `config/fliperos-tty1`, called by `~/.zprofile`, opens the launcher and then the menu. The user's shell is zsh with Oh My Zsh; `~/.bash_profile` calls the same flow for whoever goes back to bash.
- The menu runs as root inside `sudo`'s pseudo-terminal. **Start frontend** and **Start desktop** make the Setup exit, and `fliperos-tty1` opens the launcher on tty1 itself, as at boot: X opened from the Setup couldn't switch VT.
- The quiet boot: the Limine menu is hidden (`quiet: yes`; a key during its 3 seconds shows it, with the diagnostics entry), the kernel line has `quiet loglevel=3 rd.udev.log_level=3 udev.log_level=3 vt.global_cursor_default=0`, the automatic login writes nothing (`agetty --skip-login --noissue`, `~/.hushlogin`), and `kernel.printk = 3 4 1 3` in `/etc/sysctl.d/99-fliperos-console.conf` keeps kernel messages off the screen after boot.
- `fliperos-tty1` takes the splash down right before the launcher, the menu, the first boot or the update notice. Ubuntu's `plymouth-quit` only takes it down after 90 seconds, as a safety net.
- The graphical menu is `fliperos-setup/gui/fliperos-gui` (pygame) in `--serve` mode. The Setup's screens send each screen to it instead of calling Gum, so both menus share the same code (`lib/ui.sh`). It draws a 320x240 screen stretched to 640x240, in KMS on the console, or in a window from the desktop's *FliperOS Setup* shortcut. Choosing an item or going back plays a 0.3 s zoom between the two screens (`gui/navfx.py`), 60 frames a second by the clock, over the live background. Every pygame program of the Setup and the frontend asks SDL for vsync before opening the video (`theme.request_vsync()`, which sets `SDL_RENDER_VSYNC=1`): without it SDL's KMS driver flips the picture in the middle of the scan and the screen tears.
- The controller-as-keyboard is the `fliperos-padkeys` service (Python, the kernel's `uinput`). It only translates while `/run/fliperos/padkeys` exists, which the Setup creates when it opens and deletes when it exits, so frontends, emulators and the desktop read the controller by themselves.
- The first boot is `screens/first-boot.sh`, with the steps and the queue in `lib/wizard.sh`. `/etc/fliperos/firstboot` marks it as pending (empty: not started) and keeps its state: `step.ID=done|skipped`, `queue=`, `failed=`, `reboot=1`. It is removed at the end.

See also: [Install](Install.md), [Architecture](Architecture.md).
