"""Wavelength-form blackbody spectrum, normalized to its peak."""

import math
import sys
import tkinter as tk

from ..core.constants import WIEN_NM_K, WIEN_PEAK_X
from ..core.spectrum import VISIBLE_END_NM, VISIBLE_START_NM, WAVELENGTH_BANDS_NM
from ..ui.appearance import app_font, pixels
from ..ui.plots import bind_plot_resize, plot_height


_PEAK_DENOMINATOR = math.expm1(WIEN_PEAK_X)
_VISIBLE_COLOURS = (
    (VISIBLE_START_NM, "#7826b7"), (440, "#4c39e5"), (470, "#2774f0"), (500, "#12c7bc"),
    (540, "#6fce55"), (580, "#f4dc4d"), (610, "#ff973f"), (660, "#ed4942"),
    (VISIBLE_END_NM, "#a52c42"),
)

# Short graph labels and fills. The visible interval uses the rainbow gradient.
_BAND_STYLE = {
    "Gamma rays": ("Gamma", "#53466d"),
    "X-rays": ("X-ray", "#365681"),
    "Ultraviolet": ("UV", "#554b83"),
    "Visible light": ("", None),
    "Infrared": ("Infrared", "#803b56"),
    "Microwaves": ("Microwave", "#71573d"),
    "Radio waves": ("Radio", "#36676a"),
}


def _relative_intensity(wavelength_ratio):
    """Planck Bλ divided by its peak value, using λ / λ_peak as input."""
    if wavelength_ratio <= 0 or WIEN_PEAK_X / wavelength_ratio > 700:
        return 0.0
    return _PEAK_DENOMINATOR / (wavelength_ratio ** 5 * math.expm1(WIEN_PEAK_X / wavelength_ratio))


def _axis_limit(peak_nm):
    # Keep a common scale for ordinary stellar temperatures so the peak visibly moves.
    if peak_nm is None or 25 <= peak_nm <= 1250:
        return 2000.0
    target = min(4 * peak_nm, sys.float_info.max)
    decade = 10.0 ** math.floor(math.log10(target))
    for multiplier in (1, 2, 5, 10):
        limit = multiplier * decade
        if limit >= target:
            return min(limit, sys.float_info.max)
    return target


