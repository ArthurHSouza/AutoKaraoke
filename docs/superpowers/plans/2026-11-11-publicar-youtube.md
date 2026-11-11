# Etapa Publicar (YouTube) — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Uma etapa **Publicar** depois de **Vídeo** que gera a thumbnail (4 estilos), o título, a descrição bilíngue e as tags, ajuda a subir à mão e tem o envio direto pela API do YouTube, desligado até a auditoria.

**Architecture:** Três módulos novos e independentes de rede: `publish_text.py` (textos), `thumbnail.py` (imagem com Pillow) e `publish.py` (estado salvo ao lado do vídeo em `output/`). Um quarto, `youtube.py`, isola o Google (imports preguiçosos, trocável nos testes). `web.py` ganha as rotas; o frontend ganha a tela `publicar`.

**Tech Stack:** Python 3.11, FastAPI, Pillow 12, FFmpeg (capa), `google-api-python-client` + `google-auth-oauthlib` + `google-auth-httplib2` (só no envio direto), HTML/CSS/JS sem build.

**Spec:** `docs/superpowers/specs/2026-11-11-publicar-youtube-design.md` (ler junto; os textos exatos da descrição estão lá).

## Global Constraints

- Todo texto de interface, comentário, docstring, erro e documentação em **português do Brasil**.
- Título do vídeo: `{musica} - {banda} (Karaoke)`; máximo 100 caracteres; sem `<` nem `>`.
- Descrição: sempre português e inglês, no modelo exato da spec, cabeçalho `One More Song - Karaoke`, separador de 40 hífens.
- Hashtags fixas: `#Karaoke #OneMoreSong #{BandaTag} #{MusicaTag} #KaraokeVersion #SingAlong`.
- Tags: `{musica} karaoke`, `{banda} karaoke`, `{musica} {banda} karaoke`, `{musica} instrumental`, `{musica} letra`, `{musica} lyrics`, `karaoke`, `one more song`; minúsculas; total ≤ 500 caracteres.
- Thumbnail: JPG 1280×720, < 2 MB; amarelo da marca `#FFD400`; estilos `palco`, `capa`, `neon`, `faixa`; padrão `palco`.
- Escopo OAuth único: `https://www.googleapis.com/auth/youtube.upload`. Categoria `10`, `selfDeclaredMadeForKids=False`, `defaultLanguage`/`defaultAudioLanguage` `pt-BR`.
- Credencial: `credenciais/client_secret*.json`, senão `client_secret*.json` na raiz. Token: `credenciais/token.json`. Configuração: `credenciais/youtube.json` (`{"auditado": bool}`). Nada disso vai para o Git.
- `import googleapiclient`/`google_auth_oauthlib` só dentro de funções de `youtube.py`: a suíte roda sem essas libs (a imagem Docker de teste não as tem).
- Testes nunca acessam a rede nem abrem navegador.

## Review Focus

1. Música/banda com acentos, `&`, `/`, aspas ou emoji: título e descrição mantêm o texto; hashtag vira só letras e números ASCII (`AC/DC` → `#ACDC`, `Ação` → `#Acao`); hashtag vazia some. → teste em Task 1.
2. Título de música muito longo (`"Bohemian Rhapsody (Remastered 2011) - Live at Wembley"`): a thumbnail diminui e quebra em 2 linhas, nunca sai da imagem. → teste em Task 2.
3. Nome do vídeo vindo da URL com `..`, `/` ou de outro diretório: as rotas `/api/publish/{name}` respondem 404, nunca leem fora de `output/`. → teste em Task 4.
4. Capa enviada muito grande (ex.: 6000×4000 PNG) ou não quadrada: é cortada em quadrado pelo centro e a thumbnail continua < 2 MB. → teste em Task 2.
5. Envio direto com a API recusando a thumbnail (canal sem verificação) ou a cota estourada: o vídeo enviado fica registrado e a mensagem em português diz o que fazer. → teste em Task 5.

---

### Task 1: Textos (título, descrição, hashtags, tags)

**Files:**
- Create: `onemoresong/publish_text.py`
- Test: `tests/test_publish_text.py`

**Interfaces:**
- Produces: `TITLE_MAX = 100`, `TAGS_MAX = 500`, `CHANNEL = "One More Song - Karaoke"`, `hashtag(text: str) -> str` (sem `#`; `""` se nada sobra), `build_title(song: str, artist: str) -> str`, `title_error(title: str) -> str | None`, `build_description(song: str, artist: str) -> str`, `build_tags(song: str, artist: str) -> list[str]`.

