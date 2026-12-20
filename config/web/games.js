// Frontend, a vitrine: as pastas com jogos (as mesmas dos frontends), as
// trilhas de favoritos e mais jogados, a busca com os filtros do Setup, a
// grade (ou lista) com a arte de ~/media e a folha de cada jogo.
//  - A grade carrega de 60 em 60 ao rolar; a regua de letras pula para a
//    letra; o contador diz quantos de quantos estao a vista.
//  - A folha: o video ou a snap, Jogar (fecha o que esta no tubo e abre o
//    jogo; quando ele fecha, volta o que estava), Favorito, os controles em
//    icones, as imagens, o painel de botoes e a historia (Arcade Database nos
//    arcades, libretro-thumbnails nos consoles; o navegador guarda 30 dias).
"use strict";

const INFO_KEY = "fliperos-info:";
const INFO_DAYS = 30;
let systemsList = [], gameSystem = null, allGames = [], gameFilters = [], foundGames = [];
let gameChip = "", gameView = "grid", searchTimer = null, showClones = false;
let gameCrit = GameFilter.clean({}), gameIndex = null, critOpen = false;
try {
  gameView = localStorage.getItem("fliperos-view") === "list" ? "list" : "grid";
  showClones = localStorage.getItem("fliperos-clones") === "1";
} catch (e) { /* sem armazenamento */ }

// ── As pastas ────────────────────────────────────────────────────
async function loadSystems() {
  const res = await api("/api/systems");
  const data = await res.json();
  systemsList = (data.systems || []).filter((s) => s.games > 0);
  let keep = gameSystem && gameSystem.key;
  try { keep = keep || localStorage.getItem("fliperos-system") || ""; } catch (e) { /* sem armazenamento */ }
  // Sem escolha guardada, a pasta com mais jogos.
  gameSystem = systemsList.find((s) => s.key === keep) || systemsList.slice().sort((a, b) => b.games - a.games)[0] || null;
  $("systems-count").textContent = t("systems_n").replace("%n", systemsList.length);
  renderSystems();
  await loadGames();
}

function systemIcon(s, cls) {
  return s.icon ? el("img", { src: "/gui/icons/" + s.icon + ".png", alt: "", class: cls || "" })
    : el("span", { class: "mono " + (cls || "") }, s.name.slice(0, 1).toUpperCase());
}

function renderSystems() {
  const box = $("systems");
  box.replaceChildren(...systemsList.map((s, i) => {
    const mosaic = el("div", { class: "mosaic" + (s.covers.length ? "" : " empty") });
    const covers = s.covers.length ? s.covers : [];
    for (let j = 0; j < 4; j++) {
      const name = covers[j % Math.max(1, covers.length)];
      mosaic.append(name ? fadeIn(el("img", { src: mediaUrl(s.key, name, "snap"), alt: "", class: "fade" }))
        : el("i", { style: "--h:" + nameHue(s.name + j) }));
    }
    const card = el("button", { type: "button", class: "sys" + (gameSystem && s.key === gameSystem.key ? " on" : ""),
      "aria-pressed": String(gameSystem && s.key === gameSystem.key) },
    mosaic, el("span", { class: "info" }, systemIcon(s), el("span", {}, el("b", {}, s.name),
      el("small", {}, gamesCount(s.games)))));
    card.style.animationDelay = i * 0.05 + "s";
    card.addEventListener("click", () => {
      gameSystem = s;
      try { localStorage.setItem("fliperos-system", s.key); } catch (e) { /* sem armazenamento */ }
      box.querySelectorAll(".sys").forEach((c) => { c.classList.toggle("on", c === card); c.setAttribute("aria-pressed", String(c === card)); });
      loadGames().catch(() => {});
      $("games-head").scrollIntoView({ behavior: "smooth", block: "start" });
    });
    return card;
  }));
}

async function loadGames() {
  if (!gameSystem) { allGames = []; gameFilters = []; renderChips(); renderGames(); return; }
  const asked = gameSystem;
  const res = await api("/api/games?system=" + encodeURIComponent(asked.key));
  const data = await res.json();
  // Trocou de sistema enquanto esta lista vinha: a do sistema anterior (o
  // HBMAME, 8 mil jogos, chega depois da do Model 3) nao entra no lugar.
  if (gameSystem !== asked) return;
  allGames = data.games || [];
  gameFilters = data.filters || [];
  loadCrit();
  $("games-system").textContent = gameSystem.name;
  $("games-icon").replaceChildren(systemIcon(gameSystem, "head-icon"));
  $("games-count").textContent = gamesCount(allGames.length);
  renderChips();
  renderGames();
}

const gamesCount = (n) => (n === 1 ? t("count_one") : t("count").replace("%n", num(n)));

// ── Os filtros (os do Setup, como o Attract-Mode os aplica) ──────
// As regras na ordem; uma regra que falha tira o jogo, uma excecao que bate o
// poe de volta. Com uma regex (um caractere especial no valor), equals e a
// palavra inteira; sem, a comparacao ignora maiusculas.
function compareValues(a, b) {
  const x = a == null ? "" : String(a), y = b == null ? "" : String(b);
  const nx = Number(x), ny = Number(y);
  if (x !== "" && y !== "" && !isNaN(nx) && !isNaN(ny)) return nx - ny;
  return x.localeCompare(y, undefined, { sensitivity: "base" });
}

// A conta e a do frontend (gui/sdk/gamefilter.js): as regras, a busca, os
// criterios do Filtros e os jogos parecidos.
const applyFilter = GameFilter.applyFilter;

