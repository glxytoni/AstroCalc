"""Shared AstroCalc styles and live updates for custom Tk surfaces."""

import sys
import tkinter as tk
from tkinter import ttk

from ..core.preferences import get_preferences
from .appearance import app_font
from .palette import DARK, resolve


colors = DARK


def on_change(widget, refresh):
    """Paint now and on theme changes for the lifetime of this widget."""
    if not hasattr(widget, "_theme_callbacks"):
        widget._theme_callbacks = []
    widget._theme_callbacks.append(refresh)
    refresh()


def tint(widget, **roles):
    """Bind explicit widget options to palette fields where ttk styles can't be used."""
    def refresh():
        widget.configure(**{option: getattr(colors, role) for option, role in roles.items()})

    on_change(widget, refresh)
    return widget


def _refresh(widget):
    for callback in getattr(widget, "_theme_callbacks", ()):
        callback()
    if isinstance(widget, ttk.Combobox):
        # Tk creates a separate listbox on the first opening and reuses it.
        box = f"{widget}.popdown.f.l"
        if widget.tk.call("winfo", "exists", box):
            widget.tk.call(box, "configure", "-background", colors.field, "-foreground", colors.ink,
                           "-selectbackground", colors.accent, "-selectforeground", "white")
    for child in list(widget.children.values()):
        _refresh(child)


def _title_bar(app):
    if sys.platform == "win32":
        import ctypes

        try:
            hwnd = ctypes.c_void_p(int(app.frame(), 0))
            dark = ctypes.c_int(colors is DARK)
            # DWMWA_USE_IMMERSIVE_DARK_MODE. Older systems may ignore this.
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
        except (AttributeError, OSError, ValueError, tk.TclError):
            pass


def bind_title_bar(window):
    """Match the native title bar on first display and subsequent appearance changes."""
    window.bind("<Map>", lambda e: _title_bar(window) if e.widget is window else None, add="+")
    on_change(window, lambda: _title_bar(window))


def configure_theme(root):
    """Apply the saved preference without rebuilding tabs or resetting user input."""
    global colors
    app = root.nametowidget(".")
    mode = get_preferences(app).appearance
    style = ttk.Style(app)
    previous = getattr(app, "_astrocalc_theme", None)
    if mode == "system" and sys.platform == "win32" and not getattr(app, "_theme_timer", None):
        def poll():
            app._theme_timer = None
            configure_theme(app)
        app._theme_timer = app.after(3000, poll)
    elif mode != "system" and getattr(app, "_theme_timer", None):
        app.after_cancel(app._theme_timer)
        app._theme_timer = None

    colors = resolve(mode)
    key = (style.theme_use(), colors)
    if previous == key:
        return
    app._astrocalc_theme = key
    app.configure(background=colors.page)
    if previous is None:
        bind_title_bar(app)
    for option, value in (("background", colors.field), ("foreground", colors.ink),
                          ("selectBackground", colors.accent), ("selectForeground", "white")):
        app.option_add(f"*TCombobox*Listbox.{option}", value)
    _base_styles(style)
    _calculator_styles(app, style)
    _refresh(app)


