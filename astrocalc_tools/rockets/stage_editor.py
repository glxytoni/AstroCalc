"""One Rocket DeltaV stage, including its engine controls and optional boosters."""

import tkinter as tk
from tkinter import ttk

from ..ui import theme
from ..ui.appearance import bind_width, pixels, responsive_grid
from ..ui.scrolling import bind_page_scroll
from ..ui.widgets import wrapping_label
from .blend import AscentBlend
from .boosters import AMBER, BoosterEditor
from .engines import ENGINE_ISP_PRESETS, ENGINE_PERFORMANCE, engine_count, read_reference
from .presets import STAGE_PRESETS
from .results import StageSummary, stage_color


def _frame(parent):
    return ttk.Frame(parent, style="Astro.Page.TFrame")


def _label(parent, text="", **options):
    return ttk.Label(parent, text=text, style="Astro.Page.TLabel", **options)


class StageEditor(ttk.Frame):
    """Own a stage's widgets and traces for the lifetime of its card."""

    def __init__(self, parent, viewport, *, color_slot, first, preset_name, wet_t, dry_t,
                 changed, calculate, remove_stage):
        super().__init__(parent, style="Astro.Page.TFrame")
        self.columnconfigure(1, weight=1)
        self.viewport = viewport
        self.changed = changed
        self.calculate = calculate
        self.color_slot = color_slot
        self.color = stage_color(color_slot)
        self.position = (0, 1)
        self.boosters = None
        self.values = {}
        self.entries = {}
        self.syncing = False
        self.previous_preset = None
        self._build_header(remove_stage)
        self._build_fields(first, preset_name, wet_t, dry_t)
        self._build_details()
        self.traces = []
        for var in (self.preset_var, self.count_var, self.environment, self.blend_var, self.override):
            self.traces.append((var, var.trace_add("write", self._refresh_engine)))
        for var in self.values.values():
            self.traces.append((var, var.trace_add("write", self._input_changed)))
        self.bind("<Destroy>", self._release)
        for entry in (*self.entries.values(), self.blend_row.entry, self.blend_row.track, self.count_box):
            entry.bind("<Return>", calculate)
            entry.bind("<KP_Enter>", calculate)
        self._refresh_engine()

    def _release(self, _event):
        for var, trace in self.traces:
            var.trace_remove("write", trace)

    def _build_header(self, remove_stage):
        self.rail = tk.Canvas(self, width=pixels(self, 24), height=1, highlightthickness=0)
        theme.tint(self.rail, background="page")
        self.rail.grid(row=0, column=0, rowspan=7, sticky="ns")
        self.header = _frame(self)
        self.header.grid(row=0, column=1, sticky="ew", pady=(6, 4))
        self.header.columnconfigure(0, weight=1)
        self.heading = ttk.Label(self.header, style="Astro.Heading.TLabel")
        self.heading.grid(row=0, column=0, sticky="w")
        self.picker = ttk.Menubutton(self.header, text="Stage preset", direction="below")
        self.picker.grid(row=0, column=1, sticky="e", padx=(4, 0))
        self.preset_menu = tk.Menu(self.picker, tearoff=False)
        self.picker.configure(menu=self.preset_menu)
        self.loaded_label = wrapping_label(self.header, style="Astro.Page.TLabel")
        self.remove = ttk.Button(self.header, text="Remove", style="Astro.Details.TButton",
                                 command=lambda: remove_stage(self))
        self.remove.grid(row=0, column=2, sticky="e")
        self.rail.bind("<Configure>", self._draw_rail)
        self.header.bind("<Configure>", self._draw_rail)
        self.rail.bind("<<AstroScaleChanged>>",
                       lambda _event: self.rail.configure(width=pixels(self, 24)))

    def _draw_rail(self, _event=None):
        index, count = self.position
        color = self.color
        x = self.rail.winfo_width() / 2
        y = self.header.winfo_y() + self.heading.winfo_y() + self.heading.winfo_height() / 2
        radius = pixels(self, 7)
        self.rail.delete("all")
        branch = self.boosters is not None and self.boosters.enabled
        branch_y = (self.boosters.winfo_y() + self.boosters.header.winfo_height() / 2 + pixels(self, 3)
                    if branch else y)
        self.rail.create_line(x, 0 if index else y, x, self.rail.winfo_height() if index + 1 < count else branch_y,
                              fill=color, width=max(1, pixels(self, 1)))
        self.rail.create_oval(x-radius, y-radius, x+radius, y+radius, fill=color, outline="")
        if branch:
            edge = self.rail.winfo_width()
            self.rail.create_line(x, branch_y-radius, x, branch_y, edge, branch_y, smooth=True,
                                  fill=AMBER, width=max(2, pixels(self, 2)))
            self.rail.create_oval(edge-5, branch_y-3, edge+1, branch_y+3, fill=AMBER, outline="")

    def _booster_changed(self):
        prefix = "Core " if self.boosters.enabled else ""
        for caption, name in ((self.fueled_caption, "fueled mass"), (self.empty_caption, "empty mass")):
            caption.configure(text=(prefix + name).capitalize())
        self._draw_rail()
        self.changed()

    def set_position(self, index, count):
        """Refresh position-specific presets and promote the next core on removal."""
        self.position = (index, count)
        self.grid(row=index, column=0, sticky="ew")
        self.remove.configure(state="normal" if count > 1 else "disabled")
        self.preset_menu.delete(0, tk.END)
        choices = [item for item in STAGE_PRESETS if item.position == index + 1]
        for item in choices:
            self.preset_menu.add_command(label=item.name, command=lambda p=item: self.apply_preset(p))
        if choices:
            self.picker.grid()
        else:
            self.picker.grid_remove()
        if index == 0 and self.boosters is None:
            self.boosters = BoosterEditor(self, self._booster_changed, self.calculate)
            self.boosters.grid(row=5, column=1, sticky="ew", pady=(2, 3))
            self.boosters.bind("<Configure>", self._draw_rail, add="+")
            bind_page_scroll(self.viewport, self.boosters)
        when = " · burns first" if index == 0 else " · burns next" if index == 1 else ""
        self.heading.configure(text=f"Stage {index+1}{when}")
        self._draw_rail()

    def _make_entry(self, parent, key, value, width):
        var = tk.StringVar(master=self, value=value)
        entry = ttk.Entry(parent, textvariable=var, width=width, style="Astro.Panel.TEntry")
        self.values[key], self.entries[key] = var, entry
        return entry

    def _build_fields(self, first, preset_name, wet_t, dry_t):
        fields = _frame(self)
        fields.grid(row=1, column=1, sticky="ew")
        engine_row = _frame(fields)
        engine_row.columnconfigure(1, weight=1)
        _label(engine_row, "Engine").grid(row=0, column=0, padx=(0, 6))
        self.preset_var = tk.StringVar(master=self, value=preset_name)
        preset = ttk.Combobox(engine_row, textvariable=self.preset_var, values=tuple(ENGINE_ISP_PRESETS),
                              state="readonly", width=10, style="Astro.Panel.TCombobox")
        preset.grid(row=0, column=1, sticky="ew")
        _label(engine_row, "×").grid(row=0, column=2, padx=4)
        self.count_var = tk.StringVar(master=self, value="1")
        self.count_box = ttk.Spinbox(engine_row, textvariable=self.count_var, from_=1, to=30, width=3)
        self.count_box.grid(row=0, column=3)

        conditions = _frame(fields)
        conditions.columnconfigure(1, weight=1)
        _label(conditions, "Conditions").grid(row=0, column=0, padx=(0, 6))
        self.environment = tk.StringVar(master=self, value="Atmosphere" if first else "Vacuum")
        self.condition_name = tk.StringVar(master=self)
        self.environment_box = ttk.Combobox(conditions, textvariable=self.condition_name, state="readonly",
                                            width=12, style="Astro.Panel.TCombobox")
        self.environment_box.grid(row=0, column=1, sticky="ew")

        def select_environment(_event):
            selection = self.condition_name.get()
            self.environment.set("Atmosphere" if selection == "Sea level" else selection)

        self.environment_box.bind("<<ComboboxSelected>>", select_environment)
        preset.bind("<<ComboboxSelected>>", self._focus_isp)

        def mass_field(key, caption, initial):
            cell = _frame(fields)
            cell.columnconfigure(1, weight=1)
            caption_label = _label(cell, caption)
            caption_label.grid(row=0, column=0, padx=(0, 6))
            self._make_entry(cell, key, initial, 7).grid(row=0, column=1, sticky="ew")
            _label(cell, "t").grid(row=0, column=2, padx=(4, 0))
            return cell, caption_label

        fueled, self.fueled_caption = mass_field("wet_t", "Fueled mass", wet_t)
        empty, self.empty_caption = mass_field("dry_t", "Empty mass", dry_t)
        arrow = _label(fields, "→")

        def fit_fields(width):
            gap = pixels(self, 24)
            needed = max(engine_row.winfo_reqwidth(), fueled.winfo_reqwidth()) + gap
            needed += max(conditions.winfo_reqwidth(), empty.winfo_reqwidth())
            compact = width < needed
            fields.columnconfigure(0, weight=1)
            fields.columnconfigure(1, minsize=0 if compact else gap)
            fields.columnconfigure(2, weight=0 if compact else 1)
            for index, cell in enumerate((engine_row, conditions, fueled, empty)):
                responsive_grid(cell, row=index if compact else index//2, column=0 if compact else 2*(index % 2),
                                sticky="ew", pady=3)
            if compact:
                arrow.grid_remove()
            else:
                arrow.grid(row=1, column=1)

        fit_fields(0)
        bind_width(fields, fit_fields)

        self.blend_var = tk.StringVar(master=self, value="50")
        self.blend_row = AscentBlend(self, self.blend_var)
        self.blend_row.grid(row=2, column=1, sticky="ew", pady=3)

    def _build_details(self):
        self.details_open = False
        self.override = tk.BooleanVar(master=self)
        self.disclosure = ttk.Button(self, style="Astro.Details.TButton")
        self.disclosure.grid(row=3, column=1, sticky="w", pady=(2, 3))
        self.details = _frame(self)
        self.details.grid(row=4, column=1, sticky="ew", padx=(12, 0), pady=(0, 6))
        self.override_box = ttk.Checkbutton(self.details, text="Override Isp", variable=self.override,
                                            style="Rocket.Page.TCheckbutton")
        self.override_box.grid(row=0, column=0, columnspan=3, sticky="w")
        _label(self.details, "Specific impulse").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=3)
        self.isp_entry = self._make_entry(self.details, "isp", "", 8)
        self.isp_entry.grid(row=1, column=1, sticky="ew")
        self.isp = self.values["isp"]
        self.isp_readout = _label(self.details, textvariable=self.isp)
        self.isp_readout.grid(row=1, column=1, sticky="w")
        _label(self.details, "s").grid(row=1, column=2, padx=4)
        self.source = _label(self.details)
        self.source.grid(row=1, column=3, sticky="w", padx=(4, 0))
        self.thrust_label = _label(self.details)
        self.thrust_label.grid(row=2, column=0, sticky="w", padx=(0, 8), pady=3)
        self.thrust_entry = self._make_entry(self.details, "thrust_kn", "", 8)
        self.thrust_entry.grid(row=2, column=1, sticky="ew")
        self.thrust = self.values["thrust_kn"]
        self.thrust_readout = _label(self.details, textvariable=self.thrust)
        self.thrust_readout.grid(row=2, column=1, sticky="w")
        _label(self.details, "kN").grid(row=2, column=2, padx=4)
        ttk.Separator(self, style="Astro.Page.TSeparator").grid(row=6, column=1, sticky="ew", pady=(5, 0))
        self.disclosure.configure(command=self._toggle_details)
        self.override_box.configure(command=self._focus_isp)

    def _update_disclosure(self):
        caption = "▾ Engine details" if self.details_open else "▸ Engine details"
        if not self.details_open and (self.override.get() or self.preset_var.get() == "Custom"):
            custom = self.isp.get().strip()
            caption += f" · Custom Isp {custom} s" if custom else " · Enter Isp"
        self.disclosure.configure(text=caption)
        if self.details_open:
            self.details.grid()
        else:
            self.details.grid_remove()

    def _toggle_details(self):
        self.details_open = not self.details_open
        self._update_disclosure()

    def _focus_isp(self, _event=None):
        if self.preset_var.get() == "Custom" or self.override.get():
            self.isp_entry.focus_set()
            self.isp_entry.selection_range(0, tk.END)

    def _reference(self):
        return read_reference(self.preset_var.get(), self.environment.get(), self.blend_var.get())

    def _select_engine(self, name, engine):
        custom = name == "Custom"
        self.blend_row.set_guide(None)
        self.override.set(False)
        if engine is None:
            self.count_var.set("1")
            if custom:
                self.isp.set("")
            if custom or self.previous_preset in ENGINE_PERFORMANCE:
                self.thrust.set("")
        options = list(engine) if engine else ["Atmosphere", "Vacuum"]
        if engine and len(options) == 2:
            options.append("Estimated ascent")
        self.environment_box.configure(values=["Sea level" if item == "Atmosphere" else item for item in options])
        if self.environment.get() not in options:
            self.environment.set(options[0])
        self.details_open = custom
        self.previous_preset = name

    def _refresh_engine(self, *_):
        if self.syncing:
            return
        self.syncing = True
        try:
            name = self.preset_var.get()
            engine = ENGINE_PERFORMANCE.get(name)
            if name != self.previous_preset:
                self._select_engine(name, engine)
            self._update_controls(engine, name == "Custom")
            self._update_performance(name, engine)
        finally:
            self.syncing = False
        self.changed()

    def _update_controls(self, engine, custom):
        self.condition_name.set("Sea level" if self.environment.get() == "Atmosphere" else self.environment.get())
        self.count_box.configure(state="readonly" if engine else "disabled")
        if self.environment.get() == "Estimated ascent":
            self.blend_row.grid()
        else:
            self.blend_row.grid_remove()
        if custom:
            self.override_box.grid_remove()
        else:
            self.override_box.grid()

        editable_isp = custom or self.override.get()
        (self.isp_readout if editable_isp else self.isp_entry).grid_remove()
        (self.isp_entry if editable_isp else self.isp_readout).grid()
        (self.thrust_entry if engine else self.thrust_readout).grid_remove()
        (self.thrust_readout if engine else self.thrust_entry).grid()
        self.thrust_label.configure(text="Total thrust" if engine else "Total thrust (optional)")

    def _update_performance(self, name, engine):
        custom = name == "Custom"
        preset_isp = ENGINE_ISP_PRESETS[name]
        note = "Manual Isp and total thrust." if custom else "Isp-only preset; optional manual total thrust."
        try:
            reference = self._reference()
            if reference is not None:
                per_engine, preset_isp, description = reference
                count = engine_count(self.count_var.get())
                self.thrust.set(f"{count*per_engine:.12g}")
                note = f"{description}. {count} × {per_engine:g} kN, preset Isp {preset_isp:g} s."
                if self.environment.get() == "Estimated ascent":
                    sea, vacuum = engine["Atmosphere"], engine["Vacuum"]
                    note += (f" Sea level → vacuum per engine: {sea[0]:g} → {vacuum[0]:g} kN, "
                             f"{sea[1]:g} → {vacuum[1]:g} s.")
        except ValueError as error:
            preset_isp = None
            self.thrust.set("")
            note = str(error)

        if not custom and not self.override.get():
            self.isp.set("" if preset_isp is None else f"{preset_isp:.12g}")
        if custom:
            self.source.configure(text="")
        elif preset_isp is None:
            self.source.configure(text="Check engine conditions")
        elif self.override.get():
            self.source.configure(text=f"Preset {preset_isp:g} s")
        else:
            self.source.configure(text="From engine preset")
        self.engine_note = note + (" Stage Isp overridden." if self.override.get() else "")
        self._update_disclosure()

    def _input_changed(self, *_):
        if not self.syncing:
            self._update_disclosure()
            self.changed()

    def apply_preset(self, item):
        # Commit all fields before refreshing the engine and invalidating results.
        self.syncing = True
        try:
            self.preset_var.set(item.engine)
            if item.blend:
                self.blend_var.set(str(item.blend.suggested))
                self.environment.set("Estimated ascent")
            else:
                self.environment.set("Atmosphere" if item.position == 1 else "Vacuum")
            self.override.set(False)
            self.count_var.set(str(item.count))
            self.values["wet_t"].set(str(item.wet_t))
            self.values["dry_t"].set(str(item.dry_t))
        finally:
            self.syncing = False
        self._refresh_engine()
        self.blend_row.set_guide(item.blend)
        self.loaded_label.configure(text=f"Based on {item.name}")
        self.loaded_label.grid(row=1, column=0, columnspan=3, sticky="ew")

    def read(self):
        """Validate one stage and return just the numerical inputs for staging."""
        try:
            self._reference()
            if self.preset_var.get() in ENGINE_PERFORMANCE:
                engine_count(self.count_var.get())
        except ValueError as exc:
            raise ValueError(f"Stage {self.position[0] + 1}: {exc}") from None
        values = {}
        for key, var in self.values.items():
            text = var.get().strip()
            try:
                values[key] = None if key == "thrust_kn" and not text else float(text)
            except ValueError:
                raise ValueError(f"Stage {self.position[0] + 1}: enter numbers for fueled mass, "
                                 "empty mass and Isp. Thrust is optional.") from None
        return values

    def sea_level_thrust(self):
        if self.environment.get() != "Estimated ascent":
            return None
        engine = ENGINE_PERFORMANCE[self.preset_var.get()]
        return engine["Atmosphere"][0] * engine_count(self.count_var.get())

    def summary(self):
        return StageSummary(
            engine=self.preset_var.get(), count=self.count_var.get(), environment=self.environment.get(),
            isp=self.isp.get(), thrust_kn=self.thrust.get(), note=self.engine_note, color=self.color,
        )
