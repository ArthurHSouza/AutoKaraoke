"""Estruturas de dados da letra sincronizada (palavras e linhas com tempo)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Word:
    text: str
    start: float
    end: float
    score: float | None = None  # confiança 0–1 (None quando não se aplica)


@dataclass
class Line:
    words: list[Word] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    @property
    def start(self) -> float:
        return self.words[0].start

    @property
    def end(self) -> float:
        return self.words[-1].end

    @property
    def score(self) -> float | None:
        scores = [w.score for w in self.words if w.score is not None]
        return sum(scores) / len(scores) if scores else None


def format_time(seconds: float) -> str:
    """83.5 -> '1:23.50'."""
    minutes, rest = divmod(seconds, 60)
    return f"{int(minutes)}:{rest:05.2f}"


def lines_to_json(lines: list[Line]) -> list[list[dict]]:
    return [[asdict(w) for w in line.words] for line in lines]


def lines_from_json(data: list[list[dict]]) -> list[Line]:
    return [Line([Word(**w) for w in words]) for words in data]
