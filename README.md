<div align="center">

# 🎤 One More Song

**Karaokê automático, feito no seu computador.**
Recebe uma música, tira a voz, sincroniza a letra palavra por palavra e entrega um vídeo MP4 com o preenchimento progressivo do karaokê clássico — sobre o fundo, a fonte e as animações que você escolher.

</div>

> [!IMPORTANT]
> **Um karaokê fora de sincronia é pior que nenhum.**
> Por isso o programa nunca finge certeza: quando a voz é difícil de reconhecer, ele avisa — e oferece a sincronização assistida, em que você marca o começo das linhas ouvindo a música e a máquina encaixa as palavras.

Quase toda decisão aqui segue disso. A transcrição traz um aviso quando a confiança é baixa; o alinhamento da letra devolve uma confiança por palavra; o cache tem versão, para um resultado antigo nunca passar por novo; e a legenda é medida exatamente como o libass a desenha, para a palavra que "cresce" cair em cima da palavra de baixo.

Tudo roda **localmente**, com programas e modelos de IA gratuitos. Nada é enviado para a internet — a única exceção é o envio ao YouTube, que você liga e aciona.

---

## Índice

| Seção | Para quem |
|:---|:---|
| **[O que ele não é](#o-que-ele-não-é)** | Todos. Seis linhas que evitam expectativa errada |
| **[Como a música atravessa o sistema](#como-a-música-atravessa-o-sistema)** | Todos. O caminho em quatro passos, e depois cada passo por dentro |
| **[Os conceitos](#os-conceitos)** | Comece aqui se for mexer no código. 26 termos, e é o que faz o resto ser legível |
| **[Como usar](#como-usar)** | **Quem usa.** As cinco etapas da interface, tecla por tecla |
| **[As opções do vídeo](#as-opções-do-vídeo)** | Quem usa. Todas as opções, com padrão e faixa |
| **[Onde um modelo de IA é usado](#onde-um-modelo-de-ia-é-usado)** | Todos. O mapa: três modelos, em que passo cada um entra, e o que roda sem nenhum |
| **[O repositório](#o-repositório)** | Engenharia. Pasta por pasta, arquivo por arquivo |
| **[Desenvolvimento](#desenvolvimento)** | Engenharia. Instalação, ambiente, testes e as armadilhas |
| **[A API](#a-api)** | Engenharia. As 17 rotas, com exemplo de cada uma e todos os erros |
| **[O que o programa guarda](#o-que-o-programa-guarda)** | Todos. Cada arquivo em disco, o formato, e o que pode ser apagado |
| **[Desempenho](#desempenho)** | Todos. Quanto tempo leva, e o que deixa mais lento |
| **[Problemas comuns](#problemas-comuns)** | Quem usa. O sintoma, a causa e o que fazer |
| **[Licenças e créditos](#licenças-e-créditos)** | Todos. Antes de publicar qualquer vídeo |
| **[Onde olhar o quê](#onde-olhar-o-quê)** | Todos. Roteiro por pergunta |
| **[Estado](#estado)** | Produto. O que está pronto, e o que falta |
| **[Adendo — os modelos, a fundo](#adendo--os-modelos-a-fundo)** | **Quem quer entender.** Um estudo: áudio digital, transformers, BS-RoFormer, Whisper, wav2vec 2.0, CTC, alinhamento forçado e as licenças — do zero até o que o código faz |

---

## O que ele não é

| Não | Por quê |
|:---|:---|
| **Não é um serviço na nuvem** | O servidor só aceita conexões do próprio computador (`127.0.0.1`). As fontes da interface vêm do próprio programa, e nada busca a internet — o envio ao YouTube é a exceção, e começa desligado |
| **Não é um editor de vídeo** | Ele monta **um** tipo de vídeo: fundo + letra sincronizada + instrumental. A legenda `.ass` sai junto, para quem quiser ajustar à mão num editor de legendas como o Aegisub |
| **Não acerta toda música sozinho** | A sincronização depende de a voz ser reconhecível. Voz baixa, abafada ou cheia de efeitos derruba a transcrição e o alinhamento — e é exatamente por isso que existe a sincronização assistida, e o aviso que a sugere |
| **Não inventa a letra quando você a cola** | Com a letra colada, o texto do vídeo é **exatamente** o que você escreveu. O modelo só decide *quando* cada palavra é cantada, nunca *o que* é cantado |
| **Não depende de GPU, mas sofre sem ela** | Tudo roda na CPU, com os mesmos resultados. Só fica muitas vezes mais lento — a separação da voz é a parte mais pesada |
| **Não resolve direitos autorais** | O vídeo publica duas obras protegidas: a gravação (o instrumental vem dela) e a letra. O programa gera o vídeo; a autorização para publicar é outra questão — [`docs/direitos-autorais.md`](docs/direitos-autorais.md) |

---

## Como a música atravessa o sistema

```text
  VOCÊ                           O ONE MORE SONG                              O RESULTADO
  ────                           ───────────────                              ───────────

  música.mp3  ──┐                ┌────────────────────────────┐
     ou         ├─ envio ───────>│ pasta temporária de envios │  apagada quando o servidor fecha
  vocal + inst. ┘                └──────────────┬─────────────┘
  letra (opcional)                              │
  visual escolhido                              │  1 · SEPARAÇÃO — tira a voz          (BS-RoFormer)
                                                v
                                 ┌────────────────────────────┐
                                 │ cache/<sha256>/            │  vocals.wav + instrumental.wav
                                 │   reaproveitado na próxima │
                                 └──────────────┬─────────────┘
                                                │
                                                │  2 · LETRA — quando cada palavra é cantada
                                                │      sem letra:  transcrição            (Whisper large-v3)
                                                │      com letra:  alinhamento forçado    (MMS + CTC)
                                                v
                                 ┌────────────────────────────┐
                                 │ cache/<sha256>/timings_*   │  palavras com início, fim e confiança
                                 └──────────────┬─────────────┘
                                                │
                                                │  3 · LEGENDA — o ASS do karaokê     (sem modelo)
                                                v
                                 ┌────────────────────────────┐
                                 │ output/<música> - karaoke  │──────────>  .ass  (editável)
                                 │        .ass                │
                                 └──────────────┬─────────────┘
                                                │
                                                │  4 · VÍDEO — FFmpeg                 (sem modelo)
                                                v
                                 ┌────────────────────────────┐
                                 │ output/<música> - karaoke  │──────────>  .mp4
                                 │        .mp4                │
                                 └──────────────┬─────────────┘
                                                │
                                                │  PUBLICAR — thumbnail, textos, YouTube (opcional)
                                                v
                                     .publicar.json · .thumb.jpg · .capa.jpg
```

Quatro passos, e cada um decide **uma** coisa: o que é voz, quando cada palavra é cantada, como a letra aparece na tela, e como tudo vira um arquivo de vídeo. Só os dois primeiros usam inteligência artificial — e os dois ficam em cache.

> [!NOTE]
> **O cache é o que torna o programa usável.** Separar a voz leva cerca de um minuto; sincronizar a letra, alguns segundos. Mudar a cor, a fonte ou a animação refaz só os passos 3 e 4 — e a mesma música sai de novo em segundos.

### Os quatro passos, um a um

Isto é `pipeline.run` em `onemoresong/pipeline.py`, na ordem em que roda. Cada passo diz **o que lê, o que decide, o que escreve, quando é pulado e o que acontece quando falha**.

---

#### 1 · Separação — o que é VOZ

| | |
|:---|:---|
| **Lê** | O arquivo de música que você enviou (qualquer formato que o FFmpeg leia) |
| **Decide** | O modelo BS-RoFormer estima, para cada ponto de tempo e frequência, quanto do som é voz. O instrumental é o que sobra |
| **Escreve** | `cache/<sha256 da música>/vocals.wav` e `instrumental.wav`, WAV 44,1 kHz estéreo |
| **É pulado quando** | Os dois arquivos já existem nessa pasta — a mesma música, byte a byte, já foi separada |
| **Se falhar** | Nada fica pela metade: a separação escreve numa pasta temporária (`.sep-…`) **dentro** da pasta do cache e só move os dois arquivos no fim. Um erro no meio deixa o cache como estava |
| **Barra de progresso** | 0 % → 55 %. O separador não informa progresso interno, então a barra pula de uma vez |

**No modo "vocal e instrumental separados"** o modelo não roda. O programa confere as durações das suas duas faixas (diferença máxima de 0,5 s), converte as duas para WAV 44,1 kHz estéreo e as guarda numa pasta de cache cujo nome é o SHA-256 *dos dois hashes*, na ordem vocal → instrumental.

**Por que guardar pelo hash do conteúdo, e não pelo nome do arquivo.** Duas músicas com o mesmo nome são músicas diferentes; a mesma música renomeada é a mesma música. O SHA-256 dos bytes é a identidade que não mente, e a limpeza do cache reconhece exatamente esse formato — 64 caracteres hexadecimais — e nada mais.

---

#### 2 · Letra — QUANDO cada palavra é cantada

| | |
|:---|:---|
| **Lê** | `vocals.wav` (nunca a música original: a voz isolada dá resultados melhores nos dois caminhos), a letra colada (se houver), o idioma e as marcações da sincronização assistida |
| **Decide** | Sem letra: o Whisper transcreve a voz e o programa agrupa as palavras em linhas. Com letra: o modelo MMS encontra, dentro do áudio, onde cada palavra da sua letra está |
| **Escreve** | `cache/<sha256>/timings_<chave>.json`: as linhas, cada palavra com início, fim e confiança, o modo, o idioma e o aviso de qualidade |
| **É pulado quando** | Já existe um `timings_<chave>.json` com a mesma chave — mesma versão do algoritmo, mesma voz, mesma letra, mesmo idioma, mesmas marcações |
| **Se falhar** | Erro com mensagem em português (ex.: *"Não foi possível reconhecer a letra. Cole a letra para sincronizá-la."*). Nada é gravado no cache |
| **Barra de progresso** | 55 % → 75 % |

**O passo a passo, com a letra colada:**

```text
  1. a letra é limpa                    cabeçalho e "You might also like" do Genius, [Refrão],
                                        "Embed", letras cirílicas/gregas disfarçadas de latinas
  2. a chave do cache é calculada       versão + identidade da voz + letra + idioma + marcações
     já existe?  → devolve o que está gravado, e acabou
  3. a voz é lida em 16 kHz mono        e passa pelo modelo em blocos de 20 s (com 2 s de contexto)
  4. o modelo devolve, a cada 20 ms,    a probabilidade de cada letra do alfabeto (a–z, ') e do "branco"
  5. a música é dividida em janelas     uma janela entre cada duas marcações (sem marcações: uma só)
  6. em cada janela, o Viterbi CTC      acha o caminho mais provável que soletra a letra inteira, em ordem
  7. a voz ativa corrige o resultado    palavras jogadas para o outro lado de um silêncio voltam;
                                        a última palavra da linha se estende enquanto a voz continua
  8. a qualidade é avaliada             mediana da confiança baixa → aviso sugerindo a assistida
  9. tudo é gravado no cache
```

**Sem letra**, os passos 3 a 7 viram: detectar o idioma em vários trechos da voz, transcrever com o Whisper (com detecção de voz, sem condicionar no texto anterior), descartar as frases que o Whisper costuma inventar em silêncio (*"Thanks for watching"*), agrupar as palavras em linhas de até 42 caracteres e medir quanto da voz ativa ficou coberto pela letra.

O [Adendo](#adendo--os-modelos-a-fundo) explica cada um desses passos por dentro.

---

#### 3 · Legenda — como a letra APARECE

| | |
|:---|:---|
| **Lê** | As linhas com tempo do passo 2, as opções visuais e a duração do instrumental |
| **Decide** | Quando cada linha aparece e some, em que posição, com que tamanho (reduzida só o necessário para caber), quanto tempo de abertura e de tela final cabe, onde entram as contagens |
| **Escreve** | `output/<nome da música> - karaoke.ass` |
| **É pulado quando** | Nunca. É rápido (frações de segundo) e depende de tudo o que você escolheu |
| **Se falhar** | Só com dados impossíveis (ex.: zero linhas) — mensagem de erro, nenhum vídeo |
| **Barra de progresso** | 75 % → 78 % |

**Sem modelo de IA.** É geometria e aritmética de tempo: o arquivo ASS (o formato de legenda do Aegisub) já tem cores, contorno e a tag `\kf`, que pinta a palavra da esquerda para a direita durante um tempo dado. O programa só precisa escrever os tempos certos e os enfeites certos.

---

#### 4 · Vídeo — o ARQUIVO

| | |
|:---|:---|
| **Lê** | `instrumental.wav`, a legenda `.ass`, a imagem ou o vídeo de fundo (se escolhidos) |
| **Decide** | Monta **um** grafo de filtros do FFmpeg: fundo → efeitos do fundo → visualizador → legenda; e o áudio com o silêncio de abertura e de tela final |
| **Escreve** | `output/<nome da música> - karaoke.mp4` (H.264 + AAC 192 kbps, 30 quadros/s, `faststart`) |
| **É pulado quando** | Nunca |
| **Se falhar** | Tenta o próximo codificador da lista: primeiro `h264_nvenc` (placa NVIDIA), depois `libx264` (CPU). Se todos falharem, apaga o MP4 pela metade e mostra o fim do log de erro de cada um |
| **Barra de progresso** | 78 % → 100 %, contínua: o FFmpeg informa o tempo já gerado (`-progress`) |

---

#### Depois — Publicar (opcional)

Logo depois de gerar, o servidor cria o estado da etapa Publicar **ao lado do vídeo**: `<nome> - karaoke.publicar.json`, a capa embutida no MP3 (se houver) em `.capa.jpg`, e — quando a etapa é aberta — a thumbnail em `.thumb.jpg`. Se isso falhar, o vídeo continua valendo: o erro vai para o log e a geração termina normalmente.

---
## Os conceitos

O vocabulário é específico, e cada termo tem uma fronteira que importa. Os 26 conceitos abaixo estão agrupados por onde entram no caminho da música.

| Grupo | Conceitos | O passo |
|:---|:---|:---|
| [**Entra**](#entra) | [Origem do áudio](#origem-do-áudio) · [Envio](#envio) · [Faixas separadas](#faixas-separadas-stems) | antes do 1 |
| [**É separado**](#é-separado) | [Separação de fontes](#separação-de-fontes) · [Cache por música](#cache-por-música) | [1 · Separação](#1--separação--o-que-é-voz) |
| [**É sincronizado**](#é-sincronizado) | [Letra limpa](#letra-limpa) · [Transcrição](#transcrição) · [Alinhamento forçado](#alinhamento-forçado) · [Marcação](#marcação-âncora-e-fim-de-linha) · [Janela](#janela) · [Voz ativa](#voz-ativa) · [Aviso de qualidade](#aviso-de-qualidade) · [Chave do cache da letra](#chave-do-cache-da-letra) | [2 · Letra](#2--letra--quando-cada-palavra-é-cantada) |
| [**Vira legenda**](#vira-legenda) | [ASS](#ass) · [Preenchimento](#preenchimento-kf) · [Linha e posição](#linha-e-posição) · [Medida igual à do libass](#medida-igual-à-do-libass) · [Abertura e deslocamento](#abertura-e-deslocamento) · [Contagem](#contagem) · [Contador de pausa](#contador-de-pausa) · [Tela final e complemento](#tela-final-e-complemento) · [Marca e marca d'água](#marca-e-marca-dágua) | [3 · Legenda](#3--legenda--como-a-letra-aparece) |
| [**Vira vídeo**](#vira-vídeo) | [Grafo de filtros](#grafo-de-filtros) · [Codificador e plano B](#codificador-e-plano-b) | [4 · Vídeo](#4--vídeo--o-arquivo) |
| [**É publicado**](#é-publicado) | [Estado de publicação](#estado-de-publicação) · [Thumbnail](#thumbnail) · [Envio direto e auditoria](#envio-direto-e-auditoria) | [Publicar](#depois--publicar-opcional) |

Cada conceito responde seis perguntas: **o que é**, **para que existe**, **como funciona**, **onde vive**, **quando roda** e — a que costuma ensinar mais — **o que não é**.

---

### Entra

#### Origem do áudio

**O que é.** De onde vem o som: a **música completa** (o programa separa a voz) ou o **vocal e o instrumental já separados** (você separou em outro lugar).

**Para que existe.** Para que o resto do caminho não precise saber a diferença. Os dois modos terminam no mesmo lugar — um `vocals.wav` e um `instrumental.wav` no cache — e a partir dali tudo é igual.

**Como funciona.** `AudioSource` em `pipeline.py` é um objeto imutável com três campos: `mix`, `vocals`, `instrumental`. Música completa preenche só `mix`; faixas separadas preenchem só os outros dois. `from_inputs` valida (as duas faixas precisam existir e ser arquivos diferentes) e `key()` devolve a identidade da origem — usada para perceber que você trocou a música depois de carregar a sincronização assistida.

**Onde vive.** `onemoresong/pipeline.py`.

**O que não é.** Não é o nome do vídeo. O vídeo é batizado pela música completa ou, no modo de faixas, pelo arquivo **instrumental** (`name_source`).

#### Envio

**O que é.** Um arquivo que a interface mandou ao servidor: música, vocal, instrumental, imagem ou vídeo de fundo.

**Para que existe.** Porque o navegador não pode entregar um caminho do disco ao programa: ele entrega bytes. O envio guarda esses bytes num lugar que o programa controla, confere o tipo e devolve um identificador.

**Como funciona.** Cada envio vai para `<pasta temporária>/<id>/<nome do arquivo>`. O nome é limpo (caracteres proibidos no Windows viram `_`) e a extensão tem de bater com o tipo pedido. Então o arquivo é **inspecionado**: áudio e vídeo pelo `ffprobe` (que devolve a duração), imagem pelo Pillow (que devolve largura e altura). Arquivo que não abre é apagado e recusado com mensagem — antes de virar erro no meio de uma geração.

**Onde vive.** `onemoresong/web/uploads.py`. A pasta é criada quando o servidor sobe e **apagada quando ele fecha**: um envio só vale na sessão.

**O que não é.** Não é o cache. O envio é efêmero; o cache (a voz separada, a letra sincronizada) fica, porque é caro de refazer.

#### Faixas separadas (stems)

**O que é.** "Stem" é o nome de cada trilha de uma música separada: voz, bateria, baixo… Aqui são duas: o **vocal** e o **instrumental**.

**Para que existe.** Para quem tem algo melhor que a separação automática — stems oficiais, uma versão instrumental oficial, ou faixas separadas no Moises ou no UVR.

**Como funciona.** `use_provided_stems` confere as durações (o `ffprobe` de cada faixa; diferença máxima de **0,5 s**, porque codificadores de MP3 acrescentam uns 50 ms e faixas de versões diferentes passam muito disso), converte as duas para WAV 44,1 kHz estéreo e grava no cache. Para a sincronização assistida, `mix_stems` mistura as duas num `mix.mp3` (com um limitador para não estourar), que é o que você ouve no player.

**O que não é.** O vocal **não aparece no vídeo**. Ele só serve para sincronizar a letra; o que toca é o instrumental, como você enviou.

---

### É separado

#### Separação de fontes

**O que é.** Tirar de uma mistura de sons uma das fontes que a compõem — aqui, a voz.

**Para que existe.** É o que faz um karaokê: o vídeo toca o instrumental. E é o que deixa a sincronização possível: a transcrição e o alinhamento funcionam muito melhor sobre a voz isolada do que sobre a música inteira.

**Como funciona.** O modelo BS-RoFormer olha o espectrograma da música (energia por tempo × frequência) e prevê uma **máscara**: para cada ponto, quanto é voz. A máscara aplicada à mistura dá a voz; a mistura menos a voz dá o instrumental. Roda em meia precisão (fp16) na GPU, cerca de duas vezes mais rápido, com resultado igual ao de precisão cheia (diferença medida de −92 dB). O [Adendo](#c--bs-roformer-a-separação-da-voz) explica a arquitetura inteira.

**Onde vive.** `onemoresong/audio/separation.py`. O modelo fica em `models/separator/` (610 MB) e é carregado **uma vez** por execução do servidor.

**O que não é.** Não é perfeita. Sobra um pouco de voz no instrumental ("sangramento"), sobretudo em backing vocals, coros e reverb longo — o modelo tira o que reconhece como a voz principal.

#### Cache por música

**O que é.** Uma pasta por música em `cache/`, com nome igual ao SHA-256 do arquivo.

**Para que existe.** Para que a segunda geração da mesma música não refaça o que é caro. Na prática, é a diferença entre um minuto e meio e sete segundos.

**Como funciona.** `cache_dir_for` lê o arquivo em blocos de 1 MB, calcula o SHA-256 e cria a pasta. Dentro dela ficam a voz, o instrumental, um `timings_<chave>.json` por combinação de letra/idioma/marcações, e o `mix.mp3` do modo de faixas. A limpeza (`clear_cache`) só apaga pastas cujo nome tem exatamente 64 caracteres hexadecimais e que não são links simbólicos — qualquer outra coisa que você puser em `cache/` fica intocada.

**Onde vive.** `onemoresong/cache.py`; a pasta em `paths.CACHE_DIR`.

**O que não é.** Não guarda o vídeo. Vídeo e legenda vão para `output/`, e mudam a cada geração.

---

### É sincronizado

#### Letra limpa

**O que é.** A letra colada depois de passar por `clean_lyrics`: só as linhas do karaokê, sem lixo.

**Para que existe.** A letra costuma vir do Genius, e o Genius põe coisas que não são cantadas: um cabeçalho *"123 Contributors"*, o título seguido de *"Lyrics"*, blocos *"You might also like"* com três recomendações, marcações `[Chorus]`, um *"Embed"* grudado na última linha — e letras cirílicas ou gregas idênticas às latinas, inseridas contra cópia automática. Um "е" cirílico no meio de "never" quebra o alinhamento, porque o modelo só conhece o alfabeto latino.

**Como funciona.** Remove o cabeçalho, os blocos de recomendação (reconhecidos pela forma: seis linhas com o mesmo artista nas posições 2, 4 e 6), as linhas `[...]`, o sufixo `Embed`, e troca homóglifos **só em palavras que misturam alfabetos** — uma letra inteira em russo continua em russo. Linhas vazias somem: **cada linha que sobra é uma linha do vídeo**, e as marcações da sincronização assistida se referem a esses índices.

**Onde vive.** `onemoresong/lyrics/clean.py`. O teste usa `samples/MusicTest.lyrics.txt`, que mantém um "е" cirílico de propósito.

**O que não é.** Não corrige erro de digitação nem acrescenta palavras. O que você colou é o que aparece.

#### Transcrição

**O que é.** Descobrir a letra **e** o tempo de cada palavra só pelo áudio, quando você não cola a letra.

**Para que existe.** Para o caso mais cômodo: enviar a música e pronto.

**Como funciona.** O Whisper large-v3 (via faster-whisper, com o stable-ts por cima) detecta o idioma em quatro trechos com voz, transcreve com detecção de atividade de voz e devolve palavras com tempo e probabilidade. Frases que o Whisper inventa em trechos sem fala são descartadas por uma lista (`_HALLUCINATIONS`). Depois, `group_words_into_lines` monta as linhas: quebra forte em pausa de 3 s ou fim de frase; quebra fraca em pausa de 1 s ou palavra com maiúscula (o Whisper capitaliza início de verso — menos o pronome "I"); e linha com mais de 42 caracteres é dividida no melhor ponto (antes de maiúscula, depois de vírgula, na maior pausa, preferindo metades parecidas).

**Onde vive.** `onemoresong/lyrics/transcribe.py`. O modelo fica em `models/whisper/` (2,9 GB).

**O que não é.** Não é confiável em voz difícil. Na música de teste mais difícil, o Whisper só alucinou — e o programa avisa, em vez de entregar um vídeo com letra inventada.

#### Alinhamento forçado

**O que é.** Dado um áudio **e** o texto que é dito nele, descobrir quando cada palavra começa e termina. "Forçado" porque o texto é fixo: o modelo não escolhe as palavras, só as posiciona.

**Para que existe.** É mais preciso que a transcrição, e o texto sai exatamente como você escreveu. É o caminho recomendado sempre que você tem a letra.

**Como funciona.** O modelo MMS (wav2vec 2.0 treinado em mais de mil línguas) olha a voz a cada 20 ms e diz a probabilidade de cada letra de `a` a `z`, do apóstrofo e de um símbolo "branco". O algoritmo de Viterbi acha o caminho mais provável que soletra a letra inteira, em ordem, atravessando esses quadros. Entre as palavras vai um símbolo curinga (`*`), que absorve trechos sem letra — introdução, solo, um "uh" que não está escrito. O resultado é o quadro inicial e final de cada palavra e uma **confiança** (a probabilidade média que o modelo deu às letras da palavra nos quadros que ela ocupou).

**Onde vive.** `onemoresong/lyrics/align.py`; o Viterbi é implementação própria (`ctc_viterbi`), porque o `forced_align` do torchaudio 2.11 devolve caminhos errados com o curinga. O modelo fica em `models/mms_fa/` (1,2 GB). O [Adendo](#e--mms-wav2vec-20-ctc-e-o-alinhamento-forçado) explica CTC e Viterbi do zero.

**O que não é.** Não funciona com alfabetos não latinos — japonês, coreano, russo. A palavra é reduzida a `a–z'` (`Coração` → `coracao`); uma palavra sem nenhuma letra latina fica com duração zero. Para essas línguas, use a transcrição.

#### Marcação (âncora e fim de linha)

**O que é.** O instante em que você, ouvindo a música, apertou o Enter no começo de uma linha (a **âncora**) — e, se segurou o Enter até a linha acabar, o instante em que soltou (o **fim**).

**Para que existe.** Para as músicas em que o modelo erra sozinho. Uma marcação a cada linha transforma um problema difícil (achar a letra inteira numa música de 4 minutos) em vários fáceis (achar três palavras em quatro segundos).

**Como funciona.** A interface manda as marcações como as linhas de uma tabela: número, início, fim, letra. `marks_from_rows` converte e valida: aceita `83.5`, `83,5` ou `1:23.5`; fim sem início é erro; fim antes do início é erro; uma linha não pode começar antes da linha marcada de cima; o fim de uma linha não pode passar do começo da próxima marcada. A interface repete as mesmas regras para avisar antes de enviar — mas a validação que vale é a do servidor.

**Onde vive.** `onemoresong/lyrics/marks.py` (validação) e `frontend/js/sync.js` (o player e as teclas).

**O que não é.** Não precisa ser em toda linha. Marcar só o começo de cada estrofe já ajuda; o programa encaixa as linhas sem marcação entre as marcadas.

#### Janela

**O que é.** Um trecho do áudio e o pedaço da letra que tem de caber nele.

**Para que existe.** Para que um erro numa parte da música não arraste o resto. Sem marcações, a música inteira é uma janela só; com marcações, cada linha marcada abre uma janela que vai até a próxima marcação.

**Como funciona.** `build_windows` corta a música nas âncoras. Cada janela começa **0,5 s antes** da marcação (quem marca costuma apertar um pouco atrasado) e termina na próxima marcação — ou no **fim marcado**, se você segurou o Enter. Quando há fim marcado, as linhas seguintes sem marcação ganham uma janela própria, do fim até a próxima âncora. Depois de alinhar todas, `_make_monotonic` garante que nenhuma palavra comece antes do fim da anterior (as margens de 0,5 s se sobrepõem).

**Onde vive.** `onemoresong/lyrics/align.py`.

**O que não é.** Não é um bloco de processamento do modelo. O modelo processa a voz em blocos de 20 s com 2 s de contexto de cada lado — isso é sobre memória da GPU, não sobre a letra.

#### Voz ativa

**O que é.** Uma máscara que diz, quadro a quadro, se há voz soando na faixa vocal.

**Para que existe.** Para corrigir dois erros típicos do alinhamento em vogais arrastadas ("oh yeeeah"): o modelo não reconhece a palavra esticada e **a joga para o outro lado de um silêncio**, colada na linha seguinte; e marca o fim da palavra quando para de reconhecer as letras — bem antes de a nota acabar, e o preenchimento do karaokê termina antes da voz.

**Como funciona.** O volume de cada quadro é medido em dB (raiz da média dos quadrados das amostras); é "voz ativa" o que fica até **25 dB abaixo do pico** (o percentil 95, para um estalo isolado não virar o pico). Buracos menores que 0,25 s (respiração, consoante) contam como voz. Com essa máscara:
- `_reattach_stray_words` acha linhas partidas por um silêncio de 1 s ou mais em que um pedaço tem confiança baixa, e realinha a linha inteira só dentro do trecho de voz do pedaço principal;
- `_follow_held_notes` estende a última palavra de cada linha enquanto a voz continua (até 3 s a mais, e nunca além do começo da próxima linha); com fim marcado, vai até o fim marcado.

A transcrição usa o mesmo critério, em quadros de 0,1 s, para medir a **cobertura**: quanto da voz ativa caiu dentro de alguma linha.

**Onde vive.** `onemoresong/audio/activity.py` (o cálculo), `lyrics/align.py` (as correções) e `lyrics/quality.py` (a cobertura).

**O que não é.** Não é um detector de voz treinado. É só volume — o que funciona porque a faixa já é a voz separada.

#### Aviso de qualidade

**O que é.** Uma frase que a interface mostra quando a sincronização provavelmente ficou ruim, com um atalho para refazer.

**Para que existe.** Para que um vídeo errado nunca pareça certo. O aviso é calibrado em músicas reais: numa voz clara a confiança fica alta; numa voz quase inaudível, despenca.

**Como funciona.** `assess_quality` olha, nesta ordem:

| Caminho | Sinal | Limite | Medido nas músicas de teste |
|:---|:---|:---|:---|
| Transcrição | certeza do idioma | < 0,6 | 0,37–0,40 (voz difícil, "ucraniano") vs 0,95 (voz clara) |
| Transcrição | cobertura da voz ativa | < 40 % | 12 % vs 79 % |
| Transcrição | mediana da probabilidade das palavras | < 0,5 | ~0,9 numa música clara |
| Letra colada | mediana da confiança das linhas | < 0,15 | ~0,05 vs ~0,29 |

Com marcações, não há aviso: você já conferiu onde as linhas começam.

**Onde vive.** `onemoresong/lyrics/quality.py`.

**O que não é.** Não é uma nota. É um alarme binário com um motivo — *"não foi possível identificar o idioma da voz"*, *"boa parte do canto ficou sem letra"* —, porque um "7 de 10" não diz o que fazer.

#### Chave do cache da letra

**O que é.** Os 16 primeiros caracteres do SHA-256 de tudo o que pode mudar o resultado: a versão do algoritmo, a identidade da voz (caminho, tamanho e data de modificação), a letra limpa, o idioma, as marcações e os fins.

**Para que existe.** Para que a mesma pergunta devolva a resposta gravada, e uma pergunta diferente nunca devolva uma resposta antiga.

**Como funciona.** `_cache_key` serializa tudo em JSON e calcula o hash; o arquivo é `timings_<chave>.json`. A constante `CACHE_VERSION` entra na chave: **mudou o algoritmo de sincronização, sobe a versão** — e todo cache antigo deixa de ser encontrado, sem precisar apagar nada.

**Onde vive.** `onemoresong/lyrics/timed.py` (`CACHE_VERSION = 4`).

**O que não é.** Não lê o conteúdo da voz para a chave (seria lento a cada geração). A voz já mora numa pasta cujo nome é o hash da música; tamanho e data bastam para detectar uma separação refeita.

---

### Vira legenda

#### ASS

**O que é.** *Advanced SubStation Alpha*, o formato de legenda do Aegisub, desenhado pelo libass (a biblioteca que o FFmpeg usa no filtro `ass`).

**Para que existe.** É o formato que já tem tudo o que um karaokê precisa: cor do texto antes e depois de cantado, contorno, sombra, e as tags `\k`/`\kf` de preenchimento. E vai além: animações (`\t`), movimento (`\move`), desfoque (`\blur`) e **desenho vetorial** (`\p`), que é como o logo, as bolinhas da contagem e as molduras são feitos.

**Como funciona.** O arquivo declara uma resolução virtual (`PlayResX/Y` = a do vídeo), estilos (fonte, tamanho, cores, contorno) e eventos (início, fim, camada, estilo e texto com tags entre chaves). O programa escreve com a biblioteca pysubs2. O texto que você digitou passa por `escape`: `{` e `}` viram parênteses e a barra invertida ganha um espaço invisível depois, para que um `\N` digitado não vire quebra de linha.

**Onde vive.** `onemoresong/ass/`. O resultado fica em `output/` e é editável.

**O que não é.** Não é queimado no vídeo pelo programa: quem desenha é o libass, dentro do FFmpeg. O programa só escreve instruções.

#### Preenchimento (`\kf`)

**O que é.** A pintura progressiva da palavra que está sendo cantada.

**Para que existe.** É o karaokê clássico: a cor de destaque avança da esquerda para a direita, no ritmo da voz.

**Como funciona.** Cada linha é um evento com uma tag por palavra: `{\kf37}Acendo {\kf12}a {\kf60}luz` — o número é a duração em **centésimos de segundo**, e cada palavra pinta do começo dela até o começo da próxima. Os tempos são arredondados **de forma acumulada**: a posição de cada palavra é arredondada, e a duração é a diferença entre posições arredondadas. Assim a soma bate exatamente com o fim da linha, sem acumular erro ao longo de uma linha longa. Três modos:

| Modo | Tag | Efeito |
|:---|:---|:---|
| Desliza (padrão) | `\kf` | pinta continuamente |
| Palavra inteira | `\k` | a palavra acende de uma vez |
| Palavra que sobe | eventos próprios | cada palavra é desenhada sozinha e dá um pulo ao ser cantada |

**Onde vive.** `onemoresong/ass/karaoke.py` (`karaoke_text`).

**O que não é.** A cor "da legenda" não é a cor do texto pintado. No ASS, o texto **ainda não cantado** usa a `SecondaryColour` (a cor da legenda) e o **já cantado** usa a `PrimaryColour` (a cor de destaque).

#### Linha e posição

**O que é.** O lugar e o momento em que cada linha da letra aparece. São duas posições que se alternam: a linha 1 em cima, a 2 embaixo, a 3 em cima…

**Para que existe.** Para que você leia a próxima linha enquanto canta a atual.

**Como funciona.** `layout_events` decide o intervalo de cada linha: ela aparece até **3 s** antes de ser cantada (e pelo menos **0,5 s**, se a linha de dois atrás — que ocupa o mesmo lugar — já tiver saído) e fica até **0,5 s** depois da última palavra, sem atrasar a linha de dois à frente. Os tempos são arredondados **para fora**, para nunca cortar o começo nem o fim. `slot_positions` põe o par de linhas no meio da tela, a 76 % ou a 26 % da altura, com distância de 1,5 × o tamanho da fonte e sempre a 4 % da borda.

**Onde vive.** `onemoresong/ass/layout.py`. A prévia do navegador recebe as mesmas posições pelo `/api/config`.

**O que não é.** Não quebra linha. A legenda usa `WrapStyle 2` (nunca quebra sozinha); uma linha larga demais é **reduzida** só o necessário para caber em 90 % da largura.

#### Medida igual à do libass

**O que é.** Saber, antes de desenhar, quantos pixels um texto vai ocupar no vídeo.

**Para que existe.** Três coisas dependem disso: reduzir uma linha só o necessário; desenhar a "palavra que cresce" exatamente em cima da palavra da linha; e pousar a bolinha da contagem na primeira palavra.

**Como funciona.** No ASS, o tamanho da fonte (`Fontsize`) é a **altura da linha**, não o "em" da fonte (a unidade tipográfica). O libass escala a fonte para que `usWinAscent + usWinDescent` (dois números da tabela OS/2 do arquivo `.ttf`) dê o `Fontsize`. No Noto Sans Bold isso é 1,519 em. O programa lê essas tabelas direto dos bytes da fonte, mede o texto com o Pillow a 1000 px e converte. Validado desenhando com o libass: a medida bateu com 0,3 % de diferença. O espaçamento entre letras (`\fsp`) soma a mesma quantidade depois de cada caractere.

**Onde vive.** `onemoresong/ass/measure.py` (`em_per_ass_size`, `text_width`, `fit_percent`). O `/api/config` manda o fator de cada fonte (`em`), e a prévia do navegador usa o mesmo número.

**O que não é.** Não é a medida do CSS. O mesmo "100 px" no navegador e no ASS dá letras de tamanhos diferentes — por isso o fator existe.

#### Abertura e deslocamento

**O que é.** O começo do vídeo: a marca One More Song (sempre, 2,5 s) e, se você preencheu, o título e o artista. O **deslocamento** é o silêncio acrescentado antes da música quando a introdução não comporta a abertura.

**Para que existe.** Para a abertura nunca cobrir a letra. Se a música já começa cantando, não há onde pôr o título.

**Como funciona.** `plan_title` calcula quanto tempo há até a primeira coisa da letra aparecer (a primeira linha ou a contagem antes dela), menos 0,3 s de respiro.
- Cabe a marca e 3 s de título? Ela entra por cima da introdução, e o título fica até 6 s.
- Não cabe? Acrescenta o necessário (arredondado para cima, em décimos de segundo) para a marca e 4 s de título.

O deslocamento atrasa **o áudio e a legenda juntos** (`adelay` no FFmpeg, e todos os tempos da letra somados), então a sincronia não muda. A letra só aparece depois que a abertura termina, e o tempo acrescentado não gera contagem.

**Onde vive.** `onemoresong/ass/timeline.py` (`plan_title`, `audio_offset`); o título animado em `ass/scenes.py`.

**O que não é.** Não é configurável na duração. A marca dura 2,5 s, sempre; o resto é calculado.

#### Contagem

**O que é.** O aviso de 3 s antes de cada trecho cantado: no começo da música e depois de cada pausa de 5 s ou mais.

**Para que existe.** Para você não perder a entrada.

**Como funciona.** Quatro estilos, todos **desenhados** (`\p3`), não escritos — nem toda fonte tem o caractere "•":
- **pontos** que acendem e se apagam um por segundo com um pulso;
- **3 2 1**, cada número estourando com uma onda atrás;
- uma **pílula** que se esvazia das pontas para o centro;
- a **bolinha** clássica, que quica três vezes (cada pulo aproximado por oito trechos de movimento retilíneo) e cai na primeira palavra **no instante** em que ela começa — a posição vem da medida igual à do libass.

**Onde vive.** `onemoresong/ass/countdown.py`; quando há contagem, em `ass/timeline.py`.

**O que não é.** Não conta o silêncio acrescentado pela abertura: a introdução é medida a partir de onde a música começa no vídeo.

#### Contador de pausa

**O que é.** Uma opção (desligada por padrão) que, nos trechos longos sem letra, mostra quanto falta.

**Para que existe.** Num solo de 30 s, a tela vazia faz parecer que o vídeo travou.

**Como funciona.** Em pausas de **10 s ou mais** entre duas linhas aparece "INSTRUMENTAL" com os segundos que faltam (trocando nos segundos inteiros, sem piscar: o número que sai some por cima do que entra) e uma linha que se esvazia, até a contagem normal entrar. Numa introdução longa, depois do título, o mesmo contador diz "INTRODUÇÃO". Depois da última linha aparece "FIM DA LETRA · Acabou!" até a tela final ou o fim da música — se sobrarem pelo menos 3 s.

**Onde vive.** `onemoresong/ass/pauses.py`.

**O que não é.** Não substitui a contagem: os dois convivem, e o contador some 3 s antes do canto, quando a contagem entra.

#### Tela final e complemento

**O que é.** A tela que aparece 1 s depois que a última linha some: o título e o artista (se houver), o microfone grande e "Mais uma?". O **complemento** é o silêncio acrescentado no fim quando a música acaba antes de a tela final caber.

**Para que existe.** Para fechar o vídeo, em vez de ele terminar seco na última nota.

**Como funciona.** `plan_outro` precisa da duração da música. A tela fica pelo menos 6 s; se a música terminar antes, acrescenta silêncio (arredondado para cima, em décimos). Num final instrumental longo, a tela final aparece só nos últimos 10 s. Escurece nos últimos 0,6 s.

**Onde vive.** `onemoresong/ass/timeline.py` (`plan_outro`, `audio_padding`) e `ass/scenes.py` (`add_outro`); o complemento vira `apad` no FFmpeg.

**O que não é.** Não é obrigatória — começa desligada.

#### Marca e marca d'água

**O que é.** O logo One More Song: no centro na abertura e, depois, pequeno num canto até a tela final.

**Para que existe.** Identidade do canal, sem depender de editar o vídeo depois.

**Como funciona.** O microfone vem do SVG `assets/marca/1moresong-icone.svg`, convertido em **desenho do ASS** (o `\p3`, com coordenadas em quartos de pixel). Nos 2,5 s da abertura ele aparece com um "pop", o nome "ONE MORE SONG" (na fonte Bungee) se pinta como uma linha de karaokê e, aos 1,65 s, tudo encolhe para 30 % e vai até o canto escolhido, onde fica a ~55 % de opacidade. Você escolhe a cor da marca, a cor que pinta o nome e o canto.

**Onde vive.** `onemoresong/ass/scenes.py`.

**O que não é.** Não é sobreposto pelo FFmpeg. Dá para fazer a marca d'água com o filtro `overlay`, mas as animações ficariam espalhadas entre o filtro e a legenda, e a prévia teria de imitar duas coisas.

> [!WARNING]
> **A armadilha do desenho no libass.** Um desenho com coordenadas negativas sai deslocado da posição pedida, porque o libass o alinha a partir do ponto (0, 0) do próprio desenho. Todos os desenhos do programa usam só coordenadas ≥ 0 — a bolinha, por exemplo, é um círculo de centro (r, r), não (0, 0).

---

### Vira vídeo

#### Grafo de filtros

**O que é.** Uma só instrução `-filter_complex` do FFmpeg que descreve o vídeo inteiro como uma cadeia de transformações.

**Para que existe.** Para gerar o vídeo numa passada, sem arquivos intermediários.

**Como funciona.** A entrada 0 é o fundo, e o fundo é **infinito**: uma cor (`color`), um gradiente animado (`gradients`), uma imagem repetida (`-loop 1`) ou um vídeo repetido (`-stream_loop -1`). A entrada 1 é o instrumental. A cadeia:

```text
  [0:v]  enquadra 16:9 → (zoom lento) → desfoque → escurecimento → vinheta → grão → yuv420p   [bg]
  [1:a]  adelay (abertura) → apad (tela final) → asplit ──────────────────────────────────── [aout]
                                                    └─> visualizador (ondas ou barras)       [vis]
  [bg][vis] overlay ──> ass=legenda.ass:fontsdir=assets/fonts ───────────────────────────── [v]
```

Como o fundo não acaba, a duração do vídeo é calculada (duração do instrumental + abertura + tela final) e passada com `-t`. O caminho do `.ass` passa por **dois níveis de escape** — o do valor da opção e o da descrição do filtro — porque pastas com `:`, `'`, `[`, `,` ou `;` quebrariam o comando (o teste usa uma pasta chamada `Don't Stop: Live, [2020]; teste`).

**Onde vive.** `onemoresong/render.py` (`filter_graph`, `build_command`).

**O que não é.** O visualizador de barras não é o filtro `showfreqs` (descartado: as barras ficavam quase paradas). É o `showcqt` transformado numa máscara de 64 colunas, espelhada (graves no meio) e pintada na cor escolhida.

#### Codificador e plano B

**O que é.** A lista ordenada de codificadores de vídeo: `h264_nvenc` (o codificador da placa NVIDIA) e, se ele falhar, `libx264` (CPU).

**Para que existe.** Para o mesmo programa funcionar com e sem placa NVIDIA, sem configuração.

**Como funciona.** `render_video` tenta cada um na ordem. Falhou? Guarda os últimos 2000 caracteres do erro e tenta o próximo. Todos falharam? Apaga o arquivo pela metade e mostra os erros de todos. O progresso vem da saída `-progress pipe:1` do FFmpeg (`out_time_us` dividido pela duração).

**Onde vive.** `onemoresong/render.py` (`ENCODERS`). Os testes reduzem a lista a `libx264`, para o resultado não depender da placa.

**O que não é.** Não escolhe pela qualidade: NVENC com `cq 23` e libx264 com `crf 20` dão arquivos parecidos. A ordem é por velocidade.

---

### É publicado

#### Estado de publicação

**O que é.** Um JSON ao lado do vídeo com a música, a banda, o estilo da thumbnail, a capa e os textos editados — e, depois do envio direto, o id do vídeo no YouTube.

**Para que existe.** Para a etapa Publicar voltar igual depois de recarregar a página ou reiniciar o programa.

**Como funciona.** Criado logo depois da geração, com a música e a banda que você digitou e a capa extraída do MP3 (se houver). Título, descrição e tags começam **vazios** no estado (`null`), o que quer dizer "use o padrão montado da música e da banda"; editar grava o texto, e "Voltar ao padrão" grava `null` de novo. A gravação é atômica: escreve num arquivo temporário e troca.

**Onde vive.** `onemoresong/publish/state.py`; os arquivos em `output/`.

**O que não é.** Não muda o vídeo. Corrigir o nome da música aqui muda a thumbnail e os textos, não o título desenhado no vídeo.

#### Thumbnail

**O que é.** A imagem 1280×720 do YouTube, em quatro estilos: **Palco**, **Capa**, **Letreiro neon** e **Faixa amarela**.

**Para que existe.** Para o vídeo sair pronto para o canal, com a identidade visual da marca.

**Como funciona.** Desenhada no servidor com o Pillow — a imagem que a interface mostra **é** a que vai para o YouTube. O título vai em maiúsculas, diminui até caber e, se ficaria abaixo de 60 % do tamanho, quebra em duas linhas no espaço mais perto do meio. Letras que a fonte do estilo não tem (detectadas comparando o desenho do caractere com o de um caractere que nenhuma fonte tem) são trocadas pelo Noto Sans Bold, com aviso. O JPG é salvo abaixo de 2 MB (o limite do YouTube), baixando a qualidade se preciso.

**Onde vive.** `onemoresong/publish/thumbnail.py`.

**O que não é.** Não é imitada em HTML. Uma prévia em CSS sempre diverge da imagem final em algum detalhe.

#### Envio direto e auditoria

**O que é.** Enviar o vídeo e a thumbnail ao YouTube pela YouTube Data API, sem sair do programa.

**Para que existe.** Para pular o upload manual.

**Como funciona.** **Fica desligado até o projeto do Google passar pela auditoria do YouTube**: vídeos enviados pela API por um projeto não verificado ficam travados como privados para sempre. Depois da aprovação, você marca que o projeto foi aprovado, conecta a conta (o navegador abre a autorização do Google, com 3 minutos de limite) e envia. O envio é um trabalho da fila, em pedaços de 8 MB com progresso; uma thumbnail recusada (canal sem verificação) **não desfaz** o envio do vídeo — e a mensagem nunca sugere enviar de novo, porque isso criaria outro vídeo no canal.

**Onde vive.** `onemoresong/publish/youtube.py`; a credencial e o token em `credenciais/`.

**O que não é.** Não lê nada do canal. O escopo pedido é só `youtube.upload` — por isso o programa nem sabe o nome do canal.

---
## Como usar

### Abrir

O jeito mais fácil é com dois cliques no atalho da pasta do projeto:
- **Windows:** `Abrir One More Song.bat`. Ele também acha o FFmpeg instalado pelo `winget`, mesmo antes de o Windows atualizar o PATH da sessão.
- **Linux:** `abrir-one-more-song.sh` (no gerenciador de arquivos, botão direito → "Executar como programa").

Abre uma janela de terminal com os avisos do programa e, logo depois, o navegador em <http://127.0.0.1:7860>. Para encerrar, feche essa janela. Clicar no atalho com o programa já aberto só abre o navegador de novo — o `server.py` percebe que a porta já responde e não sobe um segundo servidor.

Pelo terminal: `uv run server.py` (ou o Python do `.venv`: `.venv\Scripts\python.exe server.py` no Windows, `.venv/bin/python server.py` no Linux).

A tela inicial tem um botão só, **Karaokêtizar música**. Ele abre o fluxo em etapas, com um indicador no topo (dá para clicar numa etapa já feita para voltar) e um rodapé com **Voltar** e **Continuar**. Nenhuma etapa pode ser pulada sem estar pronta: se faltar algo, um aviso diz o quê. No canto superior direito ficam o **Armazenamento** e o tema da interface (claro, escuro ou o do sistema).

### Etapa 1 · Música e letra

1. Escolha a origem do áudio e envie o arquivo (clique ou arraste):
   - **Música completa:** o programa separa a voz sozinho;
   - **Vocal e instrumental separados:** veja [Faixas separadas](#faixas-separadas-stems). Os dois arquivos podem estar em formatos diferentes, mas precisam ter a mesma duração (até 0,5 s de diferença) e começar no mesmo ponto.
2. **Título** e **artista ou banda** (opcionais): aparecem no começo do vídeo, depois da marca, e alimentam a etapa Publicar.
3. **Sincronização da letra:**
   - **Automática:** a letra é opcional. Vazia, ela é transcrita; colada, cada palavra é encaixada na voz (mais preciso, e o texto sai exatamente como você escreveu). Pode colar do Genius: o lixo é removido.
   - **Assistida:** a letra passa a ser obrigatória, e entra a etapa **Marcar linhas**. Use quando a automática erra.
4. **Idioma da letra:** automático por padrão. Escolher o idioma ajuda quando a detecção erra. Japonês e coreano só funcionam com transcrição (letra vazia).

### Etapa 2 · Marcar linhas (só na sincronização assistida)

É para músicas em que a voz é difícil de reconhecer — baixa, abafada ou cheia de efeitos. A música e a letra carregam sozinhas ao entrar na etapa. Clique na primeira linha e use o teclado:

| Tecla | Ação |
|:---|:---|
| `Enter` | **marca o início da linha atual** (com a música pausada, começa a tocar) |
| segurar `Enter` | marca o início ao apertar e **o fim da linha ao soltar** (a borda ganha brilho depois de 400 ms segurando: soltar ali marca o fim) |
| `Espaço` | toca ou pausa |
| `Backspace` | desfaz a última marcação |
| `←` / `→` | volta ou avança 3 s |
| `Esc` | pausa |
| clique numa linha | volta para 2 s antes dela, mostra "3 2 1" e toca, para remarcar |

A cada Enter aparece "✓ Linha N" com o tempo. Apertos rápidos demais (tremida da tecla, menos de 150 ms) e um segundo Enter antes de soltar o primeiro são ignorados, e uma marcação que ficaria antes da linha marcada de cima é recusada, em vez de apagar a de cima. Há duas visões: **Foco** (a linha a marcar grande no meio, a anterior e as próximas em volta) e **Lista** (todas). A velocidade **0,75×** ajuda em trechos rápidos — os tempos gravados continuam os da música.

Abaixo fica a **tabela de marcações**: início e fim editáveis (`83.5` ou `1:23.5`, ou com **−/+** de 0,1 s), a duração, um botão para **ouvir só aquela linha** e o destaque da linha que está tocando. Ela avisa na hora se uma marcação ficou fora de ordem. Se a música ou a letra mudar depois de carregar, a etapa avisa e oferece carregar de novo.

Dá para marcar só algumas linhas, como o início de cada estrofe — quanto mais, mais preciso. **Marcar o fim** é opcional e ajuda em dois casos: **vogais arrastadas** (o modelo não reconhece bem a palavra esticada, e o fim diz até onde ela vai) e **antes de uma pausa** (sem o fim, a linha é procurada até a próxima marcação, e uma palavra difícil pode cair do outro lado da pausa).

### Etapa 3 · Visual

As configurações ficam à esquerda e a **prévia animada** à direita (ela acompanha a rolagem). Acima da prévia dá para ver a **Abertura**, a **Letra**, o **Final** e a **Pausa**; o botão no canto abre em tela cheia. A prévia é uma aproximação feita no navegador — o vídeo é desenhado pelo FFmpeg e pode variar um pouco, sobretudo no gradiente. As escolhas ficam guardadas no navegador para a próxima vez.

| Aba | O que tem |
|:---|:---|
| **Temas** | Doze visuais prontos (Clássico, Neon, Pôr do sol, Minimalista, Show, Lo-fi, Synthwave, Bar de karaokê, Cinema, Festa, Acústico, Rock) que trocam tudo num clique. Em **Meus temas** você salva o visual atual com um nome |
| **Letra** | Posição; fonte (8 livres) e tudo em maiúsculas; tamanho e espaço entre letras; cores da legenda e do destaque; contorno, sombra e brilho, cada um com a cor; e a faixa semitransparente atrás da letra |
| **Fundo** | Cor lisa; gradiente de 2 a 4 cores girando devagar, em 5 formatos; imagem (recortada para 16:9, com zoom lento opcional); vídeo em loop. Desfoque, escurecimento, grão de filme, vinheta, visualizador (ondas ou barras, em qualquer borda) e a resolução |
| **Animação** | Preenchimento (desliza, palavra inteira, palavra que sobe); palavra cantada cresce; entrada e saída suaves; próxima linha apagada; contagem (pontos, 3 2 1, pílula, bolinha, nenhuma); contador nas pausas longas |
| **Abertura e final** | Cores e canto da marca; animação do título (Cinema, Karaokê, Máquina de escrever, Show) e adorno (Sublinhado, Notas, Moldura); tela final com a sua animação e adorno |

Cada grupo de opções tem um **?** que explica em detalhe. A prévia avisa quando a letra pode ficar difícil de ler — pouco contraste com o fundo, ou falta de contorno, faixa ou escurecimento sobre imagens e vídeos.

### Etapa 4 · Vídeo

Clique em **Gerar karaokê** no rodapé do Visual. A etapa mostra o andamento por passo; dá para voltar às outras enquanto isso, e o andamento fica no topo. Recarregar a página retoma a geração em andamento. No fim, o vídeo toca num player próprio (tela cheia com `F` ou clique duplo, som com `M`, `←`/`→` voltam e avançam 5 s) e pode ser baixado junto com a legenda `.ass`. Dali dá para ajustar o visual e gerar de novo (segundos, pelo cache), karaokêtizar outra música ou publicar.

Se a sincronização automática provavelmente ficou ruim, aparece o [aviso de qualidade](#aviso-de-qualidade) com um atalho para a sincronização assistida.

### Etapa 5 · Publicar no YouTube

- **Música e banda**, preenchidas com o que você digitou na etapa 1 (dá para corrigir aqui sem mudar o vídeo).
- **Thumbnail** em quatro estilos, mostrada exatamente como vai, com a versão pequena da lista de vídeos ao lado. A capa vem do MP3 quando ele tem uma; senão, envie uma imagem.
- **Título** (`Música - Banda (Karaoke)`, até 100 caracteres, sem `<` nem `>`), **descrição** em português e inglês com o aviso de direitos autorais e as hashtags, e **tags** (até 500 caracteres no total). Tudo editável, com **Copiar** e **Voltar ao padrão**.
- **Subir à mão:** baixe o vídeo e a thumbnail, abra o YouTube e cole os textos.
- **Envio direto:** desligado até a auditoria — veja [Envio direto e auditoria](#envio-direto-e-auditoria) e [Configurar o Google](#configurar-o-google-só-para-o-envio-direto).

### Armazenamento

O ícone no canto superior direito mostra quanto ocupam o cache das músicas (25–80 MB cada), os vídeos gerados e os modelos de IA, com um botão para apagar o cache e outro para os vídeos. Os botões pedem confirmação, e a limpeza **espera a geração em andamento terminar** (entra na mesma fila). Os modelos e as suas músicas originais nunca são apagados por ali.

---

## As opções do vídeo

Tamanhos em px valem para 1080p; em 720p são proporcionais. Os padrões reproduzem o vídeo da primeira versão do programa.

| Opção | Campo | Padrão | Faixa ou valores |
|:---|:---|:---|:---|
| Cor do fundo | `background_color` | `#585858` | qualquer `#RRGGBB` |
| Cor da legenda (ainda não cantada) | `text_color` | `#FFFFFF` | |
| Cor de destaque (já cantada) | `highlight_color` | `#00B4FF` | |
| Cor do contorno | `outline_color` | `#000000` | também é a cor do brilho |
| Espessura do contorno | `outline_width` | 6 | 0 a 10 |
| Tamanho da fonte | `font_size` | 100 | 40 a 150 (~9,3 % da altura) |
| Idioma da letra | `language` | automático | `pt`, `en`, `es`, `fr`, `it`, `de`, `ja`, `ko` |
| Resolução | `resolution` | `1920x1080` | `1280x720` |
| Título / artista | `title` / `artist` | vazios | uma linha cada |
| Tipo de fundo | `background_type` | `solid` | `gradient`, `image`, `video` |
| Cores do gradiente | `gradient_colors` | 3 cores | 2 a 4 |
| Formato do gradiente | `gradient_type` | `linear` | `radial`, `circular`, `spiral`, `square` |
| Velocidade do gradiente | `gradient_speed` | 1 | 0 (parado) a 10 |
| Desfoque / escurecer | `background_blur` / `background_dim` | 0 / 0 | 0 a 40 px / 0 a 80 % |
| Zoom lento | `background_motion` | desligado | só imagem |
| Grão / vinheta | `grain` / `vignette` | desligados | |
| Visualizador | `visualizer` | `none` | `waves`, `bars` |
| Cor / posição do visualizador | `visualizer_color` / `visualizer_position` | `#FFFFFF` / `auto` | `bottom`, `top`, `left`, `right` |
| Fonte | `font` | `noto-sans` | `poppins`, `anton`, `bebas-neue`, `archivo-black`, `bungee`, `pacifico`, `permanent-marker` |
| Preenchimento | `fill_mode` | `sweep` | `word`, `jump` |
| Tudo em maiúsculas | `uppercase` | desligado | letra, título e artista |
| Espaço entre letras | `letter_spacing` | 0 | −5 a 30 |
| Sombra (e cor) | `shadow` / `shadow_color` | 0 / `#000000` | 0 a 15 |
| Brilho | `glow` | 0 | 0 a 20 |
| Palavra cantada cresce | `word_pop` | desligado | |
| Posição da letra | `position` | `center` | `bottom`, `top` |
| Faixa atrás da letra (e cor) | `line_box` / `line_box_color` | 0 / `#000000` | 0 a 90 % de opacidade |
| Entrada e saída suaves | `fade_lines` | desligado | |
| Próxima linha apagada | `dim_next` | desligado | |
| Contagem | `countdown` | `dots` | `numbers`, `bar`, `ball`, `none` |
| Contador nas pausas | `pause_counter` | desligado | |
| Cor da marca / do nome | `brand_color` / `brand_accent` | `#FFFFFF` / `#FFD400` | |
| Canto da marca d'água | `brand_corner` | `bottom-right` | `bottom-left`, `top-right`, `top-left` |
| Animação / adorno do título | `title_style` / `title_adornment` | `cinema` / `none` | `karaoke`, `maquina`, `show` / `sublinhado`, `notas`, `moldura` |
| Tela final | `outro` | desligada | |
| Animação / adorno da tela final | `outro_style` / `outro_adornment` | `cinema` / `none` | os mesmos do título |

Toda validação mora em `KaraokeOptions` (`onemoresong/config.py`): uma opção fora da faixa ou desconhecida nunca chega à geração — vira erro 400 com o nome da opção em português.

---

## Onde um modelo de IA é usado

**Em dois passos, e só neles.** Três modelos, cada um com um papel que nenhum outro faz:

```text
  1 · SEPARAÇÃO      ── BS-RoFormer ──────▶  o que é voz             (só no modo "música completa")
  2 · LETRA          ── Whisper large-v3 ─▶  o que é cantado e quando (só sem letra colada)
                     ── MMS (wav2vec 2.0) ▶  quando é cantada a letra que você colou
  3 · LEGENDA            SEM MODELO          geometria e aritmética de tempo
  4 · VÍDEO              SEM MODELO          FFmpeg
  PUBLICAR               SEM MODELO          Pillow e textos fixos
```

### O inventário, e não há outro

| Modelo | Tarefa | Quando roda | Tamanho em disco | Pasta | Licença dos pesos |
|:---|:---|:---|:---|:---|:---|
| **BS-RoFormer** (Viperx 1297, `model_bs_roformer_ep_317_sdr_12.9755.ckpt`) | separação de fontes (voz × instrumental) | primeira geração de cada música, modo "música completa" | 610 MB | `models/separator/` | comunidade do UVR, sem licença comercial explícita |
| **Whisper large-v3** (conversão `Systran/faster-whisper-large-v3`) | reconhecimento de fala: transcrição, idioma, tempo das palavras | primeira geração de cada música **sem letra** (ou com outro idioma) | 2,9 GB | `models/whisper/` | MIT |
| **MMS_FA** (Meta, via torchaudio) | alinhamento forçado (CTC) | primeira geração de cada música **com letra**, e a cada mudança na letra ou nas marcações | 1,2 GB | `models/mms_fa/` | CC-BY-NC 4.0 (não comercial) |

Os três são **baixados sozinhos na primeira vez** e **carregados uma vez** por execução do servidor (ficam em variáveis do módulo: `_get_separator`, `_get_whisper`, `align._get_model`). A segunda geração de uma música não carrega modelo nenhum: o cache responde.

### Por que três, e não um

| Pergunta | Por que um modelo não serve para a outra |
|:---|:---|
| Separar a voz | É um problema de **sinal**: o que se quer é um áudio, não texto. Modelos de fala ignoram justamente o que importa aqui (o instrumental) |
| Transcrever | Precisa de um **modelo de linguagem** completo: ele adivinha palavras, pontuação e idioma — e é por isso que também alucina |
| Alinhar a letra colada | Precisa de um modelo que **não** adivinhe palavras: só diz a probabilidade de cada letra a cada 20 ms, e o texto vem de fora. O Whisper não dá isso (ele gera texto), e o alinhamento que o stable-ts faz em cima dele foi **testado e reprovado**: colapsou linhas para duração zero e errou até 50 s na música difícil |

### Quem chama, e por onde

```text
  pipeline.run
     ├─ prepare_stems ─────▶ audio/separation.separate ─▶ audio-separator ─▶ BS-RoFormer (fp16, GPU)
     └─ get_timed_lyrics ──▶ lyrics/timed
                               ├─ sem letra: lyrics/transcribe ─▶ stable-ts ─▶ faster-whisper ─▶ CTranslate2
                               └─ com letra: lyrics/align ─────▶ torchaudio MMS_FA ─▶ ctc_viterbi (numpy, próprio)
```

Nenhum outro caminho chama modelo: a API web, a legenda, o vídeo e a etapa Publicar não importam nenhuma biblioteca de IA. Os testes nunca carregam modelo — eles trocam `pipeline.separate`, `pipeline.get_timed_lyrics` ou `lyrics.timed.transcribe_lyrics` por versões de mentira.

> [!NOTE]
> **O que é decidido sem modelo nenhum** é quase tudo o que você vê: onde e quando cada linha aparece, a abertura, a contagem, a tela final, o vídeo, a thumbnail. O modelo responde duas perguntas — *o que é voz* e *quando cada palavra é cantada* — e o resto é engenharia determinística, testada quadro a quadro.

Para entender **como** cada modelo funciona por dentro, e as questões de licença, veja o [Adendo](#adendo--os-modelos-a-fundo).

---
## O repositório

```text
OneMoreSong/
├── server.py                      abre a interface: servidor local + navegador
├── Abrir One More Song.bat        atalho de dois cliques (Windows; acha o FFmpeg do winget)
├── abrir-one-more-song.sh         atalho de dois cliques (Linux)
├── pyproject.toml, uv.lock        dependências diretas e versões exatas
├── README.md, CLAUDE.md           este documento; o guia para o Claude Code
├── docs/                          decisões, direitos autorais, desenho da etapa Publicar
├── assets/fonts/, assets/marca/   as fontes da legenda (com licenças) e o logo
├── samples/                       as músicas de teste usadas para calibrar
├── frontend/                      a interface (HTML, CSS, JavaScript em módulos, sem build)
├── onemoresong/                   o programa
└── tests/                         343 testes
```

A regra de dependência é de cima para baixo: `web/` usa `pipeline`, que usa `audio/`, `lyrics/`, `ass/` e `render`; `ass/` usa só `config`, `fonts` e `timing`. Nada embaixo importa nada em cima, e nenhum módulo fora de `audio/` e `lyrics/` importa biblioteca de IA.

### `onemoresong/` — a raiz do pacote

| Arquivo | O que faz |
|:---|:---|
| `paths.py` | **Todas as pastas.** Os módulos leem `paths.X` na hora do uso (nunca `from .paths import X`), então trocar uma pasta aqui troca para o programa inteiro — é o que os testes fazem. `ONEMORESONG_DATA_DIR` muda onde ficam os dados |
| `config.py` | `KaraokeOptions`: as 48 opções do vídeo, com validação (faixas, listas de valores, arquivos de fundo que existem) e normalização (cores em `#RRGGBB`, título numa linha). Conversões de cor para ASS e FFmpeg. `BRAND_YELLOW` |
| `timing.py` | `Word` (texto, início, fim, confiança) e `Line` (lista de palavras), o JSON delas, e `format_time` |
| `fonts.py` | As 8 fontes da legenda. O nome da família e o negrito são lidos do próprio arquivo — fontes de peso único (Anton, Bebas…) não pedem negrito, senão o libass faria um negrito artificial |
| `media.py` | `probe_duration`, pelo `ffprobe` |
| `cache.py` | A pasta de cache de cada música, o uso de disco e a limpeza |
| `pipeline.py` | `run`: as quatro etapas em ordem, com o progresso; `AudioSource`; o nome do vídeo |
| `render.py` | O comando do FFmpeg: fundo, efeitos, visualizador, legenda, áudio, codificadores |
| `log.py` | O registro de erros em `logs/onemoresong.log` (com rotação: 2 MB × 4 arquivos) |

### `onemoresong/audio/` — o som

| Arquivo | O que faz |
|:---|:---|
| `separation.py` | `separate` (BS-RoFormer via audio-separator, fp16), `use_provided_stems` (as suas faixas), `mix_stems` (a mistura para ouvir na assistida) |
| `activity.py` | O volume por quadro em dB e a máscara de voz ativa — um critério só para transcrição e alinhamento |

### `onemoresong/lyrics/` — a letra com tempo

| Arquivo | O que faz |
|:---|:---|
| `timed.py` | **A entrada**: `get_timed_lyrics`, com o cache e a escolha entre transcrever e alinhar. `TimedLyrics`, `CACHE_VERSION` |
| `clean.py` | `clean_lyrics`: o que sobra da letra colada |
| `transcribe.py` | Whisper (via stable-ts + faster-whisper), detecção de idioma, filtro de alucinação e agrupamento em linhas. Importa o `torch` antes de tudo (ver [armadilhas](#as-armadilhas-do-ambiente)) |
| `align.py` | MMS + o Viterbi CTC próprio, as janelas, a voz ativa e as correções de palavras perdidas e notas longas |
| `quality.py` | Os limites calibrados, a cobertura e o aviso |
| `marks.py` | Leitura e validação das marcações da sincronização assistida |

### `onemoresong/ass/` — a legenda

Em camadas, de baixo para cima; cada uma só usa as de baixo:

| Camada | Arquivo | O que faz |
|:---|:---|:---|
| primitivas | `draw.py` | Desenhos vetoriais em quartos de pixel (retângulo, retângulo arredondado — também no sentido inverso, para fazer furos —, círculo, nota musical), a cor em tag, `draw` |
| | `measure.py` | `escape` do texto do usuário; a medida igual à do libass; `fit_percent` |
| | `styles.py` | Nomes dos estilos e das camadas; `Look` (as medidas da letra já na resolução do vídeo) |
| tempo e espaço | `layout.py` | Quando cada linha aparece; as duas posições; `REFERENCE_HEIGHT` = 1080 |
| | `timeline.py` | Contagens, abertura (`plan_title`, `audio_offset`) e tela final (`plan_outro`, `audio_padding`); `BRAND_SECONDS` |
| eventos | `karaoke.py` | O `\kf`; palavra que sobe; palavra que cresce; próxima linha apagada; a faixa atrás da letra |
| | `countdown.py` | Os quatro estilos de contagem, e a bolinha |
| | `pauses.py` | "INSTRUMENTAL", "INTRODUÇÃO", "FIM DA LETRA" |
| | `scenes.py` | A marca, a marca d'água, o título com animação e adorno, a tela final |
| montagem | `build.py` | `build_ass`: estilos, e a ordem em que tudo é acrescentado |

### `onemoresong/publish/` — a etapa Publicar

| Arquivo | O que faz |
|:---|:---|
| `state.py` | O estado ao lado do vídeo; a capa tirada do MP3; os textos (editados ou padrão) |
| `text.py` | Título, descrição bilíngue fixa (combinada com o dono do canal), hashtags (só ASCII: "Ação & Reação" → `AcaoReacao`), tags |
| `thumbnail.py` | Os quatro estilos, com o Pillow |
| `youtube.py` | Autorização, envio em pedaços, thumbnail, mensagens de erro. As bibliotecas do Google só são importadas dentro das funções |

### `onemoresong/web/` — o servidor

| Arquivo | O que faz |
|:---|:---|
| `app.py` | `create_app`: junta as rotas e serve `frontend/`, `/fonts` e `/marca`. Sem página de documentação automática (desligada de propósito) |
| `uploads.py` | Os envios da sessão, numa pasta temporária |
| `jobs.py` | **A fila**: uma thread, um trabalho por vez (a GPU é uma só). Gerações, limpezas e envios ao YouTube dividem a fila, então a limpeza nunca apaga arquivos de uma geração em andamento. Guarda os 50 trabalhos terminados mais recentes |
| `payloads.py` | JSON ↔ `KaraokeOptions` e `AudioSource`; o resumo da geração; o `/api/config` |
| `routes/generate.py` | Configuração, envios, sincronização, gerações, arquivos gerados |
| `routes/publish.py` | Etapa Publicar e YouTube |
| `routes/storage.py` | Uso de disco e limpeza |

### `frontend/` — a interface

HTML, CSS e JavaScript puros, sem etapa de build: o navegador lê os arquivos como estão. Os módulos ES (`<script type="module">`) se importam entre si.

| Arquivo | Linhas | O que faz |
|:---|---:|:---|
| `index.html` | 210 | As sete telas (início, as cinco etapas, armazenamento), escondidas e mostradas pelo `nav.js` |
| `js/main.js` | 38 | **Entrada**: carrega o `/api/config`, restaura o visual guardado, retoma uma geração em andamento |
| `js/util.js` | 112 | Ícones, atalhos de DOM, formatação de tempo e bytes, `localStorage` protegido, `api()` e o envio com progresso |
| `js/state.js` | 34 | `S`, o estado da interface |
| `js/ui.js` | 263 | Avisos, diálogo, menus, a ajuda "?", o seletor de cor, dicas |
| `js/nav.js` | 162 | As etapas, o que impede de seguir, as transições, o tema claro/escuro |
| `js/source.js` | 92 | Etapa 1: envio do áudio, letra, idioma |
| `js/panels.js` | 267 | Etapa Visual: temas e os painéis |
| `js/preview.js` | 361 | A prévia animada (aproximação do vídeo no navegador) e o aviso de contraste |
| `js/job.js` | 220 | A geração (pedido e acompanhamento) e o player do vídeo pronto |
| `js/publish.js` | 217 | Etapa Publicar |
| `js/sync.js` | 384 | Etapa Marcar linhas: player, teclas, visões Foco e Lista, tabela |
| `js/storage.js` | 53 | Tela de armazenamento |
| `js/events.js` | 197 | Os eventos da página, delegados pelos atributos `data-*` |
| `css/app.css`, `video.css`, `flow.css`, `publish.css` | | Tokens de desenho e componentes; painéis e prévia; etapas, player e animações da prévia; etapa Publicar |
| `ui-fonts/` | | Geist e Geist Mono (OFL), para a interface não buscar fonte na internet |

> [!NOTE]
> **Um módulo não pode reatribuir uma variável de outro.** Em JavaScript, o que se importa é uma ligação só de leitura. Quando um módulo precisa mudar um estado de outro, o dono expõe uma função — `previewFromTitle()` em `preview.js` é o exemplo.

### `tests/` — 343 testes

| Arquivo | Testes | O que prova |
|:---|---:|:---|
| `test_customization.py` | 61 | Cada opção visual: fundos desenhados de verdade, visualizador, efeitos, contagens, tela final |
| `test_alignment.py` | 37 | Viterbi CTC contra força bruta, janelas, voz ativa, palavras perdidas, notas longas |
| `test_config.py` | 28 | Cores, faixas, validação |
| `test_scenes.py` | 28 | Marca, marca d'água, títulos e adornos — incluindo quadros reais desenhados pelo libass |
| `test_web.py` | 28 | A API inteira, com o pipeline trocado por um de mentira; os módulos do frontend servidos |
| `test_marks.py` | 22 | Leitura e validação das marcações |
| `test_title.py` | 22 | A abertura em 14 durações de introdução, de 0 a 30 s; vídeo real com áudio deslocado |
| `test_subtitles.py` | 21 | `\kf` acumulado, posições, escape, tamanho medido no quadro desenhado |
| `test_lyrics.py` | 20 | Limpeza da letra do Genius, agrupamento em linhas, alucinações, qualidade, cache |
| `test_thumbnail.py` | 12 | Os quatro estilos, tamanho, limite de 2 MB, fonte substituta |
| `test_cache.py`, `test_render.py`, `test_provided_stems.py`, `test_youtube.py` | 9 cada | Limpeza segura; escape do caminho e plano B do codificador; faixas enviadas; envio ao YouTube sem rede |
| `test_pipeline.py` | 8 | O fluxo completo com os modelos simulados; nomes de arquivo |
| `test_publish.py` | 7 | Estado ao lado do vídeo, capa do MP3 |
| `test_publish_text.py`, `test_separation.py`, `test_paths.py` | 5, 4, 4 | Textos; cache da separação; pastas e log |

`conftest.py` aponta todas as pastas de dados para uma pasta temporária **em todo teste** — nenhum teste toca no seu `output/`. `helpers.py` tem `needs_ffmpeg` (pula se não há FFmpeg) e `render_frame`, que desenha **um quadro real** pelo FFmpeg + libass para os testes conferirem pixels.

### `docs/`

| Arquivo | O que tem |
|:---|:---|
| `decisoes.md` | Cada decisão técnica, a alternativa descartada e por quê; resultados das medições; a história do projeto por data |
| `direitos-autorais.md` | Licenças e direitos autorais ao publicar os vídeos |
| `superpowers/specs/2026-11-11-publicar-youtube-design.md` | O desenho aprovado da etapa Publicar |

---

## Desenvolvimento

### Requisitos

| | |
|:---|:---|
| Sistema | Windows 10/11 ou Linux x86_64 (testado no Windows 11 e no Fedora 44) |
| [uv](https://docs.astral.sh/uv/) | Gerencia o Python 3.11 e as bibliotecas. Python mais novo (3.14) ainda quebra as bibliotecas de IA |
| FFmpeg com libass | Windows: `winget install Gyan.FFmpeg`. Linux: o da distribuição (`ffmpeg -filters \| grep " ass "` confirma). O gradiente animado precisa de FFmpeg recente (testado no 7.1 e no 9.0) |
| Disco | ~6 GB: 4,7 GB de modelos, mais cache (25–80 MB por música) e vídeos |
| Placa NVIDIA | Recomendada (testado numa RTX 5060 Ti de 16 GB). Sem ela tudo roda na CPU, bem mais devagar |

### Instalar e rodar

```bash
uv sync                    # cria .venv com o Python 3.11 e as versões exatas do uv.lock
uv run server.py           # a interface em http://127.0.0.1:7860
uv run pytest              # os 343 testes, ~30 s, sem carregar modelo nenhum
```

No Linux (Fedora), uma dependência (`diffq`) pode precisar ser compilada: `sudo dnf install -y python3.11-devel gcc`.

| Variável | Para quê |
|:---|:---|
| `ONEMORESONG_PORT` | Outra porta (padrão 7860) |
| `ONEMORESONG_NO_BROWSER=1` | Não abrir o navegador sozinho |
| `ONEMORESONG_DATA_DIR` | Pasta dos dados (modelos, cache, vídeos, logs, credenciais). Use fora de pastas sincronizadas com a nuvem |

### As dependências, e por que estão assim

O `pyproject.toml` lista só as dependências **diretas**; o `uv.lock` fixa todas as 131, para Windows e Linux. Quatro detalhes não são óbvios:

| Detalhe | Por quê |
|:---|:---|
| `torch`, `torchaudio` e `torchvision` vêm do índice `pytorch-cu128` | A placa RTX 5060 Ti (arquitetura Blackwell, sm_120) precisa do PyTorch com CUDA 12.8. O `torchvision` do PyPI é sem CUDA e quebra junto com um `torch` CUDA |
| `override-dependencies` impede o `onnxruntime` | O faster-whisper pede o `onnxruntime` de CPU, que, instalado junto, **esconde** o `onnxruntime-gpu` — e a separação passa a rodar na CPU sem aviso |
| `pillow < 13` | A thumbnail e a medida do texto foram calibradas na 12 |
| `ctranslate2 < 4.9` | É o motor do Whisper; a versão testada é a 4.8.5 |

### As armadilhas do ambiente

- **`import torch` antes do faster-whisper.** O `torch` carrega a `libcublas`, que o CTranslate2 precisa. Na ordem contrária: `libcublas.so.12 is not found`. O `transcribe.py` importa o `torch` primeiro.
- **Áudio se lê com `soundfile`.** O `torchaudio.load` exige o `torchcodec`, que não está instalado.
- **`models/whisper` é um cache do Hugging Face.** Nunca mova uma pasta `models--X` para fora dele isoladamente.
- **Pasta sincronizada com a nuvem.** OneDrive e similares sobem gigabytes de modelos e vídeos e podem travar um arquivo no meio de uma gravação. Use `ONEMORESONG_DATA_DIR`.
- **O alinhamento só entende o alfabeto latino.** Para japonês, coreano, russo: transcrição.

### Os portões

| Portão | Comando | O que garante |
|:---|:---|:---|
| Testes | `uv run pytest` | 343 testes. Alguns usam o FFmpeg e o libass de verdade |
| Lint | `uvx ruff check --select F,E9 onemoresong tests server.py` | Nada importado e não usado, nenhum nome indefinido |
| Interface | à mão, num navegador | **Nenhum teste automático roda o JavaScript.** Mudou a interface? Percorra as etapas e olhe o console |

---

## A API

A interface só fala com o servidor local, por JSON. Não há autenticação: o servidor só aceita conexões do próprio computador.

### Convenções

- Corpo e resposta em JSON, menos o envio de arquivos (formulário `multipart`).
- Erro é sempre `{"detail": "mensagem em português"}`, com o código HTTP: **400** (pedido inválido), **404** (não existe), **409** (estado não permite: envio direto desligado, já enviado), **500** (falha na limpeza).
- Trabalhos longos (geração, envio ao YouTube) **não** respondem no fim: devolvem um trabalho e a interface consulta `GET /api/jobs/{id}` a cada 0,7 s.
- As chaves das opções do vídeo são os nomes dos campos de `KaraokeOptions` ([a tabela de opções](#as-opções-do-vídeo)).

### As rotas

| Rota | O que faz |
|:---|:---|
| `GET /api/config` | Padrões, limites, valores possíveis, fontes, idiomas e as medidas que a prévia usa |
| `POST /api/uploads` | Envia um arquivo |
| `GET /api/uploads/{id}/file` | Devolve um arquivo enviado (o player da assistida toca daqui) |
| `POST /api/sync/load` | Prepara a sincronização assistida |
| `POST /api/jobs` | Começa uma geração |
| `GET /api/jobs/active` | A geração em andamento, se houver |
| `GET /api/jobs/{id}` | O andamento de um trabalho |
| `GET /api/output/{nome}` | Vídeo, legenda ou imagem da etapa Publicar (`?download=1` para baixar) |
| `GET /api/publish/{vídeo}` | O estado da etapa Publicar (desenha a thumbnail se faltar) |
| `POST /api/publish/{vídeo}` | Muda música, banda, estilo ou textos |
| `POST /api/publish/{vídeo}/cover` | Envia a capa |
| `POST /api/publish/{vídeo}/upload` | Envia ao YouTube (um trabalho da fila) |
| `GET /api/youtube` | Situação do envio direto |
| `POST /api/youtube/settings` | Liga ou desliga ("o projeto foi auditado") |
| `POST /api/youtube/connect` | Abre a autorização do Google |
| `GET /api/storage` | Espaço usado |
| `POST /api/storage/clear` | Apaga o cache ou os vídeos |

Além delas: `/fonts/…` (as fontes da legenda, para a prévia), `/marca/…` (o logo) e `/` (a interface).

### Exemplos

**Enviar a música**

```bash
curl -F kind=audio -F "file=@Time Stops.mp3" http://127.0.0.1:7860/api/uploads
```
```json
{"id": "9f2c…", "kind": "audio", "name": "Time Stops.mp3", "size": 9184653,
 "duration": 230.4, "width": null, "height": null, "url": "/api/uploads/9f2c…/file"}
```

`kind` é `audio`, `image` ou `video`. Extensões aceitas: áudio `mp3 wav flac m4a ogg opus aac`; imagem `jpg jpeg png webp bmp`; vídeo `mp4 mov webm mkv m4v`.

**Começar uma geração**

```bash
curl -H "Content-Type: application/json" http://127.0.0.1:7860/api/jobs -d '{
  "mode": "mix", "audio": "9f2c…",
  "lyrics": "I saw myself across the hall\n...",
  "options": {"title": "Time Stops", "artist": "Starbenders", "font": "bebas-neue",
              "countdown": "ball", "outro": true}
}'
```
```json
{"id": "a71e…", "kind": "generate", "state": "queued", "progress": 0.0, "label": "Na fila",
 "result": null, "error": null, "created": 1794500000.1, "started": null, "finished": null,
 "queue_position": 0}
```

No modo de faixas: `"mode": "stems", "vocals": "<id>", "instrumental": "<id>"`. Com fundo de imagem ou vídeo: `"background_type": "image", "background_image_id": "<id>"` nas opções.

**Acompanhar**

```bash
curl http://127.0.0.1:7860/api/jobs/a71e…
```
```json
{"id": "a71e…", "state": "done", "progress": 1.0, "label": "Pronto", "queue_position": 0,
 "result": {
   "seconds": 92, "lines": 28, "mode": "alignment", "language": null, "language_name": null,
   "language_prob": null, "anchors": 0, "ends": 0, "provided_stems": false, "warning": null,
   "video":     {"name": "Time Stops - karaoke.mp4", "size": 7712345,
                 "url": "/api/output/Time Stops - karaoke.mp4", "download_url": "/api/output/Time Stops - karaoke.mp4?download=1"},
   "subtitles": {"name": "Time Stops - karaoke.ass", "size": 33912, "url": "…", "download_url": "…"},
   "publish": "Time Stops - karaoke.mp4"}}
```

`state` vai de `queued` a `running` a `done` ou `error`. `mode` é `alignment` (letra colada) ou `transcription`; na transcrição, `language` e `language_prob` vêm preenchidos. `warning` é o [aviso de qualidade](#aviso-de-qualidade).

**Sincronização assistida**

```bash
curl -H "Content-Type: application/json" http://127.0.0.1:7860/api/sync/load \
     -d '{"mode": "mix", "audio": "9f2c…", "lyrics": "um\n[Refrão]\ndois"}'
```
```json
{"audio_url": "/api/uploads/9f2c…/file", "lines": ["um", "dois"],
 "source_key": ["C:\\…\\Time Stops.mp3", "None", "None"]}
```

Depois de marcar, a geração leva a tabela e a prova de que nada mudou:

```json
{"mode": "mix", "audio": "9f2c…", "lyrics": "um\ndois",
 "sync": {"rows": [[1, "0:01.50", "0:03", "um"], [2, "4", "", "dois"]],
          "lines": ["um", "dois"], "source_key": ["C:\\…\\Time Stops.mp3", "None", "None"]}}
```

**Etapa Publicar**

```bash
curl -H "Content-Type: application/json" "http://127.0.0.1:7860/api/publish/Time%20Stops%20-%20karaoke.mp4" \
     -d '{"song": "Time Stops", "artist": "Starbenders", "style": "neon", "title": null}'
```

Uma chave com `null` volta o texto ao padrão; uma chave ausente não muda. A resposta traz `state`, `texts` (com `title_default`, `description_default`, `tags_default`), `warnings` da thumbnail, `thumb_url`, `cover_url`, `video_url`, `styles` e `youtube`.

**Limpar o cache**

```bash
curl -H "Content-Type: application/json" http://127.0.0.1:7860/api/storage/clear -d '{"kind": "cache"}'
```
```json
{"freed": 254803968, "storage": {"cache": {"count": 0, "bytes": 0},
 "output": {"count": 6, "bytes": 1258291200}, "models": {"bytes": 5046586573}}}
```

### Os erros, todos num lugar

| Código | Mensagem (resumo) | Quando |
|:---|:---|:---|
| 400 | "não parece ser um arquivo de áudio. Use AAC, FLAC, M4A, MP3…" | Extensão errada no envio |
| 400 | "Não consegui ler … como áudio" / "como imagem" | O arquivo não abre |
| 400 | "O FFmpeg (ffprobe) não foi encontrado…" | FFmpeg fora do PATH |
| 400 | "Envie uma música (MP3) primeiro." / "Envie as duas faixas…" | Falta o áudio |
| 400 | "Arquivo enviado não encontrado. Envie de novo." | Id de envio de outra sessão |
| 400 | "Opções desconhecidas: …" / "… deve estar entre … e …" / "… inválido" | Opção errada |
| 400 | "Escolha a imagem de fundo." / "Escolha o vídeo de fundo." | Fundo de arquivo sem arquivo |
| 400 | "Cole a letra na etapa Música e letra…" | Assistida sem letra |
| 400 | "A música ou a letra mudou depois de carregar…" | `source_key` ou linhas não batem |
| 400 | "As marcações precisam estar em ordem…" / "… tem fim, mas não tem início" / "O fim da linha … passa do início da linha …" / "Tempo inválido…" | Marcações inválidas |
| 400 | "Marque o início de pelo menos uma linha…" | Assistida sem marcação |
| 400 | "Preencha o nome da música." / "… da banda." / "O estilo Capa precisa de uma capa…" / "O título tem … caracteres; o YouTube aceita até 100." | Etapa Publicar |
| 400 | "A capa precisa ser uma imagem JPG, PNG ou WebP." / "A imagem é grande demais…" | Envio da capa |
| 400 | "Escolha a privacidade…" / "Não achei a credencial do Google…" | YouTube |
| 400 | "Escolha o que apagar: cache ou vídeos." | Limpeza |
| 404 | "Arquivo não encontrado." / "Vídeo não encontrado." / "Geração não encontrada." | Nome fora de `output/`, inexistente, ou trabalho esquecido |
| 409 | "O envio direto está desligado até o Google aprovar a auditoria…" / "Conecte ao YouTube antes de enviar." / "Este vídeo já foi enviado…" | Estado do envio direto |
| — | `state: "error"` com a mensagem | Falha **dentro** de um trabalho (ex.: o FFmpeg não gerou o vídeo). Erro inesperado aparece como "Erro inesperado: …" e o detalhe vai para o log |

> [!NOTE]
> **Nome de arquivo nunca sai de `output/`.** As rotas que recebem um nome resolvem o caminho e conferem que a pasta é exatamente `output/` — `..%2Fsegredo.mp4` dá 404 — e que a extensão é das que o programa grava.

---

## O que o programa guarda

```text
<pasta dos dados>/                     a pasta do projeto, ou ONEMORESONG_DATA_DIR
├── models/                            ~4,7 GB, baixados na primeira geração
│   ├── separator/                     BS-RoFormer (.ckpt 610 MB + .yaml)
│   ├── whisper/                       cache do Hugging Face: models--Systran--faster-whisper-large-v3
│   └── mms_fa/                        model.pt (1,2 GB)
├── cache/
│   └── <sha256 da música>/            uma pasta por música (25–80 MB)
│       ├── vocals.wav, instrumental.wav
│       ├── timings_<chave>.json       uma por letra/idioma/marcações
│       └── mix.mp3                    só no modo de faixas: o que toca na assistida
├── output/
│   ├── <música> - karaoke.mp4
│   ├── <música> - karaoke.ass         editável
│   ├── <música> - karaoke.publicar.json
│   ├── <música> - karaoke.thumb.jpg
│   └── <música> - karaoke.capa.jpg    quadrada, até 1024 px
├── logs/onemoresong.log               erros com traceback (2 MB × 4)
└── credenciais/                       client_secret*.json, token.json, youtube.json
```

**O `timings_<chave>.json`:**

```json
{
 "lines": [[{"text": "I", "start": 13.12, "end": 13.14, "score": 0.387},
            {"text": "saw", "start": 13.32, "end": 13.64, "score": 0.546}]],
 "mode": "alignment",
 "language": null, "language_prob": null, "coverage": null, "warning": null
}
```

`score` é a confiança da palavra (0 a 1); `null` quando não se aplica (palavra sem nenhuma letra latina). Na transcrição, `score` é a probabilidade que o Whisper deu à palavra, e `language`, `language_prob` e `coverage` vêm preenchidos.

**O `.publicar.json`:**

```json
{"video": "Time Stops - karaoke.mp4", "song": "Time Stops", "artist": "Starbenders",
 "style": "palco", "cover": "Time Stops - karaoke.capa.jpg",
 "title": null, "description": null, "tags": null, "youtube_id": null}
```

**No navegador** (`localStorage`, por computador): o visual escolhido (`ak-style-v1`), os temas salvos (`ak-themes-v1`), o tema da interface, o modo de sincronização, a aba aberta, a letra colada e o último vídeo da etapa Publicar. Os arquivos enviados **não** ficam guardados — por isso um tema com fundo de imagem pede a imagem de novo.

| Pode apagar? | |
|:---|:---|
| `cache/` | Sim, pela tela de Armazenamento. A próxima geração de cada música volta a levar cerca de um minuto a mais |
| `output/` | Sim, pela tela de Armazenamento. Apaga vídeos, legendas e os arquivos da etapa Publicar — só os que o programa grava; outros arquivos que você puser ali ficam |
| `models/` | Pode, à mão; são baixados de novo (4,7 GB) |
| `logs/` | Pode |
| `credenciais/` | Só se quiser desconectar o YouTube |

---

## Desempenho

Medido numa RTX 5060 Ti, com músicas de 3 a 4 minutos:

| Etapa | Primeira vez | A mesma música de novo |
|:---|:---|:---|
| Separar voz e instrumental | ~1 min (fp16) | cache |
| Letra: transcrição / letra colada | 5–8 s / 2–3 s | cache |
| Legenda | < 1 s | < 1 s |
| Vídeo 1080p (fundo liso) | 15–20 s | 15–20 s |
| **Total** | **~1,5 min** | **7–8 s em 720p** |

Fundo de imagem com zoom lento, desfoque, vídeo de fundo e visualizador deixam o vídeo mais lento: cada quadro dá mais trabalho ao FFmpeg. Na primeira geração de todas, some o download dos modelos (4,7 GB).

---

## Problemas comuns

| Sintoma | Causa | O que fazer |
|:---|:---|:---|
| Letra fora de sincronia | Voz difícil para o modelo | Sincronização assistida; marcar o fim nas vogais arrastadas |
| Letra transcrita errada ou noutro idioma | O Whisper errou o idioma ou alucinou | Colar a letra, ou escolher o idioma |
| A letra colada não sincroniza (japonês, coreano, russo) | O alinhamento só entende `a–z` | Deixar a letra vazia (transcrição) |
| `libcublas.so.12 is not found` | `torch` importado depois do faster-whisper, ou `torch` sem CUDA | O código já importa na ordem certa; rode `uv sync` |
| Separação lenta e a GPU parada | O `onnxruntime` de CPU voltou | `uv sync` (o projeto o exclui) |
| "Não encontrei ffmpeg e ffprobe no PATH" | FFmpeg acabou de ser instalado | Abrir um terminal novo (no VS Code, reiniciá-lo), ou usar o atalho `.bat` |
| Erro do FFmpeg sobre `gradients` ou `type` | FFmpeg antigo | Atualizar o FFmpeg, ou outro tipo de fundo |
| Porta 7860 ocupada | Outro programa nela | `ONEMORESONG_PORT=7870` |
| "Erro inesperado" na geração | Algo fora do previsto | O detalhe está em `logs/onemoresong.log` |
| A prévia não bate com o vídeo | A prévia é uma aproximação | O vídeo é o que o FFmpeg desenha; gere um trecho para conferir |

---

## Licenças e créditos

| Componente | Licença | Observação |
|:---|:---|:---|
| Whisper large-v3 (OpenAI; conversão Systran) | MIT | |
| MMS forced alignment (Meta, via torchaudio) | **CC-BY-NC 4.0** | **só uso não comercial**. Só é usado com letra colada |
| BS-RoFormer Viperx 1297 | pesos da comunidade do UVR, **sem licença comercial explícita** | não é usado no modo de faixas |
| audio-separator, stable-ts, faster-whisper, CTranslate2, pysubs2, FastAPI, Uvicorn | MIT | |
| PyTorch, torchaudio | BSD | |
| Pillow | HPND (MIT-CMU) | |
| FFmpeg | LGPL/GPL (depende da compilação) | chamado como programa externo |
| Fontes da legenda e da thumbnail | SIL OFL 1.1 (Permanent Marker: Apache 2.0) | licenças em `assets/fonts/LICENSE-*.txt` |
| Geist e Geist Mono | SIL OFL 1.1 | `frontend/ui-fonts/LICENSE-geist.txt` |
| Marca One More Song | do próprio projeto | `assets/marca/` |

As músicas têm direitos autorais. Os vídeos gerados são para uso pessoal; publicá-los exige autorização de quem detém os direitos. O que cada licença significa de verdade — e o que é cinzento — está no [Adendo, seção G](#g--as-licenças-dos-modelos-a-fundo) e em [`docs/direitos-autorais.md`](docs/direitos-autorais.md).

---

## Onde olhar o quê

| Pergunta | Onde |
|:---|:---|
| Por que uma decisão foi tomada assim, e o que foi descartado | `docs/decisoes.md` |
| Como os modelos funcionam por dentro | o [Adendo](#adendo--os-modelos-a-fundo) deste README |
| Que opções existem e os limites | `onemoresong/config.py` |
| Por que a sincronização deu aviso | `onemoresong/lyrics/quality.py` (os limites e as medições nos comentários) |
| Como a legenda de uma opção é escrita | `onemoresong/ass/` — comece por `build.py` |
| O comando exato do FFmpeg | `onemoresong/render.py` (`build_command`) |
| Onde fica cada pasta | `onemoresong/paths.py` |
| O que a interface manda e recebe | [A API](#a-api) e `onemoresong/web/` |
| Por que um erro aconteceu | `logs/onemoresong.log` |
| Como escrever código aqui | `CLAUDE.md` |
| Antes de publicar um vídeo | `docs/direitos-autorais.md` |

---

## Estado

### O que existe

- As **duas formas de entrada** — música completa e faixas separadas — e os **três caminhos de letra**: transcrição, letra colada e sincronização assistida, com marcação do fim da linha.
- O **cache** por música e por letra, com versão.
- O **aviso de qualidade** calibrado nas músicas de teste.
- A **personalização** completa: 4 tipos de fundo, 8 fontes, 12 temas, 3 preenchimentos, 5 contagens, contador de pausa, abertura com 4 animações e 3 adornos, tela final.
- A **etapa Publicar**: thumbnail em 4 estilos, textos bilíngues, envio direto pronto (desligado até a auditoria).
- **343 testes**, que rodam no Windows e no Linux sem carregar modelo nenhum.
- **Dependências reproduzíveis** com `uv.lock`, e a pasta de dados configurável.

### O que falta, e de quem é

| O quê | Bloqueio |
|:---|:---|
| Envio direto ao YouTube ligado | A **auditoria** do projeto no Google (formulário "YouTube API Services – Audit and Quota Extension") |
| Publicar sem risco de direitos | Autorização de quem detém os direitos, ou músicas com licença que permita — ver `docs/direitos-autorais.md` |
| Uso comercial sem dúvida de licença | Trocar o alinhamento por um modelo com licença comercial, e a separação por pesos com licença explícita |
| Forma de onda real na barra da assistida | Gerar os picos da voz no servidor (adiado) |
| Testes automáticos da interface | Hoje é verificada à mão num navegador |

---

## Configurar o Google (só para o envio direto)

1. Em <https://console.cloud.google.com>, crie um projeto e ative a **YouTube Data API v3**.
2. Em **Google Auth Platform**: público **Externo**, a conta do canal em **Usuários de teste**, e o escopo `.../auth/youtube.upload` em **Acesso a dados**.
3. Em **Clientes**, crie um cliente **App para computador** e baixe o JSON. Coloque o arquivo (`client_secret_….json`) em `credenciais/`.
4. Verifique o canal em <https://www.youtube.com/verify> para poder usar thumbnails personalizadas.
5. Peça a auditoria do projeto. Sem ela, use a subida à mão.

No modo Teste do Google, a autorização vence a cada 7 dias: o botão **Conectar ao YouTube** volta a aparecer. A cota gratuita dá uns 6 envios por dia.

---
## Adendo — os modelos, a fundo

Este adendo é um estudo. Ele parte do zero — o que é um som dentro do computador — e chega ao que cada modelo faz e ao que o código faz em volta dele. Cada seção usa a anterior, então vale ler na ordem:

| Seção | O que você vai entender |
|:---|:---|
| [A · Áudio digital](#a--áudio-digital-do-ar-ao-número) | Amostragem, decibéis, a transformada de Fourier, o espectrograma e a escala Mel — a matéria-prima dos três modelos |
| [B · Redes neurais e transformers](#b--redes-neurais-e-transformers) | Parâmetros, treino, precisão numérica, atenção, posição e RoPE |
| [C · BS-RoFormer](#c--bs-roformer-a-separação-da-voz) | Como uma máscara no espectrograma separa a voz, e por que dividir em bandas |
| [D · Whisper large-v3](#d--whisper-large-v3-a-transcrição) | Reconhecimento de fala como tradução, tokens especiais, tempo das palavras e alucinação |
| [E · MMS, wav2vec 2.0, CTC e alinhamento forçado](#e--mms-wav2vec-20-ctc-e-o-alinhamento-forçado) | Como achar onde uma letra conhecida é cantada, quadro a quadro, com o Viterbi |
| [F · Voz ativa e calibração](#f--voz-ativa-e-a-calibração-dos-avisos) | A estatística por trás dos avisos |
| [G · As licenças dos modelos](#g--as-licenças-dos-modelos-a-fundo) | O que MIT, CC-BY-NC e "sem licença" significam, camada por camada |
| [H · Glossário](#h--glossário) | Os termos, em uma linha cada |
| [I · Para ir além](#i--para-ir-além) | Os artigos originais |

> [!NOTE]
> Os números deste adendo foram tirados **dos arquivos dos modelos instalados** (`models/separator/*.yaml`, `models/whisper/…/config.json` e `preprocessor_config.json`, e o próprio `MMS_FA` carregado), não de memória. Onde algo é inferência ou depende de fonte externa, o texto diz.

---

### A · Áudio digital: do ar ao número

#### A.1 Som é pressão que varia

Som é uma onda de pressão no ar. Um microfone converte essa pressão em tensão elétrica, e o computador **mede** essa tensão muitas vezes por segundo. Cada medida é uma **amostra**; a sequência de amostras é o sinal digital — o que os programas chamam de *waveform* (forma de onda).

#### A.2 Taxa de amostragem e o limite de Nyquist

A **taxa de amostragem** é quantas amostras por segundo. O teorema de Nyquist–Shannon diz: com taxa *f*, só se representa fielmente frequências até *f/2*. Acima disso, o som "dobra" para frequências falsas (*aliasing*).

| Taxa | Frequência máxima | Onde aparece aqui |
|:---|:---|:---|
| 44.100 Hz | 22.050 Hz | A música, a separação (BS-RoFormer) e o vídeo. Cobre todo o ouvido humano (~20 kHz) |
| 16.000 Hz | 8.000 Hz | Whisper e MMS. A inteligibilidade da fala está quase toda abaixo de 8 kHz, e a taxa menor deixa os modelos 2,75× mais baratos |

Por isso o programa **reamostra** a voz para 16 kHz antes da transcrição e do alinhamento (`load_audio_16k`, e o `decode_audio` do faster-whisper), mas separa e renderiza em 44,1 kHz — o instrumental precisa dos agudos; a fala não.

#### A.3 Quantização e formatos

Cada amostra é um número. No WAV PCM de 16 bits, que é o formato dos stems no cache, são 65.536 níveis possíveis — o suficiente para ~96 dB de faixa dinâmica. Estéreo são duas sequências (esquerda e direita). O MP3 é diferente: ele **joga fora** o que o ouvido percebe pouco (compressão perceptiva), e por isso nunca é o formato intermediário aqui — só o de entrada e o da mistura de escuta.

#### A.4 Volume e decibéis

A amplitude de um trecho é medida pelo **RMS** (raiz da média dos quadrados das amostras). O ouvido percebe volume de forma logarítmica, então se usa o **decibel**:

```text
  dB = 20 · log10(RMS)

  +6 dB  ≈ o dobro da amplitude          −20 dB = um décimo da amplitude
  +20 dB = dez vezes a amplitude          −25 dB ≈ 5,6 % da amplitude
```

Dois exemplos deste projeto: na música de teste difícil, a voz está **~22 dB abaixo** dos instrumentos — menos de um décimo da amplitude; e a [voz ativa](#voz-ativa) é o que fica até **25 dB abaixo** do pico da faixa vocal.

#### A.5 Fourier: todo som é uma soma de senos

A ideia que sustenta quase todo processamento de áudio: **qualquer sinal pode ser escrito como uma soma de ondas senoidais**, cada uma com uma frequência, uma amplitude e uma fase. A **transformada de Fourier** encontra essas ondas. A versão para sinais digitais, a DFT, pega *N* amostras e devolve *N/2 + 1* **bins** (faixas de frequência) úteis, igualmente espaçados de 0 até Nyquist.

Cada bin é um **número complexo**: o tamanho (magnitude) diz *quanto* daquela frequência há; o ângulo (fase) diz *onde* no ciclo a onda está.

#### A.6 STFT e espectrograma

Música muda o tempo todo, então não adianta uma transformada da música inteira. A **STFT** (transformada de Fourier de tempo curto) corta o sinal em janelas curtas, sobrepostas, e faz uma DFT de cada uma:

```text
  sinal  ──┬──────────┬──────────┬──────────┬───
           │ janela 1 │          │          │
             │ janela 2 │   (cada janela anda "hop" amostras)
               │ janela 3 │
                     ...
  resultado: uma matriz  tempo × frequência  de números complexos  =  o ESPECTROGRAMA
```

Os números do BS-RoFormer instalado (`model_bs_roformer_ep_317_sdr_12.9755.yaml`):

| Parâmetro | Valor | Em tempo / frequência |
|:---|:---|:---|
| `stft_n_fft` (tamanho da janela) | 2048 amostras | 46,4 ms a 44,1 kHz |
| `stft_hop_length` | 441 amostras | **10 ms** entre janelas |
| bins (`dim_freqs_in`) | 2048/2 + 1 = **1025** | um a cada 21,5 Hz, de 0 a 22.050 Hz |

**A troca tempo × frequência.** Janela longa enxerga frequência com precisão e borra o tempo; janela curta faz o contrário. É um limite físico (o princípio da incerteza da análise de sinais), não uma limitação do programa. 46 ms é um meio-termo clássico para música: distingue notas próximas no grave e ainda acompanha o ataque das sílabas.

**A volta: iSTFT.** Com magnitude **e** fase de cada janela, a STFT inversa reconstrói o sinal (as janelas sobrepostas são somadas com pesos que se compensam — *overlap-add*). Isso importa para a separação: o modelo altera o espectrograma, e a iSTFT devolve áudio.

#### A.7 A escala Mel e o log-Mel

O ouvido distingue bem 100 Hz de 200 Hz, mas mal 10.000 Hz de 10.100 Hz: a percepção de altura é aproximadamente logarítmica acima de ~1 kHz. A **escala Mel** reproduz isso. Um **banco de filtros Mel** soma os bins do espectrograma em faixas largas nos agudos e estreitas nos graves; tirando o logaritmo da energia, sai o **espectrograma log-Mel** — a entrada do Whisper.

| Whisper large-v3 (`preprocessor_config.json`) | Valor |
|:---|:---|
| Taxa | 16.000 Hz |
| Janela (`n_fft`) | 400 amostras = 25 ms |
| Hop | 160 amostras = **10 ms** |
| Faixas Mel (`feature_size`) | **128** (as versões anteriores usavam 80) |
| Trecho (`chunk_length`) | 30 s = 480.000 amostras = **3000 quadros** |

O log-Mel joga fora a fase e aperta os agudos — ótimo para *reconhecer* fala, inútil para *reconstruir* áudio. Por isso o separador usa o espectrograma complexo completo, e o Whisper, o log-Mel.

---

### B · Redes neurais e transformers

#### B.1 Uma rede é uma função com muitos números ajustáveis

Uma rede neural é uma composição de operações simples — multiplicar por uma matriz, somar um vetor, aplicar uma função não linear — repetidas em **camadas**. Os números dessas matrizes são os **parâmetros** (ou pesos). O modelo MMS tem **315.466.396** parâmetros (contados no modelo carregado); o Whisper large-v3, cerca de **1,55 bilhão**.

**Treinar** é ajustar os parâmetros para que a saída se aproxime do desejado: mede-se o erro com uma **função de perda**, calcula-se, por *backpropagation*, em que direção cada parâmetro deve andar para o erro diminuir, e anda-se um pouco (descida do gradiente; o otimizador Adam é a variante usada no BS-RoFormer). **Inferir** é só usar a função com os parâmetros congelados — é tudo o que este programa faz. Nenhum modelo é treinado aqui.

#### B.2 Precisão numérica e o tamanho em disco

Cada parâmetro é um número em ponto flutuante. A precisão define bytes por parâmetro:

| Formato | Bytes | Faixa e precisão | Onde aparece |
|:---|:---|:---|:---|
| fp32 | 4 | ~7 dígitos | MMS em disco: 315 M × 4 B ≈ **1,26 GB** (o `model.pt` tem 1,2 GB) |
| fp16 | 2 | ~3 dígitos, faixa menor | Whisper em disco: 1,55 G × 2 B ≈ **3,1 GB** (o `model.bin` tem 2,9 GiB); separação na GPU |
| int8 | 1 | 256 níveis, com escala por bloco | Whisper na **CPU** (`compute_type="int8"`) |

**Autocast** (precisão mista) roda as operações pesadas em fp16 e mantém em fp32 as sensíveis (somas longas, normalizações). Na separação deu ~2× de velocidade com diferença de −92 dB em relação ao fp32 — inaudível, cerca de 1/40.000 da amplitude.

**Por que GPU.** Quase todo o custo é multiplicar matrizes grandes, e uma GPU faz milhares de multiplicações em paralelo. O PyTorch fala com a placa pelo CUDA — daí o índice `cu128` nas dependências.

#### B.3 Atenção: cada elemento olha para todos os outros

O **transformer** (Vaswani et al., 2017) trata a entrada como uma sequência de vetores — palavras, quadros de áudio, bandas de frequência — e o mecanismo central é a **auto-atenção**:

```text
  para cada vetor x da sequência:
     q = Wq·x   "o que eu procuro"        (query)
     k = Wk·x   "o que eu ofereço"        (key)
     v = Wv·x   "o que eu carrego"        (value)

  atenção(i) = Σ_j  softmax_j( q_i · k_j / √d ) · v_j
```

Cada elemento compara a sua *query* com a *key* de todos os outros; o produto escalar mede afinidade; o *softmax* transforma as afinidades em pesos que somam 1; e a saída é a média ponderada dos *values*. Um quadro de voz pode "olhar" para outro quadro dois segundos antes e reconhecer que é a mesma nota.

- **Várias cabeças.** Em vez de uma atenção, várias em paralelo, cada uma numa fatia do vetor: o BS-RoFormer usa 8 cabeças de 64 dimensões (8 × 64 = 512, a largura do modelo); o Whisper large, 20 de 64 (1280).
- **O resto do bloco.** Depois da atenção vêm uma rede *feed-forward* aplicada a cada elemento, conexões residuais (soma-se a entrada à saída, o que permite empilhar dezenas de camadas) e normalização.
- **O custo.** A atenção compara todos com todos: para *n* elementos, *n²* comparações. É esse quadrado que o BS-RoFormer contorna ([C.4](#c4-transformers-alternados-tempo-e-banda)).

#### B.4 Posição: a atenção não sabe ordem — e o RoPE

A conta acima é **indiferente à ordem**: embaralhar a sequência embaralha a saída do mesmo jeito. Para o modelo saber que um quadro vem antes do outro, injeta-se posição:

- **Posição absoluta** (Whisper): soma-se a cada vetor um padrão de senos e cossenos que identifica a posição.
- **RoPE** (*Rotary Position Embedding*, Su et al., 2021 — o "Ro" de BS-**Ro**Former): em vez de somar, **gira** a *query* e a *key*. As dimensões são agrupadas em pares, e cada par é rodado por um ângulo proporcional à posição:

```text
  posição m:  (q1, q2) → girado de  m·θ        posição n:  (k1, k2) → girado de  n·θ

  q_m · k_n  depende só de (m − n)  — a DISTÂNCIA, não da posição absoluta
```

O produto escalar entre dois vetores girados depende só da diferença dos ângulos. Então a atenção passa a enxergar **distância relativa** — "três quadros antes" significa o mesmo no começo e no fim da música — sem parâmetro a mais. Cada par usa uma frequência θ diferente, do rápido ao lento, para codificar distâncias curtas e longas.

#### B.5 Codificador, decodificador e atenção cruzada

- Um **codificador** lê a entrada inteira e devolve uma representação dela (o BS-RoFormer e o MMS são só isso).
- Um **decodificador** gera uma sequência **um elemento por vez** (*autorregressivo*), olhando o que já gerou e, pela **atenção cruzada**, a saída do codificador.

O Whisper é os dois juntos: o codificador ouve o áudio e o decodificador escreve o texto — como um tradutor que traduz de "som" para "texto".

---

### C · BS-RoFormer: a separação da voz

#### C.1 O problema

Uma gravação de música é, quase exatamente, a **soma** das fontes:

```text
  mistura(t) = voz(t) + instrumental(t)
```

A separação de fontes musicais (MSS, *music source separation*) quer, dada só a soma, recuperar as parcelas. É mal posto — infinitas combinações dão a mesma soma —, e só se resolve aprendendo, com milhares de músicas, **como voz soa** e **como instrumento soa**.

#### C.2 Separar com uma máscara no espectrograma

Há duas famílias de solução: trabalhar direto na forma de onda (o Demucs, por exemplo) ou no espectrograma. O BS-RoFormer está na segunda. A ideia:

```text
  X(t, f)  =  STFT(mistura)                 um número complexo por (tempo, frequência)
  M(t, f)  =  a máscara que o modelo prevê  também complexa
  V̂(t, f)  =  M(t, f) · X(t, f)             o espectrograma estimado da voz
  voz      =  iSTFT(V̂)
```

Intuição com uma máscara real entre 0 e 1: num ponto onde só há voz, *M* ≈ 1 (deixa passar); onde só há guitarra, *M* ≈ 0 (apaga); onde as duas se sobrepõem, um valor intermediário. A máscara **complexa** vai além: também corrige a fase, que importa quando voz e instrumento ocupam a mesma frequência ao mesmo tempo.

**O instrumental.** O modelo instalado é de um alvo só (`num_stems: 1`, `target_instrument: Vocals`): ele prevê a voz. O segundo arquivo sai da conta da seção C.1 — **instrumental = mistura − voz** — que é como o audio-separator (e o UVR, de onde ele vem) produz o "outro" stem de modelos de um alvo. Consequência prática: todo erro na voz aparece, com sinal trocado, no instrumental.

#### C.3 Dividir em bandas — o "BS"

Os 1025 bins não têm a mesma importância. Nos graves, a fundamental e os primeiros harmônicos da voz ficam a dezenas de Hz um do outro e decidem quem é quem. Nos agudos, o conteúdo é mais ruído e brilho. O **band-split** (o "BS" do nome) agrupa os bins em **62 bandas de larguras diferentes** — finas no grave, largas no agudo. Os números reais do modelo instalado (`freqs_per_bands`, com 21,5 Hz por bin):

| Bandas | Bins por banda | Largura de cada | Faixa coberta |
|:---|:---|:---|:---|
| 24 | 2 | 43 Hz | 0 – 1,0 kHz |
| 12 | 4 | 86 Hz | 1,0 – 2,1 kHz |
| 8 | 12 | 258 Hz | 2,1 – 4,1 kHz |
| 8 | 24 | 517 Hz | 4,1 – 8,3 kHz |
| 8 | 48 | 1,03 kHz | 8,3 – 16,5 kHz |
| 1 | 128 | 2,76 kHz | 16,5 – 19,3 kHz |
| 1 | 129 | 2,78 kHz | 19,3 – 22,05 kHz |
| **62** | **1025 no total** | | |

Metade das bandas (36 de 62) cobre só os primeiros 2 kHz — é ali que a voz se decide.

Cada banda, em cada quadro de tempo, é um vetor com as partes real e imaginária de cada bin, dos dois canais (estéreo): uma banda de 2 bins tem 2 × 2 × 2 = 8 números; a de 129, 516. Uma normalização e uma camada linear **por banda** projetam todas para o mesmo tamanho, **512** (`dim`). O espectrograma de um trecho vira uma grade:

```text
  tempo (801 quadros)  ×  bandas (62)  ×  512 números
```

#### C.4 Transformers alternados: tempo e banda

Em vez de um transformer sobre os 801 × 62 = 49.662 elementos da grade, o modelo empilha **12 blocos** (`depth: 12`), cada um com dois transformers que olham **um eixo de cada vez**:

```text
  bloco (×12):
     transformer de TEMPO   para cada uma das 62 bandas, atenção ao longo dos 801 quadros
                            "esta banda, agora, se parece com ela mesma meio segundo antes?"
     transformer de BANDA   para cada um dos 801 quadros, atenção entre as 62 bandas
                            "neste instante, este grave combina com aqueles harmônicos?"
```

Os dois usam RoPE (posição relativa no tempo, e posição relativa entre bandas), 8 cabeças de 64 dimensões, e *flash attention* (uma implementação da atenção que economiza memória da GPU).

**Por que alternar.** A conta do custo da atenção:

```text
  atenção completa:   49.662²                         ≈ 2,47 bilhões de comparações por camada
  alternada:          62 × 801²  +  801 × 62²         ≈ 42,9 milhões
                                                        ≈ 58× menos
```

E não se perde alcance: depois de um bloco, qualquer ponto (tempo *a*, banda *b*) já "viu" qualquer outro (tempo *c*, banda *d*), passando pelo ponto (tempo *c*, banda *b*).

#### C.5 Da grade de volta à máscara

O **estimador de máscara** é, para cada banda, uma pequena rede de duas camadas (`mask_estimator_depth: 2`) que transforma os 512 números da banda de volta nos valores complexos da máscara **daquela** banda — tantos quantos bins ela tem. As máscaras das 62 bandas, lado a lado, cobrem os 1025 bins. Multiplica-se pela STFT da mistura, faz-se a iSTFT, e sai a voz.

#### C.6 O treino deste checkpoint

O modelo foi treinado pela comunidade (o usuário **viperx**, distribuído pelo Ultimate Vocal Remover), sobre a arquitetura publicada pela ByteDance. O arquivo `.yaml` registra como:

| Item | Valor | O que significa |
|:---|:---|:---|
| Alvo | `Vocals` | prevê a voz; o instrumental é a subtração |
| Trecho de treino | 352.800 amostras | 8 s de música por exemplo |
| Perda | L1 na forma de onda + **STFT de múltiplas resoluções** (janelas 4096, 2048, 1024, 512, 256) | compara a voz estimada com a verdadeira no tempo e em cinco espectrogramas diferentes: janelas longas penalizam erro de tom, curtas penalizam erro de ataque |
| Otimizador | Adam, taxa 5×10⁻⁵, lote 16 | |
| Precisão | mista (`use_amp: true`) | |
| Média móvel dos pesos | EMA 0,999 | a configuração prevê uma média exponencial dos pesos ao longo dos passos — técnica comum para pesos finais mais estáveis |
| Nome do arquivo | `ep_317_sdr_12.9755` | época 317; SDR de validação 12,98 dB (na voz) |

O conjunto de músicas usado no treino **não está documentado** no arquivo. Os conjuntos públicos usuais da área (como o MUSDB18-HQ) são licenciados só para pesquisa — isso pesa na [seção G](#g--as-licenças-dos-modelos-a-fundo).

#### C.7 A inferência

| Item | Valor |
|:---|:---|
| Pedaço | 8 s (352.800 amostras; 801 quadros de STFT) |
| Sobreposição | `num_overlap: 4` — cada ponto da música é coberto por ~4 pedaços deslocados, e as estimativas são combinadas. Esconde as costuras: perto da borda de um pedaço o modelo enxerga pouco contexto e erra mais |
| Precisão | fp16 com autocast |
| Saída | `vocals.wav` e `instrumental.wav`, 44,1 kHz estéreo |

#### C.8 SDR: como se mede uma separação

O **SDR** (*signal-to-distortion ratio*) compara a estimativa com a fonte verdadeira:

```text
  SDR = 10 · log10(  energia da fonte verdadeira  /  energia do erro  )      em dB
```

| SDR | Erro em relação à fonte | Como soa |
|:---|:---|:---|
| 6 dB | ~25 % da energia | separação audível, com bastante resto |
| 10 dB | 10 % | boa |
| 13 dB (a voz deste modelo) | ~5 % | muito boa |
| 16,5 dB (o instrumental, segundo a tabela consultada na escolha) | ~2 % | difícil de notar o resto |

Cada 3 dB a mais corta pela metade a energia do erro. O instrumental mede mais que a voz porque a mesma energia de erro pesa menos sobre um sinal mais forte.

#### C.9 Os limites, e por que eles aparecem no karaokê

| Situação | O que acontece |
|:---|:---|
| Backing vocals e coros | Podem ficar no instrumental (o modelo mira a voz principal) ou sair junto com ela |
| Reverb e delay longos | A "cauda" da voz é difícil de separar do ambiente: sobra um fantasma no instrumental |
| Instrumentos parecidos com voz | Saxofone, sintetizadores melódicos, guitarras com talk box — o modelo pode confundir |
| Voz muito processada | Autotune pesado, distorção, vocoder |
| Voz baixa e abafada | A separação funciona, mas a voz separada sai fraca, e quem sofre é o passo seguinte: a transcrição e o alinhamento |

**Por que não outro modelo** (`docs/decisoes.md`): o pacote do Demucs parou em 2023 e tem incompatibilidades com o torchaudio recente; o Spleeter é bem inferior e depende de TensorFlow antigo; um MelBand-RoFormer especializado em voz foi testado — rápido (11 s), mas a voz saiu ainda mais baixa e a transcrição piorou.

---
### D · Whisper large-v3: a transcrição

#### D.1 Reconhecimento de fala como tradução

O Whisper (OpenAI; a versão large-v3 é de novembro de 2023) trata o reconhecimento de fala como **tradução de áudio para texto**: um codificador ouve, um decodificador escreve. É o mesmo desenho dos tradutores automáticos, e é por isso que ele também traduz, detecta o idioma e marca tempo — tudo como "texto" que o decodificador aprende a escrever.

| Large-v3 | Valor |
|:---|:---|
| Parâmetros | ~1,55 bilhão |
| Camadas | 32 no codificador + 32 no decodificador |
| Largura | 1280 dimensões, 20 cabeças de atenção |
| Entrada | log-Mel de 128 faixas, 30 s por vez |
| Vocabulário | **51.866** tokens (contados no `vocabulary.json` instalado) |
| Idiomas | **100** tokens de idioma (ids 50259 a 50358 no `config.json`) |

#### D.2 Do áudio aos vetores: o codificador

```text
  30 s de voz a 16 kHz  =  480.000 amostras
        │  log-Mel (janela 25 ms, passo 10 ms, 128 faixas)
        v
  3000 quadros × 128
        │  duas convoluções; a segunda anda de 2 em 2
        v
  1500 posições × 1280  (uma a cada 20 ms)  + posição (senos)
        │  32 camadas de transformer
        v
  a representação do áudio, que o decodificador consulta pela atenção cruzada
```

O trecho é sempre de 30 s: áudio mais curto é completado com silêncio; mais longo é processado em janelas sucessivas.

#### D.3 O decodificador e os tokens especiais

O texto é escrito em **tokens** — pedaços de palavra de um vocabulário BPE (*byte-pair encoding*: as sequências de bytes mais frequentes viram unidades; "karaoke" pode ser um token, uma palavra rara vira três). Antes do texto, o decodificador escreve (ou recebe pronta) uma sequência de controle:

```text
  <|startoftranscript|> <|pt|> <|transcribe|> <|0.00|> Acendo a luz da cidade <|2.40|> <|endoftext|>
        início          idioma    tarefa      tempo         o texto            tempo     fim
```

- **Idioma:** um dos 100 tokens. Se o programa já sabe o idioma, ele o fornece; senão, o modelo o prevê ([D.5](#d5-detecção-de-idioma)).
- **Tarefa:** `<|transcribe|>` ou `<|translate|>` (para inglês). Aqui, sempre transcrição.
- **Tempo:** tokens de tempo com resolução de 20 ms marcam começo e fim de cada segmento.

Gerar texto é escolher, a cada passo, o próximo token. A decodificação usa busca em feixe (mantém as várias continuações mais prováveis em paralelo) e, quando o resultado parece degenerado — texto repetitivo demais ou probabilidade média muito baixa —, refaz com mais aleatoriedade (*temperature fallback*). São os padrões do faster-whisper; o programa não os muda.

#### D.4 Como foi treinado, e o que isso explica

O Whisper foi treinado com **supervisão fraca**: áudio da internet com as transcrições que já existiam (legendas, transcrições publicadas), sem alinhamento feito à mão. O large-v3 usou **1 milhão de horas** rotuladas assim e mais **4 milhões de horas pseudo-rotuladas** (transcritas pelo large-v2). Daí vêm as duas características que mais importam aqui:

- **Robustez.** Ele já ouviu sotaques, ruído, música de fundo e microfones ruins. Por isso funciona razoavelmente até em canto, que não é o forte de ninguém.
- **Alucinação.** Muitas legendas da internet trazem texto que **não é falado**: "Obrigado por assistir", "Legendas pela comunidade Amara.org", "Inscreva-se". O modelo aprendeu que, em trechos sem fala, essas frases são prováveis — e as escreve. A lista `_HALLUCINATIONS` do programa tem exatamente essas frases, inclusive `subtitles by the amaraorg community` e versões em russo e ucraniano (o modelo as produz na música de teste difícil, que ele confunde com ucraniano).

#### D.5 Detecção de idioma

Depois de `<|startoftranscript|>`, a probabilidade que o modelo dá a cada um dos 100 tokens de idioma **é** a detecção. O padrão é olhar só os primeiros 30 s — que, numa música, muitas vezes são introdução instrumental. O programa pede ao faster-whisper que detecte em **4 trechos com voz** (`language_detection_segments=4`, com detecção de atividade de voz) e combine. A certeza resultante (`language_prob`) alimenta o [aviso de qualidade](#aviso-de-qualidade): abaixo de 0,6, o programa desconfia da transcrição inteira.

#### D.6 O tempo de cada palavra

O Whisper escreve tokens, não marca onde cada palavra está. O tempo por palavra é reconstruído olhando **para onde o decodificador olhou**:

1. Enquanto escreve cada token, cada cabeça da atenção cruzada distribui pesos pelos 1500 quadros do áudio. Algumas cabeças se especializam em olhar exatamente o trecho sendo transcrito — o `config.json` do modelo lista **10** delas (`alignment_heads`: a cabeça 0 da camada 7, a 17 da camada 10, …).
2. Os pesos dessas cabeças formam uma matriz **tokens × quadros**.
3. Um alinhamento por **DTW** (*dynamic time warping*, programação dinâmica que acha o caminho monótono de maior peso pela matriz) atribui a cada token um intervalo de quadros.
4. Os tokens são juntados em palavras, e cada palavra herda o intervalo e uma **probabilidade** calculada a partir das probabilidades dos tokens que a formam.

#### D.7 O que o programa acrescenta em volta

| Camada | O que faz | Por quê |
|:---|:---|:---|
| **faster-whisper** | Reimplementa a inferência do Whisper no **CTranslate2** (motor em C++): funde operações, usa fp16 na GPU e int8 na CPU | Até ~4× mais rápido e com menos memória, com a mesma saída. O modelo instalado é a conversão `Systran/faster-whisper-large-v3` |
| **stable-ts** | Usa um detector de voz (Silero VAD, com `vad=True`) para achar os trechos sem fala e impede que palavras comecem ou terminem dentro deles | Os tempos do DTW tendem a "vazar" para o silêncio vizinho — no karaokê, isso é a palavra acendendo antes da hora |
| `condition_on_previous_text=False` | Não usa o texto do trecho anterior como contexto | Com contexto, um erro (ou uma alucinação) se propaga e entra em loop |
| `hallucination_silence_threshold=2.0` | Quando há suspeita de alucinação, pula silêncios de mais de 2 s | É dentro dos silêncios que o modelo inventa. Esta opção e a de cima, juntas, reduziram as alucinações nos testes e deixaram a transcrição 4× mais rápida |
| `_HALLUCINATIONS` | Descarta segmentos cujo texto inteiro é uma das frases conhecidas | A última barreira |
| `group_words_into_lines` | Monta as linhas do karaokê ([Transcrição](#transcrição)) | O `regroup` do stable-ts fica desligado: as linhas são do programa, não do modelo |

#### D.8 Por que sobre a voz separada

Testado: transcrever a música original foi pior nas duas músicas de teste. Com a voz separada, a Starbenders rendeu confiança média de 0,89 e acertou palavras que a original errou ("Mutiny" em vez de "New knee"). O instrumental, para o Whisper, é ruído — e ruído alto o suficiente vira palavra.

#### D.9 Os limites

- **Canto não é fala.** Vogais sustentadas por dois segundos, melismas, palavras cortadas pelo ritmo: quase nada disso estava no treino.
- **Voz fraca.** Na música de teste difícil (voz 22 dB abaixo, abafada), a transcrição **só alucinou** — e o programa recusou com *"Não foi possível reconhecer a letra. Cole a letra para sincronizá-la."*
- **O texto é do modelo.** Mesmo certo, ele escolhe grafia, pontuação e capitalização. Com a letra colada, o texto é o seu.

---
### E · MMS, wav2vec 2.0, CTC e o alinhamento forçado

Esta é a parte mais fina do programa, e a que mais tem código próprio. O problema: você colou a letra; onde, no áudio, cada palavra é cantada?

#### E.1 wav2vec 2.0: aprender a ouvir sem transcrição

O wav2vec 2.0 (Meta, 2020) aprende representações de fala **sem texto nenhum**, e só depois é ajustado com um pouco de texto. A arquitetura do modelo instalado (inspecionada no `MMS_FA` carregado):

```text
  voz a 16 kHz (amostras cruas, sem espectrograma)
        │  7 camadas convolucionais — passos 5·2·2·2·2·2·2 = 320 amostras
        v
  um vetor a cada 320 amostras = a cada 20 ms        (cada um enxerga 400 amostras = 25 ms)
        │  24 camadas de transformer, 1024 dimensões
        v
  um vetor de contexto a cada 20 ms
        │  camada final: uma probabilidade por símbolo
        v
  29 probabilidades a cada 20 ms                      → as "emissões"
```

Os 400 amostras que cada quadro enxerga explicam um detalhe do código: `compute_emission` pula pedaços com menos de 400 amostras (*"curto demais para o extrator do wav2vec2"*).

**O pré-treino autossupervisionado.** Trechos da representação convolucional são **mascarados** (escondidos), e o transformer tem de reconhecer, entre vários candidatos, qual era o trecho escondido — uma versão "quantizada" (arredondada para um dicionário aprendido) do original. Para acertar, ele precisa entender a estrutura da fala: que sons vêm depois de quais, como uma vogal soa em contextos diferentes. Nenhuma transcrição é usada. Depois, uma camada de saída é treinada com **CTC** ([E.3](#e3-ctc-o-alinhamento-que-ninguém-anotou)) sobre áudio transcrito.

#### E.2 MMS: mais de mil línguas, um alfabeto só

O MMS (*Massively Multilingual Speech*, Meta, 2023) levou o wav2vec 2.0 a mais de 1.100 línguas, usando, entre outras fontes, gravações lidas do Novo Testamento — um texto que existe gravado em centenas de línguas. O `MMS_FA` é a versão ajustada para **alinhamento forçado**; segundo a documentação do torchaudio, foi treinado com cerca de 31 mil horas em 1.130 línguas.

O truque para tantas línguas com um modelo só: tudo é **romanizado** (convertido para o alfabeto latino) antes do treino. A saída é um alfabeto mínimo de **29 símbolos** — exatamente, na ordem do modelo:

```text
  -  a  i  e  n  o  u  t  s  r  m  k  l  d  g  h  y  b  p  w  c  v  j  z  f  '  q  x  *
  │                    (as 26 letras, por frequência)                         │      │
  branco                                                               apóstrofo  curinga
```

O programa leva a sua letra para esse alfabeto em `normalize_word`: minúsculas; apóstrofos tipográficos (`’ ‘ ´ \``) viram `'`; `ß`→`ss`, `æ`→`ae`, `œ`→`oe`, `ø`→`o`, `ð`→`d`, `þ`→`th`, `ł`→`l`; acentos removidos pela decomposição Unicode (NFKD); e tudo fora de `a–z'` some. `Coração` → `coracao`; `don't` → `don't`; `2` → (vazio, a palavra fica com duração zero).

#### E.3 CTC: o alinhamento que ninguém anotou

O problema do treino: uma frase de 3 s tem 150 quadros e talvez 30 letras, e **ninguém marcou qual quadro é qual letra**. O **CTC** (*Connectionist Temporal Classification*, Graves et al., 2006) resolve sem precisar dessa marcação.

A cada quadro o modelo emite uma distribuição sobre os símbolos **mais um "branco"** (`-`, "nenhuma letra nova aqui"). Uma sequência de símbolos, um por quadro, é um **caminho**; e todo caminho vira texto pela regra de **colapso**:

```text
  1. junta repetições seguidas      2. remove os brancos

  caminho:   b b - o o o - l l - a a -          →  b - o - l - a -   →  "bola"
  caminho:   - - b o - - l l l a - - -          →  - b o - l a -     →  "bola"
  caminho:   a a l l - l l                      →  a l - l           →  "all"
  caminho:   a a l l l l                        →  a l               →  "al"   ← não é "all"!
```

O terceiro e o quarto mostram **por que o branco existe**: sem um branco entre as duas letras, `ll` colapsa para `l`. Letra repetida exige um branco no meio — e é por isso que `_min_frames` conta "1 quadro por letra, mais 1 por par de letras repetidas seguidas".

A probabilidade de um texto é a **soma** das probabilidades de todos os caminhos que colapsam nele; cada caminho vale o produto das probabilidades quadro a quadro. Há uma quantidade astronômica de caminhos, mas uma programação dinâmica (*forward–backward*) soma todos eficientemente — e o treino maximiza essa soma. O modelo aprende sozinho onde as letras estão, porque é isso que torna o texto certo provável.

#### E.4 Alinhamento forçado: o melhor caminho, com o texto fixo

No alinhamento o texto **já é conhecido**. Não se quer a soma de todos os caminhos — quer-se **o** caminho mais provável que soletra exatamente aquele texto. Trocar "soma" por "máximo" na programação dinâmica dá o algoritmo de **Viterbi**. Isto é `ctc_viterbi` em `lyrics/align.py`:

```text
  texto-alvo (já com o curinga entre as palavras):   *  o  l  a  *  m  u  n  d  o  *

  estados estendidos (branco entre tudo):            -  *  -  o  -  l  -  a  -  *  -  m  - ...  -
                                                     0  1  2  3  4  5  6  7  8  9 ...      2L
  de cada estado, a cada quadro, só três movimentos:
     ficar          (s → s)        a mesma letra continua, ou o branco continua
     avançar        (s-1 → s)      a próxima letra (ou o branco depois dela)
     pular o branco (s-2 → s)      de uma letra direto para a próxima — só se forem DIFERENTES
```

```text
  α[0, s]  =  log p_0(estado s)                                para s = 0 ou 1 (começa no branco ou na 1ª letra)
  α[t, s]  =  log p_t(estado s)  +  max( α[t-1, s],  α[t-1, s-1],  α[t-1, s-2] se pode pular )
  fim:     o último estado de letra ou o branco final — o maior dos dois
  volta:   de trás para frente, seguindo a escolha guardada em cada (t, s)
```

O resultado diz, para cada quadro, que letra do texto está soando (ou branco). O **início** de uma palavra é o primeiro quadro da primeira letra dela; o **fim**, o último quadro da última letra, mais um; multiplicando por 20 ms, saem os segundos. A **confiança** da palavra é a média, sobre as letras dela, da probabilidade média que o modelo deu àquela letra nos quadros que ela ocupou.

O custo é proporcional a quadros × estados: uma janela de 10 s (500 quadros) com 60 letras (121 estados) são ~60 mil passos — instantâneo em numpy.

**Por que implementação própria.** O torchaudio tem `forced_align`, que faz isso em C++. Mas a versão 2.11 devolve caminhos subótimos quando o alvo contém o curinga — gruda a palavra seguinte logo depois dele. O teste (`test_alignment.py`) compara o `ctc_viterbi` com **força bruta** (todos os caminhos possíveis, em problemas pequenos), e confere que a pontuação do caminho achado é a máxima.

#### E.5 O curinga: o que não está na letra

Uma música tem muito som que não está na letra: a introdução, o solo, um "uh-huh", um "yeah" improvisado, o backing vocal. Sem o curinga, o Viterbi seria obrigado a encaixar a letra em **todo** o áudio — e espalharia as palavras pela introdução. O curinga `*` (o MMS chama de `<star>`; a saída do modelo ganha uma dimensão a mais para ele) **casa com qualquer coisa**. Posto antes de cada palavra e no fim, ele absorve os trechos que não são a letra, e as palavras ficam onde de fato são cantadas.

#### E.6 Da música inteira às janelas

| Etapa | O que faz | Onde |
|:---|:---|:---|
| Emissões em blocos | A voz entra no modelo em blocos de **20 s** com **2 s de contexto** de cada lado; de cada bloco aproveita-se só o miolo. Evita estourar a memória da GPU numa música longa e o erro de borda (perto do corte o modelo enxerga pouco contexto) | `compute_emission` |
| Janelas | A letra é encaixada por [janela](#janela), entre marcações; sem marcações, uma janela só | `build_windows` |
| Plano B | Janela curta demais para a letra dela (menos quadros que o mínimo do CTC): as palavras dividem a janela igualmente, com confiança 0 | `_distribute` |
| Ordem | Nenhuma palavra começa antes do fim da anterior | `_make_monotonic` |
| Voz ativa | Palavras perdidas do outro lado de um silêncio voltam; notas longas são acompanhadas | `_reattach_stray_words`, `_follow_held_notes` |

#### E.7 Os limites

- **O modelo aprendeu com fala lida**, não com canto. Uma vogal esticada por dois segundos não se parece com nada que ele ouviu muito — e é o que a [voz ativa](#voz-ativa) corrige.
- **Só alfabeto latino.** O MMS foi treinado com texto romanizado, e o programa não romaniza japonês, coreano ou russo (seria preciso uma ferramenta como o `uroman`, e o resultado de cantar em japonês soletrado em latim é incerto). Para essas línguas: transcrição.
- **Sangramento do instrumental.** O que a separação deixou na voz entra nas emissões como ruído.
- **Voz quase inaudível.** Na música de teste difícil, o alinhamento sem marcações acertou o meio da música (erro de 0–2 s) e errou o início em ~15 s. Com 3 marcações, o erro caiu para menos de 0,4 s.

---

### F · Voz ativa e a calibração dos avisos

#### F.1 A máscara de voz

```text
  para cada quadro (20 ms no alinhamento, 100 ms na cobertura):
      dB = 20 · log10( RMS do quadro )
  pico  = percentil 95 dos dB                     não o máximo: um estalo isolado não vira referência
  ativo = dB > pico − 25                          até ~5,6 % da amplitude do pico
  buracos menores que 0,25 s viram voz            respiração, consoante surda
```

Funciona com um critério tão simples porque a faixa já é a voz separada: no vocal, silêncio é silêncio de verdade. Na música inteira, a mesma conta mediria a bateria.

#### F.2 Por que mediana

Os avisos usam a **mediana** da confiança, não a média: uma música clara com três palavras mal alinhadas tem média puxada para baixo, mas a mediana continua alta; uma música em que **metade** das linhas está errada derruba a mediana. É o que se quer distinguir.

#### F.3 A calibração

Os limites saíram de medições nas músicas de teste (9/11/2026):

| Cenário | Tempo | Resultado |
|:---|:---|:---|
| Música difícil, automático | 8 s | Recusa pedindo a letra (o texto inteiro era alucinação e foi filtrado) |
| Música difícil, letra colada | 2,5 s | 2 de 3 tempos de referência certos; o aviso sugere a assistida |
| Música difícil, letra + 3 marcações | 1,2 s | Erro de +0,38 / −0,02 / +0,32 s, sem aviso |
| Música clara, automático | 5,4 s | 28 linhas, uma por verso, idioma inglês (95 %), cobertura 80 %, sem aviso |

E os sinais que separam as duas: certeza do idioma 0,37–0,40 × 0,95; cobertura 12 % × 79 %; mediana do alinhamento ~0,05 × ~0,29. Os limites (0,6; 40 %; 0,15) ficam entre os dois lados, com folga.

> [!WARNING]
> **Dois exemplos não são estatística.** Os limites separam bem as músicas de teste e fazem sentido físico, mas não foram medidos numa coleção grande. Um aviso que não aparece não prova que a sincronização está certa — por isso a prévia e o player existem.

---

### G · As licenças dos modelos, a fundo

> [!CAUTION]
> Isto é um estudo para entender as perguntas certas, não aconselhamento jurídico. Para uso comercial, consulte quem entende de direito autoral.

#### G.1 O ponto de partida: sem permissão, não pode

Pela Convenção de Berna (seguida pelo Brasil, na Lei 9.610/98, e por quase todos os países), uma obra é protegida **automaticamente**, sem registro. Quem não é o autor só pode copiar, distribuir ou adaptar se tiver **permissão** — e uma **licença** é essa permissão, por escrito, com condições. Daí a consequência que mais surpreende: **um arquivo sem licença não é "livre"; é "todos os direitos reservados"**. Estar disponível para baixar não autoriza nada.

#### G.2 Quatro camadas, quatro perguntas

Um modelo não é uma coisa só. Cada camada tem a sua situação:

| Camada | Exemplo aqui | Pergunta |
|:---|:---|:---|
| **A ideia** (o artigo, a arquitetura) | "dividir o espectrograma em bandas e alternar transformers" | Ideias e métodos não são protegidos por direito autoral. Qualquer um pode implementar o BS-RoFormer a partir do artigo |
| **O código** | `audio-separator`, `faster-whisper`, `torchaudio` | Protegido; vale a licença do repositório (aqui, MIT e BSD: permissivas) |
| **Os pesos** | o `.ckpt` de 610 MB, o `model.pt` de 1,2 GB | **Zona cinzenta.** São números produzidos por um processo automático; se são "obra" protegida ainda é discutido. Na prática, quem os distribui os trata como protegidos e os licencia — e quem os usa aceita essa licença, que funciona ao menos como contrato |
| **A saída** | os tempos das palavras, o instrumental | Depende do que é: um tempo é um fato; o instrumental é uma **parte da gravação original** |

#### G.3 MIT — o Whisper

A licença MIT permite **tudo** — usar, copiar, modificar, vender — com uma condição: manter o aviso de copyright e a licença junto das cópias. E isenta o autor de garantia. Os pesos do Whisper foram publicados pela OpenAI sob MIT, assim como o faster-whisper, o CTranslate2 e o stable-ts. **Uso comercial: permitido.**

#### G.4 CC-BY-NC 4.0 — o MMS

As licenças Creative Commons são montadas por peças:

| Peça | Significa |
|:---|:---|
| **BY** (atribuição) | Dar crédito, indicar a licença e dizer se houve mudança |
| **NC** (não comercial) | Só para uso que **"não tem como objetivo principal vantagem comercial ou compensação monetária"** — a definição do próprio texto da licença |
| (ausentes aqui) SA, ND | Não há "compartilhar igual" nem "sem derivações" |

As perguntas difíceis, uma a uma:

- **Rodar o modelo é "usar" a obra licenciada?** As licenças CC regulam reprodução e compartilhamento. Rodar um modelo copia os pesos para a memória — é reprodução. O entendimento prudente é que a licença vale para o uso do modelo.
- **O vídeo é "material adaptado" do modelo?** Provavelmente não: o modelo produz **tempos** (em que segundo cada palavra começa), e o vídeo não contém nada dos pesos. Mas a pergunta relevante não é essa — é a próxima.
- **O que é "comercial"?** A licença olha o **objetivo** do uso. Um vídeo pessoal, sem monetização, sem patrocínio e sem promover negócio, tende a ser não comercial. Um canal monetizado, ou um serviço vendido, tende a ser comercial — e aí o uso do MMS no processo fica fora da permissão.
- **E se o YouTube pôr anúncios num vídeo não monetizado?** A receita fica com a plataforma (ou com o dono da música, via Content ID), não com você. A intenção de quem usa continua não comercial — é a leitura mais comum, mas é área cinzenta.

**Onde o MMS entra:** só no alinhamento da **letra colada** (e na sincronização assistida, que também usa letra colada). A transcrição automática usa só o Whisper (MIT). Para eliminar a dúvida em uso comercial, o caminho é trocar o alinhador por um modelo de licença permissiva — por exemplo, um modelo wav2vec 2.0 publicado sob Apache 2.0 (conferindo a licença **do checkpoint específico**, não só a do código), ou o alinhamento do próprio Whisper, que foi testado e é bem pior em música difícil.

#### G.5 Sem licença explícita — o BS-RoFormer

A arquitetura é pública (artigo da ByteDance; implementações abertas sob MIT). **Os pesos** foram treinados por um membro da comunidade (viperx) e são distribuídos pelo ecossistema do Ultimate Vocal Remover **sem um arquivo de licença**. Pela [G.1](#g1-o-ponto-de-partida-sem-permissão-não-pode), isso quer dizer que não há permissão expressa para uso comercial. Há uma camada a mais: com que músicas o modelo foi treinado não está documentado, e os conjuntos públicos usuais da área são licenciados **só para pesquisa**. Na prática a comunidade compartilha e usa livremente; juridicamente, para uso comercial, é o elo mais fraco da cadeia.

**Onde o BS-RoFormer entra:** só no modo "música completa". No modo de faixas, com stems oficiais ou separados por um serviço licenciado, ele não roda.

#### G.6 A pergunta que pesa mais não é sobre modelo

Mesmo com todos os modelos sob MIT, o vídeo publica **duas obras de terceiros**: a **gravação** (o instrumental é uma parte dela — removida a voz, a gravação continua sendo a mesma gravação) e a **letra**. Publicar sem autorização viola direito autoral **com ou sem monetização**; a lei brasileira não tem uma exceção ampla como o *fair use* americano, e karaokê raramente cabe nele mesmo lá. No YouTube, o Content ID costuma reconhecer o instrumental — o resultado comum é uma reivindicação (o dono põe anúncios e fica com a receita), às vezes um bloqueio; o risco sério é a remoção formal, que gera aviso, e três avisos encerram o canal. Detalhes em [`docs/direitos-autorais.md`](docs/direitos-autorais.md).

| Para publicar com segurança | |
|:---|:---|
| A música | Licença que permita obras derivadas (Creative Commons compatível, domínio público, composição própria) ou autorização de quem detém os direitos (banda, gravadora, editora) |
| Os modelos, em uso comercial | Faixas separadas fornecidas por você (sem BS-RoFormer) + transcrição ou um alinhador de licença permissiva (sem MMS) |

---

### H · Glossário

| Termo | Em uma linha |
|:---|:---|
| **Alinhamento forçado** | Achar quando cada palavra de um texto conhecido é dita no áudio |
| **Alucinação** | Texto que o modelo escreve sem que tenha sido dito — típico em silêncio |
| **Amostra / taxa de amostragem** | Uma medida do sinal; quantas medidas por segundo |
| **Âncora** | O início de uma linha marcado por você na sincronização assistida |
| **Atenção** | Mecanismo em que cada elemento de uma sequência pondera todos os outros para se atualizar |
| **Autocast / precisão mista** | Rodar as contas pesadas em fp16 e as sensíveis em fp32 |
| **Band-split** | Agrupar os bins do espectrograma em bandas de larguras diferentes |
| **Bin** | Uma faixa de frequência da transformada de Fourier |
| **BPE** | Vocabulário de pedaços de palavra montado pelos pares de bytes mais frequentes |
| **Branco (CTC)** | Símbolo "nenhuma letra nova neste quadro"; separa letras repetidas |
| **Checkpoint** | Um arquivo com os pesos de um modelo num ponto do treino |
| **Colapso (CTC)** | Juntar repetições e tirar brancos para transformar um caminho em texto |
| **CTC** | Forma de treinar e usar modelos que emitem um símbolo por quadro sem alinhamento anotado |
| **CTranslate2** | Motor de inferência em C++ para transformers, usado pelo faster-whisper |
| **Curinga (`*`)** | Símbolo que casa com qualquer trecho; absorve o que não está na letra |
| **dB** | Escala logarítmica de nível: +20 dB = dez vezes a amplitude |
| **Decodificador / codificador** | A parte que gera a saída um passo por vez / a que lê a entrada inteira |
| **DTW** | Programação dinâmica que acha o caminho monótono de maior afinidade entre duas sequências |
| **Emissão** | A distribuição de probabilidade sobre os símbolos que o modelo dá a cada quadro |
| **fp16 / fp32 / int8** | Números de 2, 4 e 1 byte por parâmetro |
| **Inferência** | Usar um modelo já treinado |
| **iSTFT** | A volta do espectrograma para a forma de onda |
| **Janela (STFT)** | O trecho curto de áudio de cada transformada de Fourier |
| **Janela (alinhamento)** | Trecho do áudio entre duas marcações, com o pedaço da letra que cabe nele |
| **log-Mel** | Espectrograma em faixas da escala Mel, em escala logarítmica — a entrada do Whisper |
| **Máscara** | Valor por ponto do espectrograma que diz quanto do som pertence à fonte desejada |
| **Mediana** | O valor do meio; não se deixa puxar por poucos extremos |
| **MSS** | Separação de fontes musicais |
| **Nyquist** | Com taxa *f*, só se representam frequências até *f/2* |
| **Parâmetro / peso** | Um número ajustável da rede |
| **Quadro** | Um passo de tempo do modelo: 10 ms (STFT), 20 ms (wav2vec 2.0, Whisper codificado) |
| **RMS** | Raiz da média dos quadrados; mede a amplitude de um trecho |
| **RoPE** | Codificação de posição que gira query e key para a atenção enxergar distância relativa |
| **SDR** | Razão sinal-distorção: a qualidade de uma separação, em dB |
| **Stem** | Uma trilha separada de uma música (voz, instrumental…) |
| **STFT / espectrograma** | Transformadas de Fourier de janelas curtas; a matriz tempo × frequência resultante |
| **Supervisão fraca** | Treinar com rótulos existentes e imperfeitos, sem anotação manual |
| **Token** | A unidade que o modelo lê ou escreve |
| **Transformer** | Rede feita de camadas de atenção e feed-forward |
| **VAD** | Detecção de atividade de voz |
| **Viterbi** | Programação dinâmica que acha o caminho mais provável |
| **wav2vec 2.0** | Modelo que aprende a ouvir com áudio sem texto e depois é ajustado com CTC |

---

### I · Para ir além

| Tema | Artigo |
|:---|:---|
| Transformer | Vaswani et al., *Attention Is All You Need*, 2017 (arXiv:1706.03762) |
| RoPE | Su et al., *RoFormer: Enhanced Transformer with Rotary Position Embedding*, 2021 (arXiv:2104.09864) |
| BS-RoFormer | Lu, Wang, Kong e Hung (ByteDance), *Music Source Separation with Band-Split RoPE Transformer*, 2023 (arXiv:2309.02612) |
| Mel-Band RoFormer | Wang, Lu e Won, *Mel-Band RoFormer for Music Source Separation*, 2023 (arXiv:2310.01809) |
| Demucs híbrido | Rouard, Massa e Défossez, *Hybrid Transformers for Music Source Separation*, 2022 (arXiv:2211.08553) |
| Métricas de separação | Vincent, Gribonval e Févotte, *Performance Measurement in Blind Audio Source Separation*, 2006 |
| Whisper | Radford et al., *Robust Speech Recognition via Large-Scale Weak Supervision*, 2022 (arXiv:2212.04356) |
| wav2vec 2.0 | Baevski et al., *wav2vec 2.0: A Framework for Self-Supervised Learning of Speech Representations*, 2020 (arXiv:2006.11477) |
| MMS | Pratap et al., *Scaling Speech Technology to 1,000+ Languages*, 2023 (arXiv:2305.13516) |
| CTC | Graves et al., *Connectionist Temporal Classification*, ICML 2006 |
| Alinhamento forçado no torchaudio | o tutorial *Forced alignment for multilingual data*, na documentação do torchaudio |
| As decisões deste projeto | [`docs/decisoes.md`](docs/decisoes.md) |
