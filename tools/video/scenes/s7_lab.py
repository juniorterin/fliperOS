# Cena 7: o modo lab (Setup > System > Lab mode), para o EP28. Nao e ligado no
# gabinete para o video: o endereco de verdade da um terminal root a quem o
# tiver, e o video e publico. As telas e os textos sao os do Setup
# (screen_lab em screens/setup-menu.sh, os passos do config/fliperos-lab
# start --progress), com um endereco de mentira no formato do Cloudflare
# Quick Tunnel.

import widgets as W

URL = "https://sample-video-only-words.trycloudflare.com/lab?key=7f3c9a1e"


def mark(R, name):
    print("mark %.2f %s" % (R.frames / 30, name), flush=True)


def system_menu(default, lab):
    return W.Menu("System", [
        ("latency", "Latency", "Standard or low latency mode, and a check of this computer."),
        ("services", "Services", "SSH, network share, Wi-Fi: at boot, after boot or off."),
        ("quirks", "Quirks (USB device fixes)", "Kernel fixes for a USB device read wrong: encoders, guns, disks."),
        ("password", "Password", "The password of the fliperos user: login, SSH and network share."),
        ("cabinetname", "Cabinet name", "The name the other cabinets see in party and link play."),
        ("update", "System Update", "The FliperOS updates and the updates of all packages."),
        ("version", "FliperOS version", "Choose the update to use: an earlier one or the newest."),
        ("whatsnew", "What's new", "The changelog of each FliperOS version and the updates installed."),
        ("debug", "Debug mode (off)", "Show boot and emulator messages on screen to find a problem."),
        ("lab", "Lab mode (%s)" % lab, "Remote help: a temporary internet address to this cabinet."),
        ("usage", "Usage report (on)", "An anonymous report once a day for the FliperOS statistics."),
        ("oscr", "Cartridge reader (OSCR)", "The firmware that lets the frontend read cartridges over USB."),
        ("splash", "Splash screen", "The boot screen theme, with a preview."),
        ("return", "Return", "Back to Setup."),
    ], default)


def script(R):
    R.zoom = True
    R.ctx["status"] = "192.168.1.241 - 6%"
    R.bg("water")
    R.push(system_menu("latency", "off"), 1.8)
    mark(R, "menu")
    R.keys(" ".join(["right"] * 9), 0.28)
    R.wait(1.6)
    mark(R, "ask")
    R.key("enter", 0.2)
    R.push(W.YesNo("Lab mode", [
        "Open the web panel of this cabinet on a temporary internet address, for someone helping you from far "
        "away (a FliperOS developer)? Whoever has the address sees the cabinet and gets a root terminal, "
        "without your password. It ends by itself after 4 hours, at power off, or here."], "no"), 7.5)
    R.key("left", 1.0)
    R.key("enter", 0.2)
    mark(R, "start")
    steps = [("Lab mode", "run")]
    bar = W.Progress("Lab mode", steps, 10, "Downloading cloudflared")
    R.replace(bar, 1.6)
    bar.pct, bar.msg = 50, "cloudflared installed"
    R.wait(1.0)
    bar.pct, bar.msg = 60, "Opening the tunnel"
    R.wait(2.2)
    bar.pct, bar.msg, steps[0] = 100, "Lab mode is on", ("Lab mode", "done")
    R.wait(0.8)
    mark(R, "url")
    R.replace(W.Message("Lab mode", ["Send this address to who is helping you:", "", URL, "",
                                     "To copy it: the web panel (http://fliperos.local), Settings > Lab mode."]),
              7.0)
    R.key("enter", 0.2)
    R.pop(0.2)
    R.replace(system_menu("lab", "on"), 2.4)
    mark(R, "off")
    R.key("enter", 0.2)
    R.push(W.YesNo("Lab mode", [
        "Lab mode is on until 19:42. The address:\n\n%s\n\nTurn it off? The address stops working." % URL],
        "no"), 4.5)
    R.key("left", 0.8)
    R.key("enter", 0.2)
    R.replace(W.Message("Lab mode", ["Lab mode is off: the address no longer works."]), 3.0)
    R.key("enter", 0.2)
    R.pop(0.2)
    R.replace(system_menu("lab", "off"), 2.0)
    mark(R, "end")
