// A area Jogos custom e Sistema > Setup > Jogos > Jogos custom (o Setup >
// Games > Custom games do gabinete), em duas abas: Jogos (os jogos instalados
// em cartoes, por grupo, com o filtro; os pacotes da pasta deles,
// ~/roms/custom-packages, que faltam instalar; o envio de um pacote, que ja
// se instala) e Criar pacote (um pacote, com a previa e o teste no gabinete,
// ou varios de uma vez numa tabela; o pacote feito pergunta se instala).
// Tudo pelo fliperos-setup --customgames (config/fliperos-web,
// /api/customgames).
"use strict";

const cg = { root: null, info: null, packages: [], rows: [], seq: 0, el: null, busy: false, installGroup: "", tab: "games",
  createMode: "one", createKind: "pc", createRow: null, highlight: "", shown: {}, manyBusy: false,
  // O caminho no Packages (pkShow): o tipo (roms, pc, themes) e a pagina (mine, upload, create); loaded: o cgLoad ja leu.
  route: { kind: "", page: "" }, loaded: false };
// A pasta dos pacotes nos textos: onde ela esta de verdade quando e um atalho
// para outro disco (o Setup diz, lib/folders.sh); packages_dir segue sendo o
// caminho para achar os arquivos.
const cgPackagesWhere = () => (cg.info && (cg.info.packages_shown || cg.info.packages_dir)) || "~/roms/custom-packages";
const CG_DRAFT = "fliperos-cg-draft";
const CG_TAB = "fliperos-cg-tab";
const CG_TABS = ["games", "roms", "create"];
// Create package: um pacote de jogo de PC (este arquivo) ou de ROM (rompacks.js).
const CG_CREATE_KIND = "fliperos-cg-create-kind";
const CG_CREATE_KINDS = ["pc", "rom"];
// Criar pacote: um so (com a previa e o teste) ou varios de uma vez (a tabela).
const CG_CREATE_MODE = "fliperos-cg-create-mode";
const CG_CREATE_MODES = ["one", "many"];
const CG_DELETE_ZIP = "fliperos-cg-delete-zip";
const CG_CAPTURE_SECONDS = 30;
// O nome de todo pacote (config/fliperos-customgame SUFFIX).
const CG_SUFFIX = ".fliperos-customgame.zip";
// As colunas da tabela de varios pacotes: o principal na linha, e o resto (as
// informacoes, o joystick e a arte) nos detalhes dela, abertos por um botao;
// o rotulo de cada uma tambem vai em cada celula (no celular a linha vira um
// cartao).
const CG_COLUMNS = ["name", "platform", "folder", "run", "mode"];
const CG_DETAILS = ["screen", "crop", "category", "year", "developer", "players", "buttons", "controls", "joystick", "art", "wine"];
const CG_PLATFORMS = ["windows", "native", "command"];
// Colar de uma planilha: os nomes das colunas que o cabecalho pode ter.
const CG_PASTE_NAMES = {
  name: ["name", "nome", "game", "jogo", "title", "titulo", "título"],
  platform: ["type", "tipo", "platform", "plataforma"], folder: ["folder", "pasta", "path", "caminho"],
  run: ["executable", "executavel", "executável", "exe", "command", "comando", "executable or command", "executável ou comando"],
  mode: ["mode", "modo", "video", "vídeo", "resolution", "resolução"], category: ["category", "categoria", "genre", "gênero"],
  players: ["players", "jogadores"], buttons: ["buttons", "botoes", "botões"], controls: ["controls", "controles"],
  year: ["year", "ano"], developer: ["developer", "desenvolvedora", "desenvolvedor", "maker", "fabricante", "studio", "estudio", "estúdio"],
};
const CG_PASTE_ORDER = ["name", "platform", "folder", "run", "mode", "category", "players", "buttons", "controls"];

// ── A pagina ──

// A pagina e uma so (a tabela e o rascunho ficam nela) e mora na caixa de
// quem a abriu por ultimo: a area Jogos custom (#customgames) ou Sistema >
// Setup > Jogos > Jogos custom. Ja feita, ela so muda de caixa e le de novo.
async function cgMount(box) {
  if (!cg.root) return customGamesPage(box);
  const moved = cg.root.parentNode !== box;
  if (moved) box.append(cg.root);
  // Dentro da area, o caminho (Packages > ROMs > Upload) vem do endereco: so andar nele nao le tudo de novo.
  const before = cg.route.kind + "/" + cg.route.page;
  pkSyncRoute();
  if (!moved && cg.loaded && before !== cg.route.kind + "/" + cg.route.page) return pkShow();
  pkShow();
  return cgLoad();
}

async function customGamesPage(box) {
  if (cg.root) return cgMount(box);
  cg.root = el("div", { class: "cg-root" });
  box.append(cg.root);
  box = cg.root;
  try {
    if (CG_TABS.includes(localStorage.getItem(CG_TAB))) cg.tab = localStorage.getItem(CG_TAB);
    if (CG_CREATE_MODES.includes(localStorage.getItem(CG_CREATE_MODE))) cg.createMode = localStorage.getItem(CG_CREATE_MODE);
    if (CG_CREATE_KINDS.includes(localStorage.getItem(CG_CREATE_KIND))) cg.createKind = localStorage.getItem(CG_CREATE_KIND);
  } catch (e) { /* sem armazenamento */ }
  cg.el = {
    crumbs: el("nav", { class: "pk-crumbs", "aria-label": t("pk_path") }),
    stage: el("div", { class: "pk-stage" }),
    games: el("div", { class: "cg-pane" }),
    roms: el("div", { class: "cg-pane" }),
    create: el("div", { class: "cg-pane" }),
    themes: el("div", { class: "cg-pane" }),
    wine: el("div", { class: "cg-pane" }),
  };
  cg.el.panes = { games: cg.el.games, roms: cg.el.roms, create: cg.el.create, themes: cg.el.themes, wine: cg.el.wine };
  box.append(el("div", { class: "cg-head" }, el("h2", {}, t("cg_title")), el("p", { class: "lead" }, t("cg_intro")), cg.el.crumbs),
    cg.el.stage, cg.el.games, cg.el.roms, cg.el.create, cg.el.themes, cg.el.wine);
  cgDraftLoad();
  // Ate o Setup responder (o describe leva uns segundos no gabinete), o loader em
  // cada pagina: ela nunca fica vazia.
  for (const pane of [cg.el.games, cg.el.create]) pane.replaceChildren(loader(t("cg_loading")));
  pkSyncRoute();
  pkShow();
  await cgLoad();
}

// cgShowTab: o painel a mostra (games, roms ou create; themes e o dos temas). Quem escolhe e o caminho do Packages (pkShow).
function cgShowTab(tab) {
  cg.tab = cg.el.panes[tab] ? tab : "games";
  for (const k of Object.keys(cg.el.panes)) cg.el.panes[k].hidden = k !== cg.tab;
  if (cg.tab === "roms" && typeof rpRenderRoms === "function" && !cg.el.roms.dataset.built) {
    cg.el.roms.dataset.built = "1";
    rpRenderRoms(cg.el.roms);
  }
}

// ── Packages: o tipo, o que fazer nele e o caminho em cima ──
// Primeiro o tipo (ROMs, jogos de PC, temas), depois o que fazer (os meus, enviar, criar), cada um um botao grande com o
// icone; dentro, o caminho feito (Packages > ROMs > Upload ROMs) leva de volta a cada passo. Na area Packages o caminho
// e o endereco (#customgames/roms/upload: o Voltar do navegador anda nele); no Setup > Jogos > Jogos custom, so a pagina.
const PK_KINDS = ["roms", "pc", "themes"];
const PK_PAGES = ["mine", "upload", "create"];
// Os jogos de PC tem mais uma: as configuracoes do Windows (PortProton, Wine e Wine Staging) de todos os jogos.
const pkPages = (kind) => (kind === "pc" ? [...PK_PAGES, "settings"] : PK_PAGES);
const PK_ICON = { root: "px-install", roms: "px-arcade", pc: "px-customgames", themes: "px-frontend", mine: "g-grid", upload: "g-upload",
  create: "g-plus", settings: "px-setup" };
const pkInArea = () => !!(cg.root && $("cg-area") && $("cg-area").contains(cg.root));

function pkSyncRoute() {
  if (!pkInArea()) return;
  const parts = location.hash.slice(1).split("/");
  const kind = parts[0] === "customgames" && PK_KINDS.includes(parts[1]) ? parts[1] : "";
  cg.route = { kind, page: kind && pkPages(kind).includes(parts[2]) ? parts[2] : "" };
}

function pkGo(kind, page) {
  if (pkInArea()) {
    location.hash = "#customgames" + (kind ? "/" + kind + (page ? "/" + page : "") : "");
    return;
  }
  cg.route = { kind: kind || "", page: kind && page ? page : "" };
  pkShow();
}

// Quantos ha de cada tipo (o numero no botao): os pacotes de ROM, os de jogo de PC e os temas.
function pkCount(kind) {
  if (kind === "roms") return typeof rp === "undefined" ? 0 : rp.packages.length;
  if (kind === "pc") return (cg.packages || []).length;
  return (cg.themes && cg.themes.themes || []).length;
}

// pkShow: o caminho em cima e a pagina dele. Na mesma pagina de antes so os numeros mudam (uma pagina de criar nao e
// refeita no meio do que a pessoa escreve).
function pkShow() {
  if (!cg.el) return;
  const { kind, page } = cg.route;
  const key = kind + "/" + page;
  const kindName = (k) => t("pk_" + k);
  const pageName = (k, p) => t("pk_" + p + "_" + k);
  const steps = [{ name: t("pk_root"), icon: PK_ICON.root, go: ["", ""] }];
  if (kind) steps.push({ name: kindName(kind), icon: PK_ICON[kind], go: [kind, ""] });
  if (page) steps.push({ name: pageName(kind, page), icon: PK_ICON[page], go: [kind, page] });
  cg.el.crumbs.replaceChildren(...steps.flatMap((s, i) => {
    const last = i === steps.length - 1;
    const item = last ? el("span", { class: "cur", "aria-current": "page" }, icon(s.icon), s.name)
      : el("a", { href: "#" }, icon(s.icon), s.name);
    if (!last) item.addEventListener("click", (ev) => { ev.preventDefault(); pkGo(...s.go); });
    return i ? [icon("g-chev", "pk-sep"), item] : [item];
  }));
  if (!page) {
    for (const k of Object.keys(cg.el.panes)) cg.el.panes[k].hidden = true;
    const choices = kind
      ? pkPages(kind).map((p) => ({ name: pageName(kind, p), icon: PK_ICON[p], sub: t("pk_sub_" + p + "_" + kind),
        count: p === "mine" ? pkCount(kind) : 0, go: [kind, p] }))
      : PK_KINDS.map((k) => ({ name: kindName(k), icon: PK_ICON[k], sub: t("pk_sub_" + k), count: pkCount(k), go: [k, ""] }));
    cg.el.stage.replaceChildren(el("p", { class: "pk-q" }, kind ? t("pk_q_what").replace("%s", kindName(kind)) : t("pk_q_kind")),
      el("div", { class: "pk-choices" }, ...choices.map((c) => {
        const b = el("button", { type: "button", class: "pk-choice" }, el("span", { class: "pk-ico" }, icon(c.icon)),
          el("span", { class: "pk-txt" }, el("b", {}, c.name), el("small", {}, c.sub)));
        if (c.count) b.append(el("span", { class: "pk-count" }, String(c.count)));
        b.append(icon("g-chev", "pk-chev"));
        b.addEventListener("click", () => pkGo(...c.go));
        return b;
      })));
    if (!kind && !cg.themes) pkThemesLoad().then(() => { if (!cg.route.kind) pkShow(); }).catch(() => {});
    cg.shownRoute = key;
    return;
  }
  // Criar: o tipo certo assim que a pagina de criar existe (o cgLoad a faz; antes dele so o loader).
  const createKind = kind === "roms" ? "rom" : "pc";
  if (page === "create" && kind !== "themes" && cg.el.kindBar && cg.el.create.dataset.kindShown !== createKind) {
    cg.el.create.dataset.kindShown = createKind;
    cgCreateKind(createKind);
  }
  if (cg.shownRoute === key) return;
  cg.shownRoute = key;
  cg.el.stage.replaceChildren();
  if (kind === "themes") {
    cgShowTab("themes");
    pkThemesPage(page);
    return;
  }
  if (page === "create") {
    cgShowTab("create");
    cg.el.create.dataset.page = "create";
    return;
  }
  if (page === "settings") {
    cgShowTab("wine");
    cgWinePage();
    return;
  }
  // Os meus e enviar: o painel de sempre, cada pagina com a parte dela (setup.css, .cg-pane[data-page]).
  const pane = kind === "roms" ? "roms" : "games";
  cgShowTab(pane);
  cg.el.panes[pane].dataset.page = page;
}

// ── Os temas (config/fliperos-theme, /api/themes) ──

async function pkThemesLoad() {
  const res = await api("/api/themes");
  const data = await res.json().catch(() => ({}));
  cg.themes = res.ok ? data : { themes: [], broken: [], engine: "web", error: data.error || res.statusText || "?" };
  return cg.themes;
}

function pkThemesPage(page) {
  const box = cg.el.themes;
  if (page === "create") {
    // Criar: o editor de temas (o simulador, com os jogos inventados e o CSS num editor) e o guia.
    const open = (href) => () => window.open(href, "_blank", "noopener");
    const choice = (ico, name, sub, fn) => {
      const b = el("button", { type: "button", class: "pk-choice" }, el("span", { class: "pk-ico" }, icon(ico)),
        el("span", { class: "pk-txt" }, el("b", {}, name), el("small", {}, sub)), icon("g-ext", "pk-chev pk-ext"));
      b.addEventListener("click", fn);
      return b;
    };
    // A base: os temas que vem com o sistema (o FliperOS, o original, e o Esqueleto, o exemplo explicado), cada um com a
    // versao, para baixar e mudar (o id novo no theme.json: o do original o instalador recusa).
    const draw = () => {
      const bases = ((cg.themes && cg.themes.themes) || []).filter((th) => th.origin === "system" && !th.error)
        .sort((a, b) => (a.id === "fliperos" ? -1 : b.id === "fliperos" ? 1 : a.name.localeCompare(b.name)));
      const download = bases.map((th) => {
        const b = el("button", { type: "button", class: "pk-choice" }, el("span", { class: "pk-ico" }, icon("g-download")),
          el("span", { class: "pk-txt" }, el("b", {}, t("pk_th_base").replace("%s", th.name)),
            el("small", {}, t(th.id === "fliperos" ? "pk_th_base_original" : "pk_th_base_example"))));
        if (th.version) b.append(el("span", { class: "pk-count" }, "v" + th.version));
        b.addEventListener("click", () => { location.href = "/api/themes/download?id=" + encodeURIComponent(th.id); });
        return b;
      });
      box.replaceChildren(
        ...(download.length ? [el("p", { class: "pk-q" }, t("pk_th_base_q")), el("div", { class: "pk-choices" }, ...download)] : []),
        el("p", { class: "pk-q" }, t("pk_th_make_q")),
        el("div", { class: "pk-choices" },
          choice("px-edit", t("pk_th_editor"), t("pk_th_editor_sub"), open("/themesim.html")),
          choice("g-info", t("pk_th_guide"), t("pk_th_guide_sub"), open("https://github.com/juniorterin/fliperOS/wiki/Themes"))));
    };
    draw();
    pkThemesLoad().then(() => { if (cg.route.kind === "themes" && cg.route.page === "create") draw(); }).catch(() => {});
    return;
  }
  if (page === "upload") {
    if (!cg.el.thUpload) cg.el.thUpload = pkThemeUpload();
    box.replaceChildren(cg.el.thUpload.upload, cg.el.thUpload.progress);
    return;
  }
  box.replaceChildren(loader(t("cg_loading")));
  pkThemesLoad().then(() => pkThemesDraw()).catch(() => {});
}

// Os temas em cartoes: a previa, a versao, as partes, a descricao; usar (todas as partes dele), baixar e apagar.
function pkThemesDraw() {
  const box = cg.el.themes;
  if (cg.route.kind !== "themes" || cg.route.page !== "mine") return;
  const data = cg.themes || {};
  const cards = (data.themes || []).map((th) => {
    const desc = (th.description || {})[lang] || (th.description || {}).en || "";
    const tag = th.error ? { cls: "bad", text: t("cg_problem_1") }
      : th.active.length ? { cls: "ok", text: t("pk_th_active") } : { cls: "new", text: t("pk_th_installed") };
    const actions = [];
    if (!th.error) {
      const off = th.parts.filter((p) => !th.active.includes(p));
      const use = el("button", { type: "button", class: "btn small cg-main" + (off.length ? "" : " ghost") },
        icon(off.length ? "g-play" : "g-check"), off.length ? t("pk_th_use") : t("pk_th_active"));
      use.disabled = !off.length;
      if (off.length) use.addEventListener("click", async () => {
        for (const p of off) {
          const r = await api("/api/themes", { method: "POST", body: JSON.stringify({ action: "activate", part: p, id: th.id }) });
          if (!r.ok) return toast((await r.json().catch(() => ({}))).error || r.statusText, "bad");
        }
        toast(t("pk_th_used").replace("%s", th.name), "ok");
        pkThemesLoad().then(() => pkThemesDraw()).catch(() => {});
      });
      actions.push(use);
      actions.push(cgIconButton("g-download", t("cg_download") + ": " + th.name, () => {
        location.href = "/api/themes/download?id=" + encodeURIComponent(th.id);
      }));
    }
    if (th.origin !== "system") {
      actions.push(cgIconButton("px-remove", t("th_delete").replace("%s", th.name), async () => {
        if (!(await ask({ title: th.name, text: t("th_delete_ask").replace("%s", th.name), yes: t("fe_delete"), danger: true }))) return;
        const r = await api("/api/themes", { method: "POST", body: JSON.stringify({ action: "remove", id: th.id }) });
        if (!r.ok) return toast((await r.json().catch(() => ({}))).error || r.statusText, "bad");
        toast(t("th_deleted").replace("%s", th.name), "ok");
        pkThemesLoad().then(() => pkThemesDraw()).catch(() => {});
      }));
    }
    const card = cgCard({ name: th.name, file: th.id, snap: th.preview ? "/api/themes/preview?id=" + encodeURIComponent(th.id) : "", tag,
      problems: th.error ? [(lang === "pt" && th.text_pt) || th.text || th.error] : [] }, actions);
    const facts = card.querySelector(".cg-cfacts");
    if (facts && !th.error) {
      if (th.version) facts.append(el("span", { class: "tag on" }, "v" + th.version));
      for (const p of th.parts) facts.append(el("span", { class: "tag" + (th.active.includes(p) ? " on" : "") }, t("th_part_" + p)));
      if (th.vertical) facts.append(el("span", { class: "tag" }, t("pk_th_vertical")));
    }
    const body = card.querySelector(".cg-cbody");
    if (body && !th.error) body.append(el("div", { class: "cg-ccat" }, [th.author, desc].filter(Boolean).join(" · ")));
    return card;
  });
  const parts = [];
  if (data.error) parts.push(el("p", { class: "error" }, data.error));
  if (data.engine !== "web") parts.push(el("p", { class: "pk-note" }, icon("px-alert"), t("pk_th_engine_off")));
  parts.push(el("p", { class: "dim cg-folder" }, t("pk_th_folder")), el("div", { class: "cg-cards" }, ...cards));
  for (const z of data.broken || []) {
    const dismiss = cgIconButton("g-close", t("th_dismiss").replace("%s", z.zip), async () => {
      const r = await api("/api/themes", { method: "POST", body: JSON.stringify({ action: "dismiss", id: z.zip }) });
      if (!r.ok) toast((await r.json().catch(() => ({}))).error || r.statusText, "bad");
      pkThemesLoad().then(() => pkThemesDraw()).catch(() => {});
    });
    parts.push(el("p", { class: "pk-note bad" }, el("b", {}, z.zip), " ",
      z.text === "waiting" ? t("th_waiting") : t("th_zip_bad").replace("%s", (lang === "pt" && z.text_pt) || z.text || "?"), dismiss));
  }
  box.replaceChildren(...parts);
}

