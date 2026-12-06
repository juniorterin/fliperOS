# EP 28: o modo lab, ajuda de longe. O modo lab nao e ligado no gabinete para
# o video (o endereco da um terminal root a quem o tiver, e o video e
# publico): o clipe e a cena tools/video/scenes/s7_lab.py (render.sh scenes
# s7_lab), com as telas e os textos do Setup e um endereco de mentira no
# formato do Cloudflare Quick Tunnel. Marcas da cena: menu 2,13; pergunta
# 6,13; liga 15,37; endereco 20,97; desliga 31,10; fim 42,87. Os campos estao
# explicados em 01_instalacao.py. O texto sai de docs/wiki/Remote-access.md.

META = {
    "slug": "lab",
    "title": ("Lab mode: help from far away", "Modo lab: ajuda de longe"),
    "tagline": ("A temporary internet address to the cabinet, for someone helping you",
                "Um endereço temporário da internet para o gabinete, para quem está ajudando"),
    "thumb": ("LAB MODE", "Help from far away", "Ajuda de longe"),
    "thumb_at": 24.0,
    "short": (0.0, 42.9),
    "music": "vandalorum - soft gurl.mp3",
    "description": (
        "Setup > System > Lab mode (or the web panel's System > Lab mode) gives the cabinet's web panel a "
        "temporary internet address, so someone far away can help, like a FliperOS developer looking at a "
        "problem. Whoever opens it gets into the panel without your password: status, logs, files, screenshots "
        "and a root terminal, so send it only to someone you trust. Nothing changes on your router: the cabinet "
        "opens the connection itself, through a Cloudflare Quick Tunnel (no account; cloudflared, about 40 MB, "
        "is downloaded the first time). It ends by itself after 4 hours, when the cabinet powers off, or with "
        "Turn off, and then the address stops working. This video shows the Setup's own screens with a sample "
        "address: lab mode was not turned on for a public video.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Remote-access",
        "Setup > System > Lab mode (ou System > Lab mode no painel web) dá ao painel web do gabinete um endereço "
        "temporário na internet, para alguém de longe ajudar, como um desenvolvedor do FliperOS olhando um "
        "problema. Quem abre entra no painel sem a sua senha: estado, logs, arquivos, capturas de tela e um "
        "terminal root, então mande só para quem você confia. Nada muda no seu roteador: o próprio gabinete abre "
        "a conexão, por um Cloudflare Quick Tunnel (sem conta; o cloudflared, uns 40 MB, é baixado na primeira "
        "vez). Ele acaba sozinho depois de 4 horas, quando o gabinete desliga, ou com Turn off, e aí o endereço "
        "para de funcionar. Este vídeo mostra as telas do próprio Setup com um endereço de exemplo: o modo lab "
        "não foi ligado para um vídeo público."),
    "tags": ["remote help", "support", "web panel", "cloudflare", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "s7_lab.mkv", "start": 0.0, "end": 15.37,
     "chapter": ("Setup > System > Lab mode", "Setup > System > Lab mode"), "subs": [
        (0.3, 5.8, "Lab mode: help from someone far away.",
         "Modo lab: ajuda de alguém de longe."),
        (6.2, 14.9, "Whoever has the address gets a root terminal: only someone you trust.",
         "Quem tem o endereço ganha um terminal root: só para quem você confia."),
    ]},
    {"clip": "s7_lab.mkv", "start": 15.37, "end": 31.1,
     "chapter": ("The address", "O endereço"), "subs": [
        (0.3, 5.4, "The cabinet opens the tunnel: nothing to set on the router.",
         "O gabinete abre o túnel: nada a mudar no roteador."),
        (5.6, 15.4, "An address to send (this one is a sample). The panel has a Copy button.",
         "Um endereço para mandar (este é de exemplo). O painel tem o botão Copy."),
    ]},
    {"clip": "s7_lab.mkv", "start": 31.1, "end": 42.87,
     "chapter": ("Turn off", "Desligar"), "subs": [
        (0.3, 6.6, "It ends after 4 hours, at power off, or here.",
         "Acaba depois de 4 horas, ao desligar, ou aqui."),
        (6.8, 11.4, "Then the address stops working.",
         "Aí o endereço para de funcionar."),
    ]},
]