const FAV_FILTER = { name: "__fav", rules: [{ field: "Favourite", op: "equals", what: "1" }] };
// Os jogados por ultimo, do mais novo (PlayedLast: a data do NOME.stat, como o
// grupo RECENT do frontend).
const RECENT_FILTER = { name: "__recent", rules: [{ field: "PlayedLast", op: "greater_than", what: "0" }],
  sort_by: "PlayedLast", reverse: true, limit: 25 };
const PLAYED = /^Played(Time|Count)$/;

function filterOptions() {
  // Os do Setup (sem eles, todos os jogos), os favoritos, se nenhum filtro os
  // tem, e os recentes, logo depois dos mais jogados (ou dos favoritos).
  const rows = gameFilters.map((f) => ({ value: f.name, label: f.name, filter: f }));
  if (!rows.length) rows.push({ value: "__all", label: t("filter_all"), filter: null });
  if (!gameFilters.some((f) => (f.rules || []).some((r) => r.field === "Favourite"))) {
    rows.splice(1, 0, { value: "__fav", label: t("favourites"), filter: FAV_FILTER });
  }
  let at = rows.findIndex((r) => r.filter && PLAYED.test(r.filter.sort_by || ""));
  if (at < 0) at = rows.findIndex((r) => r.filter && (r.filter.rules || []).some((x) => x.field === "Favourite"));
  rows.splice(at < 0 ? 1 : at + 1, 0, { value: "__recent", label: t("recent"), filter: RECENT_FILTER });
  return rows;
}

// O icone de cada filtro, pelo que ele faz (o nome e o que a pessoa deu):
// todos, favoritos, mais jogados, recentes, ou o genero da regra Category.
const GENRE_ICON = [[/breakout|block/, "g-breakout"], [/driv|rac/, "g-driving"], [/fight|beat/, "g-fighting"],
  [/maze/, "g-maze"], [/platform/, "g-platform"], [/puzzle/, "g-puzzle"], [/shoot|gun/, "g-shooting"],
  [/sport|ball/, "g-sports"]];

function filterIcon(f) {
  if (!f) return "g-grid";
  const rules = f.rules || [];
  if (f === RECENT_FILTER) return "g-recent";
  if (rules.some((r) => r.field === "Favourite")) return "g-star";
  if (PLAYED.test(f.sort_by || "")) return "g-top";
  if (!rules.length) return "g-grid";
  const text = (rules.map((r) => r.what || "").join(" ") + " " + (f.name || "")).toLowerCase();
  const hit = GENRE_ICON.find(([re]) => re.test(text));
  return hit ? hit[1] : "g-filter";
}

function renderChips() {
  const rows = filterOptions();
  try { gameChip = gameChip || localStorage.getItem("fliperos-filter") || ""; } catch (e) { /* sem armazenamento */ }
  if (!rows.some((r) => r.value === gameChip)) gameChip = rows[0].value;
  $("game-chips").replaceChildren(...rows.map((r) => {
    const chip = el("button", { type: "button", class: "chip" + (r.value === gameChip ? " on" : ""),
      "aria-pressed": String(r.value === gameChip) }, icon(filterIcon(r.filter), filterIcon(r.filter) === "g-star" ? "yellow" : ""), r.label);
    chip.addEventListener("click", () => {
      gameChip = r.value;
      try { localStorage.setItem("fliperos-filter", gameChip); } catch (e) { /* sem armazenamento */ }
      renderChips();
      renderGames();
    });
    return chip;
  }));
  chipsPending = !chipsShowOn();
  chipsEdges();
}

// chipsEdges: que ponta da fila de filtros ainda tem filtros escondidos. So essa
// esmaece (no fim da rolagem nada fica coberto) e mostra a seta, que rola (como
// as abas, app.js tabsEdges).
function chipsEdges() {
  const box = $("game-chips"), max = box.scrollWidth - box.clientWidth;
  const left = box.scrollLeft > 4, right = box.scrollLeft < max - 4;
  $("game-chips-wrap").dataset.more = left && right ? "both" : left ? "left" : right ? "right" : "";
}
// chipsShowOn: traz o filtro escolhido para dentro da fila (de modo que nunca fique
// escondido nem sob o esmaecer). Falso enquanto a barra esta escondida e sem largura.
let chipsPending = false;
function chipsShowOn() {
  const box = $("game-chips"), on = box.querySelector(".chip.on");
  if (!on || !box.clientWidth) return false;
  const edge = 64;
  if (on.offsetLeft < box.scrollLeft + edge) box.scrollLeft = Math.max(0, on.offsetLeft - edge);
  else if (on.offsetLeft + on.offsetWidth > box.scrollLeft + box.clientWidth - edge) box.scrollLeft = on.offsetLeft + on.offsetWidth - box.clientWidth + edge;
  return true;
}
$("game-chips").addEventListener("scroll", chipsEdges, { passive: true });
$("chips-left").addEventListener("click", () => $("game-chips").scrollBy({ left: -Math.round($("game-chips").clientWidth * 0.7), behavior: "smooth" }));
$("chips-right").addEventListener("click", () => $("game-chips").scrollBy({ left: Math.round($("game-chips").clientWidth * 0.7), behavior: "smooth" }));
// A largura da fila muda com a janela e quando a barra aparece (sem jogos ela fica escondida).
if (typeof ResizeObserver === "function") {
  new ResizeObserver(() => { if (chipsPending && chipsShowOn()) chipsPending = false; chipsEdges(); }).observe($("game-chips"));
} else {
  window.addEventListener("resize", chipsEdges);
}

function currentFilter() {
  const row = filterOptions().find((r) => r.value === gameChip);
  return row ? row.filter : null;
}

