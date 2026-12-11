#!/usr/bin/env python3
# Tab > Frontend options > Frontend controls num tema em HTML (gui/fliperos-ui):
# as funcoes de cada comando do painel, do joypad e do teclado, os atalhos do
# jogo (EXIT GAME, EMULATOR MENU, OSD MENU, com a escolha dos botoes segurados
# ou da tecla), o guia e o formato dele, e o RESET/SAVE. Na primeira vez que o
# frontend abre, essa tela vem antes do guia (controls_seen).
#
# Como o gui/uiflow.py: a logica e a do frontend classico (gui/fliperos-frontend),
# os metodos dele usados como estao (BORROW), sobre o mesmo estado (overlay e
# ov). O backend manda para act() as teclas enquanto a tela esta aberta (a
# proxima tecla ou comando apertado e o novo: so ele ve o teclado e o painel
# assim) e o tema desenha o estado (o evento "controls": V.draw_controls e
# V.draw_capture de /sdk/pixel).

import json
import time

BORROW = ("controls_act", "controls_wait", "bind_control", "osd_shortcut", "shortcut", "set_shortcut",
          "capture_done", "capture_tick", "sync_guide")
# O som de cada tecla, como o sfx_for do classico.
SOUND_OF = {"up": "move", "down": "move", "left": "move", "right": "move", "b1": "enter", "b2": "back"}


