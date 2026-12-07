# EP32: a area Frontend do painel, a fundo (TUBE=1 render.sh webtab 32 IP).
# Roda dentro do web_rec.py (tap, typing, js, mark... sao dele). Mexe no
# gabinete so no que pode voltar: abre um jogo (Jogar FT, que se apaga quando
# o jogo fecha), muda o som (mudo e de volta), marca um favorito e o desmarca,
# e mostra o "Abrir ao ligar" sem confirmar. O texto sai de
# docs/wiki/Web-panel-Frontend.md.

GAME = "sf2ce"


def down(px, wait):
    js("window.scrollBy({top: %d, behavior: 'smooth'})" % px)
    time.sleep(wait)


def press(selector_js):
    """Um toque de verdade (eventos de ponteiro): a regua A-Z so ouve pointerdown."""
    r = js("(() => { const e = %s; if (!e) return null; e.scrollIntoView({block: 'nearest'});"
           " const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()" % selector_js)
    if not r:
        print("press: not found", selector_js, flush=True)
        return
    tap(selector_js, click=False)
    for kind in ("mousePressed", "mouseReleased"):
        call("Input.dispatchMouseEvent", type=kind, x=r[0], y=r[1], button="left", clickCount=1)
    time.sleep(0.3)


def sheet_down(px, wait):
    js("document.getElementById('sheet').scrollBy({top: %d, behavior: 'smooth'})" % px)
    time.sleep(wait)


def sheet_to(selector_js, wait):
    js("(() => { const s = document.getElementById('sheet'), e = %s; if (e) s.scrollTo({top: e.offsetTop - 90,"
       " behavior: 'smooth'}); })()" % selector_js)
    time.sleep(wait)


def not_now():
    if js("document.getElementById('ask').open"):
        tap("document.getElementById('ask-no')")
        time.sleep(0.8)


def search(text):
    tap("document.getElementById('game-search')", click=False)
    typing("document.getElementById('game-search')", text, 0.11)
    js("document.getElementById('game-search').dispatchEvent(new Event('input'))")


def open_game():
    tap("[...document.querySelectorAll('#games .game')].find(c => c.textContent.includes('%s')) "
        "|| document.querySelector('#games .game')" % GAME)
    time.sleep(1.0)


# Entrar: o usuario fliperos e a senha de fabrica (docs/wiki/Web-panel.md).
time.sleep(1.0)
typing("document.getElementById('user')", "fliperos", 0.09)
typing("document.getElementById('password')", "fliperos", 0.09)
time.sleep(0.5)
tap("document.querySelector('#login-form button')")
# O desenho do gabinete: marquee, a tela (captura a cada 10 s), o painel, o FPS.
mark("cabinet")
time.sleep(5.0)
time.sleep(3.0)
# O que esta na tela agora (o frontend, atras).
mark("now")
time.sleep(3.0)

# A previa do marquee de LED: liga (fica no navegador), o ZeDMD.
scroll_to("document.getElementById('h-mq')", -70)
mark("marquee")
time.sleep(1.5)
js("(() => { const s = document.getElementById('mq-device'); s.value = 'zedmd'; s.dispatchEvent(new Event('change')); })()")
time.sleep(1.0)
not_now()
if not js("document.getElementById('mq-on').checked"):
    tap("document.getElementById('mq-on')")
# Sem o programa do ZeDMD no gabinete, oferece instalar: Agora nao (a previa
# funciona sem ele).
time.sleep(2.0)
mark("mqon")
time.sleep(2.0)
not_now()
time.sleep(4.0)
down(260, 3.0)

# Sistemas, favoritos e mais jogados; o sistema do MAME.
scroll_to("document.getElementById('systems')", -110)
mark("systems")
time.sleep(2.5)
tap("[...document.querySelectorAll('#systems .sys')].find(c => /^(groovy ?mame|mame)/i.test(c.querySelector('b').textContent))")
time.sleep(2.5)

# Os jogos: filtro, clones, lista, a regua A-Z.
scroll_to("document.getElementById('games-head')", -60)
mark("games")
time.sleep(2.5)
tap("[...document.querySelectorAll('#game-chips .chip')].find(c => /fight/i.test(c.textContent))")
mark("filter")
time.sleep(3.0)
tap("document.querySelector('#game-chips .chip')")
time.sleep(1.5)
tap("document.getElementById('clones-toggle')")
mark("clones")
time.sleep(3.0)
tap("document.getElementById('clones-toggle')")
time.sleep(1.2)
tap("document.getElementById('view-list')")
mark("list")
time.sleep(3.0)
tap("document.getElementById('view-grid')")
time.sleep(1.0)
press("document.querySelector('#letters button[data-letter=\"S\"]')")
mark("letters")
time.sleep(3.0)

