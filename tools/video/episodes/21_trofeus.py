# EP 21: os trofeus do RetroAchievements na lista de jogos, gravado no tubo do
# gabinete (tube/ferec.sh + tube/ep21-a.txt): na lista do NAOMI, o Guilty Gear
# XX (sem conquistas), o Accent Core (0/51) e o Slash (0/88); o menu do jogo
# (o PLAY nunca), o trofeu e a lista das conquistas; depois o Beach Spikers
# (0/18) no NAOMI 2. A conta aparece: o usuario deixou (2026-12-06). Os campos
# estao explicados em 01_instalacao.py; os cortes sao as marcas do roteiro
# +0,6 s. O texto sai de docs/wiki/RetroAchievements.md.

META = {
    "slug": "trofeus",
    "title": ("Achievements in the game list", "Conquistas na lista de jogos"),
    "tagline": ("A trophy with 3/24 next to each game, and the list of its achievements",
                "Um troféu com 3/24 em cada jogo, e a lista das conquistas dele"),
    "thumb": ("0/51", "Trophies in the list", "Troféus na lista"),
    "thumb_at": 19.0,
    "short": (1.0, 42.0),
    "music": "vandalorum - idea.mp3",
    "description": (
        "With the RetroAchievements account's Web API key (pasted in the web panel), the FliperOS frontend shows "
        "a yellow trophy next to each game that has achievements, with how many you have and how many the game "
        "has: 0/51. In hardcore mode it counts the hardcore ones, and with all of them the numbers turn yellow. "
        "The game is found by the same hash the emulators use: the file name for arcade (FBNeo, MAME 2003-Plus, "
        "and Flycast for NAOMI and Atomiswave), the file for cartridges, and the boot files for discs, with "
        "RetroAchievements' RAHasher. In the game menu such a game also has a trophy before the +: it opens the "
        "list of its achievements, fetched from the site right then, the ones you have first, with title, "
        "description and points. The numbers are kept in a cache: each console's list once a week, your progress "
        "when the frontend opens, and the game just played when it closes.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/RetroAchievements",
        "Com a Web API key da conta do RetroAchievements (colada no painel web), o frontend do FliperOS mostra um "
        "troféu amarelo ao lado de cada jogo que tem conquistas, com quantas você tem e quantas o jogo tem: 0/51. "
        "No modo hardcore ele conta as hardcore, e com todas os números ficam amarelos. O jogo é achado pelo mesmo "
        "hash dos emuladores: o nome do arquivo no arcade (FBNeo, MAME 2003-Plus, e o Flycast no NAOMI e no "
        "Atomiswave), o arquivo nos cartuchos e os arquivos de boot nos discos, com o RAHasher do "
        "RetroAchievements. No menu do jogo, um jogo assim também tem um troféu antes do +: ele abre a lista das "
        "conquistas, buscada no site na hora, as que você tem primeiro, com título, descrição e pontos. Os números "
        "ficam num cache: a lista de cada console uma vez por semana, o seu progresso quando o frontend abre, e o "
        "jogo que acabou de ser jogado quando ele fecha."),
    "tags": ["retroachievements", "achievements", "naomi", "flycast", "frontend", "crt"],
}

BODY = [
    {"clip": "ep21_tube_a.mkv", "start": 1.0, "end": 10.84, "kind": "tube",
     "chapter": ("The trophy in the list", "O troféu na lista"), "subs": [
        (0.3, 3.2, "No trophy: this game has no achievements.",
         "Sem troféu: este jogo não tem conquistas."),
        (3.4, 6.6, "A trophy: 0 of the game's 51 achievements.",
         "Um troféu: 0 das 51 conquistas do jogo."),
        (6.8, 9.7, "The same hash the emulators use.",
         "O mesmo hash que os emuladores usam."),
    ]},
    {"clip": "ep21_tube_a.mkv", "start": 10.84, "end": 30.27, "kind": "tube",
     "chapter": ("The list of achievements", "A lista das conquistas"), "subs": [
        (0.3, 5.3, "In the game menu, the trophy before the +.",
         "No menu do jogo, o troféu antes do +."),
        (5.5, 10.4, "The achievements, fetched from the site right then.",
         "As conquistas, buscadas no site na hora."),
        (10.6, 15.0, "The ones you have first, with title and points.",
         "As que você tem primeiro, com título e pontos."),
        (15.2, 19.3, "In hardcore mode it counts the hardcore ones.",
         "No modo hardcore ele conta as hardcore."),
    ]},
    {"clip": "ep21_tube_a.mkv", "start": 30.27, "end": 43.91, "kind": "tube",
     "chapter": ("Every system", "Todo sistema"), "subs": [
        (0.3, 2.7, "Back to the list.",
         "De volta à lista."),
        (2.9, 9.7, "Arcade, cartridges, and discs with RAHasher.",
         "Arcade, cartuchos, e discos com o RAHasher."),
        (9.9, 13.5, "The Web API key goes in the web panel.",
         "A Web API key vai no painel web."),
    ]},
]
