/*
 * boxes.js: the windows that open over the list. Only one is open at a time
 * (S.box), and while it is, the buttons are its own (main.js sends them to
 * boxAct).
 *
 *   ctx       the game menu (button 1): FliperOS says which items it has
 *             (fliperos.menu.items, the same as its own game menu); the
 *             look, the icons and the effects are this theme's
 *   versions  a game and its clones (TILES and SHOWCASE): which one
 *   filter    the filter menu (button 5): the control type and the filters
 *             that have games in this system
 *   page      the game's page (MORE, GAME INFO), its achievements, and the
 *             controls guide (which also opens the first time)
 *   ask       leaving the frontend
 *   drives    the CD/DVD drives and cartridge readers (js/link.js)
 *
 * SDK: menu.items, favourite, library.info / game / achievements /
 * media, controls(), status(), marquee, exit, sound.
 */
import { S, $, el, up, wrap, game, category, keys, button, runIfLong, saveSettings } from "./state.js";
import { openSystem } from "./data.js";
import { draw, notice } from "./views.js";
import { stopVideo } from "./side.js";
import { launch, toast } from "./fx.js";
import { linkItems, linkLabel, linkPick, openDrives as drivesBox, drivesAct } from "./link.js";

function show(id, title) {
  stopVideo();
  // (another box over the page: the page is gone, whoever waited for it goes on)
  if (S.box === "page" && id !== "page" && pageClosed) { const done = pageClosed; pageClosed = null; done(); }
  S.box = id;
  const box = $(id);
  if (title != null) {
    const span = box.querySelector(".box-title span");
    span.textContent = up(title);
  }
  box.hidden = false;
  box.classList.remove("closing", "opening");
  void box.offsetWidth;
  box.classList.add("opening");
  if (title != null) runIfLong(box.querySelector(".box-title"), box.querySelector(".box-title span"));
}

// Who waits for the page to close (openControls: the SONAR's question comes after it).
let pageClosed = null;

function hide(then) {
  const id = S.box;
  S.box = null;
  if (!id) return;
  if (id === "page" && pageClosed) { const done = pageClosed; pageClosed = null; setTimeout(done, 120); }
  const box = $(id);
  box.classList.remove("opening");
  box.classList.add("closing");
  setTimeout(() => { box.hidden = true; box.classList.remove("closing"); if (then) then(); else draw(); }, 120);
}

// The rows of a box list: [icon or null, text, class].
function fillList(list, rows, at) {
  list.textContent = "";
  rows.forEach(([icon, text, cls], i) => {
    const li = el("li", cls || "");
    if (icon) { const img = el("img"); img.src = "../icons/" + icon + ".svg"; img.alt = ""; li.appendChild(img); }
    li.appendChild(el("span", null, text));
    if (i === at) li.classList.add("on");
    list.appendChild(li);
  });
}

// ── The game menu (button 1 on a game) ──────────────────────────────

let ctx = { items: [], at: 0, busy: false, game: null };

export async function openGameMenu(g) {
  if (!g) return;
  const items = await fliperos.menu.items(g);     // PLAY, FAVOURITE, ACHIEVEMENTS, MORE
  // With another cabinet on the network: JOIN, NEW, LOCAL LINK PLAY or LOCAL PARTY PLAY after PLAY (js/link.js).
  items.splice(1, 0, ...(await linkItems(g)));
  // The SONAR (FliperOS's online radar): its question again, on or off. Only
  // where the cabinet has it.
  const radar = S.radar;
  if (radar && radar.available) items.push({ kind: "sonar", label: radar.on ? "SONAR: ON" : "SONAR: OFF" });
  if (game() !== g || S.box) return;
  ctx = { items, at: 0, busy: false, game: g };
  show("ctx", g.title);
  $("ctx").querySelector(".keys").replaceChildren(keys([["b1", "OK"], ["b2", "BACK"], ["b4", "FAV"]]));
  placeNearCursor($("ctx"));
  drawCtx();
}

function drawCtx(spin) {
  const g = ctx.game;
  const icon = it => (it.icon ? it.icon : it.kind === "fav" ? (g.favourite ? "unfav" : "fav") : it.kind === "cheevos" ? "cheevos"
    : it.kind === "play" ? "play" : it.kind === "sonar" ? "sonar" : "more");
  const label = it => (it.icon ? linkLabel(it) : it.kind === "fav" ? (g.favourite ? "UNFAVOURITE" : "FAVOURITE") : up(it.label));
  fillList($("ctx").querySelector(".box-list"), ctx.items.map(it => [icon(it), label(it)]), ctx.at);
  if (spin) {
    const i = ctx.items.findIndex(it => it.kind === "fav");
    const img = $("ctx").querySelectorAll(".box-list li img")[i];
    if (img) img.classList.add("spin");
  }
}

