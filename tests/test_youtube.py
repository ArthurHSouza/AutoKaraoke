"""Envio direto ao YouTube (onemoresong/publish/youtube.py). Sem rede: o serviço do Google é trocado por um falso."""
import pytest

from onemoresong import paths
from onemoresong.publish import youtube


@pytest.fixture
def creds_dir():
    """Pasta acima de credenciais/ (o conftest já a aponta para uma pasta temporária)."""
    return paths.CRED_DIR.parent


class FakeHttpError(Exception):
    def __init__(self, status, reason):
        super().__init__(f"HttpError {status}: {reason}")
        self.resp = type("Resp", (), {"status": status})()
        self.content = f'{{"error": {{"errors": [{{"reason": "{reason}"}}]}}}}'.encode()


class FakeInsert:
    def __init__(self, chunks=2):
        self.left = chunks
        self.calls = 0

    def next_chunk(self):
        self.calls += 1
        self.left -= 1
        if self.left > 0:
            return type("S", (), {"progress": lambda s: 0.5})(), None
        return None, {"id": "abc123"}


class FakeService:
    def __init__(self, thumb_error=None):
        self.insert_req, self.thumb_error, self.body, self.thumb_for = FakeInsert(), thumb_error, None, None

    def videos(self):
        svc = self

        class V:
            def insert(self, part, body, media_body):
                svc.body = body
                return svc.insert_req
        return V()

    def thumbnails(self):
        svc = self

        class T:
            def set(self, videoId, media_body):
                svc.thumb_for = videoId

                class R:
                    def execute(self):
                        if svc.thumb_error:
                            raise svc.thumb_error
                        return {}
                return R()
        return T()


def _fake(monkeypatch, service):
    monkeypatch.setattr(youtube, "_service", lambda: service)
    monkeypatch.setattr(youtube, "_media", lambda path, mimetype, resumable: (str(path), mimetype, resumable))


def test_find_client_secret_looks_in_credenciais(creds_dir):
    assert youtube.find_client_secret() is None
    creds_dir.mkdir(parents=True, exist_ok=True)
    (creds_dir / "client_secret_raiz.json").write_text("{}")
    assert youtube.find_client_secret() is None          # fora de credenciais/ não vale
    (creds_dir / "credenciais").mkdir()
    (creds_dir / "credenciais" / "client_secret_pasta.json").write_text("{}")
    assert youtube.find_client_secret().name == "client_secret_pasta.json"


def test_status_needs_audit_and_secret(creds_dir):
    assert youtube.status() == {"audited": False, "has_secret": False, "connected": False, "enabled": False}
    (creds_dir / "credenciais").mkdir(parents=True)
    (creds_dir / "credenciais" / "client_secret_x.json").write_text("{}")
    assert youtube.status()["enabled"] is False
    assert youtube.set_audited(True)["enabled"] is True
    assert youtube.set_audited(False)["enabled"] is False


def test_upload_reports_progress_and_sends_thumbnail(creds_dir, monkeypatch, tmp_path):
    service = FakeService()
    _fake(monkeypatch, service)
    seen = []
    video, thumb = tmp_path / "v.mp4", tmp_path / "t.jpg"
    video.write_bytes(b"v"); thumb.write_bytes(b"t")
    r = youtube.upload(video, thumb, "Blood - Starbenders (Karaoke)", "desc", ["blood karaoke"], "private", seen.append)
    assert r == youtube.UploadResult("abc123", True, None)
    assert seen == sorted(seen) and seen[-1] == 1.0
    assert service.body["snippet"]["categoryId"] == "10" and service.body["snippet"]["defaultLanguage"] == "pt-BR"
    assert service.body["status"] == {"privacyStatus": "private", "selfDeclaredMadeForKids": False}
    assert service.thumb_for == "abc123"


def test_rejected_thumbnail_keeps_the_video(creds_dir, monkeypatch, tmp_path):
    _fake(monkeypatch, FakeService(thumb_error=FakeHttpError(403, "forbidden")))
    video, thumb = tmp_path / "v.mp4", tmp_path / "t.jpg"
    video.write_bytes(b"v"); thumb.write_bytes(b"t")
    r = youtube.upload(video, thumb, "T", "d", [], "public", lambda f: None)
    assert r.video_id == "abc123" and r.thumb_ok is False and "youtube.com/verify" in r.thumb_error


def test_upload_rejects_unknown_privacy(creds_dir, tmp_path):
    with pytest.raises(ValueError):
        youtube.upload(tmp_path / "v.mp4", None, "T", "d", [], "secreto", lambda f: None)


def test_friendly_errors(creds_dir):
    assert "cota" in youtube.friendly_error(FakeHttpError(403, "quotaExceeded"))
    assert "cota" in youtube.friendly_error(FakeHttpError(400, "uploadLimitExceeded"))
    (creds_dir / "credenciais").mkdir(parents=True)
    token = creds_dir / "credenciais" / "token.json"
    token.write_text("{}")
    assert "Conecte" in youtube.friendly_error(FakeHttpError(401, "authError"))
    assert not token.exists()                  # autorização vencida: pede de novo
    assert "conexão" in youtube.friendly_error(ConnectionError("sem rede"))


@pytest.mark.parametrize("error", [FakeHttpError(401, "authError"), FakeHttpError(403, "quotaExceeded"),
                                   FakeHttpError(500, "backendError")])
def test_thumbnail_errors_never_suggest_sending_again(creds_dir, monkeypatch, tmp_path, error):
    _fake(monkeypatch, FakeService(thumb_error=error))
    (creds_dir / "credenciais").mkdir(parents=True)
    token = creds_dir / "credenciais" / "token.json"
    token.write_text("{}")
    video, thumb = tmp_path / "v.mp4", tmp_path / "t.jpg"
    video.write_bytes(b"v"); thumb.write_bytes(b"t")
    r = youtube.upload(video, thumb, "T", "d", [], "private", lambda f: None)
    assert r.video_id == "abc123" and not r.thumb_ok
    assert r.thumb_error.startswith("O vídeo foi enviado, mas a thumbnail não")
    assert "envie outra vez" not in r.thumb_error and "Studio" in r.thumb_error
    assert token.exists()                      # o vídeo subiu: a autorização não é apagada por causa da thumbnail
