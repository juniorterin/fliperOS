/*
 * link.js: playing with other cabinets and the physical media.
 *
 *   the network   S.net (fliperos.link.state, the "parties" event): another
 *                 cabinet on the network cable, and the parties open on it.
 *                 S.marks (fliperos.link.marks): which games of this system
 *                 link cabinets (a globe in the list) or party (two pads).
 *                 data.js puts the games other cabinets play now in an
 *                 ON THE NETWORK header at the top of the list.
 *   the game menu boxes.js adds linkItems(): JOIN (one per open party),
 *                 STARTED/FULL, NEW, LOCAL LINK PLAY or LOCAL PARTY PLAY. Picking one
 *                 calls fliperos.link.join / host.
 *   the drives    S.devices (fliperos.media.devices, the "media" event):
 *                 down on the system banner opens the DRIVES box; button 1
 *                 reads the disc (fliperos.media.open).
 *   the screens   after that, FliperOS runs the waiting room, the copy of
 *                 the files, the disc's card, the rip... and sends their
 *                 state in the "flow" event. While one is open the buttons
 *                 are FliperOS's: drawFlow() only shows it, in the #flow box.
 *
 * Every screen carries a generic part (title, lines, buttons, progress), so
 * a theme can show them all the same way; drawFlow() adds what each kind
 * has of its own (the cabinets of the room, the disc's three tiles, the
 * emulator list). docs/wiki/Themes.md, "Link, party and physical media".
 */
import { S, $, el, up, keys, wrap, category } from "./state.js";

// ── The network ─────────────────────────────────────────────────────

// The marks of the system on screen (empty without another cabinet).
export async function refreshMarks() {
  const c = category();
  if (!c || !S.net || !S.net.others) { S.marks = {}; return; }
  try { S.marks = (await fliperos.link.marks(c.key)) || {}; } catch (e) { S.marks = {}; }
}

// ── The SONAR's gloves ─────────────────────────────────────────────

// The games of the system on screen that play online (fliperos.sonar.marks:
// empty with the SONAR off). Asked again when the system or the SONAR changes.
export async function refreshOnline() {
  const c = category();
  if (!c || !S.radar || !S.radar.on) { S.online = {}; return; }
  try { S.online = (await fliperos.sonar.marks(c.key)) || {}; } catch (e) { S.online = {}; }
}

// A game's glove: null (it does not play online) or {lit, players}: lit when
// someone is playing it online now (boot.radar.lit), with how many.
export function onlineOf(g) {
  const gid = g && S.online[g.id];
  if (!gid) return null;
  const players = (S.radar && S.radar.players && S.radar.players[gid]) || 0;
  return { lit: players > 0, players };
}

// The parties of a game (its id here).
export const partiesOf = g => (S.net && g ? (S.net.parties || []).filter(p => p.game === g.id) : []);

// The list's mark of a game: "link" or "net", "playing" when a party is open.
export function markOf(g) {
  const m = g && S.marks[g.id];
  if (!m) return partiesOf(g).length ? "playing" : null;
  return partiesOf(g).length ? "playing" : m.kind;
}

// The game menu's link items, after PLAY (fliperos.link.options): each with
// the label this theme writes, its icon and "take" (the players this cabinet
// brings, left/right on a party item with more than one controller here).
export async function linkItems(g) {
  let list = [];
  try { list = (await fliperos.link.options(g.id)) || []; } catch (e) { list = []; }
  return list.map(t => ({ kind: t.kind, label: t.label, party: t.party, net: t.net, most: t.most || 1, take: t.most || 1,
    icon: t.net ? "party" : "link" }));
}

// The label of a link item, with the party's cabinet and its seats.
export function linkLabel(it) {
  const p = it.party;
  let text = up(it.label);
  if (p) text += " " + up(p.host) + " " + p.used + "/" + (p.max || "?");
  if (it.net && it.kind !== "closed" && it.most > 1) text += " < " + it.take + "P >";
  return text;
}

// Picking a link item: the party opens (or this cabinet joins) and the
// FliperOS screens follow (the "flow" event).
export function linkPick(g, it) {
  if (it.kind === "closed") return Promise.resolve(false);
  return it.kind === "join" ? fliperos.link.join(g.id, it.party.id, it.take) : fliperos.link.host(g.id, it.take);
}

// ── The drives ──────────────────────────────────────────────────────

let drives = { at: 0 };

// The DRIVES box: one row per drive and cartridge reader, with its state.
export function openDrives(show) {
  if (!S.devices.length) return false;
  drives.at = wrap(drives.at, S.devices.length);
  show("drives", "PHYSICAL MEDIA");
  $("drives").querySelector(".keys").replaceChildren(keys([["b1", "READ"], ["b2", "BACK"]]));
  drawDrives();
  return true;
}

