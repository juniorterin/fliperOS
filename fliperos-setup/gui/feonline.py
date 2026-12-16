# O lado do gabinete do Matchmaker online (fase 1): fala com o servidor
# (server/matchmaker, wss://fliperos-matchmaker.juniorter.in/ws) enquanto o
# Matchmaker esta aberto. Fora dele nada online roda: sem servico, sem avisos.
#
# - check(): o Matchmaker confere, ao abrir, se ha internet e se o servidor
#   responde ("ok", "internet" ou "server": as telas de offline).
# - O segredo do gabinete (32 bytes, ~/.config/fliperos/online.key, 0600): o
#   servidor guarda so o hash dele, e dele sai a tag de NICK#tag.
# - conn_type(): cabo ou Wi-Fi, pela interface da rota padrao.
# - Online: uma linha de fundo que conecta, se apresenta, reconecta sozinha e
#   guarda o ultimo estado (quem sou, a ficha assinada, as contagens por jogo,
#   as salas, o ping); presence() e watch() mandam o que o Matchmaker faz.
# - A party online (fase 2): send() manda as mensagens dela ao servidor, e as
#   que chegam ("party", "signal", "turn") ficam em take() para o Matchmaker
#   passar ao tunel (fetunnel.py). Se a conexao cai, o servidor tira o
#   gabinete da party: take() da {"t": "session", "op": "lost"}.
# - O log inteiro de cada jogo da party (queue_log): vai para uma fila em
#   ~/.cache/fliperos/netlog-outbox e a linha de fundo o manda ao servidor em
#   partes (comprimido com xz, uma a cada NETLOG_GAP s, nunca durante um jogo),
#   que o guarda 7 dias para estudar por que uma partida travou (netlogs.py do
#   servidor). Sem conexao, ou com o Matchmaker fechado no meio, ele vai depois.
#
# Nada aqui depende do pygame: o Matchmaker so chama e desenha.

import base64
import collections
import json
import lzma
import os
import secrets
import socket
import threading
import time
import urllib.request
from urllib.parse import urlparse

import fews

SERVER = os.environ.get("FLIPEROS_MATCHMAKER_URL", "wss://fliperos-matchmaker.juniorter.in/ws")
KEY_FILE = os.environ.get("FLIPEROS_ONLINE_KEY") or os.path.join(os.path.expanduser("~"), ".config", "fliperos",
                                                                    "online.key")
PROTOCOL = 1
# A chave publica com que o servidor assina as fichas (o /pubkey dele).
PUBKEY = {"kid": "2cf268e1d202ad3a", "public": "5mRFlFqk05QC2bEHa21ZeVP85xyVxBbl6ODGTCv_dok"}
PING_EVERY = 10.0
FAV_MAX = 200           # os favoritos (os do frontend) que o servidor olha (hub.FAVOURITES_MAX)
HISTORY_MAX = 50        # os ultimos jogos online que o servidor guarda (store.HISTORY_MAX)
RESULTS_MAX = 8         # os ultimos duelos de todos (store.RECENT_MATCHES): o ticker do marquee
BACKOFF = (1, 2, 4, 8, 15, 30)
NETLOG_DIR = os.path.join(os.path.expanduser("~"), ".cache", "fliperos", "netlog-outbox")
NETLOG_PART = 36000     # bytes do xz numa parte (48000 em base64: netlogs.PART_MAX do servidor)
NETLOG_GAP = 0.5        # s entre as partes (o servidor descarta mensagens rapidas demais)
NETLOG_ACK = 30.0       # s esperando o "kept" depois da ultima parte, antes de mandar de novo
NETLOG_TRIES = 3        # vezes que um log vai inteiro sem "kept": depois ele sai da fila
NETLOG_DAYS = 7         # um log mais velho que isso sai da fila sem ir (o servidor nem o guardaria)
NETLOG_FILES = 20       # logs na fila, os mais novos
NETLOG_MAX = 4 << 20    # bytes do log comprimido (netlogs.SIZE_MAX)
NETLOG_SCAN = 5.0       # s entre as olhadas na fila vazia


