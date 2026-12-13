/*
 * side.js: the game's details, beside the picture (LIST) and over it
 * (SHOWCASE): the picture or the video, the game's logo, its title, year and
 * maker, the tags (genre, players, control, buttons, trophies, each with
 * this theme's icon), the synopsis scrolling up, and the note while its art
 * is being looked for.
 *
 * SDK: library.image / video (from the memory window, js/views.js),
 * library.media (logo), library.game (the history), library.cheevos (the
 * trophies), library.scrape (the missing art), boot.sounds (the volume of
 * the preview and PAUSE MUSIC), music.hold.
 */
import { S, $, el, up, game, runIfLong } from "./state.js";
import { gameTags } from "./catalog.js";
import { onlineOf } from "./link.js";

const VIDEO_AFTER = 1000;     // ms on a game before its video starts
const AUTO_SCRAPE = 2000;     // ms resting on a game before its missing art is looked for

const texts = new Map();      // id -> the history (asked once)
const cheevos = new Map();    // id -> {have, total} (asked once; again later while FliperOS looks)
export const scraping = new Set();   // ids whose art is being looked for

let videoTimer = 0, restTimer = 0, playing = null;

// The picture of a game: the first of kinds it has (snap, else box, else its
// title screen), the one the window has ready.
export function picture(g, kinds) {
  if (!g) return null;
  const kind = (kinds || ["snap", "box", "title"]).find(k => fliperos.library.media(g, k));
  return kind ? fliperos.library.image(g, kind) : null;
}

// The placeholder: what a picture box shows for a game without a picture,
// or when its file does not open (a broken download, a page saved as .png).
// A video here (WebM loops on its own, without sound); a picture works the
// same: name a .png, .gif, .jpg or .webp instead.
export const PLACEHOLDER = "../placeholder/no-picture.webm";

function placeholder() {
  const isVideo = /\.(webm|mp4)$/i.test(PLACEHOLDER);
  const p = el(isVideo ? "video" : "img", "placeholder");
  if (isVideo) { p.muted = true; p.loop = true; p.playsInline = true; }
  p.src = PLACEHOLDER;
  return p;
}

// A picture box (holder, its img): the game's picture (from picture()), else
// the placeholder, also when the picture's file does not open.
export function showPicture(holder, img, pic) {
  let ph = holder.querySelector(".placeholder");
  const empty = on => {
    if (on && !ph) { ph = placeholder(); holder.insertBefore(ph, holder.firstChild); }
    img.hidden = on;
    if (!ph) return;
    ph.hidden = !on;
    if (ph.play) { if (on) ph.play().catch(() => {}); else ph.pause(); }
  };
  img.onerror = () => empty(true);
  const broken = pic && pic.complete && !pic.naturalWidth;   // the window already tried it
  if (pic && !broken) { img.src = pic.src; empty(false); }
  else { img.removeAttribute("src"); empty(true); }
}

// A small picture (a tile, the shelf): on error the game's name in its place.
export function smallPicture(holder, pic, name) {
  const card = () => el("b", null, name);
  if (!pic || (pic.complete && !pic.naturalWidth)) return holder.appendChild(card());
  const img = el("img");
  img.onerror = () => img.replaceWith(card());
  img.src = pic.src;
  holder.appendChild(img);
}

// The trophies of a game (fliperos.library.cheevos), asked once; while
// FliperOS is still looking, asked again a little later.
function trophies(g) {
  const c = cheevos.get(g.id);
  if (c) return c.have != null ? c : null;
  cheevos.set(g.id, { have: null });
  fliperos.library.cheevos(g.id).then(r => {
    if (r && r.have != null) cheevos.set(g.id, r);
    else setTimeout(() => cheevos.delete(g.id), 4000);
    if (game() === g) drawSide();
  }).catch(() => {});
  return null;
}

// The tags of a game (js/catalog.js TAGS), each with its icon. only: the
// ids to show (SHOWCASE shows fewer). rows: two lines instead of a heap,
// the game's own tags and then the person's (YOU), each line running
// sideways when it is longer than the panel; the synopsis keeps the rest.
const YOU = ["favourite", "recent", "played", "time", "trophies", "video", "history"];

function chip(t, tag) {
  const c = el(tag, "tag tag-" + t.id);
  const img = el("img");
  img.src = "../icons/" + t.icon + ".svg";
  img.alt = "";
  c.append(img, t.text);
  return c;
}

