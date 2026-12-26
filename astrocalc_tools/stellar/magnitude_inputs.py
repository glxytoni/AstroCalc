"""Input panels for the two modes of the Stellar Magnitude tab."""

import tkinter as tk
from tkinter import ttk

from ..catalogue.objects import luminous_objects
from ..core.units import LUMINOSITY_UNITS_W
from ..ui import theme
from ..ui.appearance import bind_width, pixels, responsive_grid
from ..ui.widgets import FieldError, field_label, quantity_field, read_number
from .photometry import CLOSEST, CUSTOM, LIMIT, REFERENCES, SOLAR_TEMPERATURE


class InputPanel:
    """Shared calculator section with responsive rows and debounced manual edits."""

    def __init__(self, parent, title, calculate, edited, reset):
        self.panel, self.body = theme.calculator_section(parent, title)
        self.calculate = calculate
        self.edited = edited
        self.rows = []
        self.feedback = FieldError(self.body, 21)
        actions = ttk.Frame(self.body, style="Astro.Panel.TFrame")
        actions.grid(row=20, columnspan=3, sticky="ew", pady=(10, 4))
        actions.columnconfigure(0, weight=3, uniform="actions")
        actions.columnconfigure(1, weight=2, uniform="actions")
        ttk.Button(actions, text="Calculate", command=calculate, style="Astro.Primary.TButton").grid(
            row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(actions, text="Reset", command=reset, style="Astro.Secondary.TButton").grid(
            row=0, column=1, sticky="ew")
        bind_width(self.body, self.layout)

    def number(self, title, units, initial, *, changed=None, unit_width=11):
        variable = tk.StringVar(self.body, initial)
        row = quantity_field(self.body, len(self.rows)*2, title, units, variable=variable,
                             width=6, unit_width=unit_width)
        self.rows.append(row)
        _, entry, unit = row
        entry.bind("<Return>", self.calculate)
        entry.bind("<KP_Enter>", self.calculate)
        if isinstance(unit, ttk.Combobox):
            unit.current(0)
            unit.bind("<<ComboboxSelected>>", self.calculate)
        trace = variable.trace_add("write", changed or self.edited)
        entry.bind("<Destroy>", lambda _: variable.trace_remove("write", trace), add="+")
        return variable, unit

    def choice(self, title, options, initial, command):
        label = field_label(self.body, len(self.rows)*2, title)
        box = ttk.Combobox(self.body, width=8, values=options, state="readonly", style="Astro.Panel.TCombobox")
        box.set(initial)
        box.bind("<<ComboboxSelected>>", command)
        self.rows.append((label, box, None))
        return box

    def layout(self, width):
        stacked = width < pixels(self.body, self.stack_below)
        for i, (label, field, suffix) in enumerate(self.rows):
            if not self.visible(i):
                for widget in (label, field, suffix):
                    if widget is not None:
                        widget.grid_remove()
                continue
            row = i * 2
            col = 0 if stacked else 1
            responsive_grid(label, row=row, column=0, columnspan=3 if stacked else 1, sticky="w",
                            pady=(4, 0) if stacked else 4)
            field.grid(row=row + int(stacked), column=col, columnspan=(3 if suffix is None else 2) - col,
                       sticky="ew", pady=4)
            if suffix is not None:
                suffix.grid(row=row + int(stacked), column=2, sticky="w")

    def visible(self, index):
        return True

    def focus(self):
        self.rows[self.first_number][1].focus_set()


class Observation(InputPanel):
    stack_below = 445
    first_number = 0

    def __init__(self, parent, *callbacks):
        super().__init__(parent, "Observation", *callbacks)
        self.apparent, _ = self.number("Apparent magnitude (m)", "mag", "4.00")
        self.distance, self.unit = self.number("Distance", ("Parsecs", "Light-years"), "100")
        self.layout(0)

    def reset(self):
        self.apparent.set("4.00")
        self.distance.set("100")
        self.unit.set("Parsecs")


class StarSetup(InputPanel):
    stack_below = 500
    first_number = 1

    def __init__(self, parent, *callbacks):
        super().__init__(parent, "Star setup", *callbacks)
        self.stars = {obj.preset_name: obj for obj in luminous_objects() if obj.evolution}
        self.setting_star = False
        self.source = self.choice("Star preset", ("Custom", *self.stars), "Custom", self.choose_star)
        self.power, self.power_unit = self.number("Luminosity", tuple(LUMINOSITY_UNITS_W), "10000",
                                                  changed=self.edit_star)
        self.power_unit.set("L☉")
        self.last_unit = "L☉"
        self.power_unit.bind("<<ComboboxSelected>>", self.convert_power)
        self.distance, self.unit = self.number("Distance", ("Parsecs", "Light-years"), "10")
        self.temperature, _ = self.number("Temperature", "K", str(SOLAR_TEMPERATURE), changed=self.edit_star)
        self.target = self.choice("Compare against", (CLOSEST, *REFERENCES, LIMIT, CUSTOM),
                                  "Venus (brightest)", self.choose_target)
        self.custom, _ = self.number("Reference magnitude", "mag", "0")
        self.layout(0)

    def visible(self, index):
        return index != len(self.rows) - 1 or self.target.get() == CUSTOM

    def choose_target(self, _event):
        self.layout(self.body.winfo_width())
        self.calculate(live=True)

    def edit_star(self, *_):
        if not self.setting_star:
            self.source.set("Custom")
            self.edited()

    def choose_star(self, _event):
        star = self.stars.get(self.source.get())
        if star:
            self.setting_star = True
            try:
                self.power.set(f"{star.luminosity.watts / LUMINOSITY_UNITS_W[self.power_unit.get()]:.9g}")
                self.temperature.set(str(star.evolution.temperature_k))
            finally:
                self.setting_star = False
        self.calculate(live=True)

    def convert_power(self, _event):
        old, self.last_unit = self.last_unit, self.power_unit.get()
        if self.source.get() in self.stars:
            self.choose_star(None)
            return
        try:
            power = read_number(self.power, "Luminosity", positive=True)
        except ValueError:
            self.calculate(live=True)
            return
        converted = power * (LUMINOSITY_UNITS_W[old] / LUMINOSITY_UNITS_W[self.last_unit])
        self.power.set(f"{converted:.15g}")
        self.calculate(live=True)

    def reset(self):
        self.last_unit = "L☉"
        self.power_unit.set(self.last_unit)
        self.power.set("10000")
        self.temperature.set(str(SOLAR_TEMPERATURE))
        self.distance.set("10")
        self.unit.set("Parsecs")
        self.target.set("Venus (brightest)")
        self.custom.set("0")
        self.layout(self.body.winfo_width())
