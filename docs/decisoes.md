# Plano: One More Song

## Contexto

O pedido inicial era um karaokê automático. O usuário envia um MP3, escolhe algumas opções e recebe um vídeo com a letra sincronizada, tocando só a música, sem a voz original. As opções que ele pode configurar são:
- cor do fundo do vídeo;
- cor da legenda;
- cor do outline da legenda;
- espessura do outline.

Restrição: tudo precisa ser **100% gratuito**. Por isso o processamento é todo local, sem nenhuma API paga, e usa só bibliotecas e modelos open source.

Decisões tomadas com o usuário:
- **Interface:** web local com Gradio, aberta no navegador em `localhost` (trocada por uma interface própria em 10/11/2026; o Gradio saiu em 12/11/2026, seção 9).
- **Letra:** por padrão é transcrita automaticamente. O usuário pode colar a letra correta; nesse caso o programa só a sincroniza com o áudio (forced alignment).
- **Efeito:** preenchimento progressivo no estilo karaokê clássico. Isso acrescenta a opção **cor de destaque**.
- **Sincronização assistida** (decidida depois dos testes): para músicas em que a voz é difícil para os modelos, o usuário marca o início das linhas ouvindo a música, e o programa encaixa as palavras.

Ambiente verificado nesta máquina:

| Item | Situação |
|---|---|
| GPU | RTX 5060 Ti com 16 GB e driver 615 |
| FFmpeg | 8.1, com filtro `ass` (libass), `h264_nvenc` e `libx264` |
| Python | 3.11 e 3.14 instalados |
| CPU e RAM | 16 núcleos, 60 GB |

---

## Pipeline

```
MP3 ──► [1] Separação de voz ──► instrumental.wav ──────────────────────┐
                    │                                                   │
                    └─► vocals.wav ─► [2] Letra + tempo por palavra     │
                                        (transcrição OU alinhamento)    │
                                               │                        │
                                               ▼                        ▼
                                  [3] Gera legenda .ass ─► [4] FFmpeg: fundo colorido
                                      (cores, outline, \kf)    + legenda + instrumental ─► karaoke.mp4
```

Os resultados das etapas 1 e 2 ficam em cache, indexados pelo hash SHA-256 do MP3. Assim, trocar as cores ou o outline só refaz as etapas 3 e 4, que levam poucos segundos.

---

## Tecnologias escolhidas (todas gratuitas e open source)

| Função | Tecnologia | Por quê |
|---|---|---|
| Linguagem | **Python 3.11** em um venv | Já está instalado. A versão 3.14 é nova demais para parte das bibliotecas de IA (PyTorch, ctranslate2), e a 3.11 é a mais compatível. |
| Base de IA | **PyTorch** com CUDA 12.8 (`cu128`) | Necessário para a RTX 5060 Ti (arquitetura Blackwell, sm_120). Instalado pelo índice oficial do PyTorch. |
| [1] Remover a voz | **audio-separator** (`audio-separator[gpu]`) com o modelo **BS-RoFormer Viperx 1297** (`model_bs_roformer_ep_317_sdr_12.9755.ckpt`) em fp16 | Tem o melhor instrumental entre os modelos que geram voz e instrumental (SDR 16,5), e o usuário aprovou o resultado. Em fp16 leva ~64 s para uma música de 3 min, com resultado idêntico ao fp32. Gera `vocals.wav` e `instrumental.wav`. |
| [2a] Letra sem texto (transcrição) | **stable-ts** (`stable-whisper`) com o backend **faster-whisper**, modelo `large-v3`, rodando sobre a **voz separada** | Dá o tempo de cada palavra. No teste com Starbenders, a voz separada rendeu confiança 0,89 e acertou palavras que o original errou ("Mutiny" em vez de "New knee"). |
| [2b] Letra colada (alinhamento) | **Alinhamento forçado por CTC** com o modelo **MMS_FA** da Meta (`torchaudio.pipelines.MMS_FA` + `torchaudio.functional.forced_align`), sobre a voz separada | É feito para casar um texto conhecido com o áudio. Na música difícil do teste, acertou o meio da letra com erro de 0–2 s, enquanto o `align()` do stable-ts errou até 50 s. Não precisa de dependência nova, porque já vem no torchaudio. |
| [2c] Sincronização assistida | Player e marcação por tecla em **Gradio + JavaScript** (`gr.Blocks(head=...)`), mais o alinhamento CTC por linha | Para músicas em que a voz é quase inaudível para os modelos. O usuário marca o início das linhas e o CTC só encaixa as palavras em janelas curtas. |
| [3] Legenda | Formato **ASS (Advanced SubStation Alpha)**, gerado com **pysubs2** | O ASS já tem campos para cor primária (destaque), cor secundária (antes de cantar), cor e espessura do outline, e a tag de karaokê `\kf` faz o preenchimento progressivo. Cobre todos os requisitos sem desenhar quadro a quadro. |
| [4] Vídeo | **FFmpeg** (já instalado), chamado via `subprocess` | `lavfi color` gera o fundo na cor escolhida, o filtro `ass` (libass) desenha a legenda e o áudio é o instrumental. Codifica com `h264_nvenc` (GPU) e volta para `libx264` se a GPU não estiver disponível. |
| Fonte | Arquivo da fonte (por exemplo **Noto Sans** ou **Montserrat**, licença OFL) em `assets/fonts/` | Gratuita para qualquer uso. É passada ao libass por `fontsdir`, então o resultado é o mesmo em qualquer máquina. |
| Interface | **Gradio** (até 12/11/2026) | Oferece upload do MP3, `ColorPicker`, `Slider`, barra de progresso e player do vídeo final, tudo em Python. Roda local. |
| Testes | **pytest** | Testes unitários das partes que não dependem de IA. |

### Alternativas consideradas

Há múltiplas escolhas em cada etapa. Esta tabela registra as que ficaram de fora e o motivo.

| Etapa | Alternativa | Por que não é a principal |
|---|---|---|
| Remover a voz | Demucs (pacote `demucs`) | O pacote parou em 2023 e tem incompatibilidades com o torchaudio recente. O modelo `htdemucs` continua disponível pelo próprio audio-separator. |
| Remover a voz | Spleeter | Qualidade bem inferior e depende de TensorFlow antigo. |
| Letra | WhisperX | Usa o mesmo tipo de alinhamento wav2vec2/CTC, mas exige segmentos prévios do Whisper, que falharam na música difícil. O CTC direto do torchaudio faz o mesmo sem essa dependência. |
| Letra colada | `align()` do stable-ts | **Testado e reprovado:** colapsou linhas (duração zero) e o resultado mudou muito a cada ajuste. |
| Remover a voz | MelBand RoFormer especializado em voz | **Testado:** é rápido (11 s), mas a voz saiu ainda mais baixa e a transcrição piorou. |
| Letra | Transcrever a música original | **Testado:** pior que a voz separada nas duas músicas. |
| Letra | APIs de letras (Musixmatch, Genius) | São pagas ou limitadas, e os termos de uso não permitem esse uso. |
| Vídeo | MoviePy ou desenho com Pillow, quadro a quadro | Muito mais lento, e o outline e o preenchimento teriam de ser implementados à mão. |
| Interface | CLI, PySide6 | O usuário escolheu Gradio. |

