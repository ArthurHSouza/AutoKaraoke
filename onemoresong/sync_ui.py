"""Sincronização assistida: o usuário ouve a música e marca o início das linhas com a tecla Enter
(Espaço só toca/pausa). Segurar o Enter até o fim da linha marca também onde ela termina.

O marcador é um gr.HTML com JavaScript próprio. O Python envia {audio, lines} como valor do
componente; o JavaScript devolve as marcações como dados de evento (trigger('input', {marks})),
sem alterar o valor, para o player não ser recriado no meio da música.
"""

from __future__ import annotations

import json
import re
from urllib.parse import quote

HEADERS = ["Linha", "Início (s)", "Fim (s)", "Letra"]

_TIME = re.compile(r"^\s*(?:(\d+):)?(\d+(?:[.,]\d+)?)\s*$")


def audio_url(path: str) -> str:
    """URL pela qual o navegador baixa o áudio enviado (rota de arquivos do Gradio)."""
    return "/gradio_api/file=" + quote(str(path))


def player_value(audio_path: str, lines: list[str]) -> str:
    return json.dumps({"audio": audio_url(audio_path), "lines": lines}, ensure_ascii=False)


def parse_time(text) -> float | None:
    """'83.5', '83,5' ou '1:23.5' -> segundos; vazio -> None."""
    if text is None or (isinstance(text, float) and text != text):  # None ou NaN
        return None
    if isinstance(text, (int, float)):
        return float(text)
    text = str(text).strip()
    if not text:
        return None
    match = _TIME.match(text)
    if not match:
        raise ValueError(f"Tempo inválido: {text!r}. Use segundos (83.5) ou minutos:segundos (1:23.5).")
    minutes, seconds = match.groups()
    return int(minutes or 0) * 60 + float(seconds.replace(",", "."))


def format_time(seconds: float) -> str:
    minutes, rest = divmod(seconds, 60)
    return f"{int(minutes)}:{rest:05.2f}"


def _clean_marks(marks: dict | None) -> dict[int, float]:
    return {int(k): float(v) for k, v in (marks or {}).items() if v is not None}


def rows_from_marks(lines: list[str], marks: dict, ends: dict | None = None) -> list[list]:
    """Tabela (linha, início, fim, letra) a partir das marcações {índice: segundos} vindas do JS."""
    starts, stops = _clean_marks(marks), _clean_marks(ends)
    cell = lambda d, i: format_time(d[i]) if i in d else ""
    return [[i + 1, cell(starts, i), cell(stops, i), text] for i, text in enumerate(lines)]


def _row_time(row: list, column: int, position: int) -> float | None:
    seconds = parse_time(row[column]) if len(row) > column + 1 else None  # a última coluna é a letra
    if seconds is not None and seconds < 0:
        raise ValueError(f"Tempo negativo na linha {position + 1}.")
    return seconds


def marks_from_rows(rows: list[list]) -> tuple[dict[int, float], dict[int, float]]:
    """(inícios, fins) {índice da linha: segundos} a partir da tabela; células vazias são ignoradas."""
    anchors: dict[int, float] = {}
    ends: dict[int, float] = {}
    for position, row in enumerate(rows):
        start, end = _row_time(row, 1, position), _row_time(row, 2, position)
        if end is not None and start is None:
            raise ValueError(f"A linha {position + 1} tem fim, mas não tem início.")
        if start is not None:
            anchors[position] = start
        if end is not None:
            if end <= start:
                raise ValueError(f"O fim da linha {position + 1} ({format_time(end)}) precisa ficar "
                                 f"depois do início ({format_time(start)}).")
            ends[position] = end
    ordered = sorted(anchors.items())
    for (i1, t1), (i2, t2) in zip(ordered, ordered[1:]):
        if t2 <= t1:
            raise ValueError(
                f"As marcações precisam estar em ordem: a linha {i2 + 1} ({format_time(t2)}) "
                f"não pode começar antes da linha {i1 + 1} ({format_time(t1)})."
            )
        if i1 in ends and ends[i1] > t2:
            raise ValueError(
                f"O fim da linha {i1 + 1} ({format_time(ends[i1])}) passa do início "
                f"da linha {i2 + 1} ({format_time(t2)})."
            )
    return anchors, ends


HTML_TEMPLATE = '<div class="ak-root"></div>'

