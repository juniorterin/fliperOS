# EP 18: Setup > Games > Scraper, gravado no tubo do gabinete (tube/ferec.sh +
# tube/ep18-a.txt): os itens do Scraper e a lista de sistemas do Scrape the
# games, so olhando (Enter comecaria a baixar). Os campos estao explicados em
# 01_instalacao.py; os cortes sao as marcas do roteiro +0,6 s. O texto sai de
# docs/wiki/Scraper.md.

META = {
    "slug": "scraper",
    "title": ("Scraper", "Scraper"),
    "tagline": ("Covers, logos, videos and texts for every game",
                "Capas, logos, vídeos e textos de cada jogo"),
    "thumb": ("SCRAPER", "Art for every game", "Arte para cada jogo"),
    "thumb_at": 27.0,
    "short": (1.0, 44.0),
    "music": "Chance de la Soul - Nananeigh.mp3",
    "description": (
        "The art of your games: covers, screenshots, logos, marquees, videos and descriptions. Most of it arrives "
        "by itself: the FliperOS frontend fetches what a game lacks when the cursor stays on it, and the Auto "
        "scrape service keeps fetching in the background. Setup > Games > Scraper fetches it all at once: Scrape "
        "the games (no account; the Arcade Database for arcade, libretro-thumbnails for consoles), per system or "
        "all of them; Scrape with a site (Skyscraper, with the site you pick, and lists for Attract-Mode Plus, "
        "ES-DE and Pegasus); and Art packs by torrent, the logos and videos of only the arcade games you have. "
        "The art goes to ~/media, where every frontend reads it.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Scraper",
        "A arte dos seus jogos: capas, telas, logos, marquees, vídeos e descrições. Quase tudo chega sozinho: o "
        "frontend do FliperOS busca o que falta quando o cursor para num jogo, e o serviço Auto scrape continua "
        "buscando em segundo plano. Setup > Games > Scraper busca tudo de uma vez: Scrape the games (sem conta; o "
        "Arcade Database para arcade, o libretro-thumbnails para consoles), por sistema ou todos; Scrape with a "
        "site (o Skyscraper, com o site que você escolher, e as listas do Attract-Mode Plus, ES-DE e Pegasus); e "
        "Art packs by torrent, os logos e vídeos só dos jogos de arcade que você tem. A arte vai para ~/media, "
        "onde todos os frontends leem."),
    "tags": ["scraper", "skyscraper", "screenscraper", "frontend", "mame", "crt"],
}

BODY = [
    {"clip": "ep18_tube_a.mkv", "start": 3.5, "end": 9.12, "kind": "tube",
     "chapter": ("Scraper", "Scraper"), "subs": [
        (0.3, 5.4, "Setup > Games > Scraper: the art of every game.",
         "Setup > Games > Scraper: a arte de cada jogo."),
    ]},
    {"clip": "ep18_tube_a.mkv", "start": 9.12, "end": 21.9, "kind": "tube",
     "chapter": ("Three ways", "Três jeitos"), "subs": [
        (0.3, 3.2, "Skyscraper, with the site you pick.",
         "Skyscraper, com o site que você escolher."),
        (3.4, 6.5, "The site: ScreenScraper, no account needed.",
         "O site: ScreenScraper, sem conta."),
        (6.7, 12.6, "Art packs by torrent: logos and videos of your arcade games.",
         "Art packs by torrent: logos e vídeos dos seus jogos de arcade."),
    ]},
    {"clip": "ep18_tube_a.mkv", "start": 21.9, "end": 48.9, "kind": "tube",
     "chapter": ("Scrape the games", "Scrape the games"), "subs": [
        (0.3, 5.6, "Scrape the games: what each game still lacks, no account.",
         "Scrape the games: o que cada jogo ainda não tem, sem conta."),
        (5.8, 11.6, "Every system, or just one: Naomi, Model 3, MAME...",
         "Todos os sistemas, ou só um: Naomi, Model 3, MAME..."),
        (11.8, 17.4, "Arcade from the Arcade Database, consoles from libretro.",
         "Arcade do Arcade Database, consoles do libretro."),
        (17.6, 22.4, "And the frontend also fetches it by itself.",
         "E o frontend também busca sozinho."),
        (22.6, 26.8, "Everything goes to ~/media, for every frontend.",
         "Tudo vai para ~/media, para todos os frontends."),
    ]},
]
