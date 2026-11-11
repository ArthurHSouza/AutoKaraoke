# 🎤 One More Song

Transforma uma música em MP3 num **vídeo de karaokê**:
- **a voz original é removida**, e o vídeo toca só o instrumental;
- **a letra aparece sincronizada**, com o preenchimento progressivo do karaokê clássico;
- **o visual é seu**: fundo (cor, gradiente animado, imagem ou vídeo), fonte, cores, efeitos, animações, abertura e tela final animadas e temas prontos.

Tudo roda **no seu computador**, com programas e modelos de IA gratuitos. Nada é enviado para a internet.

## Como funciona

```
MP3 ─► separa voz e instrumental ─► letra com o tempo de cada palavra ─► legenda ASS ─► vídeo MP4
       (BS-RoFormer)                 (Whisper ou alinhamento da         (cores,        (FFmpeg:
                                      letra colada)                      outline)       fundo + legenda
                                                                                        + instrumental)
```

A separação e a letra ficam guardadas em cache. Gerar a mesma música de novo com outras cores leva poucos segundos.

## Requisitos

- **Linux**. Foi desenvolvido e testado no Fedora 44.
- **Python 3.11**. Versões mais novas, como a 3.14, ainda não funcionam com todas as bibliotecas de IA.
- **FFmpeg** com `libass`. O da maioria das distribuições já vem com ele: confira com `ffmpeg -filters | grep " ass "`.
- **Cerca de 6 GB livres**: 4,7 GB para os modelos, mais espaço para cache e vídeos.
- **Placa de vídeo NVIDIA** (recomendada). Foi testado numa RTX 5060 Ti de 16 GB. Sem GPU tudo roda na CPU, mas bem mais devagar.

## Instalação

```bash
cd OneMoreSong
sudo dnf install -y python3.11-devel gcc   # necessário para compilar uma dependência (diffq)
python3.11 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128
.venv/bin/pip install "audio-separator[gpu]" stable-ts faster-whisper pysubs2 gradio pytest

# Obrigatório: o faster-whisper instala o onnxruntime de CPU, que esconde o de GPU.
.venv/bin/pip uninstall -y onnxruntime onnxruntime-gpu
.venv/bin/pip install --no-deps onnxruntime-gpu
```

Para instalar exatamente as versões testadas, use `.venv/bin/pip install -r requirements.txt` e depois repita as duas linhas do `onnxruntime`.

Os modelos de IA (cerca de 4,7 GB) são **baixados automaticamente na primeira geração** e ficam em `models/`. Por isso, a primeira música demora vários minutos a mais.

## Como usar

O jeito mais fácil é com dois cliques no atalho da pasta do projeto:
- **Windows:** `Abrir One More Song.bat`. Ele também acha o FFmpeg instalado pelo `winget` mesmo antes de o Windows atualizar o PATH.
- **Linux:** `abrir-one-more-song.sh` (no gerenciador de arquivos, botão direito > "Executar como programa").

Abre uma janela de terminal com os avisos do programa e, logo depois, o navegador. Para encerrar, feche essa janela. Clicar no atalho com o programa já aberto só abre o navegador de novo.

Pelo terminal:

```bash
.venv/bin/python server.py
```

O navegador abre em <http://127.0.0.1:7860>. A página só fica acessível neste computador e não busca nada na internet (até as fontes da interface vêm do próprio programa). Para encerrar, aperte `Ctrl+C` no terminal.

A interface antiga, em Gradio, continua disponível com `.venv/bin/python app.py`, mas só tem as opções originais (cores, fonte padrão, tamanho e outline).

A tela inicial tem um botão só, **Karaokêtizar música**. Ele abre o fluxo em etapas, com um indicador no topo (dá para clicar numa etapa já feita para voltar) e um rodapé com **Voltar** e **Continuar**. Nenhuma etapa pode ser pulada sem estar pronta: se faltar algo, um aviso diz o quê. No canto superior direito ficam o **Armazenamento** e o tema da interface (claro, escuro ou o do sistema).

