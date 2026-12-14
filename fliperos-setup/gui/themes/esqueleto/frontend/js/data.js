/*
 * data.js: the systems, the games and the rows of the list (the SDK's
 * fliperos.library), with the same rules as the FliperOS frontend:
 *
 *   - RECENT and FAVOURITES headers on top of the list (LIST view), opened
 *     and closed with button 1;
 *   - Group by folder (Tab > Frontend options): a header per folder;
 *   - SHOW CLONES (Tab > Frontend options): in LIST the clones sit under
 *     their parent, behind a [+]; in TILES and SHOWCASE the parent carries
 *     them (button 1 asks which version: js/boxes.js);
 *   - the filter and control type chosen per system (the B5 menu).
 *
 * A row is {kind: "head", key, label, count, open} or {kind: "game", game,
 * level (1: a clone under its parent), clones (a parent's), group (the
 * header it is in), folder}.
 */
import { S, wrap, category, frontend, up } from "./state.js";
import { partiesOf, refreshMarks, refreshOnline } from "./link.js";

let loading = 0;   // to drop the answer of a list that is no longer wanted

export async function loadSystems() {
  S.cats = (await fliperos.library.categories()).filter(c => c.count !== 0);
}

// Open system i, on the game keepId if it is there. keepAt: the row the
// cursor was on, for when that game left the list (deleted, hidden): the
// cursor stays there, on the game that came after it, not on the first one.
export async function openSystem(i, keepId, keepAt) {
  S.cat = wrap(i, S.cats.length);
  const c = category();
  const ticket = ++loading;
  if (!c) { S.all = []; build(); return; }
  // The filter menu of this system: only the filters and control types
  // that have games in it ("" is all the games).
  let menu = null;
  try { menu = await fliperos.library.filtersOf(c.key); } catch (e) { menu = null; }
  if (ticket !== loading) return;
  S.filters = [""].concat((menu && menu.present ? menu.present : []).filter(f => !/^all games$/i.test(f)));
  S.ctrls = [""].concat(menu && menu.ctrls ? menu.ctrls : []);
  S.filter = Math.max(0, S.filters.indexOf(S.filterBy[c.key] || ""));
  S.ctrl = Math.max(0, S.ctrls.indexOf(S.ctrlBy[c.key] || ""));
  let data;
  try { data = await fliperos.library.games(c.key, S.filters[S.filter], S.ctrls[S.ctrl]); } catch (e) { data = { items: [] }; }
  if (ticket !== loading) return;            // another system was chosen meanwhile
  S.all = data.items || [];
  S.recent = data.recent || [];
  S.open.clear();
  S.at = keepAt != null ? keepAt : 0;
  S.top = 0;
  build(keepId);
  // The link marks of the new system (js/link.js), without holding the list.
  refreshMarks().catch(() => {});
  // The SONAR's gloves of the new system (S.onOnline redraws: main.js).
  refreshOnline().then(() => { if (S.onOnline) S.onOnline(); }).catch(() => {});
}

