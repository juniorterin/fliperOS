# Cena 6: o Video Setup numa NVIDIA (GTX 980 Ti com nouveau), para o EP27: o
# gabinete .241 tem uma AMD. As telas e os textos sao os do Setup de verdade:
# o menu do screens/video-setup.sh com o Video driver e o Low resolutions (os
# itens que so aparecem numa NVIDIA, lib/system.sh), o screen_nvidia_driver e
# o "Compare the two" (screens/amd-driver.sh), e o teste de resolucao baixa do
# screens/output-test.sh: o grid de 320x240 (6,5 MHz) fica preto, o de
# 384x240 (7,8 MHz) aparece, e o Switchres passa a usar 7,7 MHz para cima
# (o que a GTX 980 Ti fez no tubo, docs/wiki/Video-cards-NVIDIA.md).

import pygame

import theme as T
import widgets as W


def mark(R, name):
    print("mark %.2f %s" % (R.frames / 30, name), flush=True)


SUMMARY = "Monitor:    Generic 15 kHz\nResolution: 1280x480i, horizontal\nGeometry:   monitor default"


def video_menu(default):
    return W.Menu("Video Setup", [
        ("monitor", "Monitor Type", "The monitor model or its frequencies (15, 25 or 31 kHz)."),
        ("orientation", "Monitor Orientation", "Horizontal, or vertical for a rotated monitor."),
        ("resolution", "Resolution", "The resolution of the menus and the frontend."),
        ("geometry", "Geometry", "Center and size the picture on the tube, with a test grid."),
        ("geometry_reset", "Reset Geometry", "Undo the geometry: back to the monitor preset."),
        ("monitors", "Multiple Monitors", "A second and a third monitor, for multi-screen games."),
        ("screens", "Screen Switch", "A 15 kHz tube or a 31 kHz monitor on one cable."),
        ("mode480", "Interlaced hacks", "Per program: 640x240, or interlaced with or without the filter."),
        ("colour", "Colour calibration", "Brightness, contrast, gamma, each gun, colour and hue."),
        ("retest", "Test the video outputs", "Run the output test again after a card change."),
        ("driver", "Video driver", "nouveau or NVIDIA's own driver (native 15 kHz, 3D speed)."),
        ("lowdot", "Low resolutions", "NVIDIA: test if this card shows native 15 kHz modes."),
        ("return", "Return", "Save and leave. New video settings need a reboot."),
    ], default, SUMMARY)


def driver_menu(default):
    text = ("Card:          GeForce GTX 980 Ti\nIn use now:    nouveau\nSaved:         nouveau\n"
            "NVIDIA driver: not installed (downloaded, a few hundred MB)\n\n"
            "Recommended: nouveau, every FliperOS program changes resolution with it.")
    return W.Menu("Video driver", [
        ("nouveau", "nouveau (recommended) - current", "Open source. Every program changes resolution."),
        ("nvidia", "NVIDIA driver", "Full 3D speed. Low widths only in Xorg programs."),
        ("compare", "Compare the two", "Advantages and disadvantages of each driver."),
        ("return", "Return", "Keep the driver as it is."),
    ], default, text)


def yes(s):
    return (s, T.GREEN)


def no(s):
    return (s, T.ORANGE)


NOUVEAU = W.Message("nouveau (open source)", [
    yes("+ Every FliperOS program changes resolution: menus, frontends, RetroArch, MAME and the other emulators."),
    yes("+ Comes with FliperOS, nothing to download."),
    no("- Each card has a lowest pixel clock (the grid test finds it). Narrower games are shown at double width: "
       "the same picture on a CRT."),
    no("- Slower 3D: heavy emulators (PCSX2, Dolphin) may not reach full speed.")])
