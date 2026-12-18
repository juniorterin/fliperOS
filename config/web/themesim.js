/*
 * The theme simulator (themesim.html). Three columns:
 *
 *   states   switches for everything a theme can be asked to show (the games
 *            are made up by themesim-data.js) and buttons for the events
 *            FliperOS sends (its own screens, notices, music, coins...)
 *   preview  the theme's own page in a frame, at the cabinet's addresses
 *            (/theme/ID/..., /sdk/fliperos.js), scaled like the tube; hover
 *            names each part, click writes a CSS rule for it
 *   code     the theme's text files in CodeMirror (codemirror.js): CSS shows
 *            at once in the page; HTML, JavaScript and JSON reload it. CSS
 *            completion knows the page's own ids and classes, JavaScript
 *            completion the SDK; colour squares, and warnings for what the
 *            cabinet's browser (Chromium 87) does not know
 *
 * Security: the theme's page runs in a sandboxed frame (sandbox="allow-scripts":
 * an empty origin of its own, no cookie, no network: the panel serves it with
 * connect-src blob: data:) at /simview/KEY/theme/ID/..., KEY asked here with
 * the login. It never reaches this page or the panel: the made-up cabinet
 * inside it (gui/sdk/sim/cabinet.js) and this page talk only by postMessage.
 *
 * The changes are drafts: the panel serves them in place of the theme's files
 * (/api/themesim/draft) and this browser keeps them (localStorage) until
 * "Save on the cabinet" writes them to the theme (a theme that came with
 * FliperOS is copied to ~/themes first). "Download .zip" makes the
 * NAME.fliperos-theme.zip with them.
 */
