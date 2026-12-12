"""O robo do servidor do FliperOS no Discord: faz ali o que os robos fazem no grupo do Telegram (t.me/fliperos15khz).

- Canais de idioma (portugues, english, espanol, italiano): o que alguem escreve num aparece nos outros tres, traduzido,
  com o nome e a foto de quem escreveu e a bandeira do canal de onde veio (um webhook por canal). Uma mensagem num idioma
  que nao e o do canal ganha ali a traducao para o idioma do canal. Anexos vao junto; respostas levam a linha de quem
  responderam; uma mensagem editada edita as copias, e apagada, apaga.
- Os outros canais: cada mensagem ganha uma resposta com as traducoes nos outros tres idiomas (editada, a resposta muda;
  apagada, a resposta sai). O canal dos pacotes e o de anuncios ficam sem traducao.
- Pacotes de jogo custom e temas (.fliperos-customgame.zip, .fliperos-theme.zip), como anexo ou link direto, em
  qualquer canal: o card no canal dos pacotes (server/discord-bot/packages.py, o mesmo robo do Telegram). Um nome que o
  gabinete nao reconhece ganha a resposta com o nome certo.
- Os anuncios das versoes e updates nao passam por aqui: o tools/telegram-post.py posta pela API (README.md).

A traducao e a do Worker do Telegram (Gemma 4, POST /translate). Os canais o robo cria sozinho na primeira vez (e acha
de novo se forem renomeados: o id fica guardado). Configuracao: variaveis de ambiente, no README.md."""
import asyncio
import io
import logging
import os
import sqlite3
import time
from functools import partial
from pathlib import Path

import aiohttp
import discord

import logic
import packages

log = logging.getLogger('fliperos')

TOKEN = os.environ.get('DISCORD_BOT_TOKEN', '')
GUILD_ID = int(os.environ.get('DISCORD_GUILD_ID') or 0)
TRANSLATE_URL = os.environ.get('TRANSLATE_URL', '')
TRANSLATE_KEY = os.environ.get('TRANSLATE_KEY', '')
DATA_DIR = Path(os.environ.get('DATA_DIR') or '/data')
SKIP_CHANNELS = {int(x) for x in os.environ.get('SKIP_CHANNELS', '').replace(' ', '').split(',') if x.isdigit()}
WEBHOOK_NAME = 'FliperOS ponte'
KEEP_DAYS = 120     # as linhas da ponte (qual mensagem e copia de qual) ficam esse tempo

# Os canais que o robo cria (a chave e o que fica guardado; o nome e o da primeira vez, pode trocar depois).
LAYOUT = [
    ('📢 FliperOS', [
        ('announce', '📢-anúncios', 'FliperOS: versões e updates · releases and updates', True),
        ('files', '📦-files', 'Pacotes de jogo custom e temas: mande o .fliperos-customgame.zip ou .fliperos-theme.zip em '
                             'qualquer canal e o card sai aqui · Custom game packages and themes: send the .zip in any '
                             'channel and its card shows up here', False),
    ]),
    ('🌍 Idiomas · Languages', [
        ('pt', '🇧🇷-português', 'Escreva em português: aparece traduzido nos outros canais de idioma.', False),
        ('en', '🇺🇸-english', 'Write in English: it shows up translated in the other language channels.', False),
        ('es', '🇪🇸-español', 'Escribe en español: aparece traducido en los otros canales de idioma.', False),
        ('it', '🇮🇹-italiano', 'Scrivi in italiano: appare tradotto negli altri canali di lingua.', False),
    ]),
]


