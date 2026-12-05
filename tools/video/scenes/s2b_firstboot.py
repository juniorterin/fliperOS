# Cena 2b: o primeiro boot do disco instalado, como em screens/first-boot.sh:
# sem internet no cabo, o Wi-Fi; os updates publicados depois da ISO; os
# controles (Button mapping) e a tela ao vivo do painel web. Termina no menu
# do FliperOS.

ORDER = ["up", "down", "left", "right", "b1", "b2", "b3", "b4", "b5", "b6", "start", "coin"]


def progress(R, live, steps, seconds):
    """A barra de um run_with_progress: cada (pct, etapa, mensagem) por
    seconds/len(steps) segundos, subindo ate o pct seguinte."""
    per = seconds / len(steps)
    for i, (pct, step, msg) in enumerate(steps):
        nxt = steps[i + 1][0] if i + 1 < len(steps) else 100
        live.step = step
        if msg:
            live.msgs = (live.msgs + [msg])[-3:]
        frames = max(1, int(per * 30))
        for f in range(frames):
            live.pct = int(pct + (nxt - pct) * f / frames)
            R.wait(1 / 30)
    live.pct = 100


def script(R):
    R.ctx["status"] = "192.168.1.155 - 9%"
    R.black(0.5)
    R.boot(3.0)
    R.bg("water")
    # Wi-Fi: o cabo sem internet e uma placa Wi-Fi.
    R.push(W.YesNo("Welcome to FliperOS", ["There is no internet on the network cable. Connect to a Wi-Fi network "
                                           "now? (Later: Setup > Network Setup.)"], "yes"), 2.6)
    R.key("enter", 0.3)
    R.push(W.Menu("Wi-Fi networks", [
        ("flipernet", "FliperNet", "Signal: strong. WPA2, channel 6"),
        ("casa", "Casa_5G", "Signal: good. WPA2, channel 44"),
        ("hidden", "Hidden network", "Type its name and password."),
        ("return", "Return"),
    ], "flipernet", "Pick the network:", mode="radio"), 1.4)
    R.key("enter", 0.3)
    pw = W.Input("Wi-Fi password", ["Password of the network FliperNet:"], "", password=True)
    R.push(pw, 0.5)
    R.type("value", "arcade1994", 0.09, 0.6)
    R.pop()
    R.pop()
    R.replace(W.Message("Wi-Fi", ["Connected to FliperNet.", "", "IP 192.168.1.155"], "info", wait=False), 1.6)
    # Os updates publicados depois da ISO, sem perguntar.
    live = W.Live("Updating FliperOS", "", 0, "Checking for updates", "The log is in /var/log/fliperos-update.log", [])
    R.replace(live, 0.4)
    progress(R, live, [
        (0, "Checking for updates", "2 updates after the ISO"),
        (10, "Downloading update 130", "fliperos-130.tar.zst, 1.2 MB"),
        (35, "Applying update 130", "The installed disk shows up in the boot list"),
        (60, "Downloading update 131", "fliperos-131.tar.zst, 0.4 MB"),
        (80, "Applying update 131", "FliperOS 0.32"),
        (95, "Finishing", ""),
    ], 6.0)
    R.wait(0.5)
    R.replace(W.Message("Welcome to FliperOS", ["FliperOS is up to date (update 131).", "",
                                                "The setup continues with the new version..."], "info",
                        wait=False), 2.0)
    # Os controles: a lista, o tipo, os botoes e cada comando pedido.
    R.replace(W.Message("Welcome to FliperOS", [
        "Now the controls: choose each controller in the list, then its Mapping: pick how it looks (an arcade "
        "panel or a joypad) and press each control when asked, so every emulator and the FliperOS frontend know "
        "them."], "info"), 3.2)
    R.key("enter", 0.3)
    R.replace(W.Menu("Button mapping", [
        ("0", "-- vusb.wikidot.com V-USB Mame Panel"),
        ("1", "-- Xbox 360 Controller"),
        ("keyboard", "Keyboard encoder (MAME default keys)"),
        ("return", "Return"),
    ], "0", "Choose a controller to map: 2 connected (P = player, -- = not mapped).", vertical=True,
        row_icons={"0": "wired", "1": "wired"}), 1.6)
    R.key("enter", 0.3)
    R.push(demo.kind(), 1.4)
    R.key("enter", 0.3)
    R.replace(demo.panelbuttons(), 1.0)
    R.key("enter", 0.3)
    for i, c in enumerate(ORDER):
        screen = W.Capture("Button mapping", 1, c, ORDER[:i], i + 1, 12, 8)
        if i == 0:
            R.replace(screen, 0.0)
        else:
            R.replace(screen, 0.0)
        R.wait(0.45)
    R.pop(0.3)
    # A tela ao vivo do painel web.
    live = W.Live("Installing Live screen", "", 0, "Downloading go2rtc", "", [])
    R.replace(live, 0.3)
    progress(R, live, [
        (0, "Downloading go2rtc", "go2rtc 1.9.14, 12 MB"),
        (70, "Checking the file", "sha256 ok"),
        (85, "Starting the live screen", "fliperos-stream.service"),
    ], 2.6)
    R.wait(0.4)
    R.pop()
    # O menu do FliperOS.
    R.ctx["status"] = "192.168.1.155 - 9%"
    R.push(demo.main(), 2.4)
    R.keys("right right", 0.6)
    R.keys("left left", 0.6)
    R.wait(0.6)
