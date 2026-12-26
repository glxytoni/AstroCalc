"""Application colors. Scientific color scales and photos are independent of appearance."""

from dataclasses import dataclass
import sys


@dataclass(frozen=True)
class Palette:
    sky_light: str
    sky_blue: str
    page: str
    panel: str
    card: str
    field: str
    ink: str
    muted: str
    edge: str
    link: str
    accent: str
    teal: str
    result: str
    result_heading: str
    heading: str
    button: str
    hover: str
    selection: str
    scroll: str
    disabled: str
    error: str
    warning: str
    booster: str
    guide: str
    icon: str
    before: str
    after: str


DARK = Palette(
    sky_light="#121d2b", sky_blue="#0c1420", page="#101722", panel="#182332",
    card="#172230", field="#202f42", ink="#e5edf6", muted="#afc0d3", edge="#35485f",
    link="#75baff", accent="#116bc4", teal="#66ddd6", result="#123338",
    result_heading="#194449", heading="#21354c", button="#1e2d40", hover="#283e56",
    selection="#174878", scroll="#415873", disabled="#879bae", error="#ff948a",
    warning="#ffbd78", booster="#352b1e", guide="#23585e", icon="#9ddffc",
    before="#53dafa", after="#ffb548",
)
LIGHT = Palette(
    sky_light="#f7fbff", sky_blue="#e2eff9", page="#edf5fb", panel="#f2f8fd",
    card="#ffffff", field="#ffffff", ink="#182a3e", muted="#52697d", edge="#aabed0",
    link="#075ab5", accent="#075ab5", teal="#125863", result="#e7f7f5",
    result_heading="#d8efed", heading="#dcecf9", button="#edf3f8", hover="#e4f2fd",
    selection="#d9ecfc", scroll="#cddfeb", disabled="#637487", error="#982e28",
    warning="#8a3820", booster="#fff8ea", guide="#c3e8e8", icon="#125863",
    before="#007c9d", after="#ac5700",
)


def resolve(appearance):
    if appearance == "system" and sys.platform == "win32":
        import winreg

        key = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as settings:
                light, _ = winreg.QueryValueEx(settings, "AppsUseLightTheme")
                return LIGHT if light else DARK
        except OSError:
            pass
    return LIGHT if appearance == "light" else DARK