class Store:
    """O SQLite no volume: os ids dos canais e qual mensagem e copia de qual."""

    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.executescript(
            'CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);'
            'CREATE TABLE IF NOT EXISTS bridge (msg_id INTEGER PRIMARY KEY, channel_id INTEGER NOT NULL, grp TEXT NOT NULL,'
            ' kind TEXT NOT NULL, lang TEXT, at INTEGER);'
            'CREATE INDEX IF NOT EXISTS bridge_grp ON bridge (grp);')
        self.db.execute('DELETE FROM bridge WHERE at < ?', (int(time.time()) - KEEP_DAYS * 86400,))
        self.db.commit()

    def get(self, key):
        row = self.db.execute('SELECT value FROM settings WHERE key = ?', (key,)).fetchone()
        return row[0] if row else None

    def set(self, key, value):
        self.db.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, str(value)))
        self.db.commit()

    def save(self, rows):
        now = int(time.time())
        self.db.executemany('INSERT OR REPLACE INTO bridge (msg_id, channel_id, grp, kind, lang, at) VALUES (?, ?, ?, ?, ?, ?)',
                            [(m, c, g, k, l or '', now) for m, c, g, k, l in rows])
        self.db.commit()

    def group(self, grp):
        return self.db.execute('SELECT msg_id, channel_id, kind, lang FROM bridge WHERE grp = ?', (grp,)).fetchall()

    def group_of(self, msg_id):
        row = self.db.execute('SELECT grp FROM bridge WHERE msg_id = ?', (msg_id,)).fetchone()
        return row[0] if row else None

    def forget(self, ids):
        self.db.executemany('DELETE FROM bridge WHERE msg_id = ?', [(i,) for i in ids])
        self.db.commit()


