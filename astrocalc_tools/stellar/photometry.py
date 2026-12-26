"""Distance modulus and approximate visual photometry of thermal sources."""

import math
from functools import lru_cache

from ..catalogue.models import SUN_ID
from ..catalogue.objects import OBJECTS_BY_ID
from ..core.constants import SECOND_RADIATION_NM_K, SOLAR_LUMINOSITY_W
from ..core.units import LIGHT_YEARS_PER_PARSEC, LUMINOSITY_UNITS_W


SOLAR_TEMPERATURE = OBJECTS_BY_ID[SUN_ID].evolution.temperature_k
SOLAR_MV = 4.83

# Approximate apparent visual magnitudes as seen from Earth. The two planets
# are bright reference cases, not predictions for today's observing geometry.
# https://www.skyatnightmagazine.com/space-science/stellar-magnitudes-how-measure-star-brightness
# https://assets.cambridge.org/97805216/34052/excerpt/9780521634052_excerpt.pdf
REFERENCES = {
    "Sun": -26.74, "Full Moon": -12.74,
    "Venus (brightest)": -4.70, "Jupiter (brightest)": -2.90,
    "Sirius": -1.46, "Vega": 0.03, "Polaris": 1.98,
}
LIMIT = "Naked-eye limit"
NAKED_EYE_MAG = 6.0
CLOSEST = "Closest match"
CUSTOM = "Custom magnitude"

# Bessell (1990), standard V passband, 470–700 nm in 10 nm steps.
# https://doi.org/10.1086/132749
# https://github.com/desihub/speclite/blob/main/speclite/data/filters/bessell-V.ecsv
_V_RESPONSE = (
    0, .030, .163, .458, .780, .967, 1, .973, .898, .792, .684, .574,
    .461, .359, .270, .197, .135, .081, .045, .025, .017, .013, .009, 0,
)


@lru_cache(maxsize=64)
def _log_visual_fraction(temperature):
    """ln of the V-weighted Planck integral divided by T⁴, up to a common factor."""
    if temperature <= 0 or not math.isfinite(temperature):
        raise ValueError("Temperature must be positive and finite.")
    # Evaluate in log space to keep the Wien tail and large temperatures stable.
    terms = []
    for i, weight in enumerate(_V_RESPONSE):
        if weight:
            nm = 470 + i * 10
            x = (SECOND_RADIATION_NM_K / nm) / temperature
            terms.append(math.log(weight) - 5 * math.log(nm) - x - math.log(-math.expm1(-x)))
    largest = max(terms)
    if not math.isfinite(largest):
        raise ValueError("Temperature is outside the supported numeric range.")
    return largest + math.log(sum(math.exp(t - largest) for t in terms)) - 4 * math.log(temperature)


def _distance(distance, light_years):
    if not math.isfinite(distance) or distance <= 0:
        raise ValueError("Distance must be a finite number greater than zero.")
    pc = distance / LIGHT_YEARS_PER_PARSEC if light_years else distance
    ly = pc * LIGHT_YEARS_PER_PARSEC
    if not math.isfinite(ly) or pc <= 0:
        raise ValueError("Distance is outside the supported numeric range.")
    return 5 * (math.log10(pc) - 1), pc, ly


def magnitude_results(apparent, distance, *, light_years=False):
    """Return absolute magnitude, distance modulus, distance in pc and distance in ly."""
    if not math.isfinite(apparent):
        raise ValueError("Apparent magnitude must be a finite number.")
    modulus, pc, ly = _distance(distance, light_years)
    absolute = apparent - modulus
    if not math.isfinite(absolute):
        raise ValueError("Values are outside the supported numeric range.")
    return absolute, modulus, pc, ly


def luminosity_results(power, unit, distance, temperature=SOLAR_TEMPERATURE, *, light_years=False):
    """Return apparent and absolute V magnitudes, modulus and distances in pc and ly."""
    if unit not in LUMINOSITY_UNITS_W or not math.isfinite(power) or power <= 0:
        raise ValueError("Enter a positive, finite luminosity in W or L☉.")
    modulus, pc, ly = _distance(distance, light_years)
    log_luminosity = math.log10(power) + math.log10(LUMINOSITY_UNITS_W[unit] / SOLAR_LUMINOSITY_W)
    log_fraction = _log_visual_fraction(temperature) - _log_visual_fraction(SOLAR_TEMPERATURE)
    absolute = SOLAR_MV - 2.5 * (log_luminosity + log_fraction / math.log(10))
    if not math.isfinite(absolute):
        raise ValueError("These inputs exceed the supported magnitude range.")
    return absolute + modulus, absolute, modulus, pc, ly


def comparison_target(choice, apparent, custom=None):
    if choice == CLOSEST:
        choice = min(REFERENCES, key=lambda name: abs(REFERENCES[name] - apparent))
    if choice == CUSTOM:
        if custom is None or not math.isfinite(custom):
            raise ValueError("Enter a finite comparison magnitude.")
        return "Custom", custom
    if choice == LIMIT:
        return LIMIT, NAKED_EYE_MAG
    return choice.split(" (")[0], REFERENCES[choice]


def brightness_ratio(apparent, reference):
    """Format the flux ratio without rounding a very faint object down to zero."""
    exponent = 0.4 * (reference - apparent)
    if not math.isfinite(exponent):
        raise ValueError("The magnitude difference is outside the supported range.")
    if -2 <= exponent < 4:
        return f"{10**exponent:,.{3 if exponent < -1 else 2}f}×"
    if abs(exponent) > 1e6:
        return f"10^({exponent:.3g})×"
    n = math.floor(exponent)
    return f"{10**(exponent - n):.3g}e{n:+d}×"