### Etapa 1: Música e letra

1. Escolha a origem do áudio e envie o arquivo (clique ou arraste):
   - **Música completa:** o MP3 da música, e o programa separa a voz sozinho;
   - **Vocal e instrumental separados:** veja a seção a seguir.
2. **Título** e **artista ou banda** (opcionais): aparecem no começo do vídeo, depois da marca One More Song.
3. **Sincronização da letra:**
   - **Automática:** a letra é opcional. Vazia, ela é transcrita; colada, cada palavra é encaixada na voz (mais preciso, e o texto sai exatamente como você escreveu). Pode colar do Genius: o programa remove "You might also like", `[Chorus]`, "Embed" e as letras disfarçadas que o site insere.
   - **Assistida:** a letra passa a ser obrigatória, e entra a etapa **Marcar linhas**. Use quando a automática erra.

### Etapa 2: Marcar linhas (só na sincronização assistida)

É para músicas em que a voz é difícil de reconhecer, por estar baixa, abafada ou com muitos efeitos. A música e a letra carregam sozinhas ao entrar na etapa. Clique na primeira linha da lista e use o teclado:

| Tecla | Ação |
|---|---|
| `Enter` | **marca o início da linha atual** (se a música estiver pausada, começa a tocar) |
| segurar `Enter` | marca o início ao apertar e **o fim da linha ao soltar** |
| `Espaço` | toca ou pausa a música |
| `Backspace` | desfaz a última marcação |
| `←` / `→` | volta ou avança 3 s |
| `Esc` | pausa |
| clique numa linha | volta para 2 s antes dela, para remarcar |

Apertar o **Enter** marca o início; a linha fica na tela com uma borda piscando enquanto ele está apertado e só passa para a próxima quando você solta (se a borda já ganhou brilho, soltar marca também o fim). Apertos rápidos demais (tremida da tecla) e um segundo Enter antes de soltar o primeiro são ignorados, e o Foco avisa se alguma linha ficou sem marcação. A cada linha aparece "✓ Linha N" com o tempo. Há duas visões: **Foco**, com a linha a marcar grande no meio e a anterior e as próximas em volta, e **Lista**, com todas. A velocidade **0,75×** ajuda em trechos rápidos. Clicar numa linha volta um pouco antes dela, mostra "3 2 1" e toca, para remarcar.

Abaixo fica a **tabela de marcações**: cada linha com início e fim editáveis (digitando `83.5` ou `1:23.5`, ou com **−/+** de 0,1 s), a duração, um botão para **ouvir só aquela linha** e o destaque da linha que está tocando. Ela avisa na hora se uma marcação ficou fora de ordem. Se a música ou a letra mudar depois de carregar, a etapa avisa e oferece carregar de novo.

Dá para marcar só algumas linhas, como o início de cada estrofe. O programa encaixa as palavras entre as marcações. Quanto mais linhas marcadas, mais preciso fica.

**Marcar o fim da linha** (segurando o `Enter` enquanto ela é cantada) é opcional e ajuda em dois casos:
- **vogais arrastadas**, como um "oh yeeeah": o programa não reconhece bem a palavra esticada, e o fim marcado diz até onde ela vai;
- **antes de uma pausa ou de um trecho instrumental**: sem o fim, a linha é procurada até a próxima marcação, e uma palavra difícil pode acabar do outro lado da pausa.

Mesmo sem marcar o fim, o programa usa o volume da voz separada para trazer de volta palavras que caíram no silêncio e para estender a última palavra da linha enquanto a voz continua soando.

### Etapa 3: Visual do vídeo

Esta etapa é mais larga que as outras: as configurações ficam à esquerda e a **prévia**, já animada, à direita (ela acompanha a rolagem). Acima da prévia dá para ver a **Abertura**, a **Letra** ou o **Final**, e o botão no canto da prévia abre em **tela cheia**. A prévia é aproximada; o vídeo é desenhado pelo FFmpeg e pode variar um pouco. As escolhas ficam guardadas no navegador para a próxima vez.

