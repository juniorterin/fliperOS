/*
 * The theme simulator's cabinet (Setup > Games > Themes > Theme simulator in
 * the web panel): gui/sdk/sim/cabinet.js.
 *
 * Security: the theme's page runs in a sandboxed frame of the simulator
 * (sandbox="allow-scripts", its own empty origin, no network: the panel
 * serves it with connect-src blob: data:), so a theme's code never reaches
 * the panel or its login. This file runs inside that frame, loaded by the
 * SDK, and talks to the simulator only with postMessage. The simulator page
 * loads it too, only to read the made-up systems and FliperOS's screens.
 *
 * The theme's own page (/theme/ID/..., served by the panel as the cabinet
 * serves it) runs in a frame of the simulator; its SDK (gui/sdk/fliperos.js)
 * sees window.parent.FliperOSSim and asks it everything it would ask the
 * cabinet. This file answers with
 * made-up systems and games, whose pictures, logos and videos are drawn
 * here, and the simulator's switches (themesim.js) change them: a game
 * with or without a picture, text, data, trophies; the groups; the network;
 * the drives; and FliperOS's own screens.
 *
 * Nothing here reaches the cabinet's games: the page only sees this.
 */
(function () {
  "use strict";

  // ── Made-up systems and games ────────────────────────────────────

  const SYSTEMS = [
    { key: "atomiswave", name: "Atomiswave", arcade: true, platform: "arcade",
      system: { type: "arcade", maker: "Sammy", year: 2003, label: "Atomiswave", media: "rom", control: "joystick (8-way)" } },
    { key: "snes", name: "Super Nintendo", arcade: false, platform: "snes",
      system: { type: "console", maker: "Nintendo", year: 1990, label: "Super Nintendo Entertainment System", short: "SNES", media: "rom" } },
    { key: "mame", name: "MAME", arcade: true, platform: "arcade",
      system: { type: "arcade", maker: "Various", year: null, label: "Arcade", media: "rom" } },
    { key: "psx", name: "PlayStation", arcade: false, platform: "psx",
      system: { type: "console", maker: "Sony", year: 1994, label: "PlayStation", media: "disc" } },
  ];

  const WORDS_A = ["Neon", "Pixel", "Thunder", "Crystal", "Shadow", "Turbo", "Galaxy", "Iron", "Mystic", "Rocket", "Solar", "Cyber",
    "Dragon", "Lunar", "Storm", "Ninja", "Blaze", "Arcade", "Metal", "Hyper"];
  const WORDS_B = ["Racer", "Knights", "Force", "Fighters", "Quest", "Strikers", "Legends", "Patrol", "Warriors", "Drift", "Squad",
    "Raiders", "Heroes", "Blaster", "Kingdom", "Brawl", "Rally", "Commando", "Saga", "Champions"];
  const GENRES = ["Fighter / Versus", "Shooter / Flying Vertical", "Platform / Run Gun", "Racing / Driving", "Sports / Soccer",
    "Beat'em Up", "Puzzle / Drop", "Maze", "Shooter / Gun"];
  const MAKERS = ["Arc System Works / Sammy", "Capcom", "SNK", "Sega", "Taito", "Namco", "Konami Co., Ltd.", "Data East", "Irem", "Toaplan"];
  const CONTROLS = ["joystick (8-way)", "joystick (4-way)", "lightgun", "paddle", "trackball", "steering wheel"];
  const LONG_TEXT = "Taking place a few weeks after the first game, the heroes return to stop the iron army that came back " +
    "from the sea. Eight playable characters, each with three special moves, fight through six stages of a city under " +
    "siege. Two players play together, and a third can join on the link cable. The last stage changes with the " +
    "difficulty, and the true ending only shows without using a continue. Released in the arcades in a cabinet with " +
    "two screens, it came home two years later with a new training mode.";
  const SHORT_TEXT = "A fast arcade game for two players, with six stages.";

  const hash = s => { let h = 7; for (const c of String(s)) h = (h * 31 + c.charCodeAt(0)) >>> 0; return h; };

  function makeGames(sys, n) {
    const out = [];
    for (let i = 0; i < n; i++) {
      const h = hash(sys.key + i);
      const title = WORDS_A[h % WORDS_A.length] + " " + WORDS_B[(h >> 5) % WORDS_B.length] + (i % 7 === 3 ? " II" : i % 11 === 5 ? " - The Return of the Long Title" : "");
      const name = title.toLowerCase().replace(/[^a-z0-9]+/g, "").slice(0, 8) + (i % 10);
      out.push({
        id: sys.key + ":" + name, name, title, year: String(1985 + (h % 20)), manufacturer: MAKERS[h % MAKERS.length],
        players: String(1 + (h % 4)), category: GENRES[h % GENRES.length], cloneof: "", buttons: String(1 + (h % 6)),
        control: CONTROLS[(h >> 3) % CONTROLS.length], rotation: h % 9 === 0 ? "270" : "0", folder: "", series: h % 5 === 0 ? WORDS_A[h % WORDS_A.length] : "",
        status: ["good", "good", "imperfect", "preliminary"][h % 4], favourite: h % 9 === 2, played: h % 3 ? (h % 12) : 0,
        playtime: h % 3 ? (h % 9000) : 0, art: "sblmvtif",
      });
    }
    out.sort((a, b) => a.title.localeCompare(b.title));
    // Clones: the second and third versions of the fourth game.
    const p = out[3];
    for (const [k, region] of [["j", "Japan"], ["u", "USA"]]) {
      out.splice(4, 0, Object.assign({}, p, { id: p.id + k, name: p.name + k, title: p.title + " (" + region + ")", cloneof: p.name, favourite: false, played: 0, playtime: 0 }));
    }
    // Folders (Group by folder): the last four games.
    out.slice(-4).forEach(g => { g.folder = "Hacks"; });
    return out;
  }

  const DATA = {};
  SYSTEMS.forEach((s, i) => { DATA[s.key] = makeGames(s, [22, 30, 120, 12][i]); });

  // ── The switches (themesim.js changes them) ──────────────────────

  const SW = {
    // The game under the cursor (the "focus" game: what the switches change).
    picture: "snap",      // snap, none, broken
    logo: true,
    video: false,
    text: "long",         // long, short, none
    data: "full",         // full, none
    favourite: false,
    recent: false,
    trophies: "some",     // none, some, all
    played: true,
    looking: false,
    // The list.
    recentGroup: true,
    favGroup: true,
    folders: false,
    clones: true,
    filter: "",
    // The system.
    sysLogo: true,
    // The network and the drives.
    network: false,
    marks: true,
    party: false,
    drive: false,
    // Commercial mode.
    commercial: false,
    credit: 600,
    // The screen: upright, or a wide flat one (an LED TV: "screen": "fit", 480x270).
    vertical: false,
    wide: false,
  };

  let focusId = "all";     // the game the switches apply to: a game's id, or "all"
  let saved = null;        // what the page saved (fliperos.state), for after a reload
  let hooks = null;        // the page's SDK: {emit, input, reload}
  let theme = { id: "sim", name: "SIMULATOR", version: "" };
  let settings = {};

  function gameOf(id) {
    for (const k in DATA) { const g = DATA[k].find(x => x.id === id); if (g) return g; }
    return null;
  }
  const isFocus = g => !!g && (focusId === "all" || g.id === focusId);

  // A game as the page sees it, with the switches on the focus game.
  function view(g) {
    const out = Object.assign({}, g);
    if (!isFocus(g)) return out;
    let art = "";
    if (SW.picture !== "none") art += "sbif";
    if (SW.logo) art += "l";
    if (SW.video) art += "v";
    if (SW.text !== "none") art += "t";
    art += "m";
    out.art = art;
    // (for every game, the switches only add: a favourite stays one)
    out.favourite = focusId === "all" ? g.favourite || SW.favourite : SW.favourite;
    if (SW.data === "none") Object.assign(out, { year: "", manufacturer: "", players: "", category: "", buttons: "", control: "", series: "", status: "", rotation: "" });
    if (focusId !== "all" || !SW.played) {
      out.played = SW.played ? 4 : 0;
      out.playtime = SW.played ? 3720 : 0;
    }
    return out;
  }

  // ── Pictures drawn here (deterministic per game) ─────────────────

  const cache = new Map();
  function canvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; }
  function url(key, w, h, draw) {
    if (!cache.has(key)) { const c = canvas(w, h); draw(c.getContext("2d"), w, h); cache.set(key, c.toDataURL("image/png")); }
    return cache.get(key);
  }
  const hsl = (h, s, l) => `hsl(${h % 360},${s}%,${l}%)`;

  function drawScene(ctx, w, h, seed, label) {
    const hue = seed % 360;
    const g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, hsl(hue, 70, 22)); g.addColorStop(1, hsl(hue + 40, 80, 55));
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = hsl(hue + 180, 60, 70);
    for (let i = 0; i < 18; i++) ctx.fillRect((seed * (i + 3) * 37) % w, (seed * (i + 7) * 13) % (h / 2), 2, 2);
    ctx.fillStyle = hsl(hue + 90, 50, 30);
    for (let x = 0; x < w; x += 16) { const bh = 20 + ((seed >> (x % 7)) % 40); ctx.fillRect(x, h - 30 - bh, 14, bh); }
    ctx.fillStyle = hsl(hue + 120, 40, 18); ctx.fillRect(0, h - 30, w, 30);
    ctx.fillStyle = "#fff"; ctx.fillRect(w * 0.3, h - 52, 12, 22);
    ctx.fillStyle = hsl(hue + 200, 90, 60); ctx.fillRect(w * 0.6, h - 50, 14, 20);
    ctx.font = "bold 10px monospace"; ctx.fillStyle = "#fff";
    ctx.fillText("1UP 004200", 6, 12); ctx.fillText("HI 050000", w - 66, 12);
    if (label) { ctx.font = "bold 12px sans-serif"; ctx.fillText(label, 6, h - 10); }
  }

  function drawLogo(ctx, w, h, text, seed) {
    ctx.font = "italic 900 30px sans-serif";
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    const words = text.split(" ").slice(0, 2).join(" ").toUpperCase();
    let size = 30;
    while (ctx.measureText(words).width > w - 10 && size > 12) { size -= 2; ctx.font = `italic 900 ${size}px sans-serif`; }
    ctx.lineWidth = 6; ctx.strokeStyle = "#000"; ctx.strokeText(words, w / 2, h / 2);
    const g = ctx.createLinearGradient(0, h / 2 - size / 2, 0, h / 2 + size / 2);
    g.addColorStop(0, hsl(seed % 360 + 40, 100, 70)); g.addColorStop(1, hsl(seed % 360, 100, 45));
    ctx.fillStyle = g; ctx.fillText(words, w / 2, h / 2);
  }

  function art(g, kind) {
    const seed = hash(g.id);
    if (kind === "snap" || kind === "title") return url(kind + g.id, 320, 224, (c, w, h) => drawScene(c, w, h, seed + (kind === "title" ? 99 : 0), kind === "title" ? "PRESS START" : ""));
    if (kind === "fanart") return url("f" + g.id, 480, 270, (c, w, h) => { drawScene(c, w, h, seed + 7, ""); c.fillStyle = "rgba(0,0,0,.25)"; c.fillRect(0, 0, w, h); });
    if (kind === "box") return url("b" + g.id, 160, 220, (c, w, h) => { drawScene(c, w, h, seed + 3, ""); drawLogo(c, w, 70, g.title, seed); c.strokeStyle = "#fff"; c.lineWidth = 4; c.strokeRect(2, 2, w - 4, h - 4); });
    if (kind === "logo") return url("l" + g.id, 240, 80, (c, w, h) => drawLogo(c, w, h, g.title, seed));
    if (kind === "marquee") return url("m" + g.id, 320, 80, (c, w, h) => { c.fillStyle = "#000"; c.fillRect(0, 0, w, h); drawLogo(c, w, h, g.title, seed); });
    return null;
  }

  // The preview: a short WebM drawn here once (a moving scene).
  let videoUrl = null, videoMaking = null;
  function makeVideo() {
    if (videoMaking || !window.MediaRecorder) return videoMaking;
    videoMaking = new Promise(resolve => {
      const c = canvas(320, 224), ctx = c.getContext("2d");
      const rec = new MediaRecorder(c.captureStream(20), { mimeType: "video/webm" });
      const parts = [];
      rec.ondataavailable = e => parts.push(e.data);
      rec.onstop = () => { videoUrl = URL.createObjectURL(new Blob(parts, { type: "video/webm" })); resolve(videoUrl); };
      let t = 0;
      const timer = setInterval(() => {
        drawScene(ctx, 320, 224, 4242 + t * 3, "VIDEO " + (t % 20));
        ctx.fillStyle = "#ff0"; ctx.fillRect((t * 9) % 320, 120, 10, 10);
        t++;
      }, 50);
      rec.start();
      setTimeout(() => { clearInterval(timer); rec.stop(); }, 2000);
    });
    return videoMaking;
  }

  function systemLogo(cat) {
    if (!cat) return null;
    if (!SW.sysLogo) return "data:image/png;base64,broken";
    return url("sys" + cat.key, 200, 40, (c, w, h) => {
      c.font = "italic 900 26px sans-serif"; c.textAlign = "center"; c.textBaseline = "middle";
      const t = cat.name.toUpperCase();
      let size = 26;
      while (c.measureText(t).width > w - 6 && size > 10) { size -= 2; c.font = `italic 900 ${size}px sans-serif`; }
      c.lineWidth = 4; c.strokeStyle = "#000"; c.strokeText(t, w / 2, h / 2);
      c.fillStyle = "#e8e8f0"; c.fillText(t, w / 2, h / 2);
    });
  }
  function systemIcon(cat) {
    return cat ? url("ico" + cat.key, 16, 16, (c) => { c.fillStyle = hsl(hash(cat.key), 70, 55); c.fillRect(1, 3, 14, 10); c.fillStyle = "#000"; c.fillRect(3, 5, 10, 6); }) : null;
  }

  function media(g, kind) {
    const real = gameOf(g.id) || g;
    if (isFocus(real)) {
      if (SW.picture === "broken" && ["snap", "box", "title", "fanart"].includes(kind)) return "data:image/png;base64,broken";
      if (kind === "preview") return SW.video ? videoUrl : null;
    }
    if (kind === "preview") return videoUrl || null;
    return art(real, kind);
  }

  // ── The answers ──────────────────────────────────────────────────

  function cats() {
    return SYSTEMS.map(s => Object.assign({}, s, { count: DATA[s.key].length, icon: "sim-" + s.key, logo: s.name }));
  }

  const RECENT = k => DATA[k].filter((g, i) => i % 6 === 1).map(g => g.id);

  function games(q) {
    const k = q.get("cat");
    let items = (DATA[k] || []).map(view);
    const f = q.get("filter");
    if (f) items = items.filter(g => (g.category || "").toLowerCase().startsWith(f.toLowerCase()));
    const c = q.get("ctrl");
    if (c) items = items.filter(g => g.control === c);
    if (!SW.clones) items = items.filter(g => !g.cloneof);
    if (!SW.favGroup) items.forEach(g => { if (!isFocus(g)) g.favourite = false; });
    if (!SW.folders) items.forEach(g => { g.folder = ""; });
    let recent = SW.recentGroup ? RECENT(k) : [];
    const mine = (DATA[k] || []).filter(isFocus).slice(0, 12).map(g => g.id);
    recent = recent.filter(id => !mine.includes(id));
    if (SW.recent) recent = mine.concat(recent);
    return { key: k, items, recent, generation: 1 };
  }

  function info(id) {
    const g = view(gameOf(id) || {});
    if (isFocus(g) && SW.data === "none") return { info: {}, panel: [] };
    return { info: { year: g.year, manufacturer: g.manufacturer, genre: g.category, nplayers: g.players + "P alt", input_controls: g.control, status: g.status },
      panel: [{ button: 1, label: "Punch" }, { button: 2, label: "Kick" }, { button: 3, label: "Jump" }, { button: 4, label: "Special" }, null, null] };
  }

  function cheevos(id) {
    const g = gameOf(id);
    if (isFocus(g)) return SW.trophies === "none" ? { have: null, total: 0 } : { have: SW.trophies === "all" ? 24 : 7, total: 24 };
    return hash(id) % 3 ? { have: hash(id) % 10, total: 24 } : { have: null, total: 0 };
  }

  function achievements(id) {
    const c = cheevos(id);
    if (!c.total) return { list: [] };
    const list = [];
    for (let i = 0; i < c.total; i++) list.push({ title: WORDS_A[i % WORDS_A.length] + " " + WORDS_B[(i * 3) % WORDS_B.length], points: 5 + (i % 4) * 5, description: "Finish stage " + (1 + i % 6) + " without a continue.", earned: i < c.have });
    return { list };
  }

  const FILTERS = ["All games", "Fighter", "Shooter", "Platform", "Racing", "Sports", "Beat'em Up", "Puzzle"];

  function get(path) {
    const [p, qs] = path.split("?");
    const q = new URLSearchParams(qs || "");
    const out = (() => {
      if (p === "boot") return boot();
      if (p === "categories") return { items: cats() };
      if (p === "games") return games(q);
      if (p === "game") { const g = gameOf(q.get("id")); const t = isFocus(g) ? { long: LONG_TEXT, short: SHORT_TEXT, none: "" }[SW.text] : (g ? LONG_TEXT : ""); return Object.assign(view(g || {}), { text: t }); }
      if (p === "filters") {
        const k = q.get("cat");
        const present = FILTERS.filter(f => f === "All games" || (DATA[k] || []).some(g => g.category.toLowerCase().startsWith(f.toLowerCase())));
        const rules = FILTERS.map(f => ({ name: f, rules: f === "All games" ? [] : [{ field: "Category", op: "contains", what: f }] }));
        return { items: FILTERS, rules, present, ctrls: [...new Set((DATA[k] || []).map(g => g.control))] };
      }
      if (p === "cheevos") return cheevos(q.get("id"));
      if (p === "achievements") return achievements(q.get("id"));
      if (p === "info") return info(q.get("id"));
      if (p === "guide") return { kind: "arcade", binds: { up: { pad: "up" }, down: { pad: "down" }, left: { pad: "left" }, right: { pad: "right" },
        b1: { pad: "b1" }, b2: { pad: "b2" }, b3: { pad: "b3" }, b4: { pad: "b4" }, b5: { pad: "b5" }, b6: { pad: "b6" }, start: { pad: "start" }, tab: { pad: "tab" } } };
      if (p === "status") return { harvest: { scanned: 900, total: 1000, left: 100 }, bios: null };
      if (p === "themes") return { items: [{ id: theme.id, name: theme.name, active: true, description: {} }] };
      return {};
    })();
    return Promise.resolve(JSON.parse(JSON.stringify(out)));
  }

  function boot() {
    return {
      api: 1, part: "frontend",
      frontend: { clones: SW.clones, folders: SW.folders, category: null },
      first: false,
      theme: Object.assign({}, theme, { settings }),
      screen: { width: SW.vertical ? 240 : 320, height: SW.vertical ? 320 : 240, vertical: SW.vertical, orientation: SW.vertical ? "vertical-cw" : "horizontal", native: false,
        fit: !!SW.wide && !SW.vertical && theme.screen === "fit" },
      lang: "en", version: "sim", state: saved, returned: saved && saved.id ? { id: saved.id } : null,
      commercial: SW.commercial, credit: SW.commercial ? SW.credit : null,
      sounds: { rows: {}, music_pause: false, preview_volume: 0, theme_sounds: false, theme_sounds_on: true },
      flow: null, media: devices(), link: netState(),
    };
  }

  // The network: another cabinet, its parties.
  function netState() {
    if (!SW.network) return { available: false, others: 0, players: 0, parties: [] };
    const g = DATA.atomiswave[5], h = DATA.atomiswave[9];
    const parties = SW.party ? [{ id: "p1", game: g.id, host: "PEAR", used: 2, max: 8, net: true, closed: false },
      { id: "p2", game: h.id, host: "FOX", used: 1, max: 2, net: false, closed: true }] : [];
    return { available: true, others: 1, players: 2, parties };
  }
  function marks(key) {
    if (!SW.network || !SW.marks) return {};
    const out = {};
    (DATA[key] || []).forEach((g, i) => { if (i % 4 === 0) out[g.id] = { kind: i % 8 ? "net" : "link" }; });
    if (focusId !== "all") out[focusId] = { kind: "link" };
    return out;
  }
  function options(id) {
    if (!SW.network) return [];
    const out = [];
    netState().parties.filter(p => p.game === id).forEach(p => out.push(p.closed ? { kind: "closed", label: "STARTED", party: p, net: p.net, most: 1 }
      : { kind: "join", label: p.net ? "JOIN LOCAL PARTY" : "JOIN LOCAL LINK", party: p, net: p.net, most: 2 }));
    out.push({ kind: "host", label: out.length ? "NEW LOCAL LINK" : "LOCAL LINK PLAY", net: false, most: 1 });
    return out;
  }
  function devices() {
    return SW.drive ? [{ key: "sr0", kind: "disc", name: "DRIVE 1", model: "DVD-RW", state: "disc", label: "DISC" },
      { key: "oscr", kind: "oscr", name: "OSCR", model: "CART READER", state: "ready", label: "READY" }] : [];
  }

  // FliperOS's screens, as gui/uiflow.py sends them.
  const FLOWS = {
    lobby: { kind: "lobby", title: "NEON RACER", net: true, role: "host", number: 1, min: 2, max: 8, members: [{ number: 1, name: "This cabinet", take: 1, first: 1 }, { number: 2, name: "Pear", take: 2, first: 2 }],
      state: "WAITING", left: null, closed: false, lines: ["2/8 CABINETS", "WAITING"], buttons: ["b1:START", "b2:LEAVE"], progress: null },
    transfer: { kind: "transfer", title: "NEON RACER", host: "PEAR", file: "neonracer.zip", lines: ["COPYING THE GAME FROM THE OTHER CABINET"], buttons: ["b2:CANCEL"], progress: 0.42 },
    unpack: { kind: "unpack", title: "EXTRACTING", name: "NEON RACER", file: "neonracer.7z", lines: ["NEON RACER"], buttons: ["b2:CANCEL"], progress: 0.7 },
    mediaload: { kind: "mediaload", title: "READING", oscr: false, where: "DRIVE 1", step: "LOOKING AT THE DISC", lines: ["DRIVE 1", "LOOKING AT THE DISC"], buttons: ["b2:CANCEL"], progress: null },
    mediacard: { kind: "mediacard", title: "CRYSTAL QUEST", sub: "PLAYSTATION - DISC 1", emulator: "DUCKSTATION", dest: "~/roms/psx", sel: 0, tiles: ["PLAY", "EMULATOR", "RIP TO FOLDER"], oscr: false,
      lines: ["PLAYSTATION - DISC 1", "DUCKSTATION"], buttons: ["b1:PLAY", "b2:BACK"], progress: null },
    medialist: { kind: "medialist", head: "PLAYSTATION", title: "EMULATOR", note: "THE CHOICE IS KEPT FOR THIS CONSOLE", sel: 1,
      rows: [{ label: "DuckStation", tag: "", current: true }, { label: "RetroArch: Beetle PSX", tag: "CORE" }, { label: "RetroArch: SwanStation", tag: "CORE", more: true }],
      lines: [], buttons: ["b1:CHOOSE", "b2:BACK"], progress: null },
    mediacarts: { kind: "mediacarts", title: "WHICH CARTRIDGE?", sel: 0, carts: [{ title: "Pixel Knights", system: "SNES" }, { title: "Rocket Rally", system: "GENESIS" }], lines: [], buttons: ["b1:CHOOSE", "b2:BACK"], progress: null },
    mediarip: { kind: "mediarip", head: "RIP TO FOLDER", title: "CRYSTAL QUEST", dest: "~/roms/psx/Crystal Quest", step: "TRACK 2 OF 5", lines: [], buttons: ["b2:CANCEL"], progress: 0.35 },
    medianone: { kind: "medianone", title: "NO DISC IN THE DRIVE", sub: "PUT A DISC IN, OR GO TO THE GAME LIST", cart: false, lines: ["PUT A DISC IN"], buttons: ["b2:GAME LIST"], progress: null },
    confirm: { kind: "confirm", stage: "ask", title: "DELETE THIS GAME?", sel: 1,
      lines: ["NEON RACER", "neonracer.zip", "THE FILES CANNOT BE BROUGHT BACK. THE ART STAYS."],
      delete: { title: "Neon Racer", files: ["neonracer.zip"], clone: false }, buttons: ["YES", "NO"], progress: null },
    netcheck: { kind: "netcheck", checking: false, what: "THE SONAR", net: "internet", sel: 0, title: "NO INTERNET",
      text: ["THE SONAR", "NEEDS THE INTERNET."], hint: ["CHECK THE CABLE", "OR THE WI-FI."], choices: ["TRY AGAIN", "BACK"],
      lines: ["THE SONAR", "NEEDS THE INTERNET.", "CHECK THE CABLE", "OR THE WI-FI."], buttons: ["b1:TRY AGAIN", "b2:BACK"], progress: null },
    storage: { kind: "storage", stage: "ask", title: "NEW DISK", sel: 0, lines: ["SAMSUNG - EXFAT - 1 TB", "USE IT FOR THE ROMS, BIOS, ART, SAVES AND DOWNLOADS OF FliperOS?", "NOTHING IS DELETED"], buttons: ["YES", "NO"], progress: null },
  };
  let flow = null;

  function call(name, args) {
    switch (name) {
      case "ready": toParent({ op: "ready" }); return true;
      case "state": if (args.data) saved = args.data; toParent({ op: "state", saved }); return true;
      case "theme": toParent({ op: "use-theme", id: String(args.id) }); return true;
      case "settings": if (args.data) { settings = args.data; toParent({ op: "settings", settings }); } return JSON.parse(JSON.stringify(settings));
      case "favourite": { const g = gameOf(args.id); if (g && g.id === focusId) SW.favourite = !!args.on; else if (g) g.favourite = !!args.on; return !!args.on; }
      case "scrape": return false;
      case "launch":
        // (the game does not open here: the page gets it back, as on the cabinet)
        setTimeout(() => { if (hooks) { hooks.emit("launch", { opened: false }); hooks.emit("notice", { text: "THE SIMULATOR DOES NOT OPEN GAMES", seconds: 2 }); } }, 600);
        return true;
      case "pending": return false;
      case "link":
        if (args.op === "state") return netState();
        if (args.op === "marks") return marks(args.key);
        if (args.op === "options") return options(args.id);
        if (args.op === "host" || args.op === "join") { sim.flow("lobby"); return true; }
        return null;
      case "media":
        if (args.op === "devices") return devices();
        if (args.op === "open") { sim.flow("mediacard"); return true; }
        return null;
      case "flow":
        if (args.op === "act") {
          const a = args.action;
          if (a === "b2" || a === "esc") sim.flow(null);
          else if (flow && flow.sel != null && ["up", "down", "left", "right"].includes(a)) {
            const n = (flow.tiles || flow.rows || flow.carts || flow.buttons || []).length || 1;
            flow.sel = (flow.sel + (a === "up" || a === "left" ? n - 1 : 1)) % n;
            hooks && hooks.emit("flow", { screen: JSON.parse(JSON.stringify(flow)) });
          }
          return true;
        }
        return flow;
      default: return null;     // sound, music, marquee, buzz, log, state, text...
    }
  }

  // ── What the simulator page calls ────────────────────────────────

  // ── The bridge to the simulator (only inside the frame) ──────────

  const inFrame = window.parent !== window && /^\/simview\//.test(location.pathname);
  const toParent = msg => { if (inFrame) window.parent.postMessage(Object.assign({ sim: true }, msg), "*"); };
  let started = null;      // resolves when the simulator sent the switches

  // A short name for a part of the page (the hover and the click).
  const STATE_CLASSES = ["run", "roll", "opening", "closing", "press", "spin", "in", "pop", "on"];
  function selectorOf(e) {
    if (!e || e.nodeType !== 1) return "";
    if (e.id) return "#" + e.id;
    const parts = [];
    for (let n = e; n && n.nodeType === 1 && n.tagName !== "BODY" && n.tagName !== "HTML"; n = n.parentElement) {
      if (n.id) { parts.unshift("#" + n.id); break; }
      const cls = [...n.classList].filter(c => !STATE_CLASSES.includes(c));
      parts.unshift(n.tagName.toLowerCase() + (cls.length ? "." + cls.join(".") : ""));
    }
    return parts.slice(-3).join(" ");
  }
  const rect = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; };
  function bodyState() {
    const b = document.body;
    if (!b) return "";
    return [...b.classList].map(c => "." + c).join("") +
      Object.keys(b.dataset).map(k => '[data-' + k.replace(/[A-Z]/g, c => "-" + c.toLowerCase()) + '="' + b.dataset[k] + '"]').join("");
  }

  // The editor's CSS in place of a <link> of the page.
  function setCss(url, text) {
    document.querySelectorAll('link[rel="stylesheet"], style[data-sim]').forEach(n => {
      const href = n.tagName === "LINK" ? new URL(n.href, document.baseURI).pathname : n.dataset.sim;
      if (href !== url) return;
      let st = n;
      if (n.tagName === "LINK") { st = document.createElement("style"); st.dataset.sim = url; n.replaceWith(st); }
      st.textContent = text;
    });
  }

  const KEYS = { ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right", Enter: "b1", Backspace: "b2",
    Escape: "esc", PageUp: "b3", PageDown: "b6", f: "b4", F: "b4", Tab: "tab", s: "start", S: "start", "5": "coin" };

  if (inFrame) {
    let release = null;
    started = new Promise(r => { release = r; });
    window.addEventListener("message", e => {
      if (e.source !== window.parent || !e.data || !e.data.sim) return;
      const m = e.data;
      if (m.op === "init") {
        Object.assign(SW, m.SW || {});
        focusId = m.focus || "all";
        theme = Object.assign(theme, m.theme || {});
        settings = Object.assign({}, m.settings || {});
        saved = m.saved || null;
        release();
      } else if (m.op === "press") sim.press(m.action);
      else if (m.op === "hold") sim.hold(m.action, m.on);
      else if (m.op === "flow") sim.flow(m.kind);
      else if (m.op === "emit") sim.emit(m.name, m.data);
      else if (m.op === "network") { Object.assign(SW, m.SW || {}); sim.network(); }
      else if (m.op === "drives") { Object.assign(SW, m.SW || {}); sim.drives(); }
      else if (m.op === "css") setCss(m.url, m.text);
      else if (m.op === "flush") {
        Promise.resolve(window.fliperos && window.fliperos.state ? window.fliperos.state.flush() : null).catch(() => {})
          .then(() => toParent({ op: "flushed", saved }));
      } else if (m.op === "query") {
        let list = [];
        try { list = [...document.querySelectorAll(m.selector)].slice(0, 40).map(rect); } catch (err) { list = []; }
        toParent({ op: "rects", id: m.id, rects: list });
      } else if (m.op === "names") {
        const ids = new Set(), classes = new Set();
        document.querySelectorAll("*").forEach(n => { if (n.id) ids.add(n.id); n.classList.forEach(c => classes.add(c)); });
        toParent({ op: "names", ids: [...ids], classes: [...classes] });
      }
    });
    document.addEventListener("mousemove", e => toParent({ op: "hover", sel: selectorOf(e.target), body: bodyState(), rect: rect(e.target) }));
    document.addEventListener("mouseleave", () => toParent({ op: "leave" }));
    document.addEventListener("click", e => { e.preventDefault(); toParent({ op: "click", sel: selectorOf(e.target) }); }, true);
    document.addEventListener("keydown", e => { const a = KEYS[e.key]; if (!a) return; e.preventDefault(); if (!e.repeat) sim.hold(a, true); });
    document.addEventListener("keyup", e => { const a = KEYS[e.key]; if (a) sim.hold(a, false); });
    toParent({ op: "hello" });
  }

  const sim = {
    SW, FLOWS, SYSTEMS, inFrame,
    attach(h) {
      hooks = h;
      // The preview video is drawn here once; with VIDEO on, the page reads the games again to get it.
      makeVideo().then(() => { if (SW.video && hooks) hooks.emit("library", {}); });
    },
    // The SDK waits for the simulator's switches before its first answer.
    started: () => started || Promise.resolve(),
    get: path => sim.started().then(() => get(path)),
    call: (name, args) => sim.started().then(() => call(name, args)),
    media, systemLogo, systemIcon,
    setTheme(t) { theme = Object.assign(theme, t); },
    setSettings(s) { settings = Object.assign({}, s); },
    // The game the switches change ("all": every game), and the list of a
    // system's games to choose it from.
    setFocus(id) { focusId = id || "all"; },
    focus: () => focusId,
    gamesOf: key => (DATA[key] || []).map(g => ({ id: g.id, title: g.title })),
    // The switches changed the games: the page saves where it is and opens
    // again (every theme reads its games at the start).
    changed() { toParent({ op: "reload" }); },
    // The network and the drives: events, as the cabinet sends them.
    network() { if (hooks) { hooks.emit("parties", netState()); } },
    drives() { if (hooks) hooks.emit("media", { devices: devices() }); },
    flow(kind) {
      flow = kind ? JSON.parse(JSON.stringify(FLOWS[kind])) : null;
      if (hooks) hooks.emit("flow", { screen: flow });
    },
    press(action) { if (hooks) { hooks.input({ type: "press", action }); hooks.input({ type: "release", action }); } },
    hold(action, on) { if (hooks) hooks.input({ type: on ? "press" : "release", action }); },
    emit(name, data) { if (hooks) hooks.emit(name, data); },
    videoReady: () => makeVideo(),
  };
  window.FliperOSSim = sim;
})();
