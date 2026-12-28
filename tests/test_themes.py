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
import subprocess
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
            'FLIPEROS_THEMES_CACHE': str(self.dir / 'cache'), 'FLIPEROS_SYSTEM_THEMES': str(SYSTEM_THEMES),
            # O veredito do robo do grupo (config/fliperos-verify): sem rede aqui, "offline".
            'FLIPEROS_VERIFY_URL': 'http://127.0.0.1:9/verified/', 'FLIPEROS_VERIFY_CACHE': str(self.dir / 'sha.json')})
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
        self.assertEqual(theme.take_news(), [{'installed': 'neon', 'name': 'Neon', 'version': '1.0', 'verified': False}])
        self.assertEqual(theme.take_news(), [])
        found = theme.themes()
        self.assertEqual(found['neon']['origin'], 'user')
        # Nenhum resto da instalacao.
        self.assertEqual(sorted(p.name for p in self.themes.iterdir()), ['neon'])

    def test_a_theme_fliperos_withdrew_or_flagged_does_not_install(self):
        # O veredito do robo do grupo (config/fliperos-verify); aqui um de mentira.
        stub = self.dir / 'verify'
        stub.write_text('import os, json\n'
                        'def verify(path):\n'
                        '    return json.loads(os.environ["VERDICT"])\n')
        for verdict, news in (({'state': 'verified'}, True), ({'state': 'unverified'}, False), ({'state': 'offline'}, False)):
            with mock.patch.dict(os.environ, {'FLIPEROS_VERIFY_BIN': str(stub), 'VERDICT': json.dumps(verdict)}):
                theme.install(str(self.zip()))
            self.assertEqual(theme.take_news()[0]['verified'], news)
        for verdict, why in (({'state': 'revoked', 'note': 'steals passwords'}, 'steals passwords'),
                             ({'state': 'flagged', 'clamav': 'found:JS.Miner'}, 'found:JS.Miner')):
            z = self.zip()
            with mock.patch.dict(os.environ, {'FLIPEROS_VERIFY_BIN': str(stub), 'VERDICT': json.dumps(verdict)}):
                with self.assertRaises(theme.Bad) as caught:
                    theme.install(str(z))
            self.assertEqual(caught.exception.code, 'blocked')
            self.assertIn(why, caught.exception.text('en'))
            self.assertTrue(z.exists())
        # A ferramenta quebrada nao impede o tema: fica "nao conferido".
        stub.write_text('def verify(path):\n    raise RuntimeError("boom")\n')
        with mock.patch.dict(os.environ, {'FLIPEROS_VERIFY_BIN': str(stub)}):
            self.assertEqual(theme.install(str(self.zip()))['id'], 'neon')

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

    def test_the_gallery_list(self):
        """Setup > Frontend > Themes: o FliperOS sempre primeiro (o padrao), a
        foto com o caminho inteiro, o escolhido marcado, os quebrados no fim."""
        files = good_files(name='Aurora', preview='preview.png')
        files['preview.png'] = (SYSTEM_THEMES / 'esqueleto/preview.png').read_bytes()
        theme.install(str(self.zip(files=files)))
        (self.themes / 'broken').mkdir()
        (self.themes / 'broken/theme.json').write_text('{"id": "broken"}')
        out = io.StringIO()
        with mock.patch('sys.stdout', out):
            self.assertEqual(theme.main(['list', '--gallery']), 0)
        rows = json.loads(out.getvalue())
        self.assertEqual([t['id'] for t in rows], ['fliperos', 'neon', 'esqueleto', 'broken'])
        first = rows[0]
        self.assertTrue(first['active'])
        self.assertEqual(first['parts'], ['frontend', 'matchmaker'])
        self.assertTrue(first['description']['en'] and first['description']['pt'])
        # Os da imagem trazem a foto da galeria; a de um tema da pessoa vem com o caminho inteiro.
        for t in rows[:3]:
            self.assertTrue(os.path.isfile(t['preview']), t['id'])
        self.assertTrue(rows[1]['preview'].startswith(str(self.themes)))
        self.assertTrue(rows[3]['error'])
        self.assertFalse(rows[3]['active'])
        theme.activate('frontend', 'neon')
        out = io.StringIO()
        with mock.patch('sys.stdout', out):
            theme.main(['list', '--gallery'])
        self.assertEqual([t['id'] for t in json.loads(out.getvalue()) if t['active']], ['neon'])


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
        # (filters: o filtersOf ja traz todos; kinds: as abas da tira do tema
        # padrao, o esqueleto tem uma tira so, a da aba ALL; all e filterRules:
        # o filtro completo do tema padrao, sdk/gamefilter.js)
        self.assertLessEqual(library - used_lib, {'wanted', 'filters', 'kinds', 'all', 'filterRules'})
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

    def test_a_game_that_does_not_open_at_once_tells_the_page(self):
        # O PLAY de um jogo que ainda falta algo (a barra do recomp do Neo Geo Launcher, do
        # emulador, do Wine; a pergunta; o INSERT COIN): a pagina recebe launch {opened: false}
        # e o tema desfaz a animacao de abrir. A TV desligada do padrao cobria a barra e a tela
        # ficava preta, com a musica e os sons do frontend tocando (relato do usuario).
        import types
        events = []
        be = types.SimpleNamespace(games_run=0, find=lambda gid: {'Name': 'neobombe'},
                                   event=lambda name, **kw: events.append((name, kw)))

        def bar(argv, g):
            pass                                        # a barra do recomp: o jogo ainda nao abriu

        def opens(argv, g):
            be.games_run += 1                           # run_game: a pagina fecha e abre de novo

        for flow_launch, want in ((bar, [('launch', {'opened': False})]), (opens, [])):
            events.clear()
            be.flow = types.SimpleNamespace(launch=flow_launch, push=lambda: None)
            self.ui.Backend.launch(be, 'neogeolauncher:neobombe')
            self.assertEqual(events, want)
        self.assertIn('self.games_run += 1        # (launch:', (GUI / 'fliperos-ui').read_text())
        app = (SYSTEM_THEMES / 'fliperos/frontend/app.js').read_text()
        self.assertIn('fliperos.on("launch", ev => {\n    if (ev.opened) return;\n    fe.launch_anim = null;', app)
        self.assertIn('fliperos.on("launch", ev => { if (!ev.opened) document.body.classList.remove("launching"); });',
                      esqueleto_js())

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
        self.assertRegex(source, r'self\.harvest\.paused = True\n        self\.flow\.in_game = True\n        try:\n'
                                 r'(            #[^\n]*\n)*            ended = self\.launcher\.play\(argv, game=g\)')

    def test_the_launcher_has_all_that_play_uses(self):
        # O Launcher empresta o play do classico: cada self.X que o play e os
        # metodos emprestados usam tem de existir nele (o radar_in_game faltou
        # e o jogo aberto pela pagina caia com a tela do frontend por cima).
        classic = (GUI / 'fliperos-frontend').read_text()
        ui = (GUI / 'fliperos-ui').read_text()
        launcher = ui[ui.index('class Launcher:'):ui.index('\ndef borrow(fefront):')]
        borrowed = re.search(r'for name in \(([^)]*)\):\n\s+setattr\(Launcher', ui).group(1)
        names = set()
        for method in re.findall(r'"([a-z_]+)"', borrowed):
            body = re.search(r'\n    def %s\(self.*?(?=\n    def |\nclass |\Z)' % method, classic, re.S).group(0)
            names |= set(re.findall(r'self\.([a-z_]+)', body))
        missing = sorted(n for n in names if not re.search(r'(self\.%s\b|\b%s = |def %s\(|"%s")' % (n, n, n, n), launcher)
                         and n not in re.findall(r'"([a-z_]+)"', borrowed)
                         and 'self.launcher.%s = ' % n not in ui)
        self.assertEqual(missing, [])

    def test_a_game_from_the_list_goes_as_in_the_classic_one(self):
        # O titulo da lista vai ao marquee (play com game=) e as conquistas da
        # partida ao selo (refresh_game), como no gui/fliperos-frontend.
        source = (GUI / 'fliperos-ui').read_text()
        self.assertIn('self.launcher.fd = fedata', source)
        self.assertIn('self.launcher.play(argv, game=g)', source)
        self.assertRegex(source, r'self\.lib\.played\(g, played\)\n\s+if self\.cheevos is not None:\n'
                                 r'\s+self\.cheevos\.refresh_game\(g\)')


