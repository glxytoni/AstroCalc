"""Result panels shared by the three Mass-Energy views."""

import tkinter as tk
from decimal import Decimal
from tkinter import ttk

from ..core.constants import JOULES_PER_EV, SOLAR_LUMINOSITY_W, TYPE_IA_ENERGY_J
from ..core.formatting import format_number, format_si_quantity
from ..core.units import DAYS_PER_JULIAN_YEAR, SECONDS_PER_DAY
from ..ui import theme
from ..ui.appearance import app_font, pixels
from ..ui.widgets import DetailsButton, wrapping_label
from .kinetic import energy_label
from .mass_energy import ENERGY_EV, MASS_UNITS
from .mass_energy_plot import AMBER, BLUE, ParticlePlot, particle_label, velocity_label


def mass_label(kg):
    if not kg:
        return "0 kg"
    if kg < 1:
        return format_si_quantity(kg*1000, "g")
    return format_number(kg, precision=6) + " kg"


def _scaled(value, units):
    for unit, divisor in units:
        if value >= divisor:
            return f"{format_number(value/divisor, precision=5)} {unit}"
    return format_si_quantity(value, units[-1][0])


def equivalents(joules):
    if not joules:
        return ("0 eV", "0 Wh", "0 kg", "0 s", "0 ×")
    # Decimal keeps even the smallest astronomical ratios visible.
    energy = Decimal(str(joules))
    ev = energy / Decimal(str(JOULES_PER_EV))
    tnt = energy / Decimal("4.184e9")
    seconds = energy / Decimal(str(SOLAR_LUMINOSITY_W))
    return (
        format_number(ev, precision=5) + " eV",
        format_si_quantity(energy / 3600, "Wh"),
        _scaled(tnt, (("Gt", 10**9), ("Mt", 10**6), ("kt", 1000), ("t", 1))) if tnt >= 1
        else mass_label(float(tnt*1000)),
        _scaled(seconds, (("yr", int(SECONDS_PER_DAY * DAYS_PER_JULIAN_YEAR)), ("days", SECONDS_PER_DAY),
                          ("h", 3600), ("min", 60), ("s", 1))),
        format_number(energy / Decimal(str(TYPE_IA_ENERGY_J)), precision=5) + " ×",
    )


def _row(parent, row, title, *, result=False, column=0):
    style = "Calc.Result.TLabel" if result else "Astro.Panel.TLabel"
    name = ttk.Label(parent, text=title, style=style)
    name.grid(row=row, column=column, sticky="w", pady=4)
    value = wrapping_label(parent, anchor="e", style=style, font=app_font(parent, 14, "bold"))
    value.grid(row=row, column=column+1, sticky="ew", padx=(6, 0), pady=4)
    parent.columnconfigure(column+1, weight=1)
    return name, value


