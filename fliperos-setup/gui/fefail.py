"""O jogo nao abriu: o que o log do emulador diz (gui/fliperos-frontend e
gui/fliperos-ui, depois de cada jogo).

Os lancadores (config/fliperos-kms-run, config/fliperos-x11-run) zeram o log
do programa a cada jogo (/opt/fliperos/logs/<programa>.log): o que esta nele
e desta partida. Um erro conhecido (KNOWN) vira duas frases simples, o que
aconteceu e o que tentar; o emulador que fecha com erro logo no comeco, sem
um erro conhecido, tem as frases gerais. O log inteiro fica no painel web
(System > Logs), pelo QR code da janela (feview.draw_gamefail)."""
import os
import re
import socket
import subprocess

LOGS = os.environ.get("FLIPEROS_LOGS", "/opt/fliperos/logs")
QRENCODE = os.environ.get("FLIPEROS_QRENCODE", "qrencode")
WEB_PORT = os.environ.get("FLIPEROS_WEB_PORT", "8081")
KMS_RUN, X11_RUN = "fliperos-kms-run", "fliperos-x11-run"
# Fechar antes disto, com erro, e "nao abriu" (depois, quem fechou foi a pessoa).
QUICK = 20.0
# As linhas do log que o LOG da janela mostra (as ultimas), e as letras de
# cada linha da tela (a pagina do LOG: 292 pixels da fonte pequena).
TAIL = 200
LOG_COLS = 73

# Os erros conhecidos: (o padrao no log, o que aconteceu, o que tentar, vale
# a qualquer hora). Os da ROM do RetroArch valem mesmo com o jogo aberto um
# tempo: o RetroArch fica no core vazio, e a pessoa sai dele quando quer.
GAME_FILE = ("THE GAME FILE COULD NOT BE READ", ("ANOTHER VERSION OF THE GAME,", "OR ANOTHER ROM FILE"))
KNOWN = (
    (r"Could not read content file|Failed to load content|No content, starting dummy core|"
     r"Failed to extract content", GAME_FILE, True),
    (r"Failed to open libretro core|Frontend is built for dynamic libretro cores",
     ("THE EMULATOR CORE DID NOT LOAD", ("OPEN THE GAME AGAIN: THE CORE IS", "DOWNLOADED ONCE MORE")), True),
    (r"required files are missing",
     ("FILES OF THE GAME ARE MISSING", ("A ROMSET FOR THIS MAME VERSION,", "WITH THE PARENT AND THE BIOS")), True),
    (r"[Uu]nknown (system|machine|game)|is not a valid (game|machine)|romset is unknown",
     ("THIS EMULATOR DOES NOT KNOW THE GAME", ("THE ROM NAME OF THIS EMULATOR'S", "VERSION, OR ANOTHER EMULATOR")), True),
    (r"(BIOS|bios)[^\n]*(not found|missing|could not)|(missing|cannot find|could not find)[^\n]*(BIOS|bios)",
     ("THE BIOS IS MISSING", ("DOWNLOAD THE BIOS IN THE SETUP,", "OR PUT IT IN ~/BIOS")), False),
    (r"^Not installed: ",
     ("THE EMULATOR IS NOT INSTALLED", ("INSTALL IT IN THE SETUP, OR OPEN", "THE GAME AGAIN TO INSTALL IT")), True),
    (r"Segmentation fault|core dumped|Aborted|Illegal instruction|Fatal error|Traceback \(most recent",
     ("THE EMULATOR CRASHED", ("OPEN THE GAME AGAIN; IF IT REPEATS,", "SEND THE LOG WITH THE CODE")), False),
)
GENERAL = ("THE EMULATOR CLOSED WITH AN ERROR", ("THE LOG HAS THE REASON: SCAN", "THE CODE OR PRESS LOG"))
# Uma linha de erro qualquer (a que a janela cita, sem um erro conhecido).
ERRORISH = re.compile(r"error|fatal|failed|could not|cannot|missing|not found", re.I)
# As linhas do RetroAchievements, em qualquer emulador (check).
ACHIEVEMENTS = re.compile(r"rcheevos|retroachievements|achievement", re.I)


def log_name(argv):
    """O nome do log do jogo (sem .log), pelo lancador: o fliperos-kms-run
    grava o do programa; o fliperos-x11-run, o do programa ou o do jogo custom
    (--app custom_*). Outro comando: None."""
    argv = list(argv or ())
    if not argv:
        return None
    first = os.path.basename(argv[0])
    if first == KMS_RUN and len(argv) > 1:
        return os.path.basename(argv[1])
    if first == X11_RUN:
        rest, app = argv[1:], ""
        while rest and rest[0] in ("--mode", "--app", "--wine"):
            if rest[0] == "--wine":
                rest = rest[1:]
                continue
            if rest[0] == "--app" and len(rest) > 1:
                app = rest[1]
            rest = rest[2:]
        if app.startswith("custom_"):
            return app
        return os.path.basename(rest[0]) if rest else None
    return None


