/* One More Song: Tela de armazenamento: espaço usado e limpeza. */

import { $, api, esc, fmtBytes, ic } from './util.js';
import { S } from './state.js';
import { confirmDialog, toast } from './ui.js';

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
      <div class="foot"><button class="btn danger" data-clear="cache">${ic('trash')}Apagar cache</button></div></div>
    <div class="card kpi"><span class="klabel">${ic('film')}Vídeos gerados</span><span class="big">${fmtBytes(output.bytes)}</span>
      <span class="badge b-neutral" style="align-self:flex-start">${plural(output.count, 'arquivo', 'arquivos')}</span>
      <div class="foot"><button class="btn danger" data-clear="output">${ic('trash')}Apagar vídeos</button></div></div>
    <div class="card kpi"><span class="klabel">${ic('brain')}Modelos de IA</span><span class="big">${fmtBytes(models)}</span>
      <span class="badge b-positive" style="align-self:flex-start">${ic('check')}Protegidos</span></div>`;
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

export { askClear, loadStorage };
