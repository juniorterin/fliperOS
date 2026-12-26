# O scrape do FliperOS, o unico: o automatico do frontend (em segundo plano,
# um jogo de cada vez, o que falta de cada jogo das pastas) e o Setup > Games >
# Scraper > Scrape the games (gui/fliperos-scrape, o mesmo laco de uma vez).
# Todas as fontes em cascata, o que uma nao tem a seguinte completa:
#
# - Arcade: as informacoes, a tela, o flyer, o marquee e o logo do Arcade
#   Database; console: a capa e a tela do libretro-thumbnails (fedata.scrape
#   com bulk: sem os videos, que sao grandes um a um).
# - Os videos e os logos que faltarem: os pacotes em torrent do Setup > Games >
#   Scraper > Art packs by torrent, so os arquivos dos jogos que estao nas
#   pastas (fliperos-setup --mediapacks auto), de tempos em tempos.
# - Os jogos ainda sem dados (titulo, ano, fabricante, descricao), de arcade e
#   de console: os sites do Skyscraper (skyscrape, sky_modules), um depois do
#   outro so com o que o anterior nao achou.
# - Com o Attract-Mode, o ES-DE ou o Pegasus instalados, as listas deles com
#   o que o Skyscraper trouxe (extras: fliperos-setup --scraper lists).
# - O Scrape the games tambem pega as capturas de arcade que faltarem no
#   progetto-SNAPS (o pacote tem uns 520 MB: so quando a pessoa pede).
#
# Um jogo tentado nao e tentado de novo por RETRY_DAYS dias (o que a fonte nao
# tem continua sem ter): ~/.local/share/fliperos/scrape-state.json. O menu do
# Tab mostra o andamento (total, left, torrent).
#
# Quem roda o laco e o servico fliperos-scrape (gui/fliperos-scrape --daemon,
# Setup > System > Services > Auto scrape): continua com um jogo aberto e com
# o frontend fechado, com a CPU e o disco na prioridade mais baixa. Ele grava
# o andamento em scrape-status.json, que o frontend le (follow). Sem o
# servico, o frontend roda o laco ele mesmo e para durante o jogo.

import fcntl
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time

RETRY_DAYS = 30
# O arcade que ficou sem o arquivo de informacoes nao foi respondido (sem
# rede, o Arcade Database fora, tempo esgotado): a resposta, mesmo "nao
# conheco", e sempre gravada. Esse volta em FAILED_RETRY, nao em RETRY_DAYS:
# uma queda de uma noite deixava milhares de jogos (o FBNeo inteiro, a Naomi)
# sem dados por um mes.
FAILED_RETRY = 6 * 3600
PAUSE = 0.6                # entre um jogo e outro (o Arcade Database agradece)
TORRENT_EVERY = 6 * 3600   # de quanto em quanto tempo os pacotes sao conferidos
STATUS_EVERY = 20          # o andamento dos torrents, enquanto baixam
RESUME_EVERY = 600         # um pacote parado (servico fora do ar): tenta retomar
# O plano B dos pacotes parados (config/fliperos-mediapacks kick): o arquivo
# da vez por HTTP do archive.org quando o torrent nao anda.
MEDIAPACKS = os.environ.get("FLIPEROS_MEDIAPACKS", "/opt/fliperos/bin/fliperos-mediapacks")
# Os jogos sem dados: o titulo, o ano, o fabricante, o genero, os jogadores, a
# descricao e a arte dos sites do Skyscraper, em cascata (sky_modules: o
# ScreenScraper, o TheGamesDB, o MobyGames e o IGDB com a chave guardada, o
# OpenRetro nos computadores), com as contas que o Setup guardou (SKY_ACCOUNTS;
# sem a do ScreenScraper, o modo anonimo, cuja cota acaba cedo). Em lotes de
# SKY_CHUNK jogos de uma pasta, depois dos jogos da volta; o resultado entra
# pelo fliperos-web skyscraper_import (o cache junta os sites; o do
# ScreenScraper vence). O jogo que nenhum conhece volta em SKY_MISS_DAYS; a
# busca que falhou (sem rede, o Skyscraper fora), em FAILED_RETRY. Um site
# sem cota (ou fechado, ou recusando a conta) sai da volta; os outros seguem.
SKYSCRAPER = os.environ.get("FLIPEROS_SKYSCRAPER") or shutil.which("Skyscraper") or ""
SKY_PEAS = ("~/.skyscraper/peas.json", "/usr/local/etc/skyscraper/peas.json")
SKY_CHUNK = 10
SKY_MISS_DAYS = 7
SKY_TIMEOUT = 1800
# As contas do usuario (lib/scraper.sh scraper_account_sync): "site=credenciais"
# por linha. A de antes, so do ScreenScraper ("usuario:senha"), ainda vale.
SKY_ACCOUNTS = os.environ.get("FLIPEROS_SKY_ACCOUNTS", "~/.config/fliperos/scraper-accounts")
SKY_ACCOUNT = os.environ.get("FLIPEROS_SKY_ACCOUNT", "~/.config/fliperos/screenscraper-account")
# Os sites so de console (o TheGamesDB, o IGDB e o OpenRetro nao tem arcade).
SKY_CONSOLE_ONLY = ("thegamesdb", "igdb", "openretro")
# O que o Skyscraper diz quando o site parou para todos os jogos: sai com 0 e
# os jogos voltam sem dados, mas nao sao desconhecidos.
SKY_STOP = ("quota", "too many", "request limit has been reached", "currently closed", "blacklisted",
            "login error")


