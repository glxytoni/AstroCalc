"""Two-impulse Hohmann transfers between circular orbits and their diagram."""

import math

from ..catalogue.models import EARTH_ID
from ..catalogue.objects import OBJECTS_BY_ID
from ..catalogue.presets import central_bodies, preset_groups
from ..core.formatting import format_duration, format_orbital_speed


def calculate_hohmann_transfer(mu, body_radius, start_km, target_km):
    """Ideal coplanar circular transfer; SI results and signed tangential burns."""
    if not all(math.isfinite(v) for v in (mu, body_radius, start_km, target_km)):
        raise ValueError("Enter finite numbers.")
    if mu <= 0 or body_radius <= 0 or start_km < 0 or target_km < 0:
        raise ValueError("Altitudes must be at or above the body's surface.")
    r1 = body_radius + start_km * 1000
    r2 = body_radius + target_km * 1000
    a = r1 / 2 + r2 / 2
    v1, v2 = math.sqrt(mu / r1), math.sqrt(mu / r2)
    vt1 = v1 * math.sqrt(r2 / a)
    vt2 = v2 * math.sqrt(r1 / a)
    no_transfer = r1 == r2
    dv1 = 0.0 if no_transfer else vt1 - v1
    dv2 = 0.0 if no_transfer else v2 - vt2
    coast = 0.0 if no_transfer else math.pi * a * math.sqrt(a / mu)
    if not all(math.isfinite(v) for v in (r1, r2, a, v1, v2, vt1, vt2, coast)):
        raise ValueError("Values exceed the supported numeric range.")
    direction = "None" if no_transfer else ("Prograde" if r2 > r1 else "Retrograde")
    return {
        "r1": r1, "r2": r2, "a": a, "b": math.sqrt(r1) * math.sqrt(r2),
        "e": abs(r2 / a - r1 / a) / 2,
        "v1": v1, "v2": v2, "vt1": vt1, "vt2": vt2,
        "dv1": dv1, "dv2": dv2, "total_dv": abs(dv1) + abs(dv2),
        "coast": coast, "direction": direction, "no_transfer": no_transfer,
    }


def hohmann_transfer_arc(transfer, steps=400):
    """Travelled upper half-ellipse, from (+r1, 0) to (-r2, 0).

    The signed centre offset places departure at apoapsis for inward transfers.
    Coordinates are in metres with the central body at the origin.
    """
    if transfer["no_transfer"]:
        return []
    offset = (transfer["r1"] - transfer["r2"]) / 2
    points = [
        (offset + transfer["a"] * math.cos(math.pi * i / steps),
         transfer["b"] * math.sin(math.pi * i / steps))
        for i in range(steps + 1)
    ]
    points[0] = (transfer["r1"], 0.0)
    points[-1] = (-transfer["r2"], 0.0)
    return points


