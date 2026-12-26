"""Stellar Magnitude calculator, shared results and exposure controls."""

import tkinter as tk
from dataclasses import dataclass
from tkinter import ttk

from ..ui import theme
from ..ui.appearance import app_font, bind_split_view, bind_width, pixels, responsive_grid
from ..ui.scrolling import bind_page_scroll, themed_page
from ..ui.widgets import DetailsButton, read_number, wrapping_label
from .blackbody_color import blackbody_srgb
from .magnitude_inputs import Observation, StarSetup
from .magnitude_plot import MagnitudePlot
from .photometry import (CUSTOM, NAKED_EYE_MAG, SOLAR_TEMPERATURE, brightness_ratio,
                         comparison_target, luminosity_results, magnitude_results)


_EXPOSURE_NOTE = (
    "Auto adjusts to the brighter source. Moving the slider locks that exposure.\n\n"
    f"Eye approximates a dark-adapted eye under a clear, dark sky. At 0 EV, a {NAKED_EYE_MAG:+g} mag "
    "star is barely visible. The slider adjusts both stars together. Click Eye to return to 0 EV. "
    "The glow is illustrative and visibility depends on your display."
)


@dataclass(frozen=True)
class Reading:
    heading: str
    primary: str
    rows: tuple
    explanation: str
    magnitudes: tuple
    captions: tuple
    colors: tuple | None = None


def _observation(form):
    apparent = read_number(form.apparent, "Apparent magnitude")
    distance = read_number(form.distance, "Distance", positive=True)
    in_ly = form.unit.get() == "Light-years"
    absolute, modulus, pc, ly = magnitude_results(apparent, distance, light_years=in_ly)
    magnitude = f"{absolute:.3f}" if abs(absolute) < 1e6 else f"{absolute:.6g}"
    other, suffix = (pc, "pc") if in_ly else (ly, "ly")
    converted = f"{other:,.2f}" if 0.01 <= other < 1e6 else f"{other:.5g}"
    return Reading(
        "Absolute magnitude (M)", f"{magnitude} mag",
        (("Distance modulus", f"{modulus:+.3f} mag"), ("Distance", f"{converted} {suffix}")),
        f"Apparent magnitude (m)   {apparent:.6g} mag\n"
        f"Distance   {pc:.6g} pc · {ly:.6g} ly\n"
        f"Distance modulus (m − M)   {modulus:.6g} mag\n\n"
        "M = m − 5 × (log₁₀(d_pc) − 1)\n"
        f"M = {apparent:.6g} − ({modulus:.6g}) = {magnitude} mag\n\n"
        "Absolute magnitude is the apparent magnitude at 10 pc. Assumes the same photometric band "
        "and no extinction.",
        (absolute, apparent), (("At 10 pc", "M = "), (f"At {pc:.6g} pc", "m = ")),
    )


def _mag(value):
    return (f"{value:+.2f}" if abs(value) < 1e5 else f"{value:+.4g}") + " mag"


def _luminosity(form):
    power = read_number(form.power, "Luminosity", positive=True)
    distance = read_number(form.distance, "Distance", positive=True)
    temperature = (read_number(form.temperature, "Temperature", positive=True)
                   if form.temperature.get().strip() else SOLAR_TEMPERATURE)
    apparent, absolute, modulus, pc, ly = luminosity_results(
        power, form.power_unit.get(), distance, temperature, light_years=form.unit.get() == "Light-years")
    choice = form.target.get()
    custom = read_number(form.custom, "Reference magnitude") if choice == CUSTOM else None
    target, reference = comparison_target(choice, apparent, custom)
    ratio = brightness_ratio(apparent, reference)
    source = form.source.get() if form.source.get() in form.stars else "Custom star"
    # Reference colours are illustrative. Reflected sunlight uses a solar tint.
    target_color = {"Vega": "#d2dfff", "Sirius": "#d1deff", "Polaris": "#fff5e8",
                    "Venus": "#fff2dd", "Jupiter": "#ffe5c9", "Sun": "#fff0e4"}.get(target, "#ffffff")
    return Reading(
        "Apparent magnitude (m)", _mag(apparent),
        (("Absolute magnitude", _mag(absolute)), (f"Brightness vs {target}", ratio)),
        f"Distance   {pc:.6g} pc · {ly:.6g} ly\n"
        f"Distance modulus   {modulus:+.3f} mag\n"
        f"Reference   {target} · {_mag(reference)}\n"
        f"Flux ratio   10^(0.4 × ({reference:.4g} − {apparent:.4g})) = {ratio}\n\n"
        f"Estimated visual magnitude using a {temperature:,.6g} K blackbody, the Bessell V filter "
        "and a solar absolute V magnitude of +4.83. Assumes isotropic radiation and no extinction. "
        "Actual stellar spectra may differ. Blank temperature uses 5,772 K.\n\n"
        "References use fixed approximate magnitudes, with Venus and Jupiter near peak brightness. "
        "All objects are shown as points with illustrative colours.",
        (apparent, reference), ((source, ""), (target, "")), (blackbody_srgb(temperature), target_color),
    )


