"""Retorno haptico (vibracao) nos controles modernos: o gabinete "responde" ao
que a pessoa faz no menu, nos frontends e ao abrir e fechar um jogo.

Um so lugar para os padroes (PATTERNS) e para as duas maneiras de tocar:

  Pad / pads()   o evdev direto (force feedback FF_RUMBLE), sem dependencias:
                 o fliperos-haptic (abrir/fechar frontend e jogo), o
                 fliperos-padkeys (o menu do Setup).
  HidPad         o controle que o kernel nao faz vibrar (hid-generic, sem
                 FF_RUMBLE) mas que tem no descritor HID o relatorio de
                 vibracao (pagina PID, Magnitude): o 8BitDo Ultimate 2 por
                 Bluetooth. Escreve no hidraw dele; open_pad() escolhe.
  Buzzer         o pygame do frontend (Joystick.rumble), no controle que a
                 pessoa esta usando.

So controles de verdade entram: joypad (botao de sul, sem ser mouse) que
anuncia FF_RUMBLE. Volante (tem o centramento), pistola, painel de
arcade e teclado nao vibram. Nada vibra com haptic=off.

haptic= do /etc/fliperos/fliperos.conf (ou FLIPEROS_HAPTIC):
  on (o padrao) | low (metade da forca) | high | off
"""
import fcntl
import glob
import math
import os
import re
import struct
import threading
import time

CONF = os.environ.get("FLIPEROS_CONF", "/etc/fliperos/fliperos.conf")

# Cada passo: (atraso ms, duracao ms, forte, fraco). O motor "forte" e o
# grave, de baixa frequencia; o "fraco" e o agudo. Valores de 0 a 65535.
# Pulsos curtos (menos de ~40 ms) nao se sentem: o kernel atualiza o rumble a
# cada 50 ms e o motor leva dezenas de ms para girar, entao chegam fracos e
# atrasados. Por isso os dois motores juntos, 45 ms ou mais, e os passos de um
# padrao separados por 100 ms ou mais. Todos os passos sobem de uma vez, cada
# um com o proprio atraso (o kernel guarda 16 efeitos por controle: ate 4).
PATTERNS = {
    # Andar numa lista: um clique seco.
    "tick": ((0, 45, 0x5000, 0x9000),),
    # Trocar de sistema/aba: mais cheio.
    "step": ((0, 60, 0x7000, 0xb000),),
    # Aceitar (botao 1, Start): um toque firme.
    "select": ((0, 80, 0xa000, 0xc000),),
    # Voltar (botao 2): dois cliques, "desfazendo".
    "back": ((0, 45, 0x5000, 0x9000), (110, 45, 0x5000, 0x9000)),
    # Algo abre (frontend, menu): sobe, de leve a firme.
    "open": ((0, 70, 0x3000, 0x4000), (100, 70, 0x5000, 0x6000), (200, 110, 0x9000, 0x8000)),
    # Algo fecha: desce, de firme a leve (o inverso).
    "close": ((0, 110, 0x9000, 0x8000), (140, 70, 0x5000, 0x6000), (240, 60, 0x3000, 0x4000)),
    # O jogo comeca: sobe e termina num baque.
    "start": ((0, 80, 0x4000, 0x5000), (110, 80, 0x6000, 0x7000), (220, 160, 0xe000, 0xa000)),
    # O jogo terminou (fechado de proposito): o baque se desfaz em dois ecos.
    "end": ((0, 160, 0xe000, 0x8000), (220, 90, 0x7000, 0x5000), (340, 70, 0x3000, 0x2000)),
    # O jogo caiu logo depois de abrir, ou o que foi pedido nao da: tres trancos.
    "error": ((0, 90, 0xc000, 0xc000), (160, 90, 0xc000, 0xc000), (320, 90, 0xc000, 0xc000)),
    # A ficha: um estalo agudo e um grave.
    "coin": ((0, 50, 0, 0xc000), (90, 70, 0xa000, 0x4000)),
}

