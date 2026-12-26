"""Temperature-based stellar classification and the Stellar Spectrum tab."""

import math

from ..core.constants import WIEN_NM_K
from ..core.formatting import format_number
from ..core.spectrum import VISIBLE_END_NM, VISIBLE_START_NM, wavelength_region
from .blackbody_color import blackbody_srgb, color_description


SPECTRAL_CLASSES = (
    ("O", 30000, "Blue", "#9bbcff", "T ≥ 30,000 K"),
    ("B", 10000, "Blue-White", "#c4d9ff", "10,000 ≤ T < 30,000 K"),
    ("A", 7500, "White", "#edf2ff", "7,500 ≤ T < 10,000 K"),
    ("F", 6000, "Yellow-White", "#fff8dc", "6,000 ≤ T < 7,500 K"),
    ("G", 5200, "Yellow", "#ffe58a", "5,200 ≤ T < 6,000 K"),
    ("K", 3700, "Orange", "#ffb570", "3,700 ≤ T < 5,200 K"),
    ("M", 0, "Red", "#ef8c82", "0 < T < 3,700 K"),
)


def spectral_class_results(temperature, *, peak_precision=6):
    """Format the estimated spectral class and peak wavelength for a temperature in kelvin."""
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError("Enter a finite surface temperature greater than zero.")
    spectral_class, _, colour, _, temperature_range = next(
        row for row in SPECTRAL_CLASSES if temperature >= row[1]
    )
    wavelength_nm = WIEN_NM_K / temperature
    if not math.isfinite(wavelength_nm) or wavelength_nm <= 0:
        raise ValueError("Temperature is outside the supported numeric range.")

    answers = (spectral_class, f"{wavelength_nm:.{peak_precision}g} nm", wavelength_region(wavelength_nm))
    details = (
        f"Surface temperature: {temperature:,.6g} K\n"
        f"Estimated class: {spectral_class}\n"
        f"Temperature range in this model: {temperature_range}\n"
        f"Class strip colour: {colour}\n\n"
        "Wien's displacement law (wavelength form):\n"
        f"λ_peak = {format_number(WIEN_NM_K, precision=10, scientific=True)} nm·K / T\n"
        f"λ_peak = {WIEN_NM_K:.10g} / {temperature:.6g} = {wavelength_nm:.6g} nm\n\n"
        "The graph shows blackbody emission per unit wavelength, scaled to 1 at its peak.\n"
        "The O–B–A–F–G–K–M classes here are temperature estimates; "
        "spectral features are needed for a full classification.\n"
        "The strip shows approximate class colours, not the colour of the peak wavelength."
    )
    return answers, details


