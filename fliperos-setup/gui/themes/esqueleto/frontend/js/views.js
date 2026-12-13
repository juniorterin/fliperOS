/*
 * views.js: the three views, and draw(), which shows the state (S) on the
 * page. Each view builds only the rows that are on screen (a system can have
 * 20,000 games), and tells the memory window which ones those are.
 *
 *   LIST      the list on the left (headers, clones, favourites), the
 *             game's details on the right (js/side.js)
 *   TILES     a grid of pictures; the chosen one grows and plays its video
 *   SHOWCASE  the game full screen, a shelf of the games around it below
 *
 * SDK: library.window (only what is on screen stays in memory), and through
 * js/side.js library.image / video / media.
 */
import { S, $, el, up, game, category, runIfLong } from "./state.js";
import { rowGames } from "./data.js";
import { drawSide, picture, video, rest, fillTags, stopVideo, showPicture, smallPicture } from "./side.js";
import { makers, makerBadge } from "./catalog.js";
import { drawTitle } from "./fx.js";
import { markOf, onlineOf } from "./link.js";

export const VIEWS = ["list", "tiles", "showcase"];

// How many list rows fit: the list's height over one row (--row in style.css).
export function rowsOnScreen() {
  const r = parseInt(getComputedStyle(document.documentElement).getPropertyValue("--row"), 10) || 11;
  return Math.max(1, Math.floor(($("list").clientHeight - 4) / r));
}

export function tilesOnScreen() {
  return document.body.clientHeight > document.body.clientWidth ? [2, 3] : [3, 2];
}

// How far a page moves (B3/B6) and a line (up/down) in this view.
export function page() {
  if (S.view === "tiles") { const [c, r] = tilesOnScreen(); return c * r; }
  if (S.view === "showcase") return 5;
  return rowsOnScreen();
}
export const lineStep = () => (S.view === "tiles" ? tilesOnScreen()[0] : 1);

// The first and last row on screen.
export function onScreen() {
  const n = S.rows.length;
  if (!n) return [0, -1];
  if (S.view === "tiles") {
    const per = page();
    const first = Math.floor(S.at / per) * per;
    return [first, Math.min(n - 1, first + per - 1)];
  }
  if (S.view === "showcase") return [Math.max(0, S.at - 2), Math.min(n - 1, S.at + 2)];
  const rows = rowsOnScreen();
  // The list scrolls like the FliperOS one: the cursor pushes the edges.
  if (S.at < S.top) S.top = S.at;
  if (S.at >= S.top + rows) S.top = S.at - rows + 1;
  S.top = Math.max(0, Math.min(S.top, Math.max(0, n - rows)));
  return [S.top, Math.min(n - 1, S.top + rows - 1)];
}

// ── LIST ────────────────────────────────────────────────────────────

function drawList() {
  const list = $("list");
  const [first, last] = onScreen();
  list.textContent = "";
  for (let i = first; i <= last; i++) {
    const r = S.rows[i];
    const li = el("li");
    const span = el("span");
    if (r.kind === "head") {
      // A header: [+] or [-], its name and how many games.
      li.className = "head" + (r.open ? " open" : "");
      span.textContent = (r.open ? "- " : "+ ") + r.label;
      li.append(span, el("b", null, String(r.count)));
    } else {
      const g = r.game;
      const cls = [r.level ? "clone" : "", g.favourite ? "fav" : "", S.recent.includes(g.id) ? "recent" : "",
        r.clones && r.clones.length && !r.group ? "parent" : "", r.group || (r.folder && S.groups.has(r.folder)) ? "inside" : "",
        // A game that plays with other cabinets: link, net (party) or playing (one is open now).
        markOf(g) ? "mark-" + markOf(g) : ""];
      li.className = cls.filter(Boolean).join(" ");
      span.textContent = (r.clones && r.clones.length && !r.group ? (S.open.has(g.name) ? "- " : "+ ") : "") + g.title;
      li.appendChild(span);
      // The SONAR's glove: a game that plays online, lit when someone plays it now.
      const online = onlineOf(g);
      if (online) { li.classList.add("online"); li.appendChild(el("i", "glove" + (online.lit ? " lit" : ""))); }
    }
    if (i === S.at) li.classList.add("on");
    list.appendChild(li);
    if (i === S.at) runIfLong(li, span);
  }
  drawSide();
}

// ── TILES ───────────────────────────────────────────────────────────

