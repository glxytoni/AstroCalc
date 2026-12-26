"""Rocket engine presets and environment-dependent performance references."""

import math


ENGINE_ISP_PRESETS = {
    "Custom": None, "F-1": 263, "RS-25": 452,
    "J-2": 421, "RL10B-2": 465, "Merlin 1D": 311,
    "Merlin Vacuum": 348, "RD-180": 311.3, "RL10A-4-2": 450.5, "RS-68A": 362,
    "Raptor (350 s)": 350, "Hypergolic (320 s)": 320, "Vacuum Isp (380 s)": 380,
}

# Per-engine (thrust kN, Isp seconds, reference); approximate fixed endpoints.
# Missing atmosphere entries are intentionally unsupported, not extrapolated.
# F-1: https://ntrs.nasa.gov/api/citations/20040001677/downloads/20040001677.pdf
# RS-25: https://ntrs.nasa.gov/api/citations/20150016518/downloads/20150016518.pdf
# J-2: https://ntrs.nasa.gov/api/citations/20240002641/downloads/02-Systems_rev3.pdf
# RL10: https://www.nasa.gov/reference/space-launch-system-rl10-engine/
# Merlin: https://bulletin.incas.ro/files/alili_kaddouri_mokadem_alami__vol_16_iss_1.pdf
# RS-25 SL: https://www.l3harris.com/all-capabilities/rs-25-engine
# Merlin SL thrust: https://www.spacex.com/assets/media/falcon-users-guide-2025-05-09.pdf
# Merlin SL Isp: https://www.sjsu.edu/ae/docs/project-thesis/Anton%20Kulinich-S24.pdf
ENGINE_PERFORMANCE = {
    "F-1": {"Atmosphere": (6770.0, 263, "F-1, sea-level reference"),
            "Vacuum": (7776.0, 295.3, "F-1, vacuum reference")},
    "RS-25": {"Atmosphere": (1859.4, 366, "RS-25, sea-level reference"),
              "Vacuum": (2277.0, 452, "RS-25, vacuum / 109% reference")},
    "J-2": {"Vacuum": (1023.1, 421, "J-2, vacuum / 230,000 lbf reference")},
    "RL10B-2": {"Vacuum": (110.0, 465, "RL10B-2, vacuum reference")},
    "Merlin 1D": {"Atmosphere": (845.0, 282, "Merlin 1D, sea-level reference"),
                  "Vacuum": (914.0, 311, "Merlin 1D, vacuum reference")},
    # See the Falcon and Atlas sources in presets.py.
    "Merlin Vacuum": {"Vacuum": (935.0, 348, "Merlin Vacuum, vacuum reference")},
    "RD-180": {"Atmosphere": (3827.0, 311.3, "RD-180, sea-level reference"),
               "Vacuum": (4152.0, 337.8, "RD-180, vacuum reference")},
    "RL10A-4-2": {"Vacuum": (99.2, 450.5, "RL10A-4-2, vacuum reference")},
    # https://www.ulalaunch.com/about/heritage-rockets/delta-iv
    # https://www.ulalaunch.com/docs/default-source/rockets/delta-iv-user%27s-guide.pdf
    "RS-68A": {"Atmosphere": (3137.0, 362, "RS-68A, sea-level reference"),
               "Vacuum": (3545.0, 411.9, "RS-68A, vacuum reference")},
}


def engine_reference(engine, environment, blend_percent=50.0):
    """Select a fixed endpoint or an explicitly assumed linear blend of both."""
    if environment == "Estimated ascent":
        if not engine or not all(key in engine for key in ("Atmosphere", "Vacuum")):
            raise ValueError("Estimated ascent requires a preset with both sea-level and vacuum data.")
        if not math.isfinite(blend_percent) or not 0 <= blend_percent <= 100:
            raise ValueError("Ascent blend must be a finite percentage from 0 to 100.")
        sea, vacuum = engine["Atmosphere"], engine["Vacuum"]
        fraction = blend_percent / 100
        return (sea[0] + fraction * (vacuum[0] - sea[0]),
                sea[1] + fraction * (vacuum[1] - sea[1]),
                f"Estimated ascent, {blend_percent:g}% toward vacuum (assumed blend)")
    if not engine:
        return None
    if environment not in engine:
        raise ValueError("no atmospheric reference for this engine; select Vacuum or Custom.")
    return engine[environment]


def engine_count(text):
    """Parse the number of installed engines for a preset."""
    text = text.strip()
    if not text.isdecimal() or not 1 <= int(text) <= 30:
        raise ValueError("Engine count must be a whole number from 1 to 30.")
    return int(text)


def read_reference(name, environment, blend_text):
    """Ignore the blend control unless the selected conditions use it."""
    try:
        blend = float(blend_text) if environment == "Estimated ascent" else 50.0
    except ValueError:
        raise ValueError("Ascent blend must be a finite percentage from 0 to 100.") from None
    return engine_reference(ENGINE_PERFORMANCE.get(name), environment, blend)
