#!/usr/bin/env python3
"""Todos os estados do frontend do FliperOS (fliperos-setup/gui/fliperos-frontend)
para o catalogo das telas (docs/screens, tools/screens/render.sh): o programa de
verdade, com a biblioteca de mentira do Matchmaker (tools/matchmaker/shots.py),
cada tela aberta pelo metodo que a abre no frontend. Um PNG por estado, no
tamanho da tela logica (FLIPEROS_GUI_SCREEN: crt = 320x240, 480x270...), e o
states.json com o nome, o overlay e a descricao de cada um.

    python3 tools/screens/frontend-states.py OUT_DIR

Um estado novo (um modo, um overlay, uma janela) entra em STATES; o teste
(tests/test_build.py, ScreenCatalogTests) confere que cada overlay que o
feview.draw_top desenha tem o seu aqui.
"""
import argparse
import importlib.machinery
import importlib.util
import json
import os
import sys
import time
import traceback

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GUI = os.path.join(ROOT, "fliperos-setup", "gui")
sys.path.insert(0, os.path.join(ROOT, "tools", "matchmaker"))
import shots  # noqa: E402  (a biblioteca de mentira e a pasta pessoal dos prints)


def load_frontend():
    shots.load_program()                       # (a tela logica antes do feview, o pygame, o fedata)
    path = os.path.join(GUI, "fliperos-frontend")
    loader = importlib.machinery.SourceFileLoader("fliperos_frontend", path)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[loader.name] = mod
    loader.exec_module(mod)
    return mod


def make(mod):
    class CatalogFrontend(mod.Frontend):
        def make_library(self):
            # A arte dos jogos (tools/screens/cabinet-art.sh), quando o render.sh a tem.
            return shots.fake_library(os.environ.get("SCREENS_ART") or None)

    fe = CatalogFrontend(argparse.Namespace(shot="catalog", keys="", media=False))
    fe.overlay, fe.ov = None, {}
    return fe


def game_row(fe, name):
    """Leva o cursor ao jogo `name` da lista (o primeiro se nao achar)."""
    for i, r in enumerate(fe.rows):
        g = r[2] if len(r) > 2 and isinstance(r[2], dict) else None
        if g and g.get("Name") == name:
            fe.cursor = i
            return g
    return fe.game()


def with_game(fe):
    game_row(fe, "sf2ce")
    return fe.game()


# ── Os estados: (nome, overlay desenhado ou None, descricao, montagem) ──

def st_list(fe):
    fe.mode = "list"


def st_full(fe):
    fe.mode = "full"


def st_grid(fe):
    fe.mode = "flow"


def st_ribbon(fe):
    fe.act("left")                             # a tira dos sistemas abre andando


def st_letter(fe):
    fe.letter = ("S", time.monotonic() + 5)


def st_guide(fe):
    fe.overlay, fe.ov = "guide", {}


def st_popup(fe):
    with_game(fe)
    fe.act("b1")


def st_clones(fe):
    # Como no gabinete: a janela e da tela cheia e da grade, e so de um jogo com
    # outras versoes (um com o MAIN SET so abre direto).
    fe.mode = "full"
    fe.rebuild()
    for i, (g, _level, clones) in enumerate(fe.rows):
        if isinstance(g, dict) and isinstance(clones, list) and clones:
            fe.cursor = i
            fe.act("b1")
            return
    raise RuntimeError("no game with clones in the library")


def st_more(fe):
    with_game(fe)
    fe.open_more()


def st_cheevos(fe):
    g = with_game(fe)
    fe.overlay, fe.ov = "cheevos", {"game": g, "loading": False, "rows": [], "t0": time.monotonic(),
                                    "sel": 0, "top": 0}


def filters(state=None, keys="", mode="list"):
    """O filtro (botao 5) ja com um estado em uso e com os botoes de keys. Na
    lista ele fica ao lado dela; na tela cheia e na grade e a dialog grande."""
    def setup(fe):
        fe.mode = mode
        fe.rebuild()
        with_game(fe)
        if state:
            fe.set_filter_state(fe.ff.clean(state))
            fe.rebuild()
        fe.open_filters()
        for key in keys.split():
            fe.filter_act(key)
    return setup


def st_similar(fe):
    """Tab > Similar games: os parecidos na lista, com o aviso no alto."""
    fe.cursor = next(i for i, r in enumerate(fe.rows) if r[0] and r[0]["Name"] == "sfiii3nr1")
    fe.show_similar()


FILTER_ON = {"q": "street", "crit": {"year": "1990s"}}


