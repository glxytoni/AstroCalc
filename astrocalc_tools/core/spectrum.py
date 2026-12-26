"""Common wavelength convention for photon results and blackbody spectra."""

from decimal import Decimal
from math import inf, nextafter


VISIBLE_START_NM = 400
VISIBLE_END_NM = 700

# Approximate bands, with the upper limit excluded in each case.
WAVELENGTH_BANDS_NM = (
    (0.01, "Gamma rays"),
    (10, "X-rays"),
    (VISIBLE_START_NM, "Ultraviolet"),
    (VISIBLE_END_NM, "Visible light"),
    (1_000_000, "Infrared"),
    (1_000_000_000, "Microwaves"),
    (inf, "Radio waves"),
)


def wavelength_region(wavelength_nm):
    """Classify a positive wavelength in nanometres."""
    if not wavelength_nm > 0:
        raise ValueError("Wavelength must be positive.")
    for upper, name in WAVELENGTH_BANDS_NM:
        if wavelength_nm < upper or upper == inf:
            return name


BAND_NAMES = tuple(name for _, name in WAVELENGTH_BANDS_NM)


def band_limits_m(index, wavelength):
    """Finite drawing bounds in metres, extending the open-ended outer bands as needed."""
    def metres(i):
        return float(Decimal(str(WAVELENGTH_BANDS_NM[i][0])) / 10**9)

    low = metres(index - 1) if index else min(1e-15, wavelength)
    high = metres(index) if index < len(BAND_NAMES) - 1 else max(1e4, wavelength)
    return low, high


def interpolate_band(index, low, high, fraction):
    """Map a marker position to metres, keeping the upper bound exclusive."""
    if fraction <= 0:
        return low
    if fraction >= 1:
        return high if index == len(BAND_NAMES) - 1 else nextafter(high, low)
    if BAND_NAMES[index] == "Visible light":
        return low + fraction * (high - low)
    return low * (high / low) ** fraction
