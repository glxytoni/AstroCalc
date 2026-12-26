"""Scale drawing of a spherical primary and its two Roche limits."""

import math
import tkinter as tk
from tkinter import ttk

from ..catalogue.models import SATURN_ID
from ..ui.appearance import app_font, pixels
from ..ui.plots import PlotCamera, bind_plot_resize, plot_height


RIGID_COLOR = "#ffba55"
FLUID_COLOR = "#53dbea"


class RocheView(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Astro.Panel.TFrame")
        self.columnconfigure(0, weight=1)
        self.radii = None
        self.primary = None
        canvas = self.canvas = tk.Canvas(self, bg="#101822", width=1, height=pixels(self, 360),
                                          highlightthickness=0, cursor="hand2")
        canvas.grid(row=0, sticky="ew")
        bar = ttk.Frame(self, style="Astro.Panel.TFrame")
        bar.grid(row=1, sticky="ew", pady=(8, 4))
        self.camera = PlotCamera(canvas, self._base_view, self._draw, limits=(0.1, 20))
        self.camera.add_controls(bar, "Fit view")
        ttk.Label(self, text="Wheel to zoom · Drag to pan", style="Astro.Panel.TLabel").grid(row=2, sticky="w")
        bind_plot_resize(canvas, self._draw, height=lambda width: plot_height(canvas, width, 0.78, 250))

    def set_limits(self, primary, radius, rigid, fluid):
        extent = max(radius, fluid)
        self.primary = primary
        self.radii = tuple(r / extent for r in (radius, rigid, fluid))
        self.camera.reset()

    def clear(self):
        self.radii = None
        self.camera.reset()

    def _base_view(self):
        if self.radii is None:
            return None
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        padding = pixels(self, 16)
        gutter = min(w / 3, app_font(self, 11).measure("Fluid limit") + 2 * padding)
        return (w - gutter) / 2, h / 2, 1.0

    def _draw(self):
        canvas = self.canvas
        canvas.delete("all")
        if self.radii is None:
            return
        cx, cy, zoom = self.camera.transform()
        # The unpanned centre excludes the gutter reserved for both labels.
        half_width, half_height, _ = self._base_view()
        extent = max(1, min(half_width, half_height) - pixels(self, 16))
        body, rigid, fluid = (r * extent * zoom for r in self.radii)
        color = self.primary.color if self.primary else "#9da8b5"
        canvas.create_oval(cx-body, cy-body, cx+body, cy+body, fill=color, outline="", tags="primary")
        if self.primary and self.primary.object_id == SATURN_ID:
            for latitude in (-0.57, -0.29, 0.19, 0.46):
                # Horizontal bands terminate at the circular limb.
                half = body * math.sqrt(1 - (abs(latitude) + 0.02) ** 2)
                y = cy + latitude * body
                canvas.create_line(cx-half, y, cx+half, y, fill="#dcc793", width=max(1, body * 0.035))
        # Draw interior limits in front of the surface as dashed contours.
        gap = pixels(self, 10)
        for title, radius, ink, angle in (("Fluid limit", fluid, FLUID_COLOR, 0.76),
                                          ("Rigid limit", rigid, RIGID_COLOR, 0.38)):
            canvas.create_oval(cx-radius, cy-radius, cx+radius, cy+radius, outline=ink,
                               width=pixels(self, 2), dash=(5, 3) if radius < body else (), tags=title.split()[0])
            x, y = cx + radius * math.cos(angle), cy - radius * math.sin(angle)
            label_x = cx + max(body, fluid) + gap
            label_y = cy - max(body, fluid) * math.sin(angle)
            canvas.create_line(x, y, label_x-gap/2, label_y, label_x, label_y, fill=ink)
            canvas.create_text(label_x+2, label_y, text=title, fill=ink, anchor="w", font=app_font(self, 11))
        canvas.create_line(cx, cy, cx+max(body, fluid), cy, fill="#dce8ef")
        for radius in (body, rigid, fluid):
            canvas.create_line(cx+radius, cy-4, cx+radius, cy+4, fill="#f9fbff", width=2)
        canvas.create_oval(cx-3, cy-3, cx+3, cy+3, fill="#243446", outline="#e4edf3")
