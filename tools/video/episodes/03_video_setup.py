# EP 03: o Video Setup, gravado no tubo do gabinete (render.sh tube: o Setup
# aberto pelo painel e andado por um teclado virtual, com o som de verdade).
# A grade da Geometry e simulada (geometry_grid.py): no gabinete ela le as
# teclas do terminal e reabre a cada tecla. Os campos estao explicados em
# 01_instalacao.py.

META = {
    "slug": "video-setup",
    "title": ("Video Setup", "Video Setup"),
    "tagline": ("Monitor, resolution, geometry and colour, on the tube itself",
                "Monitor, resolução, geometria e cor, no próprio tubo"),
    "thumb": ("VIDEO SETUP", "Monitor, geometry and colour", "Monitor, geometria e cor"),
    "thumb_at": 31.0,
    "short": (17.0, 72.0),
    "music": "Musinova - Information Flow.mp3",
    "description": (
        "Setup > Video Setup sets up the picture of the cabinet, recorded here on a real CRT: the monitor type "
        "(a model, or its frequencies: 15, 25 or 31 kHz), how it stands, the boot resolution made for that monitor, "
        "and the geometry, with Switchres's test grid on the tube: the arrows move the picture, Page Up and Down make "
        "it wider, Enter saves it as the Custom monitor that every game and RetroArch use, ESC cancels. Then "
        "Reset Geometry, extra monitors, the screen switch, interlaced hacks and the colour calibration: test "
        "patterns, brightness, contrast, gamma, each gun and the colour of white.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Setup-Video",
        "Setup > Video Setup ajusta a imagem do gabinete, gravado aqui num CRT de verdade: o tipo de monitor (um "
        "modelo, ou as frequências dele: 15, 25 ou 31 kHz), a orientação, a resolução do boot feita para esse "
        "monitor e a geometria, com a grade de teste do Switchres no tubo: as setas movem a imagem, Page Up e Down "
        "mudam a largura, Enter salva como o monitor Custom que todo jogo e o RetroArch usam, ESC cancela. Depois, "
        "Reset Geometry, monitores extras, a troca de tela, o entrelaçado e a calibração de cor: padrões de teste, "
        "brilho, contraste, gama, cada canhão e a cor do branco."),
    "tags": ["videosetup", "geometry", "switchres", "crt", "15khz", "arcade"],
}

BODY = [
    {"clip": "ep03_tube_a.mkv", "start": 0.0, "end": 28.9, "kind": "tube",
     "chapter": ("Monitor and resolution", "Monitor e resolução"), "subs": [
        (0.2, 3.0, "Setup > Video Setup: the picture of the cabinet, on a real CRT.",
         "Setup > Video Setup: a imagem do gabinete, num CRT de verdade."),
        (3.2, 6.8, "The top sums up what is set: the monitor, the resolution and the geometry.",
         "No alto, o que está valendo: o monitor, a resolução e a geometria."),
        (7.0, 12.8, "Monitor Type: the model of your tube, or its frequencies (15, 25 or 31 kHz).",
         "Monitor Type: o modelo do seu tubo, ou as frequências dele (15, 25 ou 31 kHz)."),
        (13.0, 16.0, "Monitor Orientation: horizontal, or vertical for a rotated monitor.",
         "Monitor Orientation: horizontal, ou vertical para o monitor deitado."),
        (16.2, 22.0, "Resolution: the mode of the menus and the frontend, made for your monitor.",
         "Resolution: o modo dos menus e do frontend, feito para o seu monitor."),
        (22.2, 28.8, "Geometry opens Switchres's test grid on the tube, at the boot resolution.",
         "Geometry abre a grade de teste do Switchres no tubo, na resolução do boot."),
    ]},
    {"clip": "s3g_geometry.mkv", "chapter": ("Geometry", "Geometria"), "subs": [
        (0.1, 5.9, "The arrows move the picture; Page Up and Down make it wider or narrower.",
         "As setas movem a imagem; Page Up e Down a deixam mais larga ou mais estreita."),
        (6.1, 11.3, "Enter saves it as the Custom monitor: every game and RetroArch use it.",
         "Enter salva como o monitor Custom: todo jogo e o RetroArch usam."),
    ]},
    {"clip": "ep03_tube_a.mkv", "start": 54.9, "end": 58.6, "kind": "tube", "subs": [
        (0.1, 3.6, "ESC cancels, and nothing changes.", "ESC cancela, e nada muda."),
    ]},
    {"clip": "ep03_tube_b.mkv", "start": 5.7, "end": 12.9, "kind": "tube", "subs": [
        (0.2, 3.4, "Reset Geometry goes back to the monitor preset.",
         "Reset Geometry volta ao padrão do monitor."),
        (3.6, 7.1, "Also here: extra monitors, the screen switch and interlaced games.",
         "Também aqui: monitores extras, a troca de tela e os jogos entrelaçados."),
    ]},
    {"clip": "ep03_tube_b.mkv", "start": 15.7, "end": 46.9, "kind": "tube",
     "chapter": ("Colour calibration", "Calibração de cor"), "subs": [
        (0.2, 6.5, "Colour calibration: test patterns on the tube itself.",
         "Colour calibration: padrões de teste no próprio tubo."),
        (6.7, 13.0, "Colour bars, grey steps, black and white level, RGB ramps.",
         "Barras de cor, degraus de cinza, nível de preto e de branco, rampas RGB."),
        (13.2, 24.0, "Brightness, contrast, gamma: left and right change each one on the tube.",
         "Brilho, contraste, gama: esquerda e direita mudam cada um no tubo."),
        (24.2, 31.0, "Then each gun, saturation, hue and the colour of white.",
         "Depois cada canhão, a saturação, o matiz e a cor do branco."),
    ]},
    {"clip": "ep03_tube_b.mkv", "start": 48.9, "end": 55.5, "kind": "tube", "subs": [
        (0.2, 6.4, "Return saves and leaves; new video settings offer a reboot.",
         "Return salva e sai; ajuste de vídeo novo oferece reiniciar."),
    ]},
]
