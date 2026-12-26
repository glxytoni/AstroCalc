"""Catalogue selections shared by the calculators. Keep physical data on the records."""

from math import isfinite

from ..core.units import AU_M
from .models import SUN_ID
from .objects import OBJECTS_BY_ID, children_of


def _positive(value):
    return value is not None and isfinite(value) and value > 0


def _newtonian_bodies():
    """Compact sources remain available for irradiance, outside the classical models."""
    return (obj for obj in OBJECTS_BY_ID.values() if obj.physical and not obj.is_compact_source)


def central_bodies():
    """Two-body orbit and transfer models require a radius and a gravitational parameter."""
    return {obj.preset_name: obj for obj in _newtonian_bodies()
            if _positive(obj.physical.mean_radius_m) and _positive(obj.physical.mu_m3_s2)}


def density_bodies(*, require_radius=False):
    """A Roche secondary needs only a density. A primary also needs a radius."""
    return {obj.preset_name: obj for obj in _newtonian_bodies()
            if _positive(obj.physical.bulk_density_g_cm3)
            and (not require_radius or _positive(obj.physical.mean_radius_km))}


def solar_planets():
    """Planets with usable heliocentric orbital distances, ordered from the Sun."""
    planets = (obj for obj in children_of(SUN_ID)
               if obj.kind == "Planet" and _positive(obj.orbit.semimajor_axis_au))
    return tuple(sorted(planets, key=lambda planet: planet.orbit.semimajor_axis_au))


def reference_axes_m(parent_id):
    """Circular guides at the catalogue semimajor axes of planets or moons."""
    return tuple(obj.orbit.semimajor_axis_au * AU_M for obj in children_of(parent_id)
                 if obj.kind in ("Planet", "Moon") and _positive(obj.orbit.semimajor_axis_au))


def preset_groups(bodies):
    """Group preset labels by catalogue category, preserving their order."""
    groups = {}
    for label, obj in bodies.items():
        groups.setdefault(obj.category, []).append(label)
    return tuple(groups.items())