---

## Opções configuráveis

Ficam no dataclass `KaraokeOptions`, em `onemoresong/config.py`.

| Opção | Tipo / faixa | Padrão | Campo no ASS / FFmpeg |
|---|---|---|---|
| Cor do fundo | `#RRGGBB` | `#000000` | `color=c=0xRRGGBB` no lavfi |
| Cor da legenda (ainda não cantada) | `#RRGGBB` | `#FFFFFF` | `SecondaryColour` |
| Cor de destaque (já cantada) | `#RRGGBB` | `#00B4FF` | `PrimaryColour` |
| Cor do outline | `#RRGGBB` | `#000000` | `OutlineColour` |
| Tamanho da fonte | 40–150 px, medido em 1080p | 81 | `Fontsize` (× altura/1080) |
| Espessura do outline | 0–10 px (float), medida em 1080p | 3 | `Outline` (× altura/1080) |
| Idioma da letra | auto / pt / en / es… | auto | `language` do Whisper |
| Letra (opcional) | texto livre | vazio | ativa o alinhamento CTC em vez de `transcribe()` |
| Marcações de linha (opcional) | início em segundos de algumas linhas ou de todas | vazio | âncoras para o alinhamento (sincronização assistida) |
| Resolução (opção avançada) | 1280x720 / 1920x1080 | 1920x1080 | `PlayResX/Y` e o tamanho do lavfi |

**Atenção às cores:** no ASS as cores são escritas como `&HAABBGGRR`, com a ordem invertida. A conversão fica em uma função testada, `hex_to_ass()`.

---

## Estrutura do projeto

Atual (desde a reorganização de 12/11/2026, seção 9):

```
OneMoreSong/
├── server.py                    # abre a interface (servidor local + navegador)
├── Abrir One More Song.bat      # atalhos de dois cliques (Windows / Linux)
├── abrir-one-more-song.sh
├── pyproject.toml, uv.lock      # dependências diretas e versões exatas (uv)
├── README.md, CLAUDE.md
├── docs/                        # este documento, direitos autorais e specs
├── assets/fonts/, assets/marca/ # fontes da legenda (OFL) e o logo
├── samples/                     # as músicas de teste (calibração)
├── frontend/                    # index.html, css/, js/ (módulos ES, sem build), ui-fonts/
├── onemoresong/
│   ├── paths.py                 # todas as pastas; ONEMORESONG_DATA_DIR
│   ├── config.py                # KaraokeOptions + validação + cores
│   ├── timing.py, fonts.py, media.py, cache.py, log.py
│   ├── pipeline.py              # orquestra as etapas, com cache e progresso
│   ├── render.py                # FFmpeg: fundo, visualizador, legenda, áudio
│   ├── audio/                   # separation.py, activity.py (voz ativa)
│   ├── lyrics/                  # clean, transcribe, align, quality, marks, timed (get_timed_lyrics)
│   ├── ass/                     # legenda: draw, measure, styles, layout, timeline,
│   │                            # karaoke, countdown, pauses, scenes, build (build_ass)
│   ├── publish/                 # state, text, thumbnail, youtube
│   └── web/                     # app (create_app), uploads, jobs (fila), payloads, routes/
├── tests/                       # conftest.py (pastas de dados temporárias), helpers.py
└── models/, cache/, output/, logs/, credenciais/   # dados (fora do Git)
```

---

## Detalhes de implementação

### 1. Separação (`separation.py`) ✅
- `Separator(model_file_dir=models/separator, use_autocast=True)`, depois `load_model(BS-RoFormer)` e `separate(mp3)`. O modelo é carregado uma vez por sessão.
- A saída é escrita numa pasta temporária e só depois movida para `cache/<hash>/vocals.wav` e `instrumental.wav`, para não deixar cache pela metade se falhar.
- Pula a etapa se os arquivos já estiverem no cache.

### 2. Letra com tempo (`lyrics.py` + `alignment.py`) ✅

O que foi implementado e difere do desenho original:
- **Viterbi CTC próprio** (`ctc_viterbi`, ~40 linhas em numpy): o `torchaudio.functional.forced_align` 2.11 devolve caminhos subótimos quando os alvos incluem o curinga. Ele é testado contra força bruta.
- **Agrupamento de linhas próprio** (`group_words_into_lines`), no lugar do `regroup` do stable-ts, que cortava versos ao meio:
  - quebra forte: pausa ≥ 3 s ou fim de frase;
  - quebra fraca: pausa ≥ 1 s ou palavra com maiúscula (menos "I"/"I'm"…);
  - pedaços que começam com minúscula se juntam ao anterior, até 42 caracteres;
  - linha longa é cortada no melhor ponto (maiúscula > vírgula > pausa).
- **Whisper** com `condition_on_previous_text=False` e `hallucination_silence_threshold=2.0`, que reduziu alucinações e deixou 4x mais rápido. Frases típicas de alucinação ("Thank you.", "Дякую"…) são descartadas.
- **Detecção de idioma** em 4 trechos com voz, antes da transcrição.
- **`get_timed_lyrics` devolve `TimedLyrics`**: linhas, modo, idioma, certeza do idioma, cobertura e **aviso** para a interface. Tudo fica no cache.
- **Avisos** (limites calibrados nas duas músicas de teste):
  - letra colada com confiança CTC mediana < 0,15 → sugere a sincronização assistida;
  - transcrição com certeza do idioma < 60%, cobertura da voz < 40% ou confiança < 0,5 → sugere colar a letra.

Desenho original:
- **Limpeza da letra colada**, comum em letras copiadas do Genius:
  - trocar letras cirílicas e gregas idênticas às latinas ("е", "о", "а"…) pelas latinas;
  - remover linhas entre colchetes (`[Chorus]`) e o bloco "You might also like" seguido dos títulos de outras músicas;
  - remover o sufixo "Embed" e linhas vazias repetidas.
  - As quebras de linha do usuário viram as linhas do karaokê.
