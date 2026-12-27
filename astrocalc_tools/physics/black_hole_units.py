"""Display scales for Schwarzschild distances. All inputs are metres."""
import math

from ..core.constants import LIGHT_SPEED_M_S
from ..core.formatting import SI_PREFIXES, format_number
from ..core.units import AU_M, LIGHT_YEAR_M, SECONDS_PER_DAY


ASTRONOMICAL = (
    (LIGHT_YEAR_M, LIGHT_YEAR_M, "ly"),
    (1000 * AU_M, LIGHT_SPEED_M_S * SECONDS_PER_DAY, "light-days"),
    (AU_M, AU_M, "AU"),
    (60 * LIGHT_SPEED_M_S, 60 * LIGHT_SPEED_M_S, "light-min"),
    (LIGHT_SPEED_M_S, LIGHT_SPEED_M_S, "light-sec"),
)
METRIC = ((1e18, "Pkm"), (1e15, "Tkm"), (1e12, "Gkm"), (1e9, "Mkm"), (1e3, "km"))


def mass_text(value):
    """Compact editable display in the selected mass unit, independent of stored precision."""
    if value >= 1e6 or value < 1e-3:
        mantissa, exponent = f"{value:.6e}".split("e")
        return f"{mantissa}e{int(exponent)}"
    return f"{value:.6f}".rstrip("0").rstrip(".")


def display_unit(value):
    for minimum, scale, unit in ASTRONOMICAL:
        if value >= minimum:
            return scale, unit
    if value >= 1000:
        return 1000, "km"
    exponent = 3 * math.floor(math.log10(value) / 3)
    if value < 10**exponent:
        exponent -= 3
    if exponent not in SI_PREFIXES:
        return 1, "m"
    return 10**exponent, SI_PREFIXES[exponent] + "m"


def rounded(value):
    if value >= 1e6 or value < .001:
        return format_number(value, precision=4, scientific=True)
    return f"{value:,.3f}"


def distance(value, precise=False):
    scale, unit = display_unit(value)
    scaled = value / scale
    if precise:
        return f"{format_number(scaled, precision=9)} {unit}"
    return f"{rounded(scaled)} {unit}"


def metric_equivalent(value):
    """Return a second line only for distances shown in astronomical units."""
    if value < LIGHT_SPEED_M_S:
        return ""
    for scale, unit in METRIC:
        if value >= scale:
            return f"{rounded(value / scale)} {unit}"