- [ ] **Step 1: Testes que falham**

```python
from onemoresong.publish_text import build_description, build_tags, build_title, hashtag, title_error

def test_title():
    assert build_title("Blood", "Starbenders") == "Blood - Starbenders (Karaoke)"
    assert title_error("x" * 101) and title_error("a <b>") and title_error("Blood - X (Karaoke)") is None

def test_hashtag():
    assert hashtag("Time Stops") == "TimeStops"
    assert hashtag("AC/DC") == "ACDC" and hashtag("Ação & Reação") == "AcaoReacao"
    assert hashtag("🔥!!") == ""

def test_description_both_languages():
    d = build_description("Blood", "Starbenders")
    assert d.startswith("One More Song - Karaoke\n\nPrepare a voz")
    assert "originalmente interpretada por Starbenders" in d and "originally performed by Starbenders" in d
    assert "\n" + "-" * 40 + "\n" in d
    assert d.rstrip().endswith("#Karaoke #OneMoreSong #Starbenders #Blood #KaraokeVersion #SingAlong")

def test_description_drops_empty_hashtag():
    assert "# " not in build_description("🔥", "Starbenders") and "##" not in build_description("🔥", "Starbenders")

def test_tags():
    tags = build_tags("Blood", "Starbenders")
    assert tags[:3] == ["blood karaoke", "starbenders karaoke", "blood starbenders karaoke"]
    assert "one more song" in tags
    assert sum(len(t) for t in build_tags("x" * 120, "y" * 120)) <= 500
```

- [ ] **Step 2:** `.venv/Scripts/python.exe -m pytest tests/test_publish_text.py -q` → FAIL (módulo não existe).
- [ ] **Step 3: Implementar.** `hashtag`: `unicodedata.normalize("NFKD")`, descarta marcas combinantes, mantém só `[A-Za-z0-9]`, junta as palavras capitalizando a primeira letra de cada uma só se ela estiver minúscula (`"time stops"` → `TimeStops`). Descrição: o modelo da spec, palavra por palavra, com `{musica}`/`{banda}`; a linha de hashtags omite as vazias. Tags: na ordem da Global Constraints, sem repetidas, cortando do fim até o total ≤ 500.
- [ ] **Step 4:** mesmo comando → PASS.
- [ ] **Step 5: Commit** `git add onemoresong/publish_text.py tests/test_publish_text.py` · `git commit -m "Publicar: textos do YouTube (titulo, descricao bilingue, hashtags, tags)"`

### Task 2: Thumbnail (4 estilos)

**Files:**
- Create: `onemoresong/thumbnail.py`, `assets/fonts/Monoton-Regular.ttf`, `assets/fonts/LICENSE-monoton.txt`
- Test: `tests/test_thumbnail.py`

**Interfaces:**
- Consumes: `fonts.FONT_DIR`; `assets/marca/1moresong-icone.png` (1024×1024 RGBA; usar o alfa como máscara e pintar na cor pedida).
- Produces: `THUMB_STYLES = ("palco", "capa", "neon", "faixa")`, `THUMB_SIZE = (1280, 720)`, `THUMB_MAX_BYTES = 2 * 1024 * 1024`, `@dataclass ThumbResult(path: Path, warnings: list[str])`, `render_thumbnail(song: str, artist: str, style: str, out: Path, cover: Path | None = None) -> ThumbResult` (levanta `ValueError` em português para estilo desconhecido, música/banda vazias ou `capa` sem capa), `square_cover(src: Path, out: Path) -> Path` (corta o quadrado central, reduz para 1024×1024 no máximo, grava JPG).

- [ ] **Step 1: Baixar a fonte.** Monoton (OFL) do repositório google/fonts (`ofl/monoton/Monoton-Regular.ttf` e `OFL.txt` → `LICENSE-monoton.txt`). Não registrar em `fonts.FONTS` (não é fonte de legenda).
- [ ] **Step 2: Testes que falham**

