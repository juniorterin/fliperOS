# O ping de verdade de um gabinete ao outro, nos cards e no lobby do
# Matchmaker (como o Fightcade): o tempo de ida e volta de um pacote UDP
# direto entre os dois, nao o de cada um ao servidor (que passa pela
# Cloudflare Tunnel e nao diz se o outro esta perto).
#
# Como mede (cada par, quando o outro aparece na tela):
# 1. O Matchmaker abre uma porta UDP so para isso e pergunta ao STUN da
#    Cloudflare o endereco publico dela (de novo a cada STUN_EVERY s, o que
#    tambem mantem o caminho aberto no roteador).
# 2. Pelo servidor ({"t": "probe"}), manda ao outro o endereco (o da casa e o
#    publico) e uma ficha aleatoria; o outro responde com os dele.
# 3. Os dois mandam pings ao mesmo tempo para os enderecos do outro (os
#    roteadores abrem, como no tunel da party) e cada um responde os do outro.
#    O ping e a mediana de SAMPLES respostas. Sem resposta em PUNCH s (um NAT
#    que nao deixa), o ping fica desconhecido e o card nao mostra numero.
#
# Tudo roda numa linha de fundo; o Matchmaker chama want() com quem esta na
# tela, handle() com as mensagens "probe" do servidor e le rtt().

import os
import queue
import select
import socket
import struct
import threading
import time

import fenat

MAGIC = b"FPP1"
PING, ANSWER = b"q", b"a"
PACKET = struct.Struct("!4s1s8s8sI")     # magic, tipo, a ficha de quem recebe, a de quem manda, numero
STUN_EVERY = 20.0       # o endereco publico de novo (e o caminho aberto no roteador)
STUN_WAIT = 2.0         # os primeiros pedidos esperam o STUN ate isso (sem o publico, o NAT nao abre)
REPLY_WAIT = 5.0        # o outro nao respondeu pelo servidor ate la: desconhecido
PUNCH = 4.0             # quanto tempo manda pings ao outro
PUNCH_EVERY = 0.2
SAMPLES = 5
FRESH = 45.0            # um ping medido vale isso; depois mede de novo (se ainda esta na tela)
FRESH_FAILED = 90.0     # um que nao deu, tenta de novo depois disso
FORGET = 600.0          # quem nao aparece ha isso sai da memoria