- **Temas:** doze visuais prontos (Clássico, Neon, Pôr do sol, Minimalista, Show, Lo-fi, Synthwave, Bar de karaokê, Cinema, Festa, Acústico e Rock) que trocam tudo num clique, inclusive a animação da abertura. Em **Meus temas** você salva o visual atual com um nome, para reusar.
- **Letra**, nesta ordem: **posição** (no alto, no meio ou embaixo); **fonte** (oito livres: Noto Sans, Poppins, Anton, Bebas Neue, Archivo Black, Bungee, Pacifico e Permanent Marker) e **tudo em maiúsculas**; **tamanho** e **espaço entre letras**; **cores** da legenda e do destaque; **contorno**, **sombra** e **brilho** neon, cada um com a cor ao lado; e a **faixa** semitransparente atrás da letra, que ajuda a ler sobre imagens e vídeos.
- **Fundo:**
  - **Cor** lisa (o padrão);
  - **Gradiente** de 2 a 4 cores que gira devagar, em cinco formatos (linear, radial, circular, espiral, quadrado), com velocidade ajustável (ou parado);
  - **Imagem** enviada por você, recortada para 16:9, com **zoom lento** opcional;
  - **Vídeo** que se repete até o fim da música.

  Imagem e vídeo podem ser **desfocados** e **escurecidos**. Para qualquer fundo há **grão de filme**, **vinheta** e um **visualizador** que reage ao instrumental (**ondas** ou **barras**, com a cor ao lado). Ele pode ficar **embaixo**, **no alto**, na **esquerda** ou na **direita** (nas laterais, em pé); no **automático**, fica embaixo, ou no alto quando a letra está embaixo. A **resolução** (1080p ou 720p) também fica aqui.
- **Animação:**
  - **preenchimento:** desliza (o clássico), palavra inteira de uma vez ou **palavra que sobe** (cada palavra dá um pequeno pulo ao ser cantada, amassa um pouco ao cair e muda de cor);
  - **a palavra cantada cresce** um pouco e volta;
  - **entrada e saída suaves** das linhas;
  - **próxima linha apagada** até começar a ser cantada;
  - **contagem** antes de cada trecho: **pontos** que se apagam um por segundo com um pulso, **3 2 1** com cada número estourando e uma onda atrás, uma **pílula** com brilho que se esvazia das pontas para o centro, a **bolinha** clássica de karaokê que quica três vezes e cai na primeira palavra quando ela começa, ou nenhuma;
  - **contador nas pausas longas** (opcional): quando a próxima linha demora 10 s ou mais, aparece "INSTRUMENTAL" com os segundos que faltam, até a contagem normal entrar. Numa introdução longa, depois do título, o mesmo contador aparece com "INTRODUÇÃO"; e depois da última linha aparece "FIM DA LETRA · Acabou!" até a tela final ou o fim da música.
- **Abertura e final:** as cores e o canto da marca, a animação do título e o adorno em volta dele, e a **tela final** (veja abaixo).

Cada grupo de opções tem um botão **?** que abre um balão explicando em detalhe para que serve e como funciona. A prévia avisa quando a letra pode ficar difícil de ler, por pouco contraste com o fundo ou por falta de contorno, faixa ou escurecimento sobre imagens e vídeos.

### Etapa 4: Vídeo

Clique em **Gerar karaokê** no rodapé do visual. A etapa mostra o andamento; dá para voltar às outras enquanto isso, e o andamento fica no topo. No fim, o vídeo toca num player próprio (tela cheia com `F` ou clique duplo, som com `M`, `←`/`→` voltam e avançam 5 s) e pode ser baixado junto com a legenda `.ass`, que pode ser editada em programas como o Aegisub. Dali dá para **ajustar o visual e gerar de novo**, **karaokêtizar outra música** ou **publicar no YouTube**.

