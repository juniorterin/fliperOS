/*
 * catalog.js: what Esqueleto knows how to show about systems, games and
 * the companies that made them, all drawn its own way. Three parts:
 *
 *   SYSTEMS     the kind of each system (from what FliperOS knows about it,
 *               categories()[i].system) and this theme's logo for it: an
 *               emblem for the kind (icons/sys-*.svg), a colour of the
 *               system's own, its name; and a line "SEGA - 1998 - CRT".
 *   TAGS        every tag a game can carry (genre, players, control, region,
 *               trophies...): a table, one line per tag, each saying where
 *               its text comes from and which icon it has (icons/*.svg).
 *   DEVELOPERS  a logo of this theme's own for each company (a monogram in a
 *               shape and a colour that belong to its name), for the footer.
 *
 * Nothing here copies anyone's logo: the emblems are drawn for this theme
 * (tools/themes/esqueleto-art.py), and the companies' and systems' logos are
 * made from their names. README.md "Tags, systems and developers" explains
 * each part and how to change it.
 */
import { el, up } from "./state.js";

// ── SYSTEMS ─────────────────────────────────────────────────────────
//
// FliperOS tells every theme what it knows of each system, in
// categories()[i].system (null for a group of your own games):
//   type        arcade, console, computer, handheld, pinball, collection, other
//   maker       who made the hardware ("Sega", "Various" for collections)
//   year        when it came out (null when unknown)
//   label       its full name ("Naomi", "Super Nintendo Entertainment System")
//   short       a short code ("SNES")
//   display     crt or lcd
//   resolution  [width, height] of its picture, when known
//   vertical    a vertical screen
//   media       rom (cartridges, boards), disc, folder, file
//   control     its usual control ("joystick (8-way)", "lightgun")
//   controllers how many controllers it takes
//
// systemKind() turns that (and the folder's key) into one of this theme's
// kinds, each with its emblem, icons/sys-KIND.svg:

export const KINDS = {
  cabinet: "an arcade collection: MAME, FBNeo, HBMAME, the Arcade list",
  board: "an arcade board: Naomi, Atomiswave, Model 2, Model 3, Chihiro, System 2x6, Hikaru",
  console: "a home console on cartridges or chips",
  disc: "a home console on discs: PlayStation, Saturn, Dreamcast, GameCube",
  handheld: "a handheld: Game Boy, Game Gear, PSP",
  computer: "a home computer: C64, Amiga, MSX, DOS",
  pinball: "a pinball table",
  pc: "PC games (Windows, through Wine): the Game Packages",
  engine: "games made with an engine: OpenBOR, ScummVM, PICO-8",
  group: "a group of your own games, or anything else",
};

// The arcade folders that hold many boards (MAME and the like): a cabinet.
const COLLECTIONS = /^(@arcade|mame|hbmame|fbneo|fba|groovymame|neogeo|retroarch\/(fbneo|mame.*|fbalpha.*))$/i;
const ENGINES = /openbor|scummvm|pico.?8|tic.?80|lutro|love|easyrpg|solarus|ikemen|mugen/i;
const PC = /windows|wine|^pc$|pcgames|steam|custom\/pc/i;

// Your own choices for some systems, by the folder's key: a kind, a hue, a
// name for the logo. Empty here; for example:
//   naomi: { kind: "board", hue: 210 },
//   "custom/Racing": { kind: "pc", name: "RACING PC" },
export const SYSTEM_OVERRIDES = {
};

export function systemKind(c) {
  if (!c) return "group";
  const own = SYSTEM_OVERRIDES[c.key];
  if (own && own.kind) return own.kind;
  const key = String(c.key || "").toLowerCase();
  const s = c.system || {};
  if (ENGINES.test(key) || ENGINES.test(c.name || "")) return "engine";
  if (PC.test(key)) return "pc";
  if (s.type === "arcade" || c.arcade) return COLLECTIONS.test(key) || s.maker === "Various" ? "cabinet" : "board";
  if (s.type === "pinball") return "pinball";
  if (s.type === "handheld") return "handheld";
  if (s.type === "computer") return "computer";
  if (s.type === "console") return s.media === "disc" ? "disc" : "console";
  return "group";
}