// ── Filtros: um criterio por campo, todos valendo juntos, e os parecidos ──
// O menu do botao 5 do frontend, com a mesma conta (gamefilter.js). Cada
// sistema guarda o seu neste navegador.
const CRIT_STORE = "fliperos-crit:";
function loadCrit() {
  gameCrit = GameFilter.clean({});
  try { gameCrit = GameFilter.clean(JSON.parse(localStorage.getItem(CRIT_STORE + gameSystem.key) || "{}")); } catch (e) { /* sem armazenamento */ }
}

function saveCrit() {
  const kept = { crit: gameCrit.crit, similar: gameCrit.similar };
  try {
    if (GameFilter.active(GameFilter.clean(kept))) localStorage.setItem(CRIT_STORE + gameSystem.key, JSON.stringify(kept));
    else localStorage.removeItem(CRIT_STORE + gameSystem.key);
  } catch (e) { /* sem armazenamento */ }
  renderGames(true);
}

function critValue(criterion, value) {
  if (criterion === "status") return t("lamp_" + value) === "lamp_" + value ? value : t("lamp_" + value);
  if (criterion === "rating") return t(value === "5" ? "crit_stars_5" : "crit_stars").replace("%s", value);
  if (criterion === "rotation") return t(value === "Vertical" ? "orient_v" : "orient_h");
  if (criterion === "clones" || criterion === "played") return t({ clones: "crit_only_clones", played: "crit_was_played" }[value] || "crit_" + value);
  return value;
}

function renderCrit() {
  const on = Object.keys(gameCrit.crit), seed = gameIndex.seed(gameCrit.similar);
  const button = $("crit-toggle"), total = on.length + (seed ? 1 : 0);
  button.classList.toggle("on", critOpen || total > 0);
  button.setAttribute("aria-expanded", String(critOpen));
  $("crit-n").textContent = total || "";
  // As etiquetas do que esta em uso: um toque tira.
  const label = (text, drop) => {
    const chip = el("button", { type: "button", class: "chip crit-chip", "aria-label": t("crit_remove").replace("%s", text) }, text, icon("g-close"));
    chip.addEventListener("click", () => { drop(); saveCrit(); });
    return chip;
  };
  const labels = on.map((c) => label(t("crit_" + c) + ": " + critValue(c, gameCrit.crit[c]), () => { delete gameCrit.crit[c]; }));
  if (seed) labels.unshift(label(t("similar_to").replace("%s", GameFilter.short_title(seed)), () => { gameCrit.similar = null; }));
  if (labels.length > 1) {
    const clear = el("button", { type: "button", class: "link" }, t("crit_clear"));
    clear.addEventListener("click", () => { gameCrit = GameFilter.clean({}); saveCrit(); });
    labels.push(clear);
  }
  $("crit-labels").replaceChildren(...labels);
  $("crit-labels").hidden = !labels.length;
  const box = $("crit");
  box.hidden = !critOpen || !allGames.length;
  if (box.hidden) return;
  const focus = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.crit : "";
  box.replaceChildren(...gameIndex.rows(gameCrit).map((c) => {
    const select = el("select", { "data-crit": c }, el("option", { value: "" }, t("crit_any")),
      ...gameIndex.values(gameCrit, c).map(([v, n]) => el("option", { value: v }, (c === "genre" && v.includes(" / ") ? "\u00a0\u00a0\u00a0" + v.split(" / ").slice(1).join(" / ") : critValue(c, v)) + " (" + num(n) + ")")));
    select.value = gameCrit.crit[c] || "";
    select.classList.toggle("on", !!select.value);
    select.addEventListener("change", () => { gameIndex.set_value(gameCrit, c, select.value || null); saveCrit(); });
    return el("label", {}, el("span", {}, t("crit_" + c)), select);
  }));
  if (focus) { const same = box.querySelector('[data-crit="' + focus + '"]'); if (same) same.focus(); }
}

$("crit-toggle").addEventListener("click", () => { critOpen = !critOpen; renderCrit(); });

// Parecidos (na ficha do jogo): a grade com os mais parecidos, o mais parecido
// antes. Um clone escondido vale pelo original.
function showSimilar(g) {
  gameChip = filterOptions()[0].value;
  $("game-search").value = "";
  gameCrit = GameFilter.clean({});
  gameIndex = gamesIndex();
  const seed = gameIndex.games.includes(g) ? g : gameIndex.games.find((x) => x.Name === g.CloneOf) || g;
  gameCrit.similar = gameIndex.gameId(seed);
  closeSheet();
  renderChips();
  saveCrit();
  $("games-head").scrollIntoView({ behavior: "smooth", block: "start" });
}

// ── A grade ──────────────────────────────────────────────────────
const gameTitle = (g) => g.Title || g.Name;

// Os jogos do filtro de cima (gameChip) prontos para a busca e os criterios.
function gamesIndex() {
  let list = applyFilter(allGames, currentFilter());
  // Sem os clones: so some um clone cujo jogo original esta na lista (sem o
  // original ele e o unico a jogar); favoritos e mais jogados ficam sempre.
  if (!showClones) {
    const names = new Set(allGames.map((g) => g.Name));
    list = list.filter((g) => !g.CloneOf || !names.has(g.CloneOf) || g.Favourite || g.PlayedCount);
  }
  const system = { key: gameSystem ? gameSystem.key : "", name: "", kind: "arcade" };
  return new GameFilter.Index(list, [], null, () => system);
}