- **Sem letra:** `stable_whisper.load_faster_whisper("large-v3", ...)` e `transcribe(vocals, vad=True, word_timestamps=True)`. Depois `regroup` quebra em linhas de até ~40 caracteres e nas pausas maiores que 0,8 s. Também junta pedaços curtos, porque a voz separada gera linhas como "Mutiny" / "within my chest".
- **Com letra:** alinhamento CTC (`alignment.py`):
  - normaliza o texto para o alfabeto do MMS (`a–z` e `'`) e aplica o modelo à voz separada a 16 kHz, em blocos de 20 s com 2 s de contexto;
  - `forced_align` + `merge_tokens` dão o início e o fim de cada palavra, e a pontuação de confiança vem de `scores.exp()`.
- **Com âncoras** (sincronização assistida): divide o áudio em janelas entre linhas marcadas consecutivas e alinha só as palavras de cada janela, dentro dela. Linhas sem marcação herdam a janela da última marcada.
- **Confiança:** se a média da janela ficar abaixo de um limite, calibrado com as duas músicas de teste, a interface avisa e sugere a sincronização assistida.
- `import torch` antes do faster-whisper: carrega a `libcublas` de que o ctranslate2 precisa. O áudio é lido com `soundfile`, porque o `torchaudio.load` exige o torchcodec.
- Salva o resultado em `cache/<hash>/timings.json`, com uma chave que inclui o hash da letra e das âncoras.

### 2.1 Sincronização assistida (aba no `app.py`)
- Mostra um player HTML com a música original, porque nela a voz é mais compreensível para pessoas, e a letra com a linha atual destacada.
- **Espaço** (ou o botão "Marcar") grava o `currentTime` do player como início da linha atual e avança para a próxima. **Backspace** desfaz. Dá para marcar só algumas linhas, como o início de cada estrofe.
- As marcações vão para uma tabela editável (`gr.Dataframe`: linha, início) para ajustes finos, e daí para o alinhamento com âncoras.
- Linhas com confiança baixa ficam destacadas na tabela, para o usuário conferir.

### 2.2 Vogais arrastadas e fim de linha (10/11/2026)

Problema, visto em "Man You're Wrong" (Demob Happy): o MMS foi treinado com fala lida e não reconhece vogais sustentadas ("oh yeeeah"). A palavra fica com confiança ~0,01, e o Viterbi a empurra para o fim da janela.
- **Exemplo:** o "yeah" da linha "Oh yeah", cantado em 49–51 s, foi parar em 70,3 s, colado na linha seguinte, depois de 19 s de silêncio total na voz.
- **Por que as marcações não ajudavam:** a janela vai até a próxima marcação e inclui o silêncio.

O que foi feito (`alignment.py`):
- **Voz ativa por quadro de 20 ms** (`VoiceActivity`): o mesmo critério de `vocal_activity` (até 25 dB abaixo do pico), com buracos de até 0,25 s preenchidos.
- **Palavras soltas** (`_reattach_stray_words`): se uma linha fica partida por um silêncio de 1 s ou mais e os pedaços isolados têm confiança abaixo de 0,1, a linha inteira é realinhada só dentro do trecho de voz do pedaço principal.
  - Pedaço principal: com marcação, o primeiro. Sem marcação, o que tem mais palavras (empate: o primeiro), a não ser que outro tenha sido claramente reconhecido.
  - Pausas reais no meio da linha, com as duas partes reconhecidas, não mudam.
- **Notas longas** (`_follow_held_notes`): a última palavra da linha se estende enquanto a voz continua (quedas de até 0,5 s não a encerram), até 3 s a mais e nunca além do início da linha seguinte.
- **Fim de linha marcado** (sincronização assistida): segurar o `Enter` marca o fim ao soltar.
  - A janela da linha termina ali, sem margem, porque a tecla é solta com atraso.
  - As linhas seguintes sem marcação ficam com o resto da janela.
  - A última palavra vai até o fim marcado.
- **Espaço** agora só toca e pausa. Antes ele também marcava, e às vezes pausava sem querer, quando o foco estava no player.

Resultado (sem marcações, mesma emissão):
- "Oh yeah" (linha 6): "yeah" foi de 70,32 s para 49,34–50,76 s.
- A segunda ocorrência (linha 27): de 168,36 s para 163,16–165,72 s.
- Nas outras linhas das três músicas, só mudaram as que estavam partidas por silêncio, e todas ficaram contínuas.
- O final de "Man You're Wrong" (257–282 s) é canto contínuo com linhas idênticas: ali o volume não ajuda, só as marcações.

### 3. Legenda ASS (`subtitles.py`) ✅

O que foi implementado:
- **Fonte:** Noto Sans Bold (OFL 1.1), copiada do Fedora para `assets/fonts/`, com aviso de licença. Ela não tem "●", então a contagem usa "•".
- **Tamanho e outline:**
  - fonte com 7,5% da altura do vídeo;
  - a espessura do outline vale para 1080p e é proporcional em 720p.
- **Duas linhas alternando** entre as posições de cima e de baixo:
  - cada linha aparece até 3 s antes de ser cantada (no mínimo 0,5 s) e some 0,5 s depois;
  - os tempos são arredondados "para fora", em centésimos, para nunca cortar o início ou o fim.
- **`\kf` com arredondamento acumulado:** a soma das durações bate exatamente com o fim da linha. A pausa antes de uma palavra entra no preenchimento da palavra anterior.
- **Linhas largas demais** são reduzidas com `\fscx/\fscy`. A largura é medida com o Pillow, convertida pela métrica `usWinAscent + usWinDescent` da fonte, que é o que o libass usa. Um teste desenha com o libass de verdade e exige diferença de até 2%.
- **Contagem "• • •"** nos 3 s antes da primeira linha e depois de pausas de 5 s ou mais.

Desenho original:
- Usa `pysubs2.SSAFile()` com um estilo `Karaoke`: as cores das opções, `Outline`, `Shadow=0`, `BorderStyle=1`, fonte do `assets/fonts`, tamanho proporcional à resolução e alinhamento central (`Alignment=5`).
- Cada linha vira um evento que começa **~1 s antes** da primeira palavra (entrada antecipada). O texto é `{\kf<atraso>}` seguido de `{\kf<dur>}palavra ` para cada palavra, com durações em centésimos de segundo. As pausas entre palavras entram na duração `\kf` da palavra seguinte.
- Mostra **2 linhas** ao mesmo tempo, a atual e a próxima, alternando entre posição superior e inferior. Uma linha some ~0,3 s depois da última palavra.
- Antes da primeira linha (introdução), mostra um contador simples (`● ● ●`) se a introdução tiver mais de 5 s.

