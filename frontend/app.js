/* One More Song: interface web. Conversa só com o servidor local (onemoresong/web.py). */
(() => {
'use strict';

// ======================================================================
// Ícones e utilitários
// ======================================================================
const ICONS = {
  mic: '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><path d="M12 19v3"/>',
  wand: '<path d="m21.64 3.64-1.28-1.28a1.21 1.21 0 0 0-1.72 0L2.36 18.64a1.21 1.21 0 0 0 0 1.72l1.28 1.28a1.2 1.2 0 0 0 1.72 0L21.64 5.36a1.2 1.2 0 0 0 0-1.72Z"/><path d="m14 7 3 3M5 6v4M19 14v4M10 2v2M7 8H3M21 16h-4M11 3H9"/>',
  keyboard: '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="M6 8h.01M10 8h.01M14 8h.01M18 8h.01M8 12h.01M12 12h.01M16 12h.01M7 16h10"/>',
  drive: '<path d="M22 12H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><path d="M6 16h.01M10 16h.01"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
  moon: '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  monitor: '<rect width="20" height="14" x="2" y="3" rx="2"/><path d="M8 21h8M12 17v4"/>',
  left: '<path d="m15 18-6-6 6-6"/>',
  arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  volume: '<path d="M11 5 6 9H2v6h4l5 4V5Z"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07M19.07 4.93a10 10 0 0 1 0 14.14"/>',
  mute: '<path d="M11 5 6 9H2v6h4l5 4V5Z"/><path d="m22 9-6 6M16 9l6 6"/>',
  expand: '<path d="M8 3H5a2 2 0 0 0-2 2v3M21 8V5a2 2 0 0 0-2-2h-3M3 16v3a2 2 0 0 0 2 2h3M16 21h3a2 2 0 0 0 2-2v-3"/>',
  shrink: '<path d="M8 3v3a2 2 0 0 1-2 2H3M21 8h-3a2 2 0 0 1-2-2V3M3 16h3a2 2 0 0 1 2 2v3M16 21v-3a2 2 0 0 1 2-2h3"/>',
  chev: '<path d="m6 9 6 6 6-6"/>',
  play: '<polygon points="7 4 20 12 7 20 7 4"/>',
  pause: '<rect x="14" y="4" width="4" height="16" rx="1"/><rect x="6" y="4" width="4" height="16" rx="1"/>',
  back: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
  fwd: '<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/>',
  undo: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m17 8-5-5-5 5M12 3v12"/>',
  music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  voice: '<path d="M2 10v3M6 6v11M10 3v18M14 8v7M18 5v13M22 10v3"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5M12 15V3"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  alert: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4M12 17h.01"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  trash: '<path d="M3 6h18M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>',
  palette: '<path d="M12 2C6.5 2 2 6.5 2 12s4.5 10 10 10c.93 0 1.65-.75 1.65-1.69 0-.44-.18-.84-.44-1.13-.29-.29-.44-.65-.44-1.13a1.64 1.64 0 0 1 1.67-1.67h2c3.05 0 5.55-2.5 5.55-5.55C21.97 6.01 17.46 2 12 2z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7" r="1"/><circle cx="15" cy="7" r="1"/>',
  text: '<path d="M17 6H3M21 12H3M15 18H3"/>',
  film: '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M7 3v18M3 7.5h4M3 12h18M3 16.5h4M17 3v18M17 7.5h4M17 16.5h4"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  refresh: '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
  type: '<path d="M4 7V4h16v3M9 20h6M12 4v16"/>',
  cpu: '<rect width="16" height="16" x="4" y="4" rx="2"/><rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2M15 20v2M2 15h2M2 9h2M20 15h2M20 9h2M9 2v2M9 20v2"/>',
  clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
  folder: '<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  brain: '<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z"/><path d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z"/><path d="M12 5v13"/>',
  image: '<rect width="18" height="18" x="3" y="3" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.09-3.09a2 2 0 0 0-2.82 0L6 21"/>',
  video: '<path d="m16 13 5.22 3.48a.5.5 0 0 0 .78-.42V7.94a.5.5 0 0 0-.76-.43L16 10.5"/><rect x="2" y="6" width="14" height="12" rx="2"/>',
  zap: '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
  sparkle: '<path d="M9.94 15.5A2 2 0 0 0 8.5 14.06l-6.13-1.58a.5.5 0 0 1 0-.96L8.5 9.94A2 2 0 0 0 9.94 8.5l1.58-6.13a.5.5 0 0 1 .96 0L14.06 8.5A2 2 0 0 0 15.5 9.94l6.13 1.58a.5.5 0 0 1 0 .96L15.5 14.06a2 2 0 0 0-1.44 1.44l-1.58 6.13a.5.5 0 0 1-.96 0z"/>',
  eye: '<path d="M2.06 12.35a1 1 0 0 1 0-.7 10.75 10.75 0 0 1 19.88 0 1 1 0 0 1 0 .7 10.75 10.75 0 0 1-19.88 0"/><circle cx="12" cy="12" r="3"/>',
};
const ic = (n, cls = 'ic') => `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[n] || ''}</svg>`;
const hydrateIcons = root => root.querySelectorAll('[data-ic]').forEach(el => {
  if (!el.dataset.icDone) { el.insertAdjacentHTML('afterbegin', ic(el.dataset.ic)); el.dataset.icDone = 1; }
});
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const store = {
  get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* armazenamento indisponível */ } },
  json(k, fallback) { try { return JSON.parse(this.get(k)) ?? fallback; } catch (e) { return fallback; } },
};
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const fmtTime = t => { const m = Math.floor(t / 60); return m + ':' + (t - m * 60).toFixed(2).padStart(5, '0'); };
const fmtShort = t => { t = t || 0; const m = Math.floor(t / 60), s = Math.floor(t - m * 60); return m + ':' + String(s).padStart(2, '0'); };
const fmtBytes = b => b >= 1e9 ? (b / 1e9).toFixed(1).replace('.', ',') + ' GB' : b >= 1e6 ? Math.round(b / 1e6) + ' MB' : b > 0 ? Math.max(1, Math.round(b / 1e3)) + ' KB' : '0 B';
const parseTime = txt => {
  txt = String(txt ?? '').trim();
  if (!txt) return null;
  const m = txt.match(/^(?:(\d+):)?(\d+(?:[.,]\d+)?)$/);
  if (!m) throw new Error(`Tempo inválido: “${txt}”. Use segundos (83.5) ou minutos:segundos (1:23.5).`);
  return (+(m[1] || 0)) * 60 + parseFloat(m[2].replace(',', '.'));
};
// Mesma limpeza básica do Python (a definitiva acontece no servidor): sem linhas vazias nem [Refrão].
const cleanLyrics = txt => (txt || '').split('\n').map(l => l.trim()).filter(l => l && !/^\[.*\]$/.test(l));
const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

// ---------- API ----------
async function api(path, { method = 'GET', body, raw = false } = {}) {
  const res = await fetch(path, {
    method, headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    let msg = `Erro ${res.status}`;
    try { const data = await res.json(); if (data.detail) msg = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail); } catch (e) { /* sem corpo */ }
    throw new Error(msg);
  }
  return raw ? res : res.json();
}
function uploadFile(kind, file, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const form = new FormData();
    form.append('kind', kind); form.append('file', file);
    xhr.open('POST', '/api/uploads');
    xhr.upload.onprogress = e => { if (e.lengthComputable) onProgress(e.loaded / e.total); };
    xhr.onload = () => {
      let data = null; try { data = JSON.parse(xhr.responseText); } catch (e) { /* resposta inválida */ }
      if (xhr.status >= 200 && xhr.status < 300 && data) resolve(data);
      else reject(new Error((data && data.detail) || `Não consegui enviar “${file.name}”.`));
    };
    xhr.onerror = () => reject(new Error('O servidor do One More Song não respondeu. Ele ainda está aberto?'));
    xhr.send(form);
  });
}

// ======================================================================
// Estado
// ======================================================================
const STYLE_KEY = 'ak-style-v1', THEMES_KEY = 'ak-themes-v1';
// Opções do vídeo que ficam guardadas entre uma visita e outra (título e artista são de cada música).
const SONG_KEYS = ['title', 'artist'];
const S = {
  view: null, prevView: 'inicio', theme: store.get('ak-theme') || 'system',
  syncMode: store.get('ak-syncmode') === 'assistida' ? 'assistida' : 'auto',
  cfg: null, defaults: {}, o: {},
  mode: 'mix', audio: null, vocals: null, instrumental: null, bgImage: null, bgVideo: null,
  uploading: {},
  lyrics: '',
  vtab: store.get('ak-vtab') || 'temas', pv: 'letra',
  job: null, poll: null,
  storage: null,

};
const fontById = id => S.cfg.fonts.find(f => f.id === id) || S.cfg.fonts[0];
const langById = code => S.cfg.languages.find(l => l.code === code) || S.cfg.languages[0];

function styleSnapshot() {
  const out = {};
  for (const [k, v] of Object.entries(S.o)) if (!SONG_KEYS.includes(k) && k !== 'lyrics') out[k] = Array.isArray(v) ? [...v] : v;
  return out;
}
const saveStyle = () => store.set(STYLE_KEY, JSON.stringify(styleSnapshot()));

// ======================================================================
// Notificações, diálogo, menus e dicas
// ======================================================================
function toast(msg, kind = 'ok') {
  const el = document.createElement('div');
  el.className = 'toast ' + kind;
  el.innerHTML = ic(kind === 'error' || kind === 'warn' ? 'alert' : kind === 'info' ? 'info' : 'check') + `<div>${msg}</div>`;
  $('#toasts').appendChild(el);
  setTimeout(() => el.remove(), kind === 'error' ? 7000 : 4200);
}
function confirmDialog({ title, body, ok, onOk }) {
  const ov = $('#overlay');
  ov.innerHTML = `<div class="scrim" data-close></div>
    <div class="dialog" role="alertdialog" aria-modal="true" aria-labelledby="dlg-t">
      <div class="db"><span class="di">${ic('trash')}</span><div><h3 id="dlg-t">${title}</h3><p>${body}</p></div></div>
      <div class="df"><button class="btn" data-close>Cancelar</button><button class="btn dfill" id="dlg-ok">${ok}</button></div>
    </div>`;
  const close = () => { ov.innerHTML = ''; document.removeEventListener('keydown', onEsc, true); };
  const onEsc = e => { if (e.key === 'Escape') { e.stopPropagation(); close(); } };
  document.addEventListener('keydown', onEsc, true);
  ov.querySelectorAll('[data-close]').forEach(b => { b.onclick = close; });
  $('#dlg-ok').onclick = () => { close(); onOk(); };
  $('#dlg-ok').focus();
}