// A hue (0-359) of the system's own, the same every time (from its key).
export const hueOf = text => {
  let h = 7;
  for (const ch of String(text || "")) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return h % 360;
};
export const systemHue = c => {
  const own = c && SYSTEM_OVERRIDES[c.key];
  return own && own.hue != null ? own.hue : hueOf(c && c.key);
};

// This theme's logo for a system: the emblem of its kind, in its colour,
// and its name (style.css .badge paints it).
export function systemBadge(c, holder, logos) {
  holder.textContent = "";
  if (!c) return holder;
  holder.style.setProperty("--hue", systemHue(c));
  holder.dataset.kind = systemKind(c);
  const own = SYSTEM_OVERRIDES[c.key];
  const word = el("span", "word", up(own && own.name ? own.name : c.name));
  if (logos === "fliperos") {
    // Theme options > LOGOS > CLASSIC: the pictures FliperOS draws for the
    // system (fliperos.library.systemIcon, its emulator's icon, and
    // systemLogo, its written logo), the word if the logo does not load.
    const icon = fliperos.library.systemIcon(c);
    if (icon) { const i = el("img", "icon"); i.src = icon; i.alt = ""; holder.appendChild(i); }
    const logo = el("img", "written");
    logo.alt = "";
    logo.onerror = () => logo.replaceWith(word);
    logo.src = fliperos.library.systemLogo(c);
    holder.appendChild(logo);
    return holder;
  }
  const emblem = el("i", "emblem");
  emblem.style.setProperty("--emblem", "url(../icons/sys-" + systemKind(c) + ".svg)");
  holder.append(emblem, word);
  return holder;
}

// "SEGA - 1998 - NAOMI" (the banner): who made it, when, and its full name
// when it is not the name already on screen.
export function systemLine(c) {
  const s = (c && c.system) || {};
  const parts = [s.maker && s.maker !== "Various" ? s.maker : "", s.year || ""];
  // The label only when it says something the name does not ("Hikaru"
  // under ODIN, but not "Chihiro" under SEGA CHIHIRO).
  if (s.label && !up(c.name).includes(up(s.label))) parts.push(s.label);
  // The emulator that opens its games (RETROARCH SNES9X, GROOVYMAME) and,
  // for one whose games are recompiled to native code, RECOMP.
  const emu = c && c.emulator;
  if (emu) parts.push(emu.name + (emu.core ? " " + emu.core : ""));
  if (c && c.recomp) parts.push("RECOMP");
  return up(parts.filter(Boolean).join(" - "));
}

// ── TAGS ────────────────────────────────────────────────────────────
//
// Every tag a game can show, in the order they appear. A line is
//   id     its name (style.css can colour it: .tag-ID)
//   icon   its picture, icons/ICON.svg (or a function of the game)
//   text   (game, ctx) -> its text, or null when the game has none
// ctx gives what is not in the game itself: ctx.recent (the ids of the last
// games played), ctx.cheevos(game) ({have, total} or null) and
// ctx.online(game) (the SONAR's glove: {lit, players} or null, js/link.js).
// The game's fields come from fliperos.library.games(): title, name (the
// file), year, manufacturer, players, category, cloneof, buttons, control,
// rotation, folder, series, status, favourite, played, playtime (seconds),
// art (letters of what it has: s snap, b box, l logo, m marquee, d dmd,
// v video, t text).
// Add a tag: a line here and, if it has a new picture, a drawing in
// tools/themes/esqueleto-art.py.

