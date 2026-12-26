"""Planck15 cosmological distances and the redshift diagram."""

import math
from functools import lru_cache

from astropy.cosmology import Planck15
from scipy.integrate import quad

from ..core.constants import LIGHT_SPEED_M_S
from ..core.units import LIGHT_YEAR_M, PARSEC_M


def redshift_to_proper_distance(z):
    """
    Calculate the present-day proper (comoving) distance
    from cosmological redshift using Planck15 cosmology.

    Returns distance in meters.
    """

    if not math.isfinite(z) or z < 0:
        raise ValueError("Enter a finite, non-negative redshift.")
    return Planck15.comoving_distance(z).to_value("m")


@lru_cache(maxsize=1)
def _observable_universe_radius_m():
    """Present particle horizon in the same cosmology, calculated only once."""
    integral = quad(
        lambda a: Planck15.inv_efunc(1.0 / a - 1.0) / (a * a),
        0.0, 1.0, epsabs=1e-10, epsrel=1e-10,
    )[0]
    return LIGHT_SPEED_M_S / Planck15.H0.to_value("1/s") * integral


def redshift_results(z):
    distance = redshift_to_proper_distance(z)
    horizon = _observable_universe_radius_m()
    lookback = Planck15.lookback_time(z).to_value("Gyr")
    if not all(math.isfinite(value) for value in (distance, lookback)) or not 0 <= distance <= horizon:
        raise ValueError("This redshift is outside the supported numerical range.")
    return {
        "z": z, "distance_m": distance, "distance_pc": distance / PARSEC_M,
        "distance_gly": distance / LIGHT_YEAR_M / 1e9,
        "horizon_gly": horizon / LIGHT_YEAR_M / 1e9,
        "fraction": distance / horizon, "lookback_gyr": lookback,
    }


