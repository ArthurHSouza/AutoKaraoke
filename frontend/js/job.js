/* One More Song: Geração do vídeo (fila no servidor), o card de progresso e o player do vídeo pronto. */

import { $, $$, api, esc, fmtBytes, fmtShort, fmtTime, ic, store } from './util.js';
import { S } from './state.js';
import { helpHTML, toast } from './ui.js';
import { go, renderStepNav, renderStepper, stepError, steps } from './nav.js';
import { optionsPayload, renderStage, sourcePayload } from './preview.js';
import { sync } from './sync.js';
import { loadStorage } from './storage.js';

// ======================================================================
// Geração
// ======================================================================
function sourceError() {
  if (S.mode === 'mix' && !S.audio) return 'Envie a música para continuar.';
  if (S.mode === 'stems' && (!S.vocals || !S.instrumental)) return 'Envie as duas faixas: o vocal e o instrumental.';
  if (S.mode === 'stems' && Math.abs(S.vocals.duration - S.instrumental.duration) > 0.5) {
    return `As faixas têm durações diferentes (${fmtShort(S.vocals.duration)} e ${fmtShort(S.instrumental.duration)}). Elas precisam começar e terminar juntas.`;
  }
  return null;
}
function backgroundError() {
  if (Object.keys(S.uploading).length) return 'Espere o envio dos arquivos terminar.';
  if (S.o.background_type === 'image' && !S.bgImage) return 'Escolha a imagem de fundo (aba Fundo) ou outro tipo de fundo.';
  if (S.o.background_type === 'video' && !S.bgVideo) return 'Escolha o vídeo de fundo (aba Fundo) ou outro tipo de fundo.';
  return null;
}
// Começa a geração com tudo o que foi escolhido nas etapas. Devolve true se o servidor aceitou.
async function startJob() {
  if (S.job && ['queued', 'running'].includes(S.job.state)) { toast('Já tem uma geração em andamento. Ela precisa terminar antes da próxima.', 'warn'); return false; }
  for (const s of steps()) {
    if (s === 'video') break;
    const err = stepError(s);
    if (err) { toast(esc(err), 'error'); go(s); return false; }
  }
  const assisted = S.syncMode === 'assistida', extra = {};
  if (assisted) {
    const rows = sync.lines.map((l, i) => [i + 1, i in sync.marks ? fmtTime(sync.marks[i]) : '', i in sync.ends ? fmtTime(sync.ends[i]) : '', l]);
    extra.sync = { rows, lines: sync.lines, source_key: sync.sourceKey };
  }
  try {
    const job = await api('/api/jobs', { method: 'POST', body: { ...sourcePayload(), lyrics: S.lyrics, options: optionsPayload(), ...extra } });
    S.job = { ...job, origin: assisted ? 'sync' : 'gerar', startedAt: Date.now() };
    renderedJobKey = '';
    renderJob(); pollJob();
    return true;
  } catch (e) { toast(esc(e.message), 'error'); return false; }
}
function pollJob() {
  clearTimeout(S.poll);
  if (!S.job || !['queued', 'running'].includes(S.job.state)) return;
  S.poll = setTimeout(async () => {
    try {
      const job = await api('/api/jobs/' + S.job.id);
      const was = S.job.state;
      S.job = { ...S.job, ...job };
      if (job.state === 'done' && was !== 'done') {
        toast(`Karaokê pronto: <b>${esc(job.result.video.name)}</b>`, 'ok');
        if (job.result.publish) { S.publishName = job.result.publish; store.set('ak-publish-name', S.publishName); }
        if (S.storage) loadStorage();
      }
      if (job.state === 'error' && was !== 'error') toast(esc(job.error), 'error');
      renderJob();
      if (job.state !== was) renderStepper();
    } catch (e) { /* servidor ocupado: tenta de novo */ }
    pollJob();
  }, 700);
}
const STAGE_NAMES = { separation: 'Separando a voz', lyrics: 'Sincronizando a letra', subtitles: 'Gerando a legenda', render: 'Gerando o vídeo' };
// [nome, início, fim] de cada etapa na barra de progresso; as faixas vêm do servidor (pipeline.STAGES).
const stages = () => Object.entries(S.cfg.layout.stages).map(([k, [from, to]]) => [STAGE_NAMES[k] || k, from, to]);
const jobRunning = () => !!S.job && ['queued', 'running'].includes(S.job.state);
function jobHeader() {
  const j = S.job;
  if (!j) return ['Vídeo', 'Nenhum vídeo gerado ainda.'];
  if (j.state === 'error') return ['A geração não terminou', 'Veja o motivo abaixo. Dá para ajustar e tentar de novo.'];
  if (j.state !== 'done') return ['Gerando o karaokê', 'Pode deixar esta tela aberta. Se sair dela, a geração continua e o andamento fica no topo.'];
  const r = j.result;
  let source = r.mode === 'alignment' ? 'letra colada, sincronizada com a voz' :
    `transcrição automática (${esc(r.language_name || r.language || '?')}${r.language_prob != null ? `, ${Math.round(r.language_prob * 100)}% de certeza` : ''})`;
  if (r.anchors) source += ` a partir de ${r.anchors} marcações` + (r.ends ? ` (${r.ends} com fim)` : '');
  return ['Pronto para cantar', `${r.lines} linhas · ${source}${r.provided_stems ? ' · faixas separadas enviadas por você' : ''} · gerado em ${r.seconds} s`];
}
function jobCardHTML() {
  const j = S.job;
  if (!j) return `<div class="empty">${ic('film')}<div>O vídeo aparece aqui depois que você clicar em <b>Gerar karaokê</b>.</div><button class="btn" data-go="visual">Ir para o visual</button></div>`;
  if (j.state === 'queued' || j.state === 'running') {
    const pct = Math.round((j.progress || 0) * 100);
    const elapsed = Math.round((Date.now() - (j.started ? j.started * 1000 : j.startedAt || Date.now())) / 1000);
    const list = stages().map(([label, from, to], i) => {
      const name = i === 0 && S.mode === 'stems' ? 'Preparando as faixas' : label;
      const cls = j.state === 'queued' ? '' : (j.progress >= to ? 'done' : j.progress >= from ? 'now' : '');
      return `<div class="step ${cls}"><span class="dot">${cls === 'done' ? ic('check') : ''}</span>${name}</div>`;
    }).join('');
    const sub = j.state === 'queued' ? (j.queue_position ? `Na fila: ${j.queue_position} na frente` : 'Começando…') : `${esc(j.label)} · ${fmtShort(elapsed)}`;
    return `<div class="big-progress">
        <div class="ch"><div class="grow"><span class="pct">${pct}%</span><p class="cs num">${sub}</p></div>
          <span class="badge b-info">${j.origin === 'sync' ? 'Com marcações' : 'Automático'}</span></div>
        <div class="bar"><i style="width:${pct}%"></i></div><div class="steps">${list}</div></div>
      <div class="result-actions"><button class="btn" data-go="visual">${ic('left')}Voltar ao visual</button></div>`;
  }
  if (j.state === 'error') {
    return `<div class="callout danger">${ic('alert')}<div style="white-space:pre-wrap;overflow-wrap:anywhere">${esc(j.error)}</div></div>
      <div class="result-actions"><button class="btn" data-go="visual">${ic('left')}Voltar ao visual</button><button class="btn primary" id="job-retry">${ic('refresh')}Tentar de novo</button></div>`;
  }
  const r = j.result;
  return `${playerHTML(r.video)}
    ${r.warning ? `<div class="callout warning">${ic('alert')}<div>${esc(r.warning)} <button class="link" id="try-assisted">Refazer com a sincronização assistida</button></div></div>` : ''}
    <div class="files">
      <div class="file">${ic('film')}<span class="nm">${esc(r.video.name)}</span><span class="sz">${fmtBytes(r.video.size)}</span><a class="btn sm" href="${r.video.download_url}" download>${ic('download')}Baixar</a></div>
      <div class="file">${ic('text')}<span class="nm">${esc(r.subtitles.name)}</span><span class="sz">${fmtBytes(r.subtitles.size)}</span><a class="btn sm" href="${r.subtitles.download_url}" download>${ic('download')}Baixar</a></div>
    </div>
    <div class="files-h">Arquivos ${helpHTML('arquivos')}</div>
    <div class="result-actions"><button class="btn lg" data-go="visual">${ic('palette')}Ajustar o visual e gerar de novo</button>
      <span class="ra-right"><button class="btn lg" id="new-song">${ic('mic')}Karaokêtizar outra música</button>
      ${r.publish ? `<button class="btn lg primary" data-go="publicar">${ic('send')}Publicar no YouTube</button>` : ''}</span></div>`;
}
// ======================================================================
// Player do vídeo pronto (controles próprios) e tela cheia
// ======================================================================
const playerHTML = v => `<div class="vp" id="vp" tabindex="0" aria-label="Vídeo do karaokê. Espaço toca ou pausa, F abre em tela cheia.">
    <video class="vp-v" preload="metadata" playsinline src="${v.url}"${v.poster ? ` poster="${v.poster}"` : ''}></video>
    <button class="vp-big" data-vp="toggle" aria-label="Tocar">${ic('play')}</button>
    <div class="vp-bar">
      <button class="vp-b pp" data-vp="toggle" aria-label="Tocar" data-tip="Tocar / pausar" data-key="Espaço">${ic('play')}</button>
      <span class="vp-t"><span class="vp-cur">0:00</span> / <span class="vp-dur">0:00</span></span>
      <input type="range" class="vp-seek" min="0" max="1000" step="1" value="0" aria-label="Posição no vídeo" style="--p:0%">
      <button class="vp-b" data-vp="mute" aria-label="Tirar o som" data-tip="Som" data-key="M">${ic('volume')}</button>
      <input type="range" class="vp-vol" min="0" max="1" step="0.05" value="1" aria-label="Volume" style="--p:100%">
      <button class="vp-b" data-vp="fs" aria-label="Tela cheia" data-tip="Tela cheia" data-key="F">${ic('expand')}</button>
    </div></div>`;