Se a sincronização automática provavelmente ficou ruim, aparece um aviso com um atalho para refazer na sincronização assistida.

#### Abertura, marca d'água e tela final

Todo vídeo começa com a **marca One More Song**: o microfone aparece no centro, o nome se pinta como uma linha de karaokê e, aos 2,5 s, tudo encolhe para um canto, onde fica como **marca d'água** semitransparente até o fim (ou até a tela final). A marca sempre aparece; dá para escolher a **cor da marca** (padrão branco), a **cor que pinta o nome** (padrão amarelo, também usada no "Mais uma?") e o **canto** da marca d'água (padrão embaixo, à direita).

Depois da marca vêm o **título** e o **artista**, se preenchidos, com uma de quatro animações:
- **Cinema:** as letras chegam espaçadas e desfocadas e se juntam devagar, como abertura de filme; o artista aparece depois;
- **Karaokê:** o título se pinta como uma linha cantada;
- **Máquina de escrever:** as letras aparecem uma a uma, com cursor piscando;
- **Show:** o título acende dentro de uma moldura de lâmpadas que piscam.

E um **adorno** opcional: um **sublinhado** que se desenha do centro para fora, **notas** musicais flutuando ou uma **moldura** que se desenha em volta.

Tempo da abertura:
- **introdução longa** (até a primeira linha da letra ou a contagem "• • •" aparecer): a marca e o título aparecem por cima dela (o título por até 6 s), e o vídeo não fica mais longo;
- **introdução curta** (o canto começa logo): o programa acrescenta alguns segundos de silêncio no começo, o suficiente para a marca e 4 s de título, e desloca o áudio e a letra juntos, então a sincronia não muda;
- a letra só aparece depois que a abertura termina.

Com a **tela final** ligada, 1 s depois que a última linha some aparecem o título e o artista (se houver, com a animação e o adorno escolhidos para o final), o microfone grande e um convite: **"Mais uma?"**. Ela fica pelo menos 6 s e escurece no fim. Se a música acabar antes disso, o vídeo ganha alguns segundos de silêncio no fim. Num final instrumental longo, a tela final aparece só nos últimos 10 s.

#### Modo "vocal e instrumental separados"

Use este modo quando você tiver faixas melhores que as da separação automática, por exemplo:
- *stems* oficiais;
- uma versão instrumental oficial;
- faixas separadas no Moises, no UVR ou em outro programa.

O One More Song cuida só da sincronização e do vídeo:
- o **instrumental** vai no vídeo, como está;
- o **vocal** serve só para sincronizar a letra e não aparece no vídeo.

Detalhes:
- Os formatos aceitos são WAV, FLAC e MP3. Os dois arquivos podem estar em formatos diferentes.
- **As duas faixas precisam ter a mesma duração e começar no mesmo ponto.** Se a diferença passar de 0,5 s, o programa recusa, porque faixas desalinhadas deixariam a letra fora de sincronia.
- É mais rápido: não há separação, que é a etapa mais pesada.
- Neste modo o modelo de separação BS-RoFormer não é usado (veja as licenças).
- Na sincronização assistida, o player toca a mistura das duas faixas.
- O vídeo recebe o nome do arquivo instrumental.

### Etapa 5: Publicar no YouTube

Depois de gerar, o botão **Publicar no YouTube** leva a uma última etapa com tudo pronto para o canal **One More Song - Karaoke**:

