# EP 09: o menu OSD sobre um jogo, gravado no tubo do gabinete (tube/ferec.sh
# + tube/ep09-a.txt: Warriors of Fate no GroovyMAME, a tecla Pause abre o
# menu). Nada e salvo: sair sem Save desfaz a geometria e a cor. Os campos
# estao explicados em 01_instalacao.py; os cortes sao as marcas do roteiro
# +0,6 s (o vkey comeca depois da gravacao).

META = {
    "slug": "osd",
    "title": ("The on-screen menu", "O menu na tela"),
    "tagline": ("Picture, geometry and colour over the running game",
                "Imagem, geometria e cor por cima do jogo rodando"),
    "thumb": ("OSD MENU", "Over the running game", "Por cima do jogo"),
    "thumb_at": 8.0,
    "short": (2.0, 57.5),
    "music": "Musinova - Information Flow.mp3",
    "description": (
        "The FliperOS on-screen menu opens over the running game (or the frontend) with Start + Down held for a "
        "second, the Pause key or Play/Pause on a remote, and the game keeps running underneath. A line under "
        "the title shows the resolution, the two frequencies and the FPS. Video configuration has the picture "
        "settings and the profile they are saved to: Default, This resolution, This emulator, This core or This "
        "game (the most specific wins when the game opens). Geometry is per resolution (size and position, live "
        "on the tube), Colour has the calibration settings live over the game, and leaving without Save puts "
        "everything back. Also: the emulator's own menu, Controller configuration, Media capture (thumbnail and "
        "a 30 s preview video for the frontend) and Quit.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/On-screen-menu",
        "O menu OSD do FliperOS abre por cima do jogo rodando (ou do frontend) segurando Start + Baixo por um "
        "segundo, com a tecla Pause ou o Play/Pause de um controle remoto, e o jogo continua por baixo. Uma linha "
        "abaixo do título mostra a resolução, as duas frequências e o FPS. Video configuration tem os ajustes de "
        "imagem e o perfil onde são salvos: Default, This resolution, This emulator, This core ou This game (o mais "
        "específico vale quando o jogo abre). A Geometry é por resolução (tamanho e posição, ao vivo no tubo), a "
        "Colour tem a calibração de cor ao vivo sobre o jogo, e sair sem Save desfaz tudo. Tem também o menu do "
        "próprio emulador, Controller configuration, Media capture (miniatura e vídeo de 30 s para o frontend) e "
        "Quit."),
    "tags": ["osd", "groovymame", "geometry", "crt", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "ep09_tube_a.mkv", "start": 0.0, "end": 11.26, "kind": "tube",
     "chapter": ("Opening it", "Abrindo"), "subs": [
        (0.3, 2.0, "A game running: Warriors of Fate, in GroovyMAME.",
         "Um jogo rodando: Warriors of Fate, no GroovyMAME."),
        (2.2, 6.4, "Pause, or Start + Down held: the FliperOS menu over the game.",
         "Pause, ou Start + Baixo segurados: o menu do FliperOS sobre o jogo."),
        (6.6, 11.0, "The game keeps running. Under the title: resolution, frequencies and FPS.",
         "O jogo continua. Embaixo do título: resolução, frequências e FPS."),
    ]},
    {"clip": "ep09_tube_a.mkv", "start": 11.26, "end": 24.95, "kind": "tube",
     "chapter": ("Profiles", "Perfis"), "subs": [
        (0.2, 4.0, "Video configuration: the picture settings.",
         "Video configuration: os ajustes de imagem."),
        (4.2, 9.5, "Saved to a profile: default, this resolution, this emulator, this game.",
         "Salvos num perfil: padrão, esta resolução, este emulador, este jogo."),
        (9.7, 13.5, "When the game opens, the most specific one wins.",
         "Quando o jogo abre, vale o mais específico."),
    ]},
    {"clip": "ep09_tube_a.mkv", "start": 24.95, "end": 40.31, "kind": "tube",
     "chapter": ("Geometry", "Geometria"), "subs": [
        (0.2, 4.0, "Geometry: each resolution has its own, here 384x224p.",
         "Geometria: cada resolução tem a sua, aqui 384x224p."),
        (4.2, 9.0, "The horizontal size, live on the tube.",
         "O tamanho horizontal, ao vivo no tubo."),
        (9.2, 15.2, "And the position. Save keeps it for that resolution.",
         "E a posição. Save guarda para aquela resolução."),
    ]},
    {"clip": "ep09_tube_a.mkv", "start": 40.31, "end": 58.68, "kind": "tube",
     "chapter": ("Colour", "Cor"), "subs": [
        (0.2, 5.0, "Colour: the calibration, live over the game.",
         "Colour: a calibração de cor, ao vivo sobre o jogo."),
        (5.2, 12.0, "Contrast, gamma, colour temperature, the gain of each gun.",
         "Contraste, gama, temperatura de cor, o ganho de cada canhão."),
        (12.2, 18.2, "Leaving without Save puts everything back.",
         "Sair sem Save desfaz tudo."),
    ]},
    {"clip": "ep09_tube_a.mkv", "start": 58.68, "end": 66.4, "kind": "tube",
     "chapter": ("Quit", "Sair"), "subs": [
        (0.2, 3.6, "Quit closes the game...",
         "Quit fecha o jogo..."),
        (3.8, 7.6, "...and the frontend is back.",
         "...e o frontend volta."),
    ]},
]
