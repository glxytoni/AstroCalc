"""Launch the AstroCalc Toolkit."""

import subprocess
import sys
import tkinter as tk
from functools import partial
from pathlib import Path
from tkinter import messagebox, ttk

from astrocalc_tools import __version__
from astrocalc_tools.catalogue.browser import build_object_browser
from astrocalc_tools.core.preferences import (
    get_preferences, load_preferences, restore_window, save_preferences, save_window_geometry, set_preferences,
)
from astrocalc_tools.cosmology import redshift
from astrocalc_tools.orbital import gravity_assist, hohmann, orbits, roche
from astrocalc_tools.physics import black_holes, photons, relativity
from astrocalc_tools.rockets import calculator as rockets
from astrocalc_tools.stellar import irradiance, magnitude, parallax, spectrum
from astrocalc_tools.ui import dashboard as launcher, settings, theme
from astrocalc_tools.ui.appearance import apply_scale, scale_layout


def build_dashboard(root, *, settings_path=None):
    """Build the tabbed launcher, optionally using an isolated preferences file."""
    preferences = load_preferences(settings_path)
    set_preferences(root, preferences)
    root.title(f"AstroCalc Toolkit {__version__}")
    root.minsize(760, 580)
    restore_window(root, preferences)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)

    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    apply_scale(root, preferences.ui_scale)

    def apply_settings(updated):
        save_preferences(updated, settings_path)
        previous = get_preferences(root)
        set_preferences(root, updated)
        if previous.appearance != updated.appearance:
            theme.configure_theme(root)
        if previous.ui_scale != updated.ui_scale:
            apply_scale(root, updated.ui_scale)

    def close_window(*, restart=False):
        try:
            save_window_geometry(root, get_preferences(root), settings_path)
        except OSError as error:
            messagebox.showwarning("AstroCalc Toolkit", f"Could not save window size.\n{error}", parent=root)
            if restart:
                return
        if restart:
            try:
                script = Path(__file__).resolve(strict=True)
                subprocess.Popen([sys.executable, str(script), *sys.argv[1:]])
            except OSError as error:
                messagebox.showerror("AstroCalc Toolkit", f"Could not restart AstroCalc.\n{error}", parent=root)
                return
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close_window)

    theme.configure_theme(root)
    notebook = ttk.Notebook(root)
    notebook.grid(row=1, column=0, sticky="nsew")
    dashboard = ttk.Frame(notebook, style="Astro.Page.TFrame")
    dashboard._notebook_style = "Astro.Page.TNotebook"
    notebook.add(dashboard, text="Dashboard")
    tool_tabs = {}

    def update_notebook_style(_event):
        selected = notebook.select()
        if selected:
            tab = notebook.nametowidget(selected)
            notebook.configure(style=getattr(tab, "_notebook_style", ""))
            if getattr(tab, "_calculator_title", None):
                record_recent(tab._calculator_title)

    notebook.bind("<<NotebookTabChanged>>", update_notebook_style)

    def close_tab(title):
        tab = tool_tabs.pop(title)
        if notebook.select() == str(tab):
            tabs = notebook.tabs()
            index = tabs.index(str(tab))
            neighbours = tabs[index + 1:] + tabs[:index][::-1]
            notebook.select(next((item for item in neighbours if item != str(dashboard)), dashboard))
        notebook.forget(tab)
        tab.destroy()

    def open_tab(title, builder, *, style_prefix="", with_header=False):
        existing = tool_tabs.get(title)
        if existing is not None and existing.winfo_exists():
            notebook.select(existing)
            if title not in ("Settings", "Object Browser"):
                record_recent(title)
            return
        tab = ttk.Frame(notebook, style=f"{style_prefix}TFrame")
        if style_prefix:
            tab._notebook_style = f"{style_prefix}TNotebook"
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(2, weight=1)
        header = ttk.Frame(tab, padding=(24, 16, 24, 8), style=f"{style_prefix}TFrame")
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(1, weight=1)
        ttk.Label(header, text=title, style=f"{style_prefix}ToolTitle.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Button(header, text="Close tab", style=f"{style_prefix}TButton",
                   command=partial(close_tab, title)).grid(row=0, column=2, sticky="e")
        ttk.Separator(tab, style=f"{style_prefix}TSeparator").grid(row=1, column=0, sticky="ew")
        content = ttk.Frame(tab, padding=(20, 12), style=f"{style_prefix}TFrame")
        content.grid(row=2, column=0, sticky="nsew")
        tool_tabs[title] = tab
        notebook.add(tab, text=title)
        notebook.select(tab)
        try:
            if with_header:
                builder(content, header=header)
            else:
                builder(content)
            scale_layout(tab)
            if title not in ("Settings", "Object Browser"):
                tab._calculator_title = title
                record_recent(title)
        except Exception:
            close_tab(title)
            raise

    def tool(title, builder, *, style_prefix="", with_header=False):
        return title, partial(open_tab, title, builder, style_prefix=style_prefix, with_header=with_header)

    themed_tool = partial(tool, style_prefix="Astro.Page.")
    physics_tools = (
        themed_tool("Relativistic Kinetic Energy", relativity.build_kinetic_energy_tab),
        themed_tool("Mass-Energy Calculator", relativity.build_mass_energy_tab, with_header=True),
        themed_tool("Photon Energy / Spectrum", photons.build_photon_tab, with_header=True),
        themed_tool("Black Hole Calculator", black_holes.build_schwarzschild_tab),
    )
    transfer = themed_tool("Hohmann Transfer", hohmann.build_hohmann_tab)
    orbit = themed_tool("Orbit Visualizer", orbits.build_orbit_tab)
    tidal_limit = themed_tool("Roche Limit", roche.build_roche_tab)
    rocket = themed_tool("Rocket DeltaV", rockets.build_rocket_tab)
    flyby = themed_tool("Gravity Assist", gravity_assist.build_gravity_assist_tab)
    stellar_tools = (
        themed_tool("Stellar Magnitude", magnitude.build_stellar_magnitude_tab, with_header=True),
        themed_tool("Stellar Spectrum", spectrum.build_spectral_class_tab),
        themed_tool("Parallax Distance", parallax.build_parallax_tab),
        themed_tool("Stellar Constant", irradiance.build_stellar_constant_tab),
    )
    redshift_tool = themed_tool("Redshift Distance", redshift.build_redshift_tab)

    def open_settings():
        open_tab("Settings", partial(settings.build_settings_tab, apply_settings=apply_settings))

    def fill_menu(menu, entries):
        for label, command in entries:
            menu.add_command(label=label, command=command, state=tk.NORMAL if command else tk.DISABLED)

    # A native Windows menu bar keeps a bright strip even in a dark Tk window.
    tools = ttk.Menubutton(root, text="Tools", underline=0, style="Astro.Tools.TMenubutton")
    tools.grid(row=0, column=0, sticky="w")
    tools_menu = tk.Menu(tools, tearoff=False)
    tools.configure(menu=tools_menu)
    root.bind("<Alt-t>", lambda _: tools.event_generate("<space>"), add="+")
    for category, entries in (
        ("Physics & Relativity", physics_tools),
        ("Orbital Mechanics", (transfer, orbit, ("Patched-Conics Gravity Assist", flyby[1]),
                               ("Orbit Analysis [WIP]", None), tidal_limit)),
        ("Stellar Astronomy", stellar_tools + (("Stellar Distance Estimation [WIP]", None),)),
        ("Cosmology", (("Hubble Expansion via Redshift", redshift_tool[1]),)),
        ("Spaceflight & Propulsion", (rocket,)),
    ):
        menu = tk.Menu(tools_menu, tearoff=False)
        tools_menu.add_cascade(label=category, menu=menu)
        fill_menu(menu, entries)
    tools_menu.add_separator()
    open_browser = themed_tool("Object Browser", build_object_browser)[1]
    tools_menu.add_command(label="Object Browser", command=open_browser)
    tools_menu.add_command(label="Settings…", command=open_settings)
    tools_menu.add_command(label="Restart program", command=partial(close_window, restart=True))

    categories = {
        "Physics & Relativity": physics_tools,
        "Orbits & Spaceflight": (transfer, orbit, tidal_limit, rocket, flyby),
        "Stellar Astronomy": stellar_tools,
        "Cosmology": (redshift_tool,),
    }
    record_recent = launcher.build_launcher(dashboard, categories, open_settings, settings_path, open_browser=open_browser)
    scale_layout(root)
    return notebook


if __name__ == "__main__":
    root = tk.Tk()
    build_dashboard(root)
    root.mainloop()
