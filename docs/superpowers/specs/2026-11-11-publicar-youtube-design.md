# Etapa "Publicar": thumbnail, textos e envio ao YouTube

Data: 11/11/2026. Status: desenho para aprovação.

## Intenção

O canal **One More Song - Karaoke** vai publicar no YouTube os vídeos que o programa gera. Hoje, depois de gerar, o usuário teria que montar à mão a thumbnail, o título, a descrição (bilíngue, com aviso de direitos autorais) e subir tudo pelo site. A ideia é que o programa faça isso numa última etapa, **logo depois de gerar o vídeo**, e envie direto ao canal.

O sucesso é: gerar o vídeo, conferir a thumbnail e os textos já prontos e subir para o canal sem montar nada à mão.

**Duas formas de subir (decidido com o usuário):**
1. **À mão, já agora:** a etapa entrega tudo pronto (thumbnail para baixar, título, descrição e tags para copiar, vídeo para baixar) e um botão que abre a página de envio do YouTube. Subir pelo site nunca fica travado.
2. **Envio direto pela API, desligado até a auditoria:** projetos do Google não verificados enviam vídeos **travados como privados**, que não podem ser tornados públicos nem no Studio (a trava é do projeto, sem recurso; o vídeo teria que ser enviado de novo). O envio direto é construído agora, mas só aparece ligado depois que o usuário marcar que o projeto foi aprovado na auditoria (configuração `youtube_auditado` ou equivalente). O usuário pede a auditoria por fora.

## Objetivos

1. Nova etapa no fim do fluxo, **Publicar**, depois de **Vídeo**: `... → Visual → Vídeo → Publicar`.
2. **Thumbnail** 1280×720 gerada pelo programa, em 4 estilos escolhidos na hora, com prévia ao vivo.
3. **Título, descrição, hashtags e tags** montados sozinhos a partir da música e da banda, editáveis antes de enviar.
4. **Subir à mão** (forma principal enquanto não há auditoria): baixar a thumbnail e o vídeo, copiar título, descrição e tags (um botão para cada), e abrir `https://www.youtube.com/upload` em nova aba.
5. **Envio direto** pela YouTube Data API v3 (vídeo, textos, tags, thumbnail), com barra de progresso, **desligado até a auditoria**. Desligado, a tela explica em uma frase por quê e como ligar.

## Fora do escopo

- Publicar vídeos gerados antes (a partir da pasta `output/` ou da tela de armazenamento). Só o vídeo que acabou de ser gerado.
- Agendamento, playlists, legendas do YouTube, edição de vídeos já enviados.
- Mais de um canal ou mais de uma conta.
- Pedir a auditoria do Google (que tira a trava de "privado"): é um formulário que o usuário faz por fora.

## O que não pode acontecer

- A credencial do Google ou o token de acesso irem para o Git. (`.gitignore` já tem `client_secret*.json` e `credenciais/`; o token também tem que ficar ignorado.)
- O envio "parecer" ter dado certo quando não deu: erro da API tem que aparecer em português, claro, com o que fazer.
- A thumbnail sair diferente da prévia (fonte trocada, texto cortado) sem aviso.
- Mudar qualquer coisa no vídeo gerado ou nas etapas anteriores.

## Restrições do Google (já confirmadas com o usuário)

- Projeto `one-more-song` no Google Cloud, YouTube Data API v3 ativada, público **Externo**, a conta do canal como **usuário de teste**, credencial **App para computador** baixada.
- O app está em modo **Teste**: a autorização vale **7 dias**. Quando expirar (ou faltar), o envio abre o navegador para o usuário entrar de novo e continua sozinho. Não há botão "Publicar app" visível no console do usuário; não depender disso.
- Projeto não verificado: **todo vídeo enviado pela API fica travado como privado**, para sempre (não dá para tornar público nem no Studio). Por isso o envio direto fica desligado até a auditoria; ver "Duas formas de subir".
- Cota: cerca de 6 envios por dia (envio de vídeo custa 1.600 de 10.000 unidades). Se estourar, mensagem clara ("tente amanhã").
- Thumbnail personalizada exige o canal verificado por telefone. Se a API recusar a thumbnail, o vídeo continua enviado e a tela avisa como verificar (youtube.com/verify) e oferece baixar a thumbnail para subir à mão.
- Escopo OAuth: só `https://www.googleapis.com/auth/youtube.upload` (cobre envio e `thumbnails.set`).
- A credencial está hoje na raiz do projeto: `client_secret_<id>.apps.googleusercontent.com.json`.

## Thumbnail

Quatro estilos, todos com **música**, **banda**, selo **KARAOKÊ** e a marca **One More Song** (logo de `assets/marca/1moresong-icone.svg` + nome). O amarelo da marca `#FFD400` aparece nos quatro, para o canal ter uma cara só. Protótipo aprovado como direção (os quatro): `scratchpad/thumbs/build_thumbs.py`, reproduzido em resumo abaixo.

