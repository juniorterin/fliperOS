/*
 * mmview.js: the FliperOS Matchmaker's own screens (gui/mmview.py, with the
 * same names and the same sums), on top of view.js (feview.py). The opening
 * check, the offline notice, the update, a game's lobby, the party's room,
 * the copy of the ROM, the game's card, the duel cards (the swipe), DUEL!,
 * the 3 2 1, the result, the report and the questions.
 *
 * mm is the Matchmaker's state as gui/uimm.py sends it (the "mm" event),
 * with the methods the drawing asks (status(), room_view(), game_title()...)
 * answered from it: themes/fliperos/matchmaker/mm.js builds it. draw(mm, now)
 * draws into mm.back, the 320x240 logical screen.
 */
(function (root) {
  "use strict";
  const { Surface, draw: D, transform } = root.PG;
  const { T, W, tiny, V } = root;
  const MMV = {};

  const WW = () => T.WIDTH, HH = () => T.HEIGHT;
  const fl = Math.floor;
  const IND = 14, PITCH = 14;
  // Python's round(): halves to the even neighbour.
  const pyround = root.T.pyround;
  const ipmod = root.T.ipmod;
  MMV.pyround = pyround;

  // ── The icons (icons/matchmaker, tools/matchmaker/assets.py) ──
  // The address of one: icons/matchmaker/ of the theme, or FliperOS's (T.icon_url).
  MMV.icon_url = name => root.T.icon_url("matchmaker/" + name + ".png");
  MMV.ICON_NAMES = ["globe_spin", "ping_1", "ping_2", "ping_3", "ping_4", "wifi_10", "cable_10", "rom_10", "rom_16",
    "online_10", "online_14", "online_32", "online_dim_10", "online_dim_14", "online_dim_32", "gloves_10", "gloves_14",
    "gloves_tile", "ft_tile", "lobby_32", "bump_left", "bump_right", "matches_12", "win_12", "loss_12", "fav_12",
    "pass_16"];
  const icon = name => root.PG.image(MMV.icon_url(name));
  MMV.icon = icon;
  // All of them asked at once (the first frames would come without them).
  // (the theme's missing one: FliperOS's, then that one's answer).
  MMV.preload = () => Promise.all(MMV.ICON_NAMES.map(name => new Promise(done => {
    const wait = () => {
      const url = MMV.icon_url(name);
      if (root.PG.image(url) || (root.PG.image.failed(url) && MMV.icon_url(name) === url)) return done();
      setTimeout(wait, 10);
    };
    wait();
  })));

  const GLOBE_FPS = 8;
  let globeFrames = null;
  function globe_frame(now) {
    if (!globeFrames) {
      const sheet = icon("globe_spin");
      if (!sheet) return null;
      const h = sheet.h;
      globeFrames = [];
      for (let i = 0; i < fl(sheet.w / h); i++) globeFrames.push(sheet.subsurface([i * h, 0, h, h]));
    }
    return globeFrames[ipmod(now * GLOBE_FPS, globeFrames.length)];
  }
  MMV.globe_frame = globe_frame;

  function blit_w(ui, img, x, y) {
    if (!img) return 14;
    ui.blit(img, [x, y]);
    return img.w;
  }

  function mid(ui, img, x, text_y) {
    if (!img) return 0;
    ui.blit(img, [x, text_y + fl((8 - img.h) / 2)]);
    return img.w;
  }

  function fade(color, bg, k) {
    return [0, 1, 2].map(i => pyround(color[i] * k + bg[i] * (1 - k)));
  }
  MMV.fade = fade;

  const PING_STEPS = [40, 80, 130];
  const isNum = v => typeof v === "number" && isFinite(v);
  function ping_level(ms) {
    if (!isNum(ms)) return PING_STEPS.length + 1;
    const i = PING_STEPS.findIndex(top => ms <= top);
    return i < 0 ? PING_STEPS.length : i;
  }
  const ping_icon = ms => (ms == null ? null : icon("ping_" + (4 - ping_level(ms))));
  function ping_color(ms) {
    if (ping_level(ms) > PING_STEPS.length) return T.COMMENT;
    return [T.GREEN, T.YELLOW, T.ORANGE, T.RED][Math.min(3, ping_level(ms))];
  }
  function ping_text(ms, sep) {
    const known = ping_level(ms) <= PING_STEPS.length;
    return (known ? String(Math.trunc(ms)) : "--") + (sep || "") + "MS";
  }
  const ft_label = ft => (ft === 0 ? "FREE" : "FT" + (Number.isInteger(ft) ? ft : 5));
  Object.assign(MMV, { ping_level, ping_icon, ping_color, ping_text, ft_label });

  function tri(ui, x, y, d, color, h) {
    h = h || 7;
    const n = fl(h / 2) + 1;
    for (let i = 0; i < n; i++) {
      if (d === "left" || d === "right") {
        const col = x + (d === "left" ? i : n - 1 - i);
        D.line(ui, color, [col, y + n - 1 - i], [col, y + n - 1 + i]);
      } else {
        const row = y + (d === "up" ? i : n - 1 - i);
        D.line(ui, color, [x + n - 1 - i, row], [x + n - 1 + i, row]);
      }
    }
    return d === "left" || d === "right" ? n : h;
  }

  function hint_line(ui, items, cx, y, color, small, arrow) {
    arrow = arrow || T.PINK;
    const width = small ? tiny.width : W.width;
    const text = small ? tiny.text : W.text;
    const h = small ? 5 : 7;
    const gap = 3, sep = 14;
    const tri_w = d => (d === "left" || d === "right" ? fl(h / 2) + 1 : h);
    const total = items.reduce((a, [d, t]) => a + tri_w(d) + gap + width(t), 0) + sep * (items.length - 1);
    let x = cx - fl(total / 2);
    for (const [d, t, after] of items) {
      if (!after) {
        const dy = d === "up" || d === "down" ? fl((h - (fl(h / 2) + 1)) / 2) : 0;
        x += tri(ui, x, y + dy, d, arrow, h) + gap;
      }
      text(ui, t, color, x, y);
      x += width(t);
      if (after) {
        x += gap;
        x += tri(ui, x, y, d, arrow, h);
      }
      x += sep;
    }
  }

  function person(ui, x, y, color) {
    ui.fill(color, [x + 2, y, 4, 3]);
    ui.fill(color, [x, y + 4, 8, 4]);
  }

  function tag_text(p, w, prefix) {
    let s = [...((prefix || "") + String(p.nick || "?").toUpperCase() + "#" + (p.tag || ""))];
    while (s.length && W.width(s.join("")) > w) s.pop();
    return s.join("");
  }

  // fedata.short_title: the title before " (" and " / ".
  const short = g => {
    const title = g.Title || g.Name;
    return title.split(" (")[0].split(" / ")[0].trim() || title;
  };
  const title_of = game => (game && game.Name ? short(game) : "?");
  // A real game of this cabinet (with its pictures): not one only others have.
  const real = g => !!(g && !g._missing && g.system);

  // ── The list ──
  function geom() {
    const [[lx, lw, y0, nrows], box] = V.list_geom();
    return [lx, lw, y0, nrows, box];
  }

  function select(ui, x, y, now) {
    const [lx, lw] = geom();
    const rect = [x - 4, y, lx + lw - x + 4, 12];
    V.tile_frame(ui, rect, true, now);
    D.rect(ui, T.PINK, rect, 1);
  }

  function rails(ui, y, level, last, outer) {
    const lx = geom()[0];
    if (level === 2 && outer) D.line(ui, T.LINE, [lx + 5, y - 3], [lx + 5, y + 14]);
    const base = lx + IND * (level - 1);
    D.line(ui, T.LINE, [base + 5, y - 3], [base + 5, y + (last ? 5 : 14)]);
    D.line(ui, T.LINE, [base + 5, y + 5], [base + 11, y + 5]);
  }

  function group_row(ui, y, row, on, now) {
    const [lx, lw] = geom();
    if (on) select(ui, lx, y, now);
    V.expand_mark(ui, lx, y + 1, row.open);
    const color = row.open || on ? T.FG : T.COMMENT;
    W.text(ui, row.name, color, lx + 14, y + 2);
    W.text(ui, String(row.count), color, lx + lw - 6, y + 2, true);
  }

  const counts_width = (players, looking) => 10 + 8 * String(players || looking).length;
  function counts_tail(ui, right, y, players, looking) {
    const x = right - counts_width(players, looking);
    const color = players ? T.CYAN : T.PINK;
    person(ui, x, y + 2, color);
    W.text(ui, String(players || looking), color, x + 10, y + 2);
  }
  const rom_width = () => { const img = icon("rom_10"); return img ? img.w : 0; };
  const rom_tail = (ui, right, y) => mid(ui, icon("rom_10"), right - rom_width(), y + 2);
  Object.assign(MMV, { counts_width, counts_tail, rom_width, rom_tail });

  function player_row(ui, y, row, on, now, me_id) {
    const [lx, lw] = geom();
    const level = row.level == null ? 1 : row.level;
    rails(ui, y, level, !!row.last, !!row.outer);
    let x = lx + IND * level;
    if (on) select(ui, x, y, now);
    const p = row.player;
    if (p.outside) { outside_row(ui, x, y, p, on); return; }
    mid(ui, icon(p.conn === "wifi" ? "wifi_10" : "cable_10"), x, y + 2);
    x += 12;
    const you = me_id != null && p.id === me_id;
    const downloading = p.state === "download";
    const color = on ? T.FG : you ? T.PINK : downloading ? T.ORANGE : T.CYAN;
    if (you) W.text(ui, "YOU", color, x, y + 2);
    else {
      const nick = p.nick || "?";
      W.text(ui, nick, color, x, y + 2);
      const bg = on ? [0x2C, 0x2C, 0x3C] : T.SPACE;
      W.text(ui, "#" + (p.tag || ""), fade(color, bg, 0.5), x + W.width(nick), y + 2);
    }
    const right = lx + lw - 6;
    if (downloading && p.pct != null) W.text(ui, Math.trunc(p.pct) + "%", T.ORANGE, right, y + 2, true);
    else {
      const img = ping_icon(p.rtt);
      if (img) mid(ui, img, right - img.w, y + 2);
      else W.text(ui, ping_text(null), T.COMMENT, right, y + 2, true);
    }
  }

  // Uma partida do lobby publico do CPS-2 Recomp (cps2lobby.py): mmview.outside_row.
  const OUTSIDE_RIGHT = { update: ["UPDATE", "ORANGE"], norom: ["NO ROM", "COMMENT"] };
  function outside_row(ui, x, y, p, on) {
    const [lx, lw] = geom();
    mid(ui, icon("online_10"), x, y + 2);
    x += 12;
    const status = p.status;
    const color = on ? T.FG : status === "norom" ? T.COMMENT : T.CYAN;
    const right = lx + lw - 6;
    const label = OUTSIDE_RIGHT[status];
    const room = right - x - (label ? W.width(label[0]) + 6 : 0);
    W.text(ui, V.fit(p.nick || "?", room), color, x, y + 2);
    if (label) W.text(ui, label[0], T[label[1]], right, y + 2, true);
    else {
      const img = ping_icon(p.rtt);
      if (img) mid(ui, img, right - img.w, y + 2);
    }
  }

  function sub_row(ui, y, row, on, now) {
    const [lx, lw] = geom();
    rails(ui, y, 1, !!row.last);
    const x = lx + IND;
    if (on) select(ui, x, y, now);
    V.expand_mark(ui, x, y + 1, row.open);
    const right = lx + lw - 6;
    W.text(ui, V.fit(row.text, right - (x + 14) - 8 * row.right.length - 6), row.open || on ? T.FG : T.COMMENT, x + 14, y + 2);
    if (row.right) W.text(ui, row.right, row.right.includes("-") ? T.YELLOW : T.GREEN, right, y + 2, true);
  }

  function draw_rows(mm, ui, rows, cursor, now, kinds, top) {
    top = top || 0;
    const [lx, lw, y0, nrows] = geom();
    const shown = nrows - top;
    const first = Math.max(0, Math.min(cursor - fl(shown / 2), rows.length - shown));
    for (let i = first; i < Math.min(rows.length, first + shown); i++) {
      const y = y0 + (top + i - first) * PITCH;
      V.part(mm, ui, "row", top + i - first, s => kinds(s, y, rows[i], i === cursor));
    }
    V.part(mm, ui, "chrome", 0, s => {
      W.scrollbar(s, lx + lw + 4, y0, nrows * PITCH - 2, first, shown, Math.max(shown, rows.length));
      const count = rows.length ? (cursor + 1) + "/" + rows.length : "0/0";
      W.text(s, count, T.LINE, lx + lw, y0 + nrows * PITCH + 1, true);
    });
  }

  // ── The panel ──
  function art_box(mm, ui, game) {
    const [, [px, py, pw, ph]] = V.list_geom();
    V.part(mm, ui, "picture", 0, s => {
      W.block(s, [px, py, pw, ph], T.BG_DEEP, T.PURPLE);
      const shot = real(game) ? V.picture(mm, game, pw - 4, ph - 4) : null;
      if (shot) V.blit_center(s, shot, px + 2, py + 2, pw - 4, ph - 4);
      else if (game && game._missing) {
        const rom = icon("rom_16");
        if (rom) s.blit(rom, [px + fl((pw - rom.w) / 2), py + fl((ph - rom.h) / 2)]);
      }
      D.rect(s, T.PINK, [px, py, pw, ph], 2);
    });
    const logo = real(game) ? V.image(mm, V.media(mm, game, "logo"), Math.min(pw - 8, 200), 28, "fit") : null;
    if (logo) V.part(mm, ui, "logo", 0, s => V.blit_center(s, logo, px, py + ph - 14, pw, 28));
    return [px, py + ph + (logo ? 18 : 6), pw];
  }

  function online_panel(mm, ui, game, px, y, counts) {
    const top = y;
    if (game._missing) {
      W.text(ui, "NOT ON THIS", T.ORANGE, px, y);
      W.text(ui, "CABINET", T.ORANGE, px, y + 10);
      y += 24;
    }
    const players = counts.players || 0, looking = counts.looking || 0;
    if (players || looking) {
      let x = px + blit_w(ui, icon(players ? "online_14" : "online_dim_14"), px, y) + 4;
      W.text(ui, String(players), players ? T.CYAN : T.COMMENT, x, y + 3);
      x += 8 * String(players).length + 10;
      if (looking) {
        const gl = icon("gloves_14");
        if (gl) { ui.blit(gl, [x, y + fl((14 - gl.h) / 2)]); x += gl.w + 4; }
        W.text(ui, String(looking), T.PINK, x, y + 3);
      }
      y += 18;
    }
    if (mm.status() !== "online") {
      W.text(ui, "RECONNECTING", T.ORANGE, px, y);
      y += 12;
    }
    return y - top + 2;
  }
  MMV.online_panel = online_panel;

  const STATE_TEXT = { looking: ["LOOKING", T.PINK], playing: ["PLAYING", T.YELLOW], party: ["IN A PARTY", T.GREEN],
    download: ["GETTING THE ROM", T.ORANGE], idle: ["IDLE", T.COMMENT] };

  function panel_player(mm, ui, p, game, players) {
    let [px, y, pw] = art_box(mm, ui, game);
    if (T.VERTICAL) return;
    const you = p.id != null && p.id === mm.me_id();
    V.part(mm, ui, "text", 0, s => W.text(s, you ? "YOU" : tag_text(p, pw + 8), you ? T.PINK : T.YELLOW, px, y));
    V.part(mm, ui, "icons", 0, s => {
      y += 16;
      let x = px + mid(s, icon(p.conn === "wifi" ? "wifi_10" : "cable_10"), px, y) + 4;
      const rtt = p.rtt;
      if (rtt != null) x += mid(s, ping_icon(rtt), x, y) + 4;
      W.text(s, ping_text(rtt), ping_color(rtt), x, y);
      y += 16;
      const st = p.state || "idle";
      let [text, color] = STATE_TEXT[st] || STATE_TEXT.idle;
      const group = p.group;
      const mates = players.filter(q => group && q.group === group && q.id !== p.id);
      if (st === "playing" && !group) {
        W.text(s, V.fit("PARTY OF 1", pw + 8), T.GREEN, px, y);
        if (!you) W.text(s, V.fit("PRESS TO JOIN", pw + 8), T.GREEN, px, y + 14);
        return;
      }
      if (st === "playing" && mates.length) text = mates[0].id === mm.me_id() ? "VS YOU" : tag_text(mates[0], pw + 8, "VS ");
      else if ((st === "party" || st === "download") && group) text = "PARTY OF " + (mates.length + 1);
      W.text(s, st === "playing" && mates.length ? text : V.fit(text, pw + 8), color, px, y);
      if (st === "download" && p.pct != null) W.text(s, "ROM " + Math.trunc(p.pct) + "%", T.ORANGE, px, y + 14);
    });
  }

  // ── The screens ──
  function draw_title(mm, ui, cat) {
    const name = (cat && cat.name) || "MATCHMAKER";
    V.part(mm, ui, "title", 0, s => {
      W.frame(s, {}, name, []);
      V.title_logo(mm, s, cat ? (cat.logo || cat.name || "") : name, mm.title_mark ? mm.title_mark() : null, name);
    });
  }

  // The flat icons (one colour, drawn at the size of use; k: 1 = 12 px, 2 = 24 px).
  const CLEAR = [0, 0, 0, 0];
  const FLAT = {
    retry(leaf, c, k) {
      const o = 8 * k, r = 5 * k, w = 2 * k;
      D.circle(leaf, c, [o, o], r, w);
      D.polygon(leaf, CLEAR, [[o, o], [o, 0], [o + 8 * k, 0], [o + 8 * k, o - k]]);
      const tip = o + r - fl(w / 2);
      D.polygon(leaf, c, [[tip - 3 * k, o - k], [tip + 3 * k, o - k], [tip, o - 5 * k]]);
    },
    back(leaf, c, k) {
      const o = 8 * k;
      D.polygon(leaf, c, [[o - 6 * k, o], [o - k, o - 5 * k], [o - k, o + 5 * k]]);
      leaf.fill(c, [o - k, o - 2 * k, 7 * k, 4 * k]);
    },
    report(leaf, c, k) {
      const o = 8 * k;
      D.polygon(leaf, c, [[o, o - 6 * k], [o + 6 * k, o + 5 * k], [o - 6 * k, o + 5 * k]]);
      leaf.fill(CLEAR, [o - fl(k / 2), o - 2 * k, Math.max(1, k), 4 * k]);
      leaf.fill(CLEAR, [o - fl(k / 2), o + 3 * k, Math.max(1, k), Math.max(1, k)]);
    },
    close(leaf, c, k) {
      const o = 8 * k;
      D.line(leaf, c, [o - 4 * k, o - 4 * k], [o + 4 * k, o + 4 * k], 3 * k);
      D.line(leaf, c, [o - 4 * k, o + 4 * k], [o + 4 * k, o - 4 * k], 3 * k);
    },
  };

  function flat_icon(ui, name, cx, cy, color, scale) {
    scale = scale || 2;
    const leaf = new Surface(16 * scale, 16 * scale);
    FLAT[name](leaf, color, scale);
    ui.blit(leaf, [cx - fl(leaf.w / 2), cy - fl(leaf.h / 2)]);
  }

  function flat_tiles(ui, tiles, sel, y, now, size, gap) {
    size = size || 36; gap = gap == null ? 12 : gap;
    const x0 = fl((WW() - (tiles.length * size + (tiles.length - 1) * gap)) / 2);
    tiles.forEach(([name, color], i) => {
      const x = x0 + i * (size + gap), on = sel === i;
      V.tile_frame(ui, [x, y, size, size], on, now);
      D.rect(ui, on ? T.PINK : T.LINE, [x, y, size, size], on ? 2 : 1);
      flat_icon(ui, name, x + fl(size / 2), y + fl(size / 2), on ? color : T.COMMENT);
    });
    centered(ui, tiles[sel][2], T.YELLOW, y + size + 5);
  }

  function name_shadowed(title) {
    const img = V.text_img(title, T.YELLOW);
    const name = new Surface(img.w + 1, img.h + 1);
    name.blit(V.text_img(title, TEXT_SHADOW), [1, 1]);
    name.blit(img, [0, 0]);
    return name;
  }

  function art_base(mm, ui, g, title, now, alpha) {
    alpha = alpha == null ? 222 : alpha;
    ui.fill(T.SPACE);
    if (real(g)) {
      const bg = V.picture(mm, g, WW(), HH());
      if (bg) V.blit_center(ui, bg, 0, 0, WW(), HH());
    }
    V.dim(ui, alpha);
    ui.fill(T.BG_DEEP, [0, 0, WW(), 20]);
    ui.fill(T.PINK, [0, 20, WW(), 1]);
    ui.fill(T.PURPLE, [0, 21, WW(), 1]);
    const name = name_shadowed(String(title || "").toUpperCase());
    V.ticker(ui, name, Math.max(8, fl((WW() - name.w) / 2)), 6, WW() - 16, now);
  }

  const centered = (ui, s, color, y) => W.text(ui, s, color, fl((WW() - W.width(s)) / 2), y);
  // (mmview.centered_lines) in as many lines as the card's width needs.
  const centered_lines = (ui, s, color, y, w) => wrap(s, w || WW() - 36).forEach((line, i) => centered(ui, line, color, y + i * 10));

  function draw_checking(mm, ui, now) {
    draw_title(mm, ui);
    V.globe_icon(ui, fl(WW() / 2), fl(HH() / 2) - 24, 14, true);
    const dots = ipmod(now * 3, 4);
    centered(ui, "CONNECTING" + ".".repeat(dots) + " ".repeat(3 - dots), T.CYAN, fl(HH() / 2) + 4);
  }

  const OFFLINE_TEXT = {
    internet: ["NO INTERNET", ["THE MATCHMAKER ONLY", "WORKS ONLINE."], ["CHECK THE CABLE", "OR THE WI-FI."]],
    server: ["SERVER OFFLINE", ["THE INTERNET IS FINE,", "BUT THE MATCHMAKER", "SERVER DOES NOT ANSWER."],
      ["TRY AGAIN IN A WHILE."]],
    refused: ["NOT ALLOWED", ["THE SERVER DID NOT", "LET THIS CABINET IN."], []],
    nick: ["NICKNAME REFUSED", ["THE SERVER DID NOT", "ACCEPT THIS NICKNAME."], ["CHOOSE ANOTHER ONE."]],
    banned: ["BANNED", ["THIS CABINET CANNOT", "PLAY ONLINE FOR NOW."], []],
    update: ["UPDATE NEEDED", ["EVERYONE ONLINE PLAYS", "FliperOS UPDATE {latest}."], ["THIS CABINET IS AT {level}."]],
    updatefail: ["UPDATE FAILED", ["THE UPDATE DID NOT FINISH.", "ONLINE PLAY NEEDS IT."],
      ["IF IT KEEPS FAILING, UPDATE", "IN SETUP > SYSTEM."]],
    updatewait: ["ALMOST THERE", ["UPDATE {latest} IS STILL", "REACHING THE SERVERS."], ["TRY AGAIN IN A FEW MINUTES."]],
  };

  function offline_text(mm) {
    const [title, lines0, hint0] = OFFLINE_TEXT[mm.offline] || OFFLINE_TEXT.server;
    const info = mm.update_info || {};
    const nums = { latest: info.latest != null ? String(info.latest) : "", level: info.level != null ? String(info.level) : "?" };
    const fmt = ln => ln.replace("{latest}", nums.latest).replace("{level}", nums.level);
    const lines = lines0.map(ln => fmt(ln).split(" .").join("."));
    let hint = hint0.map(fmt);
    if (mm.offline === "update" && info.reboot) hint = hint.concat(["IT RESTARTS AT THE END."]);
    return [title, lines, hint];
  }

  const pad2 = n => String(n).padStart(2, "0");
  const ymd = d => d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate());
  function banned_until(until) {
    if (!isNum(until)) return "FOR GOOD.";
    const d = new Date(until * 1000);
    return "UNTIL " + ymd(d) + " " + pad2(d.getHours()) + ":" + pad2(d.getMinutes());
  }
  const OFFLINE_FIRST = { nick: "NICKNAME", update: "UPDATE" };
  const OFFLINE_CHOICES = ["retry", "back"];
  const OFFLINE_COLORS = [T.CYAN, T.PINK];
  const GREEN_DIM_GLOBE = [0x3C, 0x6E, 0x50];
  const OFFLINE_LABELS = ["TRY AGAIN", "BACK"];

  function draw_offline(mm, ui, now) {
    draw_title(mm, ui);
    const dark = new Surface(WW(), HH());
    dark.fill([T.SPACE[0], T.SPACE[1], T.SPACE[2], 150]);
    ui.blit(dark, [0, 0]);
    let [title, lines, hint] = offline_text(mm);
    if (mm.offline === "banned") hint = [banned_until((mm.snap || {}).until)];
    const w = Math.min(240, WW() - 16);
    const x0 = fl((WW() - w) / 2), y0 = 24, h = 190;
    W.block(ui, [x0, y0, w, h], T.BG_DEEP, T.PURPLE);
    D.rect(ui, T.PINK, [x0, y0, w, h], 1);
    const gx = fl(WW() / 2), gy = y0 + 25;
    V.globe_icon(ui, gx, gy, 13, false, GREEN_DIM_GLOBE);
    W.block(ui, [gx + 6, gy + 3, 13, 13], T.BG_DEEP, null);
    flat_icon(ui, "close", gx + 12, gy + 9, T.RED, 1);
    const big = W.big(title, 2, [T.ORANGE, T.ORANGE, T.YELLOW]);
    const shadow = W.big(title, 2, [T.PURPLE]);
    const bx = fl((WW() - big.w) / 2);
    ui.blit(shadow, [bx + 1, y0 + 47]);
    ui.blit(big, [bx, y0 + 46]);
    let y = y0 + 70;
    for (const ln of lines) { centered(ui, ln, T.ORANGE, y); y += 12; }
    y += 4;
    for (const ln of hint) { centered(ui, ln, T.COMMENT, y); y += 12; }
    const size = 44, gap = 10;
    const tx = fl((WW() - (2 * size + gap)) / 2), ty = y0 + h - size - 22;
    OFFLINE_CHOICES.forEach((name, i) => {
      const x = tx + i * (size + gap), on = mm.offline_choice === i;
      V.tile_frame(ui, [x, ty, size, size], on, now);
      D.rect(ui, on ? T.PINK : T.LINE, [x, ty, size, size], on ? 2 : 1);
      flat_icon(ui, name, x + fl(size / 2), ty + fl(size / 2), on ? OFFLINE_COLORS[i] : T.COMMENT);
    });
    let label = OFFLINE_LABELS[mm.offline_choice] || OFFLINE_LABELS[0];
    if (mm.offline_choice === 0) label = OFFLINE_FIRST[mm.offline] || label;
    centered(ui, label, T.YELLOW, ty + size + 6);
  }

  function draw_updating(mm, ui, now) {
    draw_title(mm, ui);
    const upd = mm.upd || {}, info = mm.update_info || {};
    V.card(ui, [14, 30, WW() - 28, 170]);
    // (o UPDATE TO PLAY do CPS-2 Recomp usa a mesma tela: title e sub no upd)
    shadowed(ui, upd.title || "UPDATING FliperOS", T.CYAN, fl(WW() / 2), 38);
    if (upd.sub) centered(ui, upd.sub, T.FG, 58);
    else if (info.latest != null) centered(ui, "TO UPDATE " + info.latest, T.FG, 58);
    const lit = ipmod(now * 6, 7);
    for (let i = 0; i < 6; i++) V.play_icon(ui, fl(WW() / 2) - 42 + i * 16, 78, i < lit ? T.GREEN : V.GREEN_DIM, 0.6);
    const pct = Math.max(0, Math.min(100, Math.trunc(upd.pct || 0)));
    W.block(ui, [34, 104, WW() - 68, 16], T.SPACE, null);
    D.rect(ui, T.LINE, [34, 104, WW() - 68, 16], 1);
    if (pct) ui.fill(T.GREEN, [36, 106, pyround((WW() - 72) * pct / 100), 12]);
    centered(ui, pct + "%", T.FG, 126);
    const msg = upd.msg || "";
    if (msg) {
      const img = V.text_img(msg, T.COMMENT);
      if (img.w <= WW() - 48) ui.blit(img, [fl((WW() - img.w) / 2), 146]);
      else V.ticker(ui, img, 24, 146, WW() - 48, now);
    }
    centered_lines(ui, "DO NOT TURN OFF THE CABINET", T.ORANGE, 176);
  }

  function draw_updated(mm, ui, now) {
    draw_title(mm, ui);
    const upd = mm.upd || {};
    V.card(ui, [14, 30, WW() - 28, 170]);
    V.globe_icon(ui, fl(WW() / 2), 70, 14, true);
    shadowed(ui, "UP TO DATE", T.GREEN, fl(WW() / 2), 98);
    if (upd.level != null) centered(ui, "FliperOS UPDATE " + upd.level, T.FG, 120);
    const dots = ipmod(now * 3, 4);
    const text = upd.reboot ? "RESTARTING" : "OPENING THE MATCHMAKER AGAIN";
    centered_lines(ui, text + ".".repeat(dots) + " ".repeat(3 - dots), T.CYAN, 150);
  }

  function status_line(mm, ui) {
    if (mm.status() !== "online") {
      const [, [px, , pw]] = V.list_geom();
      V.part(mm, ui, "text", 2, s => W.text(s, V.fit("RECONNECTING", pw), T.ORANGE, px, HH() - 19));
    }
  }

  function draw_lobby(mm, ui, now) {
    draw_title(mm, ui, mm.category());
    const [lx, lw, y0] = geom();
    const players = mm.room();
    V.part(mm, ui, "row", 0, s => {
      const x = lx - 2 + blit_w(s, icon(players.length ? "online_10" : "online_dim_10"), lx - 2, y0 + 1) + 4;
      const count = String(players.length);
      W.text(s, V.fit(title_of(mm.lobby_game), lx + lw - 6 - x - 8 * count.length - 6), T.YELLOW, x, y0 + 2);
      W.text(s, count, T.CYAN, lx + lw - 6, y0 + 2, true);
    });
    const rows = mm.mm_rows || [];
    const me = mm.me_id();
    const kinds = (s, y, row, on) => {
      if (row.kind === "group") group_row(s, y, row, on, now);
      else if (row.kind === "sub") sub_row(s, y, row, on, now);
      else player_row(s, y, row, on, now, me);
    };
    draw_rows(mm, ui, rows, mm.mm_cursor, now, kinds, 1);
    const row = mm.mm_cursor >= 0 && mm.mm_cursor < rows.length ? rows[mm.mm_cursor] : null;
    if (row && row.kind === "player" && !row.player.outside) panel_player(mm, ui, row.player, mm.lobby_game, players);
    else art_box(mm, ui, mm.lobby_game);
    status_line(mm, ui);
  }

  // ── The online party ──
  function direct_icon(ui, x, y, color) {
    const c = color || T.GREEN;
    D.line(ui, c, [x + 1, y + 3], [x + 10, y + 3]);
    D.polygon(ui, c, [[x, y + 3], [x + 3, y], [x + 3, y + 6]]);
    D.polygon(ui, c, [[x + 11, y + 3], [x + 8, y], [x + 8, y + 6]]);
    return 12;
  }

  function relay_icon(ui, x, y, color) {
    const c = color || T.ORANGE;
    D.line(ui, c, [x, y + 5], [x + 4, y + 5]);
    D.line(ui, c, [x + 10, y + 5], [x + 14, y + 5]);
    D.rect(ui, c, [x + 5, y + 1, 5, 7], 1);
    D.line(ui, c, [x + 6, y + 3], [x + 8, y + 3]);
    return 15;
  }

  function path_icon(ui, x, y, path) {
    if (path === "direct") return direct_icon(ui, x, y);
    if (path === "relay") return relay_icon(ui, x, y - 1);
    return 0;
  }

  function card_tile_icon(ui, kind, cx, cy, on, now) {
    const name = { join: "online_32", party: "online_dim_32", ft: "ft_tile", lobby: "lobby_32" }[kind];
    const img = name ? icon(name) : null;
    if (img) ui.blit(img, [cx - fl(img.w / 2), cy - fl(img.h / 2)]);
    if (kind === "party") V.plus_mark(ui, cx + 8, cy + 6, on ? now : 0, false, 9);
  }

  const FT_TOP = 15;
  function ft_arrows(ui, cx, ty, size, n) {
    const up = n < FT_TOP, down = n > 0;
    for (let i = 0; i < 6; i++) {
      D.line(ui, up ? T.PINK : T.LINE, [cx - i, ty - 9 + i], [cx + i, ty - 9 + i]);
      D.line(ui, down ? T.PINK : T.LINE, [cx - i, ty + size + 8 - i], [cx + i, ty + size + 8 - i]);
    }
  }

  const CARD_HINT = 10;
  function draw_card(mm, ui, now) {
    const c = mm.card;
    const tiles = c.tiles;
    const n = tiles.length;
    const size = 44, gap = 8;
    const pw = Math.max(216, n * size + (n - 1) * gap + 28);
    const sel = ((c.sel % n) + n) % n;
    const tile = tiles[sel];
    const slots = tile.slots;
    const ph = 32 + size + 26 + 20 + CARD_HINT;
    const px = fl((WW() - pw) / 2), py = fl((HH() - ph) / 2) - 4;
    V.dim(ui, 150);
    V.card(ui, [px, py, pw, ph]);
    V.ticker(ui, V.text_img(title_of(c.game).toUpperCase(), T.YELLOW), px + 8, py + 8, pw - 16, now);
    const tx0 = px + fl((pw - (n * size + (n - 1) * gap)) / 2);
    const ty = py + 28;
    tiles.forEach((t, i) => {
      const x = tx0 + i * (size + gap), on = i === sel;
      V.tile_frame(ui, [x, ty, size, size], on, now);
      D.rect(ui, on ? T.PINK : T.LINE, [x, ty, size, size], on ? 2 : 1);
      const kind = t.kind === "ft" && t.n === 0 ? "party" : t.kind;
      card_tile_icon(ui, kind, x + fl(size / 2), ty + fl(size / 2), on, now);
      if (t.kind === "ft" && on) ft_arrows(ui, x + fl(size / 2), ty, size, t.n || 0);
    });
    const label = tile.label;
    W.text(ui, label, T.YELLOW, px + fl((pw - W.width(label)) / 2), ty + size + 12);
    V.draw_hint(ui, tile.hint || "", px + 8, ty + size + 23, pw - 16, now, 1, T.COMMENT, true);
    const y = ty + size + 26 + CARD_HINT;
    if (slots) {
      const [used, total, ring] = slots;
      const width = total * 14 - 4;
      const sx = px + fl((pw - width) / 2);
      V.slots_row(ui, sx, y, used, total, ring);
      for (let k = 0; k < ring[1]; k++) V.person_icon(ui, sx + (ring[0] - 1 + k) * 14, y, true, T.PINK);
    } else if (tile.kind === "lobby") {
      const online = c.online || 0;
      const text = online ? online + " ONLINE" : "NOBODY ONLINE";
      const globe = icon(online ? "online_14" : "online_dim_14");
      const w = (globe ? globe.w + 4 : 0) + W.width(text);
      let x = px + fl((pw - w) / 2);
      if (globe) { ui.blit(globe, [x, y - 3]); x += globe.w + 4; }
      W.text(ui, text, online ? T.CYAN : T.COMMENT, x, y);
    }
  }
  MMV.draw_card = draw_card;

  function slot_row(ui, y, row, on, now) {
    const [lx, lw] = geom();
    rails(ui, y, 1, !!row.last);
    let x = lx + IND;
    if (on) select(ui, x, y, now);
    const right = lx + lw - 6;
    if (row.free) {
      W.text(ui, String(row.number), T.LINE, x, y + 2);
      person(ui, x + 12, y + 2, T.LINE);
      W.text(ui, "FREE", T.LINE, x + 24, y + 2);
      return;
    }
    const p = row.player;
    W.text(ui, String(row.number), row.ready ? T.GREEN : T.COMMENT, x, y + 2);
    x += 12;
    x += mid(ui, icon(p.conn === "wifi" ? "wifi_10" : "cable_10"), x, y + 2) + 2;
    if (row.you) W.text(ui, "YOU", T.PINK, x, y + 2);
    else {
      const color = on ? T.FG : row.ready ? T.CYAN : T.COMMENT;
      const nick = p.nick || "?";
      W.text(ui, nick, color, x, y + 2);
      const bg = on ? [0x2C, 0x2C, 0x3C] : T.SPACE;
      W.text(ui, "#" + (p.tag || ""), fade(color, bg, 0.5), x + W.width(nick), y + 2);
    }
    if (row.pct != null) { W.text(ui, Math.trunc(row.pct) + "%", T.ORANGE, right, y + 2, true); return; }
    const img = ping_icon(p.rtt);
    if (img) mid(ui, img, right - img.w, y + 2);
    else if (!row.you) W.text(ui, ping_text(null), T.COMMENT, right, y + 2, true);
  }

  const ROOM_STATUS = { connecting: ["CONNECTING...", T.CYAN], fetch: ["GETTING THE ROM", T.ORANGE],
    waiting: ["WAITING HOST", T.COMMENT], more: ["WAITING PLAYERS", T.COMMENT], start: ["", T.GREEN],
    failed: ["", T.ORANGE], closed: ["PARTY OVER", T.ORANGE], knocking: ["WAITING FOR THE HOST", T.COMMENT] };
  const PULSING = { connecting: [T.COMMENT, T.CYAN], waiting: [T.COMMENT, T.CYAN], more: [T.COMMENT, T.CYAN],
    knocking: [T.COMMENT, T.CYAN] };

  function wrap(text, w) {
    const out = [];
    let line = "";
    for (const word of String(text).split(/\s+/).filter(Boolean)) {
      const cand = (line + " " + word).trim();
      if (W.width(cand) <= w || !line) line = cand;
      else { out.push(line); line = word; }
    }
    if (line) out.push(line);
    return out;
  }

  function draw_room(mm, ui, now) {
    if (mm.straight != null) return draw_go(mm, ui, mm.room_view());
    draw_title(mm, ui, mm.category());
    const [lx, lw, y0] = geom();
    const room = mm.room_view();
    const g = room.game;
    const places = room.count + "/" + room.capacity;
    V.part(mm, ui, "row", 0, s => {
      W.text(s, V.fit(title_of(g), lw - 8 * places.length - 12), T.YELLOW, lx, y0 + 2);
      W.text(s, places, T.GREEN, lx + lw - 6, y0 + 2, true);
    });
    const kinds = (s, y, row, on) => (row.kind === "group" ? group_row(s, y, row, on, now) : slot_row(s, y, row, on, now));
    draw_rows(mm, ui, room.rows, mm.mm_cursor, now, kinds, 1);
    let [px, y, pw] = art_box(mm, ui, g);
    if (T.VERTICAL) return;
    V.part(mm, ui, "text", 0, s => {
      const facts = g ? V.facts_line(g) : "";
      if (facts) { W.text(s, V.fit(facts, pw), T.YELLOW, px, y); y += 14; }
      V.person_icon(s, px, y, true);
      W.text(s, places, T.GREEN, px + 14, y + 2);
      path_icon(s, px + 14 + W.width(places) + 8, y + 2, room.path);
      y += 20;
      if (room.ft != null) { W.text(s, "DUEL " + ft_label(room.ft), T.CYAN, px, y); y += 16; }
      if (room.host) {
        W.text(s, "HOST", T.COMMENT, px, y);
        const host = room.host;
        W.text(s, host.you ? "YOU" : tag_text(host, pw + 8), host.you ? T.PINK : T.FG, px, y + 11);
      }
      y += 28;
      let [text, color] = ROOM_STATUS[room.status] || ["", T.COMMENT];
      if ((room.status === "failed" || room.status === "closed") && room.message) text = room.message;
      if (PULSING[room.status]) {
        const [dim, lit] = PULSING[room.status];
        color = fade(lit, dim, mm.pulse(mm.abs_now));
      }
      if (room.status === "start") V.button_hint(s, px, y - 4, [["b1", "PLAY"]]);
      let tx = px;
      if (room.status === "more") { wait_clock(s, px + 9, y + 9, color, mm.abs_now); tx += 23; }
      wrap(text, pw + 8 - (tx - px)).slice(0, 3).forEach((part, i) => W.text(s, part, color, tx, y + i * 11));
    });
  }

  function wait_clock(ui, cx, cy, color, t) {
    D.circle(ui, color, [cx, cy], 9, 2);
    for (const [dx, dy] of [[0, -6], [6, 0], [0, 6], [-6, 0]]) ui.fill(color, [cx + dx, cy + dy, 1, 1]);
    D.line(ui, color, [cx, cy], [cx + 3, cy]);
    const a = (ipmod(t * 4, 8)) * Math.PI / 4;
    D.line(ui, color, [cx, cy], [cx + pyround(5 * Math.sin(a)), cy - pyround(5 * Math.cos(a))], 2);
  }

  const mb = n => (n < 10e6 ? (n / 1e6).toFixed(1) : String(pyround(n / 1e6)));

  function draw_transfer(mm, ui, now) {
    const tr = mm.transfer_view();
    const g = tr.game;
    art_base(mm, ui, g, title_of(g), now);
    V.card(ui, [14, 30, WW() - 28, 170]);
    shadowed(ui, "COPYING THE GAME", T.CYAN, fl(WW() / 2), 38);
    const c = fl(WW() / 2);
    V.cabinet_icon(ui, c - 98, 52, 26, 36, true);
    V.cabinet_icon(ui, c + 72, 52, 26, 36, false);
    D.rect(ui, T.PINK, [c + 69, 49, 33, 43], 1);
    const host = tr.host || {};
    let name, nx;
    if (WW() >= 300) { name = tag_text(host, 120); nx = c - 85 - fl(W.width(name) / 2); }
    else { name = tag_text(host, c - 32); nx = 22; }
    W.text(ui, name, T.FG, nx, 96);
    W.text(ui, "YOU", T.PINK, c + 85 - fl(W.width("YOU") / 2), 96);
    mid(ui, icon(host.conn === "wifi" ? "wifi_10" : "cable_10"), c - 90, 108);
    mid(ui, icon(tr.my_conn === "wifi" ? "wifi_10" : "cable_10"), c + 80, 108);
    const lit = ipmod(now * 6, 7);
    for (let i = 0; i < 6; i++) V.play_icon(ui, c - 42 + i * 16, 70, i < lit ? T.GREEN : V.GREEN_DIM, 0.6);
    const [done, total] = tr.progress || [0, 0];
    const pct = total ? Math.trunc(100 * done / total) : 0;
    W.block(ui, [34, 124, WW() - 68, 16], T.SPACE, null);
    D.rect(ui, T.LINE, [34, 124, WW() - 68, 16], 1);
    if (pct) ui.fill(T.GREEN, [36, 126, pyround((WW() - 72) * pct / 100), 12]);
    centered(ui, total ? pct + "%  " + mb(done) + "/" + mb(total) + " MB" : "...", T.FG, 146);
    const speed = tr.speed;
    const text = speed ? "DIRECT " + mb(speed) + " MB/S" : "DIRECT";
    const w = 16 + W.width(text);
    const x = fl((WW() - w) / 2);
    direct_icon(ui, x, 160);
    W.text(ui, text, T.GREEN, x + 16, 160);
    const files = (tr.files || []).slice(-2).map(f => f.split("/").pop()).join("  ").toUpperCase();
    if (files) tiny.text(ui, files, T.COMMENT, fl((WW() - tiny.width(files)) / 2), 180);
    ui.fill(T.PURPLE, [0, HH() - 22, WW(), 1]);
    ui.fill(T.PINK, [0, HH() - 21, WW(), 1]);
    ui.fill(T.BG_DEEP, [0, HH() - 20, WW(), 20]);
    flat_icon(ui, "back", 20, HH() - 10, T.PINK, 1);
    W.text(ui, "2 CANCEL", T.FG, 30, HH() - 14);
  }

  const TAB_LABELS = { player: "PLAYER", pin: "BACKUP PIN", connection: "CONNECTION", show: "SHOW MY GAME",
    auto: "AUTO-ACCEPT", relay: "RELAY ONLY", sonar: "ROOM SONAR" };

  function tab_row(mm, ui, key, rect, on, right, now) {
    const [x, y] = rect;
    V.option_row(ui, rect, "", on, now);
    W.text(ui, TAB_LABELS[key] || key.toUpperCase(), on ? T.FG : T.COMMENT, x + 8, y + 4);
    if (key === "player") {
      const me = (mm.snap || {}).me || {};
      const nick = mm.my_nick().toUpperCase();
      const tag = me.tag && me.nick === nick ? "#" + me.tag : "";
      const tw = W.width(tag);
      W.text(ui, tag, fade(T.CYAN, on ? [0x2C, 0x2C, 0x3C] : T.BG_DEEP, 0.55), right, y + 4, true);
      W.text(ui, nick, T.CYAN, right - tw, y + 4, true);
    } else if (key === "pin") {
      const [text, color] = mm.pin === "none" ? ["NEEDS AN UPDATE", T.COMMENT] : mm.pin === "set" ? ["SET", T.GREEN]
        : ["NOT SET", T.ORANGE];
      W.text(ui, text, color, right, y + 4, true);
    } else if (key === "connection") {
      const online = mm.status() === "online";
      const rtt = (mm.snap || {}).rtt;
      let text, color;
      if (online && rtt != null) { text = Math.trunc(rtt) + " MS"; color = ping_color(rtt); }
      else { text = online ? "ONLINE" : "OFFLINE"; color = online ? T.GREEN : T.ORANGE; }
      tiny.text(ui, text, color, right, y + 6, true);
      const img = icon(mm.conn === "wifi" ? "wifi_10" : "cable_10");
      if (img) ui.blit(img, [right - tiny.width(text) - 4 - img.w, y + fl((16 - img.h) / 2)]);
    } else {
      const lit = mm.option_on(key);
      V.chip(ui, right, y, lit ? "ON" : "OFF", lit, on);
    }
  }
  MMV.tab_row = tab_row;

  // ── The countdown, DUEL! and the big screen ──
  const COUNT_SCALE = 7, COUNT_FLASH = 0.12;
  const BUMP_IN = [160, 110, 64, 30, 10, 0], BUMP_STEP = 0.06, BUMP_Y = 40, COUNT_Y = 118, BUMP_GAP = 2;
  const BUMP_FLASH = 0.07, BUMP_BURST = 0.08, BUMP_TINT = [0x3A, 0x1A, 0x40];
  const BUMP_RAYS = [[18, 34], [22, 40], [26, 46]], BUMP_RECOIL = 4, BUMP_BEAT = 0.06, BUMP_SMALL = [18, 30];
  const TEXT_SHADOW = [0x6A, 0x4C, 0x9C];
  const COUNTDOWN = 3;            // felink.COUNTDOWN

  function draw_bump(surf, since, beat, y0) {
    const left = icon("bump_left"), right = icon("bump_right");
    if (!left || !right || since < 0) return false;
    let away = BUMP_IN[Math.min(BUMP_IN.length - 1, fl(since / BUMP_STEP))];
    const touch = BUMP_IN.length * BUMP_STEP;
    let rays = null, color = T.YELLOW, flash = false;
    if (since >= touch) {
      const t = since - touch;
      if (t < BUMP_FLASH) { rays = BUMP_RAYS[0]; color = T.FG; flash = true; }
      else if (t < BUMP_FLASH + 2 * BUMP_BURST) rays = BUMP_RAYS[1 + fl((t - BUMP_FLASH) / BUMP_BURST)];
      else if (since > 1.0 && beat < BUMP_BEAT) away = BUMP_RECOIL;
      else if (since > 1.0 && beat < 2 * BUMP_BEAT) rays = BUMP_SMALL;
    }
    y0 = y0 == null ? BUMP_Y : y0;
    const cx = fl(WW() / 2), cy = y0 + fl(left.h / 2);
    if (rays) {
      const [r0, r1] = rays;
      for (const [dx, dy] of [[0, -1], [1, -1], [1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1]]) {
        D.line(surf, color, [cx + dx * r0, cy + dy * r0], [cx + dx * r1, cy + dy * r1], 2);
      }
    }
    surf.blit(left, [cx - fl(BUMP_GAP / 2) - left.w - away, y0]);
    surf.blit(right, [cx + fl(BUMP_GAP / 2) + away, y0]);
    return flash;
  }

  function draw_countdown(mm, back, room) {
    const left = Math.max(0, Number(room.left || 0));
    if (mm.straight == null) impact_lines(back, COUNTDOWN - left, fl(WW() / 2), BUMP_Y);
    else V.dim(back, 195);
    const top = new Surface(WW(), HH());
    const beat = left > 0 ? Math.ceil(left) - left : 1.0;
    if (mm.straight == null && draw_bump(top, COUNTDOWN - left, beat)) back.fill(BUMP_TINT);
    const n = Math.max(1, Math.ceil(left));
    const fresh = beat < COUNT_FLASH && left > 0;
    const digit = String(n);
    const img = W.big(digit, COUNT_SCALE, fresh ? [T.FG] : W.MARQUEE);
    const shadow = W.big(digit, COUNT_SCALE, [T.PURPLE]);
    const x = fl((WW() - img.w) / 2), y = COUNT_Y;
    top.blit(shadow, [x + fl(COUNT_SCALE / 2) + 1, y + fl(COUNT_SCALE / 2) + 1]);
    top.blit(img, [x, y]);
    const first = room.first, take = room.take || 1;
    if (first) {
      const you = take <= 1 ? "YOU ARE P" + first : "YOU ARE P" + first + "-P" + (first + take - 1);
      const tx = fl((WW() - W.width(you)) / 2), ty = y + img.h + 12;
      W.text(top, you, TEXT_SHADOW, tx + 1, ty + 1);
      W.text(top, you, T.PINK, tx, ty);
    }
    back.blit(top, [0, 0]);
    V.tv_off(back, V.POP_ACT.play - left);
  }

  function draw_leave(mm, ui) {
    const pw = 220, ph = 74;
    const px = fl((WW() - pw) / 2), py = fl((HH() - ph) / 2);
    V.card(ui, [px, py, pw, ph]);
    W.centered(ui, mm.hosting() ? "CLOSE THE PARTY?" : "LEAVE THE PARTY?", T.FG, py + 12);
    yes_no(ui, ["YES", "NO"], py + 40, (mm.ov || {}).sel);
  }

  function yes_no(ui, labels, y, sel) {
    labels.forEach((label, i) => W.button(ui, label, fl(WW() / 2) + (100 * i - 50), y, sel === i, 88, ["ok", "cancel"][i]));
  }

  function draw_knock(mm, ui, now) {
    const who = (mm.ov || {}).who || {};
    const cw = Math.min(260, WW() - 16), ch = 102;
    const cx = fl((WW() - cw) / 2), cy = 18;
    V.card(ui, [cx, cy, cw, ch]);
    const nick = String(who.nick || "?").toUpperCase();
    const x = cx + 10;
    W.text(ui, nick, T.YELLOW, x, cy + 10);
    W.text(ui, "#" + (who.tag || ""), fade(T.YELLOW, T.BG_DEEP, 0.55), x + W.width(nick), cy + 10);
    const right = cx + cw - 10;
    const rtt = who.rtt;
    const ping = ping_text(rtt, " ");
    tiny.text(ui, ping, ping_color(rtt), right, cy + 12, true);
    const img = icon(who.conn === "wifi" ? "wifi_10" : "cable_10");
    if (img) ui.blit(img, [right - tiny.width(ping) - 4 - img.w, cy + 10]);
    tiny.text(ui, "LAST PLAYED", T.COMMENT, x, cy + 28);
    const last = mm.game_title(who.last_game) || "NOTHING YET";
    V.ticker(ui, V.text_img(last.toUpperCase(), T.CYAN), x, cy + 37, cw - 20, now);
    tiny.text(ui, "RECORD IN THIS GAME", T.COMMENT, x, cy + 56);
    draw_record(ui, x, cy + 65, who.matches || 0, who.wins || 0, who.losses || 0, who.matches ? T.FG : T.COMMENT);
    const since = who.since;
    const when = Number.isInteger(since) ? ymd(new Date(since * 1000)) : "?";
    tiny.text(ui, "ONLINE SINCE " + when, T.COMMENT, x, cy + 84);
    const pw = 220, ph = 70;
    const px = fl((WW() - pw) / 2), py = cy + ch + 10;
    V.card(ui, [px, py, pw, ph]);
    W.centered(ui, V.fit("LET " + nick + " IN?", pw - 16), T.FG, py + 12);
    yes_no(ui, ["ACCEPT", "DECLINE"], py + 38, (mm.ov || {}).sel);
  }

  function draw_record(ui, x, y, matches, wins, losses, color) {
    const x0 = x;
    for (const [name, letter, n] of [["matches_12", "MATCHES", matches], ["win_12", "W", wins], ["loss_12", "L", losses]]) {
      const img = icon(name);
      if (img) { ui.blit(img, [x, y + 4 - fl(img.h / 2)]); x += img.w + 2; }
      else x += W.text(ui, letter, color, x, y) + 8;
      x += W.text(ui, String(n), color, x, y) + 16;
    }
    return x - 16 - x0;
  }

  const FT_W = 220, FT_H = 104;
  function draw_ft(mm, ui) {
    const ov = mm.ov || {};
    const n = ov.n == null ? 5 : ov.n, lo = ov.lo == null ? 0 : ov.lo, hi = ov.hi == null ? 15 : ov.hi;
    const fav = ov.fav != null;
    const px = fl((WW() - FT_W) / 2), py = fl((HH() - FT_H) / 2);
    V.card(ui, [px, py, FT_W, FT_H]);
    W.centered(ui, fav ? "DUEL CARD: FIRST TO" : "DUEL: FIRST TO", T.YELLOW, py + 10);
    const img = W.big(String(n), 4, W.MARQUEE);
    const x = fl((WW() - img.w) / 2), y = py + 26;
    ui.blit(W.big(String(n), 4, [T.PURPLE]), [x + 2, y + 2]);
    ui.blit(img, [x, y]);
    const cy = y + fl(img.h / 2), reach = 30;
    for (const [side, live] of [[-1, n > lo], [1, n < hi]]) {
      const tip = fl(WW() / 2) + side * (reach + 22);
      const base = tip - side * 9;
      D.polygon(ui, live ? T.PINK : T.LINE, [[tip, cy], [base, cy - 9], [base, cy + 9]]);
    }
    const hint = n === 0 ? "FREE PLAY, NO END" : "0 IS FREE PLAY";
    tiny.text(ui, hint, n === 0 ? T.CYAN : T.COMMENT, fl((WW() - tiny.width(hint)) / 2), y + img.h + 5);
    yes_no(ui, [fav ? "SAVE" : "OPEN", "BACK"], py + FT_H - 30, 0);
  }
  MMV.draw_ft = draw_ft;

  const NOTICE_W = 264, NOTICE_H = 76, NOTICE_Y = 26;
  function draw_notice(mm, ui, now) {
    const n = mm.fav_notice;
    if (!n) return;
    const m = n.msg;
    const fist = m.kind === "fist";
    const x = fl((WW() - NOTICE_W) / 2), y = NOTICE_Y;
    V.card(ui, [x, y, NOTICE_W, NOTICE_H]);
    const mark = icon(fist ? "gloves_14" : "fav_12");
    if (mark) ui.blit(mark, [x + 7, y + 4 + fl((12 - mark.h) / 2)]);
    tiny.text(ui, fist ? "WANTS A DUEL" : m.ft != null ? "DUEL IN A FAVOURITE" : "PARTY IN A FAVOURITE", T.COMMENT,
      x + 10 + (mark ? mark.w : 12), y + 8);
    const places = m.places || "";
    const right = x + NOTICE_W - 10;
    if (fist) W.text(ui, ft_label(m.ft), T.CYAN, right, y + 6, true);
    else if (places) {
      W.text(ui, places, T.GREEN, right, y + 6, true);
      V.person_icon(ui, right - W.width(places) - 13, y + 4, true);
      if (m.ft != null) W.text(ui, ft_label(m.ft), T.CYAN, right - W.width(places) - 18, y + 6, true);
    }
    const host = m.host || {};
    const nick = String(host.nick || "?").toUpperCase();
    W.text(ui, nick, T.YELLOW, x + 10, y + 20);
    W.text(ui, "#" + (host.tag || ""), fade(T.YELLOW, T.BG_DEEP, 0.55), x + 10 + W.width(nick), y + 20);
    const title = String(mm.game_title(m.game) || "").toUpperCase();
    V.ticker(ui, V.text_img(title, T.CYAN), x + 10, y + 32, NOTICE_W - 20, now - mm.start);
    yes_no(ui, fist ? ["DUEL", "LATER"] : ["JOIN", "CANCEL"], y + 46, 0);
    const span = Math.max(0.001, n.until - n.since);
    const bw = NOTICE_W - 20;
    D.rect(ui, T.LINE, [x + 10, y + NOTICE_H - 6, bw, 2]);
    D.rect(ui, T.PINK, [x + 10, y + NOTICE_H - 6, pyround(bw * Math.max(0, n.until - now) / span), 2]);
  }
  MMV.draw_notice = draw_notice;

  // mmview.draw_message: the screen before the room has no draw_top, so the
  // notice is the slot's bar here (warn_of); elsewhere it comes through the
  // slot's queue (view.js draw_slot); seen here, it does not come back there.
  function draw_message(mm, ui, now) {
    const msg = mm.message;
    if (!msg || mm.abs_now > msg[1]) return;
    (mm.slot_seen || (mm.slot_seen = {})).message = msg[0] + "|" + msg[1];
    V.draw_radar_notice(mm, ui, V.warn_of(msg[0]), now);
  }
  MMV.draw_message = draw_message;

  // ── The duel: the DUEL row under the strip and the cards (the swipe) ──
  const SWIPE_WAIT = 2.0, SWIPE_RISE = 0.35, SWIPE_OUT = 0.32;
  const CARD_W = 168, CARD_H = 190, CARD_Y = 24;
  // (mmview.swipe_buttons_at) beside the card; below it on a narrow screen.
  function swipe_buttons_at() {
    if (fl((WW() - CARD_W) / 2) >= 60) return [[34, CARD_Y + fl(CARD_H / 2)], [WW() - 34, CARD_Y + fl(CARD_H / 2)]];
    const y = CARD_Y + CARD_H + 30;
    return [[fl(WW() / 2) - 48, y], [fl(WW() / 2) + 48, y]];
  }
  MMV.SWIPE_RISE = SWIPE_RISE;

  function draw_strip_row(mm, ui, now) {
    const bandY = 70, bandH = 104;
    const focus = mm.strip != null;
    if (focus) {
      const shadow = new Surface(WW(), bandH - 2);
      shadow.fill([T.SPACE[0], T.SPACE[1], T.SPACE[2], 130]);
      ui.blit(shadow, [0, bandY + 1]);
    }
    const blink = ipmod(now * 2.5, 2) === 0;
    if (!focus && blink) V.arrow(ui, fl(WW() / 2), bandY + bandH - 7, [0, 1], T.PINK, 4);
    const y0 = V.STRIP_Y;
    tiny.centered(ui, "ONLINE DUEL", focus ? T.CYAN : T.COMMENT, fl(WW() / 2), y0 + 3);
    if (focus && blink) V.arrow(ui, fl(WW() / 2), y0 - 1, [0, -1], T.PINK, 3);
    const tw = 46, th = 32;
    const x = fl((WW() - tw) / 2), y = y0 + 10;
    if (focus) {
      V.tile_frame(ui, [x, y, tw, th], true, now);
      D.rect(ui, T.PINK, [x, y, tw, th], 2);
    } else {
      W.block(ui, [x, y, tw, th], T.BG, null);
      D.rect(ui, T.LINE, [x, y, tw, th], 1);
    }
    const gloves = icon("gloves_tile");
    if (gloves) ui.blit(gloves, [x + fl((tw - gloves.w) / 2), y + fl((th - gloves.h) / 2)]);
    const page = (mm.ribbon_page() || {}).page || "";
    const n = mm.looking_count(page);
    tiny.centered(ui, n ? n + " LOOKING" : "NOBODY LOOKING", n ? T.GREEN : T.COMMENT, fl(WW() / 2), y + th + 3);
    if (focus) {
      const k = Math.min(1, Math.max(0, ((mm.abs_now || 0) - mm.strip_at) / SWIPE_WAIT));
      D.rect(ui, T.LINE, [x, y + th + 10, tw, 2]);
      D.rect(ui, T.PINK, [x, y + th + 10, pyround(tw * k), 2]);
    }
  }
  MMV.draw_strip_row = draw_strip_row;

  function swipe_card(mm, card, now) {
    const s = new Surface(CARD_W + 2, CARD_H + 2);
    W.block(s, [0, 0, CARD_W, CARD_H], T.BG_DEEP, T.PURPLE);
    const g = mm.swipe_game(card);
    const art_h = 104;
    const shot = real(g) ? V.picture(mm, g, CARD_W - 4, art_h) : null;
    if (shot) V.blit_center(s, shot, 2, 2, CARD_W - 4, art_h);
    else s.fill(T.BG, [2, 2, CARD_W - 4, art_h]);
    const logo = real(g) ? V.image(mm, V.media(mm, g, "logo"), CARD_W - 40, 26, "fit") : null;
    const wants = card.wants;
    if (logo) V.blit_center(s, logo, 2, wants ? 18 : 6, CARD_W - 4, 26);
    if (wants) {
      s.fill(T.PINK, [2, 2, CARD_W - 4, 13]);
      const gl = icon("gloves_10");
      const label = "WANTS A DUEL";
      let lx = fl((CARD_W - W.width(label) - (gl ? gl.w + 4 : 0)) / 2);
      if (gl) { s.blit(gl, [lx, 2 + fl((13 - gl.h) / 2)]); lx += gl.w + 4; }
      W.text(s, label, T.BG_DEEP, lx, 5);
    }
    const nick = String(card.nick || "?").toUpperCase();
    const scale = W.width(nick) * 2 + W.width("#" + (card.tag || "")) <= CARD_W - 12 ? 2 : 1;
    const big = W.big(nick, scale, [T.FG]);
    const ny = art_h - big.h - 2;
    s.blit(W.big(nick, scale, [T.PURPLE]), [8 + 1, ny + 1]);
    s.blit(big, [8, ny]);
    W.text(s, "#" + (card.tag || ""), fade(T.CYAN, T.BG_DEEP, 0.4), 8 + big.w + 2, ny + big.h - 8);
    const y = art_h + 10;
    const wifi = card.conn === "wifi";
    const img = icon(wifi ? "wifi_10" : "cable_10");
    if (img) s.blit(img, [8, y]);
    W.text(s, wifi ? "WI-FI" : "CABLE", T.GREEN, 22, y + 1);
    const rtt = card.rtt;
    const ms = ping_text(rtt);
    W.text(s, ms, ping_color(rtt), CARD_W - 8, y + 1, true);
    const bars = Number.isInteger(rtt) ? ping_icon(rtt) : null;
    if (bars) s.blit(bars, [CARD_W - 10 - W.width(ms) - bars.w, y]);
    [["IN THIS GAME", card.record || {}], ["IN ALL", card.all || {}]].forEach(([label, rec], i) => {
      const ry = y + 18 + i * 28;
      W.text(s, label, T.COMMENT, 8, ry);
      if (i === 0 && card.ft != null) W.text(s, ft_label(card.ft), T.CYAN, CARD_W - 8, ry, true);
      draw_record(s, 8, ry + 12, rec.matches || 0, rec.wins || 0, rec.losses || 0, rec.matches ? T.FG : T.COMMENT);
    });
    if (card.new) {
      const nw = W.width("NEW") + 6;
      const ny0 = wants ? 17 : 4;
      s.fill(T.PURPLE, [CARD_W - nw - 3, ny0 + 1, nw, 11]);
      s.fill(T.GREEN, [CARD_W - nw - 4, ny0, nw, 11]);
      W.text(s, "NEW", T.BG_DEEP, CARD_W - nw - 1, ny0 + 2);
    }
    const frame = wants && ipmod(now * 2.5, 2) ? T.YELLOW : T.PINK;
    D.rect(s, frame, [0, 0, CARD_W, CARD_H], wants ? 3 : 2);
    return s;
  }

  function swipe_button(ui, cx, cy, kind, label, color) {
    D.circle(ui, T.PURPLE, [cx + 2, cy + 2], 21);
    D.circle(ui, T.BG_DEEP, [cx, cy], 21);
    D.circle(ui, color, [cx, cy], 21, 2);
    const img = icon(kind === "pass" ? "pass_16" : "gloves_14");
    if (img) ui.blit(img, [cx - fl(img.w / 2), cy - fl(img.h / 2)]);
    const after = kind !== "pass";
    const word = label.replace(/^[<>]+|[<>]+$/g, "");
    const w = W.width(word) + 3 + 4;
    let x = cx - fl(w / 2);
    if (!after) x += tri(ui, x, cy + 26, "left", T.PINK) + 3;
    W.text(ui, word, TEXT_SHADOW, x + 1, cy + 27);
    W.text(ui, word, color, x, cy + 26);
    if (after) tri(ui, x + W.width(word) + 3, cy + 26, "right", T.PINK);
  }

  function draw_swipe(mm, ui, now) {
    const sw = mm.swipe || {};
    const t_abs = mm.abs_now || 0;
    const cards = mm.swipe_cards();
    const layer = new Surface(WW(), HH());
    layer.fill(T.SPACE);
    let top = cards.length ? cards[0] : null;
    const g = top ? mm.swipe_game(top) : null;
    if (real(g)) {
      const bg = V.picture(mm, g, WW(), HH());
      if (bg) { V.blit_center(layer, bg, 0, 0, WW(), HH()); V.dim(layer, 190); }
    }
    const name = name_shadowed((g ? title_of(g) : "ONLINE DUEL").toUpperCase());
    V.ticker(layer, name, Math.max(8, fl((WW() - name.w) / 2)), 8, WW() - 16, now);
    const cx = fl((WW() - CARD_W) / 2);
    for (const k of [2, 1]) {
      if (cards.length > k) {
        W.block(layer, [cx + 3 * k, CARD_Y + 3 * k, CARD_W, CARD_H], T.BG_DEEP, null);
        D.rect(layer, T.LINE, [cx + 3 * k, CARD_Y + 3 * k, CARD_W, CARD_H], 1);
      }
    }
    if (top) {
      top = Object.assign({}, top, { new: !mm.card_seen(top) });
      layer.blit(swipe_card(mm, top, now), [cx, CARD_Y]);
    }
    const out = sw.out;
    if (top || out) {
      const [[lx, ly], [rx, ry]] = swipe_buttons_at();
      swipe_button(layer, lx, ly, "pass", "<PASS", T.RED);
      swipe_button(layer, rx, ry, "duel", "DUEL>", T.GREEN);
    } else {
      W.centered(layer, "NOBODY LOOKING", T.FG, 100);
      W.centered(layer, "FOR A DUEL HERE NOW", T.COMMENT, 114);
    }
    if (out) {
      const step = Math.min(8, fl(Math.max(0, t_abs - out.at) / SWIPE_OUT * 8));
      let card = swipe_card(mm, out.card, now);
      const d = out.dir;
      const [stampText, stampColor] = d > 0 ? ["DUEL", T.GREEN] : ["PASS", T.RED];
      const stamp = W.big(stampText, 2, [stampColor]);
      const sx = fl((CARD_W - stamp.w) / 2), sy = 40;
      D.rect(card, stampColor, [sx - 6, sy - 6, stamp.w + 12, stamp.h + 12], 2);
      card.blit(stamp, [sx, sy]);
      card = transform.rotate(card, -d * 3 * step);
      layer.blit(card, [cx + d * 24 * step - fl((card.w - CARD_W) / 2), CARD_Y + 2 * step]);
    }
    if (sw.info && top) draw_profile(mm, layer, top, now);
    else {
      const items = top ? [["down", "PROFILE", false], ["up", "GAMES", false]] : [["up", "GAMES", false]];
      hint_line(layer, items, fl(WW() / 2), HH() - 9, T.COMMENT, true);
    }
    const k = Math.min(1, Math.max(0, (t_abs - (sw.since == null ? t_abs : sw.since)) / SWIPE_RISE));
    const dy = fl(pyround((1 - k) * HH()) / 8) * 8;
    const under = mm.swipe_under;              // (the list of games, still underneath: mm.js keeps it)
    if (dy && under) ui.blit(under, [0, 0]);
    else ui.fill(T.SPACE);
    ui.blit(layer, [0, dy]);
  }

  // (mmview.NARROW_CARD) a narrower card (the vertical monitor) stacks what went side by side.
  const NARROW_CARD = 280;

  // (mmview.history_logos) 4 in a row, or 2x2 on a narrow card; returns the extra height.
  function history_logos(mm, ui, games, px, y, pw, t, small) {
    const cols = pw >= NARROW_CARD ? 4 : 2;
    const lw = fl((pw - 20 - (cols - 1) * 6) / cols);
    games.forEach((gid, i) => {
      const bx = px + 10 + (i % cols) * (lw + 6), by = y + fl(i / cols) * 32;
      D.rect(ui, T.LINE, [bx, by, lw, 26], 1);
      const g = mm.page_ids().get(gid);
      const logo = g ? V.image(mm, V.media(mm, g, "logo"), lw - 6, 22, "fit") : null;
      if (logo) V.blit_center(ui, logo, bx + 3, by + 2, lw - 6, 22);
      else if (small) W.text(ui, V.fit((mm.game_title(gid) || gid).toUpperCase(), lw - 6), T.FG, bx + 3, by + 9);
      else V.ticker(ui, V.text_img(short_title(mm, gid), T.FG), bx + 3, by + 9, lw - 6, t);
    });
    return games.length ? 32 * fl((games.length - 1) / cols) : 0;
  }

  function draw_profile(mm, ui, card) {
    const px = 12, py = 12, pw = WW() - 24, ph = HH() - 24;
    V.card(ui, [px, py, pw, ph]);
    const nick = String(card.nick || "?").toUpperCase();
    const big = W.big(nick, 2, [T.FG]);
    ui.blit(W.big(nick, 2, [T.PURPLE]), [px + 11, py + 11]);
    ui.blit(big, [px + 10, py + 10]);
    W.text(ui, "#" + (card.tag || ""), T.CYAN, px + 12 + big.w, py + 18);
    const rtt = card.rtt;
    const right = px + pw - 10;
    const ms = ping_text(rtt);
    W.text(ui, ms, ping_color(rtt), right, py + 14, true);
    const bars = Number.isInteger(rtt) ? ping_icon(rtt) : null;
    if (bars) ui.blit(bars, [right - W.width(ms) - 2 - bars.w, py + 13]);
    let y = py + 38;
    W.text(ui, "PLAYS ONLINE", T.COMMENT, px + 10, y);
    y += 12;
    const games = (card.history || []).slice(0, 4);
    y += history_logos(mm, ui, games, px, y, pw, 0, true);
    if (!games.length) W.text(ui, "NOTHING YET", T.COMMENT, px + 10, y + 9);
    y += 40;
    W.text(ui, "AGAINST YOU", T.COMMENT, px + 10, y);
    const [mine, theirs] = (card.vs || [0, 0]).concat([0, 0]).slice(0, 2);
    let x = px + 10;
    x += W.text(ui, "YOU", T.PINK, x, y + 12) + 8;
    x += W.text(ui, mine + " - " + theirs, T.FG, x, y + 12) + 8;
    W.text(ui, nick, T.YELLOW, x, y + 12);
    y += 32;
    W.text(ui, "MATCHES ONLINE", T.COMMENT, px + 10, y);
    W.text(ui, String((card.all || {}).matches || 0), T.FG, px + 10, y + 12);
    hint_line(ui, [["up", "CARD", false], ["left", "PASS", false], ["right", "DUEL", true]], fl(WW() / 2), py + ph - 16, T.COMMENT);
  }

  // ── A lobby player's menu and profile ──
  const profileIcons = new Map();
  function profile_icon(size) {
    let img = profileIcons.get(size);
    if (!img) {
      const k = Math.max(1, fl(size / 16));
      img = new Surface(16 * k, 16 * k);
      for (const [x, y, w, h, c] of [[1, 3, 14, 11, T.CYAN], [2, 4, 12, 9, T.BG_DEEP], [4, 5, 3, 3, T.YELLOW],
        [3, 9, 5, 3, T.PINK], [9, 6, 4, 1, T.FG], [9, 8, 3, 1, T.COMMENT], [9, 10, 4, 1, T.COMMENT], [5, 2, 6, 2, T.PURPLE]]) {
        img.fill(c, [x * k, y * k, w * k, h * k]);
      }
      profileIcons.set(size, img);
    }
    return img;
  }

  function short_title(mm, gid) {
    const title = mm.game_title(gid) || String(gid || "");
    return title.split("(")[0].split(":")[0].trim().toUpperCase();
  }

  function player_head(mm, ui, p, px, py, pw) {
    const nick = String(p.nick || "?").toUpperCase();
    ui.blit(W.big(nick, 2, [T.PURPLE]), [px + 11, py + 9]);
    const big = W.big(nick, 2, [T.FG]);
    ui.blit(big, [px + 10, py + 8]);
    const outside = !!p.outside;
    if (!outside) W.text(ui, "#" + (p.tag || ""), T.CYAN, px + 12 + big.w, py + 16);
    const right = px + pw - 10;
    const rtt = p.rtt;
    let x = right;
    if (Number.isInteger(rtt)) {
      const ms = rtt + "MS";
      W.text(ui, ms, ping_color(rtt), right, py + 12, true);
      x -= W.width(ms) + 2;
      const bars = ping_icon(rtt);
      if (bars) { x -= bars.w; ui.blit(bars, [x, py + 11]); }
    }
    const conn = icon(outside ? "online_10" : p.conn === "wifi" ? "wifi_10" : "cable_10");
    if (conn) ui.blit(conn, [x - conn.w - 4, py + 11]);
    const st = p.state || "idle";
    const game = p.game || mm.lobby_id;
    const doing = { playing: "PLAYING ", party: "IN A PARTY OF ", download: "GETTING ", looking: "LOOKING IN ",
                    outside: "WAITING IN " }[st] || "IDLE IN ";
    let tx = px + 10;
    tx += W.text(ui, doing, T.COMMENT, tx, py + 32);
    V.ticker(ui, V.text_img(short_title(mm, game), T.CYAN), tx, py + 32, right - tx, mm.abs_now || 0);
  }

  function draw_player(mm, ui, t) {
    if ((mm.ov || {}).page === "profile") { draw_player_profile(mm, ui, t); return; }
    const ov = mm.ov;
    const p = ov.who;
    const tiles = ov.tiles;
    const sel = ((ov.sel % tiles.length) + tiles.length) % tiles.length;
    const size = 44, gap = 8, pw = 232, ph = 150;
    const px = fl((WW() - pw) / 2), py = fl((HH() - ph) / 2);
    V.card(ui, [px, py, pw, ph]);
    player_head(mm, ui, p, px, py, pw);
    const n = tiles.length;
    const tx0 = px + fl((pw - (n * size + (n - 1) * gap)) / 2);
    const ty = py + 50;
    tiles.forEach((tile, i) => {
      const x = tx0 + i * (size + gap), on = i === sel;
      V.tile_frame(ui, [x, ty, size, size], on, t);
      D.rect(ui, on ? T.PINK : T.LINE, [x, ty, size, size], on ? 2 : 1);
      const img = tile.kind === "join" ? icon("online_32") : profile_icon(32);
      if (img) ui.blit(img, [x + fl((size - img.w) / 2), ty + fl((size - img.h) / 2)]);
    });
    const tile = tiles[sel];
    W.text(ui, tile.label, T.YELLOW, px + fl((pw - W.width(tile.label)) / 2), ty + size + 8);
    V.draw_hint(ui, tile.hint, px + 8, ty + size + 19, pw - 16, t, 1, T.COMMENT, true);
  }

  function draw_player_profile(mm, ui, t) {
    const ov = mm.ov;
    const card = ov.card;
    const p = Object.assign({}, ov.who);
    for (const k of ["rtt", "conn"]) if (card && k in card) p[k] = card[k];
    const px = 12, py = 12, pw = WW() - 24, ph = HH() - 24;
    V.card(ui, [px, py, pw, ph]);
    player_head(mm, ui, p, px, py, pw);
    const right = px + pw - 10;
    W.button(ui, "BACK", fl(WW() / 2), py + ph - 28, true, 88, "return");
    if (card == null) { V.hourglass(ui, t, px + pw - 14, py + ph - 18); return; }
    let y = py + 48;
    D.line(ui, T.LINE, [px + 10, y], [right, y]);
    y += 6;
    W.text(ui, "PLAYS ONLINE", T.COMMENT, px + 10, y);
    y += 11;
    const games = (card.history || []).filter(g => typeof g === "string").slice(0, 4);
    y += history_logos(mm, ui, games, px, y, pw, t, false);
    if (!games.length) W.text(ui, "NOTHING YET", T.COMMENT, px + 10, y + 9);
    y += 34;
    const narrow = pw < NARROW_CARD;
    const half = fl((pw - 30) / 2);
    [["IN THIS GAME", card.record || {}], ["IN ALL GAMES", card.all || {}]].forEach(([label, rec], k) => {
      const [x, yk] = narrow ? [px + 10, y + k * 40] : [px + 10 + k * (half + 10), y];
      W.text(ui, label, T.COMMENT, x, yk);
      let x2 = x + W.text(ui, String(rec.matches || 0), T.FG, x, yk + 12);
      W.text(ui, " MATCHES", T.COMMENT, x2, yk + 12);
      x2 = x + W.text(ui, (rec.wins || 0) + " WON", T.GREEN, x, yk + 24) + 10;
      W.text(ui, (rec.losses || 0) + " LOST", T.RED, x2, yk + 24);
    });
    y += narrow ? 82 : 42;
    D.line(ui, T.LINE, [px + 10, y], [right, y]);
    y += 6;
    W.text(ui, "AGAINST YOU", T.COMMENT, px + 10, y);
    const [mine, theirs] = (card.vs || [0, 0]).concat([0, 0]).slice(0, 2);
    let parts, total;
    for (const scale of [2, 1]) {
      parts = [W.big("YOU", scale, [T.PINK]), W.big(mine + " - " + theirs, scale, [T.FG]),
        W.big(String(p.nick || "?").toUpperCase(), scale, [T.YELLOW])];
      total = parts.reduce((a, i) => a + i.w, 0) + 20;
      if (total <= pw - 20) break;
    }
    let x = px + fl((pw - total) / 2);
    for (const img of parts) { ui.blit(img, [x, y + 12]); x += img.w + 10; }
  }

  function shadowed(ui, text, color, cx, y, scale) {
    if (scale > 1) {
      const img = W.big(text, scale, [color]), sh = W.big(text, scale, [TEXT_SHADOW]);
      const x = cx - fl(img.w / 2);
      ui.blit(sh, [x + fl(scale / 2) + 1, y + fl(scale / 2) + 1]);
      ui.blit(img, [x, y]);
      return;
    }
    const x = cx - fl(W.width(text) / 2);
    W.text(ui, text, TEXT_SHADOW, x + 1, y + 1);
    W.text(ui, text, color, x, y);
  }

  const DUEL_DY = () => fl((HH() - 202 - 8) / 2);

  function draw_duel(mm, back, now) {
    const d = mm.duel;
    const me = mm.me_id();
    const you = [d.p1, d.p2].map(p => Object.assign({}, p || {}, { you: (p || {}).id === me }));
    const foot = d.ft === 0 ? "FREE PLAY" : ft_label(d.ft);
    versus(mm, back, now - d.since, "DUEL!", you[0], you[1], d.game, foot, now);
  }
  MMV.draw_duel = draw_duel;

  // The big screen's background: impact lines drawn again IMPACT_FPS times a
  // second from Python's random.Random(int(since * IMPACT_FPS)): the same
  // Mersenne Twister, so the same lines as pygame.
  const IMPACT_FPS = 15, IMPACT_LINES = 46;
  const IMPACT_COLOR = fade(T.PURPLE, T.SPACE, 0.25);

  const PyRandom = root.T.PyRandom;
  MMV.PyRandom = PyRandom;

  function impact_lines(back, since, cx, cy) {
    back.fill(T.SPACE);
    const r = PyRandom(Math.trunc(since * IMPACT_FPS));
    const far = WW() + HH();
    for (let i = 0; i < IMPACT_LINES; i++) {
      const a = r.uniform(0, 2 * Math.PI);
      const r0 = r.uniform(110, 160);
      const w = r.uniform(0.012, 0.03);
      D.polygon(back, IMPACT_COLOR, [
        [cx + Math.cos(a) * r0, cy + Math.sin(a) * r0],
        [cx + Math.cos(a - w) * far, cy + Math.sin(a - w) * far],
        [cx + Math.cos(a + w) * far, cy + Math.sin(a + w) * far]]);
    }
  }

  function versus(mm, back, since, title, p1, p2, gid, foot, now) {
    now = now || 0;
    const touch = BUMP_IN.length * BUMP_STEP;
    const dy = DUEL_DY();
    impact_lines(back, since, fl(WW() / 2), BUMP_Y + dy);
    const top = new Surface(WW(), HH());
    if (draw_bump(top, since, 1.0, BUMP_Y + dy)) back.fill(BUMP_TINT);
    if (since >= touch + 0.1) shadowed(top, title, T.PINK, fl(WW() / 2), 8 + dy, 3);
    if (since >= touch + 0.3) {
      for (const [cx, p] of [[fl(WW() / 4), p1], [fl(3 * WW() / 4), p2]]) {
        if (p == null) {
          if (ipmod(now * 2, 2) === 0) shadowed(top, "...", T.COMMENT, cx, 108 + dy);
          continue;
        }
        if (p.you) { shadowed(top, "YOU", T.PINK, cx, 108 + dy); continue; }
        const tag = "#" + (p.tag || "");
        const nick = V.fit(String(p.nick || "?").toUpperCase(), Math.min(150, fl(WW() / 2) - 10) - W.width(tag));
        let x = cx - fl((W.width(nick) + W.width(tag)) / 2);
        for (const [text, color] of [[nick, T.YELLOW], [tag, fade(T.YELLOW, T.SPACE, 0.55)]]) {
          W.text(top, text, TEXT_SHADOW, x + 1, 109 + dy);
          x += W.text(top, text, color, x, 108 + dy);
        }
      }
      const g = gid ? mm.page_ids().get(gid) : null;
      const logo = g ? V.image(mm, V.media(mm, g, "logo"), 170, 44, "fit") : null;
      if (logo) V.blit_center(top, logo, 0, 126 + dy, WW(), 44);
      else {
        // (mmview.versus) in the middle if it fits; if not, running, fading at both ends.
        const name = String(mm.game_title(gid) || "").toUpperCase();
        if (W.width(name) <= WW() - 16) shadowed(top, name, T.CYAN, fl(WW() / 2), 142 + dy);
        else {
          const img = new Surface(W.width(name) + 1, 11);
          W.text(img, name, TEXT_SHADOW, 1, 1);
          W.text(img, name, T.CYAN, 0, 0);
          V.ticker_fade(top, img, 8, 142 + dy, WW() - 16, now || 0);
        }
      }
      shadowed(top, foot, T.CYAN, fl(WW() / 2), 186 + dy, 2);
    }
    back.blit(top, [0, 0]);
  }

  const KNOCK_BAR = 160;
  function draw_go(mm, ui, room) {
    const now = mm.abs_now || 0;
    const st = mm.straight;
    const gid = (room.game && mm.gid_of(room.game)) || (mm.party_row || {}).id;
    const host = room.host || Object.assign({}, mm.pending_host || {}, { you: false });
    const dy = DUEL_DY();
    if (room.status === "knocking") {
      ui.fill(T.SPACE);
      const y = dy + 40;
      shadowed(ui, "WAITING FOR", T.CYAN, fl(WW() / 2), y, 2);
      const tag = "#" + (host.tag || "");
      const nick = V.fit(String(host.nick || "?").toUpperCase(), WW() - 40 - W.width(tag));
      let x = fl((WW() - W.width(nick) - W.width(tag)) / 2);
      for (const [text, color] of [[nick, T.YELLOW], [tag, fade(T.YELLOW, T.SPACE, 0.55)]]) {
        W.text(ui, text, TEXT_SHADOW, x + 1, y + 29);
        x += W.text(ui, text, color, x, y + 28);
      }
      shadowed(ui, "TO ACCEPT", T.CYAN, fl(WW() / 2), y + 46, 2);
      const bx = fl((WW() - KNOCK_BAR) / 2), by = y + 80;
      D.rect(ui, T.LINE, [bx - 2, by - 2, KNOCK_BAR + 4, 8], 1);
      ui.fill(T.CYAN, [bx, by, pyround(KNOCK_BAR * (room.knock || 0)), 4]);
      hint_center(ui, by + 16, [["b2", "CANCEL"]]);
      return;
    }
    const duel = st.ft != null || room.ft != null;
    const ft = room.ft != null ? room.ft : st.ft;
    const me = { you: true };
    const others = room.rows.filter(r => r.kind === "slot" && !r.free && !r.you).map(r => r.player);
    let left, right;
    if (host.you || !host.nick) { left = me; right = others.length ? others[0] : null; }
    else { left = host; right = me; }
    let title, foot;
    if (duel) { title = "DUEL!"; foot = ft === 0 ? "FREE PLAY" : ft_label(ft); }
    else { title = "PARTY!"; foot = room.count + "/" + room.capacity + " PLAYERS"; }
    versus(mm, ui, now - st.since, title, left, right, gid, foot, now);
    const mineRow = room.rows.find(r => r.kind === "slot" && r.you);
    const mine = mineRow ? mineRow.number : null;
    if (Number.isInteger(mine) && mine > 1 && now - st.since >= BUMP_IN.length * BUMP_STEP + 0.3) {
      shadowed(ui, "YOU ARE P" + mine + ": PLAY WITH YOUR P1 CONTROLS", T.COMMENT, fl(WW() / 2), 186 + dy + 22);
    }
    if (room.status === "start") hint_center(ui, HH() - V.HINT_H - 8, [["b1", "PLAY"]]);
  }

  function draw_early(mm, ui, now) {
    const st = mm.go_seen;
    const ft = st.ft;
    const title = ft != null ? "DUEL!" : "PARTY!";
    const foot = ft != null ? (ft === 0 ? "FREE PLAY" : ft_label(ft)) : "";
    versus(mm, ui, now - st.since, title, { you: true }, null, st.gid, foot, now);
    if (now - st.since >= BUMP_IN.length * BUMP_STEP + 0.3) {
      shadowed(ui, mm.early_status(), T.COMMENT, fl(WW() / 2), 186 + DUEL_DY() + 22);
    }
  }
  MMV.draw_early = draw_early;

  function hint_center(ui, y, items) {
    const w = items.reduce((a, [, label]) => a + 2 * 7 + 16 + W.width(label) + 8, 0) + 6 * (items.length - 1);
    V.button_hint(ui, fl((WW() - w) / 2), y, items);
  }

  const VERDICT = { win: ["YOU WIN!", T.GREEN], lose: ["YOU LOSE", T.RED], draw: ["DRAW", T.YELLOW], none: ["NO RESULT", T.COMMENT] };
  const COUNTED = { wait: ["COUNTING...", T.COMMENT], counted: ["COUNTED IN YOUR RECORD", T.GREEN],
    partial: ["NOT ALL COUNTED: THE CABINETS DISAGREE", T.ORANGE], none: ["NOTHING TO COUNT", T.COMMENT],
    builds: ["NOT COUNTED: NOT THE SAME EMULATOR", T.ORANGE], desync: ["NOT COUNTED: THE GAMES LOST SYNC", T.ORANGE],
    cap: ["TODAY'S LIMIT WITH THIS PLAYER", T.ORANGE], they_left: ["THEY LEFT: THE WIN IS YOURS", T.GREEN],
    you_left: ["YOU LEFT: COUNTED AS A LOSS", T.RED] };

  const WIN_HORIZON = 60, WIN_SPEED = 0.8;
  function win_grid(ui, rect, now) {
    const [x0, y0, w, h] = rect;
    const hz = y0 + WIN_HORIZON;
    const old = ui.push_clip([x0, y0, w, h]);
    for (let i = -12; i < 13; i++) D.line(ui, fade(T.PINK, T.BG_DEEP, 0.35), [x0 + fl(w / 2) + i * 6, hz], [x0 + fl(w / 2) + i * 60, y0 + h]);
    const k = ((now * WIN_SPEED) % 1 + 1) % 1;
    for (let j = 0; j < 8; j++) {
      const z = (j + k) / 8;
      const y = hz + Math.trunc(z * z * (y0 + h - hz));
      D.line(ui, fade(T.PINK, T.BG_DEEP, 0.15 + 0.3 * z), [x0, y], [x0 + w, y]);
    }
    D.line(ui, fade(T.CYAN, T.BG_DEEP, 0.5), [x0, hz], [x0 + w, hz]);
    ui.pop_clip(old);
  }

  function draw_result(mm, ui, now) {
    const v = mm.outcome_view();
    const g = v.game;
    art_base(mm, ui, g, g ? title_of(g) : "DUEL", now);
    const cx0 = 14, cy0 = 28, cw = WW() - 28;
    const narrow = cw < NARROW_CARD, extra = narrow ? 24 : 0;
    const ch = 146 + extra;
    V.card(ui, [cx0, cy0, cw, ch]);
    if (v.verdict === "win") win_grid(ui, [cx0 + 2, cy0 + 2, cw - 4, ch - 4], now);
    let head = "DUEL " + (v.ft === 0 ? "FREE PLAY" : ft_label(v.ft));
    if (v.series) head += "  SERIES " + v.series[0] + "-" + v.series[1];
    shadowed(ui, head, T.CYAN, fl(WW() / 2), cy0 + 7);
    let [text, color] = VERDICT[v.verdict];
    shadowed(ui, text, color, fl(WW() / 2), cy0 + 20, 3);
    const [mine, theirs] = v.score;
    const rival = v.rival || {};
    const half = narrow ? 56 : 72;
    const left = fl(WW() / 2) - half, right = fl(WW() / 2) + half;
    shadowed(ui, "YOU", T.PINK, left, cy0 + 58);
    const tag = rival.tag ? "#" + rival.tag : "";
    let nick = String(rival.nick || "?").toUpperCase();
    if (narrow) nick = V.fit(nick, 2 * (WW() - right) - 8 - W.width(tag));
    let x = right - fl((W.width(nick) + W.width(tag)) / 2);
    for (const [t, c] of [[nick, T.YELLOW], [tag, fade(T.YELLOW, T.BG_DEEP, 0.55)]]) {
      W.text(ui, t, TEXT_SHADOW, x + 1, cy0 + 59);
      x += W.text(ui, t, c, x, cy0 + 58);
    }
    const win = v.verdict === "win" || v.verdict === "lose";
    shadowed(ui, String(mine), win && v.verdict === "win" ? color : T.FG, left, cy0 + 72, 4);
    shadowed(ui, String(theirs), win && v.verdict === "lose" ? color : T.FG, right, cy0 + 72, 4);
    shadowed(ui, "VS", T.COMMENT, fl(WW() / 2), cy0 + 84);
    if (v.them && !v.me) {
      if (ipmod(now * 2.5, 2) === 0) shadowed(ui, "WANTS A REMATCH", T.PINK, narrow ? fl(WW() / 2) : right, cy0 + 108);
    } else if (v.me) {
      shadowed(ui, "REMATCH ASKED", T.CYAN, narrow ? fl(WW() / 2) : left, cy0 + 108);
      shadowed(ui, "WAITING...", T.COMMENT, narrow ? fl(WW() / 2) : right, cy0 + (narrow ? 120 : 108));
    }
    let scolor;
    [text, scolor] = COUNTED[v.counted];
    if (v.counted === "wait" && ipmod(now * 2, 2)) scolor = fade(scolor, T.BG_DEEP, 0.5);
    const lines = wrap(text, cw - 24), up = 10 * (lines.length - 1);
    const pw = Math.max(...lines.map(l => W.width(l))) + 16;
    const pill = [fl((WW() - pw) / 2), cy0 + ch - 22 - up, pw, 14 + up];
    ui.fill(T.SPACE, pill);
    D.rect(ui, scolor, pill, 1);
    lines.forEach((line, i) => W.text(ui, line, scolor, fl((WW() - W.width(line)) / 2), cy0 + ch - 19 - up + 10 * i));
    if (v.report_text) {
      shadowed(ui, v.report_text, v.reported === "sent" ? T.GREEN : v.reported === "wait" ? T.COMMENT : T.ORANGE,
        fl(WW() / 2), cy0 + ch + 5);
    }
    const report = v.reported ? "REPORTED" : "REPORT";
    flat_tiles(ui, [["retry", T.GREEN, "REMATCH"], ["back", T.PINK, "BACK"], ["report", T.ORANGE, report]], v.sel, 190 + extra, now, 30, 14);
  }

  const REPORT_W = 220, REPORT_H = 120;
  const REPORT_REASONS = [["cheat", "CHEATING"], ["quit", "LEFT ON PURPOSE"], ["name", "OFFENSIVE NAME"]];
  function draw_report(mm, ui) {
    const who = (mm.ov || {}).who || {};
    const px = fl((WW() - REPORT_W) / 2), py = fl((HH() - REPORT_H) / 2);
    V.card(ui, [px, py, REPORT_W, REPORT_H]);
    const nick = String(who.nick || "?").toUpperCase(), tag = who.tag ? "#" + who.tag : "";
    let x = fl((WW() - W.width("REPORT ") - W.width(nick) - W.width(tag)) / 2);
    for (const [t, c] of [["REPORT ", T.YELLOW], [nick, T.FG], [tag, fade(T.FG, T.BG_DEEP, 0.55)]]) x += W.text(ui, t, c, x, py + 10);
    REPORT_REASONS.forEach(([, label], i) => W.button(ui, label, fl(WW() / 2), py + 26 + i * 24, ((mm.ov || {}).sel || 0) === i, 180));
    const hint = "THE ADMIN READS EVERY REPORT";
    tiny.text(ui, hint, T.COMMENT, fl((WW() - tiny.width(hint)) / 2), py + REPORT_H - 14);
  }

  function draw_restore(mm, ui) {
    ui.fill(T.SPACE);
    draw_title(mm, ui);
    const pw = Math.min(280, WW() - 16);
    let lines = ["TYPE ITS PIN AND THIS CABINET", "IS THE SAME PLAYER AGAIN:", "THE NAME, THE TAG AND THE RECORD."];
    if (lines.some(l => W.width(l) > pw - 16)) lines = wrap(lines.join(" "), pw - 16);
    const heads = W.width("YOUR ONLINE ID") * 2 <= pw - 16 ? ["YOUR ONLINE ID"] : ["YOUR", "ONLINE ID"];
    const stacked = 2 * 116 + 8 > pw - 16;
    const top = 22 * (heads.length - 1);
    const ph = 132 + top + 12 * (lines.length - 3) + (stacked ? 28 : 0);
    const px = fl((WW() - pw) / 2), py = 52;
    V.card(ui, [px, py, pw, ph]);
    heads.forEach((head, i) => shadowed(ui, head, T.YELLOW, fl(WW() / 2), py + 12 + 22 * i, 2));
    shadowed(ui, "IS IN THE CLOUD BACKUP", T.YELLOW, fl(WW() / 2), py + 34 + top);
    lines.forEach((line, i) => W.centered(ui, line, T.FG, py + 54 + top + 12 * i));
    [["TYPE THE PIN", "ok"], ["NEW ID", "cancel"]].forEach(([label, ic], i) => {
      const [bx, by] = stacked ? [fl(WW() / 2), py + ph - 54 + 28 * i] : [fl(WW() / 2) + (124 * i - 62), py + ph - 26];
      W.button(ui, label, bx, by, mm.restore_sel === i, 116, ic);
    });
  }

  const SCREENS = { checking: draw_checking, loading: draw_checking, offline: draw_offline, updating: draw_updating,
    updated: draw_updated, lobby: draw_lobby, room: draw_room, transfer: draw_transfer, swipe: draw_swipe,
    result: draw_result, restore: draw_restore };
  const OVERLAYS = { leave: draw_leave, knock: draw_knock, ft: draw_ft, report: draw_report, player: draw_player };
  MMV.OVERLAYS = OVERLAYS;
  MMV.SCREENS = SCREENS;

  // A frame of the screens from here (mmview.draw): the background, the
  // screen, what the frontend puts on top (draw_top), the questions and the 3 2 1.
  MMV.draw = function (mm, now) {
    const back = mm.back;
    const t = now - mm.start;
    mm.bg.draw(back, t);
    mm.abs_now = now;
    mm.video_ok = false;
    const ui = mm.ui;
    ui.fill([0, 0, 0, 0]);
    const intro = mm.intro;
    let waiting = null;
    if (intro) {
      if (!intro.style) intro.style = "doors";
      if (now < intro.start) waiting = intro.old;
      else if (now - intro.start >= V.INTRO) mm.intro = null;
      else V.leave(back, mm);
    }
    SCREENS[mm.screen](mm, ui, t);
    if (mm.card && mm.screen === "lobby") draw_card(mm, ui, t);
    if (waiting && !mm.shot) back.blit(waiting, [0, 0]);
    else back.blit(ui, [0, 0]);
    mm.last_screen = mm.keep_screen ? mm.keep_screen(back) : null;
    V.draw_top(mm, back, now, t);
    if (OVERLAYS[mm.overlay]) {
      const top = new Surface(WW(), HH());
      OVERLAYS[mm.overlay](mm, top, t);
      back.blit(top, [0, 0]);
    }
    if (mm.screen === "room") {
      const room = mm.room_view();
      if (room.status === "starting") draw_countdown(mm, back, room);
    }
  };

  root.MMV = MMV;
})(this);