def st_options(fe):
    with_game(fe)
    fe.act("tab")


def st_hidden(fe):
    fe.overlay, fe.ov = "hidden", {"sel": 0, "rows": fe.lib.hidden_games()}


def st_controls(fe):
    fe.overlay, fe.ov = "controls", {"sel": fe_mod.CONTROLS_FIRST, "col": 0, "wait": None}


def st_sounds(fe):
    fe.overlay, fe.ov = "sounds", {"sel": 0}


def st_sndpick(fe):
    fe.overlay, fe.ov = "sounds", {"sel": 0}
    fe.sndpick_open(fe.view.SOUND_ROWS[0][0])


def st_classify(fe):
    fe.open_classify(with_game(fe))


def st_rename(fe):
    g = with_game(fe)
    fe.overlay, fe.ov = "rename", {"value": g.get("Title") or g["Name"], "key": (1, 0)}


def st_exit(fe):
    fe.overlay, fe.ov = "exit", {"sel": 1}


def st_radarask(fe):
    fe.overlay, fe.ov = "radarask", {"sel": 0}


def st_onlinepick(fe):
    g = with_game(fe)
    fe.overlay, fe.ov = "onlinepick", {"sel": 0, "gid": "mame:" + g["Name"], "n": 0}


def st_netcheck(fe):
    fe.net_prompt("THE MATCHMAKER", kind="internet")


def st_delete(fe):
    g = with_game(fe)
    fe.overlay, fe.ov = "delete", {"sel": 1, "game": g, "files": ["/home/fliperos/roms/mame/%s.zip" % g["Name"]]}


def st_emuask(fe):
    g = with_game(fe)
    fe.emulator_ask(g, ["x"], "flycast")


def st_gamefail(fe):
    import fefail
    g = with_game(fe)
    fail = {"log": "groovymame", "line": "Required files are missing", "what": fefail.GENERAL[0],
            "try": list(fefail.GENERAL[1])}
    fe.open_gamefail(fefail.spec(fail, g.get("Title") or g["Name"], logs="/nonexistent"))


def storage_offer(kind):
    return {"dev": "sdb1", "label": "GAMES", "total": 512 * 2 ** 30, "fs": "exfat", "kind": kind,
            "consoles": "12", "mount": "/media/fliperos/GAMES"}


def st_storage(fe):
    fe.overlay, fe.ov = "storage", {"stage": "ask", "sel": 1, "since": time.monotonic(),
                                    "offer": storage_offer("fliperos")}


def st_storage_batocera(fe):
    fe.overlay, fe.ov = "storage", {"stage": "ask", "sel": 1, "since": time.monotonic(),
                                    "offer": storage_offer("batocera")}


def st_exitkey(fe):
    fe.overlay, fe.ov = "exitkey", {"since": time.monotonic(), "which": "exit"}


def st_exitpad(fe):
    fe.overlay, fe.ov = "exitpad", {"since": time.monotonic(), "held": None, "which": "exit"}


def st_unpack(fe):
    g = with_game(fe)
    fe.overlay, fe.ov = "unpack", {"game": g, "title": "EXTRACTING", "progress": (40, 100, "game.bin")}


def st_medianone(fe):
    fe.overlay, fe.ov = "medianone", {"since": time.monotonic(), "inserted": None, "msg": "NO DISC",
                                      "bad": False, "sub": "PUT A DISC IN THE DRIVE"}


DRIVES = [{"key": "sr0", "kind": "cd", "name": "DRIVE 1", "state": "disc", "label": "DISC"},
          {"key": "sr1", "kind": "cd", "name": "DRIVE 2", "state": "empty", "label": "EMPTY"}]


def media(fe, overlay, ov):
    """Um estado da midia fisica (os dados como os de tests/test_build.py, test_media_screens_draw)."""
    fe.devices, fe.strip = DRIVES, 1
    fe.overlay, fe.ov = overlay, ov


def st_mediastrip(fe):
    fe.devices, fe.strip = DRIVES, 1
    fe.act("left")


def st_mediaload(fe):
    media(fe, "mediaload", {"where": "DRIVE 1 - ASUS (sr0)"})


def st_mediacard(fe):
    media(fe, "mediacard", {"title": "RIDGE RACER TYPE 4", "sub": "SONY PLAYSTATION", "sel": 0,
                            "icon": "retroarch", "emu": "RETROARCH - BEETLE PSX", "dest": "ROMS/PS1",
                            "head": "DRIVE 1", "rows": []})


