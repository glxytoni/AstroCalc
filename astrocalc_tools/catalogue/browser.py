"""Search and browse catalogue records by type or by orbital parent."""

from functools import partial
from queue import Empty, Queue
import sqlite3
from threading import Thread
import tkinter as tk
from tkinter import ttk
import webbrowser

from ..assets import IMAGES
from ..core.preferences import settings_path
from .online import jpl
from ..core.constants import SOLAR_MASS_KG, SOLAR_RADIUS_KM
from ..core.formatting import format_number
from ..core.units import AU_KM, DAYS_PER_JULIAN_YEAR, LIGHT_YEARS_PER_PARSEC, SECONDS_PER_DAY
from ..ui import theme
from ..ui.appearance import app_font, bind_width, pixels, scale_layout
from ..ui.scrolling import bind_page_scroll, create_scrollable_page
from ..ui.widgets import wrapping_label
from .models import SUN_ID
from .objects import OBJECTS_BY_ID, children_of, search_objects
from .references import PHOTOS, references_for


SYMBOLS = {"Stars": "✦", "Planets": "♄", "Moons": "☾", "Neutron stars": "✦"}
NAV_SYMBOLS = {"Stars": "☆", "Planets": "♄", "Moons": "☾", "Dwarf planets": "⊙",
               "Asteroids": "◇", "Comets": "☄", "Neutron stars": "✦", "Quasars": "✧"}


def _moon_period(days):
    if days is None:
        return None
    if days >= 2:
        return f"{format_number(days)} days"
    hours, minutes = divmod(round(days * 24 * 60), 60)
    return f"{hours} h {minutes:02d} min"


