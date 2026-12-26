"""Shared 2D flyby mathematics and the integrated AstroCalc UI.

Units: km, seconds, km/s, degrees. +x is the planet's orbital velocity;
positive angles are counter-clockwise. The incoming angle describes VELOCITY,
not the direction from the planet to the approaching spacecraft.
The north-side view renders +x left and +y down (towards the Sun).

References:
https://orbital-mechanics.space/interplanetary-maneuvers/planetary-arrival-flyby.html
https://orbital-mechanics.space/the-orbit-equation/hyperbolic-trajectories.html
https://ssd.jpl.nasa.gov/planets/approx_pos.html
Catalogue GM and mean radii are used. The heliocentric orbit is approximated
as circular at the catalogue semimajor axis.
"""

import math

from ..catalogue.models import EARTH_ID, SUN_ID
from ..catalogue.objects import OBJECTS_BY_ID
from ..catalogue.presets import central_bodies, solar_planets
from ..core.units import AU_KM

_SUN_MU_KM3_S2 = OBJECTS_BY_ID[SUN_ID].physical.mu_m3_s2 / 1e9
PLOT_EXTENT = 16.0  # Draw each end this many periapsis radii from the planet.
VIEW_EXTENT = 8.0  # Keep the default scale independent of the path's length.


def flyby_planets():
    """Only Sun-orbiting planets with a known radius, gravity and orbital scale."""
    bodies = central_bodies()
    return {p.preset_name: p for p in solar_planets() if p.preset_name in bodies}


def planetary_flyby(planet, vinf_kms, incoming_deg, altitude_km, turn_sign):
    """Convert catalogue SI gravity to the flyby solver's km³/s²."""
    mu = planet.physical.mu_m3_s2 / 1e9
    speed = math.sqrt(_SUN_MU_KM3_S2 / (planet.orbit.semimajor_axis_au * AU_KM))
    return calculate_flyby(mu, planet.physical.mean_radius_km, vinf_kms, incoming_deg,
                           altitude_km, turn_sign, speed)


def rotate(vector, angle):
    x, y = vector
    c, s = math.cos(angle), math.sin(angle)
    return x*c-y*s, x*s+y*c


def heading(vector):
    """A zero velocity has no defined direction."""
    return None if math.hypot(*vector) < 1e-12 else math.degrees(math.atan2(vector[1], vector[0]))


def calculate_flyby(mu, radius_km, vinf_kms, incoming_deg, altitude_km,
                    turn_sign=1, planet_speed_kms=0.0):
    """Unpowered two-body hyperbola, plus patched Sun-frame velocity vectors.

    e = 1 + rp*v_inf²/mu; delta = 2*asin(1/e).
    turn_sign=+1 rotates velocity counter-clockwise; -1 clockwise.
    Sun-frame outputs are local encounter approximations, not solar infinity.
    """
    values = (mu, radius_km, vinf_kms, incoming_deg, altitude_km, planet_speed_kms)
    if not all(math.isfinite(v) for v in values):
        raise ValueError('All inputs must be finite numbers.')
    if mu <= 0 or radius_km <= 0 or vinf_kms <= 0:
        raise ValueError('Gravity, radius and incoming v∞ must be positive.')
    if altitude_km <= 0:
        raise ValueError('Closest-approach altitude must be above the surface (greater than 0 km).')
    if planet_speed_kms < 0 or turn_sign not in (-1, 1):
        raise ValueError('Invalid planet speed or turn direction.')
    rp = radius_km + altitude_km
    e = 1 + rp*vinf_kms**2/mu
    if not math.isfinite(e) or e <= 1:
        raise ValueError('These values are outside the supported hyperbolic range.')
    delta = 2*math.asin(1/e)
    nu_inf = math.acos(-1/e)
    alpha = math.radians(incoming_deg % 360)
    # Orient the periapsis so the inbound asymptotic VELOCITY is at alpha.
    omega = alpha - turn_sign*(math.pi-nu_inf)
    vin = (vinf_kms*math.cos(alpha), vinf_kms*math.sin(alpha))
    vout = rotate(vin, turn_sign*delta)
    sun_in = (vin[0]+planet_speed_kms, vin[1])
    sun_out = (vout[0]+planet_speed_kms, vout[1])
    p = rp*(1+e)
    periapsis_speed = math.sqrt(vinf_kms**2+2*mu/rp)
    impact_parameter = rp*math.sqrt(1+2*mu/(rp*vinf_kms**2))
    if not all(math.isfinite(v) for v in (p, periapsis_speed, impact_parameter)):
        raise ValueError('These values exceed the supported numerical range.')
    return dict(mu=mu, radius_km=radius_km, rp=rp, e=e, p=p, delta=delta,
                nu_inf=nu_inf, omega=omega, turn_sign=turn_sign, vinf=vinf_kms,
                vin=vin, vout=vout, sun_in=sun_in, sun_out=sun_out,
                planet_speed=planet_speed_kms, periapsis_speed=periapsis_speed,
                impact_parameter=impact_parameter)


