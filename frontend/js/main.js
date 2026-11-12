/* One More Song: Ponto de entrada: carrega a configuração do servidor e abre a tela inicial. */

import { $, api, hydrateIcons, ic, store } from './util.js';
import { S, STYLE_KEY } from './state.js';
import { applyTheme, equalizeSteps, go, renderSyncMode } from './nav.js';
import { renderLang, renderSource } from './source.js';
import { pollJob, renderJob } from './job.js';
import './events.js';   // registra os eventos da página (cliques, teclas, campos)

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
    document.querySelector('.views').insertAdjacentHTML('afterbegin', `<div class="pane"><div class="step-h"><div class="callout danger">${ic('alert')}<div>Não consegui falar com o servidor do One More Song. Ele está aberto? Abra pelo atalho <b>Abrir One More Song</b> (ou rode <span class="mono">server.py</span> com o Python do .venv) e recarregue a página.</div></div></div></div>`);
    return;
  }
  S.defaults = { ...S.cfg.defaults, gradient_colors: [...S.cfg.defaults.gradient_colors], language: 'auto' };
  const saved = store.json(STYLE_KEY, {});
  S.o = { ...S.defaults, ...Object.fromEntries(Object.entries(saved).filter(([k]) => k in S.defaults)), title: '', artist: '' };
  S.o.gradient_colors = [...(S.o.gradient_colors || S.defaults.gradient_colors)];
  if (!S.cfg.fonts.some(f => f.id === S.o.font)) S.o.font = S.defaults.font;
  for (const [k, list] of Object.entries(S.cfg.choices)) if (k in S.o && !list.includes(S.o[k])) S.o[k] = S.defaults[k];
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