LEVEL_FILE = os.environ.get("FLIPEROS_UPDATE_LEVEL", "/etc/fliperos/patch-level")


def update_level(path=LEVEL_FILE):
    """O update do FliperOS em que o gabinete esta (o do fliperos-update), ou
    None. FLIPEROS_ONLINE_LEVEL o troca (as imagens de teste, sem updates)."""
    text = os.environ.get("FLIPEROS_ONLINE_LEVEL")
    if text is None:
        try:
            with open(path) as f:
                text = f.read()
        except OSError:
            return None
    text = text.strip()
    return int(text) if text.isdigit() else None


def queue_log(path, game, folder=NETLOG_DIR):
    """O log de um jogo da party entra na fila de envio (uma copia: o original
    sai da pasta da party no proximo jogo). A chave dele (vai no netstats do
    jogo como "log"), ou None (sem log)."""
    key = secrets.token_hex(16)
    try:
        with open(path, "rb") as f:
            data = f.read()
        if not data:
            return None
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, key + ".json"), "w") as f:
            json.dump({"game": game}, f)
        tmp = os.path.join(folder, key + ".tmp")
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, os.path.join(folder, key + ".log"))
        logs = sorted((os.path.getmtime(os.path.join(folder, n)), n) for n in os.listdir(folder)
                      if n.endswith((".log", ".xz")))
        for _, old in logs[:-NETLOG_FILES]:
            drop_log(folder, old.split(".")[0])
    except OSError:
        return None
    return key


def drop_log(folder, key):
    for ext in (".log", ".xz", ".json", ".tmp"):
        try:
            os.unlink(os.path.join(folder, key + ext))
        except OSError:
            pass


def health_url(url=SERVER):
    u = urlparse(url)
    scheme = "https" if u.scheme == "wss" else "http"
    return "%s://%s/health" % (scheme, u.netloc)


def load_secret(path=KEY_FILE, create=True):
    """O segredo do gabinete (64 hex); criado na primeira vez (so o dono le)."""
    try:
        with open(path) as f:
            s = f.read().strip().lower()
        if len(s) == 64 and all(c in "0123456789abcdef" for c in s):
            return s
    except OSError:
        pass
    if not create:
        return None
    s = secrets.token_hex(32)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(s + "\n")
    os.replace(tmp, path)
    return s


def conn_type(route="/proc/net/route", sysfs="/sys/class/net"):
    """"cable", "wifi" ou None (sem rota padrao): a interface da rota padrao
    de menor metrica, Wi-Fi se ela tem wireless/ ou phy80211 no sysfs."""
    best = None
    try:
        with open(route) as f:
            next(f, None)
            for line in f:
                cols = line.split()
                if len(cols) >= 7 and cols[1] == "00000000" and int(cols[3], 16) & 2:
                    metric = int(cols[6])
                    if best is None or metric < best[0]:
                        best = (metric, cols[0])
    except (OSError, ValueError):
        return None
    if best is None:
        return None
    base = os.path.join(sysfs, best[1])
    if os.path.exists(os.path.join(base, "wireless")) or os.path.exists(os.path.join(base, "phy80211")):
        return "wifi"
    return "cable"


def internet_up(hosts=(("1.1.1.1", 443), ("8.8.8.8", 443)), timeout=3.0):
    for addr in hosts:
        try:
            socket.create_connection(addr, timeout).close()
            return True
        except OSError:
            continue
    return False


