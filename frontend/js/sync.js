/* One More Song: Etapa Marcar linhas: player, marcação com o Enter e a tabela. */

import { $, $$, api, clamp, cleanLyrics, esc, fmtShort, fmtTime, ic, reducedMotion, store } from './util.js';
import { S } from './state.js';
import { pop, toast } from './ui.js';
import { renderStepNav, stepError } from './nav.js';
import { sourcePayload } from './preview.js';

// ======================================================================
// SINCRONIZAÇÃO ASSISTIDA
// ======================================================================
const player = {
  el: null,
  stopAt: null,      // "ouvir esta linha": pausa sozinho neste tempo
  bind(url) {
    if (this.el) this.el.pause();
    this.el = new Audio(url);
    this.el.preload = 'auto';
    this.el.playbackRate = sync.rate;
    this.el.addEventListener('loadedmetadata', () => { drawWave(); refreshSync(); });
    this.el.addEventListener('ended', () => refreshSync());
    this.el.addEventListener('pause', () => { this.stopAt = null; refreshSync(); });
    this.el.addEventListener('play', () => tick());
  },
  get dur() { return this.el && isFinite(this.el.duration) ? this.el.duration : 0; },
  get playing() { return !!this.el && !this.el.paused; },
  now() { return this.el ? this.el.currentTime : 0; },
  play() { this.el?.play().catch(() => toast('Não consegui tocar o áudio.', 'error')); },
  pause() { this.el?.pause(); },
  toggle() { this.playing ? this.pause() : this.play(); },
  seek(t) { if (this.el) { this.el.currentTime = clamp(t, 0, this.dur || t); refreshSync(); } },
  setRate(r) { sync.rate = r; if (this.el) this.el.playbackRate = r; },
};
const sync = {
  loaded: false, loading: false, sourceKey: null, ids: '', lyricsKey: '', lines: [], marks: {}, ends: {}, current: 0,
  hold: null, errors: {}, view: store.get('ak-sync-view') === 'lista' ? 'lista' : 'foco', rate: 1, preroll: null,
};
const HOLD_MS = 400;     // segurar o Enter por mais que isso marca também o fim da linha
const MIN_GAP_MS = 150;  // apertos mais próximos que isso são tremida da tecla e são ignorados
const MIN_STEP = 0.05;   // uma linha começa pelo menos 0,05 s depois da linha marcada antes dela
let syncRaf = 0;
function tick() {
  cancelAnimationFrame(syncRaf);
  const loop = () => {
    if (player.stopAt != null && player.now() >= player.stopAt) player.pause();
    refreshSync(false);
    if (player.playing || sync.hold || sync.preroll) syncRaf = requestAnimationFrame(loop);
  };
  syncRaf = requestAnimationFrame(loop);
}
const sourceIds = () => S.mode === 'mix' ? 'mix:' + (S.audio?.id || '') : 'stems:' + (S.vocals?.id || '') + '|' + (S.instrumental?.id || '');
function markSyncStale() { if (S.view === 'marcar') renderSync(); }
const syncIsStale = () => sync.loaded && (sync.ids !== sourceIds() || sync.lyricsKey !== cleanLyrics(S.lyrics).join('\n'));