// Enviar temas: a area de soltar e o quadro do envio; cada zip se instala ao chegar (/api/themes/upload).
function pkThemeUpload() {
  const input = el("input", { type: "file", multiple: "", hidden: "", accept: ".zip,application/zip" });
  const drop = el("div", { class: "cg-drop", tabindex: "0", role: "button" },
    icon("g-upload"), el("strong", {}, t("pk_th_drop_title")), el("span", { class: "dim" }, t("pk_th_drop_sub")));
  const progress = el("div", { class: "cg-progress" });
  const send = async (files) => {
    if (cgUp || !files.length) return;
    const good = files.filter((f) => f.name.toLowerCase().endsWith(".fliperos-theme.zip") && f.size <= 300 * 1024 * 1024);
    if (good.length < files.length) toast(t("th_only_zip"), "bad");
    await cgUploadRun(progress, good, async () => {
      for (const f of good) {
        if (cgUp && cgUp.cancelled) break;
        cgUp.begin(f);
        const res = await cgPostFile("/api/themes/upload?name=" + encodeURIComponent(f.name), f, (frac) => cgUp.progress(f, frac), true);
        const ok = res.status === 200;
        cgUp.end(f, ok);
        if (ok) {
          cgUp.keep([f]);
          toast(t("th_installed").replace("%s", res.data.installed.name + " " + (res.data.installed.version || "")), "ok");
        } else if (!cgUp.cancelled) toast(f.name + ": " + ((res.data && res.data.error) || res.status || "network error"), "bad");
      }
    });
    cg.themes = null;
  };
  input.addEventListener("change", () => { const files = [...input.files]; input.value = ""; send(files).catch(() => {}); });
  drop.addEventListener("click", () => input.click());
  drop.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); input.click(); } });
  drop.addEventListener("dragover", (ev) => { ev.preventDefault(); drop.classList.add("over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", (ev) => {
    ev.preventDefault();
    drop.classList.remove("over");
    send([...(ev.dataTransfer ? ev.dataTransfer.files : [])]).catch(() => {});
  });
  const upload = el("div", { class: "cg-upload" }, drop, el("div", { class: "cg-uopts" }, el("span", { class: "dim cg-uhint" }, t("pk_th_upload_hint"))), input);
  return { upload, progress };
}

// A estrutura do pacote, sempre a mesma: JOGO.fliperos-customgame.zip com
// JOGO.cfg, a arte, o .key, o .ppdb e a pasta JOGO/, num exemplo (o Street
// Fighter 4), com o cfg dele e o que cada chave e. A mesma estrutura numa
// pasta (o zip aberto) preenche a arte sozinha ao escolher a pasta.
const CG_EXAMPLE = "Street Fighter 4";
// O cfg do exemplo (as chaves do config/fliperos-customgame check_cfg).
const CG_EXAMPLE_CFG = [["name", CG_EXAMPLE], ["platform", "windows"], ["exe", "StreetFighterIV.exe"], ["mode", "480i"],
  ["category", "Fighter / Versus"], ["controls", "joy8"], ["buttons", "6"], ["players", "2"], ["year", "2008"], ["developer", "Capcom"]];
const CG_CFG_KEYS = ["name", "platform", "exe", "command", "mode", "category", "controls", "buttons", "players", "year", "developer"];

// Os arquivos do pacote: [rotulo, classe (a cor), chave do texto, extensao no
// nome, obrigatorio].
const CG_FILES = [[".cfg", "t-cfg", "cfg", "cfg", true], [".jpg", "t-img", "jpg", "jpg"], ["logo", "t-logo", "logo", "logo.png"],
  [".mp4", "t-vid", "mp4", "mp4"], [".txt", "t-txt", "txt", "txt"], [".key", "t-key", "key", "key"], [".ppdb", "t-ppdb", "ppdb", "ppdb"]];

// A estrutura do pacote: o zip aberto, cada arquivo com a cor do seu tipo e
// se e obrigatorio, e o cfg de exemplo ao lado, com o que cada chave faz.
function cgStructure() {
  const game = CG_EXAMPLE;
  const need = (on) => el("span", { class: "cg-need" + (on ? " on" : "") }, t(on ? "cg_required" : "cg_optional"));
  const file = (label, cls, key, ext, required) => el("li", { class: "cg-file " + cls },
    el("span", { class: "cg-ext" }, label),
    el("span", { class: "cg-fname" }, el("code", {}, game + (ext ? "." + ext : "/")), el("small", {}, t("cg_tree_" + key))),
    need(required));
  const cfg = el("pre", { class: "cg-cfg" }, ...CG_EXAMPLE_CFG.flatMap(([k, v]) =>
    [el("span", { class: "cg-k" }, k), el("span", { class: "cg-eq" }, "="), el("span", { class: "cg-v" }, v), "\n"]));
  return el("details", { class: "cg-structure" },
    el("summary", {}, icon("px-install"), el("b", {}, t("cg_structure")), el("code", { class: "cg-zipname" }, t("cg_game_word") + CG_SUFFIX),
      icon("g-chevd")),
    el("div", { class: "cg-anatomy" },
      el("section", { class: "cg-card-files" },
        el("h5", {}, t("cg_example")),
        el("div", { class: "cg-zipbar" }, icon("px-install"), el("code", {}, game + CG_SUFFIX)),
        el("ul", { class: "cg-filelist" }, ...CG_FILES.map((f) => file(...f)), file("/", "t-dir", "folder", "", true))),
      el("section", { class: "cg-card-cfg" },
        el("h5", {}, t("cg_cfg_title")),
        el("div", { class: "cg-cfgfile" }, el("span", { class: "cg-ext" }, ".cfg"), el("code", {}, game + ".cfg"), need(true)),
        cfg,
        el("dl", { class: "cg-cfg-keys" }, ...CG_CFG_KEYS.flatMap((k) => [el("dt", {}, el("code", {}, k)),
          el("dd", {}, t("cg_cfg_" + k).replace("%s", game + "/"))])))),
    el("p", { class: "cg-structure-note" }, icon("g-info"), el("span", {}, t("cg_structure_note"))));
}

async function cgLoad() {
  if (!cg.el) return;
  // O describe do Setup (que tambem move os pacotes de antes para a pasta
  // deles) e, depois, os cartoes dos pacotes.
  const res = await api("/api/customgames");
  const info = await res.json().catch(() => ({}));
  if (!res.ok) {
    cg.el.games.replaceChildren(el("p", { class: "error" }, info.error || res.statusText));
    cg.el.games.dataset.built = "";
    if (!cg.el.create.dataset.built) cg.el.create.replaceChildren(el("p", { class: "error" }, info.error || res.statusText));
    return;
  }
  const pres = await api("/api/customgames/packages");
  cg.packages = pres.ok ? ((await pres.json().catch(() => ({}))).packages || []) : [];
  cg.info = info;
  // O grupo de quem instala: o ultimo usado (o Setup tambem o lembra).
  if (!cg.installGroup || !cgGroups().includes(cg.installGroup)) cg.installGroup = info.last_group || cgGroups()[0] || "";
  cgRenderGames();
  cgRenderCreate();
  cg.loaded = true;
  pkShow();
  if (typeof rpLoad === "function") rpLoad().catch(() => {});
}

// Os grupos que existem.
function cgGroups() {
  return ((cg.info && cg.info.groups) || []).map((g) => g.name);
}

// Cria o grupo (a pasta dele) e o poe na lista, sem esperar a pagina ler de novo.
// A ficha pede o nome e ja deixa escolher o logotipo (subir uma imagem ou um dos
// que o FliperOS tem); ele so e gravado depois que a pasta existe. Resolve com o
// nome, ou null se a pessoa desistiu. Tem o proprio dialogo: ela tambem abre de
// dentro de outra ficha (o grupo de um jogo), que usa o cgDialog.
function cgNewGroup() {
  return new Promise((resolve) => {
    const dlg = el("dialog", { class: "ask cg-dialog" });
    let answered = false;
    const finish = (name) => {
      if (answered) return;
      answered = true;
      dlg.close();
      dlg.remove();
      resolve(name);
    };
    dlg.addEventListener("close", () => finish(null));
    const name = el("input", { type: "text", value: "", maxlength: "255", autocomplete: "off", spellcheck: "false", "aria-label": t("cg_group_name") });
    const logo = cgLogoField("");
    const make = el("button", { type: "submit", class: "btn" }, icon("g-plus"), t("cg_group_create"));
    const cancel = el("button", { type: "button", class: "btn ghost" }, t("cg_cancel"));
    cancel.addEventListener("click", () => finish(null));
    const form = el("form", { class: "cg-form", method: "dialog" }, el("h3", {}, t("cg_new_group")),
      el("label", { class: "cg-field" }, el("span", {}, t("cg_group_name")), name, el("small", { class: "dim" }, t("cg_group_ask"))),
      logo.node,
      el("footer", {}, cancel, make));
    form.addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const fresh = name.value.trim();
      if (!fresh) { name.focus(); return; }
      if (!cgValidName(fresh)) { toast(t("cg_f_group") + ": / | .", "bad"); return; }
      make.disabled = true;
      try {
        const res = await api("/api/customgames/group", { method: "POST", body: JSON.stringify({ name: fresh }) });
        if (!res.ok) { toast((await res.json().catch(() => ({}))).error || res.statusText, "bad"); return; }
        let hasLogo = false;
        if (logo.change) {
          // O grupo ja existe: se a imagem nao serve, ele fica sem logotipo e a pessoa escolhe outro na ficha dele.
          const body = { name: fresh };
          if (logo.change.logo) body.logo = logo.change.logo;
          else if (logo.change.system) body.system = logo.change.system;
          const set = await api("/api/customgames/group-logo", { method: "POST", body: JSON.stringify(body) });
          hasLogo = set.ok;
          if (!set.ok) toast((await set.json().catch(() => ({}))).error || set.statusText, "bad");
          cgLogoStamp = Date.now();
        }
        if (cg.info && !cgGroups().includes(fresh)) cg.info.groups.push({ name: fresh, count: 0, icon: "", logo: hasLogo });
        finish(fresh);
      } finally {
        make.disabled = false;
      }
    });
    dlg.append(form);
    document.body.append(dlg);
    dlg.showModal();
    name.focus();
  });
}

const cgValidName = (s) => !!s && !!s.trim() && !/[/|\n]/.test(s) && !s.startsWith(".");
const cgModeLabel = (mode) => ((cg.info.modes || []).find((m) => m.value === mode) || { label: mode || "?" }).label;

// ── A aba Jogos ──
// Em cima, o envio de um pacote (ele ja se instala no grupo escolhido) e o
// filtro; depois os pacotes que faltam instalar (os novos, os que mudaram e
// os que nao servem) e os grupos, cada um com os cartoes dos jogos
// instalados. Cada cartao abre o jogo, edita (um dialogo), baixa o pacote com
// o que o jogo tem agora e apaga.

const CG_GROUP_PAGE = 12;
const CG_VIEW = "fliperos-cg-games-view";
const CG_SORTS = ["name", "year", "type"];
const CG_STATES = ["installed", "new", "update", "bad"];
const CG_STATE_ORDER = { new: 0, update: 1, bad: 2, installed: 3 };

function cgView() {
  if (!cg.view) {
    cg.view = { query: "", group: "", state: "", platform: "", sort: "name" };
    try { Object.assign(cg.view, JSON.parse(localStorage.getItem(CG_VIEW) || "{}"), { query: "" }); } catch (e) { /* sem armazenamento */ }
    if (!CG_SORTS.includes(cg.view.sort)) cg.view.sort = "name";
  }
  return cg.view;
}

function cgViewSave() {
  const v = cgView();
  try { localStorage.setItem(CG_VIEW, JSON.stringify({ group: v.group, state: v.state, platform: v.platform, sort: v.sort })); } catch (e) { /* sem armazenamento */ }
}

// A parte que nao muda a cada leitura: o envio do pacote, o filtro (a busca
// nao perde o cursor) e as caixas onde o resto se desenha.
// O convite para o grupo do Telegram, onde a comunidade troca pacotes (de jogos
// de PC na aba PC Games, de ROMs na aba ROMs), e para o servidor do Discord, onde
// o card de cada pacote do grupo aparece no canal dos pacotes.
function cgTelegramNote(kind) {
  return el("div", { class: "cg-telegram" }, icon("l-send"),
    el("span", {}, el("b", {}, t("cg_tg_title_" + kind)), " ", t("cg_tg_text_" + kind)),
    el("a", { class: "btn small", href: "https://t.me/fliperos15khz", target: "_blank", rel: "noopener" }, t("link_telegram")),
    el("a", { class: "btn small", href: "https://discord.gg/cTmuAKZnht", target: "_blank", rel: "noopener" }, t("link_discord")));
}

function cgBuildGames() {
  const v = cgView();
  // Sem accept: alem do .zip ha as partes de um pacote dividido (.zip.001, .002...), que nenhum filtro de extensao cobre.
  const zipInput = el("input", { type: "file", multiple: "", hidden: "" });
  zipInput.addEventListener("change", () => {
    const files = [...zipInput.files];
    zipInput.value = "";
    cgUploadFiles(files).catch(() => {});
  });
  const drop = el("div", { class: "cg-drop", tabindex: "0", role: "button", title: t("cg_zip_name_rule") },
    icon("g-upload"), el("strong", {}, t("cg_drop_title")), el("span", { class: "dim" }, t("cg_drop_sub")));
  drop.addEventListener("click", () => zipInput.click());
  drop.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); zipInput.click(); } });
  let depth = 0;
  drop.addEventListener("dragenter", (ev) => { ev.preventDefault(); depth++; drop.classList.add("over"); });
  drop.addEventListener("dragover", (ev) => { ev.preventDefault(); });
  drop.addEventListener("dragleave", () => { if (--depth <= 0) { depth = 0; drop.classList.remove("over"); } });
  drop.addEventListener("drop", (ev) => {
    ev.preventDefault();
    depth = 0;
    drop.classList.remove("over");
    cgUploadFiles([...(ev.dataTransfer ? ev.dataTransfer.files : [])]).catch(() => {});
  });
  // Onde o pacote enviado se instala, e se o zip sai depois (o gabinete guarda a
  // pasta do jogo; o zip so serve para levar o jogo a outro lugar, e se refaz).
  cg.el.dropGroup = el("span", { class: "cg-dropgroup" });
  const keepBox = el("input", { type: "checkbox", "aria-label": t("cg_delete_zip_after") });
  try { keepBox.checked = localStorage.getItem(CG_DELETE_ZIP) === "1"; } catch (e) { /* sem armazenamento */ }
  keepBox.addEventListener("change", () => { try { localStorage.setItem(CG_DELETE_ZIP, keepBox.checked ? "1" : "0"); } catch (e) { /* sem armazenamento */ } });
  cg.el.deleteZip = keepBox;
  cg.el.progress = el("div", { class: "cg-progress" });
  cg.el.upload = el("div", { class: "cg-upload" }, drop,
    el("div", { class: "cg-uopts" }, el("label", { class: "cg-uopt" }, el("span", {}, t("cg_install_into")), cg.el.dropGroup),
      el("label", { class: "check cg-uopt" }, keepBox, el("span", {}, t("cg_delete_zip_after"))), el("span", { class: "dim cg-uhint" }, t("cg_upload_hint"))),
    zipInput);
  // O filtro e a ordem.
  const search = el("input", { type: "search", placeholder: t("cg_search"), "aria-label": t("cg_search"), value: v.query });
  search.addEventListener("input", () => { v.query = search.value; cgDrawGames(); });
  const select = (key, label) => {
    const s = el("select", { "aria-label": label });
    s.addEventListener("change", () => { v[key] = s.value; cgViewSave(); cgDrawGames(); });
    return s;
  };
  const fill = (s, options, value) => { s.replaceChildren(...options.map(([val, label]) => el("option", { value: val }, label))); s.value = options.some(([val]) => val === value) ? value : ""; };
  cg.el.fGroup = select("group", t("cg_f_group"));
  const fState = select("state", t("cg_pkg_state"));
  fill(fState, [["", t("cg_pkg_all")], ...CG_STATES.map((s) => [s, t("cg_state_" + s)])], v.state);
  const fType = select("platform", t("cg_f_platform"));
  fill(fType, [["", t("cg_pkg_all_types")], ...CG_PLATFORMS.map((p) => [p, t("cg_" + p).replace(/ \(.*/, "")])], v.platform);
  const fSort = select("sort", t("cg_pkg_sort"));
  fill(fSort, CG_SORTS.map((s) => [s, t("cg_sort_" + s)]), v.sort);
  const newGroup = el("button", { type: "button", class: "btn ghost small cg-newgroup" }, icon("g-plus"), t("cg_new_group"));
  newGroup.addEventListener("click", () => cgNewGroup().then((name) => { if (name) { toast(t("cg_group_made").replace("%s", name), "ok"); cgLoad().catch(() => {}); } }));
  cg.el.tools = el("div", { class: "cg-pkgtools cg-filters" }, search, cg.el.fGroup, fState, fType, fSort, newGroup);
  cg.el.incoming = el("section", { class: "cg-sec cg-incoming" });
  cg.el.list = el("div", { class: "cg-list" });
  cg.el.packed = el("section", { class: "cg-sec" });
  cg.el.games.replaceChildren(cgTelegramNote("pc"), cg.el.upload, cg.el.progress, cg.el.tools, cg.el.incoming, cg.el.list, cg.el.packed);
  cg.el.games.dataset.built = "1";
}

function cgRenderGames() {
  if (!cg.el.games.dataset.built) cgBuildGames();
  const v = cgView();
  // Os dropdowns que dependem dos grupos que existem.
  const groups = cgGroups();
  if (v.group && !groups.includes(v.group)) { v.group = ""; cgViewSave(); }
  cg.el.fGroup.replaceChildren(el("option", { value: "" }, t("cg_all_groups")), ...groups.map((g) => el("option", { value: g }, g)));
  cg.el.fGroup.value = v.group;
  cg.el.dropGroup.replaceChildren(cgGroupSelect(cg.installGroup, (value) => { cg.installGroup = value; }));
  cgDrawGames();
  cgRenderPacked();
}

// O que o filtro deixa: os jogos instalados e os pacotes que faltam instalar.
function cgFiltered() {
  const v = cgView();
  const q = v.query.trim().toLowerCase();
  const hit = (...fields) => !q || fields.some((s) => (s || "").toLowerCase().includes(q));
  const byName = (a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: "base" });
  const order = {
    name: byName,
    year: (a, b) => (b.year || "").localeCompare(a.year || "") || byName(a, b),
    type: (a, b) => (a.platform || "").localeCompare(b.platform || "") || byName(a, b),
  }[v.sort] || byName;
  const games = (cg.info.games || []).filter((g) => (!v.state || v.state === "installed") && (!v.group || g.group === v.group) &&
    (!v.platform || g.platform === v.platform) && hit(g.name, g.category, g.developer, g.year, g.group)).sort(order);
  const incoming = (cg.packages || []).filter((p) => p.state !== "installed" && (!v.state || p.state === v.state) &&
    (!v.group || p.group === v.group) && (!v.platform || p.platform === v.platform) &&
    hit(p.name, p.file, p.category, p.developer, p.group)).sort((a, b) => (CG_STATE_ORDER[a.state] - CG_STATE_ORDER[b.state]) || byName(a, b));
  return { games, incoming, filtering: !!(q || v.group || v.state || v.platform) };
}

function cgDrawGames() {
  if (!cg.info || !cg.el.list) return;
  const { games, incoming, filtering } = cgFiltered();
  const groups = cg.info.groups || [];
  cgDrawIncoming(incoming);
  const shown = groups.filter((g) => !filtering || games.some((x) => x.group === g.name));
  let body;
  if (!groups.length && !incoming.length) body = [el("p", { class: "dim cg-empty" }, t("cg_empty"))];
  else if (!shown.length && !incoming.length) body = [el("p", { class: "dim cg-empty" }, t("cg_pkg_none_match"))];
  else body = shown.map((g) => cgGroupSection(g, games.filter((x) => x.group === g.name), filtering));
  cg.el.list.replaceChildren(...body);
  // O jogo ou o pacote que acabou de chegar: o cartao dele pisca e aparece.
  if (cg.highlight) {
    const card = cg.el.games.querySelector('[data-key="' + CSS.escape(cg.highlight) + '"]');
    if (card) { cg.highlight = ""; card.classList.add("flash"); card.scrollIntoView({ behavior: "smooth", block: "center" }); }
  }
}

// Os pacotes que faltam instalar, acima dos grupos: o novo (com o grupo para
// escolher), o que mudou desde a instalacao e o que nao serve.
function cgDrawIncoming(incoming) {
  const box = cg.el.incoming;
  box.hidden = !incoming.length;
  if (!incoming.length) { box.replaceChildren(); return; }
  const fresh = incoming.filter((p) => p.state === "new" || p.state === "update");
  const head = el("h4", {}, t("cg_incoming"), el("span", { class: "dim" }, String(incoming.length)));
  if (fresh.length > 1) {
    const group = cgGroupSelect(cg.installGroup, (value) => { cg.installGroup = value; });
    const all = el("button", { type: "button", class: "btn small" }, icon("px-install"), t("cg_install_all_new").replace("%n", fresh.length));
    all.addEventListener("click", () => cgInstallAll(fresh, group.value).catch(() => {}));
    head.append(el("span", { class: "cg-allgroup" }, el("span", { class: "dim" }, t("cg_in_group")), group, all));
  }
  box.replaceChildren(head, el("p", { class: "dim cg-folder" }, t("cg_incoming_note").replace("%s", cgPackagesWhere())),
    el("div", { class: "cg-cards" }, ...incoming.map(cgPackageCard)));
}

// Um grupo: o nome e o logotipo (a ficha de editar abre os dois), a contagem,
// o apagar, e os cartoes dos jogos; com mais de uma pagina, um botao mostra o resto.
function cgGroupSection(g, mine, filtering) {
  const edit = el("button", { type: "button", class: "icon-btn small", title: t("cg_group_edit"), "aria-label": t("cg_group_edit") + ": " + g.name },
    icon("px-edit"));
  edit.addEventListener("click", () => cgEditGroup(g).catch(() => {}));
  const del = el("button", { type: "button", class: "icon-btn small cg-gdel", title: t("cg_group_delete"),
    "aria-label": t("cg_group_delete") + ": " + g.name }, icon("px-remove"));
  del.addEventListener("click", () => cgDeleteGroup(g.name).catch(() => {}));
  const limit = filtering ? Infinity : cg.shown[g.name] || CG_GROUP_PAGE;
  // O numero e o de jogos que o clique mostra; o que ainda falta vai entre parenteses.
  const left = mine.length - limit, step = Math.min(24, left);
  const more = mine.length > limit ? el("button", { type: "button", class: "btn ghost small cg-more" },
    t("cg_show_more_of").replace("%n", step).replace("%r", left)) : "";
  if (more) more.addEventListener("click", () => { cg.shown[g.name] = limit + step; cgDrawGames(); });
  return el("section", { class: "cg-group" },
    el("h4", {}, g.name, g.logo ? el("img", { class: "cg-glogo", src: cgGroupLogoUrl(g.name), alt: "" }) : "",
      el("span", { class: "dim" }, mine.length === 1 ? t("cg_game_1") : t("cg_games_n").replace("%n", mine.length)),
      el("span", { class: "cg-gtools" }, edit, del)),
    mine.length ? el("div", { class: "cg-cards" }, ...mine.slice(0, limit).map(cgGameCard)) : el("p", { class: "dim cg-empty" }, t("cg_group_empty")),
    more);
}

// O logotipo do grupo (GRUPO/.logo.png): de uma cor so, como o dos sistemas, o
// que o marquee e a tira do frontend mostram. O painel o desenha pelo mesmo
// caminho do marquee (/api/marquee/logo); o numero no fim e para o navegador
// pedir de novo quando a pessoa troca o logotipo.
let cgLogoStamp = Date.now();
const cgGroupLogoUrl = (name) => "/api/marquee/logo?name=" + encodeURIComponent(name) + "&v=" + cgLogoStamp;

// cgLogoField(url): o campo do logotipo de um grupo, o mesmo na ficha de editar e
// na de grupo novo. O logotipo e uma imagem subida (so o desenho dela conta), um
// dos que o FliperOS ja tem, numa lista com a previa, ou nenhum. url e o logotipo
// que o grupo ja tem ("" sem nenhum). Devolve o no e, em .change, o que a pessoa
// pediu: undefined fica como esta, null tira, {logo: id} sobe, {system} escolhe
// da lista.
function cgLogoField(url) {
  const logos = (cg.info && cg.info.logos) || [];
  let change;
  const now = el("div", { class: "cg-logo-now" });
  const remove = el("button", { type: "button", class: "btn ghost small" }, icon("g-trash"), t("cg_logo_remove"));
  const showNow = () => {
    let src = "";
    if (change === undefined) src = url;
    else if (change && change.logo) src = cgStagedUrl(change.logo);
    else if (change && change.system) src = "/api/marquee/logo?system=1&name=" + encodeURIComponent(change.system);
    now.replaceChildren(src ? el("img", { src, alt: "" }) : el("span", { class: "dim" }, t("cg_logo_none")),
      change !== undefined ? el("small", { class: "cg-logo-pending" }, t("cg_logo_changed")) : "");
    remove.hidden = !src;
  };
  const file = el("input", { type: "file", accept: "image/png,image/jpeg,image/webp", hidden: "" });
  const upload = el("button", { type: "button", class: "btn small" }, icon("g-upload"), t("cg_logo_upload"));
  upload.addEventListener("click", () => file.click());
  file.addEventListener("change", async () => {
    const picked = file.files && file.files[0];
    file.value = "";
    if (!picked) return;
    upload.disabled = true;
    const out = await cgPostFile("/api/customgames/stage?kind=logo&name=" + encodeURIComponent(picked.name), picked, null, true);
    upload.disabled = false;
    if (out.status !== 200) { toast(t("cg_art_too_big").replace("%s", picked.name) + (out.data.error ? " " + out.data.error : ""), "bad"); return; }
    change = { logo: out.data.id };
    showNow();
  });
  const select = el("select", { class: "cg-logo-select", "aria-label": t("cg_logo_pick") },
    el("option", { value: "" }, t("cg_logo_pick")), ...logos.map((l) => el("option", { value: l.value }, l.label)));
  const use = el("button", { type: "button", class: "btn small", disabled: "" }, t("cg_logo_use"));
  select.addEventListener("change", () => { use.disabled = !select.value; });
  use.addEventListener("click", () => { change = { system: select.value }; showNow(); });
  remove.addEventListener("click", () => { change = null; showNow(); });
  showNow();
  const node = el("div", { class: "cg-field" }, el("span", {}, t("cg_group_logo")), el("small", { class: "dim" }, t("cg_group_logo_note")), now,
    el("div", { class: "cg-logo-row" }, upload, remove, file),
    el("small", { class: "dim" }, t("cg_logo_or")),
    el("div", { class: "cg-logo-row" }, select, use));
  return { node, get change() { return change; } };
}

// Editar o grupo: o nome e o logotipo numa ficha so; nada e gravado antes de
// Gravar. Renomear leva a pasta, as midias, os jogos instalados e o que vai com
// o nome (o Setup faz tudo e refaz os frontends).
async function cgEditGroup(g) {
  const dlg = cgDialog();
  const name = el("input", { type: "text", value: g.name, maxlength: "255", autocomplete: "off", spellcheck: "false", "aria-label": t("cg_group_name") });
  const logo = cgLogoField(g.logo ? cgGroupLogoUrl(g.name) : "");
  const save = el("button", { type: "submit", class: "btn" }, icon("px-save"), t("cg_save"));
  const cancel = el("button", { type: "button", class: "btn ghost" }, t("cg_cancel"));
  cancel.addEventListener("click", () => dlg.close());
  const form = el("form", { class: "cg-form", method: "dialog" }, el("h3", {}, t("cg_group_edit_title").replace("%s", g.name)),
    el("label", { class: "cg-field" }, el("span", {}, t("cg_group_name")), name, el("small", { class: "dim" }, t("cg_rename_note"))),
    logo.node,
    el("footer", {}, cancel, save));
  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const fresh = name.value.trim();
    if (!fresh) { name.focus(); return; }
    if (/[/|]/.test(fresh) || fresh.startsWith(".")) { toast(t("cg_rename_bad"), "bad"); return; }
    save.disabled = true;
    try {
      let target = g.name;
      if (fresh !== g.name) {
        const res = await api("/api/customgames/group-rename", { method: "POST", body: JSON.stringify({ name: g.name, new_name: fresh }) });
        if (!res.ok) { toast((await res.json().catch(() => ({}))).error || res.statusText, "bad"); return; }
        target = fresh;
        if (cg.installGroup === g.name) cg.installGroup = fresh;
        const view = cgView();
        if (view.group === g.name) { view.group = fresh; cgViewSave(); }
        toast(t("cg_renamed").replace("%s", g.name).replace("%s", fresh));
      }
      const change = logo.change;
      if (change !== undefined) {
        const body = { name: target };
        if (change && change.logo) body.logo = change.logo;
        else if (change && change.system) body.system = change.system;
        const res = await api("/api/customgames/group-logo", { method: "POST", body: JSON.stringify(body) });
        if (!res.ok) { toast((await res.json().catch(() => ({}))).error || res.statusText, "bad"); }
        cgLogoStamp = Date.now();
      }
      dlg.close();
      cgLoad().catch(() => {});
    } finally {
      save.disabled = false;
    }
  });
  dlg.replaceChildren(form);
  dlg.showModal();
  name.focus();
  name.select();
}