let pop = null;
function placePop() {
  if (!pop) return;
  const r = pop.anchor.getBoundingClientRect(), el = pop.el, w = el.offsetWidth, h = el.offsetHeight;
  const left = clamp(r.left, 16, innerWidth - w - 16);
  let top = r.bottom + 6;
  if (top + h > innerHeight - 16 && r.top - h - 6 > 16) top = r.top - h - 6;
  el.style.left = left + 'px'; el.style.top = Math.max(16, top) + 'px';
}
function closePop(refocus) {
  if (!pop) return;
  const { el, anchor, outside } = pop;
  el.remove(); anchor.setAttribute('aria-expanded', 'false');
  document.removeEventListener('pointerdown', outside, true);
  pop = null;
  if (refocus && document.contains(anchor)) anchor.focus();
}
function openPop(anchor, el, extra = {}) {
  closePop();
  document.body.appendChild(el);
  anchor.setAttribute('aria-expanded', 'true');
  const outside = e => { if (!el.contains(e.target) && !anchor.contains(e.target)) closePop(); };
  document.addEventListener('pointerdown', outside, true);
  pop = { el, anchor, outside, ...extra };
  placePop();
}
addEventListener('resize', () => closePop());
addEventListener('scroll', placePop, true);
document.addEventListener('keydown', e => {
  if (!pop) return;
  if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closePop(true); return; }
  if (pop.type === 'menu' && ['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) {
    e.preventDefault(); e.stopPropagation();
    const items = [...pop.el.querySelectorAll('.mi')], i = items.indexOf(document.activeElement);
    const next = e.key === 'Home' ? 0 : e.key === 'End' ? items.length - 1 : e.key === 'ArrowDown' ? Math.min(items.length - 1, i + 1) : Math.max(0, i - 1);
    items[next].focus();
  }
  if (pop.type === 'menu' && e.key === 'Tab') closePop();
}, true);

function openMenu(btn, { label, items, current, onPick }) {
  if (pop && pop.anchor === btn) return closePop();
  const el = document.createElement('div');
  el.className = 'menu'; el.setAttribute('role', 'listbox'); el.setAttribute('aria-label', label);
  el.style.minWidth = btn.offsetWidth + 'px';
  el.innerHTML = items.map(it => `${it.sep ? '<div class="msep"></div>' : ''}
    <button class="mi" role="option" data-pick="${esc(it.value)}" aria-selected="${it.value === current}">
      <span class="ck">${ic('check')}</span><span class="nm">${it.html}${it.hint ? `<small>${esc(it.hint)}</small>` : ''}</span>${it.code ? `<span class="code">${esc(it.code)}</span>` : ''}
    </button>`).join('');
  el.addEventListener('click', e => { const b = e.target.closest('[data-pick]'); if (b) { closePop(true); onPick(b.dataset.pick); } });
  openPop(btn, el, { type: 'menu' });
  (el.querySelector('[aria-selected="true"]') || el.querySelector('.mi')).focus();
}

// ---------- seletor de cor ----------
const PRESETS = ['#FFFFFF', '#000000', '#585858', '#1C1D22', '#F4EFE6', '#0030CC', '#00B4FF', '#3DDC84',
                 '#FFD400', '#FF8A00', '#FF3B7F', '#8A5CFF', '#BD423A', '#E8AA4E', '#20304A', '#0F5132'];