# Um jogo que fecha antes disto, depois de abrir, provavelmente nao abriu:
# o aviso e o de erro, e nao o de fim.
CRASH_SECONDS = 6.0
# Dois tiques seguidos mais perto que isto viram um so (segurando o direcional
# a lista anda mais rapido do que a mao sente).
MIN_GAP = 0.06

EV_KEY, EV_FF = 0x01, 0x15
FF_RUMBLE, FF_AUTOCENTER = 0x50, 0x61
BTN_LEFT, BTN_SOUTH = 0x110, 0x130
FF_EFFECT_SIZE = 48           # struct ff_effect no x86_64
WHEEL_NAME = re.compile(rb"wheel|racing|driving|steering|formula", re.I)
EVENT = struct.Struct("llHHi")


def level(env=None):
    """A forca pedida (0 = desligado): haptic= do fliperos.conf."""
    value = (env if env is not None else os.environ.get("FLIPEROS_HAPTIC", "")).strip().lower()
    if not value:
        try:
            with open(CONF) as f:
                for line in f:
                    if line.startswith("haptic="):
                        value = line.split("=", 1)[1].strip().lower()
        except OSError:
            pass
    return {"off": 0.0, "0": 0.0, "no": 0.0, "false": 0.0, "low": 0.5, "high": 1.5}.get(value, 1.0)


def _ramp(start, end, n, ms=70, gap=80, motor="both"):
    """n passos de forca indo de start a end (0 a 65535) no(s) motor(es)."""
    out = []
    for i in range(n):
        v = int(start + (end - start) * i / max(1, n - 1))
        out.append((i * gap, ms, v if motor in ("both", "strong") else 0, v if motor in ("both", "weak") else 0))
    return tuple(out)


# A biblioteca para experimentar (fliperos-haptic list | demo | NOME): tipos de
# vibracao que nenhum evento usa ainda. Ate 12 passos (o kernel guarda 16).
PRESETS = {
    # Os dois motores, um de cada vez e juntos.
    "left-motor": ((0, 400, 0xc000, 0),),
    "right-motor": ((0, 400, 0, 0xc000),),
    "both-motors": ((0, 400, 0xc000, 0xc000),),
    # Esquerdo e direito alternando: mostra que sao dois.
    "alternate": tuple((i * 130, 100, 0xc000 if i % 2 == 0 else 0, 0 if i % 2 == 0 else 0xc000) for i in range(6)),
    # Extremos.
    "thump": ((0, 300, 0xffff, 0),),
    "buzz": ((0, 300, 0, 0xffff),),
    "purr": ((0, 700, 0x2800, 0),),
    # Corpo humano e motor.
    "heartbeat": ((0, 90, 0xc000, 0x2000), (150, 80, 0x8000, 0), (750, 90, 0xc000, 0x2000), (900, 80, 0x8000, 0)),
    "engine-rev": _ramp(0x2800, 0xf000, 8, ms=90, gap=90, motor="strong"),
    "engine-idle": tuple((i * 110, 70, 0x3800 + (i % 2) * 0x1000, 0x1000) for i in range(8)),
    # Subir, descer, onda.
    "ramp-up": _ramp(0x2000, 0xffff, 8),
    "ramp-down": _ramp(0xffff, 0x2000, 8),
    "wave": tuple((i * 90, 80, int(0xe000 * abs(math.sin(i * 0.5))) + 0x1800, 0) for i in range(12)),
    # Rajadas.
    "machine-gun": tuple((i * 90, 45, 0x4000, 0xd000) for i in range(10)),
    "pulse-train": tuple((i * 140, 60, 0x8000, 0x8000) for i in range(6)),
    "knock-knock": ((0, 60, 0xc000, 0x4000), (130, 60, 0xc000, 0x4000), (330, 60, 0xc000, 0x4000), (460, 60, 0xc000, 0x4000)),
    # Impactos.
    "explosion": ((0, 220, 0xffff, 0xffff), (260, 120, 0xa000, 0x6000), (420, 100, 0x6000, 0x3000), (560, 80, 0x3000, 0x1000)),
    "sword-clash": ((0, 50, 0x4000, 0xffff), (80, 160, 0x8000, 0x4000), (280, 100, 0x3000, 0x2000)),
    "earthquake": ((0, 900, 0x6000, 0), (100, 70, 0, 0xc000), (350, 70, 0, 0xc000), (600, 70, 0, 0xc000)),
    # Avisos e respostas.
    "sonar-ping": ((0, 60, 0, 0xe000), (300, 60, 0, 0x8000), (560, 60, 0, 0x4000), (780, 60, 0, 0x2000)),
    "notification": ((0, 50, 0, 0xb000), (100, 50, 0, 0xb000), (240, 120, 0x9000, 0x6000)),
    "success": ((0, 70, 0x4000, 0x5000), (110, 70, 0x6000, 0x8000), (220, 140, 0xc000, 0xc000)),
    "fail": ((0, 140, 0xc000, 0xc000), (200, 140, 0x8000, 0x6000), (400, 220, 0x5000, 0x2000)),
    "warning": ((0, 120, 0xc000, 0xc000), (220, 120, 0xc000, 0xc000), (440, 300, 0xe000, 0x8000)),
    "sos": tuple((i * 130, 60 if i < 3 or i > 5 else 130, 0, 0xc000) for i in range(9)),
    "rain": tuple((i * 85, 40, 0, 0x5000 + (i * 37 % 5) * 0x1800) for i in range(12)),
}
ALL = dict(PATTERNS, **PRESETS)


