"""Normalize forces on a body using fixed free-stream reference values."""

from dataclasses import dataclass
from math import cos, fsum, radians, sin

from ._checks import finite, positive


@dataclass(frozen=True)
class Coefficients:
    cl: float
    cd: float


def coefficients(fx: float, fy: float, *, rho: float, speed: float,
                 area: float, angle_deg: float = 0.0) -> Coefficients:
    """Project forces onto lift and drag axes, then divide by q_inf * area.

    angle_deg is the counterclockwise direction of the incoming velocity
    vector measured from the positive x axis. Lift points 90 degrees left
    of this vector. Supply forces on the body in N and use SI references.
    """
    fx, fy = finite("fx", fx), finite("fy", fy)
    q = 0.5 * positive("density", rho) * positive("speed", speed) ** 2
    scale = positive("reference force", q * positive("area", area))
    return _project(fx / scale, fy / scale, angle_deg)


def _project(fx: float, fy: float, angle_deg: float) -> Coefficients:
    theta = radians(finite("angle_deg", angle_deg))
    return Coefficients(
        cl=(fy * cos(theta) - fx * sin(theta)),
        cd=(fx * cos(theta) + fy * sin(theta)),
    )



def pressure_coefficients(points: list[tuple[float, float]], cp: list[float],
                          *, chord: float, angle_deg: float = 0.0) -> Coefficients:
    """Integrate nodal Cp around one simple, explicitly closed 2D contour.

    Points and chord must use the same units. Use either winding order.
    Results include pressure forces only, per unit span.
    """
    chord = positive("chord", chord)
    if len(points) != len(cp) or len(points) < 4:
        raise ValueError("provide at least four points and one Cp per point")
    xy = [(finite("x", x), finite("y", y)) for x, y in points]
    if xy[0] != xy[-1]:
        raise ValueError("repeat the first point to close the contour")
    values = [finite("Cp", c) for c in cp]
    edges = list(zip(xy, xy[1:]))
    if any(a == b for a, b in edges):
        raise ValueError("zero-length contour panel")
    twice_area = fsum(x0*y1 - x1*y0 for (x0, y0), (x1, y1) in edges)
    if twice_area == 0:
        raise ValueError("contour must enclose a nonzero area")
    # For CCW edges, the outward normal times length is (dy, -dx).
    sign = 1 if twice_area > 0 else -1
    weights = [sign * (a + b) / (2 * chord) for a, b in zip(values, values[1:])]
    cx = fsum(w * (a[1] - b[1]) for w, (a, b) in zip(weights, edges))
    cy = fsum(w * (b[0] - a[0]) for w, (a, b) in zip(weights, edges))
    return _project(cx, cy, angle_deg)
