/*
 * pg.js: the part of pygame that the FliperOS frontend uses, in 2D canvas,
 * so the default theme draws the same as the pygame frontend (gui/feview.py),
 * pixel for pixel: lines, circles and polygons with the same algorithms as
 * pygame 2's draw.c (each one becomes horizontal spans painted with
 * fillRect), fill and draw that replace the pixel (no blending, as pygame
 * does), blit that blends by alpha, set_alpha, the BLEND_* flags and the
 * 8-pixel Press Start 2P without antialiasing (the bitmaps in assets.js).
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

  // pygame 2's draw_line_width: the line thickens sideways (x) or downwards
  // (y), with square ends.
  R.lineWidth = function (out, x1, y1, x2, y2, width) {
    if (width < 1) return;
    if (width === 1) { R.line(out, x1, y1, x2, y2); return; }
    const extra = 1 - (width % 2);
    const half = (width / 2) | 0;
    const xinc = Math.abs(x1 - x2) <= Math.abs(y1 - y2);
    const paint = (x, y) => {
      if (xinc) R.hline(out, x - half + extra, x + half, y);
      else R.vline(out, x, y - half + extra, y + half);
    };
    if (x1 === x2 && y1 === y2) {
      R.hline(out, x1 - half + extra, x1 + half, y1);
      return;
    }
    const dx = Math.abs(x2 - x1), sx = x1 < x2 ? 1 : -1;
    const dy = Math.abs(y2 - y1), sy = y1 < y2 ? 1 : -1;
    let err = cdiv(dx > dy ? dx : -dy, 2);
    while (x1 !== x2 || y1 !== y2) {
      paint(x1, y1);
      const e2 = err;
      if (e2 > -dx) { err -= dy; x1 += sx; }
      if (e2 < dy) { err += dx; y1 += sy; }
    }
    paint(x2, y2);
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

  // pygame 2's draw_circle_bresenham (width > 1).
  R.circleThick = function (out, x0, y0, radius, thickness) {
    let f = 1 - radius, ddFx = 0, ddFy = -2 * radius, x = 0, y = radius;
    let iy = radius - thickness, iF = 1 - iy, iddFx = 0, iddFy = -2 * iy;
    const p = (a, b) => out(a, a, b);
    while (x < y) {
      if (f >= 0) { y--; ddFy += 2; f += ddFy; }
      if (iF >= 0) { iy--; iddFy += 2; iF += iddFy; }
      x++; ddFx += 2; f += ddFx + 1;
      iddFx += 2; iF += iddFx + 1;
      if (thickness > 1) thickness = y - iy;
      for (let i = 0; i < thickness; i++) {
        const y1 = y - i;
        if (y0 + y1 - 1 >= y0 + x - 1) { p(x0 + x - 1, y0 + y1 - 1); p(x0 - x, y0 + y1 - 1); }
        if (y0 - y1 <= y0 - x) { p(x0 + x - 1, y0 - y1); p(x0 - x, y0 - y1); }
        if (x0 + y1 - 1 >= x0 + x - 1) { p(x0 + y1 - 1, y0 + x - 1); p(x0 + y1 - 1, y0 - x); }
        if (x0 - y1 <= x0 - x) { p(x0 - y1, y0 + x - 1); p(x0 - y1, y0 - x); }
      }
    }
  };

  // The rings exported from pygame (assets.js rings): "r,w" -> [dy, x0, x1].
  R.rings = null;

  R.circle = function (out, x0, y0, radius, width) {
    radius = Math.trunc(radius);
    if (radius < 1 || width < 0) return;
    if (width > radius) width = radius;
    const ring = R.rings && R.rings[radius + "," + width];
    if (!width || width === radius) R.circleFilled(out, x0, y0, radius);
    else if (width === 1) R.circleThin(out, x0, y0, radius);
    else if (ring) ring.forEach(s => out(x0 + s[1], x0 + s[2], y0 + s[0]));
    else R.circleThick(out, x0, y0, radius, width);
  };

  // pygame 2's draw_fillpoly: spans per row, the intersections rounded
  // outwards and inwards in turn, and the horizontal edges at the end.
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
        if ((y >= y1 && y < y2) || (y === maxy && y2 === maxy)) xs.push(Math.floor((y - y1) * (x2 - x1) / (y2 - y1)) + x1);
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

  class Surface {
    constructor(w, h, opaque) {
      w = Math.max(1, Math.round(w)); h = Math.max(1, Math.round(h));
      this.canvas = document.createElement("canvas");
      this.canvas.width = w; this.canvas.height = h;
      this.ctx = this.canvas.getContext("2d");
      this.ctx.imageSmoothingEnabled = false;
      this.alpha = 255;
      this.opaque = !!opaque;
      if (opaque) { this.ctx.fillStyle = "#000"; this.ctx.fillRect(0, 0, w, h); }
    }
    get w() { return this.canvas.width; }
    get h() { return this.canvas.height; }
    get_width() { return this.canvas.width; }
    get_height() { return this.canvas.height; }
    get_size() { return [this.canvas.width, this.canvas.height]; }
    set_alpha(a) { this.alpha = a == null ? 255 : a; return this; }

    // The brush that replaces the pixel (pygame's draw and fill): a colour with
    // alpha clears what was there before painting.
    painter(color) {
      const ctx = this.ctx, a = alphaOf(color);
      ctx.fillStyle = css(this.opaque ? [color[0], color[1], color[2]] : color);
      if (this.track) {
        const t = this;
        return (x0, x1, y) => {
          t.mark(x0, y, x1 - x0 + 1, 1);
          if (a < 255 && !t.opaque) ctx.clearRect(x0, y, x1 - x0 + 1, 1);
          ctx.fillRect(x0, y, x1 - x0 + 1, 1);
        };
      }
      if (a >= 255 || this.opaque) return (x0, x1, y) => ctx.fillRect(x0, y, x1 - x0 + 1, 1);
      return (x0, x1, y) => { ctx.clearRect(x0, y, x1 - x0 + 1, 1); ctx.fillRect(x0, y, x1 - x0 + 1, 1); };
    }

    // The rectangle of what was drawn (with track on: the layers of the
    // entrance animations; get_bounding_rect would read the whole picture every frame).
    mark(x, y, w, h) {
      const t = this.track;
      if (!t || w <= 0 || h <= 0) return;
      const x0 = Math.max(0, x), y0 = Math.max(0, y), x1 = Math.min(this.w, x + w), y1 = Math.min(this.h, y + h);
      if (x1 <= x0 || y1 <= y0) return;
      if (x0 < t[0]) t[0] = x0; if (y0 < t[1]) t[1] = y0; if (x1 > t[2]) t[2] = x1; if (y1 > t[3]) t[3] = y1;
    }
    tracked() {
      const t = this.track;
      return t && t[2] > t[0] ? [t[0], t[1], t[2] - t[0], t[3] - t[1]] : [0, 0, 0, 0];
    }

    fill(color, rect, flags) {
      const [x, y, w, h] = rect ? rectOf(rect) : [0, 0, this.w, this.h];
      if (w <= 0 || h <= 0) return this;
      if (flags) { blendFill(this, color, [x, y, w, h], flags); return this; }
      if (this.track && alphaOf(color) > 0) this.mark(x, y, w, h);
      const ctx = this.ctx;
      if (alphaOf(color) < 255 && !this.opaque) ctx.clearRect(x, y, w, h);
      ctx.fillStyle = css(this.opaque ? [color[0], color[1], color[2]] : color);
      ctx.fillRect(x, y, w, h);
      return this;
    }

    set_at(p, color) { this.painter(color)(p[0] | 0, p[0] | 0, p[1] | 0); }

    get_at(p) {
      const d = this.ctx.getImageData(p[0], p[1], 1, 1).data;
      return [d[0], d[1], d[2], d[3]];
    }

    blit(src, pos, area, flags) {
      if (!src) return;
      const ctx = this.ctx;
      const [sx, sy, sw, sh] = area ? rectOf(area) : [0, 0, src.w, src.h];
      if (sw <= 0 || sh <= 0) return;
      if (this.track) this.mark(Math.round(pos[0]), Math.round(pos[1]), sw, sh);
      ctx.save();
      ctx.globalAlpha = src.alpha / 255;
      if (flags === BLEND_RGB_ADD || flags === BLEND_RGBA_ADD) ctx.globalCompositeOperation = "lighter";
      ctx.drawImage(src.canvas, sx, sy, sw, sh, Math.round(pos[0]), Math.round(pos[1]), sw, sh);
      ctx.restore();
    }

    copy() {
      const s = new Surface(this.w, this.h, this.opaque);
      s.ctx.drawImage(this.canvas, 0, 0);
      s.alpha = this.alpha;
      return s;
    }

    subsurface(rect) {
      const [x, y, w, h] = rectOf(rect);
      const s = new Surface(w, h, this.opaque);
      s.ctx.drawImage(this.canvas, x, y, w, h, 0, 0, w, h);
      return s;
    }

    // The smallest rectangle with pixels (alpha >= min_alpha), like get_bounding_rect.
    get_bounding_rect(minAlpha) {
      const d = this.ctx.getImageData(0, 0, this.w, this.h).data;
      let x0 = this.w, y0 = this.h, x1 = -1, y1 = -1;
      for (let y = 0; y < this.h; y++) {
        for (let x = 0; x < this.w; x++) {
          if (d[(y * this.w + x) * 4 + 3] >= (minAlpha || 1)) {
            if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
          }
        }
      }
      return x1 < 0 ? [0, 0, 0, 0] : [x0, y0, x1 - x0 + 1, y1 - y0 + 1];
    }
  }

  function rectOf(r) {
    return [Math.round(r[0]), Math.round(r[1]), Math.round(r[2]), Math.round(r[3])];
  }

  const BLEND_RGBA_MULT = 8, BLEND_RGB_ADD = 1, BLEND_RGBA_ADD = 6, BLEND_RGB_MULT = 3;

  // fill with special_flags, pixel by pixel (only on stored sprites: it is slow).
  function blendFill(surf, color, rect, flags) {
    const [x, y, w, h] = rect;
    const img = surf.ctx.getImageData(x, y, w, h), d = img.data;
    const c = [color[0], color[1], color[2], color.length > 3 ? color[3] : 255];
    for (let i = 0; i < d.length; i += 4) {
      if (flags === BLEND_RGBA_MULT || flags === BLEND_RGB_MULT) {
        for (let k = 0; k < (flags === BLEND_RGBA_MULT ? 4 : 3); k++) d[i + k] = (d[i + k] * c[k] + 255) >> 8;
      } else {
        for (let k = 0; k < (flags === BLEND_RGBA_ADD ? 4 : 3); k++) d[i + k] = Math.min(255, d[i + k] + c[k]);
      }
    }
    surf.ctx.putImageData(img, x, y);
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
      R.circle(surf.painter(color), Math.trunc(center[0]), Math.trunc(center[1]), radius, width || 0);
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

  const transform = {
    scale(src, size) {
      const s = new Surface(size[0], size[1]);
      s.ctx.imageSmoothingEnabled = false;
      s.ctx.drawImage(src.canvas, 0, 0, src.w, src.h, 0, 0, s.w, s.h);
      return s;
    },
    // pygame's smoothscale area average: shrinking a lot, half by half (the
    // canvas's bilinear alone skips pixels and gets jagged).
    smoothscale(src, size) {
      let cur = src.canvas, cw = src.w, ch = src.h;
      const tw = Math.max(1, Math.round(size[0])), th = Math.max(1, Math.round(size[1]));
      while (cw >= tw * 2 && ch >= th * 2) {
        const half = document.createElement("canvas");
        half.width = Math.max(tw, cw >> 1); half.height = Math.max(th, ch >> 1);
        const c = half.getContext("2d");
        c.imageSmoothingEnabled = true; c.imageSmoothingQuality = "high";
        c.drawImage(cur, 0, 0, cw, ch, 0, 0, half.width, half.height);
        cur = half; cw = half.width; ch = half.height;
      }
      const s = new Surface(tw, th);
      s.ctx.imageSmoothingEnabled = true;
      s.ctx.imageSmoothingQuality = "high";
      s.ctx.drawImage(cur, 0, 0, cw, ch, 0, 0, tw, th);
      return s;
    },
    // Rotates in degrees anticlockwise, as pygame does (the picture grows).
    rotate(src, angle) {
      const a = ((angle % 360) + 360) % 360, rad = -a * Math.PI / 180;
      const right = a % 90 === 0;
      const cos = Math.abs(Math.cos(rad)), sin = Math.abs(Math.sin(rad));
      const w = right ? (a % 180 ? src.h : src.w) : Math.ceil(src.w * cos + src.h * sin);
      const h = right ? (a % 180 ? src.w : src.h) : Math.ceil(src.w * sin + src.h * cos);
      const s = new Surface(w, h);
      s.ctx.imageSmoothingEnabled = !right;
      s.ctx.translate(w / 2, h / 2);
      s.ctx.rotate(rad);
      s.ctx.drawImage(src.canvas, -src.w / 2, -src.h / 2);
      return s;
    },
    flip(src, fx, fy) {
      const s = new Surface(src.w, src.h);
      s.ctx.translate(fx ? src.w : 0, fy ? src.h : 0);
      s.ctx.scale(fx ? -1 : 1, fy ? -1 : 1);
      s.ctx.drawImage(src.canvas, 0, 0);
      return s;
    },
  };

  // ── The 8-pixel Press Start 2P, without antialiasing ──
  class Font {
    constructor(data) {
      this.data = data;
      this.cache = new Map();
    }
    glyph(ch) { return this.data.glyphs[ch] || this.data.notdef; }
    size(text) {
      let w = 0;
      for (const ch of text) w += this.glyph(ch)[0];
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
        const img = s.ctx.createImageData(w, h), d = img.data;
        let x = 0;
        for (const ch of text) {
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
        s.ctx.putImageData(img, 0, 0);
      }
      if (this.cache.size > 4000) this.cache.delete(this.cache.keys().next().value);
      this.cache.set(key, s);
      return s;
    }
  }

  // A picture from disk (the games' media, the icons): the surface once it
  // arrives; until then, null.
  const images = new Map();
  function image(url) {
    if (!url) return null;
    let e = images.get(url);
    if (!e) {
      e = { surf: null, failed: false, img: new Image() };
      e.img.onload = () => {
        const s = new Surface(e.img.naturalWidth, e.img.naturalHeight);
        s.ctx.drawImage(e.img, 0, 0);
        e.surf = s;
        e.img = null;              // the pixels are already in the surface
      };
      e.img.onerror = () => { e.failed = true; };
      e.img.src = url;
      images.set(url, e);
      if (images.size > 600) images.delete(images.keys().next().value);
    }
    return e.surf;
  }
  image.failed = url => !!(images.get(url) || {}).failed;
  // Lets go of the pictures keep(url) no longer wants (the SDK's window: only
  // the ones near the screen stay in memory).
  image.prune = keep => { images.forEach((e, url) => { if (!keep(url)) images.delete(url); }); };

  const PG = { raster: R, Surface: isNode ? null : Surface, draw, transform, Font, image, css,
    BLEND_RGBA_MULT, BLEND_RGB_ADD, BLEND_RGBA_ADD, BLEND_RGB_MULT };
  if (typeof module !== "undefined" && module.exports) module.exports = PG;
  else root.PG = PG;
})(this);
