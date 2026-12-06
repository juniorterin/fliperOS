# EP 26: link e party na rede local. Precisa de varios gabinetes na mesma
# rede, e so ha um: o clipe e o frontend de verdade com a rede de mentira do
# tools/video/frontend_motion.py (cenario "lan": CABINET-A e B numa sala de
# Daytona USA, CABINET-F com um party de X-Men, C e D numa festa do Tournament
# Battle que ja comecou), em tempo virtual:
#   python3 -I tools/video/frontend_motion.py .shots/video/clips lan --clip
# (no Docker fliperos-video), e o frontend-lan.mkv vira ep26_lan.mkv.
# Os tempos sao os do cenario: o aviso 0,6; o menu do Daytona 3,4; JOIN LINK
# 6,0; NEW LINK 10,0; entra 14,6; X-Men 17,0; JOIN PARTY 19,4; as setas 22,4;
# Tournament Battle 31,0; STARTED 35,0; fim 40,0. Os campos estao explicados
# em 01_instalacao.py. O texto sai de docs/wiki/Linked-cabinets.md e
# docs/wiki/Net-play.md.

META = {
    "slug": "rede",
    "title": ("Link and party on the network", "Link e party na rede"),
    "tagline": ("Several cabinets on the same cable: linked races and games with more players",
                "Vários gabinetes no mesmo cabo: corridas em link e jogos com mais jogadores"),
    "thumb": ("LAN PARTY", "Link and party", "Link e party"),
    "thumb_at": 21.0,
    "short": (0.0, 40.0),
    "music": "Joth - Black Diamond.mp3",
    "description": (
        "Cabinets on the same local network (network cable only, never Wi-Fi) find each other, each with its own "
        "name. The FliperOS frontend does link play for six games on its own: Daytona USA, Scud Race, Daytona USA "
        "2, Dirt Devils, Club Kart: European Session and the Super Street Fighter II Tournament Battle. A green "
        "globe marks them, the game menu offers LINK PLAY or JOIN LINK, and a waiting room starts the machines in "
        "the right order with the right NVRAM. Games with more players than a cabinet has controls get PARTY PLAY: "
        "RetroArch's net play cores (X-Men's four players on two cabinets of two controls), Flycast's NAOMI and "
        "Atomiswave games over GGPO, every MAME game of GroovyMAME in lockstep, and Dolphin. Each cabinet takes as "
        "many players as it has controls; down on the tile picks fewer. When another cabinet opens a game, a bell "
        "says CABINET-A IS PLAYING. This video runs the real frontend with a simulated network of cabinets.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Linked-cabinets\n"
        "https://github.com/juniorterin/fliperOS/wiki/Net-play",
        "Os gabinetes da mesma rede local (só pelo cabo, nunca pelo Wi-Fi) se acham, cada um com o seu nome. O "
        "frontend do FliperOS faz o link sozinho em seis jogos: Daytona USA, Scud Race, Daytona USA 2, Dirt "
        "Devils, Club Kart: European Session e o Super Street Fighter II Tournament Battle. Um globo verde marca "
        "esses jogos, o menu do jogo oferece LINK PLAY ou JOIN LINK, e uma sala de espera liga as máquinas na "
        "ordem certa com a NVRAM certa. Jogos com mais jogadores do que o gabinete tem controles ganham o PARTY "
        "PLAY: os cores de net play do RetroArch (os quatro jogadores do X-Men em dois gabinetes de dois "
        "controles), os jogos de NAOMI e Atomiswave do Flycast pelo GGPO, todo jogo de MAME do GroovyMAME em "
        "lockstep, e o Dolphin. Cada gabinete pega tantos jogadores quantos controles tem; para baixo no botão "
        "escolhe menos. Quando outro gabinete abre um jogo, um sininho avisa CABINET-A IS PLAYING. Este vídeo "
        "roda o frontend de verdade com uma rede de gabinetes simulada."),
    "tags": ["link", "lan", "net play", "daytona usa", "multiplayer", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "ep26_lan.mkv", "start": 0.0, "end": 16.4,
     "chapter": ("Linked cabinets", "Gabinetes em link"), "subs": [
        (0.3, 3.2, "Another cabinet opened a game: the bell says who.",
         "Outro gabinete abriu um jogo: o sininho diz quem."),
        (3.4, 9.8, "Daytona USA: JOIN LINK, the room of CABINET-A.",
         "Daytona USA: JOIN LINK, a sala do CABINET-A."),
        (10.0, 14.4, "Or NEW LINK, a room of your own.", "Ou NEW LINK, uma sala sua."),
        (14.6, 16.2, "Network cable only.", "Só pelo cabo de rede."),
    ]},
    {"clip": "ep26_lan.mkv", "start": 16.4, "end": 30.4,
     "chapter": ("Party", "Party"), "subs": [
        (0.3, 5.8, "X-Men has 4 players; this cabinet has 2 controls.",
         "O X-Men tem 4 jogadores; este gabinete tem 2 controles."),
        (6.0, 10.8, "JOIN PARTY takes the free players.",
         "O JOIN PARTY pega os jogadores livres."),
        (11.0, 13.8, "Down: how many this cabinet gives.",
         "Para baixo: quantos este gabinete dá."),
    ]},
    {"clip": "ep26_lan.mkv", "start": 30.4, "end": 40.0,
     "chapter": ("Every emulator", "Todo emulador"), "subs": [
        (0.3, 4.4, "RetroArch, Flycast GGPO, GroovyMAME, Dolphin.",
         "RetroArch, Flycast GGPO, GroovyMAME, Dolphin."),
        (4.6, 9.4, "A party that already started says so.",
         "Uma festa que já começou avisa."),
    ]},
]
