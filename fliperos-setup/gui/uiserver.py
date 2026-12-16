# O servidor das paginas dos temas (gui/fliperos-ui): HTTP e WebSocket so no
# 127.0.0.1, numa porta ao acaso, so para a casca (gui/fliperos-ui-shell).
#
#   /start?token=T          o cookie da sessao e o redirecionamento para o tema
#   /theme/ID/CAMINHO       os arquivos de um tema
#   /sdk/ARQUIVO            o SDK (gui/sdk: fliperos.js e o que ele traz)
#   /fonts/ARQUIVO          as fontes do sistema (gui/fonts)
#   /media/TIPO?id=JOGO     a arte e o video de um jogo (pelo id, nunca um caminho)
#   /sys/logo?name=SISTEMA  o logotipo escrito de um sistema (o do frontend classico)
#   /sys/icon?path=ARQUIVO  um PNG de gui/icons (os programas, os icones do Arcadeflow)
#   /sys/card?title=&key=   o cartao do jogo sem logo (o do frontend classico)
#   /api/NOME              os dados (JSON), pelo backend (api)
#   /ws                     o WebSocket: os eventos e as chamadas da pagina
#
# Sem o cookie da sessao, nada responde (outro programa do gabinete nao
# fala com o backend). A CSP de toda resposta so deixa a pagina falar com
# este endereco; a casca bloqueia o resto de novo (docs/wiki/Themes.md).

import base64
import hashlib
import json
import mimetypes
import os
import re
import secrets
import struct
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
SDK = os.path.join(HERE, "sdk")
FONTS = os.path.join(HERE, "fonts")
# Quanto um pedido da pagina espera o backend se montar (a casca abre antes).
BUILD_WAIT = 300
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
COOKIE = "fliperos_ui"
TYPES = {".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
         ".json": "application/json; charset=utf-8", ".txt": "text/plain; charset=utf-8",
         ".md": "text/plain; charset=utf-8", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
         ".gif": "image/gif", ".webp": "image/webp", ".svg": "image/svg+xml", ".ico": "image/x-icon",
         ".bmp": "image/bmp", ".ttf": "font/ttf", ".otf": "font/otf", ".woff": "font/woff", ".woff2": "font/woff2",
         ".wav": "audio/wav", ".ogg": "audio/ogg", ".mp3": "audio/mpeg", ".opus": "audio/ogg", ".flac": "audio/flac",
         ".webm": "video/webm", ".mp4": "video/mp4", ".mkv": "video/x-matroska", ".mov": "video/quicktime",
         ".avi": "video/x-msvideo", ".flv": "video/x-flv"}
MAX_MESSAGE = 1 << 20


