import csv
import io
import json
import math
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from aerocfd import summarize
from aerocfd.cli import main

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "forces.csv"


class HistoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "forces.csv"
        self.ref = dict(rho=2, speed=1, area=1)

    def analyze(self, data, **kwargs):
        self.path.write_text("time_s,fx_n,fy_n\n" + data, encoding="utf-8")
        return summarize(self.path, **self.ref, **kwargs)

    def test_irregular_linear_ramp(self):
        stats = self.analyze("0,2,0\n0.1,2,0.1\n3,2,3")
        self.assertAlmostEqual(stats.cl_mean, 1.5)
        self.assertAlmostEqual(stats.cl_rms_fluctuation, 3 / math.sqrt(12))
        self.assertAlmostEqual(stats.cd_mean, 2)
        self.assertAlmostEqual(stats.cd_rms_fluctuation, 0)

    def test_interpolated_start(self):
        stats = self.analyze("0,1,0\n1,1,1\n4,1,4", start=2)
        self.assertEqual(stats.intervals, 1)
        self.assertAlmostEqual(stats.cl_mean, 3)
        self.assertAlmostEqual(stats.cl_rms_fluctuation, 2 / math.sqrt(12))

    def test_custom_headers_and_rotation(self):
        self.path.write_text("Y,Time,X,extra\n2,0,-1,a\n2,1,-1,b", encoding="utf-8-sig")
        stats = summarize(self.path, **self.ref, angle_deg=90, columns=("Time", "X", "Y"))
        self.assertAlmostEqual(stats.cl_mean, 1)
        self.assertAlmostEqual(stats.cd_mean, 2)

    def test_example(self):
        stats = summarize(EXAMPLE, rho=1.25, speed=20, area=0.04, start=0.5)
        self.assertEqual(stats.intervals, 8)
        self.assertAlmostEqual(stats.cl_mean, 0.5)
        self.assertAlmostEqual(stats.cd_mean, 0.03)
        self.assertAlmostEqual(stats.cl_rms_fluctuation, 0.02 / math.sqrt(3))

    def test_bad_rows(self):
        for row in ("1,nan,0", "0,0,0", "-1,1,1", "1,2", "1,2,3,4"):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, "line 3"):
                self.analyze("0,0,0\n" + row)

    def test_bad_window(self):
        for start in (-1, 1, 2, math.nan):
            with self.assertRaises(ValueError):
                self.analyze("0,0,0\n1,1,1", start=start)
        with self.assertRaises(ValueError):
            self.analyze("0,0,0")

    def test_duplicate_column(self):
        self.path.write_text("time_s,fx_n,fx_n,fy_n\n0,0,0,0\n1,1,1,1")
        with self.assertRaisesRegex(ValueError, "exactly once"):
            summarize(self.path, **self.ref)


class CommandTests(unittest.TestCase):
    def run_json(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(list(args))
        return json.loads(buf.getvalue())

    def test_flow_and_mach(self):
        self.assertNotIn("area_ratio", self.run_json("flow", "0"))
        ratio = self.run_json("flow", "2")["area_ratio"]
        self.assertAlmostEqual(self.run_json("mach", str(ratio), "supersonic")["mach"], 2)

    def test_loads_and_history(self):
        ref = "--rho 1.25 --speed 20 --area 0.04".split()
        c = self.run_json("forces", "0.3", "5", *ref)
        h = self.run_json("history", str(EXAMPLE), "--start", "0.5", *ref)
        self.assertAlmostEqual(c["cl"], h["cl_mean"])

    def test_nozzle(self):
        result = self.run_json(*"nozzle --mass-flow 0.1 --p0 500000 --t0 300 --exit-mach 2".split())
        self.assertAlmostEqual(result["exit_temperature_k"], 300 / 1.8)

    def test_csv_and_overwrite_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "my airfoil.csv"
            args = ["airfoil", "0012", str(path), "--panels", "40"]
            self.assertEqual(self.run_json(*args)["points"], 81)
            with path.open(newline="") as stream:
                rows = list(csv.reader(stream))
            self.assertEqual(rows[0], ["x", "y"])
            self.assertEqual(len(rows), 82)
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                main(args)
            self.assertEqual(exc.exception.code, 2)

    def test_bad_input_no_traceback(self):
        buf = io.StringIO()
        with redirect_stderr(buf), self.assertRaises(SystemExit):
            main(["mach", "0.5", "subsonic"])
        self.assertIn("A/A*", buf.getvalue())
        self.assertNotIn("Traceback", buf.getvalue())