class ControlsTests(unittest.TestCase):
    """Tab > Frontend controls num tema em HTML (gui/uicontrols.py): a logica do
    frontend classico, as teclas pelo backend e o estado em JSON."""

    @classmethod
    def setUpClass(cls):
        cls.fe = load('fliperos_frontend_controls', GUI / 'fliperos-frontend')
        import uicontrols
        uicontrols.borrow(cls.fe)
        cls.uc = uicontrols

    def setUp(self):
        import types
        import pygame
        import feinput
        self.pg, self.fi = pygame, feinput
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        conf = mock.patch.object(self.fe, 'CONFIG', str(Path(self.tmp.name) / 'frontend.json'))
        conf.start()
        self.addCleanup(conf.stop)
        mapping = mock.patch.dict(os.environ, {'FLIPEROS_BUTTONS_MAP': str(Path(self.tmp.name) / 'none.map')})
        mapping.start()
        self.addCleanup(mapping.stop)
        self.events, self.notices = [], []
        launcher = types.SimpleNamespace(commercial=False, exit_key=None, exit_combo=['coin', 'start'],
                                         menu_key=None, menu_combo=['coin', 'b1'])
        self.be = types.SimpleNamespace(
            pg=pygame, cfg={}, input=feinput.Input(pygame, feinput.load_binds(pygame, None)), launcher=launcher,
            fedata=types.SimpleNamespace(web=types.SimpleNamespace(conf_values=lambda: {})), sfx=None,
            event=lambda name, **d: self.events.append((name, d)),
            notice=lambda text, seconds=None: self.notices.append(text))
        self.c = self.uc.Controls(self.be, self.fe)

    def saved(self):
        return self.fe.load_config()

    def test_opens_on_the_first_function(self):
        self.assertFalse(self.c.active())
        snap = self.c.open()
        self.assertEqual((snap['overlay'], snap['ov']['sel'], snap['ov']['col']), ('controls', 2, 0))
        self.assertEqual([f[0] for f in snap['view']['funcs']], list(self.fi.FUNCTIONS))
        self.assertEqual(snap['view']['exit'][0], 'COIN+START')
        self.assertEqual(self.events[-1][0], 'controls')

    def test_a_key_for_a_function_is_kept(self):
        self.c.open()
        self.c.act('right')
        self.c.act('right')
        self.c.act('b1')
        self.assertEqual(self.c.ov['wait'], 'key')
        self.assertTrue(self.be.input.capture)
        self.c.act('key:%d' % self.pg.K_q)
        self.assertIsNone(self.c.ov['wait'])
        self.assertFalse(self.be.input.capture)
        first = self.fi.FUNCTIONS[0]
        self.assertEqual(self.be.input.binds[first]['key'], self.pg.K_q)
        self.assertEqual(self.saved()['controls'][first]['key'], self.pg.K_q)

    def test_the_exit_key_goes_to_the_launcher(self):
        self.c.open()
        self.c.ov['sel'] = self.fe.CONTROLS_FIRST + len(self.fi.FUNCTIONS)
        self.c.ov['col'] = 2
        self.c.act('b1')
        snap = self.c.snapshot()
        self.assertEqual((snap['overlay'], snap['ov']['which'], snap['ov']['left']), ('exitkey', 'exit', 8))
        self.c.act('key:%d' % self.pg.K_F5)
        self.assertEqual(self.be.launcher.exit_key, ['F5', 63])
        self.assertEqual(self.saved()['exit_key'], ['F5', 63])
        self.assertEqual((self.c.overlay, self.c.ov['col']), ('controls', 2))
        self.assertIn('EXIT KEY: F5', self.notices)

    def test_leaving_the_first_time_goes_to_the_guide(self):
        self.c.open()
        self.c.act('b2')
        self.assertFalse(self.c.active())
        self.assertEqual(self.events[-1], ('controls', {'screen': None, 'leave': 'guide'}))
        self.assertIs(self.saved()['controls_seen'], True)
        self.c.open()
        self.c.act('esc')
        self.assertEqual(self.events[-1], ('controls', {'screen': None, 'leave': 'options'}))

    def test_the_page_and_the_backend_are_wired(self):
        ui = (GUI / 'fliperos-ui').read_text()
        self.assertRegex(ui, r'elif self\.controls\.active\(\):\n(\s+#[^\n]*\n)*\s+self\.controls\.act\(a\)')
        self.assertIn('self.controls.tick(now)', ui)
        self.assertIn('"controls_first": self.part != "matchmaker" and not self.controls.controls_seen', ui)
        menu = (GUI / 'sdk/menu/menu.js').read_text()
        self.assertNotIn('OPEN THE CLASSIC FRONTEND FOR THIS', menu)
        self.assertIn('V.draw_capture(m, s, t)', menu)
        self.assertIn('V.draw_capture = draw_capture;', (GUI / 'sdk/pixel/view.js').read_text())
        app = (GUI / 'themes/fliperos/frontend/app.js').read_text()
        self.assertIn('if (boot.controls_first && boot.first && !SHOT && !boot.returned) firstControls();', app)


class SonarTests(unittest.TestCase):
    """O SONAR num tema em HTML (gui/uiradar.py): o radar online do classico, o
    Tab > SONAR, a pergunta, o azulejo ONLINE e o aviso."""

    @classmethod
    def setUpClass(cls):
        cls.fe = load('fliperos_frontend_sonar', GUI / 'fliperos-frontend')
        import uiradar
        uiradar.borrow(cls.fe)
        cls.ur = uiradar

    def setUp(self):
        import types
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        conf = mock.patch.object(self.fe, 'CONFIG', str(Path(self.tmp.name) / 'frontend.json'))
        conf.start()
        self.addCleanup(conf.stop)
        self.events, self.notices = [], []
        self.be = types.SimpleNamespace(
            pg=None, cfg={}, part='frontend', headless=False, fedata=types.SimpleNamespace(), sfx=None,
            lib=types.SimpleNamespace(systems=[{'key': 'mame'}], games=lambda s: []), input=None,
            flow=types.SimpleNamespace(link_game=None, overlay=None),
            event=lambda name, **d: self.events.append((name, d)),
            notice=lambda text, seconds=None: self.notices.append(text))
        self.sonar = self.ur.Sonar(self.be, self.fe)

    def test_sonar_on_off_and_time_is_up_come_in_the_notification_bar(self):
        # Todo say vem na barra das notificacoes (a vaga, feview.draw_slot); os de
        # onlinebar.NOTES com titulo e icone proprios, no classico e no tema
        # padrao (view.js NOTES e toast_of, app.js say).
        import onlinebar
        import types
        view = (GUI / 'sdk/pixel/view.js').read_text()
        rows = re.findall(r'^    "([^"]+)": \["(\w+)", "([^"]+)", "([^"]+)"\],$', view, re.M)
        table = {m[0]: m[1:] for m in rows}
        self.assertEqual(table, onlinebar.NOTES)
        self.assertIn('NOTE_SECONDS = %s;' % onlinebar.NOTE_SECONDS, view)
        app = (GUI / 'themes/fliperos/frontend/app.js').read_text()
        self.assertIn('this.toast = [text, this.clock() + (seconds || 1.6)];', app)
        self.assertIn('V.note_over(fe, surf, fe.clock())', app)
        fake = types.SimpleNamespace(toast=None)
        for text, icon in (('SONAR ON', 'sonar'), ('SONAR OFF', 'sonar_off'), ('TIME IS UP - INSERT COIN', 'coin'),
                           ('ADDED TO FAVOURITES', 'toast')):
            self.fe.Frontend.say(fake, text, 2)
            spec = onlinebar.toast_of(fake.toast[0])
            self.assertEqual((spec['kind'], spec['icon']), ('note', icon))

    def test_off_until_answered(self):
        st = self.sonar.state()
        self.assertEqual((st['available'], st['on'], st['lit'], st['notice']), (True, False, [], None))
        self.assertIsNone(self.sonar.radar)

    def test_the_answer_is_kept_and_starts_it(self):
        started, asked = [], []
        # Ligando: a internet e o servidor conferidos antes (gui/fenet.py), na
        # tela do FliperOS (o flow); ok, liga.
        def prompt(s, what, on_ok=None, on_back=None, server=False, **kw):
            asked.append((what, server))
            on_ok()
        with mock.patch.object(self.ur.Sonar, 'radar_start', lambda s: started.append(1)), \
                mock.patch.object(self.ur.Sonar, 'net_prompt', prompt):
            self.sonar.radar_answer(True)
        self.assertEqual(asked, [('THE SONAR', True)])
        self.assertEqual((started, self.fe.load_config()['radar'], self.notices[-1]), ([1], True, 'SONAR ON'))
        # Pela tela do FliperOS de verdade: ela abre conferindo (com outra aberta, nada).
        import types
        flow = types.SimpleNamespace(overlay=None, pushed=[])
        flow.net_prompt = lambda *a, **k: setattr(flow, 'overlay', 'netcheck')
        flow.push = lambda force=False: flow.pushed.append(force)
        self.be.flow = flow
        self.sonar.net_prompt('THE SONAR', server=True)
        self.assertEqual((flow.overlay, flow.pushed), ('netcheck', [True]))
        flow.overlay = 'storage'
        self.sonar.net_prompt('THE SONAR', server=True)
        self.assertEqual(flow.pushed, [True])
        self.sonar.radar_answer(False)
        self.assertEqual((self.fe.load_config()['radar'], self.notices[-1]), (False, 'SONAR OFF'))

    def test_asked_once_and_never_in_the_walks(self):
        with mock.patch('feradar.has_network', lambda: True):
            self.assertTrue(self.sonar.ask())
            self.assertFalse(self.sonar.ask())
            self.be.headless = True
            self.assertFalse(self.ur.Sonar(self.be, self.fe).ask())

    def test_every_borrowed_method_finds_what_it_calls(self):
        # Um metodo do classico usado aqui (BORROW) que chama outro do
        # Frontend: esse outro tem de estar aqui tambem (o radar_genre fora do
        # BORROW derrubou o frontend em HTML ao ligar o SONAR).
        import inspect
        own = set(vars(self.sonar)) | {n for n in dir(self.ur.Sonar)}
        for name in self.ur.BORROW:
            code = inspect.getsource(getattr(self.fe.Frontend, name))
            for called in set(re.findall(r'self\.([a-z_][a-z0-9_]*)\(', code)):
                if hasattr(self.fe.Frontend, called):
                    self.assertIn(called, own, '%s chama self.%s' % (name, called))
        self.sonar.radar_start()
        self.assertIsNotNone(self.sonar.radar)
        self.assertEqual(self.sonar.radar_genre('mame:sf2ce'), '')
        self.sonar.radar.stop()

    def test_play_finds_on_the_sonar_what_it_calls_on_the_radar(self):
        # No tema em HTML o radar do play (Launcher.radar) e este Sonar: cada
        # metodo que o play chama no radar tem de estar aqui (o set_game faltou
        # e nenhum jogo abria pela pagina).
        import inspect
        code = inspect.getsource(self.fe.Frontend.play)
        called = set(re.findall(r'\bsonar\.([a-z_][a-z0-9_]*)\(', code))
        self.assertIn('set_game', called)
        for name in called:
            self.assertTrue(callable(getattr(self.sonar, name, None)), 'play chama sonar.%s' % name)
        self.sonar.set_game(True)           # (sem radar ligado: nada)
        self.sonar.radar_start()
        try:
            self.sonar.set_game(True)
            self.assertTrue(self.sonar.radar.in_game)
            self.sonar.set_game(False)
            self.assertFalse(self.sonar.radar.in_game)
        finally:
            self.sonar.radar.stop()

    def test_no_sonar_in_the_matchmaker(self):
        self.be.part = 'matchmaker'
        self.assertFalse(self.ur.Sonar(self.be, self.fe).state()['available'])

    def test_the_drawing_is_the_classic_ones(self):
        # A pergunta, os FT e as luvas: os mesmos textos e numeros do feview/feradar.
        view = (GUI / 'sdk/pixel/view.js').read_text()
        import feview
        import feradar
        import onlinebar
        js = re.search(r'const RADAR_ASK = \[(.*?)\];', view, re.S).group(1)
        lines = [json.loads(x.replace('\\x0', '\\u000')) for x in re.findall(r'"(?:[^"\\]|\\.)*"', js)]
        self.assertEqual(lines, list(feview.RADAR_ASK))
        self.assertIn('const RADAR_TITLE = %s;' % json.dumps(feview.RADAR_TITLE), view)
        self.assertIn('const FT_STEPS = %s;' % json.dumps(list(feradar.FT_STEPS)), view)
        self.assertIn('const GLOVE_TICKS = %s;' % json.dumps([list(t) for t in feview.GLOVE_TICKS]), view)
        self.assertIn('RADAR_PERIOD = %s, RING_PERIOD = %s, HOLD_SECONDS = %s;' % (onlinebar.RADAR_PERIOD, onlinebar.RING_PERIOD, onlinebar.HOLD_SECONDS), view)

    def test_the_page_and_the_backend_are_wired(self):
        ui = (GUI / 'fliperos-ui').read_text()
        self.assertIn('self.launcher.radar = self.sonar', ui)
        self.assertRegex(ui, r'elif a == "start" and \(self\.sonar\.radar_spec\(\) is not None or self\.flow\.lan_spec\(\) is not None\):')
        self.assertIn('self.sonar.tick(now)', ui)
        self.assertIn('"radar": ("answer", "play")', ui)
        menu = (GUI / 'sdk/menu/menu.js').read_text()
        self.assertIn('radar: 17, intro: 18, similar: 19 }', menu)
        self.assertIn('else if (o === "onlinepick") V.draw_onlinepick(m, s, t);', menu)
        self.assertIn('sdk.call("radar", { op: "play", gid, ft })', menu)
        app = (GUI / 'themes/fliperos/frontend/app.js').read_text()
        self.assertIn('fe.overlay = null; fe.ov = null; afterGuide();', app)
        self.assertIn('fliperos.on("radar", setRadar);', app)

    def test_every_theme_gets_the_question_and_the_bar(self):
        # Um tema da pessoa nao desenhava o SONAR (so o padrao perguntava e
        # mostrava o aviso): o SONAR nunca ligava. Agora o SDK pergunta e
        # desenha a barra em qualquer tema, com o texto do FliperOS (o tema
        # nao muda nem esconde); so o padrao ("fliperos", id reservado) os
        # desenha ele mesmo, com o mesmo desenho.
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        self.assertIn('if (name === "radar" || name === "flow") sonarHeard(name, data);', sdk)
        self.assertIn('boot.theme.id === "fliperos"', sdk)
        # A pergunta do inicio vem sempre (o tema nao pode pular); o botao do
        # tema abre a mesma pergunta (sonar.open).
        # A pergunta do inicio vem por padrao; um tema com toggle (sonar.set) ou
        # botao (sonar.open) pode tira-la (sonar.startup = false).
        self.assertIn('if (sonarAsked || sonarDefault() || fliperos.sonar.startup === false) return;', sdk)
        self.assertIn('startup: true,', sdk)
        self.assertIn('const r = await sonarQuestion(true);', sdk)
        self.assertIn('const st = await call("radar", { op: "answer", on: !!on });', sdk)
        # A ordem do inicio: a pergunta espera o que o tema abriu (o guia),
        # nunca por cima dele (o Esqueleto a abria sobre a pagina CONTROLS).
        self.assertIn('sonarHolds.push(Promise.resolve(promise).catch(() => {}));', sdk)
        self.assertIn('await Promise.all(sonarHolds);', sdk)
        self.assertLess(sdk.index('await Promise.all(sonarHolds);'), sdk.index('sonarQuestion(false).catch'))
        self.assertIn('window.FliperOSMenu.notice(fliperos, sonarSpec, sonarFlow)', sdk)
        self.assertNotIn('sonar.notice', sdk)
        menu = (GUI / 'sdk/menu/menu.js').read_text()
        self.assertIn('else if (o === "radarask") V.draw_radarask(m, s, now);', menu)
        self.assertIn('V.draw_radar_notice(null, nSurf, nSpec, clock())', menu)
        self.assertIn('sdk.call("radar", { op: "answer", on })', menu)
        self.assertEqual(theme.DEFAULT, 'fliperos')
        with self.assertRaises(theme.Bad):
            theme.validate({'id': 'fliperos', 'name': 'X', 'parts': {'frontend': {}}}, lambda p: True)
        esq = esqueleto_js()
        self.assertNotIn('sonar.question', esq)
        self.assertIn('fliperos.sonar.set(!(S.radar && S.radar.on))', esq)
        self.assertIn('fliperos.sonar.after(fliperos.intro.play().then(openControls));', esq)
        self.assertIn('return new Promise(resolve => { pageClosed = resolve; });', esq)
        self.assertTrue((SYSTEM_THEMES / 'esqueleto/icons/sonar.svg').is_file())

    def test_the_gloves_are_for_every_theme(self):
        # A luvinha dos jogos online: so o tema padrao tinha (radar ids,
        # interno). Agora fliperos.sonar.marks(key) da a qualquer tema os jogos
        # que jogam online, e o estado traz quantos jogam cada um (players).
        import types
        games = [{'Name': 'sf2ce', '_system': {'key': 'mame'}}, {'Name': 'pacman', '_system': {'key': 'mame'}}]
        with mock.patch.object(self.ur.Sonar, 'online_id', lambda s, g: 'mame:sf2ce' if g['Name'] == 'sf2ce' else None):
            self.assertEqual(self.sonar.marks(games), {})                  # desligado: sem luvas
            self.sonar.radar_cfg = True
            self.assertEqual(self.sonar.marks(games), {'mame:sf2ce': 'mame:sf2ce'})
        self.sonar.radar = types.SimpleNamespace(on=True, notice=None, counts={'mame:sf2ce': {'players': 3}, 'mame:mk': {'players': 0}})
        st = self.sonar.state()
        self.assertEqual((st['lit'], st['players']), (['mame:sf2ce'], {'mame:sf2ce': 3}))
        ui = (GUI / 'fliperos-ui').read_text()
        self.assertIn('elif op == "marks":', ui)
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        self.assertIn('marks(key) { return call("radar", { op: "marks", key: String(key) }); }', sdk)
        esq = esqueleto_js()
        self.assertIn('fliperos.sonar.marks(', esq)
        self.assertIn('online: onlineOf', esq)
        for icon in ('glove', 'dmd'):
            self.assertTrue((SYSTEM_THEMES / ('esqueleto/icons/%s.svg' % icon)).is_file())


