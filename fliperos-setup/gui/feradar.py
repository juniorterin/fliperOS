"""O radar online do frontend: com ele ligado (a pergunta depois do guia dos
controles, Tab > Frontend options > SONAR ou o menu da OSD no jogo), o
gabinete fica no servidor do Matchmaker enquanto se joga. Quem esta online ve
o jogo daqui; uma party que abre num favorito daqui (os favoritos do frontend,
os mesmos do Matchmaker) vira um aviso, no frontend ou no jogo (a barra da
OSD): segurando START onlinebar.HOLD_SECONDS, o jogo fecha e o Matchmaker abre
direto na party (--join).

Mesma identidade online do Matchmaker (o segredo do feonline): com ele aberto
(onlinebar.matchmaker_running), o radar sai do servidor e volta depois.

Sem thread propria: o feonline tem a dele; tick() e chamado pelo laco do
frontend e, no jogo, pelo laco do play()."""

import json
import os
import time

import feonline
import onlinebar

# O que a OSD le (o liga/desliga do menu dela): {"on": bool}; o pedido dela
# volta no fliperos-radar.cmd ("radar on" / "radar off").
STATUS, COMMAND = "fliperos-radar.json", "fliperos-radar.cmd"
NOTICE_TIME = 15.0          # quanto o aviso fica na tela sem ninguem segurar START
NOTICE_STALE = 60.0         # um aviso mais velho que isso na fila nao aparece
COUNTS_EVERY = 1.0          # as contagens (as luvas acesas) lidas do feonline


def has_network():
    """Uma rota padrao (cabo ou Wi-Fi): a pergunta do radar so com ela."""
    return feonline.conn_type() is not None


def online_id(system, name):
    """O id online de um jogo da lista ("mame:sf2ce"), ou None: o mesmo do
    Matchmaker (mmdata.online_id). O frontend chama daqui, e o que e do
    online so carrega quando o radar e usado."""
    import felink
    import mmdata
    return mmdata.online_id(system, name, felink.netplay_core, felink.savestate_sets)


def party_ok(system, name, players):
    """O Matchmaker abre party deste jogo (o party_profile dele: so rollback,
    um controle por gabinete)? Um jogo de um jogador so no MAME tem id online
    (o driver tem save state), mas party nao."""
    import felink
    import mmparty
    return felink.online_profile((system or {}).get("key", ""), name or "", players,
                                 mmparty.ONLINE_PLAYERS) is not None


# O FT de um duelo: 0 e o jogo livre, depois de 3 a 15 (os FT_* do Matchmaker).
FT_FIRST = 5
FT_STEPS = (0,) + tuple(range(3, 16))
_VERSUS = {}


def has_scoreboard(argv, web):
    """O jogo do argv tem placar versus (o fliperos-versus has: um detector do
    Fightcade ou a tabela): pode haver duelo em FT. web: o fliperos-web do
    fedata (VERSUS, versus_source). O mesmo do Matchmaker.ft_ok."""
    path = getattr(web, "VERSUS", "")
    if not argv or not path or not os.path.isfile(path):
        return False
    if path not in _VERSUS:
        _VERSUS[path] = None
        try:
            import importlib.machinery
            import importlib.util
            loader = importlib.machinery.SourceFileLoader("fliperos_versus", path)
            spec = importlib.util.spec_from_loader("fliperos_versus", loader)
            mod = importlib.util.module_from_spec(spec)
            loader.exec_module(mod)
            _VERSUS[path] = mod
        except Exception:
            pass
    vs = _VERSUS[path]
    if vs is None:
        return False
    try:
        source, core = web.versus_source(argv)
        if not source:
            return False
        return bool(vs.fields_of(source, os.path.splitext(os.path.basename(argv[-1]))[0], None, core)[0])
    except Exception:
        return False


def nick_of(cfg, cabinet_name):
    """O apelido online: o do Matchmaker (matchmaker.json nick) ou o nome do gabinete."""
    nick = cfg.get("nick") if isinstance(cfg, dict) else None
    return nick if isinstance(nick, str) and nick.strip() else cabinet_name


