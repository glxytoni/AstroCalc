"""Photon energy, momentum, period and spectrum classification."""

import math
from dataclasses import dataclass
from decimal import Decimal

from ..core.constants import JOULES_PER_EV, LIGHT_SPEED_M_S, PLANCK_J_S
from ..core.formatting import format_si_quantity
from ..core.spectrum import wavelength_region


def photon_energy(wavelength):
    """Return photon energy in joules and electronvolts for a wavelength in metres."""
    frequency = LIGHT_SPEED_M_S / wavelength
    energy_j = PLANCK_J_S * frequency
    return energy_j, energy_j / JOULES_PER_EV


def spectrum_name(wavelength):
    """Translate the photon calculator's metre input to the shared nanometre scale."""
    return wavelength_region(float(Decimal(str(wavelength)) * 10**9))


def photon_results(wavelength):
    """Format energy, momentum and wave period for a positive wavelength in metres."""
    energy_j, energy_ev = photon_energy(wavelength)
    frequency = LIGHT_SPEED_M_S / wavelength
    if not all(math.isfinite(v) and v > 0 for v in (energy_j, energy_ev, frequency)):
        raise ValueError("Wavelength is outside the supported numeric range.")

    period_s = wavelength / LIGHT_SPEED_M_S
    # SI momentum can be smaller than the minimum float at very long wavelengths.
    momentum_si = Decimal(str(PLANCK_J_S)) / Decimal(str(wavelength))
    energy = format_si_quantity(energy_ev, "eV")
    # For a photon, p = E/c, so the same number gives momentum in eV/c.
    answers = (
        energy, f"{energy}/c", format_si_quantity(period_s, "s"),
    )
    wavelength_text = format_si_quantity(wavelength, "m")
    wavelength_m = f"{wavelength:.6g} m"
    if wavelength_text != wavelength_m:
        wavelength_text += f" ({wavelength_m})"
    details = (
        f"Photon energy: {energy_ev:.6g} eV\n"
        f"In joules: {energy_j:.6e} J\n"
        f"Spectrum: {spectrum_name(wavelength)}\n\n"
        f"Wavelength: {wavelength_text}\n"
        f"Frequency: {frequency:.6e} Hz\n"
        f"Photon momentum: {momentum_si:.6e} kg·m/s\n"
        f"Wave period: {period_s:.6e} s\n\n"
        f"Energy: {energy_ev / 1e-9:.6g} neV\n"
        f"Energy: {energy_ev / 1e3:.6g} keV\n"
        f"Energy: {energy_ev / 1e6:.6g} MeV\n"
        f"Energy: {energy_ev / 1e9:.6g} GeV\n"
        f"Energy: {energy_ev / 1e12:.6g} TeV\n\n"
        "In vacuum, frequency f = c / λ and photon energy E = h × f.\n"
        "Photon momentum p = h / λ = E / c. Wave period T = 1 / f."
    )
    return answers, details


def positive(value):
    if not math.isfinite(value) or value <= 0:
        raise ValueError("Value outside the supported positive range.")
    return value


def wavelength_from(quantity, value):
    """Convert a positive SI input to vacuum wavelength in metres."""
    positive(value)
    if quantity == "Frequency":
        return positive(LIGHT_SPEED_M_S / value)
    if quantity == "Energy":
        return positive(PLANCK_J_S * LIGHT_SPEED_M_S / value)
    if quantity != "Wavelength":
        raise ValueError("Unknown photon quantity.")
    return value


@dataclass(frozen=True)
class Flux:
    rate: float
    count: float
    energy: float


def photon_flux(wavelength, power, duration):
    """Mean emission rate, photon count and radiant energy for constant optical power."""
    joules, _ = photon_energy(positive(wavelength))
    positive(power)
    positive(duration)
    rate = positive(power / positive(joules))
    return Flux(rate, positive(rate * duration), positive(power * duration))


def build_photon_tab(root, *, header=None):
    from .photon_tab import PhotonTab
    return PhotonTab(root, header)
