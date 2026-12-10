"""Os jogos com DMD dinamico: os que o ArcadeDMD (config/fliperos-arcadedmd)
conhece, com uma cena dele no marquee de LED. O selo DMD do frontend e do
Matchmaker (feview.play_chips, o sdk/pixel/view.js pelo fliperos-ui).

A lista (um romset por linha) e a que o fliperos-arcadedmd grava a cada
download do ArcadeDMD; so existe com ele baixado, o que so acontece com um
ZeDMD ou um Pixelcade instalado. Desligado no Setup > Marquee, nenhum jogo."""
import os
import time

GAMES = os.environ.get("ARCADEDMD_GAMES", "/home/fliperos/arcadedmd/.fliperos-games")
CONF = os.environ.get("FLIPEROS_CONF", "/etc/fliperos/fliperos.conf")
CHECK = 5.0                # segundos entre uma olhada e outra nos arquivos

_state = {"at": -CHECK, "key": None, "games": frozenset()}


def _mtime(path):
    try:
        return os.stat(path).st_mtime
    except OSError:
        return None


def _enabled():
    value = "on"
    try:
        with open(CONF, encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.startswith("marquee_arcadedmd="):
                    value = line.split("=", 1)[1].strip()
    except OSError:
        pass
    return value != "off"


def games():
    """Os romsets com DMD dinamico agora (relidos a cada CHECK s, so quando
    a lista ou o fliperos.conf mudam)."""
    now = time.monotonic()
    if now - _state["at"] >= CHECK:
        _state["at"] = now
        key = (_mtime(GAMES), _mtime(CONF))
        if key != _state["key"]:
            _state["key"] = key
            names = set()
            if key[0] is not None and _enabled():
                try:
                    with open(GAMES, encoding="utf-8", errors="replace") as f:
                        names = {line.strip() for line in f if line.strip()}
                except OSError:
                    names = set()
            _state["games"] = frozenset(names)
    return _state["games"]


def has_dmd(game):
    """O jogo (ou o pai dele, num clone) tem uma cena do ArcadeDMD."""
    known = games()
    if not known or not game:
        return False
    return any(n and n in known for n in (game.get("Name"), game.get("CloneOf")))