class WebSocket:
    """O lado do servidor do RFC 6455: texto, ping/pong e fechamento."""

    def __init__(self, rfile, wfile):
        self.rfile, self.wfile = rfile, wfile
        self.lock = threading.Lock()
        self.closed = False

    def send(self, opcode, data=b""):
        size = len(data)
        head = bytes([0x80 | opcode])
        if size < 126:
            head += bytes([size])
        elif size < 1 << 16:
            head += bytes([126]) + struct.pack(">H", size)
        else:
            head += bytes([127]) + struct.pack(">Q", size)
        with self.lock:
            if self.closed:
                raise OSError("closed")
            self.wfile.write(head + data)
            self.wfile.flush()

    def send_json(self, obj):
        try:
            self.send(1, json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode())
            return True
        except (OSError, ValueError):
            self.closed = True
            return False

    def read(self, n):
        data = self.rfile.read(n)
        if len(data) < n:
            raise EOFError
        return data

    def receive(self):
        """(opcode, dados) de uma mensagem inteira."""
        message, first = b"", None
        while True:
            b0, b1 = self.read(2)
            opcode, size = b0 & 0x0F, b1 & 0x7F
            if size == 126:
                size = struct.unpack(">H", self.read(2))[0]
            elif size == 127:
                size = struct.unpack(">Q", self.read(8))[0]
            if size > MAX_MESSAGE or len(message) + size > MAX_MESSAGE:
                raise EOFError
            mask = self.read(4) if b1 & 0x80 else b"\0\0\0\0"
            raw = self.read(size)
            # O desmascarar: byte a byte nas mensagens curtas; nas longas, como
            # um inteiro grande so (rapido sem numpy).
            if size < 64:
                data = bytes(c ^ mask[i & 3] for i, c in enumerate(raw))
            else:
                data = (int.from_bytes(raw, "big") ^
                        int.from_bytes((mask * (size // 4 + 1))[:size], "big")).to_bytes(size, "big")
            if opcode >= 8:
                if opcode == 9:
                    self.send(10, data)
                elif opcode == 8:
                    return 8, data
                continue
            if first is None:
                first = opcode
            message += data
            if b0 & 0x80:
                return first, message

    def close(self):
        try:
            self.send(8, b"")
        except OSError:
            pass
        self.closed = True


def safe_join(root, rel):
    """O arquivo rel dentro de root (sem sair dele por .. ou link); None se nao."""
    rel = rel.replace("\\", "/")
    parts = [p for p in rel.split("/") if p not in ("", ".")]
    if not parts or ".." in parts or any(p.startswith(".") for p in parts):
        return None
    root = os.path.realpath(root)
    full = os.path.realpath(os.path.join(root, *parts))
    if not full.startswith(root + os.sep) or not os.path.isfile(full):
        return None
    return full


class Server:
    """O servidor. api: o backend, com os metodos
      theme_path(id) -> pasta do tema (ou None)
      start_page() -> "/theme/ID/PAGINA"
      media(kind, game_id) -> caminho do arquivo (ou None)
      get(nome, query) -> objeto JSON (ou None: 404)
      connected(ws) / message(ws, obj) / disconnected(ws)."""

    def __init__(self, api):
        self.api = api
        self.token = secrets.token_urlsafe(24)
        server = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            server_version = "FliperOS-UI"
            sys_version = ""

            def log_message(self, fmt, *args):
                pass

            def handle(self):
                # A casca que fecha corta as conexoes no meio: nada a contar.
                try:
                    super().handle()
                except (ConnectionResetError, BrokenPipeError, TimeoutError):
                    pass

            def do_GET(self):
                server.handle(self)

            def do_HEAD(self):
                server.handle(self, head=True)

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.origin = "http://127.0.0.1:%d" % self.port
        threading.Thread(target=self.httpd.serve_forever, daemon=True, name="uiserver").start()

    def start_url(self):
        return "%s/start?token=%s" % (self.origin, self.token)

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    # ── Os cabecalhos ──
    def csp(self):
        return ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: blob:; media-src 'self' data: blob:; font-src 'self' data:; "
                "connect-src 'self' ws://127.0.0.1:%d; frame-src 'self'; worker-src 'self' blob:; "
                "object-src 'none'; base-uri 'self'; form-action 'none'" % self.port)

    def head(self, h, code, ctype=None, size=None, cache="no-cache", extra=()):
        h.send_response(code)
        if ctype:
            h.send_header("Content-Type", ctype)
        if size is not None:
            h.send_header("Content-Length", str(size))
        h.send_header("Cache-Control", cache)
        h.send_header("Content-Security-Policy", self.csp())
        h.send_header("X-Content-Type-Options", "nosniff")
        h.send_header("Referrer-Policy", "no-referrer")
        for k, v in extra:
            h.send_header(k, v)
        h.end_headers()

    def reply(self, h, code, body=b"", ctype="text/plain; charset=utf-8", head=False, extra=()):
        if isinstance(body, str):
            body = body.encode()
        self.head(h, code, ctype, len(body), extra=extra)
        if not head:
            h.wfile.write(body)

    def json(self, h, obj, head=False):
        self.reply(h, 200, json.dumps(obj, ensure_ascii=False, separators=(",", ":")),
                   "application/json; charset=utf-8", head)

    def authorized(self, h):
        for part in h.headers.get("Cookie", "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == COOKIE and secrets.compare_digest(v, self.token):
                return True
        return False

    # ── As rotas ──
    def handle(self, h, head=False):
        # A casca abre antes do backend se montar (a ampulheta dela): a pagina
        # espera aqui ate ele ficar pronto.
        built = getattr(self.api, "built", None)
        if built is not None and not built.is_set():
            built.wait(BUILD_WAIT)
        url = urlparse(h.path)
        path, query = url.path, parse_qs(url.query)
        try:
            if path == "/start":
                given = (query.get("token") or [""])[0]
                if not secrets.compare_digest(given, self.token):
                    return self.reply(h, 403, "forbidden", head=head)
                cookie = "%s=%s; HttpOnly; SameSite=Strict; Path=/" % (COOKIE, self.token)
                return self.reply(h, 302, "", head=head, extra=(("Set-Cookie", cookie),
                                                               ("Location", self.api.start_page())))
            if path == "/favicon.ico":
                # O navegador pede sozinho; sem icone, sem erro no log.
                return self.reply(h, 204, "", head=head)
            if not self.authorized(h):
                return self.reply(h, 403, "forbidden", head=head)
            if path == "/ws":
                return self.websocket(h)
            if path.startswith("/theme/"):
                tid, _, rel = path[len("/theme/"):].partition("/")
                folder = self.api.theme_path(tid)
                full = safe_join(folder, unquote(rel)) if folder else None
                return self.file(h, full, head, cache="no-cache")
            if path.startswith("/sdk/"):
                return self.file(h, safe_join(SDK, unquote(path[5:])), head, cache="no-cache")
            if path.startswith("/fonts/"):
                return self.file(h, safe_join(FONTS, unquote(path[7:])), head, cache="max-age=86400")
            if path.startswith("/media/"):
                kind = path[len("/media/"):]
                gid = (query.get("id") or [""])[0]
                return self.file(h, self.api.media(kind, gid), head, cache="no-cache")
            if path.startswith("/sys/") and hasattr(self.api, "sys_file"):
                # Os desenhos do FliperOS (o logotipo de um sistema, os icones).
                found = self.api.sys_file(path[len("/sys/"):], {k: v[0] for k, v in query.items()})
                return self.file(h, found, head, cache="max-age=3600")
            if path.startswith("/api/"):
                obj = self.api.get(path[5:], {k: v[0] for k, v in query.items()})
                if obj is None:
                    return self.reply(h, 404, "not found", head=head)
                return self.json(h, obj, head)
            if path == "/" or path == "":
                return self.reply(h, 302, "", head=head, extra=(("Location", self.api.start_page()),))
            return self.reply(h, 404, "not found", head=head)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def file(self, h, full, head=False, cache="no-cache"):
        """Um arquivo, com ETag (304) e Range (o <video> pula pelo arquivo)."""
        if not full:
            return self.reply(h, 404, "not found", head=head)
        try:
            st = os.stat(full)
        except OSError:
            return self.reply(h, 404, "not found", head=head)
        ext = os.path.splitext(full)[1].lower()
        ctype = TYPES.get(ext) or mimetypes.guess_type(full)[0] or "application/octet-stream"
        size = st.st_size
        etag = '"%x-%x"' % (int(st.st_mtime * 1000), size)
        if h.headers.get("If-None-Match") == etag:
            return self.head(h, 304, cache=cache, extra=(("ETag", etag),))
        start, end = 0, size - 1
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", (h.headers.get("Range") or "").strip())
        partial = bool(m and (m.group(1) or m.group(2))) and size > 0
        if partial:
            first, last = m.groups()
            if first:
                start = int(first)
                end = min(int(last), size - 1) if last else size - 1
            else:
                start = max(0, size - int(last))
            if start > end or start >= size:
                return self.head(h, 416, size=0, extra=(("Content-Range", "bytes */%d" % size),))
        extra = [("ETag", etag), ("Accept-Ranges", "bytes")]
        if partial:
            extra.append(("Content-Range", "bytes %d-%d/%d" % (start, end, size)))
        self.head(h, 206 if partial else 200, ctype, max(0, end - start + 1), cache=cache, extra=extra)
        if head or size == 0:
            return None
        try:
            with open(full, "rb") as f:
                f.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = f.read(min(left, 1 << 18))
                    if not chunk:
                        break
                    h.wfile.write(chunk)
                    left -= len(chunk)
        except OSError:
            h.close_connection = True
        return None

    def websocket(self, h):
        key = h.headers.get("Sec-WebSocket-Key", "")
        if h.headers.get("Upgrade", "").lower() != "websocket" or not key:
            return self.reply(h, 400, "websocket only")
        if h.headers.get("Origin", "") != self.origin:
            return self.reply(h, 403, "wrong origin")
        accept = base64.b64encode(hashlib.sha1((key + WS_GUID).encode()).digest()).decode()
        h.send_response(101)
        h.send_header("Upgrade", "websocket")
        h.send_header("Connection", "Upgrade")
        h.send_header("Sec-WebSocket-Accept", accept)
        h.end_headers()
        h.wfile.flush()
        h.close_connection = True
        ws = WebSocket(h.rfile, h.wfile)
        self.api.connected(ws)
        try:
            while True:
                opcode, data = ws.receive()
                if opcode == 8:
                    break
                if opcode != 1:
                    continue
                try:
                    obj = json.loads(data.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    continue
                if isinstance(obj, dict):
                    self.api.message(ws, obj)
        except (EOFError, OSError, ValueError):
            pass
        finally:
            ws.closed = True
            self.api.disconnected(ws)
