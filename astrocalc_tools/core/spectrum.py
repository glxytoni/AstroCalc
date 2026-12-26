"""Common wavelength convention for photon results and blackbody spectra."""

from math import inf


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
