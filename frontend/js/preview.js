/* One More Song: Prévia ao vivo do vídeo no navegador (aproximação do que o FFmpeg desenha). */

import { $, $$, clamp, cleanLyrics, esc, ic, reducedMotion } from './util.js';
import { S, fontById } from './state.js';
import { pop } from './ui.js';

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
function slotYs(fs, position) {
  const gap = fs * 1.5, height = 1080;
  let center = height * S.cfg.layout.position_center[position];   // mesmas posições do vídeo (ass/layout.py)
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
    pvJump = false; pvLen = PV_LOOP.abertura - brandIntro() + 0.2;
    html += brandHTML('mark') + titleCardHTML('title', fs, em, fam, 540, 0.2);
  } else if (S.pv === 'abertura') {
    html += brandHTML('intro') + titleCardHTML('title', fs, em, fam, 540, brandIntro());
  } else if (S.pv === 'final') {
    html += outroHTML(fs, em, fam);
  } else if (S.pv === 'pausa') {
    html += brandHTML('mark') + pauseHTML(fs, em, fam, (y0 + y1) / 2);
  } else {
    html += brandHTML('mark');
    if (o.line_box > 0) {
      const top = y0 - fs * 0.85, bottom = y1 + fs * 0.85;
      html += `<div class="st-box" style="top:${U(top)};height:${U(bottom - top)};background:${hexA(o.line_box_color, o.line_box)}"></div>`;
    }
    let cy = y0 - gap; if (cy < fs * 0.6) cy = y1 + gap;
    // contagem: mesmas formas do vídeo (pontos, números, pílula, bolinha)
    const cd = `top:${U(cy)};`;
    if (o.countdown === 'dots') html += `<div class="cd cd-dots" style="${cd}--r:${U(fs * 0.14)};--gap:${U(fs * 0.62)}"><i></i><i></i><i></i></div>`;
    if (o.countdown === 'numbers') html += `<div class="cd cd-num" style="${cd}font-family:${fam};font-size:${U(fs * em)};--ring:${U(fs * 1.44)}"><span class="ring"></span><b>3</b></div>`;
    if (o.countdown === 'bar') html += `<div class="cd cd-bar" style="${cd}width:${U(fs * 4)};height:${U(Math.max(4, fs * 0.16))}"><i class="track"></i><i class="glow"></i><i class="fill"></i></div>`;
    if (o.countdown === 'ball') html += `<div class="cd-ball" style="--r:${U(fs * 0.17)}"></div>`;
    const [l1, l2] = sampleLines();
    const lineHTML = (text, y, id) => `<div class="kl ${o.fill_mode === 'jump' ? 'jump' : ''}" id="${id}" style="top:${U(y)};${textStyle}">${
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
  $('#pv-pausa').hidden = !o.pause_counter;
  if (S.pv === 'pausa' && !o.pause_counter) { S.pv = 'letra'; return renderStage(); }
  $$('[data-pv]').forEach(b => b.classList.toggle('on', b.dataset.pv === S.pv));
  frame(performance.now(), true);
}
// ---------- abertura da marca, título e tela final ----------
const BRAND = 'ONE MORE SONG';
const brandIntro = () => S.cfg.layout.brand_seconds;   // duração da marca no começo do vídeo (ass/timeline.py)
const PV_LOOP = { abertura: 8.5, final: 7, pausa: 6 };
let pvStart = 0, pvLen = 0, pvJump = false;   // pvJump: começa a cena já no título (depois de mudar a animação)
// A próxima volta da prévia da abertura começa já no título (depois de trocar a animação dele).
function previewFromTitle() { pvJump = true; }
// mode "intro": aparece no centro e vai para o canto; "mark": já parada no canto (marca d'água).
const brandHTML = mode => `<div class="bi ${mode} c-${S.o.brand_corner}"><span class="bi-ring"></span><span class="logo-ic bi-mic"></span>
  <span class="bi-name"><span class="b">${BRAND}</span><span class="f" aria-hidden="true">${BRAND}</span></span></div>`;
function adornHTML(kind) {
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
    <div class="tt-title" style="${font}font-size:${U(fs * 1.6 * em)};color:${o.highlight_color}">${t}${adorn === 'sublinhado' ? '<span class="tt-under"><i class="bar"></i></span>' : ''}</div>
    ${sub ? `<div class="tt-artist" style="${font}font-size:${U(fs * 0.8 * em)};color:${o.text_color}">${esc(sub)}</div>` : ''}</div>`;
}
function pauseHTML(fs, em, fam, y) {
  return `<div class="pz" style="top:${U(y)};--fs:${U(fs * em)}">
    <div class="pz-label" style="top:${U(-fs * 0.62)}"><span class="pz-note">♪</span>INSTRUMENTAL</div>
    <div class="pz-num" id="pz-num" style="font-family:${fam}">12</div>
    <div class="pz-bar" style="top:${U(fs * 0.8)};width:${U(fs * 2.6)};height:${U(Math.max(3, fs * 0.06))}"><i></i></div></div>`;
}
function outroHTML(fs, em, fam) {
  if (!S.o.outro) return '<div class="pv-off">Tela final desligada: o vídeo termina com a última linha.</div>';
  const has = (S.o.title || '').trim() || (S.o.artist || '').trim();
  return titleCardHTML('outro', fs, em, fam, has ? 330 : 0, 0.2) +
    `<div class="oc ${has ? '' : 'solo'}"><span class="logo-ic oc-mic"></span>
      <span class="oc-q"><span class="b">Mais uma?</span><span class="f" aria-hidden="true">Mais uma?</span></span>
      <span class="oc-brand">${BRAND}</span></div><div class="st-fadeout"></div>`;
}

