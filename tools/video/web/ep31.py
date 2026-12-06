# EP31: a area Live do painel, no celular (render.sh webtab 31 IP). Roda
# dentro do web_rec.py. So assiste: o Watch com o tubo ao vivo e as tres
# paginas do OBS; nao troca a qualidade, nao liga nada e nao gera endereco
# novo. A chave das paginas do OBS nao aparece no video (vira pontos), e o
# localhost do tunel aparece como fliperos.local, o endereco de verdade.
# O texto sai de docs/wiki/Web-panel-Live.md.

MASK = r"""
(() => {
  const fix = (s) => s.replace(/localhost:8081/g, 'fliperos.local').replace(/([?&]key=)[\w-]+/g, '$1••••••••');
  const walk = (root) => {
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) { const v = fix(n.nodeValue); if (v !== n.nodeValue) n.nodeValue = v; }
    root.querySelectorAll && root.querySelectorAll('input, textarea').forEach((e) => { const v = fix(e.value); if (v !== e.value) e.value = v; });
  };
  walk(document.body);
  new MutationObserver(() => walk(document.body)).observe(document.body, {subtree: true, childList: true, characterData: true});
  return true;
})()
"""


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


time.sleep(1.0)
typing("document.getElementById('user')", "fliperos", 0.09)
typing("document.getElementById('password')", "fliperos", 0.09)
time.sleep(0.5)
tap("document.querySelector('#login-form button')")
time.sleep(2.5)
js(MASK)

# Watch: o tubo ao vivo, com som.
area("live")
mark("live")
time.sleep(2.5)
tap("document.getElementById('live-start')")
mark("start-stream")
time.sleep(12.0)
print("playing", js("(() => { const v = document.getElementById('live'); return v.readyState + ' ' + v.videoWidth + 'x' + v.videoHeight; })()"), flush=True)
down(420, 3.0)
mark("card")
down(420, 3.5)
js("window.scrollTo({top: 0, behavior: 'smooth'})")
time.sleep(3.0)

# OBS: as tres paginas.
subtab("live/obs")
mark("obs")
time.sleep(3.5)
down(450, 3.0)
tap("document.querySelector('button[data-obs=\"marquee\"]')")
mark("marquee")
time.sleep(1.0)
down(300, 3.5)
js("window.scrollTo({top: 0, behavior: 'smooth'})")
time.sleep(1.0)
tap("document.querySelector('button[data-obs=\"pad\"]')")
mark("pad")
time.sleep(1.0)
down(300, 4.0)
area("frontend")
mark("back")
time.sleep(2.0)
