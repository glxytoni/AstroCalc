"""Stage 1 strap-on booster editor."""

import tkinter as tk
from tkinter import ttk

from ..ui import theme
from ..ui.appearance import bind_width, pixels, responsive_grid
from .presets import load_booster_presets
from .staging import boosted_first_stage as boosted_first_stage


AMBER = "#efa318"
_FIELDS = (
    ("wet_t", "Fueled mass", "4.0", "t"),
    ("dry_t", "Empty mass", "0.5", "t"),
    ("isp", "Isp", "240", "s"),
    ("burn_time", "Burn time", "35", "s"),
)


class BoosterEditor(ttk.Frame):
    def __init__(self, parent, changed, calculate):
        super().__init__(parent, style="Astro.Page.TFrame")
        self.columnconfigure(0, weight=1)
        self.changed = changed
        self.enabled = self.expanded = False
        self.add = ttk.Button(self, text="+ Add strap-on boosters", style="Astro.Secondary.TButton",
                              command=lambda: self.enable(True))
        self.add.grid(row=0, column=0, sticky="w")
        self.panel = tk.Frame(self, highlightbackground=AMBER, highlightthickness=1)
        theme.tint(self.panel, bg="booster")
        self.panel.grid(row=0, column=0, sticky="ew")
        self.panel.columnconfigure(0, weight=1)
        self.header = ttk.Button(self.panel, style="Rocket.Booster.Astro.Details.TButton",
                                 command=self.toggle)
        self.header.grid(row=0, column=0, sticky="w", padx=5, pady=2)
        ttk.Button(self.panel, text="Remove", style="Rocket.Booster.Astro.Details.TButton",
                   command=lambda: self.enable(False)).grid(row=0, column=1, sticky="e")
        body = self.body = ttk.Frame(self.panel, style="Rocket.Booster.TFrame")
        body.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=(2, 8))
        self.count = tk.StringVar(self, "2")
        quantity = ttk.Frame(body, style="Rocket.Booster.TFrame")
        quantity.grid(row=1, column=0, columnspan=2, sticky="w", pady=(4, 0))

        def label(parent, text):
            return ttk.Label(parent, text=text, style="Rocket.Booster.TLabel")

        presets = load_booster_presets()
        self.preset_name = tk.StringVar(self, "Custom")
        preset_row = ttk.Frame(body, style="Rocket.Booster.TFrame")
        preset_row.grid(row=0, column=0, columnspan=2, sticky="ew")
        preset_row.columnconfigure(1, weight=1)
        label(preset_row, "Booster preset").grid(row=0, column=0, sticky="w", padx=(0, 6))
        picker = ttk.Combobox(preset_row, textvariable=self.preset_name, state="readonly",
                              values=("Custom", *presets), width=16, style="Astro.Panel.TCombobox")
        picker.grid(row=0, column=1, sticky="ew")

        def apply_preset(_event):
            name = self.preset_name.get()
            if name in presets:
                for key, value in presets[name].items():
                    self.values[key].set(value)
                self.preset_name.set(name)

        picker.bind("<<ComboboxSelected>>", apply_preset)
        label(quantity, "Quantity").pack(side="left")
        spin = ttk.Spinbox(quantity, from_=1, to=999, width=4, textvariable=self.count)
        spin.pack(side="left", padx=6)
        label(quantity, "identical boosters").pack(side="left")
        label(body, "Per booster · presets use vacuum Isp").grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.values = {}
        cells = []
        inputs = [spin]
        for key, caption, default, unit in _FIELDS:
            cell = ttk.Frame(body, style="Rocket.Booster.TFrame")
            cell.columnconfigure(1, weight=1)
            label(cell, caption).grid(row=0, column=0, padx=(0, 4))
            var = self.values[key] = tk.StringVar(self, default)
            entry = ttk.Entry(cell, width=6, textvariable=var, style="Astro.Panel.TEntry")
            entry.grid(row=0, column=1, sticky="ew")
            label(cell, unit).grid(row=0, column=2, padx=(4, 0))
            cells.append(cell)
            inputs.append(entry)

        def fit(width):
            cols = 2 if width >= 2 * max(c.winfo_reqwidth() for c in cells) + pixels(self, 16) else 1
            body.columnconfigure(0, weight=1)
            body.columnconfigure(1, weight=cols - 1)
            for i, cell in enumerate(cells):
                responsive_grid(cell, row=3 + i // cols, column=i % cols, sticky="ew",
                                padx=(0, 8 if cols == 2 and i % 2 == 0 else 0), pady=2)

        fit(0)
        bind_width(body, fit)
        label(body, "Ignite with the core. Separate at burnout.").grid(row=7, column=0, columnspan=2, sticky="w")
        for field in inputs:
            field.bind("<Return>", calculate)
            field.bind("<KP_Enter>", calculate)
        self.traces = [(v, v.trace_add("write", self._edit)) for v in (self.count, *self.values.values())]
        self.bind("<Destroy>", self._release)
        self.panel.grid_remove()

    def _release(self, _event):
        for var, trace in self.traces:
            var.trace_remove("write", trace)

    def _edit(self, variable, *_):
        if self.enabled:
            if variable != str(self.count):
                self.preset_name.set("Custom")
            self._caption()
            self.changed()

    def _caption(self):
        self.header.configure(text="▾ Strap-on boosters" if self.expanded else
                              f"▸ {self.count.get()} × strap-on boosters · {self.values['burn_time'].get()} s burn")

    def enable(self, enabled):
        self.enabled = self.expanded = enabled
        if enabled:
            self.add.grid_remove()
            self.panel.grid()
            self.body.grid()
        else:
            self.panel.grid_remove()
            self.add.grid()
        self._caption()
        self.changed()

    def toggle(self):
        self.expanded = not self.expanded
        if self.expanded:
            self.body.grid()
        else:
            self.body.grid_remove()
        self._caption()

    def read(self):
        if not self.enabled:
            return None
        try:
            count = int(self.count.get())
        except ValueError:
            raise ValueError("Booster quantity must be a positive whole number.") from None
        try:
            return dict(count=count, **{k: float(v.get()) for k, v in self.values.items()})
        except ValueError:
            raise ValueError("Enter numeric masses, Isp and burn time for each booster.") from None
