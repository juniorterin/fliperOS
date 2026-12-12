"""Os testes do robo do Discord (server/discord-bot). Rodam na imagem dele, com o repositorio montado:

    docker build -f server/discord-bot/Dockerfile -t fliperos-discord-bot .
    docker run --rm -v "$PWD:/repo" -w /repo/server/discord-bot fliperos-discord-bot python -m unittest -v tests.test_discord_bot
"""
import importlib.util
import struct
import sys
import tempfile
import unittest
import zipfile
import zlib
from importlib.machinery import SourceFileLoader
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import logic  # noqa: E402
import packages  # noqa: E402

discord_api = packages.discord_api
PT, EN = logic.FLAGS['pt'], logic.FLAGS['en']


def png(width=8, height=6):
    raw = b''.join(b'\0' + bytes([40, 120, 220]) * width for _ in range(height))

    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)

    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def make_zip(path, name='Street Fighter 4'):
    cfg = ('name=%s\nplatform=windows\nexe=SF4.exe\nmode=480i\ncategory=Fighter / Versus\n'
           'controls=joy8\nbuttons=6\nplayers=2\nyear=2008\ndeveloper=Capcom\n' % name)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_STORED) as zf:
        zf.writestr(name + '.cfg', cfg)
        zf.writestr(name + '.png', png())
        zf.writestr(name + '.logo.png', png(16, 4))
        zf.writestr(name + '.txt', 'Street fighters from around the world meet again.\n')
        zf.writestr(name + '.key', 'p1_b1=Z\np1_start=ENTER\n')
        zf.writestr('%s/SF4.exe' % name, b'MZ' + b'x' * 2000)
    return Path(path).read_bytes()


class TextTests(unittest.TestCase):
    """O HTML do Telegram vira markdown do Discord."""

    def test_tags_entities_and_links(self):
        md = discord_api.html_to_md('<b>Nome</b> <code>a_b.zip</code> x_y &lt;ok&gt; <a href="https://x.y/a_b">o link</a>')
        self.assertEqual(md, '**Nome** `a_b.zip` x\\_y <ok> [o link](<https://x.y/a_b>)')

    def test_a_bare_link_keeps_its_underscores(self):
        self.assertEqual(discord_api.html_to_md('veja https://t.me/a_b agora'), 'veja https://t.me/a_b agora')

    def test_a_line_start_does_not_become_a_title_or_a_quote(self):
        self.assertEqual(discord_api.html_to_md('# um\n&gt; dois'), '\\# um\n\\> dois')

    def test_long_texts_are_cut_on_paragraphs(self):
        parts = discord_api.chunks('a' * 1500 + '\n\n' + 'b' * 1500)
        self.assertEqual(parts, ['a' * 1500, 'b' * 1500])
        self.assertTrue(all(len(p) <= 2000 for p in discord_api.chunks('palavra ' * 1000)))


class LogicTests(unittest.TestCase):
    def test_what_a_file_is(self):
        self.assertEqual(logic.file_kind('Street_Fighter.fliperos-customgame.zip'), 'package')
        self.assertEqual(logic.file_kind('Neon.fliperos-theme.zip'), 'package')
        self.assertEqual(logic.file_kind('Big.fliperos-customgame.zip.002'), 'part')
        self.assertEqual(logic.file_kind('COTTOn_fliperos_customgame_zip.002'), 'badname')
        self.assertIsNone(logic.file_kind('foto.png'))

    def test_package_links(self):
        text = ('olha <https://github.com/x/y/releases/download/v1/Jogo.fliperos-customgame.zip> e '
                'https://h.example/T%20A.fliperos-theme.zip?sig=1 https://github.com/x/y')
        links = logic.package_links(text)
        self.assertEqual(links, ['https://github.com/x/y/releases/download/v1/Jogo.fliperos-customgame.zip',
                                 'https://h.example/T%20A.fliperos-theme.zip?sig=1'])
        self.assertEqual(logic.link_file_name(links[1]), 'T A.fliperos-theme.zip')

    def test_the_translations_reply_has_the_other_three_languages_in_order(self):
        done = {'src': 'en', 'out': {'it': 'ciao', 'pt': 'oi', 'es': 'hola'}}
        self.assertEqual(logic.translations_reply(done), '%s oi\n\n%s hola\n\n%s ciao' % (PT, logic.FLAGS['es'], logic.FLAGS['it']))
        self.assertIsNone(logic.translations_reply({}))
        self.assertIsNone(logic.translations_reply({'src': 'other', 'out': {}}))

    def test_a_language_channel_answers_only_a_message_in_another_language(self):
        done = {'src': 'en', 'out': {'pt': 'oi', 'es': 'hola', 'it': 'ciao'}}
        self.assertEqual(logic.local_translation(done, 'pt'), PT + ' oi')
        self.assertIsNone(logic.local_translation(done, 'en'))
        self.assertEqual(logic.text_in(done, 'hi', 'es'), 'hola')
        self.assertEqual(logic.text_in(done, 'hi', 'en'), 'hi')
        self.assertEqual(logic.text_in(None, 'ok 👍', 'it'), 'ok 👍')

    def test_the_copy_name(self):
        name = logic.copy_name('it', 'Discord Fan ' + 'x' * 100)
        self.assertTrue(name.startswith(logic.FLAGS['it'] + ' '))
        self.assertNotIn('discord', name.lower())
        self.assertLessEqual(len(name), 80)

    def test_a_long_copy_keeps_the_reply_line_and_the_links(self):
        text = logic.copy_content('z' * 3000, logic.quote_line('Ana_B', 'https://discord.com/channels/1/2/3'), ['📎 [a](<u>)'])
        self.assertLessEqual(len(text), 2000)
        self.assertTrue(text.startswith('-# ↪ [Ana\\_B](<https://discord.com/channels/1/2/3>)\n'))
        self.assertTrue(text.endswith('📎 [a](<u>)'))


