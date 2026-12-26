"""Logarithmic irradiance plot for the Stellar Constant tab."""

import math
import tkinter as tk

from ..ui.appearance import app_font, pixels
from ..ui.plots import bind_plot_resize


BACKGROUND = "#08192d"
TEXT = "#e5f2ff"
CYAN = "#50e4f3"
AMBER = "#ffbf51"
MAJOR_GRID = "#42617e"
MINOR_GRID = "#1c354f"


def _ticks(low, high, length, label_spacing):
    """Space the log grid by available pixels and label only readable ticks."""
    decade = length / (high - low)
    label_step = max(1, math.ceil(label_spacing / decade))
    # The tightest gap in a full decade is log10(10/9), about 4.6% of its width.
    if decade >= 55:
        multiples = range(1, 10)
    elif decade >= 24:
        multiples = (1, 2, 3, 5, 7)
    elif decade >= 12:
        multiples = (1, 2, 5)
    else:
        multiples = (1,)
    step = label_step if decade < 8 else 1
    start = math.floor(low / step) * step
    for exponent in range(start, math.floor(high) + 1, step):
        for factor in multiples:
            position = exponent + math.log10(factor)
            if not low <= position <= high:
                continue
            major = factor == 1
            label = None
            if (major and exponent % label_step == 0) or (factor in (2, 5) and decade >= 3 * label_spacing):
                if -3 <= exponent <= 4:
                    label = f"{factor * 10**exponent:g}"
                else:
                    label = f"{factor}e{exponent}"
            yield position, MAJOR_GRID if major else MINOR_GRID, label


class IrradiancePlot(tk.Canvas):
    def __init__(self, parent, planets):
        super().__init__(parent, background=BACKGROUND, highlightthickness=0, width=1)
        self.planets = planets
        self.reading = None
        bind_plot_resize(self, self.draw)

    def draw(self, _event=None):
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        font = app_font(self, 10)
        label_font = app_font(self, 11, "bold")
        line = font.metrics("linespace")
        left = font.measure("1e−300×") + 2 * line
        right = width - 2 * line
        top, bottom = line, height - 3 * line
        if right - left < 6 * line or bottom - top < 4 * line:
            return
        if self.reading is None:
            self.create_text(width / 2, height / 2, text="Enter a positive luminosity and distance",
                             font=font, fill=TEXT, width=right-left, justify="center")
            return

        distance, equivalent, relative, show_planets = self.reading
        if show_planets:
            bottom -= line * 1.6
        # F/F_earth = (r_equivalent/r)². In log space the exact curve is a line.
        selected = math.log10(distance)
        reference = math.log10(equivalent)
        positions = [selected, reference]
        if show_planets:
            positions.extend(math.log10(au) for au in self.planets.values())
        lo, hi = min(positions), max(positions)
        span = max(1.6, (hi - lo) * 1.36)
        lo = (lo + hi - span) / 2
        hi = lo + span
        ymin, ymax = 2 * (reference - hi), 2 * (reference - lo)

        def x(log_au):
            return left + (log_au - lo) / span * (right - left)

        def y(log_flux):
            return bottom - (log_flux - ymin) / (ymax - ymin) * (bottom - top)

        for pos, color, label in _ticks(lo, hi, right - left, 4 * line):
            self.create_line(x(pos), top, x(pos), bottom, fill=color)
            if label:
                self.create_text(x(pos), height - line * 2.2, text=label, font=font, fill=TEXT)
        for pos, color, label in _ticks(ymin, ymax, bottom - top, 2 * line):
            self.create_line(left, y(pos), right, y(pos), fill=color)
            if label:
                self.create_text(left - 6, y(pos), text=label + "×", font=font, anchor="e", fill=TEXT)
        self.create_rectangle(left, top, right, bottom, outline="#829db5")
        self.create_text((left+right)/2, height-line, text="Distance (AU)", fill=TEXT, font=font)
        self.create_text(line*.8, (top+bottom)/2, text="Flux relative to Earth", angle=90, fill=TEXT, font=font)
        self.create_line(left, y(0), right, y(0), fill=AMBER, width=2, dash=(7, 5))
        self.create_line(left, top, right, bottom, fill=CYAN, width=max(2, pixels(self, 3)))

        if show_planets:
            # Keep the tick even where the neighbouring name would overlap.
            previous = 0
            for name, au in self.planets.items():
                px = x(math.log10(au))
                self.create_line(px, bottom, px, bottom+6, fill="#99bddb", width=2)
                half = font.measure(name) / 2
                if px-half > previous and px+half < width:
                    self.create_text(px, bottom+7, text=name, font=font, fill="#bad5ee", anchor="n")
                    previous = px + half + 6

        def mark(position, color, caption, above):
            px, py = x(position), y(2 * (reference-position))
            radius = max(4, pixels(self, 5))
            self.create_oval(px-radius, py-radius, px+radius, py+radius,
                             fill=BACKGROUND, outline=color, width=3)
            half = label_font.measure(caption) / 2 + 5
            cx = max(left + half, min(right - half, px))
            cy = py + (-1 if above else 1) * line * 1.3
            cy = min(bottom-line, max(top+line*.6, cy))
            self.create_rectangle(cx-half, cy-line*.65, cx+half, cy+line*.65,
                                  fill=BACKGROUND, outline=color)
            self.create_text(cx, cy, text=caption, font=label_font, fill=TEXT)

        if math.isclose(distance, equivalent, rel_tol=1e-10, abs_tol=0):
            mark(reference, AMBER, f"{equivalent:.4g} AU · 1×", True)
        else:
            mark(reference, AMBER, f"{equivalent:.4g} AU · 1×", reference < selected)
            ratio = f"{relative:.4g}".replace("E", "e")
            mark(selected, CYAN, f"{distance:.4g} AU · {ratio}×", selected < reference)
