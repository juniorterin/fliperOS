# EP 06: o Downloader (o ROM/CHD MAME torrent com o filtro do ROM Cleaner) e o
# Download BIOS, a cena s4c_downloader (screens/downloader.sh no Setup
# grafico). Os campos estao explicados em 01_instalacao.py. Os cortes seguem
# as marcas que a cena imprime.

META = {
    "slug": "downloader",
    "title": ("Downloader and BIOS", "Downloader e BIOS"),
    "tagline": ("Only the games your filter picks, and the BIOS they need",
                "Só os jogos que o seu filtro escolhe, e as BIOS que eles pedem"),
    "thumb": ("DOWNLOADER", "Only the games you want", "Só os jogos que você quer"),
    "thumb_at": 62.0,
    "short": (9.8, 66.0),
    "music": "Musinova - Information Flow.mp3",
    "description": (
        "Setup - Games - Downloader brings games over the internet. ROM/CHD MAME torrent downloads a MAME romset "
        "by torrent, but only the games your filter picks (the same parameters as the ROM Cleaner: players, "
        "buttons, controls, years, clones...), for GroovyMAME, Flycast, Keisho or MAME 2010, never the whole set. "
        "The ROM and CHD links come filled in; the download goes on in the background, even with a game open, "
        "and each file goes to its emulator folder. Download BIOS finds what the games in your folders lack, "
        "downloads only those files, checks each one by its hash, and runs by itself when the menu opens. "
        "FliperOS ships nobody's ROMs or BIOS.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Downloader",
        "Setup - Games - Downloader traz jogos pela internet. O ROM/CHD MAME torrent baixa um romset do MAME por "
        "torrent, mas só os jogos que o seu filtro escolhe (os mesmos parâmetros do ROM Cleaner: jogadores, "
        "botões, controles, anos, clones...), para GroovyMAME, Flycast, Keisho ou MAME 2010, nunca o set inteiro. "
        "Os links de ROM e CHD já vêm preenchidos; o download segue em segundo plano, mesmo com um jogo aberto, "
        "e cada arquivo vai para a pasta do emulador. O Download BIOS acha o que falta aos jogos das suas "
        "pastas, baixa só esses arquivos, confere cada um pelo hash e roda sozinho quando o menu abre. O "
        "FliperOS não traz ROM nem BIOS de ninguém."),
    "tags": ["downloader", "bios", "mame", "romset", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "s4c_downloader.mkv", "start": 0.0, "end": 31.97, "chapter": ("The filter", "O filtro"), "subs": [
        (0.3, 3.0, "Setup > Games > Downloader: games over the internet.",
         "Setup > Games > Downloader: jogos pela internet."),
        (3.2, 9.6, "ROM/CHD MAME torrent: only the games your filter picks, never the whole set.",
         "ROM/CHD MAME torrent: só os jogos que o seu filtro escolhe, nunca o set inteiro."),
        (9.8, 14.5, "First the emulator: GroovyMAME, Flycast, Keisho or MAME 2010.",
         "Primeiro o emulador: GroovyMAME, Flycast, Keisho ou MAME 2010."),
        (14.7, 22.5, "The ROM Cleaner filter: players, buttons, controls, years, clones...",
         "O filtro do ROM Cleaner: jogadores, botões, controles, anos, clones..."),
        (22.7, 31.8, "On top, how many games and how much disk, as you change it.",
         "No alto, quantos jogos e quanto disco, conforme você muda."),
    ]},
    {"clip": "s4c_downloader.mkv", "start": 31.97, "end": 50.13, "chapter": ("The link", "O link"), "subs": [
        (0.2, 4.4, "The ROM set link comes filled in: Enter uses it.",
         "O link do romset já vem preenchido: Enter usa."),
        (4.6, 7.2, "Or a web browser, or a .torrent file from a USB disk.",
         "Ou um navegador, ou um arquivo .torrent de um pendrive."),
        (7.4, 11.3, "Only the files the filter chooses: with their parents, BIOS and devices.",
         "Só os arquivos que o filtro escolhe: com os pais, as BIOS e os devices."),
        (11.5, 18.0, "It finds the ROM sets inside the torrent; the rest is never downloaded.",
         "Ele acha os romsets dentro do torrent; o resto nunca é baixado."),
    ]},
    {"clip": "s4c_downloader.mkv", "start": 50.13, "end": 70.03, "chapter": ("The download", "O download"),
     "subs": [
        (0.2, 3.6, "Start the download: it checks first that it fits on the disk.",
         "Start the download: antes, ele confere se cabe no disco."),
        (3.8, 7.6, "It goes on in the background, even with a game open.",
         "Ele segue em segundo plano, mesmo com um jogo aberto."),
        (7.8, 15.2, "Each file goes to its emulator folder when the torrent ends.",
         "Cada arquivo vai para a pasta do emulador quando o torrent termina."),
        (15.4, 19.8, "Any key goes back; the web panel shows it too, with Pause.",
         "Qualquer tecla volta; o painel web também mostra, com Pause."),
    ]},
    {"clip": "s4c_downloader.mkv", "start": 70.03, "chapter": ("Download BIOS", "Download BIOS"), "subs": [
        (0.2, 4.0, "Download BIOS: what the games in your folders lack.",
         "Download BIOS: o que falta aos jogos das suas pastas."),
        (4.2, 8.4, "Only those files, each one checked by its hash.",
         "Só esses arquivos, cada um conferido pelo hash."),
        (8.6, 12.4, "See the list: downloaded, already there, not found.",
         "See the list: baixadas, já presentes, não encontradas."),
        (12.6, 17.4, "And it checks again by itself each time the menu opens.",
         "E ele confere de novo sozinho cada vez que o menu abre."),
    ]},
]