// The region, from the parentheses of the title or the file: "(Japan)",
// "(World 910522)", "(USA, Europe)".
const REGIONS = [["world", "WORLD"], ["japan", "JAPAN"], ["usa", "USA"], ["us", "USA"], ["europe", "EUROPE"],
  ["euro", "EUROPE"], ["brazil", "BRAZIL"], ["asia", "ASIA"], ["korea", "KOREA"], ["taiwan", "TAIWAN"],
  ["hong kong", "HONG KONG"], ["china", "CHINA"], ["spain", "SPAIN"], ["france", "FRANCE"], ["germany", "GERMANY"],
  ["italy", "ITALY"], ["uk", "UK"], ["australia", "AUSTRALIA"], ["canada", "CANADA"], ["mexico", "MEXICO"],
  // the short codes of the ROM sets ("(JP)", "(U)", "(E)", "(W)")
  ["jp", "JAPAN"], ["jpn", "JAPAN"], ["j", "JAPAN"], ["u", "USA"], ["eu", "EUROPE"], ["eur", "EUROPE"], ["e", "EUROPE"],
  ["w", "WORLD"], ["br", "BRAZIL"], ["b", "BRAZIL"], ["kr", "KOREA"], ["k", "KOREA"], ["as", "ASIA"], ["hk", "HONG KONG"],
  ["tw", "TAIWAN"], ["cn", "CHINA"], ["ch", "CHINA"]];
export function region(g) {
  const found = [];
  const text = ((g.title || "") + " " + (g.name || "")).toLowerCase();
  for (const m of text.matchAll(/\(([^)]*)\)/g)) {
    for (const part of m[1].split(/[,/]/)) {
      const word = part.trim().split(/\s+\d/)[0];
      const hit = REGIONS.find(([k]) => word === k || word.startsWith(k + " "));
      if (hit && !found.includes(hit[1])) found.push(hit[1]);
    }
  }
  return found.length ? found.join(" / ") : null;
}

const hours = s => (s >= 3600 ? Math.floor(s / 3600) + "H " : "") + Math.max(1, Math.round((s % 3600) / 60)) + "MIN";
const STATUS = { good: ["good", "WORKS WELL"], imperfect: ["warning", "IMPERFECT"], preliminary: ["warning", "PRELIMINARY"],
  protection: ["warning", "PROTECTED"] };

export const TAGS = [
  { id: "genre", icon: "genre", text: g => (g.category ? up(g.category.split("/")[0].trim()) : null) },
  { id: "subgenre", icon: "genre", text: g => (g.category && g.category.includes("/") ? up(g.category.split("/").slice(1).join(" / ").trim()) : null) },
  { id: "players", icon: "players", text: g => (g.players ? up(g.players) : null) },
  { id: "lightgun", icon: "lightgun", text: g => (/gun/i.test(g.control || "") ? "LIGHTGUN" : null) },
  { id: "control", icon: "control", text: g => (g.control && !/gun/i.test(g.control) ? up(g.control) : null) },
  { id: "buttons", icon: "buttons", text: g => (g.buttons ? g.buttons + (g.buttons === "1" ? " BUTTON" : " BUTTONS") : null) },
  { id: "vertical", icon: "vertical", text: g => (/^(90|270)$/.test(String(g.rotation || "")) ? "VERTICAL" : null) },
  { id: "series", icon: "series", text: g => (g.series ? up(g.series) : null) },
  { id: "status", icon: g => (STATUS[String(g.status || "").toLowerCase()] || ["warning"])[0],
    text: g => { const s = STATUS[String(g.status || "").toLowerCase()]; return s ? s[1] : g.status ? up(g.status) : null; } },
  { id: "region", icon: "region", text: g => region(g) },
  { id: "clone", icon: "clone", text: g => (g.cloneof ? "CLONE OF " + up(g.cloneof) : null) },
  { id: "folder", icon: "folder", text: g => (g.folder ? up(g.folder) : null) },
  { id: "favourite", icon: "heart", text: g => (g.favourite ? "FAVOURITE" : null) },
  { id: "recent", icon: "recent", text: (g, ctx) => (ctx.recent.includes(g.id) ? "RECENT" : null) },
  { id: "played", icon: "played", text: g => (g.played ? "PLAYED " + g.played + "X" : null) },
  { id: "time", icon: "time", text: g => (g.playtime > 30 ? hours(g.playtime) : null) },
  { id: "trophies", icon: "cheevos", text: (g, ctx) => { const c = ctx.cheevos(g); return c && c.total ? c.have + "/" + c.total : null; } },
  // The SONAR's glove (fliperos.sonar.marks, with the SONAR on): how many play it online now.
  { id: "online", icon: "glove", text: (g, ctx) => { const o = ctx.online ? ctx.online(g) : null;
    return !o ? null : o.lit ? o.players + " PLAYING ONLINE" : "PLAYS ONLINE"; } },
  // A live score on the DMD (an ArcadeDMD scene: the game's dmd field).
  { id: "dmd", icon: "dmd", text: g => (g.dmd ? "DMD SCORE" : null) },
  { id: "video", icon: "video", text: g => ((g.art || "").includes("v") ? "VIDEO" : null) },
  { id: "history", icon: "text", text: g => ((g.art || "").includes("t") ? "HISTORY" : null) },
];