def _base_styles(style):
    c = colors
    style.configure(".", background=c.page, foreground=c.ink, fieldbackground=c.field,
                    lightcolor=c.edge, darkcolor=c.edge, bordercolor=c.edge, focuscolor=c.link,
                    troughcolor=c.page, selectbackground=c.accent, selectforeground="white",
                    insertcolor=c.ink, arrowcolor=c.ink)
    style.map(".", background=[("disabled", c.page), ("active", c.hover)],
              foreground=[("disabled", c.disabled)])
    for name in ("TButton", "TMenubutton", "Toolbutton"):
        style.configure(name, background=c.button, foreground=c.ink, bordercolor=c.edge,
                        lightcolor=c.button, darkcolor=c.button, arrowcolor=c.ink)
        style.map(name, background=[("disabled", c.panel), ("pressed", c.selection), ("active", c.hover)],
                  bordercolor=[("focus", c.link), ("active", c.scroll)],
                  lightcolor=[("active", c.hover)], darkcolor=[("active", c.hover)],
                  foreground=[("disabled", c.disabled)])
    style.configure("Astro.Tools.TMenubutton", background=c.page, bordercolor=c.page,
                    lightcolor=c.page, darkcolor=c.page, relief="flat", width=-5, padding=(9, 3))
    for name in ("TEntry", "TCombobox", "TSpinbox", "Astro.Panel.TEntry", "Astro.Panel.TCombobox"):
        style.configure(name, background=c.field, fieldbackground=c.field, foreground=c.ink,
                        bordercolor=c.edge, lightcolor=c.field, darkcolor=c.field,
                        arrowcolor=c.ink, insertcolor=c.ink, selectbackground=c.accent,
                        selectforeground="white")
        style.map(name, fieldbackground=[("disabled", c.panel), ("readonly", c.field)],
                  background=[("active", c.hover), ("!disabled", c.field)],
                  lightcolor=[("!disabled", c.field)], darkcolor=[("!disabled", c.field)],
                  bordercolor=[("focus", c.link), ("active", c.scroll)],
                  foreground=[("disabled", c.disabled), ("!disabled", c.ink)],
                  selectbackground=[("!focus", c.field)], selectforeground=[("!focus", c.ink)])
    for name in ("TCheckbutton", "TRadiobutton"):
        style.configure(name, indicatorbackground=c.field, indicatorforeground=c.ink,
                        indicatormargin=3, upperbordercolor=c.edge, lowerbordercolor=c.edge)
        style.map(name, indicatorbackground=[("selected", c.accent), ("active", c.hover)],
                  indicatorforeground=[("selected", "white")])
    for name in ("TScrollbar", "Astro.Vertical.TScrollbar", "Horizontal.TScrollbar", "Vertical.TScrollbar"):
        style.configure(name, background=c.scroll, troughcolor=c.page, bordercolor=c.edge,
                        lightcolor=c.scroll, darkcolor=c.scroll, arrowcolor=c.ink)
        style.map(name, background=[("pressed", c.accent), ("active", c.link)])
    for name in ("TNotebook", "Astro.Page.TNotebook"):
        style.configure(name, background=c.page, bordercolor=c.edge, lightcolor=c.page, darkcolor=c.edge)
        tab = name + ".Tab"
        style.configure(tab, background=c.button, foreground=c.ink, bordercolor=c.edge,
                        lightcolor=c.button, darkcolor=c.edge, focuscolor=c.link, padding=(9, 4))
        style.map(tab, background=[("selected", c.panel), ("active", c.hover)],
                  bordercolor=[("selected", c.link)], lightcolor=[("selected", c.panel)],
                  foreground=[("selected", c.link)])
    style.configure("TSeparator", background=c.edge, bordercolor=c.edge)
    style.configure("Treeview", background=c.field, foreground=c.ink, fieldbackground=c.field)
    for name in ("ConversionCalc", "Magnitude", "SimpleCalc"):
        style.configure(f"{name}.Error.TLabel", foreground=c.error)


def _calculator_styles(root, style):
    c = colors
    style.configure("Calc.Result.TFrame", background=c.result)
    style.configure("Calc.Result.TLabel", background=c.result, foreground=c.ink)
    style.configure("Calc.Result.Astro.Details.TButton", background=c.result, lightcolor=c.result,
                    darkcolor=c.result, bordercolor=c.result)
    style.configure("Astro.Page.TFrame", background=c.page)
    style.configure("Astro.Page.TLabel", background=c.page, foreground=c.ink)
    style.configure("Astro.Page.ToolTitle.TLabel", background=c.page, foreground=c.ink,
                    font=app_font(root, 18, "bold"))
    style.configure("Astro.Heading.TLabel", background=c.page, foreground=c.ink,
                    font=app_font(root, 15, "bold"))
    style.configure("Astro.Page.TSeparator", background=c.edge, bordercolor=c.edge)

    style.configure("Astro.Panel.TFrame", background=c.panel)
    style.configure("Astro.Panel.TLabel", background=c.panel, foreground=c.ink)
    style.configure("Astro.Panel.TLabelframe", background=c.panel, relief="solid",
                    borderwidth=1, bordercolor=c.edge, lightcolor=c.edge, darkcolor=c.edge)
    style.configure("Astro.Panel.TLabelframe.Label", background=c.panel, foreground=c.ink,
                    font=app_font(root, 15, "bold"))
    style.configure("Astro.Result.TFrame", background=c.card)
    style.configure("Astro.Result.TLabel", background=c.card, foreground=c.ink)
    style.configure("Astro.Card.TFrame", background=c.card, relief="solid", borderwidth=1,
                    bordercolor=c.edge, lightcolor=c.edge, darkcolor=c.edge)
    style.configure("Astro.Accent.TFrame", background=c.teal)
    style.configure("Astro.Divider.TFrame", background=c.edge)
    style.configure("Astro.Value.TLabel", background=c.card, foreground=c.teal,
                    font=app_font(root, 15, "bold"))
    style.configure("Astro.Hero.TLabel", background=c.card, foreground=c.teal,
                    font=app_font(root, 21, "bold"))
    style.configure("Astro.Error.TLabel", background=c.panel, foreground=c.error)

    for name in ("Secondary", "Page"):
        button = f"Astro.{name}.TButton"
        style.configure(button, background=c.button, foreground=c.ink, bordercolor=c.edge,
                        lightcolor=c.button, darkcolor=c.button, focuscolor=c.link)
        style.map(button, background=[("disabled", c.page), ("pressed", c.selection),
                                      ("active", c.hover)],
                  foreground=[("disabled", c.disabled)])

    disclosure = "Astro.Details.TButton"
    style.configure(disclosure, background=c.page, foreground=c.ink, bordercolor=c.page, relief="flat",
                    lightcolor=c.page, darkcolor=c.page, focuscolor=c.link, borderwidth=0, padding=(4, 2))
    style.map(disclosure, foreground=[("disabled", c.disabled), ("active", c.link)])

    primary = "Astro.Primary.TButton"
    style.configure(primary, background=c.accent, foreground="white", bordercolor="#064e9c",
                    lightcolor=c.accent, darkcolor=c.accent, focuscolor="white",
                    font=app_font(root, 14, "bold"))
    style.map(primary, background=[("disabled", c.edge), ("pressed", "#064381"),
                                   ("active", "#0969c6")],
              foreground=[("disabled", c.disabled), ("!disabled", "white")])

    style.configure("Value.Calc.Result.TLabel", background=c.result, foreground=c.teal)
    style.configure("Error.Astro.Page.TLabel", foreground=c.error)
    style.configure("Redshift.Horizontal.TProgressbar", background=c.teal, troughcolor=c.result,
                    bordercolor=c.edge, lightcolor=c.teal, darkcolor=c.teal)
    for name in ("Gravity.Mode.Toolbutton", "Orbit.Mode.Toolbutton", "Magnitude.Mode.Toolbutton",
                 "Kinetic.Mode.Toolbutton", "MassEnergy.Mode.Toolbutton"):
        style.configure(name, background=c.button, foreground=c.ink)
        style.map(name, background=[("selected", c.accent), ("active", c.hover)],
                  foreground=[("selected", "white")])
    for name in ("Orbit.Panel.TCheckbutton", "Solar.Panel.TCheckbutton", "Irradiance.TCheckbutton",
                 "Rocket.Page.TCheckbutton", "Kinetic.Panel.TCheckbutton", "MassEnergy.Panel.TCheckbutton"):
        surface = c.page if name == "Rocket.Page.TCheckbutton" else c.panel
        style.configure(name, background=surface, foreground=c.ink)
        style.map(name, background=[("active", surface)])
    style.configure("Rocket.Card.TFrame", background=c.result, borderwidth=1, relief="solid",
                    bordercolor=c.edge, lightcolor=c.edge, darkcolor=c.edge)
    for group, surface in (("Rocket.Results", c.result), ("Rocket.Booster", c.booster)):
        style.configure(f"{group}.TFrame", background=surface)
        style.configure(f"{group}.TLabel", background=surface, foreground=c.ink)
    for group, surface in (("Rocket", c.result), ("Rocket.Booster", c.booster)):
        style.configure(f"{group}.Astro.Details.TButton", background=surface, foreground=c.ink,
                        lightcolor=surface, darkcolor=surface, bordercolor=surface)


