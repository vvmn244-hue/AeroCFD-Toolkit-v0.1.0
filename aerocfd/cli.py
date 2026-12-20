"""Command-line tools. All scalar results are emitted as JSON."""

import argparse
import csv
import json
from dataclasses import asdict
from pathlib import Path

from . import (area_ratio, coefficients, isentropic, mach_from_area,
               naca4, size_nozzle, summarize, write_airfoil)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aerocfd", description="AeroCFD-Toolkit | SI units")
    commands = parser.add_subparsers(dest="command", required=True)

    foil = commands.add_parser("airfoil", help="write a four-digit NACA profile to CSV")
    foil.add_argument("code", help="e.g. 0012 or 2412")
    foil.add_argument("output", type=Path, help="new x,y CSV file")
    foil.add_argument("--panels", type=int, default=100, help="panels per side (100)")
    foil.add_argument("--chord", type=float, default=1.0, help="chord length (1)")
    foil.add_argument("--open-te", action="store_true", help="finite trailing edge")

    forces = commands.add_parser("forces", help="convert forces in newtons to CL and CD")
    forces.add_argument("fx", type=float)
    forces.add_argument("fy", type=float)
    history = commands.add_parser("history", help="time-weighted force statistics from CSV")
    history.add_argument("path", type=Path)
    history.add_argument("--start", type=float, help="first time to include, in seconds")
    history.add_argument("--columns", nargs=3, default=("time_s", "fx_n", "fy_n"),
                         metavar=("TIME", "FX", "FY"), help="CSV columns (time_s fx_n fy_n)")
    for sub in (forces, history):
        sub.add_argument("--rho", type=float, required=True, help="density in kg/m^3")
        sub.add_argument("--speed", type=float, required=True, help="reference speed in m/s")
        sub.add_argument("--area", type=float, required=True, help="reference area in m^2")
        sub.add_argument("--angle-deg", type=float, default=0, help="flow direction CCW from +x")

    flow = commands.add_parser("flow", help="isentropic ratios at the given Mach")
    flow.add_argument("mach", type=float)
    invert = commands.add_parser("mach", help="invert the area relation")
    invert.add_argument("ratio", type=float, help="A/A*")
    invert.add_argument("branch", choices=("subsonic", "supersonic"))
    nozzle = commands.add_parser("nozzle", help="ideal circular nozzle at its design point")
    nozzle.add_argument("--mass-flow", type=float, required=True, help="kg/s")
    nozzle.add_argument("--p0", type=float, required=True, help="absolute total pressure in Pa")
    nozzle.add_argument("--t0", type=float, required=True, help="total temperature in K")
    nozzle.add_argument("--exit-mach", type=float, required=True, help="supersonic exit Mach")
    nozzle.add_argument("--gas-constant", type=float, default=287.05, help="J/(kg K), 287.05")
    for sub in (flow, invert, nozzle):
        sub.add_argument("--gamma", type=float, default=1.4, help="specific heat ratio (1.4)")
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = _parser()
    args = vars(parser.parse_args(argv))
    command = args.pop("command")
    try:
        if command == "airfoil":
            path = args.pop("output")
            if path.exists():
                raise ValueError(f"{path} already exists, choose another filename")
            points = naca4(closed=not args.pop("open_te"), **args)
            write_airfoil(path, points)
            result = {"file": str(path), "points": len(points)}
        elif command == "flow":
            result = {f"{key}_ratio": value for key, value in asdict(isentropic(**args)).items()}
            if args["mach"] > 0:
                result["area_ratio"] = area_ratio(**args)
        elif command == "mach":
            result = {"mach": mach_from_area(**args)}
        else:
            func = {"forces": coefficients, "history": summarize, "nozzle": size_nozzle}[command]
            result = asdict(func(**args))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, ArithmeticError, csv.Error, OSError) as exc:
        parser.error(str(exc))
