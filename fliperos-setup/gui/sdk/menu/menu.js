/*
 * FliperOS's Tab menu (docs/wiki/Themes.md): the same in every theme.
 * GAME OPTIONS (classify, rename, scrape, hide, delete), FRONTEND OPTIONS
 * (the theme, clones, folders, hidden games, controls, sounds, the power
 * button, commercial mode and minutes per coin) and THEME OPTIONS (the items
 * the theme declares, and THEME SOUNDS), with the screens of each (Hidden
 * games, Classify, Rename, Delete, Frontend sounds and the file picker).
 * It is the classic frontend's Tab (fliperos-frontend), drawn with the
 * default theme's library (/sdk/pixel) on a canvas over the page.
 *
 * A theme does not load this file: it calls fliperos.menu.open({...}) and
 * the SDK brings it (with /sdk/pixel, if the theme does not use it). While
 * the menu is open the controls are its own; on closing, open's promise
 * says what changed.
 */
(function (root) {
  "use strict";

  const { T, W, tiny, V, BG } = root;
  const PG = root.PG;
  const SOUND_OF = { up: "move", down: "move", left: "move", right: "move", b3: "move", b6: "move",
    b1: "enter", start: "enter", tab: "enter", b4: "enter", b5: "enter", b2: "back" };
  const ALERT = ["delete", "radarask", "gamefail"];
  const REPEATS = ["classify", "rename", "sndpick"];   // the screens where up/down repeat (the classic one's tick)
  const FIRST = 0.4;
  const COIN_MINUTES = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 45, 50, 60];
  const OPT = { clones: 7, folders: 8, hidden: 9, controls: 10, sounds: 11, power: 12, commercial: 13, coin: 14, tsounds: 15, theme: 16, radar: 17, intro: 18 };
  const EVENTS = ["move", "enter", "back", "open", "close", "alert"];

  let sdk = null, m = null, canvas = null, back = null, bg = null, done = null, repeat = {}, heard = null;

  // The comparison screenshots with pygame (the page's ?shot=1, the classic
  // --shot): no animation and the clock stopped, at ?t0= when given (the
  // instant the classic one draws at: the plasma of the chosen tile follows
  // it). With &anim=1 the animations run (on performance.now).
  const QUERY = new URLSearchParams(location.search);
  const SHOT = QUERY.get("shot") === "1" && QUERY.get("anim") !== "1";
  const SHOT_T0 = SHOT && QUERY.get("t0") ? Number(QUERY.get("t0")) : null;
  const clock = () => (SHOT_T0 != null ? SHOT_T0 : performance.now() / 1000);

  // ── Opening and closing ──
  function open(fliperos, opts) {
    if (m) return Promise.resolve(null);
    sdk = fliperos;
    opts = opts || {};
    const boot = sdk.boot || {};
    if (boot.screen && boot.screen.vertical && !T.VERTICAL) T.set_orientation(boot.screen.orientation);
    const fr = boot.frontend || {};
    const g = opts.game || null;
    m = {
      overlay: "options", ov: null, start: clock(), opts,
      // The SDK's game with its fields in the Classify format (the classic list's).
      game_: g ? Object.assign({ Title: g.title || g.name, Name: g.name, Category: g.category || "",
        Players: g.players || "", Buttons: g.buttons || "", Control: g.control || "", Year: g.year || "",
        Manufacturer: g.manufacturer || "", Rotation: g.rotation || "", Series: g.series || "",
        Status: g.status || "" }, g) : null,
      game() { return this.game_; },
      clock,
      // (with the theme's notice, opts.say, one notice at a time as the classic
      // one: the menu's goes there and the last one said replaces the other)
      say(text, seconds) {
        if (this.opts.say) { this.toast = null; this.opts.say(text, seconds || 1.6); return; }
        this.toast = [text, clock() + (seconds || 1.6)];
      },
      toast: null,
      theme_items: opts.options || [],      // the theme's, not copied (it may change one in onOption)
      theme_name: (boot.theme && boot.theme.name) || "",
      themes: [], theme_pick: 0,
      sounds: boot.sounds || null,
      theme_sounds_on: !(boot.sounds && boot.sounds.theme_sounds_on === false),
      show_clones: fr.clones !== false, group_folders: !!fr.folders, power_exit: fr.power_exit !== false,
      commercial: !!boot.commercial, coin_minutes: COIN_MINUTES.includes(fr.coin_minutes) ? fr.coin_minutes : 5,
      // The SONAR (Tab > SONAR, and the game menu's ONLINE tile): FliperOS's online radar.
      radar_available: !!(boot.radar && boot.radar.available), radar_on: !!(boot.radar && boot.radar.on),
      online_tile: null,
      // The intro video (Tab > INTRO VIDEO, gui/feintro.py): off, random or a video of the folder.
      intro: boot.intro || { choice: "off", label: "OFF", theme: false },
      hidden_count: null, status: null, status_at: -9,
      result: { action: null, changed: {}, frontend: {}, refresh: false, keep: null, say: null },
      // The game menu (fliperos.menu.game): what the popup drawing reads.
      shot: SHOT, abs_now: clock(), media: new Map(), cheevos_: null,
      mediaUrl(game, kind) { return sdk.library.media(game, kind); },
      cheevos(g) { return this.cheevos_ && this.cheevos_.total ? this.cheevos_ : null; },
      // The link tiles (fliperos.link.options: JOIN, STARTED/FULL, NEW, LINK
      // PLAY or LOCAL PARTY PLAY) after PLAY; ov.take is the players picked below.
      link_tiles: [],
      popup_tiles() {
        const g = this.game();
        const tiles = [{ kind: "play", label: "PLAY" }];
        // (the SONAR on, a game that plays online: ONLINE, the Matchmaker)
        if (this.online_tile) tiles.push(Object.assign({ kind: "online" }, this.online_tile));
        const pick = this.overlay === "popup" && this.ov ? this.ov.take : null;
        for (const t of this.link_tiles) {
          const most = t.most || 1;
          tiles.push(Object.assign({}, t, { lit: t.kind === "join" || t.kind === "closed",
            take: Math.min(pick || most, most) }));
        }
        tiles.push({ kind: "fav", label: g && g.Favourite === "1" ? "UNFAVOURITE" : "FAVOURITE" });
        if (g && this.cheevos(g)) tiles.push({ kind: "cheevos", label: "ACHIEVEMENTS" });
        tiles.push({ kind: "more", label: "MORE" });
        return tiles;
      },
    };
    if (m.game_) m.game_.Favourite = g.favourite ? "1" : "";
    // A clone of a merged set (its file is the parent's zip): HIDE THIS CLONE
    // and DELETE PARENT ROM (view.js MERGED_ITEMS); tab_merged is the parent.
    if (g && opts.kind !== "game" && opts.kind !== "sonar") {
      const mine = m;
      fetch("/api/romfiles?id=" + encodeURIComponent(g.id), { cache: "no-store" }).then(r => r.json())
        .then(d => { if (m === mine && d && d.parent) mine.tab_merged = d.parent; }).catch(() => {});
    }
    if (opts.kind === "game") {
      m.overlay = "popup";
      m.ov = { sel: 0, t0: clock(), keep_dim: !!opts.keep_dim };
      sdk.library.cheevos(g.id).then(c => { if (m && c && c.have != null) m.cheevos_ = c; }).catch(() => {});
      // Will PLAY stop first at a bar or a question (fliperos.pending)? Then result.pending.
      const mine = m;
      sdk.pending(g.id).then(p => { mine.pending_ = !!p; }).catch(() => {});
      // Another cabinet on the network: the game's link tiles come in after PLAY.
      sdk.link.options(g.id).then(list => { if (m && Array.isArray(list)) m.link_tiles = list; }).catch(() => {});
      if (m.radar_available && m.radar_on) {
        sdk.call("radar", { op: "tile", id: g.id }).then(t => { if (m && t && t.gid) m.online_tile = t; }).catch(() => {});
      }
    } else if (opts.kind === "sonar") {
      // (the SONAR's question, FliperOS's in every theme: at the start and from fliperos.sonar.open)
      m.overlay = "radarask";
      m.ov = { sel: 0 };
    } else if (opts.kind === "gamefail") {
      // (the game that did not open, FliperOS's in every theme: gui/fefail.py)
      m.overlay = "gamefail";
      m.ov = { sel: 0, fail: opts.fail || {}, page: null, top: 0 };
      sdk.buzz("error").catch(() => {});
    } else if (opts.kind === "controls") {
      // (the first time the frontend opens: Frontend controls before the guide)
      m.overlay = "controls";
      m.ov = { sel: 2, col: 0, wait: null };
      openControls();
    } else {
      const rows = optionRows();
      m.ov = { sel: m.game_ ? 0 : rows[5] };
    }
    heard = ev => controlsHeard(ev);
    sdk.on("controls", heard);
    canvas = document.createElement("canvas");
    canvas.width = T.WIDTH; canvas.height = T.HEIGHT;
    canvas.style.cssText = "position:fixed;left:0;top:0;width:100vw;height:100vh;image-rendering:pixelated;z-index:2147483647";
    document.body.appendChild(canvas);
    back = new PG.Surface(T.WIDTH, T.HEIGHT);
    back.canvas = canvas;
    back.ctx = canvas.getContext("2d");
    back.ctx.imageSmoothingEnabled = false;
    bg = opts.background ? null : BG.pick("stars");
    repeat = {};
    sdk.themes.list().then(list => {
      if (!m) return;
      m.themes = list || [];
      m.theme_pick = Math.max(0, m.themes.findIndex(t => t.active));
    }).catch(() => {});
    hiddenCount();
    sdk._menuInput = onInput;
    requestAnimationFrame(frame);
    return new Promise(resolve => { done = resolve; });
  }

  function close() {
    if (!m) return;
    const r = m.result;
    if (m.toast && clock() < m.toast[1]) r.say = [m.toast[0], m.toast[1] - clock()];
    sdk._menuInput = null;
    if (heard) sdk.off("controls", heard);
    heard = null;
    if (m.overlay === "rename") sdk.input.text(false);
    canvas.remove();
    m = null;
    const fn = done;
    done = null;
    fn(r);
  }

  // ── The drawing: the page's background darkened (the full pages with the animated background) ──
  // The bottom of each frame: the theme's canvas under the menu (opts.under: a
  // canvas, or a function giving it), copied as it is, so the darkening and the
  // menu blend with it in pygame's arithmetic, as in the classic one, where they
  // are drawn on the same screen (the browser's own mixing of two layers is
  // not it). Without it (a theme not made on a canvas), the menu's layer is
  // transparent and the browser mixes.
  function base() {
    const ctx = back.ctx;
    ctx.clearRect(0, 0, back.w, back.h);
    let under = m.opts.under;
    if (typeof under === "function") under = under();
    if (under && under.width === back.w && under.height === back.h) ctx.drawImage(under, 0, 0);
  }

  // The top of each frame: what the theme draws over the menu (opts.over(surface):
  // its notices, as the classic one draws them after its overlays).
  function over() {
    if (m && m.opts.over) m.opts.over(back);
  }

  function frame() {
    if (!m) return;
    const now = clock(), t = now - m.start;
    base();
    const o = m.overlay;
    m.abs_now = now;
    if (o === "popup") { popupFrame(now, t); requestAnimationFrame(frame); return; }
    if (o === "classify" || o === "rename" || o === "more" || o === "cheevos" || o === "controls") {
      if (m.opts.background) m.opts.background(back, t);
      else bg.draw(back, t);
    } else V.dim(back, 160);
    let top = new PG.Surface(T.WIDTH, T.HEIGHT);
    // (on a wide screen, "screen": "fit", the dialog in the 320 band in the middle: V.dialog_space)
    V.dialog_space(top, s => {
      if (o === "more") V.draw_more(m, s, t);
      else if (o === "cheevos") V.draw_cheevos(m, s, t);
      else if (o === "options") V.draw_options(m, s, t);
      else if (o === "sounds") V.draw_sounds(m, s, t);
      else if (o === "sndpick") V.draw_sndpick(m, s, t);
      else if (o === "hidden") V.draw_hidden(m, s, t);
      else if (o === "classify") V.draw_classify(m, s, t);
      else if (o === "rename") V.draw_rename(m, s, t);
      else if (o === "delete") V.draw_delete(m, s);
      else if (o === "controls") V.draw_controls(m, s, t);
      else if (o === "onlinepick") V.draw_onlinepick(m, s, t);
      else if (o === "radarask") V.draw_radarask(m, s, now);
      else if (o === "gamefail") V.draw_gamefail(m, s, now);
      else if (o === "exitkey" || o === "exitpad") V.draw_capture(m, s, t);
    });
    if (m.toast && now < m.toast[1]) V.draw_toast(top, m.toast[0]);
    back.blit(top, [0, 0]);
    over();
    if (o === "options" && now - m.status_at > 1) {
      m.status_at = now;
      // (in shot, as the classic one's --shot: the scrape not started, still counting)
      if (m.shot) m.status = { harvest: { scanned: false } };
      else sdk.status().then(st => { if (m) m.status = st; }).catch(() => {});
    }
    repeatTick(now);
    if (o !== m.last_overlay) {
      if (ALERT.includes(o)) sdk.sound("alert");
      m.last_overlay = o;
    }
    requestAnimationFrame(frame);
  }

  // ── The controls (the classic one's sfx_for and tick) ──
  function onInput(ev) {
    if (!m || ev.type !== "press" || ev.repeat) return;
    const a = ev.action;
    const o = m.overlay;
    if (o === "popup") {
      if (m.ov.act) return;
      const tiles = m.popup_tiles(), n = tiles.length;
      if (a === "b1" && tiles[((m.ov.sel % n) + n) % n].kind === "play") { act(a); return; }
    }
    if (SOUND_OF[a] && !(o === "rename" && a.startsWith("char:"))) sdk.sound(SOUND_OF[a]);
    act(a);
  }

  function repeatTick(now) {
    if (!m || !REPEATS.includes(m.overlay)) { repeat = {}; return; }
    for (const a of ["up", "down"]) {
      const h = sdk.input.held(a);
      if (h == null) { delete repeat[a]; continue; }
      if (!(a in repeat)) repeat[a] = now + FIRST;
      else if (now >= repeat[a]) { repeat[a] = now + 0.12; sdk.sound("move"); act(a); }
    }
  }

  function act(a) {
    const o = m.overlay;
    if (o === "options") optionsAct(a);
    else if (o === "sounds") soundsAct(a);
    else if (o === "sndpick") sndpickAct(a);
    else if (o === "hidden") hiddenAct(a);
    else if (o === "classify") classifyAct(a);
    else if (o === "rename") renameAct(a);
    else if (o === "delete") deleteAct(a);
    else if (o === "popup") popupAct(a);
    else if (o === "more") moreAct(a);
    else if (o === "cheevos") cheevosAct(a);
    else if (o === "onlinepick") onlinepickAct(a);
    else if (o === "radarask") radaraskAct(a);
    else if (o === "gamefail") gamefailAct(a);
    // (Frontend controls: its keys come to FliperOS from the controller; one
    // pressed on the page itself, a PC's fliperos.input.press, goes there too)
    else if (o === "controls" || o === "exitkey" || o === "exitpad") sdk.call("controls", { op: "act", action: a }).catch(() => {});
  }

  // ── The game menu (the popup): the tiles animate before the effect ──
  // Drawn as in the default theme: the page darkened and the card coming in.
  // PLAY closes the menu at once (with its picture in result.frame): the
  // launch animation is the theme's (the TV switching off, in the default one).
  function popupFrame(now, t) {
    popupDone(now);
    if (!m || m.overlay !== "popup") return;
    V.dim(back, Math.round(160 * V.popup_motion(m, now)[2]));
    let top = new PG.Surface(T.WIDTH, T.HEIGHT);
    const [rect, dx] = V.dialog_space(top, s => V.draw_popup(m, s, t));
    top = V.popup_fx(m, top, rect && [rect[0] + dx, rect[1], rect[2], rect[3]], now);
    // The achievements coming: only the corner hourglass (the Setup's).
    if (m.cheevos_wait) V.hourglass(top, now - m.cheevos_wait.t0);
    if (m.toast && now < m.toast[1]) V.draw_toast(top, m.toast[0]);
    back.blit(top, [0, 0]);
    over();
  }

  // PLAY (in the popup, on the "+" page or in the achievements): the menu
  // leaves with a picture of how it was, for the theme to animate from it.
  // result.pending: the game stops first at a FliperOS bar or question (no animation).
  function play() {
    m.result.action = "play";
    m.result.frame = back.copy();
    m.result.pending = !!m.pending_;
    close();
  }

  function popupAct(a) {
    const ov = m.ov;
    if (ov.act) return;
    const tiles = m.popup_tiles();
    const n = tiles.length;
    const tile = tiles[((ov.sel % n) + n) % n];
    const now = clock();
    // On a net play tile with more than one controller here, down goes to the
    // players (row): left and right pick how many this cabinet brings; up goes back.
    const more = tile.net && (tile.most || 1) > 1;
    if (ov.row && !more) ov.row = 0;
    if (a === "down" && more) ov.row = 1;
    else if (a === "up") ov.row = 0;
    else if ((a === "left" || a === "right") && ov.row) ov.take = Math.max(1, Math.min(tile.most, tile.take + (a === "right" ? 1 : -1)));
    else if (a === "left" || a === "right") ov.sel = (ov.sel + (a === "right" ? 1 : -1) + n) % n;
    else if (a === "b2" || a === "esc") ov.act = ["back", now];
    else if (a === "b4") toggleFav().then(on => { if (m && !m.shot) ov.burst = [clock(), !!on]; });
    else if (a === "b1") {
      if (tile.kind === "play") play();
      else if (tile.kind === "fav") toggleFav().then(on => { if (m) ov.act = ["fav", clock(), !!on]; });
      else if (tile.kind === "more") ov.act = ["more", now];
      else if (tile.kind === "cheevos") openCheevos();
      else if (["link", "new", "join", "closed", "online"].includes(tile.kind)) { ov.act = [tile.kind, now]; ov.act_tile = tile; }
      else m.say(tile.label);
    }
  }

  function popupDone(now) {
    const ov = m.ov;
    if (!ov || !ov.act) return;
    const [kind, start] = ov.act;
    // (in shot, as in the classic one: the effect at once, no tile animation)
    if (!m.shot && now - start < V.pop_time(kind)) return;
    if (kind === "more") openMore();
    else if (["link", "new", "join", "closed"].includes(kind)) linkEffect(kind);
    else if (kind === "online") onlineEffect();
    else close();
  }

  // ONLINE (the SONAR): on a game with a versus scoreboard, PARTY or DUEL in
  // FT (onlinepick); without one, the party at once. The Matchmaker opens
  // already playing, waiting for someone, and the frontend comes back after it.
  function onlineEffect() {
    const tile = m.ov.act_tile;
    m.ov.act = null; m.ov.act_tile = null;
    if (!tile) return;
    if (tile.ft) {
      m.overlay = "onlinepick";
      m.ov = { sel: 0, gid: tile.gid, n: tile.n, steps: tile.steps || V.FT_STEPS };
      return;
    }
    playOnline(tile.gid, null);
  }

  function playOnline(gid, ft) {
    m.result.action = "online";
    close();
    sdk.state.flush().catch(() => {}).then(() => sdk.call("radar", { op: "play", gid, ft })).catch(() => {});
  }

  function onlinepickAct(a) {
    const ov = m.ov, steps = ov.steps;
    if (a === "left" || a === "right") ov.sel ^= 1;
    else if ((a === "up" || a === "down") && ov.sel === 1) {
      const at = Math.max(0, steps.indexOf(ov.n));
      ov.n = steps[Math.max(0, Math.min(steps.length - 1, at + (a === "up" ? 1 : -1)))];
    } else if (a === "b1") playOnline(ov.gid, ov.sel === 1 ? ov.n : null);
    else if (a === "b2" || a === "esc") close();
  }

  // A link tile's effect: open the party (LOCAL LINK PLAY, NEW) or join one (JOIN):
  // the menu closes and FliperOS shows the waiting room (fliperos.flow);
  // STARTED/FULL only says so (the menu stays).
  function linkEffect(kind) {
    const tile = m.ov.act_tile;
    m.ov.act = null; m.ov.act_tile = null;
    if (!tile) return;
    if (kind === "closed") { m.say(tile.label); return; }
    const g = m.game();
    const go = kind === "join" ? sdk.link.join(g.id, tile.party.id, tile.take) : sdk.link.host(g.id, tile.take);
    m.result.action = "link";
    close();
    go.catch(() => {});
  }

  function toggleFav() {
    const g = m.game();
    if (!g) return Promise.resolve(false);
    return sdk.favourite(g.id, g.Favourite !== "1").then(on => {
      g.Favourite = on ? "1" : ""; g.favourite = !!on;
      m.result.favourite = !!on;
      if (m.opts.onFavourite) { try { m.opts.onFavourite(!!on); } catch (e) { console.error(e); } }
      m.say(on ? "ADDED TO FAVOURITES" : "REMOVED FROM FAVOURITES");
      return on;
    });
  }

  function backToPopup(kind) {
    m.overlay = "popup";
    m.ov = { sel: Math.max(0, m.popup_tiles().findIndex(t => t.kind === kind)), t0: clock() };
  }

  // The "+" page: what is known about the game (and page 2, the pictures); 1 plays.
  function openMore() {
    const g = m.game();
    m.overlay = "more";
    const ov = m.ov = { game: g, data: null, loading: true, scroll: 0, t0: clock(), page: 0 };
    sdk.library.info(g.id).then(d => { ov.data = d; ov.loading = false; })
      .catch(() => { ov.data = {}; ov.loading = false; });
  }

  function moreAct(a) {
    const ov = m.ov;
    if (a === "up" || a === "down") {
      ov.scroll = Math.max(0, (ov.scroll || 0) + (a === "down" ? 1 : -1));
      ov.scroll_t = clock();
    } else if (a === "left" || a === "right") {
      const page = a === "right" ? 1 : 0;
      if (page !== (ov.page || 0)) {
        const now = clock();
        ov.slide = [ov.page || 0, page, now, ov.scroll || 0];
        ov.pt = now + V.PAGE_SLIDE;
        ov.page = page; ov.scroll = 0;
      }
    } else if (a === "b1") play();
    else if (a === "b4") toggleFav();
    else if (a === "b2" || a === "esc") backToPopup("more");
  }

  // The achievements list (the trophy). While it comes the game menu stays,
  // with only the corner hourglass (m.cheevos_wait); the list opens when it
  // arrives, if the menu is still on that game. 1 does nothing in the list.
  function openCheevos() {
    if (m.cheevos_wait) return;
    const g = m.game();
    const ov = m.cheevos_wait = { game: g, list: null, loading: true, error: false, sel: 0, t0: clock() };
    const arrived = () => {
      ov.loading = false;
      if (!m || m.cheevos_wait !== ov) return;
      m.cheevos_wait = null;
      if (m.overlay === "popup" && m.game() === g && !m.ov.act) { m.overlay = "cheevos"; m.ov = ov; }
    };
    sdk.library.achievements(g.id).then(d => { ov.list = d.list || []; ov.error = !!d.error; arrived(); })
      .catch(() => { ov.error = true; arrived(); });
  }

  function cheevosAct(a) {
    const ov = m.ov, n = (ov.list || []).length;
    if (n && (a === "up" || a === "down")) ov.sel = (ov.sel + (a === "down" ? 1 : -1) + n) % n;
    else if (n && (a === "b3" || a === "b6")) ov.sel = Math.max(0, Math.min(n - 1, ov.sel + (a === "b3" ? -6 : 6)));
    else if (a === "b4") toggleFav();
    else if (a === "b2" || a === "esc") backToPopup("cheevos");
  }

  // ── GAME / THEME / FRONTEND OPTIONS ──
  function optionRows() {
    return [0, 1, 2, 3, 4].concat(V.fe_options(m), V.theme_options(m));
  }

  function saveFrontend(data) {
    Object.assign(m.result.frontend, data);
    return sdk.call("frontend", { data }).then(r => {
      if (r && r.frontend && sdk.boot) {
        sdk.boot.frontend = r.frontend;
        sdk.boot.commercial = r.commercial;
        sdk.boot.credit = r.credit;
      }
      return r;
    }).catch(() => null);
  }

  function setThemeItem(item, step) {
    const values = item.values || [];
    if (!values.length) return;
    const i = Math.max(0, values.findIndex(v => v[0] === item.value));
    item.value = values[(i + step + values.length) % values.length][0];
    m.result.changed[item.key] = item.value;
    if (m.opts.onOption) {
      try { m.opts.onOption(item.key, item.value, item); } catch (e) { console.error(e); }
    }
  }

  function optionsAct(a) {
    const ov = m.ov, sel = ov.sel, g = m.game();
    const rows = optionRows();
    const toggle = a === "left" || a === "right" || a === "b1";
    const item = typeof sel === "string" ? m.theme_items[Number(sel.slice(1))] : null;
    if (a === "up" || a === "down") {
      m.theme_pick = Math.max(0, m.themes.findIndex(t => t.active));   // leaving the THEME row without switching
      const at = Math.max(0, rows.indexOf(sel));
      ov.sel = rows[(at + (a === "down" ? 1 : -1) + rows.length) % rows.length];
    } else if (a === "tab" || a === "b2" || a === "esc") {
      close();
    } else if (item && item.action && a === "b1") {
      m.result.action = item.key;
      close();
    } else if (item && !item.action && toggle) {
      setThemeItem(item, a === "left" ? -1 : 1);
    } else if (sel === OPT.theme && (a === "left" || a === "right")) {
      if (m.themes.length > 1) m.theme_pick = (m.theme_pick + (a === "right" ? 1 : -1) + m.themes.length) % m.themes.length;
    } else if (sel === OPT.theme && a === "b1") {
      const t = m.themes[m.theme_pick];
      if (!t || t.active) m.say(t ? "THEME IN USE" : "NO OTHER THEME", 2);
      else {
        m.say("OPENING " + tiny.upper(t.name || t.id), 3);
        Promise.resolve(m.opts.onLeave ? m.opts.onLeave() : null).catch(() => {}).then(() => sdk.themes.use(t.id));
      }
    } else if (sel === OPT.tsounds && toggle) {
      if (m.sounds && !m.sounds.theme_sounds) m.say("THIS THEME HAS NO SOUNDS OF ITS OWN", 2.2);
      else {
        m.theme_sounds_on = !m.theme_sounds_on;
        m.say(m.theme_sounds_on ? "THEME SOUNDS ON" : "THEME SOUNDS OFF");
        const on = m.theme_sounds_on;
        sdk.settings.get().then(cur => sdk.settings.set(Object.assign({}, cur || {}, { sounds: on })))
          .then(() => sdk.sounds("state")).then(st => { if (st && sdk.boot) sdk.boot.sounds = st; if (m && st) m.sounds = st; })
          .catch(() => {});
      }
    } else if (sel === OPT.clones && toggle) {
      m.show_clones = !m.show_clones;
      saveFrontend({ clones: m.show_clones });
      m.say(m.show_clones ? "CLONES SHOWN" : "CLONES HIDDEN");
    } else if (sel === OPT.folders && toggle) {
      m.group_folders = !m.group_folders;
      saveFrontend({ folders: m.group_folders });
      m.say(m.group_folders ? "GAMES GROUPED BY FOLDER" : "FOLDERS NOT GROUPED");
    } else if (sel === OPT.power && toggle) {
      m.power_exit = !m.power_exit;
      saveFrontend({ power_exit: m.power_exit });
      m.say(m.power_exit ? "POWER BUTTON CLOSES THE GAME" : "POWER BUTTON OFF IN GAMES", 2.2);
    } else if (sel === OPT.commercial && toggle) {
      m.commercial = !m.commercial;
      saveFrontend({ commercial: m.commercial });
      m.say(m.commercial ? "COMMERCIAL MODE ON" : "COMMERCIAL MODE OFF");
    } else if (sel === OPT.radar && toggle) {
      // (FliperOS says SONAR ON or OFF, as in the classic one)
      m.radar_on = !m.radar_on;
      sdk.call("radar", { op: "answer", on: m.radar_on }).then(st => {
        if (st && sdk.boot) sdk.boot.radar = st;
        if (m && st) m.radar_on = !!st.on;
      }).catch(() => {});
    } else if (sel === OPT.intro && toggle) {
      // (FliperOS saves it, as Setup > Frontend > Intro video; INTRO VIDEO OFF or its name)
      sdk.call("intro", { op: "step", d: a === "left" ? -1 : 1 }).then(st => {
        if (!st) return;
        if (sdk.boot) sdk.boot.intro = st;
        if (m) {
          m.intro = st;
          m.say(st.choice === "off" ? "INTRO VIDEO OFF" : "INTRO VIDEO: " + (st.theme ? "THEME" : st.label), 2.2);
        }
      }).catch(() => {});
    } else if (sel === OPT.coin && (a === "left" || a === "right")) {
      const i = COIN_MINUTES.indexOf(m.coin_minutes) + (a === "right" ? 1 : -1);
      m.coin_minutes = COIN_MINUTES[Math.max(0, Math.min(COIN_MINUTES.length - 1, i))];
      saveFrontend({ coin_minutes: m.coin_minutes });
    } else if (a === "b1" && sel === OPT.hidden) {
      openHidden();
    } else if (a === "b1" && sel === OPT.sounds) {
      m.overlay = "sounds"; m.ov = { sel: 0 };
    } else if (a === "b1" && sel === OPT.controls) {
      openControls();
    } else if (a === "b1" && sel === 3 && g) {
      sdk.call("hide", { id: g.id, on: true }).then(() => {
        m.result.refresh = true;
        m.say("HIDDEN: TAB > HIDDEN GAMES BRINGS IT BACK", 2.5);
        close();
      }).catch(() => {});
    } else if (a === "b1" && sel === 0 && g) {
      openClassify();
    } else if (a === "b1" && sel === 1 && g) {
      m.overlay = "rename"; m.ov = { game: g, value: g.Title || g.Name, key: [1, 0] };
      sdk.input.text(true);
    } else if (a === "b1" && sel === 4 && g) {
      openDelete();
    } else if (a === "b1" && sel === 2 && g) {
      // Scrape this game: everything again; only the notice, as in the classic one.
      m.say("SCRAPING...", 60);
      sdk.call("scrape", { id: g.id, auto: false }).catch(() => {});
      close();
    }
  }

  // ── Frontend controls: FliperOS's (gui/uicontrols.py, the classic one's
  // logic). While it is open the keys go to FliperOS, not to the page (the
  // next key or control pressed is the one picked); the "controls" event
  // brings what to draw and, on leaving, where to go (the Tab, or the guide
  // the first time). ──
  function openControls() {
    sdk.call("controls", { op: "open" }).then(snap => { if (m && snap) showControls(snap); }).catch(() => {
      if (m && m.opts.kind === "controls") close();
    });
  }

  function showControls(snap) {
    m.overlay = snap.overlay;
    m.ov = snap.ov;
    m.controls_view = snap.view;
  }

  function controlsHeard(ev) {
    if (!m) return;
    if (ev.screen) { showControls(ev.screen); return; }
    if (m.overlay !== "controls" && m.overlay !== "exitkey" && m.overlay !== "exitpad") return;
    m.result.controls = true;
    if (m.opts.kind === "controls" || ev.leave === "guide") {
      m.result.guide = ev.leave === "guide";
      close();
    } else {
      m.overlay = "options"; m.ov = { sel: OPT.controls };
    }
  }

  // ── Hidden games ──
  function hiddenCount() {
    fetch("/api/hidden", { cache: "no-store" }).then(r => r.json()).then(d => { if (m) m.hidden_count = (d.items || []).length; }).catch(() => {});
  }

  function openHidden() {
    m.overlay = "hidden";
    const ov = m.ov = { rows: [], sel: 0, loading: true };
    fetch("/api/hidden", { cache: "no-store" }).then(r => r.json()).then(d => { ov.rows = d.items || []; ov.loading = false; })
      .catch(() => { ov.loading = false; });
  }

  function hiddenAct(a) {
    const ov = m.ov, rows = ov.rows;
    if ((a === "up" || a === "down") && rows.length) ov.sel = (ov.sel + (a === "down" ? 1 : -1) + rows.length) % rows.length;
    else if (a === "b1" && rows.length) {
      const r = rows.splice(ov.sel, 1)[0];
      ov.sel = Math.min(ov.sel, Math.max(0, rows.length - 1));
      m.hidden_count = rows.length;
      m.result.refresh = true;
      sdk.call("hide", { key: r.key, name: r.name, on: false }).catch(() => {});
      m.say("BACK IN THE LIST: " + String(r.title).toUpperCase(), 2);
    } else if (a === "b2" || a === "tab" || a === "esc") {
      m.overlay = "options"; m.ov = { sel: OPT.hidden };
    }
  }

  // ── Classify, Rename and Delete this game ──
  function openClassify() {
    const g = m.game();
    m.overlay = "classify";
    const ov = m.ov = { game: g, fields: [], sel: 0 };
    fetch("/api/classify?id=" + encodeURIComponent(g.id), { cache: "no-store" }).then(r => r.json())
      .then(d => { ov.fields = d.fields || []; }).catch(() => {});
  }

  function classifyAct(a) {
    const ov = m.ov, fields = ov.fields, n = fields.length + 1;
    if (a === "up" || a === "down") ov.sel = (ov.sel + (a === "down" ? 1 : -1) + n) % n;
    else if ((a === "left" || a === "right") && ov.sel < fields.length) {
      const f = fields[ov.sel];
      if (f[1].length) f[2] = (f[2] + (a === "right" ? 1 : -1) + f[1].length) % f[1].length;
    } else if (a === "b1") {
      const changes = {};
      for (const [field, values, i] of fields) if (values.length && values[i] !== (ov.game[field] || "")) changes[field] = values[i];
      if (Object.keys(changes).length) {
        sdk.call("edit", { id: ov.game.id, changes }).then(ok => {
          if (ok) { m.result.refresh = true; m.result.keep = ov.game.Name; m.say("SAVED"); close(); }
        }).catch(() => {});
      } else close();
    } else if (a === "b2" || a === "esc") { m.overlay = "options"; m.ov = { sel: 0 }; }
  }

  function renameAct(a) {
    const ov = m.ov;
    let [r, c] = ov.key;
    if (a.startsWith("char:")) ov.value += a.slice(5);
    else if (a === "backspace") ov.value = [...ov.value].slice(0, -1).join("");
    else if (a === "up" || a === "down") r = (r + (a === "down" ? 1 : -1) + 5) % 5;
    else if (a === "left" || a === "right") c = (c + (a === "right" ? 1 : -1) + (r < 4 ? 10 : 3)) % (r < 4 ? 10 : 3);
    else if (a === "b1") {
      if (r < 4) ov.value += V.KEYS[r][c];
      else if (c === 0) ov.value += " ";
      else if (c === 1) ov.value = [...ov.value].slice(0, -1).join("");
      else {
        const title = ov.value.trim(), g = ov.game;
        sdk.input.text(false);
        if (title) {
          sdk.call("edit", { id: g.id, changes: { Title: title } }).then(ok => {
            if (ok) { m.result.refresh = true; m.result.keep = g.Name; m.say("RENAMED"); }
            close();
          }).catch(() => close());
        } else close();
        return;
      }
    } else if (a === "b2" || a === "esc") { sdk.input.text(false); m.overlay = "options"; m.ov = { sel: 1 }; return; }
    if (r === 4) c = Math.min(c, 2);
    ov.key = [r, c];
  }

  function openDelete() {
    const g = m.game();
    fetch("/api/romfiles?id=" + encodeURIComponent(g.id), { cache: "no-store" }).then(r => r.json()).then(d => {
      if (!m) return;
      const files = d.files || [];
      // (a clone of a merged set: DELETE PARENT ROM, the parent's zip and with it every clone)
      if (!files.length && d.parent) {
        m.overlay = "delete";
        m.ov = { sel: 1, game: { Title: d.parent.title, Name: d.parent.name }, clone: g, files: d.parent.files || [] };
        return;
      }
      if (!files.length) { m.say("NO FILE OF ITS OWN (IT IS IN THE PARENT'S)", 2.5); close(); return; }
      m.overlay = "delete"; m.ov = { sel: 1, game: g, files };
    }).catch(() => {});
  }

  function deleteAct(a) {
    const ov = m.ov;
    if (["left", "right", "up", "down"].includes(a)) ov.sel ^= 1;
    else if (a === "b1") {
      if (ov.sel === 0) {
        m.result.refresh = true;
        // (a merged clone: FliperOS deletes its parent, from the clone's id)
        const gid = (ov.clone || ov.game).id;
        m.result.deleted = gid;
        // -1: FliperOS asks again on its own screen (the "deleted" event says the end).
        sdk.call("delete", { id: gid }).then(n => { if (m) { if (n !== -1) m.say(n ? "GAME DELETED" : "COULD NOT DELETE IT"); close(); } })
          .catch(() => close());
      } else { m.overlay = "options"; m.ov = { sel: 4 }; }
    } else if (a === "b2" || a === "esc") { m.overlay = "options"; m.ov = { sel: 4 }; }
  }

  // ── Frontend sounds and the file picker ──
  function soundsOp(op, args) {
    return sdk.sounds(op, args).then(st => { if (st && sdk.boot) sdk.boot.sounds = st; if (m && st) m.sounds = st; return st; })
      .catch(() => null);
  }

  function soundRow(key) { return V.SOUND_ROWS.findIndex(r => r[0] === key); }

  function soundsAct(a) {
    const rows = V.SOUND_ROWS, ov = m.ov, sel = ov.sel, key = rows[sel][0];
    if (a === "up" || a === "down") ov.sel = (sel + (a === "down" ? 1 : -1) + rows.length) % rows.length;
    else if (a === "left" || a === "right") {
      if (key === "music_pause") soundsOp("pause");
      else soundsOp("volume", { key, step: a === "right" ? 5 : -5 });
    } else if (a === "b1") {
      if (EVENTS.includes(key) || key === "music") sndpickOpen(key);
      else if (key === "music_pause") soundsOp("pause");
      else soundsOp("test", { key });
    } else if (a === "b4") soundsOp("test", { key });
    else if (a === "b5") soundsOp("reset", { key });
    else if (a === "b2" || a === "tab") { m.overlay = "options"; m.ov = { sel: OPT.sounds }; }
  }

  function sndpickOpen(target, dir, select) {
    const args = { target };
    if (dir != null) { args.dir = dir; if (select != null) args.select = select; }
    return sdk.sounds("pick", args).then(p => {
      if (!p || !m || (m.overlay !== "sndpick" && m.overlay !== "sounds")) return;
      m.overlay = "sndpick"; m.ov = p;
    }).catch(() => {});
  }

  function sndpickAct(a) {
    const ov = m.ov, entries = ov.entries || [], sel = ov.sel;
    const back = () => { m.overlay = "sounds"; m.ov = { sel: soundRow(ov.for) }; };
    if (!entries.length) { if (a === "b2" || a === "tab") back(); return; }
    if (a === "up" || a === "down") ov.sel = (sel + (a === "down" ? 1 : -1) + entries.length) % entries.length;
    else if (a === "b3" || a === "b6") ov.sel = Math.max(0, Math.min(entries.length - 1, sel + (a === "b3" ? -8 : 8)));
    else if (a === "b1") {
      const [kind, , value] = entries[sel];
      if (kind === "dir") sndpickOpen(ov.for, value);
      else if (kind === "up") sndpickOpen(ov.for, value, ov.dir);
      else soundsOp("apply", { target: ov.for, value }).then(back);
    } else if (a === "b4") {
      const [kind, , value] = entries[sel];
      if (kind === "file" && ov.for !== "music") soundsOp("play_file", { target: ov.for, path: value });
    } else if (a === "b2" || a === "tab") back();
  }

  // ── The game that did not open (fliperos-frontend gamefail_act) ──
  // OK closes; LOG shows the end of the log (up/down scroll, left/right a
  // page, B1/B2 back).
  function gamefailAct(a) {
    const ov = m.ov, rows = V.GAMEFAIL_ROWS;
    const last = Math.max(0, (ov.fail.tail || []).length - rows);
    if (ov.page === "log") {
      if (a === "up" || a === "down") ov.top = Math.max(0, Math.min(last, ov.top + (a === "up" ? -1 : 1)));
      else if (a === "left" || a === "right") ov.top = Math.max(0, Math.min(last, ov.top + rows * (a === "left" ? -1 : 1)));
      else if (a === "b1" || a === "b2" || a === "esc") ov.page = null;
      return;
    }
    if (["left", "right", "up", "down"].includes(a)) ov.sel ^= 1;
    else if (a === "b1" && ov.sel === 1) {
      // (fefail.log_top: the error's line with 3 before it, or the end)
      ov.page = "log";
      ov.top = ov.fail.at == null ? last : Math.max(0, Math.min(last, ov.fail.at - 3));
    }
    else if (a === "b1" || a === "b2" || a === "esc") close();
  }

  // ── The SONAR for a theme that does not draw it (fliperos.sonar) ──
  // Its question (YES turns it on), as the default theme's after the guide.
  function radaraskAct(a) {
    if (["left", "right", "up", "down"].includes(a)) m.ov.sel ^= 1;
    else if (a === "b1" || a === "b2") {
      const on = a === "b1" && m.ov.sel === 0;
      m.result.sonar = on;
      sdk.call("radar", { op: "answer", on }).then(st => { if (st && sdk.boot) sdk.boot.radar = st; }).catch(() => {});
      close();
    }
  }

  // Its notice bar (a party in a favourite, or a cabinet's party on the local
  // network: START held joins it, FliperOS reads it), on a layer of its own
  // under the menu with nothing on it but the bar. Hidden while the menu or
  // a FliperOS screen (flow) is open.
  let nCanvas = null, nSurf = null, nSpec = null, nFlow = false;
  function notice(fliperos, spec, flow) {
    if (!sdk) sdk = fliperos;
    nSpec = SHOT ? null : spec || null;
    nFlow = !!flow;
    if (!nSpec) {
      if (nCanvas) nCanvas.remove();
      nCanvas = nSurf = null;
      return;
    }
    if (nCanvas) return;
    nCanvas = document.createElement("canvas");
    nCanvas.width = T.WIDTH; nCanvas.height = T.HEIGHT;
    nCanvas.style.cssText = "position:fixed;left:0;top:0;width:100vw;height:100vh;image-rendering:pixelated;pointer-events:none;z-index:2147483646";
    document.body.appendChild(nCanvas);
    nSurf = new PG.Surface(T.WIDTH, T.HEIGHT);
    nSurf.canvas = nCanvas;
    nSurf.ctx = nCanvas.getContext("2d");
    nSurf.ctx.imageSmoothingEnabled = false;
    requestAnimationFrame(noticeFrame);
  }
  function noticeFrame() {
    if (!nCanvas) return;
    nSurf.fill([0, 0, 0, 0]);
    if (!m && !nFlow) V.draw_radar_notice(null, nSurf, nSpec, clock());
    requestAnimationFrame(noticeFrame);
  }

  root.FliperOSMenu = {
    open,
    game(fliperos, opts) { return open(fliperos, Object.assign({}, opts, { kind: "game" })); },
    controls(fliperos, opts) { return open(fliperos, Object.assign({}, opts, { kind: "controls" })); },
    sonar(fliperos, opts) { return open(fliperos, Object.assign({}, opts, { kind: "sonar" })); },
    gamefail(fliperos, opts) { return open(fliperos, Object.assign({}, opts, { kind: "gamefail" })); },
    notice,
    close,
    get active() { return !!m; },
  };
})(window);
