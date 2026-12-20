/*
 * app.js: the FliperOS frontend (gui/fliperos-frontend) on top of the theme
 * SDK: the lists, the cursor, the RECENT and FAVOURITES groups, clones,
 * commercial mode and the controls. The drawing is view.js (feview.py). It
 * opens on the list and game the classic frontend was on (boot.frontend).
 *
 * ?shot=1 in the address: the comparison screenshots with pygame (its
 * --shot): the star sky of seed 7, the clock stopped (at ?t0= when given),
 * no video. With &anim=1 the animations run, on performance.now (the
 * comparison of animations, frame by frame, moves that clock itself).
 */
(function () {
  "use strict";
  const { T, V, BG, tiny } = window;
  const params = new URLSearchParams(location.search);
  const SHOT = params.get("shot") === "1";
  const STILL = SHOT && params.get("anim") !== "1";     // (no animation, the clock stopped)
  const ROWS_PAGE = 13;
  const MODES = ["list", "full", "flow"];
  const MODE_NAMES = { list: "LIST", full: "FULL SCREEN", flow: "GRID" };
  const GROUPS = [["recent", "RECENT"], ["fav", "FAVOURITES"]];

  const canvas = document.getElementById("screen");
  const back = new PG.Surface(T.WIDTH, T.HEIGHT, true);
  back.canvas = canvas;
  back.ctx = canvas.getContext("2d", { alpha: false });
  back.ctx.imageSmoothingEnabled = false;
  // The opaque canvas is born black: in the loader's colour from the start,
  // so the opening goes from the menu to the hourglass in one colour.
  back.ctx.fillStyle = "rgb(" + T.SPACE.join(",") + ")";
  // Until the list's first frame: the corner hourglass and what is loading
  // (V.loader), where the shell's was before the page came.
  let loadingLabel = "STARTING", waitingDone = false;
  const waitSince = performance.now() / 1000;
  (function waiting() {
    if (waitingDone || SHOT) return;
    V.loader(back, performance.now() / 1000 - waitSince, loadingLabel);
    requestAnimationFrame(waiting);
  })();
  back.ctx.fillRect(0, 0, canvas.width, canvas.height);

  // The SDK's game with pygame's fields (feview.py's sums use these names).
  function gameOf(g, cat) {
    return {
      id: g.id, Name: g.name, Title: g.title || g.name, Year: g.year || "", Manufacturer: g.manufacturer || "",
      Players: g.players || "", Category: g.category || "", CloneOf: g.cloneof || "", Buttons: g.buttons || "",
      Control: g.control || "", Rotation: g.rotation || "", Folder: g.folder || "", Series: g.series || "",
      Rating: g.rating || "",
      Status: g.status || "", Region: g.region || "", Language: g.language || "", ...(g.x || null),
      Favourite: g.favourite ? "1" : "", PlayedCount: g.played ? String(g.played) : "", art: g.art || "",
      Dmd: g.dmd ? "1" : "",
      system: cat, _sdk: g,
    };
  }

  const fe = {
    shot: STILL, back, ui: new PG.Surface(T.WIDTH, T.HEIGHT), media: new Map(), anim: {},
    // (?t0=: the instant of the comparison screenshots, the one the classic --shot draws at)
    start: SHOT && params.get("t0") ? Number(params.get("t0")) : performance.now() / 1000, abs_now: 0, bg: null,
    cats: [], cat: 0, games: [], rows: [], cursor: 0, top: 0, mode: "list",
    opened: new Set(), groups_open: new Set(), positions: {}, recent: [], show_clones: true,
    commercial: false, credit_until: 0, nag_at: 0, coin_at: 0, filters: [], every_game: [],
    descriptions: new Map(), loading: 0,

    // (the comparison screenshots: stopped, as the classic --shot has no loop between keys)
    clock: () => (STILL ? fe.start : performance.now() / 1000),
    left() { return Math.max(0, this.credit_until - Date.now() / 1000); },
    category() { return this.cats[this.cat] || null; },
    // Each system's filter (/sdk/gamefilter.js), in frontend.json's three keys
    // (filters, control_filters and criteria), as the classic one.
    filter_by: {}, ctrl_by: {}, crit_by: {}, filter_text: "",
    filterState() {
      const cat = this.category(), key = cat ? cat.key : null;
      return GameFilter.join(this.filter_by[key], this.ctrl_by[key], this.crit_by[key]);
    },
    // The game under the cursor; with a version picked in the clones dialog, that one.
    game() {
      const r = this.rows[this.cursor];
      const row = r ? r[0] : null;
      const v = this.version;
      if (v && row && (row.Name === v.Name || row.Name === v.CloneOf)) return v;
      return row;
    },
    // (after a scrape, &v= changes the address: the new picture, not the cached one)
    mediaUrl(game, kind) {
      const url = fliperos.library.media(game._sdk, kind);
      const v = this.artVer && this.artVer[game.id];
      return url && v ? url + "&v=" + v : url;
    },
    artPending(game, kind) {
      const url = kind ? this.mediaUrl(game, kind) : this.mediaUrl(game, "snap") || this.mediaUrl(game, "box");
      return !!url && !PG.image.failed(url) && !PG.image(url);
    },
    // The synopsis (the saved arcade-history or ~/media/texto), read once per game.
    description(game) {
      if (!game.art.includes("t") && !(game.system && game.system.arcade)) return "";
      if (!this.descriptions.has(game.id)) {
        this.descriptions.set(game.id, "");
        fliperos.library.game(game.id).then(d => { this.descriptions.set(game.id, (d && d.text) || ""); }).catch(() => {});
      }
      return this.descriptions.get(game.id);
    },
    // The achievements (the badge and the trophy): asked of the backend, again
    // every 2 s while it is still looking.
    cheevosSeen: new Map(),
    cheevos(game) {
      const c = this.cheevosSeen.get(game.id);
      const now = this.clock();
      // (in a capture, still or animated, the clock is the test's: asked again at once, a few times, instead of every 2 s)
      const again = c && (SHOT ? (c.tries || 0) < 20 : now - c.at > 2);
      if (!c || (c.value === null && again && !c.busy)) {
        const e = { value: c ? c.value : null, at: now, busy: true, tries: c ? (c.tries || 0) + 1 : 1 };
        this.cheevosSeen.set(game.id, e);
        fliperos.library.cheevos(game.id).then(r => {
          e.value = r && r.have != null ? [r.have, r.total] : null;
          e.busy = false; e.at = this.clock();
        }).catch(() => { e.busy = false; });
      }
      return c ? c.value : null;
    },
    overlay: null, ov: null, toast: null, top_layer: new PG.Surface(T.WIDTH, T.HEIGHT),
    popup_tiles() {
      const g = this.game();
      const tiles = [{ kind: "play", label: "PLAY" }];
      tiles.push({ kind: "fav", label: g && g.Favourite === "1" ? "UNFAVOURITE" : "FAVOURITE" });
      if (g && this.cheevos(g)) tiles.push({ kind: "cheevos", label: "ACHIEVEMENTS" });
      tiles.push({ kind: "more", label: "MORE" });
      return tiles;
    },
    // (it comes in the notification slot's queue, view.js draw_slot: one notice at a
    // time with the music, at the bottom; SONAR ON/OFF and TIME IS UP with their own icon)
    say(text, seconds) {
      this.toast = [text, this.clock() + (seconds || 1.6)];
    },
    // The link, the party and the physical media (fliperos.link, fliperos.media,
    // fliperos.flow): the network, each game's mark, the drives, the row of
    // drives picked (strip) and the FliperOS screen open (flow).
    link_state: null, marks: {}, devices: [], strip: null, flow: null, parties_open: new Set(),
  };
  window.fe = fe;

  // ── The game's video (fevideo.Player: starts 0.45 s after the cursor stops) ──
  const player = { want: null, since: 0, el: null, surf: null, holding: false, drawn: null, filled: null, frame: 0 };
  // The game's video comes from the SDK's window (fliperos.library.video:
  // already loading, from 5 before to 5 after what is on screen); stopping
  // only pauses and mutes it: the window lets the video go when it leaves it.
  function stopVideo() {
    if (player.el) { player.el.pause(); player.el.muted = true; player.el = null; }
    if (player.holding) { player.holding = false; fliperos.music.hold(false); }
  }
  // The video's frame in bytes without waiting for the graphics card: it is
  // drawn at the window's size, the read is asked for, and the bytes are taken
  // when they are there (the next draw). getImageData held the page some 15 ms
  // for each frame, longer than a frame of the screen. null without WebGL 2:
  // the canvas is read as before.
  let reader;
  function videoReader() {
    if (reader !== undefined) return reader;
    reader = null;
    const cv = document.createElement("canvas");
    cv.width = cv.height = 1;
    const gl = cv.getContext("webgl2", { alpha: false, antialias: false, depth: false });
    if (!gl) return null;
    const shader = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; };
    const prog = gl.createProgram();
    // One triangle over everything; "span" is the part of the video in sight
    // (the rest is cut, as in a cover). The first row read is the top one.
    gl.attachShader(prog, shader(gl.VERTEX_SHADER, "#version 300 es\nuniform vec2 span; out vec2 uv; void main() {"
      + " vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));"
      + " uv = (p - 0.5) / span + 0.5; gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }"));
    gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, "#version 300 es\nprecision mediump float; uniform sampler2D pic;"
      + " in vec2 uv; out vec4 c; void main() { c = vec4(texture(pic, uv).rgb, 1.0); }"));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return null;
    gl.useProgram(prog);
    gl.disable(gl.DITHER);
    const span = gl.getUniformLocation(prog, "span");
    const tex = gl.createTexture(), out = gl.createTexture(), fb = gl.createFramebuffer(), buf = gl.createBuffer();
    const plain = t => {
      gl.bindTexture(gl.TEXTURE_2D, t);
      for (const side of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, side, gl.CLAMP_TO_EDGE);
      for (const f of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, f, gl.LINEAR);
    };
    plain(out); plain(tex);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, buf);
    let W = 0, H = 0, wait = null;
    reader = {
      lost: () => gl.isContextLost(),
      // Asks for the frame the video shows now; false with another on the way.
      ask(el, w, h, sx, sy) {
        if (wait || gl.isContextLost()) return false;
        if (w !== W || h !== H) {
          W = w; H = h;
          gl.bindTexture(gl.TEXTURE_2D, out);
          gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
          gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, out, 0);
          gl.bufferData(gl.PIXEL_PACK_BUFFER, w * h * 4, gl.STREAM_READ);
          gl.viewport(0, 0, w, h);
        }
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, el);
        gl.uniform2f(span, sx, sy);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, 0);
        wait = { el, w, h, sync: gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0) };
        gl.flush();
        return true;
      },
      // Puts the frame asked for on the surface, if it came and is still this
      // video's at this size.
      take(el, surf) {
        if (!wait || gl.getSyncParameter(wait.sync, gl.SYNC_STATUS) !== gl.SIGNALED) return false;
        const got = wait;
        wait = null;
        gl.deleteSync(got.sync);
        if (got.el !== el || got.w !== surf.w || got.h !== surf.h) return false;
        gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, surf.px());
        surf.changed();
        return true;
      },
    };
    return reader;
  }

  fe.videoFrame = function (game, w, h) {
    if (SHOT || !fe.video_ok) return null;
    const url = game.art.includes("v") ? fe.mediaUrl(game, "preview") : null;
    const key = url ? url + "|" + w + "|" + h : null;
    const now = fe.clock();
    if (key !== player.want) { player.want = key; player.since = now; stopVideo(); }
    if (!key) return null;
    fe.video_used = true;
    if (!player.el && now - player.since >= 0.45) {
      const el = fliperos.library.video(game._sdk);
      if (!el) return null;
      el.currentTime = 0;
      el.muted = false;
      // The PREVIEW VOLUME (Tab > Frontend sounds).
      el.volume = Math.max(0, Math.min(1, ((fe.sounds && fe.sounds.preview_volume) || 0) / 100));
      // Only after the first real frame does the video take the picture's place
      // (without the codec, or still opening, the game's picture stays).
      el._frames = 0;
      if (el.requestVideoFrameCallback) {
        const count = () => { el._frames++; if (player.el === el) el.requestVideoFrameCallback(count); };
        el.requestVideoFrameCallback(count);
      } else el.addEventListener("timeupdate", () => { if (el.currentTime > 0) el._frames++; });
      el.play().catch(() => {});
      player.el = el;
      player.drawn = null;
    }
    const el = player.el;
    if (!el || el.readyState < 2 || !el.videoWidth || !el._frames) return null;
    // PAUSE MUSIC on: a video with sound makes the music wait (off, the
    // default, both play together), as in the classic one.
    const vol = ((fe.sounds && fe.sounds.preview_volume) || 0) / 100;
    if (Math.abs(el.volume - vol) > 0.001) el.volume = Math.max(0, Math.min(1, vol));
    const sound = (el.webkitAudioDecodedByteCount || 0) > 0 && vol > 0;
    const hold = !!(fe.sounds && fe.sounds.music_pause) && sound;
    if (hold !== player.holding) { player.holding = hold; fliperos.music.hold(hold); }
    // Opaque: the blit copies whole rows instead of blending each pixel. And
    // the frame is read back only when the video has a new one (some 30 a
    // second, the screen draws 60).
    if (!player.surf || player.surf.w !== w || player.surf.h !== h) { player.surf = new PG.Surface(w, h, true); player.drawn = player.filled = null; }
    const k = Math.max(w / el.videoWidth, h / el.videoHeight);
    const vw = el.videoWidth * k, vh = el.videoHeight * k;
    const fresh = !el.requestVideoFrameCallback || player.drawn !== el || player.frame !== el._frames;
    const gpu = videoReader();
    if (gpu) {
      // (the picture stays until the first frame arrives, a draw or two later)
      if (gpu.take(el, player.surf)) player.filled = el;
      if (fresh && gpu.ask(el, w, h, vw / w, vh / h)) { player.drawn = el; player.frame = el._frames; }
      if (!gpu.lost()) return player.filled === el ? player.surf : null;
    } else if (!fresh) return player.surf;
    player.drawn = el; player.frame = el._frames;
    const ctx = player.surf.ctx;
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(el, (w - vw) / 2, (h - vh) / 2, vw, vh);
    return player.surf;
  };

  // ── The window: only what is on screen and near it stays in memory ──
  // Every WINDOW_EVERY s: the games on screen (the list, the full-screen one
  // or the grid's) go to fliperos.library.window, and the theme's caches (the
  // whole picture and the resized ones) let go of the media of games that left it.
  const WINDOW_EVERY = 0.25;
  let windowAt = -1, windowKey = "";
  const baseUrl = url => String(url).replace(/&v=\d+$/, "");
  function onScreen() {
    const n = fe.rows.length;
    if (!n) return [0, -1];
    if (fe.mode === "full") return [fe.cursor, fe.cursor];
    if (fe.mode === "flow") {
      const rows = fe.vertical ? 3 : 2;
      return [fe.top, Math.min(n - 1, fe.top + V.grid_cols(fe) * rows - 1)];
    }
    return [fe.top, Math.min(n - 1, fe.top + (fe.vertical ? 10 : 13) - 1)];
  }
  function windowTick(now) {
    if (now - windowAt < WINDOW_EVERY) return;
    windowAt = now;
    const [first, last] = onScreen();
    const key = fe.cat + ":" + fe.mode + ":" + first + ":" + last + ":" + fe.rows.length;
    if (key === windowKey) return;
    windowKey = key;
    const games = fe.rows.map(r => (r[0] ? r[0]._sdk : null));
    fliperos.library.window(games, first, last, { kinds: ["snap", "box", "logo"] });
    const keep = url => !String(url).startsWith("/media/") || fliperos.library.wanted(baseUrl(url));
    PG.image.prune(keep);
    // Each game's drawings (the card, the synopsis, the wheel picture) for the
    // games from 10 before to 10 after the screen.
    const ids = new Set();
    for (let i = Math.max(0, first - 10); i <= Math.min(fe.rows.length - 1, last + 10); i++) if (fe.rows[i][0]) ids.add(fe.rows[i][0].id);
    const PER_GAME = { "card": 1, "pic": 1, "desc-img": 2 };
    for (const k of [...fe.media.keys()]) {
      if (typeof k !== "string") continue;
      const parts = k.split("|");
      if (!keep(parts[0])) fe.media.delete(k);
      else if (parts[0] in PER_GAME && !ids.has(parts[PER_GAME[parts[0]]])) fe.media.delete(k);
    }
  }

  // ── The rows (fliperos-frontend's rebuild, list view) ──
  function tree(games) {
    const byName = new Map(games.map(g => [g.Name, g])), children = new Map();
    for (const g of games) {
      const p = g.CloneOf;
      if (p && byName.has(p) && p !== g.Name) { if (!children.has(p)) children.set(p, []); children.get(p).push(g); }
    }
    return games.filter(g => !(g.CloneOf && byName.has(g.CloneOf) && g.CloneOf !== g.Name)).map(g => [g, children.get(g.Name) || []]);
  }

  const isGroupItem = extra => Array.isArray(extra) && extra[0] === "in";
  const isGroupHead = extra => Array.isArray(extra) && extra[0] === "group";
  const isElsewhere = extra => extra === "elsewhere" || (Array.isArray(extra) && extra[0] === "party");

  // The screen's rows: [game, level, extra]. In the list the clones sit under
  // their parent (open or not); in full screen and the grid, grouped in it.
  function rebuild(keep) {
    const games = fe.games;
    const old = fe.rows[fe.cursor] ? fe.rows[fe.cursor][2] : null;
    let rows = [];
    // Grouped by folder (list only): {folder: [rows, n]}; a clone stays in its
    // parent's folder (under it).
    const byFolder = fe.group_folders && fe.mode === "list";
    const folders = new Map();
    for (const [game, clones] of tree(games)) {
      let out = rows;
      if (byFolder && game.Folder) {
        if (!folders.has(game.Folder)) folders.set(game.Folder, [[], 0]);
        const f = folders.get(game.Folder);
        f[1] += 1;
        out = f[0];
      }
      if (!fe.show_clones) { out.push([game, 0, []]); continue; }
      out.push([game, 0, clones]);
      if (fe.mode === "list" && clones.length && fe.opened.has(game.Name)) {
        out.push([game, 1, "main"]);
        clones.forEach(c => out.push([c, 1, game]));
      }
    }
    // Folders before the loose games: the header and, when open, its games.
    const body = [];
    [...folders.keys()].sort((a, b) => a.toLowerCase() < b.toLowerCase() ? -1 : a.toLowerCase() > b.toLowerCase() ? 1 : 0)
      .forEach(folder => {
        const [items, n] = folders.get(folder);
        const key = "dir:" + folder;
        body.push([null, 0, ["group", key, n]]);
        if (fe.groups_open.has(key)) body.push(...items);
      });
    rows = body.concat(rows);
    // In the list, at the top, the RECENT and FAVOURITES groups.
    const head = [];
    for (const [key] of fe.mode === "list" ? GROUPS : []) {
      const items = key === "recent"
        ? recentOf(games)
        : games.filter(g => g.Favourite === "1");
      if (items.length) {
        head.push([null, 0, ["group", key, items.length]]);
        if (fe.groups_open.has(key)) items.forEach(g => head.push([g, 0, ["in", key]]));
      }
    }
    rows = head.concat(rows);
    // The games other cabinets are playing now (the link), at the top of the list.
    if (fe.linkRows) rows = fe.linkRows(games).concat(rows);
    fe.rows = rows;
    if (keep) {
      // The same game wherever it is now: its own row, not the "MAIN SET" one nor
      // the one repeating the game at the top.
      const found = [];
      rows.forEach(([g, , extra], i) => {
        if (g && g.Name === keep && extra !== "main" && !isElsewhere(extra) && (!isGroupItem(extra) || extra === old)) found.push(i);
      });
      if (found.length) {
        const score = i => [rows[i][2] !== old ? 1 : 0, rows[i][1] ? Math.abs(i - fe.cursor) : -1];
        fe.cursor = found.reduce((best, i) => {
          const a = score(i), b = score(best);
          return a[0] < b[0] || (a[0] === b[0] && a[1] < b[1]) ? i : best;
        });
      } else {
        const g = games.find(x => x.Name === keep);
        const parent = g ? g.CloneOf : null;
        if (g && byFolder) {
          // A game in a closed folder: the folder opens (the parent's, if it is under its parent).
          const owner = parent ? games.find(p => p.Name === parent) || g : g;
          const key = owner.Folder ? "dir:" + owner.Folder : null;
          if (key && !fe.groups_open.has(key)) { fe.groups_open.add(key); return rebuild(keep); }
        }
        if (parent && fe.mode === "list" && fe.show_clones && !fe.opened.has(parent)) {
          fe.opened.add(parent);
          return rebuild(keep);
        }
        if (parent && fe.mode !== "list") {
          const i = rows.findIndex(([g0, , extra]) => g0 && g0.Name === parent && Array.isArray(extra) && !isGroupHead(extra) && !isGroupItem(extra));
          if (i >= 0) fe.cursor = i;
        }
      }
    }
    fe.cursor = Math.max(0, Math.min(fe.cursor, rows.length - 1));
  }

  // The last RECENT_COUNT games played, of the ones the filter leaves.
  const RECENT_COUNT = 10;
  function recentOf(games) {
    const here = new Map(games.map(g => [g.id, g]));
    return fe.recent.map(id => here.get(id)).filter(Boolean).slice(0, RECENT_COUNT);
  }

  // At the top of the list, the games other cabinets play now (the classic
  // one's rebuild): one row per game, which opens the menu with JOIN. With
  // more than one party in the same game the row has the [+]: open, one row
  // per party (the name of the cabinet that opened it).
  fe.linkRows = function (games) {
    const st = fe.link_state;
    if (fe.mode !== "list" || !st || !st.available) return [];
    const here = new Map(games.map(g => [g.id, g]));
    const byGame = new Map();
    for (const p of st.parties || []) {
      const g = p.game ? here.get(p.game) : null;
      if (!g) continue;
      if (!byGame.has(g.id)) byGame.set(g.id, [g, []]);
      byGame.get(g.id)[1].push(p);
    }
    for (const id of [...fe.parties_open]) if (!byGame.has(id) || byGame.get(id)[1].length < 2) fe.parties_open.delete(id);
    const top = [];
    for (const [id, [g, parties]] of byGame) {
      top.push([g, 0, "elsewhere"]);
      if (parties.length > 1 && fe.parties_open.has(id)) {
        parties.slice().sort((a, b) => (a.state !== "lobby") - (b.state !== "lobby") || String(a.host).localeCompare(String(b.host)))
          .forEach(p => top.push([g, 0, ["party", p.id]]));
      }
    }
    return top;
  };
  // Button 2 on a party's row: the parties close and the cursor goes back to the game's row.
  fe.closeParty = function (row) {
    const [g, , extra] = row;
    if (!g || !(Array.isArray(extra) && extra[0] === "party")) return false;
    fe.parties_open.delete(g.id);
    rebuild();
    fe.cursor = Math.max(0, fe.rows.findIndex(([g0, , e]) => e === "elsewhere" && g0 === g));
    return true;
  };
  // Each game's link mark (the globe, or the two controllers of the party) in this system.
  function refreshMarks() {
    const cat = fe.category();
    const st = fe.link_state;
    if (!cat || !st || !st.others) { fe.marks = {}; return; }
    fliperos.link.marks(cat.key).then(m => { if (fe.category() === cat) fe.marks = m || {}; }).catch(() => {});
  }

  // The folder (the header's "dir:FOLDER" key) of a row inside an open folder
  // (Group by folder); otherwise null.
  function inFolder(row) {
    const [game, level, extra] = row;
    if (!game || !(fe.group_folders && fe.mode === "list")) return null;
    let owner;
    if (level) owner = extra === "main" ? game : extra;
    else if (Array.isArray(extra) && !isGroupHead(extra) && !isGroupItem(extra) && extra[0] !== "party") owner = game;
    else return null;
    return owner && owner.Folder ? "dir:" + owner.Folder : null;
  }

  // keep: the game to put the cursor on; at: the row it was on, for when that
  // game left the list (deleted, hidden): the cursor stays there, as in the
  // classic one, on the game that came after it.
  async function openCategory(i, keep, at) {
    fe.cat = (i + fe.cats.length) % fe.cats.length;
    const cat = fe.cats[fe.cat];
    const ticket = ++fe.loading;
    const data = await fliperos.library.all(cat.key);
    if (ticket !== fe.loading) return;
    fe.every_game = (data.items || []).map(g => gameOf(g, cat));
    applyFilters();
    countNow();
    fe.recent = data.recent || [];
    fe.cursor = at != null ? at : 0;            // (the top stays, as in the classic one: draw_list clamps it to the new list)
    rebuild(keep != null ? keep : fe.positions[cat.key]);   // ("": no game to keep)
    refreshMarks();
  }

  // ── The systems ribbon (switch_category and pick_category) ──
  const PICK_WAIT = 0.6, RIBBON_HOLD = 0.8, RIBBON_FADE = 0.25;
  // (on the tabs, a longer wait: seeing them and picking one took more than 0.6 s)
  const BADGE_WAIT = 1.5;
  // (the diagonal up on the ribbon, up and a side together: up to the tabs and switch;
  // a side that came up to DIAG s before the up takes its system step back)
  const DIAG = 0.15;
  let sideAt = null;
  Object.assign(fe, { pick: 0, picking: false, pick_at: 0, ribbon_until: 0, cat_pos: null, intro: null,
    kinds: [], badge: "all", badge_focus: false, every: [] });

  // ── The tabs above the ribbon (ALL, ARCADE, CONSOLES, COMPUTERS) ──
  // fe.every: every system and every tab's ALL tile (library.categories("every"));
  // a tab's ribbon is cut from it here, with no trip to FliperOS.
  function tabCats(kind) {
    if (!fe.kinds.length) kind = "all";
    const groups = fe.every.filter(c => c.group && c.kind === kind);
    return groups.concat(fe.every.filter(c => !c.group && (kind === "all" || c.kind === kind)));
  }
  async function loadCats() {
    const [kinds, every] = await Promise.all([fliperos.library.kinds(), fliperos.library.categories("every")]);
    fe.kinds = kinds || [];
    fe.every = every || [];
    if (!fe.kinds.some(k => k[0] === fe.badge)) fe.badge = "all";
    fe.cats = tabCats(fe.badge);
    T.remember_logos(fe.every);
  }
  // The tab it opens on: the saved one, else the saved list's, else ALL.
  function startBadge(cfg, want) {
    const kinds = fe.kinds.map(k => k[0]);
    if (kinds.includes(cfg.badge)) return cfg.badge;
    const c = fe.every.find(x => x.key === want);
    return c && kinds.includes(c.kind) ? c.kind : "all";
  }

  // ── The marquee (Pixelcade and ZeDMD): the system's logo, as in the classic one ──
  const IDLE_SECONDS = 30;
  const catName = i => (fe.cats.length ? fe.cats[((i % fe.cats.length) + fe.cats.length) % fe.cats.length].name || "" : "");
  function marqueeLogo(name, before, step) {
    if (SHOT || !name) return;
    fe.announced = name;
    fliperos.marquee("logo", { name, before: before || "", step: step < 0 ? -1 : 1 }).catch(() => {});
  }
  // The marquee's screensaver: IDLE_SECONDS without touching anything, the
  // logo animation; the first touch brings back the current system's logo.
  fe.marquee_idle = false;
  function marqueeIdle(now) {
    const active = fe.last_input || fe.start;
    const idle = now - active >= IDLE_SECONDS;
    if (idle === fe.marquee_idle || SHOT) return;
    fe.marquee_idle = idle;
    const name = idle ? "" : catName(fe.cat);
    if (name) { marqueeLogo(name, "", 1); return; }
    fliperos.marquee("screensaver", { on: idle }).catch(() => {});
  }

  function switchCategory(step) {
    // In a tab with a single system (COMPUTERS with only the custom PC games),
    // the side is the next tab, with the ribbon open: the arrows looked broken
    // (as the classic one, switch_category).
    if (fe.cats.length < 2) {
      if (fe.kinds.length > 1) switchBadge(step);
      return;
    }
    // The ribbon has ends (it does not go round): on the first and the last
    // system it opens, but does not move.
    if (fe.cat + fe.pick + step < 0 || fe.cat + fe.pick + step >= fe.cats.length) step = 0;
    const now = fe.clock();
    // The marquee follows the tile under the ribbon's cursor.
    const before = catName(fe.cat + fe.pick);
    const old = fe.cat_pos == null ? fe.cat : fe.cat_pos;
    if (!fe.anim.ribbon) fe.anim.ribbon = [old, 0, now];
    fe.cat_pos = old + step;
    fe.pick += step;
    fe.pick_at = now;
    fe.picking = true;
    fe.ribbon_until = Infinity;
    // The ribbon opened again before it was gone: the switch's animation that
    // was waiting for it stays still until it closes again (pickCategory or
    // cancelPick); it never plays under the open ribbon.
    holdIntro(Infinity);
    if (step) marqueeLogo(catName(fe.cat + fe.pick), before, step);
  }

  // The switch's animation that has not started yet starts at `start`
  // (Infinity: still, until the ribbon closes). One already playing goes on.
  function holdIntro(start) {
    const intro = fe.intro;
    if (intro && intro.start > fe.clock() && !intro.loading) intro.start = start;
  }

  // A tab to the side, with the ribbon open: the ribbon shows its systems and
  // the list always goes to the tab's ALL (its first one), the animation
  // waiting for the ribbon to close. Still on the tab BADGE_WAIT s, the ribbon
  // closes and the list comes in, as when picking a system.
  async function switchBadge(step) {
    const kinds = fe.kinds.map(k => k[0]);
    if (kinds.length < 2) return;
    const i = Math.max(0, kinds.indexOf(fe.badge));
    fe.badge = kinds[(i + step + kinds.length) % kinds.length];
    const cats = tabCats(fe.badge);
    if (!cats.length) return;
    const now = fe.clock();
    const cat = fe.category();
    const here = 0;
    fe.pick = 0;
    fe.pick_at = now;
    fe.picking = true;
    fe.ribbon_until = Infinity;
    fliperos.sound("move");
    if (cat && cats[0].key === cat.key) {
      fe.cats = cats; fe.cat = here;
      fe.cat_pos = here;
      fe.anim.ribbon = [here - 1.6 * step, 0, now];
      saveFrontend({ badge: fe.badge });
      return;
    }
    keepPosition();
    const pending = fe.intro && fe.intro.start > now ? fe.intro : null;
    const oldUi = pending ? pending.oldUi : fe.last_ui ? fe.last_ui.copy() : null;
    const old = pending ? pending.old : fe.last_screen ? fe.last_screen.copy() : null;
    fe.opened.clear();
    const before = catName(fe.cat);
    fe.cats = cats;
    fe.cat_pos = here;
    fe.anim.ribbon = [here - 1.6 * step, 0, now];
    marqueeLogo(catName(here), before, step);
    // (loading: the new list is not there yet; the ribbon closing meanwhile does not start it)
    const intro = oldUi && old ? (fe.intro = { side: step > 0 ? 1 : -1, start: Infinity, old, oldUi, loading: true }) : null;
    await openCategory(here);
    remember();
    if (intro) intro.loading = false;
    if (intro && fe.intro === intro && !fe.picking) intro.start = Math.max(fe.ribbon_until, fe.clock());
  }

  function cancelPick() {
    // The ribbon goes back to the list's system (and the marquee with it).
    if (fe.pick % Math.max(1, fe.cats.length)) marqueeLogo(catName(fe.cat), catName(fe.cat + fe.pick), fe.pick > 0 ? -1 : 1);
    fe.cat_pos = (fe.cat_pos == null ? fe.cat : fe.cat_pos) - fe.pick;
    fe.pick = 0;
    fe.picking = false;
    fe.badge_focus = false;
    fe.ribbon_until = fe.clock() + 0.4;
    holdIntro(fe.ribbon_until);
  }

  async function pickCategory(now) {
    const step = fe.pick;
    fe.pick = 0;
    fe.picking = false;
    fe.badge_focus = false;
    const hold = now ? 0 : RIBBON_HOLD, at = fe.clock();
    fe.ribbon_until = at + hold + RIBBON_FADE;
    // Back on the same system: a still animation (the ribbon reopened before
    // it) waits only for the ribbon to be gone again.
    if (!(step % fe.cats.length)) { holdIntro(fe.ribbon_until); return; }
    keepPosition();
    // A switch still waiting (the ribbon reopened before it): the old screen is
    // still the one on view, not the list loaded behind it.
    const pending = fe.intro && fe.intro.start > at ? fe.intro : null;
    const oldUi = pending ? pending.oldUi : fe.last_ui ? fe.last_ui.copy() : null;
    const old = pending ? pending.old : fe.last_screen ? fe.last_screen.copy() : null;
    fe.opened.clear();
    const before = catName(fe.cat);
    if (catName(fe.cat + step) !== fe.announced) marqueeLogo(catName(fe.cat + step), before, step);
    // The old screen stays still while the new list loads (start Infinity:
    // view.js shows intro.old until then). Set only after the load, the new
    // system showed for some frames, went back to the old screen and only then
    // came in with the switch's animation.
    const intro = oldUi && old ? (fe.intro = { side: step > 0 ? 1 : -1, start: Infinity, old, oldUi }) : null;
    await openCategory(fe.cat + step);
    remember();
    // The new list comes in only after the ribbon is gone, with button 1 too:
    // when it ends now (ribbon_until; Infinity if it opened again meanwhile).
    if (intro && fe.intro === intro) intro.start = Math.max(fe.ribbon_until, fe.clock());
  }

  // ── The filter (button 5): /sdk/gamefilter.js over every game of the list ──
  // The index (each criterion's values, the search's text) is made once per
  // list: typing only looks in it. A favourite changed makes it again.
  let filterIndex = null, filterMenu = null;
  function indexNow() {
    if (!filterIndex || filterIndex.games !== fe.every_game) {
      const cat = fe.category(), facts = new Map(fe.every.filter(c => !c.group).map(c => [c.key, c]));
      const none = { key: "", name: "", kind: "console" };
      filterIndex = new GameFilter.Index(fe.every_game, fe.filters, cat && cat.group ? cat.kind : null,
        g => facts.get(g._sdk.system) || none);
    }
    return filterIndex;
  }

  function applyFilters() {
    const index = indexNow(), state = fe.filterState();
    fe.games = index.apply(state);
    fe.filter_text = index.chips(state).map(c => c[1]).join("  ");
  }

  // The ribbon's number: the parents the filter leaves, as the classic one's filtered().
  function countNow() {
    const cat = fe.category(), n = tree(fe.games).length;
    if (!cat || cat.count === n) return;
    cat.count = n;
    if (!SHOT) fliperos.call("frontend", { data: { counts: { [cat.key]: n } } }).catch(() => {});
  }

  function openFilters() {
    if (!fe.category()) return;
    filterMenu = new GameFilter.Menu(indexNow(), fe.filterState(), fe.game(), fe.mode !== "list");
    fe.overlay = "filter";
    fe.ov = filterMenu.view();
    swapSide(true);
  }

  // In list mode the filter swaps places with the game's card (view.js
  // side_swap); swapping again halfway goes on from where it was.
  function swapSide(opening) {
    if (fe.mode !== "list") return;
    const now = fe.clock();
    fe.abs_now = now;
    const t = V.side_swap(fe, now);
    const start = t === null ? now : now - (opening ? t : 1 - t) * 0.3;
    fe.side_swap = [start, opening, opening ? null : fe.ov];
  }

  function filterAct(a) {
    const typing = filterMenu.typing, did = filterMenu.act(a);
    if (did === "changed") filterChanged(filterMenu.state);
    if (filterMenu.typing !== typing) {
      fliperos.input.text(filterMenu.typing).catch(() => {});
      if (typing) saveFilters();        // (the search is written once, not at each letter)
    }
    if (did === "close") { swapSide(false); fe.overlay = null; fe.ov = null; countNow(); return; }
    fe.ov = filterMenu.view();
  }

  function filterChanged(state) {
    const cat = fe.category(), g = fe.game(), parts = GameFilter.split(state);
    [fe.filter_by, fe.ctrl_by, fe.crit_by].forEach((kept, i) => {
      if (parts[i] == null) delete kept[cat.key]; else kept[cat.key] = parts[i];
    });
    if (!filterMenu || !filterMenu.typing) saveFilters();
    applyFilters();
    fe.cursor = fe.top = 0;
    rebuild(g && !state.similar ? g.Name : "");
    // The most alike first, not a group's header.
    if (state.similar) fe.cursor = Math.max(0, fe.rows.findIndex(([x, , extra]) => x && !isElsewhere(extra) && !isGroupItem(extra)));
  }

  function saveFilters() {
    saveFrontend({ filters: fe.filter_by, control_filters: fe.ctrl_by, criteria: fe.crit_by });
  }

  // Tab > SIMILAR GAMES: the list with the ones like the game under the cursor.
  function showSimilar(g) {
    const state = fe.filterState();
    state.similar = indexNow().gameId(g);
    filterMenu = null;
    filterChanged(state);
    countNow();
  }

  // ── Letter mode: holding up or down 3 s, letter by letter ──
  const LETTERS = 3.0, LRATE0 = 3.0, LRATE1 = 10.0, LSPEEDUP = 0.8, LETTER_IDLE = 2.0;
  const firstLetter = g => { const c = V.short_title(g).slice(0, 1).toUpperCase(); return c >= "A" && c <= "Z" ? c : "#"; };

  function letterJump(step, wrap) {
    if (!fe.rows.length) return;
    const letters = [];
    fe.rows.forEach(([g, level, extra], i) => {
      if (level || !g || (Array.isArray(extra) && extra[0] === "in")) return;
      const c = firstLetter(g);
      if (!letters.length || letters[letters.length - 1][0] !== c) letters.push([c, i]);
    });
    if (!letters.length) return;
    const here = fe.rows[fe.cursor][0] ? firstLetter(fe.rows[fe.cursor][0]) : null;
    let idx = Math.max(0, letters.findIndex(([c]) => c === here));
    idx = wrap ? (idx + step + letters.length) % letters.length : Math.max(0, Math.min(letters.length - 1, idx + step));
    fe.cursor = letters[idx][1];
    fe.letter = [letters[idx][0], Infinity];
    if (fe.letter_mode) fe.letter_mode.last = fe.clock();
  }

  // ── Scrape by itself: a game idle AUTO_SCRAPE s without some art looks for what is missing ──
  const AUTO_SCRAPE = 2.0;
  const autoTried = new Set();
  function autoScrapeTick(now) {
    const g = fe.game();
    if (SHOT || !g || fe.overlay || fe.letter_mode || fe.picking) { fe.rest = null; return; }
    if (!fe.rest || fe.rest[0] !== g.id) { fe.rest = [g.id, now]; return; }
    if (now - fe.rest[1] >= AUTO_SCRAPE && fe.saved_at !== g.id) { fe.saved_at = g.id; remember(); }
    if (now - fe.rest[1] < AUTO_SCRAPE || fe.scraping || autoTried.has(g.id)) return;
    autoTried.add(g.id);
    // (the backend decides: it only looks for what is missing, and not again for 30 days)
    fliperos.call("scrape", { id: g.id, auto: true }).then(ok => { if (ok) fe.scraping = g.id; }).catch(() => {});
  }

  // A game's new art: its letters again and its cached pictures dropped.
  fe.artVer = {};
  fliperos.on("scraped", ev => {
    fe.scraping = null;
    const g = fe.games.find(x => x.id === ev.id);
    if (!ev.auto) fe.say(ev.files ? ev.files + " FILES" : "NOTHING FOUND");
    else if (ev.more && fe.game() && fe.game().id === ev.id) fe.say("ART DOWNLOADED");
    if (!g || !(ev.files || ev.more)) return;
    fe.artVer[ev.id] = (fe.artVer[ev.id] || 0) + 1;
    fe.media.clear();
    fe.descriptions.delete(ev.id);
    fliperos.library.game(ev.id).then(d => { if (d) { g.art = d.art || g.art; g._sdk.art = g.art; } }).catch(() => {});
  });

  // The automatic scrape (the backend's or the service's) brought art: its
  // games with the new address and their letters again (the open list's).
  fliperos.on("art", ev => {
    const ids = new Set(ev.items || []);
    if (!ids.size) return;
    ids.forEach(id => { fe.artVer[id] = (fe.artVer[id] || 0) + 1; fe.descriptions.delete(id); });
    fe.media.clear();
    fe.games.filter(g => ids.has(g.id)).slice(0, 40).forEach(g => {
      fliperos.library.game(g.id).then(d => { if (d) { g.art = d.art || g.art; g._sdk.art = g.art; } }).catch(() => {});
    });
  });

  // The Tab boxes (the automatic scrape and the BIOS downloader): read every
  // second while the Tab is open.
  fe.status = null;
  let statusAt = -1e9;
  // ── Tab > Frontend options > Frontend sounds (the classic one's sounds_act) ──
  // Up and down the row, left and right the volume (on PAUSE MUSIC, on and
  // off), 1 opens the picker (on volume rows, plays), 4 plays and 5 goes back
  // to the default. Each change counts at once and is saved (the backend).
  // ── Attract mode (attract_tick): idle ATTRACT s, a random game every STEP s ──
  const ATTRACT = 60, ATTRACT_STEP = 30;
  function attractTick(now) {
    if (SHOT || now - (fe.last_input || fe.start) < ATTRACT || (fe.overlay && fe.overlay !== "guide") || fe.letter_mode || fe.picking) {
      fe.attract_next = fe.attract_home = null;
      return;
    }
    if (fe.attract_next != null && now < fe.attract_next) return;
    if (fe.attract_next == null) fe.attract_home = [fe.cursor, fe.game()];
    fe.attract_next = now + ATTRACT_STEP;
    const picks = [];
    fe.rows.forEach(([g, level, extra], i) => { if (!level && g && !(Array.isArray(extra) && extra[0] === "in") && i !== fe.cursor) picks.push(i); });
    if (picks.length) { fe.overlay = null; fe.cursor = picks[Math.floor(Math.random() * picks.length)]; }
  }

  // The waking touch: the cursor goes back to where the person was, and the touch counts there.
  function attractRestore() {
    const home = fe.attract_home;
    fe.attract_next = fe.attract_home = null;
    if (!home) return;
    const [cursor, game] = home;
    const i = game ? fe.rows.findIndex(r => r[0] && r[0].id === game.id) : -1;
    fe.cursor = i >= 0 ? i : Math.min(cursor, fe.rows.length - 1);
  }

  // ── The game's achievements (the trophy) ──
  // ── The game's "+" page ──
  // ── Tab > Hidden games: button 1 brings the picked one back ──

  // ── The clones dialog (full screen and grid: a parent with clones) ──
  function openClones(g, clones) {
    const rows = [["MAIN SET", g]].concat(clones.map(c => [V.variant(c, g).toUpperCase(), c]));
    fe.overlay = "clones";
    fe.ov = { rows, sel: 0, prev: 0, sel_t: -9, t0: fe.clock(), origin: fe.sel_rect ? fe.sel_rect.slice() : null };
  }

  function clonesAct(a) {
    const ov = fe.ov, n = ov.rows.length, now = fe.clock();
    if (ov.pick_t || ov.close_t) return;
    if (a === "up" || a === "down") {
      ov.prev = V.clones_pos(ov, now); ov.sel_t = now;
      ov.sel = (ov.sel + (a === "down" ? 1 : -1) + n) % n;
    } else if (a === "b3" || a === "b6") {
      ov.prev = V.clones_pos(ov, now); ov.sel_t = now;
      ov.sel = Math.max(0, Math.min(n - 1, ov.sel + (a === "b3" ? -5 : 5)));
    }
    // (in shot, as the classic one's --shot: the frame is already on the row, no slide)
    if (fe.shot && ["up", "down", "b3", "b6"].includes(a)) ov.prev = ov.sel;
    // (in shot the clock stands still: as the classic one's --shot, no flash, the dialog goes at once)
    if (a === "b1") {
      fe.version = ov.rows[ov.sel][1];
      if (fe.shot) openGameMenu(fe.game(), true);
      else ov.pick_t = now;
    } else if (a === "b2" || a === "esc") {
      if (fe.shot) { fe.overlay = null; fe.ov = null; }
      else ov.close_t = now;
    }
  }

  function clonesTick(now) {
    const ov = fe.ov;
    if (ov.pick_t && now >= ov.pick_t + V.CLONES_FLASH + V.CLONES_CLOSE) {
      openGameMenu(fe.game(), true);
    } else if (ov.close_t && now >= ov.close_t + V.CLONES_CLOSE) {
      fe.overlay = null; fe.ov = null;
    }
  }

  // ── The Tab menu (the game options and the frontend's, in frontend.json) ──
  const COIN_MINUTES = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 45, 50, 60];
  const OPT = { mode: 5, transition: 6, clones: 7, folders: 8, hidden: 9, controls: 10, sounds: 11, power: 12, commercial: 13, coin: 14, tsounds: 15, theme: 16 };

  // FRONTEND OPTIONS > THEME: the installed themes that have the frontend.
  fe.themes = [];
  fe.theme_pick = 0;
  // This theme's settings (THEME OPTIONS): the view, each view's animation and
  // THEME SOUNDS, in ~/.config/fliperos/themes/fliperos.json.
  function saveTheme(patch) {
    Object.assign(fe.theme_settings, patch);
    return fliperos.settings.set(fe.theme_settings).catch(() => null);
  }

  function saveFrontend(data) {
    return fliperos.call("frontend", { data }).then(r => {
      if (r && "commercial" in r) {
        fe.commercial = r.commercial;
        fe.credit_until = Date.now() / 1000 + (r.credit || 0);
      }
      return r;
    }).catch(() => null);
  }
  fe.saveFrontend = saveFrontend;

  // The classic one's remember: where the cursor is (the view, the system, the
  // game and each system's positions) in frontend.json, which opens it there again.
  function remember() {
    keepPosition();
    const cat = fe.category(), g = fe.game();
    return saveFrontend({ category: cat ? cat.key : "", badge: fe.badge, game: g ? g.Name : "", positions: fe.positions });
  }
  fe.remember = remember;


  // ── Tab > Classify, Rename and Delete this game ──
  // ── The Tab: FliperOS's menu (fliperos.menu), the same in every theme, with
  // this theme's THEME OPTIONS (the view and the view's animation) ──
  function transitionItem() {
    return { key: "transition", label: "TRANSITION",
      values: V.TRANSITION_CHOICES[fe.mode].map(n => [n, V.TRANSITION_NAMES[n] || n.toUpperCase()]), value: V.transition(fe) };
  }

  function openMenu() {
    const g = fe.game();
    const items = [{ key: "mode", label: "VIEW", values: [["list", "LIST"], ["full", "FULL SCREEN"], ["flow", "GRID"]], value: fe.mode },
      transitionItem()];
    fe.overlay = "menu"; fe.ov = {};
    fliperos.menu.open({
      game: g ? g._sdk : null,
      options: items, similar: true,
      background: (surf, t) => fe.bg.draw(surf, t),
      under: () => fe.back.canvas, over: overMenu, say: (text, seconds) => fe.say(text, seconds),      // (the menu blends over the list as the classic one: pygame's arithmetic)
      onLeave: remember,
      onOption(key, value) {
        if (key === "mode") {
          fe.setMode(value);
          saveTheme({ mode: fe.mode });
          Object.assign(items[1], transitionItem());   // the new view's animations
        } else if (key === "transition") {
          fe.transitions = Object.assign({}, fe.transitions, { [fe.mode]: value });
          saveTheme({ transitions: fe.transitions });
        }
      },
    }).then(r => {
      fe.overlay = null; fe.ov = null;
      if (!r) return;
      const f = r.frontend || {};
      const cur = fe.game();
      let again = false;
      if ("clones" in f) { fe.show_clones = f.clones; again = true; }
      if ("folders" in f) { fe.group_folders = f.folders; again = true; }
      if ("power_exit" in f) fe.power_exit = f.power_exit;
      if ("coin_minutes" in f) fe.coin_minutes = f.coin_minutes;
      if ("commercial" in f) {
        fe.commercial = !!fliperos.boot.commercial;
        fe.credit_until = Date.now() / 1000 + (fliperos.boot.credit || 0);
      }
      fe.sounds = fliperos.boot.sounds || fe.sounds;
      if (fe.sounds) fe.theme_sounds_on = fe.sounds.theme_sounds_on !== false;
      if (r.deleted) { stopVideo(); fe.media.clear(); }
      if (r.controls) refreshGuide();
      if (r.refresh) openCategory(fe.cat, r.keep || (cur && !r.deleted ? cur.Name : ""), fe.cursor);
      else if (again) rebuild(cur ? (cur.CloneOf && !fe.show_clones ? cur.CloneOf : cur.Name) : null);
      if (r.action === "similar" && cur) showSimilar(cur);
      if (r.say) fe.say(r.say[0], r.say[1]);
    }).catch(() => { fe.overlay = null; fe.ov = null; });
  }

  // The guide again (Frontend controls changed the functions or its layout).
  function refreshGuide() {
    fliperos.controls().then(gd => { fe.guide = gd; }).catch(() => {});
  }

  // The first time the frontend opens, as in the classic one: Frontend
  // controls, for the user to say what each button does, then the guide.
  function firstControls() {
    fe.overlay = "menu"; fe.ov = {};
    fliperos.menu.controls({ background: (surf, t) => fe.bg.draw(surf, t), under: () => fe.back.canvas,
      over: overMenu, say: (text, seconds) => fe.say(text, seconds) }).then(r => {
      fe.overlay = null; fe.ov = null;
      if (!r || !r.controls) return;
      fliperos.controls().then(gd => {
        fe.guide = gd;
        if (r.guide && gd && !fe.overlay) { fe.overlay = "guide"; fe.ov = {}; }
      }).catch(() => {});
    }).catch(() => { fe.overlay = null; fe.ov = null; });
  }

  // The viewing mode (list, full screen, grid), on the same game.
  fe.setMode = function (mode) {
    const g = fe.game();
    fe.mode = mode;
    rebuild(g ? g.Name : null);
  };

  function keepPosition() {
    const g = fe.game(), cat = fe.category();
    if (g && cat) fe.positions[cat.key] = g.Name;
  }

  // ── The controls ──
  function move(d, wrap) {
    if (!fe.rows.length) return;
    const last = fe.rows.length - 1;
    if (wrap !== false && d > 0 && fe.cursor === last) fe.cursor = 0;
    else if (wrap !== false && d < 0 && fe.cursor === 0) fe.cursor = last;
    else fe.cursor = Math.max(0, Math.min(last, fe.cursor + d));
  }

  function toggleRow() {
    const row = fe.rows[fe.cursor];
    if (!row) return false;
    const [game, level, extra] = row;
    if (!game && Array.isArray(extra) && extra[0] === "group") {
      // (the classic one: the header opens or closes; open, the cursor goes to its first game)
      if (fe.groups_open.has(extra[1])) fe.groups_open.delete(extra[1]); else fe.groups_open.add(extra[1]);
      rebuild();
      if (fe.groups_open.has(extra[1])) fe.cursor += 1;
      return true;
    }
    if (game && extra === "elsewhere" && V.link_parties(fe, game).length > 1) {
      if (fe.parties_open.has(game.id)) fe.parties_open.delete(game.id); else fe.parties_open.add(game.id);
      rebuild();
      if (fe.parties_open.has(game.id)) fe.cursor += 1;
      return true;
    }
    // A game with clones in the list: the [+] opens or closes them (open, the
    // cursor goes to MAIN SET), as in the classic one.
    if (fe.mode === "list" && game && level === 0 && Array.isArray(extra) && extra[0] !== "in" && extra[0] !== "party" && extra.length) {
      if (fe.opened.has(game.Name)) fe.opened.delete(game.Name); else fe.opened.add(game.Name);
      rebuild();
      if (fe.opened.has(game.Name)) fe.cursor += 1;
      return true;
    }
    return false;
  }

  // Button 1 on a game: the game menu (in commercial mode without time, the notice).
  function play() {
    const g = fe.game();
    if (!g) return;
    const row = fe.rows[fe.cursor];
    const clones = row && Array.isArray(row[2]) && row[2][0] !== "in" && row[2][0] !== "group" && row[2][0] !== "party" ? row[2] : null;
    if (fe.mode !== "list" && fe.show_clones && clones && clones.length && !(fe.commercial && fe.left() <= 0)) {
      openClones(g, clones);
      return;
    }
    if (fe.commercial && fe.left() <= 0) {
      fe.nag_at = fe.clock();
      fe.say("INSERT COIN");
      fliperos.buzz("error");
      fliperos.sound("alert");
      return;
    }
    openGameMenu(g, false);
  }

  // The game menu is FliperOS's (fliperos.menu.game), the same in every
  // theme; the launch animation is this theme's: the TV switching off, over
  // the screen with the menu as it was at PLAY.
  function openGameMenu(g, keepDim) {
    fe.overlay = "menu"; fe.ov = {};
    // (the favourite at once, with the menu still open: the list behind it, as in the classic one)
    const fav = on => { g.Favourite = on ? "1" : ""; g._sdk.favourite = !!on; favChanged(g); };
    fliperos.menu.game({ game: g._sdk, keep_dim: keepDim, background: (surf, t) => fe.bg.draw(surf, t), under: () => fe.back.canvas, over: overMenu, say: (text, seconds) => fe.say(text, seconds), onFavourite: fav }).then(r => {
      fe.overlay = null; fe.ov = null;
      if (!r) return;
      if (r.say) fe.say(r.say[0], r.say[1]);
      // (r.pending: FliperOS's bar or question comes first; the TV only switches off for a game
      // that opens at once, as in the classic one, or it went dark and came back on the bar)
      if (r.action === "play" && r.pending) launchNow();
      else if (r.action === "play") { fe.overlay = "launch"; fe.launch_anim = { start: performance.now() / 1000, frame: r.frame, done: false }; }
    }).catch(() => { fe.overlay = null; fe.ov = null; });
  }

  // The TV switching off (the classic one's tv_off) and the game opening at its end.
  function launchTick() {
    const an = fe.launch_anim;
    if (!an) return;
    const age = performance.now() / 1000 - an.start;
    if (an.frame) fe.back.blit(an.frame, [0, 0]);
    V.tv_off(fe.back, age);
    if (age >= V.TV.end && !an.done) {
      an.done = true;
      launchNow();
    }
  }

  // The game menu: the pressed tile animates (POP_ACT) and only then comes the effect.
  function toggleFav() {
    const g = fe.game();
    if (!g) return Promise.resolve(false);
    return fliperos.favourite(g.id, g.Favourite !== "1").then(on => {
      g.Favourite = on ? "1" : ""; g._sdk.favourite = !!on;
      fe.say(on ? "ADDED TO FAVOURITES" : "REMOVED FROM FAVOURITES");
      favChanged(g);
      return on;
    });
  }

  // A favourite changed: as in the classic one, the list filters again at once
  // and the other modes at their next rebuild (toggle_fav rebuilds only the list).
  function favChanged(g) {
    filterIndex = null;
    applyFilters();
    if (fe.mode === "list") { countNow(); rebuild(g.Name); }
  }

  // FliperOS did not open the game at once (the bar of what is missing, its
  // question, INSERT COIN): the TV comes back on, or its screen stays black.
  fliperos.on("launch", ev => {
    if (ev.opened) return;
    fe.launch_anim = null;
    if (fe.overlay === "launch") fe.overlay = null;
  });

  function launchNow() {
    const g = fe.game();
    if (!g) return;
    remember();
    stopVideo();
    fliperos.launch(g.id);
  }

  // ── The controls, as in the classic one: a touch plays its sound (sfx_for)
  // and goes to act; holding repeats through inputTick (the SDK's repeats do
  // not count here). Screenshots and tests press through fe.press.
  const SOUND_OF = { up: "move", down: "move", left: "move", right: "move", b3: "move", b6: "move",
    b1: "enter", start: "enter", tab: "enter", b4: "enter", b5: "enter", b2: "back" };
  const ALERT_OVERLAYS = ["exit", "delete", "storage"];
  const FIRST = 0.4, RATE0 = 6.0, RATE1 = 30.0;
  const repeat = {};
  fe.acc = 0;

  function sfxFor(a) {
    const event = SOUND_OF[a];
    if (!event) return;
    const o = fe.overlay, ov = fe.ov || {};
    // Picking a shortcut's key or button, each press is the pick.
    if (o === "exitkey" || o === "exitpad" || (o === "controls" && ov.wait)) return;
    if (o === "clones" && (ov.pick_t || ov.close_t)) return;   // the press flashes and the dialog closes
    if (o === "popup") {
      if (ov.act) return;                       // the pressed tile is still animating
      if (a === "b1") {
        const tiles = fe.popup_tiles();
        const tile = tiles.length ? tiles[((ov.sel % tiles.length) + tiles.length) % tiles.length] : null;
        if (tile && tile.kind === "play") return;   // PLAY: only the "Open game" (at launch)
      }
    }
    fliperos.sound(event);
  }

  function press(a) {
    fe.last_input = fe.clock();
    if (fe.attract_next != null) attractRestore();
    sfxFor(a);
    act(a);
  }
  fe.press = press;
  fliperos.input.on(ev => { if (ev.type === "press" && !ev.repeat) press(ev.action); });

  // The mouse: FliperOS draws the arrow and sends "mousemove" at its tip; over
  // a game it picks it (its buttons come as b1 and b2, the wheel up and down).
  let hover = null;
  canvas.addEventListener("mousemove", e => {
    const r = canvas.getBoundingClientRect();
    const x = (e.clientX - r.left) * canvas.width / r.width, y = (e.clientY - r.top) * canvas.height / r.height;
    let t = null;
    for (let i = V.HITS.length - 1; i >= 0 && !t; i--) {
      const [[hx, hy, hw, hh], target] = V.HITS[i];
      if (x >= hx && x < hx + hw && y >= hy && y < hy + hh) t = target;
    }
    if (t && (!hover || hover[1] !== t[1])) act("goto:" + t[1]);
    hover = t;
  });

  // The classic one's tick: the repeats while held, the acceleration and letter mode.
  function inputTick() {
    const now = performance.now() / 1000;
    const dt = Math.min(0.1, now - (fe.last_tick == null ? now : fe.last_tick));
    fe.last_tick = now;
    const held = a => fliperos.input.held(a);
    if (fe.overlay && !["filter", "classify", "rename", "more", "sndpick"].includes(fe.overlay)) return;
    // Letter mode ends after LETTER_IDLE seconds without moving.
    if (fe.letter_mode && held("up") == null && held("down") == null && fe.clock() - fe.letter_mode.last > LETTER_IDLE) {
      fe.letter_mode = null; fe.letter = null;
    }
    for (const a of ["up", "down"]) {
      const h = held(a);
      if (h == null) { delete repeat[a]; continue; }
      if (fe.overlay) {
        // In the menus, the plain repeat (no acceleration).
        if (!(a in repeat)) repeat[a] = now + FIRST;
        else if (now >= repeat[a]) { repeat[a] = now + 0.12; fliperos.sound("move"); act(a); }
        continue;
      }
      const step = a === "down" ? 1 : -1;
      if (fe.letter_mode) {
        // Holding in letter mode: repeats the letter, slowly and then faster.
        const lheld = fe.clock() - fe.letter_mode.press;
        if (lheld >= FIRST && now >= (repeat[a] || 0)) {
          const rate = lheld < LSPEEDUP ? LRATE0 : Math.min(LRATE1, LRATE0 + (lheld - LSPEEDUP) * 9);
          letterJump(step, false);
          fliperos.sound("move");
          repeat[a] = now + 1 / rate;
        }
      } else if (h >= LETTERS) {
        // 3 s holding: letter mode starts, already moving.
        fe.letter_mode = { press: fe.clock() - FIRST, last: fe.clock() };
        letterJump(step, false);
        fliperos.sound("move");
        repeat[a] = now + 1 / LRATE0;
      } else if (h >= FIRST) {
        const k = Math.min(1, (h - FIRST) / (LETTERS - FIRST));
        fe.acc += (RATE0 + (RATE1 - RATE0) * Math.pow(k, 1.5)) * dt;
        const n = Math.trunc(fe.acc);
        if (n) {
          fe.acc -= n;
          const before = fe.cursor;
          move(step * n * (fe.mode === "flow" ? V.grid_cols(fe) : 1), false);
          // Holding: one tick only when the list moved (at its end, nothing).
          if (fe.cursor !== before) { fliperos.buzz("up"); fliperos.sound("move"); }
        }
      }
    }
    for (const [a, gap] of [["left", 0.5], ["right", 0.5], ["b3", 0.18], ["b6", 0.18]]) {
      const h = held(a);
      if (h == null || fe.overlay) continue;
      if (h >= gap && now >= (repeat[a] || 0)) {
        repeat[a] = now + (a === "left" || a === "right" ? 0.35 : 0.15);
        sfxFor(a);
        act(a);
      }
    }
  }

  function act(a) {
    if (fe.overlay) { overlayAct(a); return; }
    listAct(a);
  }

  function overlayAct(a) {
    if (fe.overlay === "guide") {
      // The controls guide: the directions do nothing; any other button closes it.
      if (!["up", "down", "left", "right"].includes(a)) { fe.overlay = null; fe.ov = null; afterGuide(); }
      return;
    }
    if (fe.overlay === "radarask") {
      if (["left", "right", "up", "down"].includes(a)) fe.ov.sel ^= 1;
      else if (a === "b1" || a === "b2") {
        const on = a === "b1" && fe.ov.sel === 0;
        fe.overlay = null; fe.ov = null;
        fliperos.call("radar", { op: "answer", on }).then(setRadar).catch(() => {});
      }
      return;
    }
    if (fe.overlay === "clones") { clonesAct(a); return; }
    if (fe.overlay === "filter") { filterAct(a); return; }
    if (fe.overlay === "exit") {
      if (["left", "right", "up", "down"].includes(a)) fe.ov.sel ^= 1;
      else if (a === "b1") {
        if (fe.ov.sel === 0) {
          if (!SHOT) fliperos.marquee("home").catch(() => {});
          remember().then(() => fliperos.exit());
        }
        else { fe.overlay = null; fe.ov = null; }
      }
      else if (a === "b2") { fe.overlay = null; fe.ov = null; }
      return;
    }
  }

  function listAct(a) {
    if (a.startsWith("goto:")) {
      // The mouse over a game of the list or the grid (V.HITS).
      if (!fe.picking && fe.rows.length) fe.cursor = Math.max(0, Math.min(fe.rows.length - 1, +a.slice(5) || 0));
      return;
    }
    if (fe.picking) {
      // The ribbon moving: left and right go on in it, 1 picks, 2 goes back to
      // the previous system; another button picks and does what it does. Down,
      // with a drive, goes to the PHYSICAL MEDIA row (stripAct).
      if (fe.strip != null) { stripAct(a); return; }
      if (fe.badge_focus) {
        // On the tabs: left and right change the tab; down or 1 go back to the
        // systems; 2 closes the ribbon.
        if (a === "left" || a === "right") switchBadge(a === "right" ? 1 : -1);
        else if (a === "down" || a === "b1") { fe.badge_focus = false; fe.pick_at = fe.clock(); }
        else if (a === "b2") cancelPick();
        return;
      }
      // Up, the tabs (still on them, the ribbon closes by itself too).
      if (a === "up" && fe.kinds.length) {
        fe.badge_focus = true; fe.pick_at = fe.clock();
        if (sideAt && fe.pick_at - sideAt[1] <= DIAG) {
          const step = sideAt[0];
          sideAt = null;
          switchCategory(-step);
          fe.badge_focus = true;
          switchBadge(step);
        }
        return;
      }
      if (a === "down" && fe.devices.length) { fe.strip = 0; return; }
      if (a === "left" || a === "right") {
        const step = a === "right" ? 1 : -1;
        if (fe.kinds.length && fliperos.input.held("up") != null) { fe.badge_focus = true; switchBadge(step); return; }
        switchCategory(step);
        sideAt = [step, fe.clock()];
        return;
      }
      if (a === "b2") { cancelPick(); return; }
      const picked = pickCategory(a === "b1");
      if (a === "b1") { return; }
      // (the key acts on the new system's list, as in the classic one, where the pick is
      // synchronous: here the list comes later, and the key would move the old one)
      picked.then(() => listAct(a));
      return;
    }
    const nowc = fe.clock();
    if (fe.ribbon_until > nowc + RIBBON_FADE && fe.ribbon_until !== Infinity) {
      // The ribbon still showing with the number of games: moving the list closes it.
      fe.ribbon_until = nowc + RIBBON_FADE;
      // (an intro still waiting for its list, start Infinity, keeps waiting)
      if (fe.intro && fe.intro.start !== Infinity && fe.intro.start > fe.ribbon_until) fe.intro.start = fe.ribbon_until;
    }
    const page = { list: V.list_geom()[0][3], full: 1, flow: V.grid_cols(fe) * (fe.vertical ? 3 : 2) }[fe.mode];
    if (fe.letter_mode && (a === "up" || a === "down")) {
      // In letter mode, each touch moves one letter; holding repeats it (inputTick).
      fe.letter_mode.press = fe.clock();
      letterJump(a === "down" ? 1 : -1, true);
      repeat[a] = performance.now() / 1000 + FIRST;
      return;
    }
    if (fe.letter_mode) { fe.letter_mode = null; fe.letter = null; }
    if (a === "up" || a === "down") {
      move((a === "down" ? 1 : -1) * (fe.mode === "flow" ? V.grid_cols(fe) : 1));
      repeat[a] = performance.now() / 1000 + FIRST;
      fe.acc = 0;
    }
    else if (a === "b3") move(-page);
    else if (a === "b6") move(page);
    else if (a === "left" || a === "right") {
      const step = a === "right" ? 1 : -1;
      if (fe.mode === "flow") {
        const col = fe.cursor % V.grid_cols(fe);
        const edge = (step < 0 && col === 0) || (step > 0 && (col === V.grid_cols(fe) - 1 || fe.cursor === fe.rows.length - 1));
        if (!edge) { move(step); return; }
      }
      switchCategory(step);
    } else if (a === "start") {
      fe.setMode(MODES[(MODES.indexOf(fe.mode) + 1) % MODES.length]);
      fe.say(MODE_NAMES[fe.mode]);
      saveTheme({ mode: fe.mode });
    } else if (a === "tab") {
      openMenu();
    } else if (a === "b1") {
      if (!toggleRow()) play();
    } else if (a === "b2") {
      // In an open group, clone or folder: closes it and goes back to the header
      // (or the parent); otherwise asks whether to leave. In commercial mode
      // (kiosk) the customer does not close the frontend.
      const row = fe.rows[fe.cursor] || [null, 0, null];
      const [g, level, parent] = row;
      const headOf = key => Math.max(0, fe.rows.findIndex(([g0, , e]) => !g0 && isGroupHead(e) && e[1] === key));
      if (isGroupItem(parent)) {
        fe.groups_open.delete(parent[1]);
        rebuild();
        fe.cursor = headOf(parent[1]);
        fe.closed_group = fe.clock();
      } else if (level) {
        const owner = parent === "main" ? g : parent;
        fe.opened.delete(owner.Name);
        rebuild(owner.Name);
        fe.closed_group = fe.clock();
      } else if (inFolder(row)) {
        const key = inFolder(row);
        fe.groups_open.delete(key);
        rebuild();
        fe.cursor = headOf(key);
        fe.closed_group = fe.clock();
      } else if (fe.closeParty && fe.closeParty(row)) {
        fe.closed_group = fe.clock();
      } else if (!fe.commercial) {
        fe.overlay = "exit"; fe.ov = { sel: 1 };
      }
    } else if (a === "b4") {
      toggleFav();
    } else if (a === "b5") {
      openFilters();
    } else if (a === "esc" && fe.commercial && fe.clock() - (fe.closed_group || 0) > 0.3) {
      // The keyboard's Esc (the operator) closes the frontend even in commercial
      // mode; the controller's button 2 (the customer) does not.
      fe.overlay = "exit"; fe.ov = { sel: 1 };
    }
  }

  // The PHYSICAL MEDIA row: left and right go through the drives, up goes back
  // to the systems ribbon, 1 reads the disc (FliperOS's screens, fliperos.flow)
  // and 2 closes it all.
  function stripAct(a) {
    const n = fe.devices.length;
    if (!n) { fe.strip = null; return; }
    fe.strip %= n;
    if (a === "left" || a === "right") fe.strip = (fe.strip + (a === "right" ? 1 : -1) + n) % n;
    else if (a === "up") { fe.strip = null; fe.pick_at = fe.clock(); }
    else if (a === "b2") { fe.strip = null; cancelPick(); }
    else if (a === "b1") fliperos.media.open(fe.devices[fe.strip].key).catch(() => {});
  }

  // FliperOS's screens (fliperos.flow): the theme only draws them; while one is
  // open FliperOS takes the controls. The page's clock for the boot from media
  // animations (when the screen opened, when the disc went in).
  function setFlow(screen) {
    const was = fe.flow;
    fe.flow = screen || null;
    if (!fe.flow) return;
    if (!was || was.kind !== fe.flow.kind) fe.flow_since = fe.clock();
    if (fe.flow.inserted && !(was && was.inserted)) fe.flow_inserted = fe.clock();
  }
  fliperos.on("flow", ev => setFlow(ev.screen));

  // ── The SONAR (FliperOS's online radar): its question after the guide, the
  // gloves on the games that play online (lit: someone in it) and the notice
  // of a party in a favourite (FliperOS reads START held on it) ──
  function setRadar(st) {
    if (!st) return;
    fe.radar_available = !!st.available;
    fe.radar_on = !!st.on;
    fe.radar_lit = new Set(st.lit || []);
    // (st.local: a party of a cabinet on the local network, the same bar)
    fe.radar_notice = SHOT ? null : st.notice || st.local || null;
    if (fliperos.boot) fliperos.boot.radar = st;
  }
  fliperos.on("radar", setRadar);
  fe.online_ids = new Map();       // the list's id -> the online id (null: not online)
  let idsAsked = new Map();
  function afterGuide() {
    if (SHOT) return;
    // While the backend checks the network the music bar waits too (fe.radar_asking):
    // the NOW PLAYING comes only after the SONAR question, not under it.
    fe.radar_asking = true;
    fliperos.call("radar", { op: "ask" }).then(yes => {
      if (yes && !fe.overlay) { fe.overlay = "radarask"; fe.ov = { sel: 0 }; fliperos.sound("alert"); }
    }).catch(() => {}).finally(() => { fe.radar_asking = false; });
  }
  function askIds() {
    for (const [key, names] of idsAsked) {
      fliperos.call("radar", { op: "ids", key, names }).then(ids => {
        for (const n of names) fe.online_ids.set(key + ":" + n, (ids || {})[n] || null);
      }).catch(() => {});
    }
    idsAsked = new Map();
  }
  let gloves = null;
  fe.row_side = function (game, level) {
    if (!fe.radar_on || level !== 0 || SHOT || !game || !game.id) return null;
    if (!fe.online_ids.has(game.id)) {
      const i = game.id.indexOf(":"), key = game.id.slice(0, i);
      if (!idsAsked.size) setTimeout(askIds, 0);
      if (!idsAsked.has(key)) idsAsked.set(key, []);
      idsAsked.get(key).push(game.id.slice(i + 1));
      fe.online_ids.set(game.id, undefined);
      return null;
    }
    const gid = fe.online_ids.get(game.id);
    if (!gid) return null;
    if (!gloves) {
      // (the classic one's glove_icon: gloves_10, and the grey one of a game nobody is in)
      const img = PG.image(T.icon_url("matchmaker/gloves_10.png"));
      if (!img) return null;
      const grey = img.copy();
      const tint = new PG.Surface(img.w, img.h);
      tint.fill([T.COMMENT[0], T.COMMENT[1], T.COMMENT[2], 255]);
      grey.blit(tint, [0, 0], null, PG.BLEND_RGBA_MULT);
      gloves = { true: img, false: grey };
    }
    const img = gloves[fe.radar_lit.has(gid)];
    const w = img.w;
    return [w, (ui, right, y) => ui.blit(img, [right - w + 1, y + 6 - (img.h >> 1)]), null];
  };
  // (in shot, as the classic one's --shot: the drives not read, no PHYSICAL MEDIA row)
  fliperos.on("media", ev => {
    if (SHOT) return;
    fe.devices = ev.devices || [];
    if (fe.strip != null && fe.strip >= fe.devices.length) fe.strip = fe.devices.length ? fe.devices.length - 1 : null;
  });
  fliperos.on("parties", ev => {
    const before = fe.link_state && fe.link_state.others;
    fe.link_state = ev;
    if (ev.others !== before) refreshMarks();
    const g = fe.game();
    if (!fe.overlay) rebuild(g ? g.Name : null);
  });

  fliperos.on("credit", ev => {
    fe.credit_until = Date.now() / 1000 + (ev.left || 0);
    if (ev.coin) fe.coin_at = fe.clock();
    if (ev.nag) fe.nag_at = fe.clock();
  });
  fliperos.on("library", async () => {
    keepPosition();
    const key = fe.category() ? fe.category().key : null;
    const g = fe.game();
    if (fe.picking) cancelPick();
    // (every system, as the classic one: a count of 0 is only what the last filter left)
    try { await loadCats(); T.preload_logos(fe.every); } catch (_) { /* */ }
    const i = Math.max(0, fe.cats.findIndex(c => c.key === key));
    await openCategory(i, g ? g.Name : null);
    const name = catName(fe.cat);
    if (name && name !== fe.announced) marqueeLogo(name, "", 1);
  });
  fliperos.on("notice", ev => fe.say(String(ev.text || "").toUpperCase(), ev.seconds || 1.6));
  // A new music track: the "NOW PLAYING" bar (counting from the first frame that draws it).
  fliperos.on("music", ev => { if (ev.title) fe.nowplaying = [String(ev.title), null]; });

  fliperos.state.provider = () => {
    keepPosition();
    const cat = fe.category();
    return { cat: cat && cat.key, mode: fe.mode, positions: fe.positions, opened: [...fe.opened], groups: [...fe.groups_open] };
  };

  // ── The loop ──
  // The notices over the SDK's menu (the classic one draws them after its overlays).
  function overMenu(surf) { V.note_over(fe, surf, fe.clock()); }

  // (SETTLE_DT: no hitch; a heavy background, as the fire, draws at 25 ms a frame)
  const SETTLE_FRAMES = 20, SETTLE_MIN = 0.8, SETTLE_MAX = 5, SETTLE_DT = 0.04;
  let settleLast = 0, settleRun = 0;
  function settleTick(now) {
    if (fe.loading_since == null || fe.intro_pending) return;
    settleRun = settleLast && now - settleLast < SETTLE_DT ? settleRun + 1 : 0;
    settleLast = now;
    const age = now - fe.loading_since;
    if ((settleRun >= SETTLE_FRAMES && age >= SETTLE_MIN) || age >= SETTLE_MAX) {
      // The intro video (fliperos.intro) with everything loaded; the tube turns
      // on with the guide in the frame right after it (at once without one).
      // The hourglass stays until then: the video comes over it with its first
      // picture, with no other screen in between.
      fe.intro_pending = true;
      fliperos.intro.play().catch(() => {}).then(() => {
        fe.intro_pending = false;
        fe.loading_since = null;
        fe.tv_on_at = fe.clock();
      });
    }
  }

  function frame() {
    const now = STILL ? fe.start : performance.now() / 1000;
    settleTick(performance.now() / 1000);
    if (fe.overlay === "clones") clonesTick(performance.now() / 1000);
    if (fe.version && !fe.overlay) fe.version = null;   // nothing uses the picked version any more
    if (fe.picking && fe.strip == null && fe.clock() - fe.pick_at >= (fe.badge_focus ? BADGE_WAIT : PICK_WAIT)) pickCategory(false);
    inputTick();
    windowTick(fe.clock());
    if (fe.overlay !== fe.last_overlay) {
      if (ALERT_OVERLAYS.includes(fe.overlay)) fliperos.sound("alert");
      fe.last_overlay = fe.overlay;
    }
    attractTick(fe.clock());
    marqueeIdle(fe.clock());
    const paid = fe.commercial && fe.left() > 0;
    if (fe.paid && !paid) fe.say("TIME IS UP - INSERT COIN", 3);
    fe.paid = paid;
    autoScrapeTick(fe.clock());
    V.HITS.length = 0;
    V.draw(fe, now);
    // A menu on top, or the ribbon: the mouse does not pick the game under it.
    if (fe.overlay || fe.picking) V.HITS.length = 0;
    launchTick();
    if (!fe.video_used && player.want) { player.want = null; stopVideo(); }
    requestAnimationFrame(frame);
  }

  async function startUp() {
    const boot = await fliperos.start();
    fe.sounds = boot.sounds || null;
    if (boot.screen && boot.screen.vertical) {
      // Upright: the 240x320 screen, and the ones born lying down (before boot)
      // at the new size.
      T.set_orientation(boot.screen.orientation);
      canvas.width = T.WIDTH; canvas.height = T.HEIGHT;
      back.ctx.imageSmoothingEnabled = false;
      fe.ui = new PG.Surface(T.WIDTH, T.HEIGHT);
      fe.top_layer = new PG.Surface(T.WIDTH, T.HEIGHT);
    } else if (boot.screen && boot.screen.fit) {
      // "screen": "fit" on a flat screen: the page as wide as the screen at
      // 240 lines or more (theme.set_screen); the dialogs stay 320 wide.
      T.set_screen(boot.screen.width, boot.screen.height);
      canvas.width = T.WIDTH; canvas.height = T.HEIGHT;
      back.ctx.imageSmoothingEnabled = false;
      fe.ui = new PG.Surface(T.WIDTH, T.HEIGHT);
      fe.top_layer = new PG.Surface(T.WIDTH, T.HEIGHT);
    }
    fe.bg = BG.pick(SHOT ? "stars7" : null);
    const cfg = boot.frontend || {};
    const st = boot.state || {};
    fe.positions = Object.assign({}, cfg.positions || {}, boot.returned ? st.positions || {} : {});
    if (boot.returned) {
      (st.opened || []).forEach(n => fe.opened.add(n));
      (st.groups || []).forEach(k => fe.groups_open.add(k));
    }
    fe.show_clones = cfg.clones !== false;
    const ts = (boot.theme && boot.theme.settings && typeof boot.theme.settings === "object") ? boot.theme.settings : {};
    fe.theme_settings = Object.assign({}, ts);
    fe.theme_name = (boot.theme && boot.theme.name) || "";
    fe.theme_sounds_on = ts.sounds !== false;
    fe.transitions = ts.transitions && typeof ts.transitions === "object" ? ts.transitions
      : cfg.transitions && typeof cfg.transitions === "object" ? cfg.transitions : {};
    fe.group_folders = !!cfg.folders;
    fe.power_exit = cfg.power_exit !== false;
    fe.coin_minutes = COIN_MINUTES.includes(cfg.coin_minutes) ? cfg.coin_minutes : 5;
    fe.mode = boot.returned && MODES.includes(st.mode) ? st.mode : MODES.includes(ts.mode) ? ts.mode
      : MODES.includes(cfg.mode) ? cfg.mode : "list";
    fe.vertical = !!(boot.screen && boot.screen.vertical);
    fe.commercial = !!boot.commercial;
    fe.credit_until = Date.now() / 1000 + (boot.credit || 0);
    fe.link_state = boot.link || null;
    fe.devices = SHOT ? [] : boot.media || [];
    setFlow(boot.flow);
    setRadar(boot.radar);
    loadingLabel = "READING THE GAME LISTS";
    fe.filters = await fliperos.library.filterRules();
    fe.filter_by = cfg.filters && typeof cfg.filters === "object" ? Object.assign({}, cfg.filters) : {};
    fe.ctrl_by = cfg.control_filters && typeof cfg.control_filters === "object" ? Object.assign({}, cfg.control_filters) : {};
    fe.crit_by = cfg.criteria && typeof cfg.criteria === "object" ? Object.assign({}, cfg.criteria) : {};
    // (every system, as the classic one: a count of 0 is only what the last filter
    // left, and hiding it lost the system from the ribbon)
    // (the systems' logos: logos/ of the theme, which one FliperOS says, logo_key)
    await loadCats();
    loadingLabel = "LOADING THE SYSTEM LOGOS";
    const want = (boot.returned && st.cat) || cfg.category;
    fe.badge = fe.kinds.length ? startBadge(cfg, want) : "all";
    fe.cats = tabCats(fe.badge);
    await T.load_logos();
    // All the logos before the first frame: passing to a system for the first
    // time showed its name in letters, then the logo (ribbon and title).
    await T.preload_logos(fe.every);
    const i = Math.max(0, fe.cats.findIndex(c => c.key === want));
    loadingLabel = "OPENING THE LIST";
    await openCategory(i, params.get("game") || null);
    // The marquee with the current system (on opening and on returning from a
    // game: the game watcher's "end" does not always arrive).
    marqueeLogo(catName(fe.cat), "", 1);
    // The controls guide when the frontend opens (not when returning from a game).
    try { fe.guide = await fliperos.controls(); } catch (e) { fe.guide = null; }
    // (not in the comparison screenshots, as the classic --shot: only with ?guide=1)
    if (boot.controls_first && boot.first && !SHOT && !boot.returned) firstControls();
    else if (fe.guide && ((boot.first && !SHOT) || params.get("guide") === "1") && !boot.returned) { fe.overlay = "guide"; fe.ov = {}; }
    // The opening (V.tv_power_on): the tube turning on, and the guide building itself after it.
    // First a loader on the black screen (V.draw: the hourglass over the screen
    // drawn underneath) until the page settles: SETTLE_FRAMES frames in a row
    // without a hitch, at least SETTLE_MIN, at most SETTLE_MAX. Then the tube turns on
    // with the system no longer busy opening (images, the video, the music,
    // the caches), and the animation runs smooth.
    if (boot.first && !SHOT && !boot.returned) fe.loading_since = performance.now() / 1000;
    waitingDone = true;
    requestAnimationFrame(frame);
    // (the intro video comes when the loader above settles, not at ready())
    if (fe.loading_since != null) fliperos.intro.auto = false;
    fliperos.ready();
  }
  startUp().catch(e => fliperos.log("start: " + e));
})();