class EmulatorTests(unittest.TestCase):
    """O emulador de cada sistema (feview.emulator_of), para o icone da faixa e
    o categories() dos temas: pelo programa, nunca por uma lista de sistemas."""

    @classmethod
    def setUpClass(cls):
        import feview
        cls.fv = feview

    def emu(self, exe, args=''):
        return self.fv.emulator_of({'key': 'x', 'exe': exe, 'args': args})

    def test_each_program_is_its_emulator(self):
        e = self.emu('/usr/games/groovymame', '-rompath ~/roms/mame')
        self.assertEqual((e['key'], e['name'], e['core'], e['icon'], e['recomp']), ('groovymame', 'GroovyMAME', None, 'groovymame', False))
        self.assertEqual(self.emu('/opt/hbgroovymame/hbgroovymame')['icon'], 'groovymame')
        ra = self.emu('/usr/bin/retroarch', '-L /usr/lib/libretro/snes9x_libretro.so')
        self.assertEqual((ra['key'], ra['core']), ('retroarch', 'snes9x'))
        self.assertEqual(self.emu('/opt/fliperos/bin/fliperos-model3')['icon'], 'model2')
        self.assertEqual(self.emu('/opt/fliperos/bin/fliperos-model2')['key'], 'keisho')
        self.assertTrue(self.emu('/opt/fliperos/bin/fliperos-neogeo-launcher')['recomp'])
        self.assertEqual(self.emu('/opt/fliperos/bin/fliperos-odin')['key'], 'odin')
        # O FBNeo standalone abre pelo kms-run + lancador: o icone dele, nao nenhum.
        fb = self.emu('/opt/fliperos/bin/fliperos-kms-run', '/opt/fliperos/bin/fliperos-fbneo-ggpo "[romfilename]"')
        self.assertEqual((fb['key'], fb['icon']), ('fbneo', 'fbneo'))
        self.assertEqual(self.emu('/opt/fliperos/bin/fliperos-kms-run',
                                  'retroarch -L /c/fbneo_libretro.so "[romfilename]"')['key'], 'retroarch')
        self.assertIsNone(self.emu('/bin/sh', '"Jogo.sh"'))

    def test_duckstation_is_not_pcsx2(self):
        # O "pcsx" no nome da pasta dava o icone do PCSX2 ao DuckStation.
        e = self.emu('/opt/fliperos/bin/duckstation-qt')
        self.assertEqual(e['key'], 'duckstation')
        self.assertNotEqual(e['icon'], 'pcsx2')
        # Sem PNG proprio (licenca), mas com icone na faixa: o de emulador.
        self.assertEqual(e['icon'], 'emulators')
        self.assertIn('emulators', self.fv.T.ICONS)
        self.assertEqual(self.emu('/opt/fliperos/bin/fliperos-odin')['icon'], 'emulators')

    def test_every_icon_named_exists(self):
        for key, name, needles, icon in self.fv.EMULATORS:
            if icon:
                self.assertTrue((GUI / 'icons' / (icon + '.png')).is_file(), icon)

    def test_themes_get_the_emulator_and_recomp(self):
        ui = (GUI / 'fliperos-ui').read_text()
        self.assertIn('"emulator": {k: emu[k] for k in ("key", "name", "core")} if emu else None,', ui)
        self.assertIn('"recomp": bool((emu and emu["recomp"])', ui)
        view = (GUI / 'sdk/pixel/view.js').read_text()
        self.assertIn('if (c.recomp || RECOMP_SYSTEMS.has(c.key)) {', view)
        doc = (ROOT / 'docs/wiki/Themes.md').read_text()
        for word in ('`emulator`', '`recomp`', '`dmd`', '/sys/card', 'sonar.marks', '`logo_key`', '`local`'):
            self.assertIn(word, doc)
        esq = esqueleto_js()
        self.assertIn('const emu = c && c.emulator;', esq)
        self.assertIn('if (c && c.recomp) parts.push("RECOMP");', esq)


