#!/usr/bin/env python3
# As telas do FliperOS que um tema em HTML mostra mas nao decide (gui/fliperos-ui):
# o link entre gabinetes e a party na rede local (gui/felink.py), a midia fisica
# (gui/femedia.py: os drives de CD/DVD e o OSCR), a barra do que falta para abrir
# um jogo (o jogo Namco a extrair, o core ou o emulador a instalar, o disco da
# Chihiro a preparar) e a pergunta do disco novo (gui/festorage.py).
#
# A logica e a do frontend classico (gui/fliperos-frontend): os metodos dele sao
# usados aqui como estao (BORROW), sobre o mesmo estado (overlay e ov). O que muda
# e a saida: em vez de desenhar, snapshot() devolve o estado em JSON para a pagina
# (o evento "flow"), e o backend manda para act() as teclas enquanto uma dessas
# telas esta aberta. A documentacao: docs/wiki/Themes.md (Link, party and physical
# media).

import atexit
import json
import os
import threading
import time
import types

# Os metodos do Frontend (gui/fliperos-frontend) usados como estao. Eles leem os
# globais do modulo de la (missing_core, MEDIA_MIN_LOAD...), que seguem valendo.
BORROW = (
    "link_profile", "link_kind", "link_mark", "link_rom", "link_parties", "link_party", "link_files",
    "link_host", "link_join", "link_act", "party_block", "lan_notice", "lan_tick", "lan_spec", "in_link_party",
    "device", "media_open", "media_card", "cart_info", "oscr_result", "media_labels", "media_choose",
    "media_list", "media_act", "media_play", "media_rip", "none_ov", "boot_leave", "media_tick",
    "unpack_start", "core_start", "emulator_start", "chihiro_start", "recomp_start", "wine_start", "fetch_start",
    "unpack_tick", "launch_pending", "storage_tick", "storage_act",
    "net_prompt", "net_close", "netcheck_tick", "netcheck_act",
)
# As teclas que vao para a tela aberta (o resto nao faz nada nela).
KEYS = ("up", "down", "left", "right", "b1", "b2")
MEDIA_POLL = 2.0


