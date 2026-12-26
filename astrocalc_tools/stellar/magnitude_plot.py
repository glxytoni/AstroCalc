"""Shared-exposure stellar brightness preview for the magnitude calculator."""

from functools import lru_cache
import math
import tkinter as tk

import numpy as np

from ..ui.appearance import app_font, pixels
from ..ui.plots import bind_plot_resize, plot_height
from .photometry import NAKED_EYE_MAG


_SKY = "#091421"
_TEXT = "#e5f2ff"
_ABSOLUTE = "#66e2d5"
_APPARENT = "#6cc6ff"
_STOPS_PER_MAG = 0.4 * math.log2(10)


def _peak(magnitude, reference, ev, *, eye=False):
    """Relative linear intensity before display clipping."""
    offset = ev + (reference - magnitude) * _STOPS_PER_MAG
    if eye:
        # A peak of 2**-6.5 is just visible against this canvas's sky.
        # Fade out over the next magnitude and compress very bright halos.
        fade = max(0.0, min(1.0, 1 + offset / _STOPS_PER_MAG))
        stops = offset - 6.5
        if stops > 9:
            stops = 9 + math.log2(1 + min(stops - 9, 40))
        return fade * 2.0 ** max(-40, stops)
    stops = 5.5 + offset
    return 2.0 ** max(-40, min(40, stops))


@lru_cache(maxsize=3)
def _profile(radius):
    """Sample one illustrative point-spread function for both stars."""
    axis = np.arange(-radius, radius + 1, dtype=np.float32) * (100 / radius)
    x, y = axis[None, :], axis[:, None]
    r = np.hypot(x, y)
    core = np.exp(-0.5 * (r / 1.65)**2)
    halo = 0.058 / (1 + (r / 6)**2.5) + 0.0016 * np.exp(-r / 28)
    spikes = np.exp(-r / 19) * (np.exp(-np.minimum(abs(x), abs(y))**2 / 1.6)
                                + 0.22 * np.exp(-(abs(x) - abs(y))**2 / 2))
    falloff = np.clip(1 - (r / 100)**4, 0, 1)**2
    return (core + halo + 0.022 * spikes) * falloff


_TINT = np.array([0.16, 0.45, 1.0], dtype=np.float32)
_LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def _linear_tint(color):
    """Match the default luminance before clipping, independent of chromaticity."""
    rgb = np.array(list(bytes.fromhex(color[1:])), dtype=np.float32) / 255
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055)**2.4)
    return linear * ((_TINT @ _LUMA) / (linear @ _LUMA))


def _star_image(radius, peak, tint=_TINT):
    """Add the light to the sky in linear RGB, clip, then encode for an sRGB display."""
    sky = np.array([9, 20, 33], dtype=np.float32) / 255
    sky = np.where(sky <= 0.04045, sky / 12.92, ((sky + 0.055) / 1.055)**2.4)
    light = _profile(radius) * peak
    rgb = np.minimum(1, sky + light[:, :, None] * tint)
    encoded = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * rgb**(1 / 2.4) - 0.055)
    side = radius * 2 + 1
    return f"P6\n{side} {side}\n255\n".encode() + np.rint(encoded * 255).astype(np.uint8).tobytes()


def _ticks(low, high, capacity):
    """Use whole magnitude steps and leave space on both sides of the markers."""
    span = max(high - low, 6)
    raw = span / max(1, capacity - 3)
    power = 10 ** max(0, math.floor(math.log10(raw)))
    step = next(n * power for n in (1, 2, 5, 10) if n * power >= raw)
    first = math.floor(low / step) - 1
    last = math.ceil(high / step) + 1
    extra = max(0, min(8, capacity - 1) - (last - first))
    first -= extra // 2
    last += extra - extra // 2
    return [i * step for i in range(first, last + 1)]