function bindPlayer(root) {
  const v = root.querySelector('video'), seek = root.querySelector('.vp-seek'), vol = root.querySelector('.vp-vol');
  let idle = 0;
  const wake = () => { root.classList.remove('idle'); clearTimeout(idle); if (!v.paused) idle = setTimeout(() => root.classList.add('idle'), 2200); };
  const paint = () => {
    const p = v.duration ? v.currentTime / v.duration : 0;
    seek.value = Math.round(p * 1000); seek.style.setProperty('--p', (p * 100).toFixed(2) + '%');
    root.querySelector('.vp-cur').textContent = fmtShort(v.currentTime);
    root.querySelector('.vp-dur').textContent = fmtShort(v.duration || 0);
  };
  const sync = () => {
    const playing = !v.paused;
    root.classList.toggle('playing', playing);
    root.querySelectorAll('[data-vp="toggle"]').forEach(b => { b.innerHTML = ic(playing ? 'pause' : 'play'); b.setAttribute('aria-label', playing ? 'Pausar' : 'Tocar'); });
    const muted = v.muted || v.volume === 0, mb = root.querySelector('[data-vp="mute"]');
    mb.innerHTML = ic(muted ? 'mute' : 'volume'); mb.setAttribute('aria-label', muted ? 'Ligar o som' : 'Tirar o som');
    vol.value = v.muted ? 0 : v.volume; vol.style.setProperty('--p', (vol.value * 100) + '%');
    wake();
  };
  const toggle = () => { if (v.paused) v.play().catch(() => toast('Não consegui tocar o vídeo.', 'error')); else v.pause(); };
  ['play', 'pause', 'volumechange'].forEach(t => v.addEventListener(t, sync));
  ['timeupdate', 'loadedmetadata', 'seeked'].forEach(t => v.addEventListener(t, paint));
  v.addEventListener('ended', () => { root.classList.remove('idle'); sync(); });
  v.addEventListener('click', toggle);
  v.addEventListener('dblclick', () => toggleFullscreen(root));
  seek.addEventListener('input', () => { if (v.duration) v.currentTime = seek.value / 1000 * v.duration; paint(); });
  vol.addEventListener('input', () => { v.volume = +vol.value; v.muted = v.volume === 0; });
  root.addEventListener('click', e => {
    const b = e.target.closest('[data-vp]'); if (!b) return;
    if (b.dataset.vp === 'toggle') toggle();
    if (b.dataset.vp === 'mute') { v.muted = !v.muted; if (!v.muted && v.volume === 0) v.volume = 1; }
    if (b.dataset.vp === 'fs') toggleFullscreen(root);
  });
  root.addEventListener('pointermove', wake);
  root.addEventListener('keydown', e => {
    if (e.target.matches('input')) return;
    const k = e.key.toLowerCase();
    if (k === ' ' || k === 'k') toggle();
    else if (k === 'f') toggleFullscreen(root);
    else if (k === 'm') v.muted = !v.muted;
    else if (k === 'arrowleft') v.currentTime = Math.max(0, v.currentTime - 5);
    else if (k === 'arrowright') v.currentTime = Math.min(v.duration || 0, v.currentTime + 5);
    else return;
    e.preventDefault(); wake();
  });
  sync(); paint();
}
// Tela cheia do player ou da prévia. O navegador pode recusar (ex.: dentro de um iframe sem permissão).
function toggleFullscreen(el) {
  if (document.fullscreenElement) { document.exitFullscreen?.(); return; }
  const req = el.requestFullscreen || el.webkitRequestFullscreen;
  if (!req) { toast('Este navegador não abre a tela cheia aqui.', 'info'); return; }
  Promise.resolve(req.call(el)).catch(() => toast('Este navegador não abre a tela cheia aqui.', 'info'));
}
document.addEventListener('fullscreenchange', () => {
  const fs = document.fullscreenElement;
  $$('[data-vp="fs"], #stage-fs-btn').forEach(b => {
    const on = !!fs && fs.contains(b);
    b.innerHTML = ic(on ? 'shrink' : 'expand'); b.setAttribute('aria-label', on ? 'Sair da tela cheia' : 'Tela cheia');
  });
  if (S.view === 'visual') renderStage();   // a letra da prévia é medida de novo no tamanho novo
});
let renderedJobKey = '';
function renderJob() {
  const j = S.job, running = jobRunning(), pct = Math.round(((j && j.progress) || 0) * 100);
  // O cartão com o vídeo pronto só é redesenhado quando muda (para não reiniciar o player).
  const key = j ? `${j.id}|${j.state}|${running ? pct + j.label + j.queue_position + Math.floor(Date.now() / 1000) : ''}` : 'none';
  if (key !== renderedJobKey) {
    renderedJobKey = key;
    $('#result').innerHTML = jobCardHTML();
    if ($('#vp')) bindPlayer($('#vp'));
    const [h, p] = jobHeader();
    $('#video-h').textContent = h; $('#video-p').innerHTML = p;
  }
  // Andamento no topo, para quem saiu da tela do vídeo.
  const chip = $('#job-chip');
  chip.hidden = !j || S.view === 'video';
  chip.className = 'job-chip' + (j && j.state === 'done' ? ' done' : j && j.state === 'error' ? ' error' : '');
  if (running) chip.innerHTML = `<span class="fill" style="width:${pct}%"></span>${ic('refresh', 'ic spin')}<span><span class="lbl-long">Gerando · </span>${pct}%</span>`;
  else if (j && j.state === 'done') chip.innerHTML = `${ic('check')}<span>Vídeo pronto</span>`;
  else if (j && j.state === 'error') chip.innerHTML = `${ic('alert')}<span>A geração falhou</span>`;
  // Tela inicial: atalho para o último vídeo.
  $('#home-last').innerHTML = !j ? '' : running
    ? `<div class="last">${ic('refresh', 'ic spin')}<span class="nm">Gerando um karaokê · ${pct}%</span><button class="btn sm" data-go="video">Acompanhar</button></div>`
    : j.state === 'done' ? `<div class="last">${ic('film')}<span class="nm">Último vídeo: ${esc(j.result.video.name)}</span><button class="btn sm" data-go="video">Ver</button></div>` : '';
  if (S.view === 'visual') renderStepNav();
}

export { backgroundError, pollJob, renderJob, sourceError, startJob, toggleFullscreen };
