# Link play e net play entre gabinetes (gui/fliperos-frontend): quem esta na
# rede e o que joga, a sala de espera (a festa), a NVRAM de cada gabinete, o
# comando de cada emulador e a copia dos arquivos de um jogo. SO na rede
# local e SO pelo cabo: a interface e a cabeada (nem Wi-Fi, nem virtual) e
# tudo o que o modulo abre fica nela (a presenca no broadcast da sub-rede, a
# festa e os arquivos em portas dela); com o cabo solto, nada disso existe.
#
# - Presenca: cada gabinete diz por UDP, uma vez por segundo, o que abriu
#   (jogo, festa, vagas, estado). Quem fica 4 s calado sai da tabela.
# - Festa: o anfitriao (numero 1) escuta um TCP, quem entra recebe o proximo
#   numero e todos veem a sala. No fim, a festa fixa quantos sao e o numero de
#   cada um, e manda a cada gabinete o seu atraso (a ordem de subida muda de
#   emulador para emulador: link-profiles.json).
#   Na party do RetroArch (perfil "late") quem abre ja entra no jogo, e os
#   outros entram depois, com o jogo andando.
# - Perfis: um por familia de jogo, com o que os testes mostraram
#   (docs/research/linked-cabinets.md). Jogo fora dos perfis nao tem link.
# - NVRAM: um arquivo por numero de gabinete (config/link-nvram), posto onde
#   o emulador o le; o que havia vai para NOME.solo e volta no fim do jogo.
#
# Nada aqui depende do pygame: o frontend so chama e desenha.

import hashlib
import json
import lzma
import os
import re
import socket
import socketserver
import struct
import threading
import time
import unicodedata
from collections import namedtuple
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote

try:
    import fcntl
except ImportError:           # fora do Linux (so os testes de bancada); wired() pede FLIPEROS_LINK_WIRE
    fcntl = None

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILES = os.environ.get("FLIPEROS_LINK_PROFILES") or os.path.join(HERE, "link-profiles.json")
NVRAM_SRC = os.environ.get("FLIPEROS_LINK_NVRAM") or next(
    (p for p in ("/usr/local/share/fliperos/link-nvram", os.path.join(HERE, "..", "..", "config", "link-nvram"))
     if os.path.isdir(p)), "/usr/local/share/fliperos/link-nvram")
PORT_PRESENCE, PORT_PARTY, PORT_FILES = 55436, 55437, 55438
# O net play e o do RetroArch, pelo fliperos-kms-run, com os jogos das pastas
# dos cores que o fazem (~/roms/retroarch/<core>, netplay_core). A pasta do
# MAME nao entra: um zip do romset do MAME nem sempre tem os dumps que o FBNeo
# pede. A lista dos sets do FBNeo vem do indice que o Setup baixa
# (config/fliperos-fbneo).
PORT_NETPLAY = 55435
# O Flycast tem o net play dele, o GGPO (rollback, UDP 19713), nos jogos de
# Naomi, Atomiswave e Dreamcast: dois jogadores, um em cada gabinete. Com o
# patch do FliperOS (packaging/patches/flycast, network:GGPOPeers), de dois a
# quatro gabinetes e ate quatro jogadores, cada gabinete com os seus controles.
# No Dreamcast o GGPO confere tambem a memoria do console (dc_nvmem.bin) e os
# VMUs: na party todos partem dos de fabrica (flycast_saves), com o VMU A1
# comum a todos os jogos (PerGameVmu desligado: o nome do de cada jogo vem do
# disco). O relogio o Flycast ja fixa no GGPO.
PORT_GGPO = 19713
GGPO_SYSTEMS = ("naomi", "naomi2", "atomiswave", "dreamcast")
DC_PLAYERS = 2          # um jogo do Dreamcast sem o numero de jogadores na lista: dois
# Um console do RetroArch sem o numero de jogadores na lista (quase todos: os
# nomes da softlist do SNES nao trazem): dois, como no Dreamcast; sem isso nao
# havia party. Nos cores de arcade (os sets trazem o numero) continua nenhuma.
CONSOLE_PLAYERS = 2
ARCADE_CORES = ("fbneo", "fbalpha", "mame", "hbmame", "ume")
DC_PARTY_CONFIG = ("config:PerGameVmu=no,config:Dreamcast.Region=1,config:Dreamcast.Broadcast=0,"
                   "config:Dreamcast.Language=1,network:ISPUsername=flycast1")
# Os aparelhos das portas tambem entram na conferencia (os dados de cada VMU
# ligado): na party, um controle com um VMU por jogador e o resto vazio, igual
# em todos (o gabinete pode ter controles e VMUs a mais na config dele).
DC_CONTROLLER, DC_VMU, DC_NONE = 0, 1, 10        # (MapleDeviceType do Flycast)


def dc_party_config(players):
    """As opcoes do -config de uma party de Dreamcast (DC_PARTY_CONFIG e as portas)."""
    ports = []
    for i in range(1, 5):
        on = i <= players
        ports.append("input:device%d=%d,input:device%d.1=%d,input:device%d.2=%d" % (
            i, DC_CONTROLLER if on else DC_NONE, i, DC_VMU if on else DC_NONE, i, DC_NONE))
    return DC_PARTY_CONFIG + "," + ",".join(ports)
FLYCAST = os.environ.get("FLIPEROS_FLYCAST", "/usr/local/bin/flycast")
# O Dolphin (GameCube e Wii, ~/roms/dolphin) com o patch do FliperOS
# (config/dolphin-patches: --netplay host|join): ate quatro gabinetes, um
# jogador em cada (o controle 1 de cada um), na porta TCP dele.
PORT_DOLPHIN = 2626
DOLPHIN_SYSTEMS = ("dolphin",)
DOLPHIN = os.environ.get("FLIPEROS_DOLPHIN", "/usr/local/bin/dolphin-emu")
# O GroovyMAME com o lockstep patch do FliperOS (packaging/patches/groovymame):
# a party de um jogo de dois ou mais jogadores da pasta do MAME, com todos os
# jogadores do jogo (ate os 10 do MAME) e de dois gabinetes a um por jogador,
# cada um com os seus controles, travados no mesmo quadro como uma placa de
# link de arcade (UDP, PORT_MAME + o numero do gabinete).
PORT_MAME = 55440
MAME_SYSTEMS = ("mame",)
MAME_MAX_PLAYERS = 10
GROOVYMAME = os.environ.get("FLIPEROS_GROOVYMAME_BIN", "/usr/local/libexec/groovymame")
# O hbgroovymame (o HBMAME com o Switchres, o pacote opcional fliperos-hbgroovymame) leva o mesmo lockstep
# patch: a party dos jogos da pasta hbmame e a mesma, com o binario dele.
HBMAME_SYSTEMS = ("hbmame",)
HBGROOVYMAME = os.environ.get("FLIPEROS_HBGROOVYMAME_BIN", "/usr/local/libexec/hbgroovymame")
# O FBNeo das partidas online (o pacote fliperos-fbneo-ggpo, config/fliperos-fbneo-ggpo):
# o FBNeo SDL2 com o GGPO aberto, nos sets da pasta do FBNeo do RetroArch. De
# dois a quatro gabinetes, um jogador em cada, todos do comeco (UDP
# PORT_FBNEO). Com as regras do Fightcade: os DIPs de fabrica para todos,
# Reset/Service/Test bloqueados, SOCD, o clock e o Hz originais. Sem o pacote, a
# pasta continua no net play do RetroArch.
PORT_FBNEO = 55450
FBNEO_GGPO = os.environ.get("FLIPEROS_FBNEO_GGPO_BIN", "/usr/local/bin/fbneo")
FBNEO_GGPO_RUN = os.environ.get("FLIPEROS_FBNEO_GGPO_RUN", "/opt/fliperos/bin/fliperos-fbneo-ggpo")
BUTTONS_MAP = os.environ.get("FLIPEROS_BUTTONS_MAP", "/etc/fliperos/buttons.map")
# O lancador; FLIPEROS_KMS_RUN e o PID que o fliperos-kms-run exporta (o
# frontend roda nele), nao um caminho.
KMS_RUN = os.environ.get("FLIPEROS_KMS_RUN_BIN", "/opt/fliperos/bin/fliperos-kms-run")
RA_CORES = os.environ.get("FLIPEROS_RA_CORES", "/opt/fliperos/retroarch/cores")
RA_INFO = os.environ.get("FLIPEROS_RA_INFO", "/opt/fliperos/retroarch/info")
FBNEO_INDEX = os.environ.get("FLIPEROS_FBNEO_INDEX", "/usr/local/share/fliperos/fbneo-sets.tsv.xz")
# O CPS-2 Recomp (o pacote opcional fliperos-cps2recomp, config/fliperos-cps2recomp):
# o online dele e o rollback do proprio jogo. Na party, dois gabinetes, um jogador em
# cada, pelo tunel da party: quem abriu hospeda (--host PORT_CPS2) e o outro entra
# pelo IP dele (--join), os dois sem o servico do autor (--net-service off). Os dois
# precisam da mesma versao (o jogo recusa outra): ela vai no pedido de entrada.
PORT_CPS2 = 55460
CPS2_SYSTEMS = ("cps2recomp",)
CPS2_RUN = os.environ.get("FLIPEROS_CPS2_RUN", "/opt/fliperos/bin/fliperos-cps2recomp")
CPS2_APP = os.environ.get("FLIPEROS_CPS2_APP",
                          os.path.join(os.path.expanduser("~"), ".local", "share", "fliperos-cps2recomp"))
INTERVAL, EXPIRE = 1.0, 4.0
SOLO = ".solo"
# Os nomes de interface que nao sao a cabeada, mesmo com um dispositivo atras
# (as pontes e os tuneis do Docker, do libvirt e das VPNs).
VIRTUAL = ("lo", "docker", "veth", "br-", "virbr", "tun", "tap", "wg", "vmnet", "vboxnet", "zt")

Wire = namedtuple("Wire", "name ip mask broadcast")

# O apelido do gabinete (Setup > System > Cabinet name, e na instalacao): o
# nome que os outros gabinetes veem na party e no aviso "NOME IS PLAYING".
# NAME_MAX letras cabem no aviso na tela em pe (240 de largura, fonte de 8).
CONF = os.environ.get("FLIPEROS_CONF", "/etc/fliperos/fliperos.conf")
NAME_MAX = 12
# Sem apelido, uma fruta ou um bicho, sempre o mesmo para a mesma maquina
# (pelo machine-id). Nenhum e nome de emulador (nada de DOLPHIN).
NAMES = (
    "ACAI", "ACEROLA", "APPLE", "APRICOT", "AVOCADO", "BANANA", "BLACKBERRY", "BLUEBERRY", "CASHEW",
    "CHERRY", "CLEMENTINE", "COCONUT", "CRANBERRY", "CUPUACU", "DRAGONFRUIT", "DURIAN", "ELDERBERRY",
    "FIG", "GOOSEBERRY", "GRAPE", "GRAPEFRUIT", "GUAVA", "JABUTICABA", "JACKFRUIT", "KIWI", "KUMQUAT",
    "LEMON", "LIME", "LYCHEE", "MANGO", "MELON", "MULBERRY", "NECTARINE", "ORANGE", "PAPAYA",
    "PASSIONFRUIT", "PEACH", "PEAR", "PERSIMMON", "PINEAPPLE", "PITAYA", "PLUM", "POMEGRANATE", "QUINCE",
    "RAMBUTAN", "RASPBERRY", "STARFRUIT", "STRAWBERRY", "TAMARIND", "TANGERINE",
    "ALPACA", "ANTEATER", "ARMADILLO", "BADGER", "BEAVER", "BISON", "CAMEL", "CAPYBARA", "CHAMELEON",
    "CHEETAH", "EAGLE", "FALCON", "FLAMINGO", "FOX", "FROG", "GECKO", "GIRAFFE", "HAMSTER", "HEDGEHOG",
    "HIPPO", "IGUANA", "JAGUAR", "KOALA", "LEOPARD", "LION", "LLAMA", "LYNX", "MEERKAT", "MOOSE",
    "OCTOPUS", "OTTER", "OWL", "PANDA", "PANTHER", "PARROT", "PELICAN", "PENGUIN", "PUFFIN", "RABBIT",
    "RACCOON", "RHINO", "SEAL", "SHARK", "SLOTH", "SQUIRREL", "TAPIR", "TIGER", "TOUCAN", "TURTLE",
    "WALRUS",
)


