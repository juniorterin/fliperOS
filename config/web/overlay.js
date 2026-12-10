// O marquee para o OBS (overlay.html): pede o estado do marquee a cada
// segundo (/api/overlay/state, com a chave do endereco) e desenha a arte do
// jogo ou do sistema, o nome quando nao ha arte, o texto de abertura (os
// recordes, "Now Playing") rolando uma vez, as conquistas e o placar versus.
"use strict";

const params = new URLSearchParams(location.search);
const key = params.get("key") || "";
const showText = params.get("text") !== "0";
if (params.get("led") === "1") document.documentElement.classList.add("led");

const $ = (id) => document.getElementById(id);
let lastTime = null, lastArt = null, popTimer = null;

function setText(el, text) {
  el.textContent = text || "";
}

// O nome de um lado do placar: o que nao cabe roda em circulo, como no ZeDMD
// (duas copias seguidas), em vez de quebrar em linhas. So quando muda.
function sideName(box, text) {
  text = text || "";
  if (box.dataset.name === text) return;
  box.dataset.name = text;
  box.classList.remove("run");
  box.textContent = text;
  requestAnimationFrame(() => {
    if (!box.clientWidth || box.scrollWidth <= box.clientWidth) return;
    const span = document.createElement("span");
    for (let n = 0; n < 2; n++) {
      const part = document.createElement("i");
      part.textContent = text;
      span.append(part);
    }
    box.replaceChildren(span);
    box.classList.add("run");
    box.style.setProperty("--time", Math.max(4, text.length * 0.5) + "s");
  });
}

function ticker(text) {
  const box = $("ticker"), span = $("ticker-text");
  if (!showText || !text) { box.hidden = true; return; }
  // Rola uma vez, mais devagar quanto mais comprido.
  span.style.animation = "none";
  setText(span, text);
  span.style.setProperty("--time", Math.max(8, Math.min(40, text.length * 0.35)) + "s");
  box.hidden = false;
  void span.offsetWidth;
  span.style.animation = "";
  span.onanimationend = () => { box.hidden = true; };
}

function popup(text) {
  if (!showText || !text) return;
  setText($("pop-text"), text);
  $("pop").hidden = false;
  clearTimeout(popTimer);
  popTimer = setTimeout(() => { $("pop").hidden = true; }, 8000);
}

function showArt(url) {
  const art = $("art");
  if (url === lastArt) return;
  lastArt = url;
  if (!url) { art.hidden = true; art.removeAttribute("src"); return; }
  const next = new Image();
  next.onload = () => {
    if (lastArt !== url) return;
    // A arte feita para o DMD (128x32) fica em pixels; o resto, suave.
    art.classList.toggle("pixel", next.naturalWidth <= 256 && next.naturalHeight <= 64);
    art.src = url;
    art.hidden = false;
    render.title();
  };
  next.onerror = () => { if (lastArt === url) { art.hidden = true; render.title(); } };
  next.src = url;
}

// A troca de sistema do frontend do FliperOS: o logotipo escrito do sistema
// (o do Arcadeflow, desenhado no gabinete pelo fliperos-syslogo) entra
// deslizando pelo lado para onde a lista andou, com o de antes saindo, e pisca
// duas vezes; fica ate o proximo evento. fresh: o evento acabou de chegar (ao
// abrir a pagina, o logotipo aparece parado).
let logoKey = "";
function showLogo(s, fresh) {
  const wrap = $("syslogo"), on = !!s;
  wrap.hidden = !on;
  if (!on) { logoKey = ""; return; }
  const k = s.logo + "|" + s.time;
  if (k === logoKey) return;
  logoKey = k;
  const [gone, now] = wrap.querySelectorAll("img");
  const url = (n) => "/api/overlay/logo?key=" + encodeURIComponent(key) + "&name=" + encodeURIComponent(n);
  now.src = url(s.logo);
  gone.hidden = !(fresh && s.old);
  if (!gone.hidden) gone.src = url(s.old);
  wrap.style.setProperty("--side", s.step === "-1" ? "-1" : "1");
  wrap.classList.remove("go");
  void wrap.offsetWidth;
  if (fresh) wrap.classList.add("go");
}

