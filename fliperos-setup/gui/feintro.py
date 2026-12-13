# O video de abertura do frontend: toca com o frontend ja carregado, logo
# antes da abertura (a TV ligando e o guia), para a tela seguinte vir sem
# espera. No classico (fliperos-frontend) ele toca na janela (play_window); nos
# temas em HTML o SDK o poe por cima da pagina (fliperos.intro, servido pelo
# gui/fliperos-ui). O Tab > Frontend options > INTRO VIDEO dos dois le e grava
# aqui. Os ajustes sao os do Setup > Frontend > Intro video
# (lib/launcher.sh intro_*), no fliperos.conf: intro_video=on|off,
# intro_video_file (o nome de um video da pasta; vazio, um ao acaso) e
# intro_video_volume. O frontend roda como a pessoa e o fliperos.conf e do
# root: grava pelo "sudo -n fliperos-setup --setting", como o painel web.
#
# Um tema em HTML pode trazer o proprio video (o "intro" do theme.json,
# config/fliperos-theme): com o video de abertura ligado, o do tema escolhido
# toca no lugar do da pasta.
import os
import random
import shutil
import subprocess
import threading

CONF = os.environ.get("FLIPEROS_CONF", "/etc/fliperos/fliperos.conf")
FOLDER = os.environ.get("FLIPEROS_INTRO_DIR", os.path.expanduser("~/media/fliperos-intro"))
LAST = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "fliperos-intro.last")
SETUP = os.environ.get("FLIPEROS_SETUP_BIN", "/usr/local/bin/fliperos-setup")
THEME_TOOL = os.environ.get("FLIPEROS_THEME_TOOL", "/opt/fliperos/bin/fliperos-theme")
ENGINE_TOOL = os.environ.get("FLIPEROS_UI_ENGINE_TOOL", "/opt/fliperos/bin/fliperos-ui-engine")
EXTS = (".mp4", ".mkv", ".webm", ".avi", ".mov", ".flv", ".mpg", ".mpeg", ".m4v")


