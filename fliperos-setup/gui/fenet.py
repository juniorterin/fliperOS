"""A checagem online do frontend, como a do Matchmaker ao abrir: antes do que
precisa da internet (o SONAR ligando) ou depois do que falhou por falta dela
(o emulador, o core, o Wine, a chave de um jogo), o aviso com TRY AGAIN e
BACK, em vez de so uma linha que some ou de uma espera sem fim.

Check() confere numa thread (o feonline.check: a internet e, com server, o
servidor do Matchmaker), com prazo: passou de TIMEOUT s sem resposta, e
"timeout". O frontend classico desenha o aviso (feview.draw_netcheck) e o
tema em HTML o mesmo, pelo estado (state()).

Nada aqui depende do pygame."""

import threading
import time

TIMEOUT = 12.0          # s: a conferencia inteira (internet 3+3 s, servidor 5 s, e a folga)

# (titulo, linhas, dica) de cada resultado; {what} e o que precisava da rede.
# (Linhas de ate 26 letras: o aviso tem 240 pixels, a fonte 8.)
TEXT = {
    "internet": ("NO INTERNET", ["{what}", "NEEDS THE INTERNET."], ["CHECK THE CABLE", "OR THE WI-FI."]),
    "server": ("SERVER OFFLINE", ["THE INTERNET IS FINE,", "BUT THE MATCHMAKER", "SERVER DOES NOT ANSWER."],
               ["TRY AGAIN IN A WHILE."]),
    "timeout": ("NO ANSWER", ["THE CONNECTION TOOK", "TOO LONG TO ANSWER."], ["THE NETWORK MAY BE", "SLOW OR DOWN."]),
    "lost": ("CONNECTION LOST", ["{what} LOST", "ITS CONNECTION."], ["CHECK THE CABLE", "OR THE WI-FI."]),
}
CHOICES = ("TRY AGAIN", "BACK")


def text(kind, what):
    title, lines, hint = TEXT.get(kind, TEXT["internet"])
    what = (what or "THIS").upper()
    return title, [ln.format(what=what) for ln in lines], hint


class Check:
    """Uma conferencia em andamento: result() e None ate ela acabar; depois
    "ok", "internet", "server" ou "timeout" (passou do prazo)."""

    def __init__(self, server=False, check=None, clock=time.monotonic, timeout=TIMEOUT, wait=False):
        self.clock = clock
        self.deadline = clock() + timeout
        self.done = None
        if check is None:
            import feonline
            check = feonline.check if server else (lambda: "ok" if feonline.internet_up() else "internet")
        self.check = check
        if wait:
            self.run()
        else:
            threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        try:
            out = self.check()
        except Exception:
            out = "internet"
        if self.done is None:
            self.done = out if out in ("ok", "internet", "server") else "internet"

    def result(self):
        if self.done is None and self.clock() >= self.deadline:
            self.done = "timeout"           # (a thread que ainda espera fica para tras)
        return self.done


def network_error(error):
    """A falha de um download (o @fail do comando) foi a falta de rede?"""
    error = (error or "").lower()
    return any(w in error for w in ("network", "urlopen", "urlerror", "timed out", "no internet",
                                    "could not resolve", "connection"))


class Prompt:
    """O aviso: conferindo (a ampulheta) ou falhou (TRY AGAIN / BACK).
    on_ok(): a rede voltou (o que era pedido segue); on_back(): a pessoa
    desistiu. retry(): o que tentar de novo; sem ele, uma nova conferencia
    (e, ok, on_ok). kind ja dado: o aviso abre direto no falhou."""

    def __init__(self, what, on_ok=None, on_back=None, server=False, kind=None, retry=None, check=None,
                 clock=time.monotonic):
        self.what, self.on_ok, self.on_back = what, on_ok, on_back
        self.server, self.retry, self.make = server, retry, check
        self.clock = clock
        self.sel = 0
        self.kind = kind
        self.check = None if kind else self.start()

    def start(self):
        if self.make is not None:
            return self.make()
        return Check(self.server, clock=self.clock)

    def tick(self):
        """"ok" (fechar e seguir), "fail" (acabou de falhar: o som do aviso) ou None."""
        if self.check is None:
            return None
        r = self.check.result()
        if r is None:
            return None
        self.check = None
        if r == "ok":
            return "ok"
        self.kind, self.sel = r, 0
        return "fail"

    def act(self, a):
        """Uma tecla: "retry" (o retry() dado: fechar e chamar), "back", ou None."""
        if self.check is not None:
            return "back" if a == "b2" else None         # conferindo: B volta
        if a in ("left", "right", "up", "down"):
            self.sel ^= 1
        elif a == "b2" or (a == "b1" and self.sel == 1):
            return "back"
        elif a == "b1":
            if self.retry is not None:
                return "retry"
            self.kind, self.check = None, self.start()
        return None

    def state(self):
        if self.check is not None:
            return {"what": self.what, "checking": True}
        title, lines, hint = text(self.kind, self.what)
        return {"what": self.what, "checking": False, "kind": self.kind, "title": title, "lines": lines,
                "hint": hint, "sel": self.sel, "choices": list(CHOICES)}
