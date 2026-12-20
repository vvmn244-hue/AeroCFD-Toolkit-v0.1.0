"""Analyze a synthetic wind tunnel run and size an independent Mach 2 nozzle."""

import json
from dataclasses import asdict
from pathlib import Path

from aerocfd import coefficients, mach_from_area, naca4, size_nozzle, summarize, write_airfoil


def main() -> None:
    out = Path("results")
    out.mkdir(exist_ok=True)
    write_airfoil(out / "naca2412.csv", naca4("2412", chord=0.25))
    reference = dict(rho=1.25, speed=20, area=0.04)
    record = Path(__file__).with_name("forces.csv")
    nozzle = size_nozzle(mass_flow=0.1, p0=500000, t0=300, exit_mach=2)
    ratio = nozzle.exit_area_m2 / nozzle.throat_area_m2
    report = {
        "single_sample": asdict(coefficients(0.30, 5, **reference)),
        "synthetic_run": asdict(summarize(record, start=0.5, **reference)),
        "independent_nozzle": asdict(nozzle),
        "area_ratio": ratio,
        "subsonic_root": mach_from_area(ratio, "subsonic"),
        "supersonic_root": mach_from_area(ratio, "supersonic"),
    }
    text = json.dumps(report, indent=2)
    (out / "study.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
