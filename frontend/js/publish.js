/* One More Song: Etapa Publicar: thumbnail, textos e envio ao YouTube. */

import { $, api, esc, hydrateIcons, ic, store } from './util.js';
import { S } from './state.js';
import { confirmDialog, toast } from './ui.js';

// ======================================================================
// PUBLICAR NO YOUTUBE
// ======================================================================
const THUMB_STYLES = [['palco', 'Palco', 'Holofote e título pintado pela metade'], ['capa', 'Capa', 'Capa do álbum inclinada'],
  ['neon', 'Letreiro neon', 'Neon rosa e azul'], ['faixa', 'Faixa amarela', 'Faixa fixa com o logo']];
const PRIVACY = [['private', 'Privado'], ['unlisted', 'Não listado'], ['public', 'Público']];
const pubUrl = (suffix = '') => '/api/publish/' + encodeURIComponent(S.publishName) + suffix;
let pubTimer = null, pubJob = null, pubPending = {};
async function loadPublish() {
  const box = $('#pub');
  if (!S.pub || S.pub.state.video !== S.publishName) box.innerHTML = `<div class="card pub-loading">${ic('refresh', 'ic spin')}Preparando a thumbnail…</div>`;
  try {
    S.pub = await api(pubUrl());
    const saved = store.get('ak-thumb-style');
    const st = S.pub.state;
    if (!st.youtube_id && st.song && st.artist && saved && saved !== st.style && THUMB_STYLES.some(([k]) => k === saved)
        && (saved !== 'capa' || st.cover)) return savePublish({ style: saved }, true);
    renderPublish();
  } catch (e) {
    box.innerHTML = `<div class="card"><div class="callout danger">${ic('alert')}<div>${esc(e.message)}</div></div>
      <div class="result-actions"><button class="btn" data-go="video">${ic('left')}Voltar ao vídeo</button></div></div>`;
  }
}
// Manda as mudanças; full=true redesenha a tela toda (troca de estilo, capa), senão só o que depende do servidor.
async function savePublish(changes, full = false) {
  const st = S.pub.state;
  try {
    S.pub = await api(pubUrl(), { method: 'POST', body: { song: st.song, artist: st.artist, style: st.style, ...changes } });
    if (changes.style) store.set('ak-thumb-style', changes.style);
    full || !$('#pub-thumb') ? renderPublish() : refreshPublish();
  } catch (e) { toast(esc(e.message), 'error'); $('#pub-thumb') ? refreshPublish() : renderPublish(); }
}
// Junta as mudanças que ainda não foram enviadas (de campos diferentes) e manda tudo de uma vez.
function queueSave(changes, ms = 450) {
  Object.assign(pubPending, changes);
  clearTimeout(pubTimer);
  pubTimer = setTimeout(() => { const all = pubPending; pubPending = {}; savePublish(all); }, ms);
}
function pubFieldHTML(key, label, kind) {
  const t = S.pub.texts, value = key === 'tags' ? t.tags.join(', ') : t[key];
  const input = kind === 'area' ? `<textarea class="textarea pub-desc" id="pub-${key}" spellcheck="false">${esc(value)}</textarea>`
    : `<input class="input" id="pub-${key}" value="${esc(value)}" autocomplete="off" ${key === 'title' ? 'maxlength="100"' : ''}>`;
  return `<div class="field pub-field"><div class="pf-h"><label class="lbl" for="pub-${key}">${label}</label>
      ${key === 'title' ? `<span class="pf-count" id="pub-title-count"></span>` : ''}
      <button class="btn sm ghost" data-pub-reset="${key}" ${t[key + '_default'] ? 'hidden' : ''}>${ic('undo')}Voltar ao padrão</button>
      <button class="btn sm" data-pub-copy="${key}">${ic('copy')}Copiar</button></div>${input}</div>`;
}
function renderPublish() {
  const p = S.pub, st = p.state;
  $('#pub').innerHTML = `<div class="pub-grid">
    <div class="pub-main">
      <div class="card"><div class="ch"><div class="grow"><h2 class="ct">${ic('music')}Música e banda</h2>
        <p class="cs">Usados na thumbnail, no título, na descrição e nas tags. Mudar aqui não muda o vídeo.</p></div></div>
        <div class="pub-two">
          <div class="field"><label class="lbl" for="pub-song">Música</label><input class="input ${st.song ? '' : 'invalid'}" id="pub-song" value="${esc(st.song)}" maxlength="80" autocomplete="off"></div>
          <div class="field"><label class="lbl" for="pub-artist">Banda ou artista</label><input class="input ${st.artist ? '' : 'invalid'}" id="pub-artist" value="${esc(st.artist)}" maxlength="80" autocomplete="off"></div>
        </div></div>
      <div class="card"><div class="ch"><div class="grow"><h2 class="ct">${ic('image')}Estilo da thumbnail</h2></div></div>
        <div class="pub-styles">${THUMB_STYLES.map(([k, name, desc]) => {
          const off = k === 'capa' && !st.cover;
          return `<button class="pub-style ${st.style === k ? 'on' : ''}" data-pub-style="${k}" ${off ? 'disabled' : ''} aria-pressed="${st.style === k}">
            <b>${name}</b><span>${off ? 'Envie a capa abaixo para usar' : desc}</span></button>`; }).join('')}</div>
        <div class="pub-cover">${p.cover_url ? `<img src="${p.cover_url}" alt="Capa">` : `<span class="pc-empty">${ic('image')}</span>`}
          <div class="grow"><b>Capa do álbum</b><span>${st.cover ? 'Usada no estilo Capa.' : 'Não veio no MP3. Envie uma imagem (JPG, PNG ou WebP); ela é cortada em quadrado.'}</span></div>
          <label class="btn sm">${ic('upload')}${st.cover ? 'Trocar' : 'Enviar capa'}<input type="file" id="pub-cover" accept=".jpg,.jpeg,.png,.webp" hidden></label></div>
      </div>
      <div class="card"><div class="ch"><div class="grow"><h2 class="ct">${ic('text')}Textos do YouTube</h2>
        <p class="cs">A descrição vem em português e inglês, com o aviso de direitos autorais.</p></div></div>
        ${pubFieldHTML('title', 'Título')}${pubFieldHTML('description', 'Descrição', 'area')}${pubFieldHTML('tags', 'Tags (separadas por vírgula)')}
      </div>
      <div class="card"><div class="ch"><div class="grow"><h2 class="ct">${ic('upload')}Subir à mão</h2>
        <p class="cs">Baixe os dois arquivos, abra o YouTube e cole os textos com os botões Copiar.</p></div></div>
        <div class="pub-manual">
          <a class="btn" href="${p.video_url}?download=1" download>${ic('download')}Baixar o vídeo</a>
          <a class="btn" id="pub-thumb-dl" href="${p.thumb_url ? p.thumb_url.split('?')[0] + '?download=1' : '#'}" download>${ic('download')}Baixar a thumbnail</a>
          <a class="btn primary" href="https://www.youtube.com/upload" target="_blank" rel="noopener">${ic('external')}Abrir o YouTube</a>
        </div></div>
      <div class="card" id="pub-direct"></div>
    </div>
    <aside class="pub-side" aria-label="Prévia da thumbnail">
      <div class="card"><div class="ch"><div class="grow"><h2 class="ct">${ic('eye')}Thumbnail</h2><p class="cs">É esta imagem que vai para o YouTube (1280×720).</p></div></div>
        <div class="pub-thumb">${p.thumb_url ? '' : `<span class="pt-empty">Preencha a música e a banda para gerar a thumbnail.</span>`}<img id="pub-thumb" alt="Thumbnail do vídeo" ${p.thumb_url ? '' : 'hidden'}></div>
        <div class="pub-mini"><img id="pub-mini" alt=""><span>Assim ela aparece na lista de vídeos (168 px).</span></div>
        <div id="pub-warn"></div></div>
    </aside></div>`;
  hydrateIcons($('#pub'));
  refreshPublish();
}
// Atualiza o que muda depois de salvar sem redesenhar a tela (para não perder o foco de quem digita).
function refreshPublish() {
  const p = S.pub; if (!p || !$('#pub-thumb')) return;
  for (const img of [$('#pub-thumb'), $('#pub-mini')]) if (p.thumb_url && img.getAttribute('src') !== p.thumb_url) { img.src = p.thumb_url; img.hidden = false; }
  if (p.thumb_url) $('.pub-thumb .pt-empty')?.remove();
  $('#pub-warn').innerHTML = p.warnings.length ? `<div class="callout warning">${ic('alert')}<div>${p.warnings.map(esc).join('<br>')}</div></div>` : '';
  if (p.thumb_url) $('#pub-thumb-dl').href = p.thumb_url.split('?')[0] + '?download=1';
  for (const key of ['title', 'description', 'tags']) {
    const el = $('#pub-' + key), value = key === 'tags' ? p.texts.tags.join(', ') : p.texts[key];
    if (el && document.activeElement !== el && el.value !== value) el.value = value;
    const reset = document.querySelector(`[data-pub-reset="${key}"]`); if (reset) reset.hidden = p.texts[key + '_default'];
  }
  const n = $('#pub-title').value.length;
  $('#pub-title-count').textContent = `${n}/100`;
  $('#pub-title-count').classList.toggle('over', n > 100);
  renderDirect();
}
function renderDirect() {
  const p = S.pub, yt = p.youtube, box = $('#pub-direct'), sent = p.state.youtube_id;
  const head = `<div class="ch"><div class="grow"><h2 class="ct">${ic('send')}Envio direto</h2></div></div>`;
  const running = pubJob && ['queued', 'running'].includes(pubJob.state);
  let body;
  if (!yt.enabled) {
    body = `<p class="pub-note">O Google só libera o envio direto depois de aprovar a auditoria do projeto. Até lá, suba à mão: vídeos enviados pela API ficariam travados como privados.</p>
      ${yt.audited && !yt.has_secret ? `<div class="callout warning">${ic('alert')}<div>Falta a credencial do Google (client_secret*.json) na pasta <b>credenciais/</b> do projeto.</div></div>` : ''}
      <label class="pub-check"><input type="checkbox" id="pub-audited" ${yt.audited ? 'checked' : ''}> O projeto já foi aprovado na auditoria</label>`;
  } else if (!yt.connected) {
    body = `<p class="pub-note">Conecte a conta do canal. O navegador abre a tela do Google; autorize e volte para cá.</p>
      <div class="pub-row"><button class="btn primary" id="pub-connect">${ic('external')}Conectar ao YouTube</button>
      <label class="pub-check"><input type="checkbox" id="pub-audited" checked> Envio direto ligado</label></div>`;
  } else {
    const done = pubJob && pubJob.state === 'done' ? pubJob.result : null;
    body = `<div class="pub-row"><span class="badge b-positive">${ic('check')}Conectado ao YouTube</span>
        <div class="seg" id="pub-privacy">${PRIVACY.map(([k, l]) => `<button data-pub-privacy="${k}" class="${(S.pubPrivacy || 'private') === k ? 'on' : ''}">${l}</button>`).join('')}</div></div>
      ${running ? `<div class="bar"><i style="width:${Math.round((pubJob.progress || 0) * 100)}%"></i></div><p class="pub-note">${esc(pubJob.label || 'Enviando…')}</p>`
        : `<div class="pub-row"><button class="btn primary" id="pub-send">${ic('send')}${sent ? 'Enviar de novo' : 'Enviar ao YouTube'}</button>
          <label class="pub-check"><input type="checkbox" id="pub-audited" checked> Envio direto ligado</label></div>`}
      ${pubJob && pubJob.state === 'error' ? `<div class="callout danger">${ic('alert')}<div>${esc(pubJob.error)}</div></div>` : ''}
      ${done && !done.thumb_ok ? `<div class="callout warning">${ic('alert')}<div>${esc(done.thumb_error)}</div></div>` : ''}
      ${sent ? `<div class="callout info">${ic('check')}<div>Enviado: <a href="https://youtu.be/${esc(sent)}" target="_blank" rel="noopener">youtu.be/${esc(sent)}</a> ·
        <a href="https://studio.youtube.com/video/${esc(sent)}/edit" target="_blank" rel="noopener">abrir no Studio</a></div></div>` : ''}`;
  }
  box.innerHTML = head + body;
}
async function sendDirect(again = false) {
  try {
    pubJob = await api(pubUrl('/upload'), { method: 'POST', body: { privacy: S.pubPrivacy || 'private', again } });
    renderDirect(); pollPublishJob();
  } catch (e) { toast(esc(e.message), 'error'); }
}
function pollPublishJob() {
  if (!pubJob || !['queued', 'running'].includes(pubJob.state)) return;
  setTimeout(async () => {
    try {
      pubJob = await api('/api/jobs/' + pubJob.id);
      if (pubJob.state === 'done') { toast('Vídeo enviado ao YouTube.', 'ok'); S.pub = await api(pubUrl()); refreshPublish(); return; }
      if (pubJob.state === 'error') toast(esc(pubJob.error), 'error');
      renderDirect();
    } catch (e) { /* tenta de novo */ }
    pollPublishJob();
  }, 800);
}
async function copyText(text) {
  try { await navigator.clipboard.writeText(text); }
  catch (e) {
    const ta = document.createElement('textarea'); ta.value = text; document.body.appendChild(ta); ta.select();
    document.execCommand('copy'); ta.remove();
  }
  toast('Copiado.', 'ok');
}
const tagsFrom = txt => txt.split(',').map(t => t.trim()).filter(Boolean);
$('#view-publicar').addEventListener('input', e => {
  const id = e.target.id;
  if (id === 'pub-song' || id === 'pub-artist') {
    S.pub.state[id === 'pub-song' ? 'song' : 'artist'] = e.target.value;
    e.target.classList.toggle('invalid', !e.target.value.trim());
    if (!S.pub.state.song.trim() || !S.pub.state.artist.trim()) return;   // espera os dois para desenhar
    queueSave({ song: S.pub.state.song, artist: S.pub.state.artist });
  } else if (id === 'pub-title') {
    $('#pub-title-count').textContent = `${e.target.value.length}/100`;
    queueSave({ title: e.target.value }, 600);
  } else if (id === 'pub-description') queueSave({ description: e.target.value }, 700);
  else if (id === 'pub-tags') queueSave({ tags: tagsFrom(e.target.value) }, 700);
});
$('#view-publicar').addEventListener('change', async e => {
  if (e.target.id === 'pub-audited') {
    try { S.pub.youtube = await api('/api/youtube/settings', { method: 'POST', body: { audited: e.target.checked } }); renderDirect(); }
    catch (err) { toast(esc(err.message), 'error'); }
  }
  if (e.target.id === 'pub-cover' && e.target.files[0]) {
    const form = new FormData(); form.append('file', e.target.files[0]);
    try {
      const res = await fetch(pubUrl('/cover'), { method: 'POST', body: form });
      let data = null; try { data = await res.json(); } catch (err) { /* resposta sem JSON */ }
      if (!res.ok || !data) throw new Error((data && data.detail) || 'Não consegui enviar a capa.');
      S.pub = data;
      if (S.pub.state.style !== 'capa') return savePublish({ style: 'capa' }, true);
      renderPublish();
    } catch (err) { toast(esc(err.message), 'error'); }
  }
});
$('#view-publicar').addEventListener('click', async e => {
  const t = e.target.closest('button'); if (!t || !S.pub) return;
  if (t.dataset.pubStyle) return savePublish({ style: t.dataset.pubStyle }, true);
  if (t.dataset.pubCopy) {
    const key = t.dataset.pubCopy, el = $('#pub-' + key);
    return copyText(key === 'tags' ? tagsFrom(el.value).join(', ') : el.value);
  }
  if (t.dataset.pubReset) return savePublish({ [t.dataset.pubReset]: null });
  if (t.dataset.pubPrivacy) { S.pubPrivacy = t.dataset.pubPrivacy; return renderDirect(); }
  if (t.id === 'pub-connect') {
    t.disabled = true; t.innerHTML = `${ic('refresh', 'ic spin')}Esperando a autorização no navegador…`;
    try { S.pub.youtube = await api('/api/youtube/connect', { method: 'POST' }); toast('Conectado ao YouTube.', 'ok'); }
    catch (err) { toast(esc(err.message), 'error'); }
    return renderDirect();
  }
  if (t.id === 'pub-send') {
    if (S.pub.state.youtube_id) return confirmDialog({ title: 'Enviar de novo?', body: 'Este vídeo já foi enviado. Enviar de novo cria outro vídeo no canal.', ok: 'Enviar de novo', onOk: () => sendDirect(true) });
    return sendDirect(false);
  }
});

export { loadPublish };
