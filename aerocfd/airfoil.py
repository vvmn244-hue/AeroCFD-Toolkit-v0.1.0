"""Four-digit NACA coordinates in trailing-edge to trailing-edge order."""

import csv
from math import atan, cos, pi, sin, sqrt
from pathlib import Path

from ._checks import positive

Point = tuple[float, float]


def _mean_line(x: float, m: float, p: float) -> Point:
    """Return camber and its slope at x/c."""
    if m == 0:
        return 0.0, 0.0
    scale = m / (p if x <= p else 1 - p) ** 2
    return m - scale * (x - p) ** 2, 2 * scale * (p - x)


def naca4(code: str, *, panels: int = 100, chord: float = 1.0,
          closed: bool = True) -> list[Point]:
    """Generate 2 * panels + 1 points with cosine spacing on the chord.

    Keep leading zeros in the string code. Set closed=False for the
    original finite trailing-edge thickness.
    """
    if not isinstance(code, str) or len(code) != 4 or not code.isascii() or not code.isdigit():
        raise ValueError("use a four-digit NACA code such as '0012' or '2412'")
    m, p, t = int(code[0]) / 100, int(code[1]) / 10, int(code[2:]) / 100
    if t == 0 or (m == 0) != (p == 0):
        raise ValueError("use 00xx for symmetric profiles or two nonzero camber digits, with xx > 0")
    if type(panels) is not int or panels < 2:
        raise ValueError("panels must be an integer >= 2 per side")
    chord = positive("chord", chord)
    a4 = -0.1036 if closed else -0.1015
    upper, lower = [], []
    for i in range(panels + 1):
        x = (1 - cos(pi * i / panels)) / 2
        y, slope = _mean_line(x, m, p)
        theta = atan(slope)
        h = 5 * t * (0.2969 * sqrt(x) - 0.1260 * x - 0.3516 * x**2
                     + 0.2843 * x**3 + a4 * x**4)
        if i == 0 or (i == panels and closed):
            h = y = 0.0
        dx, dy = h * sin(theta), h * cos(theta)
        upper.append((chord * (x - dx), chord * (y + dy)))
        lower.append((chord * (x + dx), chord * (y - dy)))
    return upper[::-1] + lower[1:]


def write_airfoil(path: str | Path, points: list[Point]) -> None:
    """Write an x,y CSV using the same units as the input chord."""
    with open(path, "w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("x", "y"))
        writer.writerows(points)
