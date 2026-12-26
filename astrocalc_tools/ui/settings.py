"""The Settings tab and its editable preview."""

import tkinter as tk
from dataclasses import replace
from tkinter import font as tkfont
from tkinter import ttk

from ..core.preferences import APPEARANCES, Preferences, UI_SCALES, WINDOW_MODES, get_preferences
from .scrolling import bind_page_scroll, create_scrollable_page
from .widgets import wrapping_label


def build_settings_tab(root, apply_settings):
    active = get_preferences(root)
    choice = tk.StringVar(root, value=APPEARANCES[active.appearance])
    scale = tk.StringVar(root, value=f"{active.ui_scale}%")
    window = tk.StringVar(root, value=WINDOW_MODES[active.window_mode])
    details = tk.BooleanVar(root, value=active.show_details)
    message = tk.StringVar(root)

    viewport, page = create_scrollable_page(root)
    appearance = ttk.LabelFrame(page, text="Appearance", padding=12)
    appearance.grid(row=0, column=0, sticky="ew")
    appearance.columnconfigure(1, weight=1)
    ttk.Label(appearance, text="Theme").grid(row=0, column=0, sticky="w")
    ttk.Combobox(appearance, textvariable=choice, state="readonly", width=18,
                 values=tuple(APPEARANCES.values())).grid(row=0, column=1, sticky="w")
    ttk.Label(appearance, text="UI scale").grid(row=1, column=0, sticky="w", padx=(0, 12))
    scale_box = ttk.Combobox(
        appearance, textvariable=scale, state="readonly", width=8,
        values=tuple(f"{percent}%" for percent in UI_SCALES),
    )
    scale_box.grid(row=1, column=1, sticky="w", pady=(8, 0))

    preview = ttk.LabelFrame(appearance, text="Size preview", padding=(12, 6))
    preview.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
    body_font = tkfont.Font(root=root, font="TkDefaultFont")
    result_font = tkfont.Font(root=root, font="TkDefaultFont")
    ttk.Label(preview, text="Orbital period", font=body_font).grid(row=0, column=0, sticky="w")
    ttk.Label(preview, text="90.0 min", font=result_font).grid(row=1, column=0, sticky="w")

    general = ttk.LabelFrame(page, text="Startup and results", padding=12)
    general.grid(row=1, column=0, sticky="ew", pady=(12, 0))
    general.columnconfigure(1, weight=1)
    ttk.Label(general, text="Window on launch").grid(row=0, column=0, sticky="w", padx=(0, 12))
    window_box = ttk.Combobox(
        general, textvariable=window, state="readonly", width=23, values=tuple(WINDOW_MODES.values()),
    )
    window_box.grid(row=0, column=1, sticky="w")
    ttk.Checkbutton(
        general, text="Show calculation details by default", variable=details,
    ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(10, 0))

    actions = ttk.Frame(page)
    actions.grid(row=2, column=0, sticky="w", pady=(12, 0))
    apply_button = ttk.Button(actions, text="Apply", style="Astro.Primary.TButton")
    apply_button.grid(row=0, column=0, sticky="w")

    def selected_preferences():
        mode = next(key for key, label in WINDOW_MODES.items() if label == window.get())
        selected = next(key for key, label in APPEARANCES.items() if label == choice.get())
        return replace(get_preferences(root), ui_scale=int(scale.get().rstrip("%")),
                       appearance=selected, window_mode=mode, show_details=details.get())

    def refresh(*_):
        draft = selected_preferences()
        body_font.configure(size=round(14 * draft.ui_scale / 100))
        result_font.configure(size=round(16 * draft.ui_scale / 100), weight="bold")
        apply_button.state(["disabled"] if draft == get_preferences(root) else ["!disabled"])
        message.set("")

    def apply():
        try:
            apply_settings(selected_preferences())
        except OSError as error:
            message.set(f"Could not save settings. {error}")
            return
        refresh()
        message.set("Settings saved.")

    def restore_defaults():
        defaults = Preferences()
        choice.set(APPEARANCES[defaults.appearance])
        scale.set(f"{defaults.ui_scale}%")
        window.set(WINDOW_MODES[defaults.window_mode])
        details.set(defaults.show_details)

    apply_button.configure(command=apply)
    ttk.Button(actions, text="Restore defaults", command=restore_defaults).grid(
        row=0, column=1, sticky="w", padx=(8, 0)
    )
    wrapping_label(page, textvariable=message).grid(row=3, column=0, sticky="ew", pady=(6, 0))
    traces = [(variable, variable.trace_add("write", refresh)) for variable in (choice, scale, window, details)]

    def release_traces(_event):
        for variable, handle in traces:
            variable.trace_remove("write", handle)

    root.bind("<Destroy>", release_traces, add="+")
    refresh()
    bind_page_scroll(viewport)
