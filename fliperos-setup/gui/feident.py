# A identidade online no backup da nuvem: o segredo do gabinete (o
# feonline.KEY_FILE, de onde sai o NICK#tag e a ficha no servidor) selado
# com um PIN de 6 algarismos num arquivo ao lado dele, online.fpo, em
# ~/.config/fliperos (a pasta que o backup leva; o online.key em claro fica
# fora dele, config/fliperos-cloud EXCLUDES).
#
# A chave vem do PIN pelo scrypt, que gasta memoria de proposito (N=2**17,
# r=8: 128 MiB por tentativa), e o segredo vai num AES-256-GCM com ela. Sem
# o PIN o arquivo nao serve; com ele, um gabinete reinstalado volta a ser o
# mesmo jogador (o servidor reconhece o segredo e devolve o nome, a tag e a
# ficha assinada: a ficha nao precisa ir junto).
#
# Nada aqui depende do pygame: o Matchmaker pede o PIN e chama.

import base64
import hashlib
import json
import os
import secrets

import feonline

PIN_LEN = 6
SCRYPT = {"n": 2 ** 17, "r": 8, "p": 1}
AAD = b"fliperos-online-v1"
VERSION = 1


class WrongPin(Exception):
    """O PIN nao abre o arquivo."""


def fpo_path(key_path=None):
    return os.path.join(os.path.dirname(key_path or feonline.KEY_FILE), "online.fpo")


def pin_ok(pin):
    return isinstance(pin, str) and len(pin) == PIN_LEN and pin.isdigit()


def _b64(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _key(pin, salt, kdf):
    return hashlib.scrypt(pin.encode(), salt=salt, n=kdf["n"], r=kdf["r"], p=kdf["p"],
                          maxmem=kdf["n"] * kdf["r"] * 256, dklen=32)


def available():
    """O AES-GCM esta aqui (python3-cryptography)."""
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: F401
        return True
    except ImportError:
        return False


def seal(secret_hex, pin, kdf=None):
    """O segredo (64 hex) selado com o PIN: um dict para gravar em JSON."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    if not pin_ok(pin):
        raise ValueError("the PIN is %d digits" % PIN_LEN)
    kdf = dict(kdf or SCRYPT)
    salt, nonce = secrets.token_bytes(16), secrets.token_bytes(12)
    sealed = AESGCM(_key(pin, salt, kdf)).encrypt(nonce, bytes.fromhex(secret_hex), AAD)
    return {"v": VERSION, "kdf": dict(kdf, name="scrypt", salt=_b64(salt)), "nonce": _b64(nonce),
            "secret": _b64(sealed)}


def unseal(data, pin):
    """O segredo (64 hex) do arquivo; WrongPin se o PIN nao abre; ValueError se o arquivo nao e este."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    try:
        kdf = data["kdf"]
        if data.get("v") != VERSION or kdf.get("name") != "scrypt":
            raise ValueError("not a FliperOS online file")
        params = {k: int(kdf[k]) for k in ("n", "r", "p")}
        key = _key(pin, _unb64(kdf["salt"]), params)
        nonce, sealed = _unb64(data["nonce"]), _unb64(data["secret"])
    except (KeyError, TypeError, AttributeError) as e:
        raise ValueError("not a FliperOS online file") from e
    try:
        secret = AESGCM(key).decrypt(nonce, sealed, AAD)
    except InvalidTag:
        raise WrongPin() from None
    if len(secret) != 32:
        raise ValueError("not a FliperOS online file")
    return secret.hex()


def _write(path, text, mode=0o600):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(fd, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def save(secret_hex, pin, key_path=None, kdf=None):
    """Grava o online.fpo deste segredo com o PIN (o backup o leva)."""
    _write(fpo_path(key_path), json.dumps(seal(secret_hex, pin, kdf)) + "\n")


def load(key_path=None):
    """O online.fpo (dict), ou None."""
    try:
        with open(fpo_path(key_path), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def has_pin(key_path=None):
    return load(key_path) is not None


def pending_restore(key_path=None):
    """Um gabinete sem o segredo e com o online.fpo (veio do backup): o PIN o traz de volta."""
    return not os.path.exists(key_path or feonline.KEY_FILE) and load(key_path) is not None


def restore(pin, key_path=None):
    """O segredo do online.fpo com o PIN, gravado no lugar (0600). WrongPin, ValueError."""
    data = load(key_path)
    if data is None:
        raise ValueError("no online file")
    secret = unseal(data, pin)
    _write(key_path or feonline.KEY_FILE, secret + "\n")
    return secret