export function drawDrives() {
  const list = $("drives").querySelector(".box-list");
  list.textContent = "";
  S.devices.forEach((d, i) => {
    const li = el("li", (i === drives.at ? "on " : "") + (d.state === "disc" || d.state === "ready" ? "ready" : "waiting"));
    const img = el("img");
    img.src = "../icons/" + (d.kind === "oscr" ? "cart" : "disc") + ".svg";
    img.alt = "";
    li.append(img, el("span", null, up(d.name) + " " + up(d.model)), el("b", null, up(d.label)));
    list.appendChild(li);
  });
}

export function drivesAct(a, hide) {
  const n = S.devices.length;
  if (!n) { hide(); return; }
  if (["up", "down", "left", "right"].includes(a)) {
    drives.at = wrap(drives.at + (a === "up" || a === "left" ? -1 : 1), n);
    fliperos.sound("move");
    drawDrives();
  } else if (a === "b1") {
    fliperos.sound("enter");
    const key = S.devices[drives.at].key;
    hide(() => fliperos.media.open(key));
  } else if (a === "b2" || a === "esc") { fliperos.sound("back"); hide(); }
}

// ── The FliperOS screens ────────────────────────────────────────────

// The screen in the #flow box, or the box hidden (screen null).
export function drawFlow(screen) {
  const box = $("flow");
  S.flow = screen || null;
  if (!screen) { box.hidden = true; return; }
  box.hidden = false;
  box.dataset.kind = screen.kind;
  box.querySelector(".box-title span").textContent = up(screen.title || screen.head || "");
  const body = box.querySelector(".flow-body");
  body.textContent = "";
  const own = OWN[screen.kind];
  if (own) own(body, screen);
  else (screen.lines || []).filter(Boolean).forEach(line => body.appendChild(el("p", null, up(line))));
  const bar = box.querySelector(".flow-bar");
  bar.hidden = screen.progress == null;
  if (screen.progress != null) {
    bar.firstElementChild.style.width = Math.round(screen.progress * 100) + "%";
    bar.dataset.pct = Math.round(screen.progress * 100) + "%";
  }
  box.querySelector(".keys").replaceChildren(keys((screen.buttons || []).map(b => {
    const m = /^(b\d):(.*)$/.exec(b);
    return m ? [m[1], m[2]] : [null, b];
  }).filter(([c]) => c)));
}

// What each kind has of its own.
const OWN = {
  // The waiting room: a seat per cabinet (lit when it came in, "you" for
  // this one), the state word and, in a party, the players of each.
  lobby(body, s) {
    const seats = el("ol", "seats");
    const total = s.net ? Math.max(1, s.members.length) : s.max;
    for (let i = 0; i < total; i++) {
      const m = s.members[i];
      const li = el("li", (m ? "lit" : "") + (i + 1 === s.number ? " you" : ""));
      li.append(el("b", null, s.net && m ? "P" + m.first + (m.take > 1 ? "-" + (m.first + m.take - 1) : "") : "#" + (i + 1)),
        el("span", null, m ? up(m.name) : "..."));
      seats.appendChild(li);
    }
    body.append(seats, el("p", "state " + (s.left != null ? "go" : s.closed ? "closed" : ""), up(s.state)));
  },
  // The disc's card: the console line and the three tiles.
  mediacard(body, s) {
    body.appendChild(el("p", "sub", up(s.sub)));
    const tiles = el("ol", "tiles3");
    (s.tiles || []).forEach((t, i) => tiles.appendChild(el("li", i === s.sel ? "on" : "", up(t))));
    body.append(tiles, el("p", "detail", up(s.sel === 2 ? s.dest : s.emulator)));
  },
  // The emulator (or RetroArch core) list: the current one ticked.
  medialist(body, s) {
    if (s.title) body.appendChild(el("p", "sub", up(s.title)));
    const list = el("ol", "box-list");
    (s.rows || []).forEach((r, i) => {
      const li = el("li", (i === s.sel ? "on " : "") + (r.current ? "in-use" : ""));
      li.append(el("span", null, up(r.label)), el("b", null, r.more ? ">" : up(r.tag)));
      list.appendChild(li);
    });
    body.appendChild(list);
    if (s.note) body.appendChild(el("p", "sub", up(s.note)));
  },
  // More than one cartridge in the reader: which one.
  mediacarts(body, s) {
    const list = el("ol", "box-list");
    (s.carts || []).forEach((c, i) => {
      const li = el("li", i === s.sel ? "on" : "");
      li.append(el("span", null, up(c.title || "?")), el("b", null, up(c.system)));
      list.appendChild(li);
    });
    body.appendChild(list);
  },
  // The new disk, and FliperOS's own question (confirm: deleting a game):
  // the question with YES and NO.
  confirm(body, s) { OWN.storage(body, s); },
  storage(body, s) {
    (s.lines || []).forEach(line => body.appendChild(el("p", null, up(line))));
    if (s.buttons && s.buttons.length) {
      const row = el("p", "choice");
      s.buttons.forEach((b, i) => row.appendChild(el("span", s.buttons.length === 1 || i === s.sel ? "on" : "", up(b))));
      body.appendChild(row);
    }
  },
};