(function () {
  "use strict";
  const sim = window.FliperOSSim;
  const $ = id => document.getElementById(id);
  const h = (tag, attrs, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === "class") e.className = v;
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
      else if (v != null && v !== false) e.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat(Infinity)) if (kid != null && kid !== "") e.append(kid);
    return e;
  };
  const post = (url, body, type) => fetch(url, { method: "POST", headers: Object.assign({ "X-FliperOS": "1" }, type ? { "Content-Type": type } : {}), body });

  // ── Words ─────────────────────────────────────────────────────────

  const TEXT = {
    en: {
      title: "Theme simulator", base: "Theme", save: "Save on the cabinet", zip: "Download .zip",
      edit: "Editor", ref: "Elements", files: "Files", pick_hint: "Hover the screen to see what each part is called; click to write a CSS rule for it.",
      g_screen: "Screen", g_games: "The games", g_list: "The list", g_net: "Other cabinets", g_media: "Physical media",
      g_coin: "Commercial mode", g_keys: "Buttons", g_flow: "FliperOS screens", g_fx: "Events",
      monitor: "Monitor", horizontal: "Horizontal", vertical: "Vertical", wide: "LED 16:9", zoom: "Zoom", crt: "Scanlines", reload: "Reload the page",
      target: "Change", all: "Every game", picture: "Picture", snap: "Yes", none: "None", broken: "Broken file",
      logo: "Logo", video: "Video", text: "Text", long: "Long", short: "Short", data: "Data (year, maker, genre)", full: "Yes",
      favourite: "Favourite", recent: "Recent", trophies: "Achievements", some: "Some", all_t: "All", played: "Played",
      games_note: "These switches change the made-up games; the page opens again to read them.",
      recentGroup: "RECENT group", favGroup: "FAVOURITES group", folders: "Group by folder", clones: "Show clones", sysLogo: "Written logos",
      network: "A cabinet on the network", marks: "Link marks", party: "Parties open", drive: "Drive with a disc",
      commercial: "Commercial mode", credit: "Time left", paid: "10 min", nopay: "Insert coin", coin: "Coin",
      k_menu: "Game menu (1)", k_back: "Back (2)", k_fav: "Favourite (4)", k_filter: "Filters (5)", k_view: "View (Start)", k_tab: "Tab menu", k_exit: "Exit (Esc)",
      k_left: "System left", k_right: "System right", k_letter: "Letter mode (hold down 4 s)",
      close: "Close", notice: "Notice", music: "Music", library: "Games changed",
      files_note: "Click a text file to open it. Pictures, fonts, sounds and videos you drop here go into the theme when you save or download it.",
      drop: "Drop pictures, fonts, sounds or videos here (or click)", remove: "Remove", ref_note: "The ids and classes the page has now. Click one to write a CSS rule for it.",
      saved: "Saved: %s", copied: "%s is a theme of FliperOS: it was copied to %s, and saved there.", copy_name: "Name of your copy of %s:",
      failed: "Could not save: %s", unsaved: "%d changed", lint_ok: "No problems", lint_n: "%d problems", login: "Log in to the web panel first.",
      reset: "Throw away the changes", reset_ask: "Throw away your changes to %s?", draft_back: "Your unsaved changes to this theme came back.",
    },
    pt: {
      title: "Simulador de tema", base: "Tema", save: "Gravar no gabinete", zip: "Baixar .zip",
      edit: "Editor", ref: "Elementos", files: "Arquivos", pick_hint: "Passe o mouse na tela para ver o nome de cada parte; clique para escrever uma regra de CSS para ela.",
      g_screen: "Tela", g_games: "Os jogos", g_list: "A lista", g_net: "Outros gabinetes", g_media: "Mídia física",
      g_coin: "Modo comercial", g_keys: "Botões", g_flow: "Telas do FliperOS", g_fx: "Eventos",
      monitor: "Monitor", horizontal: "Horizontal", vertical: "Vertical", wide: "LED 16:9", zoom: "Zoom", crt: "Scanlines", reload: "Recarregar a página",
      target: "Mudar", all: "Todos os jogos", picture: "Foto", snap: "Sim", none: "Sem", broken: "Arquivo quebrado",
      logo: "Logo", video: "Vídeo", text: "Texto", long: "Longo", short: "Curto", data: "Dados (ano, fabricante, gênero)", full: "Sim",
      favourite: "Favorito", recent: "Recente", trophies: "Conquistas", some: "Algumas", all_t: "Todas", played: "Jogado",
      games_note: "Estes interruptores mudam os jogos inventados; a página abre de novo para lê-los.",
      recentGroup: "Grupo RECENT", favGroup: "Grupo FAVOURITES", folders: "Agrupar por pasta", clones: "Mostrar clones", sysLogo: "Logos escritos",
      network: "Um gabinete na rede", marks: "Marcas de link", party: "Partidas abertas", drive: "Leitor com disco",
      commercial: "Modo comercial", credit: "Tempo", paid: "10 min", nopay: "Insira ficha", coin: "Ficha",
      k_menu: "Menu do jogo (1)", k_back: "Voltar (2)", k_fav: "Favorito (4)", k_filter: "Filtros (5)", k_view: "Vista (Start)", k_tab: "Menu Tab", k_exit: "Sair (Esc)",
      k_left: "Sistema à esquerda", k_right: "Sistema à direita", k_letter: "Modo letra (segurar baixo 4 s)",
      close: "Fechar", notice: "Aviso", music: "Música", library: "Jogos mudaram",
      files_note: "Clique num arquivo de texto para abri-lo. Imagens, fontes, sons e vídeos que você soltar aqui entram no tema quando gravar ou baixar.",
      drop: "Solte aqui imagens, fontes, sons ou vídeos (ou clique)", remove: "Tirar", ref_note: "Os ids e classes que a página tem agora. Clique num para escrever uma regra de CSS para ele.",
      saved: "Gravado: %s", copied: "%s é um tema do FliperOS: foi copiado para %s e gravado lá.", copy_name: "Nome da sua cópia do %s:",
      failed: "Não deu para gravar: %s", unsaved: "%d mudados", lint_ok: "Sem problemas", lint_n: "%d problemas", login: "Entre no web panel primeiro.",
      reset: "Jogar fora as mudanças", reset_ask: "Jogar fora suas mudanças em %s?", draft_back: "Suas mudanças não gravadas neste tema voltaram.",
    },
  };
  let lang = (localStorage.getItem("fliperos-lang") || navigator.language || "en").slice(0, 2);
  if (!TEXT[lang]) lang = "en";
  const t = k => TEXT[lang][k] || TEXT.en[k] || k;
  function words() {
    document.querySelectorAll("[data-t]").forEach(e => { e.textContent = t(e.dataset.t); });
    $("b-lang").textContent = lang === "pt" ? "EN" : "PT";
    document.documentElement.lang = lang === "pt" ? "pt-BR" : "en";
  }
  let toastTimer = 0;
  function say(text, long) {
    const box = $("toast");
    box.textContent = text;
    box.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { box.hidden = true; }, long ? 7000 : 3500);
  }

  // ── The theme and its files ──────────────────────────────────────

  let themes = [];          // /api/themes
  let base = null;          // the theme open: {id, name, origin, page, files [{path, size, text}]}
  const docs = new Map();   // path -> {text, original}: the text files opened (and their drafts)
  const added = new Map();  // path -> Blob: files dropped here
  let current = null;       // the path in the editor
  let editor = null;

  let viewKey = "";         // the frame's key (/api/themesim/key)
  const themeUrl = rel => "/simview/" + viewKey + "/theme/" + encodeURIComponent(base.id) + "/" + rel.split("/").map(encodeURIComponent).join("/");
  const draftKey = rel => "themesim:" + base.id + ":" + rel;
  const isText = rel => /\.(html?|css|m?js|json|txt|md|svg)$/i.test(rel);

  async function loadThemes(keep) {
    const r = await fetch("/api/themes", { cache: "no-store" });
    if (r.status === 401) { say(t("login")); setTimeout(() => { location.href = "/"; }, 1500); return; }
    if (!viewKey) viewKey = (await (await fetch("/api/themesim/key", { cache: "no-store" })).json()).key;
    const data = await r.json();
    themes = (data.themes || []).filter(th => th.page && !th.error);
    const sel = $("base");
    sel.replaceChildren(...themes.map(th => h("option", { value: th.id }, th.name + (th.origin === "system" ? " (FliperOS)" : ""))));
    const last = keep || localStorage.getItem("themesim:last");
    sel.value = themes.some(th => th.id === last) ? last : (themes[0] && themes[0].id) || "";
    sel.onchange = () => openTheme(sel.value);
    if (sel.value) await openTheme(sel.value);
  }

  async function openTheme(id) {
    const info = await (await fetch("/api/themesim/files?id=" + encodeURIComponent(id), { cache: "no-store" })).json();
    const row = themes.find(th => th.id === id) || {};
    base = Object.assign({}, row, info);
    localStorage.setItem("themesim:last", id);
    docs.clear();
    added.clear();
    await post("/api/themesim/clear?id=" + encodeURIComponent(id));
    // The drafts this browser kept go back to the panel before the page opens.
    let back = 0;
    for (const f of base.files.filter(x => x.text)) {
      const d = localStorage.getItem(draftKey(f.path));
      if (d == null) continue;
      const original = await (await fetch(themeUrl(f.path), { cache: "no-store" })).text();
      if (d === original) { localStorage.removeItem(draftKey(f.path)); continue; }
      docs.set(f.path, { text: d, original });
      await sendDraft(f.path, d);
      back++;
    }
    if (back) say(t("draft_back"));
    fillFiles();
    const first = base.files.find(f => /\.css$/i.test(f.path)) || base.files.find(f => f.text);
    if (first) await openFile(first.path);
    startFrame();
    drawFiles();
    markDirty();
  }

  function fillFiles() {
    $("file").replaceChildren(...base.files.filter(f => f.text).map(f => h("option", { value: f.path }, f.path)));
    $("file").onchange = () => openFile($("file").value);
  }

  let loading = false;
  async function openFile(path) {
    if (!docs.has(path)) {
      const text = await (await fetch(themeUrl(path), { cache: "no-store" })).text();
      docs.set(path, { text, original: text });
    }
    current = path;
    $("file").value = path;
    loading = true;
    editor.setState(CM.EditorState.create({ doc: docs.get(path).text, extensions: extensionsFor(path) }));
    loading = false;
    tab("edit");
  }

  function sendDraft(path, body) {
    return post("/api/themesim/draft?id=" + encodeURIComponent(base.id) + "&path=" + encodeURIComponent(path), body).catch(() => {});
  }

  const dirtyPaths = () => [...docs.entries()].filter(([, d]) => d.text !== d.original).map(([p]) => p).concat([...added.keys()]);
  function markDirty() {
    const n = dirtyPaths().length;
    $("dirty").textContent = n ? t("unsaved").replace("%d", n) : "";
  }

  // ── The preview ──────────────────────────────────────────────────

  let ready = false;
  let saved = null, pageSettings = {};   // what the page keeps between reloads
  const frameWin = () => $("frame").contentWindow;
  const send = msg => { const w = frameWin(); if (w) w.postMessage(Object.assign({ sim: true }, msg), "*"); };
  // The made-up cabinet in the frame asks for the switches when it starts.
  // The theme asks for the wide page on a flat screen ("screen": "fit" in its theme.json).
  function themeFit() {
    const f = base && (base.files || []).find(x => x.path === "theme.json");
    try { return !!f && JSON.parse(f.text).screen === "fit"; } catch (e) { return false; }
  }
  const init = () => send({ op: "init", SW: sim.SW, focus: sim.focus(),
    theme: { id: base.id, name: base.name, version: base.version || "", screen: themeFit() ? "fit" : "" },
    settings: pageSettings, saved });
  function startFrame() {
    ready = false;
    saved = null;
    pageSettings = {};
    $("frame").src = themeUrl(base.page) + "?sim=" + Date.now();
    size();
  }
  // The page opens again (the switches changed the games), where it was.
  let flushing = false;
  function reloadFrame() {
    if (flushing) return;
    flushing = true;
    send({ op: "flush" });
    setTimeout(() => { if (flushing) { flushing = false; $("frame").src = $("frame").src; } }, 1500);
  }
  const queries = new Map();
  let queryId = 0, names = { ids: [], classes: [] };
  function query(selector) {
    return new Promise(resolve => {
      const id = ++queryId;
      queries.set(id, resolve);
      send({ op: "query", selector, id });
      setTimeout(() => { if (queries.has(id)) { queries.delete(id); resolve([]); } }, 800);
    });
  }
  window.addEventListener("message", e => {
    if (e.source !== frameWin() || !e.data || !e.data.sim) return;
    const m = e.data;
    if (m.op === "hello") init();
    else if (m.op === "ready") { ready = true; applyCssAll(); send({ op: "names" }); }
    else if (m.op === "reload") reloadFrame();
    else if (m.op === "flushed") { saved = m.saved || saved; flushing = false; $("frame").src = $("frame").src; }
    else if (m.op === "state") saved = m.saved;
    else if (m.op === "settings") pageSettings = m.settings || {};
    else if (m.op === "use-theme") { if (themes.some(th => th.id === m.id)) { $("base").value = m.id; openTheme(m.id); } }
    else if (m.op === "names") names = { ids: m.ids || [], classes: m.classes || [] };
    else if (m.op === "rects") { const r = queries.get(m.id); if (r) { queries.delete(m.id); r(m.rects || []); } }
    else if (m.op === "hover") {
      $("pick-sel").textContent = m.sel ? "body" + m.body + "  " + m.sel : "";
      hoverRect = m.rect;
      drawHl();
    } else if (m.op === "leave") { hoverRect = null; $("pick-sel").textContent = ""; drawHl(); }
    else if (m.op === "click") { if (m.sel) writeRule(m.sel); }
  });

  let zoom = 0;
  function size() {
    // (LED 16:9: the wide page of a theme with "screen": "fit", as on a 1080p TV)
    const v = sim.SW.vertical, wide = !v && sim.SW.wide && themeFit();
    const w = v ? 240 : wide ? 480 : 320, hgt = v ? 320 : wide ? 270 : 240;
    const room = $("preview").clientWidth - 60;
    const k = zoom || Math.max(1, Math.min(4, Math.floor(room / w)));
    const f = $("frame");
    f.style.width = w + "px";
    f.style.height = hgt + "px";
    f.style.transform = "scale(" + k + ")";
    $("screen").style.width = w * k + "px";
    $("screen").style.height = hgt * k + "px";
    $("screen").style.setProperty("--k", k);
    return k;
  }
  window.addEventListener("resize", size);

  // A CSS file shows at once: its <link> in the page becomes a <style> with
  // the editor's text (the relative addresses made absolute first).
  function cssUrls(text, path) {
    const dir = path.includes("/") ? path.replace(/[^/]*$/, "") : "";
    return text.replace(/url\(\s*(['"]?)([^'")]+)\1\s*\)/g, (m, q, u) => {
      if (/^(data:|blob:|https?:|\/|#)/i.test(u)) return m;
      const out = [];
      for (const p of (dir + u).split("/")) { if (p === "..") out.pop(); else if (p !== ".") out.push(p); }
      return "url(\"" + themeUrl(out.join("/")) + "\")";
    });
  }
  function applyCss(path) {
    if (!docs.has(path)) return;
    send({ op: "css", url: new URL(themeUrl(path), location.href).pathname, text: cssUrls(docs.get(path).text, path) });
    setTimeout(lightRule, 80);
  }
  function applyCssAll() { for (const [p, d] of docs) if (/\.css$/i.test(p) && d.text !== d.original) applyCss(p); }

  let reloadTimer = 0;
  function reloadSoon(ms) {
    clearTimeout(reloadTimer);
    reloadTimer = setTimeout(reloadFrame, ms || 900);
  }

  // ── The highlights on the preview: the part under the mouse (yellow) and
  // the parts the CSS rule under the cursor selects (blue) ──
  let lit = [], hoverRect = null;
  const boxStyle = (r, k) => `left:${r[0] * k}px;top:${r[1] * k}px;width:${r[2] * k}px;height:${r[3] * k}px`;
  function drawHl() {
    const k = size();
    $("hl").replaceChildren(...lit.map(r => h("i", { style: boxStyle(r, k) })),
      hoverRect ? h("i", { class: "hover", style: boxStyle(hoverRect, k) }) : "");
  }

  // ── The controls ─────────────────────────────────────────────────

  const PAD = [["up", "▲"], ["down", "▼"], ["left", "◀"], ["right", "▶"], ["b1", "1"], ["b2", "2"], ["b3", "3"], ["b4", "4"],
    ["b5", "5"], ["b6", "6"], ["start", "START"], ["tab", "TAB"], ["coin", "COIN"], ["esc", "ESC"]];
  const KEYS = { ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right", Enter: "b1", Backspace: "b2",
    Escape: "esc", PageUp: "b3", PageDown: "b6", f: "b4", F: "b4", Tab: "tab", s: "start", S: "start", "5": "coin" };
  const press = action => send({ op: "press", action });
  const hold = (action, on) => send({ op: "hold", action, on });
  function keyDown(ev) { const a = KEYS[ev.key]; if (!a) return; ev.preventDefault(); if (!ev.repeat) hold(a, true); }
  function keyUp(ev) { const a = KEYS[ev.key]; if (a) hold(a, false); }
  function buildPad() {
    $("pad").replaceChildren(...PAD.map(([a, label]) => h("button", { type: "button", class: a, title: a, onclick: () => press(a) }, label)));
    $("screen").tabIndex = 0;
    $("screen").addEventListener("keydown", keyDown);
    $("screen").addEventListener("keyup", keyUp);
  }

  // ── The states ───────────────────────────────────────────────────

  function seg(values, get, set) {
    const box = h("span", { class: "seg" });
    const draw = () => box.querySelectorAll("button").forEach(b => b.classList.toggle("on", b.dataset.v === String(get())));
    for (const [v, label] of values) box.append(h("button", { type: "button", "data-v": v, onclick: () => { set(v); draw(); } }, label));
    draw();
    return box;
  }
  function sw(get, set) {
    const b = h("button", { type: "button", class: "sw" + (get() ? " on" : "") });
    b.onclick = () => { set(!get()); b.classList.toggle("on", !!get()); };
    return b;
  }
  const row = (label, control) => h("div", { class: "row" }, h("span", {}, label), control);
  const acts = list => h("div", { class: "acts" }, list.map(([label, fn]) => h("button", { type: "button", onclick: fn }, label)));
  const group = (title, open, ...kids) => h("details", open ? { open: true } : {}, h("summary", {}, title), h("div", { class: "rows" }, kids));

  // A switch of the games: the page opens again with them.
  const games = key => v => { sim.SW[key] = v; reloadFrame(); };
  const get = key => () => sim.SW[key];
  const ev = (name, data) => () => send({ op: "emit", name, data });

  function targetSelect() {
    const sel = h("select", { onchange: e => { sim.setFocus(e.target.value); reloadFrame(); } },
      h("option", { value: "all" }, t("all")),
      sim.SYSTEMS.map(s => h("optgroup", { label: s.name }, sim.gamesOf(s.key).map(g => h("option", { value: g.id }, g.title)))));
    sel.value = sim.focus();
    return sel;
  }

  function buildStates() {
    $("states").replaceChildren(
      group(t("g_screen"), true,
        row(t("monitor"), seg([["h", t("horizontal")], ["v", t("vertical")], ["w", t("wide")]],
          () => (sim.SW.vertical ? "v" : sim.SW.wide ? "w" : "h"),
          v => { sim.SW.vertical = v === "v"; sim.SW.wide = v === "w"; size(); reloadFrame(); })),
        row(t("zoom"), seg([["0", "AUTO"], ["1", "1x"], ["2", "2x"], ["3", "3x"], ["4", "4x"]], () => String(zoom), v => { zoom = +v; size(); })),
        row(t("crt"), sw(() => $("screen").classList.contains("crt"), v => $("screen").classList.toggle("crt", v))),
        acts([[t("reload"), reloadFrame]])),
      group(t("g_games"), true,
        h("p", { class: "note" }, t("games_note")),
        row(t("target"), targetSelect()),
        row(t("picture"), seg([["snap", t("snap")], ["none", t("none")], ["broken", t("broken")]], get("picture"), games("picture"))),
        row(t("logo"), sw(get("logo"), games("logo"))),
        row(t("video"), sw(get("video"), games("video"))),
        row(t("text"), seg([["long", t("long")], ["short", t("short")], ["none", t("none")]], get("text"), games("text"))),
        row(t("data"), seg([["full", t("full")], ["none", t("none")]], get("data"), games("data"))),
        row(t("favourite"), sw(get("favourite"), games("favourite"))),
        row(t("recent"), sw(get("recent"), games("recent"))),
        row(t("trophies"), seg([["none", t("none")], ["some", t("some")], ["all", t("all_t")]], get("trophies"), games("trophies"))),
        row(t("played"), sw(get("played"), games("played")))),
      group(t("g_list"), false,
        row(t("recentGroup"), sw(get("recentGroup"), games("recentGroup"))),
        row(t("favGroup"), sw(get("favGroup"), games("favGroup"))),
        row(t("folders"), sw(get("folders"), games("folders"))),
        row(t("clones"), sw(get("clones"), games("clones"))),
        row(t("sysLogo"), sw(get("sysLogo"), games("sysLogo")))),
      group(t("g_keys"), true,
        acts([[t("k_menu"), () => press("b1")], [t("k_back"), () => press("b2")], [t("k_fav"), () => press("b4")],
          [t("k_filter"), () => press("b5")], [t("k_view"), () => press("start")], [t("k_tab"), () => press("tab")],
          [t("k_exit"), () => press("esc")], [t("k_left"), () => press("left")], [t("k_right"), () => press("right")],
          [t("k_letter"), () => { hold("down", true); setTimeout(() => hold("down", false), 4200); }]])),
      group(t("g_net"), false,
        row(t("network"), sw(get("network"), v => { sim.SW.network = v; send({ op: "network", SW: sim.SW }); })),
        row(t("marks"), sw(get("marks"), games("marks"))),
        row(t("party"), sw(get("party"), v => { sim.SW.party = v; send({ op: "network", SW: sim.SW }); }))),
      group(t("g_media"), false,
        row(t("drive"), sw(get("drive"), v => { sim.SW.drive = v; send({ op: "drives", SW: sim.SW }); }))),
      group(t("g_coin"), false,
        row(t("commercial"), sw(get("commercial"), games("commercial"))),
        row(t("credit"), seg([["600", t("paid")], ["0", t("nopay")]], () => String(sim.SW.credit), v => { sim.SW.credit = +v; reloadFrame(); })),
        acts([[t("coin"), ev("credit", { left: 600, coin: true })], ["INSERT COIN", ev("credit", { left: 0, nag: true })]])),
      group(t("g_flow"), false,
        acts(Object.keys(sim.FLOWS).map(k => [k, () => send({ op: "flow", kind: k })]).concat([[t("close"), () => send({ op: "flow", kind: null })]]))),
      group(t("g_fx"), false,
        acts([[t("notice"), ev("notice", { text: "THEME INSTALLED", seconds: 3 })],
          [t("music"), ev("music", { title: "Esqueleto loop" })],
          [t("library"), ev("library", {})]])));
  }

  // ── The editor ───────────────────────────────────────────────────

  const SDK_NAMES = ["fliperos.start()", "fliperos.ready()", "fliperos.input.on(", "fliperos.input.held(", "fliperos.input.press(",
    "fliperos.library.categories(", "fliperos.library.kinds()", "fliperos.library.games(", "fliperos.library.game(", "fliperos.library.filtersOf(",
    "fliperos.library.cheevos(", "fliperos.library.achievements(", "fliperos.library.info(", "fliperos.library.media(",
    "fliperos.library.systemLogo(", "fliperos.library.systemIcon(", "fliperos.library.window(", "fliperos.library.image(",
    "fliperos.library.video(", "fliperos.library.scrape(", "fliperos.launch(", "fliperos.favourite(", "fliperos.controls()",
    "fliperos.status()", "fliperos.sound(", "fliperos.music.hold(", "fliperos.marquee(", "fliperos.buzz(", "fliperos.settings.get()",
    "fliperos.settings.set(", "fliperos.menu.open(", "fliperos.menu.game(", "fliperos.menu.items(", "fliperos.link.state()",
    "fliperos.link.marks(", "fliperos.link.options(", "fliperos.link.host(", "fliperos.link.join(", "fliperos.media.devices()",
    "fliperos.media.open(", "fliperos.flow.act(", "fliperos.themes.list()", "fliperos.themes.use(", "fliperos.state.provider",
    "fliperos.state.flush()", "fliperos.on(", "fliperos.off(", "fliperos.exit()", "fliperos.log(", "fliperos.boot"];

  function sdkCompletions(ctx) {
    const w = ctx.matchBefore(/fliperos[\w.]*/);
    if (!w || (w.from === w.to && !ctx.explicit)) return null;
    return { from: w.from, options: SDK_NAMES.map(n => ({ label: n, type: "function" })) };
  }
  // The page's ids and classes, as the frame last sent them (asked again
  // when the Elements tab opens).
  const pageNames = () => ({ ids: new Set(names.ids), classes: new Set(names.classes) });
  function pageCompletions(ctx) {
    const w = ctx.matchBefore(/[#.][\w-]*$/);
    if (!w || (w.from === w.to && !ctx.explicit)) return null;
    const { ids, classes } = pageNames();
    const list = w.text[0] === "#" ? [...ids].map(i => "#" + i) : [...classes].map(c => "." + c);
    return { from: w.from, options: list.map(l => ({ label: l, type: w.text[0] === "#" ? "constant" : "class" })) };
  }

  const WEB = "The cabinet's page never reaches the internet: keep the file inside the theme.";
  const OLD = [[/:has\(/g, ":has() does not exist in the cabinet's browser (Chromium 87)."],
    [/@container/g, "Container queries do not exist in Chromium 87."], [/@layer/g, "@layer does not exist in Chromium 87."],
    [/aspect-ratio\s*:/g, "aspect-ratio arrived after Chromium 87: use width and height."],
    [/:(is|where)\(/g, ":is() and :where() arrived after Chromium 87."],
    [/\b(sin|cos|tan|atan2|abs|sign|mod|rem)\(/g, "These math functions do not exist in Chromium 87."],
    [/\b\d*\.?\d+(dvh|svh|lvh|cqw|cqh|cqi)\b/g, "This unit does not exist in Chromium 87."],
    [/color-mix\(/g, "color-mix() does not exist in Chromium 87."]];
  function lint(view) {
    const out = [];
    const text = view.state.doc.toString();
    CM.syntaxTree(view.state).iterate({ enter(n) { if (n.type.isError) out.push({ from: n.from, to: Math.max(n.to, n.from + 1), severity: "error", message: "Syntax error" }); } });
    if (/\.css$/i.test(current || "")) for (const [re, msg] of OLD) for (const m of text.matchAll(re)) out.push({ from: m.index, to: m.index + m[0].length, severity: "warning", message: msg });
    for (const m of text.matchAll(/https?:\/\/[^\s"')]+/g)) out.push({ from: m.index, to: m.index + m[0].length, severity: "warning", message: WEB });
    $("lint-count").textContent = out.length ? t("lint_n").replace("%d", out.length) : t("lint_ok");
    $("lint-count").classList.toggle("bad", out.some(d => d.severity === "error"));
    return out;
  }

  // Colour squares before each colour; click to pick another.
  class Swatch extends CM.WidgetType {
    constructor(color, from, to) { super(); this.color = color; this.from = from; this.to = to; }
    eq(o) { return o.color === this.color && o.from === this.from; }
    toDOM(view) {
      const s = h("span", { class: "swatch", style: "background:" + this.color, title: this.color });
      s.onmousedown = e => {
        e.preventDefault();
        const input = h("input", { type: "color", value: /^#[0-9a-f]{6}$/i.test(this.color) ? this.color : "#ff79c6", style: "position:fixed;left:-99px" });
        document.body.append(input);
        input.oninput = () => {
          if (/^#[0-9a-f]{3,8}$/i.test(view.state.doc.sliceString(this.from, this.to))) {
            view.dispatch({ changes: { from: this.from, to: this.to, insert: input.value } });
            this.to = this.from + input.value.length;
          }
        };
        input.onchange = () => input.remove();
        input.click();
      };
      return s;
    }
  }
  const swatches = new CM.MatchDecorator({
    regexp: /#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([^)]*\)|hsla?\([^)]*\)/g,
    decoration: (m, view, pos) => {
      const line = view.state.doc.lineAt(pos);
      if (m[0][0] === "#" && !/[:,(\s"']\s*[^;{}]*$/.test(line.text.slice(0, pos - line.from))) return null;
      return CM.Decoration.widget({ widget: new Swatch(m[0], pos, pos + m[0].length), side: -1 });
    },
  });
  const swatchPlugin = CM.ViewPlugin.fromClass(class {
    constructor(view) { this.decorations = swatches.createDeco(view); }
    update(u) { this.decorations = swatches.updateDeco(u, this.decorations); }
  }, { decorations: v => v.decorations });

  function extensionsFor(path) {
    const ext = (path.split(".").pop() || "").toLowerCase();
    const langExt = ext === "css" ? CM.css() : /^(js|mjs)$/.test(ext) ? CM.javascript() : /^html?$/.test(ext) ? CM.html() : ext === "json" ? CM.json() : [];
    const complete = ext === "css" ? [CM.cssCompletionSource, pageCompletions] : /^(js|mjs|html?)$/.test(ext) ? [sdkCompletions] : [];
    const exts = [CM.basicSetup, langExt, CM.oneDark, CM.keymap.of([CM.indentWithTab]), CM.EditorView.lineWrapping,
      CM.linter(ext === "json" ? CM.jsonParseLinter() : lint, { delay: 400 }), CM.lintGutter(),
      CM.EditorView.updateListener.of(u => { if (u.docChanged && !loading) changed(); if (u.selectionSet || u.docChanged) lightRuleSoon(); })];
    if (complete.length) exts.push(CM.autocompletion({ override: complete, activateOnTyping: true }));
    if (ext === "css" || /^html?$/.test(ext)) exts.push(swatchPlugin);
    return exts;
  }

  let draftTimer = 0;
  function changed() {
    const path = current;
    const d = docs.get(path);
    d.text = editor.state.doc.toString();
    markDirty();
    clearTimeout(draftTimer);
    const css = /\.css$/i.test(path);
    if (css && ready) applyCss(path);
    draftTimer = setTimeout(async () => {
      if (d.text === d.original) localStorage.removeItem(draftKey(path)); else localStorage.setItem(draftKey(path), d.text);
      await sendDraft(path, d.text);
      if (!css || !ready) reloadSoon(300);
    }, css ? 500 : 700);
  }

  // The CSS rule under the cursor: the parts it selects light up.
  let lightTimer = 0;
  const lightRuleSoon = () => { clearTimeout(lightTimer); lightTimer = setTimeout(lightRule, 150); };
  async function lightRule() {
    let sel = "";
    if (editor && ready && /\.css$/i.test(current || "")) {
      let n = CM.syntaxTree(editor.state).resolveInner(editor.state.selection.main.head, -1);
      while (n && n.name !== "RuleSet") n = n.parent;
      if (n) {
        const block = n.getChild("Block");
        sel = editor.state.doc.sliceString(n.from, block ? block.from : n.to).trim();
      }
    }
    lit = sel ? await query(sel) : [];
    drawHl();
  }

  // A rule for a selector, in the open CSS file (else the theme's first one).
  async function writeRule(sel) {
    if (!/\.css$/i.test(current || "")) {
      const css = base.files.find(f => /\.css$/i.test(f.path));
      if (!css) return;
      await openFile(css.path);
    }
    tab("edit");
    const text = editor.state.doc.toString();
    const m = new RegExp("(^|\\n)\\s*" + sel.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\s*\\{", "m").exec(text);
    let pos;
    if (m) pos = m.index + m[0].length;
    else {
      const insert = (text.endsWith("\n") ? "" : "\n") + "\n" + sel + " {\n  \n}\n";
      editor.dispatch({ changes: { from: text.length, insert } });
      pos = text.length + insert.length - 3;
    }
    editor.dispatch({ selection: { anchor: pos }, scrollIntoView: true });
    editor.focus();
  }

  // ── Tabs ─────────────────────────────────────────────────────────

  function tab(name) {
    document.querySelectorAll("#tabs [data-tab]").forEach(b => b.classList.toggle("on", b.dataset.tab === name));
    document.querySelectorAll(".pane").forEach(p => p.classList.toggle("on", p.id === "pane-" + name));
    if (name === "ref") { send({ op: "names" }); setTimeout(drawRef, 150); }
    if (name === "files") drawFiles();
  }

  function drawRef() {
    const { ids, classes } = pageNames();
    const list = items => h("div", { class: "acts" }, [...items].sort().map(s => h("button", { type: "button", onclick: () => writeRule(s) }, s)));
    $("pane-ref").replaceChildren(h("p", { class: "note" }, t("ref_note")), h("h3", {}, "id"), list([...ids].map(i => "#" + i)),
      h("h3", {}, "class"), list([...classes].map(c => "." + c)));
  }

  function drawFiles() {
    if (!base) return;
    const all = base.files.map(f => f.path).concat([...added.keys()].filter(p => !base.files.some(f => f.path === p)));
    const list = h("ul", {}, all.map(path => {
      const isImg = /\.(png|jpe?g|gif|webp|svg)$/i.test(path);
      const dirty = docs.has(path) && docs.get(path).text !== docs.get(path).original;
      return h("li", {}, isImg ? h("img", { src: themeUrl(path), alt: "" }) : h("span", {}, "·"),
        h("code", isText(path) ? { style: "cursor:pointer", onclick: () => openFile(path) } : {}, path + (dirty || added.has(path) ? " *" : "")),
        dirty ? h("button", { type: "button", onclick: () => resetFile(path) }, t("reset")) : "",
        added.has(path) ? h("button", { type: "button", onclick: () => { added.delete(path); drawFiles(); markDirty(); } }, t("remove")) : "");
    }));
    const input = h("input", { type: "file", multiple: true, hidden: true, onchange: e => addFiles(e.target.files) });
    const drop = h("div", { id: "drop", onclick: () => input.click() }, t("drop"), input);
    drop.addEventListener("dragover", e => { e.preventDefault(); drop.classList.add("over"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("over"));
    drop.addEventListener("drop", e => { e.preventDefault(); drop.classList.remove("over"); addFiles(e.dataTransfer.files); });
    $("pane-files").replaceChildren(h("p", { class: "note" }, t("files_note")), list, drop);
  }

  async function resetFile(path) {
    if (!confirm(t("reset_ask").replace("%s", path))) return;
    const d = docs.get(path);
    d.text = d.original;
    localStorage.removeItem(draftKey(path));
    await sendDraft(path, d.text);
    if (current === path) await openFile(path);
    markDirty();
    drawFiles();
    reloadFrame();
  }

  // Dropped files: served as drafts at once (the CSS can use them), saved
  // with the theme.
  async function addFiles(files) {
    for (const f of files) {
      const ext = (f.name.split(".").pop() || "").toLowerCase();
      const dir = /^(ttf|otf|woff2?)$/.test(ext) ? "fonts/" : /^(wav|ogg|mp3|opus|flac)$/.test(ext) ? "sounds/" : /^(webm|mp4)$/.test(ext) ? "video/" : "images/";
      const path = dir + f.name.replace(/[^\w.-]+/g, "-");
      added.set(path, f);
      await sendDraft(path, f);
    }
    drawFiles();
    markDirty();
  }

  // ── Save and download ────────────────────────────────────────────

  const slug = s => (s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40);

  async function save() {
    if (!base) return;
    let id = base.id;
    if (base.origin === "system") {
      const name = prompt(t("copy_name").replace("%s", base.name), base.name + " 2");
      if (!name) return;
      id = slug(name) || "my-theme";
      if (id === "fliperos") id = "fliperos-copy";
      const r = await post("/api/themesim/copy", JSON.stringify({ from: base.id, id, name }), "application/json");
      const out = await r.json().catch(() => ({}));
      if (!r.ok) return say(t("failed").replace("%s", out.error || r.status), true);
    }
    if (added.size) {
      // With new pictures or fonts: the whole theme goes up as a zip (the installer checks it).
      await installZip(id);
    } else {
      const files = {};
      for (const [p, d] of docs) if (d.text !== d.original) files[p] = d.text;
      const r = await post("/api/themesim/save", JSON.stringify({ id, files }), "application/json");
      const out = await r.json().catch(() => ({}));
      if (!r.ok) return say(t("failed").replace("%s", out.error || r.status), true);
    }
    const names = dirtyPaths();
    for (const p of names) localStorage.removeItem(draftKey(p));
    if (id !== base.id) say(t("copied").replace("%s", base.name).replace("%s", id), true);
    else say(t("saved").replace("%s", names.join(", ") || "-"));
    await loadThemes(id);
  }

  const CRC = (() => { const tb = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; tb[n] = c >>> 0; } return tb; })();
  const crc32 = b => { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
  function zip(files) {
    const enc = new TextEncoder(), parts = [], central = [];
    let offset = 0;
    for (const [name, data] of files) {
      const nb = enc.encode(name), crc = crc32(data);
      const lo = new DataView(new ArrayBuffer(30));
      lo.setUint32(0, 0x04034b50, true); lo.setUint16(4, 20, true); lo.setUint16(6, 0x800, true);
      lo.setUint32(14, crc, true); lo.setUint32(18, data.length, true); lo.setUint32(22, data.length, true); lo.setUint16(26, nb.length, true);
      parts.push(new Uint8Array(lo.buffer), nb, data);
      const ce = new DataView(new ArrayBuffer(46));
      ce.setUint32(0, 0x02014b50, true); ce.setUint16(4, 0x031e, true); ce.setUint16(6, 20, true); ce.setUint16(8, 0x800, true);
      ce.setUint32(16, crc, true); ce.setUint32(20, data.length, true); ce.setUint32(24, data.length, true); ce.setUint16(28, nb.length, true);
      ce.setUint32(38, (0o100644 << 16) >>> 0, true); ce.setUint32(42, offset, true);
      central.push(new Uint8Array(ce.buffer), nb);
      offset += 30 + nb.length + data.length;
    }
    const size = central.reduce((s, p) => s + p.length, 0);
    const end = new DataView(new ArrayBuffer(22));
    end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true);
    end.setUint32(12, size, true); end.setUint32(16, offset, true);
    return new Blob([...parts, ...central, new Uint8Array(end.buffer)], { type: "application/zip" });
  }
  // The whole theme with the changes, under the id given.
  async function makeZip(id) {
    const enc = new TextEncoder(), files = [];
    for (const f of base.files) {
      let data;
      if (docs.has(f.path)) data = enc.encode(docs.get(f.path).text);
      else { const r = await fetch(themeUrl(f.path)); if (!r.ok) continue; data = new Uint8Array(await r.arrayBuffer()); }
      if (f.path === "theme.json" && id !== base.id) {
        try { const m = JSON.parse(new TextDecoder().decode(data)); m.id = id; data = enc.encode(JSON.stringify(m, null, 1) + "\n"); } catch (e) { /* */ }
      }
      files.push([f.path, data]);
    }
    for (const [p, blob] of added) if (!base.files.some(f => f.path === p)) files.push([p, new Uint8Array(await blob.arrayBuffer())]);
    return zip(files);
  }
  async function installZip(id) {
    const r = await post("/api/themes/upload?name=" + encodeURIComponent(id + ".fliperos-theme.zip"), await makeZip(id));
    const out = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(out.error || r.status);
  }
  async function download() {
    const a = h("a", { href: URL.createObjectURL(await makeZip(base.id)), download: base.id + ".fliperos-theme.zip" });
    document.body.append(a);
    a.click();
    a.remove();
  }

  // ── Start ────────────────────────────────────────────────────────

  function start() {
    words();
    editor = new CM.EditorView({ parent: $("pane-edit") });
    buildStates();
    buildPad();
    document.querySelectorAll("#tabs [data-tab]").forEach(b => { b.onclick = () => tab(b.dataset.tab); });
    $("b-lang").onclick = () => { lang = lang === "pt" ? "en" : "pt"; localStorage.setItem("fliperos-lang", lang); words(); buildStates(); drawFiles(); markDirty(); };
    $("b-save").onclick = () => save().catch(e => say(t("failed").replace("%s", e.message), true));
    $("b-zip").onclick = () => download().catch(e => say(String(e)));
    window.addEventListener("beforeunload", e => { if (dirtyPaths().length) { e.preventDefault(); e.returnValue = ""; } });
    loadThemes().catch(e => say(String(e)));
  }
  start();
})();