// same: so a busca ou um criterio mudou (a lista de base e a mesma).
function renderGames(same = false) {
  if (!same || !gameIndex) gameIndex = gamesIndex();
  gameCrit.q = $("game-search").value;
  const found = gameIndex.apply(gameCrit);
  foundGames = found;
  renderCrit();
  const grid = $("games");
  grid.classList.toggle("list", gameView === "list");
  grid.replaceChildren();
  gridItems.clear();
  gridFresh = true;
  $("view-grid").classList.toggle("on", gameView === "grid");
  $("view-list").classList.toggle("on", gameView === "list");
  $("games-empty").hidden = !!allGames.length;
  $("games-toolbar").hidden = !allGames.length;
  $("games-shown").textContent = found.length ? gamesCount(found.length) : "";
  if (allGames.length && !found.length) grid.append(el("p", { class: "no-match" }, t("no_match")));
  gridMeasure();
  gridDraw();
  renderLetters();
}

// A grade virtual: so existem na pagina os cartoes perto da tela (umas
// dezenas), cada um na posicao da sua linha; a altura da grade e a de todas
// as linhas. Com milhares de jogos a rolagem fica leve ate o fim.
let gridCols = 1, gridRowH = 1, gridCardW = 0, gridGap = 18, gridFrame = 0, gridFresh = false;
const gridItems = new Map();
const phone = () => window.innerWidth <= 760;

function gridMeasure() {
  const box = $("games"), w = box.clientWidth;
  if (gameView === "list") {
    gridGap = 8;
    gridCols = 1;
    gridCardW = w;
    gridRowH = 74 + gridGap;
  } else {
    gridGap = phone() ? 12 : 18;
    const min = phone() ? 150 : 190;
    gridCols = Math.max(1, Math.floor((w + gridGap) / (min + gridGap)));
    gridCardW = (w - gridGap * (gridCols - 1)) / gridCols;
    gridRowH = Math.round(gridCardW * 0.75) + (phone() ? 60 : 66) + gridGap;
  }
  const rows = Math.ceil(foundGames.length / gridCols);
  box.style.height = foundGames.length ? Math.max(0, rows * gridRowH - gridGap) + "px" : "";
}

function gridDraw() {
  gridFrame = 0;
  const box = $("games");
  if (!foundGames.length || !box.offsetParent) return;
  const top = box.getBoundingClientRect().top + window.scrollY;
  const rows = Math.ceil(foundGames.length / gridCols);
  // 30 jogos prontos antes e 30 depois da tela, com as imagens ja baixadas:
  // ao rolar, o cartao chega pronto.
  const extra = Math.ceil(30 / gridCols);
  const first = Math.max(0, Math.floor((window.scrollY - top) / gridRowH) - extra);
  const last = Math.min(rows - 1, Math.floor((window.scrollY + window.innerHeight - top) / gridRowH) + extra);
  const want = new Set();
  for (let r = first; r <= last; r++) {
    for (let c = 0; c < gridCols; c++) {
      const i = r * gridCols + c;
      if (i >= foundGames.length) break;
      want.add(i);
      if (gridItems.has(i)) continue;
      const card = gameCard(foundGames[i], i, gridFresh);
      card.style.cssText += ";position:absolute;left:" + c * (gridCardW + gridGap) + "px;top:" + r * gridRowH + "px;width:"
        + gridCardW + "px;height:" + (gridRowH - gridGap) + "px";
      box.append(card);
      gridItems.set(i, card);
    }
  }
  for (const [i, card] of gridItems) {
    if (!want.has(i)) { card.remove(); gridItems.delete(i); }
  }
  gridFresh = false;
}

const gridSoon = () => { if (!gridFrame) gridFrame = requestAnimationFrame(gridDraw); };
window.addEventListener("scroll", gridSoon, { passive: true });
window.addEventListener("resize", () => {
  if (!foundGames.length) return;
  gridItems.forEach((card) => card.remove());
  gridItems.clear();
  gridMeasure();
  gridSoon();
});

function cover(g) {
  // A capa de quem nao tem imagem: as iniciais em pixel sobre uma cor do nome.
  const words = gameTitle(g).replace(/[^\p{L}\p{N} ]/gu, " ").trim().split(/\s+/);
  const initials = (words.length > 1 ? words[0][0] + words[1][0] : (words[0] || "?").slice(0, 2)).toUpperCase();
  const box = el("div", { class: "cover", style: "--h:" + nameHue(gameTitle(g)) }, el("b", {}, initials));
  if (gameSystem) box.append(systemIcon(gameSystem, "cover-icon"));
  return box;
}

function gamePicture(g, kinds) {
  const art = g.art || "";
  const kind = kinds.find((k) => art.includes(k[0]));
  if (!kind) return cover(g);
  const img = el("img", { src: mediaUrl(gameSystem.key, g.Name, kind[1]), alt: "", decoding: "async",
    class: "fade pic-" + kind[1] });
  fadeIn(img);
  img.addEventListener("error", () => img.replaceWith(cover(g)));
  return img;
}

function gameCard(g, i, enter = true) {
  const shot = el("div", { class: "shot" }, gamePicture(g, [["s", "snap"], ["b", "box"], ["m", "marquee"], ["l", "logo"]]));
  if (g.Favourite) shot.append(el("span", { class: "star" }, icon("g-star")));
  const card = el("button", { type: "button", class: enter && i < 24 ? "game enter" : "game" }, shot,
    el("span", { class: "meta" }, el("b", {}, gameTitle(g)), el("span", {}, [g.Year, g.Manufacturer].filter(Boolean).join(" · "))));
  card.style.animationDelay = Math.min(i, 12) * 0.03 + "s";
  card.dataset.letter = letterOf(g);
  card.addEventListener("click", () => openGame(g));
  // No PC: passar o mouse toca o video do jogo depois de um instante.
  if ((g.art || "").includes("v") && matchMedia("(hover: hover)").matches) {
    let timer = null, video = null;
    card.addEventListener("mouseenter", () => {
      timer = setTimeout(() => {
        video = el("video", { muted: "", loop: "", playsinline: "", class: "preview", src: mediaUrl(gameSystem.key, g.Name, "preview") });
        video.muted = true;
        shot.append(video);
        video.play().catch(() => {});
      }, 600);
    });
    card.addEventListener("mouseleave", () => {
      clearTimeout(timer);
      if (video) { video.pause(); video.remove(); video = null; }
    });
  }
  return card;
}