// The tags a game has: [{id, icon, text}], in TAGS order. only: the ids to
// keep (a view with little room shows fewer).
export function gameTags(g, ctx, only) {
  const out = [];
  for (const t of TAGS) {
    if (only && !only.includes(t.id)) continue;
    const text = t.text(g, ctx);
    if (text) out.push({ id: t.id, icon: typeof t.icon === "function" ? t.icon(g) : t.icon, text });
  }
  return out;
}

// ── DEVELOPERS ──────────────────────────────────────────────────────
//
// A logo of this theme's own for each company, made from its name: its
// initials (ARC SYSTEM WORKS -> ASW; one word: its first two letters) in
// one of five shapes, in a colour of its own; the same name always gives
// the same logo. "Capcom / Sega" are two companies: two logos.
// A company with a short name of its own (the way people write it) goes in
// MONOGRAMS; anything else is made from the name.

export const MONOGRAMS = { "SNK": "SNK", "SEGA": "SG", "NAMCO": "NC", "KONAMI": "KN", "CAPCOM": "CP", "TAITO": "TT",
  "IREM": "IR", "DATA EAST": "DE", "NINTENDO": "NT", "ATARI": "AT", "MIDWAY": "MW", "WILLIAMS": "WL", "SAMMY": "SM",
  "TECMO": "TC", "JALECO": "JL", "TOAPLAN": "TP", "PSIKYO": "PK", "CAVE": "CV", "VIDEO SYSTEM": "VS", "NICHIBUTSU": "NB" };
const SHAPES = ["circle", "shield", "diamond", "hex", "square"];
// Words that are not the name: "Capcom Co., Ltd." is Capcom.
const NOISE = /\b(co|ltd|inc|corp|corporation|company|limited|gmbh|s\.?a|srl|llc|games?|entertainment|software|soft|interactive|enterprises?|industries)\b\.?/gi;

export function makers(text) {
  // ("Capcom Co., Ltd." has a comma, but "Ltd." is not a company: a part
  // that is only such words is dropped)
  const real = m => m.replace(NOISE, "").replace(/[^A-Za-z0-9]/g, "").length > 0;
  return String(text || "").split(/\s*(?:\/|,|&|\band\b|\+)\s*/i).map(m => m.replace(/\(.*?\)|\?/g, "").trim())
    .filter(m => m && real(m)).slice(0, 2);
}

export function monogram(name) {
  const clean = up(name).replace(NOISE, "").replace(/[^A-Z0-9 ]/g, " ").trim().replace(/\s+/g, " ");
  if (MONOGRAMS[clean]) return MONOGRAMS[clean];
  const words = clean.split(" ").filter(Boolean);
  if (!words.length) return "?";
  return words.length === 1 ? words[0].slice(0, 2) : words.slice(0, 3).map(w => w[0]).join("");
}

// The name to show: without "Co.", "Ltd.", "Corporation" and the like.
export const makerName = name => up(String(name).replace(NOISE, "").replace(/[\s.,]+$/, "").replace(/\s+/g, " ").trim()) || up(name);

export function makerBadge(name) {
  const shown = makerName(name);
  const box = el("span", "maker");
  box.style.setProperty("--hue", hueOf(shown));
  box.append(el("i", "mono shape-" + SHAPES[hueOf(shown + "#") % SHAPES.length], monogram(name)), el("span", "name", shown));
  return box;
}
