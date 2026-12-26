"""Schwarzschild radius for a non-rotating, uncharged black hole."""

from ..core.constants import G, LIGHT_SPEED_M_S, SOLAR_RADIUS_KM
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


def build_schwarzschild_tab(root):
    from ..ui.forms import build_conversion_form

    build_conversion_form(
        root, "Calculate the Schwarzschild radius for a given mass.",
        (("Mass", "kg"),), "Schwarzschild radius", "m", schwarzschild_results,
        "Enter mass in kg. Existing input minimum: 2.2 × 10⁻⁸ kg (22 micrograms).",
    )
