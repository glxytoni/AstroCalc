"""Results and per-stage Δv contributions for the rocket calculator."""

from colorsys import hls_to_rgb
from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk

from ..core.constants import STANDARD_GRAVITY_M_S2
from ..ui import theme
from ..ui.appearance import app_font, pixels, scale_layout
from ..ui.scrolling import bind_page_scroll
from ..ui.widgets import DetailsButton, wrapping_label
from .boosters import AMBER


_STAGE_COLORS = ("#075fc1", "#007c80", "#8650a4", "#a05b13", "#397341", "#a44759")
_MODEL_NOTES = (
    f"Δv = Isp × g₀ × ln(start mass / end mass), with g₀ = {STANDARD_GRAVITY_M_S2} m/s². "
    "Enter each stage’s own masses. The calculator adds the payload and the stages above it. "
    "Stages burn in sequence at constant Isp and thrust. Each spent stage drops away and the payload stays aboard. "
    "Optional Stage 1 boosters ignite with the core, burn at constant average thrust and drop their casings at burnout. "
    "The SRB presets use vacuum Isp throughout the burn, including the initial TWR estimate. "
    "The ideal total excludes gravity, drag and steering losses, coast times and crossfeed.\n\n"
    "TWR uses Earth standard gravity for every stage. The Earth liftoff check applies to Stage 1. "
    "Upper stages can operate with TWR below one.\n\n"
    "Engine presets use approximate reference values. Sea level and vacuum use fixed conditions throughout a burn. "
    "Estimated ascent uses an assumed linear blend, with 50% halfway between the two references. "
    "Stage 1 liftoff TWR uses sea-level thrust for this setting. Stage burn time and stage TWR use the blend. "
    "The model omits altitude and throttle changes.\n\n"
    "Engine count scales preset thrust. Isp is per engine. Include engine mass in the stage’s fueled and empty masses."
)


@dataclass(frozen=True)
class StageSummary:
    """Display values captured with a calculation, preserving entered precision."""

    engine: str
    count: str
    environment: str
    isp: str
    thrust_kn: str
    note: str
    color: str


def stage_color(index):
    """Return a persistent color for a zero-based stage color slot."""
    if index < len(_STAGE_COLORS):
        return _STAGE_COLORS[index]
    # Spread additional stages around the color wheel with alternating lightness.
    hue = (0.62 + (index - len(_STAGE_COLORS)) * 0.61803398875) % 1
    lightness = 0.32 if index % 2 else 0.37
    red, green, blue = hls_to_rgb(hue, lightness, 0.58)
    return f"#{round(red * 255):02x}{round(green * 255):02x}{round(blue * 255):02x}"


def _stage_text(color):
    """Lighten stage colors for small text without changing the segmented bar."""
    if theme.colors is not theme.DARK:
        return color
    return "#" + "".join(f"{(int(color[i:i+2], 16) + 255) // 2:02x}" for i in (1, 3, 5))


def _liftoff_warning(twr, environment):
    if twr is None:
        return ""
    lines = []
    if twr <= 1:
        lines.append("Earth liftoff check · Stage 1 thrust is at or below the rocket’s weight.")
    elif twr < 1.1:
        lines.append("Earth liftoff check · Stage 1 has a small thrust margin (TWR below 1.1).")
    if environment == "Vacuum":
        lines.append("TWR uses vacuum thrust. A sea-level liftoff estimate requires sea-level thrust.")
    return "\n".join(lines)


def _format_burn_time(seconds):
    display = f"{seconds:,.2f}".rstrip("0").rstrip(".") + " s"
    if seconds > 120:
        minutes, remainder = divmod(round(seconds), 60)
        display += f" ({minutes:,} min {remainder:02d} s)"
    return display


def _phase_readings(result, phase_index, seconds, initial_twr):
    """Report each burn up to burnout, before any dry mass is jettisoned."""
    start, end = result["initial_mass_t"], result["final_mass_t"]
    thrust, isp = result["thrust_kn"], result["isp"]
    fuel = result["propellant_t"]
    if "phases" in result:
        if phase_index == 0:
            end = result["before_drop_t"]
            thrust, isp = result["combined_thrust_kn"], result["combined_isp"]
            fuel = result["combined_propellant_t"]
        else:
            start = result["separation_mass_t"]
            fuel = result["remaining_propellant_t"]
    twr = "—"
    if thrust is not None:
        twr = f"{initial_twr:.2f} → {thrust / end / STANDARD_GRAVITY_M_S2:.2f}"
    return (
        ("Burn time", _format_burn_time(seconds) if seconds is not None else "—"),
        ("Start → end TWR", twr),
        ("Stack mass", f"{start:,.6g} → {end:,.6g} t"),
        ("Propellant burned", f"{fuel:,.6g} t"),
        ("Effective Isp", f"{isp:,.5g} s"),
        ("Thrust", f"{thrust:,.6g} kN" if thrust is not None else "—"),
    )


