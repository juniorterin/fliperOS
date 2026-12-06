# EP 25: a midia fisica no frontend (drives de CD/DVD e o OSCR). O gabinete
# .241 nao tem drive nem OSCR, entao o clipe e o frontend de verdade com os
# aparelhos de mentira do tools/video/fe_media.py (as funcoes de gui/femedia.py
# trocadas: os drives, o disco do Castlevania e do Sonic CD, os cartuchos), em
# tempo virtual: render.sh media-clips grava as cenas em clips/media-*.mkv e o
# ep25_media.mkv e a juncao delas nesta ordem (concat do ffmpeg):
#   disc 0, onecore 16.23, rip 25.77, oscr 38.60, setup 52.73, boot-disc 62.03,
#   boot-cart 71.13, fim 79.73.
# Os campos estao explicados em 01_instalacao.py. O texto sai de
# docs/wiki/Physical-media.md.

META = {
    "slug": "midia",
    "title": ("Discs and cartridges", "Discos e cartuchos"),
    "tagline": ("Play from a CD drive or the cartridge reader, or copy the game to its folder",
                "Jogue do drive de CD ou do leitor de cartucho, ou copie o jogo para a pasta"),
    "thumb": ("DISC + CART", "Discs and cartridges", "Discos e cartuchos"),
    "thumb_at": 4.0,
    "short": (0.0, 52.7),
    "music": "Chance de la Soul - The Tuna.mp3",
    "description": (
        "Play your own discs and cartridges. With a CD or DVD drive (USB too) or the Open Source Cartridge Reader "
        "(OSCR) connected, the FliperOS frontend shows a PHYSICAL MEDIA row under the system strip. Button 1 on a "
        "drive reads the disc and finds the console from the disc itself: PlayStation, PlayStation 2, Saturn, Sega "
        "CD, PC Engine CD, PC-FX, 3DO and Neo Geo CD. The disc's card has PLAY (straight from the drive), EMULATOR "
        "(the standalone ones or a RetroArch core that reads a disc, kept per console) and RIP TO FOLDER (a CD "
        "becomes one .chd, a DVD an .iso, in the emulator's folder). The OSCR looks at each slot; PLAY reads the "
        "cartridge into a temporary copy and opens it, RIP TO FOLDER saves the ROM and the save. Setup > Games > "
        "Frontend > Boot from media makes the cabinet start on a drive or the reader, like a console. This video "
        "runs the real frontend with simulated drives and reader (the cabinet we record on has neither).\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Physical-media",
        "Jogue os seus discos e cartuchos. Com um drive de CD ou DVD (USB também) ou o Open Source Cartridge "
        "Reader (OSCR) ligado, o frontend do FliperOS mostra uma fileira PHYSICAL MEDIA embaixo da faixa de "
        "sistemas. O botão 1 num drive lê o disco e descobre o console pelo próprio disco: PlayStation, "
        "PlayStation 2, Saturn, Sega CD, PC Engine CD, PC-FX, 3DO e Neo Geo CD. O cartão do disco tem PLAY "
        "(direto do drive), EMULATOR (os emuladores próprios ou um core do RetroArch que lê disco, guardado por "
        "console) e RIP TO FOLDER (um CD vira um .chd, um DVD um .iso, na pasta do emulador). O OSCR olha cada "
        "slot; o PLAY lê o cartucho numa cópia temporária e abre, o RIP TO FOLDER grava a ROM e o save. Setup > "
        "Games > Frontend > Boot from media faz o gabinete ligar num drive ou no leitor, como um console. Este "
        "vídeo roda o frontend de verdade com drives e leitor simulados (o gabinete em que gravamos não tem)."),
    "tags": ["physical media", "cd", "oscr", "cartridge", "playstation", "crt", "retrogaming"],
}

BODY = [
    {"clip": "ep25_media.mkv", "start": 0.0, "end": 25.77,
     "chapter": ("Discs", "Discos"), "subs": [
        (0.3, 4.2, "A drive or the OSCR: a PHYSICAL MEDIA row under the systems.",
         "Um drive ou o OSCR: uma fileira PHYSICAL MEDIA embaixo dos sistemas."),
        (4.4, 9.0, "Button 1 reads the disc and finds the console.",
         "O botão 1 lê o disco e descobre o console."),
        (9.2, 16.0, "EMULATOR: a RetroArch core that reads a real disc. PLAY.",
         "EMULATOR: um core do RetroArch que lê disco de verdade. PLAY."),
        (16.4, 25.5, "A console with one core plays it at once.",
         "Um console com um core só já usa ele."),
    ]},
    {"clip": "ep25_media.mkv", "start": 25.77, "end": 38.6,
     "chapter": ("Rip to folder", "Copiar para a pasta"), "subs": [
        (0.3, 6.4, "RIP TO FOLDER: a CD becomes one .chd, audio tracks too.",
         "RIP TO FOLDER: um CD vira um .chd, com as faixas de áudio."),
        (6.6, 12.6, "It lands in the emulator's folder and shows up in its list.",
         "Ele vai para a pasta do emulador e aparece na lista."),
    ]},
    {"clip": "ep25_media.mkv", "start": 38.6, "end": 52.73,
     "chapter": ("Cartridges (OSCR)", "Cartuchos (OSCR)"), "subs": [
        (0.3, 6.0, "The Open Source Cartridge Reader looks at each slot.",
         "O Open Source Cartridge Reader olha cada slot."),
        (6.2, 13.9, "PLAY reads the cartridge into a temporary copy and opens it.",
         "O PLAY lê o cartucho numa cópia temporária e abre."),
    ]},
    {"clip": "ep25_media.mkv", "start": 52.73, "end": 79.73,
     "chapter": ("Boot from media", "Ligar pela mídia"), "subs": [
        (0.3, 9.1, "Setup > Games > Frontend > Boot from media.",
         "Setup > Games > Frontend > Boot from media."),
        (9.5, 18.2, "The cabinet starts like a console: put a disc in.",
         "O gabinete liga como um console: ponha o disco."),
        (18.6, 26.6, "Or a cartridge in the OSCR.", "Ou um cartucho no OSCR."),
    ]},
]