const hexToHsv = hex => {
  const n = parseInt(hex.slice(1), 16), r = (n >> 16 & 255) / 255, g = (n >> 8 & 255) / 255, b = (n & 255) / 255;
  const max = Math.max(r, g, b), d = max - Math.min(r, g, b);
  let h = 0;
  if (d) h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [(h * 60 + 360) % 360, max ? d / max : 0, max];
};
const hsvToHex = (h, s, v) => {
  const f = n => { const k = (n + h / 60) % 6; return Math.round((v - v * s * Math.max(0, Math.min(k, 4 - k, 1))) * 255); };
  return '#' + [f(5), f(3), f(1)].map(x => x.toString(16).padStart(2, '0')).join('').toUpperCase();
};
const normHex = v => {
  v = String(v || '').trim(); if (v && v[0] !== '#') v = '#' + v;
  if (!/^#([0-9a-f]{3}|[0-9a-f]{6})$/i.test(v)) return null;
  if (v.length === 4) v = '#' + [...v.slice(1)].map(c => c + c).join('');
  return v.toUpperCase();
};
// Chaves de cor: o nome da opção (ex.: "text_color") ou "g:2" para a 3ª cor do gradiente.
const getColor = key => key.startsWith('g:') ? S.o.gradient_colors[+key.slice(2)] : S.o[key];
function setColor(key, hex) {
  if (key.startsWith('g:')) S.o.gradient_colors[+key.slice(2)] = hex; else S.o[key] = hex;
  $$(`[data-cpick="${key}"]`).forEach(b => { b.style.background = hex; });
  $$(`[data-hex="${key}"]`).forEach(i => { if (document.activeElement !== i) i.value = hex; });
  optionsChanged();
}
function openColor(btn, key, label) {
  if (pop && pop.anchor === btn) return closePop();
  let [h, s, v] = hexToHsv(getColor(key));
  const el = document.createElement('div');
  el.className = 'cpop'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', 'Cor: ' + label);
  el.innerHTML = `
    <div class="cp-h"><b>${esc(label)}</b><button class="btn sm ghost icon" data-cp-close aria-label="Fechar">${ic('x')}</button></div>
    <div class="sv" tabindex="0" role="slider" aria-label="Saturação e brilho"><span class="knob"></span></div>
    <div class="hue" tabindex="0" role="slider" aria-label="Matiz" aria-valuemin="0" aria-valuemax="360"><span class="knob"></span></div>
    <div class="cp-row"><span class="cp-chip"></span><input class="input" maxlength="7" spellcheck="false" aria-label="Código da cor"></div>
    <div class="lbl">Sugestões</div>
    <div class="presets">${PRESETS.map(p => `<button style="background:${p}" data-preset="${p}" aria-label="${p}"></button>`).join('')}</div>`;
  const sv = el.querySelector('.sv'), hue = el.querySelector('.hue'), input = el.querySelector('input'), chip = el.querySelector('.cp-chip');
  const paint = fromInput => {
    const hex = hsvToHex(h, s, v);
    sv.style.background = `linear-gradient(to top, #000, transparent), linear-gradient(to right, #fff, hsl(${h} 100% 50%))`;
    sv.firstElementChild.style.cssText = `left:${s * 100}%;top:${(1 - v) * 100}%;background:${hex}`;
    hue.firstElementChild.style.cssText = `left:${h / 360 * 100}%;background:hsl(${h} 100% 50%)`;
    hue.setAttribute('aria-valuenow', Math.round(h));
    chip.style.background = hex;
    if (!fromInput) input.value = hex;
    el.querySelectorAll('[data-preset]').forEach(b => b.classList.toggle('on', b.dataset.preset === hex));
    if (hex !== getColor(key)) setColor(key, hex);
  };
  const drag = (area, fn) => area.addEventListener('pointerdown', e => {
    area.setPointerCapture(e.pointerId);
    const move = ev => { const r = area.getBoundingClientRect(); fn(clamp((ev.clientX - r.left) / r.width, 0, 1), clamp((ev.clientY - r.top) / r.height, 0, 1)); paint(); };
    move(e);
    area.onpointermove = move;
    area.onpointerup = () => { area.onpointermove = null; };
  });
  drag(sv, (x, y) => { s = x; v = 1 - y; });
  drag(hue, x => { h = x * 359.9; });
  sv.addEventListener('keydown', e => {
    const d = { ArrowLeft: [-.02, 0], ArrowRight: [.02, 0], ArrowUp: [0, .02], ArrowDown: [0, -.02] }[e.key];
    if (!d) return; e.preventDefault(); s = clamp(s + d[0], 0, 1); v = clamp(v + d[1], 0, 1); paint();
  });
  hue.addEventListener('keydown', e => {
    const d = { ArrowLeft: -3, ArrowRight: 3, ArrowUp: 3, ArrowDown: -3 }[e.key];
    if (!d) return; e.preventDefault(); h = (h + d + 360) % 360; paint();
  });
  input.addEventListener('input', () => { const hex = normHex(input.value); if (hex) { [h, s, v] = hexToHsv(hex); paint(true); } });
  input.addEventListener('keydown', e => { if (e.key === 'Enter') closePop(true); });
  el.addEventListener('click', e => {
    const p = e.target.closest('[data-preset]');
    if (p) { [h, s, v] = hexToHsv(p.dataset.preset); paint(); }
    if (e.target.closest('[data-cp-close]')) closePop(true);
  });
  openPop(btn, el, { type: 'color' });
  paint();
  sv.focus();
}

// ---------- dicas flutuantes ----------
const tip = document.createElement('div'); tip.className = 'tt'; tip.hidden = true; document.body.appendChild(tip);
function showTip(t) {
  if (t.getAttribute('aria-expanded') === 'true') return;
  tip.innerHTML = esc(t.dataset.tip) + (t.dataset.key ? `<span class="kbd">${esc(t.dataset.key)}</span>` : '');
  tip.hidden = false;
  const r = t.getBoundingClientRect();
  const w = tip.offsetWidth, hgt = tip.offsetHeight;
  const left = r.left + r.width / 2 - w / 2;
  let top = r.top - hgt - 8;
  if (top < 8) top = r.bottom + 8;
  tip.style.left = clamp(left, 8, innerWidth - w - 8) + 'px'; tip.style.top = top + 'px';
}
document.addEventListener('pointerover', e => { const t = e.target.closest('[data-tip]'); if (t) showTip(t); else tip.hidden = true; });
document.addEventListener('focusin', e => { const t = e.target.closest('[data-tip]'); if (t && t.matches(':focus-visible')) showTip(t); else tip.hidden = true; });
document.addEventListener('pointerdown', () => { tip.hidden = true; }, true);
addEventListener('scroll', () => { tip.hidden = true; }, true);

// ======================================================================
// Navegação e tema da interface
// ======================================================================
// Telas na ordem do fluxo. "marcar" só existe na sincronização assistida.
const ORDER = ['inicio', 'musica', 'marcar', 'visual', 'video', 'armazenamento'];
const STEP_LABELS = { musica: 'Música e letra', marcar: 'Marcar linhas', visual: 'Visual', video: 'Vídeo' };
const steps = () => S.syncMode === 'assistida' ? ['musica', 'marcar', 'visual', 'video'] : ['musica', 'visual', 'video'];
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
    const reachable = i !== cur && !blockedBy(s) && (s !== 'video' || S.job);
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
  bar.hidden = i < 0 || S.view === 'video';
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
  $('#lyr-hint').textContent = assisted
    ? 'Linhas vazias e marcações como [Refrão] são ignoradas.'
    : 'Com a letra, cada palavra é encaixada na voz. Sem ela, a letra é transcrita automaticamente (bom para testar, menos preciso).';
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
  $('#mode-hint').textContent = S.mode === 'mix'
    ? 'O programa separa a voz do instrumental. Na primeira vez leva cerca de 1 minuto; depois fica guardado no cache.'
    : 'Use quando você já separou as faixas em outro programa. As duas precisam ter a mesma duração e começar no mesmo ponto.';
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

// ======================================================================
// GERAR: visual do vídeo (temas, fundo, letra, animação, abertura)
// ======================================================================
const LABELS = {
  background_type: [['solid', 'Cor'], ['gradient', 'Gradiente'], ['image', 'Imagem'], ['video', 'Vídeo']],
  gradient_type: [['linear', 'Linear'], ['radial', 'Radial'], ['circular', 'Circular'], ['spiral', 'Espiral'], ['square', 'Quadrado']],
  visualizer: [['none', 'Nenhum'], ['waves', 'Ondas'], ['bars', 'Barras']],
  visualizer_position: [['auto', 'Automático'], ['bottom', 'Embaixo'], ['top', 'No alto'], ['left', 'Esquerda'], ['right', 'Direita']],
  brand_corner: [['top-left', 'Alto, à esquerda'], ['top-right', 'Alto, à direita'], ['bottom-left', 'Embaixo, à esquerda'], ['bottom-right', 'Embaixo, à direita']],
  resolution: [['1280x720', '720p'], ['1920x1080', '1080p']],
  position: [['top', 'No alto'], ['center', 'No meio'], ['bottom', 'Embaixo']],
  fill_mode: [['sweep', 'Desliza'], ['word', 'Palavra inteira'], ['outline', 'Contorno acende']],
  countdown: [['dots', '• • •'], ['numbers', '3 2 1'], ['bar', 'Barra'], ['none', 'Nenhuma']],
  title_style: [['letreiro', 'Letreiro'], ['karaoke', 'Karaokê'], ['maquina', 'Máquina de escrever'], ['show', 'Show']],
  title_adornment: [['none', 'Nenhum'], ['linhas', 'Linhas'], ['notas', 'Notas'], ['moldura', 'Moldura']],
  outro_style: [['letreiro', 'Letreiro'], ['karaoke', 'Karaokê'], ['maquina', 'Máquina de escrever'], ['show', 'Show']],
  outro_adornment: [['none', 'Nenhum'], ['linhas', 'Linhas'], ['notas', 'Notas'], ['moldura', 'Moldura']],
};
const STYLE_HINTS = {
  letreiro: 'Entra com zoom suave e brilho; o artista sobe logo abaixo.',
  karaoke: 'Se pinta como uma linha cantada.',
  maquina: 'As letras aparecem uma a uma, com cursor piscando.',
  show: 'Acende dentro de uma moldura de lâmpadas, como letreiro de palco.',
};
const FILL_HINTS = {
  sweep: 'A cor de destaque desliza pela palavra no ritmo do canto (o clássico).',
  word: 'Cada palavra muda de cor inteira de uma vez, quando começa a ser cantada.',
  outline: 'O contorno só aparece na palavra que já foi cantada.',
};
const RANGES = {
  font_size: { label: 'Tamanho da fonte', step: 1, fmt: v => `${v} px`, hint: 'padrão 100' },
  outline_width: { label: 'Contorno', step: 0.5, fmt: v => `${String(v).replace('.', ',')} px`, hint: 'padrão 6' },
  letter_spacing: { label: 'Espaço entre letras', step: 0.5, fmt: v => `${String(v).replace('.', ',')} px` },
  shadow: { label: 'Sombra', step: 0.5, fmt: v => v ? `${String(v).replace('.', ',')} px` : 'Sem' },
  glow: { label: 'Brilho (neon)', step: 0.5, fmt: v => v ? `${String(v).replace('.', ',')} px` : 'Sem', hint: 'usa a cor do contorno' },
  line_box: { label: 'Opacidade', step: 0.05, fmt: v => v ? `${Math.round(v * 100)}%` : 'Sem' },
  gradient_speed: { label: 'Velocidade do movimento', step: 0.5, fmt: v => v ? `${String(v).replace('.', ',')}×` : 'Parado' },
  background_blur: { label: 'Desfoque', step: 1, fmt: v => v ? `${v} px` : 'Sem' },
  background_dim: { label: 'Escurecer', step: 0.05, fmt: v => v ? `${Math.round(v * 100)}%` : 'Sem' },
};
const TOGGLES = {
  background_motion: ['Zoom lento', 'A imagem aproxima e afasta devagar'],
  grain: ['Grão de filme', 'Textura leve, como película'],
  vignette: ['Vinheta', 'Escurece as bordas da tela'],
  uppercase: ['Tudo em maiúsculas', 'Vale para a letra, o título e o artista'],
  word_pop: ['A palavra cantada cresce', 'Ela aumenta um pouco e volta, no tempo do canto'],
  fade_lines: ['Entrada e saída suaves', 'As linhas aparecem e somem com fade'],
  dim_next: ['Próxima linha apagada', 'A linha fica mais clara até começar a ser cantada'],
  outro: ['Tela final', 'Marca grande e “Mais uma?” depois da última linha'],
};
const COLOR_LABELS = {
  background_color: 'Fundo', text_color: 'Legenda (ainda não cantada)', highlight_color: 'Destaque (já cantado)',
  outline_color: 'Contorno', shadow_color: 'Cor da sombra', line_box_color: 'Cor da faixa', visualizer_color: 'Cor do visualizador',
  brand_color: 'Cor da marca', brand_accent: 'Cor que pinta o nome',
};

const segHTML = (name, items = LABELS[name]) => `<div class="seg wide" data-seg="${name}" role="radiogroup">${items.map(([v, l]) =>
  `<button data-val="${v}" role="radio" aria-checked="${S.o[name] === v}" class="${S.o[name] === v ? 'on' : ''}">${esc(l)}</button>`).join('')}</div>`;
function rangeHTML(name) {
  const r = RANGES[name], [min, max] = S.cfg.limits[name] || [40, 150];
  const v = S.o[name];
  return `<div class="range">
    <div class="rh"><label class="lbl" for="r-${name}">${r.label}</label>${r.hint ? `<span class="hint">${r.hint}</span>` : ''}</div>
    <div class="rl"><input type="range" id="r-${name}" data-range="${name}" min="${min}" max="${max}" step="${r.step}" value="${v}" style="--p:${((v - min) / (max - min) * 100).toFixed(1)}%">
      <output class="val" for="r-${name}" data-val-of="${name}">${r.fmt(v)}</output></div></div>`;
}
const toggleHTML = (name, disabled = false) => `<button class="toggle" role="switch" data-toggle="${name}" aria-checked="${!!S.o[name]}" ${disabled ? 'disabled' : ''}>
  <span class="tx"><b>${TOGGLES[name][0]}</b><span>${TOGGLES[name][1]}</span></span><span class="sw"></span></button>`;
const swatchHTML = (key, label, removable = false) => `<div class="swatch">
  <button class="chip" style="background:${getColor(key)}" data-cpick="${key}" data-label="${esc(label)}" aria-haspopup="dialog" aria-expanded="false" aria-label="Escolher cor: ${esc(label)}"></button>
  <div class="tx"><span>${esc(label)}</span><input value="${getColor(key)}" data-hex="${key}" maxlength="7" spellcheck="false" aria-label="Código da cor: ${esc(label)}"></div>
  ${removable ? `<button class="rm" data-grad-rm="${key.slice(2)}" aria-label="Remover cor">${ic('x')}</button>` : ''}</div>`;
const rangeColorHTML = (name, key) => `<div class="with-color">${rangeHTML(name)}${swatchHTML(key, COLOR_LABELS[key])}</div>`;
const groupHTML = (title, body, hint = '') => `<div class="group"><div class="gh"><h3>${title}</h3>${hint ? `<span class="hint">${hint}</span>` : ''}</div>${body}</div>`;

// ---------- temas ----------
// Cada tema só define o que muda; o resto volta ao padrão.
const PRESET_THEMES = [
  { id: 'classico', name: 'Clássico', desc: 'O visual original', o: {} },
  { id: 'neon', name: 'Neon', desc: 'Brilho rosa e barras', o: {
    title_style: 'karaoke', title_adornment: 'notas', outro_style: 'karaoke', background_type: 'gradient', gradient_colors: ['#12052A', '#3A0F5C', '#0B1E4A'], gradient_type: 'radial', gradient_speed: 1,
    font: 'bungee', text_color: '#FFFFFF', highlight_color: '#FF2BD6', outline_color: '#FF2BD6', outline_width: 2.5, glow: 9,
    visualizer: 'bars', visualizer_color: '#FF2BD6', vignette: true, word_pop: true } },
  { id: 'por-do-sol', name: 'Pôr do sol', desc: 'Gradiente quente que se move', o: {
    background_type: 'gradient', gradient_colors: ['#FF7E5F', '#FEB47B', '#6A3093'], gradient_type: 'linear', gradient_speed: 1.5,
    font: 'pacifico', text_color: '#FFFFFF', highlight_color: '#FFE066', outline_color: '#3A1C47', outline_width: 5, shadow: 4, shadow_color: '#3A1C47' } },
  { id: 'minimalista', name: 'Minimalista', desc: 'Papel claro, sem contorno', o: {
    title_style: 'maquina', outro_style: 'maquina', background_type: 'solid', background_color: '#F4EFE6', font: 'archivo-black', text_color: '#B3ACA0', highlight_color: '#1C1D22',
    outline_width: 0, uppercase: true, letter_spacing: 3, fill_mode: 'word', countdown: 'bar' } },
  { id: 'show', name: 'Show', desc: 'Letreiro de palco', o: {
    title_style: 'show', outro_style: 'show', background_type: 'gradient', gradient_colors: ['#05060A', '#1B2A6B'], gradient_type: 'radial', gradient_speed: 0.5,
    font: 'bebas-neue', font_size: 130, uppercase: true, letter_spacing: 5, text_color: '#FFFFFF', highlight_color: '#FFD400',
    outline_color: '#000000', outline_width: 4, word_pop: true, countdown: 'numbers', line_box: 0.45, visualizer: 'waves', visualizer_color: '#FFD400' } },
  { id: 'lofi', name: 'Lo-fi', desc: 'Tons suaves e granulados', o: {
    background_type: 'gradient', gradient_colors: ['#2B2238', '#4A3B52', '#1F3A3D'], gradient_type: 'radial', gradient_speed: 0.5, grain: true, vignette: true,
    font: 'permanent-marker', text_color: '#F4EFE6', highlight_color: '#9BE7C4', outline_color: '#1C1D22', outline_width: 4,
    fade_lines: true, dim_next: true } },
  { id: 'synthwave', name: 'Synthwave', desc: 'Anos 80, neon ciano e rosa', o: {
    title_adornment: 'linhas', outro_adornment: 'linhas', background_type: 'gradient', gradient_colors: ['#1A0B3B', '#5B1A7A', '#FF4F8B'], gradient_type: 'linear', gradient_speed: 1,
    font: 'anton', uppercase: true, letter_spacing: 2, text_color: '#FFFFFF', highlight_color: '#3DF5FF', outline_color: '#1A0B3B', outline_width: 4,
    glow: 6, visualizer: 'bars', visualizer_color: '#FF4F8B', vignette: true } },
  { id: 'bar', name: 'Bar de karaokê', desc: 'Tela azul e amarelo clássico', o: {
    background_type: 'solid', background_color: '#0A1F8F', font: 'noto-sans', text_color: '#FFFFFF', highlight_color: '#FFD400',
    outline_color: '#000000', outline_width: 6, countdown: 'numbers' } },
  { id: 'cinema', name: 'Cinema', desc: 'Legenda embaixo, fundo preto', o: {
    title_adornment: 'linhas', outro_adornment: 'linhas', background_type: 'solid', background_color: '#000000', font: 'archivo-black', uppercase: true, letter_spacing: 2,
    text_color: '#7A7A7A', highlight_color: '#FFFFFF', outline_width: 0, position: 'bottom', fade_lines: true, dim_next: true,
    countdown: 'bar', grain: true, vignette: true } },
  { id: 'festa', name: 'Festa', desc: 'Espiral colorida e palavras pulando', o: {
    title_style: 'karaoke', title_adornment: 'notas', outro_style: 'karaoke', outro_adornment: 'notas', background_type: 'gradient', gradient_colors: ['#FF3B7F', '#8A5CFF', '#00B4FF', '#3DDC84'], gradient_type: 'spiral', gradient_speed: 2,
    font: 'bungee', text_color: '#FFFFFF', highlight_color: '#FFD400', outline_color: '#1C1D22', outline_width: 5, word_pop: true,
    visualizer: 'bars', visualizer_color: '#FFFFFF' } },
  { id: 'acustico', name: 'Acústico', desc: 'Madeira, luz quente e sombra', o: {
    title_style: 'maquina', title_adornment: 'moldura', outro_style: 'maquina', outro_adornment: 'moldura', background_type: 'gradient', gradient_colors: ['#3B2A20', '#6B4F3A'], gradient_type: 'radial', gradient_speed: 0.5,
    font: 'pacifico', text_color: '#F4EFE6', highlight_color: '#E8AA4E', outline_color: '#2A1E16', outline_width: 4,
    shadow: 3, shadow_color: '#000000', fade_lines: true, grain: true, vignette: true } },
  { id: 'rock', name: 'Rock', desc: 'Vermelho e preto, com ondas', o: {
    title_style: 'show', outro_style: 'show', background_type: 'gradient', gradient_colors: ['#141414', '#5A0F0F'], gradient_type: 'radial', gradient_speed: 1,
    font: 'anton', uppercase: true, letter_spacing: 1, text_color: '#C8C8C8', highlight_color: '#FF3B30', outline_color: '#000000',
    outline_width: 5, word_pop: true, visualizer: 'waves', visualizer_color: '#FF3B30', grain: true } },
];
function themeOptions(theme) {
  const base = { ...S.defaults };
  delete base.lyrics; SONG_KEYS.forEach(k => delete base[k]);
  base.language = S.o.language; base.resolution = S.o.resolution;
  const o = { ...base, ...JSON.parse(JSON.stringify(theme.o)) };
  o.gradient_colors = [...(o.gradient_colors || S.defaults.gradient_colors)];
  return o;
}
function themeMatches(theme) {
  const t = themeOptions(theme);
  return Object.keys(t).every(k => JSON.stringify(t[k]) === JSON.stringify(S.o[k]));
}
function applyTheme_(theme) {
  const keep = Object.fromEntries(SONG_KEYS.map(k => [k, S.o[k]]));
  S.o = { ...themeOptions(theme), ...keep };
  if (S.o.background_type === 'image' && !S.bgImage) toast('Este tema usa uma imagem de fundo: envie uma na aba Fundo.', 'info');
  if (S.o.background_type === 'video' && !S.bgVideo) toast('Este tema usa um vídeo de fundo: envie um na aba Fundo.', 'info');
  optionsChanged(true);
}
function themeSample(o) {
  const font = fontById(o.font);
  let bg = o.background_color;
  if (o.background_type === 'gradient') bg = `linear-gradient(135deg, ${o.gradient_colors.join(', ')})`;
  if (['image', 'video'].includes(o.background_type)) bg = 'linear-gradient(135deg, #2b2f3a, #4b3b52 60%, #1c1d22)';
  const stroke = o.outline_width ? `-webkit-text-stroke:${Math.min(3, o.outline_width / 2)}px ${o.outline_color};` : '';
  const glow = o.glow ? `text-shadow:0 0 6px ${o.outline_color};` : '';
  const word = o.uppercase ? ['CANTA', 'COMIGO'] : ['Canta', 'comigo'];
  return `<div class="sample" style="background:${bg}"><span style="font-family:'ak-${font.id}',sans-serif;letter-spacing:${o.letter_spacing / 6}px;${stroke}${glow}">
    <span style="color:${o.highlight_color}">${word[0]}</span> <span style="color:${o.text_color}">${word[1]}</span></span></div>`;
}
function renderThemesPanel() {
  const mine = store.json(THEMES_KEY, []);
  S.cfg.fonts.forEach(f => ensureFont(f.id));
  const tile = (t, custom, i) => `<button class="theme ${themeMatches(t) ? 'on' : ''}" data-theme-apply="${custom ? 'm' + i : t.id}">
      ${themeSample(themeOptions(t))}<span class="nm">${esc(t.name)}<small>${esc(t.desc || 'Seu tema')}</small></span>
      ${custom ? `<span class="del" role="button" tabindex="0" data-theme-del="${i}" aria-label="Apagar tema ${esc(t.name)}">${ic('x')}</span>` : ''}</button>`;
  $('#panel-temas').innerHTML =
    groupHTML('Temas prontos', `<div class="themes-grid">${PRESET_THEMES.map(t => tile(t, false)).join('')}</div>`, 'Um clique troca fundo, fonte, cores e animações') +
    groupHTML('Meus temas',
      (mine.length ? `<div class="themes-grid">${mine.map((t, i) => tile(t, true, i)).join('')}</div>` : `<p class="hint">Você ainda não salvou nenhum tema. Ajuste o visual e salve aqui para usar de novo.</p>`) +
      `<div class="save-theme"><input class="input" id="theme-name" placeholder="Nome do tema, ex.: Aniversário" maxlength="40"><button class="btn" id="theme-save">${ic('plus')}Salvar visual atual</button></div>`,
      'Ficam guardados neste navegador');
}

// ---------- fundo ----------
function renderFundoPanel() {
  const t = S.o.background_type;
  let detail = '';
  if (t === 'solid') detail = `<div class="colors">${swatchHTML('background_color', COLOR_LABELS.background_color)}</div>`;
  if (t === 'gradient') {
    const n = S.o.gradient_colors.length;
    detail = `<div class="gcolors">${S.o.gradient_colors.map((c, i) => swatchHTML('g:' + i, `Cor ${i + 1}`, n > 2)).join('')}
        ${n < 4 ? `<button class="btn" id="grad-add">${ic('plus')}Cor</button>` : ''}</div>
      <div class="field"><span class="lbl">Formato</span>${segHTML('gradient_type')}</div>${rangeHTML('gradient_speed')}`;
  }
  if (t === 'image') detail = dropHTML('bgImage') + toggleHTML('background_motion');
  if (t === 'video') detail = dropHTML('bgVideo');
  if (['image', 'video'].includes(t)) detail += `<div class="ranges">${rangeHTML('background_blur')}${rangeHTML('background_dim')}</div>`;
  const vizBody = S.o.visualizer !== 'none'
    ? `<div class="with-color">${segHTML('visualizer')}${swatchHTML('visualizer_color', COLOR_LABELS.visualizer_color)}</div>
       <div class="field"><span class="lbl">Posição</span>${segHTML('visualizer_position')}</div>`
    : segHTML('visualizer');
  $('#panel-fundo').innerHTML =
    groupHTML('Tipo de fundo', segHTML('background_type') + detail) +
    groupHTML('Acabamento', `<div class="toggles">${toggleHTML('grain')}${toggleHTML('vignette')}</div>`) +
    groupHTML('Visualizador', vizBody, 'Reage ao instrumental. Fica embaixo, ou no alto quando a letra está embaixo') +
    groupHTML('Resolução', segHTML('resolution'), '1080p fica mais nítido; 720p gera mais rápido');
}

// ---------- letra ----------
function renderTextoPanel() {
  const font = fontById(S.o.font);
  ensureFont(font.id);
  // Ordem: onde a letra fica, que cara ela tem, tamanho, cores, acabamento e, por fim, a faixa atrás.
  $('#panel-texto').innerHTML =
    groupHTML('Posição na tela', segHTML('position')) +
    groupHTML('Fonte', `<div class="font-row"><button class="fsel" id="font-btn" aria-haspopup="listbox" aria-expanded="false"><span class="v font-sample" style="font-family:'ak-${font.id}',sans-serif">${esc(font.label)}</span><span class="code">${esc(font.vibe)}</span>${ic('chev')}</button>${toggleHTML('uppercase')}</div>`) +
    groupHTML('Tamanho', `<div class="ranges">${rangeHTML('font_size')}${rangeHTML('letter_spacing')}</div>`) +
    groupHTML('Cores', `<div class="colors">${['text_color', 'highlight_color'].map(k => swatchHTML(k, COLOR_LABELS[k])).join('')}</div>`) +
    groupHTML('Contorno e efeitos', `<div class="ranges">${rangeColorHTML('outline_width', 'outline_color')}${rangeColorHTML('shadow', 'shadow_color')}${rangeHTML('glow')}</div>`) +
    groupHTML('Faixa atrás da letra', rangeColorHTML('line_box', 'line_box_color'), 'Ajuda a ler sobre imagens e vídeos');
}
function openFontMenu(btn) {
  S.cfg.fonts.forEach(f => ensureFont(f.id));
  openMenu(btn, {
    label: 'Fonte da letra', current: S.o.font,
    items: S.cfg.fonts.map(f => ({ value: f.id, html: `<span class="font-sample" style="font-family:'ak-${f.id}',sans-serif">${esc(f.label)}</span>`, hint: f.vibe })),
    onPick: id => { S.o.font = id; optionsChanged(true); },
  });
}

// ---------- animação e abertura ----------
function renderAnimPanel() {
  $('#panel-anim').innerHTML =
    groupHTML('Preenchimento', segHTML('fill_mode') + `<p class="hint">${FILL_HINTS[S.o.fill_mode]}</p>`) +
    groupHTML('Movimento', `<div class="toggles">${toggleHTML('word_pop')}${toggleHTML('fade_lines')}${toggleHTML('dim_next')}</div>`) +
    groupHTML('Contagem antes de cada trecho', segHTML('countdown'), 'Aparece nos 3 s antes da letra começar e depois de pausas longas');
}
function renderAberturaPanel() {
  const title = (S.o.title || '').trim(), artist = (S.o.artist || '').trim(), hasTitle = !!(title || artist);
  const styleRow = (styleKey, adornKey) => `<div class="field"><span class="lbl">Animação</span>${segHTML(styleKey)}<p class="hint">${STYLE_HINTS[S.o[styleKey]]}</p></div>
      <div class="field"><span class="lbl">Adorno</span>${segHTML(adornKey)}</div>`;
  $('#panel-abertura').innerHTML =
    groupHTML('Marca One More Song', `<div class="brand-note"><span class="logo-ic"></span><div>Todo vídeo começa com a marca no centro da tela por cerca de 2,5 s. Depois ela encolhe e fica num canto, como marca d'água, até o fim.</div></div>
      <div class="colors">${swatchHTML('brand_color', COLOR_LABELS.brand_color)}${swatchHTML('brand_accent', COLOR_LABELS.brand_accent)}</div>
      <div class="field"><span class="lbl">Canto da marca d'água</span>${segHTML('brand_corner')}</div>`) +
    groupHTML('Abertura do título', (hasTitle
      ? styleRow('title_style', 'title_adornment')
      : `<div class="callout info">${ic('info')}<div>Sem título nem artista, o vídeo vai da marca direto para a letra. <button class="link" data-go="musica">Preencher na etapa 1</button></div></div>`)) +
    groupHTML('Tela final', toggleHTML('outro') + (S.o.outro
      ? `<p class="hint">Depois da última linha: ${hasTitle ? 'título e artista, ' : ''}a marca grande e um convite para “Mais uma?”.</p>${hasTitle ? styleRow('outro_style', 'outro_adornment') : ''}`
      : '<p class="hint">Desligada, o vídeo termina com a última linha da letra.</p>'));
}

const PANELS = { temas: renderThemesPanel, fundo: renderFundoPanel, texto: renderTextoPanel, anim: renderAnimPanel, abertura: renderAberturaPanel };
function renderPanel(name) {
  if (!S.cfg) return;
  const el = $('#panel-' + name);
  // Preserva o foco ao redesenhar (ex.: depois de clicar num botão do seletor segmentado).
  const active = document.activeElement && el.contains(document.activeElement) ? document.activeElement : null;
  const sel = active && (active.dataset.val && active.closest('[data-seg]') ? `[data-seg="${active.closest('[data-seg]').dataset.seg}"] [data-val="${active.dataset.val}"]`
    : active.dataset.toggle ? `[data-toggle="${active.dataset.toggle}"]` : active.id ? '#' + active.id : null);
  PANELS[name]();
  if (sel) el.querySelector(sel)?.focus();
}
function renderVTabs(prev) {
  $$('[data-vtab]').forEach(b => { b.classList.toggle('on', b.dataset.vtab === S.vtab); b.setAttribute('aria-selected', b.dataset.vtab === S.vtab); });
  $$('[data-panel]').forEach(p => { p.hidden = p.dataset.panel !== S.vtab; });
  renderPanel(S.vtab);
  moveTabInk(!!prev);
  // O conteúdo entra deslizando do lado da aba escolhida.
  if (prev && prev !== S.vtab && !reducedMotion()) {
    const order = $$('[data-vtab]').map(b => b.dataset.vtab), el = $('#panel-' + S.vtab);
    el.classList.remove('tab-in-r', 'tab-in-l'); void el.offsetWidth;
    el.classList.add(order.indexOf(S.vtab) > order.indexOf(prev) ? 'tab-in-r' : 'tab-in-l');
  }
}
// Traço embaixo da aba ativa, que desliza de uma aba para outra.
function moveTabInk(animate) {
  const tabs = $('#vtabs'), on = tabs?.querySelector('.tab.on'); if (!on) return;
  let ink = tabs.querySelector('.tab-ink');
  if (!ink) { ink = document.createElement('span'); ink.className = 'tab-ink'; tabs.appendChild(ink); }
  ink.classList.toggle('still', !animate);
  ink.style.left = on.offsetLeft + 'px'; ink.style.width = on.offsetWidth + 'px';
}

// Mudou alguma opção: guarda, redesenha a prévia e o que depende dela.
function optionsChanged(full = false) {
  saveStyle();
  renderStage();
  renderContrast();
  if (full) Object.keys(PANELS).forEach(renderPanel);
}

// ======================================================================
// Prévia ao vivo (aproximação no navegador; a "prévia exata" usa o FFmpeg)
// ======================================================================
const fontsLoaded = {};
function ensureFont(id) {
  if (fontsLoaded[id] || !S.cfg) return fontsLoaded[id];
  const f = fontById(id);
  const face = new FontFace('ak-' + id, `url(${f.url})`);
  fontsLoaded[id] = face.load().then(loaded => { document.fonts.add(loaded); renderStage(); return true; }).catch(() => false);
  return fontsLoaded[id];
}
const U = n => (n * 100 / 1920).toFixed(3) + 'cqw';   // px num quadro 1080p -> unidade da prévia
const POSITION_CENTER = { center: 0.5, bottom: 0.76, top: 0.26 };
function slotYs(fs, position) {
  const gap = fs * 1.5, height = 1080;
  let center = height * POSITION_CENTER[position];
  const half = gap / 2 + fs * 0.6, margin = height * 0.04;
  center = clamp(center, half + margin, height - half - margin);
  if (position === 'center') center = height / 2;
  return [center - gap / 2, center + gap / 2];
}
const hexA = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; };
function sampleLines() {
  const lines = cleanLyrics(S.lyrics);
  return [lines[0] || 'Assim fica a sua legenda', lines[1] || 'linha por linha, no ritmo da voz'];
}