def build_stellar_magnitude_tab(root, *, header=None):
    for child in root.winfo_children():
        child.destroy()
    viewport, page = themed_page(root)
    left = ttk.Frame(page, style="Astro.Page.TFrame")
    left.columnconfigure(0, weight=1)
    mode = tk.StringVar(root, "Magnitude")
    selector = ttk.Frame(header or left, style="Astro.Page.TFrame")
    if header is None:
        selector.grid(row=0, sticky="w", pady=(0, 8))
    else:
        def position_modes(width):
            compact = width < pixels(root, 665)
            responsive_grid(selector, row=int(compact), column=0 if compact else 1,
                            columnspan=3 if compact else 1, sticky="w",
                            padx=(0 if compact else 16, 0), pady=(6 if compact else 0, 0))

        position_modes(0)
        bind_width(header, position_modes)

    panel, results = theme.calculator_section(left, "Results", result=True)
    panel.grid(row=2, sticky="ew", pady=(10, 0))
    results.columnconfigure(1, weight=1)
    headline = ttk.Label(results, style="Calc.Result.TLabel")
    headline.grid(row=0, columnspan=2, sticky="w")
    hero = wrapping_label(results, style="Value.Calc.Result.TLabel", font=app_font(root, 28, "bold"))
    hero.grid(row=1, columnspan=2, sticky="ew", pady=(2, 8))
    ttk.Separator(results).grid(row=2, columnspan=2, sticky="ew", pady=(0, 5))
    readings = []
    for row in (3, 4):
        title = ttk.Label(results, style="Calc.Result.TLabel")
        title.grid(row=row, column=0, sticky="w")
        value = wrapping_label(results, style="Value.Calc.Result.TLabel", anchor="e",
                               font=app_font(root, 15, "bold"))
        value.grid(row=row, column=1, sticky="ew", padx=(6, 0), pady=3)
        readings.append((title, value))
    ttk.Separator(results).grid(row=5, columnspan=2, sticky="ew", pady=(7, 4))
    details = wrapping_label(results, style="Calc.Result.TLabel")
    details.grid(row=7, columnspan=2, sticky="ew", pady=(4, 0))
    disclosure = DetailsButton(results, details)
    disclosure.grid(row=6, columnspan=2, sticky="w")

    comparison, body = theme.calculator_section(page, "Brightness comparison")
    body.columnconfigure(0, weight=1)
    plot = MagnitudePlot(body)
    plot.grid(row=0, sticky="ew")
    controls = ttk.Frame(body, style="Astro.Panel.TFrame")
    controls.grid(row=1, sticky="ew", pady=(8, 0))
    controls.columnconfigure(1, weight=1)
    ttk.Label(controls, text="Exposure", style="Astro.Panel.TLabel").grid(row=0, column=0, sticky="w")
    ev_label = ttk.Label(controls, width=9, anchor="e", style="Astro.Panel.TLabel")
    ev_label.grid(row=0, column=1, sticky="e", padx=8)
    position = tk.DoubleVar(root, 0)

    def exposure_preset(*, eye=False):
        position.set(0)
        ev_label.configure(text="0.0 EV")
        auto.state(["!selected" if eye else "selected"])
        eye_button.state(["selected" if eye else "!selected"])
        plot.expose(eye=eye)

    def adjust(value):
        ev = round(float(value), 1)
        if plot.reference is not None and ev == plot.ev:
            return
        auto.state(["!selected"])
        ev_label.configure(text=f"{ev:+.1f} EV" if ev else "0.0 EV")
        plot.expose(ev)

    eye_button = ttk.Button(controls, text="Eye", width=6, style="Magnitude.Astro.Secondary.TButton",
                            command=lambda: exposure_preset(eye=True))
    eye_button.grid(row=0, column=2, sticky="e", padx=(0, 5))
    auto = ttk.Button(controls, text="Auto", width=6, style="Magnitude.Astro.Secondary.TButton",
                      command=exposure_preset)
    auto.grid(row=0, column=3, sticky="e")
    rail = ttk.Frame(controls, style="Astro.Panel.TFrame")
    rail.grid(row=1, columnspan=4, sticky="ew", pady=(4, 0))
    rail.columnconfigure(1, weight=1)
    ttk.Label(rail, text="−10", style="Astro.Panel.TLabel").grid(row=0, column=0)
    slider = ttk.Scale(rail, from_=-10, to=10, orient="horizontal", variable=position, command=adjust,
                       style="Magnitude.Horizontal.TScale", takefocus=True)
    slider.grid(row=0, column=1, sticky="ew", padx=8)
    ttk.Label(rail, text="+10", style="Astro.Panel.TLabel").grid(row=0, column=2)

    def style_controls():
        style = ttk.Style(root)
        c = theme.colors
        style.configure("Magnitude.Mode.Toolbutton", anchor="center", padding=(12, 5))
        style.map("Magnitude.Astro.Secondary.TButton", background=[("selected", c.selection), ("active", c.hover)],
                  bordercolor=[("selected", c.link)], foreground=[("selected", c.link)])
        style.configure("Magnitude.Horizontal.TScale", background=c.link, troughcolor=c.field, gripsize=0,
                        sliderlength=pixels(root, 18), arrowsize=pixels(root, 18),
                        bordercolor=c.edge, lightcolor=c.field, darkcolor=c.field, focuscolor=c.link)
        style.map("Magnitude.Horizontal.TScale", background=[("active", c.teal)])

    theme.on_change(controls, style_controls)
    slider.bind("<<AstroScaleChanged>>", lambda _: style_controls())
    bind_split_view(viewport, left, comparison, stack_below=795)

    pending = None

    def cancel(_event=None):
        nonlocal pending
        if pending is not None:
            root.after_cancel(pending)
            pending = None

    last = {}

    def display(reading, live):
        headline.configure(text=reading.heading)
        hero.configure(text=reading.primary)
        for (caption, label), (name, value) in zip(readings, reading.rows):
            caption.configure(text=name)
            label.configure(text=value)
        details.configure(text=reading.explanation + "\n\n" + _EXPOSURE_NOTE)
        disclosure.ready(live=live)
        plot.compare(reading.magnitudes, reading.captions, reading.colors)

    def calculate(_event=None, *, live=False):
        cancel()
        key = mode.get()
        form, evaluate = modes[key]
        try:
            reading = evaluate(form)
        except ValueError as exc:
            form.feedback.show(f"{exc} Showing the previous result.")
            if key in last:
                display(last[key], live=True)
            return
        form.feedback.clear()
        last[key] = reading
        display(reading, live)

    def edited(*_):
        nonlocal pending
        cancel()
        pending = root.after(250, lambda: calculate(live=True))

    def reset():
        form, _ = modes[mode.get()]
        form.reset()
        exposure_preset()
        calculate()
        viewport.yview_moveto(0)
        form.focus()

    def switch():
        plot.set_expanded(mode.get() == "Luminosity")
        for key, (form, _) in modes.items():
            if key == mode.get():
                form.panel.grid(row=1, column=0, sticky="ew")
            else:
                form.panel.grid_remove()
        calculate(live=True)
        viewport.yview_moveto(0)

    modes = {
        "Magnitude": (Observation(left, calculate, edited, reset), _observation),
        "Luminosity": (StarSetup(left, calculate, edited, reset), _luminosity),
    }
    for col, key in enumerate(modes):
        ttk.Radiobutton(selector, text=key, variable=mode, value=key, command=switch,
                        style="Magnitude.Mode.Toolbutton").grid(row=0, column=col, sticky="ew")
    root.bind("<Destroy>", cancel, add="+")
    bind_page_scroll(viewport)
    switch()
    reset()
