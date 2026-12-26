"""Interactive spectral bands and linear constant-power emission plots."""
import math
import tkinter as tk
from decimal import Decimal

from ..core.formatting import format_number, format_si_quantity
from ..core.spectrum import WAVELENGTH_BANDS_NM
from ..ui import theme
from ..ui.appearance import app_font, pixels
from .photons import spectrum_name

VIEWS = ("Photons vs. time", "Flux vs. wavelength", "Flux vs. power")
LABELS = ("Gamma", "X-ray", "UV", "Visible", "IR", "Microwave", "Radio")
COLORS = (("#cbb2ff", "#4a2680"), ("#acbaff", "#080882"), ("#d5a5ff", "#602e88"),
          ("#5500c9", "#3433ff", "#00baff", "#00ffae", "#6eff00", "#f7ff00", "#ff8c00", "#ff2600", "#a50000"),
          ("#ff8673", "#711432"), ("#ecba80", "#654133"), ("#bfca8a", "#425647"))
NAMES = [name for _, name in WAVELENGTH_BANDS_NM]


def limits(index, wavelength):
    """Finite drawing bounds in metres, extending the open-ended outer bands as needed."""
    def metres(i):
        return float(Decimal(str(WAVELENGTH_BANDS_NM[i][0])) / 10**9)

    low = metres(index - 1) if index else min(1e-15, wavelength)
    high = metres(index) if index < 6 else max(1e4, wavelength)
    return low, high


def interpolate(index, low, high, fraction):
    if fraction <= 0:
        return low
    if fraction >= 1:
        return high if index == 6 else math.nextafter(high, low)
    if index == 3:
        return low + fraction * (high - low)
    return low * (high / low) ** fraction


def gradient(canvas, left, top, right, bottom, colors, steps):
    rgb = [bytes.fromhex(color[1:]) for color in colors]
    for i in range(steps):
        position = i / steps * (len(rgb) - 1)
        j = int(position)
        color = bytes(round(a + (b - a) * (position - j)) for a, b in zip(rgb[j], rgb[j + 1]))
        canvas.create_rectangle(left + (right-left)*i/steps, top, left + (right-left)*(i+1)/steps,
                                bottom, fill="#" + color.hex(), outline="")