let bgKey = '';
function renderBackground(stage) {
  const o = S.o;
  let media = '';
  const motion = o.background_motion && !reducedMotion() ? ' motion' : '';
  if (o.background_type === 'image' && S.bgImage) media = `<img class="st-media${motion}" src="${S.bgImage.url}" alt="">`;
  if (o.background_type === 'video' && S.bgVideo) media = `<video class="st-media" src="${S.bgVideo.url}" muted loop autoplay playsinline></video>`;
  const key = `${o.background_type}|${media}`;
  let layer = stage.querySelector('#st-bg');
  if (!layer || key !== bgKey) {
    bgKey = key;
    stage.querySelector('#st-bg')?.remove();
    stage.insertAdjacentHTML('afterbegin', `<div class="st-layer" id="st-bg">${media}</div>`);
    layer = stage.querySelector('#st-bg');
  }
  const blur = o.background_blur * 100 / 1920;   // em cqw
  const m = layer.querySelector('.st-media');
  if (m) m.style.filter = blur ? `blur(${blur.toFixed(2)}cqw)` : '';
  if (o.background_type === 'solid') layer.style.background = o.background_color;
  else if (o.background_type === 'gradient') layer.style.background = gradientCss(gradAngle);
  else layer.style.background = media ? '#000' : 'linear-gradient(135deg, #2b2f3a, #4b3b52 60%, #1c1d22)';
}
let gradAngle = 135, lastFrame = 0;
function gradientCss(angle) {
  const c = S.o.gradient_colors, list = c.join(', ');
  switch (S.o.gradient_type) {
    case 'radial': {
      const x = 50 + 22 * Math.cos(angle * Math.PI / 180), y = 50 + 22 * Math.sin(angle * Math.PI / 180);
      return `radial-gradient(circle at ${x.toFixed(1)}% ${y.toFixed(1)}%, ${list})`;
    }
    case 'circular': return `repeating-radial-gradient(circle at 50% 50%, ${list}, ${c[0]} 60%)`;
    case 'spiral': return `conic-gradient(from ${angle.toFixed(1)}deg at 50% 50%, ${list}, ${c[0]})`;
    case 'square': return `linear-gradient(${angle.toFixed(1)}deg, ${list}), linear-gradient(${(angle + 90).toFixed(1)}deg, ${list})`;
    default: return `linear-gradient(${angle.toFixed(1)}deg, ${list})`;
  }
}