- **Música e banda**, preenchidas com o que você digitou na etapa 1 (dá para corrigir aqui sem mudar o vídeo). Elas montam todo o resto.
- **Thumbnail** 1280×720 em quatro estilos: **Palco** (holofote e título pintado pela metade, como a letra sendo cantada), **Capa** (a capa do álbum inclinada sobre ela mesma borrada), **Letreiro neon** e **Faixa amarela** (faixa fixa com o logo, cara de coleção). A imagem mostrada é exatamente a que vai para o YouTube, com a versão pequena da lista de vídeos ao lado. A capa vem do MP3 quando ele tem uma; senão, envie uma imagem (JPG, PNG ou WebP), que é cortada em quadrado.
- **Título** (`Música - Banda (Karaoke)`, até 100 caracteres), **descrição** em português e inglês com o aviso de direitos autorais e as hashtags, e **tags**. Tudo editável, com **Copiar** e **Voltar ao padrão**.
- **Subir à mão:** baixe o vídeo e a thumbnail, clique em **Abrir o YouTube** e cole os textos.
- **Envio direto** pela API do YouTube: **fica desligado até o Google aprovar a auditoria do projeto**. Vídeos enviados pela API por um projeto não verificado ficam travados como privados para sempre (nem no Studio dá para tornar públicos). Depois da aprovação, marque "O projeto já foi aprovado na auditoria", clique em **Conectar ao YouTube** (o navegador abre a tela do Google), escolha a privacidade e envie, com barra de progresso.

Os dados dessa etapa ficam ao lado do vídeo em `output/` (`.publicar.json`, `.thumb.jpg`, `.capa.jpg`), então ela volta igual depois de recarregar a página.

#### Configurar o Google (só para o envio direto)

1. Em <https://console.cloud.google.com>, crie um projeto e ative a **YouTube Data API v3** (APIs e serviços → Biblioteca).
2. Em **Google Auth Platform**: público **Externo**, a conta do canal em **Usuários de teste**, e o escopo `.../auth/youtube.upload` em **Acesso a dados**.
3. Em **Clientes**, crie um cliente **App para computador** e baixe o JSON. Coloque o arquivo (`client_secret_….json`) na pasta `credenciais/` do projeto (a raiz também serve). Ele e o token ficam fora do Git.
4. Verifique o canal em <https://www.youtube.com/verify> para poder usar thumbnails personalizadas.
5. Peça a auditoria do projeto no formulário "YouTube API Services – Audit and Quota Extension". Sem ela, use a subida à mão.

No modo Teste do Google, a autorização vence a cada 7 dias: o botão **Conectar ao YouTube** volta a aparecer e basta autorizar de novo. A cota grátis dá para uns 6 envios por dia.

### Armazenamento

O ícone no canto superior direito mostra quanto espaço ocupam o cache das músicas (25–80 MB cada), os vídeos gerados e os modelos de IA, com um botão para apagar o cache e outro para os vídeos. Os botões pedem confirmação, e a limpeza espera uma geração em andamento terminar. Os modelos e as suas músicas originais nunca são apagados por ali. Os arquivos enviados pela interface ficam numa pasta temporária, apagada quando o servidor fecha.

## Opções

Tamanhos em px valem para 1080p; em 720p são proporcionais.