class _PhaseCard:
    """Keep summary columns aligned across independently expandable rows."""

    def __init__(self, parent, row, expanded, key, color, label, dv, twr, low, readings):
        self.expanded = expanded
        self.key = key
        self.hover = False
        font = app_font(parent, 15, "bold")
        self.cells = [
            ttk.Label(parent, text="■", foreground=color, padding=(4, 4)),
            wrapping_label(parent, text=label, padding=(2, 4)),
            ttk.Label(parent, text=f"{dv / 1000:,.2f} km/s", font=font, anchor="e", padding=(0, 4, 12, 4)),
            ttk.Label(parent, text="—" if twr is None else f"{twr:.2f}", font=font, anchor="e", padding=(0, 4, 4, 4)),
        ]
        self.label = label
        if low:
            theme.tint(self.cells[-1], foreground="error")
        for column, cell in enumerate(self.cells):
            cell.grid(row=row, column=column, sticky="nsew")
            cell.configure(cursor="hand2")
            cell.bind("<Enter>", lambda _: self._highlight(True))
            cell.bind("<Leave>", lambda _: self._highlight(False))
            cell.bind("<Button-1>", self._toggle)
        title = self.cells[1]
        title.configure(takefocus=True)
        for event in ("<Return>", "<space>"):
            title.bind(event, self._toggle)
        title.bind("<FocusIn>", lambda _: self._paint())
        title.bind("<FocusOut>", lambda _: self._paint())

        self.body = tk.Frame(parent)
        self.body.grid(row=row+1, column=0, columnspan=4, sticky="ew", pady=(0, 3))
        self.body.columnconfigure(1, weight=2, uniform="phase")
        self.body.columnconfigure(2, weight=3, uniform="phase")
        tk.Frame(self.body, bg=color, width=3).grid(row=0, column=0, rowspan=len(readings), sticky="ns", padx=(8, 4))
        self.lines = []
        for i, (caption, value) in enumerate(readings):
            for col, text in enumerate((caption, value), 1):
                line = wrapping_label(self.body, text=text, anchor="e" if col == 2 else "w",
                                      font=app_font(parent, 12))
                line.grid(row=i, column=col, sticky="ew", padx=6, pady=(4 if not i else 1, 4 if i == len(readings) - 1 else 1))
                self.lines.append(line)
        self._sync()
        theme.on_change(title, self._paint)

    def _toggle(self, _event):
        self.expanded.symmetric_difference_update({self.key})
        self._sync()
        self._paint()
        return "break"

    def _sync(self):
        opened = self.key in self.expanded
        self.cells[1].configure(text=("▾ " if opened else "▸ ") + self.label)
        if opened:
            self.body.grid()
        else:
            self.body.grid_remove()

    def _highlight(self, active):
        self.hover = active
        self._paint()

    def _paint(self):
        c = theme.colors
        fill = c.result_heading if self.key in self.expanded else c.result
        if self.hover or self.cells[1].instate(["focus"]):
            fill = c.hover
        for cell in self.cells:
            cell.configure(background=fill)
        self.body.configure(bg=c.result_heading)
        for line in self.lines:
            line.configure(background=c.result_heading)