def build_redshift_tab(root):
    """Scrollable result cards and a linear, observer-centred distance diagram."""
    import tkinter as tk
    from tkinter import ttk
    from ..ui import theme
    from ..ui.appearance import app_font, bind_split_view, bind_width, pixels, responsive_grid
    from ..ui.plots import bind_plot_resize, plot_height
    from ..ui.scrolling import bind_page_scroll, themed_page
    from ..ui.widgets import DetailsButton, FieldError, wrapping_label

    for widget in root.winfo_children():
        widget.destroy()
    meter_style = "Redshift.Horizontal.TProgressbar"
    viewport, page = themed_page(root)
    left = ttk.Frame(page, style="Astro.Page.TFrame")
    left.columnconfigure(0, weight=1)
    setup_panel, inputs = theme.calculator_section(left, "Redshift input")
    setup_panel.grid(row=0, sticky="ew")
    inputs.columnconfigure(1, weight=1)
    ttk.Label(inputs, text="Redshift (z)", style="Astro.Panel.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 10))
    z_entry = ttk.Entry(inputs, width=10, style="Astro.Panel.TEntry")
    z_entry.grid(row=0, column=1, sticky="ew")
    ttk.Label(inputs, text="Planck15 · flat ΛCDM", style="Astro.Panel.TLabel").grid(
        row=1, columnspan=2, sticky="w", pady=(5, 8))
    actions = ttk.Frame(inputs, style="Astro.Panel.TFrame")
    actions.grid(row=2, columnspan=2, sticky="ew")
    actions.columnconfigure(0, weight=2, uniform="actions")
    actions.columnconfigure(1, weight=1, uniform="actions")
    feedback = FieldError(inputs, 3, columns=2, gap=10)

    results_panel, results = theme.calculator_section(left, "Results", result=True)
    results_panel.grid(row=1, column=0, sticky="ew", pady=(10, 0))
    results.columnconfigure(0, weight=1)
    distance_text = tk.StringVar(master=root, value="—")
    fraction_text = tk.StringVar(master=root, value="Calculate to show the distance.")
    time_text = tk.StringVar(master=root, value="—")
    details_text = tk.StringVar(master=root)
    for row, options in enumerate((
        {"text": "Proper distance today", "style": "Calc.Result.TLabel"},
        {"textvariable": distance_text, "font": app_font(root, 21, "bold"), "style": "Value.Calc.Result.TLabel"},
        {"text": "Lookback time", "style": "Calc.Result.TLabel"},
        {"textvariable": time_text, "font": app_font(root, 17, "bold"), "style": "Value.Calc.Result.TLabel"},
    )):
        wrapping_label(results, **options).grid(row=row, sticky="ew", pady=(2, 4))
    meter = ttk.Progressbar(results, maximum=1, style=meter_style)
    meter.grid(row=4, sticky="ew", pady=(6, 2))
    wrapping_label(results, textvariable=fraction_text, style="Calc.Result.TLabel").grid(row=5, sticky="ew")
    expanded = wrapping_label(results, textvariable=details_text, style="Calc.Result.TLabel")
    expanded.grid(row=7, sticky="ew", pady=(6, 0))
    last_result = None
    details_button = DetailsButton(results, expanded)
    details_button.grid(row=6, column=0, sticky="w", pady=(6, 0))
    view_panel, view = theme.calculator_section(page, "Observable universe")
    view.columnconfigure(0, weight=1)
    canvas = tk.Canvas(view, width=1, height=pixels(root, 360), background="#081426", highlightthickness=0)
    canvas.grid(row=0, column=0, sticky="ew")
    wrapping_label(view, text="Distances today, shown on a linear scale.", style="Astro.Panel.TLabel").grid(
        row=1, column=0, sticky="ew", pady=(10, 0))

    def draw():
        # Redraw saved results without repeating cosmology calculations.
        width, height = canvas.winfo_width(), canvas.winfo_height()
        canvas.delete("all")
        if width < 60:
            return
        margin = pixels(canvas, 12)
        header = app_font(root, 11).metrics("linespace") + margin
        cx, cy = width / 2, (height + header) / 2
        radius = max(1, min(cx, height - cy) - margin)
        for i in range(1, 5):
            ring = radius * i / 5
            canvas.create_oval(cx-ring, cy-ring, cx+ring, cy+ring, outline="#324a62", dash=(2, 4))
        canvas.create_oval(cx-radius, cy-radius, cx+radius, cy+radius,
                           outline="#9ba9bd", width=2, tags="horizon")
        horizon_label = (f"Observable radius: {last_result['horizon_gly']:.2f} billion ly"
                         if last_result else "Observable universe")
        canvas.create_text(width-margin, margin, anchor="ne", text=horizon_label, fill="#e6edf5",
                           width=max(1, width-20), font=app_font(root, 11))
        if last_result is not None:
            tip = cx + radius * last_result["fraction"]
            if tip > cx:
                canvas.create_line(cx, cy, tip, cy, fill="#65d6ff", width=pixels(canvas, 3), tags="distance_arrow")
            dot = pixels(canvas, 4)
            canvas.create_oval(tip-dot, cy-dot, tip+dot, cy+dot, fill="#65d6ff", outline="")
            canvas.create_text(tip, cy-margin, text=f"z = {last_result['z']:g}", anchor="se",
                               fill="#65d6ff", font=app_font(root, 11))
            distance_ly = last_result["distance_gly"] * 1e9
            if distance_ly >= 1e9:
                distance_label = f"{distance_ly / 1e9:,.4g} billion ly"
            elif distance_ly >= 1e6:
                distance_label = f"{distance_ly / 1e6:,.4g} million ly"
            else:
                distance_label = f"{distance_ly:,.4g} ly"
            label = canvas.create_text(
                tip, cy+margin, text=distance_label, anchor="n",
                fill="#65d6ff", font=app_font(root, 11),
                width=max(1, width-24), tags="distance_label",
            )
            # Keep the caption inside the canvas, even near the horizon.
            x1, _, x2, _ = canvas.bbox(label)
            canvas.move(label, max(0, 12-x1) - max(0, x2-(width-12)), 0)
        origin_radius = pixels(canvas, 4)
        canvas.create_oval(cx-origin_radius, cy-origin_radius, cx+origin_radius, cy+origin_radius,
                           fill="#ffe3a1", outline="", tags="milky_way")
        canvas.create_text(cx-pixels(canvas, 12), cy, text="Milky Way", anchor="e",
                           fill="#ffe3a1", font=app_font(root, 11))

    bind_plot_resize(canvas, draw, height=lambda width: plot_height(canvas, width, minimum=240, maximum=460))

    bind_split_view(viewport, left, view_panel, stack_below=780, gap=16, stack_gap=16)

    def resize_actions(width):
        # Stack actions too when the user makes the whole tab very narrow.
        responsive_grid(reset_button, row=1 if width < pixels(viewport, 400) else 0,
                          column=0 if width < pixels(viewport, 400) else 1,
                          sticky="ew", padx=0 if width < pixels(viewport, 400) else (8, 0),
                          pady=(8, 0) if width < pixels(viewport, 400) else 0)

    def clear_results():
        nonlocal last_result
        last_result = None
        distance_text.set("—")
        time_text.set("—")
        fraction_text.set("Calculate to show the distance.")
        meter.configure(value=0)
        details_text.set("")
        details_button.clear()
        draw()

    def calculate(_event=None):
        nonlocal last_result
        try:
            data = redshift_results(float(z_entry.get()))
        except (ValueError, ArithmeticError):
            clear_results()
            feedback.show("Enter a finite, non-negative redshift within the numerical range.")
            return
        feedback.clear()
        last_result = data
        distance_text.set(f"{data['distance_gly']:,.4g} billion ly")
        fraction_text.set(f"{data['fraction']:.1%} of the observable radius")
        meter.configure(value=data["fraction"])
        time_text.set(f"{data['lookback_gyr']:,.4g} billion years")
        details_text.set(
            f"Redshift: z = {data['z']:g}\n\n"
            f"Distance today:\n{data['distance_pc']/1e6:,.3f} Mpc\n"
            f"{data['distance_pc']:.6e} pc\n{data['distance_m']:.6e} m\n\n"
            f"Observable radius: {data['horizon_gly']:.2f} billion ly\n"
            "Model: Planck15 (flat ΛCDM).\n"
            "Distance today is comoving distance; it is not light-travel time × c."
        )
        details_button.ready()
        draw()

    def reset():
        z_entry.delete(0, tk.END)
        feedback.clear()
        clear_results()
        viewport.yview_moveto(0)
        z_entry.focus_set()

    ttk.Button(actions, text="Calculate & Draw", command=calculate, style="Astro.Primary.TButton").grid(
        row=0, column=0, sticky="ew")
    reset_button = ttk.Button(actions, text="Reset", command=reset, style="Astro.Secondary.TButton")
    resize_actions(0)
    bind_width(viewport, resize_actions)
    z_entry.bind("<Return>", calculate)
    z_entry.bind("<KP_Enter>", calculate)

    bind_page_scroll(viewport)
    z_entry.insert(0, "3.0")
    calculate()
    z_entry.focus_set()
