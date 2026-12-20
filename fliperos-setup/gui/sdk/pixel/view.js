/*
 * view.js: the FliperOS frontend's drawing (gui/feview.py, with the same
 * names and the same sums). draw(fe, now) draws into fe.back, the 320x240
 * logical screen. The games are the SDK's with pygame's fields (Name,
 * Title, Year...: app.js gameOf), so the sums stay the same as there.
 */
(function (root) {
  "use strict";
  const { Surface, draw: D, transform } = root.PG;
  const { T, W, tiny } = root;
  const pyround = T.pyround;   // Python's round (feview's)
  const ipmod = T.ipmod;       // Python's int(x) % n
  const V = {};

  const SX = () => T.SAFE_X, SW = () => T.SAFE_W, WW = () => T.WIDTH, HH = () => T.HEIGHT;
  const LIST_W = 174, LIST_SH = 74, LIST_PW = 100;
  // What the mouse can pick (widgets.HITS): [[x, y, w, h], ["goto", i]], drawn
  // this frame; the page clears it before drawing.
  V.HITS = [];   // (feview.LIST_PW: the list's 4:3 picture)
  const MARQUEE_SPEED = 28.0, MARQUEE_HOLD = 1.6;   // running text: pixels per second, the wait
  V.LIST_W = LIST_W;

  // ── Pictures ──
  // fe.media: the cache (key -> value), like pygame's.
  function remember(fe, key, value) {
    fe.media.set(key, value);
    if (fe.media.size > 400) fe.media.delete(fe.media.keys().next().value);
    return value;
  }

  V.media = (fe, game, kind) => (game ? fe.mediaUrl(game, kind) : null);

  // The address's picture fitted to w x h (fit: whole; cover: cropped).
  function image(fe, url, w, h, how) {
    if (!url) return null;
    const key = url + "|" + w + "|" + h + "|" + (how || "fit");
    if (fe.media.has(key)) return fe.media.get(key);
    const src = PG.image(url);
    if (!src) return null;
    const k = (how === "cover" ? Math.max : Math.min)(w / src.w, h / src.h);
    const size = [Math.max(1, pyround(src.w * k)), Math.max(1, pyround(src.h * k))];
    // (a file of 8 bits, as pygame loads it, is scaled plainly: its smoothscale refuses it)
    let img = src.indexed ? transform.scale(src, size) : transform.smoothscale(src, size);
    if (how === "cover") {
      const x = ((size[0] - w) / 2) | 0, y = ((size[1] - h) / 2) | 0;
      img = img.subsurface([Math.max(0, x), Math.max(0, y), Math.min(w, size[0]), Math.min(h, size[1])]);
    }
    return remember(fe, key, img);
  }
  V.image = image;

  function blit_center(surf, img, x, y, w, h) {
    if (img) surf.blit(img, [x + ((w - img.w) >> 1), y + ((h - img.h) >> 1)]);
  }

  // Off-air TV snow (a game without a picture): frames of grey noise.
  const STATIC_FRAMES = 10, _static = new Map();
  const STATIC_GRAYS = Array.from({ length: 256 }, (_, i) => pyround(16 + 200 * Math.pow(i / 255, 1.4)));
  function staticNoise(fe, w, h, salt) {
    if (w <= 0 || h <= 0) return null;
    const key = w + "x" + h;
    let frames = _static.get(key);
    if (!frames) {
      frames = [];
      for (let k = 0; k < STATIC_FRAMES; k++) {
        // The same noise as pygame: random.Random(seed).randbytes, in the grey palette.
        const s = new Surface(w, h, true), img = s.ctx.createImageData(w, h);
        const bytes = T.PyRandom(k * 7919 + w * 31 + h).randbytes(w * h);
        for (let i = 0; i < w * h; i++) {
          const g = STATIC_GRAYS[bytes[i]];
          img.data[i * 4] = img.data[i * 4 + 1] = img.data[i * 4 + 2] = g; img.data[i * 4 + 3] = 255;
        }
        s.ctx.putImageData(img, 0, 0);
        frames.push(s);
      }
      if (_static.size > 24) _static.clear();
      _static.set(key, frames);
    }
    const now = fe.abs_now;
    const tick = fe.shot ? 0 : Math.trunc(now * 30);
    const img = frames[T.PyRandom(tick * 131 + (salt || 0)).randrange(STATIC_FRAMES)].copy();
    const band = Math.max(2, (h / 6) | 0);
    const y = fe.shot ? 0 : (Math.trunc(now * h / 2.5) % (h + band)) - band;
    // (pygame's fill: the band above the top goes to 0 whole, as PG.Surface.fill)
    if (y + band > 0) {
      img.ctx.save();
      img.ctx.globalCompositeOperation = "lighter";
      img.ctx.fillStyle = "rgb(22,22,22)";
      img.ctx.fillRect(0, Math.max(0, y), w, band);
      img.ctx.restore();
    }
    return img;
  }

  // The game's video (fe.video: a playing <video>), the picture, or the snow.
  function picture(fe, game, w, h) {
    const v = fe.videoFrame && fe.videoFrame(game, w, h);
    if (v) return v;
    return image(fe, V.media(fe, game, "snap") || V.media(fe, game, "box"), w, h, "cover")
      || (game._missing || fe.artPending(game) ? null : staticNoise(fe, w, h));
  }

  // The notice that the scrape-by-itself is looking for the game's art.
  function looking(ui, x, y, w) {
    const label = w == null || w >= tiny.width("LOOKING FOR ART...") + 6 ? "LOOKING FOR ART..." : "SCRAPING...";
    w = w || tiny.width(label) + 8;
    W.block(ui, [x, y, w, 10], T.BG_DEEP, null);
    D.rect(ui, T.CYAN, [x, y, w, 10], 1);
    tiny.centered(ui, label, T.CYAN, x + (w >> 1), y + 3);
  }

  function tile_frame(surf, rect, on, now) {
    const [x, y, w, h] = rect;
    W.block(surf, rect, T.BG_DEEP, on ? T.PURPLE : null);
    if (on) W.glow(surf, [x + 2, y + 2, w - 4, h - 4], { now });
  }

  function fit(s, w) {
    s = String(s).toUpperCase();
    // (by characters, as Python's s[:-1]: an emoji is one, not two halves)
    const chars = [...s];
    while (chars.length && W.width(chars.join("")) > w) chars.pop();
    s = chars.join("");
    return s;
  }

  // ── Icons ──
  function star(surf, cx, cy, color, r, outline, rot) {
    r = r === undefined ? 7 : r;
    const pts = [];
    for (let i = 0; i < 10; i++) {
      const a = -Math.PI / 2 + (rot || 0) + i * Math.PI / 5;
      const rr = i % 2 === 0 ? r : r * 0.45;
      pts.push([cx + rr * Math.cos(a), cy + rr * Math.sin(a)]);
    }
    D.polygon(surf, color, pts, outline ? 1 : 0);
  }
  V.star = star;

  const GLOBE_SMALL = ["...#####...", ".##..#..##.", ".#..#.#..#.", "#..#...#..#", "#..#...#..#", "###########",
    "#..#...#..#", "#..#...#..#", ".#..#.#..#.", ".##..#..##.", "...#####..."];

  function expand_mark(ui, x, y, opened, color) {
    const c = color || (opened ? T.PINK : T.COMMENT);
    const mark = new Surface(10, 10);
    mark.fill(T.BG_DEEP);
    D.rect(mark, c, [0, 0, 10, 10], 1);
    mark.fill(c, [2, 4, 6, 2]);
    if (!opened) mark.fill(c, [4, 2, 2, 6]);
    mark.set_alpha(opened ? 190 : 120);
    ui.blit(mark, [x, y]);
  }

  // ── Commercial mode ──
  const COIN_W = 80, COIN_H = 30;
  const COIN_CREAM = [236, 232, 218], COIN_GLASS = [178, 176, 170];
  const COIN_CYCLE = 1.6, COIN_PLATE = [6, 6], COIN_TEXT = 27;
  const COIN_FACE = [214, 216, 222], COIN_LINE = [150, 153, 162], COIN_EDGE = [128, 131, 140];
  V.COIN_W = COIN_W; V.COIN_H = COIN_H;

  const coin_slot = (x, y) => [x + 3, y + 8];

  function coin_icon(ui, x, y) {
    D.rect(ui, [112, 114, 120], [x - 1, y - 1, 19, 20], 1);
    ui.fill(T.SPACE, [x, y, 17, 18]);
    ui.fill(COIN_CREAM, [x + 1, y + 1, 5, 16]);
    const [sx, sy] = coin_slot(x, y);
    ui.fill(T.SPACE, [sx - 1, sy - 4, 3, 10]);
    ui.fill(COIN_CREAM, [x + 7, y + 1, 9, 16]);
    ui.fill(COIN_GLASS, [x + 7, y + 12, 9, 5]);
  }

  function coin_moving(ui, x, y, t) {
    const [sx, sy] = coin_slot(x, y);
    const p = (t % COIN_CYCLE) / COIN_CYCLE;
    const h = 10, thick = 3;
    let cx, face;
    if (p < 0.3) {
      const k = p / 0.3;
      cx = pyround(x - 14 + (sx - x + 14) * (1 - Math.pow(1 - k, 2))); face = 7;
    } else if (p < 0.45) {
      cx = sx; face = pyround(7 - (p - 0.3) / 0.15 * 7);
    } else return;
    const w = face + thick;
    const coin = new Surface(w, h);
    D.ellipse(coin, COIN_EDGE, [thick, 0, Math.max(2, face), h]);
    coin.fill(COIN_EDGE, [Math.max(1, face >> 1), 1, thick, h - 2]);
    if (face >= 2) {
      D.ellipse(coin, COIN_FACE, [0, 0, face, h]);
      if (face >= 5) {
        D.ellipse(coin, COIN_LINE, [0, 0, face, h], 1);
        coin.fill(COIN_LINE, [face >> 1, 4, 1, 3]);
      }
    }
    ui.blit(transform.flip(coin, true, false), [cx - (w >> 1), sy - 4]);
  }

  function clock_icon(ui, cx, cy, color, t) {
    D.circle(ui, color, [cx, cy], 7, 2);
    ui.fill(color, [cx - 1, cy - 10, 3, 2]);
    D.line(ui, color, [cx, cy], [cx, cy - 4]);
    const a = t * Math.PI / 2;
    D.line(ui, color, [cx, cy], [cx + pyround(5 * Math.sin(a)), cy - pyround(5 * Math.cos(a))]);
  }

  function time_left(seconds) {
    if (seconds < 60) return Math.ceil(seconds) + " SEC";
    const minutes = Math.ceil(seconds / 60);
    return minutes < 100 ? minutes + " MIN" : Math.floor(minutes / 60) + "H" + String(minutes % 60).padStart(2, "0");
  }

  function coin_box(fe, ui, x, y, t) {
    const left = fe.left();
    W.block(ui, [x, y, COIN_W, COIN_H], T.BG_DEEP, null);
    let border;
    if (left <= 0) {
      const nag = fe.clock() - (fe.nag_at || 0) < 1.5;
      const on = ipmod(t * (nag ? 6 : 2), 2) === 0;
      coin_icon(ui, x + COIN_PLATE[0], y + COIN_PLATE[1]);
      if (on) {
        W.text(ui, "INSERT", T.YELLOW, x + COIN_TEXT, y + 6);
        W.text(ui, "COIN", T.YELLOW, x + COIN_TEXT, y + 17);
      }
      border = nag && on ? T.YELLOW : T.PINK;
    } else {
      const last = left < 60;
      const color = last ? T.RED : T.GREEN;
      const fresh = fe.clock() - (fe.coin_at || 0) < 2;
      clock_icon(ui, x + 14, y + 16, color, t);
      if (!(last && ipmod(t * 2, 2)) && !(fresh && ipmod(t * 6, 2))) {
        W.text(ui, time_left(left), color, x + COIN_TEXT, y + 6);
      }
      tiny.text(ui, "LEFT", T.COMMENT, x + COIN_TEXT, y + 19);
      border = color;
    }
    D.rect(ui, border, [x, y, COIN_W, COIN_H], 2);
    if (left <= 0) coin_moving(ui, x + COIN_PLATE[0], y + COIN_PLATE[1], t);
  }
  V.coin_box = coin_box;

  // ── Arcadeflow's icons (gui/icons/metapics, served by /sys/icon) ──
  const afUrl = (kind, name) => T.icon_url("metapics/" + kind + "/" + name + ".png");

  // The icon cropped from its transparent frame (only the solid part, alpha >= 180).
  function af_source(fe, kind, name) {
    const key = "afsrc|" + kind + "|" + name;
    if (fe.media.has(key)) return fe.media.get(key);
    const url = afUrl(kind, name);
    const src = PG.image(url);
    if (!src) return PG.image.failed(url) && afUrl(kind, name) === url ? remember(fe, key, null) : null;
    const rect = src.get_bounding_rect(180);
    return remember(fe, key, rect[2] && rect[3] ? src.subsurface(rect) : null);
  }

  function af_icon(fe, kind, name, h, color) {
    const key = "af|" + kind + "|" + name + "|" + h + "|" + color;
    if (fe.media.has(key)) return fe.media.get(key);
    const src = af_source(fe, kind, name);
    if (!src) return null;
    const w = Math.max(1, pyround(src.w * h / src.h));
    const small = src.h <= 2 * h;
    const img = (small ? transform.scale : transform.smoothscale)(src, [Math.min(w, 4 * h), h]);
    img.fill(color.concat([255]), null, PG.BLEND_RGBA_MULT);
    return remember(fe, key, img);
  }

  // The genre icon (16x16, white with the drawing in black): only the drawing, in the colour.
  function af_glyph(fe, name, color) {
    const key = "glyph|" + name + "|" + color;
    if (fe.media.has(key)) return fe.media.get(key);
    const url = afUrl("category", name);
    const src = PG.image(url);
    if (!src) return PG.image.failed(url) && afUrl("category", name) === url ? remember(fe, key, null) : null;
    const out = new Surface(src.w, src.h);
    const d = src.ctx.getImageData(0, 0, src.w, src.h).data;
    const o = out.ctx.createImageData(src.w, src.h);
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] > 128 && d[i] + d[i + 1] + d[i + 2] < 384) {
        o.data[i] = color[0]; o.data[i + 1] = color[1]; o.data[i + 2] = color[2]; o.data[i + 3] = 255;
      }
    }
    out.ctx.putImageData(o, 0, 0);
    const rect = out.get_bounding_rect();
    return remember(fe, key, rect[2] && rect[3] ? out.subsurface(rect) : null);
  }

  // Os generos do ScreenScraper sem o nome de um icone do Arcadeflow: o
  // GENRE_ALIASES do feview.py.
  const GENRE_ALIASES = {
    fighting: "fighter", fighting2d: "fighter2d", fighting25d: "fighter25d", fighting3d: "fighter3d",
    fightingversus: "fighterversus", fightingvscoop: "fighterversuscoop",
    racing: "race", racingfpv: "race1stpersview", racingtpv: "race3rdpersview",
    motorcycleracefpv: "motorcyclerace1stpers",
    motorcycleracetpv: "motorcyclerace3rdpers", horseracing: "sportshorseracing",
    roleplayinggame: "rpg", partybasedrpg: "rpg",
    shooterfpv: "shooter1stperson", shootertpv: "shooter3rdperson", shootertopview: "shooterfield",
    sportsfootballsoccer: "sportssoccer", sportsfootballamerican: "sportsamerfootball",
    sportswater: "sportsswimming", puzzleglide: "puzzlesliding", puzzlethrow: "puzzletoss",
    music: "musicanddance", musicanddancing: "musicanddance", dancing: "rhythmdance",
    huntingandfishing: "simulationfishandhunt", casualgame: "miscminigames", shougi: "tabletopshouji",
  };

  function genre_icon(fe, game, h, color) {
    const cat = game.Category || "";
    if (!cat) return null;
    const full = cat.toLowerCase().replace(/[^a-z0-9]/g, "");
    const main = cat.split("/")[0].toLowerCase().replace(/[^a-z0-9]/g, "");
    for (const name of [full, GENRE_ALIASES[full], main, GENRE_ALIASES[main], main.replace(/s+$/, "")]) {
      let img = name ? af_glyph(fe, name, color) : null;
      if (img && img.h > h) img = transform.smoothscale(img, [Math.max(1, pyround(img.w * h / img.h)), h]);
      if (img) return img;
    }
    return null;
  }

  const PLAYER_ICON = ["......####......", ".....######.....", "....########....", "....########....", "....########....",
    "....########....", ".....######.....", "......####......", "................", "...##########...",
    "..############..", ".##############.", ".##############.", ".##############.", ".##############.", ".##############."];

  // Onde comeca o numero de jogadores no boneco: logo depois da cabeca (ela
  // vai ate a coluna 12 de 16 do PLAYER_ICON), com 1 pixel de folga.
  const players_num_x = img => pyround(img.w * 12 / PLAYER_ICON[0].length) + 1;

  function players_icon(fe, color, h) {
    const key = "players|" + color + "|" + h;
    if (!fe.media.has(key)) {
      let img = new Surface(16, 16);
      PLAYER_ICON.forEach((row, y) => [...row].forEach((c, x) => { if (c === "#") img.set_at([x, y], color.concat([255])); }));
      if (h && h !== 16) img = transform.smoothscale(img, [pyround(16 * h / 16), h]);
      remember(fe, key, img);
    }
    return fe.media.get(key);
  }

  function lightgun_icon(fe, h, color) {
    const key = "lightgun|" + h + "|" + color;
    if (!fe.media.has(key)) {
      const k = 8, img = new Surface(64 * k, 40 * k);
      const white = [255, 255, 255, 255], clear = [0, 0, 0, 0];
      const rect = (x, y, w, hh, r, c) => roundRect(img, c || white, [x * k, y * k, w * k, hh * k], pyround((r || 0) * k));
      const poly = pts => D.polygon(img, white, pts.map(([x, y]) => [x * k, y * k]));
      rect(22, 8, 20, 22, 8); rect(27, 13, 10, 12, 4, clear);
      poly([[8, 12], [27, 12], [20, 36], [3, 36]]);
      rect(2.5, 32, 17.5, 7, 3); rect(5, 3, 56, 13, 4); rect(52, 0.5, 4, 4, 1);
      poly([[30, 15], [33, 15], [32, 22], [30, 22]]);
      // The shadow (BLEND_RGBA_MULT of a gradient): white becomes the row's grey.
      for (let y = 0; y < img.h; y++) {
        const v = pyround(255 - 85 * y / img.h);
        img.fill([v, v, v, 255], [0, y, img.w, 1], PG.BLEND_RGBA_MULT);
      }
      let out = img.subsurface(img.get_bounding_rect());
      out = transform.smoothscale(out, [Math.max(1, pyround(out.w * h / out.h)), h]);
      out.fill(color.concat([255]), null, PG.BLEND_RGBA_MULT);
      remember(fe, key, out);
    }
    return fe.media.get(key);
  }

  // (pygame.draw.rect with border_radius, pixel for pixel: prect; the canvas's roundRect is smoothed)
  function roundRect(surf, color, rect, r) {
    prect(surf, color, rect.map(Math.trunc), r);
  }

  function control_icon(fe, game, h, color) {
    const c = (game.Control || "").toLowerCase();
    let name = null;
    if (c.includes("lightgun") || c.split(",").includes("gun")) return lightgun_icon(fe, h, color);
    if (c.includes("trackball")) name = "control_trackball";
    else if (c.includes("double joystick")) name = "control_double_joystick";
    else if (c.includes("pedal")) name = "control_paddle_pedal";
    else if (c.includes("paddle") || c.includes("dial")) name = "control_paddle";
    else if (c.includes("analog")) name = "control_joystick_analog";
    else if (c.includes("2-way")) name = "control_joystick_2way";
    else if (c.includes("4-way")) name = "control_joystick_4way";
    else if (c.includes("joystick")) name = "control_joystick_8way";
    return name ? af_icon(fe, "overlaycontroller", name, h, color) : null;
  }

  function buttons_icon(fe, game, h, color) {
    const n = String(game.Buttons || "").trim();
    if (!/^\d+$/.test(n)) return null;
    const v = +n;
    const name = String([0, 1, 2, 3, 4, 6].includes(v) ? v : (v >= 5 ? 6 : 0));
    return af_icon(fe, "overlaybuttons", name, h, color);
  }

  function control_short(control) {
    const c = control.split(",")[0].trim().toLowerCase();
    const inside = /\(([^()]*)\)/.exec(c);
    if (c.includes("joystick") && inside) return (c.startsWith("double") ? "2x " : "") + inside[1];
    return c;
  }

  function icon_rows(fe, game, h, iconsOnly) {
    h = h || 10;
    const rows = [];
    if (game.Category) rows.push([genre_icon(fe, game, h, T.CYAN), game.Category.split(" / ")[0], T.CYAN]);
    const players = String(game.Players || "").trim();
    if (/^\d+$/.test(players) && !iconsOnly) rows.push([players_icon(fe, T.GREEN, h), players, T.GREEN]);
    if (game.Control) rows.push([control_icon(fe, game, h, T.PINK), control_short(game.Control), T.PINK]);
    const parts = [];
    if (game.Buttons) parts.push(game.Buttons + " BTN");
    if (players && !/^\d+$/.test(players) && !iconsOnly) parts.push(players + "P");
    if (parts.length) rows.push([buttons_icon(fe, game, h, T.YELLOW), parts.join(", "), T.YELLOW]);
    return rows;
  }
  V.icon_rows = icon_rows;

  function icon_line(fe, ui, game, x, y, right, h, rows) {
    h = h || 10;
    for (const [img, text, color] of rows || icon_rows(fe, game, h)) {
      if (img) {
        if (x + img.w > right) break;
        ui.blit(img, [x, y]);
        x += img.w + 3;
      }
      const label = text.toUpperCase();
      if (x + tiny.width(label) > right) break;
      x += tiny.text(ui, label, T.FG, x, y + ((h - 5) >> 1)) + 10;
    }
    return x;
  }
  V.icon_line = icon_line;

  // ── The game's info ──
  const sameColor = (a, b) => a[0] === b[0] && a[1] === b[1] && a[2] === b[2];

  function facts_line(game) {
    return [game.Year, (game.Manufacturer || "").split(" (")[0]].filter(Boolean).join(" ");
  }
  V.facts_line = facts_line;

  // The game's rating from 0 to 100 (the list's Rating: 0-1 from Skyscraper,
  // 0-5 or 0-100), or null without one.
  function rate_of(game) {
    const t = String(game.Rating == null ? "" : game.Rating).trim().replace(",", ".");
    const n = t === "" ? NaN : Number(t);
    if (!Number.isFinite(n) || n <= 0) return null;
    return Math.min(100, n <= 1 ? n * 100 : (n <= 5 ? n * 20 : n));
  }
  V.rate_of = rate_of;

  const TINY_STARS_W = 5 * 6 - 1;   // the five stars of the rating (TINY_STAR, 5x5, 1 pixel apart)

  // The five stars of the rating at the small font's height (the favourites'
  // little star, TINY_STAR), the half one with its left half lit; gives the width.
  function tiny_stars(surf, x, y, rate) {
    const n = pyround(Math.max(0, Math.min(100, rate)) / 10) / 2;
    for (let i = 0; i < 5; i++) {
      const lit = n >= i + 1 ? 5 : (n > i ? 3 : 0);
      TINY_STAR.forEach((bits, row) => {
        for (let col = 0; col < bits.length; col++) {
          if (bits[col] !== ".") surf.fill(col < lit ? T.YELLOW : T.LINE, [x + i * 6 + col, y + row, 1, 1]);
        }
      });
    }
    return TINY_STARS_W;
  }

  // The rating (the stars, still) and then the year and maker (what does not
  // fit runs). small: in the small font; else in the normal one, the stars in
  // the middle of its height. No rating: the text only; neither: nothing (false).
  function rated_facts(ui, game, x, y, w, now, color, small) {
    const rate = rate_of(game), facts = facts_line(game);
    if (rate == null && !facts) return false;
    if (rate != null) {
      tiny_stars(ui, x, y + (small ? 0 : 1), rate);
      x += TINY_STARS_W + 5; w -= TINY_STARS_W + 5;
    }
    if (facts && w > 8) ticker(ui, small ? tiny_img(facts.toUpperCase(), color) : text_img(facts.toUpperCase(), color), x, y, w, now);
    return true;
  }

  function icon_strip(fe, ui, game, x, y, right) {
    const players = String(game.Players || "").trim();
    const width = ([img, text, color]) => (sameColor(color, T.GREEN) ? Math.max(img.w, players_num_x(img) + tiny.width(text)) : img ? img.w : tiny.width(text));
    let items = [], h;
    for (h of [16, 13, 10]) {
      items = [];
      for (let [img, text, color] of icon_rows(fe, game, h, true)) {
        if (sameColor(color, T.YELLOW)) img = buttons_icon(fe, game, pyround(h * 0.75), T.YELLOW);
        items.push([img, text.toUpperCase(), color]);
        if (sameColor(color, T.CYAN) && /^\d+$/.test(players)) items.push([players_icon(fe, T.GREEN, h - 2), players, T.GREEN]);
      }
      if (/^\d+$/.test(players) && !items.some(i => sameColor(i[2], T.GREEN))) items.unshift([players_icon(fe, T.GREEN, h - 2), players, T.GREEN]);
      if (!items.length) return 0;
      if (items.reduce((s, i) => s + width(i), 0) + 6 * (items.length - 1) <= right - x || h === 10) break;
    }
    for (const item of items) {
      const [img, text, color] = item;
      if (x + width(item) > right) break;
      if (sameColor(color, T.GREEN)) {
        const top = y + ((h - img.h) >> 1);
        ui.blit(img, [x, top]);
        // O numero pequeno e cinza no alto, junto da cabeca (no vao acima do ombro).
        tiny.text(ui, text, T.COMMENT, x + players_num_x(img), top);
      } else if (img) ui.blit(img, [x, y + ((h - img.h) >> 1)]);
      else tiny.text(ui, text, color, x, y + ((h - 5) >> 1));
      x += width(item) + 6;
    }
    return h;
  }

  const TROPHY = [".YYYYY.", "YYYYYYY", "Y.YYY.Y", ".YYYYY.", "..YYY..", "...Y...", ".YYYYY."];

  // The dots of a 7x7 LED panel on the DMD chip (ArcadeDMD's live marquee, gui/fedmd.py).
  const DMD_DOTS = ["Y.Y.Y.Y", ".......", "Y.Y.Y.Y", ".......", "Y.Y.Y.Y", ".......", "Y.Y.Y.Y"];
  const CHIP_GAP = 3;   // pixels between a chip's icon and its text

  // A band of three diagonals sweeps the 4x4 DMD panel at 10 steps a second, like a
  // scrolling marquee; the other dots stay dark (T.LINE). Two colours, no blending (CRT).
  const dmd_dot_lit = (i, j, now) => (((i + j - Math.trunc(now * 10)) % 7) + 7) % 7 < 3;
  const chip_clock = fe => (fe.shot ? 0 : fe.abs_now || 0);

  function play_chips(ui, game, x, y, trophy, now = 0) {
    const chips = [];
    if (game.Favourite === "1") chips.push(["* FAV", T.YELLOW, null, null]);
    if (game.PlayedCount) chips.push(["PLAYED " + game.PlayedCount + "X", T.COMMENT, null, null]);
    if (trophy) {
      const [have, total] = trophy;
      chips.push([have + "/" + total, total && have >= total ? T.YELLOW : T.FG, TROPHY, T.YELLOW]);
    }
    if (game.Dmd === "1") chips.push(["DMD", T.ORANGE, DMD_DOTS, T.ORANGE]);
    for (const [text, color, icon, iconColor] of chips) {
      const lead = icon ? 3 + 7 + CHIP_GAP : 4;
      const w = tiny.width(text) + lead + 4;
      W.block(ui, [x, y, w, 10], T.BG_DEEP, null);
      D.rect(ui, T.LINE, [x, y, w, 10], 1);
      if (icon) icon.forEach((row, j) => [...row].forEach((c, i) => {
        if (c !== "Y") return;
        const lit = icon !== DMD_DOTS || dmd_dot_lit(i >> 1, j >> 1, now);
        ui.fill(lit ? iconColor : T.LINE, [x + 3 + i, y + 2 + j, 1, 1]);
      }));
      tiny.text(ui, text, color, x + lead, y + 3);
      x += w + 4;
    }
    return chips.length ? 14 : 0;
  }

  // The synopsis rising slowly (the game's text, fe.description).
  const SYNOPSIS_FADE = 10, SYNOPSIS_SPEED = 6.0, SYNOPSIS_WAIT = 2.0;
  const TINY_SWAP = { '"': "'", "`": "'", ";": ",", "[": "(", "]": ")", "{": "(", "}": ")" };

  function wrap_tiny(text, w) {
    text = text.normalize("NFKD").replace(/[^\x00-\x7f]/g, "").replace(/["`;[\]{}]/g, c => TINY_SWAP[c]);
    const lines = [];
    for (const para of text.split("\n")) {
      let line = "";
      for (let word of para.split(/\s+/).filter(Boolean)) {
        while (tiny.width(word) > w) {
          const cut = Math.max(1, (w / 4) | 0);
          if (line) { lines.push(line); line = ""; }
          lines.push(word.slice(0, cut));
          word = word.slice(cut);
        }
        const joined = (line + " " + word).trim();
        if (tiny.width(joined) <= w) line = joined;
        else { lines.push(line); line = word; }
      }
      lines.push(line);
    }
    while (lines.length && !lines[lines.length - 1]) lines.pop();
    return lines;
  }

  function fade_mask(fe, w, h, top) {
    const key = "fade|" + w + "|" + h + "|" + top;
    if (!fe.media.has(key)) {
      const mask = new Surface(w, h);
      mask.fill([255, 255, 255, 255]);
      for (let i = 0; i < SYNOPSIS_FADE; i++) mask.fill([255, 255, 255, pyround(255 * i / SYNOPSIS_FADE)], [0, h - 1 - i, w, 1]);
      for (let i = 0; i < top; i++) mask.fill([255, 255, 255, pyround(255 * i / top)], [0, i, w, 1]);
      remember(fe, key, mask);
    }
    return fe.media.get(key);
  }

  function draw_synopsis(fe, ui, game, box, now) {
    const [x, y, w, h] = box;
    const text = h >= 24 ? fe.description(game) : "";
    if (!text) return;
    const key = "desc-img|" + text.length + "|" + game.id + "|" + w;
    let img = fe.media.get(key);
    if (!img) {
      const lines = wrap_tiny(text, w - 2);
      img = new Surface(w, Math.max(1, lines.length * 7));
      lines.forEach((line, i) => tiny.text(img, line, T.FG, 0, i * 7));
      remember(fe, key, img);
    }
    if (fe.synopsis_game !== game.id) { fe.synopsis_game = game.id; fe.synopsis_at = now; }
    const view = new Surface(w, h);
    if (img.h <= h) view.blit(img, [0, 0]);
    else {
      const period = img.h + (h >> 1);
      const moved = Math.trunc(Math.max(0, now - fe.synopsis_at - SYNOPSIS_WAIT) * SYNOPSIS_SPEED);
      const off = moved % period;
      view.blit(img, [0, -off]);
      view.blit(img, [0, period - off]);
      const top = Math.min(SYNOPSIS_FADE, moved);
      // (the mask's BLEND_RGBA_MULT: only the alpha changes, the text is one colour)
      const m = fade_mask(fe, w, h, top).px(), d = view.px();
      for (let i = 3; i < d.length; i += 4) if (d[i] && m[i] !== 255) d[i] = (d[i] * m[i] + 255) >> 8;
      view.changed();
    }
    ui.blit(view, [x, y]);
  }

  // ── Running text ──
  function text_img(s, color, big) {
    if (big) return W.big(s, 1, W.LABEL);
    const surf = new Surface(W.width(s) + 1, 10);
    W.text(surf, s, color, 0, 0);
    return surf;
  }
  V.text_img = text_img;

  function ticker(ui, img, x, y, w, now, always) {
    if (img.w <= w && !always) { ui.blit(img, [x, y]); return; }
    const period = Math.max(img.w + 40, w);
    const off = ipmod(now * MARQUEE_SPEED, period);
    const old = ui.push_clip([x, y - 2, w, img.h + 4]);
    ui.blit(img, [x - off, y]);
    ui.blit(img, [x - off + period, y]);
    ui.pop_clip(old);
  }
  V.ticker = ticker;

  // (feview.ticker_fade) what fits sits in the middle of w; what does not runs
  // and fades out at both ends (edge_mask: TICKER_FADE pixels each side).
  const TICKER_FADE = 16;
  const edgeMasks = new Map();
  function edge_mask(w, h) {
    const key = w + "|" + h;
    if (!edgeMasks.has(key)) {
      const mask = new Surface(w, h);
      mask.fill([255, 255, 255, 255]);
      for (let i = 0; i < TICKER_FADE; i++) {
        const a = pyround(255 * i / TICKER_FADE);
        mask.fill([255, 255, 255, a], [i, 0, 1, h]);
        mask.fill([255, 255, 255, a], [w - 1 - i, 0, 1, h]);
      }
      edgeMasks.set(key, mask);
    }
    return edgeMasks.get(key);
  }
  function ticker_fade(ui, img, x, y, w, now) {
    if (img.w <= w) { ui.blit(img, [x + ((w - img.w) >> 1), y]); return; }
    const view = new Surface(w, img.h);
    ticker(view, img, 0, 0, w, now);
    // (the mask's BLEND_RGBA_MULT: only the alpha changes where the mask is not 255)
    const m = edge_mask(w, img.h).px(), d = view.px();
    for (let i = 3; i < d.length; i += 4) if (d[i] && m[i] !== 255) d[i] = (d[i] * m[i] + 255) >> 8;
    view.changed();
    ui.blit(view, [x, y]);
  }
  V.ticker_fade = ticker_fade;

  // ── The new list coming in (switching romlists) ──
  // The old screen leaves (leave) and the new one comes in piece by piece
  // (part), each on a layer of its own while it comes in, with the style's
  // movement (enter).
  const INTRO = 0.85, INTRO_EXIT = 0.25, INTRO_PART = 0.35;
  const INTRO_DELAY = { title: 0.0, chrome: 0.05, row: 0.06, thumb: 0.06, picture: 0.1, logo: 0.2, icons: 0.26, text: 0.3 };
  const INTRO_STEP = { row: 0.022, thumb: 0.045 };
  V.INTRO = INTRO;

  function intro_now(fe) {
    const intro = fe.intro;
    if (!intro || fe.shot || intro.style === "slide") return null;
    const t = fe.abs_now - intro.start;
    return t < INTRO && t >= 0 ? [intro.style, intro.side, t] : null;
  }

  function intro_progress(fe, name, order) {
    const state = intro_now(fe);
    if (!state) return null;
    if (state[0] === "curtain") return state[2] < INTRO_EXIT ? 0 : null;
    const t = state[2] - INTRO_EXIT * 0.6 - INTRO_DELAY[name] - (INTRO_STEP[name] || 0) * (order || 0);
    const p = t / INTRO_PART;
    return p >= 1 ? null : Math.max(0, p);
  }

  // A piece of the screen: outside a switch, straight onto ui; during one, onto a layer.
  function part(fe, ui, name, order, draw) {
    const p = intro_progress(fe, name, order);
    if (p === null) { draw(ui); return; }
    const pool = fe.layers || (fe.layers = []);
    const i = fe.layer_n = (fe.layer_n || 0) + 1;
    let layer = pool[i - 1];
    if (!layer || layer.w !== ui.w || layer.h !== ui.h) layer = pool[i - 1] = new Surface(ui.w, ui.h);
    layer.clip = null;
    layer.fill([0, 0, 0, 0]);
    layer.clip = ui.clip ? ui.clip.slice() : null;
    layer.track = [layer.w, layer.h, 0, 0];
    draw(layer);
    if (p > 0) place(ui, layer, rect => enter(fe.intro.style, fe.intro.side, name, p, rect));
    layer.track = null;
  }

  const ribbon_center = () => [WW() / 2, 118];

  function bounce(p) {
    if (p < 1 / 2.75) return 7.5625 * p * p;
    if (p < 2 / 2.75) { p -= 1.5 / 2.75; return 7.5625 * p * p + 0.75; }
    if (p < 2.5 / 2.75) { p -= 2.25 / 2.75; return 7.5625 * p * p + 0.9375; }
    p -= 2.625 / 2.75;
    return 7.5625 * p * p + 0.984375;
  }

  function enter(style, side, name, p, rect) {
    const e = 1 - Math.pow(1 - p, 3);
    const [rx, ry, rw, rh] = rect;
    const cx = rx + Math.floor(rw / 2), cy = ry + Math.floor(rh / 2);     // (pygame's Rect.center: whole pixels)
    const plain = { dy: (1 - e) * (name === "title" ? -10 : 10), alpha: e };
    if (style === "cascade") {
      if (name === "title") return { dy: -(1 - e) * 24, alpha: e };
      return { dx: side * (1 - e) * WW() * 0.55, alpha: Math.min(1, e * 1.6) };
    }
    if (style === "drum") {
      if (name === "title") return { dy: -(1 - e) * 24, alpha: e };
      if (name === "row") return { dy: (1 - e) * HH() * 0.7, sy: 0.55 + 0.45 * e, alpha: Math.min(1, e * 2) };
      return { dy: (1 - e) * 70, alpha: e };
    }
    if (style === "blinds") return { sy: Math.max(0.02, e), alpha: Math.min(1, e * 2) };
    if (style === "doors") {
      if (name === "title") return { dy: -(1 - e) * 24, alpha: e };
      const left = name === "row" || name === "chrome";
      return { dx: (left ? -1 : 1) * (1 - e) * WW() * 0.6 };
    }
    if (style === "tv") {
      if (name === "picture") {
        if (p < 0.35) return { sx: Math.max(0.02, p / 0.35), sy: 0.012, glow: true };
        const q = (p - 0.35) / 0.65;
        return { sy: Math.max(0.012, 1 - Math.pow(1 - q, 3)), glow: q < 0.3 };
      }
      return plain;
    }
    if (style === "zoom") {
      const [zx, zy] = ribbon_center();
      return { dx: (zx - cx) * (1 - e), dy: (zy - cy) * (1 - e), sx: Math.max(0.02, e), sy: Math.max(0.02, e), alpha: Math.min(1, e * 2) };
    }
    if (style === "mosaic") return { pixel: 1 + pyround((1 - e) * 14), alpha: Math.min(1, e * 1.8) };
    if (style === "flip") return name === "thumb" ? { sx: Math.max(0.02, e), alpha: Math.min(1, e * 3) } : plain;
    if (style === "fall") return name === "thumb" ? { dy: -(1 - bounce(p)) * (ry + rh + 8) } : plain;
    if (style === "explode") {
      if (name === "thumb") return { dx: (WW() / 2 - cx) * (1 - e), dy: (HH() / 2 - cy) * (1 - e), sx: 0.3 + 0.7 * e, sy: 0.3 + 0.7 * e, alpha: Math.min(1, e * 2) };
      return plain;
    }
    if (style === "pop") {
      if (name === "thumb") {
        const s = 1 + 2.7 * Math.pow(p - 1, 3) + 1.7 * Math.pow(p - 1, 2);
        return { sx: Math.max(0.02, s), sy: Math.max(0.02, s), alpha: Math.min(1, p * 3) };
      }
      return plain;
    }
    return {};
  }

  function place(ui, layer, move) {
    // pygame's get_bounding_rect: the pixels really drawn (only inside what
    // was drawn on, so it stays cheap).
    const drawn = layer.tracked();
    if (!drawn[2] || !drawn[3]) return;
    const rect = layer.get_bounding_rect(1, drawn);
    if (!rect[2] || !rect[3]) return;
    const m = move(rect);
    const w = Math.max(1, pyround(rect[2] * (m.sx == null ? 1 : m.sx)));
    const h = Math.max(1, pyround(rect[3] * (m.sy == null ? 1 : m.sy)));
    let piece = layer.subsurface(rect);
    if (w !== rect[2] || h !== rect[3]) piece = transform.smoothscale(piece, [w, h]);
    const block = m.pixel || 1;
    if (block > 1) piece = transform.scale(transform.scale(piece, [Math.max(1, (w / block) | 0), Math.max(1, (h / block) | 0)]), [w, h]);
    if (m.glow) {
      piece.ctx.save(); piece.ctx.globalCompositeOperation = "source-atop";
      piece.ctx.fillStyle = "rgba(90,90,90,0.35)"; piece.ctx.fillRect(0, 0, w, h); piece.ctx.restore();
    }
    const alpha = m.alpha == null ? 1 : m.alpha;
    if (alpha < 1) piece.set_alpha(pyround(255 * Math.max(0, alpha)));
    ui.blit(piece, [pyround(rect[0] + Math.floor(rect[2] / 2) - w / 2 + (m.dx || 0)), pyround(rect[1] + Math.floor(rect[3] / 2) - h / 2 + (m.dy || 0))]);
  }

  function scaled(img, k, center) {
    const w = Math.max(1, pyround(WW() * k)), h = Math.max(1, pyround(HH() * k));
    return [transform.smoothscale(img, [w, h]), [pyround(center[0] - w / 2), pyround(center[1] - h / 2)]];
  }

  function curtain_panels(back, k) {
    const w = pyround(WW() / 2 * k);
    if (w <= 2) return;
    for (const x of [0, WW() - w]) {
      back.fill(T.BG_DEEP, [x, 0, w, HH()]);
      for (let i = x + 6; i < x + w; i += 12) back.fill(T.SPACE, [i, 0, 2, HH()]);
    }
    D.line(back, T.PINK, [w - 1, 0], [w - 1, HH() - 1], 2);
    D.line(back, T.PINK, [WW() - w, 0], [WW() - w, HH() - 1], 2);
  }

  function curtain_open(back, fe) {
    const state = intro_now(fe);
    if (!state || state[0] !== "curtain" || state[2] < INTRO_EXIT) return;
    const q = (state[2] - INTRO_EXIT) / (INTRO - INTRO_EXIT);
    curtain_panels(back, Math.pow(1 - q, 2));
  }

  function leave(back, fe) {
    const state = intro_now(fe);
    const old = state ? fe.intro.old : null;
    if (!old || state[2] >= INTRO_EXIT) return;
    const [style, side, t] = state;
    const e = t / INTRO_EXIT, k = e * e;
    const withAlpha = (img, a) => { const c = img.copy(); c.set_alpha(pyround(255 * a)); return c; };
    if (style === "drum") { back.blit(withAlpha(old, 1 - e), [0, pyround(-k * HH() * 0.7)]); return; }
    if (style === "blinds") {
      for (let y = 0; y < HH(); y += 14) {
        const h = pyround(14 * (1 - k));
        if (h > 0) back.blit(old, [0, y + ((14 - h) >> 1)], [0, y + ((14 - h) >> 1), WW(), h]);
      }
      return;
    }
    if (style === "doors") {
      const cut = fe.mode === "list" && !T.VERTICAL ? list_geom()[1][0] - 7 : WW() >> 1;
      back.blit(old, [pyround(-k * cut), 0], [0, 0, cut, HH()]);
      back.blit(old, [cut + pyround(k * (WW() - cut)), 0], [cut, 0, WW() - cut, HH()]);
      return;
    }
    if (style === "zoom") {
      const [cx, cy] = ribbon_center();
      const [img, at] = scaled(old, Math.max(0.02, 1 - k), [WW() / 2 + (cx - WW() / 2) * k, HH() / 2 + (cy - HH() / 2) * k]);
      back.blit(img, at);
      return;
    }
    if (style === "mosaic") {
      const block = 1 + pyround(e * 14);
      const img = transform.scale(transform.scale(old, [(WW() / block) | 0, (HH() / block) | 0]), [WW(), HH()]);
      img.set_alpha(pyround(255 * Math.min(1, 2 * (1 - e))));
      back.blit(img, [0, 0]);
      return;
    }
    if (style === "curtain") { back.blit(old, [0, 0]); curtain_panels(back, 1 - Math.pow(1 - e, 2)); return; }
    if (style === "fall") { back.blit(old, [0, pyround(k * HH())]); return; }
    if (style === "explode") { const [img, at] = scaled(old, 1 + 0.6 * e, [WW() / 2, HH() / 2]); back.blit(withAlpha(img, 1 - e), at); return; }
    if (style === "pop") { const [img, at] = scaled(old, Math.max(0.02, 1 - k), [WW() / 2, HH() / 2]); back.blit(img, at); return; }
    if (style === "tv") {
      if (e < 0.6) {
        const h = Math.max(2, pyround(HH() * (1 - e / 0.6)));
        const img = transform.smoothscale(old, [WW(), h]);
        const v = pyround(140 * e);
        img.ctx.save(); img.ctx.globalCompositeOperation = "lighter";
        img.ctx.fillStyle = "rgb(" + v + "," + v + "," + v + ")"; img.ctx.fillRect(0, 0, WW(), h); img.ctx.restore();
        back.blit(img, [0, (HH() - h) >> 1]);
      } else {
        const w = Math.max(2, pyround(WW() * (1 - (e - 0.6) / 0.4)));
        back.fill([230, 230, 240], [(WW() - w) >> 1, (HH() >> 1) - 1, w, 2]);
      }
      return;
    }
    if (style === "flip") {
      const w = Math.max(1, pyround(WW() * (1 - k)));
      back.blit(transform.smoothscale(old, [w, HH()]), [(WW() - w) >> 1, 0]);
      return;
    }
    back.blit(withAlpha(old, 1 - e), [pyround(-side * k * WW() * 0.6), 0]);
  }

  // ── The title ──
  function title_text(text, room) {
    const title = text.toUpperCase();
    const scale = W.width(title) * 2 <= room ? 2 : 1;
    const img = W.big(title, scale, W.MARQUEE);
    const out = new Surface(img.w + scale, img.h + scale);
    out.blit(W.big(title, scale, [0x40, 0x20, 0x70]), [scale, scale]);
    out.blit(img, [0, 0]);
    return out;
  }

  // The system's written logo (fliperos-syslogo, /sys/logo) inside w x h.
  // The logos and ribbon icons fitted to a size (feview's _fitted, fit_keep: a
  // cache of their own, so the ribbon's zoom, dozens of sizes per system, does
  // not push the games' pictures out of fe.media). Full, it empties first.
  const FITTED = new Map(), FITTED_MAX = 400;
  function fit_keep(key, img) {
    if (FITTED.size >= FITTED_MAX) FITTED.clear();
    FITTED.set(key, img);
    return img;
  }

  function system_logo(fe, name, w, h, from) {
    const url = T.logo_url(name);
    const src = url && PG.image(url);
    if (!src) return null;
    const key = "syslogo|" + name + "|" + w + "|" + h + (from ? "|m" : "");
    if (FITTED.has(key)) return FITTED.get(key);
    // (from: a smaller copy to shrink from, for the sizes the ribbon only passes
    // through while it moves; still, every size comes from the logo itself)
    const s = from && from.w <= src.w && from.w >= w && from.h >= h ? from : src;
    const k = Math.min(w / src.w, h / src.h);
    return fit_keep(key, transform.smoothscale(s, [Math.max(1, pyround(src.w * k)), Math.max(1, pyround(src.h * k))]));
  }
  V.system_logo = system_logo;

  const TITLE_GAP = 5;

  function title_logo(fe, ui, name, mark, text) {
    const side = mark ? mark.w + TITLE_GAP : 0;
    let logo = system_logo(fe, name, Math.min(180, T.SAFE_W - 2 * 24) - side, 18);
    if (!logo) {
      if (!mark || !text) return;
      logo = title_text(text, 240 - side);
    }
    const gx = (WW() - logo.w - side) >> 1;
    ui.fill([0, 0, 0, 0], [0, 8, WW(), 22]);
    if (mark) ui.blit(mark, [gx, 9 + ((18 - mark.h) >> 1)]);
    ui.blit(logo, [gx + side, 9 + ((18 - logo.h) >> 1)]);
    const bar = gx - T.SAFE_X - 8;
    if (bar >= 8) {
      W.RAINBOW.forEach((color, i) => {
        D.rect(ui, color, [T.SAFE_X, 12 + i * 2, bar, 2]);
        D.rect(ui, color, [T.WIDTH - T.SAFE_X - bar, 12 + i * 2, bar, 2]);
      });
    }
  }

  function frame(fe, ui) {
    const cat = fe.category();
    W.frame(ui, {}, (cat && cat.name) || "FliperOS", []);
    // (fe.title_mark: the icon of a program made on top of the frontend, left of the logo)
    if (cat && cat.name) title_logo(fe, ui, cat.logo || cat.name, fe.title_mark ? fe.title_mark() : null, cat.name);
    // (with its menu open at the side, its own labels already say it)
    if (fe.filter_text && !filter_side(fe)) ticker(ui, tiny_img("FILTER: " + fe.filter_text, T.CYAN), SX(), 29, SW(), fe.abs_now || 0);
  }
  V.frame = frame;

  function empty(fe, ui) {
    frame(fe, ui);
    W.paragraph(ui, ["No games here.", ""].concat(fe.filter_text ? ["Filter: " + fe.filter_text, "The filter button changes it."]
      : ["Copy games to the folders in ~/roms (the network share \\\\fliperos\\roms)."]), 80);
  }

  // feview.dialog_space: on a wide screen (T.set_screen) a dialog (the guide,
  // the game menu, the pages over the list) draws in the 320 band in the
  // middle, with WW and SW of that band while it draws; only the background
  // spreads. draw(surface, dx) -> [its answer, dx].
  const DIALOG_W = 320, DIALOG_WIDE = [];
  function dialog_space(top, draw) {
    if (WW() <= DIALOG_W || T.VERTICAL) return [draw(top, 0), 0];
    const dx = (WW() - DIALOG_W) >> 1;
    const saved = [T.WIDTH, T.SAFE_W];
    const dlg = new Surface(DIALOG_W, HH());
    DIALOG_WIDE.push({ saved, parent: top });
    T.WIDTH = DIALOG_W; T.SAFE_W = DIALOG_W - 2 * T.SAFE_X;
    let r;
    try {
      r = draw(dlg, dx);
    } finally {
      DIALOG_WIDE.pop();
      T.WIDTH = saved[0]; T.SAFE_W = saved[1];
    }
    top.blit(dlg, [dx, 0]);
    return [r, dx];
  }
  V.dialog_space = dialog_space;

  // feview.page_room: the room for the name in a page's header (240 on 320).
  const page_room = () => (DIALOG_WIDE.length ? DIALOG_WIDE[DIALOG_WIDE.length - 1].saved[0] : WW()) - 80;
  // feview.page_frame: a page's header always across the whole screen, also
  // from inside dialog_space.
  function page_frame(ui, title) {
    const d = DIALOG_WIDE[DIALOG_WIDE.length - 1];
    if (!d) { W.frame(ui, {}, title, []); return; }
    const narrow = [T.WIDTH, T.SAFE_W];
    T.WIDTH = d.saved[0]; T.SAFE_W = d.saved[1];
    try {
      W.frame(d.parent, {}, title, []);
    } finally {
      T.WIDTH = narrow[0]; T.SAFE_W = narrow[1];
    }
  }

  // ── List view ──
  function list_geom() {
    if (T.VERTICAL) return [[SX(), SW() - 8, 164, 10], [SX() + SW() - 87, 34, 87, 116]];
    // The picture stays 4:3 at any width (T.set_screen): on a wide screen the
    // rest goes to the games' names (174 on 320); taller, more rows (15 on 270).
    const px = SX() + SW() - LIST_PW;
    return [[SX(), px - 14 - SX(), 36, 13 + Math.floor((HH() - 240) / 14)], [px, 36, LIST_PW, LIST_SH]];
  }
  V.list_geom = list_geom;

  const isGroupHead = extra => Array.isArray(extra) && extra[0] === "group";
  const isGroupItem = extra => Array.isArray(extra) && extra[0] === "in";
  // The folder ("dir:FOLDER", the header's key) of a row inside an open folder
  // (Group by folder): the game, the clone or the MAIN SET of a parent with a
  // Folder; otherwise null (fliperos-frontend in_folder).
  function in_folder(fe, row) {
    const [game, level, extra] = row;
    if (!game || !(fe.group_folders && fe.mode === "list")) return null;
    let owner;
    if (level) owner = extra === "main" ? game : extra;
    else if (Array.isArray(extra) && !isGroupHead(extra) && !isGroupItem(extra) && extra[0] !== "party") owner = game;
    else return null;
    return owner && owner.Folder ? "dir:" + owner.Folder : null;
  }
  V.in_folder = in_folder;

  function draw_list(fe, ui, now) {
    part(fe, ui, "title", 0, s => frame(fe, s));
    let [[lx, lw, y0, rows], [px, py, pw, sh]] = list_geom();
    let side = filter_side(fe);
    const swap = side_swap(fe, now);
    if (swap !== null) side = swap >= 0.5;          // (the list narrows halfway through the swap)
    if (side && !T.VERTICAL) lw -= FILTER_PW - LIST_PW;
    // The games other cabinets play (at the top) and the rest: a gap of sep
    // pixels with the line in the middle; one row less in the list to fit.
    const sep = fe.rows.length && fe.rows[0][2] === "elsewhere" ? 8 : 0;
    if (sep) rows -= 1;
    // Lying down, the chosen row grows LIST_SUB pixels (the rating, the year
    // and the maker under the name): one row less to fit. Upright they go at
    // the top of the left column (list_info_vertical).
    const grown = T.VERTICAL ? 0 : LIST_SUB;
    if (grown) rows -= 1;
    if (fe.cursor < fe.top) fe.top = fe.cursor;
    if (fe.cursor >= fe.top + rows) fe.top = fe.cursor - rows + 1;
    fe.top = Math.max(0, Math.min(fe.top, Math.max(0, fe.rows.length - rows)));
    const shown = sep && elsewhere(fe.rows[fe.top][2]);
    const grow = list_sub(fe, fe.cursor) ? LIST_SUB : 0;
    for (let i = fe.top; i < Math.min(fe.rows.length, fe.top + rows); i++) {
      const y = y0 + (i - fe.top) * 14 + (shown && !elsewhere(fe.rows[i][2]) ? sep : 0) + (i > fe.cursor ? grow : 0);
      part(fe, ui, "row", i - fe.top, s => list_row(fe, s, i, lx, lw, y, sep, now));
      V.HITS.push([[lx, y, lw, 14 + (i === fe.cursor ? grow : 0)], ["goto", i]]);
    }
    part(fe, ui, "chrome", 0, s => {
      if (fe.rows.length > rows) W.scrollbar(s, lx + lw + 4, y0, rows * 14 - 2 + sep + grown, fe.top, rows, fe.rows.length);
      const count = Math.min(fe.cursor + 1, fe.rows.length) + "/" + fe.rows.length;
      if (side && !fe.rows.length) W.text(s, "NO GAMES", T.COMMENT, lx + ((lw - W.width("NO GAMES")) >> 1), y0 + rows * 7);
      else if (T.VERTICAL) tiny.text(s, count, T.LINE, lx + lw - tiny.width(count), y0 + rows * 14 + 2 + sep + grown);
      else W.text(s, count, T.LINE, lx + lw, y0 + rows * 14 + 1 + sep + grown, true);
    });
    const panel = T.VERTICAL ? [SX(), 34, SW() - 2, 122] : [SX() + SW() - FILTER_PW, 34, FILTER_PW - 2, HH() - 44];
    if (swap !== null) {
      // Buttons 5 and 2: the filter comes in from the right pushing the card
      // out (and the other way when it closes), each on its own layer.
      const far = WW() - panel[0] + 4, off = Math.floor(ease_out(swap) * far + 0.5);
      let layer = new Surface(ui.w, ui.h);
      layer.clip = ui.clip ? ui.clip.slice() : null;
      draw_list_card(fe, layer, now, px, py, pw, sh);
      ui.blit(layer, [off, 0]);
      layer = new Surface(ui.w, ui.h);
      layer.clip = ui.clip ? ui.clip.slice() : null;
      const keep = fe.ov;
      fe.ov = fe.side_swap[2] || keep;      // (closing: the filter as it was)
      draw_filter_side(fe, layer, panel, now);
      fe.ov = keep;
      ui.blit(layer, [far - off, 0]);
      return;
    }
    if (side) { draw_filter_side(fe, ui, panel, now); return; }
    draw_list_card(fe, ui, now, px, py, pw, sh);
  }

  const SWAP_T = 0.3;     // the card and the filter swapping places in list mode

  // Where the swap of the card for the filter is: from 0 (the card) to 1 (the
  // filter), or null when still. fe.side_swap = [start, opening, the filter's
  // screen when closing].
  function side_swap(fe, now) {
    const swap = fe.side_swap;
    if (!swap || fe.shot || fe.mode !== "list" || (fe.overlay !== null && fe.overlay !== undefined && fe.overlay !== "filter")) return null;
    const p = (fe.abs_now - swap[0]) / SWAP_T;     // (the real clock, as the start's)
    if (!(p >= 0 && p < 1) || (!swap[1] && !swap[2])) return null;
    return swap[1] ? p : 1 - p;
  }
  V.side_swap = side_swap;

  function draw_list_card(fe, ui, now, px, py, pw, sh) {
    const game = fe.game();
    let y0 = py;
    part(fe, ui, "picture", 0, s => {
      W.block(s, [px, y0, pw, sh], T.BG_DEEP, T.PURPLE);
      if (!game) {
        D.rect(s, T.PINK, [px, y0, pw, sh], 2);
        const head = fe.rows.length ? fe.rows[fe.cursor][2] : null;
        if (isGroupHead(head)) {
          const opened = fe.groups_open.has(head[1]);
          tiny.centered(s, head[2] + " GAMES", T.FG, px + (pw >> 1), y0 + (sh >> 1) - 8);
          tiny.centered(s, opened ? "1: CLOSE" : "1: OPEN", T.COMMENT, px + (pw >> 1), y0 + (sh >> 1) + 4);
        }
        return;
      }
      const shot = picture(fe, game, pw - 4, sh - 4);
      const busy = fe.scraping === game.id;
      if (shot) {
        blit_center(s, shot, px + 2, y0 + 2, pw - 4, sh - 4);
        if (busy) looking(s, px + 4, y0 + sh - 14, pw - 8);
      } else if (busy) {
        W.glow(s, [px + 2, y0 + 2, pw - 4, sh - 4], { now });
        tiny.centered(s, "LOOKING FOR ART...", T.CYAN, px + (pw >> 1), y0 + (sh >> 1) - 2);
      }
      D.rect(s, T.PINK, [px, y0, pw, sh], 2);
    });
    if (!game) return;
    const logo = image(fe, V.media(fe, game, "logo"), Math.min(pw - 8, 200), 28, "fit");
    if (logo) part(fe, ui, "logo", 0, s => blit_center(s, logo, px, y0 + sh - 14, pw, 28));
    if (T.VERTICAL) { part(fe, ui, "text", 0, s => list_info_vertical(fe, s, game, [SX(), y0, px - SX() - 6, sh], now)); return; }
    let y = y0 + sh + 6;
    part(fe, ui, "text", 0, s => {
      if (logo) y = y0 + sh + 18;
      else {
        ticker(s, text_img(short_title(game).toUpperCase(), T.YELLOW), px, y, pw, now);
        y += 12;
      }
      // (the year and the maker are in the list, under the name: list_row)
    });
    part(fe, ui, "icons", 0, s => {
      const strip = icon_strip(fe, s, game, px, y, SX() + SW());
      y += strip ? strip + 4 : 0;
      // A program made on top of the frontend puts what it knows of the game
      // here (fe.list_panel, in place of the link's): it gives the height used.
      if (fe.list_panel) y += fe.list_panel(s, game, px, y, now);
      else y += link_info(fe, s, game, px, y);
      y += play_chips(s, game, px, y, fe.cheevos(game), chip_clock(fe));
    });
    part(fe, ui, "text", 1, s => {
      if (fe.commercial) coin_box(fe, s, px, Math.min(y + 2, HH() - COIN_H - 6), now);
      else draw_synopsis(fe, s, game, [px, y, pw, HH() - 6 - y], now);
    });
  }

  function list_info_vertical(fe, ui, game, box, now) {
    let [x, y, w, h] = box;
    const bottom = y + h;
    // At the top: the rating (still), the year and the maker (what does not
    // fit runs); without the three the line stays empty and the icons go up.
    if (rated_facts(ui, game, x, y + 1, w, now, T.YELLOW)) y += 14;
    const cell = (w - 6) >> 1;
    const rows = icon_rows(fe, game, 12);
    rows.forEach(([img, text], i) => {
      const cx = x + (i % 2) * (cell + 6);
      if (img) ui.blit(img, [cx, y + 14 * ((i / 2) | 0)]);
      const off = img ? img.w + 3 : 0;
      tiny.text(ui, tiny.fit(text.toUpperCase(), cell - off), T.FG, cx + off, y + 14 * ((i / 2) | 0) + 3);
    });
    y += 14 * ((rows.length + 1) >> 1);
    y += play_chips(ui, game, x, y + 2, fe.cheevos(game), chip_clock(fe));
    if (fe.commercial) coin_box(fe, ui, x + ((w - COIN_W) >> 1), y + Math.max(0, (bottom - y - COIN_H) >> 1), now);
    else { y += 6; draw_synopsis(fe, ui, game, [x, y, w, bottom - y], now); }
  }

  const short_title = g => {
    const title = g.Title || g.Name;
    return title.split(" (")[0].split(" / ")[0].trim() || title;
  };
  V.short_title = short_title;

  function variant(clone, parent) {
    const title = clone.Title || clone.Name;
    const short = title.split(" (")[0];
    if (short !== (parent.Title || "").split(" (")[0]) return title;
    const own = [...title.matchAll(/\(([^()]*)\)/g)].map(m => m[1]);
    const theirs = new Set([...(parent.Title || "").matchAll(/\(([^()]*)\)/g)].map(m => m[1]));
    const parts = own.filter(p => !theirs.has(p));
    return parts.length ? parts.join(", ") : clone.Name;
  }
  V.variant = variant;

  const elsewhere = extra => extra === "elsewhere" || (Array.isArray(extra) && extra[0] === "party");
  V.elsewhere = elsewhere;

  const LIST_SUB = 8;     // how much the list's chosen row grows (list_sub)

  // Row i of the list has the rating, the year and the maker under the name
  // (when chosen, lying down): a game (not a header, nor another cabinet's
  // party) with any of the three.
  function list_sub(fe, i) {
    if (T.VERTICAL || i < 0 || i >= fe.rows.length) return false;
    const [game, , extra] = fe.rows[i];
    if (!game || elsewhere(extra)) return false;
    return rate_of(game) != null || !!facts_line(game);
  }

  function list_row(fe, ui, i, lx, lw, y, sep, now) {
    const [game, level, extra] = fe.rows[i];
    const on = i === fe.cursor;
    if (!game) { group_header(fe, ui, [lx, y, lw, 12], extra, on, now); return; }
    // Under the chosen row, which grew: the rails start higher, without a gap.
    const up = i - 1 === fe.cursor && list_sub(fe, i - 1) ? LIST_SUB : 0;
    const folder = in_folder(fe, fe.rows[i]);
    if (folder) {
      // Inside an open folder (Group by folder): the whole row indented, with
      // the folder's rail going down from the header's [+].
      const next = i + 1 < fe.rows.length ? fe.rows[i + 1] : null;
      const last = !next || in_folder(fe, next) !== folder;
      D.line(ui, T.LINE, [lx + 4, y - 1 - up], [lx + 4, y + (last ? 6 : 13)]);
      lx += 10; lw -= 10;
    }
    const clones = Array.isArray(extra) && !isGroupItem(extra) && !isGroupHead(extra) && extra[0] !== "party" ? extra : null;
    // "elsewhere" (a game another cabinet plays now, at the top of the list)
    // and ["party", id] (one of its parties, with its [+] open).
    const parties = elsewhere(extra) ? link_parties(fe, game) : [];
    const party = parties.find(p => extra === "elsewhere" || p.id === extra[1]) || null;
    const inParty = party != null && extra !== "elsewhere";
    let tail = null, room = null;
    let x, label, color;
    if (party && i + 1 < fe.rows.length && !elsewhere(fe.rows[i + 1][2])) {
      D.line(ui, T.LINE, [lx, y + 13 + (sep >> 1)], [lx + lw - 2, y + 13 + (sep >> 1)]);
    }
    if (party && extra === "elsewhere" && parties.length > 1) {
      globe_icon(ui, lx + 5, y + 6, 5, true);
      expand_mark(ui, lx + 15, y + 1, fe.parties_open && fe.parties_open.has(game.id), T.GREEN);
      x = lx + 29;
      label = short_title(game); color = T.YELLOW;
      const count = String(parties.length);
      tail = () => W.text(ui, count, T.GREEN, lx + lw - 14, y + 2, true);
      room = lx + lw - x - 12 - W.width(count) - 6;
    } else if (party) {
      const total = party.max || 1, sw = total * 6 - 1;
      tail = () => cabinet_row(ui, lx + lw - 14 - sw, y + 2, party.used, total, null, 5, 8, 1);
      if (inParty) {
        x = lx + 34;
        const nx = fe.rows[i + 1];
        const last = !nx || !(Array.isArray(nx[2]) && nx[2][0] === "party");
        D.line(ui, T.LINE, [lx + 20, y - 3], [lx + 20, y + (last ? 5 : 14)]);
        D.line(ui, T.LINE, [lx + 20, y + 5], [lx + 29, y + 5]);
        label = party.host || "A CABINET"; color = T.GREEN;
      } else {
        globe_icon(ui, lx + 5, y + 6, 5, true);
        x = lx + 14;
        label = short_title(game); color = T.YELLOW;
      }
      room = lx + lw - x - 12 - sw - 6;
    }
    if (party) {
      if (on) {
        tile_frame(ui, [x - 4, y, lx + lw - x + 4, 12], true, now);
        D.rect(ui, T.PINK, [x - 4, y, lx + lw - x + 4, 12], 1);
        if (color !== T.GREEN) color = T.FG;
      }
      if (on) ticker(ui, text_img(label.toUpperCase(), color), x, y + 2, room, now);
      else W.text(ui, fit(label, room), color, x, y + 2);
      tail();
      return;
    }
    if (level === 0) {
      x = clones && clones.length ? lx + 14 : lx;
      if (isGroupItem(extra)) {
        x = lx + 12;
        D.line(ui, T.LINE, [lx + 4, y - 1 - up], [lx + 4, y + 13]);
      }
      if (clones && clones.length) expand_mark(ui, lx, y + 1, fe.opened.has(game.Name));
      const lmark = link_mark(fe, game);
      if (lmark != null) {
        if (link_kind(fe, game) === "net") pads_icon(ui, x + 5, y + 6, lmark, true);
        else globe_icon(ui, x + 5, y + 6, 5, lmark);
        x += 14;
      }
      label = short_title(game);
      color = fe.opened.has(game.Name) || isGroupItem(extra) ? T.FG : T.COMMENT;
    } else {
      x = lx + 26;
      const last = i + 1 >= fe.rows.length || fe.rows[i + 1][1] === 0;
      D.line(ui, T.LINE, [lx + 5, y - 3 - up], [lx + 5, y + (last ? 5 : 14)]);
      D.line(ui, T.LINE, [lx + 5, y + 5], [lx + 20, y + 5]);
      label = extra === "main" ? "MAIN SET" : variant(game, extra);
      color = T.CYAN;
    }
    // A program made on top of the frontend may put something at the row's
    // right end (before the star): fe.row_side(game, level, extra) gives
    // [width, draw(ui, right, y, on), the name's colour or null], or null.
    const side = fe.row_side ? fe.row_side(game, level, extra) : null;
    if (side && side[2] != null) color = side[2];
    const sub = on && list_sub(fe, i);
    if (on) {
      const h = 12 + (sub ? LIST_SUB : 0);
      tile_frame(ui, [x - 4, y, lx + lw - x + 4, h], true, now);
      D.rect(ui, T.PINK, [x - 4, y, lx + lw - x + 4, h], 1);
      color = T.FG;
    }
    // Under the name: the rating (still) and, in the small font, the year
    // and the maker (what does not fit runs).
    if (sub) rated_facts(ui, game, x, y + 12, lx + lw - x - 4, now, T.CYAN, true);
    if (side) side[1](ui, lx + lw - 12, y, on);
    if (game.Favourite === "1" && level === 0 && !inParty) star(ui, lx + lw - 6, y + 6, T.YELLOW, 4);
    if (room == null) room = lx + lw - x - 12;
    if (side && side[0]) room -= side[0] + 4;
    // The chosen one whole: what does not fit runs; a party's cabinet name always runs.
    if (on) ticker(ui, text_img(label.toUpperCase(), color), x, y + 2, room, now, inParty);
    else W.text(ui, fit(label, room), color, x, y + 2);
  }

  const GROUP_NAMES = { recent: "RECENT", fav: "FAVOURITES" };

  function group_header(fe, ui, rect, head, on, now) {
    const [lx, y, lw] = rect;
    const key = head[1], count = head[2];
    const opened = fe.groups_open.has(key);
    const x = lx + 14;
    let color = opened ? T.FG : T.COMMENT;
    if (on) {
      tile_frame(ui, [x - 4, y, lx + lw - x + 4, 12], true, now);
      D.rect(ui, T.PINK, [x - 4, y, lx + lw - x + 4, 12], 1);
      color = T.FG;
    }
    if (key === "fav") star(ui, lx + 5, y + 6, opened ? T.PINK : T.COMMENT, 4);
    else expand_mark(ui, lx, y + 1, opened);
    let name = GROUP_NAMES[key] || (fe.GROUP_NAMES || {})[key];
    if (!name) name = String(key).startsWith("dir:") ? String(key).slice(4).toUpperCase() : String(key).toUpperCase();
    const room = lx + lw - x - 12 - W.width(String(count));
    if (on && W.width(name) > room) ticker(ui, text_img(name, color), x, y + 2, room, now);
    else W.text(ui, fit(name, room), color, x, y + 2);
    W.text(ui, String(count), color, lx + lw - 6, y + 2, true);
  }

  // ── Position animations (ease) ──
  function ease(fe, name, target, now, speed, reach) {
    speed = speed || 16.0; reach = reach || 6;
    let [v, last] = fe.anim[name] || [target, now];
    if (fe.shot) v = target;
    if (Math.abs(target - v) > reach) v = target > v ? target - reach : target + reach;
    v += (target - v) * Math.min(1, Math.max(0, now - last) * speed);
    if (Math.abs(target - v) < 0.01) v = target;
    fe.anim[name] = [v, now];
    return v;
  }
  V.ease = ease;

  const is_clone = (fe, game) => !!(game.CloneOf || (fe.rows.length && fe.rows[fe.cursor][1]));

  // ── Full screen ──
  const WHEEL_SRC = [192, 96], WHEEL_IDLE = 2.0, WHEEL_HIDE = 0.4, WHEEL_SHOW = 0.32, LOGO_OUT = 0.10;
  // The logos going away as a TV turning off (wheel_tv): the middle one after
  // the ends, flat into a line up to WHEEL_TV_LINE, lighter from WHEEL_TV_LIGHT.
  const WHEEL_TV_LAG = 0.6, WHEEL_TV_LINE = 0.6, WHEEL_TV_LIGHT = 0.35, WHEEL_TV_COLOR = [235, 240, 255];
  const sign = x => (x > 0) - (x < 0);

  function full_shade(fe) {
    const key = "full_shade|" + WW() + "|" + HH();
    if (!fe.media.has(key)) {
      const shade = new Surface(WW(), HH());
      for (let y = 0; y < HH(); y++) {
        const a = y < 40 ? Math.trunc(120 * (1 - y / 40)) : (y > HH() - 115 ? Math.trunc(165 * Math.min(1, (y - (HH() - 115)) / 60)) : 0);
        if (a > 0) shade.fill(T.SPACE.concat([a]), [0, y, WW(), 1]);
      }
      remember(fe, key, shade);
    }
    return fe.media.get(key);
  }

  function full_picture(fe, i) {
    const g = fe.rows[i][0];
    if (i === fe.cursor) {
      const v = fe.videoFrame && fe.videoFrame(g, WW(), HH());
      if (v) return v;
    }
    return image(fe, V.media(fe, g, "snap") || V.media(fe, g, "box"), WW(), HH(), "cover")
      || (fe.artPending(g) ? null : staticNoise(fe, WW(), HH(), i));
  }

  function full_background(fe, back) {
    const pos = ease(fe, "full_bg", fe.cursor, fe.abs_now);
    const base = Math.floor(pos), frac = pos - base;
    const shown = frac < 0.002 ? [base] : [base, base + 1];
    for (const i of shown) {
      if (i >= 0 && i < fe.rows.length) {
        const pic = full_picture(fe, i);
        if (pic) back.blit(pic, [0, pyround((i - pos) * HH())]);
      }
    }
    back.blit(full_shade(fe), [0, 0]);
  }

  function wheel_shape(geo, d) {
    const a = Math.abs(d), sg = sign(d);
    return { x: geo.arc * d * d, y: geo.cy + geo.step * d, sc: a ? 1.06 - geo.sc * a : 1.06,
      pitch: sg * Math.min(68.0, geo.pitch * a), dark: 1 - 0.30 * Math.min(1, a / geo.half) };
  }

  const wheelGeoms = new Map();
  function wheel_geom() {
    const key = [SX(), SW(), WW(), HH(), T.VERTICAL].join("|");
    let geo = wheelGeoms.get(key);
    if (!geo) {
      const n = T.VERTICAL ? 7 : 5;
      const bw = T.VERTICAL ? Math.min(88, Math.trunc(SW() * 0.38)) : Math.min(108, Math.trunc(SW() * 0.375));
      geo = { n, half: n >> 1, bw, bh: pyround(bw * 0.43), cy: HH() >> 1, arc: (n === 7 ? 3.4 : 4.0) * bw / 86.0,
        sc: n === 7 ? 0.12 : 0.16, pitch: n === 7 ? 24.0 : 34.0, step: n === 7 ? 32 * HH() / 240.0 : HH() * 0.192 };
      const outer = Math.max(...[-geo.half, geo.half].map(d => wheel_shape(geo, d).x + bw * wheel_shape(geo, d).sc / 2));
      geo.xc = SX() + SW() - outer;
      geo.left = pyround(geo.xc) - (bw >> 1) - 6;
      wheelGeoms.set(key, geo);
    }
    return geo;
  }

  function wheel_shade(fe, geo) {
    const key = "wshade|" + geo.left + "|" + WW() + "|" + HH();
    if (!fe.media.has(key)) {
      const band = new Surface(WW(), HH());
      for (let x = 0; x < WW(); x++) {
        const a = pyround(155 * clamp01((x - (geo.left - 20)) / 70));
        if (a) band.fill(T.SPACE.concat([a]), [x, 0, 1, HH()]);
      }
      remember(fe, key, band);
    }
    return fe.media.get(key);
  }

  // The card of a game without a logo: the title in a smooth font over colours picked by the name.
  function crc32(s) {
    let c, crc = 0xFFFFFFFF;
    const bytes = new TextEncoder().encode(s);
    for (const b of bytes) {
      c = (crc ^ b) & 0xFF;
      for (let k = 0; k < 8; k++) c = c & 1 ? (c >>> 1) ^ 0xEDB88320 : c >>> 1;
      crc = (crc >>> 8) ^ c;
    }
    return (crc ^ 0xFFFFFFFF) >>> 0;
  }
  function hsv(h, s, v) {
    h = ((h % 1) + 1) % 1;
    const i = Math.floor(h * 6), f = h * 6 - i, p = v * (1 - s), q = v * (1 - s * f), t = v * (1 - s * (1 - f));
    const [r, g, b] = [[v, t, p], [q, v, p], [p, v, t], [p, q, v], [t, p, v], [v, p, q]][i % 6];
    return [r, g, b].map(x => pyround(x * 255));
  }
  function card_colors(key) {
    const digest = crc32(key);
    // (Python's random.Random(digest), as the classic one: the same name, the same colours)
    const uni = T.PyRandom(digest).uniform;
    const hue = (digest % 360) / 360, s = uni(0.62, 0.92), v = uni(0.62, 0.90);
    return [hsv(hue, s, v), hsv(hue + uni(0.05, 0.14), s, v * 0.50), hsv(hue + 0.5, uni(0.30, 0.55), 1.0)];
  }
  function text_card(title, key) {
    const cw = 128, ch = 96;
    const [top, bottom, accent] = card_colors(key);
    // (the gradient row by row and the rounded corners by a mask, as the classic one: pixel for pixel)
    const card = new Surface(cw, ch);
    for (let y = 0; y < ch; y++) {
      const k = y / (ch - 1);
      card.fill(top.map((a, i) => pyround(a + (bottom[i] - a) * k)), [0, y, cw, 1]);
    }
    const mask = new Surface(cw, ch);
    prect(mask, [255, 255, 255, 255], [0, 0, cw, ch], 10);
    card.blit(mask, [0, 0], null, PG.BLEND_RGBA_MULT);
    const ctx = card.ctx;
    ctx.strokeStyle = PG.css(accent); ctx.lineWidth = 3;
    ctx.beginPath(); if (ctx.roundRect) ctx.roundRect(3.5, 3.5, cw - 7, ch - 7, 8); else ctx.rect(3.5, 3.5, cw - 7, ch - 7); ctx.stroke();
    const innerW = cw - 18, innerH = ch - 16;
    let lines = [title], size = 8;
    for (size = 24; size >= 8; size--) {
      ctx.font = "bold " + size + "px FliperOSCard, sans-serif";
      lines = []; let line = "";
      for (const word of title.split(/\s+/)) {
        const trial = (line + " " + word).trim();
        if (ctx.measureText(trial).width <= innerW || !line) line = trial; else { lines.push(line); line = word; }
      }
      lines.push(line);
      if (lines.every(t => ctx.measureText(t).width <= innerW) && pyround(size * 1.17) * lines.length <= innerH) break;
    }
    const step = pyround(size * 1.17);
    let y = (ch - step * lines.length) >> 1;
    ctx.fillStyle = "#fff"; ctx.textBaseline = "top"; ctx.textAlign = "center";
    for (const l of lines) { ctx.fillText(l, cw / 2, y + 1); y += step; }
    return card;
  }

  function wheel_source(fe, game) {
    const url = V.media(fe, game, "logo");
    const img = url ? image(fe, url, WHEEL_SRC[0], WHEEL_SRC[1], "fit") : null;
    if (img) return [img, false];
    if (url && fe.artPending(game, "logo")) return [null, false];
    const key = "card|" + game.id;
    if (!fe.media.has(key)) {
      // The classic one's card, made by FliperOS (/sys/card: its TTF font, pixel
      // for pixel); drawn here only where that is not there (a page out of FliperOS).
      const title = short_title(game);
      const card = "/sys/card?title=" + encodeURIComponent(title) + "&key=" + encodeURIComponent(game.Name);
      const made = PG.image(card);
      if (made) remember(fe, key, made);
      else if (!PG.image.failed(card)) return [null, false];
      else remember(fe, key, text_card(title, game.Name));
    }
    return [fe.media.get(key), true];
  }

  function wheel_warp(img, w, h, tilt) {
    const base = transform.smoothscale(img, [w, h]);
    if (Math.abs(tilt) < 1) return base;
    const k = 0.30 * Math.sin(Math.min(Math.abs(tilt), 60) * (Math.PI / 180));
    const out = new Surface(w, h);
    // (each band through pygame's smoothscale, as the classic one: the canvas's own smoothing is not it)
    for (let y = 0; y < h; y += 2) {
      const t = (y + 1) / Math.max(1, h - 1);
      const wc = Math.max(2, pyround(w * (1 - k * (tilt > 0 ? t : 1 - t))));
      const band = base.subsurface([0, y, w, Math.min(2, h - y)]);
      out.blit(transform.smoothscale(band, [wc, band.h]), [(w - wc) >> 1, y]);
    }
    return out;
  }

  function wheel_fade(surf, outerTop, strength) {
    if (strength <= 0.01) return;
    // (row by row, pygame's BLEND_RGBA_MULT: the canvas's destination-in premultiplies)
    const h = surf.h;
    for (let i = 0; i < h; i++) {
      let u = i / Math.max(1, h - 1);
      u = outerTop ? u : 1 - u;
      surf.fill([255, 255, 255, pyround(255 * (1 - strength * Math.pow(1 - u, 1.3)))], [0, i, surf.w, 1], PG.BLEND_RGBA_MULT);
    }
  }

  function wheel_alpha(a, n) {
    if (n >= 7) {
      if (a <= 1) return 1 - 0.06 * a;
      if (a <= 2) return 0.94 - 0.20 * (a - 1);
      if (a <= 3) return 0.74 - 0.40 * (a - 2);
      return Math.max(0, 0.34 * (1 - (a - 3) / 0.5));
    }
    if (a <= 1) return 1 - 0.08 * a;
    if (a <= 2) return 0.92 - 0.40 * (a - 1);
    return Math.max(0, 0.52 * (1 - (a - 2) / 0.5));
  }

  function stack_badge(ui, clones, right, bottom) {
    if (!Array.isArray(clones) || !clones.length || clones[0] === "in" || clones[0] === "group") return;
    const label = String(clones.length + 1);
    const w = tiny.width(label) + 14, x = right - w, y = bottom - 10;
    ui.fill(T.BG_DEEP, [x, y, w, 10]);
    D.rect(ui, T.PINK, [x, y, w, 10], 1);
    D.rect(ui, T.CYAN, [x + 4, y + 3, 4, 4], 1);
    D.rect(ui, T.CYAN, [x + 2, y + 2, 4, 4], 1);
    tiny.text(ui, label, T.FG, x + 11, y + 2);
  }

  // How far the TV turning off of the logo a games from the chosen one went
  // (0 to 1) with the wheel hide hidden (0 to 1, not smoothed): the ends
  // first, the middle one last; coming back, the same way backwards.
  function wheel_tv(a, half, hide) {
    const k = clamp01(1 - a / half);
    return clamp01(hide * (1 + WHEEL_TV_LAG) - k * WHEEL_TV_LAG);
  }

  function wheel_item(fe, ui, i, d, geo, hide) {
    const game = fe.rows[i][0];
    const [src, isCard] = wheel_source(fe, game);
    if (!src) return;
    const a = Math.abs(d);
    const p = wheel_shape(geo, d);
    const x = geo.xc + p.x;
    const boxH = geo.bh * (isCard ? 1.4 : 1.0), boxW = isCard ? boxH * 4 / 3 : geo.bw;
    const k = Math.min(boxW * p.sc / src.w, boxH * p.sc / src.h);
    const w = Math.max(6, pyround(src.w * k));
    const tall = pitch => Math.max(6, pyround(src.h * k * Math.max(0.18, Math.cos(Math.min(Math.abs(pitch), 85) * (Math.PI / 180) * 0.7))));
    if (i === fe.cursor && a < 0.5) fe.sel_rect = [pyround(x - w / 2), pyround(p.y - tall(p.pitch) / 2), w, tall(p.pitch)];
    const alpha = wheel_alpha(a, geo.n);
    const tv = wheel_tv(a, geo.half, hide);
    if (alpha <= 0.01 || tv >= 1) return;
    const pitch = p.pitch;
    const h = tall(pitch);
    const strength = pyround(clamp01((a - (geo.half - 0.8)) / 1.0) * 0.8 * 8) / 8;
    const key = ["pic", game.id, w, h, pyround(pitch), strength, d < 0, pyround(p.dark * 20), isCard].join("|");
    let pic = fe.media.get(key);
    if (!pic) {
      pic = wheel_warp(src, w, h, pitch);
      wheel_fade(pic, d < 0, strength);
      if (p.dark < 0.995) {
        const s = pyround(255 * p.dark);
        pic.fill([s, s, s, 255], null, PG.BLEND_RGBA_MULT);
      }
      remember(fe, key, pic);
    }
    const left = pyround(x - w / 2), top = pyround(p.y - h / 2);
    if (tv <= 0) {
      pic.set_alpha(pyround(255 * clamp01(alpha)));
      ui.blit(pic, [left, top]);
      if (a < 1.5 && hide < 0.05) stack_badge(ui, fe.rows[i][2], left + w, top + h);
      return;
    }
    const cy = top + (h >> 1);
    if (tv < WHEEL_TV_LINE) {
      // Going flat (whole lines, not smoothed), and lighter at the end.
      const flat = Math.max(1, pyround(h * (1 - tv / WHEEL_TV_LINE)));
      const img = transform.scale(pic, [w, flat]);
      if (tv > WHEEL_TV_LIGHT) img.fill([90, 90, 90, 0], null, PG.BLEND_RGBA_ADD);
      img.set_alpha(pyround(255 * clamp01(alpha)));
      ui.blit(img, [left, cy - (flat >> 1)]);
    } else {
      // The light line shrinking into a dot.
      const lw = Math.max(1, pyround(w * (1 - (tv - WHEEL_TV_LINE) / (1 - WHEEL_TV_LINE))));
      ui.fill(WHEEL_TV_COLOR, [left + (w >> 1) - (lw >> 1), cy, lw, 1]);
    }
  }

  function full_logo(fe, ui, game, right, hide, now) {
    let st = fe.logo_state;
    if (!st) st = fe.logo_state = { game: null, alpha: 0, t: now, hide: 0 };
    const dt = now == null || st.t == null ? 0 : Math.max(0, Math.min(0.1, now - st.t));
    st.t = now;
    const shown = st.game;
    if (shown && shown.id !== game.id) {
      st.alpha = Math.max(0, st.alpha - (dt ? dt / LOGO_OUT : 1));
      if (st.alpha <= 0) st.game = null;
    } else {
      const want = clamp01((hide - 0.4) / 0.6);
      // (only as the wheel goes away: coming back, the new game's blinked here)
      if (!st.game && want > 0 && hide >= st.hide && !is_clone(fe, game)) st.game = game;
      if (want >= st.alpha) { if (hide >= st.hide) st.alpha = want; }
      else st.alpha = Math.max(want, st.alpha - (dt ? dt / LOGO_OUT : 1));
    }
    st.hide = hide;
    if (!st.game || st.alpha <= 0) return;
    const logo = image(fe, V.media(fe, st.game, "logo"), Math.min(200, right - SX()), 44, "fit");
    if (!logo) return;
    logo.set_alpha(pyround(255 * st.alpha));
    ui.blit(logo, [SX(), HH() - 62 - logo.h]);
    logo.set_alpha(255);
  }

  function wheel_hide(fe, now) {
    const last = fe.last_input;
    const busy = fe.shot || fe.overlay || last == null;
    const target = busy || now - last < WHEEL_IDLE ? 0 : 1;
    let [h, before] = fe.wheel_state || [0, now];
    const dt = Math.max(0, Math.min(0.1, now - before));
    if (target > h) h = Math.min(1, h + dt / WHEEL_HIDE);
    else if (target < h) h = Math.max(0, h - dt / WHEEL_SHOW);
    fe.wheel_state = [h, now];
    return h * h * (3 - 2 * h);
  }

  // The balltop that shows when the wheel goes away.
  const STICK_SIZE = [56, 44], STICK_TILT = 32.0, STICK_FOOT = 43, STICK_MOVE = 0.45, STICK_WAIT = [0.35, 2.0];
  const STICK_PLATE = [[40, 30, 70], [255, 121, 198], [22, 16, 40]];
  const STICK_BALL = [[90, 50, 140], [189, 147, 249], [222, 190, 255], [250, 236, 255]];
  const STICK_SHAFT = [[139, 233, 253], [230, 250, 255], [50, 120, 140]];
  const STICK_INK = [22, 22, 34];
  const STICK_CAM = [40 * (Math.PI / 180), 8 * (Math.PI / 180)];
  const BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]];
  const stick_pos = () => [SX() + SW() - STICK_SIZE[0] + 3, HH() - 20 - STICK_FOOT];
  const _ellipse = (s, c, cx, cy, rx, ry, w) =>
    D.ellipse(s, c, [pyround(cx - rx), pyround(cy - ry), Math.max(1, pyround(2 * rx)), Math.max(1, pyround(2 * ry))], w || 0);
  const _line = (s, c, a, b, w) => D.line(s, c, [pyround(a[0]), pyround(a[1])], [pyround(b[0]), pyround(b[1])], w || 1);

  function stick_draw(lean) {
    const surf = new Surface(STICK_SIZE[0], STICK_SIZE[1]);
    const cx = STICK_SIZE[0] >> 1, by = 33, baseRx = 15;
    const ry = Math.max(3, pyround(baseRx * 0.36));
    const [face, rim, edge] = STICK_PLATE;
    _ellipse(surf, STICK_INK, cx, by + 4, baseRx + 1, ry + 1);
    _ellipse(surf, edge, cx, by + 3, baseRx, ry);
    _ellipse(surf, face, cx, by, baseRx, ry);
    _ellipse(surf, rim, cx, by, baseRx, ry, 1);
    for (const sx of [-10, 10]) { surf.fill(STICK_INK, [cx + sx - 1, by - 1, 3, 2]); surf.fill([235, 238, 250], [cx + sx, by - 1, 1, 1]); }
    const [elev, yaw] = STICK_CAM;
    const phi = -lean * STICK_TILT * (Math.PI / 180), length = 16;
    const sx = length * Math.sin(phi) * Math.sin(yaw);
    const sy = length * (Math.cos(phi) * Math.cos(elev) + Math.sin(phi) * Math.cos(yaw) * Math.sin(elev));
    const scale = 1 - 0.22 * Math.sin(phi) * Math.cos(yaw);
    const center = [cx + sx, by - 1 - sy];
    const r = 8 * scale;
    _ellipse(surf, edge, cx + sx * 0.5 + 2, by + 1 + ry * 0.3, Math.max(3, r * 0.8), Math.max(1, ry * 0.45));
    const bootTop = [cx + sx * 0.28, by - 4], bw = 7;
    D.polygon(surf, [24, 24, 36], [[cx - bw, by + 2], [cx + bw, by + 2], [pyround(bootTop[0] + 2), pyround(bootTop[1])],
      [pyround(bootTop[0] - 2), pyround(bootTop[1])]]);
    _ellipse(surf, [24, 24, 36], cx, by + 2, bw, 3);
    _ellipse(surf, [62, 62, 88], cx - 1, by + 1, 4, 1, 1);
    const [body, hi, lo] = STICK_SHAFT;
    const dx = center[0] - bootTop[0], dy = center[1] - bootTop[1];
    const dist = Math.hypot(dx, dy) || 1;
    const tip = [center[0] - dx / dist * (r - 1), center[1] - dy / dist * (r - 1)];
    _line(surf, STICK_INK, bootTop, tip, 5);
    _line(surf, lo, bootTop, tip, 3);
    _line(surf, body, [bootTop[0] - 1, bootTop[1]], [tip[0] - 1, tip[1]], 2);
    _line(surf, hi, [bootTop[0] - 1, bootTop[1]], [tip[0] - 1, tip[1]], 1);
    const bx = pyround(center[0]), bz = pyround(center[1]), rr = Math.max(3, pyround(r));
    D.circle(surf, STICK_INK, [bx, bz], rr + 1);
    D.circle(surf, STICK_BALL[0], [bx, bz], rr);
    D.circle(surf, STICK_BALL[1], [bx - 1, bz - 1], Math.max(2, rr - 2));
    D.circle(surf, STICK_BALL[2], [bx - 2, bz - 2], Math.max(2, rr - 5));
    surf.fill(STICK_BALL[3], [bx - (rr >> 1) - 1, bz - (rr >> 1) - 1, 3, 2]);
    surf.fill([255, 255, 255], [bx - (rr >> 1), bz - (rr >> 1) - 1, 1, 1]);
    return surf;
  }

  function stick_curve(u) {
    if (u < 0 || u > STICK_MOVE) return 0;
    if (u < 0.09) return 1.12 * (1 - Math.pow(1 - u / 0.09, 2));
    if (u < 0.14) return 1.12 - 0.12 * (u - 0.09) / 0.05;
    if (u < 0.27) return 1.0;
    if (u < 0.34) return 1.0 - 1.18 * (u - 0.27) / 0.07;
    return -0.18 * (1 - (u - 0.34) / 0.11);
  }

  function stick_lean(st, now) {
    const sch = st.schedule;
    while (!sch.length || sch[sch.length - 1][0] + STICK_MOVE < now) {
      const begin = sch.length ? sch[sch.length - 1][0] + STICK_MOVE : st.t0 + 0.2;
      sch.push([begin + STICK_WAIT[0] + Math.random() * (STICK_WAIT[1] - STICK_WAIT[0]), Math.random() < 0.5 ? -1 : 1]);
    }
    while (sch.length > 4) sch.shift();
    for (const [begin, dir] of sch) if (begin <= now && now <= begin + STICK_MOVE) return dir * stick_curve(now - begin);
    return 0;
  }

  function stick_dissolve(fe, surf, shown) {
    const step = pyround(clamp01(shown) * 4);
    if (step >= 4) return surf;
    const out = surf.copy();
    const cut = step * 4;
    out.ctx.save();
    out.ctx.globalCompositeOperation = "destination-out";
    out.ctx.fillStyle = "#000";
    for (let y = 0; y < STICK_SIZE[1]; y++) for (let x = 0; x < STICK_SIZE[0]; x++) {
      if (!(BAYER[y % 4][x % 4] < cut)) out.ctx.fillRect(x, y, 1, 1);
    }
    out.ctx.restore();
    return out;
  }

  function draw_stick(fe, ui, now, hide) {
    const shown = clamp01((hide - 0.5) / 0.5);
    let st = fe.stick;
    if (!st) st = fe.stick = { t0: null, schedule: [] };
    if (shown <= 0) { if (hide < 0.5) { st.t0 = null; st.schedule = []; } return; }
    if (st.t0 == null) st.t0 = now;
    const lean = stick_lean(st, now);
    const key = "stick|" + pyround(lean * 24);
    let sprite = fe.media.get(key);
    if (!sprite) sprite = remember(fe, key, stick_draw(pyround(lean * 24) / 24));
    ui.blit(stick_dissolve(fe, sprite, shown), stick_pos());
  }

  const FULL_LOGO = [110, 14];   // the system's logo at the top of the full screen (fits in), over the stripe
  const FULL_SHADOW = 2;         // its shadow: the same drawing in dark, this many pixels right and down
  const FULL_SHADOW_ALPHA = 140; // solid and see-through (of 255)
  const fullLogos = new Map();
  // The full screen's system logo with its shadow (the same drawing in see-through dark,
  // FULL_SHADOW pixels right and down, not blurred), made once; null without one.
  function full_title_logo(fe, name) {
    const logo = system_logo(fe, name, FULL_LOGO[0], FULL_LOGO[1]);
    if (!logo) return null;
    const key = name + "|" + logo.w + "|" + logo.h;
    if (!fullLogos.has(key)) {
      const out = new Surface(logo.w + FULL_SHADOW, logo.h + FULL_SHADOW);
      const dark = logo.copy();
      dark.fill([0, 0, 0, FULL_SHADOW_ALPHA], null, PG.BLEND_RGBA_MULT);
      out.blit(dark, [FULL_SHADOW, FULL_SHADOW]);
      out.blit(logo, [0, 0]);
      if (fullLogos.size > 40) fullLogos.clear();
      fullLogos.set(key, out);
    }
    return fullLogos.get(key);
  }

  function draw_full(fe, ui, back, now) {
    const game = fe.game();
    part(fe, back, "picture", 0, s => full_background(fe, s));
    const cat = fe.category();
    part(fe, ui, "title", 0, s => {
      // The system's logo at the top left, with a shadow (the game's picture
      // may be white), and the stripe under it; without a logo, the name.
      const logo = cat && cat.name ? full_title_logo(fe, cat.logo || cat.name) : null;
      if (logo) s.blit(logo, [SX(), 9 + Math.floor((FULL_LOGO[1] - logo.h + FULL_SHADOW) / 2)]);
      else W.text(s, String((cat && cat.name) || "").toUpperCase().slice(0, 24), T.RED, SX(), 12);
      W.RAINBOW.forEach((c, i) => D.rect(s, c, [SX(), 24 + i, 40, 1]));
    });
    part(fe, ui, "chrome", 0, s => {
      W.text(s, (fe.cursor + 1) + "/" + fe.rows.length, T.FG, SX() + SW(), 12, true);
      if (fe.commercial) coin_box(fe, s, SX(), 34, now);
      if (fe.scraping === game.id) looking(s, SX(), fe.commercial ? 38 + COIN_H : 36);
    });
    const geo = wheel_geom();
    const abs = fe.abs_now;
    const pos = ease(fe, "full_sel", fe.cursor, abs, 12.0, 6);
    const hide = wheel_hide(fe, abs);
    if (hide < 0.999) {
      let shade = wheel_shade(fe, geo);
      if (hide > 0.001) { shade = shade.copy(); shade.fill([255, 255, 255, pyround(255 * (1 - hide))], null, PG.BLEND_RGBA_MULT); }
      part(fe, ui, "chrome", 0, s => s.blit(shade, [0, 0]));
      const half = geo.half, first = Math.floor(pos) - half - 2;
      const items = [];
      for (let i = first; i < first + geo.n + 5; i++) if (i >= 0 && i < fe.rows.length && Math.abs(i - pos) < half + 0.6) items.push([i, i - pos]);
      items.sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
      items.forEach(([i, d], n) => part(fe, ui, "thumb", n, s => wheel_item(fe, s, i, d, geo, fe.wheel_state[0])));
    }
    part(fe, ui, "thumb", geo.n, s => draw_stick(fe, s, abs, hide));
    const right = geo.left - 8;
    const clone = is_clone(fe, game);
    part(fe, ui, "logo", 0, s => full_logo(fe, s, game, right, hide, abs));
    const y = HH() - 56;
    let facts = false;
    part(fe, ui, "text", 0, s => {
      const title = clone ? (game.Title || game.Name) : short_title(game);
      ticker(s, text_img(title.toUpperCase(), T.YELLOW, true), SX(), y, right - SX(), abs);   // (pygame's draw_full: now = fe.abs_now from the wheel on)
      // The rating before the year and the maker.
      facts = rated_facts(s, game, SX(), y + 12, right - SX(), abs, T.CYAN);
    });
    const iy = facts ? y + 24 : y + 13;
    part(fe, ui, "icons", 0, s => {
      icon_line(fe, s, game, SX(), iy, right, 12);
      const lit = link_mark(fe, game);
      if (lit != null) globe_icon(s, right - 8, iy + 6, 6, lit);
    });
  }

  // ── Grid ──
  function grid_geom(fe) {
    if (fe.vertical) return [[54, 72], [72, 96], T.VERTICAL ? 3 : 2, 14];
    if (WW() <= 320 && HH() <= 240) return [[80, 60], [112, 84], 2, 10];
    return grid_wide().slice(0, 4);
  }
  const GRID_COLS = 3;
  V.GRID_COLS = GRID_COLS;

  // feview.grid_cols: 3 on the tube and upright; on a wide screen, as many as fit.
  function grid_cols(fe) {
    if (fe.vertical || (WW() <= 320 && HH() <= 240)) return GRID_COLS;
    return grid_wide()[4];
  }
  V.grid_cols = grid_cols;

  // feview.grid_wide: two rows of 4:3 thumbnails in the height left between the
  // header and the game's texts, and as many columns as fit losing at most a
  // tenth of the size.
  const GRID_WIDE = {};
  function grid_wide() {
    const key = SW() + "x" + HH();
    if (GRID_WIDE.key !== key) {
      const gap = 10, aw = SW() - 16;
      const thH = Math.floor((HH() - 46 - 18 - 38) / 2) - 4;
      const sizes = [];
      for (let cols = GRID_COLS; cols < 9; cols++) {
        const tw = Math.floor((aw - (cols - 1) * gap) / cols);
        sizes.push([Math.min(thH, Math.floor(tw * 3 / 4)), cols]);
      }
      const best = Math.max(...sizes.map(s => s[0]));
      const ok = sizes.filter(s => s[0] >= Math.floor(best * 9 / 10));
      const [th, cols] = ok[ok.length - 1];
      const tw = Math.floor(th * 4 / 3);
      GRID_WIDE.key = key;
      GRID_WIDE.geom = [[tw, th], [Math.floor(tw * 7 / 5), Math.floor(th * 7 / 5)], 2, gap, cols];
    }
    return GRID_WIDE.geom;
  }

  function grid_image(fe, g, w, h) {
    const shot = V.media(fe, g, "snap");
    if (shot) return image(fe, shot, w, h, "cover");
    return image(fe, V.media(fe, g, "box"), w, h, "fit");
  }

  function grid_picture(fe, g, w, h, index) {
    if (index === fe.cursor) {
      const v = fe.videoFrame && fe.videoFrame(g, w, h);
      if (v) return v;
    }
    return grid_image(fe, g, w, h);
  }

  function clone_badge(ui, right, y) {
    const label = "CLONE", w = tiny.width(label) + 6, x = right - w;
    const shade = new Surface(w, 7);
    shade.fill([0, 0, 0, 110]);
    ui.blit(shade, [x, y]);
    ui.fill(T.ORANGE, [x + 2, y + 1, 1, 1]);
    ui.fill(T.ORANGE, [x + 1, y + 2, 3, 1]);
    ui.fill(T.ORANGE, [x + 2, y + 3, 1, 3]);
    tiny.text(ui, label, T.ORANGE, x + 5, y + 1);
    return x;
  }

  function flow_thumb(fe, ui, i, x, y, tw, th) {
    const g = fe.rows[i][0];
    D.rect(ui, T.BG_DEEP, [x, y, tw, th]);
    const img = grid_picture(fe, g, tw - 2, th - 2, i);
    if (img) blit_center(ui, img, x, y, tw, th);
    else if (!fe.artPending(g)) {
      blit_center(ui, staticNoise(fe, tw - 2, th - 2, i), x, y, tw, th);
      const top = fe.rows[i][1] ? 10 : 4;
      const lines = W.wrap(short_title(g).toUpperCase(), tw - 6).slice(0, 4);
      if (lines.length) {
        const shade = new Surface(tw - 2, lines.length * 8 + 3);
        shade.fill([0, 0, 0, 170]);
        ui.blit(shade, [x + 1, y + top - 2]);
      }
      lines.forEach((line, k) => tiny.text(ui, tiny.fit(line, tw - 6), i === fe.cursor ? T.FG : T.COMMENT, x + 3, y + top + k * 8));
    }
    D.rect(ui, T.LINE, [x, y, tw, th], 1);
    const clone = fe.rows[i][1];
    if (clone) clone_badge(ui, x + tw - 1, y + 1);
    if (g.Favourite === "1") star(ui, clone ? x + 6 : x + tw - 6, y + 6, T.YELLOW, 4);
    stack_badge(ui, fe.rows[i][2], x + tw - 1, y + th - 1);
    if (fe.scraping === g.id) looking(ui, x + 2, y + th - 12, tw - 4);
    link_badge(fe, ui, g, x + 1, y + 1, tw - 2, th - 2);
  }

  function bottom_tab(ui, label, side, x0, width, y) {
    label = tiny.fit(label, width - 30);
    const w = tiny.width(label) + 22, x = side > 0 ? x0 + width - w : x0;
    W.block(ui, [x, y, w, 11], T.PINK, T.PURPLE);
    if (side > 0) { tiny.text(ui, label, T.SPACE, x + 5, y + 3); arrow(ui, x + w - 7, y + 5, [1, 0], T.SPACE, 4); }
    else { arrow(ui, x + 6, y + 5, [-1, 0], T.SPACE, 4); tiny.text(ui, label, T.SPACE, x + 15, y + 3); }
  }

  function draw_flow(fe, ui, now) {
    part(fe, ui, "title", 0, s => frame(fe, s));
    const [[tw, th], , rowsShown, gap] = grid_geom(fe);
    const cols = grid_cols(fe);
    const x0 = SX() + ((SW() - 8 - (cols * tw + (cols - 1) * gap)) >> 1);
    const y0 = th <= 60 ? 40 : 38;
    const stepY = th + (th <= 60 ? 8 : 4);
    const row = Math.floor(fe.cursor / cols);
    let topRow = Math.floor(fe.top / cols);
    if (row < topRow) topRow = row;
    else if (row > topRow + rowsShown - 1) topRow = row - rowsShown + 1;
    fe.top = topRow * cols;
    const totalRows = Math.floor((fe.rows.length + cols - 1) / cols);
    const abs = fe.abs_now;
    const ftop = ease(fe, "flow_top", topRow, abs);
    const frow = ease(fe, "flow_row", row, abs);
    const fcol = ease(fe, "flow_col", fe.cursor % cols, abs);
    const gw = cols * tw + (cols - 1) * gap;
    const gridClip = ui.push_clip([x0 - 3, y0 - 3, gw + 6, rowsShown * stepY + 2]);
    let sel = null;
    const firstRow = Math.floor(ftop);
    for (let i = firstRow * cols; i < Math.min(fe.rows.length, (firstRow + rowsShown + 1) * cols); i++) {
      const r = Math.floor(i / cols), c = i % cols;
      const x = x0 + c * (tw + gap), y = pyround(y0 + (r - ftop) * stepY);
      if (i === fe.cursor) sel = fe.rows[i][0];
      part(fe, ui, "thumb", r - firstRow + c, s => flow_thumb(fe, s, i, x, y, tw, th));
      {
        // (only the part inside the grid's clip can be picked)
        const [cx, cy, cw, ch] = ui.get_clip();
        const hx = Math.max(x, cx), hy = Math.max(y, cy);
        const hw = Math.min(x + tw, cx + cw) - hx, hh = Math.min(y + th, cy + ch) - hy;
        if (hw > 0 && hh > 0) V.HITS.push([[hx, hy, hw, hh], ["goto", i]]);
      }
    }
    const fx = pyround(x0 + fcol * (tw + gap)), fy = pyround(y0 + (frow - ftop) * stepY);
    part(fe, ui, "chrome", 0, s => D.rect(s, T.PINK, [fx - 2, fy - 2, tw + 4, th + 4], 2));
    fe.sel_rect = [fx, fy, tw, th];
    ui.pop_clip(gridClip);
    part(fe, ui, "chrome", 0, s => {
      const bx_ = SX() + SW() - 2, by_ = y0 + 7, bh_ = rowsShown * stepY - 22;
      W.scrollbar(s, bx_, by_, bh_, topRow, rowsShown, Math.max(rowsShown, totalRows));
      arrow(s, bx_ + 2, by_ - 4, [0, -1], topRow > 0 ? T.PINK : T.LINE, 3);
      arrow(s, bx_ + 2, by_ + bh_ + 4, [0, 1], topRow + rowsShown < totalRows ? T.PINK : T.LINE, 3);
      if (sel) {
        const col = fe.cursor % cols;
        if (fe.cats.length > 1 && (col === cols - 1 || fe.cursor === fe.rows.length - 1 || col === 0)) {
          const side = col === cols - 1 || fe.cursor === fe.rows.length - 1 ? 1 : -1;
          const nxt = fe.cats[(fe.cat + side + fe.cats.length) % fe.cats.length].name.toUpperCase();
          bottom_tab(s, nxt, side, x0, gw, y0 + rowsShown * stepY - 4);
        }
      }
    });
    draw_flow_info(fe, ui, now);
  }

  function draw_flow_info(fe, ui, now) {
    const g = fe.game();
    const commercial = fe.commercial;
    const y = commercial ? HH() - 52 : HH() - 46;
    const clone = is_clone(fe, g);
    const vertical = !!fe.vertical;
    const narrow = commercial && vertical;
    const logo = clone || narrow ? null : image(fe, V.media(fe, g, "logo"), 110, 30, "fit");
    const right = SX() + SW() - (vertical ? 8 : 0);
    let tx = SX(), factsX, factsW, facts = false;
    if (logo) { part(fe, ui, "logo", 0, s => blit_center(s, logo, SX(), y, 110, 30)); tx = SX() + 118; factsX = tx; factsW = right - tx; }
    else {
      [factsX, factsW] = vertical ? [SX() + 100, right - SX() - 100] : [SX() + 154, 150];
      tx = SX();
    }
    part(fe, ui, "text", 0, s => {
      if (!logo) {
        if (vertical) ticker(s, text_img((clone ? g.Title || g.Name : short_title(g)).toUpperCase(), T.YELLOW), SX(), y + 2, 92, now);
        else ticker(s, text_img((clone ? g.Title || g.Name : short_title(g)).toUpperCase(), T.YELLOW), SX(), y + 2, 150, now);
      }
      // The rating before the year and the maker.
      facts = rated_facts(s, g, factsX, y + 2, factsW, now, T.CYAN);
    });
    const up = logo && !facts ? 11 : 0;
    part(fe, ui, "icons", 0, s => {
      if (commercial) {
        const bx = SX() + SW() - COIN_W, by = HH() - COIN_H - 8;
        const rows = icon_rows(fe, g, 12);
        icon_line(fe, s, g, tx, y + 13 - up, bx - 4, 12, rows.slice(0, 2));
        icon_line(fe, s, g, tx, y + 26 - up, bx - 4, 12, rows.slice(2));
        coin_box(fe, s, bx, by, now);
      } else icon_line(fe, s, g, tx, y + 14 - up, right, 12);
    });
  }

  // ── The game menu (the popup) ──
  const clamp01 = x => Math.max(0, Math.min(1, x));
  const out_cubic = p => 1 - Math.pow(1 - clamp01(p), 3);
  const out_back = (p, s) => { s = s === undefined ? 1.70158 : s; p = clamp01(p) - 1; return 1 + p * p * ((s + 1) * p + s); };
  const smooth01 = p => { p = clamp01(p); return p * p * (3 - 2 * p); };
  V.clamp01 = clamp01; V.out_cubic = out_cubic; V.out_back = out_back; V.smooth01 = smooth01;
  const GLINT = [210, 255, 225];
  const LINK_KINDS = ["link", "join", "new", "closed"];
  const POP_IN = 0.24, POP_OUT = 0.12, STAGGER = 0.035, TILE_PAD = 12;
  const POP_ACT = { play: 0.30, more: 0.26, fav: 0.55, link: 0.30, new: 0.30, join: 0.30, closed: 0.30, online: 0.30 };
  const PRESS_FLASH = ["play", "link", "new", "join", "online"];
  const TV_HOLD = 0.07, TV_LINE = 0.21;
  V.pop_time = kind => (kind in POP_ACT ? POP_ACT[kind] : POP_OUT);
  const TAU = 2 * Math.PI;
  const lerp_color = (a, b, k) => { k = clamp01(k); return [0, 1, 2].map(i => pyround(a[i] + (b[i] - a[i]) * k)); };

  function dim(back, alpha) {
    if (alpha === undefined) alpha = 170;
    if (alpha <= 0) return;
    // feview: a WW x HH surface with alpha, filled, blitted (pygame's blending).
    const key = WW() + "x" + HH() + "|" + alpha;
    let d = DIMS.get(key);
    if (!d) {
      d = new Surface(WW(), HH());
      d.fill(T.SPACE.concat([alpha]));
      if (DIMS.size > 16) DIMS.clear();
      DIMS.set(key, d);
    }
    back.blit(d, [0, 0]);
  }
  const DIMS = new Map();
  V.dim = dim;
  // A rect darkened over what is drawn (feview: a surface with alpha, blitted).
  // ui.fill with alpha would replace the pixels, not blend: what was under it went.
  function shade_rect(ui, rect, alpha) {
    const [x, y, w, h] = rect;
    if (w <= 0 || h <= 0) return;
    const key = w + "x" + h + "|" + alpha;
    let d = DIMS.get(key);
    if (!d) {
      d = new Surface(w, h);
      d.fill(T.SPACE.concat([alpha]));
      if (DIMS.size > 16) DIMS.clear();
      DIMS.set(key, d);
    }
    ui.blit(d, [x, y]);
  }

  function card(ui, rect) {
    W.block(ui, rect, T.BG_DEEP, T.PURPLE);
    D.rect(ui, T.PINK, rect, 1);
  }
  V.card = card;

  function arrow(surf, cx, cy, d, color, size) {
    size = size || 6;
    const [dx, dy] = d;
    D.polygon(surf, color, [[cx + dx * size, cy + dy * size], [cx - dy * size - dx * 2, cy + dx * size - dy * 2],
      [cx + dy * size - dx * 2, cy - dx * size - dy * 2]]);
  }
  V.arrow = arrow;

  // The arrows that blink (more that way, the FT, the row below, the players):
  // all at the same pace and phase, 0.4 s on and 0.4 s off (feview.blink_on).
  const ARROW_BLINK = 2.5;
  const blink_on = now => ipmod(now * ARROW_BLINK, 2) === 0;
  // The FT arrows (feview.ft_arrows): big, above and below the tile; the one that
  // still moves blinks pink, the one at the limit stays grey and still.
  function ft_arrows(ui, cx, ty, size, up, down, now) {
    const lit = blink_on(now);
    for (let i = 0; i < 6; i++) {
      if (!up || lit) D.line(ui, up ? T.PINK : T.LINE, [cx - i, ty - 9 + i], [cx + i, ty - 9 + i]);
      if (!down || lit) D.line(ui, down ? T.PINK : T.LINE, [cx - i, ty + size + 8 - i], [cx + i, ty + size + 8 - i]);
    }
  }
  Object.assign(V, { ARROW_BLINK, blink_on, ft_arrows });

  function play_icon(surf, cx, cy, c, s) {
    s = s || 1;
    D.polygon(surf, c, [[cx - pyround(7 * s), cy - pyround(10 * s)], [cx - pyround(7 * s), cy + pyround(10 * s)],
      [cx + pyround(10 * s), cy]]);
  }

  function plus_icon(surf, cx, cy, c, ang) {
    ang = ang || 0;
    if (Math.abs(Math.sin(2 * ang)) < 0.02) {
      surf.fill(c, [cx - 2, cy - 10, 5, 21]);
      surf.fill(c, [cx - 10, cy - 2, 21, 5]);
      return;
    }
    const w = 2.5, n = 10.5;
    const cross = [[-w, -n], [w, -n], [w, -w], [n, -w], [n, w], [w, w], [w, n], [-w, n], [-w, w], [-n, w], [-n, -w], [-w, -w]];
    const s = Math.sin(ang), k = Math.cos(ang);
    D.polygon(surf, c, cross.map(([x, y]) => [cx + 0.5 + x * k - y * s, cy + 0.5 + x * s + y * k]));
  }

  function trophy_icon(ui, cx, cy, scale, color) {
    scale = scale || 1;
    const rows = T.ICONS.achievements;
    const x0 = cx - 8 * scale, y0 = cy - 8 * scale;
    rows.forEach((row, j) => [...row].forEach((c, i) => {
      if (c !== ".") ui.fill(color || T.ICON_COLORS[c], [x0 + i * scale, y0 + j * scale, scale, scale]);
    }));
  }
  V.trophy_icon = trophy_icon;

  const play_flash = age => age < 0.035 || age >= TV_HOLD;

  function play_pulse(now) {
    const steps = [1.0, 1.1, 1.2, 1.1, 1.0];
    const i = Math.trunc((now % 1.8) / 0.07);
    const s = i < steps.length ? steps[i] : 1.0;
    return [s, lerp_color(T.GREEN, GLINT, s >= 1.2 ? 0.9 : s > 1.0 ? 0.45 : 0.0)];
  }

  function popup_icon(ui, kind, cx, cy, on, lit, net, now, act) {
    if (kind === "play") {
      let dx = 0, color = on ? T.GREEN : T.COMMENT, s = 1.0;
      if (act && act[0] === "play") {
        dx = pyround(6 * out_cubic(act[1] / 0.2));
        if (play_flash(act[1])) color = T.SPACE;
      } else if (on && now != null) [s, color] = play_pulse(now);
      play_icon(ui, cx + dx, cy, color, s);
    } else if (kind === "online") {
      // The gloves (the Matchmaker): off as the other icons; in focus, in
      // colour and bumping; pressed, dark on the tile's green.
      const dark = !!(act && act[0] === "online" && play_flash(act[1]));
      if (dark) gloves_icon(ui, cx, cy, "dark");
      else if (on && now != null) gloves_bump(ui, cx, cy, now, act && act[0] === "online" ? act[1] : null);
      else gloves_icon(ui, cx, cy, on ? "on" : "off");
    } else if (kind === "fav") {
      let r = 11.0, rot = 0.0, color = on ? T.YELLOW : T.COMMENT;
      if (act && act[0] === "fav") {
        const p = clamp01(act[1] / 0.45);
        if (act.length > 2 && act[2]) { r = 11 * (0.25 + 0.75 * out_back(p, 3.2)); rot = -1.2 * (1 - out_cubic(p)); }
        else { r = 11 * (1 - 0.25 * out_cubic(p)); color = lerp_color(T.YELLOW, T.COMMENT, p); }
      } else if (on && now != null) {
        r = 11 * (1 + 0.16 * Math.pow(Math.abs(Math.sin(now * 4.1)), 8));
        rot = 0.18 * Math.sin(now * 2.3);
      }
      star(ui, cx, cy, color, r, false, rot);
      if (on && now != null && !act && (now % 1.6) < 0.3) {
        const g = pyround(4 * Math.sin(Math.PI * (now % 1.6) / 0.3));
        D.line(ui, T.FG, [cx + 9 - g, cy - 9], [cx + 9 + g, cy - 9]);
        D.line(ui, T.FG, [cx + 9, cy - 9 - g], [cx + 9, cy - 9 + g]);
      }
    } else if (LINK_KINDS.includes(kind)) {
      if (on && now != null) {
        const dark = !!(act && PRESS_FLASH.includes(act[0]) && play_flash(act[1]));
        cx += link_shake(act);
        if (net) link_pads(ui, kind, cx, cy, lit, now, act, dark);
        else link_globe(ui, kind, cx, cy, lit, now, act, dark);
        if (kind === "new") plus_mark(ui, cx + (net ? 6 : 4), cy + 4, now, dark);
      } else {
        if (net) pads_icon(ui, cx, cy, lit || on);
        else globe_icon(ui, cx, cy, 10, lit, on ? GREEN_MID : GREEN_DIM);
        if (kind === "new") { ui.fill(T.GREEN, [cx + 4, cy + 6, 7, 2]); ui.fill(T.GREEN, [cx + 6, cy + 4, 2, 7]); }
      }
    } else if (kind === "cheevos") {
      trophy_icon(ui, cx, cy, 2, on ? null : T.COMMENT);
    } else {
      let ang = 0;
      if (act && act[0] === "more") ang = Math.PI * Math.pow(clamp01(act[1] / POP_ACT.more), 2);
      else if (on && now != null) ang = (Math.PI / 2) * smooth01((now % 1.8) / 0.55);
      plus_icon(ui, cx, cy, on ? T.CYAN : T.COMMENT, ang);
    }
  }

  function popup_tile(ui, spark, tile, rect, on, now, idle, k, alpha, act) {
    const [x, y, size] = rect;
    const pad = TILE_PAD;
    let cell = new Surface(size + 2 * pad, size + 2 * pad);
    const local = [pad, pad, size, size];
    tile_frame(cell, local, on, now);
    D.rect(cell, on ? T.PINK : T.LINE, local, on ? 2 : 1);
    if (act && PRESS_FLASH.includes(act[0]) && play_flash(act[1])) {
      cell.fill(T.GREEN, [pad + 2, pad + 2, size - 4, size - 4]);
      D.rect(cell, T.FG, local, 2);
    }
    popup_icon(cell, tile.kind, pad + (size >> 1), pad + (size >> 1), on, !!tile.lit, !!tile.net, idle, act);
    const cx = x + (size >> 1), cy = y + (size >> 1);
    if (Math.abs(k - 1) >= 0.01) cell = transform.smoothscale(cell, [pyround(cell.w * k), pyround(cell.h * k)]);
    if (alpha < 1) cell.set_alpha(pyround(255 * clamp01(alpha)));
    ui.blit(cell, [cx - (cell.w >> 1), cy - (cell.h >> 1)]);
    if (act) popup_spark(spark, tile.kind, cx, cy, size, act);
  }

  function popup_spark(layer, kind, cx, cy, size, act) {
    if (kind === "play" || LINK_KINDS.includes(kind)) return;
    const age = act[1];
    if (kind === "fav") {
      const p = clamp01(age / 0.5);
      if (act.length > 2 && act[2] && p < 1) {
        const d = 8 + 24 * out_cubic(p), s = p < 0.5 ? 3 : 2;
        for (let j = 0; j < 8; j++) {
          const ang = j * Math.PI / 4 + 0.4;
          layer.fill(T.YELLOW.concat([pyround(255 * (1 - p))]),
            [pyround(cx + d * Math.cos(ang)) - (s >> 1), pyround(cy + d * Math.sin(ang)) - (s >> 1), s, s]);
        }
      }
      return;
    }
    const p = clamp01(age / POP_ACT[kind]);
    D.circle(layer, T.CYAN.concat([pyround(210 * (1 - p))]), [cx, cy], pyround(14 + 34 * out_cubic(p)),
      Math.max(1, pyround(4 * (1 - p))));
  }

  function draw_popup(fe, ui, now) {
    const g = fe.game();
    const tiles = fe.popup_tiles();
    const n = tiles.length;
    const gap = n <= 3 ? 12 : 6;
    const size = n <= 3 ? 52 : Math.min(40, Math.floor((WW() - 4 - 28 - gap * (n - 1)) / n));
    const pw = n <= 3 ? Math.max(216, n * size + (n - 1) * gap + 28) : Math.min(WW() - 4, n * size + (n - 1) * gap + 28);
    const ov = fe.ov;
    const sel = ((ov.sel % n) + n) % n;
    const kind = tiles[sel].kind;
    // Net play with more than one controller here: the arrow under the tile
    // calls down, where the side arrows pick how many players this cabinet brings.
    const pick = tiles[sel].net && (tiles[sel].most || 1) > 1 && kind !== "closed";
    const row = pick && ov.row;
    const drop = pick ? 8 : 0;
    const host = (tiles[sel].party || {}).host;
    const ph = 28 + size + 28 + drop + (LINK_KINDS.includes(kind) ? 22 : 0) + (host ? 4 : 0);
    const px = (WW() - pw) >> 1, py = ((HH() - ph) >> 1) - 4;
    card(ui, [px, py, pw, ph]);
    ticker(ui, text_img(short_title(g).toUpperCase(), T.YELLOW), px + 8, py + 8, pw - 16, now);
    const tx0 = px + ((pw - (n * size + (n - 1) * gap)) >> 1);
    const ty = py + 24;
    const clock = fe.abs_now;
    const still = fe.shot;
    let seen = ov._seen;
    if (!seen || seen[0] !== sel) ov._seen = seen = [sel, seen ? clock : -9];
    const spark = new Surface(ui.w, ui.h);
    tiles.forEach((tile, i) => {
      const x = tx0 + i * (size + gap), on = i === sel;
      let k = 1, alpha = 1, act = null;
      if (!still) {
        if (ov.t0 != null) {
          const e = out_back((clock - ov.t0 - STAGGER * i) / 0.18);
          k = 0.45 + 0.55 * e; alpha = clamp01(e * 1.6);
        }
        if (on) k *= 1 + 0.14 * Math.sin(Math.PI * clamp01((clock - seen[1]) / 0.18));
        const pressed = on ? ov.act : null;
        const burst = tile.kind === "fav" ? ov.burst : null;
        if (pressed && pressed[0] in POP_ACT) act = [pressed[0], clock - pressed[1]].concat(pressed.slice(2));
        else if (burst && clock - burst[0] < 0.5) act = ["fav", clock - burst[0], burst[1]];
        if (act) {
          const a = act[1];
          if (act[0] === "fav") k *= 1 + 0.2 * Math.sin(Math.PI * clamp01(a / 0.3));
          else if (act[0] === "more") k *= 1 + 0.25 * out_cubic(a / POP_ACT.more);
        }
      }
      popup_tile(ui, spark, tile, [x, ty, size], on, now, on && !still ? clock : null, k, alpha, act);
    });
    ui.blit(spark, [0, 0]);
    const label = tiles[sel].label;
    ui.blit(W.big(label, 1, W.LABEL), [px + ((pw - W.width(label)) >> 1), ty + size + 10 + drop]);
    const blink = blink_on(now);
    if (pick && !row && blink) arrow(ui, tx0 + sel * (size + gap) + (size >> 1), ty + size + 9, [0, 1], T.PINK, 4);
    if (LINK_KINDS.includes(kind)) {
      const tile = tiles[sel], party = tile.party;
      const total = (party || {}).max || tile.max || 2;
      const used = party ? party.used : 0;
      const filled = kind === "join" || kind === "closed" ? used : 1;
      const you = { link: 0, new: 0, join: used }[kind];
      if (tile.net) {
        const take = tile.take || 1;
        const lit = kind === "join" || kind === "closed" ? used : take;
        const first = kind === "join" ? used + 1 : 1;
        const width = total * 14 - 4;
        slots_row(ui, px + ((pw - width) >> 1), ty + size + 24 + drop, lit, total, kind === "closed" ? null : [first, take], 14, still ? null : clock);
        if (row && blink) {
          const sx = px + ((pw - width) >> 1);
          arrow(ui, sx - 12, ty + size + 30 + drop, [-1, 0], T.PINK, 4);
          arrow(ui, sx + width + 11, ty + size + 30 + drop, [1, 0], T.PINK, 4);
        }
      } else {
        const width = total * 11 - 3;
        cabinet_row(ui, px + ((pw - width) >> 1), ty + size + 26, filled, total, you, 8, 12, 3, still ? null : clock);
      }
      if (host) tiny.centered(ui, tiny.fit("HOST " + host, pw - 16), T.COMMENT, px + (pw >> 1), ty + size + 43 + drop);
    }
    return [px, py, pw, ph];
  }

  function popup_motion(fe, now) {
    const ov = fe.ov;
    if (fe.shot || !ov) return [1, 1, 1];
    let scale = 1, alpha = 1, dark = 1;
    if (ov.t0 != null && now - ov.t0 < POP_IN) {
      const p = (now - ov.t0) / POP_IN;
      scale = 0.78 + 0.22 * out_back(p); alpha = clamp01(p / 0.45); dark = ov.keep_dim ? 1 : clamp01(p);
    }
    if (ov.act) {
      const kind = ov.act[0], age = now - ov.act[1];
      const p = clamp01(age / V.pop_time(kind));
      if (kind === "play" || kind === "closed") { /* the menu stays */ }
      else if (kind === "more") { scale = 1 + 0.45 * p * p; alpha = 1 - clamp01((p - 0.3) / 0.7); }
      else {
        const q = clamp01((age - (V.pop_time(kind) - POP_OUT)) / POP_OUT);
        scale = 1 - 0.1 * q; alpha = 1 - q; dark = 1 - q;
      }
    }
    return [scale, alpha, dark];
  }

  function scale_fade(top, box, scale, alpha) {
    if (Math.abs(scale - 1) < 0.004 && alpha >= 1) return top;
    let [x, y, w, h] = box;
    const x0 = Math.max(0, x), y0 = Math.max(0, y);
    w = Math.min(top.w, x + w) - x0; h = Math.min(top.h, y + h) - y0;
    let crop = top.subsurface([x0, y0, w, h]);
    if (Math.abs(scale - 1) >= 0.004) crop = transform.smoothscale(crop, [Math.max(1, pyround(w * scale)), Math.max(1, pyround(h * scale))]);
    if (alpha < 1) crop.set_alpha(pyround(255 * clamp01(alpha)));
    const out = new Surface(top.w, top.h);
    out.blit(crop, [x0 + (w >> 1) - (crop.w >> 1), y0 + (h >> 1) - (crop.h >> 1)]);
    return out;
  }

  function popup_fx(fe, top, rect, now) {
    const [scale, alpha] = popup_motion(fe, now);
    const [x, y, w, h] = rect;
    return scale_fade(top, [x - 44, y - 44, w + 88, h + 88], scale, alpha);
  }

  function tv_off(back, age) {
    if (age < TV_HOLD) return;
    if (age >= POP_ACT.play - 0.001) { back.fill(T.SPACE); return; }
    const w = back.w, h = back.h;
    const frame = back.copy();
    back.fill(T.SPACE);
    if (age < TV_LINE) {
      const p = (age - TV_HOLD) / (TV_LINE - TV_HOLD);
      const rows = Math.max(3, pyround(h * (1 - p * p)));
      const squashed = transform.scale(frame, [w, rows]);
      const v = pyround(200 * Math.pow(p, 3));
      squashed.ctx.save(); squashed.ctx.globalCompositeOperation = "lighter";
      squashed.ctx.fillStyle = "rgb(" + v + "," + v + "," + v + ")"; squashed.ctx.fillRect(0, 0, w, rows);
      squashed.ctx.restore();
      back.blit(squashed, [0, (h - rows) >> 1]);
    } else {
      const q = (age - TV_LINE) / (POP_ACT.play - TV_LINE);
      const length = Math.max(4, pyround(w * (1 - q * q)));
      back.fill([255, 255, 255], [(w - length) >> 1, (h >> 1) - 1, length, 3]);
    }
  }
  V.tv_off = tv_off;

  // ── The frontend opening: the TV turning on and the guide building itself (feview's) ──
  // The TV: a dot that becomes a line until TVON_DOT, the line opening into the
  // screen until TVON_OPEN (tv_off backwards). The guide starts GUIDE_AFTER after
  // the TV: the background darkens (GUIDE_DIM), a pink line runs around the
  // card's border (GUIDE_TRACE) and the parts light up one by one (GUIDE_PIECE
  // apart), each with its drawing white for GUIDE_FLASH (a palette swap: the
  // card's background stays). Without the TV (the guide opened later), at once.
  const TVON_DOT = 0.12, TVON_OPEN = 0.42;
  const GUIDE_AFTER = 0.62, GUIDE_DIM = 0.15, GUIDE_TRACE = 0.30, GUIDE_PIECE = 0.10, GUIDE_FLASH = 0.04;
  const GUIDE_TITLE = 22, GUIDE_FOOT = 50, GUIDE_SPLIT = 22;
  const GUIDE_DONE = GUIDE_TRACE + 3 * GUIDE_PIECE + GUIDE_FLASH;

  function tv_power_on(fe, back, now) {
    const start = fe.tv_on_at;
    if (start == null || fe.shot) return;
    const age = now - start;
    if (age >= TVON_OPEN) {
      if (age > GUIDE_AFTER + GUIDE_DONE) fe.tv_on_at = null;
      return;
    }
    const w = back.w, h = back.h;
    if (age < TVON_DOT) {
      const q = Math.max(0, age) / TVON_DOT;
      const length = Math.max(4, pyround(w * q * q));
      back.fill(T.SPACE);
      back.fill([255, 255, 255], [(w - length) >> 1, (h >> 1) - 1, length, 3]);
      return;
    }
    const p = 1 - Math.pow(1 - (age - TVON_DOT) / (TVON_OPEN - TVON_DOT), 3);
    const rows = Math.max(3, pyround(h * p));
    const squashed = transform.scale(back, [w, rows]);
    const v = pyround(200 * Math.pow(1 - p, 2));
    if (v > 0) squashed.fill([v, v, v], null, root.PG.BLEND_RGB_ADD);
    back.fill(T.SPACE);
    back.blit(squashed, [0, (h - rows) >> 1]);
  }

  // How long the guide has been building (negative: waiting for the TV), or
  // null (built, or in the shots).
  function guide_age(fe, now) {
    if (fe.shot || !fe.ov) return null;
    if (fe.loading_since != null) return -1;     // (behind the opening's loader: waits)
    if (fe.ov.built_at == null) fe.ov.built_at = fe.tv_on_at != null ? Math.max(now, fe.tv_on_at + GUIDE_AFTER) : now;
    const age = now - fe.ov.built_at;
    return age < GUIDE_DONE ? age : null;
  }

  function guide_dim(fe, now) {
    const age = guide_age(fe, now);
    if (age == null) return 175;
    return age <= 0 ? 0 : pyround(175 * Math.min(1, age / GUIDE_DIM));
  }

  // The guide's parts that light up in turn: the title, the stick, the buttons, the foot.
  function guide_pieces(box) {
    const [px, py, pw, ph] = box;
    const w = pw + 2, h = ph + 2;          // (with the card's shadow)
    const mid = (w >> 1) - GUIDE_SPLIT, foot = h - GUIDE_FOOT;
    return [[px, py, w, GUIDE_TITLE], [px, py + GUIDE_TITLE, mid, foot - GUIDE_TITLE],
      [px + mid, py + GUIDE_TITLE, w - mid, foot - GUIDE_TITLE], [px, py + foot, w, h - foot]];
  }

  // The guide's drawing in white (letters, buttons, arrows, border), the card's background as it is.
  function guide_white(top) {
    const white = top.copy();
    const d = white.px(), [r, g, b] = T.BG_DEEP;
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] <= 127) continue;
      if (Math.abs(d[i] - r) <= 2 && Math.abs(d[i + 1] - g) <= 2 && Math.abs(d[i + 2] - b) <= 2 && d[i + 3] === 255) continue;
      d[i] = d[i + 1] = d[i + 2] = d[i + 3] = 255;
    }
    white.changed();
    return white;
  }

  // The pink line running around the card's border clockwise (p from 0 to 1).
  function guide_trace(back, box, p) {
    const [px, py, pw, ph] = box;
    const x0 = px, y0 = py, x1 = px + pw - 1, y1 = py + ph - 1;
    let left = pyround((2 * (x1 - x0) + 2 * (y1 - y0)) * p);
    const pts = [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]];
    for (let i = 0; i < 4; i++) {
      const [ax, ay] = pts[i], [bx, by] = pts[i + 1];
      const k = Math.min(Math.abs(bx - ax) + Math.abs(by - ay), left);
      if (k <= 0) break;
      const ex = ax + (bx > ax ? k : bx < ax ? -k : 0), ey = ay + (by > ay ? k : by < ay ? -k : 0);
      D.line(back, T.PINK, [ax, ay], [ex, ey], 2);
      left -= k;
    }
  }

  // The guide (drawn in top) building itself in back, age seconds after it started.
  function guide_build(fe, back, top, age) {
    const box = fe.guide_box;
    if (age <= 0 || !box) return;
    if (age < GUIDE_TRACE) { guide_trace(back, box, 1 - Math.pow(1 - age / GUIDE_TRACE, 3)); return; }
    card(back, box);
    guide_pieces(box).forEach((rect, i) => {
      const a = age - GUIDE_TRACE - i * GUIDE_PIECE;
      if (a < 0) return;
      let img = top;
      if (a < GUIDE_FLASH) img = fe.ov.white || (fe.ov.white = guide_white(top));
      const old = back.push_clip(rect);
      back.blit(img, [0, 0]);
      back.pop_clip(old);
    });
  }
  Object.assign(V, { tv_power_on, guide_age, guide_build });

  // The guide's layer, drawn once while it is open: it does not move, and
  // drawing it took 55 ms a frame on the i7-870 (the page at 15 fps). Drawn
  // again when what it shows changes (the controls, commercial mode, the
  // screen's size, the pad's picture arriving).
  function guide_layer(fe) {
    const g = fe.guide, base = fe.top_layer;
    const key = [g, fe.commercial, base.w, base.h, g && g.pad ? !!PG.image(g.pad.url) : 0];
    const ov = fe.ov;
    if (!ov.layer || ov.layer_key.some((k, i) => k !== key[i])) {
      ov.layer = new Surface(base.w, base.h);
      ov.layer_key = key;
      ov.white = null;
      const [, dx] = dialog_space(ov.layer, s => draw_guide(fe, s));
      if (dx && fe.guide_box) fe.guide_box = [fe.guide_box[0] + dx, fe.guide_box[1], fe.guide_box[2], fe.guide_box[3]];
    }
    return ov.layer;
  }

  // ── The music bar ("NOW PLAYING") ──
  const MUSIC_SECONDS = 5.0, MUSIC_ENTER = 0.45, MUSIC_LEAVE = 0.3, MUSIC_RING = 1.1;
  const MUSIC_HOLD_START = 1.0, MUSIC_HOLD_END = 0.7, MUSIC_SPEED = 34.0, MUSIC_MAX_SECONDS = 16.0;
  // feview.SLOT_SETTLE: the music bar comes in only with the slot free (no window,
  // no notice) for this long: a notice a button sends (the SONAR question's YES:
  // SONAR ON) arrives a moment after the window closes, and the bar does not flash before it.
  const SLOT_SETTLE = 1.0;
  V.MUSIC_LEAVE = MUSIC_LEAVE;
  const MUSIC_NOTE = ["................", "................", "........KKKK....", "........KKKKK...",
    "........K..KKK..", "........K...KK..", "........K.......", "........K.......",
    "........K.......", "........K.......", "....KKK.K.......", "...KKKKKK.......",
    "...KKKKKK.......", "....KKK.........", "................", "................"];
  const ringCache = new Map();
  const ease_out = f => 1 - Math.pow(1 - clamp01(f), 3);

  function ring_color(behind) {
    if (behind < 15) return lerp_color(T.FG, T.PINK, behind / 15);
    if (behind < 110) return lerp_color(T.PINK, T.PURPLE, (behind - 15) / 95);
    if (behind < 230) return lerp_color(T.PURPLE, T.COMMENT, (behind - 110) / 120);
    return T.COMMENT;
  }

  function ring_pixels(r) {
    if (!ringCache.has(r)) {
      const ring = [], inner = r - 2.5;
      for (let py = -r; py < r; py++) for (let px = -r; px < r; px++) {
        const d = Math.hypot(px + 0.5, py + 0.5);
        if (d >= inner && d < r) ring.push([px, py, Math.atan2(py + 0.5, px + 0.5) * (180 / Math.PI)]);
      }
      ringCache.set(r, ring);
    }
    return ringCache.get(r);
  }

  // The notification slot (feview.slot_y): at the bottom, in the safe area, where
  // the notice bar sits (onlinebar); the music and the notices share it, one at a time.
  const slot_y = () => HH() - Math.min(T.SAFE_Y, Math.floor(HH() / 24)) - 24;
  // The bar starts and ends where the notice bar does (onlinebar).
  function music_metrics() {
    const h = 24, r = 12, x0 = Math.min(T.SAFE_X, Math.floor(WW() / 20)), rightFull = WW() - x0, cx = x0 + r, tx = cx + r + 6;
    return [h, r, rightFull, cx, tx, rightFull - 6 - tx];
  }
  const music_right = title => { const [, , rf, , tx] = music_metrics(); return Math.min(rf, tx + Math.max(W.width(title.toUpperCase()) + 1, tiny.width("NOW PLAYING")) + 6 + bar_end(WW())); };
  V.music_seconds = function (title) {
    const travel = W.width(title.toUpperCase()) + 1 - music_metrics()[5];
    if (travel <= 0) return MUSIC_SECONDS;
    return Math.min(MUSIC_MAX_SECONDS, Math.max(MUSIC_SECONDS, MUSIC_ENTER + MUSIC_HOLD_START + travel / MUSIC_SPEED + MUSIC_HOLD_END));
  };

  function draw_music_bar(ui, title, age, y) {
    const seconds = V.music_seconds(title);
    if (age >= seconds + MUSIC_LEAVE) return;
    const [h, r, , cx, tx] = music_metrics();
    const rightFull = music_right(title), fade = bar_end(WW()), aw = rightFull - 6 - tx - fade, cy = y + (h >> 1);
    let sweep, grow;
    if (age < MUSIC_ENTER) { sweep = ease_out(age / 0.2); grow = ease_out((age - 0.15) / 0.3); }
    else if (age >= seconds) { const back = (age - seconds) / MUSIC_LEAVE; grow = 1 - ease_out(back / 0.6); sweep = 1 - ease_out((back - 0.5) / 0.5); }
    else sweep = grow = 1;
    const right = pyround(cx + (rightFull - cx) * grow);
    if (right - cx > 2) {
      bar_box(ui, [cx, y, right - cx, h], fade, 255);
      const clip1 = ui.push_clip([tx, y + 1, Math.max(0, Math.min(aw, right - 2 - tx)), h - 2]);
      tiny.text(ui, "NOW PLAYING", T.PINK, tx, y + 4);
      const img = text_img(title.toUpperCase(), T.FG);
      const travel = img.w - aw;
      let offset = 0;
      if (travel > 0) {
        const room = seconds - MUSIC_ENTER - MUSIC_HOLD_START - MUSIC_HOLD_END;
        offset = Math.min(travel, Math.max(0, age - MUSIC_ENTER - MUSIC_HOLD_START) * Math.max(MUSIC_SPEED, travel / room));
      }
      ui.blit(img, [tx - pyround(offset), y + 11]);
      const left = Math.max(0, seconds - age);
      ui.fill(T.LINE, [tx, y + h - 3, Math.max(0, aw), 1]);
      ui.fill(T.GREEN, [tx, y + h - 3, Math.max(0, pyround(aw * left / seconds)), 1]);
      ui.pop_clip(clip1);
    }
    if (sweep <= 0) return;
    D.circle(ui, T.BG_DEEP, [cx, cy], r);
    const head = ((-90 + 360 * age / MUSIC_RING) % 360 + 360) % 360;
    for (const [px, py, ang] of ring_pixels(r)) {
      if ((((ang + 90) % 360) + 360) % 360 / 360 > sweep) continue;
      ui.fill(sweep < 1 ? T.PINK : ring_color((((head - ang) % 360) + 360) % 360), [cx + px, cy + py, 1, 1]);
    }
    if (sweep < 1) return;
    const glint = (age - MUSIC_ENTER) * 40 - 4;
    MUSIC_NOTE.forEach((line, j) => [...line].forEach((c, i) => {
      if (c !== ".") ui.fill(Math.abs((i + j) / 2 - glint) < 1.2 ? T.FG : T.PINK, [cx - 8 + i, cy - 8 + j, 1, 1]);
    }));
  }

  // A say's bar in the notification slot (onlinebar.toast_of), for the SDK's
  // menu when it shows its own toast.
  function draw_toast(ui, text) {
    onlinebar(ui, toast_of(String(text)), 0, null, 0);
  }

  // ── The systems ribbon ──
  const RIBBON_WIDE = 2.2, RIBBON_STEP = 124;   // (feview.RIBBON_STEP)
  V.RIBBON_FADE = 0.25;

  function spring(fe, name, target, now, omega) {
    omega = omega || 16.0;
    let [x, v, last] = fe.anim[name] || [target, 0, now];
    if (fe.shot) { x = target; v = 0; }
    const t = Math.min(0.1, Math.max(0, now - last));
    let e = x - target;
    const k = Math.exp(-omega * t);
    const e2 = (e + (v + omega * e) * t) * k;
    v = (v - omega * (v + omega * e) * t) * k;
    e = e2;
    if (Math.abs(e) < 0.002 && Math.abs(v) < 0.02) { e = 0; v = 0; }
    fe.anim[name] = [target + e, v, now];
    return target + e;
  }
  V.spring = spring;

  const logo_source = name => { const url = T.logo_url(name); return url ? PG.image(url) : null; };

  function ribbon_icon(fe, cat, name, size) {
    const px = Math.min(56, pyround(size));
    const key = "ricon|" + (name || cat.name.slice(0, 1).toUpperCase()) + "|" + px;
    if (FITTED.has(key)) return FITTED.get(key);
    let img = name ? T.icon(name, 2) : null;
    if (name && !img && !PG.image.failed(T.icon_url((T.IMAGES[name] || name) + ".png")) && !T.ICONS[name]) return null;
    if (!img) img = W.big(cat.name.slice(0, 1).toUpperCase(), 3, W.MARQUEE);
    if (px < 56) {
      const k = px / 56;
      img = transform.smoothscale(img, [Math.max(1, pyround(img.w * k)), Math.max(1, pyround(img.h * k))]);
    }
    return fit_keep(key, img);
  }

  // The systems whose games are recompiled (feview.RECOMP_SYSTEMS): their tile gets the RECOMP tag.
  const RECOMP_SYSTEMS = new Set(["neogeolauncher", "cps2recomp"]);

  function recomp_tag(alpha) {
    const label = "RECOMP";
    const tag = new Surface(tiny.width(label) + 4, 9);
    tag.fill(T.ORANGE);
    D.rect(tag, T.BG_DEEP, [0, 0, tag.w, tag.h], 1);
    tiny.text(tag, label, T.BG_DEEP, 2, 2);
    if (alpha != null) tag.set_alpha(Math.max(alpha, 200));
    return tag;
  }

  const RIBBON_Y = 70, RIBBON_H = 104;
  // The tabs above the tiles (ALL, ARCADE, CONSOLES, COMPUTERS: fe.kinds, the
  // one on now fe.badge): the band grows TABS_PAD and the tiles go down that much.
  const TABS_PAD = 15, TABS_GAP = 16;
  const TAB_ICON_ON = 190, TAB_ICON_OFF = 90;   // (the opacity of the tab on now's flat icon, of the others' coloured one)
  // The flat icon of the tab on now has holes in these colours where they lie
  // inside the drawing (the pad's buttons, the computer's screen); the ones
  // touching the outside (the shoulder buttons, the sticks) stay (feview TAB_HOLES).
  const TAB_HOLES = { pad: "MCGRY", desktop: "D" };
  const tabFlat = new Map();
  function tab_flat_icon(name) {
    if (tabFlat.has(name)) return tabFlat.get(name);
    const rows = T.ICONS[name];
    let img = null;
    if (rows && rows.length) {
      const holes = TAB_HOLES[name] || "";
      const h = rows.length, w = Math.max(...rows.map(r => r.length));
      const at = (x, y) => (y >= 0 && y < h && x >= 0 && x < rows[y].length ? rows[y][x] : ".");
      // (the outside: from the borders, through the empty and the hole colours)
      const out = new Set(), todo = [];
      for (let x = -1; x <= w; x++) todo.push([x, -1], [x, h]);
      for (let y = 0; y < h; y++) todo.push([-1, y], [w, y]);
      while (todo.length) {
        const [x, y] = todo.pop();
        const k = x + "," + y;
        if (out.has(k) || x < -1 || x > w || y < -1 || y > h) continue;
        const ch = at(x, y);
        if (ch !== "." && !holes.includes(ch)) continue;
        out.add(k);
        todo.push([x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]);
      }
      img = new PG.Surface(16, 16);
      rows.forEach((row, y) => [...row].forEach((ch, x) => {
        if (ch !== "." && (!holes.includes(ch) || out.has(x + "," + y))) img.set_at([x, y], T.FG);
      }));
      img.set_alpha(TAB_ICON_ON);
    }
    tabFlat.set(name, img);
    return img;
  }   // (the gap from one tab to the next, the set centred)
  const has_tabs = fe => !!(fe.kinds && fe.kinds.length);
  // The ribbon's geometry (feview.ribbon_geom). Without tabs, the one from
  // before (70, 104; the row at 176). With tabs the band is 119 high and
  // centred; with the row under it, it goes up to y=41 and the row (8 px
  // taller, with more room) goes to 168, the down arrow in the gap between them.
  // row: title, tiles (media), name, state; tile, text and bar (DUEL).
  function ribbon_geom(fe) {
    const two = !!((fe.devices && fe.devices.length) || fe.STRIP_ROW);
    if (!has_tabs(fe)) {
      return { band_y: RIBBON_Y, band_h: RIBBON_H, pad: 0, strip_y: V.STRIP_Y, strip_h: V.STRIP_H,
        row: [3, 11, 3, 9, 10, 3, 10], tabs: false, two };
    }
    const band_h = RIBBON_H + TABS_PAD, strip_y = 168, strip_h = 70;
    return { band_y: two ? strip_y - 8 - band_h : 62, band_h, pad: TABS_PAD, strip_y, strip_h,
      row: [3, 13, 5, 12, 13, 5, 12], tabs: true, two };
  }
  V.ribbon_geom = ribbon_geom;
  const ribbon_box_h = (fe, g) => (g.two ? g.strip_y + g.strip_h - g.band_y : g.band_h);
  // What draw_ribbon and draw_media_strip may touch (with a margin), cut to the screen.
  function ribbon_band(fe) {
    const g = ribbon_geom(fe);
    const y = g.band_y - 4;
    return [0, y, WW(), Math.min(HH(), g.band_y + ribbon_box_h(fe, g) + 4) - y];
  }
  // The down arrow that blinks on the ribbon (to the row under it): with the
  // tabs, in the gap between the band and the row; without them, inside the band.
  function ribbon_arrow(ui, fe, g) {
    if (g.tabs) arrow(ui, WW() >> 1, g.band_y + g.band_h + 2, [0, 1], T.PINK, 3);
    else arrow(ui, WW() >> 1, g.band_y + g.band_h - 7, [0, 1], T.PINK, 4);
  }
  V.ribbon_arrow = ribbon_arrow;

  // The tabs: each one's icon and name, the one on now lit and underlined; the
  // underline goes to the new tab on the ribbon's spring, in whole pixels. With
  // the cursor on them (up), the one on now is pink and the line is thicker.
  function draw_tabs(fe, ui, g) {
    const kinds = fe.kinds, n = kinds.length, y = g.band_y + 6;
    const focus = !!fe.badge_focus;
    const widths = kinds.map(([, label]) => 16 + 3 + tiny.width(label));
    let x0 = Math.floor((WW() - widths.reduce((s, w) => s + w, 0) - TABS_GAP * (n - 1)) / 2);
    const spots = widths.map(w => { const at = x0; x0 += w + TABS_GAP; return [at, w]; });
    const i = Math.max(0, kinds.findIndex(k => k[0] === fe.badge));
    const [x, w] = spots[i];
    const l = pyround(spring(fe, "tab_l", x - 2, fe.abs_now)), r = pyround(spring(fe, "tab_r", x + w + 2, fe.abs_now));
    // (the cursor on the tabs: a background behind the one on now, moving with the underline)
    if (focus) ui.fill(T.LINE, [l - 2, y - 3, Math.max(1, r - l) + 4, 21]);
    kinds.forEach(([kind, label, icon], i) => {
      const on = kind === fe.badge;
      const [x] = spots[i];
      // (the one on now: the flat icon with its holes; the others, the coloured one faded)
      let img = on ? tab_flat_icon(icon) : null;
      if (!img) {
        img = T.icon(icon, 1);
        if (img && !on) { img = img.copy(); img.set_alpha(TAB_ICON_OFF); }
      }
      if (img) ui.blit(img, [x, y]);
      tiny.text(ui, label, on ? (focus ? T.PINK : T.YELLOW) : T.COMMENT, x + 19, y + 6);
    });
    ui.fill(T.PINK, [l, y + 18, Math.max(1, r - l), focus ? 2 : 1]);
  }

  function draw_ribbon(fe, ui, now) {
    const g = ribbon_geom(fe);
    let bandY = g.band_y;
    const boxH = ribbon_box_h(fe, g);
    W.block(ui, [0, bandY, WW(), boxH], T.BG_DEEP, null);
    D.line(ui, T.PINK, [0, bandY], [WW(), bandY]);
    D.line(ui, T.PINK, [0, bandY + boxH - 1], [WW(), bandY + boxH - 1]);
    if (g.tabs) draw_tabs(fe, ui, g);
    else tiny.centered(ui, "GAME LIST", T.COMMENT, WW() >> 1, bandY + 7);
    bandY += g.pad;      // (the tiles, the name and the number go down with the tabs)
    const n = fe.cats.length;
    const pick = fe.pick || 0;
    const catPos = fe.cat_pos == null ? fe.cat : fe.cat_pos;
    const pos = spring(fe, "ribbon", catPos, fe.abs_now);
    const moving = pos !== catPos;   // (the spring gives the target itself once it rests)
    const base = Math.floor(pos);
    const tiles = [];
    for (let k = -3; k < 5; k++) {
      const d = base + k - pos;
      if (Math.abs(d) > 2.6 || (n < 2 && Math.abs(d) > 0.5)) continue;
      const idx = fe.cat + pick + pyround(base + k - catPos);
      if (idx >= 0 && idx < n) tiles.push([Math.abs(d), d, idx]);   // (the ribbon has ends: nothing past them)
    }
    const badges = [];
    tiles.sort((a, b) => b[0] - a[0] || b[1] - a[1]);
    for (const [dist, d, idx] of tiles) {
      const c = fe.cats[idx];
      const sf = 32 + 24 / (1 + 2 * dist * dist);
      const on = dist < 0.5;
      const src = logo_source(c.logo || c.name);
      let wf = sf;
      if (src) wf = Math.max(sf, Math.min(RIBBON_WIDE * sf, 0.45 * sf * src.w / src.h / 0.8));
      const cx = WW() / 2 + d * RIBBON_STEP, cy = bandY + 48;
      const x = pyround(cx - wf / 2), y = pyround(cy - sf / 2);
      const w = pyround(cx + wf / 2) - x, size = pyround(cy + sf / 2) - y;
      tile_frame(ui, [x, y, w, size], on, now);
      const lit = Math.max(0, 1 - dist);
      D.rect(ui, lerp_color(T.LINE, T.PINK, lit), [x, y, w, size], on ? 2 : 1);
      const name = c.icon;
      const alpha = dist > 0.05 ? pyround(255 - 145 * Math.min(1, dist)) : null;
      // In motion the sizes in between shrink from the logo at the middle tile's
      // size (the one at rest is exact, from the logo itself, as feview's).
      let big = null;
      if (src && moving) {
        const wbig = Math.max(56, Math.min(RIBBON_WIDE * 56, 0.45 * 56 * src.w / src.h / 0.8));
        big = system_logo(fe, c.logo || c.name, pyround(wbig * 0.8), pyround(56 * 0.8));
      }
      const logo = src ? system_logo(fe, c.logo || c.name, pyround(wf * 0.8), pyround(sf * 0.8), big) : null;
      if (logo) {
        let l = logo;
        if (alpha != null) { l = logo.copy(); l.set_alpha(alpha); }
        ui.blit(l, [pyround(cx - l.w / 2), pyround(cy - l.h / 2)]);
        let badge = name ? T.icon(name, 1) : null;
        let right = x + w - 2;
        if (badge) {
          if (alpha != null) { badge = badge.copy(); badge.set_alpha(Math.max(alpha, 200)); }
          const bx = x + w - pyround(badge.w * 0.65);
          badges.push([badge, [bx, y + size - pyround(badge.h * 0.65)]]);
          right = bx - 1;
        }
        if (c.recomp || RECOMP_SYSTEMS.has(c.key)) {
          const tag = recomp_tag(alpha);
          badges.push([tag, [right - tag.w, y + size - 5]]);
        }
        continue;
      }
      let icon = ribbon_icon(fe, c, name, sf);
      if (!icon) continue;
      if (alpha != null) { icon = icon.copy(); icon.set_alpha(alpha); }
      ui.blit(icon, [pyround(cx - icon.w / 2), pyround(cy - icon.h / 2)]);
      if (c.recomp || RECOMP_SYSTEMS.has(c.key)) {
        const tag = recomp_tag(alpha);
        badges.push([tag, [x + w - 2 - tag.w, y + size - 5]]);
      }
    }
    for (const [badge, at] of badges) ui.blit(badge, at);
    const c = fe.cats[(((fe.cat + pick) % n) + n) % n];
    let countY = bandY + 84;
    if (!logo_source(c.logo || c.name)) {
      const label = fit(c.name, WW() - 20);
      ui.blit(W.big(label, 1, W.LABEL), [(WW() - W.width(label)) >> 1, bandY + 80]);
      countY = bandY + 93;
    }
    let shown = c.count;
    if (shown == null && !pick) shown = fe.rows.filter(r => r[0] && !isGroupItem(r[2])).length;
    if (shown != null) tiny.centered(ui, shown + " GAMES", T.CYAN, WW() >> 1, countY);
  }

  // ── The game's "+" page ──
  const PAGE_SLIDE = 0.16, ROW_GAP = 0.08, ROW_REVEAL = 0.16, LABEL_FLASH = 0.06, PRESS_GAP = 0.12;
  const TV_START = 0.06, TV_GAP = 0.14, TV_ON = 0.34, STAR_GAP = 0.11, LINE_GAP = 0.07, SETTLED = 1e9;
  const FLAT = 0.62, LIFT = 4;
  V.PAGE_SLIDE = PAGE_SLIDE;
  const fx_age = (fx, delay) => (!fx ? SETTLED : fx[0] - fx[1] - (delay || 0));

  function marquee(ui, s, color, x, y, w, now) {
    s = String(s).toUpperCase();
    const full = W.width(s);
    if (full <= w) { W.text(ui, s, color, x, y); return; }
    const travel = full - w, run = travel / MARQUEE_SPEED;
    const t = now % (2 * MARQUEE_HOLD + run);
    if (t < MARQUEE_HOLD) { W.text(ui, fit(s, w - W.width("...")) + "...", color, x, y); return; }
    const offset = Math.min(travel, (t - MARQUEE_HOLD) * MARQUEE_SPEED);
    const clip2 = ui.push_clip([x, y - 2, w, 12]);
    W.text(ui, s, color, x - pyround(offset), y);
    ui.pop_clip(clip2);
  }

  function more_rows(ui, rows, x, y, right, lw, now, small, fx) {
    const span = right - x - lw;
    let n = 0;
    for (const [label, value] of rows) {
      if (!value) continue;
      const age = fx_age(fx, 0.05 + n * ROW_GAP);
      n++;
      if (age >= 0) {
        const color = age < LABEL_FLASH ? T.PINK : T.COMMENT;
        if (T.VERTICAL || small) tiny.text(ui, label, color, x, y + 2); else W.text(ui, label, color, x, y);
        const reveal = clamp01((age - 0.03) / ROW_REVEAL);
        if (reveal >= 1) marquee(ui, String(value), T.FG, x + lw, y, span, now);
        else if (reveal > 0) {
          const shown = Math.min(span, Math.ceil(reveal * Math.min(W.width(String(value).toUpperCase()), span) / 4) * 4);
          const clip3 = ui.push_clip([x + lw, y - 2, shown, 14]);
          marquee(ui, String(value), T.FG, x + lw, y, span, now);
          ui.pop_clip(clip3);
          ui.fill(T.FG, [x + lw + shown, y, 4, 8]);
        }
      }
      y += small ? 11 : 13;
    }
    return y;
  }

  function tv_on(surf, img, x, y, w, h, age) {
    if (!img || age < 0) return;
    if (age >= TV_ON) { blit_center(surf, img, x, y, w, h); return; }
    const p = age / TV_ON;
    const iw = img.w, ih = img.h, cx = x + (w >> 1), cy = y + (h >> 1);
    if (p < 0.22) surf.fill([255, 255, 255], [cx - 1, cy - 1, 3, 3]);
    else if (p < 0.52) {
      const length = Math.max(4, pyround(iw * out_cubic((p - 0.22) / 0.30) / 4) * 4);
      surf.fill([255, 255, 255], [cx - (length >> 1), cy - 1, length, 3]);
    } else {
      const q = out_cubic((p - 0.52) / 0.48);
      const rows = Math.max(3, pyround(ih * q));
      const squashed = transform.scale(img, [iw, rows]);
      const v = pyround(190 * Math.pow(1 - q, 2));
      squashed.ctx.save(); squashed.ctx.globalCompositeOperation = "lighter";
      squashed.ctx.fillStyle = "rgb(" + v + "," + v + "," + v + ")"; squashed.ctx.fillRect(0, 0, iw, rows); squashed.ctx.restore();
      surf.blit(squashed, [cx - (iw >> 1), cy - (rows >> 1)]);
    }
  }

  function tv_border(age, color) {
    const done = age - TV_ON;
    if (done < 0) return null;
    return done < 0.04 || (done >= 0.08 && done < 0.12) ? T.FG : color;
  }

  const shade = (color, k) => (k < 1 ? color.map(c => Math.trunc(c * k)) : color.map(c => Math.min(255, Math.trunc(c + (255 - c) * (k - 1)))));
  V.shade = shade;
  const ellipse = (ui, color, cx, cy, rx, ry, width) => D.ellipse(ui, color, [cx - rx, cy - ry, 2 * rx, 2 * ry], width || 0);


  // The concave top of an arcade button, in a 3D simulation (feview.py's
  // bowl_top): a bowl seen by the guide's camera, the drawing flat on it.
  // ART = [key, color => Surface seen from above]. Kept as [w, h, rgba] per (r, color, drawing).
  const BOWL_CACHE = new Map(), BOWL_DEPTH = 0.15, BOWL_LIGHT = [-0.45, 0.55, 0.70], BOWL_SAMPLES = 3;
  function bowl_top(r, color, art) {
    const key = r + "|" + color.join(",") + "|" + (art ? art[0] : "");
    let top = BOWL_CACHE.get(key);
    if (top) return top;
    const sin_e = FLAT, cos_e = Math.sqrt(1 - sin_e * sin_e);
    const ry = pyround(r * FLAT), depth = BOWL_DEPTH * r;
    let [lx, ly, lz] = BOWL_LIGHT;
    const ln = Math.sqrt(lx * lx + ly * ly + lz * lz);
    lx /= ln; ly /= ln; lz /= ln;
    const amb = 0.45, dif = 0.75, flat = amb + dif * lz;
    const ink = shade(color, 0.3);
    let mask = null, tw = 0, th = 0;
    if (art) {
      const tex = art[1](ink);
      tw = tex.w; th = tex.h;
      const d = tex.ctx.getImageData(0, 0, tw, th).data;
      mask = new Uint8Array(tw * th);
      for (let i = 0; i < tw * th; i++) mask[i] = d[i * 4 + 3] > 127 ? 1 : 0;
    }
    const hit = (sx, sy) => {
      const y0 = -sy * sin_e, z0 = -sy * cos_e;
      let t = -2.0 * r, y = 0, z = 0;
      while (t < 2.0 * r) {
        y = y0 + t * cos_e; z = z0 - t * sin_e;
        const rho = (sx * sx + y * y) / (r * r);
        if (rho <= 1 && z <= -depth * (1 - rho)) break;
        t += 0.25;
      }
      return [y, z];
    };
    const yc = hit(0.0, 0.0)[0];
    const w = 2 * r + 1, h = 2 * ry + 3, n = BOWL_SAMPLES;
    const px_ = new Uint8ClampedArray(w * h * 4);
    for (let py = 0; py < h; py++) {
      for (let px = 0; px < w; px++) {
        let a0 = 0.0, a1 = 0.0, a2 = 0.0, hits = 0;
        for (let i = 0; i < n; i++) {
          for (let j = 0; j < n; j++) {
            const sx = px - r + (i + 0.5) / n - 0.5, sy = py - ry + (j + 0.5) / n - 0.5;
            if ((sx / r) ** 2 + (sy / (r * sin_e)) ** 2 > 1) continue;
            const [y] = hit(sx, sy);
            const nx = -2 * depth * sx / (r * r), ny = -2 * depth * y / (r * r);
            const nn = Math.sqrt(nx * nx + ny * ny + 1);
            const k = (amb + dif * Math.max(0.0, (nx * lx + ny * ly + lz) / nn)) / flat;
            let c = color;
            if (mask) {
              const tx = Math.trunc(tw / 2 + sx), ty = Math.trunc(th / 2 - (y - yc));
              if (tx >= 0 && tx < tw && ty >= 0 && ty < th && mask[ty * tw + tx]) c = ink;
            }
            if (k !== 1) c = shade(c, k);
            a0 += c[0]; a1 += c[1]; a2 += c[2]; hits++;
          }
        }
        if (hits) {
          const o = (py * w + px) * 4;
          px_[o] = pyround(a0 / hits); px_[o + 1] = pyround(a1 / hits); px_[o + 2] = pyround(a2 / hits);
          px_[o + 3] = pyround(255 * hits / (n * n));
        }
      }
    }
    top = [w, h, px_];
    BOWL_CACHE.set(key, top);
    return top;
  }

  // The bowl over the button's top at (cx, cy), blended the way pygame blits
  // a per-pixel alpha picture (the canvas would round the edges differently).
  function dish(ui, cx, cy, r, color, art) {
    const [w, h, src] = bowl_top(r, color, art);
    const x0 = cx - r, y0 = cy - pyround(r * FLAT);
    const img = ui.ctx.getImageData(x0, y0, w, h), d = img.data;
    for (let i = 0; i < w * h * 4; i += 4) {
      const sA = src[i + 3];
      if (!sA) continue;
      const dA = d[i + 3];
      for (let k = 0; k < 3; k++) d[i + k] = dA ? ((((src[i + k] - d[i + k]) * sA + src[i + k]) >> 8) + d[i + k]) : src[i + k];
      d[i + 3] = sA + dA - Math.floor(sA * dA / 255);
    }
    ui.ctx.putImageData(img, x0, y0);
    if (ui.track) ui.mark(x0, y0, w, h);
  }

  function button3d(ui, cx, cy, r, color, lift, concave, art) {
    lift = lift == null ? LIFT : lift;
    const ry = pyround(r * FLAT);
    ellipse(ui, [0x10, 0x10, 0x16], cx, cy + lift + 1, r + 4, ry + 3);
    ellipse(ui, T.LINE, cx, cy + lift + 1, r + 4, ry + 3, 1);
    ellipse(ui, shade(color, 0.35), cx, cy + lift, r, ry);
    ui.fill(shade(color, 0.5), [cx - r, cy, 2 * r, lift]);
    D.line(ui, shade(color, 0.7), [cx - r + 2, cy + 1], [cx - r + 2, cy + lift]);
    ellipse(ui, color, cx, cy, r, ry);
    if (concave) dish(ui, cx, cy, r, color, art);
    else ellipse(ui, shade(color, 1.35), cx - Math.floor(r / 3), cy - Math.floor(ry / 3), r >> 1, Math.max(1, Math.floor(ry / 3)));
    ellipse(ui, shade(color, 0.6), cx, cy, r, ry, 1);
  }
  V.button3d = button3d;

  // The Arcade Database's named colours (pygame.Color) that the buttons use.
  const NAMED = { red: [255, 0, 0], green: [0, 255, 0], blue: [0, 0, 255], yellow: [255, 255, 0], white: [255, 255, 255],
    black: [0, 0, 0], orange: [255, 165, 0], purple: [160, 32, 240], pink: [255, 192, 203], gray: [190, 190, 190],
    grey: [190, 190, 190], cyan: [0, 255, 255], magenta: [255, 0, 255], brown: [165, 42, 42] };
  function namedColor(s) {
    s = String(s || "").toLowerCase().trim();
    if (NAMED[s]) return NAMED[s];
    const m = /^#?([0-9a-f]{6})$/.exec(s);
    return m ? [parseInt(m[1].slice(0, 2), 16), parseInt(m[1].slice(2, 4), 16), parseInt(m[1].slice(4), 16)] : null;
  }

  function draw_button_panel(ui, cells, x, y, w, fx) {
    const r = 8, step = 21, ry = pyround(r * FLAT);
    const bx0 = x + ((w - 2 * step) >> 1), by0 = y + 22;
    const order = cells.filter(Boolean).map(c => c.button).sort((a, b) => a - b);
    cells.forEach((cell, i) => {
      const col = i % 3, row = Math.floor(i / 3);
      const cx = bx0 + col * step, cy = by0 + row * 22 - (col === 1 ? 2 : 0);
      let color = T.LINE, age = SETTLED;
      if (cell) {
        color = cell.color ? namedColor(cell.color) || T.PURPLE : T.PURPLE;
        age = fx_age(fx, 0.12 + order.indexOf(cell.button) * PRESS_GAP);
        if (age < 0) color = T.LINE;
        else if (age < 0.04) color = [255, 255, 255];
      }
      if (cell && age >= 0 && age < 0.09) button3d(ui, cx, cy + 3, r, color, 1);
      else button3d(ui, cx, cy, r, color);
      if (!cell || age < 0.09) return;
      const text = tiny.fit(String(cell.label || cell.button).toUpperCase(), 70);
      const tw = tiny.width(text);
      const tx = [cx + 3 - tw, cx - (tw >> 1), cx - 3][col];
      const top = cy - ry - 3, bottom = cy + LIFT + ry + 4;
      const out = col === 1 ? 8 : 0;
      let ty, y0, y1, d;
      if (row === 0) { ty = by0 - 16 - out; y0 = by0 - 9 - out; y1 = top; d = [0, 1]; }
      else { ty = bottom + 9 + out; y0 = bottom + 7 + out; y1 = bottom; d = [0, -1]; }
      const reveal = clamp01((age - 0.09) / 0.16);
      if (reveal >= 1) tiny.text(ui, text, T.FG, tx, ty);
      else {
        const clip4 = ui.push_clip([tx, ty - 1, Math.min(tw + 1, Math.ceil(reveal * tw / 3) * 3), 9]);
        tiny.text(ui, text, T.FG, tx, ty);
        ui.pop_clip(clip4);
      }
      D.line(ui, T.COMMENT, [cx, y0], [cx, y1 - d[1] * 2]);
      arrow(ui, cx, y1, d, T.COMMENT, 2);
    });
    return 78;
  }

  function stars5(surf, x, y, rate, r, fx) {
    const n = Math.max(0, Math.min(5, rate / 20));
    for (let i = 0; i < 5; i++) {
      const cx = x + r + i * (2 * r + 4);
      star(surf, cx, y + r, T.LINE, r);
      const age = fx_age(fx, 0.2 + i * STAR_GAP);
      if (age < 0) continue;
      const color = age < 0.05 ? [255, 255, 255] : T.YELLOW;
      if (n >= i + 1) star(surf, cx, y + r, color, r);
      else if (n > i) {
        const half = new Surface(2 * r + 2, 2 * r + 2);
        star(half, r + 1, r + 1, color, r);
        surf.blit(half, [cx - r - 1, y - 1], [0, 0, r + 1, 2 * r + 2]);
      }
    }
  }

  function text_box(fe, ui, box, parts, empty, fx, delay, scroll) {
    const [x, y, w, h] = box;
    W.block(ui, box, T.BG_DEEP, null);
    D.rect(ui, T.LINE, box, 1);
    const lines = [];
    for (const [color, text] of parts.length ? parts : [[T.FG, empty]]) {
      for (const para of String(text).split("\n")) {
        (para.trim() ? W.wrap(para, w - 20) : [""]).forEach(line => lines.push([color, line]));
      }
    }
    const shown = Math.max(1, Math.floor((h - 8) / 11) - 1);
    const top = Math.min(scroll == null ? fe.ov.scroll || 0 : scroll, Math.max(0, lines.length - shown));
    if (scroll == null) fe.ov.scroll = top;
    lines.slice(top, top + shown).forEach(([color, line], i) => {
      const age = fx_age(fx, (delay == null ? 0.2 : delay) + i * LINE_GAP);
      if (age < 0) return;
      W.text(ui, line, color === T.PINK && age < 0.08 ? T.FG : color, x + 6, y + 5 + i * 11);
    });
    if (lines.length > shown) {
      const lit = fx && fx[0] - (fe.ov.scroll_t || -9) < 0.25;
      W.scrollbar(ui, x + w - 7, y + 4, h - 8, top, shown, lines.length, lit ? T.FG : null);
    }
  }

  function page_arrow(ui, now, side) {
    if (!blink_on(now)) return;
    arrow(ui, side > 0 ? WW() - 5 : 5, HH() >> 1, [side, 0], T.PINK, 5);
  }

  function more_page(fe, ui, now, page, fx, scroll, arrows) {
    if (arrows === undefined) arrows = true;
    const g = fe.ov.game;
    const data = fe.ov.data || {};
    const info = data.info || {};
    page_frame(ui, fit(short_title(g), page_room()) || "Game");
    const y0 = 34;
    const lw = T.VERTICAL ? 34 : 62;
    const right = SX() + SW() - 8;
    if (page === 0) {
      const [bw, bh] = T.VERTICAL ? [60, 82] : [84, 122];
      W.block(ui, [SX(), y0, bw, bh], T.BG_DEEP, T.PURPLE);
      const cover = fx_age(fx, TV_START);
      tv_on(ui, image(fe, V.media(fe, g, "box") || V.media(fe, g, "snap"), bw - 6, bh - 6, "fit") || staticNoise(fe, bw - 6, bh - 6),
        SX(), y0, bw, bh, cover);
      const border = tv_border(cover, T.PINK);
      if (border) D.rect(ui, border, [SX(), y0, bw, bh], 2);
      const x = SX() + bw + 10;
      let y = more_rows(ui, [
        ["YEAR", [info.year || g.Year, info.manufacturer || g.Manufacturer].filter(Boolean).join(" ")],
        ["GENRE", info.genre || g.Category], ["PLAYERS", info.nplayers || g.Players],
        ["CONTROL", info.input_controls || g.Control]], x, y0 + 2, right, lw, now, false, fx);
      const cells = data.panel || [];
      if (cells.length) y += 2 + draw_button_panel(ui, cells, x, y + 2, Math.min(right - x, 180), fx);
      const ty = Math.max(y0 + bh, y) + 8;
      const box = [SX(), ty, right - SX(), HH() - 12 - ty];
      if (fe.ov.loading) {
        W.block(ui, box, T.BG_DEEP, null);
        W.glow(ui, [box[0] + 2, box[1] + 2, box[2] - 4, box[3] - 4], { now });
        W.centered(ui, "LOOKING IT UP...", T.CYAN, ty + (box[3] >> 1) - 4);
      } else {
        const empty = data.arcade ? "Not in the Arcade Database." : "No information yet. Tab > Scrape this game brings it.";
        text_box(fe, ui, box, data.description ? [[T.FG, data.description]] : [], empty, fx, 0.2, scroll);
      }
      if (arrows) page_arrow(ui, now, 1);
      return;
    }
    let yy = y0;
    const pics = ["snap", "marquee", "box", "logo"].map(k => V.media(fe, g, k)).filter(Boolean).slice(0, 3);
    const ph = T.VERTICAL ? 44 : 50;
    if (pics.length) {
      const pw = Math.floor((right - SX() - 6 * (pics.length - 1)) / pics.length);
      pics.forEach((url, i) => {
        const px = SX() + i * (pw + 6);
        W.block(ui, [px, yy, pw, ph], T.BG_DEEP, null);
        tv_on(ui, image(fe, url, pw - 4, ph - 4, "fit"), px, yy, pw, ph, fx_age(fx, TV_START + i * TV_GAP));
        D.rect(ui, T.LINE, [px, yy, pw, ph], 1);
      });
      yy += ph + 8;
    }
    const parent = g.CloneOf;
    let y = more_rows(ui, [
      ["MAKER", info.manufacturer || g.Manufacturer], ["SERIES", info.serie || g.Series],
      ["SCREEN", [info.screen_resolution, info.screen_orientation].filter(Boolean).join(", ")],
      ["STATUS", info.status || g.Status], ["LANGUAGE", info.languages],
      ["SET", g.Name + (parent ? " (clone of " + parent + ")" : "")]], SX(), yy, right, 40, now, true, fx);
    if (info.rate) { tiny.text(ui, "RATING", T.COMMENT, SX(), y + 3); stars5(ui, SX() + 40, y, parseFloat(info.rate), 4, fx); y += 11; }
    const parts = [];
    for (const [title, body] of data.sections || []) parts.push([T.PINK, title.toUpperCase()], [T.FG, body]);
    const ty = y + 6;
    if (HH() - 12 - ty >= 30) text_box(fe, ui, [SX(), ty, right - SX(), HH() - 12 - ty], parts, "Nothing more about this game.", fx, 0.95, scroll);
    const source = String(info.history_copyright_short || "").toUpperCase();
    if (source) tiny.text(ui, tiny.fit(source, SW() - 20), T.COMMENT, right - 4, HH() - 9, true);
    if (arrows) page_arrow(ui, now, -1);
  }

  function draw_more(fe, ui, now) {
    const ov = fe.ov;
    const page = ov.page || 0;
    const clock = fe.abs_now;
    if (fe.shot) return more_page(fe, ui, now, page, null);
    const fx = [clock, ov.pt != null ? ov.pt : ov.t0];
    const slide = ov.slide;
    if (!slide || clock - slide[2] >= PAGE_SLIDE) return more_page(fe, ui, now, page, fx);
    const [src, dst, t0, srcScroll] = slide;
    const old = new Surface(WW(), HH()), neu = new Surface(WW(), HH());
    more_page(fe, old, now, src, null, srcScroll, false);
    more_page(fe, neu, now, dst, fx, undefined, false);
    const p = (clock - t0) / PAGE_SLIDE;
    const d = pyround(WW() * out_cubic(p) / 8) * 8;
    const sg = dst > src ? 1 : -1;
    ui.blit(neu, [0, 0], [0, 0, WW(), 31]);
    const clip5 = ui.push_clip([0, 31, WW(), HH() - 31]);
    ui.blit(old, [-sg * d, 0]);
    ui.blit(neu, [sg * (WW() - d), 0]);
    ui.pop_clip(clip5);
    const nudge = pyround(3 * (1 - clamp01(p / 0.6)));
    arrow(ui, src < dst ? WW() - 5 + nudge : 5 - nudge, HH() >> 1, [src < dst ? 1 : -1, 0], T.PINK, 5);
  }

  // ── The controls guide (when the frontend opens) ──
  function menu_icon(s, cx, cy, c) { for (const dy of [-4, 0, 4]) s.fill(c, [cx - 5, cy + dy - 1, 11, 2]); }
  function back_icon(s, cx, cy, c) { D.polygon(s, c, [[cx - 6, cy], [cx - 1, cy - 5], [cx - 1, cy + 5]]); s.fill(c, [cx - 1, cy - 2, 7, 4]); }
  function chevrons(s, cx, cy, c, up) {
    const sg = up ? -1 : 1;
    for (const k of [0, 1]) {
      const tip = cy + sg * (3 - 5 * k);
      D.polygon(s, c, [[cx - 5, tip - 4 * sg], [cx, tip + sg], [cx + 5, tip - 4 * sg], [cx + 5, tip - 2 * sg], [cx, tip + 3 * sg], [cx - 5, tip - 2 * sg]]);
    }
  }
  function funnel(s, cx, cy, c) { D.polygon(s, c, [[cx - 6, cy - 5], [cx + 6, cy - 5], [cx + 1, cy + 1], [cx + 1, cy + 6], [cx - 1, cy + 6], [cx - 1, cy + 1]]); }
  function view_icon(s, cx, cy, c) { for (const dx of [-4, 1]) for (const dy of [-4, 1]) s.fill(c, [cx + dx, cy + dy, 4, 4]); }
  const options_icon = menu_icon;
  const FUNCTION_NAMES = { up: "GAMES UP", down: "GAMES DOWN", left: "LIST LEFT", right: "LIST RIGHT", b1: "SELECT", b2: "BACK",
    b3: "PAGE UP", b6: "PAGE DOWN", b4: "FAVOURITE", b5: "FILTER", start: "VIEW MODE", tab: "GAME OPTIONS" };
  const FUNCTION_STYLE = {
    up: [T.CYAN, (s, x, y, c) => arrow(s, x, y, [0, -1], c, 6)], down: [T.CYAN, (s, x, y, c) => arrow(s, x, y, [0, 1], c, 6)],
    left: [T.PINK, (s, x, y, c) => arrow(s, x, y, [-1, 0], c, 6)], right: [T.PINK, (s, x, y, c) => arrow(s, x, y, [1, 0], c, 6)],
    b1: [T.GREEN, menu_icon], b2: [T.RED, back_icon], b3: [T.CYAN, (s, x, y, c) => chevrons(s, x, y, c, true)],
    b6: [T.CYAN, (s, x, y, c) => chevrons(s, x, y, c, false)], b4: [T.YELLOW, (s, x, y, c) => star(s, x, y + 1, c)],
    b5: [T.PURPLE, funnel], start: [T.ORANGE, view_icon], tab: [T.PINK, options_icon] };
  const STICK_NAMES = { up: "GAMES", down: "GAMES", left: "GAME LIST", right: "GAME LIST" };
  const PANEL_COUNT = { 6: 6, 4: 4, 3: 3, 2: 2, "2v": 2, 1: 1 };

  function panel_slots(layout, where, buttons, step, row) {
    row = row || 32;
    const slots = {};
    for (const b of buttons) {
      const n = parseInt(b.slice(1), 10);
      if (layout === "6") {
        const i = where[n - 1] - 1, col = i % 3, line = Math.floor(i / 3);
        slots[b] = [(col - 1) * step, line * row, col === 1 ? 3 : 0, line ? "down" : "up", col - 1];
      } else if (layout === "2v") slots[b] = [0, (n - 1) * row, 0, n > 1 ? "down" : "up", 0];
      else {
        const count = PANEL_COUNT[layout], i = n - 1;
        slots[b] = [pyround((i - (count - 1) / 2) * step), 16, i > 0 && i < count - 1 ? 3 : 0, i % 2 ? "down" : "up", 0];
      }
    }
    return slots;
  }

  function stick_parts(pad) {
    const parts = [];
    for (const d of ["up", "down", "left", "right"]) {
      const f = pad[d];
      if (f) parts.push([d, f, f === d ? STICK_NAMES[f] : FUNCTION_NAMES[f], FUNCTION_STYLE[f][0]]);
    }
    const widths = {};
    parts.forEach(([d, , label]) => { widths[d] = tiny.width(label); });
    const hold = ["up", "down"].includes(pad.down) || ["up", "down"].includes(pad.up);
    const side = Math.max(35, (widths.up || 0) >> 1, (widths.down || 0) >> 1, ...(hold ? [tiny.width("3S: LETTER BY LETTER") >> 1] : []));
    const left = -Math.max(side, 19 + (widths.left || 0)), right = Math.max(side, 19 + (widths.right || 0));
    const top = "up" in widths ? -44 : -35, bottom = hold ? 61 : ("down" in widths ? 45 : 35);
    return [parts, hold, [left, top, right, bottom]];
  }

  function button_parts(layout, where, pad, buttons, step, r, row) {
    step = step || 30; r = r || 12;
    const ry = pyround(r * FLAT);
    const slots = panel_slots(layout, where, buttons, step, row);
    const middle = {};
    for (const b in slots) { const [, dy, , , align] = slots[b]; if (layout === "6" && align === 0) middle[dy] = tiny.width(b.slice(1) + " " + FUNCTION_NAMES[pad[b]]); }
    const parts = [], xs = [], ys = [];
    for (const b of buttons) {
      const [dx, dy, raised, side, align] = slots[b];
      const cy = dy - raised;
      const text = b.slice(1) + " " + FUNCTION_NAMES[pad[b]];
      const w = tiny.width(text);
      const mid = ((middle[dy] || 0) >> 1) + 4;
      const tx = { "-1": Math.min(dx + 3, dx + step - mid) - w, 0: dx - (w >> 1), 1: Math.max(dx - 3, dx - step + mid) }[align];
      const ty = side === "up" ? dy - 30 : cy + LIFT + ry + 18;
      parts.push([b, pad[b], dx, cy, text, tx, ty, side]);
      xs.push(dx - r - 4, dx + r + 4, tx, tx + w);
      ys.push(cy - ry - 4, cy + LIFT + ry + 4, ty, ty + 5);
    }
    return [parts, parts.length ? [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] : [0, 0, 0, 0]];
  }

  function dpad(ui, cx, cy) {
    for (const [grow, color] of [[2, [0x10, 0x10, 0x16]], [0, [0x3C, 0x3E, 0x48]]]) {
      roundFill(ui, color, [cx - 7 - grow, cy - 20 - grow, 14 + 2 * grow, 40 + 2 * grow], 3);
      roundFill(ui, color, [cx - 20 - grow, cy - 7 - grow, 40 + 2 * grow, 14 + 2 * grow], 3);
    }
    for (const d of [[0, -1], [0, 1], [-1, 0], [1, 0]]) arrow(ui, cx + d[0] * 14, cy + d[1] * 14, d, [0x22, 0x23, 0x2A], 4);
    D.circle(ui, [0x30, 0x32, 0x3A], [cx, cy], 5);
  }
  function roundFill(ui, color, rect, r) {
    prect(ui, color, rect.map(Math.trunc), r);
  }

  // The joypad (the fepads drawing, made by the backend) with each function's name beside it.
  function joypad_labels(fe, g, joy, limit) {
    const pos = (g.pad && g.pad.pos) || {};
    const c = 90;
    const img = g.pad ? PG.image(g.pad.url) : null;
    let box = [0, 0, 180, 180];
    if (img) {
      if (!g._box) { const b = img.get_bounding_rect(); g._box = b[2] ? b : box; }
      box = g._box;
    }
    const top = box[1] - c, bottom = box[1] + box[3] - c, bl = box[0], br = box[0] + box[2];
    const sides = { "-1": [], 1: [] }, above = [], below = [];
    for (const role in pos) {
      const f = joy[role];
      if (!f) continue;
      const [x, y, r] = pos[role];
      const item = [FUNCTION_NAMES[f], FUNCTION_STYLE[f][0], tiny.width(FUNCTION_NAMES[f]), x - c, y - c, r];
      if (Math.abs(x - c) < (r >> 1)) (y < c ? above : below).push(item);
      else sides[x < c ? "-1" : 1].push(item);
    }
    const fits = (group, item) => {
      for (let level = 0; level < 3; level++) {
        if (group.filter(o => o[6] === level).every(o => Math.abs(o[3] - item[3]) * 2 >= o[2] + item[2] + 6)) return level;
      }
      return null;
    };
    for (const group of [above, below]) for (const item of group.slice()) item.push(fits(group.filter(o => o.length > 6), item) || 0);
    const width = () => {
      const cols = ["-1", 1].map(s => Math.max(0, ...sides[s].map(o => o[2])));
      const xs = [bl - c - (cols[0] ? cols[0] + 5 : 0), br - c + (cols[1] ? cols[1] + 5 : 0)];
      for (const o of above.concat(below)) xs.push(o[3] - (o[2] >> 1), o[3] + o[2] - (o[2] >> 1));
      return Math.max(...xs) - Math.min(...xs);
    };
    while (width() > limit) {
      const side = ["-1", 1].reduce((a, s) => (Math.max(0, ...sides[s].map(o => o[2])) > Math.max(0, ...sides[a].map(o => o[2])) ? s : a), "-1");
      if (!sides[side].length) break;
      let moved = false;
      for (const [pick, group] of [["min", above], ["max", below]]) {
        const item = sides[side].reduce((a, o) => (pick === "min" ? (o[4] < a[4] ? o : a) : (o[4] > a[4] ? o : a)));
        const level = fits(group, item);
        if (level !== null) { sides[side].splice(sides[side].indexOf(item), 1); group.push(item.concat([level])); moved = true; break; }
      }
      if (!moved) break;
    }
    const labels = [];
    for (const [text, color, w, bx, by, r, level] of above) {
      const ty = top - 8 - 7 * level;
      labels.push([text, color, bx - (w >> 1), ty, [bx, by - pyround(r * FLAT) - 2], [bx, ty + 6]]);
    }
    for (const [text, color, w, bx, by, r, level] of below) {
      const ty = bottom + 3 + 7 * level;
      labels.push([text, color, bx - (w >> 1), ty, [bx, by + pyround(r * FLAT) + LIFT + 2], [bx, ty - 1]]);
    }
    for (const side of ["-1", 1]) {
      const sg = +side;
      const column = sides[side].sort((a, b) => a[4] - b[4]);
      let last = null;
      for (const [text, color, w, bx, by, r] of column) {
        const ty = last === null ? by - 2 : Math.max(by - 2, last + 7);
        last = ty;
        const edge = sg < 0 ? bl - c - 5 : br - c + 5;
        labels.push([text, color, sg < 0 ? edge - w : edge, ty, [bx + sg * (r + 1), by], [edge - sg, ty + 2]]);
      }
    }
    const drawn = new Set(Object.keys(pos));
    const order = ["l1", "r1", "l2", "r2", "select", "start", "south", "east", "west", "north"];
    const rest = Object.keys(joy).filter(r => !drawn.has(r) && !["up", "down", "left", "right"].includes(r) && !["b3", "b6", "b4", "b5"].includes(joy[r]))
      .sort((a, b) => (order.indexOf(a) < 0 ? 99 : order.indexOf(a)) - (order.indexOf(b) < 0 ? 99 : order.indexOf(b)));
    const words = rest.map(r => [(g.joy_names || {})[r] || r.toUpperCase(), FUNCTION_NAMES[joy[r]], FUNCTION_STYLE[joy[r]][0]]);
    const wordsW = ws => ws.reduce((s, [r, f]) => s + tiny.width(r) + 4 + tiny.width(f), 0) + 12 * (ws.length - 1);
    let per = 1;
    if (words.length) {
      let ok = true;
      for (let i = 0; i < words.length; i += 2) if (wordsW(words.slice(i, i + 2)) > limit) ok = false;
      per = ok ? 2 : 1;
    }
    const xs = [bl - c, br - c].concat(labels.map(t => t[2]), labels.map(t => t[2] + tiny.width(t[0])));
    const ys = [top, bottom].concat(labels.map(t => t[3]), labels.map(t => t[3] + 5));
    let y = Math.max(...ys) + 6;
    const lines = [];
    for (let i = 0; i < words.length; i += per) {
      const w = wordsW(words.slice(i, i + per));
      xs.push(-(w >> 1), w - (w >> 1));
      lines.push([words.slice(i, i + per), y]);
      y += 7;
    }
    return [img, c, labels, lines, [Math.min(...xs), Math.min(...ys), Math.max(...xs), lines.length ? y - 1 : Math.max(...ys)], wordsW];
  }

  // pygame.draw.rect with border_radius: the octagon and a quarter circle in each corner.
  function prect(ui, color, rect, radius) {
    const [x, y, w, h] = rect;
    const r = Math.min(radius, Math.floor(Math.min(w, h) / 2));
    const x1 = x, y1 = y, x2 = x + w - 1, y2 = y + h - 1;
    const out = ui.painter(color);
    if (ui.track) ui.mark(x, y, w, h);
    PG.raster.polygon(out, [[x1, y1 + r], [x1 + r, y1], [x2 - r, y1], [x2, y1 + r], [x2, y2 - r], [x2 - r, y2],
      [x1 + r, y2], [x1, y2 - r]], 0);
    const dot = (px, py) => out(px, px, py);
    const quad = (x0, y0, tr, tl, bl, br) => {
      if (r === 1) {
        if (tr) dot(x0, y0 - 1); if (tl) dot(x0 - 1, y0 - 1); if (bl) dot(x0 - 1, y0); if (br) dot(x0, y0);
        return;
      }
      let f = 1 - r, ddx = 0, ddy = -2 * r, qx = 0, qy = r;
      while (qx < qy) {
        if (f >= 0) { qy--; ddy += 2; f += ddy; }
        qx++; ddx += 2; f += ddx + 1;
        if (tr) { for (let v = y0 - qx; v <= y0; v++) dot(x0 + qy - 1, v); for (let v = y0 - qy; v <= y0; v++) dot(x0 + qx - 1, v); }
        if (tl) { for (let v = y0 - qx; v <= y0; v++) dot(x0 - qy, v); for (let v = y0 - qy; v <= y0; v++) dot(x0 - qx, v); }
        if (bl) { for (let v = y0; v < y0 + qx; v++) dot(x0 - qy, v); for (let v = y0; v < y0 + qy; v++) dot(x0 - qx, v); }
        if (br) { for (let v = y0; v < y0 + qx; v++) dot(x0 + qy - 1, v); for (let v = y0; v < y0 + qy; v++) dot(x0 + qx - 1, v); }
      }
    };
    if (r <= 0) return;
    quad(x2 - r + 1, y1 + r, 1, 0, 0, 0);
    quad(x1 + r, y1 + r, 0, 1, 0, 0);
    quad(x1 + r, y2 - r + 1, 0, 0, 1, 0);
    quad(x2 - r + 1, y2 - r + 1, 0, 0, 0, 1);
  }

  // ── The guide's foot: the in-game OSD menu shortcut and the Tab key (fliperos-ui's guide().hints) ──
  const KEYCAP_H = 16;
  const GUIDE_LABEL_GAP = 6, GUIDE_PART_GAP = 4, GUIDE_HINT_ROW = 26, GUIDE_HINT_STACK = 22;
  const GUIDE_COMPACT_GAP = 12, GUIDE_HINT_COMPACT = 30, GUIDE_PILL_W = 26;

  // An old keyboard's grey key; (x, y) the top left corner. Returns the width.
  function keycap(ui, x, y, label) {
    const w = Math.max(28, tiny.width(label) + 14), h = KEYCAP_H;
    prect(ui, [0x10, 0x10, 0x16], [x - 1, y - 1, w + 2, h + 3], 2);
    prect(ui, [0x6E, 0x70, 0x78], [x, y, w, h + 1], 2);
    prect(ui, [0x8C, 0x8E, 0x96], [x + 1, y, w - 2, h - 2], 2);
    prect(ui, [0xA8, 0xAA, 0xB2], [x + 3, y + 1, w - 6, h - 6], 1);
    tiny.text(ui, label, [0x30, 0x30, 0x36], x + 6, y + 3);
    return w;
  }

  // A joypad's Start/Select: a grey pill with the name inside.
  function pill(ui, cx, top, label) {
    const w = Math.max(GUIDE_PILL_W, tiny.width(label) + 10), h = 11;
    const x = cx - (w >> 1), y = top;
    prect(ui, [0x10, 0x10, 0x16], [x - 2, y - 2, w + 4, h + 6], (h + 6) >> 1);
    prect(ui, [0x2A, 0x2B, 0x32], [x, y + 2, w, h], h >> 1);
    prect(ui, [0x5C, 0x5E, 0x68], [x, y, w, h], h >> 1);
    prect(ui, [0x7C, 0x7E, 0x8A], [x + 3, y + 1, w - 6, 2], 1);
    tiny.centered(ui, label, T.FG, cx, y + 4);
  }

  // The 16-bit arrow, pointing down: outline (o), highlight (h), body (b), shadow (s).
  const PIXEL_ARROW = ["....ooooooo...."].concat(Array(10).fill("....ohbbbso...."), ["ooooohbbbsooooo",
    "ohhhhbbbbbsssso", ".ohhhbbbbbssso.", "..ohhbbbbbsso..", "...ohbbbbbso...", "....ohbbbso....", ".....ohbso.....",
    "......obo......", ".......o......."]);
  function pixel_arrow(ui, cx, cy, direction, color) {
    color = color || T.CYAN;
    const tones = { o: [0x10, 0x10, 0x16], h: shade(color, 1.55), b: color, s: shade(color, 0.62) };
    let rows = PIXEL_ARROW;
    const turns = { down: 0, left: 1, up: 2, right: 3 }[direction];
    for (let k = 0; k < turns; k++) {
      const cur = rows;
      rows = [...cur[0]].map((_, i) => cur.map(r => r[i]).join("").split("").reverse().join(""));
    }
    const x0 = cx - (rows[0].length >> 1), y0 = cy - (rows.length >> 1);
    for (const dx of [1, 0]) {
      rows.forEach((row, y) => [...row].forEach((p, x) => {
        if (p !== ".") ui.fill(dx ? [0, 0, 0] : tones[p], [x0 + x + dx, y0 + y + dx, 1, 1]);
      }));
    }
  }

  // The lines under a hint's name: compact, the one with a slash breaks after it.
  function guide_hint_subs(hint, compact) {
    const sub = hint[3], at = sub.indexOf(" / ");
    return compact && at >= 0 ? [sub.slice(0, at) + " /", sub.slice(at + 3)] : [sub];
  }

  function guide_hint_width(hint, compact) {
    const parts = hint[0];
    if (compact) {
      const iw = parts.reduce((s, p) => s + p[2], 0) + GUIDE_PART_GAP * (parts.length - 1);
      return iw + GUIDE_LABEL_GAP + Math.max(...[hint[1]].concat(guide_hint_subs(hint, true)).map(t => tiny.width(t)));
    }
    return hint[4] + GUIDE_LABEL_GAP + hint[5];
  }

  // The white button's name, flat on its top, stretched 1 / FLAT long (pygame's scale rows).
  function hint_label(value, c) {
    const src = new Surface(tiny.width(value) + 2, 9);
    tiny.text(src, value, c, 1, 2);
    const dh = pyround(9 / FLAT), out = new Surface(src.w, dh);
    let s = 0, err = 2 * 9 - 2 * dh;
    for (let y = 0; y < dh; y++) {
      out.ctx.drawImage(src.canvas, 0, s, src.w, 1, 0, y, src.w, 1);
      while (err >= 0) { s++; err -= 2 * dh; }
      err += 2 * 9;
    }
    return out;
  }

  function draw_guide_hint(ui, hint, cx, cy, compact) {
    const [parts, name, color] = hint;
    let x = cx - (guide_hint_width(hint, compact) >> 1);
    const top = cy - (KEYCAP_H >> 1) - 1;
    for (const [kind, value, w] of parts) {
      if (kind === "plus") {
        // A hold shortcut: HOLD under the +, the + level with its neighbours (the joypad pill sits higher).
        const py = parts.some(p => p[0] === "pill") ? top + 6 : cy - 2;
        tiny.centered(ui, "HOLD", T.COMMENT, x + (w >> 1), py + (w >> 1) + 2);
        ui.fill(T.COMMENT, [x + 2, py - 1, w - 4, 3]);
        ui.fill(T.COMMENT, [x + (w >> 1) - 1, py - (w >> 1) + 2, 3, w - 4]);
      } else if (kind === "arrow") pixel_arrow(ui, x + (w >> 1), top + (PIXEL_ARROW.length >> 1), value);
      else if (kind === "button") {
        const r = (w >> 1) - 4;
        button3d(ui, x + 4 + r, top + pyround(r * FLAT), r, [0xF2, 0xF2, 0xF2], null, true,
          ["text:" + value, c => hint_label(value, c)]);
      } else if (kind === "pill") pill(ui, x + (w >> 1), top, value);
      else keycap(ui, x, top, value);
      x += w + GUIDE_PART_GAP;
    }
    x += GUIDE_LABEL_GAP - GUIDE_PART_GAP;
    tiny.text(ui, name, color, x, top);
    guide_hint_subs(hint, compact).forEach((sub, i) => tiny.text(ui, sub, T.COMMENT, x, top + 7 * (i + 1)));
  }

  function draw_guide(fe, ui) {
    const g = fe.guide;
    if (!g) return;
    const vertical = T.VERTICAL != null;
    const pw = SW();
    let ph = vertical ? 276 : 162;
    // The foot (none in commercial mode: the player does not use the menus).
    const hints = fe.commercial ? [] : (g.hints || []);
    const sum = a => a.reduce((s, v) => s + v, 0);
    let compact = Math.floor((pw - 20 - sum(hints.map(h => guide_hint_width(h)))) / (hints.length + 1)) < 10;
    const stack = compact && sum(hints.map(h => guide_hint_width(h, true))) + GUIDE_COMPACT_GAP * (hints.length - 1) > pw - 20;
    compact = compact && !stack;
    const step = stack ? GUIDE_HINT_STACK : compact ? GUIDE_HINT_STACK : GUIDE_HINT_ROW;
    const foot = hints.length ? 14 + step * (stack ? hints.length : 1) : 0;
    ph = Math.min(ph + foot, HH() - 2 * T.SAFE_Y);
    const px = SX(), py = Math.min(((HH() - ph) >> 1) + 6, HH() - T.SAFE_Y - ph);
    card(ui, [px, py, pw, ph]);
    fe.guide_box = [px, py, pw, ph];     // (the guide building itself on opening: guide_build)
    let line = 0, hint_top = 0;
    if (hints.length) {
      line = py + ph - 22 - foot + 6;
      hint_top = line + (compact || stack ? 6 : 8);
    }
    const draw_hints = dy => hints.forEach((hint, i) => {
      let cx, cy;
      if (stack) {
        const widest = Math.max(...hints.map(h => guide_hint_width(h)));
        cx = px + (pw >> 1) - (widest >> 1) + (guide_hint_width(hint) >> 1);
        cy = (line + dy) + 4 + i * step + (step >> 1);
      } else if (compact) {
        const ws = hints.map(h => guide_hint_width(h, true)), gap_ = GUIDE_COMPACT_GAP;
        const left = px + (pw >> 1) - ((sum(ws) + gap_ * (ws.length - 1)) >> 1) + sum(ws.slice(0, i)) + gap_ * i;
        cx = left + (ws[i] >> 1); cy = (line + dy) + 15;
        if (i) D.line(ui, T.LINE, [left - (gap_ >> 1), cy - 10], [left - (gap_ >> 1), (line + dy) + 2 + step]);
      } else {
        const ws = hints.map(h => guide_hint_width(h));
        const gap_ = Math.floor((pw - 20 - sum(ws)) / (ws.length + 1));
        const left = px + 10 + gap_ * (i + 1) + sum(ws.slice(0, i));
        cx = left + (ws[i] >> 1); cy = (line + dy) + 17;
        if (i) { const sx = left - Math.floor((gap_ + 1) / 2); D.line(ui, T.LINE, [sx, cy - 10], [sx, cy + 12]); }
      }
      draw_guide_hint(ui, hint, cx, cy, compact);
    });
    if (hints.length && !vertical) draw_hints(0);

    const title = "CONTROLS";
    ui.blit(W.big(title, 1, W.LABEL), [px + 10, py + 9]);
    W.RAINBOW.forEach((c, i) => D.rect(ui, c, [px + 18 + W.width(title), py + 10 + i, pw - 28 - W.width(title), 1]));
    const joypad = g.kind === "joypad";
    let pad, bparts, bl, bt, br, bb, jimg, jc, jlabels, jlines, wordsW, jleft = [];
    if (joypad) {
      const joy = {};
      for (const f of ["up", "down", "left", "right", "b1", "b2", "b3", "b6", "b4", "b5", "start", "tab"]) {
        const role = (g.binds[f] || {}).joy;
        if (role) { const k = g.roles[role] || role; if (!(k in joy)) joy[k] = f; }
      }
      pad = {};
      for (const d of ["up", "down", "left", "right"]) if (joy[d]) pad[d] = joy[d];
      const sp = Object.keys(pad).length ? stick_parts(pad)[2] : null;
      const limit = pw - 16 - (sp && !vertical ? sp[2] - sp[0] + 24 : 0);
      [jimg, jc, jlabels, jlines, [bl, bt, br, bb], wordsW] = joypad_labels(fe, g, joy, limit);
      bparts = jlabels.length || jlines.length ? [null] : [];
      // Upright, the footer words (SELECT GAME OPTIONS...) go to the bottom right corner, one per line.
      jleft = vertical ? [].concat(...jlines.map(([words]) => words)) : [];
      if (jleft.length && jleft.length <= 3) { bb = jlines[0][1] - 6; jlines = []; } else jleft = [];
    } else {
      pad = {};
      for (const f in g.binds) {
        const p = g.binds[f].pad;
        if (p && !(p[0] === "b" && parseInt(p.slice(1), 10) > g.count)) pad[p] = f;
      }
      const buttons = [];
      for (let n = 1; n <= PANEL_COUNT[g.panel]; n++) if (pad["b" + n]) buttons.push("b" + n);
      [bparts, [bl, bt, br, bb]] = button_parts(g.panel, g.where, pad, buttons, null, null, vertical ? 26 : 32);
    }
    let [sparts, hold, [sl, st, sr, sb]] = stick_parts(pad);
    // Upright, "HOLD: FASTER" goes to the right of the bottom GAMES.
    const hold_side = vertical && hold;
    if (hold_side) sb = sparts.some(p => p[0] === "down") ? 45 : 35;
    const split = !!(sparts.length && bparts.length);
    let top = py + 28, bottom = py + ph - 22 - foot, gap = 24;
    let jx, jy, mx, by0;
    if (vertical) {
      const hs = sparts.length ? sb - st : 0, hb = bparts.length ? bb - bt : 0;
      // The height left over in equal parts: the same margin above, around each row and before PRESS.
      const hh = hints.length ? (stack ? hints.length * GUIDE_HINT_STACK : 22) : 0;
      if (hints.length) { top -= 4; bottom = py + ph - 16; }
      const unit = Math.max(2, Math.floor((bottom - top - hs - hb - hh) / ((split ? 2 : 0) + (hints.length ? 4 : 2))));
      gap = 2 * unit;
      const y = top + unit;
      if (hints.length) {
        const fy = y + hs + hb + (split ? gap : 0) + unit;
        D.line(ui, T.LINE, [px + 10, fy], [px + pw - 11, fy]);
        draw_hints(fy + unit - hint_top);
      }
      jx = (WW() >> 1) - ((sl + sr) >> 1); jy = y - st;
      mx = (WW() >> 1) - ((bl + br) >> 1); by0 = y + hs + (split ? gap : 0) - bt;
      if (split) D.line(ui, T.LINE, [px + 10, y + hs + (gap >> 1)], [px + pw - 11, y + hs + (gap >> 1)]);
    } else {
      const ws = sparts.length ? sr - sl : 0, wb = bparts.length ? br - bl : 0;
      const x = (WW() >> 1) - ((ws + wb + (split ? gap : 0)) >> 1);
      jx = x - sl; mx = x + ws + (split ? gap : 0) - bl;
      jy = ((top + bottom) >> 1) - ((st + sb) >> 1); by0 = ((top + bottom) >> 1) - ((bt + bb) >> 1);
      if (split) D.line(ui, T.LINE, [x + ws + (gap >> 1), top], [x + ws + (gap >> 1), bottom - 4]);
      if (joypad && jlines.length) {
        const last = sparts.length && hold ? jy + 56 : bottom - 6;
        const first = last - 7 * (jlines.length - 1);
        const btm = jlines[0][1] - 6;
        by0 = Math.max(top - bt, ((top + first - 4) >> 1) - ((bt + btm) >> 1));
        jlines = jlines.map(([words], i) => [words, first + 7 * i - by0]);
      }
      if (hints.length) {
        // The foot's line halfway between the drawings' end and the hints' top.
        const ends = sparts.length ? [jy + sb] : [];
        if (bparts.length) ends.push(by0 + (joypad && jlines.length ? jlines[jlines.length - 1][1] + 5 : bb));
        const fy = ((ends.length ? Math.max(...ends) : top) + hint_top) >> 1;
        D.line(ui, T.LINE, [px + 10, fy], [px + pw - 11, fy]);
      }
    }
    if (sparts.length && joypad) dpad(ui, jx, jy);
    else if (sparts.length) {
      D.circle(ui, T.SPACE, [jx, jy], 21);
      D.circle(ui, T.LINE, [jx, jy], 21, 2);
      D.circle(ui, T.RED, [jx, jy], 9);
      D.circle(ui, [0xff, 0xa0, 0xa0], [jx - 3, jy - 3], 3);
    }
    for (const [d, , label, color] of sparts) {
      const v = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] }[d];
      arrow(ui, jx + v[0] * 30, jy + v[1] * 30, v, color, 5);
      if (d === "up") tiny.centered(ui, label, color, jx, jy - 44);
      else if (d === "down") tiny.centered(ui, label, color, jx, jy + 40);
      else if (d === "left") tiny.text(ui, label, color, jx - 19 - tiny.width(label), jy + 9);
      else tiny.text(ui, label, color, jx + 19, jy + 9);
    }
    if (sparts.length && hold_side) {
      tiny.text(ui, "HOLD: FASTER", T.COMMENT, px + pw - 10, jy + 26, true);
      tiny.text(ui, "3S: LETTER BY LETTER", T.COMMENT, px + pw - 10, jy + 33, true);
    } else if (sparts.length && hold) {
      tiny.centered(ui, "HOLD: FASTER", T.COMMENT, jx, jy + 49);
      tiny.centered(ui, "3S: LETTER BY LETTER", T.COMMENT, jx, jy + 56);
    }
    if (joypad && bparts.length) {
      if (jimg) ui.blit(jimg, [mx - jc, by0 - jc]);
      for (const [text, , tx, ty, end, start] of jlabels) {
        D.line(ui, T.COMMENT, [mx + start[0], by0 + start[1]], [mx + end[0], by0 + end[1]]);
        tiny.text(ui, text, T.FG, mx + tx, by0 + ty);
      }
      for (const [words, ly] of jlines) {
        let x = mx - (wordsW(words) >> 1);
        for (const [r, f] of words) {
          tiny.text(ui, r, T.COMMENT, x, by0 + ly); x += tiny.width(r) + 4;
          tiny.text(ui, f, T.FG, x, by0 + ly); x += tiny.width(f) + 12;
        }
      }
      jleft.forEach(([role, f], i) => {
        const ly = by0 + bb - 5 - 7 * (jleft.length - 1 - i);
        const x = px + pw - 10 - tiny.width(role) - 4 - tiny.width(f);
        tiny.text(ui, f, T.FG, x + 4 + tiny.text(ui, role, T.COMMENT, x, ly), ly);
      });
      bparts = [];
    }
    const r = 12, ry = pyround(r * FLAT);
    for (const [, f, dx, dy, text, tx, ty, side] of bparts) {
      const [color, draw_icon] = FUNCTION_STYLE[f];
      const cx = mx + dx, cy = by0 + dy;
      // The drawing flat on the concave top (seen from above; the camera lays it down).
      button3d(ui, cx, cy, r, color, null, true, ["icon:" + f, c => { const icon = new Surface(24, 24); draw_icon(icon, 12, 12, c); return icon; }]);
      tiny.text(ui, text, T.FG, mx + tx, by0 + ty);
      let y0, y1, d;
      if (side === "up") { y0 = by0 + ty + 7; y1 = cy - ry - 4; d = [0, 1]; }
      else { y0 = by0 + ty - 2; y1 = cy + LIFT + ry + 5; d = [0, -1]; }
      D.line(ui, T.COMMENT, [cx, y0], [cx, y1 - d[1] * 2]);
      arrow(ui, cx, y1, d, T.COMMENT, 3);
    }
    const msg = "PRESS ANY BUTTON TO START";
    ui.blit(W.big(msg, 1, W.LABEL), [px + ((pw - W.width(msg)) >> 1), py + ph - 16]);
  }
  V.draw_guide = draw_guide;

  // ── The filters menu (button 5), letter mode's letter and the exit question ──
  // The same as feview.py (filter_chips to draw_filter): fe.ov is the view() of
  // the menu (sdk/gamefilter.js; gui/fefilter.py in the Matchmaker). In the list
  // it sits at the right, where the game's information is; in full screen and
  // the grid, a dialog of three columns: the criteria, the values of the chosen
  // one and the games left (upright, without the games).
  const FILTER_PW = 150, FILTER_ROW = 13, FILTER_CHIP = 11, FILTER_CHIP_ROWS = 3;
  const filter_side = fe => fe.overlay === "filter" && fe.mode === "list";

  function filter_top(fe, key, sel, total, shown) {
    const tops = fe.filter_tops || (fe.filter_tops = {});
    const top = Math.max(sel - shown + 1, Math.min(tops[key] || 0, sel));
    return (tops[key] = Math.max(0, Math.min(top, total - shown)));
  }

  function filter_chips(ui, ov, x, y, w) {
    if (!ov.chips.length) return y;
    const lines = [[]];
    let cx = x;
    ov.chips.forEach((label, i) => {
      label = tiny.fit(label, w - 13);
      const cw = tiny.width(label) + 13;
      if (cx > x && cx + cw > x + w) { lines.push([]); cx = x; }
      lines[lines.length - 1].push([i, label, cx, cw]);
      cx += cw + 2;
    });
    const here = lines.findIndex(line => line.some(c => c[0] === ov.chip));
    const first = ov.sel < 0 ? Math.max(0, Math.min(here, lines.length - FILTER_CHIP_ROWS)) : 0;
    for (const line of lines.slice(first, first + FILTER_CHIP_ROWS)) {
      for (const [i, label, x0, cw] of line) {
        const on = ov.sel < 0 && i === ov.chip && ov.level === "rows";
        D.rect(ui, on ? T.PINK : T.PURPLE, [x0, y, cw, 9]);
        tiny.text(ui, label, T.SPACE, x0 + 3, y + 2);
        const px = x0 + cw - 7;
        D.line(ui, T.SPACE, [px, y + 3], [px + 3, y + 6]);
        D.line(ui, T.SPACE, [px + 3, y + 3], [px, y + 6]);
      }
      y += FILTER_CHIP;
    }
    return y;
  }

  function filter_line(ui, rect, now) {
    tile_frame(ui, rect, true, now);
    D.rect(ui, T.PINK, rect, 1);
  }

  function filter_rows(fe, ui, x, y, w, bottom, now, values) {
    const ov = fe.ov, rows = ov.rows, shown = Math.floor((bottom - y) / FILTER_ROW);
    const top = filter_top(fe, "rows", Math.max(0, ov.sel), rows.length, shown);
    if (rows.length > shown) { W.scrollbar(ui, x + w - 4, y, shown * FILTER_ROW - 2, top, shown, rows.length); w -= 7; }
    for (let i = top; i < Math.min(rows.length, top + shown); i++) {
      const row = rows[i], ry = y + (i - top) * FILTER_ROW, on = i === ov.sel;
      if (on && ov.level === "rows") filter_line(ui, [x, ry, w, 11], now);
      else if (on) D.rect(ui, T.PINK, [x, ry, w, 11], 1);
      W.text(ui, row.label, on ? T.FG : row.on ? T.CYAN : T.COMMENT, x + 4, ry + 2);
      if (row.id !== "clear") arrow(ui, x + w - 5, ry + 5, [1, 0], on ? T.PINK : T.LINE, 3);
      if (values && row.value) {
        const room = w - W.width(row.label) - 20, color = row.on ? T.CYAN : T.COMMENT;
        if (on && tiny.width(row.value) > room) ticker(ui, tiny_img(row.value, color), x + w - 11 - room, ry + 3, room, now);
        else tiny.text(ui, tiny.fit(row.value, room), color, x + w - 11, ry + 3, true);
      }
    }
  }

  function filter_values(fe, ui, x, y, w, bottom, now) {
    const ov = fe.ov, shown = Math.floor((bottom - y) / FILTER_ROW), total = ov.total, sel = ov.vsel;
    const big = w >= 130, chosen = ov.level === "values";
    const top = filter_top(fe, "values " + ov.title, sel, total, shown);
    if (total > shown) { W.scrollbar(ui, x + w - 4, y, shown * FILTER_ROW - 2, top, shown, total); w -= 7; }
    for (let i = top; i < Math.min(total, top + shown); i++) {
      const v = ov.values[i - ov.first];
      if (!v) continue;
      const ry = y + (i - top) * FILTER_ROW, on = chosen && i === sel;
      if (on) filter_line(ui, [x, ry, w, 11], now);
      const count = v.count == null ? "" : String(v.count);
      tiny.text(ui, count, T.YELLOW, x + w - 4, ry + 3, true);
      const room = w - 12 - tiny.width(count), color = on ? T.FG : v.on ? T.CYAN : T.COMMENT;
      if (on && (big ? W : tiny).width(v.label) > room) ticker(ui, (big ? text_img : tiny_img)(v.label, color), x + 4, ry + (big ? 2 : 3), room, now);
      else if (big) W.text(ui, fit(v.label, room), color, x + 4, ry + 2);
      else tiny.text(ui, tiny.fit(v.label, room), color, x + 4, ry + 3);
    }
  }

  function filter_keys(fe, ui, x, y, w, now) {
    const ov = fe.ov;
    W.block(ui, [x, y, w, 13], T.SPACE, null);
    D.rect(ui, T.PINK, [x, y, w, 13], 1);
    let shown = ov.q;
    while (W.width(shown) > w - 16) shown = shown.slice(1);
    W.text(ui, shown, T.FG, x + 4, y + 3);
    if (blink_on(now)) D.rect(ui, T.PINK, [x + 5 + W.width(shown), y + 2, 5, 9]);
    const kw = Math.floor(w / 10), [r0, c0] = ov.key;
    y += 18;
    x += (w - kw * 10) >> 1;
    ov.keys.forEach((row, r) => [...row].forEach((ch, c) => {
      const on = r === r0 && c === c0;
      if (on) D.rect(ui, T.PINK, [x + c * kw, y + r * 14, kw, 12]);
      W.text(ui, ch, on ? T.SPACE : T.FG, x + c * kw + ((kw - 8) >> 1), y + r * 14 + 2);
    }));
    y += 14 * ov.keys.length + 2;
    const bw = Math.floor(kw * 10 / 3);
    ov.last.forEach((label, i) => {
      const on = r0 === ov.keys.length && c0 === i, bx = x + i * bw;
      D.rect(ui, on ? T.PINK : T.LINE, [bx, y, bw - 2, 11], on ? 0 : 1);
      tiny.text(ui, label, on ? T.SPACE : label === "OK" ? T.GREEN : T.FG, bx + ((bw - 2 - tiny.width(label)) >> 1), y + 3);
    });
  }

  function filter_count(ui, ov, right, y) {
    tiny.text(ui, ov.count + " GAME" + (ov.count === 1 ? "" : "S"), ov.count ? T.GREEN : T.RED, right, y, true);
  }

  function draw_filter_side(fe, ui, rect, now) {
    const [x, y, w, h] = rect, ov = fe.ov;
    card(ui, rect);
    ui.blit(W.big("FILTER", 1, W.LABEL), [x + 6, y + 5]);
    filter_count(ui, ov, x + w - 6, y + 7);
    let cy = filter_chips(ui, ov, x + 5, y + 17, w - 10);
    D.line(ui, T.LINE, [x + 5, cy + 1], [x + w - 6, cy + 1]);
    cy += 5;
    const bottom = y + h - 4;
    if (ov.level === "keys") filter_keys(fe, ui, x + 4, cy, w - 8, now);
    else if (ov.level === "values") {
      arrow(ui, x + 9, cy + 4, [-1, 0], T.PINK, 3);
      W.text(ui, ov.title, T.PINK, x + 16, cy);
      filter_values(fe, ui, x + 4, cy + 12, w - 8, bottom, now);
    } else filter_rows(fe, ui, x + 4, cy, w - 8, bottom, now, true);
  }

  function draw_filter(fe, ui, now) {
    const ov = fe.ov, pw = Math.min(WW() - 12, 440), ph = Math.min(HH() - 24, 260);
    const px = (WW() - pw) >> 1, py = (HH() - ph) >> 1;
    card(ui, [px, py, pw, ph]);
    ui.blit(W.big("FILTER", 1, W.LABEL), [px + 8, py + 6]);
    filter_count(ui, ov, px + pw - 8, py + 8);
    let y = filter_chips(ui, ov, px + 8, py + 18, pw - 16);
    D.line(ui, T.LINE, [px + 6, y + 1], [px + pw - 7, y + 1]);
    y += 5;
    const bottom = py + ph - 4, x1 = px + 4, w1 = 104, x2 = x1 + w1 + 5, rest = px + pw - 4 - x2;
    const w2 = T.VERTICAL ? rest : ((rest - 5) >> 1) + 4;
    filter_rows(fe, ui, x1, y, w1, bottom, now, false);
    D.line(ui, T.LINE, [x2 - 3, y], [x2 - 3, bottom - 2]);
    if (ov.level === "keys") filter_keys(fe, ui, x2, y, w2, now);
    else if (ov.values) filter_values(fe, ui, x2, y, w2, bottom, now);
    else if (ov.hint) draw_hint(ui, ov.hint, x2 + 3, y + 3, w2 - 6, now, 9);
    if (T.VERTICAL) return;
    const x3 = x2 + w2 + 5, w3 = px + pw - 6 - x3, games = ov.games && ov.games.length ? ov.games : null;
    D.line(ui, T.LINE, [x3 - 3, y], [x3 - 3, bottom - 2]);
    for (const [i, title] of (games || ["NO GAMES"]).entries()) {
      const gy = y + 3 + i * 9;
      if (gy + 5 > bottom) break;
      tiny.text(ui, tiny.fit(title, w3), games ? T.FG : T.COMMENT, x3 + 1, gy);
    }
  }

  function draw_letter(ui, letter) {
    const size = 80, x = (WW() - size) >> 1, y = ((HH() - size) >> 1) + 6;
    W.block(ui, [x, y, size - 2, size - 2], T.BG_DEEP, T.PURPLE);
    D.rect(ui, T.PINK, [x, y, size - 2, size - 2], 2);
    const big = W.big(letter, 7, W.MARQUEE), shadow = W.big(letter, 7, [0x40, 0x20, 0x70]);
    const lx = x + ((size - 2 - big.w) >> 1), ly = y + ((size - 2 - big.h) >> 1) + 2;
    ui.blit(shadow, [lx + 3, ly + 3]);
    ui.blit(big, [lx, ly]);
  }

  function draw_exit(fe, ui) {
    const pw = 220, ph = 74, px = (WW() - pw) >> 1, py = (HH() - ph) >> 1;
    card(ui, [px, py, pw, ph]);
    // (a program made on the frontend says its own question: EXIT_QUESTION)
    W.centered(ui, fe.EXIT_QUESTION || "BACK TO THE FliperOS MENU?", T.FG, py + 12);
    W.button(ui, "YES", (WW() >> 1) - 50, py + 40, fe.ov.sel === 0, 88, "ok");
    W.button(ui, "NO", (WW() >> 1) + 50, py + 40, fe.ov.sel === 1, 88, "cancel");
  }

  // ── Tab > Delete this game, Classify and Rename ──
  // FliperOS's question before deleting (the flow "confirm" with delete:
  // {title, files, clone}): the only one, asked with the real buttons.
  function draw_delete(fe, ui, now, s) {
    const d = s.delete, sel = s.sel;
    const pw = Math.min(248, WW() - 6), ph = 98, px = (WW() - pw) >> 1, py = (HH() - ph) >> 1;
    card(ui, [px, py, pw, ph]);
    // (a merged clone deletes its parent: clone, the title says AND ALL ITS CLONES)
    W.centered(ui, d.clone ? "DELETE THE PARENT ROM?" : "DELETE THIS GAME?", T.RED, py + 10);
    tiny.centered(ui, tiny.fit(d.title || "", pw - 16), T.FG, WW() >> 1, py + 24);
    tiny.centered(ui, tiny.fit((d.files || []).join(", "), pw - 16), T.COMMENT, WW() >> 1, py + 34);
    tiny.centered(ui, "THE FILES CANNOT BE BROUGHT BACK", T.ORANGE, WW() >> 1, py + 44);
    W.button(ui, "YES", (WW() >> 1) - 50, py + 60, sel === 0, 88, "ok");
    W.button(ui, "NO", (WW() >> 1) + 50, py + 60, sel === 1, 88, "cancel");
  }
  function draw_confirm(fe, ui, now, s) {
    if (s.delete) draw_delete(fe, ui, now, s); else draw_storage(fe, ui, now, s);
  }

  const LABELS = { Category: "GENRE", Players: "PLAYERS", Buttons: "BUTTONS", Control: "CONTROL", Year: "YEAR",
    Manufacturer: "MAKER", Rotation: "ROTATION", Series: "SERIES" };

  function draw_classify(fe, ui, now) {
    const g = fe.ov.game;
    page_frame(ui, "Classify");
    tiny.centered(ui, tiny.fit(g.Title || g.Name, SW()), T.COMMENT, WW() >> 1, 32);
    const y0 = 42, fields = fe.ov.fields || [];
    if (!fields.length) { tiny.centered(ui, "LOOKING...", T.COMMENT, WW() >> 1, 100); return; }
    fields.forEach(([field, values, k], i) => {
      const y = y0 + i * 20, on = i === fe.ov.sel;
      tile_frame(ui, [SX(), y, SW(), 17], on, now);
      D.rect(ui, on ? T.PINK : T.LINE, [SX(), y, SW(), 17], on ? 2 : 1);
      W.text(ui, LABELS[field] || field.toUpperCase(), on ? T.YELLOW : T.COMMENT, SX() + 8, y + 5);
      const value = values.length ? values[k] : "-";
      const vx = SX() + 92;
      if (on && values.length) D.polygon(ui, T.PINK, [[vx - 8, y + 8], [vx - 3, y + 4], [vx - 3, y + 12]]);
      const shown = fit(value, SX() + SW() - vx - 14);
      W.text(ui, shown, T.FG, vx, y + 5);
      if (on && values.length) { const ax = vx + W.width(shown) + 4; D.polygon(ui, T.PINK, [[ax + 5, y + 8], [ax, y + 4], [ax, y + 12]]); }
    });
    const y = y0 + fields.length * 20 + 2;
    W.button(ui, "SAVE", WW() >> 1, y, fe.ov.sel === fields.length, 90);
    tiny.centered(ui, "SAVED WITH THE GAME'S INFO - THE FILTERS USE IT", T.GREEN, WW() >> 1, y + 24);
  }

  V.KEYS = ["1234567890", "QWERTYUIOP", "ASDFGHJKL-", "ZXCVBNM.:/"];

  function draw_rename(fe, ui, now) {
    // A request with "title" and "note" (the Matchmaker's nickname) says its
    // title and the help line in place of the game's original name.
    page_frame(ui, fe.ov.title || "Rename");
    const g = fe.ov.game || (fe.game && fe.game()) || {}, value = fe.ov.value;   // (the Matchmaker's state: the game under the cursor, as pygame)
    W.block(ui, [SX(), 36, SW(), 22], T.BG_DEEP, T.PURPLE);
    D.rect(ui, T.PINK, [SX(), 36, SW(), 22], 2);
    let shown = value.toUpperCase();
    while (W.width(shown) > SW() - 24) shown = shown.slice(1);
    const w = W.text(ui, shown, T.FG, SX() + 8, 43);
    D.rect(ui, T.PINK, [SX() + 9 + w, 42, 7, 10]);
    const note = fe.ov.note;
    if (note != null) {
      tiny.text(ui, tiny.fit(note, SW()), T.COMMENT, SX(), 62);
      if (fe.ov.max) {
        const count = value.length + "/" + fe.ov.max;
        tiny.text(ui, count, value.length >= fe.ov.max ? T.PINK : T.COMMENT, SX() + SW(), 62, true);
      }
    } else tiny.text(ui, tiny.fit("ORIGINAL: " + (g.Title || g.Name), SW()), T.COMMENT, SX(), 62);
    const kw = Math.min(28, Math.floor((SW() + 4) / 10)), kh = 22, kx0 = (WW() - 10 * kw) >> 1;
    const [r0, c0] = fe.ov.key;
    V.KEYS.forEach((row, r) => [...row].forEach((ch, c) => {
      const x = kx0 + c * kw, y = 74 + r * (kh + 3), on = r === r0 && c === c0;
      tile_frame(ui, [x, y, kw - 3, kh], on, now);
      D.rect(ui, on ? T.PINK : T.LINE, [x, y, kw - 3, kh], on ? 2 : 1);
      W.text(ui, ch, on ? T.FG : T.COMMENT, x + ((kw - 3 - W.width(ch)) >> 1) + 1, y + 7);
    }));
    const y = 74 + 4 * (kh + 3), k = kw / 28;
    [["SPACE", pyround(92 * k), 0], ["DELETE", pyround(72 * k), pyround(98 * k)], ["SAVE", pyround(72 * k), pyround(176 * k)]]
      .forEach(([label, wd, xo], i) => {
        const x = kx0 + xo, on = r0 === 4 && c0 === i;
        tile_frame(ui, [x, y, wd, kh], on, now);
        D.rect(ui, on ? T.PINK : (label === "SAVE" ? T.GREEN : T.LINE), [x, y, wd, kh], on ? 2 : 1);
        W.text(ui, label, on ? T.FG : (label === "SAVE" ? T.GREEN : T.COMMENT), x + ((wd - W.width(label)) >> 1), y + 7);
      });
  }

  // ── Tab > Frontend options > Frontend controls ──
  // Each function with its panel control, joypad role and key (a dash: none),
  // the game shortcuts (EXIT GAME, EMULATOR MENU, OSD MENU), the guide and
  // its layout, and RESET/SAVE; the picked cell lit, blinking while it waits.
  // The names come written (fe.controls_view: uimm.controls_view, feinput's).
  const BUTTONS_GAP = 3;
  function exit_icon(s, cx, cy, c) {
    D.line(s, c, [cx - 4, cy - 4], [cx + 4, cy + 4], 3);
    D.line(s, c, [cx - 4, cy + 4], [cx + 4, cy - 4], 3);
  }
  function reset_icon(s, cx, cy, c) {
    D.circle(s, c, [cx, cy], 5, 2);
    D.polygon(s, c, [[cx + 2, cy - 7], [cx + 6, cy - 4], [cx + 2, cy - 2]]);
  }
  function save_icon(s, cx, cy, c) { D.lines(s, c, false, [[cx - 5, cy], [cx - 1, cy + 4], [cx + 5, cy - 4]], 3); }
  function osd_icon(s, cx, cy, c) {
    D.rect(s, c, [cx - 6, cy - 5, 13, 11], 2);
    s.fill(c, [cx - 4, cy + 1, 9, 3]);
  }
  const CONTROL_TIPS = {
    pad: ["PRESS A PANEL CONTROL - THE SAME ONE AGAIN: NONE", "ESC: CANCEL"],
    joy: ["PRESS A JOYPAD BUTTON - THE SAME ONE AGAIN: NONE", "ESC: CANCEL"],
    key: ["PRESS A KEY - THE SAME KEY OR DELETE: NONE", "BACK ON THE PANEL: CANCEL"] };

  function draw_controls(fe, ui, now) {
    page_frame(ui, "Controls");
    const v = fe.controls_view;
    if (!v) return;
    const ov = fe.ov, sel = ov.sel, col = ov.col, wait = ov.wait;
    const funcs = v.funcs;
    const guide_row = 0, layout_row = 1, first = 2;
    const exit_row = first + funcs.length, menu_row = exit_row + 1, osd_row = exit_row + 2, reset_row = osd_row + 1;
    const joypad = v.joypad;
    const [pw, jw, kw] = T.VERTICAL != null ? [34, 38, 48] : [40, 46, 60];
    const kx = SX() + SW() - kw, jx = kx - 3 - jw, padx = jx - 3 - pw;
    const columns = [[padx, pw], [jx, jw], [kx, kw]];
    const y0 = 40;
    const rh = Math.max(9, Math.min(11, Math.floor((HH() - y0 - BUTTONS_GAP - 19) / (reset_row + 1))));
    ["PANEL", "JOYPAD", "KEYBOARD"].forEach((title, c) =>
      tiny.centered(ui, title, col === c ? T.CYAN : T.COMMENT, columns[c][0] + (columns[c][1] >> 1), 32));
    const blink = ipmod(now * 3, 2);
    const label = (i, text, draw_icon, color) => {
      const y = y0 + i * rh;
      if (i === sel) tile_frame(ui, [SX(), y, SW(), rh - 1], true, now);
      const icon = new Surface(14, 14);
      draw_icon(icon, 7, 7, color);
      ui.blit(transform.smoothscale(icon, [9, 9]), [SX() + 4, y + 1]);
      W.text(ui, fit(text, padx - SX() - 22), i === sel ? T.FG : T.COMMENT, SX() + 17, y + 1);
      return y;
    };
    const cells = (i, y, values, dimmed, span) => {
      dimmed = dimmed || [false, false, false];
      columns.forEach(([cx, cw], c) => {
        if (span && c === 1) return;
        if (span && c === 0) cw = jx + jw - padx;
        const value = values[c], lit = i === sel && (c === col || (span && c === 0 && col < 2));
        const rect = [cx, y, cw, rh - 1];
        if (lit && wait) {
          W.block(ui, rect, blink ? T.PINK : T.PURPLE, null);
          tiny.centered(ui, "?", T.SPACE, cx + (cw >> 1), y + 2);
          return;
        }
        W.block(ui, rect, lit ? T.PINK : T.BG_DEEP, null);
        D.rect(ui, lit ? T.PINK : T.LINE, rect, 1);
        const shown = value ? tiny.fit(value, cw - 6) : "-";
        tiny.centered(ui, shown, lit ? T.SPACE : (value && !dimmed[c] ? T.FG : T.LINE), cx + (cw >> 1), y + 2);
      });
    };
    const wide = (i, y, text, arrows) => {
      const on = i === sel, rect = [padx, y, kx + kw - padx, rh - 1];
      W.block(ui, rect, on ? T.PINK : T.BG_DEEP, null);
      D.rect(ui, on ? T.PINK : T.LINE, rect, 1);
      tiny.centered(ui, text, on ? T.SPACE : T.FG, padx + (rect[2] >> 1), y + 2);
      if (on && arrows) {
        arrow(ui, padx + 6, y + 4, [-1, 0], T.SPACE, 3);
        arrow(ui, kx + kw - 7, y + 4, [1, 0], T.SPACE, 3);
      }
    };
    funcs.forEach(([f, pad, joy, key, missing], n) => {
      const i = first + n;
      const y = label(i, FUNCTION_NAMES[f], FUNCTION_STYLE[f][1], FUNCTION_STYLE[f][0]);
      cells(i, y, [pad, joy, key], [missing, false, false]);
    });
    let y = label(exit_row, "EXIT GAME", exit_icon, T.RED);
    cells(exit_row, y, [v.exit[0], null, v.exit[1]], null, true);
    y = label(menu_row, "EMULATOR MENU", options_icon, T.PURPLE);
    cells(menu_row, y, [v.menu[0], null, v.menu[1]], null, true);
    y = label(osd_row, "OSD MENU", osd_icon, T.CYAN);
    cells(osd_row, y, [v.osd[0], null, v.osd[1]], null, true);
    y = label(guide_row, "GUIDE", view_icon, T.CYAN);
    wide(guide_row, y, v.mode === "auto" ? "AUTO: FOLLOWS PLAYER 1" : joypad ? "JOYPAD" : "ARCADE PANEL", true);
    y = label(layout_row, joypad ? "JOYPAD LAYOUT" : "PANEL LAYOUT", view_icon, T.YELLOW);
    wide(layout_row, y, v.layout, !v.follow);
    y = y0 + reset_row * rh + BUTTONS_GAP;
    const gap = Math.max(8, Math.floor(SW() / 14)), half = (SW() - 3 * gap) >> 1, bh = rh + 2;
    [["RESET", reset_icon, T.ORANGE], ["SAVE", save_icon, T.GREEN]].forEach(([text, draw_icon, color], c) => {
      const lit = sel === reset_row && c === Math.min(col, 1);
      const rect = [SX() + gap + c * (half + gap), y, half, bh];
      W.block(ui, rect, lit ? T.PINK : T.BG_DEEP, null);
      D.rect(ui, lit ? T.PINK : (c ? color : T.LINE), rect, lit ? 2 : 1);
      const icon = new Surface(14, 14);
      draw_icon(icon, 7, 7, lit ? T.SPACE : color);
      const tx = rect[0] + ((half - W.width(text) - 14) >> 1);
      ui.blit(transform.smoothscale(icon, [9, 9]), [tx, y + 2]);
      W.text(ui, text, lit ? T.SPACE : T.FG, tx + 14, y + 2);
    });
    const SHORTCUT = "SELECT: HOLD THE BUTTONS / PRESS THE KEY   DELETE: OFF";
    let tips;
    if (CONTROL_TIPS[wait]) tips = CONTROL_TIPS[wait];
    else if (sel === exit_row) tips = [SHORTCUT, "IN A GAME THEY CLOSE IT (THE BUTTONS HELD 1 S)"];
    else if (sel === menu_row) tips = [SHORTCUT, "IN A GAME THEY OPEN THE EMULATOR'S MENU (HELD 1 S)"];
    else if (sel === osd_row) tips = [SHORTCUT, "IN A GAME THEY OPEN THE FliperOS OSD MENU (HELD 1 S)"];
    else if (sel === guide_row) tips = ["LEFT/RIGHT: AUTO, THE ARCADE PANEL OR A JOYPAD",
      v.mode === "auto" ? "AUTO: THE GUIDE FOLLOWS THE PLAYER 1 CONTROLLER" : "THE GUIDE DRAWS ITS BUTTONS"];
    else if (sel === layout_row && v.follow) tips = ["THE LAYOUT OF THE PLAYER 1 CONTROLLER", "CHANGE IT IN SETUP > JOYSTICKS > CONTROLLERS"];
    else if (sel === layout_row && joypad) tips = ["LEFT/RIGHT: THE VIDEOGAME OF THE JOYPAD", "THE GUIDE DRAWS ITS BUTTONS"];
    else if (sel === layout_row) tips = ["LEFT/RIGHT: THE SHAPE OF THE PANEL", "THE GUIDE DRAWS ONLY THE BUTTONS IT HAS"];
    else if (sel === reset_row && col === 1) tips = ["SELECT: SAVE AND LEAVE", "EACH CHANGE ALREADY WORKS   LEFT: RESET"];
    else if (sel === reset_row) tips = ["SELECT: THE FUNCTIONS GO BACK TO THE DEFAULTS", "THE GAME SHORTCUTS AND THE LAYOUT STAY"];
    else tips = ["SELECT: CHANGE   DELETE: NONE   LEFT/RIGHT: COLUMN", "A BUTTON IN USE SWAPS WITH THE OLD ONE   BACK: DONE"];
    y = y0 + (reset_row + 1) * rh + BUTTONS_GAP + 2;
    tiny.centered(ui, tips[0], wait ? T.YELLOW : T.COMMENT, WW() >> 1, y + 3);
    tiny.centered(ui, tips[1], T.COMMENT, WW() >> 1, y + 10);
  }
  V.draw_controls = draw_controls;

  // The pick of the shortcut that closes the game, opens the emulator's menu
  // or the OSD's (ov.which): the key (the next one pressed) or the controls
  // held together, with the time left. The counting comes done (ov.held: the
  // names held, ov.fill: how much of the 1 s, ov.left: the seconds left).
  function draw_capture(fe, ui, now) {
    const ov = fe.ov || {};
    const pw = Math.min(250, WW() - 6), ph = 110, px = (WW() - pw) >> 1, py = (HH() - ph) >> 1;
    card(ui, [px, py, pw, ph]);
    const does = { menu: "OPENS THE EMULATOR'S MENU", osd: "OPENS THE OSD MENU" }[ov.which] || "CLOSES THE GAME";
    if (fe.overlay === "exitkey") {
      W.centered(ui, "PRESS THE KEY", T.FG, py + 10);
      tiny.centered(ui, "ON THE KEYBOARD THAT " + does, T.COMMENT, WW() >> 1, py + 24);
      // A key drawn, blinking.
      const kx = (WW() >> 1) - 16, ky = py + 36;
      W.block(ui, [kx, ky, 32, 28], T.BG_DEEP, null);
      D.rect(ui, ipmod(now * 2, 2) ? T.PINK : T.PURPLE, [kx, ky, 32, 28], 2);
      D.rect(ui, T.LINE, [kx + 3, ky + 3, 26, 18], 1);
      W.text(ui, "?", T.YELLOW, kx + 12, ky + 8);
      tiny.centered(ui, "BACK ON THE PANEL: CANCEL", T.COMMENT, WW() >> 1, py + 72);
    } else {
      W.centered(ui, "HOLD THE BUTTONS", T.FG, py + 10);
      tiny.centered(ui, "2 OR MORE TOGETHER FOR 1 S - ANY PLAYERS", T.COMMENT, WW() >> 1, py + 24);
      const names = ov.held || "";
      W.centered(ui, names ? fit(names, pw - 12) : "...", T.YELLOW, py + 40);
      // The bar of how much was held.
      const bx = px + 30, bw = pw - 60;
      W.block(ui, [bx, py + 56, bw, 8], T.BG_DEEP, null);
      if (names) ui.fill(T.GREEN, [bx, py + 56, pyround(bw * (ov.fill || 0)), 8]);
      D.rect(ui, T.LINE, [bx, py + 56, bw, 8], 1);
      tiny.centered(ui, "HELD 1 SECOND IN A GAME, THEY " + does.replace("S ", " "), T.COMMENT, WW() >> 1, py + 72);
    }
    tiny.centered(ui, "NOTHING PRESSED: KEEPS AS IT WAS IN " + (ov.left != null ? ov.left : 8) + " S", T.ORANGE, WW() >> 1, py + 90);
  }
  V.draw_capture = draw_capture;

  // ── The SONAR (the online radar, gui/feradar.py): its question, the ONLINE
  // pick (PARTY or DUEL in FT), the Matchmaker's gloves and the notice bar
  // (gui/onlinebar.py, the OSD's in a game), with feview's and onlinebar's sums ──
  const pymodf = (x, m) => ((x % m) + m) % m;
  const glove_url = () => T.icon_url("matchmaker/gloves_tile.png");
  // The gloves (icons/matchmaker/gloves_tile) centred on (cx, cy): "on" in
  // their colours, "off" in one colour with the drawing's dark cut out, "dark"
  // in the pressed tile's green.
  const GLOVE_CUT = 0.45;
  const GLOVES = {};
  function gloves_icon(ui, cx, cy, mode) {
    mode = mode || "on";
    let img = GLOVES[mode];
    if (!img) {
      const base = root.PG.image(glove_url());
      if (!base) return;
      img = base.subsurface(base.get_bounding_rect());
      if (mode !== "on") {
        const color = mode === "dark" ? T.SPACE : T.COMMENT;
        for (let y = 0; y < img.h; y++) {
          for (let x = 0; x < img.w; x++) {
            const [r, g, b, a] = img.get_at([x, y]);
            if (a) img.set_at([x, y], Math.max(r, g, b) / 255 < GLOVE_CUT ? [0, 0, 0, 0] : [color[0], color[1], color[2], 255]);
          }
        }
      }
      GLOVES[mode] = img;
    }
    ui.blit(img, [cx - (img.w >> 1), cy - (img.h >> 1)]);
  }

  // The gloves of a tile in focus, on the beat of the Matchmaker's 3 2 1.
  const GLOVE_IN = [5, 3, 1], GLOVE_STEP = 0.06, GLOVE_CYCLE = 1.0, GLOVE_FLASH = 0.08, GLOVE_MARKS = 0.45;
  const GLOVE_RECOIL = [0.62, 0.68];
  const GLOVE_TICKS = [[0, -7], [0, -6], [0, -5], [-3, -5], [-3, -4], [-2, -4], [-2, -3], [3, -5], [2, -4]];
  let gloveParts;
  function glove_parts() {
    if (gloveParts !== undefined) return gloveParts;
    const img = root.PG.image(glove_url());
    if (!img) {
      if (root.PG.image.failed(glove_url())) gloveParts = null;
      return null;
    }
    const w = img.w, h = img.h, alpha = (x, y) => img.get_at([x, y])[3];
    const rows = [];
    for (let y = 0; y < h; y++) {
      let n = 0;
      for (let x = 0; x < w; x++) if (alpha(x, y)) n++;
      if (n >= 6) rows.push(y);
    }
    gloveParts = null;
    if (!rows.length) return null;
    const top = rows[0], bottom = rows[rows.length - 1];
    const cols = [];
    for (let x = 0; x < w; x++) {
      for (let y = top; y <= bottom; y++) if (alpha(x, y)) { cols.push(x); break; }
    }
    const gap = [];
    for (let x = cols[0]; x < cols[cols.length - 1]; x++) if (!cols.includes(x)) gap.push(x);
    if (!gap.length) return null;
    const lo = gap[0], hi = gap[gap.length - 1];
    gloveParts = [img.subsurface([cols[0], top, lo - cols[0], bottom - top + 1]),
      img.subsurface([hi + 1, top, cols[cols.length - 1] - hi, bottom - top + 1])];
    return gloveParts;
  }

  function gloves_bump(ui, cx, cy, now, pressed) {
    const parts = glove_parts();
    if (!parts) { gloves_icon(ui, cx, cy, "on"); return; }
    const [left, right] = parts;
    const touch = GLOVE_IN.length * GLOVE_STEP;
    let away = 0, marks = null;
    if (pressed != null) marks = pressed < GLOVE_FLASH ? T.FG : T.YELLOW;
    else {
      const t = pymodf(now, GLOVE_CYCLE);
      if (t < touch) away = GLOVE_IN[Math.trunc(t / GLOVE_STEP)];
      else if (t < touch + GLOVE_FLASH) marks = T.FG;
      else if (t < touch + GLOVE_MARKS) marks = T.YELLOW;
      else if (GLOVE_RECOIL[0] <= t && t < GLOVE_RECOIL[1]) away = 1;
      else if (t >= GLOVE_CYCLE - touch) {
        away = GLOVE_IN[Math.min(GLOVE_IN.length - 1, GLOVE_IN.length - 1 - Math.trunc((t - GLOVE_CYCLE + touch) / GLOVE_STEP))];
      }
    }
    const y = cy - Math.floor(left.h / 2) + 2;
    ui.blit(left, [cx - left.w - away, y]);
    ui.blit(right, [cx + away, y]);
    if (marks) for (const [dx, dy] of GLOVE_TICKS) ui.fill(marks, [cx + dx, y + dy, 1, 1]);
  }
  Object.assign(V, { gloves_icon, gloves_bump });

  // onlinebar.radar: the pixel radar, the sweep with its trail and the blips.
  const RADAR_PERIOD = 1.5, RING_PERIOD = 1.1, HOLD_SECONDS = 3.0;
  const RADAR_COLORS = [[0x0E, 0x2A, 0x1A], [0x1E, 0x5A, 0x34], [0x2E, 0x8C, 0x4E], [0x50, 0xFA, 0x7B], [0xD8, 0xFF, 0xE0]];
  const BLIPS = [[0.7, 1.1], [0.45, 3.9]];
  function radar(ui, cx, cy, r, angle, rings) {
    const [dark, mid, ring, lit, white] = RADAR_COLORS;
    D.circle(ui, dark, [cx, cy], r);
    if (rings) {
      D.circle(ui, mid, [cx, cy], r, 1);
      if (r >= 9) D.circle(ui, mid, [cx, cy], Math.floor(r * 5 / 9), 1);
      D.line(ui, mid, [cx - r + 1, cy], [cx + r - 1, cy]);
      D.line(ui, mid, [cx, cy - r + 1], [cx, cy + r - 1]);
    }
    const trail = [[0.0, lit], [0.12, ring], [0.24, ring], [0.36, mid], [0.5, mid]];
    for (const [back, color] of trail.slice().reverse()) {
      const a = angle - back;
      for (const k of [0.0, 0.06]) {
        D.line(ui, color, [cx, cy], [cx + pyround(Math.cos(a - k) * (r - 1)), cy + pyround(Math.sin(a - k) * (r - 1))]);
      }
    }
    const size = r < 10 ? 2 : 3;
    for (const [dist, at] of BLIPS) {
      const since = pymodf(angle - at, 2 * Math.PI);
      if (since < 2.2) {
        const color = since < 0.3 ? white : since < 1.0 ? lit : ring;
        const bx = cx + pyround(Math.cos(at) * r * dist), by = cy + pyround(Math.sin(at) * r * dist);
        D.rect(ui, color, [bx - 1, by - 1, size, size]);
      }
    }
    D.circle(ui, ring, [cx, cy], r, 1);
    ui.set_at([cx, cy], white);
  }
  V.radar = radar;

  // The SONAR question (after the controls guide, with a network): whole
  // sentences in the small font; \x01 the favourites' little star, \x02 the
  // Matchmaker's gloves, \x03START\x03 a button's name drawn as a key.
  const TINY_STAR = ["..Y..", "YYYYY", ".YYY.", ".Y.Y.", "Y...Y"];
  const TINY_GLOVES = ["..RRR...BBB..", "FRRRRR.BBBBBF", "FRRRRR.BBBBBF", "FRRRRR.BBBBBF", "..RRR...BBB.."];
  const RADAR_TITLE = "TURN ON THE SONAR?";
  const RADAR_ASK = ["THE SONAR IS YOUR BRIDGE TO THE MATCHMAKER: A QUICK,",
    "CASUAL MATCH ONLINE WITHOUT LEAVING THE FRONTEND.",
    "WHILE YOU PLAY, THE \x02MATCHMAKER SHOWS WHICH GAME",
    "YOU ARE IN, AND OTHER PLAYERS CAN ASK TO JOIN YOU.",
    "",
    "WHEN SOMEONE OPENS A MATCH IN ONE OF YOUR \x01FAVOURITE",
    "GAMES (THE SAME AS THE MATCHMAKER'S), A NOTICE POPS",
    "UP: HOLD \x03START\x03 FOR 3 SECONDS AND THE MATCHMAKER",
    "TAKES YOU INTO IT.",
    "",
    "WANT MORE? DUELS WITH A SCOREBOARD, OPEN PARTIES AND",
    "THE LOBBY ARE IN THE MATCHMAKER ITSELF.",
    "",
    "TURN IT OFF ANYTIME: TAB > SONAR, OR THE OSD MENU."];

  function tiny_key(ui, label, x, y) {
    const w = tiny.width(label) + 6, top = y - 2, h = 9;
    ui.fill(T.FG, [x + 1, top, w - 2, h - 1]);
    ui.fill(T.FG, [x, top + 1, w, h - 3]);
    ui.fill(T.COMMENT, [x + 1, top + h - 1, w - 2, 1]);
    ui.fill(T.COMMENT, [x, top + h - 2, 1, 1]);
    ui.fill(T.COMMENT, [x + w - 1, top + h - 2, 1, 1]);
    tiny.text(ui, label, T.BG_DEEP, x + 3, y);
    return w;
  }

  function tiny_line(ui, line, color, x, y) {
    for (const part of line.split(/(\x01|\x02|\x03[^\x03]*\x03)/)) {
      if (part.startsWith("\x03")) x += tiny_key(ui, part.replace(/\x03/g, ""), x + 1, y) + 3;
      else if (part === "\x01" || part === "\x02") {
        const art = part === "\x01" ? TINY_STAR : TINY_GLOVES;
        art.forEach((row, r) => [...row].forEach((ch, c) => { if (ch !== ".") ui.fill(T.ICON_COLORS[ch], [x + c, y + r, 1, 1]); }));
        x += art[0].length + 3;
      } else if (part) x += tiny.text(ui, part, color, x, y) + 1;
    }
  }

  function draw_radarask(fe, ui, now) {
    const pw = 236, ph = 32 + 9 * RADAR_ASK.length + 34;
    const px = (WW() - pw) >> 1, py = (HH() - ph) >> 1;
    card(ui, [px, py, pw, ph]);
    radar(ui, px + 18, py + 17, 9, (now - fe.start) * 2 * 3.14159 / RADAR_PERIOD);
    W.text(ui, RADAR_TITLE, T.FG, px + 32, py + 12);
    RADAR_ASK.forEach((line, i) => tiny_line(ui, line, T.COMMENT, px + 12, py + 32 + 9 * i));
    const sel = (fe.ov && fe.ov.sel) || 0;
    W.button(ui, "YES", (WW() >> 1) - 50, py + ph - 24, sel === 0, 88, "ok");
    W.button(ui, "NO", (WW() >> 1) + 50, py + ph - 24, sel === 1, 88, "cancel");
  }

  // ONLINE on a game with a versus scoreboard: PARTY (anyone who comes) or
  // DUEL (the FT on up and down; 0 is free play). ov: {sel, n, steps}.
  const FT_STEPS = [0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15];
  function draw_onlinepick(fe, ui, now) {
    const ov = fe.ov || {};
    const sel = ov.sel || 0, n = ov.n != null ? ov.n : 5, steps = ov.steps || FT_STEPS;
    const pw = 236, ph = 132, px = (WW() - pw) >> 1, py = (HH() - ph) >> 1;
    card(ui, [px, py, pw, ph]);
    W.centered(ui, "PLAY ONLINE", T.FG, py + 8);
    const size = 64, gap = 20, x0 = (WW() >> 1) - size - (gap >> 1), ty = py + 32;
    for (const i of [0, 1]) {
      const x = x0 + i * (size + gap), on = sel === i;
      tile_frame(ui, [x, ty, size, size], on, now);
      D.rect(ui, on ? T.PINK : T.LINE, [x, ty, size, size], on ? 2 : 1);
      const cx = x + (size >> 1);
      if (i === 0) {
        popup_icon(ui, "link", cx, ty + 22, on, false, true, on ? now : null);
        W.text(ui, "PARTY", on ? T.FG : T.COMMENT, cx - (W.width("PARTY") >> 1), ty + size - 18);
        continue;
      }
      if (on) {
        ui.set_clip([x + 2, ty + 2, size - 4, 26]);
        gloves_bump(ui, cx, ty + 15, now);
        ui.set_clip(null);
      } else gloves_icon(ui, cx, ty + 15, "off");
      const label = n === 0 ? "FREE" : "FT" + n;
      W.text(ui, label, on ? T.YELLOW : T.COMMENT, cx - (W.width(label) >> 1), ty + 30);
      if (on) {
        ft_arrows(ui, cx, ty, size, n < steps[steps.length - 1], n > steps[0], now);
      }
      W.text(ui, "DUEL", on ? T.FG : T.COMMENT, cx - (W.width("DUEL") >> 1), ty + size - 18);
    }
    const hint = sel === 0 ? "ANYONE CAN JOIN. YOU PLAY WHILE YOU WAIT"
      : n === 0 ? "FREE PLAY, NO END. UP AND DOWN: FT" : "FIRST TO " + n + " WINS. UP AND DOWN: FT";
    tiny.centered(ui, tiny.fit(hint, pw - 12), T.COMMENT, WW() >> 1, py + ph - 12);
  }
  Object.assign(V, { draw_radarask, draw_onlinepick, FT_STEPS });

  // onlinebar.draw: the bar of a notice (join: a party in a favourite, START
  // held fills its line; local: a party or a link of a cabinet on the local
  // network, the bell in the circle; wait; update) on a transparent surface; wall: the
  // clock's time now (the spec's since and held are FliperOS's time.time()).
  const SCROLL_HOLD = 1.0, SCROLL_SPEED = 28.0;
  function scroll_offset(travel, now) {
    if (travel <= 0) return 0;
    const run = travel / SCROLL_SPEED, t = pymodf(now, 2 * (SCROLL_HOLD + run));
    if (t < SCROLL_HOLD) return 0;
    if (t < SCROLL_HOLD + run) return pyround((t - SCROLL_HOLD) * SCROLL_SPEED);
    if (t < 2 * SCROLL_HOLD + run) return travel;
    return pyround(travel - (t - 2 * SCROLL_HOLD - run) * SCROLL_SPEED);
  }
  const bar_fade = (c, bg, k) => [0, 1, 2].map(i => pyround(bg[i] + (c[i] - bg[i]) * k));
  function bar_ring(behind) {
    if (behind < 15) return lerp_color(T.FG, T.PINK, behind / 15);
    if (behind < 110) return lerp_color(T.PINK, T.PURPLE, (behind - 15) / 95);
    if (behind < 230) return lerp_color(T.PURPLE, T.COMMENT, (behind - 110) / 120);
    return T.COMMENT;
  }
  const circles = new Map();
  function circle_pixels(cx, cy, rx, outer, par, small) {
    const key = [cx, cy, rx, outer, par, small].join(",");
    if (circles.has(key)) return circles.get(key);
    const inner = outer - (small ? 2 : 2.5), disc = [], ring = [];
    for (let py = Math.floor(cy - outer); py < Math.ceil(cy + outer); py++) {
      for (let px = Math.floor(cx - rx); px < Math.ceil(cx + rx); px++) {
        const dx = (px + 0.5 - cx) * par, dy = py + 0.5 - cy, d = Math.hypot(dx, dy);
        if (d >= outer) continue;
        if (d < inner) disc.push([px, py]);
        else ring.push([px, py, Math.atan2(dy, dx) * 180 / Math.PI]);
      }
    }
    if (circles.size > 16) circles.clear();
    circles.set(key, [disc, ring]);
    return [disc, ring];
  }
  function bar_fill(spec, wall) {
    let fill = Number(spec.fill) || 0;
    const held = spec.held;
    if (typeof held === "number") fill = Math.max(fill, (wall - held) / HOLD_SECONDS);
    return clamp01(fill);
  }
  const bar_clock = s => { s = Math.max(0, Math.trunc(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
  const rgba = (c, a) => [c[0], c[1], c[2], a];

  // onlinebar.NOTES: the frontend's toasts that come in the bar (fe.say):
  // the say text -> [icon, head, the line below]; note_of gives the bar's spec.
  const NOTES = {
    "SONAR ON": ["sonar", "SONAR ON", "PARTIES IN YOUR FAVOURITES SHOW UP HERE"],
    "SONAR OFF": ["sonar_off", "SONAR OFF", "TAB > SONAR TURNS IT BACK ON"],
    "TIME IS UP - INSERT COIN": ["coin", "TIME IS UP", "INSERT COIN"],
  };
  const NOTE_SECONDS = 3.0;
  function note_of(text) {
    const n = NOTES[text];
    return n ? { kind: "note", icon: n[0], head: n[1], text: n[2] } : null;
  }
  // onlinebar.toast_of / warn_of: any say (the balloon and only the text) and the Matchmaker's box.
  const toast_of = text => note_of(text) || { kind: "note", icon: "toast", head: "", text: String(text) };
  const warn_of = text => ({ kind: "note", icon: "warn", head: "", text: String(text) });

  // ── The notification slot's queue (onlinebar.slot_push / slot_head) ──
  // An item is [spec, seconds, since (null: waiting), origin]. A new notice of
  // the same family (the toast, SONAR ON/OFF...) takes the place of the one in
  // the queue, even the one on screen; the others wait their turn.
  const slot_family = spec => String(spec.icon || spec.kind || "").replace("_off", "");
  function slot_push(queue, spec, seconds, origin) {
    const item = [spec, seconds, null, origin == null ? null : origin];
    const i = queue.findIndex(old => slot_family(old[0]) === slot_family(spec));
    if (i >= 0) queue[i] = item;
    else queue.push(item);
    return item;
  }
  function slot_head(queue, now) {
    while (queue.length && queue[0][2] != null && now - queue[0][2] >= queue[0][1]) queue.shift();
    return queue.length ? queue[0] : null;
  }
  // onlinebar.line_room / hold_seconds: the text's room in the bar, and the time
  // a text that does not fit needs to run to its end.
  const line_room = Wd => Wd - 2 * Math.min(T.SAFE_X, Math.floor(Wd / 20)) - 36;
  const hold_seconds = (seconds, travel) => travel <= 0 ? seconds : Math.max(seconds, 2 * SCROLL_HOLD + travel / SCROLL_SPEED);
  // The icons of the toast and of the notice, in pixels (onlinebar.TOAST_ICON, WARN_ICON).
  const TOAST_ICON = [".###########.", "#############", "#############", "###.##.##.###", "#############",
    "#############", ".###########.", "...###.......", "...##........", "...#........."];
  const MINI_TOAST = [".#####.", "#######", "#.#.#.#", "#######", ".#####.", ".##....", ".#....."];
  const WARN_ICON = [".......OO.......", ".......OO.......", "......OOOO......", "......OFFO......",
    ".....OOFFOO.....", ".....OOFFOO.....", "....OOOFFOOO....", "....OOOFFOOO....",
    "...OOOOFFOOOO...", "...OOOOOOOOOO...", "..OOOOOFFOOOOO..", "..OOOOOFFOOOOO..",
    ".OOOOOOOOOOOOOO.", ".OOOOOOOOOOOOOO."];
  const MINI_WARN = ["...OO...", "...OO...", "..OFFO..", "..OFFO..", ".OOFFOO.", ".OOOOOO.", "OOOFFOOO", "OOOOOOOO"];
  function bar_pixels(ui, rows, cx, cy, colors) {
    const ox = cx - (rows[0].length >> 1), oy = cy - (rows.length >> 1);
    rows.forEach((row, j) => [...row].forEach((c, i) => { if (c !== ".") ui.fill(rgba(colors[c], 255), [ox + i, oy + j, 1, 1]); }));
  }
  // onlinebar.coin: the 13x13 coin centred on (cx, cy): the edge, the rim and the slot.
  function bar_coin(ui, cx, cy, color, back) {
    const rim = bar_fade(color, back, 0.45);
    D.circle(ui, rgba(color, 255), [cx, cy], 6);
    D.circle(ui, rgba(rim, 255), [cx, cy], 4);
    D.circle(ui, rgba(color, 255), [cx, cy], 3);
    ui.fill(rgba(rim, 255), [cx, cy - 2, 1, 5]);
  }

  // onlinebar.bar_fade / bar_box: every notice bar ends in a gradient after its text.
  const BAR_FADE = 24;
  const bar_end = Wd => Wd >= 200 ? BAR_FADE : BAR_FADE >> 1;
  function bar_box(ui, rect, fade, alpha) {
    const [x, y, w, h] = rect;
    if (!fade || w <= fade + 2) {
      ui.fill(rgba(T.BG_DEEP, alpha), rect);
      D.rect(ui, rgba(T.PURPLE, 255), rect, 1);
      return;
    }
    const bw = w - fade, right = x + bw;
    ui.fill(rgba(T.BG_DEEP, alpha), [x, y, bw, h]);
    for (let i = 0; i < fade; i++) {
      const k = 1 - (i + 1) / (fade + 1);
      ui.fill(rgba(T.BG_DEEP, pyround(alpha * k)), [right + i, y + 1, 1, h - 2]);
      ui.fill(rgba(T.PURPLE, pyround(255 * k)), [right + i, y, 1, 1]);
      ui.fill(rgba(T.PURPLE, pyround(255 * k)), [right + i, y + h - 1, 1, 1]);
    }
    ui.fill(rgba(T.PURPLE, 255), [x, y, bw, 1]);
    ui.fill(rgba(T.PURPLE, 255), [x, y + h - 1, bw, 1]);
    ui.fill(rgba(T.PURPLE, 255), [x, y, 1, h]);
  }

  function onlinebar(ui, spec, now, star, wall) {
    const Wd = ui.w, Hd = ui.h, small = Wd < 200 || Hd < 200;
    const safe_x = Math.min(T.SAFE_X, Math.floor(Wd / 20)), safe_y = Math.min(T.SAFE_Y, Math.floor(Hd / 24));
    const height = small ? 16 : 24, rx = height / 2;
    const x0 = safe_x, width = Wd - 2 * safe_x, y0 = Hd - safe_y - height;
    const cx = x0 + rx, cy = y0 + height / 2;
    let right = x0 + width;
    const wait = spec.kind === "wait", update = spec.kind === "update", note = spec.kind === "note";
    const icon = spec.icon;
    const tx = pyround(cx + rx) + (small ? 4 : 6);
    let side, fill = 0;
    if (wait) side = spec.since ? bar_clock(wall - Number(spec.since)) : "";
    else if (update) side = "AFTER THIS GAME";
    else if (note) side = "";
    else { fill = bar_fill(spec, wall); side = fill >= 1 ? "JOINING..." : "HOLD START TO JOIN"; }
    const why = note ? "" : String(spec.why || "");
    if (why) { fill = 0; side = why; }
    const head = String(spec.head || "");
    let accent = wait ? T.GREEN : update ? T.ORANGE : T.YELLOW;
    if (note) accent = icon === "sonar" ? T.GREEN : icon === "sonar_off" ? T.COMMENT : T.ORANGE;
    let parts;
    if (wait) parts = [[String(spec.game || ""), T.CYAN], ["  " + String(spec.places || ""), T.GREEN]];
    else if (update || note) parts = [[String(spec.text || ""), T.FG]];
    else {
      const tag = String(spec.tag || "");
      parts = [[String(spec.nick || "").toUpperCase(), T.YELLOW], [tag ? "#" + tag : "", bar_fade(T.YELLOW, T.BG_DEEP, 0.55)],
        ["  " + String(spec.game || ""), T.CYAN]];
    }
    const imgs = [];
    for (const [text, color] of parts) {
      if (!text.trim()) continue;
      if (small) {
        const img = new Surface(tiny.width(text.toUpperCase()) + 1, 6);
        tiny.text(img, text.toUpperCase(), color, 0, 0);
        imgs.push(img);
      } else imgs.push(T.font().render(text, color));
    }
    const line = new Surface(Math.max(1, imgs.reduce((s, i) => s + i.w, 0)), Math.max(1, ...imgs.map(i => i.h)));
    let x = 0;
    for (const img of imgs) { line.blit(img, [x, 0]); x += img.w; }
    // The bar ends after the text, in the gradient (bar_box); a text that does not fit runs in it all.
    const fade = bar_end(Wd);
    const need = Math.max(imgs.length ? line.w : 0, tiny.width(head) + (side ? 8 + tiny.width(side) : 0));
    right = Math.min(right, tx + need + 6 + fade);
    const aw = right - 6 - tx - fade;
    bar_box(ui, [pyround(cx), y0, right - pyround(cx), height], fade, 232);
    ui.set_clip([tx, y0 + 1, Math.max(0, aw + fade), height - 2]);
    tiny.text(ui, tiny.fit(head, Math.max(0, aw - tiny.width(side) - 8)), accent, tx, y0 + (small ? 2 : 4));
    tiny.text(ui, side, T.FG, tx + aw, y0 + (small ? 2 : 4), true);
    // (no head, the toast and the notice: the line in the middle)
    const ly = note && !head ? (height - line.h) >> 1 : (small ? 8 : 12);
    ui.blit(line, [tx - scroll_offset(line.w - aw, now), y0 + ly]);
    if (!wait && !update && !note && !why) {
      const ly = y0 + height - 3;
      ui.fill(rgba(T.LINE, 255), [tx, ly, Math.max(0, aw), 1]);
      if (fill > 0) ui.fill(rgba(T.GREEN, 255), [tx, ly - 1, pyround(aw * Math.min(1, fill)), 2]);
    }
    ui.set_clip(null);
    const [disc, ring] = circle_pixels(cx, cy, rx, height / 2, 1.0, small);
    for (const [px, py] of disc) ui.fill(rgba(T.BG_DEEP, 240), [px, py, 1, 1]);
    const head_ang = pymodf(-90 + 360 * now / RING_PERIOD, 360);
    for (const [px, py, ang] of ring) {
      const behind = pymodf(head_ang - ang, 360);
      let color;
      if (wait || (note && icon === "sonar")) color = behind < 40 ? T.GREEN : RADAR_COLORS[2];
      else if (note && icon === "sonar_off") color = T.COMMENT;
      else if (note && icon === "toast") color = bar_ring(behind);
      else if (update || note) color = behind < 40 ? T.ORANGE : bar_fade(T.ORANGE, T.BG_DEEP, 0.4);
      else color = bar_ring(behind);
      ui.fill(rgba(color, 255), [px, py, 1, 1]);
    }
    if (wait || (note && icon === "sonar")) radar(ui, pyround(cx), pyround(cy), small ? 5 : 8, now * 2 * Math.PI / RADAR_PERIOD);
    else if (note && icon === "sonar_off") radar(ui, pyround(cx), pyround(cy), small ? 5 : 8, 0.0);    // (still: no blip lit)
    else if (note && icon === "toast") bar_pixels(ui, small ? MINI_TOAST : TOAST_ICON, pyround(cx), pyround(cy), { "#": T.PINK });
    else if (note && icon === "warn") bar_pixels(ui, small ? MINI_WARN : WARN_ICON, pyround(cx), pyround(cy), { O: T.ORANGE, F: T.FG });
    else if (note) bar_coin(ui, pyround(cx), pyround(cy), T.YELLOW, T.BG_DEEP);
    else if (update) {
      const r = small ? 3 : 5, c = rgba(T.ORANGE, 255), ax = pyround(cx), ay = pyround(cy);
      ui.fill(c, [ax - 1, ay - r, 2, r]);
      for (let i = 0; i < r; i++) ui.fill(c, [ax - r + i, ay + i - 1, 2 * (r - i), 1]);
      ui.fill(c, [ax - r, ay + r, 2 * r, 1]);
    } else if (spec.kind === "local") {
      const swing = [0, 1, 0, -1][ipmod(now * 6, 4)];
      bell_icon(ui, pyround(cx) + swing, pyround(cy), T.YELLOW);
    } else if (star) {
      const s = small ? transform.scale(star, [8, 8]) : star;
      ui.blit(s, [pyround(cx) - (s.w >> 1), pyround(cy) - (s.h >> 1)]);
    }
    return height;
  }

  // The SONAR's notice in the frontend: the OSD's bar (with the Matchmaker's star).
  function draw_radar_notice(fe, ui, spec, now) {
    onlinebar(ui, spec, now, root.PG.image(T.icon_url("matchmaker/fav_12.png")), Date.now() / 1000);
  }
  // feview.slot_adopt: the slot's queue (fe.slot) with the new notices: the say
  // (fe.toast: the text and until when) and the Matchmaker's box (fe.message).
  // They come in with the time they had (NOTE_SECONDS at least), counted only
  // once they show; a notice cleared (null) leaves the queue.
  function slot_adopt(fe, now) {
    const queue = fe.slot || (fe.slot = []);
    const seen = fe.slot_seen || (fe.slot_seen = {});
    for (const [attr, make] of [["toast", toast_of], ["message", warn_of]]) {
      const v = fe[attr];
      const key = v ? v[0] + "|" + v[1] : null;
      if (key === (seen[attr] === undefined ? null : seen[attr])) continue;
      seen[attr] = key;
      if (!v) {
        for (let i = queue.length - 1; i >= 0; i--) if (queue[i][3] === attr) queue.splice(i, 1);
        continue;
      }
      const left = v[1] - now;
      if (left > 0) slot_push(queue, make(v[0]), Math.max(left, NOTE_SECONDS), attr);
    }
    return queue;
  }
  // feview.slot_shown: the item comes on screen; its clock starts and a text
  // that does not fit gets the time to run to its end. Returns its age.
  function slot_shown(item, now) {
    if (item[2] == null) {
      item[2] = now;
      item[1] = hold_seconds(item[1], T.font().render(String(item[0].text || ""), T.FG).w - line_room(WW()));
    }
    return now - item[2];
  }
  // The slot's notice over the SDK's menu (app.js overMenu), as on the page.
  function note_over(fe, back, now) {
    const item = slot_head(slot_adopt(fe, now), now);
    if (!item || fe.music_on_air) return;
    const top = new Surface(WW(), HH());
    draw_radar_notice(fe, top, item[0], slot_shown(item, now));
    back.blit(top, [0, 0]);
  }
  Object.assign(V, { onlinebar, draw_radar_notice, note_of, toast_of, warn_of, note_over, slot_push, slot_head, NOTE_SECONDS });

  // ── Tab > Hidden games ──
  function draw_hidden(fe, ui, now) {
    const pw = Math.min(236, WW() - 4), ph = 224, px = (WW() - pw) >> 1, py = Math.max(8, (HH() - ph) >> 1);
    card(ui, [px, py, pw, ph]);
    ui.blit(W.big("HIDDEN GAMES", 1, W.LABEL), [px + 10, py + 8]);
    const rows = fe.ov.rows || [], sel = fe.ov.sel;
    if (!rows.length) { tiny.centered(ui, fe.ov.loading ? "LOOKING..." : "NO HIDDEN GAMES", T.COMMENT, px + (pw >> 1), py + (ph >> 1)); return; }
    const shown = Math.floor((ph - 34) / 15);
    const top = Math.max(0, Math.min(sel - (shown >> 1), rows.length - shown));
    for (let i = top; i < Math.min(rows.length, top + shown); i++) {
      const r = rows[i], y = py + 26 + (i - top) * 15, on = i === sel;
      tile_frame(ui, [px + 8, y, pw - 16, 14], on, now);
      D.rect(ui, on ? T.PINK : T.LINE, [px + 8, y, pw - 16, 14], on ? 2 : 1);
      eye(ui, px + 19, y + 7, on ? T.PURPLE : T.LINE, true);
      const label = tiny.fit(String(r.folder).toUpperCase(), 70);
      tiny.text(ui, label, on ? T.CYAN : T.LINE, px + pw - 14, y + 5, true);
      const room = pw - 16 - 28 - tiny.width(label) - 10;
      if (on) ticker(ui, text_img(String(r.title).toUpperCase(), T.FG), px + 30, y + 3, room, now);
      else W.text(ui, fit(r.title, room), T.COMMENT, px + 30, y + 3);
    }
    if (rows.length > shown) W.scrollbar(ui, px + pw - 6, py + 26, shown * 15 - 1, top, shown, rows.length);
  }

  // ── The game's achievements (the game menu's trophy) ──
  const CHEEVO_ROW = 21;

  function draw_cheevos(fe, ui, now) {
    const g = fe.ov.game;
    page_frame(ui, fit(short_title(g), page_room()) || "Game");
    const y0 = 34, right = SX() + SW();
    const rows = fe.ov.list;
    if (fe.ov.loading || !rows || !rows.length) {
      const box = [SX(), y0, SW(), HH() - 12 - y0];
      W.block(ui, box, T.BG_DEEP, null);
      let msg, color;
      if (fe.ov.loading) { hourglass(ui, now - (fe.ov.t0 || now)); return; }
      if (fe.ov.error) { msg = "NO ANSWER FROM RETROACHIEVEMENTS.ORG"; color = T.ORANGE; }
      else { msg = "NO ACHIEVEMENTS"; color = T.COMMENT; }
      tiny.centered(ui, msg, color, SX() + (SW() >> 1), y0 + (box[3] >> 1) - 2);
      return;
    }
    const done = rows.filter(a => a.earned).length;
    const points = rows.filter(a => a.earned).reduce((s, a) => s + a.points, 0);
    trophy_icon(ui, SX() + 8, y0 + 4, 1);
    W.text(ui, done + "/" + rows.length, done === rows.length ? T.YELLOW : T.FG, SX() + 20, y0 + 1);
    tiny.text(ui, points + "/" + rows.reduce((s, a) => s + a.points, 0) + " POINTS", T.COMMENT, right, y0 + 3, true);
    const top = y0 + 16;
    const visible = Math.max(1, Math.floor((HH() - 12 - top) / CHEEVO_ROW));
    const sel = ((fe.ov.sel % rows.length) + rows.length) % rows.length;
    const first = Math.max(0, Math.min(sel - (visible >> 1), rows.length - visible));
    rows.slice(first, first + visible).forEach((a, i) => {
      const y = top + i * CHEEVO_ROW, on = first + i === sel;
      if (on) { W.block(ui, [SX(), y, SW(), CHEEVO_ROW - 2], T.LINE, null); D.rect(ui, T.PINK, [SX(), y, SW(), CHEEVO_ROW - 2], 1); }
      TROPHY.forEach((line, j) => [...line].forEach((c, k) => { if (c === "Y") ui.fill(a.earned ? T.YELLOW : T.COMMENT, [SX() + 4 + k, y + 3 + j, 1, 1]); }));
      const pts = String(a.points);
      tiny.text(ui, pts, a.earned ? T.CYAN : T.COMMENT, right - 4, y + 3, true);
      const tx = SX() + 15, tw = right - 10 - tiny.width(pts) - tx;
      if (on) {
        marquee(ui, a.title, T.PINK, tx, y + 2, tw, now);
        const img = new Surface(tiny.width(a.description) + 1, 6);
        tiny.text(img, a.description, T.FG, 0, 0);
        ticker(ui, img, tx, y + 12, right - 4 - tx, now);
      } else {
        W.text(ui, fit(a.title.toUpperCase(), tw), a.earned ? T.FG : T.COMMENT, tx, y + 2);
        tiny.text(ui, tiny.fit(a.description, right - 4 - tx), a.earned ? T.PURPLE : T.COMMENT, tx, y + 12);
      }
    });
    if (first > 0) D.polygon(ui, T.COMMENT, [[right - 2, top - 2], [right - 8, top - 2], [right - 5, top - 5]]);
    if (first + visible < rows.length) {
      const bottom = top + visible * CHEEVO_ROW;
      D.polygon(ui, T.COMMENT, [[right - 2, bottom], [right - 8, bottom], [right - 5, bottom + 3]]);
    }
  }

  // ── The clones dialog (full screen and grid) ──
  const CLONES_OPEN = 0.20, CLONES_CLOSE = 0.12, CLONES_FLASH = 0.14;
  const CLONES_HEAD = 30, CLONES_ROW = 14, CLONES_FOOT = 16;
  V.CLONES_OPEN = CLONES_OPEN; V.CLONES_CLOSE = CLONES_CLOSE; V.CLONES_FLASH = CLONES_FLASH;

  const clones_rows_max = () => Math.max(3, Math.floor((HH() - 2 * (T.SAFE_Y + 4) - CLONES_HEAD - CLONES_FOOT) / CLONES_ROW));
  V.clones_pos = (ov, now) => ov.prev + (ov.sel - ov.prev) * clamp01((now - ov.sel_t) / 0.04);

  function clones_geom(fe, ov) {
    if (!ov.geom) {
      const rows = ov.rows;
      const shown = Math.min(rows.length, clones_rows_max());
      const h = CLONES_HEAD + shown * CLONES_ROW + CLONES_FOOT;
      const title = short_title(rows[0][1]).toUpperCase();
      const widest = Math.max(W.width(title), ...rows.map(r => W.width(r[0])).filter(w => w <= 210));
      const w = Math.max(208, Math.min(SW() - 8, widest + 24));
      ov.geom = [[(WW() - w) >> 1, ((HH() - h) >> 1) - 4, w, h], shown];
    }
    return ov.geom;
  }

  function clones_progress(fe, ov) {
    if (fe.shot) return [1, false];
    const now = fe.abs_now, t0 = ov.t0;
    const close = ov.close_t || (ov.pick_t ? ov.pick_t + CLONES_FLASH : null);
    if (close == null || now < close) return [clamp01((now - t0) / CLONES_OPEN), false];
    const u0 = clamp01((close - t0) / CLONES_OPEN);
    return [u0 * (1 - clamp01((now - close) / CLONES_CLOSE)), true];
  }

  function clones_dim(fe, now) {
    const ov = fe.ov;
    if (fe.shot || !ov) return 160;
    const [u, closing] = clones_progress(fe, ov);
    return closing && ov.pick_t ? 160 : pyround(160 * clamp01(u * 1.4));
  }

  function clones_layer(fe, ov, ui, t) {
    const [rect, shown] = clones_geom(fe, ov);
    const [rx, ry, rw, rh] = rect;
    const rows = ov.rows, sel = ov.sel;
    card(ui, rect);
    const title = short_title(rows[0][1]).toUpperCase();
    ticker(ui, text_img(title, T.YELLOW), rx + 8, ry + 8, rw - 16, Math.max(0, fe.abs_now - ov.t0 - 0.5));
    tiny.text(ui, rows.length + " VERSIONS", T.COMMENT, rx + 8, ry + 20);
    let top = Math.max(0, Math.min(ov.top || 0, rows.length - shown));
    if (sel < top) top = sel; else if (sel >= top + shown) top = sel - shown + 1;
    ov.top = top;
    let lit = false;
    if (ov.pick_t && !fe.shot) { const age = fe.abs_now - ov.pick_t; lit = age < 0.035 || age >= 0.07; }
    const frameY = ry + CLONES_HEAD + pyround((V.clones_pos(ov, fe.abs_now) - top) * CLONES_ROW);
    const fr = [rx + 6, frameY, rw - 12, 12];
    if (lit) { ui.fill(T.PINK, fr); D.rect(ui, [255, 255, 255], fr, 1); }
    else { tile_frame(ui, fr, true, t); D.rect(ui, T.PINK, fr, 1); }
    const x = rx + 12, room = rw - 24 - (rows.length > shown ? 6 : 0);
    for (let k = top; k < top + shown; k++) {
      const y = ry + CLONES_HEAD + (k - top) * CLONES_ROW;
      const label = rows[k][0];
      if (k === sel) ticker(ui, text_img(label, lit ? T.SPACE : T.FG), x, y + 2, room, Math.max(0, fe.abs_now - Math.max(ov.t0, ov.sel_t) - 0.5));
      else W.text(ui, fit(label, room), T.CYAN, x, y + 2);
    }
    if (rows.length > shown) W.scrollbar(ui, rx + rw - 8, ry + CLONES_HEAD, shown * CLONES_ROW - 2, top, shown, rows.length);
    const foot = ry + rh - 12;
    tiny.text(ui, "1: SELECT   2: BACK", T.COMMENT, rx + 8, foot);
    const count = (sel + 1) + "/" + rows.length;
    tiny.text(ui, count, T.COMMENT, rx + rw - 8 - tiny.width(count), foot);
  }

  function draw_clones(fe, ui, t) {
    const ov = fe.ov;
    const [u] = clones_progress(fe, ov);
    if (u <= 0) return;
    if (u >= 1) { clones_layer(fe, ov, ui, t); return; }
    const rect = clones_geom(fe, ov)[0];
    const origin = ov.origin || [rect[0] + Math.floor(rect[2] / 2) - 20, rect[1] + Math.floor(rect[3] / 2) - 15, 40, 30];
    const q = Math.max(1, Math.ceil(u * 5 - 1e-6)) / 5;
    card(ui, [pyround(origin[0] + (rect[0] - origin[0]) * q), pyround(origin[1] + (rect[1] - origin[1]) * q),
      pyround(origin[2] + (rect[2] - origin[2]) * q), pyround(origin[3] + (rect[3] - origin[3]) * q)]);
  }

  // ── The Tab menu ──
  V.TRANSITIONS = { list: "doors", full: "mosaic", flow: "pop" };
  V.TRANSITION_CHOICES = { list: ["slide", "cascade", "drum", "blinds", "doors"], full: ["slide", "tv", "zoom", "mosaic", "curtain"],
    flow: ["slide", "flip", "fall", "explode", "pop"] };
  const TRANSITION_NAMES = { slide: "SLIDE", cascade: "CASCADE", drum: "SLOT DRUM", blinds: "BLINDS", doors: "DOUBLE DOOR",
    tv: "TV", zoom: "ZOOM", mosaic: "MOSAIC", curtain: "CURTAIN", flip: "CARD FLIP", fall: "FALLING CARDS",
    explode: "EXPLOSION", pop: "POP" };
  V.TRANSITION_NAMES = TRANSITION_NAMES;
  V.transition = fe => {
    const picked = (fe.transitions || {})[fe.mode];
    return (V.TRANSITION_CHOICES[fe.mode] || []).includes(picked) ? picked : V.TRANSITIONS[fe.mode] || "slide";
  };

  function eye(ui, cx, cy, c, crossed) {
    D.ellipse(ui, c, [cx - 7, cy - 4, 15, 9], 1);
    D.circle(ui, c, [cx, cy], 2);
    if (crossed) D.line(ui, c, [cx - 7, cy + 5], [cx + 7, cy - 5], 2);
  }

  function trash(ui, cx, cy, c) {
    ui.fill(c, [cx - 6, cy - 6, 13, 2]);
    ui.fill(c, [cx - 2, cy - 8, 5, 2]);
    D.polygon(ui, c, [[cx - 5, cy - 3], [cx + 5, cy - 3], [cx + 4, cy + 7], [cx - 4, cy + 7]]);
    for (const dx of [-2, 0, 2]) ui.fill(T.BG_DEEP, [cx + dx, cy - 1, 1, 6]);
  }
  V.trash = trash;

  function option_row(ui, rect, label, on, now) {
    const [x, y] = rect;
    tile_frame(ui, rect, on, now);
    D.rect(ui, on ? T.PINK : T.LINE, rect, on ? 2 : 1);
    W.text(ui, label, on ? T.FG : T.COMMENT, x + 28, y + 4);
  }

  const GAME_ITEMS = [["CLASSIFY", T.YELLOW], ["RENAME", T.CYAN], ["SCRAPE THIS GAME", T.GREEN],
    ["HIDE THIS GAME", T.PURPLE], ["DELETE THIS GAME", T.RED]];

  // The game's rows of the Tab, in order (feview.GAME_ROWS); SIMILAR GAMES only
  // where the theme has the filter's menu (fe.no_similar).
  const SIMILAR = 19, SIMILAR_ITEM = ["SIMILAR GAMES", T.CYAN, "THE LIST WITH THE GAMES MOST LIKE THIS ONE. THE FILTER MENU TAKES IT OFF"];
  V.game_rows = fe => [0, 1, 2, SIMILAR, 3, 4].filter(i => i !== SIMILAR || !fe.no_similar);
  const is_game_row = what => typeof what === "number" && (what < 5 || what === SIMILAR);

  // What each menu item does: the small text under the chosen one (the Tab's
  // in up to two lines, the game menu's in one). The same as feview.py's
  // (tests/test_themes.py checks); THEME and THEME SOUNDS are only here, and a
  // theme's own item brings its "hint".
  const GAME_HINTS = ["GENRE, PLAYERS, BUTTONS, CONTROL, YEAR, MAKER: THE FILTERS USE THEM",
    "THE NAME THE LIST SHOWS. THE GAME'S FILE STAYS THE SAME",
    "FETCH THE ART, VIDEO AND INFO OF THIS GAME FROM THE INTERNET",
    "TAKE IT OFF THE LIST. HIDDEN GAMES, BELOW, BRINGS IT BACK",
    "ERASE THE GAME'S FILES FROM THE DISK (IT ASKS FIRST)"];
  // A clone of a merged set (its file is the parent's zip, fe.tab_merged):
  // hiding is only the clone; deleting is the parent's zip, every clone with it.
  const MERGED_ITEMS = { 3: "HIDE THIS CLONE", 4: "DELETE PARENT ROM" };
  const MERGED_HINTS = { 3: "TAKE THIS CLONE OFF THE LIST. THE PARENT AND THE OTHER CLONES STAY",
    4: "THIS CLONE IS IN THE PARENT'S ZIP: ERASE THE PARENT ROM AND ALL ITS CLONES (IT ASKS FIRST)" };
  const FE_HINTS = { mode: "HOW THE GAMES SHOW: A LIST, FULL SCREEN ART OR A GRID",
    transition: "THE ANIMATION WHEN LEFT AND RIGHT CHANGE THE SYSTEM",
    clones: "THE OTHER VERSIONS OF A GAME (REGIONS, SETS, BOOTLEGS) UNDER IT",
    folders: "GAMES IN SUBFOLDERS SHOW AS FOLDERS THAT THE GREEN BUTTON OPENS",
    hidden: "THE GAMES YOU HID: PICK ONE TO BRING IT BACK",
    controls: "WHICH BUTTON DOES WHAT IN THE FRONTEND",
    sounds: "THE SOUNDS, THE MUSIC AND THE PREVIEW VOLUME",
    power: "ON: THE POWER BUTTON CLOSES THE GAME. OFF: IT DOES NOTHING IN GAMES",
    radar: "YOUR BRIDGE TO THE MATCHMAKER: CASUAL MATCHES ONLINE FROM HERE",
    commercial: "GAMES NEED A COIN: EACH COIN BUYS MINUTES OF PLAY",
    coin: "HOW MANY MINUTES OF PLAY EACH COIN BUYS",
    intro: "A VIDEO BEFORE THE FRONTEND OPENS: OFF, AT RANDOM OR ONE OF YOURS",
    tsounds: "ON: THE THEME'S OWN SOUNDS AND MUSIC TAKE THE FRONTEND'S PLACE",
    theme: "THE LOOK OF THE FRONTEND: LEFT AND RIGHT PICK ONE, THE GREEN BUTTON SWITCHES" };
  Object.assign(V, { GAME_HINTS, FE_HINTS });
  const HINT_ROW = 7;       // each row of the text under the label (the small font and the gap)

  // How many rows the text takes (up to rows: the rest runs on the last one).
  const hint_rows = (text, w, rows) => (text ? Math.min(rows || 2, hint_lines(text, w).length) : 0);

  function hint_lines(text, w) {
    const lines = [];
    for (const word of tiny.upper(text).split(/\s+/).filter(Boolean)) {
      if (lines.length && tiny.width(lines[lines.length - 1] + " " + word) <= w) lines[lines.length - 1] += " " + word;
      else lines.push(word);
    }
    return lines;
  }

  // A menu item's text in up to rows lines of the small font, grey with a
  // dark 1 pixel shadow (it reads on the chosen row's mosaic); what is left
  // goes on the last one, which runs (nothing cut).
  function draw_hint(ui, text, x, y, w, now, rows, color, center, noShadow) {
    if (!text) return;
    rows = rows || 2;
    if (!noShadow) draw_hint(ui, text, x + 1, y + 1, w, now, rows, T.BG_DEEP, center, true);
    color = color || T.COMMENT;
    let lines = hint_lines(text, w);
    if (lines.length > rows) lines = lines.slice(0, rows - 1).concat([lines.slice(rows - 1).join(" ")]);
    lines.forEach((line, i) => {
      const ly = y + i * HINT_ROW;
      if (tiny.width(line) > w) ticker(ui, tiny_img(line, color), x, ly, w, now);
      else if (center) tiny.centered(ui, line, color, x + (w >> 1), ly);
      else tiny.text(ui, line, color, x, ly);
    });
  }

  const hint_text = h => (h && typeof h === "object" ? h.en || "" : h || "");

  function option_hint(fe, sel) {
    if (Array.isArray(sel)) return fe.tab_hint ? fe.tab_hint(sel[1]) : "";
    if (typeof sel === "string") return hint_text(((fe.theme_items || [])[Number(sel.slice(1))] || {}).hint);
    if (typeof sel !== "number") return "";
    if (sel >= 0 && sel < 5) return (fe.tab_merged && MERGED_HINTS[sel]) || GAME_HINTS[sel];
    if (sel === SIMILAR) return SIMILAR_ITEM[2];
    const row = V.FE_OPTIONS[sel - 5];
    return row ? FE_HINTS[row[0]] || "" : "";
  }
  Object.assign(V, { draw_hint, option_hint });

  // The corner hourglass (widgets.py hourglass, the Setup's): something is
  // loading. The sand runs still and, every second, it turns over (180
  // degrees in 0.4 s).
  const HOURGLASS = ["FFFFFFFFF", ".FYYYYYF.", ".FYYYYYF.", "..FYYYF..", "...FYF...", "....F....",
    "...F.F...", "..F...F..", ".F..Y..F.", ".FYYYYYF.", "FFFFFFFFF"];
  let hourglassImg = null;
  function hourglass(ui, t, cx, cy) {
    cx = cx == null ? T.SAFE_X + T.SAFE_W - 8 : cx;
    cy = cy == null ? T.HEIGHT - 20 : cy;
    if (!hourglassImg) {
      const s = new Surface(HOURGLASS[0].length, HOURGLASS.length);
      HOURGLASS.forEach((row, y) => [...row].forEach((ch, x) => { if (ch !== ".") s.set_at([x, y], T.ICON_COLORS[ch]); }));
      hourglassImg = transform.scale(s, [s.w * 2, s.h * 2]);
    }
    const phase = ((t % 1) + 1) % 1;
    const angle = phase < 0.6 ? 0 : (phase - 0.6) / 0.4 * 180;
    const img = angle ? transform.rotate(hourglassImg, -angle) : hourglassImg;
    ui.blit(img, [cx - (img.w >> 1), cy - (img.h >> 1)]);
  }
  V.hourglass = hourglass;
  // The wait before a screen (the frontend's list, the Matchmaker): the corner
  // hourglass on the black screen and, to its left, what is loading, with 0 to
  // 3 dots (the shell's before the page, uishell.qml, in the same place).
  function loader(ui, t, label) {
    ui.fill(T.SPACE);
    const cx = T.SAFE_X + T.SAFE_W - 8, cy = T.HEIGHT - 20;
    hourglass(ui, t, cx, cy);
    if (label) tiny.text(ui, label + ".".repeat(ipmod(t * 3, 4)), T.COMMENT, cx - 14 - tiny.width(label + "..."), cy - 3);
  }
  V.loader = loader;

  function game_option(ui, i, rect, on, now, merged) {
    const [label, color] = GAME_ITEMS[i] || SIMILAR_ITEM;
    option_row(ui, rect, (merged && MERGED_ITEMS[i]) || label, on, now);
    const ix = rect[0] + 12, iy = rect[1] + 8;
    if (i === 0) {
      D.polygon(ui, color, [[ix - 6, iy - 4], [ix + 2, iy - 4], [ix + 6, iy], [ix + 2, iy + 4], [ix - 6, iy + 4]]);
      D.circle(ui, T.BG_DEEP, [ix - 3, iy], 1);
    } else if (i === 1) {
      D.polygon(ui, color, [[ix - 5, iy + 5], [ix - 5, iy + 2], [ix + 3, iy - 6], [ix + 6, iy - 3], [ix - 2, iy + 5]]);
    } else if (i === 2) {
      ui.fill(color, [ix - 1, iy - 6, 3, 7]);
      D.polygon(ui, color, [[ix - 5, iy], [ix + 5, iy], [ix, iy + 4]]);
      ui.fill(color, [ix - 6, iy + 5, 13, 2]);
    } else if (i === 3) eye(ui, ix, iy, color, true);
    else if (i === SIMILAR) {
      // Two equal cards, one behind the other.
      D.rect(ui, color, [ix - 6, iy - 6, 9, 9], 1);
      ui.fill(color, [ix - 2, iy - 2, 9, 9]);
    }
    else trash(ui, ix, iy - 1, color);
  }

  V.FE_OPTIONS = [["mode", "VIEW"], ["transition", "TRANSITION"], ["clones", "SHOW CLONES"], ["folders", "GROUP BY FOLDER"],
    ["hidden", "HIDDEN GAMES"], ["controls", "FRONTEND CONTROLS"], ["sounds", "FRONTEND SOUNDS"], ["power", "POWER CLOSES GAME"],
    ["commercial", "COMMERCIAL MODE"], ["coin", "MINUTES PER COIN"], ["tsounds", "THEME SOUNDS"], ["theme", "THEME"],
    ["radar", "SONAR"], ["intro", "INTRO VIDEO"]];
  // The frontend's (FRONTEND OPTIONS) and the theme's (THEME OPTIONS: its
  // view, animation and sounds, kept in the theme's settings); minutes per
  // coin only with commercial mode on.
  // THEME OPTIONS are the items the theme declares (fe.theme_items: "t0",
  // "t1"...) and THEME SOUNDS (15), which is FliperOS's and holds in every theme.
  V.theme_options = fe => (fe.theme_items || []).map((_, i) => "t" + i).concat([15]);
  // (SONAR, 17, after POWER CLOSES GAME as in the classic one, where FliperOS has it: fe.radar_available)
  // (INTRO VIDEO, 18, right under FRONTEND SOUNDS as in the classic one)
  V.fe_options = fe => [16, 7, 8, 9, 10, 11, 18, 12].concat(fe.radar_available ? [17] : [], [13], fe.commercial ? [14] : []);

  function chip(ui, right, y, text, lit, on) {
    const w = tiny.width(text) + 8;
    if (lit) W.block(ui, [right - w, y + 3, w, 10], on ? T.PINK : T.PURPLE, null);
    else { W.block(ui, [right - w, y + 3, w, 10], T.BG_DEEP, null); D.rect(ui, T.LINE, [right - w, y + 3, w, 10], 1); }
    tiny.text(ui, text, lit ? T.SPACE : T.COMMENT, right - w + 4, y + 6);
    return right - w;
  }

  // A THEME OPTIONS item: the values side by side when they fit (like VIEW),
  // otherwise the current value with arrows (like TRANSITION); an action
  // (action) gets the ">".
  function draw_theme_item(fe, ui, item, rect, on, right, now) {
    const [x, y] = rect;
    option_row(ui, rect, "", on, now);
    const label = tiny.upper(item.label || item.key || "");
    W.text(ui, label, on ? T.FG : T.COMMENT, x + 8, y + 4);
    if (item.action) { tiny.text(ui, ">", on ? T.PINK : T.COMMENT, right, y + 6, true); return; }
    const values = item.values || [];
    const text = v => tiny.upper(v[1] != null ? v[1] : v[0]);
    const room = right - (x + 8 + W.width(label) + 10);
    const all = values.reduce((w, v) => w + tiny.width(text(v)) + 8 + 3, -3);
    if (values.length && all <= room) {
      let cx = right;
      for (let i = values.length - 1; i >= 0; i--) cx = chip(ui, cx, y, text(values[i]), values[i][0] === item.value, on) - 3;
      return;
    }
    const cur = values.find(v => v[0] === item.value) || values[0];
    if (!cur) return;
    const cx = chip(ui, right - 10, y, tiny.fit(text(cur), Math.max(16, room - 18)), true, on);
    if (on && values.length > 1) { arrow(ui, cx - 5, y + 8, [-1, 0], T.PINK, 3); arrow(ui, right - 4, y + 8, [1, 0], T.PINK, 3); }
  }

  function draw_option(fe, ui, opt, rect, on, right, now) {
    if (typeof opt === "string") {
      const item = (fe.theme_items || [])[Number(opt.slice(1))];
      if (item) draw_theme_item(fe, ui, item, rect, on, right, now);
      return;
    }
    const [x, y] = rect;
    const [what, label] = V.FE_OPTIONS[opt - 5];
    option_row(ui, rect, "", on, now);
    W.text(ui, label, on ? T.FG : T.COMMENT, x + 8, y + 4);
    const onoff = v => chip(ui, right, y, v ? "ON" : "OFF", v, on);
    if (what === "mode") {
      let cx = right;
      for (const [mode, l] of [["flow", "GRID"], ["full", "FULL SCREEN"], ["list", "LIST"]]) cx = chip(ui, cx, y, l, fe.mode === mode, on) - 3;
    } else if (what === "transition") {
      const cx = chip(ui, right - 10, y, TRANSITION_NAMES[V.transition(fe)], true, on);
      if (on) { arrow(ui, cx - 5, y + 8, [-1, 0], T.PINK, 3); arrow(ui, right - 4, y + 8, [1, 0], T.PINK, 3); }
    } else if (what === "clones") onoff(fe.show_clones);
    else if (what === "folders") onoff(!!fe.group_folders);
    else if (what === "hidden") tiny.text(ui, (fe.hidden_count == null ? "" : fe.hidden_count) + "  >", on ? T.PINK : T.COMMENT, right, y + 6, true);
    else if (what === "controls" || what === "sounds") tiny.text(ui, ">", on ? T.PINK : T.COMMENT, right, y + 6, true);
    else if (what === "power") onoff(fe.power_exit);
    else if (what === "intro") {
      // Off, random or the video, between arrows; THEME when the theme brings its own.
      const st = fe.intro || { choice: "off", label: "OFF" };
      const text = st.theme ? "THEME" : tiny.upper(st.label || "OFF");
      const room = right - 10 - (x + 8 + W.width(label) + 16);
      const cx = chip(ui, right - 10, y, tiny.fit(text, Math.max(16, room - 8)), st.choice !== "off", on);
      if (on) { arrow(ui, cx - 5, y + 8, [-1, 0], T.PINK, 3); arrow(ui, right - 4, y + 8, [1, 0], T.PINK, 3); }
    }
    else if (what === "radar") onoff(fe.radar_on === true);
    else if (what === "commercial") onoff(fe.commercial);
    else if (what === "theme") {
      // The theme picked with left/right (1 switches); lit, the current one.
      const list = fe.themes || [];
      const pick = list[fe.theme_pick] || list.find(t => t.active) || { name: fe.theme_name || "" };
      const name = tiny.upper(pick.name || pick.id || "");
      const room = right - 10 - (x + 8 + W.width(label) + 16);
      const cx = chip(ui, right - 10, y, tiny.fit(name, Math.max(16, room - 8)), !!pick.active, on);
      if (on && list.length > 1) { arrow(ui, cx - 5, y + 8, [-1, 0], T.PINK, 3); arrow(ui, right - 4, y + 8, [1, 0], T.PINK, 3); }
    } else if (what === "tsounds") {
      // Without sounds of its own the theme has nothing to switch on.
      if (fe.sounds && !fe.sounds.theme_sounds) chip(ui, right, y, "NONE", false, on);
      else onoff(fe.theme_sounds_on !== false);
    }
    else if (what === "coin") {
      const cx = chip(ui, right - 8, y, String(fe.coin_minutes), true, on);
      if (on) { arrow(ui, cx - 5, y + 8, [-1, 0], T.PINK, 3); arrow(ui, right - 3, y + 8, [1, 0], T.PINK, 3); }
    }
  }

  function draw_options(fe, ui, now) {
    const g = fe.game();
    const pw = Math.min(236, WW() - 4), ph = 200;
    const px = (WW() - pw) >> 1, py = Math.max(8, (HH() - ph) >> 1);
    const sel = fe.ov.sel;
    // (a section row of a program made on top of the frontend is ["row", key]:
    // the same row when the key is the same)
    const same = (a, b) => a === b || (Array.isArray(a) && Array.isArray(b) && a[0] === b[0] && a[1] === b[1]);
    card(ui, [px, py, pw, ph]);
    const lines = [];
    let y = 0;
    const vw = pw - 16;
    // The chosen row grows: what it does goes under its label (grey, small).
    const label_x = what => (is_game_row(what) ? 28 : 8);   // (the game's have the icon first)
    const hint_w = what => vw - 8 - label_x(what) - 6;
    const row_h = what => (!same(what, sel) ? 17 : 17 + HINT_ROW * hint_rows(option_hint(fe, what), hint_w(what)));
    const row = what => { const h = row_h(what); lines.push([y, h, what]); y += h; };
    lines.push([y, g ? 22 : 14, "game-title"]); y += g ? 22 : 14;
    for (const i of V.game_rows(fe)) row(i);
    // The sections of a program made on top of the frontend, between the game's
    // and the frontend's: fe.tab_sections() gives [[title, [key...]]], each row
    // is ["row", key], drawn by fe.draw_tab_row.
    const firsts = [];
    for (const [title, keys] of (fe.tab_sections ? fe.tab_sections() : [])) {
      y += 4;
      lines.push([y, 14, ["title", title]]); y += 14;
      keys.forEach((key, n) => { if (n === 0) firsts.push(["row", key]); row(["row", key]); });
    }
    y += 4;
    lines.push([y, 14, "fe-title"]); y += 14;
    const shownOpts = fe.fe_options ? fe.fe_options() : V.fe_options(fe);
    for (const opt of shownOpts) row(opt);
    // (no THEME OPTIONS in a program whose menu is FliperOS's own: fe.no_theme_options)
    const themeOpts = fe.no_theme_options ? [] : V.theme_options(fe);
    if (!fe.no_theme_options) {
      y += 4;
      lines.push([y, 14, "theme-title"]); y += 14;
      for (const opt of themeOpts) row(opt);
    }
    firsts.push(...[shownOpts[0], themeOpts[0]].filter(v => v != null));
    const total = y;
    // The boxes at the bottom: the automatic scrape's (where it always was) and,
    // above it, the BIOS downloader's. One that has finished leaves the menu, and
    // the list takes its place.
    // (fe.status_boxes: where a part keeps them under another name, the Matchmaker.)
    const st = (fe.status_boxes ? fe.status_boxes() : fe.status) || {};
    const harvest = st.harvest, bios = st.bios;
    const hy = py + ph - 44;
    const by = harvest ? hy - 34 : hy;
    const top0 = bios ? by : harvest ? hy : py + ph - 4;
    const vx = px + 8, vy = py + 8, vh = top0 - 4 - vy;
    let scroll = fe.ov.scroll || 0;
    for (const [ly, lh, what] of lines) {
      if (same(what, sel)) {
        let top = ly;
        if (sel === 0) top = 0;
        else if (firsts.some(f => same(f, sel))) top = ly - 14;
        scroll = Math.min(scroll, top);
        scroll = Math.max(scroll, ly + lh - vh);
      }
    }
    scroll = Math.max(0, Math.min(scroll, total - vh));
    const starts = lines.map(l => l[0]).filter(ly => ly >= scroll);
    scroll = fe.ov.scroll = starts.length ? Math.min(...starts) : 0;
    const fits = lines.filter(([ly, lh]) => ly + lh <= scroll + vh).map(([ly, lh]) => ly + lh);
    const shown = (fits.length ? Math.max(...fits) : vh) - scroll;
    const right = vx + vw - 14;
    const optClip = ui.push_clip([vx - 2, vy, vw + 4, shown]);
    for (const [ly, lh, what] of lines) {
      const sy = vy + ly - scroll;
      if (sy + lh < vy || sy > vy + vh) continue;
      if (what === "game-title") {
        ui.blit(W.big("GAME OPTIONS", 1, W.LABEL), [px + 10, sy]);
        if (g) tiny.text(ui, tiny.fit(g.Title || g.Name, pw - 20), T.COMMENT, px + 10, sy + 12);
      } else if (what === "theme-title") {
        ui.blit(W.big("THEME OPTIONS", 1, W.LABEL), [px + 10, sy + 2]);
        // The theme's name, against the right edge.
        const name = tiny.upper(fe.theme_name || "");
        tiny.text(ui, tiny.fit(name, vw - W.width("THEME OPTIONS") - 24), T.COMMENT, right, sy + 4, true);
      } else if (what === "fe-title") ui.blit(W.big("FRONTEND OPTIONS", 1, W.LABEL), [px + 10, sy + 2]);
      else if (Array.isArray(what) && what[0] === "title") ui.blit(W.big(what[1], 1, W.LABEL), [px + 10, sy + 2]);
      else if (Array.isArray(what)) fe.draw_tab_row(ui, what[1], [vx, sy, vw - 8, lh - 1], same(what, sel), right, now);
      else if (is_game_row(what)) game_option(ui, what, [vx, sy, vw - 8, lh - 1], what === sel, now, !!fe.tab_merged);
      else draw_option(fe, ui, what, [vx, sy, vw - 8, lh - 1], what === sel, right, now);
      if (same(what, sel) && lh > 17) draw_hint(ui, option_hint(fe, what), vx + label_x(what), sy + 15, hint_w(what), now);
    }
    ui.pop_clip(optClip);
    if (total > vh) W.scrollbar(ui, px + pw - 7, vy, vh, scroll, vh, total);
    if (harvest) draw_harvest(ui, px + 8, hy, pw - 16, harvest);
    if (bios) draw_bios(ui, px + 8, by, pw - 16, bios);
  }

  // The BIOS downloader (febios.py): what it is downloading and the bar, or
  // what went wrong. The same size and look as the scrape box.
  function draw_bios(ui, x, y, w, box) {
    D.rect(ui, T.LINE, [x, y, w, 31], 1);
    W.text(ui, "BIOS DOWNLOAD", T.COMMENT, x + 8, y + 3);
    tiny.text(ui, box.right, T[String(box.color).toUpperCase()] || T.FG, x + w - 8, y + 5, true);
    const bx = x + 8, by = y + 13, bw = w - 16;
    if (box.pct != null) {
      W.block(ui, [bx, by, bw, 6], T.BG_DEEP, null);
      if (box.pct) ui.fill(T.PINK, [bx, by, pyround(bw * box.pct / 100), 6]);
      D.rect(ui, T.LINE, [bx, by, bw, 6], 1);
    }
    tiny.text(ui, tiny.fit(String(box.info).toUpperCase(), bw), T.COMMENT, bx, y + 22);
  }

  // The automatic scrape (feharvest.py): the bar of the games that already
  // have their data, how many are left and the progress of the logo and video torrents.
  function draw_harvest(ui, x, y, w, h) {
    const packs = h.packs;
    D.rect(ui, T.LINE, [x, y, w, packs ? 39 : 31], 1);
    if (packs) tiny.text(ui, tiny.fit(packs, w - 16), T.YELLOW, x + 8, y + 31);
    W.text(ui, "AUTO SCRAPE", T.COMMENT, x + 8, y + 3);
    if (!h.scanned) { tiny.text(ui, "COUNTING THE GAMES...", T.COMMENT, x + w - 8, y + 5, true); return; }
    const done = h.total - h.left;
    const text = h.left ? h.left + " GAMES LEFT" : "ALL " + h.total + " GAMES DONE";
    tiny.text(ui, text, h.left ? T.CYAN : T.GREEN, x + w - 8, y + 5, true);
    const bx = x + 8, by = y + 13, bw = w - 16;
    W.block(ui, [bx, by, bw, 6], T.BG_DEEP, null);
    const fill = h.total ? pyround(bw * done / h.total) : bw;
    if (fill) ui.fill(h.left ? T.PINK : T.GREEN, [bx, by, fill, 6]);
    D.rect(ui, T.LINE, [bx, by, bw, 6], 1);
    let info = done + " OF " + h.total + " HAVE THEIR DATA";
    if (h.current != null) info = "NOW: " + h.current;
    if (h.paused) info = "PAUSED: A GAME IS OPEN";
    tiny.text(ui, tiny.fit(info.toUpperCase(), bw), T.COMMENT, bx, y + 22);
  }

  // ── Tab > Frontend options > Frontend sounds ──
  // The six events (Setup > Audio > Menu sounds), the music, its volume and
  // the preview video's. Left and right change the volume, 1 opens the
  // picker, 4 plays and 5 goes back to the default. The state comes from the
  // backend (fe.sounds: {rows {key: [text, volume]}, music_pause, preview_volume}).
  V.SOUND_ROWS = [["move", "BROWSE"], ["enter", "ENTER"], ["back", "BACK"], ["open", "OPEN GAME"],
    ["close", "CLOSE GAME"], ["alert", "ALERT DIALOG"], ["music", "MUSIC"],
    ["music_volume", "MUSIC VOLUME"], ["music_pause", "PAUSE MUSIC"], ["preview", "PREVIEW VOLUME"]];
  const SOUND_HINTS = { move: "WHEN THE CURSOR MOVES", enter: "WHEN YOU GO INTO SOMETHING",
    back: "WHEN YOU GO BACK", open: "WHEN A GAME OPENS", close: "WHEN THE GAME CLOSES",
    alert: "WHEN AN ALERT OPENS", music: "A FILE, OR A FOLDER AT RANDOM",
    music_volume: "HOW LOUD THE MUSIC PLAYS", music_pause: "PAUSE IT WHEN A PREVIEW HAS SOUND",
    preview: "SOUND OF THE GAME PREVIEW" };

  function volume_bar(ui, x, y, w, vol, on) {
    ui.fill(T.LINE, [x, y + 5, w, 4]);
    ui.fill(on ? T.GREEN : T.PURPLE, [x, y + 5, pyround(w * vol / 100), 4]);
  }

  // Small text on a surface (for the ticker).
  function tiny_img(s, color) {
    const surf = new Surface(tiny.width(s) + 1, 7);
    tiny.text(surf, s, color, 0, 0);
    return surf;
  }

  function draw_sounds(fe, ui, now) {
    const pw = Math.min(290, WW() - 6), ph = 226;
    const px = (WW() - pw) >> 1, py = Math.max(4, (HH() - ph) >> 1);
    const sel = fe.ov.sel;
    const st = fe.sounds || { rows: {} };
    card(ui, [px, py, pw, ph]);
    ui.blit(W.big("FRONTEND SOUNDS", 1, W.LABEL), [px + 10, py + 7]);
    const label_w = 112;
    const avail = pw - 16 - label_w - 16;
    const bar_w = Math.max(24, Math.trunc(avail * 3 / 10));
    let y = py + 21;
    V.SOUND_ROWS.forEach(([key, label], i) => {
      const on = i === sel;
      const rect = [px + 8, y, pw - 16, 14];
      tile_frame(ui, rect, on, now);
      D.rect(ui, on ? T.PINK : T.LINE, rect, on ? 2 : 1);
      W.text(ui, label, on ? T.FG : T.COMMENT, px + 14, y + 3);
      const [text, vol, themed] = st.rows[key] || [null, null, false];
      const vx = px + 8 + label_w + 6;
      const right = px + pw - 14;
      // (the theme's sound on top: its name in green)
      const color = themed ? (on ? T.GREEN : T.COMMENT) : on ? T.CYAN : T.LINE;
      let room;
      if (key === "music_pause") {
        const paused = !!st.music_pause;
        chip(ui, right, y, paused ? "ON" : "OFF", paused, on);
        room = 0;
      } else if (vol != null) {
        tiny.text(ui, String(vol), on ? T.FG : T.COMMENT, right, y + 6, true);
        const bx = right - 14 - bar_w;
        volume_bar(ui, bx, y, bar_w, vol, on);
        if (on) {
          arrow(ui, bx - 5, y + 8, [-1, 0], T.PINK, 3);
          arrow(ui, bx + bar_w + 5, y + 8, [1, 0], T.PINK, 3);
        }
        room = bx - 12 - vx;
      } else room = right - vx;
      if (text) {
        if (on) ticker(ui, tiny_img(text, color), vx, y + 5, room, now);
        else tiny.text(ui, tiny.fit(text, room), color, vx, y + 6);
      }
      y += 15;
    });
    const selRow = st.rows[V.SOUND_ROWS[sel][0]] || [];
    const hint = selRow[2] ? "REPLACED BY THE THEME SOUND - TAB > THEME OPTIONS" : SOUND_HINTS[V.SOUND_ROWS[sel][0]];
    ticker(ui, text_img(hint, T.YELLOW), px + 12, py + 21 + 15 * V.SOUND_ROWS.length + 4, pw - 24, now);
    tiny.centered(ui, "LEFT/RIGHT VOLUME   GREEN CHOOSE FILE", T.COMMENT, px + (pw >> 1), py + ph - 22);
    tiny.centered(ui, "B4 PLAY   B5 DEFAULT   RED BACK", T.COMMENT, px + (pw >> 1), py + ph - 14);
  }

  // The file picker: the default and mute at the top, then the folders and
  // sound files (only from the fliperos-sounds folder down). For the music,
  // USE THIS FOLDER plays every track in the folder, shuffled.
  function draw_sndpick(fe, ui, now) {
    const ov = fe.ov;
    const pw = Math.min(290, WW() - 6), ph = 214;
    const px = (WW() - pw) >> 1, py = Math.max(4, (HH() - ph) >> 1);
    card(ui, [px, py, pw, ph]);
    const music = ov.for === "music";
    ui.blit(W.big(music ? "CHOOSE THE MUSIC" : "CHOOSE A SOUND", 1, W.LABEL), [px + 10, py + 8]);
    ticker(ui, tiny_img(ov.rel || "", T.CYAN), px + 10, py + 21, pw - 20, now);
    const entries = ov.entries || [], sel = ov.sel;
    const shown = Math.trunc((ph - 56) / 15);
    const top = Math.max(0, Math.min(sel - (shown >> 1), entries.length - shown));
    for (let i = top; i < Math.min(entries.length, top + shown); i++) {
      const [kind, name] = entries[i];
      const y = py + 32 + (i - top) * 15;
      const on = i === sel;
      tile_frame(ui, [px + 8, y, pw - 16, 14], on, now);
      D.rect(ui, on ? T.PINK : T.LINE, [px + 8, y, pw - 16, 14], on ? 2 : 1);
      const color = { default: T.CYAN, off: T.ORANGE, use: T.GREEN, up: T.COMMENT, dir: T.YELLOW }[kind] || (on ? T.FG : T.COMMENT);
      if (kind === "dir") {
        D.rect(ui, T.YELLOW, [px + 14, y + 4, 4, 2]);
        D.rect(ui, T.YELLOW, [px + 14, y + 5, 11, 6]);
      } else if (kind === "file") {
        ui.fill(T.PINK, [px + 20, y + 3, 1, 7]);
        ui.fill(T.PINK, [px + 16, y + 8, 5, 3]);
        ui.fill(T.PINK, [px + 20, y + 3, 3, 1]);
      }
      const room = pw - 16 - 28 - 8;
      if (on) ticker(ui, text_img(name.toUpperCase(), color), px + 30, y + 3, room, now);
      else W.text(ui, fit(name, room), kind !== "file" ? color : T.COMMENT, px + 30, y + 3);
    }
    if (entries.length > shown) W.scrollbar(ui, px + pw - 6, py + 32, shown * 15 - 1, top, shown, entries.length);
    tiny.centered(ui, music ? "GREEN OPEN/CHOOSE   RED CANCEL" : "GREEN OPEN/CHOOSE   B4 PLAY   RED CANCEL",
      T.COMMENT, px + (pw >> 1), py + ph - 10);
  }

  // ── The game that did not open (gui/fefail.py; feview.draw_gamefail) ──
  const GAMEFAIL_ROWS = 17;
  function tiny_img(s, color) {
    s = tiny.upper(s);
    const surf = new Surface(tiny.width(s) + 1, 7);
    tiny.text(surf, s, color, 0, 0);
    return surf;
  }
  function draw_qr(ui, rows, x, y, px, quiet) {
    if (quiet == null) quiet = 2;
    const side = (rows.length + 2 * quiet) * px;
    ui.fill([255, 255, 255], [x, y, side, side]);
    rows.forEach((row, j) => {
      for (let i = 0; i < row.length; i++) {
        if (row[i] === "1") ui.fill([0, 0, 0], [x + (i + quiet) * px, y + (j + quiet) * px, px, px]);
      }
    });
    return side;
  }
  function draw_gamefail(fe, ui, now) {
    const ov = fe.ov, f = ov.fail || {};
    if (ov.page === "log") {
      const px = 6, py = 6, pw = WW() - 12, ph = HH() - 12;
      card(ui, [px, py, pw, ph]);
      W.text(ui, "THE LOG", T.YELLOW, px + 8, py + 8);
      tiny.text(ui, (f.log || "") + ".LOG", T.COMMENT, px + pw - 8, py + 10, true);
      const rows = f.tail || [], top = ov.top || 0;
      rows.slice(top, top + GAMEFAIL_ROWS).forEach((line, i) => {
        const bad = line.toUpperCase().includes("ERROR") || (f.line && line.includes(f.line.slice(0, 40)));
        tiny.text(ui, line, bad ? T.RED : T.FG, px + 8, py + 26 + 9 * i);
      });
      if (rows.length > GAMEFAIL_ROWS) W.scrollbar(ui, px + pw - 6, py + 24, 9 * GAMEFAIL_ROWS, top, GAMEFAIL_ROWS, rows.length);
      if (!rows.length) tiny.centered(ui, "THE LOG IS EMPTY", T.COMMENT, WW() >> 1, py + 60);
      W.button(ui, "BACK", WW() >> 1, py + ph - 28, true, 88, "cancel");
      return;
    }
    // A narrow screen (upright): the card fits it, the title breaks in two lines
    // and the QR code (or the no-network notice) goes under the texts.
    const qr = f.qr || [];
    const side = qr.length ? (qr.length + 4) * 2 : 66;
    const pw = Math.min(268, WW() - 8), narrow = pw < 268;
    let heads = ["OOPS! THE GAME DID NOT OPEN"];
    if (W.width(heads[0]) > pw - 16) heads = ["OOPS!", "THE GAME DID NOT OPEN"];
    const dh = 14 * (heads.length - 1);
    const below = narrow ? (qr.length ? side + 14 : 12) : 0;
    const ph = 152 + dh + below, px = (WW() - pw) >> 1, py = (HH() - ph) >> 1;
    card(ui, [px, py, pw, ph]);
    heads.forEach((head, i) => W.centered(ui, head, T.YELLOW, py + 9 + 14 * i));
    ticker(ui, text_img(tiny.upper(f.title || ""), T.FG), px + 10, py + 23 + dh, pw - 20, now);
    let right, tw, qy;
    if (narrow) { right = px + ((pw - side) >> 1); tw = pw - 24; qy = py + 98 + dh; }
    else { right = px + pw - 12 - side; tw = right - 8 - (px + 12); qy = py + 38 + dh; }
    const y = py + 40 + dh;
    tiny.text(ui, "WHAT HAPPENED", T.PINK, px + 12, y);
    ticker(ui, tiny_img(f.what || "", T.FG), px + 12, y + 10, tw, now);
    tiny.text(ui, "WHAT TO TRY", T.PINK, px + 12, y + 26);
    (f.try || []).slice(0, 2).forEach((line, i) => ticker(ui, tiny_img(line, T.FG), px + 12, y + 36 + 9 * i, tw, now));
    if (qr.length) {
      draw_qr(ui, qr, right, qy, 2);
      tiny.centered(ui, "THE LOG", T.YELLOW, right + (side >> 1), qy + 4 + side);
    } else if (narrow) {
      tiny.centered(ui, "NO NETWORK: PRESS LOG", T.COMMENT, WW() >> 1, qy);
    } else {
      tiny.centered(ui, "NO NETWORK:", T.COMMENT, right + (side >> 1), py + 58 + dh);
      tiny.centered(ui, "PRESS LOG", T.COMMENT, right + (side >> 1), py + 67 + dh);
    }
    W.button(ui, "OK", (WW() >> 1) - 50, py + ph - 26, (ov.sel || 0) === 0, 88, "ok");
    W.button(ui, "LOG", (WW() >> 1) + 50, py + ph - 26, (ov.sel || 0) === 1, 88, "info");
  }
  Object.assign(V, { draw_gamefail, draw_qr, GAMEFAIL_ROWS });

  // The Tab menu (/sdk/menu/menu.js) draws with these: the same menu in every theme.
  Object.assign(V, { draw_options, draw_sounds, draw_sndpick, draw_hidden, draw_classify, draw_rename,
    draw_delete, draw_toast, tile_frame, chip });
  // The game menu (B1's popup) is /sdk/menu's too: the same in every theme.
  Object.assign(V, { draw_popup, popup_motion, popup_fx, draw_more, draw_cheevos,
    TV: { hold: TV_HOLD, line: TV_LINE, end: POP_ACT.play } });

  // ── What goes on top (draw_top) ──
  function draw_top(fe, back, now, t) {
    // (the Tab menu, fliperos.menu, draws itself on a canvas of its own on top)
    const o = fe.overlay === "menu" || fe.overlay === "launch" ? null : fe.overlay;
    // (still an overlay for what hides under one, as in the classic one: the ribbon, the music bar)
    const covered = o || fe.overlay === "menu";
    if (fe.letter && now < fe.letter[1] && fe.letter[0]) {
      const top = fe.top_layer;
      top.fill([0, 0, 0, 0]);
      draw_letter(top, fe.letter[0]);
      back.blit(top, [0, 0]);
    }
    if (!covered && now < fe.ribbon_until && fe.cats.length) {
      // Once the system is picked, the ribbon fades away (RIBBON_FADE) and the new list comes in.
      const k = Math.min(1, (fe.ribbon_until - now) / V.RIBBON_FADE);
      dim(back, pyround(120 * k));
      const top = fe.top_layer;
      // Only the ribbon's band is cleared and blended (the rest of the layer
      // stays clear: blending it changed nothing, and cost a whole screen).
      // A program's own row (fe.draw_strip_row) may draw anywhere: the whole layer.
      const band = fe.draw_strip_row ? null : ribbon_band(fe);
      top.fill([0, 0, 0, 0], band || undefined);
      draw_ribbon(fe, top, t);
      draw_media_strip(fe, top, t);
      top.set_alpha(k < 1 ? pyround(255 * k) : 255);
      if (band) back.blit(top, [band[0], band[1]], band);
      else back.blit(top, [0, 0]);
      top.set_alpha(255);
    }
    if (o === "more" || o === "cheevos" || o === "classify" || o === "rename" || o === "controls") {
      // A full page swaps the list for the background (only darkened, the lines got mixed up).
      fe.bg.draw(back, t);
      const top = fe.top_layer;
      top.fill([0, 0, 0, 0]);
      dialog_space(top, s => {
        if (o === "more") draw_more(fe, s, t);
        else if (o === "cheevos") draw_cheevos(fe, s, t);
        else if (o === "classify") draw_classify(fe, s, t);
        else if (o === "controls") draw_controls(fe, s, t);
        else draw_rename(fe, s, t);
      });
      back.blit(top, [0, 0]);
    } else if (o && !filter_side(fe)) {
      dim(back, o === "popup" ? pyround(160 * popup_motion(fe, now)[2]) : o === "clones" ? clones_dim(fe, now) : o === "guide" ? guide_dim(fe, now) : 160);
      let top = fe.top_layer;
      if (o === "guide") top = guide_layer(fe);
      else top.fill([0, 0, 0, 0]);
      if (o === "popup" && fe.rows.length) {
        // (the dialog in the 320 band in the middle, on a wide screen: dialog_space)
        const [rect, dx] = dialog_space(top, s => draw_popup(fe, s, t));
        top = popup_fx(fe, top, rect && [rect[0] + dx, rect[1], rect[2], rect[3]], now);
      } else if (o === "filter") draw_filter(fe, top, t);   // (its three columns use the whole width)
      else if (o !== "guide") {     // (guide_layer: drawn once)
        dialog_space(top, s => {
          if (o === "options") draw_options(fe, s, t);
          else if (o === "clones") draw_clones(fe, s, t);
          else if (o === "hidden") draw_hidden(fe, s, t);
          else if (o === "exit") draw_exit(fe, s, t);
          else if (o === "sounds") draw_sounds(fe, s, t);
          else if (o === "sndpick") draw_sndpick(fe, s, t);
          else if (o === "radarask") draw_radarask(fe, s, t);
          else if (o === "onlinepick") draw_onlinepick(fe, s, t);
          else if (fe.drawOverlay) fe.drawOverlay(o, s, t, now);
        });
      }
      const gage = o === "guide" ? guide_age(fe, now) : null;
      if (gage != null) guide_build(fe, back, top, gage);
      else back.blit(top, [0, 0]);
    }
    if (fe.flow) draw_flow_screen(fe, back, now, t);
    // (with the SDK's menu open, the menu draws the slot's notice over itself: its over option)
    draw_slot(fe, back, now, covered);
    if (o === "popup" && !fe.shot && fe.ov && fe.ov.act && fe.ov.act[0] === "play") tv_off(back, now - fe.ov.act[1]);
  }

  // feview.draw_slot: the notification slot, one only, at the bottom (slot_y), with
  // a queue; never two bars one over the other. The notices come first, one at a
  // time: the queue's (slot_adopt: the say, once the toast at the top, with the
  // notes of NOTES, and the Matchmaker's box), over any window, then the SONAR's
  // (a party in a favourite: START held joins it, with the list free). The music
  // bar (NOW PLAYING) waits for them and for the windows; a notice arriving with
  // it on screen makes it leave (MUSIC_LEAVE), the notice comes in and the bar
  // comes back whole once the notice is gone.
  function draw_slot(fe, back, now, covered) {
    const item = slot_head(slot_adopt(fe, now), now);
    const spec = item ? item[0] : (!covered && !fe.flow && fe.radar_notice ? fe.radar_notice : null);
    const busy = !!spec;
    // (the Matchmaker on its big screens, DUEL! and the 3 2 1: no bar, not even the one already showing)
    const quiet = fe.music_bar_quiet && fe.music_bar_quiet();
    let playing = !quiet && fe.nowplaying ? fe.nowplaying : null;
    let on_air = false;
    if (playing && playing[1] != null) {
      const seconds = V.music_seconds(playing[0]), age = now - playing[1];
      if (age < seconds + MUSIC_LEAVE) {
        on_air = true;
        if (busy && age < seconds) {          // a notice came: the bar leaves now, the track goes back to the queue
          playing[1] = now - seconds;
          fe.music_again = playing[0];
        }
      } else if (fe.music_again === playing[0]) {
        playing[1] = null;
        fe.music_again = null;
      }
    }
    fe.music_on_air = on_air;
    if (spec && !on_air) {
      // (a notice of the queue animates, the ring and the running text, from the frame it came in)
      const top = new Surface(WW(), HH());
      draw_radar_notice(fe, top, spec, item ? slot_shown(item, now) : now);
      back.blit(top, [0, 0]);
    }
    // With the guide, a dialog or a notice on screen the bar waits: it shows (and
    // starts counting) only once they are all gone.
    // (fe.radar_asking: the SONAR question may still come, the bar waits for it too)
    const held = covered || fe.flow || busy || fe.radar_asking;
    if (held) fe.slot_busy_at = now;
    if (playing && playing[1] == null) {
      if (held || now - (fe.slot_busy_at == null ? -SLOT_SETTLE : fe.slot_busy_at) < SLOT_SETTLE) playing = null;
      else playing[1] = now;              // counts from the first frame that shows it
    }
    if (playing && now - playing[1] < V.music_seconds(playing[0]) + MUSIC_LEAVE) {
      const top = fe.top_layer;
      top.fill([0, 0, 0, 0]);
      draw_music_bar(top, playing[0], Math.max(0, now - playing[1]), slot_y());
      back.blit(top, [0, 0]);
    }
  }

  // ── The screen ──
  V.draw = function (fe, now) {
    const back = fe.back;
    const t = now - fe.start;
    fe.abs_now = now;
    fe.video_used = false;
    fe.video_ok = !["more", "classify", "rename", "controls"].includes(fe.overlay);
    fe.layer_n = 0;
    fe.bg.draw(back, t);
    // Switching romlists: the old screen stays still until the ribbon closes;
    // then it leaves (leave, underneath) and the new one comes in piece by piece
    // (part), or, in the "slide" style, the whole screen slides to one side.
    const intro = fe.intro;
    let waiting = null;
    if (intro) {
      if (!intro.style) intro.style = V.transition(fe);
      if (now < intro.start) waiting = intro.old;
      else if (intro.style !== "slide" && now - intro.start < INTRO) leave(back, fe);
    }
    const ui = fe.ui;
    ui.fill([0, 0, 0, 0]);
    if (!fe.rows.length && !filter_side(fe)) empty(fe, ui);
    else if (fe.mode === "list") draw_list(fe, ui, t);
    else if (fe.mode === "full") draw_full(fe, ui, back, t);
    else draw_flow(fe, ui, t);
    if (waiting && !fe.shot) back.blit(waiting, [0, 0]);
    else if (intro && intro.style === "slide" && !fe.shot && now - intro.start < SLIDE) {
      let p = (now - intro.start) / SLIDE;
      p = 1 - Math.pow(1 - p, 3);
      back.blit(intro.oldUi, [pyround(-intro.side * p * WW()), 0]);
      back.blit(ui, [pyround(intro.side * (1 - p) * WW()), 0]);
    } else {
      back.blit(ui, [0, 0]);
      curtain_open(back, fe);
      if (intro && (fe.shot || now - intro.start >= (intro.style === "slide" ? SLIDE : INTRO))) fe.intro = null;
    }
    // The screen as it was (without the ribbon on top): the one before the next
    // switch (keep_screen_always: every frame, as pygame; the Matchmaker's doors
    // and duel cards come from it).
    if (fe.keep_screen_always || fe.picking || now < fe.ribbon_until) {
      fe.last_ui = copyInto(fe.last_ui, ui);
      fe.last_screen = copyInto(fe.last_screen, back);
    }
    draw_top(fe, back, now, t);
    tv_power_on(fe, back, now);
    // The opening's loader (app.js: fe.loading_since, until the page settles):
    // the screen is drawn underneath (its pictures and caches get ready, and
    // the page is timed drawing it), and only the hourglass shows.
    if (fe.loading_since != null && !fe.shot) {
      back.fill(T.SPACE);
      hourglass(back, performance.now() / 1000 - fe.loading_since);   // (in its usual corner)
    }
  };
  const SLIDE = 0.3;

  V.copyInto = copyInto;
  function copyInto(dest, src) {
    if (!dest || dest.w !== src.w || dest.h !== src.h || dest.opaque !== src.opaque) dest = new Surface(src.w, src.h, src.opaque);
    return dest.copy_from(src);
  }


  // ── The link, the party and the physical media (feview.py: the same drawings) ──
  // The state comes from FliperOS (fliperos.link, fliperos.media, the "flow"
  // event: gui/uiflow.py); app.js keeps it in fe.link_state, fe.devices,
  // fe.marks (each game's link mark) and fe.flow (the FliperOS screen open).
  const GREEN_DIM = [0x2E, 0x5E, 0x40], GREEN_MID = [0x3C, 0xB0, 0x5C];
  const GLOBE_SPIN = [0.87, 1.31];
  const NODES = [[0.0, 0.35], [2.3, -0.45], [4.2, 0.1]];
  const LINK_CACHE = new Map();
  V.LINK_KINDS = LINK_KINDS;
  V.INSERT_TIME = 0.8;

  function globe_small(c, lit) {
    const img = new Surface(11, 11);
    if (lit) D.circle(img, c.slice(0, 3).concat([70]), [5, 5], 5);
    GLOBE_SMALL.forEach((line, y) => [...line].forEach((ch, x) => { if (ch === "#") img.fill(c, [x, y, 1, 1]); }));
    return img;
  }

  function globe_icon(surf, cx, cy, r, lit, unlit) {
    const c = lit ? T.GREEN : (unlit || GREEN_DIM);
    const key = "globe|" + r + "|" + c.join(",") + "|" + !!lit;
    let img = LINK_CACHE.get(key);
    if (!img && r <= 6) LINK_CACHE.set(key, img = globe_small(c, lit));
    if (!img) {
      const k = 4, size = 2 * r + 1;
      const big = new Surface(size * k, size * k);
      const o = size * k / 2, R = r * k + k / 2 - 1, w = k;
      if (lit) D.circle(big, c.slice(0, 3).concat([60]), [o, o], R);
      D.circle(big, c, [o, o], R, w);
      const mw = R * (r < 8 ? 0.55 : 0.5);
      D.ellipse(big, c, [o - mw, o - R, 2 * mw, 2 * R], w);
      D.line(big, c, [o - R, o], [o + R, o], w);
      if (r >= 8) {
        D.line(big, c, [o, o - R], [o, o + R], w);
        for (const dy of [-0.5, 0.5]) D.line(big, c, [o - R * 0.84, o + dy * R], [o + R * 0.84, o + dy * R], w);
      }
      LINK_CACHE.set(key, img = transform.smoothscale(big, [size, size]));
    }
    surf.blit(img, [cx - (img.w >> 1), cy - (img.h >> 1)]);
  }
  V.globe_icon = globe_icon;

  function globe_spin(ui, cx, cy, r, color, lit, ang) {
    const step = Math.trunc(((ang % (Math.PI / 2) + Math.PI / 2) % (Math.PI / 2)) / (Math.PI / 2) * 10);
    const key = "spin|" + r + "|" + color.join(",") + "|" + !!lit + "|" + step;
    let img = LINK_CACHE.get(key);
    if (!img) {
      const k = 4, size = 2 * r + 1;
      const big = new Surface(size * k, size * k);
      const o = size * k / 2, R = r * k + k / 2 - 1, w = k;
      if (lit) D.circle(big, color.slice(0, 3).concat([60]), [o, o], R);
      D.circle(big, color, [o, o], R, w);
      const a = step * (Math.PI / 2) / 10;
      for (const lon of [0, Math.PI / 2]) {
        const hw = Math.abs(Math.sin(a + lon)) * R;
        if (hw >= 2) D.ellipse(big, color, [o - hw, o - R, 2 * hw, 2 * R], w);
        else D.line(big, color, [o, o - R], [o, o + R], w);
      }
      D.line(big, color, [o - R, o], [o + R, o], w);
      for (const dy of [-0.5, 0.5]) D.line(big, color, [o - R * 0.84, o + dy * R], [o + R * 0.84, o + dy * R], w);
      LINK_CACHE.set(key, img = transform.smoothscale(big, [size, size]));
    }
    ui.blit(img, [cx - (img.w >> 1), cy - (img.h >> 1)]);
  }

  function globe_nodes(ui, cx, cy, ang, big, color, R) {
    R = R || 8;
    NODES.forEach(([lon, lat], i) => {
      const a = lon + ang;
      if (Math.cos(a) < 0) return;
      const px = pyround(cx + R * Math.cos(lat) * Math.sin(a)), py = pyround(cy - R * Math.sin(lat));
      if (big.has(i)) ui.fill([255, 255, 255], [px - 1, py - 1, 3, 3]);
      else ui.fill(color, [px, py, 2, 2]);
    });
  }

  function plus_mark(ui, x, y, now, dark, size) {
    size = size || 7;
    const col = dark ? T.SPACE : lerp_color(T.GREEN, GLINT, 0.5 - 0.5 * Math.cos(TAU * now / 1.2));
    ui.fill(col, [x, y + (size >> 1) - 1, size, 2]);
    ui.fill(col, [x + (size >> 1) - 1, y, 2, size]);
  }

  const link_shake = act => (act && act[0] === "closed" ? [2, -2, 2, -1, 0][Math.min(4, Math.trunc(act[1] / 0.06))] : 0);

  function link_globe(ui, kind, cx, cy, lit, now, act, dark) {
    const c = dark ? T.SPACE : (lit ? T.GREEN : GREEN_MID);
    let ang = kind === "closed" ? 0.6 : now * GLOBE_SPIN[lit ? 1 : 0];
    if (act && kind !== "closed") ang += TAU * out_cubic(act[1] / 0.4);
    globe_spin(ui, cx, cy, 10, c, lit, ang);
    if (lit && !dark) {
      let big;
      if (kind === "closed") big = new Set(ipmod(now / 0.9, 2) === 0 ? [0, 1, 2] : []);
      else if (act) big = new Set([0, 1, 2]);
      else big = new Set([ipmod(now / 0.4, 3)]);
      globe_nodes(ui, cx, cy, ang, big, c);
    }
  }

  function pad_icon(ui, x, y, c) {
    D.rect(ui, c, [x, y, 13, 9], 1);
    ui.fill(c, [x + 3, y + 4, 3, 1]);
    ui.fill(c, [x + 4, y + 3, 1, 3]);
    ui.fill(c, [x + 8, y + 3, 2, 2]);
    ui.fill(c, [x + 10, y + 5, 2, 2]);
  }

  function link_pads(ui, kind, cx, cy, lit, now, act, dark) {
    const c = dark ? T.SPACE : (lit || kind === "new" ? T.CYAN : lerp_color(T.CYAN, T.LINE, 0.4));
    const wire = dark ? T.SPACE : (lit ? T.GREEN : GREEN_DIM);
    pad_icon(ui, cx - 17, cy - 3, c);
    pad_icon(ui, cx + 4, cy - 11, c);
    D.lines(ui, wire, false, [[cx - 4, cy + 1], [cx, cy + 1], [cx, cy - 7], [cx + 4, cy - 7]]);
    const n = act || kind === "closed" ? 4 : ipmod(now / 0.45, 5);
    const dimmed = kind === "closed" && !act && ipmod(now / 0.9, 2) === 1;
    for (let i = 0; i < 4; i++) {
      const x = cx - 14 + i * 8;
      const full = dimmed ? lerp_color(T.GREEN, T.LINE, 0.5) : T.GREEN;
      const col = dark ? T.SPACE : (i < n ? full : T.LINE);
      D.circle(ui, col, [x + 2, cy + 10], 2);
      ui.fill(col, [x, cy + 13, 5, 3]);
    }
  }

  function pads_icon(surf, cx, cy, lit, small) {
    if (lit === undefined) lit = true;
    const c = lit ? T.CYAN : T.LINE, link = lit ? T.GREEN : GREEN_DIM;
    if (small) {
      D.rect(surf, c, [cx - 5, cy + 1, 5, 4], 1);
      D.rect(surf, c, [cx, cy - 4, 5, 4], 1);
      D.lines(surf, link, false, [[cx - 3, cy], [cx - 3, cy - 1], [cx + 1, cy - 1]]);
      return;
    }
    D.rect(surf, c, [cx - 9, cy + 1, 8, 6], 1);
    D.rect(surf, c, [cx + 1, cy - 8, 8, 6], 1);
    D.lines(surf, link, false, [[cx - 5, cy], [cx - 5, cy - 1], [cx + 2, cy - 1]]);
  }
  V.pads_icon = pads_icon;

  function cabinet_icon(surf, x, y, w, h, lit, hit) {
    let c, screen;
    if (lit) [c, screen] = hit ? [GLINT, [255, 255, 255]] : [T.GREEN, T.CYAN];
    else [c, screen] = hit ? [T.COMMENT, T.LINE] : [T.LINE, T.BG_DEEP];
    D.rect(surf, c, [x, y, w, h], 1);
    surf.fill(screen, [x + 1, y + 1, w - 2, (h >> 1) - 1]);
    D.line(surf, c, [x + 1, y + (h >> 1) + 1], [x + w - 2, y + (h >> 1) + 1]);
    surf.fill(c, [x + (w >> 1), y + (h >> 1) + 3, 1, 1]);
  }

  function cabinet_row(surf, x, y, filled, total, you, w, h, gap, clock) {
    w = w || 5; h = h || 8; gap = gap == null ? 1 : gap;
    const wave = clock != null ? (clock * 7) % (total + 5) : null;
    for (let i = 0; i < total; i++) cabinet_icon(surf, x + i * (w + gap), y, w, h, i < filled, wave != null && wave - i >= 0 && wave - i < 1.6);
    if (you != null) D.rect(surf, T.PINK, [x + you * (w + gap) - 2, y - 2, w + 4, h + 4], 1);
    return x + total * (w + gap) - gap;
  }
  V.cabinet_row = cabinet_row;

  function person_icon(surf, x, y, lit, color, dy) {
    const c = color || (lit ? T.GREEN : T.LINE);
    dy = dy || 0;
    D.circle(surf, c, [x + 5, y + 3 + dy], 3);
    surf.fill(c, [x + 1, y + 7 + dy, 9, 5]);
  }

  function slots_row(surf, x, y, used, total, ring, step, clock) {
    step = step || 14;
    for (let i = 0; i < total; i++) {
      const up = clock != null && i < used && Math.sin(2 * Math.PI * (clock / 1.2 - i * 0.18)) > 0.55;
      person_icon(surf, x + i * step, y, i < used, null, up ? -1 : 0);
    }
    if (ring) {
      const [first, take] = ring;
      D.rect(surf, T.PINK, [x + (first - 1) * step - 2, y - 3, (take - 1) * step + 15, 18], 1);
    }
    return x + total * step - (step - 10);
  }

  // A game's link mark (the classic one's link_mark and link_kind): from
  // fe.marks[game id] = {kind: "link" or "net"} and the parties of fe.link_state.
  const link_mark = (fe, g) => {
    const m = g && fe.marks ? fe.marks[g.id] : null;
    return m ? link_parties(fe, g).length > 0 : null;
  };
  const link_kind = (fe, g) => (g && fe.marks && fe.marks[g.id] ? fe.marks[g.id].kind : null);
  function link_parties(fe, g) {
    const ps = fe.link_state && fe.link_state.parties;
    return g && ps ? ps.filter(p => p.game === g.id) : [];
  }
  const link_party = (fe, g) => { const ps = link_parties(fe, g); return ps.length ? ps[0] : null; };
  V.link_mark = link_mark; V.link_kind = link_kind; V.link_parties = link_parties; V.link_party = link_party;

  // The mark in the corner of a thumbnail (grid and full screen).
  function link_badge(fe, ui, g, x, y, w, h) {
    const lit = link_mark(fe, g);
    if (lit == null) return;
    ui.fill([0x10, 0x12, 0x18], [x, y, 13, 13]);
    if (link_kind(fe, g) === "net") pads_icon(ui, x + 6, y + 6, lit, true);
    else globe_icon(ui, x + 6, y + 6, 5, lit);
    const party = lit ? link_party(fe, g) : null;
    if (party && h >= 30) {
      ui.fill([0x10, 0x12, 0x18], [x, y + h - 11, w, 11]);
      cabinet_row(ui, x + 3, y + h - 9, party.used, party.max || 1, null, 5, 7, 1);
    }
  }
  V.link_badge = link_badge;

  // The list's info column: the globe (lit when someone plays) and that party's cabinets.
  function link_info(fe, s, game, x, y) {
    if (link_mark(fe, game) == null) return 0;
    const party = link_party(fe, game);
    if (link_kind(fe, game) === "net") pads_icon(s, x + 7, y + 7, party != null);
    else globe_icon(s, x + 7, y + 7, 7, party != null);
    if (party) cabinet_row(s, x + 22, y + 3, party.used, party.max || 1, null, 5, 8, 1);
    return 18;
  }
  V.link_info = link_info;

  function bell_icon(ui, cx, cy, c) {
    ui.fill(c, [cx - 1, cy - 6, 2, 2]);
    D.polygon(ui, c, [[cx - 3, cy - 4], [cx + 2, cy - 4], [cx + 4, cy + 1], [cx + 5, cy + 3], [cx - 6, cy + 3], [cx - 5, cy + 1]]);
    ui.fill(c, [cx - 2, cy + 4, 3, 2]);
    D.line(ui, T.BG_DEEP, [cx - 2, cy - 3], [cx - 3, cy + 1]);
  }


  // The buttons of a window (button_hint): each one with its function's colour.
  const HINT_H = 22;
  V.HINT_H = HINT_H;
  function button_hint(ui, x, y, items) {
    const r = 7;
    for (const [f, label] of items) {
      const [color, draw_icon] = FUNCTION_STYLE[f];
      const w = 2 * r + 16 + W.width(label) + 8;
      W.block(ui, [x, y, w, HINT_H], T.BG_DEEP, null);
      ui.fill(shade(color, 0.25), [x + 1, y + 1, w - 2, HINT_H - 2]);
      D.rect(ui, color, [x, y, w, HINT_H], 1);
      const cx = x + r + 7, cy = y + 8;
      button3d(ui, cx, cy, r, color);
      let icon = new Surface(24, 24);
      draw_icon(icon, 12, 12, shade(color, 0.3));
      icon = transform.smoothscale(icon, [14, pyround(14 * FLAT)]);
      ui.blit(icon, [cx - 7, cy - (icon.h >> 1)]);
      W.text(ui, label, T.FG, cx + r + 7, y + 7);
      x += w + 6;
    }
  }
  V.button_hint = button_hint;
  // "b1:START" (the snapshot's buttons) -> ["b1", "START"]
  const hints = list => (list || []).filter(b => /^b\d:/.test(b)).map(b => [b.slice(0, 2), b.slice(3)]);

  // The game being linked: the waiting room, the copy of the files.
  function draw_lobby(fe, ui, now, s) {
    const net = !!s.net, members = s.members.length;
    const total = net ? Math.max(1, members) : s.max;
    const cols = WW() >= 300 ? 4 : 3;
    const rows = Math.ceil(total / cols);
    // (feview.draw_lobby) a altura do que mostra, no meio da tela.
    const pw = WW() - 16, ph = Math.min(HH() - 24, 100 + rows * 56), px = 8, py = (HH() - ph) >> 1;
    const cw = Math.floor((pw - 16) / cols);
    card(ui, [px, py, pw, ph]);
    W.text(ui, fit(s.title || "", pw - 40), T.YELLOW, px + 8, py + 8);
    if (s.net) pads_icon(ui, px + pw - 14, py + 12, true);
    else globe_icon(ui, px + pw - 14, py + 12, 7, true);
    const y0 = py + 28;
    const ch = Math.min(52, Math.floor((py + ph - y0 - 64) / rows) - 4);
    const full = ch >= 52;
    for (let i = 0; i < total; i++) {
      const cx = px + 8 + (i % cols) * cw, cy = y0 + Math.floor(i / cols) * (ch + 4);
      const lit = i < members, you = i + 1 === s.number;
      W.block(ui, [cx, cy, cw - 6, ch], T.BG_DEEP, null);
      D.rect(ui, lit ? T.GREEN : T.LINE, [cx, cy, cw - 6, ch], 1);
      if (full) cabinet_icon(ui, cx + ((cw - 6) >> 1) - 7, cy + 5, 14, 22, lit);
      let label = "#" + (i + 1);
      if (net && i < members) {
        const m = s.members[i];
        label = m.take === 1 ? "P" + m.first : "P" + m.first + "-" + (m.first + m.take - 1);
      }
      W.text(ui, label, lit ? T.GREEN : T.LINE, cx + ((cw - 6 - W.width(label)) >> 1), cy + (full ? 33 : 3));
      if (lit) {
        const name = tiny.fit(s.members[i].name || "", cw - 10);
        tiny.text(ui, name, you ? T.FG : T.COMMENT, cx + ((cw - 6 - tiny.width(name)) >> 1), cy + (full ? 44 : ch - 9));
      }
      if (you) D.rect(ui, T.PINK, [cx - 2, cy - 2, cw - 2, ch + 4], 1);
    }
    let y = y0 + rows * (ch + 4) + 4;
    if (net) {
      const width = s.capacity * 14 - 4;
      slots_row(ui, px + ((pw - width) >> 1), y, s.slots, s.capacity, [s.first, s.take]);
      y += 20;
    } else {
      globe_icon(ui, px + (pw >> 1) - 22, y + 6, 7, true);
      W.text(ui, members + "/" + total, T.GREEN, px + (pw >> 1) - 10, y + 2);
      y += 22;
    }
    let word, color;
    if (s.left != null) { word = s.left > 0 ? "STARTING " + Math.ceil(s.left) : "STARTING"; color = T.GREEN; }
    else if (s.closed) { word = "CLOSED"; color = T.RED; }
    else { word = "WAITING"; color = T.FG; }
    W.text(ui, word, color, px + ((pw - W.width(word)) >> 1), y);
    button_hint(ui, px + 8, py + ph - HINT_H - 6, hints(s.buttons));
  }

  function draw_transfer(fe, ui, now, s) {
    const pw = WW() - 16, ph = 136, px = 8, py = (HH() - ph) >> 1;
    card(ui, [px, py, pw, ph]);
    if (s.title) W.text(ui, fit(s.title, pw - 16), T.YELLOW, px + 8, py + 8);
    cabinet_icon(ui, px + 24, py + 26, 18, 26, true);
    cabinet_icon(ui, px + pw - 42, py + 26, 18, 26, false);
    D.rect(ui, T.PINK, [px + pw - 45, py + 23, 24, 32], 1);
    for (let i = 0; i < 5; i++) {
      const on = ipmod(now * 4, 6) === i;
      const x = px + 62 + i * 16;
      D.polygon(ui, on ? T.GREEN : GREEN_DIM, [[x, py + 32], [x, py + 46], [x + 9, py + 39]]);
    }
    progress_bar(ui, [px + 12, py + 64, pw - 24, 12], s.progress || 0);
    const pct = pyround((s.progress || 0) * 100) + "%";
    W.text(ui, pct, T.FG, px + ((pw - W.width(pct)) >> 1), py + 82);
    if (s.file) W.text(ui, fit(s.file, pw - 16), T.COMMENT, px + 8, py + 96);
    button_hint(ui, px + 8, py + ph - HINT_H - 6, hints(s.buttons));
  }

  function progress_bar(ui, bar, p) {
    D.rect(ui, T.LINE, bar, 1);
    ui.fill(T.GREEN, [bar[0] + 2, bar[1] + 2, pyround((bar[2] - 4) * Math.min(1, p)), bar[3] - 4]);
  }

  // What is missing to open a game (a Namco game to extract, a core or an
  // emulator to install, the Chihiro disc to prepare): the bar in the middle.
  function draw_unpack(fe, ui, now, s) {
    const pw = WW() - 16, ph = 104, px = 8, py = (HH() - ph) >> 1;
    card(ui, [px, py, pw, ph]);
    ui.blit(W.big(s.title || "EXTRACTING", 1, W.LABEL), [px + 10, py + 8]);
    if (s.name) tiny.text(ui, tiny.fit(s.name, pw - 20), T.COMMENT, px + 10, py + 20);
    progress_bar(ui, [px + 12, py + 36, pw - 24, 12], s.progress || 0);
    const label = pyround((s.progress || 0) * 100) + "%";
    W.text(ui, label, T.FG, px + ((pw - W.width(label)) >> 1), py + 52);
    if (s.file) tiny.text(ui, tiny.fit(String(s.file).toUpperCase(), pw - 20), T.COMMENT, px + 10, py + 66);
    button_hint(ui, px + 8, py + ph - HINT_H - 6, hints(s.buttons));
  }

  // ── The physical media ──
  const SILVER = [0xC8, 0xCC, 0xD8];
  const DISC_TILT = 0.36, STRIP_Y = 176, STRIP_H = 62;
  V.STRIP_Y = STRIP_Y; V.STRIP_H = STRIP_H;

  function disc(ui, cx, cy, r, on, spin) {
    if (on === undefined) on = true;
    spin = spin || 0;
    D.circle(ui, on ? SILVER : T.COMMENT, [cx, cy], r);
    if (r >= 6) {
      const rect = [cx - r + 2, cy - r + 2, 2 * r - 4, 2 * r - 4];
      [T.PURPLE, T.CYAN, T.PINK, T.YELLOW].forEach((color, k) => {
        const a = spin + k * Math.PI / 2;
        D.arc(ui, on ? color : T.LINE, rect, a, a + 0.55, Math.max(1, Math.trunc(r / 4)));
      });
    }
    D.circle(ui, T.LINE, [cx, cy], Math.max(2, pyround(r * 0.36)));
    D.circle(ui, T.BG_DEEP, [cx, cy], Math.max(1, pyround(r * 0.18)));
    D.circle(ui, T.LINE, [cx, cy], r, 1);
  }

  function drive_icon(ui, cx, cy, s, on, hasDisc) {
    const w = pyround(s * 0.95), h = pyround(s * 0.3), r = pyround(s * 0.36);
    if (hasDisc) disc(ui, cx, cy - pyround(s * 0.08), r, on);
    else D.circle(ui, T.LINE, [cx, cy - pyround(s * 0.08)], r, 1);
    const body = [cx - (w >> 1), cy + pyround(s * 0.18), w, h];
    W.block(ui, body, T.BG, null);
    D.rect(ui, on ? T.FG : T.COMMENT, body, 1);
    D.line(ui, T.COMMENT, [body[0] + 3, body[1] + (h >> 1)], [body[0] + w - 9, body[1] + (h >> 1)]);
    ui.fill(on ? (hasDisc ? T.GREEN : T.ORANGE) : T.LINE, [body[0] + w - 6, body[1] + (h >> 1) - 1, 3, 2]);
  }

  function cart(ui, cx, cy, s, color, label) {
    const w = pyround(s * 0.7), h = pyround(s * 0.8);
    const x = cx - (w >> 1), y = cy - (h >> 1);
    D.polygon(ui, color, [[x, y + 3], [x + 3, y], [x + w - 3, y], [x + w, y + 3], [x + w, y + h], [x, y + h]]);
    D.rect(ui, T.BG_DEEP, [x, y, w, h], 1);
    ui.fill(label || T.FG, [x + 3, y + 4, w - 6, pyround(h * 0.45)]);
    for (let i = 0; i < 3; i++) D.line(ui, shade(color, 0.6), [x + 3, y + h - 4 - i * 3], [x + w - 4, y + h - 4 - i * 3]);
  }

  function oscr_icon(ui, cx, cy, s, on, now) {
    cart(ui, cx, cy - pyround(s * 0.2), pyround(s * 0.55), on ? T.PURPLE : T.COMMENT, on ? T.FG : T.LINE);
    const w = pyround(s * 0.95), h = pyround(s * 0.32);
    const body = [cx - (w >> 1), cy + pyround(s * 0.12), w, h];
    W.block(ui, body, on ? [0x1F, 0x5F, 0x3F] : T.BG, null);
    D.rect(ui, on ? T.FG : T.COMMENT, body, 1);
    ui.fill(on ? T.CYAN : T.LINE, [body[0] + 3, body[1] + 3, pyround(w * 0.4), h - 6]);
    D.circle(ui, on ? T.FG : T.COMMENT, [body[0] + w - 7, body[1] + (h >> 1)], Math.max(2, Math.trunc(h / 3)));
    if (on && ipmod((now || 0) * 3, 2)) ui.fill(T.RED, [body[0] + w - 14, body[1] + 2, 2, 2]);
  }

  function rip_icon(ui, cx, cy, on, oscr) {
    const c = on ? T.ORANGE : T.COMMENT;
    D.polygon(ui, c, [[cx - 13, cy + 2], [cx - 5, cy + 2], [cx - 2, cy + 5], [cx + 13, cy + 5], [cx + 13, cy + 15], [cx - 13, cy + 15]]);
    if (oscr) cart(ui, cx, cy - 9, 16, on ? T.PURPLE : T.COMMENT, on ? T.FG : T.LINE);
    else disc(ui, cx, cy - 9, 7, on);
    arrow(ui, cx, cy + 3, [0, 1], on ? T.GREEN : T.LINE, 4);
  }

  function emu_icon(ui, cx, cy, icon, on, scale) {
    if (on === undefined) on = true;
    scale = scale || 1;
    let img = icon && T.icon ? T.icon(icon, scale) : null;
    if (!img) img = W.big((icon || "?").slice(0, 1).toUpperCase(), scale, on ? W.MARQUEE : [T.COMMENT]);
    else if (!on) { img = img.copy(); img.set_alpha(110); }
    ui.blit(img, [cx - (img.w >> 1), cy - (img.h >> 1)]);
  }

  function swap_icon(ui, cx, cy, on, icon) {
    emu_icon(ui, cx, cy - 2, icon, on, 2);
    const c = on ? T.PINK : T.COMMENT;
    D.line(ui, c, [cx - 10, cy + 16], [cx + 8, cy + 16]);
    arrow(ui, cx + 10, cy + 16, [1, 0], c, 3);
    D.line(ui, c, [cx - 8, cy + 20], [cx + 10, cy + 20]);
    arrow(ui, cx - 10, cy + 20, [-1, 0], c, 3);
  }

  // The PHYSICAL MEDIA row under the systems ribbon (fe.devices, fe.strip:
  // the tile picked, null with the focus on the ribbon).
  function draw_media_strip(fe, ui, now) {
    // A program with a row of its own there (fe.draw_strip_row: the Matchmaker's DUEL) draws it instead.
    if (fe.draw_strip_row) return fe.draw_strip_row(ui, now);
    const devices = fe.devices || [];
    if (!devices.length) return;
    const g = ribbon_geom(fe);
    const bandY = g.band_y, bandH = g.band_h;
    const [titleDy, tileDy, nameDy, stateDy] = g.row;
    const focus = fe.strip, media = focus != null;
    if (media) shade_rect(ui, [0, bandY + 1, WW(), bandH - 2], 130);
    const blink = blink_on(now);
    if (!media && blink) ribbon_arrow(ui, fe, g);
    const y0 = g.strip_y;
    tiny.centered(ui, "PHYSICAL MEDIA", media ? T.CYAN : T.COMMENT, WW() >> 1, y0 + titleDy);
    if (media && blink) arrow(ui, WW() >> 1, y0 - 1, [0, -1], T.PINK, 3);
    const n = devices.length, size = 30;
    const gap = Math.max(6, Math.min(34, Math.floor((WW() - 16 - n * size) / Math.max(1, n - 1))));
    const x0 = (WW() - (n * size + (n - 1) * gap)) >> 1;
    devices.forEach((d, i) => {
      const x = x0 + i * (size + gap), y = y0 + tileDy;
      const on = media && i === focus;
      if (on) { tile_frame(ui, [x, y, size, size], true, now); D.rect(ui, T.PINK, [x, y, size, size], 2); }
      else { W.block(ui, [x, y, size, size], T.BG, null); D.rect(ui, T.LINE, [x, y, size, size], 1); }
      const lit = on || !media;
      if (d.kind === "oscr") oscr_icon(ui, x + (size >> 1), y + (size >> 1) + 2, size - 6, lit, now);
      else drive_icon(ui, x + (size >> 1), y + (size >> 1), size - 6, lit, d.state === "disc");
      tiny.centered(ui, d.name, on ? T.FG : T.COMMENT, x + (size >> 1), y + size + nameDy);
      const good = d.state === "disc" || d.state === "carts";
      tiny.centered(ui, d.label || "", lit ? (good ? T.GREEN : T.ORANGE) : T.LINE, x + (size >> 1), y + size + stateDy);
    });
  }
  V.draw_media_strip = draw_media_strip;

  function draw_media_load(fe, ui, now, s) {
    const pw = Math.min(228, WW() - 8), ph = 82, px = (WW() - pw) >> 1, py = (HH() - ph) >> 1;
    card(ui, [px, py, pw, ph]);
    if (s.oscr) oscr_icon(ui, px + 32, py + 42, 40, true, now);
    else disc(ui, px + 32, py + 40, 20, true, now * 7);
    W.text(ui, "READING" + ".".repeat(ipmod(now * 3, 4)), T.FG, px + 62, py + 18);
    tiny.text(ui, tiny.fit(s.where || "", pw - 70), T.COMMENT, px + 62, py + 32);
    tiny.text(ui, tiny.fit(s.step || "WHICH CONSOLE IS IT?", pw - 70), T.CYAN, px + 62, py + 44);
    const bx = px + 62, bw = pw - 74, seg = 28;
    D.rect(ui, T.LINE, [bx, py + 58, bw, 6], 1);
    const k = (now * 0.9) % 1;
    const sx = bx + 1 + pyround((bw - seg - 2) * (0.5 - 0.5 * Math.cos(k * 2 * Math.PI)));
    ui.fill(T.GREEN, [sx, py + 60, seg, 2]);
  }

  function draw_media_card(fe, ui, now, s) {
    const pw = Math.min(252, WW() - 8), ph = 120, px = (WW() - pw) >> 1, py = ((HH() - ph) >> 1) - 4;
    card(ui, [px, py, pw, ph]);
    marquee(ui, s.title || "", T.YELLOW, px + 8, py + 8, pw - 16, now);
    tiny.text(ui, tiny.fit(s.sub || "", pw - 16), T.COMMENT, px + 8, py + 20);
    const kinds = ["play", "emu", "rip"], n = 3, size = 48, gap = 16;
    const tx0 = px + ((pw - (n * size + (n - 1) * gap)) >> 1), ty = py + 30;
    const sel = (s.sel || 0) % n;
    kinds.forEach((kind, i) => {
      const x = tx0 + i * (size + gap), on = i === sel;
      tile_frame(ui, [x, ty, size, size], on, now);
      D.rect(ui, on ? T.PINK : T.LINE, [x, ty, size, size], on ? 2 : 1);
      const cx = x + (size >> 1), cy = ty + (size >> 1);
      if (kind === "play") { play_icon(ui, cx - 2, cy - 2, on ? T.GREEN : T.COMMENT); emu_icon(ui, x + size - 7, ty + size - 7, s.icon, on, 1); }
      else if (kind === "emu") swap_icon(ui, cx, cy - 6, on, s.icon);
      else rip_icon(ui, cx, cy, on, !!s.oscr);
    });
    const label = (s.tiles || ["PLAY", "EMULATOR", "RIP TO FOLDER"])[sel];
    ui.blit(W.big(label, 1, W.LABEL), [px + ((pw - W.width(label)) >> 1), ty + size + 10]);
    const detail = kinds[sel] === "rip" ? s.dest || "" : s.emulator || "";
    tiny.centered(ui, tiny.fit(detail, pw - 16), T.CYAN, px + (pw >> 1), ty + size + 23);
  }

  function draw_media_list(fe, ui, now, s) {
    const rows = s.rows || [];
    const pw = Math.min(236, WW() - 8), shown = Math.min(rows.length, 6);
    const ph = 38 + shown * 22 + (s.note ? 14 : 0);
    const px = (WW() - pw) >> 1, py = ((HH() - ph) >> 1) - 4;
    card(ui, [px, py, pw, ph]);
    ui.blit(W.big(s.head || "", 1, W.LABEL), [px + 8, py + 8]);
    tiny.text(ui, tiny.fit(s.title || "", pw - 16), T.COMMENT, px + 8, py + 20);
    const top = Math.max(0, Math.min(s.sel - shown + 1, rows.length - shown));
    for (let i = top; i < top + shown; i++) {
      const row = rows[i], y = py + 30 + (i - top) * 22, on = i === s.sel;
      if (on) { tile_frame(ui, [px + 6, y, pw - 12, 20], true, now); D.rect(ui, T.PINK, [px + 6, y, pw - 12, 20], 1); }
      emu_icon(ui, px + 18, y + 10, row.icon, true, 1);
      W.text(ui, fit(row.label, pw - 100), on ? T.FG : T.COMMENT, px + 30, y + 6);
      if (row.more) arrow(ui, px + pw - 16, y + 10, [1, 0], on ? T.PINK : T.LINE, 4);
      else if (row.tag) tiny.text(ui, row.tag, on ? T.CYAN : T.LINE, px + pw - 12 - tiny.width(row.tag), y + 8);
      if (row.current) D.lines(ui, T.GREEN, false, [[px + pw - 62, y + 9], [px + pw - 59, y + 12], [px + pw - 54, y + 6]], 2);
    }
    if (rows.length > shown) W.scrollbar(ui, px + pw - 4, py + 30, shown * 22, top, shown, rows.length);
    if (s.note) tiny.centered(ui, s.note, T.COMMENT, px + (pw >> 1), py + ph - 12);
  }

  const CART_COLORS = { SNES: T.PURPLE, MD: T.RED, N64: T.GREEN, GB: T.YELLOW, GBA: T.CYAN };

  function draw_media_carts(fe, ui, now, s) {
    const carts = s.carts || [], n = carts.length;
    const pw = Math.min(WW() - 8, 40 + n * 118), ph = 132;
    const px = (WW() - pw) >> 1, py = ((HH() - ph) >> 1) - 4;
    card(ui, [px, py, pw, ph]);
    ui.blit(W.big("CARTRIDGE READER", 1, W.LABEL), [px + 8, py + 8]);
    tiny.text(ui, n + " CARTRIDGES FOUND - PICK ONE", T.COMMENT, px + 8, py + 20);
    const gap = 10, tw = Math.min(116, Math.floor((pw - 16 - gap * (n - 1)) / n));
    const tx0 = px + ((pw - (n * tw + (n - 1) * gap)) >> 1);
    const sel = (s.sel || 0) % Math.max(1, n);
    carts.forEach((c, i) => {
      const x = tx0 + i * (tw + gap), y = py + 30, on = i === sel;
      tile_frame(ui, [x, y, tw, 70], on, now);
      D.rect(ui, on ? T.PINK : T.LINE, [x, y, tw, 70], on ? 2 : 1);
      cart(ui, x + (tw >> 1), y + 24, 40, on ? CART_COLORS[c.system] || T.PURPLE : T.COMMENT, on ? T.FG : T.LINE);
      tiny.centered(ui, c.system + " SLOT", on ? T.CYAN : T.LINE, x + (tw >> 1), y + 50);
      tiny.centered(ui, tiny.fit(c.console || c.system, tw - 8), on ? T.FG : T.COMMENT, x + (tw >> 1), y + 58);
    });
    if (n) marquee(ui, carts[sel].title || "?", T.YELLOW, px + 8, py + ph - 18, pw - 16, now);
  }

  function draw_media_rip(fe, ui, now, s) {
    const pw = WW() - 16, ph = 112, px = 8, py = (HH() - ph) >> 1;
    card(ui, [px, py, pw, ph]);
    ui.blit(W.big(s.head || "RIPPING", 1, W.LABEL), [px + 10, py + 8]);
    tiny.text(ui, tiny.fit(s.title || "", pw - 60), T.COMMENT, px + 10, py + 20);
    if (s.oscr) oscr_icon(ui, px + pw - 24, py + 18, 26, true, now);
    else disc(ui, px + pw - 22, py + 16, 10, true, now * 9);
    progress_bar(ui, [px + 12, py + 34, pw - 24, 12], s.progress || 0);
    const label = pyround((s.progress || 0) * 100) + "%";
    W.text(ui, label, T.FG, px + ((pw - W.width(label)) >> 1), py + 50);
    tiny.text(ui, tiny.fit(s.step || "", pw - 20), T.COMMENT, px + 10, py + 64);
    tiny.text(ui, tiny.fit(s.dest || "", pw - 20), T.CYAN, px + 10, py + 72);
    button_hint(ui, px + 8, py + ph - HINT_H - 6, hints(s.buttons));
  }

  const FLOAT_PERIOD = 1.8, INSERT_TIME = 0.8;
  const ease_io = p => { p = Math.max(0, Math.min(1, p)); return p * p * (3 - 2 * p); };

  function disc_outline(ui, cx, cy, w, color) {
    const h = Math.max(4, pyround(w * DISC_TILT));
    const rect = [pyround(cx - w / 2), pyround(cy - h / 2), pyround(w), h];
    D.ellipse(ui, T.BG_DEEP, rect);
    D.ellipse(ui, color, rect, 2);
    const hw = pyround(w * 0.3), hh = Math.max(2, pyround(h * 0.3));
    D.ellipse(ui, shade(color, 0.55), [rect[0] + ((rect[2] - hw) >> 1), rect[1] + ((rect[3] - hh) >> 1), hw, hh], 1);
  }

  function cart_outline(ui, cx, top, w, h, color) {
    const x = pyround(cx - w / 2);
    const pts = [[x, top + 4], [x + 4, top], [x + w - 4, top], [x + w, top + 4], [x + w, top + h], [x, top + h]];
    D.polygon(ui, T.BG_DEEP, pts);
    D.polygon(ui, color, pts, 2);
    D.rect(ui, shade(color, 0.55), [x + 6, top + 6, w - 12, (h >> 1) - 2], 1);
  }

  function clipped(ui, rect, fn) {
    const clip6 = ui.push_clip([rect[0], rect[1], rect[2], rect[3]]);
    try { fn(); } finally { ui.pop_clip(clip6); }
  }

  // The boot from media without a disc: the drive, the disc asking to go in,
  // NO DISC and button 2 to the game list. s.inserted: the disc went in (at
  // fe.flow_inserted, the page's clock).
  function draw_media_none(fe, back, now, s) {
    fe.bg.draw(back, now - fe.start);
    const ui = new Surface(WW(), HH());
    W.frame(ui, {}, "FliperOS", []);
    const since = fe.flow_since || now;
    const inserted = s.inserted ? fe.flow_inserted : null;
    if (s.cart) { draw_cart_none(ui, s, now, since, inserted); back.blit(ui, [0, 0]); return; }
    const cx = WW() >> 1, dw = 132, dh = 28;
    const body = [cx - (dw >> 1), 62, dw, dh];
    const slot = body[1] + 18;
    const e = inserted != null ? now - inserted : 0;
    const done = inserted != null && e >= INSERT_TIME;
    D.rect(ui, T.COMMENT, body, 1);
    D.line(ui, inserted != null ? T.GREEN : T.FG, [cx - 44, slot], [cx + 44, slot], 2);
    const led = done && ipmod(now * 6, 2) ? T.GREEN : (done ? T.LINE : T.COMMENT);
    ui.fill(led, [body[0] + dw - 12, body[1] + 6, 4, 2]);
    const rest = 140, w = 76;
    if (inserted == null) {
      const k = 0.5 - 0.5 * Math.cos((now - since) / FLOAT_PERIOD * 2 * Math.PI);
      const c = lerp_color(T.LINE, T.PINK, k);
      D.lines(ui, c, false, [[cx - 6, slot + 24], [cx, slot + 18], [cx + 6, slot + 24]], 2);
      disc_outline(ui, cx, rest - 10 * k, w, T.CYAN);
      const msg = s.msg || "NO DISC";
      ui.blit(W.big(msg, 2, W.MARQUEE), [(WW() - W.width(msg) * 2) >> 1, 172]);
      tiny.centered(ui, tiny.fit(s.sub || "", WW() - 16), T.FG, WW() >> 1, 194);
      button_hint(ui, (WW() - 110) >> 1, 206, [["b2", "GAME LIST"]]);
    } else if (!done) {
      const y = rest + (slot - 2 - rest - w * DISC_TILT / 2) * ease_io(e / INSERT_TIME);
      clipped(ui, [0, slot + 1, WW(), HH() - slot - 1], () => disc_outline(ui, cx, y, w, T.CYAN));
    } else W.centered(ui, "READING THE DISC", T.GREEN, 172);
    back.blit(ui, [0, 0]);
  }

  function draw_cart_none(ui, s, now, since, inserted) {
    const cx = WW() >> 1, cw = 48, ch = 40;
    const body = [cx - 66, 116, 132, 26];
    const slot = body[1] + 8;
    const e = inserted != null ? now - inserted : 0;
    const done = inserted != null && e >= INSERT_TIME;
    D.rect(ui, T.COMMENT, body, 1);
    const led = done && ipmod(now * 6, 2) ? T.GREEN : (done ? T.LINE : T.COMMENT);
    ui.fill(led, [body[0] + body[2] - 12, body[1] + body[3] - 8, 4, 2]);
    const rest = slot - ch - 22, seated = slot - (6 + (ch >> 1) - 2) - 4;
    if (inserted != null) {
      const y = rest + (seated - rest) * ease_io(e / INSERT_TIME);
      clipped(ui, [0, 0, WW(), slot], () => cart_outline(ui, cx, pyround(y), cw, ch, T.CYAN));
      D.line(ui, T.GREEN, [cx - 30, slot], [cx + 30, slot], 2);
      if (done) W.centered(ui, "READING THE CARTRIDGE", T.GREEN, 172);
      return;
    }
    D.line(ui, T.FG, [cx - 30, slot], [cx + 30, slot], 2);
    const k = 0.5 - 0.5 * Math.cos((now - since) / FLOAT_PERIOD * 2 * Math.PI);
    D.lines(ui, lerp_color(T.LINE, T.PINK, k), false, [[cx - 6, slot - 14], [cx, slot - 8], [cx + 6, slot - 14]], 2);
    cart_outline(ui, cx, pyround(rest + 8 * k), cw, ch, T.CYAN);
    const msg = s.msg || "NO CARTRIDGE";
    ui.blit(W.big(msg, 2, W.MARQUEE), [(WW() - W.width(msg) * 2) >> 1, 172]);
    tiny.centered(ui, tiny.fit(s.sub || "", WW() - 16), T.FG, WW() >> 1, 194);
    button_hint(ui, (WW() - 110) >> 1, 206, [["b2", "GAME LIST"]]);
  }

  // The new disk (gui/festorage.py): the question, setting up and the result.
  function draw_storage(fe, ui, now, s) {
    const pw = Math.min(290, WW() - 6), ph = 124, px = (WW() - pw) >> 1, py = (HH() - ph) >> 1;
    const cx = WW() >> 1;
    card(ui, [px, py, pw, ph]);
    const titleColor = s.stage === "done" ? (s.ok ? T.GREEN : T.RED) : s.stage === "ask" ? T.YELLOW : T.FG;
    if (s.batocera && (s.stage === "ask" || (s.stage === "done" && s.ok))) emu_icon(ui, cx - (W.width(s.title) >> 1) - 14, py + 14, "batocera");
    W.centered(ui, s.stage === "work" ? "SETTING UP" + ".".repeat(ipmod(now * 3, 4)) : s.title, titleColor, py + (s.stage === "work" ? 38 : 10));
    let y = py + (s.stage === "work" ? 58 : 26);
    (s.lines || []).forEach((line, i) => {
      for (const part of wrap_tiny(line, pw - 16)) {
        tiny.centered(ui, part, i === 0 ? T.FG : i === 2 ? T.ORANGE : T.COMMENT, cx, y);
        y += 8;
      }
      y += 4;
    });
    if (s.buttons && s.buttons.length === 2) {
      W.button(ui, s.buttons[0], cx - 50, py + 90, s.sel === 0);
      W.button(ui, s.buttons[1], cx + 50, py + 90, s.sel === 1);
    } else if (s.buttons && s.buttons.length) W.button(ui, s.buttons[0], cx, py + 90, true);
  }

  // The network notice (gui/fenet.py, feview.draw_netcheck): checking, the lit
  // globe and CONNECTING; failed, the Matchmaker's offline notice with TRY
  // AGAIN and BACK. (Its flat icons are the Matchmaker's: sdk/pixel/mmview.js.)
  const NET_CLEAR = [0, 0, 0, 0];
  const NET_FLAT = {
    retry(leaf, c, k) {
      const o = 8 * k, r = 5 * k, w = 2 * k;
      D.circle(leaf, c, [o, o], r, w);
      D.polygon(leaf, NET_CLEAR, [[o, o], [o, 0], [o + 8 * k, 0], [o + 8 * k, o - k]]);
      const tip = o + r - Math.floor(w / 2);
      D.polygon(leaf, c, [[tip - 3 * k, o - k], [tip + 3 * k, o - k], [tip, o - 5 * k]]);
    },
    back(leaf, c, k) {
      const o = 8 * k;
      D.polygon(leaf, c, [[o - 6 * k, o], [o - k, o - 5 * k], [o - k, o + 5 * k]]);
      leaf.fill(c, [o - k, o - 2 * k, 7 * k, 4 * k]);
    },
    close(leaf, c, k) {
      const o = 8 * k;
      D.line(leaf, c, [o - 4 * k, o - 4 * k], [o + 4 * k, o + 4 * k], 3 * k);
      D.line(leaf, c, [o - 4 * k, o + 4 * k], [o + 4 * k, o - 4 * k], 3 * k);
    },
  };
  function net_flat(ui, name, cx, cy, color, scale) {
    const leaf = new Surface(16 * scale, 16 * scale);
    NET_FLAT[name](leaf, color, scale);
    ui.blit(leaf, [cx - Math.floor(leaf.w / 2), cy - Math.floor(leaf.h / 2)]);
  }
  const NET_GLOBE_DIM = [0x3C, 0x6E, 0x50];
  const NET_COLORS = [T.CYAN, T.PINK];
  function draw_netcheck(fe, ui, now, s) {
    const cx = WW() >> 1;
    const textc = (ln, color, y) => W.text(ui, ln, color, (WW() - W.width(ln)) >> 1, y);
    if (s.checking) {
      const pw = 200, ph = 76, px = (WW() - pw) >> 1, py = (HH() - ph) >> 1;
      card(ui, [px, py, pw, ph]);
      globe_icon(ui, cx, py + 22, 14, true);
      const dots = ipmod(now * 3, 4);
      textc("CONNECTING" + ".".repeat(dots) + " ".repeat(3 - dots), T.CYAN, py + 44);
      tiny.centered(ui, tiny.fit(s.what || "", pw - 12), T.COMMENT, cx, py + ph - 12);
      return;
    }
    const w = 240, h = 190, x0 = (WW() - w) >> 1, y0 = 24;
    W.block(ui, [x0, y0, w, h], T.BG_DEEP, T.PURPLE);
    D.rect(ui, T.PINK, [x0, y0, w, h], 1);
    const gy = y0 + 25;
    globe_icon(ui, cx, gy, 13, false, NET_GLOBE_DIM);
    W.block(ui, [cx + 6, gy + 3, 13, 13], T.BG_DEEP, null);
    net_flat(ui, "close", cx + 12, gy + 9, T.RED, 1);
    const big = W.big(s.title, 2, [T.ORANGE, T.ORANGE, T.YELLOW]);
    const shadow = W.big(s.title, 2, [T.PURPLE]);
    const bx = (WW() - big.w) >> 1;
    ui.blit(shadow, [bx + 1, y0 + 47]);
    ui.blit(big, [bx, y0 + 46]);
    let y = y0 + 70;
    for (const ln of s.text || []) { textc(ln, T.ORANGE, y); y += 12; }
    y += 4;
    for (const ln of s.hint || []) { textc(ln, T.COMMENT, y); y += 12; }
    const size = 44, gap = 10, tx = (WW() - (2 * size + gap)) >> 1, ty = y0 + h - size - 22;
    ["retry", "back"].forEach((name, i) => {
      const x = tx + i * (size + gap), on = s.sel === i;
      tile_frame(ui, [x, ty, size, size], on, now);
      D.rect(ui, on ? T.PINK : T.LINE, [x, ty, size, size], on ? 2 : 1);
      net_flat(ui, name, x + (size >> 1), ty + (size >> 1), on ? NET_COLORS[i] : T.COMMENT, 2);
    });
    textc((s.choices || ["TRY AGAIN", "BACK"])[s.sel] || "", T.YELLOW, ty + size + 6);
  }

  // The FliperOS screen open (fliperos.flow), over the dimmed screen; the
  // boot from media without a disc takes the whole screen.
  function draw_flow_screen(fe, back, now, t) {
    const s = fe.flow;
    if (!s) return;
    if (s.kind === "medianone") { draw_media_none(fe, back, now, s); return; }
    dim(back, 160);
    const top = fe.top_layer;
    top.fill([0, 0, 0, 0]);
    if (s.kind.startsWith("media") && fe.strip != null) {
      // The card over the row it came from (the ribbon dimmed behind).
      draw_ribbon(fe, top, t);
      draw_media_strip(fe, top, t);
      back.blit(top, [0, 0]);
      dim(back, 120);
      top.fill([0, 0, 0, 0]);
    }
    const draw = { lobby: draw_lobby, transfer: draw_transfer, unpack: draw_unpack, mediaload: draw_media_load,
      mediacard: draw_media_card, medialist: draw_media_list, mediacarts: draw_media_carts, mediarip: draw_media_rip,
      storage: draw_storage, confirm: draw_confirm, netcheck: draw_netcheck }[s.kind];
    if (draw) draw(fe, top, t, s);
    back.blit(top, [0, 0]);
  }
  V.draw_flow_screen = draw_flow_screen;

  // (what the Matchmaker's screens use: sdk/pixel/mmview.js)
  Object.assign(V, { blit_center, cabinet_icon, chip, draw_hint, draw_top, expand_mark, fit, leave, option_row, part, person_icon, picture, play_icon, plus_mark, slots_row, tile_frame, title_logo, draw_list, list_row, draw_options, back_icon, GREEN_DIM, POP_ACT });

  root.V = V;
})(this);
