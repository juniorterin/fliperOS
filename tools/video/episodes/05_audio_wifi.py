# EP 05: o Audio Setup, os sons do menu e o Wi-Fi (a cena s3c_audio_network,
# as telas de screens/setup-menu.sh e screens/sounds.sh no Setup grafico). Os
# campos estao explicados em 01_instalacao.py. Os cortes seguem as marcas que
# a cena imprime.

META = {
    "slug": "audio-wifi",
    "title": ("Audio and Wi-Fi", "Áudio e Wi-Fi"),
    "tagline": ("The sound card, the menu sounds and the Wi-Fi, all with the controller",
                "A placa de som, os sons do menu e o Wi-Fi, tudo pelo controle"),
    "thumb": ("AUDIO + WI-FI", "Sound card, menu sounds, Wi-Fi", "Placa de som, sons do menu, Wi-Fi"),
    "thumb_at": 69.0,
    "short": (24.5, 80.0),
    "music": "Kaazoom - Looking For A Way Back.mp3",
    "description": (
        "Setup > Audio Setup: the sound card every emulator plays through (there is no sound server, everything "
        "goes straight to ALSA), the volume, Stereo or Mono for a cabinet with a single speaker, AlsaMixer, "
        "GroovyMAME's audio latency and a test sound. Menu sounds has six events (browse, enter, back, open "
        "game, close game and the alert), each with its own file (WAV, OGG, MP3 or FLAC from the sounds folder) "
        "and its own volume, shared with the FliperOS frontend. Setup > Network Setup: the cable connects by "
        "itself; Wi-Fi lists the networks in range and the password is typed on the on-screen keyboard, with "
        "the arrows and button 1. Once connected, it checks for a FliperOS update right away.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Setup-Audio-and-Network",
        "Setup > Audio Setup: a placa de som por onde todo emulador toca (não há servidor de som, tudo vai "
        "direto ao ALSA), o volume, Stereo ou Mono para o gabinete de um alto-falante só, o AlsaMixer, a "
        "latência de áudio do GroovyMAME e um som de teste. O Menu sounds tem seis eventos (andar, entrar, "
        "voltar, abrir o jogo, fechar o jogo e o alerta), cada um com o seu arquivo (WAV, OGG, MP3 ou FLAC da "
        "pasta de sons) e o seu volume, os mesmos do frontend do FliperOS. Setup > Network Setup: o cabo "
        "conecta sozinho; o Wi-Fi lista as redes ao alcance e a senha se digita no teclado na tela, com as "
        "setas e o botão 1. Conectado, ele já procura um update do FliperOS."),
    "tags": ["audio", "wifi", "menusounds", "crt", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "s3c_audio_network.mkv", "start": 0.0, "end": 22.7, "chapter": ("Audio Setup", "Audio Setup"),
     "subs": [
        (0.3, 2.5, "Setup > Audio Setup: the sound of the cabinet.", "Setup > Audio Setup: o som do gabinete."),
        (2.6, 7.6, "Default card: the sound card every emulator plays through.",
         "Default card: a placa de som por onde todo emulador toca."),
        (7.8, 13.6, "Volume, typed on the on-screen keyboard: the arrows and button 1.",
         "Volume, digitado no teclado na tela: as setas e o botão 1."),
        (13.8, 20.0, "Stereo or mono: Mono plays the same sound on both sides, for a single speaker.",
         "Stereo or mono: o Mono toca o mesmo som nos dois lados, para um alto-falante só."),
        (20.1, 22.6, "No sound server: this card and volume count for every emulator.",
         "Sem servidor de som: esta placa e este volume valem para todo emulador."),
    ]},
    {"clip": "s3c_audio_network.mkv", "start": 22.7, "end": 53.57, "chapter": ("Menu sounds", "Sons do menu"),
     "subs": [
        (0.2, 7.3, "Menu sounds: six events, each with its own sound and volume.",
         "Menu sounds: seis eventos, cada um com o seu som e o seu volume."),
        (7.5, 11.0, "Open game: Play hears the sound FliperOS comes with.",
         "Open game: o Play toca o som que vem com o FliperOS."),
        (11.2, 17.5, "Sound file: any WAV, OGG, MP3 or FLAC from the sounds folder.",
         "Sound file: qualquer WAV, OGG, MP3 ou FLAC da pasta de sons."),
        (17.7, 25.0, "Its own volume, and Play to hear it.", "O volume dele, e o Play para ouvir."),
        (25.2, 30.8, "The FliperOS frontend uses these same sounds.",
         "O frontend do FliperOS usa esses mesmos sons."),
    ]},
    {"clip": "s3c_audio_network.mkv", "start": 53.57, "chapter": ("Wi-Fi", "Wi-Fi"), "subs": [
        (0.2, 4.3, "Network Setup: the network cable connects by itself.",
         "Network Setup: o cabo de rede conecta sozinho."),
        (4.5, 7.0, "Connect to a Wi-Fi network: the ones in range, with their signal.",
         "Connect to a Wi-Fi network: as redes ao alcance, com o sinal."),
        (7.2, 13.5, "The password on the on-screen keyboard: arrows, button 1, SHIFT for capitals.",
         "A senha no teclado na tela: setas, botão 1, SHIFT para maiúsculas."),
        (13.7, 16.2, "SHOW shows what was typed.", "SHOW mostra o que foi digitado."),
        (16.4, 22.3, "Connected: it checks for a FliperOS update right away.",
         "Conectado: ele já procura um update do FliperOS."),
        (22.5, 29.4, "Network status: the connections and the IP of the cabinet.",
         "Network status: as conexões e o IP do gabinete."),
    ]},
]