class FlowTests(unittest.TestCase):
    """O link, a party, a midia fisica e as barras (gui/uiflow.py): a logica do
    frontend classico, com o estado em JSON para o tema desenhar."""

    @classmethod
    def setUpClass(cls):
        cls.fe = load('fliperos_frontend_flow', GUI / 'fliperos-frontend')
        import uiflow
        uiflow.borrow(cls.fe)
        cls.uiflow = uiflow

    def setUp(self):
        import types
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        net = Path(self.tmp.name) / 'net.json'
        net.write_text(json.dumps({'table': [
            {'v': 1, 'id': 'a1', 'name': 'PEAR', 'ip': '10.9.9.2', 'game': 'sf2', 'system': 'mame', 'link': 'netplay',
             'party': 'a1', 'slot': 1, 'take': 1, 'max': 4, 'state': 'lobby'}]}))
        self.events, self.notices = [], []
        games = {'mame:sf2': {'Name': 'sf2', 'Title': 'Street Fighter II', '_system': {'key': 'mame', 'emu': 'mame'}},
                 'mame:pacman': {'Name': 'pacman', 'Title': 'Pac-Man', '_system': {'key': 'mame', 'emu': 'mame'}}}
        lib = types.SimpleNamespace(systems=[{'key': 'mame', 'emu': 'mame'}], command=lambda g: ['mame', g['Name']],
                                    rom_files=lambda g: [])
        self.be = types.SimpleNamespace(
            lib=lib, fedata=load('fedata_flow', GUI / 'fedata.py'), cfg={}, ready=True,
            launcher=types.SimpleNamespace(commercial=False, locked=lambda: False),
            find=games.get, event=lambda name, **d: self.events.append((name, d)),
            notice=lambda text, seconds=None: self.notices.append(text), alert=self.notices.append,
            index={}, input=types.SimpleNamespace(held=lambda a: None), ran=[])
        self.be.run_game = lambda argv, g=None: self.be.ran.append(argv)
        env = mock.patch.dict(os.environ, {'FLIPEROS_HOME': self.tmp.name})
        env.start()
        self.addCleanup(env.stop)
        with mock.patch.dict(os.environ, {'FLIPEROS_LINK_FAKE': str(net)}):
            self.flow = self.uiflow.Flow(self.be, self.fe)
        self.flow.devices = []

    def test_nothing_open(self):
        self.assertIsNone(self.flow.snapshot())
        self.assertFalse(self.flow.active())

    def test_the_confirm_question_answers_only_yes(self):
        # FliperOS's own question (deleting a game): NO chosen; only button 1 on YES runs it.
        done = []
        self.flow.ask("DELETE THIS GAME?", ["PAC-MAN"], lambda: done.append(1))
        snap = self.flow.snapshot()
        self.assertEqual((snap['kind'], snap['stage'], snap['sel'], snap['buttons']), ('confirm', 'ask', 1, ['YES', 'NO']))
        self.flow.act('b1')                 # on NO: closes, nothing done
        self.assertEqual((done, self.flow.active()), ([], False))
        self.flow.ask("DELETE THIS GAME?", ["PAC-MAN"], lambda: done.append(1))
        self.flow.act('left')
        self.flow.act('b1')
        self.assertEqual((done, self.flow.active()), ([1], False))
        self.flow.ask("DELETE THIS GAME?", ["PAC-MAN"], lambda: done.append(2))
        self.flow.act('esc')
        self.assertEqual(done, [1])

    def test_the_network_and_the_party(self):
        st = self.flow.link_state()
        self.assertTrue(st['available'] and st['others'])
        self.assertEqual(st['parties'], [{'id': 'a1', 'host': 'PEAR', 'game': 'mame:sf2', 'used': 1, 'max': 4,
                                          'state': 'lobby', 'joinable': True, 'why': None}])
        with mock.patch.object(self.uiflow.Flow, 'link_kind', lambda self, g: 'net' if g['Name'] == 'sf2' else None):
            self.assertEqual(self.flow.link_marks([self.be.find('mame:sf2'), self.be.find('mame:pacman')]),
                             {'mame:sf2': {'kind': 'net'}})
        prof = {'netplay': True, 'max': 4, 'players': 4, 'min': 2}
        with mock.patch.object(self.uiflow.Flow, 'link_profile', lambda self, g: prof):
            tiles = self.flow.link_options(self.be.find('mame:sf2'))
        self.assertEqual([t['kind'] for t in tiles], ['join', 'new'])
        self.assertEqual(tiles[0]['party']['host'], 'PEAR')
        self.assertEqual(tiles[0]['label'], 'JOIN LOCAL PARTY')
        # O aviso de quem comecou a jogar, uma vez so: a barra das notificacoes
        # (Frontend.lan_notice, a pagina recebe no evento radar "local").
        self.flow.link_tick(time.monotonic())
        self.flow.lan = None
        self.flow.link_tick(time.monotonic())
        self.assertIsNone(self.flow.lan)
        self.flow.parties_seen = set()
        self.flow.link_tick(time.monotonic())
        spec = self.flow.lan_spec()
        self.assertEqual((spec['kind'], spec['nick'], spec['why'], self.flow.lan['g']), ('local', 'PEAR', None, 'mame:sf2'))
        self.assertEqual([n for n in self.notices if 'IS PLAYING' in n], [])
        self.assertEqual([e for e, _ in self.events].count('parties'), 1)

    def test_a_missing_core_shows_the_bar_and_the_keys_go_to_it(self):
        with mock.patch.object(self.fe, 'missing_core', lambda argv: '/cores/fbneo_libretro.so'), \
                mock.patch.object(self.fe, 'core_label', lambda core: 'FinalBurn Neo'), \
                mock.patch.object(self.uiflow.Flow, 'fetch_start', lambda self, *a, **k: setattr(self, 'overlay', 'unpack')
                                  or setattr(self, 'ov', {'kind': 'core', 'title': 'DOWNLOADING', 'game': a[0],
                                                          'progress': (30, 100, 'fbneo'), 'cancel': __import__('threading').Event()})):
            self.flow.launch(None, self.be.find('mame:sf2'))
            # The core is asked for first, like an emulator (NO chosen).
            s = self.flow.snapshot()
            self.assertEqual((s['kind'], s['title'], s['lines'][0], s['sel']),
                             ('confirm', 'DOWNLOAD THE CORE?', 'FINALBURN NEO (RETROARCH)', 1))
            self.flow.act('left')
            self.flow.act('b1')
        self.assertEqual(self.be.ran, [])
        s = self.flow.snapshot()
        self.assertEqual((s['kind'], s['what'], s['title'], s['progress']), ('unpack', 'core', 'DOWNLOADING', 0.3))
        self.assertEqual(s['buttons'], ['b2:CANCEL'])
        self.flow.act('esc')
        self.assertTrue(self.flow.ov['cancel'].is_set())

    def test_a_game_whose_emulator_is_missing_asks_before_installing(self):
        # The emulator of the game is not installed: FliperOS's YES/NO question first (NO chosen); only YES
        # installs it with the bar (emulator_start), and the game opens afterwards.
        started = []
        with mock.patch.object(self.fe, 'missing_core', lambda argv: None), \
                mock.patch.object(self.fe, 'missing_emulator', lambda argv: 'ppsspp'), \
                mock.patch.object(self.fe, 'emulator_label', lambda name: 'PPSSPP (Sony PlayStation Portable)'), \
                mock.patch.object(self.uiflow.Flow, 'emulator_start', lambda self, *a: started.append(a)):
            self.flow.launch(None, self.be.find('mame:pacman'))
            s = self.flow.snapshot()
            self.assertEqual((s['kind'], s['title'], s['sel']), ('confirm', 'INSTALL THE EMULATOR?', 1))
            self.assertEqual(s['lines'], ['PPSSPP (SONY PLAYSTATION PORTABLE)', 'TO PLAY PAC-MAN',
                                          'IT IS DOWNLOADED FROM THE INTERNET'])
            self.flow.act('b1')                 # NO: nothing installed, nothing opened
            self.assertEqual((started, self.be.ran, self.flow.active()), ([], [], False))
            self.flow.launch(None, self.be.find('mame:pacman'))
            self.flow.act('left')
            self.flow.act('b1')                 # YES
        g = self.be.find('mame:pacman')
        self.assertEqual(started, [(g, ['mame', 'pacman'], 'ppsspp', False)])
        self.assertEqual(self.be.ran, [])

    def test_a_game_with_nothing_missing_opens(self):
        with mock.patch.object(self.fe, 'missing_core', lambda argv: None), \
                mock.patch.object(self.fe, 'missing_emulator', lambda argv: None), \
                mock.patch.object(self.fe, 'missing_chihiro_image', lambda argv: None):
            self.flow.launch(None, self.be.find('mame:pacman'))
        self.assertEqual(self.be.ran, [['mame', 'pacman']])

    def test_a_game_that_needs_a_bar_skips_the_tv_off(self):
        # O que falta vem da lista do classico (missing_step), com o Wine: a barra dele no frontend
        # em HTML tambem. fliperos.pending (launch_pending) diz ao tema que o PLAY para antes numa
        # barra: sem a TV desligando, a barra aparece na hora (o usuario via a TV apagar e a barra
        # aparecer depois).
        started = []
        g = self.be.find('mame:pacman')
        with mock.patch.object(self.fe, 'missing_step', lambda argv: ('wine', '/c/toki.cfg')), \
                mock.patch.object(self.uiflow.Flow, 'wine_start', lambda self, *a: started.append(a)):
            self.assertTrue(self.flow.launch_pending(g))
            self.flow.launch(None, g)
        self.assertEqual((started, self.be.ran), ([(g, ['mame', 'pacman'], '/c/toki.cfg', False)], []))
        with mock.patch.object(self.fe, 'missing_step', lambda argv: None):
            self.assertFalse(self.flow.launch_pending(g))
        self.assertIn('if call == "pending":', (GUI / 'fliperos-ui').read_text())
        self.assertIn('m.result.pending = !!m.pending_;', (GUI / 'sdk/menu/menu.js').read_text())
        self.assertIn('if (r.action === "play" && r.pending) launchNow();',
                      (SYSTEM_THEMES / 'fliperos/frontend/app.js').read_text())
        self.assertIn('if (await fliperos.pending(g.id)) { fliperos.launch(g.id); return; }', esqueleto_js())

    def test_the_disc_card(self):
        d = {'key': 'sr0', 'kind': 'cd', 'name': 'DRIVE 1', 'model': 'DVD', 'dev': '/dev/sr0', 'state': 'disc', 'label': 'DISC'}
        self.flow.devices = [d]
        option = {'id': 'duckstation', 'label': 'DUCKSTATION', 'icon': 'duckstation', 'folder': 'ps1', 'core': None}
        with mock.patch.object(self.flow.fm, 'pick', lambda console, saved=None: option):
            self.assertTrue(self.flow.media_card(d, {'console': 'psx', 'name': 'Sony PlayStation', 'serial': 'SLUS-00594',
                                                     'title': 'Metal Gear Solid'}))
        s = self.flow.snapshot()
        self.assertEqual((s['kind'], s['title'], s['emulator'], s['sel']), ('mediacard', 'Metal Gear Solid', 'DUCKSTATION', 0))
        self.assertEqual(s['tiles'], ['PLAY', 'EMULATOR', 'RIP TO FOLDER'])
        self.flow.act('right')
        self.assertEqual(self.flow.snapshot()['sel'], 1)
        self.flow.act('b2')
        self.assertIsNone(self.flow.snapshot())
        self.assertEqual(self.flow.devices_state(), [{'key': 'sr0', 'kind': 'cd', 'name': 'DRIVE 1', 'model': 'DVD',
                                                      'state': 'disc', 'label': 'DISC'}])

    def test_boot_from_media_asks_for_the_disc(self):
        with mock.patch.dict(os.environ, {'FLIPEROS_LINK_FAKE': ''}):
            flow = self.uiflow.Flow(self.be, self.fe, boot_media='sr0')
        s = flow.snapshot()
        self.assertEqual((s['kind'], s['msg'], s['boot']), ('medianone', 'NO DISC', True))
        self.assertIn('b2:GAME LIST', s['buttons'])
        flow.act('b2')
        self.assertIsNone(flow.snapshot())

    def test_the_backend_sends_the_keys_and_the_screens(self):
        ui = (GUI / 'fliperos-ui').read_text()
        self.assertIn('elif self.flow.active() and a != "coin":\n', ui)
        self.assertIn('"flow": self.flow.snapshot(), "media": self.flow.devices_state(), "link": self.flow.link_state()', ui)
        session = (ROOT / 'config/fliperos-session').read_text()
        self.assertIn('[[ $_name == physical ]] && ui+=(--media)', session)


