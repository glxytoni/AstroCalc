"""Energy vs. speed, with a shared vertical scale for both predictions."""

import math
import tkinter as tk

from ..core.constants import LIGHT_SPEED_M_S
from ..core.formatting import SI_PREFIXES, format_number
from ..ui.appearance import app_font, pixels
from ..ui.plots import bind_plot_resize, plot_height
from .kinetic import energy_factors, energy_label


SKY, GRID, INK = "#091421", "#2a4057", "#dfedfc"
CYAN, AMBER = "#47e9fb", "#ffcb51"


def _energy_axis(reading, logarithmic):
    """Scale in multiples of mc², so the geometry is independent of mass."""
    log_rest = math.log10(reading.mass_kg) + 2 * math.log10(LIGHT_SPEED_M_S)
    exponent = 3 * math.floor(log_rest / 3)
    unit = SI_PREFIXES[exponent] + "J" if exponent in SI_PREFIXES else f"1e{exponent} J"
    rest = 10 ** (log_rest - exponent)
    rel, classical = energy_factors(reading.beta)
    peak = max(2.1, 1.18 * rel) * rest
    if logarithmic:
        floor = min(0.001, classical) if classical else 0.001
        low = math.floor(math.log10(floor) + math.log10(rest) - .3)
        high = math.ceil(math.log10(peak))
        step = max(1, math.ceil((high - low) / 6))
        ticks = [(n, f"1e{n}" if abs(n) > 3 else f"{10.0**n:g}") for n in range(low, high+1, step)]

        def height(factor):
            return (math.log10(factor * rest) - low) / (high - low) if factor else -1
    else:
        power = 10 ** math.floor(math.log10(peak / 5))
        step = next(n * power for n in (1, 2, 2.5, 4, 5, 8, 10) if n * power >= peak / 5)
        ticks = [(i * step, f"{i * step:g}") for i in range(6)]
        low, high = 0, 5 * step

        def height(factor):
            return factor * rest / high

    return unit, [((n-low)/(high-low), label) for n, label in ticks], height


def _speed_axis(beta, precision, width, font):
    if not precision:
        return beta, lambda t: t, [(i / 5, f"{i / 5:.1f}") for i in range(6)]
    # Equal steps here reduce the remaining gap to c by a factor of ten.
    current = -math.log1p(-beta) / math.log(10)
    end = max(2, current + .65)
    stride = max(1, math.ceil(end * (font.measure("1−10⁻¹⁰") + 12) / width))
    ticks = [(0, "0")]
    for n in range(stride, int(end)+1, stride):
        label = "0." + "9"*n if n < 5 else "1−" + format_number(10**-n).replace("1 × ", "")
        ticks.append((n / end, label))
    return current / end, lambda t: min(math.nextafter(1., 0.), -math.expm1(-t*end*math.log(10))), ticks


class KineticPlot(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, width=1, height=pixels(parent, 480), highlightthickness=0, bg=SKY)
        self.reading = None
        self.logarithmic = self.precision = False
        bind_plot_resize(self, self.draw, height=lambda w: plot_height(self, w, .74, 390, 568), delay=16)

    def draw(self):
        r = self.reading
        w, h = self.winfo_width(), self.winfo_height()
        if r is None or min(w, h) < 140:
            return
        self.delete("all")
        font, bold = app_font(self, 11), app_font(self, 11, "bold")
        line = font.metrics("linespace")
        unit, yticks, height = _energy_axis(r, self.logarithmic)
        left = 2*line + max(font.measure(t) for _, t in yticks)
        right = w - (2*line if self.precision else line)
        top, bottom = 3.5*line, h - 3.4*line
        width, depth = right - left, bottom - top
        if width < 6*line or depth < 4*line:
            return
        cursor, speed, xticks = _speed_axis(r.beta, self.precision, width, font)

        def label(x, y, text, color=INK, anchor="center", **options):
            self.create_text(x, y, text=text, fill=color, anchor=anchor, font=options.pop("font", font), **options)

        def xy(t, value):
            return left + t * width, bottom - depth * max(0, min(1, value))

        # Always sample the exact selection. Stop the curves at the plot boundaries.
        samples = max(180, int(width / 2))
        points = {i / samples for i in range(samples)} | {cursor, math.nextafter(1., 0.)}
        if self.logarithmic:
            # Resolve the steep region at small speeds even before the first full pixel.
            points.update(10**(-i/4) for i in range(1, 4*max(8, int(-math.log10(r.beta or 1))+3)))
        curves = [[], []]
        for t in sorted(points):
            beta = r.beta if t == cursor else speed(t)
            for curve, factor in zip(curves, energy_factors(beta)):
                y = height(factor)
                if y >= 0 and (not curve or curve[-1][1] > top):
                    curve.append(xy(t, y))
        fill = curves[0] + [(right, curves[0][-1][1])] + curves[1][::-1]
        self.create_polygon(fill, fill="#0b3440", outline="")
        for fraction, text in yticks:
            _, y = xy(0, fraction)
            self.create_line(left, y, right, y, fill=GRID)
            label(left-8, y, text, anchor="e")
        for t, text in xticks:
            x = left + t * width
            self.create_line(x, top, x, bottom, fill=GRID)
            label(min(x, w-font.measure(text)/2-3), bottom+line, text)
        self.create_rectangle(left, top, right, bottom, outline="#8098ae")
        label(line*.75, (top+bottom)/2, f"Kinetic energy ({unit})", angle=90)
        axis = "Velocity (fraction of c)" if not self.precision else "Velocity (fraction of c) · log spacing near c"
        label((left+right)/2, h-line, axis)
        x = left + cursor * width
        self.create_line(x, top, x, bottom, fill="#d0dfed", dash=(5, 5))
        for curve, color in zip(curves, (CYAN, AMBER)):
            self.create_line(curve, width=max(2, pixels(self, 3)), fill=color)
        # Keep the legend outside the data region even in log view.
        start = left
        for color, name in ((CYAN, "Relativistic"), (AMBER, "Classical")):
            self.create_line(start, line, start+line*1.35, line, fill=color, width=3)
            label(start+line*1.7, line, name, color, "w")
            start += line*2.7 + font.measure(name)
        speed_text = format_number(r.beta, precision=6) if r.beta < .999 else str(r.beta)
        text = f"{r.beta:.2f}c" if round(r.beta, 2) == r.beta else speed_text + "c"
        if self.logarithmic and r.beta == 0:
            text = "0 J is off the log scale"
        half = bold.measure(text) / 2
        label(max(left+half, min(x, right-half)), top-line, text, font=bold)
        if self.logarithmic and r.beta == 0:
            return
        factors = energy_factors(r.beta)
        ys = [xy(cursor, height(k))[1] for k in factors]
        radius = max(4, pixels(self, 5))
        side = 1 if cursor < .5 else -1
        # Separate captions vertically when the two predictions coincide.
        y1 = max(top+line*.7, min(ys[0]-line, bottom-2.1*line))
        y2 = min(bottom-line*.7, max(ys[1]-line, y1+1.35*line))
        for y, ty, value, color in zip(ys, (y1, y2), (r.energy, r.classical), (CYAN, AMBER)):
            self.create_oval(x-radius, y-radius, x+radius, y+radius, fill=color, outline=SKY)
            caption = energy_label(value)
            start = x + side*line*.75
            end = start + side*bold.measure(caption)
            self.create_rectangle(start-2*side, ty-line*.57, end+2*side, ty+line*.57, fill=SKY, outline="")
            label(start, ty, caption, color, "w" if side == 1 else "e", font=bold)