### 4. Render (`render.py`)
```
ffmpeg -y -f lavfi -i color=c=0xRRGGBB:s=1920x1080:r=30 \
       -i instrumental.wav \
       -vf "ass=lyrics.ass:fontsdir=assets/fonts" \
       -c:v h264_nvenc -preset p5 -cq 23 -pix_fmt yuv420p \
       -c:a aac -b:a 192k -shortest output/<nome>_karaoke.mp4
```
- Se o `h264_nvenc` falhar, tenta de novo com `-c:v libx264 -preset medium -crf 20`.
- Lê o progresso pela saída `-progress pipe:1` e repassa para a barra do Gradio.

### 5. Interface (`app.py`)
- Componentes de entrada: `gr.Audio(type="filepath")` para o MP3, 4× `gr.ColorPicker`, `gr.Slider` do outline, `gr.Dropdown` do idioma, `gr.Textbox` de várias linhas para a letra opcional e um `gr.Accordion` "Avançado" com a resolução.
- Saídas: `gr.Video` com o resultado, `gr.File` com o `.mp4` e o `.ass` para download (o `.ass` permite ajustes manuais).
- O botão "Gerar karaokê" chama `pipeline.run(mp3, opts, progress=gr.Progress())`.
- Roda com `demo.launch()`, só em localhost.

### 6. Interface própria e personalização do vídeo (10/11/2026)

**Interface (`frontend/` + `onemoresong/web.py` + `server.py`).** A interface Gradio foi substituída por uma própria, na linguagem visual da Torre (barra lateral, faixa de título, cards, tema claro/escuro). O `app.py` continua funcionando, só com as opções originais.
- **Arquitetura:** HTML, CSS e JavaScript puros, sem etapa de build, servidos por uma API JSON em FastAPI/Uvicorn (que já vêm com o Gradio, então não há dependência nova). A API chama o mesmo `pipeline.run`.
- **Descartado:** consumir a API do Gradio com o `@gradio/client`. Exigiria carregar a biblioteca de um CDN (o app deixaria de funcionar offline e faria pedidos para fora) e várias rotas do Gradio são `undocumented`.
- **Fila:** um `Worker` com uma thread executa um trabalho por vez (a GPU é uma só). A limpeza do armazenamento entra na mesma fila, para nunca apagar arquivos de uma geração em andamento. A interface acompanha a geração consultando `GET /api/jobs/{id}` a cada 0,7 s e retoma a geração ativa se a página for recarregada.
- **Envios:** cada arquivo vai para uma pasta temporária (apagada quando o servidor fecha). Na hora do envio, o servidor confere o tipo (ffprobe para áudio e vídeo, Pillow para imagem).
- **Sincronização assistida:** o marcador em JavaScript é o mesmo do `sync_ui.py` (mesmas teclas e regras), agora com player próprio. As marcações vão para o servidor como as linhas da tabela, e o `marks_from_rows` continua sendo a validação definitiva. A interface repete as mesmas regras só para avisar antes.
- **Prévia:** a ao vivo roda no navegador (fontes carregadas de `assets/fonts`, tamanho convertido pela mesma métrica `usWinAscent + usWinDescent` que o libass usa, que a API envia como `em`) e é aproximada, sobretudo no gradiente. (A **prévia exata**, um quadro desenhado pelo FFmpeg + libass, saiu em 11/11; ver seção 7.)
- **Nada sai do computador:** as fontes da interface (Geist) ficam em `frontend/ui-fonts/`.

**Personalização (`config.py`, `fonts.py`, `subtitles.py`, `render.py`).** Todas as opções novas têm padrão que reproduz o vídeo da primeira versão, então a legenda e o vídeo com as opções padrão não mudam.
- **Fontes:** 8 fontes livres em `assets/fonts/`, entregues ao libass pelo `fontsdir`. O nome da família e o negrito vêm do próprio arquivo (Pillow `getname()`): arquivos de peso único (Anton, Bebas…) não pedem negrito, senão o libass faria um negrito artificial. A medida da largura passou a usar a fonte escolhida. A contagem com pontos continua no Noto Sans, porque nem toda fonte tem o "•".
- **Efeitos da letra:** espaço entre letras (`\fsp`, somado na medida da largura), brilho (`\blur`, que no libass desfoca o contorno), sombra (`Shadow` + `BackColour` ~70% opaca), posição (o par de linhas no meio, a 76% ou a 26% da altura, sempre dentro de uma margem de 4%), faixa atrás da letra (desenho `\p1` numa camada abaixo, um evento por trecho contínuo de letra) e tudo em maiúsculas.
- **Animações:** preenchimento `\kf` (desliza), `\k` (palavra inteira) ou `\ko` (contorno); entrada e saída com `\fad`; próxima linha apagada com `\1a\2a\3a` e um `\t` que a acende quando começa a ser cantada.
- **Palavra que cresce:** um `\t` dentro da linha afetaria as palavras seguintes e moveria o texto. Por isso cada palavra vira um evento próprio, desenhado por cima da linha na mesma posição. A posição sai da mesma medida de largura que o libass usa.
- **Contagem:** pontos, números ("3 2 1", na fonte da letra) ou uma barra (desenho `\p1` que encolhe com `\t(\fscx0)` em 3 s).
- **Tela final:** título e artista 1 s depois da última linha, por pelo menos 4 s. Se a música acabar antes, o render acrescenta silêncio (`apad`). Num final instrumental longo, aparece só nos últimos 10 s. O `build_ass` recebe a duração da música (`music_duration`).
- **Fundo:** tudo num único `-filter_complex`. Cor (`color`), gradiente (`gradients`, com velocidade 1 da interface = 0,006 por quadro), imagem e capa (`-loop 1`, recorte 16:9), vídeo (`-stream_loop -1`). Desfoque (`gblur`), escurecimento (`drawbox` preto translúcido), vinheta, grão (`noise`). O vídeo passa a ter a duração calculada (`-t`), porque o fundo é infinito.
- **Zoom lento:** `zoompan` numa imagem 1,5x maior que o vídeo. Na resolução final, o arredondamento do `zoompan` faz a imagem tremer.
- **Visualizador:** ondas com `showwaves`. Barras com `showcqt`, transformado em máscara de 64 colunas (limiar, vão entre colunas) e espelhado (graves no meio), pintado na cor escolhida. **Descartado:** `showfreqs`, cujas barras ficavam quase paradas e concentradas à esquerda.
- **Capa do álbum:** removida em 11/11 (ver seção 7).
- **Requisito:** o filtro `gradients` com `type` precisa de um FFmpeg recente (testado no 7.1).

