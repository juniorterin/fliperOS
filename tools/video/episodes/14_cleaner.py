# EP 14: o MAME ROM Cleaner, gravado no tubo do gabinete (tube/ferec.sh +
# tube/ep14-a.txt): a pasta ~/roms/mame para o GroovyMAME, o placar e tres
# parametros abertos so para olhar (Esc em cada um). O Continue nunca e
# apertado, nada e copiado. Os campos estao explicados em 01_instalacao.py;
# os cortes sao as marcas do roteiro +0,6 s. O texto sai de
# docs/wiki/ROM-Cleaner.md.

META = {
    "slug": "cleaner",
    "title": ("ROM Cleaner", "Limpador de romset"),
    "tagline": ("Only the games that suit your cabinet",
                "Só os jogos que combinam com o seu gabinete"),
    "thumb": ("CLEANER", "Only the games you want", "Só os jogos que você quer"),
    "thumb_at": 25.0,
    "short": (2.0, 56.0),
    "music": "Kaazoom - Looking For A Way Back.mp3",
    "description": (
        "Have a full MAME romset? Setup > Games > Cleaner keeps only the games that work and suit your cabinet and "
        "copies them into the right emulator's folder, with everything they need, like ROMLister. Pick the folder "
        "(a disk, a USB stick or a network share) and the emulator (GroovyMAME, Flycast, Keisho, MAME 2010). The "
        "board starts from a preset and shows how many games pass and how much they take; each parameter can be "
        "changed: categories from catver.ini, adult games, how many players, play mode, buttons and the controls "
        "your panel has (13 types; button-only games always pass). Continue reads the romset and shows what goes "
        "before copying. The CHD Cleaner then brings the disks of the games that stayed.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/ROM-Cleaner",
        "Tem um romset completo do MAME? Setup > Games > Cleaner deixa só os jogos que funcionam e combinam com o "
        "seu gabinete e copia para a pasta do emulador certo, com tudo o que eles precisam, como o ROMLister. "
        "Escolha a pasta (um disco, um pendrive ou uma pasta da rede) e o emulador (GroovyMAME, Flycast, Keisho, "
        "MAME 2010). O painel começa de um preset e mostra quantos jogos passam e quanto ocupam; cada parâmetro "
        "pode ser mudado: categorias do catver.ini, jogos adultos, quantos jogadores, modo de jogo, botões e os "
        "controles que o seu painel tem (13 tipos; jogo só de botões sempre passa). O Continue lê o romset e mostra "
        "o que vai antes de copiar. Depois o CHD Cleaner traz os discos dos jogos que ficaram."),
    "tags": ["mame", "romset", "romlister", "groovymame", "arcade", "crt"],
}

BODY = [
    {"clip": "ep14_tube_a.mkv", "start": 1.2, "end": 20.22, "kind": "tube",
     "chapter": ("The romset", "O romset"), "subs": [
        (0.3, 4.0, "Setup > Games > Cleaner.",
         "Setup > Games > Cleaner."),
        (4.2, 9.2, "Where is the romset? A disk, a USB stick or the network.",
         "Onde está o romset? Um disco, um pendrive ou a rede."),
        (9.4, 18.6, "Open the folder, then Use this folder.",
         "Abra a pasta e escolha Use this folder."),
    ]},
    {"clip": "ep14_tube_a.mkv", "start": 20.22, "end": 29.3, "kind": "tube",
     "chapter": ("The board", "O painel"), "subs": [
        (0.2, 3.0, "For which emulator: GroovyMAME.",
         "Para qual emulador: GroovyMAME."),
        (3.2, 8.8, "The board: 1,471 games pass, 106.9 GB.",
         "O painel: passam 1.471 jogos, 106,9 GB."),
    ]},
    {"clip": "ep14_tube_a.mkv", "start": 29.3, "end": 42.28, "kind": "tube",
     "chapter": ("Categories", "Categorias"), "subs": [
        (0.3, 5.5, "Categories from catver.ini: mark what to take.",
         "Categorias do catver.ini: marque o que levar."),
        (5.7, 12.6, "Each one shows its count. Esc: nothing changes.",
         "Cada uma mostra quantos jogos tem. Esc: nada muda."),
    ]},
    {"clip": "ep14_tube_a.mkv", "start": 42.28, "end": 51.4, "kind": "tube",
     "chapter": ("Players", "Jogadores"), "subs": [
        (0.3, 4.4, "Players: up to 2, like a two-player panel.",
         "Jogadores: até 2, como um painel de dois."),
        (4.6, 8.8, "The count runs again after each change.",
         "A contagem roda de novo a cada mudança."),
    ]},
    {"clip": "ep14_tube_a.mkv", "start": 51.4, "end": 68.0, "kind": "tube",
     "chapter": ("Controls", "Controles"), "subs": [
        (0.3, 5.6, "Controls: mark what your panel has. 13 types.",
         "Controles: marque o que o seu painel tem. 13 tipos."),
        (5.8, 11.0, "Joystick 8 or 4 ways, analog stick, wheel, gun...",
         "Joystick de 8 ou 4 direções, analógico, volante, pistola..."),
        (11.2, 16.2, "Button-only games always pass. Continue copies.",
         "Jogo só de botões sempre passa. O Continue copia."),
    ]},
    {"clip": "ep14_tube_a.mkv", "start": 68.0, "end": 74.2, "kind": "tube",
     "subs": [
        (0.2, 5.8, "Then the CHD Cleaner brings the disks of what stayed.",
         "Depois o CHD Cleaner traz os discos do que ficou."),
    ]},
]