def flyby_state(flyby, nu):
    """Position and velocity at true anomaly nu, in the drawing's planet frame."""
    e, p, sign = flyby['e'], flyby['p'], flyby['turn_sign']
    denominator = 1+e*math.cos(nu)
    if denominator <= 0 or abs(nu) >= flyby['nu_inf']:
        raise ValueError('True anomaly must lie inside the hyperbolic asymptotes.')
    r = p/denominator
    factor = math.sqrt(flyby['mu']/p)
    position = rotate((r*math.cos(nu), sign*r*math.sin(nu)), flyby['omega'])
    velocity = rotate((-factor*math.sin(nu), sign*factor*(e+math.cos(nu))), flyby['omega'])
    return position, velocity


def flyby_points(flyby, extent=PLOT_EXTENT, steps=400):
    """Sample a finite plot, not an SOI boundary or a point at infinity."""
    if extent <= 1 or steps < 2:
        raise ValueError('Plot extent must exceed periapsis; at least two steps required.')
    limit = math.acos((flyby['p']/(extent*flyby['rp'])-1)/flyby['e'])
    return [flyby_state(flyby, -limit+2*limit*i/steps)[0] for i in range(steps+1)]


def _add_angle_slider(parent, row, angle_var, on_slide):
    import tkinter as tk
    from tkinter import ttk
    from ..ui.widgets import filled_scale

    controls = ttk.Frame(parent, style='Astro.Panel.TFrame')
    controls.grid(row=row, column=0, columnspan=2, sticky='ew', pady=(0, 6))
    controls.columnconfigure(1, weight=1)
    position = tk.DoubleVar(master=controls, value=float(angle_var.get()))

    def slider_moved(value):
        degrees = round(float(value))
        position.set(degrees)
        if angle_var.get() != str(degrees):
            on_slide(str(degrees))

    def entry_changed(*_):
        try:
            degrees = float(angle_var.get())
        except ValueError:
            return  # Allow partial edits such as "-" or "1e".
        if math.isfinite(degrees):
            # Writing the scale variable moves the thumb without editing the text.
            position.set(math.remainder(degrees, 360))

    ttk.Label(controls, text='−180°', style='Astro.Panel.TLabel').grid(row=0, column=0, padx=(0, 6))
    slider = filled_scale(controls, "Flyby", position, slider_moved, -180, 180)
    slider.grid(row=0, column=1, sticky='ew')
    ttk.Label(controls, text='+180°', style='Astro.Panel.TLabel').grid(row=0, column=2, padx=(6, 0))

    entry_trace = angle_var.trace_add("write", entry_changed)
    slider.bind("<Destroy>", lambda _: angle_var.trace_remove("write", entry_trace), add="+")
    return slider


