# EP 30: o painel web, gravado num celular (412x892) pelo render.sh webtab 30
# IP (tools/video/web/ep30.py, por um tunel ssh no localhost do container).
# So olha: entra, o Frontend (o gabinete desenhado, os sistemas, a busca e a
# ficha do Daytona USA 2 no Model 3), a Library (resumo, ROM filter, Files) e o
# System (o Setup inteiro e o Status). Nao abre jogo nem muda ajuste. Marcas
# (clips/ep30_web.marks): frontend 3,47; systems 6,51; games 12,49; sheet
# 17,88; library 29,99; romfilter 36,69; files 43,11; setup 47,47; status
# 52,23; back 63,20; fim 65,71. Os campos estao explicados em
# 01_instalacao.py; kind "web" e o celular no meio da tela. O texto sai de
# docs/wiki/Web-panel*.md.
# As marcas vem depois do toque: a tela troca uns 0,8 s antes (os cortes ja
# descontam).

META = {
    "slug": "painel",
    "title": ("The web panel", "O painel web"),
    "tagline": ("The cabinet from your phone: games, library and system",
                "O gabinete pelo celular: jogos, biblioteca e sistema"),
    "thumb": ("WEB PANEL", "The cabinet from your phone", "O gabinete pelo celular"),
    "thumb_at": 21.0,
    "thumb_crop": 0.0,
    "short": (3.4, 59.4),
    "music": "Of Far Different Nature - 1 Minute DnB.mp3",
    "description": (
        "Open http://fliperos.local in a browser on the same network (or the cabinet's IP) and sign in with the "
        "fliperos user: the password is the same as SSH and the network share. Nothing to install on the phone. "
        "Frontend shows the cabinet drawn with what is on the tube, the systems and their games, with search, "
        "filters, favourites and each game's pictures, history and buttons; Play opens it on the tube. Library "
        "is where games, BIOS and art come in: Install, Downloads, the MAME ROM filter, Art and Files, to copy "
        "through the browser. System has the whole Setup, Status (the video mode with its modeline, CPU, GPU, "
        "temperatures, disks, network), logs, RetroAchievements, cloud backup, a terminal and lab mode. "
        "The Live area (the tube in the browser and OBS) has its own episode.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Web-panel",
        "Abra http://fliperos.local num navegador da mesma rede (ou o IP do gabinete) e entre com o usuário "
        "fliperos: a senha é a mesma do SSH e do compartilhamento de rede. Nada a instalar no celular. Frontend "
        "mostra o gabinete desenhado com o que está no tubo, os sistemas e os jogos, com busca, filtros, "
        "favoritos e as imagens, a história e os botões de cada jogo; o Play abre ele no tubo. Library é por "
        "onde entram jogos, BIOS e artes: Install, Downloads, o filtro de ROMs do MAME, Art e Files, para copiar "
        "pelo navegador. System tem o Setup inteiro, o Status (o modo de vídeo com a modeline, CPU, GPU, "
        "temperaturas, discos, rede), os logs, o RetroAchievements, o backup na nuvem, um terminal e o modo lab. "
        "A área Live (o tubo no navegador e o OBS) tem um episódio só dela."),
    "tags": ["web panel", "phone", "remote", "crt", "15khz", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "ep30_web.mkv", "start": 0.0, "end": 17.88, "kind": "web",
     "chapter": ("Frontend", "Frontend"), "subs": [
        (0.3, 3.4, "http://fliperos.local, from any phone on the network.",
         "http://fliperos.local, de qualquer celular da rede."),
        (3.6, 6.4, "The cabinet drawn, with what is on the tube right now.",
         "O gabinete desenhado, com o que está no tubo agora."),
        (6.6, 12.3, "The systems, each with its games.",
         "Os sistemas, cada um com os seus jogos."),
        (12.5, 17.6, "Search, filters and favourites, like on the cabinet.",
         "Busca, filtros e favoritos, como no gabinete."),
    ]},
    {"clip": "ep30_web.mkv", "start": 17.88, "end": 29.2, "kind": "web",
     "chapter": ("The game", "O jogo"), "subs": [
        (0.3, 5.6, "Each game: its pictures, controls and buttons. Play opens it on the tube.",
         "Cada jogo: as imagens, os controles e os botões. O Play abre ele no tubo."),
        (5.8, 11.0, "How many times it was played, and its file.",
         "Quantas vezes foi jogado, e o arquivo dele."),
    ]},
    {"clip": "ep30_web.mkv", "start": 29.2, "end": 46.7, "kind": "web",
     "chapter": ("Library", "Biblioteca"), "subs": [
        (0.3, 6.5, "Library: how games, BIOS and art come in.",
         "Library: por onde entram jogos, BIOS e artes."),
        (7.0, 13.0, "The ROM filter: only the MAME games that suit your cabinet.",
         "O filtro de ROMs: só os jogos do MAME que servem ao seu gabinete."),
        (13.3, 17.3, "Files: copy games through the browser.",
         "Files: copie jogos pelo navegador."),
    ]},
    {"clip": "ep30_web.mkv", "start": 46.7, "end": 65.4, "kind": "web",
     "chapter": ("System", "Sistema"), "subs": [
        (0.3, 4.6, "The whole Setup, from the phone.",
         "O Setup inteiro, pelo celular."),
        (5.1, 10.6, "Status: the video mode on the tube, at 15 kHz.",
         "Status: o modo de vídeo no tubo, em 15 kHz."),
        (10.8, 15.6, "CPU, GPU, temperatures, disks and network.",
         "CPU, GPU, temperaturas, discos e rede."),
        (15.8, 17.7, "Nothing to install on the phone.",
         "Nada a instalar no celular."),
    ]},
]
