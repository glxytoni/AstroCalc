"""Number, duration and SI-prefix formatting for physical quantities."""

from decimal import Decimal

from .units import SECONDS_PER_DAY


SI_PREFIXES = {
    -30: "q", -27: "r", -24: "y", -21: "z", -18: "a", -15: "f", -12: "p",
    -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G", 12: "T",
    15: "P", 18: "E", 21: "Z", 24: "Y", 27: "R", 30: "Q",
}


def format_si_quantity(value, unit):
    """Pick a prefix after rounding so that 999.9999 W displays as 1 kW."""
    rounded = Decimal(f"{value:.6g}")
    exponent = (rounded.adjusted() // 3) * 3
    if exponent not in SI_PREFIXES:
        return f"{value:.6g} {unit}"
    scaled = rounded.scaleb(-exponent).normalize()
    return f"{scaled:f} {SI_PREFIXES[exponent]}{unit}"


_SUPERSCRIPT = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def format_number(value, *, precision=8, scientific=False):
    """Group ordinary values and use superscript exponents outside the display range."""
    rounded = Decimal(f"{value:.{precision}g}").normalize()
    exponent = rounded.adjusted()
    if not scientific and -4 <= exponent < precision:
        return f"{rounded:,f}"
    return f"{rounded.scaleb(-exponent):f} × 10{str(exponent).translate(_SUPERSCRIPT)}"


def format_duration(seconds, *, show_days=False):
    """Round once before splitting a duration into hours, minutes and seconds."""
    whole = round(seconds)
    days, remainder = divmod(whole, SECONDS_PER_DAY) if show_days else (0, whole)
    hours, remainder = divmod(remainder, 3600)
    minutes, seconds = divmod(remainder, 60)
    prefix = f"{days} d " if days else ""
    return f"{prefix}{hours:,} h {minutes:02d} min {seconds:02d} s"


def format_conversion_value(value):
    """Keep readable conversions decimal; retain small/large ones in scientific notation."""
    if value == 0:
        return "0"
    if 0.001 <= abs(value) < 1000:
        formatted = f"{value:.6g}"
        # Rounding must not turn an eligible value into a four-digit result.
        return str(value) if abs(float(formatted)) >= 1000 else formatted
    return f"{value:.6e}"


def visible_conversions(conversions, base_unit):
    """Select the requested range, with a base-unit fallback (including zero)."""
    readable = [row for row in conversions if 0.001 <= abs(row[1]) < 1000]
    return readable or [next(row for row in conversions if row[2] == base_unit)]


def format_orbital_speed(m_s, *, signed=False, precision=3):
    """Keep small-body speeds readable when kilometres per second would round to zero."""
    sign = "+" if signed else ""
    if 0 < abs(m_s) < 1:
        return f"{m_s:{sign}.4g} m/s"
    return f"{m_s / 1000:{sign},.{precision}f} km/s"
