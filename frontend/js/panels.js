/* One More Song: Etapa Visual: temas, fundo, letra, animação e abertura. */

import { $, $$, esc, ic, reducedMotion, store } from './util.js';
import { S, SONG_KEYS, THEMES_KEY, fontById, saveStyle } from './state.js';
import { getColor, helpHTML, openMenu, placePop, pop, toast } from './ui.js';
import { dropHTML } from './source.js';
import { ensureFont, renderContrast, renderStage } from './preview.js';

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
  fill_mode: [['sweep', 'Desliza'], ['word', 'Palavra inteira'], ['jump', 'Palavra que sobe']],
  countdown: [['dots', 'Pontos'], ['numbers', '3 2 1'], ['bar', 'Pílula'], ['ball', 'Bolinha'], ['none', 'Nenhuma']],
  title_style: [['cinema', 'Cinema'], ['karaoke', 'Karaokê'], ['maquina', 'Máquina de escrever'], ['show', 'Show']],
  title_adornment: [['none', 'Nenhum'], ['sublinhado', 'Sublinhado'], ['notas', 'Notas'], ['moldura', 'Moldura']],
  outro_style: [['cinema', 'Cinema'], ['karaoke', 'Karaokê'], ['maquina', 'Máquina de escrever'], ['show', 'Show']],
  outro_adornment: [['none', 'Nenhum'], ['sublinhado', 'Sublinhado'], ['notas', 'Notas'], ['moldura', 'Moldura']],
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
  background_motion: 'Zoom lento', grain: 'Grão de filme', vignette: 'Vinheta', uppercase: 'Tudo em maiúsculas',
  word_pop: 'A palavra cantada cresce', fade_lines: 'Entrada e saída suaves', dim_next: 'Próxima linha apagada',
  outro: 'Tela final', pause_counter: 'Contador nas pausas longas',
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
    <div class="rh"><label class="lbl" for="r-${name}">${r.label}</label></div>
    <div class="rl"><input type="range" id="r-${name}" data-range="${name}" min="${min}" max="${max}" step="${r.step}" value="${v}" style="--p:${((v - min) / (max - min) * 100).toFixed(1)}%">
      <output class="val" for="r-${name}" data-val-of="${name}">${r.fmt(v)}</output></div></div>`;
}
const toggleHTML = (name, disabled = false) => `<button class="toggle" role="switch" data-toggle="${name}" aria-checked="${!!S.o[name]}" ${disabled ? 'disabled' : ''}>
  <span class="tx"><b>${TOGGLES[name]}</b></span><span class="sw"></span></button>`;
const swatchHTML = (key, label, removable = false) => `<div class="swatch">
  <button class="chip" style="background:${getColor(key)}" data-cpick="${key}" data-label="${esc(label)}" aria-haspopup="dialog" aria-expanded="false" aria-label="Escolher cor: ${esc(label)}"></button>
  <div class="tx"><span>${esc(label)}</span><input value="${getColor(key)}" data-hex="${key}" maxlength="7" spellcheck="false" aria-label="Código da cor: ${esc(label)}"></div>
  ${removable ? `<button class="rm" data-grad-rm="${key.slice(2)}" aria-label="Remover cor">${ic('x')}</button>` : ''}</div>`;
const rangeColorHTML = (name, key) => `<div class="with-color">${rangeHTML(name)}${swatchHTML(key, COLOR_LABELS[key])}</div>`;
const groupHTML = (title, body, help = '') => `<div class="group"><div class="gh"><h3>${title}${help ? helpHTML(help) : ''}</h3></div>${body}</div>`;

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
    title_adornment: 'sublinhado', outro_adornment: 'sublinhado', background_type: 'gradient', gradient_colors: ['#1A0B3B', '#5B1A7A', '#FF4F8B'], gradient_type: 'linear', gradient_speed: 1,
    font: 'anton', uppercase: true, letter_spacing: 2, text_color: '#FFFFFF', highlight_color: '#3DF5FF', outline_color: '#1A0B3B', outline_width: 4,
    glow: 6, visualizer: 'bars', visualizer_color: '#FF4F8B', vignette: true } },
  { id: 'bar', name: 'Bar de karaokê', desc: 'Tela azul e amarelo clássico', o: {
    background_type: 'solid', background_color: '#0A1F8F', font: 'noto-sans', text_color: '#FFFFFF', highlight_color: '#FFD400',
    outline_color: '#000000', outline_width: 6, countdown: 'numbers' } },
  { id: 'cinema', name: 'Cinema', desc: 'Legenda embaixo, fundo preto', o: {
    title_adornment: 'sublinhado', outro_adornment: 'sublinhado', background_type: 'solid', background_color: '#000000', font: 'archivo-black', uppercase: true, letter_spacing: 2,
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
function applyVideoTheme(theme) {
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
    groupHTML('Temas prontos', `<div class="themes-grid">${PRESET_THEMES.map(t => tile(t, false)).join('')}</div>`, 'temas') +
    groupHTML('Meus temas',
      (mine.length ? `<div class="themes-grid">${mine.map((t, i) => tile(t, true, i)).join('')}</div>` : '') +
      `<div class="save-theme"><input class="input" id="theme-name" placeholder="Nome do tema, ex.: Aniversário" maxlength="40"><button class="btn" id="theme-save">${ic('plus')}Salvar visual atual</button></div>`,
      'meus-temas');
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
    groupHTML('Tipo de fundo', segHTML('background_type') + detail, 'fundo') +
    groupHTML('Acabamento', `<div class="toggles">${toggleHTML('grain')}${toggleHTML('vignette')}</div>`, 'acabamento') +
    groupHTML('Visualizador', vizBody, 'visualizador') +
    groupHTML('Resolução', segHTML('resolution'), 'resolucao');
}

// ---------- letra ----------
function renderTextoPanel() {
  const font = fontById(S.o.font);
  ensureFont(font.id);
  // Ordem: onde a letra fica, que cara ela tem, tamanho, cores, acabamento e, por fim, a faixa atrás.
  $('#panel-texto').innerHTML =
    groupHTML('Posição na tela', segHTML('position'), 'posicao') +
    groupHTML('Fonte', `<div class="font-row"><button class="fsel" id="font-btn" aria-haspopup="listbox" aria-expanded="false"><span class="v font-sample" style="font-family:'ak-${font.id}',sans-serif">${esc(font.label)}</span><span class="code">${esc(font.vibe)}</span>${ic('chev')}</button>${toggleHTML('uppercase')}</div>`, 'fonte') +
    groupHTML('Tamanho', `<div class="ranges">${rangeHTML('font_size')}${rangeHTML('letter_spacing')}</div>`, 'tamanho') +
    groupHTML('Cores', `<div class="colors">${['text_color', 'highlight_color'].map(k => swatchHTML(k, COLOR_LABELS[k])).join('')}</div>`, 'cores') +
    groupHTML('Contorno e efeitos', `<div class="ranges">${rangeColorHTML('outline_width', 'outline_color')}${rangeColorHTML('shadow', 'shadow_color')}${rangeHTML('glow')}</div>`, 'efeitos') +
    groupHTML('Faixa atrás da letra', rangeColorHTML('line_box', 'line_box_color'), 'faixa');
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
    groupHTML('Preenchimento', segHTML('fill_mode'), 'preenchimento') +
    groupHTML('Movimento', `<div class="toggles">${toggleHTML('word_pop')}${toggleHTML('fade_lines')}${toggleHTML('dim_next')}</div>`, 'movimento') +
    groupHTML('Contagem antes de cada trecho', segHTML('countdown'), 'contagem') +
    groupHTML('Pausas longas', `<div class="toggles">${toggleHTML('pause_counter')}</div>`, 'pausa');
}
function renderAberturaPanel() {
  const title = (S.o.title || '').trim(), artist = (S.o.artist || '').trim(), hasTitle = !!(title || artist);
  const styleRow = (styleKey, adornKey) => `<div class="field"><span class="lbl">Animação</span>${segHTML(styleKey)}</div>
      <div class="field"><span class="lbl">Adorno</span>${segHTML(adornKey)}</div>`;
  $('#panel-abertura').innerHTML =
    groupHTML('Marca One More Song', `<div class="colors">${swatchHTML('brand_color', COLOR_LABELS.brand_color)}${swatchHTML('brand_accent', COLOR_LABELS.brand_accent)}</div>
      <div class="field"><span class="lbl">Canto da marca d'água</span>${segHTML('brand_corner')}</div>`, 'marca') +
    groupHTML('Abertura do título', (hasTitle
      ? styleRow('title_style', 'title_adornment')
      : `<div class="callout info">${ic('info')}<div>Sem título nem artista, o vídeo vai da marca direto para a letra. <button class="link" data-go="musica">Preencher na etapa 1</button></div></div>`), 'abertura-titulo') +
    groupHTML('Tela final', toggleHTML('outro') + (S.o.outro && hasTitle ? styleRow('outro_style', 'outro_adornment') : ''), 'tela-final');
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
  if (pop) placePop();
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

export { PRESET_THEMES, RANGES, applyVideoTheme, moveTabInk, openFontMenu, optionsChanged, renderPanel, renderVTabs };
