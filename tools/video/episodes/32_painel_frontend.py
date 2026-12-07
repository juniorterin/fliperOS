# EP 32: a area Frontend do painel web, a fundo, no navegador do PC com o
# tubo ao lado (TUBE=1 render.sh webtab 32 IP, tools/video/web/ep32.py): o
# desenho do gabinete, o Jogando agora, a previa do marquee de LED, os
# sistemas e os jogos (filtro, clones, lista, regua A-Z), a ficha (fatos,
# Arcade Database, versao, PLAY FT apagado, favorito, Abrir ao ligar
# cancelado), o PLAY FT de verdade no tubo (placar ANA 0 x 0 LEO na previa,
# mudo e de volta) e o Fechar jogo. Marcas (clips/ep32_web.marks): cabinet
# 3,54; now 11,56; marquee 14,59; mqon 19,51; systems 28,06; games 33,62;
# filter 36,87; clones 43,03; list 48,59; letters 54,85; sheet 63,20; facts
# 70,23; about 77,27; version 82,31; other 86,23; ftnone 90,60; favourite
# 102,55; boot 107,32; playft 113,11; launch 117,42; playing 130,42; nowgame
# 137,44; score 140,56; mute 148,51; close 156,91; rails 165,91; back 176,10;
# fim 179,11. De 125 a 131 o jogo so mostra o aviso: fica fora. O texto sai
# de docs/wiki/Web-panel-Frontend.md.

META = {
    "slug": "painel-frontend",
    "title": ("Web panel: the Frontend area, pick and play", "Painel web: a área Frontend, escolher e jogar"),
    "tagline": ("Pick a game in the browser and play it on the tube",
                "Escolha um jogo no navegador e jogue no tubo"),
    "thumb": ("FRONTEND", "Pick in the browser, play on the tube", "Escolha no navegador, jogue no tubo"),
    "thumb_at": 141.5,
    "short": (109.6, 167.2),
    "music": "BoxCat Games - Rolling.mp3",
    "description": (
        "The Frontend area of the FliperOS web panel (http://fliperos.local) is the cabinet itself, drawn in the "
        "browser: the marquee with the game's art, the screen captured every 10 seconds, the control panel "
        "lighting up as the buttons are pressed and the FPS. Beside it, what is on screen now, the volume with "
        "mute, and Close the game. The Marquee card draws what a Pixelcade or a ZeDMD would show, with no "
        "hardware: the art, the versus score, the high scores and the achievements. Below come the Systems, "
        "Favourites and Most played rows and the games of the chosen system, as a grid or a list, with the "
        "filter (genres, manufacturers, years, favourites), Clones and an A-Z ruler. Each game opens a sheet "
        "with what the list knows and what the Arcade Database knows, the version picker, Favourite, Open at "
        "power on, Play and PLAY FT: first to N with the two players' names, for that match only.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Web-panel-Frontend",
        "A área Frontend do painel web do FliperOS (http://fliperos.local) é o próprio gabinete, desenhado no "
        "navegador: o marquee com a arte do jogo, a tela capturada a cada 10 segundos, o painel de controle "
        "acendendo quando os botões são apertados e o FPS. Ao lado, o que está na tela agora, o volume com o "
        "mudo, e o Fechar jogo. O card Marquee desenha o que um Pixelcade ou um ZeDMD mostraria, sem o "
        "aparelho: a arte, o placar do versus, os recordes e as conquistas. Embaixo vêm as fileiras Sistemas, "
        "Favoritos e Mais jogados e os jogos do sistema escolhido, em grade ou lista, com o filtro (gêneros, "
        "fabricantes, anos, favoritos), os Clones e a régua de A a Z. Cada jogo abre uma ficha com o que a "
        "lista sabe e o que o Arcade Database sabe, a escolha da versão, Favorito, Abrir ao ligar, Jogar e o "
        "PLAY FT: o primeiro a N com o nome dos dois jogadores, só naquela partida."),
    "tags": ["web panel", "frontend", "arcade", "mame", "street fighter", "crt", "15khz", "retrogaming"],
}

WT = {"clip": "ep32_web.mkv", "tube": "ep32_tube.mkv", "kind": "webtube", "device": "pc"}