// ── A regua de letras ────────────────────────────────────────────
function letterOf(g) {
  const ch = gameTitle(g).normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/^[^\p{L}\p{N}]+/u, "").slice(0, 1).toUpperCase();
  return /[A-Z]/.test(ch) ? ch : "#";
}

function renderLetters() {
  const box = $("letters");
  const have = new Set(foundGames.map(letterOf));
  box.hidden = foundGames.length < 40;
  box.replaceChildren(...["#", ..."ABCDEFGHIJKLMNOPQRSTUVWXYZ"].map((ch) =>
    el("button", { type: "button", "data-letter": ch, class: have.has(ch) ? "" : "off", tabindex: "-1" }, ch)));
}

function jumpTo(letter) {
  const index = foundGames.findIndex((g) => letterOf(g) === letter);
  if (index < 0) return;
  const top = $("games").getBoundingClientRect().top + window.scrollY;
  window.scrollTo(0, top + Math.floor(index / gridCols) * gridRowH - 140);
  $("letters").querySelectorAll("button").forEach((b) => b.classList.toggle("now", b.dataset.letter === letter));
}

// Um toque pula; arrastar o dedo passa pelas letras.
(() => {
  const box = $("letters");
  let dragging = false;
  const at = (ev) => {
    const target = document.elementFromPoint(ev.clientX, ev.clientY);
    if (target && target.dataset && target.dataset.letter && !target.classList.contains("off")) jumpTo(target.dataset.letter);
  };
  box.addEventListener("pointerdown", (ev) => { dragging = true; box.setPointerCapture(ev.pointerId); at(ev); });
  box.addEventListener("pointermove", (ev) => { if (dragging) at(ev); });
  box.addEventListener("pointerup", () => { dragging = false; });
  box.addEventListener("pointercancel", () => { dragging = false; });
})();

// O botao de voltar ao topo, depois de descer bastante.
window.addEventListener("scroll", () => {
  $("to-top").hidden = !(area === "frontend" && window.scrollY > 1400);
}, { passive: true });
$("to-top").addEventListener("click", () => $("games-head").scrollIntoView({ behavior: "smooth" }));

$("game-search").addEventListener("input", () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => renderGames(true), 150);
});
function clonesButton() {
  $("clones-toggle").classList.toggle("on", showClones);
  $("clones-toggle").setAttribute("aria-pressed", String(showClones));
}
$("clones-toggle").addEventListener("click", () => {
  showClones = !showClones;
  try { localStorage.setItem("fliperos-clones", showClones ? "1" : "0"); } catch (e) { /* sem armazenamento */ }
  clonesButton();
  renderGames();
});
clonesButton();
for (const [id, view] of [["view-grid", "grid"], ["view-list", "list"]]) {
  $(id).addEventListener("click", () => {
    gameView = view;
    try { localStorage.setItem("fliperos-view", view); } catch (e) { /* sem armazenamento */ }
    renderGames();
  });
}

// ── As informacoes da internet (guardadas no navegador 30 dias) ──
async function gameInfo(system, name) {
  const key = INFO_KEY + system + ":" + name;
  try {
    const hit = JSON.parse(localStorage.getItem(key) || "null");
    if (hit && Date.now() - hit.t < INFO_DAYS * 86400000) return hit.d;
  } catch (e) { /* sem armazenamento */ }
  const res = await api("/api/gameinfo?system=" + encodeURIComponent(system) + "&game=" + encodeURIComponent(name));
  if (!res.ok) throw new Error(res.statusText);
  const data = await res.json();
  cacheInfo(key, data);
  return data;
}

function cacheInfo(key, data) {
  const value = JSON.stringify({ t: Date.now(), d: data });
  for (let tries = 0; tries < 2; tries++) {
    try { localStorage.setItem(key, value); return; } catch (e) {
      // Cheio: sai a metade mais antiga das informacoes guardadas.
      try {
        const old = Object.keys(localStorage).filter((k) => k.startsWith(INFO_KEY))
          .map((k) => [k, (JSON.parse(localStorage.getItem(k)) || {}).t || 0]).sort((a, b) => a[1] - b[1]);
        if (!old.length) return;
        old.slice(0, Math.ceil(old.length / 2)).forEach(([k]) => localStorage.removeItem(k));
      } catch (e2) { return; }
    }
  }
}

// ── A folha do jogo ──────────────────────────────────────────────
function fact(glyph, label, value) {
  return el("div", { class: "fact-cell" }, typeof glyph === "string" ? icon(glyph) : glyph, el("small", {}, label), el("b", {}, value));
}

function picture(url, label, cls) {
  const img = fadeIn(el("img", { src: url, alt: label, loading: "lazy", referrerpolicy: "no-referrer" }));
  const fig = el("figure", { class: cls || "" }, el("button", { type: "button", class: "pic" }, img), el("figcaption", {}, label));
  img.addEventListener("error", () => fig.remove());
  fig.firstChild.addEventListener("click", () => viewer(url));
  return fig;
}

// As imagens grandes, por cima de tudo; um toque fecha.
function viewer(url) {
  const box = el("div", { class: "viewer", role: "dialog" }, el("img", { src: url, alt: "" }));
  box.addEventListener("click", () => box.remove());
  document.body.append(box);
}

