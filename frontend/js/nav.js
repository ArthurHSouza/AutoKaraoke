/* One More Song: Etapas do fluxo, navegação entre telas e tema claro/escuro. */

import { $, $$, cleanLyrics, esc, ic, reducedMotion, store } from './util.js';
import { S } from './state.js';
import { toast } from './ui.js';
import { renderLyricsSummary, renderSource } from './source.js';
import { renderVTabs } from './panels.js';
import { renderContrast, renderStage, startPreviewLoop } from './preview.js';
import { backgroundError, renderJob, sourceError, startJob } from './job.js';
import { loadPublish } from './publish.js';
import { loadSync, player, renderSync, sync, syncReadyError } from './sync.js';
import { loadStorage } from './storage.js';

// ======================================================================
// Navegação e tema da interface
// ======================================================================
// Telas na ordem do fluxo. "marcar" só existe na sincronização assistida.
const ORDER = ['inicio', 'musica', 'marcar', 'visual', 'video', 'publicar', 'armazenamento'];
const STEP_LABELS = { musica: 'Música e letra', marcar: 'Marcar linhas', visual: 'Visual', video: 'Vídeo', publicar: 'Publicar' };
const steps = () => S.syncMode === 'assistida' ? ['musica', 'marcar', 'visual', 'video', 'publicar'] : ['musica', 'visual', 'video', 'publicar'];
const isStep = v => steps().includes(v);