# Os pacotes de arte da imagem e os da pessoa (lib/mediapacks.sh): o sistema
# e o tipo de cada um, para o quadro do Tab dizer MAME VIDEOS e NAOMI LOGOS
# (os videos e os logos de arcade so servem as pastas do MAME e dos cores de
# arcade; quem tem so console nao espera por eles).
MEDIA_TORRENTS = ("/usr/local/share/fliperos/media-torrents", "/etc/fliperos/media-torrents")
KIND_LABELS = {"logo": "LOGOS", "preview": "VIDEOS", "snap": "SCREENS", "box": "BOXES", "marquee": "MARQUEES"}


def pack_system(name):
    """O sistema do nome do pacote: "Arcade videos (MAME)" -> MAME, "Sega
    Naomi logos" -> NAOMI, "Sammy Atomiswave videos" -> ATOMISWAVE."""
    if "(" in name and name.endswith(")"):
        return name[name.rindex("(") + 1:-1].upper()
    words = [w for w in name.split() if w.lower() not in ("sega", "sammy", "logos", "videos", "art",
                                                          "screenshots", "boxes", "marquees")]
    return " ".join(words).upper()


def pack_kinds():
    kinds = {}
    for path in MEDIA_TORRENTS:
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    parts = line.rstrip("\n").split("\t")
                    if len(parts) >= 2 and not line.startswith("#"):
                        kind = KIND_LABELS.get(parts[1], parts[1].upper())
                        system = pack_system(parts[4]) if len(parts) >= 5 else ""
                        kinds[parts[0]] = ("%s %s" % (system, kind)).strip()
        except OSError:
            pass
    return kinds


