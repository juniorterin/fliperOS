# EP 31: a area Live do painel web, no celular (render.sh webtab 31 IP,
# tools/video/web/ep31.py): o Watch com o tubo ao vivo pelo WebRTC e as tres
# paginas do OBS (tela, marquee, controle). So assiste: nao troca a
# qualidade nem gera endereco novo; a chave das paginas do OBS fica fora do
# campo do endereco. Marcas (clips/ep31_web.marks): live 6,80; start-stream
# 9,73; card 24,16; obs 31,91; marquee 39,45; pad 46,21; back 51,55; fim
# 53,55 (a tela troca uns 0,8 s antes da marca). O login ja esta no EP30: o
# corpo comeca em 5,2. O texto sai de docs/wiki/Web-panel-Live.md.

META = {
    "slug": "ao-vivo",
    "title": ("Live: the tube in the browser and OBS", "Ao vivo: o tubo no navegador e no OBS"),
    "tagline": ("Watch the cabinet from the phone, and put it on your stream",
                "Assista ao gabinete pelo celular, e ponha ele na sua live"),
    "thumb": ("LIVE", "The tube in the browser and OBS", "O tubo no navegador e no OBS"),
    "thumb_at": 14.0,
    "thumb_crop": 0.26,
    "short": (0.0, 45.5),
    "music": "Of Far Different Nature - Another Step Back.mp3",
    "description": (
        "The Live area of the FliperOS web panel (http://fliperos.local) shows what is on the tube, live in the "
        "browser and with sound: the game, the frontend, the menu, the desktop and the text console, at 15, 30 or "
        "60 fps, with the size, the frame rate and the delay in the buffer. The Streaming card has the service, "
        "the encoder (the graphics card, or software), the sound and the network: a network cable is better than "
        "Wi-Fi. OBS has three pages for a Browser Source, each with its own address: the live screen in 4:3 as on "
        "the tube, with the sound; the game's marquee, with the high scores, the achievements and the versus "
        "score, no Pixelcade or ZeDMD needed; and the controller, the player's stick and buttons lighting up on "
        "the stream. The address carries a key, and New address makes another one.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Web-panel-Live",
        "A área Live do painel web do FliperOS (http://fliperos.local) mostra o que está no tubo, ao vivo no "
        "navegador e com som: o jogo, o frontend, o menu, o desktop e o console de texto, a 15, 30 ou 60 fps, com "
        "o tamanho, os quadros por segundo e o atraso no buffer. O card Streaming tem o serviço, o codificador (a "
        "placa de vídeo, ou software), o som e a rede: um cabo de rede é melhor que o Wi-Fi. O OBS tem três "
        "páginas para uma fonte Navegador, cada uma com o seu endereço: a tela ao vivo em 4:3 como no tubo, com o "
        "som; o marquee do jogo, com os recordes, as conquistas e o placar do versus, sem precisar de Pixelcade "
        "nem ZeDMD; e o controle, o direcional e os botões do jogador acendendo na live. O endereço leva uma "
        "chave, e o New address gera outra."),
    "tags": ["web panel", "obs", "streaming", "live", "crt", "15khz", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "ep31_web.mkv", "start": 5.2, "end": 31.3, "kind": "web",
     "chapter": ("Watch", "Assistir"), "subs": [
        (0.3, 4.0, "Live: what is on the tube, in the browser.",
         "Live: o que está no tubo, no navegador."),
        (4.3, 9.5, "Watch live: the game, the frontend, the menu, with sound.",
         "Assistir ao vivo: o jogo, o frontend, o menu, com som."),
        (9.7, 16.4, "The size, the frames per second and the delay in the buffer.",
         "O tamanho, os quadros por segundo e o atraso no buffer."),
        (16.6, 25.8, "Streaming: the encoder, the sound, and a network cable is best.",
         "Streaming: o codificador, o som, e o cabo de rede é o melhor."),
    ]},
    {"clip": "ep31_web.mkv", "start": 31.3, "end": 50.7, "kind": "web",
     "chapter": ("OBS", "OBS"), "subs": [
        (0.3, 4.0, "OBS: three pages, each with its own address.",
         "OBS: três páginas, cada uma com o seu endereço."),
        (4.2, 7.9, "The live screen, 4:3 as on the tube, with sound.",
         "A tela ao vivo, 4:3 como no tubo, com som."),
        (8.2, 14.6, "The game's marquee: high scores, achievements, the versus score.",
         "O marquee do jogo: recordes, conquistas, o placar do versus."),
        (14.9, 19.2, "The controller: the stick and the buttons lighting up on the stream.",
         "O controle: o direcional e os botões acendendo na live."),
    ]},
]