class Flow:
    def __init__(self, backend, fefront, boot_media=None, shot=False):
        self.be = backend
        self.fe = fefront
        self.lib = backend.lib
        self.fd = backend.fedata
        import felink
        import femedia
        import festorage
        import feview
        self.felink, self.fm, self.fst = felink, femedia, festorage
        self.view = types.SimpleNamespace(INSERT_TIME=feview.INSERT_TIME)
        self.overlay, self.ov = None, {}
        self.shot = shot
        self.picking = False
        self.in_game = False
        self.last_input = time.monotonic()
        self.target = None         # o id do jogo da tela aberta (game())
        self.sent = None           # o ultimo snapshot mandado (o evento so sai quando muda)
        self.devices_sent = None
        cfg = backend.cfg
        emus = cfg.get("media_emulators")
        self.media_emus = dict(emus) if isinstance(emus, dict) else {}
        # A midia fisica: os drives agora (a tela do boot pela midia precisa deles
        # ja) e depois a cada MEDIA_POLL s numa thread, parada durante o jogo.
        self.devices = []
        if not shot:
            try:
                self.devices = femedia.scan()
            except Exception:      # sem /sys/block (um container): nenhum drive
                self.devices = []
            threading.Thread(target=self.media_watch, daemon=True).start()
        # O boot pela midia (Setup > Frontend > Boot from media): a tela que
        # pede o disco do drive escolhido; o botao 2 sai dela para a lista.
        self.boot = None
        if boot_media:
            self.boot = boot_media
            self.overlay, self.ov = "medianone", self.none_ov()
        # O link (felink.Link): a presenca na rede cabeada, a party e o comando.
        felink.NONBLOCKING = True
        felink.warm_scans()
        self.link = felink.Link(self.fd.web.player_home(), wire=None if shot else False)
        self.link.vertical = bool(getattr(backend, "vertical", False))
        self.lan = None            # o aviso da party de outro gabinete (Frontend.lan_tick)
        self.link_game = None
        self.link_sig = None
        self.parties_seen = set()
        self.players_seen = None
        fake = os.environ.get("FLIPEROS_LINK_FAKE")
        self.link_fake = bool(fake) or shot
        if self.link_fake:
            felink.fake_link(self.link, fake)
        elif self.fe.Frontend.LAN_LINK:
            self.link.start()
            atexit.register(self.link.stop)
        self.storage = festorage.Offers()

    # ── O que os metodos do Frontend esperam ──
    @property
    def commercial(self):
        return self.be.launcher.commercial

    def say(self, text, seconds=1.6):
        self.be.notice(text, seconds)

    @property
    def input(self):
        return self.be.input

    def radar_notice_up(self):
        """O aviso do SONAR na tela: o da party local espera ele sair."""
        sonar = getattr(self.be, "sonar", None)
        return sonar is not None and sonar.radar_spec() is not None

    def lan_join(self, lan, p):
        """START cheio no aviso: entra na party (o JOIN do jogo lan["g"])."""
        self.link_enter(lan["g"], p["party"])

    def game(self):
        return self.be.find(self.target) if self.target else None

    def remember(self):
        """O emulador escolhido para cada console (frontend.json media_emulators)."""
        cfg = self.fe.load_config()
        cfg["media_emulators"] = self.media_emus
        self.fe.save_config(cfg)

    def locked(self):
        return self.be.launcher.locked()

    def nag(self):
        self.be.alert("INSERT COIN")
        self.be.event("credit", left=0, nag=True)

    def buzz(self, event):
        buzzer = getattr(self.be.input, "buzzer", None)
        if buzzer:
            buzzer.feel(event)

    def rebuild(self, keep=None):
        """A lista mudou (um jogo extraido, um rip novo): a pagina le de novo."""
        self.be.index.clear()
        self.be.event("library", changed=[])

    def launch(self, argv=None, game=None, media=False):
        """O launch do Frontend ate a hora de abrir: o jogo Namco extraido, o
        core, o emulador ou o disco da Chihiro antes (com a barra), o modo
        comercial; depois o backend fecha a pagina e abre o jogo."""
        f = self.fe
        g = None if media else (game or self.game())
        if g is not None:
            self.target = "%s:%s" % (g["_system"]["key"], g["Name"])
        if g and g.get("Packed") and argv is None:
            if self.locked():
                self.nag()
                return
            self.unpack_start(g)
            return
        argv = argv or (self.lib.command(g) if g else None)
        if not argv:
            self.be.alert("CANNOT OPEN THIS GAME")
            return
        if self.locked():
            self.nag()
            return
        # O que falta, na ordem do frontend classico (missing_step, a mesma lista dos dois).
        kind, value = f.missing_step(argv) or (None, None)
        core = value if kind == "core" else None
        emulator = value if kind == "emulator" else None
        if core or emulator:
            # O core do RetroArch ou o emulador que falta: pergunta antes de baixar (NO
            # escolhido); YES instala com a barra e abre o jogo.
            back = (self.overlay, self.ov)
            title = (g or {}).get("Title") or (g or {}).get("Name") or ""

            def install():
                self.overlay, self.ov = back
                if core:
                    self.core_start(g, argv, core, media)
                else:
                    self.emulator_start(g, argv, emulator, media)
            label = (f.core_label(core) + " (RetroArch)") if core else f.emulator_label(emulator)
            self.ask("DOWNLOAD THE CORE?" if core else "INSTALL THE EMULATOR?",
                     [label.upper(), ("TO PLAY " + title.upper()) if title else "TO PLAY THIS GAME",
                      "IT IS DOWNLOADED FROM THE INTERNET"], install, back=back)
            return
        start = {"chihiro": self.chihiro_start, "recomp": self.recomp_start, "wine": self.wine_start}.get(kind)
        if start:
            start(g, argv, value, media)
            return
        self.be.run_game(argv, g)
        self.last_input = time.monotonic()

    # ── A midia fisica ──
    def media_watch(self):
        while True:
            if not self.in_game:
                try:
                    self.devices = self.fm.scan()
                except Exception:  # um drive sumindo no meio da leitura
                    pass
            time.sleep(MEDIA_POLL)

    def devices_state(self):
        return [{"key": d["key"], "kind": d["kind"], "name": d["name"], "model": d.get("model", ""),
                 "state": d.get("state", ""), "label": d.get("label", "")} for d in self.devices]

    def media_start(self, key):
        """O botao 1 num drive da fileira PHYSICAL MEDIA (fliperos.media.open)."""
        d = self.device(key)
        if not d:
            return False
        self.media_open(d)
        return True

    # ── O link ──
    def link_options(self, g):
        """Os azulejos de link do menu do jogo (os do Frontend.popup_tiles depois
        do PLAY): JOIN de cada party aberta, as que nao aceitam mais gente e NEW;
        sem party, LINK PLAY ou PARTY PLAY. Vazio sem outro gabinete na rede."""
        prof = self.link_profile(g)
        if not prof or not self.link.others():
            return []
        net = bool(prof.get("netplay"))
        word = ("LOCAL PARTY", "LOCAL PARTY PLAY") if net else ("LOCAL LINK", "LOCAL LINK PLAY")
        parties = self.link.parties_for(g["_system"]["key"], g["Name"])
        local = self.link.max_take(prof)
        out = []
        for p in parties:
            if self.party_block(p) is None:
                most = max(1, min(local, (p["max"] or 0) - p["used"]))
                out.append({"kind": "join", "label": "JOIN " + word[0], "party": self.party_state(p),
                            "net": net, "most": most})
        for p in parties:
            if self.party_block(p) is not None:
                out.append({"kind": "closed", "label": self.party_block(p), "party": self.party_state(p), "net": net})
        out.append({"kind": "new" if parties else "link", "label": "NEW " + word[0] if parties else word[1],
                    "net": net, "max": prof["max"], "most": min(local, prof["max"])})
        return out

    def link_marks(self, games):
        """Os jogos do sistema que fazem link ou party, {id: {"kind"}} (o globo
        ou os controles na lista); vazio sem outro gabinete na rede."""
        if not self.link.available() or not self.link.others():
            return {}
        out = {}
        for g in games:
            kind = self.link_kind(g)
            if kind:
                out[self.gid(g)] = {"kind": kind}
        return out

    def party_state(self, p):
        """Uma party para a pagina: o id, o gabinete, o jogo, as vagas e o estado."""
        return {"id": p["party"], "host": self.felink.clean_name(p.get("host")) or "A CABINET",
                "game": self.party_game(p), "used": p.get("used", 0), "max": p.get("max"),
                "state": p.get("state"), "joinable": self.party_block(p) is None, "why": self.party_block(p)}

    def party_game(self, p):
        """O id do jogo da party nesta lista (None se este gabinete nao o tem)."""
        want = (self.felink.emulator_key(p["system"]), p["game"])
        for cat in self.lib.systems:
            if (cat.get("emu") or cat["key"], p["game"]) == want or \
                    (self.felink.emulator_key(cat["key"]), p["game"]) == want:
                gid = "%s:%s" % (cat["key"], p["game"])
                if self.be.find(gid):
                    return gid
        return None

    def link_state(self):
        link = self.link
        return {"available": link.available(), "others": link.others() if link.available() else False,
                "players": link.local_players,
                "parties": [self.party_state(p) for p in link.parties()] if link.available() else []}

    def link_start(self, gid, take=None):
        """NEW LINK / LINK PLAY / PARTY PLAY no jogo gid (fliperos.link.host)."""
        if not self.be.find(gid):
            return False
        self.target = gid
        self.link_host(self.take(take))
        return self.overlay == "lobby"

    def link_enter(self, gid, party_id, take=None):
        """JOIN na party party_id (fliperos.link.join): a copia dos arquivos que
        faltam e a entrada."""
        g = self.be.find(gid)
        if not g:
            return False
        party = next((p for p in self.link.parties_for(g["_system"]["key"], g["Name"]) if p["party"] == party_id), None)
        if not party or self.party_block(party) is not None:
            self.say(party and self.party_block(party) or "THE PARTY IS NOT OPEN", 2.4)
            return False
        self.target = gid
        self.link_join(party, self.take(take))
        return True

    @staticmethod
    def take(value):
        return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None

    def link_tick(self, now):
        """O cabo, a rede e a party a cada volta (o Frontend.link_tick sem a lista
        de la): o evento "parties" quando a rede muda, o aviso de quem comecou a
        jogar, a copia que acabou e a hora de abrir o jogo."""
        link = self.link
        if not self.link_fake:
            link.poll(now)
        players = link.local_players
        if self.players_seen is not None and players != self.players_seen:
            self.say("%d PLAYER%s" % (players, "" if players == 1 else "S"), 2.5)
        self.players_seen = players
        if not link.available():
            if self.overlay in ("lobby", "transfer"):
                self.overlay = None
                self.say("NO NETWORK CABLE", 3)
            if self.link_sig != ():
                self.link_sig = ()
                self.be.event("parties", **self.link_state())
            return
        self.notify_parties(link.parties())
        self.lan_tick(now)
        sig = tuple((p["party"], p["system"], p["game"], p["used"], p["state"]) for p in link.parties())
        if sig != self.link_sig:
            self.link_sig = sig
            self.be.event("parties", **self.link_state())
        if self.overlay == "transfer" and self.ov.get("result") not in (None, "cancel"):
            ok, party, g = self.ov["result"], self.ov["party"], self.link_game
            self.overlay = None
            if not ok:
                self.say("COULD NOT COPY THE GAME FILES", 3)
            elif link.join_party(party, self.link_profile(g), g["_system"]["key"], g["Name"], self.link_rom(g),
                                 take=self.ov.get("take")):
                self.overlay, self.ov = "lobby", {}
            else:
                self.say(link.message or "COULD NOT JOIN", 3)
        r = link.tick(now)
        if r == "launch":
            self.launch_link()
        elif r == "closed":
            link.leave()
            self.overlay = None
            self.say("THE LOCAL PARTY CLOSED", 3)

    def notify_parties(self, parties):
        """Uma party ou um link novo de outro gabinete: o aviso (Frontend.lan_notice,
        a barra das notificacoes; START segurado entra). A deste gabinete nao avisa."""
        link = self.link
        mine = link.ident if link.role == "host" else ((link.guest.party or {}).get("party") if link.guest else None)
        ids = set()
        for p in parties:
            if not p.get("host"):
                continue
            ids.add(p["party"])
            if p["party"] in self.parties_seen or p["party"] == mine:
                continue
            gid = self.party_game(p)
            g = self.be.find(gid) if gid else None
            name = self.felink.clean_name(p["host"]) or "A CABINET"
            self.lan_notice(p, name, self.fd.short_title(g) if g else "", gid if g else None)
        self.parties_seen = ids

    def launch_link(self):
        """A party chegou na hora: o jogo abre com o comando deste numero."""
        g = self.link_game
        argv = self.lib.command(g) if g else None
        if not argv:
            self.link.leave()
            self.overlay = None
            self.say("CANNOT OPEN THIS GAME")
            return
        argv = self.link.command(argv)
        self.overlay = None
        self.launch(argv, g)
        self.link.leave()
        self.link_game = None

    # ── A confirmacao do FliperOS (o que um tema pede e nao tem volta) ──
    def ask(self, title, lines, yes, back=None, extra=None):
        """Abre a pergunta SIM/NAO do FliperOS (NAO escolhido); yes() roda so
        com o botao 1 de verdade em SIM (as teclas das telas do FliperOS vem
        do backend, nunca da pagina). back: a tela que volta com o NAO (o
        cartao do disco do drive); sem ele, nenhuma. extra: campos a mais na
        tela (delete: o jogo e os arquivos, a caixa de apagar do tema padrao)."""
        self.overlay = "confirm"
        self.ov = {"title": title, "lines": list(lines), "sel": 1, "yes": yes, "back": back, "extra": extra or {}}
        self.push(force=True)

    def confirm_act(self, a):
        ov = self.ov
        if a in ("left", "right", "up", "down"):
            ov["sel"] ^= 1
        elif a == "b2" or (a == "b1" and ov["sel"] == 1):
            self.overlay, self.ov = ov.get("back") or (None, None)
        elif a == "b1":
            self.overlay, self.ov = None, None
            try:
                ov["yes"]()
            except Exception as e:      # o que a pergunta fazia falhou: a pagina segue
                self.be.event("notice", text=("FAILED: %s" % e)[:80].upper(), seconds=4)

    # ── A tela aberta ──
    def active(self):
        return bool(self.overlay)

    def act(self, a):
        if a == "esc":
            a = "b2"
        if a not in KEYS:
            return
        self.last_input = time.monotonic()
        o = self.overlay
        if o in ("lobby", "transfer"):
            self.link_act(a)
        elif o and o.startswith("media"):
            self.media_act(a)
        elif o == "unpack":
            if a == "b2":
                self.ov["cancel"].set()
        elif o == "storage":
            self.storage_act(a)
        elif o == "confirm":
            self.confirm_act(a)
        elif o == "netcheck":
            self.netcheck_act(a)

    def tick(self, now):
        """A cada volta do laco do backend: a rede, o disco lido, a barra que
        acabou, o disco novo; e o evento "flow" quando a tela muda."""
        if self.shot:
            return
        self.link_tick(now)
        self.media_tick(now)
        self.unpack_tick()
        self.netcheck_tick()
        if not self.overlay and self.be.ready and not self.commercial:
            self.storage_tick(now)
        self.push()
        devices = self.devices_state()
        if devices != self.devices_sent:
            self.devices_sent = devices
            self.be.event("media", devices=devices)

    def push(self, force=False):
        snap = self.snapshot()
        text = json.dumps(snap, sort_keys=True)
        if force or text != self.sent:
            self.sent = text
            self.be.event("flow", screen=snap)

    def short(self, g):
        return self.fd.short_title(g).upper() if g else ""

    def gid(self, g):
        return "%s:%s" % (g["_system"]["key"], g["Name"]) if g else None

    def snapshot(self):
        """A tela aberta em JSON (None: nenhuma). Cada uma traz o kind, os
        campos dela e, para um tema que so quer mostrar o texto, title, lines,
        buttons e progress (0..1, ou None)."""
        o, ov = self.overlay, self.ov
        if not o:
            return None
        s = {"kind": o, "boot": bool(self.boot), "title": "", "lines": [], "buttons": [], "progress": None}
        if o == "lobby":
            lob = self.link.lobby()
            g = self.link_game
            if not lob or not g:
                return None
            left = lob["left"]
            can_start = lob["role"] == "host" and not lob["fixed"] and lob["ready"] and left is None
            state = ("STARTING %d" % -(-left // 1) if left else "STARTING") if left is not None else \
                ("CLOSED" if lob["closed"] else "WAITING")
            members = [{"number": m.get("number"), "name": m.get("name") or "", "take": m.get("take", 1),
                        "first": m.get("first", m.get("number"))} for m in lob["members"]]
            s.update(game=self.gid(g), title=self.short(g), net=bool(lob["profile"].get("netplay")),
                     role=lob["role"], members=members, number=lob["number"], min=lob["min"], max=lob["max"],
                     fixed=lob["fixed"], ready=lob["ready"], started=bool(lob["plan"]), closed=lob["closed"],
                     slots=lob["slots"], capacity=lob["capacity"], take=lob["take"], first=lob["first"],
                     left=left, state=state, can_start=can_start,
                     lines=["%d/%d CABINETS" % (len(members), lob["max"]), state],
                     buttons=(["b1:START"] if can_start else []) + ["b2:LEAVE"])
        elif o == "transfer":
            done, total, name = ov.get("progress", (0, 0, ""))
            g = self.link_game
            s.update(game=self.gid(g), title=self.short(g), done=done, total=total, file=os.path.basename(name or ""),
                     host=self.felink.clean_name(ov.get("party", {}).get("host")) or "",
                     lines=["COPYING THE GAME FROM THE OTHER CABINET"], buttons=["b2:CANCEL"],
                     progress=(min(1.0, done / total) if total else 0.0))
        elif o == "unpack":
            done, total, name = ov.get("progress", (0, 0, ""))
            g = ov.get("game")
            s.update(what=ov.get("kind", "unpack"), game=self.gid(g), title=ov.get("title", "EXTRACTING"),
                     name=self.short(g), done=done, total=total, file=os.path.basename(str(name or "")),
                     lines=[self.short(g)] if g else [], buttons=["b2:CANCEL"],
                     progress=(min(1.0, done / total) if total else 0.0))
        elif o == "mediaload":
            s.update(device=ov["dev"]["key"], oscr=bool(ov.get("oscr")), where=ov.get("where", ""),
                     step=ov.get("step", ""), title="READING", lines=[ov.get("where", ""), ov.get("step", "")],
                     buttons=["b2:CANCEL"])
        elif o == "mediacard":
            labels = [t[1] for t in self.mediatiles()]
            if ov.get("oscr"):
                labels[2] = "DUMP TO FOLDER"
            sel = ov.get("sel", 0) % 3
            s.update(device=ov["dev"]["key"], oscr=bool(ov.get("oscr")), title=ov.get("title", ""),
                     sub=ov.get("sub", ""), console=ov["info"].get("console"), emulator=ov.get("emu", ""),
                     icon=ov.get("icon"), dest=ov.get("dest", ""), sel=sel, tiles=labels,
                     lines=[ov.get("sub", ""), ov.get("emu", "") if sel != 2 else ov.get("dest", "")],
                     buttons=["b1:" + labels[sel], "b2:BACK"])
        elif o == "medialist":
            rows = [{"label": r.get("label", ""), "icon": r.get("icon"), "tag": r.get("tag", ""),
                     "current": bool(r.get("current")), "more": bool(r.get("more"))} for r in ov.get("rows", [])]
            s.update(head=ov.get("head", ""), title=ov.get("title", ""), note=ov.get("note", ""), rows=rows,
                     sel=ov.get("sel", 0), lines=[r["label"] for r in rows], buttons=["b1:CHOOSE", "b2:BACK"])
        elif o == "mediacarts":
            carts = [{"title": c.get("title") or "", "system": c.get("system"),
                      "console": self.fm.CONSOLES.get(c.get("console"), {}).get("name", "")} for c in ov["carts"]]
            s.update(device=ov["dev"]["key"], carts=carts, sel=ov.get("sel", 0), title="WHICH CARTRIDGE?",
                     lines=[c["title"] for c in carts], buttons=["b1:CHOOSE", "b2:BACK"])
        elif o == "mediarip":
            done, total, step = ov.get("progress", (0, 100, ""))
            s.update(head=ov.get("head", ""), title=ov.get("title", ""), dest=ov.get("dest", ""), step=step,
                     done=done, total=total, play=bool(ov.get("play")), oscr=bool(ov.get("oscr")),
                     lines=[ov.get("head", ""), ov.get("dest", ""), step], buttons=["b2:CANCEL"],
                     progress=(min(1.0, done / total) if total else 0.0))
        elif o == "medianone":
            s.update(device=self.boot, msg=ov.get("msg", ""), sub=ov.get("sub", ""), bad=bool(ov.get("bad")),
                     cart=bool(ov.get("cart")), inserted=ov.get("inserted") is not None, title=ov.get("msg", ""),
                     lines=[ov.get("sub", "")], buttons=(["b1:INSERTED"] if ov.get("cart") else []) + ["b2:GAME LIST"])
        elif o == "storage":
            offer = ov["offer"]
            stage = ov["stage"]
            disk = "%s - %s - %s" % (offer["label"], offer["fs"], self.fst.human(offer["total"]))
            batocera = self.fst.kind_of(offer) == "batocera"
            if stage == "ask":
                title = "BATOCERA FILESYSTEM" if batocera else "NEW DISK"
                lines = [disk, "USE ITS ROMS, BIOS, SAVES AND ART?" if batocera else
                         "USE IT FOR THE ROMS, BIOS, ART, SAVES AND DOWNLOADS OF FliperOS?",
                         "NOTHING IS COPIED OR DELETED" if batocera else
                         "NOTHING IS DELETED: THE FOLDERS YOU HAVE NOW STAY IN YOUR HOME AS OLD-ROMS, OLD-BIOS..."]
                buttons = ["YES", "NO"]
            elif stage == "work":
                title, lines, buttons = "SETTING UP", [disk, "PLEASE WAIT"], []
            elif stage == "done":
                ok, out = ov["result"]
                title = ("BATOCERA IN USE" if batocera else "DISK IN USE") if ok else "COULD NOT USE IT"
                lines = [disk, "TO CHANGE IT: " + self.fst.WHERE_FULL] if ok else \
                    [disk, (out[0] if out else "DETAILS IN THE SETUP LOG"), "TRY AGAIN IN " + self.fst.WHERE_FULL]
                buttons = ["OK"]
            else:
                title = "ALL RIGHT"
                lines = [disk, "THE DISK STAYS AS IT IS. TO USE IT LATER:", " ".join(self.fst.WHERE)]
                buttons = ["OK"]
            s.update(stage=stage, sel=ov.get("sel", 0), disk=disk, batocera=batocera, title=title, lines=lines,
                     buttons=buttons, ok=bool(ov.get("result") and ov["result"][0]) if stage == "done" else None)
        elif o == "confirm":
            # (os campos do storage: um tema que desenha a pergunta do disco desenha esta)
            s.update(stage="ask", sel=ov["sel"], title=ov["title"], lines=ov["lines"], buttons=["YES", "NO"])
            s.update(ov.get("extra") or {})
        elif o == "netcheck":
            # O aviso da rede (gui/fenet.py): conferindo, ou falhou com TRY AGAIN / BACK.
            st = ov["p"].state()
            if st["checking"]:
                s.update(checking=True, what=st["what"], title="CONNECTING", lines=[st["what"]], buttons=["b2:BACK"])
            else:
                s.update(checking=False, what=st["what"], net=st["kind"], sel=st["sel"], title=st["title"],
                         text=st["lines"], hint=st["hint"], choices=st["choices"], lines=st["lines"] + st["hint"],
                         buttons=["b1:" + st["choices"][st["sel"]], "b2:BACK"])
        else:
            return None
        return s

    @staticmethod
    def mediatiles():
        import feview
        return feview.MEDIA_TILES


def borrow(fefront):
    for name in BORROW:
        setattr(Flow, name, getattr(fefront.Frontend, name))
    Flow.party_order = staticmethod(fefront.Frontend.party_order)
