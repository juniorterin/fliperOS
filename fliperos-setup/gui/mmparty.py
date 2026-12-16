# A party online do Matchmaker (fase 2): a party da rede local de sempre
# (felink: a sala, o plano, o servidor de arquivos, o comando do jogo) dentro
# do tunel da party (fetunnel), no endereco que o servidor deu a este gabinete.
#
# Quem abre (host): o servidor da a party (opened) -> o tunel sobe -> a sala
# do felink abre no endereco do tunel (o numero 1) e serve os arquivos do jogo
# so a quem chega direto (o relay so leva os controles).
# Quem entra (guest): joined -> o tunel liga ao anfitriao -> se falta o jogo
# e o caminho e direto, os arquivos vem dele (fetch_files) -> entra na sala.
#
# O atraso de entrada vai no plano (felink.online_delay, pelo ping do pior par
# do tunel): o anfitriao o poe no perfil antes de comecar.
#
# Nada aqui desenha: o Matchmaker chama tick() e le state().

import threading
import time

import felink
import fenat
import feportmap
import fetunnel

RTT_WAIT = 8.0          # o anfitriao espera o ping do tunel ate isso antes de comecar (a corrida do relay cabe)
RTT_DEFAULT = 100       # sem ping nenhum medido, o atraso e o de 100 ms
# Sem caminho direto e sem o relay (o servidor sem credenciais, o teto do mes):
# abrir a porta no roteador costuma resolver.
NO_PATH = ("NO WAY TO THE OTHER CABINET (NO DIRECT PATH AND NO RELAY). OPEN UDP PORT %d ON THE ROUTER"
           " (OR TURN ON UPNP)" % fenat.PARTY_PORT)
# A lista dos arquivos (/manifest) recusada ou sem resposta: cada lado do
# tunel marca o caminho direto no seu ritmo, e quem entra pode pedir antes de o
# anfitriao o ver direto (ele recusa: a ROM so vai direto). Tenta de novo.
MANIFEST_TRIES, MANIFEST_GAP = 8, 1.0
# Online, cada gabinete e um jogador so: o que conecta, tenha quantos controles
# tiver (a party da rede local do frontend pega um jogador por controle). Assim
# os lugares da sala e os gabinetes que o servidor deixa entrar sao a mesma conta.
ONLINE_PLAYERS = 1


def fetch_missing(host_ip, home, port=felink.PORT_FILES, progress=None, tries=MANIFEST_TRIES, sleep=time.sleep):
    """Os arquivos do jogo que o anfitriao serve e que este gabinete NAO tem.
    Um que ele ja tem (outra versao da ROM, a BIOS do Neo Geo) nunca e
    sobrescrito: a party online nao mexe no acervo de ninguem. (ok, faltou)."""
    import json
    import os
    import urllib.request
    manifest = None
    for attempt in range(max(1, tries)):
        try:
            with urllib.request.urlopen("http://%s:%d/manifest" % (host_ip, port), timeout=5) as r:
                manifest = json.load(r)
            break
        except (OSError, ValueError):
            if attempt + 1 < tries:
                sleep(MANIFEST_GAP)
    if manifest is None:
        return False, []
    wanted = [m["path"] for m in manifest if not os.path.exists(os.path.join(home, m["path"]))]
    if not wanted:
        return True, []
    return felink.fetch_files(host_ip, home, wanted, port=port, progress=progress)


class TunnelPresence:
    """A presenca da sala do felink online: os outros gabinetes nao a ouvem
    por broadcast (o tunel e de ponto a ponto); quem diz ao mundo o que este
    gabinete faz e o servidor (o Matchmaker manda a presenca)."""

    def table(self):
        return []

    def say(self, **info):
        pass

    def stop(self):
        pass


