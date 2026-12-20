// FliperOS Admin: the page of adminweb.py. Everything goes over one WebSocket
// (/ws): requests {"id", "op", ...} and the live push {"t": "live"}. No
// library, nothing from outside (the CSP allows only this site).
'use strict';

// ── DOM helpers (text always as text: nothing from the server becomes HTML) ──
function el(tag, attrs, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === 'class') n.className = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? '' : v);
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid === null || kid === undefined || kid === false) continue;
    n.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return n;
}
const SVG = 'http://www.w3.org/2000/svg';
function svg(tag, attrs, ...kids) {
  const n = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v !== null && v !== undefined) n.setAttribute(k, v);
  for (const kid of kids.flat(Infinity)) if (kid !== null && kid !== undefined && kid !== false && kid !== '') n.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  return n;
}
const $ = (id) => document.getElementById(id);

// ── Formats (pt-BR, the admin's clock) ──
const NUM = new Intl.NumberFormat('pt-BR');
const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' });
const DAYF = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit' });
const n = (v) => NUM.format(v || 0);
const when = (t) => (t ? DATE.format(new Date(t * 1000)) : '–');
function ago(t) {
  if (!t) return '–';
  const s = Math.max(0, Date.now() / 1000 - t);
  if (s < 60) return 'agora';
  if (s < 3600) return Math.floor(s / 60) + ' min';
  if (s < 86400) return Math.floor(s / 3600) + ' h ' + Math.floor((s % 3600) / 60) + ' min';
  return Math.floor(s / 86400) + ' d';
}
function dur(s) {
  if (s === null || s === undefined) return '–';
  if (s < 60) return Math.round(s) + ' s';
  if (s < 3600) return Math.floor(s / 60) + ' min';
  return Math.floor(s / 3600) + ' h ' + Math.floor((s % 3600) / 60) + ' min';
}
const gb = (b) => (b / 1e9).toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + ' GB';
const TZ = -new Date().getTimezoneOffset() * 60;

const STATES = {
  idle: ['no menu', 'gray'], looking: ['procurando', 'cyan'], playing: ['jogando', 'green'],
  party: ['na party', 'purple'], download: ['copiando', 'orange'],
};
const STANDING = { good: ['bom', 'green'], new: ['novo', 'cyan'], warned: ['avisado', 'orange'] };
const REASONS = { cheat: 'trapaça', quit: 'saiu no meio', name: 'apelido' };
// Why a duel did not count (results.py): the admin's FairPlay of a player.
const WHY = {
  builds: 'emulador diferente', desync: 'perdeu a sincronia', proof: 'sem as somas do lockstep',
  disagree: 'lutas diferentes', claims: 'um culpou o outro', silent: 'nunca mandou o resultado',
};
const DUEL_STATUS = {
  counted: ['contou', 'green'], nothing: ['nada a contar', 'gray'], cap: ['limite do dia', 'orange'],
  builds: ['emulador diferente', 'orange'], desync: ['perdeu a sincronia', 'orange'], proof: ['sem as somas', 'orange'],
};
const OPS = {
  ban: 'baniu', unban: 'desbaniu', kick: 'expulsou', nick: 'forçou apelido', nick_free: 'liberou apelido',
  close_reports: 'fechou denúncias', close_party: 'fechou party', word_add: 'bloqueou palavra', word_del: 'liberou palavra',
  pkg_approve: 'liberou pacote', pkg_revoke: 'retirou pacote',
};
const pill = (text, color) => el('span', { class: 'pill ' + color }, text);
const statePill = (s) => pill(...(STATES[s] || [s, 'gray']));
const standingPill = (s) => pill(...(STANDING[s] || [s, 'gray']));
// The country Cloudflare saw the cabinet connect from, as a flag (its name on hover).
function flag(cc) {
  if (!cc || !/^[A-Z]{2}$/.test(cc)) return null;
  let name = cc;
  try { name = new Intl.DisplayNames(['pt-BR'], { type: 'region' }).of(cc) || cc; } catch { /* the code then */ }
  return el('span', { class: 'flag', title: name, 'aria-label': name }, String.fromCodePoint(...[...cc].map((c) => 0x1F1A5 + c.charCodeAt(0))));
}
function nick(p, link = true) {
  const node = el('span', { class: 'nick' }, p.nick, el('span', { class: 't' }, p.tag ? '#' + p.tag : ''), flag(p.country));
  if (!link || p.id === null || p.id === undefined) return node;
  return el('a', { href: '#jogadores/' + p.id, class: 'plain' }, node);
}
const conn = (c) => (c === 'cable' ? 'cabo' : c === 'wifi' ? 'Wi-Fi' : '–');

// ── The connection ──
const state = { ws: null, seq: 0, pending: new Map(), live: null, overview: null, games: null, page: null };

function connect() {
  const ws = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws');
  state.ws = ws;
  setConn('', 'conectando…');
  ws.onopen = () => { setConn('ok', 'conectado'); route(); };
  ws.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    if (msg.t === 'live') { state.live = msg.data; onLive(); return; }
    const p = state.pending.get(msg.id);
    if (p) { state.pending.delete(msg.id); msg.ok ? p.resolve(msg.data) : p.reject(new Error(msg.error)); }
  };
  ws.onclose = () => {
    setConn('bad', 'sem conexão: tentando de novo');
    for (const p of state.pending.values()) p.reject(new Error('offline'));
    state.pending.clear();
    setTimeout(connect, 3000);
  };
}
function setConn(cls, text) { $('conn').className = 'conn ' + cls; $('conn-text').textContent = text; }
function ask(op, args = {}) {
  return new Promise((resolve, reject) => {
    if (!state.ws || state.ws.readyState !== 1) { reject(new Error('offline')); return; }
    const id = ++state.seq;
    state.pending.set(id, { resolve, reject });
    state.ws.send(JSON.stringify({ ...args, id, op, tz: TZ }));
  });
}
const ERRORS = {
  who: 'Jogador não encontrado.', nick: 'O filtro de apelidos não aceita esse apelido.', bad: 'Valor inválido.',
  gone: 'Essa party já fechou.', offline: 'Sem conexão com o servidor.', server: 'Erro no servidor (veja o log).',
  pkg_off: 'Falta configurar o VERIFY_KEY no servidor.', pkg_gone: 'Pacote não encontrado no Worker.',
  pkg_request: 'Esse pacote não guardou o pedido do grupo: mande o zip de novo ao grupo.', pkg_bad: 'Valor inválido.',
  pkg_upstream: 'O Worker ou o GitHub não respondeu. Tente de novo.',
  emu_off: 'Falta configurar o FLIPEROS_GH_TOKEN no servidor.', emu_github: 'O GitHub não respondeu. Tente de novo.',
  emu_missing: 'O workflow Emuladores ainda não está no GitHub.', emu_bad: 'Valor inválido.', emu_busy: 'Já está na fila ou compilando.', emu_gone: 'Não está mais na fila.',
};
function toast(text, error = false) {
  const t = $('toast');
  t.textContent = text;
  t.className = 'toast show' + (error ? ' error' : '');
  clearTimeout(t.timer);
  t.timer = setTimeout(() => { t.className = 'toast' + (error ? ' error' : ''); }, 3200);
}
async function act(op, args, done) {
  try {
    const data = await ask(op, args);
    if (done) toast(done);
    return data;
  } catch (e) {
    toast(ERRORS[e.message] || 'Erro: ' + e.message, true);
    return null;
  }
}

// ── Dialogs ──
function dialog(build) {
  const d = $('dialog');
  const form = $('dialog-form');
  form.replaceChildren(...build());
  return new Promise((resolve) => {
    d.onclose = () => resolve(d.returnValue === 'ok' ? new FormData(form) : null);
    d.returnValue = '';
    d.showModal();
  });
}
function buttons(okText, danger) {
  return el('div', { class: 'buttons' },
    el('button', { class: 'btn', value: 'cancel', type: 'submit', formnovalidate: true }, 'Cancelar'),
    el('button', { class: 'btn ' + (danger ? 'danger' : 'primary'), value: 'ok', type: 'submit' }, okText));
}
const confirmBox = (title, text, okText, danger = true) =>
  dialog(() => [el('h3', {}, title), el('p', {}, text), buttons(okText, danger)]);

async function banDialog(p) {
  const data = await dialog(() => [
    el('h3', {}, 'Banir ', nick(p, false)),
    el('p', {}, 'O gabinete sai na hora e fica fora do Matchmaker enquanto o ban durar.'),
    el('label', { class: 'field' }, 'Por quanto tempo',
      el('select', { name: 'days' },
        el('option', { value: '1' }, '1 dia'), el('option', { value: '7', selected: true }, '7 dias'),
        el('option', { value: '30' }, '30 dias'), el('option', { value: '0' }, 'Para sempre'))),
    el('label', { class: 'field' }, 'Motivo (aparece no registro)',
      el('input', { type: 'text', name: 'reason', value: 'fairplay', maxlength: '80' })),
    buttons('Banir', true),
  ]);
  if (!data) return false;
  const days = Number(data.get('days'));
  return act('ban', { who: String(p.id), days: days || null, reason: data.get('reason') || 'fairplay' }, 'Banido.');
}
async function kickDialog(p) {
  const data = await dialog(() => [
    el('h3', {}, 'Expulsar ', nick(p, false)),
    el('p', {}, 'Fecha a conexão agora e não deixa voltar por alguns minutos (um ban curto).'),
    el('label', { class: 'field' }, 'Minutos fora', el('input', { type: 'number', name: 'minutes', value: '10', min: '1', max: '1440' })),
    buttons('Expulsar', true),
  ]);
  if (!data) return false;
  return act('kick', { who: String(p.id), minutes: Number(data.get('minutes')) || 10 }, 'Expulso.');
}
async function nickDialog(p) {
  const data = await dialog(() => [
    el('h3', {}, 'Apelido de ', nick(p, false)),
    el('p', {}, 'O gabinete passa a jogar com este apelido, diga o que disser. Ele reconecta na hora.'),
    el('label', { class: 'field' }, 'Apelido (A-Z, 0-9, espaço e -, até 12)',
      el('input', { type: 'text', name: 'nick', value: p.nick, maxlength: '12', required: true })),
    buttons('Forçar apelido', false),
  ]);
  if (!data) return false;
  return act('nick', { who: String(p.id), nick: data.get('nick') }, 'Apelido trocado.');
}

