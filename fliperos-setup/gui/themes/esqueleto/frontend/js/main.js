/*
 * main.js: where the theme starts, and what each button does.
 *
 *   up/down      the games (held: faster; held 3 s in LIST: letter by letter)
 *   left/right   the systems: a banner runs through them while pressed and
 *                the list opens when let go (in TILES: moves on the grid)
 *   B1           a header or a [+]: opens it; a game: its menu (a parent
 *                with clones in TILES/SHOWCASE: which version first)
 *   B2           closes a group, a folder or a parent's clones; else exit
 *   down         on the system banner: the DRIVES box (physical media)
 *   B3/B6 page   B4 favourite   B5 filter menu   Start the next view
 *   Tab          the FliperOS menu (game, frontend and theme options)
 *
 * The other modules: state.js (the state), data.js (the games), views.js
 * (drawing), side.js (the details), boxes.js (the windows), fx.js (effects),
 * link.js (other cabinets, the drives and FliperOS's own screens).
 */
import { S, $, up, now, game, row, category, saveSettings } from "./state.js";
import { loadSystems, openSystem, build, toggleRow, closeOne } from "./data.js";
import { VIEWS, draw, notice, page, lineStep, tilesOnScreen } from "./views.js";
import { scraped, stopVideo } from "./side.js";
import { boxAct, openGameMenu, openVersions, openFilters, openPage, openAchievements, openControls, openAsk, openDrives } from "./boxes.js";
import { refreshMarks, refreshOnline, drawFlow } from "./link.js";
import {
  switchSystem, pickSystem, cancelPick, picking, letter, toast, musicBar, attractTick, attractStop, applyLook,
  drawCredit, TRANSITIONS, TRANSITION_NAMES, COLORS, BACKGROUNDS,
} from "./fx.js";

const LETTERS_AFTER = 3;      // seconds holding up/down before it jumps letters
const VIEW_NAMES = { list: "LIST", tiles: "TILES", showcase: "SHOWCASE" };

// ── Moving ──────────────────────────────────────────────────────────

// One step wraps around the list's ends (like the FliperOS list); held
// (repeat), it stops at the end.
function move(by, wrapAround) {
  const n = S.rows.length;
  if (!n) return;
  if (wrapAround && by > 0 && S.at === n - 1) S.at = 0;
  else if (wrapAround && by < 0 && S.at === 0) S.at = n - 1;
  else S.at = Math.max(0, Math.min(n - 1, S.at + by));
  draw();
}

// Held long enough: to the first game of the next (or previous) letter, and
// the big letter on screen.
function jumpLetter(dir) {
  const games = S.rows.map((r, i) => [r, i]).filter(([r]) => r.kind === "game" && !r.level && !r.group);
  if (!games.length) return;
  const first = r => { const c = (r.game.title || "").charAt(0).toUpperCase(); return c >= "A" && c <= "Z" ? c : "#"; };
  const letters = [];
  for (const [r, i] of games) if (!letters.length || letters[letters.length - 1][0] !== first(r)) letters.push([first(r), i]);
  const cur = row();
  const here = cur && cur.kind === "game" ? first(cur) : null;
  let k = Math.max(0, letters.findIndex(([c]) => c === here));
  k = Math.max(0, Math.min(letters.length - 1, k + dir));
  S.at = letters[k][1];
  letter(letters[k][0]);
  draw();
}

async function toggleFavourite() {
  const g = game();
  if (!g) return;
  g.favourite = await fliperos.favourite(g.id, !g.favourite);
  toast(g.favourite ? "ADDED TO FAVOURITES" : "REMOVED FROM FAVOURITES");
  build(g.id);                 // the FAVOURITES group follows
  draw();
}

function nextView() {
  const g = game();
  S.view = VIEWS[(VIEWS.indexOf(S.view) + 1) % VIEWS.length];
  build(g && g.id);
  saveSettings({ view: S.view });
  toast(VIEW_NAMES[S.view]);
  draw();
}

