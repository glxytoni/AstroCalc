"""Display the chromaticity of a thermal emitter using a fixed D65 sRGB white point.

CIE_xyz_1931_2deg.csv is the unmodified CIE 1931 standard observer table.
© International Commission on Illumination (CIE), 2019.
https://doi.org/10.25039/CIE.DS.xvudnb9b
Licensed under CC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/
"""

import csv
import math
from functools import lru_cache

from ..assets import DATA
from ..core.constants import SECOND_RADIATION_NM_K


@lru_cache(maxsize=1)
def _observer_table():
    path = DATA / "CIE_xyz_1931_2deg.csv"
    with path.open(encoding="ascii", newline="") as source:
        return tuple(tuple(map(float, row)) for row in csv.reader(source))


def blackbody_srgb(temperature):
    """Integrate Planck Bλ against the 1 nm observer table and return a Tk hex color."""
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("Enter a positive, finite temperature.")

    samples = _observer_table()
    red_nm = samples[-1][0]
    red_factor = SECOND_RADIATION_NM_K / red_nm
    red_term = math.expm1(-red_factor / temperature)
    x = y = z = 0.0
    for wavelength, x_bar, y_bar, z_bar in samples:
        # Bλ/B830 cancels absolute brightness. This form also works in the Wien
        # and Rayleigh–Jeans limits without exponentiating a large positive value.
        factor = SECOND_RADIATION_NM_K / wavelength
        ratio = math.exp((red_factor - factor) / temperature)
        power = (red_nm / wavelength) ** 5 * ratio * (red_term / math.expm1(-factor / temperature))
        x += power * x_bar
        y += power * y_bar
        z += power * z_bar

    # XYZ to linear sRGB. Normalize exposure and clip out-of-gamut negative channels.
    linear = (3.2406*x - 1.5372*y - 0.4986*z,
              -0.9689*x + 1.8758*y + 0.0415*z,
              0.0557*x - 0.2040*y + 1.0570*z)
    peak = max(linear)
    channels = []
    for value in linear:
        level = max(0.0, value) / peak
        encoded = 12.92 * level if level <= 0.0031308 else 1.055 * level ** (1 / 2.4) - 0.055
        channels.append(round(255 * encoded))
    return "#{:02X}{:02X}{:02X}".format(*channels)


def color_description(temperature):
    """Short approximate appearance labels for the continuously calculated swatch."""
    for upper, label in ((1400, "Deep red"), (2200, "Red-orange"), (3400, "Orange"),
                         (4600, "Golden white"), (6100, "Warm white"), (7000, "White"),
                         (9500, "Cool white")):
        if temperature < upper:
            return label
    return "Blue-white"
