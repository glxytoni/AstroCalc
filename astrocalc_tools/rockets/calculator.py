"""Rocket DeltaV tab, stage ordering and calculation workflow."""

import tkinter as tk
from tkinter import ttk

from ..ui.appearance import bind_width, pixels, responsive_grid
from ..ui.scrolling import bind_page_scroll, themed_page
from ..ui.widgets import FieldError
from .results import RocketResults
from .stage_editor import StageEditor
from .staging import calculate_rocket_stages

# Keep existing calculator imports working for scripts using the numerical API.
from .engines import ENGINE_ISP_PRESETS, ENGINE_PERFORMANCE, engine_reference
from .presets import STAGE_PRESETS
from .staging import boosted_first_stage


__all__ = [
    "build_rocket_tab", "calculate_rocket_stages", "boosted_first_stage",
    "engine_reference", "ENGINE_ISP_PRESETS", "ENGINE_PERFORMANCE", "STAGE_PRESETS",
]


def build_rocket_tab(root):
    """Build the burn-sequence editor and its stage-by-stage ideal delta-v results."""
    for widget in root.winfo_children():
        widget.destroy()
    viewport, page = themed_page(root)

    setup = ttk.Frame(page, padding=(6, 4), style="Astro.Page.TFrame")
    setup.columnconfigure(0, weight=1)
    ttk.Label(setup, text="The burn sequence", style="Astro.Page.ToolTitle.TLabel").grid(
        row=0, column=0, sticky="w")
    ttk.Separator(setup, style="Astro.Page.TSeparator").grid(row=1, column=0, sticky="ew", pady=(6, 8))
    vehicle = ttk.Frame(setup, style="Astro.Page.TFrame")
    vehicle.grid(row=2, column=0, sticky="w")
    ttk.Label(vehicle, text="Payload", style="Astro.Page.TLabel").grid(row=0, column=0, padx=(0, 6))
    payload_var = tk.StringVar(master=root, value="2.0")
    payload_entry = ttk.Entry(vehicle, textvariable=payload_var, width=7, style="Astro.Panel.TEntry")
    payload_entry.grid(row=0, column=1)
    ttk.Label(vehicle, text="t", style="Astro.Page.TLabel").grid(row=0, column=2, padx=(4, 12))
    earth_check = tk.BooleanVar(master=root, value=True)
    ttk.Checkbutton(vehicle, text="Earth liftoff check", variable=earth_check,
                    style="Rocket.Page.TCheckbutton").grid(row=0, column=3)

    editor = ttk.Frame(page, style="Astro.Page.TFrame")
    editor.columnconfigure(0, weight=1)
    stage_container = ttk.Frame(editor, style="Astro.Page.TFrame")
    stage_container.grid(row=0, column=0, sticky="ew")
    stage_container.columnconfigure(0, weight=1)
    stages = []
    actions = ttk.Frame(editor, padding=(6, 4), style="Astro.Page.TFrame")
    actions.grid(row=1, column=0, sticky="ew", pady=(4, 0))
    actions.columnconfigure(0, weight=1)
    feedback = FieldError(setup, 3, columns=1, style="Error.Astro.Page.TLabel")
    results = RocketResults(page, viewport)

    def invalidate(*_args):
        results.clear()
        feedback.clear()

    def resize_page(width):
        # Keep the total near the top when there isn't room beside the stages.
        stacked = width < pixels(viewport, 790)
        page.columnconfigure(0, weight=3, uniform="" if stacked else "rocket")
        page.columnconfigure(1, weight=0 if stacked else 2, uniform="" if stacked else "rocket")
        page.rowconfigure(1, weight=0 if stacked else 1)
        responsive_grid(setup, row=0, column=0, sticky="new")
        responsive_grid(editor, row=2 if stacked else 1, column=0, sticky="new", pady=(6, 0))
        responsive_grid(results, row=1 if stacked else 0, column=0 if stacked else 1,
                        rowspan=1 if stacked else 2, sticky="new",
                        padx=(0 if stacked else 14, 0), pady=(6 if stacked else 2, 0))

    bind_width(viewport, resize_page)

    def renumber():
        for index, stage in enumerate(stages):
            stage.set_position(index, len(stages))

    def remove_stage(stage):
        if len(stages) == 1:
            return
        stages.remove(stage)
        stage.destroy()
        renumber()
        invalidate()

    def add_stage(*, preset_name="Custom", wet_t="", dry_t=""):
        used_slots = {stage.color_slot for stage in stages}
        color_slot = next(i for i in range(len(stages) + 1) if i not in used_slots)
        stage = StageEditor(
            stage_container, viewport, color_slot=color_slot, first=not stages,
            preset_name=preset_name, wet_t=wet_t, dry_t=dry_t,
            changed=invalidate, calculate=calculate, remove_stage=remove_stage,
        )
        stages.append(stage)
        renumber()
        bind_page_scroll(viewport, stage)
        stage.entries["wet_t"].focus_set()
        return stage

    def calculate(_event=None):
        try:
            try:
                payload = float(payload_var.get())
            except ValueError:
                raise ValueError("Payload: enter a mass in tonnes (0 for no payload).") from None
            parsed = [stage.read() for stage in stages]
            core = stages[0]
            data = calculate_rocket_stages(
                parsed, payload, boosters=core.boosters.read(),
                sea_level_thrust_kn=core.sea_level_thrust(),
            )
        except (ValueError, ArithmeticError) as exc:
            invalidate()
            feedback.show(str(exc) if isinstance(exc, ValueError) else "Values exceed the supported numerical range.")
            viewport.yview_moveto(0)
            return
        feedback.clear()
        results.show_result(data, [stage.summary() for stage in stages], earth_check.get())
        viewport.yview_moveto(0)

    def reset():
        for stage in stages:
            stage.destroy()
        stages.clear()
        payload_var.set("0")
        earth_check.set(True)
        add_stage()
        results.clear("Enter your rocket, then calculate.")
        viewport.yview_moveto(0)

    ttk.Button(actions, text="+ Add stage", command=add_stage, style="Astro.Secondary.TButton").grid(
        row=0, column=0, sticky="w", pady=(0, 8))
    ttk.Button(actions, text="Calculate Δv", command=calculate, style="Astro.Primary.TButton").grid(
        row=1, column=0, sticky="ew")
    ttk.Button(actions, text="Reset", command=reset, style="Astro.Secondary.TButton").grid(
        row=1, column=1, sticky="ew", padx=(8, 0))
    payload_var.trace_add("write", invalidate)
    earth_check.trace_add("write", invalidate)
    payload_entry.bind("<Return>", calculate)
    payload_entry.bind("<KP_Enter>", calculate)
    resize_page(viewport.winfo_width())
    add_stage(preset_name="Merlin 1D", wet_t="40.0", dry_t="4.0")
    add_stage(preset_name="RL10B-2", wet_t="8.0", dry_t="1.0")
    calculate()
    bind_page_scroll(viewport)
    payload_entry.focus_set()