# Os eventos que a pessoa escolhe o preset (Setup > Joysticks > Haptic events):
# o evento que o codigo dispara -> a chave haptic_CHAVE do fliperos.conf, o
# rotulo e o padrao (o preset que mais combina). Valor "off": sem vibracao.
EVENT_KEYS = {
    "tick": ("move", "Moving through items", "tick", "Menu and frontend: each item you pass."),
    "select": ("enter", "Entering an item", "select", "Menu and frontend: accepting an item."),
    "back": ("back", "Going back", "back", "Menu and frontend: leaving a screen."),
    "step": ("system", "Moving through systems", "step", "Frontend: changing system or tab."),
    "open": ("open", "Entering the frontend", "open", "A frontend opens (FliperOS, ES-DE, AttractPlus, Pegasus)."),
    "close": ("close", "Leaving the frontend", "close", "A frontend closes."),
}

# Uma dica de cada preset (a tela de escolha).
HINTS = {
    "tick": "Short dry click", "step": "Fuller click", "select": "Firm tap", "back": "Two clicks",
    "open": "Rises, light to firm", "close": "Falls, firm to light", "start": "Rises, ends in a thump",
    "end": "Thump with two fading echoes", "error": "Three hard knocks", "coin": "Sharp click and a thud",
    "left-motor": "Only the big left motor", "right-motor": "Only the small right motor",
    "both-motors": "Both motors together", "alternate": "Left and right in turn",
    "thump": "One heavy thump", "buzz": "One sharp buzz", "purr": "Long soft rumble",
    "heartbeat": "Two beats, twice", "engine-rev": "Engine revving up", "engine-idle": "Engine idling",
    "ramp-up": "Grows steadily", "ramp-down": "Fades steadily", "wave": "Swells and ebbs",
    "machine-gun": "Ten fast shots", "pulse-train": "Six even pulses", "knock-knock": "Two double knocks",
    "explosion": "Blast with a long tail", "sword-clash": "Sharp hit, ringing out",
    "earthquake": "Long rumble with jolts", "sonar-ping": "Ping with fading echoes",
    "notification": "Two blips and a tap", "success": "Three rising taps", "fail": "Three falling thuds",
    "warning": "Two alarms and a long one", "sos": "Morse S O S", "rain": "Light patter",
}


def _conf_value(key):
    """haptic_CHAVE do fliperos.conf, lido de novo se o arquivo mudou (o menu e
    o frontend ficam abertos enquanto a pessoa escolhe)."""
    try:
        stamp = os.stat(CONF).st_mtime_ns
    except OSError:
        return ""
    if _CONF_CACHE.get("stamp") != stamp or time.monotonic() - _CONF_CACHE.get("at", 0) > 5:
        values = {}
        try:
            with open(CONF) as f:
                for line in f:
                    if line.startswith("haptic_") and "=" in line:
                        k, v = line.split("=", 1)
                        values[k.strip()] = v.strip().lower()
        except OSError:
            pass
        _CONF_CACHE.update(stamp=stamp, at=time.monotonic(), values=values)
    return _CONF_CACHE["values"].get(key, "")


