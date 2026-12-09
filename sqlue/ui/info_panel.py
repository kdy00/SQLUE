"""Left panel: Story / Clues / Tables tabs, told by a rabbit in a speech bubble.

This module only shows text it is given. It does not read case files or run SQL.
It never receives the answer or the solution query.
"""

import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import ttk, messagebox

from sqlue.ui import theme

PANEL_WIDTH = 320
_ASSETS = Path(__file__).with_name("assets")
# Pre-scaled picture first (smooth); the small original, shrunk, is the fallback.
_RABBIT_FILES = (("usagi_large.png", None), ("usagi.png", (3, 4)))


@dataclass(frozen=True)
class CaseInfo:
    """What the player may read about the case (no answer, no solution)."""

    title: str
    story: str
    clues: tuple  # items with .title and .text
    schema: dict | None = None  # {"table": ["column", ...]}; None hides the Tables tab


class SpeechBubble(tk.Canvas):
    """A rounded bubble with a small tail pointing down at the rabbit.

    The bubble is as tall as its text, up to ``max_height``. If the text is
    longer, it scrolls inside the bubble (scrollbar or mouse wheel) instead of
    running behind the rabbit.
    """

    _PAD = 14
    _TAIL = 22
    _MIN_LINES = 3  # always show at least this many lines of text

    def __init__(self, parent, fonts, width=PANEL_WIDTH - 40):
        super().__init__(parent, width=width, height=10, bg=theme.PANEL, highlightthickness=0)
        self._fonts = fonts
        self._width = width
        self._content = ("", "")
        self._max_height = None  # None until the panel has measured its free space
        self._text = None  # the text widget of the current content
        self._scrolls = False
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(sequence, self._on_wheel, add="+")

    def set_max_height(self, height, render=True):
        """Set the tallest the bubble may be (tail included)."""
        height = int(height)
        if height != self._max_height:
            self._max_height = height
            if render:
                self._render()

    def set_text(self, title, body):
        self._content = (title, body)
        self._render()

    # --- drawing ---------------------------------------------------------

    def _render(self):
        title, body = self._content
        self.delete("all")
        for child in self.winfo_children():
            child.destroy()

        pad, w = self._PAD, self._width
        wrap = w - 2 * pad - 8
        inner = tk.Frame(self, bg=theme.BUBBLE_BG)
        title_label = tk.Label(
            inner, text=title, font=self._fonts.ui_bold, fg=theme.BUBBLE_TITLE,
            bg=theme.BUBBLE_BG, wraplength=wrap, justify="left", anchor="w",
        )
        title_label.pack(fill="x")
        row = tk.Frame(inner, bg=theme.BUBBLE_BG)
        row.pack(fill="x", pady=(4, 0))
        text = tk.Text(
            row, wrap="word", width=1, height=1, font=self._fonts.ui, bg=theme.BUBBLE_BG,
            fg=theme.BUBBLE_TEXT, relief="flat", borderwidth=0, highlightthickness=0,
            padx=0, pady=0, cursor="arrow", takefocus=0,
        )
        text.insert("1.0", body)
        text.configure(state="disabled")
        text.pack(side="left", fill="x", expand=True)
        self.create_window(pad + 2, pad + 2, window=inner, anchor="nw", width=wrap + 4)
        self.update_idletasks()  # the text widget needs its width before it can count lines

        # Everything in the bubble that is not the text: padding, title, tail.
        chrome = 2 * pad + self._TAIL + 2 + title_label.winfo_reqheight() + 4
        line = self._fonts.ui.metrics("linespace")
        lines = self._count_lines(text, body, wrap)
        room = None if self._max_height is None else (self._max_height - chrome) // line

        self._scrolls = room is not None and lines > max(room, self._MIN_LINES)
        if self._scrolls:
            text.configure(height=max(room, self._MIN_LINES))
            bar = ttk.Scrollbar(
                row, orient="vertical", command=text.yview, style="Sqlue.Vertical.TScrollbar"
            )
            text.configure(yscrollcommand=bar.set)
            bar.pack(side="right", fill="y", before=text)
        else:
            text.configure(height=lines)
        self._text = text

        inner.update_idletasks()
        bottom = inner.winfo_reqheight() + 2 * pad
        outline = self._rounded_rect(
            2, 2, w - 2, bottom, 18, fill=theme.BUBBLE_BG, outline=theme.ACCENT_DARK, width=2
        )
        tail_x = w // 2 - 12
        self.create_polygon(
            tail_x, bottom, tail_x + 24, bottom, tail_x + 8, bottom + self._TAIL,
            fill=theme.BUBBLE_BG, outline=theme.ACCENT_DARK, width=2,
        )
        # Hide the bubble's own edge where the tail joins it.
        self.create_line(tail_x + 2, bottom, tail_x + 22, bottom, fill=theme.BUBBLE_BG, width=3)
        self.tag_lower(outline)  # the rounded shape goes behind the text
        self.configure(height=bottom + self._TAIL + 2)

    @staticmethod
    def _count_lines(text, body, wrap):
        """How many lines the text needs at its current width."""
        counted = text.count("1.0", "end", "displaylines")  # "end" includes the last newline
        if counted and counted[0]:
            return counted[0]
        # Fallback: measure the same text with a label of the same width.
        probe = tk.Label(text, text=body, font=text.cget("font"), wraplength=wrap, justify="left")
        probe.update_idletasks()
        lines = round(probe.winfo_reqheight() / text.tk.call("font", "metrics", text.cget("font"), "-linespace"))
        probe.destroy()
        return max(lines, 1)

    def _rounded_rect(self, x1, y1, x2, y2, r, **options):
        points = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.create_polygon(points, smooth=True, **options)

    # --- mouse wheel -----------------------------------------------------

    def _on_wheel(self, event):
        """Scroll the text when the pointer is over the bubble (and it scrolls)."""
        if not self._scrolls or self._text is None:
            return None
        try:
            widget = self.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):
            return None
        while widget is not None and widget is not self:
            widget = widget.master
        if widget is None:  # the pointer is somewhere else in the window
            return None
        if event.num == 4:
            step = -1
        elif event.num == 5:
            step = 1
        else:
            step = -1 if event.delta > 0 else 1
        self._text.yview_scroll(step * 3, "units")
        return "break"

