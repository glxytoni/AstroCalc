"""Two-body orbits, conic trajectories and the orbit visualizer."""

import math

from ..catalogue.models import EARTH_ID
from ..catalogue.objects import OBJECTS_BY_ID
from ..catalogue.presets import central_bodies, preset_groups, reference_axes_m
from ..core.formatting import format_duration, format_orbital_speed


PERI_COLOR = "#48cbe6"
APO_COLOR = "#f5a622"


def calculate_orbit_from_apsides(mu, body_radius, periapsis_km, apoapsis_km):
    """Return two-body orbital parameters from periapsis and apoapsis altitudes."""
    if periapsis_km < 0 or apoapsis_km < 0:
        raise ValueError("Altitudes must be at or above the body's surface.")
    if apoapsis_km < periapsis_km:
        raise ValueError("Apoapsis altitude must be at least the periapsis altitude.")

    r_p = body_radius + periapsis_km * 1000
    r_a = body_radius + apoapsis_km * 1000
    semi_major_axis = (r_p + r_a) / 2
    eccentricity = (r_a - r_p) / (r_a + r_p)
    periapsis_velocity = math.sqrt(mu * (2 / r_p - 1 / semi_major_axis))
    apoapsis_velocity = math.sqrt(mu * (2 / r_a - 1 / semi_major_axis))

    return {
        "type": "Elliptic",
        "periapsis_altitude": periapsis_km,
        "apoapsis_altitude": apoapsis_km,
        "r_p": r_p,
        "r_a": r_a,
        "a": semi_major_axis,
        "e": eccentricity,
        "p": r_p * (r_a / semi_major_axis),
        "v_p": periapsis_velocity,
        "v_a": apoapsis_velocity,
        "period": 2 * math.pi * math.sqrt(semi_major_axis ** 3 / mu),
        "escape_velocity": math.sqrt(2 * mu / r_p),
        "display_radius": r_a,
    }


def calculate_orbit_from_periapsis_velocity(mu, body_radius, periapsis_km, velocity_kms):
    """Return two-body orbital parameters when the supplied point is periapsis."""
    if periapsis_km < 0:
        raise ValueError("Periapsis altitude must be at or above the body's surface.")
    if velocity_kms <= 0:
        raise ValueError("Velocity must be greater than zero.")

    r_p = body_radius + periapsis_km * 1000
    v_p = velocity_kms * 1000
    circular_velocity = math.sqrt(mu / r_p)
    escape_velocity = math.sqrt(2 * mu / r_p)
    tolerance = 1e-9 * escape_velocity

    if v_p < circular_velocity - tolerance:
        raise ValueError("Velocity at periapsis must be at least the circular velocity.")

    eccentricity = r_p * v_p ** 2 / mu - 1

    if abs(v_p - escape_velocity) <= tolerance:
        return {
            "type": "Parabolic",
            "periapsis_altitude": periapsis_km,
            "apoapsis_altitude": None,
            "r_p": r_p,
            "r_a": None,
            "a": None,
            "e": 1.0,
            "p": 2 * r_p,
            "v_p": v_p,
            "v_a": None,
            "period": None,
            "escape_velocity": escape_velocity,
            "display_radius": r_p * 8,
        }

    semi_major_axis = r_p / (1 - eccentricity)
    if eccentricity < 1:
        r_a = semi_major_axis * (1 + eccentricity)
        return {
            "type": "Elliptic",
            "periapsis_altitude": periapsis_km,
            "apoapsis_altitude": (r_a - body_radius) / 1000,
            "r_p": r_p,
            "r_a": r_a,
            "a": semi_major_axis,
            "e": eccentricity,
            "p": semi_major_axis * (1 - eccentricity ** 2),
            "v_p": v_p,
            "v_a": math.sqrt(mu * (2 / r_a - 1 / semi_major_axis)),
            "period": 2 * math.pi * math.sqrt(semi_major_axis ** 3 / mu),
            "escape_velocity": escape_velocity,
            "display_radius": r_a,
        }

    return {
        "type": "Hyperbolic",
        "periapsis_altitude": periapsis_km,
        "apoapsis_altitude": None,
        "r_p": r_p,
        "r_a": None,
        "a": semi_major_axis,
        "e": eccentricity,
        "p": semi_major_axis * (1 - eccentricity ** 2),
        "v_p": v_p,
        "v_a": None,
        "period": None,
        "escape_velocity": escape_velocity,
        "v_infinity": math.sqrt(v_p ** 2 - escape_velocity ** 2),
        "display_radius": r_p * 8,
    }


