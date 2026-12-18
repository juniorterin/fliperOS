# O lobby publico do CPS-2 Recomp no Matchmaker: as partidas esperando
# desafiante no servico online do autor (github.com/tmcleroy/cps2recomp,
# online/), as mesmas da pagina Online matches do launcher dele, de quem joga
# fora do FliperOS (Windows, Linux, macOS, Steam Deck). Sem pygame.
#
# So se joga com tudo de acordo com o CPS-2 Recomp: o jogo confere a versao e
# o build dos dois lados, e o protocolo do online separa as partidas no lobby.
# Cada partida vira um estado:
#   ok      a mesma versao deste gabinete e o set do jogo aqui: JOIN
#   update  uma versao mais nova: UPDATE TO PLAY (o fliperos-cps2recomp update)
#   norom   tudo certo menos o set: so aparece, apagada (NO ROM)
# Uma versao mais velha que a daqui nao aparece: nada a fazer deste lado.
#
# Os gabinetes FliperOS ja aparecem no Matchmaker como eles mesmos: com o
# SONAR, o jogo deles tambem se hospeda no lobby publico com o apelido do
# Matchmaker (config/fliperos-cps2recomp challengers), e esse nome sai daqui.
#
# O servico so e perguntado com a pagina do CPS-2 Recomp aberta (want), a cada
# EVERY s, numa thread: GET /v1/lobby?protocol=N, deste protocolo e dos AHEAD
# seguintes (as versoes mais novas).

import json
import os
import re
import subprocess
import threading
import time
import urllib.request

import felink

PAGE = "cps2recomp"
GROUP = "OUTSIDE FLIPEROS"
SERVICE = os.environ.get("FLIPEROS_CPS2_SERVICE", "https://cps2recomp-online.tmcleroy.workers.dev")
EVERY = 5.0
AHEAD = 3
TIMEOUT = 8
ROMS = os.environ.get("FLIPEROS_CPS2_ROMS", os.path.join(os.path.expanduser("~"), "roms", "cps2recomp"))
ROM_EXT = (".zip", ".7z", ".rar")
CODE = re.compile(r"^[A-Za-z0-9-]{4,32}$")


def version_key(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or ""))


def newer(a, b):
    """A versao a e mais nova que a b?"""
    return version_key(a) > version_key(b)