// As animacoes do marquee (GIFs 128x32), recomecando a cada evento: o marquee
// parado (o evento attract: o frontend sem apertos por 30 s, ou o protetor de
// tela do ES-DE e do Attract-Mode Plus) toca a do logo; o menu do FliperOS (o
// evento menu), a do item sob o cursor.
function animation(s) {
  if (s.event === "attract") return "/api/overlay/idle?key=" + encodeURIComponent(key) + "&";
  if (s.event === "menu" && /^[a-z]+$/.test(s.item || "")) return "/marquee-menu-" + s.item + ".gif?";
  if (s.event === "mm" && /^[a-z]+$/.test(s.scene || "")) return "/api/overlay/mm?key=" + encodeURIComponent(key) + "&";
  return "";
}
let idleKey = "";
function showIdle(s) {
  const img = $("idle"), src = s ? animation(s) : "";
  img.hidden = !src;
  if (!src) { idleKey = ""; render.title(); return; }
  const k = src + "|" + s.time;
  if (k === idleKey) return;
  idleKey = k;
  img.onerror = () => { img.hidden = true; render.title(); };
  img.src = src + "t=" + encodeURIComponent(String(s.time));
  render.title();
}

// O nome que nao cabe numa linha roda sem parar, como um letreiro de LED.
function runTitle(title) {
  const text = title.dataset.text || "";
  title.classList.remove("run");
  title.textContent = text;
  if (title.hidden || title.scrollWidth <= title.clientWidth + 1) return;
  // Entra pela direita (a folga de 92vw) e sai pela esquerda; o atraso negativo
  // comeca com o nome ja no lugar, a partir da esquerda.
  const textW = title.scrollWidth, room = window.innerWidth * 0.92, time = Math.max(6, text.length * 0.45);
  const span = document.createElement("span");
  span.textContent = text;
  title.replaceChildren(span);
  title.style.setProperty("--time", time + "s");
  title.style.setProperty("--delay", (-time * room / (room + textW)).toFixed(2) + "s");
  title.classList.add("run");
}

const render = {
  state: {},
  title() {
    // O nome do jogo (ou do sistema) so quando nao ha arte.
    const s = render.state, title = $("title");
    const versus = s.event === "versus" || s.event === "win";
    title.hidden = versus || !$("syslogo").hidden || !$("idle").hidden || !$("art").hidden || !showText || !(s.title || s.system);
    const text = s.title || (s.system || "").toUpperCase();
    // Mede de novo so quando o nome (ou se ele aparece) muda: a rolagem nao recomeca a cada segundo.
    const key = text + "|" + title.hidden;
    if (title.dataset.key !== key) {
      title.dataset.key = key;
      title.dataset.text = text;
      title.textContent = text;
      title.classList.remove("run");
      document.fonts.ready.then(() => requestAnimationFrame(() => runTitle(title)));
    }
    title.classList.toggle("system", s.event === "system");
  },
};

function apply(data) {
  const s = data.state || {};
  render.state = s;
  const versus = s.event === "versus";
  const win = s.event === "win";
  $("versus").hidden = !versus;
  $("versus").dataset.left = s.left_player === "2" ? "2" : "1";
  $("win").hidden = !win;
  if (win) {
    const who = s.name || "P" + (s.player || "1");
    setText($("win-name"), who);
    $("win-name").style.setProperty("--len", String(Math.max(4, who.length)));
    $("win").dataset.player = s.player === "2" ? "2" : "1";
  }
  if (versus) {
    sideName($("vs-left"), s.left || "P1");
    sideName($("vs-right"), s.right || "P2");
    setText($("vs-wins-left"), s.wins_left && s.wins_left !== "-" ? s.wins_left : "0");
    setText($("vs-wins-right"), s.wins_right && s.wins_right !== "-" ? s.wins_right : "0");
    setText($("vs-score-left"), s.score_left && s.score_left !== "-" ? s.score_left : "");
    setText($("vs-score-right"), s.score_right && s.score_right !== "-" ? s.score_right : "");
  }
  const system = data.enabled && s.event === "system" && !!s.logo;
  showLogo(system ? s : null, lastTime !== null && s.time !== lastTime);
  const idle = data.enabled && (s.event === "attract" || s.event === "menu" || s.event === "mm");
  showIdle(idle ? s : null);
  showArt(versus || win || system || idle || !data.enabled ? null : data.art || null);
  render.title();
  if (s.time !== lastTime) {
    const first = lastTime === null;
    lastTime = s.time;
    // Na primeira leitura nada rola: o texto ja era velho quando a pagina abriu.
    if (!first && s.event === "achievement") popup(s.text);
    else if (!first && s.event === "game") ticker(s.text);
  }
}

async function poll() {
  try {
    const res = await fetch("/api/overlay/state?key=" + encodeURIComponent(key), { cache: "no-store" });
    if (res.status === 403) {
      $("error").hidden = false;
      setText($("error"), "FliperOS: wrong overlay address (copy it again from the web panel).");
    } else if (res.ok) {
      $("error").hidden = true;
      apply(await res.json());
    }
  } catch (e) {
    // O gabinete desligado: fica o que estava.
  }
  setTimeout(poll, 1000);
}

poll();
