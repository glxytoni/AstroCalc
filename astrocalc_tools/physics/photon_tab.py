"""Photon properties and constant-power photon emission."""
import tkinter as tk
from decimal import Decimal
from tkinter import ttk

from ..core.constants import JOULES_PER_EV, LIGHT_SPEED_M_S
from ..core.formatting import format_number, format_si_quantity
from ..ui import theme
from ..ui.appearance import app_font, bind_split_view, bind_width, pixels, responsive_grid
from ..ui.scrolling import bind_page_scroll, themed_page
from ..ui.widgets import DetailsButton, FieldError, field_label, quantity_field, read_number, wrapping_label
from .photon_plot import PhotonPlot, VIEWS
from .photons import photon_energy, photon_flux, photon_results, positive, wavelength_from

PROPERTIES, FLUX = "Photon properties", "Photon flux"
UNITS = {
    "Wavelength": {"fm": 1e-15, "pm": 1e-12, "nm": 1e-9, "µm": 1e-6,
                   "mm": 1e-3, "cm": .01, "m": 1, "km": 1e3},
    "Frequency": {"Hz": 1, "kHz": 1e3, "MHz": 1e6, "GHz": 1e9, "THz": 1e12,
                  "PHz": 1e15, "EHz": 1e18, "ZHz": 1e21, "YHz": 1e24},
    "Energy": {"J": 1, **{prefix + "eV": JOULES_PER_EV * scale for prefix, scale in
                          (("m", .001), ("", 1), ("k", 1e3), ("M", 1e6), ("G", 1e9), ("T", 1e12))}},
}
POWER = {"pW": 1e-12, "nW": 1e-9, "µW": 1e-6, "mW": 1e-3, "W": 1, "kW": 1e3, "MW": 1e6}
TIME = {"ns": 1e-9, "µs": 1e-6, "ms": .001, "s": 1, "min": 60, "h": 3600}


def read_si(field, units):
    label, entry, unit = field
    value = read_number(entry, label.cget("text"), positive=True)
    # Decimal scaling keeps exact band boundaries (e.g. 700 nm) stable.
    return positive(float(Decimal(str(value)) * Decimal(str(units[unit.get()]))))


def set_field(field, value, unit):
    _, entry, picker = field
    entry.delete(0, "end")
    entry.insert(0, value)
    picker.set(unit)


