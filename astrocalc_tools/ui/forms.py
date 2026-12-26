"""Reusable Tkinter forms for one-input and unit-conversion calculators."""

import math
import tkinter as tk
from tkinter import ttk

from ..core.formatting import format_conversion_value, visible_conversions
from .appearance import app_font, bind_width
from .scrolling import bind_page_scroll, create_scrollable_page
from .widgets import DetailsButton, FieldError, layout_unit_fields, read_number, unit_row, wrapping_label


def text_details(parent, row, variable):
    """Expandable explanation below the standard form results."""
    details = wrapping_label(parent, textvariable=variable)
    details.grid(row=row + 1, column=0, columnspan=2, sticky="ew", pady=(12, 0))
    button = DetailsButton(parent, details, style="TButton", captions=("Show details ▾", "Hide details ▴"))
    button.grid(row=row, column=0, columnspan=2, sticky="w", pady=(12, 0))
    return button


class ConversionResults(ttk.LabelFrame):
    """Compact answers and a complete unit table for one or more quantities."""

    def __init__(self, parent, viewport, title=None):
        super().__init__(parent, text="Results", padding=16)
        self.viewport = viewport
        self.columnconfigure(0, weight=1)
        if title:
            wrapping_label(self, text=title).grid(row=0, sticky="ew", pady=(0, 6))
        self.main_rows = ttk.Frame(self)
        self.main_rows.grid(row=1, sticky="ew")
        self.summary = wrapping_label(self)
        self.summary.grid(row=2, sticky="ew", pady=(8, 0))
        wrapping_label(
            self, text="Showing conversions from 0.001 to below 1000; otherwise the base unit.",
        ).grid(row=3, sticky="ew", pady=(8, 0))
        expanded = ttk.Frame(self)
        expanded.columnconfigure(0, weight=1)
        expanded.grid(row=5, sticky="ew", pady=(12, 0))
        self.all_rows = ttk.Frame(expanded)
        self.all_rows.grid(row=0, sticky="ew")
        self.explanation = wrapping_label(expanded)
        self.explanation.grid(row=1, sticky="ew", pady=(16, 0))
        self.button = DetailsButton(self, expanded, style="TButton",
                                    captions=("Show all conversions ▾", "Hide all conversions ▴"))
        self.button.grid(row=4, sticky="w", pady=(12, 0))

    def _populate(self, container, groups, *, compact=False):
        for widget in container.winfo_children():
            widget.destroy()
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=2)
        if not groups and compact:
            label = wrapping_label(container, text="—", style="ConversionCalc.Value.TLabel")
            label.grid(row=0, column=0, columnspan=2, sticky="ew", pady=6)
            bind_page_scroll(self.viewport, label)
        row = 0
        grouped = len(groups) > 1
        for conversions, base_unit in groups:
            visible = visible_conversions(conversions, base_unit) if compact else conversions
            for index, (name, value, unit) in enumerate(visible):
                padding = (12 if row and index == 0 else 4, 4) if grouped else 6
                label = wrapping_label(container, text="" if grouped and index else name)
                label.grid(row=row, column=0, sticky="new", padx=(0, 16), pady=padding)
                answer = wrapping_label(
                    container, text=f"{format_conversion_value(value)} {unit}",
                    style="ConversionCalc.Value.TLabel" if compact else "TLabel",
                )
                answer.grid(row=row, column=1, sticky="new", pady=padding)
                bind_page_scroll(self.viewport, label)
                bind_page_scroll(self.viewport, answer)
                row += 1

    def clear(self):
        self._populate(self.main_rows, [], compact=True)
        self._populate(self.all_rows, [])
        self.summary.grid_remove()
        self.explanation.configure(text="")
        self.button.clear()

    def show(self, groups, summary, explanation):
        self._populate(self.main_rows, groups, compact=True)
        self._populate(self.all_rows, groups)
        self.summary.configure(text=summary)
        if summary:
            self.summary.grid()
        else:
            self.summary.grid_remove()
        self.explanation.configure(text=explanation)
        self.button.ready()