class FliperBot(discord.Client):
    def __init__(self, store):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents, allowed_mentions=discord.AllowedMentions.none())
        self.store = store
        self.guild_obj = None
        self.channels = {}          # chave do LAYOUT -> id
        self.hooks = {}             # canal -> webhook
        self.http_session = None
        self.queue = asyncio.Queue()
        self.cards_bot = None       # o tools/telegram-customgame.py, carregado na primeira vez
        self.api = packages.discord_api.Discord(TOKEN)

    async def setup_hook(self):
        self.http_session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25))
        self.loop.create_task(self.package_worker())

    async def close(self):
        if self.http_session:
            await self.http_session.close()
        await super().close()

    # ── Os canais ──

    async def on_ready(self):
        guild = self.get_guild(GUILD_ID) if GUILD_ID else (self.guilds[0] if len(self.guilds) == 1 else None)
        if guild is None:
            log.error('the bot is in %d servers and DISCORD_GUILD_ID is %s: set DISCORD_GUILD_ID. Invite link: %s',
                      len(self.guilds), GUILD_ID or 'not set', invite_url(self.application_id))
            return
        self.guild_obj = guild
        try:
            await self.ensure_channels(guild)
        except discord.Forbidden:
            log.error('the bot cannot create channels in %s: give it the Manage Channels permission (README.md)', guild.name)
        log.info('ready on %s: %s', guild.name, ', '.join('%s=%s' % kv for kv in self.channels.items()))

    async def ensure_channels(self, guild):
        for category_name, entries in LAYOUT:
            category = None
            for key, name, topic, news in entries:
                saved = self.store.get('channel:' + key)
                channel = guild.get_channel(int(saved)) if saved else None
                if channel is None:
                    channel = discord.utils.get(guild.text_channels, name=name)
                if channel is None:
                    if category is None:
                        category = discord.utils.get(guild.categories, name=category_name) or \
                            await guild.create_category(category_name)
                    channel = await self.create_channel(guild, name, category, topic, news)
                    log.info('created #%s', name)
                self.channels[key] = channel.id
                self.store.set('channel:' + key, channel.id)

    async def create_channel(self, guild, name, category, topic, news):
        if news:
            # Um canal de anuncios (que outros servidores podem seguir) so existe num servidor Comunidade.
            try:
                return await guild.create_text_channel(name, category=category, topic=topic, news=True)
            except discord.HTTPException:
                pass
        return await guild.create_text_channel(name, category=category, topic=topic)

    def lang_of(self, channel_id):
        for lang in logic.NAMES:
            if self.channels.get(lang) == channel_id:
                return lang
        return ''

    def skipped(self, channel):
        ids = {channel.id, getattr(channel, 'parent_id', None)}
        return bool(ids & ({self.channels.get('files'), self.channels.get('announce')} | SKIP_CHANNELS))

    def mine(self, guild):
        return self.guild_obj is not None and guild is not None and guild.id == self.guild_obj.id

    async def webhook(self, channel_id):
        hook = self.hooks.get(channel_id)
        if hook:
            return hook
        channel = self.get_channel(channel_id)
        hook = next((h for h in await channel.webhooks() if h.name == WEBHOOK_NAME and h.token), None)
        if hook is None:
            hook = await channel.create_webhook(name=WEBHOOK_NAME)
        self.hooks[channel_id] = hook
        return hook

    # ── A traducao (o Worker do Telegram) ──

    async def translate(self, text):
        if not text.strip() or not TRANSLATE_URL:
            return None
        for attempt in range(2):
            try:
                async with self.http_session.post(TRANSLATE_URL, json={'text': text},
                                                  headers={'x-fliperos-key': TRANSLATE_KEY}) as r:
                    if r.status == 200:
                        done = await r.json()
                        return done if done.get('src') else None
                    log.error('translate: the Worker answered %s', r.status)
                    if r.status == 403:
                        return None
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                log.error('translate: %s', exc or type(exc).__name__)
        return None

    # ── As mensagens ──

    async def on_message(self, message):
        if not self.mine(message.guild) or message.author.bot or message.webhook_id:
            return
        if message.type not in (discord.MessageType.default, discord.MessageType.reply):
            return
        files = [a for a in message.attachments if logic.file_kind(a.filename)]
        links = logic.package_links(message.content)
        lang = self.lang_of(message.channel.id)
        try:
            if lang:
                # Um pacote num canal de idioma tambem vai aos outros, e o card sai no canal dos pacotes.
                await self.bridge(message, lang)
            elif not files and not links and not self.skipped(message.channel):
                await self.translate_here(message)
        except Exception:
            log.exception('message %s', message.id)
        for attachment in files:
            await self.package_file(message, attachment)
        for url in links:
            await self.queue.put(('link', message, url))

    async def package_file(self, message, attachment):
        kind = logic.file_kind(attachment.filename)
        if kind == 'package':
            await self.queue.put(('attachment', message, attachment))
        elif kind == 'part':
            await message.reply(logic.PART_TEXT, mention_author=False, suppress_embeds=True)
        elif kind == 'badname':
            text = packages.bad_name_reply(self.load_cards_bot(), attachment.filename)
            if text:
                for part in packages.discord_api.chunks(text):
                    await message.reply(part, mention_author=False)

    async def compose(self, message, done, lang, target):
        """O texto de uma copia no canal target (idioma lang): a linha da resposta, o texto e os links do que nao vai
        como anexo."""
        quote = ''
        ref = message.reference
        if ref and ref.message_id:
            replied = ref.resolved if isinstance(ref.resolved, discord.Message) else None
            name = replied.author.display_name if replied else '?'
            if replied and replied.webhook_id and replied.author.name:
                name = replied.author.name.split(' ', 1)[-1]          # a copia: "🇧🇷 Nome"
            grp = self.store.group_of(ref.message_id)
            there = [r for r in self.store.group(grp) if r[1] == target] if grp else []
            url = packages.discord_api.jump_url(message.guild.id, target, there[0][0]) if there else ''
            quote = logic.quote_line(name, url)
        limit = message.guild.filesize_limit
        extras = ['\U0001F4CE [%s](<%s>)' % (a.filename, a.url) for a in message.attachments if a.size > limit]
        extras += ['[%s](<%s>)' % (s.name, s.url) for s in message.stickers]
        return logic.copy_content(logic.text_in(done, message.content, lang), quote, extras)

    async def bridge(self, message, lang):
        text = message.content
        if text.startswith('/'):
            return
        done = await self.translate(text)
        grp = str(message.id)
        rows = [(message.id, message.channel.id, grp, 'orig', lang)]
        limit = message.guild.filesize_limit
        blobs = []
        for a in message.attachments:
            if a.size <= limit:
                blobs.append((a.filename, await a.read(), a.is_spoiler()))
        jobs = []
        local = logic.local_translation(done, lang)
        if local:
            async def answer():
                sent = await message.reply(local, mention_author=False, suppress_embeds=True)
                rows.append((sent.id, sent.channel.id, grp, 'reply', lang))
            jobs.append(answer())
        for target_lang in logic.NAMES:
            target = self.channels.get(target_lang)
            if target_lang == lang or not target:
                continue
            jobs.append(self.send_copy(message, done, lang, target_lang, target, blobs, rows, grp))
        for result in await asyncio.gather(*jobs, return_exceptions=True):
            if isinstance(result, Exception):
                log.error('bridge %s: %r', message.id, result)
        self.store.save(rows)

    async def send_copy(self, message, done, lang, target_lang, target, blobs, rows, grp):
        hook = await self.webhook(target)
        content = await self.compose(message, done, target_lang, target)
        files = [discord.File(io.BytesIO(data), filename=name, spoiler=spoiler) for name, data, spoiler in blobs]
        if not content and not files:
            return
        kwargs = dict(username=logic.copy_name(lang, message.author.display_name),
                      avatar_url=message.author.display_avatar.url, allowed_mentions=discord.AllowedMentions.none(), wait=True)
        try:
            sent = await hook.send(content=content or discord.utils.MISSING, files=files, **kwargs)
        except discord.HTTPException as exc:
            if not files or exc.status not in (400, 413):
                raise
            # Os anexos juntos passaram do que o servidor aceita: vao como links.
            links = '\n'.join('\U0001F4CE [%s](<%s>)' % (a.filename, a.url) for a in message.attachments)
            sent = await hook.send(content=logic.copy_content(content, '', [links]), **kwargs)
        rows.append((sent.id, target, grp, 'copy', target_lang))

    async def translate_here(self, message, edited=False):
        text = message.content
        if not text or text.startswith('/'):
            return
        grp = str(message.id)
        before = next((r for r in self.store.group(grp) if r[2] == 'reply'), None) if edited else None
        reply = logic.translations_reply(await self.translate(text))
        if before:
            partial_message = message.channel.get_partial_message(before[0])
            if reply:
                await partial_message.edit(content=reply)
            else:
                await partial_message.delete()
                self.store.forget([before[0]])
            return
        if reply:
            sent = await message.reply(reply, mention_author=False, suppress_embeds=True)
            self.store.save([(message.id, message.channel.id, grp, 'orig', ''), (sent.id, sent.channel.id, grp, 'reply', '')])

    # ── Editada e apagada ──

    async def on_raw_message_edit(self, payload):
        data = payload.data
        if not data.get('edited_timestamp') or data.get('webhook_id') or (data.get('author') or {}).get('bot'):
            return
        if self.guild_obj is None or payload.guild_id != self.guild_obj.id:
            return
        channel = self.get_channel(payload.channel_id)
        if channel is None:
            return
        try:
            message = await channel.fetch_message(payload.message_id)
        except discord.HTTPException:
            return
        lang = self.lang_of(channel.id)
        try:
            if lang:
                await self.bridge_edit(message, lang)
            elif not self.skipped(channel) and not logic.package_links(message.content) and \
                    not any(logic.file_kind(a.filename) for a in message.attachments):
                await self.translate_here(message, edited=True)
        except Exception:
            log.exception('edit %s', message.id)

    async def bridge_edit(self, message, lang):
        rows = [r for r in self.store.group(str(message.id)) if r[2] != 'orig']
        if not rows:
            return
        done = await self.translate(message.content)
        for msg_id, channel_id, kind, row_lang in rows:
            try:
                if kind == 'copy':
                    hook = await self.webhook(channel_id)
                    content = await self.compose(message, done, row_lang, channel_id)
                    await hook.edit_message(msg_id, content=content, allowed_mentions=discord.AllowedMentions.none())
                elif kind == 'reply':
                    local = logic.local_translation(done, lang)
                    partial_message = self.get_channel(channel_id).get_partial_message(msg_id)
                    if local:
                        await partial_message.edit(content=local)
                    else:
                        await partial_message.delete()
                        self.store.forget([msg_id])
            except discord.HTTPException as exc:
                log.error('bridge edit %s: %s', msg_id, exc)

    async def on_raw_message_delete(self, payload):
        await self.deleted([payload.message_id])

    async def on_raw_bulk_message_delete(self, payload):
        await self.deleted(list(payload.message_ids))

    async def deleted(self, ids):
        """A original apagada leva junto as copias e as traducoes dela."""
        for msg_id in ids:
            rows = self.store.group(str(msg_id))
            if not rows:
                continue
            for other, channel_id, kind, _ in rows:
                if other == msg_id:
                    continue
                channel = self.get_channel(channel_id)
                try:
                    if channel is not None:
                        await channel.get_partial_message(other).delete()
                except discord.HTTPException as exc:
                    if exc.status != 404:
                        log.error('delete copy %s: %s', other, exc)
            self.store.forget([r[0] for r in rows])

    # ── Os pacotes (um de cada vez, como o workflow do Telegram) ──

    def load_cards_bot(self):
        if self.cards_bot is None:
            self.cards_bot = packages.load_telegram_bot()
        return self.cards_bot

    async def package_worker(self):
        await self.wait_until_ready()
        while not self.is_closed():
            source, message, item = await self.queue.get()
            try:
                await self.package(source, message, item)
            except Exception:
                log.exception('package from message %s', message.id)

    async def package(self, source, message, item):
        files_channel = self.channels.get('files')
        if not files_channel:
            return
        payload = {'chat_id': message.guild.id, 'thread_id': message.channel.id, 'message_id': message.id,
                   'from': message.author.display_name, 'username': message.author.name, 'source': source,
                   'jump_url': message.jump_url}
        loop = asyncio.get_running_loop()
        if source == 'attachment':
            payload.update(file_id=item.url, file_name=item.filename, file_size=item.size)
        else:
            name = logic.link_file_name(item)
            found = await loop.run_in_executor(None, packages.probe, item)
            if not found or not found[0]:
                await message.reply(logic.LINK_BAD_TEXT % (name, name), mention_author=False, suppress_embeds=True)
                return
            payload.update(file_id=item, file_name=name, file_size=found[0])
        bot = await loop.run_in_executor(None, self.load_cards_bot)
        result = await loop.run_in_executor(None, partial(
            packages.post, self.api, payload, files_channel, message.guild.filesize_limit, bot,
            lambda line: log.info('package: %s', line)))
        log.info('package %s: %s', payload['file_name'], result)


def invite_url(application_id):
    # Ver canais, mandar mensagens (tambem em topicos), gerenciar mensagens (apagar as copias), links, anexos, historico,
    # gerenciar canais (criar os canais da primeira vez) e webhooks (as copias com o nome de quem escreveu).
    permissions = (1 << 10) | (1 << 11) | (1 << 38) | (1 << 13) | (1 << 14) | (1 << 15) | (1 << 16) | (1 << 4) | (1 << 29)
    return 'https://discord.com/oauth2/authorize?client_id=%s&scope=bot&permissions=%d' % (application_id, permissions)


def main():
    discord.utils.setup_logging(level=logging.INFO)
    if not TOKEN:
        raise SystemExit('DISCORD_BOT_TOKEN is not set (README.md)')
    if not TRANSLATE_URL or not TRANSLATE_KEY:
        log.warning('TRANSLATE_URL or TRANSLATE_KEY is not set: the messages go without translation')
    bot = FliperBot(Store(DATA_DIR / 'discord-bot.sqlite'))
    bot.run(TOKEN, log_handler=None)


if __name__ == '__main__':
    main()
