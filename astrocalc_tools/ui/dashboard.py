"""Category browser and recent calculator shortcuts for the desktop launcher."""

from contextlib import closing
from functools import partial
from math import isqrt
from pathlib import Path
import sqlite3
import tkinter as tk
from tkinter import ttk

from ..assets import ICONS
from ..core.preferences import settings_path
from . import theme
from .appearance import app_font, bind_width, pixels, scale_layout
from .scrolling import bind_page_scroll, themed_page
from .widgets import wrapping_label


DESCRIPTIONS = {
    "Relativistic Kinetic Energy": "Calculate kinetic energy at speeds approaching the speed of light.",
    "Mass-Energy Calculator": "Explore the relationship between particle mass, velocity and energy.",
    "Photon Energy / Spectrum": "Find a photon's energy, momentum and wave period from its wavelength.",
    "Black Hole Calculator": "Compare the Schwarzschild radius, photon sphere, ISCO and tidal forces.",
    "Hohmann Transfer": "Compute the ideal transfer between two circular orbits.",
    "Orbit Visualizer": "Inspect an orbital trajectory and its key parameters.",
    "Roche Limit": "Estimate where tidal forces can disrupt an orbiting body.",
    "Rocket DeltaV": "Calculate the change in velocity available from your rocket stages.",
    "Gravity Assist": "Explore a planet-centred flyby and its outgoing speed, direction and turn angle.",
    "Stellar Magnitude": "Estimate absolute magnitude from apparent magnitude and distance.",
    "Stellar Spectrum": "Estimate a star's spectral class and peak wavelength from its temperature.",
    "Parallax Distance": "Estimate a star's distance from its annual parallax.",
    "Stellar Constant": "Calculate stellar irradiance from luminosity and distance.",
    "Redshift Distance": "Estimate cosmological distances and lookback time from redshift.",
}

# Left-to-right order of the transparent illustrations in the dashboard icon strip.
ICON_NAMES = ("Physics & Relativity", "Orbits & Spaceflight", "Stellar Astronomy", "Cosmology",
              "Recently used", "Hohmann Transfer", "Orbit Visualizer", "Roche Limit", "Rocket DeltaV", "Gravity Assist")


def _tint_icon(icon, color):
    """Preserve the alpha mask of each small cached illustration."""
    if tk.TkVersion < 9:
        for y in range(icon.height()):
            for x in range(icon.width()):
                if not icon.transparency_get(x, y):
                    icon.put(color, (x, y))
        return
    call = icon.tk.call
    rows = []
    for y in range(icon.height()):
        row = [color + format(call(str(icon), "transparency", "get", x, y, "-alpha"), "02x")
               for x in range(icon.width())]
        rows.append(row)
    icon.put(rows)


class DashboardIcons:
    def __init__(self, root):
        self.strip = tk.PhotoImage(master=root, file=ICONS / "dashboard-icons.png")
        self.images = {}

    def attach(self, widget, name, size):
        def resize(_event=None):
            cell = self.strip.height()
            step = max(1, round(cell / pixels(widget, size)))
            key = (name, step, theme.colors.icon)
            if key not in self.images:
                left = ICON_NAMES.index(name) * cell
                icon = tk.PhotoImage(master=widget)
                widget.tk.call(str(icon), "copy", str(self.strip), "-from", left, 0, left + cell, cell,
                               "-subsample", step, step)
                if theme.colors is theme.DARK:
                    _tint_icon(icon, theme.colors.icon)
                self.images[key] = icon
            widget.configure(image=self.images[key])

        theme.on_change(widget, resize)
        widget.bind("<<AstroScaleChanged>>", resize, add="+")
        widget.bind("<Map>", resize, add="+")


