"""Black Hole Calculator controls and selected-radius inspector."""
import math
import tkinter as tk
from tkinter import ttk

from ..catalogue.objects import OBJECTS_BY_ID
from ..core.constants import SOLAR_MASS_KG
from ..core.formatting import format_number, format_si_quantity
from ..ui import theme
from ..ui.appearance import app_font, bind_split_view
from ..ui.scrolling import themed_page, bind_page_scroll
from ..ui.widgets import DetailsButton, FieldError, field_label, quantity_field, read_number, wrapping_label
from .black_holes import calculate_hole, schwarzschild_results
from .black_hole_plot import RadiusPlot, NAMES, colors
from .black_hole_units import distance, mass_text, metric_equivalent

PRESETS = {obj.preset_name: obj.quasar.black_hole_mass_kg if obj.quasar else obj.physical.mass_kg
           for obj in OBJECTS_BY_ID.values() if obj.quasar or (obj.physical and obj.physical.mass_kg)}
UNITS = {"kg": 1, "M⊕": PRESETS["Earth"], "M♃": PRESETS["Jupiter"], "M☉": SOLAR_MASS_KG}


def metres(radius):
    return format_number(radius, precision=9, scientific=radius >= 1000 or radius <= .001) + " m"


def label(body, row, column=0, size=13, result=False, bold=False, span=1):
    style = "Calc.Result.TLabel" if result else "Astro.Panel.TLabel"
    widget = ttk.Label(body, style=style, font=app_font(body, size, "bold" if bold else "normal"))
    widget.grid(row=row, column=column, columnspan=span, sticky="e" if column else "w", pady=2)
    return widget


