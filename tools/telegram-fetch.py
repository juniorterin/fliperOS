#!/usr/bin/env python3
"""Baixa um pacote do grupo do Telegram (t.me/fliperos15khz) para quem cuida do
FliperOS testar no gabinete: o workflow Telegram fetch package.

    python3 tools/telegram-fetch.py --payload-env PAYLOAD --pubkey-env PUBKEY --out PASTA

PAYLOAD e o pedido do pacote (chat_id, message_id, file_id, file_name,
file_size; o "request" da ficha check:SHA256 no KV do Worker, que o admin
mostra) ou so o numero da mensagem. O arquivo vem pelo MTProto, do mesmo
jeito que a conferencia do tools/telegram-customgame.py (download_whole): a
Bot API so entrega ate 20 MB.

O repositorio e publico, e um artifact dele qualquer um com conta no GitHub
baixa. Os jogos tem dono: o pacote nunca sai aberto. PUBKEY e a chave publica
RSA (PEM, ou o PEM em base64) de quem pediu: o pacote vai cifrado com uma
chave AES-256 aleatoria (openssl enc), e a chave AES vai cifrada com a RSA
(openssl pkeyutl, OAEP). Em PASTA ficam NOME.enc, NOME.key.enc e NOME.sha256.
Quem tem a chave privada abre:

    openssl pkeyutl -decrypt -inkey priv.pem -pkeyopt rsa_padding_mode:oaep -in NOME.key.enc -out key
    openssl enc -d -aes-256-cbc -pbkdf2 -pass file:key -in NOME.enc -out NOME
"""
import argparse
import base64
import importlib.util
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from importlib.machinery import SourceFileLoader
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_bot():
    loader = SourceFileLoader('telegram_customgame', str(ROOT / 'tools' / 'telegram-customgame.py'))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def parse_payload(text):
    """O pedido: o JSON do pacote, ou so o numero (ou o link t.me/.../NUMERO) da mensagem."""
    text = (text or '').strip()
    if re.fullmatch(r'(?:https?://t\.me/[^\s]+/)?\d+', text):
        return {'message_id': int(text.rsplit('/', 1)[-1]), 'chat_username': 'fliperos15khz'}
    payload = json.loads(text)
    if isinstance(payload, str):
        payload = json.loads(payload)
    if not int(payload.get('message_id') or 0):
        raise ValueError('the request has no message_id')
    return payload


def public_key(text):
    """O PEM da chave publica (o texto, ou ele em base64)."""
    text = (text or '').strip()
    if 'BEGIN' not in text:
        text = base64.b64decode(text).decode('ascii')
    if 'PUBLIC KEY' not in text or 'PRIVATE' in text:
        raise ValueError('PUBKEY is not a public key')
    return text


def safe_name(name, message_id):
    name = os.path.basename(str(name or ''))
    return name if re.fullmatch(r'[\w.() +-]{1,200}', name) else 'message-%d.bin' % message_id


def encrypt(path, pem, out_dir, name):
    """NOME.enc (AES-256, chave aleatoria) e NOME.key.enc (a chave, cifrada com a RSA)."""
    with tempfile.TemporaryDirectory() as tmp:
        key = Path(tmp) / 'key'
        key.write_text(secrets.token_hex(32), encoding='ascii')
        pub = Path(tmp) / 'pub.pem'
        pub.write_text(pem, encoding='ascii')
        subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-salt', '-pass', 'file:%s' % key,
                        '-in', str(path), '-out', str(out_dir / (name + '.enc'))], check=True)
        subprocess.run(['openssl', 'pkeyutl', '-encrypt', '-pubin', '-inkey', str(pub), '-pkeyopt', 'rsa_padding_mode:oaep',
                        '-in', str(key), '-out', str(out_dir / (name + '.key.enc'))], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--payload-env', required=True)
    parser.add_argument('--pubkey-env', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    env = dict(os.environ)
    try:
        payload = parse_payload(env.get(args.payload_env, ''))
        pem = public_key(env.get(args.pubkey_env, ''))
    except (ValueError, TypeError) as exc:
        print('telegram-fetch: %s' % exc, file=sys.stderr)
        return 2
    bot = load_bot()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    message_id = int(payload['message_id'])
    name = safe_name(payload.get('file_name'), message_id)
    with tempfile.TemporaryDirectory(dir=os.environ.get('RUNNER_TEMP')) as tmp:
        path = Path(tmp) / name
        try:
            # Sem a Bot API (tg=None): o tamanho desconhecido ou acima de 20 MB vai pelo MTProto.
            if int(payload.get('file_size') or 0) <= bot.BOT_DOWNLOAD_MAX:
                payload['file_size'] = 0
            sha, size = bot.download_whole(None, payload, env, str(path))
        except bot.PostError as exc:
            print('telegram-fetch: %s' % exc, file=sys.stderr)
            return 1
        print('downloaded %s: %d bytes, sha256 %s' % (name, size, sha))
        encrypt(path, pem, out_dir, name)
    (out_dir / (name + '.sha256')).write_text('%s  %s\n' % (sha, name), encoding='ascii')
    return 0


if __name__ == '__main__':
    sys.exit(main())