```python
@pytest.mark.parametrize("style", ["palco", "neon", "faixa"])
def test_render_styles(tmp_path, style):
    r = render_thumbnail("Blood", "Starbenders", style, tmp_path / "t.jpg")
    im = Image.open(r.path)
    assert im.size == (1280, 720) and im.format == "JPEG" and r.path.stat().st_size < 2 * 1024 * 1024
    assert r.warnings == []

def test_capa_needs_cover(tmp_path):
    with pytest.raises(ValueError, match="capa"):
        render_thumbnail("Blood", "Starbenders", "capa", tmp_path / "t.jpg")

def test_capa_with_big_non_square_cover(tmp_path):
    src = tmp_path / "c.png"; Image.new("RGB", (6000, 4000), "red").save(src)
    cover = square_cover(src, tmp_path / "c.jpg")
    assert Image.open(cover).size[0] == Image.open(cover).size[1] <= 1024
    r = render_thumbnail("Blood", "Starbenders", "capa", tmp_path / "t.jpg", cover=cover)
    assert r.path.stat().st_size < 2 * 1024 * 1024

def test_long_title_stays_inside(tmp_path):
    # o título nunca encosta na borda: as 24 colunas de pixels de cada lado ficam iguais ao fundo do estilo
    r = render_thumbnail("Bohemian Rhapsody (Remastered 2011) - Live at Wembley", "Queen", "palco", tmp_path / "t.jpg")
    assert r.warnings == []
    assert not _text_touches_side(Image.open(r.path))   # helper do teste: compara as faixas laterais com uma thumb de título curto

def test_missing_glyphs_fall_back_with_warning(tmp_path):
    r = render_thumbnail("Кровь", "Старбендерс", "neon", tmp_path / "t.jpg")
    assert any("fonte" in w for w in r.warnings)
```

- [ ] **Step 3:** `.venv/Scripts/python.exe -m pytest tests/test_thumbnail.py -q` → FAIL.
- [ ] **Step 4: Implementar** seguindo o protótipo aprovado (`scratchpad/thumbs/build_thumbs.py`, tabela de estilos na spec), em coordenadas de 1280×720 (1 `cqw` do protótipo = 12,8 px). Fontes: Anton (títulos), Archivo Black (selo e marca), Monoton (título do neon), Pacifico (banda no neon), Noto Sans Bold (substituta). Título: reduz o tamanho até caber na largura do bloco; se ficar abaixo de 60% do tamanho original, quebra em duas linhas no espaço mais perto do meio e mede de novo. Glifo faltando: para cada caractere, comparar `font.getmask(ch).getbbox()`/bytes com os de `"\U0010FFFD"` (sempre ausente); se igual, aquele texto usa Noto Sans Bold e entra o aviso `"A fonte do estilo não tem algumas letras de “{texto}”: usei outra fonte."`. Palco: título pintado pela metade (amarelo/branco) com máscara. Capa: fundo = capa ampliada com `GaussianBlur(40)` e escurecida; capa girada −4° com sombra. Gravar com `quality=90`; se passar de 2 MB, regravar com qualidade menor.
- [ ] **Step 5:** mesmo comando → PASS. Abrir as 4 imagens geradas e comparar com o protótipo (olhar de verdade).
- [ ] **Step 6: Commit** `git add onemoresong/thumbnail.py tests/test_thumbnail.py assets/fonts/Monoton-Regular.ttf assets/fonts/LICENSE-monoton.txt` · `git commit -m "Publicar: thumbnail em 4 estilos (palco, capa, neon, faixa)"`

### Task 3: Estado da publicação ao lado do vídeo

**Files:**
- Create: `onemoresong/publish.py`
- Modify: `onemoresong/cache.py` (`_output_files`, `OUTPUT_SUFFIXES`), `onemoresong/web.py` (`post_job.task`, `summarize`)
- Test: `tests/test_publish.py`, `tests/test_cache.py`, `tests/test_web.py`

**Interfaces:**
- Consumes: `publish_text.*` (Task 1), `thumbnail.square_cover` (Task 2).
- Produces:
  - `@dataclass PublishState(video: str, song: str, artist: str, style: str = "palco", cover: str | None = None, title: str | None = None, description: str | None = None, tags: list[str] | None = None, youtube_id: str | None = None)`; `None` em title/description/tags = "texto padrão".
  - `state_path(video: Path) -> Path` (`<video sem .mp4>.publicar.json`), `thumb_path(video: Path) -> Path` (`.thumb.jpg`), `cover_path(video: Path, ext: str) -> Path` (`.capa.jpg`).
  - `create_state(video: Path, song: str, artist: str, audio: Path | None) -> PublishState` (tenta `extract_cover(audio, ...)`; grava o JSON).
  - `load_state(video: Path) -> PublishState` (`FileNotFoundError` se não houver), `save_state(state: PublishState, video: Path) -> None`.
  - `texts(state: PublishState) -> dict` → `{"title", "description", "tags", "title_default": bool, ...}` usando os padrões quando `None`.
  - `extract_cover(audio: Path, out: Path) -> Path | None`: `ffmpeg -i audio -an -frames:v 1 out`; `None` se o arquivo não tiver imagem ou o FFmpeg falhar.
  - `cache.PUBLISH_SUFFIXES = (".publicar.json", ".thumb.jpg", ".capa.jpg")`: `_output_files` passa a incluir arquivos cujo nome termina com um deles (limpeza e espaço usado contam esses arquivos).
  - `summarize(...)` ganha `"publish": result.video.name`.

