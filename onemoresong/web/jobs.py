"""Fila de trabalhos: uma geração (ou limpeza, ou envio) por vez, porque a GPU é uma só."""

from __future__ import annotations

import queue
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Callable

from ..log import logger

KEEP_FINISHED = 50          # trabalhos terminados guardados (para a interface consultar o resultado)


@dataclass
class Job:
    id: str
    kind: str                 # "generate", "clear" ou "upload"
    state: str = "queued"     # queued | running | done | error
    progress: float = 0.0
    label: str = "Na fila"
    result: dict | None = None
    error: str | None = None
    created: float = field(default_factory=time.time)
    started: float | None = None
    finished: float | None = None

    def public(self, position: int = 0) -> dict:
        data = asdict(self)
        data["queue_position"] = position
        return data

    @property
    def active(self) -> bool:
        return self.state in ("queued", "running")


class Worker:
    """Executa os trabalhos em ordem, um de cada vez, numa thread separada."""

    def __init__(self):
        self.jobs: dict[str, Job] = {}            # em ordem de chegada
        self._done: dict[str, threading.Event] = {}
        self._pending: queue.Queue[tuple[Job, Callable[[Job], dict]]] = queue.Queue()
        self._lock = threading.Lock()
        threading.Thread(target=self._loop, name="onemoresong-worker", daemon=True).start()

    def submit(self, kind: str, task: Callable[[Job], dict]) -> Job:
        job = Job(uuid.uuid4().hex, kind)
        with self._lock:
            self._prune()
            self.jobs[job.id] = job
            self._done[job.id] = threading.Event()
        self._pending.put((job, task))
        return job

    def _prune(self) -> None:
        """Esquece os trabalhos terminados mais antigos (a lista não cresce sem limite)."""
        finished = [j for j in self.jobs.values() if not j.active]
        for job in finished[: max(0, len(finished) - KEEP_FINISHED)]:
            del self.jobs[job.id]
            self._done.pop(job.id, None)

    def position(self, job: Job) -> int:
        """Quantos trabalhos estão na frente (0 = é a vez dele)."""
        with self._lock:
            ahead = 0
            for other in self.jobs.values():
                if other.id == job.id:
                    return ahead
                ahead += other.active
        return 0

    def get(self, job_id: str) -> Job:
        job = self.jobs.get(job_id)
        if job is None:
            raise KeyError(job_id)
        return job

    def active(self) -> Job | None:
        """A geração mais recente que ainda não terminou (para a interface retomar depois de recarregar)."""
        with self._lock:
            for job in reversed(self.jobs.values()):
                if job.kind == "generate" and job.active:
                    return job
        return None

    def wait(self, job: Job, timeout: float | None = None) -> Job:
        event = self._done.get(job.id)
        if event is not None:
            event.wait(timeout)
        return job

    def _loop(self) -> None:
        while True:
            job, task = self._pending.get()
            job.state, job.started, job.label = "running", time.time(), "Começando"
            try:
                job.result = task(job)
                job.state, job.progress, job.label = "done", 1.0, "Pronto"
            except (ValueError, RuntimeError) as e:
                logger.warning("Trabalho %s (%s) falhou: %s", job.id, job.kind, e)
                job.state, job.error = "error", str(e)
            except Exception as e:  # erro inesperado: registra o traceback e mostra a mensagem em vez de travar a fila
                logger.exception("Erro inesperado no trabalho %s (%s)", job.id, job.kind)
                job.state, job.error = "error", f"Erro inesperado: {e}"
            finally:
                job.finished = time.time()
                event = self._done.get(job.id)
                if event is not None:
                    event.set()