def server_up(url=SERVER, timeout=5.0):
    req = urllib.request.Request(health_url(url), headers={"User-Agent": fews.USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status == 200
    except OSError:
        return False


def check(url=SERVER, internet=internet_up, server=server_up):
    """O que o Matchmaker confere ao abrir: "ok", "internet" (sem internet) ou
    "server" (com internet, o servidor nao responde)."""
    if not internet():
        return "internet"
    if not server(url):
        return "server"
    return "ok"


def verify_profile(profile, pub=PUBKEY):
    """A ficha (dict) se a assinatura do servidor confere; False se nao confere;
    None se nao da para conferir aqui (sem a biblioteca cryptography)."""
    try:
        import base64
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError:
        return None

    def unb64(t):
        return base64.urlsafe_b64decode(t + "=" * (-len(t) % 4))
    try:
        Ed25519PublicKey.from_public_bytes(unb64(pub["public"])).verify(
            unb64(profile["sig"]), b"fliperos-profile-v1\n" + profile["payload"].encode())
        return json.loads(profile["payload"])
    except Exception:
        return False


class Online:
    """O gabinete conectado ao servidor enquanto o Matchmaker esta aberto."""

    def __init__(self, nick, url=SERVER, secret=None, connect=None, clock=time.monotonic, netlog_dir=NETLOG_DIR):
        self.nick, self.url = nick, url
        self.netlog_dir = netlog_dir
        self.upload = None              # o log que esta indo ao servidor (_upload_step)
        self.upload_scan = 0.0
        self.secret = secret or load_secret()
        self.connect = connect or (lambda u: fews.WebSocket(u, timeout=10))
        self.clock = clock
        self.lock = threading.Lock()
        self.stopped = threading.Event()
        self.ws = None
        self.thread = None
        self.state = {"status": "connecting", "error": None, "me": None, "profile": None, "verified": None,
                      "counts": {}, "rooms": {}, "room_at": {}, "rtt": None, "history": [], "looking": [], "looking_page": None,
                      "results": [], "update": None}
        self.presence_fields = {"state": "idle"}
        self.watching = None
        self.fav_games = None           # os favoritos do Matchmaker (favourites), de novo a cada conexao
        self.fav_duels = {}             # os que sao cartas de duelo: {id: ft}
        self.changed = threading.Event()
        self.inbox = collections.deque(maxlen=512)

    # -- o que o Matchmaker usa
    def start(self):
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def stop(self):
        self.stopped.set()
        ws = self.ws
        if ws is not None:
            ws.close()
        if self.thread:
            self.thread.join(3)

    def snapshot(self):
        with self.lock:
            return json.loads(json.dumps(self.state))

    def update_need(self):
        """O update que saiu com o gabinete online ({"t": "update"}), ou None."""
        with self.lock:
            return self.state.get("update")

    def presence(self, **fields):
        with self.lock:
            self.presence_fields.update(fields)
        self._send(dict(self.presence_fields, t="presence", conn=conn_type(), rtt=self.state["rtt"]))

    def watch(self, game):
        self.watching = game
        self._send({"t": "watch", "game": game})

    def favourites(self, games, duels=None, wide=False):
        """Os jogos favoritos do Matchmaker (ids, ate FAV_MAX): uma party que
        abre num deles chega como aviso ("favourite"). duels: {id: ft} dos
        que tem placar versus, as cartas de duelo deste gabinete (0 e jogo
        livre). O servidor nao os guarda: vao de novo a cada reconexao.
        wide: o Sonar; com pouca gente online, o servidor avisa tambem de
        party fora dos favoritos (o "scope" do aviso; o feradar filtra)."""
        self.fav_games = list(games)[:FAV_MAX]
        self.fav_duels = {g: ft for g, ft in (duels or {}).items() if g in self.fav_games}
        self.fav_wide = bool(wide)
        msg = {"t": "favourites", "games": self.fav_games, "duels": self.fav_duels}
        if self.fav_wide:
            msg["wide"] = True
        self._send(msg)

    def send(self, msg):
        """Uma mensagem da party online ao servidor (sem conexao, ela se perde)."""
        self._send(msg)

    def take(self):
        """As mensagens da party que chegaram desde a ultima vez, em ordem."""
        out = []
        while self.inbox:
            out.append(self.inbox.popleft())
        return out

    # -- por dentro
    def _set(self, **kv):
        with self.lock:
            self.state.update(kv)
        self.changed.set()

    def _send(self, msg):
        ws = self.ws
        if ws is None:
            return
        try:
            ws.send(json.dumps(msg, separators=(",", ":")))
        except fews.Closed:
            pass

    def _session(self):
        ws = self.connect(self.url)
        self.ws = ws
        ws.send(json.dumps({"t": "hello", "v": PROTOCOL, "secret": self.secret, "nick": self.nick,
                            "conn": conn_type(), "level": update_level()}))
        first = json.loads(ws.recv(timeout=10) or "{}")
        if first.get("t") == "error" and first.get("code") == "hello":
            # O cumprimento nao chegou a tempo (o servidor reiniciando, a rede
            # lenta): passa, e a conexao tenta de novo como numa queda.
            raise fews.Closed("hello")
        if first.get("t") == "error":
            # update: o servidor so deixa entrar quem esta no update mais novo
            # ("need"); o Matchmaker atualiza o gabinete e volta.
            self._set(status="refused", error=first.get("code"), until=first.get("until"), need=first.get("need"))
            return False                       # nao adianta tentar de novo (banido, apelido...)
        if first.get("t") != "welcome":
            raise fews.Closed("no welcome")
        self._set(status="online", error=None, me={k: first[k] for k in ("id", "nick", "tag")})
        if self.upload is not None:
            self.upload.update(n=0, next=0.0)   # (o servidor esqueceu as partes da conexao de antes)
        self.presence()                         # o que ja estava valendo, de novo apos reconectar
        if self.watching:
            self.watch(self.watching)
        if self.fav_games is not None:
            self.favourites(self.fav_games, self.fav_duels, getattr(self, "fav_wide", False))
        next_ping, n, sent_at = self.clock(), 0, {}
        while not self.stopped.is_set():
            now = self.clock()
            if now >= next_ping:
                n += 1
                sent_at[n] = now
                self._send({"t": "ping", "n": n})
                next_ping = now + PING_EVERY
            self._upload_step()
            raw = ws.recv(timeout=0.5 if self.upload is None else NETLOG_GAP / 2)
            if raw is None:
                continue
            try:
                msg = json.loads(raw)
            except ValueError:
                continue
            kind = msg.get("t")
            if kind == "pong" and msg.get("n") in sent_at:
                self._set(rtt=round((self.clock() - sent_at.pop(msg["n"])) * 1000))
            elif kind == "counts":
                self._set(counts=msg.get("games") or {})
            elif kind == "room":
                with self.lock:
                    self.state["rooms"][msg.get("game")] = msg.get("players") or []
                    self.state.setdefault("room_at", {})[msg.get("game")] = self.clock()   # (chegou agora)
                self.changed.set()
            elif kind == "profile":
                self._set(profile=msg.get("profile"), verified=verify_profile(msg.get("profile") or {}))
            elif kind == "cards":
                # Quem procura duelo nos jogos de uma pagina (as cartas do Matchmaker).
                # As de cada pagina ficam (o tile ALL do Matchmaker pede todas as
                # dele, uma por vez): looking as junta.
                players = msg.get("players")
                by = dict(self.state.get("looking_by") or {})
                by[msg.get("page")] = [p for p in players if isinstance(p, dict)] if isinstance(players, list) else []
                self._set(looking_by=by, looking=[p for page in by.values() for p in page],
                          looking_page=msg.get("page"))
            elif kind == "history":
                # Os ultimos jogos diferentes jogados online (o RECENT do Matchmaker), o mais novo antes.
                games = msg.get("games")
                self._set(history=[g for g in games if isinstance(g, str)][:HISTORY_MAX]
                          if isinstance(games, list) else [])
            elif kind == "results":
                # Os ultimos duelos que contaram, de todos (o ticker do marquee): [{game, p1, p2, score}].
                duels = msg.get("duels")
                self._set(results=[d for d in duels if isinstance(d, dict)][:RESULTS_MAX]
                          if isinstance(duels, list) else [])
            elif kind == "update" and isinstance(msg.get("need"), int):
                # Saiu um update novo com o gabinete online: o Matchmaker atualiza
                # nos menus, ou avisa no jogo e atualiza na volta dele (update_due).
                self._set(update=msg["need"])
            elif kind == "netlog" and msg.get("op") == "kept" and isinstance(msg.get("key"), str):
                if self.upload is not None and self.upload["key"] == msg["key"]:
                    self.upload = None
                if msg["key"].isalnum():
                    drop_log(self.netlog_dir, msg["key"])
            elif kind in ("party", "signal", "turn", "duel", "report", "probe", "profile-of"):
                self.inbox.append(msg)
                self.changed.set()
        return True

    # -- os logs dos jogos ao servidor
    def _upload_step(self):
        """Uma parte do log da vez, se e hora (nunca com um jogo aberto: a CPU
        e dele); sem log da vez, o mais velho da fila."""
        if self.presence_fields.get("state") == "playing" or not self.netlog_dir:
            return
        now = self.clock()
        up = self.upload
        if up is None:
            if now < self.upload_scan:
                return
            self.upload_scan = now + NETLOG_SCAN
            up = self.upload = self._next_log()
            if up is None:
                return
        if now < up["next"]:
            return
        if up["n"] >= len(up["parts"]):              # foi inteiro e o "kept" nao veio
            up["tries"] += 1
            if up["tries"] >= NETLOG_TRIES:
                drop_log(self.netlog_dir, up["key"])
                self.upload = None
                return
            up["n"] = 0
        self._send({"t": "netlog", "key": up["key"], "n": up["n"], "of": len(up["parts"]), "game": up["game"],
                    "data": up["parts"][up["n"]]})
        up["n"] += 1
        up["next"] = now + (NETLOG_ACK if up["n"] >= len(up["parts"]) else NETLOG_GAP)

    def _next_log(self):
        """O log mais velho da fila, comprimido (aqui, fora da tela do
        Matchmaker) e em partes; os velhos demais e os grandes demais saem."""
        folder = self.netlog_dir
        try:
            names = os.listdir(folder)
        except OSError:
            return None
        logs = []
        for n in names:
            full = os.path.join(folder, n)
            try:
                age = time.time() - os.path.getmtime(full)
            except OSError:
                continue
            if age > NETLOG_DAYS * 86400:
                drop_log(folder, n.split(".")[0])
            elif n.endswith((".log", ".xz")):
                logs.append((age, n))
        for _, n in sorted(logs, reverse=True):
            key = n.split(".")[0]
            try:
                if n.endswith(".log"):
                    with open(os.path.join(folder, n), "rb") as f:
                        blob = lzma.compress(f.read(), preset=6)
                    with open(os.path.join(folder, key + ".tmp"), "wb") as f:
                        f.write(blob)
                    os.replace(os.path.join(folder, key + ".tmp"), os.path.join(folder, key + ".xz"))
                    os.unlink(os.path.join(folder, n))
                else:
                    with open(os.path.join(folder, n), "rb") as f:
                        blob = f.read()
                try:
                    with open(os.path.join(folder, key + ".json")) as f:
                        game = json.load(f).get("game")
                except (OSError, ValueError, AttributeError):
                    game = None
            except (OSError, lzma.LZMAError):
                drop_log(folder, key)
                continue
            if len(blob) > NETLOG_MAX or not blob:
                drop_log(folder, key)
                continue
            text = base64.b64encode(blob).decode("ascii")
            size = NETLOG_PART * 4 // 3
            parts = [text[i:i + size] for i in range(0, len(text), size)]
            return {"key": key, "game": game if isinstance(game, str) else None, "parts": parts, "n": 0,
                    "next": 0.0, "tries": 0}
        return None

    def run(self):
        tries = 0
        while not self.stopped.is_set():
            try:
                if self._session() is False:
                    return
                tries = 0
            except (OSError, fews.Closed, ValueError):
                self._set(status="offline")
            finally:
                if self.ws is not None:
                    self.ws.close()
                    self.ws = None
                    self.inbox.append({"t": "session", "op": "lost"})
                    self.changed.set()
            if self.stopped.is_set():
                return
            wait = BACKOFF[min(tries, len(BACKOFF) - 1)]
            tries += 1
            self.stopped.wait(wait)