// Beside the chosen row (in TILES and SHOWCASE, in the middle).
function placeNearCursor(box) {
  const rowEl = S.view === "list" ? $("list").querySelector("li.on") : null;
  const h = document.body.clientHeight;
  const top = rowEl ? rowEl.getBoundingClientRect().bottom + 2 : (h - box.offsetHeight) / 2;
  box.style.top = Math.max(4, Math.min(h - box.offsetHeight - 4, top)) + "px";
}

async function ctxFavourite() {
  const g = ctx.game;
  g.favourite = await fliperos.favourite(g.id, !g.favourite);
  notice(g.favourite ? "ADDED TO FAVOURITES" : "REMOVED FROM FAVOURITES");
  drawCtx(true);
}

function ctxAct(a) {
  if (ctx.busy) return;
  const n = ctx.items.length;
  const cur = ctx.items[ctx.at];
  if ((a === "left" || a === "right") && cur.net && cur.most > 1 && cur.kind !== "closed") {
    // A party item: left and right pick how many players this cabinet brings.
    cur.take = Math.max(1, Math.min(cur.most, cur.take + (a === "right" ? 1 : -1)));
    fliperos.sound("move");
    drawCtx();
  } else if (["up", "down", "left", "right"].includes(a)) {
    ctx.at = wrap(ctx.at + (a === "up" || a === "left" ? -1 : 1), n);
    fliperos.sound("move");
    drawCtx();
  } else if (a === "b4") { fliperos.sound("enter"); ctxFavourite(); }
  else if (a === "b2" || a === "esc") { fliperos.sound("back"); hide(); }
  else if (a === "b1") {
    const item = ctx.items[ctx.at], g = ctx.game;
    if (item.kind !== "play") fliperos.sound("enter");   // PLAY: the "open" sound is FliperOS's
    const li = $("ctx").querySelectorAll(".box-list li")[ctx.at];
    li.classList.add("press");
    ctx.busy = true;
    setTimeout(() => {
      ctx.busy = false;
      if (item.kind === "play") hide(() => launch(g, notice));
      else if (item.kind === "fav") { li.classList.remove("press"); ctxFavourite(); }
      else if (item.kind === "cheevos") hide(() => openAchievements(g));
      else if (item.icon && item.kind === "closed") { li.classList.remove("press"); notice(up(item.label)); }
      else if (item.icon) hide(() => linkPick(g, item));
      else if (item.kind === "sonar") {
        // A toggle: on or off at once, the line says the new state.
        li.classList.remove("press");
        fliperos.sonar.set(!(S.radar && S.radar.on)).then(st => {
          if (st) S.radar = st;
          item.label = S.radar && S.radar.on ? "SONAR: ON" : "SONAR: OFF";
          notice(S.radar && S.radar.on ? "SONAR ON" : "SONAR OFF");
          drawCtx();
        }).catch(() => {});
      }
      else hide(() => openPage(g));
    }, 180);
  }
}

// ── Versions: a parent and its clones (TILES, SHOWCASE) ─────────────

let versions = { rows: [], at: 0 };

export function openVersions(r) {
  versions = { rows: [r.game].concat(r.clones), at: 0 };
  show("versions", null);
  $("versions").querySelector(".keys").replaceChildren(keys([["b1", "CHOOSE"], ["b2", "BACK"]]));
  drawVersions();
}

function drawVersions() {
  fillList($("versions").querySelector(".box-list"), versions.rows.map((g, i) =>
    ["versions", i ? up(g.title) : "MAIN: " + up(g.title)]), versions.at);
}

function versionsAct(a) {
  const n = versions.rows.length;
  if (a === "up" || a === "down") { versions.at = wrap(versions.at + (a === "up" ? -1 : 1), n); fliperos.sound("move"); drawVersions(); }
  else if (a === "b2" || a === "esc") { fliperos.sound("back"); hide(); }
  else if (a === "b1") {
    fliperos.sound("enter");
    const g = versions.rows[versions.at];
    hide(() => { draw(); openGameMenuFor(g); });
  }
}

// The game menu of a version that is not the row's game.
async function openGameMenuFor(g) {
  const items = await fliperos.menu.items(g);
  ctx = { items, at: 0, busy: false, game: g };
  show("ctx", g.title);
  $("ctx").querySelector(".keys").replaceChildren(keys([["b1", "OK"], ["b2", "BACK"], ["b4", "FAV"]]));
  placeNearCursor($("ctx"));
  drawCtx();
}

// ── The filter menu (button 5) ──────────────────────────────────────

const FILTER_ROWS = 10;
let fsel = 0, fctrl = 0;

