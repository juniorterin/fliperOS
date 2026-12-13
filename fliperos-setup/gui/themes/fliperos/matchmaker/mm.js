/*
 * mm.js: the FliperOS Matchmaker in the default theme. The Matchmaker runs
 * in FliperOS (gui/uimm.py: the same program as the classic one, without a
 * screen) and sends its state in the "mm" event; this page only draws it,
 * with the classic drawings (view.js for the list, mmview.js for its own
 * screens). The controls, the sounds and the music are FliperOS's.
 *
 * MM.state(): the state object the drawing reads (the classic Matchmaker's
 * fields and the answers of its methods); MM.apply(msg): one "mm" event;
 * MM.draw(mm, now): one frame (fliperos-matchmaker's Matchmaker.draw).
 *
 * ?shot=1: the comparison screenshots with pygame (the star sky of seed 7).
 */
(function (root) {
  "use strict";
  const { T, V, W, MMV, BG, PG } = root;
  const MM = {};

  // ── The state ──
  // The games come once in a table (the "games" of each event) and, in the
  // rest of the state, as {"$g": id}: here each id is always the same object.
  function makeGame(mm, g) {
    const cat = mm.cats.find(c => (c.parts || []).includes(g.system)) || mm.cats.find(c => c.key === "@mm/" + g.system) || null;
    return Object.assign({}, g, { art: g.art || "", system: g._missing ? null : (cat || { key: g.system }),
      _sdk: { id: g.id, art: g.art || "" } });
  }

  function decode(mm, v) {
    if (Array.isArray(v)) return v.map(x => decode(mm, x));
    if (v && typeof v === "object") {
      if (typeof v.$g === "string") return mm.games.get(v.$g) || null;
      if (typeof v.$inf === "number") return v.$inf * Infinity;   // (Python's inf: JSON has none)
      const out = {};
      for (const k of Object.keys(v)) out[k] = decode(mm, v[k]);
      return out;
    }
    return v;
  }

  const SETS = ["opened", "groups_open", "parties_open"];

  MM.state = function (opts) {
    opts = opts || {};
    const back = opts.back || new PG.Surface(T.WIDTH, T.HEIGHT, true);
    const mm = {
      shot: false, frozen: !!opts.frozen, back, ui: new PG.Surface(T.WIDTH, T.HEIGHT), top_layer: new PG.Surface(T.WIDTH, T.HEIGHT),
      media: new Map(), anim: {}, games: new Map(), raw: {},
      start: 0, abs_now: 0, bg: opts.bg || BG.pick(opts.frozen ? "stars7" : null),
      cats: [], cat: 0, rows: [], cursor: 0, top: 0, mode: "list", overlay: null, ov: null,
      opened: new Set(), groups_open: new Set(), parties_open: new Set(), devices: [], marks: {},
      link_state: null, flow: null, toast: null, note: null, nowplaying: null, guide: null, status: {},
      // The Matchmaker's own drawing pieces (fliperos-matchmaker: STRIP_ROW, GROUP_NAMES).
      STRIP_ROW: true, GROUP_NAMES: { online: "ONLINE NOW" }, no_theme_options: true,
      // The screen without what goes on top (the strip, the menus, the card),
      // every frame, as pygame's last_screen: the doors, the romlist switch and
      // the duel cards start from it.
      keep_screen_always: true,
      keep_screen(back) { return (this.last_screen = V.copyInto(this.last_screen, back)); },
      // Python's clock: the "now" of the last event and how long ago it came.
      py_now: 0, got_at: 0,
      clock() { return this.frozen ? this.py_now : this.py_now + (performance.now() / 1000 - this.got_at); },
      left() { return Math.max(0, (this.credit_until || 0) - Date.now() / 1000); },
      category() { return this.cats[this.cat] || null; },
      filterName() { return this.filter_name || "All games"; },
      game() {
        const r = this.rows[this.cursor];
        return r ? r[0] : null;
      },
      mediaUrl(game, kind) {
        if (!game || game._missing) return null;
        return root.fliperos && root.fliperos.library ? root.fliperos.library.media(game._sdk, kind)
          : (opts.mediaUrl ? opts.mediaUrl(game, kind) : null);
      },
      artPending(game, kind) {
        const url = kind ? this.mediaUrl(game, kind) : this.mediaUrl(game, "snap") || this.mediaUrl(game, "box");
        return !!url && !PG.image.failed(url) && !PG.image(url);
      },
      description() { return ""; },
      cheevos() { return null; },
      popup_tiles() { return []; },
      say(text, seconds) {        // (the texts of onlinebar.NOTES come in the notification bar, as Frontend.say)
        const spec = V.note_of(text);
        if (spec) { this.note = [spec, this.clock() + Math.max(seconds || 1.6, V.NOTE_SECONDS)]; return; }
        this.toast = [text, this.clock() + (seconds || 1.6)];
      },
      videoFrame() { return null; },

      // The classic Matchmaker's methods, answered from its state.
      status() { return (this.snap || {}).status; },
      me_id() { return ((this.snap || {}).me || {}).id; },
      my_nick() { return this.my_nick_ || ""; },
      room() { return this.room_ || []; },
      room_view() { return this.room_view_; },
      transfer_view() { return this.transfer_view_; },
      outcome_view() { return this.outcome_view_; },
      swipe_cards() { return this.swipe_cards_ || []; },
      card_seen(c) { return c._seen !== false; },
      swipe_game(c) { return c._game || null; },
      page_ids() { const g = this.page_games || {}; return { get: id => g[id] || null }; },
      game_title(gid) { return (this.titles || {})[gid] || (typeof gid === "string" && gid.includes(":") ? gid.split(":")[1].toUpperCase() : null); },
      early_status() { return this.early_status_ || ""; },
      ribbon_page() { return this.ribbon_page_ || null; },
      looking_count(page) { return (this.looking || {})[page] || 0; },
      hosting() { return !!this.hosting_; },
      option_on(key) { return !!(this.options || {})[key]; },
      // The Tab's boxes (auto scrape, BIOS): mm.status is the Matchmaker's own.
      status_boxes() { return this.boxes || {}; },
      gid_of(g) { return g ? g._gid || null : null; },
      pulse(now) {
        if (this.sonar_next == null) return 1;
        const EVERY = 2.8, STEPS = 5;
        const phase = ((((now - (this.sonar_next - EVERY)) / EVERY) % 1) + 1) % 1;
        const k = 0.5 + 0.5 * Math.cos(2 * Math.PI * phase);
        return MMV.pyround(k * (STEPS - 1)) / (STEPS - 1);
      },
      music_bar_quiet() { return !!this.music_quiet; },
      fe_options() { return this.fe_options_ || []; },
      tab_sections() { return [["MATCHMAKER OPTIONS", ["player", "pin", "connection", "show", "auto", "relay"]]]; },
      tab_hint(key) { return (this.tab_hints || {})[key] || ""; },
      draw_tab_row(ui, key, rect, on, right, now) { MMV.tab_row(this, ui, key, rect, on, right, now); },
      // The drawing hooks of the list (feview: title_mark, row_side, list_panel, draw_strip_row).
      title_mark() { return MMV.globe_frame(this.abs_now || this.start); },
      row_side(game, level) {
        if (level || !this.gid_of(game)) return null;
        if (game._missing) return [MMV.rom_width(), (ui, right, y) => MMV.rom_tail(ui, right, y), T.COMMENT];
        const c = (this.snap.counts || {})[this.gid_of(game)] || {};
        const players = c.players || 0, looking = c.looking || 0;
        if (!players && !looking) return null;
        const shift = game.Favourite === "1" ? 0 : 6;
        return [MMV.counts_width(players, looking),
          (ui, right, y) => MMV.counts_tail(ui, right + shift, y, players, looking), T.YELLOW];
      },
      list_panel(ui, game, x, y, now) {
        return MMV.online_panel(this, ui, game, x, y, (this.snap.counts || {})[this.gid_of(game)] || {});
      },
      draw_strip_row(ui, now) { MMV.draw_strip_row(this, ui, now); },
      link_mark: () => null, link_kind: () => null, link_party: () => null, link_parties: () => [],
    };
    return mm;
  };

  // What comes with a name of its own (a method of the same name answers it).
  const RENAMED = { my_nick: "my_nick_", room: "room_", room_view: "room_view_", transfer_view: "transfer_view_",
    outcome_view: "outcome_view_", swipe_cards: "swipe_cards_", early_status: "early_status_",
    ribbon_page: "ribbon_page_", hosting: "hosting_", fe_options: "fe_options_" };

  // One "mm" event: {set: {key: value}, games: {id: game}, now}.
  MM.apply = function (mm, msg) {
    const set = msg.set || {};
    if (set.cats) { mm.cats = set.cats; T.remember_logos(set.cats); }
    for (const [id, g] of Object.entries(msg.games || {})) {
      const old = mm.games.get(id);
      const game = makeGame(mm, g);
      if (old) { for (const k of Object.keys(old)) delete old[k]; Object.assign(old, game); }
      else mm.games.set(id, game);
    }
    if (set.cats) mm.games.forEach((g, id) => Object.assign(g, makeGame(mm, Object.assign({}, g, { system: g.system && g.system.key }))));
    // The same ov as before (ov_id): what the drawing put in it (the Tab's
    // scroll) stays, as in pygame, whose drawing writes in Python's ov.
    const sameOv = !("ov_id" in set) || set.ov_id === mm.ov_id;
    for (const [k, v] of Object.entries(set)) {
      if (k === "cats" || k === "again") continue;
      const before = mm.raw[k];
      mm.raw[k] = v;
      const value = decode(mm, v);
      if (k === "ov") {
        const old = mm.ov;
        if (sameOv && old && value && typeof old === "object" && typeof value === "object")
          for (const key of Object.keys(old))
            if (!(key in value) && !(before && typeof before === "object" && key in before)) value[key] = old[key];
        mm.ov = value;
        continue;
      }
      if (k === "anim") {
        // An animation Python's logic started (feview.spring's (x, v, when)):
        // here only if this page's drawing has none yet (Python's setdefault).
        for (const [key, val] of Object.entries(value || {})) if (!(key in mm.anim)) mm.anim[key] = val;
        continue;
      }
      if (SETS.includes(k)) mm[k] = new Set(value || []);
      else if (k === "bg") {
        // Python's background (stars, snow...): the same kind here (the screenshots keep theirs).
        if (value && !mm.frozen && (!mm.bg || mm.bg.name !== value)) mm.bg = BG.pick(value);
      }
      else if (k === "intro") {
        // The romlist switch: the screen before is the last one drawn here.
        if (value && (!mm.intro || mm.intro.start !== value.start)) {
          mm.intro = Object.assign(value, { old: mm.last_screen ? mm.last_screen.copy() : null, oldUi: mm.last_ui });
        } else if (!value) mm.intro = null;
      } else mm[RENAMED[k] || k] = value;
    }
    // Written again by Python with the same value (the list's top back to 0
    // after the drawing here moved it): applied again.
    if (set.again) {
      const seen = mm.again_seen || {};
      for (const [k, n] of Object.entries(set.again)) {
        if (seen[k] !== undefined && seen[k] !== n && !(k in set) && k in mm.raw) mm[k] = decode(mm, mm.raw[k]);
        seen[k] = n;
      }
      mm.again_seen = seen;
    }
    if (msg.now != null) { mm.py_now = msg.now; mm.got_at = performance.now() / 1000; }
    if ("start" in set) mm.start = set.start;
  };

  // ── A frame: fliperos-matchmaker's Matchmaker.draw ──
  MM.draw = function (mm, now) {
    const back = mm.back;
    // A screen with no drawing (the Matchmaker closing: no screen any more):
    // the last frame stays.
    if (!mm.early && mm.screen !== "home" && !MMV.SCREENS[mm.screen]) return;
    const t = now - mm.start;
    if (mm.early) {
      mm.abs_now = now;
      MMV.draw_early(mm, back, now);
      if (mm.message) {
        const top = new PG.Surface(T.WIDTH, T.HEIGHT);
        MMV.draw_message(mm, top, now - mm.start);
        back.blit(top, [0, 0]);
      }
      return;
    }
    if (mm.screen !== "home") {
      if (mm.screen === "swipe" && mm.swipe && !mm.swipe_under) mm.swipe_under = mm.last_screen ? mm.last_screen.copy() : null;
      MMV.draw(mm, now);
    } else {
      V.draw(mm, now);
      if (mm.card || mm.message) {
        const top = new PG.Surface(T.WIDTH, T.HEIGHT);
        if (mm.card) MMV.draw_card(mm, top, t);
        MMV.draw_message(mm, top, t);
        back.blit(top, [0, 0]);
      }
      if (mm.card_wait) V.hourglass(back, now - mm.card_wait.since);
      if (mm.overlay === "ft") {
        const top = new PG.Surface(T.WIDTH, T.HEIGHT);
        MMV.draw_ft(mm, top, t);
        back.blit(top, [0, 0]);
      }
      if (mm.swipe_down != null && mm.swipe_frame) {
        // Back from the cards: their screen goes down over the list, 8 pixels at a time.
        const k = (now - mm.swipe_down) / MMV.SWIPE_RISE;
        if (k < 1) back.blit(mm.swipe_frame, [0, Math.floor(MMV.pyround(Math.max(0, k) * T.HEIGHT) / 8) * 8]);
      }
    }
    if (mm.screen !== "swipe") mm.swipe_under = null;
    if (mm.fav_notice) {
      const top = new PG.Surface(T.WIDTH, T.HEIGHT);
      MMV.draw_notice(mm, top, now);
      back.blit(top, [0, 0]);
    }
    if (mm.duel) MMV.draw_duel(mm, back, now);
    // The frame drawn (the screen before the next romlist switch, the list under the cards).
    mm.last_frame = mm.last_frame && mm.last_frame.w === back.w ? mm.last_frame : new PG.Surface(back.w, back.h);
    mm.last_frame.copy_from(back);
    if (mm.screen === "swipe" && mm.last_screen) mm.swipe_frame = mm.last_screen.copy();
  };

  root.MM = MM;
})(this);