def calculator_section(parent, title, *, result=False, status=None, controls=None):
    """Create a bordered section with a tinted heading and an optional status."""
    panel = ttk.Frame(parent, style="Astro.Card.TFrame", padding=1)
    panel.columnconfigure(0, weight=1)
    background = "result_heading" if result else "heading"
    heading = tint(tk.Frame(panel), bg=background)
    heading.grid(sticky="ew")
    heading.columnconfigure(0, weight=1)
    caption = tk.Label(heading, text=title, anchor="w", font=app_font(parent, 15, "bold"), padx=10, pady=4)
    panel.heading_label = caption
    tint(caption, bg=background, fg="ink").grid(row=0, column=0, sticky="ew")
    if status is not None:
        badge = tk.Label(heading, textvariable=status, font=app_font(parent, 12, "bold"), padx=10)
        tint(badge, bg=background, fg="teal").grid(row=0, column=1)
    if controls is not None:
        controls(heading)
    body = ttk.Frame(panel, style="Calc.Result.TFrame" if result else "Astro.Panel.TFrame", padding=(12, 8))
    body.grid(row=1, column=0, sticky="ew")
    return panel, body


def paint_page_background(viewport, page):
    """Paint matching diagonal bands behind the scrollable content and its empty margin."""
    # Canvas graphics stay behind child windows when a notebook tab is remapped.
    surfaces = (viewport, page)
    count = 32
    bands = [[surface.create_polygon(0, 0, 0, 0, 0, 0, outline="")
              for _ in range(count)] for surface in surfaces]

    def repaint():
        start = page.winfo_rgb(colors.sky_light)
        end = page.winfo_rgb(colors.sky_blue)
        for surface, polygons in zip(surfaces, bands):
            surface.configure(background=colors.sky_light)
            for i, polygon in enumerate(polygons):
                rgb = (round((a + (b - a) * i / (count - 1)) / 257) for a, b in zip(start, end))
                surface.itemconfigure(polygon, fill="#{:02x}{:02x}{:02x}".format(*rgb))

    on_change(page, repaint)
    last_size = None

    def draw(_event):
        nonlocal last_size
        width = max(viewport.winfo_width(), page.winfo_width())
        height = max(viewport.winfo_height(), page.winfo_height())
        if (width, height) == last_size:
            return
        last_size = (width, height)
        step = 2 * width / count
        for surface, polygons in zip(surfaces, bands):
            for index, polygon in enumerate(polygons):
                left = index * step
                right = (index + 1) * step
                surface.coords(polygon, left, 0, right, 0, right - width, height, left - width, height)

    viewport.bind("<Configure>", draw, add="+")
    page.bind("<Configure>", draw, add="+")
