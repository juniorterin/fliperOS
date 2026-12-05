# EP 02: o primeiro boot do disco instalado (a cena s2b_firstboot, as telas de
# screens/first-boot.sh: Wi-Fi, updates, controles e a tela ao vivo, ate o
# menu do FliperOS). Os campos estao explicados em 01_instalacao.py.

META = {
    "slug": "primeiro-boot",
    "title": ("First boot", "Primeiro boot"),
    "tagline": ("Wi-Fi, updates and controls in one short wizard", "Wi-Fi, updates e controles num assistente curto"),
    "thumb": ("FIRST BOOT", "Wi-Fi, updates and controls", "Wi-Fi, updates e controles"),
    "thumb_at": 31.0,
    "short": (0.0, 43.7),
    "music": "Kaazoom - Looking For A Way Back.mp3",
    "description": (
        "The first boot of a FliperOS installed to disk. There is nothing to choose about what opens at power on: "
        "it is the FliperOS frontend. A short wizard gets the cabinet ready: the Wi-Fi when the network cable "
        "brings no internet (the password is typed with the controller), the updates published after the ISO, "
        "the Button mapping that every emulator and the frontend use, and the web panel's live screen. Then comes "
        "the FliperOS menu: Start frontend, Matchmaker, Setup, desktop, shell and power.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Installed-system",
        "O primeiro boot de um FliperOS instalado no disco. Não há o que escolher sobre o que abre ao ligar: é o "
        "frontend do FliperOS. Um assistente curto deixa o gabinete pronto: o Wi-Fi quando o cabo de rede não traz "
        "internet (a senha é digitada no controle), os updates publicados depois da ISO, o Button mapping que todo "
        "emulador e o frontend usam, e a tela ao vivo do painel web. Depois vem o menu do FliperOS: Start frontend, "
        "Matchmaker, Setup, desktop, shell e desligar."),
    "tags": ["firstboot", "primeiroboot", "arcade", "retrogaming", "linux"],
}

BODY = [
    {"clip": "s2b_firstboot.mkv", "chapter": ("First boot", "Primeiro boot"), "subs": [
        (0.3, 3.4, "The first boot of the installed disk: the splash, then a short wizard.",
         "O primeiro boot do disco instalado: o splash e um assistente curto."),
        (3.6, 11.9, "No internet on the cable? It offers the Wi-Fi, with the password typed on the controller.",
         "Sem internet no cabo? Ele oferece o Wi-Fi, com a senha digitada no controle."),
        (12.1, 20.8, "The updates published after the ISO go in right away.",
         "Os updates publicados depois da ISO entram na hora."),
        (21.0, 28.8, "Then the controls: each controller, and whether it is an arcade panel or a joypad.",
         "Depois os controles: cada um, e se é painel de arcade ou joypad."),
        (29.0, 34.6, "Press each control when asked: every emulator and the frontend use this map.",
         "Aperte cada comando quando pedir: todo emulador e o frontend usam esse mapa."),
        (34.8, 38.1, "The web panel's live screen is installed too.",
         "A tela ao vivo do painel web também já é instalada."),
        (38.3, 43.5, "Done: the FliperOS menu. Start frontend opens the game list.",
         "Pronto: o menu do FliperOS. Start frontend abre a lista de jogos."),
    ]},
]
