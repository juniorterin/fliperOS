/*
 * theme.js: the pygame frontend's theme.py, widgets.py, tiny.py and
 * background.py, the parts the frontend drawing (view.js) uses, with the
 * same names: T (the colours, the icons), W (text, title, blocks), tiny (the
 * 3x5 letters) and BG (the animated backgrounds).
 */
(function (root) {
  "use strict";
  const A = root.FLIPEROS_ASSETS;
  const { Surface, draw, transform } = root.PG;
  const hex = h => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];

  // ── theme.py ──
  const T = {};
  // Python's round (half to even: 10.5 -> 10, 11.5 -> 12); the files here port
  // Python, and Math.round (half up) moved an icon a pixel.
  // Python's round(): half to even. (x - floor(x) is exact; floor(x + 0.5) was not: 0.49999999999999994 + 0.5 is 1.0)
  T.pyround = x => { const f = Math.floor(x), d = x - f; return d > 0.5 ? f + 1 : d < 0.5 ? f : (f % 2 === 0 ? f : f + 1); };
  const pyround = T.pyround;
  // Python's int(x) % n (the blinks: int(now * 2.5) % 2): int cuts towards
  // zero and % never comes out negative, as Math.floor and JS's % do.
  T.ipmod = (x, n) => { const a = Math.trunc(x) % n; return a < 0 ? a + n : a; };

  // Python's random.Random(seed) (MT19937 seeded by init_by_array, as CPython).
  function PyRandom(seed) {
    const mt = new Uint32Array(624);
    let mti = 625;
    const init = s => {
      mt[0] = s >>> 0;
      for (mti = 1; mti < 624; mti++) {
        const p = mt[mti - 1] ^ (mt[mti - 1] >>> 30);
        mt[mti] = (Math.imul(1812433253, p) + mti) >>> 0;
      }
    };
    // Python seeds an int with init_by_array of its 32-bit pieces.
    let n = Math.abs(Math.trunc(seed));
    const key = [];
    do { key.push(n % 4294967296); n = Math.floor(n / 4294967296); } while (n > 0);
    init(19650218);
    let i = 1, j = 0;
    for (let k = Math.max(624, key.length); k; k--) {
      const p = mt[i - 1] ^ (mt[i - 1] >>> 30);
      mt[i] = ((mt[i] ^ Math.imul(p, 1664525)) + key[j] + j) >>> 0;
      i++; j++;
      if (i >= 624) { mt[0] = mt[623]; i = 1; }
      if (j >= key.length) j = 0;
    }
    for (let k = 623; k; k--) {
      const p = mt[i - 1] ^ (mt[i - 1] >>> 30);
      mt[i] = ((mt[i] ^ Math.imul(p, 1566083941)) - i) >>> 0;
      i++;
      if (i >= 624) { mt[0] = mt[623]; i = 1; }
    }
    mt[0] = 0x80000000;
    mti = 624;
    const genrand = () => {
      if (mti >= 624) {
        for (let kk = 0; kk < 624; kk++) {
          const y = (mt[kk] & 0x80000000) | (mt[(kk + 1) % 624] & 0x7fffffff);
          mt[kk] = mt[(kk + 397) % 624] ^ (y >>> 1) ^ (y & 1 ? 0x9908b0df : 0);
        }
        mti = 0;
      }
      let y = mt[mti++];
      y ^= y >>> 11;
      y ^= (y << 7) & 0x9d2c5680;
      y ^= (y << 15) & 0xefc60000;
      y ^= y >>> 18;
      return y >>> 0;
    };
    const random = () => ((genrand() >>> 5) * 67108864 + (genrand() >>> 6)) / 9007199254740992;
    // getrandbits, randrange (_randbelow) and randbytes as CPython does them.
    const getrandbits = k => (k >= 32 ? genrand() : genrand() >>> (32 - k));
    const randrange = n => {
      const k = Math.floor(Math.log2(n)) + 1;
      let r = getrandbits(k);
      while (r >= n) r = getrandbits(k);
      return r;
    };
    // getrandbits(8 n).to_bytes(n, "little"): 32-bit words from the lowest, the last cut from the top.
    const randbytes = n => {
      const out = new Uint8Array(n);
      for (let i = 0; i < n; i += 4) {
        const left = Math.min(4, n - i), w = left === 4 ? genrand() : genrand() >>> (32 - 8 * left);
        for (let b = 0; b < left; b++) out[i + b] = (w >>> (8 * b)) & 255;
      }
      return out;
    };
    return { random, uniform: (a, b) => a + (b - a) * random(), getrandbits, randrange, randbytes };
  }
  T.PyRandom = PyRandom;
  for (const [k, v] of Object.entries(A.colors)) T[k] = hex(v);
  T.WIDTH = A.screen[0]; T.HEIGHT = A.screen[1];
  T.SAFE_X = A.safe[0]; T.SAFE_W = A.safe[1]; T.SAFE_Y = 10;
  T.VERTICAL = null;
  T.BRAND = "FliperOS";
  T.BRAND_OS = T.PURPLE;
  T.ICON_COLORS = {};
  for (const [k, v] of Object.entries(A.iconColors)) T.ICON_COLORS[k] = hex(v);
  T.ICONS = A.icons;
  T.SMALL = A.small;
  const BRAND_UPPER = /(?<!\.)\bFLIPEROS\b(?![\\/@]|\.\w)/g;
  T.brand = s => String(s).replace(BRAND_UPPER, "FliperOS");
  T.brand_os = c => (c[0] === T.BRAND_OS[0] && c[1] === T.BRAND_OS[1] && c[2] === T.BRAND_OS[2] ? T.PINK : T.BRAND_OS);
  T.brand_spans = s => {
    const out = [], re = /FliperOS/g;
    let m;
    while ((m = re.exec(s))) out.push([m.index + 6, m.index + 8]);
    return out;
  };

  // The upright monitor: the 240x320 logical screen (theme.py's set_orientation).
  T.set_orientation = function (orientation) {
    T.VERTICAL = orientation === "vertical-cw" || orientation === "vertical-ccw" ? orientation : null;
    T.WIDTH = T.VERTICAL ? 240 : 320; T.HEIGHT = T.VERTICAL ? 320 : 240;
    T.SAFE_X = T.VERTICAL ? 10 : 16; T.SAFE_Y = T.VERTICAL ? 16 : 10;
    T.SAFE_W = T.WIDTH - 2 * T.SAFE_X;
  };

  // A flat screen (theme.set_screen; boot.screen.fit): the page as wide as the
  // screen at 240 lines or more. The tube and the upright monitor stay as they are.
  T.FIT = false;
  T.set_screen = function (w, h) {
    if (T.VERTICAL || !(w > 0 && h > 0)) return;
    T.WIDTH = Math.max(240, Math.min(w | 0, 640)); T.HEIGHT = Math.max(240, Math.min(h | 0, 300));
    T.SAFE_W = T.WIDTH - 2 * T.SAFE_X;
    T.FIT = true;
  };

  const font = new PG.Font(A.font8);
  T.font = () => font;

  // ── The theme's own pictures (the default theme carries them all: a theme
  // made from it carries its copy, and can redraw them) ──
  // T.ROOT: the theme's folder ("/theme/ID/"; a page elsewhere sets it).
  // icons/PATH: the icons (gui/icons: the programs, metapics/, matchmaker/);
  // logos/: each system's written logo + index.json (tools/themes/export-logos.py).
  // What the theme does not have comes from FliperOS (/sys/icon, /sys/logo):
  // a theme without the folders, the logo a person uploaded for a group.
  T.ROOT = (location.pathname.match(/^\/theme\/[^/]+\//) || [null])[0];
  T.icon_url = function (rel) {
    const own = T.ROOT ? T.ROOT + "icons/" + rel : null;
    return own && !PG.image.failed(own) ? own : "/sys/icon?path=" + encodeURIComponent(rel);
  };
  // {name: key of logos/index.json, or null for FliperOS's} from the
  // categories (fliperos-ui logo_key: with the Setup's aliases, the group logos).
  T.LOGO_KEYS = {};
  T.logos = null;
  T.load_logos = function () {
    if (!T.ROOT) return Promise.resolve((T.logos = { names: {}, extra: {} }));
    return fetch(T.ROOT + "logos/index.json").then(r => (r.ok ? r.json() : null)).catch(() => null)
      .then(index => (T.logos = index || { names: {}, extra: {} }));
  };
  const logo_slug = name => name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
  // The file in logos/ of a name: the key from FliperOS, or (without it) the
  // names of fliperos-syslogo names_of without the aliases.
  function logo_file(name) {
    const index = T.logos;
    if (!index) return undefined;
    let key = T.LOGO_KEYS[name];
    if (key === undefined) {
      const low = name.toLowerCase().split(/\s+/).filter(Boolean).join(" ");
      key = null;
      for (const n of [low, low.replace(/\s*\(.*$/, "")]) {
        if (index.extra[logo_slug(n)]) { key = "extra:" + logo_slug(n); break; }
        if (index.names[n]) { key = n; break; }
      }
    }
    if (key == null) return null;
    return key.startsWith("extra:") ? index.extra[key.slice(6)] || null : index.names[key] || null;
  }
  // The URL of a system's logo; null while logos/index.json loads.
  T.logo_url = function (name) {
    const sys = "/sys/logo?name=" + encodeURIComponent(name);
    if (!T.ROOT) return sys;
    const file = logo_file(name);
    if (file === undefined) return null;
    const own = file ? T.ROOT + "logos/" + file : null;
    return own && !PG.image.failed(own) ? own : sys;
  };
  T.remember_logos = function (cats) {
    for (const c of cats || []) {
      const name = c.logo || c.name;
      if (name && c.logo_key !== undefined) T.LOGO_KEYS[name] = c.logo_key;
    }
  };
  // Every system's logo asked at once (after load_logos): one asked only when
  // its system comes on screen arrives some frames later, and the ribbon and
  // the title show the name in letters until then. Resolves when all came (or
  // failed, through the theme's to FliperOS's), or after at most `wait` ms.
  T.preload_logos = function (cats, wait) {
    const names = [...new Set((cats || []).map(c => c.logo || c.name).filter(Boolean))];
    const one = name => new Promise(done => {
      const tick = () => {
        const url = T.logo_url(name);
        if (!url || PG.image(url) || (PG.image.failed(url) && T.logo_url(name) === url)) return done();
        setTimeout(tick, 15);
      };
      tick();
    });
    return Promise.race([Promise.all(names.map(one)), new Promise(done => setTimeout(done, wait || 1500))]);
  };

  const iconCache = new Map();
  // The icons that are pictures (icons/NAME.png of the theme, or /sys/icon) and their aliases.
  T.IMAGES = { mame2010: "groovymame", mame: "groovymame", hbmame: "groovymame", "wine-staging": "wine" };
  T.icon = function (name, scale) {
    if (!name) return null;
    const key = name + "@" + scale;
    if (iconCache.has(key)) return iconCache.get(key);
    let img = null;
    const rows = T.ICONS[name];
    if (rows) {
      const s = new Surface(16, 16);
      rows.forEach((row, y) => [...row].forEach((ch, x) => {
        if (ch !== ".") s.set_at([x, y], T.ICON_COLORS[ch]);
      }));
      img = transform.scale(s, [16 * scale, 16 * scale]);
    } else if (/^[A-Za-z0-9_-]+$/.test(name)) {
      const url = T.icon_url((T.IMAGES[name] || name) + ".png");
      const src = PG.image(url);
      if (!src) { if (!PG.image.failed(url) || T.icon_url((T.IMAGES[name] || name) + ".png") !== url) return null; }
      else {
        const size = 16 * scale, k = size / Math.max(src.w, src.h);
        img = transform.smoothscale(src, [Math.max(1, pyround(src.w * k)), Math.max(1, pyround(src.h * k))]);
      }
    }
    iconCache.set(key, img);
    return img;
  };
  T.small_icon = function (name) {
    const key = "small:" + name;
    if (iconCache.has(key)) return iconCache.get(key);
    const rows = T.SMALL[name];
    let s = null;
    if (rows) {
      s = new Surface(8, 8);
      rows.forEach((row, y) => [...row].forEach((ch, x) => {
        if (ch !== ".") s.set_at([x, y], T.ICON_COLORS[ch]);
      }));
    }
    iconCache.set(key, s);
    return s;
  };

  // ── widgets.py ──
  const W = {};
  W.RAINBOW = [T.RED, T.ORANGE, T.YELLOW, T.GREEN, T.CYAN, T.PURPLE];
  W.MARQUEE = [T.YELLOW, T.ORANGE, T.PINK, T.PINK, T.PURPLE, T.CYAN, T.CYAN, T.CYAN];
  W.MARQUEE_ERROR = [T.FG, T.ORANGE, T.RED, T.RED];
  W.LABEL = [T.FG, T.YELLOW, T.YELLOW, T.ORANGE];
  W.footer_y = () => T.HEIGHT - 20;

  // Text in Press Start 2P, with the OS of FliperOS in the other colour (BrandFont).
  W.render = function (s, color) {
    s = T.brand(String(s));
    const spans = T.brand_spans(s);
    if (!spans.length) return font.render(s, color);
    const img = font.render(s, color).copy();
    for (const [a, b] of spans) {
      img.fill([0, 0, 0, 0], [font.size(s.slice(0, a))[0], 0, font.size(s.slice(a, b))[0], img.h]);
      img.blit(font.render(s.slice(a, b), T.brand_os(color)), [font.size(s.slice(0, a))[0], 0]);
    }
    return img;
  };

  W.text = function (surf, s, color, x, y, right) {
    const img = W.render(s, color);
    if (right) x -= img.w;
    surf.blit(img, [x, y]);
    return img.w;
  };
  W.width = s => font.size(T.brand(String(s)))[0];
  W.centered = (surf, s, color, y) => W.text(surf, s, color, ((T.WIDTH - W.width(s)) / 2) | 0, y);

  W.wrap = function (s, w) {
    const lines = [];
    let line = "";
    for (let word of String(s).split(/\s+/).filter(Boolean)) {
      // (cut by characters, as Python's word[:cut]: an emoji is one, not two halves)
      let chars = [...word];
      while (chars.length > 1 && W.width(word) > w) {
        let cut = chars.length - 1;
        while (cut > 1 && W.width(chars.slice(0, cut).join("")) > w) cut--;
        if (line) { lines.push(line); line = ""; }
        lines.push(chars.slice(0, cut).join(""));
        chars = chars.slice(cut);
        word = chars.join("");
      }
      const trial = line ? line + " " + word : word;
      if (line && W.width(trial) > w) { lines.push(line); line = word; } else line = trial;
    }
    if (line || !lines.length) lines.push(line);
    return lines;
  };

  // Enlarged text, one colour per pixel row (colors: one colour or the list).
  const bigCache = new Map();
  W.big = function (s, scale, colors) {
    s = T.brand(String(s));
    const key = s + "|" + scale + "|" + JSON.stringify(colors);
    if (bigCache.has(key)) return bigCache.get(key);
    const base = font.render(s, [255, 255, 255]);
    const w = base.w, h = base.h;
    const list = Array.isArray(colors[0]) ? colors : [colors];
    const img = new Surface(w, h);
    for (let y = 0; y < h; y++) {
      const c = list[Math.min(list.length - 1, Math.floor(y * list.length / h))];
      const row = new Surface(w, 1);
      row.blit(base, [0, 0], [0, y, w, 1]);
      row.fill(c.concat([255]).slice(0, 4), null, PG.BLEND_RGBA_MULT);
      img.blit(row, [0, y]);
    }
    if (Array.isArray(colors[0])) {
      for (const [a, b] of T.brand_spans(s)) {
        const x0 = font.size(s.slice(0, a))[0], x1 = font.size(s.slice(0, b))[0];
        img.fill([0, 0, 0, 0], [x0, 0, x1 - x0, h]);
        img.blit(font.render(s.slice(a, b), T.BRAND_OS), [x0, 0]);
      }
    }
    const out = transform.scale(img, [w * scale, h * scale]);
    if (bigCache.size > 300) bigCache.delete(bigCache.keys().next().value);
    bigCache.set(key, out);
    return out;
  };

  W.block = function (surf, rect, color, shadow) {
    if (shadow === undefined) shadow = T.LINE;
    const [x, y, w, h] = rect;
    if (shadow) draw.rect(surf, shadow, [x + 2, y + 2, w, h]);
    draw.rect(surf, color, rect);
  };

  // The green check and the red X on the picked (pink) button get a dark
  // 1-pixel shadow, so the colour does not fight the background.
  W.SHADOWED = ["ok", "cancel"];
  // pygame.mask.from_surface(img).to_surface(setcolor=SPACE): every pixel
  // more than half opaque (alpha > 127) in SPACE, the rest clear.
  const shadows = new WeakMap();
  W.mask_shadow = function (img) {
    let s = shadows.get(img);
    if (s) return s;
    s = new Surface(img.w, img.h);
    const src = img.px(), dst = s.px();
    for (let i = 0; i < src.length; i += 4) {
      if (src[i + 3] > 127) { dst[i] = T.SPACE[0]; dst[i + 1] = T.SPACE[1]; dst[i + 2] = T.SPACE[2]; dst[i + 3] = 255; }
    }
    s.changed();
    shadows.set(img, s);
    return s;
  };

  W.button = function (surf, label, cx, y, selected, w, icon) {
    w = w || 80;
    const x = cx - ((w / 2) | 0);
    let color;
    if (selected) { W.block(surf, [x, y, w, 20], T.PINK, T.PURPLE); color = T.SPACE; }
    else { W.block(surf, [x, y, w, 20], T.BG_DEEP, null); draw.rect(surf, T.LINE, [x, y, w, 20], 1); color = T.FG; }
    const img = icon ? T.icon(icon, 1) : null;
    if (img) {
      const tx = cx - (((W.width(label) + 20) / 2) | 0);
      if (selected && W.SHADOWED.includes(icon)) surf.blit(W.mask_shadow(img), [tx + 1, y + 3]);
      surf.blit(img, [tx, y + 2]);
      W.text(surf, label, color, tx + 20, y + 6);
      return;
    }
    W.text(surf, label, color, cx - ((W.width(label) / 2) | 0), y + 6);
  };

  const dim = (c, k) => c.map((v, i) => pyround(T.BG_DEEP[i] + (v - T.BG_DEEP[i]) * k));
  W.GLOW = [[T.PURPLE, 0.10], [T.PURPLE, 0.22], [T.PINK, 0.22], [T.PINK, 0.32], [T.CYAN, 0.24], [T.CYAN, 0.12]]
    .map(([c, k]) => dim(c, k));
  W.glow = function (surf, rect, ctx) {
    const [x, y, w, h] = rect;
    const t = ctx && ctx.now !== undefined ? ctx.now : performance.now() / 1000;
    const n = W.GLOW.length;
    for (let cy = 0; cy < h; cy += 4) {
      for (let cx = 0; cx < w; cx += 4) {
        const v = Math.sin(cx * 0.16 + t * 1.9) + Math.sin(cy * 0.13 - t * 1.4) + Math.sin((cx + cy) * 0.08 + t * 1.1);
        surf.fill(W.GLOW[Math.min(n - 1, Math.trunc((v + 3) / 6 * n))], [x + cx, y + cy, Math.min(4, w - cx), Math.min(4, h - cy)]);
      }
    }
  };

  W.scrollbar = function (surf, x, y, h, top, shown, total, color) {
    draw.rect(surf, T.LINE, [x, y, 4, h]);
    const size = Math.max(6, Math.floor(h * shown / total));
    const pos = y + Math.floor((h - size) * top / Math.max(1, total - shown));
    draw.rect(surf, color || T.PINK, [x, pos, 4, size]);
  };

  W.frame = function (surf, ctx, title, keys, error) {
    surf.fill([0, 0, 0, 0]);
    title = String(title).toUpperCase();
    const scale = W.width(title) * 2 <= 240 ? 2 : 1;
    const logo = W.big(title, scale, error ? W.MARQUEE_ERROR : W.MARQUEE);
    const lx = ((T.WIDTH - logo.w) / 2) | 0;
    const ly = 10 + Math.floor((16 - logo.h) / 2);
    surf.blit(W.big(title, scale, [0x40, 0x20, 0x70]), [lx + scale, ly + scale]);
    surf.blit(logo, [lx, ly]);
    const bar = lx - T.SAFE_X - 8;
    if (bar >= 8) {
      W.RAINBOW.forEach((color, i) => {
        draw.rect(surf, color, [T.SAFE_X, 12 + i * 2, bar, 2]);
        draw.rect(surf, color, [T.WIDTH - T.SAFE_X - bar, 12 + i * 2, bar, 2]);
      });
    }
    keys = keys || [];
    if (!keys.length) return;
    let total = keys.reduce((s, [k, a]) => s + W.width(k) + 8 + W.width(a), 0) + 16 * (keys.length - 1);
    if (total > T.SAFE_W) {
      total = keys.reduce((s, [k, a]) => s + tiny.width(k) + 4 + tiny.width(a), 0) + 10 * (keys.length - 1);
      let x = ((T.WIDTH - total) / 2) | 0;
      for (const [key, action] of keys) {
        x += tiny.text(surf, key, T.CYAN, x, W.footer_y() + 2) + 4;
        x += tiny.text(surf, action, T.COMMENT, x, W.footer_y() + 2) + 10;
      }
      return;
    }
    let x = ((T.WIDTH - total) / 2) | 0;
    for (const [key, action] of keys) {
      x += W.text(surf, key, T.CYAN, x, W.footer_y()) + 8;
      x += W.text(surf, action, T.COMMENT, x, W.footer_y()) + 16;
    }
  };

  W.flow = function (lines, color) {
    const out = [];
    for (let line of lines) {
      let c = color || T.FG;
      if (Array.isArray(line)) { c = line[1]; line = line[0]; }
      for (const piece of String(line).split("\n")) {
        if (piece.trim()) W.wrap(piece, T.SAFE_W).forEach(p => out.push([p, c]));
        else out.push(["", c]);
      }
    }
    return out;
  };

  W.paragraph = function (surf, lines, y, color, bottom) {
    let parts = W.flow(lines, color);
    let pitch = 12;
    if (bottom != null && parts.length * pitch > bottom - y) {
      pitch = 10;
      parts = parts.slice(0, Math.max(1, Math.floor((bottom - y) / pitch)));
    }
    for (const [part, c] of parts) { W.centered(surf, part, c, y); y += pitch; }
    return y;
  };

  // ── tiny.py: the 3x5 letters ──
  const tiny = {};
  const TINY_UPPER = /(?<!\.)\bFLIPEROS\b(?![\\/@]|\.\w)/g;
  tiny.upper = s => String(s).toUpperCase().replace(TINY_UPPER, "FliperOS");
  tiny.width = s => Math.max(0, [...String(s)].length * 4 - 1);
  const tinyCache = new Map();
  tiny.render = function (s, color) {
    const key = s + "|" + color.join(",");
    let img = tinyCache.get(key);
    if (img) return img;
    const chars = [...s];
    img = new Surface(Math.max(1, tiny.width(s)), 5);
    const osChars = new Set();
    const re = /FliperOS/g;
    let m;
    while ((m = re.exec(s))) { osChars.add(m.index + 6); osChars.add(m.index + 7); }
    const osColor = color[0] === 0xBD && color[1] === 0x93 && color[2] === 0xF9 ? [0xFF, 0x79, 0xC6] : [0xBD, 0x93, 0xF9];
    if (chars.length) {
      const d = img.ctx.createImageData(img.w, 5);
      chars.forEach((ch, i) => {
        const bits = A.tiny[ch] || A.tiny["?"];
        const paint = osChars.has(i) ? osColor : color;
        for (let r = 0; r < 5; r++) for (let c = 0; c < 3; c++) {
          if (bits[r * 3 + c] === "1") {
            const k = (r * img.w + i * 4 + c) * 4;
            d.data[k] = paint[0]; d.data[k + 1] = paint[1]; d.data[k + 2] = paint[2]; d.data[k + 3] = 255;
          }
        }
      });
      img.ctx.putImageData(d, 0, 0);
    }
    if (tinyCache.size > 3000) tinyCache.delete(tinyCache.keys().next().value);
    tinyCache.set(key, img);
    return img;
  };
  tiny.text = function (surf, s, color, x, y, right) {
    s = tiny.upper(s);
    if (right) x -= tiny.width(s);
    surf.blit(tiny.render(s, color), [x, y]);
    return tiny.width(s);
  };
  tiny.centered = (surf, s, color, cx, y) => { s = tiny.upper(s); tiny.text(surf, s, color, cx - ((tiny.width(s) / 2) | 0), y); };
  tiny.fit = function (s, w) {
    s = tiny.upper(s);
    if (tiny.width(s) <= w) return s;
    const chars = [...s];      // (by characters, as Python's s[:-1])
    while (chars.length && tiny.width(chars.join("") + "..") > w) chars.pop();
    return chars.join("") + "..";
  };

  // ── background.py: the backgrounds (the stars; the others after) ──
  const BG = {};
  class Stars {
    constructor(rnd, fixed) {
      if (fixed) this.stars = A.stars7.map(([x, y, speed, c]) => [x, y, speed, T[c]]);
      else {
        this.stars = [];
        for (let i = 0; i < 80; i++) {
          this.stars.push([rnd.int(T.WIDTH), rnd.int(T.HEIGHT), rnd.pick([3, 3, 6, 12]),
            rnd.pick([T.COMMENT, T.COMMENT, T.PURPLE, T.FG])]);
        }
      }
      this.name = "stars";
    }
    draw(surf, t) {
      surf.fill(T.SPACE);
      const w = T.WIDTH;
      for (const [x, y, speed, color] of this.stars) {
        surf.set_at([(((Math.trunc(x - speed * t)) % w) + w) % w, y], color);
      }
    }
  }
  class Snow {
    constructor(rnd) {
      this.sky = gradient([0x08, 0x0A, 0x1C], [0x16, 0x1C, 0x3A]);
      this.flakes = [];
      for (let i = 0; i < 90; i++) {
        this.flakes.push([rnd.int(T.WIDTH), rnd.int(T.HEIGHT), rnd.uniform(10, 34), rnd.uniform(0, 6.28), rnd.pick([1, 1, 2])]);
      }
      this.name = "snow";
    }
    draw(surf, t) {
      surf.blit(this.sky, [0, 0]);
      const w = T.WIDTH, h = T.HEIGHT;
      for (const [x, y, speed, phase, size] of this.flakes) {
        const px = ((Math.trunc(x + 6 * Math.sin(t * 1.3 + phase)) % w) + w) % w;
        const py = ((Math.trunc(y + speed * t) % h) + h) % h;
        surf.fill(size === 2 ? T.FG : [0x9A, 0xA4, 0xC8], [px, py, size, size]);
      }
    }
  }
  // Water: the caustics (the iterative method of water shaders), the sun rays
  // and the gradient, in a WebGL shader at 160x120 scaled up smoothly (pygame
  // does the same sums with numpy); the bubbles on top, in pixels.
  const WATER_FS = `
    precision highp float;
    uniform float u_t; uniform float u_time;
    varying vec2 v_uv;
    const float TAU = 6.28318;
    void main() {
      vec2 g = max(v_uv * vec2(160.0, 120.0) - 0.5, 0.0);
      vec2 p = mod(g / 160.0 * TAU * 1.6, TAU) - 250.0;
      vec2 i = p;
      float c = 1.0, inten = 0.005;
      for (int n = 0; n < 4; n++) {
        float t2 = u_time * (1.0 - 3.5 / float(n + 1));
        i = vec2(p.x + cos(t2 - i.x) + sin(t2 + i.y), p.y + sin(t2 - i.y) + cos(t2 + i.x));
        c += 1.0 / length(vec2(p.x / (sin(i.x + t2) / inten), p.y / (cos(i.y + t2) / inten)));
      }
      c /= 4.0;
      c = 1.17 - pow(c, 1.4);
      float caustic = clamp(pow(abs(c), 8.0), 0.0, 1.0);
      float rays = 0.0;
      for (int k = 0; k < 4; k++) {
        float x0 = k == 0 ? 20.0 : k == 1 ? 75.0 : k == 2 ? 120.0 : 155.0;
        float center = x0 - 40.0 + g.y * 0.45 + 9.0 * sin(u_t * 0.35 + float(k) * 1.7);
        float d = (g.x - center) / 8.0;
        rays += exp(-d * d) * (0.30 + 0.12 * sin(u_t * 0.8 + float(k)));
      }
      rays *= pow(1.0 - g.y / 120.0, 1.6);
      float depth = g.y / 119.0;
      vec3 base = vec3(5.0 + 3.0 * depth, 30.0 - 16.0 * depth, 64.0 - 26.0 * depth);
      vec3 light = (1.0 - 0.6 * depth) * vec3(60.0, 150.0, 170.0);
      vec3 rgb = clamp(base + light * (caustic * 0.8 + rays * 0.35), 0.0, 255.0);
      gl_FragColor = vec4(floor(rgb) / 255.0, 1.0);
    }`;

  class Water {
    constructor(rnd) {
      this.offset = rnd.uniform(0, 50);
      this.bubbles = [];
      for (let i = 0; i < 20; i++) {
        this.bubbles.push([rnd.uniform(0, T.WIDTH), rnd.uniform(0, T.HEIGHT), rnd.uniform(14, 34), rnd.uniform(0, 6.28), rnd.pick([1, 1, 2, 2, 3])]);
      }
      this.cached = -1;
      this.name = "water";
      this.gl = null;
      try { this.setup(); } catch (e) { this.gl = null; }
      this.fallback = this.gl ? null : gradient([5, 30, 64], [8, 14, 38]);
    }
    setup() {
      const cv = document.createElement("canvas");
      cv.width = T.WIDTH; cv.height = T.HEIGHT;
      const gl = cv.getContext("webgl", { antialias: false, preserveDrawingBuffer: true });
      if (!gl) return;
      const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
      const prog = gl.createProgram();
      gl.attachShader(prog, sh(gl.VERTEX_SHADER, "attribute vec2 a; varying vec2 v_uv; void main() { v_uv = vec2(a.x * 0.5 + 0.5, 0.5 - a.y * 0.5); gl_Position = vec4(a, 0.0, 1.0); }"));
      gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, WATER_FS));
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error("link");
      gl.useProgram(prog);
      const buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
      const loc = gl.getAttribLocation(prog, "a");
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
      this.gl = gl; this.cv = cv;
      this.uT = gl.getUniformLocation(prog, "u_t");
      this.uTime = gl.getUniformLocation(prog, "u_time");
    }
    draw(surf, t) {
      if (this.gl) {
        const gl = this.gl, w = T.WIDTH, h = T.HEIGHT;
        if (this.cv.width !== w || this.cv.height !== h) {
          this.cv.width = w; this.cv.height = h;
          gl.viewport(0, 0, w, h);
          this.big = null;
        }
        if (this.cached < 0 || Math.abs(t - this.cached) >= 1 / 30 || !this.big) {
          // The picture read is the one asked for a step ago (the GPU has
          // finished it): reading the one just asked waits for the GPU.
          const first = !this.big;
          if (first) { this.big = new Surface(w, h, true); this.read = new Uint8Array(w * h * 4); }
          const ask = at => { gl.uniform1f(this.uT, at); gl.uniform1f(this.uTime, at * 0.45 + 23 + this.offset); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.flush(); };
          if (first) ask(t);
          gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, this.read);
          ask(t + 1 / 30);
          this.cached = t;
          // (WebGL's rows go from the bottom up)
          const d = this.big.px();
          for (let y = 0; y < h; y++) d.set(this.read.subarray((h - 1 - y) * w * 4, (h - y) * w * 4), y * w * 4);
          this.big.changed();
        }
        surf.blit(this.big, [0, 0]);
      } else surf.blit(this.fallback, [0, 0]);
      const H = T.HEIGHT;
      for (const [bx, by, speed, phase, size] of this.bubbles) {
        const yy = ((by - speed * t) % (H + 20) + (H + 20)) % (H + 20) - 10;
        const xx = bx + 4 * Math.sin(t * 1.7 + phase + yy * 0.05);
        draw.circle(surf, [110, 190, 220], [Math.trunc(xx), Math.trunc(yy)], size, 1);
        if (size > 1) surf.set_at([Math.trunc(xx) - 1, Math.trunc(yy) - 1], [200, 240, 255]);
      }
    }
  }

  // Fire rising from below (the classic algorithm), 80x44 at 30 steps per second.
  class Fire {
    constructor(rnd) {
      this.GW = 80; this.GH = 44; this.STEPS = 30;
      this.rnd = rnd;
      this.heat = new Int32Array((this.GH + 1) * this.GW);
      this.step = 0;
      // The heat's colours, four steps to each heat (the heat is stretched, then coloured).
      this.palette = new Uint8Array(256 * 3);
      for (let i = 0; i < 256; i++) {
        const f = Math.min(1, i / 4 / 63);
        this.palette[i * 3] = Math.trunc(Math.min(1, f * 1.6) * 205);
        this.palette[i * 3 + 1] = Math.trunc(Math.max(0, f - 0.35) * 195);
        this.palette[i * 3 + 2] = Math.trunc(f * 20);
      }
      this.field = new Float32Array(this.GW * this.GH);
      this.name = "fire";
    }
    advance() {
      const { GW, GH, heat, rnd } = this;
      for (let x = 0; x < GW; x++) heat[GH * GW + x] = rnd.next() < 0.6 ? 30 + rnd.int(34) : 0;
      for (let y = 0; y < GH; y++) {
        const row = (y + 1) * GW;
        for (let x = 0; x < GW; x++) {
          const total = heat[row + ((x - 1 + GW) % GW)] + heat[row + x] * 2 + heat[row + ((x + 1) % GW)];
          heat[y * GW + x] = Math.max(0, Math.floor(total * 10 / 43) - 1);
        }
      }
    }
    draw(surf, t) {
      const target = Math.min(Math.trunc(t * this.STEPS), this.step + 400);
      while (this.step < target) { this.advance(); this.step++; }
      if (this.step !== this.shown || !this.big || this.big.w !== T.WIDTH) {
        this.shown = this.step;
        const F = this.field;
        for (let i = 0; i < F.length; i++) F[i] = Math.min(63, this.heat[i]) * 4;
        if (!this.big || this.big.w !== T.WIDTH) this.big = new Surface(T.WIDTH, this.GH * 4, true);
        stretchPal(F, this.GW, this.GH, this.big.px(), T.WIDTH, this.GH * 4, this.palette);
        this.big.changed();
      }
      surf.fill([0, 0, 0], [0, 0, T.WIDTH, T.HEIGHT - this.GH * 4]);
      surf.blit(this.big, [0, T.HEIGHT - this.GH * 4]);
    }
  }

  // Smoke: clouds rising slowly, growing and fading.
  class Smoke {
    constructor(rnd) {
      this.sky = gradient([0x0C, 0x0A, 0x14], [0x1E, 0x18, 0x2A]);
      this.layer = new Surface(T.WIDTH, T.HEIGHT);
      this.puffs = [];
      for (let i = 0; i < 26; i++) this.puffs.push([rnd.int(T.WIDTH), rnd.int(T.HEIGHT + 80), rnd.uniform(8, 20), rnd.uniform(0, 6.28)]);
      this.name = "smoke";
    }
    draw(surf, t) {
      surf.blit(this.sky, [0, 0]);
      let L = this.layer;
      if (L.w !== T.WIDTH || L.h !== T.HEIGHT) L = this.layer = new Surface(T.WIDTH, T.HEIGHT);
      const H = T.HEIGHT;
      L.px().fill(0);
      L.changed();
      for (const [x, y, speed, phase] of this.puffs) {
        const rise = (y + speed * t) % (H + 80);
        const px = Math.trunc(x + 18 * Math.sin(t * 0.4 + phase));
        const radius = 10 + Math.trunc(rise / 9);
        const alpha = Math.max(0, 46 - Math.trunc(rise / 7));
        if (alpha) draw.circle(L, [0x8A, 0x80, 0xA8, alpha], [px, H + 30 - Math.trunc(rise)], radius);
      }
      const S = L.px(), D = surf.px();
      for (let i = 3; i < S.length; i += 4) {
        const a = S[i];
        if (!a) continue;
        for (let k = i - 3; k < i; k++) { const d = D[k], s = S[k]; D[k] = d + (((s - d) * a + s) >> 8); }
      }
      surf.changed();
    }
  }

  // A bilinear stretch of an opaque picture S (sw x sh) into D (dw x dh),
  // in 8-bit fixed point: the backgrounds' small pictures made screen-sized.
  function stretch(S, sw, sh, D, dw, dh) {
    const xs = new Int32Array(dw * 3);
    for (let x = 0; x < dw; x++) {
      const f = Math.min(sw - 1, Math.max(0, (x + 0.5) * sw / dw - 0.5)), x0 = Math.floor(f);
      xs[x * 3] = x0 * 4; xs[x * 3 + 1] = Math.min(sw - 1, x0 + 1) * 4; xs[x * 3 + 2] = Math.round((f - x0) * 256);
    }
    let o = 0;
    for (let y = 0; y < dh; y++) {
      const f = Math.min(sh - 1, Math.max(0, (y + 0.5) * sh / dh - 0.5)), y0 = Math.floor(f);
      const r0 = y0 * sw * 4, r1 = Math.min(sh - 1, y0 + 1) * sw * 4, wy = Math.round((f - y0) * 256), vy = 256 - wy;
      for (let x = 0; x < dw; x++, o += 4) {
        const a = xs[x * 3], b = xs[x * 3 + 1], wx = xs[x * 3 + 2], vx = 256 - wx;
        for (let k = 0; k < 3; k++) {
          const top = S[r0 + a + k] * vx + S[r0 + b + k] * wx, bot = S[r1 + a + k] * vx + S[r1 + b + k] * wx;
          D[o + k] = (top * vy + bot * wy) >> 16;
        }
        D[o + 3] = 255;
      }
    }
  }

  // A field of values F (sw x sh, 0..255) made screen-sized D (dw x dh) and
  // coloured by a palette P (RGB, 256): the value interpolated (the rows
  // first, once each), then one look-up a pixel; a third of stretch's sums.
  const fieldRows = { key: "", xs: null, rows: null };
  function stretchPal(F, sw, sh, D, dw, dh, P) {
    const key = `${sw} ${sh} ${dw}`, C = fieldRows;
    if (C.key !== key) {
      C.key = key;
      C.xs = new Float32Array(dw * 3);
      for (let x = 0; x < dw; x++) {
        const f = Math.min(sw - 1, Math.max(0, (x + 0.5) * sw / dw - 0.5)), x0 = Math.floor(f);
        C.xs[x * 3] = x0; C.xs[x * 3 + 1] = Math.min(sw - 1, x0 + 1); C.xs[x * 3 + 2] = f - x0;
      }
      C.rows = new Float32Array(sh * dw);
    }
    const xs = C.xs, R = C.rows;
    for (let sy = 0, o = 0; sy < sh; sy++) {
      const r = sy * sw;
      for (let x = 0; x < dw; x++, o++) {
        const a = F[r + xs[x * 3]], w = xs[x * 3 + 2];
        R[o] = a + (F[r + xs[x * 3 + 1]] - a) * w;
      }
    }
    for (let y = 0, o = 0; y < dh; y++) {
      const f = Math.min(sh - 1, Math.max(0, (y + 0.5) * sh / dh - 0.5)), y0 = Math.floor(f), wy = f - y0;
      const r0 = y0 * dw, r1 = Math.min(sh - 1, y0 + 1) * dw;
      for (let x = 0; x < dw; x++, o += 4) {
        const a = R[r0 + x], p = ((a + (R[r1 + x] - a) * wy) | 0) * 3;
        D[o] = P[p]; D[o + 1] = P[p + 1]; D[o + 2] = P[p + 2]; D[o + 3] = 255;
      }
    }
  }

  function gradient(top, bottom) {
    const s = new Surface(T.WIDTH, T.HEIGHT, true);
    for (let y = 0; y < T.HEIGHT; y++) {
      const k = y / (T.HEIGHT - 1);
      s.fill(top.map((a, i) => pyround(a + (bottom[i] - a) * k)), [0, y, T.WIDTH, 1]);
    }
    return s;
  }
  // A simple seeded random (a random background has stars in new places).
  function random(seed) {
    let s = (seed >>> 0) || 1;
    const next = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
    return { next, int: n => Math.floor(next() * n), pick: a => a[Math.floor(next() * a.length)],
      uniform: (a, b) => a + (b - a) * next() };
  }
  // Ten more, drawn straight on the screen's pixels (d: RGBA, W x H) and
  // cheap: tables made once, small fields stretched, no readback (as
  // background.py). Each is wrapped below as draw(surf, t).
  const PIX = (() => {
    const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
    const mix = (a, b, k) => a + (b - a) * k;
    const lerp3 = (a, b, k) => [mix(a[0], b[0], k), mix(a[1], b[1], k), mix(a[2], b[2], k)];
    // A palette of 256 (RGB) from colour stops [[pos 0..1, [r,g,b]], ...].
    function ramp(stops) {
      const out = new Uint8Array(256 * 3);
      for (let i = 0; i < 256; i++) {
        const p = i / 255;
        let j = 0;
        while (j < stops.length - 2 && p > stops[j + 1][0]) j++;
        const [p0, c0] = stops[j], [p1, c1] = stops[j + 1];
        const c = lerp3(c0, c1, clamp((p - p0) / (p1 - p0 || 1), 0, 1));
        out[i * 3] = c[0]; out[i * 3 + 1] = c[1]; out[i * 3 + 2] = c[2];
      }
      return out;
    }
    // A gradient: made once per size and colours, copied after (a frame's fill was 1/4 ms).
    const fills = new Map();
    function fill(d, W, H, top, bottom, y0 = 0, y1 = H) {
      const key = `${W} ${y0} ${y1} ${top} ${bottom}`;
      let band = fills.get(key);
      if (!band) {
        band = new Uint8ClampedArray(Math.max(0, y1 - y0) * W * 4);
        for (let y = y0; y < y1; y++) {
          const c = lerp3(top, bottom, (y - y0) / Math.max(1, y1 - y0 - 1));
          for (let x = 0, o = (y - y0) * W * 4; x < W; x++, o += 4) { band[o] = c[0]; band[o + 1] = c[1]; band[o + 2] = c[2]; band[o + 3] = 255; }
        }
        if (fills.size > 32) fills.clear();
        fills.set(key, band);
      }
      d.set(band, y0 * W * 4);
    }
    function add(d, W, H, x, y, r, g, b) {
      if (x < 0 || y < 0 || x >= W || y >= H) return;
      const o = (y * W + x) * 4;
      d[o] += r; d[o + 1] += g; d[o + 2] += b;
    }
    function put(d, W, H, x, y, r, g, b) {
      if (x < 0 || y < 0 || x >= W || y >= H) return;
      const o = (y * W + x) * 4;
      d[o] = r; d[o + 1] = g; d[o + 2] = b;
    }
    // A line (Bresenham), added at brightness k.
    function line(d, W, H, x0, y0, x1, y1, c, k = 1, plot = add) {
      x0 |= 0; y0 |= 0; x1 |= 0; y1 |= 0;
      const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1;
      let e = dx + dy, n = 0;
      const r = c[0] * k, g = c[1] * k, b = c[2] * k;
      for (;;) {
        plot(d, W, H, x0, y0, r, g, b);
        if ((x0 === x1 && y0 === y1) || ++n > 2000) break;
        const e2 = 2 * e;
        if (e2 >= dy) { e += dy; x0 += sx; }
        if (e2 <= dx) { e += dx; y0 += sy; }
      }
    }
    const wrap = (v, n) => ((v % n) + n) % n;

    // Curtains of an aurora waving over a starry sky (columns two by two).
    class Aurora {
      constructor(rnd) {
        this.stars = [];
        for (let i = 0; i < 60; i++) this.stars.push([rnd.int(T.WIDTH), rnd.int(Math.round(T.HEIGHT * 0.62)), rnd.uniform(0, 6.28)]);
        this.curtains = [
          { base: 40, amp: 20, len: 110, c0: [40, 255, 150], c1: [120, 60, 220], ph: 0.0, sp: 0.35 },
          { base: 88, amp: 26, len: 90, c0: [60, 220, 200], c1: [200, 70, 200], ph: 2.1, sp: 0.27 },
          { base: 140, amp: 18, len: 70, c0: [90, 255, 170], c1: [60, 60, 200], ph: 4.0, sp: 0.21 },
        ];
        // The colour down a curtain (its fall-off included), a table of 256 steps.
        for (const c of this.curtains) {
          const tab = c.tab = new Float32Array(256 * 3);
          for (let q = 0; q < 256; q++) {
            const k = q / 256, fall = (k < 0.08 ? k / 0.08 : 1) * (1 - k) * Math.sqrt(1 - k);
            for (let j = 0; j < 3; j++) tab[q * 3 + j] = mix(c.c0[j], c.c1[j], k) * fall;
          }
        }
      }
      draw(d, W, H, t) {
        fill(d, W, H, [4, 6, 18], [14, 10, 34]);
        for (const [x, y, p] of this.stars) {
          const k = 0.5 + 0.5 * Math.sin(t * 2 + p);
          put(d, W, H, x % W, y % H, 90 + 120 * k, 90 + 120 * k, 130 + 100 * k);
        }
        for (const c of this.curtains) {
          for (let x = 0; x < W; x += 2) {
            const u = x / W * 6.28;
            const top = c.base + c.amp * Math.sin(u * 1.3 + t * c.sp + c.ph) + 8 * Math.sin(u * 3.7 - t * c.sp * 1.7);
            const glow = 0.33 + 0.27 * Math.sin(u * 5 + t * 1.1 + c.ph) * Math.sin(u * 1.7 - t * 0.6);
            const len = c.len * (0.7 + 0.3 * Math.sin(u * 2.3 + t * 0.4));
            const tab = c.tab, step = 256 / len, two = x + 1 < W;
            for (let y = Math.max(0, Math.trunc(top)), y1 = Math.min(H, top + len); y < y1; y++) {
              const q = Math.max(0, ((y - top) * step) | 0) * 3, o = (y * W + x) * 4;
              const R = (tab[q] * glow) | 0, G = (tab[q + 1] * glow) | 0, B = (tab[q + 2] * glow) | 0;
              d[o] += R; d[o + 1] += G; d[o + 2] += B;
              if (two) { d[o + 4] += R; d[o + 5] += G; d[o + 6] += B; }
            }
          }
        }
      }
    }

    // A neon grid running to a striped sun.
    class Synthwave {
      draw(d, W, H, t) {
        const HZ = Math.round(H * 0.58);
        fill(d, W, H, [10, 4, 30], [70, 16, 70], 0, HZ);
        fill(d, W, H, [24, 6, 36], [8, 2, 16], HZ, H);
        const cx = W / 2, cy = HZ - 6, R = 52;
        for (let y = cy - R; y < HZ; y++) {
          const k = (y - (cy - R)) / (2 * R);
          if (k > 0.45 && wrap(y - t * 10, 12) < 2 + k * 8) continue;
          const half = Math.sqrt(Math.max(0, R * R - (y - cy) * (y - cy)));
          const col = lerp3([255, 220, 90], [255, 60, 140], k);
          for (let x = Math.ceil(cx - half); x < cx + half; x++) put(d, W, H, x, y, col[0], col[1], col[2]);
        }
        const speed = (t * 0.9) % 1;
        for (let i = 0; i < 18; i++) {
          const z = 1 / (i + 1 - speed), y = HZ + (H - HZ) * z * 0.9;
          if (y < H && y >= HZ) line(d, W, H, 0, y, W - 1, y, [255, 60, 200], clamp(z * 1.6, 0.15, 1));
        }
        for (let i = -14; i <= 14; i++) line(d, W, H, cx + i * 3, HZ, cx + i * 40, H - 1, [60, 200, 255], 0.55);
        for (let x = 0; x < W; x++) { add(d, W, H, x, HZ, 120, 40, 120); add(d, W, H, x, HZ - 1, 60, 20, 60); }
      }
    }

    // The demoscene's plasma, from tables, the palette turning.
    class Plasma {
      constructor() {
        this.pal = ramp([[0, [6, 3, 24]], [0.25, [32, 16, 88]], [0.45, [144, 32, 128]], [0.55, [204, 96, 112]],
          [0.7, [48, 24, 112]], [1, [6, 3, 24]]]);
      }
      predim(lut) { this.pal = this.pal.map(v => lut[v]); }
      draw(d, W, H, t) {
        if (!this.rad || this.rad.length !== W * H) {
          this.rad = new Float32Array(W * H);
          for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) this.rad[y * W + x] = Math.sin(Math.hypot(x - W / 2, y - H / 2) / 18) * 1.5 + 6;
          this.sx = new Float32Array(W); this.sy = new Float32Array(H);
        }
        const sx = this.sx, sy = this.sy, P = this.pal, R = this.rad;
        for (let x = 0; x < W; x++) sx[x] = Math.sin(x / 31 + t * 0.7) + Math.sin(x / 17 - t * 0.4);
        for (let y = 0; y < H; y++) sy[y] = Math.sin(y / 23 - t * 0.5) + Math.sin(y / 41 + t * 0.9);
        const shift = t * 40;
        for (let y = 0, i = 0, o = 0; y < H; y++) {
          const yy = sy[y];
          for (let x = 0; x < W; x++, i++, o += 4) {
            const v = (((sx[x] + yy + R[i]) * 42 + shift) & 255) * 3;
            d[o] = P[v]; d[o + 1] = P[v + 1]; d[o + 2] = P[v + 2]; d[o + 3] = 255;
          }
        }
      }
    }

    // Flying down a turning tunnel of neon rings (depth and angle from tables).
    class Tunnel {
      predim(lut, dim) { this.dim = dim; this.lut = null; }
      draw(d, W, H, t) {
        // Per pixel, once: depth, angle, the fog (squared) and the light at
        // the end; the darkening (dim) goes into the fog and the light.
        if (!this.lut || this.lw !== W || this.lh !== H) {
          const dim = this.dim || 1;
          this.lw = W; this.lh = H;
          this.lut = new Int32Array(W * H * 2);
          this.fog = new Float32Array(W * H);
          this.glow = new Float32Array(W * H * 3);
          for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
            const dx = x - W / 2, dy = y - H / 2, r = Math.hypot(dx, dy) + 0.5, i = y * W + x;
            this.lut[i * 2] = (5200 / r) | 0;
            this.lut[i * 2 + 1] = ((Math.atan2(dy, dx) / Math.PI + 1) * 128) | 0;
            const F = clamp((r - 4) / 90, 0, 1), gl = 1 - F;
            this.fog[i] = F * F * dim;
            if (gl > 0.25) {
              const q = (gl - 0.25) * 1.33, q2 = q * q * dim;
              this.glow[i * 3] = 120 * q2; this.glow[i * 3 + 1] = 60 * q2; this.glow[i * 3 + 2] = 220 * q2;
            }
          }
        }
        const depth = (t * 60) | 0, turn = (t * 18) | 0, L = this.lut, F = this.fog, G = this.glow;
        for (let i = 0, o = 0; i < W * H; i++, o += 4) {
          const u = (L[i * 2] + depth) & 255, v = (L[i * 2 + 1] + turn + (u >> 2)) & 255, f = F[i];
          let r, g, b;
          if ((u & 15) < 2) { r = 70; g = 230; b = 255; }
          else if ((v & 15) < 1) { r = 180; g = 60; b = 255; }
          else if (((u >> 4) + (v >> 4)) & 1) { r = 23.8; g = 13.6; b = 61.2; }
          else { r = 11.2; g = 6.4; b = 28.8; }
          d[o] = r * f + G[i * 3]; d[o + 1] = g * f + G[i * 3 + 1]; d[o + 2] = b * f + G[i * 3 + 2]; d[o + 3] = 255;
        }
      }
    }

    // Stars in 3D coming at the screen, with trails (its own last frame fading).
    class Warp {
      constructor(rnd) {
        this.rnd = rnd;
        this.stars = [];
        for (let i = 0; i < 260; i++) this.stars.push(this.spawn(rnd.uniform(0.05, 1)));
        this.last = null;
      }
      spawn(z) { return [this.rnd.uniform(-1, 1), this.rnd.uniform(-1, 1), z]; }
      draw(out, W, H, t) {
        if (!this.buf || this.buf.length !== out.length) this.buf = new Uint8ClampedArray(out.length);
        const d = this.buf, dt = this.last == null ? 0 : Math.min(0.1, Math.max(0, t - this.last));
        this.last = t;
        if (!this.fade) {     // (the trail fading: a table, not three sums a pixel)
          const f = new Uint8ClampedArray(512);
          for (let v = 0; v < 256; v++) { f[v] = v * 0.8 + 1; f[256 + v] = v * 0.8 + 4; }
          this.fade = f;
        }
        const fd = this.fade;
        for (let o = 0; o < d.length; o += 4) { d[o] = fd[d[o]]; d[o + 1] = fd[d[o + 1]]; d[o + 2] = fd[256 + d[o + 2]]; d[o + 3] = 255; }
        const speed = 0.35 + 0.15 * Math.sin(t * 0.5);
        for (const s of this.stars) {
          const px = W / 2 + s[0] / s[2] * W * 0.5, py = H / 2 + s[1] / s[2] * H * 0.5;
          s[2] -= dt * speed;
          if (s[2] <= 0.02) { Object.assign(s, this.spawn(1)); continue; }
          const nx = W / 2 + s[0] / s[2] * W * 0.5, ny = H / 2 + s[1] / s[2] * H * 0.5;
          if (nx < -10 || ny < -10 || nx > W + 10 || ny > H + 10) { Object.assign(s, this.spawn(1)); continue; }
          line(d, W, H, px, py, nx, ny, [190, 215, 255], clamp(1.4 - s[2], 0.25, 1));
        }
        out.set(d);
      }
    }

    // A lava lamp: blobs melting together (a field a quarter of the screen, stretched smooth).
    class Lava {
      constructor(rnd) {
        this.blobs = [];
        for (let i = 0; i < 7; i++) this.blobs.push([rnd.uniform(0.12, 0.88), rnd.uniform(0, 6.28), rnd.uniform(0.15, 0.35), rnd.uniform(4.5, 7.5)]);
        this.pal = ramp([[0, [12, 4, 20]], [0.45, [34, 8, 44]], [0.5, [150, 30, 80]], [0.66, [220, 80, 60]], [1, [255, 150, 80]]]);
      }
      predim(lut) { this.pal = this.pal.map(v => lut[v]); }
      draw(d, W, H, t) {
        const GW = Math.round(W / 4), GH = Math.round(H / 4);
        if (!this.small || this.small.length !== GW * GH) this.small = new Float32Array(GW * GH);
        const S = this.small, k = GW / 80, n = this.blobs.length;
        if (!this.b) this.b = new Float32Array(n * 3);
        const b = this.b;
        this.blobs.forEach(([x, p, s, r], j) => {
          b[j * 3] = x * GW + 8 * k * Math.sin(t * s * 2 + p); b[j * 3 + 1] = GH / 2 + GH * 0.57 * Math.sin(t * s + p); b[j * 3 + 2] = r * r * k * k;
        });
        for (let y = 0, o = 0; y < GH; y++) for (let x = 0; x < GW; x++, o++) {
          let f = 0;
          for (let j = 0; j < n * 3; j += 3) { const dx = x - b[j], dy = (y - b[j + 1]) * 1.1; f += b[j + 2] / (dx * dx + dy * dy + 1); }
          S[o] = Math.min(255, f * 107);
        }
        stretchPal(S, GW, GH, d, W, H, this.pal);
      }
    }

    // Traces of a board with pulses of light running on them.
    class Circuit {
      constructor(rnd) {
        this.paths = [];
        const cw = Math.floor(T.WIDTH / 8), ch = Math.floor(T.HEIGHT / 8);
        for (let n = 0; n < 34; n++) {
          let x = rnd.int(cw) * 8, y = rnd.int(ch) * 8, dir = rnd.int(4);
          const pts = [[x, y]];
          for (let s = 0; s < 6; s++) {
            const len = (2 + rnd.int(6)) * 8;
            x += [1, 0, -1, 0][dir] * len; y += [0, 1, 0, -1][dir] * len;
            pts.push([x, y]);
            dir = (dir + (rnd.next() < 0.5 ? 1 : 3)) % 4;
          }
          // Every pixel of the path, in order: the pulse just walks the list.
          const walk = [];
          for (let i = 1; i < pts.length; i++) {
            const [ax, ay] = pts[i - 1], [bx, by] = pts[i], len = Math.abs(bx - ax) + Math.abs(by - ay);
            for (let q = 0; q < len; q++) walk.push(ax + Math.sign(bx - ax) * q, ay + Math.sign(by - ay) * q);
          }
          this.paths.push({ pts, walk, speed: rnd.uniform(40, 110), ph: rnd.uniform(0, 400) });
        }
        this.tail = [];
        for (let k = 0; k < 40; k++) this.tail.push(Math.pow(1 - k / 40, 1.5));
      }
      draw(d, W, H, t) {
        if (!this.base || this.base.length !== d.length) {
          const B = this.base = new Uint8ClampedArray(d.length);
          fill(B, W, H, [4, 14, 14], [2, 8, 12]);
          for (const p of this.paths) {
            for (let i = 1; i < p.pts.length; i++) line(B, W, H, p.pts[i - 1][0], p.pts[i - 1][1], p.pts[i][0], p.pts[i][1], [20, 70, 60], 1, put);
            for (const [x, y] of [p.pts[0], p.pts[p.pts.length - 1]]) for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) put(B, W, H, x + a, y + b, 40, 120, 100);
          }
        }
        d.set(this.base);
        for (const p of this.paths) {
          const n = p.walk.length / 2, head = Math.floor((t * p.speed + p.ph) % (n + 120));
          for (let k = 0; k < 40; k++) {
            const i = head - k;
            if (i < 0 || i >= n) continue;
            const f = this.tail[k];
            add(d, W, H, p.walk[i * 2], p.walk[i * 2 + 1], 90 * f, 255 * f, 220 * f);
          }
        }
      }
    }

    // Points drifting, joined by lines when close.
    class Constellation {
      constructor(rnd) {
        this.pts = [];
        for (let i = 0; i < 46; i++) this.pts.push([rnd.uniform(0, T.WIDTH), rnd.uniform(0, T.HEIGHT), rnd.uniform(-8, 8), rnd.uniform(-6, 6), rnd.uniform(0, 6.28)]);
      }
      draw(d, W, H, t) {
        fill(d, W, H, [6, 8, 24], [16, 8, 30]);
        const P = this.pts.map(([x, y, vx, vy, ph]) => [wrap(x + vx * t, W), wrap(y + vy * t, H), ph]);
        for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) {
          const dx = P[i][0] - P[j][0], dy = P[i][1] - P[j][1];
          if (dx * dx + dy * dy < 62 * 62) line(d, W, H, P[i][0], P[i][1], P[j][0], P[j][1], [120, 140, 255], (1 - Math.hypot(dx, dy) / 62) * 0.45);
        }
        for (const [x, y, ph] of P) {
          const k = 0.6 + 0.4 * Math.sin(t * 2.5 + ph), xi = x | 0, yi = y | 0;
          put(d, W, H, xi, yi, 220 * k + 35, 230 * k + 25, 255);
          add(d, W, H, xi + 1, yi, 40, 40, 70); add(d, W, H, xi - 1, yi, 40, 40, 70);
          add(d, W, H, xi, yi + 1, 40, 40, 70); add(d, W, H, xi, yi - 1, 40, 40, 70);
        }
      }
    }

    // Flying low down a valley of wireframe mountains, as the vector games.
    class Terrain {
      height(x, z) {
        return 14 * Math.sin(x * 0.35 + z * 0.21) * Math.sin(z * 0.17 - x * 0.12) + 6 * Math.sin(x * 0.9 + z * 0.5) + 0.55 * x * x;
      }
      draw(d, W, H, t) {
        const HZ = Math.round(H * 0.43);
        fill(d, W, H, [2, 4, 14], [20, 6, 40], 0, HZ);
        fill(d, W, H, [4, 2, 12], [2, 2, 6], HZ, H);
        const ROWS = 20, COLS = 26, travel = t * 2.2, off = travel % 1, base = Math.floor(travel), proj = [];
        for (let r = 0; r < ROWS; r++) {
          const z = ROWS - r - off + 2.2, row = [];
          for (let c = 0; c < COLS; c++) {
            const gx = (c - (COLS - 1) / 2) * 1.2, h = this.height(gx, base + ROWS - r);
            row.push([W / 2 + gx / z * 210, HZ + (16 - h * 0.55) / z * 46]);
          }
          proj.push([row, clamp(1.25 - z / (ROWS + 2), 0.06, 1)]);
        }
        const col = [40, 255, 200];
        for (let r = 0; r < ROWS; r++) {
          const [row, k] = proj[r];
          for (let c = 0; c < COLS; c++) {
            const [x, y] = row[c];
            if (c + 1 < COLS) line(d, W, H, x, y, row[c + 1][0], row[c + 1][1], col, k);
            if (r + 1 < ROWS) line(d, W, H, x, y, proj[r + 1][0][c][0], proj[r + 1][0][c][1], col, k);
          }
        }
        for (let x = 0; x < W; x++) add(d, W, H, x, HZ, 70, 30, 120);
      }
    }

    // Soft lights out of focus, floating slowly up.
    class Bokeh {
      constructor(rnd) {
        const cols = [[255, 170, 80], [255, 90, 140], [120, 160, 255], [180, 110, 255], [255, 220, 140]];
        this.lights = [];
        for (let i = 0; i < 22; i++) {
          this.lights.push({ x: rnd.uniform(0, T.WIDTH), y: rnd.uniform(0, T.HEIGHT), r: Math.round(rnd.uniform(6, 22)),
            vx: rnd.uniform(-5, 5), vy: rnd.uniform(-9, -2), ph: rnd.uniform(0, 6.28), c: rnd.pick(cols) });
        }
        this.sprites = new Map();
      }
      sprite(r) {
        if (this.sprites.has(r)) return this.sprites.get(r);
        const s = 2 * r + 1, a = new Float32Array(s * s);
        for (let y = 0; y < s; y++) for (let x = 0; x < s; x++) {
          const q = Math.hypot(x - r, y - r) / r;
          a[y * s + x] = q > 1 ? 0 : (q > 0.82 ? (1 - q) / 0.18 : 0.55 + 0.45 * q * q) * 0.9;
        }
        const sp = { r, s, a };
        this.sprites.set(r, sp);
        return sp;
      }
      draw(d, W, H, t) {
        fill(d, W, H, [10, 6, 20], [24, 10, 28]);
        for (const L of this.lights) {
          const x = wrap(L.x + L.vx * t + 6 * Math.sin(t * 0.5 + L.ph), W + 60) - 30, y = wrap(L.y + L.vy * t, H + 60) - 30;
          const k = 0.35 + 0.25 * Math.sin(t * 0.8 + L.ph), sp = this.sprite(L.r), x0 = (x | 0) - sp.r, y0 = (y | 0) - sp.r;
          const cr = L.c[0] * k, cg = L.c[1] * k, cb = L.c[2] * k;
          for (let j = 0; j < sp.s; j++) {
            const yy = y0 + j;
            if (yy < 0 || yy >= H) continue;
            for (let i = 0; i < sp.s; i++) {
              const xx = x0 + i, a = sp.a[j * sp.s + i];
              if (!a || xx < 0 || xx >= W) continue;
              const o = (yy * W + xx) * 4;
              d[o] += cr * a; d[o + 1] += cg * a; d[o + 2] += cb * a;
            }
          }
        }
      }
    }

    const kinds = { aurora: Aurora, synthwave: Synthwave, plasma: Plasma, tunnel: Tunnel, warp: Warp, lava: Lava,
      circuit: Circuit, constellation: Constellation, terrain: Terrain, bokeh: Bokeh };
    // O texto claro por cima tem de ficar legivel: cada um escurecido no fim
    // (o mesmo DIM do background.py), por uma tabela de 256.
    const DIM = { aurora: 0.45, synthwave: 0.3, plasma: 0.3, tunnel: 0.28, warp: 0.45, lava: 0.35, circuit: 0.45, constellation: 0.55, terrain: 0.32, bokeh: 0.45 };
    const out = {};
    for (const [name, K] of Object.entries(kinds)) {
      const lut = new Uint8Array(256);
      for (let v = 0; v < 256; v++) lut[v] = Math.round(v * DIM[name]);
      out[name] = class {
        // (one that darkens its own colours, predim, skips the pass over every pixel)
        constructor(rnd) { this.k = new K(rnd); this.name = name; if (this.k.predim) this.k.predim(lut, DIM[name]); }
        draw(surf, t) {
          const d = surf.px();
          this.k.draw(d, surf.w, surf.h, t);
          if (!this.k.predim) for (let i = 0; i < d.length; i += 4) { d[i] = lut[d[i]]; d[i + 1] = lut[d[i + 1]]; d[i + 2] = lut[d[i + 2]]; }
          surf.changed();
        }
      };
    }
    return out;
  })();
  BG.KINDS = { stars: Stars, snow: Snow, water: Water, fire: Fire, smoke: Smoke, ...PIX };
  // The background asked for, or a random one (never exclude). "stars7": the one in the screenshots.
  BG.pick = function (name, exclude) {
    if (name === "stars7") return new Stars(null, true);
    const names = Object.keys(BG.KINDS).filter(n => n !== exclude);
    const chosen = BG.KINDS[name] ? name : names[Math.floor(Math.random() * names.length)];
    const bg = new BG.KINDS[chosen](random(Math.floor(Math.random() * 2 ** 30)));
    bg.name = chosen;
    return bg;
  };

  Object.assign(root, { T, W, tiny, BG });
})(this);