function renderStage() {
  if (!S.cfg) return;
  const stage = $('#stage'), o = S.o, font = fontById(o.font);
  ensureFont(font.id); ensureFont('noto-sans');
  renderBackground(stage);
  stage.querySelectorAll(':scope > :not(#st-bg)').forEach(n => n.remove());

  const fs = o.font_size, em = font.em, gap = fs * 1.5;
  const [y0, y1] = slotYs(fs, o.position);
  const tshParts = [];
  if (o.shadow > 0) tshParts.push(`${U(o.shadow)} ${U(o.shadow)} 0 ${hexA(o.shadow_color, 0.69)}`);
  if (o.glow > 0) tshParts.push(`0 0 ${U(o.glow * 1.4)} ${o.outline_color}`, `0 0 ${U(o.glow * 2.8)} ${o.outline_color}`);
  stage.style.setProperty('--txt', o.text_color); stage.style.setProperty('--hl', o.highlight_color);
  stage.style.setProperty('--olc', o.outline_color); stage.style.setProperty('--olw', U(o.outline_width * 2));
  stage.style.setProperty('--tsh', tshParts.join(', ') || 'none');
  stage.style.setProperty('--brand-c', o.brand_color); stage.style.setProperty('--brand-hl', o.brand_accent);
  const fam = `'ak-${font.id}', sans-serif`;
  const textStyle = `font-family:${fam};font-size:${U(fs * em)};letter-spacing:${U(o.letter_spacing)};${o.uppercase ? 'text-transform:uppercase;' : ''}`;

  let html = '';
  if (o.background_dim > 0 && ['image', 'video'].includes(o.background_type)) html += `<div class="st-layer st-dim" style="opacity:${o.background_dim}"></div>`;
  if (o.vignette) html += '<div class="st-layer st-vig"></div>';
  if (o.grain) html += `<div class="st-layer st-grain"${reducedMotion() ? ' style="animation:none"' : ''}></div>`;
  if (o.visualizer !== 'none') {   // mesmas medidas do vídeo: 18% da altura, ou 12% da largura nas laterais
    const side = vizSide(), place = { bottom: 'left:0;right:0;bottom:0;height:18%', top: 'left:0;right:0;top:0;height:18%',
      left: 'top:0;bottom:0;left:0;width:12%;height:100%', right: 'top:0;bottom:0;right:0;left:auto;width:12%;height:100%' }[side];
    html += `<canvas class="st-viz" id="st-viz" style="${place}"></canvas>`;
  }
  pvStart = performance.now(); ensureFont('bungee');
  pvLen = PV_LOOP[S.pv] || 0;
  if (S.pv === 'abertura' && pvJump) {
    pvJump = false; pvLen = PV_LOOP.abertura - BRAND_INTRO + 0.2;
    html += brandHTML('mark') + titleCardHTML('title', fs, em, fam, 540, 0.2);
  } else if (S.pv === 'abertura') {
    html += brandHTML('intro') + titleCardHTML('title', fs, em, fam, 540, BRAND_INTRO);
  } else if (S.pv === 'final') {
    html += outroHTML(fs, em, fam);
  } else {
    html += brandHTML('mark');
    if (o.line_box > 0) {
      const top = y0 - fs * 0.85, bottom = y1 + fs * 0.85;
      html += `<div class="st-box" style="top:${U(top)};height:${U(bottom - top)};background:${hexA(o.line_box_color, o.line_box)}"></div>`;
    }
    let cy = y0 - gap; if (cy < fs * 0.6) cy = y1 + gap;
    if (o.countdown === 'bar') html += `<div class="k-bar" id="k-count" style="top:${U(cy)};width:${U(fs * 4)};height:${U(Math.max(4, fs * 0.14))}"></div>`;
    else if (o.countdown !== 'none') {
      const cfam = o.countdown === 'numbers' ? fam : `'ak-noto-sans', sans-serif`;
      const cem = o.countdown === 'numbers' ? em : fontById('noto-sans').em;
      html += `<div class="k-count" id="k-count" style="top:${U(cy)};font-family:${cfam};font-size:${U(fs * cem)}"></div>`;
    }
    const [l1, l2] = sampleLines();
    const lineHTML = (text, y, id) => `<div class="kl ${o.fill_mode === 'outline' ? 'outline-mode' : ''}" id="${id}" style="top:${U(y)};${textStyle}">${
      text.split(/\s+/).map(w => `<span class="kw"><span class="b">${esc(w)}</span><span class="f" aria-hidden="true">${esc(w)}</span></span>`).join(' ')}</div>`;
    html += lineHTML(l1, y0, 'kl1') + lineHTML(l2, y1, 'kl2');
  }
  html += `<span class="stage-tag">${o.resolution === '1920x1080' ? '1920 × 1080' : '1280 × 720'}</span>`;
  stage.insertAdjacentHTML('beforeend', html);
  // Igual ao vídeo: uma linha larga demais é reduzida para caber em 90% da largura.
  stage.querySelectorAll('.kl, .kt, .tt-wrap').forEach(el => {
    const max = stage.clientWidth * 0.9, w = el.scrollWidth;
    const scale = w > max ? max / w : 1;
    el.style.transform = `translate(-50%, -50%) scale(${scale})`;
  });
  $$('[data-pv]').forEach(b => b.classList.toggle('on', b.dataset.pv === S.pv));
  frame(performance.now(), true);
}
// ---------- abertura da marca, título e tela final ----------
const BRAND = 'ONE MORE SONG', BRAND_INTRO = 2.5;
const PV_LOOP = { abertura: 8.5, final: 7 };
let pvStart = 0, pvLen = 0, pvJump = false;   // pvJump: começa a cena já no título (depois de mudar a animação)
// mode "intro": aparece no centro e vai para o canto; "mark": já parada no canto (marca d'água).
const brandHTML = mode => `<div class="bi ${mode} c-${S.o.brand_corner}"><span class="bi-ring"></span><span class="logo-ic bi-mic"></span>
  <span class="bi-name"><span class="b">${BRAND}</span><span class="f" aria-hidden="true">${BRAND}</span></span></div>`;
