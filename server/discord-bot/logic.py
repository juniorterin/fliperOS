"""O que o robo do Discord decide, sem falar com o Discord (os testes usam isto direto): os textos das copias da ponte e
das traducoes, o nome com que uma copia aparece, e o que fazer com um arquivo ou link mandado ao servidor.

O comportamento e o do robo do Telegram (tools/telegram-translate/worker.js): o mesmo texto, as mesmas bandeiras."""
import re

NAMES = {'pt': 'portuguese', 'en': 'english', 'es': 'spanish', 'it': 'italian'}
FLAGS = {'pt': '\U0001F1E7\U0001F1F7', 'en': '\U0001F1FA\U0001F1F8', 'es': '\U0001F1EA\U0001F1F8', 'it': '\U0001F1EE\U0001F1F9'}
TEXT_MAX = 2000

# Os pacotes, os mesmos nomes do Worker do Telegram (PACKAGE_NAME, PART_NAME, LOOSE_NAME).
PACKAGE_NAME = re.compile(r'\.fliperos-(?:customgame|theme)\.zip$', re.I)
PART_NAME = re.compile(r'^(.+\.fliperos-customgame\.zip)\.(\d{3})$', re.I)
LOOSE_NAME = re.compile(r'^(.+?)[._ -]+fliperos[._ -]*customgame[._ -]*zip(?:[._ -]*(\d{1,3}))?$', re.I)
# Um link direto para um pacote (uma release do GitHub, um servidor qualquer que entregue o arquivo por pedacos): o pacote
# grande que nao cabe num anexo do Discord. O ?... do fim (um link assinado) fica no endereco.
PACKAGE_LINK = re.compile(r'<?(https?://[^\s<>]+?\.fliperos-(?:customgame|theme)\.zip(?:\?[^\s<>]*)?)>?(?=\s|$)', re.I)


def cut(text, limit):
    return text if len(text) <= limit else text[:limit - 1].rstrip() + '…'


def file_kind(name):
    """O que um arquivo mandado ao servidor e: 'package' (jogo custom ou tema, o robo faz o card), 'part' (uma parte de um
    pacote dividido), 'badname' (um nome quase certo, que o gabinete nao reconhece) ou None."""
    name = name or ''
    if PACKAGE_NAME.search(name):
        return 'package'
    if PART_NAME.match(name):
        return 'part'
    if LOOSE_NAME.match(name):
        return 'badname'
    return None


def package_links(text):
    """Os links de pacotes num texto, sem repetir."""
    out = []
    for url in PACKAGE_LINK.findall(text or ''):
        if url not in out:
            out.append(url)
    return out


def link_file_name(url):
    """O nome do arquivo no fim do link, sem o ?... e com os %XX desfeitos."""
    from urllib.parse import unquote, urlsplit
    return unquote(urlsplit(url).path.rsplit('/', 1)[-1])


def text_in(done, text, lang):
    """O texto no idioma lang: a traducao, ou o original (mensagem curta, em outro idioma, ou ja nesse idioma)."""
    if not done or done.get('src') not in NAMES or done['src'] == lang:
        return text
    return (done.get('out') or {}).get(lang) or text


def local_translation(done, lang):
    """Num canal de idioma, uma mensagem escrita em outro idioma ganha ali a traducao para o idioma do canal (o texto
    da resposta), ou None."""
    if not done or done.get('src') not in NAMES or done['src'] == lang:
        return None
    out = (done.get('out') or {}).get(lang)
    return cut(FLAGS[lang] + ' ' + out, TEXT_MAX) if out else None


def translations_reply(done):
    """Fora dos canais de idioma: a resposta com as tres traducoes, ou None."""
    if not done or done.get('src') not in NAMES:
        return None
    out = done.get('out') or {}
    parts = [FLAGS[l] + ' ' + out[l] for l in NAMES if l != done['src'] and out.get(l)]
    return cut('\n\n'.join(parts), TEXT_MAX) if parts else None


def copy_name(lang, name):
    """O nome com que a copia aparece nos outros canais: a bandeira do canal de onde veio e o nome de quem escreveu. O
    Discord recusa um nome de webhook com "discord" ou "clyde", e corta em 80."""
    name = re.sub(r'(?i)disc(o)rd', 'Disc·ord', name or '?')
    name = re.sub(r'(?i)cl(y)de', 'Cl·yde', name)
    return cut(FLAGS[lang] + ' ' + name.strip(), 80)


def copy_content(body, quote='', extras=()):
    """O texto de uma copia: a linha de quem ela responde (pequena, em cinza), o texto e o que nao foi como anexo (um
    arquivo grande demais, uma figurinha) como link."""
    lines = []
    if quote:
        lines.append('-# ↪ ' + quote)
    if body:
        lines.append(body)
    lines += list(extras)
    text = '\n'.join(lines)
    if len(text) <= TEXT_MAX:
        return text
    # O texto cede, a linha da resposta e os links ficam.
    room = TEXT_MAX - len('\n'.join(l for l in lines if l is not body)) - 1
    return '\n'.join(cut(l, max(room, 1)) if l is body else l for l in lines)[:TEXT_MAX]


def quote_line(name, url=''):
    """A linha da resposta: o nome de quem escreveu a mensagem respondida, com o link para ela no mesmo canal."""
    name = re.sub(r'([\\*_~|`\[\]])', r'\\\1', cut(name or '?', 64))
    return '[%s](<%s>)' % (name, url) if url else name


PART_TEXT = (
    FLAGS['pt'] + ' ⚠️ **Pacote em partes.** O Discord não aceita arquivos tão grandes, então as partes não viram '
    'card aqui. Mande o pacote inteiro como link direto (uma release do GitHub, por exemplo) ou no grupo do Telegram: '
    'https://t.me/fliperos15khz\n'
    + FLAGS['en'] + ' ⚠️ **Split package.** Discord does not take files this big, so the parts do not become a card '
    'here. Send the whole package as a direct link (a GitHub release, for example) or in the Telegram group: '
    'https://t.me/fliperos15khz')

LINK_BAD_TEXT = (
    FLAGS['pt'] + ' ⚠️ Não deu para abrir o link do pacote: o endereço tem de levar direto ao arquivo `%s`.\n'
    + FLAGS['en'] + ' ⚠️ The package link could not be opened: the address must lead straight to the file `%s`.')
