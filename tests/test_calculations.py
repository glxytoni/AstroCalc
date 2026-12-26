"""Direct calculation APIs, including the legacy relativity entry points."""
import math
import unittest

from astrocalc_tools.core.constants import SOLAR_MASS_KG
from astrocalc_tools.cosmology.redshift import redshift_results, redshift_to_proper_distance
from astrocalc_tools.orbital.gravity_assist import calculate_flyby
from astrocalc_tools.orbital.hohmann import calculate_hohmann_transfer
from astrocalc_tools.orbital.orbits import calculate_orbit_from_apsides, calculate_orbit_from_periapsis_velocity
from astrocalc_tools.orbital.roche import calculate_roche_limits
from astrocalc_tools.physics import kinetic, mass_energy, relativity
from astrocalc_tools.physics.black_holes import schwarzschild_radius_m
from astrocalc_tools.stellar.irradiance import stellar_irradiance
from astrocalc_tools.stellar.parallax import parallax_results
from astrocalc_tools.stellar.spectrum import spectral_class_results


class CalculationTests(unittest.TestCase):
    def test_orbit(self):
        mu, radius = 3.986e14, 6371000
        orbit = calculate_orbit_from_apsides(mu, radius, 200, 400)
        self.assertEqual(orbit["a"], radius + 300000)
        recovered = calculate_orbit_from_periapsis_velocity(mu, radius, 200, orbit["v_p"] / 1000)
        self.assertAlmostEqual(recovered["r_a"], orbit["r_a"], places=5)
        transfer = calculate_hohmann_transfer(mu, radius, 200, 400)
        self.assertAlmostEqual(transfer["coast"], orbit["period"] / 2)

    def test_flyby(self):
        flyby = calculate_flyby(398600, 6371, 10, 30, 200)
        self.assertEqual(flyby["rp"], 6571)
        self.assertAlmostEqual(math.hypot(*flyby["vout"]), 10)
        self.assertGreater(flyby["delta"], 0)

    def test_roche(self):
        self.assertEqual(calculate_roche_limits(1, 1, 1), (2440, 1260))

    def test_stellar(self):
        flux = stellar_irradiance(1, "L☉", 1, "AU")
        self.assertAlmostEqual(float(flux), 1361.17, places=2)
        self.assertEqual(float(parallax_results(1)[0][0].split()[0]), 1)
        answers, _ = spectral_class_results(5772)
        self.assertEqual((answers[0], answers[2]), ("G", "Visible light"))

    def test_redshift(self):
        self.assertEqual(redshift_to_proper_distance(0), 0)
        self.assertAlmostEqual(redshift_results(1)["distance_gly"], 11.07596, places=5)

    def test_relativity(self):
        self.assertIs(relativity.kinetic_energy_results, kinetic.kinetic_energy_results)
        self.assertIs(relativity.particle_mass_energy, mass_energy.particle_mass_energy)
        self.assertEqual(relativity.motion([1, 0], ["kg", "m/s"]).energy, 0)
        self.assertAlmostEqual(schwarzschild_radius_m(SOLAR_MASS_KG), 2953.384, delta=.005)
        self.assertAlmostEqual(mass_energy.mass_conversion(1, mass_energy.COAL_PERCENT).energy, 25.8e6)