function drawTiles() {
  const [first, last] = onScreen();
  const box = $("tiles");
  box.textContent = "";
  for (let i = first; i <= last; i++) {
    const r = S.rows[i];
    if (r.kind !== "game") continue;
    const g = r.game;
    const tile = el("div", "tile" + (i === S.at ? " on" : "") + (g.favourite ? " fav" : ""));
    smallPicture(tile, picture(g), up(g.title));
    if (r.clones && r.clones.length) tile.appendChild(el("em", "count", "+" + r.clones.length));
    const name = el("span");
    name.appendChild(el("span", null, up(g.title)));
    tile.appendChild(name);
    box.appendChild(tile);
    if (i === S.at) runIfLong(name, name.firstChild);
  }
}

// ── SHOWCASE ────────────────────────────────────────────────────────

function drawShowcase() {
  const g = game();
  // The background: the game's fanart when it has one, else its picture,
  // else the placeholder (js/side.js PLACEHOLDER).
  const holder = $("show-picture");
  showPicture(holder, holder.querySelector("img:not(.placeholder)"), picture(g, ["fanart", "snap", "box", "title"]));
  const logoUrl = g && fliperos.library.media(g, "logo");
  const logo = $("show-logo");
  logo.hidden = !logoUrl;
  if (logoUrl) logo.src = logoUrl;
  const st = $("show-title"), sts = st.querySelector("span");
  sts.textContent = g && !logoUrl ? up(g.title) : "";
  runIfLong(st, sts);
  if (g) fillTags($("show-tags"), g, ["genre", "players", "control", "lightgun", "buttons", "region", "trophies"]);
  else $("show-tags").textContent = "";
  // The shelf: the games around the cursor, the chosen one in the middle.
  const shelf = $("shelf");
  shelf.textContent = "";
  for (let i = S.at - 2; i <= S.at + 2; i++) {
    const r = S.rows[i];
    const li = el("li", i === S.at ? "on" : "");
    if (r && r.kind === "game") {
      smallPicture(li, picture(r.game), up(r.game.title).slice(0, 12));
    } else li.classList.add("empty");
    shelf.appendChild(li);
  }
}

// ── draw(): the state on the page ───────────────────────────────────

export function draw() {
  $("list-view").hidden = S.view !== "list";
  $("tile-view").hidden = S.view !== "tiles";
  $("show-view").hidden = S.view !== "showcase";
  document.body.dataset.view = S.view;
  // Only what is on screen (and near it) stays in memory: the pictures of
  // 10 games before and after, the videos of 5 (fliperos.library.window).
  const [first, last] = onScreen();
  fliperos.library.window(rowGames(), first, last, { kinds: ["snap", "box", "title", "logo"].concat(S.view === "showcase" ? ["fanart"] : []) });
  drawTitle();
  if (S.view === "list") drawList();
  else if (S.view === "tiles") drawTiles();
  else drawShowcase();
  drawFoot();
  // The video: in the LIST picture box, the chosen tile or the SHOWCASE background.
  const holder = S.view === "list" ? $("snap") : S.view === "showcase" ? $("show-picture")
    : document.querySelector("#tiles .tile.on");
  if (S.box) stopVideo(); else video(holder);
  rest();
}

let noticeUntil = 0;
// The footer: the year, and the logos of who made the game (js/catalog.js:
// this theme's own, made from the names). The only place they are shown.
export function drawFoot() {
  if (performance.now() < noticeUntil) return;
  const g = game();
  const r = S.rows[S.at];
  const info = $("info");
  info.textContent = "";
  if (g) {
    if (g.year) info.appendChild(el("b", "year", up(g.year)));
    makers(g.manufacturer).forEach(m => info.appendChild(makerBadge(m)));
    if (!g.year && !g.manufacturer) {
      // Nothing known: the file's name (it runs when it does not fit).
      const box = el("span", "file"), name = el("span", null, up(g.name));
      box.appendChild(name);
      info.appendChild(box);
      runIfLong(box, name);
    }
  } else if (r && r.kind === "head") info.append(r.count + " GAMES");
}

// A message in the footer, for some seconds (then the game's details again).
export function notice(text, seconds) {
  noticeUntil = performance.now() + (seconds || 3) * 1000;
  $("info").textContent = up(text);
  setTimeout(drawFoot, (seconds || 3) * 1000 + 20);
}

export { category };