class MusicLoopTests(unittest.TestCase):
    """music_loop no theme.json: a faixa do tema repete sem fim e o NOW
    PLAYING (o evento music) sai uma vez so, nao a cada volta."""

    def manifest(self, **extra):
        data = {'id': 'loopy', 'name': 'Loopy', 'parts': {'frontend': 'index.html'}, 'music': ['music/a.ogg']}
        data.update(extra)
        return theme.validate(data, lambda p: True)

    def test_the_field(self):
        self.assertFalse(self.manifest()['music_loop'])
        self.assertTrue(self.manifest(music_loop=True)['music_loop'])
        with self.assertRaises(theme.Bad):
            self.manifest(music_loop='yes')

    def test_the_track_loops_and_is_told_once(self):
        import types
        sys.path.insert(0, str(GUI))
        import fesound

        class Mixer:
            def __init__(self):
                self.loops, self.busy = [], False

            def get_init(self):
                return True

            def load(self, path):
                pass

            def set_volume(self, v):
                pass

            def play(self, loops=0):
                self.loops.append(loops)
                self.busy = True

            def get_busy(self):
                return self.busy

            def stop(self):
                self.busy = False

        class Pg:
            error = RuntimeError

        pg = Pg()
        pg.mixer = types.SimpleNamespace(get_init=lambda: True, music=Mixer())
        with tempfile.TemporaryDirectory() as tmp:
            track = os.path.join(tmp, 'a.ogg')
            open(track, 'wb').close()
            with mock.patch.object(fesound, 'ensure_mixer', lambda p: True):
                music = fesound.Music(pg, tmp, loop=True)
                self.assertEqual(music.tick(), 'a')
                self.assertIsNone(music.tick())
                self.assertEqual(pg.mixer.music.loops, [-1])
                music.configure(tmp, music.volume, False)
                self.assertEqual(music.tick(), 'a')
                self.assertEqual(pg.mixer.music.loops, [-1, 0])
        ui = (GUI / 'fliperos-ui').read_text()
        self.assertIn('loop = bool(self.theme_music and self.theme.get("music_loop"))', ui)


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
                                           PIXELCADE_TOOL='/opt/fliperos/bin/fliperos-marquee')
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
        # (beside fliperos.js: the same path on the cabinet and in the simulator)
        for src in ('pixel/assets.js', 'pixel/pg.js', 'pixel/theme.js', 'pixel/view.js', 'menu/menu.js'):
            self.assertIn('"%s"' % src, sdk)
            self.assertTrue((GUI / 'sdk' / src).is_file(), src)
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
        # O catalogo: os dez tipos, as 21 tags com os icones delas (online e dmd: a luvinha e o placar no DMD), os logos das empresas.
        cat = (esq / 'frontend/js/catalog.js').read_text()
        tags = re.findall(r'\{ id: "([a-z]+)", icon: (?:"([a-z]+)"|g =>)', cat)
        self.assertEqual(len(tags), 21)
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

    def test_the_achievements_load_behind_a_clock_and_b1_does_not_play(self):
        # Sem a tela de LOOKING IT UP (o usuario): o menu do jogo fica, com a
        # ampulheta do canto (a do Setup, nao um relogio: o usuario), e a lista abre quando chega; o 1 na lista nao abre
        # o jogo (uma conquista nao se escolhe). No pygame e no HTML.
        fe = (GUI / 'fliperos-frontend').read_text()
        self.assertIn('self.cheevos_wait = ov', fe)
        self.assertIn('self.overlay, self.ov = "cheevos", ov', fe)
        body = fe[fe.index('        if o == "cheevos":'):fe.index('        if o == "more":')]
        self.assertNotIn('"launch"', body)
        view = (GUI / 'feview.py').read_text()
        self.assertNotIn('LOOKING IT UP', view[view.index('def draw_cheevos('):view.index('def filter_side(')])
        self.assertIn('W.hourglass(top, now - wait["t0"])', view)
        menu = (GUI / 'sdk/menu/menu.js').read_text()
        body = menu[menu.index('function cheevosAct('):menu.index('// ── GAME / THEME / FRONTEND OPTIONS')]
        self.assertNotIn('play()', body)
        self.assertIn('if (m.cheevos_wait) V.hourglass(top, ', menu)
        js = (GUI / 'sdk/pixel/view.js').read_text()
        self.assertNotIn('LOOKING IT UP', js[js.index('function draw_cheevos('):js.index('function draw_cheevos(') + 1200])

    def test_every_menu_item_says_what_it_does(self):
        # O texto pequeno e cinza embaixo do rotulo do item escolhido (Tab e
        # cartao do Matchmaker; o menu do jogo nao tem, o usuario): as mesmas
        # frases no pygame e no HTML, e todas cabem sem corte (o Tab em duas
        # linhas de 178 px nas do jogo, que tem o icone, e 198 nas outras; o
        # cartao numa de 200; a fonte pequena tem 4 px por letra).
        import ast
        src = (GUI / 'feview.py').read_text()
        tables = {}
        for node in ast.parse(src).body:
            name = node.targets[0].id if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) else None
            if name in ('GAME_HINTS', 'FE_HINTS'):
                tables[node.targets[0].id] = ast.literal_eval(node.value)
        self.assertEqual(sorted(tables), ['FE_HINTS', 'GAME_HINTS'])
        self.assertNotIn('POPUP_HINTS', src)
        width = lambda s: len(s) * 4 - 1

        def rows(text, w):
            lines = []
            for word in text.split():
                if lines and width(lines[-1] + ' ' + word) <= w:
                    lines[-1] += ' ' + word
                else:
                    lines.append(word)
            return lines

        view = (GUI / 'sdk/pixel/view.js').read_text()
        self.assertEqual(len(tables['GAME_HINTS']), 5)
        keys = re.findall(r'\("(\w+)", "[A-Z ]+"\)', src[src.index('FE_OPTIONS = ['):src.index('def draw_option(')])
        self.assertEqual(sorted(tables['FE_HINTS']), sorted(keys))
        mm = (GUI / 'fliperos-matchmaker').read_text()
        mm_tab = re.findall(r'"\w+": "([^"]+)"', mm[mm.index('TAB_HINTS = {'):mm.index('def tab_hint(')])
        self.assertEqual(len(mm_tab), 5)
        for text in tables['GAME_HINTS']:
            self.assertLessEqual(len(rows(text, 178)), 2, text)
        for text in list(tables['FE_HINTS'].values()) + mm_tab + re.findall(r'"(?:tsounds|theme): "([^"]+)"', view):
            self.assertLessEqual(len(rows(text, 198)), 2, text)
        for text in list(tables['GAME_HINTS']) + list(tables['FE_HINTS'].values()):
            self.assertIn('"%s"' % text, view)
        card = re.findall(r'"hint": "([^"]+)"', mm)
        self.assertEqual(len(card), 8)
        for text in card:
            self.assertLessEqual(width(text), 200, text)
        self.assertIn('draw_hint(ui, option_hint(fe, what), vx + label_x(what), sy + 15', view)
        self.assertNotIn('tile_hint', view)
        self.assertIn('feview.draw_hint(ui, tile.get("hint", "")', (GUI / 'mmview.py').read_text())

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


