# EP 01: a instalacao, do pendrive ao disco (a cena s1_install, gravada em
# Docker: o boot pelo pendrive nao passa pelo go2rtc do gabinete).
#
# Todo texto em dois idiomas e (EN, PT): o ingles vem primeiro, em cima e maior.
#
# META: o que vale para o episodio todo.
#   title, tagline: (EN, PT); thumb: (texto grande em ingles, linha EN, linha PT)
#   thumb_at: o segundo do corpo do quadro da thumbnail
#   short: (inicio, fim) do corpo que vira o Short (ate 56 s)
#   music: um arquivo de fliperos-setup/gui/sounds/music
#   description: (EN, PT); tags: sem o #
# BODY: os trechos, em ordem. clip: em .shots/video/clips; start/end: o corte
#   no clip; kind: "crt" (cena do Setup, 320x240, com os sons do menu) ou
#   "tube" (gravacao do gabinete, com o som dela); chapter: (EN, PT);
#   subs: (inicio, fim, EN, PT), o tempo contado do comeco do trecho.

META = {
    "slug": "instalacao",
    "title": ("Installation", "Instalação"),
    "tagline": ("From the USB stick to the disk, right on the CRT", "Do pendrive ao disco, direto no CRT"),
    "thumb": ("INSTALLATION", "From USB stick to disk, on the CRT", "Do pendrive ao disco, no CRT"),
    "thumb_at": 24.0,
    "short": (0.0, 41.0),
    "music": "BurtySounds - Retrowave.mp3",
    "description": (
        "How to install FliperOS to an HD or SSD, with the picture already at 15 kHz on the CRT. Write the ISO "
        "byte for byte (balenaEtcher, or Rufus in DD mode), turn Secure Boot off and boot from the USB stick: the "
        "15 kHz entry is the default. Pick the monitor type and the drive, and the installer shows each step on a "
        "progress bar.\n\nGuide / Guia: https://github.com/juniorterin/fliperOS/wiki/Install",
        "Como instalar o FliperOS num HD ou SSD, com a imagem já saindo em 15 kHz no CRT. Grave a ISO byte a byte "
        "(balenaEtcher, ou o Rufus no modo DD), desligue o Secure Boot e dê boot pelo pendrive: a entrada 15 kHz "
        "é a padrão. Escolha o tipo de monitor e o disco, e a instalação mostra cada etapa numa barra de progresso."),
    "tags": ["install", "instalação", "arcade", "retrogaming", "linux"],
}

BODY = [
    {"clip": "s1_install.mkv", "chapter": ("Install", "Instalação"), "subs": [
        (0.3, 4.1, "The FliperOS ISO boots straight to 15 kHz, right on the CRT.",
         "O pendrive com a ISO do FliperOS já liga em 15 kHz, direto no CRT."),
        (4.1, 8.4, "Install to HD/SSD: no LCD monitor needed to install.",
         "Install to HD/SSD: nem precisa de monitor LCD para instalar."),
        (8.4, 11.2, "First, the kind of monitor connected to the computer.",
         "Primeiro, o tipo de monitor ligado ao computador."),
        (11.2, 16.9, "Pick the drive: model, size and bus of each one.",
         "Escolha o disco: modelo, tamanho e tipo de cada um."),
        (17.0, 35.8, "The installation shows each step and a real progress bar.",
         "A instalação mostra cada etapa e uma barra de progresso de verdade."),
        (35.9, 40.3, "Done: remove the USB stick and reboot.", "Pronto: tira o pendrive e reinicia."),
    ]},
]
