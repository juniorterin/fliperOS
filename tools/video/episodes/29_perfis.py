# EP 29: os perfis do menu OSD, gravado no tubo do gabinete (tube/ferec.sh +
# tube/ep29-a.txt): o menu OSD por cima do frontend (Pause), Video
# configuration, o Save profile as passando por default, resolution, emulator
# e game, a pagina Colour com a gama (1,00 a 2,00 e de volta a 0,60) e a
# temperatura (6500 K a 4000 K), o cursor no Save sem apertar, e o Esc ate
# fechar: nada foi gravado (/etc/fliperos/osd-profiles.conf nem existe).
#
# A tabela de gama nao sai na captura: o clipe ep29_tube_a.mkv sai do
# tools/video/colorsim.py com as marcas de tube/ep29-a.marks (os valores que a
# tela mostrou, ver o comentario do arquivo):
#
#   python3 tools/video/colorsim.py .shots/video/clips/ep29_tube_a.src.mp4 \
#       tools/video/tube/ep29-a.marks .shots/video/clips/ep29_tube_a.mkv
#
# O clipe fica em 640x480 (o texto da OSD e miudo). Os campos estao
# explicados em 01_instalacao.py; os cortes sao as marcas +0,6 s. O texto sai
# de docs/wiki/On-screen-menu.md.

META = {
    "slug": "perfis",
    "title": ("OSD profiles", "Perfis do menu OSD"),
    "tagline": ("Picture settings for every game, one resolution, one emulator or one game",
                "Ajustes de imagem para todo jogo, uma resolução, um emulador ou um jogo"),
    "thumb": ("PROFILES", "On-screen menu", "Menu na tela"),
    "thumb_at": 36.0,
    "short": (7.0, 65.0),
    "music": "BoxCat Games - Mission.mp3",
    "description": (
        "The FliperOS on-screen menu (Pause, or Start + Down held) opens over the game or the frontend. Video "
        "configuration has the picture settings (interlaced filter, scanlines, geometry, colour) and the profile "
        "Save writes them to: Default (every game), This resolution (every game in this mode, like 640x480i), "
        "This emulator, This core (every game of a RetroArch core) or This game. When a game opens, the most "
        "specific profile wins: the game over the core, the core over the emulator, the emulator over the "
        "resolution, and that over the default; the menu opens on the most specific one that has settings. "
        "Delete profile erases one, and the game goes back to what the profiles below it say. Every change shows "
        "on the tube at once, and leaving without Save puts everything back. The recording is taken before the "
        "card's gamma table, so the gamma and temperature changes were redrawn on the footage with the same math "
        "the system uses.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/On-screen-menu",
        "O menu OSD do FliperOS (Pause, ou Start + Baixo segurado) abre por cima do jogo ou do frontend. Video "
        "configuration tem os ajustes de imagem (filtro de entrelaçado, scanlines, geometria, cor) e o perfil "
        "onde o Save grava: Default (todo jogo), This resolution (todo jogo neste modo, como 640x480i), This "
        "emulator, This core (todo jogo de um core do RetroArch) ou This game. Quando um jogo abre, o perfil mais "
        "específico vence: o do jogo sobre o do core, o do core sobre o do emulador, o do emulador sobre o da "
        "resolução, e esse sobre o padrão; o menu abre no mais específico que tem ajustes. Delete profile apaga "
        "um, e o jogo volta ao que dizem os perfis abaixo dele. Toda mudança aparece na hora no tubo, e sair sem "
        "Save desfaz tudo. A gravação é feita antes da tabela de gama da placa, então as mudanças de gama e "
        "temperatura foram redesenhadas na imagem com a mesma conta que o sistema usa."),
    "tags": ["osd", "profiles", "on-screen menu", "crt", "15khz", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "ep29_tube_a.mkv", "start": 1.0, "end": 16.9, "kind": "tube",
     "chapter": ("Save profile as", "Save profile as"), "subs": [
        (0.3, 3.4, "Pause: the FliperOS menu, here over the frontend.",
         "Pause: o menu do FliperOS, aqui por cima do frontend."),
        (3.6, 6.6, "Video configuration: the picture, and where it is saved.",
         "Video configuration: a imagem, e onde ela fica guardada."),
        (6.8, 15.6, "Default, this resolution, this emulator, this core, this game.",
         "Default, esta resolução, este emulador, este core, este jogo."),
    ]},
    {"clip": "ep29_tube_a.mkv", "start": 16.9, "end": 60.64, "kind": "tube",
     "chapter": ("Live on the tube", "Ao vivo no tubo"), "subs": [
        (0.3, 11.4, "Colour: the same calibration, over what is running.",
         "Colour: a mesma calibração, por cima do que está rodando."),
        (11.6, 20.4, "Gamma, live on the tube (the card's table, redrawn here).",
         "A gama, ao vivo no tubo (a tabela da placa, redesenhada aqui)."),
        (20.6, 30.6, "Saved in This game, it counts only for this game.",
         "Gravada em This game, vale só para este jogo."),
        (30.8, 43.4, "The most specific profile wins: game, core, emulator, resolution, default.",
         "O perfil mais específico vence: jogo, core, emulador, resolução, padrão."),
    ]},
    {"clip": "ep29_tube_a.mkv", "start": 60.64, "end": 69.4, "kind": "tube",
     "chapter": ("Save or leave", "Salvar ou sair"), "subs": [
        (0.3, 4.4, "Save writes it to the profile.", "O Save grava no perfil."),
        (4.6, 8.6, "Leaving without Save puts everything back.",
         "Sair sem o Save desfaz tudo."),
    ]},
]