**Validação:** 273 testes (eram 197), incluindo renderizações reais de cada tipo de fundo, do visualizador e da tela final. A interface foi percorrida inteira num navegador automatizado (Edge + Playwright) contra o servidor real, com só a separação e o alinhamento simulados: envio, temas, todas as abas, prévia exata, geração, download, sincronização com o teclado, armazenamento, tema escuro e celular, sem erros no console.

### 7. Fluxo em etapas, marca One More Song e cenas animadas (11/11/2026)

**Nome.** O projeto passou a se chamar **One More Song** (pacote `onemoresong/`, variáveis `ONEMORESONG_PORT` e `ONEMORESONG_NO_BROWSER`). O logo foi vetorizado com o potrace a partir da arte original e fica em `assets/marca/` (SVG e PNG, logo completo e só o microfone, mais o ícone da aba).

**Interface em etapas.** A barra lateral saiu. A tela inicial é um botão de tela inteira, "Karaokêtizar música", e o resto é um fluxo: Música e letra → Marcar linhas (só na sincronização assistida, escolhida na etapa 1) → Visual → Vídeo. Um indicador no topo mostra as etapas e não deixa pular uma etapa incompleta; o rodapé tem Voltar e Continuar. As transições usam a View Transitions API do navegador (com uma animação CSS simples onde ela não existe). A etapa Visual é mais larga que as outras, com a prévia fixa à direita.
- **Removidos:** a **prévia exata** (`/api/preview`) e o fundo **capa do álbum** (`extract_cover`, `with_cover`, o envio da capa). O `render_preview` ficou só para a amostra de cores da interface antiga em Gradio.
- **Player próprio** para o vídeo pronto (tela cheia, atalhos de teclado, controles que somem), e tela cheia também na prévia.

**Cenas na legenda (`scenes.py`).** Tudo é desenhado pelo libass, junto com a letra, então não pesa no render:
- **Marca (sempre, 2,5 s):** o microfone (o SVG convertido em desenho `\p3`) aparece com um "pop" (`\t` em `\fscx`/`\frz`) e um anel de luz (círculo com `\blur`); "ONE MORE SONG", em Bungee, se pinta com `\kf`; aos 1,65 s tudo vai para o canto com `\move` e encolhe para 30% (`\t` com aceleração), ficando como **marca d'água** a ~55% de opacidade até a tela final.
- **Título:** letreiro (zoom e desfoque que somem; trocado pelo Cinema, ver abaixo), karaokê (`\kf` no título inteiro), máquina de escrever (cada letra com `\alpha` e um `\t` próprio, mais um cursor piscando) e show (título que "estoura" e duas metades de lâmpadas que acendem alternadas a cada 0,5 s). Adornos: linhas (`\fscx0` → 100 a partir da ponta de dentro), moldura (anel de cantos arredondados revelado por um `\clip` animado) e notas (desenhos de colcheias que sobem, giram e somem, em ciclos de 2,6 s).
- **Tela final:** o título com o estilo do final, o microfone grande, "Mais uma?" se pintando e um retângulo preto que escurece tudo no último 0,6 s. Ela não precisa mais de título e dura pelo menos 6 s.
- **Tempo da abertura:** `plan_title` soma a marca ao tempo do título; se a introdução não comporta, entra silêncio antes da música, como antes.
- **Pegadinha do libass:** um desenho com coordenadas negativas sai deslocado do `\pos`, porque o libass o alinha a partir do (0, 0). Todos os desenhos usam só coordenadas >= 0.
- **Descartado:** sobrepor o logo com o filtro `overlay` do FFmpeg. Funcionaria para a marca d'água, mas as animações (pop, varredura, movimento até o canto) ficariam espalhadas entre o filtro e a legenda, e a prévia teria de imitar duas coisas diferentes.

**Opções da marca e do visualizador (11/11/2026).** A marca continua sempre presente, mas a cor (`brand_color`), a cor que pinta o nome (`brand_accent`) e o canto da marca d'água (`brand_corner`) são escolhidos na aba "Abertura e final". O grupo encolhe a partir do canto escolhido, então ele encosta na mesma margem em qualquer canto. O visualizador ganhou `visualizer_position` (automático, embaixo, no alto, esquerda, direita): ele é sempre montado como uma faixa horizontal com as barras saindo da borda de baixo e depois espelhado (`vflip`, no alto) ou girado (`transpose`, nas laterais, com 12% da largura). A prévia faz o mesmo com uma transformação do canvas.

**Atalhos para abrir:** `Abrir One More Song.bat` (Windows) e `abrir-one-more-song.sh` (Linux) rodam o `server.py` com dois cliques. O `.bat` procura o FFmpeg do `winget` quando ele ainda não está no PATH da sessão (o Windows só atualiza o PATH dos programas abertos depois da instalação). O `server.py` não sobe um segundo servidor: se a porta já responde, ele só abre o navegador.

**Animações refeitas (11/11/2026).**
- **Palavra que sobe** substituiu o "contorno acende" (`\ko`), que ficava pouco visível. Um `\t` dentro da linha não move uma palavra só, então nesse modo cada palavra vira seus próprios eventos: antes de ser cantada (cor da legenda), subindo (`\move` + `\t` com aceleração < 1, já trocando para a cor de destaque), descendo (aceleração > 1) e depois parada, com um leve "amassado" ao cair (`\fscx107\fscy90` voltando a 100). As posições vêm da mesma medida de largura do libass.
- **Cinema** substituiu o "letreiro": o título começa com `\fsp` grande (limitado para não passar de 96% da largura), desfocado e transparente, e um `\t` com aceleração 0,35 junta as letras em 1,6 s.
- **Sublinhado** substituiu as "linhas": um traço de cantos arredondados que cresce do centro (`\fscx0` → 100, linear) entre o título e o artista. As duas bolinhas nas pontas saíram em 11/11/2026, a pedido: o traço sozinho ficou mais limpo.
- **Contagens:** todas viraram desenho (`\p3`) em vez de texto. Pontos: três bolinhas que aparecem em sequência e se apagam uma por segundo com um pulso. Números: entram com 210% e assentam em 125%, com uma onda (anel) que se abre atrás. Pílula: trilho translúcido, brilho (`\blur`) e a pílula que encolhe para o centro (`\fscx` com `\an5`). Bolinha: 3 pulos em parábola, cada um aproximado por 8 eventos com `\move` linear, que terminam em cima da primeira palavra no instante em que ela é cantada.
- **Contador nas pausas longas** (`pause_counter`, desligado por padrão): entre o fim de uma linha e o começo da próxima, se a distância for de 10 s ou mais, mostra "INSTRUMENTAL", os segundos que faltam e uma linha que se esvazia, até 3 s antes do canto (quando entra a contagem normal). Os números trocam nos segundos inteiros; o que sai some em 120 ms por cima do que entra, para não piscar. Desde 11/11/2026 vale também para a **introdução longa** ("INTRODUÇÃO", do fim do título até a primeira linha, se forem 10 s ou mais), e depois da última linha aparece **"FIM DA LETRA · Acabou!"** até a tela final ou o fim da música (`END_MIN` = 3 s de folga mínima; sem a duração da música, fica `END_SHOW` = 4 s). Num final de 10 s ou mais, a linha que se esvazia mostra quanto falta. Se a tela final entra logo depois da última linha, ela já diz que acabou e o aviso não aparece.

