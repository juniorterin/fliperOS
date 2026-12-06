# EP 17: Setup > Games > Folders, gravado no tubo do gabinete (tube/ferec.sh
# + tube/ep17-a.txt): Folder shortcuts, External storage > FliperOS folders
# (o disco em uso), Batocera filesystem (sem disco do Batocera ligado: a
# mensagem) e Network folder. Nada e escolhido. Os campos estao explicados em
# 01_instalacao.py; os cortes sao as marcas do roteiro +0,6 s. O texto sai de
# docs/wiki/External-storage.md.

META = {
    "slug": "pastas",
    "title": ("Folders and disks", "Pastas e discos"),
    "tagline": ("A second disk, a Batocera disk or a NAS",
                "Um segundo disco, um disco do Batocera ou um NAS"),
    "thumb": ("DISKS", "Batocera, NAS, USB", "Batocera, NAS, USB"),
    "thumb_at": 25.0,
    "short": (1.0, 47.0),
    "music": "vandalorum - soft gurl.mp3",
    "music_from": 15.0,
    "description": (
        "Setup > Games > Folders has two ways to put your games on another disk. Folder shortcuts sends one "
        "FliperOS folder to another disk (it was called Link). External storage takes a whole disk: the FliperOS "
        "folders (ROMs, BIOS, art and saves in a fliperos folder on a second disk, which can also be formatted "
        "here), the Batocera filesystem (a disk that already keeps its games in batocera/roms/snes, megadrive, "
        "psx...) and the Network folder: the folders of another computer (a NAS, RetroNAS, a Windows PC) open at "
        "every boot like one more disk, and the games play from there.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/External-storage",
        "Setup > Games > Folders tem dois jeitos de pôr os seus jogos em outro disco. O Folder shortcuts manda uma "
        "pasta do FliperOS para outro disco (antes se chamava Link). O External storage usa um disco inteiro: as "
        "pastas do FliperOS (ROMs, BIOS, arte e saves numa pasta fliperos num segundo disco, que também pode ser "
        "formatado aqui), o sistema de arquivos do Batocera (um disco que já guarda os jogos em "
        "batocera/roms/snes, megadrive, psx...) e a pasta de rede: as pastas de outro computador (um NAS, "
        "RetroNAS, um PC com Windows) abrem a cada boot como mais um disco, e os jogos rodam de lá."),
    "tags": ["batocera", "nas", "retronas", "storage", "crt", "arcade"],
}

BODY = [
    {"clip": "ep17_tube_a.mkv", "start": 3.5, "end": 14.2, "kind": "tube",
     "chapter": ("Folders", "Pastas"), "subs": [
        (0.3, 4.6, "Setup > Games > Folders. Folder shortcuts: one folder elsewhere.",
         "Setup > Games > Folders. Folder shortcuts: uma pasta em outro lugar."),
        (4.8, 10.4, "External storage: a whole disk for the games.",
         "External storage: um disco inteiro para os jogos."),
    ]},
    {"clip": "ep17_tube_a.mkv", "start": 14.2, "end": 23.86, "kind": "tube",
     "chapter": ("A second disk", "Um segundo disco"), "subs": [
        (0.3, 5.0, "FliperOS folders: ROMs, BIOS, art and saves on a second disk.",
         "FliperOS folders: ROMs, BIOS, arte e saves num segundo disco."),
        (5.2, 9.4, "Here a 1 TB disk is in use. It can also be formatted.",
         "Aqui um disco de 1 TB está em uso. Ele também pode ser formatado."),
    ]},
    {"clip": "ep17_tube_a.mkv", "start": 23.86, "end": 35.6, "kind": "tube",
     "chapter": ("Batocera disk", "Disco do Batocera"), "subs": [
        (0.3, 5.6, "Batocera filesystem: a disk that already has Batocera's folders.",
         "Batocera filesystem: um disco que já tem as pastas do Batocera."),
        (5.8, 11.4, "None is plugged in here, so it says how to use one.",
         "Aqui não tem nenhum ligado, então ele explica como usar."),
    ]},
    {"clip": "ep17_tube_a.mkv", "start": 35.6, "end": 51.5, "kind": "tube",
     "chapter": ("Network folder", "Pasta de rede"), "subs": [
        (0.3, 4.8, "Network folder: a NAS, RetroNAS or a PC.",
         "Network folder: um NAS, um RetroNAS ou um PC."),
        (5.0, 10.2, "It opens at every boot like one more disk.",
         "Ela abre a cada boot como mais um disco."),
        (10.4, 15.4, "And the games play from there.",
         "E os jogos rodam de lá."),
    ]},
]