// The rows of the screen, from S.all, the view and the Frontend options.
export function build(keepId) {
  const games = S.all;
  const list = S.view === "list";
  const showClones = frontend().clones !== false;
  const byFolder = !!frontend().folders && list;
  const keepRow = S.rows[S.at];
  const byName = new Map(games.map(g => [g.name, g]));
  const isClone = g => g.cloneof && g.cloneof !== g.name && byName.has(g.cloneof);
  const kids = new Map();
  for (const g of games) if (isClone(g)) {
    if (!kids.has(g.cloneof)) kids.set(g.cloneof, []);
    kids.get(g.cloneof).push(g);
  }
  const body = [], folders = new Map();
  for (const p of games) {
    if (isClone(p)) continue;
    const clones = showClones ? kids.get(p.name) || [] : [];
    let out = body;
    if (byFolder && p.folder) {
      if (!folders.has(p.folder)) folders.set(p.folder, []);
      out = folders.get(p.folder);
    }
    out.push({ kind: "game", game: p, level: 0, clones, folder: byFolder && p.folder ? "dir:" + p.folder : null });
    if (list && clones.length && S.open.has(p.name)) {
      for (const c of clones) out.push({ kind: "game", game: c, level: 1, clones: [], parent: p, folder: byFolder && p.folder ? "dir:" + p.folder : null });
    }
  }
  const rows = [];
  if (list) {
    // ON THE NETWORK: the games other cabinets play now (js/link.js). Open
    // from the start: button 1 on one opens its menu, with JOIN.
    const playing = games.filter(g => partiesOf(g).length);
    if (playing.length) {
      rows.push({ kind: "head", key: "net", label: "ON THE NETWORK", count: playing.length, open: !S.groups.has("net-closed") });
      if (!S.groups.has("net-closed")) playing.forEach(g => rows.push({ kind: "game", game: g, level: 0, clones: [], group: "net" }));
    }
    // RECENT and FAVOURITES: a header, and its games when open.
    const groups = [["recent", "RECENT", S.recent.map(id => games.find(g => g.id === id)).filter(Boolean)],
      ["fav", "FAVOURITES", games.filter(g => g.favourite)]];
    for (const [key, label, items] of groups) {
      if (!items.length) continue;
      rows.push({ kind: "head", key, label, count: items.length, open: S.groups.has(key) });
      if (S.groups.has(key)) items.forEach(g => rows.push({ kind: "game", game: g, level: 0, clones: [], group: key }));
    }
    // The folders (Group by folder), before the loose games.
    [...folders.keys()].sort((a, b) => a.localeCompare(b, undefined, { sensitivity: "base" })).forEach(name => {
      const key = "dir:" + name, items = folders.get(name);
      rows.push({ kind: "head", key, label: up(name), count: items.filter(r => !r.level).length, open: S.groups.has(key) });
      if (S.groups.has(key)) rows.push(...items);
    });
  }
  rows.push(...body);
  S.rows = rows;
  // The cursor: on the same game (its own row, not its copy in RECENT), or
  // the folder and the parent open to show it.
  if (keepId) {
    let i = rows.findIndex(r => r.kind === "game" && r.game.id === keepId && (!r.group || (keepRow && keepRow.group === r.group)));
    if (i < 0) {
      const g = games.find(x => x.id === keepId);
      if (g && byFolder) {
        const owner = isClone(g) ? byName.get(g.cloneof) : g;
        const key = owner && owner.folder ? "dir:" + owner.folder : null;
        if (key && !S.groups.has(key)) { S.groups.add(key); return build(keepId); }
      }
      if (g && isClone(g) && list && showClones && !S.open.has(g.cloneof)) { S.open.add(g.cloneof); return build(keepId); }
      if (g && isClone(g)) i = rows.findIndex(r => r.kind === "game" && r.game.name === g.cloneof);
    }
    if (i >= 0) S.at = i;
  }
  S.at = Math.max(0, Math.min(S.at, rows.length - 1));
}

// Button 1 on a header or a parent: open or close it. True when it did.
export function toggleRow() {
  const r = S.rows[S.at];
  if (!r) return false;
  if (r.kind === "head") {
    // (ON THE NETWORK starts open: its key in S.groups is the closed one.)
    const key = r.key === "net" ? "net-closed" : r.key;
    if (S.groups.has(key)) S.groups.delete(key); else S.groups.add(key);
    build();
    return true;
  }
  if (S.view === "list" && r.level === 0 && r.clones.length && !r.group) {
    if (S.open.has(r.game.name)) S.open.delete(r.game.name); else S.open.add(r.game.name);
    build(r.game.id);
    return true;
  }
  return false;
}

// Button 2 inside a group, a folder or a parent's clones: close it and go
// back to its header (or the parent). True when it did.
export function closeOne() {
  const r = S.rows[S.at];
  if (!r || r.kind !== "game") return false;
  const head = key => { build(); S.at = Math.max(0, S.rows.findIndex(x => x.kind === "head" && x.key === key)); };
  if (r.group === "net") { S.groups.add("net-closed"); head("net"); return true; }
  if (r.group) { S.groups.delete(r.group); head(r.group); return true; }
  if (r.level) { S.open.delete(r.parent.name); build(r.parent.id); return true; }
  if (r.folder && S.groups.has(r.folder)) { S.groups.delete(r.folder); head(r.folder); return true; }
  return false;
}

// The games of the rows (null for headers), for the memory window.
export const rowGames = () => S.rows.map(r => (r.kind === "game" ? r.game : null));


