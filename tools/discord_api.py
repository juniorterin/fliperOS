"""O Discord do FliperOS, para quem ja fala com o Telegram: a API REST do bot (so o que os robos usam) e o texto do
Telegram (HTML: <b>, <i>, <code>, <a href>) em markdown do Discord.

Quem usa: o robo do servidor (server/discord-bot), para os cards dos pacotes de jogo custom e dos temas, e o
tools/telegram-post.py, que posta as versoes e os updates tambem no canal de anuncios do Discord.

Sem dependencias: so a biblioteca padrao (o workflow do GitHub roda com o python3 do sistema)."""
import html
import io
import json
import re
import time
import urllib.error
import urllib.request
import uuid

API = 'https://discord.com/api/v10'
TEXT_MAX = 2000          # uma mensagem do Discord
FILES_MAX = 10           # anexos numa mensagem
USER_AGENT = 'DiscordBot (https://github.com/juniorterin/fliperOS, 1)'


class DiscordError(Exception):
    """status: o codigo HTTP (0 sem rede). refused: o Discord recusou o que foi mandado (grande demais, formato), e nao
    adianta mandar igual de novo."""

    def __init__(self, text, status=0):
        super().__init__(text)
        self.status = status
        self.refused = status in (400, 413)


# ── O texto ──

def escape_md(text):
    """Um texto comum sem virar formatacao no Discord (um nome com _ ou * nao vira italico): *, _, ~, | e ` (e o \\)
    ganham a barra, e um #, > ou - no comeco da linha tambem. Um link fica como esta (a barra entraria no endereco)."""
    text = ''.join(part if n % 2 else re.sub(r'([\\*_~|`])', r'\\\1', part)
                   for n, part in enumerate(re.split(r'(https?://\S+)', text)))
    # No comeco da linha: "# " vira titulo, "> " citacao, "- " lista (o Telegram mostra como veio).
    return re.sub(r'(?m)^(\s*)([#>-])', r'\1\\\2', text)


TAG = re.compile(r'<(/?)(b|strong|i|em|u|s|code|pre|a|blockquote|tg-spoiler|span)(\s[^>]*)?>', re.I)
MD = {'b': '**', 'strong': '**', 'i': '*', 'em': '*', 'u': '__', 's': '~~', 'code': '`', 'tg-spoiler': '||', 'span': '||'}


def html_to_md(text):
    """O HTML do Telegram (o que o parse_mode HTML aceita) em markdown do Discord. Dentro de <code> nada se escapa."""
    out, pos, stack, link = [], 0, [], None
    for m in TAG.finditer(text):
        chunk = html.unescape(text[pos:m.start()])
        out.append(chunk if 'code' in stack or 'pre' in stack else escape_md(chunk))
        pos = m.end()
        closing, tag, attrs = m.group(1) == '/', m.group(2).lower(), m.group(3) or ''
        if tag == 'a':
            if not closing:
                href = re.search(r'href\s*=\s*"([^"]*)"', attrs) or re.search(r"href\s*=\s*'([^']*)'", attrs)
                link = html.unescape(href.group(1)) if href else None
                out.append('[' if link else '')
            else:
                out.append('](<%s>)' % link if link else '')
                link = None
            continue
        if tag == 'pre':
            out.append('\n```\n' if not closing else '\n```\n')
        elif tag == 'blockquote':
            if not closing:
                out.append('\n> ')
        else:
            out.append(MD[tag])
        if closing:
            if tag in stack:
                stack.remove(tag)
        else:
            stack.append(tag)
    chunk = html.unescape(text[pos:])
    out.append(chunk if 'code' in stack or 'pre' in stack else escape_md(chunk))
    return re.sub(r'\n{3,}', '\n\n', ''.join(out)).strip('\n')


def chunks(text, limit=TEXT_MAX):
    """O texto em mensagens de ate limit caracteres, cortadas no fim de um paragrafo ou de uma linha (uma linha maior que
    isso, no ultimo espaco)."""
    text = text.strip()
    out = []
    while len(text) > limit:
        cut = text.rfind('\n\n', 0, limit)
        if cut < limit // 2:
            cut = text.rfind('\n', 0, limit)
        if cut < limit // 2:
            cut = text.rfind(' ', 0, limit)
        if cut <= 0:
            cut = limit
        out.append(text[:cut].rstrip())
        text = text[cut:].lstrip('\n ')
    if text:
        out.append(text)
    return out


def cut(text, limit):
    """O texto cabendo em limit caracteres, com reticencias."""
    return text if len(text) <= limit else text[:limit - 1].rstrip() + '…'


