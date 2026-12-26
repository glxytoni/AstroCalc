"""Responsive plot sizing and mouse navigation for AstroCalc canvases."""

import tkinter as tk
from tkinter import ttk

from .appearance import bind_width, pixels
from .scrolling import bind_plot_zoom


def plot_height(canvas, width, ratio=0.75, minimum=260, maximum=540):
    """Keep the aspect ratio within the plot's scaled height limits."""
    return max(pixels(canvas, minimum), min(pixels(canvas, maximum), round(width * ratio)))


def bind_plot_resize(canvas, draw, *, height=None, delay=0):
    """Resize and redraw on window and scale changes. Return a pending draw canceller."""
    pending = None

    def cancel(_event=None):
        nonlocal pending
        if pending is not None:
            canvas.after_cancel(pending)
            pending = None

    def render():
        nonlocal pending
        pending = None
        draw()

    def resize(width):
        nonlocal pending
        if height is not None:
            desired = height(width)
            if int(canvas["height"]) != desired:
                canvas.configure(height=desired)
        if delay:
            cancel()
            pending = canvas.after(delay, render)
        else:
            draw()

    bind_width(canvas, resize)
    if delay:
        canvas.bind("<Destroy>", cancel, add="+")
    return cancel


class PlotCamera:
    """Pan and zoom a plot without changing its underlying data.

    base_view returns (origin_x, origin_y, pixels_per_unit) at 100%, or None
    for an empty plot. Use one pixel per unit for screen-relative panning.
    The camera uses canvas coordinates, with positive y pointing down.
    """

    def __init__(self, canvas, base_view, draw, *, limits=(0.01, 100)):
        self.canvas = canvas
        self.base_view = base_view
        self.draw = draw
        self.limits = limits
        self.zoom = 1.0
        self.percent = tk.StringVar(canvas, "100%")
        self._x = self._y = 0.0
        self._drag = None
        bind_plot_zoom(canvas, self.zoom_at)
        canvas.bind("<ButtonPress-1>", self._begin_pan)
        canvas.bind("<B1-Motion>", self._pan)
        canvas.bind("<ButtonRelease-1>", self.end_pan)

    def transform(self):
        """Return the projected origin and scale for a nonempty plot."""
        cx, cy, unit = self.base_view()
        scale = unit * self.zoom
        return cx - self._x * scale, cy - self._y * scale, scale

    def reset(self, *, zoom=1.0, center_x=0.0):
        self.end_pan()
        self._x, self._y = center_x, 0.0
        self._set_zoom(zoom)

    def copy_view_from(self, other):
        """Transfer the centre in plot coordinates, independent of canvas size."""
        self.end_pan()
        self._x, self._y = other._x, other._y
        self._set_zoom(other.zoom)

    def _set_zoom(self, zoom):
        self.zoom = zoom
        self.percent.set(f"{zoom:.0%}")
        self.draw()

    def zoom_at(self, factor, x=None, y=None):
        view = self.base_view()
        if view is None:
            return
        cx, cy, unit = view
        lower, upper = self.limits
        zoom = min(upper, max(lower, self.zoom * factor))
        # Keep the point under the pointer fixed. Toolbar buttons zoom centrally.
        delta = 1 / (unit * self.zoom) - 1 / (unit * zoom)
        if x is not None:
            self._x += (x - cx) * delta
        if y is not None:
            self._y += (y - cy) * delta
        self._set_zoom(zoom)

    def _begin_pan(self, event):
        if self.base_view() is not None:
            self._drag = event.x, event.y
            self.canvas.configure(cursor="fleur")

    def _pan(self, event):
        if self._drag is None:
            return
        view = self.base_view()
        if view is None:
            return
        scale = view[2] * self.zoom
        self._x -= (event.x - self._drag[0]) / scale
        self._y -= (event.y - self._drag[1]) / scale
        self._drag = event.x, event.y
        self.draw()

    def end_pan(self, _event=None):
        self._drag = None
        self.canvas.configure(cursor="hand2")

    def add_controls(self, parent, fit_label, fit=None):
        """Leave columns after the percentage available for plot-specific controls."""
        actions = (("−", lambda: self.zoom_at(0.8)), ("+", lambda: self.zoom_at(1.25)),
                   (fit_label, fit or self.reset))
        for column, (title, command) in enumerate(actions):
            ttk.Button(parent, text=title, width=3 if column < 2 else 8, command=command,
                       style="Astro.Secondary.TButton").grid(row=0, column=column, padx=(0, 4))
        ttk.Label(parent, textvariable=self.percent, style="Astro.Panel.TLabel").grid(row=0, column=3)