class FakeApi:
    def __init__(self, refuse=()):
        self.calls, self.refuse = [], refuse

    def send(self, channel, content='', files=(), reply_to=None, suppress_embeds=True):
        names = [name for name, _ in files]
        if any(n in self.refuse for n in names):
            raise discord_api.DiscordError('Discord refused POST: 413 Request entity too large', 413)
        self.calls.append(('send', channel, content, names, reply_to))
        return {'id': str(len(self.calls))}

    def send_long(self, channel, content, reply_to=None):
        for n, part in enumerate(discord_api.chunks(content)):
            self.send(channel, part, reply_to=reply_to if n == 0 else None)

    def edit(self, channel, message, content):
        self.calls.append(('edit', channel, message, content))


class PackageTests(unittest.TestCase):
    """O card de um pacote, pelo robo do Telegram (tools/telegram-customgame.py), no canal dos pacotes do Discord."""

    @classmethod
    def setUpClass(cls):
        cls.bot = packages.load_telegram_bot()
        with tempfile.TemporaryDirectory() as tmp:
            cls.zip = make_zip(Path(tmp) / 'sf4.zip')

    def payload(self, **over):
        base = {'chat_id': 1, 'thread_id': 10, 'message_id': 55, 'file_id': 'https://cdn.discordapp.com/attachments/sf4',
                'file_name': 'Street_Fighter_4.fliperos-customgame.zip', 'file_size': len(self.zip), 'from': 'Ana',
                'username': 'ana', 'source': 'attachment', 'jump_url': 'https://discord.com/channels/1/10/55'}
        return dict(base, **over)

    def post(self, api, payload, upload_max=10 << 20):
        with mock.patch.object(packages, 'download', return_value=self.zip):
            return packages.post(api, payload, 20, upload_max, self.bot, out=lambda line: None)

    def test_an_attachment_becomes_a_card_in_the_files_channel(self):
        api = FakeApi()
        self.assertEqual(self.post(api, self.payload()), 'posted: Street Fighter 4')
        sends = [c for c in api.calls if c[0] == 'send']
        album, notice = sends[0], sends[-1]
        self.assertEqual(album[1], 20)
        self.assertEqual(album[3], ['snap.png', 'logo.png'])
        self.assertIn('**Street Fighter 4**', album[2])
        self.assertIn('Ana (@ana)', album[2])
        text = '\n'.join(c[2] for c in sends)
        for part in ('Modo de vídeo: 480i', 'Video mode: 480i', 'Capcom', PT, EN):
            self.assertIn(part, text)
        self.assertNotIn('<b>', text)
        # O arquivo de novo no canal dos pacotes, e onde ele foi mandado, o aviso com o canal.
        self.assertIn(['Street_Fighter_4.fliperos-customgame.zip'], [c[3] for c in sends])
        self.assertEqual((notice[1], notice[4]), (10, 55))
        self.assertIn('<#20>', notice[2])
        self.assertNotIn('tópico', notice[2])

    def test_a_package_sent_in_the_files_channel_gets_the_card_as_a_reply(self):
        api = FakeApi()
        self.post(api, self.payload(thread_id=20))
        self.assertTrue(all(c[1] == 20 and c[4] == 55 for c in api.calls if c[0] == 'send'))
        self.assertEqual(len([c for c in api.calls if c[3]]), 1)       # so o album: o arquivo ja esta ali

    def test_art_the_server_refuses_leaves_the_album(self):
        api = FakeApi(refuse=('logo.png',))
        self.assertEqual(self.post(api, self.payload()), 'posted: Street Fighter 4')
        self.assertNotIn('logo.png', [n for c in api.calls for n in c[3]])

    def test_a_link_goes_as_the_link(self):
        api = FakeApi()
        url = 'https://github.com/x/y/releases/download/v1/Street_Fighter_4.fliperos-customgame.zip'
        self.post(api, self.payload(source='link', file_id=url, file_name=url.rsplit('/', 1)[1]))
        document = [c for c in api.calls if url in c[2]]
        self.assertEqual(len(document), 1)
        self.assertEqual(document[0][3], [])

    def test_a_package_too_big_to_attach_again_goes_as_a_link_to_the_message(self):
        api = FakeApi()
        self.post(api, self.payload(), upload_max=1000)
        self.assertTrue(any('https://discord.com/channels/1/10/55' in c[2] for c in api.calls))

    def test_a_bad_package_gets_the_problems_where_it_was_sent(self):
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(Path(tmp) / 'bad.zip', 'w') as zf:
                zf.writestr('nada.txt', 'x')
            data = (Path(tmp) / 'bad.zip').read_bytes()
        api = FakeApi()
        with mock.patch.object(packages, 'download', return_value=data):
            result = packages.post(api, self.payload(file_size=len(data)), 20, 10 << 20, self.bot, out=lambda line: None)
        self.assertTrue(result.startswith('refused'), result)
        self.assertEqual([(c[1], c[4]) for c in api.calls], [(10, 55)])

    def test_the_bad_name_answer(self):
        text = packages.bad_name_reply(self.bot, 'COTTOn_fliperos_customgame_zip.002')
        self.assertIn('`COTTOn.fliperos-customgame.zip.002`', text)
        self.assertNotIn('<code>', text)
        self.assertIsNone(packages.bad_name_reply(self.bot, 'COTTOn.fliperos-customgame.zip'))