def jump_url(guild, channel, message):
    return 'https://discord.com/channels/%s/%s/%s' % (guild, channel, message)


# ── A API ──

def multipart(payload, files):
    boundary = uuid.uuid4().hex
    body = io.BytesIO()
    body.write(('--%s\r\nContent-Disposition: form-data; name="payload_json"\r\nContent-Type: application/json\r\n\r\n'
                % boundary).encode())
    body.write(json.dumps(payload).encode())
    body.write(b'\r\n')
    for n, (name, data) in enumerate(files):
        safe = name.replace('"', '_').replace('\r', '').replace('\n', '')
        body.write(('--%s\r\nContent-Disposition: form-data; name="files[%d]"; filename="%s"\r\n'
                    'Content-Type: application/octet-stream\r\n\r\n' % (boundary, n, safe)).encode())
        body.write(data)
        body.write(b'\r\n')
    body.write(('--%s--\r\n' % boundary).encode())
    return body.getvalue(), 'multipart/form-data; boundary=' + boundary


class Discord:
    """A API do bot. Um 429 espera o que o Discord pede e tenta de novo."""

    def __init__(self, token, sleep=time.sleep):
        self.token = token
        self.sleep = sleep

    def request(self, method, path, payload=None, files=None):
        if files:
            body, content_type = multipart(payload or {}, files)
        else:
            body = json.dumps(payload).encode() if payload is not None else None
            content_type = 'application/json'
        for attempt in range(6):
            request = urllib.request.Request(API + path, body, method=method, headers={
                'Authorization': 'Bot ' + self.token, 'Content-Type': content_type, 'User-Agent': USER_AGENT})
            try:
                with urllib.request.urlopen(request, timeout=300) as response:
                    data = response.read()
                    return json.loads(data) if data else None
            except urllib.error.HTTPError as error:
                raw = error.read() or b'{}'
                try:
                    answer = json.loads(raw)
                except ValueError:
                    answer = {'message': raw[:200].decode('utf-8', 'replace')}
                if error.code == 429:
                    self.sleep(float(answer.get('retry_after', 5)) + 0.5)
                    continue
                if error.code >= 500 and attempt < 3:
                    self.sleep(3)
                    continue
                # A mensagem do Discord, nunca o cabecalho (ele leva o token).
                raise DiscordError('Discord refused %s %s: %s %s' % (method, path.split('?')[0], error.code,
                                                                    answer.get('message', '')), error.code) from None
            except urllib.error.URLError as error:
                if attempt >= 4:
                    raise DiscordError('Discord not reachable: %s' % error.reason) from None
                self.sleep(5)
        raise DiscordError('Discord kept answering "too many requests"', 429)

    def send(self, channel, content='', files=(), reply_to=None, suppress_embeds=True):
        """Uma mensagem (content ate 2000) com anexos [(nome, bytes)], respondendo a reply_to. Ninguem e chamado
        (allowed_mentions vazio): um @everyone no texto de alguem nao vira aviso para o servidor todo."""
        payload = {'content': content, 'allowed_mentions': {'parse': []}}
        if suppress_embeds:
            payload['flags'] = 1 << 2
        if reply_to:
            payload['message_reference'] = {'message_id': str(reply_to), 'fail_if_not_exists': False}
        if files:
            payload['attachments'] = [{'id': n, 'filename': name} for n, (name, _) in enumerate(files)]
        return self.request('POST', '/channels/%s/messages' % channel, payload, list(files))

    def send_long(self, channel, content, reply_to=None):
        """Um texto de qualquer tamanho, em mensagens de 2000; so a primeira responde. Devolve a ultima."""
        sent = None
        for n, part in enumerate(chunks(content)):
            sent = self.send(channel, part, reply_to=reply_to if n == 0 else None)
        return sent

    def edit(self, channel, message, content):
        return self.request('PATCH', '/channels/%s/messages/%s' % (channel, message),
                            {'content': content, 'allowed_mentions': {'parse': []}})

    def crosspost(self, channel, message):
        """Num canal de anuncios, a mensagem vai tambem aos servidores que seguem o canal."""
        return self.request('POST', '/channels/%s/messages/%s/crosspost' % (channel, message))

    def channel(self, channel):
        return self.request('GET', '/channels/%s' % channel)

    def guild(self, guild):
        return self.request('GET', '/guilds/%s' % guild)


def upload_limit(premium_tier):
    """O tamanho de um anexo que o servidor aceita, pelo nivel de impulso (boost): 10 MB, 50 MB no nivel 2, 100 MB no 3."""
    return {2: 50, 3: 100}.get(int(premium_tier or 0), 10) << 20