_CONF_CACHE = {}


def chosen(event):
    """O preset que toca neste evento: o escolhido no Setup (haptic_CHAVE),
    "off" para nenhum, ou o do proprio evento."""
    meta = EVENT_KEYS.get(event)
    if not meta:
        return event
    value = _conf_value("haptic_" + meta[0])
    return value if value == "off" or value in ALL else event


def plan_of(event, raw=False):
    """Os passos do evento; raw: o preset com este nome, sem a escolha do Setup
    (a previa e a demonstracao)."""
    return ALL.get(event if raw else chosen(event), ())


def steps(event, scale=1.0, raw=False):
    """Os passos de um padrao na forca de scale (a forca nunca passa do
    maximo); evento desconhecido, nenhum."""
    return [(d, ms, min(0xffff, int(s * scale)), min(0xffff, int(w * scale)))
            for d, ms, s, w in plan_of(event, raw)]


def duration(event, raw=False):
    return max((d + ms for d, ms, _s, _w in plan_of(event, raw)), default=0) / 1000.0


def classify(program, last):
    """O que e este comando do fliperos-kms-run/x11-run: "frontend" (um
    frontend, que abre e fecha), "game" (um jogo: o ultimo argumento e o
    arquivo dele, ou o set do GroovyMAME/Model 2) ou "" (o menu de um
    emulador, uma ferramenta: sem aviso)."""
    name = os.path.basename(program)
    if name in ("fliperos-frontend", "attractplus", "attract", "emulationstation", "es-de",
                "pegasus", "pegasus-fe") or name.startswith("custom-"):
        return "frontend"
    if name in ("groovymame", "hbgroovymame", "fliperos-model2", "fliperos-odin", "odin"):
        return "" if last.startswith("-") else "game"
    return "game" if os.path.isfile(last) else ""


# ── evdev (linux/input.h) ───────────────────────────────────────────

def _ioc(direction, nr, size):
    return (direction << 30) | (size << 16) | (ord("E") << 8) | nr


EVIOCGNAME = _ioc(2, 0x06, 256)
EVIOCGID = _ioc(2, 0x02, 8)
EVIOCSFF = _ioc(1, 0x80, FF_EFFECT_SIZE)
EVIOCRMFF = _ioc(1, 0x81, 4)


def _bits(fd, ev, length):
    buf = bytearray(length)
    try:
        fcntl.ioctl(fd, _ioc(2, 0x20 + ev, length), buf)
    except OSError:
        return set()
    return {i * 8 + b for i, byte in enumerate(buf) for b in range(8) if byte >> b & 1}


def _effect(length, delay, strong, weak):
    """Um struct ff_effect de rumble (id -1: o kernel da um)."""
    head = struct.pack("<HhHHHHH", FF_RUMBLE, -1, 0, 0, 0, length, delay) + b"\0\0"
    return bytearray((head + struct.pack("<HH", strong, weak)).ljust(FF_EFFECT_SIZE, b"\0"))