class FakeTelegram:
    """O Telegram de mentira do robo dos pacotes: cada mensagem ganha um numero, a partir de 900."""

    def __init__(self, data):
        self.data, self.calls = data, []

    def answer(self, *call):
        self.calls.append(call)
        return {'message_id': 899 + len(self.calls)}

    def download(self, file_id):
        return self.data

    def message(self, chat, text, thread=None, reply=None):
        return self.answer('message', text, thread, reply)

    def album(self, chat, items, caption, thread=None, reply=None):
        return [self.answer('album', caption, thread, reply)]

    def document(self, chat, file_id, caption, thread=None, reply=None):
        return self.answer('document', caption, thread, reply)


class TelegramToDiscordTests(unittest.TestCase):
    """Um pacote mandado no Telegram: o mesmo card no canal dos pacotes do Discord, com o link para o arquivo no
    Telegram no lugar do arquivo (DiscordMirror no tools/telegram-customgame.py)."""
    ENV = {'TELEGRAM_FILES_TOPIC': '578', 'DISCORD_BOT_TOKEN': 'T', 'DISCORD_FILES_CHANNEL': '20'}

    @classmethod
    def setUpClass(cls):
        cls.bot = packages.load_telegram_bot()
        cls.tool = cls.bot.load_tool()
        with tempfile.TemporaryDirectory() as tmp:
            cls.zip = make_zip(Path(tmp) / 'sf4.zip')

    def payload(self, **over):
        base = {'chat_id': -1001234, 'chat_username': 'fliperos15khz', 'message_id': 55, 'thread_id': 0, 'file_id': 'F',
                'file_name': 'Street Fighter 4.fliperos-customgame.zip', 'file_size': len(self.zip), 'from': 'Ana',
                'username': 'ana'}
        return dict(base, **over)

    def run_mirror(self, payload, env=None, refuse=()):
        tg = FakeTelegram(self.zip)
        mirror = self.bot.DiscordMirror(tg, payload, 578)
        self.assertEqual(self.bot.post_package(mirror, payload, dict(self.ENV), self.tool, out=lambda line: None),
                         'posted: Street Fighter 4')
        api = FakeApi(refuse)
        with mock.patch.object(discord_api, 'Discord', return_value=api):
            result = mirror.flush(env if env is not None else self.ENV, out=lambda line: None)
        return tg, api, result

    def test_the_card_goes_to_discord_with_the_link_of_the_file_on_telegram(self):
        tg, api, result = self.run_mirror(self.payload())
        self.assertEqual(result, 'discord: posted with 1 link(s)')
        document = next(n for n, call in enumerate(tg.calls, 900) if call[0] == 'document')
        album, text = api.calls[0], '\n'.join(c[2] for c in api.calls[1:])
        self.assertEqual((album[1], album[3]), ('20', ['snap.png', 'logo.png']))
        self.assertIn('**Street Fighter 4**', album[2])
        self.assertIn('Modo de vídeo: 480i', text)
        self.assertIn('https://t.me/fliperos15khz/%d' % document, text)
        self.assertIn('Arquivo no Telegram', text)
        # O aviso de onde esta o card (no lugar onde o zip foi mandado) e so do Telegram.
        self.assertNotIn('tópico Arquivos', text)

    def test_a_package_sent_in_the_files_topic_links_the_message_of_who_sent_it(self):
        _, api, _ = self.run_mirror(self.payload(thread_id=578))
        self.assertIn('https://t.me/fliperos15khz/55', '\n'.join(c[2] for c in api.calls))

    def test_art_discord_refuses_goes_into_the_text(self):
        _, api, result = self.run_mirror(self.payload(), refuse=('snap.png',))
        self.assertEqual(result, 'discord: posted with 1 link(s)')
        self.assertEqual([c[3] for c in api.calls if c[3]], [])
        self.assertIn('Fighter / Versus', api.calls[0][2])

    def test_without_the_discord_settings_only_telegram(self):
        tg, api, result = self.run_mirror(self.payload(), env={})
        self.assertEqual(result, 'discord: not configured')
        self.assertEqual(api.calls, [])
        self.assertTrue(tg.calls)


