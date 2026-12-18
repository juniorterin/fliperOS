#!/usr/bin/env python3
"""O indice do catalogo das telas (docs/screens), feito por
tools/screens/render.sh: o README.md com os programas e as condicoes, e uma
pagina por programa (docs/screens/PROGRAMA.md) com cada estado em cada
condicao, lado a lado.

    python3 tools/screens/index.py docs/screens
"""
import json
import os
import sys

# (pasta, nome, largura da imagem na pagina): a mesma lista do render.sh.
CONDITIONS = (
    ("320x240", "Tubo (320x240)", 200),
    ("240x320", "Tubo em pe (240x320)", 150),
    ("426x240", "TV 720p / 4K (426x240)", 266),
    ("480x270", "TV 1080p (480x270)", 300),
    ("640x270", "Ultrawide 21:9 (640x270)", 400),
)
PROGRAMS = (
    ("frontend", "Frontend", "tools/screens/frontend-states.py",
     "A lista de jogos e tudo o que abre por cima dela (fliperos-setup/gui/fliperos-frontend, gui/feview.py)."),
    ("matchmaker", "Matchmaker", "tools/matchmaker/shots.py",
     "O jogo online (fliperos-setup/gui/fliperos-matchmaker, gui/mmview.py), com uma sessao online de "
     "mentira."),
    ("setup", "Setup: demonstracoes", "tools/gui-shots.sh",
     "Cada tipo de tela da interface grafica do Setup (fliperos-setup/gui/fliperos-gui, gui/demo.py)."),
    ("setup-real", "Setup: telas de verdade", "tools/screens/setup-screens.sh",
     "Cada funcao screen_* do fliperos-setup (e cada demo_* do tools/ui-demo.sh) no sistema falso do "
     "ui-demo.sh: as telas que ela mostra sozinha, sem apertar nada (NOME-2 e a segunda...)."),
)


def states(folder, prog):
    """[(nome, descricao, overlay)] de um programa: o states.json do gerador
    (a ordem dele), ou os PNGs de todas as condicoes."""
    for cond, _, _ in CONDITIONS:
        path = os.path.join(folder, prog, cond, "states.json")
        if os.path.isfile(path):
            with open(path) as f:
                return [(s["name"], s.get("desc", ""), s.get("overlay") or "") for s in json.load(f)]
    names = set()
    for cond, _, _ in CONDITIONS:
        d = os.path.join(folder, prog, cond)
        if os.path.isdir(d):
            names |= {n[:-4] for n in os.listdir(d) if n.endswith(".png")}
    out = []
    for n in sorted(names):
        desc = n.split("-", 1)[1].replace("-", " ") if prog == "setup" and "-" in n else ""
        out.append((n, desc, ""))
    return out


def page(folder, prog, title, tool, about):
    rows = states(folder, prog)
    conds = [c for c in CONDITIONS if os.path.isdir(os.path.join(folder, prog, c[0]))]
    out = ["# %s" % title, "", "%s Gerador: `%s`. [Todas as telas](README.md)." % (about, tool), "",
           "| Estado | %s |" % " | ".join(c[1] for c in conds), "|---|%s" % ("---|" * len(conds))]
    for name, desc, overlay in rows:
        label = "**%s**%s%s" % (name, ("<br>" + desc) if desc else "",
                                ("<br>`overlay %s`" % overlay) if overlay else "")
        cells = []
        for cond, _, width in conds:
            path = "%s/%s/%s.png" % (prog, cond, name)
            cells.append('<img src="%s" width="%d">' % (path, width)
                         if os.path.isfile(os.path.join(folder, path)) else "-")
        out.append("| %s | %s |" % (label, " | ".join(cells)))
    with open(os.path.join(folder, prog + ".md"), "w") as f:
        f.write("\n".join(out) + "\n")
    return len(rows)


def main():
    folder = sys.argv[1]
    out = ["# Catalogo das telas", "",
           "Cada tela do frontend, do Matchmaker e do Setup, desenhada pelos programas de verdade com dados "
           "de mentira, em cada condicao de tela. Gerado por `sh tools/screens/render.sh`: uma tela, um "
           "dialogo ou um componente novo entra no gerador do programa e o catalogo e refeito no mesmo "
           "commit (o teste `ScreenCatalogTests` confere).", "",
           "Condicoes: " + ", ".join(c[1] for c in CONDITIONS) + ". A tela logica de uma TV vem do "
           "theme.set_screen (pixel quadrado, escala inteira); o tubo fica sempre em 320x240.", ""]
    for prog, title, tool, about in PROGRAMS:
        n = page(folder, prog, title, tool, about)
        out.append("- [%s](%s.md): %d estados" % (title, prog, n))
    with open(os.path.join(folder, "README.md"), "w") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