BODY = [
    dict(WT, start=3.0, end=27.6, chapter=("The cabinet, drawn", "O gabinete desenhado"), subs=[
        (0.3, 4.0, "Frontend: the cabinet itself, drawn in the browser.",
         "Frontend: o próprio gabinete, desenhado no navegador."),
        (4.2, 8.3, "The marquee, the tube every 10 seconds, the buttons, the FPS.",
         "O marquee, o tubo a cada 10 segundos, os botões, o FPS."),
        (8.5, 11.4, "On screen now: the title, the video mode, the plays.",
         "Na tela agora: o título, o modo de vídeo, as jogadas."),
        (11.6, 16.3, "Marquee: what a Pixelcade or a ZeDMD would show, no hardware.",
         "Marquee: o que um Pixelcade ou um ZeDMD mostraria, sem o aparelho."),
        (16.6, 20.4, "Turned on, it checks the device's software on the cabinet.",
         "Ligado, confere o programa do aparelho no gabinete."),
        (20.6, 24.3, "Idle, the ZeDMD's logo animation.",
         "Parado, a animação do logo do ZeDMD."),
    ]),
    dict(WT, start=27.6, end=62.7, chapter=("Systems and games", "Sistemas e jogos"), subs=[
        (0.4, 5.8, "Systems, Favourites and Most played.",
         "Sistemas, Favoritos e Mais jogados."),
        (6.0, 9.0, "The games of the chosen system: 5,461 in MAME.",
         "Os jogos do sistema escolhido: 5.461 no MAME."),
        (9.3, 15.2, "The filter: genres, manufacturers, years, favourites.",
         "O filtro: gêneros, fabricantes, anos, favoritos."),
        (15.4, 20.8, "Clones on: every version. Off: only the originals.",
         "Clones ligado: todas as versões. Desligado: só os originais."),
        (21.0, 27.0, "A grid or a list.",
         "Em grade ou em lista."),
        (27.2, 31.2, "The A-Z ruler jumps to a letter.",
         "A régua de A a Z pula para uma letra."),
    ]),
    dict(WT, start=62.7, end=112.6, chapter=("The game sheet", "A ficha do jogo"), subs=[
        (0.5, 7.3, "Each game opens a sheet: the video, the year, the maker.",
         "Cada jogo abre uma ficha: o vídeo, o ano, o fabricante."),
        (7.5, 11.2, "What the list knows: genre, controls, screen, status, file.",
         "O que a lista sabe: gênero, controles, tela, estado, arquivo."),
        (11.4, 19.4, "Pictures and the arcade-history text, from the Arcade Database.",
         "Fotos e o texto do arcade-history, do Arcade Database."),
        (19.6, 23.3, "Version: the original and its clones in the folder.",
         "Versão: o original e os clones que estão na pasta."),
        (23.5, 27.7, "Picking one turns the sheet into that set's.",
         "Escolher uma transforma a ficha na daquele set."),
        (27.9, 36.5, "No scoreboard in this set: PLAY FT offers the version that has one.",
         "Este set não tem placar: o PLAY FT oferece a versão que tem."),
        (39.8, 44.4, "Favourite: the same favourites as the frontend's.",
         "Favorito: os mesmos favoritos do frontend."),
        (44.6, 49.6, "Open at power on: this game at boot. Here, Cancel.",
         "Abrir ao ligar: este jogo direto no boot. Aqui, Cancelar."),
    ]),
    dict(WT, start=112.6, end=125.0, chapter=("PLAY FT on the tube", "PLAY FT no tubo"), subs=[
        (0.5, 4.6, "PLAY FT: first to N, with the players' names, this match only.",
         "PLAY FT: o primeiro a N, com o nome dos jogadores, só nesta partida."),
        (4.8, 12.1, "It closes what is on the screen and opens the game on the tube.",
         "Fecha o que está na tela e abre o jogo no tubo."),
    ]),
    dict(WT, start=131.0, end=156.4, subs=[
        (0.3, 6.2, "The drawing follows the game: the marquee, the screen, the FPS.",
         "O desenho acompanha o jogo: o marquee, a tela, o FPS."),
        (6.4, 9.4, "On screen now: the game and the 15 kHz mode on the tube.",
         "Na tela agora: o jogo e o modo de 15 kHz no tubo."),
        (9.6, 17.3, "The marquee preview: the first-to scoreboard, ANA 0 x 0 LEO.",
         "A prévia do marquee: o placar do first to, ANA 0 x 0 LEO."),
        (17.5, 25.2, "Volume and mute, on the cabinet itself.",
         "Volume e mudo, no próprio gabinete."),
    ]),
    dict(WT, start=156.4, end=178.8, chapter=("Close the game", "Fechar o jogo"), subs=[
        (0.5, 5.5, "Close the game: the normal way, so the saves are written.",
         "Fechar o jogo: do jeito normal, e os saves ficam gravados."),
        (5.7, 9.3, "What was on the screen comes back.",
         "O que estava na tela volta."),
        (9.5, 19.4, "The game in the Favourites row; then taken out again.",
         "O jogo na fileira Favoritos; depois, tirado de novo."),
        (19.7, 22.2, "Frontend: in any browser, at fliperos.local.",
         "Frontend: em qualquer navegador, em fliperos.local."),
    ]),
]
