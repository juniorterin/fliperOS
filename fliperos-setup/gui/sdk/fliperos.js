/*
 * The FliperOS theme SDK (docs/wiki/Themes.md), API 1.
 *
 * A theme only loads this file and calls fliperos.start():
 *
 *   <script src="/sdk/fliperos.js"></script>
 *   <script>
 *     fliperos.start().then(boot => { ... draw ...; fliperos.ready(); });
 *     fliperos.input.on(ev => { if (ev.type === "press" && ev.action === "down") ... });
 *   </script>
 *
 * Everything goes through the cabinet's backend (gui/fliperos-ui), at the
 * page's own address: the internet and the home network do not exist for
 * the theme.
 *
 * The controls arrive already translated (Button mapping and Frontend controls):
 *   up down left right   the stick (repeats while held: ev.repeat, ev.held)
 *   b1 picks, b2 goes back, b3/b6 page, b4 favourite, b5 filters,
 *   start the view, tab the options, coin the coin;
 *   esc, delete, backspace and char:X only from a real keyboard.
 * The browser is Qt 5.15's Chromium 87: no :has(), aspect-ratio, container
 * queries or nested CSS.
 */
(function () {
  "use strict";

  const API = 1;
  const DIRECTIONS = ["up", "down", "left", "right"];
  // Repeating while a direction is held: starts after FIRST s, from RATE0 to
  // RATE1 per second until FAST s (the same numbers as the pygame frontend).
  const REPEAT = { first: 0.4, rate0: 6, rate1: 30, fast: 3 };

  let ws = null;
  let seq = 0;
  const pending = new Map();
  const queued = [];
  const inputHandlers = [];
  const eventHandlers = {};
  const held = new Map();        // action -> {since, next, count}
  let boot = null;
  let stateProvider = null;
  let readySent = false;
  // Where this file is served from (/sdk/ on the cabinet, /ui/sdk/ in the
  // web panel's theme simulator): the Tab menu's scripts are beside it.
  const BASE = (document.currentScript && document.currentScript.src || "/sdk/fliperos.js").replace(/[^/]*$/, "");
  // The web panel's theme simulator holds this page in a sandboxed frame at
  // /simview/...: a made-up cabinet (sim/cabinet.js, beside this file)
  // answers every call and sends the events; it talks to the simulator only
  // by postMessage, never to the panel.
  const SIM_MODE = window.parent !== window && /^\/simview\//.test(location.pathname);
  let SIM = null;
  const simLoad = SIM_MODE ? loadScript(BASE + "sim/cabinet.js").then(() => { SIM = window.FliperOSSim; }) : null;

  // An event that comes before the page listens to it (the Matchmaker's
  // whole state is sent as soon as the connection opens, before the page's
  // "await fliperos.start()" is over) waits here and goes, in order, to the
  // first on(): lost, the page stayed without its state (a black screen).
  const unheard = {};
  const UNHEARD_MAX = 1000;
  function emit(name, data) {
    if (name === "mouse") return onMouse(data);       // (the arrow: FliperOS's, not the page's)
    if (name === "radar" || name === "flow") sonarHeard(name, data);
    const fns = eventHandlers[name] || [];
    if (!fns.length) {
      const q = unheard[name] = unheard[name] || [];
      q.push(data);
      if (q.length > UNHEARD_MAX) q.shift();
      return;
    }
    fns.slice().forEach(fn => {
      try { fn(data); } catch (e) { console.error(e); }
    });
  }

  function connect() {
    if (SIM_MODE) { simLoad.then(() => SIM.attach({ emit, input: onInput, reload })); return; }
    ws = new WebSocket("ws://" + location.host + "/ws");
    ws.onopen = () => { while (queued.length) ws.send(queued.shift()); };
    ws.onmessage = e => {
      let msg;
      try { msg = JSON.parse(e.data); } catch (_) { return; }
      if (msg.id !== undefined && pending.has(msg.id)) {
        const p = pending.get(msg.id);
        pending.delete(msg.id);
        if (msg.ok) p.resolve(msg.result); else p.reject(new Error(msg.error || "error"));
        return;
      }
      if (msg.ev === "input") return onInput(msg);
      if (msg.ev === "reload") return reload(msg.url);
      if (msg.ev) emit(msg.ev, msg);
    };
    ws.onclose = () => {
      pending.forEach(p => p.reject(new Error("closed")));
      pending.clear();
      setTimeout(connect, 500);
    };
  }

  function call(name, args) {
    if (SIM_MODE) return simLoad.then(() => SIM.call(name, args || {}));
    return new Promise((resolve, reject) => {
      const id = ++seq;
      pending.set(id, { resolve, reject });
      const text = JSON.stringify({ id, call: name, args: args || {} });
      if (ws && ws.readyState === 1) ws.send(text); else queued.push(text);
    });
  }

  // The theme's files changed (its maker saved them over the network) or
  // another theme was picked: the page opens again where it was (the state
  // is saved first).
  async function reload(url) {
    try { await fliperos.state.flush(); } catch (_) { /* */ }
    location.replace(url || location.pathname);
  }

  async function get(path) {
    if (SIM_MODE) return simLoad.then(() => SIM.get(path));
    const r = await fetch("/api/" + path, { cache: "no-store" });
    if (!r.ok) throw new Error(path + ": " + r.status);
    return r.json();
  }

  // ── The intro video (fliperos.intro): FliperOS's, over the whole page, once
  // the frontend has opened (boot.intro.play only on the first page of the
  // session). While it plays the controls are its own (any button skips it)
  // and the music waits; when it ends the page is already there underneath.
  let introInput = null, introDone = null;
  function playIntro() {
    if (introDone) return introDone;
    const st = boot && boot.intro;
    if (!st || !st.play || SIM_MODE) return (introDone = Promise.resolve(false));
    introDone = new Promise(resolve => {
      const box = document.createElement("div");
      box.style.cssText = "position:fixed;left:0;top:0;width:100vw;height:100vh;margin:0;background:#000;z-index:2147483647;visibility:hidden";
      const v = document.createElement("video");
      v.style.cssText = "width:100%;height:100%;object-fit:contain;display:block;background:#000";
      v.playsInline = true;
      v.volume = Math.max(0, Math.min(1, (st.volume == null ? 100 : st.volume) / 100));
      v.src = st.play;
      box.appendChild(v);
      const t0 = performance.now();
      let started = false;
      const end = () => {
        if (!introInput) return;
        introInput = null;
        clearTimeout(timer);
        try { v.pause(); v.removeAttribute("src"); v.load(); } catch (e) { /* */ }
        box.remove();
        call("intro", { op: "playing", on: false }).catch(() => {});
        resolve(true);
      };
      introInput = ev => { if (ev.type === "press" && !ev.repeat && performance.now() - t0 > 300) end(); };
      // (a format the page cannot play, or nothing in 10 s: the frontend goes on)
      const timer = setTimeout(() => { if (!started) end(); }, 10000);
      // (hidden until its first picture is on screen: the page stays as it is
      // until then, with no black screen of its own in between)
      const show = () => { if (introInput) box.style.visibility = "visible"; };
      v.addEventListener("playing", () => {
        started = true;
        if (v.requestVideoFrameCallback) v.requestVideoFrameCallback(show); else show();
      });
      v.addEventListener("ended", end);
      v.addEventListener("error", end);
      document.body.appendChild(box);
      call("intro", { op: "playing", on: true }).catch(() => {});
      const p = v.play();
      if (p && p.catch) p.catch(end);
    });
    return introDone;
  }

  // ── The controls ──
  function dispatch(ev) {
    // The intro video plays: any button skips it, nothing reaches the theme.
    if (introInput) {
      try { introInput(ev); } catch (e) { console.error(e); }
      return;
    }
    // The Tab menu is open (fliperos.menu.open): the controls are its own.
    if (fliperos._menuInput) {
      try { fliperos._menuInput(ev); } catch (e) { console.error(e); }
      return;
    }
    inputHandlers.slice().forEach(fn => {
      try { fn(ev); } catch (e) { console.error(e); }
    });
  }

  // ── The Tab menu: its scripts (and the /sdk/pixel library) only the first time ──
  let menuLoading = null;
  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const el = document.createElement("script");
      el.src = src;
      el.onload = resolve;
      el.onerror = () => reject(new Error("could not load " + src));
      document.head.appendChild(el);
    });
  }
  function loadMenu() {
    if (window.FliperOSMenu) return Promise.resolve();
    if (!menuLoading) {
      const pixel = window.PG && window.V ? [] : ["pixel/assets.js", "pixel/pg.js", "pixel/theme.js", "pixel/view.js"];
      menuLoading = pixel.concat(["menu/menu.js"]).map(f => BASE + f).reduce((p, src) => p.then(() => loadScript(src)), Promise.resolve());
    }
    return menuLoading;
  }

  // ── The SONAR (fliperos.sonar): its question and its notice bar are
  // FliperOS's, the same text in every theme (a theme cannot change them).
  // They come on the Tab menu's layer; only the default theme ("fliperos", an
  // id no theme of the person can take) draws them itself, on its own canvas,
  // with the same drawing (V.draw_radarask, V.draw_radar_notice). The radar
  // event keeps boot.radar up to date.
  let sonarSpec = null, sonarFlow = false, sonarAsked = false;
  const sonarHolds = [];      // sonar.after: what the startup question waits for (the theme's guide)
  const sonarDefault = () => !!(boot && boot.theme && boot.theme.id === "fliperos");
  const sonarOn = () => !!(boot && boot.radar && boot.radar.on);
  // The question: at the start only if FliperOS still has it to ask (force
  // false); from the theme's button (sonar.open), always. It waits for the
  // Tab menu to close.
  async function sonarQuestion(force) {
    const idle = async () => { while (fliperos._menuInput) await new Promise(r => setTimeout(r, 300)); };
    await idle();
    if (force) {
      if (!(boot && boot.radar && boot.radar.available)) return { asked: false, on: false };
    } else {
      let yes = false;
      try { yes = await call("radar", { op: "ask" }); } catch (e) { yes = false; }
      if (!yes) return { asked: false, on: sonarOn() };
      await idle();
    }
    fliperos._menuInput = () => {};
    try {
      await loadMenu();
    } catch (e) {
      fliperos._menuInput = null;
      throw e;
    }
    const r = await window.FliperOSMenu.sonar(fliperos, {});
    return { asked: true, on: r && r.sonar != null ? !!r.sonar : sonarOn() };
  }
  // ── The game that did not open (gui/fefail.py): FliperOS's window, the
  // same in every theme, on the menu's layer, as soon as the theme is back
  // after the game (boot.problem, given once). ──
  async function gamefailShow() {
    const fail = boot && boot.part === "frontend" ? boot.problem : null;
    if (!fail) return;
    boot.problem = null;
    while (fliperos._menuInput) await new Promise(r => setTimeout(r, 300));
    fliperos._menuInput = () => {};
    try {
      await loadMenu();
    } catch (e) {
      fliperos._menuInput = null;
      return;
    }
    await window.FliperOSMenu.gamefail(fliperos, { fail });
  }

  function sonarHeard(name, data) {
    if (!boot || !data) return;
    if (name === "flow") sonarFlow = !!data.screen;
    else {
      boot.radar = data;
      sonarSpec = data.notice || data.local || null;
    }
    sonarNotice();
  }
  function sonarNotice() {
    // (only after ready(): the first screen of the theme is drawn)
    if (!readySent || !boot || boot.part !== "frontend" || sonarDefault()) return;
    if (!sonarSpec && !window.FliperOSMenu) return;
    loadMenu().then(() => window.FliperOSMenu.notice(fliperos, sonarSpec, sonarFlow)).catch(() => {});
  }

  // ── The mouse (a USB mouse on the cabinet: the backend's "mouse" event) ──
  // Its buttons and wheel reach the theme as the controls' (left b1, right b2,
  // the wheel up and down). The movement moves FliperOS's arrow, drawn over
  // the page at the page's pixel size: it shows when the mouse moves and hides
  // after MOUSE_HIDE seconds still or at a button of the controls. The page
  // gets a "mousemove" DOM event at the arrow's tip (to pick what is under it).
  const MOUSE_HIDE = 3, MOUSE_STEP = 3;      // seconds; mouse counts per page pixel
  const ARROW = ["K.........", "KK........", "KFK.......", "KFFK......", "KFFFK.....", "KFFFCK....", "KFFFFCK...",
    "KFFFFFCK..", "KFFFFFFCK.", "KFFFFKKKKK", "KFFKFCK...", "KFK.KFCK..", "KK..KFCK..", "K....KFCK.", ".....KFCK.", "......KK.."];
  const mouse = { x: -1, y: -1, at: 0, el: null };
  function arrowEl() {
    if (mouse.el) return mouse.el;
    const c = document.createElement("canvas");
    c.width = ARROW[0].length; c.height = ARROW.length;
    c.style.cssText = "position:fixed;left:0;top:0;pointer-events:none;image-rendering:pixelated;z-index:2147483647;display:none";
    const ctx = c.getContext("2d"), colors = { K: "#0b0b12", F: "#f8f8f2", C: "#8be9fd" };
    ARROW.forEach((row, y) => [...row].forEach((ch, x) => {
      if (ch !== ".") { ctx.fillStyle = colors[ch]; ctx.fillRect(x, y, 1, 1); }
    }));
    document.documentElement.appendChild(c);
    return (mouse.el = c);
  }
  function mouseHide() { if (mouse.el) mouse.el.style.display = "none"; mouse.at = 0; }
  function onMouse(msg) {
    const w = window.innerWidth, h = window.innerHeight;
    if (mouse.x < 0) { mouse.x = w >> 1; mouse.y = h >> 1; }
    mouse.x = Math.min(w - 1, Math.max(0, mouse.x + (msg.dx || 0) / MOUSE_STEP));
    mouse.y = Math.min(h - 1, Math.max(0, mouse.y + (msg.dy || 0) / MOUSE_STEP));
    const el = arrowEl(), x = Math.floor(mouse.x), y = Math.floor(mouse.y);
    el.style.left = x + "px"; el.style.top = y + "px"; el.style.display = "block";
    mouse.at = performance.now() / 1000;
    const target = document.elementFromPoint(x, y) || document.body;
    target.dispatchEvent(new MouseEvent("mousemove", { clientX: x + 0.5, clientY: y + 0.5, bubbles: true }));
  }

  function onInput(msg) {
    const now = performance.now() / 1000;
    if (msg.type === "press") {
      if (DIRECTIONS.includes(msg.action)) held.set(msg.action, { since: now, next: now + REPEAT.first, count: 0 });
      else held.set(msg.action, { since: now, next: Infinity, count: 0 });
      if (mouse.at && now - mouse.at > 0.05) mouseHide();
      dispatch({ type: "press", action: msg.action, repeat: false, held: 0, count: 0 });
    } else if (msg.type === "release") {
      const h = held.get(msg.action);
      held.delete(msg.action);
      dispatch({ type: "release", action: msg.action, held: h ? now - h.since : 0 });
    }
  }

  function repeatTick() {
    const now = performance.now() / 1000;
    if (mouse.at && now - mouse.at > MOUSE_HIDE) mouseHide();
    held.forEach((h, action) => {
      if (now < h.next) return;
      const t = now - h.since;
      const k = Math.min(1, Math.max(0, (t - REPEAT.first) / (REPEAT.fast - REPEAT.first)));
      const rate = REPEAT.rate0 + (REPEAT.rate1 - REPEAT.rate0) * k;
      h.count += 1;
      h.next = now + 1 / rate;
      dispatch({ type: "press", action, repeat: true, held: t, count: h.count });
    });
    requestAnimationFrame(repeatTick);
  }

  // ── A game's media ──
  // The letters of game.art (what the game has in ~/media): s snap, b box,
  // l logo, m marquee, d dmd, v preview (video), t text, i title (the title
  // screen), f fanart.
  const ART = { snap: "s", box: "b", logo: "l", marquee: "m", dmd: "d", preview: "v", texto: "t", title: "i", fanart: "f" };

  function media(game, kind) {
    if (!game) return null;
    const letter = ART[kind];
    if (letter && game.art !== undefined && game.art.indexOf(letter) < 0) return null;
    if (SIM) return SIM.media(game, kind);
    return "/media/" + kind + "?id=" + encodeURIComponent(game.id);
  }

  // ── The window: only the games on screen and near it stay in memory ──
  // window() marks what is on screen; the pictures of the BEFORE/AFTER items
  // around it stay downloaded and decoded, and the videos of the VIDEOS items
  // around it keep loading. What leaves the window is let go: the picture is
  // dropped and the video stops and unloads. A list of 20 thousand games costs
  // only the ~30 pictures and ~15 videos around the cursor.
  const WINDOW = { before: 10, after: 10, videos: 5, kinds: ["snap"] };
  const winImages = new Map();     // url -> HTMLImageElement
  const winVideos = new Map();     // url -> {el, blob, abort, queued}
  let winWanted = new Set();
  // The videos download one at a time, into memory (a blob), from the nearest
  // to the screen to the farthest: a <video preload> for each one held the 6
  // connections the browser opens per address, and the whole page waited.
  let winQueue = [];               // urls in download order
  let winBusy = false;

  function winImage(url) {
    let img = winImages.get(url);
    if (!img) {
      img = new Image();
      img.decoding = "async";
      img.src = url;
      winImages.set(url, img);
    }
    return img;
  }

  function winEntry(url) {
    let e = winVideos.get(url);
    if (!e) {
      const el = document.createElement("video");
      el.preload = "auto";
      el.muted = true;           // whoever plays it turns the sound on (video.muted = false)
      el.loop = true;
      el.playsInline = true;
      e = { el, blob: null, abort: null, queued: false };
      winVideos.set(url, e);
    }
    return e;
  }

  function winNext() {
    if (winBusy) return;
    const url = winQueue.shift();
    if (!url) return;
    const e = winVideos.get(url);
    if (!e || e.blob || e.el.getAttribute("src")) { winNext(); return; }
    winBusy = true;
    const ctrl = new AbortController();
    e.abort = ctrl;
    fetch(url, { signal: ctrl.signal }).then(r => (r.ok ? r.blob() : null)).then(b => {
      if (b && winVideos.get(url) === e && !e.el.getAttribute("src")) {
        e.blob = URL.createObjectURL(b);
        e.el.src = e.blob;
      }
    }).catch(() => {}).then(() => {
      e.abort = null;
      winBusy = false;
      winNext();
    });
  }

  /* The game's <video>: already downloaded (by the window), or playing
   * straight from the cabinet if it has not arrived yet. */
  function winVideo(url) {
    const e = winEntry(url);
    if (!e.blob && !e.el.getAttribute("src")) {
      if (e.abort) { e.abort.abort(); e.abort = null; }
      e.el.src = url;
    }
    return e.el;
  }

  function winDrop(keepImages, keepVideos) {
    winImages.forEach((img, url) => {
      if (keepImages.has(url)) return;
      img.src = "";
      winImages.delete(url);
    });
    winVideos.forEach((e, url) => {
      if (keepVideos.has(url)) return;
      if (e.abort) e.abort.abort();
      e.el.pause();
      e.el.removeAttribute("src");
      e.el.load();               // lets go of the decoder and what was buffered
      if (e.blob) URL.revokeObjectURL(e.blob);
      winVideos.delete(url);
    });
    winQueue = winQueue.filter(url => keepVideos.has(url));
  }

  function window_(games, first, last, opts) {
    const o = Object.assign({}, WINDOW, opts || {});
    games = games || [];
    const n = games.length;
    const keepImages = new Set(), keepVideos = new Set();
    if (n) {
      first = Math.max(0, Math.min(n - 1, first | 0));
      last = Math.max(first, Math.min(n - 1, last == null ? first : last | 0));
      for (let i = Math.max(0, first - o.before); i <= Math.min(n - 1, last + o.after); i++) {
        for (const kind of o.kinds) {
          const url = media(games[i], kind);
          if (url) { keepImages.add(url); winImage(url); }
        }
      }
      // From the middle of the screen outwards: the near ones download first.
      const mid = (first + last) / 2, order = [];
      for (let i = Math.max(0, first - o.videos); i <= Math.min(n - 1, last + o.videos); i++) {
        const url = media(games[i], "preview");
        if (url) { keepVideos.add(url); order.push([Math.abs(i - mid), url]); }
      }
      order.sort((a, b) => a[0] - b[0]);
      winQueue = [];
      for (const [, url] of order) {
        const e = winEntry(url);
        if (!e.blob && !e.el.getAttribute("src") && !e.abort) winQueue.push(url);
      }
    }
    winWanted = new Set([...keepImages, ...keepVideos]);
    winDrop(keepImages, keepVideos);
    winNext();
  }

  const fliperos = {
    api: API,
    boot: null,

    /* Opens the talk with the backend; returns the boot: {part, theme {id, name,
     * settings}, screen {width, height, vertical}, lang, version, state (what
     * the theme saved before the game), returned (the game that has just
     * closed), commercial, credit}. */
    async start() {
      if (boot) return boot;
      connect();
      requestAnimationFrame(repeatTick);
      boot = await get("boot");
      fliperos.boot = boot;
      if (boot.screen && boot.screen.fit) {
        // "screen": "fit" on a flat screen: the page is as wide as the screen
        // at 240 lines or more (426x240 on 720p, 480x270 on 1080p).
        boot.screen.width = window.innerWidth;
        boot.screen.height = window.innerHeight;
      }
      sonarFlow = !!boot.flow;
      sonarSpec = boot.radar ? boot.radar.notice || boot.radar.local || null : null;
      if (boot.api > API) console.warn("FliperOS speaks API " + boot.api);
      return boot;
    },

    /* The theme has finished opening (the first screen is drawn). Without this
     * within 8 s FliperOS takes the theme as broken and opens the default one. */
    ready() {
      if (readySent) return Promise.resolve(true);
      readySent = true;
      // The game that has just closed did not open: its window first.
      gamefailShow().catch(() => {});
      // The Tab menu loads before it is asked for (it opens at once on the first Tab).
      setTimeout(() => loadMenu().catch(() => {}), 1500);
      // The intro video, over the page that has just opened (a theme that
      // plays it at its own moment sets intro.auto = false and calls intro.play()).
      if (fliperos.intro.auto !== false) playIntro();
      // The SONAR's question at the start, in every theme (the default one asks
      // it itself, after its guide; one with its own SONAR toggle may leave it
      // out: sonar.startup = false), in order: after what the theme opens at
      // the start (its guide: sonar.after), never over it. FliperOS says
      // whether it is still to be asked.
      setTimeout(async () => {
        if (sonarAsked || sonarDefault() || fliperos.sonar.startup === false) return;
        sonarAsked = true;
        if (introDone) await introDone;        // (never over the intro video)
        for (let n = -1; n !== sonarHolds.length;) {   // (one handed in while waiting counts too)
          n = sonarHolds.length;
          await Promise.all(sonarHolds);
        }
        sonarQuestion(false).catch(() => {});
      }, 2000);
      sonarNotice();
      return call("ready");
    },

    input: {
      on(fn) { inputHandlers.push(fn); return fn; },
      off(fn) { const i = inputHandlers.indexOf(fn); if (i >= 0) inputHandlers.splice(i, 1); },
      /* How long the action has been held (s), or null. */
      held(action) { const h = held.get(action); return h ? performance.now() / 1000 - h.since : null; },
      /* Typing: a keyboard's keys become char:X and backspace. */
      text(on) { return call("text", { on: !!on }); },
      /* A fake press (and release), in this page only: to try the theme in a PC
       * browser, without the cabinet's controller. */
      press(action) {
        onInput({ type: "press", action: String(action) });
        onInput({ type: "release", action: String(action) });
      },
      repeat: REPEAT,
    },

    library: {
      /* The systems: [{key, name, arcade, platform, count, icon, logo, system}].
       * system: what FliperOS knows about the system (null for the person's own
       * group): {type (arcade, console, computer, handheld, pinball, collection,
       * other), maker, year, label (the full name), short, display (crt, lcd),
       * resolution [w, h], vertical, media (rom, disc, folder, file), control,
       * controllers}. kind: the tab it is under (arcade, console, computer);
       * group: an ALL tile (all the tab's systems together).
       * categories(kind): one tab's ribbon (its ALL tile and its systems), "all"
       * by default; "every": all of them, with every tab's ALL tile. */
      async categories(kind) { return (await get("categories" + (kind ? "?kind=" + encodeURIComponent(kind) : ""))).items; },
      /* The tabs above the ribbon: [[kind, label, icon]] ("all" first), or []
       * when every system is of one kind. */
      async kinds() { return (await get("categories")).kinds || []; },
      /* A system's games: {key, items [{id, name, title, year, manufacturer,
       * players, category, cloneof, favourite, played, playtime, art, ...}],
       * recent [ids]}. filter: a filter's name.
       * Clones: cloneof is the parent's (the main set's) name, "" for a
       * parent. Every game comes on its own row, the clones too, whatever
       * boot.frontend.clones says: putting them under their parent and
       * hiding them is the theme's work. A clone whose parent is not in
       * items stands alone (Themes.md, "Clones and their parent"). */
      games(key, filter, ctrl) {
        return get("games?cat=" + encodeURIComponent(key) + (filter ? "&filter=" + encodeURIComponent(filter) : "")
          + (ctrl ? "&ctrl=" + encodeURIComponent(ctrl) : ""));
      },
      /* Every game of a system, whatever filter is on, for a theme that
       * filters by itself (/sdk/gamefilter.js, the default theme's button 5):
       * as games(), each one also with x, the other fields the Setup's
       * filters look at, and recent with all the played ones, the last first. */
      all(key) { return get("games?all=1&cat=" + encodeURIComponent(key)); },
      /* The Setup's filters with their rules: [{name, rules, sort_by, reverse, limit}]. */
      async filterRules() { return (await get("filters")).rules || []; },
      /* One game, with its text (the history, from ~/media/texto). */
      game(id) { return get("game?id=" + encodeURIComponent(id)); },
      /* The names of all the filters (the same in every system). */
      async filters() { return (await get("filters")).items; },
      /* A system's filter menu: {items (all of them), present (the ones with
       * games here), ctrls (the control types of its games)}. */
      filtersOf(key) { return get("filters?cat=" + encodeURIComponent(key)); },
      /* The game's RetroAchievements: {have, total}; have is null without an
       * account, without achievements or while still looking (ask again later). */
      cheevos(id) { return get("cheevos?id=" + encodeURIComponent(id)); },
      /* The list of the game's achievements, fetched now from RetroAchievements:
       * {list [{title, description, points, earned}], error}. */
      achievements(id) { return get("achievements?id=" + encodeURIComponent(id)); },
      /* What is known about the game (the info page): {info {year, manufacturer,
       * genre, nplayers, input_controls, serie, status, rate...}, description,
       * sections [[title, text]], panel [6 buttons or null], arcade}. Arcade ones
       * come from the Arcade Database (it can take a while). */
      info(id) { return get("info?id=" + encodeURIComponent(id)); },
      /* The media's address (snap, box, logo, marquee, dmd, title, fanart, preview) or null. */
      media,
      /* A system's written logo (the same as FliperOS's, a transparent PNG): its
       * address, for an <img>. */
      systemLogo(cat) { if (SIM) return SIM.systemLogo(cat); return cat ? "/sys/logo?name=" + encodeURIComponent(cat.logo || cat.name || "") : null; },
      /* A system's icon (its emulator's, a PNG), or null. */
      systemIcon(cat) { if (SIM) return SIM.systemIcon(cat); return cat && cat.icon ? "/sys/icon?path=" + encodeURIComponent(cat.icon + ".png") : null; },
      /* The window (see above): window(games, first, last, {kinds, before, after,
       * videos}) with the first and the last game on screen; the defaults are 10
       * before and after with the pictures of kinds (["snap"]) and 5 before and
       * after with the video. Call it whenever what is on screen changes. */
      window: window_,
      /* The ready picture (an <img>, maybe still arriving) of a game in the window. */
      image(game, kind) { const url = media(game, kind); return url ? winImage(url) : null; },
      /* The <video> of the game's preview, already loading (muted: whoever plays
       * it turns the sound on). Out of the window it is let go on the next window(). */
      video(game) { const url = media(game, "preview"); return url ? winVideo(url) : null; },
      /* Is the address in the window? (So the theme can let its own caches go.) */
      wanted(url) { return winWanted.has(url); },
      /* Looks for the game's art and info on the internet (through FliperOS: the
       * theme never leaves the cabinet). auto: only what is missing, and not
       * again for 30 days (the idle game's "scrape by itself"). The end arrives
       * as the "scraped" event {id, files, more, auto}. Returns whether it started. */
      scrape(id, auto) { return call("scrape", { id, auto: !!auto }); },
    },

    /* Opens the game: the page closes (the state is saved first) and opens
     * again when the game closes, with boot.returned. */
    async launch(id) {
      await fliperos.state.flush();
      return call("launch", { id });
    },

    /* Whether launch(id) will stop first at a FliperOS screen (a progress bar:
     * a core, an emulator, the Wine to fetch, a game to recompile or extract;
     * its question; INSERT COIN) instead of opening the game at once. Then skip
     * the opening animation: the bar comes at once (the game opens after it). */
    async pending(id) {
      try { return !!(await call("pending", { id })); } catch (e) { return false; }
    },

    favourite(id, on) { return call("favourite", { id, on: !!on }); },

    /* The frontend's controls (Frontend controls and the guide): {kind "arcade"
     * or "joypad", panel (the panel's layout), binds {function: {pad, joy}},
     * where (each button's place on the 6-button panel), roles, joy_names, pad
     * {url, pos} (the joypad drawing)}. A theme MUST draw its controls guide
     * (and every button it shows) from this, in the layout the person chose:
     * the panel or the joypad in use, the panel layout (panel, count) with each
     * button in its place (where), the button of each function (binds); never
     * a fixed picture or a fixed "B1". Read it again after the Tab menu closes. */
    controls() { return get("guide"); },

    /* What FliperOS is doing in the background: {harvest {scanned, total, left,
     * current, paused, packs} (the automatic scrape; null with nothing to do),
     * bios {right, color, pct, info} (the BIOS downloader; null with nothing)}. */
    status() { return get("status"); },

    /* FliperOS's sounds (the theme's own, if it brings them): move, enter,
     * back, open, close, alert. */
    sound(event) { call("sound", { event }); },

    music: {
      /* hold(true) pauses the music (for a video with sound), hold(false) resumes it. */
      hold(on) { return call("music", { hold: !!on }); },
    },

    /* The frontend's sounds (Tab > Frontend sounds, the same as the classic
     * one): boot.sounds is the state {rows {key: [text, volume]}, music_pause,
     * preview_volume}; sounds(op, args) changes it and returns the new state.
     * op: volume {key, step}, reset {key}, test {key}, pause, pick {target, dir,
     * select} (returns {for, dir, rel, entries [[kind, name, value]], sel}),
     * apply {target, value}, play_file {target, path}. */
    sounds(op, args) { return call("sounds", Object.assign({ op }, args || {})); },

    /* The marquee (Pixelcade, ZeDMD), as the classic frontend does it: op
     * "logo" {name, before, step} (the system's logo), "screensaver" {on} or
     * "home" (leaving the frontend). Without a marquee, nothing happens. */
    marquee(op, args) { return call("marquee", Object.assign({ op }, args || {})); },

    /* A buzz on the controller in use (if it vibrates): "error", or an action. */
    buzz(event) { return call("buzz", { event }); },

    /* The theme's settings (~/.config/fliperos/themes/ID.json): they survive a
     * new version of it. */
    settings: {
      get() { return call("settings"); },
      set(data) { return call("settings", { data }); },
    },

    /* The installed themes and switching (a theme menu inside the theme).
     * list(): [{id, name, version, author, vertical, active}] of the ones with
     * this part; use(id): picks one, and the new theme's page opens instead. */
    /* FliperOS's Tab menu, the same in every theme: GAME OPTIONS, FRONTEND
     * OPTIONS and THEME OPTIONS, with the screens of each. open({game, options,
     * onOption, onLeave, background}): game is the game under the cursor (or
     * null); options are the theme's items in THEME OPTIONS: [{key, label,
     * values: [[value, text]...], value}] or [{key, label, action: true}];
     * onOption(key, value) tells each change at once; onLeave() runs before
     * switching themes; background(surface, t) draws the background of the
     * full pages (Classify, Rename); under (a canvas, or a function giving it)
     * is the theme's canvas at the menu's size: the menu copies it under itself
     * each frame and blends over it in pygame's arithmetic, as the classic one
     * (without it the menu is a see-through layer the browser mixes); over(surface)
     * draws the theme's notices on top of the menu each frame; say(text, seconds)
     * takes the menu's notices into the theme's (one at a time, the last one wins). The
     * game menu takes it too. The promise gives, on closing, {action (the
     * action picked), changed {key: value}, frontend (the frontend options that
     * changed), refresh (the games changed: read them again), keep (the game to
     * keep the cursor on), say [text, seconds] (the notice still running)}.
     * While it is open, the controls are its own. */
    menu: {
      async open(opts) {
        // Until it shows (the first time it downloads the scripts), presses do not reach the list.
        if (!fliperos._menuInput) fliperos._menuInput = () => {};
        try {
          await loadMenu();
        } catch (e) {
          fliperos._menuInput = null;
          throw e;
        }
        return window.FliperOSMenu.open(fliperos, opts || {});
      },
      /* The game menu (B1 on a game), the same in every theme: PLAY, FAVOURITE,
       * ACHIEVEMENTS and MORE (the "+" page), with the achievements list.
       * game({game, background}) gives, on closing, {action ("play" or null),
       * frame (a surface with the menu's picture at the PLAY press: the
       * launch animation is the theme's, starting from it), favourite (the
       * favourite changed), say}; onFavourite(on), if given, hears the
       * favourite change at once (the list behind it can show it). After "play", the theme animates whatever it
       * likes and calls fliperos.launch(id). */
      async game(opts) {
        if (!fliperos._menuInput) fliperos._menuInput = () => {};
        try {
          await loadMenu();
        } catch (e) {
          fliperos._menuInput = null;
          throw e;
        }
        return window.FliperOSMenu.game(fliperos, opts || {});
      },
      /* Frontend controls by itself (what the Tab's FRONTEND CONTROLS opens), for
       * the first time the frontend opens (boot.controls_first): the
       * functions of each control, the game shortcuts and the guide, before
       * the guide. controls({background, under, over, say}) gives, on
       * closing, {controls: true, guide (show the guide now)}. */
      async controls(opts) {
        if (!fliperos._menuInput) fliperos._menuInput = () => {};
        try {
          await loadMenu();
        } catch (e) {
          fliperos._menuInput = null;
          throw e;
        }
        return window.FliperOSMenu.controls(fliperos, opts || {});
      },
      /* The game menu's items, FliperOS's own in the same order and with the
       * same rules, for a theme that draws its own: [{kind, label}] with play,
       * fav (FAVOURITE or UNFAVOURITE), cheevos (only on a game with
       * achievements) and more (the game's page). */
      async items(game) {
        const out = [{ kind: "play", label: "PLAY" }, { kind: "fav", label: game && game.favourite ? "UNFAVOURITE" : "FAVOURITE" }];
        try {
          const c = game ? await fliperos.library.cheevos(game.id) : null;
          if (c && c.have != null && c.total) out.push({ kind: "cheevos", label: "ACHIEVEMENTS" });
        } catch (e) { /* no achievements */ }
        out.push({ kind: "more", label: "MORE" });
        return out;
      },
      get active() { return !!(window.FliperOSMenu && window.FliperOSMenu.active); },
    },

    /* The SONAR (FliperOS's online radar, the frontend's bridge to the
     * Matchmaker; its state is boot.radar and the radar event). FliperOS asks
     * "TURN ON THE SONAR?" at the start (2 s after ready(), each time the
     * frontend opens with a network, as the classic one) and shows the notice
     * bar of a party (START held joins it) by itself, over any theme, with its
     * own text: a theme can neither draw them nor change them.
     * after(promise): the order at the start. A theme that opens something
     * first (its controls guide, a welcome screen) hands in a promise that
     * resolves when it closes: the question waits for it, as in the default
     * theme (Frontend controls, then the guide, then the SONAR). Call it
     * right after ready(). (FliperOS's own Frontend controls, menu.controls(),
     * is waited for by itself.)
     * open(): the same question at any time, for the theme's SONAR button or
     * link (YES turns it on, NO off); gives {on}.
     * set(on): turns it on or off at once, for the theme's own SONAR toggle
     * (on a button press, as every call that changes the cabinet); gives the
     * new state {available, on, ...}.
     * startup: false (before ready()) leaves out the question at the start.
     * Only for a theme that has a SONAR toggle (set) or button (open) on a
     * screen the person reaches: otherwise the person never finds the SONAR.
     * The Tab menu's SONAR row turns it on and off too. */
    /* The intro video (Setup > Frontend > Intro video, Tab > INTRO VIDEO; a
     * theme's own is the "intro" of its theme.json). FliperOS plays it over
     * the whole page when the theme calls ready(), only on the first opening
     * of the session, and any button skips it. A theme that opens with its
     * own animation sets intro.auto = false before ready() and calls
     * intro.play() when its page is all drawn: it gives a promise that
     * resolves when the video is over (at once without one), so the next
     * screen comes with no wait. */
    intro: {
      auto: true,
      play() { return playIntro(); },
      get playing() { return !!introInput; },
    },

    sonar: {
      startup: true,
      after(promise) {
        sonarHolds.push(Promise.resolve(promise).catch(() => {}));
      },
      async open() {
        const r = await sonarQuestion(true);
        return { on: r.on };
      },
      async set(on) {
        const st = await call("radar", { op: "answer", on: !!on });
        if (st && boot) boot.radar = st;
        return st;
      },
      /* marks(key): the gloves. The system's games that play online, {id: gid}
       * (gid: the game's online id); empty with the SONAR off. A game is lit
       * when its gid is in boot.radar.lit, with boot.radar.players[gid] people
       * in it now (the radar event brings both again when they change). Ask
       * again when the SONAR is turned on. */
      marks(key) { return call("radar", { op: "marks", key: String(key) }); },
    },

    /* Playing with other cabinets on the local network (docs/wiki/Themes.md,
     * Link, party and physical media): the link between cabinets (a game that
     * links them, as in the arcade) and the party (net play for more players
     * than this cabinet has controllers). FliperOS does the network; the theme
     * shows it. state(): {available (a network cable), others (another cabinet
     * on it), players (controllers here), parties [{id, host, game (the game's
     * id here, or null), used, max, state ("lobby" or "playing"), joinable}]},
     * also boot.link and the "parties" event when it changes. marks(key): the
     * system's games that link or party, {id: {kind: "link" or "net"}} (empty
     * without another cabinet). options(id): the game menu's link tiles, after
     * PLAY: [{kind ("join", "closed", "new" or "link"), label, party, net,
     * most (players this cabinet can bring), max}]. host(id, take) opens a
     * party (NEW / LOCAL LINK PLAY / LOCAL PARTY PLAY); join(id, party, take) joins one.
     * Both open a FliperOS screen (fliperos.flow): the waiting room, the copy
     * of the files; the game opens by itself when everyone is in. */
    link: {
      state() { return call("link", { op: "state" }); },
      marks(key) { return call("link", { op: "marks", key: String(key) }); },
      options(id) { return call("link", { op: "options", id: String(id) }); },
      host(id, take) { return call("link", { op: "host", id: String(id), take: take || null }); },
      join(id, party, take) { return call("link", { op: "join", id: String(id), party: String(party), take: take || null }); },
    },

    /* The physical media: the CD/DVD drives and the Open Source Cartridge
     * Reader. devices(): [{key, kind ("cd" or "oscr"), name, model, state
     * ("disc", "empty", "open", "busy", "noaccess", "ready"), label}], also
     * boot.media and the "media" event {devices} when a disc goes in or out.
     * open(key) reads the drive (button 1 on it): FliperOS shows the screens
     * (reading, the disc's card with PLAY / EMULATOR / RIP TO FOLDER, the
     * emulator list, the rip) through fliperos.flow. */
    media: {
      devices() { return call("media", { op: "devices" }); },
      open(key) { return call("media", { op: "open", key: String(key) }); },
    },

    /* The FliperOS screen open now, or null: the link's waiting room and
     * copy, the physical media screens, the bar of what is missing to open a
     * game (a game to extract, a core or an emulator to install, the Chihiro
     * disc to prepare) and the new disk question. Its state arrives in
     * boot.flow and in the "flow" event {screen}: {kind, title, lines,
     * buttons ["b1:START", "b2:LEAVE"...], progress (0..1 or null)} plus each
     * kind's own fields. While one is open, FliperOS takes the controls (the
     * theme gets no input); the theme only draws it. act(action) presses a
     * button in it (a theme tried in a PC browser). */
    flow: {
      state() { return call("flow"); },
      act(action) { return call("flow", { op: "act", action: String(action) }); },
    },

    themes: {
      async list() { return (await get("themes")).items; },
      use(id) { return call("theme", { id: String(id) }); },
    },

    /* Where the theme was: FliperOS keeps it (the page closes during the game)
     * and gives it back in boot.state. provider: a function that tells the
     * state; it is called before a game and on leaving. */
    state: {
      save(data) { return call("state", { data }); },
      load() { return boot ? boot.state : null; },
      set provider(fn) { stateProvider = fn; },
      get provider() { return stateProvider; },
      flush() { return stateProvider ? call("state", { data: stateProvider() }) : Promise.resolve(true); },
    },

    /* FliperOS's events: "notice" {text, seconds}, "library" (the games
     * changed: read them again), "music" {title} (a track started), "art"
     * {items [ids]} (the automatic scrape brought new art for these games),
     * "scraped" {id, files, more, auto} (a game's scrape finished), "launch"
     * {opened: false} (launch did not open the game at once: a bar, a question
     * or INSERT COIN came first; undo the opening animation). */
    on(name, fn) {
      (eventHandlers[name] = eventHandlers[name] || []).push(fn);
      const waiting = unheard[name];
      delete unheard[name];
      (waiting || []).forEach(data => { try { fn(data); } catch (e) { console.error(e); } });
      return fn;
    },
    off(name, fn) { const l = eventHandlers[name] || []; const i = l.indexOf(fn); if (i >= 0) l.splice(i, 1); },

    /* Closes the frontend (back to FliperOS's session menu). */
    async exit() {
      await fliperos.state.flush();
      return call("exit");
    },

    log(text) { call("log", { text: String(text) }); },
    call,
  };

  window.addEventListener("error", e => {
    try { call("log", { text: "error: " + e.message + " (" + e.filename + ":" + e.lineno + ")" }); } catch (_) { /* */ }
  });

  window.fliperos = fliperos;
})();
