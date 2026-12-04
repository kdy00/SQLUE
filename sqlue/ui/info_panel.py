"""Left panel: Story / Clues / Tables tabs, told by a rabbit in a speech bubble.

This module only shows text it is given. It does not read case files or run SQL.
It never receives the answer or the solution query.
"""

import tkinter as tk
from dataclasses import dataclass
from pathlib import Path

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
    """A rounded bubble with a small tail pointing down at the rabbit."""

    _PAD = 14
    _TAIL = 22

    def __init__(self, parent, fonts, width=PANEL_WIDTH - 40):
        super().__init__(parent, width=width, height=10, bg=theme.PANEL, highlightthickness=0)
        self._fonts = fonts
        self._width = width

    def set_text(self, title, body):
        self.delete("all")
        for child in self.winfo_children():
            child.destroy()

        pad, w = self._PAD, self._width
        wrap = w - 2 * pad - 8
        inner = tk.Frame(self, bg=theme.BUBBLE_BG)
        tk.Label(
            inner, text=title, font=self._fonts.ui_bold, fg=theme.BUBBLE_TITLE,
            bg=theme.BUBBLE_BG, wraplength=wrap, justify="left", anchor="w",
        ).pack(fill="x")
        tk.Label(
            inner, text=body, font=self._fonts.ui, fg=theme.BUBBLE_TEXT,
            bg=theme.BUBBLE_BG, wraplength=wrap, justify="left", anchor="w",
        ).pack(fill="x", pady=(4, 0))
        inner.update_idletasks()

        bottom = inner.winfo_reqheight() + 2 * pad
        self._rounded_rect(2, 2, w - 2, bottom, 18, fill=theme.BUBBLE_BG, outline=theme.ACCENT_DARK, width=2)
        tail_x = w // 2 - 12
        self.create_polygon(
            tail_x, bottom, tail_x + 24, bottom, tail_x + 8, bottom + self._TAIL,
            fill=theme.BUBBLE_BG, outline=theme.ACCENT_DARK, width=2,
        )
        # Hide the bubble's own edge where the tail joins it.
        self.create_line(tail_x + 2, bottom, tail_x + 22, bottom, fill=theme.BUBBLE_BG, width=3)
        self.create_window(pad + 2, pad + 2, window=inner, anchor="nw", width=wrap + 4)
        self.configure(height=bottom + self._TAIL + 2)

    def _rounded_rect(self, x1, y1, x2, y2, r, **options):
        points = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.create_polygon(points, smooth=True, **options)


class InfoPanel(tk.Frame):
    """Tabs on top, the rabbit at the bottom, its speech bubble in between."""

    def __init__(self, parent, fonts, info):
        super().__init__(parent, bg=theme.PANEL, width=PANEL_WIDTH)
        self.pack_propagate(False)
        self._fonts = fonts
        self._info = info
        self._clue_index = 0
        self._tabs = {}  # name -> (label, underline)

        names = ["Story", "Clues"] + (["Tables"] if info.schema is not None else [])
        self._build_title(info.title)
        self._build_tab_row(names)
        self._nav = self._build_clue_nav()
        self._rabbit = self._build_rabbit()  # packed at the bottom first
        self.bubble = SpeechBubble(self, fonts)
        self.bubble.pack(side="bottom", pady=(0, 2))
        self.show_tab("Story")

    # --- building --------------------------------------------------------

    def _build_title(self, title):
        tk.Label(
            self, text=title, font=self._fonts.heading, fg=theme.LABEL, bg=theme.PANEL,
            wraplength=PANEL_WIDTH - 32, justify="left", anchor="w",
        ).pack(fill="x", padx=16, pady=(14, 0))

    def _build_tab_row(self, names):
        row = tk.Frame(self, bg=theme.PANEL)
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

    def show_tab(self, name):
        for tab_name, (label, underline) in self._tabs.items():
            active = tab_name == name
            label.configure(fg=theme.LABEL if active else theme.MUTED)
            underline.configure(bg=theme.ACCENT_DARK if active else theme.PANEL)

        self._nav.pack_forget()
        if name == "Story":
            self.bubble.set_text("Story", self._info.story)
        elif name == "Clues":
            self._nav.pack(fill="x", padx=20, pady=(10, 0))
            self._show_clue()
        else:
            self.bubble.set_text("Tables", self._tables_text())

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
