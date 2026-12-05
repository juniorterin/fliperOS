#!/usr/bin/env python3
"""Publica um episodio da serie no canal do YouTube (YouTube Data API v3).

    publish.py login        entra na conta do canal (uma vez; abre o navegador)
    publish.py NN           envia o episodio NN (.shots/video/ep/NN)

O que vai, nesta ordem (cada passo fica anotado em ep/NN/published.json, e
rodar de novo continua de onde parou, sem enviar nada duas vezes):

  1. o 16:9, com o titulo e a descricao da description.txt, as tags do META
     e o titulo em portugues como traducao (pt-BR);
  2. a thumbnail (o canal precisa estar verificado por telefone);
  3. as legendas .en.srt e .pt-BR.srt;
  4. o Short, com o link do episodio inteiro no comeco da descricao, e as
     legendas dele.

A credencial fica fora do git, em .shots/video/youtube/: client.json (o
cliente OAuth do tipo "Desktop" do projeto no Google Cloud, com a YouTube
Data API v3 ativada) e token.json (gravado pelo login). PRIVACY=private,
unlisted ou public (o padrao). Um projeto que ainda nao passou pela
auditoria do Google tem todo envio travado como privado: ai o video se torna
publico no YouTube Studio.

Cota: 10.000 unidades por dia. Um episodio gasta perto de 4.900 (dois
videos de 1.600, quatro legendas de 400 e a thumbnail), entao cabem dois
por dia. Sem cota, ele para e o mesmo comando continua no dia seguinte.
"""

import glob
import http.server
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

V = os.environ.get("VIDEO_DIR", "/v")
EPISODES = os.environ.get("EPISODES_DIR", "/t/episodes")
AUTH = os.path.join(V, "youtube")
CLIENT = os.path.join(AUTH, "client.json")
TOKEN = os.path.join(AUTH, "token.json")
SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"
PORT = int(os.environ.get("LOGIN_PORT", "8765"))
API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"
CHUNK = 8 * 1024 * 1024
CATEGORY = "20"  # Gaming


def log(*a):
    print(*a, flush=True)


# ── Login (OAuth de aplicativo instalado, com o retorno no 127.0.0.1) ──

def client():
    if not os.path.exists(CLIENT):
        sys.exit("Falta %s: o cliente OAuth (Desktop) baixado do Google Cloud." % CLIENT)
    data = json.load(open(CLIENT))
    return data.get("installed") or data.get("web")