class Pad:
    """Um controle que vibra, aberto pelo evdev. Levanta OSError/ValueError se
    o aparelho nao e um joypad com rumble."""

    def __init__(self, path):
        self.path = path
        self.ids = []
        self.fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
        self.last = 0.0
        try:
            name = bytearray(256)
            fcntl.ioctl(self.fd, EVIOCGNAME, name)
            self.name = bytes(name).split(b"\0")[0]
            ff = _bits(self.fd, EV_FF, 0x80)
            keys = _bits(self.fd, EV_KEY, 0x300)
            if (FF_RUMBLE not in ff or FF_AUTOCENTER in ff or WHEEL_NAME.search(self.name)
                    or BTN_LEFT in keys or BTN_SOUTH not in keys):
                raise ValueError("nao e um joypad com rumble")
        except (OSError, ValueError):
            os.close(self.fd)
            raise

    def play(self, event, scale=1.0, now=None, raw=False):
        """Toca o padrao (o que tocava antes para). Devolve False se foi
        engolido pelo intervalo minimo ou nao ha o que tocar."""
        now = time.monotonic() if now is None else now
        plan = steps(event, scale, raw)
        if not plan or now - self.last < MIN_GAP:
            return False
        self.last = now
        self.clear()
        try:
            for delay, ms, strong, weak in plan:
                buf = _effect(ms, delay, strong, weak)
                fcntl.ioctl(self.fd, EVIOCSFF, buf)
                eid = struct.unpack_from("<h", buf, 2)[0]
                self.ids.append(eid)
                os.write(self.fd, EVENT.pack(0, 0, EV_FF, eid, 1))
        except OSError:
            self.clear()
            return False
        return True

    def clear(self):
        for eid in self.ids:
            try:
                fcntl.ioctl(self.fd, EVIOCRMFF, eid)
            except OSError:
                pass
        self.ids = []

    def close(self):
        self.clear()
        try:
            os.close(self.fd)
        except OSError:
            pass


# ── HID (o controle que o kernel nao faz vibrar) ────────────────────

def hid_rumble_report(descriptor):
    """(id do relatorio, quantos bytes, maximo) do relatorio de saida de vibracao no descritor HID
    (um item Output da pagina PID, 0x0F, com o uso Magnitude, 0x70), ou None. O 8BitDo Ultimate 2 por
    Bluetooth: relatorio 5, 4 bytes de 0 a 100 (forte, fraco e os dois dos gatilhos)."""
    page = rid = size = count = high = 0
    usages = []
    stack = []
    i = 0
    while i < len(descriptor):
        prefix = descriptor[i]
        if prefix == 0xfe:                       # item longo: pula
            i += 3 + (descriptor[i + 1] if i + 1 < len(descriptor) else 0)
            continue
        n = (0, 1, 2, 4)[prefix & 3]
        data = descriptor[i + 1:i + 1 + n]
        value = int.from_bytes(data, "little") if data else 0
        kind, tag = (prefix >> 2) & 3, prefix >> 4
        i += 1 + n
        if kind == 1:                            # global
            if tag == 0:
                page = value
            elif tag == 2:
                high = value
            elif tag == 7:
                size = value
            elif tag == 8:
                rid = value
            elif tag == 9:
                count = value
            elif tag == 10:
                stack.append((page, rid, size, count, high))
            elif tag == 11 and stack:
                page, rid, size, count, high = stack.pop()
        elif kind == 2:                          # local
            if tag == 0:
                usages.append(value if n == 4 else (page << 16) | value)
        elif kind == 0:                          # main
            if tag == 9 and size == 8 and count >= 2 and (0x0f << 16 | 0x70) in usages:
                return rid, count, high or 0xff
            usages = []
    return None


def _hidraw_of(path):
    """O /dev/hidrawN do mesmo aparelho do /dev/input/eventN, ou None."""
    base = "/sys/class/input/%s/device/device/hidraw" % os.path.basename(path)
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return None
    return "/dev/" + names[0] if names else None


