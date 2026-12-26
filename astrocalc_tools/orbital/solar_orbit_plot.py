"""Solar-orbit comparison and interactive plot for the Gravity Assist tab."""

import math
import tkinter as tk
from tkinter import ttk

from ..catalogue.models import SUN_ID
from ..catalogue.objects import OBJECTS_BY_ID
from ..core.units import AU_KM
from ..ui import theme
from ..ui.appearance import app_font, bind_width, pixels, responsive_grid
from ..ui.plots import PlotCamera, bind_plot_resize, plot_height
from ..ui.widgets import wrapping_label
from .solar_orbits import solar_orbit


SUN_RADIUS = OBJECTS_BY_ID[SUN_ID].physical.mean_radius_km / AU_KM
SKY = "#081426"
TEXT = "#e3edf8"
COLORS = ("#53dafa", "#ffb548")
FAINT = ("#35758f", "#976939")


def _distance(au):
    if au < 0.001 or au >= 10000:
        return f"{au:.3g} AU"
    return f"{au:,.3f} AU"


def solar_summary(parent, change, turn, outgoing):
    """Reuse the flyby readouts in compact rows above the orbit comparison."""
    panel = ttk.Frame(parent, style="Calc.Result.TFrame", padding=(10, 5))
    panel.columnconfigure(0, weight=11, uniform="summary")
    panel.columnconfigure(1, weight=10, uniform="summary")
    for row, (caption, value) in enumerate((
        ("Sun-relative speed change", change), ("Turn angle", turn), ("Outgoing v∞ · angle", outgoing),
    )):
        wrapping_label(panel, text=caption, style="Calc.Result.TLabel", font=app_font(parent, 12)).grid(
            row=row, column=0, sticky="ew")
        wrapping_label(panel, textvariable=value, anchor="e",
                       style="Value.Calc.Result.TLabel" if row == 0 else "Calc.Result.TLabel",
                       font=app_font(parent, 17 if row == 0 else 12, "bold")).grid(
            row=row, column=1, sticky="ew", pady=1)
    return panel


class OrbitComparison(ttk.Frame):
    """Fixed cells avoid rebuilding the table during a slider drag."""

    def __init__(self, parent):
        super().__init__(parent, style="Astro.Card.TFrame", padding=(10, 5))
        self.columnconfigure(0, weight=3, uniform="comparison")
        self.columnconfigure((1, 2), weight=4, uniform="comparison")
        ttk.Label(self, text="Solar orbit comparison", style="Astro.Result.TLabel",
                  font=app_font(self, 14, "bold")).grid(row=0, columnspan=3, sticky="w", pady=(0, 5))
        self.cells = []
        for column, (title, role) in enumerate((("Before", "before"), ("After", "after")), 1):
            label = ttk.Label(self, text="● " + title, style="Astro.Result.TLabel", font=app_font(self, 12, "bold"))
            theme.tint(label, foreground=role).grid(row=1, column=column, sticky="e")
            cells = []
            for row, caption in enumerate(("Speed", "Perihelion", "Aphelion", "Solar v∞"), 2):
                if column == 1:
                    ttk.Separator(self, style="Astro.Page.TSeparator").grid(
                        row=row * 2 - 1, columnspan=3, sticky="ew", pady=1)
                    wrapping_label(self, text=caption, font=app_font(self, 12), style="Astro.Result.TLabel").grid(
                        row=row * 2, column=0, sticky="ew")
                cell = wrapping_label(self, text="—", font=app_font(self, 12), style="Astro.Result.TLabel", anchor="e")
                cell.grid(row=row * 2, column=column, sticky="ew", padx=(3, 0))
                cells.append(cell)
            self.cells.append(cells)
        self.warning = wrapping_label(self, style="Astro.Result.TLabel")
        theme.tint(self.warning, foreground="warning")
        self.warning.grid(row=11, columnspan=3, sticky="ew", pady=(4, 0))
        self.warning.grid_remove()

    def display(self, orbits):
        for i, cells in enumerate(self.cells):
            values = ("—",) * 4
            if orbits:
                orbit = orbits[i]
                if orbit.aphelion is not None:
                    far = _distance(orbit.aphelion)
                elif orbit.alpha == 0:
                    far = "Parabolic"
                else:
                    far = "Unbound" if i == 0 else "Escape"
                excess = orbit.excess_speed
                values = (f"{orbit.speed:,.2f} km/s", _distance(orbit.perihelion), far,
                          "—" if excess is None else f"{excess:,.2f} km/s")
            for cell, value in zip(cells, values):
                cell.configure(text=value)
        if any(orbit.perihelion < SUN_RADIUS for orbit in orbits):
            self.warning.configure(text="Sun-intersecting orbit. Paths stop at the solar surface.")
            self.warning.grid()
        else:
            self.warning.grid_remove()


