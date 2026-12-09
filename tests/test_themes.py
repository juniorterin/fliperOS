#!/usr/bin/env python3
"""Os temas das telas em HTML (docs/wiki/Themes.md): o instalador
config/fliperos-theme (zip seguro, manifesto, troca de versao, o .erro.txt, o
zip ainda chegando), a escolha do tema de cada parte, o servidor local da casca
(gui/uiserver.py: token, caminhos, CSP) e o tema Esqueleto que vem na imagem.

    python3 tests/test_themes.py
"""
import http.client
import importlib.util
import io
import json
import os
import re
import stat
import sys
import tempfile
import time
import unittest
import zipfile
from importlib.machinery import SourceFileLoader
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
GUI = ROOT / 'fliperos-setup/gui'
SYSTEM_THEMES = GUI / 'themes'


def load(name, path):
    loader = SourceFileLoader(name, str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(module)
    return module


theme = load('fliperos_theme', ROOT / 'config/fliperos-theme')
sys.path.insert(0, str(GUI))
import uiserver  # noqa: E402


def manifest(**over):
    data = {'id': 'neon', 'name': 'Neon', 'version': '1.0', 'author': 'Ana', 'api': 1,
            'parts': {'frontend': 'frontend/index.html'}}
    data.update(over)
    return data


def make_zip(path, files, prefix='', links=(), encrypted=()):
    """Um zip com FILES ({nome: bytes ou str}); links: nomes que viram link
    simbolico; encrypted: nomes marcados como cifrados."""
    with zipfile.ZipFile(path, 'w') as zf:
        for name, data in files.items():
            info = zipfile.ZipInfo(prefix + name, date_time=(2026, 12, 1, 0, 0, 0))
            info.create_system = 3
            mode = stat.S_IFLNK | 0o777 if name in links else stat.S_IFREG | 0o644
            info.external_attr = mode << 16
            zf.writestr(info, data if isinstance(data, bytes) else data.encode())
    if encrypted:
        # O zipfile zera os flags ao gravar: o "tem senha" entra no diretorio central depois.
        with zipfile.ZipFile(path, 'a') as zf:
            for info in zf.infolist():
                if info.filename in [prefix + n for n in encrypted]:
                    info.flag_bits |= 1
            zf._didModify = True
    return path


def good_files(**over):
    files = {'theme.json': json.dumps(manifest(**over)), 'frontend/index.html': '<!doctype html><p>neon</p>',
             'frontend/main.js': 'fliperos.ready();', 'frontend/style.css': 'p{color:red}'}
    return files


class ThemeEnv(unittest.TestCase):
    """Cada teste com a sua ~/themes, a configuracao e o cache em pastas temporarias."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.themes = self.dir / 'themes'
        self.themes.mkdir()
        self.env = mock.patch.dict(os.environ, {
            'FLIPEROS_THEMES': str(self.themes), 'FLIPEROS_THEMES_CONFIG': str(self.dir / 'config'),
            'FLIPEROS_THEMES_CACHE': str(self.dir / 'cache'), 'FLIPEROS_SYSTEM_THEMES': str(SYSTEM_THEMES)})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def zip(self, name='neon.fliperos-theme.zip', files=None, old=True, **kw):
        path = make_zip(self.themes / name, good_files() if files is None else files, **kw)
        if old:
            past = time.time() - 120
            os.utime(path, (past, past))
        return path


class InstallTests(ThemeEnv):
    def test_a_zip_installs_in_its_folder_and_goes_away(self):
        z = self.zip()
        man = theme.install(str(z))
        self.assertEqual((man['id'], man['name'], man['version']), ('neon', 'Neon', '1.0'))
        self.assertFalse(z.exists())
        self.assertEqual((self.themes / 'neon/frontend/main.js').read_text(), 'fliperos.ready();')
        self.assertEqual(theme.take_news(), [{'installed': 'neon', 'name': 'Neon', 'version': '1.0'}])
        self.assertEqual(theme.take_news(), [])
        found = theme.themes()
        self.assertEqual(found['neon']['origin'], 'user')
        # Nenhum resto da instalacao.
        self.assertEqual(sorted(p.name for p in self.themes.iterdir()), ['neon'])

    def test_a_zip_of_the_folder_also_installs(self):
        # O zip feito clicando na pasta: tudo dentro de neon-main/.
        z = self.zip(files=good_files(), prefix='neon-main/')
        self.assertEqual(theme.install(str(z))['id'], 'neon')
        self.assertTrue((self.themes / 'neon/theme.json').is_file())

    def test_keep_leaves_the_zip(self):
        z = self.zip()
        theme.install(str(z), delete=False)
        self.assertTrue(z.exists())

    def test_the_new_version_replaces_the_old_one_whole(self):
        files = good_files()
        files['frontend/old.png'] = b'\x89PNG'
        theme.install(str(self.zip(files=files)))
        theme.install(str(self.zip(files=good_files(version='2.0'))))
        self.assertEqual(json.loads((self.themes / 'neon/theme.json').read_text())['version'], '2.0')
        self.assertFalse((self.themes / 'neon/frontend/old.png').exists())
        self.assertEqual(sorted(p.name for p in self.themes.iterdir()), ['neon'])

    def bad(self, code, files=None, name='neon.fliperos-theme.zip', **kw):
        z = self.zip(name=name, files=files, **kw)
        with self.assertRaises(theme.Bad) as cm:
            theme.install(str(z))
        self.assertEqual(cm.exception.code, code)
        self.assertTrue(z.exists(), 'a refused zip stays')
        self.assertFalse((self.themes / 'neon').exists())
        # O motivo existe nas duas linguas.
        self.assertTrue(cm.exception.text('pt') and cm.exception.text('en'))
        return cm.exception

    def test_unsafe_paths_are_refused(self):
        for evil in ('../evil.html', 'frontend/../../evil.html', '/etc/evil.html', 'C:/evil.html'):
            files = good_files()
            files[evil] = 'x'
            self.bad('unsafe', files=files)

    def test_a_link_is_refused(self):
        files = good_files()
        files['frontend/link.js'] = '/etc/passwd'
        self.bad('unsafe', files=files, links=('frontend/link.js',))

    def test_an_encrypted_file_is_refused(self):
        self.bad('encrypted', files=good_files(), encrypted=('frontend/main.js',))

    def test_only_web_files(self):
        for name in ('run.sh', 'frontend/app.exe', 'x.py', 'lib.so'):
            files = good_files()
            files[name] = 'x'
            self.bad('ext', files=files)
        # Os ocultos e o lixo do Mac/Windows nao contam (nem entram).
        files = good_files()
        files.update({'.git/config': 'x', '__MACOSX/._theme.json': 'x', 'Thumbs.db': 'x', 'frontend/.swp': 'x'})
        theme.install(str(self.zip(files=files)))
        self.assertFalse((self.themes / 'neon/.git').exists())
        self.assertFalse((self.themes / 'neon/Thumbs.db').exists())

    def test_the_name_must_be_a_theme_zip(self):
        self.bad('name', name='neon.zip')

    def test_bad_manifests(self):
        def files(**over):
            f = good_files()
            f['theme.json'] = json.dumps(dict(manifest(), **over))
            return f
        self.bad('manifest', files={'frontend/index.html': 'x', 'other/index.html': 'y'})
        self.bad('json', files=dict(good_files(), **{'theme.json': '{"id": '}))
        self.bad('id', files=files(id='Neon Theme'))
        self.bad('id', files=files(id='x' * 41))
        self.bad('reserved', files=files(id='fliperos'))
        self.bad('api', files=files(api=99))
        self.bad('missing', files=files(parts={'frontend': 'frontend/nope.html'}))
        self.bad('field', files=files(parts={'frontend': 'frontend/main.js'}))
        self.bad('field', files=files(parts={'game': 'frontend/index.html'}))
        self.bad('parts', files=files(parts={}))
        self.bad('field', files=files(screen='1080p'))
        self.bad('field', files=files(sounds={'boom': 'frontend/index.html'}))
        self.bad('field', files=files(name=''))

    def test_the_size_limit_counts_what_is_really_written(self):
        files = good_files()
        files['frontend/big.png'] = b'\0' * 4000
        with mock.patch.object(theme, 'MAX_BYTES', 2000):
            self.bad('size', files=files)
        with mock.patch.object(theme, 'MAX_FILES', 2):
            self.bad('files', files=good_files())

    def test_a_broken_zip(self):
        (self.themes / 'neon.fliperos-theme.zip').write_bytes(b'PK\x03\x04 not really')
        with self.assertRaises(theme.Bad) as cm:
            theme.install(str(self.themes / 'neon.fliperos-theme.zip'))
        self.assertEqual(cm.exception.code, 'zip')


class ScanTests(ThemeEnv):
    def test_scan_installs_what_was_dropped(self):
        self.zip()
        out = theme.scan()
        self.assertEqual(out, [{'zip': 'neon.fliperos-theme.zip', 'id': 'neon', 'name': 'Neon', 'version': '1.0'}])
        self.assertTrue((self.themes / 'neon/theme.json').is_file())
        self.assertFalse((self.themes / 'neon.fliperos-theme.zip').exists())

    def test_a_zip_still_arriving_waits(self):
        z = self.zip(old=False)
        self.assertEqual(theme.scan(), [{'zip': z.name, 'pending': True}])
        self.assertTrue(z.exists())
        # Meio copiado (o diretorio central ainda nao chegou) e novo: espera tambem.
        half = self.themes / 'half.fliperos-theme.zip'
        half.write_bytes(z.read_bytes()[:40])
        past = time.time() - 30
        os.utime(half, (past, past))
        os.utime(z, (past, past))
        out = {r['zip']: r for r in theme.scan()}
        self.assertTrue(out['half.fliperos-theme.zip']['pending'])
        self.assertEqual(out[z.name]['id'], 'neon')

    def test_a_refused_zip_gets_the_reason_once(self):
        files = good_files()
        files['evil.sh'] = 'rm -rf ~'
        z = self.zip(files=files)
        out = theme.scan()
        self.assertEqual(out[0]['error'], 'ext')
        err = Path(str(z) + '.erro.txt').read_text()
        self.assertIn('evil.sh', err)
        self.assertIn('The theme neon.fliperos-theme.zip was not installed.', err)
        self.assertIn('O tema neon.fliperos-theme.zip nao foi instalado.', err)
        # O mesmo zip nao e tentado de novo; trocado, e.
        self.assertEqual(theme.scan(), [])
        self.zip()
        self.assertEqual(theme.scan()[0]['id'], 'neon')
        self.assertFalse(Path(str(z) + '.erro.txt').exists())

    def test_leftovers_of_a_cut_install_go_away(self):
        left = self.themes / '.tmp-neon-123'
        left.mkdir()
        past = time.time() - 3600
        os.utime(left, (past, past))
        theme.scan()
        self.assertFalse(left.exists())


class ChoiceTests(ThemeEnv):
    def test_the_esqueleto_is_valid_and_has_a_frontend(self):
        man = theme.read_folder(str(SYSTEM_THEMES / 'esqueleto'))
        self.assertEqual(man['id'], 'esqueleto')
        self.assertIn('frontend', man['parts'])
        self.assertTrue(man['vertical'])
        found = theme.themes()
        self.assertEqual(found['esqueleto']['origin'], 'system')

    def test_resolve_falls_back(self):
        found = theme.themes()
        # Sem escolha (e sem o padrao "fliperos" ainda): o primeiro da imagem.
        self.assertEqual(theme.resolve('frontend', found=found)[0]['id'],
                         'fliperos' if 'fliperos' in found else 'esqueleto')
        theme.install(str(self.zip()))
        theme.activate('frontend', 'neon')
        self.assertEqual(theme.read_active(), {'frontend': 'neon'})
        man, page = theme.resolve('frontend')
        self.assertEqual((man['id'], page), ('neon', 'frontend/index.html'))
        # O Neon nao diz que aceita o monitor vertical: no vertical, o da imagem.
        self.assertNotEqual(theme.resolve('frontend', vertical=True)[0]['id'], 'neon')
        # Um que nao abriu nesta sessao fica de fora.
        self.assertNotEqual(theme.resolve('frontend', skip={'neon'})[0]['id'], 'neon')
        # So o frontend tem tema (o Matchmaker e o menu do Setup nao).
        with self.assertRaises(ValueError):
            theme.activate('menu', 'neon')
        with self.assertRaises(ValueError):
            theme.activate('frontend', 'nope')

    def test_a_folder_that_does_not_open_is_listed_with_the_reason(self):
        (self.themes / 'broken').mkdir()
        (self.themes / 'broken/theme.json').write_text('{"id": "broken"}')
        found = theme.themes()
        self.assertEqual(found['folder:broken']['error'], 'field')
        self.assertTrue(found['folder:broken']['text'])

    def test_copy_remove_and_pack(self):
        theme.copy('esqueleto', 'meu-tema', 'Meu tema')
        man = theme.read_folder(str(self.themes / 'meu-tema'))
        self.assertEqual((man['id'], man['name']), ('meu-tema', 'Meu tema'))
        # A copia vem com a skill do Claude para fazer temas (oculta: fora do zip).
        self.assertTrue((self.themes / 'meu-tema/.claude/skills/fliperos-theme/SKILL.md').is_file())
        self.assertTrue((self.themes / 'meu-tema/.claude/skills/fliperos-theme/references/themes-api.md').is_file())
        with self.assertRaises(theme.Bad):
            theme.copy('esqueleto', 'fliperos')
        out, _ = theme.pack(str(self.themes / 'meu-tema'), str(self.dir / 'meu-tema.fliperos-theme.zip'))
        with zipfile.ZipFile(out) as zf:
            self.assertFalse([n for n in zf.namelist() if '.claude' in n])
        theme.remove('meu-tema')
        self.assertFalse((self.themes / 'meu-tema').exists())
        theme.install(out, delete=False)
        self.assertEqual(theme.themes()['meu-tema']['origin'], 'user')
        # Os da imagem nao se apagam.
        with self.assertRaises(ValueError):
            theme.remove('esqueleto')

    def test_a_user_theme_with_the_id_of_a_system_one_overrides_it(self):
        files = good_files(id='esqueleto', name='Meu Esqueleto')
        theme.install(str(self.zip(name='esqueleto.fliperos-theme.zip', files=files)))
        found = theme.themes()
        self.assertEqual((found['esqueleto']['name'], found['esqueleto']['origin']), ('Meu Esqueleto', 'override'))

    def test_the_cli_list_and_activate(self):
        theme.install(str(self.zip()))
        out = io.StringIO()
        with mock.patch('sys.stdout', out):
            self.assertEqual(theme.main(['activate', 'frontend', 'neon']), 0)
            self.assertEqual(theme.main(['list', '--tsv']), 0)
        rows = {line.split('\t')[0]: line.split('\t') for line in out.getvalue().splitlines()}
        self.assertEqual(rows['neon'][3:6], ['user', 'frontend', 'frontend'])
        self.assertEqual(rows['esqueleto'][3], 'system')


class EsqueletoTests(unittest.TestCase):
    """O tema que vem na imagem: so a API publica e nada da internet."""

    def test_no_file_reaches_outside_the_cabinet(self):
        for path in (SYSTEM_THEMES / 'esqueleto').rglob('*'):
            if path.suffix in ('.html', '.css', '.js', '.json'):
                text = path.read_text()
                self.assertNotRegex(text, r'(?i)\b(https?:)?//[a-z0-9.-]+\.[a-z]{2,}', path)
                self.assertNotIn('@import url(', text, path)

    @staticmethod
    def sdk_names(block):
        """Os nomes publicos de um bloco do SDK (as chaves de primeiro nivel)."""
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        start = sdk.index(block)
        body = sdk[start:]
        indent = re.match(r'( *)', sdk[sdk.rfind('\n', 0, start) + 1:]).group(1) + '  '
        names, depth = set(), 0
        for line in body.splitlines()[1:]:
            if depth == 0 and re.match(indent + r'\}', line):
                break
            m = re.match(indent + r'(?:async )?(?:get |set )?([a-zA-Z_]+)\s*[(:,]', line)
            if depth == 0 and m:
                names.add(m.group(1))
            depth += line.count('{') - line.count('}')
            depth = max(depth, 0)
        return names

    def test_it_uses_only_the_sdk_and_all_of_it(self):
        # O Esqueleto e o exemplo de tudo o que um tema pode ter: usa cada
        # parte do SDK (os que faltam aqui o menu do Tab ja usa por ele, ou sao
        # de baixo nivel) e nada fora dele.
        html = (SYSTEM_THEMES / 'esqueleto/frontend/index.html').read_text()
        self.assertIn('src="/sdk/fliperos.js"', html)
        js = esqueleto_js()
        self.assertIn('src="js/main.js"', html)
        self.assertIn('fliperos.ready()', js)
        public = self.sdk_names('const fliperos = {') - {'_menuInput'}
        used = set(re.findall(r'fliperos\.([a-zA-Z]+)', js)) - {'js'}
        self.assertEqual(used - public, set())
        self.assertEqual(public - used, {'api', 'boot', 'call', 'off', 'sounds', 'themes'})
        library = self.sdk_names('    library: {')
        used_lib = set(re.findall(r'fliperos\.library\.([a-zA-Z]+)', js))
        # (filters: o filtersOf ja traz todos)
        self.assertLessEqual(library - used_lib, {'wanted', 'filters'})
        for media in ('"snap"', '"box"', '"title"', '"fanart"', '"logo"'):
            self.assertIn(media, js)
        self.assertIn('fliperos.marquee("screensaver"', js)
        for name in ('on', 'held', 'repeat'):
            self.assertRegex(js, r'(fliperos\.input\.%s|ev\.%s)' % (name, name))
        for ev in ('notice', 'library', 'art', 'scraped', 'credit', 'music'):
            self.assertIn('fliperos.on("%s"' % ev, js)
        for key in ('view', 'transition'):
            self.assertIn('key: "%s"' % key, js)

    def test_it_packs_and_installs_by_the_real_path(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {
                'FLIPEROS_THEMES': tmp + '/themes', 'FLIPEROS_THEMES_CONFIG': tmp + '/config',
                'FLIPEROS_THEMES_CACHE': tmp + '/cache', 'FLIPEROS_SYSTEM_THEMES': tmp + '/none'}):
            out, _ = theme.pack(str(SYSTEM_THEMES / 'esqueleto'), tmp + '/esqueleto.fliperos-theme.zip')
            man = theme.install(out)
            self.assertEqual(man['id'], 'esqueleto')
            theme.activate('frontend', 'esqueleto')
            self.assertEqual(theme.resolve('frontend')[0]['id'], 'esqueleto')


class FakeApi:
    def __init__(self, folder):
        self.folder = folder
        self.messages = []

    def theme_path(self, tid):
        return self.folder if tid == 'neon' else None

    def start_page(self):
        return '/theme/neon/frontend/index.html'

    def media(self, kind, gid):
        return None

    def get(self, name, query):
        return {'name': name, 'query': query} if name == 'boot' else None

    def connected(self, ws):
        pass

    def message(self, ws, obj):
        self.messages.append(obj)

    def disconnected(self, ws):
        pass


class ServerTests(unittest.TestCase):
    """gui/uiserver.py: so o loopback, so com o token, nada fora do tema."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        folder = Path(cls.tmp.name) / 'neon'
        (folder / 'frontend').mkdir(parents=True)
        (folder / 'frontend/index.html').write_text('<p>neon</p>')
        (folder / '.secret').write_text('x')
        (Path(cls.tmp.name) / 'outside.txt').write_text('x')
        cls.server = uiserver.Server(FakeApi(str(folder)))

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()
        cls.tmp.cleanup()

    def get(self, path, cookie=True, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.port, timeout=5)
        h = dict(headers or {})
        if cookie:
            h['Cookie'] = '%s=%s' % (uiserver.COOKIE, self.server.token)
        conn.request('GET', path, headers=h)
        res = conn.getresponse()
        body = res.read()
        conn.close()
        return res, body

    def test_it_listens_only_on_the_loopback(self):
        self.assertEqual(self.server.httpd.server_address[0], '127.0.0.1')

    def test_the_start_gives_the_cookie_only_with_the_token(self):
        res, _ = self.get('/start?token=' + self.server.token, cookie=False)
        self.assertEqual(res.status, 302)
        self.assertEqual(res.getheader('Location'), '/theme/neon/frontend/index.html')
        self.assertIn('HttpOnly', res.getheader('Set-Cookie'))
        self.assertIn('SameSite=Strict', res.getheader('Set-Cookie'))
        self.assertEqual(self.get('/start?token=wrong', cookie=False)[0].status, 403)
        self.assertEqual(self.get('/theme/neon/frontend/index.html', cookie=False)[0].status, 403)
        self.assertEqual(self.get('/api/boot', cookie=False)[0].status, 403)

    def test_files_of_the_theme_and_nothing_else(self):
        res, body = self.get('/theme/neon/frontend/index.html')
        self.assertEqual((res.status, body), (200, b'<p>neon</p>'))
        self.assertIn("default-src 'self'", res.getheader('Content-Security-Policy'))
        self.assertIn("connect-src 'self' ws://127.0.0.1:%d" % self.server.port, res.getheader('Content-Security-Policy'))
        for path in ('/theme/neon/../outside.txt', '/theme/neon/%2e%2e/outside.txt', '/theme/neon/.secret',
                     '/theme/other/frontend/index.html', '/sdk/../uiserver.py', '/fonts/../uiserver.py'):
            self.assertEqual(self.get(path)[0].status, 404, path)
        self.assertEqual(self.get('/sdk/fliperos.js')[0].status, 200)

    def test_the_api_and_the_range(self):
        res, body = self.get('/api/boot?x=1')
        self.assertEqual(json.loads(body), {'name': 'boot', 'query': {'x': '1'}})
        self.assertEqual(self.get('/api/nope')[0].status, 404)
        res, body = self.get('/theme/neon/frontend/index.html', headers={'Range': 'bytes=3-6'})
        self.assertEqual((res.status, body), (206, b'neon'))

    def test_the_websocket_wants_its_own_origin(self):
        import base64
        key = base64.b64encode(os.urandom(16)).decode()
        ws = {'Upgrade': 'websocket', 'Connection': 'Upgrade', 'Sec-WebSocket-Key': key, 'Sec-WebSocket-Version': '13'}
        self.assertEqual(self.get('/ws', headers=dict(ws, Origin='http://evil.example'))[0].status, 403)
        res, _ = self.get('/ws', headers=dict(ws, Origin=self.server.origin))
        self.assertEqual(res.status, 101)

    def test_safe_join(self):
        root = self.tmp.name + '/neon'
        self.assertTrue(uiserver.safe_join(root, 'frontend/index.html'))
        for rel in ('', '/', '../outside.txt', 'frontend/../../outside.txt', '.secret', 'frontend\\..\\..\\outside.txt'):
            self.assertIsNone(uiserver.safe_join(root, rel), rel)


class BackgroundTests(unittest.TestCase):
    """O que o backend faz em segundo plano, como o frontend classico: o scrape
    automatico (o quadro do Tab, a arte nova para a pagina) e o baixador de BIOS."""

    @classmethod
    def setUpClass(cls):
        loader = SourceFileLoader('fliperos_ui', str(GUI / 'fliperos-ui'))
        spec = importlib.util.spec_from_loader('fliperos_ui', loader)
        cls.ui = importlib.util.module_from_spec(spec)
        loader.exec_module(cls.ui)

    def fake(self, **harvest):
        import types

        class Harvest:
            def __init__(self, **kw):
                self.scanned, self.total, self.left, self.current, self.paused = True, 10, 3, None, False
                self.external, self.shown, self.followed = False, True, 0
                self.__dict__.update(kw)

            def visible(self):
                return self.shown

            def pack_line(self):
                return 'MAME LOGOS 34%'

            def follow(self):
                self.followed += 1
                return True

        class Bios:
            def refresh(self, now):
                pass

            def box(self):
                return ('62%', 'cyan', 62, 'naomi.zip')

        events = []
        be = types.SimpleNamespace(harvest=Harvest(**harvest), bios=Bios(), dirty=set(), harvest_at=0.0,
                                   fedata=types.SimpleNamespace(short_title=lambda g: g['Title']),
                                   event=lambda name, **kw: events.append((name, kw)))
        return be, events

    def test_the_tab_boxes(self):
        be, _ = self.fake(current={'Title': 'Metal Slug 6'})
        st = self.ui.Backend.status(be)
        self.assertEqual(st['harvest'], {'scanned': True, 'total': 10, 'left': 3, 'current': 'Metal Slug 6',
                                         'paused': False, 'packs': 'MAME LOGOS 34%'})
        self.assertEqual(st['bios'], {'right': '62%', 'color': 'cyan', 'pct': 62, 'info': 'naomi.zip'})
        # Com tudo feito o quadro sai do Tab.
        be.harvest.shown, be.bios = False, None
        self.assertEqual(self.ui.Backend.status(be), {'harvest': None, 'bios': None})

    def test_new_art_goes_to_the_page(self):
        be, events = self.fake()
        be.dirty.update({('mame', 'sf2'), ('naomi', 'mvsc2')})
        self.ui.Backend.background_tick(be, 10.0)
        self.assertEqual(events, [('art', {'items': ['mame:sf2', 'naomi:mvsc2']})])
        self.assertEqual(be.dirty, set())
        self.assertEqual(be.harvest.followed, 1)
        # O servico e olhado de 3 em 3 s.
        self.ui.Backend.background_tick(be, 11.0)
        self.assertEqual(be.harvest.followed, 1)

    def test_a_game_pauses_the_auto_scrape(self):
        source = (GUI / 'fliperos-ui').read_text()
        self.assertRegex(source, r'self\.harvest\.paused = True\n        try:\n            ended = self\.launcher\.play\(argv\)')


class SoundsTests(unittest.TestCase):
    """Os sons do tema por cima do Frontend sounds (o THEME SOUNDS de cada
    tema), o seletor preso em ~/media/fliperos-sounds e o marquee."""

    @classmethod
    def setUpClass(cls):
        loader = SourceFileLoader('fliperos_ui_snd', str(GUI / 'fliperos-ui'))
        spec = importlib.util.spec_from_loader('fliperos_ui_snd', loader)
        cls.ui = importlib.util.module_from_spec(spec)
        loader.exec_module(cls.ui)
        sys.path.insert(0, str(GUI))
        import fesound
        cls.fs = fesound

    def setUp(self):
        import types
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / 'fliperos-sounds'
        (self.root / 'music').mkdir(parents=True)
        (self.root / 'mine').mkdir()
        (self.root / 'mine/beep.wav').write_bytes(b'RIFF')
        os.environ['FLIPEROS_SOUNDS_DIR'] = str(self.root)
        self.theme_dir = Path(self.tmp.name) / 'neon'
        (self.theme_dir / 'snd').mkdir(parents=True)
        (self.theme_dir / 'snd/move.wav').write_bytes(b'RIFF')

        class Shared:
            def __init__(self):
                self.files, self.volumes = {}, {}

            def enabled(self):
                return True

            def file(self, e):
                return self.files.get(e, '')

            def volume(self, e):
                return self.volumes.get(e, 50)

            def set_file(self, e, v):
                self.files[e] = v

            def set_volume(self, e, v):
                self.volumes[e] = v

        class Themes:
            saved = {}

            def settings(self, tid):
                return dict(self.saved)

        played = []
        be = self.ui.Backend.__new__(self.ui.Backend)
        be.fs, be.snd = self.fs, self.fs.Frontend({}, shared=Shared())
        be.theme = {'id': 'neon', 'path': str(self.theme_dir), 'sounds': {'move': 'snd/move.wav'}}
        be.themes, be.music, be.headless = Themes(), None, False
        be.sfx = types.SimpleNamespace(play=played.append, reload_one=lambda e: None,
                                       play_file=lambda p, v: played.append(p))
        be.fefront = types.SimpleNamespace(load_config=lambda: {}, save_config=lambda cfg: None,
                                           PIXELCADE_TOOL='/opt/fliperos/bin/fliperos-pixelcade')
        be.sound_settings = self.ui.ThemeSounds(be.snd, {'move': str(self.theme_dir / 'snd/move.wav')},
                                                be.theme_sounds_on())
        be.theme_music = ''
        self.be, self.played = be, played

    def tearDown(self):
        os.environ.pop('FLIPEROS_SOUNDS_DIR', None)
        self.tmp.cleanup()

    def test_the_theme_sound_replaces_the_frontend_one(self):
        st = self.be.sound_settings
        self.assertEqual(st.file('move'), str(self.theme_dir / 'snd/move.wav'))
        self.assertEqual(st.file('enter'), '')
        rows = self.be.sounds_state()['rows']
        self.assertEqual(rows['move'], ['THEME: MOVE.WAV', 50, True])
        self.assertEqual(rows['enter'], ['DEFAULT', 50, False])
        self.assertTrue(self.be.sounds_state()['theme_sounds'])
        # THEME SOUNDS desligado: o do Frontend sounds de novo.
        self.be.themes.saved = {'sounds': False}
        self.assertFalse(self.be.theme_sounds_on())
        off = self.ui.ThemeSounds(self.be.snd, st.files, self.be.theme_sounds_on())
        self.assertEqual(off.file('move'), '')
        self.assertFalse(off.themed('move'))

    def test_the_picker_stays_in_the_sounds_folder(self):
        p = self.be.sounds_call({'op': 'pick', 'target': 'move', 'dir': '/etc'})
        self.assertEqual(os.path.realpath(p['dir']), os.path.realpath(str(self.root)))
        p = self.be.sounds_call({'op': 'pick', 'target': 'move', 'dir': str(self.root / 'mine')})
        self.assertIn(['file', 'beep.wav', str(self.root / 'mine/beep.wav')], p['entries'])
        with self.assertRaises(ValueError):
            self.be.sounds_call({'op': 'apply', 'target': 'move', 'value': '/etc/passwd'})
        self.be.sounds_call({'op': 'play_file', 'target': 'move', 'path': '/etc/passwd'})
        self.assertEqual(self.played, [])
        self.be.sounds_call({'op': 'apply', 'target': 'enter', 'value': str(self.root / 'mine/beep.wav')})
        self.assertEqual(self.be.snd.file('enter'), str(self.root / 'mine/beep.wav'))
        self.assertEqual(self.played, ['enter'])
        self.be.sounds_call({'op': 'volume', 'key': 'enter', 'step': 5})
        self.assertEqual(self.be.snd.volume('enter'), 55)
        with self.assertRaises(ValueError):
            self.be.sounds_call({'op': 'nope'})

    def test_the_marquee(self):
        from unittest import mock
        with mock.patch.object(self.ui.subprocess, 'Popen') as popen:
            self.assertTrue(self.be.marquee({'op': 'logo', 'name': 'Atomiswave', 'before': 'MAME', 'step': -1}))
            self.assertEqual(popen.call_args[0][0][1:], ['bg', 'logo', 'Atomiswave', 'MAME', '-1'])
            self.be.marquee({'op': 'screensaver', 'on': True})
            self.assertEqual(popen.call_args[0][0][1:], ['bg', 'screensaver', 'start'])
            self.assertFalse(self.be.marquee({'op': 'logo', 'name': ''}))
            with self.assertRaises(ValueError):
                self.be.marquee({'op': 'rm'})
            self.be.headless = True
            n = popen.call_count
            self.assertFalse(self.be.marquee({'op': 'home'}))
            self.assertEqual(popen.call_count, n)


def esqueleto_js():
    """Todo o JavaScript do Esqueleto (os modulos em frontend/js)."""
    return "\n".join(p.read_text() for p in sorted((SYSTEM_THEMES / 'esqueleto/frontend/js').glob('*.js')))


class MenuTests(unittest.TestCase):
    """O menu do Tab e do FliperOS (/sdk/menu), o mesmo em todo tema."""

    def test_the_sdk_brings_the_menu_and_the_drawing_library(self):
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        for src in ('/sdk/pixel/assets.js', '/sdk/pixel/pg.js', '/sdk/pixel/theme.js', '/sdk/pixel/view.js',
                    '/sdk/menu/menu.js'):
            self.assertIn(src, sdk)
            self.assertTrue((GUI / src.lstrip('/')).is_file(), src)
        view = (GUI / 'sdk/pixel/view.js').read_text()
        self.assertIn('Object.assign(V, { draw_options, draw_sounds, draw_sndpick, draw_hidden, draw_classify, '
                      'draw_rename,', view)

    def test_every_theme_opens_the_same_menu(self):
        # O Tab do tema padrao e o do Esqueleto sao o fliperos.menu.open; as
        # telas do Tab nao moram mais em tema nenhum.
        for js in ((SYSTEM_THEMES / 'fliperos/frontend/app.js').read_text(), esqueleto_js()):
            self.assertIn('fliperos.menu.open(', js)
            for gone in ('function optionsAct', 'function soundsAct', 'function classifyAct', 'function renameAct'):
                self.assertNotIn(gone, js)
        menu = (GUI / 'sdk/menu/menu.js').read_text()
        for screen in ('optionsAct', 'soundsAct', 'sndpickAct', 'hiddenAct', 'classifyAct', 'renameAct', 'deleteAct',
                       'popupAct', 'moreAct', 'cheevosAct'):
            self.assertIn('function %s(' % screen, menu)

    def test_the_game_menu_items_and_the_play_animation(self):
        # O B1 num jogo: os itens sao os do FliperOS em todo tema; o popup do
        # FliperOS e o fliperos.menu.game, e o PLAY
        # fecha o menu com a imagem dele, e a animacao de abrir o jogo e do
        # tema: a TV desligando no padrao, a tela crescendo no Esqueleto.
        menu = (GUI / 'sdk/menu/menu.js').read_text()
        self.assertIn('m.result.frame = back.copy();', menu)
        self.assertNotIn('tv_off', menu)
        app = (SYSTEM_THEMES / 'fliperos/frontend/app.js').read_text()
        self.assertIn('fliperos.menu.game(', app)
        self.assertIn('V.tv_off(fe.back, age);', app)
        for gone in ('function popupAct', 'function moreAct', 'function cheevosAct'):
            self.assertNotIn(gone, app)
        # O Esqueleto desenha o proprio menu do jogo (o visual, os icones e os
        # efeitos sao dele) com os itens do FliperOS (fliperos.menu.items).
        esq = esqueleto_js()
        self.assertIn('fliperos.menu.items(g)', esq)
        self.assertIn('id="ctx"', (SYSTEM_THEMES / 'esqueleto/frontend/index.html').read_text())
        for icon in ('play', 'fav', 'unfav', 'cheevos', 'more'):
            self.assertTrue((SYSTEM_THEMES / 'esqueleto/icons' / (icon + '.svg')).is_file(), icon)
        self.assertIn('document.body.classList.add("launching");', esq)
        self.assertIn('@keyframes launch', (SYSTEM_THEMES / 'esqueleto/frontend/style.css').read_text())

    def test_the_esqueleto_has_everything_and_its_own_art(self):
        # O tema de exemplo: as tres vistas, os sons e a musica dele, os
        # icones e emblemas dele, as fontes com as licencas e o README.
        esq = SYSTEM_THEMES / 'esqueleto'
        man = json.loads((esq / 'theme.json').read_text())
        self.assertEqual(sorted(man['sounds']), ['alert', 'back', 'close', 'enter', 'move', 'open'])
        for rel in list(man['sounds'].values()) + man['music']:
            self.assertTrue((esq / rel).is_file(), rel)
        for kind in ('cabinet', 'board', 'console', 'disc', 'handheld', 'computer', 'pinball', 'pc', 'engine', 'group'):
            self.assertTrue((esq / 'icons' / ('sys-' + kind + '.svg')).is_file(), kind)
        # O catalogo: os dez tipos, as 19 tags com os icones delas, os logos das empresas.
        cat = (esq / 'frontend/js/catalog.js').read_text()
        tags = re.findall(r'\{ id: "([a-z]+)", icon: (?:"([a-z]+)"|g =>)', cat)
        self.assertEqual(len(tags), 19)
        for tid, icon in tags:
            if icon:
                self.assertTrue((esq / 'icons' / (icon + '.svg')).is_file(), icon)
        for name in ('export function systemKind(', 'export const SYSTEM_OVERRIDES', 'export function makerBadge(',
                     'export const MONOGRAMS', 'export function region('):
            self.assertIn(name, cat)
        readme = (esq / 'README.md').read_text()
        self.assertIn('## Tags, systems and developers', readme)
        for tid, _ in tags:
            self.assertIn('| `%s` |' % tid, readme)
        for font, lic in (('PressStart2P-Regular.ttf', 'PressStart2P-OFL.txt'), ('JetBrainsMono-Bold.ttf', 'JetBrainsMono-OFL.txt'),
                          ('DejaVuSans-Bold.ttf', 'DejaVu-LICENSE.txt')):
            self.assertTrue((esq / 'fonts' / font).is_file() and (esq / 'fonts' / lic).is_file(), font)
        self.assertIn('## Recipes', (esq / 'README.md').read_text())
        js = esqueleto_js()
        self.assertIn('export const VIEWS = ["list", "tiles", "showcase"];', js)
        for feature in ('function jumpLetter(', 'function switchSystem(', 'function attractTick(', 'function openFilters(',
                        'function openVersions(', 'function openControls(', 'function musicBar(', 'fliperos.library.window('):
            self.assertIn(feature, js)

    def test_the_window_downloads_videos_one_at_a_time(self):
        # 11 <video preload> prendiam as 6 conexoes do navegador: a janela
        # baixa um de cada vez, para um blob, do mais perto da tela.
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        self.assertIn('if (winBusy) return;', sdk)
        self.assertIn('URL.revokeObjectURL(e.blob);', sdk)
        self.assertIn('order.sort((a, b) => a[0] - b[0]);', sdk)

    def test_the_memory_window(self):
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        self.assertIn('const WINDOW = { before: 10, after: 10, videos: 5, kinds: ["snap"] };', sdk)
        self.assertIn('e.el.removeAttribute("src");', sdk)
        app = (SYSTEM_THEMES / 'fliperos/frontend/app.js').read_text()
        self.assertIn('fliperos.library.window(games, first, last', app)
        self.assertIn('PG.image.prune(keep);', app)


class DocsTests(unittest.TestCase):
    """A wiki dos temas (docs/wiki/Themes.md) fala de tudo o que um tema tem:
    cada nome publico do SDK, cada evento do backend, cada midia e cada campo
    do boot. Um nome novo sem documentacao quebra aqui."""

    @classmethod
    def setUpClass(cls):
        cls.doc = (ROOT / 'docs/wiki/Themes.md').read_text()
        cls.ui = (GUI / 'fliperos-ui').read_text()

    def assertDocumented(self, words):
        missing = sorted(w for w in words if '`%s' % w not in self.doc and '.%s' % w not in self.doc)
        self.assertEqual(missing, [])

    def test_every_sdk_name(self):
        names = EsqueletoTests.sdk_names
        self.assertDocumented(names('const fliperos = {') - {'_menuInput'})
        for block in ('    library: {', '    input: {', '    menu: {', '    state: {', '    settings: {',
                      '    themes: {', '    music: {'):
            self.assertDocumented(names(block))

    def test_every_event_media_and_boot_field(self):
        events = set(re.findall(r'self\.event\("([a-z]+)"', self.ui)) - {'reload'}
        self.assertGreaterEqual(events, {'notice', 'credit', 'art', 'music', 'library', 'scraped'})
        self.assertDocumented('on("%s"' % e for e in events)
        media = re.search(r'def media_path.*?\n    def ', self.ui, re.S).group(0)
        kinds = set(re.findall(r'"([a-z]+)"', media))
        self.assertGreaterEqual(kinds, {'snap', 'box', 'logo', 'marquee', 'dmd', 'title', 'fanart', 'preview', 'texto'})
        self.assertDocumented(kinds)
        # Os campos de cima do boot (os de dentro de theme e screen ficam na
        # descricao de cada um).
        boot = re.search(r'    def boot\(self\):.*?\n    def ', self.ui, re.S).group(0)
        inner = {'id', 'name', 'version', 'settings', 'width', 'height', 'vertical', 'orientation', 'native'}
        fields = set(re.findall(r'"([a-z_]+)": ', boot[boot.index('return {'):])) - inner
        self.assertGreaterEqual(fields, {'api', 'part', 'frontend', 'first', 'theme', 'screen', 'sounds', 'credit'})
        self.assertDocumented(fields)

    def test_the_art_letters_match_the_sdk(self):
        web = (ROOT / 'config/fliperos-web').read_text()
        letters = dict(re.findall(r'\("([a-z]+)", "([a-z])"\)', re.search(r'ART_LETTERS = \(.*?\)\)\n', web, re.S).group(0)))
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        art = dict(re.findall(r'([a-z]+): "([a-z])"', re.search(r'const ART = \{[^}]*\}', sdk).group(0)))
        self.assertEqual(letters, art)
        for kind, letter in letters.items():
            self.assertIn('| `%s` | `%s` |' % (kind, letter), self.doc)


class SkillTests(unittest.TestCase):
    """A skill do Claude para fazer temas (gui/theme-skill/fliperos-theme)."""

    SKILL = GUI / 'theme-skill/fliperos-theme'

    def test_the_reference_is_the_wiki(self):
        # tools/themes/sync-skill.py copia a wiki; uma wiki nova sem a copia quebra aqui.
        self.assertEqual((self.SKILL / 'references/themes-api.md').read_text(),
                         (ROOT / 'docs/wiki/Themes.md').read_text())

    def test_the_skill_file(self):
        text = (self.SKILL / 'SKILL.md').read_text()
        head = re.match(r'---\nname: ([a-z-]+)\ndescription: (.+?)\n---\n', text)
        self.assertIsNotNone(head)
        self.assertEqual(head.group(1), 'fliperos-theme')
        self.assertLessEqual(len(head.group(2)), 1024)
        for link in re.findall(r'\]\(([^)#]+)\)', text):
            self.assertTrue((self.SKILL / link).is_file(), link)
        # Os nomes do SDK que ela cita existem.
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        for name in set(re.findall(r'fliperos\.(?:library\.|menu\.)?([a-zA-Z]+)', text)) - {'js'}:
            self.assertRegex(sdk, r'\b%s\b' % name)


class SystemFactsTests(unittest.TestCase):
    """O que o FliperOS diz a todo tema sobre cada sistema (categories()[i].system)."""

    TABLE = (
        "null,0,0,NULL,CRT,NONE,4,3,OTHER,null,null,null,null,null,null,null\n\n"
        "sega naomi,0,0,NAOM,CRT,NONE,-4,3,ARCADE,Sega,1998,Naomi,56,rom,null,null\n"
        "naomi\n\n"
        "nintendo snes,256,224,SNES,CRT,NONE,4,3,CONSOLE,Nintendo,1991,Super Nintendo Entertainment System,4,rom,joystick (8-way),4\n"
        "super nintendo\nsnes\n\n"
        "sony playstation,640,480,PSX,CRT,NONE,4,3,CONSOLE,Sony,1994,PlayStation,9,iso,joystick (8-way),2\n"
        "playstation\n"
    )

    @classmethod
    def setUpClass(cls):
        loader = SourceFileLoader('fliperos_ui_sys', str(GUI / 'fliperos-ui'))
        spec = importlib.util.spec_from_loader('fliperos_ui_sys', loader)
        cls.ui = importlib.util.module_from_spec(spec)
        loader.exec_module(cls.ui)

    def backend(self, folder):
        import types
        be = self.ui.Backend.__new__(self.ui.Backend)
        be._systems = None
        be.fedata = types.SimpleNamespace(web=types.SimpleNamespace())
        with mock.patch.dict(os.environ, {'FLIPEROS_SYSLOGO': '/nonexistent', 'FLIPEROS_SYSLOGO_DATA': folder}):
            be.system_table()
        return be

    def test_the_facts_by_name_alias_and_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, 'data_systems.txt').write_text(self.TABLE)
            be = self.backend(tmp)
            naomi = be.system_facts({'key': 'naomi', 'name': 'Naomi'})
            self.assertEqual((naomi['type'], naomi['maker'], naomi['year'], naomi['label'], naomi['vertical'], naomi['media']),
                             ('arcade', 'Sega', 1998, 'Naomi', True, 'rom'))
            snes = be.system_facts({'key': 'retroarch/snes9x', 'name': 'Super Nintendo (Snes9x)', 'platform': 'snes'})
            self.assertEqual((snes['type'], snes['label'], snes['resolution'], snes['controllers'], snes['control']),
                             ('console', 'Super Nintendo Entertainment System', [256, 224], 4, 'joystick (8-way)'))
            self.assertEqual(be.system_facts({'key': 'ps1', 'name': 'DuckStation', 'platform': 'playstation'})['media'], 'disc')
            # Os que a tabela nao tem: a Chihiro (pela pasta), e um grupo da pessoa (None).
            self.assertEqual(be.system_facts({'key': 'chihiro', 'name': 'Sega Chihiro'})['maker'], 'Sega')
            self.assertIsNone(be.system_facts({'key': 'custom/Grupo 1', 'name': 'Grupo 1'}))


class ShellTests(unittest.TestCase):
    """A casca (gui/fliperos-ui-shell, gui/uishell.qml) so navega no gabinete."""

    def test_the_network_lockdown(self):
        shell = (GUI / 'fliperos-ui-shell').read_text()
        for flag in ('--proxy-server=http://127.0.0.1:9', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
                     '--disable-lcd-text'):
            self.assertIn(flag, shell)
        self.assertIn('QT_QPA_EGLFS_DISABLE_INPUT', shell)
        qml = (GUI / 'uishell.qml').read_text()
        self.assertIn('WebEngineView.IgnoreRequest', qml)
        self.assertIn('layer.enabled: true', qml)
        self.assertIn('layer.smooth: smoothLayer', qml)

    def test_the_session_falls_back_to_the_classic_frontend(self):
        session = (ROOT / 'config/fliperos-session').read_text()
        self.assertIn("grep -qx 'ui_engine=web'", session)
        self.assertIn('rc=75', session)
        backend = (GUI / 'fliperos-ui').read_text()
        self.assertIn('EXIT_FALLBACK = 75', backend)


if __name__ == '__main__':
    unittest.main()