def st_medialist(fe):
    media(fe, "medialist", {"head": "RETROARCH CORE", "title": "RIDGE RACER TYPE 4", "sel": 1,
                            "note": "ONLY CORES THAT READ A REAL DISC", "carts": [],
                            "rows": [{"label": "CORE %d" % i, "icon": "retroarch", "tag": "DOWNLOAD"} for i in range(5)]})


def st_mediarip(fe):
    media(fe, "mediarip", {"title": "RIDGE RACER TYPE 4", "progress": (40, 100, "READING 240 OF 600 MB"),
                           "dest": "ROMS/PS1/RIDGE RACER TYPE 4.CHD"})


def st_mediacarts(fe):
    media(fe, "mediacarts", {"sel": 1, "title": "OSCR", "carts": [
        {"system": "SNES", "console": "snes", "title": "SUPER MARIO WORLD"},
        {"system": "MEGA DRIVE", "console": "megadrive", "title": "SONIC THE HEDGEHOG"}]})


class FakeLink:
    """O link da rede local (felink.Link) numa festa de dois gabinetes."""

    def __init__(self, role, left=None):
        self.role, self.left = role, left

    def lobby(self, now=None):
        members = [{"name": "BIGBLUE", "number": 1, "take": 1, "first": 1},
                   {"name": "REDCAB", "number": 2, "take": 1, "first": 2}]
        return {"role": self.role, "profile": {"netplay": False, "min": 2, "max": 2, "fixed": False, "players": 2},
                "game": "mame:sf2ce", "members": members, "number": 1, "min": 2, "max": 2, "fixed": False,
                "ready": True, "plan": None, "closed": False, "slots": 2, "capacity": 2, "take": 1, "first": 1,
                "left": self.left}

    def __getattr__(self, name):
        return lambda *a, **k: None


def st_lobby(fe):
    fe.link_game = with_game(fe)
    fe.link = FakeLink("host")
    fe.overlay, fe.ov = "lobby", {}


def st_transfer(fe):
    fe.link_game = with_game(fe)
    fe.link = FakeLink("guest")
    fe.overlay, fe.ov = "transfer", {"progress": (3, 8, "sf2ce.zip"), "party": None, "result": None, "take": 1}


def st_music(fe):
    fe.music_shown = ("Musinova - Information Flow", time.monotonic() - 2)


def commercial(mode):
    """O modo comercial (Tab > Commercial mode): as fichas no canto."""
    def setup(fe):
        fe.mode = mode
        fe.commercial = True
    return setup


def st_empty(fe):
    """Uma lista sem jogo nenhum (um filtro que nao acha nada)."""
    fe.rows = []
    fe.cursor = fe.top = 0