export function openFilters() {
  fsel = S.filter + 1;
  fctrl = S.ctrl;
  show("filters", null);
  $("filters").querySelector(".keys").replaceChildren(keys([["b1", "APPLY"], ["b5", "CANCEL"]]));
  drawFilters();
}

function drawFilters() {
  const c = category();
  $("filter-system").textContent = up(c ? c.name : "");
  $("filter-ctrl").classList.toggle("on", fsel === 0);
  $("filter-ctrl-name").textContent = up(S.ctrls[fctrl] || "ALL");
  const list = $("filter-list");
  list.textContent = "";
  const n = S.filters.length;
  const at = Math.max(0, fsel - 1);
  const top = Math.max(0, Math.min(at - (FILTER_ROWS >> 1), n - FILTER_ROWS));
  if (top > 0) list.appendChild(el("li", "more", "..."));
  for (let i = top; i < Math.min(n, top + FILTER_ROWS); i++) {
    list.appendChild(el("li", (i + 1 === fsel ? "on " : "") + (i === S.filter ? "in-use" : ""), up(S.filters[i] || "ALL GAMES")));
  }
  if (top + FILTER_ROWS < n) list.appendChild(el("li", "more", "..."));
}

function filtersAct(a) {
  const n = S.filters.length + 1;
  if (a === "up" || a === "down") fsel = wrap(fsel + (a === "down" ? 1 : -1), n);
  else if (a === "b3" || a === "b6") fsel = Math.max(0, Math.min(n - 1, fsel + (a === "b3" ? -FILTER_ROWS : FILTER_ROWS)));
  else if (a === "left" || a === "right") { fsel = 0; fctrl = wrap(fctrl + (a === "right" ? 1 : -1), S.ctrls.length); }
  else if (a === "b1") {
    const c = category(), g = game();
    if (fsel) S.filter = fsel - 1;
    S.ctrl = fctrl;
    if (c) {
      S.filterBy[c.key] = S.filters[S.filter] || "";
      S.ctrlBy[c.key] = S.ctrls[S.ctrl] || "";
      saveSettings({ filters: S.filterBy, ctrls: S.ctrlBy });
    }
    fliperos.sound("enter");
    hide(async () => {
      await openSystem(S.cat, g && g.id);
      draw();
      toast([S.filters[S.filter] || "ALL GAMES", S.ctrls[S.ctrl]].filter(Boolean).join(" - "));
    });
    return;
  } else if (a === "b5" || a === "b2" || a === "esc") { fliperos.sound("back"); hide(); return; }
  else return;
  fliperos.sound("move");
  drawFilters();
}

// ── The page: the game's page, its achievements, the controls ───────

function openTextPage(title, rows, pictures) {
  show("page", title);
  $("page").querySelector(".keys").replaceChildren(keys([[["b3", "b6"], "SCROLL"], ["b2", "CLOSE"]]));
  const pics = $("page-pictures");
  pics.textContent = "";
  (pictures || []).forEach(url => { const img = el("img"); img.src = url; img.alt = ""; pics.appendChild(img); });
  pics.hidden = !pictures || !pictures.length;
  const body = $("page-body");
  body.textContent = "";
  for (const [label, value] of rows) {
    const p = el("p");
    if (label) p.appendChild(el("b", null, label + " "));
    for (const part of [].concat(value)) p.append(typeof part === "string" ? part : part);
    body.appendChild(p);
  }
  body.scrollTop = 0;
}

// MORE / GAME INFO: what is known about the game (the Arcade Database for
// arcade games), its button panel, its pictures and its history.
export async function openPage(g) {
  if (!g) return;
  const media = ["snap", "box", "marquee"].map(k => fliperos.library.media(g, k)).filter(Boolean);
  openTextPage(g.title, [["", "LOOKING..."]], media);
  let info = null, text = "";
  try { info = await fliperos.library.info(g.id); } catch (e) { info = null; }
  try { text = ((await fliperos.library.game(g.id)) || {}).text || ""; } catch (e) { text = ""; }
  if (S.box !== "page") return;
  const rows = [];
  const i = (info && info.info) || {};
  for (const [key, label] of [["year", "YEAR"], ["manufacturer", "MAKER"], ["genre", "GENRE"], ["nplayers", "PLAYERS"],
    ["input_controls", "CONTROLS"], ["serie", "SERIES"], ["status", "STATUS"]]) {
    if (i[key]) rows.push([label, up(i[key])]);
  }
  // The panel: six places (1-3 on top, 4-6 below), each with the game's
  // button there ({button, label}) or null.
  if (info && info.panel && info.panel.some(Boolean)) {
    const place = b => (b ? [button("b" + b.button), (b.label ? " " + up(b.label) : "") + "  "] : ["-  "]);
    rows.push(["PANEL", [].concat(...info.panel.slice(0, 3).map(place))]);
    rows.push(["", [].concat(...info.panel.slice(3, 6).map(place))]);
  }
  // What FliperOS is doing in the background (the auto scrape, the BIOS).
  try {
    const st = await fliperos.status();
    if (st.harvest) rows.push(["AUTO SCRAPE", st.harvest.left ? st.harvest.left + " GAMES LEFT" : "ALL DONE"]);
    if (st.bios) rows.push(["BIOS", up(st.bios.right + " " + st.bios.info)]);
  } catch (e) { /* nothing to show */ }
  if (text) rows.push(["", text]);
  if (!rows.length) rows.push(["", "NOTHING KNOWN YET: TAB > SCRAPE THIS GAME LOOKS IT UP."]);
  openTextPage(g.title, rows, media);
}

