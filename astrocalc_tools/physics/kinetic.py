"""Relativistic and Newtonian kinetic energy for the same rest mass and speed."""

import math
from dataclasses import dataclass

from ..core.constants import LIGHT_SPEED_M_S, TYPE_IA_ENERGY_J
from ..core.formatting import format_si_quantity


MASS_KG = {"kg": 1, "g": 0.001, "t": 1000}
# Speed of light expressed in each selectable unit.
SPEED_LIMIT = {"fraction of c": 1, "% of c": 100, "km/s": LIGHT_SPEED_M_S / 1000, "m/s": LIGHT_SPEED_M_S}


@dataclass(frozen=True)
class Motion:
    mass_kg: float
    beta: float
    gamma: float
    energy: float
    classical: float


def energy_factors(beta):
    """Energies in units of mc². Rationalize γ − 1 to avoid cancellation."""
    inverse = math.sqrt((1 - beta) * (1 + beta))
    return beta**2 / (inverse * (1 + inverse)), 0.5 * beta**2


def motion(values, units):
    mass = values[0] * MASS_KG[units[0]]
    speed = values[1]
    limit = SPEED_LIMIT[units[1]]
    if not math.isfinite(mass) or mass <= 0:
        raise ValueError("Mass must be positive and finite.")
    if not 0 <= speed < limit:
        raise ValueError("Velocity must be at least zero and below the speed of light.")
    beta = speed / limit
    factor, classical = energy_factors(beta)
    # Scale the specific energy first to avoid underflow for tiny masses.
    energy = mass * (factor * LIGHT_SPEED_M_S**2)
    newton = mass * (classical * LIGHT_SPEED_M_S**2)
    if not math.isfinite(energy) or (speed > 0 and energy == 0):
        raise ValueError("Values are outside the supported numeric range.")
    return Motion(mass, beta, 1 + factor, energy, newton)


def energy_label(joules):
    """Keep useful significant figures for small amounts of energy."""
    value, unit = format_si_quantity(joules, "J").split()
    if "e" not in value and float(value) >= 1:
        return f"{float(value):.2f} {unit}"
    return f"{value} {unit}"


def conversions_for(reading):
    mass, beta, gamma = reading.mass_kg, reading.beta, reading.gamma
    velocity = beta * LIGHT_SPEED_M_S
    energy = reading.energy
    # Keep all existing unit names and comparison divisors, regardless of energy.
    conversions = [
        ("Kinetic Energy", energy, "J"),
        ("Kg TNT", energy / 4.184e6, "kg"),
        ("t TNT", energy / 4.184e9, "t"),
        ("Kt TNT", energy / 4.184e12, "kt"),
        ("Mt TNT", energy / 4.184e15, "Mt"),
        ("Gt TNT", energy / 4.184e18, "Gt"),
        ("Hiroshimas", energy / (4.184e12 * 15), "Little Boys"),
        ("Tsar Bombs", energy / (4.184e18 * 50), "Tsars"),
        ("dino killers", energy / 1e26, "Meteors"),
        ("Type Ia", energy / TYPE_IA_ENERGY_J, "Supernovae"),
    ]
    explanation = (
        f"Mass   {mass:.8g} kg\n"
        f"Velocity   {velocity:.15g} m/s ({beta:.16g} c)\n\n"
        "KE = (γ − 1) × m × c²\n"
        f"γ = 1 / √(1 − (v/c)²)\nc = {LIGHT_SPEED_M_S} m/s.\n"
        "Explosion comparisons retain AstroCalc's existing conversion factors."
    )
    return conversions, f"Lorentz factor γ = {gamma:.8g}", explanation


def kinetic_energy_results(values, units):
    """Keep the original table, summary and explanation available to callers."""
    return conversions_for(motion(values, units))
