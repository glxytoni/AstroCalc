"""Immutable records for objects, their properties and orbital relationships."""

from dataclasses import dataclass
from math import pi

from ..core.constants import G, SOLAR_LUMINOSITY_W
from ..physics.black_holes import schwarzschild_radius_m


SUN_ID = 1
EARTH_ID = 11
SATURN_ID = 14
GROUPS = {
    "Stars": ("Star", "Red dwarf", "Main-sequence star", "Cepheid variable", "Red supergiant", "Wolf–Rayet star"),
    "Planets": ("Planet",), "Moons": ("Moon",), "Dwarf planets": ("Dwarf planet",),
    "Asteroids": ("Asteroid",), "Comets": ("Comet",), "Neutron stars": ("Neutron star",),
    "Quasars": ("Quasar",),
}


@dataclass(frozen=True)
class Luminosity:
    """Radiated power in watts, with the scope and provenance of the estimate."""

    watts: float
    source_url: str
    note: str
    range_watts: tuple[float, float] | None = None

    @property
    def solar_luminosities(self) -> float:
        return self.watts / SOLAR_LUMINOSITY_W


@dataclass(frozen=True)
class PhysicalProperties:
    mass_kg: float | None = None
    mean_radius_km: float | None = None
    bulk_density_g_cm3: float | None = None
    sidereal_rotation_days: float | None = None
    sidereal_orbital_period_years: float | None = None
    gm_m3_s2: float | None = None

    @property
    def mean_diameter_km(self) -> float | None:
        return None if self.mean_radius_km is None else 2 * self.mean_radius_km

    @property
    def mean_radius_m(self) -> float | None:
        return None if self.mean_radius_km is None else self.mean_radius_km * 1000

    @property
    def mu_m3_s2(self) -> float | None:
        """Prefer measured GM to a product of rounded mass and G."""
        if self.gm_m3_s2 is not None:
            return self.gm_m3_s2
        return None if self.mass_kg is None else G * self.mass_kg

    @property
    def mean_density_kg_m3(self) -> float | None:
        """Mass divided by spherical volume, independent of tabulated bulk density."""
        radius = self.mean_radius_m
        if radius is None or radius <= 0 or self.mass_kg is None:
            return None
        return self.mass_kg / (4 * pi * radius ** 3 / 3)

    @property
    def surface_gravity_m_s2(self) -> float | None:
        radius, mu = self.mean_radius_m, self.mu_m3_s2
        if radius is None or radius <= 0 or mu is None:
            return None
        return mu / radius ** 2


@dataclass(frozen=True)
class StellarEvolution:
    temperature_k: int
    stage: str
    age: str
    remaining: str
    final_event: str
    remnant: str


@dataclass(frozen=True)
class OrbitalElements:
    """Reference orbit. Angles belong to the specified plane and epoch."""

    semimajor_axis_au: float | None = None
    eccentricity: float | None = None
    inclination_deg: float | None = None
    mean_longitude_deg: float | None = None
    longitude_of_perihelion_deg: float | None = None
    longitude_of_ascending_node_deg: float | None = None
    central_object_id: int = SUN_ID
    reference_plane: str | None = "Mean ecliptic and equinox of J2000"
    epoch: str | None = "J2000"


@dataclass(frozen=True)
class QuasarProperties:
    """The mass and Schwarzschild scale describe the central black hole only."""

    black_hole_mass_kg: float
    redshift: float

    @property
    def schwarzschild_radius_km(self) -> float:
        return schwarzschild_radius_m(self.black_hole_mass_kg) / 1000


@dataclass(frozen=True)
class CelestialObject:
    object_id: int
    name: str
    kind: str
    luminosity: Luminosity | None = None
    physical: PhysicalProperties | None = None
    orbit: OrbitalElements | None = None
    evolution: StellarEvolution | None = None
    color: str = "#9da8b5"
    short_name: str | None = None
    distance_pc: float | None = None
    quasar: QuasarProperties | None = None

    @property
    def is_compact_source(self) -> bool:
        return self.quasar is not None or self.kind in ("Neutron star", "Black hole", "Quasar")

    @property
    def preset_name(self) -> str:
        return self.short_name or self.name

    @property
    def category(self) -> str:
        return next((name for name, kinds in GROUPS.items() if self.kind in kinds), self.kind)

    @property
    def parent_id(self) -> int | None:
        return self.orbit.central_object_id if self.orbit else None