// ── The Tab menu ────────────────────────────────────────────────────
// fliperos.menu.open() is the FliperOS menu, the same in every theme. This
// theme adds its lines to THEME OPTIONS: the view, the transition between
// systems, the background, the colours, the system logos (this theme's own
// or FliperOS's), and three windows of its own.

async function openMenu() {
  stopVideo();
  const g = game();
  const names = list => list.map(v => [v, up(v)]);
  const r = await fliperos.menu.open({
    game: g,
    options: [
      { key: "view", label: "VIEW", values: VIEWS.map(v => [v, VIEW_NAMES[v]]), value: S.view },
      { key: "transition", label: "TRANSITION", values: TRANSITIONS.map(t => [t, TRANSITION_NAMES[t]]), value: S.settings.transition || "slide" },
      { key: "background", label: "BACKGROUND", values: names(BACKGROUNDS), value: document.body.dataset.background },
      { key: "colors", label: "COLORS", values: names(COLORS), value: document.body.dataset.colors },
      { key: "logos", label: "LOGOS", values: [["own", "THEME"], ["fliperos", "CLASSIC"]], value: S.settings.logos || "own" },
      { key: "info", label: "GAME INFO", action: true },
      { key: "cheevos", label: "ACHIEVEMENTS", action: true },
      { key: "controls", label: "CONTROLS", action: true },
    ],
    // Each change at once: the page behind the menu follows it.
    onOption(key, value) {
      if (key === "view") { S.view = value; build(g && g.id); }
      saveSettings({ [key]: value });
      applyLook();
      draw();
    },
  });
  if (!r) return;
  // The games changed (hidden, renamed, deleted, classified) or the
  // Frontend options did (SHOW CLONES, Group by folder).
  if (r.refresh) await openSystem(S.cat, r.keep ? (S.all.find(x => x.name === r.keep) || {}).id : g && g.id, S.at);
  else if (r.frontend && ("clones" in r.frontend || "folders" in r.frontend)) build(g && g.id);
  if (r.say) notice(r.say[0], r.say[1]);
  draw();
  if (r.action === "info") openPage(g);
  else if (r.action === "cheevos") openAchievements(g);
  else if (r.action === "controls") openControls();
}

// ── The buttons ─────────────────────────────────────────────────────

function listAct(a, ev) {
  const r = row();
  switch (a) {
    case "up":
    case "down": {
      const dir = a === "up" ? -1 : 1;
      if (S.view === "list" && ev.repeat && ev.held > LETTERS_AFTER) { jumpLetter(dir); fliperos.sound("move"); }
      else { move(dir * lineStep(), !ev.repeat); fliperos.sound("move"); }
      break;
    }
    case "left":
    case "right": {
      const step = a === "left" ? -1 : 1;
      if (S.view === "tiles") {
        // On the grid: sideways inside a row; from its edge, the next system.
        const cols = tilesOnScreen()[0], col = S.at % cols;
        const edge = (step < 0 && col === 0) || (step > 0 && (col === cols - 1 || S.at === S.rows.length - 1));
        if (!edge) { move(step, false); fliperos.sound("move"); break; }
      }
      fliperos.sound("move");
      switchSystem(step, draw);
      break;
    }
    case "b3": fliperos.sound("move"); move(-page(), false); break;
    case "b6": fliperos.sound("move"); move(page(), false); break;
    case "b1":
      fliperos.sound("enter");
      if (toggleRow()) draw();
      else if (r && r.kind === "game" && S.view !== "list" && r.clones.length) openVersions(r);
      else openGameMenu(game());
      break;
    case "b2":
      if (closeOne()) { fliperos.sound("back"); draw(); }
      // Commercial mode (a kiosk): the customer's B2 does not leave the frontend.
      else if (!(S.boot && S.boot.commercial)) { fliperos.sound("alert"); openAsk(); }
      break;
    case "esc":
      // The operator's keyboard leaves even in commercial mode.
      fliperos.sound("alert");
      openAsk();
      break;
    case "b4": fliperos.sound("enter"); toggleFavourite(); break;
    case "b5": fliperos.sound("enter"); openFilters(); break;
    case "start": fliperos.sound("enter"); nextView(); break;
    case "tab": fliperos.sound("enter"); openMenu(); break;
  }
}

