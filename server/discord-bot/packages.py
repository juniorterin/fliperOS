"""Os cards dos pacotes de jogo custom e dos temas no Discord, pelo mesmo robo do Telegram (tools/telegram-customgame.py):
quem abre o zip, confere e monta o card e o post_package de la (o mesmo fliperos-customgame e fliperos-theme do gabinete).
Aqui so o "tg" que ele chama (DiscordCards: message, album, document, download) fala com o Discord, e o pacote grande
(um anexo acima de 20 MB num servidor impulsionado, ou um link) se le por pedacos pelo HTTP (HttpSource), como o MTProto
le os do Telegram: so o fim do zip e os arquivos pequenos.

Roda numa thread do robo (bot.py): tudo aqui bloqueia."""
import os
import re
import sys
import urllib.error
import urllib.request
from importlib.machinery import SourceFileLoader
import importlib.util
from pathlib import Path

ROOT = Path(os.environ.get('FLIPEROS_ROOT') or Path(__file__).resolve().parent.parent.parent)
sys.path.insert(0, str(ROOT / 'tools'))
import discord_api  # noqa: E402

USER_AGENT = 'fliperos-discord-bot'


def load_telegram_bot():
    loader = SourceFileLoader('telegram_customgame', str(ROOT / 'tools' / 'telegram-customgame.py'))
    spec = importlib.util.spec_from_loader('telegram_customgame', loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class HttpSource:
    """Um arquivo na rede lido por pedacos (Range): o que o RangeFile do robo pede (size, fetch, close)."""

    def __init__(self, url, size, error):
        self.url, self.size, self.error = url, size, error

    def fetch(self, offset, length):
        request = urllib.request.Request(self.url, headers={
            'Range': 'bytes=%d-%d' % (offset, offset + length - 1), 'User-Agent': USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                if response.status == 206 or (offset == 0 and length >= self.size):
                    return response.read()
        except (urllib.error.URLError, OSError) as exc:
            raise self.error('could not read the file: %s' % exc) from None
        raise self.error('the server does not send parts of the file (no HTTP Range)')

    def close(self):
        pass


def probe(url):
    """(tamanho, aceita pedacos) de um arquivo na rede: um pedido do primeiro byte (o Content-Range diz o tamanho; um
    servidor sem Range responde o arquivo inteiro, e o Content-Length diz). None: o endereco nao responde."""
    request = urllib.request.Request(url, headers={'Range': 'bytes=0-0', 'User-Agent': USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            found = re.match(r'bytes \d+-\d+/(\d+)', response.headers.get('Content-Range') or '')
            if response.status == 206 and found:
                return int(found.group(1)), True
            return int(response.headers.get('Content-Length') or 0), False
    except (urllib.error.URLError, ValueError, OSError):
        return None


def download(url, limit):
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    with urllib.request.urlopen(request, timeout=300) as response:
        data = response.read(limit + 1)
    return data


class DiscordCards:
    """O "tg" do post_package (tools/telegram-customgame.py) no Discord. chat e o servidor; thread, o canal. O texto
    vem no HTML do Telegram e sai em markdown; o "topico Files" vira o canal dos pacotes."""

    def __init__(self, api, bot, payload, files_channel, upload_max):
        self.api, self.bot, self.payload = api, bot, payload
        self.files_channel, self.upload_max = files_channel, upload_max

    def text(self, text_html):
        md = discord_api.html_to_md(text_html)
        where = '<#%s>' % self.files_channel
        for old, new in (('no tópico Arquivos', 'no canal ' + where), ('no tópico Files', 'no canal ' + where),
                         ('in the Files topic', 'in ' + where), ('para o Telegram', 'para o Discord'),
                         ('for Telegram', 'for Discord')):
            md = md.replace(old, new)
        return md

    def fail(self, exc):
        return self.bot.PostError(str(exc), refused=getattr(exc, 'refused', False))

    def download(self, file_id):
        try:
            return download(file_id, self.bot.BOT_DOWNLOAD_MAX)
        except (urllib.error.URLError, OSError) as exc:
            raise self.bot.PostError('could not download the file: %s' % exc) from None

    def message(self, chat, text, thread=None, reply=None):
        try:
            return self.api.send_long(thread or self.payload['thread_id'], self.text(text), reply)
        except discord_api.DiscordError as exc:
            raise self.fail(exc) from None

    def edit(self, chat, message_id, text):
        try:
            return self.api.edit(self.payload['thread_id'], message_id, discord_api.cut(self.text(text), discord_api.TEXT_MAX))
        except discord_api.DiscordError as exc:
            raise self.fail(exc) from None

    def album(self, chat, items, caption, thread=None, reply=None):
        files = [(name, data) for _, name, data in items][:discord_api.FILES_MAX]
        if sum(len(data) for _, data in files) > self.upload_max:
            raise self.bot.PostError('Discord takes up to %d MB here' % (self.upload_max >> 20), refused=True)
        try:
            return self.api.send(thread, discord_api.cut(self.text(caption), discord_api.TEXT_MAX), files, reply)
        except discord_api.DiscordError as exc:
            raise self.fail(exc) from None

    def document(self, chat, file_id, caption, thread=None, reply=None):
        """O arquivo no canal dos pacotes: de novo como anexo, se cabe; senao (ou vindo de um link) o link para ele."""
        p = self.payload
        text = self.text(caption)
        if p.get('source') == 'attachment' and 0 < int(p.get('file_size') or 0) <= self.upload_max:
            try:
                data = download(file_id, self.upload_max)
                return self.api.send(thread, text, [(p['file_name'], data)], reply)
            except (urllib.error.URLError, OSError, discord_api.DiscordError) as exc:
                print('the package could not be attached again (%s): it goes as a link' % exc, flush=True)
        link = p.get('jump_url') if p.get('source') == 'attachment' else file_id
        return self.api.send(thread, discord_api.cut(text + '\n⬇️ <%s>' % link, discord_api.TEXT_MAX), (), reply)


def post(api, payload, files_channel, upload_max, bot=None, out=print):
    """O card de um pacote ou tema mandado ao servidor. payload: o do post_package (chat_id = o servidor, thread_id = o
    canal onde veio, message_id, file_id = o endereco do arquivo, file_name, file_size, from, username) e mais source
    ('attachment' ou 'link') e jump_url (o link para a mensagem)."""
    bot = bot or load_telegram_bot()
    tg = DiscordCards(api, bot, payload, files_channel, upload_max)

    def http(env, ref, message_id, file_id, size):
        return HttpSource(file_id, size, bot.PostError)

    env = {'TELEGRAM_FILES_TOPIC': str(files_channel)}
    name = str(payload.get('file_name') or '')
    if name.lower().endswith(bot.THEME_SUFFIX):
        return bot.post_theme(tg, payload, env, mtproto=http, out=out)
    return bot.post_package(tg, payload, env, bot.load_tool(), mtproto=http, out=out)


def bad_name_reply(bot, name):
    """O aviso do nome errado (o mesmo do Telegram), em markdown, ou None se o nome nao e de um pacote quase certo."""
    loose = bot.loose_package_name(name)
    if not loose:
        return None
    stem, number = loose
    shortened = bot.name_too_long(bot.right_package_name(stem, number))
    return discord_api.html_to_md(bot.bad_name_text([(name, bot.short_package_name(stem, number))], shortened))
