/* One More Song: Etapa Música e letra: envio do áudio e a letra. */

import { $, $$, cleanLyrics, esc, fmtBytes, fmtShort, ic, uploadFile } from './util.js';
import { S, langById, saveStyle } from './state.js';
import { openMenu, toast } from './ui.js';
import { renderStepNav, renderStepper } from './nav.js';
import { optionsChanged, renderPanel } from './panels.js';
import { renderStage } from './preview.js';
import { markSyncStale } from './sync.js';

// ======================================================================
// GERAR: áudio e letra
// ======================================================================
const DROP = {
  audio: { kind: 'audio', icon: 'music', title: 'Envie a música', sub: 'Arraste o arquivo aqui ou clique para escolher', accept: 'audio/*,.mp3,.wav,.flac,.m4a,.ogg' },
  vocals: { kind: 'audio', icon: 'voice', title: 'Vocal (só a voz)', sub: 'Usado só para sincronizar a letra', accept: 'audio/*,.mp3,.wav,.flac' },
  instrumental: { kind: 'audio', icon: 'music', title: 'Instrumental', sub: 'É o áudio que vai no vídeo', accept: 'audio/*,.mp3,.wav,.flac' },
  bgImage: { kind: 'image', icon: 'image', title: 'Envie uma imagem', sub: 'JPG, PNG ou WEBP; ela é recortada para 16:9', accept: 'image/*,.jpg,.jpeg,.png,.webp' },
  bgVideo: { kind: 'video', icon: 'video', title: 'Envie um vídeo', sub: 'MP4, MOV ou WEBM; ele se repete até o fim da música', accept: 'video/*,.mp4,.mov,.webm,.mkv' },
};
function dropHTML(key) {
  const d = DROP[key], file = S[key], busy = S.uploading[key];
  if (busy !== undefined) {
    return `<div class="drop busy"><span class="ico">${ic('upload')}</span><div class="tx"><b>${esc(busy.name)}</b><span class="num">Enviando… ${Math.round(busy.pct * 100)}%</span></div><span class="uprog" style="width:${(busy.pct * 100).toFixed(1)}%"></span></div>`;
  }
  if (file) {
    const meta = file.kind === 'image' ? `${file.width} × ${file.height}` : fmtShort(file.duration);
    const thumb = file.kind === 'image' ? `<img class="thumb" src="${file.url}" alt="">` : `<span class="ico">${ic(d.icon)}</span>`;
    return `<div class="drop has">${thumb}<div class="tx"><b>${esc(file.name)}</b><span class="num">${meta} · ${fmtBytes(file.size)}</span></div>
      <button class="btn sm ghost x" data-remove="${key}">${ic('x')}Trocar</button></div>`;
  }
  return `<label class="drop" data-drop="${key}"><input type="file" accept="${d.accept}" data-file="${key}" aria-label="${esc(d.title)}">
    <span class="ico">${ic('upload')}</span><div class="tx"><b>${esc(d.title)}</b><span>${esc(d.sub)}</span></div></label>`;
}
function renderSource() {
  $$('[data-mode]').forEach(b => { b.classList.toggle('on', b.dataset.mode === S.mode); b.setAttribute('aria-checked', b.dataset.mode === S.mode); });
  $('#src-mix').hidden = S.mode !== 'mix';
  $('#src-stems').hidden = S.mode !== 'stems';
  $('#src-mix').innerHTML = dropHTML('audio');
  $('#src-stems').innerHTML = dropHTML('vocals') + dropHTML('instrumental');
}
function rerenderDrop(key) {
  if (['audio', 'vocals', 'instrumental'].includes(key)) renderSource();
  else renderPanel('fundo');
}
async function takeFile(key, file) {
  if (!file) return;
  S.uploading[key] = { name: file.name, pct: 0 };
  rerenderDrop(key);
  try {
    const up = await uploadFile(DROP[key].kind, file, pct => {
      S.uploading[key].pct = pct;
      const bar = document.querySelector('.drop.busy .uprog'); if (bar) bar.style.width = (pct * 100).toFixed(1) + '%';
      const label = document.querySelector('.drop.busy .tx span'); if (label) label.textContent = `Enviando… ${Math.round(pct * 100)}%`;
    });
    S[key] = up;
    if (key === 'bgImage' || key === 'bgVideo') { S.o.background_type = key === 'bgImage' ? 'image' : 'video'; optionsChanged(); }
    markSyncStale();
  } catch (e) {
    toast(esc(e.message), 'error');
  } finally {
    delete S.uploading[key];
    rerenderDrop(key);
    renderStage(); renderStepNav(); renderStepper();
  }
}
function renderLyricsSummary() {
  const n = cleanLyrics(S.lyrics).length;
  $('#lyr-sum').textContent = S.syncMode === 'assistida'
    ? (n ? `${n} linhas para marcar` : 'Vazia · cole a letra para poder marcar as linhas')
    : (n ? `${n} linhas · cada palavra é encaixada na voz` : 'Vazia · a letra será transcrita automaticamente');
}
function renderLang() {
  const lang = langById(S.o.language || 'auto');
  $('#lang-v').textContent = lang.name;
  $('#lang-c').textContent = lang.code === 'auto' ? '' : lang.code.toUpperCase();
}
function openLang(btn) {
  const hints = { auto: 'Detecta pelo áudio', ja: 'Só com transcrição, sem letra colada', ko: 'Só com transcrição, sem letra colada' };
  openMenu(btn, {
    label: 'Idioma da letra', current: S.o.language || 'auto',
    items: S.cfg.languages.map((l, i) => ({ value: l.code, html: esc(l.name), hint: hints[l.code], code: l.code === 'auto' ? '' : l.code.toUpperCase(), sep: i === 1 })),
    onPick: code => {
      S.o.language = code; renderLang(); saveStyle();
      if ((code === 'ja' || code === 'ko') && cleanLyrics(S.lyrics).length) {
        toast('O alinhamento com letra colada só funciona com o alfabeto latino. Para japonês ou coreano, deixe a letra vazia e use a transcrição.', 'warn');
      }
    },
  });
}

export { dropHTML, openLang, renderLang, renderLyricsSummary, renderSource, rerenderDrop, takeFile };