- [ ] **Step 1: Testes que falham**

```python
def test_state_roundtrip_and_defaults(tmp_path):
    video = tmp_path / "Blood - karaoke.mp4"; video.write_bytes(b"x")
    st = create_state(video, "Blood", "Starbenders", audio=None)
    assert state_path(video).name == "Blood - karaoke.publicar.json" and st.cover is None
    t = texts(load_state(video))
    assert t["title"] == "Blood - Starbenders (Karaoke)" and t["title_default"]
    st.title = "Meu título"; save_state(st, video)
    assert texts(load_state(video))["title"] == "Meu título"

def test_extract_cover_without_image_returns_none(tmp_path): ...  # wav sem capa (needs_ffmpeg) -> None
```

Em `tests/test_cache.py`: `clear_output` apaga `X - karaoke.publicar.json`, `.thumb.jpg` e `.capa.jpg` e não apaga `outra.json`. Em `tests/test_web.py` (fixture `captured`): depois de um job, existe `output/<stem> - karaoke.publicar.json` com `song`/`artist` iguais a `options.title`/`options.artist`, e o resultado do job tem `"publish"`.

- [ ] **Step 2:** `.venv/Scripts/python.exe -m pytest tests/test_publish.py tests/test_cache.py tests/test_web.py -q` → FAIL.
- [ ] **Step 3: Implementar.** Em `post_job.task`, depois de `pipeline.run`: `publish.create_state(result.video, opts.title or "", opts.artist or "", source.mix)` dentro de `try` (falha aqui nunca derruba a geração; só registra). JSON com `ensure_ascii=False`, gravado via arquivo temporário + `replace`.
- [ ] **Step 4:** mesmo comando → PASS; suíte inteira sem regressões.
- [ ] **Step 5: Commit** `git commit -m "Publicar: estado salvo ao lado do video e capa do MP3"`

### Task 4: Rotas da etapa (thumbnail, capa, textos)

**Files:**
- Modify: `onemoresong/web.py` (rotas e docstring do módulo)
- Test: `tests/test_web.py`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces (todas com `{name}` = nome do `.mp4` em `output/`; nome fora de `output/`, com `/`, `..` ou sem estado → 404 `"Vídeo não encontrado."`):
  - `GET /api/publish/{name}` → `{"state": PublishState, "texts": texts(state), "thumb_url": str | None, "warnings": [...], "styles": THUMB_STYLES, "youtube": youtube.status()}`.
  - `POST /api/publish/{name}` body `{"song", "artist", "style", "title"?, "description"?, "tags"?}` (chave presente com `null` = voltar ao padrão) → valida (`title_error`, música/banda obrigatórias), salva, gera a thumbnail em `thumb_path`, responde como o GET. Erros → 400 em português.
  - `POST /api/publish/{name}/cover` multipart `file` (jpg/png/webp) → `square_cover` para `cover_path`, guarda no estado, responde como o GET.
  - `GET /api/output/{name}` passa a servir também nomes terminados em `.thumb.jpg` e `.capa.jpg`.
  - `thumb_url` inclui `?v=<mtime>` para o navegador não mostrar a imagem antiga.

- [ ] **Step 1: Testes que falham** (`captured` gera o vídeo; depois): GET responde 200 com `texts.title == "Blood - Starbenders (Karaoke)"`; POST `{"style": "neon", ...}` → `thumb_url` serve um JPEG 1280×720; POST `style="capa"` sem capa → 400 com "capa"; POST da capa (PNG) e depois `capa` → 200; POST com `title="x"*101` → 400; `GET /api/publish/..%2Fsegredo.mp4` e `GET /api/publish/nao-existe.mp4` → 404; POST com `"description": null` depois de editar → descrição volta ao padrão.
- [ ] **Step 2:** `pytest tests/test_web.py -q` → FAIL.
- [ ] **Step 3: Implementar.** A thumbnail é gerada fora do `Worker` com `run_in_threadpool` (rápida, sem GPU). `youtube.status()` vem da Task 5; até lá, usar um `status()` mínimo no próprio `youtube.py` que já devolve o formato final (`enabled=False`).
- [ ] **Step 4:** → PASS.
- [ ] **Step 5: Commit** `git commit -m "Publicar: rotas de thumbnail, capa e textos"`