def recent_history(path, title=None):
    """Read the three newest distinct tools, atomically promoting a tool when supplied."""
    if title is None and not path.exists():
        return []
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=0.25)) as connection, connection:
        connection.execute("CREATE TABLE IF NOT EXISTS recently_used (title TEXT UNIQUE NOT NULL)")
        connection.execute("UPDATE OR IGNORE recently_used SET title=? WHERE title=?",
                           ("Black Hole Calculator", "Schwarzschild Radius"))
        newest = "SELECT title FROM recently_used ORDER BY rowid DESC LIMIT 3"
        if title is not None:
            connection.execute("INSERT OR REPLACE INTO recently_used (title) VALUES (?)", (title,))
            connection.execute(f"DELETE FROM recently_used WHERE title NOT IN ({newest})")
        return [row[0] for row in connection.execute(newest)]


def calculator_row(parent, title, command, icon_name, icons):
    """A keyboard-focusable launch button with a wrapping two-line layout."""
    button = ttk.Button(parent, text=title, command=command, style="Dashboard.Row.TButton", cursor="hand2")
    button.columnconfigure(0, weight=1)
    content = tk.Frame(button)
    content.grid(row=0, column=0, sticky="ew", padx=2, pady=2)
    content.columnconfigure(2, weight=1)
    icon = tk.Label(content)
    icons.attach(icon, icon_name, 56)
    icon.grid(row=0, column=0, rowspan=2, padx=(14, 12))
    ttk.Separator(content, orient="vertical").grid(row=0, column=1, rowspan=2, sticky="ns", pady=8)
    name = wrapping_label(content, text=title, font=app_font(parent, 16, "bold"))
    name.grid(row=0, column=2, sticky="ew", padx=14, pady=(9, 1))
    description = wrapping_label(content, text=DESCRIPTIONS[title], font=app_font(parent, 13))
    description.grid(row=1, column=2, sticky="ew", padx=14, pady=(0, 10))
    arrow = ttk.Label(content, text="›", font=app_font(parent, 20))
    arrow.grid(row=0, column=3, rowspan=2, padx=(0, 14))

    def highlight(active):
        color = theme.colors.hover if active else theme.colors.button
        for widget in (content, icon, name, description, arrow):
            widget.configure(background=color)

    def inside(event):
        return (0 <= event.x_root - button.winfo_rootx() < button.winfo_width()
                and 0 <= event.y_root - button.winfo_rooty() < button.winfo_height())

    def press(_event):
        button.focus_set()
        button.state(["pressed"])
        return "break"

    def release(event):
        pressed = button.instate(["pressed"])
        button.state(["!pressed"])
        if pressed and inside(event):
            button.invoke()
        return "break"

    def paint():
        highlight(False)
        description.configure(foreground=theme.colors.muted)
        arrow.configure(foreground=theme.colors.icon)

    theme.on_change(button, paint)
    for widget in (button, content, *content.winfo_children()):
        widget.bind("<Enter>", lambda _e: highlight(True))
        widget.bind("<Leave>", lambda e: highlight(inside(e)))
        widget.bind("<ButtonPress-1>", press)
        widget.bind("<ButtonRelease-1>", release)
    button.bind("<Return>", lambda _e: button.invoke())
    return button


