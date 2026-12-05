# EP 04: o Button mapping (a cena s4b_buttons, as telas de screens/joysticks.sh
# no Setup grafico, com dois controles simulados: um painel de arcade de 6
# botoes e um 8BitDo Ultimate 2 no layout Xbox). Os campos estao explicados em
# 01_instalacao.py. Os cortes seguem as marcas que a cena imprime.

META = {
    "slug": "botoes",
    "title": ("Button mapping", "Mapeamento de botões"),
    "tagline": ("An arcade panel and a joypad, set once for every emulator",
                "Um painel de arcade e um joypad, configurados uma vez para todo emulador"),
    "thumb": ("BUTTON MAPPING", "Arcade panel and joypad", "Painel de arcade e joypad"),
    "thumb_at": 59.0,
    "short": (7.0, 62.0),
    "music": "BurtySounds - Retrowave.mp3",
    "description": (
        "Setup > Joysticks > Controllers / Arcade panel > Map controllers: eight player cards. Hold a button on "
        "the controller that will be that player and the bar fills. An arcade panel gets its type, the drawing "
        "of its buttons (6 here) and each control pressed when asked, then the buttons that accept and go back "
        "in the menus. A joypad FliperOS already knows, like this 8BitDo Ultimate 2 drawn as an Xbox controller, "
        "keeps its own layout: only the menu buttons are asked. Test controller lights up every button, stick and trigger "
        "live, and Buttons layout says where the buttons of 1 to 5-button games go on the panel. Done once, it "
        "counts in every emulator, the frontends and the menus.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Button-mapping",
        "Setup > Joysticks > Controllers / Arcade panel > Map controllers: oito cartões de jogador. Segure um "
        "botão do controle que vai ser aquele jogador e a barra enche. Um painel de arcade ganha o tipo, o "
        "desenho dos botões (6 aqui) e cada comando apertado quando pedir, e depois os botões que aceitam e "
        "voltam nos menus. Um joypad que o FliperOS já conhece, como este 8BitDo Ultimate 2 desenhado como "
        "controle de Xbox, fica com o layout dele: só pede os botões dos menus. O Test controller acende cada botão, "
        "analógico e gatilho ao vivo, e o Buttons layout diz onde ficam no painel os botões dos jogos de 1 a 5 "
        "botões. Feito uma vez, vale em todo emulador, nos frontends e nos menus."),
    "tags": ["buttonmapping", "arcadepanel", "8bitdo", "joypad", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "s4b_buttons.mkv", "start": 0.0, "end": 33.07, "chapter": ("Arcade panel", "Painel de arcade"), "subs": [
        (0.3, 3.4, "Setup > Joysticks: the controllers of every player.",
         "Setup > Joysticks: os controles de cada jogador."),
        (3.6, 7.0, "Controllers / Arcade panel > Map controllers.", "Controllers / Arcade panel > Map controllers."),
        (7.2, 11.0, "Eight player cards: hold a button on the arcade panel and the bar fills.",
         "Oito cartões de jogador: segure um botão do painel de arcade e a barra enche."),
        (11.2, 18.1, "It asks the type and the drawing: an arcade panel with 6 buttons.",
         "Ele pergunta o tipo e o desenho: um painel de arcade de 6 botões."),
        (18.3, 24.8, "Then press each control when asked: the stick, buttons 1 to 6, Start and Coin.",
         "Depois aperte cada comando quando pedir: a alavanca, os botões 1 a 6, Start e Coin."),
        (25.0, 28.0, "And the buttons that accept and go back in the menus.",
         "E os botões que aceitam e voltam nos menus."),
        (28.2, 33.0, "Saved as player 1: every emulator and the frontend use it.",
         "Salvo como jogador 1: todo emulador e o frontend usam."),
    ]},
    {"clip": "s4b_buttons.mkv", "start": 33.07, "end": 52.7, "chapter": ("8BitDo joypad", "Joypad 8BitDo"), "subs": [
        (0.2, 4.0, "Player 2: an 8BitDo Ultimate 2. Hold a button on its card.",
         "Jogador 2: um 8BitDo Ultimate 2. Segure um botão no cartão dele."),
        (4.2, 8.9, "This time a joypad, drawn as an Xbox controller.",
         "Desta vez um joypad, desenhado como controle de Xbox."),
        (9.1, 14.5, "FliperOS knows this controller: it keeps its layout; only the menu buttons are asked.",
         "O FliperOS conhece esse controle: o layout fica; só pede os botões dos menus."),
        (14.7, 19.5, "Two players ready: each card shows its controller.",
         "Dois jogadores prontos: cada cartão mostra o seu controle."),
    ]},
    {"clip": "s4b_buttons.mkv", "start": 52.7, "end": 81.0, "chapter": ("Test controller", "Testar o controle"),
     "subs": [
        (0.2, 3.0, "Test controller: every button, stick and trigger lights up live.",
         "Test controller: cada botão, analógico e gatilho acende ao vivo."),
        (3.2, 8.9, "The 8BitDo as an Xbox pad: A, B, X, Y, the bumpers, and the triggers fill up.",
         "O 8BitDo como Xbox: A, B, X, Y, os ombros, e os gatilhos enchem."),
        (9.1, 13.5, "The sticks move the dots. Hold Start to leave.",
         "Os analógicos movem as bolinhas. Segure Start para sair."),
        (13.7, 19.0, "The panel of player 1 has its own test.",
         "O painel do jogador 1 tem o teste dele."),
        (19.2, 28.1, "The stick, buttons 1 to 6, Coin and Start, each in its place.",
         "A alavanca, os botões 1 a 6, Coin e Start, cada um no seu lugar."),
    ]},
    {"clip": "s4b_buttons.mkv", "start": 81.0, "chapter": ("Buttons layout", "Layout dos botões"), "subs": [
        (0.2, 5.5, "Buttons layout: where the buttons of 1 to 5-button games go on the panel.",
         "Buttons layout: onde ficam no painel os botões dos jogos de 1 a 5 botões."),
        (5.7, 10.8, "Here 3-button games use the bottom row, in GroovyMAME, RetroArch and more.",
         "Aqui os jogos de 3 botões usam a fileira de baixo, no GroovyMAME, no RetroArch e outros."),
    ]},
]