// The RetroAchievements of the game.
export async function openAchievements(g) {
  if (!g) return;
  openTextPage("ACHIEVEMENTS", [["", "LOOKING..."]]);
  let r = null;
  try { r = await fliperos.library.achievements(g.id); } catch (e) { r = null; }
  if (S.box !== "page") return;
  const list = (r && r.list) || [];
  // error: RetroAchievements did not answer (no network); an empty list: the game has none.
  if (!list.length) { openTextPage("ACHIEVEMENTS", [["", r && r.error ? "NO ANSWER FROM RETROACHIEVEMENTS.ORG" : "NO ACHIEVEMENTS"]]); return; }
  const got = list.filter(a => a.earned).length;
  openTextPage("ACHIEVEMENTS " + got + "/" + list.length,
    list.map(a => [(a.earned ? "* " : "- ") + up(a.title), `(${a.points}) ${a.description || ""}`]));
}

// The controls guide: what each button does, from the real mapping
// (fliperos.controls(): Frontend controls and the controller in use).
const FUNCTIONS = [["up", "GAMES UP"], ["down", "GAMES DOWN"], ["left", "SYSTEM LEFT"], ["right", "SYSTEM RIGHT"],
  ["b1", "GAME MENU"], ["b2", "BACK / EXIT"], ["b3", "PAGE UP"], ["b6", "PAGE DOWN"], ["b4", "FAVOURITE"],
  ["b5", "FILTER"], ["start", "VIEW"], ["tab", "MENU"]];
export async function openControls() {
  let guide = null;
  try { guide = await fliperos.controls(); } catch (e) { guide = null; }
  const name = bind => {
    if (!bind) return "-";
    if (guide && guide.kind === "joypad" && bind.joy) return up((guide.joy_names || {})[bind.joy] || bind.joy);
    const p = bind.pad;
    return !p ? "-" : /^(b\d|start|tab|coin)$/.test(p) ? button(p) : up(p);
  };
  openTextPage("CONTROLS", FUNCTIONS.map(([f, label]) => [label, name(guide && guide.binds ? guide.binds[f] : null)]));
  // (resolves when the page closes: main.js hands it to fliperos.sonar.after)
  return new Promise(resolve => { pageClosed = resolve; });
}

function pageAct(a) {
  const body = $("page-body");
  if (a === "b3" || a === "up") { body.scrollTop -= a === "up" ? 11 : body.clientHeight; fliperos.sound("move"); }
  else if (a === "b6" || a === "down") { body.scrollTop += a === "down" ? 11 : body.clientHeight; fliperos.sound("move"); }
  else { fliperos.sound("back"); hide(); }
}

// ── Leaving ─────────────────────────────────────────────────────────

let askSel = 1;
export function openAsk() {
  askSel = 1;
  show("ask", null);
  drawAsk();
}
function drawAsk() {
  $("ask").querySelector(".keys").replaceChildren(keys([["b1", askSel === 0 ? "> YES" : "YES"], ["b2", askSel === 1 ? "> NO" : "NO"]]));
}
function askAct(a) {
  if (["left", "right", "up", "down"].includes(a)) { askSel ^= 1; fliperos.sound("move"); drawAsk(); return; }
  if (a === "b1" && askSel === 0) {
    fliperos.sound("enter");
    fliperos.marquee("home").catch(() => {});    // the FliperOS animation on the marquee
    fliperos.exit();
    return;
  }
  if (a === "b1" || a === "b2" || a === "esc") { fliperos.sound("back"); hide(); }
}

// ── The buttons of the open box ─────────────────────────────────────

// The DRIVES box (js/link.js), down on the system banner.
export function openDrives() { return drivesBox(show); }

export function boxAct(a) {
  if (S.box === "drives") drivesAct(a, hide);
  else if (S.box === "ctx") ctxAct(a);
  else if (S.box === "versions") versionsAct(a);
  else if (S.box === "filters") filtersAct(a);
  else if (S.box === "page") pageAct(a);
  else if (S.box === "ask") askAct(a);
}