def build_object_browser(parent):
    styles = ttk.Style(parent)
    item_font = app_font(parent, 13)
    group_font = app_font(parent, 13, "bold")
    styles.layout("Browser.TRadiobutton", styles.layout("TButton"))

    def refresh_style():
        c = theme.colors
        styles.configure("Browser.Disclosure.TButton", anchor="w", background=c.page, padding=(8, 4))
        styles.map("Browser.Treeview", background=[("selected", c.selection)], foreground=[("selected", c.ink)])
        styles.configure("Browser.Treeview", font=item_font, foreground=c.ink, fieldbackground=c.sky_light,
                         background=c.sky_light, borderwidth=0, relief="flat")
        styles.configure("Browser.TRadiobutton", anchor="center", padding=(7, 4))
        styles.map("Browser.TRadiobutton", background=[("selected", c.accent), ("!selected", c.sky_light)],
                   foreground=[("selected", "white"), ("!selected", c.ink)])

    theme.on_change(parent, refresh_style)
    parent.rowconfigure(0, weight=1)
    parent.columnconfigure(1, weight=1)
    nav = ttk.Frame(parent, padding=10, style="Astro.Card.TFrame")
    nav.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
    nav.grid_propagate(False)
    nav.columnconfigure(0, weight=1)
    nav.rowconfigure(4, weight=1)
    query = tk.StringVar(nav)
    mode = tk.StringVar(nav, "By type")
    ttk.Label(nav, text="Search objects", font=group_font, style="Astro.Result.TLabel").grid(sticky="w")
    entry = ttk.Entry(nav, textvariable=query, font=item_font, style="Astro.Panel.TEntry")
    entry.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 8))
    cache = settings_path().with_name("jpl.sqlite3")
    status = tk.StringVar(nav)
    try:
        saved = jpl.load(cache)
    except (OSError, sqlite3.Error, ValueError, TypeError, KeyError):
        saved = {}
        status.set("Could not read the saved JPL catalogue.")
    preview = None
    busy = False
    timer = None

    def stop_polling(_event):
        if timer is not None:
            parent.after_cancel(timer)

    parent.bind("<Destroy>", stop_polling, add="+")
    online = ttk.Button(nav, text="Search JPL online", style="Astro.Secondary.TButton")
    online.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 5))
    wrapping_label(nav, textvariable=status, style="Astro.Result.TLabel",
                   font=app_font(nav, 11)).grid(row=6, column=0, columnspan=2, sticky="ew")

    def store(record):
        nonlocal preview, displayed, objects
        try:
            jpl.save(cache, record)
        except (OSError, sqlite3.Error):
            status.set("Could not save this object. Check the settings folder.")
            return
        saved[record.body.object_id] = record
        objects = tuple(OBJECTS_BY_ID.values()) + tuple(r.body for r in saved.values())
        preview = displayed = None
        size_navigation(parent.winfo_width())
        navigate(record.body.object_id)
        status.set("Saved for offline use.")

    def lookup(record=None):
        nonlocal busy, timer
        if busy:
            return
        term = record.spk if record else query.get().strip()
        if not term or len(term) > 120 or "*" in term:
            status.set("Enter one name or designation, e.g. Apophis or 1P.")
            return
        busy = True
        online.state(["disabled"])
        status.set("Contacting JPL…")
        replies = Queue()
        original = query.get(), displayed

        def worker():
            try:
                replies.put(jpl.fetch(term, refresh=record is not None))
            except ValueError as exc:
                replies.put(str(exc))
            except Exception:
                replies.put("JPL unavailable. Check your connection and try again.")

        def poll():
            nonlocal busy, preview, timer
            timer = None
            try:
                result = replies.get_nowait()
            except Empty:
                timer = parent.after(80, poll)
                return
            busy = False
            online.state(["!disabled"])
            if original != (query.get(), displayed):
                status.set("")
            elif isinstance(result, str):
                status.set(result)
            elif record:
                store(result)
            else:
                status.set("JPL preview · Save to keep offline.")
                preview = result
                tree.selection_remove(*tree.selection())
                render(result.body.object_id)

        Thread(target=worker, daemon=True).start()
        timer = parent.after(80, poll)

    online.configure(command=lookup)
    entry.bind("<Return>", lambda _: lookup())

    switch = ttk.Frame(nav, style="Astro.Result.TFrame")
    switch.grid(row=3, column=0, columnspan=2, sticky="ew")
    tree = ttk.Treeview(nav, show="tree", selectmode="browse", style="Browser.Treeview")
    tree.tag_configure("branch", font=group_font)
    tree.grid(row=4, column=0, sticky="nsew", pady=(6, 0))
    bar = ttk.Scrollbar(nav, command=tree.yview, style="Astro.Vertical.TScrollbar")
    bar.grid(row=4, column=1, sticky="ns", pady=(6, 0))
    tree.configure(yscrollcommand=bar.set)
    horizontal = ttk.Scrollbar(nav, orient="horizontal", command=tree.xview)
    horizontal.grid(row=5, column=0, sticky="ew")
    def show_horizontal(first, last):
        horizontal.set(first, last)
        if float(first) > 0 or float(last) < 1:
            horizontal.grid()
        else:
            horizontal.grid_remove()
    tree.configure(xscrollcommand=show_horizontal)
    shell = ttk.Frame(parent)
    shell.grid(row=0, column=1, sticky="nsew")
    viewport, detail = create_scrollable_page(shell, scrollbar_style="Astro.Vertical.TScrollbar")
    detail.configure(style="Astro.Page.TFrame", padding=(14, 8, 14, 12))
    photos = {}
    selected = 19  # Open on Phobos.
    displayed = None
    opened_notes = tk.BooleanVar(parent)
    objects = tuple(OBJECTS_BY_ID.values()) + tuple(r.body for r in saved.values())
    parents = {obj.parent_id for obj in objects}

    def size_navigation(width):
        # Allow long nested names to scroll at the narrowest window sizes.
        nav.configure(width=max(pixels(nav, 224), min(round(width * .29), pixels(nav, 378))))
        row_height = max(item_font.metrics("linespace"), group_font.metrics("linespace")) + pixels(nav, 10)
        styles.configure("Browser.Treeview", rowheight=row_height)
        longest = max(item_font.measure(f"{NAV_SYMBOLS.get(o.category, '○')}   {o.name}") for o in objects)
        tree.column("#0", minwidth=longest + pixels(nav, 65))

    bind_width(parent, size_navigation)
    size_navigation(parent.winfo_width())

    def navigate(oid):
        nonlocal selected
        selected = oid
        if query.get():
            query.set("")
        else:
            rebuild()

    def render(oid):
        nonlocal displayed
        displayed = oid
        for child in detail.winfo_children():
            child.destroy()
        viewport.yview_moveto(0)
        if oid is None:
            ttk.Label(detail, text="No matching objects").grid(sticky="w")
            return
        record = preview if preview and preview.body.object_id == oid else saved.get(oid)
        obj = record.body if record else OBJECTS_BY_ID[oid]
        head = ttk.Frame(detail, padding=(0, 4), style="Astro.Page.TFrame")
        head.grid(sticky="ew")
        head.columnconfigure(0, weight=1)
        identity = ttk.Frame(head, style="Astro.Page.TFrame")
        identity.grid(row=0, column=0, sticky="ew", padx=6)
        identity.columnconfigure(0, weight=1)
        crumb = obj.category
        if obj.orbit:
            crumb += "   /   " + OBJECTS_BY_ID[obj.orbit.central_object_id].name
        theme.tint(ttk.Label(identity, text=crumb, style="Astro.Page.TLabel"), foreground="link").grid(sticky="w")
        wrapping_label(identity, text=obj.name, style="Astro.Page.TLabel", font=app_font(detail, 23, "bold")).grid(sticky="ew")
        if obj.orbit:
            primary = OBJECTS_BY_ID[obj.orbit.central_object_id]
            relation = f"Moon of {primary.name}" if obj.kind == "Moon" else f"{obj.kind} · Orbits {primary.name}"
            link = tk.Button(identity, text=relation + " ›", command=partial(navigate, primary.object_id),
                             relief="flat", borderwidth=0, cursor="hand2")
            theme.tint(link, bg="page", fg="link", activebackground="hover", activeforeground="ink").grid(sticky="w")
        else:
            ttk.Label(identity, text=obj.kind, style="Astro.Page.TLabel").grid(sticky="w")
        photo = PHOTOS.get(oid)
        if photo:
            if oid not in photos:
                photos[oid] = tk.PhotoImage(master=parent, file=IMAGES / photo.filename).subsample(2)
            image = tk.Button(head, image=photos[oid], command=partial(webbrowser.open, photo.url),
                              relief="flat", borderwidth=0, cursor="hand2")
            theme.tint(image, bg="page", activebackground="hover").grid(row=0, column=1)
        else:
            symbol = ttk.Label(head, text=SYMBOLS.get(obj.category, "◉"), style="Astro.Page.TLabel",
                               font=app_font(head, 26))
            theme.tint(symbol, foreground="teal").grid(row=0, column=1, rowspan=2, padx=8)

        if record:
            actions = ttk.Frame(detail, style="Astro.Page.TFrame")
            actions.grid(sticky="ew", pady=5)
            actions.columnconfigure(0, weight=1)
            wrapping_label(actions, text=f"NASA/JPL SBDB · {record.retrieved}",
                           style="Astro.Page.TLabel").grid(row=0, column=0, sticky="ew")
            if record is preview:
                caption = "Update saved copy" if oid in saved else "Save to catalogue"
                ttk.Button(actions, text=caption, style="Astro.Primary.TButton",
                           command=partial(store, record)).grid(row=0, column=1)
            else:
                ttk.Button(actions, text="Refresh data", style="Astro.Secondary.TButton",
                           command=partial(lookup, record)).grid(row=0, column=1)

        def section(title, rows, *, summary=False):
            rows = [(label, value) for label, value in rows if value is not None]
            if not rows:
                return
            body = ttk.Frame(detail, padding=(10, 5),
                             style="Calc.Result.TFrame" if summary else "Astro.Page.TFrame")
            body.grid(sticky="ew", pady=(6, 0))
            body.columnconfigure(0, weight=2, uniform="properties")
            body.columnconfigure(1, weight=3, uniform="properties")
            style = "Calc.Result.TLabel" if summary else "Astro.Page.TLabel"
            if title:
                ttk.Label(body, text=title, style=style, font=app_font(detail, 15, "bold")).grid(
                    row=0, columnspan=2, sticky="w", pady=(0, 3))
            for index, (label, value) in enumerate(rows):
                row = 2 * index + 1
                if not summary:
                    ttk.Separator(body, style="Astro.Page.TSeparator").grid(row=row, columnspan=2, sticky="ew")
                wrapping_label(body, text=label, style=style,
                               font=app_font(detail, 12, "bold") if summary else app_font(detail, 12)).grid(
                    row=row+1, column=0, sticky="ew", padx=(0, 6), pady=2)
                wrapping_label(body, text=value, style=style).grid(row=row+1, column=1, sticky="ew", pady=2)

        def unit(value, suffix):
            return None if value is None else f"{format_number(value)} {suffix}".strip()

        phys, orbit, lum = obj.physical, obj.orbit, obj.luminosity
        highlights = []
        if lum:
            highlights.extend([("Luminosity", unit(lum.solar_luminosities, "L☉")),
                               ("Radiated power", unit(lum.watts, "W"))])
        if phys:
            highlights.extend([("Effective diameter" if record else "Mean diameter", unit(phys.mean_diameter_km, "km")),
                               ("Bulk density", unit(phys.bulk_density_g_cm3, "g/cm³"))])
        section(None, highlights, summary=True)
        star = obj.evolution
        if obj.kind == "Neutron star" and phys:
            spin = phys.sidereal_rotation_days
            gravity = phys.surface_gravity_m_s2
            density = phys.mean_density_kg_m3
            distance = obj.distance_pc
            section("Neutron star", [
                ("Mass (model)", unit(phys.mass_kg / SOLAR_MASS_KG, "M☉") if phys.mass_kg else None),
                ("Radius (model)", unit(phys.mean_radius_km, "km")),
                ("Spin period", unit(spin * SECONDS_PER_DAY, "s") if spin is not None else None),
                ("Distance", f"{distance:g} pc · ≈ {distance * LIGHT_YEARS_PER_PARSEC:.0f} ly"
                 if distance is not None else None),
                ("Surface gravity (Newtonian)", f"{format_number(gravity, precision=3)} m/s²"
                 if gravity is not None else None),
                ("Mean density (spherical)", f"{format_number(density, precision=3)} kg/m³"
                 if density is not None else None),
            ])
        elif obj.quasar:
            quasar = obj.quasar
            mass = quasar.black_hole_mass_kg / SOLAR_MASS_KG
            radius = quasar.schwarzschild_radius_km
            section("Quasar", [("Redshift (z)", unit(quasar.redshift, ""))])
            section("Central black hole", [
                ("Estimated mass", f"≈ {format_number(mass, precision=3)} M☉"),
                ("Schwarzschild radius", f"≈ {format_number(radius, precision=3)} km · {radius / AU_KM:.3g} AU"),
            ])
        elif star:
            properties = [("Effective temperature", unit(star.temperature_k, "K"))]
            if phys:
                mass, radius = phys.mass_kg, phys.mean_radius_km
                gravity = phys.surface_gravity_m_s2
                properties = [
                    ("Present mass", unit(mass / SOLAR_MASS_KG, "M☉") if mass is not None else None),
                    ("Radius", unit(radius / SOLAR_RADIUS_KM, "R☉") if radius is not None else None),
                    ("Surface gravity (calculated)", f"{gravity:.3g} m/s²" if gravity is not None else None),
                    *properties,
                    ("Gravitational parameter", unit(phys.gm_m3_s2, "m³/s²")),
                ]
            section("Stellar properties", properties)
            section("Age and evolution", [
                ("Current stage", star.stage), ("Estimated age", star.age),
                ("Estimated time remaining", star.remaining)])
            section("Stellar fate", [("Expected final event", star.final_event), ("Likely remnant", star.remnant)])
        elif phys:
            rotation, period = phys.sidereal_rotation_days, phys.sidereal_orbital_period_years
            moon = obj.kind == "Moon"
            section("Physical properties", [
                ("Mass", unit(phys.mass_kg, "kg")), ("Effective radius" if record else "Mean radius", unit(phys.mean_radius_km, "km")),
                ("Rotation period", _moon_period(rotation) if moon else unit(rotation, "days")),
                ("Orbital period", _moon_period(period * DAYS_PER_JULIAN_YEAR)
                 if moon and period is not None else unit(period, "years")),
                ("Gravitational parameter", unit(phys.gm_m3_s2, "m³/s²"))])
        if orbit:
            primary = OBJECTS_BY_ID[orbit.central_object_id]
            axis = orbit.semimajor_axis_au
            distance = unit(axis, "AU")
            if axis is not None and primary.object_id != SUN_ID:
                distance = unit(axis * AU_KM, "km")
            section(f"Orbit around {primary.name}", [
                ("Semi-major axis", distance), ("Eccentricity", unit(orbit.eccentricity, "")),
                ("Inclination", unit(orbit.inclination_deg, "°")), ("Mean longitude", unit(orbit.mean_longitude_deg, "°")),
                ("Longitude of perihelion", unit(orbit.longitude_of_perihelion_deg, "°")),
                ("Ascending node", unit(orbit.longitude_of_ascending_node_deg, "°"))])
            reference = " · ".join(value for value in (orbit.reference_plane, orbit.epoch) if value)
            if reference:
                note = wrapping_label(detail, text=reference, style="Astro.Page.TLabel")
                theme.tint(note, foreground="teal").grid(sticky="ew", padx=10)
        if record:
            section("JPL measurements and derived values", [
                (key, value if isinstance(value, str) else unit(value, suffix))
                for key, value, suffix in record.extra])
        children = children_of(oid)
        if children:
            ttk.Label(detail, text="Catalogued satellites", style="Astro.Heading.TLabel").grid(sticky="w", pady=(8, 2))
            body = ttk.Frame(detail, style="Astro.Page.TFrame")
            body.grid(sticky="ew")
            for i, child in enumerate(children):
                ttk.Button(body, text=child.name, command=partial(navigate, child.object_id)).grid(
                    row=i//2, column=i%2, sticky="ew")
        notes = ttk.Frame(detail, padding=8, style="Astro.Page.TFrame")
        def toggle_notes():
            disclosure.configure(text=("▾" if opened_notes.get() else "▸") + "  Sources & notes")
            if opened_notes.get():
                notes.grid(sticky="ew")
            else:
                notes.grid_remove()
        def flip_notes():
            opened_notes.set(not opened_notes.get())
            toggle_notes()
        disclosure = ttk.Button(detail, style="Browser.Disclosure.TButton", command=flip_notes)
        disclosure.grid(sticky="ew", pady=(10, 2))
        notes.columnconfigure(0, weight=1)
        ttk.Label(notes, text=f"Catalogue ID {oid}").grid(sticky="w")
        if record:
            descriptions = [f"JPL SPK ID {record.spk}. Missing measurements are omitted."]
            links = [("JPL Small-Body Database", record.url)]
        else:
            descriptions, links = references_for(obj)
        for text in descriptions:
            wrapping_label(notes, text=text).grid(sticky="ew")
        for label, url in links:
            ttk.Button(notes, text=label + " ↗", command=partial(webbrowser.open, url)).grid(sticky="w", pady=1)
        toggle_notes()
        scale_layout(detail)
        bind_page_scroll(viewport)

    def rebuild(*_):
        nonlocal selected, preview
        needle = query.get().strip().casefold()
        if preview is not None:
            preview = None
            if displayed in saved:
                render(displayed)
        if not busy:
            status.set("")
        matches = search_objects(needle) + tuple(
            r.body for r in saved.values()
            if needle in f"{r.body.name} {r.body.category} {r.spk} JPL saved".casefold())
        tree.delete(*tree.get_children())
        def insert(obj):
            key = str(obj.object_id)
            if tree.exists(key):
                return key
            if mode.get() == "By type":
                branch = "Saved · JPL" if obj.object_id in saved else obj.category
                if not tree.exists(branch):
                    tree.insert("", "end", iid=branch, text=f"{NAV_SYMBOLS.get(branch, '○')}   {branch}",
                                tags=("branch",), open=bool(needle))
            else:
                pid = obj.parent_id
                branch = insert(OBJECTS_BY_ID[pid]) if pid is not None else ""
            mark = NAV_SYMBOLS.get(obj.category, "○")
            tags = ("branch",) if mode.get() == "By system" and obj.object_id in parents else ()
            tree.insert(branch, "end", iid=key, text=f"{mark}   {obj.name}", tags=tags, open=bool(needle))
            return key
        for obj in matches:
            insert(obj)
        if matches:
            if all(o.object_id != selected for o in matches):
                selected = matches[0].object_id
            key = str(selected)
            tree.selection_set(key)
            tree.focus(key)
            tree.see(key)
        if displayed != (selected if matches else None):
            render(selected if matches else None)

    def choose(_event):
        nonlocal selected
        items = tree.selection()
        if items and items[0].isdigit():
            nonlocal preview
            selected = int(items[0])
            if preview:
                preview = None
                status.set("")
                render(selected)
            if selected != displayed:
                render(selected)

    tree.bind("<<TreeviewSelect>>", choose)
    for label in ("By type", "By system"):
        ttk.Radiobutton(switch, text=label, variable=mode, value=label, command=rebuild,
                        style="Browser.TRadiobutton").pack(side="left", expand=True, fill="x")
    query.trace_add("write", rebuild)
    rebuild()