class Radar:
    def __init__(self, nick, on=True, show=True, make_online=None, folder=None, clock=time.monotonic,
                 restore_pending=None, wanted=None, make_prober=None):
        self.nick, self.on, self.show = nick, bool(on), show
        self.make_online = make_online or feonline.Online
        # O ping de quem ve este gabinete no lobby (feping): o medidor so abre
        # quando alguem pede a medida, e responde; quem mede e o Matchmaker dele.
        self.make_prober = make_prober
        self.prober = None
        self.folder = folder
        self.clock = clock
        self.restore_pending = restore_pending or (lambda: False)
        # wanted(gid, scope): um aviso de fora dos favoritos (com pouca gente
        # online, parties.fans) serve aqui? O frontend responde: o jogo esta
        # na lista e, no "genre", o genero dele e o de um favorito. Sem ele: nao.
        self.wanted = wanted
        self.genre = None           # genre(gid): o genero do jogo (o titulo do aviso "genre")
        self.online = None
        self.favs = []
        self.game = None
        self.queue = []             # [(aviso, hora)]
        self.notice = None          # {"msg", "since", "fill"}
        self.joined = None          # o aviso em que START foi segurado: o frontend abre o Matchmaker
        self.counts, self.counts_at = {}, 0.0
        self.down_since = None      # desde quando ligado e sem o servidor (down_for)
        self.in_game = False        # o jogo aberto joga online (set_game)
        self.write_status()

    # -- o que o frontend chama
    def set_on(self, on):
        self.on = bool(on)
        self.write_status()
        if not self.on:
            self.drop()

    def set_game(self, capable):
        """Um jogo que joga online abrindo (True) ou nenhum (False): so com ele a
        OSD mostra o SONAR (e o CPS-2 Recomp espera desafiantes)."""
        if bool(capable) != self.in_game:
            self.in_game = bool(capable)
            self.write_status()

    def set_favourites(self, ids):
        self.favs = [g for g in ids if isinstance(g, str)][:feonline.FAV_MAX]
        if self.online is not None:
            self.online.favourites(self.favs, wide=True)

    def playing(self, gid):
        """O jogo aberto ("mame:sf2ce") ou None (de volta ao frontend)."""
        self.game = gid
        if self.online is not None:
            self.send_presence()

    def lit(self, gid):
        """Alguem online neste jogo (a luva acesa)."""
        return bool(gid) and (self.counts.get(gid) or {}).get("players", 0) > 0

    def tick(self, now=None):
        now = self.clock() if now is None else now
        word = onlinebar.take_command(self.folder or onlinebar.runtime(), COMMAND)
        if word in ("radar on", "radar off"):
            self.set_on(word == "radar on")
        want = self.on and not onlinebar.matchmaker_running(self.folder) and not self.restore_pending()
        if want and self.online is None:
            self.connect()
        elif not want and self.online is not None:
            self.drop()
        if self.online is None:
            return
        for m in self.online.take():
            if m.get("t") == "party" and m.get("op") in ("favourite", "invite"):
                self.add_notice(m, now)
            elif m.get("t") == "party" and m.get("op") == "over":
                self.drop_notice(m.get("party"))
            elif m.get("t") == "probe":
                self.answer_probe(m)
        if self.notice is not None and now - self.notice["since"] >= NOTICE_TIME and not self.notice["fill"]:
            self.notice = None
        while self.notice is None and self.queue:
            m, at = self.queue.pop(0)
            if now - at <= NOTICE_STALE:
                self.notice = {"msg": m, "since": now, "fill": 0.0, "wall": time.time()}
        if now - self.counts_at >= COUNTS_EVERY:
            self.counts_at = now
            snap = self.online.snapshot()
            self.counts = snap.get("counts") or {}
            # online, ou recusado (o update: o frontend cuida): nao esta "sem o servidor".
            if snap.get("status") in ("online", "refused"):
                self.down_since = None
            elif self.down_since is None:
                self.down_since = now

    def hold(self, seconds):
        """START segurado ha tantos segundos (None: solto). Cheio, o aviso vira
        joined (o frontend fecha o jogo e abre o Matchmaker). True ao encher."""
        if self.notice is None:
            return False
        self.notice["fill"] = 0.0 if seconds is None else min(1.0, seconds / onlinebar.HOLD_SECONDS)
        self.notice["held"] = None if seconds is None else time.time() - seconds
        if self.notice["fill"] >= 1.0:
            self.joined, self.notice = self.notice["msg"], None
            if self.joined.get("op") == "invite" and self.online is not None:
                # Chamado (o JOIN de quem esta no lobby): ele fica sabendo e espera o Matchmaker daqui.
                self.online.send({"t": "party", "op": "accept", "party": self.joined["party"]})
            return True
        return False

    def spec(self, title=None):
        """A barra do aviso (onlinebar.join_state), ou None sem aviso. title:
        o nome do jogo pelo id (o da biblioteca), senao o id."""
        n = self.notice
        if n is None:
            return None
        m = n["msg"]
        host = m.get("host") or {}
        return onlinebar.join_state(m["party"], m.get("ft") is not None, host.get("nick") or "?",
                                    host.get("tag") or "", (title(m["game"]) if title else None) or m["game"], n["fill"],
                                    since=n.get("wall"), held=n.get("held"),
                                    head=self.head(m, title))

    def head(self, m, title):
        """O titulo do aviso: o chamado, ou de onde veio (a party num
        favorito e o titulo padrao do onlinebar)."""
        if m.get("op") == "invite":
            return "WANTS TO PLAY WITH YOU"
        kind = "DUEL" if m.get("ft") is not None else "PARTY"
        if m.get("scope") == "all":
            return kind + " ONLINE"
        if m.get("scope") == "genre":
            genre = self.genre(m["game"]) if self.genre else ""
            return ("%s %s" % (genre, kind)).strip().upper()
        return None

    def quiet(self):
        """Numa party (o link da rede local): os avisos que havia saem e os
        que chegarem tambem, ate ela acabar."""
        self.queue, self.notice = [], None

    def take_joined(self):
        j, self.joined = self.joined, None
        return j

    def update_wanted(self):
        """O update que o servidor quer deste gabinete, ou None: o N da recusa
        (fora do update mais novo: o SONAR nao entra) ou o do {"t": "update"}
        que saiu com ele ligado. 0: a recusa sem o numero (o mais novo)."""
        if self.online is None:
            return None
        snap = self.online.snapshot()
        if snap.get("status") == "refused":
            if snap.get("error") != "update":
                return None
            need = snap.get("need")
            need = need if isinstance(need, int) else 0
        else:
            need = snap.get("update")
            if not isinstance(need, int):
                return None
        level = feonline.update_level()
        return None if need and level is not None and level >= need else need

    def down_for(self, now=None):
        """Ha quantos s o SONAR esta ligado e sem o servidor (o feonline
        tentando de novo), ou None (conectado, ou desligado)."""
        if self.online is None or self.down_since is None:
            return None
        return (self.clock() if now is None else now) - self.down_since

    def reconnect(self):
        """TRY AGAIN no aviso da conexao perdida: a rede voltou, uma conexao
        nova ja (sem esperar a proxima tentativa do feonline)."""
        if self.online is not None:
            self.drop()
            self.connect()

    def stop(self):
        self.drop()
        self.hide_status()

    def hide_status(self):
        """Sem o arquivo, o menu da OSD nao mostra o Sonar."""
        try:
            os.unlink(os.path.join(self.folder or onlinebar.runtime(), STATUS))
        except OSError:
            pass

    # -- por dentro
    def add_notice(self, m, now):
        if not isinstance(m.get("party"), str) or not isinstance(m.get("game"), str):
            return
        scope = m.get("scope")
        if scope is not None and not (self.wanted and self.wanted(m["game"], scope)):
            return              # fora dos favoritos: um jogo que nao esta aqui, ou de outro genero
        shown = [self.notice["msg"]] if self.notice else []
        if any(n.get("party") == m["party"] for n in shown + [n for n, _ in self.queue]):
            return
        if m.get("op") == "invite":
            # Um chamado so para este gabinete: antes dos avisos de favorito (o
            # que estiver na tela da lugar a ele).
            if self.notice is not None and self.notice["msg"].get("op") != "invite":
                self.queue.insert(0, (self.notice["msg"], now))
                self.notice = None
            self.queue.insert(0, (m, now))
            return
        self.queue.append((m, now))

    def drop_notice(self, pid):
        """A party do aviso acabou ou encheu (o "over" do servidor): o aviso sai
        da tela e da fila. Ficando, START segurado abria o Matchmaker so para
        dizer THE PARTY IS OVER."""
        if self.notice is not None and self.notice["msg"].get("party") == pid:
            self.notice = None
        self.queue = [(n, at) for n, at in self.queue if n.get("party") != pid]

    def send_presence(self):
        self.online.presence(state="playing" if self.game else "idle", game=self.game, radar=True, show=self.show)

    def connect(self):
        try:
            self.online = self.make_online(self.nick)
        except OSError:
            self.online = None
            return
        self.online.start()
        self.down_since = self.clock()          # (ate o primeiro "online")
        self.send_presence()
        self.online.favourites(self.favs, wide=True)

    def answer_probe(self, m):
        """Um {"t": "probe"} de quem tem este gabinete na tela: o medidor abre
        (na primeira) e responde, e o Matchmaker de la mostra o ping."""
        if self.prober is None:
            make = self.make_prober
            if make is None:
                import feping
                make = feping.Prober
            online = self.online
            try:
                self.prober = make(lambda msg: online.send(msg))
                self.prober.start()
            except OSError:
                self.prober = None              # sem UDP: fica o --MS la
                return
        self.prober.handle(m)

    def drop(self):
        if self.prober is not None:
            self.prober.stop()
            self.prober = None
        if self.online is not None:
            self.online.stop()
        self.online = None
        self.down_since = None
        self.queue, self.notice, self.counts = [], None, {}

    def write_status(self):
        path = os.path.join(self.folder or onlinebar.runtime(), STATUS)
        try:
            with open(path + ".tmp", "w") as f:
                # pid: o frontend vivo (um status que sobrou de um frontend
                # fechado a forca nao vale); game: o jogo aberto joga online.
                json.dump({"on": self.on, "pid": os.getpid(), "game": self.in_game}, f)
            os.replace(path + ".tmp", path)
        except OSError:
            pass
