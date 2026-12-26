"""Shared conversion factors. Distances are expressed in metres unless specified."""

from math import pi

from .constants import LIGHT_SPEED_M_S, SOLAR_LUMINOSITY_W


# Julian year and IAU astronomical unit, https://ssd.jpl.nasa.gov/astro_par.html
SECONDS_PER_DAY = 86_400
DAYS_PER_JULIAN_YEAR = 365.25
AU_M = 149_597_870_700
AU_KM = AU_M / 1000
LIGHT_YEAR_M = LIGHT_SPEED_M_S * DAYS_PER_JULIAN_YEAR * SECONDS_PER_DAY
PARSEC_M = AU_M * 648_000 / pi
LIGHT_YEARS_PER_PARSEC = PARSEC_M / LIGHT_YEAR_M

DISTANCE_UNITS_M = {"AU": AU_M, "km": 1000.0, "m": 1.0, "ly": LIGHT_YEAR_M, "pc": PARSEC_M}
LUMINOSITY_UNITS_W = {"L☉": SOLAR_LUMINOSITY_W, "W": 1.0}