**Marcar linhas (11/11/2026).** Visão **Foco** (a linha a marcar grande, com a anterior e as próximas) além da Lista; retorno a cada Enter ("✓ Linha N" e a linha pisca); barra que enche enquanto o Enter fica segurado e mostra quando soltar já marca o fim (400 ms); velocidade 0,75× (`playbackRate`, os tempos continuam os da música); pré-rolagem "3 2 1" ao escolher uma linha para remarcar; e a tabela com o texto ao lado do número, ajuste de ±0,1 s, duração, "ouvir esta linha" (toca até o fim marcado ou a próxima marcação) e destaque da linha atual e da que está tocando. **Fica para depois:** a forma de onda real da voz na barra de tempo, que exige gerar os picos no servidor.

**Enter robusto (11/11/2026).** Uma linha chegou a ficar sem marcação com o Foco dizendo "todas marcadas": dois Enters quase juntos davam o mesmo tempo, a marcação nova apagava a anterior e a linha atual pulava duas. Agora: um Enter apertado enquanto outro ainda está segurado é ignorado (uma soltura perdida há mais de 8 s é encerrada sozinha); apertos a menos de 150 ms do anterior são tremida e são ignorados; e uma marcação que empataria (ou ficaria antes de) a linha marcada de cima é recusada, em vez de apagar a de cima. O Foco só diz "todas marcadas" se todas estiverem, e senão oferece ir para a primeira sem marcação. O Enter segurado virou uma borda que pisca em volta da frase enquanto a tecla está apertada e ganha brilho quando soltar já marca o fim. Na Lista, a linha que está tocando não fica mais azul, e as linhas marcadas têm um ícone de OK ao lado do número.

**Ajuda na interface.** Os textos explicativos (subtítulos dos cards, dicas embaixo dos campos, descrições dos interruptores) saíram. No lugar, um botão "?" ao lado do título de cada card ou grupo abre um balão com a explicação detalhada.

**Validação:** 287 testes no Linux (FFmpeg 7.1), incluindo quadros reais da marca e da marca d'água desenhados pelo libass. Os quadros de cada estilo, adorno e da tela final foram conferidos a olho. A interface foi percorrida no Edge + Playwright contra o servidor real (separação e alinhamento simulados), nos modos automático e assistido, até o vídeo gerado tocar no player, sem erros no console.

---

### 8. Etapa Publicar no YouTube (11/11/2026)

Desenho completo em `docs/superpowers/specs/2026-11-11-publicar-youtube-design.md` (o plano de implementação foi executado e removido).

- **Thumbnail desenhada no servidor com o Pillow** (`thumbnail.py`), não imitada em HTML: a prévia é a própria imagem final. Quatro estilos (palco, capa, neon, faixa) seguem o protótipo aprovado; o título vai em maiúsculas, diminui até caber e quebra em duas linhas se ficaria abaixo de 60% do tamanho. Letras que a fonte do estilo não tem (detectadas comparando a máscara do caractere com a de U+10FFFD, sem depender do fontTools) usam o Noto Sans Bold, com aviso; o Noto não tem japonês/coreano, então esses títulos podem sair com quadradinhos.
- **Textos** (`publish_text.py`): título `Música - Banda (Karaoke)`, descrição sempre em português e inglês com o aviso de direitos autorais e as hashtags (só letras e números ASCII), tags até 500 caracteres. "Originalmente interpretada por {banda}" em vez de "pela banda", porque nem todo artista é banda.
- **Estado ao lado do vídeo** (`publish.py`): `X - karaoke.publicar.json`, `.thumb.jpg` e `.capa.jpg` em `output/`, para a etapa sobreviver a recarregar a página e reiniciar o servidor; `clear_output` apaga junto. A capa sai do MP3 com o FFmpeg (`-an -frames:v 1`) ou é enviada pelo usuário, sempre cortada em quadrado.
- **Envio direto desligado até a auditoria** (`youtube.py`): projetos do Google não verificados enviam vídeos travados como privados, sem como torná-los públicos. O envio direto existe, mas só liga quando o usuário marca que a auditoria foi aprovada (`credenciais/youtube.json`). Escopo único `youtube.upload` (por isso o nome do canal não aparece: ler o canal exigiria `youtube.readonly`). A autorização roda fora da fila de gerações, com 3 minutos de limite; o envio é um job da fila, resumível em pedaços de 8 MB, e uma thumbnail recusada (canal sem verificação) não desfaz o envio. As bibliotecas do Google só são importadas dentro de `youtube.py`, então os testes rodam sem elas.

### 9. Reorganização do projeto (12/11/2026)

Sem mudar o que o programa faz: as legendas `.ass`, os comandos do FFmpeg, as thumbnails e o `/api/config` de mais de 100 combinações de opções foram gerados antes e depois e saíram idênticos byte a byte (a única mudança de saída é o escape da barra invertida, abaixo). A interface foi percorrida no Chrome headless (protocolo de depuração) antes e depois de dividir o JavaScript, com geração simulada, e os 34 passos mostraram o mesmo conteúdo, sem erros no console.

