"""Estimated-ascent control for the Rocket DeltaV stage editor."""

import tkinter as tk
from tkinter import ttk

from ..ui import theme
from ..ui.appearance import pixels


class AscentBlend(ttk.Frame):
    def __init__(self, parent, value):
        super().__init__(parent, style="Astro.Page.TFrame")
        self.value = value
        self.guide = None
        self.columnconfigure(0, weight=1)

        def label(text):
            return ttk.Label(self, text=text, style="Astro.Page.TLabel")

        label("Blend toward vacuum").grid(row=0, column=0, sticky="w")
        self.entry = ttk.Spinbox(self, textvariable=value, from_=0, to=100, increment=1, width=5)
        self.entry.grid(row=0, column=1)
        label("%").grid(row=0, column=2, padx=4)
        self.track = tk.Canvas(self, width=1, borderwidth=0, highlightthickness=1, takefocus=True)
        theme.tint(self.track, background="page", highlightbackground="page", highlightcolor="link")
        self.track.grid(row=1, column=0, columnspan=3, sticky="ew")
        label("0% · Sea level").grid(row=2, column=0, sticky="w")
        label("100% · Vacuum").grid(row=2, column=0, columnspan=3, sticky="e")
        self.caption = label("")
        self.caption.grid(row=3, column=0, columnspan=3, sticky="w")
        self.caption.grid_remove()

        self.track.bind("<Button-1>", self._point)
        self.track.bind("<B1-Motion>", self._point)
        for key in ("Left", "Right", "Home", "End"):
            self.track.bind(f"<{key}>", self._key)
        self.track.bind("<Configure>", self._draw)
        self.track.bind("<<AstroScaleChanged>>", self._resize)
        theme.on_change(self.track, self._resize)
        trace = value.trace_add("write", self._draw)
        self.bind("<Destroy>", lambda _: value.trace_remove("write", trace))

    def set_guide(self, guide):
        self.guide = guide
        if guide:
            self.caption.configure(text=f"Suggested for {guide.vehicle}: {guide.low}–{guide.high}%")
            self.caption.grid()
        else:
            self.caption.grid_remove()
        self._draw()

    def _resize(self, _event=None):
        self.track.configure(height=pixels(self, 26))
        self._draw()

    def _geometry(self):
        left = pixels(self, 10)
        return left, max(1, self.track.winfo_width() - 2 * left)

    def _percent(self):
        try:
            value = float(self.value.get())
        except ValueError:
            return None
        return value if 0 <= value <= 100 else None

    def _point(self, event):
        self.track.focus_set()
        left, span = self._geometry()
        self._set(round(100 * (event.x - left) / span))

    def _set(self, percent):
        text = str(max(0, min(100, percent)))
        if self.value.get() != text:
            self.value.set(text)

    def _key(self, event):
        current = round(self._percent() or 0)
        self._set({"Left": current - 1, "Right": current + 1,
                   "Home": 0, "End": 100}[event.keysym])
        return "break"

    def _draw(self, *_):
        canvas = self.track
        canvas.delete("all")
        left, span = self._geometry()
        y = canvas.winfo_height() / 2
        radius = pixels(self, 7)
        width = pixels(self, 5)
        guide = self.guide
        if guide:
            low, high = (left + span * v / 100 for v in (guide.low, guide.high))
            canvas.create_rectangle(low, y-radius, high, y+radius, fill=theme.colors.guide, outline="")
        canvas.create_line(left, y, left + span, y, fill=theme.colors.edge, width=width, capstyle="round")
        value = self._percent()
        if value is not None:
            thumb = left + span * value / 100
            canvas.create_line(left, y, thumb, y, fill=theme.colors.link, width=width, capstyle="round")
        if guide:
            for x in (low, high):
                canvas.create_line(x, y-radius-1, x, y+radius+1, fill=theme.colors.teal, width=pixels(self, 2))
        if value is not None:
            canvas.create_oval(thumb-radius, y-radius, thumb+radius, y+radius,
                               fill=theme.colors.link, outline=theme.colors.page)
