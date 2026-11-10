# 🎤 AutoKaraoke

Transforma uma música em MP3 num **vídeo de karaokê**:
- **a voz original é removida**, e o vídeo toca só o instrumental;
- **a letra aparece sincronizada**, com o preenchimento progressivo do karaokê clássico;
- as cores e o contorno (outline) da legenda são escolhidos por você.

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
cd AutoKaraoke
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

```bash
.venv/bin/python app.py
```

O navegador abre em <http://127.0.0.1:7860>. A página só fica acessível neste computador. Para encerrar, aperte `Ctrl+C` no terminal.

### Aba "Gerar"

1. Escolha a origem do áudio e envie:
   - **Música completa:** o MP3 da música, e o programa separa a voz sozinho;
   - **Já tenho o vocal e o instrumental separados:** veja a seção a seguir.
2. Se quiser, escreva um **título** e o **artista** para aparecer no começo do vídeo (veja abaixo).
3. Escolha as cores, o tamanho da fonte e a espessura do outline. A **prévia** mostra na hora como a legenda vai ficar.
4. **Letra (opcional):**
   - **vazia:** a letra é transcrita automaticamente;
   - **colada:** a sua letra é sincronizada com a voz. É mais preciso, e o texto aparece exatamente como você escreveu. Pode colar do Genius: o programa remove "You might also like", `[Chorus]`, "Embed" e as letras disfarçadas que o site insere.
5. Clique em **Gerar karaokê**. O vídeo aparece ao lado e pode ser baixado junto com a legenda `.ass`. A legenda pode ser editada em programas como o Aegisub.

Se a sincronização provavelmente ficou ruim, aparece um aviso dizendo o que fazer: colar a letra ou usar a sincronização assistida.

#### Título no começo do vídeo

Os campos **Título** e **Artista** são opcionais. Quando preenchidos:
- o título aparece grande, na cor de destaque, com o artista embaixo, menor, na cor da legenda;
- os dois surgem e somem com um esmaecimento (*fade*);
- **introdução de 3 s ou mais** (até a primeira linha da letra ou a contagem "• • •" aparecer): o título aparece por cima dela, por até 6 s, e o vídeo não fica mais longo;
- **introdução curta** (o canto começa logo): o programa acrescenta alguns segundos de silêncio no começo, o suficiente para o título ficar 4 s na tela, e desloca o áudio e a letra juntos, então a sincronia não muda;
- a letra só aparece depois que o título some.

#### Modo "já tenho o vocal e o instrumental separados"

Use este modo quando você tiver faixas melhores que as da separação automática, por exemplo:
- *stems* oficiais;
- uma versão instrumental oficial;
- faixas separadas no Moises, no UVR ou em outro programa.

O AutoKaraoke cuida só da sincronização e do vídeo:
- o **instrumental** vai no vídeo, como está;
- o **vocal** serve só para sincronizar a letra e não aparece no vídeo.

Detalhes:
- Os formatos aceitos são WAV, FLAC e MP3. Os dois arquivos podem estar em formatos diferentes.
- **As duas faixas precisam ter a mesma duração e começar no mesmo ponto.** Se a diferença passar de 0,5 s, o programa recusa, porque faixas desalinhadas deixariam a letra fora de sincronia.
- É mais rápido: não há separação, que é a etapa mais pesada.
- Neste modo o modelo de separação BS-RoFormer não é usado (veja as licenças).
- Na sincronização assistida, o player toca a mistura das duas faixas.
- O vídeo recebe o nome do arquivo instrumental.

### Aba "Sincronização assistida"

É para músicas em que a voz é difícil de reconhecer, por estar baixa, abafada ou com muitos efeitos, e a sincronização automática erra.

1. Na aba **Gerar**, envie a música (ou as duas faixas) e cole a letra.
2. Na aba **Sincronização assistida**, clique em **Carregar letra e música**.
3. Clique na lista de linhas e use o teclado:

   | Tecla | Ação |
   |---|---|
   | `Enter` | **marca o início da linha atual** (se a música estiver pausada, começa a tocar) |
   | segurar `Enter` | marca o início ao apertar e **o fim da linha ao soltar** |
   | `Espaço` | toca ou pausa a música |
   | `Backspace` | desfaz a última marcação |
   | `←` / `→` | volta ou avança 3 s |
   | `Esc` | pausa |
   | clique numa linha | volta para 2 s antes dela, para remarcar |

4. Se precisar, ajuste os tempos na tabela (colunas **Início** e **Fim**). Ela aceita `83.5` ou `1:23.5`.
5. Clique em **Gerar karaokê com as marcações**.

Dá para marcar só algumas linhas, como o início de cada estrofe. O programa encaixa as palavras entre as marcações. Quanto mais linhas marcadas, mais preciso fica.

**Marcar o fim da linha** (segurando o `Enter` enquanto ela é cantada) é opcional e ajuda em dois casos:
- **vogais arrastadas**, como um "oh yeeeah": o programa não reconhece bem a palavra esticada, e o fim marcado diz até onde ela vai;
- **antes de uma pausa ou de um trecho instrumental**: sem o fim, a linha é procurada até a próxima marcação, e uma palavra difícil pode acabar do outro lado da pausa.

Mesmo sem marcar o fim, o programa usa o volume da voz separada para trazer de volta palavras que caíram no silêncio e para estender a última palavra da linha enquanto a voz continua soando.

### Aba "Armazenamento"