- **Gradio removido.** A interface própria cobre tudo. Saíram `app.py`, o marcador em JavaScript do `sync_ui.py` (o resto virou `lyrics/marks.py`), o `render_preview` (passou para `tests/helpers.py`, onde desenha quadros reais para os testes de pixels) e a leitura de cores `rgb()` do ColorPicker do Gradio. O FastAPI, o Uvicorn e o python-multipart, que só estavam instalados porque o Gradio os puxava, agora são dependências declaradas.
- **Pacotes por assunto.** `audio/` (separação, voz ativa), `lyrics/` (limpeza, transcrição, alinhamento, qualidade, marcações, cache), `ass/` (legenda), `publish/` (etapa Publicar) e `web/` (servidor, fila, rotas). O `subtitles.py` (769 linhas) e o `scenes.py` dependiam um do outro por imports dentro de funções e por funções privadas; agora os dois usam uma camada de baixo (`ass/draw.py`, `ass/measure.py`, `ass/styles.py`) e o ciclo acabou.
- **Uma implementação para cada coisa.** Voz ativa (antes em `lyrics.py` e em `alignment.py`, com o mesmo limiar repetido) em `audio/activity.py`; cor em tag do ASS (três funções) em `ass/draw.color_tag`; nome de arquivo seguro (duas) em `pipeline.safe_filename`; o amarelo da marca (quatro lugares) em `config.BRAND_YELLOW`.
- **Escape do texto do usuário unificado.** A letra trocava `\` por `/`, e o título mantinha a `\` seguida de um espaço invisível (U+200B). Ficou a segunda regra para os dois: aparece o que a pessoa digitou, e `\N`/`\h` digitados não viram comandos.
- **Pastas num lugar só (`paths.py`).** Antes, `PROJECT_ROOT` vivia em `cache.py`, `models/` era definido em quatro módulos e `OUTPUT_DIR`/`OUTPUT_ROOT` eram dois nomes para a mesma pasta (trocar um nos testes não trocava o outro). Os módulos leem `paths.X` na hora do uso, e a variável `ONEMORESONG_DATA_DIR` leva modelos, cache, vídeos, logs e credenciais para outra pasta (útil fora do OneDrive, que trava arquivos grandes enquanto sincroniza). A credencial do Google passou a ficar só em `credenciais/`. Nos testes, um `conftest.py` aponta todas as pastas de dados para uma pasta temporária.
- **Dependências com `uv`.** O `requirements.txt` era um `pip freeze` do Linux (com `triton`, `nvidia-cufile`, `cuda-toolkit`, que não existem no Windows, e o `torch+cu128` sem o índice). Agora o `pyproject.toml` lista as dependências diretas, o índice do PyTorch cu128 (também para o `torchvision`) e impede o `onnxruntime` de CPU; o `uv.lock` fixa as versões para Windows e Linux x86_64. O Pillow fica abaixo da 13 e o ctranslate2 abaixo da 4.9, as versões testadas.
- **Registro de erros.** Erros inesperados da fila iam para a interface sem traceback e não ficavam em lugar nenhum; agora vão para `logs/onemoresong.log` (com rotação). A fila espera um trabalho com um `Event` em vez de consultar a cada 50 ms e esquece trabalhos terminados além dos 50 mais recentes.
- **Frontend em módulos ES**, ainda sem etapa de build: o `app.js` (2291 linhas num IIFE) virou 13 arquivos em `frontend/js/`, divididos pelas seções que já existiam. Os imports e exports foram gerados por análise da árvore sintática (acorn), que também acusou as duas variáveis reatribuídas de outro trecho (resolvidas com uma função e juntando "Geração" e "Player" em `job.js`). As medidas que a prévia repetia do Python (posição das linhas, duração da marca, faixas da barra de progresso) vêm do `/api/config` (`layout`). O CSS foi para `frontend/css/`.
- **Testes portáveis.** No Windows, 9 testes falhavam por motivos do sistema (symlink sem privilégio, pasta com `:`, `\` no nome do arquivo); agora passam nos dois sistemas.
- **Documentos.** O `PlanoTecnico.md` virou este `docs/decisoes.md`; o `PlanoOverview.md` (o pedido inicial) e o plano já executado da etapa Publicar saíram; a nota sobre direitos autorais saiu do README para `docs/direitos-autorais.md`; as músicas de teste foram de `assets/` para `samples/`.

## Instalação (tudo gratuito)

Os passos atuais estão no README (`uv sync`; seção 9). Notas que continuam valendo:
- Os modelos são baixados automaticamente na primeira execução e ficam em `models/` (fora do Git): BS-RoFormer (610 MB), Whisper large-v3 (2,9 GB) e MMS_FA (1,2 GB).
- O faster-whisper pede o `onnxruntime` de CPU, que esconde o de GPU. Antes era preciso desinstalar e reinstalar o `onnxruntime-gpu` à mão; hoje o `pyproject.toml` impede a entrada dele (`override-dependencies`).
- No Fedora, compilar o `diffq` exige `sudo dnf install python3.11-devel gcc`.
- As fontes `.ttf` vêm do Google Fonts (licença OFL) e ficam em `assets/fonts/`.

## Ordem de implementação
1. ✅ Salvar este plano como `PlanoTecnico.md`, criar o venv, instalar as dependências e confirmar que a GPU é reconhecida.
2. ✅ `config.py` + testes de `hex_to_ass()`.
3. ✅ `separation.py`: instrumental aprovado pelo usuário.
4. ✅ `lyrics.py` + `alignment.py`: limpeza da letra, transcrição, alinhamento CTC com e sem âncoras, avisos de qualidade, cache.
5. ✅ `subtitles.py` + testes: tags `\kf` corretas, cores e outline no estilo, conferidos em quadros desenhados pelo libass.
6. ✅ `render.py`:
   - escapa os caminhos para o filtro `ass`, testado com uma pasta chamada `Don't Stop: Live, [2020]; teste`;
   - usa NVENC, com libx264 como plano B;
   - reporta o progresso pela saída `-progress`;
   - a Starbenders (3 min 50 s, 1080p) ficou pronta em 17 s, com 7,7 MB.
7. ✅ `pipeline.py` com cache, depois `app.py` com o Gradio:
   - **prévia instantânea das cores** (~0,2 s), um quadro de exemplo desenhado pelo libass a cada mudança;
   - barra de progresso por etapa e resumo final (linhas, origem da letra, idioma);
   - avisos de qualidade e erros em português;
   - download do `.mp4` e do `.ass`;
   - roda só em `127.0.0.1`, sem analytics, uma geração por vez.

   Testado pelo cliente do Gradio:

   | Caso | Resultado |
   |---|---|
   | Trecho novo de 70 s, sem cache | 35 s |
   | Música já processada | 7–8 s |
   | Demob com letra colada | aviso sugerindo a sincronização assistida |
   | Sem música | mensagem de erro clara |
   | Cor inválida | mensagem de erro clara |
