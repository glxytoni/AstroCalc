"""Photon energy, momentum, period and spectrum classification."""

import math
from decimal import Decimal

from ..core.constants import JOULES_PER_EV, LIGHT_SPEED_M_S, PLANCK_J_S
from ..core.formatting import format_si_quantity
from ..core.spectrum import wavelength_region
from ..ui.forms import build_single_input_form


def photon_energy(wavelength):
    """Return photon energy in joules and electronvolts for a wavelength in metres."""
    frequency = LIGHT_SPEED_M_S / wavelength
    energy_j = PLANCK_J_S * frequency
    return energy_j, energy_j / JOULES_PER_EV


def spectrum_name(wavelength):
    """Translate the photon calculator's metre input to the shared nanometre scale."""
    return wavelength_region(wavelength * 1e9)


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


def build_photon_tab(root):
    build_single_input_form(
        root, "Calculate photon energy, momentum, and wave period from the wavelength in vacuum.",
        "Wavelength", "m", ("Photon energy", "Photon momentum", "Wave period"), photon_results,
        "Example: 5e-7 m = 500 nm. Scientific notation is supported.",
    )