// ev.repeat is true while a direction is held (faster and faster); ev.held
// says for how long. Other buttons come once.
fliperos.input.on(ev => {
  if (ev.type !== "press") return;
  const a = ev.action;
  S.lastInput = now();
  // Attract mode was running: back to where the person was; the button still counts.
  attractStop(draw);
  // A FliperOS screen open: on the cabinet its buttons never come here; in a
  // PC browser (fliperos.input.press), they go to it.
  if (S.flow) { fliperos.flow.act(a); return; }
  if (S.box) {
    if (!ev.repeat || S.box === "filters" || S.box === "page") boxAct(a);
    return;
  }
  if (picking()) {
    // The system banner is up: left/right keep going, B1 opens it now, B2
    // goes back; another button opens it and does what it does.
    if (a === "left" || a === "right") { fliperos.sound("move"); switchSystem(a === "right" ? 1 : -1, draw); return; }
    if (a === "b2") { fliperos.sound("back"); cancelPick(); return; }
    if (a === "down" && S.devices.length) { cancelPick(); fliperos.sound("enter"); openDrives(); return; }
    pickSystem(draw).then(() => { if (a !== "b1") listAct(a, ev); });
    if (a === "b1") fliperos.sound("enter");
    return;
  }
  listAct(a, ev);
});

// ── What FliperOS tells the page ────────────────────────────────────

// What to come back to after a game (the page closes while it runs).
fliperos.state.provider = () => ({
  cat: category() && category().key,
  id: game() && game().id,
  groups: [...S.groups],
  open: [...S.open],
});

// A message (a theme installed, the lists being updated...), for its seconds.
fliperos.on("notice", m => notice(m.text, m.seconds));
// The games changed (new ROMs, a scrape): read them again, on the same game.
fliperos.on("library", async () => {
  const c = category(), g = game();
  await loadSystems();
  await openSystem(Math.max(0, S.cats.findIndex(x => c && x.key === c.key)), g && g.id);
  draw();
});
// The auto scrape brought art for these games: draw again.
fliperos.on("art", ev => { if (game() && (ev.items || []).includes(game().id)) draw(); });
// A game's scrape ended (Tab > Scrape this game, or the auto one).
fliperos.on("scraped", ev => {
  scraped(ev.id);
  if (!ev.auto) notice(ev.files ? ev.files + " FILES" : "NOTHING FOUND");
  if (game() && game().id === ev.id && (ev.files || ev.more)) openSystem(S.cat, ev.id).then(draw);
});
// Commercial mode: a coin, the time left, or a game asked without time.
fliperos.on("credit", ev => {
  S.creditUntil = Date.now() / 1000 + (ev.left || 0);
  if (ev.nag) { toast("INSERT COIN"); fliperos.buzz("error").catch(() => {}); }
  else if (ev.coin) toast("+ COIN");
  drawCredit();
});
// Playing with other cabinets: the network changed (a cable, a cabinet, a
// party opened or closed). The list's ON THE NETWORK and marks follow.
fliperos.on("parties", async ev => {
  const others = S.net && S.net.others;
  S.net = ev;
  if (ev.others !== others) await refreshMarks();
  if (!S.box) { const g = game(); build(g && g.id); draw(); }
});
// A disc went in or out, a cartridge reader was plugged.
fliperos.on("media", ev => { S.devices = ev.devices || []; });
// A FliperOS screen opened, changed or closed: while open, the buttons are
// FliperOS's (no input comes here); this page only shows it.
fliperos.on("flow", ev => drawFlow(ev.screen));
// A new track of the music started.
fliperos.on("music", ev => { if (ev.title) musicBar(ev.title); });
// Errors of this page go to /opt/fliperos/logs/fliperos-ui.log.
window.addEventListener("unhandledrejection", e => fliperos.log("esqueleto: " + (e.reason && e.reason.message)));

