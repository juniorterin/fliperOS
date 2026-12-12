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
  const BRAND_UPPER = /\bFLIPEROS\b(?![\\/@]|\.\w)/g;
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
  const TINY_UPPER = /\bFLIPEROS\b(?![\\/@]|\.\w)/g;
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
      vec2 g = vec2(floor(v_uv.x * 160.0), floor(v_uv.y * 120.0));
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
      cv.width = 160; cv.height = 120;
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
        if (this.cached < 0 || Math.abs(t - this.cached) >= 1 / 30) {
          const gl = this.gl;
          gl.uniform1f(this.uT, t);
          gl.uniform1f(this.uTime, t * 0.45 + 23 + this.offset);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
          this.cached = t;
        }
        surf.ctx.save();
        surf.ctx.imageSmoothingEnabled = true;
        surf.ctx.drawImage(this.cv, 0, 0, T.WIDTH, T.HEIGHT);
        surf.ctx.restore();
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
      this.small = new Surface(this.GW, this.GH, true);
      this.img = this.small.ctx.createImageData(this.GW, this.GH);
      this.palette = [];
      for (let i = 0; i < 64; i++) {
        const f = i / 63;
        this.palette.push([Math.trunc(Math.min(1, f * 1.6) * 205), Math.trunc(Math.max(0, f - 0.35) * 195), Math.trunc(f * 20)]);
      }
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
      const d = this.img.data;
      for (let i = 0; i < this.GW * this.GH; i++) {
        const c = this.palette[Math.min(63, this.heat[i])];
        d[i * 4] = c[0]; d[i * 4 + 1] = c[1]; d[i * 4 + 2] = c[2]; d[i * 4 + 3] = 255;
      }
      this.small.ctx.putImageData(this.img, 0, 0);
      surf.fill([0, 0, 0]);
      surf.ctx.save();
      surf.ctx.imageSmoothingEnabled = true;
      surf.ctx.drawImage(this.small.canvas, 0, T.HEIGHT - this.GH * 4, T.WIDTH, this.GH * 4);
      surf.ctx.restore();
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
      const L = this.layer, H = T.HEIGHT;
      L.ctx.clearRect(0, 0, L.w, L.h);
      for (const [x, y, speed, phase] of this.puffs) {
        const rise = (y + speed * t) % (H + 80);
        const px = Math.trunc(x + 18 * Math.sin(t * 0.4 + phase));
        const radius = 10 + Math.trunc(rise / 9);
        const alpha = Math.max(0, 46 - Math.trunc(rise / 7));
        draw.circle(L, [0x8A, 0x80, 0xA8, alpha], [px, H + 30 - Math.trunc(rise)], radius);
      }
      surf.blit(L, [0, 0]);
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
  BG.KINDS = { stars: Stars, snow: Snow, water: Water, fire: Fire, smoke: Smoke };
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