def clean_name(name):
    """O nome de uma partida como o Matchmaker escreve (a fonte do tubo: maiusculas)."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w .\-#]", "", str(name or ""))).strip()[:24].upper() or "?"


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "FliperOS", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read(1 << 20).decode("utf-8", "replace"))


def read_protocol():
    """O protocolo do online da versao instalada (fliperos-cps2recomp protocol), ou None."""
    try:
        out = subprocess.run([felink.CPS2_RUN, "protocol"], capture_output=True, text=True, timeout=30,
                             stdin=subprocess.DEVNULL).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return None
    return int(out[1]) if len(out) == 2 and out[1].isdigit() else None


class Lobby:
    def __init__(self, fetch=None, protocol=None, clock=time.monotonic, app=None, roms=None):
        self.fetch = fetch or fetch_json
        self.protocol_fn = protocol or read_protocol
        self.clock = clock
        self.app, self.roms = app, roms or ROMS
        self.want = False
        self.next = 0.0
        self.busy = False
        self.matches = []           # as partidas do servico, as de todos os protocolos perguntados
        self.serial = 0             # muda quando as partidas mudam (o Matchmaker refaz a tela)
        self.protocol = None
        self.local_at = None
        self.version, self.program_of, self.sets_of, self.owned = None, {}, {}, set()

    # -- o que este gabinete tem
    def load_local(self):
        """A versao, os sets que cada programa abre (o sets.tsv da copia) e os da pasta."""
        app = self.app or felink.CPS2_APP
        self.version = felink.cps2recomp_version(app)
        self.program_of, self.sets_of = {}, {}
        try:
            with open(os.path.join(app, "sets.tsv"), encoding="utf-8", errors="replace") as f:
                for line in f:
                    parts = line.rstrip("\n").split("\t")
                    if line.startswith("#") or len(parts) < 2:
                        continue
                    s, prog = parts[0].strip().lower(), parts[1].strip()
                    self.program_of.setdefault(s, prog)
                    if len(parts) == 2:
                        self.sets_of.setdefault(prog, []).append(s)     # (sem os pais: os sets do programa)
        except OSError:
            pass
        owned = set()
        try:
            for name in os.listdir(self.roms):
                stem, ext = os.path.splitext(name)
                if ext.lower() in ROM_EXT and stem.lower() in self.program_of:
                    owned.add(stem.lower())
        except OSError:
            pass
        self.owned = owned
        self.local_at = self.clock()

    def set_of(self, program):
        """O set de um programa como id do Matchmaker: o da pasta daqui ou, sem
        ele, o primeiro do programa (o jogo que falta)."""
        mine = sorted(s for s in self.owned if self.program_of.get(s) == program)
        if mine:
            return mine[0]
        sets = self.sets_of.get(program) or []
        return sets[0] if sets else None

    # -- o servico
    def tick(self, now=None):
        now = self.clock() if now is None else now
        if not self.want or self.busy or now < self.next:
            return
        self.busy, self.next = True, now + EVERY
        if self.local_at is None or now - self.local_at > 60:
            self.load_local()
        threading.Thread(target=self.poll, daemon=True).start()

    def poll(self):
        try:
            if self.protocol is None:
                self.protocol = self.protocol_fn()
            if self.protocol is None or not self.version:
                found = []
            else:
                found = []
                for p in range(self.protocol, self.protocol + AHEAD + 1):
                    try:
                        data = self.fetch("%s/v1/lobby?protocol=%d" % (SERVICE, p))
                    except (OSError, ValueError):
                        continue
                    for m in (data or {}).get("matches") or []:
                        if isinstance(m, dict) and isinstance(m.get("code"), str) and CODE.match(m["code"]):
                            found.append(dict(m, protocol=p))
            if found != self.matches:
                self.matches = found
                self.serial += 1
        finally:
            self.busy = False

    # -- o que o Matchmaker mostra
    def state(self, m):
        """ok, update, norom, ou None (nao aparece: mais velha, ou so para assistir)."""
        if m.get("watching") or not self.version:
            return None
        v = str(m.get("version") or "")
        set_ = self.set_of(m.get("game"))
        if set_ is None and not newer(v, self.version):
            return None             # (um jogo que esta versao nem tem)
        if v != self.version:
            return "update" if newer(v, self.version) else None
        return "ok" if set_ in self.owned else "norom"

    def players(self, gid, hide=()):
        """As partidas de fora num jogo do Matchmaker ("cps2recomp:sfa3u"), como
        jogadores do lobby (outside). hide: os apelidos dos gabinetes FliperOS
        daquele jogo (ja estao no lobby como eles mesmos)."""
        page, _, name = (gid or "").partition(":")
        program = self.program_of.get(name)
        if page != PAGE or not program:
            return []
        hide = {clean_name(n) for n in hide}
        out = []
        for m in self.matches:
            st = self.state(m) if m.get("game") == program else None
            if st is None or clean_name(m.get("name")) in hide:
                continue
            ping = m.get("ping")
            out.append({"id": "x:" + m["code"], "nick": clean_name(m.get("name")), "tag": "", "outside": True,
                        "status": st, "code": m["code"], "version": str(m.get("version") or ""),
                        "rtt": ping if isinstance(ping, int) and ping >= 0 else None, "state": "outside",
                        "conn": None})
        out.sort(key=lambda p: ({"ok": 0, "update": 1, "norom": 2}[p["status"]], p["nick"]))
        return out

    def counts(self):
        """{id do Matchmaker: partidas de fora}, para o ONLINE NOW."""
        out = {}
        for m in self.matches:
            if self.state(m) is None:
                continue
            set_ = self.set_of(m.get("game"))
            if set_:
                gid = "%s:%s" % (PAGE, set_)
                out[gid] = out.get(gid, 0) + 1
        return out


def rows(players, opened=True):
    """As linhas do grupo OUTSIDE FLIPEROS no lobby de um jogo (mmdata.lobby_rows)."""
    if not players:
        return []
    out = [{"kind": "group", "name": GROUP, "count": len(players), "open": opened}]
    if opened:
        for n, p in enumerate(players):
            out.append({"kind": "player", "player": p, "level": 1, "last": n == len(players) - 1})
    return out


def join_args(code, nick=""):
    """O que vai depois do set no fliperos-cps2recomp: entrar pelo codigo (o servico do autor)."""
    args = ["--join", code]
    nick = re.sub(r"[^\w .\-]", "", nick or "")[:24].strip()
    if nick:
        args += ["--net-name", nick]
    return args
