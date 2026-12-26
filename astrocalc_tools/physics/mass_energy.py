"""Particle motion and conversion of a fraction of the initial rest mass."""

import math
from dataclasses import dataclass

from ..core.constants import JOULES_PER_EV, LIGHT_SPEED_M_S, SOLAR_MASS_KG
from .kinetic import MASS_KG, energy_factors


FORWARD = "Velocity → Energy"
REVERSE = "Energy → Velocity"
CONVERSION = "Mass → Energy"
ENERGY_EV = {"eV": 1, "keV": 1e3, "MeV": 1e6, "GeV": 1e9, "TeV": 1e12, "PeV": 1e15, "EeV": 1e18}
MASS_UNITS = {**MASS_KG, "mg": 1e-6, "kt": 1e6, "Mt": 1e9, "M☉": SOLAR_MASS_KG}
# IPCC 2006, vol. 2, table 1.2. Net heat per kilogram of bituminous coal, excluding oxygen.
COAL_PERCENT = 100 * 25.8e6 / LIGHT_SPEED_M_S**2
CHEMICAL_MAX_PERCENT = 1e-7
EFFICIENCIES = {"Coal": COAL_PERCENT, "Fission": 0.1, "Fusion": 0.7, "Annihilation": 100.0}

PARTICLE_MASSES_KG = {
    "Electron": 9.1093837015e-31,
    "Muon": 1.883531627e-28,
    "Tau": 3.16754e-27,
    "Up quark (~constituent)": 3.0e-30,
    "Down quark (~constituent)": 5.0e-30,
    "Proton": 1.67262192369e-27,
    "Neutron": 1.67492749804e-27,
    "Higgs boson": 2.24e-25,
}


def rest_ev(mass):
    energy = mass * LIGHT_SPEED_M_S**2 / JOULES_PER_EV
    if not math.isfinite(energy) or energy <= 0:
        raise ValueError("Rest mass is outside the supported range.")
    return energy


def particle_mass_energy(mass, value, mode):
    """Return particle energies in eV and motion in SI, using the existing constants."""
    if not math.isfinite(mass) or mass <= 0 or not math.isfinite(value):
        raise ValueError("Enter finite numbers and select a particle with positive mass.")
    rest_energy = rest_ev(mass)
    if mode == FORWARD:
        if not 0 <= value < LIGHT_SPEED_M_S:
            raise ValueError(f"Velocity must be 0 ≤ v < c ({LIGHT_SPEED_M_S} m/s).")
        velocity = value
        beta = velocity / LIGHT_SPEED_M_S
        factor, _ = energy_factors(beta)
        gamma = 1 + factor
        kinetic_energy = rest_energy * factor
        total_energy = gamma * rest_energy
        if value > 0 and kinetic_energy == 0:
            raise ValueError("Velocity is too small for the supported numeric range.")
    elif mode == REVERSE:
        if value < rest_energy:
            raise ValueError(f"Total energy must be at least the rest energy: {rest_energy!r} eV.")
        total_energy = value
        kinetic_energy = total_energy - rest_energy
        gamma = total_energy / rest_energy
        # Stable near rest energy, and avoids squaring a potentially huge gamma.
        beta = min(1.0, math.sqrt((kinetic_energy / total_energy) * (1 + rest_energy / total_energy)))
        velocity = beta * LIGHT_SPEED_M_S
    else:
        raise ValueError("Select a valid calculation mode.")
    result = {
        "mass": mass, "velocity": velocity, "beta": beta, "gamma": gamma,
        "rest": rest_energy, "kinetic": kinetic_energy, "total": total_energy,
    }
    if not all(math.isfinite(number) for number in result.values()):
        raise ValueError("Values are outside the supported numeric range.")
    return result


@dataclass(frozen=True)
class Conversion:
    initial: float
    percent: float
    converted: float
    remaining: float
    energy: float
    full: float


def mass_conversion(mass_kg, percent):
    """The annihilation input includes both matter and antimatter."""
    if not math.isfinite(mass_kg) or mass_kg <= 0:
        raise ValueError("Initial mass must be positive and finite.")
    if not 0 <= percent <= 100:
        raise ValueError("Efficiency must be between 0 and 100%.")
    full = mass_kg * LIGHT_SPEED_M_S**2
    fraction = percent / 100
    converted = mass_kg * fraction
    if not math.isfinite(full) or (percent and not converted):
        raise ValueError("Mass or efficiency is outside the supported range.")
    return Conversion(mass_kg, percent, converted, mass_kg * ((100-percent)/100), full * fraction, full)


def slider_range(mode, value, precision, rest=0):
    """Choose bounds on entry, preset or mode changes. Hold them fixed during drags."""
    if mode == CONVERSION:
        if not precision:
            return 0., 100.
        if 0 < value <= CHEMICAL_MAX_PERCENT:
            return 0., CHEMICAL_MAX_PERCENT
        start = min(99., max(0., value - .5))
        return start, start + 1
    if mode == REVERSE:
        if precision:
            half = max(value - rest, rest * .001) * .05
            return max(rest, value-half), value + half
        return rest, max(3*rest, value*1.1)
    return 0., 1.