class MassResults:
    def __init__(self, left, right):
        panel, body = theme.calculator_section(left, "Results", result=True)
        panel.grid(row=2, sticky="ew", pady=(10, 0))
        self.title = ttk.Label(body, style="Calc.Result.TLabel")
        self.title.grid(row=0, columnspan=2, sticky="w")
        self.hero = wrapping_label(body, style="Value.Calc.Result.TLabel", font=app_font(left, 27, "bold"))
        self.hero.grid(row=1, columnspan=2, sticky="ew", pady=(2, 6))
        ttk.Separator(body).grid(row=2, columnspan=2, sticky="ew", pady=3)
        self.rows = [_row(body, i, "", result=True) for i in range(3, 6)]
        ttk.Separator(body).grid(row=6, columnspan=2, sticky="ew", pady=3)
        self.details = wrapping_label(body, style="Calc.Result.TLabel", font=app_font(body, 12))
        self.details.grid(row=8, columnspan=2, sticky="ew")
        self.button = DetailsButton(body, self.details)
        self.button.grid(row=7, columnspan=2, sticky="w")
        self.macro = False
        theme.on_change(body, self._colors)

        self.summary, summary = theme.calculator_section(right, "Energy composition")
        self.summary.grid(row=0, sticky="ew")
        self.bar = tk.Canvas(summary, width=1, height=pixels(right, 34), highlightthickness=0)
        self.bar.grid(row=0, columnspan=4, sticky="ew", pady=6)
        self.share = 0
        self.bar.bind("<Configure>", self._bar)
        self.bar.bind("<<AstroScaleChanged>>", lambda _: self.bar.configure(height=pixels(right, 34)))
        self.parts = []
        for i in (1, 2):
            dot = ttk.Label(summary, text="■", style="Astro.Panel.TLabel")
            dot.grid(row=i, column=0, padx=(0, 8))
            name, number = _row(summary, i, "", column=1)
            percent = ttk.Label(summary, style="Astro.Panel.TLabel")
            percent.grid(row=i, column=3, sticky="e")
            self.parts.append((dot, name, number, percent))

        self.log = tk.StringVar(right, "Linear")
        self.buttons = []

        def controls(heading):
            for col, mode in enumerate(("Linear", "Log"), 1):
                button = ttk.Radiobutton(heading, text=mode, variable=self.log, value=mode,
                                         style="MassEnergy.Mode.Toolbutton", command=self.draw)
                button.grid(row=0, column=col, padx=(0, 4), pady=3)
                self.buttons.append(button)

        self.chart, area = theme.calculator_section(right, "Energy vs. velocity", controls=controls)
        self.chart.grid(row=1, sticky="ew", pady=(10, 0))
        area.columnconfigure(0, weight=1)
        self.plot = ParticlePlot(area)
        self.plot.grid(sticky="ew")
        self.equiv, table = theme.calculator_section(right, "Energy equivalents")
        self.equiv.grid(row=1, sticky="ew", pady=(10, 0))
        self.values = []
        for i, label in enumerate(("Electronvolts", "Electrical energy", "TNT equivalent",
                                   "Solar output time", "Type Ia supernovae")):
            self.values.append(_row(table, i*2, label)[1])
            ttk.Separator(table).grid(row=i*2+1, columnspan=2, sticky="ew", pady=4)
        self.formula = ttk.Label(table, style="Astro.Panel.TLabel", font=app_font(table, 15))
        self.formula.grid(row=10, columnspan=2, pady=10)

    def _colors(self):
        for i, (_, value) in enumerate(self.rows):
            color = theme.colors.ink if self.macro or i == 2 else (theme.colors.link, theme.colors.after)[i]
            value.configure(foreground=color)

    def _bar(self, _event=None):
        bar = self.bar
        bar.delete("all")
        width, height = bar.winfo_width(), bar.winfo_height()
        middle = round(width*self.share)
        font = app_font(bar, 13, "bold")
        colors = (AMBER, "#096ace") if self.macro else ("#096ace", AMBER)
        for start, end, color, percent in ((0, middle, colors[0], round(100*self.share)),
                                           (middle, width, colors[1], 100-round(100*self.share))):
            if end <= start:
                continue
            bar.create_rectangle(start, 0, end, height, outline="", fill=color)
            if not self.macro and end-start > font.measure("100%")+8:
                label = ">99%" if percent == 100 and 0 < self.share < 1 else f"{percent}%"
                bar.create_text((start+end)/2, height/2, text=label, font=font,
                                fill="#112134" if color == AMBER else "white")

    def draw(self):
        self.plot.log = self.log.get() == "Log"
        self.plot.draw()

    def _show(self, title, hero, rows, parts, share, notes):
        self.title.configure(text=title)
        self.hero.configure(text=hero)
        for (label, value), (name, number) in zip(self.rows, rows):
            label.configure(text=name)
            value.configure(text=number)
        self.details.configure(text=notes)
        self.button.ready(live=True)
        self.share = share
        self._bar()
        for (dot, label, value, percent), (name, number, color, pct) in zip(self.parts, parts):
            dot.configure(foreground=color)
            label.configure(text=name)
            value.configure(text=number)
            percent.configure(text=pct)
            if pct:
                percent.grid(padx=(12, 0))
            else:
                percent.grid_remove()

    def change_mode(self, macro, reverse):
        self.macro = macro
        self.plot.reverse = reverse
        self._colors()
        self.summary.heading_label.configure(text="Mass distribution" if macro else "Energy composition")
        self.chart.heading_label.configure(text="Velocity vs. energy" if reverse else "Energy vs. velocity")
        for button in self.buttons:
            if reverse:
                button.grid()
            else:
                button.grid_remove()
        if macro:
            self.chart.grid_remove()
            self.equiv.grid()
        else:
            self.equiv.grid_remove()
            self.chart.grid()

    def conversion(self, data):
        converted, remaining = mass_label(data.converted), mass_label(data.remaining)
        p = data.percent
        remainder = f"{100-p:.6g}%"
        if p > 0 and remainder == "100%":
            remainder = "≈ 100%"
            if remaining == mass_label(data.initial):
                remaining = "≈ " + remaining
        self._show("Energy released", energy_label(data.energy),
                   (("Mass converted", converted), ("Remaining mass", remaining),
                    ("Full conversion", energy_label(data.full))),
                   (("Converted to energy", converted, AMBER, f"{format_number(p, precision=5)}%"),
                    ("Remaining mass", remaining, BLUE, remainder)), p/100,
                   f"Energy released   {data.energy:.10g} J\n"
                   "Efficiency is the fraction of initial rest mass converted to energy. "
                   "Coal uses 25.8 MJ per kg of bituminous coal, excluding atmospheric oxygen from the "
                   "input mass. Remaining mass includes the fuel that ends up in combustion gases. "
                   "Fission and hydrogen fusion are approximate examples. Annihilation includes both reactants.\n\n"
                   "Electrical energy is an equivalent amount, before conversion losses. "
                   "One Type Ia comparison uses 1.5 × 10⁴⁴ J. Actual explosions vary.")
        for label, value in zip(self.values, equivalents(data.energy)):
            label.configure(text=value)
        self.formula.configure(text=f"E = ηmc²      η = {format_number(p/100, precision=6)}")

    def particle(self, data):
        rest, kinetic, total = (particle_label(data[key]) for key in ("rest", "kinetic", "total"))
        speed = format_si_quantity(data["velocity"], "m/s")
        if data["velocity"] >= 1000:
            speed = format_number(data["velocity"]/1000, precision=12 if data["beta"] > .999 else 9) + " km/s"
            if data["beta"] > .999999999999:
                speed = "< 299,792.458 km/s"
        reverse = self.plot.reverse
        title, main = ("Velocity", velocity_label(data["beta"])) if reverse else ("Total energy", total)
        notes = [
            "E₀ = mc²     E = γE₀     KE = E − E₀",
            "v = c √(1 − (E₀/E)²)",
            "γ = 1 / √(1 − (v/c)²)",
            f"Speed   {data['velocity']:.15g} m/s",
            f"Mass   {data['mass']:.10g} kg",
            f"Total energy divided by c²   {data['mass'] * data['gamma']:.8g} kg",
        ]
        for key in ("rest", "kinetic", "total"):
            notes.append(f"\n{key.capitalize()} energy")
            notes.extend(f"{data[key]/factor:.9g} {unit}" for unit, factor in ENERGY_EV.items())
        notes.append("\nMass conversions")
        notes.extend(f"{data['mass']/MASS_UNITS[u]:.9g} {u}" for u in ("kg", "t", "kt", "Mt"))
        self._show(title, main,
                   (("Speed", speed) if reverse else ("Rest energy", rest),
                    ("Kinetic energy", kinetic), ("Lorentz factor γ", format_number(data["gamma"], precision=6))),
                   (("Rest energy", rest, BLUE, ""), ("Kinetic energy", kinetic, AMBER, "")),
                   data["rest"]/data["total"], "\n".join(notes))
        self.plot.data = data
        self.draw()