class PhotonTab:
    def __init__(self, root, header):
        self.mode = tk.StringVar(root, PROPERTIES)
        self.wavelength = 500e-9
        self.power, self.duration = .001, 10
        self.viewport, page = themed_page(root)
        left, right = [ttk.Frame(page, style="Astro.Page.TFrame") for _ in range(2)]
        for frame in left, right:
            frame.columnconfigure(0, weight=1)
        self._selector(header, left)
        self._setup(left)
        self._results(left)
        self._chart(right)
        self.details = wrapping_label(page, style="Astro.Page.TLabel", font=app_font(page, 12))
        self.details.grid(row=3, columnspan=2, sticky="ew", padx=8)
        self.disclosure = DetailsButton(page, self.details, style="Astro.Details.TButton",
                                        captions=("▸  Conversions and formulas", "▾  Conversions and formulas"))
        self.disclosure.grid(row=2, columnspan=2, sticky="ew", pady=6)
        bind_split_view(self.viewport, left, right, stack_below=834)
        bind_page_scroll(self.viewport)
        self.switch()
        self.disclosure.ready()
        bind_width(left, self.fit_plot)

    def fit_plot(self, width):
        # Keep the chart aligned with the two cards as font scale or layout changes.
        height = self.setup.winfo_height() + self.result.winfo_height() + pixels(self.plot, 10)
        chrome = self.chart.winfo_height() - self.plot.winfo_height()
        self.plot.configure(height=max(pixels(self.plot, 330), height - chrome))

    def _selector(self, header, left):
        selector = ttk.Frame(header or left, style="Astro.Page.TFrame")
        for i, name in enumerate((PROPERTIES, FLUX)):
            ttk.Radiobutton(selector, text=name, value=name, variable=self.mode, command=self.switch,
                            style="MassEnergy.Mode.Toolbutton").grid(row=0, column=i, padx=1)
        if header is None:
            selector.grid(row=0, sticky="w", pady=6)
            return

        def place(width):
            compact = width < pixels(header, 1000)
            responsive_grid(selector, row=int(compact), column=0 if compact else 1,
                            columnspan=3 if compact else 1, sticky="w" if compact else "e",
                            padx=(0, 12), pady=(6 if compact else 0, 0))

        place(0)
        bind_width(header, place)

    def _setup(self, left):
        self.setup, body = theme.calculator_section(left, "Photon input")
        self.setup.grid(row=1, sticky="ew")
        self.known = field_label(body, 0, "Known quantity")
        self.quantity = ttk.Combobox(body, values=tuple(UNITS), state="readonly", width=10,
                                     style="Astro.Panel.TCombobox")
        self.quantity.grid(row=0, column=1, columnspan=2, sticky="ew")
        self.quantity.current(0)
        self.quantity.bind("<<ComboboxSelected>>", self.sync_input)
        self.source = quantity_field(body, 1, "Wavelength", UNITS["Wavelength"], unit_width=5, width=6)
        self.watts = quantity_field(body, 2, "Optical power", POWER)
        self.time = quantity_field(body, 3, "Duration", TIME)
        set_field(self.watts, 1, "mW")
        set_field(self.time, 10, "s")
        for field in self.source, self.watts, self.time:
            field[1].bind("<Return>", self.calculate)
            field[1].bind("<KP_Enter>", self.calculate)
        self.hint = wrapping_label(body, style="Astro.Panel.TLabel", font=app_font(body, 12))
        self.hint.grid(row=4, columnspan=3, sticky="ew", pady=5)
        self.error = FieldError(body, 5)
        ttk.Button(body, text="Calculate", command=self.calculate, style="Astro.Primary.TButton").grid(
            row=6, columnspan=3, sticky="ew", pady=(6, 0))

    def _results(self, left):
        self.result, body = theme.calculator_section(left, "Photon energy", result=True)
        self.result.grid(row=2, sticky="ew", pady=(10, 0))
        body.columnconfigure(1, weight=1)
        self.hero = wrapping_label(body, style="Value.Calc.Result.TLabel")
        self.hero.grid(row=0, columnspan=2, sticky="ew")
        self.joules = ttk.Label(body, style="Calc.Result.TLabel", font=app_font(body, 16))
        self.joules.grid(row=1, columnspan=2, sticky="w")
        ttk.Separator(body).grid(row=2, columnspan=2, sticky="ew", pady=7)
        self.rows = []
        for i in range(3, 6):
            name = ttk.Label(body, style="Calc.Result.TLabel")
            value = ttk.Label(body, style="Calc.Result.TLabel")
            name.grid(row=i, column=0, sticky="w", pady=3)
            value.grid(row=i, column=1, sticky="e")
            self.rows.append((name, value))

    def _chart(self, right):
        def controls(heading):
            self.view = ttk.Combobox(heading, state="readonly", values=VIEWS, width=20,
                                     style="Astro.Panel.TCombobox", font=app_font(right, 11))
            self.view.grid(row=0, column=1, padx=6, pady=3)
            self.view.current(0)
            self.view.bind("<<ComboboxSelected>>", lambda _: self.render())

        self.chart, body = theme.calculator_section(right, "Electromagnetic spectrum", controls=controls)
        self.chart.grid(row=0, sticky="ew")
        self.plot = PhotonPlot(body, self.select_wavelength)
        self.plot.pack(fill="both", expand=True)

    @property
    def flux_mode(self):
        return self.mode.get() == FLUX

    def switch(self):
        flux = self.flux_mode
        self.setup.heading_label.configure(text="Monochromatic source" if flux else "Photon input")
        self.result.heading_label.configure(text="Photon flux" if flux else "Photon energy")
        self.chart.heading_label.configure(text="Photon flux" if flux else "Electromagnetic spectrum")
        for widget in self.known, self.quantity:
            if flux:
                widget.grid_remove()
            else:
                widget.grid()
        for widget in (*self.watts, *self.time, self.view):
            if flux:
                widget.grid()
            else:
                widget.grid_remove()
        if flux:
            # Reopen the last committed settings, never display a stale draft as calculated.
            for field, value, units in ((self.watts, self.power, POWER), (self.time, self.duration, TIME)):
                unit = field[2].get()
                scaled = value / units[unit]
                if not 0 < scaled < float("inf"):
                    unit = next(key for key, factor in units.items() if factor == 1)
                    scaled = value
                set_field(field, f"{scaled:.15g}", unit)
        self.hint.configure(text="Assumes constant power at one wavelength." if flux
                            else "Wavelength is measured in vacuum.")
        self.sync_input()
        self.render()

    def sync_input(self, event=None):
        self.error.clear()
        self.kind = "Wavelength" if self.flux_mode else self.quantity.get()
        units = UNITS[self.kind]
        self.source[0].configure(text=self.kind)
        self.source[2].configure(values=tuple(units))
        value = {"Wavelength": self.wavelength, "Frequency": LIGHT_SPEED_M_S / self.wavelength,
                 "Energy": photon_energy(self.wavelength)[0]}[self.kind]
        unit = {"Wavelength": "nm", "Energy": "eV", "Frequency": "THz"}[self.kind]
        if not .01 <= value / units[unit] < 1000:
            unit = next((name for name, scale in units.items() if 1 <= value / scale < 1000),
                        next(name for name, scale in units.items() if scale == 1))
        set_field(self.source, f"{value / units[unit]:.14g}", unit)
        self.synced = (self.source[1].get(), unit)

    def calculate(self, event=None):
        try:
            wavelength = self.wavelength
            if (self.source[1].get(), self.source[2].get()) != self.synced:
                wavelength = wavelength_from(self.kind, read_si(self.source, UNITS[self.kind]))
            photon_results(wavelength)
            if self.flux_mode:
                power, duration = read_si(self.watts, POWER), read_si(self.time, TIME)
                photon_flux(wavelength, power, duration)
                self.power, self.duration = power, duration
            self.wavelength = wavelength
            self.synced = self.source[1].get(), self.source[2].get()
        except ValueError as exc:
            self.error.show(exc)
            return
        self.error.clear()
        self.render()

    def select_wavelength(self, wavelength):
        self.wavelength = wavelength
        self.sync_input()
        self.render()

    def render(self):
        (energy, momentum, period), details = photon_results(self.wavelength)
        joules = photon_energy(self.wavelength)[0]
        if self.flux_mode:
            try:
                flux = photon_flux(self.wavelength, self.power, self.duration)
            except ValueError as exc:
                self.error.show(exc)
                self.hero.configure(text="—")
                for name, value in self.rows:
                    name.configure(text="")
                    value.configure(text="")
                self.joules.grid_remove()
                self.plot.clear()
                self.details.configure(text=details)
                return
            main = format_number(flux.rate, precision=6) + " photons/s"
            self.joules.grid_remove()
            rows = [("Total photons", format_number(flux.count, precision=6)),
                    ("Total energy", format_si_quantity(flux.energy, "J")), ("Photon energy", energy)]
            details += "\n\nPhoton flux Φ = P / E    •    Mean photon count N = Φ × t    •    Total energy = P × t"
            self.plot.show_flux(self.view.get(), self.wavelength, self.power, self.duration, flux)
        else:
            main = energy
            self.joules.configure(text=format_number(joules, precision=6, scientific=True) + " J")
            self.joules.grid()
            rows = [("Frequency", format_si_quantity(LIGHT_SPEED_M_S / self.wavelength, "Hz")),
                    ("Momentum", momentum), ("Wave period", period)]
            self.plot.show_spectrum(self.wavelength)
        self.hero.configure(text=main, font=app_font(self.hero, 18 if self.flux_mode else 25, "bold"))
        for (name, value), (caption, result) in zip(self.rows, rows):
            name.configure(text=caption)
            value.configure(text=result)
        self.details.configure(text=details)