class Harvester:
    RETRY_DAYS = RETRY_DAYS
    def __init__(self, fe):
        self.fe, self.fd, self.lib = fe, fe.fd, fe.lib
        self.total = 0             # jogos nas pastas
        self.left = 0              # jogos que ainda faltam
        self.scanned = False
        self.current = None
        self.paused = False        # um jogo aberto
        self.torrent = None        # (porcentagem, estado) dos pacotes
        self.packs = {}            # pacote -> (estado, porcentagem)
        self.wake = threading.Event()
        self.path = os.path.join(self.fd.web.player_home(), ".local", "share", "fliperos", "scrape-state.json")
        self.status_path = self.path.replace("scrape-state", "scrape-status")
        self.state = self.load()
        self.followed = (0, time.time())   # (mtime do status, ultima leitura)
        self.publishing = False    # o servico: grava o andamento (publish)
        self.external = False      # no frontend: o servico esta rodando o laco (follow)

    def start(self):
        threading.Thread(target=self.run, daemon=True).start()
        threading.Thread(target=self.watch, daemon=True).start()

    def visible(self):
        """O quadro do menu fica enquanto ha o que fazer: contando os jogos,
        jogos sem os dados, ou pacotes de logos e videos baixando. Com tudo
        pronto ele sai do menu: um pacote "done" fica na linha dos pacotes
        enquanto ha outra coisa a mostrar, mas sozinho nao segura o quadro;
        os de .zip de letra vem com os jogos que faltam (left)."""
        if not self.scanned:
            return True
        packs = any(state != "done" for state, _ in self.packs.values())
        return bool(self.left or packs or self.current is not None)

    # ── O estado ──
    def load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def save(self):
        """Grava o estado somado ao que esta no disco: o servico e o frontend
        (o scrape do jogo sob o cursor) gravam o mesmo arquivo."""
        disk = self.load()
        for name, value in disk.items():
            if isinstance(value, dict) and isinstance(self.state.get(name), dict):
                for k, t in value.items():
                    self.state[name][k] = max(t, self.state[name].get(k, 0))
            elif name not in self.state:
                self.state[name] = value
        self.write(self.path, self.state)

    @staticmethod
    def write(path, data):
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + ".%d.tmp" % os.getpid(), "w", encoding="utf-8") as f:
                json.dump(data, f)
            os.replace(path + ".%d.tmp" % os.getpid(), path)
        except OSError:
            pass

    def publish(self):
        """O andamento para o frontend (o servico)."""
        if not self.publishing:
            return
        self.write(self.status_path, {
            "total": self.total, "left": self.left, "scanned": self.scanned,
            "current": self.fd.short_title(self.current) if self.current else "",
            "torrent": self.torrent, "packs": self.packs, "pid": os.getpid(),
            "lists": self.state.get("lists", 0)})

    def follow(self):
        """No frontend com o servico no ar: o andamento dele, e os jogos que
        ele buscou desde a ultima leitura tem a midia lida de novo. False: o
        servico nao esta rodando (o frontend roda o laco)."""
        try:
            mtime = os.stat(self.status_path).st_mtime
            with open(self.status_path, encoding="utf-8") as f:
                data = json.load(f)
            os.kill(int(data["pid"]), 0)
        except (OSError, ValueError, KeyError, TypeError):
            return False
        if mtime != self.followed[0]:
            since = self.followed[1]
            self.followed = (mtime, time.time())
            self.total, self.left = data.get("total", 0), data.get("left", 0)
            self.scanned, self.torrent = data.get("scanned", False), data.get("torrent")
            self.packs = {k: tuple(v) for k, v in (data.get("packs") or {}).items()}
            self.current = {"Title": data["current"], "Name": data["current"]} if data.get("current") else None
            self.state = self.load()
            for table in ("tried", "sky"):
                for key, t in self.state.get(table, {}).items():
                    # "pasta/jogo" (a pasta pode ter barra: retroarch/snes9x)
                    # e, no que ganhou o nome No-Intro, "|nome".
                    key = key.split("|", 1)[0]
                    if t >= since - 5 and "/" in key:
                        self.fe.dirty.add(tuple(key.rsplit("/", 1)))
            # O servico gravou dados novos nas listas (skyscraper_import): o
            # frontend le os jogos de novo.
            if data.get("lists", 0) != getattr(self, "lists_seen", None):
                if getattr(self, "lists_seen", None) is not None:
                    self.lists_changed()
                self.lists_seen = data.get("lists", 0)
        return True

    def lists_changed(self):
        """As listas ganharam dados: o frontend le os jogos de novo (a
        generation nova refaz a tela, guardando o jogo sob o cursor)."""
        self.lib.forget()
        self.lib.generation += 1

    @staticmethod
    def key(game):
        # O jogo de console que ganhou o nome No-Intro (fliperos-web
        # name_games) e outro: as imagens agora casam, busca de novo.
        key = "%s/%s" % (game["_system"]["key"], game["Name"])
        return key + "|" + game["NoIntro"] if game.get("NoIntro") else key

    # ── O que falta ──
    def kinds(self, game):
        """A arte que o scrape de um jogo traz (os videos vem do torrent)."""
        if self.fd.web.arcade_game(game["_system"], game):
            return ("snap", "box", "marquee", "logo")
        return ("snap", "box")

    def needs(self, game):
        tried = self.state.get("tried", {}).get(self.key(game), 0)
        wait = FAILED_RETRY if self.unanswered(game) else RETRY_DAYS * 86400
        if time.time() - tried < wait:
            return False
        return self.missing(game)

    def info_path(self, game):
        """O arquivo das informacoes do Arcade Database do jogo (o de arcade
        e o disco que e um arcade, o Neo Geo CD: web.adb_name), ou None."""
        name = self.fd.web.adb_name(game["_system"], game)
        return self.lib.info.path(game["_system"]["key"], name, "en") if name else None

    def unanswered(self, game):
        """O arcade sem o arquivo de informacoes: a busca nao teve resposta."""
        path = self.info_path(game)
        return bool(path) and not os.path.exists(path)

    def missing(self, game):
        """O jogo ainda sem as informacoes (arcade) ou sem alguma arte."""
        path = self.info_path(game)
        if path and not os.path.exists(path):
            return True
        return any(not self.lib.media(game, kind) for kind in self.kinds(game))

    def scan(self):
        """Os jogos de todas as pastas (sem repetir) e os que faltam."""
        games, seen = [], set()
        for system in self.lib.systems:
            try:
                rows = self.lib.games(system)
            except Exception:  # uma pasta fora (o disco saiu): fica para depois
                rows = []
            for g in rows:
                k = self.key(g)
                if k not in seen:
                    seen.add(k)
                    games.append(g)
        todo = [g for g in games if self.needs(g)]
        self.total, self.left, self.scanned = len(games), len(todo), True
        return todo

    def mark(self, game):
        self.state.setdefault("tried", {})[self.key(game)] = int(time.time())

    # ── Um scraper de cada vez ──
    # O do Setup (gui/fliperos-scrape) segura a trava enquanto roda; o laco do
    # frontend a pega a cada jogo e espera quando ela esta com o outro.
    def lock(self, wait):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            f = open(self.path[:-len(".json")] + ".lock", "w")
        except OSError:
            return None
        try:
            fcntl.flock(f, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        except OSError:
            f.close()
            return False
        return f

    @staticmethod
    def unlock(f):
        if f:
            fcntl.flock(f, fcntl.LOCK_UN)
            f.close()

    # ── O laco ──
    def run(self, reload=None):
        """O laco, para sempre. reload: o servico, que nao tem o frontend para
        refazer as listas, le a biblioteca de novo antes de cada volta."""
        time.sleep(5)              # a tela abre primeiro
        while True:
            if reload:
                self.lib = self.fe.lib = reload()
            # No frontend, com o servico no ar, o laco e dele.
            while self.external:
                time.sleep(2)
            self.run_pass()
            self.wake.wait(600)
            self.wake.clear()

    def run_pass(self):
        # Os torrents primeiro: baixam sozinhos (o Transmission) enquanto
        # o laco busca o resto, um jogo de cada vez.
        self.torrents()
        generation = self.lib.generation
        todo = self.scan()
        self.publish()
        for g in todo:
            while self.paused or self.external:
                time.sleep(1)
            if self.lib.generation != generation:
                break          # as listas mudaram: conta de novo
            lock, waited = self.lock(wait=False), False
            while lock is False:   # o scraper do Setup esta rodando
                if not waited:
                    self.save()
                waited = True
                time.sleep(5)
                lock = self.lock(wait=False)
            fetched = False
            try:
                # O do Setup pode ter feito este enquanto o laco esperava.
                if waited:
                    self.state = self.load()
                if self.fe.scraping is not g and self.needs(g):
                    self.current = g
                    self.publish()
                    try:
                        self.fd.scrape(self.lib, g, only_missing=True, bulk=True)
                    except Exception:  # sem rede, um site fora: na proxima volta
                        pass
                    self.current = None
                    self.fe.dirty.add((g["_system"]["key"], g["Name"]))
                    fetched = True
                self.mark(g)
            finally:
                self.unlock(lock)
            self.left = max(0, self.left - 1)
            # Cada jogo buscado vai logo ao disco: o frontend (follow) le a
            # midia dele de novo.
            if fetched or self.left % 20 == 0:
                self.save()
                self.publish()
            time.sleep(PAUSE)
        self.save()
        self.publish()
        self.skyscrape()
        self.extras()

    # ── O progetto-SNAPS e as listas dos outros frontends ──
    def extras(self):
        """As listas do Attract-Mode, do ES-DE e do Pegasus que estiverem
        instalados, quando o Skyscraper trouxe dados (fliperos-setup --scraper
        lists, como root). O Scrape the games do Setup as faz no fim dele."""
        if self.paused or self.state.get("found", 0) <= self.state.get("lists_made", 0):
            return
        lock = self.lock(wait=False)
        if lock is False:              # o Scrape the games do Setup: ele faz
            return
        try:
            self.state["lists_made"] = int(time.time())
            self.save()
            self.fd.setup("--scraper", "lists", timeout=3600)
        finally:
            self.unlock(lock)

    # ── Os dados pelo Skyscraper ──
    def sky_platforms(self):
        """As plataformas que o Skyscraper conhece (o peas.json dele)."""
        if getattr(self, "_peas", None) is None:
            self._peas = set()
            for path in SKY_PEAS:
                try:
                    with open(os.path.expanduser(path), encoding="utf-8") as f:
                        self._peas = set(json.load(f))
                    break
                except (OSError, ValueError, TypeError):
                    continue
        return self._peas

    def sky_needs(self, game):
        """O jogo sem os dados (ano, fabricante, descricao) e que o
        Skyscraper pode buscar agora: o de console e o de arcade que o
        Arcade Database ja respondeu sem conhecer (o que ainda nao respondeu
        espera a resposta; o que ele conhece ja tem os dados)."""
        system = game["_system"]
        if (system["key"].startswith("custom/")
                or not game.get("file") or game.get("Year") or game.get("Manufacturer")):
            return False
        web, info = self.fd.web, getattr(self.lib, "info", None)
        # O de arcade e o disco que e um arcade (o Neo Geo CD, web.adb_name).
        name = game["Name"] if web.arcade_game(system, game) else (web.adb_name(system, game) if info else None)
        if name:
            path = info.path(system["key"], name, "en") if info else None
            saved = info.load(path) if path and os.path.exists(path) else None
            if not isinstance(saved, dict) or saved.get("info"):
                return False
        if self.fd.web.game_platform(system, game) not in self.sky_platforms():
            return False
        if self.sky_tried(game):
            return False
        try:
            path = self.fd.web.media_file(system["key"], (game["Name"],), "texto", (".txt",))
        except (OSError, TypeError, KeyError):
            path = None
        return not path

    def sky_mark(self, game, wait):
        """O jogo volta a ser buscado pelo Skyscraper em wait segundos."""
        self.state.setdefault("sky", {})[self.key(game)] = int(time.time() - RETRY_DAYS * 86400 + wait)

    @staticmethod
    def sky_accounts():
        """{site: credenciais} que o Setup guardou (SKY_ACCOUNTS): a do
        ScreenScraper ("usuario:senha"), a chave do MobyGames, o "id:secret"
        do IGDB."""
        accounts = {}
        try:
            with open(os.path.expanduser(SKY_ACCOUNTS), encoding="utf-8") as f:
                for line in f:
                    site, _, creds = line.strip().partition("=")
                    if site and creds:
                        accounts[site] = creds
        except OSError:
            pass
        if "screenscraper" not in accounts:
            try:
                with open(os.path.expanduser(SKY_ACCOUNT), encoding="utf-8") as f:
                    creds = f.read().strip()
                if ":" in creds:
                    accounts["screenscraper"] = creds
            except OSError:
                pass
        if ":" not in accounts.get("screenscraper", ":"):
            accounts.pop("screenscraper")
        return accounts

    @classmethod
    def sky_account(cls):
        """A conta do ScreenScraper ("usuario:senha") que o Setup guardou, ou ""."""
        return cls.sky_accounts().get("screenscraper", "")

    def sky_modules(self, platform, arcade):
        """Os sites, na ordem da cascata: o ScreenScraper (com ou sem conta),
        o TheGamesDB (sem conta), o MobyGames e o IGDB com a chave guardada e
        o OpenRetro nos computadores. Os so de console ficam fora do arcade."""
        accounts = self.sky_accounts()
        modules = ["screenscraper", "thegamesdb"]
        modules += [m for m in ("mobygames", "igdb") if accounts.get(m)]
        if platform in getattr(self.fd, "COMPUTER_PLATFORMS", ()):
            modules.append("openretro")
        if arcade:
            modules = [m for m in modules if m not in SKY_CONSOLE_ONLY]
        return modules

    def sky_config(self, accounts):
        """O config.ini do Skyscraper com as contas (-c), num temporario so do
        usuario: no -u a senha aparecia no ps para todo mundo. E o config.ini
        da pessoa com uma secao por site no fim (userCreds). None sem conta."""
        if not accounts:
            return None
        try:
            with open(os.path.join(self.fd.web.player_home(), ".skyscraper", "config.ini"), encoding="utf-8") as f:
                base = f.read()
        except OSError:
            base = ""
        fd, path = tempfile.mkstemp(prefix="fliperos-skyscraper.", suffix=".ini")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(base)
            for site, creds in sorted(accounts.items()):
                value = creds.replace("\\", "\\\\").replace('"', '\\"')
                f.write('\n[%s]\nuserCreds="%s"\n' % (site, value))
        return path

    def sky_account_changed(self):
        """Com uma conta nova, o que o ScreenScraper "nao conhecia" volta a ser
        buscado ja: sem conta, a cota anonima acabava e os jogos ficavam sem
        dados por SKY_MISS_DAYS."""
        user = self.sky_account().split(":")[0]
        if self.state.get("sky_user", "") == user:
            return
        # As marcas ficam (o save junta com o disco, que as traria de volta):
        # sky_needs ignora as de "nao conhece" de antes de sky_since.
        if user:
            self.state["sky_since"] = int(time.time())
        self.state["sky_user"] = user
        self.save()

    def sky_tried(self, game):
        """O Skyscraper ja tentou o jogo e ainda nao e hora de tentar de novo?
        A marca de "nao conhece" (ou de falha) de antes da conta nova nao vale."""
        if getattr(self, "sky_again", False):
            return False
        mark = self.state.get("sky", {}).get(self.key(game), 0)
        if mark <= self.state.get("sky_since", 0) - (RETRY_DAYS - SKY_MISS_DAYS) * 86400:
            return False
        return time.time() - mark < RETRY_DAYS * 86400

    def skyscrape(self, locked=False, say=None):
        """Os jogos sem os dados, pelo Skyscraper, em lotes de uma pasta e
        plataforma. locked: quem chama ja segura a trava (o Scrape the games
        do Setup). say(texto): o andamento, um lote de cada vez."""
        if not SKYSCRAPER or not os.path.exists(SKYSCRAPER):
            return
        self.sky_account_changed()
        self.sky_skip = set()          # os sites que pararam nesta volta (a cota)
        groups = {}
        for system in self.lib.systems:
            try:
                rows = self.lib.games(system)
            except Exception:  # a pasta fora (o disco saiu): fica para depois
                continue
            for g in rows:
                if self.sky_needs(g):
                    folder = os.path.dirname(os.path.join(system["folder"], g["file"]))
                    platform = self.fd.web.game_platform(system, g)
                    groups.setdefault((system["key"], platform, folder), []).append(g)
        total = sum(len(g) for g in groups.values())
        done = 0
        for (key, platform, folder), games in groups.items():
            for i in range(0, len(games), SKY_CHUNK):
                while (self.paused or self.external) and not locked:
                    time.sleep(1)
                chunk = games[i:i + SKY_CHUNK]
                if say:
                    say(done, total, "%s: %s (%d left)" % (key, self.fd.short_title(chunk[0]), total - done))
                lock = None if locked else self.lock(wait=False)
                if lock is False:      # o Scraper do Setup esta rodando: na proxima volta
                    return
                try:
                    if not self.sky_chunk(chunk, platform, folder):
                        return         # sem rede: nenhum site respondeu
                finally:
                    self.unlock(lock)
                done += len(chunk)

    def sky_chunk(self, games, platform, folder):
        """Um lote, pelos sites da cascata (sky_modules): cada um so com os
        jogos que os anteriores nao acharam. False: parar a volta (nenhum site
        respondeu: sem rede, o Skyscraper fora)."""
        system = games[0]["_system"]
        self.current = games[0]
        self.publish()
        # O Skyscraper procura pelo nome do arquivo e pelo checksum do .zip: o
        # nome curto do romset de software do MAME (3ninja.zip) nao era achado.
        # O nome de verdade (o do CRC, fliperos-web name_games) vai no
        # aliasMap.csv dele so durante o lote: o arquivo vale para todas as
        # plataformas (o 1942 do NES nao pode virar o nome do arcade 1942).
        alias_path = os.path.join(self.fd.web.player_home(), ".skyscraper", "aliasMap.csv")
        try:
            with open(alias_path, encoding="utf-8") as f:
                aliases = f.read()
        except OSError:
            aliases = None
        extra = "".join("%s;%s\n" % (os.path.splitext(os.path.basename(g["file"]))[0], g["Title"])
                        for g in games if g.get("Title") and g["Title"] != g["Name"]
                        and ";" not in g["Title"] and "\n" not in g["Title"])
        if extra:
            try:
                os.makedirs(os.path.dirname(alias_path), exist_ok=True)
                with open(alias_path, "w", encoding="utf-8") as f:
                    f.write((aliases or "").rstrip("\n") + ("\n" if aliases else "") + extra)
            except OSError:
                extra = ""
        config = self.sky_config(self.sky_accounts())
        web = self.fd.web
        left, answered, quota, asked = list(games), False, False, False
        try:
            for module in self.sky_modules(platform, web.arcade_game(system, games[0])):
                if not left:
                    break
                if module in getattr(self, "sky_skip", ()):
                    quota = True
                    continue
                asked = True
                out, ok = self.sky_run(module, left, platform, folder, config)
                if not ok:
                    continue
                answered = True
                if any(s in out.lower() for s in SKY_STOP):
                    # Sem cota, fechado ou recusando a conta: fora desta volta.
                    quota = True
                    self.sky_skip = getattr(self, "sky_skip", set()) | {module}
                try:
                    web.skyscraper_import(system, only={g["file"] for g in left})
                except OSError:
                    pass
                meta = web.read_meta(system)
                left = [g for g in left if g["file"] not in meta]
        finally:
            if config:
                os.remove(config)
            self.current = None
            if extra:
                try:
                    if aliases is None:
                        os.remove(alias_path)
                    else:
                        with open(alias_path, "w", encoding="utf-8") as f:
                            f.write(aliases)
                except OSError:
                    pass
        if not answered:
            for g in games:
                self.sky_mark(g, FAILED_RETRY)
            self.save()
            # Nenhum perguntado (a cota do unico site destes jogos acabou): os
            # outros lotes ainda podem ter um site que responde.
            return not asked
        for g in games:
            if g not in left:
                self.sky_mark(g, RETRY_DAYS * 86400)
            else:
                # Sem dados: nenhum site conhece, ou um parou no meio (a cota).
                self.sky_mark(g, FAILED_RETRY if quota else SKY_MISS_DAYS * 86400)
            self.fe.dirty.add((system["key"], g["Name"]))
        self.state["lists"] = int(time.time())
        if len(left) < len(games):     # algum site achou: as listas dos outros frontends (extras)
            self.state["found"] = int(time.time())
        self.save()
        self.publish()
        if not self.publishing:
            self.lists_changed()
        return True

    def sky_run(self, module, games, platform, folder, config):
        """Uma busca do Skyscraper num site: (saida, deu certo)."""
        system = games[0]["_system"]
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("".join(os.path.join(system["folder"], g["file"]) + "\n" for g in games))
            listing = f.name
        cmd = [SKYSCRAPER, "-p", platform, "-s", module, "-i", folder,
               "--includefrom", listing, "--flags", "unattend"]
        if config:
            cmd += ["-c", config]
        # As extensoes do lote: a que o Skyscraper nao tem para a plataforma
        # tambem entra.
        exts = sorted({os.path.splitext(g["file"])[1].lower() for g in games} - {""})
        if exts:
            cmd += ["--addext", " ".join("*" + e for e in exts)]
        # O disco do Neo Geo CD na pasta do Neo Geo (disc_platform) e procurado
        # no sistema do CD, mas fica no cache da pasta, onde o
        # skyscraper_import o le.
        web = self.fd.web
        cache = web.fbneo_platform(system, games[0]["file"]) or system.get("platform")
        if cache and cache != platform:
            cmd += ["-d", web.skyscraper_dir(cache)]
        try:
            run = subprocess.run(cmd,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                 text=True, errors="replace", timeout=SKY_TIMEOUT)
            return run.stdout or "", run.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return "", False
        finally:
            os.remove(listing)

    def torrents(self):
        """Os pacotes em torrent, de TORRENT_EVERY em TORRENT_EVERY. A saida
        diz os pacotes de .zip de letra ("ID<TAB>jogos<TAB>zip"): esses vem
        arquivo por arquivo, pelo scrape de cada jogo (fedata.pack_art)."""
        if self.paused or (time.time() - self.state.get("torrents", 0) < TORRENT_EVERY
                           and "zip" in self.state):
            return
        self.state["torrents"] = int(time.time())
        self.save()
        out = self.fd.setup("--mediapacks", "auto", timeout=1800)
        self.state["zip"] = sorted(line.split("\t")[0] for line in out.splitlines()
                                   if line.count("\t") == 2 and line.endswith("\tzip"))
        self.save()
        self.status()

    def status(self):
        out = self.fd.setup("--mediapacks", "status", timeout=60)
        values = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
        state = values.get("state", "none")
        try:
            pct = int(float(values.get("pct", "0")))
        except ValueError:
            pct = 0
        self.torrent = (pct, state) if state not in ("none", "") else None
        # Cada pacote: "pack.ID=estado|pct|texto".
        self.packs = {}
        for key, value in values.items():
            if key.startswith("pack."):
                parts = value.split("|")
                try:
                    self.packs[key[5:]] = (parts[0], int(float(parts[1])) if len(parts) > 1 else 0)
                except ValueError:
                    self.packs[key[5:]] = (parts[0], 0)

    def pack_line(self):
        """Os pacotes de arte por sistema e tipo, para o quadro do Tab: "MAME
        LOGOS 34%", "MAME LOGOS DONE", "MAME VIDEOS ONE BY ONE" (o .zip de
        letra). Vazio sem nenhum pacote."""
        kinds = pack_kinds()
        rows = {}
        for pack, (state, pct) in self.packs.items():
            label = kinds.get(pack, "ART")
            text = {"downloading": "%d%%" % pct, "ready": "SAVING", "done": "DONE",
                    "stopped": "STOPPED"}.get(state, state.upper())
            # O tipo com mais de um pacote: o que ainda baixa vale.
            if label not in rows or state == "downloading":
                rows[label] = text
        for pack in self.state.get("zip", []):
            rows.setdefault(kinds.get(pack, "ART"), "ONE BY ONE")
        return "  ".join("%s %s" % (label, rows[label]) for label in sorted(rows))

    def kick(self):
        """O kick dos pacotes, numa thread: um download por HTTP leva tempo,
        e o andamento continua sendo lido enquanto isso. Um de cada vez."""
        if getattr(self, "kicking", False) or not os.path.exists(MEDIAPACKS):
            return
        self.kicking = True

        def run():
            try:
                subprocess.run(["python3", MEDIAPACKS, "kick"], stdout=subprocess.DEVNULL, timeout=6 * 3600)
            except (OSError, subprocess.TimeoutExpired):
                pass
            finally:
                self.kicking = False

        threading.Thread(target=run, daemon=True).start()

    def resume(self):
        """Um pacote "stopped": o servico de download nao sobe no boot, e um
        reboot no meio dos videos deixava o pacote parado ate o proximo
        torrents(), 6 h depois. O Setup o sobe e retoma o torrent de onde
        parou (--mediapacks resume), de RESUME_EVERY em RESUME_EVERY."""
        if not any(state == "stopped" for state, _ in self.packs.values()):
            return
        if time.time() - getattr(self, "resumed", 0) < RESUME_EVERY:
            return
        self.resumed = time.time()
        self.fd.setup("--mediapacks", "resume", timeout=600)
        self.status()

    def watch(self):
        """O andamento dos torrents enquanto houver um baixando."""
        time.sleep(15)
        while True:
            if self.state.get("torrents") and not self.external:
                self.status()
                self.resume()
                self.publish()
                if self.publishing and self.torrent and self.torrent[1] == "downloading":
                    self.kick()
            time.sleep(STATUS_EVERY if self.torrent and self.torrent[1] == "downloading" else 300)