def format_orbit_results(orbit):
    """Format values for the Orbit Visualizer results panel."""
    lines = [
        f"Orbit type: {orbit['type']}",
        f"Eccentricity: {orbit['e']:.6f}",
        f"Periapsis altitude: {orbit['periapsis_altitude']:.3f} km",
        f"Periapsis velocity: {format_orbital_speed(orbit['v_p'], precision=4)}",
        f"Escape velocity at periapsis: {format_orbital_speed(orbit['escape_velocity'], precision=4)}",
    ]

    if orbit["type"] == "Elliptic":
        lines.extend((
            f"Apoapsis altitude: {orbit['apoapsis_altitude']:.3f} km",
            f"Semi-major axis: {orbit['a'] / 1000:.3f} km",
            f"Apoapsis velocity: {format_orbital_speed(orbit['v_a'], precision=4)}",
            f"Orbital period: {orbit['period'] / 60:.2f} min",
        ))
    elif orbit["type"] == "Parabolic":
        lines.append("Trajectory: escape threshold (no orbital period)")
    else:
        lines.extend((
            f"Semi-major axis: {orbit['a'] / 1000:.3f} km",
            f"Hyperbolic excess velocity: {format_orbital_speed(orbit['v_infinity'], precision=4)}",
            "Trajectory: unbound (no orbital period)",
        ))

    return "\n".join(lines)


def draw_central_body(canvas, cx, cy, body_radius_m, scale, color, min_px=4, max_px=160):
    """Draw the central body, clamping its scaled radius to the visible range."""
    radius_px = max(min_px, min(max_px, body_radius_m * scale))
    canvas.create_oval(
        cx - radius_px, cy - radius_px, cx + radius_px, cy + radius_px,
        fill=color, outline="",
    )


def draw_reference_orbits(canvas, axes_m, scale, cx, cy):
    """Draw circular guides only for satellites of the selected central body."""
    limit = math.hypot(max(abs(cx), abs(canvas.winfo_width() - cx)),
                       max(abs(cy), abs(canvas.winfo_height() - cy))) + 2
    for axis in axes_m:
        r = axis * scale
        if r <= limit:
            canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#555555",
                               dash=(3, 3), tags="reference")


def draw_orbit_trajectory(canvas, orbit, scale, cx, cy, view_radius=None, *, color="white"):
    """Draw a conic safely, including bounded views of escape trajectories."""
    eccentricity = orbit["e"]
    semi_latus_rectum = orbit["p"]
    max_radius = max(orbit["r_p"], view_radius or orbit["display_radius"])
    points = []
    steps = 800
    # Anomaly-based sampling remains smooth along escape trajectories when zoomed out.
    if orbit["type"] == "Parabolic":
        limit = math.sqrt(max(0, max_radius / orbit["r_p"] - 1))
    elif orbit["type"] == "Hyperbolic":
        axis = abs(orbit["a"])
        limit = math.acosh(max(1, (max_radius / axis + 1) / eccentricity))

    for index in range(steps + 1):
        fraction = index / steps
        if orbit["type"] == "Elliptic":
            anomaly = 2 * math.pi * fraction
            x = orbit["a"] * (math.cos(anomaly) - eccentricity)
            y = math.sqrt(orbit["a"] * semi_latus_rectum) * math.sin(anomaly)
        elif orbit["type"] == "Parabolic":
            anomaly = (2 * fraction - 1) * limit
            x = orbit["r_p"] * (1 - anomaly * anomaly)
            y = 2 * orbit["r_p"] * anomaly
        else:
            anomaly = (2 * fraction - 1) * limit
            x = axis * (eccentricity - math.cosh(anomaly))
            y = math.sqrt(axis * semi_latus_rectum) * math.sinh(anomaly)
        points.extend((cx + x * scale, cy - y * scale))

    if len(points) > 4:
        canvas.create_line(
            points,
            fill=color, tags="trajectory",
            width=2,
            smooth=False,
            dash=(6, 4) if orbit["type"] != "Elliptic" else None,
        )