def post_form(url, fields):
    req = urllib.request.Request(url, urllib.parse.urlencode(fields).encode(), method="POST")
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def login():
    c = client()
    state = secrets.token_urlsafe(16)
    redirect = "http://127.0.0.1:%d/" % PORT
    url = c["auth_uri"] + "?" + urllib.parse.urlencode({
        "client_id": c["client_id"], "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent", "state": state})
    got = {}

    class Back(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("state", [""])[0] == state and "code" in q:
                got["code"] = q["code"][0]
                text = "FliperOS: login ok. Pode fechar esta aba."
            else:
                text = "FliperOS: login falhou (%s)." % q.get("error", ["?"])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(text.encode())

        def log_message(self, *a):
            pass

    log("Abra no navegador, na conta do canal:\n\n" + url + "\n")
    srv = http.server.HTTPServer(("0.0.0.0", PORT), Back)
    while "code" not in got:
        srv.handle_request()
    tok = post_form(c["token_uri"], {"code": got["code"], "client_id": c["client_id"],
                                     "client_secret": c["client_secret"], "redirect_uri": redirect,
                                     "grant_type": "authorization_code"})
    if "refresh_token" not in tok:
        sys.exit("O Google nao mandou o refresh_token: %s" % tok)
    os.makedirs(AUTH, exist_ok=True)
    json.dump({"refresh_token": tok["refresh_token"]}, open(TOKEN, "w"))
    os.chmod(TOKEN, 0o600)
    log("Token gravado em", TOKEN)
    me = call("GET", API + "/channels?part=snippet&mine=true")
    for ch in me.get("items", []):
        log("Canal:", ch["snippet"]["title"], ch.get("id"))


_access = {}


def access():
    if _access.get("until", 0) > time.time() + 60:
        return _access["token"]
    if not os.path.exists(TOKEN):
        sys.exit("Sem login: rode primeiro  render.sh youtube-login")
    c = client()
    tok = post_form(c["token_uri"], {"refresh_token": json.load(open(TOKEN))["refresh_token"],
                                     "client_id": c["client_id"], "client_secret": c["client_secret"],
                                     "grant_type": "refresh_token"})
    _access.update(token=tok["access_token"], until=time.time() + tok.get("expires_in", 3600))
    return _access["token"]


# ── Chamadas ──

def call(method, url, body=None, ctype="application/json", headers=None, raw=False):
    data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
    for attempt in range(5):
        h = {"Authorization": "Bearer " + access()}
        if data is not None:
            h["Content-Type"] = ctype
        h.update(headers or {})
        req = urllib.request.Request(url, data, h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return r if raw else json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors="replace")
            if e.code in (500, 502, 503, 504) and attempt < 4:
                time.sleep(2 ** attempt * 3)
                continue
            if "quotaExceeded" in text:
                sys.exit("Acabou a cota do dia da API do YouTube: rode o mesmo comando amanha.")
            sys.exit("%s %s: HTTP %d\n%s" % (method, url.split("?")[0], e.code, text))
        except (urllib.error.URLError, TimeoutError):
            if attempt == 4:
                raise
            time.sleep(2 ** attempt * 3)


def upload_video(path, meta):
    size = os.path.getsize(path)
    q = "uploadType=resumable&part=snippet,status,localizations&notifySubscribers=true"
    r = call("POST", UPLOAD + "/videos?" + q, meta, "application/json; charset=UTF-8",
             {"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}, raw=True)
    where = r.headers["Location"]
    sent = 0
    with open(path, "rb") as fh:
        while sent < size:
            fh.seek(sent)
            piece = fh.read(CHUNK)
            end = sent + len(piece) - 1
            req = urllib.request.Request(where, piece, {"Authorization": "Bearer " + access(),
                                                        "Content-Range": "bytes %d-%d/%d" % (sent, end, size)},
                                         method="PUT")
            try:
                with urllib.request.urlopen(req, timeout=600) as resp:
                    log("  100%%  %s" % os.path.basename(path))
                    return json.load(resp)["id"]
            except urllib.error.HTTPError as e:
                if e.code != 308:
                    sys.exit("upload: HTTP %d\n%s" % (e.code, e.read().decode(errors="replace")))
                rng = e.headers.get("Range")
                sent = int(rng.split("-")[1]) + 1 if rng else 0
                log("  %3d%%  %s" % (sent * 100 // size, os.path.basename(path)))
    sys.exit("upload: terminou sem o id do video")


def multipart(meta, payload, ctype):
    b = "fliperos" + secrets.token_hex(8)
    body = ("--%s\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n%s\r\n--%s\r\nContent-Type: %s\r\n\r\n"
            % (b, json.dumps(meta), b, ctype)).encode() + payload + ("\r\n--%s--\r\n" % b).encode()
    return body, "multipart/related; boundary=" + b


def caption(video, lang, name, path):
    body, ctype = multipart({"snippet": {"videoId": video, "language": lang, "name": name}},
                            open(path, "rb").read(), "application/x-subrip")
    call("POST", UPLOAD + "/captions?uploadType=multipart&part=snippet", body, ctype)


# ── O episodio ──

def episode_meta(nn):
    files = glob.glob(os.path.join(EPISODES, "%s_*.py" % nn))
    if not files:
        sys.exit("Episodio %s nao existe em %s" % (nn, EPISODES))
    ns = {}
    exec(open(files[0], encoding="utf-8").read(), ns)
    return ns["META"]


def publish(nn):
    nn = "%02d" % int(nn)
    meta = episode_meta(nn)
    d = os.path.join(V, "ep", nn)
    slug = meta["slug"]
    main = os.path.join(d, "%s-%s.mp4" % (nn, slug))
    short = os.path.join(d, "%s-%s-short.mp4" % (nn, slug))
    for f in (main, short, os.path.join(d, "description.txt"), os.path.join(d, "thumb.png")):
        if not os.path.exists(f):
            sys.exit("Falta %s: rode antes  render.sh episode %s" % (f, nn))
    title, _, description = open(os.path.join(d, "description.txt"), encoding="utf-8").read().partition("\n")
    title, description = title.strip()[:100], description.strip()[:4900]
    en, pt = meta["title"]
    title_pt = ("%s | %s · FliperOS #%s" % (pt, en, nn))[:100] if pt != en else title
    privacy = os.environ.get("PRIVACY", "public")
    state_file = os.path.join(d, "published.json")
    state = json.load(open(state_file)) if os.path.exists(state_file) else {}

    def save():
        json.dump(state, open(state_file, "w"), indent=1)

    def video_meta(t, t_pt, desc):
        return {"snippet": {"title": t, "description": desc, "tags": meta.get("tags", []) + ["fliperos"],
                            "categoryId": CATEGORY, "defaultLanguage": "en", "defaultAudioLanguage": "zxx"},
                "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False, "embeddable": True},
                "localizations": {"pt-BR": {"title": t_pt, "description": desc}}}

    if "video" not in state:
        log("Enviando o episodio:", title)
        state["video"] = upload_video(main, video_meta(title, title_pt, description))
        save()
    vid = state["video"]
    log("Episodio: https://youtu.be/" + vid)
    if not state.get("thumb"):
        call("POST", UPLOAD + "/thumbnails/set?videoId=%s&uploadType=media" % vid,
             open(os.path.join(d, "thumb.png"), "rb").read(), "image/png")
        state["thumb"] = True
        save()
        log("  thumbnail ok")
    for kind, video_id, base in (("video", vid, main), ("short", None, short)):
        if kind == "short":
            if "short" not in state:
                link = "Full episode / Episódio completo: https://youtu.be/%s\n\n" % vid
                st, st_pt = (title + " #Shorts")[:100], (title_pt + " #Shorts")[:100]
                log("Enviando o Short")
                state["short"] = upload_video(short, video_meta(st, st_pt, (link + description)[:4900]))
                save()
            video_id = state["short"]
            log("Short: https://youtu.be/" + video_id)
        for lang, name in (("en", "English"), ("pt-BR", "Português")):
            key = "%s_caption_%s" % (kind, lang)
            srt = base[:-4] + ".%s.srt" % lang
            if not state.get(key) and os.path.exists(srt):
                caption(video_id, lang, name, srt)
                state[key] = True
                save()
                log("  legenda %s ok" % lang)
    log("Pronto. Privacidade pedida: %s (projeto sem auditoria: fica privado ate ser liberado no Studio)." % privacy)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    login() if sys.argv[1] == "login" else publish(sys.argv[1])
