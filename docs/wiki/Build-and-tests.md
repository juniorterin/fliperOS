## Build

Always in Docker (`CLAUDE.md` forbids chroot with the host's `/dev` on WSL).

```powershell
docker build -f Dockerfile.fliperos -t fliperos-builder .
docker run --rm --privileged --mount "type=bind,source=$PWD/output,target=/output" fliperos-builder bash /build/fliperos-mkiso.sh --output /output/fliperos-0.36.iso
```

| Option | Effect |
| --- | --- |
| `--skip-groovymame`, `--skip-retroarch`, `--skip-flycast`, `--skip-pcsx2`, `--skip-keisho` | Leaves the emulator out of the image (the compiled ones take minutes to hours; PCSX2 is the official release; GroovyMAME is a package compiled once) |
| `--skip-skyscraper` | Without the Setup's Scraper |
| `--skip-switchres` | Without Switchres: no per-monitor EDIDs, geometry or EDID boot entries |
| `--skip-input-drivers`, `--skip-wheel-drivers` | Without the input drivers (GunCon 2 and wheels), or only without the wheel ones. By default `guncon2`, `hid-tmff2` (Thrustmaster T150/T300/TX/T248...) and `new-lg4ff` (Logitech with full force feedback, replacing `hid-logitech`) ship, through DKMS — validated on the cabinet's 6.18 |
| `--kernel-cache DIR` | Where to store/reuse the kernel `.deb`s (default `/output/kernel-cache`) |
| `--splash fliperos-text\|fliperos\|evangelion\|none` | Plymouth theme (default `fliperos-text`) |
| `--wifi-ssid NAME --wifi-psk PASSWORD` | Saves a Wi-Fi network in the image (**the password is stored as plain text in the ISO**; don't distribute it) |
| `--repo DIR` | APT repository of the frontends carried into the image (default `/output/repo`, if it exists) |

What doesn't exist in Ubuntu 24.04 is downloaded with a pinned version and hash: Limine 11.4.1, Gum 2.0.2 (the `.deb` stays for the man pages; the binary is built from the same version's source with `patches/gum`, compiled with Go 1.26.7: ▲/▼ arrows instead of dots in the menus' pagination, the menu sounds and Space toggling in checklists — gum 2.0.2 only knows the key as `" "`, and its library calls it `space` —, put in place of `/usr/bin/gum` with `dpkg-divert`), AntiMicroX 3.6.1 (official `.deb` for 24.04), Skyscraper 3.21.0 (Gemba fork, compiled with Qt6).

Audit of the generated ISO (read-only): checks the boot menu, kernel, setup files, libraries of the compiled programs, EDIDs and BIOS/UEFI boot.

```powershell
docker build -t fliperos-vmtest -f tools/Dockerfile.vmtest tools
docker run --rm -v "${PWD}:/w:ro" -w /w fliperos-vmtest bash tools/verify-iso.sh /w/output/fliperos-0.36.iso
```

## Release

Every new ISO goes to GitHub [Releases](https://github.com/juniorterin/fliperOS/releases), with the version's changelog, like GroovyArcade's releases ([substring/os](https://github.com/substring/os/releases)): the text by area (system, packages, `fliperos-setup`, tools) and, next to the ISO, the package list.

1. Write in `CHANGELOG.md` the `## VERSION` section with what changed since the previous release (`git log PREVIOUS_VERSION..HEAD` lists the commits). A new ISO after a release needs a new version (`FLIPEROS_VERSION` in `fliperos-mkiso.sh`).
2. Optional: write `docs/telegram/VERSION.md`, the text for the [Telegram group](https://t.me/fliperos15khz) with a picture per new feature and how it works (see below). Without it the group gets the changelog section.
3. Commit and push.
4. Tag the version and push the tag (the name is the version, without "v"):

   ```powershell
   git tag 0.36
   git push origin 0.36
   ```

Pushing the tag triggers the GitHub Actions **Release** workflow (`.github/workflows/release.yml`). It checks that the tag is `FLIPEROS_VERSION` and that `CHANGELOG.md` has its section, builds the frontends repository (`Dockerfile.packages`) and generates the ISO with the same `Dockerfile.fliperos` as the local build.

Then it publishes through `tools/release-publish.sh`, with the workflow's own token. The kernel and frontend `.deb`s stay in the Actions cache, so they only recompile when the version, a patch or a recipe changes. Without the cache, the build takes about 3 hours on a 4-core runner (the limit is 6 h).

If it fails, `fliperos-mkiso.log` is kept as a workflow artifact. Run by hand (*Actions > Release > Run workflow*), it generates the ISO of the current version and keeps it as an artifact for 3 days, without publishing.

To redo a version that was just tagged, move the tag and push it again (`git tag -f 0.36`, `git push -f origin 0.36`): the build of the old tag that is still running is cancelled, and its release, if it was already published, is replaced.

To publish an ISO generated here, in the audit container:

```powershell
docker build -t fliperos-vmtest -f tools/Dockerfile.vmtest tools
docker run -it --rm -v fliperos-gh:/root/.config/gh fliperos-vmtest gh auth login
docker run --rm -v "${PWD}:/w:ro" -v fliperos-gh:/root/.config/gh -w /w fliperos-vmtest bash tools/release-publish.sh /w/output/fliperos-0.36.iso
```

`gh auth login` is a one-time step: the login stays in the `fliperos-gh` volume.

`tools/release-publish.sh` only publishes what can go public:

- the ISO goes through the audit (`tools/verify-iso.sh`), so it is the one from the current repository — an old ISO, generated before the latest commits, is rejected;
- an ISO with a saved network (`--wifi-ssid`, `--wifi-psk`) is rejected: the password would go with it;
- without the version's section in `CHANGELOG.md`, nothing is published;
- an existing release isn't replaced without `--replace` (deletes and publishes again); the workflow passes it, because there a release only exists again when the tag was moved on purpose.

GitHub accepts up to 2 GiB per file, and the ISO stays below that. The build's `slim_rootfs_chroot` removes the `-dev` packages and the build tools, but keeps `build-essential`, `dkms` and the kernel headers, which the DKMS drivers use.

No `autoremove`, because the Qt plugins and Vulkan come in through `dlopen` and don't show in `ldd`; the libraries `ldd` shows are marked as manually installed, and an `ldd` before and after fails the build if any is missing.

Switchres opens `libX11.so`, `libXrandr.so` and `libdrm.so` by those unversioned names, which belong to the `-dev` packages: `config/fliperos-dlopen-links` scans the binaries in `/usr/local` and `/opt` for such names and links them in `/usr/local/lib` to the installed version, and `tools/verify-iso.sh` checks the three.

The packages left with nothing depending on them once the `-dev` are gone (Qt SVG, sndio, hidapi, OpenAL) are marked as manually installed too, so an `apt autoremove` on the installed system doesn't take them.

The apt cache and lists also go, as does the out-of-scope firmware (Mellanox, Marvell Prestera, Qualcomm, QLogic), through a dpkg `path-exclude` so an update doesn't bring it back. The GPU firmware stays, NVIDIA's included: nouveau needs it to accelerate the newer cards. The squashfs is xz.

Wine, Steam and Heroic aren't in the image: Setup > Games > Extras installs them (`config/fliperos-extras`). If the ISO goes over 2 GiB, it is split into 1900 MiB parts (`fliperos-0.36.iso.001`, `.002`...), and the release text gets the instructions to join them (`copy /b` on Windows, `cat` on Linux).

Also published: `fliperos-0.36.sha256` (the whole ISO and each part) and `fliperos-0.36-pkglist.txt` (package, version and architecture of what's in the image).

`--prerelease` marks it as a pre-release; `--to FOLDER` only prepares the files and the text (`notes.md`), without touching GitHub; `--notes VERSION` shows the version's text.

### Emulators at their projects' latest code

The admin area's **Emuladores** page (`server/matchmaker/matchmaker/emulators.py`) lists each emulator whose recipe knows its project (`PKG_UPSTREAM` in `packaging/packages`): the commit, tag or release pinned in the recipe, the project's newest one and how many commits behind it is. The ones you tick go into a queue. When GitHub Actions has no run of the Emuladores or Release workflows going, the whole queue goes as one request to `.github/workflows/emulators.yml`:

1. each emulator, one at a time: `tools/emulator-bump.sh NAME` pins the newest code in the recipe (a recipe with more to pin, like GroovyMAME's commit or PCSX2's sha256, has a `pkg_pin` function), and `packaging/build-deb.sh` builds it with the FliperOS patches. A patch that no longer applies stops only that emulator;
2. the recipes go to `main`, the `.deb` files go to the `packages` release, and `tools/emulator-release.py` writes the update's notes, raises the version (0.36 → 0.37) wherever the last version commit put it, and adds the version's `CHANGELOG.md` section and its entry on the website. `tools/make-update.sh` publishes the update, the tag goes on that commit, and the Release workflow builds the ISO.

If `main` has system changes that are in no update yet, the request stops before the update (step "Mudancas sem update no main"). The packages stay in the run's artifacts for 30 days: the page's **Lançar** button publishes them later without building again, and **Lançar mesmo assim** takes the pending changes along. The server needs `FLIPEROS_GH_TOKEN`: a fine-grained token for the repository with Actions read and write and Contents read.

### Telegram group

Each release is also posted in the group [t.me/fliperos15khz](https://t.me/fliperos15khz), and in the announcements channel of the [Discord server](https://discord.gg/cTmuAKZnht), with pictures and an explanation of how each new feature works. `CHANGELOG.md` is the technical list of the GitHub release; the group reads `docs/telegram/VERSION.md`.

The file is a list of messages separated by a line with only `---`. In each one, a line made of `!`, `[]` and a path in parentheses, such as `(website/public/screenshots/gui/video.webp)`, puts a picture (the path starts at the repository root; an animated WebP or a GIF goes as an animation), and the rest is the text, with `**bold**`, `` `code` ``, `[links](https://...)` and `- ` lists. With a picture, the text is its caption (up to 1024 characters; longer, it goes before the picture as a message); without one, it is a message of up to 4096.

A picture never goes out stretched. A 15 kHz capture with more than twice as many dots per line as lines (640x240, 2560x240, or 240x640 turned on its side) is a 4:3 picture of wide dots, so the script posts it with the lines doubled at 4:3 (3:4 when vertical), and the dry run prints the size that will be posted.

Every message is in Portuguese and English: its text has a part starting with a `🇧🇷` line and another starting with a `🇺🇸` line, and the script refuses the file without both. The network updates follow the same rule: next to `updates/notes/NNNN.md` (English, shown on the cabinet), `updates/notes/pt-BR/NNNN.md` has the same notes in Portuguese, and `tools/make-update.sh` refuses an update without it (unless `docs/telegram/update-NNNN.md` exists).

```sh
python3 tools/telegram-post.py --dry-run 0.36   # checks the file and the images, sends nothing (needs python3-pil)
```

That file is optional: without it, the group gets the version's section of `CHANGELOG.md` as it is (technical, no pictures), cut into messages of up to 4096 characters. The **Release** workflow checks the text with the dry run before it starts the build, and when the release is published it calls the **Telegram** workflow (`.github/workflows/telegram.yml`), which runs `tools/telegram-post.py`. To post again without rebuilding the ISO, run it by hand (*Actions > Telegram > Run workflow*, with the version; *dry run* only checks). With the version `all` it posts every version of the changelog, oldest first (`--backfill`), which is how the group gets the history. It needs the repository secret `TELEGRAM_BOT_TOKEN`, the token of a bot created in @BotFather and added to the group as an administrator; without it nothing is posted and the workflow only warns. The destination is the variable `TELEGRAM_CHAT_ID`, and `@fliperos15khz` when it is not set. A tag that is moved and redone posts again.

**Custom game packages in the group.** When someone sends a `GAME.fliperos-customgame.zip` to the group, a bot opens it and posts, in the **Files** topic, an album with the game's picture, logo and video, a message with all its data (video mode, category, year, developer, players, buttons, controls, controller key map, `.ppdb`, size) and its text, in Portuguese and English, and the file itself. A zip sent in the Files topic gets the data as a reply, without repeating the file; a file that is not a good package gets the list of problems back where it was sent. The translator's Cloudflare Worker (`tools/telegram-translate/worker.js`) only notices the zip and calls the **Telegram custom game** workflow (`.github/workflows/telegram-customgame.yml`, `repository_dispatch` `customgame-zip`), which runs `tools/telegram-customgame.py`. A package carries the whole game folder, so it is usually far over the 20 MB the Bot API hands out: with the secrets `TELEGRAM_API_ID` and `TELEGRAM_API_HASH` the bot reads it through MTProto (Telethon), fetching only the end of the zip and its few small files, never the game; without them the post goes out with the file and a note that the details could not be read. Setup (a GitHub token for the Worker, the secrets, the Files topic number) is in `tools/telegram-translate/README.md`. `python3 tools/telegram-customgame.py --zip GAME.fliperos-customgame.zip --out DIR` prints the post a zip would make and saves its pictures, without the network.

**Packages in parts (over 2 GB).** The free plan of Telegram takes files of up to 2000 MB (2 GB) and Premium up to 4000 MB, so the [web panel](Web-panel-System.md#custom-games) offers a bigger package as parts, `GAME.fliperos-customgame.zip.001`, `.002`..., of the size set in a number field (2000 MB by default; the last part is always smaller). The bot and the Worker do not care about the size, only that the last part is smaller than the first. The Worker keeps each part in a Cloudflare KV (`PARTS`, see the README: without it the parts are ignored) and calls the workflow **once**, when parts 1 to k are all there and the last is smaller than the first, with every part in `parts` (up to 10 fields in the payload, which `repository_dispatch` allows). The bot reads the parts as if they were the one zip (`PartsSource`, through MTProto, with one login for all of them) and posts **one card**: the album and the data message, which also says it is a split file and how to join the parts. Then each part gets a reply: sent in the Files topic, the card replies to the first part and each part gets its own reply (which part it is, of how many); sent anywhere else, the card and the parts (by `file_id`, as replies to the card) go to the Files topic and the first part gets the short notice. Parts with a gap or a repeated number, or of different sizes (all equal but the last), get a list of problems as a reply to the first part, with no card.

## Tests

```powershell
docker build -t fliperos-tests -f tests/Dockerfile tests
docker run --rm -v "${PWD}:/w" -w /w fliperos-tests python3 tests/test_setup.py
docker run --rm -v "${PWD}:/w" -w /w fliperos-tests python3 tests/test_build.py
```

- `tests/test_setup.py` — the logic of `fliperos-setup` with fake DRM sysfs, EDIDs, `lsblk`, `nmcli` and `aplay`, on the same Ubuntu (and the same `mawk`/`jq`) as the ISO.
- `tests/test_build.py` — boot menu, kernel and patches, pins, image files, the installed disk's Limine, `fliperos-video-check`.
- `tools/ui-snapshot.sh SCREEN [WIDTH HEIGHT]` — captures a screen as text in an 80x30 tmux (or 64x24, 25 kHz's 512x384), with a fake system (`tools/ui-demo.sh`).
- `tools/vm-test.py install ISO` — in QEMU: installs through the setup's lib onto a disposable disk and boots the disk on BIOS and UEFI. `tools/vm-test.py screens ISO` and `tools/vm-monitor.py` capture the real tty1 (Gum on the Linux console) screen by screen.

  `tools/vm-test.py desktop ISO` opens LXDE on the installed disk (from boot and from the menu, with the 15 kHz `xorg.conf`).

  `tools/vm-test.py dev ISO` takes the current repository's files to the installed disk, without a new ISO, and drives the menu with a fake gamepad (`tools/vm-fakepad.py`, uinput) up to the desktop, the resolution change and the quirks.
- **Updating the cabinet without a new ISO** (over the network, with the default user `fliperos` and password `fliperos`):

  ```powershell
  docker build -t fliperos-ssh -f tools/Dockerfile.ssh tools
  docker run --rm -v "${PWD}:/w:ro" -w /w fliperos-ssh sh tools/cabinet-push.sh 192.168.1.111
  ```

  `tools/cabinet-push.sh` sends the setup, `config/`, `fliperos-rootfs.sh` and the frontends repository; there, `tools/cabinet-update.sh` keeps a copy of what changes in `/root/fliperos-backup-DATE.tgz`, runs the same `fliperos-rootfs.sh` as the build and applies what comes from outside it: `fliperos-limine-update`, automatic login, DNS, clock, new packages (through apt), kernel line and services. At the end it restarts tty1.

## Frontend emulator

<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/website/public/screenshots/anim/frontend-grid.webp" width="480" alt="The frontend, as the frontend emulator shows it">

The FliperOS frontend running on any PC with Docker, with no cabinet and no Python. It is the real `fliperos-setup/gui/fliperos-frontend` from the repository, on a virtual X screen (Xvfb). You watch and drive it in the browser through noVNC.

From Git Bash, at the root of the repository:

```sh
sh tools/fe-emulator/run.sh
```

The first run builds the `fliperos-fe-emulator` image (about 3 minutes). Then the browser opens at `http://localhost:6080/vnc.html?autoconnect=1&resize=scale`. Click the screen once so it takes the keyboard.

| Command | What it does |
| --- | --- |
| `sh tools/fe-emulator/run.sh` | Opens the emulator (and rebuilds the image if a file in `tools/fe-emulator` changed) |
| `sh tools/fe-emulator/run.sh reset` | Throws away the emulator's home folder (favourites, positions, scraped art) and opens it again |
| `sh tools/fe-emulator/run.sh log` | Shows what the cabinets on the network have open: games, lobbies, who left (Ctrl+C quits) |
| `sh tools/fe-emulator/run.sh stop` | Closes it |

`FE_EMU_PORT` changes the browser port (6080) and `FE_EMU_SIZE` the screen size (`960x720`, 3x the cabinet's 320x240).

**The keys** are the frontend's default keyboard: arrows move, Enter selects, Esc goes back, Page Up/Page Down jump a page, F marks a favourite, G opens the filters, V changes the view and Tab opens the game options. Esc on the list closes the frontend, and it opens again by itself.

**The games.** With `.shots/video/demo.tar` (the sample library copied from the cabinet by `tools/video/render.sh library IP`), the emulator has those games with snap, box, logo, marquee and video. Without it, a small sample with names only; the frontend's auto-scrape fetches the art from the internet, as on the cabinet. The library lives in the `fliperos-fe-emulator-home` Docker volume, built once.

Opening a game does not run any emulator. The launcher (`tools/fe-emulator/fake-run`) writes the command the cabinet would run to the log and returns to the frontend after 3 seconds.

**The code.** The frontend is read from the repository every time it opens. After changing it, press Esc on the list and the change is there.

**Lobbies on the network.** The emulator shows the lobbies that the cabinets on the same network have open, at the top of the list, as on a cabinet ([Linked cabinets](Linked-cabinets.md)). Each cabinet broadcasts its presence over UDP 55436. Docker forwards that port to `tools/fe-emulator/lan-relay.py`, which writes the table the frontend reads (`FLIPEROS_LINK_FAKE`).

A lobby game that the emulator's library does not have gets an empty file in that system's folder, so its row shows up. `run.sh log` prints each cabinet, its IP and its lobby (game, slot, players).

The emulator only watches. It does not announce itself, and every cabinet's address becomes `192.0.2.1`, an address that does not exist, so a JOIN from the emulator can never take a seat in a real lobby. If no cabinet shows up, Windows may be blocking UDP 55436: allow Docker Desktop in the firewall.

## Website

The project website lives in [`website/`](https://github.com/juniorterin/fliperOS/tree/main/website) (Next.js, server-rendered, English and Portuguese). `npm run dev` inside the folder serves it locally; the `Dockerfile` there builds the standalone server that Coolify (or any Docker host) runs on port 3000. Its README has the details.

## Updates between versions

FliperOS updates (without a new ISO) and how they line up with a release: [Publishing updates](Publishing-updates.md).

## Writing the wiki

The pages live in `docs/wiki`, one file per page, flat (the GitHub wiki has no folders). `bash tools/wiki-publish.sh`, with no arguments, publishes them; `tools/render-docs.py --output fliperos-doc.html` makes the single-file HTML.

- **Index pages and subpages.** A subject with a lot to say gets an index page (a short intro and a table of its subpages) and one page per part. The `_Sidebar.md` lists the top pages without indentation and the subpages under them; `Home.md` lists every page; the READMEs link every top page. `DocsTests` checks all three.
- **Each page:** what it is and where it is in the menu, in a sentence or two; a picture; the sections a player needs (setting up, using, options); `## Problems` when there are any; `## How it works` at the end, with the paths, services and files; a "See also" line.
- **Text:** short paragraphs (up to about 420 characters), `##`/`###` headings and no H1, menu paths in bold (**Setup > Games > Downloader**, **System > Setup** in the web panel), British English. No history ("until update 58", dates): that is the CHANGELOG. Commands use `sed`, not an editor: the cabinet has none in the terminal.
- **Links** between pages point to the file, `Page.md` or `Page.md#heading`, as in [Commands](Commands.md); the publish script drops the `.md`. An anchor must exist: `DocsTests` checks every `Page#heading` used by the wiki, the READMEs, the web panel and the website. When a section moves to another page, leave an `<a id="old-anchor"></a>` on the old page, since cabinets that don't update keep their old links.
- **Pictures** are `<img src="https://raw.githubusercontent.com/juniorterin/fliperOS/main/...">`, from `website/public/screenshots`, `docs/telegram/img` or `docs/img`. A 640x240 screen is shown at 4:3.
