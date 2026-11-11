"""Envio direto ao YouTube (YouTube Data API v3).

Fica desligado até o projeto do Google passar pela auditoria do YouTube: vídeos enviados pela API
por um projeto não verificado ficam travados como privados para sempre. Até lá, a etapa Publicar
serve para subir à mão.

Arquivos (pasta credenciais/, fora do Git):
  client_secret*.json   credencial "App para computador" baixada do Google Cloud
                        (também é procurada na raiz do projeto)
  token.json            autorização da conta do canal (renovada sozinha; vence em 7 dias no modo Teste)
  youtube.json          {"auditado": true} quando o projeto foi aprovado

As bibliotecas do Google só são importadas dentro das funções que falam com ele: o resto do
programa (e os testes) funciona sem elas.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .cache import PROJECT_ROOT

CRED_DIR = PROJECT_ROOT / "credenciais"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CONNECT_TIMEOUT = 180                       # segundos esperando a autorização no navegador
PRIVACY = ("private", "unlisted", "public")
CHUNK = 8 * 1024 * 1024                     # pedaços do envio (8 MB)
CATEGORY_MUSIC = "10"

QUOTA_MSG = "A cota diária do YouTube acabou. Tente amanhã."
RECONNECT_MSG = "A autorização do YouTube venceu. Conecte ao YouTube de novo e envie outra vez."
OFFLINE_MSG = "Sem conexão com o YouTube. Confira a internet e tente de novo."


@dataclass
class UploadResult:
    video_id: str
    thumb_ok: bool
    thumb_error: str | None


def _token_path() -> Path:
    return CRED_DIR / "token.json"


def find_client_secret(root: Path | None = None) -> Path | None:
    """A credencial do Google: primeiro em credenciais/, depois na raiz do projeto."""
    root = root or PROJECT_ROOT
    for folder in (CRED_DIR, root):
        found = sorted(folder.glob("client_secret*.json")) if folder.is_dir() else []
        if found:
            return found[0]
    return None


def _settings() -> dict:
    try:
        return json.loads((CRED_DIR / "youtube.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def status() -> dict:
    """Situação do envio direto, para a interface (sem acessar a rede)."""
    audited = bool(_settings().get("auditado"))
    has_secret = find_client_secret() is not None
    return {"audited": audited, "has_secret": has_secret, "connected": _token_path().is_file(),
            "enabled": audited and has_secret}


def set_audited(value: bool) -> dict:
    """Liga (ou desliga) o envio direto: o usuário diz que o projeto passou pela auditoria."""
    CRED_DIR.mkdir(parents=True, exist_ok=True)
    data = _settings()
    data["auditado"] = bool(value)
    (CRED_DIR / "youtube.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return status()


def connect(timeout: int = CONNECT_TIMEOUT) -> dict:
    """Abre o navegador para o usuário autorizar a conta do canal e guarda o token."""
    secret = find_client_secret()
    if secret is None:
        raise RuntimeError("Não achei a credencial do Google (client_secret*.json). Coloque o arquivo na "
                           "pasta credenciais/ do projeto.")
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
    try:
        creds = flow.run_local_server(
            port=0, open_browser=True, timeout_seconds=timeout, authorization_prompt_message="",
            success_message="Pronto! Pode fechar esta aba e voltar ao One More Song.")
    except AttributeError:   # tempo esgotado: a biblioteca não recebe a resposta e falha assim
        creds = None
    except Exception as e:  # noqa: BLE001  (autorização negada, porta ocupada...)
        raise RuntimeError(f"Não consegui conectar ao YouTube: {e}") from None
    if creds is None:
        raise RuntimeError("Não recebi a autorização do Google em 3 minutos. Tente de novo.")
    CRED_DIR.mkdir(parents=True, exist_ok=True)
    _token_path().write_text(creds.to_json(), encoding="utf-8")
    return status()


def _credentials():
    """Credenciais do token salvo, renovadas se preciso (RuntimeError se não há ou venceram)."""
    if not _token_path().is_file():
        raise RuntimeError("Conecte ao YouTube antes de enviar.")
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    creds = Credentials.from_authorized_user_file(str(_token_path()), SCOPES)
    if not creds.valid:
        try:
            creds.refresh(Request())
        except RefreshError:
            _token_path().unlink(missing_ok=True)
            raise RuntimeError(RECONNECT_MSG) from None
        _token_path().write_text(creds.to_json(), encoding="utf-8")
    return creds


def _service():
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=_credentials(), cache_discovery=False)


def _media(path: Path, mimetype: str, resumable: bool):
    from googleapiclient.http import MediaFileUpload
    return MediaFileUpload(str(path), mimetype=mimetype, chunksize=CHUNK if resumable else -1, resumable=resumable)


def _reason(e: Exception) -> str:
    content = getattr(e, "content", b"")
    if isinstance(content, bytes):
        content = content.decode("utf-8", "replace")
    return f"{content} {e}"


def friendly_error(e: Exception) -> str:
    """Mensagem em português para um erro do envio."""
    text = _reason(e)
    status_code = getattr(getattr(e, "resp", None), "status", None)
    if "quotaExceeded" in text or "uploadLimitExceeded" in text or "dailyLimitExceeded" in text:
        return QUOTA_MSG
    if status_code == 401 or "invalid_grant" in text or type(e).__name__ == "RefreshError":
        _token_path().unlink(missing_ok=True)
        return RECONNECT_MSG
    if isinstance(e, (ConnectionError, TimeoutError)) or type(e).__name__ in ("ServerNotFoundError", "TransportError"):
        return OFFLINE_MSG
    if isinstance(e, RuntimeError):
        return str(e)
    return f"O YouTube recusou o envio: {e}"


def upload(video: Path, thumb: Path | None, title: str, description: str, tags: list[str], privacy: str,
           progress: Callable[[float], None]) -> UploadResult:
    """Envia o vídeo (em pedaços, com progresso) e depois a thumbnail. Erro só da thumbnail não
    desfaz o envio: volta em thumb_ok/thumb_error."""
    if privacy not in PRIVACY:
        raise ValueError(f"Privacidade desconhecida: {privacy}.")
    service = _service()
    body = {
        "snippet": {"title": title, "description": description, "tags": tags, "categoryId": CATEGORY_MUSIC,
                    "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    request = service.videos().insert(part="snippet,status", body=body,
                                      media_body=_media(video, "video/mp4", True))
    response = None
    while response is None:
        chunk, response = request.next_chunk()
        if chunk is not None:
            progress(min(0.99, float(chunk.progress())))
    progress(1.0)
    video_id = response["id"]
    if thumb is None or not Path(thumb).is_file():
        return UploadResult(video_id, False, "Não havia thumbnail para enviar.")
    try:
        service.thumbnails().set(videoId=video_id, media_body=_media(thumb, "image/jpeg", False)).execute()
    except Exception as e:  # noqa: BLE001
        return UploadResult(video_id, False, thumb_error(e))
    return UploadResult(video_id, True, None)


def thumb_error(e: Exception) -> str:
    """Mensagem para quando o vídeo subiu e só a thumbnail falhou: nunca sugere enviar o vídeo de novo
    (criaria outro vídeo no canal) e não apaga a autorização."""
    text = _reason(e)
    status_code = getattr(getattr(e, "resp", None), "status", None)
    if "quotaExceeded" in text or "dailyLimitExceeded" in text:
        reason = "a cota diária do YouTube acabou"
    elif status_code == 403:
        reason = "o canal ainda não pode usar thumbnails personalizadas (verifique em youtube.com/verify; pode levar até 24 h)"
    elif status_code == 401 or "invalid_grant" in text:
        reason = "a autorização do YouTube venceu no meio do envio"
    else:
        reason = f"o YouTube respondeu: {e}"
    return f"O vídeo foi enviado, mas a thumbnail não: {reason}. Suba a thumbnail à mão no Studio."
