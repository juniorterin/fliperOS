# Icons

The official icon of each program in Setup > Games > Extras, taken from its
own repository or website and scaled down to 64 px. The Setup's graphical
interface shows `VALUE.png` for the menu item of that value (`theme.py`).
QMamehook has no icon of its own and keeps its initial.

| File | Source |
| --- | --- |
| `wine.png` | Wine, `dlls/user32/resources/oic_winlogo.ico` (256 px frame) |
| `portproton.png` | PortProton, `data_from_portwine/img/w.png` of github.com/Castro-Fidel/PortWINE |
| `steam.png` | Steam, `store.steampowered.com/favicon.ico` (256 px frame) |
| `heroic.png` | Heroic Games Launcher, `public/icon.png` |
| `pixelcade.png` | Pixelcade, `pixelcade.org/favicon.ico` |
| `zedmd.png` | ZeDMD, `docs/images/ZeDMD_logo_pixelated.png` |
| `doflinx.png` | DOFLinx, the avatar of its GitHub organization |
| `hotr.png` | Hook Of The Reaper, `hotr.6bolt.com/hotrIcon32.ico` |
| `ledspicer.png` | LEDSpicer, the logo of its README |
| `neogeolauncher.png`, `neogeo-launcher.png` | Neo Geo Launcher, `packaging/neogeo-launcher.png` of github.com/vornoff/neogeo-launcher (MIT); the frontend item and the Emulators & Games item |
| `cps2recomp.png` | CPS-2 Recomp, `icon.png` of the github.com/tmcleroy/cps2recomp release (GPL-3.0), 64x64; the frontend item and the Emulators & Games item |
| `copperline.png` | Copperline, the icon inside the github.com/LinuxJedi/Copperline AppImage (GPL-3.0), 64x64; the Emulators & Games item |
| `amiberry.png` | Amiberry, the 64x64 icon inside the github.com/BlitterStudio/amiberry AppImage (GPL-3.0); the Emulators & Games item |
| `ppsspp.png` | PPSSPP, the icon inside the github.com/hrydgard/ppsspp AppImage (GPL-2.0), scaled to 64x64; the Emulators & Games item |
| `fbneo.png` | FinalBurn Neo, `src/burner/resource/fba.ico` of github.com/finalburnneo/FBNeo (128 px frame), 64x64; the frontend system badge, and the Emulators & Games item (`fbneo-ggpo`, an alias in `theme.py`) |
| `amigavision.png` | AmigaVision, `build/windows/assets/AmigaVision.ico` of github.com/amigavision/AmigaVision, 64x64; the AmigaVision item |
| `batocera.png` | Batocera, the avatar of its GitHub organization (github.com/batocera-linux), the joystick on the gradient triangle; the item and the card of the Batocera filesystem (Setup > Games > Folders > External storage) |

The emulators and frontends use the icons of the website
(`website/public/icons`, which lists their sources), scaled down the same
way: `attractplus`, `emulationstation`, `pegasus`, `retroarch`, `groovymame`
(also MAME 2010), `fightcade`, `flycast`, `pcsx2`, `pcsx2x6`, `dolphin`, `openbor` and
`model2`.

`metapics/` holds the Arcadeflow theme's metapics (genre, controller and
button icons), used by the FliperOS frontend's game info (`feview.py`).

`pad/` holds the controller drawings of the joypad mapper (Setup > Joysticks >
Button mapping > Joypad, `widgets.PadCapture`): the button, d-pad, stick and
trigger icons of Batocera's EmulationStation (`resources/help/*.svg` of
github.com/batocera-linux/batocera-emulationstation), the same ones its own
"configure a controller" screen shows. Each `.svg` is the original file and
the `.png` next to it is that file rendered at 64 px. They are under the
EmulationStation licence (MIT):

    Copyright (c) 2014 Alec Lofquist

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in
    all copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
    THE SOFTWARE.