class MagnitudePlot(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, width=1, height=pixels(parent, 350), bg=_SKY, highlightthickness=0)
        self.reading = None
        self.eye = False
        self.reference = None
        self.ev = 0.0
        self._images = []
        self._size = (0.59, 330, 355)
        bind_plot_resize(self, self.draw, height=lambda w: plot_height(self, w, *self._size), delay=20)

    def set_expanded(self, expanded):
        """Use the extra height alongside the taller luminosity form."""
        self._size = (0.71, 405, 470) if expanded else (0.59, 330, 355)
        self.configure(height=plot_height(self, self.winfo_width(), *self._size))

    def compare(self, magnitudes, captions, colors=None):
        self.reading = magnitudes
        self.captions = captions
        self.tints = tuple(map(_linear_tint, colors)) if colors else (_TINT, _TINT)
        self.draw()

    def expose(self, ev=None, *, eye=False):
        """Select a preset, or trim the current reference without re-metering."""
        if ev is None:
            self.eye = eye
            self.reference = NAKED_EYE_MAG if eye else None
            self.ev = 0.0
        else:
            if self.reference is None:
                self.reference = min(self.reading)
            self.ev = ev
        self._paint_stars()

    def _paint_stars(self):
        if not self._images:
            return
        reference = min(self.reading) if self.reference is None else self.reference
        for image, mag, tint in zip(self._images, self.reading, self.tints):
            peak = _peak(mag, reference, self.ev, eye=self.eye)
            image.configure(data=_star_image(self._radius, peak, tint))

    def draw(self):
        w, h = self.winfo_width(), self.winfo_height()
        if not self.reading or min(w, h) < 100:
            return
        self.delete("all")
        self._images.clear()
        ruler = h - pixels(self, 68)
        bottom = ruler - pixels(self, 54)
        top = pixels(self, 25)
        centre = (top + bottom) // 2
        self._radius = max(1, min(w // 4 - 4, centre - top - pixels(self, 13)))
        self.create_line(w/2, 12, w/2, bottom + pixels(self, 18), fill="#354a62")
        for i, ((caption, prefix), mag, color) in enumerate(zip(
                self.captions, self.reading, (_ABSOLUTE, _APPARENT))):
            x = round(w * (0.25 + 0.5 * i))
            value = f"{mag:+.2f}" if abs(mag) < 1e5 else f"{mag:+.3g}"
            for y, text, ink in ((top, caption, _TEXT), (bottom, f"{prefix}{value} mag", color)):
                size = 16
                while size > 9 and app_font(self, size, "bold").measure(text) > w/2 - 12:
                    size -= 1
                self.create_text(x, y, text=text, fill=ink, font=app_font(self, size, "bold"))
            image = tk.PhotoImage(master=self, format="PPM")
            self._images.append(image)
            self.create_image(x, centre, image=image)
        self._paint_stars()
        self._ruler(w, ruler, *self.reading)

    def _ruler(self, width, y, left_mag, right_mag):
        font = app_font(self, 12)
        pad = pixels(self, 38)
        length = width - 2 * pad
        low, high = sorted((left_mag, right_mag))
        if max(abs(low), abs(high)) >= 1e7:
            self.create_text(width/2, y, text="Outside the magnitude scale", fill=_TEXT, font=font)
            return
        spacing = max(pixels(self, 48), font.measure(f"{max(abs(low), abs(high)) + 5:+.0f}") + 12)
        ticks = _ticks(low, high, max(4, min(10, length // spacing)))

        def position(mag):
            return pad + length * (mag - ticks[0]) / (ticks[-1] - ticks[0])

        self.create_line(pad, y, width-pad, y, fill="#b9c9d9", width=2)
        for tick in ticks:
            x = position(tick)
            self.create_line(x, y-5, x, y+5, fill=_TEXT)
            self.create_text(x, y+pixels(self, 21), text=f"{tick:+d}" if tick else "0", fill=_TEXT, font=font)
        r = pixels(self, 8)
        close = abs(position(left_mag) - position(right_mag)) < 2 * r
        for mag, color, side in ((left_mag, _ABSOLUTE, -1), (right_mag, _APPARENT, 1)):
            x = position(mag)
            if close:
                self.create_polygon(x-r, y, x, y+side*r, x+r, y, fill=color)
            else:
                self.create_polygon(x-r, y, x, y-r, x+r, y, x, y+r, fill=color)
        for x, anchor, text in ((pad, "w", "← Brighter"), (width-pad, "e", "Fainter →")):
            self.create_text(x, y+pixels(self, 49), anchor=anchor, text=text, font=font, fill=_TEXT)
