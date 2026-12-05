# Cena 3c: o Audio Setup e o Network Setup, como em screens/setup-menu.sh e
# screens/sounds.sh: a placa de som, o volume, estereo ou mono, os sons do
# menu (um evento com outro arquivo e outro volume) e o Wi-Fi com a senha
# digitada pelo teclado na tela, so com as setas e o botao 1.
#
# Os sons que a tela toca (o Play, o arquivo escolhido) entram no
# .events.txt pelo sound(): o episode.py os poe no audio do video.

CARDS = [("0,0", "HDA Intel PCH: ALC887-VD Analog"), ("1,0", "USB Audio Device: USB Audio")]


def mark(R, name):
    print("mark %.2f %s" % (R.frames / 30, name), flush=True)


def sound(R, event):
    R.events.append("%.3f %s" % (R.frames / 30, event))


def audio_menu(card, volume, output, default):
    return W.Menu("Audio Setup", [
        ("card", "Default card", "Now: %s. The sound card in use." % card),
        ("volume", "Volume", "Now: %d%%. From 0 to 100; the volume keys work too." % volume),
        ("output", "Stereo or mono", "Now: %s. Mono: one speaker." % output),
        ("mixer", "AlsaMixer", "Every control of the sound card, one by one."),
        ("latency", "MAME audio latency", "Now: 0.0. Lower is faster; higher is safer."),
        ("test", "Test sound", "Play a sound to check the speakers."),
        ("sounds", "Menu sounds (on)", "The sound and volume of each menu event."),
        ("return", "Return", "Back to Setup."),
    ], default)


EVENTS = [("move", "Browse", "default", 60, "Plays when the cursor moves through a list."),
          ("enter", "Enter", "default", 80, "Plays when you go into something."),
          ("back", "Back", "default", 80, "Plays when you go back."),
          ("open", "Open game", "default", 90, "Plays when a game is opened."),
          ("close", "Close game", "default", 90, "Plays when a game closes."),
          ("alert", "Alert dialog", "default", 90, "Plays when an alert or a question opens.")]


def sounds_menu(default, changed=None):
    entries = [("master", "Sounds (on)", "Turns all the menu sounds on or off.")]
    for ev, label, file, vol, hint in EVENTS:
        if changed and ev == changed[0]:
            file, vol = changed[1], changed[2]
        entries.append(("snd-" + ev, "%s: %s, %d%%" % (label, file, vol), hint))
    entries += [("folder", "Sounds folder", "Where the sound files are, and how to add yours."),
                ("return", "Return", "Back to Audio Setup.")]
    return W.Menu("Menu sounds", entries, default,
                  "Pick an event, then its sound and volume. The frontend uses the same ones.")


def event_menu(label, file, volume, default):
    return W.Menu(label, [
        ("file", "Sound file", "Choose a WAV, OGG, MP3 or FLAC from the sounds folder."),
        ("volume", "Volume", "From 0 to 100."),
        ("snd-play", "Play", "Hear it now, with this volume."),
        ("snd-default", "Use the default", "The sound FliperOS comes with."),
        ("off", "No sound", "Keep this event quiet."),
        ("return", "Return", "Back to the menu sounds."),
    ], default, "Sound: %s    Volume: %d%%" % (file, volume))


def network_menu(summary, default):
    return W.Menu("Network Setup", [
        ("wifi", "Connect to a Wi-Fi network", "Pick a network from the list and type its password."),
        ("hidden", "Connect to a hidden network", "For a network that hides its name: type the SSID."),
        ("status", "Network status", "The connections and the IP address of this computer."),
        ("return", "Return", "Back to Setup."),
    ], default, summary)