// Apagar o grupo inteiro: o Setup diz antes o que vai junto (as pastas dos
// jogos, os pacotes da pasta dele, outros arquivos); as pastas e os pacotes
// so saem se a pessoa disser (os pacotes mantidos voltam a ~/roms/custom).
async function cgDeleteGroup(name) {
  const res = await api("/api/customgames/group-info", { method: "POST", body: JSON.stringify({ name }) });
  const info = await res.json().catch(() => ({}));
  if (!res.ok) { toast(info.error || res.statusText, "bad"); return; }
  const n = (key) => parseInt(info[key] || "0", 10) || 0;
  const games = n("games"), folders = n("folders"), packages = n("packages"), others = n("others");
  let text = t(games === 0 ? "cg_gdel_ask_0" : games === 1 ? "cg_gdel_ask_1" : "cg_gdel_ask").replace("%s", name).replace("%n", games);
  if (others) text += " " + t("cg_gdel_others").replace("%s", (info.other || "") + (others > 5 ? " (+" + (others - 5) + ")" : ""));
  if (!(await ask({ title: t("cg_group_delete") + ": " + name, text, yes: t("cg_delete"), danger: true }))) return;
  let all = false;
  if (folders || packages) {
    const what = [folders ? t("cg_gdel_folders") : "", packages ? t("cg_gdel_packages") : ""].filter(Boolean).join(t("cg_and"));
    all = await ask({ title: t("cg_group_delete") + ": " + name,
      text: t("cg_gdel_all_ask").replace("%s", what) + (packages ? " " + t("cg_gdel_pkg_note").replace("%s", cgPackagesWhere()) : ""),
      yes: t("cg_gdel_all"), no: t("cg_gdel_keep"), danger: true });
  }
  const task = await cgTask("/api/customgames/group-delete", { name, all });
  if (task && task.rc === 0) {
    if (cg.installGroup === name) cg.installGroup = "";
    toast(t("cg_deleted").replace("%s", name), "ok");
  }
}

// ── O cartao de um jogo instalado ──
// O cartao completo (cgCard: imagem e video ao passar o mouse, logotipo, tipo,
// modo, controles, ano e desenvolvedora, categoria, o texto, .key e .ppdb) e, no rodape, o
// botao Jogar e os icones de editar, baixar o pacote e o menu (instalar de novo,
// apagar o pacote, apagar o jogo).

// O pacote da pasta deles que e deste jogo (o que ele foi instalado, ou o que o
// Baixar fez), ou null.
const cgPackageOf = (game) => (cg.packages || []).find((p) => p.group === game.group && p.name === game.name &&
  (p.state === "installed" || p.state === "update")) || null;

function cgGameCard(game) {
  const system = "custom/" + game.group;
  const media = game.media || [];
  const url = (kind) => mediaUrl(system, game.name, kind);
  const pkg = cgPackageOf(game);
  const tag = pkg && pkg.state === "update" ? { cls: "warn", text: t("cg_newer_pkg") } : null;
  const card = cgCard({ name: game.name, platform: game.platform, mode: game.mode, category: game.category, controls: game.controls,
    year: game.year, developer: game.developer, buttons: game.buttons, players: game.players, snap: url("snap"),
    logo: media.includes("logo") ? url("logo") : "", video: media.includes("preview") ? url("preview") : "",
    text: media.includes("texto") ? url("texto") : "", key: game.key, ppdb: game.ppdb, tag, size: pkg ? pkg.size : 0,
    sizeLabel: "cg_pkg_size" }, cgGameActions(game, pkg));
  card.dataset.key = game.group + "/" + game.name;
  return card;
}

// Um botao so de icone do rodape do cartao (o nome no balao e no aria-label).
function cgIconButton(glyph, label, fn, cls) {
  const b = el("button", { type: "button", class: "icon-btn small cg-ibtn" + (cls ? " " + cls : ""), title: label, "aria-label": label }, icon(glyph));
  b.addEventListener("click", (ev) => { ev.stopPropagation(); fn(); });
  return b;
}

function cgGameActions(game, pkg) {
  const kind = game.platform;
  const packed = kind === "windows" || kind === "native";
  const play = el("button", { type: "button", class: "btn small cg-main" }, icon("g-play"), t("cg_play"));
  play.addEventListener("click", () => cgPlay(game));
  const out = [play];
  if (kind !== "script") out.push(cgIconButton("px-edit", t("cg_edit") + ": " + game.name, () => cgEditGame(game).catch(() => {})));
  if (packed) out.push(cgIconButton("g-download", t("cg_download_pkg") + ": " + game.name, () => cgDownloadGame(game).catch(() => {})));
  const items = [];
  if (packed) items.push(["g-refresh", t("cg_repack"), () => cgDownloadGame(game, true)]);
  if (pkg) {
    items.push(["px-install", t("cg_install_again"), () => cgReinstall(game, pkg)]);
    items.push(["g-trash", t("cg_pkg_delete"), () => cgDeletePackage(pkg)]);
  }
  items.push(["px-remove", t("cg_delete_game"), () => cgDelete(game), true]);
  const more = cgIconButton("g-more", t("cg_more"), () => cgMenu(more, items), "cg-more-btn");
  more.setAttribute("aria-haspopup", "menu");
  out.push(more);
  return out;
}

// O menu de um botao: uma lista solta sobre a pagina (o cartao corta o que sai
// dele), fechada ao clicar fora, no Esc ou ao rolar.
function cgMenu(anchor, items) {
  document.querySelectorAll(".cg-menu").forEach((n) => n.remove());
  const close = () => {
    menu.remove();
    document.removeEventListener("pointerdown", outside, true);
    document.removeEventListener("keydown", esc, true);
    window.removeEventListener("scroll", close, true);
    window.removeEventListener("resize", close);
  };
  const outside = (ev) => { if (!menu.contains(ev.target) && !anchor.contains(ev.target)) close(); };
  const esc = (ev) => { if (ev.key === "Escape") { close(); anchor.focus(); } };
  const menu = el("div", { class: "cg-menu", role: "menu" }, ...items.map(([glyph, label, fn, danger]) => {
    const b = el("button", { type: "button", role: "menuitem", class: danger ? "bad" : "" }, icon(glyph), el("span", {}, label));
    b.addEventListener("click", () => { close(); Promise.resolve(fn()).catch(() => {}); });
    return b;
  }));
  document.body.append(menu);
  const r = anchor.getBoundingClientRect();
  const room = window.innerHeight - r.bottom;
  menu.style.right = Math.max(8, window.innerWidth - r.right) + "px";
  if (room >= menu.offsetHeight + 12 || r.top < menu.offsetHeight + 12) menu.style.top = r.bottom + 6 + "px";
  else menu.style.bottom = window.innerHeight - r.top + 6 + "px";
  document.addEventListener("pointerdown", outside, true);
  document.addEventListener("keydown", esc, true);
  window.addEventListener("scroll", close, true);
  window.addEventListener("resize", close);
  const first = menu.querySelector("button");
  if (first) first.focus({ preventScroll: true });
}

async function cgPlay(game) {
  if (!(await ask({ title: game.name, text: t("confirm_launch").replace("%s", game.name), yes: t("cg_play") }))) return;
  const res = await api("/api/launch", { method: "POST", body: JSON.stringify({ system: "custom/" + game.group, game: game.name }) });
  const data = await res.json().catch(() => ({}));
  toast(res.ok ? t("launching").replace("%s", game.name) : data.error || res.statusText, res.ok ? "ok" : "bad");
}

async function cgDelete(game) {
  if (!(await ask({ title: game.name, text: t("cg_delete_ask").replace("%s", game.name).replace("%s", game.group),
    yes: t("cg_delete"), danger: true }))) return;
  let folder = false;
  if (game.platform === "windows" || game.platform === "native") {
    folder = await ask({ title: game.name, text: t("cg_with_folder") + "?", yes: t("cg_with_folder"), no: t("cg_keep_folder"),
      danger: true });
  }
  const res = await api("/api/customgames/delete", { method: "POST", body: JSON.stringify({ group: game.group, name: game.name, folder }) });
  toast(res.ok ? t("cg_deleted").replace("%s", game.name) : (await res.json().catch(() => ({}))).error || res.statusText,
    res.ok ? "ok" : "bad");
  cgLoad().catch(() => {});
}

// O pacote do jogo instalado, com o que ele tem agora (as configuracoes que a
// pessoa mudou depois de instalar, o .key do menu na tela, a arte): o Setup o
// refaz se mudou algo (senao o zip que ja esta na pasta serve), e o navegador
// o baixa. force: refaz de qualquer jeito.
async function cgDownloadGame(game, force) {
  // Um zip com o nome do pacote que nao e o deste jogo como foi instalado (um mais novo esperando na pasta, ou o de
  // outro jogo): o Setup so o troca com force, e a pessoa decide antes.
  const pkg = cgPackageOf(game);
  const other = (cg.packages || []).find((p) => p.file === cgZipOf(game.name));
  if (!force && other && (!pkg || pkg.file !== other.file || pkg.state === "update")) {
    if (!(await ask({ title: game.name, text: t("cg_pack_replace_ask").replace("%s", other.file), yes: t("cg_create_replace"), danger: true }))) return;
    force = true;
  }
  const prog = cgProgress(t("cg_packing").replace("%s", game.name));
  prog.set(0, "…");
  const task = await cgTask("/api/customgames/pack", { group: game.group, name: game.name, force: !!force },
    (tk) => prog.set(tk.pct || 0, (tk.step || "") + (tk.pct ? " · " + Math.round(tk.pct) + "%" : "")));
  const ok = !!task && task.rc === 0;
  prog.end(ok, ok ? t("cg_pack_done").replace("%s", game.name) : (task && (task.error || task.last)) || t("task_fail"));
  if (!ok) return;
  const zip = cgZipOf(game.name);
  // Grande demais para um arquivo do Telegram: em vez de baixar o zip de uma vez, as partes (e o zip inteiro, se a
  // pessoa o quiser).
  const parts = await cgPartsInfo(zip);
  if (parts) {
    const dlg = cgDialog();
    const close = el("button", { type: "button", class: "btn ghost" }, t("close"));
    close.addEventListener("click", () => dlg.close());
    dlg.replaceChildren(el("form", { class: "cg-form", method: "dialog" }, el("h3", {}, game.name), cgPartsBlock(parts),
      el("footer", {}, close, cgDownloadButton(zip))));
    dlg.showModal();
    return;
  }
  const link = el("a", { href: cgDownloadUrl(zip, cgShortZip(zip)), download: cgShortZip(zip), hidden: "" });
  document.body.append(link);
  link.click();
  link.remove();
  toast(t("cg_pack_downloading").replace("%s", cgShortZip(zip)), "ok");
}

// Trocar o jogo pelo que esta no pacote dele (o que se mudou depois de
// instalar se perde).
async function cgReinstall(game, pkg) {
  if (!(await ask({ title: game.name, text: t("cg_reinstall_ask").replace("%s", game.name).replace("%s", pkg.file), yes: t("cg_install_again"),
    danger: true }))) return;
  await cgInstallPackage(pkg, game.group, { replace: true, quiet: true });
}

// ── Editar um jogo instalado ──
// Tudo o que o cfg do jogo diz: o modo, as informacoes, o executavel e o que o abre
// (Windows), o comando (Linux e Comando; o de um comando muda tambem de nome e de grupo),
// o mapa do controle e a arte. As mudancas vao no pacote que a pessoa baixa depois.

async function cgEditGame(game) {
  const row = cgRowFromGame(game);
  const kind = game.platform;
  const dlg = cgDialog();
  // Os arquivos da pasta do jogo (ela montada): o executavel escolhido numa lista.
  if (kind !== "command" && game.folder) {
    try {
      const res = await api("/api/customgames/scan?one=1&path=" + encodeURIComponent(game.folder));
      if (res.ok) {
        const found = await res.json();
        row.exes = found.exes || [];
        row.programs = found.programs || [];
      }
    } catch (e) { /* a pasta nao esta montada: o executavel fica como esta */ }
  }
  if (kind === "windows" && row.exe && !row.exes.includes(row.exe)) row.exes.unshift(row.exe);
  // A arte em cartoes, como no Criar pacote: escolher o arquivo ou capturar a tela do jogo aberto no gabinete.
  const ctl = cgControls(row, { dialog: true, editing: game, runner: kind === "windows", cards: true });
  const fields = kind === "command" ? ["name", "group", "run", "mode", "screen", "crop", "category", "year", "developer", "players", "buttons", "controls", "art"]
    : ["run", "mode", "screen", "crop", "category", "year", "developer", "players", "buttons", "controls", "keys", "art", "wine"];
  if (kind === "command") fields.splice(fields.indexOf("controls") + 1, 0, "keys");
  const keys = el("select", { "aria-label": t("cg_f_keys") },
    el("option", { value: "" }, t(game.key ? "cg_keys_keep_set" : "cg_keys_keep_none")),
    el("option", { value: "clear" }, t("cg_keys_clear")), el("option", { value: "joystick" }, t("cg_keys_joystick")));
  ctl.keys = el("div", { class: "cg-keysel" }, keys, el("small", { class: "dim" }, t("cg_keys_hint")));
  const text = el("textarea", { rows: "3", placeholder: t("cg_ph_text"), "aria-label": t("cg_f_text") });
  const save = el("button", { type: "submit", class: "btn" }, icon("px-save"), t("cg_save"));
  const cancel = el("button", { type: "button", class: "btn ghost" }, t("cg_cancel"));
  cancel.addEventListener("click", () => dlg.close());
  const snap = el("img", { class: "cg-editsnap", alt: "", src: mediaUrl("custom/" + game.group, game.name, "snap") });
  snap.addEventListener("error", () => snap.remove());
  // Prévia e Testar no gabinete, como no Criar pacote: o cartao como o frontend mostra o jogo com o que esta no formulario,
  // e o jogo instalado aberto no gabinete (como esta gravado) com a captura da foto e do video dele para a arte.
  const system = "custom/" + game.group;
  const media = game.media || [];
  const before = { snap: mediaUrl(system, game.name, "snap"), logo: media.includes("logo") ? mediaUrl(system, game.name, "logo") : "",
    video: media.includes("preview") ? mediaUrl(system, game.name, "preview") : "",
    text: media.includes("texto") ? mediaUrl(system, game.name, "texto") : "", key: game.key, ppdb: game.ppdb };
  const previewBox = el("div", { class: "cg-preview", hidden: "" });
  const drawPreview = () => {
    if (previewBox.hidden) return;
    previewBox.replaceChildren(el("h5", {}, t("cg_preview_title")), cgPreviewCard(row, before), el("p", { class: "dim" }, t("cg_preview_note")));
  };
  const preview = el("button", { type: "button", class: "btn ghost", "aria-pressed": "false" }, icon("g-grid"), t("cg_preview"));
  preview.addEventListener("click", () => {
    previewBox.hidden = !previewBox.hidden;
    preview.setAttribute("aria-pressed", String(!previewBox.hidden));
    drawPreview();
    if (!previewBox.hidden) previewBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
  });
  const testStatus = el("div", { class: "cg-create-status", role: "status" });
  const test = el("button", { type: "button", class: "btn ghost" }, icon("g-play"), t("cg_test"));
  const refreshArt = () => {
    const now = form.querySelector(".cg-artcards");
    if (now) now.replaceWith(cgArtCards(row, () => {}));
    drawPreview();
  };
  test.addEventListener("click", () => cgEditTest(game, row, test, testStatus, refreshArt).catch(() => { test.disabled = false; }));
  // Fechar o formulario fecha o jogo que ele abriu (se ainda e o da tela).
  dlg.addEventListener("close", () => { cgEditClose().catch(() => {}); }, { once: true });
  const form = el("form", { class: "cg-form cg-edit" },
    el("header", { class: "cg-edithead" }, snap, el("div", {}, el("h3", {}, t("cg_edit_title").replace("%s", game.name)),
      el("div", { class: "cg-cfacts" }, el("span", { class: "tag" }, t("cg_" + (CG_PLATFORMS.includes(kind) ? kind : "script")).replace(/ \(.*/, "")),
        el("span", { class: "tag" }, game.group)))),
    el("p", { class: "dim cg-editnote" }, t(kind === "command" ? "cg_edit_note_cmd" : "cg_edit_note")),
    el("div", { class: "cg-one" }, ...fields.map((f) => cgField(f, ctl[f])), cgField("text", text)),
    previewBox, testStatus,
    el("footer", {}, preview, test, cancel, save));
  form.addEventListener("change", () => drawPreview());
  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    save.disabled = true;
    try {
      const body = { group: game.group, name: game.name, mode: cgRowMode(row), category: row.category, players: row.players,
        buttons: row.buttons, controls: row.controls.join(","), year: row.year.trim(), developer: row.developer.trim(),
        crop169: row.crop ? "1" : "0" };
      if (kind === "command") Object.assign(body, { new_group: row.group, new_name: row.name.trim(), command: row.command });
      if (kind === "native") body.command = row.command;
      if (kind === "windows") Object.assign(body, { exe: row.exe, runner: row.runner === "portproton" ? "" : row.runner,
        wine_opts: cgWineText(row.wineOpts) });
      if (keys.value) body.keys = keys.value;
      const res = await api("/api/customgames/edit", { method: "POST", body: JSON.stringify(body) });
      if (!res.ok) { toast((await res.json().catch(() => ({}))).error || res.statusText, "bad"); return; }
      const media = {};
      if (row.snap && row.snap.id) media.snap = row.snap.id;
      if (row.video && row.video.id) media.video = row.video.id;
      if (row.text && row.text.id) media.text = row.text.id;
      if (row.logo && row.logo.id) media.logo = row.logo.id;
      if (row.icon && row.icon.id) media.icon = row.icon.id;
      if (text.value.trim()) media.text_string = text.value.trim().replace(/\n/g, "\\n");
      if (Object.keys(media).length) {
        const r = await api("/api/customgames/media", { method: "POST", body: JSON.stringify(Object.assign({
          group: kind === "command" ? row.group : game.group, name: kind === "command" ? row.name.trim() : game.name }, media)) });
        if (!r.ok) toast((await r.json().catch(() => ({}))).error || r.statusText, "bad");
      }
      toast(t("cg_saved").replace("%s", kind === "command" ? row.name : game.name), "ok");
      dlg.close();
      cgLoad().catch(() => {});
    } finally {
      save.disabled = false;
    }
  });
  dlg.replaceChildren(form);
  dlg.showModal();
}

// Editar > Testar no gabinete: o jogo instalado aberto como esta gravado (o mesmo caminho do Jogar). Quando ele aparece na
// tela (o FPS da camada com o app dele), o painel do teste: a foto e os 30 s de video do que o gabinete mostra, que vao para a
// imagem e o video do jogo ao Salvar, e o botao de fechar. Mudancas ainda nao salvas nao valem no teste.
async function cgEditTest(game, row, button, status, redraw) {
  if (!(await ask({ title: t("cg_test"), text: t("cg_edit_test_ask").replace("%s", game.name), yes: t("cg_test") }))) return;
  button.disabled = true;
  try {
    const res = await api("/api/launch", { method: "POST", body: JSON.stringify({ system: "custom/" + game.group, game: game.name }) });
    const out = await res.json().catch(() => ({}));
    if (!res.ok || !out.app) { status.replaceChildren(el("span", { class: "error" }, out.error || res.statusText)); return; }
    cg.editApp = cg.testApp = out.app;
    // Enquanto abre: fechar no gabinete (o jogo pode nao abrir, ou abrir e cair).
    const stopButton = el("button", { type: "button", class: "btn small ghost" }, icon("g-close"), t("cg_test_close"));
    stopButton.addEventListener("click", async () => {
      stopButton.disabled = true;
      await cgEditClose(true);
      status.replaceChildren(el("span", {}, t("cg_test_closed")));
    });
    status.replaceChildren(el("span", {}, t("cg_test_opening").replace("%s", game.name)), " ", stopButton);
    // Ate 2 minutos: um jogo do Windows pode demorar (o PortProton).
    for (let i = 0; i < 60; i++) {
      await sleep(2000);
      if (cg.editApp !== out.app) return;
      const s = await api("/api/status").then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
      if (cg.editApp !== out.app) return;
      if (s.fps && s.fps.program === out.app) {
        status.replaceChildren(cgTestPanel(row, { redraw, close: () => cgEditClose(true), note: "cg_edit_test_note" }));
        return;
      }
    }
    status.replaceChildren(el("span", { class: "error" }, t("cg_test_none").replace("%s", game.name).replace("%s", out.app + ".log")), " ", stopButton);
    stopButton.disabled = false;
  } finally {
    button.disabled = false;
  }
}

// Fecha o jogo que o Editar abriu. Sem force, so se ele ainda e o da tela (quem abriu outro jogo no gabinete nao perde o dele
// ao fechar o formulario).
async function cgEditClose(force) {
  const app = cg.editApp;
  cg.editApp = cg.testApp = "";
  if (!app) return;
  if (!force) {
    const s = await api("/api/status").then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
    if (!s.fps || s.fps.program !== app) return;
  }
  await api("/api/close", { method: "POST", body: "{}" }).catch(() => {});
}

function cgRowFromGame(game) {
  return cgNewRow(Object.assign(cgSplitMode(game.mode), { group: game.group, name: game.name, platform: game.platform, command: game.command, exe: game.exe,
    folder: game.folder, wineOpts: Object.assign({}, game.wine || {}), category: game.category,
    players: game.players, buttons: game.buttons, controls: (game.controls || "").split(",").filter(Boolean),
    year: game.year || "", developer: game.developer || "", runner: game.runner || "portproton", crop: !!game.crop }));
}

// ── Os pacotes que faltam instalar ──
// Os de ~/roms/custom-packages (o compartilhamento \\fliperos\roms) que ainda
// nao sao um jogo (novos, com o grupo para escolher; o ultimo usado ja
// marcado), os que mudaram desde a instalacao e os que nao servem (com os
// problemas). Um pacote instalado nao aparece aqui: o jogo dele e o cartao,
// que baixa o pacote.

const cgBaseName = (p) => p.zip.split("/").pop();

// O cartao de um pacote por instalar: o do jogo (como no frontend) com o estado,
// os problemas e, no rodape, instalar, baixar o zip e apagar o zip.
function cgPackageCard(p) {
  const media = (kind) => (p.media && p.media[kind] ? "/api/customgames/package-media?zip=" + encodeURIComponent(p.zip) +
    "&member=" + encodeURIComponent(p.media[kind]) : "");
  const actions = [];
  let tag;
  const main = (label, fn, cls) => {
    const b = el("button", { type: "button", class: "btn small cg-main" + (cls ? " " + cls : "") }, ...[].concat(label));
    b.addEventListener("click", () => fn().catch(() => {}));
    return b;
  };
  if (p.state === "bad") {
    const n = (p.problems || []).length;
    tag = { cls: "bad", text: n === 1 ? t("cg_problem_1") : t("cg_problems_n").replace("%n", n) };
    actions.push(main(t("cg_file_delete"), () => cgDeletePackage(p), "ghost bad"));
  } else if (p.state === "update") {
    tag = { cls: "warn", text: t("cg_newer_than").replace("%s", p.group) };
    actions.push(main([icon("px-install"), t("cg_update_in").replace("%s", p.group)], () => cgInstallPackage(p, p.group, { replace: true })));
  } else {
    tag = { cls: "new", text: t("cg_pkg_state_new") };
    const group = cgGroupSelect(cg.installGroup, (value) => { cg.installGroup = value; });
    actions.push(group, main([icon("px-install"), t("cg_install")], () => cgInstallPackage(p, group.value)));
  }
  if (p.state !== "bad") {
    // O zip de um pacote que serve se baixa daqui, para levar a outro FliperOS.
    const zip = el("a", { class: "icon-btn small cg-ibtn", href: cgDownloadUrl(p.file, cgShortZip(p.file)), download: cgShortZip(p.file),
      title: t("cg_download") + ": " + p.file,
      "aria-label": t("cg_download") + ": " + p.file }, icon("g-download"));
    actions.push(zip, cgIconButton("px-remove", t("cg_pkg_delete") + ": " + p.file, () => cgDeletePackage(p).catch(() => {})));
  }
  const card = cgCard({ name: p.name, file: p.file, platform: p.platform, mode: p.mode, category: p.category, controls: p.controls,
    year: p.year, developer: p.developer, buttons: p.buttons, players: p.players, snap: media("snap"), logo: media("logo"), video: media("preview"), text: media("texto"),
    size: p.bytes || p.size, key: p.key, ppdb: p.ppdb, net: p.net === "yes", tag, problems: p.state === "bad" ? cgProblems(p) : [] }, actions);
  card.dataset.key = p.zip;
  return card;
}