| Estilo | Visual |
|---|---|
| **Palco** | Fundo escuro azulado com holofote vindo de cima. Selo "KARAOKÊ" amarelo no canto superior esquerdo. Título enorme (Anton) pintado pela metade: esquerda amarela, direita branca, como a letra sendo cantada. Banda embaixo, espaçada, em lilás claro. Marca no canto inferior esquerdo; três pontinhos amarelos no direito. |
| **Capa** | Capa do álbum à esquerda, quadrada, inclinada −4°, com sombra. Fundo: a mesma capa ampliada e bem borrada (as cores dela). À direita: selo KARAOKÊ, título (Anton), banda em amarelo, marca. |
| **Letreiro neon** | Fundo roxo bem escuro com textura de parede. "KARAOKÊ" amarelo espaçado no alto. Título em neon rosa (Monoton), banda em neon azul (Pacifico). Marca no canto inferior direito. |
| **Faixa amarela** | Faixa amarela à esquerda (≈40% da largura, borda direita inclinada) com o logo grande e "ONE MORE SONG" em preto. À direita, fundo escuro: "KARAOKÊ" pequeno amarelo, título enorme branco (Anton), banda, um traço meio preenchido e "VERSÃO KARAOKÊ · COM LETRA". |

Regras:

- **Padrão:** Palco (funciona sem capa). A escolha fica lembrada para o próximo vídeo.
- **Música e banda:** a etapa Publicar tem um par de campos, **Música** e **Banda**, preenchidos com o que foi digitado em **Música e letra** (`title`/`artist`). Esse par alimenta tudo: thumbnail, título, descrição, hashtags e tags. Editar aqui não muda o vídeo. Os dois são obrigatórios: sem eles, a etapa mostra os campos vazios destacados e não gera thumbnail nem textos. (Decisão minha.)
- **Letras que a fonte não tem** (ex.: acentos que o Monoton não desenhe, alfabetos não latinos): aquele texto é desenhado com uma fonte que tenha as letras (Noto Sans Bold, já no projeto) e a prévia mostra um aviso curto. O estilo continua disponível. (Decisão minha.)
- **Títulos longos:** o título diminui até caber na largura disponível e, se ainda assim não couber, quebra em duas linhas. Nunca cortar com "…" sem o usuário ver na prévia.
- **Capa:** se o MP3 tiver capa embutida, ela já vem preenchida (extração via FFmpeg; o projeto já fez isso antes e a função foi removida, dá para refazer). Senão, o usuário envia uma imagem na hora (JPG, PNG ou WebP), cortada em quadrado pelo centro. Sem imagem, o estilo Capa fica indisponível (desabilitado, com o motivo).
- **Arquivo:** JPG 1280×720, abaixo de 2 MB (limite do YouTube).
- **Prévia = resultado:** a imagem final é a que aparece na tela (gerada no servidor e mostrada como imagem), não uma imitação em HTML.

## Textos

**Título:** `Música - Banda (Karaoke)`. Ex.: `Blood - Starbenders (Karaoke)`. Editável; o YouTube aceita até 100 caracteres e não aceita `<` nem `>`: avisar.

**Descrição:** sempre as duas línguas, português e depois inglês, separadas por uma linha de traços. Cabeçalho com o nome do canal. Modelo (substituir `{musica}` e `{banda}`):

```
One More Song - Karaoke

Prepare a voz e venha cantar! Neste vídeo, você encontra a versão karaokê de {musica}, originalmente interpretada por {banda}. Aproveite para cantar junto, praticar ou se divertir com sua música favorita!

Música: {musica}
Artista original: {banda}

AVISO SOBRE DIREITOS AUTORAIS:

Este é um conteúdo independente, criado por fãs e sem qualquer vínculo oficial com os artistas, gravadoras ou detentores dos direitos da obra. Todos os direitos autorais relacionados à composição e à gravação original pertencem aos seus respectivos proprietários. Este canal não reivindica a propriedade dessas obras.

A monetização, quando aplicável, poderá estar sujeita às políticas de direitos autorais do YouTube, incluindo a destinação de eventuais receitas aos respectivos titulares dos direitos.

Se você gostou, deixe seu like, inscreva-se no canal e compartilhe! Afinal, sempre cabe mais uma música.

----------------------------------------

One More Song - Karaoke

Get ready to sing! In this video, enjoy the karaoke version of {musica}, originally performed by {banda}. Sing along, practice your vocals, and have fun with your favorite music!

Song: {musica}
Original Artist: {banda}

COPYRIGHT DISCLAIMER:

This is independent, fan-made content and is not officially affiliated with or endorsed by the original artists, record labels, or copyright holders. All copyrights related to the original composition and recording belong to their respective owners. This channel does not claim ownership of these works.

Monetization, where applicable, may be subject to YouTube's copyright policies, including the allocation of any advertising revenue to the respective copyright holders.

If you enjoyed it, leave a like, subscribe to the channel, and share it with others! There's always room for one more song.

#Karaoke #OneMoreSong #{BandaTag} #{MusicaTag} #KaraokeVersion #SingAlong
```

