import math
import unittest

from aerocfd import coefficients, naca4, pressure_coefficients


class AirfoilTests(unittest.TestCase):
    def test_symmetric_geometry(self):
        points = naca4("0012", panels=80, chord=2)
        self.assertEqual(len(points), 161)
        self.assertEqual(points[0], (2, 0))
        self.assertEqual(points[80], (0, 0))
        self.assertEqual(points[-1], points[0])
        for (x, y), (a, b) in zip(points, reversed(points)):
            self.assertEqual(x, a)
            self.assertEqual(y, -b)

    def test_original_thickness(self):
        points = naca4("0012", panels=2, closed=False)
        self.assertAlmostEqual(points[0][1] - points[-1][1], 0.00252)
        self.assertAlmostEqual(points[1][1], 0.052940252, places=9)

    def test_camber_and_normal_offset(self):
        pts = naca4("2412", panels=2)
        (xu, yu), (xl, yl) = pts[1], pts[-2]
        self.assertAlmostEqual((xu + xl) / 2, 0.5)
        self.assertAlmostEqual((yu + yl) / 2, 0.02 * (1 - (0.1 / 0.6)**2))
        self.assertAlmostEqual((xu - xl) / (yu - yl), 1 / 90)

    def test_bad_geometry(self):
        for code in ("241", "002a", "2400", "0412", "2012", 12):
            with self.subTest(code=code), self.assertRaises(ValueError):
                naca4(code)
        for kwargs in ({"chord": -1}, {"panels": 1}, {"panels": 2.5}):
            with self.assertRaises(ValueError):
                naca4("0012", **kwargs)


class LoadTests(unittest.TestCase):
    def test_force_scale(self):
        c = coefficients(2, 50, rho=1, speed=10, area=2)
        self.assertAlmostEqual(c.cl, 0.5)
        self.assertAlmostEqual(c.cd, 0.02)

    def test_rotation(self):
        c = coefficients(-5, 2, rho=2, speed=1, area=1, angle_deg=90)
        self.assertAlmostEqual(c.cl, 5)
        self.assertAlmostEqual(c.cd, 2)

    def test_invalid_loads(self):
        for rho in (-1, 0, math.nan, math.inf):
            with self.assertRaises(ValueError):
                coefficients(1, 1, rho=rho, speed=2, area=1)

    def test_uniform_pressure_cancels(self):
        points = naca4("4415")
        c = pressure_coefficients(points, [0.7] * len(points), chord=1)
        self.assertAlmostEqual(c.cl, 0)
        self.assertAlmostEqual(c.cd, 0)

    def test_gradient_and_winding(self):
        points = [(0, 0), (2, 0), (2, 1), (0, 1), (0, 0)]
        for contour in (points, points[::-1]):
            # Integral of -grad(Cp) over area 2, divided by chord 2.
            cp = [-x - 3*y for x, y in contour]
            c = pressure_coefficients(contour, cp, chord=2)
            self.assertAlmostEqual(c.cl, 3)
            self.assertAlmostEqual(c.cd, 1)

    def test_open_or_degenerate_contour(self):
        for points in (naca4("0012", closed=False), [(0, 0), (1, 0), (2, 0), (0, 0)]):
            with self.assertRaises(ValueError):
                pressure_coefficients(points, [0] * len(points), chord=1)