def read_log(name, since, logs=None):
    """As linhas do log desta partida (gravado depois de since, um time.time()),
    ou None."""
    if not name or "/" in name:
        return None
    path = os.path.join(logs or LOGS, name + ".log")
    try:
        if os.path.getmtime(path) < since - 1:
            return None
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()
    except OSError:
        return None


def check(argv, since, played, rc, stopped=False, logs=None):
    """O que dizer de um jogo que nao abriu, ou None. since: quando abriu
    (time.time()); played: quantos segundos ficou aberto; rc: o codigo de
    saida; stopped: quem fechou foi o frontend (o atalho de sair, o tempo do
    modo comercial), e um codigo de erro nao conta. Devolve {log, line, what,
    try}: o nome do log, a linha do erro, e as frases."""
    name = log_name(argv)
    lines = read_log(name, since, logs)
    if lines is None:
        return None
    # As linhas do RetroAchievements falam do site, nao do emulador: um jogo
    # que ele nao conhece ("Load failed (-29): Unknown game", uma traducao)
    # abre e joga, e virava "THIS EMULATOR DOES NOT KNOW THE GAME" ao fechar.
    # Cada emulador marca do seu jeito: [RCHEEVOS] (RetroArch),
    # [RetroAchievements] (Dolphin), "Achievements:" (PCSX2, DuckStation...).
    lines = [ln for ln in lines if not ACHIEVEMENTS.search(ln)]
    quick = played < QUICK
    for pattern, (what, tries), any_time in KNOWN:
        if not (any_time or quick):
            continue
        rx = re.compile(pattern, re.M)
        hit = next((ln for ln in lines if rx.search(ln)), None)
        if hit is not None:
            return {"log": name, "line": hit.strip(), "what": what, "try": list(tries)}
    if quick and not stopped and rc not in (None, 0):
        hit = next((ln for ln in reversed(lines) if ERRORISH.search(ln)), None)
        if hit is None:
            hit = next((ln for ln in reversed(lines) if ln.strip()), "")
        return {"log": name, "line": hit.strip(), "what": GENERAL[0], "try": list(GENERAL[1])}
    return None


def address():
    """O endereco deste gabinete na rede (o de saida), ou None."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))          # (UDP: nada sai, so escolhe a rota)
        ip = s.getsockname()[0]
    except OSError:
        ip = None
    finally:
        s.close()
    return None if not ip or ip.startswith("127.") else ip


def log_url(name, ip=None):
    """A pagina do log no painel web (System > Logs, ja nele), ou None sem rede."""
    ip = ip or address()
    return "http://%s:%s/#system/logs/%s" % (ip, WEB_PORT, name) if ip and name else None


def qr_rows(text):
    """O QR code do texto: as linhas da matriz ("1" e o modulo escuro), sem
    margem; [] sem o qrencode."""
    if not text:
        return []
    try:
        out = subprocess.run([QRENCODE, "-t", "ASCII", "-m", "0", text], capture_output=True, text=True,
                             timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    rows = [r.replace("##", "1").replace("  ", "0") for r in out.splitlines() if r.strip()]
    return [r for r in rows if set(r) <= {"0", "1"}]


def fold(line, cols=None):
    """Uma linha do log nas linhas da tela (a fonte pequena tem 4 pixels por
    letra, sempre): quebrada, nunca cortada; a continuacao entra 2 letras."""
    cols = cols or LOG_COLS
    out = []
    while len(line) > cols:
        out.append(line[:cols])
        line = "  " + line[cols:]
    out.append(line)
    return out


def spec(fail, game_title, logs=None):
    """O que a janela desenha: as frases, o titulo, o QR do log e o fim dele
    (o LOG), ja quebrado nas linhas da tela. As aspas viram apostrofo (a
    fonte pequena nao tem ")."""
    url = log_url(fail["log"])
    tail = read_log(fail["log"], 0, logs) or []
    rows, at = [], None
    for ln in tail[-TAIL:]:
        if at is None and ln.strip() == fail["line"]:
            at = len(rows)            # (o LOG abre nela: a linha do erro)
        rows += fold(ln.replace('"', "'").expandtabs(4).rstrip())
    return dict(fail, title=game_title or "", url=url or "", qr=qr_rows(url),
                line=fail["line"].replace('"', "'"), tail=rows, at=at)


def log_top(spec, rows):
    """A primeira linha da pagina LOG ao abrir: a do erro com 3 antes, ou o fim."""
    last = max(0, len(spec.get("tail") or ()) - rows)
    at = spec.get("at")
    return last if at is None else max(0, min(last, at - 3))
