# EP 10: os detalhes de um jogo no frontend, gravados no tubo do gabinete
# (tube/ferec.sh + tube/ep10-a.txt): Street Fighter II': Champion Edition no
# Arcade, o clone japones (sf2ceja), que tem a historia no Arcade Database
# (o MAIN SET, versao de exportacao, so remete a ele). Os campos estao
# explicados em 01_instalacao.py; os cortes sao as marcas do roteiro +0,6 s.

META = {
    "slug": "detalhes",
    "title": ("Game details", "Detalhes do jogo"),
    "tagline": ("Year, buttons, history and photos of each game",
                "Ano, botões, história e fotos de cada jogo"),
    "thumb": ("DETAILS", "Every game's story", "A história de cada jogo"),
    "thumb_at": 30.0,
    "short": (8.5, 45.5),
    "music": "BurtySounds - Retrowave.mp3",
    "description": (
        "Each arcade game in the FliperOS frontend has its details: in the list, the game's video, the year, the "
        "maker, the genre, how many players and the control. Button 1 opens the game's menu (Play, Favourite and "
        "+). The + opens two pages: the first has the flyer, year, genre, players, control, the game's buttons "
        "drawn where they sit on your panel (the Buttons layout from the Setup) and the description; the second "
        "has the photos, the maker, the series, the screen resolution and frequency, the emulation status, the set "
        "and the arcade-history sections (technical, trivia, tips...). The data comes from the Arcade Database and "
        "arcade-history.com and is kept in ~/media/info, so it opens offline afterwards.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/FliperOS-frontend",
        "Cada jogo de arcade no frontend do FliperOS tem os seus detalhes: na lista, o vídeo do jogo, o ano, o "
        "fabricante, o gênero, quantos jogadores e o controle. O botão 1 abre o menu do jogo (Jogar, Favorito e +). "
        "O + abre duas páginas: a primeira tem o flyer, ano, gênero, jogadores, controle, os botões do jogo "
        "desenhados onde ficam no seu painel (o Buttons layout do Setup) e a descrição; a segunda tem as fotos, o "
        "fabricante, a série, a resolução e a frequência da tela, o status da emulação, o set e as seções do "
        "arcade-history (técnica, curiosidades, dicas...). Os dados vêm do Arcade Database e do arcade-history.com "
        "e ficam guardados em ~/media/info, então abrem depois até sem internet."),
    "tags": ["frontend", "arcade", "mame", "streetfighter2", "crt", "retrogaming"],
}

BODY = [
    {"clip": "ep10_tube_a.mkv", "start": 1.0, "end": 18.2, "kind": "tube",
     "chapter": ("In the list", "Na lista"), "subs": [
        (0.3, 4.8, "Along the system strip to Arcade.",
         "Pela faixa de sistemas até o Arcade."),
        (5.0, 9.6, "Street Fighter II': Champion Edition, with its clones.",
         "Street Fighter II': Champion Edition, com os clones."),
        (9.8, 13.4, "The Japanese set: its video, the year and the maker.",
         "O set japonês: o vídeo, o ano e o fabricante."),
        (13.6, 17.0, "The icons: genre, players, control. And the story below.",
         "Os ícones: gênero, jogadores, controle. E a história embaixo."),
    ]},
    {"clip": "ep10_tube_a.mkv", "start": 18.2, "end": 22.9, "kind": "tube",
     "chapter": ("The game's menu", "O menu do jogo"), "subs": [
        (0.2, 4.5, "Button 1: the game's menu. Play, favourite and +.",
         "Botão 1: o menu do jogo. Jogar, favorito e +."),
    ]},
    {"clip": "ep10_tube_a.mkv", "start": 22.9, "end": 33.94, "kind": "tube",
     "chapter": ("Page 1", "Página 1"), "subs": [
        (0.3, 3.6, "The + : the flyer, year, genre, players and control.",
         "O + : o flyer, ano, gênero, jogadores e controle."),
        (3.8, 7.4, "The buttons, drawn where they sit on your panel.",
         "Os botões, desenhados onde ficam no seu painel."),
        (7.6, 10.8, "And the description, from arcade-history.",
         "E a descrição, do arcade-history."),
    ]},
    {"clip": "ep10_tube_a.mkv", "start": 33.94, "end": 46.3, "kind": "tube",
     "chapter": ("Page 2", "Página 2"), "subs": [
        (0.3, 4.2, "Page 2: the photos, the screen, the status and the set.",
         "Página 2: as fotos, a tela, o status e o set."),
        (4.4, 8.4, "Then the sections: technical, trivia, tips...",
         "Depois as seções: técnica, curiosidades, dicas..."),
        (8.6, 12.1, "Saved in ~/media/info: next time it opens offline.",
         "Guardado em ~/media/info: da próxima vez abre sem internet."),
    ]},
]