function openGame(g) {
  const system = gameSystem, art = g.art || "";
  const media = el("div", { class: "sheet-media" });
  const still = art.includes("s") ? mediaUrl(system.key, g.Name, "snap") : art.includes("b") ? mediaUrl(system.key, g.Name, "box") : "";
  if (still) media.append(fadeIn(el("img", { class: "blur", src: still, alt: "" })));
  if (art.includes("v")) {
    const video = el("video", { class: "main-shot", src: mediaUrl(system.key, g.Name, "preview"), muted: "", loop: "", playsinline: "", autoplay: "" });
    video.muted = true;
    media.append(video, el("span", { class: "video-tag" }, icon("g-play"), t("video_tag")));
  } else if (still) media.append(fadeIn(el("img", { class: "main-shot", src: still, alt: "" })));
  else media.append(el("div", { class: "main-shot cover-box" }, cover(g)));
  if (art.includes("l")) media.append(el("img", { class: "logo-over", src: mediaUrl(system.key, g.Name, "logo"), alt: "" }));
  const close = el("button", { type: "button", class: "sheet-close", "aria-label": t("close") }, icon("g-close"));
  close.addEventListener("click", () => closeSheet());
  media.append(el("div", { class: "handle" }), close);

  const play = el("button", { type: "button", class: "play-btn" }, icon("g-coin", "coin"), t("play_big"));
  play.addEventListener("click", () => playGame(g, play));
  const fav = el("button", { type: "button", class: "fav-btn" + (g.Favourite ? " on" : ""), "aria-pressed": String(!!g.Favourite) },
    icon(g.Favourite ? "g-star" : "g-staro"), t(g.Favourite ? "favourited" : "favourite"));
  fav.addEventListener("click", () => toggleFavourite(g, fav));
  // Jogar FT: so num jogo com placar versus (o gabinete diz, /api/versus). Num
  // jogo sem placar o botao fica apagado e, tocado, explica por que (e aponta
  // a versao da familia que tem, se ha uma na pasta).
  const ftBtn = el("button", { type: "button", class: "ft-btn", hidden: "" }, icon("g-player"), t("ft_btn"));
  ftBtn.addEventListener("click", () => (ftBtn.classList.contains("off") ? ftUnsupported(g) : playFt(g, ftBtn)));
  versusSupport(system.key, g.Name).then((ok) => {
    if (ok === null) return;
    ftBtn.hidden = false;
    ftBtn.classList.toggle("off", !ok);
    ftBtn.setAttribute("aria-disabled", String(!ok));
  });
  const alike = el("button", { type: "button", class: "ft-btn" }, icon("g-copy"), t("similar_btn"));
  alike.addEventListener("click", () => showSimilar(g));
  // Este jogo direto ao ligar o gabinete (Setup > Frontend).
  // Uma linha da grade de fatos, na largura toda: o que faz e, embaixo, o que muda.
  const boot = el("button", { type: "button", class: "fact-action" }, icon("px-power"), el("b", {}, t("boot_open")), el("small", {}, t("boot_note")));
  boot.addEventListener("click", async () => {
    if (!(await ask({ title: t("boot_open"), text: t("boot_ask").replace("%s", gameTitle(g)), yes: t("boot_open") }))) return;
    const res = await api("/api/bootgame", { method: "POST", body: JSON.stringify({ system: system.key, game: g.Name }) });
    toast(res.ok ? t("boot_done").replace("%s", gameTitle(g)) : (await res.json().catch(() => ({}))).error || res.statusText, res.ok ? "ok" : "bad");
  });

  const facts = el("div", { class: "fact-grid" });
  const genre = g.Category || "";
  if (genre) facts.append(fact("px-games", t("g_genre"), genre));
  const ctrlCell = el("div", { class: "fact-cell ctrl-cell" }, el("small", {}, t("controls")));
  const ctrl = controlIcons(g, null, true);
  if (ctrl) { ctrlCell.append(ctrl); facts.append(ctrlCell); }
  if (g.Rotation !== undefined) {
    const vertical = /^(90|270)$/.test(String(g.Rotation));
    facts.append(fact(vertical ? "g-screenv" : "g-screenh", t("g_screen"), vertical ? t("orient_v") : t("orient_h")));
  }
  if (g.Status) {
    const status = g.Status.toLowerCase();
    facts.append(fact(el("span", { class: "lamp " + status }), t("g_status"), t("lamp_" + status) !== "lamp_" + status ? t("lamp_" + status) : g.Status));
  }
  // Uma vez so: "uma vez, 3min" (nao "1 vezes").
  if (g.PlayedCount) facts.append(fact("px-latency", t("g_played"),
    t(Number(g.PlayedCount) === 1 ? "g_played_once" : "g_played_n").replace("%n", g.PlayedCount).replace("%t", duration(g.PlayedTime || 0))));
  if (g.CloneOf) facts.append(fact("px-link", t("g_parent"), g.CloneOf));
  facts.append(fact("px-dest", t("g_file"), g.file || g.Name));
  if (g.file) facts.append(boot);

  const gallery = el("div", { class: "gallery" });
  for (const [letter, kind, label] of [["s", "snap", "pic_snap"], ["m", "marquee", "pic_marquee"], ["b", "box", "pic_boxart"], ["l", "logo", "pic_logo"]]) {
    if (art.includes(letter)) gallery.append(picture(mediaUrl(system.key, g.Name, kind), t(label), kind === "marquee" ? "wide" : ""));
  }
  const online = el("div", { class: "loading", role: "status" }, el("span", { class: "spinner" }), el("span", {}, t("g_loading")));
  const about = el("div", { class: "about" });
  const body = el("div", { class: "sheet-body" },
    el("h2", { id: "sheet-title" }, gameTitle(g)),
    el("p", { class: "sheet-meta" }, [g.Year, g.Manufacturer].filter(Boolean).join(" · "), " ", systemIcon(system, "inl"), " ", system.name),
    el("div", { class: "cta" }, play, ftBtn, alike, fav), clonePicker(g), facts,
    el("h3", {}, t("pictures")), gallery, online, about);
  openSheet(() => [media, body]);

  // A descricao salva (~/media/texto) e as informacoes da internet.
  if (art.includes("t")) {
    api(mediaUrl(system.key, g.Name, "texto")).then((r) => (r.ok ? r.text() : "")).then((text) => {
      if (text && !about.querySelector(".desc")) about.prepend(el("h3", {}, t("about")), describe(text));
    }).catch(() => {});
  }
  gameInfo(system.key, g.Name).then((data) => {
    online.remove();
    showOnline(data, gallery, about, ctrlCell, g);
  }).catch(() => online.replaceWith(el("p", { class: "dim" }, t("g_offline"))));
}