class MatchmakerPartTests(unittest.TestCase):
    """O FliperOS Matchmaker num tema (a parte matchmaker): a classe dele roda
    sem tela no fliperos-ui (gui/uimm.py) e a pagina so desenha o retrato."""

    def test_an_event_before_the_page_listens_is_kept_for_it(self):
        # The whole state goes as soon as the connection opens, before the
        # page's "await fliperos.start()": the SDK keeps an event nobody
        # listens to yet and on() gets it, in order (lost, the page stayed
        # black: seen on the cabinet on the FBNeo page).
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        emit = sdk[sdk.index('function emit(name, data)'):]
        emit = emit[:emit.index('\n  }\n')]
        self.assertIn('if (!fns.length)', emit)
        self.assertIn('q.push(data)', emit)
        on = sdk[sdk.index('    on(name, fn) {'):]
        on = on[:on.index('\n    },\n')]
        self.assertIn('unheard[name]', on)
        self.assertIn('forEach(data =>', on)
        page = (SYSTEM_THEMES / 'fliperos/matchmaker/index.html').read_text()
        self.assertLess(page.index('await fliperos.start()'), page.index('fliperos.on("mm"'))

    def test_the_part_is_offered_everywhere(self):
        ui = (GUI / 'fliperos-ui').read_text()
        self.assertIn('PARTS = ("frontend", "matchmaker")', ui)
        self.assertIn('PARTS = ("frontend", "matchmaker")', (ROOT / 'config/fliperos-theme').read_text())
        man = json.loads((SYSTEM_THEMES / 'fliperos/theme.json').read_text())
        self.assertEqual(man['parts']['matchmaker'], 'matchmaker/index.html')
        page = (SYSTEM_THEMES / 'fliperos/matchmaker/index.html').read_text()
        for src in ('/sdk/fliperos.js', '/sdk/pixel/view.js', '/sdk/pixel/mmview.js', 'mm.js'):
            self.assertIn('<script src="%s"></script>' % src, page)
        self.assertIn('fliperos.on("mm", msg => { MM.apply(mm, msg); got = true; });', page)
        session = (ROOT / 'config/fliperos-session').read_text()
        self.assertIn('[[ $_name == matchmaker ]] && ui=(matchmaker)', session)

    def test_the_backend_runs_the_matchmaker_loop(self):
        ui = (GUI / 'fliperos-ui').read_text()
        # Os controles, a biblioteca, os sons: os do Matchmaker, nao outros.
        self.assertIn('self.input, self.lib = self.mm.input, self.mm.lib', ui)
        self.assertIn('return                  # os sons e a musica sao os do Matchmaker', ui)
        # Cada quadro (present) manda o que mudou; uma pagina nova, tudo.
        self.assertIn('msg = self.uimm.frame(self.mm, self.mm_diff, full=full)', ui)
        self.assertIn('args, args.mm_args = ap.parse_known_args()', ui)
        mm = (GUI / 'uimm.py').read_text()
        self.assertIn('backend.tick()', mm)
        self.assertIn('backend.close_shell()', mm)
        # As teclas da pagina so num PC (FLIPEROS_UI_DEV ou --headless).
        self.assertIn('if call == "matchmaker" and not (os.environ.get("FLIPEROS_UI_DEV") or self.headless):', ui)

    @unittest.skipUnless(importlib.util.find_spec("pygame"), "needs pygame (fliperos-guitest)")
    def test_the_strip_has_each_pages_game_count(self):
        # The number under each tile of the strip is the one noted the last
        # time the list was read (fedata.COUNTS), as in pygame: without it the
        # page counted the rows already read and the FBNeo tile said
        # "0 GAMES" while its list loaded (seen on the cabinet).
        import types
        import uimm
        mm = types.SimpleNamespace(cats=[{'key': '@mm/fbneo', 'page': 'fbneo', 'name': 'FBNEO', 'parts': []},
                                         {'key': '@mm/snes9x', 'page': 'snes9x', 'name': 'SNES9X', 'parts': []}],
                                   lib=types.SimpleNamespace(counts={'@mm/fbneo': 6982}))
        cats = uimm.strip_cats(mm, uimm.Encoder(lambda g: None))
        self.assertIn('out["cats"] = strip_cats(mm, enc)', (GUI / 'uimm.py').read_text())
        self.assertEqual([(c['key'], c['count']) for c in cats], [('@mm/fbneo', 6982), ('@mm/snes9x', None)])
        view = (GUI / 'sdk/pixel/view.js').read_text()
        self.assertIn('let shown = c.count;', view)

    def test_the_snapshot_carries_the_background(self):
        self.assertIn('out["bg"] = getattr(getattr(mm, "bg", None), "name", None)', (GUI / 'uimm.py').read_text())
        js = (SYSTEM_THEMES / 'fliperos/matchmaker/mm.js').read_text()
        self.assertIn('if (value && !mm.frozen && (!mm.bg || mm.bg.name !== value)) mm.bg = BG.pick(value);', js)
        self.assertIn('if (!mm.early && mm.screen !== "home" && !MMV.SCREENS[mm.screen]) return;', js)

    def test_each_game_says_what_media_it_has(self):
        # The page asks for a game's snap, video, logo or text only when its
        # "art" has the letter (sdk media()). The games went without it and the
        # Matchmaker showed no media at all (seen on the cabinet, 2026-12-14).
        # The letters are the HTML frontend's (MediaIndex.art), so the same
        # folders count: ~/media on an external disk with the FliperOS
        # folders, and a Batocera console's own art (the links farm).
        import uimm
        ui = (GUI / 'fliperos-ui').read_text()
        self.assertIn('uimm.ART = self.mm_art', ui)
        # (the names of each system's art kept a while, as row() does: looking at
        # the folders for every game froze a new list for seconds, 16 s on ALL)
        art = ui[ui.index('    def mm_art(self'):ui.index('    def row(self')]
        self.assertIn('self.art_sets(key, self.mm_sets)', art)
        self.assertIn('self.media_index.names(kind, key)', ui[ui.index('    def art_sets('):])
        js = (SYSTEM_THEMES / 'fliperos/matchmaker/mm.js').read_text()
        self.assertIn('_sdk: { id: g.id, art: g.art } });', js)
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        self.assertIn('if (letter && game.art !== undefined && game.art.indexOf(letter) < 0) return null;', sdk)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            home, disk = tmp / 'home', tmp / 'disk/fliperos/media'
            for rel in ('snap/mame/sfa3.png', 'preview/mame/sfa3.mp4', 'texto/mame/sf2.txt'):
                (disk / rel).parent.mkdir(parents=True, exist_ok=True)
                (disk / rel).write_text('x')
            home.mkdir()
            (home / 'media').symlink_to(disk)
            farm = home / '.local/share/fliperos/batocera-media'
            image = tmp / 'batocera/roms/snes/images/ct-image.png'
            image.parent.mkdir(parents=True)
            image.write_text('x')
            (farm / 'snap/batocera/snes').mkdir(parents=True)
            (farm / 'snap/batocera/snes/Chrono Trigger (USA).png').symlink_to(image)
            env = {'FLIPEROS_HOME': str(home), 'FLIPEROS_BATOCERA_MEDIA': str(farm),
                   'FLIPEROS_NETSHARE_UNITS': str(tmp / 'no-units')}
            with mock.patch.dict(os.environ, env):
                web = load('fliperos_web_mm_art', ROOT / 'config/fliperos-web')
                index = web.MediaIndex()
                enc = uimm.Encoder(lambda g: None)
                with mock.patch.object(uimm, 'ART', lambda key, g: index.art(key, g)):
                    sfa3 = enc.convert({'Name': 'sfa3', '_system': {'key': 'mame'}}, 'mame:sfa3')
                    clone = enc.convert({'Name': 'sf2ce', 'CloneOf': 'sf2', '_system': {'key': 'mame'}}, 'mame:sf2ce')
                    ct = enc.convert({'Name': 'Chrono Trigger (USA)', '_system': {'key': 'batocera/snes'}},
                                     'batocera/snes:Chrono Trigger (USA)')
                    gone = enc.convert({'Name': 'x', '_missing': True, '_system': {'key': 'mame'}}, 'mame:x')
                self.assertEqual((sfa3['art'], clone['art'], ct['art']), ('sv', 't', 's'))
                self.assertNotIn('art', gone)
                # Without the backend (the walk on a PC): no "art", and the page asks.
                self.assertNotIn('art', uimm.Encoder(lambda g: None).convert({'Name': 'sfa3', '_system': {'key': 'mame'}},
                                                                             'mame:sfa3'))

    def test_both_sides_have_the_same_backgrounds(self):
        # O Matchmaker HTML desenha o fundo que o pygame sorteou (pelo nome):
        # um fundo so de um lado viraria outro sorteado no HTML.
        py = (GUI / 'background.py').read_text()
        kinds = re.search(r'BACKGROUNDS = \{(.*?)\}', py, re.S).group(1)
        js = (GUI / 'sdk/pixel/theme.js').read_text()
        pix = re.search(r'const kinds = \{(.*?)\};', js, re.S).group(1)
        self.assertIn('BG.KINDS = { stars: Stars, snow: Snow, water: Water, fire: Fire, smoke: Smoke, ...PIX };', js)
        self.assertEqual(set(re.findall(r'"(\w+)":', kinds)),
                         {'stars', 'snow', 'water', 'fire', 'smoke'} | set(re.findall(r'(\w+): \w+', pix)))
        self.assertEqual(len(re.findall(r'"(\w+)":', kinds)), 15)