(O original do usuário dizia "originalmente interpretada pela banda Starbenders"; como nem todo artista é banda, o modelo usa "originalmente interpretada por {banda}". Decisão minha; fácil de voltar.)

- **Hashtags:** banda e música sem espaços, sem acentos e só com letras e números (`Time Stops` → `#TimeStops`). Se um dos dois ficar vazio depois disso, a hashtag sai.
- **Tags (palavras de busca):** `{musica} karaoke`, `{banda} karaoke`, `{musica} {banda} karaoke`, `{musica} instrumental`, `{musica} letra`, `{musica} lyrics`, `karaoke`, `one more song`. Em minúsculas. O YouTube limita o total a 500 caracteres: cortar do fim.
- Descrição e tags ficam em caixas editáveis. O texto padrão é sempre remontado a partir de música/banda até o usuário editar a caixa; depois de editado, não é sobrescrito sozinho (com um botão "voltar ao padrão").

## Envio

- **Só funciona com o envio direto ligado** (projeto auditado). Desligado, nada desta seção aparece além da explicação.
- **Configurações fixas:** categoria **Música** (id 10), **não é conteúdo para crianças**, idioma do vídeo e dos textos português (`pt-BR`). Privacidade: escolha do usuário entre privado, não listado e público, padrão **privado**. (Decisão minha; com o projeto auditado, as três funcionam.)
- **Credencial:** o programa procura `client_secret*.json` em `credenciais/` e, se não achar, na raiz do projeto. Sem credencial, a etapa funciona (thumbnail, textos, baixar, copiar), e o botão de envio explica o que falta.
- **Token:** guardado em `credenciais/token.json` (pasta ignorada pelo Git). Renovado sozinho enquanto valer; quando vencer ou for revogado, apagar e pedir a autorização de novo.
- **Autorização:** um botão próprio, **Conectar ao YouTube**, fora da fila de geração (não ocupa o `Worker`). Abre o navegador da própria máquina (o servidor roda localmente) com a tela do Google e espera no máximo 3 minutos; se o usuário não autorizar nesse tempo, cancela com mensagem clara. Conectado, a tela mostra o nome do canal. Se o token vencer (modo Teste: 7 dias), o botão volta a aparecer antes do envio. (Decisão minha.)
- **Envio:** upload resumível em pedaços, com progresso real na barra. Depois, a thumbnail (`thumbnails.set`).
- **Fila:** o envio em si é um job do `Worker` existente (um por vez, junto com as gerações), com progresso consultado como o de geração.
- **Resultado:** link do vídeo no YouTube e no Studio (`https://studio.youtube.com/video/<id>/edit`). Enviar de novo o mesmo vídeo cria outro vídeo no canal: avisar antes de um segundo envio.

## Estado da etapa (sobrevive a recarregar a página e reiniciar o servidor)

Ao terminar uma geração, o programa salva ao lado do vídeo um arquivo `output/<nome>.publicar.json` com: nome do vídeo, música, banda, estilo de thumbnail, textos editados (se houver), a capa (copiada para `output/<nome>.capa.<ext>`, se houver) e, depois de um envio, o id do vídeo no YouTube. A etapa Publicar lê esse arquivo; assim ela volta igual depois de recarregar a página ou reiniciar o servidor, e o aviso de "já enviado" funciona. A limpeza de armazenamento que apaga o vídeo apaga também esses arquivos. (Decisão minha.)
- **Erros em português:** cota estourada, thumbnail recusada (canal sem verificação), autorização negada/vencida, sem internet, credencial inválida.

## Dependências

`google-api-python-client`, `google-auth-oauthlib` (e `google-auth-httplib2`) no `.venv`, e no `requirements.txt`. Fonte **Monoton** (OFL) em `assets/fonts` com a licença ao lado; Anton, Archivo Black e Pacifico já estão lá.

## Decisões tomadas por mim (Claude), para o usuário conferir

- Música/Banda: um par só na etapa Publicar, alimentando thumbnail e textos; obrigatórios.
- Fonte sem as letras: troca por Noto Sans Bold só naquele texto, com aviso.
- "Conectar ao YouTube" separado do envio, fora da fila, com limite de 3 minutos.
- Estado salvo em `output/<nome>.publicar.json`.
- "originalmente interpretada por {banda}" em vez de "pela banda".
- Privacidade escolhível no envio direto (padrão privado).
- Estilo padrão Palco; o último estilo usado fica lembrado.

## Decisões deixadas a quem constrói

- Como desenhar a thumbnail no servidor (Pillow é o natural: já é dependência e as fontes estão no projeto), desde que o resultado siga o protótipo e a prévia seja a própria imagem final.
- Estrutura do módulo (ex.: `onemoresong/thumbnail.py`, `onemoresong/youtube.py`) e das rotas da API.
- Layout exato da etapa Publicar, seguindo o padrão visual do restante da interface.
- Testes: a thumbnail e os textos são testáveis sem rede; o cliente do YouTube é trocado por um falso nos testes (como as gerações trocam os modelos).
- Atualizar README, PlanoTecnico e CLAUDE.md.
