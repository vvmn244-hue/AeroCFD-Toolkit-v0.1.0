"""Design-point sizing for a choked, shock-free, circular nozzle."""

from dataclasses import dataclass
from math import pi, sqrt

from ._checks import positive
from .compressible import area_ratio, isentropic


@dataclass(frozen=True)
class Nozzle:
    throat_area_m2: float
    exit_area_m2: float
    throat_diameter_m: float
    exit_diameter_m: float
    exit_pressure_pa: float
    exit_temperature_k: float
    exit_speed_ms: float


def size_nozzle(*, mass_flow: float, p0: float, t0: float, exit_mach: float,
                gamma: float = 1.4, gas_constant: float = 287.05) -> Nozzle:
    """Compute ideal throat and exit sizes from kg/s, total Pa and K.

    The gas constant is in J/(kg K). The specified exit Mach must exceed
    unity. Exit pressure is the matching ambient pressure at design.
    """
    mdot = positive("mass flow", mass_flow)
    p0, t0 = positive("total pressure", p0), positive("total temperature", t0)
    r = positive("gas constant", gas_constant)
    if positive("exit Mach", exit_mach) <= 1:
        raise ValueError("supersonic exit Mach must exceed 1")
    sonic = isentropic(1, gamma)
    exit_state = isentropic(exit_mach, gamma)
    flux = p0 * sonic.pressure * sqrt(gamma / (r * t0 * sonic.temperature))
    throat = mdot / flux
    exit_area = throat * area_ratio(exit_mach, gamma)
    te = t0 * exit_state.temperature
    return Nozzle(throat, exit_area, sqrt(4 * throat / pi), sqrt(4 * exit_area / pi),
                  p0 * exit_state.pressure, te, exit_mach * sqrt(gamma * r * te))