def clean_name(text):
    """O apelido como a tela o mostra: maiusculas sem acento, so letras,
    algarismos, espaco e hifen (o que as duas fontes do frontend tem), ate
    NAME_MAX. Vazio se nao sobra nada."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).upper()
    text = re.sub(r"[^A-Z0-9 -]+", "", text)
    return " ".join(text.split())[:NAME_MAX].strip()


def default_name(ident):
    """A fruta ou o bicho deste gabinete (o mesmo a cada boot)."""
    return NAMES[int(hashlib.sha1((ident or "").encode()).hexdigest(), 16) % len(NAMES)]


def cabinet_name(ident, conf=None):
    """O apelido do fliperos.conf (cabinet_name=) ou, sem ele, default_name."""
    try:
        with open(conf or CONF, encoding="utf-8", errors="replace") as f:
            for line in f:
                key, _, value = line.rstrip("\n").partition("=")
                if key == "cabinet_name" and clean_name(value):
                    return clean_name(value)
    except OSError:
        pass
    return default_name(ident)


# ── A interface cabeada ────────────────────────────────────────────

def iface_addr(name, request):
    if fcntl is None:
        return None
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        packed = fcntl.ioctl(s.fileno(), request, struct.pack("256s", name.encode()[:15]))
        return socket.inet_ntoa(packed[20:24])
    except OSError:
        return None
    finally:
        s.close()


def wired(root="/sys/class/net", addr=iface_addr):
    """A interface cabeada: fisica, sem ser Wi-Fi, com o cabo ligado e um
    IPv4. None se nao ha (e entao nao ha link nem net play). Os testes
    escolhem a interface com FLIPEROS_LINK_WIRE=NOME,IP,BROADCAST."""
    forced = os.environ.get("FLIPEROS_LINK_WIRE")
    if forced:
        name, ip, broadcast = forced.split(",")
        return Wire(name, ip, "255.0.0.0", broadcast)
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return None
    for name in names:
        if name.startswith(VIRTUAL):
            continue
        base = os.path.join(root, name)
        if not os.path.exists(os.path.join(base, "device")):
            continue
        if os.path.exists(os.path.join(base, "wireless")) or os.path.exists(os.path.join(base, "phy80211")):
            continue
        try:
            with open(os.path.join(base, "operstate")) as f:
                if f.read().strip() != "up":
                    continue
        except OSError:
            continue
        ip = addr(name, 0x8915)             # SIOCGIFADDR
        mask = addr(name, 0x891b)           # SIOCGIFNETMASK
        if ip and mask:
            return Wire(name, ip, mask, broadcast_of(ip, mask))
    return None


def broadcast_of(ip, mask):
    a, m = struct.unpack("!I", socket.inet_aton(ip))[0], struct.unpack("!I", socket.inet_aton(mask))[0]
    return socket.inet_ntoa(struct.pack("!I", a | (~m & 0xffffffff)))


def same_net(wire, ip):
    try:
        a = struct.unpack("!I", socket.inet_aton(ip))[0]
        b = struct.unpack("!I", socket.inet_aton(wire.ip))[0]
        m = struct.unpack("!I", socket.inet_aton(wire.mask))[0]
    except OSError:
        return False
    return a & m == b & m


# ── O que abre os jogos de um sistema ──────────────────────────────
# Um console do Batocera filesystem (fliperos-setup/lib/batocera.sh, um disco ou
# uma pasta da rede) e o sistema batocera/<nome> nos frontends, aberto pela
# escolha dele no batocera.list (SISTEMA<tab>PASTA<tab>ESCOLHA: retroarch/snes9x,
# naomi, mame). O net play, o link e a party decidem por essa escolha, e e ela
# que vai na presenca: o snes de um RetroNAS e o ~/roms/retroarch/snes9x de
# outro gabinete sao o mesmo jogo.
BATOCERA_LIST = os.environ.get("FLIPEROS_BATOCERA_LIST", "")
_batocera = {"stamp": None, "map": {}}


def batocera_list_path():
    if BATOCERA_LIST:
        return BATOCERA_LIST
    for home in (os.path.expanduser("~"), "/home/" + os.environ.get("FLIPEROS_USER", "fliperos")):
        path = os.path.join(home, ".config", "fliperos", "batocera.list")
        if os.path.exists(path):
            return path
    return ""


def emulator_key(system_key):
    """A chave do que abre os jogos do sistema: a escolha de um console do
    Batocera filesystem; as outras chaves voltam como vieram."""
    key = system_key or ""
    if not key.startswith("batocera/"):
        return key
    path = batocera_list_path()
    try:
        stamp = (path, os.stat(path).st_mtime_ns)
    except OSError:
        return key
    if _batocera["stamp"] != stamp:
        rows = {}
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    cols = line.rstrip("\n").split("\t")
                    if len(cols) == 3 and cols[0] and cols[2] and not cols[2].startswith("batocera/"):
                        rows.setdefault(cols[0], cols[2])
        except OSError:
            pass
        _batocera.update(stamp=stamp, map=rows)
    return _batocera["map"].get(key[len("batocera/"):], key)


# ── Os perfis ──────────────────────────────────────────────────────

class Profiles:
    """Os jogos de link (link-profiles.json): achar o perfil de um jogo pelo
    sistema e pelo set."""

    def __init__(self, path=PROFILES):
        try:
            with open(path) as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = {}
        self.games = data.get("games") or []

    def find(self, system, name):
        """O perfil do jogo (a chave do sistema, ex. model3, e o set), ou None."""
        key = emulator_key(system).split("/")[0]
        for p in self.games:
            if key in p["systems"] and name in p["sets"]:
                return p
        return None

    def get(self, pid):
        return next((p for p in self.games if p["id"] == pid), None)


# ── A presenca ─────────────────────────────────────────────────────

class Presence:
    """O que cada gabinete diz de si pelo broadcast da sub-rede cabeada, e a
    tabela do que os outros dizem. say() muda o que este diz (jogo, festa,
    vagas, estado); table() devolve os outros."""

    def __init__(self, wire, ident, name, port=PORT_PRESENCE, targets=None, expire=EXPIRE, interval=INTERVAL,
                 clock=time.monotonic):
        self.wire, self.ident, self.name, self.port = wire, ident, name, port
        self.targets = targets or [(wire.broadcast, port)]
        self.expire, self.interval, self.clock = expire, interval, clock
        self.info = {}
        self.seen = {}
        self.lock = threading.Lock()
        self.stopped = threading.Event()
        self.rx = self.tx = None
        self.threads = []

    def start(self):
        self.rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if hasattr(socket, "SO_REUSEPORT"):
            self.rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        # Presa ao broadcast da sub-rede cabeada: o que vem de outra interface
        # nao chega aqui. Onde nao se prende ao endereco de broadcast (o
        # Windows, dos testes de bancada), recebe de todas e hear() confere de
        # que sub-rede veio.
        try:
            self.rx.bind((self.wire.broadcast, self.port))
        except OSError:
            self.rx.bind(("", self.port))
        self.rx.settimeout(0.3)
        self.tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.tx.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.tx.bind((self.wire.ip, 0))
        for fn in (self.listen, self.announce):
            t = threading.Thread(target=fn, daemon=True)
            t.start()
            self.threads.append(t)

    def stop(self):
        self.stopped.set()
        for t in self.threads:
            t.join(1.5)
        for s in (self.rx, self.tx):
            if s:
                s.close()

    def say(self, **info):
        """Troca o que este gabinete diz; o que vale None sai. Avisa na hora."""
        with self.lock:
            for k, v in info.items():
                if v is None:
                    self.info.pop(k, None)
                else:
                    self.info[k] = v
        self.send()

    def packet(self):
        with self.lock:
            body = dict(self.info)
        body.update(v=1, id=self.ident, name=self.name, ip=self.wire.ip)
        return json.dumps(body, separators=(",", ":")).encode()

    def send(self):
        if not self.tx:
            return
        data = self.packet()
        for target in self.targets:
            try:
                self.tx.sendto(data, target)
            except OSError:
                pass

    def announce(self):
        while not self.stopped.wait(self.interval):
            self.send()

    def listen(self):
        while not self.stopped.is_set():
            try:
                data, (src, _) = self.rx.recvfrom(2048)
            except socket.timeout:
                continue
            except OSError:
                return
            self.hear(data, src)

    def hear(self, data, src):
        try:
            rec = json.loads(data.decode())
        except (ValueError, UnicodeDecodeError):
            return
        if not isinstance(rec, dict) or rec.get("v") != 1 or rec.get("id") in (None, self.ident):
            return
        # So a sub-rede do cabo: o IP de quem fala tem de ser dela, e o que
        # ele diz de si tem de bater com de onde veio.
        if not same_net(self.wire, src) or rec.get("ip") != src:
            return
        with self.lock:
            self.seen[rec["id"]] = (rec, self.clock())

    def table(self):
        """Os outros gabinetes (os registros que chegaram ha menos de EXPIRE s)."""
        now = self.clock()
        with self.lock:
            for k in [k for k, (_, t) in self.seen.items() if now - t > self.expire]:
                del self.seen[k]
            return sorted((r for r, _ in self.seen.values()), key=lambda r: (r.get("name", ""), r["id"]))


def parties(table):
    """As festas que a tabela mostra: uma por festa (o id do anfitriao), com
    o jogo, o perfil, quantos ja entraram, o maximo e o estado (lobby: aberta;
    playing: ja comecou, e so aceita gente com open, a party do RetroArch). Os
    que nao estao numa festa ficam de fora."""
    out = {}
    for rec in table:
        pid = rec.get("party")
        if not pid:
            continue
        p = out.setdefault(pid, {"party": pid, "game": rec.get("game"), "system": rec.get("system"),
                                 "link": rec.get("link"), "max": rec.get("max"), "state": rec.get("state"),
                                 "host_ip": None, "host": None, "open": False, "numbers": [], "slots": 0})
        if rec.get("slot") == 1:
            p["host_ip"], p["host"] = rec.get("ip"), rec.get("name")
            p["max"], p["state"], p["open"] = rec.get("max"), rec.get("state"), bool(rec.get("open"))
            p["vertical"] = bool(rec.get("vertical"))
        if rec.get("slot"):
            p["numbers"].append(rec["slot"])
            p["slots"] += rec.get("take") or 1
    for p in out.values():
        p["numbers"].sort()
        p["used"] = p.pop("slots")
    return sorted(out.values(), key=lambda p: (p["state"] != "playing", p["game"] or ""))


def joinable(party):
    """Da para entrar: a sala esta aberta (ou a party ja anda e aceita quem
    chega) e ha vaga."""
    return (party["state"] == "lobby" or party.get("open")) and party["used"] < (party["max"] or 0)


# ── A festa ────────────────────────────────────────────────────────

def make_plan(profile, members):
    """O que a festa manda no comeco: quantos sao, o numero e o IP de cada
    um e o atraso de cada um (a ordem de subida do perfil). rtc: a hora do
    anfitriao, a mesma em todos (o relogio dos jogos do MAME no lockstep)."""
    n = len(members)
    numbers = [m["number"] for m in members]
    if profile["order"] == "slaves-first" and n > 2:
        order = sorted(numbers[1:], reverse=True) + numbers[:1]
    else:
        order = list(numbers)
    step = profile.get("step", 6)
    # input_delay: o atraso de entrada da party online (quadros, pelo ping do
    # tunel: online_delay), o mesmo em todos; no cabo nao ha (cada emulador
    # fica com o de sempre).
    extra = {"input_delay": profile["input_delay"]} if profile.get("input_delay") is not None else {}
    if extra and profile.get("rollback"):
        extra["rollback"] = True            # online: todos no rollback do GroovyMAME (quem abriu decide)
    return dict(extra, **{"profile": profile["id"], "n": n, "order": order, "step": step,
            "members": [{"number": m["number"], "name": m["name"], "ip": m["ip"], "take": m.get("take", 1),
                         "first": m.get("first", m["number"])} for m in members],
            "delays": {str(num): order.index(num) * step for num in numbers},
            "rtc": time.strftime("%Y%m%d%H%M%S")})


FRAME_MS = 1000.0 / 60


# O rollback online (o GGPO do Flycast, o net play do RetroArch, o rollback do
# GroovyMAME): o atraso como o do Flycast Dojo, ceil(ping/32) - 3. Abaixo de
# uns 96 ms de ping, nenhum: o rollback refaz o que chega atrasado (e a
# sincronia de tempo de cada um mantem as maquinas lado a lado). Mais longe,
# um pouco, ate ROLLBACK_DELAY_MAX (o rollback refaz ate 8 quadros).
ROLLBACK_DELAY_FREE = 3
ROLLBACK_DELAY_MAX = 4


def online_delay(rtt, profile):
    """O atraso de entrada (quadros) de uma party online, pelo ping (ms) do
    pior par do tunel. No lockstep (GroovyMAME, Dolphin) o controle do outro
    tem de chegar antes do quadro: meia volta e uma folga. No rollback
    (RetroArch, o GGPO do Flycast, o rollback do GroovyMAME) o resto e
    refeito: o do Flycast Dojo, de 0 ate ROLLBACK_DELAY_MAX."""
    ping = max(0.0, float(rtt or 0))
    one_way = ping / 2
    if (profile.get("lockstep") and not profile.get("rollback")) or profile.get("dolphin"):
        return max(1, int(-(-(one_way + 10) // FRAME_MS)))
    return min(ROLLBACK_DELAY_MAX, max(0, int(-(-ping // 32)) - ROLLBACK_DELAY_FREE))


def send_line(conn, obj):
    try:
        conn.sendall(json.dumps(obj, separators=(",", ":")).encode() + b"\n")
        return True
    except OSError:
        return False


def read_lines(conn):
    """As mensagens que chegam (um JSON por linha), ate a conexao cair."""
    buf = b""
    while True:
        try:
            chunk = conn.recv(4096)
        except OSError:
            return
        if not chunk:
            return
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            try:
                yield json.loads(line.decode())
            except ValueError:
                continue


class PartyHost:
    """A festa de quem abre o jogo: o numero 1. Escuta quem quer entrar, mantem
    a sala e, no start(), fixa os numeros e manda o plano a todos."""

    def __init__(self, wire, profile, game, ident, name, port=PORT_PARTY, on_change=None, take=1):
        self.wire, self.profile, self.game = wire, profile, game
        self.ident, self.name, self.port = ident, name, port
        self.on_change = on_change or (lambda: None)
        self.members = [{"id": ident, "name": name, "ip": wire.ip, "conn": None, "take": max(1, take)}]
        self.state = "lobby"
        self.plan = None
        self.lock = threading.Lock()
        # Quem entra e quem sai chamam o share() de threads diferentes: sem esta fila, um "state" velho
        # (o numero de antes de alguem sair) podia chegar ao convidado depois do novo e deixa-lo com o
        # numero errado ate o proximo aviso.
        self.share_lock = threading.Lock()
        self.sock = None

    def open(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((self.wire.ip, self.port))
        self.sock.listen(8)
        self.sock.settimeout(0.3)
        threading.Thread(target=self.accept, daemon=True).start()

    def numbered(self):
        """Os gabinetes da festa em ordem, cada um com o numero, quantos
        jogadores ocupa (take) e o primeiro deles (first). Num jogo de link cada
        gabinete e um; no net play, tantos quantos os controles dele. Depois do
        comeco o first de cada um fica fixo (o jogo ja os tem nesses lugares)."""
        out, first = [], 1
        for i, m in enumerate(self.members):
            first = m.get("first") or first
            out.append({"number": i + 1, "name": m["name"], "ip": m["ip"], "take": m["take"], "first": first})
            first += m["take"]
        return out

    def late_open(self):
        """A party que ja comecou e ainda aceita quem chega (a do RetroArch)."""
        return bool(self.profile.get("late")) and self.state == "playing"

    def free_place(self, want):
        """(first, take) de quem chega com o jogo andando: os primeiros lugares
        livres em sequencia, com ate want jogadores (menos, se nao ha tantos
        juntos). None se nao ha lugar."""
        busy = set()
        for m in self.members:
            busy.update(range(m["first"], m["first"] + m["take"]))
        cap = self.capacity()
        for take in range(max(1, want), 0, -1):
            for first in range(1, cap - take + 2):
                if not busy.intersection(range(first, first + take)):
                    return first, take
        return None

    def snapshot(self):
        with self.lock:
            return {"party": self.ident, "profile": self.profile["id"], "game": self.game, "state": self.state,
                    "min": self.profile["min"], "max": self.profile["max"], "fixed": self.profile["fixed"],
                    "capacity": self.capacity(), "members": self.numbered()}

    def count(self):
        return len(self.members)

    def capacity(self):
        """As vagas: os jogadores do jogo no net play, os gabinetes no link."""
        return self.profile.get("players") or self.profile["max"]

    def used(self):
        return sum(m["take"] for m in self.members)

    def full(self):
        return self.used() >= self.capacity()

    def ready(self):
        """Pode comecar: o minimo chegou (os de tamanho fixo, so com todos). A
        party do RetroArch comeca so com quem abriu."""
        n = self.count()
        if self.profile.get("late"):
            return True
        return n >= self.profile["min"] and (not self.profile["fixed"] or n == self.profile["max"])

    def accept(self):
        while self.state != "closed":
            try:
                conn, (src, _) = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            if not same_net(self.wire, src):
                conn.close()
                continue
            threading.Thread(target=self.serve, args=(conn, src), daemon=True).start()

    def serve(self, conn, src):
        member = None
        for msg in read_lines(conn):
            if msg.get("op") == "join" and member is None:
                why = None
                late = False
                with self.lock:
                    late = self.late_open()
                    place = None
                    take = 1
                    if self.profile.get("netplay"):
                        # Um gabinete ocupa um jogador por controle que tem,
                        # ate onde ha vagas.
                        try:
                            want = int(msg.get("want") or 1)
                        except (TypeError, ValueError):
                            want = 1
                        take = max(1, min(want, self.capacity() - self.used()))
                        if late:
                            place = self.free_place(take)
                    if self.state != "lobby" and not late:
                        why = "closed"
                    elif self.full() or (late and not place):
                        why = "full"
                    elif msg.get("game") != self.game:
                        why = "game"
                    elif self.profile.get("build") and msg.get("build") != self.profile["build"]:
                        why = "build"           # (o CPS-2 Recomp: outra versao nao joga com esta)
                    else:
                        member = {"id": msg.get("id"), "name": clean_name(str(msg.get("name") or "")) or src, "ip": src,
                                  "conn": conn, "take": take}
                        if place:
                            member["first"], member["take"] = place
                        self.members.append(member)
                if why:
                    send_line(conn, {"op": "refused", "why": why})
                    break
                with self.lock:
                    number = self.members.index(member) + 1
                snap = self.snapshot()
                send_line(conn, {"op": "joined", "party": snap, "number": number})
                if late:
                    # O jogo ja anda: quem chega comeca na hora, com o seu lugar.
                    plan = make_plan(self.profile, snap["members"])
                    plan["delays"] = {str(number): 0}
                    send_line(conn, {"op": "start", "number": number, "plan": plan})
                self.share()
            elif msg.get("op") == "leave":
                break
        if member:
            self.drop(member)
        try:
            conn.close()
        except OSError:
            pass

    def drop(self, member):
        """Quem sai da sala (ou, na party que aceita gente com o jogo
        andando, quem fecha o jogo) libera o lugar."""
        with self.lock:
            if member in self.members and (self.state == "lobby" or self.late_open()):
                self.members.remove(member)
        self.share()

    def share(self):
        """Manda a sala a todos (e avisa o frontend)."""
        with self.share_lock:
            snap = self.snapshot()
            for number, m in enumerate(list(self.members), 1):
                if m["conn"] and not send_line(m["conn"], {"op": "state", "party": snap, "number": number}):
                    with self.lock:
                        if m in self.members:
                            self.members.remove(m)
        self.on_change()

    def start(self):
        """Fixa os numeros e manda o plano (com o atraso de cada um). Devolve
        o plano, ou None se ainda nao da."""
        with self.lock:
            if self.state != "lobby" or not self.ready():
                return None
            self.state = "playing"
            members = self.numbered()
            for m, n in zip(self.members, members):
                m["first"] = n["first"]
        self.plan = make_plan(self.profile, members)
        for i, m in enumerate(self.members[1:], 2):
            send_line(m["conn"], {"op": "start", "number": i, "plan": self.plan})
        self.on_change()
        return self.plan

    def close(self):
        """A festa acaba: quem esta nela volta para a lista."""
        for m in list(self.members[1:]):
            send_line(m["conn"], {"op": "closed"})
            try:
                m["conn"].close()
            except OSError:
                pass
        with self.lock:
            self.state = "closed"
        if self.sock:
            self.sock.close()
        self.on_change()


class PartyGuest:
    """Quem entra na festa de outro gabinete."""

    def __init__(self, wire, ident, name, port=PORT_PARTY):
        self.wire, self.ident, self.name, self.port = wire, ident, name, port
        self.conn = None
        self.party = None
        self.number = None
        self.plan = None
        self.refused = None
        self.closed = False
        self.changed = threading.Event()

    def join(self, host_ip, game, timeout=3.0, want=1, build=None):
        """Entra. True se o anfitriao aceitou; senao self.refused diz porque
        (closed, full, game, build, ou down se nem atendeu). build: a versao do
        programa que joga, quando o perfil pede a mesma em todos (o CPS-2 Recomp)."""
        try:
            self.conn = socket.create_connection((host_ip, self.port), timeout=timeout)
        except OSError:
            self.refused = "down"
            return False
        self.conn.settimeout(None)
        msg = {"op": "join", "id": self.ident, "name": self.name, "game": game, "want": want}
        if build:
            msg["build"] = build
        send_line(self.conn, msg)
        threading.Thread(target=self.listen, daemon=True).start()
        if not self.changed.wait(timeout):
            self.refused = self.refused or "down"
        if self.party is None or self.refused:
            self.leave()
            return False
        return True

    def listen(self):
        for msg in read_lines(self.conn):
            op = msg.get("op")
            if op in ("joined", "state"):
                self.party = msg["party"]
                self.number = msg.get("number", self.number)
            elif op == "refused":
                self.refused = msg.get("why") or "down"
            elif op == "start":
                self.plan, self.number = msg["plan"], msg["number"]
            elif op == "closed":
                self.closed = True
            self.changed.set()
        # A conexao caiu: se nao comecou, a festa acabou.
        if not self.plan:
            self.closed = True
        self.changed.set()

    def leave(self):
        if self.conn:
            send_line(self.conn, {"op": "leave"})
            try:
                self.conn.close()
            except OSError:
                pass


# ── O que cada emulador pede ───────────────────────────────────────

def neighbour(profile, plan, number):
    """O IP do gabinete que este conecta: no anel, o seguinte (o ultimo, o
    primeiro); na cadeia, o anterior (a cabeca nao conecta ninguem)."""
    ips = {m["number"]: m["ip"] for m in plan["members"]}
    n = plan["n"]
    if profile["order"] == "chain":
        return ips.get(number - 1)
    return ips[number % n + 1]


def link_args(profile, plan, number):
    """Os argumentos de link do emulador, para o fim do comando do jogo
    (sm2emu e groovymame: antes do nome do jogo, que o x11-run le por ultimo)."""
    port = profile["port"]
    nxt = neighbour(profile, plan, number)
    emu = profile["emulator"]
    if emu == "flycast" and profile.get("ggpo"):
        # O GGPO: cada lado manda para o IP do outro (network:server, nos dois: vazio e o
        # 127.0.0.1) e o servidor e o jogador 1. Sem atraso de entrada: no cabo o
        # rollback e raro. O UPnP fica desligado.
        other = next(m["ip"] for m in plan["members"] if m["number"] != number)
        # Com o lockstep patch (0005, network:GGPOMaxPrediction), a party anda travada como um
        # link de arcade: um quadro de atraso de entrada e no maximo dois de
        # previsao, e o gabinete mais rapido espera alguns ms a cada quadro pelo
        # controle dos outros (no cabo, sem nada a refazer). O limite tem de
        # passar do atraso, senao ninguem manda o proprio controle.
        # Online (input_delay no plano), o GGPO e rollback de verdade: o atraso
        # pelo ping, sem a trava do lockstep.
        online = plan.get("input_delay")
        lockstep = profile.get("party") and flycast_lockstep() and online is None
        delay = online if online is not None else (1 if lockstep else 0)
        # network:Stats (ligado de fabrica) abre a janela de estatisticas da
        # rede do Flycast (##ggpostats) por cima do jogo: a partida ja vai no
        # menu da OSD (onlinebar.draw_match), fica desligada.
        opts = ("network:GGPO=yes,network:ActAsServer=%s,network:server=%s,network:GGPODelay=%d,"
                "network:EnableUPnP=no,network:Stats=no" % ("yes" if number == 1 else "no", other, delay))
        if is_dreamcast(profile):
            # Os VMUs de fabrica (flycast_saves) e, fixos, o que o Flycast escreve
            # na memoria do console antes de o GGPO a conferir: a regiao, o
            # sistema de TV, a lingua e o nome do provedor (os de fabrica dele).
            opts += "," + dc_party_config(sum(m.get("take", 1) for m in plan["members"]))
        if lockstep:
            opts += ",network:GGPOMaxPrediction=2"
        if profile.get("party"):
            # O patch: todos os gabinetes na ordem da festa, o lugar deste e os
            # controles de cada um (as portas vao nessa ordem). ";" porque a
            # virgula separa as opcoes do -config.
            members = sorted(plan["members"], key=lambda m: m["number"])
            opts += ",network:GGPOPeers=%s,network:GGPOPlayerNum=%d,network:GGPOSlots=%s" % (
                ";".join(m["ip"] for m in members), number, ";".join(str(m.get("take", 1)) for m in members))
        return ["-config", opts]
    if emu == "dolphin":
        # O net play do Dolphin pela linha de comando (o patch): o numero 1 abre a
        # sessao e comeca quando os gabinetes da festa chegam; os outros se
        # conectam a ele (e tentam de novo ate ele abrir). Direto, sem o servidor
        # de travessia nem UPnP; -b: o Dolphin fecha quando o jogo acaba.
        host = next(m["ip"] for m in plan["members"] if m["number"] == 1)
        args = ["-b", "--netplay", "host" if number == 1 else "join", "--netplay_players", str(plan["n"])]
        # BufferSize: o atraso de entrada do Dolphin (sem rollback); 5 de fabrica, 2 no cabo.
        buffer = plan.get("input_delay") or 2              # online: pelo ping
        for key, value in (("TraversalChoice", "direct"), ("UseUPNP", "False"), ("BufferSize", buffer), ("HostPort", port),
                           ("ConnectPort", port), ("Address", host), ("Nickname", "P%d" % number)):
            args += ["-C", "Dolphin.NetPlay.%s=%s" % (key, value)]
        return args
    if emu == "flycast":
        # A rede do Naomi do Flycast (UDP, porta 37391): o numero 1 e o servidor, os outros se
        # conectam a ele. O UPnP fica desligado: nada de pedir ao roteador (e a Internet) que
        # abra a porta.
        role = "network:Enable=yes,network:ActAsServer=yes" if number == 1 else \
            "network:Enable=yes,network:ActAsServer=no,network:server=%s" % plan["members"][0]["ip"]
        return ["-config", role + ",network:EnableUPnP=no"]
    if emu == "groovymame":
        # A cadeia: a cabeca nao conecta ninguem e o fim nao escuta.
        return ["-comm_localhost", "" if number == plan["n"] else "0.0.0.0", "-comm_localport", str(port),
                "-comm_remotehost", nxt or "", "-comm_remoteport", str(port)]
    return []


MAME_PARTY_DELAY = 0
MAME_ROLLBACK_WINDOW = 8        # quadros que o rollback refaz no maximo (mais atras, espera)

# O FairPlay v2 num duelo online (Link.fairplay): o GroovyMAME sem truques
# (o -nocheat de toda party, sem os plugins cheat e autofire) e, no
# default.cfg da pasta da party, as teclas da interface que mudam o jogo de
# um lado so sem atalho (salvar e carregar o estado, pausa, avanco rapido,
# voltar, o truque, o reset): o lockstep seguiria, mas os dois jogos ja nao
# seriam o mesmo.
# O mapeamento do painel no GroovyMAME (config/fliperos-buttons): o ctrlr com
# os comandos de cada jogador. Numa party em que este gabinete e o jogador 2
# (ou 3...), a party usa uma copia com os jogadores trocados (mame_party_ctrlr):
# o controle do P1 daqui joga com o jogador que a party deu.
MAME_CTRLR = os.path.join(".mame", "ctrlr", "fliperos.cfg")
MAME_PARTY_CTRLR = "fliperos-party"
MAME_MAX_PLAYERS = 10
_MAME_PLAYER_PORT = re.compile(r'type="(P|START|COIN)(\d+)(_[A-Z0-9_]+)?"')
# Sem o mapeamento do Setup: o padrao do MAME (src/emu/inpttype.ipp) do P1 e do P2.
MAME_DEFAULT_KEYS = {1: {"JOYSTICK_UP": "UP", "JOYSTICK_DOWN": "DOWN", "JOYSTICK_LEFT": "LEFT",
                         "JOYSTICK_RIGHT": "RIGHT", "BUTTON1": "LCONTROL", "BUTTON2": "LALT", "BUTTON3": "SPACE",
                         "BUTTON4": "LSHIFT", "BUTTON5": "Z", "BUTTON6": "X", "START": "1", "COIN": "5"},
                     2: {"JOYSTICK_UP": "R", "JOYSTICK_DOWN": "F", "JOYSTICK_LEFT": "D", "JOYSTICK_RIGHT": "G",
                         "BUTTON1": "A", "BUTTON2": "S", "BUTTON3": "Q", "BUTTON4": "W", "BUTTON5": "E",
                         "START": "2", "COIN": "6"}}
MAME_DEFAULT_JOY = {"JOYSTICK_UP": "YAXIS_UP_SWITCH", "JOYSTICK_DOWN": "YAXIS_DOWN_SWITCH",
                    "JOYSTICK_LEFT": "XAXIS_LEFT_SWITCH", "JOYSTICK_RIGHT": "XAXIS_RIGHT_SWITCH",
                    "START": "START", "COIN": "SELECT"}


def mame_party_players(first, take, most=MAME_MAX_PLAYERS):
    """Os jogadores trocados de uma party: o jogador k daqui (1..take) vira o
    first+k-1 do jogo, e os que sairam do lugar ficam com os que sobraram, na
    ordem. {jogador do mapeamento: jogador do jogo}."""
    targets = list(range(first, first + take))
    swap = {k: t for k, t in enumerate(targets, 1)}
    rest_old = [p for p in range(1, most + 1) if p not in swap]
    rest_new = [p for p in range(1, most + 1) if p not in targets]
    swap.update(zip(rest_old, rest_new))
    return swap


def mame_default_ctrlr(take):
    """O mapeamento padrao do MAME dos jogadores daqui (o teclado e o
    joystick de cada um), para trocar de lugar quando nao ha o do Setup."""
    ports = []
    for k in range(1, take + 1):
        keys = MAME_DEFAULT_KEYS.get(k, {})
        for name in ("JOYSTICK_UP", "JOYSTICK_DOWN", "JOYSTICK_LEFT", "JOYSTICK_RIGHT", "START", "COIN") + \
                tuple("BUTTON%d" % n for n in range(1, 9)):
            seq = ["KEYCODE_%s" % keys[name]] if name in keys else []
            seq.append("JOYCODE_%d_%s" % (k, MAME_DEFAULT_JOY.get(name, name)))
            port = ("%s%d" % (name, k)) if name in ("START", "COIN") else "P%d_%s" % (k, name)
            ports.append('            <port type="%s">\n                <newseq type="standard">%s</newseq>\n'
                         '            </port>\n' % (port, " OR ".join(seq)))
    return ('<?xml version="1.0"?>\n<mameconfig version="10">\n    <system name="default">\n        <input>\n'
            + "".join(ports) + "        </input>\n    </system>\n</mameconfig>\n")


def mame_party_ctrlr(text, first, take):
    """O ctrlr com os jogadores trocados (mame_party_players): as portas de
    cada jogador (P1_..., START1, COIN1) vao para o jogador do jogo; os
    comandos (o joystick, a tecla, a pistola daqui) ficam onde estao."""
    swap = mame_party_players(first, take)

    def port(m):
        n = swap.get(int(m.group(2)), int(m.group(2)))
        return 'type="%s%d%s"' % (m.group(1), n, m.group(3) or "")
    return _MAME_PLAYER_PORT.sub(port, text)


def write_party_ctrlr(home, base, first, take):
    """A copia do mapeamento para a party (base/ctrlr), so quando este
    gabinete nao e o jogador 1; os argumentos que a usam, ou []."""
    if first == 1:
        return []
    try:
        with open(os.path.join(home, MAME_CTRLR), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        text = mame_default_ctrlr(take)
    folder = os.path.join(base, "ctrlr")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, MAME_PARTY_CTRLR + ".cfg"), "w", encoding="utf-8") as f:
        f.write(mame_party_ctrlr(text, first, take))
    return ["-ctrlrpath", folder, "-ctrlr", MAME_PARTY_CTRLR]


MAME_FAIRPLAY_ARGS = ["-noplugin", "cheat", "-noplugin", "autofire", "-norewind"]
MAME_FAIRPLAY_KEYS = ("UI_SAVE_STATE", "UI_LOAD_STATE", "UI_SAVE_STATE_QUICK", "UI_LOAD_STATE_QUICK", "UI_PAUSE",
                      "UI_PAUSE_SINGLE", "UI_REWIND_SINGLE", "UI_FAST_FORWARD", "UI_THROTTLE", "UI_FRAMESKIP_DEC",
                      "UI_FRAMESKIP_INC", "UI_TOGGLE_CHEAT", "UI_RESET_MACHINE", "UI_SOFT_RESET")


def mame_fairplay_cfg(keys=MAME_FAIRPLAY_KEYS):
    """O default.cfg do duelo: as teclas da interface acima sem atalho."""
    ports = "".join('            <port type="%s">\n                <newseq type="standard">NONE</newseq>\n'
                    '            </port>\n' % k for k in keys)
    return ('<?xml version="1.0"?>\n<mameconfig version="10">\n    <system name="default">\n'
            '        <input>\n%s        </input>\n    </system>\n</mameconfig>\n' % ports)


def mame_needed_sets(binary, game, run=None, depth=4):
    """Os outros sets que o jogo precisa para abrir, pelo -listxml do binario:
    o pai e a BIOS (o romof, ate o fim: um clone do Neo Geo leva o pai e o
    neogeo) e os dispositivos com ROM (o qsound do CPS2). Na ordem, sem o
    proprio jogo. Sem o binario ou sem o jogo nele, vazia."""
    import subprocess
    import xml.etree.ElementTree as ET
    run = run or subprocess.run
    out, seen, todo = [], {game}, [game]
    while todo and depth > 0:
        name, depth = todo.pop(0), depth - 1
        try:
            root = ET.fromstring(run([binary, "-listxml", name], capture_output=True, timeout=20).stdout)
        except (OSError, subprocess.SubprocessError, ET.ParseError):
            continue
        for m in root.iter("machine"):
            dumped = any(r.get("status") != "nodump" for r in m.iter("rom"))
            mname = m.get("name")
            if mname == name:
                parent = m.get("romof")
                if parent and parent not in seen:
                    seen.add(parent)
                    out.append(parent)
                    todo.append(parent)
            elif dumped and mname and mname not in seen:
                seen.add(mname)
                out.append(mname)
    return out


def mame_needed_files(system_key, folder, game, home, run=None):
    """No MAME e no HBMAME, os arquivos dos outros sets que o jogo precisa
    (mame_needed_sets: o pai, a BIOS como o neogeo, os dispositivos como o
    qsound), onde este gabinete os tem: a pasta do jogo, a das BIOS dela
    (~/bios/<pasta>) ou a do MAME (~/bios/mame), como no rompath. A party
    serve todos: quem entra sem eles recebe tudo, e o jogo abre. Outro
    sistema, ou sem o binario: vazia."""
    key = (system_key or "").split("/")[0]
    if key not in MAME_SYSTEMS + HBMAME_SYSTEMS:
        return []
    binary = HBGROOVYMAME if key in HBMAME_SYSTEMS else GROOVYMAME
    if run is None and not os.access(binary, os.X_OK):
        return []
    folders = [os.path.join(home, "roms", key), folder, os.path.join(home, "bios", key),
               os.path.join(home, "bios", "mame")]
    out = []
    for name in mame_needed_sets(binary, game, run):
        for where in folders:
            path = next((os.path.join(where, name + ext) for ext in (".zip", ".7z")
                         if where and os.path.isfile(os.path.join(where, name + ext))), None)
            if path:
                out.append(path)
                break
    return out


# O que quem entra numa party aceita gravar: so nas pastas de jogos e de
# BIOS do proprio home, nunca fora delas (o caminho vem do anfitriao).
FETCH_ROOTS = ("roms", "bios")


def fetch_path_ok(path):
    """O caminho de um arquivo do manifesto e de jogo: relativo, sem "..",
    dentro de FETCH_ROOTS."""
    if not isinstance(path, str) or not path or "\\" in path or "\0" in path:
        return False
    norm = os.path.normpath(path)
    parts = norm.split(os.sep)
    return (not os.path.isabs(norm) and norm == path and ".." not in parts and len(parts) >= 2
            and parts[0] in FETCH_ROOTS)


FREE_PLAY = re.compile(r"^free ?play$", re.I)
FREE_PLAY_ON = ("on", "yes")


def mame_freeplay_ports(xml, game):
    """As DIP switches que poem o jogo em free play, do -listxml do jogo:
    [(tag, mask, defvalue, value)]. A chave "Free Play" (On/Yes) e, sem ela,
    o "Free Play" do Coinage (Coin A, Coin B...). Ja de fabrica: fica fora.
    Sem nenhuma (o CPS2, os Konami: o free play e do menu de servico, na
    EEPROM), vazia."""
    import xml.etree.ElementTree as ET
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return []
    machine = next((m for m in root.iter("machine") if m.get("name") == game), None)
    if machine is None:
        return []
    switch, coinage = [], []
    for dip in machine.iter("dipswitch"):
        values = dip.findall("dipvalue")
        default = next((v.get("value") for v in values if v.get("default") == "yes"), None)
        if FREE_PLAY.match(dip.get("name") or ""):
            pick = next((v for v in values if (v.get("name") or "").lower() in FREE_PLAY_ON), None)
            into = switch
        else:
            pick = next((v for v in values if FREE_PLAY.match(v.get("name") or "")), None)
            into = coinage
        if pick is None or default is None or not dip.get("tag") or not dip.get("mask"):
            continue
        if pick.get("value") != default:
            into.append((":" + dip.get("tag").lstrip(":"), dip.get("mask"), default, pick.get("value")))
    return switch or coinage


def mame_freeplay_cfg(binary, game, run=None):
    """O <jogo>.cfg da party com o jogo em free play (mame_freeplay_ports),
    ou None quando ele nao tem a DIP (ou o -listxml falha). Os dois lados
    tem o mesmo GroovyMAME (o mesmo update): o mesmo cfg, o mesmo comeco."""
    import subprocess
    run = run or subprocess.run
    try:
        out = run([binary, "-listxml", game], capture_output=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    ports = mame_freeplay_ports(out, game)
    if not ports:
        return None
    lines = "".join('            <port tag="%s" type="DIPSWITCH" mask="%s" defvalue="%s" value="%s" />\n' % p
                    for p in ports)
    return ('<?xml version="1.0"?>\n<mameconfig version="10">\n    <system name="%s">\n'
            '        <input>\n%s        </input>\n    </system>\n</mameconfig>\n' % (game, lines))


PARTY_LOGS_KEEP = 10            # logs de party guardados (~/.cache/fliperos/party-logs)
HITCH_MS = 25.0                 # um quadro mais longo que isso e uma travada que se ve


def party_log(home):
    return os.path.join(home, ".cache", "fliperos", "party-mame", "lockstep.log")


def net_log(profile, home):
    """O log de rede do jogo online deste perfil, no formato do lockstep.log
    (net_summary le os tres): o GroovyMAME escreve o da party, o Flycast
    (patch 0007) e o RetroArch (patch 0002) escrevem o seu em ~/.cache/fliperos
    a cada sessao. None se o emulador nao escreve um (o Dolphin)."""
    profile = profile or {}
    cache = os.path.join(home, ".cache", "fliperos")
    if profile.get("lockstep"):
        return party_log(home)
    if profile.get("ggpo"):
        return os.path.join(cache, "flycast-net.log")
    if profile.get("fbneo"):
        return os.path.join(cache, "fbneo-net.log")
    if profile.get("emulator") == "retroarch":
        return os.path.join(cache, "retroarch-net.log")
    return None


def keep_party_log(home):
    """O lockstep.log da party de antes vai para ~/.cache/fliperos/party-logs
    (AAAAMMDD-HHMMSS-jogo.log, os PARTY_LOGS_KEEP mais novos): a pasta da party
    e apagada a cada jogo, e sem o log nao da para ver por que uma partida
    travou. O caminho guardado, ou None (sem log)."""
    src = party_log(home)
    try:
        if os.path.getsize(src) == 0:
            return None
        with open(src, encoding="ascii", errors="replace") as f:
            head = f.read(4096)
        when = time.strftime("%Y%m%d-%H%M%S", time.localtime(os.path.getmtime(src)))
    except OSError:
        return None
    m = re.search(r"native lockstep: game ([A-Za-z0-9_]+)", head)
    folder = os.path.join(home, ".cache", "fliperos", "party-logs")
    dest = os.path.join(folder, "%s-%s.log" % (when, m.group(1) if m else "game"))
    try:
        os.makedirs(folder, exist_ok=True)
        os.replace(src, dest)
        logs = sorted(n for n in os.listdir(folder) if n.endswith(".log"))
        for old in logs[:-PARTY_LOGS_KEEP]:
            os.unlink(os.path.join(folder, old))
    except OSError:
        return None
    return dest


def net_summary(path):
    """Como a rede andou numa party do GroovyMAME, pelo lockstep.log: as linhas
    "f quadro dt esperou adiante rtt" de cada quadro (valem mesmo se o jogo
    caiu sem o "end") e o fim do patch (resends, rollback). None sem log.
    frames, waits (quadros que esperaram mais de 1 ms), waited_ms, worst_ms,
    hitches (quadros com mais de HITCH_MS), rtt_med/rtt_max (ms, do jogo),
    delay, mode (lockstep/rollback), resends, rollbacks, resim, deepest,
    synced (quadros devolvidos pela sincronia de tempo; None num binario sem ela)."""
    try:
        with open(path, encoding="ascii", errors="replace") as f:
            text = f.read()
    except OSError:
        return None
    out = {"frames": 0, "waits": 0, "waited_ms": 0.0, "worst_ms": 0.0, "hitches": 0,
           "rtt_med": None, "rtt_max": None, "delay": None, "mode": "lockstep",
           "resends": None, "rollbacks": None, "resim": None, "deepest": None, "synced": None}
    rtts = []
    for line in text.splitlines():
        if not line.startswith("f "):
            continue
        parts = line.split()
        try:
            dt, waited, rtt = float(parts[2]), float(parts[3]), float(parts[5])
        except (IndexError, ValueError):
            continue
        out["frames"] += 1
        out["waits"] += waited > 1
        out["waited_ms"] += waited
        out["worst_ms"] = max(out["worst_ms"], waited)
        out["hitches"] += dt > HITCH_MS
        if rtt > 0:
            rtts.append(rtt)
    if rtts:
        rtts.sort()
        out["rtt_med"], out["rtt_max"] = round(rtts[len(rtts) // 2], 1), round(rtts[-1], 1)
    out["waited_ms"], out["worst_ms"] = round(out["waited_ms"]), round(out["worst_ms"], 1)
    m = re.search(r", delay (\d+), \d+ ports", text)
    if m:
        out["delay"] = int(m.group(1))
    if re.search(r"(^|\s)rollback: window \d+", text):
        out["mode"] = "rollback"
    m = re.search(r"end: \d+ frames, .*?, (\d+) resends", text)
    if m:
        out["resends"] = int(m.group(1))
    m = re.search(r"rollback: (\d+) times back, (\d+) frames again \(deepest (\d+)\)", text)
    if m:
        out["rollbacks"], out["resim"], out["deepest"] = (int(g) for g in m.groups())
    m = re.search(r"time sync: (\d+) frames given back", text)
    if m:
        out["synced"] = int(m.group(1))
    synced = re.findall(r"time sync at frame \d+: (\d+) frames back", text)
    if synced and out["synced"] is None:
        out["synced"] = sum(int(n) for n in synced)     # (o jogo ainda roda: os pedidos ate aqui)
    return out if out["frames"] or out["resends"] is not None else None


def mame_lockstep_args(profile, plan, number, home, fairplay=False, game=None, run=None):
    """A party do GroovyMAME com o lockstep patch: uma pasta so dela
    (~/.cache/fliperos/party-mame) com o fliperos-lockstep.ini no cfg (o que o
    patch le: este gabinete, todos na ordem, os jogadores daqui) e a NVRAM
    vazia. Todos partem do mesmo: a memoria de fabrica, os ajustes de fabrica
    do jogo (sem o cfg de cada um; o mapeamento do painel e o ctrlr, que
    fica), a mesma hora (-rtc), sem o hiscore (que escreve na memoria do jogo)
    e sem o autosave. Sem os truques (-nocheat) em toda party, duelo ou nao: o
    truque e os sliders de overclock da CPU so existem com o cheat ligado e
    mudam o jogo de um lado so (os dois jogos se separam). Sem atraso de
    entrada: no cabo o controle dos outros chega no mesmo quadro. fairplay
    (um duelo online): sem os plugins de truque, sem estados salvos, sem
    pausa nem avanco rapido (MAME_FAIRPLAY_ARGS). Online, com o rollback no
    plano: mode=rollback (ninguem espera o quadro do outro; o GroovyMAME volta
    e refaz os quadros quando o controle de verdade chega).
    game (o set): o jogo em free play, quando ele tem a DIP (mame_freeplay_cfg):
    na party ninguem poe ficha."""
    import shutil
    base = os.path.join(home, ".cache", "fliperos", "party-mame")
    keep_party_log(home)
    shutil.rmtree(base, ignore_errors=True)
    cfg, nvram = os.path.join(base, "cfg"), os.path.join(base, "nvram")
    os.makedirs(cfg)
    os.makedirs(nvram)
    members = sorted(plan["members"], key=lambda m: m["number"])
    me = next((m for m in members if m["number"] == number), {"first": number, "take": 1})
    first, take = me.get("first", number), me.get("take", 1)
    with open(os.path.join(cfg, "fliperos-lockstep.ini"), "w") as f:
        f.write("transport=native\nme=%d\npeers=%s\nplayers=%s\ndelay=%d\nport=%d\nlog=%s\n" % (
            number, ",".join(m["ip"] for m in members), ",".join(str(p) for p in range(first, first + take)),
            plan.get("input_delay") or MAME_PARTY_DELAY, profile["port"], os.path.join(base, "lockstep.log")))
        if plan.get("rollback"):
            f.write("mode=rollback\nwindow=%d\n" % MAME_ROLLBACK_WINDOW)
    args = ["-cfg_directory", cfg, "-nvram_directory", nvram, "-noplugin", "hiscore", "-noautosave",
            "-nocheat", "-rtc", plan.get("rtc") or time.strftime("%Y%m%d%H%M%S")]
    # O jogador 2 (ou 3...) da party joga com o controle do P1 daqui.
    args += write_party_ctrlr(home, base, first, take)
    if fairplay:
        with open(os.path.join(cfg, "default.cfg"), "w") as f:
            f.write(mame_fairplay_cfg())
        args += MAME_FAIRPLAY_ARGS
    if game:
        system = (profile.get("systems") or [""])[0].split("/")[0]
        binary = HBGROOVYMAME if system in HBMAME_SYSTEMS else GROOVYMAME
        text = mame_freeplay_cfg(binary, game, run)
        if text:
            with open(os.path.join(cfg, game + ".cfg"), "w") as f:
                f.write(text)
    return args


def sm2_keys(profile, plan, number, ip):
    """As chaves de [network] do ini do SM2-Emu (o parser as le em qualquer
    lugar do arquivo): o anel de UDP."""
    return {"link_enabled": "true", "link_local_ip": "", "link_port": str(profile["port"]),
            "link_next_ip": neighbour(profile, plan, number), "link_next_port": str(profile["port"])}


def command(profile, base, plan, number, game):
    """O comando do jogo em link. base: o do frontend (fedata command), que
    termina no nome do jogo (sm2emu, groovymame) ou no arquivo (sm2emu do Model 3)."""
    argv = list(base)
    extra = link_args(profile, plan, number)
    if profile["emulator"] == "sm2emu":
        # --game antes do jogo: o x11-run le o ultimo argumento como o jogo. O
        # set do perfil (game), quando ha: o das NVRAMs (scud.zip as fez no scudau).
        return argv[:-1] + ["--game", profile.get("game") or game] + argv[-1:]
    if len(argv) > 1 and argv[-2] in ("-e", "--exec"):
        # O Dolphin: o arquivo vem depois do -e.
        return argv[:-2] + extra + argv[-2:]
    return argv[:-1] + extra + argv[-1:]


INPUT_DEVICES = os.environ.get("FLIPEROS_INPUT_DEVICES", "/proc/bus/input/devices")


def connected_joysticks(path=None):
    """Quantos joysticks estao ligados agora (os aparelhos com js do
    /proc/bus/input/devices; a mesma conta do fliperos-buttons players, sem as
    pistolas de luz: o aparelho que tambem e mouse nao e um jogador)."""
    count = 0
    try:
        with open(path or INPUT_DEVICES, encoding="utf-8", errors="replace") as f:
            for line in f:
                if (line.startswith("H: Handlers=") and re.search(r"\bjs\d+\b", line)
                        and not re.search(r"\bmouse\d+\b", line)):
                    count += 1
    except OSError:
        return None
    return count


def local_players(path=None, proc=None):
    """Quantos jogadores este gabinete tem agora: os do Button mapping
    (/etc/fliperos/buttons.map) cujo controle esta ligado. Soltar um controle
    tira o jogador dele, e ligar de volta o devolve; o de teclado (encoder que
    se diz teclado) conta sempre. FLIPEROS_LOCAL_PLAYERS manda; sem mapa, 2; e
    nunca menos de 1 (o gabinete ainda joga, ao menos pelo teclado)."""
    forced = os.environ.get("FLIPEROS_LOCAL_PLAYERS")
    if forced and forced.isdigit() and int(forced) > 0:
        return int(forced)
    index = {}
    try:
        with open(path or BUTTONS_MAP, encoding="utf-8") as f:
            for line in f:
                parts = line.split(None, 3)
                if len(parts) >= 3 and parts[0].isdigit() and parts[2].lstrip("-").isdigit():
                    index.setdefault(int(parts[0]), []).append(int(parts[2]))
    except OSError:
        pass
    if not index:
        return 2
    connected = connected_joysticks(proc)
    if connected is None:
        return len(index)
    active = [p for p, idx in index.items() if all(i < 0 for i in idx) or all(i < connected for i in idx if i >= 0)]
    return max(1, len(active))


_fbneo = {}


def fbneo_sets(path=None):
    """Os sets do FBNeo, de todos os sistemas (o indice do fliperos-fbneo:
    "pasta<TAB>set<TAB>pai<TAB>crcs"; um de console o fliperos-kms-run poe na
    pasta do sistema). Vazio se nao ha indice: sem ele nenhum jogo do FBNeo tem
    net play."""
    path = path or FBNEO_INDEX
    if path not in _fbneo:
        sets = set()
        try:
            with lzma.open(path, "rt", encoding="utf-8") as f:
                for line in f:
                    parts = line.rstrip("\n").split("\t")
                    if len(parts) >= 2:
                        sets.add(parts[1])
        except (OSError, lzma.LZMAError, EOFError):
            pass
        _fbneo[path] = frozenset(sets)
    return _fbneo[path]


_states = {}


def netplay_core(system_key):
    """O core de uma pasta do RetroArch (retroarch/<core>) que faz net play, ou
    None: instalado e com savestate_features = "deterministic" no .info, que e
    o que o proprio RetroArch pede para o net play (o MAME 2010 nao salva
    estado, o Flycast so "serialized")."""
    if not (system_key or "").startswith("retroarch/"):
        return None
    core = system_key.split("/", 1)[1]
    so = os.path.join(RA_CORES, core + "_libretro.so")
    info = os.path.join(RA_INFO, core + "_libretro.info")
    if info not in _states:
        state = ""
        try:
            with open(info, encoding="utf-8", errors="replace") as f:
                for line in f:
                    key, _, value = line.partition("=")
                    if key.strip() == "savestate_features":
                        state = value.strip().strip('"')
        except OSError:
            pass
        _states[info] = state
    return so if _states[info] == "deterministic" and os.path.isfile(so) else None


_patched = {}
_scanning = set()
# O frontend desenha a 60 quadros por segundo: ler um binario de dezenas ou
# centenas de MB no meio de um quadro (o Dolphin, o Flycast, o GroovyMAME, na
# primeira vez que um jogo deles aparece na lista: a troca de sistema) parava a
# tela por 0,3 s ou mais. Com NONBLOCKING (ligado pelo frontend), a leitura vai
# para uma thread, a pergunta responde "nao" ate ela acabar e o aquecimento
# (warm_scans, na abertura) ja a deixa pronta antes de alguem trocar de sistema.
NONBLOCKING = False


def _scan(key, path, needle):
    found, tail = False, b""
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                if needle in tail + chunk:
                    found = True
                    break
                tail = chunk[-32:]
    except OSError:
        pass
    _patched[key] = found
    _scanning.discard(key)
    return found


def binary_has(path, needle):
    """O binario tem o texto (a opcao de um patch do FliperOS)? Lido uma vez
    por arquivo e data; com NONBLOCKING, lido em segundo plano (False ate ele
    terminar)."""
    try:
        key = (path, os.stat(path).st_mtime, needle)
    except OSError:
        return False
    if key in _patched:
        return _patched[key]
    if not NONBLOCKING:
        return _scan(key, path, needle)
    if key not in _scanning:
        _scanning.add(key)
        threading.Thread(target=_scan, args=(key, path, needle), daemon=True).start()
    return False


def warm_scans():
    """Pergunta de uma vez o que o frontend vai perguntar a cada jogo (se o
    Dolphin, o Flycast e o GroovyMAME instalados tem os patches do FliperOS),
    em segundo plano, para a troca de sistema nao esperar a leitura."""
    for ask in (dolphin_netplay, flycast_party, flycast_lockstep, mame_lockstep, mame_rollback, hbmame_lockstep,
                hbmame_rollback):
        try:
            ask()
        except OSError:
            pass


def dolphin_netplay(path=None):
    """O Dolphin instalado tem o --netplay do patch do FliperOS?"""
    return binary_has(path or DOLPHIN, b"netplay_players")


def flycast_party(path=None):
    """O Flycast instalado tem o GGPO de varios gabinetes do patch do FliperOS
    (network:GGPOPeers)? Sem ele, o GGPO e de dois, um jogador em cada."""
    return binary_has(path or FLYCAST, b"GGPOPeers")


def flycast_lockstep(path=None):
    """O Flycast instalado tem o lockstep patch (0005, o limite de previsao
    network:GGPOMaxPrediction), o da party travada como um link de arcade?"""
    return binary_has(path or FLYCAST, b"GGPOMaxPrediction")


def fbneo_ggpo():
    """O FBNeo das partidas online (o pacote fliperos-fbneo-ggpo) esta aqui? So
    o pacote poe um fbneo em /usr/local/bin."""
    return os.access(FBNEO_GGPO, os.X_OK) and os.access(FBNEO_GGPO_RUN, os.X_OK)


def cps2recomp_version(app=None):
    """A versao do CPS-2 Recomp que roda aqui (o SOURCE.txt da copia: ".../tree/v2.7.0"),
    ou None sem ele instalado."""
    folder = os.path.join(app or CPS2_APP, "CPS2Recomp")
    if not os.access(os.path.join(folder, "cps2recomp-launcher"), os.X_OK):
        return None
    try:
        with open(os.path.join(folder, "SOURCE.txt"), encoding="utf-8", errors="replace") as f:
            m = re.search(r"/tree/v([0-9][0-9.]*)", f.read(4096))
    except OSError:
        return None
    return m.group(1).rstrip(".") if m else None


def cps2recomp_sets(app=None):
    """Os sets que a copia do CPS-2 Recomp abre (o sets.tsv que o fliperos-cps2recomp
    guarda: "set<TAB>jogo", e o pai de um deles)."""
    out = set()
    try:
        with open(os.path.join(app or CPS2_APP, "sets.tsv"), encoding="utf-8", errors="replace") as f:
            for line in f:
                if not line.startswith("#") and "\t" in line:
                    out.add(line.split("\t", 1)[0].strip().lower())
    except OSError:
        pass
    return out


def mame_lockstep(path=None):
    """O GroovyMAME instalado tem o lockstep patch (o do pacote; o release que
    o mais novo do Setup baixa nao tem)?"""
    return binary_has(path or GROOVYMAME, b"native lockstep: game")


def mame_rollback(path=None):
    """O GroovyMAME instalado tem o rollback (packaging/patches/groovymame/
    0002-rollback.patch: mode=rollback no fliperos-lockstep.ini)?"""
    return binary_has(path or GROOVYMAME, b"times back, %d frames again")


def hbmame_lockstep(path=None):
    """O hbgroovymame instalado tem o lockstep patch (o do pacote)? Sem o
    pacote (a pasta hbmame ainda sem o programa), nao ha party."""
    return binary_has(path or HBGROOVYMAME, b"native lockstep: game")


def hbmame_rollback(path=None):
    """O hbgroovymame instalado tem o rollback (o mesmo 0002 do groovymame)?"""
    return binary_has(path or HBGROOVYMAME, b"times back, %d frames again")


# Os jogos cujo driver tem save state (savestate="supported" no -listxml do
# binario), um set por linha: o pacote os gera no build
# (packaging/assets/groovymame/savestate-list.py). O Matchmaker so lista e so
# abre party destes, porque o rollback salva e volta o estado a cada quadro.
SAVESTATE_LIST = "savestate-supported.txt"
GROOVYMAME_SHARE = os.environ.get("FLIPEROS_GROOVYMAME_SHARE", "/usr/local/share/groovymame")
HBGROOVYMAME_SHARE = os.environ.get("FLIPEROS_HBGROOVYMAME_SHARE", "/usr/local/share/hbgroovymame")
_savestate = {}


def savestate_sets(system_key):
    """Os sets com save state do GroovyMAME (pasta mame) ou do hbgroovymame
    (hbmame), num frozenset; None sem a lista (um pacote anterior a ela, ou
    outro sistema)."""
    base = emulator_key(system_key or "").split("/")[0]
    share = {"mame": GROOVYMAME_SHARE, "hbmame": HBGROOVYMAME_SHARE}.get(base)
    if share is None:
        return None
    path = os.path.join(share, SAVESTATE_LIST)
    try:
        key = (path, os.stat(path).st_mtime)
    except OSError:
        return None
    if _savestate.get(path, (None,))[0] != key:
        try:
            with open(path, encoding="utf-8") as f:
                names = frozenset(line.strip().lower() for line in f if line.strip())
        except OSError:
            return None
        _savestate[path] = (key, names)
    return _savestate[path][1]


def netplay_profile(system_key, name, players, local, sets=None):
    """O perfil de net play de um jogo, ou None. Numa pasta de core do
    RetroArch que faz net play (netplay_core; na do FBNeo, so um set que o
    FBNeo conhece), um jogo com mais jogadores do que controles aqui: cada
    gabinete entra com os jogadores dos seus controles. No Naomi e no
    Atomiswave, o GGPO do Flycast: um jogo de dois ou mais jogadores, dois
    gabinetes com um jogador cada. No Dolphin, de dois a quatro gabinetes,
    um jogador cada. Na pasta do MAME, com o lockstep patch do GroovyMAME,
    todos os jogadores do jogo (ate 10), de dois gabinetes a um por jogador,
    cada um com os seus controles. Na pasta do FBNeo standalone (fbneo), o
    GGPO dele: de dois a quatro gabinetes, um jogador cada. Quem abre e o primeiro. No RetroArch (late) quem abre
    nao espera ninguem: o jogo abre na hora e os outros entram com ele
    andando, como o net play do RetroArch deixa; o GGPO e o Dolphin precisam
    de todos no comeco. Um console do Batocera filesystem vale pelo que o
    abre (emulator_key)."""
    system_key = emulator_key(system_key)
    try:
        n = int(players)
    except (TypeError, ValueError):
        top, _, core = (system_key or "").partition("/")
        if top == "dreamcast":
            n = DC_PLAYERS
        elif top == "retroarch" and core and not core.startswith(ARCADE_CORES):
            n = CONSOLE_PLAYERS
        else:
            return None
    if (system_key or "").split("/")[0] in GGPO_SYSTEMS:
        if n < 2:
            return None
        if flycast_party():
            # O patch: os jogadores do jogo (ate as quatro portas), de dois a
            # quatro gabinetes, cada um com os seus controles. Comeca com todos.
            m = min(n, 4)
            return {"id": "netplay", "title": name, "emulator": "flycast", "systems": [system_key], "sets": [name],
                    "min": 2, "max": m, "players": m, "fixed": False, "order": "master-first", "step": 3,
                    "port": PORT_GGPO, "netplay": True, "ggpo": True, "party": True}
        return {"id": "netplay", "title": name, "emulator": "flycast", "systems": [system_key], "sets": [name],
                "min": 2, "max": 2, "players": 2, "take": 1, "fixed": True, "order": "master-first", "step": 6,
                "port": PORT_GGPO, "netplay": True, "ggpo": True}
    if (system_key or "").split("/")[0] in MAME_SYSTEMS + HBMAME_SYSTEMS:
        # A pasta mame, no GroovyMAME; a hbmame, no hbgroovymame: cada um com o seu binario.
        has_lockstep = hbmame_lockstep if (system_key or "").split("/")[0] in HBMAME_SYSTEMS else mame_lockstep
        if n < 2 or not has_lockstep():
            return None
        # Todos os jogadores do jogo (o lockstep patch nao tem limite: cada
        # gabinete manda so os bits dos seus), ate as portas de jogador do
        # MAME, e ate um gabinete por jogador.
        m = min(n, MAME_MAX_PLAYERS)
        prof = {"id": "netplay", "title": name, "emulator": "groovymame", "systems": [system_key], "sets": [name],
                "min": 2, "max": m, "players": m, "fixed": False, "order": "master-first", "step": 3,
                "port": PORT_MAME, "netplay": True, "lockstep": True}
        if (mame_rollback if has_lockstep is mame_lockstep else hbmame_rollback)():
            prof["rollback"] = True          # online (input_delay no plano): o rollback, nao o lockstep
        return prof
    if (system_key or "").split("/")[0] in DOLPHIN_SYSTEMS:
        if n < 2 or not dolphin_netplay():
            return None
        return {"id": "netplay", "title": name, "emulator": "dolphin", "systems": [system_key], "sets": [name],
                "min": 2, "max": min(n, 4), "players": min(n, 4), "take": 1, "fixed": False,
                "order": "master-first", "step": 3, "port": PORT_DOLPHIN, "netplay": True, "dolphin": True}
    if (system_key or "").split("/")[0] == "fbneo":
        # A pasta do FBNeo standalone, com o GGPO (fliperos-fbneo-ggpo): um
        # jogador por gabinete, de dois ate os jogadores do jogo (no maximo
        # quatro), todos do comeco. So um set que o FBNeo conhece.
        if n < 2 or not fbneo_ggpo() or name not in (fbneo_sets() if sets is None else sets):
            return None
        m = min(n, 4)
        return {"id": "netplay", "title": name, "emulator": "fbneo", "systems": [system_key], "sets": [name],
                "min": 2, "max": m, "players": m, "take": 1, "fixed": False, "order": "master-first", "step": 3,
                "port": PORT_FBNEO, "netplay": True, "fbneo": True, "rollback": True}
    if (system_key or "").split("/")[0] in CPS2_SYSTEMS:
        # O CPS-2 Recomp: o rollback do jogo, dois gabinetes, um jogador em cada,
        # todos do comeco. So um set que a copia daqui abre; "build" e a versao dela.
        version = cps2recomp_version()
        if n < 2 or not version or (name or "").lower() not in (cps2recomp_sets() if sets is None else sets):
            return None
        return {"id": "netplay", "title": name, "emulator": "cps2recomp", "systems": [system_key], "sets": [name],
                "min": 2, "max": 2, "players": 2, "take": 1, "fixed": True, "order": "master-first", "step": 3,
                "port": PORT_CPS2, "netplay": True, "cps2recomp": True, "rollback": True, "build": version}
    core = netplay_core(system_key)
    if not core or n <= local:
        return None
    if system_key == "retroarch/fbneo" and name not in (fbneo_sets() if sets is None else sets):
        return None
    return {"id": "netplay", "title": name, "emulator": "retroarch", "systems": [system_key], "sets": [name],
            "min": 2, "max": n, "players": n, "fixed": False, "order": "master-first", "step": 6,
            "port": PORT_NETPLAY, "netplay": True, "late": True, "core": core}


def online_profile(system_key, name, players, local=1):
    """O perfil da party online (o Matchmaker, um controle por gabinete), ou
    None: so rollback (o GGPO, o net play do RetroArch, o patch do
    GroovyMAME); nada de lockstep nem do Dolphin. O mesmo para o azulejo
    ONLINE do frontend e para o Matchmaker: um jogo de um jogador so no MAME
    tinha o ONLINE e o Matchmaker voltava com THIS GAME HAS NO ONLINE PARTY."""
    prof = netplay_profile(system_key, name, players, local)
    if not prof or prof.get("dolphin") or (prof.get("lockstep") and not prof.get("rollback")):
        return None
    return dict(prof)


NETPLAY_CFG = """# O net play do FliperOS: so a rede local, so pelo cabo. Nada de servidor
# publico, de retransmissao nem de travessia de NAT.
netplay_public_announce = "false"
netplay_use_mitm_server = "false"
netplay_nat_traversal = "false"
netplay_input_latency_frames_min = "0"
netplay_input_latency_frames_range = "0"
netplay_check_frames = "600"
netplay_allow_slaves = "false"
netplay_max_connections = "%d"
"""


# O FairPlay v2 do RetroArch num duelo online: sem carregar estado (nem o
# automatico), sem voltar, sem avanco rapido, camera lenta, pausa ou truques,
# pelas teclas (as tres formas de cada atalho) e pelo Quick Menu.
NETPLAY_FAIRPLAY_OFF = ("savestate_auto_load", "savestate_auto_save", "rewind_enable", "netplay_allow_pausing",
                        "apply_cheats_after_load", "apply_cheats_after_toggle", "quick_menu_show_save_load_state",
                        "quick_menu_show_undo_save_load_state", "quick_menu_show_cheats")
NETPLAY_FAIRPLAY_KEYS = ("load_state", "save_state", "rewind", "hold_fast_forward", "toggle_fast_forward",
                         "hold_slowmotion", "toggle_slowmotion", "pause_toggle", "frame_advance", "cheat_toggle",
                         "cheat_index_plus", "cheat_index_minus", "reset")


def netplay_fairplay():
    return ("".join('%s = "false"\n' % k for k in NETPLAY_FAIRPLAY_OFF)
            + "".join('input_%s%s = "nul"\n' % (k, t) for k in NETPLAY_FAIRPLAY_KEYS for t in ("", "_btn", "_axis")))


# Online, o RetroArch pode subir o atraso de entrada ate esta faixa acima do
# minimo quando a rede piora (e descer de novo): o delay que se ajusta.
NETPLAY_LATENCY_RANGE = 2


def netplay_cfg(profile, slots, delay=None, fairplay=False):
    """A config do net play deste gabinete: a de cima e os jogadores que ele
    ocupa (netplay_request_device_pN), um por controle configurado. delay: o
    atraso de entrada da party online (o RetroArch refaz o resto), com uma
    faixa de NETPLAY_LATENCY_RANGE quadros que o proprio RetroArch usa conforme
    a rede anda; None no cabo (sem atraso nem faixa). fairplay (um duelo
    online): NETPLAY_FAIRPLAY_*."""
    text = NETPLAY_CFG % profile["max"]
    if delay is not None:
        text = text.replace('netplay_input_latency_frames_min = "0"',
                            'netplay_input_latency_frames_min = "%d"' % delay)
        text = text.replace('netplay_input_latency_frames_range = "0"',
                            'netplay_input_latency_frames_range = "%d"' % NETPLAY_LATENCY_RANGE)
    if fairplay:
        text += netplay_fairplay()
    return text + "".join('netplay_request_device_p%d = "true"\n' % k for k in slots)


def netplay_command(profile, plan, number, rom, name, cfg, core=None):
    """O RetroArch do net play: o numero 1 abre o jogo (--host) e os outros se
    conectam a ele (--connect), depois de o plano dar o atraso de cada um. A
    ROM vai por ultimo: o fliperos-kms-run le o jogo dali (os botoes dele, o
    set de console do FBNeo na pasta do sistema)."""
    argv = [KMS_RUN, "retroarch", "-L", core or profile["core"], "--appendconfig", cfg, "--nick", name,
            "--port", str(profile["port"])]
    if number == 1:
        return argv + ["--host", rom]
    host = next(m["ip"] for m in plan["members"] if m["number"] == 1)
    return argv + ["--connect", host, rom]


def fbneo_command(profile, plan, number, rom, log):
    """O FBNeo do GGPO (config/fliperos-fbneo-ggpo): todos os gabinetes na
    ordem da party (o numero de cada um e o lugar dele no jogo), o atraso de
    entrada do plano (online, pelo ping; no cabo, nenhum: o rollback refaz o
    raro atraso) e o log de rede que o net_summary e o FairPlay leem. A ROM por
    ultimo, como no RetroArch."""
    members = sorted(plan["members"], key=lambda m: m["number"])
    return [FBNEO_GGPO_RUN, "--ggpo-port", str(profile["port"]), "--ggpo-me", str(number),
            "--ggpo-peers", ",".join("%s:%d" % (m["ip"], profile["port"]) for m in members),
            "--ggpo-delay", str(plan.get("input_delay") or 0), "--ggpo-log", log, rom]


def cps2recomp_command(profile, plan, number, rom, name=""):
    """O CPS-2 Recomp da party (config/fliperos-cps2recomp SET.zip ARGS...): o numero 1
    hospeda na porta da party, o outro entra pelo IP dele no tunel; o online do jogo
    sem o servico do autor (os gabinetes ja se acham pela party), o atraso de entrada
    do plano e o apelido nas barras do alto."""
    port = profile["port"]
    if number == 1:
        net = ["--host", str(port)]
    else:
        host = next((m for m in plan["members"] if m["number"] == 1), plan["members"][0])
        net = ["--join", "%s:%d" % (host["ip"], port)]
    net += ["--net-service", "off", "--net-delay", str(plan.get("input_delay") or 0)]
    nick = re.sub(r"[^\w .\-]", "", name or "")[:24].strip()
    if nick:
        net += ["--net-name", nick]
    return [CPS2_RUN, rom] + net


def ini_set(path, keys):
    """Troca (ou acrescenta) as chaves no ini; devolve o texto de antes, para voltar."""
    try:
        with open(path) as f:
            before = f.read()
    except OSError:
        before = ""
    lines = before.splitlines()
    for key, value in keys.items():
        for i, line in enumerate(lines):
            if line.split("=")[0].strip() == key:
                lines[i] = "%s = %s" % (key, value)
                break
        else:
            lines.append("%s = %s" % (key, value))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return before


# ── A NVRAM de cada gabinete ───────────────────────────────────────

def nvram_files(profile, number, home, src=None):
    """(origem, destino) de cada arquivo da NVRAM deste numero, ou [] se o
    perfil nao tem (ou a pasta nao tem o arquivo desse numero)."""
    spec = profile.get("nvram")
    if not spec:
        return []
    src = src or NVRAM_SRC
    out = []
    for ext, name in spec["files"].items():
        origin = os.path.join(src, spec["dir"], "cabinet%d.%s" % (number, ext))
        if os.path.isfile(origin):
            out.append((origin, os.path.join(home, spec["dest"], name)))
    return out


def place_files(home, items):
    """Poe cada (destino, origem) no lugar: origem e o caminho de um arquivo,
    os bytes do que se grava ou None (nada: o emulador comeca da memoria de
    fabrica). O arquivo que la havia vai para NOME.solo (so o primeiro: um
    .solo que ja existe e o da pessoa) e volta no restore(). A lista do que
    foi mexido fica em ~/nvram/.link-active, para um frontend que reabre
    depois de uma queda desfazer (recover)."""
    import shutil
    marker = os.path.join(home, "nvram", ".link-active")
    done = []
    try:
        with open(marker) as f:
            done = json.load(f)
    except (OSError, ValueError):
        pass
    for dest, origin in items:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if os.path.exists(dest) and not os.path.exists(dest + SOLO):
            os.replace(dest, dest + SOLO)
        if isinstance(origin, bytes):
            with open(dest, "wb") as f:
                f.write(origin)
        elif origin is not None:
            shutil.copyfile(origin, dest)
        if dest not in done:
            done.append(dest)
    if done:
        os.makedirs(os.path.dirname(marker), exist_ok=True)
        with open(marker, "w") as f:
            json.dump(done, f)
    return lambda: recover(home)


FLYCAST_DATA = os.environ.get("FLIPEROS_FLYCAST_DATA")
FLYCAST_SAVES = (".nvmem", ".nvmem2", ".eeprom")


DC_VMUS = tuple("vmu_save_%s%d.bin" % (port, slot) for port in "ABCD" for slot in (1, 2))


DC_EXTS = (".gdi", ".cdi", ".chd", ".cue")   # (o Naomi GD e um .zip com a pasta do CHD)


def is_dreamcast(profile, rom=None):
    """Um jogo do Dreamcast: pelo sistema do perfil ou, de quem entrou sem o
    jogo (o perfil saiu da pagina), pela imagem do disco."""
    if any((s or "").split("/")[0] == "dreamcast" for s in (profile or {}).get("systems") or ()):
        return True
    return bool(rom) and rom.lower().endswith(DC_EXTS)


def flycast_saves(home, rom, dreamcast=False):
    """A memoria salva de um jogo no Flycast (a pasta de dados dele, que no
    FliperOS e ~/nvram/flycast): NOME_DO_ARQUIVO.nvmem, .nvmem2 e .eeprom; no
    Dreamcast, a memoria do console (dc_nvmem.bin) e os VMUs comuns (DC_VMUS;
    na party o PerGameVmu fica desligado, link_args)."""
    data = FLYCAST_DATA or os.path.join(home, ".local", "share", "flycast")
    if dreamcast:
        return [os.path.join(data, name) for name in ("dc_nvmem.bin",) + DC_VMUS]
    name = os.path.basename(rom.rstrip("/"))
    return [os.path.join(data, name + ext) for ext in FLYCAST_SAVES]


def install_nvram(profile, number, home, src=None):
    """Poe a NVRAM do numero onde o emulador a le (place_files)."""
    return place_files(home, [(dest, origin) for origin, dest in nvram_files(profile, number, home, src)])


def mame_cfg(tag, value, game):
    """O cfg de um jogo do MAME com um so item da Machine Configuration ligado
    (o :comm:CFG do Tournament Battle; o dois pontos do comeco e parte do tag)."""
    return ('<?xml version="1.0"?>\n<mamecfg version="10">\n    <system name="%s">\n        <input>\n'
            '            <port tag="%s" type="CONFIG" mask="1" defvalue="0" value="%s" />\n'
            '        </input>\n    </system>\n</mamecfg>\n' % (game, tag, value)).encode()


def recover(home):
    """Desfaz install_nvram: tira a NVRAM da festa e volta a da pessoa."""
    marker = os.path.join(home, "nvram", ".link-active")
    try:
        with open(marker) as f:
            done = json.load(f)
    except (OSError, ValueError):
        return
    for dest in done:
        try:
            os.remove(dest)
        except OSError:
            pass
        if os.path.exists(dest + SOLO):
            os.replace(dest + SOLO, dest)
    try:
        os.remove(marker)
    except OSError:
        pass


# ── Os arquivos de um jogo ─────────────────────────────────────────

def game_files(roots, relpaths):
    """O que o jogo pede: [(caminho relativo, tamanho, sha256)] dos arquivos
    que existem. roots: as pastas-base (home); relpaths: relativos a ela."""
    out = []
    for rel in relpaths:
        path = os.path.join(roots, rel)
        if os.path.isfile(path):
            h = hashlib.sha256()
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            out.append({"path": rel, "size": os.path.getsize(path), "sha256": h.hexdigest()})
    return out


class QuickHTTPServer(ThreadingHTTPServer):
    """O ThreadingHTTPServer sem o nome do proprio endereco: o server_bind do
    Python chama socket.getfqdn(), o DNS reverso do IP (o do cabo, o do tunel
    10.207.x.x), e sem resposta espera o tempo do resolvedor (10 s numa party
    online: a sala do anfitriao so abria depois)."""

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        host, port = self.server_address[:2]
        self.server_name, self.server_port = host, port


class FileServer:
    """Serve os arquivos do jogo a quem entra na festa sem eles, so na
    interface cabeada: /manifest (o que o jogo pede e o que ha) e /file/CAMINHO
    (com Range, para retomar). So serve o que esta em allow (a lista de
    caminhos relativos a home) e para IPs da sub-rede do cabo. allow_ip: quem
    mais pode pedir (a party online: so quem chega direto, nunca pelo relay)."""

    def __init__(self, wire, home, allow, port=PORT_FILES, allow_ip=None):
        self.wire, self.home, self.allow, self.port = wire, home, set(allow), port
        self.allow_ip = allow_ip
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                if not same_net(outer.wire, self.client_address[0]):
                    return self.send_error(403)
                if outer.allow_ip is not None and not outer.allow_ip(self.client_address[0]):
                    return self.send_error(403)
                if self.path == "/manifest":
                    body = json.dumps(game_files(outer.home, sorted(outer.allow))).encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if self.path.startswith("/file/"):
                    rel = unquote(self.path[len("/file/"):])
                    if rel not in outer.allow:
                        return self.send_error(404)
                    path = os.path.join(outer.home, rel)
                    try:
                        size = os.path.getsize(path)
                        start = 0
                        rng = self.headers.get("Range", "")
                        if rng.startswith("bytes=") and rng.endswith("-"):
                            start = int(rng[6:-1])
                        f = open(path, "rb")
                    except (OSError, ValueError):
                        return self.send_error(404)
                    with f:
                        f.seek(start)
                        self.send_response(206 if start else 200)
                        self.send_header("Content-Length", str(size - start))
                        self.end_headers()
                        while True:
                            chunk = f.read(1 << 20)
                            if not chunk:
                                break
                            try:
                                self.wfile.write(chunk)
                            except OSError:
                                break
                    return
                self.send_error(404)

        self.httpd = QuickHTTPServer((wire.ip, port), Handler)

    def start(self):
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def fetch_files(host_ip, home, wanted=None, port=PORT_FILES, progress=None):
    """Copia do anfitriao os arquivos que faltam ou diferem (wanted: os
    caminhos relativos que o jogo pede; sem ele, tudo o que o anfitriao
    serve). Cada um vem para NOME.part, e so vira o arquivo depois de
    conferido (o sha256 do manifesto); uma queda retoma do que ja veio.
    progress(feitos, total, caminho). Devolve (ok, faltou)."""
    import urllib.request
    try:
        with urllib.request.urlopen("http://%s:%d/manifest" % (host_ip, port), timeout=5) as r:
            manifest = {m["path"]: m for m in json.load(r)}
    except (OSError, ValueError):
        return False, list(wanted or [])
    if wanted is None:
        wanted = list(manifest)
    # (o caminho vem do anfitriao: so o que cai nas pastas de jogos e de BIOS daqui)
    todo = [manifest[p] for p in wanted if p in manifest and fetch_path_ok(p)]
    missing = [p for p in wanted if p not in manifest or not fetch_path_ok(p)]
    total = sum(m["size"] for m in todo)
    done = 0
    for m in todo:
        dest = os.path.join(home, m["path"])
        if os.path.isfile(dest) and os.path.getsize(dest) == m["size"] and sha256_of(dest) == m["sha256"]:
            done += m["size"]
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        part = dest + ".part"
        have = os.path.getsize(part) if os.path.exists(part) else 0
        if have > m["size"]:
            have = 0
        req = urllib.request.Request("http://%s:%d/file/%s" % (host_ip, port, quote(m["path"])))
        if have:
            req.add_header("Range", "bytes=%d-" % have)
        try:
            with urllib.request.urlopen(req, timeout=10) as r, open(part, "ab" if have else "wb") as f:
                got = have
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    got += len(chunk)
                    if progress:
                        progress(done + got, total, m["path"])
        except OSError:
            return False, [x["path"] for x in todo[todo.index(m):]] + missing
        if sha256_of(part) != m["sha256"]:
            os.remove(part)
            return False, [m["path"]] + missing
        os.replace(part, dest)
        done += m["size"]
    return not missing, missing


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ── O link deste gabinete, para o frontend ─────────────────────────

COUNTDOWN = 3.0          # segundos de "STARTING" depois que a festa manda o plano
WIRE_CHECK = 5.0         # de quantos em quantos segundos olha se o cabo mudou
REASONS = {"closed": "THE PARTY ALREADY STARTED", "full": "THE PARTY IS FULL", "game": "NOT THE SAME GAME",
           "down": "NO ANSWER FROM THE OTHER CABINET", "fbneo": "THIS PARTY NEEDS THE ONLINE FBNEO: UPDATE THE SYSTEM",
           "cps2recomp": "THIS PARTY NEEDS CPS-2 RECOMP: INSTALL IT IN SETUP",
           "build": "NOT THE SAME CPS-2 RECOMP VERSION: UPDATE IT IN SETUP > EMULATORS & GAMES"}


def machine_id():
    try:
        with open("/etc/machine-id") as f:
            return f.read().strip()[:12]
    except OSError:
        return socket.gethostname()


class Link:
    """O que o frontend usa: presenca na rede cabeada, a festa deste gabinete
    (anfitriao ou convidado), a contagem do comeco e o comando do jogo em
    link. Sem cabo, available() e falso e nada mais faz nada."""

    file_allow = None        # a party online (mmparty.OnlineLink): quem recebe os arquivos do jogo

    def __init__(self, home, profiles=None, wire=False, ident=None, name=None, ports=None, clock=time.monotonic,
                 local_players=None):
        self.home = home
        self.fixed_players = local_players       # os testes fixam; sem isso, segue os controles ligados
        self.seen_players = (None, 0.0)
        self.profiles = profiles or Profiles()
        self.wire = wired() if wire is False else wire
        self.ident = ident or machine_id()
        self.name = name or cabinet_name(self.ident)
        self.ports = ports or {}
        self.clock = clock
        self.presence = None
        self.checked = clock()
        # O monitor em pe (theme.VERTICAL): vai no que este gabinete diz, e so
        # se entra na party de um gabinete com a mesma orientacao (same_screen).
        self.vertical = False
        self.reset()

    @property
    def local_players(self):
        """Os jogadores deste gabinete agora (local_players): a conta e relida de
        2 em 2 segundos, para soltar ou ligar um controle valer sem reabrir nada."""
        if self.fixed_players:
            return self.fixed_players
        n, at = self.seen_players
        now = self.clock()
        if n is None or now - at >= 2.0:
            n = globals()["local_players"]()
            self.seen_players = (n, now)
        return n

    @local_players.setter
    def local_players(self, value):
        self.fixed_players = value

    def reset(self):
        self.role = None              # "host", "guest" ou None
        self.party = None             # a PartyHost
        self.guest = None             # o PartyGuest
        self.files = None             # o FileServer (so o anfitriao)
        self.profile = self.game = self.system = self.rom = None
        self.take = 1              # quantos jogadores este gabinete ocupa (net play: os controles dele)
        self.plan = self.number = None
        self.launch_at = None
        self.undo = []
        self.fairplay = False         # um duelo online: o jogo travado (FairPlay v2; o Matchmaker liga)
        self.message = None

    # ── Ligar e desligar ──
    def start(self):
        """Abre a presenca na interface cabeada. False sem cabo."""
        if not self.wire or self.presence:
            return bool(self.presence)
        try:
            self.presence = Presence(self.wire, self.ident, self.name, port=self.ports.get("presence", PORT_PRESENCE))
            self.presence.start()
        except OSError:
            self.presence = None
            return False
        self.presence.say(state="idle", vertical=1 if self.vertical else None)
        return True

    def stop(self):
        self.leave()
        if self.presence:
            self.presence.stop()
            self.presence = None

    def available(self):
        return self.presence is not None

    def poll(self, now):
        """O cabo solto ou posto: a presenca e a festa saem, ou voltam."""
        if now - self.checked < WIRE_CHECK:
            return
        self.checked = now
        wire = wired()
        if wire != self.wire:
            self.stop()
            self.wire = wire
            self.start()

    # ── O que se ve ──
    def profile_of(self, system_key, name):
        return self.profiles.find(system_key, name) if self.available() else None

    def netplay_of(self, system_key, name, players):
        """O perfil de net play do jogo (so com cabo), ou None."""
        if not self.available() or self.profiles.find(system_key, name):
            return None
        return netplay_profile(system_key, name, players, self.local_players)

    def table(self):
        return self.presence.table() if self.presence else []

    def others(self):
        """Ha outro gabinete na rede cabeada (um que disse de si ha menos de EXPIRE s)."""
        return bool(self.table())

    def parties(self):
        return parties(self.table())

    def same_screen(self, party):
        """O anfitriao da party tem o monitor na mesma orientacao que este
        gabinete (deitado ou em pe): so assim se entra no jogo dele."""
        return bool(party.get("vertical")) == bool(self.vertical)

    def parties_for(self, system_key, name):
        """As festas do jogo. Uma pasta de core do RetroArch e um sistema
        inteiro (o "sonic" do Mega Drive nao e o do FBNeo); as outras valem
        pela primeira parte da chave."""
        def key(k):
            k = emulator_key(k)
            return k if k.startswith("retroarch/") else k.split("/")[0]
        return [p for p in self.parties() if p["game"] == name and key(p["system"]) == key(system_key)]

    def mark(self, system_key, name):
        """None: o jogo nao tem link. False: tem, e ninguem joga. True: alguem joga."""
        if not self.profile_of(system_key, name):
            return None
        return bool(self.parties_for(system_key, name))

    # ── A festa ──
    def say(self):
        """Diz na rede o que este gabinete faz (ou que nao faz nada)."""
        if not self.presence:
            return
        vertical = 1 if self.vertical else None
        if not self.role:
            self.presence.say(game=None, system=None, link=None, party=None, slot=None, max=None, state="idle",
                              vertical=vertical)
            return
        state = "playing" if self.plan else "lobby"
        host = self.party
        # open: a party ja comecou e ainda aceita quem chega (so o anfitriao diz).
        late = bool(host and host.late_open() and not host.full())
        self.presence.say(game=self.game, system=emulator_key(self.system), link=self.profile["id"],
                          party=host.ident if host else self.guest.party["party"], slot=self.number or 1,
                          take=self.take, max=self.profile["players"] if self.profile.get("netplay") else self.profile["max"],
                          state=state, open=1 if late else None, vertical=vertical)

    def max_take(self, profile):
        """Quantos jogadores este gabinete pode ocupar: no net play, um por
        controle daqui (no GGPO sem o patch, um so), deixando um jogador a cada
        gabinete que ainda falta para o minimo; num jogo de link, um."""
        if not (profile or {}).get("netplay"):
            return 1
        room = profile["players"] - (profile.get("min", 2) - 1)
        return max(1, min(self.local_players, profile.get("take") or profile["players"], room))

    def host_game(self, profile, system_key, name, files, rom=None, take=None):
        """Abre a festa deste gabinete (o numero 1) e serve os arquivos do jogo.
        files: os caminhos (relativos ao home) que quem entra sem o jogo copia.
        take: os jogadores que este gabinete fornece (de 1 a max_take; None, todos)."""
        self.leave()
        try:
            take = max(1, min(self.max_take(profile), take or 99))
            party = PartyHost(self.wire, profile, name, self.ident, self.name, port=self.ports.get("party", PORT_PARTY),
                              on_change=self.say, take=take)
            party.open()
        except OSError:
            self.message = "COULD NOT OPEN THE PARTY"
            return None
        try:
            server = FileServer(self.wire, self.home, files, port=self.ports.get("files", PORT_FILES),
                                allow_ip=self.file_allow)
            server.start()
        except OSError:
            server = None
        self.role, self.party, self.files = "host", party, server
        self.profile, self.game, self.system, self.number, self.rom = profile, name, system_key, 1, rom
        self.take = take
        self.say()
        return party

    def join_party(self, party, profile, system_key, name, rom=None, take=None):
        """Entra na festa de outro gabinete. False (e self.message) se nao deu.
        take: os jogadores que este gabinete pede (None, um por controle)."""
        self.leave()
        if (profile or {}).get("fbneo") and not fbneo_ggpo():
            # A party de quem abriu e a do FBNeo do GGPO, que este gabinete nao tem.
            self.message = REASONS["fbneo"]
            return False
        if (profile or {}).get("cps2recomp") and not cps2recomp_version():
            self.message = REASONS["cps2recomp"]
            return False
        guest = PartyGuest(self.wire, self.ident, self.name, port=self.ports.get("party", PORT_PARTY))
        want = max(1, min(self.max_take(profile), take or 99))
        if not guest.join(party["host_ip"], name, want=want, build=(profile or {}).get("build")):
            self.message = REASONS.get(guest.refused, REASONS["down"])
            return False
        self.role, self.guest = "guest", guest
        self.profile, self.game, self.system, self.number, self.rom = profile, name, system_key, guest.number, rom
        self.take = self.mine(guest.party, guest.number)["take"]
        self.say()
        return True

    @staticmethod
    def mine(snap, number):
        """O gabinete de numero `number` na sala (take, first), ou take 1."""
        return next((m for m in (snap or {}).get("members", []) if m["number"] == number), {"take": 1, "first": number})

    def leave(self):
        """Sai da festa (a do anfitriao fecha para todos) e volta ao normal."""
        for undo in self.undo:
            try:
                undo()
            except OSError:
                pass
        if self.party:
            self.party.close()
        if self.files:
            self.files.stop()
        if self.guest:
            self.guest.leave()
        self.reset()
        self.say()

    def lobby(self, now=None):
        """O que a sala mostra, ou None fora de uma festa."""
        if not self.role:
            return None
        now = self.clock() if now is None else now
        if self.role == "host":
            snap = self.party.snapshot()
            ready = self.party.ready()
            plan = self.party.plan
            closed = False
        else:
            snap = self.guest.party or {"members": []}
            ready = len(snap["members"]) >= self.profile["min"]
            plan = self.guest.plan
            closed = self.guest.closed and not plan
        me = self.mine(snap, self.number)
        return {"role": self.role, "profile": self.profile, "game": self.game, "members": snap["members"],
                "number": self.number, "min": self.profile["min"], "max": self.profile["max"],
                "fixed": self.profile["fixed"], "ready": ready, "plan": plan, "closed": closed,
                "slots": sum(m.get("take", 1) for m in snap["members"]),
                "capacity": self.profile.get("players") or self.profile["max"],
                "take": me["take"], "first": me["first"],
                "left": None if self.launch_at is None else max(0.0, self.launch_at - now)}

    def start_now(self):
        """O anfitriao comeca a festa (so se o minimo chegou)."""
        if self.role != "host" or not self.party:
            return False
        plan = self.party.start()
        if not plan:
            return False
        self.take_plan(plan, 1)
        return True

    def take_plan(self, plan, number):
        self.plan, self.number = plan, number
        self.launch_at = self.clock() + COUNTDOWN + plan["delays"].get(str(number), 0)
        self.say()

    def tick(self, now=None):
        """Chamado do laco do frontend. Devolve "launch" na hora de abrir o
        jogo, "closed" se a festa acabou (o anfitriao saiu) e None no resto."""
        if not self.role:
            return None
        now = self.clock() if now is None else now
        if self.role == "host":
            # Com todas as vagas cheias, ou de tamanho fixo com todos, a festa
            # comeca sozinha; a de tamanho flexivel o anfitriao comeca antes,
            # com o botao. A party do RetroArch comeca logo (late).
            if not self.plan and self.party.state == "lobby" and (
                    self.party.full() or self.profile.get("late") or (self.profile["fixed"] and self.party.ready())):
                self.start_now()
        else:
            if self.guest.plan and not self.plan:
                self.take_plan(self.guest.plan, self.guest.number)
            elif self.guest.closed and not self.plan:
                return "closed"
            elif self.guest.number != self.number and not self.plan:
                self.number = self.guest.number
                self.take = self.mine(self.guest.party, self.number)["take"]
                self.say()
        if self.plan and self.launch_at is not None and now >= self.launch_at:
            self.launch_at = None
            return "launch"
        return None

    # ── O jogo ──
    def command(self, base):
        """O comando do jogo em link (o base e o do frontend), com a NVRAM, o
        cfg e o ini deste numero no lugar; leave() desfaz tudo."""
        prof, plan, number = self.profile, self.plan, self.number
        if prof.get("ggpo"):
            # O GGPO confere que todos partem da mesma memoria salva do jogo
            # (recordes, contadores, ajustes): de gabinete para gabinete ela
            # difere, e a sessao nao comecava ("Peer verification failed").
            # Na party, todos comecam da memoria de fabrica; a de cada um vai
            # para .solo e volta no fim (leave, ou recover depois de uma queda).
            if is_dreamcast(prof, base[-1]):
                prof = dict(prof, systems=["dreamcast"])     # (link_args: os VMUs de fabrica)
            saves = flycast_saves(self.home, base[-1], is_dreamcast(prof))
            self.undo.append(place_files(self.home, [(p, None) for p in saves]))
            return command(prof, base, plan, number, self.game)
        if prof.get("fbneo"):
            # O FBNeo do GGPO: a pasta da party ele mesmo refaz a cada jogo
            # (DIPs de fabrica, sem NVRAM salva), nada a desfazer aqui.
            log = net_log(prof, self.home)
            os.makedirs(os.path.dirname(log), exist_ok=True)
            return fbneo_command(prof, plan, number, self.rom, log)
        if prof.get("cps2recomp"):
            # O CPS-2 Recomp: o rollback dele, quem abriu hospeda, o outro entra.
            return cps2recomp_command(prof, plan, number, self.rom or base[-1], self.name)
        if prof.get("dolphin"):
            # O net play do Dolphin: o comando do jogo com as opcoes dele, sem
            # NVRAM por numero.
            return command(prof, base, plan, number, self.game)
        if prof.get("lockstep"):
            # O GroovyMAME do lockstep patch: as opcoes antes do nome do jogo.
            argv = list(base)
            game = os.path.splitext(os.path.basename(argv[-1]))[0] if argv else None
            return argv[:-1] + mame_lockstep_args(prof, plan, number, self.home, self.fairplay, game) + argv[-1:]
        if prof.get("netplay"):
            # O net play nao tem NVRAM por numero: o RetroArch com o que a festa pede.
            cfg = os.path.join(self.home, ".config", "fliperos", "netplay.cfg")
            os.makedirs(os.path.dirname(cfg), exist_ok=True)
            me = self.mine(plan, number)
            with open(cfg, "w") as f:
                f.write(netplay_cfg(prof, range(me["first"], me["first"] + me["take"]), plan.get("input_delay"),
                                    self.fairplay))
            return netplay_command(prof, plan, number, self.rom, self.name, cfg)
        argv = command(prof, base, plan, number, self.game)
        items = [(dest, origin) for origin, dest in nvram_files(prof, number, self.home)]
        if prof["emulator"] == "groovymame" and prof.get("cfg"):
            cfgdir = os.environ.get("FLIPEROS_MAME_CFG_DIR") or os.path.join(self.home, ".mame", "cfg")
            items.append((os.path.join(cfgdir, self.game + ".cfg"),
                          mame_cfg(prof["cfg"]["tag"], prof["cfg"]["value"], self.game)))
        self.undo.append(place_files(self.home, items))
        if prof["emulator"] == "sm2emu":
            cfg = os.environ.get("XDG_CONFIG_HOME") or os.path.join(self.home, ".config")
            ini = os.path.join(cfg, "keisho", "keisho.ini")
            ini_set(ini, sm2_keys(prof, plan, number, self.wire.ip))
            self.undo.append(lambda: ini_set(ini, {"link_enabled": "false"}))
        return argv

    def served(self, rom_files):
        """Os arquivos que o jogo pede, relativos ao home: os da pasta do
        jogo (e o pai, num clone) e os extras do perfil que existem."""
        out = []
        for path in rom_files:
            rel = os.path.relpath(path, self.home)
            if not rel.startswith("..") and os.path.isfile(path) and rel not in out:
                out.append(rel)
        for rel in (self.profile or {}).get("extra", []):
            if os.path.isfile(os.path.join(self.home, rel)) and rel not in out:
                out.append(rel)
        return out


class FakePresence:
    """A tabela de mentira dos testes de tela (fliperos-frontend --shot) e do
    emulador do frontend (tools/fe-emulator, que a reescreve com o que os
    gabinetes da rede dizem): com path, e lida de novo quando o arquivo muda."""

    def __init__(self, table, path=None):
        self.rows, self.path, self.mtime = table, path, None

    def table(self):
        if self.path:
            try:
                mtime = os.stat(self.path).st_mtime_ns
                if mtime != self.mtime:
                    with open(self.path) as f:
                        self.rows = json.load(f).get("table", [])
                    self.mtime = mtime
            except (OSError, ValueError):
                pass
        return self.rows

    def say(self, **info):
        pass

    def stop(self):
        pass


def fake_link(link, path):
    """Liga o link de um Frontend em --shot (ou do emulador do frontend) a uma
    rede de mentira: o JSON do caminho tem {"table": [os registros da
    presenca dos outros gabinetes]}, lido de novo quando muda. Sem caminho, o
    cabo esta solto."""
    if not path:
        link.wire = None
        return
    try:
        with open(path) as f:
            table = json.load(f).get("table", [])
    except (OSError, ValueError):
        table = []
    link.wire = Wire("fake", "10.9.9.9", "255.255.255.0", "10.9.9.255")
    link.presence = FakePresence(table, path)

