# EP 23: as animacoes de troca de lista do frontend, gravado no tubo do
# gabinete (tube/ferec.sh + tube/ep23-a.txt): Tab > TRANSITION na vista de
# lista, as cinco (double door, slide, cascade, slot drum, blinds), cada uma
# vista ao passar para o sistema seguinte; a lista volta a cascade (a do
# usuario). Depois VIEW: a tela cheia (mosaic) e a grade (pop), e de volta a
# lista e ao Sega Model 3. Os campos estao explicados em 01_instalacao.py; os
# cortes sao as marcas do roteiro +0,6 s. O texto sai de
# docs/wiki/FliperOS-frontend.md.

META = {
    "slug": "transicoes",
    "title": ("Switch animations", "Animações de troca"),
    "tagline": ("Five ways for a new list to come in, in each view",
                "Cinco jeitos de a lista nova entrar, em cada vista"),
    "thumb": ("15 WAYS", "Switch animations", "Animações de troca"),
    "thumb_at": 50.9,
    "short": (1.0, 53.0),
    "music": "1thermidor226 - c star algebra.mp3",
    "description": (
        "The FliperOS frontend has three views, list, full screen and grid, and each one has five ways for a new "
        "list to come in when you switch systems, picked in Tab > TRANSITION. List: double door, slide, cascade, "
        "slot drum and blinds. Full screen: mosaic, slide, TV, zoom and curtain. Grid: pop, slide, card flip, "
        "falling cards and explosion. The first of each is the default; the choice is kept for each view, and "
        "Start (or Tab > VIEW) switches the view. Before the new list comes in, a ribbon with the systems shows "
        "where you are going and how many games it has. The animations are drawn at the tube's own 320x240, "
        "pixel for pixel.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/FliperOS-frontend",
        "O frontend do FliperOS tem três vistas, lista, tela cheia e grade, e cada uma tem cinco jeitos de a lista "
        "nova entrar quando você troca de sistema, escolhidos em Tab > TRANSITION. Lista: double door, slide, "
        "cascade, slot drum e blinds. Tela cheia: mosaic, slide, TV, zoom e curtain. Grade: pop, slide, card "
        "flip, falling cards e explosion. A primeira de cada é a padrão; a escolha fica guardada para cada vista, "
        "e o Start (ou Tab > VIEW) troca a vista. Antes de a lista nova entrar, uma faixa com os sistemas mostra "
        "para onde você vai e quantos jogos ele tem. As animações são desenhadas nos 320x240 do próprio "
        "tubo, pixel por pixel."),
    "tags": ["frontend", "animation", "transitions", "crt", "arcade", "retrogaming"],
}

BODY = [
    {"clip": "ep23_tube_a.mkv", "start": 1.0, "end": 13.29, "kind": "tube",
     "chapter": ("Tab > TRANSITION", "Tab > TRANSITION"), "subs": [
        (0.3, 5.9, "Tab > TRANSITION: how a new list comes in.",
         "Tab > TRANSITION: como a lista nova entra."),
        (6.1, 12.1, "Double door. First the ribbon with the systems...",
         "Double door. Primeiro a faixa com os sistemas..."),
    ]},
    {"clip": "ep23_tube_a.mkv", "start": 13.29, "end": 53.7, "kind": "tube",
     "chapter": ("Five in the list", "Cinco na lista"), "subs": [
        (0.3, 9.9, "Slide.", "Slide."),
        (10.1, 20.0, "Cascade.", "Cascade."),
        (20.2, 30.1, "Slot drum.", "Slot drum."),
        (30.3, 40.2, "Blinds.", "Blinds."),
    ]},
    {"clip": "ep23_tube_a.mkv", "start": 53.7, "end": 86.4, "kind": "tube",
     "chapter": ("Full screen and grid", "Tela cheia e grade"), "subs": [
        (0.3, 6.3, "Each view keeps its own choice.",
         "Cada vista guarda a sua escolha."),
        (6.5, 18.9, "Full screen: mosaic, slide, TV, zoom, curtain.",
         "Tela cheia: mosaic, slide, TV, zoom, curtain."),
        (19.1, 32.5, "Grid: pop, slide, card flip, falling cards, explosion.",
         "Grade: pop, slide, card flip, falling cards, explosion."),
    ]},
    {"clip": "ep23_tube_a.mkv", "start": 86.4, "end": 98.0, "kind": "tube",
     "chapter": ("Crisp on the tube", "Nítido no tubo"), "subs": [
        (0.3, 6.0, "Back to the list. Start also switches the view.",
         "De volta à lista. O Start também troca a vista."),
        (6.2, 11.4, "Drawn at the tube's own 320x240.",
         "Desenhadas nos 320x240 do próprio tubo."),
    ]},
]
