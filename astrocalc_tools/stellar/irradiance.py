"""Stellar irradiance at a chosen distance and the Stellar Constant tab."""

import math
from decimal import Decimal

from ..catalogue.models import EARTH_ID, SUN_ID
from ..catalogue.objects import OBJECTS_BY_ID, luminous_objects
from ..catalogue.presets import preset_groups, solar_planets
from ..core.constants import SOLAR_LUMINOSITY_W
from ..core.formatting import format_number, format_si_quantity
from ..core.units import AU_M, DISTANCE_UNITS_M, LUMINOSITY_UNITS_W


def stellar_irradiance(luminosity, luminosity_unit, distance, distance_unit):
    """Return the irradiance from an isotropic star at the given distance in W/m²."""
    if not math.isfinite(luminosity) or luminosity <= 0:
        raise ValueError("Luminosity must be a finite number greater than zero.")
    if not math.isfinite(distance) or distance <= 0:
        raise ValueError("Distance must be a finite number greater than zero.")
    if luminosity_unit not in LUMINOSITY_UNITS_W:
        raise ValueError("Choose L☉ or W for luminosity.")
    if distance_unit not in DISTANCE_UNITS_M:
        raise ValueError("Choose AU, km, m, ly, or pc for distance.")

    # Taking the square root first avoids overflow in L or r² before evaluating L / (4πr²).
    root_power = math.sqrt(luminosity) * math.sqrt(LUMINOSITY_UNITS_W[luminosity_unit])
    root_flux = root_power / math.sqrt(4 * math.pi) / distance / DISTANCE_UNITS_M[distance_unit]
    irradiance = root_flux * root_flux
    if not math.isfinite(irradiance) or irradiance <= 0:
        raise ValueError("Irradiance is outside the supported numeric range.")
    return irradiance


_SUNLIGHT_AT_1_AU = Decimal(stellar_irradiance(1, "L☉", 1, "AU"))


def irradiance_details(flux):
    """Give equivalent flux densities and the ratio to sunlight at 1 AU."""
    # Decimal keeps the converted values representable even at the limits of a float.
    watts = Decimal(f"{flux:.6g}").normalize()
    relative = Decimal(flux) / _SUNLIGHT_AT_1_AU
    return (
        f"{watts:,f} W/m²\n"
        f"{format_number(watts, precision=6, scientific=True)} W/m² (scientific notation)\n"
        f"{format_number(watts.scaleb(-4), precision=6)} W/cm²\n"
        f"{format_number(watts.scaleb(3), precision=6)} erg·s⁻¹·cm⁻² (CGS)\n"
        f"{format_number(relative, precision=6)} × sunlight at Earth (1 AU)"
    )


