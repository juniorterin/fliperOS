# Cena 4b: o Button mapping (Setup > Joysticks > Controllers / Arcade panel >
# Map controllers), como em screens/joysticks.sh, com dois controles
# simulados: um painel de arcade de 6 botoes (V-USB) que vira o player 1 e um
# 8BitDo Ultimate 2 (layout Xbox, que o FliperOS ja conhece) que vira o
# player 2. Depois o Test controller de cada um e o Buttons layout.

PANEL = "V-USB Mame Panel"
PAD = "8BitDo Ultimate 2 Wireless"
ORDER = ["up", "down", "left", "right", "b1", "b2", "b3", "b4", "b5", "b6", "start", "coin"]


def slots(cursor, p1=False, p2=False):
    entries = []
    for p in range(1, 9):
        if p == 1 and p1:
            entries.append(("1", "P1 " + PANEL, "arcade6: Arcade panel, USB"))
        elif p == 2 and p2:
            entries.append(("2", "P2 " + PAD, "pad:xbox: Joypad, USB"))
        else:
            entries.append((str(p), "P%d (empty)" % p,
                            "Empty. Press ENTER, then a button on the controller that will be player %d." % p))
    grid = W.SlotGrid("Map controllers", entries, str(cursor))
    grid.pressing = lambda: None
    return grid


def hold(R, grid, device, seconds=1.35):
    """Segurar um botao do controle num cartao vazio: a barra enche."""
    grid.pressing = lambda: None
    R.wait(0.1)
    grid.pressing = lambda: device
    R.wait(seconds)
    grid.pressing = lambda: None


def type_picker(title, name, current):
    return W.Picker(title, [("arcade", "Arcade panel", "A stick and buttons: an arcade encoder or JAMMA."),
                            ("pad", "Joypad", "A console controller, on USB or Bluetooth.")], current,
                    "What is %s: an arcade panel or a joypad?" % name,
                    {"arcade": W.panel_tile(6), "pad": W.joypad_tile()})


def visual_picker(title, name, kind, current):
    if kind == "arcade":
        entries = [("arcade6", "6 buttons", "Two rows of three: the usual arcade panel."),
                   ("arcade4", "4 in line, MVS style", "Four in a row, like a Neo Geo MVS."),
                   ("arcade3", "3 in line", "Three buttons in a row."),
                   ("arcade2", "2 in line", "Two buttons side by side."),
                   ("arcade8", "8 buttons", "Two rows of four (the frontend guide draws six).")]
        tiles = {e[0]: W.shape_tile(e[0]) for e in entries}
    else:
        entries = [("pad:playstation", "PlayStation", "DualShock and DualSense: cross, circle, square, triangle."),
                   ("pad:xbox", "Xbox", "A, B, X and Y in colour."),
                   ("pad:gamecube", "GameCube", "The big A button, B, X and Y."),
                   ("pad:snes", "Super Nintendo", "A, B, X and Y in a diamond.")]
        tiles = {e[0]: W.pad_tile(e[0][4:]) for e in entries}
    return W.Picker(title, entries, current, "%s: the frontend guide draws this when it is player 1." % name, tiles,
                    wide=True)


def controller_menu(name, player, kind, visual):
    entries = [("player", "Player: %d" % player, "Which player it is. If it is taken, they swap."),
               ("type", "Type: %s" % ("Arcade panel" if kind == "arcade" else "Joypad"),
                "Arcade panel or joypad. Set it first."),
               ("visual", "Visual layout: %s" % visual, "The drawing the frontend guide uses for player 1."),
               ("mapping", "Mapping: done", "Press each control when asked, or change just one button.")]
    if kind == "arcade":
        entries.append(("layout", "Buttons layout (games of 1 to 5 buttons)",
                        "Where the buttons of 1 to 5-button games go on the panel."))
    entries += [("padtest", "Test controller", "See every button, stick and trigger answer live."),
                ("return", "Return", "Back to the controllers.")]
    return W.Menu(name, entries, "player", "A USB controller. Each item is set on its own.")


def mark(R, name):
    print("mark %.2f %s" % (R.frames / 30, name), flush=True)


def press(R, live, controls, seconds=0.45, gap=0.2):
    live.pressed = {c: True for c in controls}
    R.wait(seconds)
    live.pressed = {}
    R.wait(gap)


