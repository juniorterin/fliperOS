/*
 * fx.js: everything that moves or decorates, in this theme's own style.
 *
 *   drawTitle()     the title bar: this theme's logo of the system
 *                   (js/catalog.js), the filter, the coin time, the position
 *   switchSystem()  the system banner while left/right is pressed (held, it
 *                   runs through the systems; it picks when let go) and the
 *                   transition of the new list (Theme options: TRANSITION)
 *   letter()        the big letter of letter mode (up/down held 3 s)
 *   toast()         a notice floating on top
 *   musicBar()      the name of the music that started (the "music" event)
 *   attractTick()   attract mode: still for a minute, a game at random every
 *                   30 s, until a button is pressed (the marquee plays its
 *                   screensaver meanwhile)
 *   launch()        this theme's animation for opening a game
 *   applyLook()     the colours and the background (Theme options)
 *
 * SDK: marquee (the system's logo on the marquee, its screensaver), sound,
 * launch.
 */
import { S, $, el, up, category, now, wrap, runIfLong } from "./state.js";
import { openSystem } from "./data.js";
import { systemBadge, systemLine } from "./catalog.js";

export { systemBadge };

// ── The title bar ───────────────────────────────────────────────────

export function drawTitle() {
  systemBadge(S.pick ? S.cats[wrap(S.cat + S.pick, S.cats.length)] : category(), $("system-badge"), S.settings.logos);
  const label = [S.filters[S.filter], S.ctrls[S.ctrl]].filter(Boolean).join(" - ");
  $("filter-name").textContent = up(label);
  const games = S.rows.filter(r => r.kind === "game").length;
  $("count").textContent = S.rows.length ? `${Math.min(S.at + 1, S.rows.length)}/${S.rows.length}` : "0/0";
  $("count").title = games;
  drawCredit();
}

// Commercial mode: the time the coins still pay (boot.commercial and the
// "credit" event); blinking INSERT COIN without time.
export function drawCredit() {
  const c = $("credit");
  c.hidden = !S.boot || !S.boot.commercial;
  if (c.hidden) return;
  const left = Math.max(0, Math.round(S.creditUntil - Date.now() / 1000));
  c.textContent = "";
  const coin = el("img");
  coin.src = "../icons/coin.svg";
  coin.alt = "";
  c.append(coin, left ? " " + Math.ceil(left / 60) + " MIN" : " INSERT COIN");
  c.classList.toggle("nag", !left);
}

// ── Switching systems: the banner, then the transition ──────────────

const PICK_WAIT = 600;        // ms without left/right before the system opens
const TRANSITIONS = ["none", "fade", "slide", "flip", "zoom", "wipe"];
export const TRANSITION_NAMES = { none: "NONE", fade: "FADE", slide: "SLIDE", flip: "FLIP", zoom: "ZOOM", wipe: "WIPE" };
export { TRANSITIONS };
let pickTimer = 0;
S.pick = 0;                   // how many systems the banner moved from the open one

export function switchSystem(step, after) {
  if (S.cats.length < 2) return;
  const before = S.cats[wrap(S.cat + S.pick, S.cats.length)];
  S.pick += step;
  const target = S.cats[wrap(S.cat + S.pick, S.cats.length)];
  const banner = $("banner");
  systemBadge(target, banner.querySelector(".badge"), S.settings.logos);
  const info = $("banner-info"), line = el("span", null, systemLine(target));
  info.replaceChildren(line);
  $("banner-count").textContent = target.count + " GAMES";
  banner.hidden = false;
  runIfLong(info, line);         // the emulator and its core can make it longer than the box
  banner.dataset.side = step > 0 ? "right" : "left";
  banner.classList.remove("in");
  void banner.offsetWidth;
  banner.classList.add("in");
  drawTitle();
  // The marquee follows the banner (Pixelcade, ZeDMD).
  fliperos.marquee("logo", { name: target.name, before: before ? before.name : "", step }).catch(() => {});
  clearTimeout(pickTimer);
  pickTimer = setTimeout(() => pickSystem(after), PICK_WAIT);
}

// The banner's system opens (B1 does it at once; B2 goes back: cancelPick).
export async function pickSystem(after) {
  clearTimeout(pickTimer);
  const step = S.pick;
  S.pick = 0;
  $("banner").hidden = true;
  if (!wrap(step, S.cats.length)) { drawTitle(); return; }
  await openSystem(S.cat + step);
  transition(step > 0 ? "right" : "left");
  if (after) after();
}