def read_conf(path=None):
    cfg = {}
    try:
        with open(path or CONF, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    cfg[key.strip()] = value.strip()
    except OSError:
        pass
    return cfg


def videos(folder=None):
    folder = folder or FOLDER
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    return sorted(n for n in names if n.lower().endswith(EXTS) and os.path.isfile(os.path.join(folder, n)))


def current(cfg=None, folder=None):
    """off, random ou o nome do video escolhido."""
    cfg = read_conf() if cfg is None else cfg
    if cfg.get("intro_video") != "on":
        return "off"
    name = cfg.get("intro_video_file", "")
    return name if name in videos(folder) else "random"


def choices(folder=None):
    """A ordem de esquerda e direita no Tab: desligado, ao acaso, os da pasta."""
    return ["off", "random"] + videos(folder)


def step(choice, d, folder=None):
    """A proxima (d=1) ou a anterior (d=-1) da lista, em volta."""
    opts = choices(folder)
    i = opts.index(choice) if choice in opts else 0
    return opts[(i + d) % len(opts)]


def label(choice):
    """O valor para a linha do Tab."""
    if choice in ("off", "random"):
        return choice.upper()
    return os.path.splitext(choice)[0].upper()


def say(choice):
    """O aviso ao trocar."""
    return "INTRO VIDEO OFF" if choice == "off" else "INTRO VIDEO: " + label(choice)


def settings_for(choice):
    """As chaves do --setting de uma escolha (o nome como o --settings o da:
    sem ; = |)."""
    if choice == "off":
        return [("intro_video", "off")]
    value = "random" if choice == "random" else choice.translate(str.maketrans(";=|", "___"))
    return [("intro_video", "on"), ("intro_video_file", value)]


def save(choice, wait=False):
    """Grava a escolha (no fundo: o sudo e o Setup levam um instante)."""
    def run():
        for key, value in settings_for(choice):
            try:
                subprocess.run(["sudo", "-n", SETUP, "--setting", key, value], stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            except (OSError, subprocess.SubprocessError):
                return
    if wait:
        run()
    else:
        threading.Thread(target=run, daemon=True).start()


def load_theme_tool(path=None):
    import importlib.machinery
    import importlib.util
    loader = importlib.machinery.SourceFileLoader("fliperos_theme_tool", path or THEME_TOOL)
    spec = importlib.util.spec_from_loader("fliperos_theme_tool", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def engine():
    try:
        return subprocess.run([ENGINE_TOOL], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def theme_video(part, tool=None, web=None):
    """O video do tema escolhido para a parte (frontend ou matchmaker), so
    com as telas em HTML; None sem ele."""
    if part not in ("frontend", "matchmaker"):
        return None
    if not (engine() == "web" if web is None else web):
        return None
    try:
        found = (tool or load_theme_tool()).resolve(part)
    except Exception:
        return None
    if not found:
        return None
    man = found[0]
    rel = man.get("intro")
    path = os.path.join(man.get("path", ""), rel) if rel else None
    return path if path and os.path.isfile(path) else None


def pick(cfg, folder=None, last_file=None):
    """O caminho do video da pasta a tocar, ou None (pasta vazia)."""
    folder = folder or FOLDER
    last_file = last_file or LAST
    found = videos(folder)
    if not found:
        return None
    name = cfg.get("intro_video_file", "")
    if name not in found:
        try:
            with open(last_file, encoding="utf-8") as f:
                last = f.read().strip()
        except OSError:
            last = ""
        pool = [n for n in found if n != last] or found
        name = random.choice(pool)
        try:
            os.makedirs(os.path.dirname(last_file), exist_ok=True)
            with open(last_file, "w", encoding="utf-8") as f:
                f.write(name + "\n")
        except OSError:
            pass
    return os.path.join(folder, name)


def volume(cfg):
    try:
        return max(0, min(100, int(cfg.get("intro_video_volume", "100"))))
    except ValueError:
        return 100


def state(part=None, folder=None, tool=None, web=None):
    """O que o Tab dos temas em HTML recebe: a escolha, o valor da linha e se
    o tema tem o proprio video."""
    choice = current(folder=folder)
    return {"choice": choice, "label": label(choice),
            "theme": bool(part and choice != "off" and theme_video(part, tool, web))}


def chosen(part=None, cfg=None, tool=None, web=None, folder=None, last_file=None):
    """O video a tocar agora (o do tema, se ele tem um, ou o da pasta), ou
    None: desligado ou sem video."""
    cfg = read_conf() if cfg is None else cfg
    if cfg.get("intro_video") != "on":
        return None
    try:
        os.makedirs(folder or FOLDER, exist_ok=True)
    except OSError:
        pass
    video = theme_video(part, tool, web) if part else None
    return video or pick(cfg, folder, last_file)


# ── O video na janela do frontend classico ──
# Toca na janela que o frontend ja abriu, com tudo carregado, logo antes da
# abertura (a TV ligando e o guia): quando ele acaba, a tela seguinte vem no
# quadro seguinte, sem preto no meio. Como o video de preview (gui/fevideo.py):
# o ffmpeg decodifica em quadros RGB do tamanho da janela, num pipe, no ritmo
# do proprio video (-re), e manda o som para o ALSA. O video cabe inteiro, sem
# esticar (barras pretas onde sobra): o CRT e 4:3 mesmo num modo de pixel largo
# (640x240); so uma tela de 600 linhas ou mais tem pixel quadrado.
FFMPEG = os.environ.get("FLIPEROS_FFMPEG", "ffmpeg")
NO_FRAME = 10.0       # s sem nenhum quadro: o video nao abre, desiste
SKIP_GUARD = 0.3      # s do comeco em que um botao ainda apertado nao pula


def fit_filter(w, h):
    """O -vf que poe o video inteiro em w x h sem esticar: a conta num
    quadro de pixel quadrado com a proporcao da tela (4:3 no CRT, 3:4 de
    pe) e, por fim, a largura de verdade do modo."""
    if h >= 600:
        sw = w                                     # monitor moderno: pixel quadrado
    else:
        sw = round(h * 4 / 3) if w >= h else round(h * 3 / 4)
    sw += sw % 2
    return ("scale=%d:%d:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            "pad=%d:%d:(ow-iw)/2:(oh-ih)/2,scale=%d:%d,setsar=1" % (sw, h, sw, h, w, h))


def command(path, w, h, vol):
    cmd = [FFMPEG, "-nostdin", "-loglevel", "quiet", "-re", "-i", path, "-map", "0:v:0",
           "-vf", fit_filter(w, h), "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]
    if vol > 0:
        cmd += ["-map", "0:a:0?"] + (["-af", "volume=%.2f" % (vol / 100.0)] if vol < 100 else []) + [
            "-f", "alsa", os.environ.get("FLIPEROS_VIDEO_AUDIO", "default")]
    return cmd


class Stream:
    """O ffmpeg e o ultimo quadro que ele mandou."""

    def __init__(self, path, w, h, vol):
        self.path, self.w, self.h, self.vol = path, w, h, vol
        self.frame = None
        self.count = 0
        self.done = False
        self.proc = None
        self.launch()
        threading.Thread(target=self.read, daemon=True).start()

    def launch(self):
        try:
            self.proc = subprocess.Popen(command(self.path, self.w, self.h, self.vol), stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        except OSError:
            self.proc = None

    def read(self):
        size = self.w * self.h * 3
        while self.proc:
            data = self.proc.stdout.read(size)
            if not data or len(data) < size:
                # Nenhum quadro com o som pedido: um video sem faixa de som
                # deixa a saida do ALSA sem stream e o ffmpeg desiste de tudo
                # (como no gui/fevideo.py). De novo, so a imagem.
                if not self.count and self.vol > 0 and not self.done:
                    self.vol = 0
                    self.launch()
                    continue
                break
            self.frame = data
            self.count += 1
        self.done = True

    def stop(self):
        self.done = True
        proc, self.proc = self.proc, None
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                proc.kill()


def play_window(pg, window, path, vol, poll):
    """Toca o video na janela ate o fim, ate um botao (poll() devolve as
    acoes apertadas) ou, sem nenhum quadro, ate NO_FRAME. Nao apaga a janela
    no fim: quem chamou desenha a tela seguinte logo depois."""
    import time
    if not shutil.which(FFMPEG):
        return
    w, h = window.get_size()
    stream = Stream(path, w, h, vol)
    start = time.monotonic()
    shown = 0
    clock = pg.time.Clock()
    try:
        while True:
            if poll() and time.monotonic() - start > SKIP_GUARD:
                break
            if stream.count != shown and stream.frame:
                shown = stream.count
                window.blit(pg.image.frombuffer(stream.frame, (w, h), "RGB"), (0, 0))
                pg.display.flip()
            if stream.done and stream.count == shown:
                break
            if not stream.count and time.monotonic() - start > NO_FRAME:
                break
            clock.tick(120)
    finally:
        stream.stop()