def _stage_details(result, inputs: StageSummary):
    environment = inputs.environment
    conditions = "Sea level" if environment == "Atmosphere" else environment
    engine = inputs.engine
    count = inputs.count
    isp_label = "Core Isp" if "phases" in result else "Isp used"
    burn_time = result["burn_time"]
    burn = "Enter stage thrust" if burn_time is None else _format_burn_time(burn_time)
    lines = [f"Stage burn time  {burn}"]
    for label, dv, seconds in result.get("phases", ()):
        lines.append(f"  {label}  {_format_burn_time(seconds)} · {dv / 1000:,.3f} km/s")
    lines.extend((
        f"{engine} × {count} · {conditions}",
        f"{isp_label}  {inputs.isp} s",
        f"Δv  {result['delta_v'] / 1000:,.3f} km/s  ({result['delta_v']:,.1f} m/s)",
        f"Start → end stack mass  {result['initial_mass_t']:,.5g} → {result['final_mass_t']:,.5g} t",
        f"Mass ratio  {result['mass_ratio']:.4g}",
    ))
    if "phases" in result:
        lines.extend((
            f"Core thrust  {inputs.thrust_kn} kN",
            f"{result['booster_count']} boosters · Isp {result['booster_isp']:g} s · combined average booster thrust {result['booster_thrust_kn']:,.1f} kN",
            f"Casings jettisoned  {result['casing_mass_t']:,.5g} t · stack after separation  {result['separation_mass_t']:,.5g} t",
            f"Start → end TWR  {result['start_twr']:.2f} → {result['end_twr']:.2f} (average thrust)",
        ))
    elif burn_time is not None:
        lines.extend((
            f"Propellant flow  {result['mass_flow']:,.5g} kg/s",
        ))
    note = inputs.note
    if note:
        lines.append(note)
    return "\n".join(lines)


