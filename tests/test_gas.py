import math
import unittest

from aerocfd import area_ratio, isentropic, mach_from_area, size_nozzle


class FlowTests(unittest.TestCase):
    def test_stagnation(self):
        state = isentropic(0)
        self.assertEqual((state.temperature, state.pressure, state.density), (1, 1, 1))

    def test_mach_two(self):
        state = isentropic(2)
        self.assertAlmostEqual(state.temperature, 5/9)
        self.assertAlmostEqual(state.pressure, 0.12780452546)
        self.assertAlmostEqual(state.density, state.pressure / state.temperature)
        self.assertAlmostEqual(area_ratio(2), 27/16)

    def test_choking(self):
        for g in (1.2, 1.4, 5/3):
            self.assertEqual(area_ratio(1, g), 1)
            for branch in ("subsonic", "supersonic"):
                self.assertEqual(mach_from_area(1, branch, g), 1)

    def test_two_roots(self):
        self.assertAlmostEqual(mach_from_area(2, "subsonic"), 0.305903834)
        self.assertAlmostEqual(mach_from_area(2, "supersonic"), 2.197198122)

    def test_round_trip(self):
        for g in (1.1, 1.25, 1.4, 5/3):
            for m in (1e-6, 0.3, 0.99999, 1.00001, 3, 10, 30):
                branch = "subsonic" if m < 1 else "supersonic"
                with self.subTest(g=g, m=m):
                    self.assertAlmostEqual(mach_from_area(area_ratio(m, g), branch, g),
                                           m, delta=1e-9 * m)

    def test_bad_domain(self):
        for m, g in ((0, 1.4), (-1, 1.4), (1, 1), (math.nan, 1.4), (2, 3)):
            with self.assertRaises(ValueError):
                area_ratio(m, g)
        for a, branch in ((0.95, "supersonic"), (1, "other"), (1e16, "subsonic")):
            with self.assertRaises(ValueError):
                mach_from_area(a, branch)


class NozzleTests(unittest.TestCase):
    def test_exit_continuity(self):
        for g, r in ((1.4, 287.05), (1.25, 320)):
            n = size_nozzle(mass_flow=0.1, p0=500000, t0=300, exit_mach=2,
                            gamma=g, gas_constant=r)
            rho = n.exit_pressure_pa / (r * n.exit_temperature_k)
            self.assertAlmostEqual(rho * n.exit_speed_ms * n.exit_area_m2, 0.1)
            self.assertAlmostEqual(n.exit_speed_ms**2 / 2,
                                   g * r / (g-1) * (300 - n.exit_temperature_k))

    def test_throat(self):
        n = size_nozzle(mass_flow=0.1, p0=500000, t0=300, exit_mach=2)
        self.assertAlmostEqual(n.throat_diameter_m * 1000, 10.44671192)
        self.assertAlmostEqual(n.exit_diameter_m / n.throat_diameter_m, math.sqrt(27/16))

    def test_invalid_nozzle(self):
        inputs = dict(mass_flow=0.1, p0=500000, t0=300, exit_mach=2)
        for key in (*inputs, "gas_constant"):
            with self.assertRaises(ValueError):
                size_nozzle(**{**inputs, key: 0})
        with self.assertRaises(ValueError):
            size_nozzle(**{**inputs, "exit_mach": 1})