// Animação da prévia: 3 s de contagem (como no vídeo), 4 s cantando a linha de cima, 1 s parada.
const LOOP = 8, SING_START = 3, SING_END = 7;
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
  if (S.pv === 'pausa') return framePause(stage, still ? 2.5 : (now - pvStart) / 1000);
  const l1 = stage.querySelector('#kl1'); if (!l1) return;
  const l2 = stage.querySelector('#kl2');
  const words = [...l1.querySelectorAll('.kw')];
  const total = words.reduce((s, w) => s + w.textContent.length / 2 + 2, 0);
  const jump = o.fill_mode === 'jump', lift = 0.2 / fontById(o.font).em;   // pulo = 20% do tamanho da letra no vídeo
  let acc = SING_START;
  words.forEach(w => {
    const dur = (w.textContent.length / 2 + 2) / total * (SING_END - SING_START);
    const start = acc, end = acc + dur; acc = end;
    let p = clamp((t - start) / dur, 0, 1);
    if (o.fill_mode !== 'sweep') p = t >= start ? 1 : 0;
    w.querySelector('.f').style.clipPath = `inset(-20% ${(100 - p * 100).toFixed(1)}% -20% 0)`;
    w.classList.toggle('sung', t >= start);
    if (jump) {   // sobe desacelerando, desce acelerando e amassa um pouco ao cair (igual ao vídeo)
      const j = Math.min(0.32, Math.max(0.16, dur)), up = j * 0.42, e = t - start;
      let y = 0, sx = 1, sy = 1;
      if (e >= 0 && e < up) { const u = e / up; y = 1 - (1 - u) * (1 - u); }
      else if (e >= up && e < j) { const d = (e - up) / (j - up); y = 1 - d * d; }
      else if (e >= j && e < j + 0.14) { const k = (e - j) / 0.14; sx = 1.07 - 0.07 * k; sy = 0.9 + 0.1 * k; }
      const pop = o.word_pop && e >= 0 && e < j ? 1 + 0.18 * y : 1;
      w.style.transform = `translateY(${(-y * lift).toFixed(3)}em) scale(${(sx * pop).toFixed(3)}, ${(sy * pop).toFixed(3)})`;
    } else {
      w.style.transform = '';
      w.classList.toggle('pop', o.word_pop && t >= start && t < start + 0.13);
    }
  });
  const fade = o.fade_lines && !still ? clamp(Math.min(t / 0.25, (LOOP - t) / 0.25), 0, 1) : 1;
  l1.style.opacity = (o.dim_next && t < SING_START ? 0.55 : 1) * fade;
  if (l2) l2.style.opacity = (o.dim_next ? 0.55 : 1) * fade;
  frameCountdown(stage, still ? 1.4 : t, l1);
}
const ease = (a, b, k) => a + (b - a) * clamp(k, 0, 1);
// Contagem na prévia: a mesma coreografia do vídeo (onemoresong/ass/countdown.py), segundo a segundo.
function frameCountdown(stage, t, l1) {
  const kind = S.o.countdown, on = t < 3;
  if (kind === 'dots') {
    stage.querySelectorAll('.cd-dots i').forEach((dot, k) => {
      const d = k * 0.09, out = 3 - k;
      let s = 0, a = 1;
      if (t < d) s = 0; else if (t < d + 0.18) s = ease(0, 1.18, (t - d) / 0.18); else if (t < d + 0.3) s = ease(1.18, 1, (t - d - 0.18) / 0.12);
      else if (t < out - 0.26) s = 1; else if (t < out - 0.15) s = ease(1, 1.5, (t - out + 0.26) / 0.11);
      else if (t < out) { s = ease(1.5, 0, (t - out + 0.15) / 0.15); a = 1 - (t - out + 0.15) / 0.15; } else s = 0;
      dot.style.transform = `scale(${s.toFixed(3)})`; dot.style.opacity = a.toFixed(2);
    });
  }
  const num = stage.querySelector('.cd-num');
  if (num) {
    num.style.visibility = on ? 'visible' : 'hidden';
    const f = t % 1, b = num.querySelector('b'), ring = num.querySelector('.ring');
    b.textContent = String(3 - Math.min(2, Math.floor(t)));
    const s = f < 0.28 ? ease(2.1, 1.25, 1 - (1 - f / 0.28) ** 2) : f > 0.76 ? ease(1.25, 0.85, (f - 0.76) / 0.24) : 1.25;
    const a = f < 0.14 ? f / 0.14 : f > 0.76 ? 1 - (f - 0.76) / 0.24 : 1;
    b.style.transform = `scale(${s.toFixed(3)})`; b.style.opacity = a.toFixed(2);
    ring.style.transform = `translate(-50%, -50%) scale(${ease(0.55, 1.7, f / 0.65).toFixed(3)})`;
    ring.style.opacity = f < 0.65 ? (0.37 * (1 - f / 0.65)).toFixed(2) : '0';
  }
  const bar = stage.querySelector('.cd-bar');
  if (bar) {
    bar.style.visibility = on ? 'visible' : 'hidden';
    const k = 1 - clamp((t - 0.2) / 2.8, 0, 1);
    bar.querySelectorAll('.fill, .glow').forEach(el => { el.style.transform = `scaleX(${k.toFixed(3)})`; });
  }
  const ball = stage.querySelector('.cd-ball');
  if (ball && l1) {
    const w0 = l1.querySelector('.kw'); if (!w0) return;
    const sr = stage.getBoundingClientRect(), wr = w0.getBoundingClientRect();
    const size = parseFloat(getComputedStyle(l1).fontSize) / fontById(S.o.font).em;   // tamanho "do vídeo" em px da prévia
    const r = size * 0.17, xw = wr.left + wr.width / 2 - sr.left, ground = wr.top - sr.top + wr.height * 0.2 - r;
    const xs = [0, 1, 2, 3].map(i => xw - size * 2.4 + size * 0.8 * i), hs = [0.95, 0.8, 0.65].map(h => h * size);
    let x, y, sx = 1, sy = 1, a = 1;
    if (t < 3) {
      const hop = Math.floor(t), s = t - hop;
      x = ease(xs[hop], xs[hop + 1], s); y = ground - 4 * hs[hop] * s * (1 - s);
      if (s < 0.09) { sx = ease(1.18, 1, s / 0.09); sy = ease(0.84, 1, s / 0.09); }
      if (t < 0.18) a = t / 0.18;
    } else if (t < 3.26) {
      x = xs[3]; y = ground; const k = (t - 3) / 0.26; sx = ease(1.3, 1, k * 2); sy = ease(0.7, 1, k * 2); a = 1 - k;
    } else a = 0;
    ball.style.opacity = a.toFixed(2);
    if (a > 0) ball.style.transform = `translate(${(x - r).toFixed(1)}px, ${(y - r).toFixed(1)}px) scale(${sx.toFixed(3)}, ${sy.toFixed(3)})`;
  }
}
// Contador da pausa longa na prévia: 12, 11, 10... com a linha se esvaziando.
function framePause(stage, t) {
  const n = stage.querySelector('#pz-num'); if (!n) return;
  const value = String(12 - Math.min(5, Math.floor(t)));
  if (n.textContent !== value) { n.textContent = value; n.classList.remove('in'); void n.offsetWidth; n.classList.add('in'); }
  const fill = stage.querySelector('.pz-bar i'); if (fill) fill.style.transform = `scaleX(${(1 - t / 6).toFixed(3)})`;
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

export { ensureFont, optionsPayload, previewFromTitle, renderContrast, renderStage, sourcePayload, startPreviewLoop };
