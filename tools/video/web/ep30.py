# EP30: o painel web, so no tablet (render.sh webtab 30 IP). Roda dentro do
# web_rec.py (as funcoes tap, typing, js, mark... sao dele). So olha: nao
# abre jogo nem muda ajuste no gabinete. O texto sai de docs/wiki/Web-panel*.md.


def area(name):
    tap("[...document.querySelectorAll('a[data-area=\"%s\"]')].find(a => a.offsetParent)" % name)
    time.sleep(0.4)
    js("window.scrollTo({top: 0, behavior: 'smooth'})")


def subtab(path):
    tap("document.querySelector('#subtabs a[href=\"#%s\"]')" % path)
    time.sleep(0.3)
    js("window.scrollTo({top: 0, behavior: 'smooth'})")


def down(px, wait):
    js("window.scrollBy({top: %d, behavior: 'smooth'})" % px)
    time.sleep(wait)


# Entrar: o usuario fliperos e a senha de fabrica (docs/wiki/Web-panel.md).
time.sleep(1.0)
typing("document.getElementById('user')", "fliperos", 0.09)
typing("document.getElementById('password')", "fliperos", 0.09)
time.sleep(0.5)
tap("document.querySelector('#login-form button')")
mark("frontend")
time.sleep(4.0)

# Os sistemas e os jogos: o Model 3, a busca, a ficha de um jogo.
scroll_to("document.getElementById('systems')", -120)
mark("systems")
time.sleep(2.5)
tap("[...document.querySelectorAll('#systems .sys')].find(c => /model 3/i.test(c.textContent))")
time.sleep(3.0)
scroll_to("document.getElementById('games-head')", -70)
mark("games")
time.sleep(1.5)
tap("document.getElementById('game-search')", click=False)
typing("document.getElementById('game-search')", "daytona", 0.12)
js("document.getElementById('game-search').dispatchEvent(new Event('input'))")
time.sleep(2.0)
mark("sheet")
tap("document.querySelector('#games .game')")
time.sleep(4.0)
print("sheet open", js("!document.getElementById('sheet-back').hidden"), flush=True)
for _ in range(2):
    js("document.getElementById('sheet').scrollBy({top: 420, behavior: 'smooth'})")
    time.sleep(2.4)
tap("document.querySelector('#sheet .sheet-close')")
time.sleep(1.0)
typing("document.getElementById('game-search')", "", 0)
js("document.getElementById('game-search').dispatchEvent(new Event('input'))")

# A biblioteca: o resumo, o filtro de ROMs, os arquivos.
area("library")
mark("library")
time.sleep(3.0)
down(520, 2.5)
subtab("library/romfilter")
mark("romfilter")
time.sleep(3.5)
down(600, 2.5)
subtab("library/files")
mark("files")
time.sleep(3.5)

# O sistema: o Setup inteiro no navegador e o estado da maquina.
area("system")
mark("setup")
time.sleep(4.0)
subtab("system/status")
mark("status")
time.sleep(3.5)
down(520, 2.8)
down(620, 2.8)
area("frontend")
mark("back")
time.sleep(2.5)