STATES = [
    ("list", None, "Lista: os nomes a esquerda, a imagem 4:3 e as informacoes a direita", st_list),
    ("full", None, "Tela cheia: o video do jogo e a roda de logotipos", st_full),
    ("grid", None, "Grade: as miniaturas dos jogos", st_grid),
    ("ribbon", None, "A tira dos sistemas (esquerda/direita na lista)", st_ribbon),
    ("letter", None, "O modo letra (segurar cima/baixo 3 s)", st_letter),
    ("guide", "guide", "O guia dos controles (ao abrir)", st_guide),
    ("popup", "popup", "O menu do jogo (botao 1)", st_popup),
    ("clones", "clones", "As versoes do jogo (tela cheia e grade)", st_clones),
    ("more", "more", "A pagina + do jogo", st_more),
    ("cheevos", "cheevos", "A lista das conquistas do RetroAchievements", st_cheevos),
    ("filter", "filter", "O filtro (botao 5) ao lado da lista: a busca e os criterios", filters()),
    ("filter-on", "filter", "O filtro com a busca e um criterio em uso: as etiquetas no alto", filters(FILTER_ON, "down down")),
    ("filter-label", "filter", "O filtro: o cursor numa etiqueta (o 1 tira)", filters(FILTER_ON, "up")),
    ("filter-values", "filter", "O filtro: os valores de um criterio, com quantos jogos cada um tem",
     filters(FILTER_ON, "down down b1 down")),
    ("filter-typing", "filter", "O filtro: digitando a busca", filters({"q": "str"}, "b1 right")),
    ("filter-none", "filter", "O filtro sem nenhum jogo", filters({"q": "zzzz"})),
    ("filter-dialog", "filter", "O filtro na tela cheia e na grade: criterios, valores e os jogos que sobram",
     filters(FILTER_ON, "down down", "full")),
    ("filter-dialog-typing", "filter", "A dialog do filtro: digitando a busca", filters({"q": "str"}, "b1 right", "flow")),
    ("filter-dialog-none", "filter", "A dialog do filtro sem nenhum jogo", filters({"q": "zzzz"}, "", "full")),
    ("similar", None, "Tab > Similar games: os jogos parecidos com um", st_similar),
    ("options", "options", "O Tab: opcoes do jogo e do frontend", st_options),
    ("hidden", "hidden", "Tab > Hidden games", st_hidden),
    ("controls", "controls", "Tab > Frontend controls", st_controls),
    ("exitkey", "exitkey", "Frontend controls: apertar a tecla de sair", st_exitkey),
    ("exitpad", "exitpad", "Frontend controls: segurar o botao de sair", st_exitpad),
    ("sounds", "sounds", "Tab > Frontend sounds", st_sounds),
    ("sndpick", "sndpick", "Frontend sounds: escolher o arquivo", st_sndpick),
    ("classify", "classify", "Tab > Classify (categoria, jogadores...)", st_classify),
    ("rename", "rename", "Tab > Rename (o teclado na tela)", st_rename),
    ("delete", "delete", "Tab > Delete: a confirmacao", st_delete),
    ("exit", "exit", "Sair do frontend (voltar ao menu do FliperOS)", st_exit),
    ("radarask", "radarask", "Ligar o SONAR? (depois do guia)", st_radarask),
    ("onlinepick", "onlinepick", "O jogo no Matchmaker: duelo ou partida", st_onlinepick),
    ("netcheck", "netcheck", "Sem rede: TRY AGAIN / BACK", st_netcheck),
    ("emuask", "emuask", "Instalar o emulador que falta?", st_emuask),
    ("unpack", "unpack", "A barra de extracao / download do core", st_unpack),
    ("gamefail", "gamefail", "O jogo nao abriu: o que tentar e o QR do log", st_gamefail),
    ("storage", "storage", "Disco novo: usar as pastas dele?", st_storage),
    ("storage-batocera", "storage", "Disco novo com um Batocera filesystem", st_storage_batocera),
    ("medianone", "medianone", "Boot pela midia sem disco", st_medianone),
    ("mediastrip", None, "A fileira dos drives (midia fisica) abaixo da tira", st_mediastrip),
    ("mediaload", "mediaload", "Lendo o disco do drive", st_mediaload),
    ("mediacard", "mediacard", "O cartao do disco: jogar, copiar, emulador", st_mediacard),
    ("medialist", "medialist", "A lista de escolha do disco (o core)", st_medialist),
    ("mediarip", "mediarip", "Copiando o disco para o cartao", st_mediarip),
    ("mediacarts", "mediacarts", "Os cartuchos do OSCR", st_mediacarts),
    ("lobby", "lobby", "A sala de espera do link entre gabinetes", st_lobby),
    ("transfer", "transfer", "Copiando os arquivos do jogo do anfitriao", st_transfer),
    ("music", None, "A barra NOW PLAYING da musica", st_music),
    ("list-commercial", None, "Modo comercial: a lista com as fichas", commercial("list")),
    ("full-commercial", None, "Modo comercial: a tela cheia com as fichas", commercial("full")),
    ("grid-commercial", None, "Modo comercial: a grade com as fichas", commercial("flow")),
    ("empty", None, "Uma lista sem jogos", st_empty),
]

fe_mod = None


def main():
    global fe_mod
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    import tempfile
    home = tempfile.mkdtemp()
    os.environ["HOME"] = os.environ["FLIPEROS_HOME"] = home      # (o frontend.json e o resto vao para la)
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    fe_mod = load_frontend()
    shots.seen_controls(shots.load_program())
    import pygame
    done = []
    for name, overlay, desc, setup in STATES:
        fe = make(fe_mod)
        entry = {"name": name, "overlay": overlay, "desc": desc}
        try:
            setup(fe)
            fe.draw(time.monotonic() + 3)
            pygame.image.save(fe.back, os.path.join(out, name + ".png"))
            print(name)
        except Exception as e:  # o estado que nao montou fica no states.json com o erro
            entry["error"] = "%s: %s" % (type(e).__name__, e)
            print("FAIL %s: %s" % (name, entry["error"]))
            traceback.print_exc()
        done.append(entry)
    with open(os.path.join(out, "states.json"), "w") as f:
        json.dump(done, f, indent=1)
    return 1 if any("error" in e for e in done) else 0


if __name__ == "__main__":
    sys.exit(main())
