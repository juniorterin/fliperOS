# EP 19: Setup > Cloud backup, gravado no tubo do gabinete (tube/ferec.sh +
# tube/ep19-a.txt): a conta (Google Drive) e o ultimo sync no alto, um Sync now
# de verdade (a barra enviando e recebendo; copy --update, nada se apaga),
# Send, Get, By itself, What to sync (aberto e fechado com Esc) e Remove the
# account (so por cima). A conta aparece: o usuario deixou (2026-12-06). Os
# campos estao explicados em 01_instalacao.py; os cortes sao as marcas do
# roteiro +0,6 s. O texto sai de docs/wiki/Cloud-backup.md.

META = {
    "slug": "nuvem",
    "title": ("Cloud backup", "Backup na nuvem"),
    "tagline": ("High scores, saves and settings in your own cloud",
                "Recordes, saves e configurações na sua nuvem"),
    "thumb": ("CLOUD", "Your saves, everywhere", "Seus saves em todo lugar"),
    "thumb_at": 19.0,
    "short": (1.0, 54.0),
    "music": "Joth - Black Diamond.mp3",
    "description": (
        "Setup > Cloud backup keeps your high scores, saves and settings in a cloud of your own: Google Drive, "
        "Dropbox, WebDAV (Nextcloud, ownCloud), SFTP (a PC or a NAS) or MEGA. Every cabinet you sign in uses the "
        "same folder, so a record made on one shows up on the others. Google Drive signs in like a smart TV, with "
        "a QR code and a code, and Google only sees the FliperOS folder. Sync now goes both ways, each side keeping "
        "the newest file; Send and Get go only one way; By itself syncs the high scores and saves after each game "
        "and the settings once a day; What to sync picks high scores (MAME's hiscore and nvram), saves and "
        "settings. Nothing is ever deleted, on either side, and the monitor settings never come back from the "
        "cloud, since another cabinet may have another tube.\n\n"
        "Guide / Guia: https://github.com/juniorterin/fliperOS/wiki/Cloud-backup",
        "Setup > Cloud backup guarda os seus recordes, saves e configurações numa nuvem sua: Google Drive, "
        "Dropbox, WebDAV (Nextcloud, ownCloud), SFTP (um PC ou um NAS) ou MEGA. Todo gabinete em que você entra "
        "usa a mesma pasta, então um recorde feito num aparece nos outros. O Google Drive entra como numa smart "
        "TV, com um QR code e um código, e o Google só vê a pasta do FliperOS. O Sync now vai nos dois sentidos, "
        "e cada lado fica com o arquivo mais novo; Send e Get vão num sentido só; By itself sincroniza os "
        "recordes e saves depois de cada jogo e as configurações uma vez por dia; What to sync escolhe recordes "
        "(hiscore e nvram do MAME), saves e configurações. Nada é apagado, de nenhum lado, e as configurações do "
        "monitor nunca voltam da nuvem, porque outro gabinete pode ter outro tubo."),
    "tags": ["cloud", "backup", "googledrive", "saves", "mame", "crt"],
}

BODY = [
    {"clip": "ep19_tube_a.mkv", "start": 3.0, "end": 8.26, "kind": "tube",
     "chapter": ("Cloud backup", "Backup na nuvem"), "subs": [
        (0.3, 2.6, "Setup > Cloud backup.",
         "Setup > Cloud backup."),
        (2.7, 5.1, "Signed in with Google Drive: the account and the last sync.",
         "Entrou com o Google Drive: a conta e o último sync."),
    ]},
    {"clip": "ep19_tube_a.mkv", "start": 8.26, "end": 32.34, "kind": "tube",
     "chapter": ("Sync now", "Sync now"), "subs": [
        (0.3, 5.5, "Sync now: both ways, each side keeps the newest file.",
         "Sync now: nos dois sentidos, cada lado fica com o mais novo."),
        (5.7, 11.5, "First it sends this cabinet's files...",
         "Primeiro ele manda os arquivos deste gabinete..."),
        (11.7, 17.5, "...then it gets what is newer in the cloud.",
         "...depois traz o que está mais novo na nuvem."),
        (17.7, 23.6, "Nothing is ever deleted, on either side.",
         "Nada é apagado, de nenhum lado."),
    ]},
    {"clip": "ep19_tube_a.mkv", "start": 32.34, "end": 40.58, "kind": "tube",
     "chapter": ("One way or by itself", "Um sentido ou sozinho"), "subs": [
        (0.3, 4.6, "Send: only to the cloud. Get: only from it.",
         "Send: só para a nuvem. Get: só da nuvem."),
        (4.8, 8.0, "By itself: after each game, settings once a day.",
         "Sozinho: depois de cada jogo, configurações uma vez por dia."),
    ]},
    {"clip": "ep19_tube_a.mkv", "start": 40.58, "end": 50.99, "kind": "tube",
     "chapter": ("What to sync", "O que sincronizar"), "subs": [
        (0.3, 5.0, "What to sync: high scores, saves and settings.",
         "What to sync: recordes, saves e configurações."),
        (5.2, 10.2, "Every cabinet you sign in shares the same folder.",
         "Todo gabinete em que você entra divide a mesma pasta."),
    ]},
    {"clip": "ep19_tube_a.mkv", "start": 50.99, "end": 58.23, "kind": "tube",
     "chapter": ("Other clouds", "Outras nuvens"), "subs": [
        (0.3, 3.8, "Remove the account: the files stay in the cloud.",
         "Remove the account: os arquivos ficam na nuvem."),
        (4.0, 7.0, "Google Drive, Dropbox, WebDAV, SFTP or MEGA.",
         "Google Drive, Dropbox, WebDAV, SFTP ou MEGA."),
    ]},
]
