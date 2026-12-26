PC games for Windows on the cabinet: through Wine, PortProton, Steam or Heroic (GOG, Epic, Amazon). None of them is in the image: they come from **Setup > Games > Extras** ([Games Setup](Setup-Games.md#extras)), or by themselves with the first Windows game you add.

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/website/public/screenshots/gui/extras.webp" width="480" alt="Setup > Games > Extras">

| Way | For | Opens |
| --- | --- | --- |
| **Custom games** with PortProton, Wine or Wine Staging | A Windows game you have as a folder or a package | On the tube, from the frontends, in its own video mode ([Custom games](Custom-games.md), [Windows settings](#windows-settings)) |
| **Wine**, **Wine Staging** | Fightcade 2's emulators, Hook Of The Reaper, custom games by command | On the tube |
| **Steam** | Your Steam library | Inside the LXDE desktop |
| **Heroic** | GOG, Epic and Amazon | Inside the LXDE desktop |

## Wine and Wine Staging

**Wine** is Ubuntu's (9.0 on noble), the stable one, and what Fightcade installs by itself. **Wine Staging** is the newest Wine from WineHQ: it has patches that aren't in Wine yet, so more Windows games run, and some run better. It is the development line, a new version every two weeks, so a game can also break with it.

Wine Staging takes the place of Ubuntu's Wine, so Fightcade, Hook Of The Reaper and the custom games use it without any change. A Wine prefix opened by a newer Wine is upgraded once and doesn't go back to the older one. Not yet tested on a cabinet.

**On the tube:** installing Wine also builds FliperOS's picture layers for 32 bits, so Windows games get the flicker filter and the [on-screen menu](On-screen-menu.md), and DXVK (Vulkan) games too ([Interlaced, colour and scanlines](Picture-filters.md#the-filter)).

## Windows settings

Advanced settings for every Windows game, the same for PortProton, Wine and Wine Staging. They come in two levels:

- **General** (every Windows game): web panel **Packages > PC > Settings**, or on the cabinet **Setup > Games > Custom games > Windows settings**. They are saved in `/etc/fliperos/fliperos.conf`.
- **One game**: the game's **Advanced settings** area in the web panel (Create package, Import, Edit), **Windows settings** in the game's menu on the cabinet, or the question *Change the advanced settings?* before a Windows package is made. They are saved in the game's `.cfg` and travel in its package.

A game's setting wins over the general one; a game setting left empty (*Default*) follows the general one, and an empty general one leaves it to FliperOS (the *Automatic* of each setting). Only what is set is passed on: with nothing set, the game opens exactly as before.

### All settings

| Key | Name | Values | Default |
|---|---|---|---|
| `wine_renderer` | Renderer | `auto` (by the video card), `vulkan` (DXVK and VKD3D-Proton), `opengl` (WineD3D) | `auto` |
| `wine_version` | Wine version (PortProton only) | a Wine build in `~/PortProton/data/dist`, such as `PROTON_LG` or `WINE_LG` (letters, digits and `_ . + -`, up to 80) | the one in the game's `.ppdb`, or PortProton's |
| `wine_sync` | Synchronization | `auto`, `fsync`, `esync`, `off` | `auto` |
| `wine_fps` | FPS limit (DXVK and VKD3D) | `0` (no limit) or 10 to 360; the lists offer 30, 50, 60 and 120 and *Other*. Sets `DXVK_FRAME_RATE`, `VKD3D_FRAME_RATE` and `dxgi.maxFrameRate` + `d3d9.maxFrameRate` in `DXVK_CONFIG` (PortProton's DXVK 2.6 ignores `DXVK_FRAME_RATE`) | `0` |
| `wine_vsync` | Game VSync | `auto` (the game decides), `on`, `off`. Sets `DXVK_CONFIG` (`dxgi.syncInterval`, `d3d9.presentInterval`; `off` also `dxvk.tearFree = True`), `vblank_mode` (Mesa) and `__GL_SYNC_TO_VBLANK` (NVIDIA). `off` caps the frames at the screen mode's Hz unless `wine_fps` says another number. For games stuck at 30-35 fps: the game's vsync and the compositor's (the flicker filter on PortProton games) add up | `auto` |
| `wine_winver` | Windows version | `auto`, `11`, `10`, `7`, `xp` | `auto` |
| `wine_laa` | Large Address Aware | `auto`, `on`, `off` | `auto` |
| `wine_desktop` | Wine virtual desktop | `off`, `on` | `off` |
| `wine_dlls` | DLL overrides | `DLL[,DLL]=MODE` separated by `;`; MODE is `n` (native, the game's), `b` (builtin, Wine's), `n,b`, `b,n` or `d` (disabled). Example: `d3d9=n,b;xinput1_3=b` | none |
| `wine_args` | Arguments after the `.exe` | text, split like a shell command line (quotes `'...'` group words). Example: `-windowed -nosound` | none |
| `wine_env` | Parameters | `NAME=value` separated by `;` (in the web panel, one per line, under the lines the options above set). A `;` only splits before a `NAME=`, so `DXVK_CONFIG=dxgi.maxFrameLatency = 1; dxgi.maxFrameRate = 60` stays one variable. PortProton, Wine, DXVK and VKD3D names (`PW_*`, `WINE*`, `DXVK_*`, `VKD3D_*`, `PROTON_*`) and video driver ones (`vblank_mode`, `mesa_glthread`, `MESA_*`, `__GL_*`, `RADV_*`, `AMD_VULKAN_*`, `DRI_PRIME`). They go on top of the options; a `DXVK_CONFIG` here adds to the one *Game VSync* sets. Example: `DXVK_HUD=fps;PROTON_USE_WINED3D=0` | none |

What each one does:

- **Renderer**: Vulkan runs Direct3D 9 to 12 through DXVK and VKD3D-Proton, usually faster; OpenGL uses Wine's own WineD3D, for old cards without Vulkan and for games that draw wrong with DXVK. *Automatic* takes Vulkan only where the driver has it (see [Custom games](Custom-games.md#windows-games-portproton)).
- **Wine version**: which of PortProton's Wine builds runs the game. Proton LG is PortProton's default; try Wine LG or another when a game doesn't open. The list shows the builds already downloaded. Wine and Wine Staging have only one version, so the setting is not shown for them.
- **Synchronization**: how Wine waits between the game's threads. Fsync and Esync are faster; *Off* is for a game that freezes or crashes with them.
- **FPS limit**: caps the frames of a Direct3D game through DXVK and VKD3D (it does nothing with OpenGL). For a game that runs too fast or tears; `60` matches the tube.
- **Windows version**: the Windows the game sees. Old games that refuse a new Windows want `xp` or `7`. In Wine and Wine Staging it is set only for that `.exe` (like winecfg's *Applications* tab), and `xp` becomes the 64-bit XP in a 64-bit prefix.
- **Large Address Aware**: lets a 32-bit game use 4 GB instead of 2 GB; for old games that run out of memory or crash with mods or big textures.
- **Wine virtual desktop**: the game opens inside a Wine window the size of the game's screen instead of changing the video mode itself. For a game that crashes or shows black when it switches resolution, or that leaves the screen wrong after it closes.
- **DLL overrides**: which copy of a Windows DLL loads. A mod or a fix that comes as a DLL next to the `.exe` (`d3d9.dll`, `dinput8.dll`...) needs `n,b`. These come before FliperOS's own (the renderer's and the [mod loaders'](Custom-games.md#windows-games-portproton)); a DLL you list is not changed by FliperOS.
- **Arguments**: what the game gets after the `.exe`, like the target of a Windows shortcut.
- **Extra variables**: anything else PortProton, Wine, DXVK or VKD3D reads. The variables the settings above already set (such as `WINEDLLOVERRIDES`, `PW_WINE_USE`, `DXVK_FRAME_RATE`, `PW_WINDOWS_VER`, `LAUNCH_PARAMETERS`) are refused here: use their own setting.

No value may have `"`, `$`, `` ` ``, `\` or `|`, nor be over 400 characters; a setting that doesn't fit is shown with the reason and not saved.

### Game screen

Every custom game (Windows or Linux) also has **Game screen**, next to the video mode: the screen the game sees, while the tube stays in the video mode. It is for games that only open at one size: *the mode's own*, `640x480`, `800x600`, `1024x768`, `1280x720`, `1280x960`, `1920x1080` or another `WIDTHxHEIGHT`. The bigger screen is scaled down into the mode. In the `.cfg` it is the end of `mode=`: `mode=640x240@60/800x600` is 240p on the tube with an 800x600 screen for the game. A game that only runs at 1080p takes `1920x1080`; turn on **16:9 crop** too and the tube shows the middle of the 1080p picture in 4:3, nothing squeezed (without the crop the whole 16:9 picture is squeezed into the tube). The old **240p hack** is 240p with the 640x480 screen; packages made with `mode=240p-hack` still work.

### In the on-screen menu

During a Windows game (PortProton, Wine or Wine Staging), the [on-screen menu](On-screen-menu.md) has **Windows settings**: the renderer, the Wine version (PortProton), synchronization, FPS limit, Windows version, Large Address Aware, virtual desktop and Game screen, each with *Default (the general value)*. A change goes to the game's `.cfg` at once. The text settings (DLLs, arguments, variables) are only in the web panel and the Setup.

The settings take effect when the game opens, so the page ends with **Restart game**: it closes the game and opens it again, in its video mode and with the new settings, without going back to the frontend.

### What each runner gets

| Setting | PortProton | Wine and Wine Staging |
|---|---|---|
| Renderer | `PW_VULKAN_USE` (0 OpenGL, 2 DXVK and VKD3D) | the DXVK and VKD3D DLL overrides |
| Wine version | `PW_WINE_USE` | — |
| Synchronization | `PW_USE_FSYNC`, `PW_USE_ESYNC` (and `PW_USE_NTSYNC=0` with *Off*) | `WINEFSYNC`, `WINEESYNC` |
| FPS limit | `DXVK_FRAME_RATE`, `VKD3D_FRAME_RATE` | the same |
| Windows version | `PW_WINDOWS_VER` (`11`, `10`, `7`, `XP`) | `Version` in `HKCU\Software\Wine\AppDefaults\<game>.exe` |
| Large Address Aware | `WINE_LARGE_ADDRESS_AWARE` | the same |
| Virtual desktop | `PW_VIRTUAL_DESKTOP=1` | `explorer /desktop=FliperOS,WIDTHxHEIGHT` before the `.exe` |
| DLL overrides | `WINEDLLOVERRIDES` | the same |
| Arguments | `LAUNCH_PARAMETERS` | after the `.exe` |
| Extra variables | `export NAME="value"` | the environment |

With PortProton they go into a block at the end of the game's `<game>.exe.ppdb`, between `# FliperOS: Windows settings (made at each start)` and `# FliperOS: end`, made again each time the game opens (and removed when there is nothing to set). That block never goes into a package and is not read back as the package's own settings. The registry key of the Windows version carries a `FliperosWinver` mark, so *Automatic* removes only what FliperOS wrote.

From the command line: `fliperos-customgame wine-options` (all settings, the general ones and PortProton's builds, as JSON, or `--lines`), `fliperos-customgame wine-set --global KEY=value...` or `--cfg GAME.cfg KEY=value...` (an empty value removes the key), `fliperos-customgame wine-check "KEY=value|..."` and `fliperos-customgame restart`.

## Steam and GOG

- **Steam:** Ubuntu's `steam-installer`; on first launch Valve downloads the client (hundreds of MB).
- **GOG:** there is no official Linux client, so the Setup installs the **Heroic Games Launcher** (GOG, Epic and Amazon, the same as on the Steam Deck), which runs Windows games with the Wine/Proton it downloads itself.

Both open **inside the desktop**, from its **Games** menu. Their screens were made for larger monitors: on a 15 kHz tube at 640x480 they are cramped; on a 31 kHz monitor or an LCD they are much better.

## How it works

- Wine Staging is `winehq-staging` from WineHQ's repository, with its key pinned in `config/winehq-archive.asc`. Its package replaces `wine` and provides `/usr/bin/wine`; with it installed, choosing Wine or Hook Of The Reaper in the Extras doesn't bring Ubuntu's Wine back. The apt fix of [Updates and versions](Updates-and-versions.md#system-update-ubuntu-packages) keeps a hand-added WineHQ source from blocking the updates.
- The 32-bit layers are `/usr/local/lib/fliperos/i386/libfliperos-deflicker.so` and `libfliperos-vkfps.so` (built with `gcc-multilib` and `libdrm-dev:i386`); `fliperos-x11-client` loads them for a `wine` or `.exe` command, or a custom game marked `--wine`. Fightcade's prefix is `~/.local/share/fliperos/wine-fightcade`.
- PortProton is `config/fliperos-portproton` (`check`, `install`, `versions`, `edit-db`, `run`).
- Heroic is its official `.deb`, with a pinned hash. Neither Steam nor Heroic is in the image, which would grow by over 500 MB.

See also: [Custom games](Custom-games.md), [Fightcade 2](Fightcade-2.md), [Emulators](Emulators.md).