def build_stellar_constant_tab(root):
    """Live irradiance comparison at a custom distance or a planet's orbital scale."""
    import tkinter as tk
    from tkinter import ttk
    from ..ui import theme
    from ..ui.appearance import app_font, bind_width, pixels, responsive_grid
    from ..ui.grouped_picker import GroupedPicker
    from ..ui.scrolling import bind_page_scroll, themed_page
    from ..ui.widgets import DetailsButton, FieldError, quantity_field, read_number, wrapping_label
    from .irradiance_plot import IrradiancePlot

    for child in root.winfo_children():
        child.destroy()
    style = ttk.Style(root)

    def refresh_style():
        style.configure("Planet.Astro.Secondary.TButton", font=app_font(root, 12), padding=(2, 5))
        style.map("Planet.Astro.Secondary.TButton", background=[("selected", theme.colors.selection), ("active", theme.colors.hover)],
                  bordercolor=[("selected", theme.colors.link)], foreground=[("selected", theme.colors.link)])

    theme.on_change(root, refresh_style)

    viewport, page = themed_page(root)
    inputs = ttk.Frame(page, style="Astro.Page.TFrame")
    output = ttk.Frame(page, style="Astro.Page.TFrame")
    inputs.columnconfigure(0, weight=1)
    output.columnconfigure(0, weight=1)
    sources = {obj.preset_name: obj for obj in luminous_objects()}
    # Preserve the solar-constant reference at exactly 1 AU, independent of the
    # fitted Earth–Moon barycentre orbit used for dynamical calculations.
    planets = {obj.preset_name: 1.0 if obj.object_id == EARTH_ID else obj.orbit.semimajor_axis_au
               for obj in solar_planets()}
    source = tk.StringVar(root)
    power = tk.StringVar(root)
    distance = tk.StringVar(root)
    markers = tk.BooleanVar(root, False)
    active_planet = None
    updating = False

    def quantity(panel, row, label, variable, units):
        _, entry, unit = quantity_field(panel, row, label, units, variable=variable)
        entry.bind("<Return>", lambda _: calculate())
        entry.bind("<KP_Enter>", lambda _: calculate())
        return entry, unit

    panel, radiation = theme.calculator_section(inputs, "Radiation source")
    panel.grid(row=0, column=0, sticky="ew")
    ttk.Label(radiation, text="Object preset", style="Astro.Panel.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 8))
    picker = GroupedPicker(radiation, variable=source, groups=[*preset_groups(sources), ("", ["Custom"])],
                           command=lambda name: choose_source(name))
    picker.configure(width=10)
    picker.grid(row=0, column=1, columnspan=2, sticky="ew", pady=(2, 6))
    power_entry, power_unit = quantity(radiation, 1, "Luminosity", power, LUMINOSITY_UNITS_W)
    panel, ranges = theme.calculator_section(inputs, "Distance from source")
    panel.grid(row=1, column=0, sticky="ew", pady=(12, 0))
    range_entry, range_unit = quantity(ranges, 0, "Distance", distance, DISTANCE_UNITS_M)
    buttons = ttk.Frame(ranges, style="Astro.Panel.TFrame")
    buttons.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(6, 4))
    planet_buttons = {}
    for name in planets:
        planet_buttons[name] = ttk.Button(buttons, text=name, width=1, style="Planet.Astro.Secondary.TButton",
                                          command=lambda name=name: choose_planet(name))
    ttk.Checkbutton(ranges, text="Show planet markers", variable=markers, style="Irradiance.TCheckbutton",
                    command=lambda: calculate()).grid(row=2, column=0, columnspan=3, sticky="w", pady=4)
    actions = ttk.Frame(inputs, style="Astro.Page.TFrame")
    actions.grid(row=2, column=0, sticky="ew", pady=(12, 0))
    actions.columnconfigure(0, weight=2, uniform="actions")
    actions.columnconfigure(1, weight=1, uniform="actions")
    feedback = FieldError(inputs, 3, columns=1)

    summary = ttk.Frame(output, padding=(12, 8), style="Calc.Result.TFrame")
    summary.grid(row=0, column=0, sticky="ew")
    summary.columnconfigure(0, weight=1, uniform="figures")
    summary.columnconfigure(2, weight=1, uniform="figures")
    ttk.Separator(summary, orient="vertical").grid(row=0, column=1, rowspan=4, sticky="ns", padx=10)
    answers = []
    for title, col, row in (("Stellar irradiance", 0, 0), ("Relative to Earth", 2, 0),
                            ("Earth-equivalent distance", 2, 2)):
        wrapping_label(summary, text=title, style="Calc.Result.TLabel", font=app_font(root, 12)).grid(
            row=row, column=col, sticky="ew")
        value = wrapping_label(summary, style="Value.Calc.Result.TLabel",
                               font=app_font(root, 21 if col == 0 else 14, "bold"))
        value.grid(row=row+1, column=col, rowspan=3 if col == 0 else 1, sticky="ew")
        answers.append(value)
    ttk.Separator(summary).grid(row=4, columnspan=3, sticky="ew", pady=(6, 2))
    details = wrapping_label(summary, style="Calc.Result.TLabel", font=app_font(root, 12))
    details.grid(row=6, columnspan=3, sticky="ew", pady=(4, 0))
    disclosure = DetailsButton(summary, details)
    disclosure.grid(row=5, columnspan=3, sticky="w")
    ttk.Label(output, text="Irradiance vs. distance", style="Astro.Heading.TLabel").grid(
        row=1, column=0, sticky="w", pady=(10, 5))
    plot = IrradiancePlot(output, planets)
    plot.grid(row=2, column=0, sticky="ew")

    def calculate():
        try:
            luminosity = read_number(power, "Luminosity")
            radius = read_number(distance, "Distance")
            flux = stellar_irradiance(luminosity, power_unit.get(), radius, range_unit.get())
        except ValueError as exc:
            feedback.show(exc)
            for label in answers:
                label.configure(text="—")
            details.configure(text="")
            disclosure.state(["disabled"])
            plot.reading = None
            plot.draw()
            return

        feedback.clear()
        relative = Decimal(flux) / _SUNLIGHT_AT_1_AU
        equivalent = math.sqrt(luminosity) * math.sqrt(LUMINOSITY_UNITS_W[power_unit.get()] / SOLAR_LUMINOSITY_W)
        au = radius * (DISTANCE_UNITS_M[range_unit.get()] / AU_M)
        readings = (format_si_quantity(flux, "W/m²"),
                    format_number(relative, precision=5) + " ×",
                    format_number(equivalent, precision=5) + " AU")
        for label, reading in zip(answers, readings):
            label.configure(text=reading)
        explanation = irradiance_details(flux) + "\nF = L / (4πr²) · Isotropic emission, distance from the centre."
        if source.get() in sources:
            explanation += "\n" + sources[source.get()].luminosity.note
        details.configure(text=explanation)
        disclosure.ready(live=True)
        plot.reading = (au, equivalent, relative, markers.get())
        plot.draw()

    def choose_source(name):
        nonlocal updating
        source.set(name)
        if name == "Custom":
            power_entry.focus_set()
        else:
            updating = True
            watts = sources[name].luminosity.watts
            power.set(f"{watts / LUMINOSITY_UNITS_W[power_unit.get()]:.15g}")
            updating = False
        calculate()

    def highlight_planet(name):
        nonlocal active_planet
        active_planet = name
        for planet, button in planet_buttons.items():
            button.state(["selected" if name == planet else "!selected"])

    def choose_planet(name):
        nonlocal updating
        updating = True
        highlight_planet(name)
        distance.set(f"{planets[name] * AU_M / DISTANCE_UNITS_M[range_unit.get()]:.15g}")
        updating = False
        calculate()

    def edited(variable, *_):
        if updating:
            return
        if variable == str(power):
            source.set("Custom")
        else:
            highlight_planet(None)
        calculate()

    def reset():
        power_unit.set("L☉")
        range_unit.set("AU")
        markers.set(False)
        choose_source(OBJECTS_BY_ID[SUN_ID].preset_name)
        choose_planet(OBJECTS_BY_ID[EARTH_ID].preset_name)
        disclosure.ready()
        viewport.yview_moveto(0)
        power_entry.focus_set()

    ttk.Button(actions, text="Calculate", command=calculate, style="Astro.Primary.TButton").grid(
        row=0, column=0, sticky="ew", padx=(0, 6))
    ttk.Button(actions, text="Reset", command=reset, style="Astro.Secondary.TButton").grid(
        row=0, column=1, sticky="ew")
    power_unit.bind("<<ComboboxSelected>>", lambda _: choose_source(source.get()))
    range_unit.bind("<<ComboboxSelected>>", lambda _: choose_planet(active_planet) if active_planet else calculate())
    for variable in (power, distance):
        trace = variable.trace_add("write", edited)
        root.bind("<Destroy>", lambda _, v=variable, t=trace: v.trace_remove("write", t), add="+")

    def layout(width):
        stacked = width < pixels(root, 990)
        left = 0 if stacked else round(width * .405)
        page.columnconfigure(0, weight=0 if not stacked else 1, minsize=left)
        page.columnconfigure(1, weight=0 if stacked else 1)
        responsive_grid(inputs, row=0, column=0, sticky="new", padx=(0, 0 if stacked else 12))
        responsive_grid(output, row=int(stacked), column=0 if stacked else 1, sticky="new",
                        pady=(12 if stacked else 0, 0))
        columns = 4 if (left or width) >= pixels(root, 420) else 2
        for col in range(4):
            buttons.columnconfigure(col, weight=int(col < columns), uniform="planet" if col < columns else "")
        for i, button in enumerate(planet_buttons.values()):
            button.grid(row=i // columns, column=i % columns, sticky="ew", padx=2, pady=2)
        plot.configure(height=max(pixels(root, 255), min(pixels(root, 410), round(viewport.winfo_height() * .52))))

    bind_width(viewport, layout)
    layout(viewport.winfo_width())
    bind_page_scroll(viewport)
    reset()
