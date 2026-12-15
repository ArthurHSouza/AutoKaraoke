# Documentação técnica · One More Song

`documentacao-tecnica.html` é uma página única, que abre direto no navegador. Ela é **montada** por `scripts/montar.py` da skill `doc-tecnica` a partir de `.fonte/`. Não edite o HTML à mão: a próxima montagem apaga a edição.

## O que a página cobre

Karaokê automático, feito no seu computador.

24 seções em 7 grupos, com 9 casos de ponta a ponta em Exemplos.

## Seções

| # | Grupo | Seção | Tese |
|---:|:---|:---|:---|
| 1 | Entrada | [O que entra](documentacao-tecnica.html#origem) | Uma música chega de três jeitos, e a letra é opcional |
| 2 | Entrada | [Marcar linhas](documentacao-tecnica.html#marcar) | Enter marca o início, segurar Enter marca o fim |
| 3 | Entrada | [Opções](documentacao-tecnica.html#opcoes) | 48 opções validadas num lugar só, e cada uma tem um padrão |
| 4 | Processamento | [Uma geração (e Separação, Letra com tempo, Legenda, Vídeo)](documentacao-tecnica.html#geracao) | Uma fila de uma thread roda as quatro etapas, com a barra dividida em fatias fixas |
| 5 | Processamento | [Linha do tempo](documentacao-tecnica.html#linha-do-tempo) | O vídeo pode durar mais que a música: há silêncio antes do título e depois da tela final |
| 6 | Processamento | [Quando dá errado](documentacao-tecnica.html#falhas) | Toda falha vira um job em erro com a frase que o usuário lê |
| 7 | Decisão | [Aviso de qualidade](documentacao-tecnica.html#aviso) | O programa não finge certeza: quatro sinais acendem o aviso |
| 8 | Decisão | [Quem define](documentacao-tecnica.html#quem-define) | O usuário escolhe o visual, o código fixa os tempos, e a marca ninguém desliga |
| 9 | Decisão | [Licenças](documentacao-tecnica.html#licencas) | O MMS é não comercial e só entra quando há letra colada |
| 10 | Decisão | [Decisões e armadilhas](documentacao-tecnica.html#armadilhas) | Cada desvio do caminho óbvio tem um teste que o segura |
| 11 | Saída | [No disco](documentacao-tecnica.html#no-disco) | Um MP4, o ASS e o estado do Publicar, lado a lado em output/ |
| 12 | Saída | [Publicar](documentacao-tecnica.html#publicar) | Título, descrição bilíngue e thumbnail prontos; o envio direto fica desligado até a auditoria |
| 13 | Saída | [API](documentacao-tecnica.html#api) | 17 rotas em 127.0.0.1, e nenhuma pede login |
| 14 | Saída | [Interface](documentacao-tecnica.html#interface) | Um guia em passos que não deixa avançar faltando dado |
| 15 | Exemplos | [Exemplos](documentacao-tecnica.html#exemplos) | Do envio ao vídeo, em nove músicas |
| 16 | Operação | [Rodar](documentacao-tecnica.html#rodar) | uv sync, FFmpeg no PATH e 4,7 GB de modelos no primeiro uso |
| 17 | Operação | [Configuração](documentacao-tecnica.html#configuracao) | São três variáveis de ambiente, e nenhuma é obrigatória |
| 18 | Operação | [Armazenamento e log](documentacao-tecnica.html#armazenamento) | Cache e vídeos crescem até alguém apagar pela tela |
| 19 | Operação | [Testes](documentacao-tecnica.html#testes) | 343 testes, e nenhum carrega modelo de IA |
| 20 | Operação | [Como mudar sem quebrar](documentacao-tecnica.html#como-mudar) | As regras que nenhum teste confere sozinho |
| 21 | Operação | [Estado do projeto](documentacao-tecnica.html#estado) | Pronto para gerar; o envio ao YouTube espera o Google |
| 22 | Referência | [Estrutura](documentacao-tecnica.html#estrutura) | Um pacote Python em cinco subpacotes, e uma interface sem build |
| 23 | Referência | [Stack](documentacao-tecnica.html#stack) | 131 pacotes, e o torch vem de um índice próprio |
| 24 | Referência | [Glossário](documentacao-tecnica.html#glossario) | Slot, âncora, stem: o vocabulário do karaokê |

## Carimbo

- Commit: `4dbced8f06edf46f937dae05b3dabe3b3494c76f`
- Data: 12/11/2026
- Versão: 0.1.0
- Cobertura: 96 de 96 arquivos de código, teste, config e docs (36 binários e licenças fora)

## Como atualizar

1. Peça ao Claude "atualiza a doc técnica" (skill `doc-tecnica`, modo atualizar). Para ver antes o que envelheceu, rode `python <skill>/scripts/frescor.py <raiz>`: ele lista os arquivos mudados desde o commit do carimbo, as seções que os citam e os fatos cuja origem mudou.
2. Mude só o que está em `.fonte/`: `plano.json`, `fatos.json`, `hero.html`, `secoes/<id>.html` e `casos.json`.
3. Monte e confira:

   ```bash
   python <skill>/scripts/montar.py <raiz>
   python <skill>/scripts/verificar_pagina.py <raiz>
   ```