// cgCard: um jogo como o frontend o mostra: a imagem e, com o cursor (ou um
// toque), o video; o nome correndo quando nao cabe; o tipo, o modo, os
// jogadores, o controle e os botoes em icones; a categoria; o texto rolando
// devagar quando e maior que o espaco. info.text: o endereco do .txt, ou o
// proprio texto em info.textValue. Serve os jogos instalados, os pacotes por
// instalar e a previa do Criar pacote. O rodape (actions) tem o botao
// principal, que cresce, e os botoes de icone (cg-main, cg-ibtn).
function cgCard(info, actions = []) {
  const name = info.name || info.file || "?";
  const art = el("div", { class: "cg-cmedia" });
  const initials = () => el("div", { class: "cg-noimg" }, name.slice(0, 2).toUpperCase());
  if (info.snap) {
    const img = el("img", { alt: "", loading: "lazy", src: info.snap });
    img.addEventListener("error", () => img.replaceWith(initials()));
    art.append(img);
  } else art.append(initials());
  // O logotipo (a wheel) por cima da imagem, embaixo, como o frontend o poe.
  if (info.logo) {
    const logo = el("img", { class: "cg-logo", alt: name, loading: "lazy", src: info.logo });
    logo.addEventListener("error", () => logo.remove());
    art.append(logo);
  }
  const card = el("article", { class: "cg-card", tabindex: "-1" });
  if (info.video) {
    const video = el("video", { loop: "", playsinline: "", preload: "none", src: info.video, "aria-hidden": "true" });
    video.muted = true;
    const play = () => { video.muted = true; video.play().then(() => art.classList.add("playing")).catch(() => {}); };
    const stop = () => { video.pause(); art.classList.remove("playing"); };
    card.addEventListener("mouseenter", play);
    card.addEventListener("mouseleave", stop);
    card.addEventListener("focusin", play);
    card.addEventListener("focusout", (ev) => { if (!card.contains(ev.relatedTarget)) stop(); });
    art.addEventListener("click", () => (art.classList.contains("playing") ? stop() : play()));
    art.append(video, el("span", { class: "cg-cplay", title: t("cg_f_video") }, icon("g-play")));
    art.classList.add("has-video");
  }
  if (info.tag) art.append(el("span", { class: "cg-ctag " + info.tag.cls }, info.tag.text));
  // O nome: corre de um lado a outro quando nao cabe (como no frontend).
  const title = el("span", {}, name);
  const head = el("h5", { class: "cg-cname", title: info.file ? name + " · " + info.file : name }, title);
  requestAnimationFrame(() => {
    const extra = title.scrollWidth - head.clientWidth;
    if (extra > 4) { head.classList.add("run"); head.style.setProperty("--run", -extra + "px"); head.style.setProperty("--run-s", Math.max(4, extra / 25) + "s"); }
  });
  const facts = el("div", { class: "cg-cfacts" });
  if (info.platform) facts.append(el("span", { class: "tag" }, t("cg_" + info.platform)));
  if (info.mode) facts.append(el("span", { class: "tag" }, cgModeLabel(info.mode)));
  const ctrl = controlIcons({ control: info.controls || "", players: info.players || "", buttons: info.buttons || "" });
  if (ctrl) facts.append(ctrl);
  if (info.key) facts.append(el("span", { class: "tag on", title: t("cg_tree_key") }, ".key"));
  if (info.ppdb) facts.append(el("span", { class: "tag on", title: t("cg_tree_ppdb") }, ".ppdb"));
  // net=yes: o jogo sai para a internet (no sandbox ele nao tem rede sem isso).
  if (info.net) facts.append(el("span", { class: "tag off", title: t("cg_net_title") }, t("cg_net")));
  const body = el("div", { class: "cg-cbody" }, head, facts);
  const made = [info.year, info.developer].filter(Boolean).join(" ");
  if (made) body.append(el("div", { class: "cg-cmade" }, made));
  if (info.category) body.append(el("div", { class: "cg-ccat" }, info.category));
  // O texto: rola de cima a baixo, devagar, quando nao cabe.
  if (info.text || info.textValue) {
    const inner = el("div", {});
    const box = el("div", { class: "cg-ctext" }, inner);
    const show = (text) => {
      inner.textContent = text.trim();
      requestAnimationFrame(() => {
        const extra = inner.scrollHeight - box.clientHeight;
        box.classList.toggle("roll", extra > 4);
        if (extra > 4) { box.style.setProperty("--roll", -extra + "px"); box.style.setProperty("--roll-s", Math.max(6, extra / 8) + "s"); }
      });
    };
    if (info.textValue) show(info.textValue);
    else fetch(info.text, { headers: { "X-FliperOS": "1" } }).then((r) => (r.ok ? r.text() : "")).then(show).catch(() => {});
    body.append(box);
  }
  if (info.problems && info.problems.length) body.append(el("ul", { class: "cg-problems" }, ...info.problems.map((text) => el("li", {}, text))));
  if (info.size) body.append(el("div", { class: "cg-csize dim" }, info.sizeLabel ? t(info.sizeLabel).replace("%s", bytes(info.size)) : bytes(info.size)));
  card.append(art, body);
  if (actions.length) card.append(el("div", { class: "cg-cact" }, ...actions));
  return card;
}

// Os problemas de um pacote que nao serve, um por linha, traduzidos pelos
// codigos (config/fliperos-customgame); um codigo sem texto aqui mostra o
// motivo em ingles do verificador.
const CG_PROBLEM_CODES = ["not_zip", "unsafe", "encrypted", "misnamed", "cfg_missing", "cfg_many", "cfg_text", "folder_missing",
  "stranger", "strangers_more", "two_files", "name_missing", "name_bad", "platform_missing", "platform_bad", "exe_missing",
  "exe_not_found", "command_missing", "mode_bad", "category_long", "controls_bad", "buttons_bad", "players_bad", "runner_bad",
  "crop169_bad", "year_bad", "developer_long", "command_unsafe", "net_bad", "wine_bad"];

function cgProblems(p) {
  const base = p.name || cgBaseName(p).replace(/\.fliperos-customgame\.zip$|\.zip$/i, "");
  return (p.problems || []).map(({ code, arg, text }) =>
    (CG_PROBLEM_CODES.includes(code) ? t("cg_pb_" + code).split("%s").join(arg).split("%g").join(base) : text || code));
}

// Uma linha de progresso (envio ou instalacao, PortProton incluido) no painel
// da aba Instalar pacotes: barra + texto; end() deixa o resultado e some.
function cgProgress(label) {
  const bar = meter(0);
  const text = el("span", { class: "dim" }, "");
  const row = el("div", { class: "cg-prow" }, el("div", { class: "cg-pname" }, label), bar, text);
  if (!cg.el.progress) cg.el.progress = el("div", { class: "cg-progress" });
  cg.el.progress.append(row);
  return {
    set(pct, msg) {
      bar.firstChild.style.width = Math.max(0, Math.min(100, pct || 0)) + "%";
      if (msg != null) text.textContent = msg;
    },
    end(ok, msg) {
      bar.firstChild.style.width = "100%";
      row.classList.add(ok ? "ok" : "bad");
      text.textContent = msg || "";
      setTimeout(() => row.remove(), ok ? 4000 : 12000);
    },
  };
}

// Instala um pacote no grupo; o jogo que ja esta nele pergunta se troca. quiet:
// o "instalar todos" e o instalar de novo ja perguntaram. deleteZip: o zip sai
// depois (sem dizer, vale a caixa do envio).
async function cgInstallPackage(p, group, { replace = false, quiet = false, deleteZip } = {}) {
  if (!group || group === "+new") { toast(t("cg_zip_group"), "bad"); return false; }
  const there = (cg.info.games || []).some((g) => g.group === group && g.name === p.name);
  if (there && !replace) {
    if (!(await ask({ title: p.name, text: t("cg_replace_ask").replace("%s", p.name).replace("%s", group), yes: t("cg_install"), danger: true }))) {
      return false;
    }
    replace = true;
  }
  let pp = false;
  if (p.platform === "windows" && !cg.info.portproton) {
    pp = await ask({ title: "PortProton", text: t("cg_pp"), yes: t("cg_pp_install"), no: t("cg_cancel") });
  }
  const prog = cgProgress(t("cg_installing").replace("%s", p.name));
  prog.set(0, "…");
  // O cartao do jogo, quando ele aparecer na lista, pisca.
  cg.highlight = group + "/" + p.name;
  const task = await cgTask("/api/customgames/install", { zip: p.zip, group, replace, portproton: pp },
    (tk) => prog.set(tk.pct || 0, (tk.step || "") + (tk.pct ? " · " + Math.round(tk.pct) + "%" : "")));
  const ok = !!task && task.rc === 0;
  prog.end(ok, ok ? t("cg_installed_ok").replace("%s", p.name) : (task && (task.error || task.last)) || t("task_fail"));
  if (!ok) cg.highlight = "";
  if (ok) {
    cg.installGroup = group;
    if (deleteZip === undefined ? !quiet && !!(cg.el.deleteZip && cg.el.deleteZip.checked) : deleteZip) await cgDeletePackage(p, true);
  }
  return ok;
}

async function cgInstallAll(rows, group) {
  if (!group || group === "+new") { toast(t("cg_zip_group"), "bad"); return; }
  if (!(await ask({ title: t("cg_install_all_new").replace("%n", rows.length),
    text: t("cg_install_all_ask").replace("%n", rows.length).replace("%s", group), yes: t("cg_install") }))) return;
  const done = [];
  for (const p of rows) {
    if (await cgInstallPackage(p, p.state === "update" ? p.group : group, { replace: p.state === "update", quiet: true })) done.push(p);
  }
  if (done.length && cg.el.deleteZip && cg.el.deleteZip.checked) for (const p of done) await cgDeletePackage(p, true);
  cgLoad().catch(() => {});
}

// Apaga o zip da pasta dos pacotes (o jogo instalado dele fica). sure: sem
// perguntar (a pergunta ja foi feita).
async function cgDeletePackage(p, sure) {
  if (!sure && !(await ask({ title: cgBaseName(p), text: t("cg_pkg_delete_one").replace("%s", cgBaseName(p)),
    yes: t("cg_pkg_delete"), danger: true }))) return;
  const res = await api("/api/customgames/package-delete", { method: "POST", body: JSON.stringify({ zip: p.zip }) });
  toast(res.ok ? t("cg_deleted").replace("%s", cgBaseName(p)) : (await res.json().catch(() => ({}))).error || res.statusText,
    res.ok ? "ok" : "bad");
  cgLoad().catch(() => {});
}

// Enviar pacotes (o botao, ou soltar na area): cada zip sobe para a pasta dos
// pacotes e, em seguida, se instala no grupo escolhido (um jogo que ja esta
// instalado com esse pacote se atualiza no grupo dele). Um pacote que nao serve
// fica na lista com os problemas.
async function cgUploadFiles(files) {
  // Um envio por vez: a area de soltar fica travada enquanto o quadro do envio esta na tela.
  if (!files.length || cgUp) return;
  if (!cg.installGroup) {
    // Sem nenhum grupo ainda: o primeiro nasce aqui.
    const name = await cgNewGroup();
    if (!name) return;
    cg.installGroup = name;
    cgRenderGames();
  }
  // Os zips, e as partes de cada pacote dividido (.zip.001, .002...: o que o painel faz de um pacote maior que o arquivo do plano
  // gratuito do Telegram) como um envio so: todas sobem e o gabinete as junta no zip.
  const sets = cgPartSets(files);
  const jobs = files.filter((file) => !CG_PART_RE.test(file.name))
    .map((file) => ({ name: file.name, files: [file], send: () => cgUploadZip(file) }));
  for (const set of sets.values()) {
    if (set.problems.length) {
      toast(t("cg_parts_bad").replace("%s", set.zip).replace("%s", set.problems.join("; ")), "bad");
      continue;
    }
    jobs.push({ name: set.zip, files: [...set.parts.entries()].sort((a, b) => a[0] - b[0]).map((e) => e[1]), send: () => cgUploadParts(set) });
  }
  // Todos os arquivos no quadro do envio (cgUploadRun), um pacote depois do outro; cancelado, o resto nao sobe.
  await cgUploadRun(cg.el.progress, jobs.flatMap((job) => job.files), async () => {
    for (const job of jobs) {
      if (cgUp && cgUp.cancelled) break;
      if (!(await job.send())) continue;
      if (cgUp) cgUp.keep(job.files);
      const res = await api("/api/customgames/packages");
      cg.packages = res.ok ? ((await res.json().catch(() => ({}))).packages || []) : cg.packages;
      const p = cg.packages.find((x) => x.file === job.name);
      if (!p) continue;
      if (p.state === "bad") {
        toast(job.name + ": " + cgProblems(p).join(" "), "bad");
        continue;
      }
      // O mesmo pacote ja instalado (o zip trocado): o jogo e atualizado onde ele esta.
      await cgInstallPackage(p, p.group || cg.installGroup);
    }
  });
  cgLoad().catch(() => {});
}

// As partes de um pacote dividido entre os FILES: Map do nome do zip (minusculo) para {zip, parts: Map numero -> File, problems}.
const CG_PART_RE = /^(.+\.fliperos-customgame\.zip)\.(\d{3})$/i;

function cgPartSets(files) {
  const sets = new Map();
  for (const file of files) {
    const m = CG_PART_RE.exec(file.name);
    if (!m) continue;
    const key = m[1].toLowerCase();
    if (!sets.has(key)) sets.set(key, { zip: m[1], parts: new Map() });
    sets.get(key).parts.set(parseInt(m[2], 10), file);
  }
  for (const set of sets.values()) set.problems = cgPartProblems(set);
  return sets;
}

// O que esta errado nas partes escolhidas, as mesmas conferencias do gabinete ao juntar (fliperos-customgame join): numeracao
// com furo, ou partes de tamanhos diferentes (todas, menos a ultima, tem o mesmo tamanho, e a ultima nao e maior). Assim o erro
// vem antes de subir gigabytes.
function cgPartProblems(set) {
  const numbers = [...set.parts.keys()].sort((a, b) => a - b);
  const last = numbers[numbers.length - 1];
  const missing = [];
  for (let n = 1; n <= last; n++) if (!set.parts.has(n)) missing.push(String(n).padStart(3, "0"));
  if (missing.length) return [t("cg_parts_missing").replace("%s", missing.join(", "))];
  const sizes = numbers.map((n) => set.parts.get(n).size);
  if (sizes.slice(0, -1).some((size) => size !== sizes[0]) || sizes[sizes.length - 1] > sizes[0]) return [t("cg_parts_sizes")];
  return [];
}

// Enviar as partes de um pacote: cada uma sobe para a pasta dos pacotes e o gabinete as junta no zip (as partes saem). Um zip com
// esse nome que ja existe pergunta se troca.
async function cgUploadParts(set) {
  const files = [...set.parts.entries()].sort((a, b) => a[0] - b[0]).map((entry) => entry[1]);
  for (const file of files) {
    if (!(await cgSendFile(file))) return false;
  }
  const prog = cgProgress(t("cg_joining").replace("%s", set.zip));
  prog.set(0, "…");
  const join = (replace) => cgTask("/api/customgames/join", { zip: set.zip, replace }, (tk) =>
    prog.set(tk.pct || 0, (tk.step || "") + (tk.pct ? " · " + Math.round(tk.pct) + "%" : "")));
  let task = await join(false);
  if (task && task.rc === 3) {
    // O zip ja esta na pasta: so troca se a pessoa disser (as partes ficam esperando).
    if (!(await ask({ title: set.zip, text: t("cg_create_exists").replace("%s", set.zip), yes: t("cg_create_replace"), danger: true }))) {
      prog.end(false, t("cg_cancel"));
      return false;
    }
    task = await join(true);
  }
  const ok = !!task && task.rc === 0;
  prog.end(ok, ok ? t("cg_zip_sent").replace("%s", set.zip) : (task && (task.error || task.last)) || t("task_fail"));
  if (ok) cg.highlight = (cg.info.packages_dir || "") + "/" + set.zip;
  return ok;
}

// Enviar um pacote: so JOGO.fliperos-customgame.zip, para a pasta dos
// pacotes. Outro nome volta com a regra.
async function cgUploadZip(file) {
  if (!file.name.toLowerCase().endsWith(CG_SUFFIX)) {
    const stem = file.name.replace(/\.zip$/i, "").replace(/\.fliperos-customgame$/i, "") || t("cg_game_word");
    toast(t("cg_zip_name").replace("%s", file.name).replace("%s", stem + CG_SUFFIX), "bad");
    if (cgUp) cgUp.end(file, false);
    return false;
  }
  return cgSendFile(file);
}

// cgSendFile: um arquivo para a pasta dos pacotes, com a barra de envio (o zip, ou uma parte dele).
async function cgSendFile(file) {
  const up = cgUp;
  if (up && up.cancelled) return false;
  // Com o quadro do envio, a linha do arquivo e a dele; sem ele (um envio de fora do quadro), a barra de sempre.
  const prog = up ? null : cgProgress(t("cg_uploading").replace("%s", file.name));
  if (up) up.begin(file); else prog.set(0, "0%");
  const status = await cgPostFile("/api/upload?root=roms&path=custom-packages&name=" + encodeURIComponent(file.name) +
    "&overwrite=1", file, (frac) => (up ? up.progress(file, frac) : prog.set(frac * 100, Math.round(frac * 100) + "%")));
  if (status !== 200) {
    if (up) up.end(file, false); else prog.end(false, String(status || "network error"));
    if (!(up && up.cancelled)) toast(file.name + ": " + (status || "network error"), "bad");
    return false;
  }
  if (up) up.end(file, true); else prog.end(true, t("cg_zip_sent").replace("%s", file.name));
  cg.highlight = (cg.info.packages_dir || "") + "/" + file.name;
  return true;
}

// O nome do zip de um jogo na pasta dos pacotes (lib/customgames.sh
// customgames_package_out: o que o disco do Windows recusa vira "_").
const cgZipOf = (name) => name.replace(/[^A-Za-z0-9 ._()&+,-]+/g, "_") + CG_SUFFIX;
// O endereco para baixar um pacote da pasta ~/roms/custom-packages (o
// /api/download com a raiz roms).
// as: o nome com que o arquivo chega (cgShortZip).
const cgDownloadUrl = (zip, as) => "/api/download?root=roms&path=" + encodeURIComponent("custom-packages/" + zip) +
  (as && as !== zip ? "&as=" + encodeURIComponent(as) : "");

// cgShortZip: o nome com que um pacote se baixa. Alguns apps (o Telegram de algumas pessoas) trocam os pontos e hifens de
// um nome com mais de 57 caracteres por "_" e o gabinete nao reconhece mais o arquivo: um nome assim sai com o do jogo
// cortado no fim de uma palavra (no gabinete o jogo continua com o nome do .cfg de dentro do zip). parts: o das partes,
// que ainda levam o .001. O fim .fliperos-ALVO.zip fica o do nome (o de um pacote de ROM, TITULO.fliperos-EMULADOR.zip,
// tambem); sem ele, o de jogo de PC. A mesma conta do painel (config/fliperos-web, short_package_name).
const CG_NAME_MAX = 57;
const CG_NAME_SEP = " ._-";
function cgShortZip(zip, parts) {
  const end = /\.fliperos-[a-z0-9][a-z0-9_-]*\.zip$/i.exec(zip);
  const suffix = end && end.index > 0 ? end[0] : ".fliperos-customgame.zip";
  const stem = end && end.index > 0 ? zip.slice(0, end.index) : zip;
  const room = CG_NAME_MAX - (parts ? 4 : 0);
  const fits = (chars) => new TextEncoder().encode(chars.join("") + suffix).length <= room;
  const chars = Array.from(stem);
  if (fits(chars)) return stem + suffix;
  let k = chars.length;
  while (k > 1 && !fits(chars.slice(0, k))) k--;
  let cut = chars.slice(0, k);
  if (!CG_NAME_SEP.includes(chars[k])) {
    const last = cut.map((c) => CG_NAME_SEP.includes(c)).lastIndexOf(true);
    if (last > 0) cut = cut.slice(0, last);
  }
  while (cut.length && (CG_NAME_SEP + ",(&+").includes(cut[cut.length - 1])) cut.pop();
  return (cut.length ? cut : chars.slice(0, k)).join("") + suffix;
}

// cgDownloadButton: o botao Baixar de um pacote feito, para levar o zip a
// outro FliperOS (a pasta dele, ~/roms/custom-packages), com o nome curto se o dele for comprido.
function cgDownloadButton(zip) {
  const as = cgShortZip(zip);
  return el("a", { class: "btn small", href: cgDownloadUrl(zip, as), download: as }, icon("px-install"), t("cg_download"));
}

// Um pacote maior que o arquivo do plano gratuito do Telegram (2 GB) vai ao grupo em partes (zip.001, .002...): o
// painel diz quantas e entrega cada uma, um pedaco do zip que ja esta na pasta (/api/customgames/package-part). O robo do
// grupo trata as partes como um pacote so. O tamanho de cada parte e a pessoa que escolhe, em MB (o padrao e 2000, o maior
// arquivo do plano gratuito do Telegram; o Premium aceita 4000): fica no navegador, como a caixa de apagar o zip.
const CG_PART_MB = "fliperos-cg-part-mb";
const cgPartMb = () => { try { return parseInt(localStorage.getItem(CG_PART_MB), 10) || 0; } catch (e) { return 0; } };
const cgSetPartMb = (mb) => { try { localStorage.setItem(CG_PART_MB, String(mb)); } catch (e) { /* sem armazenamento */ } };

// cgPartsInfo: as partes do zip no tamanho escolhido (sem escolha, o padrao do gabinete). null quando nao ha o que oferecer:
// o zip cabe no padrao e a pessoa nao escolheu um tamanho que o divida. Um zip maior que o padrao mostra o bloco mesmo que o
// tamanho escolhido o deixe numa parte so (info.parts vazio): e onde a pessoa muda o tamanho de volta.
async function cgPartsInfo(zip) {
  try {
    const mb = cgPartMb();
    const res = await api("/api/customgames/package-parts?name=" + encodeURIComponent(zip) + (mb ? "&part=" + mb : ""));
    if (!res.ok) return null;
    const info = await res.json();
    return info.size > info.default_bytes || info.parts.length || info.too_many || info.short !== info.name ? info : null;
  } catch (_) {
    return null;
  }
}

// cgPartsBlock: o campo do tamanho de cada parte (MB), o aviso, um link por parte e como juntar as partes sem o robo; ou que o
// zip cabe numa parte so, ou que o tamanho escolhido daria partes demais. Mudar o campo refaz o bloco. Um pacote de ROM
// (rompacks.js) tem as mesmas partes, com o texto dele: o robo do grupo nao le pacotes de ROM, e eles se instalam na aba ROMs.
function cgPartsBlock(info) {
  const rom = typeof rpIsPackage === "function" && rpIsPackage(info.name);
  const wrap = el("div", { class: "cg-parts" });
  const input = el("input", { type: "number", min: "1", step: "1", value: String(info.part_mb), class: "cg-partmb",
    "aria-label": t("cg_part_mb_label") });
  input.addEventListener("change", async () => {
    const mb = parseInt(input.value, 10);
    if (!(mb >= 1)) { input.value = String(info.part_mb); return; }
    cgSetPartMb(mb);
    const fresh = await cgPartsInfo(info.name);
    if (fresh) wrap.replaceWith(cgPartsBlock(fresh));
  });
  const field = el("label", { class: "cg-partsize" }, el("span", {}, t("cg_part_mb_label")), input, el("span", { class: "dim" }, "MB"));
  const hint = el("p", { class: "dim" }, t("cg_part_mb_hint"));
  const note = cgNameNote(info);
  if (info.too_many) {
    wrap.append(el("p", { class: "error" }, t("cg_part_too_many").replace("%s", info.name).replace("%n", info.max_parts)
      .replace("%m", info.min_mb)), field, hint);
    return wrap;
  }
  if (!info.parts.length) {
    // Um zip pequeno so com o nome comprido: so o aviso do nome (o tamanho das partes nao vem ao caso).
    if (info.size <= info.default_bytes) wrap.append(...(note ? [note] : []));
    else wrap.append(el("p", {}, t("cg_part_fits").replace("%s", info.name).replace("%s", bytes(info.size)).replace("%m", info.part_mb)),
      ...(note ? [note] : []), field, hint);
    return wrap;
  }
  wrap.append(
    el("p", {}, t(rom ? "rp_split_title" : "cg_split_title").replace("%s", info.name).replace("%s", bytes(info.size)).replace("%n", info.parts.length)
      .replace("%m", info.part_mb)),
    ...(note ? [note] : []), field, hint,
    el("ol", { class: "cg-parts-list" }, ...info.parts.map((p) =>
      el("li", {}, el("a", { href: p.url, download: p.file }, icon("px-install"), p.file), el("span", { class: "dim" }, " · " + bytes(p.size))))),
    el("p", { class: "dim" }, t(rom ? "rp_split_how" : "cg_split_how").replace(/%s/g, info.part_short || info.name)));   // o nome com que as partes chegam
  return wrap;
}

// cgNameNote: o aviso de um nome comprido demais para chegar inteiro ao grupo do Telegram: o zip (ou as partes) se baixa com
// o nome curto que o painel da (info.short, info.part_short), e o zip inteiro tambem com o nome completo, para quem quiser.
// null quando o nome ja cabe.
function cgNameNote(info) {
  const parts = info.parts.length > 0;
  const short = parts ? info.part_short : info.short;
  if (short === info.name) return null;
  const note = el("p", { class: "cg-name-long" }, t(parts ? "cg_name_long_parts" : "cg_name_long").replace("%m", info.name_max)
    .replace("%s", short));
  if (!parts) note.append(" ", el("a", { href: cgDownloadUrl(info.name), download: info.name }, t("cg_download_full")));
  return note;
}

