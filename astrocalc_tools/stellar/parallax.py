"""Annual stellar parallax and its compact distance calculator."""

import math

from ..core.units import LIGHT_YEARS_PER_PARSEC, PARSEC_M


def parallax_results(parallax_arcsec, *, precision=6):
    """Return formatted distances and the inverse-parallax calculation."""
    if not math.isfinite(parallax_arcsec) or parallax_arcsec <= 0:
        raise ValueError("Enter a finite parallax greater than zero.")
    distance_pc = 1 / parallax_arcsec
    distance_m = distance_pc * PARSEC_M
    if not math.isfinite(distance_m):
        raise ValueError("Parallax is outside the supported numeric range.")
    distance_ly = distance_pc * LIGHT_YEARS_PER_PARSEC
    pc = f"{distance_pc:#.{precision}g}".rstrip(".")
    ly = f"{distance_ly:#.{precision}g}".rstrip(".")
    angle = f"{parallax_arcsec:#.3g}".rstrip(".")
    if float(angle) != parallax_arcsec:
        angle = f"{parallax_arcsec:.6g}"
    details = (
        f"{angle}″   →   1 / {angle} ≈ {pc} pc\n"
        f"{distance_m:.6g} m   ·   {distance_pc / 1e3:.6g} kpc   ·   {distance_pc / 1e6:.6g} Mpc"
    )
    return (f"{pc} pc", f"{ly} ly"), details


def build_parallax_tab(root):
    import tkinter as tk
    from tkinter import ttk
    from ..ui import theme
    from ..ui.appearance import app_font, bind_width, pixels, responsive_grid
    from ..ui.scrolling import bind_page_scroll, themed_page
    from ..ui.widgets import DetailsButton, FieldError, quantity_field, read_number, wrapping_label

    for child in root.winfo_children():
        child.destroy()
    viewport, page = themed_page(root)
    page.columnconfigure(0, weight=0)
    page.columnconfigure(1, weight=1)

    setup_panel, setup = theme.calculator_section(page, "Parallax input")
    setup_panel.grid(row=0, column=1, sticky="ew")
    value = tk.StringVar(root, "100")
    _, entry, unit = quantity_field(setup, 0, "Annual parallax", ("mas", "arcsec"),
                                    variable=value, unit_width=6, pady=0)
    unit.set("mas")
    actions = ttk.Frame(setup, style="Astro.Panel.TFrame")
    feedback = FieldError(setup, 2, columns=4)

    result_panel, result = theme.calculator_section(page, "Results", result=True)
    result_panel.grid(row=1, column=1, sticky="ew", pady=(10, 0))
    result.columnconfigure((0, 2), weight=1, uniform="parallax_values")
    answers = []
    for col, title in ((0, "Distance"), (2, "In light-years")):
        ttk.Label(result, text=title, style="Calc.Result.TLabel").grid(row=0, column=col, sticky="w")
        label = wrapping_label(result, style="Value.Calc.Result.TLabel", font=app_font(root, 21, "bold"))
        label.grid(row=1, column=col, sticky="ew", pady=(2, 0))
        answers.append(label)
    ttk.Separator(result, orient="vertical").grid(row=0, column=1, rowspan=2, sticky="ns", padx=12)
    ttk.Separator(result).grid(row=2, columnspan=3, sticky="ew", pady=(8, 4))
    details = wrapping_label(result, style="Calc.Result.TLabel")
    details.grid(row=4, columnspan=3, sticky="ew", pady=(4, 0))
    disclosure = DetailsButton(result, details)
    disclosure.grid(row=3, columnspan=3, sticky="w")

    def clear(*_):
        for label in answers:
            label.configure(text="—")
        disclosure.clear()
        feedback.clear()

    def calculate(_event=None):
        try:
            angle = read_number(value, "Annual parallax")
            in_mas = unit.get() == "mas"
            readings, explanation = parallax_results(angle / 1000 if in_mas else angle, precision=3)
        except ValueError as exc:
            clear()
            feedback.show(exc)
            return
        for label, reading in zip(answers, readings):
            label.configure(text=reading)
        prefix = f"{angle:.6g} mas = " if in_mas else ""
        details.configure(text=prefix + explanation)
        feedback.clear()
        disclosure.ready()

    def reset():
        value.set("")
        viewport.yview_moveto(0)
        entry.focus_set()

    ttk.Button(actions, text="Calculate", style="Astro.Primary.TButton", command=calculate).grid(row=0, column=0)
    ttk.Button(actions, text="Reset", style="Astro.Secondary.TButton", command=reset).grid(
        row=0, column=1, padx=(6, 0))

    def layout(width):
        margin = max(0, (width - pixels(root, 820)) // 2)
        page.columnconfigure((0, 2), minsize=margin)
        narrow = width < pixels(root, 660)
        responsive_grid(actions, row=int(narrow), column=0 if narrow else 3, columnspan=3 if narrow else 1,
                        sticky="w", padx=(0 if narrow else 8, 0), pady=(6 if narrow else 0, 0))

    layout(0)
    bind_width(viewport, layout)
    bind_page_scroll(viewport)
    trace = value.trace_add("write", clear)
    entry.bind("<Destroy>", lambda _: value.trace_remove("write", trace))
    entry.bind("<Return>", calculate)
    entry.bind("<KP_Enter>", calculate)
    unit.bind("<<ComboboxSelected>>", lambda _: calculate() if value.get().strip() else clear())
    calculate()
    entry.focus_set()
