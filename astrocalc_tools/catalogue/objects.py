"""Shared astronomical objects. AstroCalc IDs are permanent positive integers.

Assign a fresh ID when adding an object. Keep its ID through renames and
reordering, and leave retired IDs unused. Each component of a multiple system
can have its own entry. Add measured properties as calculators need them.
"""

from math import isfinite
from types import MappingProxyType

from .models import CelestialObject
from .solar_system import SOLAR_SYSTEM_BODIES
from .stars import LUMINOUS_OBJECTS


def _index_objects(objects):
    """Check all relationships before exposing the catalogue to calculators and the browser."""
    index = {}
    for obj in objects:
        oid = obj.object_id
        if type(oid) is not int or oid <= 0:
            raise ValueError(f"Invalid AstroCalc object ID {oid!r} for {obj.name}.")
        if oid in index:
            raise ValueError(f"Duplicate AstroCalc object ID {oid}.")
        index[oid] = obj

    checked = set()
    for obj in index.values():
        path = set()
        current = obj
        while current.object_id not in checked:
            if current.object_id in path:
                raise ValueError(f"Orbital parent cycle at {current.name}.")
            path.add(current.object_id)
            if current.orbit is None:
                break
            parent = current.parent_id
            if type(parent) is not int or parent not in index:
                raise ValueError(f"Unknown parent ID {parent!r} for {current.name}.")
            current = index[parent]
        checked.update(path)
    return MappingProxyType(index)


OBJECTS_BY_ID = _index_objects((*LUMINOUS_OBJECTS, *SOLAR_SYSTEM_BODIES))


def children_of(object_id: int) -> tuple[CelestialObject, ...]:
    """Direct satellites in catalogue order."""
    return tuple(obj for obj in OBJECTS_BY_ID.values() if obj.parent_id == object_id)


def search_objects(query: str) -> tuple[CelestialObject, ...]:
    """Match names, types and category names without regard to case."""
    needle = query.strip().casefold()
    return tuple(obj for obj in OBJECTS_BY_ID.values()
                 if needle in f"{obj.name} {obj.short_name or ''} {obj.kind} {obj.category}".casefold())


def luminous_objects() -> tuple[CelestialObject, ...]:
    """Objects with a reference luminosity suitable for an irradiance preset."""
    return tuple(obj for obj in OBJECTS_BY_ID.values() if obj.luminosity is not None
                 and isfinite(obj.luminosity.watts) and obj.luminosity.watts > 0)