8. ✅ Aba de sincronização assistida (`onemoresong/sync_ui.py` + `app.py`):
   - **Marcador:** um `gr.HTML` com JavaScript próprio, com estas teclas:
     - Espaço toca a música (se pausada) ou marca a linha atual;
     - Backspace desfaz;
     - ←/→ voltam ou avançam 3 s;
     - Esc pausa;
     - clicar numa linha volta 2 s antes da marcação dela, para remarcar.
   - **Envio das marcações ao Python:** por dados de evento (`trigger('input', {marks})`), sem mudar o valor do componente, para o player não ser recriado.
   - **Tabela editável:** só a coluna "Início" pode ser editada e aceita `83.5` ou `1:23.5`. Ela valida a ordem das marcações.
   - **Proteções:** remarcar uma linha fora de ordem apaga as marcações inconsistentes. Se a música ou a letra mudar depois de carregar, o programa pede para carregar de novo.
   - **As duas gerações dividem a mesma fila** (`concurrency_id="gpu"`).
   - **Testado num Firefox headless de verdade** (WebDriver BiDi):
     - envio da música, letra colada, troca de aba, áudio no player;
     - 3 marcações com a tecla Espaço, a tabela atualizada pelo Python;
     - vídeo gerado "a partir de 3 marcações", 0 erros no console.

9. ✅ Manutenção (10/11/2026):
   - **Aba "Armazenamento":** mostra o uso do cache e de `output/`, com botões para apagar cada um, que pedem confirmação.
     - Só apaga pastas com nome de hash e arquivos `.mp4`/`.ass`, sem seguir links simbólicos.
     - Entra na fila `gpu`, para nunca apagar arquivos de uma geração em andamento.
     - Testado no Firefox headless com pastas falsas.
   - **Temporários do Gradio:** apagados automaticamente depois de 1 dia (`delete_cache`).
   - **`README.md`:** instalação, uso, opções, tempos medidos, problemas comuns, estrutura e licenças. O modelo MMS é CC-BY-NC 4.0, ou seja, só para uso não comercial.

10. ✅ Modo "já tenho o vocal e o instrumental separados" (10/11/2026):
    - **`AudioSource`** no `pipeline.py`: representa a música completa ou o par de faixas, e o resto do fluxo não muda.
    - **Preparo das faixas** (`use_provided_stems`):
      - confere a duração (diferença máxima de 0,5 s) e converte para WAV 44,1 kHz estéreo;
      - aceita qualquer formato que o FFmpeg leia;
      - cache em pasta própria, com o hash dos dois arquivos na ordem (vocal, instrumental).
    - **Sincronização assistida:** o player toca a mistura vocal + instrumental (`mix.mp3` no cache, servido via `allowed_paths`).
    - **Testado pela interface:**

      | Caso | Resultado |
      |---|---|
      | Faixas em MP3 + FLAC, primeira vez | 16 s, sem separação |
      | Mesmas faixas de novo | 8 s, pelo cache |
      | Falta uma faixa | erro claro |
      | Durações diferentes | erro claro |
      | Faixas + marcações | 11 s |
      | Alternância de campos no navegador | 0 erros |

11. ✅ Tamanho da fonte e título (10/11/2026):
    - **Tamanho da fonte:** 40–150 px em 1080p, padrão 81, proporcional em 720p.
    - **Título e artista opcionais**, com a lógica em `plan_title()`:
      - com introdução de 3 s ou mais, o título fica 6 s no máximo, sem acrescentar tempo;
      - com introdução curta, acrescenta o silêncio necessário para 4 s de título e desloca a legenda e o áudio (`adelay`) juntos;
      - a letra só aparece depois que o título some (`layout_events(earliest=...)`);
      - o tempo acrescentado não gera contagem regressiva.
    - **Bugs pegos pelos testes:**
      - faltava o respiro de 0,3 s quando o canto começa no instante 0;
      - a primeira linha aparecia por cima do título depois do deslocamento.
      - Um teste agora cobre 14 durações de introdução, de 0 a 30 s.
    - **`tests/test_app.py`:** confere que cada campo da interface chega na opção certa, porque são cerca de 15 parâmetros posicionais.

## Resultados dos testes (09/11/2026)
- **Música difícil** (Demob Happy, "Vodou Science", `samples/MusicTest.mp3`):
  - a voz está ~22 dB abaixo dos instrumentos e é abafada;
  - a transcrição do Whisper só alucinou;
  - o CTC acertou os tempos de referência do meio da música (89 s e 112 s) com erro de 0–2 s, mas errou o início em ~15 s. É o caso de uso da sincronização assistida.
- **Música comum** (Starbenders, "Time Stops"): a transcrição automática da voz separada funcionou bem, com confiança média de 0,89.
- **Resultado do passo 4:**

  | Cenário | Tempo | Resultado |
  |---|---|---|
  | Demob, automático | 8 s | Erro com pedido para colar a letra (todo o texto era alucinação e foi filtrado) |
  | Demob, letra colada | 2,5 s | 2 dos 3 tempos certos; o aviso sugere a sincronização assistida |
  | Demob, letra + 3 marcações | 1,2 s | Erro de +0,38 / −0,02 / +0,32 s, sem aviso |
  | Starbenders, automático | 5,4 s | 28 linhas, uma por verso, idioma en (95%), cobertura 80%, sem aviso |

## Verificação
- **Unitários (`pytest`):**
  - `hex_to_ass("#FF8000") == "&H000080FF"`;
  - `build_ass` produz um estilo com os valores certos de `PrimaryColour`, `SecondaryColour`, `OutlineColour` e `Outline`;
  - a soma das durações `\kf` de cada linha bate com o tempo da linha.
- **Ponta a ponta:**
  - rodar `server.py`, enviar um MP3 de teste (o usuário fornece um, ou uma música livre de direitos) e gerar o vídeo;
  - `ffprobe output/*.mp4` deve mostrar vídeo H.264 com a resolução escolhida e áudio AAC com a mesma duração do MP3;
  - extrair quadros com `ffmpeg -ss 30 -i out.mp4 -frames:v 1 frame.png` e conferir o fundo, as cores da legenda e do outline e o destaque parcial;
  - assistir a um trecho para conferir que a voz original sumiu e a letra está em sincronia;
  - repetir com outras cores e confirmar que a segunda geração reaproveita o cache e leva só segundos;
  - repetir colando a letra e confirmar que o texto exibido é exatamente o colado.
- **Sincronização (tempos de referência do `MusicTest.mp3`, informados pelo usuário):**
  - "Once upon a time I knew" em 20 s;
  - 1º "Vodou science" em 89 s;
  - 1º "Look what you're doing in the name of love" em 112 s.
  - O alinhamento automático deve acertar os dois últimos com erro de até 2 s. Com âncoras, todos os três devem bater.