@unittest.skipUnless(importlib.util.find_spec("pygame"), "the Matchmaker program needs pygame (fliperos-guitest)")
class MatchmakerDrawStateTests(unittest.TestCase):
    """O que o desenho do pygame le e escreve no Matchmaker, com o programa
    andando (o roteiro e um passeio do tools/themes/mm-walk.py): tudo o que
    ele le precisa chegar a pagina, e o que ele escreve e a logica usa
    precisa estar tratado na ponte (gui/uimm.py, mm.js). O Matchmaker sem
    tela nunca desenha: o que so o desenho faz, la nao acontece. Foi assim
    que o HTML ficou sem as portas, a troca de sistema e as cartas descendo,
    com a rolagem do Tab errada e com a pergunta de sair do frontend."""

    # O que o desenho le e nao vai a pagina como dado, e por que.
    NOT_DATA = {
        # os modulos e objetos do Python: a pagina tem os desenhos (view.js,
        # mmview.js, theme.js) e o resultado deles vem em outros campos
        "T", "pg", "mmv", "view", "md", "fl", "fd", "fo", "lib", "input", "back", "player", "grid",
        "KEYS", "SWITCHES", "option_count",
        "bios", "harvest",                  # -> boxes
        "ident",                            # -> pin
        "cfg",                              # -> options
        "nick",                             # -> my_nick
        "party",                            # -> room_view, hosting (lido dentro deles)
        "TAB_HINTS",                        # -> tab_hints
        "guide_kind", "guide_stamp", "osd_combo", "panel_layout", "sync_guide",   # -> guide, controls_view
        "radar", "radar_spec",              # (o Matchmaker nao tem o radar)
        "lan", "lan_spec",                  # (nem o aviso da party da rede local: e do frontend)
        "tab_merged",                       # (o Tab de um clone merged e do frontend: o Matchmaker nao apaga ROMs)
        "in_folder",                        # -> view.js in_folder (group_folders, mode, rows)
        "version",                          # (a versao da dialog dos clones: o Matchmaker abre o cartao)
        "all_counts", "xlobby",             # -> snap.counts (as do servidor com as do lobby do CPS-2 Recomp)
        # as contas do Matchmaker cujo resultado o retrato manda pronto
        "counts_of", "deck_order", "duel_cards", "fav_id", "fav_meta", "favs", "fists_in", "fists_out",
        "game_meta", "rank", "seen", "system_of", "netplay_core", "ids",
        # o que so o desenho escreve (o da pagina e dela)
        "video_ok", "video_used", "slide", "guide_box",
        "tv_on_at",                         # (a abertura da TV e so do frontend: TV_OPENING)
        # a fila da vaga das notificacoes (feview.slot_adopt): a pagina monta a dela
        # (view.js slot_adopt) do toast e do message, que vao no retrato
        "slot", "slot_seen", "slot_busy_at", "music_again",
        # a pagina de cada jogo (o tile ALL junta varias): o retrato manda o
        # id pronto em cada jogo (_gid), e mm.js gid_of le ele
        "all_pages", "game_id_in", "game_page", "page_kind", "page_systems", "pages_of", "gid_memo",
        "pages_sig", "pages_at", "ids_memo", "list_memo", "trees", "warm_left",
    }
    # O que o desenho escreve e a ponte trata: o quadro de antes (uimm
    # PAGE_FRAME), a rolagem (AGAIN), o relogio, a troca e as cartas.
    DRAW_WRITES = {"abs_now", "last_screen", "last_ui", "intro", "slide", "top", "swipe_down", "guide_box",
                   "video_ok", "video_used", "slot", "slot_seen", "slot_busy_at", "music_again"}

    @classmethod
    def setUpClass(cls):
        walk = load('mm_walk', ROOT / 'tools/themes/mm-walk.py')
        cls.home = tempfile.mkdtemp()
        prog, uimm, clock, undo = walk.prepare(os.path.join(cls.home, 'home'))
        reads, writes, logic_reads = set(), set(), set()
        state = {'draw': False}
        Base = prog.Matchmaker

        class Spy(Base):
            def __getattribute__(self, k):
                if state['draw']:
                    reads.add(k)
                elif k in writes:
                    logic_reads.add(k)
                return object.__getattribute__(self, k)

            def __setattr__(self, k, v):
                if state['draw']:
                    writes.add(k)
                object.__setattr__(self, k, v)

            def draw(self, now):
                state['draw'] = True
                try:
                    return Base.draw(self, now)
                finally:
                    state['draw'] = False
        try:
            w = walk.Walk(prog, uimm, clock, None, 'test', classic=Spy)
            walk.tour(w)
            for seed in (1, 2):
                w.done = None
                walk.random_walk(w, seed, 250)
            cls.snapshot_keys = set(uimm.snapshot(w.hd, clock.t)[0])
        finally:
            undo()
        cls.reads, cls.writes, cls.logic_reads = reads, writes, logic_reads

    @classmethod
    def tearDownClass(cls):
        import shutil
        shutil.rmtree(cls.home, ignore_errors=True)

    def page_state_keys(self):
        js = (SYSTEM_THEMES / 'fliperos/matchmaker/mm.js').read_text()
        start = js.index('MM.state = function')
        block = js[start:js.index('return mm;', start)]
        keys = set(re.findall(r'^\s{6}([A-Za-z_]\w*)\s*[(:]', block, re.M))
        keys |= set(re.findall(r'[,{]\s*([A-Za-z_]\w*)\s*:', block))
        keys |= set(re.findall(r'(\w+): "\w+_"', js))          # (RENAMED: answered by a method of the same name)
        return keys

    def test_what_the_classic_drawing_reads_reaches_the_page(self):
        given = self.snapshot_keys | self.page_state_keys() | self.NOT_DATA
        missing = sorted(self.reads - given)
        self.assertEqual(missing, [], 'o desenho do pygame le isto e a pagina nao recebe: %s '
                                      '(mande no uimm.snapshot, ou explique em NOT_DATA)' % missing)
        self.assertIn('EXIT_QUESTION', self.snapshot_keys)

    def test_what_only_the_drawing_writes_is_handled_by_the_bridge(self):
        self.assertEqual(sorted(self.writes - self.DRAW_WRITES), [],
                         'o desenho do pygame escreve isto e o Matchmaker sem tela nunca o tera')
        # A logica le last_screen/last_ui (as portas, a troca, as cartas): o
        # sem tela tem o quadro de antes (PAGE_FRAME).
        self.assertTrue({'last_screen', 'last_ui'} <= self.logic_reads, self.logic_reads)
        src = (GUI / 'uimm.py').read_text()
        self.assertIn('self.last_screen = self.last_ui = PAGE_FRAME', src)
        self.assertIn('AGAIN = ("top",)', src)


class GuideFootTests(unittest.TestCase):
    """O pe do guia dos controles (o atalho do menu na tela e a tecla do Tab)
    no HTML: o fliperos-ui manda as dicas do feview, e o view.js as desenha
    (os botoes concavos em 3D, as mesmas contas), menos no modo comercial."""

    def test_the_html_guide_has_the_same_foot(self):
        # O dado do guia e um so (feview.guide_state), para o frontend
        # (fliperos-ui guide_of) e para o Matchmaker (uimm.GUIDE).
        ui = (GUI / 'fliperos-ui').read_text()
        self.assertIn('self.feview.guide_state(fe, where)', ui)
        fe = (GUI / 'feview.py').read_text()
        self.assertIn('out["hints"] = [', fe)
        self.assertIn('for parts, name, color, sub, iw, lw in guide_hints(fe)]', fe)
        self.assertIn('feview.guide_state(mm)', (GUI / 'uimm.py').read_text())
        view = (GUI / 'sdk/pixel/view.js').read_text()
        self.assertIn('const hints = fe.commercial ? [] : (g.hints || []);', view)
        for name in ('function bowl_top(', 'function dish(', 'function keycap(', 'function pill(',
                     'function pixel_arrow(', 'function draw_guide_hint(', 'function prect('):
            self.assertIn(name, view)
        # As mesmas constantes do feview.py.
        src = (GUI / 'feview.py').read_text()
        for const in ('KEYCAP_H', 'GUIDE_LABEL_GAP', 'GUIDE_PART_GAP', 'GUIDE_HINT_ROW', 'GUIDE_HINT_STACK',
                      'GUIDE_COMPACT_GAP', 'GUIDE_PILL_W', 'BOWL_DEPTH', 'BOWL_SAMPLES'):
            value = re.search(r'^%s = (\S+)' % const, src, re.M).group(1)
            self.assertRegex(view, r'\b%s = %s[,;]' % (const, re.escape(value)), const)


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
                      '    themes: {', '    music: {', '    link: {', '    media: {', '    flow: {'):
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


