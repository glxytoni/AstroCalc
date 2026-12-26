"""Shared type sizes and layout spacing for the active calculator tabs."""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk


def pixels(widget, base):
    """Convert a layout dimension at 100% into pixels at the current UI scale."""
    root = widget.nametowidget(".")
    return round(base * getattr(root, "_astrocalc_scale", 100) / 100)


def app_font(widget, points, weight="normal"):
    """Share a named font so existing labels and canvas text can resize in place."""
    root = widget.nametowidget(".")
    if not hasattr(root, "_astrocalc_fonts"):
        root._astrocalc_fonts = {}
    key = (points, weight)
    if key not in root._astrocalc_fonts:
        root._astrocalc_fonts[key] = tkfont.Font(
            root=root, font="TkDefaultFont",
        )
        root._astrocalc_fonts[key].configure(size=max(1, pixels(root, points)), weight=weight)
    return root._astrocalc_fonts[key]


def _dimensions(widget, value):
    items = value if isinstance(value, (tuple, list)) else widget.tk.splitlist(str(value))
    return tuple(widget.winfo_pixels(str(item)) for item in items)


def _padding_cache(widget):
    if not hasattr(widget, "_astrocalc_padding"):
        widget._astrocalc_padding = {}
    return widget._astrocalc_padding


def responsive_grid(widget, **options):
    """Grid a responsive row, remembering its current padding at the base scale."""
    for option in ("padx", "pady"):
        if option in options:
            base = _dimensions(widget, options[option])
            _padding_cache(widget)["grid", option] = base
            options[option] = tuple(pixels(widget, n) for n in base)
    widget.grid_configure(**options)


def bind_width(widget, callback):
    """Reflow an existing layout after either a resize or a change of UI scale."""
    widget.bind("<Configure>", lambda event: callback(event.width), add="+")
    widget.bind("<<AstroScaleChanged>>", lambda _event: callback(widget.winfo_width()), add="+")


def _scale_widget(widget, percent):
    manager = widget.winfo_manager()
    if getattr(widget, "_astrocalc_layout", None) == (percent, manager):
        return
    widget._astrocalc_layout = percent, manager
    cache = _padding_cache(widget)

    def scaled_options(group, options):
        changes = {}
        for name, value in options.items():
            current = _dimensions(widget, value)
            base = cache.setdefault((group, name), current)
            wanted = tuple(round(n * percent / 100) for n in base)
            if wanted != current:
                changes[name] = wanted[0] if len(wanted) == 1 else wanted
        return changes

    if isinstance(widget, (ttk.Frame, ttk.LabelFrame, ttk.Label, ttk.Button)):
        changes = scaled_options("widget", {"padding": widget.cget("padding")})
        if changes:
            widget.configure(**changes)
    elif isinstance(widget, (tk.Label, tk.Text)):
        changes = scaled_options("widget", {name: widget.cget(name) for name in ("padx", "pady")})
        if changes:
            widget.configure(**changes)

    if manager in ("grid", "pack"):
        info = widget.grid_info() if manager == "grid" else widget.pack_info()
        changes = scaled_options(manager, {key: info[key] for key in ("padx", "pady")})
        if changes:
            configure = widget.grid_configure if manager == "grid" else widget.pack_configure
            configure(**changes)


def _widgets(parent):
    yield parent
    for child in parent.winfo_children():
        yield from _widgets(child)


def scale_layout(parent):
    """Scale the static spacing of a newly built tab or a dynamically added row."""
    percent = getattr(parent.nametowidget("."), "_astrocalc_scale", 100)
    for widget in _widgets(parent):
        _scale_widget(widget, percent)


def apply_scale(root, percent):
    """Update the existing widget tree, retaining calculator values and diagram cameras."""
    first_call = not hasattr(root, "_astrocalc_scale")
    root._astrocalc_scale = percent
    for name, base in (("TkDefaultFont", 14), ("TkTextFont", 14), ("TkMenuFont", 13)):
        tkfont.nametofont(name, root=root).configure(size=max(1, pixels(root, base)))
    for (size, _weight), named_font in getattr(root, "_astrocalc_fonts", {}).items():
        named_font.configure(size=max(1, pixels(root, size)))

    style = ttk.Style(root)
    for name, points, weight in (
        ("Title.TLabel", 26, "bold"), ("Subtitle.TLabel", 13, "normal"),
        ("Category.TMenubutton", 15, "bold"), ("Footer.TLabel", 11, "normal"),
        ("ToolTitle.TLabel", 18, "bold"),
    ):
        style.configure(name, font=app_font(root, points, weight))
    style.configure("Category.TMenubutton", padding=(pixels(root, 20), pixels(root, 16)))

    if first_call:
        # New rocket stages, conversion rows and previously hidden details get the
        # current scale the first time the window manager displays them.
        def on_map(event):
            if isinstance(event.widget, tk.Widget):
                _scale_widget(event.widget, root._astrocalc_scale)
        root.bind("<Map>", on_map, add="+")
    scale_layout(root)
    for widget in _widgets(root):
        if widget.bind("<<AstroScaleChanged>>"):
            widget.event_generate("<<AstroScaleChanged>>")


def bind_split_view(viewport, left, right, *, stack_below, gap=12, stack_gap=10):
    """Use a 2:3 split for setup and plot, stacking them on smaller displays."""
    page = left.master

    def layout(width):
        stacked = width < pixels(viewport, stack_below)
        group = "" if stacked else "split"
        page.columnconfigure(0, weight=1 if stacked else 2, uniform=group)
        page.columnconfigure(1, weight=0 if stacked else 3, uniform=group)
        responsive_grid(left, row=0, column=0, sticky="new")
        responsive_grid(right, row=int(stacked), column=0 if stacked else 1, sticky="new",
                        padx=(0 if stacked else gap, 0), pady=(stack_gap if stacked else 0, 0))

    layout(viewport.winfo_width())
    bind_width(viewport, layout)
