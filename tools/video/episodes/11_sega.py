# EP 11: tres placas de arcade da Sega rodando no tubo do gabinete (tube/
# ferec.sh + tube/ep11-a/b/c.txt): Daytona USA 2 no Model 3 (Keisho), Marvel
# vs. Capcom 2 no Naomi (Flycast) e Planet Harriers no Hikaru (Odin), cada um
# aberto pelo menu do jogo e fechado pelo Quit do menu OSD. Os boots longos
# ficam de fora (cortes). Os campos estao explicados em 01_instalacao.py; os
# cortes sao as marcas do roteiro +0,6 s.

META = {
    "slug": "sega",
    "title": ("Sega arcade boards", "Placas Sega de arcade"),
    "tagline": ("Model 3, Naomi and Hikaru on a 15 kHz tube",
                "Model 3, Naomi e Hikaru num tubo de 15 kHz"),
    "thumb": ("SEGA 3D", "Model 3, Naomi, Hikaru", "No tubo de 15 kHz"),
    "thumb_at": 15.0,
    "short": (3.1, 58.0),
    "music": "Kaazoom - Looking For A Way Back.mp3",
    "description": (
        "Three Sega arcade boards running on a real 15 kHz arcade monitor, each opened from the FliperOS frontend "
        "and closed with Quit in the on-screen menu: Daytona USA 2: Battle on the Edge on Model 3 (Keisho), "
        "Marvel vs. Capcom 2 on Naomi (Flycast) and Planet Harriers on Hikaru (Odin). Each emulator comes in the "
        "image or downloads itself when its first game opens, and each game opens at the board's own resolution "
        "and refresh rate, so the picture on the tube is what the original cabinet showed. The long board boots "
        "are cut from the video.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Sega-Model-2-and-3 · "
        "https://github.com/juniorterin/fliperOS/wiki/Flycast · "
        "https://github.com/juniorterin/fliperOS/wiki/More-emulators",
        "Três placas de arcade da Sega rodando num monitor de arcade de 15 kHz de verdade, cada uma aberta pelo "
        "frontend do FliperOS e fechada com o Quit do menu na tela: Daytona USA 2: Battle on the Edge no Model 3 "
        "(Keisho), Marvel vs. Capcom 2 no Naomi (Flycast) e Planet Harriers no Hikaru (Odin). Cada emulador vem na "
        "imagem ou se baixa sozinho quando o primeiro jogo abre, e cada jogo abre na resolução e na frequência da "
        "própria placa, então o tubo mostra o que o gabinete original mostrava. Os boots longos das placas foram "
        "cortados do vídeo."),
    "tags": ["sega", "model3", "naomi", "hikaru", "arcade", "crt", "retrogaming"],
}

BODY = [
    {"clip": "ep11_tube_a.mkv", "start": 0.8, "end": 3.9, "kind": "tube",
     "chapter": ("Model 3", "Model 3"), "subs": [
        (0.2, 3.0, "Sega Model 3: Daytona USA 2. Play.",
         "Sega Model 3: Daytona USA 2. Jogar."),
    ]},
    {"clip": "ep11_tube_a.mkv", "start": 32.2, "end": 55.0, "kind": "tube", "subs": [
        (0.3, 6.0, "Keisho, at the board's 57.5 Hz. (The 30 s boot is cut.)",
         "Keisho, nos 57,5 Hz da placa. (O boot de 30 s foi cortado.)"),
        (13.0, 22.5, "The attract mode, on a real 15 kHz arcade monitor.",
         "O modo de demonstração, num monitor de arcade de 15 kHz de verdade."),
    ]},
    {"clip": "ep11_tube_a.mkv", "start": 68.3, "end": 74.0, "kind": "tube", "subs": [
        (0.2, 3.0, "Pause: the FliperOS menu. Quit...",
         "Pause: o menu do FliperOS. Quit..."),
        (3.2, 5.6, "...and back to the list.",
         "...e de volta à lista."),
    ]},
    {"clip": "ep11_tube_b.mkv", "start": 0.8, "end": 6.3, "kind": "tube",
     "chapter": ("Naomi", "Naomi"), "subs": [
        (0.2, 5.3, "Sega Naomi: Marvel vs. Capcom 2, in Flycast.",
         "Sega Naomi: Marvel vs. Capcom 2, no Flycast."),
    ]},
    {"clip": "ep11_tube_b.mkv", "start": 15.5, "end": 18.5, "kind": "tube", "subs": [
        (0.2, 2.9, "The Naomi BIOS boots...",
         "O BIOS do Naomi inicia..."),
    ]},
    {"clip": "ep11_tube_b.mkv", "start": 41.0, "end": 60.8, "kind": "tube", "subs": [
        (0.3, 6.0, "...and the game: interlaced 480 lines on the tube.",
         "...e o jogo: 480 linhas entrelaçadas no tubo."),
        (12.0, 19.5, "With the game's own sound.",
         "Com o som do próprio jogo."),
    ]},
    {"clip": "ep11_tube_b.mkv", "start": 61.0, "end": 66.5, "kind": "tube", "subs": [
        (0.2, 5.3, "Quit, from the same menu, in any emulator.",
         "Quit, do mesmo menu, em qualquer emulador."),
    ]},
    {"clip": "ep11_tube_c.mkv", "start": 0.8, "end": 6.3, "kind": "tube",
     "chapter": ("Hikaru", "Hikaru"), "subs": [
        (0.2, 5.3, "Sega Hikaru: Planet Harriers, in Odin.",
         "Sega Hikaru: Planet Harriers, no Odin."),
    ]},
    {"clip": "ep11_tube_c.mkv", "start": 27.0, "end": 40.0, "kind": "tube", "subs": [
        (0.3, 6.5, "Odin downloads itself the first time a Hikaru game opens.",
         "O Odin se baixa sozinho na primeira vez que um jogo do Hikaru abre."),
        (6.8, 12.7, "Planet Harriers: Sega, 2000.",
         "Planet Harriers: Sega, 2000."),
    ]},
    {"clip": "ep11_tube_c.mkv", "start": 52.0, "end": 71.0, "kind": "tube", "subs": [
        (0.3, 8.0, "Each game at the resolution and refresh of its board.",
         "Cada jogo na resolução e na frequência da sua placa."),
        (14.2, 18.7, "Quit, and the Hikaru list is back.",
         "Quit, e a lista do Hikaru volta."),
    ]},
]