// ── Charts (SVG, no library) ──
function niceMax(v) {
  if (v <= 4) return 4;
  const p = Math.pow(10, Math.floor(Math.log10(v)));
  return [1, 2, 2.5, 5, 10].map((m) => m * p).find((m) => m >= v);
}
// series: [{key, color, label}]; rows: [{label, title, [key]: n}]; kind: 'line' | 'bar'
function chart(rows, series, { height = 180, kind = 'bar', every = 5, width = 640 } = {}) {
  const W = width, H = height, L = 34, R = 8, T = 10, B = 22;
  const max = niceMax(Math.max(1, ...rows.flatMap((r) => series.map((s) => r[s.key] || 0))));
  const iw = W - L - R, ih = H - T - B, step = iw / Math.max(1, rows.length);
  const y = (v) => T + ih - (v / max) * ih;
  const out = svg('svg', { class: 'chart', viewBox: `0 0 ${W} ${H}`, role: 'img' });
  for (let i = 0; i <= 4; i++) {
    const v = (max / 4) * i;
    out.append(svg('line', { class: i ? 'grid-line' : 'axis', x1: L, x2: W - R, y1: y(v), y2: y(v) }));
    out.append(svg('text', { x: L - 6, y: y(v) + 3, 'text-anchor': 'end' }, Number.isInteger(v) ? v : v.toFixed(1)));
  }
  rows.forEach((r, i) => {
    if (r.label && (rows.length - 1 - i) % every === 0) {
      out.append(svg('text', { x: L + step * i + step / 2, y: H - 6, 'text-anchor': 'middle' }, r.label));
    }
  });
  if (kind === 'bar') {
    const bw = Math.max(1, (step - 3) / series.length);
    rows.forEach((r, i) => series.forEach((s, j) => {
      const v = r[s.key] || 0;
      if (!v) return;
      out.append(svg('rect', { x: L + step * i + 1.5 + bw * j, y: y(v), width: Math.max(1, bw - 1), height: T + ih - y(v),
        rx: Math.min(2, bw / 3), fill: s.color }));
    }));
  } else {
    series.forEach((s) => {
      let d = '', area = '', started = false, last = null;
      rows.forEach((r, i) => {
        const v = r[s.key];
        const x = L + step * i + step / 2;
        if (v === null || v === undefined) { if (started) { area += `L${last},${T + ih}Z`; } started = false; return; }
        d += (started ? 'L' : 'M') + x.toFixed(1) + ',' + y(v).toFixed(1);
        area += (started ? 'L' : `M${x.toFixed(1)},${T + ih}L`) + x.toFixed(1) + ',' + y(v).toFixed(1);
        started = true; last = x.toFixed(1);
      });
      if (started) area += `L${last},${T + ih}Z`;
      if (s.area) out.append(svg('path', { class: 'area', d: area, fill: s.color }));
      out.append(svg('path', { d, fill: 'none', stroke: s.color, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }));
    });
  }
  rows.forEach((r, i) => {
    const tip = r.title + '\n' + series.map((s) => `${s.label}: ${r[s.key] === null || r[s.key] === undefined ? '–' : n(r[s.key])}`).join('\n');
    out.append(svg('rect', { class: 'hit', x: L + step * i, y: T, width: step, height: ih }, svg('title', {}, tip)));
  });
  return out;
}
const legend = (series) => el('div', { class: 'legend' }, series.map((s) => el('span', {}, el('i', { class: 'sw-' + s.key }), s.label)));
function swatches(series) {
  // the legend's colour squares (CSSOM: the CSP allows no inline style attribute)
  requestAnimationFrame(() => series.forEach((s) => document.querySelectorAll('.sw-' + s.key).forEach((i) => { i.style.background = s.color; })));
}
function bars(rows, { key, label, value, color = 'var(--purple)', fmt = n }) {
  const max = Math.max(1, ...rows.map(key));
  const out = el('div', { class: 'bars' });
  for (const r of rows) {
    const fill = el('div', { class: 'fill' });
    fill.style.width = (100 * key(r)) / max + '%';
    fill.style.background = color;
    out.append(el('div', { class: 'bar-row', title: value ? value(r) : label(r) }, el('span', { class: 'name' }, label(r)),
      el('div', { class: 'track' }, fill), el('span', { class: 'num' }, fmt(key(r)))));
  }
  return out;
}
const C = { purple: '#bd93f9', pink: '#ff79c6', cyan: '#8be9fd', green: '#50fa7b', orange: '#ffb86c', yellow: '#f1fa8c' };

// ── Pages ──
const main = () => $('main');
function page(kicker, title, ...body) {
  main().replaceChildren(el('p', { class: 'kicker' }, kicker), el('h1', {}, title), ...body.flat(Infinity).filter((b) => b !== null && b !== undefined && b !== false));
}
const kpi = (label, value, note, cls = '') =>
  el('div', { class: 'kpi ' + cls }, el('div', { class: 'label' }, label), el('div', { class: 'value' }, value), note ? el('div', { class: 'note' }, note) : null);