function adornHTML(kind) {
  if (kind === 'linhas') return '<span class="tt-line l"></span><span class="tt-line r"></span>';
  if (kind === 'moldura') return '<span class="tt-frame"></span>';
  if (kind === 'notas') return ['♪', '♫', '♪', '♬', '♫', '♪'].map((n, i) => `<span class="tt-note n${i}">${n}</span>`).join('');
  return '';
}
// Bloco de título + artista animado conforme o estilo. "delay" é quando ele começa (s).
function titleCardHTML(kind, fs, em, fam, y, delay) {
  const o = S.o, title = (o.title || '').trim(), artist = (o.artist || '').trim();
  if (!title && !artist) return '';
  const style = o[kind + '_style'], adorn = o[kind + '_adornment'];
  const main = title || artist, sub = title && artist ? artist : '';
  const font = `font-family:${fam};letter-spacing:${U(o.letter_spacing)};${o.uppercase ? 'text-transform:uppercase;' : ''}`;
  let t;
  if (style === 'karaoke') t = `<span class="b" style="color:${o.text_color}">${esc(main)}</span><span class="f" style="color:${o.highlight_color}" aria-hidden="true">${esc(main)}</span>`;
  else if (style === 'maquina') t = [...main].map((c, i) => `<span class="tc" style="animation-delay:calc(var(--d) + ${(i * 0.055).toFixed(3)}s)">${c === ' ' ? '&nbsp;' : esc(c)}</span>`).join('') + '<span class="cur"></span>';
  else t = esc(main);
  const typed = style === 'maquina' ? [...main].length * 0.055 : 0;
  return `<div class="tt-wrap s-${style}${kind === 'outro' ? ' no-out' : ''}" style="top:${U(y)};--d:${delay}s;--sub:${(delay + 0.45 + typed).toFixed(2)}s;--hl:${o.highlight_color};--olc:${o.outline_color};--olw:${U(o.outline_width * 2)}">
    ${style === 'show' ? '<span class="tt-bulbs"></span>' : ''}${adornHTML(adorn)}
    <div class="tt-title" style="${font}font-size:${U(fs * 1.6 * em)};color:${o.highlight_color}">${t}</div>
    ${sub ? `<div class="tt-artist" style="${font}font-size:${U(fs * 0.8 * em)};color:${o.text_color}">${esc(sub)}</div>` : ''}</div>`;
}
function outroHTML(fs, em, fam) {
  if (!S.o.outro) return '<div class="pv-off">Tela final desligada: o vídeo termina com a última linha.</div>';
  const has = (S.o.title || '').trim() || (S.o.artist || '').trim();
  return titleCardHTML('outro', fs, em, fam, has ? 330 : 0, 0.2) +
    `<div class="oc ${has ? '' : 'solo'}"><span class="logo-ic oc-mic"></span>
      <span class="oc-q"><span class="b">Mais uma?</span><span class="f" aria-hidden="true">Mais uma?</span></span>
      <span class="oc-brand">${BRAND}</span></div><div class="st-fadeout"></div>`;
}

// Animação da prévia: 1,5 s de contagem, 4 s cantando a linha de cima, 1 s parada.
const LOOP = 6.5, SING_START = 1.5, SING_END = 5.5;
let rafId = 0;
function startPreviewLoop() {
  cancelAnimationFrame(rafId);
  const loop = now => { frame(now); if (S.view === 'visual') rafId = requestAnimationFrame(loop); };
  rafId = requestAnimationFrame(loop);
}
function frame(now, force) {
  const stage = $('#stage'); if (!stage || !S.cfg) return;
  if (!force && S.pv !== 'letra' && !reducedMotion() && (now - pvStart) / 1000 >= pvLen) { renderStage(); return; }
  const o = S.o, dt = lastFrame ? Math.min(0.1, (now - lastFrame) / 1000) : 0;
  lastFrame = now;
  const still = reducedMotion();
  const t = still ? 3.2 : (now / 1000) % LOOP;
  if (o.background_type === 'gradient' && !still) {
    gradAngle = (gradAngle + dt * o.gradient_speed * 10) % 360;
    const bg = stage.querySelector('#st-bg'); if (bg) bg.style.background = gradientCss(gradAngle);
  }
  drawViz(stage, now, still);
  const l1 = stage.querySelector('#kl1'); if (!l1) return;
  const l2 = stage.querySelector('#kl2');
  const words = [...l1.querySelectorAll('.kw')];
  const total = words.reduce((s, w) => s + w.textContent.length / 2 + 2, 0);
  let acc = SING_START;
  words.forEach(w => {
    const dur = (w.textContent.length / 2 + 2) / total * (SING_END - SING_START);
    const start = acc, end = acc + dur; acc = end;
    let p = clamp((t - start) / dur, 0, 1);
    if (o.fill_mode !== 'sweep') p = t >= start ? 1 : 0;
    w.querySelector('.f').style.clipPath = `inset(-20% ${(100 - p * 100).toFixed(1)}% -20% 0)`;
    w.classList.toggle('sung', t >= start);
    w.classList.toggle('pop', o.word_pop && t >= start && t < start + 0.13);
  });
  const fade = o.fade_lines && !still ? clamp(Math.min(t / 0.25, (LOOP - t) / 0.25), 0, 1) : 1;
  l1.style.opacity = (o.dim_next && t < SING_START ? 0.55 : 1) * fade;
  if (l2) l2.style.opacity = (o.dim_next ? 0.55 : 1) * fade;
  const count = stage.querySelector('#k-count');
  if (count) {
    const visible = t < SING_START;
    count.style.visibility = visible ? 'visible' : 'hidden';
    const step = Math.min(2, Math.floor(t / 0.5));
    if (o.countdown === 'dots') count.textContent = ['• • •', '• •', '•'][step];
    if (o.countdown === 'numbers') count.textContent = String(3 - step);
    if (o.countdown === 'bar') count.style.transform = `translate(-50%, -50%) scaleX(${clamp(1 - t / SING_START, 0, 1).toFixed(3)})`;
  }
}
const vizSide = () => S.o.visualizer_position && S.o.visualizer_position !== 'auto'
  ? S.o.visualizer_position : (S.o.position === 'bottom' ? 'top' : 'bottom');
