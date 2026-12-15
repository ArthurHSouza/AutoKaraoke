# Achados da documentação técnica

Divergências entre docs, comentários e código (a página segue o código), porquês sem fonte e pontos para o dono decidir. Levantados no commit 4dbced8. A skill não corrige o projeto.

## Divergências entre doc ou comentário e código

1. **docstring de onemoresong/render.py** diz: O fundo pode ser ... uma imagem (ou a capa do MP3) — o código faz: render só usa opts.background_image (vindo de upload via background_image_id); nenhum código extrai a capa do MP3 para o fundo. A extração de capa (attached_pic) existe só em publish/state.extract_cover, para a thumbnail. Busca: grep por 'capa do MP3|attached_pic|cover' em onemoresong/ e frontend. (`onemoresong/render.py:3,65-66; onemoresong/web/payloads.py:38; onemoresong/publish/state.py:54-90`)
2. **docstring de onemoresong/paths.py** diz: Os módulos leem daqui na hora do uso (paths.X, não from .paths import X) — o código faz: fonts.py copia FONT_DIR = paths.FONT_DIR no import, e FontChoice.path usa essa cópia (tests/test_scenes.py e test_subtitles.py importam fonts.FONT_DIR). render.py lê paths.FONT_DIR na hora do uso. (`onemoresong/fonts.py:12,24; onemoresong/render.py:186`)
3. **comentário em onemoresong/config.py:24 e CLAUDE.md** diz: Todos os valores padrão reproduzem o vídeo da primeira versão — o código faz: font_size padrão é 100, e o próprio comentário diz que a primeira versão usava 81 (`onemoresong/config.py:12-16,24`)
4. **render.build_command** diz: ramo -shortest quando não há duração — o código faz: render_video sempre passa duration = probe + delay + padding (> 0 para áudio válido), então -shortest só é usado se a chamada vier de outro lugar (`onemoresong/render.py:205,231,235-236`)
5. **server.py docstring** diz: Rode com o Python do .venv ... — o código faz: CLAUDE.md indica 'uv run server.py'; ambos funcionam, sem conflito real (`server.py:3-4`)
6. **docstring de onemoresong/lyrics/marks.py** diz: A interface (frontend/app.js, etapa Marcar linhas) manda as marcações... — o código faz: Não existe frontend/app.js (busca por frontend/**/app.js sem resultado); o CLAUDE.md diz que a etapa mora em frontend/js/sync.js. (`onemoresong/lyrics/marks.py:3`)
7. **docs/decisoes.md (tabela de ferramentas)** diz: Alinhamento com torchaudio.pipelines.MMS_FA + torchaudio.functional.forced_align — o código faz: Usa o ctc_viterbi próprio em numpy; o forced_align não é chamado. (`docs/decisoes.md:55, onemoresong/lyrics/align.py:212-249`)
8. **docs/decisoes.md (desenho original)** diz: regroup quebra em linhas de até ~40 caracteres e nas pausas maiores que 0,8 s; forced_align + merge_tokens, confiança de scores.exp(); confiança como média da janela; cache em cache/<hash>/timings.json — o código faz: regroup=False com agrupamento próprio (42 caracteres, pausas de 1 s e 3 s); confiança = média por token de exp(log_prob); aviso pela mediana dos scores de linha da música inteira; cache em timings_<16 hex>.json. A seção está rotulada como 'Desenho original'. (`docs/decisoes.md:164-171, onemoresong/lyrics/transcribe.py:17-19, onemoresong/lyrics/align.py:282-283, onemoresong/lyrics/quality.py:48-52, onemoresong/lyrics/timed.py:80`)
9. **docs/decisoes.md (cabeçalho da seção 2)** diz: Letra com tempo (`lyrics.py` + `alignment.py`) — o código faz: O código está no pacote onemoresong/lyrics/ (timed.py, align.py, transcribe.py, clean.py, quality.py, marks.py). (`docs/decisoes.md:142`)
10. **comentário em quality.py** diz: WHISPER_MIN_MEDIAN_PROB: 'Whisper por palavra' — o código faz: Compara com a mediana dos Line.score (média das palavras por linha), não das palavras. (`onemoresong/lyrics/quality.py:15, onemoresong/lyrics/quality.py:48-56`)
11. **docstring de audio/activity.py** diz: Os dois (transcrição e alinhamento) usam o mesmo critério. — o código faz: O limiar é o mesmo, mas só o alinhamento preenche buracos de menos de 0,25 s; vocal_activity (0,1 s) não preenche. (`onemoresong/audio/activity.py:3-4, onemoresong/lyrics/align.py:134-138, onemoresong/lyrics/quality.py:20-25`)
12. **comentário em tests/test_alignment.py** diz: 'aaaaaaaaaaaaaaaa' + curingas precisa de 18 tokens + 15 brancos = 33 quadros — o código faz: Os alvos são *, a x16, *, b, * = 20 tokens + 15 repetições = 35 quadros. A conclusão (não cabe em 27) continua válida. (`tests/test_alignment.py:158-161, onemoresong/lyrics/align.py:259-265`)
13. **docstring de onemoresong/web/app.py** diz: Lista as rotas de generate.py como GET /api/config; POST /api/uploads; POST /api/sync/load; POST /api/jobs, GET /api/jobs/{id}; GET /api/output/{nome} — o código faz: Também existem GET /api/uploads/{upload_id}/file e GET /api/jobs/active, que a lista omite (`onemoresong/web/app.py:7-12; onemoresong/web/routes/generate.py:39-44,92-95`)
14. **docs/decisoes.md seção 8** diz: Cita os módulos `publish_text.py` e `publish.py` (estado) — o código faz: Os módulos atuais são onemoresong/publish/text.py e onemoresong/publish/state.py (`docs/decisoes.md:308-309`)
15. **docstring de youtube.py e mensagem 409** diz: 'Fica desligado até o projeto do Google passar pela auditoria' — o código faz: Liga com audited=true (gravado por POST /api/youtube/settings, declaração do usuário) mais um client_secret*.json; nada verifica a auditoria no Google (`onemoresong/publish/youtube.py:3-5,61-75`)
16. **docstring de render_thumbnail** diz: 'grava em out (JPG 1280x720, abaixo de 2 MB)' — o código faz: Se nem a qualidade 58 ficar abaixo de 2 MB, grava assim mesmo, acima do limite (`onemoresong/publish/thumbnail.py:398-416`)
17. **mensagem de 'imagem grande demais'** diz: 'até uns 8000×8000 pixels' — o código faz: Depende do Image.MAX_IMAGE_PIXELS padrão do Pillow, que não é configurado no código; o número da mensagem é aproximado (`onemoresong/web/routes/publish.py:125-126`)
18. **comentário de text.TAGS_MAX** diz: 'limite do YouTube para o total das tags' — o código faz: O limite só se aplica às tags padrão; as editadas via POST /api/publish não são cortadas nem validadas pelo tamanho (`onemoresong/publish/text.py:13,93-94; onemoresong/web/routes/publish.py:74-78`)
19. **comentários em frontend/js/preview.js** diz: linha 8: 'a "prévia exata" usa o FFmpeg'; linha 350: seção '---------- prévia exata ----------' — o código faz: não há prévia exata; a seção só contém sourcePayload/optionsPayload. docs/decisoes.md:271 registra a remoção de /api/preview e tests/test_web.py:229 garante 404/405 (`frontend/js/preview.js:8, 350-359; docs/decisoes.md:271; tests/test_web.py:229`)
20. **mensagem do servidor em POST /api/jobs** diz: Clique em “Carregar letra e música” de novo. — o código faz: não existe botão com esse texto no frontend; os botões são 'Carregar de novo' (#stale-reload) e 'Tentar de novo' (#sync-load-empty) (`onemoresong/web/routes/generate.py:68-69; frontend/js/sync.js:83, 90`)
21. **comentário 'Mesmas regras do marks_from_rows do Python'** diz: mesmas regras — o código faz: regras iguais, mas textos diferentes: JS 'A linha N (t) não pode começar antes da linha M (t).' vs Python 'As marcações precisam estar em ordem: ...'; JS 'O fim da linha N passa do início da linha M.' sem tempos, Python com tempos (`frontend/js/sync.js:364-378; onemoresong/lyrics/marks.py:56-66`)
22. **comentário 'barra do Enter segurado: enche em HOLD_MS' (sync.js) e flow.css:534-540** diz: a barra enche até HOLD_MS — o código faz: JS define a largura do <i>, mas flow.css:626 aplica `.hold-bar i { display: none; }`; o --hold da lista também é sobrescrito por `.ln.holding { background: var(--surface); animation: ln-blink }` (flow.css:629). Na prática só aparece a borda piscando e o texto 'solte para marcar o fim' (`frontend/js/sync.js:205-231; frontend/css/flow.css:534-540, 603, 625-631`)
23. **dica do botão Desfazer** diz: Desfaz a última marcação — o código faz: apaga a linha current-1; depois de remarcar uma linha via selectLine, pode apagar uma linha que não foi a última marcada (`frontend/js/sync.js:100, 281-285`)
24. **index.html #video-p** diz: Pode deixar esta tela aberta. Se sair, a geração continua e o andamento fica no topo. — o código faz: renderJob substitui por 'Pode deixar esta tela aberta. Se sair dela, a geração continua e o andamento fica no topo.' (texto quase igual) ou outros cabeçalhos (`frontend/index.html:163; frontend/js/job.js:77, 203-204`)
25. **retomada de job em main.js** diz: retoma uma geração que já estava rodando — o código faz: o selo 'Com marcações'/'Automático' (origin) é deduzido do syncMode atual, não do job real (`frontend/js/main.js:35`)
26. **sync.js refreshSync** diz:  — o código faz: a classe 'armed' é alternada duas vezes seguidas com a mesma condição (redundante, sem efeito) (`frontend/js/sync.js:210, 215`)
27. **docs/decisoes.md tabela 'Opções configuráveis'** diz: fundo #000000, fonte 81 px, outline 3; fonte = 7,5% da altura — o código faz: background_color '#585858', FONT_SIZE_DEFAULT = 100, outline_width 6.0 (README concorda com o código) (`docs/decisoes.md:87-92; docs/decisoes.md:208; docs/decisoes.md:405; onemoresong/config.py:16,84,88; README.md:681-686`)
28. **CLAUDE.md vs README** diz: CLAUDE.md: 'There is no linter or build step' — o código faz: README lista portão de lint 'uvx ruff check --select F,E9 onemoresong tests server.py' (Grep por 'ruff' em pyproject.toml/config não achou configuração) (`CLAUDE.md:27; README.md:969`)
29. **README contagem de conceitos** diz: '26 termos' / 'Os 26 conceitos' — o código faz: a tabela e as seções listam 27 (3+2+8+9+2+3) (`README.md:26; README.md:197; README.md:199-206`)
30. **spec Publicar** diz: 'Conectado, a tela mostra o nome do canal' — o código faz: decisoes e README: escopo só youtube.upload, o nome do canal não aparece (`docs/superpowers/specs/2026-11-11-publicar-youtube-design.md:122; docs/decisoes.md:310; README.md:593`)
31. **spec Publicar** diz: credencial procurada em credenciais/ e, se não achar, na raiz do projeto — o código faz: decisoes sec. 9: 'A credencial do Google passou a ficar só em credenciais/' (`docs/superpowers/specs/2026-11-11-publicar-youtube-design.md:120; docs/decisoes.md:320`)
32. **spec Publicar** diz: dependências no requirements.txt; capa em output/<nome>.capa.<ext>; status 'desenho para aprovação' — o código faz: requirements.txt substituído por uv; capa .capa.jpg quadrada até 1024 px; README chama de 'desenho aprovado' (`docs/superpowers/specs/2026-11-11-publicar-youtube-design.md:3,129,134; docs/decisoes.md:321; README.md:913; README.md:1143`)
33. **README 'O que ele não é'** diz: sem GPU 'Tudo roda na CPU, com os mesmos resultados' — o código faz: o próprio README diz que o Whisper roda em int8 na CPU (fp16 na GPU), o que pode mudar resultados (`README.md:51; README.md:1404`)
34. **README Desempenho** diz: Vídeo 1080p 15–20 s mesmo de novo; Total de novo '7–8 s em 720p' — o código faz: linha do total troca de resolução; seção Cache diz 'entre um minuto e meio e sete segundos' sem ressalva de 720p (`README.md:1190-1191; README.md:268`)
35. **docs/decisoes.md tecnologias [2b] e seção 2 'Desenho original'** diz: usa torchaudio.functional.forced_align + merge_tokens — o código faz: Viterbi próprio (a própria seção 2 e o CLAUDE.md dizem para não voltar ao forced_align) (`docs/decisoes.md:55; :167; :145; CLAUDE.md:36`)
36. **docs/decisoes.md seção 6 (tela final)** diz: título 1 s depois da última linha, por pelo menos 4 s — o código faz: seção 7 e README: pelo menos 6 s, sem precisar de título (`docs/decisoes.md:257; :277; README.md:497`)
37. **docs/decisoes.md seção 3** diz: teste de largura exige diferença de até 2% — o código faz: README: medida bateu com 0,3% (`docs/decisoes.md:214; README.md:441`)
38. **FFmpeg testado** diz: decisoes: testado no 7.1 (máquina com 8.1) — o código faz: README/CLAUDE: 7.1 e 9.0 (`docs/decisoes.md:24; :262; README.md:925; CLAUDE.md:27`)
39. **CLAUDE.md test songs** diz: MusicTest.lyrics.txt mantém 'um' е cirílico de propósito; README.md:288 idem — o código faz: o arquivo tem dois 'е' cirílicos (linhas 15 e 18) (`CLAUDE.md:78; README.md:288; samples/MusicTest.lyrics.txt:15,18`)
40. **CLAUDE.md test songs** diz: em MusicTest 'both Whisper and CTC fail on it' — o código faz: decisoes: CTC acertou 2 de 3 tempos (meio da música com erro 0–2 s), errou só o início (~15 s) (`CLAUDE.md:78; docs/decisoes.md:421`)
41. **docs/decisoes.md seção 'Desenho original' da legenda** diz: linha entra ~1 s antes, some ~0,3 s depois; pausa entra na palavra seguinte — o código faz: implementado: até 3 s antes, some 0,5 s depois; pausa entra na palavra anterior (`docs/decisoes.md:211-213; :219-220`)
42. karaoke.py:17 comenta DIM_ALPHA 0x8C como ~55% de opacidade; 0x8C = ~55% de transparência (~45% de opacidade).
43. build.py:74 e decisoes.md:206,252: pontos no Noto Sans pelo "•"; o código desenha círculos \p3, e a troca de fonte vale para todo countdown != numbers.
44. docstring de build.py:5 e CLAUDE.md: "com as opções padrão a legenda é a da primeira versão"; o padrão sempre tem marca e marca d'água, e a contagem dots é desenho animado.
45. docstring de scenes.py:7-8: marca d'água no canto inferior direito; o canto vem de brand_corner (4 cantos).
46. docstring add_brand_intro scenes.py:160-161: "0,3–1,5 s pinta de amarelo"; o código pinta de 0,4 a 1,4 s na cor brand_accent.
47. docstring karaoke_text :44-45 cita ko; FILL_TAGS só tem kf e k.
48. scenes.py:26 noqa F401 em BRAND_SECONDS, que é usado em :164.
49. pauses.py:55 mede o rótulo com Noto Sans, mas com countdown == numbers o estilo Countdown usa a fonte da letra.
50. decisoes.md:256-257: pílula \p1 e tela final de 4 s; código \p3 e OUTRO_SHOW 6 s.

## Porquês sem fonte (a regra entra na página sem o motivo)

- Parâmetros do NVENC (`-preset p5 -tune hq -rc vbr -cq 23`) e do libx264 (`-preset medium -crf 20`), `onemoresong/render.py:24-27`.
- Upload sem limite de tamanho (`onemoresong/web/uploads.py:66-67`); provável por ser uso local, não confirmado.
- `defaultLanguage`/`defaultAudioLanguage` fixos em `pt-BR` no envio ao YouTube, mesmo para músicas em outro idioma.
- O estilo de posição `center` ignora a margem de segurança (`onemoresong/ass/layout.py:65-66`).

## Pontos que só o dono decide

- Se o canal que publica os vídeos é monetizado: decide a leitura da licença CC-BY-NC 4.0 do MMS_FA (alinhamento com letra colada).
- Data ou critério para declarar a auditoria do Google e ligar o envio direto.
- Se o lint com ruff citado no README é um portão; não há configuração nem CI no repositório.
- Requisito mínimo de VRAM: só a placa testada é citada nos docs.

## Comportamentos que podem ser defeito

- Se a renderização falha, o .ass já gravado em output/ continua lá. Não está claro se isso é intencional.
- O MP4 e o ASS de duas músicas com o mesmo nome de arquivo se sobrescrevem (mesmo stem, ffmpeg -y). O código não diz se isso é aceito.
- Um ONEMORESONG_PORT não numérico derruba o server.py com ValueError, sem mensagem amigável. Não está claro se isso é aceitável.
- already_running supõe que qualquer serviço na porta é o One More Song. Não se sabe se esse risco é aceito.
- Não se sabe o motivo dos parâmetros do NVENC (p5, hq, vbr, cq 23) e do libx264 (medium, crf 20). Também não se sabe se os dois dão qualidade equivalente.
- A 'capa do MP3' como fundo, citada na docstring do render, era uma função planejada ou foi removida?
- pipeline.run e render_video chamam o ffprobe duas vezes no mesmo instrumental (pipeline.py:148 e render.py:231). É uma redundância sem efeito funcional.
- O language informado com letra colada não é usado pelo alinhamento (align_lyrics não recebe idioma), mas entra na chave de cache e no TimedLyrics.language. É intencional?
- Letra colada em alfabeto não latino: normalize_word devolve '' para todas as palavras, align_window recebe lista vazia e devolve None, e o resultado é a distribuição uniforme com score 0 (o aviso de sincronização assistida aparece se não houver âncoras). Não há mensagem específica; é o comportamento desejado?
- Os ends sem letra (ramo de transcrição) são ignorados, mas mudam a chave de cache. A rota sempre manda letra com sync, então isso nunca deve acontecer na prática?
- Os arquivos timings_*.json de versões antigas de CACHE_VERSION ficam no disco; não foi verificado se cache.py os remove (fora da área).
- O parâmetro model de separate() permite outro modelo, mas o pipeline nunca o passa; há plano de expô-lo?
- A duração usada para validar âncoras é a da emissão (quadros x 20 ms, com o resto truncado), um pouco menor que a do arquivo; uma marcação nos últimos milissegundos pode ser rejeitada como 'fora da música'.
- Qual é o protocolo real da auditoria do Google e quando o dono pretende ligar 'auditado'?
- O token 'vence em 7 dias no modo Teste' (docstring de youtube.py) não pode ser verificado no código.
- Por que defaultLanguage e defaultAudioLanguage são fixos em 'pt-BR' mesmo para músicas em outros idiomas?
- O tamanho de upload é ilimitado de propósito (uso local)?
- Não ficou claro se as edições de tags deveriam respeitar o limite de 500 caracteres do YouTube e se a descrição deveria respeitar o limite de 5000.
- O conteúdo de docs/superpowers/specs/2026-11-11-publicar-youtube-design.md (protótipo dos estilos) não foi lido: está fora da lista desta área.
- As regras de validação de KaraokeOptions (mensagens como 'Fonte', 'Tamanho da fonte' e a de 'imagem de fundo' citadas nos testes) e de marks_from_rows ('ordem') ficam fora desta área.
- Os seletores CSS aparentemente sem uso (.k-line, .stage-play, .hero, .mark, .nav-note, .lyr-hint, .brand-note, .k-count, .k-bar, .kt, .kl.outline-mode) são restos da UI antiga ou planejados? A busca foi feita só nos arquivos desta área.
- A ocultação da barra de progresso do Enter segurado (flow.css:626) foi intencional (trocada pela borda piscando) e o JS que preenche a barra deveria ser removido?
- Por que title_style muda a prévia para abertura começando já no título (pvJump), mas title_adornment também casa com /^title_/ e pula a animação da marca — é desejado?
- Os temas salvos e o estilo em localStorage não têm migração além do sufixo -v1; o que acontece ao renomear opções no servidor (hoje chaves desconhecidas são descartadas)?

## Achados do redator: Entrada

- A mensagem de routes/generate.py:68-69 manda clicar em “Carregar letra e música”, botão que não existe; o carregamento é automático ao entrar na etapa (nav.js:61) ou pelos botões “Carregar de novo”/“Tentar de novo” (sync.js:83,90).
- O navegador repete números que deveriam vir só de /api/config: 'padrão 100' e 'padrão 6' fixos em panels.js:28-29 e o limite reserva [40, 150] em panels.js:52.
- language não é conferido contra LANGUAGES: qualquer texto passa em config.py:192-193 e vai para a transcrição.
- Mensagens e ordem de validação das marcações diferem entre sync.js:376-377 e marks.py:58-66; o docstring de marks.py diz 'as mesmas regras'.
- Desfazer (sync.js:281-285) apaga a linha current-1; depois de selectLine pode apagar uma marcação que não foi a última.
- Mensagens de lista fechada usam sempre 'inválido' (config.py:165): 'Contagem inválido', 'Posição da letra inválido'.
- AudioSource.key() (pipeline.py:72-74) manda 'None' como texto na source_key quando um caminho falta.
- Não há decisão escrita sobre o padrão da fonte ser 100 e não 81 (config.py:12-16).

## Achados do redator: Operação

- O README lista `uvx ruff check --select F,E9` como portão, mas não há configuração de ruff nem CI; o CLAUDE.md diz que não há linter (README.md:969; CLAUDE.md:27).
- fonts.py copia FONT_DIR = paths.FONT_DIR no import, contra a regra de paths.py; efeito nulo hoje (pasta de assets) (fonts.py:12,24).
- ONEMORESONG_PORT não numérico derruba o server.py com traceback de ValueError (server.py:30).
- already_running() supõe que qualquer serviço na porta é o One More Song: abre o navegador nele e sai com código 0 (server.py:22-37).
- ONEMORESONG_NO_BROWSER só desliga com o valor exato '1' (server.py:32).
- timings_<chave>.json antigos nunca são apagados um a um; só saem com a limpeza do cache inteiro (timed.py:79-82; cache.py:92-101).
- Os envios da sessão vão para o temp do sistema e não obedecem a ONEMORESONG_DATA_DIR; os docs não citam a exceção (web/app.py:33; README.md:943).
- A regra 'desenho ASS só com coordenada >= 0' só tem teste para o logo (tests/test_scenes.py:35-39).
- README fala em log de '2 MB × 4 arquivos'; o código tem 1 atual + 3 anteriores (log.py:14-15; README.md:802). Consistente, mas fácil de confundir.

## Achados do redator: Referência

- render.py: a docstring cita a capa do MP3 como fundo, o que não está implementado (render.py:3).
- marks.py: a docstring cita frontend/app.js, que não existe (marks.py:3).
- decisoes.md:55 diz que o alinhamento usa torchaudio forced_align; o código usa ctc_viterbi próprio (também :167).
- karaoke.py:17: DIM_ALPHA 0x8C comentado como ~55% de opacidade; no ASS alpha é transparência (~45% de opacidade).
- decisoes.md:243 diz que o FastAPI veio com o Gradio; o Gradio saiu e o FastAPI é dependência direta.

## Achados do redator: Decisão

- O aviso fica gravado no timings_<chave>.json e a chave não inclui os limiares: mudar um limiar sem subir CACHE_VERSION não muda o aviso das músicas em cache (timed.py:39-49,79-98; quality.py:14-17).
- README diz 'mediana da probabilidade das palavras' na transcrição; o código tira a mediana das médias por linha e pega o elemento superior em listas pares (README.md:368; quality.py:48-51).
- Letra colada sem nenhuma letra latina: todos os scores None, assess_quality devolve None e não há aviso no caso mais errado (quality.py:48-50).
- O botão do aviso é sempre 'Refazer com a sincronização assistida', mesmo quando a frase manda colar a letra ou escolher o idioma (job.js:108; quality.py:41-47).
- Cobertura da voz clara: 79% em quality.py e 80% em decisoes.md:430; a página usa 79%.
- Regras do Enter e do Espaço (incidentes reais) sem teste automático; só a regra de ordem do servidor é testada (sync.js:255-267,314-336; test_marks.py:40-48).
- Monoton está em assets/fonts e é usada na thumbnail, mas não está em FONTS; o README não a lista à parte (thumbnail.py:37; fonts.py:39-46).

## Achados do redator: Saída

- summarize monta /api/output/{nome} sem quote(); um arquivo com # ou % no nome quebra os links do vídeo e da legenda (payloads.py:59-60; pipeline.py:84-94).
- Gerar de novo com o mesmo nome mantém o .thumb.jpg antigo até a próxima mudança salva; um .capa.jpg antigo também fica (routes/publish.py:93-101; state.py:86-92).
- render_thumbnail grava o arquivo mesmo acima de 2 MB depois da menor qualidade (thumbnail.py:411-416).
- Tags editadas não são cortadas nem conferidas contra TAGS_MAX; a descrição editada não é validada (routes/publish.py:72-78).
- Sem autenticação nem conferência de Origin/Host: uma página aberta no navegador pode mandar POSTs simples ao servidor local; DNS rebinding não é bloqueado (web/app.py:41-51).
- Se o render falha em todos os encoders, o .ass fica sozinho em output/ (pipeline.py:145-152; render.py:243-244).
- A pasta temporária de envios só é apagada no fim gracioso do lifespan; processo morto deixa a pasta no temp (web/app.py:33-39).
- defaultLanguage e defaultAudioLanguage do envio fixos em pt-BR (youtube.py:163).
- Proporções do visualizador copiadas em preview.js em vez de vir do /api/config (preview.js:93-95).
- Comentário de preview.js:8 ainda fala da 'prévia exata' pelo FFmpeg, que foi removida.
- Ao retomar um job ativo, a origem (automática/assistida) é deduzida do syncMode atual, não do job (main.js:35).
- Título e artista não ficam no localStorage; recarregar apaga os dois campos (state.js:10,27-32).

## Achados do redator: Processamento

- jobs.py:103-105: except (ValueError, RuntimeError) também pega RuntimeError de bibliotecas (ex.: falta de memória da GPU), mostrado sem tradução e logado sem traceback.
- summarize sempre preenche publish mesmo se create_state falhou; o botão Publicar leva a 404 (routes/generate.py:82-87; payloads.py:66; routes/publish.py:91).
- karaoke.py:40-53: docstring cita \ko, que não existe em FILL_TAGS.
- build.py:5 e CLAUDE.md dizem que o padrão reproduz o visual original; a marca é sempre desenhada e o tamanho de fonte padrão mudou.
- decisoes.md:257 diz tela final de pelo menos 4 s; o código usa OUTRO_SHOW = 6 (timeline.py:29).
- decisoes.md:214 fala em 2% de diferença de medida; measure.py:26-40 diz 0,3%.
- O ffprobe roda duas vezes no mesmo instrumental por geração (pipeline.py:148; render.py:231).
- Com letra colada o idioma não é usado pelo alinhamento, mas entra na chave do cache: trocar o idioma refaz o alinhamento à toa (timed.py:39-49,86).
- Validação de âncoras usa a duração da emissão truncada em quadros: uma marca nos últimos milissegundos pode ser recusada (align.py:73-74,199-200).
- first_visual_start considera a contagem mesmo com countdown == 'none'; a abertura pode reservar tempo por uma contagem não desenhada (timeline.py:73; countdown.py:29).
- noqa em BRAND_SECONDS no import de scenes.py:26, embora o nome seja usado.
- Docstring de add_brand_intro descreve tempos um pouco diferentes do código (scenes.py:160-164).