class HidPad:
    """Um joypad que vibra pelo relatorio HID (hidraw), sem force feedback no kernel: o mesmo
    play/clear/close do Pad. O hidraw nao tem duracao nem atraso: uma thread liga e desliga cada
    passo na hora. Levanta OSError/ValueError se nao e um joypad assim."""

    def __init__(self, path, hidraw=None):
        self.path = path
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        try:
            name = bytearray(256)
            fcntl.ioctl(fd, EVIOCGNAME, name)
            self.name = bytes(name).split(b"\0")[0]
            ident = bytearray(8)
            fcntl.ioctl(fd, EVIOCGID, ident)
            self.ids = struct.unpack("<4H", ident)[:3]          # barramento, fabricante, produto
            ff = _bits(fd, EV_FF, 0x80)
            keys = _bits(fd, EV_KEY, 0x300)
        finally:
            os.close(fd)
        # Um joypad: BTN_SOUTH, ou BTN_TRIGGER.. do hid-generic (0x120); nunca mouse nem volante.
        if (FF_RUMBLE in ff or WHEEL_NAME.search(self.name) or BTN_LEFT in keys
                or not keys & {BTN_SOUTH, 0x120}):
            raise ValueError("nao e um joypad sem force feedback")
        hidraw = hidraw or _hidraw_of(path)
        if not hidraw:
            raise ValueError("sem hidraw")
        with open("/sys/class/hidraw/%s/device/report_descriptor" % os.path.basename(hidraw), "rb") as f:
            report = hid_rumble_report(f.read())
        if not report:
            raise ValueError("sem relatorio de vibracao")
        self.report_id, self.count, self.top = report
        # O 8BitDo anuncia 0 a 100 no descritor, mas o firmware le 0 a 255 (o SDL3,
        # SDL_hidapi_8bitdo.c, manda o byte de cima de cada motor): com 100, o toque do
        # haptic=low ficava em ~10 de 255 e o motor nem girava (visto no gabinete).
        if self.ids[1] == 0x2dc8:
            self.top = 0xff
        self.fd = os.open(hidraw, os.O_WRONLY)
        self.lock = threading.Lock()
        self.run = 0                   # cada play novo para o anterior
        self.last = 0.0

    def packet(self, strong, weak):
        """O relatorio com os dois motores (0 a 65535) na escala do descritor."""
        body = [round(strong * self.top / 0xffff), round(weak * self.top / 0xffff)] + [0] * (self.count - 2)
        return bytes(([self.report_id] if self.report_id else []) + body)

    def write(self, strong, weak):
        with self.lock:
            if self.fd is None:
                return False
            try:
                os.write(self.fd, self.packet(strong, weak))
            except OSError:
                return False
        return True

    @staticmethod
    def timeline(plan):
        """[(segundos, forte, fraco)] das mudancas: onde os passos se sobrepoem, a maior forca."""
        out = []
        for t in sorted({t for d, ms, _s, _w in plan for t in (d, d + ms)}):
            live = [(s, w) for d, ms, s, w in plan if d <= t < d + ms]
            out.append((t / 1000.0, max((s for s, _ in live), default=0), max((w for _, w in live), default=0)))
        return out

    def play(self, event, scale=1.0, now=None, raw=False):
        """Toca o padrao (o que tocava antes para); False se foi engolido pelo intervalo minimo,
        nao ha o que tocar ou o controle saiu."""
        now = time.monotonic() if now is None else now
        plan = steps(event, scale, raw)
        if not plan or now - self.last < MIN_GAP:
            return False
        self.last = now
        self.run += 1
        run, marks = self.run, self.timeline(plan)
        began = time.monotonic()
        if marks[0][0] <= 0 and not self.write(*marks[0][1:]):
            return False

        def go():
            for at, strong, weak in marks:
                wait = began + at - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                if self.run != run:
                    return
                self.write(strong, weak)

        threading.Thread(target=go, daemon=True).start()
        return True

    def clear(self):
        self.run += 1
        self.write(0, 0)

    def close(self):
        self.clear()
        with self.lock:
            if self.fd is not None:
                try:
                    os.close(self.fd)
                except OSError:
                    pass
                self.fd = None


def open_pad(path):
    """O controle do eventN que vibra: pelo kernel (Pad) ou pelo HID (HidPad). Levanta
    OSError/ValueError se nao vibra."""
    try:
        return Pad(path)
    except ValueError:
        return HidPad(path)


def pads(root="/dev/input"):
    """Todos os controles que vibram agora."""
    found = []
    for path in sorted(glob.glob(os.path.join(root, "event*")), key=lambda p: int(p.rsplit("event", 1)[1])):
        try:
            found.append(open_pad(path))
        except (OSError, ValueError):
            continue
    return found


def hid_for(guid, nth=0):
    """O HidPad do joystick do SDL pelo GUID dele (barramento, fabricante e produto em 16 bits
    little-endian): o nth dos que tem esse GUID, ou None."""
    try:
        ids = struct.unpack_from("<H2xH2xH", bytes.fromhex(guid))
    except (TypeError, ValueError, struct.error):
        return None
    same = []
    for pad in pads():
        if isinstance(pad, HidPad) and pad.ids == ids:
            same.append(pad)
        else:
            pad.close()
    keep = same[nth] if nth < len(same) else None
    for pad in same:
        if pad is not keep:
            pad.close()
    return keep


