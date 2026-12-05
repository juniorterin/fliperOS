# EP 08: os logotipos dos sistemas, os filtros e os favoritos do frontend,
# gravados no tubo do gabinete com controles virtuais (tube/padrec.sh +
# tube/ep08-a.txt e ep08-b.txt: o botao 5, dos filtros, so existe no painel).
# Os campos estao explicados em 01_instalacao.py; as marcas do padrec.sh ja
# estao no tempo da gravacao.

META = {
    "slug": "filtros",
    "title": ("Filters and favourites", "Filtros e favoritos"),
    "tagline": ("The logo of each system, the filters and the favourites",
                "O logotipo de cada sistema, os filtros e os favoritos"),
    "thumb": ("FILTERS", "Filters and favourites", "Filtros e favoritos"),
    "thumb_at": 21.0,
    "short": (17.0, 63.0),
    "music": "Kaazoom - Looking For A Way Back.mp3",
    "description": (
        "In the FliperOS frontend each games folder is a system, and the system strip shows each one with its own "
        "written logo (NAOMI, SEGA MODEL 3, HIKARU...), the emulator's icon on its corner and how many games it "
        "has. Button 5 opens the filters, and each system keeps its own: CONTROL picks a control type (joystick "
        "8-way, 4-way or 2-way, trackball, spinner, pedal, lightgun...), then All Games, Most Played, the genres, "
        "the makers and the years, only the ones that leave some game. Button 4 marks a favourite: the "
        "FAVOURITES group at the top of the list opens like the clones, and the game's menu marks and unmarks it "
        "too.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/FliperOS-frontend",
        "No frontend do FliperOS, cada pasta de jogos é um sistema, e a faixa de sistemas mostra cada um com o "
        "seu logotipo escrito (NAOMI, SEGA MODEL 3, HIKARU...), o ícone do emulador no canto e quantos jogos ele "
        "tem. O botão 5 abre os filtros, e cada sistema guarda os seus: CONTROL escolhe um tipo de controle "
        "(joystick de 8, 4 ou 2 direções, trackball, spinner, pedal, pistola...), depois All Games, Most Played, "
        "os gêneros, os fabricantes e os anos, só os que deixam algum jogo. O botão 4 marca um favorito: o grupo "
        "FAVOURITES no alto da lista abre como os clones, e o menu do jogo também marca e desmarca."),
    "tags": ["frontend", "filters", "favourites", "arcade", "crt", "retrogaming"],
}

BODY = [
    {"clip": "ep08_tube_a.mkv", "start": 1.5, "end": 18.5, "kind": "tube",
     "chapter": ("System logos", "Logotipos dos sistemas"), "subs": [
        (0.2, 4.0, "Each games folder is a system, with its own written logo.",
         "Cada pasta de jogos é um sistema, com o seu logotipo escrito."),
        (4.2, 9.0, "Each tile: the system's logo and the emulator's icon on its corner.",
         "Cada quadro: o logotipo do sistema e o ícone do emulador no canto."),
        (9.2, 13.0, "Under the tile, how many games that system has.",
         "Embaixo do quadro, quantos jogos aquele sistema tem."),
        (13.2, 16.8, "And the logo stays on top of the list.",
         "E o logotipo fica no alto da lista."),
    ]},
    {"clip": "ep08_tube_a.mkv", "start": 18.5, "end": 36.4, "kind": "tube",
     "chapter": ("Filters", "Filtros"), "subs": [
        (0.3, 2.6, "Button 5: the filters. Each system keeps its own.",
         "Botão 5: os filtros. Cada sistema guarda os seus."),
        (2.8, 7.0, "CONTROL: only the control types this list has.",
         "CONTROL: só os tipos de controle que esta lista tem."),
        (7.2, 10.8, "Then genres, makers and years: only the ones with games.",
         "Depois gêneros, fabricantes e anos: só os que têm jogos."),
        (11.0, 17.7, "Driving games: only those in the list, and the filter written on top.",
         "Driving games: só eles na lista, e o filtro escrito no alto."),
    ]},
    {"clip": "ep08_tube_b.mkv", "start": 2.5, "end": 31.5, "kind": "tube",
     "chapter": ("Favourites", "Favoritos"), "subs": [
        (0.3, 5.3, "Button 4: favourite.",
         "Botão 4: favorito."),
        (5.5, 10.0, "Added to favourites: the FAV tag, and a star in the list.",
         "Adicionado aos favoritos: a etiqueta FAV, e uma estrela na lista."),
        (10.2, 13.6, "And another one.",
         "E mais um."),
        (13.8, 18.5, "At the top, FAVOURITES: a group that opens like the clones.",
         "No alto, FAVOURITES: um grupo que abre como os clones."),
        (18.7, 22.6, "Button 1 opens it, with the favourites of this system.",
         "O botão 1 abre, com os favoritos deste sistema."),
        (22.8, 26.2, "The game's menu has the star too.",
         "O menu do jogo também tem a estrela."),
        (26.4, 28.9, "Removed from favourites.",
         "Removido dos favoritos."),
    ]},
]