### Task 5: Envio direto (desligado até a auditoria)

**Files:**
- Create: `onemoresong/youtube.py`
- Modify: `onemoresong/web.py`, `requirements.txt` (`google-api-python-client`, `google-auth-oauthlib`, `google-auth-httplib2` com as versões instaladas), `.gitignore` (já tem `credenciais/` e `client_secret*.json`; conferir)
- Test: `tests/test_youtube.py`, `tests/test_web.py`

**Interfaces:**
- Produces:
  - `CRED_DIR = PROJECT_ROOT / "credenciais"`, `SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]`, `CONNECT_TIMEOUT = 180`.
  - `find_client_secret(root: Path = PROJECT_ROOT) -> Path | None`.
  - `status() -> dict` → `{"audited": bool, "has_secret": bool, "connected": bool, "channel": str | None, "enabled": bool}` (`enabled = audited and has_secret`). `channel` não é buscado na rede: fica gravado no token na conexão.
  - `set_audited(value: bool) -> dict` (grava `credenciais/youtube.json`, devolve `status()`).
  - `connect(timeout: int = CONNECT_TIMEOUT) -> dict`: `InstalledAppFlow.from_client_secrets_file(...).run_local_server(port=0, open_browser=True, timeout_seconds=timeout)`; grava o token; levanta `RuntimeError("Não recebi a autorização do Google em 3 minutos. Tente de novo.")` no tempo esgotado.
  - `upload(video: Path, thumb: Path | None, title: str, description: str, tags: list[str], privacy: str, progress: Callable[[float], None]) -> UploadResult(video_id: str, thumb_ok: bool, thumb_error: str | None)`. `privacy` ∈ `("private", "unlisted", "public")`. Upload resumível (`MediaFileUpload(chunksize=8 * 1024 * 1024, resumable=True)`, laço `next_chunk()` alimentando `progress`). Depois `thumbnails().set`; erro só da thumbnail não desfaz o envio.
  - `friendly_error(e: Exception) -> str`: `quotaExceeded`/`uploadLimitExceeded` → "A cota diária do YouTube acabou. Tente amanhã."; erro da thumbnail por canal não verificado → "O YouTube recusou a thumbnail: verifique o canal em youtube.com/verify e suba a thumbnail à mão."; `invalid_grant`/401 → apaga o token e pede "Conecte ao YouTube de novo."; sem rede → "Sem conexão com o YouTube."
  - `_service()` constrói o cliente (imports do Google aqui dentro). Testes trocam `youtube._service` por um falso.
  - Rotas: `GET /api/youtube` → `status()`; `POST /api/youtube/settings {"audited": bool}`; `POST /api/youtube/connect` (`run_in_threadpool(connect)`, fora do `Worker`); `POST /api/publish/{name}/upload {"privacy"}` → job `kind="upload"` no `Worker` (progresso igual ao da geração), 409 se `status()["enabled"]` for falso ou não conectado, e 409 `"Este vídeo já foi enviado..."` se `state.youtube_id` existir e o body não tiver `"again": true`. No fim, grava `youtube_id` no estado e devolve `{"video_id", "url": "https://youtu.be/<id>", "studio_url": "https://studio.youtube.com/video/<id>/edit", "thumb_ok", "thumb_error"}`.

- [ ] **Step 1:** Instalar no `.venv`: `uv pip install --python .venv/Scripts/python.exe google-api-python-client google-auth-oauthlib google-auth-httplib2`; acrescentar as versões instaladas ao `requirements.txt`.
- [ ] **Step 2: Testes que falham** (`tests/test_youtube.py`, sem rede, `CRED_DIR` monkeypatchado para `tmp_path`): `find_client_secret` acha na raiz e prefere `credenciais/`; `status()` sem nada → tudo falso; `set_audited(True)` + segredo → `enabled`; `upload` com serviço falso (2 pedaços) chama `progress` crescente e devolve o id; serviço falso cuja thumbnail levanta `HttpError` 403 → `thumb_ok=False` e mensagem de verificar o canal; `friendly_error` para cota. Em `test_web.py`: upload com envio desligado → 409; com `youtube.upload` trocado → job termina, estado ganha `youtube_id`; segundo envio sem `again` → 409.
- [ ] **Step 3:** `pytest tests/test_youtube.py tests/test_web.py -q` → FAIL.
- [ ] **Step 4: Implementar.**
- [ ] **Step 5:** → PASS; suíte inteira; e no Docker (sem as libs do Google) também passa.
- [ ] **Step 6: Commit** `git add onemoresong/youtube.py onemoresong/web.py requirements.txt tests/test_youtube.py tests/test_web.py` · `git commit -m "Publicar: envio direto ao YouTube, desligado ate a auditoria"`

