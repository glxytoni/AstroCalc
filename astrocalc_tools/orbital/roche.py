"""Fluid and rigid Roche limits."""

import math
import webbrowser

from ..catalogue.models import SATURN_ID
from ..catalogue.objects import OBJECTS_BY_ID
from ..catalogue.presets import density_bodies, preset_groups
from ..catalogue.references import density_reference
from ..core.constants import EARTH_RADIUS_M
from .roche_presets import MATERIALS


def calculate_roche_limits(radius_km, primary_g_cm3, secondary_g_cm3):
    """Return the fluid and rigid distances from the primary's centre, in metres."""
    if not all(math.isfinite(value) and value > 0 for value in (radius_km, primary_g_cm3, secondary_g_cm3)):
        raise ValueError("Radius and densities must be finite and greater than zero.")
    radius_m = radius_km * 1000
    # Both densities have the same units. Take roots first to avoid overflowing their quotient.
    ratio = primary_g_cm3 ** (1 / 3) / secondary_g_cm3 ** (1 / 3)
    fluid_m = radius_m * ratio * 2.44
    rigid_m = radius_m * ratio * 1.26
    if not all(math.isfinite(value) and value > 0 for value in (fluid_m, rigid_m)):
        raise ValueError("Values are outside the supported numeric range.")
    return fluid_m, rigid_m


