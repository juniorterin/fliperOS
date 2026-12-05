# EP 07: o frontend do FliperOS, gravado no tubo do gabinete (tube/ferec.sh +
# tube/ep07-a.txt: o vkey anda pelo frontend que ja esta na tela). A lista com
# o video de cada jogo, a faixa de sistemas, os clones, a tela cheia e a
# grade. Os campos estao explicados em 01_instalacao.py; os cortes seguem as
# marcas do roteiro (+0,6 s: o vkey comeca depois da gravacao).

META = {
    "slug": "frontend",
    "title": ("Frontend and clones", "Frontend e clones"),
    "tagline": ("The game list that opens at power on, on a real CRT",
                "A lista de jogos que abre ao ligar, num CRT de verdade"),
    "thumb": ("FRONTEND", "Lists, videos and clones", "Listas, vídeos e clones"),
    "thumb_at": 44.0,
    "short": (20.5, 72.0),
    "music": "BurtySounds - Retrowave.mp3",
    "description": (
        "The game list that opens at power on is FliperOS's own frontend, drawn for the tube at 320x240 and "
        "recorded here on a real CRT. Each game plays its video, with the year, the maker and its icons. Left and "
        "right move along the system strip: each games folder is a system, and Arcade has all the arcade folders "
        "together. A game with clones has a + : button 1 unfolds them, each with what differs in its name. Start "
        "switches the view: List, Full screen (the game's video behind and a wheel of logos, the clones grouped in "
        "their parent with a badge) and Grid (six thumbnails, each playing its video, only the chosen one with "
        "sound). Each system remembers where the cursor was.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/FliperOS-frontend",
        "A lista de jogos que abre ao ligar é o frontend do próprio FliperOS, desenhado para o tubo em 320x240 e "
        "gravado aqui num CRT de verdade. Cada jogo toca o seu vídeo, com o ano, o fabricante e os ícones. "
        "Esquerda e direita andam pela faixa de sistemas: cada pasta de jogos é um sistema, e o Arcade junta todas "
        "as pastas de arcade. Um jogo com clones tem um + : o botão 1 abre os clones, cada um com o que muda no "
        "nome. O Start troca a vista: Lista, Tela cheia (o vídeo do jogo ao fundo e uma roda de logos, os clones "
        "agrupados no pai com um selo) e Grade (seis miniaturas, cada uma com o seu vídeo, só a escolhida com "
        "som). Cada sistema lembra onde o cursor estava."),
    "tags": ["frontend", "arcade", "crt", "clones", "mame", "retrogaming"],
}

BODY = [
    {"clip": "ep07_tube_a.mkv", "start": 0.0, "end": 12.54, "kind": "tube",
     "chapter": ("The list", "A lista"), "subs": [
        (0.3, 4.4, "The FliperOS frontend: the game list that opens at power on.",
         "O frontend do FliperOS: a lista de jogos que abre ao ligar."),
        (4.6, 8.5, "Each game plays its video, with the year and the maker.",
         "Cada jogo toca o seu vídeo, com o ano e o fabricante."),
        (8.7, 12.3, "The icons below: the controls and the players.",
         "Os ícones embaixo: os controles e os jogadores."),
    ]},
    {"clip": "ep07_tube_a.mkv", "start": 12.54, "end": 20.5, "kind": "tube",
     "chapter": ("The systems", "Os sistemas"), "subs": [
        (0.1, 3.8, "Left and right: the system strip. Each folder is a system.",
         "Esquerda e direita: a faixa de sistemas. Cada pasta é um sistema."),
        (4.0, 7.8, "Arcade has all the arcade folders together.",
         "O Arcade junta todas as pastas de arcade."),
    ]},
    {"clip": "ep07_tube_a.mkv", "start": 20.5, "end": 36.7, "kind": "tube",
     "chapter": ("Clones", "Clones"), "subs": [
        (0.2, 3.9, "A + on the left: the game has clones.",
         "Um + na esquerda: o jogo tem clones."),
        (4.1, 9.1, "Button 1 unfolds them, each with what differs: the region, the set.",
         "O botão 1 abre os clones, cada um com o que muda: a região, o set."),
        (9.3, 12.3, "And the game's menu: Play, Favourite and +.",
         "E o menu do jogo: Jogar, Favorito e +."),
        (12.5, 16.0, "Button 2 folds the clones back.",
         "O botão 2 fecha os clones de novo."),
    ]},
    {"clip": "ep07_tube_a.mkv", "start": 36.7, "end": 56.84, "kind": "tube",
     "chapter": ("Full screen", "Tela cheia"), "subs": [
        (0.2, 4.3, "Start switches the view: full screen, the game's video behind.",
         "O Start troca a vista: tela cheia, com o vídeo do jogo ao fundo."),
        (4.5, 9.8, "On the right, a wheel of logos; the clones grouped in their parent.",
         "Na direita, uma roda de logos; os clones agrupados no pai."),
        (10.0, 13.3, "The badge says how many versions it has.",
         "O selo diz quantas versões ele tem."),
        (13.5, 19.9, "Button 1 opens them all: the main set and each clone.",
         "O botão 1 abre todas: o set principal e cada clone."),
    ]},
    {"clip": "ep07_tube_a.mkv", "start": 56.84, "end": 72.0, "kind": "tube",
     "chapter": ("Grid", "Grade"), "subs": [
        (0.2, 4.2, "The grid: six thumbnails, each playing its video.",
         "A grade: seis miniaturas, cada uma tocando o seu vídeo."),
        (4.4, 10.8, "Only the chosen one has sound.",
         "Só a escolhida tem som."),
        (11.0, 15.0, "A game with clones opens the same dialog here.",
         "Um jogo com clones abre o mesmo quadro aqui."),
    ]},
    {"clip": "ep07_tube_a.mkv", "start": 72.0, "end": 80.5, "kind": "tube",
     "chapter": ("Back to the list", "De volta à lista"), "subs": [
        (0.2, 4.4, "Start again, back to the list.",
         "Start de novo, de volta à lista."),
        (4.6, 8.3, "Each system remembers where the cursor was.",
         "Cada sistema lembra onde o cursor estava."),
    ]},
]
