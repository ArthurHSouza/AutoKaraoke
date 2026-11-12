/* One More Song: Estado da interface (S) e o que é guardado entre visitas. */

import { store } from './util.js';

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
  publishName: store.get('ak-publish-name'), pub: null,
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

export { S, SONG_KEYS, STYLE_KEY, THEMES_KEY, fontById, langById, saveStyle, styleSnapshot };