class OnlineLink(felink.Link):
    """O felink.Link no tunel: o "cabo" e a wg-fliperos com o endereco da party."""

    def __init__(self, home, tunnel, name, ident=None, profiles=None, local_players=ONLINE_PLAYERS,
                 clock=time.monotonic):
        net = tunnel.addr.rsplit(".", 1)[0]
        wire = felink.Wire("wg-fliperos", tunnel.addr, "255.255.255.0", net + ".255")
        super().__init__(home, profiles=profiles, wire=wire, ident=ident, name=name, clock=clock,
                         local_players=local_players)
        self.tunnel = tunnel
        self.presence = TunnelPresence()
        self.rtt_since = None                 # desde quando se espera o ping de alguem (start_now)
        self.asked = False                    # o START apertado na espera (start_now)
        self.file_allow = tunnel.direct       # a ROM so vai a quem chega direto

    def poll(self, now):
        pass                                  # nao ha cabo a conferir: o tunel e do fetunnel

    def tune(self):
        """O atraso de entrada pelo ping do pior par, no perfil (vai no plano)."""
        if self.profile is None:
            return None
        rtt = self.tunnel.worst_rtt()
        self.profile["input_delay"] = felink.online_delay(rtt if rtt is not None else RTT_DEFAULT, self.profile)
        return self.profile["input_delay"]

    def unmeasured(self):
        """Os pares ja ligados (direto ou pelo relay) ainda sem o ping medido."""
        return [p for p in self.tunnel.snapshot()["peers"]
                if p.get("path") in ("direct", "relay") and p.get("rtt") is None]

    def arriving(self):
        """Os pares do tunel (ja na party do servidor) que ainda nao chegaram a
        sala do felink: o tunel deles ainda liga, ou a entrada vem a caminho."""
        inside = {m.get("ip") for m in self.party.snapshot()["members"]} if self.party else set()
        return [p for p in self.tunnel.snapshot()["peers"]
                if p.get("path") != "failed" and p.get("addr") not in inside]

    def start_now(self):
        if self.role == "host":
            # O atraso sai do ping de todos: quem acabou de entrar ainda nao tem
            # o dele. Espera ate RTT_WAIT s, contados de quando a espera comecou
            # (nao de quando a sala abriu: ela pode ter ficado aberta minutos).
            # Quem ja esta no tunel e ainda nao chegou a sala tambem e esperado
            # (o START logo depois de alguem entrar o deixava de fora, com o
            # aviso THE PARTY ALREADY STARTED).
            # Sozinho (a party do RetroArch abre o jogo na hora) nao ha ping a esperar.
            now = self.clock()
            alone = not self.tunnel.snapshot()["peers"]
            if not alone and (self.tunnel.worst_rtt() is None or self.unmeasured() or self.arriving()):
                if self.rtt_since is None:
                    self.rtt_since = now
                if now - self.rtt_since < RTT_WAIT:
                    self.asked = True         # o START apertado vale: tick() tenta de novo
                    return False
            else:
                self.rtt_since = None
            self.asked = False
            self.tune()
        return super().start_now()

    def tick(self, now=None):
        if self.role == "host" and not self.plan:
            self.tune()
            if self.asked:
                self.start_now()              # o START da espera: comeca quando todos chegam (ou RTT_WAIT s)
        return super().tick(now)


