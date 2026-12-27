"""Schwarzschild radius for a non-rotating, uncharged black hole."""

import math
import sys
from dataclasses import dataclass

from ..core.constants import G, LIGHT_SPEED_M_S, SOLAR_RADIUS_KM, STANDARD_GRAVITY_M_S2
from ..core.formatting import format_number


def schwarzschild_radius_m(mass_kg: float) -> float:
    """Non-rotating, uncharged black hole radius for a mass in kilograms."""
    return 2 * G * mass_kg / LIGHT_SPEED_M_S ** 2


def schwarzschild_results(values, _units):
    """Calculate the radius in each display unit for a mass in kilograms."""
    mass = values[0]
    if mass < 2.2e-8:
        raise ValueError("Mass must be at least 2.2 × 10⁻⁸ kg (22 micrograms).")
    radius = schwarzschild_radius_m(mass)
    conversions = [
        ("Nanometres", radius * 1e9, "nm"),
        ("Metres", radius, "m"),
        ("Kilometres", radius / 1000, "km"),
        ("Solar radii", radius / (SOLAR_RADIUS_KM * 1000), "R☉"),
    ]
    explanation = (
        f"Mass: {mass:.6g} kg\n\n"
        "Formula: rₛ = 2 × G × M / c²\n"
        f"G = {G:.6g} m³/(kg·s²); c = {LIGHT_SPEED_M_S} m/s.\n"
        f"1 R☉ = {format_number(SOLAR_RADIUS_KM * 1000)} m.\n"
        "The Schwarzschild model assumes a non-rotating, uncharged black hole."
    )
    return conversions, "", explanation


MIN_MASS = 2.2e-8
RATIOS = (1, 1.5, 3)


@dataclass(frozen=True)
class Hole:
    mass: float
    radii: tuple[float, ...]
    horizon_g: float | None = None

    def mass_for_radius(self, index, radius):
        """Invert the selected radius while keeping body length and tidal limit fixed."""
        ratio = _positive(radius) / self.radii[index]
        mass = self.mass * ratio
        if index == len(RATIOS):
            # Tidal distance scales with the cube root of mass, unlike the other radii.
            mass = mass * ratio * ratio
        return max(MIN_MASS, mass)

    @property
    def area(self):
        return 4 * math.pi * self.radii[0] ** 2

    @property
    def isco_period(self):
        """Schwarzschild coordinate period measured at infinity."""
        return 2 * math.pi * math.sqrt(54) * self.radii[0] / LIGHT_SPEED_M_S


def _positive(value):
    if not math.isfinite(value) or value <= 0:
        raise ValueError("Enter finite positive values within the supported range.")
    return value


def _power10(exponent):
    try:
        return _positive(10.0 ** exponent)
    except OverflowError:
        raise ValueError("Tidal calculation exceeds the supported range.") from None


def _tidal_log(radius, length):
    # log10(c² Rs L / g₀), avoiding intermediate powers of very large radii.
    return (math.log10(LIGHT_SPEED_M_S**2 / STANDARD_GRAVITY_M_S2)
            + math.log10(radius) + math.log10(_positive(length)))


def tidal_g(radius, length, distance):
    """Radial differential acceleration across a short body, in standard gravities."""
    return _power10(_tidal_log(_positive(radius), length) - 3 * math.log10(_positive(distance)))


def calculate_hole(mass, length=None, threshold=None):
    if _positive(mass) < MIN_MASS:
        raise ValueError("Mass must be at least 2.2 × 10⁻⁸ kg (22 micrograms).")
    radius = schwarzschild_radius_m(mass)
    if radius > math.sqrt(sys.float_info.max / (4 * math.pi)):
        raise ValueError("Mass exceeds the supported area range.")
    radii = tuple(radius * ratio for ratio in RATIOS)
    if length is None and threshold is None:
        return Hole(mass, radii)
    if length is None or threshold is None:
        raise ValueError("Enter both body length and tidal threshold.")
    distance = _power10((_tidal_log(radius, length) - math.log10(_positive(threshold))) / 3)
    _positive(distance / radius)
    return Hole(mass, radii + (distance,), tidal_g(radius, length, radius))


def build_schwarzschild_tab(root):
    from .black_hole_tab import BlackHoleTab
    return BlackHoleTab(root)