class SpectrumView(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, width=1, height=pixels(parent, 340), background="#0a1831",
                         highlightthickness=0, borderwidth=0)
        self.peak_nm = None
        bind_plot_resize(
            self, self._draw,
            height=lambda width: plot_height(self, width, 0.62, 250, 440) + self._band_height(),
        )

    def set_temperature(self, temperature):
        self.peak_nm = WIEN_NM_K / temperature if temperature is not None else None
        self._draw()

    def _band_height(self):
        return app_font(self, 10).metrics("linespace") + pixels(self, 4)

    def _visible_band(self, left, top, bottom, width, limit):
        """Paint the visible interval at its physical position on the wavelength axis."""
        span = min(VISIBLE_END_NM, limit) - VISIBLE_START_NM
        if span <= 0 or span / limit * width < 0.5:
            return
        for (start, first), (end, last) in zip(_VISIBLE_COLOURS, _VISIBLE_COLOURS[1:]):
            if start >= limit:
                break
            visible_end = min(end, limit)
            x1 = left + (start / limit) * width
            x2 = left + (visible_end / limit) * width
            channels = tuple(zip(self.winfo_rgb(first), self.winfo_rgb(last)))
            strips = max(1, min(12, round(x2 - x1)))
            strip_width = (x2 - x1) / strips
            for i in range(strips):
                blend = (i + 0.5) / strips * (visible_end - start) / (end - start)
                rgb = [round((a + (b - a) * blend) / 257) for a, b in channels]
                x = x1 + i * strip_width
                self.create_rectangle(x, top, x + strip_width, bottom,
                                      fill="#{:02x}{:02x}{:02x}".format(*rgb), outline="", tags="visible_band")

    def _draw_bands(self, left, top, bottom, width, limit):
        font = app_font(self, 10)
        start = 0
        for upper, name in WAVELENGTH_BANDS_NM:
            label, color = _BAND_STYLE[name]
            x1 = left + (start / limit) * width
            x2 = left + (min(upper, limit) / limit) * width
            if color is None:
                self._visible_band(left, top, bottom, width, limit)
            else:
                self.create_rectangle(x1, top, x2, bottom, fill=color, outline="", tags="spectrum_band")
                if x2 - x1 >= font.measure(label) + pixels(self, 10):
                    self.create_text((x1+x2)/2, (top+bottom)/2, text=label, font=font,
                                     fill="#f0f4fc", tags="band_label")
            if x1 - left >= 1 and x2 - x1 >= 1:
                self.create_line(x1, top, x1, bottom, fill="#aabbd2", tags="band_boundary")
            if upper >= limit:
                break
            start = upper

    def _draw(self):
        self.delete("all")
        width, height = self.winfo_width(), self.winfo_height()
        font = app_font(self, 11)
        line_height = font.metrics("linespace")
        pad = pixels(self, 8)
        limit = _axis_limit(self.peak_nm)
        left = 2*pad + line_height + font.measure("0.00")
        right = width - pad - font.measure(f"{limit:.4g}") / 2
        band_bottom = height - 2*line_height - 3*pad
        top, bottom = line_height + 2*pad, band_bottom - self._band_height()
        plot_w, plot_h = right - left, bottom - top
        if plot_w < 40 or plot_h < 40:
            return

        ink = "#e2ecf8"
        divisions = 10 if plot_h >= 12 * line_height else 5
        for i in range(divisions + 1):
            y = bottom - plot_h * i/divisions
            self.create_line(left, y, right, y, fill="#33445c")
            self.create_text(left-pad, y, text=f"{i/divisions:.1f}", fill=ink, font=font, anchor="e")
        self._draw_bands(left, bottom, band_bottom, plot_w, limit)
        self.create_line(left, top, left, bottom, right, bottom, fill=ink)
        self.create_line(left, band_bottom, right, band_bottom, fill="#aabbd2")
        tick_count = 4 if plot_w >= 5 * font.measure(f"{limit:.4g}") else 2
        for i in range(tick_count + 1):
            fraction = i / tick_count
            x = left + plot_w * fraction
            self.create_line(x, band_bottom, x, band_bottom + pad/2, fill=ink)
            self.create_text(x, band_bottom+pad, text=f"{limit*fraction:.4g}", fill=ink, font=font, anchor="n")
        self.create_text((left+right)/2, height-pad, text="Wavelength (nm)", fill=ink, font=font, anchor="s")
        self.create_text(pad+line_height/2, (top+bottom)/2, text="Relative intensity", angle=90, fill=ink, font=font)
        if self.peak_nm is None:
            return

        peak_fraction = self.peak_nm / limit
        samples = max(128, min(1000, round(plot_w)))
        fractions = sorted([i / samples for i in range(samples + 1)] + [peak_fraction])
        curve = []
        for fraction in fractions:
            intensity = _relative_intensity(fraction / peak_fraction)
            curve.extend((left + plot_w * fraction, bottom - plot_h * intensity))
        warm = "#ffeab8"
        peak_x = left + plot_w * peak_fraction
        self.create_line(peak_x, top, peak_x, bottom, fill="#a9b7c7", dash=(2, 3), tags="peak_guide")
        self.create_line(*curve, fill=warm, width=pixels(self, 2), tags="spectrum_curve")
        dot = pixels(self, 4)
        self.create_oval(peak_x-dot, top-dot, peak_x+dot, top+dot, fill=warm, outline="", tags="peak")
        text = f"{self.peak_nm:.4g} nm"
        half_label = font.measure(text)/2 + pad
        label_x = max(half_label, min(width-half_label, peak_x))
        self.create_text(label_x, top-pad, text=text, fill=warm, font=font, anchor="s", tags="peak_label")
