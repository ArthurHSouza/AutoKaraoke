/* One More Song: Notificações, diálogo, menus, ajuda "?", seletor de cor e dicas. */

import { $, $$, clamp, esc, ic } from './util.js';
import { S } from './state.js';
import { optionsChanged } from './panels.js';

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
  if (!document.contains(pop.anchor)) return closePop();   // o painel foi redesenhado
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

// ---------- ajuda: "?" que abre um balão com a explicação detalhada ----------
const HELP = {
  audio: ['Áudio', `<p><b>Música completa:</b> envie a música como ela é (MP3, WAV, FLAC, M4A ou OGG). O programa separa a voz do instrumental com IA: o instrumental vai para o vídeo e a voz serve só para sincronizar a letra. Na primeira vez leva cerca de 1 minuto; depois fica guardado no cache e as próximas gerações da mesma música são rápidas.</p>
    <p><b>Vocal e instrumental separados:</b> use quando você já tem as faixas (stems oficiais, versão instrumental, ou separadas no Moises/UVR). Nada é separado: o instrumental vai como está e o vocal só sincroniza. As duas faixas precisam ter a mesma duração e começar no mesmo ponto (diferença de no máximo 0,5 s), senão a letra sai fora de sincronia.</p>`],
  sobre: ['Título e artista', `<p>Opcionais. Quando preenchidos, aparecem no começo do vídeo, logo depois da marca One More Song, com a animação escolhida na etapa Visual (aba "Abertura e final").</p>
    <p>Se o canto começa logo e não há introdução suficiente, o programa acrescenta alguns segundos de silêncio no começo e desloca áudio e letra juntos, então a sincronia não muda. O título também pode voltar na tela final.</p>`],
  sync: ['Como sincronizar a letra', `<p><b>Automática:</b> o programa encaixa cada palavra na voz sozinho. Com a letra colada é bem preciso e o texto sai exatamente como você escreveu; sem letra, ela é transcrita pela IA (bom para testar, menos preciso).</p>
    <p><b>Assistida:</b> para músicas em que a voz é baixa, abafada ou com muitos efeitos e a automática erra. Você ouve a música e aperta Enter no começo de cada linha (etapa "Marcar linhas"); o programa encaixa as palavras entre as marcações. A letra passa a ser obrigatória.</p>`],
  letra: ['Letra', `<p>Cada linha do texto vira uma linha na tela. Linhas vazias e marcações como [Refrão] ou [Chorus] são ignoradas.</p>
    <p>Pode colar direto do Genius: o programa remove "You might also like", "Embed" e as letras disfarçadas que o site insere.</p>
    <p>Na sincronização automática a letra é opcional (vazia = transcrição); na assistida ela é obrigatória, porque é ela que você marca.</p>`],
  idioma: ['Idioma da letra', `<p>No automático o idioma é detectado pelo áudio. Escolha manualmente quando a detecção errar (por exemplo, uma música em inglês cantada com sotaque).</p>
    <p>O encaixe da letra colada só entende o alfabeto latino. Para japonês, coreano e outros alfabetos, deixe a letra vazia e use a transcrição.</p>`],
  marcar: ['Marcar as linhas', `<p>Aperte <b>Enter</b> para tocar a música e <b>Enter</b> de novo no começo de cada linha. A linha fica na tela enquanto o Enter está apertado e passa para a próxima quando você solta; aparece "✓ Linha N" com o tempo.</p>
    <ul><li><b>Segurar Enter</b> até a linha acabar marca também o fim: a frase fica com uma borda piscando enquanto você segura e, quando a borda ganha brilho, soltar marca o fim. Ajuda em vogais arrastadas ("oh yeeeah") e antes de pausas;</li>
    <li><b>Espaço</b> toca ou pausa; <b>Backspace</b> desfaz; <b>←/→</b> voltam ou avançam 3 s;</li>
    <li>clicar numa linha (no Foco, na Lista ou na tabela) volta um pouco antes dela, mostra "3 2 1" e toca, para remarcar.</li></ul>
    <p><b>Foco</b> mostra a linha a marcar grande no meio, com a anterior e as próximas em volta; <b>Lista</b> mostra todas, para revisar. <b>0,75×</b> deixa a música mais lenta para trechos rápidos (os tempos continuam os da música).</p>
    <p>Dá para marcar só algumas linhas (o início de cada estrofe, por exemplo): o programa encaixa as palavras entre as marcações. Quanto mais linhas marcadas, mais preciso fica.</p>`],
  marcacoes: ['Tabela de marcações', `<p>Uma linha por verso da letra, com o início e o fim (opcional) marcados. Para corrigir, digite o tempo em segundos (83.5) ou em minutos:segundos (1:23.5), ou passe o mouse e use <b>−</b> e <b>+</b> para ajustar 0,1 s.</p>
    <p><b>Duração:</b> quanto tempo a linha fica, até o fim marcado ou até a próxima marcação. <b>▶</b> toca só aquela linha, para conferir. Clicar no número ou no texto escolhe a linha para remarcar.</p>
    <p>A linha a marcar fica com borda azul e a que está tocando, destacada. A tabela avisa na hora se uma marcação ficou fora de ordem ou se um fim ficou antes do início; nesse caso não dá para seguir até corrigir.</p>`],
  visual: ['Visual do vídeo', `<p>Comece por um tema pronto e ajuste o que quiser nas abas. As escolhas ficam guardadas neste navegador para a próxima vez.</p>
    <p>A prévia à direita é ao vivo e aproximada: o vídeo é desenhado pelo FFmpeg e pode variar um pouco (principalmente no gradiente). Use os botões acima dela para ver a abertura, a letra e o final.</p>`],
  previa: ['Prévia', `<p>Animação ao vivo de como o vídeo vai ficar, refeita a cada mudança. É uma aproximação feita no navegador; o vídeo final é desenhado pelo FFmpeg e pode ter pequenas diferenças.</p>
    <p><b>Abertura:</b> a marca e o título. <b>Letra:</b> uma linha sendo cantada, com a contagem antes. <b>Final:</b> a tela final. <b>Pausa:</b> o contador das pausas longas (quando ligado). O botão no canto abre em tela cheia.</p>`],
  temas: ['Temas prontos', `<p>Cada tema troca de uma vez o fundo, a fonte, as cores, os efeitos e as animações da abertura e do final. Depois de aplicar, dá para ajustar qualquer detalhe nas outras abas.</p>
    <p>O tema "Clássico" é o visual original do programa.</p>`],
  'meus-temas': ['Meus temas', `<p>Salva o visual atual (fundo, letra, animações, abertura e final) com um nome, para aplicar de novo com um clique. Os temas ficam guardados neste navegador; em outro navegador ou computador eles não aparecem.</p>`],
  fundo: ['Tipo de fundo', `<p><b>Cor:</b> fundo liso. <b>Gradiente:</b> de 2 a 4 cores que se movem devagar, em cinco formatos, com velocidade ajustável (0 deixa parado). <b>Imagem:</b> recortada para 16:9, com zoom lento opcional. <b>Vídeo:</b> repete em loop até o fim da música.</p>
    <p>Imagem e vídeo podem ser desfocados e escurecidos, o que ajuda a letra a se destacar.</p>`],
  acabamento: ['Acabamento', `<p><b>Grão de filme:</b> uma textura leve e animada, como película. <b>Vinheta:</b> escurece as bordas e chama o olhar para o centro. Valem para qualquer tipo de fundo.</p>`],
  visualizador: ['Visualizador', `<p>Ondas ou barras que reagem ao instrumental, na cor escolhida. As barras são espelhadas: graves no meio, agudos nas pontas.</p>
    <p><b>Posição:</b> embaixo, no alto, na esquerda ou na direita (nas laterais ele fica em pé). No automático fica embaixo, ou no alto quando a letra está embaixo, para não ficar por cima dela.</p>`],
  resolucao: ['Resolução', `<p><b>1080p</b> (1920 × 1080) fica mais nítido e é o padrão. <b>720p</b> (1280 × 720) gera mais rápido e o arquivo fica menor.</p>`],
  posicao: ['Posição na tela', `<p>Onde o par de linhas da letra fica: no alto, no meio (o padrão) ou embaixo. A letra sempre respeita uma margem de 4% da borda.</p>`],
  fonte: ['Fonte', `<p>Oito fontes livres, cada uma com um estilo (o nome aparece escrito na própria fonte no menu). As linhas largas demais para a tela são reduzidas só o necessário para caber.</p>
    <p><b>Tudo em maiúsculas</b> vale para a letra, o título e o artista.</p>`],
  tamanho: ['Tamanho', `<p><b>Tamanho da fonte:</b> em pixels numa tela 1080p (o padrão é 100; em 720p é proporcional). <b>Espaço entre letras:</b> afasta ou aproxima as letras (valores negativos aproximam).</p>`],
  cores: ['Cores', `<p><b>Legenda:</b> a cor da letra que ainda não foi cantada. <b>Destaque:</b> a cor que pinta a letra conforme ela é cantada. Escolha cores bem diferentes do fundo: a prévia avisa quando o contraste está baixo.</p>`],
  efeitos: ['Contorno e efeitos', `<p><b>Contorno:</b> a borda em volta das letras (padrão 6 px), na cor ao lado; ajuda muito a ler sobre imagens. <b>Sombra:</b> uma cópia deslocada atrás da letra, na cor ao lado. <b>Brilho (neon):</b> desfoca o contorno e cria um halo; usa a cor do contorno, então combine com um contorno colorido.</p>`],
  faixa: ['Faixa atrás da letra', `<p>Uma faixa semitransparente atrás das duas linhas, enquanto há letra na tela. Ajuda a ler sobre imagens e vídeos movimentados. A opacidade vai de 0 (sem faixa) a 90%, na cor ao lado.</p>`],
  preenchimento: ['Preenchimento', `<p><b>Desliza:</b> a cor de destaque avança pela palavra no ritmo do canto (o clássico do karaokê). <b>Palavra inteira:</b> cada palavra muda de cor de uma vez quando começa a ser cantada. <b>Palavra que sobe:</b> cada palavra dá um pequeno pulo quando é cantada (sobe, desce e amassa um pouco ao cair) e muda para a cor de destaque.</p>`],
  movimento: ['Movimento', `<p><b>A palavra cantada cresce:</b> ela aumenta um pouco e volta, no tempo do canto. <b>Entrada e saída suaves:</b> as linhas aparecem e somem com fade. <b>Próxima linha apagada:</b> a linha que vem depois fica mais clara até começar a ser cantada, para o olhar seguir a que está sendo cantada.</p>`],
  contagem: ['Contagem antes de cada trecho', `<p>Aparece nos 3 segundos antes da letra começar e depois de cada pausa de 5 s ou mais, para avisar quando voltar a cantar.</p>
    <p><b>Pontos:</b> três bolinhas que se apagam uma por segundo, com um pulso. <b>3 2 1:</b> cada número entra grande, assenta e uma onda se abre atrás. <b>Pílula:</b> uma barra com brilho que se esvazia das pontas para o centro. <b>Bolinha:</b> a bolinha clássica de karaokê quica três vezes e cai na primeira palavra exatamente quando ela começa a ser cantada.</p>`],
  pausa: ['Contador nas pausas longas', `<p>Quando o fim de uma linha e o começo da próxima ficam a 10 s ou mais de distância (um solo, por exemplo), aparece no lugar da letra "INSTRUMENTAL" e os segundos que faltam para voltar a cantar, com uma linha que se esvazia.</p>
    <p>Numa <b>introdução longa</b> (10 s ou mais entre o fim do título e a primeira linha), aparece o mesmo contador com "INTRODUÇÃO".</p>
    <p>Ele some quando entra a contagem normal, 3 s antes do canto; não substitui essa contagem.</p>
    <p>Depois da última linha aparece "FIM DA LETRA · Acabou!" até a tela final ou o fim da música (num final instrumental longo, com a linha que se esvazia mostrando quanto falta). Se a tela final entra logo depois da última linha, o aviso não aparece.</p>`],
  marca: ['Marca One More Song', `<p>Todo vídeo começa com a marca no centro: o microfone aparece, o nome se pinta como uma linha de karaokê e, aos 2,5 s, tudo encolhe para o canto escolhido, onde fica como marca d'água semitransparente até o fim (ou até a tela final). A marca sempre aparece.</p>
    <p><b>Cor da marca:</b> o microfone e o nome. <b>Cor que pinta o nome:</b> a varredura do nome (e do "Mais uma?" da tela final). <b>Canto:</b> onde fica a marca d'água; escolha um canto livre do visualizador.</p>`],
  'abertura-titulo': ['Abertura do título', `<p>Como o título e o artista entram, logo depois da marca. <b>Cinema:</b> as letras chegam espaçadas e desfocadas e se juntam devagar. <b>Karaokê:</b> o título se pinta como uma linha cantada. <b>Máquina de escrever:</b> as letras aparecem uma a uma, com cursor piscando. <b>Show:</b> o título acende dentro de uma moldura de lâmpadas.</p>
    <p><b>Adorno:</b> <b>Sublinhado</b> (um traço que se desenha do centro para fora), <b>Notas</b> musicais flutuando ou <b>Moldura</b> que se desenha em volta.</p>
    <p>O título fica até 6 s numa introdução longa; numa curta, o programa acrescenta silêncio no começo.</p>`],
  'tela-final': ['Tela final', `<p>Depois da última linha aparecem o título e o artista (se houver, com a animação e o adorno escolhidos aqui), o microfone grande e um convite: "Mais uma?". Ela fica pelo menos 6 s e escurece no fim.</p>
    <p>Se a música acabar logo depois da última linha, o vídeo ganha alguns segundos de silêncio no fim. Num final instrumental longo, ela aparece só nos últimos 10 s. Desligada, o vídeo termina com a última linha.</p>`],
  armazenamento: ['Armazenamento', `<p><b>Cache das músicas:</b> a voz e o instrumental separados e a letra sincronizada, para gerar de novo em segundos. Apagar faz a próxima geração de cada música levar cerca de 1 minuto a mais.</p>
    <p><b>Vídeos gerados:</b> os vídeos e as legendas da pasta output/. <b>Modelos de IA:</b> baixados na primeira geração e nunca apagados por aqui.</p>
    <p>Apagar nunca toca nas suas músicas originais. Se uma geração estiver rodando, a limpeza espera ela terminar.</p>`],
  publicar: ['Publicar no YouTube', `<p><b>Thumbnail:</b> escolha um dos 4 estilos; a imagem mostrada é exatamente a que vai para o YouTube (1280×720). O estilo <b>Capa</b> precisa da capa do álbum: ela vem do MP3 quando existe, ou você envia uma imagem.</p>
    <p><b>Textos:</b> o título, a descrição (português e inglês, com o aviso de direitos autorais) e as tags são montados a partir da música e da banda. Pode editar; <b>Voltar ao padrão</b> desfaz.</p>
    <p><b>Subir à mão:</b> baixe o vídeo e a thumbnail, abra o YouTube e cole os textos com os botões <b>Copiar</b>.</p>
    <p><b>Envio direto:</b> fica desligado até o Google aprovar a auditoria do projeto, porque vídeos enviados pela API por um projeto não verificado ficam travados como privados para sempre.</p>`],
  arquivos: ['Arquivos gerados', `<p>O vídeo (.mp4) e a legenda (.ass) ficam na pasta output/ do programa. A legenda pode ser aberta num editor como o Aegisub para ajustes finos de tempo ou texto.</p>`],
};
const helpHTML = key => `<button type="button" class="help" data-help="${key}" aria-label="Ajuda: ${esc(HELP[key][0])}" aria-haspopup="dialog" aria-expanded="false">?</button>`;
function openHelp(btn) {
  if (pop && pop.anchor === btn) return closePop();
  const [title, body] = HELP[btn.dataset.help];
  const el = document.createElement('div');
  el.className = 'hpop'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-label', title);
  el.innerHTML = `<div class="hp-h"><b>${esc(title)}</b><button class="btn sm ghost icon" data-hp-close aria-label="Fechar">${ic('x')}</button></div><div class="hp-b">${body}</div>`;
  el.addEventListener('click', e => { if (e.target.closest('[data-hp-close]')) closePop(true); });
  openPop(btn, el, { type: 'help' });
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

export { PRESETS, confirmDialog, getColor, helpHTML, normHex, openColor, openHelp, openMenu, placePop, pop, setColor, tip, toast };