def play_all(event, wait=True, only=None, scale=None, raw=False):
    """Toca event em todos os controles (only: so os de nome com esse texto);
    com wait, segura os controles abertos ate acabar (fechar apaga os efeitos
    no kernel). Devolve quantos."""
    scale = level() if scale is None else scale
    if not scale or event not in ALL:
        return 0
    found = pads()
    if only:
        keep = [p for p in found if only.lower().encode() in p.name.lower()]
        for p in found:
            if p not in keep:
                p.close()
        found = keep
    n = sum(1 for p in found if p.play(event, scale, raw=raw))
    if wait and n:
        time.sleep(duration(event, raw) + 0.05)
    for p in found:
        p.close()
    return n


# ── pygame (o frontend) ─────────────────────────────────────────────

class Buzzer:
    """O haptico do frontend: toca no controle que a pessoa esta usando
    (Joystick.rumble do pygame). Os padroes de mais de um passo andam por
    pump(), chamado a cada quadro. Sem rumble no controle, nao faz nada."""

    def __init__(self):
        self.scale = level()
        self.queue = []            # (hora, joystick, forte, fraco, ms)
        self.last = {}             # joystick -> hora do ultimo toque
        self.pad = None            # o controle que apertou por ultimo (None: teclado)
        self.hid = {}              # joystick -> HidPad (o SDL nao faz vibrar; None: nenhum)

    def hid_pad(self, joystick):
        """O HidPad de um joystick que o SDL nao faz vibrar (rumble devolve False), ou None. Dois
        iguais (o mesmo GUID): pela ordem de chegada no SDL e no /dev/input."""
        if joystick in self.hid:
            return self.hid[joystick]
        pad = None
        try:
            # Uma forca minima, nao zero: o SDL nem chama o driver quando a forca e igual a
            # ultima (0 no comeco) e devolve sucesso; 0,001 por 1 ms nao se sente.
            if joystick.rumble(0.001, 0, 1) is False:
                guid, me = joystick.get_guid(), joystick.get_instance_id()
                try:
                    import pygame
                    twins = sorted(j.get_instance_id() for j in
                                   (pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count()))
                                   if j.get_guid() == guid)
                except Exception:
                    twins = []
                pad = hid_for(guid, twins.index(me) if me in twins else 0)
        except Exception:
            pad = None
        self.hid[joystick] = pad
        return pad

    def use(self, joystick):
        self.pad = joystick

    def feel(self, event, joystick=None):
        joystick = joystick or self.pad
        if joystick is None or not self.scale:
            return
        now = time.monotonic()
        if now - self.last.get(joystick, 0) < MIN_GAP:
            return
        self.last[joystick] = now
        hid = self.hid_pad(joystick)
        if hid:
            hid.play(event, self.scale, now)
            return
        # Um padrao novo substitui o que ainda esperava na fila deste controle.
        self.queue = [q for q in self.queue if q[1] is not joystick]
        for delay, ms, strong, weak in steps(event, self.scale):
            self.queue.append((now + delay / 1000.0, joystick, strong / 65535.0, weak / 65535.0, ms))
        self.pump()

    def pump(self):
        now = time.monotonic()
        keep = []
        for item in self.queue:
            when, joystick, strong, weak, ms = item
            if when > now:
                keep.append(item)
                continue
            try:
                joystick.rumble(strong, weak, ms)
            except Exception:
                # Sem rumble (ou controle que saiu): este controle fica quieto.
                self.last[joystick] = float("inf")
        self.queue = keep


# O que cada acao do frontend (feinput.FUNCTIONS) faz sentir.
ACTION_EVENT = {"up": "tick", "down": "tick", "left": "step", "right": "step", "b1": "select",
                "start": "select", "b2": "back", "tab": "select", "coin": "coin"}


def action_event(action):
    return ACTION_EVENT.get(action, "tick" if action in ("b3", "b4", "b5", "b6") else "")
