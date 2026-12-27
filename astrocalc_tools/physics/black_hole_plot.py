"""Static Schwarzschild geometry and interactive logarithmic distances."""
import math
import tkinter as tk

from ..core.formatting import format_number
from .black_hole_units import display_unit, distance, metric_equivalent
from ..ui import theme
from ..ui.palette import LIGHT as LIGHT_THEME
from ..ui.appearance import app_font, pixels
from ..ui.scrolling import bind_plot_zoom

NAMES = ("Event horizon", "Photon sphere", "ISCO", "Tidal threshold")
DARK = ("#4ae4f9", "#ffcb35", "#c5a6ff", "#ff8884")
LIGHT = ("#00677e", "#8a5300", "#613aad", "#ad2524")


def colors():
    return LIGHT if theme.colors == LIGHT_THEME else DARK


def axis_ticks(low, high, slots):
    """Use round distances on close-up views and powers of ten across decades."""
    width = high-low
    if .0001 <= width < 1 and -5 <= low and high <= 6:
        first, last = 10**low, 10**high
        step = (last-first)/slots
        order = 10**math.floor(math.log10(step))
        interval = next(n*order for n in (1, 2, 2.5, 5, 10) if n*order >= step)
        previous = -math.inf
        for k in range(math.ceil(first/interval), math.floor(last/interval)+1):
            value = k*interval
            position = math.log10(value)
            if position-previous >= .69*width/slots:
                yield position, format_number(value, precision=8)
                previous = position
        return
    step = max(1, width/slots) if width >= 2 else width/slots
    decade = 10**math.floor(math.log10(step))
    step = next(v*decade for v in (1, 2, 2.5, 5, 10) if v*decade >= step)
    for k in range(math.ceil(low/step), math.floor(high/step)+1):
        power = k*step
        if -3 <= power < 6:
            tick = format_number(10**power, precision=8 if width < .01 else 6 if power % 1 == 0 else 4)
        else:
            tick = f"10^{power:.8g}"
        yield power, tick


