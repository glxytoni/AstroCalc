import math
import unittest

from astrocalc_tools.core.constants import SOLAR_MASS_KG
from astrocalc_tools.core.units import AU_M, LIGHT_YEAR_M
from astrocalc_tools.core.constants import LIGHT_SPEED_M_S
from astrocalc_tools.physics.black_hole_units import distance, display_unit, mass_text, metric_equivalent
from astrocalc_tools.physics.black_holes import MIN_MASS, calculate_hole, schwarzschild_results, tidal_g


class BlackHoleTests(unittest.TestCase):
    def test_mass_from_drag(self):
        hole = calculate_hole(SOLAR_MASS_KG, 2.3, 17)
        for i, radius in enumerate(hole.radii):
            mass = hole.mass_for_radius(i, radius * 2)
            self.assertEqual(mass, hole.mass * (8 if i == 3 else 2))
            result = calculate_hole(mass, 2.3, 17)
            self.assertAlmostEqual(result.radii[i] / radius, 2)
            self.assertEqual(hole.mass_for_radius(i, radius * 1e-50), MIN_MASS)

    def test_mass_display(self):
        for value, expected in ((3385946496102.86, "3.385946e12"), (4.5e-7, "4.500000e-7"),
                                (.001, "0.001"), (1e6, "1.000000e6"), (500, "500"),
                                (1.23456789, "1.234568"), (999999, "999999")):
            self.assertEqual(mass_text(value), expected)
            self.assertTrue(math.isfinite(float(expected)))

    def test_sun(self):
        hole = calculate_hole(SOLAR_MASS_KG)
        rs, photon, isco = hole.radii
        self.assertAlmostEqual(rs, 2953.383939, places=5)
        self.assertEqual(photon, 1.5 * rs)
        self.assertEqual(isco, 3 * rs)
        self.assertEqual(calculate_hole(2 * SOLAR_MASS_KG).radii[0], 2 * rs)
        self.assertAlmostEqual(hole.isco_period, .00045485, delta=1e-7)
        self.assertAlmostEqual(hole.area, 4 * math.pi * rs**2)

    def test_tides(self):
        hole = calculate_hole(SOLAR_MASS_KG, 1.8, 10)
        rs, _, _, distance = hole.radii
        self.assertAlmostEqual(distance, 1695265.4643, places=3)
        self.assertAlmostEqual(tidal_g(rs, 1.8, distance), 10)
        self.assertAlmostEqual(hole.horizon_g / 1e9, 1.8912695)
        large = calculate_hole(1e6 * SOLAR_MASS_KG, 1.8, 10)
        self.assertLess(large.radii[3], large.radii[0])
        self.assertAlmostEqual(large.radii[3] / distance, 100)

    def test_limits(self):
        self.assertGreater(calculate_hole(MIN_MASS).radii[0], 0)
        self.assertEqual(len(schwarzschild_results([MIN_MASS], None)[0]), 4)
        with self.assertRaises(ValueError):
            calculate_hole(math.nextafter(MIN_MASS, 0))
        for bad in (0, -1, math.inf, math.nan):
            for i in range(3):
                args = [SOLAR_MASS_KG, 1.8, 10]
                args[i] = bad
                with self.assertRaises(ValueError):
                    calculate_hole(*args)

    def test_distance_units(self):
        for boundary, before, after in (
            (1, "mm", "m"), (1000, "m", "km"), (LIGHT_SPEED_M_S, "km", "light-sec"),
            (60*LIGHT_SPEED_M_S, "light-sec", "light-min"), (AU_M, "light-min", "AU"),
            (1000*AU_M, "AU", "light-days"), (LIGHT_YEAR_M, "light-days", "ly"),
        ):
            self.assertEqual(display_unit(math.nextafter(boundary, 0))[1], before)
            self.assertEqual(display_unit(boundary)[1], after)
        self.assertEqual(metric_equivalent(2953), "")
        for value, expected in ((LIGHT_SPEED_M_S, "299,792.458 km"), (1e9, "1.000 Mkm"),
                                (1e12, "1.000 Gkm"), (LIGHT_YEAR_M, "9.461 Tkm"), (1e18, "1.000 Pkm")):
            self.assertEqual(metric_equivalent(value), expected)

    def test_large_black_hole(self):
        radii = calculate_hole(50e9*SOLAR_MASS_KG, 1.8, 10).radii
        self.assertEqual([distance(r) for r in radii],
                         ["987.108 AU", "8.552 light-days", "17.103 light-days", "20.832 light-sec"])
        self.assertEqual([metric_equivalent(r) for r in radii],
                         ["147.669 Gkm", "221.504 Gkm", "443.008 Gkm", "6.245 Mkm"])
