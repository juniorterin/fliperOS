# EP 13: updates e versoes, gravado no tubo do gabinete (tube/ferec.sh +
# tube/ep13-a.txt): Setup > System > FliperOS version (a lista dos updates,
# so passando por cima do 130 e do 132) e o What's new. Nada e escolhido. Os
# campos estao explicados em 01_instalacao.py; os cortes sao as marcas do
# roteiro +0,6 s. O texto sai de docs/wiki/Updates-and-versions.md.

META = {
    "slug": "updates",
    "title": ("Updates and versions", "Updates e versões"),
    "tagline": ("New features over the network, and a way back",
                "Novidades pela rede, e um caminho de volta"),
    "thumb": ("UPDATES", "Go forward or back", "Avance ou volte"),
    "thumb_at": 12.0,
    "short": (1.5, 39.8),
    "music": "BurtySounds - Retrowave.mp3",
    "description": (
        "FliperOS gets new features and fixes without a new ISO: numbered updates, applied in order over the "
        "network. The cabinet looks for one by itself after the first screen opens; at the next boot it shows what "
        "changes and asks. Not now leaves it for when you power the cabinet off. Updates never touch your personal "
        "files (fliperos.conf, button maps, ROMs, saves, lists), and the files of this machine they replace are "
        "copied first. Setup > System > FliperOS version lists the updates: an earlier one undoes the ones after it, "
        "a newer one installs the ones up to it. What's new shows the changelog.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Updates-and-versions",
        "O FliperOS recebe novidades e correções sem uma ISO nova: updates numerados, aplicados em ordem pela rede. "
        "O gabinete procura sozinho depois que a primeira tela abre; no boot seguinte mostra o que muda e pergunta. "
        "O Not now deixa para quando você desligar o gabinete. Os updates nunca mexem nos seus arquivos (fliperos.conf, "
        "mapas de botões, ROMs, saves, listas), e os arquivos desta máquina que eles trocam são copiados antes. "
        "Setup > System > FliperOS version lista os updates: um anterior desfaz os que vieram depois, um mais novo "
        "instala os que faltam até ele. O What's new mostra o que mudou."),
    "tags": ["update", "changelog", "linux", "crt", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "ep13_tube_a.mkv", "start": 1.2, "end": 10.76, "kind": "tube",
     "chapter": ("FliperOS version", "Versão do FliperOS"), "subs": [
        (0.3, 4.2, "Setup > System > FliperOS version.",
         "Setup > System > FliperOS version."),
        (4.4, 9.4, "Every update, numbered. This cabinet is at 131.",
         "Todos os updates, numerados. Este gabinete está no 131."),
    ]},
    {"clip": "ep13_tube_a.mkv", "start": 10.76, "end": 20.68, "kind": "tube",
     "chapter": ("Back or forward", "Voltar ou avançar"), "subs": [
        (0.2, 3.5, "An earlier one undoes the updates after it.",
         "Um anterior desfaz os updates que vieram depois."),
        (3.7, 7.2, "A newer one installs the ones up to it.",
         "Um mais novo instala os que faltam até ele."),
        (7.4, 9.8, "Nothing picked here: Esc leaves.",
         "Nada escolhido aqui: Esc sai."),
    ]},
    {"clip": "ep13_tube_a.mkv", "start": 20.68, "end": 41.2, "kind": "tube",
     "chapter": ("What's new", "O que há de novo"), "subs": [
        (0.3, 5.5, "What's new: the changelog of the version in the cabinet.",
         "What's new: o que mudou na versão do gabinete."),
        (5.7, 11.4, "Updates come over the network and ask at the next boot.",
         "Os updates chegam pela rede e perguntam no próximo boot."),
        (11.6, 17.0, "Your ROMs, saves, maps and lists are never touched.",
         "Suas ROMs, saves, mapas e listas nunca são tocados."),
        (17.2, 20.4, "Back to the System menu.",
         "De volta ao menu System."),
    ]},
]
