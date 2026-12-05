# Cena 4c: o Downloader de hoje (screens/downloader.sh): o ROM/CHD MAME
# torrent com o filtro do ROM Cleaner, o link que ja vem preenchido, o
# download so do que o filtro escolhe, e o Download BIOS conferido por hash.

GAMES = [
    ("emulators", "Emulators & Games", "What is installed, and install what is not in the image."),
    ("frontend", "Frontend", "The game list that starts when the computer turns on."),
    ("extras", "Extras", "Wine, PortProton, Steam, Heroic, Pixelcade, ZeDMD, game outputs."),
    ("custom", "Game Packages", "PC games, ROM packages, scripts and your own emulators."),
    ("folders", "Folders", "Shortcuts to other disks, and external storage."),
    ("downloader", "Downloader", "MAME ROM/CHD sets by torrent and free homebrew games."),
    ("cleaner", "Cleaner", "Filter a MAME romset: only the games you want, per emulator."),
    ("scraper", "Scraper", "Download covers, screenshots, logos and videos of the games."),
    ("return", "Return", "Back to Setup."),
]
DOWNLOADER = [
    ("torrent", "ROM/CHD MAME torrent", "Only the games your filter picks, from a romset torrent."),
    ("freeroms", "Free games (open-source homebrew)", "So the frontends have something to show."),
    ("biospack", "Download BIOS", "The BIOS your games lack, also checked when the menu opens."),
    ("return", "Return", "Back to Games."),
]
MAGNET = "magnet:?xt=urn:btih:5c2e8d0f4a7b91c36e0d2f8a41b7c9e05d3a6f12&dn=MAME+0.289+ROMs+(merged)"


def mark(R, name):
    print("mark %.2f %s" % (R.frames / 30, name), flush=True)


def sound(R, event):
    R.events.append("%.3f %s" % (R.frames / 30, event))


def torrent(cursor, roms="not set", filt="Joystick cabinet, GroovyMAME 0.289", status="Ready, not started",
            start="Start the download"):
    return W.Menu("ROM/CHD MAME torrent", [
        ("filter", "Filter: " + filt),
        ("roms", "ROM set torrent (required): " + roms),
        ("chds", "CHD set torrent (optional): not set"),
        ("dest", "Download folder: ~/roms/mame (BIOS in ~/bios/mame)"),
        ("start", start),
        ("return", "Return"),
    ], cursor, "Status: " + status, vertical=True)