class AnnounceTests(unittest.TestCase):
    """As versoes e os updates tambem no canal de anuncios (tools/telegram-post.py)."""

    @classmethod
    def setUpClass(cls):
        loader = SourceFileLoader('telegram_post', str(ROOT / 'tools' / 'telegram-post.py'))
        spec = importlib.util.spec_from_loader('telegram_post', loader)
        cls.post = importlib.util.module_from_spec(spec)
        loader.exec_module(cls.post)

    def test_a_long_message_with_pictures(self):
        api = FakeApi()
        api.crosspost = lambda channel, message: None
        with tempfile.TemporaryDirectory() as tmp:
            picture = Path(tmp) / 'shot.png'
            picture.write_bytes(png(320, 240))
            text = self.post.markup('%s **Atualização 1**\n\n%s\n\n%s **Update 1**' % (PT, 'texto ' * 400, EN))
            self.post.send_discord(api, 99, [{'text': text, 'images': [picture]}], Path(tmp), sleep=lambda s: None)
        self.assertEqual(len(api.calls), 2)
        self.assertTrue(api.calls[0][2].startswith(PT + ' **Atualização 1**'))
        self.assertEqual(api.calls[1][3], ['shot.png'])
        self.assertTrue(all(len(c[2]) <= 2000 for c in api.calls))


class BotTests(unittest.TestCase):
    def test_the_invite_asks_for_what_the_bot_uses(self):
        import bot
        url = bot.invite_url(123)
        self.assertIn('client_id=123', url)
        permissions = int(url.rsplit('=', 1)[1])
        for bit in (4, 10, 11, 13, 15, 16, 29, 38):
            self.assertTrue(permissions & (1 << bit), bit)
        self.assertEqual([k for _, entries in bot.LAYOUT for k, *_ in entries], ['announce', 'files', 'pt', 'en', 'es', 'it'])

    def test_the_store_keeps_the_copies_of_a_message(self):
        import bot
        with tempfile.TemporaryDirectory() as tmp:
            store = bot.Store(Path(tmp) / 'db.sqlite')
            store.save([(1, 10, '1', 'orig', 'pt'), (2, 11, '1', 'copy', 'en')])
            self.assertEqual(store.group_of(2), '1')
            self.assertEqual(sorted(r[0] for r in store.group('1')), [1, 2])
            store.forget([1, 2])
            self.assertEqual(store.group('1'), [])
            store.set('channel:pt', 10)
            self.assertEqual(store.get('channel:pt'), '10')


if __name__ == '__main__':
    unittest.main()