export function fillTags(list, g, only, rows) {
  list.textContent = "";
  const tags = gameTags(g, { recent: S.recent, cheevos: trophies, online: onlineOf }, only);
  if (!rows) {
    for (const t of tags) list.appendChild(chip(t, "li"));
    return;
  }
  for (const part of [tags.filter(t => !YOU.includes(t.id)), tags.filter(t => YOU.includes(t.id))]) {
    if (!part.length) continue;
    const li = el("li", "tag-row"), span = el("span");
    for (const t of part) span.appendChild(chip(t, "b"));
    li.appendChild(span);
    list.appendChild(li);
    runIfLong(li, span);
  }
}

// The synopsis: the history FliperOS has saved (library.game().text).
function synopsis(g) {
  const box = $("synopsis"), p = box.querySelector("p");
  const text = texts.get(g.id);
  if (text == null) {
    texts.set(g.id, "");
    fliperos.library.game(g.id).then(d => { texts.set(g.id, (d && d.text) || ""); if (game() === g) synopsis(g); }).catch(() => {});
  }
  p.textContent = text || "";
  // Longer than the box: it scrolls up slowly, and starts again (style.css).
  p.classList.remove("roll");
  const over = p.scrollHeight - box.clientHeight;
  if (over > 4) {
    p.style.setProperty("--roll-by", -over + "px");
    p.style.setProperty("--roll-time", Math.max(6, over / 6) + "s");
    void p.offsetWidth;
    p.classList.add("roll");
  }
}

export function drawSide() {
  const g = game();
  showPicture($("snap"), $("snap").querySelector("img:not(.placeholder)"), picture(g));
  const logo = $("game-logo");
  const logoUrl = g && fliperos.library.media(g, "logo");
  logo.hidden = !logoUrl;
  if (logoUrl) logo.src = logoUrl;
  const title = $("game-title"), span = title.querySelector("span");
  span.textContent = g ? up(g.title) : "";
  title.hidden = !!logoUrl || !g;
  if (g && !logoUrl) runIfLong(title, span);
  if (g) fillTags($("tags"), g, null, true); else $("tags").textContent = "";
  if (g) synopsis(g); else $("synopsis").querySelector("p").textContent = "";
  $("looking").hidden = !(g && scraping.has(g.id));
}

// ── The video and the auto scrape (after resting on the game) ───────

// Where the video plays: the picture box of LIST, the chosen tile, or the
// SHOWCASE background (js/views.js says which).
export function video(holder) {
  clearTimeout(videoTimer);
  stopVideo();
  const g = game();
  if (!holder || !g || !fliperos.library.media(g, "preview")) return;
  videoTimer = setTimeout(() => {
    const v = fliperos.library.video(g);     // already loading: the memory window has it
    if (!v || game() !== g || S.box) return;
    const sounds = (S.boot && S.boot.sounds) || {};
    v.currentTime = 0;
    v.muted = false;
    v.volume = Math.max(0, Math.min(1, (sounds.preview_volume == null ? 100 : sounds.preview_volume) / 100));
    holder.appendChild(v);
    playing = v;
    v.play().then(() => {
      // PAUSE MUSIC (Frontend sounds): the music waits while a video with sound plays.
      if (sounds.music_pause && v.volume > 0) fliperos.music.hold(true);
    }).catch(() => {});
  }, VIDEO_AFTER);
}

export function stopVideo() {
  clearTimeout(videoTimer);
  const v = playing;
  if (!v) return;
  playing = null;
  v.pause();
  v.muted = true;
  v.remove();                 // the memory window lets it go when it leaves the window
  fliperos.music.hold(false);
}

// Resting on a game: its missing art is looked for (FliperOS decides: only
// what is missing, and not again for 30 days). The "scraped" event ends it.
export function rest() {
  clearTimeout(restTimer);
  const g = game();
  if (!g) return;
  restTimer = setTimeout(() => {
    if (game() !== g || S.box) return;
    fliperos.library.scrape(g.id, true).then(started => {
      if (started) { scraping.add(g.id); if (game() === g) $("looking").hidden = false; }
    }).catch(() => {});
  }, AUTO_SCRAPE);
}

export function scraped(id) {
  scraping.delete(id);
  texts.delete(id);
  if (game() && game().id === id) $("looking").hidden = true;
}
