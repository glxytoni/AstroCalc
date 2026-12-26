"""Regression checks for the two photon modes. Run with python -m unittest discover -s tests."""
import math
import unittest

from astrocalc_tools.physics.photons import (
    photon_energy, photon_flux, photon_results, spectrum_name, wavelength_from,
)
from astrocalc_tools.core.spectrum import BAND_NAMES, band_limits_m, interpolate_band


class PhotonTests(unittest.TestCase):
    def test_properties(self):
        for wavelength, expected in ((500e-9, 2.479684), (1e-10, 12398.42)):
            joules, ev = photon_energy(wavelength)
            self.assertTrue(math.isclose(ev, expected, rel_tol=1e-6))
            for kind, value in (("Frequency", 299792458 / wavelength),
                                ("Energy", joules), ("Wavelength", wavelength)):
                self.assertTrue(math.isclose(wavelength_from(kind, value), wavelength))

    def test_flux(self):
        result = photon_flux(500e-9, .001, 10)
        self.assertTrue(math.isclose(result.rate, 2.517058e15, rel_tol=1e-6))
        self.assertEqual(result.energy, .01)
        self.assertEqual(result.count, 10 * result.rate)
        self.assertEqual(photon_flux(1e-6, .001, 10).rate, 2 * result.rate)
        self.assertEqual(photon_flux(500e-9, .002, 10).rate, 2 * result.rate)

    def test_boundaries(self):
        for i, boundary in enumerate((1e-11, 1e-8, 400e-9, 700e-9, .001, 1)):
            self.assertEqual(spectrum_name(math.nextafter(boundary, 0)), BAND_NAMES[i])
            self.assertEqual(spectrum_name(boundary), BAND_NAMES[i+1])
            self.assertEqual(spectrum_name(math.nextafter(boundary, math.inf)), BAND_NAMES[i+1])

    def test_markers(self):
        for i, name in enumerate(BAND_NAMES):
            for t in (0, .1, .5, 1):
                self.assertEqual(spectrum_name(interpolate_band(i, *band_limits_m(i, 500e-9), t)), name)

    def test_invalid(self):
        for value in (0, -1, math.inf, math.nan):
            for i in range(3):
                args = [500e-9, .001, 10]
                args[i] = value
                with self.assertRaises(ValueError):
                    photon_flux(*args)
        with self.assertRaises(ValueError):
            photon_results(1e-310)
        self.assertIn("6.626070e-328 kg·m/s", photon_results(1e294)[1])
