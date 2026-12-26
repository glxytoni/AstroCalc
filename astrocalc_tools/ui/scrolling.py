"""Scrollable calculator pages and mouse-wheel routing for pages and plots."""

import tkinter as tk
from functools import partial
from tkinter import ttk

from . import theme
from .appearance import pixels


_PIXELS_PER_NOTCH = 48


def themed_page(parent):
    """Create a scrollable surface for the dashboard and themed calculators."""
    theme.configure_theme(parent)
    viewport, page = create_scrollable_page(
        parent, scrollbar_style="Astro.Vertical.TScrollbar", drawable_page=True,
    )
    theme.paint_page_background(viewport, page)
    return viewport, page



def create_scrollable_page(parent, *, scrollbar_style=None, drawable_page=False):
    """Return the viewport and its width-tracking page, optionally with a drawable surface."""
    shell = ttk.Frame(parent)
    shell.pack(fill=tk.BOTH, expand=True)
    shell.columnconfigure(0, weight=1)
    shell.rowconfigure(0, weight=1)

    viewport = tk.Canvas(shell, width=1, height=1, highlightthickness=0)
    if not drawable_page:
        theme.tint(viewport, background="page")
    viewport.grid(row=0, column=0, sticky="nsew")
    scrollbar = ttk.Scrollbar(shell, orient="vertical", command=viewport.yview, style=scrollbar_style)
    scrollbar.grid(row=0, column=1, sticky="ns")
    viewport.configure(yscrollcommand=scrollbar.set)

    if drawable_page:
        page = tk.Canvas(viewport, width=1, height=1, highlightthickness=0,
                         borderwidth=pixels(parent, 4), relief="flat")
    else:
        page = ttk.Frame(viewport, padding=(4, 4, 16, 16))
    page.columnconfigure(0, weight=1)
    item = viewport.create_window(0, 0, window=page, anchor="nw")
    viewport.bind("<Configure>", lambda event: viewport.itemconfigure(item, width=max(1, event.width)))
    # Background drawings on the viewport must not enlarge the scrollable content.
    page.bind("<Configure>", lambda _event: viewport.configure(scrollregion=viewport.bbox(item)))
    return viewport, page


def _bind_vertical_wheel(widget, bind, action):
    """Pass vertical motion to action in wheel notches, including fractional ones."""
    system = widget.tk.call("tk", "windowingsystem")

    def wheel(event):
        if event.num in (4, 5):
            steps = 1 if event.num == 4 else -1
        else:
            steps = event.delta if system == "aqua" else event.delta / 120
        if steps:
            action(event, steps)
        return "break"

    bind("<MouseWheel>", wheel)
    if system == "x11":
        bind("<Button-4>", wheel)
        bind("<Button-5>", wheel)
    if widget.tk.call("info", "commands", "::tk::PreciseScrollDeltas"):
        def touchpad(event):
            _, dy = event.widget.tk.call("::tk::PreciseScrollDeltas", event.delta)
            if dy:
                action(event, dy / _PIXELS_PER_NOTCH)
            return "break"

        bind("<TouchpadScroll>", touchpad)


def bind_plot_zoom(canvas, zoom_at):
    def zoom(event, steps):
        zoom_at(1.25 ** max(-4, min(4, steps)), event.x, event.y)

    _bind_vertical_wheel(canvas, canvas.bind, zoom)


def _scroll_page(event, steps):
    viewport = event.widget._astrocalc_scroll_viewport
    first, last = viewport.yview()
    if 0 < last - first < 1:
        region = viewport.tk.splitlist(viewport.cget("scrollregion"))
        height = float(region[3]) - float(region[1])
        viewport.yview_moveto(first - steps * pixels(viewport, _PIXELS_PER_NOTCH) / height)


def bind_page_scroll(viewport, widget=None, *, exclude=None):
    """Route wheel events from a tab or newly added rows to the same viewport."""
    tag = "AstroCalcPageWheel"
    if not viewport.bind_class(tag, "<MouseWheel>"):
        _bind_vertical_wheel(viewport, partial(viewport.bind_class, tag), _scroll_page)

    excluded = exclude if isinstance(exclude, tuple) else (exclude,)

    def bind_tree(current):
        if current in excluded or isinstance(current, (tk.Text, tk.Listbox, ttk.Treeview)):
            return
        if isinstance(current, (tk.Scrollbar, ttk.Scrollbar)) and current.master is not viewport.master:
            return
        tags = current.bindtags()
        if tag not in tags:
            current._astrocalc_scroll_viewport = viewport
            # Handle the wheel before a closed combobox can change its selection.
            current.bindtags((tags[0], tag, *tags[1:]))
        for child in current.winfo_children():
            if not isinstance(child, tk.Toplevel):
                bind_tree(child)

    if widget is None:
        widget = viewport.master.master
        # Include the title, close button and padding surrounding a calculator page.
        ancestor = widget
        while ancestor.master is not None:
            if isinstance(ancestor.master, ttk.Notebook):
                widget = ancestor
                break
            ancestor = ancestor.master
    bind_tree(widget)