CSS_TEMPLATE = """
.ak-root { display: flex; flex-direction: column; gap: 10px; }
.ak-root audio { width: 100%; }
.ak-help { font-size: 0.9em; opacity: 0.85; line-height: 1.5; }
.ak-help kbd { border: 1px solid var(--border-color-primary); border-radius: 4px; padding: 0 5px; font-size: 0.9em; }
.ak-empty { padding: 24px; text-align: center; opacity: 0.7; }
.ak-lines { max-height: 420px; overflow-y: auto; border: 1px solid var(--border-color-primary);
            border-radius: 8px; padding: 6px; outline: none; }
.ak-lines:focus { box-shadow: 0 0 0 2px var(--color-accent); }
.ak-line { display: flex; gap: 12px; padding: 5px 8px; border-radius: 6px; cursor: pointer; }
.ak-line:hover { background: var(--background-fill-secondary); }
.ak-time { font-family: monospace; min-width: 70px; white-space: nowrap; opacity: 0.6; }
.ak-line.marked .ak-time { opacity: 1; }
.ak-line.current { outline: 2px solid var(--color-accent); }
.ak-line.playing { background: var(--color-accent); color: white; }
.ak-status { font-size: 0.9em; }
"""

JS_ON_LOAD = r"""
let lines = [], marks = {}, ends = {}, current = 0, audio = null, box = null, hold = null;
const HOLD_MS = 400;  // Enter segurado por mais que isto marca também o fim da linha

function esc(s) {
  return String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
}
function fmt(t) {
  const m = Math.floor(t / 60), s = (t - m * 60).toFixed(2).padStart(5, '0');
  return m + ':' + s;
}
function emit() { trigger('input', {marks: marks, ends: ends}); }

function refresh() {
  if (!box) return;
  const t = audio ? audio.currentTime : 0;
  let playing = -1;
  for (const [i, v] of Object.entries(marks)) {
    if (v <= t && (playing < 0 || v >= marks[playing])) playing = Number(i);
  }
  box.querySelectorAll('.ak-line').forEach(el => {
    const i = Number(el.dataset.i);
    el.classList.toggle('current', i === current);
    el.classList.toggle('marked', i in marks);
    el.classList.toggle('playing', i === playing && audio && !audio.paused);
    el.querySelector('.ak-time').textContent =
      i in marks ? fmt(marks[i]) + (i in ends ? ' → ' + fmt(ends[i]) : '') : '—';
  });
  const status = element.querySelector('.ak-status');
  if (status) {
    const n = Object.keys(marks).length;
    status.textContent = `${n} de ${lines.length} linhas marcadas` +
      (current < lines.length ? ` · próxima: linha ${current + 1}` : ' · todas marcadas');
  }
  const cur = box.querySelector(`.ak-line[data-i="${current}"]`);
  if (cur) cur.scrollIntoView({block: 'nearest'});
}

function now() { return Math.round(audio.currentTime * 100) / 100; }

// Marca o início da linha atual e avança. Devolve o índice marcado (ou -1).
function mark() {
  if (current >= lines.length) return -1;
  const t = now();
  // Uma marcação nova invalida as que ficariam fora de ordem.
  for (const k of Object.keys(marks)) {
    const i = Number(k);
    if ((i < current && marks[k] >= t) || (i > current && marks[k] <= t)) delete marks[k];
  }
  for (const k of Object.keys(ends)) {
    const i = Number(k);
    if (!(k in marks) || i === current || (i < current && ends[k] > t)) delete ends[k];
  }
  marks[current] = t;
  current += 1;
  emit(); refresh();
  return current - 1;
}

// Enter solto depois de segurado: marca o fim da linha (se não passar da próxima marcação).
function markEnd(i) {
  if (!(i in marks)) return;
  const t = now();
  const later = Object.entries(marks).filter(([k]) => Number(k) > i).map(([, v]) => v);
  if (t <= marks[i] || later.some(v => v < t)) return;
  ends[i] = t;
  emit(); refresh();
}

function undo() {
  if (current === 0) return;
  current -= 1;
  delete marks[current];
  delete ends[current];
  emit(); refresh();
}

// Enter marca (segurado, marca também o fim da linha); Espaço só toca/pausa (antes o Espaço
// fazia as duas coisas e às vezes pausava em vez de marcar).
function onKey(ev) {
  if (!audio || !box) return;
  const handled = ['Enter', 'NumpadEnter', 'Space', 'Backspace', 'Escape', 'ArrowLeft', 'ArrowRight'];
  if (!handled.includes(ev.code)) return;
  ev.preventDefault(); ev.stopPropagation();
  if (ev.repeat && !ev.code.startsWith('Arrow')) return;  // segurar Enter não gera várias marcações
  if (ev.code === 'Enter' || ev.code === 'NumpadEnter') {
    hold = null;
    if (audio.paused) { audio.play(); }
    else { const i = mark(); if (i >= 0) hold = {line: i, since: performance.now()}; }
  }
  else if (ev.code === 'Space') { if (audio.paused) audio.play(); else audio.pause(); }
  else if (ev.code === 'Backspace') undo();
  else if (ev.code === 'Escape') audio.pause();
  else if (ev.code === 'ArrowLeft') audio.currentTime = Math.max(0, audio.currentTime - 3);
  else if (ev.code === 'ArrowRight') audio.currentTime += 3;
  if (document.activeElement !== box) box.focus({preventScroll: true});
}

function onKeyUp(ev) {
  if (!audio || !hold || (ev.code !== 'Enter' && ev.code !== 'NumpadEnter')) return;
  ev.preventDefault(); ev.stopPropagation();
  if (performance.now() - hold.since >= HOLD_MS) markEnd(hold.line);
  hold = null;
}

function setup() {
  let data = {};
  try { data = JSON.parse(props.value || '{}'); } catch (e) { data = {}; }
  lines = data.lines || []; marks = {}; ends = {}; current = 0; hold = null;
  const root = element.querySelector('.ak-root') || element;
  if (!lines.length || !data.audio) {
    root.innerHTML = '<div class="ak-empty">Envie a música e cole a letra na aba <b>Gerar</b>, ' +
                     'depois clique em <b>Carregar letra e música</b>.</div>';
    box = null; audio = null;
    return;
  }
  root.innerHTML = `
    <audio controls preload="auto" src="${esc(data.audio)}"></audio>
    <div class="ak-help">Clique na lista e aperte <kbd>Enter</kbd> para tocar. Com a música tocando,
      aperte <kbd>Enter</kbd> no <b>início de cada linha</b>. Para marcar também o <b>fim</b>, segure o
      <kbd>Enter</kbd> enquanto a linha é cantada e solte quando ela acabar (ajuda em vogais arrastadas,
      como um “oh yeeeah”, e antes de pausas). <kbd>Espaço</kbd> toca/pausa, <kbd>Backspace</kbd> desfaz,
      <kbd>←</kbd>/<kbd>→</kbd> voltam/avançam 3 s, <kbd>Esc</kbd> pausa.
      Clique numa linha para marcá-la de novo.</div>
    <div class="ak-status"></div>
    <div class="ak-lines" tabindex="0">
      ${lines.map((l, i) => `<div class="ak-line" data-i="${i}"><span class="ak-time">—</span><span>${esc(l)}</span></div>`).join('')}
    </div>`;
  audio = root.querySelector('audio');
  box = root.querySelector('.ak-lines');
  audio.addEventListener('timeupdate', refresh);
  audio.addEventListener('pause', refresh);
  // Depois de usar os controles do player, o foco volta para a lista: assim as teclas
  // continuam marcando, em vez de irem para o controle nativo do <audio>.
  for (const evName of ['play', 'pause', 'seeked']) {
    audio.addEventListener(evName, () => { if (document.activeElement === audio) box.focus({preventScroll: true}); });
  }
  box.addEventListener('click', ev => {
    const el = ev.target.closest('.ak-line');
    if (!el) return;
    current = Number(el.dataset.i);
    if (current in marks) audio.currentTime = Math.max(0, marks[current] - 2);
    box.focus(); refresh();
  });
  if (!root.dataset.akKeys) {  // root sobrevive a setup(): registra o atalho uma vez só
    root.dataset.akKeys = '1';
    root.addEventListener('keydown', onKey, true);  // captura: vale também com o foco no <audio>
    root.addEventListener('keyup', onKeyUp, true);
  }
  emit(); refresh();
}

watch('value', setup);
setup();
"""
