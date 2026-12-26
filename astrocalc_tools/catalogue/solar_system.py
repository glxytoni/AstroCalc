"""Planets, moons and small bodies. The Sun is listed with the luminous sources."""

from ..core.units import AU_M, DAYS_PER_JULIAN_YEAR
from .models import EARTH_ID, SATURN_ID, CelestialObject, OrbitalElements, PhysicalProperties


def _synchronous_moon(mass_kg, radius_km, density_g_cm3, period_days, gm_m3_s2):
    """Synchronous moons share their sidereal rotation and orbital periods."""
    return PhysicalProperties(mass_kg, radius_km, density_g_cm3, period_days,
                              period_days / DAYS_PER_JULIAN_YEAR, gm_m3_s2)


SOLAR_SYSTEM_BODIES = (
    # Physical: mass (kg), mean radius (km), density (g/cm³), rotation (days), orbital period (years)
    # Orbit: semimajor axis (AU), eccentricity, inclination (°), mean longitude (°), longitude of perihelion (°), longitude of ascending node (°).
    CelestialObject(9, "Mercury", "Planet", color="#8C8C8C",
        physical=PhysicalProperties(3.30103e23, 2439.4, 5.4289, 58.6462, 0.2408467,
                                    gm_m3_s2=2.20318685514e13),
        orbit=OrbitalElements(0.38709927, 0.20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593)),
    CelestialObject(10, "Venus", "Planet", color="#E6C87A",
        physical=PhysicalProperties(4.86731e24, 6051.8, 5.243, -243.018, 0.61519726,
                                    gm_m3_s2=3.24858592000e14),
        orbit=OrbitalElements(0.72333566, 0.00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255)),
    CelestialObject(EARTH_ID, "Earth", "Planet", color="#2B6FFF",
        physical=PhysicalProperties(5.97217e24, 6371.0084, 5.5134, 0.99726968, 1.0000174,
                                    gm_m3_s2=3.9860043550702266e14),
        orbit=OrbitalElements(1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0.0)),
    CelestialObject(12, "Mars", "Planet", color="#C1440E",
        physical=PhysicalProperties(6.41691e23, 3389.50, 3.9340, 1.02595676, 1.8808476,
                                    gm_m3_s2=4.282837362069909e13),
        orbit=OrbitalElements(1.52371034, 0.09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891)),
    CelestialObject(13, "Jupiter", "Planet", color="#D9B38C",
        physical=PhysicalProperties(1.898125e27, 69911, 1.3262, 0.41354, 11.862615,
                                    gm_m3_s2=1.266865319003704e17),
        orbit=OrbitalElements(5.20288700, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909)),
    CelestialObject(SATURN_ID, "Saturn", "Planet", color="#E8D8A8",
        physical=PhysicalProperties(5.68317e26, 58232, 0.6871, 0.44401, 29.447498,
                                    gm_m3_s2=3.793120623436167e16),
        orbit=OrbitalElements(9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448)),
    CelestialObject(15, "Uranus", "Planet", color="#8DE0E8",
        physical=PhysicalProperties(8.68099e25, 25362, 1.270, -0.71833, 84.016846,
                                    gm_m3_s2=5.793951256527211e15),
        orbit=OrbitalElements(19.18916464, 0.04725744, 0.77263783, 313.23810451, 170.95427630, 74.01692503)),
    CelestialObject(16, "Neptune", "Planet", color="#4169E1",
        physical=PhysicalProperties(1.024092e26, 24622, 1.638, 0.67125, 164.79132,
                                    gm_m3_s2=6.835103145462294e15),
        orbit=OrbitalElements(30.06992276, 0.00859048, 1.77004347, -55.12002969, 44.96476227, 131.78422574)),
    CelestialObject(17, "Moon", "Moon", color="#B5B8BE",
        physical=_synchronous_moon(7.346e22, 1737.4, 3.344, 27.322, 4.9028001184575496e12),
        orbit=OrbitalElements(384400_000 / AU_M, 0.0554, 5.16, central_object_id=EARTH_ID)),
    CelestialObject(18, "Pluto", "Dwarf planet", color="#C2A48E",
        physical=PhysicalProperties(1.30246e22, 1188.3, 1.853, -6.3872, 247.92065,
                                    gm_m3_s2=8.696138177608748e11),
        orbit=OrbitalElements(39.482, 0.249, 17.14)),
    CelestialObject(19, "Phobos", "Moon", color="#998A7A",
        physical=_synchronous_moon(1.062e16, 11.08, 1.872, 0.31891, 7.087546066894452e5),
        orbit=OrbitalElements(9375_000 / AU_M, 0.015, 1.1, central_object_id=12,
                              reference_plane="Phobos local Laplace plane")),
    CelestialObject(20, "Io", "Moon", color="#E6BD59",
        physical=_synchronous_moon(8.930e22, 1821.49, 3.5276, 1.769138, 5.959915466180539e12),
        orbit=OrbitalElements(421800_000 / AU_M, 0.004, 0.0, central_object_id=13,
                              reference_plane="Io local Laplace plane")),
    CelestialObject(21, "Bennu", "Asteroid",
        physical=PhysicalProperties(7.329e10, 0.24503, 1.19, 4.296056 / 24, 436.649 / DAYS_PER_JULIAN_YEAR),
        orbit=OrbitalElements(1.126391, 0.203745, epoch=None)),
    CelestialObject(22, "67P/Churyumov-Gerasimenko", "Comet", short_name="Comet 67P",
        physical=PhysicalProperties(9.98e12, 1.65, 0.533, 12.4041 / 24, 6.45),
        orbit=OrbitalElements(3.46, 0.64, reference_plane=None, epoch=None)),
)