export function cancelPick() {
  clearTimeout(pickTimer);
  if (S.pick) {
    const c = category();
    fliperos.marquee("logo", { name: c.name, before: "", step: -Math.sign(S.pick) }).catch(() => {});
  }
  S.pick = 0;
  $("banner").hidden = true;
  drawTitle();
}

export const picking = () => !$("banner").hidden;

// The new list comes in with the chosen animation (style.css: .tr-*).
export function transition(side) {
  const stage = $("stage");
  const kind = S.settings.transition || "slide";
  if (kind === "none") return;
  stage.className = "";
  void stage.offsetWidth;
  stage.className = "tr-" + kind + " from-" + side;
}

// ── The letter, the toast, the music bar ────────────────────────────

let letterTimer = 0;
export function letter(ch) {
  const box = $("letter");
  box.textContent = ch;
  box.hidden = false;
  clearTimeout(letterTimer);
  letterTimer = setTimeout(() => { box.hidden = true; }, 900);
}

let toastTimer = 0;
export function toast(text, seconds) {
  const box = $("toast");
  box.textContent = up(text);
  box.hidden = false;
  box.classList.remove("pop");
  void box.offsetWidth;
  box.classList.add("pop");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { box.hidden = true; }, (seconds || 2) * 1000);
}

let musicTimer = 0;
export function musicBar(title) {
  const bar = $("music");
  bar.querySelector("span").textContent = up(title);
  bar.hidden = false;
  bar.classList.remove("in");
  void bar.offsetWidth;
  bar.classList.add("in");
  clearTimeout(musicTimer);
  musicTimer = setTimeout(() => { bar.hidden = true; }, 5000);
}

// ── Attract mode: still for a minute, a game at random every 30 s ───

const ATTRACT_AFTER = 60, ATTRACT_STEP = 30;
let attract = null;           // {home (the cursor before), next (when the next game comes)}

export function attractTick(draw) {
  const t = now();
  if (S.box || picking() || t - S.lastInput < ATTRACT_AFTER) return;
  const games = S.rows.map((r, i) => (r.kind === "game" ? i : -1)).filter(i => i >= 0);
  if (!games.length) return;
  if (!attract) {
    attract = { home: S.at, next: t };
    $("attract").hidden = false;
    // The marquee (Pixelcade, ZeDMD) plays its screensaver meanwhile.
    fliperos.marquee("screensaver", { on: true }).catch(() => {});
  }
  if (t >= attract.next) {
    S.at = games[Math.floor(Math.random() * games.length)];
    attract.next = t + ATTRACT_STEP;
    draw();
  }
}

// A button pressed: back to where the person was (true when it was running).
export function attractStop(draw) {
  if (!attract) return false;
  S.at = attract.home;
  attract = null;
  $("attract").hidden = true;
  // The marquee shows the open system's logo again.
  const c = category();
  if (c) fliperos.marquee("logo", { name: c.name, before: "", step: 1 }).catch(() => {});
  else fliperos.marquee("screensaver", { on: false }).catch(() => {});
  draw();
  return true;
}

// ── Opening a game: this theme's animation ──────────────────────────

const LAUNCH_MS = 450;
// FliperOS did not open the game at once (the bar of what is missing, its question, INSERT COIN).
fliperos.on("launch", ev => { if (!ev.opened) document.body.classList.remove("launching"); });
export async function launch(g, notice) {
  // Commercial mode without time: FliperOS refuses the game (and tells the
  // page with the "credit" event, nag: true). A game that stops first at
  // FliperOS's bar or question (fliperos.pending): no animation, the bar at once.
  if (await fliperos.pending(g.id)) { fliperos.launch(g.id); return; }
  notice("LOADING " + up(g.title));
  document.body.classList.add("launching");
  setTimeout(() => {
    fliperos.launch(g.id);
    setTimeout(() => document.body.classList.remove("launching"), 1500);   // a refused game comes back
  }, LAUNCH_MS);
}

// ── The look: colours and background (Theme options) ───────────────

export const COLORS = ["night", "ember", "forest", "mono"];
export const BACKGROUNDS = ["grid", "stars", "plasma", "none"];

export function applyLook() {
  document.body.dataset.colors = COLORS.includes(S.settings.colors) ? S.settings.colors : "night";
  document.body.dataset.background = BACKGROUNDS.includes(S.settings.background) ? S.settings.background : "grid";
}