def build_single_input_form(root, description, input_label, unit, result_labels, evaluator, hint,
                            result_visual=None):
    """Shared scrollable card layout for simple one-input calculators."""
    for widget in root.winfo_children():
        widget.destroy()

    style = ttk.Style(root)
    style.configure("SimpleCalc.Value.TLabel", font=app_font(root, 16, "bold"))
    viewport, page = create_scrollable_page(root)

    wrapping_label(page, text=description).grid(row=0, column=0, sticky="ew", pady=(0, 16))
    inputs = ttk.LabelFrame(page, text="Inputs", padding=16)
    inputs.grid(row=1, column=0, sticky="ew")
    inputs.columnconfigure(1, weight=1)
    ttk.Label(inputs, text=input_label).grid(row=0, column=0, sticky="w", padx=(0, 16))
    entry = ttk.Entry(inputs, width=16)
    entry.grid(row=0, column=1, sticky="ew")
    ttk.Label(inputs, text=unit).grid(row=0, column=2, sticky="w", padx=(8, 0))
    wrapping_label(inputs, text=hint).grid(
        row=1, column=0, columnspan=3, sticky="ew", pady=(8, 0),
    )
    actions = ttk.Frame(inputs)
    actions.grid(row=2, column=0, columnspan=3, sticky="w", pady=(12, 0))
    feedback = FieldError(inputs, 3, gap=8, style="SimpleCalc.Error.TLabel")

    results = ttk.LabelFrame(page, text="Results", padding=16)
    results.grid(row=2, column=0, sticky="ew", pady=(16, 0))
    results.columnconfigure(1, weight=1)
    result_values = [tk.StringVar(master=root, value="—") for _ in result_labels]
    for row, (label, variable) in enumerate(zip(result_labels, result_values)):
        ttk.Label(results, text=label).grid(row=row, column=0, sticky="nw", padx=(0, 16), pady=6)
        wrapping_label(results, textvariable=variable, style="SimpleCalc.Value.TLabel").grid(
            row=row, column=1, sticky="ew", pady=6,
        )

    details_row = len(result_labels)
    update_visual = None
    if result_visual is not None:
        visual_frame = ttk.Frame(results)
        visual_frame.grid(row=details_row, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        update_visual = result_visual(visual_frame)
        update_visual(None)
        details_row += 1

    details_text = tk.StringVar(master=root)
    details_button = text_details(results, details_row, details_text)

    def clear_results():
        for variable in result_values:
            variable.set("—")
        if update_visual is not None:
            update_visual(None)
        details_text.set("")
        details_button.clear()

    def calculate(*_):
        try:
            value = read_number(entry, input_label, positive=True)
            answers, explanation = evaluator(value)
        except (ValueError, OverflowError, ZeroDivisionError) as error:
            clear_results()
            feedback.show(error)
            return
        feedback.clear()
        for variable, answer in zip(result_values, answers):
            variable.set(answer)
        if update_visual is not None:
            update_visual(answers)
        details_text.set(explanation)
        details_button.ready()

    def reset():
        entry.delete(0, tk.END)
        feedback.clear()
        clear_results()
        viewport.yview_moveto(0)
        entry.focus_set()

    ttk.Button(actions, text="Calculate", command=calculate).pack(side=tk.LEFT)
    ttk.Button(actions, text="Reset", command=reset).pack(side=tk.LEFT, padx=(8, 0))
    entry.bind("<Return>", calculate)

    bind_page_scroll(viewport)
    entry.focus_set()


def build_conversion_form(root, description, field_specs, result_title, base_unit, evaluator, hint):
    """Scrollable input/result cards with a compact answer and expandable conversions."""
    for widget in root.winfo_children():
        widget.destroy()

    style = ttk.Style(root)
    style.configure("ConversionCalc.Value.TLabel", font=app_font(root, 16, "bold"))
    viewport, page = create_scrollable_page(root)

    wrapping_label(page, text=description).grid(row=0, column=0, sticky="ew", pady=(0, 16))
    inputs = ttk.LabelFrame(page, text="Inputs", padding=16)
    inputs.grid(row=1, column=0, sticky="ew")
    inputs.columnconfigure(1, weight=1)
    fields, unit_vars = [], []
    for row, (name, units) in enumerate(field_specs):
        entry = ttk.Entry(inputs, width=14)
        choices = (units,) if isinstance(units, str) else units
        unit_var = tk.StringVar(master=root, value=choices[0])
        if len(choices) == 1:
            unit_widget = ttk.Label(inputs, textvariable=unit_var)
        else:
            unit_widget = ttk.Combobox(
                inputs, textvariable=unit_var, values=choices, state="readonly", width=14,
            )
        fields.append(unit_row(inputs, row, name, entry, unit_widget))
        unit_vars.append(unit_var)
    bind_width(viewport, lambda width: layout_unit_fields(fields, width))

    hint_row = len(fields) * 2
    wrapping_label(inputs, text=hint).grid(
        row=hint_row, column=0, columnspan=3, sticky="ew", pady=(8, 0),
    )
    actions = ttk.Frame(inputs)
    actions.grid(row=hint_row + 1, column=0, columnspan=3, sticky="w", pady=(12, 0))
    feedback = FieldError(inputs, hint_row + 2, gap=8, style="ConversionCalc.Error.TLabel")

    results = ConversionResults(page, viewport, result_title)
    results.grid(row=2, column=0, sticky="ew", pady=(16, 0))

    def calculate(*_):
        try:
            values = [read_number(entry, name) for (name, _), (_, entry, _) in zip(field_specs, fields)]
            conversions, summary, explanation = evaluator(values, [var.get() for var in unit_vars])
            if not all(math.isfinite(row[1]) for row in conversions):
                raise ValueError("Values are outside the supported numeric range.")
        except (ValueError, OverflowError, ZeroDivisionError) as error:
            results.clear()
            feedback.show(error)
            return
        feedback.clear()
        results.show([(conversions, base_unit)], summary, explanation)

    def reset():
        for (_label, entry, _unit), var, (_name, units) in zip(fields, unit_vars, field_specs):
            entry.delete(0, tk.END)
            var.set(units if isinstance(units, str) else units[0])
        feedback.clear()
        results.clear()
        viewport.yview_moveto(0)
        fields[0][1].focus_set()

    def unit_changed(_event):
        # A changed unit reinterprets the input; don't leave the old answer on display.
        results.clear()
        feedback.clear()

    ttk.Button(actions, text="Calculate", command=calculate).pack(side=tk.LEFT)
    ttk.Button(actions, text="Reset", command=reset).pack(side=tk.LEFT, padx=(8, 0))
    for _label, entry, unit_widget in fields:
        entry.bind("<Return>", calculate)
        if isinstance(unit_widget, ttk.Combobox):
            unit_widget.bind("<<ComboboxSelected>>", unit_changed)
            unit_widget.bind("<Return>", calculate)

    bind_page_scroll(viewport)
    results.clear()
    fields[0][1].focus_set()
