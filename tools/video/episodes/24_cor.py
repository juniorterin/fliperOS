# EP 24: a calibracao de cor, gravada no tubo do gabinete (tube/ferec.sh +
# tube/ep24-a.txt): o calibrador do Setup > Video Setup > Colour calibration
# (aberto pelo painel web), os padroes de teste, brilho, contraste e gama na
# escada de cinza, temperatura e ganho do vermelho no ColorChecker, saturacao
# e matiz; cada um volta ao padrao e o Esc cancela (nada foi gravado).
#
# A captura (kmsgrab) pega o quadro antes da tabela de gama da placa, entao o
# brilho, o contraste, a gama, a temperatura e o ganho nao aparecem nela: o
# clipe ep24_tube_a.mkv sai do tools/video/colorsim.py, que refaz a conta do
# fliperos-color em cada quadro com os valores das marcas da tomada
# (tube/ep24-a.marks, a saida do vkey.py; conferidos com o numero na barra do
# calibrador e com o "fliperos-color lut" do gabinete):
#
#   python3 tools/video/colorsim.py .shots/video/clips/ep24_tube_a.src.mp4 \
#       tools/video/tube/ep24-a.marks .shots/video/clips/ep24_tube_a.mkv
#
# Saturacao e matiz (color_ctm=sw: a camada em software) ja saem na captura.
# O clipe fica em 640x480, como o do EP22. Os campos estao explicados em
# 01_instalacao.py; os cortes sao as marcas do roteiro +0,6 s. O texto sai de
# docs/wiki/Picture-filters.md.

META = {
    "slug": "cor",
    "title": ("Colour calibration", "Calibração de cor"),
    "tagline": ("Brightness, gamma, each gun and the colour of white, live on the tube",
                "Brilho, gama, cada canhão e a cor do branco, ao vivo no tubo"),
    "thumb": ("9300 K", "Colour calibration", "Calibração de cor"),
    "thumb_at": 65.0,
    "short": (58.5, 112.5),
    "music": "BoxCat Games - Rolling.mp3",
    "description": (
        "Setup > Video Setup > Colour calibration sets the colour of the picture on the tube: brightness, "
        "contrast, gamma, colour temperature (6500 K neutral, 9300 K the bluish white of many arcade monitors), "
        "and the gain, black level and gamma of each gun, red, green and blue, all in the card's gamma table; "
        "saturation and hue in the card's colour matrix, or by software when the card has none; and the RGB range "
        "on cards that have it. Calibrate on the screen opens test patterns on the tube: colour bars, grey steps, "
        "black level and white level, RGB ramps and the 24 ColorChecker patches. Up and down pick a setting, left "
        "and right change it on the tube at once, Enter keeps it and Esc puts back the previous one. A change counts "
        "everywhere, even with a game open (the on-screen menu has the same settings). The recording is taken "
        "before the card's gamma table, so in this video the brightness, contrast, gamma, temperature and gain "
        "changes were redrawn on the footage with the same math the system uses.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Picture-filters",
        "Setup > Video Setup > Colour calibration acerta a cor da imagem no tubo: brilho, contraste, gama, "
        "temperatura de cor (6500 K neutro, 9300 K o branco azulado de muito monitor de fliperama), e o ganho, o "
        "nível de preto e a gama de cada canhão, vermelho, verde e azul, tudo na tabela de gama da placa; "
        "saturação e matiz na matriz de cor da placa, ou em software quando a placa não tem; e a faixa RGB nas "
        "placas que têm. Calibrate on the screen abre padrões de teste no tubo: barras de cor, escada de cinza, "
        "nível de preto e de branco, rampas RGB e as 24 cores do ColorChecker. Para cima e para baixo escolhem o "
        "ajuste, os lados mudam na hora no tubo, o Enter guarda e o Esc volta ao de antes. A mudança vale em "
        "tudo, até com um jogo aberto (o menu da tela tem os mesmos ajustes). A gravação é feita antes da tabela "
        "de gama da placa, então neste vídeo as mudanças de brilho, contraste, gama, temperatura e ganho foram "
        "redesenhadas na imagem com a mesma conta que o sistema usa."),
    "tags": ["colour calibration", "crt", "gamma", "9300k", "15khz", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "ep24_tube_a.mkv", "start": 1.0, "end": 19.53, "kind": "tube",
     "chapter": ("Test patterns", "Padrões de teste"), "subs": [
        (0.3, 4.6, "Setup > Video Setup > Colour calibration.",
         "Setup > Video Setup > Colour calibration."),
        (4.8, 10.9, "Test patterns: grey steps, black level, white level...",
         "Padrões de teste: escada de cinza, nível de preto, de branco..."),
        (11.1, 18.3, "RGB ramps and the 24 ColorChecker patches.",
         "Rampas RGB e as 24 cores do ColorChecker."),
    ]},
    {"clip": "ep24_tube_a.mkv", "start": 19.53, "end": 54.08, "kind": "tube",
     "chapter": ("Brightness, contrast, gamma", "Brilho, contraste, gama"), "subs": [
        (0.3, 5.4, "The card applies these after the recording: redrawn with its math.",
         "A placa aplica estes depois da gravação: redesenhados com a conta dela."),
        (5.6, 11.4, "Brightness: the whole picture up or down.",
         "Brilho: a imagem inteira para cima ou para baixo."),
        (11.8, 24.4, "Contrast: spread or squeezed around the middle grey.",
         "Contraste: abre ou aperta em volta do cinza do meio."),
        (24.8, 34.2, "Gamma: only the middle greys. Black and white stay.",
         "Gama: só os cinzas do meio. O preto e o branco ficam."),
    ]},
    {"clip": "ep24_tube_a.mkv", "start": 54.08, "end": 87.81, "kind": "tube",
     "chapter": ("The colour of white", "A cor do branco"), "subs": [
        (0.3, 4.4, "On the ColorChecker colours.", "Nas cores do ColorChecker."),
        (4.8, 12.6, "9300 K: the bluish white of many arcade monitors.",
         "9300 K: o branco azulado de muito monitor de fliperama."),
        (12.8, 21.2, "5500 K, warm. 6500 K is neutral.",
         "5500 K, quente. 6500 K é o neutro."),
        (21.6, 33.4, "Each gun: gain, black level and gamma.",
         "Cada canhão: ganho, nível de preto e gama."),
    ]},
    {"clip": "ep24_tube_a.mkv", "start": 87.81, "end": 120.4, "kind": "tube",
     "chapter": ("Saturation and hue", "Saturação e matiz"), "subs": [
        (0.3, 9.6, "Saturation: 0 is black and white.",
         "Saturação: 0 é preto e branco."),
        (9.8, 19.4, "Every change is on the tube at once, even in a game.",
         "Toda mudança aparece na hora no tubo, até num jogo."),
        (19.8, 28.6, "Hue turns every colour around the wheel.",
         "O matiz gira todas as cores na roda."),
        (28.8, 32.5, "Enter keeps it; Esc puts it all back.",
         "Enter guarda; Esc volta tudo."),
    ]},
]
