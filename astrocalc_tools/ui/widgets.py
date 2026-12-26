"""Shared calculator fields, validation, and result controls."""

import math
import tkinter as tk
from tkinter import ttk

from ..core.preferences import get_preferences
from . import theme
from .appearance import pixels, responsive_grid


def read_number(field, name, *, positive=False):
    """Read a finite numeric value from an entry or a Tk variable."""
    try:
        value = float(field.get())
    except ValueError:
        raise ValueError(f"{name}: enter a number.") from None
    if positive and (not math.isfinite(value) or value <= 0):
        raise ValueError(f"{name}: enter a finite number greater than zero.")
    if not math.isfinite(value):
        raise ValueError(f"{name}: enter a finite number.")
    return value


class DetailsButton(ttk.Button):
    """Control an already gridded details panel, preserving its layout."""

    def __init__(self, parent, panel, *, style="Calc.Result.Astro.Details.TButton",
                 captions=("▸ Show details", "▾ Hide details")):
        self.panel = panel
        self.captions = captions
        super().__init__(parent, style=style, command=self.toggle)
        self.clear()

    def _set_open(self, opened):
        if opened:
            self.panel.grid()
        else:
            self.panel.grid_remove()
        self.configure(text=self.captions[1 if opened else 0])

    def toggle(self):
        self._set_open(not self.panel.winfo_manager())

    def clear(self):
        self._set_open(False)
        self.state(["disabled"])

    def ready(self, *, live=False):
        """Keep the current choice during live updates, otherwise use preferences."""
        self.state(["!disabled"])
        if not live:
            self._set_open(get_preferences(self).show_details)



def wrapping_label(parent, **options):
    """Make a label whose wrap length follows its allocated width."""
    label = ttk.Label(parent, width=1, wraplength=1, justify=tk.LEFT, **options)

    def fit(event):
        width = max(1, event.width - 4)
        if int(label.cget("wraplength")) != width:
            label.configure(wraplength=width)

    label.bind("<Configure>", fit)
    return label


class FieldError:
    """Show a wrapping message below the inputs only when validation fails."""

    def __init__(self, parent, row, *, columns=3, gap=6, style="Astro.Error.TLabel", **options):
        self.label = wrapping_label(parent, style=style, **options)
        self.label.grid(row=row, column=0, columnspan=columns, sticky="ew", pady=(gap, 0))
        self.label.grid_remove()

    def show(self, message):
        self.label.configure(text=str(message))
        self.label.grid()

    def clear(self):
        self.label.grid_remove()
        self.label.configure(text="")


def field_label(parent, row, title, *, pady=4):
    label = ttk.Label(parent, text=title, style="Astro.Panel.TLabel")
    label.grid(row=row, column=0, sticky="w", padx=(0, 8), pady=pady)
    return label


def quantity_field(parent, row, title, units, *, variable=None, width=8, unit_width=4, pady=4):
    """Create an entry with either a fixed unit or a read-only unit picker."""
    parent.columnconfigure(1, weight=1)
    label = field_label(parent, row, title, pady=pady)
    entry = ttk.Entry(parent, textvariable=variable, width=width, style="Astro.Panel.TEntry")
    entry.grid(row=row, column=1, sticky="ew", pady=pady)
    if isinstance(units, str):
        unit = ttk.Label(parent, text=units, style="Astro.Panel.TLabel")
    else:
        unit = ttk.Combobox(parent, values=tuple(units), width=unit_width, state="readonly",
                            style="Astro.Panel.TCombobox")
    unit.grid(row=row, column=2, padx=(6, 0))
    return label, entry, unit


def unit_row(parent, row, title, field, unit):
    """Place existing controls in a standard form row."""
    label = ttk.Label(parent, text=title)
    label.grid(row=row, column=0, sticky="w", padx=(0, 16), pady=6)
    field.grid(row=row, column=1, sticky="ew", pady=6)
    unit.grid(row=row, column=2, sticky="w", padx=(8, 0), pady=6)
    return label, field, unit



def layout_unit_fields(fields, width, *, stack_below=580):
    """Stack a field's label on narrow tabs, keeping its unit beside its entry."""
    for row, (label, entry, unit) in enumerate(fields):
        if width < pixels(label, stack_below):
            responsive_grid(label, row=row * 2, column=0, columnspan=3, padx=0)
            entry.grid_configure(row=row * 2 + 1, column=0, columnspan=2)
            unit.grid_configure(row=row * 2 + 1, column=2)
        else:
            responsive_grid(label, row=row, column=0, columnspan=1, padx=(0, 16))
            entry.grid_configure(row=row, column=1, columnspan=1)
            unit.grid_configure(row=row, column=2)


def filled_scale(parent, name, position, command, low, high):
    """Native slider with a live coloured track. Each tool has its own ttk image."""
    style = ttk.Style(parent)
    scale_style = f"{name}.Horizontal.TScale"
    track_element = f"{name}.trough"
    # Tk elements last for the interpreter lifetime, including tab reopens.
    app = parent.nametowidget(".")
    if not hasattr(app, "_astrocalc_tracks"):
        app._astrocalc_tracks = {}
    if name not in app._astrocalc_tracks:
        app._astrocalc_tracks[name] = tk.PhotoImage(master=app, width=1, height=1)
    track = app._astrocalc_tracks[name]
    if track_element not in style.element_names():
        style.element_create(track_element, 'image', track, width=1, height=1, sticky='we')
        native_thumb = ('Horizontal.Scale.slider', {'side': 'left', 'sticky': ''})
        trough = (track_element, {'sticky': 'nswe', 'children': [native_thumb]})
        style.layout(scale_style, [('Horizontal.Scale.focus', {'sticky': 'nswe', 'children': [trough]})])

    slider = ttk.Scale(parent, from_=low, to=high, orient="horizontal", variable=position,
                       command=command, takefocus=True, style=scale_style)
    pending_paint = None

    def paint_track():
        nonlocal pending_paint
        pending_paint = None
        left, _ = slider.coords(low)
        right, _ = slider.coords(high)
        if right - left < 3:
            return
        thumb, _ = slider.coords(position.get())
        height = max(3, pixels(slider, 6))
        width, depth = slider.winfo_width(), slider.winfo_height()
        if (track.width(), track.height()) != (width, depth):
            track.configure(width=width, height=depth)
        top = max(0, (depth-height)//2)
        track.put(theme.colors.panel, to=(0, 0, width, depth))
        track.put(theme.colors.edge, to=(left, top, right, top+height))
        if thumb > left:
            track.put(theme.colors.accent, to=(left, top, thumb, top+height))
        slider.event_generate('<Expose>')

    def schedule_paint(*_):
        nonlocal pending_paint
        # The native thumb coordinates settle after a resize. A drag can also
        # update both variables in a single event, so paint once at idle.
        if pending_paint is None:
            pending_paint = slider.after_idle(paint_track)

    def size_thumb(_event=None):
        c = theme.colors
        style.configure(scale_style, background=c.muted, bordercolor=c.edge, focuscolor=c.link,
                        sliderlength=pixels(slider, 16), arrowsize=pixels(slider, 20), gripsize=0)
        style.map(scale_style, background=[("active", c.link)])
        schedule_paint()

    theme.on_change(slider, size_thumb)
    slider.bind('<Configure>', schedule_paint)
    slider.bind('<<AstroScaleChanged>>', size_thumb)
    fill_trace = position.trace_add('write', schedule_paint)

    def remove_traces(_event):
        if pending_paint is not None:
            slider.after_cancel(pending_paint)
        position.trace_remove('write', fill_trace)

    slider.bind('<Destroy>', remove_traces)
    return slider
