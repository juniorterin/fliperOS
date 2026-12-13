/*
 * state.js: the theme's state and the small helpers every module uses.
 *
 * One object, S, holds everything the screen shows: the systems, the games
 * and the rows of the list, the cursor, the view, the open box. The modules
 * read it and change it, then call draw() (js/views.js) to show it. There is
 * no framework: when you add something, put its state here with a comment.
 */

export const S = {
  boot: null,          // what fliperos.start() said: screen, theme settings, state, commercial...
  settings: {},        // Tab > Theme options, kept by FliperOS (fliperos.settings)

  cats: [],            // the systems: [{key, name, arcade, platform, count, icon, logo}]
  cat: 0,              // the one on screen
  all: [],             // its games as the SDK gives them: [{id, name, title, year, ...}]
  recent: [],          // the ids of its last games played
  rows: [],            // what the list shows, in order (js/data.js build())
  at: 0,               // the cursor: an index into rows
  top: 0,              // the first row on screen (LIST)
  open: new Set(),     // parents whose clones are open under them (LIST)
  groups: new Set(),   // open headers: "recent", "fav" and "dir:FOLDER"

  view: "list",        // "list", "tiles" or "showcase"  (Theme options: VIEW)
  filters: [""],       // "" (all) and the filters with games in this system
  filter: 0,
  ctrls: [""],         // "" (all) and the control types of its games
  ctrl: 0,
  filterBy: {},        // system -> its chosen filter       (kept in the theme's settings)
  ctrlBy: {},          // system -> its chosen control type

  net: null,           // the network: {available, others, players, parties [...]} (js/link.js)
  marks: {},           // game id -> {kind: "link" or "net"}: the games that play with other cabinets
  devices: [],         // the CD/DVD drives and cartridge readers (js/link.js)
  radar: null,         // the SONAR: {available, on, lit, players, ...} (boot.radar and the "radar" event)
  online: {},          // game id -> online id: the games of this system that play online (the gloves, js/link.js)
  onOnline: null,      // redraws when the gloves change (set by main.js)
  flow: null,          // the FliperOS screen open (the waiting room, a disc's card...), or null

  box: null,           // the open box: "ctx", "versions", "filter", "page", "ask", "drives" (js/boxes.js)
  lastInput: 0,        // when a button was last pressed (attract mode)
  creditUntil: 0,      // commercial mode: the coins pay until this time (s since 1970)
};

// ── Small helpers ───────────────────────────────────────────────────

export const $ = id => document.getElementById(id);
export const wrap = (i, n) => (n ? ((i % n) + n) % n : 0);
export const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
export const now = () => performance.now() / 1000;

// Capital letters (the 16-bit menus' way), but the name stays FliperOS.
export const up = text => String(text == null ? "" : text).toUpperCase().replace(/fliperos/gi, "FliperOS");

export const category = () => S.cats[S.cat] || null;
export const row = () => S.rows[S.at] || null;
// The game under the cursor (null on a group header).
export const game = () => { const r = row(); return r && r.kind === "game" ? r.game : null; };
// The Frontend options of FliperOS (Tab > Frontend options: clones, folders...).
export const frontend = () => (S.boot && S.boot.frontend) || {};

// A new element: el("li", "on", "text").
export function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
}

// Keep some theme settings, merged with what is already kept (the Tab menu
// keeps "sounds" in the same place, so never overwrite the whole object).
export function saveSettings(patch) {
  Object.assign(S.settings, patch);
  return fliperos.settings.get()
    .then(cur => fliperos.settings.set(Object.assign({}, cur || {}, patch)))
    .catch(() => {});
}

// A name longer than its box runs (side to side), never cut for good. The
// box must have overflow: hidden; style.css animates span.run.
export function runIfLong(box, span) {
  span.classList.remove("run");
  span.style.display = "inline-block";     // an inline span measures 0 wide: it would never run
  const over = span.scrollWidth - (box.clientWidth - 4);
  if (over > 0) {
    span.classList.add("run");
    span.style.setProperty("--run-by", -over + "px");
    span.style.setProperty("--run-time", Math.max(2, over / 16) + "s");
  }
}

// A controller button drawn by style.css (.btn), never the text "B1":
// "b1".."b6", "start", "tab", "coin", or another key's name.
export function button(control) {
  const i = document.createElement("i");
  const m = /^b(\d)$/.exec(control || "");
  i.className = "btn " + (m ? "b" + m[1] : ["start", "tab", "coin"].includes(control) ? control : "key");
  i.dataset.n = m ? m[1] : up(control || "");
  return i;
}

// A line of key hints: keys([["b1", "OK"], ["b2", "BACK"]]).
export function keys(list) {
  const out = document.createDocumentFragment();
  list.forEach(([control, label], i) => {
    if (i) out.append("  ");
    [].concat(control).forEach(c => out.append(button(c)));
    out.append(" " + label);
  });
  return out;
}
