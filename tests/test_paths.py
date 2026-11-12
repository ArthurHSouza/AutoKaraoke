"""Pastas do programa (onemoresong/paths.py) e o registro de erros (onemoresong/log.py)."""
import os
import subprocess
import sys

from onemoresong import paths


def test_data_dir_can_live_outside_the_project(tmp_path):
    """ONEMORESONG_DATA_DIR leva modelos, cache, vídeos e credenciais para outra pasta; o resto fica."""
    code = ("from onemoresong import paths; "
            "print(paths.MODELS_DIR, paths.CACHE_DIR, paths.OUTPUT_DIR, paths.CRED_DIR, paths.FONT_DIR, sep='|')")
    env = {**os.environ, "ONEMORESONG_DATA_DIR": str(tmp_path / "dados")}
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True,
                         cwd=paths.PROJECT_ROOT).stdout.strip().split("|")
    data = str((tmp_path / "dados").resolve())
    assert all(p.startswith(data) for p in out[:4]), out
    assert out[4] == str(paths.FONT_DIR)


def test_tests_never_touch_the_real_folders():
    # o conftest aponta as pastas de dados para uma pasta temporária
    assert paths.PROJECT_ROOT not in paths.OUTPUT_DIR.parents
    assert paths.CRED_DIR.parent == paths.DATA_DIR


def test_unexpected_job_errors_are_logged_with_traceback(caplog):
    from onemoresong.web.jobs import Worker

    def broken(job):
        raise KeyError("x")

    worker = Worker()
    with caplog.at_level("ERROR", logger="onemoresong"):
        job = worker.wait(worker.submit("generate", broken), timeout=5)
    assert job.state == "error" and "Erro inesperado" in job.error
    assert any(r.exc_info for r in caplog.records)   # o traceback vai para o log


def test_worker_forgets_old_finished_jobs():
    from onemoresong.web import jobs

    worker = jobs.Worker()
    first = [worker.submit("clear", lambda job: {}) for _ in range(jobs.KEEP_FINISHED + 5)]
    for job in first:
        worker.wait(job, timeout=5)
    worker.wait(worker.submit("clear", lambda job: {}), timeout=5)
    assert len(worker.jobs) <= jobs.KEEP_FINISHED + 1
    assert first[0].id not in worker.jobs and first[-1].id in worker.jobs
