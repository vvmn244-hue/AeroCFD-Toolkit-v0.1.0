"""Isentropic relations for a calorically perfect gas."""

from dataclasses import dataclass
from math import exp, log, log1p

from ._checks import finite


@dataclass(frozen=True)
class Ratios:
    temperature: float
    pressure: float
    density: float


def _check(mach: float, gamma: float) -> None:
    if not 1 < finite("gamma", gamma) <= 2:
        raise ValueError("gamma must be in (1, 2]")
    if not 0 <= finite("Mach number", mach) <= 50:
        raise ValueError("Mach number must be in [0, 50]")


def isentropic(mach: float, gamma: float = 1.4) -> Ratios:
    """Return static-to-total temperature, pressure and density ratios."""
    _check(mach, gamma)
    log_t = -log1p((gamma - 1) * mach**2 / 2)
    return Ratios(exp(log_t), exp(log_t * gamma / (gamma - 1)),
                  exp(log_t / (gamma - 1)))


def _log_area(mach: float, gamma: float) -> float:
    # Form the base as 1 + delta for accuracy near the sonic point.
    delta = (gamma - 1) / (gamma + 1) * (mach - 1) * (mach + 1)
    return (gamma + 1) / (2 * (gamma - 1)) * log1p(delta) - log(mach)


def area_ratio(mach: float, gamma: float = 1.4) -> float:
    """Return local area divided by sonic area, A/A*."""
    _check(mach, gamma)
    if mach < 1e-10:
        raise ValueError("area relation requires Mach >= 1e-10")
    return exp(_log_area(mach, gamma))


def mach_from_area(ratio: float, branch: str, gamma: float = 1.4) -> float:
    """Invert A/A* by bisection on one explicitly selected branch."""
    _check(1.0, gamma)
    if branch not in ("subsonic", "supersonic"):
        raise ValueError("choose 'subsonic' or 'supersonic'")
    if finite("area ratio", ratio) < 1:
        raise ValueError("A/A* must be at least 1")
    if ratio == 1:
        return 1.0
    increasing = branch == "supersonic"
    lo, hi = (1.0, 50.0) if increasing else (1e-10, 1.0)
    target = log(ratio)
    if target > _log_area(hi if increasing else lo, gamma) + 1e-14:
        raise ValueError("the requested root lies outside the supported Mach range")
    for _ in range(100):
        mid = (lo + hi) / 2
        if mid in (lo, hi):
            break
        if (_log_area(mid, gamma) < target) == increasing:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2