function table(head, rows, empty = 'Nada aqui.') {
  if (!rows.length) return el('div', { class: 'empty' }, empty);
  return el('div', { class: 'table-wrap' }, el('table', {},
    el('thead', {}, el('tr', {}, head.map((h) => el('th', { class: h.startsWith('#') ? 'num' : '' }, h.replace(/^#/, ''))))),
    el('tbody', {}, rows)));
}

// Visão geral
async function showVisao() {
  page('overview', 'Visão geral', el('div', { class: 'empty' }, 'Carregando…'));
  try {
    [state.overview, state.games, state.installs] = await Promise.all([ask('overview'), ask('games', { days: 30 }), ask('installs')]);
  } catch (e) { main().replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return; }
  drawVisao();
}
function drawVisao() {
  const o = state.overview, live = state.live;
  if (!o) return;
  const online = live ? live.players.length : 0;
  const playing = live ? live.players.filter((p) => p.state === 'playing').length : 0;
  const turn = live ? live.turn : null;
  const kpis = el('div', { class: 'kpis', id: 'kpis' },
    kpi('Online agora', n(online), `${n(playing)} jogando · pico hoje ${n(Math.max(o.peak_today, online))}`, 'live'),
    state.installs ? kpi('Gabinetes com FliperOS', n(state.installs.month),
      `ativos em 30 dias (relatório de uso) · ${n(state.installs.day)} hoje · ${n(state.installs.new_month)} novos`) : null,
    kpi('Gabinetes no Matchmaker', n(o.cabinets.total), `${n(o.cabinets.week)} ativos em 7 dias · ${n(o.cabinets.month)} em 30`),
    kpi('Novos no Matchmaker', n(o.cabinets.new_month), `em 30 dias · ${n(o.cabinets.day)} conectaram nas últimas 24 h`),
    kpi('Partidas contadas', n(o.matches.today), `hoje · ${n(o.matches.week)} em 7 dias · ${n(o.matches.total)} no total`),
    kpi('Parties hoje', n(o.parties.today), `${n(o.parties.played_today)} chegaram a jogar · ${n(o.parties.week)} em 7 dias`),
    kpi('Denúncias abertas', n(o.reports_open), 'jogadores com denúncia sem leitura', o.reports_open ? 'warn' : ''),
    kpi('Banidos agora', n(o.bans), 'bans e expulsões em vigor', o.bans ? 'bad' : ''),
    kpi('Integridade', o.integrity ? (o.integrity.ok ? 'ok' : 'PROBLEMA') : '–',
      o.integrity ? (o.integrity.ok ? `ledger e recordes conferidos ${ago(o.integrity.at)}`
        : `ledger ${o.integrity.ledger.ok ? 'ok' : 'QUEBRADO'} · ${n(o.integrity.gaps.length)} partidas sem entrada · ${n(o.integrity.drift.length)} recordes fora (Moderação)`)
        : 'a conferência diária ainda não rodou', o.integrity && !o.integrity.ok ? 'bad' : ''),
    turn ? kpi('Relay do mês', gb(turn.bytes), turn.enabled ? `de ${gb(turn.cap)} (${turn.month})` : 'relay desligado') : null);
  const days = o.days.map((d) => ({ ...d, label: DAYF.format(new Date(d.day + 'T12:00:00Z')), title: new Date(d.day + 'T12:00:00Z').toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit' }) }));
  const hours = o.hours.map((h) => {
    const d = new Date(h.at * 1000);
    return { ...h, label: d.getHours() === 0 ? DAYF.format(d) : '', title: d.toLocaleString('pt-BR', { weekday: 'short', day: '2-digit', hour: '2-digit', minute: '2-digit' }) };
  });
  const sOnline = [{ key: 'max', color: C.green, label: 'pico na hora', area: true }, { key: 'avg', color: C.cyan, label: 'média na hora' }];
  const sPlayers = [{ key: 'players', color: C.purple, label: 'jogadores que conectaram' }, { key: 'new', color: C.pink, label: 'gabinetes novos' }];
  const sPlay = [{ key: 'parties', color: C.cyan, label: 'parties abertas' }, { key: 'matches', color: C.orange, label: 'partidas contadas' }];
  const games = state.games ? state.games.games.slice(0, 12) : [];
  page('overview', 'Visão geral', kpis,
    el('div', { class: 'grid' },
      el('section', { class: 'card wide' }, el('h2', {}, 'Online no Matchmaker', el('span', { class: 'sub' }, 'últimos 7 dias, por hora')),
        legend(sOnline), chart(hours, sOnline, { kind: 'line', height: 190, every: 1 })),
      el('section', { class: 'card' }, el('h2', {}, 'Jogadores por dia', el('span', { class: 'sub' }, '30 dias')),
        legend(sPlayers), chart(days, sPlayers, { every: 7, width: 440, height: 200 })),
      el('section', { class: 'card' }, el('h2', {}, 'Parties e partidas por dia', el('span', { class: 'sub' }, '30 dias')),
        legend(sPlay), chart(days, sPlay, { every: 7, width: 440, height: 200 })),
      el('section', { class: 'card wide' }, el('h2', {}, 'Jogos mais jogados online', el('span', { class: 'sub' }, 'parties que jogaram + partidas contadas, 30 dias')),
        games.length ? bars(games, { key: (g) => g.played + g.matches, label: (g) => g.game,
          value: (g) => `${g.parties} parties, ${g.played} jogaram, ${g.matches} partidas contadas, ${g.cabinets} gabinetes` })
          : el('div', { class: 'empty' }, 'Nenhum jogo online nos últimos 30 dias.'))));
  swatches([...sOnline, ...sPlayers, ...sPlay]);
}

// Matchmaker ao vivo
function showAoVivo() {
  page('live', 'Matchmaker ao vivo', el('div', { id: 'live-body' }, el('div', { class: 'empty' }, 'Esperando os dados ao vivo…')));
  drawAoVivo();
}
function drawAoVivo() {
  const box = $('live-body');
  const live = state.live;
  if (!box || !live) return;
  const people = live.players.map((p) => el('tr', {},
    el('td', {}, nick(p)), el('td', {}, statePill(p.state), p.knocking ? ' ' : null, p.knocking ? pill('batendo', 'pink') : null),
    el('td', { class: 'mono' }, p.game || '–'), el('td', { class: 'mono' }, p.emu || '–'),
    el('td', {}, conn(p.conn)), el('td', { class: 'num' }, p.rtt === null || p.rtt === undefined ? '–' : p.rtt + ' ms'),
    el('td', {}, p.show === false ? pill('escondido', 'gray') : '–'),
    el('td', {}, ago(p.since)),
    el('td', { class: 'actions' },
      el('button', { class: 'btn warn', type: 'button', onclick: () => kickDialog(p) }, 'Expulsar'),
      el('button', { class: 'btn danger', type: 'button', onclick: () => banDialog(p) }, 'Banir'))));
  const parties = live.parties.map((pt) => el('tr', {},
    el('td', { class: 'mono' }, pt.game), el('td', {}, nick(pt.host)),
    el('td', {}, pt.members.filter((m) => m.id !== pt.host.id).map((m, i) => [i ? ', ' : '', nick(m)])),
    el('td', { class: 'num' }, `${pt.members.length}/${pt.max}`),
    el('td', {}, pt.ft === null ? pill('party', 'purple') : pill(pt.ft === 0 ? 'duelo livre' : 'duelo FT' + pt.ft, 'pink')),
    el('td', {}, pt.open ? (pt.approve ? pill('aprova entrada', 'cyan') : pill('aberta', 'green')) : pill('em jogo', 'orange'),
      pt.knocks ? ' ' : null, pt.knocks ? pill(pt.knocks + ' batendo', 'pink') : null),
    el('td', {}, ago(pt.opened)),
    el('td', { class: 'actions' }, el('button', { class: 'btn danger', type: 'button', onclick: async () => {
      if (await confirmBox('Fechar a party?', `Todos os gabinetes da party de ${pt.game} saem dela agora.`, 'Fechar party')) {
        act('close_party', { party: pt.id }, 'Party fechada.');
      }
    } }, 'Fechar'))));
  const duels = live.duels.map((d) => el('tr', {},
    el('td', { class: 'mono' }, d.game), el('td', {}, nick(d.p1), ' × ', nick(d.p2)),
    el('td', {}, d.ft === 0 ? 'livre' : 'FT' + d.ft), el('td', {}, dur(d.seconds)),
    el('td', {}, d.done ? [pill(...(DUEL_STATUS[d.status] || [d.status || 'fechado', 'gray'])),
      d.why && d.why !== d.status ? [' ', pill(WHY[d.why] || d.why, 'orange')] : null]
      : pill(`${d.reports}/2 relatórios`, 'gray'))));
  const t = live.turn;
  const pct = t.cap ? Math.min(100, (100 * t.bytes) / t.cap) : 0;
  const meter = el('div', { class: 'meter' + (pct > 80 ? ' hot' : '') }, el('div'));
  meter.firstChild.style.width = pct + '%';
  box.replaceChildren(
    el('div', { class: 'kpis' },
      kpi('Online', n(live.players.length), 'gabinetes conectados agora', 'live'),
      kpi('Jogando', n(live.players.filter((p) => p.state === 'playing').length), 'num jogo agora'),
      kpi('Parties', n(live.parties.length), `${n(live.duels.length)} duelos em andamento`),
      kpi('Punhos no ar', n(live.fists), 'convites de duelo esperando resposta')),
    el('section', { class: 'card' }, el('h2', {}, 'Gabinetes online', el('span', { class: 'sub' }, 'atualiza a cada 2 s')),
      table(['Jogador', 'Estado', 'Jogo', 'Emulador', 'Conexão', '#Ping', 'Mostra o jogo', 'Online há', ''], people, 'Ninguém online agora.')),
    el('section', { class: 'card' }, el('h2', {}, 'Parties abertas'),
      table(['Jogo', 'Host', 'Convidados', '#Lugares', 'Tipo', 'Situação', 'Aberta há', ''], parties, 'Nenhuma party aberta.')),
    el('section', { class: 'card' }, el('h2', {}, 'Duelos em andamento'),
      table(['Jogo', 'Jogadores', 'Série', 'Tempo', 'Resultado'], duels, 'Nenhum duelo agora.')),
    el('section', { class: 'card' }, el('h2', {}, 'Relay da Cloudflare', el('span', { class: 'sub' }, t.month)),
      t.enabled ? [meter, el('div', { class: 'note mono' }, `${gb(t.bytes)} de ${gb(t.cap)} (${pct.toFixed(1)}%)`)]
        : el('div', { class: 'empty' }, 'Relay desligado neste servidor (sem a chave TURN).')));
}

// Jogadores
async function showJogadores(id) {
  if (id) return showPlayer(id);
  const input = el('input', { type: 'text', class: 'search', placeholder: 'Buscar por apelido, NICK#tag ou id', value: state.search || '' });
  const list = el('div', {}, el('div', { class: 'empty' }, 'Carregando…'));
  page('players', 'Jogadores', el('div', { class: 'toolbar' }, input), el('section', { class: 'card' }, list));
  let timer;
  const load = async () => {
    state.search = input.value.trim();
    const text = state.search.includes('#') ? state.search.split('#')[0] : state.search;
    let rows;
    try { rows = await ask('players', { text }); } catch (e) { list.replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return; }
    const online = new Set((state.live ? state.live.players : []).map((p) => p.id));
    list.replaceChildren(table(['#Id', 'Jogador', 'Situação', '#Denunciado por', 'Desde', 'Última conexão', ''],
      rows.map((p) => el('tr', { class: 'click', onclick: () => { location.hash = 'jogadores/' + p.id; } },
        el('td', { class: 'num mono' }, p.id), el('td', {}, nick(p, false), p.nick_lock ? ' ' : null, p.nick_lock ? pill('apelido travado', 'gray') : null),
        el('td', {}, online.has(p.id) ? [pill('online', 'green'), ' '] : null, standingPill(p.standing),
          p.ban ? [' ', pill(p.ban.until ? 'banido até ' + when(p.ban.until) : 'banido', 'red')] : null),
        el('td', { class: 'num' }, p.reports ? p.reports + ' jogador' + (p.reports > 1 ? 'es' : '') : '–'),
        el('td', {}, when(p.created)), el('td', {}, ago(p.last_seen)), el('td', { class: 'actions' }, '›'))),
      'Nenhum jogador encontrado.'));
  };
  input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(load, 250); });
  input.focus();
  load();
}
async function showPlayer(id) {
  page('player', 'Ficha do jogador', el('div', { class: 'empty' }, 'Carregando…'));
  let p;
  try { p = await ask('player', { who: String(id) }); } catch (e) { main().replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return; }
  const reload = () => showPlayer(id);
  const record = Object.entries(p.record).map(([g, r]) => ({ g, w: r.w || 0, l: r.l || 0 })).sort((a, b) => b.w + b.l - (a.w + a.l));
  const w = record.reduce((s, r) => s + r.w, 0), l = record.reduce((s, r) => s + r.l, 0);
  const actions = el('div', { class: 'actions-row' },
    p.online ? el('button', { class: 'btn warn', type: 'button', onclick: async () => { if (await kickDialog(p)) reload(); } }, 'Expulsar') : null,
    p.ban ? el('button', { class: 'btn', type: 'button', onclick: async () => {
      if (await confirmBox('Desbanir?', `${p.nick}#${p.tag} volta a poder entrar no Matchmaker.`, 'Desbanir', false)) { await act('unban', { who: String(p.id) }, 'Desbanido.'); reload(); }
    } }, 'Desbanir') : el('button', { class: 'btn danger', type: 'button', onclick: async () => { if (await banDialog(p)) reload(); } }, 'Banir'),
    el('a', { class: 'btn', href: '#partidas/' + p.id }, 'Partidas e ping'),
    el('button', { class: 'btn', type: 'button', onclick: async () => { if (await nickDialog(p)) reload(); } }, 'Forçar apelido'),
    p.nick_lock ? el('button', { class: 'btn', type: 'button', onclick: async () => { await act('nick_free', { who: String(p.id) }, 'Apelido liberado.'); reload(); } }, 'Liberar apelido') : null,
    p.reports.some((r) => r.closed === null) ? el('button', { class: 'btn', type: 'button', onclick: async () => { await act('close_reports', { who: String(p.id) }, 'Denúncias fechadas.'); reload(); } }, 'Fechar denúncias') : null);
  page('player', 'Ficha do jogador',
    el('div', { class: 'profile-head' },
      el('div', {},
        el('div', { class: 'big' }, p.nick, el('span', { class: 't' }, '#' + p.tag), flag(p.country)),
        el('div', { class: 'facts' },
          el('span', {}, p.online ? pill('online', 'green') : pill('offline', 'gray'), ' ', standingPill(p.standing), p.nick_lock ? [' ', pill('apelido travado', 'gray')] : null),
          el('span', {}, 'id ', el('b', {}, p.id)), el('span', {}, 'desde ', el('b', {}, when(p.created))),
          el('span', {}, 'última conexão ', el('b', {}, ago(p.last_seen))),
          el('span', {}, el('b', {}, n(w)), ' vitórias · ', el('b', {}, n(l)), ' derrotas'),
          el('span', {}, el('b', {}, n(p.reports_made)), ' denúncias feitas'))),
      actions),
    p.ban ? el('div', { class: 'alert' }, `Banido ${p.ban.until ? 'até ' + when(p.ban.until) : 'para sempre'}: ${p.ban.reason}`) : null,
    el('div', { class: 'grid' },
      el('section', { class: 'card' }, el('h2', {}, 'Recorde por jogo'),
        table(['Jogo', '#V', '#D'], record.map((r) => el('tr', {}, el('td', { class: 'mono' }, r.g), el('td', { class: 'num' }, r.w), el('td', { class: 'num' }, r.l))), 'Nenhuma partida contada.')),
      fairplayCard(p),
      el('section', { class: 'card' }, el('h2', {}, 'Denúncias recebidas'),
        table(['Quando', 'Motivo', 'Por', 'Jogo', ''], p.reports.map((r) => el('tr', {}, el('td', {}, when(r.at)), el('td', {}, REASONS[r.reason] || r.reason),
          el('td', {}, nick(r.reporter)), el('td', { class: 'mono' }, r.game || '–'), el('td', {}, r.closed ? pill('lida', 'gray') : pill('aberta', 'orange')))), 'Nenhuma denúncia.')),
      el('section', { class: 'card wide' }, el('h2', {}, 'Últimas partidas'),
        table(['Quando', 'Jogo', 'P1', '#Placar', 'P2', 'Vencedor'], p.matches.map((m) => el('tr', {}, el('td', {}, when(m.at)), el('td', { class: 'mono' }, m.game),
          el('td', {}, nick(m.p1)), el('td', { class: 'num mono' }, m.score.join(' – ')), el('td', {}, nick(m.p2)),
          el('td', {}, m.winner === p.id ? pill('venceu', 'green') : pill('perdeu', 'red'), m.forfeit ? [' ', pill(m.forfeit === p.id ? 'saiu no meio' : 'o outro saiu', 'orange')] : null))), 'Nenhuma partida.')),
      el('section', { class: 'card' }, el('h2', {}, 'Últimas conexões'),
        table(['Entrou', 'Ficou', 'Conexão'], p.sessions.map((s) => el('tr', {}, el('td', {}, when(s.start)),
          el('td', {}, s.end ? dur(s.end - s.start) : pill('agora', 'green')), el('td', {}, conn(s.conn)))), 'Nenhuma conexão registrada.')),
      el('section', { class: 'card' }, el('h2', {}, 'Últimos jogos online'),
        p.history.length ? el('div', { class: 'chips' }, p.history.map((g) => el('span', { class: 'chip' }, g))) : el('div', { class: 'empty' }, 'Nenhum jogo online.'))));
}

// The FairPlay of a player: its duels in 30 days and why the ones that did not count did not,
// with how many different players (one who empties the duels of many is the one to look at).
function fairplayCard(p) {
  const fp = p.fairplay;
  const why = Object.entries(fp.not_counted).sort((a, b) => b[1] - a[1]);
  return el('section', { class: 'card' }, el('h2', {}, 'FairPlay', el('span', { class: 'sub' }, `${fp.days} dias`)),
    el('div', { class: 'facts' },
      el('span', {}, el('b', {}, n(fp.duels)), ' duelos · ', el('b', {}, n(fp.counted)), ' contaram'),
      el('span', {}, el('b', {}, n(fp.left)), ' saiu no meio e perdeu'),
      el('span', {}, el('b', {}, n(fp.silent)), ' nunca mandou o resultado'),
      el('span', {}, el('b', {}, n(p.machines)), p.machines === 1 ? ' máquina' : ' máquinas')),
    why.length ? table(['Não contou porque', '#Duelos'], why.map(([k, v]) => el('tr', {}, el('td', {}, WHY[k] || k), el('td', { class: 'num' }, v))))
      : el('div', { class: 'empty' }, 'Nenhum duelo deixou de contar.'),
    why.length ? el('div', { class: 'note' }, `com ${n(fp.rivals)} jogador${fp.rivals === 1 ? '' : 'es'} diferente${fp.rivals === 1 ? '' : 's'}`) : null,
    p.siblings.length ? el('div', { class: 'note' }, 'Mesma máquina: ', p.siblings.map((s, i) => [i ? ', ' : '', nick(s)])) : null);
}

// Denúncias
async function showDenuncias() {
  const all = el('input', { type: 'checkbox' });
  all.checked = !!state.allReports;
  const body = el('div', {}, el('div', { class: 'empty' }, 'Carregando…'));
  page('reports', 'Denúncias', el('div', { class: 'toolbar' }, el('label', { class: 'check' }, all, 'Mostrar também as já lidas')),
    el('section', { class: 'card' }, body),
    el('p', { class: 'kicker' }, 'avisado = 3 jogadores diferentes denunciaram em 30 dias'));
  const load = async () => {
    state.allReports = all.checked;
    let rows;
    try { rows = await ask('reports', { all: all.checked }); } catch (e) { body.replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return; }
    body.replaceChildren(table(['Jogador', '#Denúncias', '#Jogadores', 'Motivos', 'Última', 'Situação', ''],
      rows.map((r) => el('tr', {}, el('td', {}, nick(r)), el('td', { class: 'num' }, r.reports), el('td', { class: 'num' }, r.players),
        el('td', {}, Object.entries(r.reasons).map(([k, v]) => `${REASONS[k] || k} ${v}`).join(', ')),
        el('td', {}, when(r.last)), el('td', {}, standingPill(r.standing)),
        el('td', { class: 'actions' },
          el('a', { class: 'btn', href: '#jogadores/' + r.id }, 'Ficha'),
          el('button', { class: 'btn', type: 'button', onclick: async () => { await act('close_reports', { who: String(r.id) }, 'Denúncias fechadas.'); load(); refreshCounts(); } }, 'Marcar como lidas')))),
      'Nenhuma denúncia aberta.'));
  };
  all.addEventListener('change', load);
  load();
}

// Moderação
async function showModeracao() {
  page('moderation', 'Moderação', el('div', { class: 'empty' }, 'Carregando…'));
  let bans, words, audit;
  try { [bans, words, audit] = await Promise.all([ask('bans'), ask('words'), ask('audit', { limit: 100 })]); } catch (e) {
    main().replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return;
  }
  const wordInput = el('input', { type: 'text', placeholder: 'Palavra a bloquear nos apelidos', maxlength: '24' });
  const chips = el('div', { class: 'chips' });
  const drawWords = (list) => chips.replaceChildren(...(list.length ? list.map((w) => el('span', { class: 'chip' }, w,
    el('button', { type: 'button', title: 'Liberar', 'aria-label': 'Liberar ' + w, onclick: async () => { const l = await act('word_del', { word: w }, 'Palavra liberada.'); if (l) drawWords(l); } }, '×')))
    : [el('div', { class: 'empty' }, 'Só a lista embutida (identity.py).')]));
  drawWords(words);
  const addWord = async () => { const w = wordInput.value.trim(); if (!w) return; const l = await act('word_add', { word: w }, 'Palavra bloqueada.'); if (l) { wordInput.value = ''; drawWords(l); } };
  wordInput.addEventListener('keydown', (e) => { if (e.key === 'Enter') addWord(); });
  const ledgerOut = el('div', { class: 'note mono' }, 'A cadeia de partidas assinadas (ledger.py).');
  page('moderation', 'Moderação',
    el('section', { class: 'card' }, el('h2', {}, 'Banimentos em vigor'),
      table(['Jogador', 'Motivo', 'Desde', 'Até', ''], bans.map((b) => el('tr', {}, el('td', {}, nick(b)), el('td', {}, b.reason),
        el('td', {}, when(b.created)), el('td', {}, b.until ? when(b.until) : pill('para sempre', 'red')),
        el('td', { class: 'actions' }, b.id ? el('button', { class: 'btn', type: 'button', onclick: async () => {
          if (await confirmBox('Desbanir?', `${b.nick}#${b.tag} volta a poder entrar.`, 'Desbanir', false)) { await act('unban', { who: String(b.id) }, 'Desbanido.'); showModeracao(); }
        } }, 'Desbanir') : null))), 'Ninguém banido.')),
    el('div', { class: 'grid' },
      el('section', { class: 'card' }, el('h2', {}, 'Palavras bloqueadas nos apelidos'), chips,
        el('div', { class: 'toolbar' }, wordInput, el('button', { class: 'btn primary', type: 'button', onclick: addWord }, 'Bloquear'))),
      el('section', { class: 'card' }, el('h2', {}, 'Ledger das partidas'), ledgerOut,
        el('div', { class: 'toolbar' }, el('button', { class: 'btn', type: 'button', onclick: async () => {
          ledgerOut.textContent = 'Conferindo…';
          const r = await act('ledger', {});
          if (r) ledgerOut.replaceChildren(pill(r.ok ? 'íntegro' : 'PROBLEMA', r.ok ? 'green' : 'red'),
            ` ${n(r.ledger.entries)} partidas na cadeia, assinaturas ${r.ledger.ok ? 'conferidas' : 'QUEBRADAS'}; `
            + `${r.gaps.length ? n(r.gaps.length) + ' partidas sem entrada (ids ' + r.gaps.join(', ') + ')' : 'nenhuma partida sem entrada'}; `
            + `${r.drift.length ? n(r.drift.length) + ' recordes fora do que as partidas somam' : 'os recordes conferem com as partidas'}.`);
        } }, 'Conferir agora')))),
    el('section', { class: 'card' }, el('h2', {}, 'Registro do admin', el('span', { class: 'sub' }, 'as últimas 100 ações')),
      table(['Quando', 'Quem', 'Ação', 'Alvo', 'Detalhe'], audit.map((a) => el('tr', {}, el('td', {}, when(a.at)), el('td', { class: 'mono' }, a.who),
        el('td', {}, OPS[a.op] || a.op),
        el('td', {}, a.name ? el('a', { href: '#jogadores/' + a.target }, a.name) : el('span', { class: 'mono' }, a.target || '–')),
        el('td', { class: 'mono' }, a.detail ? Object.entries(a.detail).filter(([, v]) => v !== null).map(([k, v]) => `${k}: ${v}`).join(', ') : '–'))),
      'Nenhuma ação ainda.')));
}

// ── Pacotes: o que o robô do grupo conferiu (packages.py) ──
const VERDICT = { ok: ['verificado', 'green'], review: ['em análise', 'orange'], flagged: ['vírus', 'red'], revoked: ['retirado', 'gray'] };
const PKG_STATE = { posted: 'postado', held: 'segurado', revoked: 'retirado' };
const KIND = { customgame: 'jogo custom', theme: 'tema' };
const pending = (c) => (c.verdict === 'review' || c.verdict === 'flagged') && c.state === 'held';
const verdictPill = (c) => pill(...(VERDICT[c.verdict] || [c.verdict || '?', 'gray']));
const checkedAt = (c) => (c.at ? when(Date.parse(c.at) / 1000) : '–');
const noteText = (t) => String(t || '').replace(/^VirusTotal never saw: /, 'o VirusTotal nunca viu: ').replace(/^approved$/, 'liberado por um moderador');
function scan(v) {
  if (!v || v === 'not_checked') return el('span', { class: 'sub' }, 'não consultado');
  const i = String(v).indexOf(':');
  const what = i < 0 ? v : v.slice(0, i), rest = i < 0 ? '' : v.slice(i + 1);
  if (what === 'clean') return el('span', {}, pill('limpo', 'green'), ' ', el('span', { class: 'sub' }, rest === '0' ? 'nada executável' : rest + ' arq.'));
  if (what === 'found') return el('span', {}, pill('acusou', 'red'), ' ', el('span', { class: 'mono' }, rest));
  if (what === 'unknown') return el('span', {}, pill('nunca viu', 'orange'), ' ', el('span', { class: 'sub' }, rest));
  return el('span', { class: 'mono' }, v);
}
async function revokeDialog(c) {
  const data = await dialog(() => [
    el('h3', {}, 'Retirar ', c.name || c.sha256.slice(0, 16)),
    el('p', {}, 'Os gabinetes deixam de instalar este pacote em até um minuto (quem já instalou continua com ele, no sandbox). '
      + 'O robô assina a retirada: leva alguns minutos.'),
    el('label', { class: 'field' }, 'Motivo (aparece no gabinete)',
      el('input', { type: 'text', name: 'reason', maxlength: '200', minlength: '3', required: true, placeholder: 'ex.: rouba senhas' })),
    buttons('Retirar', true),
  ]);
  if (!data) return false;
  return act('pkg_revoke', { sha: c.sha256, reason: data.get('reason') }, 'Pedido enviado ao robô: a retirada sai em alguns minutos.');
}
async function approveDialog(c) {
  const ok = await confirmBox('Liberar ' + (c.name || 'o pacote') + '?',
    'O robô confere o pacote de novo, posta o card no tópico Arquivos ("liberado por um moderador") e os gabinetes passam a instalá-lo como verificado.'
    + (c.verdict === 'flagged' ? ' Atenção: um antivírus acusou este pacote.' : ''), 'Liberar', c.verdict === 'flagged');
  if (!ok) return false;
  return act('pkg_approve', { sha: c.sha256 }, 'Pedido enviado ao robô: o card sai em alguns minutos.');
}
function pkgButtons(c, canAct, after) {
  return [
    canAct && c.verdict !== 'ok' ? el('button', { class: 'btn primary', type: 'button', onclick: async () => { if (await approveDialog(c)) after(); } }, 'Liberar') : null,
    canAct && c.verdict !== 'revoked' ? el('button', { class: 'btn danger', type: 'button', onclick: async () => { if (await revokeDialog(c)) after(); } }, 'Retirar') : null,
  ];
}
async function showPacotes(sha) {
  if (sha) return showPacote(sha);
  const onlyPending = el('input', { type: 'checkbox' });
  onlyPending.checked = state.pkgPending !== false;
  const body = el('div', {}, el('div', { class: 'empty' }, 'Carregando…'));
  page('packages', 'Pacotes',
    el('div', { class: 'toolbar' }, el('label', { class: 'check' }, onlyPending, 'Só os que esperam um moderador')),
    el('section', { class: 'card' }, body),
    el('p', { class: 'kicker' }, 'o robô do grupo confere cada jogo custom e tema (ClamAV + VirusTotal); vírus, ou programa que o VirusTotal nunca viu, esperam aqui'));
  const load = async () => {
    state.pkgPending = onlyPending.checked;
    let data;
    try { data = await ask('packages'); } catch (e) { body.replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return; }
    const rows = data.checks.filter((c) => !onlyPending.checked || pending(c));
    $('nav-packages').textContent = data.checks.filter(pending).length || '';
    body.replaceChildren(table(['Quando', 'Pacote', 'Tipo', 'Enviado por', 'Veredito', 'ClamAV', 'VirusTotal', 'O robô', ''],
      rows.map((c) => el('tr', {},
        el('td', {}, checkedAt(c)),
        el('td', {}, el('a', { href: '#pacotes/' + c.sha256 }, c.name || c.sha256.slice(0, 16)), c.note ? el('div', { class: 'sub' }, noteText(c.note)) : null),
        el('td', {}, KIND[c.kind] || c.kind || '–'), el('td', {}, c.sender || '–'),
        el('td', {}, verdictPill(c)), el('td', {}, scan(c.clamav)), el('td', {}, scan(c.vt)),
        el('td', {}, PKG_STATE[c.state] || c.state || '–'),
        el('td', { class: 'actions' }, ...pkgButtons(c, data.can_act, load)))),
      onlyPending.checked ? 'Nenhum pacote esperando.' : 'Nenhum pacote conferido ainda.'),
    '');
  };
  onlyPending.addEventListener('change', load);
  load();
}
async function showPacote(sha) {
  page('packages', 'Pacote', el('div', { class: 'empty' }, 'Carregando…'));
  let c, list;
  try { [c, list] = await Promise.all([ask('package', { sha }), ask('packages')]); } catch (e) {
    main().replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return;
  }
  let req = null;
  try { req = c.request ? JSON.parse(c.request) : null; } catch { req = null; }
  const parts = req && Array.isArray(req.parts) ? req.parts.length : 0;
  const first = req ? ((req.parts && req.parts[0] && req.parts[0].message_id) || req.message_id) : null;
  const rows = [
    el('tr', {}, el('td', {}, 'ClamAV'), el('td', {}, scan(c.clamav))),
    el('tr', {}, el('td', {}, 'VirusTotal'), el('td', {}, scan(c.vt))),
    el('tr', {}, el('td', {}, 'Nota'), el('td', {}, noteText(c.note) || '–')),
    el('tr', {}, el('td', {}, 'sha256'), el('td', { class: 'mono' }, c.sha256)),
  ];
  if (req) {
    rows.push(el('tr', {}, el('td', {}, 'Mensagem'), el('td', {}, req.chat_username && first
      ? el('a', { href: `https://t.me/${req.chat_username}/${first}`, target: '_blank', rel: 'noopener' }, 'abrir no Telegram')
      : String(first || '–'))));
  }
  page('packages', c.name || 'Pacote',
    el('div', { class: 'toolbar' }, el('a', { class: 'btn', href: '#pacotes' }, '← Pacotes'),
      ...pkgButtons(c, list.can_act, () => showPacote(sha))),
    el('div', { class: 'kpis' },
      kpi('Veredito', verdictPill(c), PKG_STATE[c.state] || ''),
      kpi('Tamanho', c.size ? gb(c.size) : '–', parts ? parts + ' partes' : (KIND[c.kind] || '')),
      kpi('Conferido', checkedAt(c), c.sender || '')),
    el('section', { class: 'card' }, el('h2', {}, 'O que o robô achou'), table(['', ''], rows),
      (c.found || []).length ? el('div', {}, el('h2', {}, 'Arquivos acusados'), el('ul', { class: 'mono' }, c.found.map((f) => el('li', {}, f)))) : ''));
}

// ── Emuladores: o código mais novo dos projetos, compilado no GitHub um pedido por vez (emulators.py) ──
const EMU_RESULT = {
  ok: ['ISO publicada', 'green'], blocked: ['esperando um update', 'orange'], failed: ['falhou', 'red'],
  nothing: ['nada mudou', 'gray'], iso_failed: ['a ISO falhou', 'red'], iso_missing: ['a ISO não começou', 'red'],
  lost: ['o GitHub não rodou', 'red'],
};
const EMU_BUILD = { success: ['compilado', 'green'], uptodate: ['já em dia', 'gray'], failure: ['falhou', 'red'],
  cancelled: ['cancelado', 'gray'], skipped: ['pulado', 'gray'] };
const pin = (p) => (/^[0-9a-f]{40}$/.test(p || '') ? p.slice(0, 7) : p || '–');
const emuLabel = (data, name) => ((data.emulators || []).find((e) => e.name === name) || {}).label || name.replace(/^fliperos-/, '');
function emuBehind(e) {
  if (e.error) return el('span', { class: 'sub' }, 'o GitHub não respondeu');
  if (!e.newest) return el('span', { class: 'sub' }, '–');
  if (e.newest === e.pinned) return pill('em dia', 'green');
  if (e.kind !== 'commit') return pill('versão nova', 'orange');
  return pill(e.behind === null || e.behind === undefined ? 'mais novo' : n(e.behind) + ' commit' + (e.behind === 1 ? '' : 's'), 'orange');
}
const emuLink = (url, text) => (url ? el('a', { href: url, target: '_blank', rel: 'noopener' }, text) : text);
function emuBuilds(data, h) {
  const names = h.recipes && h.recipes.length ? h.recipes : Object.keys(h.builds || {});
  return names.map((r) => el('div', {}, emuLabel(data, r), ' ',
    h.builds && h.builds[r] ? pill(...(EMU_BUILD[h.builds[r]] || [h.builds[r], 'gray'])) : null));
}
async function emuLaunch(h, force, after) {
  const ok = await confirmBox(force ? 'Lançar mesmo assim?' : 'Lançar o update e a ISO?',
    force ? 'O main tem mudanças que ainda não estão em nenhum update (de outra sessão). Elas vão junto no update dos emuladores, sem estarem nas notas dele.'
      : 'Sem compilar de novo: os pacotes deste pedido vão para o update e para a ISO, se o main já não tem mudanças sem update.',
    force ? 'Lançar mesmo assim' : 'Lançar', force);
  if (ok && await act('emu_launch', { run: h.run, force }, 'Na fila: sai quando o GitHub estiver livre.')) after();
}
async function showEmuladores() {
  const body = el('div', {}, el('div', { class: 'empty' }, 'Carregando…'));
  page('system', 'Emuladores', body);
  const load = async (refresh = false) => {
    let data;
    try { data = await ask('emulators', { refresh }); } catch (e) { body.replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return; }
    if (state.page !== 'emuladores') return;
    const cur = data.current;
    const waiting = new Set([...(data.queue || []), ...((cur && cur.recipes) || [])]);
    const picks = new Map();
    const rows = (data.emulators || []).map((e) => {
      const box = el('input', { type: 'checkbox', disabled: waiting.has(e.name) || e.newest === e.pinned || !e.newest });
      picks.set(e.name, box);
      return el('tr', {},
        el('td', {}, box),
        el('td', {}, e.label, el('div', { class: 'sub mono' }, e.name)),
        el('td', { class: 'mono' }, emuLink(e.upstream, pin(e.pinned)), el('div', { class: 'sub' }, e.version)),
        el('td', { class: 'mono' }, e.newest && e.newest !== e.pinned
          ? emuLink(e.kind === 'commit' ? `${e.upstream}/compare/${e.pinned}...${e.newest}` : `${e.upstream}/releases/tag/${e.newest}`, pin(e.newest))
          : pin(e.newest)),
        el('td', {}, waiting.has(e.name) ? pill(cur && (cur.recipes || []).includes(e.name) ? 'no GitHub' : 'na fila', 'purple') : emuBehind(e)));
    });
    const queueNow = async () => {
      const names = [...picks].filter(([, b]) => b.checked).map(([k]) => k);
      if (!names.length) { toast('Marque um emulador.', true); return; }
      if (await act('emu_queue', { names }, 'Na fila: compila quando o GitHub estiver livre.')) load();
    };
    const phase = cur ? (cur.phase === 'iso'
      ? ['gerando a ISO ' + (cur.version || ''), emuLink(cur.iso_url, cur.iso_status === 'in_progress' ? 'rodando' : 'na fila do GitHub')]
      : [cur.from_run ? 'lançando os pacotes do run ' + cur.from_run : 'compilando', emuLink(cur.url, cur.status || 'esperando o GitHub')]) : null;
    $('nav-emulators').textContent = (data.queue || []).length + (cur ? 1 : 0) || '';
    body.replaceChildren(
      el('div', { class: 'toolbar' },
        el('button', { class: 'btn primary', type: 'button', onclick: queueNow }, 'Atualizar os marcados'),
        el('button', { class: 'btn', type: 'button', onclick: () => load(true) }, 'Verificar agora'),
        el('span', { class: 'sub' }, 'verificado ' + ago(data.checked) + (data.busy ? ' · o GitHub está rodando um build' : ' · o GitHub está livre'))),
      el('section', { class: 'card' }, el('h2', {}, 'No GitHub agora'),
        cur ? el('div', {}, el('p', {}, el('b', {}, 'Pedido #' + cur.request), ' · ', phase[0], ' · ', phase[1], ' · desde ', ago(cur.at)),
          emuBuilds(data, cur)) : el('div', { class: 'empty' }, 'Nada rodando.'),
        data.launch ? el('p', {}, 'Na fila: lançar os pacotes do run ', String(data.launch.run), data.launch.force ? ' (mesmo assim)' : '') : null,
        (data.queue || []).length ? el('div', {}, el('h2', {}, 'Na fila (um pedido só, uma ISO no fim)'),
          table(['Emulador', ''], data.queue.map((q) => el('tr', {}, el('td', {}, emuLabel(data, q)),
            el('td', { class: 'actions' }, el('button', { class: 'btn', type: 'button',
              onclick: async () => { if (await act('emu_unqueue', { name: q }, 'Saiu da fila.')) load(); } }, 'Tirar')))))) : null),
      el('section', { class: 'card' }, el('h2', {}, 'Os emuladores da ISO'),
        table(['', 'Emulador', 'Fixado na receita', 'Mais novo do projeto', ''], rows, 'Nenhuma receita com PKG_UPSTREAM.')),
      el('section', { class: 'card' }, el('h2', {}, 'Pedidos'),
        table(['Pedido', 'Emuladores', 'Resultado', 'Versão', 'Terminou', ''], (data.history || []).map((h) => el('tr', {},
          el('td', {}, emuLink(h.url, '#' + h.request)),
          el('td', {}, emuBuilds(data, h)),
          el('td', {}, pill(...(EMU_RESULT[h.result] || [h.result, 'gray']))),
          el('td', {}, h.version ? emuLink(h.iso_url, h.version) : '–', h.update ? el('div', { class: 'sub' }, 'update ' + h.update) : null),
          el('td', {}, when(h.finished)),
          el('td', { class: 'actions' }, h.result === 'blocked' && h.built ? [
            el('button', { class: 'btn', type: 'button', onclick: () => emuLaunch(h, false, load) }, 'Lançar'),
            el('button', { class: 'btn danger', type: 'button', onclick: () => emuLaunch(h, true, load) }, 'Lançar mesmo assim')] : null))),
        'Nenhum pedido ainda.')),
      el('p', { class: 'kicker' }, 'cada pedido compila os emuladores um por vez no GitHub Actions e, se algum mudou, publica o update e a ISO '
        + 'da versão seguinte; o próximo pedido só sai quando o GitHub termina o anterior (a ISO também)'));
  };
  load();
  clearInterval(state.emuTimer);
  state.emuTimer = setInterval(() => { if (state.page === 'emuladores' && document.visibilityState === 'visible') load(); else clearInterval(state.emuTimer); }, 30000);
}

// ── The cabinets' usage report: Gabinetes, Jogos, Comunidade ──
const NAMES = {
  storage: { internal: 'disco interno', external: 'segundo disco ou USB', batocera: 'disco do Batocera', network: 'pasta de rede (NAS)', folders: 'atalhos de pasta' },
  features: { matchmaker: 'Matchmaker', cloud: 'backup na nuvem', web_panel: 'painel web', lightgun: 'light gun', pixelcade: 'Pixelcade',
    zedmd: 'ZeDMD', bluetooth: 'Bluetooth', doflinx: 'DOFLinx', cheevos: 'RetroAchievements', stream: 'tela ao vivo', lab: 'modo lab' },
  disks: { '<=128': 'até 128 GB', '<=512': 'até 512 GB', '<=2048': 'até 2 TB', '>2048': 'mais de 2 TB' },
};
// lspci/cpuinfo names, without the vendor boilerplate: "AMD Ellesmere [Radeon RX 470/480]", "Intel Core i7-870"
const hw = (rows) => (rows || []).map((r) => ({ ...r, name: String(r.name)
  .replace(/Advanced Micro Devices,? Inc\.? \[AMD\/ATI\]/i, 'AMD').replace(/Advanced Micro Devices,? Inc\.?/i, 'AMD')
  .replace(/NVIDIA Corporation/i, 'NVIDIA').replace(/Intel Corporation/i, 'Intel')
  .replace(/\((R|TM)\)/gi, '').replace(/\s+CPU\s*@.*$/i, '').replace(/\s+/g, ' ').trim() }));
// "BR" -> "Brasil (BR)"; a code the browser doesn't know stays as it came
const REGION = (() => { try { return new Intl.DisplayNames(['pt-BR'], { type: 'region' }); } catch { return null; } })();
const countries = (rows) => (rows || []).map((r) => {
  const code = String(r.name).toUpperCase();
  let full = null;
  try { full = /^[A-Z]{2}$/.test(code) && REGION ? REGION.of(code) : null; } catch { /* unknown code */ }
  return { ...r, name: full && full !== code ? `${full} (${code})` : String(r.name) };
});
const hours = (s) => (s >= 3600 ? (s / 3600).toLocaleString('pt-BR', { maximumFractionDigits: s >= 36000 ? 0 : 1 }) + ' h' : Math.round(s / 60) + ' min');
function listCard(title, rows, { names, sub, color, top = 12, fmt } = {}) {
  const shown = (rows || []).slice(0, top);
  return el('section', { class: 'card' }, el('h2', {}, title, sub ? el('span', { class: 'sub' }, sub) : null),
    shown.length ? bars(shown, { key: (r) => r.n, label: (r) => (names && names[r.name]) || String(r.name), color, fmt })
      : el('div', { class: 'empty' }, 'Sem dados ainda.'));
}
function noReports(total) {
  return total ? null : el('div', { class: 'alert warn' },
    'Nenhum gabinete mandou o relatório de uso ainda. Os números aparecem quando o update com o relatório chegar aos gabinetes.');
}

async function showGabinetes() {
  page('cabinets', 'Gabinetes', el('div', { class: 'empty' }, 'Carregando…'));
  let s;
  try { s = state.installs = await ask('installs'); } catch (e) { main().replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return; }
  const days = s.days.map((d) => ({ ...d, label: DAYF.format(new Date(d.day + 'T12:00:00Z')), title: new Date(d.day + 'T12:00:00Z').toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit' }) }));
  const series = [{ key: 'active', color: C.green, label: 'gabinetes ligados no dia' }, { key: 'new', color: C.pink, label: 'instalações novas' }];
  const pct = s.month ? Math.round((100 * s.on_newest) / s.month) : 0;
  const library = s.library.map((g) => ({ name: g.name, n: g.games, cabinets: g.cabinets }));
  page('cabinets', 'Gabinetes', noReports(s.total),
    el('div', { class: 'kpis' },
      kpi('Ativos em 30 dias', n(s.month), 'gabinetes que mandaram o relatório', 'live'),
      kpi('Hoje', n(s.day), `${n(s.week)} em 7 dias`),
      kpi('Já vistos', n(s.total), `máquinas diferentes desde o começo · ${n(s.reinstalls || 0)} reinstalações`),
      kpi('Novos em 30 dias', n(s.new_month), 'primeiro relatório no período'),
      kpi('No último update', pct + '%', (s.newest_level ? `${n(s.on_newest)} no nível ${s.newest_level}` : 'sem dados')
        + (s.published ? ` · publicado: ${s.published}` : '')),
      kpi('Jogos customizados', n(s.custom_games), 'somando os gabinetes ativos')),
    el('section', { class: 'card' }, el('h2', {}, 'Gabinetes ligados por dia', el('span', { class: 'sub' }, '90 dias')),
      legend(series), chart(days, series, { every: 14, height: 190 })),
    el('div', { class: 'lists' },
      listCard('Versões', s.versions, { color: C.purple }),
      listCard('Nível do update', s.levels, { color: C.purple, top: 20, sub: 'do mais novo ao mais velho' }),
      listCard('Países', countries(s.countries), { color: C.cyan, top: 15 }),
      listCard('Placas de vídeo', hw(s.gpus), { color: C.green }),
      listCard('Drivers de vídeo', s.drivers, { color: C.green }),
      listCard('Processadores', hw(s.cpus), { color: C.green }),
      listCard('Memória', s.ram, { color: C.green }),
      listCard('Tipo de monitor', s.monitor_types, { color: C.orange }),
      listCard('Frequência', s.frequencies, { color: C.orange }),
      listCard('Resolução de boot', s.boot, { color: C.orange }),
      listCard('Orientação', s.orientation, { color: C.orange }),
      listCard('Conector de vídeo', s.connectors, { color: C.orange }),
      listCard('Monitores (EDID)', s.monitors, { color: C.orange, sub: 'quando o cabo informa' }),
      listCard('Controles e periféricos', s.pads, { color: C.pink, top: 15, sub: 'gabinetes com cada um' }),
      listCard('Onde ficam as ROMs', s.storage, { color: C.yellow, names: NAMES.storage }),
      listCard('Tamanho do disco', s.disks, { color: C.yellow, names: NAMES.disks }),
      listCard('Biblioteca por sistema', library, { color: C.yellow, top: 15, sub: 'jogos somados nos gabinetes' }),
      listCard('Emuladores e extras instalados', s.extras, { color: C.cyan, top: 15 }),
      listCard('Frontend', s.frontends, { color: C.cyan }),
      listCard('Recursos usados', s.features, { color: C.cyan, names: NAMES.features })));
  swatches(series);
}

async function showJogos() {
  const pick = el('select', {}, [7, 30, 90].map((d) => el('option', { value: String(d), selected: d === (state.gameDays || 30) }, d + ' dias')));
  const body = el('div', {}, el('div', { class: 'empty' }, 'Carregando…'));
  page('games', 'Jogos', el('div', { class: 'toolbar' }, el('label', { class: 'check' }, 'Período', pick)), body);
  const load = async () => {
    state.gameDays = Number(pick.value);
    let s, online;
    try { [s, online] = await Promise.all([ask('played', { days: state.gameDays }), ask('games', { days: state.gameDays })]); } catch (e) {
      body.replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return;
    }
    const top = s.top.map((g) => el('tr', {}, el('td', { class: 'mono' }, `${g.system}:${g.game}`),
      el('td', { class: 'mono' }, g.core ? `${g.emu} / ${g.core}` : g.emu || '–'),
      el('td', { class: 'num' }, hours(g.seconds)), el('td', { class: 'num' }, n(g.plays)), el('td', { class: 'num' }, n(g.cabinets))));
    const slow = s.perf.filter((p) => p.speed !== null && p.speed < 0.98);
    const shown = state.allPerf ? s.perf : slow;
    const perfToggle = el('label', { class: 'check' }, el('input', { type: 'checkbox', checked: !!state.allPerf, onchange: (e) => { state.allPerf = e.target.checked; load(); } }),
      `Mostrar todos (${n(s.perf.length)} medidos; ${n(slow.length)} abaixo de 98%)`);
    const perf = shown.map((p) => {
      const speed = p.speed === null ? null : Math.round(p.speed * 100);
      return el('tr', {}, el('td', { class: 'mono' }, p.game), el('td', { class: 'mono' }, p.core ? `${p.emu} / ${p.core}` : p.emu),
        el('td', {}, p.gpu || '–'), el('td', { class: 'num' }, p.fps.toLocaleString('pt-BR')),
        el('td', { class: 'num' }, p.hz ? p.hz.toLocaleString('pt-BR') + ' Hz' : '–'),
        el('td', { class: 'num' }, speed === null ? '–' : pill(speed + '%', speed >= 98 ? 'green' : speed >= 90 ? 'orange' : 'red')),
        el('td', { class: 'num' }, Math.round(p.slow * 100) + '%'), el('td', { class: 'num' }, hours(p.seconds)));
    });
    const onl = online.games.slice(0, 12);
    body.replaceChildren(...[
      noReports(s.top.length),
      el('section', { class: 'card' }, el('h2', {}, 'Mais jogados nos gabinetes', el('span', { class: 'sub' }, 'pelo tempo de jogo')),
        table(['Jogo', 'Emulador', '#Tempo', '#Vezes', '#Gabinetes'], top, 'Nenhum jogo no período.')),
      el('div', { class: 'lists' },
        listCard('Sistemas', s.systems.map((x) => ({ name: x.system, n: x.seconds })), { color: C.purple, fmt: hours, top: 15 }),
        listCard('Emuladores e cores', s.emus.map((x) => ({ name: x.name, n: x.seconds })), { color: C.cyan, fmt: hours, top: 15 }),
        listCard('Mais jogados online (Matchmaker)', onl.map((g) => ({ name: g.game, n: g.played + g.matches })), { color: C.pink })),
      el('section', { class: 'card' }, el('h2', {}, 'Desempenho', el('span', { class: 'sub' }, 'FPS medido contra a taxa da tela, por jogo e placa; os mais lentos primeiro')),
        el('div', { class: 'toolbar' }, perfToggle),
        table(['Jogo', 'Emulador', 'Placa de vídeo', '#FPS médio', '#Tela', '#Velocidade', '#Tempo abaixo de 95%', '#Medido'], perf,
          s.perf.length ? 'Todos os jogos medidos rodam em velocidade cheia.' : 'Nenhuma medida de FPS no período.')),
    ].filter(Boolean));
  };
  pick.addEventListener('change', load);
  load();
}

// Partidas: the party games played, with the ping between the cabinets (each one's netstats, 30 days).
const ms = (v) => (v === null || v === undefined ? '–' : Math.round(v) + ' ms');
const pingPill = (v) => (v === null || v === undefined ? el('span', { class: 'sub' }, 'sem dados') : pill(ms(v), v < 60 ? 'green' : v < 120 ? 'orange' : 'red'));
const PATHS = { direct: 'direto', relay: 'relay', lan: 'rede local', v6: 'IPv6', map: 'porta aberta', stun: 'STUN' };
const pathName = (p) => (p ? p.split('/').map((x) => PATHS[x] || x).join(' · ') : '–');
async function showPartidas(id) {
  const pick = el('select', {}, [7, 30, 90, 365].map((d) => el('option', { value: String(d), selected: d === (state.partyDays || 30) }, d + ' dias')));
  const who = el('input', { type: 'text', placeholder: 'apelido, NICK#tag ou id', value: id ? String(id) : '' });
  const body = el('div', {}, el('div', { class: 'empty' }, 'Carregando…'));
  page('parties', 'Histórico de partidas',
    el('div', { class: 'toolbar' }, el('label', { class: 'check' }, 'Período', pick), el('label', { class: 'check' }, 'Jogador', who)),
    body,
    el('p', { class: 'kicker' }, 'ping = mediana do ping no jogo, medida por cada gabinete; o da partida é a média dos dois. A rede de cada partida fica 30 dias no servidor.'));
  const load = async () => {
    state.partyDays = Number(pick.value);
    const args = { days: state.partyDays };
    if (who.value.trim()) args.who = who.value.trim();
    let s;
    try { s = await ask('parties', args); } catch (e) { body.replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return; }
    const list = s.parties;
    const pings = list.map((p) => p.ping).filter((v) => v !== null);
    const worst = list.map((p) => p.worst).filter((v) => v !== null);
    const paths = list.flatMap((p) => p.players.map((x) => x.path)).filter(Boolean);
    const relay = paths.filter((x) => x.startsWith('relay')).length;
    const rows = list.map((p) => {
      const waits = p.players.reduce((a, x) => a + x.waits, 0), frames = p.players.reduce((a, x) => a + x.frames, 0);
      const result = p.results.length
        ? p.results.map((r) => el('div', {}, el('span', { class: 'mono' }, r.score.join(' – ')), ' ',
          el('span', { class: 'sub' }, (p.players.find((x) => x.id === r.winner) || { nick: '?' }).nick + ' venceu'), r.forfeit ? [' ', pill('saiu no meio', 'orange')] : null))
        : el('span', { class: 'sub' }, p.ft ? 'FT ' + p.ft + ': não contou' : 'jogo livre');
      return el('tr', {},
        el('td', {}, when(p.opened)),
        el('td', { class: 'mono' }, p.game, p.emu ? el('div', { class: 'sub' }, p.emu) : null),
        el('td', {}, p.players.map((x) => el('div', {}, nick(x), ' ',
          el('span', { class: 'sub' }, [x.games ? ms(x.ping) : 'sem dados', x.conn ? conn(x.conn) : null, x.id === p.host ? 'host' : null].filter(Boolean).join(' · '))))),
        el('td', {}, result),
        el('td', { class: 'num' }, pingPill(p.ping)),
        el('td', { class: 'num' }, ms(p.worst)),
        el('td', {}, [...new Set(p.players.map((x) => x.path).filter(Boolean))].map(pathName).join(', ') || '–'),
        el('td', { class: 'num' }, frames ? (100 * waits / frames).toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + '%' : '–'),
        el('td', { class: 'num' }, p.closed ? dur(p.closed - p.opened) : pill('aberta', 'green')));
    });
    body.replaceChildren(
      el('div', { class: 'kpis' },
        kpi('Partidas', n(list.length), `em ${state.partyDays} dias${list.length >= 300 ? ' (as 300 mais novas)' : ''}`),
        kpi('Ping médio', pings.length ? ms(pings.reduce((a, v) => a + v, 0) / pings.length) : '–', `de ${n(pings.length)} partidas com rede medida`),
        kpi('Pior ping', worst.length ? ms(Math.max(...worst)) : '–', 'o maior pico numa partida'),
        kpi('Pelo relay', paths.length ? Math.round(100 * relay / paths.length) + '%' : '–', 'dos gabinetes que mandaram o caminho')),
      el('section', { class: 'card' },
        table(['Quando', 'Jogo', 'Jogadores (ping de cada um)', 'Resultado', '#Ping médio', '#Pior ping', 'Caminho', '#Quadros esperando', '#Duração'], rows,
          'Nenhuma partida jogada no período.')));
  };
  pick.addEventListener('change', load);
  who.addEventListener('change', load);
  load();
}

async function showComunidade() {
  page('community', 'Comunidade', el('div', { class: 'empty' }, 'Carregando…'));
  let s;
  try { s = await ask('community'); } catch (e) { main().replaceChildren(el('div', { class: 'alert' }, ERRORS[e.message] || e.message)); return; }
  const rows = s.telegram;
  const last = rows.length ? rows[rows.length - 1].members : null;
  const month = rows.length ? rows[Math.max(0, rows.length - 31)].members : null;
  const series = [{ key: 'members', color: C.cyan, label: 'membros', area: true }];
  const data = rows.map((r) => ({ ...r, label: DAYF.format(new Date(r.day + 'T12:00:00Z')), title: new Date(r.day + 'T12:00:00Z').toLocaleDateString('pt-BR') }));
  page('community', 'Comunidade',
    rows.length ? null : el('div', { class: 'alert warn' }, 'Ainda sem a contagem do Telegram: o servidor conta os membros uma vez por dia, com o TELEGRAM_BOT_TOKEN no Coolify.'),
    el('div', { class: 'kpis' },
      kpi('Membros no Telegram', last === null ? '–' : n(last), 't.me/fliperos15khz', 'live'),
      kpi('Em 30 dias', last === null ? '–' : (last - month >= 0 ? '+' : '') + n(last - month), 'entraram menos os que saíram')),
    el('section', { class: 'card' }, el('h2', {}, 'Membros do grupo por dia'),
      data.length ? [legend(series), chart(data, series, { kind: 'line', every: 14 })] : el('div', { class: 'empty' }, 'Sem dados ainda.')));
  swatches(series);
}

// ── Router and the live push ──
const PAGES = { visao: showVisao, gabinetes: showGabinetes, jogos: showJogos, comunidade: showComunidade,
  aovivo: showAoVivo, partidas: showPartidas, jogadores: showJogadores, denuncias: showDenuncias, moderacao: showModeracao,
  pacotes: showPacotes, emuladores: showEmuladores };
function route() {
  const [name, arg] = (location.hash.slice(1) || 'visao').split('/');
  const show = PAGES[name] || showVisao;
  state.page = PAGES[name] ? name : 'visao';
  document.querySelectorAll('#nav a').forEach((a) => a.classList.toggle('on', a.dataset.page === state.page));
  $('side').classList.remove('open');
  if (state.ws && state.ws.readyState === 1) show(arg);
  refreshCounts();
}
async function refreshCounts() {
  try {
    const r = await ask('reports');
    $('nav-reports').textContent = r.length ? r.length : '';
  } catch (e) { /* offline: the next connection asks again */ }
  try {
    const p = await ask('packages');
    $('nav-packages').textContent = p.checks.filter(pending).length || '';
  } catch (e) { /* not set up, or the Worker did not answer */ }
}
function onLive() {
  $('nav-online').textContent = state.live.players.length || '';
  if (state.page === 'aovivo') drawAoVivo();
  if (state.page === 'visao' && state.overview) {
    const k = $('kpis');
    if (k) {
      const online = state.live.players.length, playing = state.live.players.filter((p) => p.state === 'playing').length;
      const first = k.firstChild;
      first.querySelector('.value').textContent = n(online);
      first.querySelector('.note').textContent = `${n(playing)} jogando · pico hoje ${n(Math.max(state.overview.peak_today, online))}`;
    }
  }
}
window.addEventListener('hashchange', route);
$('menu-btn').addEventListener('click', () => $('side').classList.toggle('open'));
setInterval(() => { if (state.page === 'visao' && document.visibilityState === 'visible') showVisaoQuiet(); }, 60000);
async function showVisaoQuiet() {
  try { [state.overview, state.games, state.installs] = await Promise.all([ask('overview'), ask('games', { days: 30 }), ask('installs')]); drawVisao(); } catch (e) { /* next time */ }
}
connect();