def build_gravity_assist_tab(root):
    """Compare local and heliocentric trajectories for a single flyby."""
    import tkinter as tk
    from tkinter import ttk
    from ..ui.appearance import app_font, bind_width, pixels, responsive_grid
    from ..ui.plots import PlotCamera, bind_plot_resize
    from ..ui.scrolling import bind_page_scroll, themed_page
    from ..ui import theme
    from ..ui.widgets import DetailsButton, FieldError, read_number, wrapping_label
    from .solar_orbit_plot import OrbitComparison, SolarOrbitView, solar_summary

    for widget in root.winfo_children():
        widget.destroy()
    viewport, page = themed_page(root)
    setup = ttk.LabelFrame(page, text='Flyby setup', padding=(16, 10), style='Astro.Panel.TLabelframe')
    setup.grid(row=0, column=0, sticky='ew')
    setup.columnconfigure(0, weight=1, uniform='input')
    setup.columnconfigure(1, weight=1, uniform='input')
    view = ttk.Frame(page, style="Astro.Card.TFrame", padding=10)
    view.columnconfigure(0, weight=1)
    mode = tk.StringVar(view, "local")
    toolbar = ttk.Frame(view, style="Astro.Result.TFrame")
    toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
    toolbar.columnconfigure(0, weight=1)
    selector = ttk.Frame(toolbar, style="Astro.Panel.TFrame")
    selector.grid(row=0, column=0, sticky="w")
    ttk.Style(root).configure("Gravity.Mode.Toolbutton", anchor="center", padding=(12, 5))
    planets = flyby_planets()
    earth = OBJECTS_BY_ID[EARTH_ID]
    defaults = dict(planet=earth.preset_name, vinf='6', angle='90', altitude='1000', turn='Clockwise')
    variables = {key: tk.StringVar(master=root, value=value) for key, value in defaults.items()}
    writing_slider_angle = False

    def apply_slider_angle(value):
        nonlocal writing_slider_angle
        # The entry shares this value. Slider drags apply only the angle.
        writing_slider_angle = True
        try:
            variables['angle'].set(value)
        finally:
            writing_slider_angle = False
        calculate(live=True)

    widgets = {}
    fields = [('Planet', 'planet', tuple(planets)),
              ('Incoming v∞ [km/s]', 'vinf', None),
              ('Incoming velocity angle [°]', 'angle', None),
              ('Flyby altitude [km]', 'altitude', None),
              ('Turn direction', 'turn', ('Clockwise', 'Counter-clockwise'))]
    field_rows = []
    row = 0
    for label, key, choices in fields:
        field_label = wrapping_label(setup, text=label, style='Astro.Panel.TLabel')
        widget = (ttk.Combobox(setup, textvariable=variables[key], values=choices,
                              state='readonly', width=12, style='Astro.Panel.TCombobox')
                  if choices else ttk.Entry(setup, textvariable=variables[key], width=12, style='Astro.Panel.TEntry'))
        field_rows.append((row, field_label, widget))
        widgets[key] = widget
        row += 2
        if key == 'angle':
            widgets['angle_slider'] = _add_angle_slider(setup, row, variables[key], apply_slider_angle)
            row += 1

    def layout_fields(width):
        inline = width >= pixels(setup, 435)
        for index, label, widget in field_rows:
            responsive_grid(label, row=index, column=0, columnspan=1 if inline else 2, sticky='ew',
                            padx=(0, 8) if inline else 0, pady=2 if inline else (6, 3))
            responsive_grid(widget, row=index if inline else index+1, column=1 if inline else 0,
                            columnspan=1 if inline else 2, sticky='ew', pady=2 if inline else (0, 6))

    layout_fields(0)
    bind_width(setup, layout_fields)
    actions = ttk.Frame(setup, style='Astro.Panel.TFrame')
    actions.grid(row=row, column=0, columnspan=2, sticky='ew', pady=(10, 0))
    actions.columnconfigure(0, weight=3, uniform='actions')
    actions.columnconfigure(1, weight=2, uniform='actions')
    feedback = FieldError(setup, row + 2, columns=2, gap=10)

    local = ttk.Frame(view, style="Astro.Panel.TFrame")
    local.columnconfigure(0, weight=1)
    local.grid(row=1, column=0, sticky="ew")
    canvas = tk.Canvas(local, width=1, height=pixels(root, 400), background='#10151e',
                       highlightthickness=0, cursor='hand2')
    canvas.grid(row=0, column=0, sticky='ew')
    navigation = ttk.Frame(local, style='Astro.Panel.TFrame')
    navigation.grid(row=1, column=0, sticky='w', pady=(8, 0))
    result_heading = tk.StringVar(root, 'Results')
    ttk.Label(page, textvariable=result_heading, style='Astro.Heading.TLabel').grid(
        row=1, column=0, sticky='w', pady=(6, 3))
    results = ttk.Frame(page, style='Astro.Card.TFrame', padding=(10, 8))
    results.grid(row=2, column=0, sticky='ew')
    planet_text = tk.StringVar(master=root, value='—')
    sun_text = tk.StringVar(master=root, value='—')
    turn_text = tk.StringVar(master=root, value='—')
    accent = ttk.Frame(results, style='Astro.Accent.TFrame')
    hero = ttk.Frame(results, style='Astro.Result.TFrame')
    hero.columnconfigure(0, weight=1)
    wrapping_label(hero, text='Sun-relative speed change', style='Astro.Result.TLabel').grid(row=0, sticky='ew')
    wrapping_label(hero, textvariable=sun_text, style='Astro.Hero.TLabel').grid(row=1, sticky='ew', pady=(3, 0))
    divider = ttk.Frame(results, width=1, height=1, style='Astro.Divider.TFrame')
    readings = ttk.Frame(results, style='Astro.Result.TFrame')
    readings.columnconfigure(0, weight=1)
    for index, (caption, value) in enumerate((('Outgoing speed and direction', planet_text), ('Turn angle', turn_text))):
        wrapping_label(readings, text=caption, style='Astro.Result.TLabel').grid(
            row=2*index, column=0, sticky='ew', pady=(4 if index else 0, 0))
        wrapping_label(readings, textvariable=value, style='Astro.Value.TLabel').grid(
            row=2*index+1, column=0, sticky='ew')

    def layout_results(width):
        stacked = width < pixels(results, 460)
        results.columnconfigure(1, weight=1, uniform='readout')
        results.columnconfigure(3, weight=0 if stacked else 1, uniform='' if stacked else 'readout')
        accent.configure(width=max(2, pixels(results, 3)))
        accent.grid(row=0, column=0, rowspan=3 if stacked else 1, sticky='ns')
        responsive_grid(hero, row=0, column=1, sticky='ew', padx=(12, 8))
        responsive_grid(divider, row=1 if stacked else 0, column=1 if stacked else 2,
                        sticky='ew' if stacked else 'ns', padx=(12, 0) if stacked else 0, pady=6 if stacked else 0)
        responsive_grid(readings, row=2 if stacked else 0, column=1 if stacked else 3, sticky='ew', padx=(12, 0))

    layout_results(0)
    bind_width(results, layout_results)
    details_text = tk.StringVar(master=root)
    detail_label = wrapping_label(page, textvariable=details_text, style='Astro.Result.TLabel', padding=(12, 8))
    detail_label.grid(row=5, column=0, sticky='ew', pady=(4, 0))
    state = {'data': None, 'points': None, 'color': earth.color, 'name': earth.preset_name}
    summary = solar_summary(page, sun_text, turn_text, planet_text)
    summary.grid(row=2, column=0, sticky="ew")
    comparison = OrbitComparison(page)
    comparison.grid(row=4, column=0, sticky="ew", pady=(8, 0))
    solar = SolarOrbitView(view, planets, comparison)
    solar.grid(row=1, column=0, sticky="ew")

    def local_camera(target):
        def base_view():
            if state['data'] is None:
                return None
            # Pan in periapsis radii so the same point stays centred after a swap.
            w, h = target.winfo_width(), target.winfo_height()
            unit = max(1, min(w, h)/2 - pixels(target, 42)) / VIEW_EXTENT
            return w/2, h/2, unit

        def repaint():
            draw_local(target, lens)

        lens = PlotCamera(target, base_view, repaint, limits=(0.1, 100))
        target.bind("<Map>", lambda _: repaint())
        return lens

    def draw_local(canvas, camera):
        if not canvas.winfo_ismapped():
            return
        width, height = canvas.winfo_width(), canvas.winfo_height()
        canvas.delete('all')
        data = state['data']
        if data is None:
            canvas.create_text(width/2, height/2, text='Calculate a flyby to draw its trajectory.',
                               fill='#e6edf5', width=max(1, width-30))
            return
        if min(width, height) < 120:
            return
        cx, cy, unit_scale = camera.transform()
        scale = unit_scale / data['rp']
        def screen(point):
            # Rotate the view 180 degrees, preserving CW/CCW and the physics frame.
            return cx-point[0]*scale, cy+point[1]*scale
        canvas.create_line(width-12, cy, 12, cy, fill='#707d91', dash=(5, 5),
                           arrow=tk.LAST, tags='planet_motion')
        canvas.create_text(12, cy+12, anchor='nw', fill='#c9d1df',
                           text='← Planet motion 0°', font=app_font(root, 10))
        actual_radius = data['radius_km']*scale
        radius = max(3, actual_radius)
        canvas.create_oval(cx-radius, cy-radius, cx+radius, cy+radius,
                           fill=state['color'], outline='', tags='planet')
        points = state['points']
        mid = len(points)//2
        for segment, colour, tag in ((points[:mid+1], '#68d7ff', 'incoming'),
                                     (points[mid:], '#ffbd66', 'outgoing')):
            flat = [v for point in segment for v in screen(point)]
            canvas.create_line(*flat, fill=colour, width=2, tags=tag)
            index = len(segment)//2
            canvas.create_line(*screen(segment[index-3]), *screen(segment[index+3]),
                               fill=colour, width=2, arrow=tk.LAST)
        px, py = screen(points[mid])
        canvas.create_line(cx, cy, px, py, fill='#b9c3d3', dash=(3, 4))
        canvas.create_oval(px-4, py-4, px+4, py+4, fill='white', outline='', tags='periapsis')
        canvas.create_text(px, py+10, text='Closest approach', anchor='n', fill='white',
                           font=app_font(root, 10))
        canvas.create_text(12, 12, anchor='nw', fill='#e6edf5', text=state['name'],
                           font=app_font(root, 12, "bold"))
        # Fixed inset shows asymptotic directions separately from finite curve endpoints.
        unit = pixels(canvas, 100) / 100
        ox, oy, length = 64*unit, height-64*unit, 34*unit
        canvas.create_rectangle(6*unit, height-110*unit, 124*unit, height-6*unit, fill='#10151e', outline='#354253')
        canvas.create_line(ox+43*unit, oy, ox-40*unit, oy, fill='#707d91', arrow=tk.LAST,
                           tags='vinf_reference')
        for velocity, colour, tag in ((data['vin'], '#68d7ff', 'vinf_in'),
                                      (data['vout'], '#ffbd66', 'vinf_out')):
            vx, vy = velocity
            canvas.create_line(ox, oy, ox-length*vx/data['vinf'], oy+length*vy/data['vinf'],
                               fill=colour, width=2, arrow=tk.LAST, tags=tag)
        canvas.create_text(14*unit, height-14*unit, anchor='sw', text='v∞ directions', fill='#e6edf5',
                           font=app_font(root, 10))
        if actual_radius < 3:
            canvas.create_text(width-10*unit, height-12*unit, anchor='se', fill='#e6edf5',
                               text='Planet marker enlarged', font=app_font(root, 9))
        # Fixed orientation key: direction only, not the Sun's plotted position.
        canvas.create_rectangle(width-132*unit, 6*unit, width-6*unit, 84*unit, fill='#10151e', outline='')
        canvas.create_text(width-14*unit, 12*unit, anchor='ne', fill='#e6edf5',
                           text='Towards Sun', font=app_font(root, 10))
        canvas.create_line(width-68*unit, 38*unit, width-68*unit, 74*unit, fill='#f5d06f',
                           width=2, arrow=tk.LAST, tags='sun_direction')

    camera = local_camera(canvas)
    camera.add_controls(navigation, "Fit flyby", lambda: camera.reset(zoom=VIEW_EXTENT / PLOT_EXTENT))
    bind_plot_resize(canvas, camera.draw, height=lambda width: pixels(canvas, max(320, min(540, width))))

    details_button = DetailsButton(page, detail_label, style="Astro.Details.TButton")

    class FlybyPopout:
        """Keep both canvases in one window so swapping never moves or resizes it."""

        def __init__(self):
            window = self.window = tk.Toplevel(view)
            window.transient(view.winfo_toplevel())
            window.minsize(360, 280)
            width = min(pixels(view, 940), round(window.winfo_screenwidth() * 0.8))
            height = min(pixels(view, 720), round(window.winfo_screenheight() * 0.8))
            window.geometry(f"{width}x{height}")
            window.grid_propagate(False)
            window.columnconfigure(0, weight=1)
            window.rowconfigure(0, weight=1)
            window.protocol("WM_DELETE_WINDOW", self.close)
            window.bind("<Escape>", self.close)
            theme.bind_title_bar(window)

            self.solar = SolarOrbitView(window, planets, references=solar.references)
            self.solar.display(solar.planet, solar.orbits)
            self.local = tk.Canvas(window, background=canvas["background"], highlightthickness=0, cursor="hand2")
            self.camera = local_camera(self.local)
            bind_plot_resize(self.local, self.camera.draw)
            self.local.bind("<Double-Button-1>", lambda _: self.camera.reset(zoom=VIEW_EXTENT / PLOT_EXTENT))
            self.visible = None

        def save_camera(self):
            if self.visible == "solar":
                solar.copy_view_from(self.solar)
            elif self.visible == "local":
                camera.copy_view_from(self.camera)

        def show(self, target):
            if self.visible == target:
                return
            self.save_camera()
            self.visible = target
            if target == "solar":
                self.local.grid_remove()
                self.solar.copy_view_from(solar)
                self.solar.grid(row=0, column=0, sticky="nsew")
                self.window.title("Solar orbits · Gravity Assist")
            else:
                self.solar.grid_remove()
                self.camera.copy_view_from(camera)
                self.local.grid(row=0, column=0, sticky="nsew")
                self.window.title("Planet-centred · Gravity Assist")

        def close(self, _event=None):
            nonlocal detached
            self.save_camera()
            self.window.destroy()
            detached = None
            switch_view()

    detached = None

    def open_or_swap():
        nonlocal detached
        if detached is None:
            detached = FlybyPopout()
        else:
            mode.set(detached.visible)
        switch_view()

    def switch_view():
        main_solar = mode.get() == "solar"
        if detached is not None:
            detached.show("local" if main_solar else "solar")
            popout.configure(text="⇄ Swap views")
        else:
            popout.configure(text="Pop out planet view" if main_solar else "Pop out solar orbits")
        fit_toolbar(toolbar.winfo_width())
        if main_solar:
            results.grid_remove()
            summary.grid()
            details_button.grid(row=1, column=0, sticky="e")
            local.grid_remove()
            solar.grid()
            comparison.grid()
        else:
            summary.grid_remove()
            results.grid()
            details_button.grid(row=3, column=0, sticky="w", pady=(4, 0))
            solar.grid_remove()
            comparison.grid_remove()
            local.grid()

    for column, (caption, key) in enumerate((("Planet-centred", "local"), ("Solar orbits", "solar"))):
        selector.columnconfigure(column, weight=1, uniform="view")
        ttk.Radiobutton(selector, text=caption, variable=mode, value=key, command=switch_view,
                        style="Gravity.Mode.Toolbutton").grid(row=0, column=column, sticky="ew")
    popout = ttk.Button(toolbar, text="Pop out solar orbits", command=open_or_swap,
                        style="Astro.Secondary.TButton")

    def fit_toolbar(width):
        stacked = width < selector.winfo_reqwidth() + popout.winfo_reqwidth() + pixels(toolbar, 10)
        responsive_grid(popout, row=int(stacked), column=0 if stacked else 1,
                        sticky="w" if stacked else "e", pady=(4 if stacked else 0, 0))

    fit_toolbar(0)
    bind_width(toolbar, fit_toolbar)
    switch_view()

    applied = {}

    def update_heading():
        changed = any(var.get() != applied.get(key) for key, var in variables.items())
        result_heading.set('Results · Inputs changed' if changed else 'Results')

    def input_changed(*_args):
        if not writing_slider_angle:
            feedback.clear()
            update_heading()

    def angle_text(vector):
        value = heading(vector)
        return 'undefined (zero speed)' if value is None else f'{value:+.2f}°'

    def calculate(_event=None, *, live=False):
        # Slider changes must not commit unrelated edits, even if they are valid.
        inputs = {key: var.get() for key, var in variables.items()}
        if live:
            inputs = dict(applied, angle=inputs['angle'])
        try:
            name = inputs['planet']
            planet = planets[name]
            radius = planet.physical.mean_radius_km
            if live:
                speed, altitude = float(inputs['vinf']), float(inputs['altitude'])
            else:
                speed = read_number(variables['vinf'], 'Incoming v∞', positive=True)
                altitude = read_number(variables['altitude'], 'Flyby altitude', positive=True)
            data = planetary_flyby(
                planet, speed, read_number(variables['angle'], 'Incoming angle'), altitude,
                1 if inputs['turn'] == 'Counter-clockwise' else -1)
            points = flyby_points(data)
        except (ValueError, ArithmeticError, KeyError) as exc:
            # Both plots, their cameras and the readouts still describe the last successful flyby.
            feedback.show(f'{exc} Showing the last valid flyby.')
            if not live:
                viewport.yview_moveto(0)
            return
        feedback.clear()
        applied.update(inputs)
        update_heading()
        state.update(data=data, points=points, color=planet.color, name=name)
        before, after = math.hypot(*data['sun_in']), math.hypot(*data['sun_out'])
        planet_text.set(f"{math.hypot(*data['vout']):,.4f} km/s · {angle_text(data['vout'])}")
        sun_text.set(f"{after-before:+,.4f} km/s")
        turn_text.set(f"{data['turn_sign']*math.degrees(data['delta']):+.2f}°")
        details_text.set(
            f"Outgoing v∞ in the planet frame: {planet_text.get()}\n"
            f"Sun-relative speed: {before:,.4f} → {after:,.4f} km/s\n"
            f"Outgoing Sun-relative direction: {angle_text(data['sun_out'])}\n"
            "Planet-relative v∞ keeps its speed and changes direction.\n\n"
            f"Planet: {name}\n"
            f"Mean radius: {radius:,} km · μ = {data['mu']:.9g} km³/s²\n"
            f"Assumed circular orbital speed: {data['planet_speed']:.4f} km/s\n"
            f"Incoming v∞ direction: {angle_text(data['vin'])}\n"
            f"Closest-approach altitude: {data['rp']-radius:,.3f} km\n"
            f"Closest-approach radius (from centre): {data['rp']:,.3f} km\n"
            f"Closest-approach speed: {data['periapsis_speed']:.4f} km/s\n"
            f"Eccentricity: {data['e']:.6g}\nImpact parameter: {data['impact_parameter']:,.3f} km\n\n"
            'e = 1 + rp × v∞² / μ\nTurning magnitude δ = 2 × asin(1/e)\n'
            'Outgoing v∞ is the incoming vector rotated by ±δ.\n'
            'Sun-relative velocity = planet orbital velocity + planet-relative v∞.\n\n'
            'Angles run from −180° to +180°, measured counter-clockwise from planet motion. '
            'North-side view: 0° points left; +90° points down, towards the Sun. '
            'The input angle orients the encounter; it is not the hyperbolic true anomaly.\n\n'
            'v∞ means the asymptotic planet-relative velocity, not the speed at a finite SOI boundary. '
            'Sun-frame results are local patched-encounter estimates, not velocities at infinity from the Sun. '
            f'The local plot extends to {PLOT_EXTENT:g} periapsis radii. White marks closest approach.\n\n'
            'Solar orbits: the Sun is the common focus. The planet is at the top of its circular orbit. '
            'The white marker joins two Sun-centred paths at a single idealized encounter. '
            'Arrows show motion. Dashed curves are extensions, not a time prediction. '
            'Reference circles use mean orbital distances, not dated planet positions. '
            'Solar v∞ is the asymptotic speed on an unbound solar orbit.\n\n'
            'Drag the angle slider to update either plot live. Wheel to zoom and drag to pan. '
            'Fit encounter frames the planet’s orbit. Fit orbits includes bound aphelia and '
            'a finite stretch of any open trajectory.\n\n'
            'The model uses an ideal two-body flyby and a circular planetary orbit. It omits atmosphere, ring clearance, '
            'burns and three-body effects. Very low passes may be physically unsafe.')
        details_button.ready(live=live)
        solar.set_flyby(planet, data, live=live)
        if detached is not None:
            detached.solar.display(planet, solar.orbits, reset=not live)
            if live:
                detached.camera.draw()
            else:
                detached.camera.reset()
        if live:
            camera.draw()
        else:
            camera.reset()

    def reset():
        for key, value in defaults.items():
            variables[key].set(value)
        calculate()
        viewport.yview_moveto(0)
        widgets['vinf'].focus_set()

    calculate_button = ttk.Button(actions, text='Calculate & Draw', command=calculate, style='Astro.Primary.TButton')
    reset_button = ttk.Button(actions, text='Reset', command=reset, style='Astro.Secondary.TButton')

    def resize_page(width):
        narrow = width < pixels(viewport, 780)
        page.columnconfigure(0, weight=1 if narrow else 2, uniform='' if narrow else 'flyby')
        page.columnconfigure(1, minsize=0 if narrow else pixels(page, 16))
        page.columnconfigure(2, weight=0 if narrow else 3, uniform='' if narrow else 'flyby')
        # Let the spare space fall below the readouts when the plot is taller.
        page.rowconfigure(6, weight=0 if narrow else 1)
        responsive_grid(view, row=7 if narrow else 0, column=0 if narrow else 2,
                        rowspan=1 if narrow else 7, sticky='new', pady=(12, 0) if narrow else 0)
        stacked_buttons = width < pixels(viewport, 440)
        responsive_grid(calculate_button, row=0, column=0, columnspan=2 if stacked_buttons else 1, sticky='ew')
        responsive_grid(reset_button, row=1 if stacked_buttons else 0, column=0 if stacked_buttons else 1,
                          columnspan=2 if stacked_buttons else 1, sticky='ew',
                          padx=0 if stacked_buttons else (8, 0), pady=(8, 0) if stacked_buttons else 0)
    bind_width(viewport, resize_page)

    for variable in variables.values():
        variable.trace_add('write', input_changed)
    for widget in widgets.values():
        widget.bind('<Return>', calculate)
        widget.bind('<KP_Enter>', calculate)
    bind_page_scroll(viewport, exclude=(canvas, solar.canvas))
    calculate()
