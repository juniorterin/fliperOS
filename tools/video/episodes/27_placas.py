# EP 27: as placas de video. Duas partes:
#   ep27_tube_a.mkv  o Video driver de verdade na AMD R7 240 do gabinete
#                    (tube/ferec.sh + tube/ep27-a.txt, aberto pelo painel web:
#                    so os lados, Esc no fim, nada muda);
#   s6_nvidia.mkv    o mesmo Video Setup numa NVIDIA GTX 980 Ti, que o
#                    gabinete nao tem: a cena tools/video/scenes/s6_nvidia.py
#                    (render.sh scenes s6_nvidia), com as telas e os textos do
#                    Setup (Video driver, Compare the two, o teste de
#                    resolucao baixa que acha 7,7 MHz, como a 980 Ti no tubo).
# A Intel fica nas legendas e na descricao. Os campos estao explicados em
# 01_instalacao.py; no tubo os cortes sao as marcas +0,6 s, na cena as marcas
# que ela imprime. O texto sai de docs/wiki/Video-cards*.md.

META = {
    "slug": "placas",
    "title": ("AMD, NVIDIA and Intel at 15 kHz", "AMD, NVIDIA e Intel em 15 kHz"),
    "tagline": ("Which video card gives native resolutions on the tube, and how the Setup finds out",
                "Qual placa de vídeo dá resolução nativa no tubo, e como o Setup descobre"),
    "thumb": ("DOTCLOCK", "Video cards", "Placas de vídeo"),
    "thumb_at": 64.0,
    "short": (18.4, 75.2),
    "music": "Of Far Different Nature - Another Step Back.mp3",
    "description": (
        "What sets video cards apart on a 15 kHz CRT is the dotclock: a 320x240 game needs about 6.5 MHz. A card "
        "that makes it shows each game at its native resolution; one that doesn't uses a super resolution (the "
        "same lines, the width multiplied), almost the same on a tube. AMD Radeon HD 2000 to R9 300 are native "
        "(recommended): Setup > Video Setup > Video driver picks radeon (tested on the CRT) or amdgpu (Vulkan). "
        "NVIDIA GeForce 8 to GTX 900 run on nouveau with FliperOS's patch, and the Low resolutions test shows "
        "grids from 320x240 up to find the card's lowest clock (on a GTX 980 Ti it settles on 7.7 MHz); NVIDIA's own driver is "
        "one choice away, with full 3D speed. Intel integrated graphics use super resolution through the "
        "motherboard's VGA, with a 1280x240 progressive mode for the menus. In this video the AMD screen is "
        "recorded on our cabinet's R7 240; the NVIDIA one is the Setup's own screens, simulated (no NVIDIA "
        "card in this cabinet).\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Video-cards",
        "O que separa as placas de vídeo num CRT de 15 kHz é o dotclock: um jogo de 320x240 pede uns 6,5 MHz. "
        "Uma placa que gera isso mostra cada jogo na resolução nativa; uma que não gera usa uma super resolução "
        "(as mesmas linhas, a largura multiplicada), quase igual no tubo. As AMD Radeon HD 2000 a R9 300 são "
        "nativas (recomendadas): Setup > Video Setup > Video driver escolhe o radeon (testado no CRT) ou o "
        "amdgpu (Vulkan). As NVIDIA GeForce 8 a GTX 900 rodam no nouveau com o patch do FliperOS, e o teste Low "
        "resolutions mostra grades a partir de 320x240 para achar o menor clock da placa (numa GTX 980 Ti ele fica em "
        "7,7 MHz); o driver da própria NVIDIA fica a uma escolha, com o 3D na velocidade total. As Intel "
        "integradas usam super resolução pelo VGA da placa-mãe, com um modo 1280x240 progressivo para os menus. "
        "Neste vídeo a tela da AMD é gravada na R7 240 do nosso gabinete; a da NVIDIA são as telas do próprio "
        "Setup, simuladas (este gabinete não tem placa NVIDIA)."),
    "tags": ["video card", "amd", "nvidia", "intel", "15khz", "crt", "nouveau"],
}

BODY = [
    {"clip": "ep27_tube_a.mkv", "start": 1.0, "end": 18.4, "kind": "tube",
     "chapter": ("AMD: radeon or amdgpu", "AMD: radeon ou amdgpu"), "subs": [
        (0.3, 5.0, "The dotclock: a 320x240 game needs about 6.5 MHz.",
         "O dotclock: um jogo de 320x240 pede uns 6,5 MHz."),
        (5.2, 9.6, "AMD Radeons make it: native. radeon was tested on the CRT...",
         "As Radeon da AMD geram: nativo. O radeon foi testado no CRT..."),
        (9.8, 17.2, "...amdgpu adds Vulkan. Esc: nothing changes.",
         "...o amdgpu traz o Vulkan. Esc: nada muda."),
    ]},
    {"clip": "s6_nvidia.mkv", "start": 0.0, "end": 31.6,
     "chapter": ("NVIDIA: nouveau or NVIDIA's driver", "NVIDIA: nouveau ou o driver dela"), "subs": [
        (0.3, 6.4, "An NVIDIA card (simulated): two more items.",
         "Uma NVIDIA (simulada): dois itens a mais."),
        (6.6, 14.4, "nouveau, with FliperOS's patch, or NVIDIA's own driver.",
         "O nouveau, com o patch do FliperOS, ou o driver da própria NVIDIA."),
        (14.6, 22.4, "nouveau: every program changes resolution.",
         "nouveau: todo programa troca de resolução."),
        (22.6, 31.2, "NVIDIA's driver: full 3D, low widths only in Xorg.",
         "Driver da NVIDIA: 3D total, larguras baixas só no Xorg."),
    ]},
    {"clip": "s6_nvidia.mkv", "start": 31.6, "end": 57.8,
     "chapter": ("The low resolution test", "O teste de resolução baixa"), "subs": [
        (0.3, 5.4, "Low resolutions: each card has its lowest clock.",
         "Low resolutions: cada placa tem o seu menor clock."),
        (5.6, 11.4, "320x240 at 6.5 MHz: black on this card.",
         "320x240 a 6,5 MHz: preto nesta placa."),
        (11.6, 18.6, "384x240 at 7.8 MHz: a grid. Seen.",
         "384x240 a 7,8 MHz: a grade aparece."),
        (18.8, 22.4, "Narrower games at double width: the same picture on a CRT.",
         "Jogos mais estreitos em largura dobrada: a mesma imagem no CRT."),
        (22.6, 26.0, "Intel: super resolution, through the motherboard's VGA.",
         "Intel: super resolução, pelo VGA da placa-mãe."),
    ]},
]
