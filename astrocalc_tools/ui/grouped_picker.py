"""A compact preset field with a single, grouped dropdown."""

import tkinter as tk
from tkinter import ttk

from . import theme
from .appearance import app_font, pixels


class GroupedPicker(ttk.Button):
    def __init__(self, parent, *, variable, groups, command):
        style = ttk.Style(parent)
        field_style = "GroupedPicker.TButton"
        style.layout(field_style, style.layout("TMenubutton"))
        super().__init__(parent, textvariable=variable, command=self.open, style=field_style)
        self.variable = variable
        self.groups = groups
        self.choose = command
        self.popup = None
        for key in ("<Down>", "<Up>", "<Return>"):
            self.bind(key, self.open)
        self.bind("<Unmap>", lambda _: self.close())
        self.bind("<Destroy>", lambda _: self.close())
        self.bind("<<AstroScaleChanged>>", self._style_rows)
        theme.on_change(self, self._style_rows)

    def _style_rows(self, event=None):
        self.row_height = max(pixels(self, 24), app_font(self, 12).metrics("linespace") + pixels(self, 6))
        style = ttk.Style(self)
        c = theme.colors
        style.configure("GroupedPicker.TButton", anchor="w", background=c.field, foreground=c.ink,
                        arrowcolor=c.ink, lightcolor=c.field, darkcolor=c.field,
                        bordercolor=c.edge, padding=(6, 3))
        style.map("GroupedPicker.TButton", bordercolor=[("focus", c.link), ("active", c.link)])
        style.configure("GroupedPicker.Treeview", background=c.field, fieldbackground=c.field,
                        foreground=c.ink, borderwidth=0, rowheight=self.row_height, font=app_font(self, 12))
        style.map("GroupedPicker.Treeview", background=[("selected", c.selection)],
                  foreground=[("selected", c.link)])

    def open(self, event=None):
        if self.popup is not None:
            return "break"
        owner = self.winfo_toplevel()
        popup = self.popup = tk.Frame(owner, background=theme.colors.edge, padx=1, pady=1)
        rows = ttk.Treeview(popup, columns=("label", "check"), show="", selectmode="browse",
                            style="GroupedPicker.Treeview")
        rows.column("label", width=1, minwidth=1, anchor="w")
        rows.column("check", width=pixels(self, 32), minwidth=1, stretch=False, anchor="center")
        rows.tag_configure("heading", font=app_font(self, 10, "bold"), foreground=theme.colors.muted,
                           background=theme.colors.page)
        options = []
        for heading, names in self.groups:
            if heading:
                rows.insert("", "end", values=(heading, ""), tags=("heading",))
            for name in names:
                options.append(name)
                mark = "✓" if name == self.variable.get() else ""
                rows.insert("", "end", iid=name, values=(name, mark))

        top = owner.winfo_rooty()
        below_field = self.winfo_rooty() + self.winfo_height()
        above = self.winfo_rooty() - top
        below = top + owner.winfo_height() - below_field
        desired = len(rows.get_children()) * self.row_height + 4
        open_below = below >= min(desired, 5 * self.row_height + 4) or below >= above
        height = min(desired, max(self.row_height + 4, below if open_below else above))
        popup.place(in_=self, rely=int(open_below), anchor="nw" if open_below else "sw",
                    relwidth=1, height=height, bordermode="outside")
        popup.lift()
        if height < desired:
            scroll = ttk.Scrollbar(popup, command=rows.yview, style="Astro.Vertical.TScrollbar")
            rows.configure(yscrollcommand=scroll.set)
            scroll.pack(side="right", fill="y")
        rows.pack(fill="both", expand=True)

        def highlight(name):
            rows.focus(name)
            rows.selection_set(name)
            rows.see(name)

        def move(step):
            index = options.index(rows.focus()) + step
            highlight(options[max(0, min(index, len(options) - 1))])
            return "break"

        def commit(name):
            self.close(restore_focus=True)
            self.choose(name)
            return "break"

        def click(event):
            name = rows.identify_row(event.y)
            if name in options:
                return commit(name)
            return "break"

        def outside(event):
            if self.winfo_containing(event.x_root, event.y_root) not in (popup, *popup.winfo_children()):
                self.close(restore_focus=True)

        def traverse(backwards):
            target = self.tk_focusPrev() if backwards else self.tk_focusNext()
            self.close()
            target.focus_set()
            return "break"

        rows.bind("<ButtonPress-1>", click)
        rows.bind("<Up>", lambda _: move(-1))
        rows.bind("<Down>", lambda _: move(1))
        for key in ("<Return>", "<KP_Enter>", "<space>"):
            rows.bind(key, lambda _: commit(rows.focus()))
        rows.bind("<Home>", lambda _: move(-len(options)))
        rows.bind("<End>", lambda _: move(len(options)))
        rows.bind("<Tab>", lambda _: traverse(False))
        rows.bind("<Shift-Tab>", lambda _: traverse(True))
        rows.bind("<Escape>", lambda _: self.close(restore_focus=True))
        popup.bind("<ButtonPress-1>", outside)
        rows.bind("<FocusOut>", lambda _: self.after_idle(self._check_focus))
        popup.update_idletasks()
        highlight(self.variable.get() if self.variable.get() in options else options[0])
        rows.focus_set()
        popup.grab_set()
        return "break"

    def _check_focus(self):
        focus = self.focus_displayof()
        if self.popup is not None and focus not in (self.popup, *self.popup.winfo_children()):
            self.close()

    def close(self, restore_focus=False):
        if self.popup is not None:
            popup, self.popup = self.popup, None
            if restore_focus:
                self.focus_set()
            popup.destroy()
