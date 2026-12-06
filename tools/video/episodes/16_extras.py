# EP 16: Setup > Games > Extras, gravado no tubo do gabinete (tube/ferec.sh +
# tube/ep16-a.txt): os programas que nao vem na imagem (Wine, PortProton,
# Steam, Heroic, Pixelcade, ZeDMD, DOFLinx, saidas de jogo, LEDs, Live
# screen). So olhando: nada e instalado. Os campos estao explicados em
# 01_instalacao.py; os cortes sao as marcas do roteiro +0,6 s.

META = {
    "slug": "extras",
    "title": ("Extras", "Extras"),
    "tagline": ("PC games, marquees, gun outputs and LEDs",
                "Jogos de PC, marquees, saídas de pistola e LEDs"),
    "thumb": ("EXTRAS", "PC games and more", "Jogos de PC e mais"),
    "thumb_at": 18.0,
    "short": (1.0, 45.0),
    "music": "BoxCat Games - Tricks.mp3",
    "description": (
        "Setup > Games > Extras has the programs that don't come with FliperOS, to keep the download small; "
        "installing one needs the network. Wine and Wine Staging run Windows programs (Fightcade 2's emulators, PC "
        "games); PortProton brings Wine and Proton builds made for games, and runs the Windows custom games; Steam "
        "and Heroic (GOG, Epic, Amazon) for PC games. Pixelcade (LED/LCD marquee), ZeDMD (the open-source LED "
        "DMD) and DOFLinx (Pixelcade in-game effects) for the marquee; Hook of the Reaper and QMameHook for game "
        "outputs (light guns, boards); LEDSpicer for button LEDs (Ultimarc, LED-Wiz...); and Live screen, the "
        "cabinet's screen in the web panel (go2rtc and ffmpeg).\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Custom-games",
        "Setup > Games > Extras tem os programas que não vêm com o FliperOS, para o download ficar pequeno; "
        "instalar um precisa da rede. Wine e Wine Staging rodam programas do Windows (os emuladores do Fightcade "
        "2, jogos de PC); o PortProton traz versões do Wine e do Proton feitas para jogos, e roda os jogos "
        "personalizados do Windows; Steam e Heroic (GOG, Epic, Amazon) para jogos de PC. Pixelcade (marquee de "
        "LED/LCD), ZeDMD (o DMD de LED aberto) e DOFLinx (os efeitos do Pixelcade no jogo) para o marquee; Hook of "
        "the Reaper e QMameHook para as saídas dos jogos (pistolas, placas); LEDSpicer para os LEDs dos botões "
        "(Ultimarc, LED-Wiz...); e o Live screen, a tela do gabinete no painel web (go2rtc e ffmpeg)."),
    "tags": ["wine", "steam", "pixelcade", "zedmd", "lightgun", "arcade"],
}

BODY = [
    {"clip": "ep16_tube_a.mkv", "start": 3.0, "end": 9.54, "kind": "tube",
     "chapter": ("Extras", "Extras"), "subs": [
        (0.3, 5.8, "Setup > Games > Extras: what doesn't come in the image.",
         "Setup > Games > Extras: o que não vem na imagem."),
    ]},
    {"clip": "ep16_tube_a.mkv", "start": 9.54, "end": 24.94, "kind": "tube",
     "chapter": ("PC games", "Jogos de PC"), "subs": [
        (0.3, 4.8, "Wine and Wine Staging: Windows programs and games.",
         "Wine e Wine Staging: programas e jogos do Windows."),
        (5.0, 9.6, "PortProton: Wine and Proton made for games.",
         "PortProton: Wine e Proton feitos para jogos."),
        (9.8, 15.0, "Steam, and Heroic for GOG, Epic and Amazon.",
         "Steam, e Heroic para GOG, Epic e Amazon."),
    ]},
    {"clip": "ep16_tube_a.mkv", "start": 24.94, "end": 34.18, "kind": "tube",
     "chapter": ("Marquee", "Marquee"), "subs": [
        (0.3, 4.4, "Pixelcade and ZeDMD: the marquee and the DMD.",
         "Pixelcade e ZeDMD: o marquee e o DMD."),
        (4.6, 8.8, "DOFLinx: Pixelcade effects during the game.",
         "DOFLinx: os efeitos do Pixelcade durante o jogo."),
    ]},
    {"clip": "ep16_tube_a.mkv", "start": 34.18, "end": 49.1, "kind": "tube",
     "chapter": ("Outputs and LEDs", "Saídas e LEDs"), "subs": [
        (0.3, 5.6, "Hook of the Reaper and QMameHook: gun and board outputs.",
         "Hook of the Reaper e QMameHook: saídas de pistola e placas."),
        (5.8, 9.0, "LEDSpicer: the LEDs of the buttons.",
         "LEDSpicer: os LEDs dos botões."),
        (9.2, 12.2, "Live screen: the tube in the web panel.",
         "Live screen: o tubo no painel web."),
        (12.4, 14.6, "Nothing installed here: Esc goes back.",
         "Nada instalado aqui: Esc volta."),
    ]},
]