def median(values):
    if not values:
        return None
    v = sorted(values)
    return round(v[len(v) // 2])


def clean_cands(value):
    """Os enderecos de um "probe": {"lan": [ip, porta], "stun": [ip, porta]} validos."""
    out = []
    if isinstance(value, dict):
        for kind in ("lan", "stun"):
            addr = value.get(kind)
            if not (isinstance(addr, list) and len(addr) == 2):
                continue
            ip, port = addr
            if not (isinstance(ip, str) and isinstance(port, int) and not isinstance(port, bool)
                    and 1 <= port <= 65535):
                continue
            try:
                socket.inet_aton(ip)
            except OSError:
                continue
            if ip.startswith(("0.", "127.", "224.", "255.")):
                continue
            if (ip, port) not in out:
                out.append((ip, port))
    return out


def unhex(value):
    try:
        raw = bytes.fromhex(value) if isinstance(value, str) else b""
    except ValueError:
        return None
    return raw if len(raw) == 8 else None


class Prober:
    def __init__(self, send, clock=time.monotonic, stun_server=fenat.STUN_SERVER, lan=fenat.lan_addrs,
                 port=0, sock=None):
        self.send = send                    # uma mensagem ao servidor (feonline.Online.send)
        self.clock = clock
        self.stun_server = stun_server
        self.lan = lan
        self.port = port
        self.sock = sock
        self.lock = threading.Lock()
        self.stopped = threading.Event()
        self.changed = threading.Event()    # um ping novo: o Matchmaker refaz a tela
        self.jobs = queue.Queue()
        self.thread = None
        self.results = {}                   # id -> (ms ou None, quando)
        self.seen = {}                      # id -> quando apareceu na tela pela ultima vez
        self.sessions = {}                  # id -> {"mine", "theirs", "cands", "asked", "punch", "sent", "got"}
        self.by_token = {}                  # a minha ficha -> id
        self.lingering = {}                 # a minha ficha -> (a dele, ate quando): so responde
        self.public = None                  # (ip, porta) do STUN
        self.stun_tid, self.stun_at = None, -STUN_EVERY
        self.born = None                    # quando comecou (os pedidos esperam o STUN ate STUN_WAIT)
        self.deferred = []                  # quem pediu medida antes do endereco publico

    # -- o que o Matchmaker usa
    def start(self):
        if self.sock is None:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.bind(("0.0.0.0", self.port))
        self.sock.setblocking(False)
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def stop(self):
        self.stopped.set()
        if self.thread:
            self.thread.join(2)
        try:
            self.sock.close()
        except OSError:
            pass

    def want(self, ids):
        """Quem esta na tela agora (ids de jogadores): os sem ping recente sao medidos."""
        self.jobs.put(("want", [i for i in ids if isinstance(i, int) and not isinstance(i, bool)]))

    def handle(self, msg):
        """Um {"t": "probe", "from": id, "data": {...}} do servidor."""
        self.jobs.put(("probe", msg))

    def rtt(self, cab_id):
        """O ping (ms) a esse gabinete, ou None (ainda nao medido, ou nao deu)."""
        with self.lock:
            got = self.results.get(cab_id)
        return got[0] if got else None

    # -- por dentro
    def cands(self):
        out = {}
        port = self.sock.getsockname()[1]
        try:
            ip = (self.lan() or {}).get("lan")
        except OSError:
            ip = None
        if ip:
            out["lan"] = [ip, port]
        if self.public:
            out["stun"] = [self.public[0], self.public[1]]
        return out

    def ask(self, cab_id, now, reply=False):
        s = self.sessions.get(cab_id)
        if s is None:
            mine = os.urandom(8)
            s = self.sessions[cab_id] = {"mine": mine, "theirs": None, "cands": [], "asked": now,
                                         "punch": None, "sent": {}, "got": [], "seq": 0}
            self.by_token[mine] = cab_id
        data = {"c": self.cands(), "k": s["mine"].hex()}
        if reply:
            data["r"] = 1
        self.send({"t": "probe", "to": cab_id, "data": data})

    def finish(self, cab_id, now):
        s = self.sessions.pop(cab_id, None)
        if s is None:
            return
        self.by_token.pop(s["mine"], None)
        if s["theirs"] is not None:
            # Continua respondendo os pings do outro por um tempo: ele pode
            # ainda nao ter as medidas dele (comecou depois).
            self.lingering[s["mine"]] = (s["theirs"], now + PUNCH)
        with self.lock:
            self.results[cab_id] = (median(s["got"]), now)
        self.changed.set()

    def on_want(self, ids, now):
        if self.born is None:
            self.born = now
        if self.public is None and now - self.born < STUN_WAIT:
            # Ainda sem o endereco publico: um pedido so com o da casa nao
            # passa pelo NAT dos dois (o outro manda pings ao IP de dentro).
            for i in ids:
                self.seen[i] = now
                if i not in self.deferred:
                    self.deferred.append(i)
            return
        for i in ids:
            self.seen[i] = now
            if i in self.sessions:
                continue
            got = self.results.get(i)
            if got is not None and now - got[1] < (FRESH if got[0] is not None else FRESH_FAILED):
                continue
            self.ask(i, now)

    def on_probe(self, msg, now):
        cab_id, data = msg.get("from"), msg.get("data")
        if not isinstance(cab_id, int) or isinstance(cab_id, bool) or not isinstance(data, dict):
            return
        theirs, cands = unhex(data.get("k")), clean_cands(data.get("c"))
        if theirs is None or not cands:
            return
        s = self.sessions.get(cab_id)
        if s is None and data.get("r"):
            return                          # a resposta de um pedido que ja acabou
        if s is not None and s["punch"] is not None and s["theirs"] == theirs:
            # O mesmo de novo, ou com um endereco que ele nao tinha (o publico
            # que chegou no meio): esse entra, e os pings recomecam a contar.
            new = [c for c in cands if c not in s["cands"]]
            if new:
                s["cands"] += new
                s["punch"] = now
            return
        if s is None or not data.get("r"):
            # Ele pediu: os meus enderecos de volta (com a mesma ficha, se eu
            # tambem tinha pedido o dele: os dois pedidos se cruzam).
            self.ask(cab_id, now, reply=True)
            s = self.sessions[cab_id]
        s.update(theirs=theirs, cands=cands, punch=now)
        self.seen.setdefault(cab_id, now)

    def tick(self, now):
        if self.born is None:
            self.born = now
        if self.deferred and (self.public is not None or now - self.born >= STUN_WAIT):
            ids, self.deferred = self.deferred, []
            self.on_want(ids, now)
        for cab_id, s in list(self.sessions.items()):
            if s["punch"] is None:
                if now - s["asked"] >= REPLY_WAIT:
                    self.finish(cab_id, now)    # o outro nao respondeu (ou saiu)
                continue
            if len(s["got"]) >= SAMPLES or now - s["punch"] >= PUNCH:
                self.finish(cab_id, now)
                continue
            if now - s.get("last", -1) >= PUNCH_EVERY:
                s["last"] = now
                s["seq"] += 1
                s["sent"][s["seq"]] = now
                pkt = PACKET.pack(MAGIC, PING, s["theirs"], s["mine"], s["seq"])
                for addr in s["cands"]:
                    try:
                        self.sock.sendto(pkt, addr)
                    except OSError:
                        pass
        if now - self.stun_at >= STUN_EVERY:
            self.stun_at = now
            self.stun_tid = os.urandom(12)
            try:
                self.sock.sendto(fenat.message(fenat.BINDING | fenat.REQUEST, self.stun_tid),
                                 fenat.resolve(*self.stun_server))
            except OSError:
                pass
        for token in [k for k, (_, until) in self.lingering.items() if now >= until]:
            del self.lingering[token]
        old = [i for i, t in self.seen.items() if now - t > FORGET]
        for i in old:
            self.seen.pop(i, None)
            with self.lock:
                self.results.pop(i, None)

    def on_packet(self, data, addr, now):
        if data[:4] != MAGIC:
            msg = fenat.parse(data)
            if msg and msg[0] == fenat.BINDING | fenat.SUCCESS and msg[1] == self.stun_tid:
                got = fenat.mapped(msg[2], self.stun_tid)
                if got and tuple(got) != self.public:
                    self.public = tuple(got)
                    # Quem ja esta medindo recebe o endereco novo (on_probe o junta).
                    for cab_id in list(self.sessions):
                        self.ask(cab_id, now, reply=True)
            return
        if len(data) != PACKET.size:
            return
        _, kind, to, frm, seq = PACKET.unpack(data)
        cab_id = self.by_token.get(to)
        s = self.sessions.get(cab_id) if cab_id is not None else None
        late = self.lingering.get(to)
        if s is None and late is not None and late[0] == frm and now < late[1] and kind == PING:
            try:
                self.sock.sendto(PACKET.pack(MAGIC, ANSWER, frm, to, seq), addr)
            except OSError:
                pass
            return
        if s is None or s["theirs"] != frm:
            return
        if kind == PING:
            try:
                self.sock.sendto(PACKET.pack(MAGIC, ANSWER, frm, to, seq), addr)
            except OSError:
                pass
        elif kind == ANSWER:
            at = s["sent"].pop(seq, None)
            if at is not None:
                s["got"].append((now - at) * 1000)

    def run(self):
        while not self.stopped.is_set():
            now = self.clock()
            while True:
                try:
                    kind, arg = self.jobs.get_nowait()
                except queue.Empty:
                    break
                if kind == "want":
                    self.on_want(arg, now)
                else:
                    self.on_probe(arg, now)
            self.tick(now)
            try:
                ready = select.select([self.sock], [], [], 0.05)[0]
            except (OSError, ValueError):
                return
            while ready:
                try:
                    data, addr = self.sock.recvfrom(2048)
                except (BlockingIOError, InterruptedError):
                    break
                except OSError:
                    break
                self.on_packet(data, addr, self.clock())
