/*
 * gamefilter.js: the frontend's filter (button 5) in the browser, line by line
 * gui/fefilter.py (the classic frontend and the Matchmaker use that one): the
 * text search, the criteria that hold together, the games like another one
 * and the menu (Menu.act, Menu.view), which view.js draws. The default theme,
 * the theme simulator and the web panel (config/web/games.js) load this file;
 * tests/test_fefilter.py checks that both give the same lists.
 *
 * The games have the romlist's field names (Name, Title, Category...).
 * The state of a list: {saved, q, crit: {criterion: value}, similar}.
 */
(function (root) {
  "use strict";
  const KINDS = [["all", "ALL"], ["arcade", "ARCADE"], ["console", "CONSOLES"], ["computer", "COMPUTERS"]];
  const CONTROL_TYPES = ["Joystick 8-way", "Joystick 4-way", "Joystick 2-way", "Twin joystick", "Analog stick",
    "Trackball", "Spinner", "Paddle", "Positional", "Pedal", "Lightgun", "Keyboard", "Mahjong"];
  const SIMILAR_MAX = 30, SIMILAR_GENRE = 6, SIMILAR_YEAR = 3, SIMILAR_CONTROL = 3, SIMILAR_PLAYERS = 2;
  const MOST_PLAYED = 25;
  const SIMILAR_YEARS = 3, SIMILAR_TITLE = 0.5, SIMILAR_NAME = 6, SIMILAR_MIN = 12;

  const CRITERIA = [
    ["kind", "SYS. TYPE", KINDS.map(k => k[0])], ["system", "SYSTEM", "count"], ["genre", "GENRE", "genre"],
    ["maker", "MAKER", "count"], ["year", "YEAR", "value"], ["series", "SERIES", "count"],
    ["players", "PLAYERS", "value"], ["buttons", "BUTTONS", "value"], ["control", "CONTROL", CONTROL_TYPES],
    ["rotation", "ROTATION", ["Horizontal", "Vertical"]], ["status", "STATUS", ["good", "imperfect", "preliminary"]],
    ["rating", "RATING", ["5", "4", "3", "2", "1"]],
    ["region", "REGION", "count"], ["language", "LANGUAGE", "count"], ["clones", "CLONES", ["parents", "clones"]],
    ["played", "PLAYED", ["favourites", "most", "played", "never"]]];
  const LABELS = {}, ORDER = {};
  for (const [c, label, order] of CRITERIA) { LABELS[c] = label; ORDER[c] = order; }
  const TEXTS = { clones: { parents: "PARENTS ONLY", clones: "CLONES ONLY" },
    played: { favourites: "FAVOURITES", most: "MOST PLAYED", played: "PLAYED", never: "NEVER PLAYED" },
    kind: Object.fromEntries(KINDS) };

  const uniq = list => [...new Set(list)];
  const str = v => (v == null ? "" : String(v));
  const compare = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

  const fold = text => str(text).normalize("NFKD").toLowerCase().replace(/\p{Mn}/gu, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  const last_int = text => { const found = str(text).match(/\d+/g); return found ? Number(found[found.length - 1]) || null : null; };
  const makers = text => uniq(str(text).replace(/\([^)]*\)?/g, "").split(" / ").map(p => p.trim()).filter(p => p && !p.startsWith("<")));
  const genre_of = g => str(g.Category).split(" / ")[0].trim();
  const listed = text => uniq(str(text).split(",").map(p => p.trim()).filter(Boolean));
  const short_title = g => { const title = g.Title || g.Name; return title.split(" (")[0].split(" / ")[0].trim() || title; };
  const capital = s => s.charAt(0).toUpperCase() + s.slice(1).toLowerCase();

  // ── fedata.py: the kinds of control, the Setup's filters, the clones under their parent ──
  const KIND_WORDS = [[["gun"], "Lightgun"], [["trackball", "mouse"], "Trackball"], [["dial", "spinner"], "Spinner"],
    [["paddle"], "Paddle"], [["positional", "wheel", "steering"], "Positional"], [["pedal"], "Pedal"],
    [["stick", "analog"], "Analog stick"], [["keyboard", "keypad"], "Keyboard"], [["mahjong", "hanafuda", "gambling"], "Mahjong"]];
  function control_kind(part) {
    const c = part.trim().toLowerCase();
    if (!c || c === "only_buttons" || c === "buttons") return null;
    if (c.includes("joy")) {
      if (c.startsWith("double") || c.startsWith("triple")) return "Twin joystick";
      const ways = c.match(/\d+/), n = ways ? Number(ways[0]) : 8;
      return [5, 8, 16].includes(n) ? "Joystick 8-way" : n === 3 || n === 4 ? "Joystick 4-way" : "Joystick 2-way";
    }
    const hit = KIND_WORDS.find(([words]) => words.some(w => c.includes(w)));
    return hit ? hit[1] : capital(part.trim());
  }
  const control_kinds = g => uniq(str(g.Control).split(",").map(control_kind).filter(Boolean));

  const play_time = g => number(g.PlayedTime) || number(g.PlayedCount) || 0;
  const number = s => { const t = str(s).trim(); return t && !isNaN(Number(t)) ? Number(t) : null; };
  // The rating from 0 to 100 (0-1, 0-5 or 0-100 in the list), or null.
  function rate_of(g) {
    const n = number(str(g.Rating).replace(",", "."));
    return !n || n < 0 ? null : Math.min(100, n <= 1 ? n * 100 : n <= 5 ? n * 20 : n);
  }
  const NUMERIC = { greater_than: (a, b) => a > b, less_than: (a, b) => a < b,
    greater_than_or_equal: (a, b) => a >= b, less_than_or_equal: (a, b) => a <= b };
  function rule_matches(rule, game) {
    const target = str(game[rule.field]), what = rule.what || "";
    if (NUMERIC[rule.op]) return NUMERIC[rule.op](number(target) || 0, number(what) || 0);
    if (rule.rex === undefined) {
      rule.rex = null;
      if (/[.+*?^$()[\]{}|\\]/.test(what)) {
        try { rule.rex = [new RegExp("^(?:" + what + ")$", "i"), new RegExp(what, "i")]; } catch (e) { /* plain text */ }
      }
    }
    const low = target.toLowerCase(), w = what.toLowerCase(), rex = rule.rex;
    switch (rule.op) {
      case "equals": return !target ? !what : rex ? rex[0].test(target) : low === w;
      case "not_equals": return !target ? !!what : rex ? !rex[0].test(target) : low !== w;
      case "contains": return !!target && (rex ? rex[1].test(target) : low.includes(w));
      case "not_contains": return !target || (rex ? !rex[1].test(target) : !low.includes(w));
      default: return true;
    }
  }
  // (empty first, then the numbers by value, then the rest by its text: fedata.sort_key)
  function sort_key(v) {
    const s = str(v), n = number(s);
    return !s ? [0, 0, ""] : n != null ? [1, n, ""] : [2, 0, s.toLowerCase()];
  }
  function applyFilter(games, flt) {
    if (!flt) return games;
    let out = games.filter(g => {
      for (const rule of flt.rules || []) if (rule_matches(rule, g) === !!rule.exception) return !!rule.exception;
      return true;
    });
    if (flt.sort_by) {
      out = out.map(g => [sort_key(g[flt.sort_by]), g])
        .sort(([a], [b]) => a[0] - b[0] || a[1] - b[1] || compare(a[2], b[2])).map(p => p[1]);
    }
    if (flt.reverse) out.reverse();
    if (flt.limit > 0) out = out.slice(0, flt.limit);
    else if (flt.limit < 0) out = out.slice(flt.limit);
    return out;
  }
  function tree(games) {
    const names = new Map(games.map(g => [g.Name, g])), children = new Map();
    const under = g => g.CloneOf && g.CloneOf !== g.Name && names.has(g.CloneOf);
    for (const g of games) if (under(g)) { if (!children.has(g.CloneOf)) children.set(g.CloneOf, []); children.get(g.CloneOf).push(g); }
    return games.filter(g => !under(g)).map(g => [g, children.get(g.Name) || []]);
  }

  // ── The state ──
  function clean(state) {
    const s = state && typeof state === "object" ? state : {};
    const crit = {}, old = Object.assign({}, s.crit && typeof s.crit === "object" ? s.crit : {});
    // (from before: CATEGORY became GENRE's subgenre, and the Setup's filter is
    // no longer a row: Favourites and Most Played go to PLAYED)
    if (old.category && !old.genre) old.genre = old.category;
    const saved = str(s.saved).toLowerCase();
    if ((saved === "favourites" || saved === "most played") && !old.played) old.played = saved === "favourites" ? "favourites" : "most";
    for (const [c, v] of Object.entries(old)) {
      if (c in LABELS && typeof v === "string" && v) crit[c] = v;
    }
    const text = v => (typeof v === "string" && v ? v : null);
    return { saved: null, q: typeof s.q === "string" ? s.q.slice(0, 60) : "", crit, similar: text(s.similar) };
  }
  // From and to frontend.json's three keys (filters, control_filters, criteria).
  function join(saved, control, rest) {
    const state = clean(Object.assign({}, rest && typeof rest === "object" ? rest : {}, { saved }));
    delete state.crit.control;
    if (typeof control === "string" && control) state.crit.control = control;
    return state;
  }
  function split(state) {
    const rest = {}, crit = Object.assign({}, state.crit);
    delete crit.control;
    if (state.q) rest.q = state.q;
    if (state.similar) rest.similar = state.similar;
    if (Object.keys(crit).length) rest.crit = crit;
    return [state.saved, state.crit.control || null, Object.keys(rest).length ? rest : null];
  }
  const active = s => !!(s.saved || s.q.trim() || Object.keys(s.crit).length || s.similar);

  // ── A list's games. systemOf(game) -> {key, name, kind}; group: the tab of an ALL tile, or null ──
  class Index {
    constructor(games, filters, group, systemOf) {
      this.games = games;
      this.systemOf = systemOf || (() => ({ key: "", name: "", kind: "arcade" }));
      this.filters = new Map((filters || []).map(f => [f.name, f]));
      this.default = (filters || []).find(f => f.name.toLowerCase() === "all games") || null;
      const hide = group === "all" ? [] : group ? ["kind"] : ["kind", "system"];
      this.criteria = CRITERIA.map(c => c[0]).filter(c => !hide.includes(c));
      this.columns = {}; this.bases = new Map(); this.scores = new Map(); this.texts = null; this.family = null;
    }

    gameId(g) { return this.systemOf(g).key + ":" + g.Name; }

    valuesOf(criterion, g) {
      switch (criterion) {
        case "system": return [this.systemOf(g).key];
        case "kind": return [this.systemOf(g).kind];
        // (the genre and the genre / subgenre in one row, as the decade and the year)
        case "genre": { const top = genre_of(g), text = str(g.Category).trim(); return top ? (text.includes(" / ") ? [top, text] : [top]) : []; }
        case "maker": return makers(g.Manufacturer);
        case "year": {
          const year = str(g.Year).slice(0, 4);
          return /^\d{4}$/.test(year) ? [year.slice(0, 3) + "0s", year] : /^\d{3}.$/.test(year) ? [year.slice(0, 3) + "0s"] : [];
        }
        case "players": { const n = last_int(g.Players); return n ? [String(n)] : []; }
        case "buttons": { const n = last_int(g.Buttons); return n ? [String(n)] : []; }
        case "control": return control_kinds(g);
        case "rotation": {
          const turn = str(g.Rotation).toLowerCase();
          return ["0", "180", "horizontal"].includes(turn) ? ["Horizontal"] : ["90", "270", "vertical"].includes(turn) ? ["Vertical"] : [];
        }
        case "status": return [str(g.Status).toLowerCase()].filter(Boolean);
        case "series": return [str(g.Series).trim()].filter(Boolean);
        // (the stars as the drawing rounds them; "4" is four or more)
        case "rating": return ["5", "4", "3", "2", "1"].slice(5 - Math.floor(((rate_of(g) || 0) + 5) / 20));
        case "region": return listed(g.Region);
        case "language": return listed(g.Language);
        case "clones": return [g.CloneOf ? "clones" : "parents"];
        case "played": return (g.Favourite === "1" ? ["favourites"] : []).concat(number(g.PlayedCount) > 0 ? "played" : "never");
        default: return [];
      }
    }

    column(criterion) {
      if (this.columns[criterion]) return this.columns[criterion];
      const col = this.columns[criterion] = this.games.map(g => this.valuesOf(criterion, g));
      if (criterion === "played") {
        // MOST PLAYED: the MOST_PLAYED played longest in this list.
        this.games.map((g, i) => i).filter(i => play_time(this.games[i]) > 0)
          .sort((a, b) => play_time(this.games[b]) - play_time(this.games[a])).slice(0, MOST_PLAYED)
          .forEach(i => { col[i] = col[i].concat("most"); });
      }
      return col;
    }

    base(saved) {
      const flt = this.filters.get(saved) || this.default, name = flt ? flt.name : null;
      if (!this.bases.has(name)) {
        const at = new Map(this.games.map((g, i) => [g, i]));
        this.bases.set(name, applyFilter(this.games, flt).map(g => at.get(g)));
      }
      return this.bases.get(name);
    }

    passing(state, without) {
      without = without || [];
      let out = this.base(without.includes("saved") ? null : state.saved);
      for (const [criterion, value] of Object.entries(state.crit)) {
        if (!this.criteria.includes(criterion) || without.includes(criterion)) continue;
        const col = this.column(criterion);
        out = out.filter(i => col[i].includes(value));
      }
      const words = fold(state.q).split(" ").filter(Boolean);
      if (!words.length) return out;
      if (!this.texts) this.texts = this.games.map(g => fold(["Title", "Name", "Manufacturer", "Year"].map(f => str(g[f])).join(" ")));
      return out.filter(i => words.every(w => this.texts[i].includes(w)));
    }

    seed(similar) { return similar ? this.games.find(g => this.gameId(g) === similar) || null : null; }

    scored(similar) {
      if (!this.scores.has(similar)) {
        const seed = this.seed(similar), out = new Map();
        if (seed) {
          const key = this.systemOf(seed).key, family = seed.CloneOf || seed.Name;
          const ids = new Set(this.games.map(g => this.gameId(g)));
          this.games.forEach((g, i) => {
            const system = this.systemOf(g).key;
            if (g.CloneOf && ids.has(system + ":" + g.CloneOf)) return;
            if (system === key && (family === g.Name || family === g.CloneOf)) return;
            const points = this.similarity(seed, g);
            if (points >= SIMILAR_MIN) out.set(i, points);
          });
        }
        this.scores.set(similar, out);
      }
      return this.scores.get(similar);
    }

    similarity(a, b) {
      const same = f => str(b[f]) !== "" && b[f] === a[f];
      const systems = [this.systemOf(a).name || "", this.systemOf(b).name || ""];
      const like = simtitle(a.Title, b.Title);
      let points = (same("Title") ? 100 : 0) + (same("Series") ? 18 : 0) + (same("Category") ? 12 : 0)
        + (same("Manufacturer") ? 3 : 0) + (systems[1] && systems[0] === systems[1] ? 1 : 0) + SIMILAR_NAME * like;
      const genre = genre_of(a) && genre_of(a) === genre_of(b);
      if (genre && str(a.Category) !== str(b.Category)) points += SIMILAR_GENRE;
      if (!(genre || same("Series") || like >= SIMILAR_TITLE)) return points;
      const years = [a, b].map(g => last_int(str(g.Year).slice(0, 4)));
      if (years.every(y => y && y > 1900) && Math.abs(years[0] - years[1]) <= SIMILAR_YEARS) points += SIMILAR_YEAR;
      const kinds = control_kinds(b);
      if (control_kinds(a).some(k => kinds.includes(k))) points += SIMILAR_CONTROL;
      const players = [a, b].map(g => last_int(g.Players));
      if (players[0] && players[0] === players[1]) points += SIMILAR_PLAYERS;
      return points;
    }

    apply(state) {
      let found = this.passing(state);
      if (state.crit.played === "most" && this.criteria.includes("played")) {
        found = found.map((i, k) => [i, k]).sort((a, b) => play_time(this.games[b[0]]) - play_time(this.games[a[0]]) || a[1] - b[1]).map(p => p[0]);
      }
      if (state.similar && this.seed(state.similar)) {
        const points = this.scored(state.similar), title = i => str(this.games[i].Title || this.games[i].Name).toLowerCase();
        const best = found.filter(i => points.has(i))
          .sort((a, b) => points.get(b) - points.get(a) || compare(title(a), title(b))).slice(0, SIMILAR_MAX);
        const parents = new Map(best.map(i => [this.gameId(this.games[i]), []]));
        for (const i of found) {
          const g = this.games[i];
          const clones = g.CloneOf && g.CloneOf !== g.Name ? parents.get(this.systemOf(g).key + ":" + g.CloneOf) : null;
          if (clones) clones.push(i);
        }
        found = best.flatMap(i => [i].concat(parents.get(this.gameId(this.games[i]))));
      }
      return found.map(i => this.games[i]);
    }

    text(criterion, value) {
      if (criterion === "system") {
        const g = this.games.find(x => this.systemOf(x).key === value);
        return ((g && this.systemOf(g).name) || value).toUpperCase();
      }
      if (criterion === "players") return value + (value === "1" ? " PLAYER" : " PLAYERS");
      if (criterion === "rating") return value + (value === "5" ? " STARS" : "+ STARS");
      if (criterion === "buttons") return value + (value === "1" ? " BUTTON" : " BUTTONS");
      return ((TEXTS[criterion] || {})[value] || value).toUpperCase();
    }

    rows(state) {
      return this.criteria.filter(criterion => {
        if (criterion in state.crit) return true;
        const seen = new Set();
        let full = true;
        for (const values of this.column(criterion)) {
          values.forEach(v => seen.add(v));
          full = full && values.length > 0;
          if (seen.size > 1 || (seen.size && !full)) return true;
        }
        return false;
      });
    }

    // The places of a game's possible parents, by the name, as tree() does
    // (the same name can be in two systems).
    parents(i) {
      if (!this.family) {
        const at = new Map();
        this.games.forEach((g, j) => { if (at.has(g.Name)) at.get(g.Name).push(j); else at.set(g.Name, [j]); });
        this.family = this.games.map(g => (g.CloneOf && g.CloneOf !== g.Name && at.get(g.CloneOf)) || []);
      }
      return this.family[i];
    }

    like(found, state) {
      if (!state.similar || !this.seed(state.similar)) return found;
      const points = this.scored(state.similar);
      return found.filter(i => points.has(i) || this.parents(i).some(p => points.has(p)));
    }

    // A clone with its parent in the same value does not count, as in the
    // menu's total.
    values(state, criterion) {
      const count = new Map(), col = this.column(criterion);
      const found = this.like(this.passing(state, criterion === "kind" ? ["kind", "system"] : [criterion]), state), kept = new Set(found);
      for (const i of found) {
        const above = this.parents(i).filter(p => kept.has(p));
        for (const v of col[i]) if (!above.some(p => col[p].includes(v))) count.set(v, (count.get(v) || 0) + 1);
      }
      const now = state.crit[criterion];
      if (now && !count.has(now)) count.set(now, 0);
      const order = ORDER[criterion], at = v => (order.includes(v) ? order.indexOf(v) : order.length);
      const top = v => v.split(" / ")[0];
      const by = order === "genre" ? (a, b) => (count.get(top(b)) || 0) - (count.get(top(a)) || 0)
        || compare(top(a).toLowerCase(), top(b).toLowerCase()) || Number(a.includes(" / ")) - Number(b.includes(" / "))
        || count.get(b) - count.get(a) || compare(a.toLowerCase(), b.toLowerCase())
        : order === "count" ? (a, b) => count.get(b) - count.get(a) || compare(a.toLowerCase(), b.toLowerCase())
        : order === "value" ? (a, b) => (last_int(a) || 0) - (last_int(b) || 0) || Number(b.endsWith("s")) - Number(a.endsWith("s"))
          : (a, b) => at(a) - at(b) || compare(a, b);
      return [...count.keys()].sort(by).map(v => [v, count.get(v)]);
    }

    set_value(state, criterion, value) {
      if (value == null) delete state.crit[criterion]; else state.crit[criterion] = value;
      if (criterion === "kind" && value && state.crit.system) {
        const g = this.games.find(x => this.systemOf(x).key === state.crit.system);
        if (!g || this.systemOf(g).kind !== value) delete state.crit.system;
      }
    }

    chips(state) {
      const out = [], seed = this.seed(state.similar);
      if (seed) out.push(["similar", "LIKE " + short_title(seed).toUpperCase()]);
      if (state.q.trim()) out.push(["q", "'" + state.q.trim().toUpperCase() + "'"]);
      for (const c of this.criteria) if (state.crit[c]) out.push([c, this.text(c, state.crit[c])]);
      return out;
    }
  }

  const title_words = title => str(title).split(/[([]/)[0].toLowerCase().split(/\s+/).filter(Boolean);
  function simtitle(a, b) {
    const wa = title_words(a), wb = title_words(b);
    return wa.length || wb.length ? wa.filter(w => wb.includes(w)).length * 2 / (wa.length + wb.length) : 0;
  }

  // ── The menu ──
  const KEYS = ["1234567890", "QWERTYUIOP", "ASDFGHJKL-", "ZXCVBNM.:/"], KEYS_LAST = ["SPACE", "DELETE", "OK"], WINDOW = 40;
  const ACTIONS = ["q", "similar", "clear"];
  const mod = (a, n) => ((a % n) + n) % n;

  class Menu {
    constructor(index, state, seed, wide) {
      this.index = index; this.state = clean(state); this.wide = !!wide;
      const found = index.seed(this.state.similar);
      this.seed = found || seed || null;
      if (!found) this.state.similar = null;
      this.level = "rows"; this.sel = 0; this.chip = 0;
      this.vsel = 0; this.vals = []; this.key = [1, 0];
      this.refresh();
    }

    refresh() {
      this.chips = this.index.chips(this.state);
      this.lines = ["q"].concat(this.index.rows(this.state), this.seed ? ["similar"] : [], ["clear"]);
      const list = tree(this.index.apply(this.state));
      this.count = list.length;
      this.games = this.wide ? list.slice(0, WINDOW).map(([g]) => short_title(g).toUpperCase()) : [];
      if (!this.chips.length) this.sel = Math.max(this.sel, 0);
      this.sel = Math.min(this.sel, this.lines.length - 1);
      this.chip = Math.max(0, Math.min(this.chip, this.chips.length - 1));
    }

    get typing() { return this.level === "keys"; }

    changed() { this.refresh(); return "changed"; }

    act(a) { return this["act_" + this.level](a); }

    act_rows(a) {
      const first = this.chips.length ? -1 : 0, n = this.lines.length;
      if (a === "up" || a === "down") this.sel = first + mod(this.sel - first + (a === "down" ? 1 : -1), n - first);
      else if (a === "b3" || a === "b6") this.sel = Math.max(first, Math.min(n - 1, this.sel + (a === "b3" ? -8 : 8)));
      else if ((a === "left" || a === "right") && this.sel < 0) this.chip = mod(this.chip + (a === "right" ? 1 : -1), this.chips.length);
      else if (a === "b2" || a === "b5" || a === "esc") return "close";
      else if (a === "b1") {
        if (this.sel < 0) { this.drop(this.chips[this.chip][0]); return this.changed(); }
        const line = this.lines[this.sel];
        if (line === "clear") {
          if (!active(this.state)) return null;
          this.state = clean({});
          return this.changed();
        }
        if (line === "similar") {
          this.state.similar = this.state.similar ? null : this.index.gameId(this.seed);
          return this.changed();
        }
        if (line === "q") { this.level = "keys"; this.key = [1, 0]; }
        else { this.level = "values"; this.load_values(line); }
      }
      return null;
    }

    drop(what) {
      if (what === "similar") this.state.similar = null;
      else if (what === "q") this.state.q = "";
      else delete this.state.crit[what];
    }

    value_now(line) { return this.state.crit[line] || null; }

    load_values(criterion) {
      this.vals = [[null, null]].concat(this.index.values(this.state, criterion));
      this.vsel = Math.max(0, this.vals.findIndex(v => v[0] === this.value_now(criterion)));
    }

    act_values(a) {
      const n = this.vals.length;
      if (a === "up" || a === "down") this.vsel = mod(this.vsel + (a === "down" ? 1 : -1), n);
      else if (a === "b3" || a === "b6") this.vsel = Math.max(0, Math.min(n - 1, this.vsel + (a === "b3" ? -10 : 10)));
      else if (a === "b2" || a === "b5" || a === "esc") this.level = "rows";
      else if (a === "b1") {
        const line = this.lines[this.sel];
        this.index.set_value(this.state, line, this.vals[this.vsel][0]);
        this.level = "rows";
        this.refresh();
        this.sel = Math.max(0, this.lines.indexOf(line));
        return "changed";
      }
      return null;
    }

    act_keys(a) {
      let [r, c] = this.key;
      const before = this.state.q, n = KEYS.length;
      if (a.startsWith("char:")) { this.state.q += a.slice(5); r = n; c = 2; }
      else if (a === "backspace") this.state.q = before.slice(0, -1);
      else if (a === "up" || a === "down") {
        const nr = mod(r + (a === "down" ? 1 : -1), n + 1);
        if (nr === n) c = Math.min(2, Math.floor(c * 3 / 10));
        else if (r === n) c = [0, 4, 8][c];
        r = nr;
      } else if (a === "left" || a === "right") c = mod(c + (a === "right" ? 1 : -1), r < n ? 10 : 3);
      else if (a === "b1") {
        if (r < n) this.state.q += KEYS[r][c];
        else if (c === 0) this.state.q += " ";
        else if (c === 1) this.state.q = before.slice(0, -1);
        else this.level = "rows";
      } else if (a === "b2" || a === "b5" || a === "esc") this.level = "rows";
      this.key = [r, c];
      this.state.q = this.state.q.slice(0, 60);
      return this.state.q !== before ? this.changed() : null;
    }

    line_view(line) {
      if (line === "q") return ["SEARCH", this.state.q.trim().toUpperCase()];
      if (line === "similar") return ["SIMILAR TO", short_title(this.seed).toUpperCase()];
      if (line === "clear") return ["CLEAR ALL", ""];
      const value = this.state.crit[line];
      return [LABELS[line], value ? this.index.text(line, value) : ""];
    }

    view() {
      const rows = this.lines.map(id => {
        const [label, value] = this.line_view(id);
        return { id, label, value, on: !!(id === "similar" ? this.state.similar : value) };
      });
      const line = this.sel >= 0 ? this.lines[this.sel] : null, valued = line != null && !ACTIONS.includes(line);
      const out = { level: this.level, sel: this.sel, chip: this.chip, count: this.count, chips: this.chips.map(c => c[1]), rows,
        q: this.state.q.toUpperCase(), keys: KEYS, last: KEYS_LAST, key: this.key };
      if (this.wide) {
        out.games = this.games;
        out.hint = { q: "TYPE A PART OF THE NAME, THE SET, THE MAKER OR THE YEAR",
          similar: "THE " + SIMILAR_MAX + " GAMES MOST LIKE " + (this.seed ? short_title(this.seed).toUpperCase() : "")
            + ": GENRE, SERIES, MAKER, YEAR AND CONTROLS", clear: "TAKE ALL THE FILTERS OFF" }[line] || "";
        if (this.level === "rows" && valued) this.load_values(line);
      }
      if (this.level === "values" || (this.wide && valued)) {
        const now = this.value_now(line), first = Math.max(0, this.vsel - WINDOW);
        Object.assign(out, { title: rows[this.sel].label, vsel: this.vsel, first, total: this.vals.length,
          values: this.vals.slice(first, this.vsel + WINDOW + 1).map(([v, n]) => ({ label: v == null ? "ANY"
            : line === "genre" && v.includes(" / ") ? "  " + v.split(" / ").slice(1).join(" / ").toUpperCase() : this.index.text(line, v), count: n, on: v === now })) });
      }
      return out;
    }
  }

  root.GameFilter = { CRITERIA, SIMILAR_MAX, Index, Menu, fold, clean, join, split, active, applyFilter, tree, short_title };
})(typeof window !== "undefined" ? window : globalThis);
