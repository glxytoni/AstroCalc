"""Relativistic kinetic energy and particle mass–energy calculators."""

import math

from ..core.constants import LIGHT_SPEED_M_S
from ..core.formatting import format_conversion_value, format_number
from .kinetic import MASS_KG, SPEED_LIMIT, conversions_for, energy_label, kinetic_energy_results, motion
# Preserve the original calculator imports for callers of this module.
from .mass_energy import PARTICLE_MASSES_KG, particle_mass_energy


def build_mass_energy_tab(root, *, header=None):
    """Keep the original builder available without loading Tk for numerical imports."""
    from .mass_energy_tab import build_mass_energy_tab as build

    return build(root, header=header)


def build_kinetic_energy_tab(root):
    """Compare relativistic and classical predictions as the speed changes."""
    import tkinter as tk
    from tkinter import ttk
    from ..ui import theme
    from ..ui.appearance import app_font, bind_split_view, bind_width
    from ..ui.scrolling import bind_page_scroll, themed_page
    from ..ui.widgets import (
        DetailsButton, FieldError, filled_scale, layout_unit_fields, quantity_field, read_number, wrapping_label,
    )
    from .kinetic_plot import KineticPlot

    for child in root.winfo_children():
        child.destroy()
    viewport, page = themed_page(root)
    left = ttk.Frame(page, style="Astro.Page.TFrame")
    left.columnconfigure(0, weight=1)
    panel, setup = theme.calculator_section(left, "Motion setup")
    panel.grid(row=0, sticky="ew")
    mass, velocity = tk.StringVar(root), tk.StringVar(root)
    fields = [
        quantity_field(setup, 0, "Mass", MASS_KG, variable=mass, unit_width=12),
        quantity_field(setup, 1, "Velocity", SPEED_LIMIT, variable=velocity, unit_width=12),
    ]
    mass_unit, speed_unit = (row[2] for row in fields)
    position = tk.DoubleVar(root)
    precision = tk.BooleanVar(root)
    scale = tk.StringVar(root, "Linear")
    pending = None

    def slide(value):
        t = round(float(value)) / 10000
        beta = 1 - 10**(-8*t) if precision.get() else min(t, .9999)
        velocity.set(f"{beta * SPEED_LIMIT[speed_unit.get()]:.15g}")
        calculate()

    slider = filled_scale(setup, "Kinetic", position, slide, 0, 10000)
    slider.grid(row=4, columnspan=3, sticky="ew", pady=(10, 0))
    labels = ttk.Frame(setup, style="Astro.Panel.TFrame")
    labels.grid(row=5, columnspan=3, sticky="ew")
    ticks = []
    for col, anchor in enumerate(("w", "center", "e")):
        labels.columnconfigure(col, weight=1, uniform="ticks")
        tick = ttk.Label(labels, style="Astro.Panel.TLabel", font=app_font(root, 11), anchor=anchor)
        tick.grid(row=0, column=col, sticky="ew")
        ticks.append(tick)

    options = ttk.Frame(setup, style="Astro.Panel.TFrame")
    options.grid(row=6, columnspan=3, sticky="ew", pady=(8, 10))
    options.columnconfigure(0, weight=1)
    converted = wrapping_label(options, style="Astro.Panel.TLabel", font=app_font(root, 12))
    converted.grid(row=0, column=0, sticky="ew")
    theme.on_change(converted, lambda: converted.configure(foreground=theme.colors.link))
    ttk.Checkbutton(options, text="Precision mode", style="Kinetic.Panel.TCheckbutton",
                    variable=precision, command=lambda: sync_plot()).grid(row=0, column=1, sticky="e")
    actions = ttk.Frame(setup, style="Astro.Panel.TFrame")
    actions.grid(row=7, columnspan=3, sticky="ew", pady=(0, 4))
    actions.columnconfigure(0, weight=3, uniform="actions")
    actions.columnconfigure(1, weight=2, uniform="actions")
    feedback = FieldError(setup, 8)

    result_panel, result = theme.calculator_section(left, "Results", result=True)
    result_panel.grid(row=1, sticky="ew", pady=(10, 0))
    result.columnconfigure(1, weight=1)
    ttk.Label(result, text="Relativistic kinetic energy", style="Calc.Result.TLabel").grid(
        row=0, columnspan=2, sticky="w")
    hero = wrapping_label(result, style="Value.Calc.Result.TLabel", font=app_font(root, 28, "bold"))
    hero.grid(row=1, columnspan=2, sticky="ew", pady=(2, 8))
    ttk.Separator(result).grid(row=2, columnspan=2, sticky="ew", pady=(0, 5))
    values = []
    for row, name in enumerate(("Classical kinetic energy", "Lorentz factor γ", "Relativistic / classical"), 3):
        ttk.Label(result, text=name, style="Calc.Result.TLabel").grid(row=row, column=0, sticky="w")
        value = wrapping_label(result, style="Calc.Result.TLabel", font=app_font(root, 15, "bold"), anchor="e")
        value.grid(row=row, column=1, sticky="ew", padx=(6, 0), pady=3)
        values.append(value)
    theme.on_change(values[0], lambda: values[0].configure(foreground=theme.colors.after))
    ttk.Separator(result).grid(row=6, columnspan=2, sticky="ew", pady=(7, 4))
    details = wrapping_label(result, style="Calc.Result.TLabel", font=app_font(root, 12))
    details.grid(row=8, columnspan=2, sticky="ew", pady=(4, 0))
    disclosure = DetailsButton(result, details)
    disclosure.grid(row=7, columnspan=2, sticky="w")

    def scale_buttons(heading):
        for col, name in enumerate(("Linear", "Log"), 1):
            ttk.Radiobutton(heading, text=name, value=name, variable=scale, command=sync_plot,
                            style="Kinetic.Mode.Toolbutton").grid(row=0, column=col, padx=(0, 4), pady=3)

    def sync_plot():
        plot.logarithmic = scale.get() == "Log"
        plot.precision = precision.get()
        captions = ("0", "0.9999c", "0.99999999c") if plot.precision else ("0", "0.5c", "1.0c")
        for tick, text in zip(ticks, captions):
            tick.configure(text=text)
        if plot.reading is not None:
            beta = plot.reading.beta
            t = -math.log1p(-beta) / (8 * math.log(10)) if plot.precision else beta
            position.set(min(1, t) * 10000)
            plot.draw()

    chart, body = theme.calculator_section(page, "Energy vs. velocity", controls=scale_buttons)
    body.columnconfigure(0, weight=1)
    plot = KineticPlot(body)
    plot.grid(row=0, sticky="ew")

    def cancel(_event=None):
        nonlocal pending
        if pending is not None:
            root.after_cancel(pending)
            pending = None

    def calculate(_event=None):
        cancel()
        try:
            reading = motion((read_number(mass, "Mass"), read_number(velocity, "Velocity")),
                             (mass_unit.get(), speed_unit.get()))
        except ValueError as exc:
            feedback.show(f"{exc} Showing the previous result.")
            return
        feedback.clear()
        beta = reading.beta
        if speed_unit.get() in ("m/s", "km/s"):
            equivalent = f"{format_number(beta * 100, precision=6 if beta < .999 else 15)}% of c"
        else:
            equivalent = f"{format_number(beta * LIGHT_SPEED_M_S / 1000, precision=9 if beta < .999 else 14)} km/s"
        converted.configure(text=equivalent)
        hero.configure(text=energy_label(reading.energy))
        ratio = reading.energy / reading.classical if reading.classical else None
        values[0].configure(text=energy_label(reading.classical))
        values[1].configure(text=f"{reading.gamma:,.3f}")
        values[2].configure(text=f"{ratio:,.2f}×" if ratio is not None else "—")
        rows, _, explanation = conversions_for(reading)
        table = "\n".join(f"{key}    {format_conversion_value(value)} {unit}" for key, value, unit in rows)
        details.configure(text=f"{table}\n\n{explanation}\nClassical KE = ½mv²")
        disclosure.ready(live=True)
        plot.reading = reading
        sync_plot()

    def edited(*_):
        nonlocal pending
        cancel()
        pending = root.after(180, calculate)

    def convert(variable, picker, units):
        old = previous[picker]
        previous[picker] = picker.get()
        try:
            number = read_number(variable, "Value")
        except ValueError:
            calculate()
            return
        before, after = units[old], units[picker.get()]
        converted_value = number / before * after if picker is speed_unit else number * before / after
        short = f"{converted_value:.15g}"
        if picker is speed_unit and number < before and float(short) >= after:
            short = str(min(converted_value, math.nextafter(float(after), 0.)))
        variable.set(short)
        calculate()

    previous = {}

    def reset():
        mass_unit.set("kg")
        speed_unit.set("fraction of c")
        previous.update({mass_unit: "kg", speed_unit: "fraction of c"})
        mass.set("1")
        velocity.set("0.9")
        precision.set(False)
        scale.set("Linear")
        calculate()
        disclosure.ready()
        viewport.yview_moveto(0)
        fields[0][1].focus_set()

    for variable, row, units in zip((mass, velocity), fields, (MASS_KG, SPEED_LIMIT)):
        _, entry, unit = row
        entry.bind("<Return>", calculate)
        entry.bind("<KP_Enter>", calculate)
        unit.bind("<<ComboboxSelected>>", lambda _, v=variable, u=unit, d=units: convert(v, u, d))
        trace = variable.trace_add("write", edited)
        entry.bind("<Destroy>", lambda _, v=variable, t=trace: v.trace_remove("write", t), add="+")
    root.bind("<Destroy>", cancel, add="+")
    ttk.Button(actions, text="Calculate", command=calculate, style="Astro.Primary.TButton").grid(
        row=0, column=0, sticky="ew", padx=(0, 6))
    ttk.Button(actions, text="Reset", command=reset, style="Astro.Secondary.TButton").grid(
        row=0, column=1, sticky="ew")
    bind_width(setup, lambda width: layout_unit_fields(fields, width, stack_below=420))
    bind_split_view(viewport, left, chart, stack_below=917)
    bind_page_scroll(viewport)
    reset()