class NotesPanel(tk.Frame):
    """Free-form notes for the player (issue #28).

    The game logic never reads, checks, or changes the notes. Only the
    Clear button (after confirmation) empties them.
    """

    def __init__(self, parent, fonts):
        super().__init__(parent, bg=theme.PANEL)

        # Button first (side="bottom") so it is never pushed out of view.
        self.clear_button = ttk.Button(
            self, text="Clear", style="Gold.TButton", command=self.on_clear
        )
        self.clear_button.pack(side="bottom", anchor="e", pady=(8, 0))

        body = tk.Frame(self, bg=theme.PANEL)
        body.pack(side="top", fill="both", expand=True)
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)

        self.text = tk.Text(
            body, width=1, height=6, wrap="word", font=fonts.ui, bg=theme.CARD,
            fg=theme.TEXT, insertbackground=theme.TEXT, selectbackground=theme.SELECT,
            relief="flat", padx=10, pady=8, highlightthickness=1,
            highlightbackground=theme.BORDER, highlightcolor=theme.ACCENT_DARK,
            undo=True,
        )
        scroll = ttk.Scrollbar(
            body, orient="vertical", command=self.text.yview,
            style="Sqlue.Vertical.TScrollbar",
        )
        self.text.configure(yscrollcommand=scroll.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

    def on_clear(self):
        """Empty the notes only if the player confirms."""
        if messagebox.askyesno(
            "Clear notes", "Delete all notes?", parent=self
        ):
            self.text.delete("1.0", "end")

class InfoPanel(tk.Frame):
    """Tabs on top, the rabbit at the bottom, its speech bubble in between."""

    def __init__(self, parent, fonts, info):
        super().__init__(parent, bg=theme.PANEL, width=PANEL_WIDTH)
        self.pack_propagate(False)
        self._fonts = fonts
        self._info = info
        self._clue_index = 0
        self._tabs = {}  # name -> (label, underline)

        names = ["Story", "Clues"] + (["Tables"] if info.schema is not None else []) + ["Notes"]
        self._build_title(info.title)
        self._build_tab_row(names)
        self._nav = self._build_clue_nav()
        self._rabbit = self._build_rabbit()  # packed at the bottom first
        self.bubble = SpeechBubble(self, fonts)
        self.bubble.pack(side="bottom", pady=(0, 2))
        self.notes = NotesPanel(self, fonts) # shown only on the Notes tab (#28)
        self.bind("<Configure>", lambda _event: self._update_bubble_limit())
        self.show_tab("Story")

    # --- building --------------------------------------------------------

    def _build_title(self, title):
        self._title_label = tk.Label(
            self, text=title, font=self._fonts.heading, fg=theme.LABEL, bg=theme.PANEL,
            wraplength=PANEL_WIDTH - 32, justify="left", anchor="w",
        )
        self._title_label.pack(fill="x", padx=16, pady=(14, 0))

    def _build_tab_row(self, names):
        row = self._tab_row = tk.Frame(self, bg=theme.PANEL)
        row.pack(fill="x")
        for name in names:
            cell = tk.Frame(row, bg=theme.PANEL)
            cell.pack(side="left", padx=(8, 0))
            label = tk.Label(
                cell, text=name, font=self._fonts.ui_bold, bg=theme.PANEL,
                fg=theme.MUTED, padx=10, pady=10, cursor="hand2",
            )
            label.pack()
            underline = tk.Frame(cell, bg=theme.PANEL, height=3)
            underline.pack(fill="x")
            label.bind("<Button-1>", lambda _e, n=name: self.show_tab(n))
            self._tabs[name] = (label, underline)

    def _build_clue_nav(self):
        nav = tk.Frame(self, bg=theme.PANEL)
        self._prev = self._nav_button(nav, "◀", lambda: self._step_clue(-1))
        self._prev.pack(side="left")
        self._counter = tk.Label(nav, text="", font=self._fonts.small, bg=theme.PANEL, fg=theme.MUTED)
        self._counter.pack(side="left", padx=10)
        self._next = self._nav_button(nav, "▶", lambda: self._step_clue(1))
        self._next.pack(side="left")
        return nav

    def _nav_button(self, parent, text, command):
        return tk.Button(
            parent, text=text, command=command, font=self._fonts.small, bg=theme.HEADER,
            fg=theme.LABEL, activebackground=theme.SELECT, activeforeground=theme.LABEL,
            relief="flat", borderwidth=0, highlightthickness=0, padx=10, pady=2,
            cursor="hand2",
        )

    def _build_rabbit(self):
        image = self._load_rabbit_image()
        if image is None:  # no picture found: the panel still works without it
            return None
        label = tk.Label(self, image=image, bg=theme.PANEL)
        label.image = image  # keep a reference, or Tk drops the picture
        label.pack(side="bottom", pady=(0, 12))
        return label

    @staticmethod
    def _load_rabbit_image():
        for name, ratio in _RABBIT_FILES:
            try:
                image = tk.PhotoImage(file=str(_ASSETS / name))
            except tk.TclError:
                continue
            if ratio:  # (zoom, subsample): resize by zoom / subsample
                image = image.zoom(ratio[0], ratio[0]).subsample(ratio[1], ratio[1])
            return image
        return None

    # --- behavior --------------------------------------------------------

    def show_case(self, info):
        """Replace everything shown about the old case with the new case (#26)."""
        self._info = info
        self._clue_index = 0  # the first clue of the new case, not a position from the old one
        self._title_label.configure(text=info.title)
        self.show_tab("Story")  # redraws the bubble from the new info

    def show_tab(self, name):
        for tab_name, (label, underline) in self._tabs.items():
            active = tab_name == name
            label.configure(fg=theme.LABEL if active else theme.MUTED)
            underline.configure(bg=theme.ACCENT_DARK if active else theme.PANEL)

        self._nav.pack_forget()

        if name == "Notes":
            # The bubble is hidden; the rabbit stays at the bottom.
            self.bubble.pack_forget()
            self.notes.pack(side="top", fill="both", expand=True, padx=16, pady=(8, 12))
            return

        self.notes.pack_forget()
        if not self.bubble.winfo_manager():  # coming back from Notes
            self.bubble.pack(side="bottom", pady=(0, 2))
                
        if name == "Clues":
            self._nav.pack(fill="x", padx=20, pady=(10, 0))
        self._update_bubble_limit(render=False)  # the nav row changes the free space
        if name == "Story":
            self.bubble.set_text("Story", self._info.story)
        elif name == "Clues":
            self._show_clue()
        else:
            self.bubble.set_text("Tables", self._tables_text())

    def _update_bubble_limit(self, render=True):
        """Tell the bubble how much height is free between the tabs and the rabbit."""
        height = self.winfo_height()
        if height <= 1:  # not drawn yet; the <Configure> event calls this again
            return
        used = self._title_label.winfo_reqheight() + 14 + self._tab_row.winfo_reqheight()
        if self._nav.winfo_manager():
            used += self._nav.winfo_reqheight() + 10
        rabbit = self._rabbit.winfo_reqheight() + 12 if self._rabbit else 0
        self.bubble.set_max_height(height - used - rabbit - 6, render)

    def _show_clue(self):
        clues = self._info.clues
        if not clues:
            self.bubble.set_text("Clues", "There are no clues for this case.")
            self._counter.configure(text="")
            return
        clue = clues[self._clue_index]
        self.bubble.set_text(clue.title, clue.text)
        self._counter.configure(text=f"{self._clue_index + 1} / {len(clues)}")

    def _step_clue(self, step):
        count = len(self._info.clues)
        if count:
            self._clue_index = (self._clue_index + step) % count
            self._show_clue()

    def _tables_text(self):
        schema = self._info.schema or {}
        return "\n\n".join(f"• {table}\n    {', '.join(columns)}" for table, columns in schema.items())