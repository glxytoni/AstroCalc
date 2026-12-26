"""UI for the three related mass–energy calculations."""

import math
import tkinter as tk
from tkinter import ttk

from ..core.constants import LIGHT_SPEED_M_S
from ..core.formatting import format_number, format_si_quantity
from ..ui import theme
from ..ui.appearance import app_font, bind_split_view, bind_width, pixels, responsive_grid
from ..ui.scrolling import bind_page_scroll, themed_page
from ..ui.widgets import FieldError, filled_scale, quantity_field, read_number, wrapping_label
from .kinetic import SPEED_LIMIT
from .mass_energy import (CHEMICAL_MAX_PERCENT, COAL_PERCENT, CONVERSION, EFFICIENCIES, ENERGY_EV,
                          FORWARD, MASS_UNITS, PARTICLE_MASSES_KG, REVERSE, mass_conversion,
                          particle_mass_energy, rest_ev, slider_range)
from .mass_energy_plot import energy_scale, particle_label
from .mass_energy_results import MassResults


def build_mass_energy_tab(root, *, header=None):
    for child in root.winfo_children():
        child.destroy()
    MassEnergyTab(root, header)


class MassEnergyTab:
    def __init__(self, root, header):
        self.root = root
        self.pending = None
        self.mode = tk.StringVar(root, FORWARD)
        self.active = FORWARD
        self.precision = tk.BooleanVar(root)
        self.fine = {FORWARD: False, REVERSE: False, CONVERSION: True}
        self.mass, self.value = tk.StringVar(root), tk.StringVar(root)
        self.position = tk.DoubleVar(root)
        self.speed_unit = "fraction of c"
        self.energy_unit = "keV"
        self.mass_unit = "kg"
        self.particle_name = "Electron"
        self.particle = particle_mass_energy(PARTICLE_MASSES_KG["Electron"], .8*LIGHT_SPEED_M_S, FORWARD)
        self.conversion = mass_conversion(1, .7)
        self.viewport, page = themed_page(root)
        left = ttk.Frame(page, style="Astro.Page.TFrame")
        right = ttk.Frame(page, style="Astro.Page.TFrame")
        for frame in (left, right):
            frame.columnconfigure(0, weight=1)
        self._tabs(header, left)
        self.panel, self.setup = theme.calculator_section(left, "Particle setup")
        self.panel.grid(row=1, sticky="ew")
        self._inputs()
        self.results = MassResults(left, right)
        bind_split_view(self.viewport, left, right, stack_below=935)
        bind_page_scroll(self.viewport)
        root.bind("<Destroy>", self._cancel, add="+")
        self._load()
        self.results.button.ready()

    def _tabs(self, header, left):
        selector = ttk.Frame(header or left, style="Astro.Page.TFrame")
        for i, name in enumerate((FORWARD, REVERSE, CONVERSION)):
            ttk.Radiobutton(selector, text=name, value=name, variable=self.mode, command=self._switch,
                            style="MassEnergy.Mode.Toolbutton").grid(row=0, column=i, sticky="ew", padx=1)
        if header is None:
            selector.grid(row=0, sticky="w", pady=6)
            return

        def place(width):
            compact = width < pixels(header, 1130)
            responsive_grid(selector, row=int(compact), column=0 if compact else 1,
                            columnspan=3 if compact else 1, sticky="w",
                            padx=(0 if compact else 14, 0), pady=(6 if compact else 0, 0))
        bind_width(header, place)
        place(0)

    def _inputs(self):
        body = self.setup
        self.name_label = ttk.Label(body, text="Particle", style="Astro.Panel.TLabel")
        self.name_label.grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        self.picker = ttk.Combobox(body, values=(*PARTICLE_MASSES_KG, "Custom"), state="readonly",
                                   width=8, style="Astro.Panel.TCombobox")
        self.picker.grid(row=0, column=1, columnspan=2, sticky="ew", pady=4)
        self.picker.bind("<<ComboboxSelected>>", self._choose_particle)
        self.mass_label, self.mass_entry, self.mu = quantity_field(
            body, 1, "Rest mass", MASS_UNITS, variable=self.mass, unit_width=5)
        self.mu.grid_configure(sticky="ew")
        self.value_label, self.entry, self.unit = quantity_field(
            body, 2, "Velocity", SPEED_LIMIT, variable=self.value, unit_width=11)
        self.percent = ttk.Label(body, text="%", style="Astro.Panel.TLabel")
        self.percent.grid(row=2, column=2, sticky="w", padx=8)
        for entry in (self.mass_entry, self.entry):
            entry.bind("<FocusOut>", lambda _: self.calculate() if self.pending is not None else None)
        self.mu.bind("<<ComboboxSelected>>", self._units)
        self.unit.bind("<<ComboboxSelected>>", self._units)
        for entry in (self.mass_entry, self.entry):
            entry.bind("<Return>", self.calculate)
            entry.bind("<KP_Enter>", self.calculate)
        for variable in (self.mass, self.value):
            handle = variable.trace_add("write", self._edited)
            body.bind("<Destroy>", lambda _, v=variable, t=handle: v.trace_remove("write", t), add="+")

        self.presets = ttk.Frame(body, style="Astro.Panel.TFrame")
        self.presets.grid(row=3, columnspan=3, sticky="ew", pady=5)
        self.preset_buttons = {}
        for i, (name, percent) in enumerate(EFFICIENCIES.items()):
            self.presets.columnconfigure(i, weight=1, uniform="preset")
            button = ttk.Button(self.presets, text=name, width=1, style="MassEnergy.Preset.TButton",
                                command=lambda p=percent: self._preset(p))
            button.grid(row=0, column=i, sticky="ew", padx=2)
            self.preset_buttons[percent] = button
        def style_presets():
            style = ttk.Style(body)
            c = theme.colors
            style.configure("MassEnergy.Preset.TButton", font=app_font(body, 11), padding=(2, 6),
                            background=c.button, foreground=c.ink, bordercolor=c.edge)
            style.map("MassEnergy.Preset.TButton", background=[("selected", c.accent), ("active", c.hover)],
                      foreground=[("selected", "white")])
            style.configure("MassEnergy.Mode.Toolbutton", padding=(9, 5), font=app_font(body, 13))
        theme.on_change(body, style_presets)

        slider = filled_scale(body, "MassEnergy", self.position, self._slide, 0, 10000)
        slider.grid(row=6, columnspan=3, sticky="ew", pady=(8, 0))
        rail = ttk.Frame(body, style="Astro.Panel.TFrame")
        rail.grid(row=7, columnspan=3, sticky="ew")
        self.ticks = []
        for i, anchor in enumerate(("w", "center", "e")):
            rail.columnconfigure(i, weight=1, uniform="marks")
            label = ttk.Label(rail, anchor=anchor, style="Astro.Panel.TLabel", font=app_font(body, 11))
            label.grid(row=0, column=i, sticky="ew")
            self.ticks.append(label)
        options = ttk.Frame(body, style="Astro.Panel.TFrame")
        options.grid(row=8, columnspan=3, sticky="ew", pady=8)
        options.columnconfigure(0, weight=1)
        self.hint = wrapping_label(options, style="Astro.Panel.TLabel", font=app_font(body, 12))
        self.hint.grid(row=0, column=0, sticky="ew")
        theme.on_change(self.hint, lambda: self.hint.configure(foreground=theme.colors.link))
        ttk.Checkbutton(options, text="Precision mode", style="MassEnergy.Panel.TCheckbutton",
                        variable=self.precision, command=self._range).grid(row=0, column=1, sticky="e")
        actions = ttk.Frame(body, style="Astro.Panel.TFrame")
        actions.grid(row=9, columnspan=3, sticky="ew", pady=(0, 4))
        actions.columnconfigure(0, weight=3, uniform="actions")
        actions.columnconfigure(1, weight=2, uniform="actions")
        ttk.Button(actions, text="Calculate", command=self.calculate, style="Astro.Primary.TButton").grid(
            row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(actions, text="Reset", command=self.reset, style="Astro.Secondary.TButton").grid(
            row=0, column=1, sticky="ew")
        self.feedback = FieldError(body, 10)
        bind_width(body, self._layout)

    def _layout(self, width):
        small = width < pixels(self.setup, 420 if self.active == CONVERSION else 475)
        if self.active == CONVERSION:
            self.value_label.configure(text="Efficiency" if width < pixels(self.setup, 520) else "Conversion efficiency")
        for i, (name, entry, unit) in enumerate(((self.mass_label, self.mass_entry, self.mu),
                                                 (self.value_label, self.entry, self.unit))):
            row = 1 + i * (1 + small)
            name.grid(row=row, columnspan=3 if small else 1)
            entry.grid(row=row+small, column=int(not small), columnspan=2 if small else 1)
            unit.grid(row=row+small, column=2)
        self.presets.grid(row=5 if small else 3)
        if self.active == CONVERSION:
            self.unit.grid_remove()
            self.percent.grid(row=4 if small else 2)
        else:
            self.percent.grid_remove()
            self.presets.grid_remove()

    def _switch(self):
        if self.active == self.mode.get():
            return
        if self.pending is not None:
            self.calculate()
        self.fine[self.active] = self.precision.get()
        self.active = self.mode.get()
        self._load()
        self.viewport.yview_moveto(0)

    def _load(self):
        macro = self.active == CONVERSION
        reverse = self.active == REVERSE
        self.results.change_mode(macro, reverse)
        self.precision.set(self.fine[self.active])
        self.panel.heading_label.configure(text="Conversion setup" if macro else "Particle setup")
        self.mass_label.configure(text="Initial mass" if macro else "Rest mass")
        if macro:
            self.name_label.grid_remove()
            self.picker.grid_remove()
            self.mu.set(self.mass_unit)
        else:
            self.name_label.grid()
            self.picker.grid()
            self.picker.set(self.particle_name)
            self.mu.set("kg")
            self.value_label.configure(text="Total energy" if reverse else "Velocity")
            self.unit.configure(values=tuple(ENERGY_EV if reverse else SPEED_LIMIT))
            self.unit.set(self.energy_unit if reverse else self.speed_unit)
        self._layout(self.setup.winfo_width())
        self._fill()

    def _fill(self):
        """Show the stored calculation without round-tripping it through the entry text."""
        mass = self.conversion.initial if self.active == CONVERSION else self.particle["mass"]
        self.mass.set(f"{mass/MASS_UNITS[self.mu.get()]:.13g}")
        self._fill_value()
        self._display()

    def _fill_value(self):
        if self.active == CONVERSION:
            text = f"{self.conversion.percent:.12g}"
        elif self.active == REVERSE:
            text = f"{self.particle['total']/ENERGY_EV[self.energy_unit]:.13g}"
        else:
            limit = SPEED_LIMIT[self.speed_unit]
            beta = self.particle["beta"]
            text = f"{limit*beta:.14g}"
            if float(text) >= limit:
                text = str(limit*beta) if beta < 1 else "< " + str(limit)
        self.value.set(text)

    def _cancel(self, _event=None):
        if self.pending is not None:
            self.root.after_cancel(self.pending)
            self.pending = None

    def _edited(self, *_):
        self._cancel()
        self.pending = self.root.after(165, self.calculate)

    def _units(self, event):
        if event.widget is self.mu:
            if self.active == CONVERSION:
                self.mass_unit = self.mu.get()
        elif self.active == REVERSE:
            self.energy_unit = self.unit.get()
        else:
            self.speed_unit = self.unit.get()
        self._fill()

    def _choose_particle(self, _event):
        name = self.picker.get()
        self.particle_name = name
        if name == "Custom":
            self.mass_entry.focus_set()
            return
        mass = PARTICLE_MASSES_KG[name]
        # Keep the same speed when changing species, even in inverse mode.
        if self.particle["beta"] < .99:
            self.particle = particle_mass_energy(mass, self.particle["velocity"], FORWARD)
        else:
            self.particle = particle_mass_energy(mass, self.particle["gamma"]*rest_ev(mass), REVERSE)
        self.energy_unit = energy_scale(self.particle["total"])
        if self.active == REVERSE:
            self.unit.set(self.energy_unit)
        self.mu.set("kg")
        self._fill()

    def _preset(self, percent):
        if percent == COAL_PERCENT:
            self.precision.set(True)
        self.value.set(f"{percent:.12g}")
        self.calculate()

    def _range(self):
        fine = self.precision.get()
        if self.active == CONVERSION:
            value = self.conversion.percent
        else:
            value = self.particle["total" if self.active == REVERSE else "beta"]
        lo, hi = self.bounds = slider_range(self.active, value, fine, self.particle["rest"])
        t = (value-lo)/(hi-lo)
        if self.active == FORWARD and fine:
            t = -math.log10(max(1-value, 1e-8))/8
        self.position.set(min(10000, max(0, t*10000)))
        if self.active == FORWARD:
            labels = ("0", "0.9999c", "0.99999999c") if fine else ("0", "0.5c", "1.0c")
        elif self.active == REVERSE:
            labels = [format_si_quantity(x, "eV") for x in (lo, lo+(hi-lo)/2, hi)]
        elif hi == CHEMICAL_MAX_PERCENT:
            labels = [format_number(x, precision=3) + "%" for x in (0, hi/2, hi)]
        else:
            labels = [f"{x:.4f}".rstrip("0").rstrip(".")+"%" for x in (lo, (lo+hi)/2, hi)]
            hint = "1 percentage point" if lo in (0, 99) else "±0.50 percentage points"
            self.hint.configure(text=hint if fine else "Full range")
        self._specific_energy()
        for label, text in zip(self.ticks, labels):
            label.configure(text=text)

    def _specific_energy(self):
        if self.active == CONVERSION and self.bounds[1] == CHEMICAL_MAX_PERCENT:
            joules_per_kg = self.conversion.energy / self.conversion.initial
            self.hint.configure(text=format_si_quantity(joules_per_kg, "J/kg"))

    def _slide(self, position):
        t = round(float(position))/10000
        lo, hi = self.bounds
        value = lo + t*(hi-lo)
        if self.active == FORWARD:
            beta = 1 - 10**(-8*t) if self.precision.get() else min(t, .9999)
            value = beta*SPEED_LIMIT[self.speed_unit]
        elif self.active == REVERSE:
            value /= ENERGY_EV[self.energy_unit]
        self.value.set(f"{value:.15g}")
        self.calculate(drag=True)

    def calculate(self, _event=None, *, drag=False):
        self._cancel()
        try:
            mass_text = self.mass.get()
            if mass_text == self.last_mass and self.value.get() == self.last_value:
                self._display(drag)
                return
            mass = read_number(self.mass, "Mass", positive=True)*MASS_UNITS[self.mu.get()]
            if self.active == CONVERSION:
                self.conversion = mass_conversion(mass, read_number(self.value, "Efficiency"))
            else:
                if mass_text == self.last_mass:
                    mass = self.particle["mass"]
                if self.active == FORWARD:
                    beta = read_number(self.value, "Velocity") / SPEED_LIMIT[self.speed_unit]
                    data = particle_mass_energy(mass, beta * LIGHT_SPEED_M_S, FORWARD)
                    self.energy_unit = energy_scale(data["total"])
                else:
                    value = read_number(self.value, "Total energy") * ENERGY_EV[self.energy_unit]
                    rest = rest_ev(mass)
                    if math.isclose(value, rest, rel_tol=2e-15):
                        value = rest
                    data = particle_mass_energy(mass, value, REVERSE)
                if not math.isfinite(max(data["total"], data["gamma"]) * 1000):
                    raise ValueError("Energy is outside the graph's supported range.")
                self.particle = data
                if mass_text != self.last_mass:
                    self.particle_name = "Custom"
                    self.picker.set("Custom")
        except (ValueError, OverflowError) as error:
            self.feedback.show(f"{error} Showing the previous result.")
            return
        self._display(drag)

    def _display(self, drag=False):
        self._cancel()
        self.feedback.clear()
        self.last_mass = self.mass.get()
        self.last_value = self.value.get()
        if self.active == CONVERSION:
            for percent, button in self.preset_buttons.items():
                selected = math.isclose(self.conversion.percent, percent, rel_tol=1e-11)
                button.state(["selected" if selected else "!selected"])
            self.results.conversion(self.conversion)
        else:
            if self.active == REVERSE:
                hint = "Minimum " + particle_label(self.particle["rest"])
            elif self.speed_unit in ("m/s", "km/s"):
                hint = format_number(self.particle["beta"]*100, precision=8) + "% of c"
            else:
                hint = format_number(self.particle["velocity"]/1000, precision=9) + " km/s"
            self.hint.configure(text=hint)
            self.results.particle(self.particle)
        if drag:
            self._specific_energy()
        else:
            self._range()

    def reset(self):
        if self.active == CONVERSION:
            self.mass_unit = "kg"
            self.conversion = mass_conversion(1, .7)
        else:
            self.particle_name = "Electron"
            self.particle = particle_mass_energy(PARTICLE_MASSES_KG["Electron"], .8*LIGHT_SPEED_M_S, FORWARD)
            self.speed_unit, self.energy_unit = "fraction of c", "keV"
            self.results.log.set("Linear")
        self.fine[self.active] = self.active == CONVERSION
        self._load()
        self.results.button.ready()
        self.viewport.yview_moveto(0)