# A ficha: o que a lista sabe e o que a Arcade Database sabe.
scroll_to("document.getElementById('games-head')", -60)
time.sleep(1.0)
search(GAME)
time.sleep(2.0)
open_game()
mark("sheet")
time.sleep(3.5)
sheet_to("document.querySelector('#sheet .fact-grid')", 3.5)
mark("facts")
sheet_to("document.querySelector('#sheet .gallery')", 3.5)
sheet_to("document.querySelector('#sheet .about')", 3.5)
mark("about")
sheet_down(400, 3.0)
# A versao: o original e os clones da pasta; "· FT" nos que tem placar.
sheet_to("document.querySelector('#sheet .clone-pick')", 2.0)
mark("version")
tap("document.querySelector('#sheet .clone-pick select')", click=False)
# A lista aberta (o select do celular nao abre num navegador sem tela).
js("(() => { const s = document.querySelector('#sheet .clone-pick select'); s.size = Math.min(s.options.length, 6); s.style.height = 'auto'; })()")
time.sleep(3.5)
other = js("(() => { const s = document.querySelector('#sheet .clone-pick select');"
           " const o = [...s.options].find(o => o.value !== '%s'); return o ? o.value : null; })()" % GAME)
print("other version", other, flush=True)


def pick_version(name):
    js("(() => { const s = document.querySelector('#sheet .clone-pick select'); s.value = '%s';"
       " s.dispatchEvent(new Event('change')); })()" % name)


if other:
    pick_version(other)
    mark("other")
    time.sleep(4.0)
    # Sem placar o PLAY FT fica apagado: tocado, explica e oferece a versao que tem.
    if js("document.querySelector('#sheet .ft-btn').classList.contains('off')"):
        tap("document.querySelector('#sheet .ft-btn')")
        time.sleep(1.0)
        mark("ftnone")
        time.sleep(4.0)
        tap("document.getElementById('ask-yes')")
        time.sleep(3.0)
    sheet_to("document.querySelector('#sheet .clone-pick')", 1.0)
    pick_version(GAME)
    time.sleep(2.5)

# Favorito (e o trilho Favoritos la em cima); desmarca no fim.
was_fav = js("document.querySelector('#sheet .fav-btn').getAttribute('aria-pressed') === 'true'")
sheet_to("document.querySelector('#sheet .cta')", 1.0)
mark("favourite")
if not was_fav:
    tap("document.querySelector('#sheet .fav-btn')")
time.sleep(2.5)

# Abrir ao ligar: so a pergunta, Cancelar.
sheet_to("document.querySelector('#sheet .fact-action')", 1.5)
tap("document.querySelector('#sheet .fact-action')")
mark("boot")
time.sleep(3.0)
tap("document.getElementById('ask-no')")
time.sleep(1.0)

# Jogar FT: primeiro a 2, com dois nomes, so nesta partida.
sheet_to("document.querySelector('#sheet .cta')", 1.0)
tap("document.querySelector('#sheet .ft-btn')")
mark("playft")
time.sleep(1.2)
js("(() => { const s = document.getElementById('ft-n'); s.value = '2'; s.dispatchEvent(new Event('change')); })()")
time.sleep(0.8)
typing("document.getElementById('ft-p1')", "ANA", 0.15)
typing("document.getElementById('ft-p2')", "LEO", 0.15)
time.sleep(1.0)
tap("document.getElementById('ft-go')")
mark("launch")
# O jogo abre no tubo; o painel volta ao desenho do gabinete.
time.sleep(14.0)
mark("playing")
time.sleep(4.0)
time.sleep(3.0)
mark("nowgame")
time.sleep(3.0)
scroll_to("document.getElementById('h-mq')", -70)
mark("score")
time.sleep(5.0)
down(260, 2.0)
tap("document.getElementById('vol-mute')")
mark("mute")
time.sleep(3.5)
tap("document.getElementById('vol-mute')")
time.sleep(2.5)

# Fechar o jogo pelo painel: o frontend volta.
scroll_to("document.getElementById('close-game')", -300)
time.sleep(1.0)
tap("document.getElementById('close-game')")
time.sleep(1.2)
tap("document.getElementById('ask-yes')")
mark("close")
time.sleep(9.0)

# O favorito de volta como estava.
scroll_to("document.getElementById('systems')", -110)
mark("rails")
time.sleep(3.0)
if not was_fav:
    scroll_to("document.getElementById('games-head')", -60)
    open_game()
    time.sleep(1.5)
    tap("document.querySelector('#sheet .fav-btn')")
    time.sleep(1.5)
    tap("document.querySelector('#sheet .sheet-close')")
    time.sleep(1.0)
js("window.scrollTo({top: 0, behavior: 'smooth'})")
mark("back")
time.sleep(3.0)
print("fav restored", js("!document.querySelector('#rail-fav .game, #rail-fav button') || 'check'"), flush=True)
