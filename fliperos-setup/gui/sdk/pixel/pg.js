/*
 * pg.js: the part of pygame that the FliperOS frontend uses, in pixel
 * buffers of its own (a 2D canvas only shows them), so the default theme
 * draws the same as the pygame frontend (gui/feview.py), pixel for pixel:
 * lines, circles and polygons with the same algorithms as pygame 2's draw.c
 * (each one becomes horizontal spans), fill and draw that replace the pixel
 * (no blending, as pygame does), blit with pygame's blending sums, set_alpha,
 * set_clip, the BLEND_* flags, scale and smoothscale as transform.c does
 * them, and the 8-pixel Press Start 2P without antialiasing (assets.js).
 *
 * Colours are [r, g, b] or [r, g, b, a], as in pygame; rectangles are
 * [x, y, w, h]. The raster (PG.raster) does not use the browser: node tests
 * it against pygame (tools/themes/pg-check.py).
 */
(function (root) {
  "use strict";

  // ── The raster: the spans (x0, x1, y), inclusive ──
  const R = {};

  R.hline = function (out, x1, x2, y) {
    if (x1 > x2) { const t = x1; x1 = x2; x2 = t; }
    out(x1, x2, y);
  };

  R.vline = function (out, x, y1, y2) {
    if (y1 > y2) { const t = y1; y1 = y2; y2 = t; }
    for (let y = y1; y <= y2; y++) out(x, x, y);
  };

  // C's division (truncates towards zero).
  const cdiv = (a, b) => (a / b) | 0;

  // pygame 2's clip_line: the ends cut to the clip (out.clip, [x, y, w, h];
  // none: nothing cut), rounded half away from zero; null when the line
  // misses it.
  R.clipLine = function (out, x1, y1, x2, y2) {
    const c = out.clip;
    if (!c) return [x1, y1, x2, y2];
    const p1 = x1 - x2, p2 = -p1, p3 = y1 - y2, p4 = -p3;
    const q1 = x1 - c[0], q2 = c[2] + c[0] - x1, q3 = y1 - c[1], q4 = c[3] + c[1] - y1;
    let nmax = 0, pmin = 1;
    if ((p1 === 0 && q1 < 0) || (p2 === 0 && q2 < 0) || (p3 === 0 && q3 < 0) || (p4 === 0 && q4 < 0)) return null;
    const side = (p, r1, r2) => {
      if (p < 0) { if (r1 > nmax) nmax = r1; if (r2 < pmin) pmin = r2; }
      else { if (r2 > nmax) nmax = r2; if (r1 < pmin) pmin = r1; }
    };
    if (p1) side(p1, q1 / p1, q2 / p2);
    if (p3) side(p3, q3 / p3, q4 / p4);
    if (nmax > pmin) return null;
    const rnd = v => Math.trunc(v < 0 ? v - 0.5 : v + 0.5);
    return [x1 + rnd(p2 * nmax), y1 + rnd(p4 * nmax), x1 + rnd(p2 * pmin), y1 + rnd(p4 * pmin)];
  };

  // pygame 2's draw_line (width 1): Bresenham.
  R.line = function (out, x1, y1, x2, y2) {
    if (x1 === x2 && y1 === y2) { out(x1, x1, y1); return; }
    if (y1 === y2) { R.hline(out, x1, x2, y1); return; }
    if (x1 === x2) { R.vline(out, x1, y1, y2); return; }
    const dx = Math.abs(x2 - x1), sx = x1 < x2 ? 1 : -1;
    const dy = Math.abs(y2 - y1), sy = y1 < y2 ? 1 : -1;
    let err = cdiv(dx > dy ? dx : -dy, 2);
    while (x1 !== x2 || y1 !== y2) {
      out(x1, x1, y1);
      const e2 = err;
      if (e2 > -dx) { err -= dy; x1 += sx; }
      if (e2 < dy) { err += dx; y1 += sy; }
    }
    out(x2, x2, y2);
  };

  // pygame 2's draw_line_width, step for step: the ends cut to the clip
  // first (clip_line), the steps (err) from the uncut line; wider than 1,
  // the line thickens sideways (x) or downwards (y), and past the cut end it
  // goes on while a piece of it is still inside the clip.
  R.lineWidth = function (out, x1, y1, x2, y2, width) {
    if (width < 1) return;
    const endX = x2, endY = y2;
    const xinc = Math.abs(x1 - x2) <= Math.abs(y1 - y2);
    const dx = Math.abs(x2 - x1), sx = x1 < x2 ? 1 : -1;
    const dy = Math.abs(y2 - y1), sy = y1 < y2 ? 1 : -1;
    let err = cdiv(dx > dy ? dx : -dy, 2);
    const cut = R.clipLine(out, x1, y1, x2, y2);
    if (!cut) return;
    [x1, y1, x2, y2] = cut;
    if (width === 1) { R.line(out, x1, y1, x2, y2); return; }
    const c = out.clip;
    const inside = (x, y) => !c || (x >= c[0] && x < c[0] + c[2] && y >= c[1] && y < c[1] + c[3]);
    const sign = (v, d) => (v > 0 ? 1 : v < 0 ? -1 : d);
    let lt = (xinc ? x1 : y1) - cdiv(width - 1, 2), rb = (xinc ? x1 : y1) + cdiv(width, 2);
    const paint = () => {
      if (xinc) R.hline(out, lt, rb, y1);
      else for (let y = lt; y <= rb; y++) out(x1, x1, y);
    };
    while (sign(x1 - x2, sx) !== sx || sign(y1 - y2, sy) !== sy) {
      paint();
      const e2 = err;
      if (e2 > -dx) { err -= dy; x1 += sx; if (xinc) { lt += sx; rb += sx; } }
      if (e2 < dy) { err += dx; y1 += sy; if (!xinc) { lt += sy; rb += sy; } }
    }
    if (xinc) {
      while (y1 !== endY && (inside(lt, y1) || inside(rb, y1))) {
        paint();
        const e2 = err;
        if (e2 > -dx) { err -= dy; x1 += sx; lt += sx; rb += sx; }
        if (e2 < dy) { err += dx; y1 += sy; }
      }
    } else {
      while (x1 !== endX && (inside(x1, lt) || inside(x1, rb))) {
        paint();
        const e2 = err;
        if (e2 > -dx) { err -= dy; x1 += sx; }
        if (e2 < dy) { err += dx; y1 += sy; lt += sy; rb += sy; }
      }
    }
    paint();
  };

  R.lines = function (out, closed, points, width) {
    const n = points.length;
    if (n < 2) return;
    for (let i = 1; i < n; i++) R.lineWidth(out, points[i - 1][0], points[i - 1][1], points[i][0], points[i][1], width);
    if (closed && n > 2) R.lineWidth(out, points[n - 1][0], points[n - 1][1], points[0][0], points[0][1], width);
  };

  // pygame 2's draw_circle_filled.
  R.circleFilled = function (out, x0, y0, radius) {
    let f = 1 - radius, ddFx = 0, ddFy = -2 * radius, x = 0, y = radius;
    while (x < y) {
      if (f >= 0) { y--; ddFy += 2; f += ddFy; }
      x++; ddFx += 2; f += ddFx + 1;
      if (f >= 0) {
        R.hline(out, x0 - x, x0 + x - 1, y0 + y - 1);
        R.hline(out, x0 - x, x0 + x - 1, y0 - y);
      }
      R.hline(out, x0 - y, x0 + y - 1, y0 + x - 1);
      R.hline(out, x0 - y, x0 + y - 1, y0 - x);
    }
  };

  // pygame 2's draw_circle_bresenham_thin (width 1).
  R.circleThin = function (out, x0, y0, radius) {
    let f = 1 - radius, ddFx = 0, ddFy = -2 * radius, x = 0, y = radius;
    const p = (a, b) => out(a, a, b);
    while (x < y) {
      if (f >= 0) { y--; ddFy += 2; f += ddFy; }
      x++; ddFx += 2; f += ddFx + 1;
      p(x0 + x - 1, y0 + y - 1); p(x0 - x, y0 + y - 1); p(x0 + x - 1, y0 - y); p(x0 - x, y0 - y);
      p(x0 + y - 1, y0 + x - 1); p(x0 + y - 1, y0 - x); p(x0 - y, y0 + x - 1); p(x0 - y, y0 - x);
    }
  };

  // pygame 2's draw_circle_bresenham (width > 1), step for step: the
  // outer circle in doubles, an inner circle of radius - width + 1, full
  // spans until the inner one starts, then the two side pieces.
  R.circleThick = function (out, x0, y0, radius, thickness) {
    let x = 0, y = radius;
    const r2 = radius * radius, dr2 = 2 * r2;
    let d1 = r2 * (1.25 - radius), dx = 0, dy = dr2 * y;
    let line = 1;
    const ri = radius - thickness + 1, ri2 = ri * ri, dri2 = 2 * ri2;
    let xi = 0, yi = ri, d1i = ri2 * (1.25 - ri), d2i = 0, dxi = 0, dyi = dri2 * yi;
    const spans = () => {
      if (line) {
        R.hline(out, x0 - x, x0 + x - 1, y0 - y);
        R.hline(out, x0 - x, x0 + x - 1, y0 + y - 1);
      } else {
        R.hline(out, x0 - x, x0 - xi, y0 - y);
        R.hline(out, x0 - x, x0 - xi, y0 + y - 1);
        R.hline(out, x0 + xi - 1, x0 + x - 1, y0 - y);
        R.hline(out, x0 + xi - 1, x0 + x - 1, y0 + y - 1);
      }
    };
    const innerStep1 = () => {
      while (d1i < 0) { xi++; dxi += dri2; d1i += dxi + ri2; }
      xi++; yi--; dxi += dri2; dyi -= dri2; d1i += dxi - dyi + ri2;
    };
    while (dx < dy) {
      while (d1 < 0) { x++; dx += dr2; d1 += dx + r2; }
      spans();
      x++; y--; dx += dr2; dy -= dr2; d1 += dx - dy + r2;
      if (line && y < ri) line = 0;
      if (!line) innerStep1();
    }
    d1 = r2 * ((x + 0.5) * (x + 0.5) + (y - 1) * (y - 1) - r2);
    while (y >= 0) {
      spans();
      if (d1 > 0) { y--; dy -= dr2; d1 += r2 - dy; }
      else { y--; x++; dx += dr2; dy -= dr2; d1 += dx - dy + r2; }
      if (line && y < ri) line = 0;
      if (!line) {
        if (dxi < dyi) innerStep1();
        else {
          if (!d2i) d2i = ri2 * ((xi + 0.5) * (xi + 0.5) + (yi - 1) * (yi - 1) - ri2);
          if (d2i > 0) { yi--; dyi -= dri2; d2i += ri2 - dyi; }
          else { yi--; xi++; dxi += dri2; dyi -= dri2; d2i += dxi - dyi + ri2; }
        }
      }
    }
  };

  R.circle = function (out, x0, y0, radius, width) {
    radius = Math.trunc(radius);
    if (radius < 1 || width < 0) return;
    if (width > radius) width = radius;
    if (!width || width === radius) R.circleFilled(out, x0, y0, radius);
    else if (width === 1) R.circleThin(out, x0, y0, radius);
    else R.circleThick(out, x0, y0, radius, width);
  };

  // pygame 2.5's draw_fillpoly (the python3-pygame of Ubuntu 24.04, the one
  // FliperOS ships): the points cut to integers, spans per row between the
  // intersections in pairs, each one x1 plus C's integer division (cut
  // towards zero, so towards x1: pygame 2.6 cuts the whole sum, in doubles),
  // and the horizontal edges at the end.
  R.polygonFilled = function (out, points) {
    const n = points.length;
    const px = points.map(p => Math.trunc(p[0])), py = points.map(p => Math.trunc(p[1]));
    let miny = Math.min(...py), maxy = Math.max(...py);
    if (miny === maxy) {
      R.hline(out, Math.min(...px), Math.max(...px), miny);
      return;
    }
    const xs = [];
    for (let y = miny; y <= maxy; y++) {
      xs.length = 0;
      for (let i = 0; i < n; i++) {
        const ip = i ? i - 1 : n - 1;
        let x1, x2, y1 = py[ip], y2 = py[i];
        if (y1 < y2) { x1 = px[ip]; x2 = px[i]; }
        else if (y1 > y2) { y2 = py[ip]; y1 = py[i]; x2 = px[ip]; x1 = px[i]; }
        else continue;
        if ((y >= y1 && y < y2) || (y === maxy && y2 === maxy)) xs.push(x1 + Math.trunc((y - y1) * (x2 - x1) / (y2 - y1)));
      }
      xs.sort((a, b) => a - b);
      for (let i = 0; i + 1 < xs.length; i += 2) R.hline(out, xs[i], xs[i + 1], y);
    }
    for (let i = 0; i < n; i++) {
      const ip = i ? i - 1 : n - 1;
      const y = py[i];
      if (miny < y && py[ip] === y && y < maxy) R.hline(out, px[i], px[ip], y);
    }
  };

  R.polygon = function (out, points, width) {
    if (width) R.lines(out, true, points.map(p => [Math.trunc(p[0]), Math.trunc(p[1])]), width);
    else R.polygonFilled(out, points);
  };

  // The rectangle: filled, or a border width pixels wide on the inside (pygame 2).
  R.rect = function (out, x, y, w, h, width) {
    if (w <= 0 || h <= 0) return;
    if (!width || width * 2 >= w || width * 2 >= h) {
      for (let yy = y; yy < y + h; yy++) out(x, x + w - 1, yy);
      return;
    }
    for (let i = 0; i < width; i++) {
      out(x, x + w - 1, y + i);
      out(x, x + w - 1, y + h - 1 - i);
    }
    for (let yy = y + width; yy < y + h - width; yy++) {
      out(x, x + width - 1, yy);
      out(x + w - width, x + w - 1, yy);
    }
  };

  // The ellipse: filled (pygame 2's draw_ellipse_filled, the midpoint one) or
  // a ring width pixels wide (draw_ellipse_thickness, the same steps).
  R.ellipse = function (out, x, y, w, h, width) {
    if (w <= 0 || h <= 0) return;
    if (!width || width >= Math.min(((w / 2) | 0) + w % 2, ((h / 2) | 0) + h % 2)) { ellipseFilled(out, x, y, w, h); return; }
    ellipseThickness(out, x, y, w, h, width - 1);
  };

  // pygame 2.6's draw_ellipse_thickness (src_c/draw.c), line by line.
  function ellipseThickness(out, x0, y0, width, height, thickness) {
    const span = (a, b, yy) => (b < a ? out(b, a, yy) : out(a, b, yy));
    x0 += (width / 2) | 0; y0 += (height / 2) | 0;
    const xo = (width + 1) % 2, yo = (height + 1) % 2;
    width = (width / 2) | 0; height = (height / 2) | 0;
    const ht = height - thickness, wt = width - thickness;
    let line = 1, x = 0, y = height, xi = 0, yi = ht;
    let d1 = height * height - width * width * height + 0.25 * width * width;
    let d1i = ht * ht - wt * wt * ht + 0.25 * wt * wt, d2, d2i = 0;
    let dx = 2 * height * height * x, dy = 2 * width * width * y;
    let dxi = 2 * ht * ht * xi, dyi = 2 * wt * wt * yi;
    const rows = () => {
      if (line) {
        span(x0 - x, x0 + x - xo, y0 - y);
        span(x0 - x, x0 + x - xo, y0 + y - yo);
      } else {
        span(x0 - x, x0 - xi, y0 - y);
        span(x0 - x, x0 - xi, y0 + y - yo);
        span(x0 + x - xo, x0 + xi - xo, y0 - y);
        span(x0 + x - xo, x0 + xi - xo, y0 + y - yo);
      }
    };
    const innerStep = () => {
      while (d1i < 0) { xi++; dxi += 2 * ht * ht; d1i += dxi + ht * ht; }
      xi++; yi--; dxi += 2 * ht * ht; dyi -= 2 * wt * wt; d1i += dxi - dyi + ht * ht;
    };
    while (dx < dy) {
      rows();
      if (d1 < 0) { x++; dx += 2 * height * height; d1 += dx + height * height; }
      else {
        x++; y--; dx += 2 * height * height; dy -= 2 * width * width; d1 += dx - dy + height * height;
        if (line && y < ht) line = 0;
        if (!line && dxi < dyi) innerStep();
      }
    }
    d2 = height * height * ((x + 0.5) * (x + 0.5)) + width * width * ((y - 1) * (y - 1)) - width * width * height * height;
    while (y >= 0) {
      rows();
      if (d2 > 0) { y--; dy -= 2 * width * width; d2 += width * width - dy; }
      else { y--; x++; dx += 2 * height * height; dy -= 2 * width * width; d2 += dx - dy + width * width; }
      if (line && y < ht) line = 0;
      if (!line) {
        if (dxi < dyi) innerStep();
        else if (yi >= 0) {
          if (d2i === 0) d2i = ht * ht * ((xi + 0.5) * (xi + 0.5)) + wt * wt * ((yi - 1) * (yi - 1)) - wt * wt * ht * ht;
          if (d2i > 0) { yi--; dyi -= 2 * wt * wt; d2i += wt * wt - dyi; }
          else { yi--; xi++; dxi += 2 * ht * ht; dyi -= 2 * wt * wt; d2i += dxi - dyi + wt * wt; }
        }
      }
    }
  }

  function ellipseFilled(out, x0, y0, width, height) {
    if (width <= 0 || height <= 0) return;
    if (width === 1) { R.vline(out, x0, y0, y0 + height - 1); return; }
    if (height === 1) { R.hline(out, x0, x0 + width - 1, y0); return; }
    x0 += (width / 2) | 0; y0 += (height / 2) | 0;
    const xo = (width + 1) % 2, yo = (height + 1) % 2;
    const a = (width / 2) | 0, b = (height / 2) | 0;
    let x = 0, y = b;
    let d1 = b * b - a * a * b + 0.25 * a * a;
    let dx = 2 * b * b * x, dy = 2 * a * a * y;
    while (dx < dy) {
      R.hline(out, x0 - x, x0 + x - xo, y0 - y);
      R.hline(out, x0 - x, x0 + x - xo, y0 + y - yo);
      if (d1 < 0) { x++; dx += 2 * b * b; d1 += dx + b * b; }
      else { x++; y--; dx += 2 * b * b; dy -= 2 * a * a; d1 += dx - dy + b * b; }
    }
    let d2 = b * b * ((x + 0.5) * (x + 0.5)) + a * a * ((y - 1) * (y - 1)) - a * a * b * b;
    while (y >= 0) {
      R.hline(out, x0 - x, x0 + x - xo, y0 - y);
      R.hline(out, x0 - x, x0 + x - xo, y0 + y - yo);
      if (d2 > 0) { y--; dy -= 2 * a * a; d2 += a * a - dy; }
      else { y--; x++; dx += 2 * b * b; dy -= 2 * a * a; d2 += dx - dy + a * a; }
    }
  }

  // ── The surfaces ──
  const isNode = typeof document === "undefined";

  function css(c) {
    if (typeof c === "string") return c;
    const a = c.length > 3 ? c[3] / 255 : 1;
    return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")";
  }
  const alphaOf = c => (typeof c === "string" || c.length < 4 ? 255 : c[3]);

  // ── The surfaces: the pixels in a buffer of their own, as pygame keeps them ──
  // data: RGBA bytes, not premultiplied (the colour of a clear pixel stays).
  // Every pygame operation works on it with pygame's own sums: fill and draw
  // replace the pixel, blit blends as pygame 2 (and SDL 2) do, measured over
  // every value (tools/themes/blend-check.py). The 2D canvas premultiplies
  // alpha and rounds its own way: a picture with layers came out 1 to 3 off.
  // The canvas is a mirror, made when asked: to show the surface, as a
  // drawImage source, or for what only the canvas draws (a gradient, a font):
  // asking for ctx syncs it, and the next pygame operation reads it back.
  const pending = new Set();
  let flushQueued = false;
  // A surface on a canvas of the page shows itself once the code that drew finishes.
  function queueFlush(s) {
    pending.add(s);
    if (flushQueued) return;
    flushQueued = true;
    queueMicrotask(() => {
      flushQueued = false;
      const all = [...pending];
      pending.clear();
      for (const p of all) p.flush();
    });
  }

  class Surface {
    constructor(w, h, opaque) {
      w = Math.max(1, Math.trunc(w) || 1); h = Math.max(1, Math.trunc(h) || 1);
      this._w = w; this._h = h;
      this.opaque = !!opaque;
      this.data = new Uint8ClampedArray(w * h * 4);
      if (this.opaque) for (let i = 3; i < this.data.length; i += 4) this.data[i] = 255;
      this.alpha = 255;
      this.clip = null;           // [x0, y0, x1, y1): set_clip
      this._cv = null;
      this._ctx = null;
      this._synced = false;       // the canvas shows data
      this._pull = false;         // the canvas has drawing that data does not
      this._bound = false;        // a canvas of the page (shown by itself)
    }
    get w() { return this._w; }
    get h() { return this._h; }
    get_width() { return this._w; }
    get_height() { return this._h; }
    get_size() { return [this._w, this._h]; }
    set_alpha(a) { this.alpha = a == null ? 255 : a; return this; }

    // pygame's clip: the part that drawing may touch (null: all of it).
    set_clip(rect) {
      if (!rect) { this.clip = null; return; }
      const [x, y, w, h] = rectOf(rect);
      this.clip = [Math.max(0, x), Math.max(0, y), Math.min(this._w, x + w), Math.min(this._h, y + h)];
    }
    get_clip() {
      const c = this.clip;
      return c ? [c[0], c[1], Math.max(0, c[2] - c[0]), Math.max(0, c[3] - c[1])] : [0, 0, this._w, this._h];
    }
    bounds() { return this.clip || [0, 0, this._w, this._h]; }
    // set_clip(Rect(rect).clip(old)), giving back old for pop_clip (feview's pattern).
    push_clip(rect) {
      const old = this.clip, [x, y, w, h] = rectOf(rect), [cx0, cy0, cx1, cy1] = this.bounds();
      const x0 = Math.max(x, cx0), y0 = Math.max(y, cy0);
      this.clip = [x0, y0, Math.max(x0, Math.min(x + w, cx1)), Math.max(y0, Math.min(y + h, cy1))];
      return old;
    }
    pop_clip(old) { this.clip = old || null; }

    // The bytes (read back from the canvas when something drew there).
    px() {
      if (this._bound && this._cv && (this._cv.width !== this._w || this._cv.height !== this._h)) {
        this.resize(this._cv.width, this._cv.height);
      }
      if (this._pull) {
        this._pull = false;
        const d = this._ctx.getImageData(0, 0, this._w, this._h).data;
        if (this.opaque) for (let i = 3; i < d.length; i += 4) d[i] = 255;
        this.data = d;
        this._synced = true;
      }
      return this.data;
    }
    pixels() { return this.px(); }
    changed() {
      this._synced = false;
      if (this._bound) queueFlush(this);
    }
    // A new size (the page's canvas turned upright): cleared.
    resize(w, h) {
      this._w = Math.max(1, w); this._h = Math.max(1, h);
      this.data = new Uint8ClampedArray(this._w * this._h * 4);
      if (this.opaque) for (let i = 3; i < this.data.length; i += 4) this.data[i] = 255;
      this.clip = null;
      this._pull = false;
      this._synced = false;
    }
    // The same pixels as src (same size).
    copy_from(src) {
      const s = src.px();
      this.px();
      if (s.length === this.data.length) this.data.set(s);
      this.changed();
      return this;
    }

    // The canvas with these pixels: to show it, or as a source for drawImage.
    get canvas() { this.flush(); return this._cv; }
    set canvas(c) {
      this._cv = c;
      this._ctx = c.getContext("2d");
      this._ctx.imageSmoothingEnabled = false;
      this._bound = true;
      this._synced = false;
      queueFlush(this);
    }
    // The 2D context, for drawing only the canvas does; what it draws comes back to data.
    get ctx() { this.flush(); this._pull = true; return this._ctx; }
    set ctx(c) { this._ctx = c; c.imageSmoothingEnabled = false; }
    flush() {
      this.px();
      if (!this._cv) {
        this._cv = document.createElement("canvas");
        this._cv.width = this._w; this._cv.height = this._h;
        this._ctx = this._cv.getContext("2d");
        this._ctx.imageSmoothingEnabled = false;
        this._synced = false;
      }
      if (!this._synced) {
        this._ctx.putImageData(new ImageData(this.data, this._w, this._h), 0, 0);
        this._synced = true;
      }
    }

    // The brush that replaces the pixel (pygame's draw and fill: no blending;
    // on a surface without alpha the colour's alpha is left out).
    painter(color) {
      const d = this.px(), W = this._w;
      const [cx0, cy0, cx1, cy1] = this.bounds();
      const r = color[0], g = color[1], b = color[2], a = this.opaque ? 255 : alphaOf(color);
      this.changed();
      const t = this.track ? this : null;
      const out = (x0, x1, y) => {
        if (y < cy0 || y >= cy1) return;
        if (x0 < cx0) x0 = cx0;
        if (x1 >= cx1) x1 = cx1 - 1;
        if (x1 < x0) return;
        if (t) t.mark(x0, y, x1 - x0 + 1, 1);
        for (let i = (y * W + x0) * 4, e = (y * W + x1) * 4; i <= e; i += 4) {
          d[i] = r; d[i + 1] = g; d[i + 2] = b; d[i + 3] = a;
        }
      };
      // The clip as [x, y, w, h] (pygame's clip_rect): lines are cut to it
      // before they are drawn (R.clipLine), which moves their steps.
      out.clip = [cx0, cy0, cx1 - cx0, cy1 - cy0];
      return out;
    }

    // The rectangle of what was drawn (with track on: the layers of the
    // entrance animations; get_bounding_rect would read the whole picture every frame).
    mark(x, y, w, h) {
      const t = this.track;
      if (!t || w <= 0 || h <= 0) return;
      const x0 = Math.max(0, x), y0 = Math.max(0, y), x1 = Math.min(this._w, x + w), y1 = Math.min(this._h, y + h);
      if (x1 <= x0 || y1 <= y0) return;
      if (x0 < t[0]) t[0] = x0; if (y0 < t[1]) t[1] = y0; if (x1 > t[2]) t[2] = x1; if (y1 > t[3]) t[3] = y1;
    }
    tracked() {
      const t = this.track;
      return t && t[2] > t[0] ? [t[0], t[1], t[2] - t[0], t[3] - t[1]] : [0, 0, 0, 0];
    }

    // The part of [x, y, w, h] inside the clip, or null.
    clipped(x, y, w, h) {
      const [cx0, cy0, cx1, cy1] = this.bounds();
      const x0 = Math.max(x, cx0), y0 = Math.max(y, cy0), x1 = Math.min(x + w, cx1), y1 = Math.min(y + h, cy1);
      return x1 > x0 && y1 > y0 ? [x0, y0, x1 - x0, y1 - y0] : null;
    }

    fill(color, rect, flags) {
      let [rx, ry, rw, rh] = rect ? rectOf(rect) : [0, 0, this._w, this._h];
      // pygame 2's fill: a rect that starts left of or above the surface goes
      // to 0 with its whole size (not cut), when any of it was inside.
      if (rx < 0) { if (rx + rw <= 0) return this; rx = 0; }
      if (ry < 0) { if (ry + rh <= 0) return this; ry = 0; }
      const box = this.clipped(rx, ry, rw, rh);
      if (!box) return this;
      if (flags) { blendFill(this, color, box, flags); return this; }
      const [x, y, w, h] = box;
      if (this.track && alphaOf(color) > 0) this.mark(x, y, w, h);
      const out = this.painter(color);
      const t = this.track;
      this.track = null;
      for (let yy = y; yy < y + h; yy++) out(x, x + w - 1, yy);
      this.track = t;
      return this;
    }

    set_at(p, color) { this.painter(color)(Math.trunc(p[0]), Math.trunc(p[0]), Math.trunc(p[1])); }

    get_at(p) {
      const x = Math.trunc(p[0]), y = Math.trunc(p[1]);
      if (x < 0 || y < 0 || x >= this._w || y >= this._h) return [0, 0, 0, 0];
      const d = this.px(), i = (y * this._w + x) * 4;
      return [d[i], d[i + 1], d[i + 2], d[i + 3]];
    }

    // pygame's blit: the area cut to the source, the destination to the clip,
    // and the blending of pygame 2 + SDL 2 (measured over every value):
    //  - a source without alpha: copied; with set_alpha a < 255,
    //    d + ((s - d) * a >> 8); the destination's alpha becomes 255;
    //  - a source with alpha (and set_alpha sa: a = sA * sa // 255): pygame's
    //    ALPHA_BLEND, d + (((s - d) * a + s) >> 8); on a destination with
    //    alpha, dA = a + dA - a * dA // 255, and over dA = 0 the source as is.
    blit(src, pos, area, flags) {
      if (!src) return;
      let [sx, sy, sw, sh] = area ? rectOf(area) : [0, 0, src._w, src._h];
      let dx = Math.trunc(pos[0]), dy = Math.trunc(pos[1]);
      if (sx < 0) { dx -= sx; sw += sx; sx = 0; }
      if (sy < 0) { dy -= sy; sh += sy; sy = 0; }
      sw = Math.min(sw, src._w - sx); sh = Math.min(sh, src._h - sy);
      const [cx0, cy0, cx1, cy1] = this.bounds();
      if (dx < cx0) { sx += cx0 - dx; sw -= cx0 - dx; dx = cx0; }
      if (dy < cy0) { sy += cy0 - dy; sh -= cy0 - dy; dy = cy0; }
      sw = Math.min(sw, cx1 - dx); sh = Math.min(sh, cy1 - dy);
      if (sw <= 0 || sh <= 0) return;
      if (this.track) this.mark(dx, dy, sw, sh);
      const S = src.px(), D = this.px(), SW = src._w, DW = this._w;
      this.changed();
      const sa = src.alpha == null ? 255 : src.alpha;
      if (flags === BLEND_RGB_ADD || flags === BLEND_RGBA_ADD || flags === BLEND_RGBA_MULT || flags === BLEND_RGB_MULT) {
        const n = flags === BLEND_RGBA_ADD || flags === BLEND_RGBA_MULT ? 4 : 3;
        const mult = flags === BLEND_RGBA_MULT || flags === BLEND_RGB_MULT;
        for (let row = 0; row < sh; row++) {
          let si = ((sy + row) * SW + sx) * 4, di = ((dy + row) * DW + dx) * 4;
          for (let col = 0; col < sw; col++, si += 4, di += 4) {
            for (let k = 0; k < n; k++) D[di + k] = mult ? (D[di + k] * S[si + k] + 255) >> 8 : D[di + k] + S[si + k];
          }
        }
        return;
      }
      if (sa <= 0 && src.opaque) return;
      for (let row = 0; row < sh; row++) {
        let si = ((sy + row) * SW + sx) * 4, di = ((dy + row) * DW + dx) * 4;
        if (src.opaque) {
          if (sa >= 255) { D.set(S.subarray(si, si + sw * 4), di); continue; }
          for (let col = 0; col < sw; col++, si += 4, di += 4) {
            for (let k = 0; k < 3; k++) { const d = D[di + k]; D[di + k] = d + (((S[si + k] - d) * sa) >> 8); }
            D[di + 3] = 255;
          }
          continue;
        }
        const dstAlpha = !this.opaque;
        for (let col = 0; col < sw; col++, si += 4, di += 4) {
          const a = sa >= 255 ? S[si + 3] : ((S[si + 3] * sa) / 255) | 0;
          if (dstAlpha) {
            const dA = D[di + 3];
            if (!dA) {
              D[di] = S[si]; D[di + 1] = S[si + 1]; D[di + 2] = S[si + 2]; D[di + 3] = a;
              continue;
            }
            if (!a) continue;
            D[di + 3] = a + dA - (((a * dA) / 255) | 0);
          } else if (!a) continue;   // (the sum below gives d back: most of a layer is empty)
          const d0 = D[di], d1 = D[di + 1], d2 = D[di + 2], s0 = S[si], s1 = S[si + 1], s2 = S[si + 2];
          D[di] = d0 + (((s0 - d0) * a + s0) >> 8);
          D[di + 1] = d1 + (((s1 - d1) * a + s1) >> 8);
          D[di + 2] = d2 + (((s2 - d2) * a + s2) >> 8);
        }
      }
    }

    copy() {
      const s = new Surface(this._w, this._h, this.opaque);
      s.data.set(this.px());
      s.alpha = this.alpha;
      return s;
    }

    // A copy of a piece (pygame's shares the pixels; here nothing draws on one afterwards).
    subsurface(rect) {
      const [x, y, w, h] = rectOf(rect);
      const s = new Surface(w, h, this.opaque);
      const d = this.px();
      for (let r = 0; r < s._h; r++) {
        const yy = y + r;
        if (yy < 0 || yy >= this._h) continue;
        const x0 = Math.max(0, x), x1 = Math.min(this._w, x + s._w);
        if (x1 <= x0) continue;
        s.data.set(d.subarray((yy * this._w + x0) * 4, (yy * this._w + x1) * 4), (r * s._w + (x0 - x)) * 4);
      }
      return s;
    }

    // The smallest rectangle with pixels (alpha >= min_alpha), like get_bounding_rect.
    // area: only look inside it (what was drawn on: Surface.tracked()).
    get_bounding_rect(minAlpha, area) {
      const d = this.px(), W = this._w, H = this._h, m = minAlpha || 1;
      const [ax, ay, aw, ah] = area || [0, 0, W, H];
      const xa = Math.max(0, ax), ya = Math.max(0, ay), xb = Math.min(W, ax + aw), yb = Math.min(H, ay + ah);
      let x0 = W, y0 = H, x1 = -1, y1 = -1;
      for (let y = ya; y < yb; y++) {
        for (let x = xa, i = (y * W + xa) * 4 + 3; x < xb; x++, i += 4) {
          if (d[i] >= m) {
            if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
          }
        }
      }
      return x1 < 0 ? [0, 0, 0, 0] : [x0, y0, x1 - x0 + 1, y1 - y0 + 1];
    }
  }

  // pygame takes a float in a Rect (and a position, a size) cut, not rounded: Rect(1.7, 2.5) is (1, 2).
  function rectOf(r) {
    return [Math.trunc(r[0]), Math.trunc(r[1]), Math.trunc(r[2]), Math.trunc(r[3])];
  }

  const BLEND_RGBA_MULT = 8, BLEND_RGB_ADD = 1, BLEND_RGBA_ADD = 6, BLEND_RGB_MULT = 3;

  // fill with special_flags (pygame's surface_fill_blend): multiply ((d * c + 255) >> 8) or add.
  function blendFill(surf, color, rect, flags) {
    const [x, y, w, h] = rect;
    const d = surf.px(), W = surf._w;
    surf.changed();
    const c = [color[0], color[1], color[2], color.length > 3 ? color[3] : 255];
    const mult = flags === BLEND_RGBA_MULT || flags === BLEND_RGB_MULT;
    const n = flags === BLEND_RGBA_MULT || flags === BLEND_RGBA_ADD ? 4 : 3;
    for (let yy = y; yy < y + h; yy++) {
      for (let i = (yy * W + x) * 4, e = (yy * W + x + w) * 4; i < e; i += 4) {
        for (let k = 0; k < n; k++) d[i + k] = mult ? (d[i + k] * c[k] + 255) >> 8 : d[i + k] + c[k];
      }
    }
  }

  const draw = {
    rect(surf, color, rect, width) {
      const [x, y, w, h] = rectOf(rect);
      R.rect(surf.painter(color), x, y, w, h, width || 0);
    },
    line(surf, color, a, b, width) {
      R.lineWidth(surf.painter(color), Math.trunc(a[0]), Math.trunc(a[1]), Math.trunc(b[0]), Math.trunc(b[1]), width || 1);
    },
    lines(surf, color, closed, points, width) {
      R.lines(surf.painter(color), closed, points.map(p => [Math.trunc(p[0]), Math.trunc(p[1])]), width || 1);
    },
    circle(surf, color, center, radius, width) {
      R.circle(surf.painter(color), Math.trunc(center[0]), Math.trunc(center[1]), Math.trunc(radius), Math.trunc(width || 0));
    },
    polygon(surf, color, points, width) {
      R.polygon(surf.painter(color), points, width || 0);
    },
    ellipse(surf, color, rect, width) {
      const [x, y, w, h] = rectOf(rect);
      R.ellipse(surf.painter(color), x, y, w, h, width || 0);
    },
    arc(surf, color, rect, start, stop, width) {
      // Rarely used: the ellipse's outline between the angles, in points.
      const [x, y, w, h] = rectOf(rect);
      const out = surf.painter(color), cx = x + w / 2, cy = y + h / 2;
      const steps = Math.max(8, Math.ceil((w + h) * Math.abs(stop - start)));
      for (let i = 0; i <= steps; i++) {
        const t = start + (stop - start) * i / steps;
        for (let k = 0; k < (width || 1); k++) {
          const px = Math.round(cx + (w / 2 - k - 0.5) * Math.cos(t) - 0.5);
          const py = Math.round(cy - (h / 2 - k - 0.5) * Math.sin(t) - 0.5);
          out(px, px, py);
        }
      }
    },
  };

  // smoothscale's filters as pygame runs them on a PC (the SSE backend of
  // scale_mmx64.c, the one get_smoothscale_backend() names on the cabinet):
  // shrinking, the area average in 14-bit fixed point (pmulhuw: the high 16
  // bits of 16 x 16); growing, the two neighbours with 8-bit weights.
  // Checked against pygame over random pictures (tools/themes/blend-check.py).
  const mulhu = (a, b) => Math.floor((a & 0xFFFF) * (b & 0xFFFF) / 65536);
  function shrinkX(src, height, srcwidth, dstwidth) {
    const dst = new Uint8ClampedArray(dstwidth * height * 4);
    const space = Math.floor(0x4000 * srcwidth / dstwidth), recip = Math.floor(0x40000000 / space);
    let si = 0, di = 0;
    for (let y = 0; y < height; y++) {
      const acc = [0, 0, 0, 0];
      let counter = space;
      for (let x = 0; x < srcwidth; x++) {
        if (counter > 0x4000) {
          for (let c = 0; c < 4; c++) acc[c] = (acc[c] + src[si++]) & 0xFFFF;
          counter -= 0x4000;
        } else {
          const frac = 0x4000 - counter;
          for (let c = 0; c < 4; c++) {
            const s4 = src[si++] << 2;
            dst[di++] = mulhu((acc[c] + mulhu(s4, counter)) & 0xFFFF, recip);
            acc[c] = mulhu(s4, frac);
          }
          counter += space - 0x4000;
        }
      }
    }
    return dst;
  }
  function shrinkY(src, width, srcheight, dstheight) {
    const dst = new Uint8ClampedArray(width * dstheight * 4);
    const space = Math.floor(0x4000 * srcheight / dstheight), recip = Math.floor(0x40000000 / space);
    const n = width * 4, line = new Uint16Array(n);
    let counter = space, si = 0, di = 0;
    for (let y = 0; y < srcheight; y++) {
      if (counter > 0x4000) {
        for (let i = 0; i < n; i++) line[i] = line[i] + src[si++];
        counter -= 0x4000;
      } else {
        const frac = 0x4000 - counter;
        for (let i = 0; i < n; i++) {
          const s4 = src[si++] << 2;
          dst[di++] = mulhu((line[i] + mulhu(s4, counter)) & 0xFFFF, recip);
          line[i] = mulhu(s4, frac);
        }
        counter += space - 0x4000;
      }
    }
    return dst;
  }
  function expandX(src, height, srcwidth, dstwidth) {
    const dst = new Uint8ClampedArray(dstwidth * height * 4);
    const idx = [], m1 = [];
    for (let x = 0; x < dstwidth; x++) {
      idx.push(Math.floor(x * (srcwidth - 1) / dstwidth));
      m1.push(Math.floor(0x100 * ((x * (srcwidth - 1)) % dstwidth) / dstwidth));
    }
    let di = 0;
    for (let y = 0; y < height; y++) {
      const row = y * srcwidth * 4;
      for (let x = 0; x < dstwidth; x++) {
        const p = row + idx[x] * 4, b = m1[x], a = 0x100 - b;
        // The last column has no right neighbour (weight 0 there).
        for (let c = 0; c < 4; c++) dst[di++] = (src[p + c] * a + (b ? src[p + 4 + c] : 0) * b) >> 8;
      }
    }
    return dst;
  }
  function expandY(src, width, srcheight, dstheight) {
    const dst = new Uint8ClampedArray(width * dstheight * 4);
    let di = 0;
    for (let y = 0; y < dstheight; y++) {
      const r0 = Math.floor(y * (srcheight - 1) / dstheight) * width * 4, r1 = r0 + width * 4;
      const b = Math.floor(0x100 * ((y * (srcheight - 1)) % dstheight) / dstheight), a = 0x100 - b;
      for (let i = 0; i < width * 4; i++) dst[di++] = (src[r0 + i] * a + (b ? src[r1 + i] : 0) * b) >> 8;
    }
    return dst;
  }

  // pygame's rotate for an angle that is not a quarter turn (transform.c
  // rotate): nearest pixel in 16.16 fixed point, the size truncated, and
  // outside the picture its top-left colour (transparent on a surface with
  // alpha). Checked against pygame.transform.rotate, every pixel.
  function rotateAny(src, angle) {
    const rad = angle * 0.01745329251994329;
    const sangle = Math.sin(rad), cangle = Math.cos(rad);
    const sw = src.w, sh = src.h;
    const cx = cangle * sw, cy = cangle * sh, sx = sangle * sw, sy = sangle * sh;
    const w = Math.trunc(Math.max(Math.abs(cx + sy), Math.abs(cx - sy), Math.abs(-cx + sy), Math.abs(-cx - sy)));
    const h = Math.trunc(Math.max(Math.abs(sx + cy), Math.abs(sx - cy), Math.abs(-sx + cy), Math.abs(-sx - cy)));
    const s = new Surface(w, h, src.opaque);
    const S = src.px(), D = s.data;
    const bg = [S[0], S[1], S[2], src.opaque ? 255 : 0];
    const mid = h >> 1;
    const xd = (sw - w) * 32768, yd = (sh - h) * 32768;
    const isin = Math.trunc(sangle * 65536), icos = Math.trunc(cangle * 65536);
    const ax = w * 32768 - Math.trunc(cangle * ((w - 1) * 32768));
    const ay = h * 32768 - Math.trunc(sangle * ((w - 1) * 32768));
    const xmax = sw * 65536 - 1, ymax = sh * 65536 - 1;
    for (let y = 0; y < h; y++) {
      let dx = ax + isin * (mid - y) + xd, dy = ay - icos * (mid - y) + yd;
      for (let x = 0; x < w; x++) {
        const di = (y * w + x) * 4;
        if (dx < 0 || dy < 0 || dx > xmax || dy > ymax) {
          D[di] = bg[0]; D[di + 1] = bg[1]; D[di + 2] = bg[2]; D[di + 3] = bg[3];
        } else {
          const si = (Math.floor(dy / 65536) * sw + Math.floor(dx / 65536)) * 4;
          D[di] = S[si]; D[di + 1] = S[si + 1]; D[di + 2] = S[si + 2]; D[di + 3] = S[si + 3];
        }
        dx += icos;
        dy += isin;
      }
    }
    return s;
  }

  const transform = {
    // pygame's stretch (transform.c): the error steps pick the source pixel.
    scale(src, size) {
      const tw = Math.max(1, Math.trunc(size[0])), th = Math.max(1, Math.trunc(size[1]));
      const out = new Surface(tw, th, src.opaque);
      const S = src.px(), D = out.data, sw = src.w, sh = src.h;
      const dw2 = tw * 2, dh2 = th * 2, sw2 = sw * 2, sh2 = sh * 2;
      let herr = sh2 - dh2, srow = 0, di = 0;
      for (let y = 0; y < th; y++) {
        let werr = sw2 - dw2, si = Math.min(srow, sh - 1) * sw * 4;
        const end = si + sw * 4 - 4;
        for (let x = 0; x < tw; x++) {
          const k = Math.min(si, end);
          D[di] = S[k]; D[di + 1] = S[k + 1]; D[di + 2] = S[k + 2]; D[di + 3] = S[k + 3];
          di += 4;
          while (werr >= 0) { si += 4; werr -= dw2; }
          werr += sw2;
        }
        while (herr >= 0) { srow++; herr -= dh2; }
        herr += sh2;
      }
      return out;
    },
    // pygame's smoothscale, the same sums (transform.c scalesmooth: the
    // width first, then the height; shrinking = the area average, growing =
    // the two neighbours, in 16.16 fixed point).
    smoothscale(src, size) {
      const tw = Math.max(1, Math.trunc(size[0])), th = Math.max(1, Math.trunc(size[1]));
      const sw = src.w, sh = src.h;
      if (tw === sw && th === sh) return src.copy();
      const s = new Surface(tw, th, src.opaque);
      let pix = src.px();
      if (tw !== sw) pix = (tw < sw ? shrinkX : expandX)(pix, sh, sw, tw);
      if (th !== sh) pix = (th < sh ? shrinkY : expandY)(pix, tw, sh, th);
      s.data.set(pix);
      return s;
    },
    // Rotates in degrees anticlockwise, as pygame does (the picture grows).
    rotate(src, angle) {
      if (angle % 90 !== 0) return rotateAny(src, angle);
      const a = ((angle % 360) + 360) % 360;
      const w = a % 180 ? src.h : src.w;
      const h = a % 180 ? src.w : src.h;
      const s = new Surface(w, h, src.opaque);
      // A quarter turn: each pixel moves, nothing is invented.
      const S = src.px(), D = s.data, sw = src.w, sh = src.h, q = a / 90;
      for (let y = 0; y < sh; y++) {
        for (let x = 0; x < sw; x++) {
          let nx = x, ny = y;
          if (q === 1) { nx = y; ny = sw - 1 - x; }
          else if (q === 2) { nx = sw - 1 - x; ny = sh - 1 - y; }
          else if (q === 3) { nx = sh - 1 - y; ny = x; }
          const si = (y * sw + x) * 4, di = (ny * w + nx) * 4;
          D[di] = S[si]; D[di + 1] = S[si + 1]; D[di + 2] = S[si + 2]; D[di + 3] = S[si + 3];
        }
      }
      return s;
    },
    flip(src, fx, fy) {
      const s = new Surface(src.w, src.h, src.opaque);
      const S = src.px(), D = s.data, w = src.w, h = src.h;
      for (let y = 0; y < h; y++) {
        const ny = fy ? h - 1 - y : y;
        for (let x = 0; x < w; x++) {
          const nx = fx ? w - 1 - x : x, si = (y * w + x) * 4, di = (ny * w + nx) * 4;
          D[di] = S[si]; D[di + 1] = S[si + 1]; D[di + 2] = S[si + 2]; D[di + 3] = S[si + 3];
        }
      }
      return s;
    },
  };

  // ── The 8-pixel Press Start 2P, without antialiasing ──
  class Font {
    constructor(data) {
      this.data = data;
      this.cache = new Map();
    }
    glyph(ch) { return (ch.length > 1 && this.data.ligatures[ch]) || this.data.glyphs[ch] || this.data.notdef; }
    // The letters as pygame's shaping draws them: a pair with a ligature in
    // the font (fi, fl) is one letter, from left to right.
    letters(text) {
      const chars = [...text], lig = this.data.ligatures || {}, out = [];
      for (let i = 0; i < chars.length; i++) {
        const two = chars[i] + (chars[i + 1] || "");
        if (i + 1 < chars.length && lig[two]) { out.push(two); i++; } else out.push(chars[i]);
      }
      return out;
    }
    size(text) {
      let w = 0;
      for (const ch of this.letters(text)) w += this.glyph(ch)[0];
      return [w, this.data.height];
    }
    // The text on a transparent surface in the colour; cached (the frontend
    // writes the same lines every frame).
    render(text, color) {
      const key = text + "\u0000" + color.join(",");
      let s = this.cache.get(key);
      if (s) return s;
      const [w, h] = this.size(text);
      s = new Surface(Math.max(1, w), h);
      if (w > 0) {
        const d = s.data;
        let x = 0;
        for (const ch of this.letters(text)) {
          const g = this.glyph(ch), gw = g[0];
          for (let row = 0; row < g.length - 1 && row < h; row++) {
            const bits = g[row + 1];
            for (let c = 0; c < gw; c++) {
              if (bits & (1 << (gw - 1 - c))) {
                const i = (row * w + x + c) * 4;
                d[i] = color[0]; d[i + 1] = color[1]; d[i + 2] = color[2]; d[i + 3] = 255;
              }
            }
          }
          x += gw;
        }
      }
      if (this.cache.size > 4000) this.cache.delete(this.cache.keys().next().value);
      this.cache.set(key, s);
      return s;
    }
  }

  // The bytes of a picture as in the file (not premultiplied), read through
  // WebGL: a texture of it, read back. null without WebGL.
  let rawGL;
  function rawPixels(img) {
    const w = img.naturalWidth, h = img.naturalHeight;
    if (!w || !h || w * h > 1 << 20) return null;
    try {
      if (!rawGL) {
        const gl = document.createElement("canvas").getContext("webgl", { premultipliedAlpha: false });
        if (!gl) { rawGL = false; return null; }
        rawGL = { gl, tex: gl.createTexture(), fb: gl.createFramebuffer() };
      }
      if (!rawGL) return null;
      const { gl, tex, fb } = rawGL;
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
      const out = new Uint8Array(w * h * 4);
      gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, out);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      return new Uint8ClampedArray(out.buffer);
    } catch (_) {
      return null;
    }
  }

  // A picture from disk (the games' media, the icons): the surface once it
  // arrives; until then, null.
  const images = new Map();
  // A file pygame loads as an 8-bit surface (SDL_image: a PNG with a palette or
  // in grey, a GIF): its smoothscale refuses it, and the classic one scales it
  // plainly (feview.load). From the file's first bytes.
  // A picture pygame keeps in 8 bits (its smoothscale refuses it: scaled
  // plainly): a GIF, a grey PNG and a palette PNG, unless its tRNS has a
  // partial alpha or more than one clear colour (SDL_image makes those RGBA;
  // one clear colour is a colorkey and stays 8 bits).
  function indexed(b) {
    const png = b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4E && b[3] === 0x47;
    if (!png) return b[0] === 0x47 && b[1] === 0x49 && b[2] === 0x46;     // GIF
    if (b.length <= 25) return false;
    if (b[25] === 0) return true;
    if (b[25] !== 3) return false;
    for (let i = 8; i + 8 <= b.length;) {
      const len = ((b[i] << 24) | (b[i + 1] << 16) | (b[i + 2] << 8) | b[i + 3]) >>> 0;
      const type = String.fromCharCode(b[i + 4], b[i + 5], b[i + 6], b[i + 7]);
      if (type === "IDAT" || type === "IEND") break;
      if (type === "tRNS") {
        let clear = 0, partial = 0;
        for (let j = i + 8; j < i + 8 + len && j < b.length; j++) {
          if (b[j] === 0) clear++;
          else if (b[j] !== 255) partial++;
        }
        return !(partial || clear > 1);
      }
      i += 12 + len;
    }
    return true;
  }
  function decode(e, src, done) {
    const img = new Image();
    img.onload = () => {
      const s = new Surface(img.naturalWidth, img.naturalHeight);
      const raw = rawPixels(img);
      if (raw && raw.length === s.data.length) s.data.set(raw);
      else s.ctx.drawImage(img, 0, 0);
      s.indexed = !!e.indexed;
      e.surf = s;
      if (done) done();
    };
    img.onerror = () => { e.failed = true; if (done) done(); };
    img.src = src;
  }
  function image(url) {
    if (!url) return null;
    let e = images.get(url);
    if (!e) {
      e = { surf: null, failed: false, indexed: false };
      images.set(url, e);
      if (images.size > 600) images.delete(images.keys().next().value);
      // The bytes once (to know the kind of file), decoded from them; where they
      // cannot be read (another site), the picture as before.
      fetch(url).then(r => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
        .then(blob => blob.arrayBuffer().then(head => {
          e.indexed = indexed(new Uint8Array(head));     // (the chunks before the picture: PLTE, tRNS)
          const local = URL.createObjectURL(blob);
          decode(e, local, () => URL.revokeObjectURL(local));
        }))
        .catch(() => decode(e, url));
    }
    return e.surf;
  }
  image.failed = url => !!(images.get(url) || {}).failed;
  // How many are still on the way (the tests draw again once they all came).
  image.pending = () => { let n = 0; images.forEach(e => { if (!e.surf && !e.failed) n++; }); return n; };
  // Lets go of the pictures keep(url) no longer wants (the SDK's window: only
  // the ones near the screen stay in memory).
  image.prune = keep => { images.forEach((e, url) => { if (!keep(url)) images.delete(url); }); };

  const PG = { raster: R, Surface: isNode ? null : Surface, draw, transform, Font, image, css,
    BLEND_RGBA_MULT, BLEND_RGB_ADD, BLEND_RGBA_ADD, BLEND_RGB_MULT };
  if (typeof module !== "undefined" && module.exports) module.exports = PG;
  else root.PG = PG;
})(this);