def progress(R, live, steps, seconds):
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
    R.zoom = True
    R.ctx["status"] = "192.168.1.241 - 14%"
    R.bg("smoke")
    R.push(demo.setup(), 1.4)
    R.keys("right right right", 0.4)
    R.key("enter", 0.2)
    mark(R, "games")
    R.push(W.Menu("Games", GAMES, "emulators"), 1.4)
    R.keys("right right right right right", 0.4)
    R.key("enter", 0.2)
    R.push(W.Menu("Downloader", DOWNLOADER, "torrent", "Games downloaded straight to the emulator folders."), 2.2)
    R.key("enter", 0.2)
    # ── O filtro ──
    mark(R, "filter")
    R.push(torrent("filter"), 2.4)
    R.key("enter", 0.2)
    R.push(W.Menu("Downloader filter", [
        ("groovymame", "GroovyMAME 0.289"),
        ("flycast", "Flycast (Naomi, Naomi 2, Atomiswave)"),
        ("model2", "Keisho (Sega Model 2)"),
        ("model3", "Keisho (Sega Model 3)"),
        ("mame2010", "MAME 2010 / MAME 3D (0.139, RetroArch core): PlayStation-based (PSX) arcade games"),
    ], "groovymame", "Which emulator is the romset for? Its MAME version must match the romset.", vertical=True), 2.0)
    R.key("enter", 0.2)
    board = demo.romfilter(0)
    R.push(board, 1.8)
    R.keys("right right right right right right", 0.32)
    R.key("enter", 0.2)
    R.push(demo.filterplayers(), 0.8)
    R.keys("left right right", 0.45)
    R.key("enter", 0.3)
    R.pop(0.4)
    R.keys("right right", 0.35)
    R.key("enter", 0.2)
    R.push(demo.filtercontrols(), 0.9)
    R.keys("right enter right right enter", 0.4)
    R.key("esc", 0.2)
    R.pop(0.4)
    R.keys("down down", 0.5)
    R.wait(0.6)
    R.key("esc", 0.1)
    R.pop(0.2)
    R.pop(0.2)
    R.replace(torrent("roms"), 1.0)
    # ── O link do romset ──
    mark(R, "link")
    R.key("enter", 0.2)
    link = W.Input("Downloader", ["The FliperOS link of the ROM set is filled in: Enter uses it, or paste another."],
                   MAGNET, action=[(" button0", "WEB BROWSER",
                                    "Search the web for the ROM set and click its magnet link: it comes back here."),
                                   (" button1", ".TORRENT FILE",
                                    "Choose a .torrent file of the ROM set on a USB disk, the network share or "
                                    "the home folder.")])
    R.push(link, 2.6)
    R.keys("down right", 0.9)
    R.key("left", 0.6)
    R.key("up", 0.5)
    R.key("enter", 0.2)
    sound(R, "alert")
    R.replace(W.Message("Downloader", [
        "The MAME ROM Cleaner filter will be used: only the ROMs of the games the filter chooses (with their "
        "parents, BIOS and devices) are downloaded, not the whole set.", "",
        "Filter: Joystick cabinet, GroovyMAME 0.289."], "info"), 3.4)
    R.key("enter", 0.2)
    live = W.Live("Reading the torrent", "ROM set", 0, "Adding the link", "", [])
    R.replace(live, 0.3)
    progress(R, live, [(0, "Adding the link", "transmission-daemon on 127.0.0.1:9092"),
                       (30, "Waiting for the file list", "MAME 0.289 ROMs (merged): 48,214 files"),
                       (80, "Finding the ROM sets", "MAME 0.289/ROMs (merged)/")], 2.8)
    sound(R, "alert")
    R.replace(W.Message("Downloader", [
        "ROM set: MAME 0.289 ROMs (merged)",
        "14,982 ROM sets found in the folder MAME 0.289/ROMs (merged). The rest of the torrent is never "
        "downloaded.", "",
        "Choose the Download folder, then Start the download."], "info"), 3.6)
    R.key("enter", 0.2)
    R.pop(0.2)
    R.replace(torrent("roms", roms="MAME 0.289 ROMs (merged)"), 1.0)
    # ── O download ──
    mark(R, "download")
    R.keys("down down down", 0.45)
    R.key("enter", 0.2)
    live = W.Live("Applying the filter", "", 0, "Choosing the files", "", [])
    R.push(live, 0.3)
    progress(R, live, [(0, "Choosing the files", "1,284 games, with parents, BIOS and devices"),
                       (60, "Checking the disk", "9.6 GB needed, 182 GB free")], 1.8)
    sound(R, "alert")
    R.replace(W.Message("Downloader", ["ROMs: 1,412 files to download, 9.6 GB", "",
                                       "The download goes on in the background, even with a game open.",
                                       "When it ends, each file goes to its emulator folder."], "info"), 3.2)
    R.key("enter", 0.2)
    dl = W.Download("Downloader", [("ROMS", "0 MB", "9.6 GB", 3, 0.0), ("CHDS", "NOT SET", "", 0, 0.0)],
                    0, "--", "--")
    R.replace(dl, 0.4)
    total = 9.6 * 1024
    n = 8 * 30
    for f in range(n):
        frac = f / n * 0.38
        mb = total * frac
        speed = 6.2 + 1.4 * ((f // 20) % 3) / 2
        dl.parts = [("ROMS", "%.1f GB" % (mb / 1024) if mb > 1024 else "%d MB" % mb, "9.6 GB", 38 + (f // 30) % 9,
                     frac), ("CHDS", "NOT SET", "", 0, 0.0)]
        dl.pct = int(frac * 100)
        dl.speed = "%.1f MB/s" % speed
        left = (total - mb) / speed / 60
        dl.left = "%d min" % left
        R.wait(1 / 30)
    R.wait(0.6)
    R.key("esc", 0.1)
    R.pop(0.2)
    R.replace(torrent("start", roms="MAME 0.289 ROMs (merged)", status="Downloading, 38% (3.6 of 9.6 GB)",
                      start="See the download (38%)"), 2.0)
    R.key("esc", 0.1)
    R.pop(0.4)
    # ── Download BIOS ──
    mark(R, "bios")
    R.key("right", 0.9)
    R.key("right", 0.5)
    R.key("enter", 0.2)
    live = W.Live("Download BIOS", "", 0, "Checking the game folders", "", [])
    R.push(live, 0.3)
    files = ["neogeo.zip (mame)", "naomi.zip (naomi)", "awbios.zip (atomiswave)", "naomi2.zip (naomi2)",
             "scph5501.bin (psx)", "dc_boot.bin (dreamcast)", "ps2-0230a-20080220.bin (ps2)"]
    live.step = "Checking the game folders"
    for f in range(24):
        live.pct = f
        R.wait(1 / 30)
    msgs = []
    for i, name in enumerate(files):
        live.step = "Downloading %d of %d" % (i + 1, len(files))
        msgs.append(name + ": sha1 ok")
        for f in range(14):
            live.pct = 25 + int((i + f / 14) * 75 / len(files))
            live.msgs = msgs[-3:]
            R.wait(1 / 30)
    live.pct = 100
    R.wait(0.6)
    R.replace(W.Menu("Download BIOS", [
        ("list", "See the list"),
        ("check", "Check again"),
        ("auto", "Check when the menu opens (on)"),
        ("return", "Return"),
    ], "list", "Downloaded: 7 (64.2 MB)\nAlready there: 3\nNot in the pack: 0\nFailed: 0\n"
               "Checked: 2026-12-05 14:02", vertical=True), 2.6)
    R.key("enter", 0.2)
    R.push(W.Pager("Download BIOS", "\n".join([
        "Downloaded now:",
        "  mame                     ~/bios/mame/neogeo.zip",
        "  naomi                    ~/bios/dc/naomi.zip",
        "  atomiswave               ~/bios/dc/awbios.zip",
        "  naomi2                   ~/bios/dc/naomi2.zip",
        "  psx                      ~/bios/scph5501.bin",
        "  dreamcast                ~/bios/dc/dc_boot.bin",
        "  ps2                      ~/bios/ps2/ps2-0230a-20080220.bin",
        "",
        "Already there:",
        "  mame                     ~/bios/mame/pgm.zip",
        "  mame                     ~/bios/mame/cpzn2.zip",
        "  saturn                   ~/bios/saturn_bios.bin",
    ]), start=True), 3.2)
    R.key("esc", 0.1)
    R.pop(0.3)
    R.keys("down down", 0.6)
    R.wait(1.4)
    mark(R, "end")
    R.key("esc", 0.1)
    R.pop(0.5)