def build_orbit_tab(root):
    """Build the orbit visualizer and its interactive trajectory diagram."""
    import tkinter as tk
    from tkinter import ttk
    from ..ui import theme
    from ..ui.appearance import app_font, bind_split_view, bind_width, pixels
    from ..ui.grouped_picker import GroupedPicker
    from ..ui.plots import PlotCamera, bind_plot_resize, plot_height
    from ..ui.scrolling import bind_page_scroll, themed_page
    from ..ui.widgets import DetailsButton, FieldError, field_label, quantity_field, wrapping_label

    bodies = central_bodies()
    default_body = OBJECTS_BY_ID[EARTH_ID].preset_name
    axes = {name: reference_axes_m(obj.object_id) for name, obj in bodies.items()}

    style = ttk.Style(root)
    style.configure("Orbit.Mode.Toolbutton", anchor="center", padding=(4, 5))
    selected_body = tk.StringVar(root, default_body)
    input_mode = tk.StringVar(root, "apsides")
    show_reference = tk.BooleanVar(root, False)
    peri_alt = tk.StringVar(root, "400")
    apo_alt = tk.StringVar(root, "20000")
    speed = tk.StringVar(root)
    orbit_type = tk.StringVar(root)
    metric_title = tk.StringVar(root, "Orbital period")
    metric_value = tk.StringVar(root, "—")
    eccentricity = tk.StringVar(root, "—")
    peri_speed = tk.StringVar(root, "—")
    apo_speed = tk.StringVar(root, "—")
    current = {"orbit": None, "body": None}

    viewport, page = themed_page(root)
    left = ttk.Frame(page, style="Astro.Page.TFrame")
    left.columnconfigure(0, weight=1)
    setup_panel, setup = theme.calculator_section(left, "Orbit setup")
    setup_panel.grid(row=0, column=0, sticky="ew")
    setup.columnconfigure(1, weight=1)
    view_panel, view = theme.calculator_section(page, "Orbit view")
    view.columnconfigure(0, weight=1)

    bind_split_view(viewport, left, view_panel, stack_below=860)

    field_label(setup, 0, "Central body")
    body_box = GroupedPicker(setup, variable=selected_body, groups=preset_groups(bodies),
                             command=selected_body.set)
    body_box.configure(width=10)
    body_box.grid(row=0, column=1, columnspan=2, sticky="ew")
    modes = ttk.Frame(setup, style="Astro.Panel.TFrame")
    modes.grid(row=1, column=0, columnspan=3, sticky="ew", pady=6)
    for column, (title, value) in enumerate((("Apsides", "apsides"), ("Velocity at periapsis", "velocity"))):
        modes.columnconfigure(column, weight=1)
        ttk.Radiobutton(modes, text=title, value=value, variable=input_mode, style="Orbit.Mode.Toolbutton").grid(
            row=0, column=column, sticky="ew", padx=(4 if column else 0, 0))

    _, peri_entry, _ = quantity_field(setup, 2, "Periapsis altitude", "km", variable=peri_alt)
    second_label, second_entry, unit = quantity_field(setup, 3, "Apoapsis altitude", "km", variable=apo_alt)
    wrapping_label(setup, text="Altitudes above the surface", style="Astro.Panel.TLabel").grid(
        row=4, column=0, columnspan=3, sticky="ew", pady=(2, 6))
    actions = ttk.Frame(setup, style="Astro.Panel.TFrame")
    actions.grid(row=5, column=0, columnspan=3, sticky="ew")
    actions.columnconfigure(0, weight=2, uniform="actions")
    actions.columnconfigure(1, weight=1, uniform="actions")
    feedback = FieldError(setup, 6)

    canvas = tk.Canvas(view, width=1, height=pixels(root, 340), bg="#101822", highlightthickness=0, cursor="hand2")
    canvas.grid(row=0, column=0, sticky="ew")
    navigation = ttk.Frame(view, style="Astro.Panel.TFrame")
    navigation.grid(row=1, sticky="ew", pady=(8, 0))
    navigation.columnconfigure(4, weight=1)
    references = ttk.Checkbutton(navigation, text="Show reference orbits", variable=show_reference,
                                 style="Orbit.Panel.TCheckbutton", command=lambda: render_orbit())

    def layout_navigation(width):
        compact = width < pixels(root, 455)
        references.grid(row=int(compact), column=0 if compact else 4, columnspan=5 if compact else 1,
                        sticky="w" if compact else "e")

    layout_navigation(0)
    bind_width(navigation, layout_navigation)
    ttk.Label(view, text="Wheel to zoom · Drag to pan", style="Astro.Panel.TLabel").grid(
        row=2, sticky="w", pady=(4, 0))

    result_panel, results = theme.calculator_section(left, "Orbit results", result=True, status=orbit_type)
    result_panel.grid(row=1, column=0, sticky="ew", pady=(10, 0))
    results.columnconfigure(0, weight=1)
    summary = ttk.Frame(results, style="Calc.Result.TFrame")
    summary.grid(row=0, sticky="ew", pady=(0, 8))
    for column, variable in enumerate((metric_value, eccentricity)):
        summary.columnconfigure(column, weight=1, uniform="metrics")
        tile = ttk.Frame(summary, style="Astro.Card.TFrame", padding=8)
        tile.grid(row=0, column=column, sticky="nsew", padx=(4 if column else 0, 0))
        tile.columnconfigure(0, weight=1)
        caption = {"textvariable": metric_title} if column == 0 else {"text": "Eccentricity"}
        ttk.Label(tile, style="Astro.Result.TLabel", **caption).grid(sticky="w")
        wrapping_label(tile, textvariable=variable, style="Astro.Value.TLabel").grid(sticky="ew")

    def speed_row(row, title, variable, color):
        frame = ttk.Frame(results, style="Astro.Card.TFrame", padding=(8, 4))
        frame.grid(row=row, column=0, sticky="ew", pady=1)
        frame.columnconfigure(1, weight=1)
        ttk.Label(frame, text="●", foreground=color, style="Astro.Result.TLabel").grid(row=0, column=0)
        wrapping_label(frame, text=title, style="Astro.Result.TLabel").grid(row=0, column=1, sticky="ew", padx=6)
        ttk.Label(frame, textvariable=variable, style="Astro.Result.TLabel",
                  font=app_font(root, 13, "bold")).grid(row=0, column=2)
        return frame

    speed_row(1, "Periapsis speed", peri_speed, PERI_COLOR)
    apo_row = speed_row(2, "Apoapsis speed", apo_speed, APO_COLOR)
    details_frame = ttk.Frame(results, style="Calc.Result.TFrame")
    details_frame.columnconfigure(0, weight=1)
    details_text = tk.Text(details_frame, height=6, width=1, wrap="word", font="TkDefaultFont",
                           borderwidth=0, padx=4, state="disabled")
    theme.tint(details_text, bg="result", fg="ink", selectbackground="accent")
    details_text.grid(row=0, column=0, sticky="ew")
    scrollbar = ttk.Scrollbar(details_frame, command=details_text.yview)
    scrollbar.grid(row=0, column=1, sticky="ns")
    details_text.configure(yscrollcommand=scrollbar.set)
    details_frame.grid(row=4, sticky="ew", pady=(6, 0))
    details_button = DetailsButton(results, details_frame)
    details_button.grid(row=3, sticky="w", pady=(6, 0))

    def set_details(text):
        details_text.configure(state="normal")
        details_text.delete("1.0", tk.END)
        details_text.insert("1.0", text)
        details_text.yview_moveto(0)
        details_text.configure(state="disabled")

    def base_view():
        if current["orbit"] is None:
            return None
        width = max(canvas.winfo_width(), 1)
        height = max(canvas.winfo_height(), 1)
        orbit = current["orbit"]
        padding = min(pixels(root, 46), min(width, height) * 0.12)
        if orbit["type"] == "Elliptic":
            minor_axis = math.sqrt(orbit["a"] * orbit["p"])
            scale = min((width / 2 - padding) / orbit["a"], (height / 2 - padding) / minor_axis)
        else:
            scale = (min(width, height) / 2 - padding) / orbit["display_radius"]
        return width / 2, height / 2, scale

    def render_orbit():
        cancel_redraw()
        orbit = current["orbit"]
        body = current["body"]
        if orbit is None or body is None:
            return

        width, height = canvas.winfo_width(), canvas.winfo_height()
        center_x, center_y, scale = camera.transform()
        visible_radius = 1.1 * math.hypot(
            max(abs(center_x), abs(width - center_x)),
            max(abs(center_y), abs(height - center_y)),
        ) / scale

        canvas.delete("all")
        draw_central_body(
            canvas, center_x, center_y, body.physical.mean_radius_m, scale, body.color,
            min_px=3, max_px=max(3, body.physical.mean_radius_m * scale),
        )
        if show_reference.get():
            draw_reference_orbits(canvas, axes[body.preset_name], scale, center_x, center_y)
        draw_orbit_trajectory(canvas, orbit, scale, center_x, center_y, view_radius=visible_radius,
                              color=PERI_COLOR)
        if abs(orbit["e"]) < 1e-12:
            return  # A circle has no unique nearest and farthest points.
        markers = [(orbit["r_p"], "Periapsis", PERI_COLOR)]
        if orbit["r_a"] is not None:
            markers.append((-orbit["r_a"], "Apoapsis", APO_COLOR))
        for radius, title, color in markers:
            x = center_x + radius * scale
            r = pixels(root, 5)
            if -r <= x <= width+r and -r <= center_y <= height+r:
                canvas.create_oval(x-r, center_y-r, x+r, center_y+r, fill=color, outline="", tags="apsis")
                canvas.create_text(x, center_y+r+3, anchor="n", text=title, fill=color, font=app_font(root, 10))

    def fit_orbit():
        orbit = current["orbit"]
        midpoint = -orbit["a"] * orbit["e"] if orbit and orbit["type"] == "Elliptic" else 0.0
        camera.reset(center_x=midpoint)

    camera = PlotCamera(canvas, base_view, render_orbit)
    camera.add_controls(navigation, "Fit orbit", fit_orbit)
    cancel_redraw = bind_plot_resize(
        canvas, render_orbit, height=lambda width: plot_height(canvas, width), delay=40,
    )

    def clear_result(*_):
        feedback.clear()
        current.update(orbit=None, body=None)
        canvas.delete("all")
        camera.reset()
        orbit_type.set("")
        metric_title.set("Orbital period")
        for variable in (metric_value, eccentricity, peri_speed, apo_speed):
            variable.set("—")
        apo_row.grid()
        set_details("")
        details_button.clear()

    def body_changed(*_):
        references.state(["!disabled" if axes[selected_body.get()] else "disabled"])
        clear_result()

    def update_mode(*_):
        apsides = input_mode.get() == "apsides"
        second_label.configure(text="Apoapsis altitude" if apsides else "Periapsis speed")
        second_entry.configure(textvariable=apo_alt if apsides else speed)
        unit.configure(text="km" if apsides else "km/s")
        clear_result()

    def draw_orbit(*_):
        try:
            body = bodies[selected_body.get()]
            first, second = float(peri_alt.get()), float(second_entry.get())
            if not all(math.isfinite(value) for value in (first, second)):
                raise ValueError("Enter finite values.")
            calculate = (calculate_orbit_from_apsides if input_mode.get() == "apsides"
                         else calculate_orbit_from_periapsis_velocity)
            orbit = calculate(body.physical.mu_m3_s2, body.physical.mean_radius_m, first, second)
            if not all(math.isfinite(v) for v in orbit.values() if isinstance(v, float)):
                raise ValueError("Values exceed the supported numerical range.")
        except (ValueError, ArithmeticError) as error:
            clear_result()
            feedback.show(str(error) if isinstance(error, ValueError) else "Values exceed the supported numerical range.")
            return

        feedback.clear()
        current.update(orbit=orbit, body=body)
        kind = orbit["type"]
        orbit_type.set("Circular orbit" if abs(orbit["e"]) < 1e-12 else f"{kind} orbit")
        eccentricity.set(f"{abs(orbit['e']):.4f}")
        peri_speed.set(format_orbital_speed(orbit["v_p"]))
        if kind == "Elliptic":
            metric_title.set("Orbital period")
            metric_value.set(format_duration(orbit["period"]))
            apo_speed.set(format_orbital_speed(orbit["v_a"]))
            apo_row.grid()
        else:
            apo_row.grid_remove()
            if kind == "Hyperbolic":
                metric_title.set("Excess speed (v∞)")
                metric_value.set(format_orbital_speed(orbit["v_infinity"]))
            else:
                metric_title.set("Trajectory")
                metric_value.set("Escape threshold")
        set_details(f"{body.name} · Mean radius: {body.physical.mean_radius_km:,} km\n"
                    f"μ = {body.physical.mu_m3_s2:.9g} m³/s²\n\n" + format_orbit_results(orbit))
        details_button.ready()
        fit_orbit()

    def reset():
        selected_body.set(default_body)
        input_mode.set("apsides")
        show_reference.set(False)
        for var in (peri_alt, apo_alt, speed):
            var.set("")
        viewport.yview_moveto(0)
        peri_entry.focus_set()

    ttk.Button(actions, text="Calculate & Draw", command=draw_orbit, style="Astro.Primary.TButton").grid(
        row=0, column=0, sticky="ew")
    ttk.Button(actions, text="Reset", command=reset, style="Astro.Secondary.TButton").grid(
        row=0, column=1, sticky="ew", padx=(6, 0))
    traces = [(var, var.trace_add("write", clear_result)) for var in (peri_alt, apo_alt, speed)]
    traces.append((selected_body, selected_body.trace_add("write", body_changed)))
    traces.append((input_mode, input_mode.trace_add("write", update_mode)))

    def release(_event):
        for var, trace in traces:
            var.trace_remove("write", trace)

    bind_page_scroll(viewport, exclude=canvas)
    canvas.bind("<Destroy>", release, add="+")
    for entry in (peri_entry, second_entry):
        entry.bind("<Return>", draw_orbit)
        entry.bind("<KP_Enter>", draw_orbit)
    draw_orbit()
    peri_entry.focus_set()