Mostra quanto espaço ocupam o cache das músicas (25–80 MB cada) e os vídeos gerados, com um botão para apagar cada um. Os botões pedem confirmação. Os modelos e as suas músicas originais nunca são apagados por ali. Os arquivos temporários da interface são apagados sozinhos depois de 1 dia.

## Opções

| Opção | Padrão | Observação |
|---|---|---|
| Cor do fundo | `#585858` | cinza |
| Cor da legenda | `#FFFFFF` | texto ainda não cantado |
| Cor de destaque | `#00B4FF` | texto já cantado (preenchimento progressivo) |
| Cor do outline | `#000000` | |
| Tamanho da fonte | 100 | de 40 a 150 px, medido em 1080p; em 720p é proporcional. Linhas largas demais para a tela são reduzidas só o necessário para caber, então com fonte grande elas ficam um pouco menores que as outras |
| Espessura do outline | 6 | de 0 a 10 px, medida em 1080p; em 720p é proporcional |
| Idioma da letra | Automático | escolher o idioma ajuda quando a detecção erra |
| Resolução | 1920x1080 | ou 1280x720 |
| Título / Artista | vazios | opcionais; aparecem no começo do vídeo (ver acima) |

## Tempo de processamento

Medido numa RTX 5060 Ti com músicas de 3 a 4 minutos:

| Etapa | Primeira vez | Mesma música de novo |
|---|---|---|
| Separar voz e instrumental | cerca de 1 min | cache |
| Letra (transcrição / letra colada) | 5–8 s / 2–3 s | cache |
| Vídeo 1080p | 15–20 s | 15–20 s |
| **Total** | **cerca de 1,5 min** | **7–8 s em 720p** |

## Onde ficam os arquivos

| Pasta | Conteúdo |
|---|---|
| `output/` | vídeos (`<música> - karaoke.mp4`) e legendas (`.ass`) gerados |
| `cache/` | voz e instrumental separados e tempos da letra, uma pasta por música |
| `models/` | modelos de IA baixados (separação, Whisper e alinhamento) |
| `assets/fonts/` | fonte da legenda (Noto Sans Bold) |

## Problemas comuns

- **A letra está fora de sincronia:** use a aba **Sincronização assistida**.
- **A letra transcrita está errada ou em outro idioma:** cole a letra correta ou escolha o idioma em "Avançado".
- **A letra colada não sincroniza** em japonês, coreano, russo e outros alfabetos não latinos: o alinhamento só entende o alfabeto latino. Nesses idiomas, deixe a letra vazia para usar a transcrição automática.
- **Erro `libcublas.so.12 is not found`:** o PyTorch precisa ser importado antes do faster-whisper. O código já faz isso; se aparecer, reinstale o `torch` com `cu128`.
- **A separação está lenta e o `nvidia-smi` não mostra uso da GPU:** confira se o `onnxruntime` de CPU voltou (veja a Instalação).
- **A porta 7860 está ocupada:** rode `GRADIO_SERVER_PORT=7870 .venv/bin/python app.py`.

## Testes

```bash
.venv/bin/python -m pytest
```

São 197 testes, rápidos (cerca de 8 s), e nenhum usa os modelos de IA. Alguns usam o FFmpeg e o libass de verdade para conferir o vídeo e o desenho da legenda.

## Estrutura do código

| Arquivo | Função |
|---|---|
| `app.py` | interface web (Gradio) |
| `autokaraoke/pipeline.py` | executa as etapas em ordem, com progresso e nomes de arquivo; origem do áudio (`AudioSource`: música completa ou faixas separadas) |
| `autokaraoke/separation.py` | separação da voz (audio-separator, BS-RoFormer em fp16) ou preparo das faixas enviadas (conversão, checagem de duração, mistura para o player) |
| `autokaraoke/lyrics.py` | limpeza da letra, transcrição (Whisper), agrupamento em linhas, avisos de qualidade |
| `autokaraoke/alignment.py` | alinhamento da letra colada (modelo MMS, Viterbi CTC próprio) |
| `autokaraoke/subtitles.py` | legenda ASS: cores, outline, `\kf`, layout em duas linhas, contagem regressiva |
| `autokaraoke/render.py` | vídeo com FFmpeg (NVENC, com libx264 como alternativa) e prévia das cores |
| `autokaraoke/sync_ui.py` | sincronização assistida (marcador em JavaScript e tabela) |
| `autokaraoke/cache.py` | cache por música e limpeza do disco |
| `autokaraoke/config.py` | opções do usuário e conversões de cor |

Decisões técnicas, alternativas descartadas e resultados dos testes estão em [`PlanoTecnico.md`](PlanoTecnico.md).

## Licenças e créditos

Todos os componentes são gratuitos. **Confira as licenças antes de qualquer uso comercial:**

- **Whisper large-v3** (OpenAI, convertido pela Systran para o faster-whisper): MIT.
- **MMS forced alignment** (Meta, via torchaudio): a Meta distribui os modelos MMS sob **CC-BY-NC 4.0, só para uso não comercial**.
- **BS-RoFormer (viperx)**: pesos distribuídos pela comunidade do Ultimate Vocal Remover, sem licença comercial explícita. Ele não é usado no modo "já tenho o vocal e o instrumental separados".
- **Noto Sans Bold**: SIL Open Font License 1.1 (ver `assets/fonts/LICENSE-NotoSans.txt`).
- **Bibliotecas** (PyTorch, audio-separator, stable-ts, faster-whisper, pysubs2, Gradio, FFmpeg): licenças livres (BSD, MIT, Apache, LGPL/GPL).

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
# AutoKaraoke