def build_spectral_class_tab(root):
    """Build the temperature input, classification strip and blackbody spectrum."""
    import tkinter as tk
    from tkinter import ttk
    from ..ui import theme
    from ..ui.appearance import app_font, bind_split_view
    from ..ui.scrolling import bind_page_scroll, themed_page
    from ..ui.widgets import DetailsButton, FieldError, quantity_field, read_number, wrapping_label
    from .spectrum_plot import SpectrumView

    for child in root.winfo_children():
        child.destroy()

    viewport, page = themed_page(root)
    left = ttk.Frame(page, style="Astro.Page.TFrame")
    left.columnconfigure(0, weight=1)
    setup_panel, setup = theme.calculator_section(left, "Stellar temperature")
    setup_panel.grid(row=0, sticky="ew")
    _, entry, _ = quantity_field(setup, 0, "Surface temperature", "K", pady=0)

    actions = ttk.Frame(setup, style="Astro.Panel.TFrame")
    actions.grid(row=1, columnspan=3, sticky="ew", pady=(8, 0))
    actions.columnconfigure(0, weight=2, uniform="action")
    actions.columnconfigure(1, weight=1, uniform="action")
    feedback = FieldError(setup, 2)

    result_panel, result = theme.calculator_section(left, "Results", result=True)
    result_panel.grid(row=1, sticky="ew", pady=(10, 0))
    result.columnconfigure(0, weight=3, uniform="spectrum_result")
    result.columnconfigure(1, weight=2, uniform="spectrum_result")
    class_text, peak_text, region_text = (tk.StringVar(root) for _ in range(3))
    for row, options in enumerate((
        {"text": "Estimated spectral class", "style": "Calc.Result.TLabel"},
        {"textvariable": class_text, "font": app_font(root, 21, "bold"), "style": "Value.Calc.Result.TLabel"},
        {"text": "Peak wavelength", "style": "Calc.Result.TLabel"},
        {"textvariable": peak_text, "font": app_font(root, 18, "bold"), "style": "Value.Calc.Result.TLabel"},
        {"textvariable": region_text, "style": "Calc.Result.TLabel"},
    )):
        wrapping_label(result, **options).grid(
            row=row, column=0, columnspan=2 if row >= 3 else 1, sticky="ew", pady=(1, 2))

    wrapping_label(result, text="Blackbody color", style="Calc.Result.TLabel").grid(
        row=0, column=1, sticky="ew", padx=(8, 0))
    swatch = tk.Frame(result, name="blackbody_swatch", highlightthickness=1)
    theme.tint(swatch, highlightbackground="edge")
    swatch.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=4)
    swatch_caption = wrapping_label(result, style="Calc.Result.TLabel")
    swatch_caption.grid(row=2, column=1, sticky="ew", padx=(8, 0))

    strip = ttk.Frame(result, style="Calc.Result.TFrame")
    strip.grid(row=5, columnspan=2, sticky="ew", pady=(8, 2))
    tiles = {}
    for column, (name, _, _, colour, _) in enumerate(SPECTRAL_CLASSES):
        strip.columnconfigure(column, weight=1, uniform="classes")
        tile = tk.Label(strip, text=name, width=1, pady=4, font=app_font(root, 13, "bold"),
                        fg="#182a3e", bg=colour, highlightthickness=2)
        tile.grid(row=0, column=column, sticky="ew")
        tiles[name] = tile
    ttk.Label(strip, text="Hotter", style="Calc.Result.TLabel").grid(row=1, column=0, columnspan=3, sticky="w")
    ttk.Label(strip, text="Cooler", style="Calc.Result.TLabel").grid(row=1, column=4, columnspan=3, sticky="e")
    details = wrapping_label(result, style="Calc.Result.TLabel")
    details.grid(row=7, columnspan=2, sticky="ew", pady=(6, 0))
    details_button = DetailsButton(result, details)
    details_button.grid(row=6, sticky="w", pady=(6, 0))

    view_panel, view = theme.calculator_section(page, "Blackbody spectrum")
    view.columnconfigure(0, weight=1)
    plot = SpectrumView(view)
    plot.grid(row=0, sticky="ew")
    ttk.Label(view, text=f"Visible band: {VISIBLE_START_NM}–{VISIBLE_END_NM} nm", style="Astro.Panel.TLabel").grid(
        row=1, sticky="w", pady=(6, 0))

    bind_split_view(viewport, left, view_panel, stack_below=850)

    selected_class = None

    def select_class(name):
        nonlocal selected_class
        selected_class = name
        for letter, tile in tiles.items():
            tile.configure(highlightbackground=theme.colors.ink if letter == name else theme.colors.edge)

    theme.on_change(strip, lambda: select_class(selected_class))

    def clear_results():
        class_text.set("—")
        peak_text.set("—")
        region_text.set("")
        swatch.grid_remove()
        swatch_caption.configure(text="—")
        select_class(None)
        plot.set_temperature(None)
        details_button.clear()
        details.configure(text="")

    def calculate(_event=None):
        try:
            temperature = read_number(entry, "Surface temperature (K)")
            (name, peak, region), explanation = spectral_class_results(temperature, peak_precision=4)
            color = blackbody_srgb(temperature)
        except ValueError as exc:
            clear_results()
            feedback.show(exc)
            return

        feedback.clear()
        class_text.set(f"Class {name}")
        peak_text.set(peak)
        region_text.set(region)
        swatch.configure(background=color)
        swatch.grid()
        swatch_caption.configure(text=color_description(temperature))
        select_class(name)
        plot.set_temperature(temperature)
        details.configure(text=f"{explanation}\n\nBlackbody color: {color} (sRGB, D65 white point). "
                               "The swatch combines the visible spectrum using the CIE 1931 standard observer. "
                               "Brightness is normalized for display.")
        details_button.ready()

    def reset():
        entry.delete(0, tk.END)
        clear_results()
        feedback.clear()
        viewport.yview_moveto(0)
        entry.focus_set()

    ttk.Button(actions, text="Calculate & Draw", command=calculate, style="Astro.Primary.TButton").grid(
        row=0, column=0, sticky="ew", padx=(0, 6))
    ttk.Button(actions, text="Reset", command=reset, style="Astro.Secondary.TButton").grid(
        row=0, column=1, sticky="ew")
    bind_page_scroll(viewport)
    entry.bind("<Return>", calculate)
    entry.bind("<KP_Enter>", calculate)
    entry.insert(0, "5800")
    calculate()
    entry.focus_set()