def build_roche_tab(root):
    """Build the Roche Limit tool inside its calculator tab."""
    import tkinter as tk
    from tkinter import ttk
    from ..ui import theme
    from ..ui.appearance import app_font, bind_split_view, bind_width, pixels
    from ..ui.grouped_picker import GroupedPicker
    from ..ui.scrolling import bind_page_scroll, themed_page
    from ..ui.widgets import DetailsButton, FieldError, field_label, quantity_field, read_number, wrapping_label
    from .roche_plot import FLUID_COLOR, RIGID_COLOR, RocheView

    for widget in root.winfo_children():
        widget.destroy()

    viewport, page = themed_page(root)
    left = ttk.Frame(page, style="Astro.Page.TFrame")
    left.columnconfigure(0, weight=1)
    setup_panel, inputs = theme.calculator_section(left, "Roche setup")
    setup_panel.grid(row=0, sticky="ew")
    inputs.columnconfigure(1, weight=1)
    view_panel, view = theme.calculator_section(page, "Roche limit view")
    view.columnconfigure(0, weight=1)
    plot = RocheView(view)
    plot.grid(row=0, sticky="ew")

    bind_split_view(viewport, left, view_panel, stack_below=850)

    primaries = density_bodies(require_radius=True)
    examples = density_bodies()
    secondary_presets = {**MATERIALS, **{
        label: (obj.physical.bulk_density_g_cm3, density_reference(obj))
        for label, obj in examples.items()
    }}
    default = OBJECTS_BY_ID[SATURN_ID]
    primary = tk.StringVar(root, default.preset_name)
    secondary = tk.StringVar(root, "Water ice")
    radius = tk.StringVar(root, str(default.physical.mean_radius_km))
    density = tk.StringVar(root, str(default.physical.bulk_density_g_cm3))
    companion = tk.StringVar(root, str(MATERIALS["Water ice"][0]))
    updating = False

    def field(title, variable, row, unit):
        _, entry, _ = quantity_field(inputs, row, title, unit, variable=variable, width=9)
        entry.bind("<Return>", lambda _event: calculate())
        entry.bind("<KP_Enter>", lambda _event: calculate())
        return entry

    field_label(inputs, 0, "Primary body")
    body_box = GroupedPicker(inputs, variable=primary,
                             groups=(*preset_groups(primaries), (None, ("Custom",))),
                             command=lambda name: choose_primary(name))
    body_box.configure(width=12)
    body_box.grid(row=0, column=1, columnspan=2, sticky="ew", pady=4)
    radius_entry = field("Mean radius", radius, 1, "km")
    field("Mean density", density, 2, "g/cm³")
    ttk.Separator(inputs).grid(row=3, columnspan=3, sticky="ew", pady=8)
    ttk.Label(inputs, text="Secondary body", font=app_font(root, 13, "bold"),
              style="Astro.Panel.TLabel").grid(row=4, columnspan=3, sticky="w")
    field_label(inputs, 5, "Density preset")
    picker = GroupedPicker(inputs, variable=secondary,
                           groups=(("Materials", MATERIALS), *preset_groups(examples), (None, ("Custom",))),
                           command=lambda name: choose_secondary(name))
    picker.grid(row=5, column=1, columnspan=2, sticky="ew", pady=4)
    field("Density", companion, 6, "g/cm³")

    actions = ttk.Frame(inputs, style="Astro.Panel.TFrame")
    actions.grid(row=7, columnspan=3, sticky="ew", pady=(6, 0))
    actions.columnconfigure(0, weight=2, uniform="action")
    actions.columnconfigure(1, weight=1, uniform="action")
    ttk.Button(actions, text="Calculate & Draw", style="Astro.Primary.TButton",
               command=lambda: calculate()).grid(row=0, column=0, sticky="ew")
    ttk.Button(actions, text="Reset", style="Astro.Secondary.TButton",
               command=lambda: reset()).grid(row=0, column=1, sticky="ew", padx=(6, 0))
    feedback = FieldError(inputs, 8, gap=4)

    result_panel, results = theme.calculator_section(left, "Results", result=True)
    result_panel.grid(row=1, sticky="ew", pady=(10, 0))
    results.columnconfigure(0, weight=1)
    readings = []
    for i, (title, color) in enumerate((("Rigid limit", RIGID_COLOR), ("Fluid limit", FLUID_COLOR))):
        line = ttk.Frame(results, style="Astro.Card.TFrame", padding=(8, 4))
        line.grid(row=i, sticky="ew", pady=2)
        line.columnconfigure(1, weight=1)
        line.columnconfigure(2, weight=2)
        dist, relative = tk.StringVar(root), tk.StringVar(root)
        readings.append((dist, relative))
        ttk.Label(line, text="●", foreground=color, style="Astro.Result.TLabel").grid(row=0, column=0, padx=(0, 5))
        ttk.Label(line, text=title, style="Astro.Result.TLabel").grid(row=0, column=1, sticky="w")
        wrapping_label(line, textvariable=dist, font=app_font(root, 15, "bold"),
                       style="Astro.Result.TLabel").grid(row=0, column=2, sticky="ew", padx=(6, 0))
        relative_label = wrapping_label(line, textvariable=relative, style="Astro.Result.TLabel")

        def layout_reading(width, frame=line, label=relative_label):
            wide = width >= pixels(root, 480)
            frame.columnconfigure(3, weight=2 if wide else 0)
            label.grid(row=0 if wide else 1, column=3 if wide else 2, sticky="ew", padx=(6, 0))

        layout_reading(0)
        bind_width(line, layout_reading)
    origin = tk.StringVar(root)
    wrapping_label(results, textvariable=origin, style="Calc.Result.TLabel").grid(row=2, sticky="ew", pady=4)
    details = ttk.Frame(results, style="Calc.Result.TFrame")
    details.grid(row=4, sticky="ew", pady=(5, 0))
    details.columnconfigure(0, weight=1)
    detail_text = tk.StringVar(root)
    wrapping_label(details, textvariable=detail_text, style="Calc.Result.TLabel").grid(row=0, sticky="ew")
    source_buttons = []
    for row in (1, 2):
        link = ttk.Button(details, style="Calc.Result.Astro.Details.TButton")
        link.grid(row=row, sticky="w")
        source_buttons.append(link)
    details_button = DetailsButton(results, details)
    details_button.grid(row=3, sticky="w")

    def clear_results():
        feedback.clear()
        for dist, relative in readings:
            dist.set("—")
            relative.set("")
        origin.set("Distances from the primary’s centre")
        details_button.clear()
        plot.clear()

    def edited(is_primary):
        if updating:
            return
        if is_primary:
            primary.set("Custom")
        else:
            secondary.set("Custom")
        clear_results()

    def choose_primary(name):
        nonlocal updating
        updating = True
        try:
            primary.set(name)
            if name in primaries:
                phys = primaries[name].physical
                radius.set(str(phys.mean_radius_km))
                density.set(str(phys.bulk_density_g_cm3))
        finally:
            updating = False
        refresh_preset()

    def choose_secondary(name):
        nonlocal updating
        updating = True
        try:
            secondary.set(name)
            if name in secondary_presets:
                companion.set(str(secondary_presets[name][0]))
        finally:
            updating = False
        refresh_preset()

    def refresh_preset():
        if all(v.get().strip() for v in (radius, density, companion)):
            calculate()
        else:
            clear_results()

    def calculate():
        try:
            r = read_number(radius, "Primary radius", positive=True)
            rho = read_number(density, "Primary density", positive=True)
            secondary_rho = read_number(companion, "Secondary density", positive=True)
            fluid, rigid = calculate_roche_limits(r, rho, secondary_rho)
        except (ValueError, ArithmeticError) as exc:
            clear_results()
            feedback.show(exc)
            return

        feedback.clear()
        name = primary.get()
        body = name if name in primaries else "primary"
        radius_m = r * 1000
        for (dist, relative), metres in zip(readings, (rigid, fluid)):
            km = metres / 1000
            dist.set(f"{km:,.0f} km" if 1 <= km < 1e10 else f"{km:.4g} km")
            text = f"{metres/radius_m:.2f} {body} radii"
            if metres < radius_m:
                text += " · Inside the primary"
            relative.set(text)
        origin.set(f"Distances from {name}’s centre" if name in primaries else "Distances from the primary’s centre")
        detail_text.set(
            f"Primary radius  {r:,g} km\nPrimary density  {rho:g} g/cm³\nSecondary density  {secondary_rho:g} g/cm³\n\n"
            f"Rigid limit  {rigid/EARTH_RADIUS_M:.3f} Earth radii\nFluid limit  {fluid/EARTH_RADIUS_M:.3f} Earth radii\n\n"
            "d = k × R × (primary density / secondary density)^(1/3)\n"
            "k = 1.26 for the rigid estimate and 2.44 for the fluid estimate. "
            "Both models omit material strength."
        )
        primary_source = density_reference(primaries[name]) if name in primaries else None
        secondary_source = secondary_presets[secondary.get()][1] if secondary.get() in secondary_presets else None
        sources = (primary_source, secondary_source if secondary_source != primary_source else None)
        for link, source in zip(source_buttons, sources):
            if source:
                title, url = source
                link.configure(text=title, command=lambda u=url: webbrowser.open(u))
                link.grid()
            else:
                link.grid_remove()
        details_button.ready()
        plot.set_limits(primaries.get(name), radius_m, rigid, fluid)

    def reset():
        for var in (radius, density, companion):
            var.set("")
        viewport.yview_moveto(0)
        radius_entry.focus_set()

    traces = [(v, v.trace_add("write", lambda *_, p=is_primary: edited(p)))
              for v, is_primary in ((radius, True), (density, True), (companion, False))]

    def release(_event):
        for var, trace in traces:
            var.trace_remove("write", trace)

    inputs.bind("<Destroy>", release)
    bind_page_scroll(viewport, exclude=plot.canvas)
    calculate()
    radius_entry.focus_set()
