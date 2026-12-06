# EP 22: o entrelacado e o filtro de flicker, gravado no tubo do gabinete
# (tube/ferec.sh + tube/ep22-a.txt): Setup > Video Setup > Interlaced hacks (a
# tabela, so para cima e para baixo: as setas dos lados gravam na hora), o
# filtro marcado no Flycast so para abrir o nivel, o Preview on the screen em
# 640x480 entrelacado com Light, Off, Light, Medium e Strong, e Esc nos dois:
# nada foi gravado. O clipe fica em 640x480 (o preview tem linhas de um pixel,
# que somem em 320x240). Os campos estao explicados em 01_instalacao.py; os
# cortes sao as marcas do roteiro +0,6 s. O texto sai de
# docs/wiki/Picture-filters.md.

META = {
    "slug": "entrelacado",
    "title": ("480i without the flicker", "480i sem tremer"),
    "tagline": ("640x240 or interlaced, per program, and a flicker filter for every emulator",
                "640x240 ou entrelaçado, por programa, e um filtro de flicker para todo emulador"),
    "thumb": ("480i", "No more flicker", "Sem tremer"),
    "thumb_at": 46.0,
    "short": (19.0, 67.0),
    "music": "Of Far Different Nature - 1 Minute DnB.mp3",
    "description": (
        "A 15 kHz tube shows 240 lines progressive, or 480 lines interlaced, and many games are taller than 240 "
        "lines: PlayStation 2, Dreamcast, GameCube, Model 3, some arcade boards. Setup > Video Setup > Interlaced "
        "hacks is a table with one row per program and three ways to show them: 640x240 (progressive, half the "
        "lines, no flicker), interlaced with the flicker filter, or interlaced pure (sharpest, with the flicker). "
        "Changes save at once and count from the next game. In an interlaced mode a line one pixel tall exists in "
        "only one of the two fields, so it blinks 30 times a second; the filter blends each line with its "
        "neighbour before the frame goes out, so every detail is in both fields. Light keeps more detail, Medium "
        "averages two lines like RePlayOS, Strong takes a third from each of three lines. It works below the "
        "emulators, in any interlaced mode (480i, 448i, 576i, Model 3's 496 lines): OpenGL and Vulkan games, Wine "
        "games, the frontends, the Setup and the desktop. Preview on the screen opens a test screen at 640x480i "
        "made to flicker, and the arrows change the level while you look at the tube.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Picture-filters",
        "Um tubo de 15 kHz mostra 240 linhas progressivas, ou 480 entrelaçadas, e muitos jogos têm mais de 240 "
        "linhas: PlayStation 2, Dreamcast, GameCube, Model 3, algumas placas de arcade. Setup > Video Setup > "
        "Interlaced hacks é uma tabela com uma linha por programa e três jeitos de mostrar: 640x240 (progressivo, "
        "metade das linhas, sem tremer), entrelaçado com o filtro de flicker, ou entrelaçado puro (o mais nítido, "
        "tremendo). Grava na hora e vale a partir do próximo jogo. No entrelaçado, uma linha de um pixel só existe "
        "num dos dois campos, então pisca 30 vezes por segundo; o filtro mistura cada linha com a vizinha antes "
        "de o quadro sair, e todo detalhe fica nos dois campos. Light guarda mais detalhe, Medium faz a média de "
        "duas linhas como o RePlayOS, Strong pega um terço de cada uma de três linhas. Ele fica por baixo dos "
        "emuladores, em qualquer modo entrelaçado (480i, 448i, 576i, as 496 linhas do Model 3): jogos OpenGL e "
        "Vulkan, jogos do Wine, os frontends, o Setup e o desktop. Preview on the screen abre uma tela de teste "
        "em 640x480i feita para tremer, e as setas trocam o nível enquanto você olha o tubo."),
    "tags": ["480i", "interlaced", "deflicker", "crt", "15khz", "ps2", "dreamcast"],
}

BODY = [
    {"clip": "ep22_tube_a.mkv", "start": 1.0, "end": 20.64, "kind": "tube",
     "chapter": ("Interlaced hacks", "Interlaced hacks"), "subs": [
        (0.3, 4.6, "Games taller than 240 lines: one row per program.",
         "Jogos com mais de 240 linhas: uma linha por programa."),
        (4.8, 9.6, "640x240: progressive, half the lines, no flicker.",
         "640x240: progressivo, metade das linhas, sem tremer."),
        (9.8, 14.6, "Interlaced with the filter, or pure: sharpest, flickering.",
         "Entrelaçado com o filtro, ou puro: o mais nítido, tremendo."),
        (14.8, 19.4, "It saves at once and counts from the next game.",
         "Grava na hora e vale a partir do próximo jogo."),
    ]},
    {"clip": "ep22_tube_a.mkv", "start": 20.64, "end": 33.03, "kind": "tube",
     "chapter": ("The flicker filter", "O filtro de flicker"), "subs": [
        (0.3, 5.9, "A one-pixel line lives in one field and blinks at 30 Hz.",
         "Uma linha de um pixel vive num campo só e pisca a 30 Hz."),
        (6.1, 12.2, "The filter blends each line with its neighbour.",
         "O filtro mistura cada linha com a vizinha."),
    ]},
    {"clip": "ep22_tube_a.mkv", "start": 33.03, "end": 61.51, "kind": "tube",
     "chapter": ("Preview on the tube", "Preview no tubo"), "subs": [
        (0.3, 7.8, "Preview: a 640x480i screen made to flicker.",
         "Preview: uma tela em 640x480i feita para tremer."),
        (8.0, 12.0, "Light: a little of each neighbour.",
         "Light: um pouco de cada vizinha."),
        (12.2, 16.5, "Off: sharpest, and the thin lines flicker.",
         "Off: o mais nítido, e as linhas finas tremem."),
        (16.7, 23.7, "Medium: two lines averaged, like RePlayOS.",
         "Medium: a média de duas linhas, como o RePlayOS."),
        (23.9, 28.3, "Strong: a third of each of three lines.",
         "Strong: um terço de cada uma de três linhas."),
    ]},
    {"clip": "ep22_tube_a.mkv", "start": 61.51, "end": 68.17, "kind": "tube",
     "chapter": ("Every emulator", "Todo emulador"), "subs": [
        (0.3, 6.4, "Below the emulators: OpenGL, Vulkan, Wine, the desktop.",
         "Por baixo dos emuladores: OpenGL, Vulkan, Wine, o desktop."),
    ]},
]