| Opção | Padrão | Observação |
|---|---|---|
| Cor do fundo | `#585858` | cinza (fundo do tipo "Cor") |
| Cor da legenda | `#FFFFFF` | texto ainda não cantado |
| Cor de destaque | `#00B4FF` | texto já cantado (preenchimento progressivo) |
| Cor do outline | `#000000` | contorno; também é a cor do brilho |
| Tamanho da fonte | 100 | de 40 a 150 px. Linhas largas demais para a tela são reduzidas só o necessário para caber, então com fonte grande elas ficam um pouco menores que as outras |
| Espessura do outline | 6 | de 0 a 10 px |
| Idioma da letra | Automático | escolher o idioma ajuda quando a detecção erra |
| Resolução | 1920x1080 | ou 1280x720 |
| Título / Artista | vazios | opcionais; aparecem depois da marca One More Song (ver acima) |
| Tipo de fundo | Cor | Cor, Gradiente, Imagem ou Vídeo |
| Gradiente | 3 cores, linear, velocidade 1 | 2 a 4 cores; velocidade de 0 (parado) a 10 |
| Desfoque / Escurecer | 0 / 0% | de 0 a 40 px / de 0 a 80%; só para imagem e vídeo |
| Zoom lento | desligado | só imagem |
| Grão de filme / Vinheta | desligados | |
| Visualizador | Nenhum | Ondas ou Barras, com cor própria (padrão branco) |
| Posição do visualizador | Automático | Embaixo, No alto, Esquerda ou Direita |
| Fonte | Noto Sans | 8 opções |
| Tudo em maiúsculas | desligado | letra, título e artista |
| Espaço entre letras | 0 | de -5 a 30 px |
| Sombra | 0 | de 0 a 15 px, com cor própria (padrão preto) |
| Brilho | 0 | de 0 a 20 px, na cor do contorno |
| Posição | No meio | No alto ou Embaixo |
| Faixa atrás da letra | 0% (sem faixa) | até 90% de opacidade, com cor própria (padrão preto) |
| Preenchimento | Desliza | Palavra inteira ou Palavra que sobe |
| Palavra cantada cresce / Entrada suave / Próxima linha apagada | desligados | |
| Contagem | Pontos | 3 2 1, Pílula, Bolinha ou Nenhuma |
| Contador nas pausas longas | desligado | pausas de 10 s ou mais entre duas linhas, introdução longa e aviso de fim da letra |
| Cor da marca / cor que pinta o nome | `#FFFFFF` / `#FFD400` | marca One More Song (abertura, marca d'água e tela final) |
| Canto da marca d'água | Embaixo, à direita | qualquer um dos quatro cantos |
| Animação do título | Cinema | Karaokê, Máquina de escrever ou Show |
| Adorno do título | Nenhum | Sublinhado, Notas ou Moldura |
| Tela final | desligada | título e artista (se houver), a marca e "Mais uma?" |
| Animação / adorno da tela final | Cinema / Nenhum | as mesmas opções do título |

## Tempo de processamento

Medido numa RTX 5060 Ti com músicas de 3 a 4 minutos:

| Etapa | Primeira vez | Mesma música de novo |
|---|---|---|
| Separar voz e instrumental | cerca de 1 min | cache |
| Letra (transcrição / letra colada) | 5–8 s / 2–3 s | cache |
| Vídeo 1080p | 15–20 s | 15–20 s |
| **Total** | **cerca de 1,5 min** | **7–8 s em 720p** |

Esses tempos são do fundo liso. Imagem com zoom lento, desfoque, vídeo de fundo e visualizador deixam a etapa do vídeo mais lenta, porque cada quadro dá mais trabalho ao FFmpeg.

## Onde ficam os arquivos

| Pasta | Conteúdo |
|---|---|
| `output/` | vídeos (`<música> - karaoke.mp4`) e legendas (`.ass`) gerados, e os dados da etapa Publicar de cada vídeo (`.publicar.json`, `.thumb.jpg`, `.capa.jpg`) |
| `credenciais/` | credencial do Google e token do YouTube (fora do Git; só para o envio direto) |
| `cache/` | voz e instrumental separados e tempos da letra, uma pasta por música |
| `models/` | modelos de IA baixados (separação, Whisper e alinhamento) |
| `assets/fonts/` | as 8 fontes da legenda, com as licenças |
| `assets/marca/` | o logo One More Song (SVG e PNG) e o ícone da aba |
| `frontend/` | a interface web (HTML, CSS e JavaScript, sem etapa de build) e as fontes dela |

## Problemas comuns

- **A letra está fora de sincronia:** use a aba **Sincronização assistida**.
- **A letra transcrita está errada ou em outro idioma:** cole a letra correta ou escolha o idioma em "Idioma da letra".
- **A letra colada não sincroniza** em japonês, coreano, russo e outros alfabetos não latinos: o alinhamento só entende o alfabeto latino. Nesses idiomas, deixe a letra vazia para usar a transcrição automática.
- **Erro `libcublas.so.12 is not found`:** o PyTorch precisa ser importado antes do faster-whisper. O código já faz isso; se aparecer, reinstale o `torch` com `cu128`.
- **A separação está lenta e o `nvidia-smi` não mostra uso da GPU:** confira se o `onnxruntime` de CPU voltou (veja a Instalação).
- **A porta 7860 está ocupada:** rode `ONEMORESONG_PORT=7870 .venv/bin/python server.py` (na interface antiga, `GRADIO_SERVER_PORT=7870 .venv/bin/python app.py`). Para não abrir o navegador sozinho, use `ONEMORESONG_NO_BROWSER=1`.
- **Erro do FFmpeg sobre o filtro `gradients` ou a opção `type`:** o fundo em gradiente precisa de um FFmpeg recente (testado no 7.1). Atualize o FFmpeg ou use outro tipo de fundo.

## Testes

```bash
.venv/bin/python -m pytest
```

São 287 testes, rápidos (cerca de 30 s), e nenhum usa os modelos de IA. Alguns usam o FFmpeg e o libass de verdade para conferir o vídeo, os fundos e o desenho da legenda. Os da interface web (`tests/test_web.py`) trocam o `pipeline.run` por uma versão de mentira.

## Estrutura do código

| Arquivo | Função |
|---|---|
| `server.py` | abre a interface web (inicia o servidor local e o navegador; se já estiver aberto, só abre o navegador) |
| `Abrir One More Song.bat` / `abrir-one-more-song.sh` | atalhos de dois cliques para o `server.py` (Windows / Linux) |
| `frontend/` | a interface: `index.html`, `app.css` (visual base), `video.css` (personalização e prévia), `flow.css` (etapas, tela inicial, player e animações da prévia), `publish.css` (etapa Publicar), `app.js` |
| `onemoresong/web.py` | servidor da interface e API JSON (envios, fila de gerações, sincronização, armazenamento) |
| `app.py` | interface antiga (Gradio), só com as opções originais |
| `onemoresong/pipeline.py` | executa as etapas em ordem, com progresso e nomes de arquivo; origem do áudio (`AudioSource`: música completa ou faixas separadas) |
| `onemoresong/separation.py` | separação da voz (audio-separator, BS-RoFormer em fp16) ou preparo das faixas enviadas (conversão, checagem de duração, mistura para o player) |
| `onemoresong/lyrics.py` | limpeza da letra, transcrição (Whisper), agrupamento em linhas, avisos de qualidade |
| `onemoresong/alignment.py` | alinhamento da letra colada (modelo MMS, Viterbi CTC próprio) |
| `onemoresong/subtitles.py` | legenda ASS: cores, fonte, outline, `\kf`, layout em duas linhas, efeitos e animações, contagem regressiva e o tempo da abertura e da tela final |
| `onemoresong/scenes.py` | cenas animadas na legenda: marca One More Song e marca d'água, os estilos e adornos do título e a tela final |
| `onemoresong/render.py` | vídeo com FFmpeg (NVENC, com libx264 como alternativa): fundos e visualizador; também a amostra da interface antiga |
| `onemoresong/fonts.py` | catálogo das fontes da legenda |
| `onemoresong/publish_text.py` | textos do YouTube: título, descrição bilíngue com o aviso de direitos, hashtags e tags |
| `onemoresong/thumbnail.py` | thumbnail 1280×720 nos 4 estilos (Pillow) |
| `onemoresong/publish.py` | dados da etapa Publicar salvos ao lado do vídeo e capa tirada do MP3 |
| `onemoresong/youtube.py` | envio direto pela YouTube Data API (desligado até a auditoria) |
| `onemoresong/sync_ui.py` | sincronização assistida (marcador em JavaScript e tabela) |
| `onemoresong/cache.py` | cache por música e limpeza do disco |
| `onemoresong/config.py` | opções do usuário e conversões de cor |

Decisões técnicas, alternativas descartadas e resultados dos testes estão em [`PlanoTecnico.md`](PlanoTecnico.md).

## Licenças e créditos

Todos os componentes são gratuitos. **Confira as licenças antes de qualquer uso comercial:**

- **Whisper large-v3** (OpenAI, convertido pela Systran para o faster-whisper): MIT.
- **MMS forced alignment** (Meta, via torchaudio): a Meta distribui os modelos MMS sob **CC-BY-NC 4.0, só para uso não comercial**.
- **BS-RoFormer (viperx)**: pesos distribuídos pela comunidade do Ultimate Vocal Remover, sem licença comercial explícita. Ele não é usado no modo "já tenho o vocal e o instrumental separados".
- **Fontes da legenda e da thumbnail**: Noto Sans Bold, Poppins Bold, Anton, Bebas Neue, Archivo Black, Bungee, Pacifico e Monoton (só na thumbnail) sob a SIL Open Font License 1.1; Permanent Marker sob a Apache 2.0. As licenças estão em `assets/fonts/LICENSE-*.txt`.
- **Geist e Geist Mono** (fontes da interface): SIL Open Font License 1.1 (ver `frontend/ui-fonts/LICENSE-geist.txt`).
- **Marca One More Song** (`assets/marca/`): logo do próprio projeto, vetorizado a partir da arte original.
- **Bibliotecas** (PyTorch, audio-separator, stable-ts, faster-whisper, pysubs2, Gradio, FastAPI, Uvicorn, FFmpeg): licenças livres (BSD, MIT, Apache, LGPL/GPL).

As músicas têm direitos autorais. Os vídeos gerados são para uso pessoal; publicá-los exige autorização de quem detém os direitos.

### Nota: publicar os vídeos (por exemplo, no YouTube)

> Isto é uma orientação geral, não aconselhamento jurídico.

**A licença do modelo MMS (CC-BY-NC 4.0)**
- A licença define "não comercial" como uso que **não tem como objetivo principal vantagem comercial ou pagamento**. Um vídeo pessoal **sem monetização** (sem AdSense, patrocínio ou divulgação de um negócio) tende a se encaixar nessa definição.
- O YouTube pode exibir anúncios até em vídeos não monetizados, mas a receita fica com a plataforma, e a licença olha para a intenção de quem usa. A área é cinzenta, mas costuma ser vista como não comercial.
- Também é discutível se a licença alcança o vídeo. O modelo só calcula **em que momento** cada palavra é cantada; o vídeo final não contém nada do modelo.
- O MMS só é usado quando a letra é **colada**. Na transcrição automática (Whisper, MIT), ele não entra.
- Para eliminar a dúvida, dá para trocar o alinhamento por um modelo com licença que permita uso comercial (MIT ou Apache).

**Os direitos autorais da música, que é o risco maior**

Monetizar ou não muda pouco aqui. Um vídeo de karaokê publica duas obras protegidas:
- a **gravação** (o instrumental vem da faixa original);
- a **letra**.

Publicar sem autorização viola os direitos autorais **mesmo sem ganhar dinheiro**. A lei brasileira (Lei 9.610/98) não tem uma exceção ampla como o *fair use* dos EUA, e mesmo lá vídeos de karaokê raramente se enquadram.

**O que costuma acontecer no YouTube:**
- O **Content ID** provavelmente reconhece o instrumental, já que ele sai da própria gravação. Isso costuma valer também para vídeos não listados.
- O mais comum é uma **reivindicação** (*claim*): o vídeo continua no ar, mas o dono dos direitos põe anúncios e fica com a receita. Às vezes o vídeo é bloqueado em alguns países ou em todos. Uma reivindicação **não** é um aviso de direitos autorais (*strike*).
- O risco sério é uma **remoção formal** (*takedown*): ela gera um aviso, e **3 avisos encerram o canal**.

**Para publicar sem esse risco:**
- use músicas com licença que permita obras derivadas: Creative Commons compatível, domínio público ou composições próprias;
- ou peça autorização a quem detém os direitos (banda, gravadora, editora). Artistas independentes às vezes autorizam.
# One More Song