class PhotonPlot(tk.Canvas):
    def __init__(self, parent, select):
        super().__init__(parent, width=1, height=pixels(parent, 400), highlightthickness=0, cursor="hand2")
        self.select = select
        self.data = self.drag = None
        self.bind("<Configure>", self.draw)
        self.bind("<<AstroScaleChanged>>", self.resize)
        self.bind("<Button-1>", self.press)
        self.bind("<B1-Motion>", self.move)
        self.bind("<ButtonRelease-1>", self.release)
        theme.on_change(self, self.resize)

    def resize(self, event=None):
        self.configure(background=theme.colors.panel)
        self.draw()

    def clear(self):
        self.data = self.drag = None
        self.delete("all")

    def show_spectrum(self, wavelength):
        self.data = (wavelength,)
        self.configure(cursor="hand2")
        self.draw()

    def show_flux(self, view, wavelength, power, duration, flux):
        self.data = (view, wavelength, power, duration, flux)
        self.configure(cursor="")
        self.draw()

    def draw(self, event=None):
        self.delete("all")
        self.w, self.h = self.winfo_width(), self.winfo_height()
        if not self.data or self.w < 100 or self.h < 100:
            return
        self.pad = pixels(self, 12)
        if len(self.data) == 1:
            self.spectrum(*self.data)
        else:
            self.flux(*self.data)

    def label(self, x, y, text, size=11, anchor="center", color=None, **options):
        self.create_text(x, y, text=text, anchor=anchor, fill=color or theme.colors.ink,
                         font=app_font(self, size), **options)

    def spectrum(self, wavelength):
        w, h, p = self.w, self.h, self.pad
        region = spectrum_name(wavelength)
        index = NAMES.index(region)
        low, high = limits(index, wavelength)
        self.bounds = index, low, high
        visible = index == 3
        self.create_oval(p, .07*h-p/2, 2*p, .07*h+p/2, fill="#64efbb" if visible else COLORS[index][0],
                         outline=theme.colors.edge)
        self.label(2.6*p, .07*h, region, 16, "w")
        caption = f"{wavelength*1e9:.6g} nm" if index in (1, 2, 3) else format_si_quantity(wavelength, "m")
        self.label(w-p, .07*h, caption, 14, "e")
        self.band_width = (w - 2*p) / 7
        for i, caption in enumerate(LABELS):
            x = p + i*self.band_width
            if self.band_width < pixels(self, 90):
                caption = ("γ", "X-ray", "UV", "Vis", "IR", "MW", "Radio")[i]
            self.label(x+self.band_width/2, .19*h, caption, 10)
            gradient(self, x, .24*h, x+self.band_width, .315*h, COLORS[i], 20 if i == 3 else 1)
            self.create_rectangle(x, .24*h, x+self.band_width, .315*h, outline=theme.colors.edge)
        x = p + index*self.band_width
        self.create_rectangle(x, .24*h, x+self.band_width, .315*h, outline=theme.colors.link, width=3)
        for start, end in ((x, p), (x+self.band_width, w-p)):
            self.create_line(start, .315*h, end, .48*h, fill=theme.colors.muted)
        gradient(self, p, .48*h, w-p, .75*h, COLORS[index], 160)
        self.create_rectangle(p, .48*h, w-p, .75*h, outline=theme.colors.muted)
        if visible:
            fraction = (wavelength - low) / (high - low)
        else:
            fraction = math.log(wavelength / low) / math.log(high / low)
        cursor = p + fraction*(w-2*p)
        self.create_line(cursor, .48*h, cursor, .75*h, width=4, fill="#202738")
        self.create_line(cursor, .48*h, cursor, .75*h, width=2, fill="white")
        self.create_polygon(cursor-p*.6, .48*h-p, cursor+p*.6, .48*h-p, cursor, .48*h, fill=theme.colors.ink)
        scale, unit = ((1e9, "nm") if index in (1, 2, 3) else (1e6, "µm") if index == 4
                       else (1e3, "mm") if index == 5 else (1, "m"))
        steps = 6 if visible else 3
        for i in range(steps+1):
            t = i / steps
            value = interpolate(index, low, high, t) * scale
            x = p + t*(w-2*p)
            self.create_line(x, .75*h, x, .77*h, fill=theme.colors.ink)
            self.label(x, .80*h, f"{value:.5g}", 10, "w" if not i else "e" if i == steps else "center")
        self.label(w/2, .87*h, f"Wavelength ({unit})" + ("" if visible else " · logarithmic scale"))
        note = ("Drag the marker to explore the visible spectrum." if visible else
                f"{region} · Illustrative colours outside the visible spectrum.")
        self.label(w/2, .955*h, note, 10, color=theme.colors.muted, width=w-p, justify="center")

    def press(self, event):
        if not self.data or len(self.data) != 1:
            return
        if .14*self.h <= event.y <= .33*self.h:
            index = int((event.x - self.pad) // self.band_width)
            if 0 <= index < 7:
                self.select(interpolate(index, *limits(index, 500e-9), .5))
        elif .43*self.h <= event.y <= .79*self.h:
            self.drag = self.bounds
            self.move(event)

    def move(self, event):
        if self.drag:
            self.select(interpolate(*self.drag, (event.x-self.pad)/(self.w-2*self.pad)))

    def release(self, event):
        self.drag = None

    def flux(self, view, wavelength, power, duration, flux):
        w, h, p = self.w, self.h, self.pad
        c = theme.colors
        xname, xmax, unit, note = {
            VIEWS[0]: ("Time", duration, "s", "At constant power, doubling the exposure doubles the photon count."),
            VIEWS[1]: ("Wavelength", wavelength, "m", "At constant power, longer wavelengths give more photons per second."),
            VIEWS[2]: ("Power", power, "W", "At fixed wavelength, doubling optical power doubles photon flux."),
        }[view]
        count = view == VIEWS[0]
        ymax = flux.count if count else flux.rate
        yname = "Photons" if count else "Photons/s"
        left, right, top, bottom = 6*p, w-2*p, .11*h, .78*h
        self.create_rectangle(left, top, right, bottom, fill=c.page, outline=c.edge)
        for axis, maximum, title, suffix in (("x", xmax, xname, unit), ("y", ymax, yname, "")):
            number = Decimal(str(maximum))
            exponent = number.adjusted()
            if -1 <= exponent <= 2:
                exponent = 0
            factor = " × 10" + str(exponent).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")) if exponent else ""
            for i in range(6):
                label = f"{float(number.scaleb(-exponent))*i/5:.3g}"
                if axis == "x":
                    x = left + (right-left)*i/5
                    self.create_line(x, top, x, bottom, fill=c.edge)
                    self.label(x, bottom+p*1.35, label, 10)
                else:
                    y = bottom - (bottom-top)*i/5
                    self.create_line(left, y, right, y, fill=c.edge)
                    self.label(left-p*.5, y, label, 10, "e")
            if axis == "x":
                self.label((left+right)/2, .88*h, f"{title} ({suffix}){factor}")
            else:
                self.label(p, (top+bottom)/2, title+factor, angle=90)
        self.create_line(left, bottom, right, top, width=2, fill=c.before)
        self.create_oval(right-5, top-5, right+5, top+5, fill=c.before, outline="")
        self.label(right, top-1.6*p, format_number(ymax, precision=5), 11, "e")
        self.label(w/2, .958*h, note, 10, color=c.muted, width=w-p, justify="center")