// O seletor de clone, embaixo do Jogar: o jogo original e os clones dele que
// estao na pasta (a mesma familia do CloneOf). Escolher um troca a ficha por
// ele (o Jogar, o Jogar FT, que depende do set, a arte e os fatos). Sem
// clones na pasta, nada.
function clonePicker(g) {
  const parent = g.CloneOf && allGames.some((x) => x.Name === g.CloneOf) ? g.CloneOf : g.Name;
  const family = allGames.filter((x) => x.Name === parent || x.CloneOf === parent);
  if (family.length < 2) return "";
  family.sort((a, b) => (a.Name === parent ? -1 : b.Name === parent ? 1 : gameTitle(a).localeCompare(gameTitle(b))));
  const label = (x) => gameTitle(x) + " · " + x.Name + (x.Name === parent ? " · " + t("clone_parent") : "");
  const select = el("select", { "aria-label": t("clone_pick") },
    ...family.map((x) => el("option", { value: x.Name }, label(x))));
  select.value = g.Name;
  // As versoes com placar versus ganham o "· FT" (as primeiras 24 da familia).
  family.slice(0, 24).forEach((x, i) => versusSupport(gameSystem.key, x.Name).then((ok) => {
    if (ok) select.options[i].textContent = label(x) + " · FT";
  }));
  select.addEventListener("change", () => {
    const next = family.find((x) => x.Name === select.value);
    if (next) openGame(next);
  });
  return el("label", { class: "clone-pick" },
    el("span", { class: "clone-head" }, icon("px-link"), el("span", {}, t("clone_pick")),
      el("small", {}, t("clone_count").replace("%n", String(family.length)))), select);
}

// Um texto longo comeca curto, com Ler mais.
function describe(text) {
  const p = el("p", { class: "desc clamp" }, text);
  const more = el("button", { type: "button", class: "link" }, t("read_more"), icon("g-chevd"));
  more.addEventListener("click", () => {
    const open = p.classList.toggle("clamp");
    more.replaceChildren(t(open ? "read_more" : "read_less"), icon(open ? "g-chevd" : "g-top"));
  });
  return el("div", { class: "desc-box" }, p, text.length > 280 ? more : "");
}

function showOnline(data, gallery, about, ctrlCell, g) {
  for (const i of data.images || []) gallery.append(picture(i.url, t("pic_" + i.kind)));
  const info = data.info;
  if (!info) {
    if (data.source === "Arcade Database") about.append(el("p", { class: "dim" }, t("g_not_found")));
    return;
  }
  for (const [k, label] of [["url_image_ingame", "pic_snap"], ["url_image_title", "pic_title"], ["url_image_marquee", "pic_marquee"],
    ["url_image_flyer", "pic_flyer"], ["url_image_cabinet", "pic_cabinet"]]) {
    if (info[k]) gallery.append(picture(info[k], t(label), k === "url_image_marquee" ? "wide" : ""));
  }
  // Os controles com as cores dos botoes do jogo.
  const panel = (data.panel || []).filter(Boolean);
  if (panel.length) {
    const old = ctrlCell.querySelector(".ctrl");
    const colors = (data.panel || []).map((c) => c && c.color);
    const ctrl = controlIcons(Object.assign({}, g, { Buttons: g.Buttons || String(panel.length) }), colors, true);
    if (ctrl) { if (old) old.replaceWith(ctrl); else ctrlCell.append(ctrl); }
  }
  // A descricao e as secoes do arcade-history (tecnica, curiosidades...).
  const text = data.description !== undefined ? data.description : (info.history || "").trim();
  if (text && !about.querySelector(".desc")) about.append(el("h3", {}, t("about")), describe(text));
  for (const [title, body] of data.sections || []) {
    about.append(el("details", { class: "history-part" }, el("summary", {}, title), el("p", {}, body)));
  }
  const links = el("div", { class: "links" });
  if (info.url) links.append(el("a", { class: "link", href: info.url, target: "_blank", rel: "noopener" }, icon("g-ext"), "Arcade Database"));
  if (info.url_video_shortplay) links.append(el("a", { class: "link", href: info.url_video_shortplay, target: "_blank", rel: "noopener" }, icon("g-play"), t("g_video")));
  if (info.youtube_video_id) {
    links.append(el("a", { class: "link", target: "_blank", rel: "noopener",
      href: "https://www.youtube.com/watch?v=" + encodeURIComponent(info.youtube_video_id) }, icon("g-ext"), "YouTube"));
  }
  if (info.history_copyright_short) links.append(el("span", { class: "dim" }, info.history_copyright_short));
  // Salvo no gabinete (~/media/info): nao e buscado de novo.
  if (data.saved) {
    links.append(el("span", { class: "dim" }, t("g_saved").replace("%s", new Date(data.saved * 1000).toLocaleDateString(locale()))));
  }
  about.append(links);
}