// cgShowParts: acrescenta em CONTAINER o bloco das partes do pacote, se ele precisar delas.
async function cgShowParts(container, zip) {
  const info = await cgPartsInfo(zip);
  if (info) container.append(cgPartsBlock(info));
}

// cgTask: uma tarefa de jogos custom (instalar, empacotar...), esperada.
async function cgTask(path, body, onTick) {
  const res = await api(path, { method: "POST", body: JSON.stringify(body) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { toast(res.status === 409 ? t("cg_busy") : data.error || res.statusText, "bad"); return null; }
  taskNext = 0;
  const task = await waitTask(data.id, onTick);
  if (task && task.rc !== 0) toast(task.error || task.last || t("task_fail"), "bad");
  cgLoad().catch(() => {});
  return task;
}

let cgDialogEl = null;
function cgDialog() {
  if (!cgDialogEl) {
    cgDialogEl = el("dialog", { class: "ask cg-dialog" });
    document.body.append(cgDialogEl);
  }
  return cgDialogEl;
}

function cgField(name, control) {
  if (control == null) return "";
  if (name === "wine") return el("div", { class: "cg-field cg-f-wine" }, control);
  return el(name === "art" ? "div" : "label", { class: "cg-field cg-f-" + name }, el("span", {}, t("cg_f_" + name)), control);
}

// ── A aba Criar pacote ──
// Um jogo do Windows ou do Linux numa pasta: o zip vai para
// ~/roms/custom-packages e, feito, pergunta se instala. Um pacote de cada vez
// (com a previa e o teste no gabinete) ou varios de uma vez (a tabela, mais
// abaixo). A pasta com a estrutura do pacote preenche o resto.

const CG_CREATE_FIELDS = ["name", "platform", "folder", "run", "mode", "screen", "crop", "category", "year", "developer", "players", "buttons", "controls",
  "joystick", "art", "wine"];

// De que e o pacote: um jogo de PC ou ROMs (as de um emulador ou core, com o que
// vai junto delas). A escolha fica no navegador.
function cgCreateKind(kind) {
  cg.createKind = CG_CREATE_KINDS.includes(kind) ? kind : "pc";
  try { localStorage.setItem(CG_CREATE_KIND, cg.createKind); } catch (e) { /* sem armazenamento */ }
  cg.el.kindBar.replaceChildren(el("span", { class: "dim cg-kindq" }, t("cg_kind_question")), ...CG_CREATE_KINDS.map((k) => {
    const b = el("button", { type: "button", role: "tab", class: "cg-mode-btn" + (cg.createKind === k ? " on" : ""), "aria-selected": String(cg.createKind === k) },
      icon(k === "pc" ? "px-customgames" : "px-install"), t("cg_kind_" + k));
    b.addEventListener("click", () => cgCreateKind(k));
    return b;
  }));
  cg.el.pcCreate.hidden = cg.createKind !== "pc";
  cg.el.romCreate.hidden = cg.createKind !== "rom";
  if (cg.createKind === "rom" && typeof rpRenderCreate === "function") rpRenderCreate(cg.el.romCreate);
}

// Um pacote ou varios de uma vez: o seletor em duas pilulas; a escolha fica no navegador.
function cgCreateMode(mode) {
  cg.createMode = CG_CREATE_MODES.includes(mode) ? mode : "one";
  try { localStorage.setItem(CG_CREATE_MODE, cg.createMode); } catch (e) { /* sem armazenamento */ }
  const draft = cg.rows.length;
  cg.el.modeBar.replaceChildren(...CG_CREATE_MODES.map((m) => {
    const label = m === "many" && draft ? t("cg_mode_many") + " (" + draft + ")" : t("cg_mode_" + m);
    const b = el("button", { type: "button", role: "tab", class: "cg-mode-btn" + (cg.createMode === m ? " on" : ""), "aria-selected": String(cg.createMode === m) },
      icon(m === "one" ? "px-install" : "g-list"), label);
    b.addEventListener("click", () => cgCreateMode(m));
    return b;
  }));
  cg.el.one.hidden = cg.createMode !== "one";
  cg.el.many.hidden = cg.createMode !== "many";
}

function cgRenderCreate() {
  const box = cg.el.create;
  if (!cg.createRow) cg.createRow = cgNewRow({ platform: "windows" });
  if (!box.dataset.built) {
    box.dataset.built = "1";
    cg.el.structure = cgStructure();
    cg.el.createForm = el("div", { class: "cg-one cg-create" });
    cg.el.createStatus = el("div", { class: "cg-status", role: "status" });
    cg.el.createIntro = el("p", { class: "dim cg-folder" });
    cg.el.modeBar = el("div", { class: "cg-modebar", role: "tablist" });
    cg.el.one = el("div", { class: "cg-create-one" });
    cg.el.many = el("div", { class: "cg-create-many" });
    const go = el("button", { type: "button", class: "btn" }, icon("px-add"), t("cg_create_go"));
    go.addEventListener("click", () => cgCreate(go).catch(() => {}));
    const clear = el("button", { type: "button", class: "btn ghost" }, t("cg_create_clear"));
    clear.addEventListener("click", () => {
      cg.createRow = cgNewRow({ platform: "windows" });
      cg.el.createStatus.replaceChildren();
      cgCreateDraw();
    });
    // Previa: o cartao como o frontend vai mostrar o jogo; Testar: o jogo
    // aberto no gabinete, da pasta dele, antes de empacotar.
    const preview = el("button", { type: "button", class: "btn ghost", "aria-pressed": "false" }, icon("g-grid"), t("cg_preview"));
    preview.addEventListener("click", () => {
      cg.el.createPreview.hidden = !cg.el.createPreview.hidden;
      preview.setAttribute("aria-pressed", String(!cg.el.createPreview.hidden));
      cgCreatePreview();
      if (!cg.el.createPreview.hidden) cg.el.createPreview.scrollIntoView({ behavior: "smooth", block: "nearest" });
    });
    const test = el("button", { type: "button", class: "btn ghost" }, icon("g-play"), t("cg_test"));
    test.addEventListener("click", () => cgTest(test).catch(() => {}));
    cg.el.createPreview = el("div", { class: "cg-preview", hidden: "" });
    cg.el.one.append(el("div", { class: "cg-create-wrap" }, cg.el.createForm, cg.el.createPreview),
      cg.el.createStatus, el("div", { class: "cg-create-foot" }, clear, preview, test, go));
    // Primeiro, de que e o pacote: um jogo de PC (o que segue) ou ROMs
    // (rompacks.js, na caixa romCreate).
    cg.el.kindBar = el("div", { class: "cg-modebar cg-kindbar", role: "tablist" });
    cg.el.pcCreate = el("div", { class: "cg-create-pc" }, cg.el.createIntro, cg.el.structure, cg.el.modeBar, cg.el.one, cg.el.many);
    cg.el.romCreate = el("div", { class: "cg-create-rom" });
    box.replaceChildren(cg.el.kindBar, cg.el.pcCreate, cg.el.romCreate);
    // Sem jogo nem pacote nenhum, a estrutura ja aberta.
    cg.el.structure.open = !(cg.info.games || []).length && !(cg.info.pending || []).length;
  }
  cg.el.createIntro.textContent = t("cg_create_intro").replace("%s", cgPackagesWhere());
  cgCreateKind(cg.createKind);
  cgCreateMode(cg.createMode);
  cgCreateDraw();
  cgRenderMany();
}

function cgCreateDraw() {
  const row = cg.createRow;
  if (row.platform === "command") row.platform = "windows";
  const ctl = cgControls(row, { redraw: cgCreateDraw, package: true, cards: true });
  cg.el.createForm.replaceChildren(...CG_CREATE_FIELDS.map((f) => {
    const field = cgField(f, ctl[f]);
    const err = cgFieldError(row, f);
    if (err) {
      field.classList.add("bad");
      field.append(el("small", { class: "cg-err" }, err));
    }
    return field;
  }));
  // A previa acompanha o que muda no formulario (um campo de texto, ao sair dele).
  if (!cg.el.createForm.dataset.watch) {
    cg.el.createForm.dataset.watch = "1";
    cg.el.createForm.addEventListener("change", () => cgCreatePreview());
  }
  cgCreatePreview();
}

// O cartao da previa: o que a linha tem agora, como o frontend mostraria.
function cgCreatePreview() {
  const box = cg.el.createPreview;
  if (!box || box.hidden) return;
  box.replaceChildren(el("h5", {}, t("cg_preview_title")), cgPreviewCard(cg.createRow), el("p", { class: "dim" }, t("cg_preview_note")));
}

// O cartao da previa de uma linha: o que ela tem agora (a arte nova, ou a de antes em fallback, que o Editar passa), como o
// frontend mostraria. fallback: {snap, logo, video, text} do jogo instalado; key: o jogo tem .key.
function cgPreviewCard(row, fallback = {}) {
  const modeLabel = row.mode === "other" ? row.modeOther : row.mode;
  const mode = (((cg.info && cg.info.modes) || []).find((m) => m.label === modeLabel) || { value: modeLabel }).value;
  return cgCard({ name: row.name.trim() || t("cg_ph_name"), platform: row.platform, mode, category: row.category,
    year: row.year.trim(), developer: row.developer.trim(), controls: row.controls.join(","), buttons: row.buttons, players: row.players,
    snap: row.snap ? row.snap.url || "" : fallback.snap || "", logo: row.logo ? row.logo.url || "" : fallback.logo || "",
    video: row.video ? row.video.url || "" : fallback.video || "",
    text: row.text && !row.text.value ? row.text.url || "" : row.text ? "" : fallback.text || "", textValue: row.text ? row.text.value || "" : "",
    key: !!row.key || !!row.joystick || !!fallback.key, ppdb: !!row.ppdb && row.platform === "windows" || !!fallback.ppdb,
    tag: { cls: "new", text: t("cg_preview") } });
}

// Fechar no gabinete: o jogo do teste (abrindo ou aberto) e o X dele fecham.
async function cgTestClose() {
  cg.testApp = "";
  await api("/api/customgames/test-close", { method: "POST", body: "{}" }).catch(() => {});
}

// Testar: o jogo aberto no gabinete da pasta dele, sem instalar. Quando ele
// aparece na tela (o FPS da camada com o nome dele), o aviso das teclas: um
// jogo que nao aceita o controle ganha o mapa pelo menu na tela, que abre
// sozinho, e o mapa vai no pacote.
async function cgTest(button) {
  const row = cg.createRow;
  const status = cg.el.createStatus;
  if (cg.busy) return;
  cg.busy = true;
  button.disabled = true;
  try {
    const payload = cgPayload(row);
    const check = await api("/api/customgames/check-create", { method: "POST", body: JSON.stringify({ row: payload }) });
    const data = await check.json().catch(() => ({}));
    row.errors = {};
    for (const e of data.errors || []) row.errors[e.field] = e.error;
    cgCreateDraw();
    if ((data.errors || []).length) { status.replaceChildren(el("span", { class: "error" }, t("cg_errors"))); return; }
    if (!(await ask({ title: t("cg_test"), text: t("cg_test_ask").replace("%s", row.name), yes: t("cg_test") }))) return;
    const res = await api("/api/customgames/test", { method: "POST", body: JSON.stringify({ row: payload }) });
    const out = await res.json().catch(() => ({}));
    if (!res.ok) { status.replaceChildren(el("span", { class: "error" }, out.error || res.statusText)); return; }
    // Enquanto abre: o botao de fechar no gabinete (o jogo pode nao abrir, ou abrir e cair).
    const stopButton = el("button", { type: "button", class: "btn small ghost" }, icon("g-close"), t("cg_test_close"));
    let cancelled = false;
    stopButton.addEventListener("click", async () => {
      cancelled = true;
      stopButton.disabled = true;
      await cgTestClose();
      status.replaceChildren(el("span", {}, t("cg_test_closed")));
    });
    status.replaceChildren(el("span", {}, t("cg_test_opening").replace("%s", row.name)), " ", stopButton);
    cg.testApp = out.app;
    // Ate 2 minutos: um jogo do Windows pode demorar (o PortProton). Para antes se o jogo abriu e
    // fechou (o fim do log dele vai na tela), e mostra o painel do teste se ele roda ha um tempo
    // sem aparecer no FPS (um programa sem OpenGL).
    let running = 0;
    for (let i = 0; i < 60; i++) {
      await sleep(2000);
      if (cancelled) return;
      const s = await api("/api/status").then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
      const st = await api("/api/customgames/test-state?app=" + encodeURIComponent(out.app)).then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
      if (cancelled) return;
      if ((s.fps && s.fps.program === out.app) || (st.state === "running" && ++running >= 8)) {
        status.replaceChildren(cgTestPanel(row));
        return;
      }
      if (st.state === "ended") {
        cg.testApp = "";
        status.replaceChildren(el("span", { class: "error" }, t("cg_test_ended").replace("%s", row.name).replace("%s", st.log || out.app + ".log")),
          (st.tail || []).length ? el("pre", { class: "cg-testlog" }, st.tail.join("\n")) : "");
        return;
      }
    }
    status.replaceChildren(el("span", { class: "error" }, t("cg_test_none").replace("%s", row.name).replace("%s", out.app)), " ", stopButton);
    stopButton.disabled = false;
  } finally {
    cg.busy = false;
    button.disabled = false;
  }
}

// Captura a tela do gabinete (a foto, ou 30 segundos de video a 60 quadros e com som) para a imagem
// ou o video do pacote: o servidor guarda na espera e devolve o id. say(texto)
// conta o andamento; say(null, erro), a falha. A arte nova, ou null.
async function cgCaptureArt(row, kind, say) {
  let timer = 0;
  if (kind === "video") {
    let left = CG_CAPTURE_SECONDS;
    say(t("cg_cap_recording").replace("%n", left));
    timer = setInterval(() => {
      left = Math.max(0, left - 1);
      say(left ? t("cg_cap_recording").replace("%n", left) : t("cg_cap_encoding"));
    }, 1000);
  } else say(t("cg_cap_taking"));
  try {
    const res = await api("/api/customgames/capture?kind=" + kind, { method: "POST", body: "{}" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) { say(null, data.error || res.statusText); return null; }
    const key = kind === "snap" ? "snap" : "video";
    row[key] = { id: data.id, name: data.name, url: cgStagedUrl(data.id) };
    say(t(kind === "snap" ? "cg_cap_photo_ok" : data.sound ? "cg_cap_video_ok" : "cg_cap_video_nosound"));
    return row[key];
  } finally {
    clearInterval(timer);
  }
}

// Sobe um arquivo para a espera do servidor e o poe na arte da linha (a
// previa pelo navegador; o texto, lido aqui). false: nao subiu.
async function cgStage(row, key, kind, file, onProgress) {
  const out = await cgPostFile("/api/customgames/stage?kind=" + kind + "&name=" + encodeURIComponent(file.name), file, onProgress, true);
  if (out.status !== 200) {
    toast(t("cg_art_too_big").replace("%s", file.name) + (out.data.error ? " " + out.data.error : ""), "bad");
    row[key] = null;
    return false;
  }
  row[key] = { id: out.data.id, name: file.name, url: key === "text" ? "" : URL.createObjectURL(file) };
  if (key === "text") row[key].value = await file.text().catch(() => "");
  return true;
}

// Criar pacote: a arte em cartoes. A imagem e o video, lado a lado, abrem uma
// bandeja (escolher um arquivo, ou capturar a tela do jogo em teste no
// gabinete); o logotipo e o texto escolhem o arquivo direto.
function cgArtCards(row, changed) {
  const box = el("div", { class: "cg-artcards" });
  const redraw = () => { changed(false); box.replaceWith(cgArtCards(row, changed)); cgCreatePreview(); };
  const card = (key, accept, kind, glyph, tray) => {
    const current = row[key];
    const input = el("input", { type: "file", accept, hidden: "" });
    const preview = el("div", { class: "cg-apreview" });
    if (current && current.url && key === "video") {
      const video = el("video", { src: current.url, muted: "", loop: "", playsinline: "", preload: "metadata", "aria-hidden": "true" });
      video.muted = true;
      preview.addEventListener("mouseenter", () => video.play().catch(() => {}));
      preview.addEventListener("mouseleave", () => video.pause());
      preview.append(video);
    } else if (current && current.url && key !== "text") preview.append(el("img", { src: current.url, alt: "" }));
    else preview.append(icon(current ? "g-check" : glyph));
    const name = el("small", { title: current && current.path ? t("cg_from_folder") + ": " + current.path : "" },
      current ? current.name : t("cg_art_empty_" + key));
    const open = el("button", { type: "button", class: "cg-abtn", "aria-haspopup": tray ? "menu" : "false" }, preview,
      el("span", { class: "cg-ainfo" }, el("b", {}, t("cg_f_" + key)), name));
    const wrap = el("div", { class: "cg-acard " + key + (current ? " on" : "") + (current && current.path ? " found" : "") }, open, input);
    if (current) {
      const drop = el("button", { type: "button", class: "cg-adrop", title: t("cg_remove"), "aria-label": t("cg_remove") + ": " + t("cg_f_" + key) },
        icon("g-close"));
      drop.addEventListener("click", () => { row[key] = null; redraw(); });
      wrap.append(drop);
    }
    const progress = (text) => preview.replaceChildren(el("span", { class: "cg-aprog" }, text));
    input.addEventListener("change", async () => {
      const file = input.files[0];
      input.value = "";
      if (!file) return;
      progress("0%");
      await cgStage(row, key, kind, file, (frac) => progress(Math.round(frac * 100) + "%"));
      redraw();
    });
    if (!tray) { open.addEventListener("click", () => input.click()); return wrap; }
    open.addEventListener("click", () => {
      const was = wrap.querySelector(".cg-tray");
      document.querySelectorAll(".cg-tray").forEach((n) => n.remove());
      if (was) return;
      const capKind = key === "snap" ? "snap" : "video";
      const item = (glyph2, title, hint) => el("button", { type: "button", role: "menuitem", class: "cg-tray-item" }, icon(glyph2),
        el("span", {}, el("b", {}, title), el("small", {}, hint)));
      const file = item("g-upload", t("cg_art_pick"), t("cg_art_pick_" + key));
      const cap = item(key === "snap" ? "g-camera" : "g-play", t("cg_art_capture"), t("cg_art_checking"));
      cap.disabled = true;
      const menu = el("div", { class: "cg-tray", role: "menu" }, file, cap);
      wrap.append(menu);
      const close = () => {
        menu.remove();
        document.removeEventListener("pointerdown", outside, true);
        document.removeEventListener("keydown", esc, true);
      };
      const outside = (ev) => { if (!wrap.contains(ev.target)) close(); };
      const esc = (ev) => { if (ev.key === "Escape") close(); };
      document.addEventListener("pointerdown", outside, true);
      document.addEventListener("keydown", esc, true);
      // Capturar so com o jogo do teste na tela (o /api/status diz qual programa roda).
      api("/api/status").then((r) => (r.ok ? r.json() : {})).catch(() => ({})).then((st) => {
        const live = !!cg.testApp && !!st.fps && st.fps.program === cg.testApp;
        cap.disabled = !live;
        cap.querySelector("small").textContent = live ? t("cg_art_cap_" + key) : t("cg_art_need_test");
      });
      file.addEventListener("click", () => { close(); input.click(); });
      cap.addEventListener("click", async () => {
        close();
        progress("…");
        await cgCaptureArt(row, capKind, (text, error) => { if (error) toast(error, "bad"); else if (text) progress(text); });
        redraw();
      });
      file.focus();
    });
    return wrap;
  };
  box.append(card("snap", ".png,.jpg,.jpeg,.webp,.gif", "snap", "g-camera", true),
    card("video", ".mp4,.mkv,.webm,.avi,.mov,.flv", "video", "g-play", true),
    card("logo", ".png,.jpg,.jpeg,.webp", "logo", "g-star", false), card("icon", ".png,.jpg,.jpeg,.webp,.ico", "icon", "g-home", false),
    card("text", ".txt", "text", "g-list", false));
  // O JOGO.key e o JOGO.ppdb que vieram com a pasta: so a marca (e tirar).
  for (const key of ["key", "ppdb"].filter((k) => row[k])) {
    const drop = el("button", { type: "button", class: "icon-btn small", "aria-label": t("cg_remove") + ": " + row[key].name }, icon("g-close"));
    drop.addEventListener("click", () => { row[key] = null; redraw(); });
    box.append(el("span", { class: "cg-slot cg-artfile" }, el("span", { class: "tag on cg-chip", title: t("cg_from_folder") + ": " + row[key].path },
      t("cg_f_" + key)), drop));
  }
  return box;
}

// O jogo aberto no teste: o aviso das teclas e a captura da tela do gabinete,
// a foto e 30 segundos de video, que vao para a imagem e o video do pacote.
// opts (o Editar de um jogo instalado): redraw() desenha a arte de novo depois de uma captura, close() fecha o
// jogo, note e a chave do texto no lugar do aviso das teclas do Criar pacote.
function cgTestPanel(row, opts = {}) {
  const msg = el("span", { class: "cg-capmsg", role: "status" });
  const shots = el("div", { class: "cg-capshots" });
  const photo = el("button", { type: "button", class: "btn small" }, icon("g-camera"), t("cg_cap_photo"));
  const video = el("button", { type: "button", class: "btn small ghost" }, icon("g-play"), t("cg_cap_video"));
  const close = el("button", { type: "button", class: "btn small ghost" }, icon("g-close"), t("cg_test_close"));
  const busy = (on) => { photo.disabled = on; video.disabled = on; };
  const capture = async (kind) => {
    busy(true);
    const say = (text, error) => msg.replaceChildren(el("span", { class: error ? "error" : "" }, error || text || ""));
    try {
      const got = await cgCaptureArt(row, kind, say);
      if (!got) return;
      const thumb = kind === "snap" ? el("img", { src: got.url, alt: "" })
        : el("video", { src: got.url, controls: "", loop: "", muted: "", playsinline: "", preload: "metadata" });
      shots.append(el("figure", { class: "cg-capshot " + kind }, thumb));
      (opts.redraw || cgCreateDraw)();
    } finally {
      busy(false);
    }
  };
  photo.addEventListener("click", () => capture("snap").catch(() => busy(false)));
  video.addEventListener("click", () => capture("video").catch(() => busy(false)));
  close.addEventListener("click", async () => {
    await (opts.close || cgTestClose)();
    msg.textContent = "";
  });
  return el("div", { class: "cg-testbar" },
    el("div", { class: "cg-testhead" }, icon("g-check"), el("b", {}, t("cg_test_open").replace("%s", row.name))),
    el("p", { class: "cg-testnote" }, t(opts.note || "cg_test_keys")),
    el("p", { class: "cg-capnote dim" }, t("cg_cap_note")),
    el("div", { class: "cg-testact" }, photo, video, close, msg), shots);
}

async function cgCreate(button) {
  const row = cg.createRow;
  const status = cg.el.createStatus;
  if (cg.busy) return;
  cg.busy = true;
  button.disabled = true;
  try {
    const payload = cgPayload(row);
    const res = await api("/api/customgames/check-create", { method: "POST", body: JSON.stringify({ row: payload }) });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) { status.textContent = data.error || res.statusText; return; }
    row.errors = {};
    for (const e of data.errors || []) row.errors[e.field] = e.error;
    cgCreateDraw();
    if ((data.errors || []).length) { status.replaceChildren(el("span", { class: "error" }, t("cg_errors"))); return; }
    if (data.bytes + (64 << 20) > data.free) {
      status.replaceChildren(el("span", { class: "error" }, t("cg_space_low").replace("%s", bytes(data.bytes)).replace("%s", bytes(data.free))));
      return;
    }
    const zip = data.out.split("/").pop();
    let replace = false;
    if (data.exists) {
      if (!(await ask({ title: row.name, text: t("cg_create_exists").replace("%s", zip), yes: t("cg_create_replace"), danger: true }))) return;
      replace = true;
    }
    const bar = meter(0);
    const step = el("span", {}, t("cg_creating").replace("%s", zip));
    status.replaceChildren(step, bar);
    const task = await cgTask("/api/customgames/create", { row: payload, replace }, (tk) => {
      bar.firstChild.style.width = (tk.pct || 0) + "%";
      if (tk.step) step.textContent = tk.step;
    });
    if (task && task.rc === 0) {
      // O pacote pronto: o link para baixar o zip, e a pergunta se instala agora;
      // a tela de criar volta limpa.
      const made = { name: row.name.trim(), platform: row.platform, file: zip };
      cg.createRow = cgNewRow({ platform: "windows" });
      cgCreateDraw();
      status.replaceChildren(el("span", { class: "ok" }, t("cg_created_dl").replace("%s", zip)), " ", cgDownloadButton(zip));
      toast(t("cg_created").replace("%s", zip), "ok");
      await cgShowParts(status, zip);
      await cgLoad();
      await cgOfferInstall([made]);
    } else {
      status.replaceChildren(el("span", { class: "error" }, (task && (task.error || task.last)) || t("task_fail")));
    }
  } finally {
    cg.busy = false;
    button.disabled = false;
  }
}

// cgPostFile: um arquivo como corpo do pedido (o fetch nao da o progresso:
// XMLHttpRequest). Resolve com o status e, em json, a resposta.
function cgPostFile(url, file, onProgress, json) {
  return new Promise((resolve) => {
    const xhr = new XMLHttpRequest();
    // O envio em andamento pode ser cancelado (o quadro do envio): o pedido cortado nao deixa nada no gabinete (o .part sai).
    if (cgUp) cgUp.xhr = xhr;
    xhr.onabort = () => resolve(json ? { status: 0, data: {} } : 0);
    xhr.open("POST", url);
    xhr.setRequestHeader("X-FliperOS", "1");
    if (onProgress) xhr.upload.onprogress = (ev) => { if (ev.lengthComputable) onProgress(ev.loaded / ev.total); };
    xhr.onload = () => {
      if (xhr.status === 401) showLogin();
      if (!json) return resolve(xhr.status);
      try { resolve({ status: xhr.status, data: JSON.parse(xhr.responseText) }); } catch (e) { resolve({ status: xhr.status, data: {} }); }
    };
    xhr.onerror = () => resolve(json ? { status: 0, data: {} } : 0);
    xhr.send(file);
  });
}

// ── O quadro do envio ──
// Enquanto os arquivos sobem (um pacote, as partes de um dividido, varios de uma vez): a barra de blocos do Setup com o
// total, o placar (enviado, velocidade, quanto falta, o tempo, os arquivos) e uma linha por arquivo, em cima da area de
// soltar, que fica travada. A pagina tambem: sair dela (outra area do painel, o Voltar, fechar a aba) pergunta antes, e
// sair cancela o envio e apaga do gabinete o que ja tinha subido dele.
let cgUp = null;
const UP_SEGS = 32, UP_ROW_SEGS = 20;
const UP_COLORS = ["#ff5555", "#ffb86c", "#f1fa8c", "#50fa7b", "#8be9fd"];

function upSize(bytes) {
  if (bytes >= 1e9) return (bytes / 1e9).toFixed(bytes >= 1e11 ? 0 : 1) + " GB";
  if (bytes >= 1e6) return (bytes / 1e6).toFixed(bytes >= 1e7 ? 0 : 1) + " MB";
  return Math.max(0, Math.round(bytes / 1e3)) + " KB";
}
function upClock(seconds) {
  if (!isFinite(seconds) || seconds < 0) return "--:--";
  const s = Math.round(seconds), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60;
  return (h ? h + ":" + String(m).padStart(2, "0") : String(m).padStart(2, "0")) + ":" + String(s % 60).padStart(2, "0");
}
function upSegs(n, cls) {
  return el("div", { class: "up-seg" + (cls ? " " + cls : "") }, ...Array.from({ length: n }, () => el("span", {})));
}
function upFill(bar, frac) {
  const spans = bar.children, lit = Math.round(Math.max(0, Math.min(1, frac)) * spans.length);
  for (let i = 0; i < spans.length; i++) {
    spans[i].style.background = i < lit ? UP_COLORS[Math.floor(i * UP_COLORS.length / spans.length)] : "";
  }
}

// cgUploadRun(PROGRESS, FILES, RUN): o envio dos FILES com o quadro em PROGRESS (a .cg-progress da aba; a area de soltar e
// a .cg-upload ao lado dela). RUN faz o envio (cada cgSendFile/rpSendFile avisa o quadro). Um envio por vez.
async function cgUploadRun(progress, files, run) {
  if (cgUp || !files.length) return;
  const total = files.reduce((a, f) => a + f.size, 0);
  const rows = new Map();
  const score = {};
  const cell = (key) => { score[key] = el("b", {}, "–"); return el("div", {}, el("small", {}, t("up_" + key)), score[key]); };
  const bar = upSegs(UP_SEGS);
  const big = el("div", { class: "up-big" }, "0%");
  const list = el("div", { class: "up-rows" }, ...files.map((file) => {
    const r = { file, loaded: 0, state: "wait", kept: false, seg: upSegs(UP_ROW_SEGS, "small"), pct: el("span", { class: "up-p" }, "0%"),
      chip: el("span", { class: "up-chip wait" }) };
    r.row = el("div", { class: "up-row" }, el("span", { class: "up-f", title: file.name }, file.name), r.seg, r.pct, r.chip);
    rows.set(file, r);
    return r.row;
  }));
  const board = el("div", { class: "up-board", role: "status" },
    el("div", { class: "up-arcade" }, bar, big, el("div", { class: "up-score" }, ...["sent", "speed", "left", "time", "files"].map(cell))),
    list, el("div", { class: "up-banner" }, icon("px-alert"), el("span", {}, el("b", {}, t("up_stay")), " ", t("up_stay_text"))));
  const upload = progress.parentElement && progress.parentElement.querySelector(".cg-upload");
  const cancel = el("button", { type: "button", class: "btn small red" }, icon("g-close"), t("up_cancel"));
  const lock = el("div", { class: "up-lock" }, icon("px-password"),
    el("div", {}, el("b", {}, t("up_locked_title")), el("span", { class: "dim" }, t("up_locked_text").replace("%n", files.length))), cancel);
  const start = performance.now();
  const samples = [];
  const up = {
    xhr: null, cancelled: false, hash: location.hash,
    sent() { let s = 0; for (const r of rows.values()) s += r.state === "ok" ? r.file.size : r.loaded; return s; },
    done() { let n = 0; for (const r of rows.values()) if (r.state === "ok") n++; return n; },
    speed() {
      const now = performance.now();
      while (samples.length > 2 && now - samples[0][0] > 4000) samples.shift();
      if (samples.length < 2) return 0;
      const [t0, s0] = samples[0], [t1, s1] = samples[samples.length - 1];
      return t1 > t0 ? (s1 - s0) / ((t1 - t0) / 1000) : 0;
    },
    draw() {
      const sent = up.sent(), speed = up.speed(), secs = (performance.now() - start) / 1000;
      upFill(bar, total ? sent / total : 0);
      big.textContent = Math.floor(total ? sent / total * 100 : 0) + "%";
      score.sent.textContent = upSize(sent) + " / " + upSize(total);
      score.speed.textContent = speed ? upSize(speed) + "/s" : "–";
      score.left.textContent = speed ? upClock((total - sent) / speed) : "--:--";
      score.time.textContent = upClock(secs);
      score.files.textContent = up.done() + " / " + files.length;
      for (const r of rows.values()) {
        const frac = r.state === "ok" ? 1 : r.file.size ? r.loaded / r.file.size : 0;
        upFill(r.seg, frac);
        r.pct.textContent = Math.floor(frac * 100) + "%";
        const label = { wait: [icon("g-recent"), t("up_state_wait")], go: [icon("g-upload"), t("up_state_go").replace("%s", speed ? upSize(speed) + "/s" : "…")],
          ok: [icon("g-check"), t("up_state_ok")], bad: [icon("g-close"), t("up_state_bad")] }[r.state];
        r.chip.className = "up-chip " + r.state;
        r.chip.replaceChildren(...label);
        r.row.classList.toggle("go", r.state === "go");
      }
    },
    // Os avisos de cgSendFile/rpSendFile.
    begin(file) { const r = rows.get(file); if (r) { r.state = "go"; r.loaded = 0; } up.draw(); },
    progress(file, frac) {
      const r = rows.get(file);
      if (r) r.loaded = frac * file.size;
      samples.push([performance.now(), up.sent()]);
    },
    end(file, ok) { const r = rows.get(file); if (r) r.state = ok ? "ok" : "bad"; up.draw(); },
    // keep: o que ja subiu e esta inteiro no gabinete (o zip, ou as partes juntas nele) nao sai se o envio for cancelado.
    keep(list) { for (const f of list) { const r = rows.get(f); if (r) r.kept = true; } },
  };
  // Cancelar (o botao, ou sair da pagina): o envio em andamento para e o que ja subiu deste envio, e ainda nao virou
  // pacote, sai do gabinete (/api/delete na pasta dos pacotes).
  up.cancel = async () => {
    if (up.cancelled) return;
    up.cancelled = true;
    if (up.xhr) up.xhr.abort();
    for (const r of rows.values()) {
      if (r.state !== "ok" || r.kept) continue;
      await api("/api/delete", { method: "POST", body: JSON.stringify({ root: "roms", path: "custom-packages/" + r.file.name }) }).catch(() => {});
    }
    toast(t("up_canceled"), "bad");
  };
  up.ask = () => {
    const left = up.speed() ? upClock((total - up.sent()) / up.speed()) : "--:--";
    return ask({ title: t("up_leave_title"), text: t("up_leave_text").replace("%a", up.done()).replace("%b", files.length)
      .replace("%c", upSize(up.sent())).replace("%d", upSize(total)).replace("%e", left), yes: t("up_leave_yes"), no: t("up_leave_no"), danger: true });
  };
  cancel.addEventListener("click", async () => { if (await up.ask()) await up.cancel(); });
  cgUp = up;
  document.body.classList.add("up-locked");
  if (upload) { upload.classList.add("up-locked"); upload.prepend(lock); }
  progress.prepend(board);
  up.draw();
  const timer = setInterval(() => up.draw(), 500);
  try {
    await run();
  } finally {
    clearInterval(timer);
    cgUp = null;
    document.body.classList.remove("up-locked");
    if (upload) { upload.classList.remove("up-locked"); lock.remove(); }
    up.draw();
    setTimeout(() => board.remove(), up.cancelled ? 0 : 3000);
  }
}

// Fechar a aba ou recarregar no meio do envio: o aviso do navegador.
window.addEventListener("beforeunload", (ev) => {
  if (!cgUp) return;
  ev.preventDefault();
  ev.returnValue = "";
});
// Outra area do painel (um link, o Voltar): antes do showPage do app.js (este ouvinte foi registrado antes, e para os
// outros), o endereco volta e a pergunta vem. Sair cancela o envio e entao vai.
window.addEventListener("hashchange", (ev) => {
  if (!cgUp || location.hash === cgUp.hash) return;
  ev.stopImmediatePropagation();
  const target = location.hash;
  history.replaceState(null, "", cgUp.hash || location.pathname);
  cgUp.ask().then(async (leave) => {
    if (!leave || !cgUp) return;
    await cgUp.cancel();
    location.hash = target;
  });
});

// ── As pastas compactadas ──

function cgRenderPacked() {
  const pack = el("button", { type: "button", class: "btn ghost small" }, icon("px-add"), t("cg_pack"));
  pack.addEventListener("click", async () => {
    const folder = await pickFolder({ title: t("cg_pack"), start: cg.info.games_dir });
    if (!folder || !(await ask({ title: t("cg_pack"), text: t("cg_pack_ask").replace("%s", folder), yes: t("cg_pack") }))) return;
    cgTask("/api/customgames/squash", { folder, action: "pack" });
  });
  cg.el.packed.replaceChildren(el("h4", {}, icon("px-disk"), t("cg_packed"), pack), el("div", { class: "nics" },
    ...(cg.info.squash || []).map((s) => {
      const unpack = el("button", { type: "button", class: "btn ghost small" }, t("cg_unpack"));
      unpack.addEventListener("click", async () => {
        if (await ask({ title: t("cg_unpack"), text: t("cg_unpack_ask").replace("%s", s.folder), yes: t("cg_unpack") })) {
          cgTask("/api/customgames/squash", { folder: s.folder, action: "unpack" });
        }
      });
      return el("div", { class: "nic-row" }, icon("px-dest"), el("code", {}, s.folder), el("span", { class: "dim" }, s.size),
        s.mounted ? "" : el("span", { class: "tag off" }, t("cg_not_mounted")), unpack);
    })));
}

// ── Criar varios pacotes de uma vez ──
// A tabela: uma linha por jogo (o nome, o tipo, a pasta, o executavel ou
// comando e o modo), e os detalhes de cada uma (a categoria, o ano, a
// desenvolvedora, jogadores, botoes, controles, o joystick e a arte) abertos por
// um botao. Importar de uma pasta (uma linha por subpasta, com a arte, o .key
// e o .ppdb que vieram com ela), colar de uma planilha, duplicar e aplicar um
// campo a todas as linhas. Conferir mostra o que falta em cada linha; criar
// faz um zip por linha em ~/roms/custom-packages, com o resultado de cada uma,
// e pergunta se instala.

function cgBuildMany() {
  const box = cg.el.many;
  const add = el("button", { type: "button", class: "btn ghost small" }, icon("g-plus"), t("cg_rows"));
  add.addEventListener("click", () => { cg.rows.push(cgNewRow({ open: true })); cgTableDraw(true); });
  const importBtn = el("button", { type: "button", class: "btn ghost small" }, icon("px-addfolder"), t("cg_import"));
  importBtn.addEventListener("click", () => cgImport().catch(() => {}));
  const pasteBtn = el("button", { type: "button", class: "btn ghost small" }, icon("g-list"), t("cg_paste"));
  pasteBtn.addEventListener("click", cgPasteDialog);
  const applyBtn = el("button", { type: "button", class: "btn ghost small" }, icon("g-copy"), t("cg_apply_all"));
  applyBtn.addEventListener("click", cgApplyAll);
  const clear = el("button", { type: "button", class: "btn-text quiet" }, t("cg_clear"));
  clear.addEventListener("click", async () => {
    if (cg.rows.length && (await ask({ title: t("cg_clear"), text: t("cg_clear_ask"), yes: t("cg_clear"), danger: true }))) {
      cg.rows = [];
      cgTableDraw();
    }
  });
  const open = el("button", { type: "button", class: "btn-text quiet" }, t("cg_open_all"));
  open.addEventListener("click", () => {
    const all = cg.rows.some((r) => !r.open);
    cg.rows.forEach((r) => { r.open = all; });
    cgTableDraw();
  });
  cg.el.manyCheck = el("button", { type: "button", class: "btn ghost" }, t("cg_check"));
  cg.el.manyCheck.addEventListener("click", () => cgCheckMany().catch(() => {}));
  cg.el.manyGo = el("button", { type: "button", class: "btn" }, icon("px-add"), t("cg_create_many"));
  cg.el.manyGo.addEventListener("click", () => cgCreateMany().catch(() => {}));
  cg.el.table = el("table", { class: "cg-table cg-many" });
  cg.el.manyStatus = el("div", { class: "cg-status", role: "status" });
  box.replaceChildren(el("p", { class: "dim cg-folder" }, t("cg_many_note").replace("%s", cgPackagesWhere())),
    el("div", { class: "cg-toolbar" }, add, importBtn, pasteBtn, applyBtn, el("span", { class: "cg-tbend" }, open, clear)),
    el("div", { class: "cg-many-box" }, el("div", { class: "cg-table-wrap" }, cg.el.table)), cg.el.manyStatus,
    el("div", { class: "cg-foot" }, el("span", { class: "dim" }, t("cg_draft")), el("span", { class: "grow" }), cg.el.manyCheck, cg.el.manyGo));
  // Colar no meio da tabela: as linhas da planilha a partir dessa.
  cg.el.table.addEventListener("paste", (ev) => {
    const text = (ev.clipboardData || window.clipboardData).getData("text");
    if (!/[\t\n]/.test(text.trim())) return;
    ev.preventDefault();
    cgPaste(text);
  });
  box.dataset.built = "1";
}

function cgRenderMany() {
  if (!cg.el.many.dataset.built) cgBuildMany();
  cgTableDraw();
}

// A conta de linhas e o botao de criar.
function cgManyButtons() {
  const n = cg.rows.length;
  cg.el.manyGo.replaceChildren(icon("px-add"), t(n === 1 ? "cg_create_many_1" : "cg_create_many").replace("%n", n));
  cg.el.manyGo.disabled = !n || cg.manyBusy;
  cg.el.manyCheck.disabled = !n || cg.manyBusy;
  cgCreateMode(cg.createMode);
}

function cgTableDraw(focusLast) {
  const table = cg.el.table;
  if (!table) return;
  const head = el("tr", {}, el("th", { class: "num" }, "#"), ...CG_COLUMNS.map((c) => el("th", { scope: "col" }, t(c === "run" ? "cg_f_run" : "cg_f_" + c))), el("th", {}));
  const body = cg.rows.length ? cg.rows.flatMap((row, i) => cgTableRow(row, i)) : [el("tr", { class: "cg-none" },
    el("td", { colspan: String(CG_COLUMNS.length + 2), class: "dim" }, t("cg_rows_none")))];
  table.replaceChildren(el("thead", {}, head), el("tbody", {}, ...body));
  cgManyButtons();
  cgDraftSave();
  if (focusLast) {
    const last = [...table.querySelectorAll("tbody tr.cg-row")].pop();
    const input = last && last.querySelector("input[type=text]");
    if (input) input.focus();
  }
}

// Quantos campos dos detalhes a linha tem preenchidos (o numero no botao).
function cgDetailsFilled(row) {
  return [row.crop ? "x" : "", row.category, row.year.trim(), row.developer.trim(), row.players, row.buttons, row.controls.length ? "x" : "",
    row.joystick ? "x" : "", row.snap, row.video, row.text, row.logo, row.icon].filter(Boolean).length;
}

// A linha da tabela, e logo abaixo os detalhes dela quando abertos.
function cgTableRow(row, index) {
  const redraw = () => { cgTableDraw(); };
  const ctl = cgControls(row, { redraw, package: true });
  const toggle = el("button", { type: "button", class: "icon-btn small cg-detbtn" + (row.open ? " on" : ""), "aria-expanded": String(!!row.open),
    title: t("cg_details"), "aria-label": t("cg_details") + ": " + (row.name || index + 1) }, icon("g-chevd"));
  const filled = cgDetailsFilled(row);
  if (filled) toggle.append(el("i", { class: "cg-detcount" }, String(filled)));
  toggle.addEventListener("click", () => { row.open = !row.open; cgTableDraw(); });
  const dup = el("button", { type: "button", class: "icon-btn small", title: t("cg_dup"), "aria-label": t("cg_dup") }, icon("g-copy"));
  dup.addEventListener("click", () => {
    const copy = cgNewRow(Object.assign({}, row, { id: undefined, name: "", snap: null, video: null, text: null, logo: null, icon: null, errors: {}, state: "",
      error: "", controls: row.controls.slice(), exes: row.exes.slice(), programs: row.programs.slice() }));
    copy.id = ++cg.seq;
    cg.rows.splice(index + 1, 0, copy);
    cgTableDraw();
  });
  const del = el("button", { type: "button", class: "icon-btn small", title: t("cg_remove"), "aria-label": t("cg_remove") }, icon("g-trash"));
  del.addEventListener("click", () => { cg.rows.splice(index, 1); cgTableDraw(); });
  const detailErrors = CG_DETAILS.some((c) => cgFieldError(row, c));
  const state = row.state === "ok" ? el("span", { class: "tag on" }, t("cg_row_ok"))
    : row.state === "working" ? el("span", { class: "tag" }, t("cg_row_working"))
      : row.error ? el("span", { class: "cg-err" }, row.error) : detailErrors && !row.open ? el("span", { class: "cg-err" }, t("cg_row_details_bad")) : "";
  const main = el("tr", { class: "cg-row" + (row.state ? " " + row.state : "") + (Object.keys(row.errors).length ? " bad" : "") },
    el("td", { class: "num" }, String(index + 1)),
    ...CG_COLUMNS.map((c) => {
      const td = el("td", { "data-label": t(c === "run" ? "cg_f_run" : "cg_f_" + c), class: "c-" + c });
      td.append(ctl[c]);
      const err = cgFieldError(row, c);
      if (err) {
        td.classList.add("bad");
        td.append(el("small", { class: "cg-err" }, err));
      }
      return td;
    }),
    el("td", { class: "c-act" }, toggle, dup, del, state));
  const rows = [main];
  if (row.open) {
    rows.push(el("tr", { class: "cg-detail" }, el("td", {}), el("td", { colspan: String(CG_COLUMNS.length + 1) },
      el("div", { class: "cg-one cg-detailgrid" }, ...CG_DETAILS.map((f) => {
        const field = cgField(f, ctl[f]);
        const err = cgFieldError(row, f);
        if (err) {
          field.classList.add("bad");
          field.append(el("small", { class: "cg-err" }, err));
        }
        return field;
      })))));
  }
  return rows;
}

// O erro do Setup cai na coluna dela (exe e command sao a mesma coluna).
function cgFieldError(row, column) {
  const map = { run: ["exe", "command"], art: ["snap", "logo", "icon", "video", "text", "key", "ppdb"], name: ["name"], platform: ["platform"],
    wine: ["wine"], screen: [],
    folder: ["folder"], mode: ["mode"], category: ["category"], year: ["year"], developer: ["developer"], players: ["players"],
    buttons: ["buttons"], controls: ["controls"] };
  return (map[column] || []).map((f) => row.errors[f]).filter(Boolean).join(" ");
}

// Aplicar a todas as linhas: um campo com o valor escolhido aqui (o modo, o
// runner, a categoria, o ano, a desenvolvedora, jogadores, botoes, controles, o
// joystick).
function cgApplyAll() {
  if (!cg.rows.length) { toast(t("cg_rows_none"), "bad"); return; }
  const dlg = cgDialog();
  const fields = ["mode", "screen", "crop", "runner", "category", "year", "developer", "players", "buttons", "controls", "joystick"];
  const tmp = cgNewRow({ platform: "windows" });
  const pick = el("select", { "aria-label": t("cg_apply_field") }, ...fields.map((f) => el("option", { value: f }, t("cg_f_" + f))));
  const holder = el("div", { class: "cg-apply-value" });
  const draw = () => {
    const ctl = cgControls(tmp, { redraw: draw, package: true });
    if (pick.value === "runner") {
      const runner = el("select", { "aria-label": t("cg_f_runner") }, ...[["portproton", t("cg_runner_portproton")], ["wine", t("cg_runner_wine")],
        ["wine-staging", t("cg_runner_staging")]].map(([v, label]) => el("option", { value: v }, label)));
      runner.value = tmp.runner;
      runner.addEventListener("change", () => { tmp.runner = runner.value; });
      holder.replaceChildren(runner, el("small", { class: "dim" }, t("cg_apply_runner_note")));
    } else holder.replaceChildren(ctl[pick.value]);
  };
  pick.addEventListener("change", draw);
  draw();
  const go = el("button", { type: "submit", class: "btn" }, icon("px-ok"), t("cg_apply_go").replace("%n", cg.rows.length));
  const cancel = el("button", { type: "button", class: "btn ghost" }, t("cg_cancel"));
  cancel.addEventListener("click", () => dlg.close());
  const form = el("form", { class: "cg-form", method: "dialog" }, el("h3", {}, t("cg_apply_all")), el("p", { class: "dim" }, t("cg_apply_note")),
    el("label", { class: "cg-field" }, el("span", {}, t("cg_apply_field")), pick), el("div", { class: "cg-field" }, el("span", {}, t("cg_apply_value")), holder),
    el("footer", {}, cancel, go));
  form.addEventListener("submit", (ev) => {
    ev.preventDefault();
    const f = pick.value;
    for (const r of cg.rows) {
      r.errors = {}; r.state = ""; r.error = "";
      if (f === "mode") { r.mode = tmp.mode; r.modeOther = tmp.modeOther; }
      else if (f === "screen") { r.screen = tmp.screen; r.screenOther = tmp.screenOther; }
      else if (f === "controls") r.controls = tmp.controls.slice();
      else if (f === "runner") { if (r.platform === "windows") r.runner = tmp.runner; }
      else if (f === "year" || f === "developer") r[f] = tmp[f];
      else r[f] = tmp[f];
    }
    dlg.close();
    cgTableDraw();
    toast(t("cg_applied").replace("%n", cg.rows.length), "ok");
  });
  dlg.replaceChildren(form);
  dlg.showModal();
}

// ── A tabela ──

function cgNewRow(values) {
  return Object.assign({ id: ++cg.seq, group: "", name: "", platform: "windows", folder: "", exe: "", command: "", mode: "480i",
    modeOther: "", screen: "", screenOther: "", wineOpts: {}, crop: false, category: "", year: "", developer: "", players: "", buttons: "", controls: [], joystick: false, snap: null, video: null, text: null, logo: null, icon: null, key: null, ppdb: null,
    wine: "", runner: "portproton", exes: [], programs: [], errors: {}, state: "", error: "", open: false }, values || {});
}

// A arte de uma linha: {id} subida pela pessoa, ou {path} a que veio com a
// pasta do jogo (fica no gabinete; a miniatura vem dele).
const cgArtUrl = (path, kind) => "/api/customgames/art?path=" + encodeURIComponent(path) + (kind ? "&kind=" + kind : "");
const cgBase = (path) => path.split("/").pop();
// A arte guardada na espera do servidor (a que subiu ou a capturada no teste).
const cgStagedUrl = (id) => "/api/customgames/staged?id=" + encodeURIComponent(id);

// cgFound: o que veio com a pasta (a estrutura do pacote: JOGO.jpg, .mp4,
// .txt, .key, .ppdb e o JOGO.cfg) na linha. O que a pessoa subiu fica; o que
// veio de outra pasta antes sai.
function cgFound(row, found) {
  if (found.path) row.folder = found.path;
  for (const key of ["snap", "video", "text", "logo", "icon"]) {
    if (row[key] && row[key].id) continue;
    const path = found[key] || "";
    row[key] = path ? { path, name: cgBase(path), url: cgArtUrl(path, key === "snap" ? "" : key) } : null;
  }
  for (const key of ["key", "ppdb"]) row[key] = found[key] ? { path: found[key], name: cgBase(found[key]) } : null;
  const cfg = found.cfg || {};
  if (cfg.mode) Object.assign(row, cgSplitMode(cfg.mode));
  // As configuracoes do Windows que o JOGO.cfg traz.
  const wineKeys = Object.keys(cfg).filter((k) => k.startsWith("wine_"));
  if (wineKeys.length) row.wineOpts = Object.fromEntries(wineKeys.map((k) => [k, cfg[k]]));
  if (cfg.runner) row.runner = cfg.runner;
  if (cfg.crop169 === "1") row.crop = true;
  if (cfg.category && !row.category) row.category = cfg.category;
  if (cfg.year && !row.year) row.year = cfg.year;
  if (cfg.developer && !row.developer) row.developer = cfg.developer;
  if (cfg.players && !row.players) row.players = cfg.players;
  if (cfg.buttons && !row.buttons) row.buttons = cfg.buttons;
  if (cfg.controls && !row.controls.length) row.controls = cfg.controls.split(",");
  // O exe= (ou command=) do JOGO.cfg vence o que o scan adivinhou.
  if (found.cfg_run && row.platform !== "command") {
    row.platform = found.platform;
    if (found.platform === "windows") row.exe = found.exe; else row.command = found.command;
  }
}

// O que veio com a pasta, para a mensagem: "imagem, video, .key".
function cgFoundList(row) {
  return [["snap", "cg_f_snap"], ["logo", "cg_f_logo"], ["icon", "cg_f_icon"], ["video", "cg_f_video"], ["text", "cg_f_text"], ["key", "cg_f_key"], ["ppdb", "cg_f_ppdb"]]
    .filter(([k]) => row[k] && row[k].path).map(([, label]) => t(label).toLowerCase());
}

function cgDraftLoad() {
  try {
    const saved = JSON.parse(localStorage.getItem(CG_DRAFT) || "null");
    if (saved && Array.isArray(saved.rows)) {
      // Um pacote e do Windows ou do Linux: as linhas de um rascunho de antes, de um comando, ficam de fora.
      cg.rows = saved.rows.filter((r) => r.platform !== "command")
        .map((r) => cgNewRow(Object.assign({}, r, { id: undefined, group: "", state: "", error: "", errors: {} })));
      cg.rows.forEach((r) => {
        r.id = ++cg.seq;
        // Os enderecos do navegador (blob:) nao voltam: a arte da pasta, sim.
        for (const k of ["snap", "video", "text", "logo", "icon"]) {
          if (r[k]) r[k].url = r[k].path ? cgArtUrl(r[k].path, k === "snap" ? "" : k) : r[k].id && k !== "text" ? cgStagedUrl(r[k].id) : "";
        }
      });
    }
  } catch (e) { /* sem armazenamento */ }
}

function cgDraftSave() {
  try {
    const rows = cg.rows.map((r) => {
      const out = Object.assign({}, r);
      delete out.errors; delete out.state; delete out.error;
      if (out.snap) out.snap = { id: out.snap.id, path: out.snap.path, name: out.snap.name };
      return out;
    });
    if (rows.length) localStorage.setItem(CG_DRAFT, JSON.stringify({ rows }));
    else localStorage.removeItem(CG_DRAFT);
  } catch (e) { /* sem armazenamento */ }
}

// cgGroupSelect: o dropdown dos grupos, com "+ Novo grupo…" no fim.
function cgGroupSelect(value, onChange) {
  const select = el("select", { "aria-label": t("cg_f_group") });
  const fill = (current) => {
    select.replaceChildren(el("option", { value: "" }, t("cg_none")), ...cgGroups().map((g) => el("option", { value: g }, g)),
      el("option", { value: "+new" }, t("cg_new_group_opt")));
    select.value = current || "";
  };
  fill(value);
  select.addEventListener("change", async () => {
    if (select.value !== "+new") return onChange(select.value);
    // O grupo novo nasce na hora (a pasta dele) e entra na escolha.
    const name = await cgNewGroup();
    if (name) {
      onChange(name);
      fill(name);
    } else fill(value);
  });
  return select;
}

// cgControls: os campos de uma linha (na tabela, na ficha de um jogo ou no Criar
// pacote). Mudar o tipo ou a pasta redesenha (o executavel depende deles).
// package: a linha e de um pacote (so Windows ou Linux, com o joystick); cards:
// a arte em cartoes com a bandeja de captura (o Criar pacote de um jogo e o Editar);
// editing: um jogo instalado (o tipo nao muda); runner: o que o abre aparece
// mesmo editando.
// ── As configuracoes avancadas dos jogos do Windows (PortProton, Wine e Wine Staging) ──
// As mesmas opcoes em tres lugares: as gerais (Packages > PC games > Windows settings, o fliperos.conf), as de um pacote
// a criar e as de um jogo instalado (o cfg dele; Editar). No pacote e no jogo cada uma comeca em "Padrao": segue a geral
// (e muda com ela). Quem sabe o que cada uma faz e o config/fliperos-customgame (WINE_OPTIONS, wine-options).
// A tela que o jogo ve (o /LxA do modo, o "240p hack" de antes) fica ao lado do modo, nao aqui.

// As opcoes, as gerais e os Wines do PortProton, lidos uma vez (de novo depois de gravar as gerais).
function cgWineLoad(again) {
  if (!cg.winePromise || again) {
    cg.winePromise = api("/api/customgames/wine").then(async (res) => {
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || res.statusText);
      cg.wine = data;
      return data;
    });
    cg.winePromise.catch(() => { cg.winePromise = null; });
  }
  return cg.winePromise;
}

// "chave=valor|..." (o que vai ao Setup) de {chave: valor}, so as que tem valor.
function cgWineText(values) {
  return Object.entries(values || {}).filter(([, v]) => v !== "" && v != null).map(([k, v]) => k + "=" + v).join("|");
}

// Quantas o jogo muda.
const cgWineCount = (values) => Object.values(values || {}).filter((v) => v !== "" && v != null).length;

// O rotulo de uma escolha: o texto do painel (cg_wov_CHAVE_VALOR) ou o do Setup.
function cgWineChoiceLabel(opt, value) {
  const key = "cg_wov_" + opt.key + "_" + value;
  const text = t(key);
  if (text !== key) return text;
  const choice = (opt.choices || []).find((c) => c.value === value);
  if (choice) return choice.label;
  const version = ((cg.wine && cg.wine.versions) || []).find((v) => v.value === value);
  return version ? version.label : value;
}

// O que vale sem nada escolhido: a geral (num pacote ou jogo) ou o automatico.
function cgWineDefaultLabel(opt, inherit) {
  const global = (cg.wine && cg.wine.global) || {};
  const value = inherit ? global[opt.key] : "";
  if (value) return cgWineChoiceLabel(opt, value);
  if (opt.kind === "version") return t("cg_wo_version_auto");
  if (opt.neutral) return cgWineChoiceLabel(opt, opt.neutral);
  return t("cg_wo_none");
}

// O wine_env ("NOME=valor;NOME=valor") em pares: o ; so separa antes de um NOME= (o DXVK_CONFIG="a = 0; b = 1" fica
// inteiro), como o wine_env_pairs do config/fliperos-customgame.
function cgWineEnvPairs(text) {
  return String(text || "").replace(/\r/g, "").replace(/\n/g, ";").split(/;(?=\s*[A-Za-z_][A-Za-z0-9_]*\s*=)/)
    .map((e) => e.trim().replace(/^;+|;+$/g, "").trim()).filter(Boolean)
    .map((e) => { const i = e.indexOf("="); return i < 0 ? [e, ""] : [e.slice(0, i).trim(), e.slice(i + 1).trim()]; });
}

// As variaveis que as opcoes escolhidas poem, "NOME=valor" em ordem: o options_env do config/fliperos-customgame, pela
// tabela env de cada opcao que o wine-options manda. inherit: o "Padrao" vale a geral; runner: o do jogo; hz: o do modo
// (o VSync desligado limita os quadros nele).
function cgWineOptionLines(values, { inherit, runner, hz } = {}) {
  const global = inherit ? (cg.wine && cg.wine.global) || {} : {};
  const opts = (cg.wine && cg.wine.options) || [];
  const r = runner === "wine" || runner === "wine-staging" ? "wine" : "portproton";
  const eff = (key) => {
    const opt = opts.find((o) => o.key === key);
    const v = values[key] || global[key] || "";
    return opt && v === opt.neutral ? "" : v;
  };
  // O merge_env: a ultima de cada nome vale, o DXVK_CONFIG soma.
  const out = [];
  const add = (pairs) => {
    for (const [n, x] of pairs) {
      const at = out.findIndex(([m]) => m === n);
      if (at >= 0 && n === "DXVK_CONFIG") { out[at] = [n, out[at][1].replace(/[;\s]+$/, "") + "; " + x]; continue; }
      if (at >= 0) out.splice(at, 1);
      out.push([n, x]);
    }
  };
  const fpsOpt = opts.find((o) => o.key === "wine_fps");
  const fpsPairs = (rate) => (((fpsOpt && fpsOpt.env && fpsOpt.env[r]) || {})["*"] || []).map(([n, x]) => [n, x.split("{v}").join(rate)]);
  for (const opt of opts) {
    const v = eff(opt.key);
    if (!v || !opt.env) continue;
    add(opt.kind === "fps" ? fpsPairs(v) : (opt.env[r] || {})[v] || []);
    // O VSync desligado limita os quadros ao Hz da tela, sem um limite de FPS escolhido.
    if (opt.key === "wine_vsync" && v === "off" && !eff("wine_fps")) add(fpsPairs(String(hz || 60)));
  }
  return out.map(([n, x]) => n + "=" + x);
}

// O Hz do modo de uma linha de pacote ou jogo ("640x240@60/800x600" da 60); 60 sem ele.
function cgRowHz(row) {
  const m = /@([\d.]+)/.exec(String((row.mode === "other" ? row.modeOther : row.mode) || ""));
  const hz = m ? Math.round(parseFloat(m[1])) : 60;
  return hz >= 10 && hz <= 360 ? hz : 60;
}

// Os campos das opcoes. values: {chave: valor} (muda no lugar); inherit: num pacote ou jogo (o "Padrao" segue a geral);
// changed(): a cada mudanca; game(): {runner, hz} do jogo, para o campo Parameters mostrar o que as opcoes poem nele.
function cgWineFields(values, { inherit, changed, game } = {}) {
  const box = el("div", { class: "cg-wine-grid" });
  const draw = () => {
    const opts = (cg.wine && cg.wine.options) || [];
    // O campo Parameters: em cima as linhas que as opcoes poem (refeitas a cada mudanca), embaixo as da pessoa.
    const refresh = [];
    box.replaceChildren(...opts.map((opt) => {
      const set = (v) => {
        if (v === "" || v == null) delete values[opt.key]; else values[opt.key] = v;
        refresh.forEach((f) => f());
        if (changed) changed();
      };
      const now = values[opt.key] || "";
      // No geral, o neutro tem o proprio nome (Automatico, Desligado, Sem limite); num jogo, "Padrao: a geral".
      const defaultText = inherit ? t("cg_wo_default") + ": " + cgWineDefaultLabel(opt, true)
        : opt.neutral ? cgWineChoiceLabel(opt, opt.neutral) : t("cg_wo_auto") + ": " + cgWineDefaultLabel(opt, false);
      let control;
      if (opt.kind === "choice" || opt.kind === "version" || opt.kind === "fps") {
        const choices = opt.kind === "version" ? ((cg.wine && cg.wine.versions) || []).map((v) => v.value)
          : (opt.choices || []).map((c) => c.value);
        // No geral o neutro (auto, off, 0) e o proprio "sem valor".
        const shown = inherit ? choices : choices.filter((v) => v !== opt.neutral);
        if (now && !shown.includes(now)) shown.push(now);
        const s = el("select", { "aria-label": t("cg_wo_" + opt.key) }, el("option", { value: "" }, defaultText),
          ...shown.map((v) => el("option", { value: v }, cgWineChoiceLabel(opt, v))));
        if (opt.kind === "fps") s.append(el("option", { value: "other" }, t("cg_wo_fps_other")));
        s.value = now;
        control = s;
        if (opt.kind === "fps") {
          const num = el("input", { type: "number", min: "10", max: "360", step: "1", value: now, class: "cg-wine-num",
            "aria-label": t("cg_wo_" + opt.key), hidden: "" });
          s.addEventListener("change", () => {
            num.hidden = s.value !== "other";
            if (s.value === "other") { num.focus(); return; }
            set(s.value);
          });
          num.addEventListener("change", () => set(num.value.trim()));
          control = el("div", { class: "cg-wine-fpsbox" }, s, num);
        } else {
          s.addEventListener("change", () => set(s.value));
        }
      } else if (opt.kind === "env") {
        // Uma por linha. As das opcoes ficam numa caixa so de leitura em cima (mudam pelas opcoes); as digitadas vao por cima
        // delas (o DXVK_CONFIG soma). Sem nada no jogo, a geral aparece como as das opcoes.
        const auto = el("pre", { class: "cg-wine-auto code-in", "aria-live": "polite" });
        const drawAuto = () => {
          const g = game ? game() : {};
          const lines = cgWineOptionLines(values, { inherit, runner: g.runner, hz: g.hz });
          const global = inherit && !values[opt.key] ? ((cg.wine && cg.wine.global) || {})[opt.key] : "";
          lines.push(...cgWineEnvPairs(global).map(([n, x]) => n + "=" + x));
          auto.textContent = lines.length ? lines.join("\n") : t("cg_wo_params_none");
          auto.classList.toggle("empty", !lines.length);
        };
        refresh.push(drawAuto);
        drawAuto();
        const area = el("textarea", { rows: "4", spellcheck: "false", class: "code-in", "aria-label": t("cg_wo_" + opt.key),
          placeholder: "DXVK_HUD=fps\nDXVK_CONFIG=dxgi.maxFrameLatency = 1" });
        area.value = cgWineEnvPairs(now).map(([n, x]) => n + "=" + x).join("\n");
        area.addEventListener("change", () => set(cgWineEnvPairs(area.value).map(([n, x]) => n + "=" + x).join(";")));
        control = el("div", { class: "cg-wine-params" }, el("small", { class: "dim" }, t("cg_wo_params_auto")), auto,
          el("small", { class: "dim" }, t("cg_wo_params_own")), area);
        box.cgWineRefresh = drawAuto;
      } else {
        const ph = { dlls: "d3d9,dinput8=n,b;xinput1_3=b", text: "-windowed -nosound" }[opt.kind] || "";
        const input = el("input", { type: "text", value: now, spellcheck: "false", class: "code-in", placeholder: inherit && cgWineDefaultLabel(opt, true) !== t("cg_wo_none")
          ? cgWineDefaultLabel(opt, true) : ph, "aria-label": t("cg_wo_" + opt.key) });
        input.addEventListener("change", () => set(input.value.trim()));
        control = input;
      }
      const hint = t("cg_wo_" + opt.key + "_hint");
      return el(opt.kind === "env" ? "div" : "label", { class: "cg-field cg-wine-f cg-wine-" + opt.kind + (now ? " set" : "") },
        el("span", {}, t("cg_wo_" + opt.key)), control, hint !== "cg_wo_" + opt.key + "_hint" ? el("small", { class: "dim" }, hint) : "");
    }));
  };
  if (cg.wine) draw();
  else {
    box.replaceChildren(loader(t("cg_loading")));
    cgWineLoad().then(draw).catch((e) => box.replaceChildren(el("p", { class: "error" }, String(e.message || e))));
  }
  return box;
}

// O bloco das configuracoes avancadas de um pacote ou de um jogo do Windows: fechado, com quantas o jogo muda no titulo.
function cgWineSection(row, changed) {
  row.wineOpts = row.wineOpts || {};
  const count = el("span", { class: "tag" });
  const show = () => {
    const n = cgWineCount(row.wineOpts);
    count.textContent = n ? t("cg_wo_changed").replace("%d", n) : t("cg_wo_all_default");
    count.classList.toggle("on", !!n);
  };
  show();
  const reset = el("button", { type: "button", class: "btn small ghost" }, icon("px-reset"), t("cg_wo_reset"));
  const fields = el("div", {});
  const drawFields = () => fields.replaceChildren(cgWineFields(row.wineOpts, { inherit: true,
    changed: () => { show(); changed(); }, game: () => ({ runner: row.runner, hz: cgRowHz(row) }) }));
  reset.addEventListener("click", () => {
    row.wineOpts = {};
    show();
    drawFields();
    changed();
  });
  drawFields();
  const details = el("details", { class: "cg-wine" }, el("summary", {}, icon("px-setup"), t("cg_wo_title"), count),
    el("p", { class: "dim" }, t("cg_wo_intro_game")), fields, el("div", { class: "cg-wine-foot" }, reset));
  // O runner e o modo mudam fora daqui: as linhas das opcoes sao refeitas ao abrir.
  details.addEventListener("toggle", () => { const grid = fields.firstChild; if (details.open && grid && grid.cgWineRefresh) grid.cgWineRefresh(); });
  if (cgWineCount(row.wineOpts)) details.open = true;
  return details;
}

// A pagina das configuracoes gerais (Packages > PC games > Windows settings).
function cgWinePage() {
  const box = cg.el.wine;
  box.replaceChildren(loader(t("cg_loading")));
  cgWineLoad().then((data) => {
    const values = Object.assign({}, data.global || {});
    const status = el("div", { class: "cg-create-status", role: "status" });
    const save = el("button", { type: "button", class: "btn" }, icon("px-save"), t("cg_save"));
    const reset = el("button", { type: "button", class: "btn ghost" }, icon("px-reset"), t("cg_wo_reset_all"));
    const game = () => ({ runner: "portproton", hz: t("cg_wo_params_hz") });
    let fields = cgWineFields(values, { changed: () => status.replaceChildren(), game });
    reset.addEventListener("click", () => {
      for (const k of Object.keys(values)) delete values[k];
      const fresh = cgWineFields(values, { changed: () => status.replaceChildren(), game });
      fields.replaceWith(fresh);
      fields = fresh;
      status.replaceChildren(el("span", { class: "dim" }, t("cg_wo_reset_note")));
    });
    save.addEventListener("click", async () => {
      save.disabled = true;
      try {
        // Todas vao: a que ficou vazia sai do fliperos.conf.
        const body = {};
        for (const opt of data.options || []) body[opt.key] = values[opt.key] || "";
        const res = await api("/api/customgames/wine", { method: "POST", body: JSON.stringify({ values: body }) });
        const out = await res.json().catch(() => ({}));
        if (!res.ok) { status.replaceChildren(el("span", { class: "error" }, out.error || res.statusText)); return; }
        await cgWineLoad(true);
        status.replaceChildren(el("span", { class: "ok" }, t("cg_wo_saved")));
        toast(t("cg_wo_saved"), "ok");
      } finally {
        save.disabled = false;
      }
    });
    box.replaceChildren(el("section", { class: "cg-wine-page" },
      el("h3", {}, icon("px-setup"), t("cg_wo_global_title")),
      el("p", { class: "dim" }, t("cg_wo_intro_global")),
      fields, status, el("footer", { class: "cg-wine-foot" }, reset, save)));
  }).catch((e) => box.replaceChildren(el("p", { class: "error" }, String(e.message || e))));
}

// A tela que o jogo ve: o modo do tubo fica, e o jogo ve uma tela maior (LxA), reduzida nele. Para o jogo do Windows que so
// abre num tamanho (640x480, 800x600...) ou que quer mais pixels para desenhar. O "240p hack" de antes e 240p + 640x480.
const CG_SCREENS = ["640x480", "800x600", "1024x768", "1280x720", "1280x960", "1920x1080"];
const cgRowScreen = (row) => (row.screen === "other" ? (row.screenOther || "").trim() : row.screen || "");

// O modo e a tela de um modo gravado ("640x240@60/640x480"): {mode, modeOther, screen, screenOther} para a linha.
function cgSplitMode(value) {
  const [base, screen] = String(value || "640x480@60").split("/");
  const known = ((cg.info && cg.info.modes) || []).find((m) => m.value === base && m.label !== "240p-hack");
  return { mode: known ? known.label : "other", modeOther: known ? "" : base,
    screen: !screen ? "" : CG_SCREENS.includes(screen) ? screen : "other", screenOther: screen && !CG_SCREENS.includes(screen) ? screen : "" };
}

function cgControls(row, { redraw, editing, package: pkg, cards, runner } = {}) {
  const changed = (structural) => {
    row.state = "";
    row.error = "";
    row.errors = {};
    cgDraftSave();
    if (structural && redraw) redraw();
  };
  const text = (key, placeholder, cls) => {
    const input = el("input", { type: "text", value: row[key] || "", placeholder: placeholder || "",
      "aria-label": t("cg_f_" + (key === "modeOther" ? "mode" : key)),
      spellcheck: "false", class: cls || "" });
    input.addEventListener("input", () => { row[key] = input.value; changed(false); });
    return input;
  };
  const select = (key, options, structural) => {
    const s = el("select", { "aria-label": t("cg_f_" + key) }, ...options.map(([v, label]) => el("option", { value: v }, label)));
    s.value = row[key] || "";
    s.addEventListener("change", () => { row[key] = s.value; changed(structural); });
    return s;
  };
  const out = {};
  out.group = cgGroupSelect(row.group, (value) => { row.group = value; changed(false); });
  out.name = text("name", t("cg_ph_name"));
  // Um pacote (Criar pacote) e so do Windows ou do Linux.
  out.platform = editing ? el("span", { class: "tag" }, t("cg_" + row.platform))
    : select("platform", CG_PLATFORMS.filter((p) => !pkg || p !== "command").map((p) => [p, t("cg_" + p)]), true);
  // A pasta: digitada ou escolhida no dialogo; ao mudar, o scan acha os
  // executaveis (e o nome, se ainda nao tem).
  const folder = text("folder", t("cg_ph_folder"), "code-in");
  folder.addEventListener("change", () => cgScanRow(row, redraw));
  const pick = el("button", { type: "button", class: "icon-btn small", title: t("cg_pick"), "aria-label": t("cg_pick") }, icon("px-dest"));
  pick.addEventListener("click", async () => {
    const path = await pickFolder({ title: t("cg_f_folder") + (row.name ? ": " + row.name : ""),
      start: row.folder || (cg.info && cg.info.games_dir) || "" });
    if (!path) return;
    row.folder = path;
    folder.value = path;
    await cgScanRow(row, redraw);
  });
  out.folder = el("div", { class: "cg-pickfield" }, folder, pick);
  // O executavel (Windows): os .exe achados; o comando (Linux e Comando).
  if (row.platform === "windows") {
    const exes = row.exes.length ? row.exes : row.exe ? [row.exe] : [];
    if (exes.length) {
      out.run = select("exe", [["", t("cg_none")], ...exes.map((x) => [x, x])], false);
      if (!row.exe) { row.exe = exes[0]; out.run.value = row.exe; }
    } else {
      out.run = text("exe", row.folder ? t("cg_no_exe") : "game.exe", "code-in");
    }
    // O que roda o jogo (runner= no cfg): PortProton (o padrao), Wine ou Wine
    // Staging; o executavel e o runner de um jogo instalado tambem se editam.
    if (!editing || runner) {
      out.run = el("div", { class: "cg-runner" }, out.run, select("runner", [["portproton", t("cg_runner_portproton")],
        ["wine", t("cg_runner_wine")], ["wine-staging", t("cg_runner_staging")]], true));
    }
  } else {
    out.run = text("command", row.platform === "native" ? t("cg_ph_native") : t("cg_ph_command"), "code-in");
    if (row.platform === "native" && row.programs.length) {
      const list = el("datalist", { id: "cg-prog-" + row.id }, ...row.programs.map((p) => el("option", { value: "./" + p.replace(/ /g, "\\ ") })));
      out.run.setAttribute("list", list.id);
      out.run = el("div", {}, out.run, list);
    }
  }
  // O modo: 240p, 240p hack (Mugen), 480i ou outro (o campo LxA@Hz aparece).
  const modes = ((cg.info && cg.info.modes) || [{ label: "240p" }, { label: "480i" }])
    .filter((m) => m.label !== "240p-hack" || row.mode === "240p-hack")
    .map((m) => [m.label, m.label === "240p-hack" ? t("cg_mode_hack") : m.label]);
  // O campo LxA@Hz existe sempre e so aparece com "outro": quem nao redesenha
  // (o Editar) mostra o campo do mesmo jeito.
  const mode = select("mode", [...modes, ["other", t("cg_mode_other")]], true);
  const modeOther = text("modeOther", t("cg_ph_mode"), "code-in");
  modeOther.hidden = row.mode !== "other";
  mode.addEventListener("change", () => {
    modeOther.hidden = mode.value !== "other";
    if (!modeOther.hidden && modeOther.isConnected) modeOther.focus();
  });
  out.mode = el("div", { class: "cg-mode" }, mode, modeOther);
  // A tela que o jogo ve (o /LxA do modo): nenhuma (a do modo), uma da lista ou outra (o campo LxA).
  {
    const screen = select("screen", [["", t("cg_screen_none")], ...CG_SCREENS.map((s) => [s, s.replace("x", "×")]),
      ["other", t("cg_screen_other")]], false);
    const screenOther = text("screenOther", "1600x1200", "code-in");
    screenOther.setAttribute("aria-label", t("cg_f_screen"));
    screenOther.hidden = row.screen !== "other";
    screen.addEventListener("change", () => {
      screenOther.hidden = screen.value !== "other";
      if (!screenOther.hidden && screenOther.isConnected) screenOther.focus();
    });
    out.screen = el("div", { class: "cg-mode cg-screen" }, el("div", { class: "cg-mode" }, screen, screenOther),
      el("small", { class: "dim" }, t("cg_screen_hint")));
  }
  // As configuracoes avancadas do Windows (um jogo ou pacote do Windows).
  if (row.platform === "windows") out.wine = cgWineSection(row, () => changed(false));
  // A categoria do catver.ini: o genero e as categorias dele.
  const category = el("select", { "aria-label": t("cg_f_category") }, el("option", { value: "" }, t("cg_none")),
    ...((cg.info && cg.info.genres) || []).map((g) => el("optgroup", { label: g.name }, el("option", { value: g.name }, g.name),
      ...g.subs.map((s) => el("option", { value: s }, s)))));
  if (row.category && !category.querySelector('option[value="' + CSS.escape(row.category) + '"]')) {
    category.append(el("option", { value: row.category }, row.category));
  }
  category.value = row.category || "";
  category.addEventListener("change", () => { row.category = category.value; changed(false); });
  out.category = category;
  // O ano e a desenvolvedora: o frontend os mostra ao lado do nome do jogo.
  out.year = text("year", "1993", "cg-year");
  out.year.setAttribute("inputmode", "numeric");
  out.year.setAttribute("maxlength", "4");
  out.developer = text("developer", t("cg_ph_developer"));
  out.developer.setAttribute("maxlength", "80");
  out.players = select("players", [["", t("cg_any")], ...[1, 2, 3, 4, 5, 6, 7, 8].map((n) => [String(n), String(n)])], false);
  out.buttons = select("buttons", [["", t("cg_any")], ...[0, 1, 2, 3, 4, 5, 6, 7, 8].map((n) => [String(n), String(n)])], false);
  out.controls = cgControlsButton(row, changed);
  // O 16:9 crop (crop169=1 no cfg): o jogo ve uma tela 16:9 e o tubo mostra o meio dela em 4:3. A caixa traz a
  // explicacao; vale ao criar o pacote, ao editar um jogo instalado e pela OSD (Video configuration).
  {
    const box = el("input", { type: "checkbox", "aria-label": t("cg_f_crop") });
    box.checked = !!row.crop;
    box.addEventListener("change", () => { row.crop = box.checked; changed(false); });
    out.crop = el("div", { class: "cg-joystick cg-crop" }, box, el("small", { class: "dim" }, t("cg_crop_hint")));
  }
  // O jogo ja aceita o joystick (um pacote a criar): o pacote leva um .key vazio, sem mapa do controle para o
  // teclado, e o menu na tela nao abre pedindo um (vale no lugar do .key que veio com a pasta).
  if (pkg) {
    const box = el("input", { type: "checkbox", "aria-label": t("cg_f_joystick") });
    box.checked = !!row.joystick;
    box.addEventListener("change", () => { row.joystick = box.checked; changed(false); });
    out.joystick = el("div", { class: "cg-joystick" }, box, el("small", { class: "dim" }, t("cg_joystick_hint")));
  }
  out.art = cards ? cgArtCards(row, changed) : cgArt(row, changed);
  return out;
}

// O icone de cada tipo de controle, os mesmos do cartao e do frontend: o direcional em setas
// (8, 4 ou 2 direcoes; o duplo, dois), a mira da pistola, o teclado e os eixos (trackball, dial,
// pedal...). Sem um proprio, os eixos.
const CG_CONTROL_GLYPH = { lightgun: "px-guncon", keyboard: "px-keyboard", mahjong: "px-buttons", analog: "px-joysticks" };
const CG_CONTROL_WAYS = { joy8: 8, joy4: 4, joy2: 2 };

function cgControlGlyph(value) {
  const ways = CG_CONTROL_WAYS[value];
  if (ways) return arrowPad(ways);
  if (value === "twin") return el("span", { class: "cg-twin" }, arrowPad(8), arrowPad(8));
  return icon(CG_CONTROL_GLYPH[value] || "px-axes", "cg-ctlglyph");
}

// Os controles: um botao com os escolhidos (o icone e o nome de cada um); abre os 13 em botoes
// com o icone de cada um.
function cgControlsButton(row, changed) {
  const labels = Object.fromEntries(((cg.info && cg.info.controls) || []).map((c) => [c.value, c.label]));
  const button = el("button", { type: "button", class: "cg-ctl" });
  const show = () => {
    if (!row.controls.length) { button.replaceChildren(t("cg_controls_none")); return; }
    button.replaceChildren(el("span", { class: "cg-ctlicons" }, ...row.controls.map((c) => cgControlGlyph(c))),
      el("span", { class: "cg-ctltext" }, row.controls.join(", ")));
  };
  show();
  button.addEventListener("click", () => {
    const pop = el("dialog", { class: "ask cg-pop" });
    const chips = el("div", { class: "chips cg-ctlchips" }, ...Object.entries(labels).map(([value, label]) => {
      const b = el("button", { type: "button", "aria-pressed": String(row.controls.includes(value)) }, cgControlGlyph(value), label);
      b.addEventListener("click", () => {
        row.controls = row.controls.includes(value) ? row.controls.filter((c) => c !== value) : [...row.controls, value];
        b.setAttribute("aria-pressed", String(row.controls.includes(value)));
        show();
        changed(false);
      });
      return b;
    }));
    const done = el("button", { type: "button", class: "btn" }, icon("px-ok"), "OK");
    done.addEventListener("click", () => pop.close());
    pop.append(el("h3", {}, t("cg_controls_title").replace("%s", row.name || "…")), chips, el("footer", {}, done));
    pop.addEventListener("close", () => pop.remove());
    document.body.append(pop);
    pop.showModal();
  });
  return button;
}

// A arte da linha: a imagem, o video e o texto sobem na hora para a espera
// do servidor (a linha guarda o id), ou vieram com a pasta do jogo (o
// caminho; marcados "da pasta"). O .key e o .ppdb so vem da pasta.
function cgArt(row, changed) {
  const box = el("div", { class: "cg-art" });
  const slot = (key, accept, kind, glyph) => {
    const input = el("input", { type: "file", accept, hidden: "" });
    const current = row[key];
    const label = t("cg_f_" + key);
    const button = el("button", { type: "button", class: "cg-artbtn" + (current ? " on" : "") + (current && current.path ? " found" : ""),
      title: current && current.path ? t("cg_from_folder") + ": " + current.path : label });
    if (current && current.url && (key === "snap" || key === "logo")) button.append(el("img", { src: current.url, alt: "", class: key }));
    else button.append(icon(glyph), el("span", {}, current ? current.name : label));
    button.addEventListener("click", () => input.click());
    input.addEventListener("change", async () => {
      const file = input.files[0];
      input.value = "";
      if (!file) return;
      button.disabled = true;
      button.replaceChildren(el("span", {}, "0%"));
      const out = await cgPostFile("/api/customgames/stage?kind=" + kind + "&name=" + encodeURIComponent(file.name), file,
        (frac) => { button.firstChild.textContent = Math.round(frac * 100) + "%"; }, true);
      button.disabled = false;
      if (out.status !== 200) {
        toast(t("cg_art_too_big").replace("%s", file.name) + (out.data.error ? " " + out.data.error : ""), "bad");
        row[key] = null;
      } else {
        // A previa (Criar pacote) mostra a imagem e o video pelo navegador, e
        // o texto lido aqui mesmo.
        row[key] = { id: out.data.id, name: file.name, url: key === "text" ? "" : URL.createObjectURL(file) };
        if (key === "text") row[key].value = await file.text().catch(() => "");
      }
      changed(false);
      const fresh = cgArt(row, changed);
      box.replaceWith(fresh);
    });
    const parts = [button, input];
    if (current) {
      const drop = el("button", { type: "button", class: "icon-btn small", "aria-label": t("cg_remove") }, icon("g-close"));
      drop.addEventListener("click", () => { row[key] = null; changed(false); box.replaceWith(cgArt(row, changed)); });
      parts.push(drop);
    }
    return el("span", { class: "cg-slot" }, ...parts);
  };
  // O JOGO.key e o JOGO.ppdb que vieram com a pasta: so a marca (e tirar).
  const chip = (key) => {
    const drop = el("button", { type: "button", class: "icon-btn small", "aria-label": t("cg_remove") + ": " + row[key].name }, icon("g-close"));
    drop.addEventListener("click", () => { row[key] = null; changed(false); box.replaceWith(cgArt(row, changed)); });
    return el("span", { class: "cg-slot" }, el("span", { class: "tag on cg-chip", title: t("cg_from_folder") + ": " + row[key].path },
      t("cg_f_" + key)), drop);
  };
  box.append(slot("snap", ".png,.jpg,.jpeg,.webp,.gif", "snap", "g-camera"), slot("logo", ".png,.jpg,.jpeg,.webp", "logo", "g-star"),
    slot("icon", ".png,.jpg,.jpeg,.webp,.ico", "icon", "g-home"),
    slot("video", ".mp4,.mkv,.webm,.avi,.mov,.flv", "video", "g-play"),
    slot("text", ".txt", "text", "g-list"), ...["key", "ppdb"].filter((k) => row[k]).map(chip));
  return box;
}

// cgScanRow: os executaveis da pasta (e o tipo e o nome, quando faltam), e o
// que veio com ela na estrutura do pacote (a arte, o .key, o .ppdb, o cfg).
async function cgScanRow(row, redraw, quiet) {
  if (!row.folder || !row.folder.startsWith("/")) return;
  const res = await api("/api/customgames/scan?one=1&path=" + encodeURIComponent(row.folder));
  if (!res.ok) return;
  const found = await res.json();
  row.exes = found.exes || [];
  row.programs = found.programs || [];
  if (!row.name && found.name) row.name = found.name;
  if (found.platform && row.platform !== "command" && !row.exe && !row.command) row.platform = found.platform;
  if (row.platform === "windows" && !row.exes.includes(row.exe)) row.exe = row.exes[0] || "";
  if (row.platform === "native" && !row.command && found.command) row.command = found.command;
  cgFound(row, found);
  row.errors = {};
  cgDraftSave();
  if (redraw) redraw();
  const got = cgFoundList(row);
  if (got.length && !quiet) toast(t("cg_found").replace("%s", got.join(", ")), "ok");
}

// Importar de uma pasta: uma linha por subpasta (ou a propria pasta).
async function cgImport() {
  const folder = await pickFolder({ title: t("cg_import_title"), start: (cg.info && cg.info.games_dir) || "" });
  if (!folder) return;
  const res = await api("/api/customgames/scan?path=" + encodeURIComponent(folder));
  const data = await res.json().catch(() => ({}));
  if (!res.ok) return toast(data.error || res.statusText, "bad");
  let games = (data.games || []).filter((g) => g.platform);
  if (!games.length) {
    if (!(await ask({ title: t("cg_import_title"), text: t("cg_import_none").replace("%s", folder), yes: t("cg_import_one") }))) return;
    const one = await (await api("/api/customgames/scan?one=1&path=" + encodeURIComponent(folder))).json();
    games = [one];
  }
  // A linha vazia do comeco sai.
  cg.rows = cg.rows.filter((r) => r.name || r.folder || r.command);
  let art = 0;
  for (const g of games) {
    const row = cgNewRow({ name: g.name, platform: g.platform || "windows", folder: g.path, exe: g.exe,
      command: g.command, exes: g.exes || [], programs: g.programs || [] });
    cgFound(row, g);
    if (cgFoundList(row).length) art++;
    cg.rows.push(row);
  }
  cgTableDraw();
  toast(t("cg_import_found").replace("%n", games.length).replace("%s", folder) +
    (art ? " " + t("cg_import_art").replace("%n", art) : ""), "ok");
}

// Colar de uma planilha: as linhas (tabs) viram linhas da tabela; um
// cabecalho com os nomes das colunas escolhe a ordem.
function cgPasteDialog() {
  const dlg = cgDialog();
  const area = el("textarea", { rows: "10", class: "code-in", spellcheck: "false", "aria-label": t("cg_paste_title"),
    placeholder: "Metal Slug X\tWindows\t/media/fliperos/USB/Metal Slug X\tMSX.exe\t240p\tPlatform / Shooter Scrolling\t2\t3\tjoy8" });
  const go = el("button", { type: "submit", class: "btn" }, icon("px-add"), t("cg_paste_go"));
  const cancel = el("button", { type: "button", class: "btn ghost" }, t("cg_cancel"));
  cancel.addEventListener("click", () => dlg.close());
  const form = el("form", { class: "cg-form" }, el("h3", {}, t("cg_paste_title")), el("p", { class: "dim" }, t("cg_paste_text")), area,
    el("footer", {}, cancel, go));
  form.addEventListener("submit", (ev) => {
    ev.preventDefault();
    if (cgPaste(area.value)) dlg.close();
  });
  dlg.replaceChildren(form);
  dlg.showModal();
  area.focus();
}

function cgPaste(text) {
  const lines = text.replace(/\r/g, "").split("\n").filter((l) => l.trim());
  if (!lines.length) return false;
  let order = CG_PASTE_ORDER;
  const cells = (line) => line.split("\t").map((c) => c.trim().replace(/^"(.*)"$/, "$1"));
  // O cabecalho: os nomes das colunas (em portugues ou em ingles).
  const first = cells(lines[0]).map((c) => c.toLowerCase());
  const named = first.map((c) => Object.keys(CG_PASTE_NAMES).find((k) => CG_PASTE_NAMES[k].includes(c)) || null);
  if (named.filter(Boolean).length >= 2) {
    order = named;
    lines.shift();
  }
  // Um pacote e do Windows ou do Linux.
  const platformOf = (s) => {
    const v = (s || "").toLowerCase();
    if (/^w|exe/.test(v)) return "windows";
    if (/^l|nat/.test(v)) return "native";
    return "";
  };
  const controls = Object.keys(Object.fromEntries(((cg.info && cg.info.controls) || []).map((c) => [c.value, 1])));
  const modes = ((cg.info && cg.info.modes) || []).map((m) => m.label);
  cg.rows = cg.rows.filter((r) => r.name || r.folder || r.command);
  let added = 0;
  for (const line of lines) {
    const v = {};
    cells(line).forEach((c, i) => { if (order[i]) v[order[i]] = c; });
    if (!v.name && !v.folder && !v.run) continue;
    let platform = platformOf(v.platform);
    if (!platform) platform = /\.(exe|bat)$/i.test(v.run || "") ? "windows" : v.folder && !(v.run || "").startsWith("./") ? "windows" : "native";
    const row = cgNewRow({ name: v.name || "", platform, folder: v.folder || "",
      category: v.category || "", year: /^(19|20)\d\d$/.test((v.year || "").trim()) ? v.year.trim() : "",
      developer: (v.developer || "").trim().slice(0, 80), players: /^[1-8]$/.test(v.players || "") ? v.players : "",
      buttons: /^[0-8]$/.test(v.buttons || "") ? v.buttons : "",
      controls: (v.controls || "").split(/[,; ]+/).map((c) => c.toLowerCase()).filter((c) => controls.includes(c)) });
    if (platform === "windows") row.exe = v.run || ""; else row.command = v.run || "";
    const m = (v.mode || "").trim();
    if (modes.includes(m)) row.mode = m;
    else if (m) { row.mode = "other"; row.modeOther = m; }
    cg.rows.push(row);
    added++;
  }
  cgTableDraw();
  toast(t("cg_pasted").replace("%n", added), added ? "ok" : "bad");
  // As pastas coladas: os executaveis delas.
  cg.rows.filter((r) => r.folder && !r.exes.length && !r.programs.length).forEach((r) => cgScanRow(r, cgTableDraw, true).catch(() => {}));
  return added > 0;
}

// ── Conferir e criar ──

// O modo do tubo com a tela que o jogo ve: "640x240@60/800x600" (um rotulo da lista vira o modo dele).
function cgRowMode(row) {
  const base = row.mode === "other" ? row.modeOther.trim() : row.mode;
  const screen = cgRowScreen(row);
  if (!screen) return base;
  const known = ((cg.info && cg.info.modes) || []).find((m) => m.label === base);
  return (known ? known.value : base).split("/")[0] + "/" + screen;
}

function cgPayload(row) {
  return { group: row.group, name: row.name.trim(), platform: row.platform, folder: row.platform === "command" ? "" : row.folder.trim(),
    exe: row.platform === "windows" ? row.exe : "", command: row.platform === "windows" ? "" : row.command, mode: cgRowMode(row),
    category: row.category, controls: row.controls.join(","), buttons: row.buttons, players: row.players,
    year: row.year.trim(), developer: row.developer.trim(),
    snap: cgArtRef(row.snap), video: cgArtRef(row.video), text: cgArtRef(row.text), logo: cgArtRef(row.logo), icon: cgArtRef(row.icon), wine: row.platform === "windows" ? row.wine : "",
    key: row.platform !== "command" && row.key ? row.key.path : "", ppdb: row.platform === "windows" && row.ppdb ? row.ppdb.path : "",
    joystick: row.platform !== "command" && row.joystick ? "1" : "", crop: row.crop ? "1" : "",
    runner: row.platform === "windows" ? row.runner || "portproton" : "", wine_opts: row.platform === "windows" ? cgWineText(row.wineOpts) : "" };
}

// O id da arte subida, ou o caminho da que veio com a pasta.
const cgArtRef = (art) => (art ? art.id || art.path || "" : "");

// cgCheckMany: os erros de cada linha pelo Setup (nada e gravado), os zips que
// ja existem e se cabe no disco. Devolve null se algo esta errado, ou
// {exists: [linhas]} (os zips que a criacao troca).
async function cgCheckMany(quiet) {
  const status = cg.el.manyStatus;
  if (!cg.rows.length) { status.textContent = t("cg_rows_none"); return null; }
  const res = await api("/api/customgames/check-packages", { method: "POST", body: JSON.stringify({ rows: cg.rows.map(cgPayload) }) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { status.textContent = data.error || res.statusText; return null; }
  cg.rows.forEach((r) => { r.errors = {}; r.state = ""; r.error = ""; });
  for (const e of data.errors || []) {
    const row = cg.rows[e.row];
    if (!row) continue;
    row.errors[e.field] = e.error;
    // Um erro num campo dos detalhes abre os detalhes da linha.
    if (CG_DETAILS.some((c) => cgFieldError(row, c))) row.open = true;
  }
  const lowSpace = data.bytes && data.bytes + (64 << 20) > data.free;
  const space = data.bytes ? t(lowSpace ? "cg_space_low" : "cg_space").replace("%s", bytes(data.bytes)).replace("%s", bytes(data.free)) : "";
  const ok = !(data.errors || []).length && !lowSpace;
  status.replaceChildren(el("span", { class: ok ? "ok" : "error" }, ok ? (quiet ? "" : t("cg_check_ok")) : (data.errors || []).length ? t("cg_errors") : ""),
    space ? el("span", { class: "dim" }, " " + space) : "");
  cgTableDraw();
  return ok ? { exists: data.exists || [] } : null;
}

// Criar: confere, pergunta o que ja existe e roda a tarefa; cada linha fica com
// o resultado dela (as que sairam deixam a tabela) e a pergunta de instalar.
async function cgCreateMany() {
  if (cg.manyBusy) return;
  cg.manyBusy = true;
  cgManyButtons();
  try {
    const checked = await cgCheckMany(true);
    if (!checked) return;
    let replace = false;
    if (checked.exists.length) {
      const names = checked.exists.map((e) => e.zip.replace(/\.fliperos-customgame\.zip$/, "")).slice(0, 6).join(", ") + (checked.exists.length > 6 ? "…" : "");
      if (!(await ask({ title: t("cg_create_many").replace("%n", cg.rows.length), text: t("cg_many_exist").replace("%n", checked.exists.length).replace("%s", names),
        yes: t("cg_create_replace"), danger: true }))) return;
      replace = true;
    }
    const rows = cg.rows.slice();
    const res = await api("/api/customgames/create-packages", { method: "POST", body: JSON.stringify({ rows: rows.map(cgPayload), replace }) });
    const data = await res.json().catch(() => ({}));
    const status = cg.el.manyStatus;
    if (!res.ok) { status.replaceChildren(el("span", { class: "error" }, res.status === 409 ? t("cg_busy") : data.error || res.statusText)); return; }
    rows.forEach((r) => { r.state = "working"; });
    cgTableDraw();
    taskNext = 0;
    const bar = meter(0);
    const step = el("span", {}, t("cg_creating_many").replace("%n", rows.length));
    status.replaceChildren(step, bar);
    const task = await waitTask(data.id, (tk) => {
      bar.firstChild.style.width = (tk.pct || 0) + "%";
      if (tk.step) step.textContent = tk.step;
    });
    if (!task) { rows.forEach((r) => { r.state = ""; }); cgTableDraw(); return; }
    for (const r of task.rows || []) {
      if (!rows[r.row]) continue;
      rows[r.row].state = r.ok ? "ok" : "fail";
      rows[r.row].error = r.ok ? "" : r.error;
    }
    rows.forEach((r) => { if (r.state === "working") r.state = ""; });
    const made = rows.filter((r) => r.state === "ok"), bad = rows.length - made.length;
    status.replaceChildren(el("span", { class: bad ? "error" : "ok" }, (made.length ? t("cg_created_n").replace("%n", made.length) + " " : "") +
      (bad ? t("cg_failed_n").replace("%n", bad) : "")));
    toast(t("cg_created_n").replace("%n", made.length), bad ? "bad" : "ok");
    // Os pacotes grandes demais para um arquivo do Telegram: as partes de cada um, para baixar.
    for (const r of made) await cgShowParts(status, cgZipOf(r.name.trim()));
    cgTableDraw();
    // As que sairam deixam a tabela depois de um instante com o ✓; as outras ficam com o erro.
    if (made.length) {
      await sleep(1200);
      cg.rows = cg.rows.filter((r) => r.state !== "ok");
      cgTableDraw();
      await cgLoad();
      await cgOfferInstall(made.map((r) => ({ name: r.name.trim(), platform: r.platform, file: cgZipOf(r.name.trim()) })));
    }
  } finally {
    cg.manyBusy = false;
    cgManyButtons();
  }
}

// Depois de criar: instalar agora? O dialogo lista os pacotes feitos e deixa
// escolher o grupo (o ultimo usado ja marcado); "Agora nao" deixa os pacotes
// na lista de Jogos para instalar depois. Os que ja estao no grupo escolhido
// perguntam se trocam, como ao instalar um pacote.
async function cgOfferInstall(made) {
  if (!made.length) return;
  const wanted = await new Promise((resolve) => {
    const dlg = cgDialog();
    const group = cgGroupSelect(cg.installGroup, (value) => { cg.installGroup = value; });
    const yes = el("button", { type: "submit", class: "btn" }, icon("px-install"), t("cg_offer_yes"));
    const no = el("button", { type: "button", class: "btn ghost" }, t("cg_offer_no"));
    let answer = null;
    no.addEventListener("click", () => dlg.close());
    const form = el("form", { class: "cg-form", method: "dialog" },
      el("h3", {}, t(made.length === 1 ? "cg_offer_title_1" : "cg_offer_title").replace("%n", made.length)),
      el("ul", { class: "cg-offer-list" }, ...made.slice(0, 8).map((m) => el("li", {}, m.name)),
        made.length > 8 ? el("li", { class: "dim" }, "+" + (made.length - 8)) : ""),
      el("p", { class: "dim" }, t("cg_offer_text")),
      el("label", { class: "cg-field" }, el("span", {}, t("cg_install_into")), group),
      el("footer", {}, no, yes));
    form.addEventListener("submit", (ev) => { ev.preventDefault(); answer = group.value; dlg.close(); });
    dlg.addEventListener("close", () => resolve(answer), { once: true });
    dlg.replaceChildren(form);
    dlg.showModal();
  });
  if (!wanted || wanted === "+new") return;
  await cgLoad();
  pkGo("pc", "mine");
  for (const m of made) {
    const p = (cg.packages || []).find((x) => x.file === m.file);
    if (!p || p.state === "bad") continue;
    await cgInstallPackage(p, wanted, { quiet: true, deleteZip: false });
  }
  cgLoad().catch(() => {});
}
