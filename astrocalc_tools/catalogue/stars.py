"""Stellar profiles and other luminous sources for the irradiance calculator."""

from ..core.constants import SOLAR_LUMINOSITY_W, SOLAR_MASS_KG, SOLAR_RADIUS_KM
from ..core.units import SECONDS_PER_DAY
from .models import SUN_ID, CelestialObject, Luminosity, PhysicalProperties, QuasarProperties, StellarEvolution
from .references import LUMINOSITY_REFERENCES


# Temperature, present stage, age, time remaining to a named endpoint, final event, remnant.
_EVOLUTION = {
    1: StellarEvolution(5772, "Core hydrogen burning", "About 4.6 billion years",
                        "About 5 billion years on the main sequence",
                        "Sheds its outer layers after the red giant phase", "Carbon–oxygen white dwarf"),
    2: StellarEvolution(3000, "Core hydrogen burning · fully convective red dwarf", "About 5 billion years",
                        "Several trillion years of hydrogen burning",
                        "Gradually exhausts hydrogen and enters white-dwarf cooling", "Helium white dwarf"),
    3: StellarEvolution(9845, "Core hydrogen burning · A-type star", "About 240 million years",
                        "Of order 1 billion years on the main sequence",
                        "Sheds its envelope late in the giant phase", "Likely a carbon–oxygen white dwarf"),
    4: StellarEvolution(6000, "Pulsating yellow supergiant · classical Cepheid",
                        "About 50–70 million years (apparent evolutionary age)",
                        "Time to white-dwarf formation is poorly constrained",
                        "Expected to lose its envelope after the giant phase", "Likely a carbon–oxygen white dwarf"),
    5: StellarEvolution(3500, "Red supergiant", "About 8 million years",
                        "Of order 100,000 years to core collapse in helium-burning models",
                        "Core collapse; likely Type II if the hydrogen envelope survives",
                        "Neutron star or black hole; uncertain"),
    6: StellarEvolution(46000, "Hydrogen-rich Wolf–Rayet star · core hydrogen burning",
                        "About 1 million years", "Of order 1–2 million years to the end of nuclear burning",
                        "Core collapse or possible pair-instability disruption, depending on final core mass",
                        "Black hole if it collapses; none after complete disruption"),
}


def _luminous_object(object_id, name, kind, watts, range_watts=None, *, physical=None,
                     distance_pc=None, quasar=None):
    source_url, note = LUMINOSITY_REFERENCES[object_id]
    return CelestialObject(object_id, name, kind, Luminosity(watts, source_url, note, range_watts),
                           physical=physical, evolution=_EVOLUTION.get(object_id), color="#FFD54A",
                           distance_pc=distance_pc, quasar=quasar)


def _stellar_size(mass_solar, radius_solar):
    return PhysicalProperties(mass_kg=mass_solar * SOLAR_MASS_KG, mean_radius_km=radius_solar * SOLAR_RADIUS_KM)


LUMINOUS_OBJECTS = (
    _luminous_object(SUN_ID, "Sun", "Star", SOLAR_LUMINOSITY_W, physical=PhysicalProperties(
        SOLAR_MASS_KG, SOLAR_RADIUS_KM, 1.408, gm_m3_s2=1.3271244004127942e20)),
    _luminous_object(2, "Proxima Centauri", "Red dwarf", 0.00151 * SOLAR_LUMINOSITY_W, physical=_stellar_size(0.1221, 0.1542)),
    _luminous_object(3, "Sirius A", "Main-sequence star", 24.7 * SOLAR_LUMINOSITY_W, physical=_stellar_size(2.063, 1.7144)),
    _luminous_object(4, "Polaris Aa", "Cepheid variable", 10**3.38 * SOLAR_LUMINOSITY_W, physical=_stellar_size(5.13, 46.27)),
    _luminous_object(5, "Betelgeuse", "Red supergiant", 10**5.10 * SOLAR_LUMINOSITY_W, physical=_stellar_size(18, 887)),
    _luminous_object(6, "R136a1", "Wolf–Rayet star", 10**6.79 * SOLAR_LUMINOSITY_W, physical=_stellar_size(215, 39.2)),
    _luminous_object(
        7, "RX J1856.5−3754", "Neutron star", 10**((31.4 + 32.5) / 2) * 1e-7,
        range_watts=(10**31.4 * 1e-7, 10**32.5 * 1e-7), distance_pc=123,
        physical=PhysicalProperties(mass_kg=1.41 * SOLAR_MASS_KG, mean_radius_km=12.37,
                                    sidereal_rotation_days=7.05 / SECONDS_PER_DAY),
    ),
    _luminous_object(
        8, "3C 273", "Quasar", 1e40,
        quasar=QuasarProperties(black_hole_mass_kg=10**8.55 * SOLAR_MASS_KG, redshift=0.15834),
    ),
)