class SolarOrbitView(ttk.Frame):
    """Render the solar flyby, including controls only in the main tab."""

    def __init__(self, parent, planets, comparison=None, *, references=None):
        super().__init__(parent, style="Astro.Panel.TFrame")
        self.columnconfigure(0, weight=1)
        self.planets = planets
        self.comparison = comparison
        self.planet = None
        self.orbits = ()
        self.extent = 1.0
        self.references = references if references is not None else tk.BooleanVar(self, True)
        canvas = self.canvas = tk.Canvas(self, width=1, height=pixels(self, 400), background=SKY,
                                          highlightthickness=0, cursor="hand2")
        self.rowconfigure(0, weight=1)
        canvas.grid(row=0, sticky="nsew")
        self.camera = PlotCamera(canvas, self._base_view, self.draw, limits=(0.01, 1000))
        canvas.bind("<Map>", lambda _: self.draw())
        if comparison is None:
            # Let the detached canvas fill the entire window, including vertical resizes.
            bind_plot_resize(canvas, self.draw)
            canvas.bind("<Double-Button-1>", lambda _: self.fit_encounter())
        else:
            bind_plot_resize(canvas, self.draw, height=lambda w: plot_height(canvas, w, 0.74, 320, 540))
            self._build_controls()

    def _build_controls(self):
        bar = ttk.Frame(self, style="Astro.Panel.TFrame")
        bar.grid(row=1, sticky="ew", pady=(8, 0))
        controls = ttk.Frame(bar, style="Astro.Panel.TFrame")
        controls.grid(row=0, column=0, sticky="w")
        for i, (name, action) in enumerate((
            ("−", lambda: self.camera.zoom_at(0.8)), ("+", lambda: self.camera.zoom_at(1.25)),
            ("Fit encounter", self.fit_encounter), ("Fit orbits", self.fit_orbits),
        )):
            ttk.Button(controls, text=name, width=3 if i < 2 else -1, command=action,
                       style="Astro.Secondary.TButton").grid(row=0, column=i, padx=(0, 4))
        ttk.Label(controls, textvariable=self.camera.percent, style="Astro.Panel.TLabel").grid(
            row=0, column=4, padx=4)
        bar.columnconfigure(1, weight=1)
        check = ttk.Checkbutton(bar, text="Planetary orbits", variable=self.references,
                                command=self.draw, style="Solar.Panel.TCheckbutton")

        def layout(width):
            compact = width < controls.winfo_reqwidth() + check.winfo_reqwidth() + pixels(self, 12)
            responsive_grid(check, row=int(compact), column=0 if compact else 1,
                            sticky="w" if compact else "e", pady=(4 if compact else 0, 0))

        layout(0)
        bind_width(bar, layout)
        wrapping_label(self, text="Wheel to zoom · Drag to pan · Dashed lines extend each orbit",
                       style="Astro.Panel.TLabel").grid(row=2, sticky="ew", pady=(5, 0))

    def copy_view_from(self, other):
        self.extent = other.extent
        self.camera.copy_view_from(other.camera)

    def set_flyby(self, planet, data, *, live):
        radius = planet.orbit.semimajor_axis_au
        orbits = tuple(solar_orbit(radius, data["planet_speed"], data[key])
                       for key in ("sun_in", "sun_out"))
        self.comparison.display(orbits)
        self.display(planet, orbits, reset=not live)

    def display(self, planet, orbits, *, reset=False):
        changed = self.planet is not planet
        self.planet = planet
        self.orbits = orbits
        if changed or reset:
            self.fit_encounter()
        else:
            self.draw()

    def fit_encounter(self):
        if self.orbits:
            self.extent = self.orbits[0].radius
            self.camera.reset()

    def fit_orbits(self):
        if self.orbits:
            # Freeze this scale until the next Fit, even when crossing escape.
            self.extent = max(o.aphelion if o.aphelion is not None else 1.7 * o.radius for o in self.orbits)
            self.camera.reset()

    def _base_view(self):
        if not self.orbits:
            return None
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        margin = min(pixels(self, 52), min(w, h) * 0.18)
        return w / 2, h / 2, max(1, min(w, h) / 2 - margin) / self.extent

    def draw(self):
        c = self.canvas
        if not c.winfo_ismapped():
            return
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if not self.orbits:
            c.create_text(w/2, h/2, text="Calculate a flyby to compare solar orbits.", fill=TEXT)
            return
        cx, cy, scale = self.camera.transform()
        far = math.hypot(max(abs(cx), abs(w-cx)), max(abs(cy), abs(h-cy))) / scale
        if self.references.get():
            for planet in self.planets.values():
                radius = planet.orbit.semimajor_axis_au
                r = radius * scale
                if r > 3 and radius <= far:
                    c.create_oval(cx-r, cy-r, cx+r, cy+r, outline="#42546d", tags="reference")

        # Paint both continuations first, keeping the encounter arcs on top.
        for solid in (False, True):
            for i, orbit in enumerate(self.orbits):
                direction = -1 if i == 0 else 1
                tag = "incoming" if i == 0 else "outgoing"
                if not solid:
                    direction *= -1
                    tag += "_extension"
                for arc in orbit.arcs(direction, far * 1.05, SUN_RADIUS):
                    points = [(cx + x*scale, cy - y*scale) for x, y in arc]
                    c.create_line(points, fill=COLORS[i] if solid else FAINT[i], width=2 if solid else 1,
                                  dash=() if solid else (6, 5), tags=tag)
                    if solid:
                        self._arrow(points, i, w, h)

        # Symbol sizes are exaggerated at planetary distances.
        radius = max(pixels(self, 8), SUN_RADIUS * scale)
        c.create_oval(cx-radius, cy-radius, cx+radius, cy+radius, fill="#ffca4a", outline="", tags="sun")
        font = app_font(self, 11)
        c.create_text(cx, cy + radius + 3, text="Sun", anchor="n", fill=TEXT, font=font)
        py = cy - self.orbits[0].radius * scale
        dot = pixels(self, 5)
        c.create_oval(cx-dot, py-dot, cx+dot, py+dot, fill=self.planet.color, outline="white",
                      width=2, tags="encounter")
        if cy - py < pixels(self, 40):
            c.create_text(cx + dot + 6, py, anchor="w", text=self.planet.preset_name, fill=TEXT, font=font)
        else:
            c.create_text(cx, py+dot+5, anchor="n", text=self.planet.preset_name, fill=TEXT, font=font)
        self._legend(w, h, scale, font)

    def _arrow(self, points, index, width, height):
        """Mark the direction on a visible segment, reversing the past arc."""
        target = pixels(self, 92)
        x0, y0 = points[0]
        for j, (x, y) in enumerate(points[1:], 1):
            if not (14 < x < width-14 and 14 < y < height-14):
                continue
            if math.hypot(x-x0, y-y0) < target:
                continue
            dx, dy = x-points[j-1][0], y-points[j-1][1]
            length = math.hypot(dx, dy)
            if length:
                step = (1 if index else -1) * pixels(self, 6) / length
                self.canvas.create_line(x-dx*step, y-dy*step, x+dx*step, y+dy*step, arrow=tk.LAST,
                                        fill=COLORS[index], width=2, arrowshape=(10, 12, 5), tags="direction")
                return

    def _legend(self, width, height, scale, font):
        c = self.canvas
        pad = pixels(self, 12)
        for i, text in enumerate(("Incoming orbit", "Outgoing orbit")):
            y = pad + (i + 0.5) * (font.metrics("linespace") + 4)
            c.create_line(pad, y, 3*pad, y, fill=COLORS[i], width=2)
            c.create_text(4*pad, y, anchor="w", text=text, fill=TEXT, font=font)
        target = min(width / 5, pixels(self, 110)) / scale
        decade = 10 ** math.floor(math.log10(target))
        au = max((k * decade for k in (1, 2, 5) if k * decade <= target), default=decade)
        x, y = width-pad, height-pad
        left = x - au*scale
        c.create_line(left, y-4, left, y+4, left, y, x, y, x, y-4, x, y+4, fill=TEXT)
        c.create_text(x, y-6, anchor="se", fill=TEXT, font=font, text=f"{au:g} AU")