def interface_buttons(R, title, player):
    for which in ("accept", "cancel"):
        R.replace(W.ConfirmCapture(title, player, which), 1.3)
        R.events.append("%.3f enter" % (R.frames / 30))
        R.wait(0.3)


def script(R):
    import padtest
    R.zoom = True
    R.bg("water")
    R.ctx["status"] = "192.168.1.241 - 14%"
    # Setup > Joysticks > Controllers / Arcade panel > Map controllers.
    R.push(demo.setup(), 1.4)
    R.keys("right right right right", 0.4)
    R.key("enter", 0.0)
    R.push(W.Menu("Joysticks", [
        ("controllers", "Controllers / Arcade panel", "Player, mapping, buttons layout and visual of each one."),
        ("bluetooth", "Bluetooth", "Pair, connect and forget Bluetooth controllers."),
        ("guncon", "GunCon 2 (light gun)", "Calibration, screen flash and how the gun reads dark parts."),
        ("axes", "Wheels, pedals and analog sticks", "Set the range and the center of each axis."),
        ("return", "Return", "Back to Setup."),
    ], "controllers", "2 controllers connected, none mapped yet."), 1.6)
    R.key("enter", 0.0)
    R.push(W.Menu("Controllers / Arcade panel", [
        ("map", "Map controllers", "Give each player a controller and set it up."),
        ("kbenc", "Keyboard encoder: off", "Players 1 and 2 on a MAME keys USB encoder."),
        ("lpt", "Add LPT joysticks", "Panels and joysticks on the parallel port."),
        ("haptic", "Haptic events", "Joypad vibration in the games."),
        ("lights", "Lights: FliperOS", "The colour of the joypad lights."),
        ("return", "Return", "Back to Joysticks."),
    ], "map", "Set up the controllers and what goes with them."), 1.6)
    R.key("enter", 0.0)
    mark(R, "slots")
    grid = slots(1)
    R.push(grid, 2.2)
    # O painel de arcade: segurar um botao no cartao do Player 1.
    hold(R, grid, 0)
    R.zoom = False
    R.push(W.YesNo("Player 1", ["%s has no mapping yet, and a player needs one. Set it up now?" % PANEL], "yes"), 1.8)
    R.key("enter", 0.0)
    R.replace(type_picker("Player 1", PANEL, "arcade"), 2.0)
    R.key("enter", 0.0)
    R.replace(visual_picker("Player 1", PANEL, "arcade", "arcade6"), 1.4)
    R.key("right", 1.0)
    R.key("left", 0.9)
    R.key("enter", 0.0)
    mark(R, "capture")
    for i, c in enumerate(ORDER):
        R.replace(W.Capture("Player 1", 1, c, ORDER[:i], i + 1, 12, 8, 8, 6), 0.0)
        R.wait(0.55)
        R.events.append("%.3f move" % (R.frames / 30))
    interface_buttons(R, "Player 1", 1)
    R.replace(W.YesNo("Player 1", ["Save %s for all emulators? Controls mapped: player 1: 12 of 12." % PANEL],
                      "yes"), 1.8)
    R.key("enter", 0.0)
    R.replace(W.Message("Player 1", ["Saved as player 1. The emulators use it from the next game."], "info",
                        wait=False), 2.0)
    R.pop()
    R.replace(slots(1, p1=True), 1.4)
    mark(R, "pad")
    # O 8BitDo: o cartao do Player 2.
    grid = R.stack[-1]
    R.key("right", 1.0)
    hold(R, grid, 1)
    R.push(W.YesNo("Player 2", ["%s has no mapping yet, and a player needs one. Set it up now?" % PAD], "yes"), 1.6)
    R.key("enter", 0.0)
    R.replace(type_picker("Player 2", PAD, "arcade"), 1.2)
    R.key("right", 1.2)
    R.key("enter", 0.0)
    R.replace(visual_picker("Player 2", PAD, "pad", "pad:playstation"), 1.2)
    R.key("right", 1.4)
    R.key("enter", 0.0)
    R.replace(W.Menu("Player 2", [
        ("use", "Use its layout", "Each button where the controller has it: nothing more to press."),
        ("map", "Map each button", "Press each control when asked, as in Batocera."),
    ], "use", "%s: FliperOS knows this controller and where each of its buttons is." % PAD), 2.4)
    R.key("enter", 0.0)
    interface_buttons(R, "Player 2", 2)
    R.replace(W.YesNo("Player 2", ["Save %s for all emulators? Controls mapped: player 2: known layout." % PAD],
                      "yes"), 1.6)
    R.key("enter", 0.0)
    R.replace(W.Message("Player 2", ["Saved as player 2. The emulators use it from the next game."], "info",
                        wait=False), 1.8)
    R.pop()
    R.replace(slots(2, p1=True, p2=True), 1.6)
    mark(R, "padtest")
    # O teste do 8BitDo.
    R.zoom = True
    R.key("enter", 0.0)
    R.push(controller_menu(PAD, 2, "pad", "Xbox"), 1.2)
    R.keys("right right right right", 0.35)
    R.wait(0.4)
    R.key("enter", 0.0)
    live = padtest.LiveGamepad("xbox")
    R.push(live, 0.8)
    for c in ("b4", "b5", "b1", "b2"):
        press(R, live, [c], 0.35, 0.15)
    for c in ("b3", "b6"):
        press(R, live, [c], 0.35, 0.15)
    for name in ("L2", "R2"):
        for k in range(1, 9):
            live.triggers[name] = k / 8
            R.wait(1 / 30 * 2)
        R.wait(0.2)
        live.triggers[name] = 0.0
        R.wait(0.1)
    import math
    for k in range(36):
        a = k / 36 * 2 * math.pi
        live.sticks["left"] = (math.cos(a), math.sin(a))
        live.sticks["right"] = (-math.cos(a), math.sin(a))
        R.wait(1 / 30 * 1.5)
    live.sticks = {"left": (0.0, 0.0), "right": (0.0, 0.0)}
    for c in ("up", "right", "down", "left"):
        press(R, live, [c], 0.25, 0.08)
    live.pressed = {"start": True}
    for k in range(int(1.5 * 30)):
        live.hold = k / 30
        R.wait(1 / 30)
    live.pressed, live.hold = {}, 0.0
    R.events.append("%.3f back" % (R.frames / 30))
    R.pop(0.6)
    R.key("esc", 0.0)
    R.pop(0.4)
    R.key("left", 0.8)
    mark(R, "paneltest")
    # O teste do painel.
    R.key("enter", 0.0)
    R.push(controller_menu(PANEL, 1, "arcade", "6 buttons"), 1.0)
    R.keys("right right right right right", 0.35)
    R.wait(0.4)
    R.key("enter", 0.0)
    live = padtest.LiveArcade("arcade6")
    R.push(live, 0.8)
    for c in ("up", "right", "down", "left"):
        press(R, live, [c], 0.25, 0.06)
    for c in ("b1", "b2", "b3", "b4", "b5", "b6"):
        press(R, live, [c], 0.3, 0.08)
    press(R, live, ["b1", "b2", "b3"], 0.5, 0.2)
    press(R, live, ["coin"], 0.4, 0.15)
    live.pressed = {"start": True}
    for k in range(int(1.5 * 30)):
        live.hold = k / 30
        R.wait(1 / 30)
    live.pressed, live.hold = {}, 0.0
    R.events.append("%.3f back" % (R.frames / 30))
    R.pop(0.6)
    mark(R, "layout")
    # O Buttons layout: os jogos de 3 botoes na fileira de baixo.
    R.key("left", 0.8)
    R.key("enter", 0.0)
    R.push(demo.layout(), 2.0)
    R.key("enter", 0.0)
    R.push(W.LayoutEdit("Buttons layout", 3, []), 1.2)
    R.key("down", 0.7)
    order = []
    for pos in (4, 5, 6):
        R.key("enter", 0.0)
        order.append(pos)
        if len(order) < 3:
            # O cursor anda para a casa do lado, a do proximo botao.
            screen = W.LayoutEdit("Buttons layout", 3, order)
            screen.cursor = pos
            R.replace(screen, 0.9)
    R.replace(W.YesNo("Buttons layout", ["[ ][ ][ ]", "[1][2][3]", "", "Use this layout in the games of 3 buttons?"],
                      "yes"), 1.6)
    R.key("enter", 0.0)
    R.replace(W.Message("Buttons layout", ["Saved. The games use it from the next one opened."], "info",
                        wait=False), 2.2)
