#!/usr/bin/env python3
"""O fim do workflow Emuladores (.github/workflows/emulators.yml): com os
emuladores recompilados no ultimo commit dos projetos (tools/emulator-bump.sh)
e os .deb no release "packages" (tools/publish-packages.sh), escreve o update
que os leva aos gabinetes e a versao nova da ISO, que terminam no mesmo ponto
(CLAUDE.md, regras 8 e 9).

    tools/emulator-release.py guard
        status 2 se o main tem mudancas no sistema (fliperos-setup, config,
        packaging, os scripts de build) desde o ultimo update que nao sao as
        receitas dos emuladores: o update levaria junto coisas sem notas. Elas
        saem antes num update de quem as fez; o admin pode lancar mesmo assim.

    tools/emulator-release.py write INFO...
        INFO: o que o tools/emulator-bump.sh escreveu (FLIPEROS_BUMP_INFO), uma
        linha NOME<TAB>antes<TAB>depois<TAB>versao-revisao. Escreve as notas do
        update (updates/notes/NNNN.md e pt-BR), o numero dele nos textos do
        Compartilhar, a versao nova (0.36 -> 0.37) onde o ultimo commit de versao
        a pos (o FLIPEROS_VERSION, o README, a wiki, o site...), a secao dela no
        CHANGELOG.md e no site, e imprime o titulo do update.

O texto do Telegram da versao e a secao do CHANGELOG (docs/telegram/VERSAO.md,
com fotos, e so das versoes escritas a mao).
"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYSTEM = ['fliperos-setup', 'config', 'packaging', 'patches', 'fliperos-rootfs.sh', 'fliperos-mkiso.sh']
# Novo conteudo de cada versao, nao a troca do numero: o replay nao mexe aqui.
NOT_REPLAYED = ('CHANGELOG.md', 'docs/telegram/', 'updates/')
HEADLINE = "**Emulators at their projects' latest code"


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def index(ref=None):
    """[(numero, commit)] do updates/index (de um ref, ou o da arvore)."""
    text = git('show', '%s:updates/index' % ref) if ref else (ROOT / 'updates/index').read_text()
    out = []
    for line in text.splitlines():
        cols = line.split('\t')
        if len(cols) >= 2 and cols[0].isdigit():
            out.append((int(cols[0]), cols[1]))
    return out


def mkiso_version(text=None):
    text = text if text is not None else (ROOT / 'fliperos-mkiso.sh').read_text()
    return re.search(r'^FLIPEROS_VERSION="(.*)"$', text, re.M).group(1)


def next_version(version):
    major, minor = version.split('.')[:2]
    return '%s.%d' % (major, int(minor) + 1)


def labels():
    """fliperos-flycast -> Flycast (a tabela do config/fliperos-emulators)."""
    out = {}
    for line in (ROOT / 'config/fliperos-emulators').read_text().splitlines():
        cols = line.split('|')
        if len(cols) == 4 and re.match(r'^[a-z0-9-]+$', cols[0]):
            out['fliperos-' + cols[0]] = cols[3].split(' (')[0]
    return out


def join(words, last):
    return words[0] if len(words) == 1 else '%s %s %s' % (', '.join(words[:-1]), last, words[-1])


def short(pin):
    return pin[:7] if re.match(r'^[0-9a-f]{40}$', pin) else pin


def guard():
    last = index()[-1][1]
    changed = git('diff', '--name-only', last, 'HEAD', '--', *SYSTEM).split()
    pending = [f for f in changed if not re.match(r'^packaging/packages/fliperos-[a-z0-9-]+\.sh$', f)]
    if pending:
        print('changes since update %d that are in no update yet:' % index()[-1][0])
        print('\n'.join('  ' + f for f in pending))
        return 2
    return 0


def read_info(paths):
    built = []
    for path in paths:
        for line in Path(path).read_text().splitlines():
            cols = line.split('\t')
            if len(cols) == 4:
                built.append(dict(zip(('name', 'old', 'new', 'version'), cols)))
    return sorted(built, key=lambda b: b['name'])


def replay(old, new, old_update, new_update):
    """O ultimo commit de versao trocou PREV por OLD (e o numero do update) em
    algumas linhas: as mesmas linhas, se ainda estao la, passam a NEW."""
    commits = git('log', '--format=%H', '-S', 'FLIPEROS_VERSION="%s"' % old, '--', 'fliperos-mkiso.sh').split()
    if not commits:
        raise SystemExit('emulator-release: no commit set FLIPEROS_VERSION="%s"' % old)
    commit = commits[-1]
    diff = git('show', '--format=', '-U0', '--no-renames', commit)
    prev = re.search(r'^-FLIPEROS_VERSION="(.*)"$', diff, re.M).group(1)
    try:
        prev_update = index(prev)[-1][0]
    except subprocess.CalledProcessError:
        prev_update = None
    lines = {}                       # arquivo -> {linha de agora: linha nova}
    path = None
    minus, plus = [], []

    def flush():
        for a, b in zip(minus, plus):
            swap = lambda s, x, y: re.sub(r'(?<![\d.])%s(?!\d)' % re.escape(x), y, s)
            if swap(a, prev, old) == b:
                lines.setdefault(path, {})[b] = swap(b, old, new)
            elif prev_update is not None and swap(swap(a, prev, old), str(prev_update), str(old_update)) == b:
                lines.setdefault(path, {})[b] = swap(swap(b, old, new), str(old_update), str(new_update))
        minus.clear()
        plus.clear()

    for line in diff.splitlines():
        if line.startswith('+++ '):
            flush()
            path = line[6:] if line.startswith('+++ b/') else None
        elif line.startswith('--- ') or line.startswith('@@'):
            flush()
        elif line.startswith('-'):
            if plus:
                flush()
            minus.append(line[1:])
        elif line.startswith('+'):
            plus.append(line[1:])
    flush()
    done = []
    for name, swaps in lines.items():
        if name is None or name.startswith(NOT_REPLAYED) or not (ROOT / name).is_file():
            continue
        file = ROOT / name
        text = file.read_text(encoding='utf-8')
        out = [swaps.get(l, l) for l in text.split('\n')]
        if out != text.split('\n'):
            file.write_text('\n'.join(out), encoding='utf-8')
            done.append(name)
    return done


def insert_before(name, marker, line):
    """line (e uma quebra) no comeco da linha onde o marker aparece primeiro."""
    file = ROOT / name
    text = file.read_text(encoding='utf-8')
    at = text.find(marker)
    if at < 0:
        raise SystemExit('emulator-release: %s has no %r' % (name, marker))
    start = text.rfind('\n', 0, at) + 1
    file.write_text(text[:start] + line.rstrip('\n') + '\n' + ('\n' if line.endswith('\n\n') else '') + text[start:],
                    encoding='utf-8')


def write(paths):
    built = read_info(paths)
    if not built:
        raise SystemExit('emulator-release: nothing was built')
    names = labels()
    for b in built:
        b['label'] = names.get(b['name'], b['name'][len('fliperos-'):])
        b['tag'] = not re.match(r'^[0-9a-f]{40}$', b['new'])
    shown = [b['label'] for b in built]
    one = len(built) == 1
    last, _ = index()[-1]
    n = last + 1
    old = mkiso_version()
    new = next_version(old)
    old_update = index(old)[-1][0]
    today = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')

    title = "%s at %s latest code" % (join(shown, 'and'), "its project's" if one else "their projects'")
    pt_title = '%s no código mais novo do%s projeto%s' % (join(shown, 'e'), '' if one else 's', '' if one else 's')

    def what(b, pt=False):
        if b['tag']:
            return ('versão %s (era %s)' if pt else 'release %s (was %s)') % (b['new'], b['old'])
        return ('commit %s (era %s)' if pt else 'commit %s (was %s)') % (short(b['new']), short(b['old']))

    en = ['- **%s at its project\'s latest code.** Built from %s with the FliperOS patches '
          '(package %s %s). FliperOS %s comes out with it.' % (b['label'], what(b), b['name'], b['version'], new)
          for b in built]
    pt = ['- **%s no código mais novo do projeto.** Compilado da %s com os patches do FliperOS '
          '(pacote %s %s). O FliperOS %s sai com ele.' % (b['label'], what(b, True), b['name'], b['version'], new)
          for b in built]
    # Notas do update N que alguem ja escreveu (o "lancar mesmo assim" do
    # admin, com mudancas sem update no main): as dos emuladores vem depois.
    for name, lines in (('updates/notes/%04d.md' % n, en), ('updates/notes/pt-BR/%04d.md' % n, pt)):
        file = ROOT / name
        before = file.read_text(encoding='utf-8').rstrip('\n') + '\n' if file.is_file() else ''
        file.write_text(before + '\n'.join(lines) + '\n', encoding='utf-8')

    # O botao Compartilhar: a novidade do texto fica (um emulador mais novo nao
    # tira o destaque das ultimas); o numero do update sobe (check-share.mjs).
    share = ROOT / 'website/src/lib/share-texts.json'
    text = share.read_text(encoding='utf-8')
    text, count = re.subn(r'("update":\s*)\d+', r'\g<1>%d' % n, text, count=1)
    if not count:
        raise SystemExit('emulator-release: share-texts.json has no "update"')
    share.write_text(text, encoding='utf-8')
    json.loads(text)

    replay(old, new, old_update, n)

    # A secao do CHANGELOG.md: o texto do release (tools/release-publish.sh).
    updates = [(u, t) for u, t in titles() if u > old_update]
    first = updates[0][0] if updates else n
    span = 'update %d' % n if first == n else 'updates %d to %d' % (first, n)
    # (o update N entra no updates/index depois, pelo tools/make-update.sh)
    system = ['- **%s** (update %d)' % (t, u) for u, t in updates] + ['- **%s** (update %d)' % (title, n)]
    packages = ['- `%s` (%s): %s from %s of its project, with the FliperOS patches'
                % (b['name'], b['version'], b['label'], what(b)) for b in built]
    section = '\n'.join([
        '## %s' % new, '',
        "%s, and %s**: %s brings %s built from %s latest code with the FliperOS patches, and everything "
        'from %s.' % (HEADLINE, span, new, join(shown, 'and'), "its project's" if one else "their projects'", span),
        '', '**System changes:**', '', *system, '',
        '**Package changes:**', '', *packages, '',
        '**fliperos-setup changes:**', '', '- Only what the updates above brought', '',
        '**Tool changes:**', '',
        "- The admin area's Emulators page rebuilt %s in GitHub Actions and published update %d and this ISO"
        % (join(shown, 'and'), n), '', ''])
    insert_before('CHANGELOG.md', '## %s\n' % old, section)

    # O site: a linha do tempo (RELEASES) e as novidades de cada versao.
    insert_before('website/src/lib/site.ts', "{ version: '%s'," % old, "  { version: '%s', date: '%s' }," % (new, today))
    pt_span = ('update %d' % n) if first == n else ('updates %d a %d' % (first, n))
    notes = {'en-US': [title, 'Everything from %s' % span],
             'pt-BR': [pt_title, 'Tudo do%s %s' % ('' if first == n else 's', pt_span)]}
    for lang, items in notes.items():
        insert_before('website/src/i18n/%s.ts' % lang, "'%s': [" % old,
                      "      '%s': [%s]," % (new, ', '.join(ts_string(i) for i in items)))
    return title


def ts_string(text):
    return "'%s'" % text.replace('\\', '\\\\').replace("'", "\\'")


def titles():
    out = []
    for line in (ROOT / 'updates/index').read_text().splitlines():
        cols = line.split('\t')
        if len(cols) >= 5 and cols[0].isdigit():
            out.append((int(cols[0]), cols[4]))
    return out


def main(argv):
    if argv[:1] == ['guard']:
        return guard()
    if argv[:1] == ['write'] and len(argv) > 1:
        print(write(argv[1:]))
        return 0
    print(__doc__.strip(), file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
