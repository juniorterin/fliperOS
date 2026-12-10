Once a day, every FliperOS cabinet sends an anonymous **usage report** to the project's server. It tells which versions, video cards, monitors, controllers, emulators and games are used, and how fast each game runs on each card, so the work goes where it matters. It is on by default.

## Turning it off

- **Setup > System > Usage report**, or
- the web panel: **Settings > System > Usage report**.

Turned off, nothing is sent, the games are no longer recorded, and whatever was waiting to go is deleted. The setting is `usage_report=0` in `/etc/fliperos/fliperos.conf`.

## What goes

| Part | Content |
| --- | --- |
| **Install** | A random id made by the cabinet (a new one when the disk is cloned or reinstalled: it follows the machine-id), the FliperOS version, update level, the ISO's level and a held version |
| **Machine** | The sha256 of the factory address of the machine's own network card (built in, wired before Wi-Fi, never a USB one; the board's UUID when there is no card), **never the address itself**. It makes the system installed again on the same machine count as the same cabinet. The server keeps only an HMAC of it |
| **Hardware** | Video card(s) and driver, CPU, memory |
| **Video** | Monitor type, frequency, boot resolution, orientation, connector; the monitor's maker and model from its EDID, **never its serial number** |
| **Controllers** | Name, USB code, USB or Bluetooth |
| **Storage** | Where the ROMs are (internal disk, USB, Batocera disk, network folder), the disk's size and free space, how many games each system has |
| **Extras** | The optional emulators installed, how many custom games |
| **Features** | The frontend, and whether the Matchmaker, cloud backup, web panel, light gun, Pixelcade/ZeDMD and Bluetooth are in use |
| **Games** | The games played since the last report: times, minutes, and the speed (FPS against the screen's rate) |
| **Days** | The days the cabinet was on |

## What never goes

- the cabinet's name, your name, passwords;
- your files or their names (only each game's name);
- the IP address: the server reads the country through Cloudflare and keeps no address.

The games are summed per day on the server, without the cabinet's id. An install that stops sending leaves the data after 400 days. The full policy is on the site: [Privacy](https://fliperos.juniorter.in/en/privacy).

## Seeing it

`fliperos-report show` prints the report that would go (JSON) and sends nothing:

```
sudo /opt/fliperos/bin/fliperos-report show
```

`sudo /opt/fliperos/bin/fliperos-report send --now` sends it now.

## How it works

- **When:** `fliperos-report.service` runs at every boot, after the first screen and the update check (`fliperos-setup --services-late`). It sends at most one report every 20 hours, and keeps what did not go for the next boot.
- **The games:** `fliperos-playlog` runs next to every game that `fliperos-kms-run` and `fliperos-x11-run` open, so it counts the games of every frontend, the web panel, the Matchmaker and the boot game. It writes one line per game to `~/.local/share/fliperos/report/plays.jsonl`.
- **The speed:** the video layers write the screen's refresh rate next to the FPS in `$XDG_RUNTIME_DIR/fliperos-fps`, and `fliperos-playlog` compares the two. A game they do not see keeps its time without the FPS.
- **The server:** `GET /v1/usage` on the [Matchmaker](Matchmaker.md) server (`server/matchmaker/matchmaker/usage.py`). The numbers appear in the project's admin area.