function drawViz(stage, now, still) {
  const c = stage.querySelector('#st-viz'); if (!c) return;
  const cw = c.clientWidth, ch = c.clientHeight, dpr = devicePixelRatio || 1;
  if (c.width !== Math.round(cw * dpr) || c.height !== Math.round(ch * dpr)) { c.width = Math.round(cw * dpr); c.height = Math.round(ch * dpr); }
  const g = c.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, cw, ch);
  // Desenha sempre uma faixa horizontal com as barras saindo da borda de baixo; nas laterais ela é girada.
  const side = vizSide(), vertical = side === 'left' || side === 'right';
  const w = vertical ? ch : cw, h = vertical ? cw : ch;
  if (side === 'left') g.setTransform(0, dpr, -dpr, 0, cw * dpr, 0);
  if (side === 'right') g.setTransform(0, dpr, dpr, 0, 0, 0);
  g.fillStyle = hexA(S.o.visualizer_color, 0.55);
  const t = still ? 2 : now / 1000, flip = side === 'top';
  if (S.o.visualizer === 'bars') {
    const n = 64, bw = w / n;
    for (let i = 0; i < n; i++) {
      const d = Math.abs(i - n / 2 + 0.5) / (n / 2);   // graves no meio, como no vídeo
      const amp = clamp((1 - d) * (0.55 + 0.45 * Math.sin(t * 6 + i * 1.7) * Math.sin(t * 2.3 + i * 0.4)) + 0.05, 0.04, 1);
      const bh = amp * h;
      g.fillRect(i * bw, flip ? 0 : h - bh, bw * 0.75, bh);
    }
  } else {
    g.beginPath();
    for (let x = 0; x <= w; x += 2) {
      const a = (Math.sin(x * 0.05 + t * 9) * Math.sin(x * 0.013 - t * 3) + Math.sin(x * 0.21 + t * 17) * 0.3) * h * 0.38;
      g.moveTo(x, h / 2 - Math.abs(a)); g.lineTo(x, h / 2 + Math.abs(a));
    }
    g.strokeStyle = hexA(S.o.visualizer_color, 0.55); g.lineWidth = 1.5; g.stroke();
  }
}