// O que impede de sair de cada etapa (null = pode seguir).
function stepError(step) {
  if (step === 'musica') {
    if (Object.keys(S.uploading).length) return 'Espere o envio dos arquivos terminar.';
    const err = sourceError(); if (err) return err;
    if (S.syncMode === 'assistida' && !cleanLyrics(S.lyrics).length) return 'Cole a letra: na sincronização assistida é ela que você marca.';
    return null;
  }
  if (step === 'marcar') return syncReadyError();
  if (step === 'visual') return backgroundError();
  return null;
}
// Primeira etapa anterior a "view" que ainda não está pronta (para não pular etapas).
function blockedBy(view) {
  if (view === 'video') return S.job ? null : { view: 'visual', msg: 'Gere o vídeo primeiro.' };
  if (view === 'publicar') return S.publishName ? null : { view: S.job ? 'video' : 'visual', msg: 'Gere o vídeo primeiro.' };
  if (!isStep(view)) return null;
  for (const s of steps()) {
    if (s === view) return null;
    const msg = stepError(s); if (msg) return { view: s, msg };
  }
  return null;
}
function go(view, opts = {}) {
  if (!ORDER.includes(view) || (view === 'marcar' && S.syncMode !== 'assistida')) view = 'inicio';
  const block = blockedBy(view);
  if (block) { if (!opts.silent) toast(esc(block.msg), 'error'); view = block.view; }
  if (view === S.view) return;
  const from = S.view;
  const dir = !from ? 'none' : from === 'inicio' && view !== 'armazenamento' ? 'zoom' : view === 'inicio' ? 'home'
    : ORDER.indexOf(view) < ORDER.indexOf(from) ? 'back' : 'fwd';
  const swap = () => {
    if (from === 'marcar') player.pause();
    if (from && from !== 'armazenamento') S.prevView = from;
    S.view = view;
    document.documentElement.dataset.view = view;
    ORDER.forEach(v => { $('#view-' + v).hidden = v !== view; });
    if (location.hash.slice(1) !== view) history.replaceState(null, '', '#' + view);
    if (view === 'marcar') { if (!sync.loaded && !sync.loading) loadSync(); else renderSync(); }
    if (view === 'armazenamento') loadStorage();
    if (view === 'publicar') loadPublish();
    if (view === 'visual') { renderVTabs(); renderStage(); renderContrast(); startPreviewLoop(); }
    renderStepper(); renderStepNav(); renderJob();
    window.scrollTo(0, 0);
  };
  if (dir === 'none' || opts.instant || reducedMotion()) return swap();
  const root = document.documentElement;
  if (document.startViewTransition) {
    root.dataset.dir = dir;
    document.startViewTransition(swap).finished.finally(() => { delete root.dataset.dir; });
  } else {
    swap();
    const el = $('#view-' + view), cls = 'enter-' + (dir === 'back' ? 'back' : dir === 'fwd' ? 'fwd' : 'zoom');
    el.classList.remove('enter-fwd', 'enter-back', 'enter-zoom'); void el.offsetWidth; el.classList.add(cls);
  }
}
function renderStepper() {
  const nav = $('#stepper'), list = steps(), cur = list.indexOf(S.view);
  nav.hidden = cur < 0;
  if (cur < 0) return;
  nav.innerHTML = list.map((s, i) => {
    const done = i < cur || (s === 'video' && S.job?.state === 'done');
    const state = i === cur ? 'now' : done ? 'done' : '';
    const reachable = i !== cur && !blockedBy(s) && (s !== 'video' || S.job) && (s !== 'publicar' || S.publishName);
    return `${i ? `<span class="stp-line ${i <= cur ? 'done' : ''}"><i></i></span>` : ''}<button class="stp ${state}" data-step="${s}" ${reachable || i === cur ? '' : 'disabled'} ${i === cur ? 'aria-current="step"' : ''}>
      <span class="n">${done && i !== cur ? ic('check') : i + 1}</span><span class="lb">${STEP_LABELS[s]}</span></button>`;
  }).join('');
  equalizeSteps();
}
// Todos os botões das etapas com a largura do maior (só quando os nomes aparecem todos).
function equalizeSteps() {
  const btns = $$('#stepper .stp');
  btns.forEach(b => { b.style.width = ''; });
  if (!btns.length || btns.some(b => getComputedStyle(b.querySelector('.lb')).display === 'none')) return;
  const w = Math.ceil(Math.max(...btns.map(b => b.getBoundingClientRect().width)));
  btns.forEach(b => { b.style.width = w + 'px'; });
}
function renderStepNav() {
  const bar = $('#stepnav'), list = steps(), i = list.indexOf(S.view);
  bar.hidden = i < 0 || S.view === 'video' || S.view === 'publicar';
  if (bar.hidden) return;
  bar.classList.toggle('narrow', S.view === 'musica');
  const prev = i > 0 ? list[i - 1] : 'inicio';
  $('#nav-back-t').textContent = prev === 'inicio' ? 'Início' : STEP_LABELS[prev];
  const next = $('#nav-next');

  if (S.view === 'visual') {
    const running = S.job && ['queued', 'running'].includes(S.job.state);
    next.classList.add('go');
    next.disabled = !!running;
    next.innerHTML = `${ic('wand')}Gerar karaokê`;
  } else {
    next.classList.remove('go'); next.disabled = false;
    next.innerHTML = `${list[i + 1] === 'marcar' ? 'Marcar as linhas' : 'Escolher o visual'}${ic('arrow')}`;

  }
}
async function goNext() {
  const list = steps(), i = list.indexOf(S.view);
  const err = stepError(S.view);
  if (err) { toast(esc(err), 'error'); return; }
  if (S.view === 'visual') { if (await startJob()) go('video'); return; }
  go(list[i + 1]);
}
function goBack() {
  const list = steps(), i = list.indexOf(S.view);
  go(i > 0 ? list[i - 1] : 'inicio');
}
function setSyncMode(mode) {
  S.syncMode = mode; store.set('ak-syncmode', mode);
  renderSyncMode(); renderStepper(); renderStepNav();
}
function renderSyncMode() {
  const assisted = S.syncMode === 'assistida';
  $$('[data-syncmode]').forEach(b => { const on = b.dataset.syncmode === S.syncMode; b.classList.toggle('on', on); b.setAttribute('aria-checked', on); });
  const need = $('#lyr-need');
  need.textContent = assisted ? 'Obrigatória' : 'Opcional';
  need.className = 'badge ' + (assisted ? 'b-warning' : 'b-neutral');
  $('#lyrics').placeholder = assisted
    ? 'Cole a letra aqui. Cada linha da letra vira uma linha no vídeo, e você marca o começo de cada uma.'
    : 'Cole a letra aqui para sincronizá-la com a música.\nDeixe vazio para transcrever automaticamente.';
  renderLyricsSummary();
}
function newSong() {
  player.pause();
  S.audio = S.vocals = S.instrumental = null;
  S.lyrics = ''; $('#lyrics').value = ''; store.set('ak-lyrics', '');
  S.o.title = S.o.artist = ''; $('#title').value = ''; $('#artist').value = '';
  Object.assign(sync, { loaded: false, loading: false, lines: [], marks: {}, ends: {}, current: 0, hold: null, errors: {} });
  renderSource(); renderLyricsSummary();
  go('musica');
}
function applyTheme() {
  const r = document.documentElement;
  if (S.theme === 'system') r.removeAttribute('data-theme'); else r.setAttribute('data-theme', S.theme);
  $$('[data-theme-set]').forEach(b => b.classList.toggle('on', b.dataset.themeSet === S.theme));
  store.set('ak-theme', S.theme);
}

export { applyTheme, equalizeSteps, go, goBack, goNext, newSong, renderStepNav, renderStepper, renderSyncMode, setSyncMode, stepError, steps };