class OnlineParty:
    """Uma party online deste gabinete, do "opened"/"joined" do servidor ao fim.

    online: o feonline.Online; msg: a mensagem opened (host) ou joined (guest);
    game: {"system", "name", "profile", "files", "rom", "wanted"} do Matchmaker
    (files: o que o host serve; wanted: o que o guest precisa, relativos ao home).
    tunnel_factory e link_factory: os testes trocam."""

    def __init__(self, online, msg, game, home, name, tunnel_factory=None, link_factory=None,
                 relay_only=False, clock=time.monotonic):
        self.online, self.game, self.home, self.name = online, game, home, name
        self.role = "host" if msg.get("op") == "opened" else "guest"
        self.party_id = msg["party"]
        self.addr = msg["addr"]
        self.host = msg.get("host")                     # o anfitriao (guest)
        self.members = list(msg.get("members") or [])
        self.clock = clock
        make_tunnel = tunnel_factory or (lambda addr: fetunnel.Tunnel(addr, online.send, relay_only=relay_only,
                                                                     portmap=feportmap.PortMap()))
        self.tunnel = make_tunnel(self.addr)
        self.link_factory = link_factory or (lambda: OnlineLink(home, self.tunnel, name))
        self.link = None
        self.stage = "tunnel"           # tunnel, fetch, lobby, playing, closed, failed
        self.message = None
        self.progress = None            # (feito, total) da copia dos arquivos
        self.files = None               # os arquivos que vem (a tela da copia)
        self.fetching = None
        self.started_at = clock()
        self.locked = False             # o servidor ja nao deixa entrar mais ninguem (a sala cheia)

    def start(self):
        self.tunnel.start(self.members)

    def handle(self, msg):
        """Uma mensagem do servidor (do online.take()): o tunel e o fim da party."""
        kind, op = msg.get("t"), msg.get("op")
        if kind == "session" and self.stage == "playing":
            return          # no jogo, o tunel segue sem o servidor: so a party fechada o fecha
        if kind == "party" and op == "closed" or kind == "session":
            self.finish("closed", "THE PARTY IS OVER" if kind == "party" else "THE CONNECTION DROPPED")
            return
        if msg.get("party") not in (None, self.party_id) and kind == "party":
            return
        self.tunnel.handle(msg)

    def state(self):
        snap = self.tunnel.snapshot()
        lobby = self.link.lobby() if self.link else None
        return {"stage": self.stage, "role": self.role, "message": self.message, "tunnel": snap, "lobby": lobby,
                "progress": self.progress, "rtt": self.tunnel.worst_rtt()}

    def host_peer(self):
        if not self.host:
            return None
        return next((p for p in self.tunnel.snapshot()["peers"] if p["id"] == self.host["id"]), None)

    def tick(self, now=None):
        """Chamado do laco do Matchmaker. "launch" na hora de abrir o jogo."""
        now = self.clock() if now is None else now
        if self.stage in ("closed", "failed"):
            return None
        snap = self.tunnel.snapshot()
        if snap["status"] == "failed":
            return self.finish("failed", "NO TUNNEL: " + (snap["error"] or "")[:40])
        if self.stage == "tunnel":
            if self.role == "host" and snap["status"] == "up":
                self.open_room()
            elif self.role == "guest":
                peer = self.host_peer()
                if peer and peer["path"] == "failed":
                    return self.finish("failed", NO_PATH)
                if peer and peer["path"] in ("direct", "relay"):
                    self.after_tunnel(peer)
        elif self.stage == "fetch" and self.fetching is not None and not self.fetching.is_alive():
            self.fetching = None
            if self.stage == "fetch":
                self.join_room()
        if self.link and self.stage in ("lobby", "playing"):
            got = self.link.tick(now)
            if (self.role == "host" and not self.locked and self.link.plan
                    and not self.link.profile.get("late")):
                # O plano feito (a sala cheia, ou o START): ninguem mais entra
                # pelo servidor ja na contagem, nao so quando o jogo abre (quem
                # chegasse nesses segundos ouviria THE PARTY ALREADY STARTED).
                self.locked = True
                self.online.send({"t": "party", "op": "lock", "open": False})
            if got == "launch":
                self.stage = "playing"
                self.online.send({"t": "party", "op": "lock", "open": bool(self.link.profile.get("late"))})
                return "launch"
            if got == "closed":
                return self.finish("closed", "THE PARTY IS OVER")
        return None

    def open_room(self):
        self.link = self.link_factory()
        g = self.game
        if not self.link.host_game(g["profile"], g["system"], g["name"], g.get("files") or [], rom=g.get("rom")):
            return self.finish("failed", self.link.message or "COULD NOT OPEN THE PARTY")
        self.stage = "lobby"

    def after_tunnel(self, peer):
        """O guest ligado ao anfitriao: sem o jogo, copia o que falta (so pelo
        caminho direto) e entra na sala; com o jogo, entra direto."""
        if self.game.get("have", True):
            return self.join_room()
        if peer["path"] != "direct":
            return self.finish("failed", "NEEDS THE ROM (NOT THROUGH THE RELAY)")
        self.stage = "fetch"
        self.progress = (0, 0)

        def fetch():
            def progress(done, total, path):
                self.progress = (done, total)
                self.files = self.files or []
                if path not in self.files:
                    self.files.append(path)
            ok, missing = fetch_missing(peer["addr"], self.home, progress=progress)
            if not ok:
                self.finish("failed", "THE GAME DID NOT COME (%d FILES)" % len(missing))
        self.fetching = threading.Thread(target=fetch, name="fliperos-party-fetch", daemon=True)
        self.fetching.start()

    def join_room(self):
        self.link = self.link_factory()
        g = self.game
        party = {"host_ip": self.host["addr"], "game": g["name"], "system": g["system"]}
        if not self.link.join_party(party, g["profile"], g["system"], g["name"], rom=g.get("rom")):
            return self.finish("failed", self.link.message or "COULD NOT JOIN")
        self.stage = "lobby"

    def command(self, base):
        # Num duelo (a party com FT): o jogo travado, o FairPlay v2 (felink).
        self.link.fairplay = (self.game or {}).get("ft") is not None
        return self.link.command(base)

    def finish(self, stage, message=None):
        if self.stage in ("closed", "failed"):
            return None
        self.stage, self.message = stage, message
        return None

    def leave(self):
        """Sai da party (a do host fecha para todos), o tunel desce."""
        if self.link:
            try:
                self.link.leave()
            except OSError:
                pass
        if self.stage not in ("closed", "failed"):
            self.online.send({"t": "party", "op": "leave"})
            self.stage = "closed"
        self.tunnel.stop()