# O teclado na tela (widgets.Input.kb_key): o caminho mais curto ate cada
# tecla, com as mesmas regras de cima, baixo e da fileira de baixo.
def kb_move(r, c, k):
    last = 5
    if k in ("up", "down"):
        nr = (r + (1 if k == "down" else -1)) % 5
        if nr == 4:
            c = min(last - 1, c * last // 10)
        elif r == 4:
            c = min(9, round((c + 0.5) * 10 / last))
        return nr, c
    return r, (c + (1 if k == "right" else -1)) % (last if r == 4 else 10)


def kb_path(start, goal):
    seen, todo = {start: []}, [start]
    while todo:
        cur = todo.pop(0)
        if cur == goal:
            return seen[cur]
        for k in ("left", "right", "up", "down"):
            nxt = kb_move(cur[0], cur[1], k)
            if nxt not in seen:
                seen[nxt] = seen[cur] + [k]
                todo.append(nxt)
    return []


def kb_where(screen, ch):
    """A tecla de ch: (fileira, coluna, shift), ou a da fileira de baixo."""
    last = [label for label, _ in W.Input.KB_LAST]
    if ch in last:
        return 4, last.index(ch), screen.shift
    for shift in (screen.shift, not screen.shift):
        for r, row in enumerate(W.Input.KB_ROWS[shift]):
            if ch in row:
                return r, row.index(ch), shift
    raise ValueError(ch)


def kb_press(R, screen, key, step=0.11, hit=0.22):
    r, c, shift = kb_where(screen, key)
    if shift != screen.shift:
        kb_press(R, screen, "SHIFT", step, hit)
    for k in kb_path(screen.kb, (r, c)):
        R.key(k, step)
    R.key("enter", hit)


def kb_type(R, screen, text, step=0.11, hit=0.22):
    for ch in text:
        kb_press(R, screen, ch, step, hit)


def script(R):
    R.zoom = True
    R.ctx["status"] = "192.168.1.241 - 14%"
    R.bg("water")
    R.push(demo.setup(), 1.6)
    R.key("right", 0.5)
    R.key("enter", 0.2)
    # ── Audio Setup ──
    mark(R, "audio")
    R.push(audio_menu(CARDS[0][1], 80, "Stereo", "card"), 2.4)
    R.key("enter", 0.2)
    R.push(W.Menu("Default card", CARDS, "0,0", "Select the sound card used by the system and the emulators.",
                  mode="radio"), 1.6)
    R.key("esc", 0.1)
    R.pop(0.6)
    R.key("right", 0.6)
    R.key("enter", 0.2)
    vol = W.Input("Volume", ["Audio volume (0-100)"], "80", keyboard=True)
    R.push(vol, 0.8)
    for k in ("DEL", "DEL", "9", "0"):
        kb_press(R, vol, k)
    R.wait(0.4)
    kb_press(R, vol, "OK")
    R.pop(0.2)
    R.replace(audio_menu(CARDS[0][1], 90, "Stereo", "volume"), 0.8)
    R.key("right", 0.6)
    R.key("enter", 0.2)
    mono = W.Menu("Stereo or mono", [
        ("stereo", "Stereo - current", "A speaker on each side: left and right stay apart."),
        ("mono", "Mono", "The same sound on both outputs: use it with a single speaker."),
        ("return", "Return", "Back to Audio Setup."),
    ], "stereo")
    R.push(mono, 1.4)
    R.key("right", 0.5)
    R.key("enter", 0.3)
    R.replace(W.Menu("Stereo or mono", [
        ("stereo", "Stereo", "A speaker on each side: left and right stay apart."),
        ("mono", "Mono - current", "The same sound on both outputs: use it with a single speaker."),
        ("return", "Return", "Back to Audio Setup."),
    ], "mono"), 1.6)
    R.key("esc", 0.1)
    R.pop(0.2)
    R.replace(audio_menu(CARDS[0][1], 90, "Mono", "output"), 0.8)
    R.keys("right right right right", 0.45)
    R.key("enter", 0.2)
    # ── Menu sounds ──
    mark(R, "sounds")
    R.push(sounds_menu("master"), 2.0)
    R.keys("down down down down down down", 0.42)
    R.wait(0.4)
    R.keys("up up", 0.5)
    R.key("enter", 0.2)
    R.push(event_menu("Open game", "default", 90, "file"), 1.6)
    R.keys("down down", 0.4)
    R.key("enter", 0.4)
    sound(R, "open")
    R.wait(1.2)
    R.key("up", 0.4)
    R.key("up", 0.4)
    R.key("enter", 0.2)
    files = [("up", ".."), ("0", "music/"), ("1", "alert.wav"), ("2", "back.wav"), ("3", "browse.wav"),
             ("4", "close-game.wav"), ("5", "enter.wav"), ("6", "open-game.wav"), ("7", "sonar.wav")]
    R.push(W.Menu("Open game", files, "up",
                  "Choose the sound for Open game (WAV, OGG, MP3 or FLAC).\n/home/fliperos/media/fliperos-sounds",
                  vertical=True, fixed=True), 1.4)
    R.keys("down down down down down down down down", 0.3)
    R.wait(0.5)
    R.key("enter", 0.2)
    sound(R, "sonar")
    R.pop(0.2)
    R.replace(event_menu("Open game", "sonar.wav", 90, "file"), 1.6)
    R.key("down", 0.5)
    R.key("enter", 0.2)
    ev_vol = W.Input("Volume", ["Volume of Open game (0-100)"], "90", keyboard=True)
    R.push(ev_vol, 0.6)
    for k in ("DEL", "DEL", "7", "0", "OK"):
        kb_press(R, ev_vol, k)
    sound(R, "sonar")
    R.pop(0.2)
    R.replace(event_menu("Open game", "sonar.wav", 70, "volume"), 1.4)
    R.key("down", 0.5)
    R.key("enter", 0.1)
    sound(R, "sonar")
    R.wait(1.4)
    R.key("esc", 0.1)
    R.pop(0.2)
    R.replace(sounds_menu("snd-open", ("open", "sonar.wav", 70)), 2.0)
    R.key("esc", 0.1)
    R.pop(0.4)
    R.key("esc", 0.1)
    R.pop(0.4)
    # ── Network Setup ──
    mark(R, "network")
    R.key("right", 0.6)
    R.key("enter", 0.2)
    R.push(network_menu("enp3s0 (ethernet): unavailable\nwlan0 (wifi): disconnected", "wifi"), 2.2)
    R.key("enter", 0.2)
    R.push(W.Message("Wi-Fi", ["Scanning for networks on wlan0..."], "info", wait=False), 1.2)
    R.replace(W.Menu("Wi-Fi", [
        ("FliperNet", "FliperNet", "Signal: 82%. WPA2"),
        ("Casa_5G", "Casa_5G", "Signal: 64%. WPA2"),
        ("Arcade_Bar", "Arcade_Bar", "Signal: 41%. WPA2"),
        ("Vizinho", "Vizinho", "Signal: 23%. WPA2"),
    ], "FliperNet", "Select the network.", mode="radio"), 1.8)
    R.key("enter", 0.2)
    mark(R, "password")
    pw = W.Input("Wi-Fi", ["Password for FliperNet (leave empty for an open network)"], "", password=True,
                 keyboard=True)
    R.push(pw, 1.0)
    kb_type(R, pw, "Arcade94")
    R.wait(0.3)
    kb_press(R, pw, "SHOW")
    R.wait(1.2)
    kb_press(R, pw, "OK")
    R.pop(0.1)
    R.replace(W.Message("Wi-Fi", ["Connecting to FliperNet..."], "info", wait=False), 1.4)
    sound(R, "alert")
    R.replace(W.Message("Wi-Fi", ["Connected to FliperNet.", "", "IP: 192.168.1.241"], "info"), 2.2)
    R.key("enter", 0.2)
    R.replace(W.Message("FliperOS update", ["Checking for FliperOS updates..."], "info", wait=False), 1.4)
    R.pop(0.4)
    R.replace(network_menu("enp3s0 (ethernet): unavailable\nwlan0 (wifi): connected, FliperNet, IP 192.168.1.241",
                           "wifi"), 1.2)
    R.keys("down down", 0.5)
    R.key("enter", 0.2)
    sound(R, "alert")
    R.push(W.Message("Network status", [
        "enp3s0 (ethernet): unavailable",
        "wlan0 (wifi): connected, FliperNet, IP 192.168.1.241", "",
        "IP: 192.168.1.241"], "info"), 2.6)
    R.key("enter", 0.1)
    R.pop(0.4)
    mark(R, "end")
    R.key("esc", 0.1)
    R.pop(0.8)