def rounded_navigation(parent, style):
    """Cache two rounded backgrounds for normal and highlighted category buttons."""
    # Ttk tiles the region inside the border on every repaint. A 128 × 32 tile
    # covers the button in a few draws while the seven-pixel corners stay fixed.
    radius = 6
    border = radius + 1
    width, height = 128 + 2 * border, 32 + 2 * border
    images = [tk.PhotoImage(master=parent, width=width, height=height) for _ in range(3)]
    parent._navigation_images = images

    def repaint():
        c = theme.colors
        states = ((c.button, c.edge), (c.selection, c.link), (c.hover, c.link))
        for image, (fill, edge) in zip(images, states):
            for color, r in ((edge, radius), (fill, radius - 1)):
                inset = radius - r
                image.put(color, (inset, radius, width - inset, height - radius))
                for dy in range(1, r + 1):
                    left = radius - isqrt(r * r - dy * dy)
                    for y in (radius - dy, height - radius - 1 + dy):
                        image.put(color, (left, y, width - left, y + 1))

    theme.on_change(parent, repaint)
    style.element_create("Dashboard.rounded", "image", images[0], ("selected", images[1]),
                         ("active", images[2]), border=border, sticky="nsew")
    style.layout("Dashboard.Nav.TButton", [("Dashboard.rounded", {"sticky": "nsew", "children": [
        ("Button.focus", {"sticky": "nsew", "children": [
            ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})]})])


def build_launcher(parent, categories, open_settings, preferences_file=None, *, open_browser=None):
    """Build the Dashboard and return its successful-calculator-activation callback."""
    icons = DashboardIcons(parent)
    style = ttk.Style(parent)

    def refresh_style():
        for name in ("Dashboard.Nav.TButton", "Dashboard.Row.TButton", "Dashboard.Recent.TButton"):
            fill = theme.colors.card if name == "Dashboard.Recent.TButton" else theme.colors.button
            style.configure(name, anchor="w", background=fill, foreground=theme.colors.ink,
                            bordercolor=theme.colors.edge, lightcolor=fill, darkcolor=fill,
                            focuscolor=theme.colors.link, padding=(8, 5), font=app_font(parent, 13))
            style.map(name, background=[("selected", theme.colors.selection), ("active", theme.colors.hover)],
                      bordercolor=[("selected", theme.colors.link), ("focus", theme.colors.link)])
        style.configure("Dashboard.Recent.TButton", relief="flat", borderwidth=0, font=app_font(parent, 12))
        style.configure("Dashboard.Nav.TButton", relief="flat", borderwidth=0, padding=(10, 9))

    theme.on_change(parent, refresh_style)

    rounded_navigation(parent, style)
    style.map("Dashboard.Nav.TButton", font=[("selected", app_font(parent, 13, "bold"))])

    viewport, page = themed_page(parent)
    page.columnconfigure(0, weight=0)
    page.columnconfigure(1, weight=1)
    tools = {title: command for entries in categories.values() for title, command in entries}
    ttk.Button(page, text="Settings", command=open_settings, style="Astro.Page.TButton").grid(
        row=0, column=1, sticky="e", padx=12, pady=(6, 8))
    sidebar = ttk.Frame(page, style="Astro.Card.TFrame", padding=8)
    sidebar.grid(row=1, column=0, sticky="nsew", padx=(12, 5), pady=(0, 12))
    sidebar.columnconfigure(0, weight=1)
    panel = ttk.Frame(page, style="Astro.Card.TFrame", padding=(14, 8))
    panel.grid(row=1, column=1, sticky="nsew", padx=(5, 12), pady=(0, 12))
    panel.columnconfigure(0, weight=1)
    heading = ttk.Label(panel, style="Astro.Result.TLabel", font=app_font(parent, 22, "bold"))
    heading.grid(row=0, column=0, sticky="w", pady=(2, 7))
    ttk.Separator(panel).grid(row=1, column=0, sticky="ew", pady=(0, 7))
    listings = ttk.Frame(panel, style="Astro.Result.TFrame")
    listings.grid(row=2, column=0, sticky="ew")
    listings.columnconfigure(0, weight=1)
    nav = {}

    def select_category(category):
        heading.configure(text=category)
        for label, button in nav.items():
            button.state(["selected" if label == category else "!selected"])
        for child in listings.winfo_children():
            child.destroy()
        for index, (title, command) in enumerate(categories[category]):
            glyph = title if title in ICON_NAMES else category
            row = calculator_row(listings, title, command, glyph, icons)
            row.grid(row=index, column=0, sticky="ew", pady=(3, 4))
        scale_layout(listings)
        bind_page_scroll(viewport, listings)
        viewport.yview_moveto(0)

    for index, category in enumerate(categories):
        button = ttk.Button(sidebar, text="  " + category, style="Dashboard.Nav.TButton", compound="left",
                            command=partial(select_category, category), cursor="hand2")
        icons.attach(button, category, 36)
        button.grid(row=index, column=0, sticky="ew", pady=3)
        nav[category] = button

    recent_row = len(nav)
    browser_button = None
    if open_browser is not None:
        browser_button = ttk.Button(sidebar, text="Object Browser", command=open_browser,
                                    style="Astro.Primary.TButton", padding=(8, 3))
        browser_button.grid(row=recent_row, column=0, sticky="ew", pady=(5, 0))
        recent_row += 1
    ttk.Separator(sidebar).grid(row=recent_row, column=0, sticky="ew", pady=(14, 7))
    caption = ttk.Label(sidebar, text="  Recently used", compound="left", style="Astro.Result.TLabel",
                        font=app_font(parent, 13, "bold"))
    icons.attach(caption, "Recently used", 23)
    caption.grid(row=recent_row+1, column=0, sticky="w", pady=(2, 6))
    recent_frame = ttk.Frame(sidebar, style="Astro.Result.TFrame")
    recent_frame.grid(row=recent_row+2, column=0, sticky="ew")
    recent_frame.columnconfigure(0, weight=1)
    prefs = Path(preferences_file) if preferences_file is not None else settings_path()
    history_path = prefs.with_suffix(".recent.sqlite3")
    can_save = True
    try:
        recent = [title for title in recent_history(history_path) if title in tools]
    except (OSError, sqlite3.Error):
        recent = []
        can_save = False

    def show_recent():
        for child in recent_frame.winfo_children():
            child.destroy()
        for index, title in enumerate(recent):
            button = ttk.Button(recent_frame, text=title, command=tools[title], style="Dashboard.Recent.TButton",
                                cursor="hand2")
            button.grid(row=index, column=0, sticky="ew", pady=1)
            ttk.Button(recent_frame, text="›", width=2, command=tools[title], takefocus=False,
                       style="Arrow.Dashboard.Recent.TButton", cursor="hand2").grid(row=index, column=1, sticky="e")
        if not recent or not can_save:
            message = "Open a calculator to see it here." if can_save else "Recent tools are saved for this session only."
            wrapping_label(recent_frame, text=message, style="Astro.Result.TLabel", font=app_font(parent, 11)).grid(
                row=len(recent), column=0, sticky="ew", padx=4)
        scale_layout(recent_frame)
        bind_page_scroll(viewport, recent_frame)

    def record_recent(title):
        nonlocal recent, can_save
        if recent and recent[0] == title:
            return
        try:
            recent = [name for name in recent_history(history_path, title) if name in tools]
            can_save = True
        except (OSError, sqlite3.Error):
            recent = [title, *(name for name in recent if name != title)][:3]
            can_save = False
        show_recent()

    def fit_panels(width):
        stacked = width < pixels(page, 710)
        page.columnconfigure(0, minsize=0 if stacked else int(width * 0.23))
        sidebar.grid_configure(columnspan=2 if stacked else 1)
        panel.grid_configure(row=2 if stacked else 1, column=0 if stacked else 1, columnspan=2 if stacked else 1)
        sidebar.columnconfigure(1, weight=1 if stacked else 0)
        for index, button in enumerate(nav.values()):
            button.grid_configure(row=index // 2 if stacked else index, column=index % 2 if stacked else 0)
        for child in (caption, recent_frame):
            child.grid_configure(columnspan=2 if stacked else 1)
        if browser_button is not None:
            browser_button.grid_configure(row=(len(nav)+1)//2 if stacked else len(nav),
                                         columnspan=2 if stacked else 1)
        height = viewport.winfo_height() - page.grid_bbox(0, 0, 1, 0)[3] - pixels(page, 8)
        page.rowconfigure(1, minsize=0 if stacked else max(1, height))

    bind_width(viewport, fit_panels)
    select_category("Orbits & Spaceflight")
    show_recent()
    bind_page_scroll(viewport)
    return record_recent