async function loadSync() {
  const err = stepError('musica');
  if (err) { toast(esc(err), 'error'); return; }
  player.pause();
  sync.loading = true; renderSync();
  try {
    const data = await api('/api/sync/load', { method: 'POST', body: { ...sourcePayload(), lyrics: S.lyrics } });
    Object.assign(sync, { loaded: true, sourceKey: data.source_key, ids: sourceIds(), lyricsKey: cleanLyrics(S.lyrics).join('\n'),
      lines: data.lines, marks: {}, ends: {}, current: 0, hold: null, errors: {}, preroll: null });
    player.bind(data.audio_url);
    toast(`${data.lines.length} linhas carregadas. Aperte Enter para tocar e Enter de novo no começo de cada linha.`, 'info');
  } catch (e) { toast(esc(e.message), 'error'); }
  sync.loading = false;
  renderSync(); renderStepNav();
  $('#sync-keys')?.focus({ preventScroll: true });
}
// O que falta para sair da etapa de marcação.
function syncReadyError() {
  if (sync.loading) return 'Espere o áudio carregar.';
  if (!sync.loaded) return 'Carregue a letra e a música para marcar as linhas.';
  if (syncIsStale()) return 'A música ou a letra mudou depois de carregar. Carregue de novo para marcar a versão atual.';
  const errs = validateMarks();
  if (errs.length) return errs[0];
  if (!Object.keys(sync.marks).length) return 'Marque o início de pelo menos uma linha (de preferência de todas).';
  return null;
}
function renderSync() {
  $('#sync-stale').innerHTML = syncIsStale()
    ? `<div class="callout warning">${ic('alert')}<div>A música ou a letra mudou depois de carregar. <button class="link" id="stale-reload">Carregar de novo</button> para marcar a versão atual (as marcações atuais são apagadas).</div></div>` : '';
  if (sync.loading) {
    $('#sync-player').innerHTML = `<div class="empty">${ic('refresh', 'ic spin')}<div>Preparando o áudio…</div></div>`;
    return;
  }
  if (!sync.loaded) {
    $('#sync-player').innerHTML = `<div class="empty">${ic('keyboard')}<div>Não consegui carregar a música e a letra.</div>
      <button class="btn primary" id="sync-load-empty">${ic('refresh')}Tentar de novo</button></div>`;
    $('#marks-body').innerHTML = ''; $('#marks-err').innerHTML = '';
    return;
  }
  const seg = (name, items, cur) => `<div class="seg" role="radiogroup">${items.map(([v, l]) =>
    `<button data-${name}="${v}" role="radio" aria-checked="${v === cur}" class="${v === cur ? 'on' : ''}">${l}</button>`).join('')}</div>`;
  $('#sync-player').innerHTML = `
    <div class="ch"><div class="grow"><h2 class="ct">${ic('voice')}Ouça e marque</h2></div>
      ${seg('sync-view', [['foco', 'Foco'], ['lista', 'Lista']], sync.view)}
      ${seg('sync-rate', [['0.75', '0,75×'], ['1', '1×']], String(sync.rate))}
      <button class="btn sm ghost" id="undo" data-tip="Desfaz a última marcação" data-key="⌫">${ic('undo')}Desfazer</button></div>
    <div class="tp">
      <button class="playbtn" id="play" aria-label="Tocar" data-tip="Tocar / pausar" data-key="Espaço"></button>
      <div class="tp-main">
        <div class="scrub" id="scrub" role="slider" aria-label="Posição na música" tabindex="-1">
          <canvas id="wave"></canvas><span class="played" id="played"></span><span class="head" id="head"></span><span class="scrub-tip" id="scrub-tip" hidden></span>
        </div>
        <div class="tp-times"><b id="clock-now">0:00.00</b><span id="clock-dur">${fmtShort(player.dur)}</span></div>
      </div>
      <div class="tp-skip">
        <button class="btn sm" id="rw" aria-label="Voltar 3 segundos" data-tip="Voltar 3 s" data-key="←">${ic('back')}3 s</button>
        <button class="btn sm" id="ff" aria-label="Avançar 3 segundos" data-tip="Avançar 3 s" data-key="→">3 s${ic('fwd')}</button>
      </div>
    </div>
    <div class="progress-line"><span class="num" id="sync-count"></span><div class="bar"><i id="sync-bar"></i></div></div>
    <div class="sync-stage" id="sync-keys" tabindex="0" aria-label="Marcação. Enter marca, Espaço toca ou pausa.">
      <div class="focus" id="focus" ${sync.view === 'foco' ? '' : 'hidden'}></div>
      <div class="lines" id="lines" ${sync.view === 'lista' ? '' : 'hidden'}>
        ${sync.lines.map((l, i) => `<div class="ln" data-i="${i}"><span class="n"><span class="ok" title="Linha marcada">${ic('check')}</span>${i + 1}</span><span class="tm"></span><span class="tx">${esc(l)}</span></div>`).join('')}
      </div>
      <div class="mark-flash" id="mark-flash" hidden></div>
      <div class="preroll" id="preroll" hidden></div>
    </div>
    <div class="keys">
      <span><span class="kbd">Enter</span>marca o início</span><span><span class="kbd">Enter</span> segurado marca o fim</span>
      <span><span class="kbd">Espaço</span>toca/pausa</span><span><span class="kbd">⌫</span>desfaz</span>
      <span><span class="kbd">←</span><span class="kbd">→</span>3 s</span>
    </div>`;
  drawWave();
  renderMarksTable();
  renderFocus();
  refreshSync(true);
}
function drawWave() {
  // Trilho arredondado com as marcações: um pino numerado no início de cada linha e uma faixa até o fim marcado.
  const c = $('#wave'); if (!c) return;
  const r = c.getBoundingClientRect(), dpr = devicePixelRatio || 1;
  c.width = Math.max(1, r.width * dpr); c.height = Math.max(1, r.height * dpr);
  const g = c.getContext('2d'), cs = getComputedStyle(document.documentElement);
  const W = c.width, H = c.height, mid = H * 0.62, th = 6 * dpr;
  g.fillStyle = cs.getPropertyValue('--surface-hover');
  g.beginPath(); g.roundRect(0, mid - th / 2, W, th, th / 2); g.fill();
  const dur = player.dur; if (!dur) return;
  const primary = cs.getPropertyValue('--primary').trim();
  let lastLabel = -1e9;
  Object.entries(sync.marks).map(([k, v]) => [+k, v]).sort((p, q) => p[1] - q[1]).forEach(([i, t]) => {
    const x = t / dur * W;
    if (i in sync.ends) {
      g.globalAlpha = 0.28; g.fillStyle = primary;
      g.beginPath(); g.roundRect(x, mid - 7 * dpr, Math.max(2 * dpr, sync.ends[i] / dur * W - x), 14 * dpr, 3 * dpr); g.fill();
      g.globalAlpha = 1;
    }
    g.fillStyle = primary;
    g.fillRect(x - dpr, mid - 9 * dpr, 2 * dpr, 18 * dpr);
    if (x - lastLabel > 18 * dpr) {   // número da linha em cima do pino, quando cabe
      g.font = `600 ${10 * dpr}px ${cs.getPropertyValue('--font-mono')}`; g.textAlign = 'center'; g.textBaseline = 'top';
      g.fillStyle = cs.getPropertyValue('--ink-muted'); g.fillText(String(i + 1), x, 0);
      lastLabel = x;
    }
  });
}
// Rola só a lista ou a tabela (nunca a página) para mostrar a linha atual.
function keepVisible(box, el) {
  if (!box || !el || box.hidden) return;
  const b = box.getBoundingClientRect(), r = el.getBoundingClientRect(), head = box.querySelector('thead')?.offsetHeight || 0;
  if (r.top < b.top + head) box.scrollTop -= b.top + head - r.top + 6;
  else if (r.bottom > b.bottom) box.scrollTop += r.bottom - b.bottom + 6;
}
// Linha que está tocando agora (a última marcada que já começou).
function playingLine(t) {
  let playing = -1;
  for (const [i, v] of Object.entries(sync.marks)) if (v <= t && (playing < 0 || v >= sync.marks[playing])) playing = +i;
  return playing;
}
// Visão "Foco": a linha a marcar grande no meio, a anterior apagada em cima e as próximas embaixo.
function renderFocus() {
  const box = $('#focus'); if (!box || box.hidden) return;
  const total = sync.lines.length, cur = sync.current;
  if (cur >= total) {
    const missing = sync.lines.map((_, i) => i).filter(i => !(i in sync.marks));
    box.innerHTML = missing.length
      ? `<div class="fc-done pending">${ic('alert')}<b>${missing.length === 1 ? 'Falta 1 linha' : `Faltam ${missing.length} linhas`} sem marcação</b>
          <span>${missing.length === 1 ? 'A linha' : 'As linhas'} ${missing.map(i => i + 1).join(', ')} ficaram sem início. Elas são encaixadas entre as vizinhas, mas marcar deixa mais preciso.</span>
          <button class="btn primary" data-pick-line="${missing[0]}">Marcar a linha ${missing[0] + 1}</button></div>`
      : `<div class="fc-done">${ic('check')}<b>Todas as ${total} linhas marcadas</b>
          <span>Confira na tabela abaixo e siga para o visual, ou clique numa linha para remarcar.</span></div>`;
    return;
  }
  const line = (i, cls) => i < 0 || i >= total ? `<div class="fl ${cls} blank"></div>` :
    `<div class="fl ${cls}" data-i="${i}"><span class="fn">${i + 1}</span><span class="ft">${esc(sync.lines[i])}</span>${
      i in sync.marks ? `<span class="fm">${fmtTime(sync.marks[i])}${i in sync.ends ? ` → ${fmtTime(sync.ends[i])}` : ''}</span>` : ''}</div>`;
  box.innerHTML = `${line(cur - 1, 'prev')}
    <div class="fl-cur-wrap"><span class="fl-tag">Próxima a marcar</span>${line(cur, 'cur')}<div class="hold-bar" id="hold-bar"><i></i><span>solte para marcar o fim</span></div></div>
    ${line(cur + 1, 'next')}${line(cur + 2, 'next2')}`;
}
function refreshSync(scroll) {
  if (S.view !== 'marcar' || !sync.loaded || !$('#sync-keys')) return;
  const t = player.now(), dur = player.dur;
  $('#clock-now').textContent = fmtTime(t);
  $('#clock-dur').textContent = fmtShort(dur);
  const pct = dur ? (t / dur * 100).toFixed(3) + '%' : '0%';
  $('#head').style.left = pct; $('#played').style.width = pct;
  $('#play').innerHTML = ic(player.playing ? 'pause' : 'play');
  $('#play').setAttribute('aria-label', player.playing ? 'Pausar' : 'Tocar');
  const playing = playingLine(t);
  const held = sync.hold ? performance.now() - sync.hold.since : 0;
  const holdPct = sync.hold ? Math.min(100, held / HOLD_MS * 100).toFixed(1) + '%' : '0%';
  $$('.ln').forEach(el => {
    const i = +el.dataset.i;
    el.classList.toggle('current', i === sync.current);
    el.classList.toggle('armed', !!sync.hold && sync.hold.line === i && held >= HOLD_MS);
    if (sync.hold && sync.hold.line === i) el.style.setProperty('--hold', holdPct);
    el.classList.toggle('marked', i in sync.marks);
    el.classList.toggle('playing', i === playing && player.playing);
    el.classList.toggle('holding', !!sync.hold && sync.hold.line === i);
    el.classList.toggle('armed', !!sync.hold && sync.hold.line === i && held >= HOLD_MS);
    el.querySelector('.tm').innerHTML = i in sync.marks ? fmtTime(sync.marks[i]) + (i in sync.ends ? ` <em>→ ${fmtTime(sync.ends[i])}</em>` : '') : '—';
  });
  $$('#marks-body tr').forEach(tr => {
    const i = +tr.dataset.row;
    tr.classList.toggle('current', i === sync.current);
    tr.classList.toggle('playing', i === playing && player.playing);
  });
  // barra do Enter segurado: enche em HOLD_MS e avisa que soltar marca o fim
  const hb = $('#hold-bar'), cur = $('#focus .fl-cur-wrap');
  if (hb) {
    hb.classList.toggle('on', !!sync.hold);
    hb.classList.toggle('armed', held >= HOLD_MS);
    hb.querySelector('i').style.width = holdPct;
    hb.querySelector('span').textContent = held >= HOLD_MS ? 'solte para marcar o fim' : '';
  }
  if (cur) { cur.classList.toggle('holding', !!sync.hold); cur.classList.toggle('armed', !!sync.hold && held >= HOLD_MS); }
  const n = Object.keys(sync.marks).length, total = sync.lines.length;
  $('#sync-count').innerHTML = n === total ? `${ic('check')}Todas as ${total} linhas marcadas` : `<b>${n}</b> de ${total} linhas · ${total - n === 1 ? 'falta 1' : `faltam ${total - n}`}`;
  $('#sync-count').classList.toggle('done', n === total);
  $('#sync-bar').style.width = (n / total * 100) + '%';
  if (scroll !== false) {
    keepVisible($('#lines'), document.querySelector(`.ln[data-i="${sync.current}"]`));
    keepVisible($('#marks-body')?.closest('.tw'), document.querySelector(`#marks-body tr[data-row="${sync.current}"]`));
  }
}
function syncChanged() { renderMarksTable(); renderFocus(); refreshSync(); drawWave(); renderStepNav(); }
// Retorno visual de cada Enter: a linha pisca e aparece "✓ Linha 3 · 1:23.45".
function flashMark(i, text) {
  const f = $('#mark-flash'); if (!f) return;
  f.innerHTML = `${ic('check')}<b>Linha ${i + 1}</b><span>${text}</span>`;
  f.hidden = false; f.classList.remove('go'); void f.offsetWidth; f.classList.add('go');
  clearTimeout(flashMark.t); flashMark.t = setTimeout(() => { f.hidden = true; }, 1100);
  for (const el of [document.querySelector(`.ln[data-i="${i}"]`), document.querySelector(`#marks-body tr[data-row="${i}"]`)]) {
    if (!el) continue;
    el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash');
  }
}
// Apertar o Enter marca o início da linha atual; ela continua na tela (com a animação de "segurando")
// até soltar. Soltar depois de HOLD_MS marca também o fim; aí a vez passa para a próxima linha.
function markStart() {
  if (sync.current >= sync.lines.length) return -1;
  const t = Math.round(player.now() * 100) / 100, cur = sync.current;
  // Nunca empata com (nem passa) a linha marcada logo antes: um aperto assim não vale, em vez de apagar a anterior.
  const before = Object.entries(sync.marks).filter(([k]) => +k < cur).map(([, v]) => v);
  if (before.length && t < Math.max(...before) + MIN_STEP) return -1;
  // Uma marcação nova invalida as de linhas de baixo que ficariam fora de ordem.
  for (const k of Object.keys(sync.marks)) { const i = +k; if (i > cur && sync.marks[k] <= t) delete sync.marks[k]; }
  for (const k of Object.keys(sync.ends)) { const i = +k; if (!(k in sync.marks) || i === cur || (i < cur && sync.ends[k] > t)) delete sync.ends[k]; }
  sync.marks[cur] = t;
  drawWave(); renderMarksTable();
  return cur;
}
function finishHold(withEnd) {
  const hold = sync.hold; if (!hold) return;
  sync.hold = null;
  const i = hold.line;
  if (withEnd && i in sync.marks) {
    const t = Math.round(player.now() * 100) / 100;
    const later = Object.entries(sync.marks).filter(([k]) => +k > i).map(([, v]) => v);
    if (t > sync.marks[i] && !later.some(v => v < t)) sync.ends[i] = t;
  }
  sync.current = Math.max(sync.current, i + 1);
  syncChanged();
  flashMark(i, i in sync.ends ? `${fmtTime(sync.marks[i])} → ${fmtTime(sync.ends[i])}` : fmtTime(sync.marks[i]));
}
function undo() {
  if (sync.current === 0) return;
  sync.current -= 1; delete sync.marks[sync.current]; delete sync.ends[sync.current];
  syncChanged();
}
// Escolher uma linha para remarcar: volta 2 s antes dela, mostra "3 2 1" e toca.
function selectLine(i, preroll = true) {
  sync.current = i;
  player.pause();
  const from = i in sync.marks ? sync.marks[i] - 2 : (i > 0 && (i - 1) in sync.marks ? sync.marks[i - 1] : player.now() - 2);
  player.seek(Math.max(0, from));
  syncChanged();
  $('#sync-keys')?.focus({ preventScroll: true });
  if (!preroll || reducedMotion()) return;
  const box = $('#preroll'); if (!box) return;
  clearTimeout(sync.preroll);
  let n = 3;
  const step = () => {
    if (n === 0) { box.hidden = true; sync.preroll = null; player.play(); return; }
    box.innerHTML = `<b>${n}</b>`; box.hidden = false; box.classList.remove('go'); void box.offsetWidth; box.classList.add('go');
    n -= 1; sync.preroll = setTimeout(step, 420);
  };
  step();
}
// "Ouvir esta linha": toca do início até o fim marcado (ou até a próxima marcação).
function listenLine(i) {
  if (!(i in sync.marks)) return;
  const next = Object.entries(sync.marks).filter(([k]) => +k > i).map(([, v]) => v).sort((a, b) => a - b)[0];
  const stop = i in sync.ends ? sync.ends[i] : next ?? sync.marks[i] + 4;
  player.seek(Math.max(0, sync.marks[i] - 0.15));
  player.play();
  player.stopAt = stop + 0.15;
}
function onSyncKey(ev) {
  if (S.view !== 'marcar' || !sync.loaded || $('#overlay').children.length || pop) return;
  const tag = (ev.target.tagName || '').toLowerCase();
  if (tag === 'input' || tag === 'textarea' || tag === 'select') return;
  const handled = ['Enter', 'NumpadEnter', 'Space', 'Backspace', 'Escape', 'ArrowLeft', 'ArrowRight'];
  if (!handled.includes(ev.code)) return;
  ev.preventDefault();
  if (ev.repeat && !ev.code.startsWith('Arrow')) return;   // segurar o Enter não gera várias marcações
  if (ev.code === 'Enter' || ev.code === 'NumpadEnter') {
    const now = performance.now();
    if (sync.hold && now - sync.hold.since > 8000) finishHold(false);   // soltura perdida: não trava a marcação
    if (sync.hold || sync.preroll) return;                             // outro Enter ainda está apertado
    if (!player.playing) { player.play(); return; }
    if (now - (sync.lastPress || 0) < MIN_GAP_MS) return;               // tremida da tecla
    sync.lastPress = now;
    const i = markStart(); if (i >= 0) { sync.hold = { line: i, since: now }; tick(); }
  } else if (ev.code === 'Space') player.toggle();
  else if (ev.code === 'Backspace') undo();
  else if (ev.code === 'Escape') { player.pause(); clearTimeout(sync.preroll); sync.preroll = null; $('#preroll').hidden = true; }
  else if (ev.code === 'ArrowLeft') player.seek(player.now() - 3);
  else if (ev.code === 'ArrowRight') player.seek(player.now() + 3);
  const box = $('#sync-keys'); if (box && document.activeElement !== box) box.focus({ preventScroll: true });
}
function onSyncKeyUp(ev) {
  if (!sync.hold || (ev.code !== 'Enter' && ev.code !== 'NumpadEnter')) return;
  ev.preventDefault();
  finishHold(performance.now() - sync.hold.since >= HOLD_MS);   // segurou: marca também o fim da linha
}
// Se a janela perder o foco com o Enter apertado, a marcação do início vale e a vez passa adiante.
addEventListener('blur', () => { if (sync.hold) finishHold(false); });
// Tabela: número, letra, início e fim editáveis com ajuste de 0,1 s, duração e "ouvir".
function renderMarksTable() {
  const body = $('#marks-body'); if (!body) return;
  const cell = (kind, i, value) => `<div class="tc-edit">
      <button class="nudge" data-nudge="${kind}" data-i="${i}" data-d="-0.1" aria-label="Menos 0,1 s" ${value == null ? 'disabled' : ''}>−</button>
      <input data-cell="${kind}" data-i="${i}" value="${value == null ? '' : fmtTime(value)}" placeholder="—" aria-label="${kind === 's' ? 'Início' : 'Fim'} da linha ${i + 1}">
      <button class="nudge" data-nudge="${kind}" data-i="${i}" data-d="0.1" aria-label="Mais 0,1 s" ${value == null ? 'disabled' : ''}>+</button></div>`;
  body.innerHTML = sync.lines.map((l, i) => {
    const s = i in sync.marks ? sync.marks[i] : null, e = i in sync.ends ? sync.ends[i] : null;
    const next = Object.entries(sync.marks).filter(([k]) => +k > i).map(([, v]) => v).sort((a, b) => a - b)[0];
    const dur = s == null ? null : (e ?? next ?? null);
    return `<tr data-row="${i}" class="${s != null ? 'marked' : ''}">
      <td class="n"><button class="row-pick" data-pick-line="${i}" aria-label="Remarcar a linha ${i + 1}">${s != null ? ic('check') : i + 1}</button></td>
      <td class="lyr" title="${esc(l)}"><button class="row-pick txt" data-pick-line="${i}">${esc(l)}</button></td>
      <td>${cell('s', i, s)}</td><td>${cell('e', i, e)}</td>
      <td class="dur num">${dur != null ? `${(dur - s).toFixed(1).replace('.', ',')} s${e == null ? '<small>até a próxima</small>' : ''}` : '—'}</td>
      <td class="act"><button class="btn sm icon ghost" data-listen="${i}" aria-label="Ouvir a linha ${i + 1}" data-tip="Ouvir esta linha" ${s == null ? 'disabled' : ''}>${ic('play')}</button></td></tr>`;
  }).join('');
  validateMarks();
}
// Mesmas regras do marks_from_rows do Python, para avisar antes de enviar.
function validateMarks() {
  const errs = [];
  $$('#marks-body tr').forEach(tr => tr.classList.remove('err'));
  const bad = row => document.querySelector(`#marks-body tr[data-row="${row}"]`)?.classList.add('err');
  const ordered = Object.entries(sync.marks).map(([k, v]) => [+k, v]).sort((a, b) => a[0] - b[0]);
  for (const [i, e] of Object.entries(sync.ends)) {
    if (!(i in sync.marks)) { errs.push(`A linha ${+i + 1} tem fim, mas não tem início.`); bad(i); }
    else if (e <= sync.marks[i]) { errs.push(`O fim da linha ${+i + 1} (${fmtTime(e)}) precisa ficar depois do início (${fmtTime(sync.marks[i])}).`); bad(i); }
  }
  for (let k = 1; k < ordered.length; k++) {
    const [i1, t1] = ordered[k - 1], [i2, t2] = ordered[k];
    if (t2 <= t1) { errs.push(`A linha ${i2 + 1} (${fmtTime(t2)}) não pode começar antes da linha ${i1 + 1} (${fmtTime(t1)}).`); bad(i2); }
    if (i1 in sync.ends && sync.ends[i1] > t2) { errs.push(`O fim da linha ${i1 + 1} passa do início da linha ${i2 + 1}.`); bad(i1); }
  }
  for (const [i, msg] of Object.entries(sync.errors)) { errs.push(msg); bad(i); }
  $('#marks-err').innerHTML = errs.length ? `<div class="callout danger">${ic('alert')}<div>${esc(errs[0])}${errs.length > 1 ? ` (+${errs.length - 1})` : ''}</div></div>` : '';
  return errs;
}

export { drawWave, listenLine, loadSync, markSyncStale, onSyncKey, onSyncKeyUp, player, refreshSync, renderFocus, renderSync, selectLine, sync, syncChanged, syncReadyError, undo, validateMarks };