NVIDIA = W.Message("NVIDIA driver (closed)", [
    yes("+ Full 3D speed for the heavy emulators (PCSX2, Dolphin, Flycast)."),
    yes("+ In programs that open in Xorg (MAME, the standalone emulators): every width, even 320x240 at 6.5 MHz, "
        "and 480i."),
    no("- Outside Xorg only the boot modes: the menus and RetroArch can't switch resolution, and there is no 480i."),
    no("- Only GTX 750 to 900 (Maxwell). A few hundred MB to download, compiled for each new kernel.")])


class Grid:
    """O grid do teste (video_low_dotclock_grid, o do Switchres): linhas a cada
    20 pixels, a borda vermelha e o GRID_TEXT no meio. Desenhado nos 320x240
    da tela: no tubo ele sai na largura de verdade do modo."""

    def __init__(self, text):
        self.text = text

    def key(self, k):
        return None

    def draw(self, surf, ctx):
        surf.fill((0, 0, 0, 255))
        for x in range(20, T.WIDTH, 20):
            pygame.draw.line(surf, (255, 255, 255), (x, 0), (x, T.HEIGHT - 1))
        for y in range(20, T.HEIGHT, 20):
            pygame.draw.line(surf, (255, 255, 255), (0, y), (T.WIDTH - 1, y))
        pygame.draw.rect(surf, (255, 0, 0), (0, 0, T.WIDTH, T.HEIGHT), 1)
        box = pygame.Rect(0, 0, 150, 24)
        box.center = (T.WIDTH // 2, T.HEIGHT // 2)
        pygame.draw.rect(surf, (0, 0, 0), box)
        pygame.draw.rect(surf, (255, 255, 255), box, 1)
        W.centered(surf, self.text, (255, 255, 255), box.y + 8)


def script(R):
    R.zoom = True
    R.ctx["status"] = "192.168.1.30 - 9%"
    R.bg("stars")
    menu = video_menu("monitor")
    R.push(menu, 2.0)
    mark(R, "menu")
    R.keys(" ".join(["right"] * 10), 0.3)   # do Monitor Type ate o Video driver (o carrossel nao da a volta)
    R.wait(1.4)
    mark(R, "driver")
    R.key("enter", 0.2)
    R.push(driver_menu("nouveau"), 3.6)
    R.key("down", 2.4)
    R.key("down", 1.4)
    mark(R, "compare")
    R.key("enter", 0.2)
    R.push(NOUVEAU, 6.0)
    R.key("enter", 0.2)
    R.replace(NVIDIA, 6.5)
    R.key("enter", 0.2)
    R.pop(1.0)
    R.key("down", 0.8)
    mark(R, "back")
    R.key("enter", 0.2)
    R.pop(1.0)
    R.key("right", 1.2)
    mark(R, "lowdot")
    R.key("enter", 0.2)
    R.push(W.Message("Low resolution test", [
        "A test grid will now be shown for up to 20 seconds.", "",
        "If you can see it clearly, press Enter.",
        "If not, a wider grid is tried (up to 640x240)."], wait=False), 3.6)
    mark(R, "grid320")
    R.black(3.0)
    R.replace(W.YesNo("Low resolution test", ["Did you see the 320x240 test grid (6.5 MHz) clearly?"], "no"), 2.2)
    R.key("enter", 0.2)
    R.replace(W.Message("Low resolution test", ["Next: a 384x240 grid (7.8 MHz), easier for the card."],
                        wait=False), 2.6)
    mark(R, "grid384")
    R.replace(Grid("384x240 native"), 3.4)
    R.key("enter", 0.2)
    R.replace(W.YesNo("Low resolution test", ["Did you see the 384x240 test grid (7.8 MHz) clearly?"], "no"), 1.0)
    R.key("left", 0.8)
    R.key("enter", 0.2)
    mark(R, "result")
    R.replace(W.Message("Low resolution test", [
        yes("Native low resolutions will be used from 7.7 MHz."), "",
        "Narrower games are shown at double width, with the same picture on a CRT."]), 5.0)
    R.key("enter", 0.2)
    R.pop(1.6)
    mark(R, "end")
