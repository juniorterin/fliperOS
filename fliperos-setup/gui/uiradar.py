#!/usr/bin/env python3
# O SONAR (o radar online, gui/feradar.py) num tema em HTML (gui/fliperos-ui): a
# ponte do frontend para o Matchmaker. A pergunta depois do guia, o Tab > SONAR,
# as luvas nos jogos que jogam online, o azulejo ONLINE do menu do jogo (a
# party ou o duelo em FT), o aviso de uma party num favorito (START segurado: o
# Matchmaker entra nela) e, no jogo, o aviso na OSD.
#
# Como o gui/uiflow.py: a logica e a do frontend classico (gui/fliperos-frontend),
# os metodos dele usados como estao (BORROW). O Matchmaker abre como no classico,
# so que a parte dele em HTML (fliperos-ui matchmaker, o backend.run_matchmaker),
# e o frontend volta quando ele fecha. O tema desenha o evento "radar".

import json
import time

BORROW = ("radar_answer", "radar_start", "radar_in_game", "radar_game_tick", "radar_game_end", "online_id",
          "radar_tick", "radar_spec", "game_title", "online_tile", "ft_ok", "last_ft", "play_online",
          "open_matchmaker", "game_of", "radar_genre", "radar_wanted", "radar_capable", "radar_set",
          "radar_lost_check")


class Sonar:
    def __init__(self, backend, fefront):
        self.be = backend
        self.fe = fefront
        self.fd = backend.fedata
        self.pg = backend.pg
        self.shot = bool(getattr(backend, "headless", False))
        self.RADAR = fefront.Frontend.RADAR and backend.part != "matchmaker"
        cfg = backend.cfg
        self.radar_cfg = cfg.get("radar") if cfg.get("radar") in (True, False) else None
        self.radar = None
        self.radar_asked = False
        self.radar_ids = {}
        self.radar_favs_at = 0.0
        self.overlay = None         # (o da pagina: o aviso so conta o START com a lista livre)
        self.sent = None
        if self.radar_cfg is True:
            self.radar_start()

    # ── O que os metodos do Frontend esperam ──
    @property
    def lib(self):
        return self.be.lib

    @property
    def input(self):
        return self.be.input

    @property
    def sfx(self):
        return self.be.sfx

    def say(self, text, seconds=1.6):
        self.be.notice(text, seconds)

    def remember(self):
        cfg = self.fe.load_config()
        cfg["radar"] = self.radar_cfg
        self.fe.save_config(cfg)
        self.be.cfg = cfg

    def in_link_party(self):
        flow = self.be.flow
        return flow.link_game is not None or flow.overlay in ("lobby", "transfer")

    def net_prompt(self, *args, **kw):
        """O aviso da rede (o SONAR ligando, a conexao perdida): uma tela do
        FliperOS (gui/uiflow.py), que todo tema mostra; com outra aberta, nada."""
        flow = self.be.flow
        if flow.overlay:
            return
        flow.net_prompt(*args, **kw)
        flow.push(force=True)

    def run_matchmaker(self, argv):
        self.be.run_matchmaker(argv)

    def set_game(self, capable):
        """O Frontend.play avisa se o jogo que abre joga online (o status do
        radar: a OSD so mostra o SONAR com ele)."""
        if self.radar is not None:
            self.radar.set_game(capable)

    # ── A pagina ──
    def ask(self):
        """O guia fechou (a primeira pagina): a pergunta, uma vez por abertura e
        so com rede (o after_guide do classico)."""
        if not self.RADAR or self.shot or self.radar_asked:
            return False
        self.radar_asked = True
        import feradar
        return bool(feradar.has_network())

    def ids(self, key, names):
        """O id online de cada jogo (None: nao joga online), para as luvas."""
        system = next((s for s in self.lib.systems if s.get("key") == key), None)
        if system is None:
            return {}
        return {n: self.online_id({"Name": n, "_system": system}) for n in names[:400] if isinstance(n, str)}

    def marks(self, games):
        """A luvinha (fliperos.sonar.marks): os jogos da lista que jogam online,
        {id do jogo: id online}; vazio com o SONAR desligado (o tema padrao so
        desenha as luvas com ele ligado). Aceso e quantos jogam vem no estado
        (lit, players)."""
        if self.radar_cfg is not True or not self.RADAR:
            return {}
        out = {}
        for g in games:
            gid = self.online_id(g)
            if gid:
                out["%s:%s" % (g["_system"]["key"], g["Name"])] = gid
        return out

    def tile(self, g):
        """O azulejo ONLINE do menu do jogo, com o FT quando ele tem placar."""
        t = self.online_tile(g) if g else None
        if t is None:
            return None
        import feradar
        t["ft"] = bool(self.ft_ok(g))
        t["n"] = self.last_ft()
        t["steps"] = list(feradar.FT_STEPS)
        return t

    def state(self):
        r = self.radar
        on = r is not None and r.on
        spec = None
        if on and r.notice is not None:
            spec = r.spec(self.game_title)
        # local: o aviso da party de outro gabinete da rede local (uiflow, a
        # mesma barra; ele espera o do SONAR sair).
        lan_spec = getattr(getattr(self.be, "flow", None), "lan_spec", None)
        # players: quantos jogam agora cada jogo aceso (o numero ao lado da luvinha).
        players = {g: int((c or {}).get("players", 0)) for g, c in (r.counts or {}).items()
                   if (c or {}).get("players", 0) > 0} if on else {}
        return {"available": bool(self.RADAR), "on": self.radar_cfg is True,
                "lit": sorted(players), "players": players,
                "notice": spec, "local": lan_spec() if lan_spec is not None and not self.shot else None}

    def tick(self, now):
        if self.radar is not None:
            self.radar_tick(now)
        self.push()

    def push(self, force=False):
        st = self.state()
        text = json.dumps(st, sort_keys=True, default=str)
        if force or text != self.sent:
            self.sent = text
            self.be.event("radar", **st)


def borrow(fefront):
    for name in BORROW:
        setattr(Sonar, name, getattr(fefront.Frontend, name))