class BlackHoleTab:
    def __init__(self, root):
        self.index = 1
        self.unit = "M☉"
        self.tides = False
        self.mode = tk.StringVar(root, "Log scale")
        self.mass = tk.StringVar(root, "1")
        self.length = tk.StringVar(root, "1.8")
        self.threshold = tk.StringVar(root, "10")
        self.hole = calculate_hole(SOLAR_MASS_KG)
        self.body_length = self.limit = None
        self.committed = ("1", self.unit)
        self.viewport, page = themed_page(root)
        left, right = [ttk.Frame(page, style="Astro.Page.TFrame") for _ in range(2)]
        for frame in left, right:
            frame.columnconfigure(0, weight=1)
        self.inputs(left)
        self.summary(left)
        self.inspector(right)
        self.details = wrapping_label(page, style="Astro.Page.TLabel", font=app_font(page, 12))
        self.details.grid(row=3, columnspan=2, sticky="ew", padx=8)
        self.disclosure = DetailsButton(page, self.details, style="Astro.Details.TButton",
                                        captions=("▸  Conversions and formulas", "▾  Conversions and formulas"))
        self.disclosure.grid(row=2, columnspan=2, sticky="ew", pady=6)
        self.disclosure.ready()
        bind_split_view(self.viewport, left, right, stack_below=835)
        bind_page_scroll(self.viewport, exclude=self.plot)
        theme.on_change(left, self.render)

    def inputs(self, left):
        panel, body = theme.calculator_section(left, "Mass input")
        panel.grid(row=0, sticky="ew")
        field_label(body, 0, "Preset")
        self.preset = ttk.Combobox(body, state="readonly", values=("Custom", *PRESETS), width=10,
                                   style="Astro.Panel.TCombobox")
        self.preset.grid(row=0, column=1, columnspan=2, sticky="ew")
        self.preset.set("Sun")
        self.preset.bind("<<ComboboxSelected>>", self.choose)
        _, self.entry, self.units = quantity_field(body, 1, "Mass", UNITS, variable=self.mass, unit_width=5)
        self.units.set(self.unit)
        self.units.bind("<<ComboboxSelected>>", self.convert)
        self.entry.bind("<Return>", self.calculate)
        self.equivalent = wrapping_label(body, style="Astro.Panel.TLabel", font=app_font(body, 11))
        self.equivalent.grid(row=2, columnspan=3, sticky="ew")

        self.toggle = ttk.Button(left, text="▸  Tidal forces", command=self.toggle_tides)
        self.toggle.grid(row=1, sticky="ew", pady=(8, 0))
        self.fields = ttk.Frame(left, style="Astro.Panel.TFrame", padding=(12, 4))
        for i, (name, unit, var) in enumerate((("Body length", "m", self.length),
                                               ("Tidal threshold", "g", self.threshold))):
            _, entry, _ = quantity_field(self.fields, i, name, unit, variable=var)
            entry.bind("<Return>", self.calculate)
        self.error = FieldError(left, 3, columns=1)
        ttk.Button(left, text="Calculate", style="Astro.Primary.TButton", command=self.calculate).grid(
            row=4, sticky="ew", pady=(6, 8))

    def summary(self, left):
        panel, body = theme.calculator_section(left, "Schwarzschild radius", result=True)
        panel.grid(row=5, sticky="ew")
        body.columnconfigure(1, weight=1)
        self.hero = label(body, 0, size=24, result=True, bold=True, span=2)
        self.metric = label(body, 1, size=15, result=True, span=2)
        ttk.Separator(body).grid(row=2, columnspan=2, sticky="ew", pady=5)
        self.values = []
        self.references = []
        for i in (1, 2):
            row = 2*i+1
            label(body, row, result=True).configure(text=NAMES[i])
            self.values.append(label(body, row, 1, result=True))
            self.references.append(label(body, row+1, 1, size=11, result=True))
        note = wrapping_label(body, style="Calc.Result.TLabel", font=app_font(body, 10))
        note.configure(text="Theoretical radii for this mass, assuming no spin or charge.")
        note.grid(row=7, columnspan=2, sticky="ew", pady=(5, 0))

    def inspector(self, right):
        def controls(heading):
            for i, mode in enumerate(("Geometry", "Log scale"), 1):
                ttk.Radiobutton(heading, text=mode, variable=self.mode, value=mode,
                                command=self.render, style="MassEnergy.Mode.Toolbutton").grid(
                                    row=0, column=i, padx=2, pady=3)

        chart, body = theme.calculator_section(right, "Radius comparison", controls=controls)
        chart.grid(row=0, sticky="ew")
        self.plot = RadiusPlot(body, self.select, self.adjust)
        self.plot.pack(fill="both", expand=True)
        self.panel, body = theme.calculator_section(right, "Photon sphere")
        self.panel.grid(row=1, sticky="ew", pady=(8, 0))
        body.columnconfigure(1, weight=1)
        self.number = label(body, 0, size=21, bold=True)
        self.badge = label(body, 0, 1, size=11, bold=True)
        self.secondary = label(body, 1, size=13, span=2)
        ttk.Separator(body).grid(row=2, columnspan=2, sticky="ew", pady=5)
        self.rows = [(label(body, i), label(body, i, 1)) for i in (3, 5)]
        self.diameter_metric = label(body, 4, 1, size=11)
        self.note = wrapping_label(body, style="Astro.Panel.TLabel", font=app_font(body, 11))
        self.note.grid(row=6, columnspan=2, sticky="ew", pady=(4, 0))

    def read_mass(self):
        if self.committed == (self.mass.get(), self.unit):
            return self.hole.mass
        return read_number(self.mass, "Mass", positive=True) * UNITS[self.unit]

    def write_mass(self, mass):
        self.mass.set(mass_text(mass / UNITS[self.unit]))
        self.committed = (self.mass.get(), self.unit)

    def convert(self, event):
        try:
            mass = self.read_mass()
            calculate_hole(mass)
        except ValueError as exc:
            self.units.set(self.unit)
            self.error.show(exc)
            return
        self.unit = self.units.get()
        if mass == self.hole.mass:
            self.write_mass(mass)
        else:
            self.mass.set(f"{mass / UNITS[self.unit]:.15g}")
            self.committed = None
        self.calculate()

    def choose(self, event):
        name = self.preset.get()
        if name in PRESETS:
            mass = PRESETS[name]
            self.unit = "M☉" if mass >= .01*SOLAR_MASS_KG else "kg"
            self.units.set(self.unit)
            self.mass.set(f"{mass / UNITS[self.unit]:.15g}")
            self.committed = None
            self.calculate()

    def toggle_tides(self):
        self.tides = not self.tides
        if self.tides:
            self.fields.grid(row=2, sticky="ew")
        else:
            self.fields.grid_remove()
            if self.index == 3:
                self.index = 1
        self.toggle.configure(text=("▾" if self.tides else "▸") + "  Tidal forces")
        if not self.calculate() and not self.tides:
            # Hiding tides must always remove their marker, even during an invalid mass edit.
            self.hole = calculate_hole(self.hole.mass)
            self.body_length = self.limit = None
            self.render()

    def calculate(self, event=None):
        try:
            mass = self.read_mass()
            length = read_number(self.length, "Body length", positive=True) if self.tides else None
            threshold = read_number(self.threshold, "Tidal threshold", positive=True) if self.tides else None
            hole = calculate_hole(mass, length, threshold)
        except ValueError as exc:
            self.error.show(exc)
            return
        self.hole = hole
        self.body_length, self.limit = length, threshold
        self.committed = self.mass.get(), self.unit
        if not math.isclose(PRESETS.get(self.preset.get(), 0), mass, rel_tol=1e-14):
            self.preset.set("Custom")
        self.error.clear()
        self.render()
        return True

    def select(self, index):
        self.index = index
        self.render(False)

    def adjust(self, index, radius):
        try:
            mass = self.hole.mass_for_radius(index, radius)
            hole = calculate_hole(mass, self.body_length, self.limit)
        except ValueError as exc:
            self.error.show(exc)
            return
        self.hole = hole
        self.preset.set("Custom")
        self.write_mass(hole.mass)
        self.error.clear()
        self.render(False)

    @staticmethod
    def show_metric(widget, radius):
        text = metric_equivalent(radius)
        if text:
            widget.configure(text=text, foreground=theme.colors.muted)
            widget.grid()
        else:
            widget.grid_remove()

    def render(self, fit=True):
        hole = self.hole
        rs, photon, isco = hole.radii[:3]
        self.equivalent.configure(text=(f"Equivalent to {format_number(hole.mass, precision=7)} kg" if self.unit != "kg"
                                        else f"Equivalent to {format_number(hole.mass/SOLAR_MASS_KG, precision=7)} M☉"))
        self.hero.configure(text=distance(rs), foreground=theme.colors.teal)
        self.metric.configure(text=metric_equivalent(rs) or metres(rs))
        for i, widget in enumerate(self.values, 1):
            widget.configure(text=distance(hole.radii[i]), foreground=colors()[i])
            self.show_metric(self.references[i-1], hole.radii[i])
        self.plot.show(hole.radii, self.index, self.mode.get() == "Geometry", fit)
        radius = hole.radii[self.index]
        self.panel.heading_label.configure(text=NAMES[self.index])
        self.show_metric(self.secondary, radius)
        self.number.configure(text=distance(radius, True), foreground=colors()[self.index],
                              font=app_font(self.number, 17 if metric_equivalent(radius) else 21, "bold"))
        status = ("At horizon" if math.isclose(radius, rs) else
                  "Inside horizon" if radius < rs else "Outside horizon")
        self.badge.configure(text=status, foreground=theme.colors.teal, relief="solid", borderwidth=1, padding=(5, 2))
        self.show_metric(self.diameter_metric, 2*rs if self.index == 0 else 0)
        if self.index == 0:
            rows = (("Diameter", distance(2*rs)), ("Surface area", format_number(hole.area, precision=6)+" m²"))
            note = "The event horizon is the boundary beyond which light cannot escape."
        elif self.index == 1:
            rows = (("Radius in metres", format_number(photon, precision=9)+" m"), ("Distance in horizon radii", "1.5 × Rₛ"))
            note = "Light can orbit at this radius, but the orbit is unstable."
        elif self.index == 2:
            rows = (("Period at infinity", format_si_quantity(hole.isco_period, "s")), ("Local speed", "0.5 c"))
            note = "The innermost stable circular orbit for massive particles lies at 3 × Rₛ."
        else:
            rows = (("Distance in horizon radii", format_number(radius/rs, precision=6)+" × Rₛ"),
                    ("Tidal difference at horizon", format_number(hole.horizon_g, precision=6)+" g"))
            note = (f"{self.limit:.6g} g across {self.body_length:.6g} m. This is an illustrative threshold."
                    if self.body_length < .01*radius else
                    "The body is large relative to this radius. The tidal estimate is unreliable.")
        for (key, value), (name, text) in zip(self.rows, rows):
            key.configure(text=name)
            value.configure(text=text)
        self.note.configure(text=note, foreground=theme.colors.muted)
        conversions, _, detail = schwarzschild_results([hole.mass], None)
        lines = [f"{name}   {format_number(value)} {unit}" for name, value, unit in conversions]
        lines[1] = "Metres   " + metres(rs)
        lines.append("Mkm, Gkm, Tkm and Pkm represent 10⁶, 10⁹, 10¹² and 10¹⁵ kilometres.")
        lines.extend((detail, "Photon sphere = 1.5 Rₛ    •    ISCO = 3 Rₛ    •    Horizon area = 4πRₛ²",
                      "Radial tidal difference ≈ 2GML/r³, valid for body length L much smaller than r.",
                      "Drag any marker to change mass. Body length and tidal threshold stay fixed. Shift slows movement 100×, "
                      "Ctrl + Shift slows it 1,000×. Scroll to zoom and double-click to fit."))
        self.details.configure(text="\n".join(lines))