class Controls:
    def __init__(self, backend, fefront):
        import feinput
        import fepads
        import feview
        self.be = backend
        self.fe = fefront
        self.fi = feinput
        self.fp = fepads
        self.view = feview
        self.pg = backend.pg
        self.overlay, self.ov = None, {}
        self.sent = None
        cfg = backend.cfg
        pads = [k for k, _, _ in fepads.PADS]
        self.guide_manual = {
            "kind": "joypad" if cfg.get("guide") == "joypad" else "arcade",
            "panel": cfg.get("panel_layout") if cfg.get("panel_layout") in feview.PANEL_COUNT else "6",
            "joypad": cfg.get("joypad_layout") if cfg.get("joypad_layout") in pads else pads[0]}
        self.guide_mode = cfg.get("guide_mode") if cfg.get("guide_mode") in ("auto", "arcade", "joypad") else "auto"
        self.guide_stamp = False
        self.keytable = fefront.evdev_keys(self.pg)
        self.controls_seen = cfg.get("controls_seen") is True
        try:
            conf = backend.fedata.web.conf_values()
        except Exception:
            conf = {}
        self.osd_key, self.osd_combo = self.osd_shortcut(conf)

    # ── O que os metodos do Frontend esperam ──
    @property
    def input(self):
        return self.be.input

    @property
    def commercial(self):
        return self.be.launcher.commercial

    # Os atalhos do jogo ficam no Launcher (o play do classico os le de la).
    def _launcher_attr(name):
        return property(lambda self: getattr(self.be.launcher, name),
                        lambda self, value: setattr(self.be.launcher, name, value))
    exit_key, exit_combo = _launcher_attr("exit_key"), _launcher_attr("exit_combo")
    menu_key, menu_combo = _launcher_attr("menu_key"), _launcher_attr("menu_combo")
    del _launcher_attr

    def say(self, text, seconds=1.6):
        self.be.notice(text, seconds)

    def remember(self):
        """So o que e desta tela no frontend.json (o resto fica como esta)."""
        cfg = self.fe.load_config()
        cfg.update({"exit_key": self.exit_key, "exit_combo": self.exit_combo,
                    "menu_key": self.menu_key, "menu_combo": self.menu_combo, "shortcuts": 1,
                    "controls": self.input.binds, "panel_layout": self.guide_manual["panel"],
                    "guide": self.guide_manual["kind"], "joypad_layout": self.guide_manual["joypad"],
                    "guide_mode": self.guide_mode, "controls_seen": self.controls_seen})
        self.fe.save_config(cfg)
        self.be.cfg = cfg

    # ── Abrir, as teclas e sair ──
    def active(self):
        return self.overlay in ("controls", "exitkey", "exitpad")

    def open(self):
        if not self.active():
            self.sync_guide(True)
            self.overlay, self.ov = "controls", {"sel": self.fe.CONTROLS_FIRST, "col": 0, "wait": None}
        self.push(force=True)
        return self.snapshot()

    def act(self, a):
        o, ov = self.overlay, self.ov
        if a in SOUND_OF and o == "controls" and not ov.get("wait") and self.be.sfx:
            self.be.sfx.play(SOUND_OF[a])
        if o == "controls":
            self.controls_act(a)
        elif o == "exitkey":
            self.exitkey_act(a)
        # (exitpad: os botoes segurados juntos, capture_tick; os toques nao fazem nada)

    def exitkey_act(self, a):
        """A tecla de um atalho do jogo (o overlay_act "exitkey" do classico)."""
        fe = self.fe
        which = self.ov.get("which") or "exit"
        if a.startswith("key:"):
            key = self.keytable.get(int(a[4:]))
            other = next((w for w in fe.SHORTCUTS if w != which and self.shortcut(w)[1]
                          and key and self.shortcut(w)[1][1] == key[1]), None)
            if key is None:
                self.say("THIS KEY CANNOT BE USED", 2)
            elif key[0] in fe.panel_keys(self.input.rows):
                self.say("%s IS A PANEL CONTROL" % key[0], 2.4)
            elif other:
                self.say("%s ALREADY %s" % (key[0], fe.SHORTCUT_TEXT[other][1].replace(" ", "S ", 1)), 2.4)
            else:
                self.set_shortcut(which, key=list(key))
                self.say("%s KEY: %s" % (fe.SHORTCUT_TEXT[which][0], key[0]), 2)
            self.capture_done(2)
        elif a in ("b2", "esc"):
            self.capture_done(2)

    def controls_leave(self):
        """O SAVE ou o back: de volta ao Tab (o tema, no evento: leave
        "options"); na primeira vez, para o guia (leave "guide")."""
        if self.controls_seen:
            leave = "options"
        else:
            self.controls_seen = True
            leave = "guide"
            self.remember()
        self.overlay, self.ov = None, {}
        self.input.capture = self.input.capture_pad = False
        lost = [self.view.FUNCTION_NAMES[f] for f in ("b1", "b2") if not self.input.binds[f]["pad"]]
        if lost:
            self.say("/".join(lost) + ": NO PANEL BUTTON", 2.6)
        self.sent = None
        self.be.event("controls", screen=None, leave=leave)

    def tick(self, now):
        if not self.active():
            return
        self.capture_tick(now)
        self.push()

    # ── O estado para a pagina ──
    def snapshot(self):
        if not self.active():
            return None
        import uimm
        o, ov = self.overlay, self.ov
        mono = time.monotonic()
        out = {"sel": ov.get("sel"), "col": ov.get("col"), "wait": ov.get("wait"), "which": ov.get("which")}
        if o != "controls":
            # (o que o draw_capture mostra, ja contado: o tempo que falta e a barra)
            held = ov.get("held")
            out["held"] = "+".join(self.fi.combo_names(self.fi.combo_from(held))) if held else ""
            out["fill"] = round(min(1.0, (mono - ov.get("at", mono)) / self.fe.EXIT_HOLD), 2) if held else 0
            wait = max(0, self.fe.CAPTURE_WAIT - (mono - ov.get("since", mono)))
            out["left"] = -int(-wait // 1)
        return {"overlay": o, "ov": out, "view": uimm.controls_view(self)}

    def push(self, force=False):
        snap = self.snapshot()
        text = json.dumps(snap, sort_keys=True)
        if force or text != self.sent:
            self.sent = text
            self.be.event("controls", screen=snap)


def borrow(fefront):
    for name in BORROW:
        setattr(Controls, name, getattr(fefront.Frontend, name))