// ft: o first to so desta partida ({n, p1, p2}, da janela do Jogar FT, que
// ja e a confirmacao); o gabinete o apaga quando o jogo fechar.
async function playGame(g, button, ft = null) {
  const name = gameTitle(g);
  if (!ft && !(await ask({ title: t("confirm_launch").replace("%s", name), yes: t("play") }))) return;
  button.classList.add("inserting");
  coinDrop();
  const body = { system: gameSystem.key, game: g.Name };
  if (ft) body.ft = ft;
  const res = await api("/api/launch", { method: "POST", body: JSON.stringify(body) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { button.classList.remove("inserting"); toast(data.error || res.statusText, "bad"); return; }
  toast(t("launching").replace("%s", name), "ok");
  setTimeout(() => {
    closeSheet();
    crtFlash("static");
    $("cab").scrollIntoView({ behavior: "smooth", block: "start" });
  }, 500);
}

// versusSupport: o jogo tem placar versus (true/false; null sem resposta do
// gabinete). Guardado por pagina: a familia de clones pergunta uma vez cada.
const versusCache = new Map();
function versusSupport(system, name) {
  const key = system + "/" + name;
  if (!versusCache.has(key)) {
    versusCache.set(key, api("/api/versus?system=" + encodeURIComponent(system) + "&game=" + encodeURIComponent(name))
      .then((r) => r.json()).then((d) => !!d.ft).catch(() => { versusCache.delete(key); return null; }));
  }
  return versusCache.get(key);
}

// O aviso do Jogar FT num jogo sem placar: o FT conta as vitorias lendo a
// memoria do jogo, e este set nao tem de onde. Uma versao da familia que tem
// (o original ou outro clone na pasta) vira um botao que abre a ficha dela.
async function ftUnsupported(g) {
  const parent = g.CloneOf && allGames.some((x) => x.Name === g.CloneOf) ? g.CloneOf : g.Name;
  const family = allGames.filter((x) => x.Name !== g.Name && (x.Name === parent || x.CloneOf === parent));
  const checks = await Promise.all(family.slice(0, 24).map((x) => versusSupport(gameSystem.key, x.Name)));
  const other = family.find((x, i) => checks[i]);
  const text = t("ft_none_text").replace("%s", g.Name) + (other ? " " + t("ft_none_other").replace("%s", gameTitle(other)) : "");
  if (await ask({ title: t("ft_none_title"), text, yes: other ? t("ft_none_open") : t("ok"), no: other ? t("cancel") : "" }) && other) {
    openGame(other);
  }
}

// Jogar FT: a janela com o N (FT1 a FT10) e os nomes dos dois jogadores; o
// ultimo N escolhido fica no navegador.
const FT_STORE = "fliperos-ft-last";
function playFt(g, button) {
  const dlg = $("ft-dlg"), sel = $("ft-n");
  $("ft-title").textContent = t("ft_title").replace("%s", gameTitle(g));
  sel.replaceChildren(...Array.from({ length: 10 }, (_, i) => el("option", { value: String(i + 1) }, "FT" + (i + 1))));
  let last = "3";
  try { last = localStorage.getItem(FT_STORE) || "3"; } catch (e) { /* sem armazenamento */ }
  sel.value = /^([1-9]|10)$/.test(last) ? last : "3";
  $("ft-p1").value = "";
  $("ft-p2").value = "";
  $("ft-error").hidden = true;
  const valid = (s) => /^[A-Za-z0-9 ._-]{0,12}$/.test(s);
  // O Jogar so fecha a janela com os nomes certos.
  $("ft-go").onclick = (ev) => {
    if (!valid($("ft-p1").value.trim()) || !valid($("ft-p2").value.trim())) {
      ev.preventDefault();
      $("ft-error").textContent = t("ft_bad");
      $("ft-error").hidden = false;
    }
  };
  dlg.onclose = () => {
    if (dlg.returnValue !== "yes") return;
    try { localStorage.setItem(FT_STORE, sel.value); } catch (e) { /* sem armazenamento */ }
    playGame(g, button, { n: sel.value, p1: $("ft-p1").value.trim(), p2: $("ft-p2").value.trim() });
  };
  dlg.returnValue = "";
  dlg.showModal();
  $("ft-p1").focus();
}

async function toggleFavourite(g, button) {
  const res = await api("/api/favourite", { method: "POST",
    body: JSON.stringify({ system: gameSystem.key, game: g.Name, on: !g.Favourite }) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { toast(data.error || res.statusText, "bad"); return; }
  if (data.favourite) g.Favourite = "1"; else delete g.Favourite;
  button.classList.toggle("on", !!g.Favourite);
  button.setAttribute("aria-pressed", String(!!g.Favourite));
  button.replaceChildren(icon(g.Favourite ? "g-star" : "g-staro"), t(g.Favourite ? "favourited" : "favourite"));
  if (g.Favourite) { button.classList.remove("burst"); void button.offsetWidth; button.classList.add("burst"); }
  // No filtro dos favoritos o jogo entra ou sai da grade.
  const flt = currentFilter();
  if (gameCrit.crit.played) { renderGames(); return; }
  gameIndex = null;
  if (flt && (flt.rules || []).some((r) => r.field === "Favourite")) { renderGames(); return; }
  // A estrela no cartao da grade, sem refazer a grade (a posicao fica).
  gridItems.forEach((card, i) => {
    if (foundGames[i] !== g) return;
    const star = card.querySelector(".star");
    if (g.Favourite && !star) card.querySelector(".shot").append(el("span", { class: "star" }, icon("g-star")));
    if (!g.Favourite && star) star.remove();
  });
}