// Every second: attract mode, the coin time, "TIME IS UP".
let paid = false;
function tick() {
  attractTick(draw);
  drawCredit();
  const nowPaid = !!(S.boot && S.boot.commercial) && S.creditUntil > Date.now() / 1000;
  if (paid && !nowPaid) toast("TIME IS UP - INSERT COIN", 3);
  paid = nowPaid;
}

// ── Start ───────────────────────────────────────────────────────────

fliperos.start().then(async boot => {
  S.boot = boot;
  // This theme's options (Tab > Theme options), kept by FliperOS.
  S.settings = Object.assign({}, (boot.theme && boot.theme.settings) || {});
  S.view = VIEWS.includes(S.settings.view) ? S.settings.view : "list";
  S.filterBy = S.settings.filters && typeof S.settings.filters === "object" ? S.settings.filters : {};
  S.ctrlBy = S.settings.ctrls && typeof S.settings.ctrls === "object" ? S.settings.ctrls : {};
  applyLook();
  S.creditUntil = Date.now() / 1000 + (boot.credit || 0);
  S.lastInput = now();
  // Coming back from a game (boot.returned): where it was (boot.state).
  const saved = boot.state || {};
  if (boot.returned) {
    (saved.groups || []).forEach(k => S.groups.add(k));
  }
  await loadSystems();
  const keepCat = (boot.returned && saved.cat) || S.settings.system || (boot.frontend && boot.frontend.category);
  const keepId = (boot.returned && boot.returned.id) || saved.id || S.settings.game;
  S.net = boot.link || null;
  S.devices = boot.media || [];
  S.radar = boot.radar || null;
  // The SONAR: its state, and the gloves (js/link.js) asked again when it is
  // turned on or off; lit and players come in every radar event.
  S.onOnline = () => { if (!S.box) draw(); };
  fliperos.on("radar", st => {
    const was = S.radar && S.radar.on;
    S.radar = st;
    if (!!st.on !== !!was) refreshOnline().then(S.onOnline).catch(() => {});
    else S.onOnline();
  });
  await openSystem(Math.max(0, S.cats.findIndex(c => c.key === keepCat)), keepId);
  await refreshMarks();
  drawFlow(boot.flow);
  if (boot.returned) { (saved.open || []).forEach(n => S.open.add(n)); build(keepId); }
  draw();
  const c = category();
  if (c) fliperos.marquee("logo", { name: c.name, before: "", step: 1 }).catch(() => {});
  if (boot.returned && boot.returned.message) notice(boot.returned.message);
  // The first screen is drawn: FliperOS stops waiting (without this, in 8 s
  // it opens the default theme instead).
  // (FliperOS asks "TURN ON THE SONAR?" by itself after this and shows its
  // notice bar, the same in every theme. This theme also has a SONAR toggle,
  // the SONAR: ON/OFF line in the game menu: boxes.js, fliperos.sonar.set.
  // With it, fliperos.sonar.startup = false here would leave out the question;
  // Esqueleto keeps it.)
  fliperos.ready();
  // The controls guide, the first time the frontend opens (not after a game),
  // once the intro video is over (fliperos.intro.play(): the same video ready()
  // started; at once without one). The SONAR's question waits for the guide
  // to close: first the video, then the guide, then the question.
  if (boot.first && !boot.returned) fliperos.sonar.after(fliperos.intro.play().then(openControls));
  setInterval(tick, 1000);
  // Where the person is, for the next time (this theme's own settings).
  setInterval(() => {
    const g = game(), cc = category();
    if (cc && (cc.key !== S.settings.system || (g && g.id !== S.settings.game))) saveSettings({ system: cc.key, game: g ? g.id : "" });
  }, 5000);
}).catch(e => {
  $("info").textContent = "ERROR: " + e.message;
  fliperos.log("esqueleto: " + e.message);
  fliperos.ready();
});

