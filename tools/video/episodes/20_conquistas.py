# EP 20: o menu do FliperOS e o RetroAchievements, gravado no tubo do gabinete
# (tube/ferec.sh + tube/ep20-a.txt): todos os itens do menu (so de passagem,
# sem Enter), e a tela do RetroAchievements com a conta (Achievements,
# Hardcore mode, Web API key, Change account, Sign out so por cima). A conta
# aparece: o usuario deixou (2026-12-06). Os campos estao explicados em
# 01_instalacao.py; os cortes sao as marcas do roteiro +0,6 s. O texto sai de
# docs/wiki/RetroAchievements.md e Installed-system.md.

META = {
    "slug": "conquistas",
    "title": ("RetroAchievements and the menu", "RetroAchievements e o menu"),
    "tagline": ("Achievements in classic games, one sign-in for every emulator",
                "Conquistas nos jogos clássicos, uma conta para todos os emuladores"),
    "thumb": ("TROPHIES", "RetroAchievements", "RetroAchievements"),
    "thumb_at": 22.0,
    "short": (1.0, 42.0),
    "music": "BoxCat Games - Mission.mp3",
    "description": (
        "The FliperOS menu is where a cabinet starts: Start frontend (the game list), Start Matchmaker (play "
        "online), Start desktop (LXDE, for a mouse and a keyboard), RetroAchievements, Setup, Exit to shell and "
        "Shutdown / Reboot. RetroAchievements gives achievements to classic games: sign in once (the account is "
        "free at retroachievements.org; only the login key is saved, never the password) and RetroArch, "
        "DuckStation, PCSX2, Dolphin and Flycast use it from the next game on. The screen turns the achievements "
        "and the hardcore mode (no save states, rewind or cheats) on and off, changes or signs out the account, "
        "and takes the Web API key, pasted in the web panel, for the yellow trophy with 3/24 in the game list. "
        "Each unlock shows over the game for 5 seconds, in a bar that follows the game's frame.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/RetroAchievements",
        "O menu do FliperOS é onde o gabinete começa: Start frontend (a lista de jogos), Start Matchmaker (jogar "
        "online), Start desktop (o LXDE, para mouse e teclado), RetroAchievements, Setup, Exit to shell e "
        "Shutdown / Reboot. O RetroAchievements dá conquistas aos jogos clássicos: entre uma vez (a conta é de "
        "graça em retroachievements.org; só a chave de login fica salva, nunca a senha) e RetroArch, "
        "DuckStation, PCSX2, Dolphin e Flycast usam a conta a partir do próximo jogo. A tela liga e desliga as "
        "conquistas e o modo hardcore (sem save state, rewind nem cheats), troca ou tira a conta, e recebe a "
        "Web API key, colada no painel web, para o troféu amarelo com 3/24 na lista de jogos. Cada conquista "
        "aparece por cima do jogo por 5 segundos, numa barra que segue a moldura do jogo."),
    "tags": ["retroachievements", "achievements", "retroarch", "duckstation", "pcsx2", "crt"],
}

BODY = [
    {"clip": "ep20_tube_a.mkv", "start": 1.0, "end": 21.22, "kind": "tube",
     "chapter": ("The FliperOS menu", "O menu do FliperOS"), "subs": [
        (0.2, 3.4, "The FliperOS menu: the frontend, or the Matchmaker.",
         "O menu do FliperOS: o frontend, ou o Matchmaker."),
        (3.5, 6.0, "The desktop, for a mouse and a keyboard.",
         "O desktop, para mouse e teclado."),
        (8.6, 13.5, "Setup, the shell, and power off.",
         "Setup, o shell, e desligar."),
        (13.7, 19.9, "RetroAchievements: achievements in classic games.",
         "RetroAchievements: conquistas nos jogos clássicos."),
    ]},
    {"clip": "ep20_tube_a.mkv", "start": 21.22, "end": 29.88, "kind": "tube",
     "chapter": ("Signed in", "A conta"), "subs": [
        (0.3, 4.7, "One sign-in for RetroArch, DuckStation, PCSX2, Dolphin, Flycast.",
         "Uma conta para RetroArch, DuckStation, PCSX2, Dolphin, Flycast."),
        (4.9, 8.5, "Hardcore mode: no save states, rewind or cheats.",
         "Modo hardcore: sem save state, rewind nem cheats."),
    ]},
    {"clip": "ep20_tube_a.mkv", "start": 29.88, "end": 44.79, "kind": "tube",
     "chapter": ("Trophies in the list", "Troféus na lista"), "subs": [
        (0.3, 3.9, "Web API key: a trophy with 3/24 in the game list.",
         "Web API key: um troféu com 3/24 na lista de jogos."),
        (4.1, 7.6, "Change the account, or sign out.",
         "Troque a conta, ou saia dela."),
        (7.8, 11.6, "Only the login key is saved, never the password.",
         "Só a chave de login fica salva, nunca a senha."),
        (11.8, 14.7, "Each unlock shows over the game, in a bar.",
         "Cada conquista aparece por cima do jogo, numa barra."),
    ]},
]
