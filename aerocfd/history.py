"""Time-weighted statistics of a CFD force history with irregular sampling."""

import csv
from dataclasses import dataclass
from math import fsum, sqrt
from pathlib import Path

from ._checks import finite
from .forces import coefficients


@dataclass(frozen=True)
class History:
    start_s: float
    end_s: float
    intervals: int
    cl_mean: float
    cd_mean: float
    cl_rms_fluctuation: float
    cd_rms_fluctuation: float


def _stats(times: list[float], values: list[float]) -> tuple[float, float]:
    """Integrate a piecewise linear signal and its squared deviations."""
    duration = times[-1] - times[0]
    weights = [(b - a) / duration for a, b in zip(times, times[1:])]
    mean = fsum(w * (a + b) / 2 for w, a, b in zip(weights, values, values[1:]))
    centered = [v - mean for v in values]
    variance = fsum(w * (a*a + a*b + b*b) / 3
                    for w, a, b in zip(weights, centered, centered[1:]))
    return mean, sqrt(variance)


def summarize(path: str | Path, *, rho: float, speed: float, area: float,
              angle_deg: float = 0.0, start: float | None = None,
              columns: tuple[str, str, str] = ("time_s", "fx_n", "fy_n")) -> History:
    """Analyze a comma-separated force export over [start, last time].

    Map columns in time, x force, y force order. The first interval is
    clipped by interpolation if the requested start falls between samples.
    """
    if len(columns) != 3 or len(set(columns)) != 3:
        raise ValueError("specify three distinct time, Fx and Fy column names")
    times, lift, drag = [], [], []
    with open(path, encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        headers = rows.fieldnames or []
        if any(headers.count(name) != 1 for name in columns):
            raise ValueError(f"CSV must contain each of {columns} exactly once")
        for row in rows:
            try:
                if None in row:
                    raise ValueError("extra fields")
                time, fx, fy = (finite(name, float(row[name])) for name in columns)
                if times and time <= times[-1]:
                    raise ValueError("times must be strictly increasing")
            except (TypeError, ValueError) as error:
                raise ValueError(f"CSV line {rows.line_num}: {error}") from error
            c = coefficients(fx, fy, rho=rho, speed=speed, area=area, angle_deg=angle_deg)
            times.append(time)
            lift.append(c.cl)
            drag.append(c.cd)
    if len(times) < 2:
        raise ValueError("at least two force samples are required")
    if start is not None:
        if not times[0] <= finite("start", start) < times[-1]:
            raise ValueError("start must be within the record and before its final sample")
        i = next(i for i, t in enumerate(times) if t > start)
        fraction = (start - times[i-1]) / (times[i] - times[i-1])
        for series in (lift, drag):
            series[:i] = [series[i-1] + fraction * (series[i] - series[i-1])]
        times[:i] = [start]
    cl, cl_rms = _stats(times, lift)
    cd, cd_rms = _stats(times, drag)
    return History(times[0], times[-1], len(times) - 1, cl, cd, cl_rms, cd_rms)
