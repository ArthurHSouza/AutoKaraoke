/* One More Song: Eventos da página (cliques, teclas, campos), delegados por atributos data-*. */

import { $, $$, clamp, cleanLyrics, esc, fmtTime, parseTime, store } from './util.js';
import { S, THEMES_KEY, styleSnapshot } from './state.js';
import { PRESETS, getColor, normHex, openColor, openHelp, setColor, tip, toast } from './ui.js';
import { applyTheme, equalizeSteps, go, goBack, goNext, newSong, renderStepNav, setSyncMode } from './nav.js';
import { openLang, renderLyricsSummary, renderSource, rerenderDrop, takeFile } from './source.js';
import { PRESET_THEMES, RANGES, applyVideoTheme, moveTabInk, openFontMenu, optionsChanged, renderPanel, renderVTabs } from './panels.js';
import { previewFromTitle, renderStage } from './preview.js';
import { startJob, toggleFullscreen } from './job.js';
import { drawWave, listenLine, loadSync, markSyncStale, onSyncKey, onSyncKeyUp, player, refreshSync, renderFocus, selectLine, sync, syncChanged, undo, validateMarks } from './sync.js';
import { askClear, loadStorage } from './storage.js';

// ======================================================================
// Eventos
// ======================================================================
document.addEventListener('click', e => {
  const t = e.target.closest('button, [data-go], [data-theme-del]'); if (!t) return;
  if (t.dataset.themeDel !== undefined) {
    e.stopPropagation();
    const mine = store.json(THEMES_KEY, []); const [gone] = mine.splice(+t.dataset.themeDel, 1);
    store.set(THEMES_KEY, JSON.stringify(mine)); renderPanel('temas');
    if (gone) toast(`Tema “${esc(gone.name)}” apagado.`, 'ok');
    return;
  }
  if (t.dataset.help) { e.stopPropagation(); return openHelp(t); }
  if (t.dataset.go) return go(t.dataset.go);
  if (t.dataset.step) return go(t.dataset.step);
  if (t.dataset.syncmode) return setSyncMode(t.dataset.syncmode);
  if (t.dataset.syncView) {
    sync.view = t.dataset.syncView; store.set('ak-sync-view', sync.view);
    $('#focus').hidden = sync.view !== 'foco'; $('#lines').hidden = sync.view !== 'lista';
    $$('[data-sync-view]').forEach(b => { const on = b.dataset.syncView === sync.view; b.classList.toggle('on', on); b.setAttribute('aria-checked', on); });
    renderFocus(); refreshSync(); $('#sync-keys').focus({ preventScroll: true });
    return;
  }
  if (t.dataset.syncRate) {
    player.setRate(+t.dataset.syncRate);
    $$('[data-sync-rate]').forEach(b => { const on = +b.dataset.syncRate === sync.rate; b.classList.toggle('on', on); b.setAttribute('aria-checked', on); });
    $('#sync-keys').focus({ preventScroll: true });
    return;
  }
  if (t.dataset.pickLine !== undefined) return selectLine(+t.dataset.pickLine);
  if (t.dataset.listen !== undefined) return listenLine(+t.dataset.listen);
  if (t.dataset.nudge) {
    const i = +t.dataset.i, target = t.dataset.nudge === 's' ? sync.marks : sync.ends;
    if (!(i in target)) return;
    target[i] = Math.max(0, Math.round((target[i] + +t.dataset.d) * 100) / 100);
    delete sync.errors[i];
    syncChanged();
    document.querySelector(`[data-nudge="${t.dataset.nudge}"][data-i="${i}"][data-d="${t.dataset.d}"]`)?.focus();
    return;
  }
  if (t.dataset.themeSet) { S.theme = t.dataset.themeSet; applyTheme(); drawWave(); return; }
  if (t.dataset.mode) { S.mode = t.dataset.mode; renderSource(); renderPanel('fundo'); renderStage(); markSyncStale(); renderStepNav(); return; }
  if (t.dataset.remove) { S[t.dataset.remove] = null; rerenderDrop(t.dataset.remove); renderStage(); markSyncStale(); renderStepNav(); return; }
  if (t.dataset.pv) { S.pv = t.dataset.pv; renderStage(); return; }
  if (t.dataset.vtab) { const prev = S.vtab; S.vtab = t.dataset.vtab; store.set('ak-vtab', S.vtab); renderVTabs(prev); return; }
  if (t.dataset.clear) return askClear(t.dataset.clear);
  if (t.dataset.cpick) return openColor(t, t.dataset.cpick, t.dataset.label || 'Cor');
  if (t.dataset.toggle) {
    S.o[t.dataset.toggle] = !S.o[t.dataset.toggle];
    t.setAttribute('aria-checked', S.o[t.dataset.toggle]);
    if (t.dataset.toggle === 'outro') { S.pv = S.o.outro ? 'final' : 'letra'; renderPanel('abertura'); }
    if (t.dataset.toggle === 'pause_counter') S.pv = S.o.pause_counter ? 'pausa' : 'letra';
    optionsChanged();
    return;
  }
  if (t.dataset.val && t.closest('[data-seg]')) {
    const name = t.closest('[data-seg]').dataset.seg;
    S.o[name] = t.dataset.val;
    if (/^title_/.test(name)) { S.pv = 'abertura'; previewFromTitle(); }
    if (/^outro_/.test(name)) S.pv = 'final';
    optionsChanged();
    renderPanel(S.vtab);
    return;
  }
  if (t.dataset.gradRm !== undefined) {
    S.o.gradient_colors.splice(+t.dataset.gradRm, 1); optionsChanged(); renderPanel('fundo'); return;
  }
  if (t.dataset.themeApply) {
    const id = t.dataset.themeApply;
    const theme = id.startsWith('m') ? store.json(THEMES_KEY, [])[+id.slice(1)] : PRESET_THEMES.find(p => p.id === id);
    if (theme) { applyVideoTheme(theme); toast(`Tema “${esc(theme.name)}” aplicado.`, 'ok'); }
    return;
  }
  switch (t.id) {
    case 'start': go('musica'); break;
    case 'nav-next': goNext(); break;
    case 'stage-fs-btn': toggleFullscreen($('#stage-fs')); break;
    case 'nav-back': goBack(); break;
    case 'job-chip': go('video'); break;
    case 'st-back': go(S.prevView || 'inicio'); break;
    case 'new-song': newSong(); break;
    case 'job-retry': startJob(); break;
    case 'try-assisted':
      setSyncMode('assistida');
      go(cleanLyrics(S.lyrics).length ? 'marcar' : 'musica');
      break;
    case 'stale-reload': case 'sync-load-empty': loadSync(); break;
    case 'play': player.toggle(); $('#sync-keys')?.focus({ preventScroll: true }); break;
    case 'rw': player.seek(player.now() - 3); break;
    case 'ff': player.seek(player.now() + 3); break;
    case 'undo': undo(); break;
    case 'lyr-clear': S.lyrics = ''; $('#lyrics').value = ''; store.set('ak-lyrics', ''); renderLyricsSummary(); renderStage(); markSyncStale(); renderStepNav(); break;
    case 'lang': openLang(t); break;
    case 'font-btn': openFontMenu(t); break;
    case 'grad-add': S.o.gradient_colors.push(PRESETS[(S.o.gradient_colors.length * 5 + 6) % PRESETS.length]); optionsChanged(); renderPanel('fundo'); break;
    case 'st-refresh': loadStorage(); break;
    case 'theme-save': {
      const name = ($('#theme-name').value || '').trim();
      if (!name) { toast('Dê um nome ao tema antes de salvar.', 'error'); $('#theme-name').focus(); break; }
      const mine = store.json(THEMES_KEY, []);
      const o = styleSnapshot(); delete o.language; delete o.resolution;
      mine.push({ name, o });
      store.set(THEMES_KEY, JSON.stringify(mine));
      renderPanel('temas'); toast(`Tema “${esc(name)}” salvo.`, 'ok');
      break;
    }
  }
});
document.addEventListener('keydown', e => {
  const del = e.target.closest && e.target.closest('[data-theme-del]');
  if (del && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); del.click(); }
});
document.addEventListener('click', e => {
  const ln = e.target.closest('.ln, .fl[data-i]'); if (!ln) return;
  selectLine(+ln.dataset.i);
});
document.addEventListener('pointermove', e => {
  const tip = $('#scrub-tip'); if (!tip) return;
  const sc = e.target.closest && e.target.closest('#scrub');
  if (!sc || !player.dur) { tip.hidden = true; return; }
  const r = sc.getBoundingClientRect(), k = clamp((e.clientX - r.left) / r.width, 0, 1);
  tip.hidden = false; tip.style.left = (k * 100).toFixed(2) + '%'; tip.textContent = fmtTime(k * player.dur);
});
document.addEventListener('pointerdown', e => {
  const sc = e.target.closest('#scrub'); if (!sc || !player.dur) return;
  const r = sc.getBoundingClientRect();
  const seek = x => player.seek((x - r.left) / r.width * player.dur);
  seek(e.clientX);
  const mv = ev => seek(ev.clientX), up = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', up); };
  addEventListener('pointermove', mv); addEventListener('pointerup', up);
});
let lyricsTimer = 0;
document.addEventListener('input', e => {
  const t = e.target;
  if (t.dataset.hex) { const hex = normHex(t.value); if (hex) setColor(t.dataset.hex, hex); return; }
  if (t.dataset.range) {
    const name = t.dataset.range, v = +t.value, [min, max] = S.cfg.limits[name];
    S.o[name] = v;
    t.style.setProperty('--p', ((v - min) / (max - min) * 100).toFixed(1) + '%');
    const label = document.querySelector(`[data-val-of="${name}"]`); if (label) label.textContent = RANGES[name].fmt(v);
    optionsChanged();
    return;
  }
  switch (t.id) {
    case 'title': case 'artist':
      S.o[t.id] = t.value;
      optionsChanged();
      renderPanel('abertura');
      break;
    case 'lyrics':
      S.lyrics = t.value; renderLyricsSummary(); renderStage(); renderStepNav();
      clearTimeout(lyricsTimer); lyricsTimer = setTimeout(() => { store.set('ak-lyrics', S.lyrics); markSyncStale(); }, 400);
      break;
  }
});
document.addEventListener('change', e => {
  const t = e.target;
  if (t.dataset.file) { takeFile(t.dataset.file, t.files[0]); return; }
  if (t.dataset.hex) { t.value = getColor(t.dataset.hex); return; }
  if (t.dataset.range && ['font_size', 'shadow', 'line_box', 'background_type'].includes(t.dataset.range)) renderPanel(S.vtab);
  if (t.dataset.cell) {
    const i = +t.dataset.i, target = t.dataset.cell === 's' ? sync.marks : sync.ends;
    try {
      const v = parseTime(t.value);
      if (v !== null && v < 0) throw new Error(`Tempo negativo na linha ${i + 1}.`);
      delete sync.errors[i];
      if (v === null) delete target[i]; else target[i] = v;
      t.classList.remove('bad');
      if (v !== null) t.value = fmtTime(v);
    } catch (err) { sync.errors[i] = err.message; t.classList.add('bad'); validateMarks(); return; }
    syncChanged();
  }
});
['dragover', 'dragleave', 'drop'].forEach(type => document.addEventListener(type, e => {
  const d = e.target.closest && e.target.closest('[data-drop]'); if (!d) return;
  e.preventDefault();
  d.classList.toggle('over', type === 'dragover');
  if (type === 'drop') takeFile(d.dataset.drop, e.dataTransfer.files[0]);
}));
document.addEventListener('keydown', onSyncKey, true);
document.addEventListener('keyup', onSyncKeyUp, true);
addEventListener('hashchange', () => go(location.hash.slice(1)));
let resizeTimer = 0;
addEventListener('resize', () => { clearTimeout(resizeTimer); resizeTimer = setTimeout(() => { drawWave(); renderStage(); equalizeSteps(); moveTabInk(false); }, 120); });
