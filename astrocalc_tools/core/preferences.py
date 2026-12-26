"""Per-user AstroCalc settings and startup window geometry."""

from dataclasses import asdict, dataclass, replace
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile


APPEARANCES = {"dark": "Dark", "light": "Light", "system": "Follow system"}
UI_SCALES = (75, 85, 90, 100, 110, 125, 150)
WINDOW_MODES = {
    "remember": "Remember last size",
    "maximized": "Always start maximized",
    "default": "Use default size",
}
DEFAULT_SIZE = (900, 700)


@dataclass(frozen=True)
class Preferences:
    ui_scale: int = 100
    window_mode: str = "remember"
    show_details: bool = False
    last_width: int = DEFAULT_SIZE[0]
    last_height: int = DEFAULT_SIZE[1]
    last_maximized: bool = False
    appearance: str = "dark"


DEFAULTS = Preferences()


def settings_path():
    if os.name == "nt":
        directory = os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local"
    else:
        directory = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(directory) / "AstroCalcToolkit" / "settings.json"


def load_preferences(path=None):
    file = settings_path() if path is None else Path(path)
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return DEFAULTS
    if not isinstance(data, dict):
        return DEFAULTS

    scale = data.get("ui_scale")
    mode = data.get("window_mode")
    width = data.get("last_width")
    height = data.get("last_height")
    appearance = data.get("appearance")
    return Preferences(
        appearance=appearance if isinstance(appearance, str) and appearance in APPEARANCES else DEFAULTS.appearance,
        ui_scale=scale if type(scale) is int and scale in UI_SCALES else DEFAULTS.ui_scale,
        window_mode=mode if isinstance(mode, str) and mode in WINDOW_MODES else DEFAULTS.window_mode,
        show_details=data.get("show_details") is True,
        last_width=width if type(width) is int and width > 0 else DEFAULTS.last_width,
        last_height=height if type(height) is int and height > 0 else DEFAULTS.last_height,
        last_maximized=data.get("last_maximized") is True,
    )


def save_preferences(prefs, path=None):
    """Replace the settings file only after the complete JSON document has been written."""
    file = settings_path() if path is None else Path(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=file.parent, prefix=file.name + ".", suffix=".tmp", delete=False
        ) as temp:
            temp_path = Path(temp.name)
            json.dump(asdict(prefs), temp, indent=2)
            temp.write("\n")
        os.replace(temp_path, file)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def get_preferences(widget):
    """A calculator can also run directly under a plain Tk root."""
    return getattr(widget.nametowidget("."), "_astrocalc_preferences", DEFAULTS)


def set_preferences(widget, prefs):
    widget.nametowidget(".")._astrocalc_preferences = prefs


def _available_size(root):
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class MonitorInfo(ctypes.Structure):
            _fields_ = [
                ("size", wintypes.DWORD), ("monitor", wintypes.RECT),
                ("work", wintypes.RECT), ("flags", wintypes.DWORD),
            ]

        user32 = ctypes.windll.user32
        user32.MonitorFromWindow.restype = wintypes.HANDLE
        hwnd = wintypes.HWND(int(root.frame(), 0))
        monitor = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
        info = MonitorInfo()
        info.size = ctypes.sizeof(info)
        if monitor and user32.GetMonitorInfoW(wintypes.HANDLE(monitor), ctypes.byref(info)):
            # Tk takes client dimensions; leave room for the title bar, frame and menu.
            border = wintypes.RECT()
            if user32.AdjustWindowRectEx(ctypes.byref(border), 0x00CF0000, True, 0):  # WS_OVERLAPPEDWINDOW
                width = info.work.right - info.work.left - (border.right - border.left)
                height = info.work.bottom - info.work.top - (border.bottom - border.top)
                if width > 0 and height > 0:
                    return width, height
    return root.maxsize()


def _window_state(root):
    state = root.state()
    if state == "normal" and root.tk.call("tk", "windowingsystem") == "x11":
        if root.tk.getboolean(root.attributes("-zoomed")):
            return "zoomed"
    return state


def restore_window(root, prefs):
    """Apply the launch choice and remember the normal size even while maximized."""
    max_w, max_h = _available_size(root)
    min_w, min_h = root.minsize()
    min_w, min_h = min(min_w, max_w), min(min_h, max_h)
    root.minsize(min_w, min_h)
    size = DEFAULT_SIZE if prefs.window_mode == "default" else (prefs.last_width, prefs.last_height)
    width, height = min(max_w, max(min_w, size[0])), min(max_h, max(min_h, size[1]))
    root.geometry(f"{width}x{height}")
    root._astrocalc_normal_size = (width, height)
    zoomed = prefs.window_mode == "maximized" or (prefs.window_mode == "remember" and prefs.last_maximized)
    root._astrocalc_maximized = zoomed

    def track_size(event):
        if event.widget is not root:
            return
        state = _window_state(root)
        if state == "normal" and min(event.width, event.height) > 1:
            root._astrocalc_normal_size = (event.width, event.height)
            root._astrocalc_maximized = False
        elif state == "zoomed":
            root._astrocalc_maximized = True

    root.bind("<Configure>", track_size, add="+")
    if zoomed:
        if root.tk.call("tk", "windowingsystem") == "x11":
            root.attributes("-zoomed", True)
        else:
            root.state("zoomed")


def capture_window(root, prefs):
    if prefs.window_mode != "remember":
        return prefs
    width, height = root._astrocalc_normal_size
    state = _window_state(root)
    if state == "normal" and min(root.winfo_width(), root.winfo_height()) > 1:
        width, height = root.winfo_width(), root.winfo_height()
    zoomed = root._astrocalc_maximized if state in ("iconic", "withdrawn") else state == "zoomed"
    return replace(prefs, last_width=width, last_height=height, last_maximized=zoomed)


def save_window_geometry(root, active_prefs, path=None):
    """At exit, merge window state with the latest user choices saved to disk."""
    if active_prefs.window_mode != "remember":
        return
    latest = load_preferences(path)
    if latest.window_mode == "remember":
        save_preferences(capture_window(root, latest), path)