class SecurityTests(ThemeEnv):
    """Um tema nao vira virus (docs/wiki/Themes.md, "Security"): o instalador
    le o codigo, o backend so muda o gabinete depois de um botao de verdade e
    apagar um jogo passa pela pergunta do proprio FliperOS."""

    def test_the_code_check(self):
        bad = {'a.js': 'const x = eval("1");', 'b.js': 'new Function("return 1")', 'c.js': 'setTimeout("go()", 1)',
               'd.js': 'import(name)', 'e.js': 'WebAssembly.instantiate(b)', 'f.js': 'new WebSocket("ws://h")',
               'g.js': 'navigator.serviceWorker.register("sw.js")', 'h.js': 'document.cookie',
               'i.css': 'a { background: url(//evil.example/x.png) }', 'j.html': '<a href="javascript:x()">',
               'k.html': '<script>setInterval("x()", 9)</script>', 'l.svg': '<svg onload="x()"></svg>',
               'm.svg': '<svg><script>x()</script></svg>', 'n.js': 'fetch("https://evil.example/")'}
        for name, text in bad.items():
            self.assertTrue(theme.scan_code(name, text), name)
        good = {'a.js': '// eval(x) in a comment\nconst s = "a // b"; import("./mod.js"); fetch("img.png")',
                'b.svg': '<svg xmlns="http://www.w3.org/2000/svg"><rect/></svg>', 'c.css': '/* https://x.y */ a{}',
                'd.html': '<!-- https://x.y --><script src="main.js"></script>', 'e.png': 'eval(1)'}
        for name, text in good.items():
            self.assertIsNone(theme.scan_code(name, text), name)
        self.assertEqual(theme.scan_code('x.js', 'let a;\n\neval(1)'), 'x.js:3: eval')
        # Os temas que vem com o FliperOS passam.
        for folder in ('esqueleto', 'fliperos'):
            self.assertIsNone(theme.scan_folder(str(SYSTEM_THEMES / folder)), folder)

    def test_the_installer_refuses_bad_code(self):
        files = good_files()
        files['frontend/main.js'] = 'fliperos.ready(); eval(atob("..."));'
        z = self.zip(files=files)
        with self.assertRaises(theme.Bad) as cm:
            theme.install(str(z))
        self.assertEqual(cm.exception.code, 'code')
        self.assertIn('frontend/main.js:1: eval', cm.exception.text('en'))
        self.assertFalse((self.themes / 'neon').exists())

    def backend(self):
        loader = SourceFileLoader('fliperos_ui_guard', str(GUI / 'fliperos-ui'))
        ui = importlib.util.module_from_spec(importlib.util.spec_from_loader('fliperos_ui_guard', loader))
        loader.exec_module(ui)
        be = ui.Backend.__new__(ui.Backend)
        be.pressed, be.log_times = {}, []
        return be, ui

    @unittest.skipUnless(importlib.util.find_spec("pygame"), "sem o pygame")
    def test_the_mouse_is_the_controls_and_the_arrow(self):
        """Um mouse USB: os botoes e a roda viram os do controle (b1, b2, cima,
        baixo: valem em todo tema e no Matchmaker); o movimento vai a pagina,
        girado com o monitor em pe; o SDK desenha a seta e a esconde parada."""
        import pygame
        be, ui = self.backend()
        be.pg = pygame
        sent = []
        be.send = sent.append
        for orientation, rel, moved in ((None, (6, -3), [6, -3]), ("vertical-cw", (6, -3), [-3, -6]),
                                        ("vertical-ccw", (6, -3), [3, 6])):
            be.orientation = orientation
            be.mouse_moved, be.mouse_keys, be.mouse_shown = [0, 0], [], False
            be.mouse_event(pygame.event.Event(pygame.MOUSEMOTION, rel=rel, pos=(0, 0), buttons=(0, 0, 0)))
            self.assertEqual(be.mouse_moved, moved, orientation)
        for button, key in ((1, "b1"), (3, "b2")):
            be.mouse_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=(0, 0)))
        be.mouse_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=2, pos=(0, 0)))
        be.mouse_event(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=1))
        be.mouse_event(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-2))
        sent.clear()
        self.assertEqual(be.mouse_flush(), ["b1", "b2", "up", "down"])
        self.assertEqual(sent, [{"ev": "mouse", "op": "move", "dx": 3, "dy": 6}])
        self.assertEqual(be.mouse_flush(), [])          # parado: nada vai
        self.assertEqual(len(sent), 1)
        source = (GUI / 'fliperos-ui').read_text()
        self.assertIn("self.input.mouse_sink = self.mouse_event", source)
        self.assertIn("acts = list(poll()) + self.mouse_flush()", source)
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        self.assertIn('if (name === "mouse") return onMouse(data);', sdk)
        self.assertIn('if (mouse.at && now - mouse.at > MOUSE_HIDE) mouseHide();', sdk)
        app = (GUI / 'themes/fliperos/frontend/app.js').read_text()
        self.assertIn('canvas.addEventListener("mousemove"', app)
        self.assertIn('if (a.startsWith("goto:")) {', app)

    def test_the_backend_wants_a_real_press(self):
        be, ui = self.backend()
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('FLIPEROS_UI_DEV', None)
            for call, args in (('launch', {'id': 'x'}), ('edit', {}), ('hide', {}), ('theme', {'id': 'x'}), ('exit', {}),
                               ('frontend', {'data': {'commercial': True}}), ('link', {'op': 'host'}),
                               ('media', {'op': 'open'}), ('sounds', {'op': 'apply'})):
                with self.assertRaises(PermissionError, msg=call):
                    be.guard(call, args)
            # Onde o cursor esta e o estado da rede: sem botao.
            be.guard('frontend', {'data': {'category': 'mame', 'game': 'pacman', 'positions': {}}})
            be.guard('link', {'op': 'state'})
            be.guard('favourite', {'id': 'x', 'on': True})
            # As teclas das telas do FliperOS so vem do controle.
            with self.assertRaises(PermissionError):
                be.guard('flow', {'op': 'act', 'action': 'b1'})
            be.pressed['b1'] = time.monotonic()
            be.guard('launch', {'id': 'x'})
            be.pressed['b1'] = time.monotonic() - 10
            with self.assertRaises(PermissionError):
                be.guard('launch', {'id': 'x'})
            # O tamanho do que o tema guarda e o ritmo do log.
            with self.assertRaises(PermissionError):
                be.guard('settings', {'data': {'x': 'y' * (70 << 10)}})
            for _ in range(be.LOG_PER_MINUTE):
                be.guard('log', {'text': 'x'})
            with self.assertRaises(PermissionError):
                be.guard('log', {'text': 'x'})
        with mock.patch.dict(os.environ, {'FLIPEROS_UI_DEV': '1'}):
            be.guard('launch', {'id': 'x'})

    def test_delete_goes_through_fliperos_question(self):
        ui = (GUI / 'fliperos-ui').read_text()
        block = ui[ui.index('        if call == "delete":'):ui.index('        if call == "hide":')]
        self.assertIn('self.flow.ask(', block)
        self.assertNotIn('n = self.lib.delete(g)\n            self.index.clear()\n            return n', block)
        # A unica pergunta: com o jogo e os arquivos (delete), desenhada pelo
        # tema padrao como a caixa de apagar; o menu do SDK nao pergunta antes.
        self.assertIn('extra={"delete": {"title": title, "files": files, "clone": bool(parent)}}', block)
        view = (GUI / 'sdk/pixel/view.js').read_text()
        self.assertIn('confirm: draw_confirm', view)
        self.assertIn('if (s.delete) draw_delete(fe, ui, now, s); else draw_storage(fe, ui, now, s);', view)
        menu = (GUI / 'sdk/menu/menu.js').read_text()
        self.assertNotIn('m.overlay = "delete"', menu)
        self.assertIn('deleteAct(g.id);', menu)
        self.assertIn('confirm(body, s)', (SYSTEM_THEMES / 'esqueleto/frontend/js/link.js').read_text())


class SimulatorTests(unittest.TestCase):
    """O simulador de temas do painel (config/web/themesim.*): a pagina do
    tema num quadro sandbox, sem rede, que so fala por mensagens."""

    def test_every_flow_screen_and_the_files(self):
        data = (GUI / 'sdk/sim/cabinet.js').read_text()
        flows = set(re.findall(r'^    ([a-z]+): \{ kind: "\1"', data, re.M))
        kinds = set(re.findall(r'o == "([a-z]+)"', (GUI / 'uiflow.py').read_text()))
        self.assertEqual(flows, kinds)
        html = (ROOT / 'config/web/themesim.html').read_text()
        for src in ('codemirror.js', 'themesim.js', 'themesim.css'):
            self.assertIn(src, html)
            self.assertTrue((ROOT / 'config/web' / src).is_file(), src)
        self.assertIn('src="/sdk/sim/cabinet.js"', html)
        self.assertIn('sandbox="allow-scripts"', html)
        self.assertNotIn('allow-same-origin', html)
        self.assertTrue((ROOT / 'config/web/codemirror-LICENSE.txt').is_file())
        sim = (ROOT / 'config/web/themesim.js').read_text()
        self.assertNotIn('contentDocument', sim)
        self.assertIn('e.source !== frameWin()', sim)
        sdk = (GUI / 'sdk/fliperos.js').read_text()
        self.assertIn('/^\\/simview\\//.test(location.pathname)', sdk)

    def test_the_panel_serves_the_theme_with_the_drafts(self):
        web = load('fliperos_web_sim', ROOT / 'config/fliperos-web')
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'neon'
            (folder / 'frontend').mkdir(parents=True)
            (folder / 'frontend/index.html').write_text('<p>neon</p>')
            (folder / 'style.css').write_text('x')
            fake = mock.Mock()
            fake.themes.return_value = {'neon': {'id': 'neon', 'path': str(folder), 'origin': 'user'}}
            fake.scan_code = theme.scan_code
            with mock.patch.object(web, 'GUI', str(GUI)), mock.patch.object(web, 'theme_module', return_value=fake):
                self.assertTrue(web.sim_file('/sdk/fliperos.js')[0])
                key = web.sim_key()
                view = '/simview/%s/theme/neon/' % key
                self.assertEqual(web.sim_file(view + 'frontend/index.html'), (str((folder / 'frontend/index.html').resolve()), None))
                web.SIM_DRAFTS[('neon', 'style.css')] = b'y'
                self.assertEqual(web.sim_file(view + 'style.css'), (None, b'y'))
                web.SIM_DRAFTS.clear()
                for bad in ('/theme/neon/style.css', '/simview/wrong/theme/neon/style.css', view + '../neon/style.css',
                            '/sdk/../fliperos-ui', '/simview/%s/theme/other/style.css' % key, view + '.hidden', '/etc/passwd'):
                    self.assertEqual(web.sim_file(bad), (None, None), bad)
                # Nenhuma conexao do quadro (nem com o painel).
                self.assertIn('connect-src blob: data:', web.SIM_HEADERS['Content-Security-Policy'])
                # Gravar: so um tema da pessoa, so texto do tema, sem sair da pasta, sem codigo recusado.
                self.assertTrue(web.sim_save('neon', {'style.css': 'z', 'frontend/new.js': 'k'}))
                self.assertEqual((folder / 'style.css').read_text(), 'z')
                for files in ({'../x.css': 'a'}, {'a.exe': 'a'}, {'.git/config': 'a'}, {'frontend/x.js': 'eval(1)'}):
                    with self.assertRaises(ValueError):
                        web.sim_save('neon', files)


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

    def test_the_default_engine_is_html_but_classic_up_to_2_gb(self):
        tool = ROOT / 'config/fliperos-ui-engine'
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            lib = d / 'QtWebEngine.so'
            lib.write_text('')
            conf, mem = d / 'fliperos.conf', d / 'meminfo'

            def engine(kb, line=None, qt=True):
                conf.write_text('launcher=fliperos\n' + (line + '\n' if line else ''))
                mem.write_text('MemTotal:       %d kB\nMemFree:  1 kB\n' % kb)
                env = dict(os.environ, FLIPEROS_CONF=str(conf), FLIPEROS_MEMINFO=str(mem),
                           FLIPEROS_QTWEBENGINE=str(lib if qt else d / 'none'))
                return subprocess.run(['bash', str(tool)], env=env, capture_output=True, text=True).stdout.strip()

            self.assertEqual(engine(3900000), 'web')               # 4 GB: the HTML themes
            self.assertEqual(engine(1950000), 'pygame')            # 2 GB: the classic one
            self.assertEqual(engine(1000000), 'pygame')
            self.assertEqual(engine(1950000, 'ui_engine=web'), 'web')       # the person's choice counts
            self.assertEqual(engine(3900000, 'ui_engine=pygame'), 'pygame')
            self.assertEqual(engine(3900000, qt=False), 'pygame')  # no Qt WebEngine: the classic one
        rootfs = (ROOT / 'fliperos-rootfs.sh').read_text()
        self.assertIn('config/fliperos-ui-engine', rootfs)
        for rel in ('fliperos-setup/lib/system.sh', 'fliperos-setup/screens/setup-menu.sh'):
            self.assertNotIn('conf_get ui_engine', (ROOT / rel).read_text(), rel)

    def test_the_session_falls_back_to_the_classic_frontend(self):
        session = (ROOT / 'config/fliperos-session').read_text()
        self.assertIn('fliperos-ui-engine" 2> /dev/null) == web ]]', session)
        self.assertIn('rc=75', session)
        backend = (GUI / 'fliperos-ui').read_text()
        self.assertIn('EXIT_FALLBACK = 75', backend)


if __name__ == '__main__':
    unittest.main()
