"""Forward and inverse energy plots for one massive particle."""

import math
import tkinter as tk

from ..ui.appearance import app_font, pixels
from ..ui.plots import bind_plot_resize, plot_height
from .mass_energy import ENERGY_EV


BLUE, AMBER, CYAN = "#2699ff", "#ffbf45", "#54deed"
SKY, GRID, INK = "#091421", "#36506b", "#dfedfc"


def energy_scale(ev):
    return next((unit for unit in reversed(ENERGY_EV) if ev >= ENERGY_EV[unit]), "eV")


def particle_label(ev):
    unit = energy_scale(ev)
    scaled = ev / ENERGY_EV[unit]
    value = f"{scaled:.2f}" if .01 <= scaled < 1000 else f"{scaled:.5g}"
    return f"{value} {unit}"


def _linear_scale(rest, gamma):
    """Cover both the low energy region and the marker, using four round steps."""
    target = rest * max(3, 1.15 * gamma) / 4
    power = 10. ** math.floor(math.log10(target))
    step = next(s * power for s in (1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10) if s*power >= target)
    return 4 * step / rest, [f"{i*step:.5g}" for i in range(5)]


def velocity_label(beta):
    if beta == 0:
        return "0 c"
    if 0.0001 <= beta < .99995:
        return f"{beta:.4f} c"
    value = f"{beta:.12g}"
    return "< 1 c" if value == "1" else value + " c"


class ParticlePlot(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, width=1, height=pixels(parent, 326), highlightthickness=0, bg=SKY)
        self.data = None
        self.reverse = self.log = False
        bind_plot_resize(self, self.draw, height=lambda w: plot_height(self, w, .46, 300, 360), delay=16)

    def draw(self):
        w, h = self.winfo_width(), self.winfo_height()
        if self.data is None or min(w, h) < 120:
            return
        self.delete("all")
        self.font = app_font(self, 11)
        self.line = line = self.font.metrics("linespace")
        self.left, self.right = 5*line, w-2*line
        self.top, self.bottom = line, h - 3.2*line
        self.width, self.depth = self.right-self.left, self.bottom-self.top
        if self.width < 5*line:
            return
        self.unit = energy_scale(self.data["total"])
        self.rest = self.data["rest"] / ENERGY_EV[self.unit]
        if self.reverse:
            self._inverse()
        else:
            self._forward()

    def _text(self, x, y, text, color=INK, anchor="center", **options):
        self.create_text(x, y, text=text, fill=color, anchor=anchor, font=self.font, **options)

    def _axes(self, xticks, yticks, xlabel, ylabel):
        for x, label in xticks:
            self.create_line(x, self.top, x, self.bottom, fill=GRID)
            self._text(x, self.bottom+self.line, label)
        for y, label in yticks:
            self.create_line(self.left, y, self.right, y, fill=GRID)
            self._text(self.left-6, y, label, anchor="e")
        self.create_rectangle(self.left, self.top, self.right, self.bottom, outline="#8098ae")
        self._text((self.left+self.right)/2, self.bottom+2.35*self.line, xlabel)
        self._text(self.line*.75, (self.top+self.bottom)/2, ylabel, angle=90)

    def _marker(self, x, y, caption, color):
        r = pixels(self, 5)
        self.create_oval(x-r, y-r, x+r, y+r, fill=color, outline=SKY)
        side = 1 if x < (self.left+self.right)/2 else -1
        start = x + side*self.line
        end = start + side*(self.font.measure(caption)+10)
        ty = max(self.top+self.line, y-self.line)
        self.create_rectangle(start, ty-.7*self.line, end, ty+.7*self.line, fill=SKY, outline=color)
        self._text((start+end)/2, ty, caption, color)

    def _forward(self):
        # Plot the total as a boundary above the constant rest-energy layer.
        beta, gamma = self.data["beta"], self.data["gamma"]
        cap, labels = _linear_scale(self.rest, gamma)
        rest_y = self.bottom - self.depth/cap
        x = self.left + self.width*beta
        y = self.bottom - self.depth*(gamma/cap)
        self.create_rectangle(self.left, rest_y, self.right, self.bottom, fill="#10396e", outline="")
        # Parameterize by rapidity to sample both the flat and steep parts.
        curve = []
        a_max = math.acosh(cap)
        for i in range(241):
            a = a_max*i/240
            curve.append((self.left + self.width*math.tanh(a), self.bottom-self.depth*(math.cosh(a)/cap)))
        self.create_polygon(curve + [(self.right, self.top), (self.right, rest_y)], fill="#503c1e", outline="")
        xticks = [(self.left+self.width*i/5, f"{i/5:.1f}") for i in range(6)]
        yticks = [(self.bottom-self.depth*i/4, text) for i, text in enumerate(labels)]
        self._axes(xticks, yticks, "Velocity (fraction of c)", f"Energy ({self.unit})")
        self.create_line(self.left, rest_y, self.right, rest_y, fill=BLUE, width=2)
        self.create_line(curve, fill=AMBER, width=2)
        self.create_line(x, self.top, x, self.bottom, fill=INK, dash=(5, 5))
        r = pixels(self, 4)
        self.create_oval(x-r, rest_y-r, x+r, rest_y+r, fill=BLUE, outline=SKY)
        self._marker(x, y, particle_label(self.data["total"]), AMBER)

    def _inverse(self):
        # γ = E/E₀. Below E₀ there is no real speed for this particle.
        gamma = self.data["gamma"]
        cap, labels = _linear_scale(self.rest, gamma)
        if self.log:
            low = math.floor(math.log10(self.rest) - .2)
            high = math.ceil(math.log10(self.rest*cap))

            def x(g):
                return self.left + self.width*((math.log10(g*self.rest)-low)/(high-low))

            step = max(1, math.ceil((high-low)/5))
            xticks = [(x(10.**n/self.rest), f"{10.**n:.4g}") for n in range(low, high+1, step)]
            cap = 10.**high / self.rest
        else:
            def x(g):
                return self.left + self.width*(g/cap)

            xticks = [(self.left+self.width*i/4, text) for i, text in enumerate(labels)]
        threshold = x(1)
        self.create_rectangle(self.left, self.top, threshold, self.bottom, fill="#3c2935", outline="")
        yticks = [(self.bottom-self.depth*i/5, f"{i/5:.1f}") for i in range(6)]
        title = f"Total energy ({self.unit})" + (" · log scale" if self.log else "")
        self._axes(xticks, yticks, title, "Velocity (fraction of c)")
        self.create_line(threshold, self.top, threshold, self.bottom, fill="#f3a476", dash=(4, 4))
        if threshold-self.left > 1.6*self.line:
            self._text((threshold+self.left)/2, (self.bottom+self.top)/2, "Below rest energy",
                       "#ffc69d", angle=90)
        self.create_line(self.left, self.top, self.right, self.top, dash=(6, 5), fill=INK)
        self._text(self.left+5, self.top+.7*self.line, "c", anchor="w")
        curve = []
        a_max = math.acosh(cap)
        for i in range(301):
            a = a_max * (i/300)**2
            curve.append((x(math.cosh(a)), self.bottom-self.depth*math.tanh(a)))
        self.create_line(curve, fill=CYAN, width=2)
        px, py = x(gamma), self.bottom-self.depth*self.data["beta"]
        self.create_line(self.left, py, px, py, px, self.bottom, dash=(5, 5), fill=INK)
        self._marker(px, py, velocity_label(self.data["beta"]), CYAN)