// ---------- contraste ----------
function luminance(hex) {
  const n = parseInt(hex.slice(1), 16);
  return [n >> 16 & 255, n >> 8 & 255, n & 255].map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; })
    .reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
}
const contrast = (a, b) => { const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
function renderContrast() {
  const o = S.o, el = $('#contrast');
  let msg = '';
  const helped = o.outline_width >= 2 || o.line_box >= 0.35;
  if (['image', 'video'].includes(o.background_type)) {
    if (!helped && o.background_dim < 0.3) msg = 'Sobre imagem ou vídeo, a letra fica mais fácil de ler com contorno, faixa atrás da letra ou fundo escurecido.';
  } else {
    const bgs = o.background_type === 'gradient' ? o.gradient_colors : [o.background_color];
    const worst = Math.min(...bgs.flatMap(b => [contrast(o.text_color, b), contrast(o.highlight_color, b)]));
    if (worst < 2.2 && !helped) msg = 'A letra pode ficar difícil de ler: há pouco contraste entre as cores da letra e o fundo. Aumente o contorno ou escolha cores mais diferentes.';
  }
  el.innerHTML = msg ? `<div class="callout warning">${ic('alert')}<div>${msg}</div></div>` : '';
}

// ---------- prévia exata ----------
function sourcePayload() {
  return { mode: S.mode, audio: S.audio?.id, vocals: S.vocals?.id, instrumental: S.instrumental?.id };
}
function optionsPayload() {
  const o = { ...S.o, gradient_colors: [...S.o.gradient_colors] };
  if (S.bgImage) o.background_image_id = S.bgImage.id;
  if (S.bgVideo) o.background_video_id = S.bgVideo.id;
  return o;
}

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
        if (S.storage) loadStorage();
      }
      if (job.state === 'error' && was !== 'error') toast(esc(job.error), 'error');
      renderJob();
      if (job.state !== was) renderStepper();
    } catch (e) { /* servidor ocupado: tenta de novo */ }
    pollJob();
  }, 700);
}
const STAGES = [['Separando a voz', 0, 0.55], ['Sincronizando a letra', 0.55, 0.75], ['Gerando a legenda', 0.75, 0.78], ['Gerando o vídeo', 0.78, 1]];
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
    const list = STAGES.map(([label, from, to], i) => {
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
    <p class="hint">Os arquivos ficam na pasta <span class="mono">output/</span>. O .ass é a legenda, para ajustes finos num editor como o Aegisub.</p>
    <div class="result-actions"><button class="btn lg" data-go="visual">${ic('palette')}Ajustar o visual e gerar de novo</button>
      <button class="btn lg primary" id="new-song">${ic('mic')}Karaokêtizar outra música</button></div>`;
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

// ======================================================================
// SINCRONIZAÇÃO ASSISTIDA
// ======================================================================
const player = {
  el: null,
  bind(url) {
    if (this.el) this.el.pause();
    this.el = new Audio(url);
    this.el.preload = 'auto';
    this.el.addEventListener('loadedmetadata', () => { drawWave(); refreshSync(); });
    this.el.addEventListener('ended', () => refreshSync());
    this.el.addEventListener('pause', () => refreshSync());
    this.el.addEventListener('play', () => tick());
  },
  get dur() { return this.el && isFinite(this.el.duration) ? this.el.duration : 0; },
  get playing() { return !!this.el && !this.el.paused; },
  now() { return this.el ? this.el.currentTime : 0; },
  play() { this.el?.play().catch(() => toast('Não consegui tocar o áudio.', 'error')); },
  pause() { this.el?.pause(); },
  toggle() { this.playing ? this.pause() : this.play(); },
  seek(t) { if (this.el) { this.el.currentTime = clamp(t, 0, this.dur || t); refreshSync(); } },
};
const sync = { loaded: false, loading: false, sourceKey: null, ids: '', lyricsKey: '', lines: [], marks: {}, ends: {}, current: 0, hold: null, errors: {} };
let syncRaf = 0;
function tick() {
  cancelAnimationFrame(syncRaf);
  const loop = () => { refreshSync(); if (player.playing) syncRaf = requestAnimationFrame(loop); };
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
      lines: data.lines, marks: {}, ends: {}, current: 0, hold: null, errors: {} });
    player.bind(data.audio_url);
    toast(`${data.lines.length} linhas carregadas. Aperte Enter para tocar e Enter de novo no começo de cada linha.`, 'info');
  } catch (e) { toast(esc(e.message), 'error'); }
  sync.loading = false;
  renderSync(); renderStepNav();
  $('#lines')?.focus({ preventScroll: true });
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
  $('#sync-player').innerHTML = `
    <div class="ch"><div class="grow"><h2 class="ct">${ic('voice')}Ouça e marque</h2><p class="cs" id="sync-status"></p></div>
      <button class="btn sm ghost" id="undo" data-tip="Desfaz a última marcação" data-key="⌫">${ic('undo')}Desfazer</button></div>
    <div class="transport">
      <button class="playbtn" id="play" aria-label="Tocar" data-tip="Tocar / pausar" data-key="Espaço"></button>
      <button class="btn icon ghost" id="rw" aria-label="Voltar 3 segundos" data-tip="Voltar 3 s" data-key="←">${ic('back')}</button>
      <button class="btn icon ghost" id="ff" aria-label="Avançar 3 segundos" data-tip="Avançar 3 s" data-key="→">${ic('fwd')}</button>
      <div class="scrub" id="scrub" role="slider" aria-label="Posição na música" tabindex="-1"><canvas id="wave"></canvas><span class="head" id="head"></span></div>
      <span class="clock"><b id="clock-now">0:00.00</b> <span class="muted" id="clock-dur">/ ${fmtShort(player.dur)}</span></span>
    </div>
    <div class="progress-line"><span class="muted num" id="sync-count"></span><div class="bar"><i id="sync-bar"></i></div></div>
    <div class="lines" id="lines" tabindex="0" aria-label="Linhas da letra. Enter marca, Espaço toca ou pausa.">
      ${sync.lines.map((l, i) => `<div class="ln" data-i="${i}"><span class="n">${i + 1}</span><span class="tm"></span><span class="tx">${esc(l)}</span></div>`).join('')}
    </div>
    <div class="keys">
      <span><span class="kbd">Enter</span>marca o início</span><span><span class="kbd">Enter</span> segurado marca o fim</span>
      <span><span class="kbd">Espaço</span>toca/pausa</span><span><span class="kbd">⌫</span>desfaz</span>
      <span><span class="kbd">←</span><span class="kbd">→</span>3 s</span><span>Clique numa linha para marcá-la de novo</span>
    </div>`;
  drawWave();
  renderMarksTable();
  refreshSync(true);
}
function drawWave() {
  // Sem decodificar o áudio inteiro: as marcas da letra aparecem como traços sobre uma faixa neutra.
  const c = $('#wave'); if (!c) return;
  const r = c.getBoundingClientRect(), dpr = devicePixelRatio || 1;
  c.width = Math.max(1, r.width * dpr); c.height = Math.max(1, r.height * dpr);
  const g = c.getContext('2d'), cs = getComputedStyle(document.documentElement);
  g.fillStyle = cs.getPropertyValue('--surface-hover'); g.fillRect(0, c.height / 2 - 2 * dpr, c.width, 4 * dpr);
  const dur = player.dur; if (!dur) return;
  g.fillStyle = cs.getPropertyValue('--primary');
  for (const [i, t] of Object.entries(sync.marks)) {
    const x = t / dur * c.width, end = i in sync.ends ? sync.ends[i] / dur * c.width : x + 2 * dpr;
    g.fillRect(x, c.height * 0.2, Math.max(2 * dpr, end - x), c.height * 0.6);
  }
}
function refreshSync(scroll) {
  if (S.view !== 'marcar' || !sync.loaded || !$('#lines')) return;
  const t = player.now(), dur = player.dur;
  $('#clock-now').textContent = fmtTime(t);
  $('#clock-dur').textContent = '/ ' + fmtShort(dur);
  $('#head').style.left = dur ? `calc(${(t / dur * 100).toFixed(3)}% - 1px)` : '0';
  $('#play').innerHTML = ic(player.playing ? 'pause' : 'play');
  $('#play').setAttribute('aria-label', player.playing ? 'Pausar' : 'Tocar');
  let playing = -1;
  for (const [i, v] of Object.entries(sync.marks)) if (v <= t && (playing < 0 || v >= sync.marks[playing])) playing = +i;
  $$('.ln').forEach(el => {
    const i = +el.dataset.i;
    el.classList.toggle('current', i === sync.current);
    el.classList.toggle('marked', i in sync.marks);
    el.classList.toggle('playing', i === playing && player.playing);
    el.classList.toggle('holding', !!sync.hold && sync.hold.line === i);
    el.querySelector('.tm').innerHTML = i in sync.marks ? fmtTime(sync.marks[i]) + (i in sync.ends ? ` <em>→ ${fmtTime(sync.ends[i])}</em>` : '') : '—';
  });
  const n = Object.keys(sync.marks).length, total = sync.lines.length;
  $('#sync-status').textContent = sync.current < total ? `Próxima: linha ${sync.current + 1} · “${sync.lines[sync.current]}”` : 'Todas as linhas marcadas';
  $('#sync-count').textContent = `${n} de ${total} linhas`;
  $('#sync-bar').style.width = (n / total * 100) + '%';
  if (scroll !== false) { const cur = document.querySelector(`.ln[data-i="${sync.current}"]`); if (cur) cur.scrollIntoView({ block: 'nearest' }); }
}
function syncChanged() { renderMarksTable(); refreshSync(); drawWave(); renderStepNav(); }
function mark() {
  if (sync.current >= sync.lines.length) return -1;
  const t = Math.round(player.now() * 100) / 100, cur = sync.current;
  // Uma marcação nova invalida as que ficariam fora de ordem.
  for (const k of Object.keys(sync.marks)) { const i = +k; if ((i < cur && sync.marks[k] >= t) || (i > cur && sync.marks[k] <= t)) delete sync.marks[k]; }
  for (const k of Object.keys(sync.ends)) { const i = +k; if (!(k in sync.marks) || i === cur || (i < cur && sync.ends[k] > t)) delete sync.ends[k]; }
  sync.marks[cur] = t; sync.current += 1;
  syncChanged();
  return cur;
}
function markEnd(i) {
  if (!(i in sync.marks)) return;
  const t = Math.round(player.now() * 100) / 100;
  const later = Object.entries(sync.marks).filter(([k]) => +k > i).map(([, v]) => v);
  if (t <= sync.marks[i] || later.some(v => v < t)) return;
  sync.ends[i] = t; syncChanged();
}
function undo() {
  if (sync.current === 0) return;
  sync.current -= 1; delete sync.marks[sync.current]; delete sync.ends[sync.current];
  syncChanged();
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
    sync.hold = null;
    if (!player.playing) player.play();
    else { const i = mark(); if (i >= 0) { sync.hold = { line: i, since: performance.now() }; refreshSync(); } }
  } else if (ev.code === 'Space') player.toggle();
  else if (ev.code === 'Backspace') undo();
  else if (ev.code === 'Escape') player.pause();
  else if (ev.code === 'ArrowLeft') player.seek(player.now() - 3);
  else if (ev.code === 'ArrowRight') player.seek(player.now() + 3);
  const box = $('#lines'); if (box && document.activeElement !== box) box.focus({ preventScroll: true });
}
function onSyncKeyUp(ev) {
  if (!sync.hold || (ev.code !== 'Enter' && ev.code !== 'NumpadEnter')) return;
  ev.preventDefault();
  if (performance.now() - sync.hold.since >= 400) markEnd(sync.hold.line);   // segurou: marca o fim da linha
  sync.hold = null; refreshSync(false);
}
function renderMarksTable() {
  const body = $('#marks-body'); if (!body) return;
  body.innerHTML = sync.lines.map((l, i) => `
    <tr data-row="${i}"><td class="n">${i + 1}</td>
      <td><input data-cell="s" data-i="${i}" value="${i in sync.marks ? fmtTime(sync.marks[i]) : ''}" placeholder="—" aria-label="Início da linha ${i + 1}"></td>
      <td><input data-cell="e" data-i="${i}" value="${i in sync.ends ? fmtTime(sync.ends[i]) : ''}" placeholder="—" aria-label="Fim da linha ${i + 1}"></td>
      <td class="lyr" title="${esc(l)}">${esc(l)}</td></tr>`).join('');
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

// ======================================================================
// ARMAZENAMENTO
// ======================================================================
async function loadStorage() {
  try { S.storage = await api('/api/storage'); } catch (e) { toast(esc(e.message), 'error'); return; }
  renderStorage();
}
function renderStorage() {
  const st = S.storage; if (!st) return;
  const cache = st.cache, output = st.output, models = st.models.bytes, total = cache.bytes + output.bytes + models;
  if (S.view !== 'armazenamento') return;
  $('#st-pill').innerHTML = `${ic('folder')}${fmtBytes(cache.bytes + output.bytes)} podem ser liberados`;
  $('#st-total').textContent = `${fmtBytes(total)} no total, contando os modelos de IA`;
  const pct = b => total ? (b / total * 100).toFixed(2) + '%' : '0%';
  $('#st-share').innerHTML = `<i style="width:${pct(models)};background:var(--line-strong)"></i><i style="width:${pct(cache.bytes)};background:var(--primary)"></i><i style="width:${pct(output.bytes)};background:var(--beacon)"></i>`;
  $('#st-legend').innerHTML = `<span class="lg"><i style="background:var(--line-strong)"></i>Modelos de IA · ${fmtBytes(models)}</span><span class="lg"><i style="background:var(--primary)"></i>Cache das músicas · ${fmtBytes(cache.bytes)}</span><span class="lg"><i style="background:var(--beacon)"></i>Vídeos gerados · ${fmtBytes(output.bytes)}</span>`;
  const plural = (n, a, b) => `${n} ${n === 1 ? a : b}`;
  $('#kpis').innerHTML = `
    <div class="card kpi"><span class="klabel">${ic('music')}Cache das músicas</span><span class="big">${fmtBytes(cache.bytes)}</span>
      <span class="badge b-neutral" style="align-self:flex-start">${plural(cache.count, 'música', 'músicas')}</span>
      <p>Guarda a voz e o instrumental separados e a letra sincronizada, para gerar de novo em segundos. Depois de apagar, a próxima geração de cada música leva cerca de 1 minuto a mais.</p>
      <div class="foot"><button class="btn danger" data-clear="cache">${ic('trash')}Apagar cache</button></div></div>
    <div class="card kpi"><span class="klabel">${ic('film')}Vídeos gerados</span><span class="big">${fmtBytes(output.bytes)}</span>
      <span class="badge b-neutral" style="align-self:flex-start">${plural(output.count, 'arquivo', 'arquivos')}</span>
      <p>Os vídeos e as legendas .ass da pasta <span class="mono">output/</span>. Baixe o que quiser guardar antes de apagar.</p>
      <div class="foot"><button class="btn danger" data-clear="output">${ic('trash')}Apagar vídeos</button></div></div>
    <div class="card kpi"><span class="klabel">${ic('brain')}Modelos de IA</span><span class="big">${fmtBytes(models)}</span>
      <span class="badge b-positive" style="align-self:flex-start">${ic('check')}Protegidos</span>
      <p>Separação de voz, transcrição e alinhamento, baixados na primeira geração. Ficam na pasta <span class="mono">models/</span> e nunca são apagados por aqui.</p></div>`;
}
function askClear(kind) {
  const it = S.storage?.[kind];
  if (!it || !it.count) { toast('Não há nada para apagar.', 'info'); return; }
  const what = kind === 'cache' ? `o cache de ${it.count} música${it.count === 1 ? '' : 's'}` : `${it.count} arquivo${it.count === 1 ? '' : 's'} de vídeo e legenda`;
  confirmDialog({
    title: kind === 'cache' ? 'Apagar o cache das músicas?' : 'Apagar os vídeos gerados?',
    body: `Vai apagar ${what} (${fmtBytes(it.bytes)}). Não dá para desfazer.`,
    ok: 'Sim, apagar',
    onOk: async () => {
      if (S.job && ['queued', 'running'].includes(S.job.state)) toast('Esperando a geração em andamento terminar para apagar…', 'info');
      try {
        const res = await api('/api/storage/clear', { method: 'POST', body: { kind } });
        S.storage = res.storage; renderStorage();
        toast(`Apagado: ${fmtBytes(res.freed)} liberados.`, 'ok');
      } catch (e) { toast(esc(e.message), 'error'); }
    },
  });
}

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
  if (t.dataset.go) return go(t.dataset.go);
  if (t.dataset.step) return go(t.dataset.step);
  if (t.dataset.syncmode) return setSyncMode(t.dataset.syncmode);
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
    optionsChanged();
    return;
  }
  if (t.dataset.val && t.closest('[data-seg]')) {
    const name = t.closest('[data-seg]').dataset.seg;
    S.o[name] = t.dataset.val;
    if (/^title_/.test(name)) { S.pv = 'abertura'; pvJump = true; }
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
    if (theme) { applyTheme_(theme); toast(`Tema “${esc(theme.name)}” aplicado.`, 'ok'); }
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
    case 'play': player.toggle(); $('#lines')?.focus({ preventScroll: true }); break;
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
  const ln = e.target.closest('.ln'); if (!ln) return;
  sync.current = +ln.dataset.i;
  if (sync.current in sync.marks) player.seek(Math.max(0, sync.marks[sync.current] - 2));
  $('#lines').focus({ preventScroll: true }); refreshSync();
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
    } catch (err) { sync.errors[i] = err.message; t.classList.add('bad'); }
    validateMarks(); refreshSync(false); drawWave();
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

// ======================================================================
// Início
// ======================================================================
async function init() {
  hydrateIcons(document);
  applyTheme();
  document.fonts?.ready.then(equalizeSteps);
  try {
    S.cfg = await api('/api/config');
  } catch (e) {
    document.querySelector('.views').insertAdjacentHTML('afterbegin', `<div class="pane"><div class="step-h"><div class="callout danger">${ic('alert')}<div>Não consegui falar com o servidor do One More Song. Ele está aberto? Rode <span class="mono">.venv/bin/python server.py</span> e recarregue a página.</div></div></div></div>`);
    return;
  }
  S.defaults = { ...S.cfg.defaults, gradient_colors: [...S.cfg.defaults.gradient_colors], language: 'auto' };
  const saved = store.json(STYLE_KEY, {});
  S.o = { ...S.defaults, ...Object.fromEntries(Object.entries(saved).filter(([k]) => k in S.defaults)), title: '', artist: '' };
  S.o.gradient_colors = [...(S.o.gradient_colors || S.defaults.gradient_colors)];
  if (!S.cfg.fonts.some(f => f.id === S.o.font)) S.o.font = S.defaults.font;
  if (['image', 'video', 'cover'].includes(S.o.background_type)) S.o.background_type = S.defaults.background_type;  // o arquivo não fica guardado (e a capa do álbum deixou de existir)
  S.lyrics = store.get('ak-lyrics') || '';
  $('#lyrics').value = S.lyrics;
  renderSource(); renderSyncMode(); renderLang(); renderJob();
  try {   // retoma uma geração que já estava rodando (ex.: a página foi recarregada)
    const { job } = await api('/api/jobs/active');
    if (job) { S.job = { ...job, origin: S.syncMode === 'assistida' ? 'sync' : 'gerar' }; renderJob(); pollJob(); }
  } catch (e) { /* sem geração em andamento */ }
  go(location.hash.slice(1) || 'inicio', { silent: true });
}
init();
})();