class RadiusPlot(tk.Canvas):
    def __init__(self, parent, select, adjust):
        super().__init__(parent, width=1, height=pixels(parent, 253), highlightthickness=0)
        self.select, self.adjust = select, adjust
        self.radii = ()
        self.drag = None
        self.zoomed = False
        self.points = []
        self.bind("<Configure>", self.draw)
        self.bind("<<AstroScaleChanged>>", self.resize)
        self.bind("<Button-1>", self.press)
        self.bind("<B1-Motion>", self.move)
        self.bind("<ButtonRelease-1>", self.release)
        self.bind("<Double-Button-1>", self.reset)
        self.bind("<Motion>", self.hover)
        bind_plot_zoom(self, self.zoom)
        theme.on_change(self, self.draw)

    def resize(self, event):
        self.configure(height=pixels(self, 322 if len(self.radii)==4 else 240))
        self.draw()

    def show(self, radii, selected, geometry, fit):
        expanded = len(radii) != len(self.radii)
        self.radii, self.selected, self.geometry = radii, selected, geometry
        if expanded:
            self.resize(None)
        if fit:
            self.fit()
        self.draw()

    def fit(self):
        self.zoomed = False
        low, high = map(math.log10, (min(self.radii), max(self.radii)))
        margin = max(.07, (high-low) * .06)
        if high-low > 1:
            self.low, self.high = math.floor(low-margin*.2), math.ceil(high+margin*.2)
        else:
            self.low, self.high = low-margin, high+margin

    def reset(self, event):
        self.drag = None
        self.fit()
        self.draw()

    def zoom(self, factor, x, y):
        if self.geometry or self.drag or not self.points:
            return
        fraction = min(1, max(0, (x-self.left)/self.span))
        width = self.high-self.low
        new = max(.0001, min(600, width/factor))
        self.low = min(300-new, max(-300, self.low + fraction*(width-new)))
        self.high = self.low+new
        self.zoomed = True
        self.draw()

    def hit(self, event):
        return next((i for i, (x, y) in enumerate(self.points)
                     if abs(y-event.y) < pixels(self, 16) and abs(x-event.x) < pixels(self, 15)), None)

    def hover(self, event):
        self.configure(cursor="hand2" if self.hit(event) is not None else "")

    def press(self, event):
        index = self.hit(event)
        if index is None:
            return
        self.drag = index, event.x, 1
        self.select(index)

    def move(self, event):
        if self.drag is None:
            return
        index, previous, _ = self.drag
        divisor = 1000 if event.state & 5 == 5 else 100 if event.state & 1 else 1
        self.drag = index, event.x, divisor
        delta = (event.x-previous) * (self.high-self.low) / self.span / divisor
        position = math.log10(self.radii[index]) + delta
        if delta:
            self.adjust(index, 10**max(-300, self.low, min(300, self.high, position)))
        self.draw()

    def release(self, event):
        if self.drag:
            self.drag = None
            if not self.zoomed:
                self.fit()
            self.draw()

    def text(self, x, y, label, size=11, color=None, anchor="center", bold=False):
        self.create_text(x, y, text=label, anchor=anchor, fill=color or theme.colors.ink,
                         font=app_font(self, size, "bold" if bold else "normal"))

    def draw(self, event=None):
        self.delete("all")
        self.points = []
        self.configure(background=theme.colors.panel)
        w, h = self.winfo_width(), self.winfo_height()
        if not self.radii or w < 100 or h < 80:
            return
        if self.geometry:
            self.rings(w, h)
        else:
            self.bars(w, h)

    def rings(self, w, h):
        p = pixels(self, 10)
        cx, cy = .26*w, .48*h
        radius = min(.226*w, .42*h)
        for x in range(p, int(.5*w), 3*p):
            self.create_line(x, 0, x, .93*h, fill=theme.colors.edge, stipple="gray50")
        for y in range(p, int(.93*h), 3*p):
            self.create_line(0, y, .5*w, y, fill=theme.colors.edge, stipple="gray50")
        for i in (2, 1, 0):
            r = radius * (1, 1.5, 3)[i]/3
            color = colors()[i]
            if i:
                # Native Tk dashed ovals appear dotted on Windows.
                step = 9 if i == 2 else 18
                for angle in range(0, 360, step):
                    self.create_arc(cx-r, cy-r, cx+r, cy+r, outline=color, width=2,
                                    start=angle, extent=step*.64, style="arc")
            else:
                self.create_oval(cx-r, cy-r, cx+r, cy+r, outline=color, width=2, fill="black")
            y = h*(.09+.29*i)
            self.text(w*.53, y, NAMES[i], 12, anchor="w", bold=True)
            self.text(w*.53, y+2.1*p, distance(self.radii[i]), 12, color, "w")
            self.text(w*.53, y+4*p, metric_equivalent(self.radii[i]), 10, theme.colors.muted, "w")
        self.text(w/2, h-p, "ISCO = Innermost stable circular orbit", 10, theme.colors.muted)

    def bars(self, w, h):
        p = pixels(self, 10)
        size = 10 if w < pixels(self, 550) else 12
        font = app_font(self, size, "bold")
        labels = [distance(r) for r in self.radii]
        self.left = max(map(font.measure, NAMES))+2*p
        # A changing unit or digit count must not move the axis under the pointer.
        if self.drag is None:
            self.axis_scale, self.axis_unit = display_unit(self.radii[0])
            label_width = max(font.measure("999.999 light-days"), max(map(font.measure, labels)))
            self.span = max(1, w-self.left-label_width-2*p)
        baseline = h-5.8*p
        width = self.high-self.low
        def pos(log_m):
            return self.left+(log_m-self.low)*self.span/width

        exponent = math.log10(self.axis_scale)
        # Tick positions are logarithms in metres. Use ordinary distances for narrow views.
        slots = max(2, int(self.span/((10 if width < .01 else 7)*p)))
        for power, tick in axis_ticks(self.low-exponent, self.high-exponent, slots):
            x = pos(power+exponent)
            self.create_line(x, p, x, baseline+.5*p, fill=theme.colors.edge, dash=(3, 3))
            self.text(x, baseline+1.6*p, tick, 10)
        self.create_line(self.left, baseline, self.left+self.span, baseline, fill=theme.colors.muted)
        caption = f"Distance from centre ({self.axis_unit}) · logarithmic scale"
        if self.drag and self.drag[2] > 1:
            caption = f"Precision ×{self.drag[2]}   ·   Release Shift for normal speed"
        elif self.zoomed:
            caption = "Double-click to fit all radii"
        self.text(w/2, h-1.3*p, caption, 10, theme.colors.muted)
        for i, radius in enumerate(self.radii):
            x = pos(math.log10(radius))
            y = (i+.5)*baseline/len(self.radii)
            self.points.append((x, y))
            color = colors()[i]
            self.text(1, y, NAMES[i], size, color if self.selected == i else None, "w", True)
            secondary = metric_equivalent(radius)
            self.text(w-2, y-p if secondary else y, labels[i], size, color, "e", True)
            if secondary:
                self.text(w-2, y+p, secondary, size-1, theme.colors.muted, "e")
            if x < self.left or x > self.left+self.span:
                self.text(self.left if x < self.left else self.left+self.span, y,
                          "◀" if x < self.left else "▶", 11, color)
                continue
            self.create_line(self.left, y, x, y, fill=color, width=3)
            if i == self.selected:
                self.create_oval(x-1.4*p,y-1.4*p,x+1.4*p,y+1.4*p,outline=color,width=2)
            self.create_oval(x-p,y-p,x+p,y+p,fill=color,outline=theme.colors.ink)
            for offset in (-.3, 0, .3):
                self.create_line(x+p*offset,y-.4*p,x+p*offset,y+.4*p,fill=theme.colors.panel)