class RocketResults(ttk.Frame):
    def __init__(self, parent, viewport):
        super().__init__(parent, style="Rocket.Card.TFrame", padding=14)
        self.viewport = viewport
        self.expanded_phases = set()
        self.segments = []
        self.columnconfigure(0, weight=1)

        self._label(self, "Total ideal Δv", font=app_font(self, 16, "bold")).grid(row=0, sticky="ew")
        self.total = self._label(self, "—", font=app_font(self, 28, "bold"))
        theme.tint(self.total, foreground="teal")
        self.total.grid(row=1, sticky="ew", pady=(2, 4))
        self.status = self._label(self, "")
        self.status.grid(row=2, sticky="ew")

        self.breakdown = ttk.Frame(self, style="Rocket.Results.TFrame")
        self.breakdown.grid(row=3, sticky="ew")
        self.breakdown.columnconfigure(0, weight=1)
        self.launch_mass = self._label(self.breakdown, "", font=app_font(self, 14))
        self.launch_mass.grid(row=0, sticky="ew", pady=(0, 8))
        ttk.Separator(self.breakdown, style="Astro.Page.TSeparator").grid(row=1, sticky="ew")
        self.chart_title = self._label(self.breakdown, "Δv contribution")
        self.chart_title.grid(row=2, sticky="ew", pady=(8, 5))
        self.bar = tk.Canvas(self.breakdown, width=1, height=pixels(self, 30), highlightthickness=0, borderwidth=0)
        theme.tint(self.bar, background="result")
        self.bar.grid(row=3, sticky="ew")
        self.bar.bind("<Configure>", self._draw_bar)
        self.bar.bind("<<AstroScaleChanged>>", lambda _event: self.bar.configure(height=pixels(self, 30)))
        self.legend = ttk.Frame(self.breakdown, style="Rocket.Results.TFrame")
        self.legend.grid(row=4, sticky="ew", pady=(5, 4))
        self.legend.columnconfigure(1, weight=1)
        self.warning = self._label(self.breakdown, "")
        theme.tint(self.warning, foreground="warning")
        self.warning.grid(row=5, sticky="ew", pady=(6, 4))
        self.details = ttk.Frame(self.breakdown, style="Rocket.Results.TFrame")
        self.details.columnconfigure(0, weight=1)
        self.details.grid(row=7, sticky="ew", pady=(5, 0))
        self.disclosure = DetailsButton(self.breakdown, self.details, style="Rocket.Astro.Details.TButton")
        self.disclosure.grid(row=6, sticky="w", pady=(6, 0))
        self.clear("Enter your rocket, then calculate.")

    @staticmethod
    def _label(parent, text, **options):
        return wrapping_label(parent, text=text, style="Rocket.Results.TLabel", **options)

    def clear(self, message="Inputs changed — calculate to update results."):
        self.segments = []
        self.bar.delete("all")
        self.total.configure(text="—")
        self.status.configure(text=message)
        self.status.grid()
        self.disclosure.clear()
        self.breakdown.grid_remove()
        for group in (self.legend, self.details):
            for child in group.winfo_children():
                child.destroy()

    def _draw_bar(self, _event=None):
        self.bar.delete("all")
        width, height = self.bar.winfo_width(), self.bar.winfo_height()
        font = app_font(self.bar, 12, "bold")
        cumulative = 0
        for share, color in self.segments:
            left = round(width * cumulative)
            previous_percent = round(100 * cumulative)
            cumulative += share
            right = round(width * cumulative)
            self.bar.create_rectangle(left, 0, right, height, outline="", fill=color)
            # Round cumulative boundaries so the displayed shares add up to 100%.
            label = f"{round(100 * cumulative) - previous_percent}%"
            if right - left >= font.measure(label) + pixels(self.bar, 8):
                self.bar.create_text((left + right) / 2, height / 2, text=label,
                                     fill="#182a3e" if color == AMBER else "white", font=font)

    def show_result(self, data, stages, earth_check):
        """Display one successful calculation in burn order, including any liftoff warning."""
        self.clear()
        self.status.grid_remove()
        self.breakdown.grid()
        total = data["total_delta_v"]
        boosted = "phases" in data["stages"][0]
        self.chart_title.configure(text="Δv by burn phase" if boosted else "Δv contribution")
        self.total.configure(text=f"{total / 1000:,.2f} km/s")
        self.launch_mass.configure(text=f"Launch mass    {data['launch_mass_t']:,.5g} t")
        first_environment = stages[0].environment
        warning = _liftoff_warning(data["launch_twr"], first_environment) if earth_check else ""
        self.warning.configure(text=warning)
        if warning:
            self.warning.grid()
        else:
            self.warning.grid_remove()

        burn_time = data["total_burn_time"]
        burn = "Enter thrust for every stage" if burn_time is None else _format_burn_time(burn_time)
        launch_twr = data["launch_twr"]
        twr = "Enter Stage 1 thrust" if launch_twr is None else f"{launch_twr:.2f}"
        twr_label = "Liftoff TWR (sea-level thrust)" if first_environment == "Estimated ascent" else "Initial TWR (Earth)"
        if boosted and first_environment == "Estimated ascent":
            twr_label = "Liftoff TWR (sea-level core thrust + average booster thrust)"
        elif boosted:
            twr_label += " with average booster thrust"
        summary = (f"Total Δv  {total / 1000:,.3f} km/s  ({total:,.1f} m/s)\n"
                   f"Payload  {data['payload_t']:,.4g} t\nTotal burn time (all stages)  {burn}\n{twr_label}  {twr}")
        self._label(self.details, summary).grid(row=0, sticky="ew")

        for column, heading in enumerate(("Burn phase" if boosted else "Stage", "Δv", "Initial TWR"), 1):
            ttk.Label(self.legend, text=heading, style="Rocket.Results.TLabel").grid(
                row=0, column=column, sticky="w" if column == 1 else "e", padx=(0, 12 if column == 2 else 0))

        phase_keys = set()
        for index, (result, inputs) in enumerate(zip(data["stages"], stages)):
            color = inputs.color
            share = result["delta_v"] / total if total > 0 else 0
            title = f"Stage {index + 1}"
            phases = result.get("phases", [(title, result["delta_v"], result["burn_time"])])
            for phase_index, (label, dv, seconds) in enumerate(phases):
                row = len(self.segments) + 1
                phase_color = AMBER if "phases" in result and phase_index == 0 else color
                self.segments.append((dv / total if total > 0 else 0, phase_color))
                # Liftoff uses sea-level thrust for an ascent blend. After separation
                # only the core provides thrust and the booster casings are gone.
                if row == 1:
                    initial_twr = launch_twr
                elif phase_index:
                    initial_twr = result["core_only_twr"]
                else:
                    initial_twr = result["start_twr"]
                low_liftoff = earth_check and row == 1 and initial_twr is not None and initial_twr < 1
                key = (color, label if "phases" in result else "stage")
                phase_keys.add(key)
                _PhaseCard(self.legend, 2 * row - 1, self.expanded_phases, key, phase_color,
                           label, dv, initial_twr, low_liftoff,
                           _phase_readings(result, phase_index, seconds, initial_twr))
            heading = self._label(self.details, f"{title} · {share:.1%}", font=app_font(self, 14, "bold"))
            heading.grid(row=2 * index + 1, sticky="ew", pady=(10, 3))
            theme.on_change(heading, lambda label=heading, tint=color: label.configure(
                foreground=_stage_text(tint)))
            self._label(self.details, _stage_details(result, inputs)).grid(row=2 * index + 2, sticky="ew")

        self._label(self.details, _MODEL_NOTES).grid(row=2 * len(stages) + 1, sticky="ew", pady=(12, 0))
        self.expanded_phases.intersection_update(phase_keys)
        self.disclosure.ready()
        for group in (self.details, self.legend):
            scale_layout(group)
            bind_page_scroll(self.viewport, group)
        self._draw_bar()
