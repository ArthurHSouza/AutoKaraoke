"""Envio direto ao YouTube (YouTube Data API v3).

Fica desligado até o projeto do Google passar pela auditoria do YouTube: vídeos enviados pela API
por um projeto não verificado ficam travados como privados para sempre. Até lá, a etapa Publicar
serve para subir à mão.

Arquivos (pasta credenciais/, fora do Git):
  client_secret*.json   credencial "App para computador" baixada do Google Cloud
                        (também é procurada na raiz do projeto)
  token.json            autorização da conta do canal (renovada sozinha; vence em 7 dias no modo Teste)
  youtube.json          {"auditado": true} quando o projeto foi aprovado
"""

from __future__ import annotations

import json
from pathlib import Path

from .cache import PROJECT_ROOT

CRED_DIR = PROJECT_ROOT / "credenciais"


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
    """Situação do envio direto, para a interface."""
    audited = bool(_settings().get("auditado"))
    has_secret = find_client_secret(PROJECT_ROOT) is not None
    return {"audited": audited, "has_secret": has_secret, "connected": False, "channel": None,
            "enabled": audited and has_secret}