### Task 6: Tela Publicar no frontend + documentação

**Files:**
- Modify: `frontend/index.html` (seção `#view-publicar`, link para `publish.css`), `frontend/app.js` (`ORDER`, `STEP_LABELS`, `steps()`, `blockedBy`, `renderStepper`, `renderStepNav`, botão "Publicar" na tela Vídeo, `HELP.publicar`), README.md, PlanoTecnico.md, CLAUDE.md
- Create: `frontend/publish.css`
- Test: e2e com Playwright contra `devserver2.py` (scratchpad `e2e/e2e8.py`)

**Interfaces:**
- Consumes: rotas das Tasks 4 e 5; `S.job.result.publish` (nome do vídeo).
- Produces: view `publicar` depois de `video` em `ORDER` e em `steps()`; alcançável só com `S.job?.state === 'done'`. `S.publish = { name, state, texts, thumb_url, warnings, youtube }`.

Tela (padrão visual das outras etapas, colunas como na Visual: controles à esquerda, prévia à direita):
1. **Prévia da thumbnail** = a imagem `thumb_url` (não imitação), com a miniatura de 168 px ao lado e os avisos.
2. **Estilo:** 4 botões (Palco, Capa, Letreiro neon, Faixa amarela); Capa desabilitada com o motivo enquanto não houver capa; campo de envio da capa (jpg/png/webp). Último estilo lembrado em `localStorage` `ak-thumb-style`.
3. **Música** e **Banda** (obrigatórios; vazios ficam destacados). Mudanças regeneram a thumbnail com espera de 400 ms.
4. **Título** (contador x/100), **Descrição** (textarea), **Tags**: cada um com botão **Copiar** e, quando editado, **Voltar ao padrão** (manda `null`).
5. **Subir à mão:** Baixar thumbnail, Baixar vídeo, **Abrir o YouTube** (`https://www.youtube.com/upload`, nova aba).
6. **Envio direto:** desligado → uma frase ("O Google só libera o envio direto depois de aprovar a auditoria do projeto. Até lá, suba à mão; vídeos enviados pela API ficariam travados como privados.") e a caixa "O projeto já foi aprovado na auditoria" (`POST /api/youtube/settings`). Ligado → "Conectar ao YouTube" (mostra o canal quando conectado), privacidade (Privado/Não listado/Público, padrão Privado), **Enviar**, barra de progresso, resultado com os links e o aviso de thumbnail, se houver; confirmação antes de um segundo envio.

- [ ] **Step 1:** Implementar a tela.
- [ ] **Step 2:** Escrever `e2e8.py`: gera um vídeo pelo fluxo (como `e2e6.py`), clica em Publicar; confere que a thumbnail aparece (img carregada, 1280×720), que trocar para Neon troca a imagem, que Capa está desabilitada, que o título é `"... (Karaoke)"`, que Copiar põe o texto na área de transferência, que editar o título mostra "Voltar ao padrão" e que o envio direto aparece desligado com a frase; recarregar a página e voltar a Publicar mantém o estilo e o título editado; nenhum erro no console. Screenshots em `shots8/`.
- [ ] **Step 3:** Rodar `devserver2.py` (com o FFmpeg no PATH) e `e2e8.py` → "RESUMO: tudo certo"; olhar os screenshots.
- [ ] **Step 4:** Docs: README (seção "Publicar no YouTube": subir à mão, configurar o Google passo a passo como combinado, a trava de privado e a auditoria, onde pôr a credencial), PlanoTecnico (decisões da spec e por que o envio direto fica desligado), CLAUDE.md (etapa nova, módulos `publish_text`/`thumbnail`/`publish`/`youtube`, `credenciais/`).
- [ ] **Step 5:** Suíte inteira (Windows: só as 9 falhas de ambiente conhecidas; Docker: tudo passa).
- [ ] **Step 6: Commit** `git commit -m "Publicar: etapa na interface e documentacao"`
