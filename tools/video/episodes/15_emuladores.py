# EP 15: Setup > Games > Emulators & Games, gravado no tubo do gabinete
# (tube/ferec.sh + tube/ep15-a.txt): a lista dos emuladores, o que ja vem na
# imagem e o que se instala pela rede. So olhando: Enter instalaria ou
# atualizaria. Os campos estao explicados em 01_instalacao.py; os cortes sao
# as marcas do roteiro +0,6 s. O texto sai de docs/wiki/Emulators.md e
# More-emulators.md.

META = {
    "slug": "emuladores",
    "title": ("Emulators", "Emuladores"),
    "tagline": ("What comes in the image, and what installs itself",
                "O que vem na imagem, e o que se instala"),
    "thumb": ("EMULATORS", "15 in one list", "15 numa lista"),
    "thumb_at": 18.0,
    "short": (1.5, 39.0),
    "music": "Of Far Different Nature - Another Step Back.mp3",
    "music_from": 18.0,
    "description": (
        "Setup > Games > Emulators & Games lists every emulator of FliperOS, with a check on the ones installed: "
        "RetroArch (consoles and arcade), GroovyMAME, HBMAME with Switchres, Odin (Sega Hikaru and Gaelco 3D), "
        "xemu (Sega Chihiro), AnyBOR and OpenBOR (beat 'em ups), Flycast (Dreamcast, Naomi, Atomiswave), PCSX2, "
        "PCSX2x6 (Namco System 246/256), Dolphin (GameCube, Wii, Triforce), Keisho (Sega Model 2 and 3), "
        "Fightcade 2, DuckStation and KOF Final Attack. HBMAME, Odin, Fightcade 2, DuckStation and KOF Final "
        "Attack don't come in the image, to keep the download small: choose one to install it over the network, "
        "or to update it when it is installed. Several also download themselves the first time one of their games "
        "opens.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Emulators",
        "Setup > Games > Emulators & Games lista todos os emuladores do FliperOS, com um sinal nos que estão "
        "instalados: RetroArch (consoles e arcade), GroovyMAME, HBMAME com Switchres, Odin (Sega Hikaru e Gaelco "
        "3D), xemu (Sega Chihiro), AnyBOR e OpenBOR (beat 'em ups), Flycast (Dreamcast, Naomi, Atomiswave), PCSX2, "
        "PCSX2x6 (Namco System 246/256), Dolphin (GameCube, Wii, Triforce), Keisho (Sega Model 2 e 3), Fightcade "
        "2, DuckStation e KOF Final Attack. HBMAME, Odin, Fightcade 2, DuckStation e KOF Final Attack não vêm na "
        "imagem, para o download ficar pequeno: escolha um para instalar pela rede, ou para atualizar quando já "
        "está instalado. Vários também se baixam sozinhos na primeira vez que um jogo deles abre."),
    "tags": ["emulators", "retroarch", "mame", "flycast", "pcsx2", "crt"],
}

BODY = [
    {"clip": "ep15_tube_a.mkv", "start": 1.0, "end": 8.18, "kind": "tube",
     "chapter": ("The list", "A lista"), "subs": [
        (0.3, 3.0, "Setup > Games > Emulators & Games.",
         "Setup > Games > Emulators & Games."),
        (3.2, 7.0, "Every emulator of FliperOS, in one list.",
         "Todos os emuladores do FliperOS, numa lista."),
    ]},
    {"clip": "ep15_tube_a.mkv", "start": 8.18, "end": 28.87, "kind": "tube",
     "chapter": ("In the image", "Na imagem"), "subs": [
        (0.3, 5.0, "RetroArch, GroovyMAME, HBMAME with Switchres...",
         "RetroArch, GroovyMAME, HBMAME com Switchres..."),
        (5.2, 10.4, "Odin for Hikaru, xemu for Chihiro, Flycast for Naomi.",
         "Odin para Hikaru, xemu para Chihiro, Flycast para Naomi."),
        (10.6, 15.6, "PCSX2, PCSX2x6 for Namco 246, Dolphin, OpenBOR...",
         "PCSX2, PCSX2x6 para Namco 246, Dolphin, OpenBOR..."),
        (15.8, 20.5, "The check: installed on this cabinet.",
         "O sinal: instalado neste gabinete."),
    ]},
    {"clip": "ep15_tube_a.mkv", "start": 28.87, "end": 40.7, "kind": "tube",
     "chapter": ("Over the network", "Pela rede"), "subs": [
        (0.3, 4.8, "Some don't come in the image, to keep it small.",
         "Alguns não vêm na imagem, para ela ficar pequena."),
        (5.0, 9.2, "Choose one: it installs over the network.",
         "Escolha um: ele se instala pela rede."),
        (9.4, 11.6, "Nothing installed here: Esc goes back.",
         "Nada instalado aqui: Esc volta."),
    ]},
]