def build_hohmann_tab(root):
    """Scrollable Hohmann calculator with a zoomable transfer view."""
    import tkinter as tk
    from tkinter import ttk
    from ..ui import theme
    from ..ui.appearance import app_font, bind_split_view, pixels
    from ..ui.grouped_picker import GroupedPicker
    from ..ui.plots import PlotCamera, bind_plot_resize
    from ..ui.scrolling import bind_page_scroll, themed_page
    from ..ui.widgets import DetailsButton, FieldError, field_label, quantity_field, wrapping_label

    for widget in root.winfo_children():
        widget.destroy()

    departure_color, arrival_color = "#66d9ef", "#ffbf69"
    bodies = central_bodies()
    default_body = OBJECTS_BY_ID[EARTH_ID].preset_name
    selected_body = tk.StringVar(master=root, value=default_body)
    detail_text = tk.StringVar(master=root)
    direction = tk.StringVar(master=root)
    values = {key: tk.StringVar(master=root, value="—")
              for key in ("total", "time", "departure", "arrival")}
    current = {"transfer": None, "body": None}

    viewport, page = themed_page(root)
    left = ttk.Frame(page, style="Astro.Page.TFrame")
    left.columnconfigure(0, weight=1)

    setup_panel, inputs = theme.calculator_section(left, "Transfer setup")
    setup_panel.grid(row=0, column=0, sticky="ew")
    inputs.columnconfigure(1, weight=1)
    view_panel, view = theme.calculator_section(page, "Transfer view")
    view.columnconfigure(0, weight=1)

    bind_split_view(viewport, left, view_panel, stack_below=800)

    field_label(inputs, 0, "Central body")
    body_box = GroupedPicker(inputs, variable=selected_body, groups=preset_groups(bodies),
                             command=selected_body.set)
    body_box.configure(width=10)
    body_box.grid(row=0, column=1, columnspan=2, sticky="ew", pady=4)

    start_alt = tk.StringVar(master=root, value="400")
    target_alt = tk.StringVar(master=root, value="20000")
    _, start_alt_entry, _ = quantity_field(inputs, 1, "Start altitude", "km", variable=start_alt)
    _, final_alt_entry, _ = quantity_field(inputs, 2, "Target altitude", "km", variable=target_alt)
    wrapping_label(inputs, text="Altitudes above the surface", style="Astro.Panel.TLabel").grid(
        row=3, column=0, columnspan=3, sticky="ew", pady=(2, 6))
    actions = ttk.Frame(inputs, style="Astro.Panel.TFrame")
    actions.grid(row=4, column=0, columnspan=3, sticky="ew")
    actions.columnconfigure(0, weight=2, uniform="actions")
    actions.columnconfigure(1, weight=1, uniform="actions")
    feedback = FieldError(inputs, 5, gap=8)

    canvas = tk.Canvas(view, width=1, height=pixels(root, 340), bg="#101822", highlightthickness=0, cursor="hand2")
    canvas.grid(row=0, column=0, sticky="ew")
    navigation = ttk.Frame(view, style="Astro.Panel.TFrame")
    navigation.grid(row=1, column=0, sticky="ew", pady=(8, 0))

    result_panel, results = theme.calculator_section(left, "Results", result=True)
    result_panel.grid(row=1, column=0, sticky="ew", pady=(10, 0))
    results.columnconfigure(0, weight=1)
    summary = ttk.Frame(results, style="Calc.Result.TFrame")
    summary.grid(row=0, sticky="ew", pady=(0, 8))
    for column, (key, title) in enumerate((("total", "Total Δv"), ("time", "Coast time"))):
        summary.columnconfigure(column, weight=1, uniform="metrics")
        metric = ttk.Frame(summary, style="Astro.Card.TFrame", padding=8)
        metric.grid(row=0, column=column, sticky="nsew", padx=(4 if column else 0, 0))
        metric.columnconfigure(0, weight=1)
        ttk.Label(metric, text=title, style="Astro.Result.TLabel").grid(sticky="w")
        wrapping_label(metric, textvariable=values[key], style="Astro.Value.TLabel").grid(sticky="ew")

    burns = ttk.Frame(results, style="Calc.Result.TFrame")
    burns.grid(row=1, sticky="ew")
    burns.columnconfigure(1, weight=1)
    for index, (key, title, color) in enumerate((
            ("departure", "Departure burn", departure_color), ("arrival", "Arrival burn", arrival_color))):
        row = index * 2
        dot = tk.Canvas(burns, width=pixels(root, 18), height=1, highlightthickness=0)
        theme.tint(dot, bg="result")
        dot.grid(row=row, column=0, rowspan=2, sticky="ns", padx=(0, 6))

        def draw_stop(event=None, marker=dot, first=index == 0, fill=color):
            x = marker.winfo_width() / 2
            y = pixels(marker, 12)
            r = pixels(marker, 5)
            marker.delete("all")
            marker.create_line(x, y, x, marker.winfo_height() if first else 0, fill=theme.colors.edge, width=2)
            marker.create_oval(x-r, y-r, x+r, y+r, fill=fill, outline=theme.colors.ink)

        theme.on_change(dot, draw_stop)
        dot.bind("<Configure>", draw_stop)
        wrapping_label(burns, text=title, style="Calc.Result.TLabel").grid(row=row, column=1, sticky="ew")
        ttk.Label(burns, textvariable=values[key], font=app_font(root, 13, "bold"),
                  style="Calc.Result.TLabel").grid(row=row, column=2, sticky="e")
        ttk.Label(burns, textvariable=direction, style="Calc.Result.TLabel").grid(
            row=row+1, column=1, columnspan=2, sticky="w", pady=(0, 4))
    details = ttk.Frame(results, style="Calc.Result.TFrame")
    details.columnconfigure(0, weight=1)
    wrapping_label(details, textvariable=detail_text, style="Calc.Result.TLabel").grid(sticky="ew")
    details.grid(row=3, column=0, sticky="ew", pady=(6, 0))
    details_button = DetailsButton(results, details)
    details_button.grid(row=2, sticky="w", pady=(6, 0))

    def base_view():
        if current["transfer"] is None:
            return None
        w, h = max(1, canvas.winfo_width()), max(1, canvas.winfo_height())
        extent = max(current["transfer"]["r1"], current["transfer"]["r2"])
        size = min(w, h)
        scale = (size / 2 - min(40, size * 0.12)) / extent
        return w / 2, h / 2, scale

    def render():
        cancel_redraw()
        canvas.delete("all")
        transfer, body = current["transfer"], current["body"]
        if transfer is None:
            return
        w, h = canvas.winfo_width(), canvas.winfo_height()
        cx, cy, scale = camera.transform()
        radius = max(3, body.physical.mean_radius_m * scale)
        canvas.create_oval(cx-radius, cy-radius, cx+radius, cy+radius,
                           fill=body.color, outline="", tags="body")
        farthest = math.hypot(max(abs(cx), abs(w-cx)), max(abs(cy), abs(h-cy)))
        for key, dash in (("r1", ()), ("r2", (5, 4))):
            if key == "r2" and transfer["no_transfer"]:
                continue
            r = transfer[key] * scale
            if r <= farthest + 2:
                canvas.create_oval(cx-r, cy-r, cx+r, cy+r, outline="#81909d",
                                   dash=dash, tags=key)
        points = hohmann_transfer_arc(transfer)
        if points:
            pixels = [(cx + x * scale, cy - y * scale) for x, y in points]
            canvas.create_line([v for point in pixels for v in point],
                               fill=departure_color, width=3, tags="transfer_arc")
            mid = len(pixels) // 2
            canvas.create_line(*pixels[mid-4], *pixels[mid+4],
                               fill=departure_color, width=3, arrow=tk.LAST,
                               arrowshape=(12, 14, 5), tags="travel_arrow")
        markers = [(transfer["r1"], "Departure", departure_color)]
        if transfer["no_transfer"]:
            markers = [(transfer["r1"], "Shared orbit", departure_color)]
        else:
            markers.append((-transfer["r2"], "Arrival", arrival_color))
        for x, title, color in markers:
            px = cx + x * scale
            canvas.create_oval(px-5, cy-5, px+5, cy+5, fill=color, outline="", tags="marker")
            canvas.create_text(px, cy+12, text=title, fill=color, anchor="n",
                               font=app_font(root, 10), tags="marker_label")

    camera = PlotCamera(canvas, base_view, render)
    cancel_redraw = bind_plot_resize(
        canvas, render, delay=60,
        height=lambda width: max(pixels(canvas, 260), min(pixels(canvas, 540), int(width * 0.75))),
    )

    def clear_results():
        for variable in values.values():
            variable.set("—")
        direction.set("")
        detail_text.set("")
        details_button.clear()
        current.update(transfer=None, body=None)
        camera.reset()

    def calculate(*_):
        try:
            start_km, target_km = float(start_alt_entry.get()), float(final_alt_entry.get())
            body = bodies[selected_body.get()]
            transfer = calculate_hohmann_transfer(body.physical.mu_m3_s2, body.physical.mean_radius_m,
                                                  start_km, target_km)
        except (ValueError, OverflowError, ZeroDivisionError) as error:
            clear_results()
            feedback.show(f"Check altitudes: {error}")
            return
        feedback.clear()
        current.update(transfer=transfer, body=body)
        values["total"].set(format_orbital_speed(transfer["total_dv"]))
        if transfer["no_transfer"]:
            values["time"].set("No transfer needed")
        else:
            values["time"].set(format_duration(transfer["coast"], show_days=True))
        direction.set("No burn needed" if transfer["no_transfer"] else transfer["direction"])
        for key, dv in (("departure", transfer["dv1"]), ("arrival", transfer["dv2"])):
            values[key].set(format_orbital_speed(dv, signed=not transfer["no_transfer"]))
        detail_text.set(
            f"Central body: {selected_body.get()}\n"
            f"Mean radius: {body.physical.mean_radius_km:,} km · μ = {body.physical.mu_m3_s2:.9g} m³/s²\n"
            f"Start / target altitude: {start_km:g} / {target_km:g} km\n"
            f"Start / target radius: {transfer['r1']/1000:,.3f} / {transfer['r2']/1000:,.3f} km\n\n"
            f"Initial / final circular speed: {transfer['v1']/1000:.6f} / {transfer['v2']/1000:.6f} km/s\n"
            f"Transfer speed at departure / arrival: {transfer['vt1']/1000:.6f} / {transfer['vt2']/1000:.6f} km/s\n"
            f"Semi-major axis: {transfer['a']/1000:,.3f} km\n"
            f"Eccentricity: {transfer['e']:.6f}\n"
            f"Coast time: {transfer['coast']:,.3f} s\n\n"
            "Prograde adds speed along the motion; retrograde reduces it.\n"
            "Ideal two-body model: coplanar circular orbits and instantaneous tangential burns.\n"
            "Transfer time is the coast between burns; launch, phasing, and burn duration are excluded."
        )
        details_button.ready()
        camera.reset()

    def reset():
        selected_body.set(default_body)
        for entry in (start_alt_entry, final_alt_entry):
            entry.delete(0, tk.END)
        feedback.clear()
        clear_results()
        viewport.yview_moveto(0)
        start_alt_entry.focus_set()

    ttk.Button(actions, text="Calculate & Draw", command=calculate, style="Astro.Primary.TButton").grid(
        row=0, column=0, sticky="ew")
    ttk.Button(actions, text="Reset", command=reset, style="Astro.Secondary.TButton").grid(
        row=0, column=1, sticky="ew", padx=(6, 0))
    camera.add_controls(navigation, "Fit orbit")
    navigation.columnconfigure(4, weight=1)
    hint = wrapping_label(navigation, text="Wheel to zoom · Drag to pan", style="Astro.Panel.TLabel", anchor="e")
    hint.grid(row=0, column=4, sticky="ew", padx=(6, 0))
    for entry in (start_alt_entry, final_alt_entry):
        entry.bind("<Return>", calculate)
        entry.bind("<KP_Enter>", calculate)

    def input_changed(*_):
        feedback.clear()
        if current["transfer"] is not None:
            clear_results()

    traces = [(var, var.trace_add("write", input_changed)) for var in (selected_body, start_alt, target_alt)]

    def release(_event):
        for var, trace in traces:
            var.trace_remove("write", trace)

    bind_page_scroll(viewport, exclude=canvas)
    canvas.bind("<Destroy>", release, add="+")
    calculate()
    start_alt_entry.focus_set()
