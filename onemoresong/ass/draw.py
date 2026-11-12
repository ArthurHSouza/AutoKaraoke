"""Desenho vetorial do ASS (\\p3: coordenadas em quartos de pixel) e cores nas tags.

Os desenhos usam só coordenadas >= 0: o libass alinha o desenho a partir do ponto (0, 0), então
partes negativas deslocam a figura em relação ao \\pos.
"""

from __future__ import annotations

from ..config import hex_to_ass


def color_tag(hex_color: str) -> str:
    """Cor para tags (\\1c...): '#RRGGBB' -> '&HBBGGRR&'."""
    return "&H" + hex_to_ass(hex_color)[4:] + "&"


def ms(seconds: float) -> int:
    return round(seconds * 1000)


def num(value: float) -> str:
    """Número curto para tags do ASS (sem zeros sobrando)."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def rect(x: float, y: float, w: float, h: float, scale: int = 4) -> str:
    k = scale
    a, b, c, d = round(x * k), round(y * k), round((x + w) * k), round((y + h) * k)
    return f"m {a} {b} l {c} {b} {c} {d} {a} {d}"


def round_rect(x: float, y: float, w: float, h: float, r: float, reverse: bool = False) -> str:
    """Retângulo de cantos arredondados. reverse=True inverte o sentido (vira furo)."""
    k, c = 4, 0.4477  # c: distância do ponto de controle de um quarto de círculo (1 - 0,5523)
    r = min(r, w / 2, h / 2)
    P = lambda px, py: f"{round(px * k)} {round(py * k)}"
    pts = [  # sentido horário, começando no topo esquerdo depois do canto
        ("m", P(x + r, y)), ("l", P(x + w - r, y)),
        ("b", f"{P(x + w - r * c, y)} {P(x + w, y + r * c)} {P(x + w, y + r)}"),
        ("l", P(x + w, y + h - r)),
        ("b", f"{P(x + w, y + h - r * c)} {P(x + w - r * c, y + h)} {P(x + w - r, y + h)}"),
        ("l", P(x + r, y + h)),
        ("b", f"{P(x + r * c, y + h)} {P(x, y + h - r * c)} {P(x, y + h - r)}"),
        ("l", P(x, y + r)),
        ("b", f"{P(x, y + r * c)} {P(x + r * c, y)} {P(x + r, y)}"),
    ]
    if not reverse:
        return " ".join(f"{cmd} {p}" for cmd, p in pts)
    # mesmo contorno no sentido anti-horário
    return (f"m {P(x + r, y)} b {P(x + r * c, y)} {P(x, y + r * c)} {P(x, y + r)} l {P(x, y + h - r)} "
            f"b {P(x, y + h - r * c)} {P(x + r * c, y + h)} {P(x + r, y + h)} l {P(x + w - r, y + h)} "
            f"b {P(x + w - r * c, y + h)} {P(x + w, y + h - r * c)} {P(x + w, y + h - r)} l {P(x + w, y + r)} "
            f"b {P(x + w, y + r * c)} {P(x + w - r * c, y)} {P(x + w - r, y)} l {P(x + r, y)}")


def circle(cx: float, cy: float, r: float) -> str:
    return round_rect(cx - r, cy - r, 2 * r, 2 * r, r)


def note(size: float, beamed: bool) -> str:
    """Nota musical (colcheia ou duas colcheias ligadas) com `size` px de altura."""
    s = size
    head = lambda cx: round_rect(cx - 0.22 * s, 0.70 * s, 0.44 * s, 0.30 * s, 0.15 * s)
    stem = lambda x: rect(x, 0.05 * s, 0.07 * s, 0.80 * s)
    if beamed:
        return " ".join([head(0.22 * s), head(0.92 * s), stem(0.37 * s), stem(1.07 * s), rect(0.37 * s, 0.05 * s, 0.77 * s, 0.14 * s)])
    k = 4
    P = lambda px, py: f"{round(px * s * k)} {round(py * s * k)}"
    flag = f"m {P(0.44, 0.05)} b {P(0.62, 0.15)} {P(0.78, 0.28)} {P(0.70, 0.55)} b {P(0.68, 0.40)} {P(0.58, 0.30)} {P(0.44, 0.30)}"
    return " ".join([head(0.22 * s), stem(0.37 * s), flag])


def draw(x: float, y: float, drawing: str, color: str, an: int = 5, extra: str = "") -> str:
    """Texto de um evento que desenha `drawing` em (x, y) na cor `color`."""
    return f"{{\\an{an}\\pos({round(x)},{round(y)})\\bord0\\shad0\\1c{color_tag(color)}{extra}\\p3}}{drawing}{{\\p0}}"
